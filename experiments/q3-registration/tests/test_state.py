from __future__ import annotations

from copy import deepcopy
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from threading import Barrier, Event, local

import pytest

import q3_registry_state as state_module
from q3_registry_protocol import ProtocolError, canonical
from q3_registry_state import SyntheticDecision, SyntheticRegistry


def obj(name):
    return {"kind": "A", "sha256": sha256(name.encode()).hexdigest()}


def dep(name, generation=1):
    return {"object": obj(name), "generation": generation}


class Harness:
    def __init__(self):
        self.decisions = {}
        self.calls = []
        self.registry = SyntheticRegistry("synthetic:q3", self.verify)
        self.sequence = 0

    def verify(self, request):
        digest = sha256(canonical(request)).hexdigest()
        self.calls.append(digest)
        return self.decisions.get(digest)

    def prepare(self, action, name, inv=(), dependencies=(), generation=1, authorize=True):
        self.sequence += 1
        request = dict(schema_version="1.0", request_id=f"test-{self.sequence}",
                       repo_id="synthetic:q3", expected_revision=self.registry.revision,
                       action=action, target=obj(name), generation=generation,
                       invalidations=list(inv), dependencies=sorted(deepcopy(list(dependencies)),
                           key=lambda d: (d["object"]["kind"], d["object"]["sha256"], d["generation"])),
                       decision_checks=[sha256(f"check-{self.sequence}".encode()).hexdigest()])
        digest = sha256(canonical(request)).hexdigest()
        if authorize:
            self.decisions[digest] = SyntheticDecision(digest, self.registry.revision,
                                                       tuple(request["decision_checks"]))
        return request

    def send(self, *args, **kwargs):
        return self.registry.apply(canonical(self.prepare(*args, **kwargs)))

    def q(self, name):
        return self.registry.query(canonical(dict(schema_version="1.0", request_id="test-query",
            repo_id="synthetic:q3", mode="current_registration", minimum_revision=0, target=obj(name))))


def assert_state(h, name, local, generation, reasons):
    result = h.q(name)
    assert result["local_state"] == local
    assert result["generation"] == generation
    assert result["reasons"] == sorted(reasons)
    assert result["revision"] == h.registry.revision
    assert result["effective_state"] == ("blocked" if reasons else "effective")
    assert result["allowed_operations"] == []
    assert result["diagnostic_only"] is True
    return result


def reject_without_change(h, request, code):
    before = h.registry.snapshot()
    with pytest.raises(ProtocolError, match=code):
        h.registry.apply(canonical(request))
    assert h.registry.snapshot() == before


def test_gr17_empty_register_and_snapshot_cannot_mutate_model():
    h = Harness()
    result = assert_state(h, "x", "absent", None, ["NOT_REGISTERED"])
    assert result["dependencies"] == []
    h.send("REGISTER", "x")
    assert_state(h, "x", "active", 1, [])
    snapshot = h.registry.snapshot()
    snapshot["events"].clear()
    assert len(h.registry.snapshot()["events"]) == 1


@pytest.mark.parametrize("action,paused", [("PAUSE", False), ("REVOKE", False), ("REVOKE", True)])
def test_gr04_05_empty_gate(action, paused):
    h = Harness()
    h.send("REGISTER", "x")
    if paused:
        h.send("PAUSE", "x")
    bad = h.prepare(action, "x", inv=[1])
    reject_without_change(h, bad, "empty invalidations")
    h.send(action, "x")
    assert_state(h, "x", "paused" if action == "PAUSE" else "revoked", 1,
                 ["SELF_PAUSED" if action == "PAUSE" else "SELF_REVOKED"])


@pytest.mark.parametrize("inv", [[], [1], [3], [2, 3], [2, 2]])
def test_gr18a_bad_self_recovery(inv):
    h = Harness()
    h.send("REGISTER", "x")
    h.send("PAUSE", "x")
    request = h.prepare("REINSTATE", "x", inv)
    reject_without_change(h, request, "FORMAT_INVALID" if inv == [2, 2] else "DECISION_NOT_FRESH")


