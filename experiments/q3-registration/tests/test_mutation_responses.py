from __future__ import annotations

from copy import deepcopy
from hashlib import sha256

import pytest

from q3_registry_protocol import ProtocolError, canonical
from q3_registry_responses import parse_mutation_response
from test_state import Harness, obj


def valid():
    h = Harness()
    request = canonical(h.prepare("REGISTER", "x"))
    return h, request, h.registry.apply(request)


def parse(request, response):
    return parse_mutation_response(canonical(response), request, "synthetic:q3")


def test_first_commit_and_revoked_retry_keep_event_and_current_separate():
    h, request, response = valid()
    initial = deepcopy(response)
    assert parse(request, response) == response
    h.send("REVOKE", "x")
    retry = h.registry.apply(request)
    result = parse(request, retry)
    assert result["event_revision"] == initial["event_revision"] == 1
    assert result["event_sha256"] == initial["event_sha256"]
    assert result["current"]["revision"] == 2
    assert result["current"]["local_state"] == "revoked"
    assert result["current"]["reasons"] == ["SELF_REVOKED"]
    assert result["current"]["allowed_operations"] == []
    h.send("REAUTHORIZE", "x", [2])
    later = parse(request, h.registry.apply(request))
    assert later["event_revision"] == 1
    assert later["current"]["generation"] == 2
    assert later["current"]["revision"] == 3
    result["current"]["target"]["sha256"] = "0" * 64
    assert response == initial


@pytest.mark.parametrize("field,value", [
    ("schema_version", "1.1"), ("request_id", "wrong"), ("repo_id", "synthetic:wrong"),
    ("request_sha256", "0" * 64), ("event_revision", True), ("event_revision", 0),
    ("event_revision", "1"), ("event_revision", 2), ("event_sha256", "A" * 64),
    ("event_sha256", "a" * 63), ("current", None),
])
def test_single_outer_field_rejection(field, value):
    _, request, response = valid()
    assert parse(request, response) == response
    response[field] = value
    with pytest.raises(ProtocolError):
        parse(request, response)


@pytest.mark.parametrize("field", ["schema_version", "request_id", "repo_id",
    "request_sha256", "event_revision", "event_sha256", "current"])
def test_missing_outer_field(field):
    _, request, response = valid()
    del response[field]
    with pytest.raises(ProtocolError):
        parse(request, response)


@pytest.mark.parametrize("field,value", [
    ("request_id", "wrong"), ("repo_id", "synthetic:wrong"),
    ("request_sha256", "0" * 64), ("target", obj("other")),
    ("revision", 0), ("diagnostic_only", 1), ("allowed_operations", ["generate_V"]),
    ("effective_state", "blocked"), ("reasons", ["SELF_REVOKED"]),
])
def test_current_reuses_full_query_contract_and_mutation_request_binding(field, value):
    _, request, response = valid()
    response["current"][field] = value
    with pytest.raises(ProtocolError):
        parse(request, response)


def test_absent_current_cannot_accompany_successful_mutation():
    _, request, response = valid()
    response["current"].update(generation=None, local_state="absent",
        effective_state="blocked", reasons=["NOT_REGISTERED"], dependencies=[])
    with pytest.raises(ProtocolError):
        parse(request, response)


def test_wrong_commit_revision_is_rejected_even_with_newer_current():
    h, request, response = valid()
    h.send("PAUSE", "x")
    response = h.registry.apply(request)
    response["event_revision"] = 2  # Current is valid at 2; initial commit was 1.
    with pytest.raises(ProtocolError):
        parse(request, response)


def test_canonical_outer_error_payload_and_request_format():
    _, request, response = valid()
    raw = canonical(response)
    duplicate = raw.replace(b'"event_revision":1', b'"event_revision":1,"event_revision":1')
    assert raw != duplicate
    for bad in (raw + b"\n", duplicate, bytearray(raw), b"\xff"):
        with pytest.raises(ProtocolError):
            parse_mutation_response(bad, request, "synthetic:q3")
    with pytest.raises(ProtocolError):
        parse(request, {**response, "approved": True})
    with pytest.raises(ProtocolError):
        parse(request, dict(schema_version="1.0", request_id="test",
            code="RECOVERY_REQUIRED", diagnostic_only=True))
    with pytest.raises(ProtocolError):
        parse_mutation_response(raw, request + b"\n", "synthetic:q3")
    with pytest.raises(ProtocolError):
        parse_mutation_response(raw, request, "production:q3")


def test_event_hash_format_cannot_prove_event_provenance():
    _, request, response = valid()
    response["event_sha256"] = sha256(b"different event").hexdigest()
    # No event bytes or trusted event witness are inputs to this parser.
    assert parse(request, response) == response
