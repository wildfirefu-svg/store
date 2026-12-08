"""Synthetic mechanical S checks; neither semantic endorsement nor permission.

Only the AI reviewer profile supported by bind_review is accepted. The injected
resolver is a synthetic immutable-object source, not a Git/path implementation.
Commit existence, protected-root/symlink confinement and approved artifact access
remain adapter obligations. No real evidence is opened and no S/A/V is written.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import re

from q3_registry_bindings import ReviewBinding, bind_review
from q3_registry_protocol import ProtocolError, decode_json, integer, keys, require, sha, text


@dataclass(frozen=True)
class EvidenceSlice:
    locator: tuple[str, ...]
    raw: bytes
    start: int
    end: int
    excerpt: str


@dataclass(frozen=True)
class MechanicalReview:
    binding: ReviewBinding
    evidence: tuple[EvidenceSlice, ...]


def _locator(ref):
    require(type(ref) is dict, "evidence object")
    kind = ref.get("kind")
    require(type(kind) is str and kind in ("git_text", "artifact_text"), "evidence kind")
    fields = ("kind", "bytes_sha256", "start", "end")
    keys(ref, fields + (("commit", "path") if kind == "git_text" else ()))
    sha(ref["bytes_sha256"])
    integer(ref["start"])
    integer(ref["end"], 1)
    if kind == "artifact_text":
        return kind, ref["bytes_sha256"]
    commit, path = ref["commit"], ref["path"]
    require(type(commit) is str and re.fullmatch("[0-9a-f]{40}", commit) is not None,
            "full commit OID")
    text(path)
    require(not any(c in path for c in (":", "\\", "\x00")) and
            all(part not in ("", ".", "..") for part in path.split("/")), "relative POSIX path")
    return kind, commit, path, ref["bytes_sha256"]


def check_review(review_raw, review_sha256, *, scope_raw, scope_sha256, role_raw,
                 role_sha256, item_number, package_sha256, resolve):
    """Require declared pass/resolved and check all evidence bytes and slices.

    This does not verify that a rationale follows from its excerpt, that all
    limitations are honestly disclosed, or that HOLD/roles are currently cleared.
    Result deliberately has no approved/effective/permission field.
    """
    binding = bind_review(review_raw, review_sha256, scope_raw=scope_raw,
                          scope_sha256=scope_sha256, role_raw=role_raw,
                          role_sha256=role_sha256, item_number=item_number)
    review = decode_json(binding.review_raw)
    require(review["mcq_id"] in ("smth_160_mcq_0005", "smth_258_mcq_0016", "smth_302_mcq_0006"),
            "Q3 ID")
    sha(package_sha256)
    require(review["evidence_package_sha256"] == package_sha256, "review package", "IDENTITY_MISMATCH")
    require(review["conclusion"] == "pass", "review conclusion blocked", "REVIEW_BLOCKED")
    require(type(review["limitations"]) is list, "limitations array")
    for limitation in review["limitations"]:
        require(type(limitation) is str, "limitation string")
    checks = review["checks"]
    keys(checks, ("answer_declarations", "rule_support", "condition_scope", "interpretation_scope"))
    entries = []
    for name in ("answer_declarations", "rule_support", "condition_scope", "interpretation_scope"):
        check = checks[name]
        keys(check, ("result", "rationale", "evidence"))
        require(check["result"] == "pass", "check result blocked", "REVIEW_BLOCKED")
        entries.append(check)
    for issue in review["known_issues"]:
        require(issue["disposition"] == "resolved", "issue unresolved", "REVIEW_BLOCKED")
        entries.append(issue)
    # Validate every ref before callbacks. Never hand a mutable ref to a resolver.
    selected = []
    for entry in entries:
        text(entry["rationale"])
        refs = entry["evidence"]
        require(type(refs) is list and bool(refs), "nonempty evidence array")
        for ref in refs:
            selected.append((_locator(ref), ref["start"], ref["end"]))
    cache, slices = {}, []
    for locator, start, end in selected:
        if locator not in cache:
            try:
                raw = resolve(locator)
            except (OSError, LookupError) as error:
                raise ProtocolError("AUTHORITY_UNAVAILABLE", "evidence unavailable") from error
            require(type(raw) is bytes, "immutable evidence bytes")
            require(sha256(raw).hexdigest() == locator[-1], "evidence hash", "IDENTITY_MISMATCH")
            require(not raw.startswith(b"\xef\xbb\xbf"), "evidence BOM")
            try:
                decoded = raw.decode("utf-8", errors="strict")
            except UnicodeError as error:
                raise ProtocolError("FORMAT_INVALID", "evidence UTF-8") from error
            cache[locator] = raw, decoded
        raw, decoded = cache[locator]
        require(0 <= start < end <= len(decoded), "evidence bounds")
        slices.append(EvidenceSlice(locator, raw, start, end, decoded[start:end]))
    return MechanicalReview(binding, tuple(slices))