def test_gr18c_old_pause_and_old_decision_are_separate_gates():
    h = Harness()
    h.send("REGISTER", "x")
    h.send("PAUSE", "x")  # 2
    h.send("REINSTATE", "x", [2])
    h.send("PAUSE", "x")  # 4
    reject_without_change(h, h.prepare("REINSTATE", "x", [2]), "exact invalidations")
    request = h.prepare("REINSTATE", "x", [4])
    digest = sha256(canonical(request)).hexdigest()
    h.decisions[digest] = SyntheticDecision(digest, 2, tuple(request["decision_checks"]))
    reject_without_change(h, request, "new decision")
    assert digest in h.calls
    h.send("REINSTATE", "x", [4])
    assert_state(h, "x", "active", 1, [])


@pytest.mark.parametrize("after_pause", ["REINSTATE", "REVOKE"])
def test_gr18_full_body_path_never_latches_self(after_pause):
    h = Harness()
    h.send("REGISTER", "x")
    assert_state(h, "x", "active", 1, [])
    h.send("PAUSE", "x")
    assert_state(h, "x", "paused", 1, ["SELF_PAUSED"])
    node = h.registry.snapshot()["nodes"][0]
    assert node["locks"] == [] and node["pause"] == 2
    h.send(after_pause, "x", [2] if after_pause == "REINSTATE" else [])
    assert_state(h, "x", "active" if after_pause == "REINSTATE" else "revoked", 1,
                 [] if after_pause == "REINSTATE" else ["SELF_REVOKED"])
    node = h.registry.snapshot()["nodes"][0]
    assert node["locks"] == [] and node["pause"] is None
    assert node["revoke"] == (None if after_pause == "REINSTATE" else 3)


def test_gr19_dependency_recovery_does_not_clear_downstream():
    h = Harness()
    h.send("REGISTER", "y")
    h.send("REGISTER", "x", dependencies=[dep("y")])
    h.send("PAUSE", "y")  # 3
    assert_state(h, "x", "active", 1, ["DEPENDENCY_PAUSED", "RECONFIRMATION_REQUIRED"])
    h.send("REINSTATE", "y", [3])
    assert_state(h, "x", "active", 1, ["RECONFIRMATION_REQUIRED"])
    h.send("REINSTATE", "x", [3], dependencies=[dep("y")])
    assert_state(h, "x", "active", 1, [])


def test_gr18b_and_gr20b_complete_self_and_dependency_locks():
    h = Harness()
    h.send("REGISTER", "y")
    h.send("REGISTER", "x", dependencies=[dep("y")])
    h.send("PAUSE", "y")  # 3
    h.send("REVOKE", "y")  # 4
    h.send("PAUSE", "x", dependencies=[dep("y")])  # 5
    h.send("REAUTHORIZE", "y", [4])
    for wrong in ([3, 4], [5], [3, 5], [4, 5], [3, 4, 5, 6]):
        reject_without_change(h, h.prepare("REINSTATE", "x", wrong, [dep("y", 2)]),
                              "DECISION_NOT_FRESH")
    h.send("REVOKE", "x", dependencies=[dep("y")])  # 7
    for wrong in ([7], [3, 7], [4, 7], [3, 4, 5, 7]):
        reject_without_change(h, h.prepare("REAUTHORIZE", "x", wrong, [dep("y", 2)]),
                              "DECISION_NOT_FRESH")
    h.send("REAUTHORIZE", "x", [3, 4, 7], [dep("y", 2)])
    assert_state(h, "x", "active", 2, [])


def test_gr20_generation_binding_and_rebind():
    h = Harness()
    h.send("REGISTER", "y")
    h.send("REGISTER", "x", dependencies=[dep("y")])
    h.send("REVOKE", "y")  # 3
    h.send("REAUTHORIZE", "y", [3])
    assert_state(h, "x", "active", 1, ["DEPENDENCY_REVOKED", "RECONFIRMATION_REQUIRED"])
    reject_without_change(h, h.prepare("REINSTATE", "x", [3], [dep("y")]), "REVIEW_BLOCKED")
    h.send("REINSTATE", "x", [3], [dep("y", 2)])
    assert_state(h, "x", "active", 1, [])


