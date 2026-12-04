"""`scripts/check_entry_point_coverage.py` 的隔离测试（e470）。"""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "scripts" / "check_entry_point_coverage.py"


def _gate():
    spec = importlib.util.spec_from_file_location("check_entry_point_coverage_under_test", SPEC)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ENTRIES = ("api_server.py", "mcp_server.py", "desktop_app.py")


def _root(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "tests").mkdir(parents=True)
    (root / "docs" / "user").mkdir(parents=True)
    (root / "docs" / "acceptance").mkdir(parents=True)
    for entry in ENTRIES:
        (root / entry).write_text("x = 1\n", encoding="utf-8")
        (root / "tests" / f"test_{entry[:-3]}.py").write_text(
            f"import {entry[:-3]}\n", encoding="utf-8"
        )
    (root / "README.md").write_text(
        "\n".join(f"python {entry}" for entry in ENTRIES) + "\n", encoding="utf-8"
    )
    return root


def _inventory(root: Path, rows: list[tuple[str, str, str]]) -> None:
    body = ["# 入口覆盖", "", "| 入口 | 状态 | 依据 |", "| --- | --- | --- |"]
    body += [f"| `{entry}` | {status} | {basis} |" for entry, status, basis in rows]
    (root / "docs" / "acceptance" / "entry-point-coverage.md").write_text(
        "\n".join(body) + "\n", encoding="utf-8"
    )


def _ok_rows(status: str = "covered") -> list[tuple[str, str, str]]:
    return [(entry, status, "tests/ 引用" if status != "bare" else "两处都没有") for entry in ENTRIES]


def test_all_covered_passes(tmp_path):
    root = _root(tmp_path)
    _inventory(root, _ok_rows())
    assert _gate().evaluate(root, root / "docs" / "acceptance") == []


def test_missing_entry_file_fails(tmp_path):
    root = _root(tmp_path)
    _inventory(root, _ok_rows())
    (root / "desktop_app.py").unlink()
    issues = _gate().evaluate(root, root / "docs" / "acceptance")
    assert any("不存在" in issue for issue in issues)


def test_entry_without_tests_is_flagged(tmp_path):
    root = _root(tmp_path)
    (root / "tests" / "test_desktop_app.py").unlink()
    _inventory(root, _ok_rows())
    issues = _gate().evaluate(root, root / "docs" / "acceptance")
    assert any("没有任何测试引用" in issue for issue in issues)


def test_entry_without_docs_is_flagged(tmp_path):
    root = _root(tmp_path)
    (root / "README.md").unlink()
    _inventory(root, _ok_rows())
    issues = _gate().evaluate(root, root / "docs" / "acceptance")
    assert any("没有任何文档入口" in issue for issue in issues)


def test_inventory_status_must_match_recomputation(tmp_path):
    root = _root(tmp_path)
    rows = _ok_rows()
    rows[2] = ("desktop_app.py", "bare", "两处都没有")
    _inventory(root, rows)
    issues = _gate().evaluate(root, root / "docs" / "acceptance")
    assert any("当场重算为 `covered`" in issue for issue in issues)


def test_illegal_status_word_fails(tmp_path):
    root = _root(tmp_path)
    rows = _ok_rows()
    rows[0] = ("api_server.py", "waived", "tests/ 引用")
    _inventory(root, rows)
    issues = _gate().evaluate(root, root / "docs" / "acceptance")
    assert any("不在" in issue for issue in issues)


def test_missing_row_fails(tmp_path):
    root = _root(tmp_path)
    _inventory(root, _ok_rows()[:-1])
    issues = _gate().evaluate(root, root / "docs" / "acceptance")
    assert any("清单缺 desktop_app.py" in issue for issue in issues)


def test_extra_row_fails(tmp_path):
    root = _root(tmp_path)
    _inventory(root, _ok_rows() + [("auto_analyzer.py", "covered", "tests/ 引用")])
    issues = _gate().evaluate(root, root / "docs" / "acceptance")
    assert any("不在 ENTRY_POINTS" in issue for issue in issues)


def test_duplicate_row_fails(tmp_path):
    root = _root(tmp_path)
    _inventory(root, _ok_rows() + [_ok_rows()[0]])
    issues = _gate().evaluate(root, root / "docs" / "acceptance")
    assert any("不止一行" in issue for issue in issues)


