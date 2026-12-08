"""State-change sources replayed through SQLite; all authority is synthetic."""
from __future__ import annotations

from dataclasses import replace

import pytest

from q3_registry_protocol import ProtocolError, canonical
from q3_registry_state import SyntheticDecision
from q3_registry_store import SyntheticStore, SyntheticWitness
from test_state import dep, obj
from test_state_change import ChangeHarness, digest
from test_store import rows


class Scenario:
    def __init__(self, steps=None):
        self.h = ChangeHarness()
        self.raws, self.results, self.currents, self.heads = [], [], [], [self.witness()]
        self.calls, self.confirmations = [], []
        self.h.change_args["confirm"] = lambda *values: self.confirmations.append(values) or True
        if steps is None:
            steps = [("REGISTER", "x", (), (), 1), ("PAUSE", "x", (), (), 1),
                     ("REINSTATE", "x", [2], (), 1), ("REVOKE", "x", (), (), 1),
                     ("REAUTHORIZE", "x", [4], (), 1), ("REVOKE", "x", (), (), 2)]
        # Expected heads come from an independent memory model, not from SQLite.
        for action, name, inv, dependencies, generation in steps:
            raw = canonical(self.h.prepare(action, name, inv, dependencies, generation))
            self.raws.append(raw)
            self.results.append(self.h.registry.apply(raw))
            self.currents.append(self.h.registry.query(self.query()))
            self.heads.append(self.witness())
        self.clear_calls()

    def witness(self):
        events = self.h.registry.snapshot()["events"]
        return SyntheticWitness(self.h.registry.repo_id, self.h.registry.revision,
                                digest(canonical(events[-1])) if events else None)

    def clear_calls(self):
        self.calls.clear()
        self.confirmations.clear()
        self.h.assess_calls.clear()

    def oracle(self, request):
        self.calls.append(canonical(request))
        return self.h.verify(request)

    def open(self, path, create=False):
        return SyntheticStore(path, self.h.registry.repo_id, self.oracle, create=create)

    def seed(self, path, count=None):
        with self.open(path, create=True) as store:
            store.recover_for_test(self.heads[0])
            for raw in self.raws[:count]:
                store.apply(raw)

    def query(self, name="x"):
        return canonical(dict(schema_version="1.0", repo_id=self.h.registry.repo_id,
                              request_id="synthetic-query", mode="current_registration",
                              minimum_revision=0, target=obj(name)))


def root_error(error):
    while error.__cause__ is not None:
        error = error.__cause__
    return error


@pytest.mark.parametrize("index", [2, 4])
def test_change_cycle_reopened_replays_sources_even_on_historical_retry(tmp_path, index):
    s = Scenario()
    path = tmp_path / "changes.sqlite"
    s.seed(path)
    before = rows(path)
    assert len(before["events"]) == len(before["requests"]) == 6
    with s.open(path) as store:
        with pytest.raises(ProtocolError, match="explicit recovery required"):
            store.query(s.query())
        for entry in ("recover", "query", "retry"):
            s.clear_calls()
            if entry == "recover":
                store.recover_for_test(s.heads[-1])
            else:
                result = store.query(s.query()) if entry == "query" else store.apply(s.raws[index])
                current = result if entry == "query" else result["current"]
                assert current["local_state"] == "revoked" and current["generation"] == 2
                assert current["revision"] == 6 and current["reasons"] == ["SELF_REVOKED"]
                assert current["allowed_operations"] == [] and current["diagnostic_only"] is True
                if entry == "retry":
                    assert result["event_revision"] == index + 1
                    assert result["event_sha256"] == s.results[index]["event_sha256"]
            assert s.calls == s.raws
            assert [raw for raw, _ in s.h.assess_calls] == s.raws[1:]
            assert len(s.confirmations) == 5  # Each historical change rechecks its source.
            assert rows(path) == before


def break_material(s, mode, raw):
    args = s.h.change_args
    if mode == "message":
        args["messages"] = (replace(args["messages"][0], fetch=lambda: b"replacement"),)
    elif mode == "unavailable":
        def unavailable():
            raise OSError("synthetic source unavailable")
        args["messages"] = (replace(args["messages"][0], fetch=unavailable),)
    elif mode == "confirmation":
        args["confirm"] = lambda *values: s.confirmations.append(values) or False
    elif mode in ("check", "scope", "verifier"):
        args[{"check": "check_raw", "scope": "scope_raw", "verifier": "role_raw"}[mode]] = b"{}"
    else:
        key = digest(raw)
        old = s.h.decisions[key]
        s.h.decisions[key] = None if mode == "missing" else SyntheticDecision(
            "e" * 64 if mode == "binding" else key,
            1 if mode == "old_order" else old.observed_revision, old.check_sha256s)