@pytest.mark.parametrize("wrong", [[3, 5], [3, 7], [5, 7], [7], [3, 5, 6, 7]])
def test_gr18b_exact_self_and_dependency_reinstate(wrong):
    h = Harness()
    deps = [dep("y")]
    h.send("REGISTER", "y")
    h.send("REGISTER", "x", dependencies=deps)
    h.send("PAUSE", "y")  # 3
    h.send("REINSTATE", "y", [3])
    h.send("PAUSE", "y")  # 5
    h.send("REINSTATE", "y", [5])
    h.send("PAUSE", "x", dependencies=deps)  # 7
    assert_state(h, "y", "active", 1, [])
    assert_state(h, "x", "paused", 1, ["SELF_PAUSED", "RECONFIRMATION_REQUIRED"])
    node = next(n for n in h.registry.snapshot()["nodes"] if n["object"] == obj("x"))
    assert node["locks"] == [3, 5] and node["pause"] == 7

    bad = h.prepare("REINSTATE", "x", wrong, deps)
    calls = len(h.calls)
    reject_without_change(h, bad, "DECISION_NOT_FRESH: exact invalidations required")
    assert len(h.calls) == calls  # Exact-set gate precedes the decision oracle.
    assert_state(h, "x", "paused", 1, ["SELF_PAUSED", "RECONFIRMATION_REQUIRED"])

    good = h.prepare("REINSTATE", "x", [3, 5, 7], deps)
    result = h.registry.apply(canonical(good))
    assert len(h.calls) == calls + 1
    assert result["event_revision"] == 8
    assert_state(h, "x", "active", 1, [])
    node = next(n for n in h.registry.snapshot()["nodes"] if n["object"] == obj("x"))
    assert node["locks"] == [] and node["pause"] is None
    assert node["dependencies"] == deps


@pytest.mark.parametrize("case", ["omit-first", "omit-last", "wrong", "old-decision",
                                  "no-decision", "unsorted", "duplicate"])
def test_gr22_independent_rejection_then_complete_recovery(case):
    h = Harness()
    deps = [dep("y")]
    h.send("REGISTER", "y")
    h.send("REGISTER", "x", dependencies=deps)
    h.send("PAUSE", "y")  # 3
    h.send("REINSTATE", "y", [3])
    h.send("PAUSE", "y")  # 5
    h.send("REINSTATE", "y", [5])
    assert_state(h, "y", "active", 1, [])
    assert_state(h, "x", "active", 1, ["RECONFIRMATION_REQUIRED"])
    node = next(n for n in h.registry.snapshot()["nodes"] if n["object"] == obj("x"))
    assert node["locks"] == [3, 5] and node["pause"] is None

    inv = {"omit-first": [5], "omit-last": [3], "wrong": [3, 4],
           "unsorted": [5, 3], "duplicate": [3, 5, 5]}.get(case, [3, 5])
    request = h.prepare("REINSTATE", "x", inv, deps, authorize=case != "no-decision")
    digest = sha256(canonical(request)).hexdigest()
    if case == "old-decision":
        h.decisions[digest] = SyntheticDecision(digest, 3, tuple(request["decision_checks"]))
    calls = len(h.calls)
    if case in ("unsorted", "duplicate"):
        error = "FORMAT_INVALID"
    elif case == "old-decision":
        error = "DECISION_NOT_FRESH: new decision required"
    elif case == "no-decision":
        error = "APPROVAL_INVALID: missing or misbound synthetic decision"
    else:
        error = "DECISION_NOT_FRESH: exact invalidations required"
    reject_without_change(h, request, error)
    assert h.calls[calls:] == ([digest] if case in ("old-decision", "no-decision") else [])
    assert_state(h, "x", "active", 1, ["RECONFIRMATION_REQUIRED"])

    result = h.send("REINSTATE", "x", [3, 5], deps)
    assert result["event_revision"] == 7
    assert_state(h, "x", "active", 1, [])
    node = next(n for n in h.registry.snapshot()["nodes"] if n["object"] == obj("x"))
    assert node["locks"] == [] and node["dependencies"] == deps


def test_gr20a_c_old_pause_excluded_and_old_revoke_cannot_reauthorize():
    h = Harness()
    h.send("REGISTER", "x")
    h.send("PAUSE", "x")  # 2
    h.send("REVOKE", "x")  # 3
    for inv in ([], [1], [2], [2, 3]):
        reject_without_change(h, h.prepare("REAUTHORIZE", "x", inv), "DECISION_NOT_FRESH")
    h.send("REAUTHORIZE", "x", [3])  # 4
    h.send("REVOKE", "x", generation=2)  # 5
    reject_without_change(h, h.prepare("REAUTHORIZE", "x", [3], generation=2), "DECISION_NOT_FRESH")
    h.send("REAUTHORIZE", "x", [5], generation=2)
    assert_state(h, "x", "active", 3, [])


