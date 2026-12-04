"""旧台账门与「快照 + 当前清单」合同的**并行对账**（只读）。

迁移前需要证明一件事：新合同对每个 artifact 的判断，与旧门（`check_ledger_consistency.py`）
依据的是同一批事实。否则迁移会在换口径的同时悄悄换结论。

对每个 artifact 同时算两侧结论：

- 旧侧：现状 sha256 == 登记 sha256（`LEGACY_OK`）；不等但条目有 `sha256_revisions`
  且其中新值 == 现状（`LEGACY_REVISED`）；两者都不成立（`LEGACY_BROKEN`——旧门此时会 FAIL）。
- 新侧：复用 `evidence_migration_plan` 的 `PRISTINE` / `REVISED` / `MISSING`。

两侧组合成对账类别，典型分歧是「旧侧 OK、新侧 REVISED」——那是滚动文档，字节虽对得上，
但登记时点已不可得，迁移时必须按采集时点归档。

只读：不写快照、不改台账；`--json-out` 落对账报告。

用法：
    python scripts/evidence_reconcile.py --acc-root docs/acceptance/... --json-out r.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

LEGACY_OK = "LEGACY_OK"
LEGACY_REVISED = "LEGACY_REVISED"
LEGACY_BROKEN = "LEGACY_BROKEN"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _revision_new_values(entry: dict, rel: str) -> set[str]:
    revs = entry.get("sha256_revisions") or {}
    buckets = list(revs.values()) if isinstance(revs, dict) else [revs]
    values: set[str] = set()
    for bucket in buckets:
        items = bucket if isinstance(bucket, list) else [bucket]
        for item in items:
            if isinstance(item, dict) and item.get("path") == rel and item.get("new"):
                values.add(str(item["new"]))
    return values


def legacy_side(repo_root: Path, entry: dict, artifact: dict) -> tuple[str, str | None]:
    """返回 (旧侧结论, 现状 sha256 或 None)。"""
    rel = str(artifact.get("path") or "")
    path = repo_root / rel
    if not rel or not path.is_file():
        return LEGACY_BROKEN, None
    current = sha256_file(path)
    recorded = str(artifact.get("sha256") or "")
    if current == recorded:
        return LEGACY_OK, current
    if current in _revision_new_values(entry, rel):
        return LEGACY_REVISED, current
    return LEGACY_BROKEN, current


def load_plan_module():
    import importlib.util

    spec = importlib.util.spec_from_file_location("evidence_migration_plan", ROOT / "scripts/evidence_migration_plan.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module


def reconcile(repo_root: Path, acc_root: Path) -> dict:
    plan_mod = load_plan_module()
    index = json.loads((acc_root / "evidence-index.json").read_text(encoding="utf-8"))
    entries = index.get("entries")
    if not isinstance(entries, list):
        raise SystemExit("evidence-index.json 的 entries 不是数组，拒绝对账")

    rows: list[dict] = []
    for entry in entries:
        for artifact in entry.get("artifacts") or []:
            if not isinstance(artifact, dict):
                continue
            state = plan_mod.classify(repo_root, entry, artifact)["state"]
            legacy, current = legacy_side(repo_root, entry, artifact)
            rows.append({
                "id": entry.get("id"), "path": artifact.get("path"),
                "legacy": legacy, "snapshot_state": state, "current_sha256": current,
                "pair": f"{legacy}+{state}",
            })

    pairs: dict[str, int] = {}
    for row in rows:
        pairs[row["pair"]] = pairs.get(row["pair"], 0) + 1
    broken = [r for r in rows if r["legacy"] == LEGACY_BROKEN]
    missing = [r for r in rows if r["snapshot_state"] == plan_mod.MISSING]
    return {
        "entries": len(entries),
        "artifacts": len(rows),
        "pairs": dict(sorted(pairs.items(), key=lambda kv: -kv[1])),
        "legacy_broken": len(broken),
        "snapshot_missing": len(missing),
        "divergences": {
            "legacy_ok_but_revised": [f"{r['id']}:{r['path']}" for r in rows
                                      if r["legacy"] == LEGACY_OK and r["snapshot_state"] == plan_mod.REVISED],
            "broken_or_missing": [f"{r['id']}:{r['path']}" for r in broken + missing],
        },
        "rows": rows,
    }


def legacy_gate_verdict(repo_root: Path) -> dict:
    """跑一次旧门，取汇总判定（只读）。"""
    proc = subprocess.run([sys.executable, "-X", "utf8", "scripts/check_ledger_consistency.py"],
                          cwd=repo_root, capture_output=True, text=True, timeout=600)
    tail = [ln for ln in proc.stdout.splitlines() if ln.startswith("RESULT")]
    return {"exit": proc.returncode, "result": tail[-1] if tail else proc.stdout[-200:]}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="旧台账门与新快照合同的并行对账（只读）")
    ap.add_argument("--repo-root", type=Path, default=ROOT)
    ap.add_argument("--acc-root", type=Path, required=True)
    ap.add_argument("--json-out", type=Path, default=None)
    ap.add_argument("--skip-legacy-run", action="store_true", help="不跑旧门，只做逐条对账")
    args = ap.parse_args(argv)

    report = reconcile(args.repo_root, args.acc_root)
    report["legacy_gate"] = {"skipped": True} if args.skip_legacy_run else legacy_gate_verdict(args.repo_root)

    print(f"entries={report['entries']} artifacts={report['artifacts']}")
    for pair, count in report["pairs"].items():
        print(f"  {pair}: {count}")
    print(f"legacy_broken={report['legacy_broken']} snapshot_missing={report['snapshot_missing']}")
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("report written:", args.json_out)
    return 0 if report["legacy_broken"] == 0 and report["snapshot_missing"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
