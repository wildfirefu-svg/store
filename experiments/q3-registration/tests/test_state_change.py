from __future__ import annotations

from copy import deepcopy
from dataclasses import replace
from hashlib import sha256

import pytest

from q3_registry_protocol import ProtocolError, canonical, decode_json
from q3_registry_state import SyntheticDecision
from q3_registry_state_change import state_change_decision
from test_checks import setup_case
from test_state import Harness, assert_state, dep, reject_without_change


def digest(raw):
    return sha256(raw).hexdigest()


def case(action="PAUSE"):
    check, args, message = setup_case()
    args.pop("purpose")
    target = args.pop("target_sha256")
    check["purpose"] = "state_change"
    cr = canonical(check)
    request = dict(schema_version="1.0", request_id="synthetic:change", repo_id="synthetic:changes",
                   expected_revision=2, action=action, target=dict(kind="A", sha256=target),
                   generation=1, invalidations=[2] if action in ("REINSTATE", "REAUTHORIZE") else [],
                   dependencies=[], decision_checks=[digest(cr)])
    args.update(repo_id=request["repo_id"], check_raw=cr, check_sha256=digest(cr))
    args["assess"] = lambda raw, snapshot: SyntheticDecision(digest(raw), 2, (digest(snapshot.raw),))
    return request, args, message


@pytest.mark.parametrize("action", ["PAUSE", "REVOKE", "REINSTATE", "REAUTHORIZE"])
def test_all_changes_consume_sources_before_request_bound_assessment(action):
    request, args, message = case(action)
    raw = canonical(request)
    source = args["messages"][0]
    calls = []
    backing = [message]

    def fetch():
        calls.append("source")
        before = backing[0]
        backing[0] = b"replacement"
        return before

    def assess(selected, snapshot):
        calls.append("assess")
        assert selected == raw and snapshot.raw == args["check_raw"]
        assert snapshot.messages[0].raw == message
        request["action"] = "REGISTER"
        request["invalidations"] = []
        return SyntheticDecision(digest(selected), 2, (digest(snapshot.raw),))

    args.update(messages=(replace(source, fetch=fetch),), assess=assess,
                confirm=lambda *values: calls.append("confirm") or True)
    result = state_change_decision(raw, **args)
    assert result == SyntheticDecision(digest(raw), 2, tuple(decode_json(raw)["decision_checks"]))
    assert calls == ["source", "confirm", "assess"] and backing == [b"replacement"]
    assert request["action"] == "REGISTER"


def test_register_cannot_enter_state_change_path():
    request, args, _ = case("REGISTER")
    args["assess"] = lambda *values: pytest.fail("REGISTER must not use change assessment")
    with pytest.raises(ProtocolError, match="state change only"):
        state_change_decision(canonical(request), **args)


@pytest.mark.parametrize("mode", ["check_selection", "additional_check", "target", "purpose", "source", "confirmation", "item", "repo"])
def test_earlier_binding_failures_do_not_reach_assessment(mode):
    request, args, _ = case()
    if mode == "check_selection":
        request["decision_checks"] = ["e" * 64]
    elif mode == "additional_check":
        request["decision_checks"] = sorted([*request["decision_checks"], "e" * 64])
    elif mode in ("target", "purpose"):
        check = decode_json(args["check_raw"])
        check["target_sha256" if mode == "target" else "purpose"] = "e" * 64 if mode == "target" else "field_approval"
        args["check_raw"] = canonical(check)
        args["check_sha256"] = digest(args["check_raw"])
        request["decision_checks"] = [args["check_sha256"]]
    elif mode == "source":
        args["messages"] = (replace(args["messages"][0], fetch=lambda: b"replacement"),)
    elif mode == "confirmation":
        args["confirm"] = lambda *values: False
    elif mode == "item":
        args["item_number"] = 2
    else:
        request["repo_id"] = args["repo_id"] = "production:changes"
    calls = []
    args["assess"] = lambda selected, snapshot: calls.append(True) or SyntheticDecision(
        digest(selected), 2, tuple(decode_json(selected)["decision_checks"]))
    with pytest.raises(ProtocolError):
        state_change_decision(canonical(request), **args)
    assert calls == []


@pytest.mark.parametrize("mode", ["none", "truthy", "wrong_request", "wrong_checks", "bool", "negative", "future", "unavailable"])
def test_source_check_verified_label_does_not_establish_new_decision(mode):
    request, args, _ = case("REINSTATE")
    raw = canonical(request)
    observed = {"bool": True, "negative": -1, "future": 3}.get(mode, 2)
    result = SyntheticDecision("e" * 64 if mode == "wrong_request" else digest(raw), observed,
                               ("e" * 64,) if mode == "wrong_checks" else tuple(request["decision_checks"]))
    result = None if mode == "none" else (True if mode == "truthy" else result)
    called = []

    def assess(*values):
        called.append(True)
        if mode == "unavailable":
            raise OSError("synthetic assessor unavailable")
        return result

    args["assess"] = assess
    with pytest.raises(ProtocolError, match="AUTHORITY_UNAVAILABLE" if mode == "unavailable" else "APPROVAL_INVALID"):
        state_change_decision(raw, **args)
    assert called == [True]


