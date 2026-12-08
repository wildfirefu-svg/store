from __future__ import annotations

from copy import deepcopy
from hashlib import sha256

import pytest

from q3_registry_checks import MessageInput
from q3_registry_composition import review_decision
from q3_registry_protocol import ProtocolError, canonical, decode_json
from q3_registry_state import SyntheticDecision, SyntheticRegistry
from test_reviews import fixture as review_fixture
from test_sources import fixture as message_fixture


def digest(raw):
    return sha256(raw).hexdigest()


def fixture():
    review, args, _ = review_fixture()
    vr = decode_json(args["role_raw"])
    vr.update(actor_id="synthetic:verifier", role="authority_verifier")
    vr["assignments"][0]["purposes"] = ["verify_authorization"]
    verifier = canonical(vr)
    message, ref = message_fixture()
    raw = canonical(review)
    check = dict(schema_version="1.0", record_type="q3_source_check",
                 verifier_actor_id=vr["actor_id"], messages=[ref],
                 target_sha256=digest(raw), purpose="semantic_confirmation",
                 result="verified", limitations=["synthetic confirmation only"])
    args.update(repo_id="synthetic:composition", review_raw=raw,
                review_sha256=digest(raw), verifier_raw=verifier,
                verifier_sha256=digest(verifier), check_raw=canonical(check),
                check_sha256=digest(canonical(check)),
                messages=(MessageInput(canonical(ref), "test-conversation", "user", lambda: message),),
                confirm=lambda *values: True)
    pairs = sorted([("task_scope", args["scope_sha256"]),
                    ("role_grant", args["role_sha256"]),
                    ("role_grant", args["verifier_sha256"])])
    deps = [dict(object=dict(kind=k, sha256=h), generation=1) for k, h in pairs]
    req = dict(schema_version="1.0", request_id="review-register", repo_id=args["repo_id"],
               expected_revision=3, action="REGISTER", target=dict(kind="S", sha256=digest(raw)),
               generation=1, invalidations=[], dependencies=deps,
               decision_checks=[args["check_sha256"]])
    return req, args


def registry(req, args):
    # Bootstrap is a test-only oracle, NOT evidence of real appointments.
    bootstrap = {}
    def oracle(data):
        raw = canonical(data)
        if digest(raw) in bootstrap:
            return bootstrap[digest(raw)]
        return review_decision(raw, **args)
    reg = SyntheticRegistry(args["repo_id"], oracle)
    for i, dep in enumerate(req["dependencies"]):
        r = dict(req, request_id=f"bootstrap-{i}", target=dep["object"],
                 expected_revision=reg.revision, dependencies=[])
        raw = canonical(r)
        bootstrap[digest(raw)] = SyntheticDecision(digest(raw), reg.revision, tuple(r["decision_checks"]))
        reg.apply(raw)
    return reg, bootstrap


def test_complete_composition_enters_diagnostic_registry_only():
    req, args = fixture()
    seen = []
    args["confirm"] = lambda *values: seen.append(values) or True
    reg, _ = registry(req, args)
    decision = review_decision(canonical(req), **args)
    assert decision == SyntheticDecision(digest(canonical(req)), 3, (args["check_sha256"],))
    result = reg.apply(canonical(req))
    assert result["current"]["effective_state"] == "effective"
    assert len(result["current"]["dependencies"]) == 3
    assert result["current"]["allowed_operations"] == []
    assert result["current"]["diagnostic_only"] is True
    assert seen == [(args["check_sha256"], args["verifier_sha256"], 1)] * 2


@pytest.mark.parametrize("layer", ["evidence", "confirmation", "message", "scope", "purpose", "check_target"])
def test_layer_failure_never_commits(layer):
    req, args = fixture()
    reg, _ = registry(req, args)
    before = reg.snapshot()
    if layer == "evidence":
        args["resolve"] = lambda locator: b"changed"
    elif layer == "confirmation":
        args["confirm"] = lambda *values: False
    elif layer == "message":
        m = args["messages"][0]
        args["messages"] = (MessageInput(m.ref_raw, m.conversation_id, m.expected_role, lambda: b"changed"),)
    elif layer == "scope":
        args["item_number"] = 2
    else:
        c = decode_json(args["check_raw"])
        c["purpose" if layer == "purpose" else "target_sha256"] = "field_approval" if layer == "purpose" else "f" * 64
        args["check_raw"] = canonical(c)
        args["check_sha256"] = digest(args["check_raw"])
        req["decision_checks"] = [args["check_sha256"]]
    with pytest.raises(ProtocolError):
        reg.apply(canonical(req))
    assert reg.snapshot() == before


@pytest.mark.parametrize("change", ["missing_scope", "missing_reviewer", "missing_verifier", "extra", "target", "check", "action"])
def test_exact_request_binding(change):
    req, args = fixture()
    if change.startswith("missing_"):
        pin = args[{"missing_scope": "scope_sha256", "missing_reviewer": "role_sha256",
                    "missing_verifier": "verifier_sha256"}[change]]
        req["dependencies"] = [d for d in req["dependencies"] if d["object"]["sha256"] != pin]
    elif change == "extra":
        req["dependencies"].append(dict(object=dict(kind="task_scope", sha256="f" * 64), generation=1))
        req["dependencies"].sort(key=lambda d: (d["object"]["kind"], d["object"]["sha256"]))
    elif change == "target":
        req["target"]["sha256"] = "f" * 64
    elif change == "check":
        req["decision_checks"] = ["f" * 64]
    else:
        req["action"] = "PAUSE"
    with pytest.raises(ProtocolError):
        review_decision(canonical(req), **args)


@pytest.mark.parametrize("index", range(3))
@pytest.mark.parametrize("action", ["PAUSE", "REVOKE"])
def test_each_dependency_state_blocks_after_successful_checks(index, action):
    req, args = fixture()
    confirmed = []
    args["confirm"] = lambda *values: confirmed.append(True) or True
    reg, bootstrap = registry(req, args)
    change = dict(req, request_id="block-dependency", action=action,
                  target=req["dependencies"][index]["object"], dependencies=[],
                  expected_revision=reg.revision)
    raw = canonical(change)
    bootstrap[digest(raw)] = SyntheticDecision(digest(raw), reg.revision, tuple(change["decision_checks"]))
    reg.apply(raw)
    req["expected_revision"] = reg.revision
    before = reg.snapshot()
    with pytest.raises(ProtocolError):
        reg.apply(canonical(req))
    assert confirmed == [True]  # reached state gate, not an earlier mechanical rejection
    assert reg.snapshot() == before


def test_request_callback_mutation_cannot_change_validated_request():
    req, args = fixture()
    original = deepcopy(req)
    def confirm(*values):
        req["target"]["sha256"] = "f" * 64
        req["dependencies"].clear()
        return True
    args["confirm"] = confirm
    decision = review_decision(canonical(req), **args)
    assert decision.request_sha256 == digest(canonical(original))
    assert req != original
