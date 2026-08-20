"""Tests for scripts/generate_acceptance_manifests.py (fail-closed generator).

Covers: invalid commit, missing path, non-blob path, LF-only output bytes,
manifest invariants (counts, exactly-once, zero-output), and --check drift
detection.
"""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import generate_acceptance_manifests as gam

ROOT = Path(__file__).resolve().parents[1]
GIT = ["git", "-C", str(ROOT)]
COMMIT = "51eb92b5e332fd425e241c940ec4c45c243db6ed"
BOOK = "knowledge_base/classic_texts/sanmingtonghui"


def _git(args, *, check=True):
    r = subprocess.run(GIT + args, capture_output=True, check=check)
    if check and r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", "replace"))
    return r


def test_resolve_commit_rejects_invalid():
    with pytest.raises(RuntimeError):
        gam.resolve_commit("definitely-not-a-commit")


def test_resolve_commit_accepts_full_commit():
    assert gam.resolve_commit(COMMIT) == COMMIT


def test_blob_info_missing_path_raises():
    with pytest.raises(RuntimeError):
        gam.blob_info("knowledge_base/classic_texts/sanmingtonghui/DOES_NOT_EXIST.json", COMMIT)


def test_blob_info_non_blob_path_raises():
    # a tree path (directory) is not a blob -> must fail
    with pytest.raises(RuntimeError):
        gam.blob_info("knowledge_base/classic_texts/sanmingtonghui", COMMIT)


def test_serialize_is_lf_only():
    identity, chman = gam.build_manifests(COMMIT)
    for obj in (identity, chman):
        b = gam._serialize(obj)
        assert b"\r\n" not in b, "serialized manifest must be LF-only"


def test_build_manifests_invariants():
    identity, chman = gam.build_manifests(COMMIT)
    # exact counts
    assert identity["counts"]["output_files"] == 8
    assert identity["counts"]["phase8_drift_files"] == 3
    assert identity["counts"]["snapshot_identity"] == 3
    assert identity["counts"]["authoritative_raw_texts_extracted_383"] == 383
    assert identity["counts"]["derived_root_raw_303"] == 303
    assert chman["chapter_count"] == 383
    assert chman["legacy_chapter_count"] == 80
    assert chman["legacy_unique_title_count"] == 80
    assert chman["source_chapter_title_map_count"] == 383
    # exactly-once
    assert chman["exactly_once_assertion"] == {"rules": 8043, "mcq": 6103, "ok": True}
    assert chman["zero_rule_chapters"] == [25, 56, 72]
    assert chman["zero_mcq_chapters"] == [25, 26, 56, 72, 112]
    # generator identity fields present
    for m in (identity, chman):
        g = m["generator"]
        assert g["path"].endswith("generate_acceptance_manifests.py")
        assert len(g["sha256_lf"]) == 64
        assert len(g["blob_oid"]) == 40
        assert g["candidate_commit"] == COMMIT


def test_check_mode_matches_committed():
    # --check must exit 0 when committed manifests match the regenerated LF bytes
    identity, chman = gam.build_manifests(COMMIT)
    for name, obj in zip(gam.OUT_NAMES, (identity, chman)):
        expected = hashlib.sha256(gam._serialize(obj)).hexdigest()
        committed = _git(["show", f"HEAD:docs/superpowers/specs/{name}"]).stdout
        assert hashlib.sha256(committed).hexdigest() == expected, f"{name} drifted from regenerated"


def test_serialize_drift_detects_any_byte_change():
    # a one-byte change in the serialized manifest must change the SHA (drift is detectable)
    identity, _ = gam.build_manifests(COMMIT)
    b = bytearray(gam._serialize(identity))
    base = hashlib.sha256(bytes(b)).hexdigest()
    b[len(b) // 2] ^= 0x01
    assert hashlib.sha256(bytes(b)).hexdigest() != base
