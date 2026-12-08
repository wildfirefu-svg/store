from __future__ import annotations

from copy import deepcopy
from dataclasses import replace

import pytest

from q3_registry_approval_composition import approval_decision
from q3_registry_composition import review_decision
from q3_registry_protocol import ProtocolError, canonical, decode_json
from q3_registry_state import SyntheticDecision, SyntheticRegistry
from test_approval_context import fixture as context_fixture
from test_approvals import digest


def fixture():
    raw, ctx = context_fixture()
    pairs = sorted({("S", digest(ctx["review_raw"])), ("task_scope", ctx["scope_sha256"]),
        ("role_grant", ctx["reviewer_sha256"]), ("role_grant", ctx["approver_sha256"]),
        ("role_grant", ctx["field_check"].verifier_sha256)})
    req = dict(schema_version="1.0", request_id="approval-register", repo_id="synthetic:approval",
        expected_revision=5, action="REGISTER", target=dict(kind="A", sha256=digest(raw)),
        generation=1, invalidations=[],
        dependencies=[dict(object=dict(kind=k, sha256=h), generation=1) for k, h in pairs],
        decision_checks=sorted([ctx["field_check"].sha256, ctx["confirmation_check"].sha256]))
    return req, dict(repo_id=req["repo_id"], approval_raw=raw, approval_sha256=digest(raw), **ctx)


class Harness:
    def __init__(self, req, args, *, register_review=True):
        self.req, self.args, self.decisions = req, args, {}
        self.confirmed = []
        for slot in ("field_check", "confirmation_check"):
            args[slot] = replace(args[slot], confirm=lambda *v: self.confirmed.append(v) or True)
        source = args["field_check"]
        check = decode_json(source.raw)
        check.update(target_sha256=digest(args["review_raw"]), purpose="semantic_confirmation")
        cr = canonical(check)
        self.sargs = dict(repo_id=req["repo_id"], review_raw=args["review_raw"],
            review_sha256=digest(args["review_raw"]), scope_raw=args["scope_raw"],
            scope_sha256=args["scope_sha256"], role_raw=args["reviewer_raw"],
            role_sha256=args["reviewer_sha256"], item_number=args["item_number"],
            package_sha256=args["package_sha256"], resolve=args["resolve"],
            verifier_raw=source.verifier_raw, verifier_sha256=source.verifier_sha256,
            check_raw=cr, check_sha256=digest(cr), messages=source.messages, confirm=lambda *v: True)
        def oracle(data):
            wire = canonical(data)
            if digest(wire) in self.decisions:
                return self.decisions[digest(wire)]
            if data["target"]["kind"] == "S":
                return review_decision(wire, **self.sargs)
            return approval_decision(wire, **args)
        self.reg = SyntheticRegistry(req["repo_id"], oracle)
        for dep in req["dependencies"]:
            if dep["object"]["kind"] != "S":
                self.admin(dep["object"], "REGISTER")
        if register_review:
            sdeps = [d for d in req["dependencies"] if d["object"]["sha256"] in
                (args["scope_sha256"], args["reviewer_sha256"], source.verifier_sha256)]
            sreq = dict(req, request_id="review-register", expected_revision=self.reg.revision,
                target=dict(kind="S", sha256=self.sargs["review_sha256"]), dependencies=sdeps,
                decision_checks=[digest(cr)])
            self.reg.apply(canonical(sreq))
        req["expected_revision"] = self.reg.revision

    def admin(self, target, action, *, generation=1, invalidations=None, dependencies=None):
        # Explicit synthetic governance decisions; never real role appointments or recovery.
        r = dict(self.req, request_id=f"admin-{self.reg.revision}", target=target,
            action=action, expected_revision=self.reg.revision, generation=generation,
            invalidations=invalidations or [], dependencies=dependencies or [])
        wire = canonical(r)
        self.decisions[digest(wire)] = SyntheticDecision(digest(wire), self.reg.revision,
                                                        tuple(r["decision_checks"]))
        return self.reg.apply(wire)

    def reject(self, code=None):
        self.req["expected_revision"] = self.reg.revision
        before = self.reg.snapshot()
        with pytest.raises(ProtocolError) as error:
            self.reg.apply(canonical(self.req))
        if code:
            assert error.value.code == code
        assert self.reg.snapshot() == before


def test_A_register_follows_composed_S_and_has_no_production_permission():
    req, args = fixture()
    h = Harness(req, args)
    result = h.reg.apply(canonical(req))
    assert len(h.confirmed) == 2
    assert result["current"]["effective_state"] == "effective"
    assert result["current"]["reasons"] == []
    assert len(result["current"]["dependencies"]) == 5
    assert result["current"]["allowed_operations"] == []
    assert result["current"]["diagnostic_only"] is True


@pytest.mark.parametrize("index", range(5))
def test_missing_required_dependency_rejected(index):
    req, args = fixture()
    h = Harness(req, args)
    del req["dependencies"][index]
    h.reject("SCOPE_MISMATCH")
    assert len(h.confirmed) == 2


@pytest.mark.parametrize("change", ["extra", "target", "checks_missing", "checks_extra", "action"])
def test_request_exactness(change):
    req, args = fixture()
    if change == "extra":
        req["dependencies"].append(dict(object=dict(kind="task_scope", sha256="f" * 64), generation=1))
    elif change == "target":
        req["target"]["sha256"] = "f" * 64
    elif change == "checks_missing":
        req["decision_checks"] = req["decision_checks"][:1]
    elif change == "checks_extra":
        req["decision_checks"] = sorted(req["decision_checks"] + ["f" * 64])
    else:
        req["action"] = "PAUSE"
    with pytest.raises(ProtocolError):
        approval_decision(canonical(req), **args)


