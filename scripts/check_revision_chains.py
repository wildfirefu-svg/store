"""把 sha256_revisions 归一化后检查「同一条修订链是否连续」(只读)。

台账里 410 条记录用多种写法描述同一件事:`sha256_previous/sha256_current`、`previous/current`、
`sha256` + `path`、`sha256_previous` 为嵌套字典、路径用反斜杠或 `../../` 相对逃逸。
迁移到「快照 + 当前清单」之前必须先证明:同一条链的每次跳转首尾相接,没有中间态丢失。

判据:按规范化路径分组后,把每条记录看成有向边 `prev → cur`;
链头的数量(cur 从未作为任何边的 prev)应当为 1——多于 1 说明存在未记录的中间态。

用法::

    python scripts/check_revision_chains.py [--index PATH] [--json-out PATH]
"""
from __future__ import annotations

import argparse
import json
import posixpath
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ACC_REL = Path("docs/acceptance/software-delivery/r13-2026-10-22")
DEFAULT_INDEX = ROOT / ACC_REL / "evidence-index.json"


def canon_path(raw: object) -> str | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    text = raw.strip().replace("\\", "/")
    if text.startswith("../../"):
        # e82 的 ../../../../installer/... 相对 accept 目录逃逸到仓库根
        depth = ACC_REL.as_posix().count("/") + 1
        text = posixpath.normpath(posixpath.join(*([".."] * depth), text))
    return posixpath.normpath(text).lstrip("./")


def records(entry: dict) -> list[dict]:
    raw = entry.get("sha256_revisions")
    items = list(raw.items()) if isinstance(raw, dict) else list(raw or [])
    out: list[dict] = []
    for item in items:
        if isinstance(raw, dict):
            path, value = item
            out.extend(_flatten(path, value))
        elif isinstance(item, dict):
            path = item.get("path") or item.get("artifact")
            out.extend(_flatten(path, item))
    return out


def _flatten(path: object, value: object) -> list[dict]:
    out: list[dict] = []
    if isinstance(value, list):
        for sub in value:
            out.extend(_flatten(path, sub))
        return out
    if not isinstance(value, dict):
        return out
    prev = value.get("sha256_previous") or value.get("previous")
    cur = value.get("sha256_current") or value.get("current") or value.get("sha256")
    if isinstance(prev, dict):  # e78 的嵌套字典形态
        for sub_path, sub_prev in prev.items():
            out.append({"path": sub_path, "prev": sub_prev,
                        "cur": cur.get(sub_path) if isinstance(cur, dict) else cur,
                        "nested": True})
        return out
    out.append({"path": path, "prev": prev, "cur": cur, "nested": False})
    return out


def analyze(index: Path) -> dict:
    data = json.loads(index.read_text(encoding="utf-8"))
    edges: dict[str, list[tuple[str | None, str | None, str]]] = defaultdict(list)
    unparsed: list[dict] = []
    schemas: dict[str, int] = defaultdict(int)
    for entry in data["entries"]:
        for rec in records(entry):
            key = canon_path(rec["path"])
            if key is None:
                unparsed.append({"entry": entry["id"], "record": rec})
                continue
            if not rec["prev"] or not rec["cur"]:
                schemas["incomplete"] += 1
                continue
            schemas["ok"] += 1
            edges[key].append((rec["prev"], rec["cur"], entry["id"]))

    report = {"paths": {}, "totals": {"edges": 0, "paths": 0, "discontinuous": 0}}
    for path, rows in sorted(edges.items()):
        curns = {cur for _, cur, _ in rows}
        prevs = {prev for prev, _, _ in rows}
        heads = curns - prevs
        loops = [r for r in rows if r[0] == r[1]]
        seen: dict[tuple[str, str], int] = {}
        for prev, cur, _ in rows:
            seen[(prev, cur)] = seen.get((prev, cur), 0) + 1
        block = {
            "edges": len(rows),
            "distinct_states": len(curns | prevs),
            "heads": len(heads),
            "head_states": sorted(h[:8] for h in heads),
            "dangling_prevs": sorted(p[:8] for p in (prevs - curns)),
            "duplicate_edges": sum(n - 1 for n in seen.values() if n > 1),
            "entries": sorted({e for _, _, e in rows}),
            "self_loops": len(loops),
            "continuous": len(heads) == 1,
        }
        report["paths"][path] = block
        report["totals"]["edges"] += len(rows)
        report["totals"]["paths"] += 1
        if len(heads) != 1:
            report["totals"]["discontinuous"] += 1
    report["unparsed"] = unparsed
    report["schema_counts"] = dict(schemas)
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="修订链连续性检查")
    ap.add_argument("--index", type=Path, default=DEFAULT_INDEX)
    ap.add_argument("--json-out", type=Path, default=None)
    ap.add_argument("--report-only", action="store_true",
                    help="只出报告不判失败（供迁移前人工审阅）")
    args = ap.parse_args(argv)
    report = analyze(args.index)
    for path, block in report["paths"].items():
        flag = "OK  " if block["continuous"] else "GAP "
        line = (f"{flag} {path}: {block['edges']} 条边 / {block['distinct_states']} 个状态 / "
                f"链头 {block['heads']}")
        if not block["continuous"]:
            line += f" {block['head_states']} 悬空 {block['dangling_prevs']}"
        if block["duplicate_edges"]:
            line += f" 重复边 {block['duplicate_edges']}"
        print(line)
    print("schema_counts:", report["schema_counts"], "| unparsed:", len(report["unparsed"]))
    for item in report["unparsed"][:5]:
        print("  unparsed:", json.dumps(item, ensure_ascii=False)[:160])
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"RESULT: {'PASS' if report['totals']['discontinuous'] == 0 else 'FAIL'} "
          f"({report['totals']['paths']} 条链 / {report['totals']['edges']} 条边 / "
          f"{report['totals']['discontinuous']} 条不连续)")
    if args.report_only:
        return 0
    return 0 if report["totals"]["discontinuous"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