@pytest.mark.parametrize("mode", ["message", "unavailable", "confirmation", "check", "scope",
                                  "verifier", "missing", "binding", "old_order"])
@pytest.mark.parametrize("entry", ["recover", "query", "retry"])
def test_historical_change_failure_reaches_adapter_and_latches(tmp_path, mode, entry):
    s = Scenario()
    path = tmp_path / "changes.sqlite"
    s.seed(path)
    before = rows(path)
    good_args, good_decisions = dict(s.h.change_args), dict(s.h.decisions)
    index = 2 if mode in ("missing", "binding", "old_order") else 1
    with s.open(path) as store:
        if entry != "recover":
            store.recover_for_test(s.heads[-1])
        break_material(s, mode, s.raws[index])
        s.clear_calls()
        operation = {"recover": lambda: store.recover_for_test(s.heads[-1]),
                     "query": lambda: store.query(s.query()),
                     "retry": lambda: store.apply(s.raws[2])}[entry]
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED") as caught:
            operation()
        assert s.calls == s.raws[:index + 1]  # Failure is in replay, not the startup gate.
        if index == 2:
            assert [raw for raw, _ in s.h.assess_calls] == s.raws[1:3]
            assert len(s.confirmations) == 2
        else:
            assert s.h.assess_calls == []
            assert len(s.confirmations) == (1 if mode == "confirmation" else 0)
        cause = root_error(caught.value)
        if mode == "unavailable":
            assert isinstance(cause, OSError) and str(cause) == "synthetic source unavailable"
        else:
            expected = {"message": "IDENTITY_MISMATCH", "old_order": "DECISION_NOT_FRESH",
                        "check": "IDENTITY_MISMATCH", "scope": "IDENTITY_MISMATCH",
                        "verifier": "IDENTITY_MISMATCH"}.get(mode, "APPROVAL_INVALID")
            assert isinstance(cause, ProtocolError) and cause.code == expected
        assert rows(path) == before
        s.h.change_args, s.h.decisions = good_args, good_decisions
        s.clear_calls()
        for raw, operation in ((s.query(), store.query), (s.raws[2], store.apply)):
            with pytest.raises(ProtocolError, match="explicit recovery required"):
                operation(raw)
        assert s.calls == []  # Restoring materials does not clear the failed session.
        store.recover_for_test(s.heads[-1])
        assert s.calls == s.raws
        assert store.query(s.query())["reasons"] == ["SELF_REVOKED"]
        assert store.apply(s.raws[2])["event_revision"] == 3
    assert rows(path) == before


@pytest.mark.parametrize("mode", ["message", "confirmation", "missing", "old_order"])
def test_new_change_rejection_preserves_valid_session_and_four_tables(tmp_path, mode):
    s = Scenario()
    path = tmp_path / "changes.sqlite"
    s.seed(path, 2)
    before = rows(path)
    good_args, good_decisions = dict(s.h.change_args), dict(s.h.decisions)
    with s.open(path) as store:
        store.recover_for_test(s.heads[2])
        # Poison only after replaying the historical PAUSE, at the new request's source gate.
        def new_only(request):
            raw = canonical(request)
            if raw == s.raws[2]:
                break_material(s, mode, raw)
            return s.oracle(request)
        store._oracle = new_only
        s.clear_calls()
        expected = "IDENTITY_MISMATCH" if mode == "message" else (
            "DECISION_NOT_FRESH" if mode == "old_order" else "APPROVAL_INVALID")
        with pytest.raises(ProtocolError, match=expected):
            store.apply(s.raws[2])
        assert s.calls == s.raws[:3]
        assert [raw for raw, _ in s.h.assess_calls] == s.raws[1:(3 if mode in ("missing", "old_order") else 2)]
        assert rows(path) == before
        s.h.change_args, s.h.decisions = good_args, good_decisions
        store._oracle = s.oracle
        assert store.query(s.query())["reasons"] == ["SELF_PAUSED"]
        assert store.apply(s.raws[2]) == s.results[2]  # No session latch for a rejected new request.
        assert len(rows(path)["events"]) == 3


