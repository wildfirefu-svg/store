"""Independent SQLite writers; no threads, peer authentication, or real authority."""
from __future__ import annotations

from hashlib import sha256
import sqlite3

import pytest

from q3_registry_protocol import ProtocolError, canonical
from test_state import dep
from test_state_change_store import Scenario, root_error
from test_store import rows


@pytest.mark.parametrize("first_action", ["REINSTATE", "REVOKE"])
@pytest.mark.parametrize("dependency", [False, True])
def test_independent_writers_busy_recovery_and_stale_revision(tmp_path, first_action, dependency):
    steps = [("REGISTER", "y", (), (), 1), ("REGISTER", "x", (), [dep("y")], 1),
             ("PAUSE", "y", (), (), 1)] if dependency else [
        ("REGISTER", "x", (), (), 1), ("PAUSE", "x", (), (), 1)]
    s = Scenario(steps)
    revision, target = len(s.raws), "y" if dependency else "x"
    restore = canonical(s.h.prepare("REINSTATE", target, [revision]))
    revoke = canonical(s.h.prepare("REVOKE", target))
    first_raw, second_raw = (restore, revoke) if first_action == "REINSTATE" else (revoke, restore)
    expected = s.h.registry.apply(first_raw)  # Independent expectations, before SQLite seed.
    current, head = s.h.registry.query(s.query()), s.witness()
    snapshot = s.h.registry.snapshot()
    event = canonical(snapshot["events"][-1])
    projection = canonical({"nodes": snapshot["nodes"], "current": [
        {"object": {"kind": k[0], "sha256": k[1]}, "generation": g}
        for k, g in sorted(snapshot["current"].items())]})
    path = tmp_path / "independent-writers.sqlite"
    s.seed(path)
    before = rows(path)
    after = dict(meta=[(*before["meta"][0][:3], revision + 1)],
                 events=[*before["events"], (revision + 1, event, sha256(event).hexdigest())],
                 current=[(1, projection)], requests=sorted([*before["requests"], (
                     expected["request_id"], expected["request_sha256"], revision + 1, expected["event_sha256"])]))
    calls, stages, traces = ({name: [] for name in ("first", "second")} for _ in range(3))
    outcomes, boundary, contexts = [], [], []
    with s.open(path) as first, s.open(path) as second:
        assert first._db is not second._db and first._mutex is not second._mutex
        first.recover_for_test(s.heads[revision])
        second.recover_for_test(s.heads[revision])
        second._db.execute("PRAGMA busy_timeout=0")
        assert second._db.execute("PRAGMA busy_timeout").fetchone() == (0,)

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

        def fault(point):
            stages["first"].append(point)
            if point == "before_commit":
                try:
                    outcomes.append(second.apply(second_raw, fault=stages["second"].append))
                except ProtocolError as error:
                    outcomes.append(error)
                # Capture only: assertions in fault would be wrapped as winner faults.
                own = {table: first._db.execute(f"SELECT * FROM {table} ORDER BY 1").fetchall()
                       for table in ("meta", "events", "current", "requests")}
                boundary.append((first._db.in_transaction, second._db.in_transaction,
                                 second._ready, own, rows(path)))

        first._oracle, second._oracle = source("first", first), source("second", second)
        first._db.set_trace_callback(trace("first"))
        second._db.set_trace_callback(trace("second"))
        s.clear_calls()
        try:
            result = first.apply(first_raw, fault=fault)
        except ProtocolError as error:
            result = error
        assert len(outcomes) == 1 and isinstance(outcomes[0], ProtocolError)
        cause = root_error(outcomes[0])
        # A no-transaction mutant is rejected for unknown head, NOT SQLITE_BUSY.
        assert isinstance(cause, sqlite3.OperationalError), "second writer did not hit SQLite busy gate"
        assert cause.sqlite_errorcode == sqlite3.SQLITE_BUSY and cause.sqlite_errorname == "SQLITE_BUSY"
        assert outcomes[0].code == "RECOVERY_REQUIRED"
        assert result == expected
        assert len(boundary) == 1 and boundary[0][:3] == (True, False, False)
        assert boundary[0][3:] == (after, before)
        assert traces == {"first": ["BEGIN IMMEDIATE", "COMMIT"], "second": ["BEGIN IMMEDIATE"]}
        assert stages == {"first": ["after_event", "after_current", "after_request", "before_commit", "after_commit"],
                          "second": []}
        assert calls == {"first": [*s.raws, first_raw], "second": []}
        assert contexts == [("first", True)] * (revision + 1)
        assert [raw for raw, _ in s.h.assess_calls] == [s.raws[-1], first_raw]
        assert len(s.confirmations) == 2 and rows(path) == after
        assert first._ready is True and second._ready is False

        for operation, raw in ((second.query, s.query()), (second.apply, second_raw)):
            with pytest.raises(ProtocolError, match="explicit recovery required"):
                operation(raw)
        assert calls["second"] == [] and traces["second"] == ["BEGIN IMMEDIATE"]
        with pytest.raises(ProtocolError, match="synthetic recovery refused") as refused:
            second.recover_for_test(s.heads[revision])
        mismatch = root_error(refused.value)
        assert isinstance(mismatch, ProtocolError) and "independent synthetic head mismatch" in str(mismatch)
        assert calls["second"] == [*s.raws, first_raw] and rows(path) == after
        calls["second"].clear()
        traces["second"].clear()
        s.clear_calls()
        second.recover_for_test(head)
        assert calls["second"] == [*s.raws, first_raw]
        calls["second"].clear()
        s.clear_calls()
        with pytest.raises(ProtocolError, match="REVISION_CONFLICT"):
            second.apply(second_raw, fault=stages["second"].append)
        assert calls["second"] == [*s.raws, first_raw]  # History only, not loser's new source.
        assert [raw for raw, _ in s.h.assess_calls] == [s.raws[-1], first_raw]
        assert len(s.confirmations) == 2 and stages["second"] == []
        assert traces["second"] == ["BEGIN IMMEDIATE", "COMMIT", "BEGIN IMMEDIATE", "ROLLBACK"]
        assert second._ready is True and second._db.in_transaction is False
        assert second.query(s.query()) == current
        assert second.apply(first_raw) == expected  # Winner's historical retry does not add an event.
        assert first.query(s.query()) == current and rows(path) == after
    with s.open(path) as reopened:
        with pytest.raises(ProtocolError, match="explicit recovery required"):
            reopened.query(s.query())
        reopened.recover_for_test(head)
        assert reopened.query(s.query()) == current and reopened.apply(first_raw) == expected
        assert rows(path) == after
