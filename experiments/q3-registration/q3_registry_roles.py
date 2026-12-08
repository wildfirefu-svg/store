"""Pure scope/role projections for the synthetic prototype, NOT authority.

Expected hashes come from the test harness, not the fetched document. No source
authenticity, appointment approval, current role status or semantic decision is
established here. MessageRefs are only shape-checked, not fetched or endorsed.
No production records, paths, registry state or SyntheticDecision are consumed.
"""
from __future__ import annotations

from hashlib import sha256

from q3_registry_protocol import (
    ProtocolError, canonical, decode_json, integer, keys, ordered, require, sha, text,
)


def _document(raw, expected):
    sha(expected)
    require(type(raw) is bytes, "immutable projection bytes")
    require(sha256(raw).hexdigest() == expected, "projection hash", "IDENTITY_MISMATCH")
    data = decode_json(raw)
    require(canonical(data) == raw, "canonical projection required")
    return data


def _fetch(fetch, expected):
    sha(expected)
    try:
        raw = fetch()
    except OSError as error:
        raise ProtocolError("AUTHORITY_UNAVAILABLE", "projection unavailable") from error
    return _document(raw, expected)


def _messages(values):
    require(type(values) is list and bool(values), "nonempty messages")
    for ref in values:
        keys(ref, ("channel", "conversation_id", "message_id", "representation",
                   "byte_length", "bytes_sha256"))
        require(ref["channel"] == "user_chat", "message channel")
        require(ref["representation"] == "codex_raw_jsonl_record_with_terminator_v1",
                "message representation")
        text(ref["conversation_id"])
        text(ref["message_id"])
        integer(ref["byte_length"], 1)
        sha(ref["bytes_sha256"])


def _kind(value):
    require(type(value) is str and value in ("rule", "mcq"), "subject kind")


def _scope(data):
    keys(data, ("schema_version", "record_type", "task_id", "contract_sha256",
                "candidate_list_sha256", "items", "confirmation_messages"))
    require(data["schema_version"] == "1.0" and
            data["record_type"] == "q3_trusted_task_scope", "scope version/type")
    require(data["task_id"] == "T17-v1", "task identity")
    sha(data["contract_sha256"])
    sha(data["candidate_list_sha256"])
    _messages(data["confirmation_messages"])
    require(type(data["items"]) is list, "items array")
    numbers = []
    for item in data["items"]:
        keys(item, ("item_number", "object_kind", "object_id", "object_sha256",
                    "related_objects", "issue_ids"))
        integer(item["item_number"], 1)
        numbers.append(item["item_number"])
        _kind(item["object_kind"])
        text(item["object_id"])
        sha(item["object_sha256"])
        ordered(item["issue_ids"], text)
        require(type(item["related_objects"]) is list, "related objects array")
        for related in item["related_objects"]:
            keys(related, ("kind", "id", "sha256"))
            _kind(related["kind"])
            text(related["id"])
            sha(related["sha256"])
    require(sorted(numbers) == list(range(1, 18)), "exact 17 item numbers", "SCOPE_MISMATCH")
    return data


def read_scope(fetch, expected_sha256):
    """Read once; return a detached, untrusted projection, not a grant."""
    return _scope(_fetch(fetch, expected_sha256))


def read_role(fetch, expected_sha256, scope_raw, scope_sha256):
    """Validate role assignments against the exact supplied scope bytes.

    The input scope is revalidated, never a mutable caller's parsed dict. A
    syntactically valid assignment is NOT an effective permission. Consumers
    still need externally checked appointments and registered generation state.
    """
    scope = _scope(_document(scope_raw, scope_sha256))
    data = _fetch(fetch, expected_sha256)
    keys(data, ("schema_version", "record_type", "actor_id", "actor_kind", "role",
                "scope_sha256", "assignments", "appointment_messages"))
    require(data["schema_version"] == "1.0" and data["record_type"] == "q3_role_grant",
            "role version/type")
    text(data["actor_id"])
    require(type(data["actor_kind"]) is str and data["actor_kind"] in ("user", "ai_agent"),
            "actor kind")
    purposes = {"user_data_approver": "approve_field", "semantic_reviewer": "review_semantics",
                "authority_verifier": "verify_authorization"}
    require(type(data["role"]) is str and data["role"] in purposes, "closed role")
    sha(data["scope_sha256"])
    require(data["scope_sha256"] == scope_sha256, "role scope binding", "SCOPE_MISMATCH")
    _messages(data["appointment_messages"])
    numbers = {item["item_number"] for item in scope["items"]}

    def assignment(item):
        keys(item, ("item_number", "purposes"))
        integer(item["item_number"], 1)
        require(item["item_number"] in numbers, "assigned item outside scope", "SCOPE_MISMATCH")
        ordered(item["purposes"], text, nonempty=True)
        require(item["purposes"] == [purposes[data["role"]]], "role purpose", "SCOPE_MISMATCH")

    ordered(data["assignments"], assignment, lambda item: item["item_number"], nonempty=True)
    return data
