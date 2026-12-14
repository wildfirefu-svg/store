"""Q3 检查器五级定位分类单测（r193 §5：检查器须区分 literal/chapter_confirmed/locator/multi/unresolved）。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_citation_integrity as cci  # noqa: E402


def _book(tmp_path: Path) -> Path:
    book = tmp_path / "demo_book"
    book.mkdir()
    (book / "raw_01_甲章.txt").write_text("甲乙丙丁戊", encoding="utf-8")
    (book / "raw_02_乙章.txt").write_text("己庚辛壬癸", encoding="utf-8")
    (book / "raw_03_甲章总论.txt").write_text("子丑寅卯辰", encoding="utf-8")
    (book / "raw_04_丙章.txt").write_text("甲乙丙丁", encoding="utf-8")
    rules = [
        {"id": "r1", "source_chapter": "甲章", "original_text": "甲乙"},
        {"id": "r2", "source_chapter": "甲章", "original_text": "子丑"},
        {"id": "r3", "source_chapter": "乙章", "original_text": "戊"},
        {"id": "r4", "source_chapter": "乙章", "original_text": "甲乙丙丁"},
        {"id": "r5", "source_chapter": "乙章", "original_text": "这句原文不存在"},
        {"id": "r6", "source_chapter": "无此章", "original_text": "己庚"},
    ]
    (book / "all_rules.json").write_text(json.dumps(rules, ensure_ascii=False), encoding="utf-8")
    return book


def test_five_levels_are_classified(tmp_path):
    stats = cci.check_book(_book(tmp_path))["stats"]
    assert stats["level_literal"] == 1            # r1 声明甲章且逐字命中甲章
    assert stats["level_chapter_confirmed"] == 1  # r2 仅经「甲章总论」别名命中
    assert stats["level_locator"] == 1            # r3 声明乙章，只见于甲章单一文件
    assert stats["level_multi"] == 1              # r4 同见甲章与丙章
    assert stats["level_unresolved"] == 2         # r5 全书无此文本；r6 章名不可解析
    assert sum(stats["level_" + k] for k in (
        "literal", "chapter_confirmed", "locator", "multi", "unresolved")) == stats["rules"]


def test_literal_missing_and_multi_keep_failure_details(tmp_path):
    report = cci.check_book(_book(tmp_path))
    kinds = {f["kind"] for f in report["failures"]}
    assert "literal_missing" in kinds
    assert "generic_multi_chapter" in kinds
    assert report["stats"]["chapter_mismatch_but_in_book"] >= 2


def test_totals_expose_level_keys(tmp_path, monkeypatch):
    _book(tmp_path)
    monkeypatch.setattr(cci, "CORPUS", tmp_path)
    out = tmp_path / "out.json"
    assert cci.main(["--out", str(out)]) == 1  # 存在 literal_missing → FAIL，但报告仍要写出
    data = json.loads(out.read_text(encoding="utf-8"))
    for key in ("level_literal", "level_chapter_confirmed", "level_locator",
                "level_multi", "level_unresolved"):
        assert key in data["totals"]
    assert data["totals"]["rules"] == 6


def test_book_dir_without_chapters_reports_unresolved(tmp_path):
    book = tmp_path / "flat_book"
    book.mkdir()
    (book / "raw_01.txt").write_text("甲乙丙丁", encoding="utf-8")
    (book / "all_rules.json").write_text(json.dumps(
        [{"id": "x1", "source_chapter": "任意章", "original_text": "甲乙"}], ensure_ascii=False),
        encoding="utf-8")
    stats = cci.check_book(book)["stats"]
    assert stats["level_unresolved"] == 1
    assert stats["level_literal"] == 0


def test_prints_machine_readable_result_line(tmp_path, monkeypatch, capsys):
    """电池按 `RESULT:` 行归类，检查器必须打印它（此前只有 `TOTAL ... -> PASS`，电池判「无法判断」）。"""
    _book(tmp_path)
    monkeypatch.setattr(cci, "CORPUS", tmp_path)
    assert cci.main([]) == 1
    assert "RESULT: FAIL (" in capsys.readouterr().out


def test_result_line_passes_when_all_rules_literal(tmp_path, monkeypatch, capsys):
    book = tmp_path / "ok_book"
    book.mkdir()
    (book / "raw_01_甲章.txt").write_text("甲乙丙丁戊", encoding="utf-8")
    book.mkdir(exist_ok=True)
    (book / "all_rules.json").write_text(
        json.dumps([{"id": "r1", "source_chapter": "甲章", "original_text": "甲乙"}], ensure_ascii=False),
        encoding="utf-8")
    monkeypatch.setattr(cci, "CORPUS", tmp_path)
    assert cci.main([]) == 0
    assert "RESULT: PASS" in capsys.readouterr().out


def test_numeric_zero_padded_chapter_files_resolve_unpadded_rules(tmp_path):
    """R-20：三命通会三位补零文件 raw_089.txt 应解析到 source_chapter='89'。"""
    book = tmp_path / "sanmingtonghui"
    book.mkdir()
    (book / "raw_089.txt").write_text("煞官混杂类，有去官留煞。", encoding="utf-8")
    (book / "all_rules.json").write_text(
        json.dumps([{"id": "sm_1", "source_chapter": "89", "original_text": "有去官留煞"}], ensure_ascii=False),
        encoding="utf-8",
    )
    stats = cci.check_book(book)["stats"]
    assert stats["chapter_resolved"] == 1
    assert stats["level_literal"] == 1
    assert stats["level_unresolved"] == 0


def test_numbered_first_line_heading_prefers_longer_chapter_body(tmp_path):
    """R-20：存根与完整正文并存且首行同为「一、论干支」时，必须选完整正文文件。"""
    book = tmp_path / "zipingzhenquan"
    book.mkdir()
    (book / "raw_01.txt").write_text("一、论干支\n", encoding="utf-8")
    (book / "raw_45.txt").write_text("一、论干支\n\n天地之间，一气而已。", encoding="utf-8")
    (book / "all_rules.json").write_text(
        json.dumps([{"id": "zp_1", "source_chapter": "一、论干支", "original_text": "天地之间，一气而已"}], ensure_ascii=False),
        encoding="utf-8",
    )
    stats = cci.check_book(book)["stats"]
    assert stats["chapter_resolved"] == 1
    assert stats["level_literal"] == 1
    assert stats["chapter_mismatch"] == 0


def test_qiongtongbaojian_uses_approved_chapter_corrections(tmp_path):
    """R-18/R-20：穷通宝鉴对缺失同名章或声明错位章使用 S1 已审定 chapter_correction_map。"""
    book = tmp_path / "qiongtongbaojian"
    book.mkdir()
    (book / "raw_138_三春戊土.txt").write_text("正二月即有甲癸，若无丙除寒。", encoding="utf-8")
    (book / "raw_109_正月丙火.txt").write_text("正月丙火，火气尚微。", encoding="utf-8")
    (book / "raw_114_五月丙火.txt").write_text("五月丙火，用癸无根，定主日疾。", encoding="utf-8")
    (book / "all_rules.json").write_text(
        json.dumps(
            [
                {"id": "q1", "source_chapter": "正二月戊土", "original_text": "若无丙除寒"},
                {"id": "q2", "source_chapter": "正月丙火", "original_text": "用癸无根，定主日疾"},
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    stats = cci.check_book(book)["stats"]
    assert stats["chapter_resolved"] == 2
    assert stats["chapter_ok_via_alias"] == 2
    assert stats["level_chapter_confirmed"] == 2
    assert stats["chapter_mismatch"] == 0
    assert stats["level_unresolved"] == 0