def test_gr21_transitive_multicause_diamond_dedup():
    h = Harness()
    h.send("REGISTER", "y")
    h.send("REGISTER", "z")
    h.send("REGISTER", "middle", dependencies=[dep("y")])
    deps = [dep("y"), dep("z"), dep("middle")]
    h.send("REGISTER", "x", dependencies=deps)
    h.send("PAUSE", "y")  # 5
    h.send("REVOKE", "z")  # 6
    h.send("PAUSE", "x", dependencies=deps)
    assert_state(h, "x", "paused", 1, ["SELF_PAUSED", "DEPENDENCY_PAUSED",
                 "DEPENDENCY_REVOKED", "RECONFIRMATION_REQUIRED"])
    snap = h.registry.snapshot()
    node = next(n for n in snap["nodes"] if n["object"] == obj("x"))
    assert node["locks"] == [5, 6]
    assert len(h.registry.snapshot()["events"]) == 7  # No invented invalidation events.


def test_gr20_historical_generations_and_locks_survive_reauthorization():
    h = Harness()
    h.send("REGISTER", "y")
    h.send("REGISTER", "x", dependencies=[dep("y")])
    h.send("PAUSE", "y")  # 3
    h.send("REVOKE", "y")  # 4
    assert_state(h, "x", "active", 1, ["DEPENDENCY_REVOKED", "RECONFIRMATION_REQUIRED"])
    h.send("PAUSE", "x", dependencies=[dep("y")])  # 5
    h.send("REVOKE", "x", dependencies=[dep("y")])  # 6
    historical = h.registry.snapshot()
    x1 = next(n for n in historical["nodes"] if n["object"] == obj("x"))
    assert x1["locks"] == [3, 4] and x1["pause"] is None and x1["revoke"] == 6
    h.send("REAUTHORIZE", "y", [4])
    assert_state(h, "x", "revoked", 1,
                 ["SELF_REVOKED", "DEPENDENCY_REVOKED", "RECONFIRMATION_REQUIRED"])
    reject_without_change(h, h.prepare("REAUTHORIZE", "x", [3, 4, 6], [dep("y")]),
                          "REVIEW_BLOCKED")
    h.send("REAUTHORIZE", "x", [3, 4, 6], [dep("y", 2)])
    assert_state(h, "x", "active", 2, [])
    snapshot = h.registry.snapshot()
    for old in historical["nodes"]:
        assert old in snapshot["nodes"]  # Full old nodes, not just object names.
    assert snapshot["events"][:6] == historical["events"]
    h.send("REVOKE", "x", dependencies=[dep("y", 2)], generation=2)  # 9
    second_history = h.registry.snapshot()
    reject_without_change(h, h.prepare("REAUTHORIZE", "x", [6], [dep("y", 2)], generation=2),
                          "DECISION_NOT_FRESH: exact invalidations required")
    h.send("REAUTHORIZE", "x", [9], [dep("y", 2)], generation=2)
    assert_state(h, "x", "active", 3, [])
    final = h.registry.snapshot()
    assert all(n in final["nodes"] for n in second_history["nodes"])
    assert final["events"][:9] == second_history["events"]
    assert len(final["nodes"]) == 5  # y generations 1/2 and x generations 1/2/3.


@pytest.mark.parametrize("restore", ["REINSTATE", "REAUTHORIZE"])
@pytest.mark.parametrize("target", ["x", "y"])
@pytest.mark.parametrize("invalidate", ["PAUSE", "REVOKE"])
def test_gr23_recovery_retry_preserves_later_invalidation(restore, target, invalidate):
    h = Harness()
    deps = [dep("y")]
    h.send("REGISTER", "y")
    h.send("REGISTER", "x", dependencies=deps)
    h.send("PAUSE" if restore == "REINSTATE" else "REVOKE", "x", dependencies=deps)
    request = h.prepare(restore, "x", [3], deps)
    first = h.registry.apply(canonical(request))
    generation = 1 if restore == "REINSTATE" else 2
    assert first["event_revision"] == 4
    assert_state(h, "x", "active", generation, [])
    if target == "x":
        h.send(invalidate, "x", dependencies=deps, generation=generation)
        reasons = ["SELF_PAUSED" if invalidate == "PAUSE" else "SELF_REVOKED"]
        local = "paused" if invalidate == "PAUSE" else "revoked"
    else:
        h.send(invalidate, "y")
        reasons = ["DEPENDENCY_PAUSED" if invalidate == "PAUSE" else "DEPENDENCY_REVOKED",
                   "RECONFIRMATION_REQUIRED"]
        local = "active"
    current = assert_state(h, "x", local, generation, reasons)
    before = h.registry.snapshot()
    calls = len(h.calls)
    second = h.registry.apply(canonical(request))
    assert h.registry.snapshot() == before
    assert len(h.calls) == calls  # A diagnostic retry is not a new recovery decision.
    for field in ("request_id", "request_sha256", "event_revision", "event_sha256"):
        assert second[field] == first[field]
    for field in ("revision", "generation", "local_state", "effective_state", "reasons",
                  "dependencies", "allowed_operations", "diagnostic_only"):
        assert second["current"][field] == current[field]
    assert second["current"]["revision"] == 5 > first["current"]["revision"]
    node = next(n for n in before["nodes"]
                if n["object"] == obj("x") and n["generation"] == generation)
    assert node["locks"] == ([5] if target == "y" else [])


