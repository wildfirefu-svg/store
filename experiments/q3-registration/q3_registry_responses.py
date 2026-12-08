"""Pure synthetic response checks; no peer authentication or permission.

The supplied bytes are never fetched here. A future trusted transport must
authenticate its peer before calling a consumer. Parsed consistency cannot
prove an honest server, complete dependency closure, lock history or freshness
beyond the caller's revision floor. No event provenance or error fallback.
"""
from __future__ import annotations

from hashlib import sha256

from q3_registry_protocol import (
    canonical, decode_json, integer, keys, object_ref, ordered, parse_mutation,
    parse_query, require, sha, text,
)


def parse_query_response(raw: bytes, request_raw: bytes, repo_id: str) -> dict:
    require(type(repo_id) is str and repo_id.startswith("synthetic:") and
            len(repo_id) > len("synthetic:"), "synthetic repo only")
    request = parse_query(request_raw, repo_id)
    return _response(raw, request, request_raw, request["minimum_revision"])


def parse_mutation_response(raw: bytes, request_raw: bytes, repo_id: str) -> dict:
    require(type(repo_id) is str and repo_id.startswith("synthetic:") and
            len(repo_id) > len("synthetic:"), "synthetic repo only")
    request = parse_mutation(request_raw, repo_id)
    data = decode_json(raw)
    keys(data, ("schema_version", "request_id", "repo_id", "request_sha256",
               "event_revision", "event_sha256", "current"))
    require(canonical(data) == raw, "canonical mutation response bytes")
    require(data["schema_version"] == "1.0", "mutation response version")
    require(data["request_id"] == request["request_id"] and data["repo_id"] == repo_id and
            sha256(request_raw).hexdigest() == data["request_sha256"],
            "mutation response request binding", "IDENTITY_MISMATCH")
    integer(data["event_revision"], 1)
    sha(data["event_sha256"])
    # A successful first commit follows the request's expected revision. Retry
    # preserves this event; current can describe a later revision/generation.
    require(data["event_revision"] == request["expected_revision"] + 1,
            "initial commit revision binding", "IDENTITY_MISMATCH")
    current = _response(canonical(data["current"]), request, request_raw, data["event_revision"])
    require(current["local_state"] != "absent", "successful mutation must have a registered target")
    return data


def _response(raw, request, request_raw, minimum_revision):
    data = decode_json(raw)
    keys(data, ("schema_version", "request_id", "repo_id", "request_sha256", "revision",
               "target", "generation", "local_state", "effective_state", "reasons",
               "dependencies", "allowed_operations", "diagnostic_only"))
    require(canonical(data) == raw, "canonical response bytes")
    require(data["schema_version"] == "1.0", "response version")
    require(data["request_id"] == request["request_id"] and
            data["repo_id"] == request["repo_id"] and data["target"] == request["target"] and
            data["request_sha256"] == sha256(request_raw).hexdigest(),
            "response request binding", "IDENTITY_MISMATCH")
    integer(data["revision"])
    require(data["revision"] >= minimum_revision,
            "response minimum revision", "AUTHORITY_UNAVAILABLE")
    require(data["diagnostic_only"] is True and
            type(data["allowed_operations"]) is list and data["allowed_operations"] == [],
            "diagnostic response only")
    local = data["local_state"]
    require(type(local) is str and local in ("absent", "active", "paused", "revoked"),
            "response local state")
    require(type(data["effective_state"]) is str and
            data["effective_state"] in ("effective", "blocked"), "response effective state")
    causes = ("NOT_REGISTERED", "SELF_PAUSED", "SELF_REVOKED", "DEPENDENCY_PAUSED",
              "DEPENDENCY_REVOKED", "RECONFIRMATION_REQUIRED")

    def reason(value):
        text(value)
        require(value in causes, "response reason")

    ordered(data["reasons"], reason)

    def dependency(value):
        keys(value, ("object", "generation", "local_state", "effective_state"))
        object_ref(value["object"])
        integer(value["generation"], 1)
        require(value["object"] != data["target"], "response self dependency")
        require(type(value["local_state"]) is str and
                value["local_state"] in ("active", "paused", "revoked"), "dependency local state")
        require(type(value["effective_state"]) is str and
                value["effective_state"] in ("effective", "blocked"), "dependency effective state")
        require(value["local_state"] == "active" or value["effective_state"] == "blocked",
                "dependency body must block")

    ordered(data["dependencies"], dependency,
            lambda d: (d["object"]["kind"], d["object"]["sha256"], d["generation"]))
    if local == "absent":
        require(data["generation"] is None and data["reasons"] == ["NOT_REGISTERED"] and
                data["dependencies"] == [], "exact absent response")
    else:
        integer(data["generation"], 1)
        expected = set()
        if local == "paused":
            expected.add("SELF_PAUSED")
        if local == "revoked":
            expected.add("SELF_REVOKED")
        for d in data["dependencies"]:
            if d["local_state"] == "paused":
                expected.add("DEPENDENCY_PAUSED")
            if d["local_state"] == "revoked":
                expected.add("DEPENDENCY_REVOKED")
        # L(X) is deliberately not reconstructed from visible dependency states.
        if "RECONFIRMATION_REQUIRED" in data["reasons"]:
            expected.add("RECONFIRMATION_REQUIRED")
        require(data["reasons"] == sorted(expected), "complete observable reasons")
        require(not any(d["effective_state"] == "blocked" for d in data["dependencies"]) or
                bool(data["reasons"]), "blocked dependency cannot become effective")
    require(data["effective_state"] == ("blocked" if data["reasons"] else "effective"),
            "response reasons/state agreement")
    return data
