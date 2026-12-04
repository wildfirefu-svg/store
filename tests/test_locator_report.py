"""Q3 定位层（scripts/locator_report.py）五级分类的单测。

定位层是 r193 §5 授权的「只读定位元数据」层：不改规则、不改章名，只报原文实际位置
与确认级别（literal / chapter_confirmed / locator / multi / unresolved）。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import locator_report  # noqa: E402


def _book(tmp_path: Path, rules: list[dict], files: dict[str, str]) -> Path:
    book = tmp_path / "testbook"
    book.mkdir()
    (book / "all_rules.json").write_text(json.dumps(rules, ensure_ascii=False), encoding="utf-8")
    for name, body in files.items():
        (book / name).write_text(body, encoding="utf-8")
    return book


def _levels(book: Path) -> dict[str, str]:
    rep = locator_report.classify_book(book)
    return {it["id"]: it["level"] for it in rep["items"]}


def test_literal_when_declared_chapter_contains_text(tmp_path):
    book = _book(tmp_path, [{"id": "r1", "source_chapter": "甲木", "original_text": "甲木参天。"}],
                 {"raw_01_甲木.txt": "甲木参天。\n"})
    assert _levels(book) == {"r1": "literal"}


def test_chapter_confirmed_when_zonglun_alias_hits(tmp_path):
    book = _book(tmp_path, [{"id": "r1", "source_chapter": "三春甲木", "original_text": "春木初生。"}],
                 {"raw_02_三春甲木.txt": "别的文字。\n",
                  "raw_03_三春甲木总论.txt": "春木初生。\n"})
    assert _levels(book) == {"r1": "chapter_confirmed"}


def test_locator_when_text_sits_in_single_other_chapter(tmp_path):
    book = _book(tmp_path, [{"id": "r1", "source_chapter": "四月丙火", "original_text": "五月丙火：火势渐炎。"}],
                 {"raw_04_四月丙火.txt": "四月丙火：火气始张。\n",
                  "raw_05_五月丙火.txt": "五月丙火：火势渐炎。\n"})
    rep = locator_report.classify_book(book)
    item = rep["items"][0]
    assert item["level"] == "locator"
    assert item["file"] == "raw_05_五月丙火.txt"
    assert item["declared_file"] == "raw_04_四月丙火.txt"
    assert item["file_sha256"] and len(item["file_sha256"]) == 64


def test_multi_when_text_appears_in_several_chapters(tmp_path):
    book = _book(tmp_path, [{"id": "r1", "source_chapter": "四月丙火", "original_text": "通用口诀一段。"}],
                 {"raw_04_四月丙火.txt": "别处。\n",
                  "raw_06_甲.txt": "通用口诀一段。\n",
                  "raw_07_乙.txt": "通用口诀一段。\n"})
    rep = locator_report.classify_book(book)
    item = rep["items"][0]
    assert item["level"] == "multi"
    assert sorted(item["candidates"]) == ["raw_06_甲.txt", "raw_07_乙.txt"]


def test_unresolved_when_chapter_name_has_no_file_and_text_absent(tmp_path):
    book = _book(tmp_path, [{"id": "r1", "source_chapter": "无此章", "original_text": "全册都没有这句。"}],
                 {"raw_01_甲木.txt": "无关文字。\n"})
    rep = locator_report.classify_book(book)
    item = rep["items"][0]
    assert item["level"] == "unresolved"
    assert "无此章" in item["source_chapter"]


def test_counts_are_consistent_and_content_untouched(tmp_path):
    rules = [{"id": "r1", "source_chapter": "甲木", "original_text": "甲木参天。"},
             {"id": "r2", "source_chapter": "无此章", "original_text": "全册都没有这句。"}]
    files = {"raw_01_甲木.txt": "甲木参天。\n"}
    book = _book(tmp_path, rules, files)
    before = {p.name: p.read_bytes() for p in book.iterdir()}
    rep = locator_report.classify_book(book)
    after = {p.name: p.read_bytes() for p in book.iterdir()}
    assert before == after, "定位层必须只读，不得改动规则或语料"
    assert rep["counts"] == {"literal": 1, "chapter_confirmed": 0, "locator": 0,
                             "multi": 0, "unresolved": 1}