def test_gr22_multiple_invalidations_and_gr23_retry_no_unlock():
    h = Harness()
    h.send("REGISTER", "y")
    deps = [dep("y")]
    h.send("REGISTER", "x", dependencies=deps)
    h.send("PAUSE", "y")  # 3
    h.send("REINSTATE", "y", [3])
    h.send("PAUSE", "y")  # 5
    h.send("REINSTATE", "y", [5])
    reject_without_change(h, h.prepare("REINSTATE", "x", [3], deps), "DECISION_NOT_FRESH")
    request = h.prepare("REINSTATE", "x", [3, 5], deps)
    first = h.registry.apply(canonical(request))
    h.send("PAUSE", "y")
    second = h.registry.apply(canonical(request))
    assert second["event_revision"] == first["event_revision"]
    assert second["event_sha256"] == first["event_sha256"]
    assert second["current"]["revision"] > first["current"]["revision"]
    assert second["current"]["reasons"] == ["DEPENDENCY_PAUSED", "RECONFIRMATION_REQUIRED"]


def test_gr07_08_concurrency_and_idempotency():
    h = Harness()
    initial = h.prepare("REGISTER", "x")
    h.registry.apply(canonical(initial))
    one = h.prepare("PAUSE", "x")
    two = h.prepare("REVOKE", "x")
    barrier = Barrier(2)

    def run(request):
        barrier.wait(timeout=5)
        try:
            h.registry.apply(canonical(request))
            return "accepted"
        except ProtocolError as error:
            return error.code

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run, (one, two)))
    assert sorted(results) == ["REVISION_CONFLICT", "accepted"]
    assert h.registry.revision == 2
    retry = h.registry.apply(canonical(initial))
    assert retry["event_revision"] == 1
    assert retry["current"]["local_state"] in ("paused", "revoked")
    altered = {**initial, "expected_revision": 2}
    reject_without_change(h, altered, "REQUEST_ID_CONFLICT")


def test_gr07_restoration_then_revocation_and_reverse():
    for revoke_first in (False, True):
        h = Harness()
        h.send("REGISTER", "x")
        h.send("PAUSE", "x")
        old_restore = h.prepare("REINSTATE", "x", [2])
        if revoke_first:
            h.send("REVOKE", "x")
            reject_without_change(h, old_restore, "REVISION_CONFLICT")
        else:
            h.registry.apply(canonical(old_restore))
            h.send("REVOKE", "x")
        assert_state(h, "x", "revoked", 1, ["SELF_REVOKED"])


