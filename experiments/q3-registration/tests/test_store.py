from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from threading import Barrier

import pytest

from q3_registry_protocol import ProtocolError, canonical
from q3_registry_state import SyntheticDecision, SyntheticRegistry
from q3_registry_store import SyntheticStore, SyntheticWitness


REPO = "synthetic:store-test"
TARGET = {"kind": "A", "sha256": sha256(b"synthetic-object").hexdigest()}


def oracle(request):
    # Test-only source double; never consults real records or host credentials.
    return SyntheticDecision(sha256(canonical(request)).hexdigest(),
                             request["expected_revision"], tuple(request["decision_checks"]))


def request(action="REGISTER", revision=0, inv=()):
    return canonical(dict(schema_version="1.0", repo_id=REPO,
        request_id=f"synthetic-{action}-{revision}", expected_revision=revision,
        action=action, target=TARGET, generation=1, invalidations=list(inv),
        dependencies=[], decision_checks=[sha256(b"synthetic-check").hexdigest()]))


def query():
    return canonical(dict(schema_version="1.0", repo_id=REPO, request_id="synthetic-query",
        mode="current_registration", minimum_revision=0, target=TARGET))


def witness(*raw_requests):
    # Independent in-memory expectation, never read a witness from the DB under test.
    model = SyntheticRegistry(REPO, oracle)
    head = None
    for raw in raw_requests:
        head = model.apply(raw)["event_sha256"]
    return SyntheticWitness(REPO, model.revision, head)


def start(path):
    store = SyntheticStore(path, REPO, oracle, create=True)
    store.recover_for_test(witness())
    return store


def rows(path):
    with sqlite3.connect(path) as conn:
        return {name: conn.execute(f"SELECT * FROM {name} ORDER BY 1").fetchall()
                for name in ("meta", "events", "current", "requests")}


def edit(path, sql, params=()):
    with sqlite3.connect(path) as conn:
        conn.execute(sql, params)


def test_startup_blocked_until_explicit_synthetic_witness(tmp_path):
    path = tmp_path / "registry.sqlite"
    with SyntheticStore(path, REPO, oracle, create=True) as store:
        for operation, raw in ((store.apply, request()), (store.query, query())):
            with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
                operation(raw)
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            store.recover_for_test(None)
        store.recover_for_test(witness())
        assert store.query(query())["reasons"] == ["NOT_REGISTERED"]
        assert store.settings() == {"journal_mode": "delete", "synchronous": 3}


def test_all_four_tables_and_reopen_requires_recovery(tmp_path):
    path = tmp_path / "registry.sqlite"
    with start(path) as store:
        result = store.apply(request())
        assert result["event_revision"] == 1
        assert store.query(query())["effective_state"] == "effective"
    persisted = rows(path)
    assert all(len(persisted[name]) == 1 for name in persisted)
    with SyntheticStore(path, REPO, oracle) as reopened:
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            reopened.query(query())
        reopened.recover_for_test(witness(request()))
        retry = reopened.apply(request())
        assert retry["event_sha256"] == result["event_sha256"]
        assert retry["current"]["revision"] == 1
        assert retry["current"]["allowed_operations"] == []
        assert retry["current"]["diagnostic_only"] is True
    assert rows(path) == persisted


@pytest.mark.parametrize("stage", ["after_event", "after_current", "after_request", "before_commit"])
def test_failure_before_commit_rolls_back_every_table(tmp_path, stage):
    path = tmp_path / "registry.sqlite"
    with start(path) as store:
        before = rows(path)
        triggered = []

        def fail(point):
            if point == stage:
                triggered.append(point)
                raise RuntimeError("synthetic transaction failure")

        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            store.apply(request(), fault=fail)
        assert triggered == [stage]
        assert rows(path) == before
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            store.query(query())
        store.recover_for_test(witness())
        assert store.apply(request())["event_revision"] == 1


def test_commit_response_loss_does_not_resubmit_operation(tmp_path):
    path = tmp_path / "registry.sqlite"
    with start(path) as store:
        triggered = []

        def lose(point):
            if point == "after_commit":
                triggered.append(point)
                raise RuntimeError("response lost")

        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            store.apply(request(), fault=lose)
        assert triggered == ["after_commit"] and len(rows(path)["events"]) == 1
        with pytest.raises(ProtocolError):
            store.recover_for_test(witness())
        store.recover_for_test(witness(request()))
        original = store.apply(request())
        store.apply(request("REVOKE", 1))
        retry = store.apply(request())
        assert retry["event_revision"] == original["event_revision"] == 1
        assert retry["current"]["local_state"] == "revoked"
        assert retry["current"]["revision"] == 2
        assert len(rows(path)["events"]) == 2


