"""残留条目的可问责门：open 的条目必须说清「是什么问题、谁负责、怎么才能关、证据在哪」。

`scripts/check_residues.py` 只查机械一致性（id 唯一、状态词表、`eNNN` 能解析、关闭有 `resolved_by`），
不查条目本身是否**可被第三方审核**。实际登记表里存在三种不一致的写法：

- 问题陈述有的写 `subject`，有的写 `title`，有的只有 `detail`（还可能是数组）或 `notes`；
- 出口条件有的写 `resolution`（已做）、有的写 `eliminate`（待定的修法）、有的写 `clear_when`（何时可关）、
  有的写 `fix_proposal` / `next_action` / `prep`；
- 证据有的在 `evidence` / `evidence_artifacts` / `evidence_extra`，有的只在 `progress[].evidence`，
  有的干脆没有，靠散文描述。

于是「open」在审核方眼里可能是「在等谁、等到什么算完」都没写。本门用**并集词表**认这些别名（不要求统一
写法，只要求四件事各有一个落点），并把 `evidence_ids` 当台账引用机械核对：

1. 任何条目（open / resolved）都必须有问题陈述（`subject|title|summary|detail|notes` 之一非空）；
2. `open` 条目必须有负责人（`owner|owner_phase|phase` 之一非空）；
3. `open` 条目必须有出口（`resolution|eliminate|clear_when|fix_proposal|next_action|prep` 之一非空）——
   `progress` / `round_notes` 只是历史叙述，不算出口；
4. `open` 条目必须有证据锚（`evidence|evidence_artifacts|evidence_extra|evidence_note|resolved_by`
   之一非空，或某条 `progress[].evidence` 非空）；
5. `evidence_ids` 若存在必须是 `eNNN` 数组，且每个都在 `evidence-index.json` 里真实存在。

只核可问责性，不判问题是否解决、也不判出口是否合理——那是审核方的判断。

退出码：0 = 无失败项；1 = 有失败项。
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACC = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22"

STATEMENT_FIELDS = ("subject", "title", "summary", "detail", "notes")
OWNER_FIELDS = ("owner", "owner_phase", "phase")
EXIT_FIELDS = ("resolution", "eliminate", "clear_when", "fix_proposal", "next_action", "prep")
EVIDENCE_FIELDS = (
    "evidence",
    "evidence_artifacts",
    "evidence_extra",
    "evidence_note",
    "evidence_ids",
    "resolved_by",
)
EVIDENCE_ID = re.compile(r"e\d+[a-z]?")


def _filled(item: dict, names: tuple[str, ...]) -> bool:
    """只看具名字段。`progress` 的兜底**不能**通用：它带 evidence 字段，
    通用兜底会让缺 owner 的条目在 owner 检查上假绿（R-17 就是这样躲过一版的）。"""
    for name in names:
        value = item.get(name)
        if isinstance(value, str) and value.strip():
            return True
        if isinstance(value, (list, dict)) and len(value) > 0:
            return True
    return False


def _has_progress_evidence(item: dict) -> bool:
    progress = item.get("progress")
    return isinstance(progress, list) and any(
        isinstance(entry, dict) and entry.get("evidence") for entry in progress
    )


def check(acc: Path) -> list[str]:
    """返回失败项清单；空清单即通过。"""
    failures: list[str] = []
    try:
        registry = json.loads((acc / "residue-registry.json").read_text(encoding="utf-8"))
        index = json.loads((acc / "evidence-index.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"输入读不出：{exc}"]
    items = registry.get("items")
    if not isinstance(items, list):
        return ["residue-registry.json: items 必须是数组"]
    known = {e.get("id") for e in index.get("entries", []) if isinstance(e, dict)}

    for item in items:
        if not isinstance(item, dict):
            failures.append("存在非对象条目")
            continue
        rid = item.get("id")
        if not isinstance(rid, str) or not rid.strip():
            failures.append("条目缺非空 id")
            continue
        if not _filled(item, STATEMENT_FIELDS):
            failures.append(f"{rid}: 没有问题陈述（{'/'.join(STATEMENT_FIELDS)} 全空）")
        open_item = item.get("status") == "open"
        if open_item and not _filled(item, OWNER_FIELDS):
            failures.append(f"{rid}: open 但没有负责人（{'/'.join(OWNER_FIELDS)} 全空）")
        if open_item and not _filled(item, EXIT_FIELDS):
            failures.append(f"{rid}: open 但没有出口（{'/'.join(EXIT_FIELDS)} 全空；progress 不算出口）")
        if open_item and not (_filled(item, EVIDENCE_FIELDS) or _has_progress_evidence(item)):
            failures.append(f"{rid}: open 但没有证据锚（{'/'.join(EVIDENCE_FIELDS)} 与 progress[].evidence 全空）")
        ids = item.get("evidence_ids")
        if ids is not None:
            if not isinstance(ids, list) or not all(isinstance(v, str) for v in ids):
                failures.append(f"{rid}: evidence_ids 必须是字符串数组")
            else:
                for ref in ids:
                    if not EVIDENCE_ID.fullmatch(ref):
                        failures.append(f"{rid}: evidence_ids 里有非法编号 {ref!r}")
                    elif ref not in known:
                        failures.append(f"{rid}: evidence_ids 引用了台账里不存在的证据 {ref}")
    return failures


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="残留条目可问责门")
    ap.add_argument("--acc", type=Path, default=ACC)
    args = ap.parse_args(argv)
    failures = check(args.acc)
    try:
        registry = json.loads((args.acc / "residue-registry.json").read_text(encoding="utf-8"))
        items = [i for i in registry.get("items", []) if isinstance(i, dict)]
        open_count = sum(1 for i in items if i.get("status") == "open")
        print(f"residues={len(items)} open={open_count} flagged={len(failures)}")
    except (OSError, json.JSONDecodeError):
        pass
    if failures:
        for failure in failures:
            print(f"[FAIL] {failure}")
        print(f"RESULT: FAIL ({len(failures)} issue(s))")
        return 1
    print("RESULT: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