def test_comment_mention_does_not_count_as_test_reference(tmp_path):
    """只在注释/字符串里写模块名不算引用。"""
    root = _root(tmp_path)
    (root / "tests" / "test_desktop_app.py").write_text(
        "# import desktop_app\nNOTE = 'desktop_app 没被测'\n", encoding="utf-8"
    )
    _inventory(root, _ok_rows())
    issues = _gate().evaluate(root, root / "docs" / "acceptance")
    assert any("desktop_app.py: 没有任何测试引用" in issue for issue in issues)


def test_docstring_mention_does_not_count_as_test_reference(tmp_path):
    """e470 裁定：只在文档字符串里写 `desktop_app.py` 不算覆盖。"""
    root = _root(tmp_path)
    (root / "tests" / "test_desktop_app.py").write_text(
        '"""跑 python desktop_app.py --server-only 的说明，不是引用。"""\n\nVALUE = 1\n',
        encoding="utf-8",
    )
    _inventory(root, _ok_rows())
    issues = _gate().evaluate(root, root / "docs" / "acceptance")
    assert any("desktop_app.py: 没有任何测试引用" in issue for issue in issues)


def test_near_name_file_does_not_count_as_test_reference(tmp_path):
    """e470 裁定：`mydesktop_app.py` 不是 `desktop_app.py`。"""
    root = _root(tmp_path)
    (root / "tests" / "test_desktop_app.py").write_text(
        'CMD = ["python", "mydesktop_app.py"]\nPATH = "/build/mydesktop_app.py"\n',
        encoding="utf-8",
    )
    _inventory(root, _ok_rows())
    issues = _gate().evaluate(root, root / "docs" / "acceptance")
    assert any("desktop_app.py: 没有任何测试引用" in issue for issue in issues)


def test_command_line_literal_counts_as_test_reference(tmp_path):
    """真跑入口的命令行字面量（非文档字符串）应算引用。"""
    root = _root(tmp_path)
    (root / "tests" / "test_desktop_app.py").write_text(
        'import subprocess\nCMD = ["python", "desktop_app.py", "--server-only"]\n',
        encoding="utf-8",
    )
    _inventory(root, _ok_rows())
    assert _gate().evaluate(root, root / "docs" / "acceptance") == []


def test_gate_own_fixtures_do_not_count(tmp_path):
    """门自己的测试文件会写入口文件名，不能给自己刷覆盖。"""
    root = _root(tmp_path)
    (root / "tests" / "test_desktop_app.py").unlink()
    (root / "tests" / "test_check_entry_point_coverage.py").write_text(
        'ENTRIES = ("desktop_app.py",)\nCMD = ["python", "desktop_app.py"]\n',
        encoding="utf-8",
    )
    _inventory(root, _ok_rows())
    issues = _gate().evaluate(root, root / "docs" / "acceptance")
    assert any("desktop_app.py: 没有任何测试引用" in issue for issue in issues)


def test_basis_column_must_name_tests_dir(tmp_path):
    root = _root(tmp_path)
    rows = _ok_rows()
    rows[1] = ("mcp_server.py", "covered", "见过")
    _inventory(root, rows)
    issues = _gate().evaluate(root, root / "docs" / "acceptance")
    assert any("「依据」列没写 `tests/`" in issue for issue in issues)


def test_missing_inventory_file_fails(tmp_path):
    root = _root(tmp_path)
    issues = _gate().evaluate(root, root / "docs" / "acceptance")
    assert any("缺少入口点覆盖清单" in issue for issue in issues)


def test_main_exit_codes(tmp_path, monkeypatch):
    gate = _gate()
    root = _root(tmp_path)
    _inventory(root, _ok_rows())
    monkeypatch.setattr("sys.argv", ["gate", "--root", str(root), "--acc", str(root / "docs" / "acceptance")])
    assert gate.main() == 0
    (root / "tests" / "test_api_server.py").unlink()
    monkeypatch.setattr("sys.argv", ["gate", "--root", str(root), "--acc", str(root / "docs" / "acceptance")])
    assert gate.main() == 1
