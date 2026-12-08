"""核 F1–F11 完成矩阵的**结构**与**引用可解析**（e438）。

goal §11 要求交付「F1–F11 完成矩阵」，而 e424 曾抓到一张不成立的引用（说「F1–F11 见 `evidence/e72`」，
实际 e72 是冲突终审请求文件、整个仓库没有 19 项 F 级验收产物）。矩阵本身没人核过：行数、编号、
状态词、引用的测试文件是否还在、证据 id 是否还在台账，全靠人读。

本检查只做机械部分：11 行 F1..F11 齐全无重复、状态词限 `已有|部分|缺失`（去加粗后严格匹配，不做前缀匹配）、
分类合计等于行数、`已有` 必须引用至少一个真实存在的**测试文件**（目录不算、越界跳转不算）、
`部分`/`缺失` 必须写缺口、引用的证据 id（`evidence/eNNN` 或裸 `eNNN`）必须在台账。
它**不判断某一行写得对不对**，也不构成验收声明。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22"
MATRIX = BASE / "f1-f11-completion-matrix.md"
LEDGER = BASE / "evidence-index.json"
STATUS_WORDS = ("已有", "部分", "缺失")
ROW_RE = re.compile(r"^\|\s*\**(F\d{1,2})\**\s*\|")
TOKEN_RE = re.compile(r"`([^`]+)`")
EVIDENCE_ID_RE = re.compile(r"^(?:evidence/)?(e\d{2,3}[a-z]?)$")
MIN_GAP = 6
NODE_SUFFIX = re.compile(r"(::.*|#L?\d+(-\d+)?|:\d+(-\d+)?)$")


def _path_part(token: str) -> str:
    """去掉测试节点后缀（`::node`、`:line`、`#L12`），只留路径部分。"""
    return NODE_SUFFIX.sub("", token).strip()


def _cells(line: str) -> list[str]:
    parts = [c.strip() for c in line.split("|")]
    if parts and parts[0] == "":
        parts = parts[1:]
    if parts and parts[-1] == "":
        parts = parts[:-1]
    return parts


def _strip(cell: str) -> str:
    return cell.replace("**", "").strip()


def check(root: Path = ROOT, matrix: Path | None = None, ledger: Path | None = None) -> tuple[list[str], dict]:
    root = Path(root)
    matrix = Path(matrix) if matrix is not None else root / MATRIX.relative_to(ROOT)
    ledger = Path(ledger) if ledger is not None else root / LEDGER.relative_to(ROOT)
    problems: list[str] = []
    facts: dict = {"rows": 0, "status_counts": {}, "tests_checked": 0, "tests_missing": [], "ids_checked": 0, "ids_unknown": []}

    text = matrix.read_text(encoding="utf-8")
    if "## 0." not in text:
        problems.append("缺少 §0「口径」小节")

    rows = [(i, ln) for i, ln in enumerate(text.splitlines()) if ROW_RE.match(ln)]
    facts["rows"] = len(rows)
    if len(rows) != 11:
        problems.append(f"功能行数为 {len(rows)}，F1–F11 要求 11 项")

    ledger_ids: set[str] = set()
    if ledger.exists():
        data = json.loads(ledger.read_text(encoding="utf-8"))
        entries = data.get("entries")
        if not isinstance(entries, list):
            raise ValueError("evidence-index.json 的 entries 不是列表")
        ledger_ids = {e.get("id") for e in entries if isinstance(e, dict)}
    else:
        problems.append("找不到 evidence-index.json")

    counts = {w: 0 for w in STATUS_WORDS}
    seen: list[str] = []
    tests_root = (root / "tests").resolve()
    for _, line in rows:
        cells = [_strip(c) for c in _cells(line)]
        if len(cells) < 5:
            problems.append(f"行格式异常（应有 #/功能/状态/证据/缺口 五列）：{line[:60]}")
            continue
        fid, status, evidence, gap = cells[0], cells[2], cells[3], cells[4]
        if fid in seen:
            problems.append(f"编号重复：{fid}")
        seen.append(fid)
        if status not in STATUS_WORDS:
            problems.append(f"{fid} 状态词非法（须严格为 已有/部分/缺失）：{status}")
            continue
        counts[status] += 1
        if status in ("部分", "缺失") and len(gap) < MIN_GAP:
            problems.append(f"{fid} 状态为「{status}」却没写缺口")
        if status == "已有" and MIN_GAP > len(evidence):
            problems.append(f"{fid} 标「已有」但证据列为空")
        tests = [t for t in TOKEN_RE.findall(evidence) if _path_part(t).startswith("tests/")]
        for tok in tests:
            facts["tests_checked"] += 1
            rel = _path_part(tok)
            parts = Path(rel).parts
            if Path(rel).is_absolute() or ".." in parts:
                facts["tests_missing"].append(tok)
                problems.append(f"{fid} 引用测试路径越界（含父目录跳转或绝对路径）：{tok}")
                continue
            target = (root / rel)
            if not target.is_file():
                facts["tests_missing"].append(tok)
                kind = "目录不是文件" if target.is_dir() else "不存在"
                problems.append(f"{fid} 引用的测试文件{kind}：{tok}")
                continue
            resolved = target.resolve()
            if tests_root not in resolved.parents:
                facts["tests_missing"].append(tok)
                problems.append(f"{fid} 引用测试路径解析后不在仓库 tests/ 内：{tok}")
        if status == "已有" and not tests:
            problems.append(f"{fid} 标「已有」但没有引用任何测试文件")
        for tok in TOKEN_RE.findall(evidence):
            m = EVIDENCE_ID_RE.match(tok.strip())
            if not m:
                continue
            facts["ids_checked"] += 1
            if m.group(1) not in ledger_ids:
                facts["ids_unknown"].append(tok)
                problems.append(f"{fid} 引用的证据 id 不在台账：{tok}")

    expected = [f"F{i}" for i in range(1, 12)]
    missing = [f for f in expected if f not in seen]
    unexpected = [f for f in seen if f not in expected]
    if missing:
        problems.append(f"缺少编号：{missing}")
    if unexpected:
        problems.append(f"越界编号：{unexpected}")
    facts["status_counts"] = counts
    if sum(counts.values()) != len(rows):
        problems.append(f"状态分类合计 {sum(counts.values())} ≠ 行数 {len(rows)}")
    return problems, facts


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--matrix", default=None)
    ap.add_argument("--json-out", default=None)
    args = ap.parse_args(argv)

    try:
        problems, facts = check(Path(args.root), Path(args.matrix) if args.matrix else None)
    except (OSError, ValueError, KeyError) as exc:
        print(f"[ERROR] 读入失败：{exc}")
        print("RESULT: FAIL (1 issue(s))")
        return 2

    print(
        f"rows={facts['rows']} status_counts={facts['status_counts']} "
        f"tests_checked={facts['tests_checked']} tests_missing={len(facts['tests_missing'])} "
        f"ids_checked={facts['ids_checked']} ids_unknown={len(facts['ids_unknown'])}"
    )
    if problems:
        for p in problems:
            print(f"[FAIL] {p}")
        print(f"RESULT: FAIL ({len(problems)} issue(s))")
    else:
        print("RESULT: PASS (11 项齐全、状态词合法、引用测试与证据均存在)")
    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(
            json.dumps({"ok": not problems, "problems": problems, "facts": facts}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8",
        )
    return 0 if not problems else 2


if __name__ == "__main__":
    raise SystemExit(main())
