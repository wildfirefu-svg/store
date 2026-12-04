from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("mod", ROOT / "scripts/check_runbook_regression_list.py")
mod = importlib.util.module_from_spec(_spec)
assert _spec and _spec.loader
_spec.loader.exec_module(mod)

GOOD = "\n".join(["## 28. 有界回归", "```powershell", *mod.CANONICAL, "```", "预期 `291 passed`。"]) + "\n## 29. x\n"


def _doc(tmp_path: Path, block: str = GOOD, name: str = "runbook.md") -> Path:
    p = tmp_path / name
    p.write_text(block, encoding="utf-8")
    files = {f for f in mod.CANONICAL}
    for rel in files:
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            target.write_text("", encoding="utf-8")
    return p


def test_canonical_list_passes(tmp_path):
    problems, facts = mod.check(tmp_path, _doc(tmp_path))
    assert problems == []
    assert facts["claimed_count"] == 291
    assert len(facts["files"]) == len(mod.CANONICAL)


def test_real_repository_runbook_is_in_sync():
    problems, facts = mod.check(ROOT, ROOT / mod.DOC.relative_to(ROOT))
    assert problems == []
    assert set(facts["files"]) == set(mod.CANONICAL)


def test_missing_section_fails(tmp_path):
    problems, _ = mod.check(tmp_path, _doc(tmp_path, "## 27. 别的\n"))
    assert any("找不到" in p for p in problems)


def test_empty_list_fails(tmp_path):
    block = "## 28. x\n```powershell\npytest -q\n```\n## 29. y\n"
    problems, facts = mod.check(tmp_path, _doc(tmp_path, block))
    assert facts["files"] == []
    assert any("为空" in p for p in problems)


def test_fewer_files_fails(tmp_path):
    block = "\n".join(["## 28. x", "```powershell", *mod.CANONICAL[:3], "```", "## 29. y"]) + "\n"
    problems, _ = mod.check(tmp_path, _doc(tmp_path, block))
    assert any("少列" in p for p in problems)


def test_extra_file_fails(tmp_path):
    block = "\n".join(["## 28. x", "```powershell", *mod.CANONICAL, "tests/test_other.py", "```", "## 29. y"]) + "\n"
    problems, _ = mod.check(tmp_path, _doc(tmp_path, block))
    assert any("多列" in p for p in problems)


def test_missing_on_disk_fails(tmp_path):
    block = "\n".join(["## 28. x", "```powershell", *mod.CANONICAL, "```", "## 29. y"]) + "\n"
    doc = _doc(tmp_path, block)
    (tmp_path / mod.CANONICAL[0]).unlink()
    problems, _ = mod.check(tmp_path, doc)
    assert any("不存在的文件" in p for p in problems)


def test_duplicate_fails(tmp_path):
    block = "\n".join(
        ["## 28. x", "```powershell", *mod.CANONICAL, mod.CANONICAL[0], "```", "## 29. y"]
    ) + "\n"
    problems, _ = mod.check(tmp_path, _doc(tmp_path, block))
    assert any("重复" in p for p in problems)


def test_count_mismatch_without_running_pytest(tmp_path, monkeypatch):
    class _Proc:
        stdout = "42 tests collected in 1.0s\n"

    monkeypatch.setattr(mod.subprocess, "run", lambda *a, **k: _Proc())
    block = "\n".join(["## 28. x", "```powershell", *mod.CANONICAL, "```", "预期 `291 passed`。"]) + "\n"
    problems, facts = mod.check(tmp_path, _doc(tmp_path, block), check_count=True)
    assert facts["collected"] == 42
    assert any("实际收集 42" in p for p in problems)


def test_count_missing_line_fails(tmp_path, monkeypatch):
    class _Proc:
        stdout = "120 tests collected in 1.0s\n"

    monkeypatch.setattr(mod.subprocess, "run", lambda *a, **k: _Proc())
    block = "\n".join(["## 28. x", "```powershell", *mod.CANONICAL, "```"]) + "\n## 29. y\n"
    problems, _ = mod.check(tmp_path, _doc(tmp_path, block), check_count=True)
    assert any("未写预期用例数" in p for p in problems)


def test_unparsable_collection_fails(tmp_path, monkeypatch):
    class _Proc:
        stdout = "collected 0 items\n"

    monkeypatch.setattr(mod.subprocess, "run", lambda *a, **k: _Proc())
    problems, facts = mod.check(tmp_path, _doc(tmp_path), check_count=True)
    assert facts["collected"] is None
    assert any("未给出收集数" in p for p in problems)


def test_main_exit_codes(tmp_path, capsys):
    doc = _doc(tmp_path, "## 27. x\n")
    assert mod.main(["--root", str(tmp_path), "--doc", str(doc)]) == 2
    good = _doc(tmp_path)
    assert mod.main(["--root", str(tmp_path), "--doc", str(good)]) == 0
