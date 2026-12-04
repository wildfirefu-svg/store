"""CI 步骤可执行性门：CI 里引用的东西在本机是否真的存在、类型检查是否真的绿。

为什么需要（e489）：CI 的 `test` 作业里有三条本地门禁不覆盖的步骤——
`mypy`（增量白名单 `mypy.ini`）、`python knowledge-base/bazi_kb.py --build`、
`python quality/llm_quality_test.py`，以及 `--ignore=tests/test_e2e.py` 这种路径参数。
53 道门没有一道跑 mypy：白名单里 8 个文件一旦出现类型错误，CI 会红，而本地「电池全绿」。

本门做两件事：
  1. 静态：解析 `.github/workflows/ci.yml` 里每个 `run:` 块，抽出 `python <path>` / `python -m <mod>`
     的脚本路径与 `--ignore=<path>` 的路径，逐个核存在；
  2. 动态：如果本机装了 mypy，就按仓库 `mypy.ini` 跑一遍，要求 0 issues；
     没装就报 `unchecked` 而不是假装通过。

边界：不执行 CI 的 Docker 构建与 apt 安装（需要网络/特权），也不重跑 CI 的 pytest 步骤
（那由套件与 affected-tests 门负责）。
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CI_REL = Path(".github/workflows/ci.yml")

# `python foo/bar.py --flag` / `python -m module.sub` / `python -c "…"`
PY_SCRIPT_RE = re.compile(r"python3?\s+(?!-)([A-Za-z0-9_./-]+\.py)")
IGNORE_RE = re.compile(r"--ignore=([A-Za-z0-9_./-]+)")
# CI 里必须保留的步骤（被静默删除就等于门消失）
REQUIRED_STEPS = ("ruff check .", "mypy")


def run_blocks(text: str) -> list[str]:
    """把 yaml 里 `run: |` / `run: xxx` 的内容按块切出来（不依赖 yaml 解析细节）。"""
    blocks: list[str] = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith("- "):
            stripped = stripped[2:].lstrip()
        if stripped.startswith("run:"):
            inline = stripped[len("run:") :].strip()
            if inline and inline not in ("|", ">", "|-", ">-"):
                blocks.append(inline)
                i += 1
                continue
            i += 1
            indent = len(line) - len(line.lstrip())
            chunk: list[str] = []
            while i < len(lines):
                cur = lines[i]
                if not cur.strip():
                    chunk.append("")
                    i += 1
                    continue
                cur_indent = len(cur) - len(cur.lstrip())
                if cur_indent <= indent:
                    break
                chunk.append(cur.strip())
                i += 1
            blocks.append("\n".join(chunk))
            continue
        i += 1
    return blocks


def referenced_paths(blocks: list[str]) -> list[tuple[str, int]]:
    """[(相对路径, 出现次数)]，只收脚本路径与 --ignore 路径。"""
    seen: dict[str, int] = {}
    for block in blocks:
        for line in block.splitlines():
            for match in PY_SCRIPT_RE.finditer(line):
                path = match.group(1)
                seen[path] = seen.get(path, 0) + 1
            for match in IGNORE_RE.finditer(line):
                path = match.group(1)
                seen[path] = seen.get(path, 0) + 1
    return sorted(seen.items())


def missing_paths(root: Path, refs: list[tuple[str, int]]) -> list[str]:
    problems: list[str] = []
    for rel, _count in refs:
        if not (root / rel).exists():
            problems.append(f"CI 引用的路径不存在：{rel}")
    return problems


def missing_steps(blocks: list[str]) -> list[str]:
    text = "\n".join(blocks)
    return [f"CI 步骤缺失：{step}" for step in REQUIRED_STEPS if step not in text]


def mypy_available() -> bool:
    return shutil.which("mypy") is not None or (Path(sys.executable).parent / "mypy.exe").exists()


def run_mypy(root: Path) -> tuple[bool, str]:
    """跑仓库 mypy 配置；返回 (ok, 摘要)。"""
    exe = Path(sys.executable).parent / ("mypy.exe" if sys.platform == "win32" else "mypy")
    cmd = [str(exe) if exe.exists() else "mypy"]
    if not (root / "mypy.ini").exists():
        return False, "mypy.ini 不存在"
    proc = subprocess.run(
        [*cmd, "--config-file", str(root / "mypy.ini")],
        cwd=str(root),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=600,
    )
    tail = (proc.stdout or proc.stderr or "").strip().splitlines()
    summary = tail[-1] if tail else "(无输出)"
    return proc.returncode == 0, summary


def evaluate(
    root: Path,
    *,
    blocks: list[str] | None = None,
    mypy_runner=None,
) -> tuple[list[str], dict[str, object]]:
    problems: list[str] = []
    ci = root / CI_REL
    if blocks is None:
        if not ci.exists():
            return [f"缺少 CI 配置：{CI_REL}"], {"scripts": 0, "mypy": "unchecked"}
        blocks = run_blocks(ci.read_text(encoding="utf-8", errors="replace"))

    refs = referenced_paths(blocks)
    problems.extend(missing_paths(root, refs))
    problems.extend(missing_steps(blocks))

    facts: dict[str, object] = {"scripts": len(refs), "mypy": "unchecked"}
    runner = mypy_runner or (run_mypy if mypy_available() else None)
    if runner is None:
        facts["mypy"] = "unchecked(未安装)"
    else:
        ok, summary = runner(root)
        facts["mypy"] = "pass" if ok else f"fail: {summary}"
        if not ok:
            problems.append(f"mypy 未通过（CI 会红，本地不发）：{summary}")
    return problems, facts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="CI 步骤可执行性门")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--no-mypy", action="store_true", help="只做静态检查，不跑 mypy")
    args = parser.parse_args(argv)

    problems, facts = evaluate(
        args.root, mypy_runner=(lambda root: run_mypy(root)) if not args.no_mypy else (lambda root: (True, "skipped"))
    )
    print(
        f"scripts={facts['scripts']} mypy={facts['mypy']}",
    )
    for problem in problems:
        print(f"[FAIL] {problem}")
    verdict = "PASS" if not problems else "FAIL"
    print(f"RESULT: {verdict} ({len(problems)} issue(s))")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