@pytest.mark.parametrize("field", ["action", "generation", "invalidations", "dependencies"])
def test_old_assessment_cannot_be_rebound_by_refreshing_request_revision(field):
    request, args, _ = case("REINSTATE")
    old = canonical(request)
    if field == "action":
        request["action"] = "REAUTHORIZE"
    elif field == "generation":
        request["generation"] = 2
    elif field == "invalidations":
        request["invalidations"] = [1, 2]
    else:
        request["dependencies"] = [dict(object=dict(kind="S", sha256="e" * 64), generation=1)]
    args["assess"] = lambda *values: SyntheticDecision(digest(old), 2, tuple(request["decision_checks"]))
    with pytest.raises(ProtocolError, match="assessment request"):
        state_change_decision(canonical(request), **args)


class ChangeHarness(Harness):
    def __init__(self):
        _, self.change_args, _ = case()
        self.assess_calls = []
        super().__init__()

    def verify(self, request):
        if request["action"] == "REGISTER":
            return super().verify(request)  # Bootstrap remains a table double.
        raw = canonical(request)
        args = dict(self.change_args, repo_id=request["repo_id"])
        check = decode_json(args["check_raw"])
        check["target_sha256"] = request["target"]["sha256"]
        args["check_raw"] = canonical(check)
        args["check_sha256"] = digest(args["check_raw"])

        def assess(selected, snapshot):
            self.assess_calls.append((selected, snapshot.raw))
            return self.decisions.get(digest(selected))

        args["assess"] = assess
        return state_change_decision(raw, **args)

    def prepare(self, *args, **kwargs):
        request = super().prepare(*args, **kwargs)
        if request["action"] == "REGISTER":
            return request
        old = self.decisions.pop(digest(canonical(request)), None)
        check = decode_json(self.change_args["check_raw"])
        check["target_sha256"] = request["target"]["sha256"]
        request["decision_checks"] = [digest(canonical(check))]
        if old is not None:
            self.decisions[digest(canonical(request))] = SyntheticDecision(
                digest(canonical(request)), old.observed_revision, tuple(request["decision_checks"]))
        return request


def test_source_adapter_joins_full_self_state_cycle_and_diagnostic_retry():
    h = ChangeHarness()
    h.send("REGISTER", "x")
    h.send("PAUSE", "x")
    assert_state(h, "x", "paused", 1, ["SELF_PAUSED"])
    h.send("REINSTATE", "x", [2])
    h.send("REVOKE", "x")
    request = h.prepare("REAUTHORIZE", "x", [4])
    first = h.registry.apply(canonical(request))
    assert_state(h, "x", "active", 2, [])
    h.send("REVOKE", "x", generation=2)
    before = deepcopy(h.assess_calls)
    retried = h.registry.apply(canonical(request))
    assert retried["event_sha256"] == first["event_sha256"]
    assert retried["current"]["generation"] == 2 and retried["current"]["local_state"] == "revoked"
    assert retried["current"]["allowed_operations"] == []
    assert h.assess_calls == before  # Retry does not rerun or imply current source validity.


@pytest.mark.parametrize("mode", ["missing", "source", "confirmation", "old_order"])
def test_recovery_rejection_preserves_state_after_reaching_exact_set(mode):
    h = ChangeHarness()
    h.send("REGISTER", "x")
    h.send("PAUSE", "x")
    request = h.prepare("REINSTATE", "x", [2], authorize=mode != "missing")
    if mode == "source":
        h.change_args["messages"] = (replace(h.change_args["messages"][0], fetch=lambda: b"replacement"),)
    elif mode == "confirmation":
        h.change_args["confirm"] = lambda *values: False
    elif mode == "old_order":
        h.decisions[digest(canonical(request))] = SyntheticDecision(
            digest(canonical(request)), 1, tuple(request["decision_checks"]))
    reject_without_change(h, request, "DECISION_NOT_FRESH" if mode == "old_order" else "IDENTITY_MISMATCH" if mode == "source" else "APPROVAL_INVALID")
    assert_state(h, "x", "paused", 1, ["SELF_PAUSED"])
    if mode in ("missing", "old_order"):
        assert h.assess_calls[-1][0] == canonical(request)


def test_verified_sources_do_not_bypass_dependency_state_or_clear_locks():
    h = ChangeHarness()
    h.send("REGISTER", "y")
    h.send("REGISTER", "x", dependencies=[dep("y")])
    h.send("PAUSE", "y")
    h.send("PAUSE", "x", dependencies=[dep("y")])
    request = h.prepare("REINSTATE", "x", [3, 4], dependencies=[dep("y")])
    reject_without_change(h, request, "REVIEW_BLOCKED")
    assert h.assess_calls[-1][0] == canonical(request)  # Source and assessment gates passed.
    assert_state(h, "x", "paused", 1, ["SELF_PAUSED", "DEPENDENCY_PAUSED", "RECONFIRMATION_REQUIRED"])
    h.send("REINSTATE", "y", [3])
    assert_state(h, "x", "paused", 1, ["SELF_PAUSED", "RECONFIRMATION_REQUIRED"])
    h.send("REINSTATE", "x", [3, 4], dependencies=[dep("y")])
    assert_state(h, "x", "active", 1, [])
