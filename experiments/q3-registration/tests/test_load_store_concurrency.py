"""Multi-SELECT windows on independent SQLite connections; synthetic data only."""
from __future__ import annotations

from hashlib import sha256
import sqlite3

import pytest

from q3_registry_protocol import ProtocolError, canonical, decode_json
from test_state import dep
from test_state_change_store import Scenario, root_error
from test_store import rows


@pytest.mark.parametrize("action", ["REINSTATE", "REVOKE"])
@pytest.mark.parametrize("dependency", [False, True])
def test_load_window_blocks_external_commit_and_latches_unknown_head(tmp_path, action, dependency):
    steps = [("REGISTER", "y", (), (), 1), ("REGISTER", "x", (), [dep("y")], 1),
             ("PAUSE", "y", (), (), 1)] if dependency else [
        ("REGISTER", "x", (), (), 1), ("PAUSE", "x", (), (), 1)]
    s = Scenario(steps)
    revision, query_raw = len(s.raws), s.query()
    old_response = s.h.registry.query(query_raw)
    write_raw = canonical(s.h.prepare(action, "y" if dependency else "x",
                                     [revision] if action == "REINSTATE" else []))
    expected_write = s.h.registry.apply(write_raw)  # Independent model, before SQLite.
    new_response, new_head = s.h.registry.query(query_raw), s.witness()
    snapshot = s.h.registry.snapshot()
    projection = canonical({"nodes": snapshot["nodes"], "current": [
        {"object": {"kind": key[0], "sha256": key[1]}, "generation": generation}
        for key, generation in sorted(snapshot["current"].items())]})
    event_raw = canonical(snapshot["events"][-1])
    path = tmp_path / "load-window.sqlite"
    s.seed(path)
    before = rows(path)
    after = dict(meta=[(*before["meta"][0][:3], revision + 1)],
                 events=[*before["events"], (revision + 1, event_raw, sha256(event_raw).hexdigest())],
                 current=[(1, projection)], requests=sorted([*before["requests"], (
                     expected_write["request_id"], expected_write["request_sha256"],
                     revision + 1, expected_write["event_sha256"])]))
    boundary, stages, pending, outcomes, parked_trace = [], [], [], [], []
    calls, contexts, traces = {"reader": [], "writer": []}, [], {"reader": [], "writer": []}
    with s.open(path) as reader, s.open(path) as writer:
        assert reader._db is not writer._db and reader._mutex is not writer._mutex
        reader.recover_for_test(s.heads[revision])
        writer.recover_for_test(s.heads[revision])
        writer._db.execute("PRAGMA busy_timeout=0")
        assert writer._db.execute("PRAGMA busy_timeout").fetchone() == (0,)
        real_db = reader._db

        class MetaCursor:
            def __init__(self, cursor):
                self.cursor = cursor

            def fetchall(self):
                headers = self.cursor.fetchall()
                self.cursor.close()  # Do not rely on an unexhausted implicit read lock.
                boundary.append((headers, real_db.in_transaction))
                parked_trace.append(list(traces["reader"]))
                try:
                    outcomes.append(writer.apply(write_raw, fault=fault))
                except ProtocolError as error:
                    outcomes.append(error)
                return headers

        class ReadWindow:
            armed = True

            def __getattr__(self, name):
                return getattr(real_db, name)

            def execute(self, sql, *args):
                cursor = real_db.execute(sql, *args)
                if sql == "SELECT * FROM meta" and self.armed:
                    self.armed = False
                    return MetaCursor(cursor)
                return cursor

        def observe_source(name, store):
            def oracle(request):
                calls[name].append(canonical(request))
                contexts.append((name, store._db.in_transaction))
                return s.oracle(request)
            return oracle

        def trace(name):
            def record(sql):
                if sql.startswith("SELECT ") or sql in ("BEGIN", "BEGIN IMMEDIATE", "COMMIT", "ROLLBACK"):
                    traces[name].append(sql)
            return record

        def fault(point):
            stages.append(point)
            if point == "before_commit":
                pending.append({table: writer._db.execute(f"SELECT * FROM {table} ORDER BY 1").fetchall()
                                for table in ("meta", "events", "current", "requests")})

        def read():
            try:
                return reader.query(query_raw)
            except ProtocolError as error:
                return error

        reader._db = ReadWindow()
        reader._oracle, writer._oracle = observe_source("reader", reader), observe_source("writer", writer)
        real_db.set_trace_callback(trace("reader"))
        writer._db.set_trace_callback(trace("writer"))
        s.clear_calls()
        result = read()  # The second connection commits inside the exhausted meta read window.
        assert len(outcomes) == 1
        outcome = outcomes[0]
        # First contract assertion: the real independent COMMIT must be busy.
        # A no-transaction mutant reaches this gate, not a barrier/COMMIT-leftover error.
        assert isinstance(outcome, ProtocolError), "external COMMIT escaped read snapshot"
        cause = root_error(outcome)
        assert outcome.code == "RECOVERY_REQUIRED" and isinstance(cause, sqlite3.OperationalError)
        assert cause.sqlite_errorcode == sqlite3.SQLITE_BUSY and cause.sqlite_errorname == "SQLITE_BUSY"
        assert boundary == [(before["meta"], True)]
        assert parked_trace == [["BEGIN", "SELECT name FROM sqlite_master WHERE type='table'", "SELECT * FROM meta"]]
        assert [sql for sql in traces["writer"] if sql in (
            "BEGIN IMMEDIATE", "COMMIT", "ROLLBACK")] == ["BEGIN IMMEDIATE", "COMMIT", "ROLLBACK"]
        assert stages == ["after_event", "after_current", "after_request", "before_commit"]
        assert pending == [after] and rows(path) == before
        assert writer._db.in_transaction is False and writer._ready is False
        assert result == old_response
        assert traces["reader"] == ["BEGIN", "SELECT name FROM sqlite_master WHERE type='table'",
                                    "SELECT * FROM meta", "SELECT * FROM events ORDER BY revision",
                                    "SELECT * FROM current", "SELECT * FROM requests ORDER BY request_id", "COMMIT"]
        assert calls == {"reader": s.raws, "writer": [*s.raws, write_raw]}
        assert contexts == [("writer", True)] * (revision + 1) + [("reader", True)] * revision
        assert [raw for raw, _ in s.h.assess_calls] == [s.raws[-1], write_raw, s.raws[-1]]
        assert len(s.confirmations) == 3 and rows(path) == before
        assert reader._ready is True and reader._accepted == (revision, s.heads[revision].event_sha256)

        # Busy rollback locks the writer; restoring bytes alone cannot re-enable it.
        calls["writer"].clear()
        for operation, raw in ((writer.query, query_raw), (writer.apply, write_raw)):
            with pytest.raises(ProtocolError, match="explicit recovery required"):
                operation(raw)
        assert calls["writer"] == [] and rows(path) == before
        writer.recover_for_test(s.heads[revision])
        assert writer.apply(write_raw) == expected_write and rows(path) == after
        assert writer.query(query_raw) == new_response

        # Fully committed external head, not a partial read, blocks the old reader.
        calls["reader"].clear()
        with pytest.raises(ProtocolError, match="unexpected writer or rollback"):
            reader.query(query_raw)
        assert calls["reader"] == [*s.raws, write_raw]
        assert real_db.in_transaction is False and rows(path) == after
        calls["reader"].clear()
        for operation, raw in ((reader.query, query_raw), (reader.apply, write_raw)):
            with pytest.raises(ProtocolError, match="explicit recovery required"):
                operation(raw)
        assert calls["reader"] == []
        with pytest.raises(ProtocolError, match="synthetic recovery refused") as refused:
            reader.recover_for_test(s.heads[revision])
        mismatch = root_error(refused.value)
        assert isinstance(mismatch, ProtocolError) and "independent synthetic head mismatch" in str(mismatch)
        assert rows(path) == after
        calls["reader"].clear()
        s.clear_calls()
        reader.recover_for_test(new_head)
        assert reader.query(query_raw) == new_response
        assert reader.apply(write_raw) == expected_write  # Retry, not a second event.
        assert calls["reader"] == [*s.raws, write_raw] * 3
        assert [raw for raw, _ in s.h.assess_calls] == [s.raws[-1], write_raw] * 3
        assert len(s.confirmations) == 6 and rows(path) == after
        assert decode_json(after["current"][0][1])["nodes"] == snapshot["nodes"]
