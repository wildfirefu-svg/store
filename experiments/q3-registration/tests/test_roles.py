from __future__ import annotations

from copy import deepcopy
from hashlib import sha256

import pytest

from q3_registry_protocol import ProtocolError, canonical
from q3_registry_roles import read_scope, read_role


def digest(raw):
    return sha256(raw).hexdigest()


def message():
    return dict(channel="user_chat", conversation_id="synthetic:chat", message_id="synthetic:msg",
                representation="codex_raw_jsonl_record_with_terminator_v1",
                byte_length=805, bytes_sha256="a" * 64)


def scope():
    return dict(schema_version="1.0", record_type="q3_trusted_task_scope", task_id="T17-v1",
                contract_sha256="b" * 64, candidate_list_sha256="c" * 64,
                items=[dict(item_number=i, object_kind="rule", object_id=f"synthetic:{i}",
                            object_sha256=f"{i:064x}", related_objects=[],
                            issue_ids=[f"KI-synthetic-{i}"]) for i in range(1, 18)],
                confirmation_messages=[message()])


def grant(s):
    return dict(schema_version="1.0", record_type="q3_role_grant", actor_id="synthetic:reviewer",
                actor_kind="ai_agent", role="semantic_reviewer", scope_sha256=digest(canonical(s)),
                assignments=[dict(item_number=1, purposes=["review_semantics"])],
                appointment_messages=[message()])


def load_scope(s):
    raw = canonical(s)
    return read_scope(lambda: raw, digest(raw))


def load_role(g, s):
    raw, sr = canonical(g), canonical(s)
    return read_role(lambda: raw, digest(raw), sr, digest(sr))


def test_single_fetch_and_detached_output():
    s = scope()
    raw = canonical(s)
    calls = []
    def fetch():
        calls.append(True)
        s["items"].clear()
        return raw
    result = read_scope(fetch, digest(raw))
    assert calls == [True] and s["items"] == []
    assert len(result["items"]) == 17
    assert canonical(result) == raw


@pytest.mark.parametrize("role,purpose", [
    ("user_data_approver", "approve_field"),
    ("semantic_reviewer", "review_semantics"),
    ("authority_verifier", "verify_authorization"),
])
def test_three_role_purpose_pairs(role, purpose):
    s = scope()
    g = grant(s)
    g.update(role=role, assignments=[dict(item_number=1, purposes=[purpose])])
    result = load_role(g, s)
    assert result == g
    assert len(result["assignments"]) == 1  # Binding a scope does not grant all 17.


@pytest.mark.parametrize("change", [
    lambda s: s.update(extra=True),
    lambda s: s.pop("confirmation_messages"),
    lambda s: s.update(task_id="other"),
    lambda s: s["items"].pop(),
    lambda s: s["items"].append(deepcopy(s["items"][0])),
    lambda s: s["items"][0].update(item_number=True),
    lambda s: s["items"][0].update(item_number=18),
    lambda s: s["items"][0].update(object_kind="A"),
    lambda s: s["items"][0].update(object_sha256="A" * 64),
    lambda s: s["items"][0].update(issue_ids=["KI-z", "KI-a"]),
    lambda s: s["items"][0].update(issue_ids=["KI-a", "KI-a"]),
    lambda s: s["items"][0].update(related_objects=[dict(kind="mcq", id="x", sha256="d" * 64, extra=0)]),
    lambda s: s.update(confirmation_messages=[]),
    lambda s: s["confirmation_messages"][0].update(byte_length=True),
    lambda s: s["confirmation_messages"][0].update(representation="body"),
])
def test_scope_rejects_malformed_even_with_matching_digest(change):
    s = scope()
    change(s)
    with pytest.raises(ProtocolError):
        load_scope(s)


@pytest.mark.parametrize("change", [
    lambda g: g.update(role="administrator"),
    lambda g: g.update(actor_kind="human"),
    lambda g: g.update(extra_constraints="unmodelled"),
    lambda g: g.update(scope_sha256="f" * 64),
    lambda g: g.update(assignments=[]),
    lambda g: g["assignments"][0].update(item_number=18),
    lambda g: g["assignments"][0].update(item_number=True),
    lambda g: g["assignments"].append(deepcopy(g["assignments"][0])),
    lambda g: g["assignments"][0].update(purposes=[]),
    lambda g: g["assignments"][0].update(purposes=["approve_field"]),
    lambda g: g["assignments"][0].update(purposes=["review_semantics", "review_semantics"]),
    lambda g: g.update(appointment_messages=[]),
])
def test_grant_closed_scope_and_purpose(change):
    s = scope()
    g = grant(s)
    change(g)
    with pytest.raises(ProtocolError):
        load_role(g, s)


def test_scope_bytes_cannot_be_substituted_in_role_binding():
    s = scope()
    g = grant(s)
    sr = canonical(s)
    s["items"][0]["issue_ids"] = ["KI-forged"]
    with pytest.raises(ProtocolError, match="IDENTITY_MISMATCH"):
        read_role(lambda: canonical(g), digest(canonical(g)), canonical(s), digest(sr))


@pytest.mark.parametrize("mode", ["hash", "newline", "mutable", "missing"])
def test_source_failures(mode):
    raw = canonical(scope())
    expected = digest(raw)
    def fetch():
        if mode == "missing":
            raise OSError("synthetic missing")
        if mode == "mutable":
            return bytearray(raw)
        return raw + b"\n" if mode == "newline" else raw
    if mode == "hash":
        expected = "f" * 64
    if mode == "newline":
        expected = digest(raw + b"\n")
    with pytest.raises(ProtocolError):
        read_scope(fetch, expected)


@pytest.mark.parametrize("field", list(grant(scope())))
def test_role_missing_fields(field):
    s = scope()
    g = grant(s)
    del g[field]
    with pytest.raises(ProtocolError):
        load_role(g, s)


@pytest.mark.parametrize("change", [
    lambda s: s["items"][0].update(issue_ids=[]),
    lambda s: s["items"][0].update(issue_ids=["KI-extra"]),
    lambda s: s["items"][0].update(object_sha256="e" * 64),
])
def test_structurally_valid_scope_change_cannot_replace_pinned_identity(change):
    s = scope()
    pinned = digest(canonical(s))
    change(s)
    # Self-consistent structures are not sufficient: external pin stays fixed.
    assert load_scope(s) == s
    with pytest.raises(ProtocolError, match="projection hash"):
        read_scope(lambda: canonical(s), pinned)


def test_role_single_read_consumes_returned_bytes_only():
    s = scope()
    sr = canonical(s)
    g = grant(s)
    raw = canonical(g)
    calls = []
    def fetch():
        calls.append(True)
        g["assignments"] = []
        return raw
    result = read_role(fetch, digest(raw), sr, digest(sr))
    assert calls == [True] and g["assignments"] == []
    assert canonical(result) == raw
