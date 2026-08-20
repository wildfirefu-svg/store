"""Generate the candidate-acceptance identity + chapter manifests from a frozen
candidate commit. Committed so the manifests are independently reproducible.

Usage:
    python scripts/generate_acceptance_manifests.py [candidate_commit] [--check]

Modes:
  (default)  Write both manifests to docs/superpowers/specs/ with LF line
             endings (newline="\\n"); print the LF-canonical SHA-256 of each.
  --check    Generate in memory only (no writes); compare each manifest's LF
             canonical SHA-256 against the committed version (git show HEAD:path).
             Exit 0 if identical, non-zero on any drift.

All Git reads are fail-closed: check=True everywhere, commit must resolve to a
full 40-char commit, every path must be a blob, fixed counts must match exactly,
and integrity failures raise (never a silent empty record).
"""
import hashlib
import json
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GIT = ["git", "-C", str(ROOT)]
BOOK = "knowledge_base/classic_texts/sanmingtonghui"
SNAP_SHA = "b4e9be580dbecd3e233d3adbe163299f06c6ca5174309dc83e8f14433796aaa2"
SNAP = f"{BOOK}/formal/source_snapshots/{SNAP_SHA}"
ALGO_VERSION = "1.2"
COMMIT_DEFAULT = "51eb92b5e332fd425e241c940ec4c45c243db6ed"
EXPECTED_COUNTS = {
    "output_files": 8,
    "phase8_drift_files": 3,
    "snapshot_identity": 3,
    "authoritative_raw_texts_extracted_383": 383,
    "derived_root_raw_303": 303,
    "chapters": 383,
    "rules": 8043,
    "mcq": 6103,
    "legacy_chapters": 80,
    "legacy_unique_titles": 80,
    "title_map": 383,
}
OUT_NAMES = [
    "2026-08-20-classic-texts-candidate-identity-manifest.json",
    "2026-08-20-classic-texts-chapter-identity-manifest.json",
]
FREEZE_RECEIPT = "docs/superpowers/specs/2026-08-20-classic-texts-acceptance-freeze.json"


def _git(args, *, check=True, input_bytes=None):
    r = subprocess.run(GIT + args, capture_output=True, input=input_bytes)
    if check and r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {r.stderr.decode('utf-8', 'replace')[:300]}")
    return r


def resolve_commit(commit):
    r = _git(["rev-parse", "--verify", f"{commit}^{{commit}}"])
    full = r.stdout.decode("utf-8").strip()
    if not re.fullmatch(r"[0-9a-f]{40}", full):
        raise RuntimeError(f"commit {commit!r} does not resolve to a 40-char commit")
    return full


def git_show(rel, commit):
    r = _git(["show", f"{commit}:{rel}"])
    return r.stdout  # LF bytes of the blob at candidate commit


def assert_blob(rel, commit):
    r = _git(["cat-file", "-t", f"{commit}:{rel}"])
    if r.stdout.decode("utf-8").strip() != "blob":
        raise RuntimeError(f"path is not a blob: {rel}")


def blob_oid(rel, commit):
    r = _git(["rev-parse", "--verify", f"{commit}:{rel}"])
    oid = r.stdout.decode("utf-8").strip()
    if not re.fullmatch(r"[0-9a-f]{40}", oid):
        raise RuntimeError(f"path did not yield a 40-char blob oid: {rel}")
    return oid


def blob_info(rel, commit):
    assert_blob(rel, commit)
    b = git_show(rel, commit)
    return {
        "path": rel,
        "candidate_commit": commit,
        "blob_oid": blob_oid(rel, commit),
        "sha256_lf": hashlib.sha256(b).hexdigest(),
        "size_bytes": len(b),
    }


def script_sha256():
    data = Path(__file__).resolve().read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def script_blob_oid():
    lf = Path(__file__).resolve().read_bytes().replace(b"\r\n", b"\n")
    r = _git(["hash-object", "--stdin"], input_bytes=lf)
    return r.stdout.decode("utf-8").strip()


