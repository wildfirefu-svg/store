"""Tests for scripts/generate_acceptance_manifests.py (fail-closed generator).

Covers: invalid commit, missing path, non-blob path, LF-only output bytes,
manifest invariants (counts, exactly-once, zero-output), and --check drift
detection. build_manifests is cached once per module to keep git traffic low.
"""
import hashlib
import json
import subprocess
import sys
import uuid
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
    """--check --freeze-ref must exit 0 and leave both manifest files byte- and
    mtime-identical."""
    specs = ROOT / "docs/superpowers/specs"
    paths = [specs / n for n in gam.OUT_NAMES]
    before = {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in paths}
    r = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "generate_acceptance_manifests.py"),
         "--check", "--freeze-ref", gam.FREEZE_TAG],
        capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    after = {p: (p.stat().st_mtime_ns, p.read_bytes()) for p in paths}
    for p in paths:
        assert before[p][0] == after[p][0], f"{p.name} mtime changed by --check"
        assert before[p][1] == after[p][1], f"{p.name} bytes changed by --check"


# ---- three-object freeze: --freeze-ref negative tests ----
#
# Scratch commits/tags are built with git plumbing (hash-object -w, mktree,
# commit-tree, update-ref) so the working tree and index are never touched.
# Every scratch tag is dropped in a finally block.

SPECS = "docs/superpowers/specs"
RECEIPT_NAME = "2026-08-20-classic-texts-acceptance-freeze.json"
RECEIPT_PATH = f"{SPECS}/{RECEIPT_NAME}"


def _git_bytes(args, input_bytes=None):
    r = subprocess.run(GIT + args, capture_output=True, input=input_bytes)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", "replace"))
    return r.stdout


def _hash_blob(data):
    return _git_bytes(["hash-object", "-w", "--stdin"], input_bytes=data).decode("utf-8").strip()


def _mktree(entries):
    text = "\n".join(f"{m} {t} {s}\t{n}" for m, t, s, n in entries) + "\n"
    return _git_bytes(["mktree"], input_bytes=text.encode("utf-8")).decode("utf-8").strip()


def _ls_tree_entries(base, path):
    """Return [(mode, type, sha, basename)] of the tree at `path`. `path` must
    have a trailing slash (or be '' for the root tree) so git lists the
    directory's contents, not the directory entry itself. core.quotePath is
    disabled so non-ASCII names stay raw UTF-8 (git mktree does not unquote)."""
    args = ["-c", "core.quotePath=false", "ls-tree", base] + ([path] if path else [])
    lines = _git_bytes(args).decode("utf-8").splitlines()
    entries = []
    for line in lines:
        mode, typ, sha, name = line.split(maxsplit=3)
        if path:
            name = name[len(path):]
        entries.append([mode, typ, sha, name])
    return entries


def _rebuild_tree(base, path, child, new_tree):
    entries = _ls_tree_entries(base, path)
    for e in entries:
        if e[3] == child:
            e[2] = new_tree
    return _mktree(entries)


def _scratch_freeze(receipt, manifest_overrides=None, base=None):
    """Create a throwaway commit (child of base/HEAD) whose specs tree carries
    the given receipt dict and optional manifest byte overrides. Returns the
    commit sha. No working-tree/index changes."""
    base = base or _git_bytes(["rev-parse", "HEAD"]).decode("utf-8").strip()
    manifest_overrides = manifest_overrides or {}
    entries = _ls_tree_entries(base, SPECS + "/")
    receipt_bytes = (json.dumps(receipt, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    for e in entries:
        if e[3] == RECEIPT_NAME:
            e[2] = _hash_blob(receipt_bytes)
        elif e[3] in manifest_overrides:
            e[2] = _hash_blob(manifest_overrides[e[3]])
    specs_tree = _mktree(entries)
    sp = _rebuild_tree(base, "docs/superpowers/", "specs", specs_tree)
    docs = _rebuild_tree(base, "docs/", "superpowers", sp)
    root = _rebuild_tree(base, "", "docs", docs)
    return _git_bytes(["commit-tree", root, "-p", base], input_bytes=b"test scratch freeze\n").decode("utf-8").strip()


def _scratch_tag(commit, lightweight=False):
    name = "__test_freeze_" + uuid.uuid4().hex[:8]
    if lightweight:
        _git_bytes(["update-ref", f"refs/tags/{name}", commit])
    else:
        _git_bytes(["tag", "-a", name, commit, "-m", "test scratch freeze"])
    return name


def _drop_tag(name):
    _git_bytes(["update-ref", "-d", f"refs/tags/{name}"])


def _real_receipt():
    head = _git_bytes(["rev-parse", "HEAD"]).decode("utf-8").strip()
    return json.loads(_git_bytes(["show", f"{head}:{RECEIPT_PATH}"]).decode("utf-8"))


def _run_check(*extra):
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "generate_acceptance_manifests.py"),
         "--check", *extra],
        capture_output=True, text=True)


