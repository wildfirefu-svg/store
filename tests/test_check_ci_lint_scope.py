"""check_ci_lint_scope.py 的定向测试（不跑真 ruff，除真实树一条）。"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest


def _gate():
    root = Path(__file__).resolve().parent.parent
    spec = importlib.util.spec_from_file_location("ci_lint_gate", root / "scripts" / "check_ci_lint_scope.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules["ci_lint_gate"] = module
    spec.loader.exec_module(module)  # type: ignore[union-attr]
    return module


gate = _gate()

REVIEW_LINE = (
    "docs/acceptance/software-delivery/r13-2026-10-22/codex-review-20261101-e200/pytest/x0/p8/a.py:3:1: "
    "F821 Undefined name `y`"
)
SYNTAX_LINE = "docs/acceptance/software-delivery/r13-2026-10-22/codex-review-20261101-e200/pytest/x0/p8/b.py:2:1: invalid-syntax: unexpected EOF while parsing"
PRODUCT_LINE = "scripts/foo.py:10:5: F821 Undefined name `z`"


def _run(tmp_path: Path, text: str, *, code: str) -> str:
    out = tmp_path / "ruff.txt"
    out.write_text(text + code, encoding="utf-8")
    return str(out)


def test_clean_output_passes(tmp_path, capsys):
    rc = gate.main(["--no-run", "--output", _run(tmp_path, "", code="")])
    assert rc == 0
    assert "RESULT: PASS" in capsys.readouterr().out


def test_review_only_errors_fail_with_r46_hint(tmp_path, capsys):
    path = _run(tmp_path, REVIEW_LINE + "\n", code="Found 1 error.\n")
    assert gate.main(["--no-run", "--output", path]) == 1
    out = capsys.readouterr().out
    assert "R-46" in out
    assert "review=1" in out


def test_product_error_is_named(tmp_path, capsys):
    path = _run(tmp_path, PRODUCT_LINE + "\n", code="Found 1 error.\n")
    assert gate.main(["--no-run", "--output", path]) == 1
    out = capsys.readouterr().out
    assert "scripts/foo.py" in out
    assert "product=1" in out


def test_syntax_lines_are_parsed_too(tmp_path):
    errors = gate.parse_output(SYNTAX_LINE)
    assert len(errors) == 1
    assert errors[0]["code"] == "invalid-syntax"
    assert "unexpected EOF" in errors[0]["message"]


def test_claimed_count_mismatch_is_reported(tmp_path, capsys):
    path = _run(tmp_path, REVIEW_LINE + "\n", code="Found 5 errors.\n")
    assert gate.main(["--no-run", "--output", path]) == 1
    assert "不一致" in capsys.readouterr().out


def test_no_run_without_output_is_clean(tmp_path, capsys):
    assert gate.main(["--no-run"]) == 0
    assert "errors=0" in capsys.readouterr().out


def test_product_and_review_errors_prefer_product(tmp_path, capsys):
    path = _run(tmp_path, PRODUCT_LINE + "\n" + REVIEW_LINE + "\n", code="Found 2 errors.\n")
    assert gate.main(["--no-run", "--output", path]) == 1
    out = capsys.readouterr().out
    assert "product=1" in out
    assert "review=1" in out


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("scripts/check_x.py", "product"),
        ("tests/test_x.py", "product"),
        ("docs/acceptance/r13/codex-review-1/pytest/a.py", "review"),
        ("docs/user/readme.py", "review"),
        (".tmp/tmp_x.py", "review"),
        (".tmp_rt/temp/_MEI00007da02/config.py", "review"),
        ("build/r129/x/y.py", "review"),
        ("dist/r130/XuanJiZi/_internal/knowledge-base/bazi_kb.py", "review"),
    ],
)
def test_classify_path(path: str, expected: str):
    assert gate.classify_path(path) == expected


def test_real_tree_runs_and_reports_numbers(capsys):
    """真实仓库：跑一次真 ruff，至少要把错误归类说清楚。"""
    rc = gate.main([])
    out = capsys.readouterr().out
    assert "ruff_rc=" in out and "review=" in out
    assert rc in (0, 1)
