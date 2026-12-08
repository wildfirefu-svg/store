"""Run real test-suite mutants in child interpreters, without editing files."""
from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from time import monotonic
from uuid import uuid4


CASES = [
    ("reference-snapshot", "q3_registry_sources",
     'ref = dict(ref)  # All accepted fields are immutable scalars; pin before I/O.', 'pass'),
    ("duplicate-key", "q3_registry_protocol",
     'require(key not in value, "duplicate key")', 'pass'),
    ("bool-as-integer", "q3_registry_protocol",
     'type(value) is int and value >= minimum', 'isinstance(value, int) and value >= minimum'),
    ("empty-invalidations", "q3_registry_protocol",
     'require(data["invalidations"] == [], "empty invalidations required")', 'pass'),
    ("exact-recovery-set", "q3_registry_protocol",
     'require(requested == needed, "exact invalidations required", "DECISION_NOT_FRESH")', 'pass'),
    ("source-hash", "q3_registry_sources",
     'require(sha256(raw).hexdigest() == ref["bytes_sha256"], "source hash", "IDENTITY_MISMATCH")', 'pass'),
    ("source-role", "q3_registry_sources",
     'require(payload.get("role") == expected_role, "message role", "IDENTITY_MISMATCH")', 'pass'),
    ("source-second-read", "q3_registry_sources",
     'return MessageSnapshot(raw, payload["id"], payload["role"], tuple(texts))',
     'return MessageSnapshot(fetch(), payload["id"], payload["role"], tuple(texts))'),
    ("dependency-latch", "q3_registry_state",
     'nodes[other_ref].locks.add(revision)', 'pass'),
    ("transitive-dependency", "q3_registry_state",
     'visit(child)', 'pass'),
    ("new-decision", "q3_registry_state",
     'require(decision.observed_revision >= max(needed), "new decision required", "DECISION_NOT_FRESH")', 'pass'),
    ("revision-conflict", "q3_registry_state",
     'require(request["expected_revision"] == self._revision, "stale revision", "REVISION_CONFLICT")', 'pass'),
    ("idempotency-payload", "q3_registry_state",
     'require(prior[0] == digest, "request id reused", "REQUEST_ID_CONFLICT")', 'pass'),
    ("revoked-dependency", "q3_registry_state",
     'any(nodes[d].local == "revoked" for d in dependencies)', 'False'),
]

STORE_CASES = [
    ("store-ready-gate", 'require(self._ready, "explicit recovery required", "RECOVERY_REQUIRED")',
     'pass', 'test_failure_before_commit_rolls_back_every_table'),
    ("store-witness-head", 'require(_head(model) == (witness.revision, witness.event_sha256),\n'
     '                        "independent synthetic head mismatch", "RECOVERY_REQUIRED")',
     'pass', 'test_consistent_old_snapshot_requires_independent_latestness'),
    ("store-current-cache", 'require(cache == [(1, _projection(model))], "current replay mismatch", "RECOVERY_REQUIRED")',
     'pass', 'test_corruption_not_silently_repaired'),
    ("store-request-index", 'require(indexed == expected, "request replay mismatch", "RECOVERY_REQUIRED")',
     'pass', 'test_corruption_not_silently_repaired'),
    ("store-atomic-boundary", 'self._db.execute("BEGIN IMMEDIATE")\n                model = self._session_model()',
     'pass\n                model = self._session_model()', 'test_failure_before_commit_rolls_back_every_table'),
    ("store-event-hash", 'type(raw) is bytes and sha256(raw).hexdigest() == digest',
     'type(raw) is bytes', 'test_corruption_not_silently_repaired'),
    ("store-recovery-latch", 'if transition_started:\n                    self._ready = False',
     'if transition_started:\n                    pass', 'test_protocol_shaped_fault_also_latches_recovery'),
]

ROLE_CASES = [
    ("projection-hash", 'require(sha256(raw).hexdigest() == expected, "projection hash", "IDENTITY_MISMATCH")', 'pass'),
    ("projection-17", 'require(sorted(numbers) == list(range(1, 18)), "exact 17 item numbers", "SCOPE_MISMATCH")', 'pass'),
    ("role-scope", 'require(data["scope_sha256"] == scope_sha256, "role scope binding", "SCOPE_MISMATCH")', 'pass'),
    ("role-item", 'require(item["item_number"] in numbers, "assigned item outside scope", "SCOPE_MISMATCH")', 'pass'),
    ("role-purpose", 'require(item["purposes"] == [purposes[data["role"]]], "role purpose", "SCOPE_MISMATCH")', 'pass'),
]

CHECK_CASES = [
    ("check-target", 'require(data["target_sha256"] == target_sha256, "check target", "IDENTITY_MISMATCH")', 'pass'),
    ("check-purpose", 'require(data["purpose"] == purpose, "check purpose", "SCOPE_MISMATCH")', 'pass'),
    ("check-verifier", 'require(data["verifier_actor_id"] == role["actor_id"], "check verifier", "APPROVAL_INVALID")', 'pass'),
    ("check-confirmation", 'require(confirmed is True, "external verifier confirmation required", "APPROVAL_INVALID")', 'pass'),
    ("check-reference-types", 'canonical(data["messages"]) == canonical(refs)', 'data["messages"] == refs'),
    ("check-all-messages", 'zip(messages, refs, strict=True)', 'zip(messages[:1], refs[:1], strict=True)'),
]

