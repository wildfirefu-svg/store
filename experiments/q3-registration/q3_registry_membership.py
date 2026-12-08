"""Synthetic targeted membership only, not full freeze validation or authority."""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256

from q3_registry_approvals import ApprovalBinding, bind_approval
from q3_registry_protocol import ProtocolError, canonical, decode_json, keys, require, sha, text
from q3_registry_roles import _document


@dataclass(frozen=True)
class MembershipSnapshot:
    binding: ApprovalBinding
    freeze_raw: bytes
    candidate_raw: bytes
    history_raw: bytes


def _artifact(raw, expected):
    sha(expected)
    require(type(raw) is bytes, "immutable artifact")
    require(sha256(raw).hexdigest() == expected, "raw artifact hash", "IDENTITY_MISMATCH")
    value = decode_json(raw)
    require(type(value) is dict, "artifact object")
    return value


def _one(rows, target):
    require(type(rows) is list, "record array")
    matches = []
    for row in rows:
        require(type(row) is dict, "record object")
        text(row.get("id"))
        if row["id"] == target:
            matches.append(row)
    require(len(matches) == 1, "unique target required", "REPLAY_INVALID")
    return matches[0]


def check_membership(approval_raw, approval_sha256, *, contract_sha256, package_sha256,
                     candidate_raw, candidate_sha256, freeze_raw, freeze_sha256,
                     fetch_history, rule_raw, review_raw):
    """Read one pinned history blob once; no Git/filesystem or authority access.

    Freeze and draft are legacy artifacts: hash raw bytes, not canonicalized files.
    Only consumed projections are validated, NOT all books/counts/generator fields
    or draft metadata. Unrelated duplicate ids retain multiplicity. Caller-owned
    fetch must eventually prove Git commit/path and freeze trust, not self-attest.
    """
    a = _document(approval_raw, approval_sha256)
    require(type(a) is dict, "approval object")
    target = a.get("mcq_id")
    text(target)
    freeze = _artifact(freeze_raw, freeze_sha256)
    candidate = _artifact(candidate_raw, candidate_sha256)
    require(candidate.get("artifact_type") == "approval_draft_not_revision_manifest" and
            candidate.get("draft_version") == "1.0", "candidate format")
    require(candidate.get("evidence_package_sha256") == package_sha256, "candidate package", "IDENTITY_MISMATCH")
    item = _one(candidate.get("mcqs"), target)
    old_raw = canonical(item.get("old_record"))
    new_raw = canonical(item.get("candidate_record"))
    binding = bind_approval(approval_raw, approval_sha256, contract_sha256=contract_sha256,
                            package_sha256=package_sha256, candidate_list_sha256=candidate_sha256,
                            old_raw=old_raw, new_raw=new_raw, rule_raw=rule_raw, review_raw=review_raw)
    ref = a["old_record_ref"]
    require(item.get("kind") == "mcq" and item.get("path") == ref["path"] and
            item.get("linked_rule_id") == a["source_rule_id"], "candidate target", "SCOPE_MISMATCH")
    require(item.get("old_record_sha256") == a["old_record_sha256"] and
            item.get("candidate_record_sha256") == a["new_record_sha256"], "candidate hashes", "IDENTITY_MISMATCH")
    expected_fields = {"explanation": {"old": decode_json(old_raw)["explanation"], "new": a["fields"]["explanation"]}}
    require(canonical(item.get("fields")) == canonical(expected_fields), "candidate field values", "SCOPE_MISMATCH")
    require(freeze.get("frozen_at_commit") == ref["commit"], "frozen commit", "IDENTITY_MISMATCH")
    book = freeze.get("books")
    require(type(book) is dict and type(book.get("sanmingtonghui")) is dict, "freeze books")
    vector = book["sanmingtonghui"].get("all_mcq")
    require(type(vector) is dict and vector.get("present") is True, "present MCQ vector")
    entry = _one(vector.get("records"), target)
    keys(entry, ("id", "sha256"))
    sha(entry["sha256"])
    require(entry["sha256"] == a["old_record_sha256"], "stored freeze hash", "IDENTITY_MISMATCH")
    try:
        history_raw = fetch_history(ref["commit"], ref["path"])
    except (OSError, LookupError) as error:
        raise ProtocolError("AUTHORITY_UNAVAILABLE", "history unavailable") from error
    require(type(history_raw) is bytes, "immutable history")
    require(sha256(history_raw).hexdigest() == ref["blob_sha256"], "history blob hash", "IDENTITY_MISMATCH")
    # Parse all nonblank JSONL records; no dictionary overwrite, no line-number trust.
    records = [decode_json(line) for line in history_raw.splitlines() if line.strip()]
    historical = _one(records, target)
    require(canonical(historical) == old_raw, "historical full record", "IDENTITY_MISMATCH")
    return MembershipSnapshot(binding, freeze_raw, candidate_raw, history_raw)
