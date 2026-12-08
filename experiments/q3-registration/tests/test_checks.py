from __future__ import annotations

from dataclasses import replace
from hashlib import sha256

import pytest

from q3_registry_protocol import ProtocolError, canonical
from q3_registry_checks import MessageInput, read_check
from test_roles import scope, grant
from test_sources import fixture


def digest(raw):
    return sha256(raw).hexdigest()


def setup_case():
    sr = canonical(scope())
    g = grant(scope())
    g.update(role="authority_verifier", assignments=[dict(item_number=1, purposes=["verify_authorization"])])
    gr = canonical(g)
    message, ref = fixture()
    c = dict(schema_version="1.0", record_type="q3_source_check",
             verifier_actor_id=g["actor_id"], messages=[ref], target_sha256="d" * 64,
             purpose="field_approval", result="verified", limitations=["Synthetic only"])
    inputs = (MessageInput(canonical(ref), "test-conversation", "user", lambda: message),)
    args = dict(target_sha256="d" * 64, purpose="field_approval", role_raw=gr,
                role_sha256=digest(gr), scope_raw=sr, scope_sha256=digest(sr),
                item_number=1, messages=inputs, confirm=lambda *args: True)
    return c, args, message


def run(c, args):
    raw = canonical(c)
    return read_check(lambda: raw, digest(raw), **args)


def test_success_consumes_exact_bytes_and_external_confirmation():
    c, args, message = setup_case()
    calls = []
    args["confirm"] = lambda *values: calls.append(values) or True
    result = run(c, args)
    assert result.raw == canonical(c)
    assert result.messages[0].raw == message
    assert calls == [(digest(canonical(c)), args["role_sha256"], 1)]


@pytest.mark.parametrize("field,value", [
    ("result", "rejected"), ("result", "unavailable"), ("result", True),
    ("purpose", "state_change"), ("purpose", "unknown"),
    ("target_sha256", "e" * 64), ("verifier_actor_id", "synthetic:impostor"),
    ("schema_version", "2.0"), ("record_type", "other"),
    ("messages", []), ("limitations", [False]), ("extra", True),
])
def test_check_rejects_self_consistent_but_wrong_binding(field, value):
    c, args, _ = setup_case()
    c[field] = value
    with pytest.raises(ProtocolError):
        run(c, args)


@pytest.mark.parametrize("answer", [False, None, 1, "true"])
def test_verifier_name_and_verified_result_do_not_replace_confirmation(answer):
    c, args, _ = setup_case()
    called = []
    args["confirm"] = lambda *values: called.append(values) or answer
    with pytest.raises(ProtocolError, match="APPROVAL_INVALID"):
        run(c, args)
    assert len(called) == 1


@pytest.mark.parametrize("field,value", [("item_number", 2), ("item_number", True)])
def test_item_assignment_required(field, value):
    c, args, _ = setup_case()
    args[field] = value
    with pytest.raises(ProtocolError):
        run(c, args)


def test_semantic_reviewer_not_authority_verifier():
    c, args, _ = setup_case()
    gr = canonical(grant(scope()))
    args.update(role_raw=gr, role_sha256=digest(gr))
    with pytest.raises(ProtocolError, match="APPROVAL_INVALID"):
        run(c, args)


def test_all_message_refs_must_match_external_selection():
    c, args, _ = setup_case()
    c["messages"][0]["message_id"] = "different"
    with pytest.raises(ProtocolError, match="IDENTITY_MISMATCH"):
        run(c, args)


def test_missing_source_does_not_use_verified_label():
    c, args, _ = setup_case()
    def unavailable():
        raise OSError("synthetic missing")
    args["messages"] = (replace(args["messages"][0], fetch=unavailable),)
    with pytest.raises(ProtocolError, match="AUTHORITY_UNAVAILABLE"):
        run(c, args)


def test_assistant_context_cannot_replace_selected_user_source():
    c, args, _ = setup_case()
    raw, ref = fixture(role="assistant")
    c["messages"] = [ref]
    args["messages"] = (MessageInput(canonical(ref), "test-conversation", "user", lambda: raw),)
    with pytest.raises(ProtocolError, match="message role"):
        run(c, args)


def test_message_fetch_replacement_is_triggered_but_consumes_validated_bytes():
    c, args, raw = setup_case()
    backing = [raw]
    calls = []
    def fetch():
        calls.append(True)
        saved = backing[0]
        backing[0] = b"replacement"
        return saved
    args["messages"] = (replace(args["messages"][0], fetch=fetch),)
    result = run(c, args)
    assert calls == [True] and backing == [b"replacement"]
    assert result.messages[0].raw == raw


def test_check_snapshot_not_replaced_by_confirmation_callback():
    c, args, _ = setup_case()
    before = canonical(c)
    args["confirm"] = lambda *values: c.update(result="rejected") or True
    result = run(c, args)
    assert c["result"] == "rejected"
    assert result.raw == before


def test_confirmation_unavailable_rejects():
    c, args, _ = setup_case()
    def unavailable(*values):
        raise OSError("synthetic confirmation missing")
    args["confirm"] = unavailable
    with pytest.raises(ProtocolError, match="AUTHORITY_UNAVAILABLE"):
        run(c, args)


def test_message_reference_numeric_type_cannot_coerce():
    c, args, _ = setup_case()
    c["messages"][0]["byte_length"] = float(c["messages"][0]["byte_length"])
    with pytest.raises(ProtocolError):
        run(c, args)


@pytest.mark.parametrize("mode", ["success", "omit", "bad_second"])
def test_multiple_messages_all_consumed_before_confirmation(mode):
    c, args, raw = setup_case()
    ref = dict(c["messages"][0], conversation_id="synthetic:second-chat")
    c["messages"].append(ref)
    triggered = []
    def second():
        triggered.append("second")
        return raw if mode != "bad_second" else b"changed"
    args["messages"] += (MessageInput(canonical(ref), "synthetic:second-chat", "user", second),)
    args["confirm"] = lambda *values: triggered.append("confirm") or True
    if mode == "omit":
        c["messages"].pop()
    if mode == "success":
        assert len(run(c, args).messages) == 2
        assert triggered == ["second", "confirm"]
    else:
        with pytest.raises(ProtocolError):
            run(c, args)
        assert triggered == ([] if mode == "omit" else ["second"])


def test_check_fetch_once_and_pin_cannot_be_self_reported():
    c, args, _ = setup_case()
    raw = canonical(c)
    calls = []
    def fetch():
        calls.append(True)
        return raw
    result = read_check(fetch, digest(raw), **args)
    assert calls == [True] and result.raw == raw
    with pytest.raises(ProtocolError, match="check hash"):
        read_check(fetch, "e" * 64, **args)