@pytest.mark.parametrize("sql,params", [
    ("DELETE FROM events", ()),
    ("UPDATE events SET event_sha256=?", ("0" * 64,)),
    ("UPDATE events SET event=?", (b'{}',)),
    ("UPDATE current SET projection=?", (b'{}',)),
    ("DELETE FROM requests", ()),
    ("UPDATE requests SET request_sha256=?", ("0" * 64,)),
    ("UPDATE meta SET revision=0", ()),
    ("UPDATE meta SET repo_id='synthetic:wrong'", ()),
])
def test_corruption_not_silently_repaired(tmp_path, sql, params):
    path = tmp_path / "registry.sqlite"
    with start(path) as store:
        store.apply(request())
    edit(path, sql, params)
    corrupted = rows(path)
    with SyntheticStore(path, REPO, oracle) as reopened:
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            reopened.recover_for_test(witness(request()))
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            reopened.query(query())
    assert rows(path) == corrupted


def test_consistent_old_snapshot_requires_independent_latestness(tmp_path):
    path = tmp_path / "registry.sqlite"
    with start(path) as store:
        store.apply(request())
    old_bytes = path.read_bytes()
    with SyntheticStore(path, REPO, oracle) as reopened:
        reopened.recover_for_test(witness(request()))
        reopened.apply(request("REVOKE", 1))
    # Deliberate rollback of ONLY our closed synthetic test database.
    path.write_bytes(old_bytes)
    with SyntheticStore(path, REPO, oracle) as rolled_back:
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            rolled_back.query(query())
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            rolled_back.recover_for_test(witness(request(), request("REVOKE", 1)))


@pytest.mark.parametrize("keep", [1, 2])
@pytest.mark.parametrize("entry", ["recover", "query", "retry"])
def test_partial_event_tail_refuses_and_requires_explicit_recovery(tmp_path, keep, entry):
    path = tmp_path / "registry.sqlite"
    commands = (request(), request("PAUSE", 1), request("REINSTATE", 2, [2]),
                request("REVOKE", 3))
    expected_head = witness(*commands)  # Derived independently before corrupting the DB.
    with start(path) as store:
        for raw in commands:
            store.apply(raw)
        positive = store.query(query())
        assert positive["revision"] == 4 and positive["reasons"] == ["SELF_REVOKED"]
        original = rows(path)
        assert [r[0] for r in original["events"]] == [1, 2, 3, 4]
        edit(path, "DELETE FROM events WHERE revision > ?", (keep,))
        damaged = rows(path)
        assert damaged["events"] == original["events"][:keep]
        assert all(damaged[t] == original[t] for t in ("meta", "current", "requests"))
        seen = []

        def replay_source(r):
            seen.append(canonical(r))
            return oracle(r)

        store._oracle = replay_source
        operation = {"recover": lambda: store.recover_for_test(expected_head),
                     "query": lambda: store.query(query()),
                     "retry": lambda: store.apply(commands[0])}[entry]
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED") as caught:
            operation()
        assert seen == list(commands[:keep])  # Valid prefix really replayed, not startup rejection.
        cause = caught.value
        while cause.__cause__ is not None:
            cause = cause.__cause__
        assert isinstance(cause, ProtocolError) and "metadata revision" in str(cause)
        assert rows(path) == damaged  # No repair, synthetic success event, or cache rewrite.

        # Restore only our injected tail; fixing bytes must not silently restore the session.
        with sqlite3.connect(path) as conn:
            conn.executemany("INSERT INTO events VALUES (?, ?, ?)", original["events"][keep:])
        assert rows(path) == original
        for action in (lambda: store.query(query()), lambda: store.apply(commands[0])):
            with pytest.raises(ProtocolError, match="explicit recovery required"):
                action()
        assert seen == list(commands[:keep])
        store.recover_for_test(expected_head)
        assert store.query(query()) == positive
        retry = store.apply(commands[0])
        assert retry["event_revision"] == 1
        assert retry["current"]["revision"] == 4
        assert retry["current"]["reasons"] == ["SELF_REVOKED"]
        assert retry["current"]["allowed_operations"] == []
        assert rows(path) == original


def test_missing_or_changed_historical_source_blocks_replay(tmp_path):
    path = tmp_path / "registry.sqlite"
    with start(path) as store:
        store.apply(request())
    with SyntheticStore(path, REPO, lambda request: None) as reopened:
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            reopened.recover_for_test(witness(request()))


def test_invalid_current_request_changes_nothing_and_keeps_session(tmp_path):
    path = tmp_path / "registry.sqlite"
    with start(path) as store:
        store.apply(request())
        before = rows(path)
        with pytest.raises(ProtocolError, match="REVISION_CONFLICT"):
            store.apply(request("PAUSE", 0))
        assert rows(path) == before
        assert store.query(query())["revision"] == 1


