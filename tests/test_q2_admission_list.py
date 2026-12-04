"""Q2 准入清单：失败传播、四柱最小格式、状态分列（e350，按 e349 裁定 §2/§3）。"""
from __future__ import annotations

import csv
import importlib.util
import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location("q2_admission_list", ROOT / "scripts/q2_admission_list.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MINUTE = (1902, 5, 17, 0, 0)


def _record(**overrides):
    base = {"identity_id": "1902-05-17T00:00|male|北京", "minute": MINUTE, "gender": "male", "place": "北京"}
    base.update(overrides)
    return base


def _manifest_record(**overrides):
    base = {
        "four_pillars": "壬寅/乙巳/庚子/丙子",
        "day_master": "庚金",
        "source": "tests/case_db.json",
        "core": {"grade": "身弱", "pattern": "正财格", "yongshen": "印星", "rule_version": "rules-v1"},
    }
    base.update(overrides)
    return base


def _copy_packet(tmp_path: Path) -> tuple[Path, Path, Path]:
    module = _load()
    sheet = tmp_path / "sheet.csv"
    key = tmp_path / "key.csv"
    manifest = tmp_path / "manifest.json"
    shutil.copy(module.DEFAULT_SHEET, sheet)
    shutil.copy(module.DEFAULT_KEY, key)
    shutil.copy(module.DEFAULT_MANIFEST, manifest)
    return sheet, key, manifest


def test_four_pillar_format_rejects_placeholder_junk():
    module = _load()
    problems = module.pillar_format_problems("X/Y/庚junk/Z", "庚金")
    assert problems, "占位符/超长柱不得通过最小格式"
    assert module.day_master_consistent("X/Y/庚junk/Z", "庚金") is False


def test_four_pillar_format_accepts_legal_and_rejects_shape_errors():
    module = _load()
    assert module.pillar_format_problems("壬寅/乙巳/庚子/丙子", "庚金") == []
    assert module.pillar_format_problems("壬寅/乙巳/丙子", "庚金")      # 缺段
    assert module.pillar_format_problems("壬寅/乙巳/庚子/丙子/戊寅", "庚金")  # 多段
    assert module.pillar_format_problems("壬寅/乙巳/庚子/丙X", "庚金")     # 错支
    assert module.pillar_format_problems("壬寅/乙巳/庚a子/丙子", "庚金")   # 错长
    assert module.pillar_format_problems("壬寅/乙巳/辛丑/丙子", "庚金")    # 日主天干不是日柱天干


def test_day_master_must_be_stem_plus_matching_element():
    module = _load()
    assert module.day_master_consistent("壬寅/乙巳/庚子/丙子", "庚金") is True
    assert module.day_master_consistent("壬寅/乙巳/庚子/丙子", "庚") is False
    assert module.day_master_consistent("壬寅/乙巳/庚子/丙子", "庚木") is False
    assert module.day_master_consistent("壬寅/乙巳/庚子/丙子", "辛金") is False


def test_chart_key_ignores_gender_and_keeps_place():
    module = _load()
    male = module.chart_key_of(_record(gender="male"))
    female = module.chart_key_of(_record(gender="female"))
    other_place = module.chart_key_of(_record(place="上海"))
    assert male == female == "1902-05-17T00:00|北京"
    assert other_place != male


def test_clean_row_has_no_problems():
    module = _load()
    assert module.row_problems(_record(), _manifest_record(), set(), set(), {}) == []


def test_unsupported_place_is_a_problem():
    module = _load()
    problems = module.row_problems(_record(place="Unknownville"), _manifest_record(), set(), set(), {})
    assert any("无法解析到经度校正" in item for item in problems)


def test_overlap_with_dev_corpus_is_a_problem():
    module = _load()
    problems = module.row_problems(_record(), _manifest_record(), {MINUTE}, {(MINUTE, "male")}, {})
    assert any("出生分钟与开发语料重叠" in item for item in problems)
    assert any("出生分钟+性别与开发语料重叠" in item for item in problems)


def test_duplicate_chart_in_batch_is_a_problem():
    module = _load()
    seen = {"1902-05-17T00:00|北京": 2}
    problems = module.row_problems(_record(gender="female"), _manifest_record(), set(), set(), seen)
    assert any("同一命盘在批次内重复" in item for item in problems)


def test_missing_manifest_record_blocks_row():
    module = _load()
    problems = module.row_problems(_record(), {}, set(), set(), {})
    assert problems == ["冻结盘面缺少该身份"]


def test_junk_pillars_in_manifest_block_the_row():
    module = _load()
    problems = module.row_problems(_record(), _manifest_record(four_pillars="X/Y/庚junk/Z"), set(), set(), {})
    assert any("四柱" in item or "柱" in item for item in problems)


def test_inconsistent_day_master_and_missing_core_are_problems():
    module = _load()
    bad = _manifest_record(day_master="甲木", core={"grade": "", "pattern": "正财格"})
    problems = module.row_problems(_record(), bad, set(), set(), {})
    assert any("日主天干不是日柱天干" in item for item in problems)
    assert any("系统结论缺" in item for item in problems)


def test_status_fields_are_independent_not_a_ladder():
    module = _load()
    clean = [{"problems": []}]
    fresh = module.status_fields(clean, 0, [])
    assert fresh["mechanical"] == module.MECHANICAL_CLEAN
    assert fresh["labeling"] == module.LABELING_NONE
    assert fresh["eligibility"] == module.ELIGIBILITY_PENDING
    assert fresh["distribution"] == module.DISTRIBUTION_NOT_READY
    filled = module.status_fields(clean, 3, [])
    assert filled["labeling"] == module.LABELING_DONE
    assert filled["eligibility"] == module.ELIGIBILITY_PENDING
    assert filled["distribution"] == module.DISTRIBUTION_NOT_READY


def test_global_problems_block_batch_and_empty_batch_never_passes():
    module = _load()
    clean = [{"problems": []}]
    blocked = module.status_fields(clean, 0, ["完整审计：manifest underfilled=true"])
    assert blocked["mechanical"] == module.MECHANICAL_BLOCKED
    assert blocked["labeling"] == module.LABELING_NONE
    empty = module.status_fields([], 0, ["批次为空：0 行不能给机械通过"])
    assert empty["mechanical"] == module.MECHANICAL_BLOCKED
    assert empty["rows_blocked"] == 0


def test_upstream_underfilled_blocks_consumer_end_to_end(tmp_path):
    module = _load()
    sheet, key, manifest = _copy_packet(tmp_path)
    doc = json.loads(manifest.read_text(encoding="utf-8"))
    doc["underfilled"] = True
    doc["shortfall"] = 199
    manifest.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")

    report = module.build(sheet, key, manifest, module.DEFAULT_OBLIGATIONS, module.DEFAULT_DATASETS)
    assert report["status"]["mechanical"] == module.MECHANICAL_BLOCKED
    assert report["global_problems"], "上游审计问题必须出现在全局问题里"
    assert any("underfilled" in item for item in report["global_problems"])

    code = module.main(["--sheet", str(sheet), "--key", str(key), "--manifest", str(manifest),
                        "--obligations", str(module.DEFAULT_OBLIGATIONS),
                        "--datasets", module.DEFAULT_DATASETS, "--check-only"])
    assert code == 1


def test_real_packet_is_mechanically_clean_but_not_distributable():
    module = _load()
    if not module.DEFAULT_MANIFEST.exists():
        pytest.fail(f"真实批次 manifest 缺失：{module.DEFAULT_MANIFEST}")
    report = module.build(module.DEFAULT_SHEET, module.DEFAULT_KEY, module.DEFAULT_MANIFEST,
                          module.DEFAULT_OBLIGATIONS, module.DEFAULT_DATASETS)
    counts = report["counts"]
    assert counts["rows"] == 200 == counts["charts_unique"]
    assert counts["rows_blocked"] == 0
    assert counts["labels_filled"] == 0
    assert report["status"]["mechanical"] == module.MECHANICAL_CLEAN
    assert report["status"]["labeling"] == module.LABELING_NONE
    assert report["status"]["eligibility"] == module.ELIGIBILITY_PENDING
    assert report["status"]["distribution"] == module.DISTRIBUTION_NOT_READY
    assert all(row["longitude"] for row in report["rows"])


def test_csv_carries_packet_identity_and_three_statuses(tmp_path):
    module = _load()
    report = module.build(module.DEFAULT_SHEET, module.DEFAULT_KEY, module.DEFAULT_MANIFEST,
                          module.DEFAULT_OBLIGATIONS, module.DEFAULT_DATASETS)
    out = tmp_path / "admission.csv"
    module.write_csv(report, out)
    with out.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 200
    assert rows[0]["packet_manifest_sha256"] == report["packet"]["manifest"]["sha256"]
    assert rows[0]["eligibility_status"] == module.ELIGIBILITY_PENDING
    assert rows[0]["distribution_status"] == module.DISTRIBUTION_NOT_READY
    assert rows[0]["labeling_status"] == module.LABELING_NONE
