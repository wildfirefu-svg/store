"""Q1–Q8 / S1–S10 场景行的完整性门（e451）。

既有门只检查「已写出来的行」：`check_ledger_consistency.check_quality_gates()` 核每行引用的
`eNNN` 是否存在、标「已验证」的行是否引了证据；`check_stability_map.py` 核每个 S 的
C+P+G 与明细逐档一致。两者都不检查**场景是否还在表里**——把 Q6 整行或某个 S 的汇总行
连同明细一起删掉，两个门都照旧 PASS，而 `quality-gates.md` 从 18 行变 17 行没有任何人知道。

本门补的就是这一段：

- `quality-gates.md`：Q1–Q8 与 S1–S10 各至少出现一行（缺任何一个 FAIL）；
- `stability-obligation-assertion-map.md`：S1–S10 的汇总行齐全，且每个 S 至少有一条明细行。

只读、零依赖。用法：`python scripts/check_qs_scenarios.py [--acc PATH]`，退出码 0/1。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACC_DEFAULT = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22"

QUALITY_IDS: tuple[str, ...] = tuple(f"Q{i}" for i in range(1, 9))
STABILITY_IDS: tuple[str, ...] = tuple(f"S{i}" for i in range(1, 11))

ROW_RE = re.compile(r"^\|\s*(Q\d|S\d+)(?=\s|\|)")
DETAIL_RE = re.compile(r"^S(\d+)-(\d+)([a-z])?$")
SUMMARY_RE = re.compile(r"^S(\d+)\b")


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def quality_ids_in(text: str) -> set[str]:
    """`quality-gates.md` 里出现过的 Q/S 场景 id。"""
    found: set[str] = set()
    for line in text.splitlines():
        m = ROW_RE.match(line)
        if m:
            found.add(m.group(1))
    return found


def stability_map_ids(map_text: str) -> tuple[set[str], dict[str, int], list[str]]:
    """→ (汇总行里的 S id 集合, 每个 S 的明细条数, 解析问题)。"""
    summaries: set[str] = set()
    details: dict[str, int] = {}
    problems: list[str] = []
    for line in map_text.splitlines():
        if not line.startswith("|"):
            continue
        cells = _cells(line)
        if len(cells) < 5:
            continue
        first = cells[0]
        dm = DETAIL_RE.match(first)
        if dm:
            sid = f"S{int(dm.group(1))}"
            details[sid] = details.get(sid, 0) + 1
            continue
        if SUMMARY_RE.match(first):
            sid = f"S{int(SUMMARY_RE.match(first).group(1))}"
            if sid in summaries:
                problems.append(f"{sid}: 汇总行重复出现")
            summaries.add(sid)
    return summaries, details, problems


def check(acc: Path = ACC_DEFAULT) -> list[str]:
    acc = Path(acc)
    problems: list[str] = []

    qg = acc / "quality-gates.md"
    if not qg.is_file():
        problems.append(f"quality-gates.md 不存在：{qg}")
        found_quality: set[str] = set()
    else:
        found_quality = quality_ids_in(qg.read_text(encoding="utf-8", errors="replace"))
        for gid in QUALITY_IDS + STABILITY_IDS:
            if gid not in found_quality:
                problems.append(f"quality-gates.md 缺场景行 {gid}")

    sm = acc / "stability-obligation-assertion-map.md"
    if not sm.is_file():
        problems.append(f"稳定性义务映射不存在：{sm}")
        return problems
    summaries, details, parse_problems = stability_map_ids(sm.read_text(encoding="utf-8", errors="replace"))
    problems.extend(parse_problems)
    for sid in STABILITY_IDS:
        if sid not in summaries:
            problems.append(f"稳定性义务映射缺 {sid} 汇总行")
        if details.get(sid, 0) == 0:
            problems.append(f"稳定性义务映射 {sid} 没有明细行")
    return problems


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--acc", default=str(ACC_DEFAULT))
    args = ap.parse_args(argv)
    problems = check(Path(args.acc))
    print(f"quality_ids={len(QUALITY_IDS)} stability_ids={len(STABILITY_IDS)}")
    if problems:
        for p in problems:
            print(f"[FAIL] {p}")
        print(f"RESULT: FAIL ({len(problems)} issue(s))")
        return 1
    print("RESULT: PASS (Q1–Q8 与 S1–S10 均在场，S 汇总行齐全且有明细)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
