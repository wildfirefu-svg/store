"""`scripts/check_python_lint.py` 的测试（e487）。

要点：本门的价值在于「把评审副本与真源码分开」，所以夹具必须同时包含
一份 project 源码、一份 `codex-review-*` 里的坏副本、一个 `.tmp_*` 脚本，
证明后两者既不被收集、也不会因它们出现而判红。
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check_python_lint as gate  # noqa: E402


@pytest.fixture(autouse=True)
def _force_filesystem_walk(monkeypatch):
    """夹具根是临时目录而不是 git 工作树：让 collect 走 rglob 回退分支。

    真实仓库里 collect 走 `git ls-files` + 未跟踪清单（见 git_files），
    因为仓库内还有 evidence/ 这类几万文件的留档树，rglob 会把它们扫进来。
    """

    def boom(root):
        raise RuntimeError("not a git work tree")

    monkeypatch.setattr(gate, "git_files", boom)


def _write(path: Path, text: str = "x = 1\n") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    _write(root / "api_server.py")
    _write(root / "tests" / "test_a.py")
    return root


def test_is_project_source_accepts_source_and_rejects_noise():
    assert gate.is_project_source("api_server.py")
    assert gate.is_project_source("tests/test_a.py")
    assert gate.is_project_source("scripts/check_x.py")
    assert not gate.is_project_source(".tmp_scripts/append.py")
    assert not gate.is_project_source(".tmp_e338_docs2.py")
    assert not gate.is_project_source(
        "docs/acceptance/software-delivery/r13-2026-10-22/codex-review-20261029-e131-phase8/"
        "pytest/test_x0/p8/p8_reconcile.py"
    )
    assert not gate.is_project_source(".qoder/skills/tests/helper.py")
    assert not gate.is_project_source("pytest-of-Administrator/pytest-1/test_x.py")
    assert not gate.is_project_source("README.md")


def test_collect_walks_only_project_sources(tmp_path):
    root = _repo(tmp_path)
    _write(root / "docs" / "acceptance" / "x" / "codex-review-20260101-e1" / "pytest" / "t" / "bad.py", "def f(:\n")
    _write(root / ".tmp_old.py", "def f(:\n")
    files = gate.collect(root)
    assert "api_server.py" in files
    assert "tests/test_a.py" in files
    assert not any("codex-review-" in f for f in files)
    assert not any(f.startswith(".tmp_") for f in files)
    assert files == sorted(files)


def test_lint_passes_when_runner_reports_no_error(tmp_path):
    root = _repo(tmp_path)
    errors, detail = gate.lint(root, runner=lambda cmd: (0, "All checks passed!\n"))
    assert errors == 0
    assert detail == []


def test_lint_reports_concise_error_lines(tmp_path):
    root = _repo(tmp_path)
    out = "tests/test_a.py:3:1: F821 Undefined name `missing`\nFound 1 error.\n"
    errors, detail = gate.lint(root, runner=lambda cmd: (1, out))
    assert errors == 1
    assert detail and "F821" in detail[0]


def test_lint_counts_multiple_errors(tmp_path):
    root = _repo(tmp_path)
    out = "a.py:1:1: F821 x\nb.py:2:1: E999 y\n"
    errors, _ = gate.lint(root, runner=lambda cmd: (1, out))
    assert errors == 2


def test_lint_with_empty_targets_skips_runner(tmp_path):
    root = tmp_path / "empty"
    root.mkdir()
    called = []
    errors, detail = gate.lint(root, runner=lambda cmd: called.append(cmd) or (0, ""))
    assert (errors, detail, called) == (0, [], [])


def test_lint_runs_real_ruff_on_clean_and_broken_files(tmp_path):
    root = tmp_path / "real"
    _write(root / "clean.py", "def f():\n    return 1\n")
    ok, _ = gate.lint(root)
    assert ok == 0

    _write(root / "broken.py", "def g():\n    return missing_name\n")
    bad, detail = gate.lint(root)
    assert bad >= 1
    assert any("F821" in line for line in detail)


def test_main_reports_failure_and_success(tmp_path, capsys):
    root = _repo(tmp_path)
    assert gate.main(["--root", str(root)]) == 0

    _write(root / "broken.py", "def g():\n    return missing_name\n")
    assert gate.main(["--root", str(root)]) == 1
    out = capsys.readouterr().out
    assert "RESULT: FAIL" in out


def test_main_prints_file_count(tmp_path, capsys):
    root = _repo(tmp_path)
    gate.main(["--root", str(root)])
    out = capsys.readouterr().out
    assert "files=2" in out


def test_lint_chunks_long_file_lists(tmp_path):
    root = tmp_path / "many"
    root.mkdir()
    calls = []

    def runner(cmd):
        calls.append(cmd)
        return 0, ""

    files = [f"m{i}.py" for i in range(95)]
    errors, detail = gate.lint(root, files, runner=runner, chunk=40)
    assert (errors, detail) == (0, [])
    assert len(calls) == 3, "95 个文件按 40 分批应调用 3 次（Windows 命令行长度限制）"
    assert sum(len(cmd) - 5 for cmd in calls) == 95


def test_lint_aggregates_errors_across_chunks(tmp_path):
    root = tmp_path / "many"
    root.mkdir()

    def runner(cmd):
        return 1, "a.py:1:1: F821 x\n"

    errors, detail = gate.lint(root, [f"m{i}.py" for i in range(3)], runner=runner, chunk=1)
    assert errors == 3
    assert len(detail) == 3
