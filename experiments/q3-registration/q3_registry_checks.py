"""Synthetic SourceCheck composition. No registration or production authority.

The harness supplies independent object pins, selected messages and a confirmation
double. That double stands in for authenticated verifier confirmation AND current
role eligibility; this module does not implement those trust roots or revocation.
No text classifier infers approval from a user message. No real logs are opened.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from typing import Callable

from q3_registry_protocol import (
    ProtocolError, canonical, decode_json, integer, keys, require, sha, text,
)
from q3_registry_roles import read_role
from q3_registry_sources import MessageSnapshot, read_message


@dataclass(frozen=True)
class MessageInput:
    ref_raw: bytes
    conversation_id: str
    expected_role: str
    fetch: Callable[[], bytes]


@dataclass(frozen=True)
class CheckSnapshot:
    raw: bytes
    messages: tuple[MessageSnapshot, ...]


def read_check(fetch, expected_sha256, *, target_sha256, purpose, role_raw,
               role_sha256, scope_raw, scope_sha256, item_number, messages, confirm):
    """Return immutable checked bytes, NOT a usable permission or decision.

    confirm(check_hash, role_hash, item) is an explicitly synthetic test oracle.
    Production needs authenticated source/role state in the same decision
    snapshot; a callback returning True is not a deployment security boundary.
    """
    sha(expected_sha256)
    sha(target_sha256)
    purposes = ("role_appointment", "task_scope", "semantic_confirmation", "field_approval",
                "approval_confirmation", "state_change", "bootstrap")
    require(type(purpose) is str and purpose in purposes, "expected purpose")
    integer(item_number, 1)
    require(type(messages) is tuple and bool(messages), "fixed nonempty source selection")
    # Validate and decode all expected refs BEFORE any external callbacks.
    refs = []
    for source in messages:
        require(type(source) is MessageInput, "source input")
        ref = decode_json(source.ref_raw)
        require(canonical(ref) == source.ref_raw, "canonical expected ref")
        refs.append(ref)
    role = read_role(lambda: role_raw, role_sha256, scope_raw, scope_sha256)
    require(role["role"] == "authority_verifier", "verifier role required", "APPROVAL_INVALID")
    require(any(a["item_number"] == item_number and a["purposes"] == ["verify_authorization"]
                for a in role["assignments"]), "verifier item scope", "APPROVAL_INVALID")
    try:
        raw = fetch()
    except OSError as error:
        raise ProtocolError("AUTHORITY_UNAVAILABLE", "check unavailable") from error
    require(type(raw) is bytes, "immutable check bytes")
    require(sha256(raw).hexdigest() == expected_sha256, "check hash", "IDENTITY_MISMATCH")
    data = decode_json(raw)
    require(canonical(data) == raw, "canonical check")
    keys(data, ("schema_version", "record_type", "verifier_actor_id", "messages",
                "target_sha256", "purpose", "result", "limitations"))
    require(data["schema_version"] == "1.0" and data["record_type"] == "q3_source_check",
            "check version/type")
    text(data["verifier_actor_id"])
    sha(data["target_sha256"])
    require(data["target_sha256"] == target_sha256, "check target", "IDENTITY_MISMATCH")
    require(data["purpose"] == purpose, "check purpose", "SCOPE_MISMATCH")
    require(data["verifier_actor_id"] == role["actor_id"], "check verifier", "APPROVAL_INVALID")
    require(data["result"] == "verified", "check not verified", "APPROVAL_INVALID")
    require(type(data["limitations"]) is list, "limitations array")
    for limitation in data["limitations"]:
        text(limitation)
    require(canonical(data["messages"]) == canonical(refs), "selected messages differ", "IDENTITY_MISMATCH")
    snapshots = tuple(read_message(source.fetch, ref, source.conversation_id, source.expected_role)
                      for source, ref in zip(messages, refs, strict=True))
    try:
        confirmed = confirm(expected_sha256, role_sha256, item_number)
    except OSError as error:
        raise ProtocolError("AUTHORITY_UNAVAILABLE", "confirmation unavailable") from error
    require(confirmed is True, "external verifier confirmation required", "APPROVAL_INVALID")
    return CheckSnapshot(raw, snapshots)