BINDING_CASES = [
    ("binding-mcq", 'item["object_sha256"] == review["mcq_sha256"]', 'True'),
    ("binding-rule", 'require(rules == [expected_rule], "review rule binding", "SCOPE_MISMATCH")', 'pass'),
    ("binding-KI", 'require(sorted(issues) == item["issue_ids"], "exact review KI set", "SCOPE_MISMATCH")', 'pass'),
    ("binding-reviewer", 'require(review["reviewer"] == expected_reviewer, "reviewer identity", "APPROVAL_INVALID")', 'pass'),
    ("binding-assignment", 'a["item_number"] == item_number and a["purposes"] == ["review_semantics"]', 'True'),
    ("binding-dependencies", 'require(actual == required_objects, "exact dependency subset", "SCOPE_MISMATCH")', 'pass'),
]

REVIEW_CASES = [
    ("review-result", 'require(check["result"] == "pass", "check result blocked", "REVIEW_BLOCKED")', 'pass'),
    ("review-issue", 'require(issue["disposition"] == "resolved", "issue unresolved", "REVIEW_BLOCKED")', 'pass'),
    ("review-evidence-hash", 'require(sha256(raw).hexdigest() == locator[-1], "evidence hash", "IDENTITY_MISMATCH")', 'pass'),
    ("review-bounds", 'require(0 <= start < end <= len(decoded), "evidence bounds")', 'pass'),
    ("review-repeat-read", 'if locator not in cache:', 'if True:'),
    ("review-package", 'require(review["evidence_package_sha256"] == package_sha256, "review package", "IDENTITY_MISMATCH")', 'pass'),
]


COMPOSITION_CASES = [
    ("compose-action", 'require(request["action"] == "REGISTER", "REGISTER only", "APPROVAL_INVALID")', 'pass'),
    ("compose-target", 'require(request["target"] == dict(kind="S", sha256=review_sha256), "review target", "IDENTITY_MISMATCH")', 'pass'),
    ("compose-check", 'require(request["decision_checks"] == [check_sha256], "exact source check", "IDENTITY_MISMATCH")', 'pass'),
    ("compose-source", 'read_check(lambda: check_raw, check_sha256,', '(lambda *args, **kwargs: None)(lambda: check_raw, check_sha256,'),
    ("compose-dependencies", 'bind_generations(required, canonical(request["dependencies"]))', 'pass'),
    ("compose-verifier", 'review.binding.required_objects + (("role_grant", verifier_sha256),)', 'review.binding.required_objects'),
]


def fresh_args(target="tests"):
    # Never point pytest's destructive --basetemp handling at an existing path.
    root = Path(tempfile.gettempdir()).resolve()
    path = root / f"q3-synthetic-{uuid4().hex}"
    if path.exists() or path.resolve().parent != root:
        raise RuntimeError("unsafe temporary test target")
    return ["-c", "pytest.ini", "--confcutdir=.", "-q", "--tb=short", "--color=no",
            "--durations=5", "-o", "faulthandler_timeout=30",
            f"--basetemp={path}", target]


