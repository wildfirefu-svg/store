"""A/S composition through SQLite, with synthetic governance and recovery only."""
from __future__ import annotations

from dataclasses import replace

import pytest

from q3_registry_approval_composition import approval_decision
from q3_registry_composition import review_decision
from q3_registry_protocol import ProtocolError, canonical
from q3_registry_store import SyntheticStore, SyntheticWitness
from test_approval_composition import Harness, fixture
from test_approvals import digest
from test_store import rows


class Scenario:
    def __init__(self):
        self.request, self.args = fixture()
        self.harness = Harness(self.request, self.args)
        self.model = self.harness.reg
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
        if digest(raw) in self.harness.decisions:
            return self.harness.decisions[digest(raw)]
        kind = request["target"]["kind"]
        self.calls.append((kind, digest(raw)))
        if kind == "S":
            return review_decision(raw, **self.harness.sargs)
        return approval_decision(raw, **self.args)

    def open(self, path, create=False):
        return SyntheticStore(path, self.args["repo_id"], self.oracle, create=create)

    def seed(self, path, *, include_A=True):
        with self.open(path, create=True) as store:
            store.recover_for_test(SyntheticWitness(self.args["repo_id"], 0, None))
            for raw in self.initial:
                store.apply(raw)
            if include_A:
                assert store.apply(self.raw) == self.expected

    def query(self):
        return canonical(dict(schema_version="1.0", repo_id=self.args["repo_id"],
            request_id="synthetic-A-query", mode="current_registration", minimum_revision=6,
            target=self.request["target"]))


def test_reopen_query_retry_recheck_S_then_A(tmp_path):
    s = Scenario()
    path = tmp_path / "approval.sqlite"
    s.seed(path)
    before = rows(path)
    with s.open(path) as store:
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            store.query(s.query())
        s.calls.clear()
        store.recover_for_test(s.after)
        expected_calls = [("S", digest(s.initial[-1])), ("A", digest(s.raw))]
        assert s.calls == expected_calls
        for operation, raw in ((store.query, s.query()), (store.apply, s.raw)):
            s.calls.clear()
            s.harness.confirmed.clear()
            result = operation(raw)
            assert s.calls == expected_calls
            assert len(s.harness.confirmed) == 2
            current = result.get("current", result)
            assert current["effective_state"] == "effective"
            assert current["reasons"] == []
            assert current["allowed_operations"] == [] and current["diagnostic_only"] is True
    assert rows(path) == before
    assert len(before["events"]) == len(before["requests"]) == 6


@pytest.mark.parametrize("entry", ["recover", "query", "retry"])
@pytest.mark.parametrize("layer", ["history", "freeze", "candidate", "approver", "evidence",
    "field_confirmation", "HA_confirmation", "original_message", "HA_message", "HA_verifier"])
def test_A_replay_rechecks_materials_and_latches(tmp_path, entry, layer):
    s = Scenario()
    path = tmp_path / "approval.sqlite"
    s.seed(path)
    before = rows(path)
    good = dict(s.args)
    with s.open(path) as store:
        if entry != "recover":
            store.recover_for_test(s.after)
        if layer in ("history", "evidence"):
            s.args["fetch_history" if layer == "history" else "resolve"] = lambda *v: b"changed"
        elif layer in ("freeze", "candidate", "approver"):
            s.args[layer + "_raw"] = b"{}"
        else:
            slot = "field_check" if layer in ("field_confirmation", "original_message") else "confirmation_check"
            source = s.args[slot]
            if layer in ("field_confirmation", "HA_confirmation"):
                s.args[slot] = replace(source, confirm=lambda *v: False)
            elif layer == "HA_verifier":
                s.args[slot] = replace(source, verifier_raw=b"{}")
            else:
                s.args[slot] = replace(source, messages=(replace(source.messages[0], fetch=lambda: b"changed"),))
        s.calls.clear()
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            if entry == "recover":
                store.recover_for_test(s.after)
            elif entry == "query":
                store.query(s.query())
            else:
                store.apply(s.raw)
        # S replay succeeds; the A composition itself rejects the changed material.
        assert s.calls == [("S", digest(s.initial[-1])), ("A", digest(s.raw))]
        assert rows(path) == before
        s.args = good
        for operation, raw in ((store.query, s.query()), (store.apply, s.raw)):
            with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
                operation(raw)
        store.recover_for_test(s.after)
        assert store.query(s.query())["effective_state"] == "effective"
    assert rows(path) == before


@pytest.mark.parametrize("entry", ["recover", "query", "retry"])
def test_S_confirmation_loss_blocks_before_A(tmp_path, entry):
    s = Scenario()
    path = tmp_path / "approval.sqlite"
    s.seed(path)
    before = rows(path)
    with s.open(path) as store:
        if entry != "recover":
            store.recover_for_test(s.after)
        s.harness.sargs["confirm"] = lambda *v: False
        s.calls.clear()
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            if entry == "recover":
                store.recover_for_test(s.after)
            elif entry == "query":
                store.query(s.query())
            else:
                store.apply(s.raw)
        assert s.calls == [("S", digest(s.initial[-1]))]
        assert rows(path) == before


@pytest.mark.parametrize("index", range(5))
@pytest.mark.parametrize("action", ["PAUSE", "REVOKE"])
def test_dependency_block_and_latch_survive_A_reopen(tmp_path, index, action):
    s = Scenario()
    path = tmp_path / "approval.sqlite"
    target = s.request["dependencies"][index]["object"]
    node = next(n for n in s.model.snapshot()["nodes"] if n["object"] == target)
    expected = s.harness.admin(target, action, dependencies=node["dependencies"])
    change = canonical(s.model.snapshot()["events"][-1]["request"])
    witness = s.witness()
    s.seed(path)
    with s.open(path) as store:
        store.recover_for_test(s.after)
        assert store.apply(change) == expected
    before = rows(path)
    with s.open(path) as store:
        store.recover_for_test(witness)
        reasons = sorted(["DEPENDENCY_PAUSED" if action == "PAUSE" else "DEPENDENCY_REVOKED",
                          "RECONFIRMATION_REQUIRED"])
        for operation, raw in ((store.query, s.query()), (store.apply, s.raw)):
            s.calls.clear()
            result = operation(raw)
            assert s.calls == [("S", digest(s.initial[-1])), ("A", digest(s.raw))]
            current = result.get("current", result)
            assert current["reasons"] == reasons
            assert current["effective_state"] == "blocked"
            assert current["revision"] == 7
            assert current["allowed_operations"] == []
            if "current" in result:
                assert result["event_revision"] == 6
    assert rows(path) == before


@pytest.mark.parametrize("stage", ["after_event", "after_current", "after_request", "before_commit", "after_commit"])
def test_A_commit_fault_independent_witness_and_retry(tmp_path, stage):
    s = Scenario()
    path = tmp_path / "approval.sqlite"
    s.seed(path, include_A=False)
    before = rows(path)
    triggered = []
    def fail(point):
        if point == stage:
            triggered.append(point)
            raise RuntimeError("synthetic A commit fault")
    with s.open(path) as store:
        store.recover_for_test(s.before)
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            store.apply(s.raw, fault=fail)
        assert triggered == [stage]
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            store.query(s.query())
    committed = stage == "after_commit"
    persisted = rows(path)
    assert len(persisted["events"]) == (6 if committed else 5)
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
        assert len(rows(path)["events"]) == len(rows(path)["requests"]) == 6
