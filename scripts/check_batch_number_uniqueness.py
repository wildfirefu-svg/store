"""核「运行台账的批次号唯一」（e688）。

e687 收尾时发现 `status.md` 有两个「第 319 批」（e684 与 e686）——批次号重复不会触发任何
现有门，但会让「按批次号查轮次」静默指错：搜到的是先出现的那条，另一条永远搜不到。

e688 首次全量核对（宽松解析：标题形态在 300 个批次里很不统一，不拿格式当判据）：**11 组**
重复，编号 72/82/96/164/184/193/196/214/299/300/319。164、196、214 是同一 e-id 的标题
连写两次（其中 196 是「事故与更正」小节），其余是「忘了递增、两条不同证据共用一号」。
重排历史编号会改动已发布台账的叙述坐标，故本门把 11 组按「批次号 → e-id 序列」钉死：

1. 每行 `## 第 N 批…` 的 N 必须唯一；
2. 命中 `LEGACY_DUPLICATES` 且该号下 e-id 序列逐位相同 → 记已声明的历史重复（WARN）；
3. 其余任何重复 → FAIL（新增重复不能借历史名义混过去）；
4. 以 `## 第` 开头却解析不出批次号、或批次标题里没有任何 e-id → FAIL（否则改个写法就能绕过本门）；
5. 已声明的重复被修掉（该号只剩一行）→ 只报 WARN 并提示删声明，不逼人重写已发布编号。

要把「历史重复」也变成硬失败，把 `LEGACY_DUPLICATES` 清空即可——那时本门会一直红到编号
真的重排完成。这只是台账卫生，不构成产品缺陷（见 R-88）。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22"
STATUS = BASE / "status.md"

#: 行首批次标题。历史标题形态不统一（有的带日期、有的带副标题），只认「## 第 N 批」这一前缀。
HEADING_RE = re.compile(r"^##\s+第\s*(\d+)\s*批")
#: 「## 第」开头却不是批次标题（如「## 第 N 批（待定）」），用于抓解析不出的行。
LOOSE_RE = re.compile(r"^##\s+第")
#: 规范形态：`## 第 N 批（eXXX，YYYY-MM-DD）`，仅用于统计口径，不作判据。
CANONICAL_RE = re.compile(
    r"^##\s+第\s*\d+\s*批\s*[（(]\s*(e\d{2,3}[a-z]?)\s*[，,]\s*(\d{4}-\d{2}-\d{2})\s*[）)]\s*$"
)
EID_RE = re.compile(r"e\d{2,3}[a-z]?")

#: 门建立前就存在的重复组：批次号 → 该号下按文件顺序出现的 e-id 序列（逐位比对）。
LEGACY_DUPLICATES: dict[int, tuple[str, ...]] = {
    72: ("e431", "e432"),
    82: ("e443", "e444"),
    96: ("e458", "e459"),
    164: ("e527", "e527"),
    184: ("e547", "e548"),
    193: ("e556", "e557"),
    196: ("e560", "e560"),
    214: ("e578", "e578"),
    299: ("e664", "e663"),
    300: ("e665", "e664"),
    319: ("e684", "e686"),
}


def collect(text: str) -> tuple[dict[int, list[tuple[int, tuple[str, ...]]]], list[str], int, int]:
    """→ (批次号 → [(行号, e-id 序列)], 问题行, 规范标题数, 批次标题总数)。"""
    batches: dict[int, list[tuple[int, tuple[str, ...]]]] = {}
    bad: list[str] = []
    canonical = total = 0
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.rstrip("\r")
        m = HEADING_RE.match(line)
        if m:
            total += 1
            canonical += 1 if CANONICAL_RE.match(line) else 0
            eids = tuple(EID_RE.findall(line))
            if not eids:
                bad.append(f"第 {lineno} 行「{line[:70]}」是批次标题但没有 e-id —— 无法追溯证据")
            batches.setdefault(int(m.group(1)), []).append((lineno, eids))
        elif LOOSE_RE.match(line):
            bad.append(f"第 {lineno} 行「{line[:70]}」以「## 第」开头却解析不出批次号")
    return batches, bad, canonical, total


def check(status: Path = STATUS) -> tuple[list[str], dict]:
    problems: list[str] = []
    if not status.is_file():
        return [f"找不到运行台账：{status}"], {}

    batches, bad, canonical, total = collect(status.read_text(encoding="utf-8"))
    problems.extend(bad)

    legacy: list[str] = []
    stale: list[str] = []
    for num in sorted(batches):
        rows = batches[num]
        seen = tuple(e for _, ids in rows for e in ids)
        where = "、".join(f"行 {ln}（{'/'.join(ids) or '无 e-id'}）" for ln, ids in rows)
        if len(rows) == 1:
            if num in LEGACY_DUPLICATES:
                stale.append(f"第 {num} 批已不再重复（{where}），可从 LEGACY_DUPLICATES 删掉该声明")
            continue
        declared = LEGACY_DUPLICATES.get(num)
        if declared is not None and seen == declared:
            legacy.append(f"第 {num} 批 ×{len(rows)}：{where}")
        elif declared is not None:
            problems.append(f"第 {num} 批的重复身份与声明不符：声明 {declared}，实测 {seen}（{where}）"
                            "—— 历史重复不能换人，须重新核对编号")
        else:
            problems.append(f"第 {num} 批出现 {len(rows)} 次：{where}")

    facts = {
        "headings": total,
        "distinct": len(batches),
        "canonical": canonical,
        "variant": total - canonical,
        "legacy_duplicates": legacy,
        "stale_legacy": stale,
    }
    return problems, facts


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--status", default=None)
    ap.add_argument("--json-out", default=None)
    args = ap.parse_args(argv)

    status = Path(args.status) if args.status else Path(args.root) / STATUS.relative_to(ROOT)
    problems, facts = check(status)
    if facts:
        print(f"headings={facts['headings']} distinct={facts['distinct']} "
              f"canonical={facts['canonical']} variant={facts['variant']} "
              f"legacy_dup={len(facts['legacy_duplicates'])} problems={len(problems)}")
        for hit in facts["legacy_duplicates"]:
            print(f"[WARN] 已声明的历史重复 {hit}（R-88：不重排已发布编号）")
        for msg in facts["stale_legacy"]:
            print(f"[WARN] {msg}")
    if problems:
        for p in problems:
            print(f"[FAIL] {p}")
        print(f"RESULT: FAIL ({len(problems)} issue(s))")
    else:
        print(f"RESULT: PASS (批次号唯一；{len(facts.get('legacy_duplicates', []))} 组历史重复按 R-88 钉死，未新增)")
    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(
            json.dumps({"ok": not problems, "problems": problems, "facts": facts}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8",
        )
    return 0 if not problems else 2


if __name__ == "__main__":
    raise SystemExit(main())
