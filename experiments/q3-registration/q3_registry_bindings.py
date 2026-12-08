"""Identity-only synthetic S binding, NOT a full S validator or authority.

Does not validate evidence, checks, conclusion, HOLD release, A, old/new records,
sources or current role/generation state. No registry integration is provided.
Only AI reviewer projections are supported here; human/user mapping is not inferred.
"""
from __future__ import annotations

from dataclasses import dataclass

from q3_registry_protocol import (
    canonical, decode_json, integer, keys, object_ref, ordered, require, sha, text,
)
from q3_registry_roles import _document, read_scope, read_role


@dataclass(frozen=True)
class ReviewBinding:
    review_raw: bytes
    required_objects: tuple[tuple[str, str], ...]


def bind_review(review_raw, review_sha256, *, scope_raw, scope_sha256,
                role_raw, role_sha256, item_number):
    """Bind a fixed review's identity projection, regardless of semantic verdict.

    Returns only its scope/reviewer direct dependency subset. SourceCheck verifier
    roles and external confirmations must be derived by a later composition layer.
    Never use this subset alone as a complete registration dependency list.
    """
    integer(item_number, 1)
    scope = read_scope(lambda: scope_raw, scope_sha256)
    role = read_role(lambda: role_raw, role_sha256, scope_raw, scope_sha256)
    review = _document(review_raw, review_sha256)
    keys(review, ("schema_version", "record_type", "contract_sha256", "evidence_package_sha256",
                  "candidate_list_sha256", "mcq_id", "mcq_sha256", "source_rule_id",
                  "source_rule_sha256", "reviewer", "checks", "known_issues", "conclusion", "limitations"))
    require(review["schema_version"] == "1.0" and review["record_type"] == "q3_semantic_review",
            "review type/version")
    for name in ("contract_sha256", "evidence_package_sha256", "candidate_list_sha256",
                 "mcq_sha256", "source_rule_sha256"):
        sha(review[name])
    for name in ("mcq_id", "source_rule_id"):
        text(review[name])
    require(review["contract_sha256"] == scope["contract_sha256"] and
            review["candidate_list_sha256"] == scope["candidate_list_sha256"],
            "review scope anchors", "SCOPE_MISMATCH")
    items = [i for i in scope["items"] if i["item_number"] == item_number]
    require(len(items) == 1, "review item missing", "SCOPE_MISMATCH")
    item = items[0]
    require(item["object_kind"] == "mcq" and item["object_id"] == review["mcq_id"] and
            item["object_sha256"] == review["mcq_sha256"], "review mcq binding", "SCOPE_MISMATCH")
    rules = [i for i in item["related_objects"] if i["kind"] == "rule"]
    expected_rule = dict(kind="rule", id=review["source_rule_id"], sha256=review["source_rule_sha256"])
    require(rules == [expected_rule], "review rule binding", "SCOPE_MISMATCH")
    require(type(review["known_issues"]) is list, "issues array")
    issues = []
    for issue in review["known_issues"]:
        keys(issue, ("issue_id", "disposition", "rationale", "evidence"))
        text(issue["issue_id"])
        issues.append(issue["issue_id"])
    require(sorted(issues) == item["issue_ids"], "exact review KI set", "SCOPE_MISMATCH")
    keys(review["reviewer"], ("actor_id", "actor_kind", "role"))
    require(role["role"] == "semantic_reviewer" and role["actor_kind"] == "ai_agent",
            "synthetic AI reviewer profile", "APPROVAL_INVALID")
    expected_reviewer = {k: role[k] for k in ("actor_id", "actor_kind", "role")}
    require(review["reviewer"] == expected_reviewer, "reviewer identity", "APPROVAL_INVALID")
    require(any(a["item_number"] == item_number and a["purposes"] == ["review_semantics"]
                for a in role["assignments"]), "reviewer item assignment", "APPROVAL_INVALID")
    required = tuple(sorted((("task_scope", scope_sha256), ("role_grant", role_sha256))))
    return ReviewBinding(review_raw, required)


def bind_generations(required_objects, selected_raw):
    """Exact structural generation projection, NOT latest/effective-state lookup.

    required_objects is the identity layer's subset, NOT caller-selected permission.
    No generation gets a default; a future transactional snapshot must establish
    that selected generations exist and are effective. No fallback to latest.
    """
    require(type(required_objects) is tuple and bool(required_objects), "required object tuple")
    for pair in required_objects:
        require(type(pair) is tuple and len(pair) == 2, "object pair")
        object_ref(dict(kind=pair[0], sha256=pair[1]))
    require(list(required_objects) == sorted(set(required_objects)), "unique required objects")
    selected = decode_json(selected_raw)
    require(canonical(selected) == selected_raw, "canonical generations")
    def generation(value):
        keys(value, ("object", "generation"))
        object_ref(value["object"])
        integer(value["generation"], 1)
    ordered(selected, generation, lambda x: (x["object"]["kind"], x["object"]["sha256"]))
    actual = tuple((v["object"]["kind"], v["object"]["sha256"]) for v in selected)
    require(actual == required_objects, "exact dependency subset", "SCOPE_MISMATCH")
    return selected_raw
