from __future__ import annotations

from copy import deepcopy
from hashlib import sha256

import pytest

from q3_registry_protocol import ProtocolError, canonical, decode_json
from q3_registry_reviews import check_review
from test_bindings import fixture as binding_fixture


def digest(raw):
    return sha256(raw).hexdigest()


def fixture():
    s, g, r = binding_fixture()
    r["mcq_id"] = s["items"][0]["object_id"] = "smth_258_mcq_0016"
    g["scope_sha256"] = digest(canonical(s))
    evidence_raw = "前言甲😀乙结尾".encode()
    ref = dict(kind="artifact_text", bytes_sha256=digest(evidence_raw), start=2, end=5)
    r["checks"] = {name: dict(result="pass", rationale="Synthetic rationale", evidence=[deepcopy(ref)])
                   for name in ("answer_declarations", "rule_support", "condition_scope", "interpretation_scope")}
    r["known_issues"][0]["evidence"] = [deepcopy(ref)]
    sr, gr = canonical(s), canonical(g)
    args = dict(scope_raw=sr, scope_sha256=digest(sr), role_raw=gr,
                role_sha256=digest(gr), item_number=1,
                package_sha256=r["evidence_package_sha256"], resolve=lambda locator: evidence_raw)
    return r, args, evidence_raw


def run(r, args):
    raw = canonical(r)
    return check_review(raw, digest(raw), **args)


def test_same_bytes_unicode_slice_and_single_read_per_locator():
    r, args, raw = fixture()
    backing = [raw]
    calls = []
    def resolve(locator):
        calls.append(locator)
        old = backing[0]
        backing[0] = b"replaced"
        return old
    args["resolve"] = resolve
    result = run(r, args)
    assert len(calls) == 1 and backing == [b"replaced"]
    assert len(result.evidence) == 5
    assert all(e.raw == raw and e.excerpt == "甲😀乙" for e in result.evidence)
    assert result.binding.review_raw == canonical(r)
    assert not hasattr(result, "authorized")


@pytest.mark.parametrize("change", [
    lambda r: r["checks"].pop("rule_support"),
    lambda r: r["checks"].update(extra={}),
    lambda r: r["checks"]["rule_support"].update(extra=True),
    lambda r: r["checks"]["rule_support"].update(result="hold"),
    lambda r: r["checks"]["rule_support"].update(result="fail"),
    lambda r: r["checks"]["rule_support"].update(result=True),
    lambda r: r["checks"]["rule_support"].update(rationale=" "),
    lambda r: r["checks"]["rule_support"].update(evidence=[]),
    lambda r: r["known_issues"][0].update(disposition="unresolved"),
    lambda r: r["known_issues"][0].update(disposition="waived"),
    lambda r: r["known_issues"][0].update(rationale=False),
    lambda r: r["known_issues"][0].update(evidence=[]),
    lambda r: r.update(conclusion="hold"),
    lambda r: r.update(conclusion="fail"),
    lambda r: r.update(conclusion=True),
    lambda r: r.update(limitations=[1]),
    lambda r: r.update(limitations=None),
    lambda r: r.update(evidence_package_sha256="f" * 64),
])
def test_structural_and_blocked_paths(change):
    r, args, _ = fixture()
    change(r)
    with pytest.raises(ProtocolError):
        run(r, args)


@pytest.mark.parametrize("field,value", [
    ("start", True), ("start", -1), ("start", 2.0), ("start", "2"),
    ("start", 5), ("end", 100), ("end", 2), ("end", False),
    ("bytes_sha256", "f" * 64), ("kind", "url"), ("path", "extra"),
])
def test_bad_evidence(field, value):
    r, args, _ = fixture()
    r["checks"]["rule_support"]["evidence"][0][field] = value
    with pytest.raises(ProtocolError):
        run(r, args)


@pytest.mark.parametrize("path", ["/root/file", "C:/file", "../file", "x/../file", "x//file", "./file", "x\\file", "x/", "x\x00file"])
def test_git_path_no_escape_or_normalization(path):
    r, args, _ = fixture()
    r["checks"]["rule_support"]["evidence"][0].update(kind="git_text", commit="a" * 40, path=path)
    with pytest.raises(ProtocolError):
        run(r, args)


def test_git_locator_is_exact_and_both_variants_work():
    r, args, raw = fixture()
    r["checks"]["rule_support"]["evidence"][0].update(kind="git_text", commit="a" * 40, path="合成/raw.txt")
    calls = []
    args["resolve"] = lambda locator: calls.append(locator) or raw
    run(r, args)
    assert ("git_text", "a" * 40, "合成/raw.txt", digest(raw)) in calls
    assert len(calls) == 2
    r["checks"]["rule_support"]["evidence"][0]["commit"] = "HEAD"
    with pytest.raises(ProtocolError):
        run(r, args)


@pytest.mark.parametrize("raw", [b"\xff", b"\xef\xbb\xbfabc", bytearray(b"abc")])
def test_invalid_utf8_bom_or_mutable_bytes_even_with_matching_hash(raw):
    r, args, _ = fixture()
    for entry in [*r["checks"].values(), *r["known_issues"]]:
        entry["evidence"][0].update(bytes_sha256=digest(raw), start=0, end=1)
    args["resolve"] = lambda locator: raw
    with pytest.raises(ProtocolError):
        run(r, args)


def test_missing_evidence_is_not_structural_pass():
    r, args, _ = fixture()
    def unavailable(locator):
        raise OSError("synthetic evidence missing")
    args["resolve"] = unavailable
    with pytest.raises(ProtocolError, match="AUTHORITY_UNAVAILABLE"):
        run(r, args)


def test_non_q3_id_rejected_after_identity_binding_still_matches():
    r, args, _ = fixture()
    s, g = decode_json(args["scope_raw"]), decode_json(args["role_raw"])
    r["mcq_id"] = s["items"][0]["object_id"] = "synthetic:outside-Q3"
    args["scope_raw"] = canonical(s)
    args["scope_sha256"] = g["scope_sha256"] = digest(args["scope_raw"])
    args["role_raw"] = canonical(g)
    args["role_sha256"] = digest(args["role_raw"])
    with pytest.raises(ProtocolError, match="Q3 ID"):
        run(r, args)


def test_all_ref_shapes_checked_before_resolver_runs():
    r, args, _ = fixture()
    called = []
    args["resolve"] = lambda locator: called.append(locator) or b""
    r["known_issues"][0]["evidence"][0]["start"] = True
    with pytest.raises(ProtocolError):
        run(r, args)
    assert called == []


def test_full_character_range_including_final_character():
    r, args, raw = fixture()
    r["checks"]["answer_declarations"]["evidence"][0].update(start=0, end=len(raw.decode()))
    assert run(r, args).evidence[0].excerpt == raw.decode()


def test_resolver_cannot_change_the_review_snapshot():
    r, args, raw = fixture()
    before = canonical(r)
    def resolve(locator):
        r["conclusion"] = "fail"
        r["checks"].clear()
        return raw
    args["resolve"] = resolve
    result = run(r, args)
    assert r["conclusion"] == "fail" and r["checks"] == {}
    assert result.binding.review_raw == before and len(result.evidence) == 5
