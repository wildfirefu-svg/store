"""SourceCheck-to-state composition for synthetic changes, not governance.

No new decision-document schema or real message interpreter is introduced.
assess is a harness double for semantic scope and ordering, not an authenticated
source verifier. Bootstrap, administrator identity, live role eligibility and
production dependency derivation remain outside this adapter.
"""
from __future__ import annotations

from hashlib import sha256

from q3_registry_checks import read_check
from q3_registry_protocol import ProtocolError, parse_mutation, require
from q3_registry_state import SyntheticDecision


def state_change_decision(request_raw, *, repo_id, check_raw, check_sha256, assess,
                          **check_inputs):
    """Run inside the synthetic model's oracle; return no production permission.

    assess(request_bytes, checked_snapshot) must separately approve the exact
    action, generation, invalidations, dependencies and source order. It returns
    an existing SyntheticDecision double, never a truthy approval label. The
    registry still checks current revision, exact invalidations, freshness and
    dependency state under its lock. Standalone success proves no current state.
    """
    require(type(repo_id) is str and repo_id.startswith("synthetic:") and
            len(repo_id) > len("synthetic:"), "synthetic repo only")
    request = parse_mutation(request_raw, repo_id)
    require(request["action"] in ("PAUSE", "REVOKE", "REINSTATE", "REAUTHORIZE"),
            "state change only", "APPROVAL_INVALID")
    require(request["decision_checks"] == [check_sha256], "exact state check", "IDENTITY_MISMATCH")
    snapshot = read_check(lambda: check_raw, check_sha256,
                          target_sha256=request["target"]["sha256"], purpose="state_change",
                          **check_inputs)
    try:
        decision = assess(request_raw, snapshot)
    except OSError as error:
        raise ProtocolError("AUTHORITY_UNAVAILABLE", "assessment unavailable") from error
    require(type(decision) is SyntheticDecision, "explicit synthetic assessment required", "APPROVAL_INVALID")
    require(decision.request_sha256 == sha256(request_raw).hexdigest(),
            "assessment request binding", "APPROVAL_INVALID")
    require(decision.check_sha256s == tuple(request["decision_checks"]),
            "assessment check binding", "APPROVAL_INVALID")
    require(type(decision.observed_revision) is int and
            0 <= decision.observed_revision <= request["expected_revision"],
            "assessment order range", "APPROVAL_INVALID")
    return decision
