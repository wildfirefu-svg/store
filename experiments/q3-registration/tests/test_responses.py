from __future__ import annotations

from copy import deepcopy
from hashlib import sha256

import pytest

from q3_registry_protocol import ProtocolError, canonical
from q3_registry_responses import parse_query_response
from test_state import Harness, dep, obj


def query(name="x", minimum=0):
    return canonical(dict(schema_version="1.0", request_id="synthetic-response-query",
        repo_id="synthetic:q3", mode="current_registration", minimum_revision=minimum,
        target=obj(name)))


def valid():
    h = Harness()
    h.send("REGISTER", "x")
    request = query(minimum=1)
    return request, h.registry.query(request)


def parse(request, value):
    return parse_query_response(canonical(value), request, "synthetic:q3")


def test_all_registry_states_roundtrip_and_result_is_detached():
    h = Harness()
    request = query()
    states = [h.registry.query(request)]
    h.send("REGISTER", "y")
    h.send("REGISTER", "x", dependencies=[dep("y")])
    states.append(h.registry.query(request))
    h.send("PAUSE", "y")
    h.send("PAUSE", "x", dependencies=[dep("y")])
    states.append(h.registry.query(request))
    h.send("REVOKE", "x", dependencies=[dep("y")])
    states.append(h.registry.query(request))
    h.send("REINSTATE", "y", [3])
    states.append(h.registry.query(request))
    h.send("REAUTHORIZE", "x", [3, 5], dependencies=[dep("y")])
    states.append(h.registry.query(request))
    for value in states:
        before = deepcopy(value)
        result = parse(request, value)
        assert result == value
        result["target"]["sha256"] = "0" * 64
        assert value == before
    assert states[-1]["generation"] == 2


@pytest.mark.parametrize("field,value", [
    ("schema_version", "1.2"), ("request_id", "different"),
    ("repo_id", "synthetic:other"), ("request_sha256", "0" * 64),
    ("target", obj("other")), ("revision", 0), ("revision", True),
    ("revision", "1"), ("generation", None), ("generation", True),
    ("generation", 0), ("generation", "1"), ("local_state", "unknown"),
    ("local_state", {}), ("effective_state", "unknown"),
    ("effective_state", "blocked"), ("allowed_operations", ["generate_V"]),
    ("allowed_operations", None), ("diagnostic_only", False),
    ("diagnostic_only", 1), ("diagnostic_only", "true"),
    ("reasons", ["UNKNOWN"]), ("reasons", ["SELF_PAUSED"]),
    ("reasons", ["NOT_REGISTERED"]), ("reasons", None),
    ("reasons", [{}]), ("dependencies", None),
])
def test_single_bad_response_field_rejected(field, value):
    request, response = valid()
    assert parse(request, response) == response
    response[field] = value
    with pytest.raises(ProtocolError):
        parse(request, response)


@pytest.mark.parametrize("field", ["schema_version", "request_id", "repo_id",
    "request_sha256", "revision", "target", "generation", "local_state",
    "effective_state", "reasons", "dependencies", "allowed_operations", "diagnostic_only"])
def test_missing_response_field(field):
    request, response = valid()
    del response[field]
    with pytest.raises(ProtocolError):
        parse(request, response)


def test_raw_format_unknown_fields_and_request_are_checked():
    request, response = valid()
    raw = canonical(response)
    duplicate = raw.replace(b'"revision":1', b'"revision":1,"revision":1')
    assert duplicate != raw
    for wrong in (raw + b"\n", duplicate, b"\xff", bytearray(raw)):
        with pytest.raises(ProtocolError):
            parse_query_response(wrong, request, "synthetic:q3")
    with pytest.raises(ProtocolError):
        parse(request, {**response, "peer_authenticated": True})
    with pytest.raises(ProtocolError):
        parse_query_response(raw, request + b"\n", "synthetic:q3")
    with pytest.raises(ProtocolError):
        parse_query_response(raw, request, "other")
    with pytest.raises(ProtocolError):
        parse_query_response(raw, request, "production:q3")