def test_unknown_external_writer_blocks_open_session(tmp_path):
    path = tmp_path / "registry.sqlite"
    with start(path) as first, SyntheticStore(path, REPO, oracle) as second:
        second.recover_for_test(witness())
        first.apply(request())
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            second.query(query())
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            second.apply(request("PAUSE", 1))


def test_concurrent_threads_one_expected_revision(tmp_path):
    path = tmp_path / "registry.sqlite"
    barrier = Barrier(2)
    with start(path) as store:
        store.apply(request())

        def run(raw):
            barrier.wait(timeout=5)
            try:
                store.apply(raw)
                return "accepted"
            except ProtocolError as error:
                return error.code

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(run, (request("PAUSE", 1), request("REVOKE", 1))))
        assert sorted(results) == ["REVISION_CONFLICT", "accepted"]
        assert len(rows(path)["events"]) == 2


def test_create_never_overwrites_and_open_missing_never_creates(tmp_path):
    path = tmp_path / "registry.sqlite"
    with start(path):
        pass
    before = path.read_bytes()
    with pytest.raises(FileExistsError):
        SyntheticStore(path, REPO, oracle, create=True)
    assert path.read_bytes() == before
    missing = tmp_path / "missing.sqlite"
    with pytest.raises(ProtocolError):
        SyntheticStore(missing, REPO, oracle)
    assert not missing.exists()
    production = tmp_path / "production.sqlite"
    with pytest.raises(ProtocolError):
        SyntheticStore(production, "real-repo", oracle, create=True)
    assert not production.exists()


@pytest.mark.parametrize("stage,committed", [("after_event", False), ("before_commit", False), ("after_commit", True)])
def test_real_child_exit_during_transaction(tmp_path, stage, committed):
    path = tmp_path / "registry.sqlite"
    with start(path) as store:
        store.apply(request())
    known = witness(request())
    raw = request("PAUSE", 1)
    child = f'''
import os
from hashlib import sha256
from q3_registry_protocol import canonical
from q3_registry_state import SyntheticDecision
from q3_registry_store import SyntheticStore, SyntheticWitness
def oracle(req):
    return SyntheticDecision(sha256(canonical(req)).hexdigest(), req['expected_revision'], tuple(req['decision_checks']))
def stop(point):
    if point == {stage!r}:
        os._exit(73)
with SyntheticStore({str(path)!r}, {REPO!r}, oracle) as store:
    store.recover_for_test(SyntheticWitness({REPO!r}, 1, {known.event_sha256!r}))
    store.apply({raw!r}, fault=stop)
raise SystemExit(99)
'''
    result = subprocess.run([sys.executable, "-B", "-c", child],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, timeout=20,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    assert result.returncode == 73, result.stderr.decode(errors="replace")
    assert len(rows(path)["events"]) == (2 if committed else 1)
    with SyntheticStore(path, REPO, oracle) as reopened:
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            reopened.query(query())
        expected = witness(request(), raw) if committed else known
        reopened.recover_for_test(expected)
        current = reopened.query(query())
        assert current["local_state"] == ("paused" if committed else "active")
        if committed:
            assert reopened.apply(raw)["event_revision"] == 2
            assert len(rows(path)["events"]) == 2


@pytest.mark.parametrize("stage", ["after_event", "after_commit"])
def test_protocol_shaped_fault_also_latches_recovery(tmp_path, stage):
    path = tmp_path / "registry.sqlite"
    with start(path) as store:
        triggered = []

        def fail(point):
            if point == stage:
                triggered.append(point)
                raise ProtocolError("AUTHORITY_UNAVAILABLE", "synthetic I/O adapter failure")

        with pytest.raises(ProtocolError):
            store.apply(request(), fault=fail)
        assert triggered == [stage]
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            store.query(query())


def test_settings_failure_cannot_be_cleared_without_explicit_recovery(tmp_path):
    path = tmp_path / "registry.sqlite"
    with start(path) as store:
        store._db.execute("PRAGMA synchronous=OFF")  # Deliberate fault, test DB only.
        assert store.settings()["synchronous"] == 0
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            store.apply(request())
        store._db.execute("PRAGMA synchronous=EXTRA")
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            store.query(query())
        store.recover_for_test(witness())
        assert store.query(query())["revision"] == 0


@pytest.mark.parametrize("bad", [SyntheticWitness(REPO, True, None),
    SyntheticWitness(REPO, -1, None), SyntheticWitness("synthetic:other", 0, None),
    SyntheticWitness(REPO, 0, "a" * 64), SyntheticWitness(REPO, 1, "A" * 64)])
def test_invalid_witness_rejected_without_write(tmp_path, bad):
    path = tmp_path / "registry.sqlite"
    with start(path) as store:
        before = rows(path)
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            store.recover_for_test(bad)
        assert rows(path) == before
        with pytest.raises(ProtocolError, match="RECOVERY_REQUIRED"):
            store.query(query())
