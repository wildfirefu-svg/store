"""Synthetic A context composition; no registration or production permission."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from q3_registry_checks import CheckSnapshot, MessageInput, read_check
from q3_registry_membership import MembershipSnapshot, check_membership
from q3_registry_protocol import decode_json, require
from q3_registry_reviews import MechanicalReview, check_review
from q3_registry_roles import read_role


@dataclass(frozen=True)
class SourceInput:
    raw: bytes
    sha256: str
    verifier_raw: bytes
    verifier_sha256: str
    messages: tuple[MessageInput, ...]
    confirm: Callable


@dataclass(frozen=True)
class ApprovalContext:
    membership: MembershipSnapshot
    review: MechanicalReview
    checks: tuple[CheckSnapshot, ...]
    required_objects: tuple[tuple[str, str], ...]


def check_approval_context(approval_raw, approval_sha256, *, contract_sha256,
        package_sha256, candidate_raw, candidate_sha256, freeze_raw, freeze_sha256,
        fetch_history, rule_raw, review_raw, scope_raw, scope_sha256,
        reviewer_raw, reviewer_sha256, approver_raw, approver_sha256,
        item_number, resolve, field_check, confirmation_check):
    """Compose synthetic evidence only; returned dependencies are NOT effective.

    No message text classifier infers approval. Confirm callbacks stand in for
    verifier endorsement; neither they nor this result establish source truth,
    H_A/H_S recognition, role appointments or current registry/revocation state.
    S semantic-confirmation registration remains a separate dependency obligation.
    """
    require(type(field_check) is SourceInput and type(confirmation_check) is SourceInput,
            "two independently selected source checks")
    membership = check_membership(approval_raw, approval_sha256,
        contract_sha256=contract_sha256, package_sha256=package_sha256,
        candidate_raw=candidate_raw, candidate_sha256=candidate_sha256,
        freeze_raw=freeze_raw, freeze_sha256=freeze_sha256, fetch_history=fetch_history,
        rule_raw=rule_raw, review_raw=review_raw)
    a = decode_json(membership.binding.approval_raw)
    review = check_review(review_raw, a["semantic_review_sha256"], scope_raw=scope_raw,
        scope_sha256=scope_sha256, role_raw=reviewer_raw, role_sha256=reviewer_sha256,
        item_number=item_number, package_sha256=package_sha256, resolve=resolve)
    role = read_role(lambda: approver_raw, approver_sha256, scope_raw, scope_sha256)
    require(role["actor_kind"] == "user" and role["role"] == "user_data_approver" and
            role["actor_id"] == a["approver"]["actor_id"], "approver identity", "APPROVAL_INVALID")
    require(any(x["item_number"] == item_number and x["purposes"] == ["approve_field"]
                for x in role["assignments"]), "approver item scope", "APPROVAL_INVALID")
    checks = tuple(read_check(lambda: source.raw, source.sha256, target_sha256=approval_sha256,
        purpose=purpose, role_raw=source.verifier_raw, role_sha256=source.verifier_sha256,
        scope_raw=scope_raw, scope_sha256=scope_sha256, item_number=item_number,
        messages=source.messages, confirm=source.confirm)
        for source, purpose in ((field_check, "field_approval"),
                                (confirmation_check, "approval_confirmation")))
    # Compare the original approval's exact locator, not a contextual assistant paraphrase.
    matches = []
    for message in field_check.messages:
        ref = decode_json(message.ref_raw)
        projected = dict(channel=ref["channel"], conversation_id=ref["conversation_id"],
                         message_id=ref["message_id"], message_bytes_sha256=ref["bytes_sha256"])
        if projected == a["authorization_source"] and message.expected_role == "user":
            matches.append(message)
    require(len(matches) == 1, "exact original user message required", "APPROVAL_INVALID")
    required = tuple(sorted(set(review.binding.required_objects + (
        ("S", a["semantic_review_sha256"]), ("role_grant", approver_sha256),
        ("role_grant", field_check.verifier_sha256), ("role_grant", confirmation_check.verifier_sha256)))))
    return ApprovalContext(membership, review, checks, required)