def require(cond, msg):
    if not cond:
        raise RuntimeError(msg)


def build_manifests(commit):
    commit = resolve_commit(commit)
    outputs = [
        f"{BOOK}/all_rules.json",
        f"{BOOK}/all_mcq.jsonl",
        f"{BOOK.replace('sanmingtonghui', 'qiongtongbaojian')}/all_rules.json",
        f"{BOOK.replace('sanmingtonghui', 'qiongtongbaojian')}/all_mcq.jsonl",
        f"{BOOK.replace('sanmingtonghui', 'ditiansui')}/all_rules.json",
        f"{BOOK.replace('sanmingtonghui', 'ditiansui')}/all_mcq.jsonl",
        f"{BOOK.replace('sanmingtonghui', 'zipingzhenquan')}/all_rules.json",
        f"{BOOK.replace('sanmingtonghui', 'zipingzhenquan')}/all_mcq.jsonl",
    ]
    drift = [
        f"{BOOK.replace('sanmingtonghui', 'qiongtongbaojian')}/all_rules.json",
        f"{BOOK.replace('sanmingtonghui', 'qiongtongbaojian')}/quarantine_rules.jsonl",
        f"{BOOK}/all_rules.json",
    ]
    snap_ids = [
        f"{BOOK}/formal/active_source_snapshot.json",
        f"{SNAP}/source_manifest.json",
        f"{SNAP}/RESPONSE_ARCHIVE_POINTER.json",
    ]
    tree = _git(["ls-tree", "-r", "--name-only", commit, BOOK + "/"]).stdout.decode("utf-8").splitlines()
    root_raw = [t for t in tree if t.startswith(BOOK + "/raw_") and t.split("/")[-1].startswith("raw_") and t.endswith(".txt")]
    extracted = [t for t in tree if t.startswith(SNAP + "/extracted/") and t.endswith(".txt")]
    require(len(root_raw) == EXPECTED_COUNTS["derived_root_raw_303"], f"root_raw count {len(root_raw)} != {EXPECTED_COUNTS['derived_root_raw_303']}")
    require(len(extracted) == EXPECTED_COUNTS["authoritative_raw_texts_extracted_383"], f"extracted count {len(extracted)} != {EXPECTED_COUNTS['authoritative_raw_texts_extracted_383']}")

    gen = {"path": "scripts/generate_acceptance_manifests.py", "sha256_lf": script_sha256(), "blob_oid": script_blob_oid(), "algorithm_version": ALGO_VERSION, "candidate_commit": commit}
    identity = {
        "schema_version": "1.0",
        "candidate_commit": commit,
        "algorithm_version": ALGO_VERSION,
        "generator": gen,
        "generated_at": "2026-08-20",
        "identity_domain": "LF bytes at candidate commit (git show). Worktree CRLF SHAs are NOT identity.",
        "groups": {
            "output_files": [blob_info(p, commit) for p in outputs],
            "phase8_drift_files": [blob_info(p, commit) for p in drift],
            "snapshot_identity": [blob_info(p, commit) for p in snap_ids],
            "authoritative_raw_texts_extracted_383": [blob_info(p, commit) for p in sorted(extracted)],
        },
        "derived_root_raw_303": [blob_info(p, commit) for p in sorted(root_raw)],
        "counts": {
            "output_files": len(outputs),
            "phase8_drift_files": len(drift),
            "snapshot_identity": len(snap_ids),
            "authoritative_raw_texts_extracted_383": len(extracted),
            "derived_root_raw_303": len(root_raw),
        },
        "note": "Authoritative review source = formal snapshot extracted/raw_NNN.txt (383). Root-dir numeric raw_081..383.txt (303) are DERIVED copies. provenance.raw_text_shas has basename-only keys and cannot disambiguate the two path sets; it is NOT used to verify 686 paths.",
    }

    # ---- chapter identity ----
    rules = json.loads(git_show(f"{BOOK}/all_rules.json", commit).decode("utf-8"))
    mcq_lines = git_show(f"{BOOK}/all_mcq.jsonl", commit).decode("utf-8").splitlines()
    mcqs = [json.loads(l) for l in mcq_lines if l.strip()]
    man = json.loads(git_show(f"{SNAP}/source_manifest.json", commit).decode("utf-8"))
    title_to_index = {c["title"]: c["chapter_index"] for c in man["chapters"] if c.get("title")}
    require(len(title_to_index) == EXPECTED_COUNTS["title_map"], f"title_map {len(title_to_index)} != {EXPECTED_COUNTS['title_map']}")
    # NOTE: legacy rule titles are resolved via title_to_index (manifest titles).
    # The candidate commit has NO legacy-named raw files (raw_0NN_卷X_title.txt are
    # worktree-only materialization, not committed), so no raw-file cross-check exists.

    def ch_of_rule(r):
        sc = str(r.get("source_chapter", "")).strip()
        return int(sc) if sc.isdigit() else title_to_index.get(sc)

    rule_ch = {r["id"]: ch_of_rule(r) for r in rules}
    bad = [rid for rid, c in rule_ch.items() if c is None]
    require(not bad, f"unmapped rules: {bad[:10]}")
    rule_by_ch = defaultdict(list)
    for r in rules:
        rule_by_ch[rule_ch[r["id"]]].append(r["id"])
    mcq_by_ch = defaultdict(list)
    for m in mcqs:
        c = rule_ch.get(m.get("source_rule_id"))
        require(c is not None, f"unmapped mcq: {m.get('id')}")
        mcq_by_ch[c].append(m["id"])

    ext_idx = {}
    for e in extracted:
        m = re.search(r"raw_(\d{3})\.txt$", e)
        require(m, f"extracted path lacks raw_NNN.txt: {e}")
        ext_idx[int(m.group(1))] = e

    chapters = []
    for c in man["chapters"]:
        ci = c["chapter_index"]
        chapters.append({
            "chapter_index": ci,
            "title": c.get("title"),
            "is_legacy": ci <= 80,
            "raw_source_path": ext_idx.get(ci),
            "rule_ids": sorted(rule_by_ch.get(ci, [])),
            "mcq_ids": sorted(mcq_by_ch.get(ci, [])),
            "rule_count": len(rule_by_ch.get(ci, [])),
            "mcq_count": len(mcq_by_ch.get(ci, [])),
            "zero_rule": ci not in rule_by_ch,
            "zero_mcq": ci not in mcq_by_ch,
        })
    require(len(chapters) == EXPECTED_COUNTS["chapters"], f"chapters {len(chapters)} != {EXPECTED_COUNTS['chapters']}")
    require(ext_idx.keys() == set(range(1, 384)), "extracted raw indices must cover 1..383 exactly once")
    all_rules = [i for ch in chapters for i in ch["rule_ids"]]
    all_mcqs = [i for ch in chapters for i in ch["mcq_ids"]]
    require(len(all_rules) == len(set(all_rules)) == len(rules), f"rules exactly-once violated: {len(all_rules)}/{len(set(all_rules))}/{len(rules)}")
    require(len(all_mcqs) == len(set(all_mcqs)) == len(mcqs), f"mcq exactly-once violated: {len(all_mcqs)}/{len(set(all_mcqs))}/{len(mcqs)}")
    legacy_ch = [c for c in chapters if c["is_legacy"]]
    legacy_unique_titles = {c["title"] for c in legacy_ch if c.get("title")}
    require(len(legacy_ch) == EXPECTED_COUNTS["legacy_chapters"], f"legacy chapters {len(legacy_ch)} != {EXPECTED_COUNTS['legacy_chapters']}")
    require(len(legacy_unique_titles) == EXPECTED_COUNTS["legacy_unique_titles"], f"legacy titles {len(legacy_unique_titles)} != {EXPECTED_COUNTS['legacy_unique_titles']}")

    chman = {
        "schema_version": "1.0",
        "candidate_commit": commit,
        "algorithm_version": ALGO_VERSION,
        "generator": gen,
        "caliber": "source_chapter (NOT G7; G7 compares chapter_list vs progress.done)",
        "chapter_count": len(chapters),
        "legacy_chapter_count": len(legacy_ch),
        "legacy_unique_title_count": len(legacy_unique_titles),
        "source_chapter_title_to_index": {k: v for k, v in sorted(title_to_index.items())},
        "source_chapter_title_map_count": len(title_to_index),
        "exactly_once_assertion": {"rules": len(all_rules), "mcq": len(all_mcqs), "ok": True},
        "zero_rule_chapters": sorted(ci for ci in range(1, 384) if ci not in rule_by_ch),
        "zero_mcq_chapters": sorted(ci for ci in range(1, 384) if ci not in mcq_by_ch),
        "chapters": chapters,
    }
    return identity, chman


