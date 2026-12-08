"""Synthetic REGISTER-only composition; no production authority or bootstrap."""
from __future__ import annotations

from hashlib import sha256

from q3_registry_bindings import bind_generations
from q3_registry_checks import read_check
from q3_registry_protocol import canonical, parse_mutation, require
from q3_registry_reviews import check_review
from q3_registry_state import SyntheticDecision


def review_decision(request_raw, *, repo_id, review_raw, review_sha256,
                    scope_raw, scope_sha256, role_raw, role_sha256, item_number,
                    package_sha256, resolve, verifier_raw, verifier_sha256,
                    check_raw, check_sha256, messages, confirm):
    """Join mechanical checks inside the synthetic registry's locked oracle.

    The harness must pin every input independently. Scope/role bootstrap and
    confirmation remain test doubles. This does not implement source authenticity,
    semantic judgement, current external roles, recovery or production permission.
    observed_revision is the request snapshot, checked by SyntheticRegistry before
    invoking its oracle; calling this function alone proves no current state.
    """
    require(type(repo_id) is str and repo_id.startswith("synthetic:"), "synthetic repo only")
    request = parse_mutation(request_raw, repo_id)
    require(request["action"] == "REGISTER", "REGISTER only", "APPROVAL_INVALID")
    require(request["target"] == dict(kind="S", sha256=review_sha256), "review target", "IDENTITY_MISMATCH")
    require(request["decision_checks"] == [check_sha256], "exact source check", "IDENTITY_MISMATCH")
    review = check_review(review_raw, review_sha256, scope_raw=scope_raw,
                          scope_sha256=scope_sha256, role_raw=role_raw,
                          role_sha256=role_sha256, item_number=item_number,
                          package_sha256=package_sha256, resolve=resolve)
    read_check(lambda: check_raw, check_sha256, target_sha256=review_sha256,
               purpose="semantic_confirmation", role_raw=verifier_raw,
               role_sha256=verifier_sha256, scope_raw=scope_raw,
               scope_sha256=scope_sha256, item_number=item_number,
               messages=messages, confirm=confirm)
    required = tuple(sorted(set(review.binding.required_objects + (("role_grant", verifier_sha256),))))
    bind_generations(required, canonical(request["dependencies"]))
    return SyntheticDecision(sha256(request_raw).hexdigest(), request["expected_revision"],
                             (check_sha256,))
