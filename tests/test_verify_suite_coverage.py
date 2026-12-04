from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

import scripts.verify_suite_coverage as vsc


def _xml(cases: str) -> ET.Element:
    return ET.fromstring(
        '<testsuite name="pytest" tests="0">'
        '<testcase classname="tests.test_a" name="test_ok"/>'
        '<testcase classname="tests.test_a" name="test_skipped"><skipped/></testcase>'
        f"{cases}"
        "</testsuite>"
    )


def test_collected_file_counts_pass_and_skip() -> None:
    stats = vsc.summarize(_xml(""))
    item = stats["tests/test_a.py"]
    assert (item.total, item.passed, item.skipped, item.executed) == (2, 1, 1, 1)


def test_failing_case_is_counted() -> None:
    stats = vsc.summarize(_xml('<testcase classname="tests.test_a" name="test_bad"><failure/></testcase>'))
    assert stats["tests/test_a.py"].failed == 1


def test_error_case_is_counted() -> None:
    stats = vsc.summarize(_xml('<testcase classname="tests.test_a" name="test_err"><error/></testcase>'))
    assert stats["tests/test_a.py"].error == 1


def test_requirement_passes_when_all_green() -> None:
    problems, lines = vsc.check_requirements({"tests/test_a.py": vsc.FileStats(total=1, passed=1)}, ["tests/test_a.py"])
    assert problems == []
    assert "通过 1" in lines[0]


def test_missing_file_is_a_problem() -> None:
    problems, _ = vsc.check_requirements({}, ["tests/test_a.py"])
    assert problems == ["tests/test_a.py: 本次运行里没有被收集"]


def test_all_skipped_is_a_problem() -> None:
    stats = {"tests/test_a.py": vsc.FileStats(total=2, skipped=2)}
    problems, _ = vsc.check_requirements(stats, ["tests/test_a.py"])
    assert any("没有真正执行" in p for p in problems)


def test_failure_is_a_problem() -> None:
    stats = {"tests/test_a.py": vsc.FileStats(total=2, passed=1, failed=1)}
    problems, _ = vsc.check_requirements(stats, ["tests/test_a.py"])
    assert problems == ["tests/test_a.py: 1 条失败"]


def test_backslash_requirement_is_normalized() -> None:
    stats = {"tests/test_a.py": vsc.FileStats(total=1, passed=1)}
    problems, _ = vsc.check_requirements(stats, ["tests\\test_a.py"])
    assert problems == []


def test_main_fails_without_junit(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    rc = vsc.main(["--junit", str(tmp_path / "nope.xml"), "--require", "tests/test_a.py"])
    assert rc == 1
    assert "找不到 junit 文件" in capsys.readouterr().out


def test_main_requires_at_least_one_requirement(tmp_path: Path) -> None:
    xml_path = tmp_path / "j.xml"
    xml_path.write_text('<testsuite><testcase classname="tests.test_a" name="t"/></testsuite>', encoding="utf-8")
    assert vsc.main(["--junit", str(xml_path)]) == 1


def test_main_passes_on_green_xml(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    xml_path = tmp_path / "j.xml"
    xml_path.write_text('<testsuite><testcase classname="tests.test_a" name="t"/></testsuite>', encoding="utf-8")
    rc = vsc.main(["--junit", str(xml_path), "--require", "tests/test_a.py"])
    assert rc == 0
    assert "RESULT: PASS" in capsys.readouterr().out


def test_main_fails_on_bad_xml(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    xml_path = tmp_path / "j.xml"
    xml_path.write_text("<testsuite><broken>", encoding="utf-8")
    rc = vsc.main(["--junit", str(xml_path), "--require", "tests/test_a.py"])
    assert rc == 1
    assert "junit 解析失败" in capsys.readouterr().out
