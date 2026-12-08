"""One-store thread snapshots with synthetic sources, not authenticated peers."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from threading import Event, local

import pytest

from q3_registry_protocol import ProtocolError, canonical, decode_json
from test_state import dep
from test_state_change_store import Scenario
from test_store import rows


@pytest.mark.parametrize("action", ["REINSTATE", "REVOKE"])
@pytest.mark.parametrize("first", ["query", "write"])
@pytest.mark.parametrize("dependency", [False, True])
def test_query_write_share_complete_transaction_snapshot(tmp_path, first, action, dependency):
    target = "y" if dependency else "x"
    steps = [("REGISTER", "y", (), (), 1), ("REGISTER", "x", (), [dep("y")], 1),
             ("PAUSE", "y", (), (), 1)] if dependency else [
        ("REGISTER", "x", (), (), 1), ("PAUSE", "x", (), (), 1)]
    s = Scenario(steps)
    revision = len(s.raws)
    query_raw = s.query()
    old_response = s.h.registry.query(query_raw)
    write_raw = canonical(s.h.prepare(action, target, [revision] if action == "REINSTATE" else []))
    expected_write = s.h.registry.apply(write_raw)  # Independent expectation before SQLite seed.
    new_response, head = s.h.registry.query(query_raw), s.witness()
    model_snapshot = s.h.registry.snapshot()
    if dependency:
        assert old_response["reasons"] == ["DEPENDENCY_PAUSED", "RECONFIRMATION_REQUIRED"]
        assert new_response["reasons"] == (["RECONFIRMATION_REQUIRED"] if action == "REINSTATE" else
                                           ["DEPENDENCY_REVOKED", "RECONFIRMATION_REQUIRED"])
        assert old_response["dependencies"][0]["local_state"] == "paused"
        assert new_response["dependencies"][0]["local_state"] == ("active" if action == "REINSTATE" else "revoked")
    path = tmp_path / "query-write.sqlite"
    s.seed(path)
    before = rows(path)
    second = "write" if first == "query" else "query"
    entered, release, attempted = Event(), Event(), Event()
    worker = local()
    blocked, boundary, trace = [], [], []
    calls, source_context, stages = {"query": [], "write": []}, [], []
    with s.open(path) as store:
        store.recover_for_test(s.heads[revision])
        real_mutex, real_model = store._mutex, store._session_model

        class ObservedMutex:
            def __enter__(self):
                depth = getattr(worker, "depth", 0)
                worker.depth = depth + 1
                if getattr(worker, "name", None) == second and depth == 0:
                    acquired = real_mutex.acquire(blocking=False)
                    blocked.append(not acquired)
                    attempted.set()  # Actual acquire attempt, not task submission.
                    if not acquired:
                        real_mutex.acquire()
                else:
                    real_mutex.acquire()
                return self

            def __exit__(self, *exc):
                worker.depth -= 1
                real_mutex.release()

        def park():
            boundary.append((store._db.in_transaction, worker.depth))
            entered.set()
            assert release.wait(timeout=5), "snapshot release missing"

        def load():
            model = real_model()
            if first == "query" and getattr(worker, "name", None) == "query":
                park()  # Validated old model, before response construction and COMMIT.
            return model

        def fault(point):
            stages.append(point)
            if first == "write" and point == "after_current":
                # Own connection sees a genuine partial four-table update; outsiders must not.
                assert store._db.execute("SELECT revision FROM meta").fetchall() == [(revision,)]
                assert store._db.execute("SELECT count(*) FROM events").fetchone() == (revision + 1,)
                assert store._db.execute("SELECT count(*) FROM requests").fetchone() == (revision,)
                cache = decode_json(store._db.execute("SELECT projection FROM current").fetchone()[0])
                assert cache["nodes"] == model_snapshot["nodes"]
                park()

        def oracle(request):
            name = getattr(worker, "name", None)
            if name in calls:
                calls[name].append(canonical(request))
                source_context.append((name, store._db.in_transaction, worker.depth))
            return s.oracle(request)

        def sql(statement):
            if statement in ("BEGIN", "BEGIN IMMEDIATE", "COMMIT", "ROLLBACK"):
                trace.append((getattr(worker, "name", "main"), statement))

        def run(name):
            worker.name = name
            try:
                return store.query(query_raw) if name == "query" else store.apply(write_raw, fault=fault)
            except ProtocolError as error:
                return error.code

        store._mutex, store._session_model, store._oracle = ObservedMutex(), load, oracle
        store._db.set_trace_callback(sql)
        s.clear_calls()
        with ThreadPoolExecutor(max_workers=2) as pool:
            first_future = pool.submit(run, first)
            try:
                assert entered.wait(timeout=5), "first did not reach snapshot boundary"
                second_future = pool.submit(run, second)
                assert attempted.wait(timeout=5), "second did not attempt store mutex"
                if blocked == [False]:
                    # Deletion mutant: let the overlapping BEGIN fail, not a scheduler timeout.
                    second_future.result(timeout=5)
                assert calls[second] == []
                assert calls[first] == ([*s.raws, write_raw] if first == "write" else s.raws)
                assert boundary == [(True, 1)]
                assert rows(path) == before  # Separate connection reads only committed four tables.
            finally:
                release.set()
            results = {first: first_future.result(timeout=5), second: second_future.result(timeout=5)}
        assert results["write"] == expected_write
        assert results["query"] == (old_response if first == "query" else new_response)
        assert blocked == [True] and boundary == [(True, 1)]
        assert all(transaction is True and depth == 1 for _, transaction, depth in source_context)
        assert calls == {"write": [*s.raws, write_raw],
                         "query": s.raws if first == "query" else [*s.raws, write_raw]}
        expected_assessments = [s.raws[-1], s.raws[-1], write_raw] if first == "query" else [s.raws[-1], write_raw] * 2
        assert [raw for raw, _ in s.h.assess_calls] == expected_assessments
        assert len(s.confirmations) == len(expected_assessments)
        assert trace == [(first, "BEGIN" if first == "query" else "BEGIN IMMEDIATE"), (first, "COMMIT"),
                         (second, "BEGIN" if second == "query" else "BEGIN IMMEDIATE"), (second, "COMMIT")]
        assert stages == ["after_event", "after_current", "after_request", "before_commit", "after_commit"]
        persisted = rows(path)
        assert persisted["meta"] == [(*before["meta"][0][:3], revision + 1)]
        assert persisted["events"][:revision] == before["events"]
        assert len(persisted["events"]) == revision + 1 and persisted["events"][-1][2] == expected_write["event_sha256"]
        assert decode_json(persisted["events"][-1][1])["request"] == decode_json(write_raw)
        assert sorted(persisted["requests"]) == sorted([*before["requests"], (
            expected_write["request_id"], expected_write["request_sha256"], revision + 1, expected_write["event_sha256"])])
        projection = decode_json(persisted["current"][0][1])
        assert projection == {"nodes": model_snapshot["nodes"], "current": [
            {"object": {"kind": k[0], "sha256": k[1]}, "generation": g}
            for k, g in sorted(model_snapshot["current"].items())]}
    with s.open(path) as store:
        with pytest.raises(ProtocolError, match="explicit recovery required"):
            store.query(query_raw)
        s.clear_calls()
        store.recover_for_test(head)
        assert store.query(query_raw) == new_response
        assert s.calls == [*s.raws, write_raw] * 2
        assert [raw for raw, _ in s.h.assess_calls] == [s.raws[-1], write_raw] * 2
        assert len(s.confirmations) == 4 and rows(path) == persisted
