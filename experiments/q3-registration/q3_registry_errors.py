"""Synthetic diagnostic errors from G-R1 section 10, not authority."""
from __future__ import annotations

from types import MappingProxyType

from q3_registry_protocol import canonical, decode_json, keys, require, text


ERROR_EXITS = MappingProxyType({
    "FORMAT_INVALID": 1, "IDENTITY_MISMATCH": 1, "SCOPE_MISMATCH": 1,
    "APPROVAL_INVALID": 1, "REVIEW_BLOCKED": 1, "STATE_TRANSITION_INVALID": 1,
    "DECISION_NOT_FRESH": 1, "REVISION_CONFLICT": 1, "REQUEST_ID_CONFLICT": 1,
    "AUTHORITY_UNAVAILABLE": 3, "RECOVERY_REQUIRED": 3,
})


def error_response(code, request_id):
    require(type(code) is str and code in ERROR_EXITS, "known error code")
    if request_id is not None:
        text(request_id)
    return dict(schema_version="1.0", request_id=request_id, code=code, diagnostic_only=True)


def parse_error_response(raw, request_id):
    data = decode_json(raw)
    keys(data, ("schema_version", "request_id", "code", "diagnostic_only"))
    require(canonical(data) == raw, "canonical error bytes")
    expected = error_response(data["code"], request_id)
    require(data["schema_version"] == expected["schema_version"] and
            data["diagnostic_only"] is True, "diagnostic error version/type")
    require(data["request_id"] == expected["request_id"],
            "error request binding", "IDENTITY_MISMATCH")
    return data