def mutation_cases():
    cases = [(name, module, old, new, f"tests/test_{module.removeprefix('q3_registry_')}.py")
             for name, module, old, new in CASES]
    cases += [(name, "q3_registry_store", old, new, f"tests/test_store.py::{test}")
              for name, old, new, test in STORE_CASES]
    cases += [(name, "q3_registry_roles", old, new, "tests/test_roles.py")
              for name, old, new in ROLE_CASES]
    cases += [(name, "q3_registry_checks", old, new, "tests/test_checks.py")
              for name, old, new in CHECK_CASES]
    cases += [(name, "q3_registry_bindings", old, new, "tests/test_bindings.py")
              for name, old, new in BINDING_CASES]
    cases += [(name, "q3_registry_reviews", old, new, "tests/test_reviews.py")
              for name, old, new in REVIEW_CASES]
    cases += [(name, "q3_registry_composition", old, new, "tests/test_composition.py")
              for name, old, new in COMPOSITION_CASES]
    cases += [(name, "q3_registry_approval_composition", old, "pass", "tests/test_approval_composition.py")
              for name, old in [
                  ("A-compose-action", 'require(request["action"] == "REGISTER", "REGISTER only", "APPROVAL_INVALID")'),
                  ("A-compose-target", 'require(request["target"] == dict(kind="A", sha256=approval_sha256), "approval target", "IDENTITY_MISMATCH")'),
                  ("A-compose-checks", 'require(request["decision_checks"] == checks, "exact approval checks", "IDENTITY_MISMATCH")'),
                  ("A-compose-dependencies", 'bind_generations(context.required_objects, canonical(request["dependencies"]))'),
              ]]
    cases += [(name, "q3_registry_approval_context", old, new, "tests/test_approval_context.py")
              for name, old, new in [
                  ("context-user-kind", 'role["actor_kind"] == "user"', 'True'),
                  ("context-item", 'x["item_number"] == item_number and x["purposes"] == ["approve_field"]', 'True'),
                  ("context-original", 'require(len(matches) == 1, "exact original user message required", "APPROVAL_INVALID")', 'pass'),
              ]]
    cases += [(name, "q3_registry_membership", old, new, "tests/test_membership.py")
              for name, old, new in [
                  ("membership-unique", 'len(matches) == 1', 'len(matches) >= 1'),
                  ("membership-commit", 'require(freeze.get("frozen_at_commit") == ref["commit"], "frozen commit", "IDENTITY_MISMATCH")', 'pass'),
                  ("membership-freeze-hash", 'require(entry["sha256"] == a["old_record_sha256"], "stored freeze hash", "IDENTITY_MISMATCH")', 'pass'),
                  ("membership-history", 'require(canonical(historical) == old_raw, "historical full record", "IDENTITY_MISMATCH")', 'pass'),
              ]]
    cases += [(name, "q3_registry_approvals", old, "pass", "tests/test_approvals.py")
              for name, old in [
                  ("approval-field-scope", 'require(canonical(expected_new) == new_raw, "explanation-only full record", "SCOPE_MISMATCH")'),
                  ("approval-strict-flag", 'require(old.get("_consistency_verified") is True, "strict preserved flag", "SCOPE_MISMATCH")'),
                  ("approval-review-pair", 'require(all(s.get(k) == v for k, v in expected_s.items()), "review pair binding", "SCOPE_MISMATCH")'),
              ]]
    cases += [
        ("composed-replay-oracle", "q3_registry_store",
         'model = SyntheticRegistry(self.repo_id, self._oracle)',
         'model = SyntheticRegistry(self.repo_id, lambda r: __import__("q3_registry_state").SyntheticDecision(sha256(canonical(r)).hexdigest(), r["expected_revision"], tuple(r["decision_checks"])))',
         "tests/test_composition_store.py::test_replay_rechecks_layers_and_latches_failure"),
        ("composed-replay-confirmation", "q3_registry_checks",
         'require(confirmed is True, "external verifier confirmation required", "APPROVAL_INVALID")', 'pass',
         "tests/test_composition_store.py::test_replay_rechecks_layers_and_latches_failure"),
        ("composed-replay-evidence", "q3_registry_reviews",
         'require(sha256(raw).hexdigest() == locator[-1], "evidence hash", "IDENTITY_MISMATCH")', 'pass',
         "tests/test_composition_store.py::test_replay_rechecks_layers_and_latches_failure"),
        ("A-replay-oracle", "q3_registry_store",
         'model = SyntheticRegistry(self.repo_id, self._oracle)',
         'model = SyntheticRegistry(self.repo_id, lambda r: __import__("q3_registry_state").SyntheticDecision(sha256(canonical(r)).hexdigest(), r["expected_revision"], tuple(r["decision_checks"])) if r["target"]["kind"] == "A" else self._oracle(r))',
         "tests/test_approval_store.py::test_A_replay_rechecks_materials_and_latches"),
        ("A-replay-confirmation", "q3_registry_checks",
         'require(confirmed is True, "external verifier confirmation required", "APPROVAL_INVALID")', 'pass',
         "tests/test_approval_store.py::test_A_replay_rechecks_materials_and_latches"),
        ("A-replay-recovery-latch", "q3_registry_store",
         'self._ready = False\n            raise ProtocolError("RECOVERY_REQUIRED", "database/source replay failed")',
         'raise ProtocolError("RECOVERY_REQUIRED", "database/source replay failed")',
         "tests/test_approval_store.py::test_A_replay_rechecks_materials_and_latches"),
    ]
    cases += [
        ("recovery-drop-self", "q3_registry_protocol",
         'needed = sorted([self_event, *locks])', 'needed = list(locks)',
         "tests/test_state.py::test_gr18b_exact_self_and_dependency_reinstate"),
        ("recovery-accept-one", "q3_registry_protocol",
         'require(requested == needed,', 'require(bool(set(requested) & set(needed)),',
         "tests/test_state.py::test_gr18b_exact_self_and_dependency_reinstate"),
        ("recovery-latest-lock-only", "q3_registry_state",
         'nodes[other_ref].locks.add(revision)', 'nodes[other_ref].locks = {revision}',
         "tests/test_state.py::test_gr22_independent_rejection_then_complete_recovery"),
        ("recovery-skip-new-decision", "q3_registry_state",
         'require(decision.observed_revision >= max(needed),', 'require(True,',
         "tests/test_state.py::test_gr22_independent_rejection_then_complete_recovery"),
    ]
    cases += [
        ("history-clear-old-locks", "q3_registry_state",
         'current[key] = gen + 1', 'nodes[ref].locks.clear(); current[key] = gen + 1',
         "tests/test_state.py::test_gr20_historical_generations_and_locks_survive_reauthorization"),
        ("history-reactivate-old-generation", "q3_registry_state",
         'current[key] = gen + 1', 'nodes[ref].local = "active"; current[key] = gen + 1',
         "tests/test_state.py::test_gr20_historical_generations_and_locks_survive_reauthorization"),
        ("retry-clears-current-locks", "q3_registry_state",
         'return self._result(request, digest, prior[1], prior[2])',
         'self._nodes[(_key(request["target"]), self._current[_key(request["target"])])].locks.clear(); return self._result(request, digest, prior[1], prior[2])',
         "tests/test_state.py::test_gr23_recovery_retry_preserves_later_invalidation"),
    ]
    cases += [
        ("restore-revoke-without-serial-lock", "q3_registry_state",
         'with self._mutex:\n            prior =', 'if True:\n            prior =',
         "tests/test_state.py::test_gr07_controlled_restore_revoke_lock_order"),
    ]
    cases += [
        ("query-without-snapshot-lock", "q3_registry_state",
         'with self._mutex:\n            require(request["minimum_revision"]',
         'if True:\n            require(request["minimum_revision"]',
         "tests/test_state.py::test_gr24_query_snapshot_stays_at_one_revision"),
    ]
    cases += [
        ("tail-error-forged-success", "q3_registry_store",
         'except ProtocolError:\n                self._rollback()\n                raise',
         'except ProtocolError:\n                self._rollback()\n                return dict(SyntheticRegistry(self.repo_id, self._oracle).query(raw), generation=1, local_state="active", effective_state="effective", reasons=[])',
         "tests/test_store.py::test_partial_event_tail_refuses_and_requires_explicit_recovery"),
        ("tail-replay-no-latch", "q3_registry_store",
         'self._ready = False\n            raise ProtocolError("RECOVERY_REQUIRED", "database/source replay failed")',
         'raise ProtocolError("RECOVERY_REQUIRED", "database/source replay failed")',
         "tests/test_store.py::test_partial_event_tail_refuses_and_requires_explicit_recovery"),
    ]
    cases += [
        ("upstream-restore-clears-downstream", "q3_registry_state",
         'nodes[ref].deps = dependencies',
         'nodes[ref].deps = dependencies\n                for other in nodes.values(): other.locks.clear()',
         "tests/test_state.py::test_gr19_dependency_recovery_does_not_clear_downstream"),
        ("dependency-uses-latest-generation", "q3_registry_state",
         'def visit(ref):',
         'def visit(ref):\n        ref = (ref[0], max(g for k, g in nodes if k == ref[0]))',
         "tests/test_state.py::test_gr20_generation_binding_and_rebind"),
        ("reasons-first-only", "q3_registry_state",
         'return sorted(reasons)', 'return sorted(reasons)[:1]',
         "tests/test_state.py::test_gr21_transitive_multicause_diamond_dedup"),
        ("partial-recovery-clears-all", "q3_registry_state",
         'recovery_invalidations(node.local, self_event, sorted(node.locks),',
         'recovery_invalidations(node.local, self_event, sorted(node.locks.intersection(request["invalidations"])),',
         "tests/test_state.py::test_gr22_independent_rejection_then_complete_recovery"),
        ("reauthorize-allows-extra-invalidations", "q3_registry_protocol",
         'require(requested == needed,', 'require(set(needed).issubset(requested),',
         "tests/test_state.py::test_gr20a_c_old_pause_excluded_and_old_revoke_cannot_reauthorize"),
        ("reauthorize-retains-replaced-self-pause", "q3_registry_state",
         'nodes[ref].revoke = revision\n                    nodes[ref].pause = None',
         'nodes[ref].revoke = revision\n                    if nodes[ref].pause is not None: nodes[ref].locks.add(nodes[ref].pause)\n                    nodes[ref].pause = None',
         "tests/test_state.py::test_gr20a_c_old_pause_excluded_and_old_revoke_cannot_reauthorize"),
        ("reauthorize-generation-before-validation", "q3_registry_state",
         'if restoring:\n                self_event =',
         'if restoring:\n                if action == "REAUTHORIZE": self._current[key] = gen + 1\n                self_event =',
         "tests/test_state.py::test_gr20a_c_old_pause_excluded_and_old_revoke_cannot_reauthorize"),
        ("reauthorize-trusts-requested-revoke", "q3_registry_state",
         'self_event = node.pause if node.local == "paused" else node.revoke',
         'self_event = node.pause if node.local == "paused" else (request["invalidations"][0] if node.local == "revoked" and request["invalidations"] else node.revoke)',
         "tests/test_state.py::test_gr20a_c_old_pause_excluded_and_old_revoke_cannot_reauthorize"),
        ("reauthorize-latest-dependency-lock-only", "q3_registry_state",
         'nodes[other_ref].locks.add(revision)', 'nodes[other_ref].locks = {revision}',
         "tests/test_state.py::test_gr18b_and_gr20b_complete_self_and_dependency_locks"),
    ]
    cases += [
        ("response-request-digest", "q3_registry_responses",
         'data["request_sha256"] == sha256(request_raw).hexdigest(),', 'True,',
         "tests/test_responses.py::test_response_binds_actual_request_bytes_not_only_reusable_request_id"),
        ("response-minimum-revision", "q3_registry_responses",
         'require(data["revision"] >= minimum_revision,', 'require(True,',
         "tests/test_responses.py::test_single_bad_response_field_rejected"),
        ("response-diagnostic-boolean", "q3_registry_responses",
         'data["diagnostic_only"] is True and', 'True and',
         "tests/test_responses.py::test_single_bad_response_field_rejected"),
        ("response-empty-operations", "q3_registry_responses",
         'data["allowed_operations"] == [],', 'True,',
         "tests/test_responses.py::test_single_bad_response_field_rejected"),
        ("response-complete-reasons", "q3_registry_responses",
         'require(data["reasons"] == sorted(expected),', 'require(True,',
         "tests/test_responses.py::test_missing_observable_cause_is_rejected"),
        ("response-reasons-state", "q3_registry_responses",
         'require(data["effective_state"] == ("blocked" if data["reasons"] else "effective"),',
         'require(True,', "tests/test_responses.py::test_single_bad_response_field_rejected"),
        ("response-hidden-dependency-block", "q3_registry_responses",
         'bool(data["reasons"]), "blocked dependency cannot become effective")',
         'True, "blocked dependency cannot become effective")',
         "tests/test_responses.py::test_unobserved_locks_cannot_be_claimed_reconstructed_by_parser"),
        ("response-canonical-bytes", "q3_registry_responses",
         'require(canonical(data) == raw, "canonical response bytes")', 'pass',
         "tests/test_responses.py::test_raw_format_unknown_fields_and_request_are_checked"),
    ]
    cases += [
        ("mutation-response-request-digest", "q3_registry_responses",
         'sha256(request_raw).hexdigest() == data["request_sha256"],', 'True,',
         "tests/test_mutation_responses.py::test_single_outer_field_rejection"),
        ("mutation-response-first-event", "q3_registry_responses",
         'require(data["event_revision"] == request["expected_revision"] + 1,', 'require(True,',
         "tests/test_mutation_responses.py::test_wrong_commit_revision_is_rejected_even_with_newer_current"),
        ("mutation-response-event-hash", "q3_registry_responses",
         'sha(data["event_sha256"])', 'pass',
         "tests/test_mutation_responses.py::test_single_outer_field_rejection"),
        ("mutation-response-current-checks", "q3_registry_responses",
         'current = _response(canonical(data["current"]), request, request_raw, data["event_revision"])',
         'current = data["current"]',
         "tests/test_mutation_responses.py::test_current_reuses_full_query_contract_and_mutation_request_binding"),
        ("mutation-response-absent-success", "q3_registry_responses",
         'require(current["local_state"] != "absent", "successful mutation must have a registered target")',
         'pass', "tests/test_mutation_responses.py::test_absent_current_cannot_accompany_successful_mutation"),
        ("mutation-response-canonical", "q3_registry_responses",
         'require(canonical(data) == raw, "canonical mutation response bytes")', 'pass',
         "tests/test_mutation_responses.py::test_canonical_outer_error_payload_and_request_format"),
    ]
    cases += [
        ("error-known-code", "q3_registry_errors",
         'require(type(code) is str and code in ERROR_EXITS, "known error code")', 'pass',
         "tests/test_errors.py::test_unknown_error_cannot_be_mapped_to_success"),
        ("error-strict-diagnostic", "q3_registry_errors",
         'data["diagnostic_only"] is True,', 'bool(data["diagnostic_only"]),',
         "tests/test_errors.py::test_single_bad_error_field"),
        ("error-request-binding", "q3_registry_errors",
         'require(data["request_id"] == expected["request_id"],', 'require(True,',
         "tests/test_errors.py::test_single_bad_error_field"),
        ("error-canonical-bytes", "q3_registry_errors",
         'require(canonical(data) == raw, "canonical error bytes")', 'pass',
         "tests/test_errors.py::test_error_exact_bytes_and_no_fake_success_fields"),
        ("error-unavailable-exit-success", "q3_registry_errors",
         '"AUTHORITY_UNAVAILABLE": 3, "RECOVERY_REQUIRED": 3,',
         '"AUTHORITY_UNAVAILABLE": 0, "RECOVERY_REQUIRED": 0,',
         "tests/test_errors.py::test_every_spec_error_is_diagnostic_and_never_success"),
        ("cli-remote-error-exit-success", "q3_registry_cli",
         'return value, ERROR_EXITS[value["code"]]', 'return value, 0',
         "tests/test_cli.py::test_evaluator_consumes_remote_error_without_success_fallback"),
        ("cli-unknown-failure-content-rejection", "q3_registry_cli",
         'code = error.code if isinstance(error, ProtocolError) else "AUTHORITY_UNAVAILABLE"',
         'code = "FORMAT_INVALID"',
         "tests/test_cli.py::test_unknown_runtime_or_protocol_error_fails_closed"),
        ("cli-drops-parsed-request-id", "q3_registry_cli",
         'request_id = envelope["request_id"]', 'request_id = None',
         "tests/test_cli.py::test_parsed_request_id_is_preserved_when_other_fields_fail"),
    ]
    cases += [
        ("projection-source-selection", "q3_registry_role_context",
         'require([canonical(ref) for ref in refs] == [source.ref_raw for source in messages],',
         'require(True,',
         "tests/test_role_context.py::test_projection_refs_must_equal_selected_checked_messages_before_callbacks"),
        ("projection-source-check-bypass", "q3_registry_role_context",
         'snapshot = read_check(lambda: check_raw, check_sha256, target_sha256=pin,',
         'snapshot = (lambda *args, **kwargs: CheckSnapshot(check_raw, ()))(lambda: check_raw, check_sha256, target_sha256=pin,',
         "tests/test_role_context.py::test_unchanged_refs_cannot_replace_actual_source_or_confirmation"),
        ("projection-target-self-reported", "q3_registry_role_context",
         'target_sha256=pin,',
         'target_sha256=__import__("q3_registry_protocol").decode_json(check_raw)["target_sha256"],',
         "tests/test_role_context.py::test_valid_projection_does_not_replace_target_purpose_or_verified_check"),
        ("projection-purpose-self-reported", "q3_registry_role_context",
         'purpose=purpose, role_raw=verifier_raw,',
         'purpose=__import__("q3_registry_protocol").decode_json(check_raw)["purpose"], role_raw=verifier_raw,',
         "tests/test_role_context.py::test_valid_projection_does_not_replace_target_purpose_or_verified_check"),
        ("projection-return-wrong-bytes", "q3_registry_role_context",
         'return ProjectionContext(raw, snapshot)', 'return ProjectionContext(check_raw, snapshot)',
         "tests/test_role_context.py::test_snapshot_binds_projection_check_and_same_source_bytes"),
        ("projection-role-schema-bypass", "q3_registry_role_context",
         'data = read_role(lambda: role_raw, role_sha256, scope_raw, scope_sha256)',
         'data = __import__("q3_registry_protocol").decode_json(role_raw)',
         "tests/test_role_context.py::test_invalid_role_projection_rejected_before_source_consumption"),
    ]
    cases += [
        ("state-change-register-bypass", "q3_registry_state_change",
         'require(request["action"] in ("PAUSE", "REVOKE", "REINSTATE", "REAUTHORIZE"),',
         'require(True,', "tests/test_state_change.py::test_register_cannot_enter_state_change_path"),
        ("state-change-exact-check-selection", "q3_registry_state_change",
         'require(request["decision_checks"] == [check_sha256],', 'require(True,',
         "tests/test_state_change.py::test_earlier_binding_failures_do_not_reach_assessment"),
        ("state-change-source-bypass", "q3_registry_state_change",
         'snapshot = read_check(lambda: check_raw, check_sha256,',
         'snapshot = (lambda *args, **kwargs: None)(lambda: check_raw, check_sha256,',
         "tests/test_state_change.py::test_earlier_binding_failures_do_not_reach_assessment"),
        ("state-change-assessment-request-binding", "q3_registry_state_change",
         'require(decision.request_sha256 == sha256(request_raw).hexdigest(),', 'require(True,',
         "tests/test_state_change.py::test_old_assessment_cannot_be_rebound_by_refreshing_request_revision"),
        ("state-change-assessment-check-binding", "q3_registry_state_change",
         'require(decision.check_sha256s == tuple(request["decision_checks"]),', 'require(True,',
         "tests/test_state_change.py::test_source_check_verified_label_does_not_establish_new_decision"),
        ("state-change-assessment-order", "q3_registry_state_change",
         'require(type(decision.observed_revision) is int and', 'require(True or',
         "tests/test_state_change.py::test_source_check_verified_label_does_not_establish_new_decision"),
    ]
    cases += [
        ("state-change-store-source-bypass", "q3_registry_state_change",
         'snapshot = read_check(lambda: check_raw, check_sha256,',
         'snapshot = (lambda *args, **kwargs: __import__("q3_registry_checks").CheckSnapshot(check_raw, ()))(lambda: check_raw, check_sha256,',
         "tests/test_state_change_store.py::test_historical_change_failure_reaches_adapter_and_latches"),
        ("state-change-store-assessment-bypass", "q3_registry_state_change",
         'decision = assess(request_raw, snapshot)',
         'decision = SyntheticDecision(sha256(request_raw).hexdigest(), request["expected_revision"], tuple(request["decision_checks"]))',
         "tests/test_state_change_store.py::test_historical_change_failure_reaches_adapter_and_latches"),
        ("state-change-store-replay-latch", "q3_registry_store",
         'except Exception as error:\n            self._ready = False\n            raise ProtocolError("RECOVERY_REQUIRED", "database/source replay failed") from error',
         'except Exception as error:\n            pass\n            raise ProtocolError("RECOVERY_REQUIRED", "database/source replay failed") from error',
         "tests/test_state_change_store.py::test_historical_change_failure_reaches_adapter_and_latches"),
    ]
    cases += [
        ("state-change-store-apply-lock", "q3_registry_store",
         'with self._mutex:\n            self._session()\n            transition_started = False',
         'if True:\n            self._session()\n            transition_started = False',
         "tests/test_state_change_store_concurrency.py::test_store_restore_revoke_serializes_checked_sources_and_transaction"),
        ("state-change-store-conflicting-revision", "q3_registry_state",
         'require(request["expected_revision"] == self._revision, "stale revision", "REVISION_CONFLICT")',
         'pass',
         "tests/test_state_change_store_concurrency.py::test_store_restore_revoke_serializes_checked_sources_and_transaction"),
    ]
    cases += [
        ("query-store-outer-lock", "q3_registry_store",
         'with self._mutex:\n            self._session()\n            try:',
         'if True:\n            self._session()\n            try:',
         "tests/test_query_store_concurrency.py::test_query_write_share_complete_transaction_snapshot"),
        ("query-store-entire-transaction", "q3_registry_store",
         'self._db.execute("BEGIN")\n                model = self._session_model()\n                result = model.query(raw)\n                self._db.execute("COMMIT")',
         'model = self._session_model()\n                result = model.query(raw)',
         "tests/test_query_store_concurrency.py::test_query_write_share_complete_transaction_snapshot"),
    ]
    cases += [
        ("load-window-entire-transaction", "q3_registry_store",
         'self._db.execute("BEGIN")\n                model = self._session_model()\n                result = model.query(raw)\n                self._db.execute("COMMIT")',
         'model = self._session_model()\n                result = model.query(raw)',
         "tests/test_load_store_concurrency.py::test_load_window_blocks_external_commit_and_latches_unknown_head"),
        ("load-window-unknown-head-latch", "q3_registry_store",
         'if _head(model) != self._accepted:\n            self._ready = False',
         'if _head(model) != self._accepted:\n            pass',
         "tests/test_load_store_concurrency.py::test_load_window_blocks_external_commit_and_latches_unknown_head"),
    ]
    apply_transaction = '''self._db.execute("BEGIN IMMEDIATE")
                model = self._session_model()
                before = model.revision
                result = model.apply(raw)
                transition_started = True
                if model.revision != before:
                    event = model.snapshot()["events"][-1]
                    event_bytes = canonical(event)
                    self._db.execute("INSERT INTO events VALUES (?, ?, ?)",
                        (model.revision, event_bytes, sha256(event_bytes).hexdigest()))
                    fault("after_event")
                    self._db.execute("UPDATE current SET projection=? WHERE id=1", (_projection(model),))
                    fault("after_current")
                    self._db.execute("INSERT INTO requests VALUES (?, ?, ?, ?)",
                        (result["request_id"], result["request_sha256"], result["event_revision"],
                         result["event_sha256"]))
                    fault("after_request")
                    self._db.execute("UPDATE meta SET revision=? WHERE id=1", (model.revision,))
                fault("before_commit")
                self._db.execute("COMMIT")'''
    without_transaction = apply_transaction.replace('self._db.execute("BEGIN IMMEDIATE")\n                ', '').replace(
        '\n                self._db.execute("COMMIT")', '')
    target = "tests/test_independent_writer_concurrency.py::test_independent_writers_busy_recovery_and_stale_revision"
    cases += [
        ("independent-writers-entire-transaction", "q3_registry_store", apply_transaction, without_transaction, target),
        ("independent-writers-busy-latch", "q3_registry_store",
         'except Exception as error:\n                self._ready = False\n                self._rollback()\n                raise ProtocolError("RECOVERY_REQUIRED", "transaction outcome requires review") from error',
         'except Exception as error:\n                pass\n                self._rollback()\n                raise ProtocolError("RECOVERY_REQUIRED", "transaction outcome requires review") from error', target),
        ("independent-writers-stale-revision", "q3_registry_state",
         'require(request["expected_revision"] == self._revision, "stale revision", "REVISION_CONFLICT")',
         'pass', target),
    ]
    recovery_transaction = '''self._db.execute("BEGIN IMMEDIATE")
                model = self._load()
                require(_head(model) == (witness.revision, witness.event_sha256),
                        "independent synthetic head mismatch", "RECOVERY_REQUIRED")
                self._db.execute("COMMIT")'''
    without_recovery_transaction = recovery_transaction.replace('self._db.execute("BEGIN IMMEDIATE")\n                ', '').replace(
        '\n                self._db.execute("COMMIT")', '')
    target = "tests/test_recovery_writer_concurrency.py::test_recovery_writer_lock_order_and_explicit_recovery"
    cases += [
        ("recovery-writer-entire-recovery-transaction", "q3_registry_store",
         recovery_transaction, without_recovery_transaction, target),
        ("recovery-writer-deferred-recovery-transaction", "q3_registry_store",
         recovery_transaction, recovery_transaction.replace('"BEGIN IMMEDIATE"', '"BEGIN"'), target),
        ("recovery-writer-ready-reset", "q3_registry_store",
         'with self._mutex:\n            self._ready = False\n            try:',
         'with self._mutex:\n            pass\n            try:', target),
    ]
    return cases


