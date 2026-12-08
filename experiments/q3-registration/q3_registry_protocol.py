"""Experimental pure validation only: no registration, authority or I/O."""
from __future__ import annotations

import json
import math
import re


class ProtocolError(ValueError):
    def __init__(self, code: str, detail: str):
        self.code = code
        super().__init__(f"{code}: {detail}")


def require(ok: bool, detail: str, code: str = "FORMAT_INVALID") -> None:
    if not ok:
        raise ProtocolError(code, detail)


def _pairs(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, "duplicate key")
        value[key] = item
    return value


def _constant(value):
    raise ProtocolError("FORMAT_INVALID", f"nonfinite constant {value}")


def _json_value(value):
    if type(value) is str:
        value.encode("utf-8", errors="strict")
    elif type(value) is dict:
        for key, item in value.items():
            require(type(key) is str, "non-string key")
            _json_value(key)
            _json_value(item)
    elif type(value) is list:
        for item in value:
            _json_value(item)
    elif type(value) is float:
        require(math.isfinite(value), "nonfinite number")
    else:
        require(value is None or type(value) in (int, bool), "non-JSON type")


def canonical(value) -> bytes:
    try:
        _json_value(value)
        return json.dumps(value, sort_keys=True, ensure_ascii=False,
                          separators=(",", ":"), allow_nan=False).encode("utf-8")
    except (UnicodeError, RecursionError, OverflowError) as error:
        raise ProtocolError("FORMAT_INVALID", "invalid JSON value") from error


def decode_json(raw: bytes):
    require(type(raw) is bytes, "immutable bytes required")
    try:
        value = json.loads(raw.decode("utf-8", errors="strict"),
                           object_pairs_hook=_pairs, parse_constant=_constant)
        _json_value(value)
        return value
    except (UnicodeError, json.JSONDecodeError, RecursionError, OverflowError) as error:
        raise ProtocolError("FORMAT_INVALID", "invalid JSON bytes") from error


def keys(value, expected):
    require(type(value) is dict and set(value) == set(expected), "exact fields required")


def text(value):
    require(type(value) is str and bool(value.strip()), "nonblank text required")


def integer(value, minimum=0):
    require(type(value) is int and value >= minimum, "integer range/type")


def sha(value):
    require(type(value) is str and re.fullmatch("[0-9a-f]{64}", value) is not None,
            "lowercase SHA256 required")


def object_ref(value):
    keys(value, ("kind", "sha256"))
    require(type(value["kind"]) is str and value["kind"] in
            ("A", "S", "task_scope", "role_grant"), "object kind")
    sha(value["sha256"])


def ordered(value, validator, key=lambda item: item, nonempty=False):
    require(type(value) is list, "array required")
    require(not nonempty or bool(value), "nonempty array required")
    for item in value:
        validator(item)
    order = [key(item) for item in value]
    require(order == sorted(set(order)), "sorted unique array required")


def _generation(value):
    keys(value, ("object", "generation"))
    object_ref(value["object"])
    integer(value["generation"], 1)


def _request(raw, fields, repo_id):
    data = decode_json(raw)
    keys(data, fields)
    require(canonical(data) == raw, "canonical bytes required")
    require(data["schema_version"] == "1.0", "schema version")
    text(data["request_id"])
    text(data["repo_id"])
    text(repo_id)
    require(data["repo_id"] == repo_id, "repo identity", "IDENTITY_MISMATCH")
    object_ref(data["target"])
    return data


def parse_mutation(raw: bytes, repo_id: str) -> dict:
    data = _request(raw, ("schema_version", "request_id", "repo_id", "expected_revision",
                         "action", "target", "generation", "invalidations",
                         "dependencies", "decision_checks"), repo_id)
    integer(data["expected_revision"])
    integer(data["generation"], 1)
    action = data["action"]
    require(type(action) is str and action in
            ("REGISTER", "PAUSE", "REVOKE", "REINSTATE", "REAUTHORIZE"), "action")
    ordered(data["invalidations"], lambda value: integer(value, 1))
    if action in ("REGISTER", "PAUSE", "REVOKE"):
        require(data["invalidations"] == [], "empty invalidations required")
    if action == "REGISTER":
        require(data["generation"] == 1, "initial generation")
    ordered(data["dependencies"], _generation,
            lambda item: (item["object"]["kind"], item["object"]["sha256"], item["generation"]))
    ordered(data["decision_checks"], sha, nonempty=True)
    return data


def parse_query(raw: bytes, repo_id: str) -> dict:
    data = _request(raw, ("schema_version", "request_id", "repo_id", "mode",
                         "minimum_revision", "target"), repo_id)
    require(data["mode"] == "current_registration", "diagnostic mode only")
    integer(data["minimum_revision"])
    return data


def recovery_invalidations(state, self_event, locks, requested) -> list[int]:
    """Compare a caller-supplied snapshot; NOT a new-decision or state validator.

    self_event is current PAUSE for paused, current REVOKE for revoked, None
    for active. Event provenance/freshness belongs to the future state engine.
    """
    require(state in ("paused", "revoked", "active"), "recoverable state")
    ordered(locks, lambda value: integer(value, 1))
    ordered(requested, lambda value: integer(value, 1))
    if state == "active":
        require(self_event is None and bool(locks), "active needs dependency locks")
        needed = list(locks)
    else:
        integer(self_event, 1)
        require(self_event not in locks, "self event is not a dependency lock")
        needed = sorted([self_event, *locks])
    require(requested == needed, "exact invalidations required", "DECISION_NOT_FRESH")
    return needed
