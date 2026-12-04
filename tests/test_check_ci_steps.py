"""check_ci_steps 门测试（e489）。

要点：CI 引用的路径必须存在、兜底步骤（ruff/mypy）不能被静默删除、mypy 结果按真实退出码判。
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("ci_steps", ROOT / "scripts" / "check_ci_steps.py")
assert _spec and _spec.loader
gate = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("ci_steps", gate)
_spec.loader.exec_module(gate)

CI = """
name: CI
jobs:
  test:
    steps:
      - name: Lint
        run: |
          ruff check .
      - name: Type
        run: |
          mypy
      - name: Build kb
        run: python knowledge-base/bazi_kb.py --build
      - name: Tests
        run: |
          python -m pytest tests/ -q --ignore=tests/test_e2e.py
"""


def _root(tmp_path: Path, text: str = CI) -> Path:
    (tmp_path / ".github" / "workflows").mkdir(parents=True, exist_ok=True)
    (tmp_path / ".github" / "workflows" / "ci.yml").write_text(text, encoding="utf-8")
    (tmp_path / "knowledge-base").mkdir(exist_ok=True)
    (tmp_path / "knowledge-base" / "bazi_kb.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "tests").mkdir(exist_ok=True)
    (tmp_path / "tests" / "test_e2e.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "mypy.ini").write_text("[mypy]\nfiles = a.py\n", encoding="utf-8")
    return tmp_path


def _ok_mypy(root: Path) -> tuple[bool, str]:
    return True, "Success: no issues found"


def _bad_mypy(root: Path) -> tuple[bool, str]:
    return False, "a.py:1: error: bad"


def test_run_blocks_parses_block_and_inline():
    blocks = gate.run_blocks(
        "steps:\n  - run: |\n      ruff check .\n      mypy\n  - run: python a.py --x\n"
    )
    assert len(blocks) == 2
    assert "ruff check ." in blocks[0] and "mypy" in blocks[0]
    assert blocks[1] == "python a.py --x"


def test_referenced_paths_collects_scripts_and_ignores():
    refs = dict(gate.referenced_paths(gate.run_blocks(CI)))
    assert "knowledge-base/bazi_kb.py" in refs
    assert "tests/test_e2e.py" in refs


def test_passes_when_paths_exist_and_mypy_ok(tmp_path):
    problems, facts = gate.evaluate(_root(tmp_path), mypy_runner=_ok_mypy)
    assert problems == []
    assert facts["mypy"] == "pass"
    assert facts["scripts"] >= 2


def test_missing_script_is_reported(tmp_path):
    root = _root(tmp_path)
    (root / "knowledge-base" / "bazi_kb.py").unlink()
    problems, _ = gate.evaluate(root, mypy_runner=_ok_mypy)
    assert any("knowledge-base/bazi_kb.py" in p for p in problems)


def test_missing_ignored_path_is_reported(tmp_path):
    root = _root(tmp_path)
    (root / "tests" / "test_e2e.py").unlink()
    problems, _ = gate.evaluate(root, mypy_runner=_ok_mypy)
    assert any("tests/test_e2e.py" in p for p in problems)


def test_missing_required_step_is_reported(tmp_path):
    text = CI.replace("          mypy\n", "")
    root = _root(tmp_path, text)
    problems, _ = gate.evaluate(root, mypy_runner=_ok_mypy)
    assert any("mypy" in p for p in problems)


def test_mypy_failure_is_reported(tmp_path):
    problems, facts = gate.evaluate(_root(tmp_path), mypy_runner=_bad_mypy)
    assert any("mypy 未通过" in p for p in problems)
    assert str(facts["mypy"]).startswith("fail")


def test_mypy_unchecked_when_not_installed(tmp_path, monkeypatch):
    monkeypatch.setattr(gate, "mypy_available", lambda: False)
    problems, facts = gate.evaluate(_root(tmp_path))
    assert problems == []
    assert "unchecked" in str(facts["mypy"])


def test_missing_ci_file_fails(tmp_path):
    problems, _ = gate.evaluate(tmp_path, mypy_runner=_ok_mypy)
    assert any("ci.yml" in p for p in problems)


def test_main_exit_codes(tmp_path, monkeypatch, capsys):
    root = _root(tmp_path)
    monkeypatch.setattr(gate, "run_mypy", _ok_mypy)
    assert gate.main(["--root", str(root)]) == 0
    monkeypatch.setattr(gate, "run_mypy", _bad_mypy)
    assert gate.main(["--root", str(root), "--no-mypy"]) == 0
    (root / "knowledge-base" / "bazi_kb.py").unlink()
    assert gate.main(["--root", str(root), "--no-mypy"]) == 1


def test_real_repo_passes():
    problems, facts = gate.evaluate(ROOT, mypy_runner=_ok_mypy)
    assert problems == []
    assert facts["scripts"] >= 3
