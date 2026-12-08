"""Independent recovery/write transactions; synthetic witnesses, no authority."""
from __future__ import annotations

from hashlib import sha256
import sqlite3

import pytest

from q3_registry_protocol import ProtocolError, canonical
from test_state import dep
from test_state_change_store import Scenario, root_error
from test_store import rows


@pytest.mark.parametrize("first", ["writer", "recovery"])
@pytest.mark.parametrize("action", ["REINSTATE", "REVOKE"])
@pytest.mark.parametrize("dependency", [False, True])
def test_recovery_writer_lock_order_and_explicit_recovery(tmp_path, first, action, dependency):
    steps = [("REGISTER", "y", (), (), 1), ("REGISTER", "x", (), [dep("y")], 1),
             ("PAUSE", "y", (), (), 1)] if dependency else [
        ("REGISTER", "x", (), (), 1), ("PAUSE", "x", (), (), 1)]
    s = Scenario(steps)
    revision = len(s.raws)
    write_raw = canonical(s.h.prepare(action, "y" if dependency else "x",
                                     [revision] if action == "REINSTATE" else []))
    old_response = s.h.registry.query(s.query())
    expected = s.h.registry.apply(write_raw)  # Independent model, before seeding SQLite.
    current, head = s.h.registry.query(s.query()), s.witness()
    snapshot = s.h.registry.snapshot()
    event = canonical(snapshot["events"][-1])
    projection = canonical({"nodes": snapshot["nodes"], "current": [
        {"object": {"kind": k[0], "sha256": k[1]}, "generation": g}
        for k, g in sorted(snapshot["current"].items())]})
    path = tmp_path / "recovery-writer.sqlite"
    s.seed(path)
    before = rows(path)
    after = dict(meta=[(*before["meta"][0][:3], revision + 1)],
                 events=[*before["events"], (revision + 1, event, sha256(event).hexdigest())],
                 current=[(1, projection)], requests=sorted([*before["requests"], (
                     expected["request_id"], expected["request_sha256"], revision + 1, expected["event_sha256"])]))
    calls, traces = ({name: [] for name in ("writer", "recovery")} for _ in range(2))
    stages, contexts, outcomes, boundary, headers_seen = [], [], [], [], []
    with s.open(path) as writer, s.open(path) as recovery:
        assert writer._db is not recovery._db and writer._mutex is not recovery._mutex
        writer.recover_for_test(s.heads[revision])
        recovery.recover_for_test(s.heads[revision])  # Start READY: deletion of reset must be caught.
        leader, loser = (writer, recovery) if first == "writer" else (recovery, writer)
        loser._db.execute("PRAGMA busy_timeout=0")
        assert loser._db.execute("PRAGMA busy_timeout").fetchone() == (0,)
        real_db = recovery._db

        def source(name, store):
            def oracle(request):
                calls[name].append(canonical(request))
                contexts.append((name, store._db.in_transaction))
                return s.oracle(request)
            return oracle

        def trace(name):
            def record(sql):
                if sql in ("BEGIN IMMEDIATE", "BEGIN", "COMMIT", "ROLLBACK"):
                    traces[name].append(sql)
            return record

        def attempt(operation):
            try:
                return operation()
            except ProtocolError as error:
                return error

        def compete(operation):
            outcomes.append(attempt(operation))
            own = {table: leader._db.execute(f"SELECT * FROM {table} ORDER BY 1").fetchall()
                   for table in ("meta", "events", "current", "requests")}
            # Capture only; assertions inside injected callbacks could be wrapped as I/O faults.
            boundary.append((leader._db.in_transaction, loser._db.in_transaction,
                             loser._ready, leader._ready, own, rows(path)))

        def fault(point):
            stages.append(point)
            if first == "writer" and point == "before_commit":
                compete(lambda: recovery.recover_for_test(s.heads[revision]))

        class MetaCursor:
            def __init__(self, cursor):
                self.cursor = cursor

            def fetchall(self):
                headers = self.cursor.fetchall()
                self.cursor.close()  # No implicit cursor lock may substitute for recovery transaction.
                headers_seen.append(headers)
                compete(lambda: writer.apply(write_raw, fault=fault))
                return headers

        class RecoveryWindow:
            armed = True

            def __getattr__(self, name):
                return getattr(real_db, name)

            def execute(self, sql, *args):
                cursor = real_db.execute(sql, *args)
                if sql == "SELECT * FROM meta" and self.armed:
                    self.armed = False
                    return MetaCursor(cursor)
                return cursor

        if first == "recovery":
            recovery._db = RecoveryWindow()
        writer._oracle, recovery._oracle = source("writer", writer), source("recovery", recovery)
        writer._db.set_trace_callback(trace("writer"))
        real_db.set_trace_callback(trace("recovery"))
        s.clear_calls()
        result = attempt(lambda: writer.apply(write_raw, fault=fault)) if first == "writer" else attempt(
            lambda: recovery.recover_for_test(s.heads[revision]))
        assert len(outcomes) == 1 and isinstance(outcomes[0], ProtocolError), "peer escaped transaction gate"
        cause = root_error(outcomes[0])
        assert isinstance(cause, sqlite3.OperationalError), "peer did not reach SQLite busy gate"
        assert cause.sqlite_errorcode == sqlite3.SQLITE_BUSY and cause.sqlite_errorname == "SQLITE_BUSY"
        assert outcomes[0].code == "RECOVERY_REQUIRED"
        assert result == (expected if first == "writer" else None)
        assert len(boundary) == 1 and boundary[0][:4] == (True, False, False, first == "writer")
        assert boundary[0][4:] == (after if first == "writer" else before, before)
        other = "recovery" if first == "writer" else "writer"
        assert traces[other] == ["BEGIN IMMEDIATE"]  # BEGIN-deferred mutant instead reaches writer COMMIT.
        assert calls[other] == []
        assert traces[first] == ["BEGIN IMMEDIATE", "COMMIT"]
        assert calls[first] == ([*s.raws, write_raw] if first == "writer" else s.raws)
        assert contexts == [(first, True)] * (revision + int(first == "writer"))
        assert [raw for raw, _ in s.h.assess_calls] == ([s.raws[-1], write_raw]
                                                     if first == "writer" else [s.raws[-1]])
        assert len(s.confirmations) == (2 if first == "writer" else 1)
        assert stages == (["after_event", "after_current", "after_request", "before_commit", "after_commit"]
                          if first == "writer" else [])
        assert headers_seen == ([] if first == "writer" else [before["meta"]])
        assert rows(path) == (after if first == "writer" else before)
        assert leader._ready is True and loser._ready is False
        for operation in (lambda: loser.query(s.query()), lambda: loser.apply(write_raw)):
            with pytest.raises(ProtocolError, match="explicit recovery required"):
                operation()
        assert calls[other] == [] and traces[other] == ["BEGIN IMMEDIATE"]

        if first == "recovery":
            assert recovery.query(s.query()) == old_response and rows(path) == before
            s.clear_calls()
            calls["writer"].clear()
            writer.recover_for_test(s.heads[revision])
            assert writer.apply(write_raw) == expected
            assert calls["writer"] == [*s.raws, *s.raws, write_raw]
            assert [raw for raw, _ in s.h.assess_calls] == [s.raws[-1], s.raws[-1], write_raw]
            assert len(s.confirmations) == 3 and rows(path) == after
            with pytest.raises(ProtocolError, match="unexpected writer or rollback"):
                recovery.query(s.query())
            assert recovery._ready is False

        calls["recovery"].clear()
        s.clear_calls()
        with pytest.raises(ProtocolError, match="synthetic recovery refused") as refused:
            recovery.recover_for_test(s.heads[revision])
        mismatch = root_error(refused.value)
        assert isinstance(mismatch, ProtocolError) and "independent synthetic head mismatch" in str(mismatch)
        assert calls["recovery"] == [*s.raws, write_raw]
        assert recovery._ready is False and recovery._db.in_transaction is False and rows(path) == after
        calls["recovery"].clear()
        s.clear_calls()
        recovery.recover_for_test(head)
        assert calls["recovery"] == [*s.raws, write_raw]
        assert [raw for raw, _ in s.h.assess_calls] == [s.raws[-1], write_raw]
        assert len(s.confirmations) == 2
        assert recovery.query(s.query()) == writer.query(s.query()) == current
        assert recovery.apply(write_raw) == writer.apply(write_raw) == expected
        assert recovery._ready is True and writer._ready is True and rows(path) == after
    with s.open(path) as reopened:
        with pytest.raises(ProtocolError, match="explicit recovery required"):
            reopened.query(s.query())
        reopened.recover_for_test(head)
        assert reopened.query(s.query()) == current and reopened.apply(write_raw) == expected
        assert rows(path) == after
