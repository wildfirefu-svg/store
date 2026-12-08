from __future__ import annotations

from dataclasses import replace
from hashlib import sha256

import pytest

from q3_registry_checks import MessageInput
from q3_registry_protocol import ProtocolError, canonical, decode_json
from q3_registry_role_context import scope_context, role_context
from test_roles import scope, grant
from test_sources import fixture


def digest(raw):
    return sha256(raw).hexdigest()


def case(kind):
    message, ref = fixture()
    s = scope()
    s["confirmation_messages"] = [ref]
    sr = canonical(s)
    g = grant(s)
    g["appointment_messages"] = [ref]
    raw = sr if kind == "scope" else canonical(g)
    verifier = grant(s)
    verifier.update(actor_id="synthetic:independent-verifier", role="authority_verifier",
                    assignments=[dict(item_number=1, purposes=["verify_authorization"])])
    vr = canonical(verifier)
    check = dict(schema_version="1.0", record_type="q3_source_check",
                 verifier_actor_id=verifier["actor_id"], messages=[ref],
                 target_sha256=digest(raw), purpose="task_scope" if kind == "scope" else "role_appointment",
                 result="verified", limitations=["Synthetic only; bootstrap not established"])
    args = dict(verifier_raw=vr, verifier_sha256=digest(vr), item_number=1,
                messages=(MessageInput(canonical(ref), "test-conversation", "user", lambda: message),),
                confirm=lambda *values: True)
    if kind == "role":
        args.update(scope_raw=sr, scope_sha256=digest(sr))
    return raw, check, args


def run(kind, raw, check, args, pin=None):
    cr = canonical(check)
    reader = scope_context if kind == "scope" else role_context
    return reader(raw, pin or digest(raw), check_raw=cr, check_sha256=digest(cr), **args)


@pytest.mark.parametrize("kind", ["scope", "role"])
def test_snapshot_binds_projection_check_and_same_source_bytes(kind):
    raw, check, args = case(kind)
    calls = []
    source = args["messages"][0]
    message = source.fetch()
    backing = [message]

    def fetch():
        calls.append("message")
        before = backing[0]
        backing[0] = b"replacement"
        return before

    args["messages"] = (replace(source, fetch=fetch),)
    args["confirm"] = lambda *values: calls.append("confirm") or check.update(result="rejected") or True
    before = canonical(check)
    result = run(kind, raw, check, args)
    assert result.raw == raw and result.source_check.raw == before
    assert result.source_check.messages[0].raw == message
    assert calls == ["message", "confirm"] and backing == [b"replacement"]
    assert check["result"] == "rejected"


@pytest.mark.parametrize("kind", ["scope", "role"])
@pytest.mark.parametrize("mode", ["replace", "omit", "add", "reorder"])
def test_projection_refs_must_equal_selected_checked_messages_before_callbacks(kind, mode):
    raw, check, args = case(kind)
    data = decode_json(raw)
    field = "confirmation_messages" if kind == "scope" else "appointment_messages"
    ref1 = check["messages"][0]
    ref2 = dict(ref1, conversation_id="synthetic:second-chat")
    data[field] = [ref1, ref2]
    check["messages"] = [ref1, ref2]
    source1 = args["messages"][0]
    source2 = replace(source1, ref_raw=canonical(ref2), conversation_id="synthetic:second-chat")
    args["messages"] = (source1, source2)
    if mode == "replace":
        data[field][0] = dict(ref1, message_id="other-message")
    elif mode == "omit":
        data[field].pop()
    elif mode == "add":
        data[field].append(dict(ref1, conversation_id="synthetic:third-chat"))
    else:
        data[field].reverse()
    raw = canonical(data)
    check["target_sha256"] = digest(raw)
    if kind == "scope":
        verifier = decode_json(args["verifier_raw"])
        verifier["scope_sha256"] = digest(raw)
        args.update(verifier_raw=canonical(verifier), verifier_sha256=digest(canonical(verifier)))
    called = []
    args["messages"] = tuple(replace(s, fetch=lambda fetch=s.fetch: called.append("fetch") or fetch())
                             for s in args["messages"])
    args["confirm"] = lambda *values: called.append("confirm") or True
    with pytest.raises(ProtocolError, match="projection message selection"):
        run(kind, raw, check, args)
    assert called == []


@pytest.mark.parametrize("kind", ["scope", "role"])
@pytest.mark.parametrize("field,value", [
    ("target_sha256", "e" * 64), ("purpose", "state_change"), ("result", "rejected"),
])
def test_valid_projection_does_not_replace_target_purpose_or_verified_check(kind, field, value):
    raw, check, args = case(kind)
    check[field] = value
    with pytest.raises(ProtocolError):
        run(kind, raw, check, args)


