"""probe_frozen_pdf_content 的判定逻辑（不启载荷，纯函数）。"""
from __future__ import annotations

import importlib.util
import pathlib

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "probe_frozen_pdf_content.py"


def _module():
    spec = importlib.util.spec_from_file_location("probe_frozen_pdf_content", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


CHART = {
    "day_master": {"gan": "壬", "wuxing": "水"},
    "four_pillars": {
        "year": {"gan": "庚", "zhi": "午"},
        "month": {"gan": "辛", "zhi": "巳"},
        "day": {"gan": "壬", "zhi": "辰"},
        "hour": {"gan": "乙", "zhi": "巳"},
    },
}

GOOD_TEXT = "命主日主壬水，四柱庚午 辛巳 壬辰 乙巳。" + "报告正文" * 30


def test_expected_tokens_dedupes_and_skips_empty():
    tokens = _module().expected_tokens(CHART)
    assert tokens[:2] == ["壬", "水"]
    assert tokens.count("壬") == 1
    assert tokens.count("巳") == 1
    assert "" not in tokens


def test_verdict_passes_when_report_matches_chart():
    result = _module().verdict(GOOD_TEXT, CHART)
    assert result["ok"] is True
    assert result["missing"] == []
    assert result["forbidden_hit"] == []


def test_verdict_reports_missing_day_master():
    result = _module().verdict("报告里只有四柱庚午 辛巳 壬辰 乙巳，没有别的。", CHART)
    assert result["ok"] is False
    assert "水" in result["missing"]


def test_verdict_flags_known_wrong_claim():
    """R-50 的原句：任何命盘都印「身弱（日主占比0%）」。"""
    text = GOOD_TEXT + "\n身弱（日主占比0%）"
    result = _module().verdict(text, CHART)
    assert result["ok"] is False
    assert result["forbidden_hit"] == ["身弱（日主占比0%）"]


def test_verdict_rejects_empty_text():
    result = _module().verdict("   \n", CHART)
    assert result["ok"] is False


@pytest.mark.parametrize("phrase", ["四合出深度报告", "Traceback (most recent call last)"])
def test_verdict_flags_old_bug_strings(phrase):
    result = _module().verdict(GOOD_TEXT + phrase, CHART)
    assert result["ok"] is False
    assert phrase in result["forbidden_hit"]


def test_parse_birth_reads_six_fields_and_defaults_city() -> None:
    assert _module().parse_birth("1990,5,17,9,0,male") == {
        "year": 1990, "month": 5, "day": 17, "hour": 9, "minute": 0,
        "gender": "male", "location": "北京",
    }


def test_parse_birth_keeps_explicit_city() -> None:
    assert _module().parse_birth("1985,12,31,23,30,female,上海")["location"] == "上海"


@pytest.mark.parametrize("text", ["", "1990,5,17", "1990,5,17,9,0,unknown", "y,5,17,9,0,male"])
def test_parse_birth_rejects_malformed(text: str) -> None:
    with pytest.raises(ValueError):
        _module().parse_birth(text)
