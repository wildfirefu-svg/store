from __future__ import annotations

from dataclasses import replace

import pytest

from q3_registry_approval_context import SourceInput, check_approval_context
from q3_registry_checks import MessageInput
from q3_registry_protocol import ProtocolError, canonical, decode_json
from test_membership import fixture as member_fixture, pretty
from test_reviews import fixture as review_fixture
from test_approvals import digest
from test_sources import fixture as message_fixture


def fixture():
    a, pins, freeze, candidate, history, rule, _ = member_fixture()
    review, rargs, evidence = review_fixture()
    scope = decode_json(rargs["scope_raw"])
    reviewer = decode_json(rargs["role_raw"])
    cr = pretty(candidate)
    review.update(contract_sha256=pins["contract_sha256"],
                  evidence_package_sha256=pins["package_sha256"], candidate_list_sha256=digest(cr),
                  mcq_sha256=a["new_record_sha256"], source_rule_id=rule["id"],
                  source_rule_sha256=digest(canonical(rule)))
    scope.update(contract_sha256=review["contract_sha256"], candidate_list_sha256=digest(cr))
    scope["items"][0].update(object_sha256=review["mcq_sha256"],
        related_objects=[dict(kind="rule", id=rule["id"], sha256=review["source_rule_sha256"])])
    sr = canonical(scope)
    reviewer["scope_sha256"] = digest(sr)
    approver = dict(reviewer, actor_id="synthetic:user", actor_kind="user", role="user_data_approver",
                    assignments=[dict(item_number=1, purposes=["approve_field"])])
    verifier = dict(reviewer, actor_id="synthetic:verifier", role="authority_verifier",
                    assignments=[dict(item_number=1, purposes=["verify_authorization"])])
    msg, ref = message_fixture()
    a["candidate_list_sha256"] = digest(cr)
    a["semantic_review_sha256"] = digest(canonical(review))
    a["authorization_source"] = dict(channel="user_chat", conversation_id=ref["conversation_id"],
        message_id=ref["message_id"], message_bytes_sha256=ref["bytes_sha256"])
    ar = canonical(a)
    def source(purpose):
        raw = canonical(dict(schema_version="1.0", record_type="q3_source_check",
            verifier_actor_id=verifier["actor_id"], messages=[ref], target_sha256=digest(ar),
            purpose=purpose, result="verified", limitations=["synthetic test only"]))
        return SourceInput(raw, digest(raw), canonical(verifier), digest(canonical(verifier)),
            (MessageInput(canonical(ref), ref["conversation_id"], "user", lambda: msg),), lambda *args: True)
    args = dict(contract_sha256=pins["contract_sha256"], package_sha256=pins["package_sha256"],
        candidate_raw=cr, candidate_sha256=digest(cr), freeze_raw=pretty(freeze),
        freeze_sha256=digest(pretty(freeze)), fetch_history=lambda *args: history,
        rule_raw=canonical(rule), review_raw=canonical(review), scope_raw=sr, scope_sha256=digest(sr),
        reviewer_raw=canonical(reviewer), reviewer_sha256=digest(canonical(reviewer)),
        approver_raw=canonical(approver), approver_sha256=digest(canonical(approver)),
        item_number=1, resolve=lambda locator: evidence,
        field_check=source("field_approval"), confirmation_check=source("approval_confirmation"))
    return ar, args


def run(raw, args):
    return check_approval_context(raw, digest(raw), **args)


def test_complete_context_has_snapshots_not_permission():
    raw, args = fixture()
    result = run(raw, args)
    assert result.membership.binding.approval_raw == raw
    assert result.review.binding.review_raw == args["review_raw"]
    assert [c.raw for c in result.checks] == [args["field_check"].raw, args["confirmation_check"].raw]
    assert result.required_objects == tuple(sorted({
        ("S", digest(args["review_raw"])), ("task_scope", args["scope_sha256"]),
        ("role_grant", args["reviewer_sha256"]), ("role_grant", args["approver_sha256"]),
        ("role_grant", args["field_check"].verifier_sha256)}))
    assert not hasattr(result, "authorized")