def _serialize(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def main():
    args = [a for a in sys.argv[1:] if a != "--check"]
    check = "--check" in sys.argv[1:]
    commit = args[0] if args else COMMIT_DEFAULT
    identity, chman = build_manifests(commit)
    blobs = [_serialize(identity), _serialize(chman)]
    shas = [hashlib.sha256(b).hexdigest() for b in blobs]
    if check:
        # Three-layer verification against the frozen acceptance receipt:
        #   1) regenerated bytes
        #   2) committed bytes at HEAD (tooling commit)
        #   3) frozen expected SHA-256 constants in the machine-readable freeze receipt
        # plus HEAD == freeze.tooling_commit. Any mismatch -> non-zero exit.
        freeze = json.loads(_git(["show", f"HEAD:{FREEZE_RECEIPT}"]).stdout.decode("utf-8"))
        head = subprocess.run(GIT + ["rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        ok = True
        tc = freeze.get("tooling_commit")
        if not tc or not re.fullmatch(r"[0-9a-f]{40}", tc):
            print("freeze receipt missing/invalid tooling_commit")
            ok = False
        else:
            # tooling_commit must be an ancestor-or-equal of HEAD (the frozen tooling
            # context is present); a later freeze-receipt commit is allowed.
            anc = subprocess.run(GIT + ["merge-base", "--is-ancestor", tc, head], capture_output=True)
            if anc.returncode != 0:
                print(f"HEAD is not a descendant of tooling_commit {tc[:12]}")
                ok = False
        if COMMIT_DEFAULT != freeze.get("candidate_commit"):
            print("candidate commit mismatch vs freeze")
            ok = False
        for name, b, sha in zip(OUT_NAMES, blobs, shas):
            r = _git(["show", f"HEAD:docs/superpowers/specs/{name}"])
            committed = r.stdout
            committed_sha = hashlib.sha256(committed).hexdigest()
            frozen = freeze.get("manifests", {}).get(name)
            print(f"{name}: regenerated==committed: {committed_sha == sha} | regenerated==frozen: {frozen == sha} ({sha[:16]})")
            ok = ok and (committed_sha == sha) and (frozen == sha)
        sys.exit(0 if ok else 1)
    specs = ROOT / "docs/superpowers/specs"
    for name, b in zip(OUT_NAMES, blobs):
        (specs / name).write_bytes(b)  # already LF bytes; no CRLF translation
    print("identity:", OUT_NAMES[0], shas[0])
    print("chapter :", OUT_NAMES[1], shas[1])
    print("root_raw:", identity["counts"]["derived_root_raw_303"], "extracted:", identity["counts"]["authoritative_raw_texts_extracted_383"],
          "legacy_ch:", chman["legacy_chapter_count"], "legacy_titles:", chman["legacy_unique_title_count"], "title_map:", chman["source_chapter_title_map_count"])
    print("zero_rule:", chman["zero_rule_chapters"], "zero_mcq:", chman["zero_mcq_chapters"])


if __name__ == "__main__":
    main()