@pytest.mark.parametrize("field,value", [
    ("generation", 1), ("reasons", []), ("reasons", ["SELF_REVOKED"]),
    ("effective_state", "effective"),
    ("dependencies", [dict(object=obj("y"), generation=1,
                           local_state="active", effective_state="effective")]),
])
def test_absent_is_exact_diagnostic_not_error_fallback(field, value):
    request = query()
    response = Harness().registry.query(request)
    assert parse(request, response) == response
    response[field] = value
    with pytest.raises(ProtocolError):
        parse(request, response)


@pytest.mark.parametrize("field,value", [
    ("generation", True), ("generation", 0), ("object", obj("x")),
    ("local_state", "absent"), ("local_state", []),
    ("effective_state", "absent"), ("effective_state", {}),
])
def test_dependency_shape_and_no_self_dependency(field, value):
    h = Harness()
    h.send("REGISTER", "y")
    h.send("REGISTER", "x", dependencies=[dep("y")])
    request = query()
    response = h.registry.query(request)
    assert parse(request, response) == response
    response["dependencies"][0][field] = value
    with pytest.raises(ProtocolError):
        parse(request, response)


def multicause():
    h = Harness()
    h.send("REGISTER", "y")
    h.send("REGISTER", "z")
    dependencies = [dep("y"), dep("z")]
    h.send("REGISTER", "x", dependencies=dependencies)
    h.send("PAUSE", "y")
    h.send("REVOKE", "z")
    h.send("PAUSE", "x", dependencies=dependencies)
    request = query()
    return request, h.registry.query(request)


@pytest.mark.parametrize("cause", ["SELF_PAUSED", "DEPENDENCY_PAUSED", "DEPENDENCY_REVOKED"])
def test_missing_observable_cause_is_rejected(cause):
    request, response = multicause()
    assert parse(request, response) == response
    response["reasons"].remove(cause)
    with pytest.raises(ProtocolError):
        parse(request, response)


@pytest.mark.parametrize("change", ["reverse-reasons", "duplicate-reason", "reverse-deps",
    "duplicate-dep", "missing-dep-field", "extra-dep-field", "effective-paused-dep"])
def test_order_uniqueness_and_dependency_consistency(change):
    request, response = multicause()
    if change == "reverse-reasons":
        response["reasons"].reverse()
    elif change == "duplicate-reason":
        response["reasons"].append(response["reasons"][-1])
    elif change == "reverse-deps":
        response["dependencies"].reverse()
    elif change == "duplicate-dep":
        response["dependencies"].append(deepcopy(response["dependencies"][-1]))
    elif change == "missing-dep-field":
        del response["dependencies"][0]["generation"]
    elif change == "extra-dep-field":
        response["dependencies"][0]["allowed"] = True
    else:
        paused = next(d for d in response["dependencies"] if d["local_state"] == "paused")
        paused["effective_state"] = "effective"
    with pytest.raises(ProtocolError):
        parse(request, response)


def test_unobserved_locks_cannot_be_claimed_reconstructed_by_parser():
    request, response = valid()
    # L is not a QueryResponse field. Both shapes are possible snapshots.
    response.update(reasons=["RECONFIRMATION_REQUIRED"], effective_state="blocked")
    assert parse(request, response) == response
    response["dependencies"] = [dict(object=obj("y"), generation=1,
        local_state="active", effective_state="blocked")]
    assert parse(request, response) == response
    response.update(reasons=[], effective_state="effective")
    with pytest.raises(ProtocolError):
        parse(request, response)


def test_response_binds_actual_request_bytes_not_only_reusable_request_id():
    request, response = valid()
    newer = query(minimum=0)
    assert sha256(newer).hexdigest() != response["request_sha256"]
    with pytest.raises(ProtocolError, match="IDENTITY_MISMATCH"):
        parse(newer, response)
