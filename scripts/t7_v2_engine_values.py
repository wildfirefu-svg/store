#!/usr/bin/env python3
"""T7 v2 候选：引擎侧数值快照（只读、不冻结、不发布）。

背景：r193 裁定 T7 = 「保留原冻结链、沿已有 v2 候选单独推进，不整包再冻结」。
本脚本只做一件事：在当前工作树上重算 P8 computability probe 的**引擎侧数值**，
连同输入/引擎绑定指纹写成 `proposals/t7-v2-engine-values.json`（status=candidate_only_not_frozen），
供未来获得「正式再冻结」授权时作为 v2 基线比对；它不替换 `docs/phase8/**`、不改产品。

用法：
  python scripts/t7_v2_engine_values.py            # 重算并写提案
  python scripts/t7_v2_engine_values.py --check    # 只校验现有提案是否仍与当前引擎一致
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P8 = ROOT / "docs/phase8/marriage-capability"
PROPOSAL = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22/proposals/t7-v2-engine-values.json"
MANIFEST = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22/proposals/t7-v2-candidate-manifest.json"
SCHEMA = "t7-v2-engine-values@1"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def binding() -> dict:
    tracked = [
        "bazi_calculator.py",
        "analysis_conditions.py",
        "knowledge-base/bazi_kb.db",
        "knowledge_base/classic_texts/qiongtongbaojian/all_rules.json",
        "docs/phase8/marriage-capability/required_knowledge.jsonl",
        "docs/phase8/marriage-capability/computability_probe.json",
    ]
    files = {}
    for rel in tracked:
        p = ROOT / rel
        files[rel] = sha256_file(p) if p.exists() else None
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return {
        "files": files,
        "git_head": head or None,
        "candidate_manifest": MANIFEST.relative_to(ROOT).as_posix() if MANIFEST.exists() else None,
        "candidate_manifest_sha256": sha256_file(MANIFEST) if MANIFEST.exists() else None,
    }


def compute_items(tmpdir: Path) -> list[dict]:
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    tests_mod = importlib.import_module("tests.test_phase8_marriage_capability")
    probe_mod = _load_module("p8_probe", P8 / "p8_probe.py")
    out = tmpdir / "t7_v2_probe.json"
    probe_mod.run_probe(P8 / "required_knowledge.jsonl", tests_mod._MINGLI_160, out)
    data = json.loads(out.read_text(encoding="utf-8"))
    return sorted(data["items"], key=lambda i: i["item_id"])


def _fields_diff(frozen: dict, current: dict) -> list[str]:
    """返回冻结项与当前项在「计算数值」层面的差异字段（忽略不可复现的描述字段）。"""
    ignore = {"note", "evidence", "source"}
    return sorted(
        key
        for key in set(frozen) | set(current)
        if key not in ignore and frozen.get(key) != current.get(key)
    )


def summarize(frozen_items: list[dict], current_items: list[dict]) -> dict:
    by_id = {item["item_id"]: item for item in current_items}
    differing, missing = [], []
    for frozen in frozen_items:
        current = by_id.get(frozen["item_id"])
        if current is None:
            missing.append(frozen["item_id"])
            continue
        fields = _fields_diff(frozen, current)
        if fields:
            differing.append(
                {
                    "item_id": frozen["item_id"],
                    "computation_type": frozen.get("computation_type"),
                    "fields": fields,
                    "frozen": {k: frozen.get(k) for k in fields},
                    "current": {k: current.get(k) for k in fields},
                }
            )
    return {
        "total": len(frozen_items),
        "differing": len(differing),
        "identical": len(frozen_items) - len(differing) - len(missing),
        "missing_in_current": missing,
        "differing_items": differing,
    }


def build(tmpdir: Path) -> dict:
    frozen = json.loads((P8 / "computability_probe.json").read_text(encoding="utf-8"))["items"]
    current = compute_items(tmpdir)
    summary = summarize(frozen, current)
    return {
        "schema": SCHEMA,
        "status": "candidate_only_not_frozen",
        "generated_at": subprocess.run(
            ["git", "log", "-1", "--format=%cI"], cwd=ROOT, capture_output=True, text=True
        ).stdout.strip()
        or None,
        "binding": binding(),
        "engine_side_values": current,
        "vs_frozen": {
            "frozen_path": "docs/phase8/marriage-capability/computability_probe.json",
            "total": summary["total"],
            "differing": summary["differing"],
            "identical": summary["identical"],
            "missing_in_current": summary["missing_in_current"],
            "differing_items": summary["differing_items"],
        },
        "limits": [
            "只覆盖 computability probe 的引擎侧数值；reconcile 链与 KB 分类代际不在本文件内",
            "数值来自当前工作树（含未提交改动），不是可复现交付身份",
            "不得作为再冻结完成、生产替换或 F 矩阵作废的依据",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=str(PROPOSAL))
    parser.add_argument("--check", action="store_true", help="只校验既有提案与当前引擎是否一致")
    args = parser.parse_args(argv)

    with tempfile.TemporaryDirectory() as tmp:
        fresh = build(Path(tmp))

    if args.check:
        target = Path(args.out)
        if not target.exists():
            print(f"missing proposal: {target}")
            return 2
        old = json.loads(target.read_text(encoding="utf-8"))
        same_binding = old.get("binding") == fresh["binding"]
        old_items = old.get("engine_side_values") or []
        drift = summarize(old_items, fresh["engine_side_values"])
        print(f"binding_unchanged={same_binding} drift_items={drift['differing']} total={drift['total']}")
        return 0 if same_binding and drift["differing"] == 0 else 1

    target = Path(args.out)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(fresh, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    vf = fresh["vs_frozen"]
    print(
        f"wrote {target.relative_to(ROOT).as_posix()}: items={len(fresh['engine_side_values'])} "
        f"vs_frozen_total={vf['total']} differing={vf['differing']} identical={vf['identical']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
