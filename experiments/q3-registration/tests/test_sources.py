from __future__ import annotations

import hashlib
import json

import pytest

from q3_registry_protocol import ProtocolError
from q3_registry_sources import read_message


def fixture(role="user", terminator=b"\r\n"):
    obj = {"type": "response_item", "payload": {"type": "message", "id": "test-msg",
           "role": role, "content": [{"type": "input_text", "text": "合成材料，非真实批准。"}]}}
    raw = json.dumps(obj, ensure_ascii=False).encode() + terminator
    ref = dict(channel="user_chat", conversation_id="test-conversation", message_id="test-msg",
               representation="codex_raw_jsonl_record_with_terminator_v1",
               byte_length=len(raw), bytes_sha256=hashlib.sha256(raw).hexdigest())
    return raw, ref


def read(raw, ref, role="user"):
    return read_message(lambda: raw, ref, "test-conversation", role)


@pytest.mark.parametrize("terminator", [b"\n", b"\r\n"])
def test_same_bytes_and_single_read_under_replacement(terminator):
    raw, ref = fixture(terminator=terminator)
    backing = [raw]
    calls = []

    def fetch():
        calls.append(1)
        old = backing[0]
        backing[0] = b"REPLACED"
        return old

    result = read_message(fetch, ref, "test-conversation", "user")
    assert calls == [1] and backing[0] == b"REPLACED"
    assert result.raw == raw
    assert result.texts == ("合成材料，非真实批准。",)
    assert result.role == "user" and result.message_id == "test-msg"
    with pytest.raises(ProtocolError):
        read(backing[0], ref)


@pytest.mark.parametrize("field,value", [
    ("channel", "file"), ("conversation_id", "other"), ("message_id", "other"),
    ("representation", "body_text"), ("byte_length", True), ("byte_length", 1),
    ("bytes_sha256", "a" * 64), ("bytes_sha256", "A" * 64),
])
def test_ref_mismatch(field, value):
    raw, ref = fixture()
    ref[field] = value
    with pytest.raises(ProtocolError):
        read(raw, ref)


@pytest.mark.parametrize("role", ["assistant", "system", "tool"])
def test_role_not_inferred_from_channel(role):
    raw, ref = fixture(role)
    with pytest.raises(ProtocolError, match="IDENTITY_MISMATCH"):
        read(raw, ref)


def test_assistant_may_be_explicit_context_not_user():
    raw, ref = fixture("assistant")
    assert read(raw, ref, "assistant").role == "assistant"


@pytest.mark.parametrize("form", ["no_terminator", "two_records", "event_copy", "not_message", "bad_content"])
def test_even_matching_hash_cannot_bypass_record_shape(form):
    raw, ref = fixture()
    obj = json.loads(raw)
    if form == "no_terminator":
        raw = raw.rstrip(b"\r\n")
    elif form == "two_records":
        raw += raw
    else:
        if form == "event_copy":
            obj["type"] = "event_msg"
        elif form == "not_message":
            obj["payload"]["type"] = "function_call"
        else:
            obj["payload"]["content"] = [{"type": "input_text", "text": 1}]
        raw = json.dumps(obj).encode() + b"\n"
    ref.update(byte_length=len(raw), bytes_sha256=hashlib.sha256(raw).hexdigest())
    with pytest.raises(ProtocolError):
        read(raw, ref)


def test_missing_unknown_keys_and_unavailable_source():
    raw, ref = fixture()
    for key in ref:
        broken = dict(ref)
        del broken[key]
        with pytest.raises(ProtocolError):
            read(raw, broken)
    with pytest.raises(ProtocolError):
        read(raw, {**ref, "approved": True})

    def unavailable():
        raise OSError("synthetic unavailable")

    with pytest.raises(ProtocolError, match="AUTHORITY_UNAVAILABLE"):
        read_message(unavailable, ref, "test-conversation", "user")


def test_reference_cannot_change_during_fetch():
    raw, ref = fixture()
    changed = raw.replace("合成".encode(), "篡改".encode())
    triggered = []

    def fetch():
        triggered.append(True)
        ref["bytes_sha256"] = hashlib.sha256(changed).hexdigest()
        return changed

    with pytest.raises(ProtocolError, match="source hash"):
        read_message(fetch, ref, "test-conversation", "user")
    assert triggered == [True]


def test_synthetic_805_byte_record_requires_original_terminator():
    raw, ref = fixture()
    record = json.loads(raw)
    record["synthetic_padding"] = ""
    base = json.dumps(record, ensure_ascii=False).encode() + b"\r\n"
    record["synthetic_padding"] = "x" * (805 - len(base))
    raw = json.dumps(record, ensure_ascii=False).encode() + b"\r\n"
    assert len(raw) == 805
    ref.update(byte_length=805, bytes_sha256=hashlib.sha256(raw).hexdigest())
    assert read(raw, ref).raw == raw
    with pytest.raises(ProtocolError, match="source length"):
        read(raw[:-2], ref)
