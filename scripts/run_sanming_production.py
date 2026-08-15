"""Production: run the 303-chapter sanmingtonghui distillation via run_sanming_batch.

Batches chapters 81-383, builds each batch manifest fresh (pre_run_output_sha tracks
out_dir state), and runs DeepSeek distillation under a shared 700-call project ledger.
Resume-safe: chapters already in progress.json done are skipped. Web scraping + real
API were independently approved.
"""
from __future__ import annotations
import argparse, hashlib, json, subprocess, sys, time
from pathlib import Path

ROOT = Path(r"G:\project\agent")
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from scripts import distill_lib as dl
from scripts.fill_missing_chapters import (
    run_sanming_batch, _segment_manifest_sha, _model_prompt_config_sha, _code_sha_now, _output_shas,
)
from scripts.fetch_sanming_chapters import read_active_snapshot, _file_sha256

BOOK = ROOT / "knowledge_base" / "classic_texts" / "sanmingtonghui"
FORMAL = BOOK / "formal"
SNAP_DIR = None  # set after reading active snapshot
RUN_DIR = ROOT / ".tmp" / "sanming_run"
RUN_DIR.mkdir(parents=True, exist_ok=True)
PROJ_LEDGER = RUN_DIR / "proj_ledger_full_v9.json"
RULES_SHA = "0" * 64


def git(remote: Path, *args):
    return subprocess.run(["git", "-C", str(remote), *args], capture_output=True, text=True)


def setup_snapshot():
    act = read_active_snapshot(FORMAL)
    snap_dir = FORMAL / "source_snapshots" / act["snapshot_sha256"] / "extracted"
    return act, snap_dir


