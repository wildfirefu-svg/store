from __future__ import annotations

from hashlib import sha256

import pytest

from q3_registry_approvals import bind_approval
from q3_registry_protocol import ProtocolError, canonical


def digest(raw):
    return sha256(raw).hexdigest()


def fixture():
    old = dict(id="smth_258_mcq_0016", source_rule_id="synthetic:rule",
               explanation="合成旧解释：故答案为C。", answer="B",
               options={"A": "甲", "B": "乙", "C": "丙", "D": "丁"},
               _consistency_verified=True, extra_legacy={"keep": 1})
    new = dict(old, explanation="合成新解释：故答案为B。")
    rule = dict(id="synthetic:rule", original_text="合成文本", rule="合成命题")
    pins = dict(contract_sha256=digest(b"synthetic-contract"),
                package_sha256=digest(b"synthetic-package"),
                candidate_list_sha256=digest(b"synthetic-list"))
    review = dict(schema_version="1.0", record_type="q3_semantic_review",
                  contract_sha256=pins["contract_sha256"],
                  evidence_package_sha256=pins["package_sha256"],
                  candidate_list_sha256=pins["candidate_list_sha256"],
                  mcq_id=old["id"], mcq_sha256=digest(canonical(new)),
                  source_rule_id=rule["id"], source_rule_sha256=digest(canonical(rule)),
                  reviewer={}, checks={}, known_issues=[], conclusion="hold", limitations=[])
    a = dict(schema_version="1.0", record_type="q3_field_approval", decision="approve",
             scope="mcq_explanation_only", contract_sha256=pins["contract_sha256"],
             evidence_package_sha256=pins["package_sha256"],
             candidate_list_sha256=pins["candidate_list_sha256"], mcq_id=old["id"],
             old_record_sha256=digest(canonical(old)), new_record_sha256=digest(canonical(new)),
             old_record_ref=dict(commit="a" * 40,
                 path="knowledge_base/classic_texts/sanmingtonghui/all_mcq.jsonl",
                 blob_sha256=digest(b"synthetic historical blob")),
             fields=dict(explanation=new["explanation"]), source_rule_id=rule["id"],
             source_rule_sha256=digest(canonical(rule)), semantic_review_sha256=digest(canonical(review)),
             approver=dict(actor_id="synthetic:user", role="user_data_approver"),
             authorization_source=dict(channel="user_chat", conversation_id="synthetic:chat",
                                       message_id="synthetic:message", message_bytes_sha256=digest(b"synthetic message")))
    return a, pins, old, new, rule, review


def run(f):
    a, pins, old, new, rule, review = f
    raw = canonical(a)
    return bind_approval(raw, digest(raw), **pins, old_raw=canonical(old),
                         new_raw=canonical(new), rule_raw=canonical(rule), review_raw=canonical(review))


def test_fixed_full_records_and_identity_only_result():
    f = fixture()
    result = run(f)
    assert result.approval_raw == canonical(f[0])
    assert result.new_raw == canonical(f[3]) and result.old_raw == canonical(f[2])
    assert result.rule_raw == canonical(f[4]) and result.review_raw == canonical(f[5])
    assert not hasattr(result, "authorized")  # HOLD S accepted for identity only, never semantic clearance


@pytest.mark.parametrize("field,value", [
    ("schema_version", "1.2"), ("record_type", "other"), ("decision", "hold"),
    ("scope", "all"), ("mcq_id", "unknown"), ("old_record_sha256", "f" * 64),
    ("new_record_sha256", "f" * 64), ("source_rule_sha256", "f" * 64),
    ("semantic_review_sha256", "f" * 64), ("source_rule_id", "other"),
    ("contract_sha256", "f" * 64), ("evidence_package_sha256", "f" * 64),
    ("candidate_list_sha256", "f" * 64),
])
def test_wrong_identity(field, value):
    f = fixture()
    f[0][field] = value
    with pytest.raises(ProtocolError):
        run(f)


@pytest.mark.parametrize("field,value", [
    ("answer", "C"), ("_consistency_verified", 1), ("extra_legacy", {"keep": 1.0}),
    ("added", True), ("explanation", "other"),
])
def test_synchronizing_new_hash_does_not_expand_field_scope(field, value):
    f = fixture()
    f[3][field] = value
    f[0]["new_record_sha256"] = digest(canonical(f[3]))
    f[5]["mcq_sha256"] = f[0]["new_record_sha256"]
    f[0]["semantic_review_sha256"] = digest(canonical(f[5]))
    with pytest.raises(ProtocolError):
        run(f)


@pytest.mark.parametrize("value", [1, "true", False, None])
def test_old_truthy_flag_cannot_be_preserved(value):
    f = fixture()
    f[2]["_consistency_verified"] = f[3]["_consistency_verified"] = value
    f[0]["old_record_sha256"] = digest(canonical(f[2]))
    f[0]["new_record_sha256"] = digest(canonical(f[3]))
    f[5]["mcq_sha256"] = f[0]["new_record_sha256"]
    f[0]["semantic_review_sha256"] = digest(canonical(f[5]))
    with pytest.raises(ProtocolError):
        run(f)


@pytest.mark.parametrize("field", ["mcq_id", "mcq_sha256", "source_rule_id", "source_rule_sha256",
                                   "contract_sha256", "evidence_package_sha256", "candidate_list_sha256"])
def test_rehashed_review_must_bind_same_pair(field):
    f = fixture()
    f[5][field] = "f" * 64 if field.endswith("sha256") else "other"
    f[0]["semantic_review_sha256"] = digest(canonical(f[5]))
    with pytest.raises(ProtocolError):
        run(f)


@pytest.mark.parametrize("part,key,value", [
    ("fields", "answer", "B"), ("fields", "explanation", " "),
    ("approver", "role", "semantic_reviewer"), ("approver", "actor_id", ""),
    ("authorization_source", "channel", "assistant"),
    ("old_record_ref", "commit", "HEAD"), ("old_record_ref", "path", "../all_mcq.jsonl"),
    ("old_record_ref", "extra", True),
])
def test_nested_closed_schema(part, key, value):
    f = fixture()
    f[0][part][key] = value
    with pytest.raises(ProtocolError):
        run(f)


def test_noncanonical_approval_and_changed_bytes_rejected():
    f = fixture()
    a, pins, old, new, rule, review = f
    raw = canonical(a)
    for bad, expected in ((raw + b"\n", digest(raw + b"\n")), (raw + b" ", digest(raw))):
        with pytest.raises(ProtocolError):
            bind_approval(bad, expected, **pins, old_raw=canonical(old), new_raw=canonical(new),
                          rule_raw=canonical(rule), review_raw=canonical(review))


@pytest.mark.parametrize("field", list(fixture()[0]))
def test_missing_required_field(field):
    f = fixture()
    del f[0][field]
    with pytest.raises(ProtocolError):
        run(f)
