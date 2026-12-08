from __future__ import annotations

from copy import deepcopy
from hashlib import sha256

import pytest

from q3_registry_protocol import ProtocolError, canonical
from q3_registry_bindings import bind_review, bind_generations
from test_roles import scope, grant


def digest(raw):
    return sha256(raw).hexdigest()


def fixture():
    s = scope()
    s["items"][0].update(object_kind="mcq", object_id="synthetic:question",
                         related_objects=[dict(kind="rule", id="synthetic:rule", sha256="d" * 64)])
    g = grant(s)
    review = dict(schema_version="1.0", record_type="q3_semantic_review",
                  contract_sha256=s["contract_sha256"], evidence_package_sha256="e" * 64,
                  candidate_list_sha256=s["candidate_list_sha256"], mcq_id="synthetic:question",
                  mcq_sha256=s["items"][0]["object_sha256"], source_rule_id="synthetic:rule",
                  source_rule_sha256="d" * 64,
                  reviewer=dict(actor_id=g["actor_id"], actor_kind="ai_agent", role="semantic_reviewer"),
                  checks={}, known_issues=[dict(issue_id="KI-synthetic-1", disposition="resolved",
                                               rationale="synthetic", evidence=[])],
                  conclusion="pass", limitations=["Synthetic binding only"])
    # Deliberately incomplete evidence: this layer must NOT claim semantic pass.
    return s, g, review


def run(s, g, r):
    sr, gr, rr = map(canonical, (s, g, r))
    return bind_review(rr, digest(rr), scope_raw=sr, scope_sha256=digest(sr),
                       role_raw=gr, role_sha256=digest(gr), item_number=1)


def test_binding_is_exact_and_not_a_semantic_verdict():
    s, g, r = fixture()
    result = run(s, g, r)
    assert result.review_raw == canonical(r)
    assert result.required_objects == tuple(sorted((
        ("task_scope", digest(canonical(s))), ("role_grant", digest(canonical(g))))))
    assert not hasattr(result, "approved") and not hasattr(result, "effective")
    r["conclusion"] = "hold"
    assert run(s, g, r).review_raw == canonical(r)  # Retained reviews may be hold/fail.


@pytest.mark.parametrize("field,value", [
    ("mcq_id", "other"), ("mcq_sha256", "f" * 64),
    ("source_rule_id", "other"), ("source_rule_sha256", "f" * 64),
    ("contract_sha256", "f" * 64), ("candidate_list_sha256", "f" * 64),
    ("record_type", "q3_field_approval"), ("extra", True),
])
def test_wrong_object_or_version_rejected_even_after_rehash(field, value):
    s, g, r = fixture()
    r[field] = value
    with pytest.raises(ProtocolError):
        run(s, g, r)


@pytest.mark.parametrize("mode", ["missing", "extra", "duplicate"])
def test_ki_exact_closed_set(mode):
    s, g, r = fixture()
    if mode == "missing":
        r["known_issues"] = []
    elif mode == "extra":
        r["known_issues"].append(dict(r["known_issues"][0], issue_id="KI-other"))
    else:
        r["known_issues"].append(deepcopy(r["known_issues"][0]))
    with pytest.raises(ProtocolError, match="SCOPE_MISMATCH"):
        run(s, g, r)


@pytest.mark.parametrize("mode", ["actor", "kind", "role", "assignment", "ambiguous_rule"])
def test_reviewer_and_scope_are_not_self_reported(mode):
    s, g, r = fixture()
    if mode == "actor":
        r["reviewer"]["actor_id"] = "other"
    elif mode == "kind":
        r["reviewer"]["actor_kind"] = "human"
    elif mode == "role":
        g.update(role="authority_verifier", assignments=[dict(item_number=1, purposes=["verify_authorization"])])
    elif mode == "assignment":
        g["assignments"][0]["item_number"] = 2
    else:
        s["items"][0]["related_objects"].append(deepcopy(s["items"][0]["related_objects"][0]))
        g["scope_sha256"] = digest(canonical(s))
    with pytest.raises(ProtocolError):
        run(s, g, r)


def test_changed_rule_requires_independently_rebound_scope():
    s, g, r = fixture()
    r["source_rule_sha256"] = "f" * 64  # Combination C cannot reuse B's scope.
    with pytest.raises(ProtocolError, match="SCOPE_MISMATCH"):
        run(s, g, r)
    s["items"][0]["related_objects"][0]["sha256"] = "f" * 64
    g["scope_sha256"] = digest(canonical(s))
    # Entirely new synthetic pins: structural binding only, no user approval inferred.
    assert run(s, g, r).review_raw == canonical(r)


def test_generation_projection_exact_set():
    s, g, r = fixture()
    required = run(s, g, r).required_objects
    selected = [dict(object=dict(kind=k, sha256=h), generation=2) for k, h in required]
    raw = canonical(selected)
    assert bind_generations(required, raw) == raw
    for changed in [selected[:-1], selected + [selected[0]],
                    [dict(selected[0], generation=True), selected[1]],
                    list(reversed(selected)),
                    selected + [dict(object=dict(kind="A", sha256="a" * 64), generation=1)]]:
        with pytest.raises(ProtocolError):
            bind_generations(required, canonical(changed))


@pytest.mark.parametrize("field", list(fixture()[2]))
def test_missing_review_fields(field):
    s, g, r = fixture()
    del r[field]
    with pytest.raises(ProtocolError):
        run(s, g, r)


def test_review_scope_and_role_pins_are_independently_checked():
    s, g, r = fixture()
    sr, gr, rr = map(canonical, (s, g, r))
    args = dict(scope_raw=sr, scope_sha256=digest(sr), role_raw=gr,
                role_sha256=digest(gr), item_number=1)
    for name in ("scope_sha256", "role_sha256"):
        with pytest.raises(ProtocolError, match="IDENTITY_MISMATCH"):
            bind_review(rr, digest(rr), **{**args, name: "f" * 64})
    with pytest.raises(ProtocolError, match="IDENTITY_MISMATCH"):
        bind_review(rr, "f" * 64, **args)
    with pytest.raises(ProtocolError, match="canonical"):
        bind_review(rr + b"\n", digest(rr + b"\n"), **args)


def test_binding_retains_immutable_snapshot():
    s, g, r = fixture()
    before = canonical(r)
    result = run(s, g, r)
    s["items"].clear()
    g["assignments"].clear()
    r["mcq_sha256"] = "f" * 64
    assert result.review_raw == before
    assert len(result.required_objects) == 2
