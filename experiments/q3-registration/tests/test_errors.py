from __future__ import annotations

import pytest

from q3_registry_errors import ERROR_EXITS, error_response, parse_error_response
from q3_registry_protocol import ProtocolError, canonical


EXPECTED = {
    "FORMAT_INVALID": 1, "IDENTITY_MISMATCH": 1, "SCOPE_MISMATCH": 1,
    "APPROVAL_INVALID": 1, "REVIEW_BLOCKED": 1, "STATE_TRANSITION_INVALID": 1,
    "DECISION_NOT_FRESH": 1, "REVISION_CONFLICT": 1, "REQUEST_ID_CONFLICT": 1,
    "AUTHORITY_UNAVAILABLE": 3, "RECOVERY_REQUIRED": 3,
}


@pytest.mark.parametrize("code,exit_code", EXPECTED.items())
def test_every_spec_error_is_diagnostic_and_never_success(code, exit_code):
    value = error_response(code, "synthetic-error")
    assert value == dict(schema_version="1.0", request_id="synthetic-error",
                         code=code, diagnostic_only=True)
    assert parse_error_response(canonical(value), "synthetic-error") == value
    assert ERROR_EXITS[code] == exit_code != 0


def test_closed_error_code_set():
    assert set(ERROR_EXITS) == set(EXPECTED)


@pytest.mark.parametrize("code", ["UNKNOWN", "NOT_REGISTERED", "", None, True, {}, "format_invalid"])
def test_unknown_error_cannot_be_mapped_to_success(code):
    with pytest.raises(ProtocolError):
        error_response(code, "test")
    value = dict(schema_version="1.0", request_id="test", code=code, diagnostic_only=True)
    with pytest.raises(ProtocolError):
        parse_error_response(canonical(value), "test")


@pytest.mark.parametrize("field,value", [
    ("schema_version", "1.2"), ("request_id", "other"), ("request_id", None),
    ("request_id", True), ("diagnostic_only", 1), ("diagnostic_only", False),
])
def test_single_bad_error_field(field, value):
    data = error_response("RECOVERY_REQUIRED", "test")
    assert parse_error_response(canonical(data), "test") == data
    data[field] = value
    with pytest.raises(ProtocolError):
        parse_error_response(canonical(data), "test")


@pytest.mark.parametrize("field", ["schema_version", "request_id", "code", "diagnostic_only"])
def test_missing_error_field(field):
    data = error_response("FORMAT_INVALID", "test")
    del data[field]
    with pytest.raises(ProtocolError):
        parse_error_response(canonical(data), "test")


def test_unparsed_request_uses_null_not_an_invented_id():
    data = error_response("FORMAT_INVALID", None)
    assert data["request_id"] is None
    assert parse_error_response(canonical(data), None) == data
    data["request_id"] = "invented"
    with pytest.raises(ProtocolError):
        parse_error_response(canonical(data), None)
    for value in (True, " ", 0):
        with pytest.raises(ProtocolError):
            error_response("FORMAT_INVALID", value)


def test_error_exact_bytes_and_no_fake_success_fields():
    data = error_response("RECOVERY_REQUIRED", "test")
    raw = canonical(data)
    duplicate = raw.replace(b'"code":"RECOVERY_REQUIRED"',
                            b'"code":"RECOVERY_REQUIRED","code":"RECOVERY_REQUIRED"')
    assert duplicate != raw
    for bad in (raw + b"\n", duplicate, bytearray(raw), b"\xff"):
        with pytest.raises(ProtocolError):
            parse_error_response(bad, "test")
    for field in ("event_revision", "allowed_operations", "target"):
        with pytest.raises(ProtocolError):
            parse_error_response(canonical({**data, field: 1}), "test")
