"""Synthetic, in-memory state model. NOT a deployable authority.

The injected SyntheticDecision oracle replaces (does not implement) external
source, role, object and dependency derivation checks. No A/S files, database,
socket, bootstrap, recovery or production consumer is exposed by this module.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, field
from hashlib import sha256
from threading import RLock
from typing import Callable

from q3_registry_protocol import (
    canonical, parse_mutation, parse_query, recovery_invalidations, require,
)


@dataclass(frozen=True)
class SyntheticDecision:
    request_sha256: str
    observed_revision: int
    check_sha256s: tuple[str, ...]


@dataclass
class _Node:
    local: str = "active"
    deps: tuple = ()
    locks: set[int] = field(default_factory=set)
    pause: int | None = None
    revoke: int | None = None


def _key(obj):
    return obj["kind"], obj["sha256"]


def _object(key):
    return {"kind": key[0], "sha256": key[1]}


def _deps(request):
    return tuple((_key(item["object"]), item["generation"]) for item in request["dependencies"])


def _closure(nodes, refs):
    found, visiting = set(), set()

    def visit(ref):
        require(ref not in visiting, "dependency cycle", "RECOVERY_REQUIRED")
        if ref in found:
            return
        require(ref in nodes, "unresolvable generation", "RECOVERY_REQUIRED")
        visiting.add(ref)
        for child in nodes[ref].deps:
            visit(child)
        visiting.remove(ref)
        found.add(ref)

    for ref in refs:
        visit(ref)
    return found


def _reasons(nodes, ref):
    node = nodes[ref]
    dependencies = _closure(nodes, node.deps)
    reasons = set()
    if node.local == "paused":
        reasons.add("SELF_PAUSED")
    if node.local == "revoked":
        reasons.add("SELF_REVOKED")
    if any(nodes[d].local == "paused" for d in dependencies):
        reasons.add("DEPENDENCY_PAUSED")
    if any(nodes[d].local == "revoked" for d in dependencies):
        reasons.add("DEPENDENCY_REVOKED")
    if node.locks:
        reasons.add("RECONFIRMATION_REQUIRED")
    return sorted(reasons)


class SyntheticRegistry:
    def __init__(self, repo_id: str, decision_oracle: Callable[[dict], SyntheticDecision | None]):
        require(type(repo_id) is str and repo_id.startswith("synthetic:") and
                len(repo_id) > len("synthetic:"), "synthetic repo only")
        self.repo_id = repo_id
        self._oracle = decision_oracle
        self._mutex = RLock()
        self._revision = 0
        self._nodes = {}
        self._current = {}
        self._events = []
        self._requests = {}

    @property
    def revision(self):
        with self._mutex:
            return self._revision

    def snapshot(self):
        with self._mutex:
            return deepcopy({"revision": self._revision, "events": self._events,
                "nodes": [{"object": _object(key), "generation": generation,
                           "local_state": node.local, "locks": sorted(node.locks),
                           "pause": node.pause, "revoke": node.revoke,
                           "dependencies": [{"object": _object(d), "generation": g}
                                            for d, g in node.deps]}
                          for (key, generation), node in sorted(self._nodes.items())],
                "current": self._current, "requests": self._requests})

    def _response(self, request, digest):
        key = _key(request["target"])
        generation = self._current.get(key)
        if generation is None:
            local, reasons, dependencies = "absent", ["NOT_REGISTERED"], []
        else:
            ref = (key, generation)
            require(ref in self._nodes, "current generation missing", "RECOVERY_REQUIRED")
            node = self._nodes[ref]
            local, reasons = node.local, _reasons(self._nodes, ref)
            dependencies = []
            for d, g in sorted(_closure(self._nodes, node.deps)):
                dependencies.append({"object": _object(d), "generation": g,
                    "local_state": self._nodes[(d, g)].local,
                    "effective_state": "blocked" if _reasons(self._nodes, (d, g)) else "effective"})
        return {"schema_version": "1.0", "request_id": request["request_id"],
                "repo_id": self.repo_id, "request_sha256": digest, "revision": self._revision,
                "target": deepcopy(request["target"]), "generation": generation,
                "local_state": local, "effective_state": "blocked" if reasons else "effective",
                "reasons": reasons, "dependencies": dependencies,
                "allowed_operations": [], "diagnostic_only": True}

    def query(self, raw: bytes):
        request = parse_query(raw, self.repo_id)
        with self._mutex:
            require(request["minimum_revision"] <= self._revision, "minimum revision unavailable",
                    "AUTHORITY_UNAVAILABLE")
            return self._response(request, sha256(raw).hexdigest())

    def _result(self, request, digest, event_revision, event_hash):
        return {"schema_version": "1.0", "request_id": request["request_id"],
                "repo_id": self.repo_id, "request_sha256": digest,
                "event_revision": event_revision, "event_sha256": event_hash,
                "current": self._response(request, digest)}

    def apply(self, raw: bytes):
        request = parse_mutation(raw, self.repo_id)
        digest = sha256(raw).hexdigest()
        with self._mutex:
            prior = self._requests.get(request["request_id"])
            if prior is not None:
                require(prior[0] == digest, "request id reused", "REQUEST_ID_CONFLICT")
                return self._result(request, digest, prior[1], prior[2])
            require(request["expected_revision"] == self._revision, "stale revision", "REVISION_CONFLICT")
            key, gen = _key(request["target"]), request["generation"]
            ref = key, gen
            action = request["action"]
            node = self._nodes.get(ref)
            current_gen = self._current.get(key)
            restoring = action in ("REINSTATE", "REAUTHORIZE")
            if action == "REGISTER":
                require(current_gen is None, "already registered", "STATE_TRANSITION_INVALID")
            else:
                require(current_gen == gen and node is not None, "current generation required",
                        "STATE_TRANSITION_INVALID")
                allowed = ((action == "PAUSE" and node.local == "active") or
                           (action == "REVOKE" and node.local in ("active", "paused")) or
                           (action == "REINSTATE" and (node.local == "paused" or
                                                      (node.local == "active" and bool(node.locks)))) or
                           (action == "REAUTHORIZE" and node.local == "revoked"))
                require(allowed, "illegal transition", "STATE_TRANSITION_INVALID")
            needed = []
            if restoring:
                self_event = node.pause if node.local == "paused" else node.revoke
                needed = recovery_invalidations(node.local, self_event, sorted(node.locks),
                                                request["invalidations"])

            decision = self._oracle(deepcopy(request))
            require(type(decision) is SyntheticDecision and decision.request_sha256 == digest and
                    decision.check_sha256s == tuple(request["decision_checks"]),
                    "missing or misbound synthetic decision", "APPROVAL_INVALID")
            require(type(decision.observed_revision) is int and
                    0 <= decision.observed_revision <= self._revision,
                    "synthetic decision order", "APPROVAL_INVALID")
            if restoring:
                require(decision.observed_revision >= max(needed), "new decision required", "DECISION_NOT_FRESH")

            dependencies = _deps(request)
            # A synthetic oracle supplies initial dependency requirements; on
            # restoration only generations may be rebound, never drop objects.
            if node is not None:
                if restoring:
                    require({d for d, _ in dependencies} == {d for d, _ in node.deps},
                            "dependency objects changed", "SCOPE_MISMATCH")
                else:
                    require(dependencies == node.deps, "dependencies changed", "SCOPE_MISMATCH")
            require(key not in {d for d, _ in dependencies}, "self dependency", "SCOPE_MISMATCH")
            closure = _closure(self._nodes, dependencies)
            require(key not in {d for d, _ in closure}, "dependency cycle", "SCOPE_MISMATCH")
            if restoring or action == "REGISTER":
                require(all(not _reasons(self._nodes, d) for d in closure),
                        "dependencies blocked", "REVIEW_BLOCKED")

            # No mutation to live state until every guard and transition succeeds.
            nodes, current = deepcopy(self._nodes), dict(self._current)
            revision = self._revision + 1
            if action == "REGISTER":
                nodes[ref] = _Node(deps=dependencies)
                current[key] = gen
            elif action == "REAUTHORIZE":
                current[key] = gen + 1
                nodes[(key, gen + 1)] = _Node(deps=dependencies)
            elif action == "REINSTATE":
                nodes[ref].local = "active"
                nodes[ref].pause = None
                nodes[ref].locks.clear()
                nodes[ref].deps = dependencies
            else:
                nodes[ref].local = "paused" if action == "PAUSE" else "revoked"
                if action == "PAUSE":
                    nodes[ref].pause = revision
                else:
                    nodes[ref].revoke = revision
                    nodes[ref].pause = None
                for other, generation in current.items():
                    other_ref = other, generation
                    if other_ref != ref and ref in _closure(nodes, nodes[other_ref].deps):
                        nodes[other_ref].locks.add(revision)
            previous = sha256(canonical(self._events[-1])).hexdigest() if self._events else None
            event = {"schema_version": "1.0", "record_type": "q3_registry_event",
                     "repo_id": self.repo_id, "revision": revision,
                     "previous_event_sha256": previous, "request_sha256": digest,
                     "administrator_principal": "synthetic:administrator", "request": request}
            event_hash = sha256(canonical(event)).hexdigest()
            self._nodes, self._current, self._revision = nodes, current, revision
            self._events.append(event)
            self._requests[request["request_id"]] = digest, revision, event_hash
            return self._result(request, digest, revision, event_hash)
