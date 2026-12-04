"""S1–S10 稳定性义务映射的机械门。

检查四件事（只读、零费用）：

1. **C 行必须给出可核验的断言位置**：`tests/<file>.py:LINE` 或 `tests/<file>.py::<test>`；
   文件必须存在，行号不得越过文件长度，`::node` 必须出现在 `pytest --collect-only` 结果里。
   （防止「映射写 C，测试已改名/删除/行号早已漂走」。）
2. **计数自洽**：每个 S 的汇总行 `C + P + G == 子句数`，且与明细行逐档计数一致。
3. **判定词可识别**：明细行的判定单元格必须以 C/P/G 开头（允许「C（校验器单元级）」这类限定语）。
4. **P/G 行写明缺口**：判定为 P 或 G 的行，行内要出现「缺」或「未」。

用法：`python scripts/check_stability_map.py [--map PATH] [--no-collect]`。
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MAP = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22/stability-obligation-assertion-map.md"

DETAIL_RE = re.compile(r"^S(\d+)-(\d+)([a-z])?$")
SUMMARY_RE = re.compile(r"^S(\d+)\b")
CITE_RE = re.compile(r"(tests/[\w/]+\.py)(?::(\d+)|::([\w\[\]\-\.]+))")
VERDICT_RE = re.compile(r"^([CPG])\b")


def split_row(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse(map_path: Path) -> tuple[list[dict], dict[str, tuple[int, int, int, int]], list[str]]:
    rows: list[dict] = []
    summary: dict[str, tuple[int, int, int, int]] = {}
    problems: list[str] = []
    for line in map_path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = split_row(line)
        if len(cells) < 5:
            continue
        first = cells[0]
        m = DETAIL_RE.match(first)
        if m:
            verdict_idx = next((i for i, c in enumerate(cells) if VERDICT_RE.match(c)), None)
            if verdict_idx is None:
                problems.append(f"明细行缺 C/P/G 判定：{first} {cells[1][:40]}")
                continue
            cm = CITE_RE.search(" | ".join(cells))
            rows.append({
                "sid": first,
                "clause": cells[1] if len(cells) > 1 else "",
                "verdict": VERDICT_RE.match(cells[verdict_idx]).group(1),
                "cite": (cm.group(1), cm.group(2), cm.group(3)) if cm else None,
                "raw": line,
            })
        elif SUMMARY_RE.match(first):
            nums = [c for c in cells if c.isdigit()]
            if len(nums) >= 4:
                summary[first.split()[0]] = (int(nums[0]), int(nums[1]), int(nums[2]), int(nums[3]))
    return rows, summary, problems


def collect_nodes(files: list[Path]) -> set[str]:
    if not files:
        return set()
    cmd = [sys.executable, "-m", "pytest", "--collect-only", "-q", "--no-header", *[str(f) for f in files]]
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    nodes: set[str] = set()
    for line in proc.stdout.splitlines():
        line = line.strip()
        if line.startswith("tests/") and "::" in line:
            nodes.add(line.split(" ")[0])
    return nodes


def check(map_path: Path, *, collect: bool = True) -> list[str]:
    if not map_path.exists():
        return [f"映射文件不存在：{map_path}"]
    rows, summary, problems = parse(map_path)
    if not rows:
        problems.append("没有解析到任何 S 明细行（表格格式变了？）")
    if not summary:
        problems.append("没有解析到 S 汇总行")

    per = Counter((r["sid"].split("-")[0], r["verdict"]) for r in rows)
    for sid, (clauses, c, p, g) in sorted(summary.items()):
        if c + p + g != clauses:
            problems.append(f"{sid}: 汇总 C+P+G={c + p + g} 不等于子句数 {clauses}")
        for v, want in (("C", c), ("P", p), ("G", g)):
            got = per.get((sid, v), 0)
            if got != want:
                problems.append(f"{sid}: 汇总 {v}={want}，明细 {v}={got}")

    cite_files: dict[str, Path] = {}
    for r in rows:
        if r["verdict"] in {"P", "G"} and "缺" not in r["raw"] and "未" not in r["raw"]:
            problems.append(f"{r['sid']}: 判定 {r['verdict']} 但没写缺口（行内无「缺/未」）")
        if r["verdict"] != "C":
            continue
        if not r["cite"]:
            problems.append(f"{r['sid']}: 判定 C 但没给出 tests/… 断言位置")
            continue
        rel, line, node = r["cite"]
        f = ROOT / rel
        if not f.exists():
            problems.append(f"{r['sid']}: 引用的测试文件不存在 {rel}")
            continue
        cite_files[rel] = f
        if line is not None:
            total = len(f.read_text(encoding="utf-8", errors="replace").splitlines())
            if int(line) > total:
                problems.append(f"{r['sid']}: 引用行号 {rel}:{line} 超出文件长度 {total}")

    if collect and cite_files:
        wanted = sorted({r["cite"][2] for r in rows if r["cite"] and r["cite"][2]})
        nodes = collect_nodes(sorted(cite_files.values()))
        if not nodes:
            problems.append("pytest --collect-only 未收集到节点（引用文件或环境有问题）")
        for name in wanted:
            if not any(n.endswith("::" + name) for n in nodes):
                problems.append(f"引用的测试节点不在 collect-only 结果里（可能已改名/删除）：::{name}")
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="S1–S10 稳定性义务映射的机械门")
    ap.add_argument("--map", type=Path, default=DEFAULT_MAP)
    ap.add_argument("--no-collect", action="store_true", help="跳过 pytest 收集，只做静态检查")
    args = ap.parse_args(argv)
    problems = check(args.map, collect=not args.no_collect)
    if problems:
        for p in problems:
            print(f"[FAIL] {p}")
        print(f"RESULT: FAIL ({len(problems)} issue(s))")
        return 1
    print("RESULT: PASS (S 汇总计数自洽；C 行的测试文件/行号/节点均真实存在)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
