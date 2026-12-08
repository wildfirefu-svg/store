"""Synthetic composition through real SQLite; bootstrap remains a test oracle."""
from __future__ import annotations

import pytest

from q3_registry_checks import MessageInput
from q3_registry_composition import review_decision
from q3_registry_protocol import ProtocolError, canonical
from q3_registry_state import SyntheticDecision
from q3_registry_store import SyntheticStore, SyntheticWitness
from test_composition import digest, fixture, registry
from test_store import rows


class Scenario:
    def __init__(self):
        self.request, self.args = fixture()
        self.model, self.bootstrap = registry(self.request, self.args)
        self.initial = tuple(canonical(e["request"]) for e in self.model.snapshot()["events"])
        self.before = self.witness()
        self.raw = canonical(self.request)
        self.expected = self.model.apply(self.raw)
        self.after = self.witness()
        self.calls = []

    def witness(self):
        events = self.model.snapshot()["events"]
        return SyntheticWitness(self.args["repo_id"], self.model.revision,
                                digest(canonical(events[-1])) if events else None)

    def oracle(self, request):
        raw = canonical(request)
        if digest(raw) in self.bootstrap:
            return self.bootstrap[digest(raw)]
        self.calls.append(digest(raw))
        return review_decision(raw, **self.args)

    def open(self, path, create=False):
        return SyntheticStore(path, self.args["repo_id"], self.oracle, create=create)

    def seed(self, path):
        with self.open(path, create=True) as store:
            store.recover_for_test(SyntheticWitness(self.args["repo_id"], 0, None))
            for raw in self.initial:
                store.apply(raw)

    def query(self):
        return canonical(dict(schema_version="1.0", repo_id=self.args["repo_id"],
                              request_id="synthetic-query", mode="current_registration",
                              minimum_revision=4, target=self.request["target"]))


def test_persist_reopen_replay_and_retry(tmp_path):
    s = Scenario()
    path = tmp_path / "composed.sqlite"
    s.seed(path)
    with s.open(path) as store:
        store.recover_for_test(s.before)
        assert store.apply(s.raw) == s.expected
    before = rows(path)
    assert len(before["events"]) == len(before["requests"]) == 4
    with s.open(path) as store:
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            store.query(s.query())
        store.recover_for_test(s.after)
        for operation, raw in ((store.query, s.query()), (store.apply, s.raw)):
            s.calls.clear()
            result = operation(raw)
            assert s.calls == [digest(s.raw)]  # no cached PASS, including idempotent retry
            current = result.get("current", result)
            assert current["effective_state"] == "effective"
            assert current["allowed_operations"] == [] and current["diagnostic_only"] is True
    assert rows(path) == before


@pytest.mark.parametrize("index", range(3))
@pytest.mark.parametrize("action", ["PAUSE", "REVOKE"])
def test_dependency_block_survives_reopen(tmp_path, index, action):
    s = Scenario()
    path = tmp_path / "composed.sqlite"
    change = dict(s.request, request_id="dependency-change", action=action,
                  target=s.request["dependencies"][index]["object"],
                  expected_revision=4, dependencies=[])
    raw = canonical(change)
    s.bootstrap[digest(raw)] = SyntheticDecision(digest(raw), 4, tuple(change["decision_checks"]))
    result = s.model.apply(raw)
    witness = s.witness()
    s.seed(path)
    with s.open(path) as store:
        store.recover_for_test(s.before)
        store.apply(s.raw)
        assert store.apply(raw) == result
    persisted = rows(path)
    with s.open(path) as store:
        store.recover_for_test(witness)
        current = store.query(s.query())
        assert current["revision"] == 5
        assert current["effective_state"] == "blocked"
        assert current["reasons"] == sorted([
            "DEPENDENCY_PAUSED" if action == "PAUSE" else "DEPENDENCY_REVOKED",
            "RECONFIRMATION_REQUIRED"])
        # A historical successful REGISTER retry cannot revive its dependent S.
        retried = store.apply(s.raw)
        assert retried["event_revision"] == 4
        assert retried["current"]["reasons"] == current["reasons"]
        assert retried["current"]["allowed_operations"] == []
    assert rows(path) == persisted


@pytest.mark.parametrize("layer", ["evidence", "confirmation", "message", "check", "scope", "verifier"])
@pytest.mark.parametrize("entry", ["recover", "query", "retry"])
def test_replay_rechecks_layers_and_latches_failure(tmp_path, layer, entry):
    s = Scenario()
    path = tmp_path / "composed.sqlite"
    s.seed(path)
    with s.open(path) as store:
        store.recover_for_test(s.before)
        store.apply(s.raw)
    before = rows(path)
    good = dict(s.args)
    with s.open(path) as store:
        if entry != "recover":
            store.recover_for_test(s.after)
        if layer == "evidence":
            s.args["resolve"] = lambda locator: b"replaced"
        elif layer == "confirmation":
            s.args["confirm"] = lambda *values: False
        elif layer == "message":
            m = s.args["messages"][0]
            s.args["messages"] = (MessageInput(m.ref_raw, m.conversation_id, m.expected_role, lambda: b"replaced"),)
        else:
            s.args[{"check": "check_raw", "scope": "scope_raw", "verifier": "verifier_raw"}[layer]] = b"{}"
        s.calls.clear()
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            if entry == "recover":
                store.recover_for_test(s.after)
            elif entry == "query":
                store.query(s.query())
            else:
                store.apply(s.raw)
        assert s.calls == [digest(s.raw)]  # actual composition reached
        assert rows(path) == before
        s.args = good
        # Restoring bytes alone cannot clear the recovery latch.
        for operation, raw in ((store.query, s.query()), (store.apply, s.raw)):
            with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
                operation(raw)
        store.recover_for_test(s.after)
        assert store.query(s.query())["effective_state"] == "effective"
    assert rows(path) == before


@pytest.mark.parametrize("stage", ["after_event", "after_current", "after_request", "before_commit", "after_commit"])
def test_composed_commit_fault_and_independent_recovery(tmp_path, stage):
    s = Scenario()
    path = tmp_path / "composed.sqlite"
    s.seed(path)
    before = rows(path)
    triggered = []
    def fail(point):
        if point == stage:
            triggered.append(point)
            raise RuntimeError("synthetic fault")
    with s.open(path) as store:
        store.recover_for_test(s.before)
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            store.apply(s.raw, fault=fail)
        assert triggered == [stage]
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            store.query(s.query())
    committed = stage == "after_commit"
    persisted = rows(path)
    assert len(persisted["events"]) == (4 if committed else 3)
    if not committed:
        assert persisted == before
    with s.open(path) as store:
        wrong, correct = (s.before, s.after) if committed else (s.after, s.before)
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            store.recover_for_test(wrong)
        assert rows(path) == persisted
        store.recover_for_test(correct)
        assert store.apply(s.raw) == s.expected
        assert store.query(s.query())["effective_state"] == "effective"
        assert len(rows(path)["events"]) == len(rows(path)["requests"]) == 4