@pytest.mark.parametrize("kind", ["scope", "role"])
@pytest.mark.parametrize("mode", ["missing", "wrong_user_role", "unconfirmed", "wrong_pin"])
def test_unchanged_refs_cannot_replace_actual_source_or_confirmation(kind, mode):
    raw, check, args = case(kind)
    source = args["messages"][0]
    if mode == "missing":
        def unavailable():
            raise OSError("synthetic source unavailable")
        args["messages"] = (replace(source, fetch=unavailable),)
    elif mode == "wrong_user_role":
        message, ref = fixture(role="assistant")
        data = decode_json(raw)
        field = "confirmation_messages" if kind == "scope" else "appointment_messages"
        data[field] = [ref]
        raw = canonical(data)
        check.update(messages=[ref], target_sha256=digest(raw))
        args["messages"] = (MessageInput(canonical(ref), "test-conversation", "user", lambda: message),)
        if kind == "scope":
            verifier = decode_json(args["verifier_raw"])
            verifier["scope_sha256"] = digest(raw)
            args.update(verifier_raw=canonical(verifier), verifier_sha256=digest(canonical(verifier)))
    elif mode == "unconfirmed":
        args["confirm"] = lambda *values: False
    with pytest.raises(ProtocolError):
        run(kind, raw, check, args, pin="e" * 64 if mode == "wrong_pin" else None)


@pytest.mark.parametrize("kind", ["scope", "role"])
def test_all_declared_messages_consumed_with_explicit_context_roles(kind):
    raw, check, args = case(kind)
    context, ref = fixture(role="assistant")
    ref["conversation_id"] = "synthetic:context-chat"
    data = decode_json(raw)
    field = "confirmation_messages" if kind == "scope" else "appointment_messages"
    data[field].append(ref)
    raw = canonical(data)
    check["messages"].append(ref)
    check["target_sha256"] = digest(raw)
    if kind == "scope":
        verifier = decode_json(args["verifier_raw"])
        verifier["scope_sha256"] = digest(raw)
        args.update(verifier_raw=canonical(verifier), verifier_sha256=digest(canonical(verifier)))
    args["messages"] += (MessageInput(canonical(ref), "synthetic:context-chat", "assistant", lambda: context),)
    result = run(kind, raw, check, args)
    assert [s.role for s in result.source_check.messages] == ["user", "assistant"]
    assert result.source_check.messages[1].raw == context
    # Context is not promoted to a user decision by this mechanical composition.


def test_invalid_role_projection_rejected_before_source_consumption():
    raw, check, args = case("role")
    data = decode_json(raw)
    data["assignments"][0]["purposes"] = ["approve_field"]
    raw = canonical(data)
    check["target_sha256"] = digest(raw)
    with pytest.raises(ProtocolError, match="role purpose"):
        run("role", raw, check, args)


def test_role_does_not_bypass_bound_scope_bytes():
    raw, check, args = case("role")
    args["scope_raw"] += b" "
    with pytest.raises(ProtocolError, match="projection hash"):
        run("role", raw, check, args)


@pytest.mark.parametrize("kind", ["scope", "role"])
@pytest.mark.parametrize("selection", [[], (), (None,)])
def test_invalid_source_selection_fails_closed_before_callbacks(kind, selection):
    raw, check, args = case(kind)
    args["messages"] = selection
    args["confirm"] = lambda *values: pytest.fail("confirmation must not run")
    with pytest.raises(ProtocolError):
        run(kind, raw, check, args)


@pytest.mark.parametrize("kind", ["scope", "role"])
def test_source_check_bytes_not_replaced_by_its_self_reported_identity(kind):
    raw, check, args = case(kind)
    reader = scope_context if kind == "scope" else role_context
    with pytest.raises(ProtocolError, match="check hash"):
        reader(raw, digest(raw), check_raw=canonical(check), check_sha256="e" * 64, **args)


@pytest.mark.parametrize("kind", ["scope", "role"])
def test_matching_hashes_and_refs_do_not_bypass_projection_schema(kind):
    raw, check, args = case(kind)
    data = decode_json(raw)
    data["extra_constraints"] = "cannot silently ignore"
    raw = canonical(data)
    check["target_sha256"] = digest(raw)
    if kind == "scope":
        verifier = decode_json(args["verifier_raw"])
        verifier["scope_sha256"] = digest(raw)
        args.update(verifier_raw=canonical(verifier), verifier_sha256=digest(canonical(verifier)))
    args["confirm"] = lambda *values: pytest.fail("confirmation must not run")
    with pytest.raises(ProtocolError):
        run(kind, raw, check, args)
