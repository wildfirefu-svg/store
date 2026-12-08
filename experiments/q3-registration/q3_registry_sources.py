"""In-memory message identity check, never an authorization verdict.

The caller supplies a preselected source and its conversation identity; this
module cannot authenticate that source, infer decisions, or exclude revocation.
No actual chat logs, approval artifacts, or filesystem paths are opened here.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from typing import Callable

from q3_registry_protocol import ProtocolError, decode_json, integer, keys, require, sha, text


@dataclass(frozen=True)
class MessageSnapshot:
    raw: bytes
    message_id: str
    role: str
    texts: tuple[str, ...]


def read_message(fetch: Callable[[], bytes], ref: dict, conversation_id: str,
                 expected_role: str) -> MessageSnapshot:
    keys(ref, ("channel", "conversation_id", "message_id", "representation",
               "byte_length", "bytes_sha256"))
    ref = dict(ref)  # All accepted fields are immutable scalars; pin before I/O.
    require(ref["channel"] == "user_chat", "channel")
    require(ref["representation"] == "codex_raw_jsonl_record_with_terminator_v1",
            "representation")
    text(ref["conversation_id"])
    text(conversation_id)
    text(ref["message_id"])
    integer(ref["byte_length"], 1)
    sha(ref["bytes_sha256"])
    require(conversation_id == ref["conversation_id"], "conversation identity", "IDENTITY_MISMATCH")
    require(expected_role in ("user", "assistant"), "explicit supported role")
    try:
        raw = fetch()
    except OSError as error:
        raise ProtocolError("AUTHORITY_UNAVAILABLE", "source unavailable") from error
    require(type(raw) is bytes, "immutable source bytes")
    require(len(raw) == ref["byte_length"], "source length", "IDENTITY_MISMATCH")
    require(sha256(raw).hexdigest() == ref["bytes_sha256"], "source hash", "IDENTITY_MISMATCH")
    require(raw.endswith(b"\n") and raw.count(b"\n") == 1, "one terminated JSONL record")
    record = decode_json(raw)
    require(type(record) is dict and record.get("type") == "response_item", "response item")
    payload = record.get("payload")
    require(type(payload) is dict and payload.get("type") == "message", "message payload")
    require(payload.get("id") == ref["message_id"], "message identity", "IDENTITY_MISMATCH")
    require(payload.get("role") == expected_role, "message role", "IDENTITY_MISMATCH")
    content = payload.get("content")
    require(type(content) is list and bool(content), "content blocks required")
    texts = []
    for block in content:
        require(type(block) is dict and block.get("type") in ("input_text", "output_text"),
                "unsupported content block")
        text(block.get("text"))
        texts.append(block["text"])
    return MessageSnapshot(raw, payload["id"], payload["role"], tuple(texts))