def build_manifest(batch_id, chs, *, act, snap_dir, out_dir, parent_commit, parent_head_sha, code_sha, model_prompt_config_sha):
    source_sha_map = {str(c): _file_sha256(snap_dir / f"raw_{c:03d}.txt") for c in chs}
    segs = {c: dl.segment_chapter((snap_dir / f"raw_{c:03d}.txt").read_text(encoding="utf-8"), book="sanmingtonghui", chapter=str(c), limits=dl.PromptLimits()) for c in chs}
    segment_manifest_sha = _segment_manifest_sha(segs)
    pre_run_output_sha = hashlib.sha256(json.dumps(_output_shas(out_dir), sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()
    batch_hard_cap = max(200, len(chs) * 160 + 60)
    man = dl.build_batch_manifest(
        batch_id=batch_id, selected_chapter_ids=chs, source_sha_map=source_sha_map,
        segment_manifest_sha=segment_manifest_sha, pre_run_output_sha=pre_run_output_sha,
        model_prompt_config_sha=model_prompt_config_sha, batch_hard_cap=batch_hard_cap,
        parent_commit=parent_commit, parent_head_sha=parent_head_sha, code_sha=code_sha,
        rules_sha=RULES_SHA, source_snapshot_sha256=act["snapshot_sha256"],
        source_manifest_sha256=_file_sha256(FORMAL / "source_snapshots" / act["snapshot_sha256"] / "source_manifest.json"),
        source_archive_pointer_sha256=_file_sha256(FORMAL / "source_snapshots" / act["snapshot_sha256"] / "RESPONSE_ARCHIVE_POINTER.json"),
    )
    mp = RUN_DIR / f"{batch_id}.json"
    mp.write_text(json.dumps(man, ensure_ascii=False), encoding="utf-8")
    return mp, man


def run_batches(pending, *, act, snap_dir, out_dir, batch_size, project_total_cap, genesis_anchor, parent_commit, parent_head_sha):
    code_sha = _code_sha_now(ROOT / "scripts", ROOT)
    model_prompt_config_sha = _model_prompt_config_sha()
    existing = [int(p.name.split("smth-b")[-1]) for p in (out_dir / ".batch").glob("smth-b*") if p.is_dir() and p.name.split("smth-b")[-1].isdigit()]
    start_bi = (max(existing) + 1) if existing else 1
    failed_chapters = []
    print(f"pending chapters: {len(pending)}; start batch index: {start_bi}", flush=True)
    bi = start_bi
    for ch in pending:
        batch_id = f"smth-b{bi:02d}"
        try:
            mp, man = build_manifest(batch_id, [ch], act=act, snap_dir=snap_dir, out_dir=out_dir,
                                     parent_commit=parent_commit, parent_head_sha=parent_head_sha,
                                     code_sha=code_sha, model_prompt_config_sha=model_prompt_config_sha)
            res = run_sanming_batch(mp, snapshot_dir=snap_dir, out_dir=out_dir, formal_dir=FORMAL,
                                    snapshot_sha=act["snapshot_sha256"], proj_ledger_path=PROJ_LEDGER,
                                    run_ledger_path=RUN_DIR / f"{batch_id}.run.json", run_id=batch_id,
                                    project_total_cap=project_total_cap, scripts_dir=ROOT / "scripts",
                                    root=ROOT, git_root=ROOT, genesis_anchor=genesis_anchor)
            status = res.get("status")
            print(f"[{batch_id}] ch={ch} -> {status} error={res.get('error')}", flush=True)
            if status == "published":
                bi += 1
                continue
            if status in ("resume", "budget_exhausted"):
                # retryable/budget: skip this chapter, continue with next
                failed_chapters.append(ch); bi += 1
                continue
            if status == "completed_cleanup_blocked" or status == "completed_idempotent":
                bi += 1; continue
            # abandon / exception / unexpected -> stop
            print("non-continuable status; stopping.", flush=True)
            return {"status": status, "batch_id": batch_id, "error": res.get("error"), "failed_chapters": failed_chapters}
        except Exception as e:
            print(f"[{batch_id}] ch={ch} EXCEPTION: {e!r}; marking failed and continuing", flush=True)
            failed_chapters.append(ch); bi += 1
            continue
    return {"status": "all_batches_published", "failed_chapters": failed_chapters}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot", action="store_true", help="distill only chapters 81..83")
    ap.add_argument("--batch-size", type=int, default=20)
    ap.add_argument("--cap", type=int, default=700)
    ap.add_argument("--chapters", type=str, default="", help="explicit comma list (overrides pilot/full)")
    args = ap.parse_args()

    act, snap_dir = setup_snapshot()
    out_dir = BOOK
    genesis = git(ROOT, "rev-parse", "HEAD").stdout.strip()
    parent_head_sha = genesis
    print("snapshot:", act["snapshot_sha256"][:12], "HEAD:", genesis[:12], flush=True)

    if args.chapters:
        pending = [int(x) for x in args.chapters.split(",")]
    elif args.pilot:
        pending = list(range(81, 84))
    else:
        done = set(json.loads((out_dir / "progress.json").read_text(encoding="utf-8")).get("done", []))
        # done list may hold titles or indexes; map via chapter_list
        cl_text = (out_dir / "chapter_list.txt").read_text(encoding="utf-8")
        from scripts.fetch_sanming_chapters import parse_chapter_list
        entries = parse_chapter_list(cl_text)
        title_to_idx = {e.title: e.index for e in entries}
        done_idx = set()
        for d in done:
            if isinstance(d, int):
                done_idx.add(d)
            elif d in title_to_idx:
                done_idx.add(title_to_idx[d])
            elif str(d).isdigit():
                done_idx.add(int(d))
        pending = [c for c in range(81, 384) if c not in done_idx]
    print("pending chapters:", len(pending), pending[:5], "...", pending[-5:], flush=True)
    res = run_batches(pending, act=act, snap_dir=snap_dir, out_dir=out_dir, batch_size=args.batch_size,
                      project_total_cap=args.cap, genesis_anchor=genesis,
                      parent_commit=genesis, parent_head_sha=parent_head_sha)
    print("FINAL:", res, flush=True)


if __name__ == "__main__":
    main()