@pytest.mark.parametrize("stage", ["after_event", "after_current", "after_request", "before_commit", "after_commit"])
@pytest.mark.parametrize("index", [2, 4])
@pytest.mark.parametrize("error_type", [RuntimeError, ProtocolError])
def test_change_fault_recovery_and_retry_do_not_duplicate_event_or_generation(tmp_path, stage, index, error_type):
    s = Scenario()
    path = tmp_path / "changes.sqlite"
    s.seed(path, index)
    before = rows(path)
    triggered = []

    def fail(point):
        if point == stage:
            triggered.append(point)
            if error_type is ProtocolError:
                raise ProtocolError("AUTHORITY_UNAVAILABLE", "synthetic change transaction fault")
            raise RuntimeError("synthetic change transaction fault")

    with s.open(path) as store:
        store.recover_for_test(s.heads[index])
        s.clear_calls()
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            store.apply(s.raws[index], fault=fail)
        assert triggered == [stage] and s.calls == s.raws[:index + 1]
        assert [raw for raw, _ in s.h.assess_calls] == s.raws[1:index + 1]
        with pytest.raises(ProtocolError, match="explicit recovery required"):
            store.query(s.query())
    committed = stage == "after_commit"
    persisted = rows(path)
    assert len(persisted["events"]) == len(persisted["requests"]) == index + int(committed)
    if not committed:
        assert persisted == before
    with s.open(path) as store:
        wrong, right = (index, index + 1) if committed else (index + 1, index)
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            store.recover_for_test(s.heads[wrong])
        assert rows(path) == persisted
        store.recover_for_test(s.heads[right])
        assert store.apply(s.raws[index]) == s.results[index]
        assert store.apply(s.raws[index]) == s.results[index]
        current = store.query(s.query())
        assert current["generation"] == (2 if index == 4 else 1) and current["reasons"] == []
        assert current["allowed_operations"] == [] and current["diagnostic_only"] is True
        assert len(rows(path)["events"]) == len(rows(path)["requests"]) == index + 1


@pytest.mark.parametrize("action", ["PAUSE", "REVOKE"])
def test_dependency_change_and_locks_survive_source_replay_and_reopen(tmp_path, action):
    s = Scenario([("REGISTER", "y", (), (), 1), ("REGISTER", "x", (), [dep("y")], 1),
                  (action, "y", (), (), 1)])
    path = tmp_path / "changes.sqlite"
    s.seed(path)
    before = rows(path)
    with s.open(path) as store:
        store.recover_for_test(s.heads[-1])
        s.clear_calls()
        current = store.query(s.query())
        assert s.calls == s.raws and [raw for raw, _ in s.h.assess_calls] == [s.raws[2]]
        assert current == s.h.registry.query(s.query())
        assert current["reasons"] == sorted(["DEPENDENCY_PAUSED" if action == "PAUSE" else
                                             "DEPENDENCY_REVOKED", "RECONFIRMATION_REQUIRED"])
        retry = store.apply(s.raws[1])
        assert retry["event_revision"] == 2 and retry["current"]["reasons"] == current["reasons"]
        assert retry["current"]["allowed_operations"] == []
    assert rows(path) == before


def test_dependency_recovery_keeps_downstream_latch_and_old_retry_cannot_clear_new_latch(tmp_path):
    s = Scenario([("REGISTER", "y", (), (), 1), ("REGISTER", "x", (), [dep("y")], 1),
                  ("PAUSE", "y", (), (), 1), ("PAUSE", "x", (), [dep("y")], 1),
                  ("REINSTATE", "y", [3], (), 1), ("REINSTATE", "x", [3, 4], [dep("y")], 1),
                  ("PAUSE", "y", (), (), 1)])
    path = tmp_path / "changes.sqlite"
    s.seed(path, 5)
    with s.open(path) as store:
        store.recover_for_test(s.heads[5])
        current = store.query(s.query())
        assert current["reasons"] == ["RECONFIRMATION_REQUIRED", "SELF_PAUSED"]
        assert current == s.currents[4]  # Independently modeled x state after y recovery.
        assert store.apply(s.raws[5]) == s.results[5]
        assert store.query(s.query())["reasons"] == []
        assert store.apply(s.raws[6]) == s.results[6]
    before = rows(path)
    with s.open(path) as store:
        store.recover_for_test(s.heads[7])
        s.clear_calls()
        retry = store.apply(s.raws[5])
        assert retry["event_revision"] == 6 and retry["event_sha256"] == s.results[5]["event_sha256"]
        assert retry["current"]["revision"] == 7
        assert retry["current"]["reasons"] == ["DEPENDENCY_PAUSED", "RECONFIRMATION_REQUIRED"]
        assert retry["current"]["allowed_operations"] == []
        assert s.calls == s.raws and [raw for raw, _ in s.h.assess_calls] == s.raws[2:]
    assert rows(path) == before
