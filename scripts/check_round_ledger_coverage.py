"""核「每个证据条目是否进了运行台账」（e423，e425 按裁定重写解析与分母）。

`status.md` 的逐轮台账三次被发现有整段漏记（e368 补 39–50 批、e403 补 51–60 批、e420 补
61–64 批），每次都是某天偶然翻到才发现的。本检查把「条目必须出现在台账里」变成机器判据。

e423 首版被裁定指出五处误绿，本版对应：

1. 缺口小节只按**独立整行二级标题**识别（`## 台账覆盖缺口…`），不再用 `text.find`
   命中正文里的反引号引用；重复标题 FAIL；三级标题等「形似但不合法」的标题 FAIL。
2. 缺口声明行**先识别、再校验**：`- <id>：<理由>`；id 形态非法、缺冒号、理由过短都 FAIL，
   畸形声明不会被正则悄悄过滤掉。
3. 证据索引先整体验结构（顶层 `entries` 必须是列表、每行必须是含字符串 `id` 的对象、
   id 形态合法且唯一），坏行不被丢弃，分母也不按「剩下的好行」缩小。
4. 缺口 id 重复（同一节或跨节）FAIL。
5. 原始列之间有交集，输出的不是「互斥分类」而是**有交集的集合计数与总数校验**：先在
   `exact`（正文点名）/`range_only`（只被区间写法
   覆盖）/`gap`（仅在缺口小节登记）。三者交集单列 `overlap`，不再直接相加。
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
LEDGER = BASE / "evidence-index.json"
GAP_HEADING_PREFIX = "台账覆盖缺口"
ID_RE = re.compile(r"^e\d{2,3}[a-z]?$")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
RANGE_RE = re.compile(r"(?<![0-9A-Za-z])(e\d{2,3}[a-z]?)\s*[–\-—~]\s*(e\d{2,3}[a-z]?)")
DECL_RE = re.compile(r"^-\s*(\S+?)\s*[：:]\s*(.*)$")


def _sections(text: str) -> tuple[str, list[str], list[str]]:
    """→ (去掉缺口节的正文, 每个缺口节正文列表, 问题列表)。"""
    lines = text.splitlines(keepends=True)
    problems: list[str] = []
    body_parts: list[str] = []
    gaps: list[str] = []
    known_gap_headings: list[int] = []
    i = 0
    while i < len(lines):
        ln = lines[i]
        m = HEADING_RE.match(ln.rstrip("\r\n"))
        if m and GAP_HEADING_PREFIX in m.group(2).replace("`", ""):
            level, title = len(m.group(1)), m.group(2).strip()
            if level != 2 or "`" in m.group(2) or not title.startswith(GAP_HEADING_PREFIX):
                problems.append(f"第 {i + 1} 行「{ln.strip()[:60]}」形似缺口标题但不合法（须为二级标题且以「{GAP_HEADING_PREFIX}」开头）")
                body_parts.append(ln)
                i += 1
                continue
            known_gap_headings.append(i)
            j = i + 1
            chunk: list[str] = []
            while j < len(lines):
                m2 = HEADING_RE.match(lines[j].rstrip("\r\n"))
                if m2 and len(m2.group(1)) <= 2:
                    break
                chunk.append(lines[j])
                j += 1
            gaps.append("".join(chunk))
            i = j
            continue
        body_parts.append(ln)
        i += 1
    if len(gaps) > 1:
        problems.append(f"缺口小节出现 {len(gaps)} 次（行 {known_gap_headings}）—— 必须恰好一处")
    return "".join(body_parts), gaps, problems


def _load_ids(ledger: Path) -> tuple[list[str], list[str]]:
    """整体校验索引结构；返回 (唯一 id 列表, 问题列表)。"""
    problems: list[str] = []
    try:
        raw = json.loads(ledger.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001 - 索引坏了要报清楚
        return [], [f"证据索引无法解析：{exc}"]
    if not isinstance(raw, dict):
        return [], ["证据索引顶层不是对象"]
    entries = raw.get("entries")
    if not isinstance(entries, list):
        return [], ["证据索引 `entries` 不是列表"]
    ids: list[str] = []
    for n, row in enumerate(entries, 1):
        if not isinstance(row, dict):
            problems.append(f"证据索引第 {n} 行不是对象")
            continue
        rid = row.get("id")
        if not isinstance(rid, str) or not rid:
            problems.append(f"证据索引第 {n} 行缺少字符串 id")
            continue
        if not ID_RE.match(rid):
            problems.append(f"证据索引第 {n} 行 id 形态非法：{rid}")
            continue
        ids.append(rid)
    dupes = sorted({i for i in ids if ids.count(i) > 1})
    if dupes:
        problems.append(f"证据索引里 id 重复：{', '.join(dupes[:10])}")
    return list(dict.fromkeys(ids)), problems


def _parse_gap(gaps: list[str], ids: list[str]) -> tuple[dict[str, str], list[str]]:
    reasons: dict[str, str] = {}
    problems: list[str] = []
    for chunk in gaps:
        for line in chunk.splitlines():
            s = line.strip()
            if not s.startswith("-"):
                continue
            if "：" not in s and ":" not in s:
                problems.append(f"缺口声明行缺少「id：理由」分隔：{s[:60]}")
                continue
            m = DECL_RE.match(s)
            if not m:
                problems.append(f"缺口声明行无法解析：{s[:60]}")
                continue
            gid, reason = m.group(1), m.group(2).strip()
            if not ID_RE.match(gid):
                problems.append(f"缺口声明 id 形态非法：{gid}")
                continue
            if gid in reasons:
                problems.append(f"缺口声明重复登记 {gid}")
                continue
            if len(reason) < 8:
                problems.append(f"缺口声明 {gid} 的理由过短（需说明为何未进台账）")
            if gid not in ids:
                problems.append(f"缺口声明登记的 {gid} 不在证据索引中")
            reasons[gid] = reason
    return reasons, problems


def _exact(body: str, ids: list[str]) -> set[str]:
    return {i for i in ids if re.search(rf"(?<![0-9A-Za-z]){re.escape(i)}(?![0-9A-Za-z])", body)}


def _ranged(body: str, ids: list[str]) -> set[str]:
    hit: set[str] = set()
    for m in RANGE_RE.finditer(body):
        lo = int(re.sub(r"\D", "", m.group(1)))
        hi = int(re.sub(r"\D", "", m.group(2)))
        hit |= {i for i in ids if lo <= int(re.sub(r"\D", "", i)) <= hi}
    return hit


def check(root: Path = ROOT, status: Path | None = None, ledger: Path | None = None) -> tuple[list[str], dict]:
    root = Path(root)
    status = Path(status) if status is not None else root / STATUS.relative_to(ROOT)
    ledger = Path(ledger) if ledger is not None else root / LEDGER.relative_to(ROOT)
    problems: list[str] = []

    ids, id_problems = _load_ids(ledger)
    problems.extend(id_problems)
    if not ids:
        problems.append("证据索引里解析不到任何条目 id —— 不能判通过")
        return problems, {"entries": 0, "unique": 0}

    body, gaps, sec_problems = _sections(status.read_text(encoding="utf-8"))
    problems.extend(sec_problems)
    reasons, gap_problems = _parse_gap(gaps, ids)
    problems.extend(gap_problems)

    exact = _exact(body, ids)
    ranged = _ranged(body, ids) - exact
    in_gap = set(reasons)
    missing = [i for i in ids if i not in exact and i not in ranged and i not in in_gap]

    facts = {
        "entries": len(ids),
        "unique": len(set(ids)),
        "gap_sections": len(gaps),
        "exact": len(exact),
        "range_only": len(ranged),
        "gap": len(in_gap),
        "overlap_body_gap": sorted(exact & in_gap),
        "overlap_range_gap": sorted(ranged & in_gap),
        "missing": missing,
        "stale_gap": sorted(in_gap & (exact | ranged)),
        "sum_check": len(exact) + len(ranged) + len(in_gap) - len(exact & in_gap) - len(ranged & in_gap),
    }
    if facts["sum_check"] != facts["unique"]:
        problems.append(
            f"分类不互斥或漏项：exact {len(exact)} + range_only {len(ranged)} + gap {len(in_gap)} "
            f"- 交集 {len(exact & in_gap) + len(ranged & in_gap)} = {facts['sum_check']}，应等于唯一 id 数 {facts['unique']}"
        )
    if missing:
        if not gaps:
            problems.append(f"{status.name}: 缺少「## {GAP_HEADING_PREFIX}」小节 —— 有未覆盖条目却无处登记")
        problems.append(f"{len(missing)} 个条目既未进批次台账、也未登记缺口：{', '.join(missing[:12])}")
    return problems, facts


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--status", default=None)
    ap.add_argument("--ledger", default=None)
    ap.add_argument("--json-out", default=None)
    args = ap.parse_args(argv)

    problems, facts = check(
        Path(args.root), Path(args.status) if args.status else None, Path(args.ledger) if args.ledger else None
    )
    if facts.get("entries"):
        print(
            f"entries={facts['entries']} unique={facts['unique']} exact={facts['exact']} "
            f"range_only={facts['range_only']} gap={facts['gap']} "
            f"overlap={len(facts['overlap_body_gap']) + len(facts['overlap_range_gap'])} "
            f"missing={len(facts['missing'])} stale_gap={len(facts['stale_gap'])}"
        )
    for gid in facts.get("stale_gap", []):
        print(f"[WARN] 缺口小节仍列 {gid}，但它已进正文叙述 —— 可从缺口表移除")
    if problems:
        for p in problems:
            print(f"[FAIL] {p}")
        print(f"RESULT: FAIL ({len(problems)} issue(s))")
    else:
        print("RESULT: PASS (每个条目都已进台账或登记缺口，交集扣除后计数与总数一致)")
    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(
            json.dumps({"ok": not problems, "problems": problems, "facts": facts}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8",
        )
    return 0 if not problems else 2


if __name__ == "__main__":
    raise SystemExit(main())
