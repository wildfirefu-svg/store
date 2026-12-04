"""残留登记表的机械门：id 唯一、状态词表、关闭必须有据、引用必须存在。

`residue-registry.json` 是「哪些问题还没解决」的权威表。它此前只被 doc_state 门用来数数量
（`residues_total` / `residues_open`），条目自身的可核性没人查：

1. `id` 唯一且非空；
2. `status` 只能是 open / resolved；
3. `resolved` 必须有 `resolved_by`，且其中每个 `eNNN` 都存在于台账；
4. `open` 不得同时带 `resolved_by`（状态与字段矛盾）；
5. 任何位置的 `eNNN` 引用（`evidence`、`resolved_by`、`progress[].evidence`）都必须存在于台账；
6. `progress` 若存在必须是数组（字符串形态无法逐条追溯）；
7. **警告（不失败）**：`resolved` 但既无 `evidence` 也无 `evidence_note` 的条目——关闭了却指不到任何证据，
   无法事后补造，只能由审核方逐个接受或补证。

退出码：0 = 无失败项（可能有 WARN）；1 = 有失败项。
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACC = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22"
STATUSES = {"open", "resolved"}
EVIDENCE_ID = re.compile(r"e\d+[a-z]?")


def _iter_refs(item: dict):
    for ref in item.get("evidence") or []:
        yield "evidence", ref
    for ref in item.get("resolved_by") or []:
        yield "resolved_by", ref
    for entry in item.get("progress") or []:
        if isinstance(entry, dict) and entry.get("evidence"):
            yield "progress", entry["evidence"]


def _closure(item: dict) -> str:
    """open 残留必须写清「什么条件下算关闭」，两种既有写法任选其一。"""
    for key in ("clear_when", "eliminate"):
        value = item.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def check(acc: Path) -> tuple[list[str], list[str]]:
    """返回 (failures, warnings)。"""
    failures: list[str] = []
    warnings: list[str] = []
    try:
        registry = json.loads((acc / "residue-registry.json").read_text(encoding="utf-8"))
        index = json.loads((acc / "evidence-index.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"输入读不出：{exc}"], []
    items = registry.get("items")
    if not isinstance(items, list):
        return ["residue-registry.json: items 必须是数组"], []
    known = {e.get("id") for e in index.get("entries", []) if isinstance(e, dict)}

    seen: dict[str, int] = {}
    for item in items:
        if not isinstance(item, dict):
            failures.append("存在非对象条目")
            continue
        rid = item.get("id")
        if not isinstance(rid, str) or not rid.strip():
            failures.append("条目缺非空 id")
            continue
        seen[rid] = seen.get(rid, 0) + 1
        status = item.get("status")
        if status not in STATUSES:
            failures.append(f"{rid}: status={status!r} 不在 {sorted(STATUSES)}")
        resolved_by = item.get("resolved_by")
        if status == "resolved":
            if not (isinstance(resolved_by, list) and resolved_by):
                failures.append(f"{rid}: resolved 但没有 resolved_by")
        elif status == "open" and resolved_by:
            failures.append(f"{rid}: open 却带 resolved_by {resolved_by}")
        if status == "open" and not _closure(item):
            failures.append(f"{rid}: open 但没有结案条件（clear_when 或 eliminate）—— 没有结案条件的 open 永远关不掉")
        if status == "resolved":
            pointer = bool(item.get("evidence")) or bool(item.get("evidence_note")) or bool(resolved_by)
            if not pointer:
                warnings.append(f"{rid}: resolved 但 evidence / evidence_note / resolved_by 全空（关闭无据）")
        if "progress" in item and not isinstance(item["progress"], list):
            failures.append(f"{rid}: progress 不是数组（{type(item['progress']).__name__}）")
        for where, ref in _iter_refs(item):
            if not isinstance(ref, str):
                failures.append(f"{rid}: {where} 里有非字符串引用 {ref!r}")
                continue
            if EVIDENCE_ID.fullmatch(ref):
                if ref not in known:
                    failures.append(f"{rid}: {where} 引用了不存在的证据 {ref}")
            elif "/" in ref or ref.endswith((".json", ".md", ".log")):
                if not (ROOT / ref).exists():
                    failures.append(f"{rid}: {where} 指向的路径不存在 {ref}")

    dupes = sorted(k for k, v in seen.items() if v > 1)
    if dupes:
        failures.append("重复 id：" + ", ".join(dupes))
    return failures, warnings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="残留登记表机械门")
    ap.add_argument("--acc", type=Path, default=ACC)
    args = ap.parse_args(argv)
    failures, warnings = check(args.acc)
    for w in warnings:
        print(f"[WARN] {w}")
    if failures:
        for f in failures:
            print(f"[FAIL] {f}")
        print(f"RESULT: FAIL ({len(failures)} issue(s), {len(warnings)} warning(s))")
        return 1
    print(f"RESULT: PASS ({len(warnings)} warning(s))")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