def run_child(command, root, env):
    started = monotonic()
    try:
        result = subprocess.run(command, cwd=root, env=env, capture_output=True,
                                text=True, encoding="utf-8", errors="replace", timeout=60)
        proofs = re.findall(r"(?m)^PYTEST_RESULT (\{[^\r\n]*\})$", result.stdout)
        try:
            proof = json.loads(proofs[0]) if len(proofs) == 1 else None
        except ValueError:
            proof = None
        return dict(status="completed", exit=result.returncode, stdout=result.stdout,
                    stderr=result.stderr, seconds=monotonic() - started, evidence=proof)
    except subprocess.TimeoutExpired as error:
        # communicate() may attach bytes even with text=True. These are diagnostic
        # output, not source/record bytes used for identity verification.
        def output(value):
            return value.decode("utf-8", errors="replace") if isinstance(value, bytes) else value or ""
        return dict(status="timeout", exit=None, stdout=output(error.stdout),
                    stderr=output(error.stderr), seconds=monotonic() - started, evidence=None)


class SuiteEvidence:
    """Diagnostic pytest phases, not authority or semantic evidence."""

    def __init__(self):
        self.result = dict(collected=0, passed=0, failed=0, skipped=0, errors=0)

    def pytest_collection_finish(self, session):
        self.result["collected"] = len(session.items)

    def pytest_collectreport(self, report):
        if report.failed:
            self.result["errors"] += 1

    def pytest_internalerror(self, excrepr, excinfo):
        self.result["errors"] += 1

    def pytest_runtest_logreport(self, report):
        if report.when == "call":
            crash = getattr(getattr(getattr(report, "longrepr", None), "reprcrash", None), "message", "")
            # The synthetic concurrency harness uses these explicit wait-failure
            # diagnostics. Fail closed; do not count scheduler failure as a kill.
            if report.failed and any(marker in crash for marker in (
                    "TimeoutError", "BrokenBarrierError", "release missing", "did not reach", "did not attempt")):
                self.result["errors"] += 1
                return
            for key in ("passed", "failed", "skipped"):
                self.result[key] += int(getattr(report, key))
        elif report.failed:
            self.result["errors"] += 1
        elif report.skipped:
            self.result["skipped"] += 1