@pytest.mark.parametrize("first_action", ["REINSTATE", "REVOKE"])
def test_gr07_controlled_restore_revoke_lock_order(first_action):
    h = Harness()
    h.send("REGISTER", "x")
    h.send("PAUSE", "x")
    restore = h.prepare("REINSTATE", "x", [2])
    revoke = h.prepare("REVOKE", "x")
    first, second = (restore, revoke) if first_action == "REINSTATE" else (revoke, restore)
    entered, release, attempted = Event(), Event(), Event()
    worker = local()
    real_mutex = h.registry._mutex
    blocked = []
    oracle_entries = []

    class ObservedMutex:
        def __enter__(self):
            if getattr(worker, "name", None) == "second":
                acquired = real_mutex.acquire(blocking=False)
                blocked.append(not acquired)
                attempted.set()  # The actual acquire attempt has happened.
                if not acquired:
                    real_mutex.acquire()
            else:
                real_mutex.acquire()
            return self

        def __exit__(self, *exc):
            real_mutex.release()

    def oracle(request):
        oracle_entries.append(request["request_id"])
        if getattr(worker, "name", None) == "first":
            entered.set()
            assert release.wait(timeout=5), "first request release missing"
        elif getattr(worker, "name", None) == "second":
            attempted.set()  # A lock-deletion mutant reaches here instead.
        return h.verify(request)

    def run(name, request):
        worker.name = name
        try:
            return h.registry.apply(canonical(request))
        except ProtocolError as error:
            return error.code

    h.registry._mutex = ObservedMutex()
    h.registry._oracle = oracle
    with ThreadPoolExecutor(max_workers=2) as pool:
        first_future = pool.submit(run, "first", first)
        try:
            assert entered.wait(timeout=5), "first request did not reach oracle"
            second_future = pool.submit(run, "second", second)
            assert attempted.wait(timeout=5), "second request did not attempt entry"
        finally:
            release.set()  # Never leave the first worker parked on assertion failure.
        first_result = first_future.result(timeout=5)
        second_result = second_future.result(timeout=5)
    assert first_result["event_revision"] == 3
    assert second_result == "REVISION_CONFLICT"
    assert blocked == [True]
    assert oracle_entries == [first["request_id"]]
    assert h.registry.revision == 3
    if first_action == "REINSTATE":
        assert first_result["current"]["reasons"] == []
        # The old revoke conflicts; a fresh, applicable revoke must still win.
        h.send("REVOKE", "x")
        assert h.registry.revision == 4
        retry = h.registry.apply(canonical(restore))
        assert retry["event_revision"] == 3
        assert retry["current"]["reasons"] == ["SELF_REVOKED"]
        assert h.registry.revision == 4
    else:
        assert first_result["current"]["reasons"] == ["SELF_REVOKED"]
    assert_state(h, "x", "revoked", 1, ["SELF_REVOKED"])
    events = h.registry.snapshot()["events"]
    assert [e["revision"] for e in events] == list(range(1, h.registry.revision + 1))
    assert events[2]["request"]["request_id"] == first["request_id"]
    assert all(e["request"]["request_id"] != second["request_id"] for e in events)


def test_missing_or_misbound_synthetic_decision():
    h = Harness()
    request = h.prepare("REGISTER", "x", authorize=False)
    reject_without_change(h, request, "APPROVAL_INVALID")
    digest = sha256(canonical(request)).hexdigest()
    h.decisions[digest] = SyntheticDecision("0" * 64, 0, tuple(request["decision_checks"]))
    reject_without_change(h, request, "APPROVAL_INVALID")


def test_dependency_omission_cycle_missing_and_illegal_transition():
    h = Harness()
    h.send("REGISTER", "y")
    h.send("REGISTER", "x", dependencies=[dep("y")])
    reject_without_change(h, h.prepare("PAUSE", "x"), "SCOPE_MISMATCH")
    h.send("PAUSE", "x", dependencies=[dep("y")])
    reject_without_change(h, h.prepare("REGISTER", "x"), "STATE_TRANSITION_INVALID")
    reject_without_change(h, h.prepare("PAUSE", "x", dependencies=[dep("y")]), "STATE_TRANSITION_INVALID")
    reject_without_change(h, h.prepare("REGISTER", "unknown", dependencies=[dep("missing")]), "RECOVERY_REQUIRED")
    reject_without_change(h, h.prepare("REGISTER", "self", dependencies=[dep("self")]), "SCOPE_MISMATCH")


def test_experimental_repo_only():
    with pytest.raises(ProtocolError):
        SyntheticRegistry("production", lambda request: None)


def test_transitive_only_invalidation_is_not_lost():
    h = Harness()
    h.send("REGISTER", "y")
    h.send("REGISTER", "middle", dependencies=[dep("y")])
    h.send("REGISTER", "x", dependencies=[dep("middle")])
    h.send("PAUSE", "y")
    assert_state(h, "x", "active", 1, ["DEPENDENCY_PAUSED", "RECONFIRMATION_REQUIRED"])


def test_gr24_missing_dependency_is_error_not_absent_or_empty_reasons():
    h = Harness()
    h.send("REGISTER", "y")
    h.send("REGISTER", "x", dependencies=[dep("y")])
    assert_state(h, "x", "active", 1, [])  # Same fixture positive control.
    key = ("A", obj("y")["sha256"])
    removed = h.registry._nodes.pop((key, 1))  # Deliberate corruption injection.
    assert removed.local == "active" and (key, 1) not in h.registry._nodes
    with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
        h.q("x")


