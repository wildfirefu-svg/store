"""Tests for scripts/r26_chapter_split_audit.py (R-26 chapter split audit)."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location("r26_audit", ROOT / "scripts/r26_chapter_split_audit.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def audit():
    return _load()


def _write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_audit_detects_aggregated_and_boundary_shift(audit, tmp_path):
    book = tmp_path / "qiongtongbaojian"
    _write(book / "raw_001_四月丙火.txt", "四月丙火：\n\n四月丙火，建禄於巳。\n\n五月丙火：\n\n五月丙火，火势炎炎。\n")
    _write(book / "raw_002_五月丙火.txt", "五月丙火，火势炎炎。\n")
    _write(book / "raw_003_六月丙火.txt", "六月丙火：\n\n六月丙火，气退。\n")
    _write(book / "raw_004_七月丙火.txt", "八月丙火：\n\n八月丙火。\n")
    _write(book / "raw_full.txt", "正月丙火：\n\n一、论干支\n")

    report = audit.audit_book("qiongtongbaojian", book)

    kinds = {e["file"]: e["defect_kind"] for e in report["entries"]}
    assert kinds["raw_001_四月丙火.txt"] == "aggregated_chapters"
    assert kinds["raw_004_七月丙火.txt"] == "boundary_shift"
    assert kinds["raw_002_五月丙火.txt"] is None
    assert "raw_full.txt" not in kinds  # whole-book dump excluded
    assert report["files_with_foreign_headings"] == 2
    assert report["foreign_heading_total"] == 2


def test_audit_resolves_index_only_filenames_from_own_heading(audit, tmp_path):
    book = tmp_path / "zipingzhenquan"
    _write(book / "chapter_list.txt", "1. 二、论阴阳生死\n2. 三十九、论偏官\n")
    _write(book / "raw_01.txt", "二、论阴阳生死\n\n原文甲。\n")
    _write(book / "raw_02.txt", "三十九、论偏官\n\n四十、 论偏官取运\n\n原文乙。\n")
    # 原书章序与 chapter_list 条目顺序不一致：文件自带章标题优先
    _write(book / "raw_74.txt", "三十、论时说以讹传讹\n\n原文丙。\n")
    # 既无章标题、chapter_list 也没有该序号 → 真正不可解析
    _write(book / "raw_99.txt", "无标题正文。\n")

    report = audit.audit_book("zipingzhenquan", book)
    entries = {e["file"]: e for e in report["entries"]}

    assert entries["raw_01.txt"]["chapter"] == "二、论阴阳生死"
    assert entries["raw_01.txt"]["defect_kind"] is None
    # whitespace difference in the heading must not create a false positive
    assert entries["raw_02.txt"]["own_heading_found"] is True
    assert entries["raw_02.txt"]["defect_kind"] == "aggregated_chapters"
    assert entries["raw_74.txt"]["chapter"] == "三十、论时说以讹传讹"
    assert entries["raw_74.txt"]["defect_kind"] is None
    assert entries["raw_99.txt"]["chapter"] is None
    assert report["own_chapter_unresolved"] == ["raw_99.txt"]


def test_audit_flags_empty_files_and_keeps_two_part_names(audit, tmp_path):
    book = tmp_path / "ditiansui"
    _write(book / "raw_中和.txt", "中和：\n\n原文。\n")
    _write(book / "raw_人道.txt", "   \n\n")

    report = audit.audit_book("ditiansui", book)
    entries = {e["file"]: e for e in report["entries"]}

    assert entries["raw_中和.txt"]["chapter"] == "中和"
    assert entries["raw_中和.txt"]["defect_kind"] is None
    assert report["empty_files"] == ["raw_人道.txt"]


def test_audit_is_read_only_and_output_is_valid_json(audit, tmp_path):
    book = tmp_path / "book"
    target = _write(book / "raw_001_甲.txt", "甲：\n\n文字。\n")
    before = (target.stat().st_size, target.read_bytes())

    out = tmp_path / "out.json"
    assert audit.main(["--out", str(out)]) == 0

    after = (target.stat().st_size, target.read_bytes())
    assert before == after
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert payload["schema"] == "r26-chapter-split-audit@2"
    assert payload["summary"]["chapter_files"] >= 1
    assert payload["limits"]


def test_real_repository_report_shape():
    """The committed proposal must parse and carry the summary the docs cite."""
    path = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22/proposals/r26-chapter-split-audit.json"
    if not path.is_file():
        pytest.skip("proposal not generated yet")
    payload = json.loads(path.read_text(encoding="utf-8"))
    summary = payload["summary"]
    assert summary["chapter_files"] == sum(b["chapter_files"] for b in payload["books"])
    assert summary["files_with_foreign_headings"] == sum(
        len(b["aggregated_chapter_files"]) + len(b["boundary_shift_files"]) for b in payload["books"]
    )
    for book in payload["books"]:
        assert set(book) >= {"book", "chapter_files", "entries", "aggregated_chapter_files", "boundary_shift_files"}
