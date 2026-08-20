"""Tests for scripts/generate_acceptance_manifests.py (fail-closed generator).

Covers: invalid commit, missing path, non-blob path, LF-only output bytes,
manifest invariants (counts, exactly-once, zero-output), and --check drift
detection. build_manifests is cached once per module to keep git traffic low.
"""
import hashlib
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import generate_acceptance_manifests as gam

ROOT = Path(__file__).resolve().parents[1]
GIT = ["git", "-C", str(ROOT)]
COMMIT = "51eb92b5e332fd425e241c940ec4c45c243db6ed"


def _git(args):
    r = subprocess.run(GIT + args, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", "replace"))
    return r


@pytest.fixture(scope="module")
def manifests():
    return gam.build_manifests(COMMIT)


def test_resolve_commit_rejects_invalid():
    with pytest.raises(RuntimeError):
        gam.resolve_commit("definitely-not-a-commit")


def test_resolve_commit_accepts_full_commit():
    assert gam.resolve_commit(COMMIT) == COMMIT


def test_blob_info_missing_path_raises():
    with pytest.raises(RuntimeError):
        gam.blob_info("knowledge_base/classic_texts/sanmingtonghui/DOES_NOT_EXIST.json", COMMIT)


def test_blob_info_non_blob_path_raises():
    with pytest.raises(RuntimeError):
        gam.blob_info("knowledge_base/classic_texts/sanmingtonghui", COMMIT)


def test_serialize_is_lf_only(manifests):
    identity, chman = manifests
    for obj in (identity, chman):
        assert b"\r\n" not in gam._serialize(obj), "serialized manifest must be LF-only"


def test_build_manifests_invariants(manifests):
    identity, chman = manifests
    assert identity["counts"]["output_files"] == 8
    assert identity["counts"]["phase8_drift_files"] == 3
    assert identity["counts"]["snapshot_identity"] == 3
    assert identity["counts"]["authoritative_raw_texts_extracted_383"] == 383
    assert identity["counts"]["derived_root_raw_303"] == 303
    assert chman["chapter_count"] == 383
    assert chman["legacy_chapter_count"] == 80
    assert chman["legacy_unique_title_count"] == 80
    assert chman["source_chapter_title_map_count"] == 383
    assert chman["exactly_once_assertion"] == {"rules": 8043, "mcq": 6103, "ok": True}
    assert chman["zero_rule_chapters"] == [25, 56, 72]
    assert chman["zero_mcq_chapters"] == [25, 26, 56, 72, 112]
    for m in (identity, chman):
        g = m["generator"]
        assert g["path"].endswith("generate_acceptance_manifests.py")
        assert len(g["sha256_lf"]) == 64
        assert len(g["blob_oid"]) == 40
        assert g["candidate_commit"] == COMMIT


def test_check_mode_matches_committed(manifests):
    identity, chman = manifests
    for name, obj in zip(gam.OUT_NAMES, (identity, chman)):
        expected = hashlib.sha256(gam._serialize(obj)).hexdigest()
        committed = _git(["show", f"HEAD:docs/superpowers/specs/{name}"]).stdout
        assert hashlib.sha256(committed).hexdigest() == expected, f"{name} drifted from regenerated"


def test_serialize_drift_detects_any_byte_change(manifests):
    identity, _ = manifests
    b = bytearray(gam._serialize(identity))
    base = hashlib.sha256(bytes(b)).hexdigest()
    b[len(b) // 2] ^= 0x01
    assert hashlib.sha256(bytes(b)).hexdigest() != base


def test_cli_check_does_not_modify_manifests():
    """--check must exit 0 and leave both manifest files byte- and mtime-identical."""
    specs = ROOT / "docs/superpowers/specs"
    paths = [specs / n for n in gam.OUT_NAMES]
    before = {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in paths}
    r = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "generate_acceptance_manifests.py"), "--check"],
        capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    after = {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in paths}
    for p in paths:
        assert before[p][0] == after[p][0], f"{p.name} mtime changed by --check"
        assert before[p][1] == after[p][1], f"{p.name} bytes changed by --check"
