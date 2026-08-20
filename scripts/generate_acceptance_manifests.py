"""Generate the candidate-acceptance identity + chapter manifests from a frozen
candidate commit. Committed so the manifests are independently reproducible.

Usage:
    python scripts/generate_acceptance_manifests.py [candidate_commit]

Reads the book data at <candidate_commit> via `git show` (LF bytes). Writes:
  docs/superpowers/specs/2026-08-20-classic-texts-candidate-identity-manifest.json
  docs/superpowers/specs/2026-08-20-classic-texts-chapter-identity-manifest.json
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
ALGO_VERSION = "1.0"

# scope used for both manifests; must be safe to commit in a detached worktree at candidate_commit
def git_show(rel, commit):
    return subprocess.run(GIT + ["show", f"{commit}:{rel}"], capture_output=True).stdout

def blob_oid(rel, commit):
    return subprocess.run(GIT + ["rev-parse", f"{commit}:{rel}"], capture_output=True, text=True).stdout.strip()

def blob_info(rel, commit):
    b = git_show(rel, commit)
    return {
        "path": rel,
        "candidate_commit": commit,
        "blob_oid": blob_oid(rel, commit),
        "sha256_lf": hashlib.sha256(b).hexdigest(),
        "size_bytes": len(b),
    }

def script_sha256():
    # LF-canonical SHA of this generator, stable regardless of checkout EOL
    data = Path(__file__).resolve().read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()

def script_blob_oid():
    # Content-derived git blob OID of this generator (LF-normalized bytes via
    # git hash-object --stdin). Stable regardless of HEAD or checkout EOL.
    lf = Path(__file__).resolve().read_bytes().replace(b"\r\n", b"\n")
    r = subprocess.run(GIT + ["hash-object", "--stdin"], input=lf, capture_output=True, check=True)
    return r.stdout.decode("utf-8").strip()

def main():
    commit = sys.argv[1] if len(sys.argv) > 1 else "51eb92b5e332fd425e241c940ec4c45c243db6ed"
    outputs = [
        f"{BOOK}/all_rules.json",
        f"{BOOK}/all_mcq.jsonl",
        f"{BOOK.replace('sanmingtonghui','qiongtongbaojian')}/all_rules.json",
        f"{BOOK.replace('sanmingtonghui','qiongtongbaojian')}/all_mcq.jsonl",
        f"{BOOK.replace('sanmingtonghui','ditiansui')}/all_rules.json",
        f"{BOOK.replace('sanmingtonghui','ditiansui')}/all_mcq.jsonl",
        f"{BOOK.replace('sanmingtonghui','zipingzhenquan')}/all_rules.json",
        f"{BOOK.replace('sanmingtonghui','zipingzhenquan')}/all_mcq.jsonl",
    ]
    drift = [
        f"{BOOK.replace('sanmingtonghui','qiongtongbaojian')}/all_rules.json",
        f"{BOOK.replace('sanmingtonghui','qiongtongbaojian')}/quarantine_rules.jsonl",
        f"{BOOK}/all_rules.json",
    ]
    snap_ids = [
        f"{BOOK}/formal/active_source_snapshot.json",
        f"{SNAP}/source_manifest.json",
        f"{SNAP}/RESPONSE_ARCHIVE_POINTER.json",
    ]
    tree = subprocess.run(GIT + ["ls-tree", "-r", "--name-only", commit, BOOK + "/"], capture_output=True, text=True).stdout.splitlines()
    root_raw = [t for t in tree if t.startswith(BOOK + "/raw_") and t.split("/")[-1].startswith("raw_") and t.endswith(".txt")]
    extracted = [t for t in tree if t.startswith(SNAP + "/extracted/") and t.endswith(".txt")]

    identity = {
        "schema_version": "1.0",
        "candidate_commit": commit,
        "algorithm_version": ALGO_VERSION,
        "generator": {"path": "scripts/generate_acceptance_manifests.py", "sha256_lf": script_sha256(), "blob_oid": script_blob_oid(), "algorithm_version": ALGO_VERSION},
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
    # full title -> index (all 383 chapters have titles in manifest)
    title_to_index = {c["title"]: c["chapter_index"] for c in man["chapters"] if c.get("title")}
    # legacy raw file names raw_NNN_卷X_title.txt reinforce legacy title mapping (ch1-80)
    legacy_title = {}
    pat = re.compile(r"raw_(\d{3})_(.*?)\.txt")
    for p in sorted(root_raw):
        m = pat.match(Path(p).name)
        if m and "_" in m.group(2):
            juan, title = m.group(2).split("_", 1)
            legacy_title[f"{juan}·{title}"] = int(m.group(1))

    def ch_of_rule(r):
        sc = str(r.get("source_chapter", "")).strip()
        return int(sc) if sc.isdigit() else title_to_index.get(sc)

    rule_ch = {r["id"]: ch_of_rule(r) for r in rules}
    bad = [rid for rid, c in rule_ch.items() if c is None]
    if bad:
        raise SystemExit(f"unmapped rules: {bad[:10]}")
    rule_by_ch = defaultdict(list)
    for r in rules:
        rule_by_ch[rule_ch[r["id"]]].append(r["id"])
    mcq_by_ch = defaultdict(list)
    for m in mcqs:
        c = rule_ch.get(m.get("source_rule_id"))
        if c is None:
            raise SystemExit(f"unmapped mcq: {m.get('id')}")
        mcq_by_ch[c].append(m["id"])

    ext_idx = {}
    for e in extracted:
        m = re.search(r"raw_(\d{3})\.txt$", e)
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
    assert len(chapters) == 383
    all_rules = [i for ch in chapters for i in ch["rule_ids"]]
    all_mcqs = [i for ch in chapters for i in ch["mcq_ids"]]
    assert len(all_rules) == len(set(all_rules)) == len(rules)
    assert len(all_mcqs) == len(set(all_mcqs)) == len(mcqs)
    legacy_ch = [c for c in chapters if c["is_legacy"]]
    legacy_unique_titles = {c["title"] for c in legacy_ch if c.get("title")}

    chman = {
        "schema_version": "1.0",
        "candidate_commit": commit,
        "algorithm_version": ALGO_VERSION,
        "generator": {"path": "scripts/generate_acceptance_manifests.py", "sha256_lf": script_sha256(), "blob_oid": script_blob_oid(), "algorithm_version": ALGO_VERSION},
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
    specs = ROOT / "docs/superpowers/specs"
    out1 = specs / "2026-08-20-classic-texts-candidate-identity-manifest.json"
    out2 = specs / "2026-08-20-classic-texts-chapter-identity-manifest.json"
    out1.write_text(json.dumps(identity, ensure_ascii=False, indent=2), encoding="utf-8")
    out2.write_text(json.dumps(chman, ensure_ascii=False, indent=2), encoding="utf-8")
    print("identity:", out1.name, hashlib.sha256(out1.read_bytes()).hexdigest())
    print("chapter :", out2.name, hashlib.sha256(out2.read_bytes()).hexdigest())
    print("root_raw:", len(root_raw), "extracted:", len(extracted), "legacy_ch:", len(legacy_ch), "legacy_titles:", len(legacy_unique_titles), "title_map:", len(title_to_index))
    print("zero_rule:", chman["zero_rule_chapters"], "zero_mcq:", chman["zero_mcq_chapters"])

if __name__ == "__main__":
    main()
