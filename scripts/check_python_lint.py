"""门禁：把「ruff 全树」的噪声与真错误分开，只对项目源码下结论。

为什么需要（e487）：仓库里 `ruff check .` 会报 60+ 条错误，但这些错误**全部**来自两类东西——
评审留档里被刻意保留的坏代码副本（`docs/acceptance/**/codex-review-*/pytest*/...`）和误落在仓库根的
临时脚本。真正的项目源码是 0 条。于是「本机 lint 是红的」既不说明产品有问题，也掩盖了一个真缺陷：
`tests/test_sanming_publish_retry.py` 里 `real_replace` 未定义（F821），因为该文件从未被 git 跟踪，
pre-commit 看不到它，而我又只对当轮改动的文件跑过 ruff。

本门只做一件事：对**项目 Python 源码**（排除 ruff 的 `extend-exclude` 目录、`codex-review-*` 评审副本、
`.tmp*` 一次性脚本）跑仓库自己的 ruff 配置（`ruff.toml`，即 E9/F821 基线），要求 0 条错误。

边界：只证明「这些文件在 E9/F821 基线上干净」；不判断代码风格，不替代 CI 的
`ruff check .`（CI 面对的是已提交的树，本门面对的是工作树，所以更早、也能看到未跟踪的新文件）。
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ruff.toml 的 extend-exclude（ruff 只在我们把目录交给它时才生效；本门自己收集文件，故须重复一次）。
RUFF_EXCLUDES = (
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    "site-packages",
    "__pycache__",
    ".git",
    ".tmp",
    ".cache",
    ".chromadb_case_index",
    ".reasonix",
    ".qoder",
    ".claude",
    ".agents",
    ".superpowers",
    ".better-harness",
    ".codegraph",
    "benchmark/outputs",
    "reports",
    "pytest-of-",
)
# 评审留档里的 pytest 坏代码副本：它们是证据，不是项目源码。
REVIEW_COPY_MARKERS = ("codex-review-",)
TMP_SCRIPT_PREFIX = ".tmp_"


def is_project_source(rel: str) -> bool:
    parts = rel.replace("\\", "/").split("/")
    if any(part in RUFF_EXCLUDES for part in parts):
        return False
    if any(part.startswith("pytest-of-") for part in parts):
        return False
    if parts[0].startswith(TMP_SCRIPT_PREFIX):
        return False
    if any(marker in rel for marker in REVIEW_COPY_MARKERS):
        return False
    return rel.endswith(".py")


def git_files(root: Path) -> tuple[list[str], list[str]]:
    """返回 (已跟踪, 未跟踪) 的 .py 相对路径；git 不可用时抛 RuntimeError。"""
    def run(args: list[str]) -> list[str]:
        proc = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8")
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr.strip() or f"git {' '.join(args)} failed")
        return [line for line in proc.stdout.splitlines() if line.strip()]

    tracked = run(["ls-files", "*.py"])
    untracked = []
    for line in run(["status", "--porcelain", "-uall", "--", "*.py"]):
        if not line.startswith("?? "):
            continue
        rel = line[3:].strip().strip('"').replace("\\", "/")
        # 只看项目源码面：根级脚本、scripts/ 与 tests/。
        # 仓库里还有 evidence/ 这类几十万文件的留档树，它们不是源码。
        if "/" not in rel or rel.startswith(("scripts/", "tests/")):
            untracked.append(rel)
    return tracked, untracked


def collect(root: Path) -> list[str]:
    """项目源码 = 已跟踪的 .py ∪ 未跟踪但仍在项目内的 .py（评审副本/临时脚本按 is_project_source 剔除）。"""
    try:
        tracked, untracked = git_files(root)
        candidates = tracked + untracked
    except (RuntimeError, FileNotFoundError):
        candidates = [str(p.relative_to(root)) for p in root.rglob("*.py")]
    seen = {}
    for rel in candidates:
        rel = rel.replace("\\", "/")
        if is_project_source(rel):
            seen.setdefault(rel, None)
    return sorted(seen)


def lint(
    root: Path,
    files: list[str] | None = None,
    *,
    runner=None,
    chunk: int = 40,
) -> tuple[int, list[str]]:
    """返回 (错误数, 明细行)。按 chunk 分批调用，避免 Windows 命令行过长（WinError 206）。"""
    targets = files if files is not None else collect(root)
    if not targets:
        return 0, []
    errors = 0
    detail: list[str] = []
    for start in range(0, len(targets), chunk):
        batch = targets[start : start + chunk]
        cmd = [sys.executable, "-m", "ruff", "check", "--output-format=concise", *batch]
        if runner is None:
            proc = subprocess.run(cmd, cwd=root, capture_output=True, text=True, encoding="utf-8")
            rc, text = proc.returncode, (proc.stdout or "") + (proc.stderr or "")
        else:
            rc, text = runner(cmd)
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        hits = [line for line in lines if ": " in line and ".py:" in line]
        if rc != 0:
            errors += max(len(hits), 1)
            detail.extend(hits or lines)
    return errors, detail


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="对项目 Python 源码跑仓库 ruff 基线并要求 0 错误")
    parser.add_argument("--root", default=None, help="仓库根（默认本脚本上一级）")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve() if args.root else ROOT
    files = collect(root)
    errors, detail = lint(root, files)
    print(f"root={root} files={len(files)} errors={errors}")
    for line in detail[:20]:
        print(f"  [FAIL] {line}")
    if errors:
        print(f"RESULT: FAIL ({errors} error(s) in project python sources)")
        return 1
    print("RESULT: PASS (0 error(s) in project python sources)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
