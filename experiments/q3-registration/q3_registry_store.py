"""SQLite transaction experiment for synthetic registries only.

No authority bootstrap or real recovery approval is implemented. Every open is
blocked until a test explicitly supplies an independently constructed synthetic
witness. The witness is a test double, not proof of external latestness.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import sqlite3
from threading import RLock

from q3_registry_protocol import ProtocolError, canonical, decode_json, require, sha
from q3_registry_state import SyntheticRegistry


@dataclass(frozen=True)
class SyntheticWitness:
    repo_id: str
    revision: int
    event_sha256: str | None


def _projection(model):
    snapshot = model.snapshot()
    return canonical({"nodes": snapshot["nodes"], "current": [
        {"object": {"kind": key[0], "sha256": key[1]}, "generation": gen}
        for key, gen in sorted(snapshot["current"].items())]})


def _head(model):
    events = model.snapshot()["events"]
    return model.revision, sha256(canonical(events[-1])).hexdigest() if events else None


class SyntheticStore:
    def __init__(self, path, repo_id, decision_oracle, *, create=False):
        empty = SyntheticRegistry(repo_id, decision_oracle)  # Reject real repo before any I/O.
        require(callable(decision_oracle) and type(create) is bool, "synthetic configuration")
        self.repo_id = repo_id
        self._oracle = decision_oracle
        self._mutex = RLock()
        self._ready = False
        self._accepted = None
        self._db = None
        path = Path(path).absolute()
        if create:
            with path.open("xb"):
                pass  # Reserve exclusively, never overwrite an existing file.
        try:
            self._db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True,
                                       isolation_level=None, check_same_thread=False, timeout=1)
            self._db.execute("PRAGMA journal_mode=DELETE")
            self._db.execute("PRAGMA synchronous=EXTRA")
            self._settings_guard()
            if create:
                self._db.execute("BEGIN IMMEDIATE")
                self._db.execute("CREATE TABLE meta (id INTEGER PRIMARY KEY CHECK(id=1), "
                    "schema_version TEXT NOT NULL, repo_id TEXT NOT NULL, revision INTEGER NOT NULL)")
                self._db.execute("CREATE TABLE events (revision INTEGER PRIMARY KEY, "
                    "event BLOB NOT NULL, event_sha256 TEXT NOT NULL)")
                self._db.execute("CREATE TABLE current (id INTEGER PRIMARY KEY CHECK(id=1), "
                    "projection BLOB NOT NULL)")
                self._db.execute("CREATE TABLE requests (request_id TEXT PRIMARY KEY, "
                    "request_sha256 TEXT NOT NULL, event_revision INTEGER NOT NULL, event_sha256 TEXT NOT NULL)")
                self._db.execute("INSERT INTO meta VALUES (1, 'synthetic-1', ?, 0)", (repo_id,))
                self._db.execute("INSERT INTO current VALUES (1, ?)", (_projection(empty),))
                self._db.execute("COMMIT")
        except Exception as error:
            self.close()
            raise ProtocolError("RECOVERY_REQUIRED", "synthetic database unavailable") from error

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def close(self):
        with self._mutex:
            self._ready = False
            if self._db is not None:
                self._db.close()
                self._db = None

    def settings(self):
        with self._mutex:
            require(self._db is not None, "closed store", "RECOVERY_REQUIRED")
            return {"journal_mode": self._db.execute("PRAGMA journal_mode").fetchone()[0],
                    "synchronous": self._db.execute("PRAGMA synchronous").fetchone()[0]}

    def _settings_guard(self):
        require(self.settings() == {"journal_mode": "delete", "synchronous": 3},
                "storage settings", "RECOVERY_REQUIRED")

    def _rollback(self):
        if self._db is not None and self._db.in_transaction:
            self._db.execute("ROLLBACK")

    def _load(self):
        """Rebuild from same transaction's events, recheck sources and caches."""
        try:
            tables = {row[0] for row in self._db.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")}
            require(tables == {"meta", "events", "current", "requests"}, "table set", "RECOVERY_REQUIRED")
            headers = self._db.execute("SELECT * FROM meta").fetchall()
            require(len(headers) == 1 and headers[0][:3] == (1, "synthetic-1", self.repo_id),
                    "store identity", "RECOVERY_REQUIRED")
            model = SyntheticRegistry(self.repo_id, self._oracle)
            for revision, raw, digest in self._db.execute("SELECT * FROM events ORDER BY revision"):
                require(type(revision) is int and revision == model.revision + 1,
                        "event continuity", "RECOVERY_REQUIRED")
                require(type(raw) is bytes and sha256(raw).hexdigest() == digest,
                        "event bytes", "RECOVERY_REQUIRED")
                event = decode_json(raw)
                require(type(event) is dict and "request" in event and canonical(event) == raw,
                        "event canonical", "RECOVERY_REQUIRED")
                model.apply(canonical(event["request"]))
                require(model.revision == revision and canonical(model.snapshot()["events"][-1]) == raw,
                        "event replay mismatch", "RECOVERY_REQUIRED")
            require(type(headers[0][3]) is int and headers[0][3] == model.revision,
                    "metadata revision", "RECOVERY_REQUIRED")
            cache = self._db.execute("SELECT * FROM current").fetchall()
            require(cache == [(1, _projection(model))], "current replay mismatch", "RECOVERY_REQUIRED")
            indexed = self._db.execute("SELECT * FROM requests ORDER BY request_id").fetchall()
            expected = [(key, *value) for key, value in sorted(model.snapshot()["requests"].items())]
            require(indexed == expected, "request replay mismatch", "RECOVERY_REQUIRED")
            return model
        except Exception as error:
            self._ready = False
            raise ProtocolError("RECOVERY_REQUIRED", "database/source replay failed") from error

    def recover_for_test(self, witness):
        """Synthetic fixture capability only; NOT the production RecoveryBasis."""
        with self._mutex:
            self._ready = False
            try:
                require(type(witness) is SyntheticWitness and witness.repo_id == self.repo_id and
                        type(witness.revision) is int and witness.revision >= 0,
                        "synthetic witness identity", "RECOVERY_REQUIRED")
                if witness.revision == 0:
                    require(witness.event_sha256 is None, "empty witness head", "RECOVERY_REQUIRED")
                else:
                    sha(witness.event_sha256)
                self._settings_guard()
                self._db.execute("BEGIN IMMEDIATE")
                model = self._load()
                require(_head(model) == (witness.revision, witness.event_sha256),
                        "independent synthetic head mismatch", "RECOVERY_REQUIRED")
                self._db.execute("COMMIT")
                self._accepted = _head(model)
                self._ready = True
            except Exception as error:
                self._rollback()
                raise ProtocolError("RECOVERY_REQUIRED", "synthetic recovery refused") from error

    def _session(self):
        require(self._ready, "explicit recovery required", "RECOVERY_REQUIRED")
        try:
            self._settings_guard()
        except Exception as error:
            self._ready = False
            raise ProtocolError("RECOVERY_REQUIRED", "storage settings require review") from error

    def _session_model(self):
        model = self._load()
        if _head(model) != self._accepted:
            self._ready = False
            raise ProtocolError("RECOVERY_REQUIRED", "unexpected writer or rollback")
        return model

    def query(self, raw):
        with self._mutex:
            self._session()
            try:
                self._db.execute("BEGIN")
                model = self._session_model()
                result = model.query(raw)
                self._db.execute("COMMIT")
                return result
            except ProtocolError:
                self._rollback()
                raise
            except Exception as error:
                self._ready = False
                self._rollback()
                raise ProtocolError("RECOVERY_REQUIRED", "query failed") from error

    def apply(self, raw, *, fault=lambda point: None):
        with self._mutex:
            self._session()
            transition_started = False
            try:
                self._db.execute("BEGIN IMMEDIATE")
                model = self._session_model()
                before = model.revision
                result = model.apply(raw)
                transition_started = True
                if model.revision != before:
                    event = model.snapshot()["events"][-1]
                    event_bytes = canonical(event)
                    self._db.execute("INSERT INTO events VALUES (?, ?, ?)",
                        (model.revision, event_bytes, sha256(event_bytes).hexdigest()))
                    fault("after_event")
                    self._db.execute("UPDATE current SET projection=? WHERE id=1", (_projection(model),))
                    fault("after_current")
                    self._db.execute("INSERT INTO requests VALUES (?, ?, ?, ?)",
                        (result["request_id"], result["request_sha256"], result["event_revision"],
                         result["event_sha256"]))
                    fault("after_request")
                    self._db.execute("UPDATE meta SET revision=? WHERE id=1", (model.revision,))
                fault("before_commit")
                self._db.execute("COMMIT")
                self._accepted = _head(model)
                fault("after_commit")
                return result
            except ProtocolError as error:
                self._rollback()
                if transition_started:
                    self._ready = False
                    raise ProtocolError("RECOVERY_REQUIRED", "transaction fault requires review") from error
                raise
            except Exception as error:
                self._ready = False
                self._rollback()
                raise ProtocolError("RECOVERY_REQUIRED", "transaction outcome requires review") from error