@pytest.mark.parametrize("index", range(5))
@pytest.mark.parametrize("action", ["PAUSE", "REVOKE"])
def test_blocked_dependency_rejected_after_both_confirmations(index, action):
    req, args = fixture()
    h = Harness(req, args)
    target = req["dependencies"][index]["object"]
    node = next(n for n in h.reg.snapshot()["nodes"] if n["object"] == target)
    h.admin(target, action, dependencies=node["dependencies"])
    h.reject("REVIEW_BLOCKED")
    assert len(h.confirmed) == 2


@pytest.mark.parametrize("index", range(5))
def test_unresolvable_generation_not_defaulted(index):
    req, args = fixture()
    h = Harness(req, args)
    req["dependencies"][index]["generation"] = 2
    h.reject("RECOVERY_REQUIRED")
    assert len(h.confirmed) == 2


def test_mechanical_S_without_S_registration_is_insufficient():
    req, args = fixture()
    h = Harness(req, args, register_review=False)
    h.reject("RECOVERY_REQUIRED")
    assert len(h.confirmed) == 2


@pytest.mark.parametrize("slot", ["field_check", "confirmation_check"])
def test_source_confirmation_failure_does_not_commit(slot):
    req, args = fixture()
    h = Harness(req, args)
    args[slot] = replace(args[slot], confirm=lambda *v: False)
    h.reject("APPROVAL_INVALID")


def test_S_new_generation_requires_explicit_rebinding():
    req, args = fixture()
    h = Harness(req, args)
    dep = next(d for d in req["dependencies"] if d["object"]["kind"] == "S")
    node = next(n for n in h.reg.snapshot()["nodes"] if n["object"] == dep["object"])
    revoked = h.admin(dep["object"], "REVOKE", dependencies=node["dependencies"])
    h.admin(dep["object"], "REAUTHORIZE", invalidations=[revoked["event_revision"]],
            dependencies=node["dependencies"])
    h.reject("REVIEW_BLOCKED")
    assert len(h.confirmed) == 2
    dep["generation"] = 2
    result = h.reg.apply(canonical(req))
    assert result["current"]["effective_state"] == "effective"
    assert next(d for d in result["current"]["dependencies"] if d["object"]["kind"] == "S")["generation"] == 2


def test_registered_A_becomes_blocked_when_S_revoked_and_retry_does_not_restore():
    req, args = fixture()
    h = Harness(req, args)
    wire = canonical(req)
    accepted = h.reg.apply(wire)
    target = next(d["object"] for d in req["dependencies"] if d["object"]["kind"] == "S")
    node = next(n for n in h.reg.snapshot()["nodes"] if n["object"] == target)
    h.admin(target, "REVOKE", dependencies=node["dependencies"])
    before = h.reg.snapshot()
    retry = h.reg.apply(wire)
    assert retry["event_revision"] == accepted["event_revision"]
    assert retry["current"]["reasons"] == ["DEPENDENCY_REVOKED", "RECONFIRMATION_REQUIRED"]
    assert retry["current"]["allowed_operations"] == []
    assert h.reg.snapshot() == before


def test_separate_confirmation_verifier_cannot_be_dropped():
    req, args = fixture()
    source = args["confirmation_check"]
    role = decode_json(source.verifier_raw)
    role["actor_id"] = "synthetic:second-verifier"
    vr = canonical(role)
    check = decode_json(source.raw)
    check["verifier_actor_id"] = role["actor_id"]
    cr = canonical(check)
    args["confirmation_check"] = replace(source, raw=cr, sha256=digest(cr),
        verifier_raw=vr, verifier_sha256=digest(vr))
    req["decision_checks"] = sorted([args["field_check"].sha256, digest(cr)])
    extra = dict(object=dict(kind="role_grant", sha256=digest(vr)), generation=1)
    req["dependencies"].append(extra)
    req["dependencies"].sort(key=lambda d: (d["object"]["kind"], d["object"]["sha256"]))
    h = Harness(req, args)
    complete = deepcopy(req)
    req["dependencies"].remove(extra)
    h.reject("SCOPE_MISMATCH")
    assert len(h.confirmed) == 2
    result = h.reg.apply(canonical(complete))
    assert len(result["current"]["dependencies"]) == 6
    assert result["current"]["effective_state"] == "effective"


def test_callback_mutation_does_not_change_consumed_request_or_checks():
    req, args = fixture()
    original = deepcopy(req)
    def confirm(*values):
        req["dependencies"].clear()
        req["decision_checks"].clear()
        args["confirmation_check"] = None
        return True
    args["confirmation_check"] = replace(args["confirmation_check"], confirm=confirm)
    decision = approval_decision(canonical(req), **args)
    assert decision == SyntheticDecision(digest(canonical(original)), original["expected_revision"],
                                         tuple(original["decision_checks"]))
    assert req != original


def test_non_synthetic_repo_is_rejected():
    req, args = fixture()
    req["repo_id"] = args["repo_id"] = "production"
    with pytest.raises(ProtocolError, match="synthetic repo only"):
        approval_decision(canonical(req), **args)