@pytest.mark.parametrize("action", ["PAUSE", "REVOKE"])
def test_gr24_query_snapshot_stays_at_one_revision(monkeypatch, action):
    h = Harness()
    h.send("REGISTER", "y")
    h.send("REGISTER", "x", dependencies=[dep("y")])
    expected = assert_state(h, "x", "active", 1, [])
    mutation = h.prepare(action, "y")
    entered, release, attempted = Event(), Event(), Event()
    worker = local()
    real_mutex, real_reasons = h.registry._mutex, state_module._reasons
    blocked, observations = [], []

    class ObservedMutex:
        def __enter__(self):
            if getattr(worker, "name", None) == "writer":
                acquired = real_mutex.acquire(blocking=False)
                blocked.append(not acquired)
                attempted.set()
                if not acquired:
                    real_mutex.acquire()
            else:
                real_mutex.acquire()
            return self

        def __exit__(self, *exc):
            real_mutex.release()

    def reasons(nodes, ref):
        result = real_reasons(nodes, ref)
        if getattr(worker, "name", None) == "reader" and ref == (("A", obj("x")["sha256"]), 1):
            observations.append(result[:])
            entered.set()  # Pause after reading reasons, before dependencies/revision.
            assert release.wait(timeout=5), "query release missing"
        return result

    def read():
        worker.name = "reader"
        return h.q("x")

    def write():
        worker.name = "writer"
        return h.registry.apply(canonical(mutation))

    h.registry._mutex = ObservedMutex()
    monkeypatch.setattr(state_module, "_reasons", reasons)
    with ThreadPoolExecutor(max_workers=2) as pool:
        reader = pool.submit(read)
        try:
            assert entered.wait(timeout=5), "query did not reach snapshot boundary"
            writer = pool.submit(write)
            assert attempted.wait(timeout=5), "writer did not attempt real lock"
            if blocked == [False]:
                # Without query locking, force the write to finish inside the read.
                writer.result(timeout=5)
        finally:
            release.set()
        response = reader.result(timeout=5)
        written = writer.result(timeout=5)
    assert observations == [[]]
    assert response == expected  # Entire response, not just an empty reasons array.
    assert blocked == [True]
    assert written["event_revision"] == 3
    current = assert_state(h, "x", "active", 1,
                          ["DEPENDENCY_PAUSED" if action == "PAUSE" else "DEPENDENCY_REVOKED",
                           "RECONFIRMATION_REQUIRED"])
    assert current["revision"] == 3
    assert current["dependencies"] == [{"object": obj("y"), "generation": 1,
        "local_state": "paused" if action == "PAUSE" else "revoked", "effective_state": "blocked"}]
    assert h.registry.snapshot()["events"][-1]["request"] == mutation


def test_event_chain_request_binding_and_response_identity():
    h = Harness()
    first = h.send("REGISTER", "x")
    second = h.send("PAUSE", "x")
    events = h.registry.snapshot()["events"]
    assert events[0]["previous_event_sha256"] is None
    assert events[1]["previous_event_sha256"] == sha256(canonical(events[0])).hexdigest()
    for event, response in zip(events, (first, second)):
        digest = sha256(canonical(event["request"])).hexdigest()
        assert response["request_sha256"] == event["request_sha256"] == digest
        assert response["current"]["request_sha256"] == digest
        assert response["event_sha256"] == sha256(canonical(event)).hexdigest()
        assert response["current"]["request_id"] == event["request"]["request_id"]


def test_changed_input_response_and_oracle_input_cannot_mutate_history():
    h = Harness()
    request = h.prepare("REGISTER", "x")
    response = h.registry.apply(canonical(request))
    before = h.registry.snapshot()
    request["target"]["sha256"] = "0" * 64
    response["current"]["target"]["sha256"] = "0" * 64
    assert h.registry.snapshot() == before


def test_query_requires_reached_minimum_revision():
    h = Harness()
    request = dict(schema_version="1.0", request_id="test-query", repo_id="synthetic:q3",
                   mode="current_registration", minimum_revision=1, target=obj("x"))
    with pytest.raises(ProtocolError, match="AUTHORITY_UNAVAILABLE"):
        h.registry.query(canonical(request))
