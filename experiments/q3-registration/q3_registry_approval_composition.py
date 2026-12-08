"""Synthetic A REGISTER composition, not production registration."""
from __future__ import annotations

from hashlib import sha256

from q3_registry_approval_context import check_approval_context
from q3_registry_bindings import bind_generations
from q3_registry_protocol import canonical, parse_mutation, require
from q3_registry_state import SyntheticDecision


def approval_decision(request_raw, *, repo_id, approval_raw, approval_sha256, **context_inputs):
    """Derive a REGISTER decision inside SyntheticRegistry's locked oracle.

    The caller pins context inputs, while the model checks selected generations
    and dependency state. Source confirmations and role bootstrap remain synthetic
    doubles. Standalone invocation proves neither current state nor authority.
    Recovery needs a new decision path; field approval cannot serve as recovery.
    """
    require(type(repo_id) is str and repo_id.startswith("synthetic:"), "synthetic repo only")
    request = parse_mutation(request_raw, repo_id)
    require(request["action"] == "REGISTER", "REGISTER only", "APPROVAL_INVALID")
    require(request["target"] == dict(kind="A", sha256=approval_sha256), "approval target", "IDENTITY_MISMATCH")
    context = check_approval_context(approval_raw, approval_sha256, **context_inputs)
    # Consume immutable checked snapshots, not mutable caller data after callbacks.
    checks = sorted(sha256(c.raw).hexdigest() for c in context.checks)
    require(request["decision_checks"] == checks, "exact approval checks", "IDENTITY_MISMATCH")
    bind_generations(context.required_objects, canonical(request["dependencies"]))
    return SyntheticDecision(sha256(request_raw).hexdigest(), request["expected_revision"], tuple(checks))