def test_cli_check_requires_freeze_ref():
    """--check without --freeze-ref is forbidden (no HEAD default)."""
    r = _run_check()
    assert r.returncode != 0
    assert "freeze-ref" in r.stdout + r.stderr


def test_cli_check_missing_tag():
    r = _run_check("--freeze-ref", "__definitely_missing_freeze_tag__")
    assert r.returncode != 0


def test_cli_check_rejects_lightweight_tag():
    head = _git_bytes(["rev-parse", "HEAD"]).decode("utf-8").strip()
    name = _scratch_tag(head, lightweight=True)
    try:
        r = _run_check("--freeze-ref", name)
        assert r.returncode != 0
        assert "annotated" in r.stdout + r.stderr
    finally:
        _drop_tag(name)


def test_freeze_tampered_receipt_rejected():
    """A scratch freeze commit whose frozen manifest SHA is modified is rejected."""
    real = _real_receipt()
    tampered = dict(real)
    tampered["manifests"] = dict(real["manifests"])
    sha = real["manifests"][gam.OUT_NAMES[0]]
    tampered["manifests"][gam.OUT_NAMES[0]] = ("0" if sha[0] != "0" else "1") + sha[1:]
    commit = _scratch_freeze(tampered)
    name = _scratch_tag(commit)
    try:
        r = _run_check("--freeze-ref", name)
        assert r.returncode != 0, r.stdout + r.stderr
    finally:
        _drop_tag(name)


def test_freeze_payload_mismatch_rejected():
    """A scratch receipt pointing tooling_payload_commit at a commit without the
    manifests (the candidate commit) is rejected at the committed-manifest layer."""
    real = _real_receipt()
    tampered = dict(real)
    tampered["tooling_payload_commit"] = gam.COMMIT_DEFAULT  # no manifests there
    commit = _scratch_freeze(tampered)
    name = _scratch_tag(commit)
    try:
        r = _run_check("--freeze-ref", name)
        assert r.returncode != 0, r.stdout + r.stderr
    finally:
        _drop_tag(name)


def test_freeze_generator_blob_mismatch_rejected():
    """A scratch receipt whose generator.blob_oid differs from the running script
    is rejected even though the manifest layers match."""
    real = _real_receipt()
    tampered = dict(real)
    tampered["generator"] = dict(real["generator"])
    tampered["generator"]["blob_oid"] = "0" * 40
    commit = _scratch_freeze(tampered)
    name = _scratch_tag(commit)
    try:
        r = _run_check("--freeze-ref", name)
        assert r.returncode != 0, r.stdout + r.stderr
    finally:
        _drop_tag(name)


def test_freeze_simultaneous_tamper_rejected():
    """generator-record + committed manifests + receipt all tampered at a scratch
    re-freeze commit: the scratch freeze is rejected (real tag stays authoritative)."""
    head = _git_bytes(["rev-parse", "HEAD"]).decode("utf-8").strip()
    real = _real_receipt()
    name0 = gam.OUT_NAMES[0]
    orig = _git_bytes(["show", f"{head}:{SPECS}/{name0}"])
    flipped = bytearray(orig)
    flipped[10] ^= 0x01
    tampered_manifest = bytes(flipped)
    tampered = dict(real)
    tampered["manifests"] = dict(real["manifests"])
    tampered["manifests"][name0] = hashlib.sha256(tampered_manifest).hexdigest()
    tampered["generator"] = dict(real["generator"])
    tampered["generator"]["blob_oid"] = "1" * 40
    commit = _scratch_freeze(tampered, manifest_overrides={name0: tampered_manifest})
    name = _scratch_tag(commit)
    try:
        r = _run_check("--freeze-ref", name)
        assert r.returncode != 0, r.stdout + r.stderr
    finally:
        _drop_tag(name)


def test_check_ignores_tampered_head_receipt():
    """P0-2 regression: a self-consistent re-freeze attempt (tampered receipt in
    a child-of-HEAD commit) must NOT change the verdict for the real freeze tag:
    --check --freeze-ref CLASSIC_ACCEPTANCE_FREEZE_V1 still passes, while the
    tampered ref itself is rejected."""
    real = _real_receipt()
    tampered = dict(real)
    tampered["manifests"] = dict(real["manifests"])
    tampered["manifests"][gam.OUT_NAMES[0]] = "0" * 64
    commit = _scratch_freeze(tampered)  # child of HEAD, receipt tampered
    r = _run_check("--freeze-ref", gam.FREEZE_TAG)
    assert r.returncode == 0, r.stdout + r.stderr
    name = _scratch_tag(commit)
    try:
        r2 = _run_check("--freeze-ref", name)
        assert r2.returncode != 0, r2.stdout + r2.stderr
    finally:
        _drop_tag(name)
