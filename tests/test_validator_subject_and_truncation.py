"""r181 §5：主语归因（日主+干/五行、实体主体、主体前否定）+ 长文本截断误报。"""
from __future__ import annotations

import analysis_validator as av


def _subjects(text):
    _subj = [(c["token"], c["subject"], c["negated"]) for c in av._wangshuai_claims(text)]
    return _subj


def test_base_with_gan_attributed_to_base():
    # r181 反例：无逗号的「日主庚金身旺」此前被归为 other，绕开旺衰校验
    assert ("身旺", "base", False) in _subjects("日主庚金身旺，财官得力。")


def test_entity_subject_preserved():
    got = _subjects("财星偏旺，日主偏弱。")
    assert ("偏旺", "other", False) in got
    assert ("偏弱", "base", False) in got


def test_negation_before_subject_counts():
    assert ("身旺", "base", True) in _subjects("并非日主庚金身旺，实为偏弱。")


def test_cross_sentence_inheritance():
    assert ("身旺", "base", False) in _subjects("日主庚金。身旺无疑。")


def _long_body(tail: str) -> str:
    body = "## 总述\n" + "日主庚金，生于酉月，身旺有根。" * 20 + "\n## 依据\n" + "综上，命局偏强。" * 10
    return body + tail


def test_long_report_ending_with_markdown_is_not_truncated():
    for tail in ["**报告完**", "（完）", "以上。", "```"]:
        res = av.validate_candidate(_long_body(tail), chart={"four_pillars": {"day": {"gan": "庚", "gan_wuxing": "金"}}})
        codes = [i.code for i in res.issues]
        assert "truncated_response" not in codes, tail


def test_half_sentence_still_flagged_truncated():
    res = av.validate_candidate(_long_body("综上，命局偏强，"), chart={"four_pillars": {"day": {"gan": "庚", "gan_wuxing": "金"}}})
    assert "truncated_response" in [i.code for i in res.issues]
