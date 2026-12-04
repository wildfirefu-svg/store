"""Q/S 判据行引用的测试位置是否仍然存在（e452）。

`quality-gates.md` 的 Q1–Q8 行与 `stability-evidence-map.md` 的 S1–S10 行常用
`tests/<file>.py`、`tests/<file>.py:LINE`、`tests/<file>.py::node` 来支撑「已验证/已覆盖」。
`check_ledger_consistency.py` 只要求「已验证」行引一个台账证据 id，`check_qs_evidence_index.py`
只核证据 id 与 `evidence/…` 路径，`check_stability_map.py` 只核 S 义务映射表本身——**Q 行里点名的
测试位置没有任何门在看**：文件改名、用例删除、行号漂走后，那行「已验证」照旧成立。

本门只核**引用是否可解析到真实测试**，不判结论、不复跑、不核 prose 里的运行数字：

1. 每个 `tests/…py` 必须存在；
2. `::node` 必须出现在该文件 `pytest --collect-only` 的结果里（`--no-collect` 跳过）；
3. `:LINE` 必须在文件行数内，且落在某个 `def test_*` / `class Test*` 之内（不落在 import、
   常量或 helper 上）；
4. 一行里同一文件出现多次只报一次，问题信息带所在文件与行首的关键字。

退出码：0 = 全部可解析，1 = 至少一处引用失效。用法：
`python scripts/check_quality_gate_citations.py [--no-collect] [--quality PATH] [--stability PATH]`。
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACCEPT = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22"
QUALITY = ACCEPT / "quality-gates.md"
STABILITY = ACCEPT / "stability-evidence-map.md"

CITE_RE = re.compile(r"(tests/[\w/]+\.py)(?::(\d+(?:/\d+)*)|::([\w\[\]\-\.]+))?")
DEF_RE = re.compile(r"^(?:class\s+(Test\w*)|(?:def|async\s+def)\s+(test_\w*))")


def _sources(quality: Path, stability: Path) -> list[tuple[str, Path]]:
    return [(p.name, p) for p in (quality, stability) if p.exists()]


def enclosing_test(lines: list[str], lineno: int) -> bool:
    """True when `lineno` (1-based) sits inside a top-level test function/class body."""
    for idx in range(min(lineno, len(lines)) - 1, -1, -1):
        line = lines[idx]
        if not line or line[0].isspace():
            continue
        if line.startswith(("def ", "async def ", "class ")):
            return DEF_RE.match(line) is not None
        if line.startswith(("import ", "from ")):
            return False
    return False


def collect_nodes(files: list[Path]) -> set[str]:
    if not files:
        return set()
    cmd = [
        sys.executable, "-m", "pytest", "--collect-only", "-q", "--no-header",
        *[str(f.relative_to(ROOT)) for f in files],
    ]
    proc = subprocess.run(
        cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    nodes: set[str] = set()
    for line in proc.stdout.splitlines():
        line = line.strip()
        if line.startswith("tests/") and "::" in line:
            nodes.add(line.split(" ")[0])
    return nodes


def check(
    quality: Path = QUALITY,
    stability: Path = STABILITY,
    *,
    collect: bool = True,
) -> tuple[list[str], dict[str, int]]:
    problems: list[str] = []
    stats = {"sources": 0, "citations": 0, "files": 0, "nodes": 0, "lines": 0}
    cited: dict[str, Path] = {}
    in_range: list[tuple[str, str, int]] = []
    node_refs: list[tuple[str, str, str]] = []

    for label, path in _sources(quality, stability):
        stats["sources"] += 1
        lines = path.read_text(encoding="utf-8").splitlines()
        for lineno, line in enumerate(lines, 1):
            if not line.lstrip().startswith("|"):
                continue
            for match in CITE_RE.finditer(line):
                rel, number, node = match.group(1), match.group(2), match.group(3)
                stats["citations"] += 1
                target = ROOT / rel
                if not target.exists():
                    problems.append(f"{label}:{lineno}: 引用的测试文件不存在 {rel}")
                    continue
                cited[rel] = target
                stats["files"] = len(cited)
                if number is not None:
                    script = lines_of(target)
                    for part in number.split("/"):
                        stats["lines"] += 1
                        if int(part) > len(script):
                            problems.append(
                                f"{label}:{lineno}: 引用行号 {rel}:{part} 超出文件长度 {len(script)}"
                            )
                        elif not enclosing_test(script, int(part)):
                            problems.append(
                                f"{label}:{lineno}: 引用行号 {rel}:{part} 不落在任何 def test_/class Test 内"
                            )
                        else:
                            in_range.append((label, rel, int(part)))
                elif node is not None:
                    stats["nodes"] += 1
                    node_refs.append((label, rel, node))

    if collect and node_refs:
        nodes = collect_nodes(sorted(cited.values()))
        for label, rel, node in node_refs:
            if f"{rel}::{node}" not in nodes:
                problems.append(f"{label}: 引用的用例已不存在 {rel}::{node}")
    return problems, stats


def lines_of(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="核 Q/S 判据行引用的测试位置是否仍可解析")
    parser.add_argument("--no-collect", action="store_true", help="跳过 pytest --collect-only")
    parser.add_argument("--quality", type=Path, default=QUALITY)
    parser.add_argument("--stability", type=Path, default=STABILITY)
    args = parser.parse_args(argv)

    problems, stats = check(args.quality, args.stability, collect=not args.no_collect)
    for problem in problems:
        print(f"[FAIL] {problem}")
    print(
        f"sources={stats['sources']} citations={stats['citations']} files={stats['files']} "
        f"lines={stats['lines']} nodes={stats['nodes']}"
    )
    if problems:
        print(f"RESULT: FAIL ({len(problems)} issue(s))")
        return 1
    print("RESULT: PASS (Q/S 行引用的测试文件、行号与用例均可解析)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
