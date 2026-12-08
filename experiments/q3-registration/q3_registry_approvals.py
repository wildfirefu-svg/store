"""Synthetic A identity projection only; no authority or registry integration."""
from __future__ import annotations

from dataclasses import dataclass
import re

from q3_registry_protocol import canonical, keys, require, sha, text
from q3_registry_roles import _document


@dataclass(frozen=True)
class ApprovalBinding:
    approval_raw: bytes
    old_raw: bytes
    new_raw: bytes
    rule_raw: bytes
    review_raw: bytes


def bind_approval(raw, expected_sha256, *, contract_sha256, package_sha256,
                  candidate_list_sha256, old_raw, new_raw, rule_raw, review_raw):
    """Bind full-record identities, NOT approval validity or historical membership.

    Inputs are synthetic canonical object bytes pinned by the harness. The caller
    still owes freeze/blob membership, candidate-list membership, unique targets,
    role/source confirmation, complete S checks and current HOLD/state checks.
    No filename, real commit/path, message or production record is opened here.
    """
    a = _document(raw, expected_sha256)
    keys(a, ("schema_version", "record_type", "decision", "scope", "contract_sha256",
             "evidence_package_sha256", "candidate_list_sha256", "mcq_id", "old_record_sha256",
             "new_record_sha256", "old_record_ref", "fields", "source_rule_id",
             "source_rule_sha256", "semantic_review_sha256", "approver", "authorization_source"))
    require(a["schema_version"] == "1.0" and a["record_type"] == "q3_field_approval" and
            a["decision"] == "approve" and a["scope"] == "mcq_explanation_only", "approval constants")
    require(a["mcq_id"] in ("smth_160_mcq_0005", "smth_258_mcq_0016", "smth_302_mcq_0006"), "Q3 id")
    text(a["source_rule_id"])
    for name in ("contract_sha256", "evidence_package_sha256", "candidate_list_sha256",
                 "old_record_sha256", "new_record_sha256", "source_rule_sha256", "semantic_review_sha256"):
        sha(a[name])
    for name, expected in (("contract_sha256", contract_sha256),
                           ("evidence_package_sha256", package_sha256),
                           ("candidate_list_sha256", candidate_list_sha256)):
        sha(expected)
        require(a[name] == expected, "approval input anchors", "IDENTITY_MISMATCH")
    ref = a["old_record_ref"]
    keys(ref, ("commit", "path", "blob_sha256"))
    require(type(ref["commit"]) is str and re.fullmatch("[0-9a-f]{40}", ref["commit"]) is not None,
            "full historical commit syntax")
    require(ref["path"] == "knowledge_base/classic_texts/sanmingtonghui/all_mcq.jsonl", "historical path")
    sha(ref["blob_sha256"])
    keys(a["fields"], ("explanation",))
    text(a["fields"]["explanation"])
    keys(a["approver"], ("actor_id", "role"))
    text(a["approver"]["actor_id"])
    require(a["approver"]["role"] == "user_data_approver", "approver role shape")
    source = a["authorization_source"]
    keys(source, ("channel", "conversation_id", "message_id", "message_bytes_sha256"))
    require(source["channel"] == "user_chat", "source channel")
    text(source["conversation_id"])
    text(source["message_id"])
    sha(source["message_bytes_sha256"])
    old = _document(old_raw, a["old_record_sha256"])
    new = _document(new_raw, a["new_record_sha256"])
    rule = _document(rule_raw, a["source_rule_sha256"])
    s = _document(review_raw, a["semantic_review_sha256"])
    require(all(type(v) is dict for v in (old, new, rule, s)), "record objects")
    require(old.get("id") == new.get("id") == a["mcq_id"] and
            old.get("source_rule_id") == new.get("source_rule_id") == rule.get("id") == a["source_rule_id"],
            "record ids and foreign key", "SCOPE_MISMATCH")
    require("explanation" in old, "old explanation required")
    text(old["explanation"])
    require(old.get("_consistency_verified") is True, "strict preserved flag", "SCOPE_MISMATCH")
    expected_new = dict(old, explanation=a["fields"]["explanation"])
    require(canonical(expected_new) == new_raw, "explanation-only full record", "SCOPE_MISMATCH")
    # This is deliberately an identity projection, not a full S/semantic validator.
    expected_s = dict(schema_version="1.0", record_type="q3_semantic_review",
                      contract_sha256=a["contract_sha256"], evidence_package_sha256=a["evidence_package_sha256"],
                      candidate_list_sha256=a["candidate_list_sha256"], mcq_id=a["mcq_id"],
                      mcq_sha256=a["new_record_sha256"], source_rule_id=a["source_rule_id"],
                      source_rule_sha256=a["source_rule_sha256"])
    require(all(s.get(k) == v for k, v in expected_s.items()), "review pair binding", "SCOPE_MISMATCH")
    return ApprovalBinding(raw, old_raw, new_raw, rule_raw, review_raw)
