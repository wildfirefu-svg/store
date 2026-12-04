"""用户可见的「已知限制」是否覆盖了全部交付阻断残留。

背景（e484）：`residue-registry.json` 里 `blocks_delivery: true` 的 open 残留，
意味着当前交付物件在用户那里会直接出问题（例如装载目录装不上、磁盘载荷与清单不符）。
但用户能读到的只有 `docs/user/known-limitations.md`，它此前是手写散文：
散文里可能恰好描述了现象、也可能完全没提；没有任何门把「阻断交付的残留」与「用户被告知了什么」对起来。

判据：
1. 每个 open 且 `blocks_delivery: true` 的残留，必须在 `limitation-disclosure-map.md` 里有且只有一行；
2. 该行的「章节锚点」必须在已知限制文档里真实存在（按标题行前缀匹配）；
3. 该行的「必现文字」必须出现在那一节的正文里（不是全文任意位置）；
4. 映射到不存在或已结案的残留 = 陈旧声明，FAIL；
5. 同一残留出现两行 = 重复，FAIL。

边界：只判「用户能看到一句明确的说明」，不判这句说明是否充分、是否好懂；措辞质量由人审。
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ACC = Path("docs/acceptance/software-delivery/r13-2026-10-22")
DOC = Path("docs/user/known-limitations.md")
MAP = ACC / "limitation-disclosure-map.md"
REGISTRY = ACC / "residue-registry.json"

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
ROW_RE = re.compile(r"^\|\s*(R-[A-Za-z0-9\-]+)\s*\|\s*(#{1,6}\s+[^|]+?)\s*\|\s*([^|]+?)\s*\|")
MIN_PHRASE = 6


def sections(text: str) -> list[tuple[int, str, int, int]]:
    """返回 (level, title, start, end) —— 段落按标题切分，end 为下一个同级或更高级标题的起始行。"""
    lines = text.splitlines()
    heads: list[tuple[int, str, int]] = []
    for idx, line in enumerate(lines):
        m = HEADING_RE.match(line)
        if m:
            heads.append((len(m.group(1)), m.group(2).strip(), idx))
    out: list[tuple[int, str, int, int]] = []
    for pos, (level, title, start) in enumerate(heads):
        end = len(lines)
        for level2, _title2, start2 in heads[pos + 1 :]:
            if level2 <= level:
                end = start2
                break
        out.append((level, title, start, end))
    return out


def section_body(text: str, anchor: str) -> str | None:
    """anchor 形如 `## 3.` / `### 4.1` —— 按标题行前缀匹配后返回该节正文（含标题行）。"""
    anchor = anchor.strip()
    lines = text.splitlines()
    starts = [i for i, line in enumerate(lines) if line.startswith(anchor)]
    if len(starts) != 1:
        return None
    start = starts[0]
    level = len(anchor) - len(anchor.lstrip("#"))
    end = len(lines)
    for idx in range(start + 1, len(lines)):
        m = HEADING_RE.match(lines[idx])
        if m and len(m.group(1)) <= level:
            end = idx
            break
    return "\n".join(lines[start:end])


def parse_map(text: str) -> tuple[dict[str, list[tuple[str, str]]], list[str]]:
    rows: dict[str, list[tuple[str, str]]] = {}
    problems: list[str] = []
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        m = ROW_RE.match(line)
        if not m:
            continue
        rid, anchor, phrase = m.group(1), m.group(2).strip(), m.group(3).strip()
        if len(phrase) < MIN_PHRASE:
            problems.append(f"{rid}: 「必现文字」过短（{phrase!r}），写不出可检查的说明")
            continue
        rows.setdefault(rid, []).append((anchor, phrase))
    return rows, problems


def open_blocking(registry: dict) -> list[str]:
    items = registry.get("items") or []
    return sorted(
        item["id"]
        for item in items
        if item.get("status") != "resolved" and item.get("blocks_delivery")
    )


def evaluate(
    *,
    doc_text: str,
    map_text: str,
    registry: dict,
) -> list[str]:
    problems: list[str] = []
    rows, row_problems = parse_map(map_text)
    problems.extend(row_problems)

    items = registry.get("items") or []
    known = {item["id"] for item in items}
    resolved = {item["id"] for item in items if item.get("status") == "resolved"}
    blocking = open_blocking(registry)

    for rid, entries in rows.items():
        if rid not in known:
            problems.append(f"{rid}: 映射表里有、残留台账里没有")
        elif rid in resolved:
            problems.append(f"{rid}: 已结案却仍在映射表里（陈旧声明）")
        if len(entries) > 1:
            problems.append(f"{rid}: 映射表出现 {len(entries)} 行（同一残留只能声明一处）")

    for rid in blocking:
        if rid not in rows:
            problems.append(f"{rid}: 阻断交付的 open 残留没有被用户可见的限制说明覆盖")

    for rid in blocking:
        for anchor, phrase in rows.get(rid, []):
            body = section_body(doc_text, anchor)
            if body is None:
                problems.append(f"{rid}: 章节锚点 {anchor!r} 在 {DOC.as_posix()} 里不存在或不唯一")
                continue
            if phrase not in body:
                problems.append(f"{rid}: 该节正文里没有出现「{phrase}」")

    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=None, help="仓库根（默认脚本上一级）")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args(argv)

    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parent.parent
    doc_path = root / DOC
    map_path = root / MAP
    registry_path = root / REGISTRY

    for path in (doc_path, map_path, registry_path):
        if not path.exists():
            print(f"[FAIL] 缺文件：{path}")
            print("RESULT: FAIL (1 issue(s))")
            return 1

    registry = json.loads(registry_path.read_bytes().decode("utf-8"))
    problems = evaluate(
        doc_text=doc_path.read_bytes().decode("utf-8"),
        map_text=map_path.read_bytes().decode("utf-8"),
        registry=registry,
    )

    blocking = open_blocking(registry)
    declared, _ = parse_map(map_path.read_bytes().decode("utf-8"))
    print(
        f"doc={DOC.as_posix()} blocking_open={len(blocking)} declared={len(declared)}"
    )
    for problem in problems:
        print(f"[FAIL] {problem}")
    if args.json:
        print(json.dumps(problems, ensure_ascii=False))
    verdict = "PASS" if not problems else "FAIL"
    print(f"RESULT: {verdict} ({len(problems)} issue(s))")
    return 0 if not problems else 1


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