def pytest_worker(args):
    return ("import pytest, json; from check_mutations import SuiteEvidence; "
            "proof = SuiteEvidence(); "
            f"code = pytest.main({args!r}, plugins=[proof]); "
            "print('PYTEST_RESULT ' + json.dumps(proof.result), flush=True); "
            "raise SystemExit(code)")


def valid_evidence(proof):
    return (type(proof) is dict and set(proof) == {"collected", "passed", "failed", "skipped", "errors"}
            and all(type(value) is int and value >= 0 for value in proof.values())
            and proof["collected"] > 0 and proof["errors"] == 0
            and sum(proof[key] for key in ("passed", "failed", "skipped")) == proof["collected"])


def is_killed(result):
    proof = result.get("evidence")
    return (result["status"] == "completed" and result["exit"] == 1
            and valid_evidence(proof) and proof["failed"] > 0)


def main():
    root = Path(__file__).resolve().parent
    env = {**os.environ, "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
           "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"}
    cases = mutation_cases()
    baseline = run_child([sys.executable, "-B", "-c", pytest_worker(fresh_args())], root, env)
    baseline_passed = (baseline["status"] == "completed" and baseline["exit"] == 0
                       and valid_evidence(baseline["evidence"]) and baseline["evidence"]["failed"] == 0)
    results = []
    if not baseline_passed:
        print(baseline["stdout"] + baseline["stderr"], flush=True)
    for name, module, old, new, target in cases if baseline_passed else []:
        args = fresh_args(target)
        source = (root / f"{module}.py").read_text(encoding="utf-8")
        if source.count(old) != 1:
            raise RuntimeError(f"mutation anchor must occur once: {name}")
        mutated = source.replace(old, new)
        # Replace only the imported module's in-memory code; no mutant file.
        worker = (f"import {module} as m; "
                  f"exec(compile({mutated!r}, m.__file__, 'exec'), m.__dict__); "
                  + pytest_worker(args))
        print(json.dumps({"starting": name, "target": target}), flush=True)
        result = run_child([sys.executable, "-B", "-c", worker], root, env)
        killed = is_killed(result)
        results.append({"mutation": name, "killed": killed, "exit": result["exit"],
                        "status": result["status"], "seconds": result["seconds"],
                        "evidence": result["evidence"]})
        print(json.dumps(results[-1]), flush=True)
        if not killed:
            print(result["stdout"] + result["stderr"], flush=True)
        if result["status"] == "timeout":
            break  # Incomplete, never retry or count a timeout as a kill.
    complete = baseline_passed and len(results) == len(cases) and all(
        item["status"] == "completed" for item in results)
    print("REPORT", flush=True)
    print(json.dumps({"baseline_passed": baseline_passed, "complete": complete,
                      "expected_mutations": len(cases),
                      "baseline": {key: baseline[key] for key in ("status", "exit", "seconds", "evidence")},
                      "results": results}, indent=2))
    return 0 if complete and all(item["killed"] for item in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