@pytest.mark.parametrize("slot", ["field_check", "confirmation_check"])
@pytest.mark.parametrize("failure", ["missing", "confirmation", "purpose", "message"])
def test_both_source_gates_required(slot, failure):
    raw, args = fixture()
    source = args[slot]
    if failure == "missing":
        args[slot] = None
    elif failure == "confirmation":
        args[slot] = replace(source, confirm=lambda *args: False)
    elif failure == "purpose":
        data = decode_json(source.raw)
        data["purpose"] = "semantic_confirmation"
        changed = canonical(data)
        args[slot] = replace(source, raw=changed, sha256=digest(changed))
    else:
        msg = source.messages[0]
        args[slot] = replace(source, messages=(replace(msg, fetch=lambda: b"changed"),))
    with pytest.raises(ProtocolError):
        run(raw, args)


@pytest.mark.parametrize("change", ["actor", "kind", "role", "assignment"])
def test_approver_role_not_just_self_signature(change):
    raw, args = fixture()
    role = decode_json(args["approver_raw"])
    if change == "assignment":
        role["assignments"][0]["item_number"] = 2
    elif change == "role":
        role["role"] = "semantic_reviewer"
        role["assignments"][0]["purposes"] = ["review_semantics"]
    else:
        role["actor_id" if change == "actor" else "actor_kind"] = "other" if change == "actor" else "ai_agent"
    args["approver_raw"] = canonical(role)
    args["approver_sha256"] = digest(args["approver_raw"])
    with pytest.raises(ProtocolError):
        run(raw, args)


@pytest.mark.parametrize("failure", ["evidence", "history", "item"])
def test_lower_layers_not_bypassed(failure):
    raw, args = fixture()
    if failure == "item":
        args["item_number"] = 2
    else:
        args["resolve" if failure == "evidence" else "fetch_history"] = lambda *args: b"changed"
    with pytest.raises(ProtocolError):
        run(raw, args)


def test_rehashed_A_with_wrong_authorization_message_still_rejected():
    raw, args = fixture()
    a = decode_json(raw)
    a["authorization_source"]["message_id"] = "different"
    raw = canonical(a)
    for slot in ("field_check", "confirmation_check"):
        source = args[slot]
        data = decode_json(source.raw)
        data["target_sha256"] = digest(raw)
        cr = canonical(data)
        args[slot] = replace(source, raw=cr, sha256=digest(cr))
    with pytest.raises(ProtocolError, match="original user message"):
        run(raw, args)


def test_assistant_paraphrase_cannot_be_original_approval():
    raw, args = fixture()
    a = decode_json(raw)
    source = args["field_check"]
    message = source.messages[0]
    payload = decode_json(message.fetch())
    payload["payload"]["role"] = "assistant"
    msg = canonical(payload) + b"\n"
    ref = decode_json(message.ref_raw)
    ref.update(byte_length=len(msg), bytes_sha256=digest(msg))
    selected = replace(message, ref_raw=canonical(ref), expected_role="assistant", fetch=lambda: msg)
    data = decode_json(source.raw)
    data["messages"] = [ref]
    args["field_check"] = replace(source, raw=canonical(data), sha256=digest(canonical(data)), messages=(selected,))
    a["authorization_source"]["message_bytes_sha256"] = digest(msg)
    raw = canonical(a)
    for slot in ("field_check", "confirmation_check"):
        source = args[slot]
        data = decode_json(source.raw)
        data["target_sha256"] = digest(raw)
        cr = canonical(data)
        args[slot] = replace(source, raw=cr, sha256=digest(cr))
    with pytest.raises(ProtocolError, match="original user message"):
        run(raw, args)


def test_distinct_confirmation_verifier_is_also_a_dependency():
    raw, args = fixture()
    source = args["confirmation_check"]
    role = decode_json(source.verifier_raw)
    role["actor_id"] = "synthetic:second-verifier"
    vr = canonical(role)
    check = decode_json(source.raw)
    check["verifier_actor_id"] = role["actor_id"]
    cr = canonical(check)
    args["confirmation_check"] = replace(source, raw=cr, sha256=digest(cr), verifier_raw=vr, verifier_sha256=digest(vr))
    result = run(raw, args)
    assert len(result.required_objects) == 6
    assert ("role_grant", digest(vr)) in result.required_objects
    assert ("role_grant", args["field_check"].verifier_sha256) in result.required_objects
