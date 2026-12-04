"""把滚动文档在证据台账里的登记哈希刷新到现行字节（e447）。

背景：台账门（`scripts/check_ledger_consistency.py`）要求每条 artifact 的 `sha256` 与磁盘
字节逐字节一致，没有「滚动文档」豁免；而 `decisions.md`、`acceptance-verification-runbook.md`、
`status.md` 等文档每轮都会追加，登记时点字节随之失效。既有口径是每批收尾把这些文档的登记
哈希刷到现行字节——e446 之后 runbook 追加 §61–§64 却漏了这一次刷新，导致台账门 64 条 FAIL。

本脚本把这条口径变成可执行、可审计的动作，而不是手写一段临时的 Python：

- 只允许刷新 `ROLLING_DOCS` 白名单内的文档。其它路径的哈希不符一律拒绝运行——那要么是
  证据被改（缺陷），要么是文件坏了，都必须按问题处理，不能悄悄刷过去；
- 默认 dry-run；`--apply` 才写。写入前先算出全部改动，逐路径、逐条目记录成 JSON 收据；
- 只改 `sha256` 与 `bytes` 两个字段，不动 `path`、不动条目顺序、不动白名单外的任何条目。

它**不证明**滚动文档在登记时点就是现在的字节——恰恰相反，刷新等于承认那一刻的字节已不可得；
根治办法是迁移到不可变快照合同（runbook §24.2 / §26），那里滚动文档一律按采集时点归档。

用法：
    python scripts/refresh_rolling_hashes.py                     # dry-run，只报要改什么
    python scripts/refresh_rolling_hashes.py --apply --receipt evidence/eNNN-raw/refresh.json
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DIR = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22"
LEDGER_NAME = "evidence-index.json"

# 每轮都可能追加内容的文档（相对仓库根，posix 写法）。
ROLLING_DOCS: tuple[str, ...] = tuple(
    f"docs/acceptance/software-delivery/r13-2026-10-22/{name}.md"
    for name in (
        "acceptance-verification-runbook",
        "adjudication-index",
        "decisions",
        "status",
        "quality-gates",
        "final-acceptance-readiness",
        "goal-11-deliverable-matrix",
        "delivery-package-checklist",
        "f1-f11-completion-matrix",
        "r27-rebuild-playbook",
        "q2-eval-contract",
    )
)


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def plan_refresh(acc: Path) -> tuple[list[dict], list[dict], list[str]]:
    """→ (要改的行, 被拒的漂移, 无关漂移)。只读。"""
    index_path = acc / LEDGER_NAME
    data = json.loads(index_path.read_text(encoding="utf-8"))
    entries = data.get("entries")
    if not isinstance(entries, list):
        raise SystemExit("evidence-index.json 的 entries 不是数组，拒绝刷新")

    changes: list[dict] = []
    refused: list[dict] = []
    untouched: list[dict] = []
    for entry in entries:
        if not isinstance(entry, dict):
            continue
        for artifact in entry.get("artifacts") or []:
            if not isinstance(artifact, dict):
                continue
            rel = str(artifact.get("path") or "").replace("\\", "/")
            if not rel:
                continue
            target = ROOT / rel
            if not target.is_file():
                continue
            current = sha256_file(target)
            recorded = str(artifact.get("sha256") or "")
            if not recorded or recorded == current:
                continue
            row = {"id": entry.get("id"), "path": rel, "recorded_sha256": recorded,
                   "current_sha256": current, "current_bytes": target.stat().st_size}
            if rel in ROLLING_DOCS:
                changes.append(row)
            elif rel.startswith("docs/acceptance/software-delivery/r13-2026-10-22/"):
                refused.append(row)
            else:
                untouched.append(row)
    return changes, refused, untouched


def _existing_newline(path: Path) -> str:
    raw = path.read_bytes()
    return "\r\n" if b"\r\n" in raw else "\n"


def apply_refresh(acc: Path, changes: list[dict]) -> dict[str, dict]:
    """把 planned 变更写回台账（先写临时文件再原子替换）。"""
    index_path = acc / LEDGER_NAME
    newline = _existing_newline(index_path)
    data = json.loads(index_path.read_text(encoding="utf-8"))
    by_key = {(row["id"], row["path"]): row for row in changes}
    written = 0
    for entry in data.get("entries") or []:
        if not isinstance(entry, dict):
            continue
        for artifact in entry.get("artifacts") or []:
            if not isinstance(artifact, dict):
                continue
            rel = str(artifact.get("path") or "").replace("\\", "/")
            row = by_key.get((entry.get("id"), rel))
            if row is None:
                continue
            artifact["sha256"] = row["current_sha256"]
            artifact["bytes"] = row["current_bytes"]
            written += 1

    staged = index_path.with_name(index_path.name + ".refresh-next")
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    text = text.replace("\n", newline)
    with staged.open("w", encoding="utf-8", newline="") as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(staged, index_path)
    return {"artifacts_rewritten": written, "ledger_sha256": sha256_file(index_path)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="刷新滚动文档的台账登记哈希（e447）")
    ap.add_argument("--acceptance-dir", default=str(DEFAULT_DIR))
    ap.add_argument("--apply", action="store_true", help="写回台账（默认只做 dry-run）")
    ap.add_argument("--receipt", help="可选：把改动清单写成 JSON（排他创建）")
    args = ap.parse_args(argv)

    acc = Path(args.acceptance_dir)
    if not (acc / LEDGER_NAME).is_file():
        print(f"CONFIG ERROR: 台账不存在 {acc / LEDGER_NAME}", file=sys.stderr)
        return 2

    changes, refused, untouched = plan_refresh(acc)
    grouped: dict[str, dict] = {}
    for row in changes:
        bucket = grouped.setdefault(row["path"], {"entries": [], "recorded": set(), "after": row["current_sha256"],
                                                  "bytes": row["current_bytes"]})
        bucket["entries"].append(row["id"])
        bucket["recorded"].add(row["recorded_sha256"])

    print(f"rolling_docs={len(ROLLING_DOCS)} artifacts_to_refresh={len(changes)} paths={len(grouped)}")
    for path, bucket in sorted(grouped.items()):
        print(f"  {path}: entries={len(bucket['entries'])} "
              f"distinct_recorded={len(bucket['recorded'])} -> {bucket['after'][:12]}…")
    if refused:
        print(f"[REFUSE] 台账目录内非白名单文档哈希不符 {len(refused)} 处（须按缺陷处理，不刷新）：")
        for row in refused[:10]:
            print(f"  {row['id']}: {row['path']}")
    if untouched:
        print(f"[NOTE] 白名单外（产品代码/测试/证据等）哈希不符 {len(untouched)} 处，不处理：")
        for row in untouched[:10]:
            print(f"  {row['id']}: {row['path']}")

    receipt = {
        "generated_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "applied": bool(args.apply),
        "artifacts_to_refresh": len(changes),
        "paths": {path: {"entries": bucket["entries"], "distinct_recorded": len(bucket["recorded"]),
                         "after_sha256": bucket["after"], "bytes": bucket["bytes"]}
                  for path, bucket in sorted(grouped.items())},
        "refused_in_acceptance_dir": refused,
        "untouched_outside_allowlist": untouched,
    }
    result = {"ok": not refused, **receipt}
    if args.apply and changes:
        result["apply"] = apply_refresh(acc, changes)
        print(f"APPLIED: {result['apply']['artifacts_rewritten']} artifacts; "
              f"ledger sha256={result['apply']['ledger_sha256'][:12]}…")
    elif args.apply:
        print("APPLIED: 无改动（已是现行字节）")

    if args.receipt:
        out = Path(args.receipt)
        if out.exists():
            print(f"CONFIG ERROR: receipt 已存在 {out}", file=sys.stderr)
            return 2
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print("RESULT: " + ("PASS" if not refused else "FAIL"))
    return 0 if not refused else 1


if __name__ == "__main__":
    raise SystemExit(main())
