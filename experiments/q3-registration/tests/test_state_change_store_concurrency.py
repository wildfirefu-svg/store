"""Controlled threads on one synthetic store, not OS or peer isolation."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from threading import Event, local

import pytest

from q3_registry_protocol import ProtocolError, canonical, decode_json
from test_state_change_store import Scenario
from test_store import rows


@pytest.mark.parametrize("first_action", ["REINSTATE", "REVOKE"])
def test_store_restore_revoke_serializes_checked_sources_and_transaction(first_action, tmp_path):
    s = Scenario([("REGISTER", "x", (), (), 1), ("PAUSE", "x", (), (), 1)])
    restore = canonical(s.h.prepare("REINSTATE", "x", [2]))
    revoke = canonical(s.h.prepare("REVOKE", "x"))
    first, second = (restore, revoke) if first_action == "REINSTATE" else (revoke, restore)
    expected = s.h.registry.apply(first)  # Independent memory expectation, not a DB witness.
    expected_current, expected_head = s.h.registry.query(s.query()), s.witness()
    path = tmp_path / "competition.sqlite"
    s.seed(path)
    before = rows(path)
    entered, release, attempted = Event(), Event(), Event()
    worker = local()
    blocked, transaction_state, trace = [], [], []
    calls = {"first": [], "second": []}
    stages = {"first": [], "second": []}
    with s.open(path) as store:
        store.recover_for_test(s.heads[2])
        real_mutex = store._mutex

        class ObservedMutex:
            def __enter__(self):
                depth = getattr(worker, "depth", 0)
                worker.depth = depth + 1
                if getattr(worker, "name", None) == "second" and depth == 0:
                    acquired = real_mutex.acquire(blocking=False)
                    blocked.append(not acquired)
                    attempted.set()  # Report the actual acquisition, not submission timing.
                    if not acquired:
                        real_mutex.acquire()
                else:
                    real_mutex.acquire()
                return self

            def __exit__(self, *exc):
                worker.depth -= 1
                real_mutex.release()

        def sql(statement):
            if statement in ("BEGIN IMMEDIATE", "COMMIT", "ROLLBACK"):
                trace.append((getattr(worker, "name", "main"), statement))

        def oracle(request):
            raw = canonical(request)
            name = getattr(worker, "name", "main")
            if name in calls:
                calls[name].append(raw)
            decision = s.oracle(request)  # Sources and assessment must finish before parking.
            if name == "first" and raw == first:
                transaction_state.append(store._db.in_transaction)
                entered.set()
                assert release.wait(timeout=5), "first transaction release missing"
            return decision

        def run(name, raw):
            worker.name = name
            try:
                return store.apply(raw, fault=lambda point: stages[name].append(point))
            except ProtocolError as error:
                return error.code

        store._mutex = ObservedMutex()
        store._oracle = oracle
        store._db.set_trace_callback(sql)
        s.clear_calls()
        with ThreadPoolExecutor(max_workers=2) as pool:
            first_future = pool.submit(run, "first", first)
            try:
                assert entered.wait(timeout=5), "first request did not reach checked source boundary"
                second_future = pool.submit(run, "second", second)
                assert attempted.wait(timeout=5), "second did not attempt a real store lock"
                if blocked == [False]:
                    # Lock-deletion mutant: finish its nested-BEGIN failure before releasing first.
                    second_future.result(timeout=5)
                assert calls == {"first": [*s.raws, first], "second": []}
                assert len(s.confirmations) == 2 and transaction_state == [True]
                assert rows(path) == before  # Winner has checked sources but has not written yet.
            finally:
                release.set()
            first_result = first_future.result(timeout=5)
            second_result = second_future.result(timeout=5)
        assert first_result == expected
        assert second_result == "REVISION_CONFLICT"
        assert blocked == [True] and transaction_state == [True]
        assert calls == {"first": [*s.raws, first], "second": [*s.raws, first]}
        assert [raw for raw, _ in s.h.assess_calls] == [s.raws[1], first, s.raws[1], first]
        assert len(s.confirmations) == 4  # Loser replays history; it never assesses its own request.
        assert trace == [("first", "BEGIN IMMEDIATE"), ("first", "COMMIT"),
                         ("second", "BEGIN IMMEDIATE"), ("second", "ROLLBACK")]
        assert stages == {"first": ["after_event", "after_current", "after_request", "before_commit", "after_commit"],
                          "second": []}
        persisted = rows(path)
        events = [decode_json(row[1]) for row in persisted["events"]]
        assert persisted["events"][:2] == before["events"]
        assert [e["revision"] for e in events] == [1, 2, 3]
        assert events[-1]["request"] == decode_json(first)
        assert persisted["events"][-1][2] == expected["event_sha256"]
        assert all(e["request"] != decode_json(second) for e in events)
        assert len(persisted["requests"]) == 3 and persisted["meta"][0][3] == 3
        assert store.query(s.query()) == expected_current
    with s.open(path) as store:
        with pytest.raises(ProtocolError, match="explicit recovery required"):
            store.query(s.query())
        store.recover_for_test(expected_head)
        assert store.query(s.query()) == expected_current
        assert rows(path) == persisted
        if first_action == "REINSTATE":
            fresh_revoke = canonical(s.h.prepare("REVOKE", "x"))
            expected_revoke = s.h.registry.apply(fresh_revoke)
            assert store.apply(fresh_revoke) == expected_revoke
            late_rows = rows(path)
            retry = store.apply(restore)
            assert retry["event_revision"] == 3 and retry["event_sha256"] == expected["event_sha256"]
            assert retry["current"]["revision"] == 4 and retry["current"]["reasons"] == ["SELF_REVOKED"]
            assert retry["current"]["allowed_operations"] == []
            assert rows(path) == late_rows
        else:
            assert expected_current["reasons"] == ["SELF_REVOKED"]
