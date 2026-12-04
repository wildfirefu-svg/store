"""迁移到「不可变证据快照 + 当前清单」的**只读**迁移计划。

为什么单独一个脚本：裁定允许「实现新版检查器、离线测试及迁移 dry-run」，但迁移与切换要另行授权。
裁定落地前，唯一还缺的材料是「每个历史条目里的每个 artifact 该按哪种方式迁」：

- `PRISTINE`：文件现状与登记哈希一致 —— 可当作登记时点字节，直接做快照；
- `REVISED`：条目带 `sha256_revisions`（文档滚动修改后补的具名修订）—— 登记时点字节已不可得，
  只能按「迁移时采集」归档，且必须显式标注，不能伪装成原登记时点；
- `MISSING`：文件已不存在 —— 标 `UNRECOVERED`，不得编造。

只读：不建快照库、不写当前清单、不改 `evidence-index.json`。

用法：
    python scripts/evidence_migration_plan.py --acc-root docs/acceptance/... --json-out plan.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

PRISTINE = "PRISTINE"
REVISED = "REVISED"
MISSING = "MISSING"

# 这些路径在条目里被反复修订，属于「滚动文档 / 门禁脚本」，迁移时一律按采集时点归档。
ROLLING = ("decisions.md", "adjudication-index.md", "status.md",
           "quality-gates.md", "acceptance-verification-runbook.md",
           "final-acceptance-readiness.md", "scripts/", "tests/")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def revised_paths(entry: dict) -> set[str]:
    out: set[str] = set()
    revs = entry.get("sha256_revisions") or {}
    buckets = list(revs.values()) if isinstance(revs, dict) else [revs]
    for bucket in buckets:
        items = bucket if isinstance(bucket, list) else [bucket]
        for item in items:
            if isinstance(item, dict) and item.get("path"):
                out.add(str(item["path"]))
    return out


def classify(repo_root: Path, entry: dict, artifact: dict) -> dict:
    rel = str(artifact.get("path") or "")
    recorded = str(artifact.get("sha256") or "")
    path = repo_root / rel
    row = {"id": entry.get("id"), "path": rel, "recorded_sha256": recorded,
           "recorded_bytes": artifact.get("bytes")}
    if not rel or not path.is_file():
        row.update(state=MISSING, note="文件已不存在，迁移时只能标 UNRECOVERED")
        return row
    current = sha256_file(path)
    row.update(current_sha256=current, current_bytes=path.stat().st_size)
    if current != recorded:
        row.update(state=REVISED, note="现状与登记不符（迁移时采集）")
        return row
    if rel in revised_paths(entry) or any(m in rel for m in ROLLING):
        row.update(state=REVISED, note="滚动文档/门禁脚本，按迁移时采集")
        return row
    row.update(state=PRISTINE, note="与登记哈希一致，可作登记时点字节")
    return row


def build_plan(repo_root: Path, acc_root: Path) -> dict:
    index = json.loads((acc_root / "evidence-index.json").read_text(encoding="utf-8"))
    entries = index.get("entries")
    if not isinstance(entries, list):
        raise SystemExit("evidence-index.json 的 entries 不是数组，拒绝生成计划")
    rows: list[dict] = []
    for entry in entries:
        for artifact in entry.get("artifacts") or []:
            if isinstance(artifact, dict):
                rows.append(classify(repo_root, entry, artifact))
    counts = {s: sum(1 for r in rows if r["state"] == s) for s in (PRISTINE, REVISED, MISSING)}
    return {"entries": len(entries), "artifacts": len(rows), "counts": counts,
            "path_sets": {"revised": sorted({r["path"] for r in rows if r["state"] == REVISED}),
                          "missing": sorted({r["path"] for r in rows if r["state"] == MISSING})},
            "rows": rows}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="生成只读的证据快照迁移计划")
    ap.add_argument("--repo-root", type=Path, default=ROOT)
    ap.add_argument("--acc-root", type=Path, required=True)
    ap.add_argument("--json-out", type=Path, default=None)
    args = ap.parse_args(argv)

    plan = build_plan(args.repo_root, args.acc_root)
    counts = plan["counts"]
    print(f"entries={plan['entries']} artifacts={plan['artifacts']}")
    print(f"PRISTINE={counts[PRISTINE]} REVISED={counts[REVISED]} MISSING={counts[MISSING]}")
    for row in plan["rows"]:
        if row["state"] == MISSING:
            print(f"[UNRECOVERED] {row['id']}: {row['path']}")
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("plan written:", args.json_out)
    return 0 if counts[MISSING] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
