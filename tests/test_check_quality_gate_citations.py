"""`scripts/check_quality_gate_citations.py` 的隔离用例。

钉子（每条对应一种「Q/S 行点名了一个不再存在的测试位置」）：

1. 全部引用可解析时不报问题（含 `:LINE` 落在 class 方法内、多行组 `:1/2`）；
2. 文件不存在；
3. 行号超出文件长度；
4. 行号落在 import/常量/helper 上（不是 def test_/class Test）；
5. `::node` 已被改名（collect 结果里没有）；
6. `--no-collect` 时只看静态可解析性，不去问 pytest。
"""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts import check_quality_gate_citations as cgc


TEST_SRC = """\
import pytest


class TestThing:
    def test_alpha(self):
        assert True

    def test_beta(self):
        assert False


def helper():
    return 1
"""


def _write(tmp_path: Path, name: str, text: str) -> Path:
    path = tmp_path / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture()
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / "tests").mkdir()
    _write(tmp_path, "tests/test_thing.py", TEST_SRC)
    monkeypatch.setattr(cgc, "ROOT", tmp_path)
    return tmp_path


def _run(repo: Path, row: str, *, collect: bool = False) -> list[str]:
    quality = _write(repo, "quality-gates.md", f"| Q1 | {row} |\n")
    stability = _write(repo, "stability-evidence-map.md", "| S1 | 无引用 |\n")
    problems, _stats = cgc.check(quality, stability, collect=collect)
    return problems


def test_resolvable_citations_are_clean(repo: Path) -> None:
    assert _run(repo, "见 `tests/test_thing.py` 与 `tests/test_thing.py:5`") == []


def test_class_method_line_is_inside_test(repo: Path) -> None:
    # 第 8 行是 ``assert False``，位于 TestThing.test_beta 内。
    assert _run(repo, "失败位置 `tests/test_thing.py:8`") == []


def test_multi_line_group_checks_each_line(repo: Path) -> None:
    assert _run(repo, "失败行 `tests/test_thing.py:5/8`") == []
    problems = _run(repo, "失败行 `tests/test_thing.py:5/8/40`")
    assert len(problems) == 1 and ":40" in problems[0]


def test_missing_file_is_reported(repo: Path) -> None:
    problems = _run(repo, "见 `tests/test_gone.py`")
    assert len(problems) == 1 and "test_gone.py" in problems[0]


def test_line_beyond_eof_is_reported(repo: Path) -> None:
    problems = _run(repo, "见 `tests/test_thing.py:999`")
    assert len(problems) == 1 and "超出文件长度" in problems[0]


def test_line_on_helper_is_reported(repo: Path) -> None:
    # 第 12 行 ``def helper():`` 不是测试。
    problems = _run(repo, "见 `tests/test_thing.py:12`")
    assert len(problems) == 1 and "不落在任何 def test_" in problems[0]


def test_line_on_import_is_reported(repo: Path) -> None:
    problems = _run(repo, "见 `tests/test_thing.py:1`")
    assert len(problems) == 1


def test_renamed_node_is_reported(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        cgc, "collect_nodes", lambda files: {"tests/test_thing.py::TestThing::test_alpha"}
    )
    quality = _write(repo, "quality-gates.md", "| Q1 | `tests/test_thing.py::test_beta` |\n")
    stability = _write(repo, "stability-evidence-map.md", "| S1 | 无 |\n")
    problems, stats = cgc.check(quality, stability, collect=True)
    assert len(problems) == 1 and "test_beta" in problems[0]
    assert stats["nodes"] == 1


def test_collect_skipped_with_no_collect(repo: Path) -> None:
    quality = _write(repo, "quality-gates.md", "| Q1 | `tests/test_thing.py::test_beta` |\n")
    stability = _write(repo, "stability-evidence-map.md", "| S1 | 无 |\n")
    problems, _stats = cgc.check(quality, stability, collect=False)
    assert problems == []


def test_main_exit_codes(
    repo: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    good = repo / "quality-gates.md"
    good.write_text("| Q1 | `tests/test_thing.py:5` |\n", encoding="utf-8")
    bad = repo / "quality-gates.md.bad"
    bad.write_text("| Q1 | `tests/test_thing.py:999` |\n", encoding="utf-8")
    stability = repo / "stability-evidence-map.md"
    stability.write_text("| S1 | 无 |\n", encoding="utf-8")

    assert cgc.main(["--no-collect", "--quality", str(good), "--stability", str(stability)]) == 0
    assert cgc.main(["--no-collect", "--quality", str(bad), "--stability", str(stability)]) == 1
    out = capsys.readouterr().out
    assert "RESULT: PASS" in out and "RESULT: FAIL" in out


def test_missing_source_file_is_not_an_error(repo: Path) -> None:
    stability = _write(repo, "stability-evidence-map.md", "| S1 | `tests/test_thing.py` |\n")
    problems, stats = cgc.check(repo / "no-such.md", stability, collect=False)
    assert problems == [] and stats["sources"] == 1
