from __future__ import annotations

import copy
import json

import pytest

from q3_registry_protocol import (
    ProtocolError, canonical, decode_json, parse_mutation, parse_query,
    recovery_invalidations,
)


def mutation():
    return dict(schema_version="1.0", request_id="synthetic-1", repo_id="test-only",
                expected_revision=0, action="REGISTER",
                target={"kind": "A", "sha256": "a" * 64}, generation=1,
                invalidations=[], dependencies=[], decision_checks=["b" * 64])


def query():
    return dict(schema_version="1.0", request_id="synthetic-q", repo_id="test-only",
                mode="current_registration", minimum_revision=0,
                target={"kind": "A", "sha256": "a" * 64})


@pytest.mark.parametrize("raw", [b'\xef\xbb\xbf{}', b'\xff', b'{"a":1,"a":2}',
    b'{"x":{"a":1,"a":2}}', b'NaN', b'Infinity', b'-Infinity', b'1e999',
    b'{"x":"\\ud800"}', b'{"\\udfff":1}', b'{}\n{}'])
def test_json_rejects_bad_bytes(raw):
    with pytest.raises(ProtocolError, match="FORMAT_INVALID"):
        decode_json(raw)


def test_canonical_preserves_values():
    value = {"z": " 中文 ", "a": [True, 1, None]}
    raw = canonical(value)
    assert raw == '{"a":[true,1,null],"z":" 中文 "}'.encode()
    assert decode_json(raw) == value


@pytest.mark.parametrize("value", [{1: "key"}, (1, 2), {"x": float("nan")},
    {"x": float("inf")}, {"x": "\ud800"}, {"x": object()}])
def test_canonical_rejects_non_json_types(value):
    with pytest.raises(ProtocolError):
        canonical(value)


@pytest.mark.parametrize("action", ["REGISTER", "PAUSE", "REVOKE", "REINSTATE", "REAUTHORIZE"])
def test_valid_mutations(action):
    value = mutation()
    value["action"] = action
    value["invalidations"] = [2, 4] if action in {"REINSTATE", "REAUTHORIZE"} else []
    assert parse_mutation(canonical(value), "test-only") == value


@pytest.mark.parametrize("action", ["REGISTER", "PAUSE", "REVOKE"])
def test_nonempty_invalidations_reaches_empty_gate(action):
    value = mutation()
    value["action"] = action
    assert parse_mutation(canonical(value), "test-only") == value
    value["invalidations"] = [1]
    with pytest.raises(ProtocolError, match="empty invalidations"):
        parse_mutation(canonical(value), "test-only")


@pytest.mark.parametrize("field,value", [
    ("expected_revision", True), ("expected_revision", -1), ("expected_revision", "0"),
    ("generation", False), ("generation", 0), ("generation", 1.0), ("generation", 2),
    ("request_id", " "), ("request_id", 1), ("schema_version", "1.2"),
    ("action", "register"), ("action", "PUBLISH"), ("invalidations", None),
    ("invalidations", [True]), ("invalidations", [0]), ("invalidations", [2, 1]),
    ("invalidations", [1, 1]), ("decision_checks", []), ("decision_checks", ["B" * 64]),
    ("decision_checks", ["b" * 64, "b" * 64]), ("dependencies", None),
    ("target", {"kind": "V", "sha256": "a" * 64}),
    ("target", {"kind": "A", "sha256": "a" * 63}),
    ("target", {"kind": "A", "sha256": "a" * 64, "path": "escape"}),
])
def test_bad_mutation_field(field, value):
    data = mutation()
    data[field] = value
    with pytest.raises(ProtocolError):
        parse_mutation(canonical(data), "test-only")


@pytest.mark.parametrize("field", list(mutation()))
def test_missing_field(field):
    data = mutation()
    del data[field]
    with pytest.raises(ProtocolError):
        parse_mutation(canonical(data), "test-only")


def test_unknown_field_and_repo_and_noncanonical():
    data = mutation()
    with pytest.raises(ProtocolError, match="IDENTITY_MISMATCH"):
        parse_mutation(canonical(data), "wrong-repo")
    with pytest.raises(ProtocolError):
        parse_mutation(json.dumps(data).encode(), "test-only")
    data["admin"] = "synthetic-admin"
    with pytest.raises(ProtocolError):
        parse_mutation(canonical(data), "test-only")


def test_dependencies_sorted_unique_strict():
    data = mutation()
    one = {"object": {"kind": "S", "sha256": "c" * 64}, "generation": 1}
    two = {"object": {"kind": "S", "sha256": "d" * 64}, "generation": 1}
    data["dependencies"] = [one, two]
    assert parse_mutation(canonical(data), "test-only") == data
    for deps in ([two, one], [one, one], [{**one, "generation": True}],
                 [{**one, "extra": 0}]):
        data["dependencies"] = deps
        with pytest.raises(ProtocolError):
            parse_mutation(canonical(data), "test-only")


def test_query_diagnostic_mode_only():
    data = query()
    assert parse_query(canonical(data), "test-only") == data
    for field, value in [("mode", "generate_V"), ("mode", "publish"),
                         ("minimum_revision", True), ("minimum_revision", -1)]:
        bad = {**data, field: value}
        with pytest.raises(ProtocolError):
            parse_query(canonical(bad), "test-only")
    with pytest.raises(ProtocolError, match="IDENTITY_MISMATCH"):
        parse_query(canonical(data), "other")


@pytest.mark.parametrize("state,event,locks,expected", [
    ("paused", 7, [], [7]), ("paused", 7, [2, 4], [2, 4, 7]),
    ("revoked", 9, [], [9]), ("revoked", 9, [2, 4], [2, 4, 9]),
    ("active", None, [2, 4], [2, 4]),
])
def test_exact_recovery_set(state, event, locks, expected):
    before = copy.deepcopy(locks)
    assert recovery_invalidations(state, event, locks, expected) == expected
    assert locks == before
    for wrong in ([], [99], expected + [100], expected[:-1]):
        with pytest.raises(ProtocolError, match="DECISION_NOT_FRESH"):
            recovery_invalidations(state, event, locks, wrong)
    assert locks == before


def test_revoke_excludes_replaced_self_pause():
    assert recovery_invalidations("revoked", 8, [2, 3], [2, 3, 8]) == [2, 3, 8]
    with pytest.raises(ProtocolError, match="DECISION_NOT_FRESH"):
        recovery_invalidations("revoked", 8, [2, 3], [2, 3, 7, 8])


@pytest.mark.parametrize("state,event,locks,requested", [
    ("active", None, [], []), ("paused", None, [], []),
    ("revoked", True, [], [1]), ("absent", None, [], []),
    ("active", 2, [3], [3]), ("paused", 3, [3], [3]),
    ("paused", 3, [2, 2], [2, 3]), ("paused", 3, [2], [3, 2]),
])
def test_recovery_rejects_invalid_snapshot_or_format(state, event, locks, requested):
    with pytest.raises(ProtocolError):
        recovery_invalidations(state, event, locks, requested)
