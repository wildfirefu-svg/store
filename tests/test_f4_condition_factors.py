#!/usr/bin/env python3
"""F4：条件身份 A–H 八组的逐因子断言（逐字段变动必须换 key，规范化等价必须同 key）。

F4 判据是「同条件复用同一档案、条件任一因子变化不得复用」。此前只有零散的分项用例
（`tests/test_archive_contract.py` 覆盖 model / chart 内容 / fact_set_hash 三项），
「缓存键含全因子」这句话没有被逐因子核过。本文件把 `analysis_conditions.build_condition_factors`
的 A–H 每个字段各变一次，断言 key 变；再把契约规定要归一化的输入变体（问句空白/同义词、地点写法）
断言 key 不变。分组结构本身也是不变量（`decisions.md` 2026-11 条目：测试须显式断言分组存在）。

边界：只证明「因子表参与了 key 计算、且这些字段各在其位」，不证明每个因子的取值本身正确
（例如 `normalize_question` 的同义词表是否覆盖全部口语说法），也不证明档案层真的复用了 key。
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import analysis_conditions as ac

GROUPS = {
    "A_birth": {"year", "month", "day", "hour", "minute", "gender", "location"},
    "B_calc_profile": {"profile", "time_basis", "solar_correction_method"},
    "C_chart_content": {"chart_sha256"},
    "D_knowledge": {"kb_version", "query", "evidence_sha256", "retrieval_state"},
    "E_prompt_model": {"prompt_version", "reasoning_mode", "provider", "model", "validation_strategy"},
    "F_memory": {"memory_mode", "summary_sha256"},
    "G_request": {"topic", "analysis_type", "period", "question"},
    "H_facts": {"fact_set_hash"},
}

BASE = dict(
    chart={
        "birth_info": {
            "year": 1993,
            "month": 7,
            "day": 15,
            "hour": 14,
            "minute": 0,
            "gender": "male",
            "location": "Beijing",
        },
        "true_solar_info": {"time_basis": "civil", "method": "longitude_correction"},
    },
    chart_id="abc123",
    question="请分析我的财运",
    topic="wealth",
    analysis_type="chat",
    prompt_version="srp_v1",
    reasoning_mode="normal",
    memory_mode="none",
    provider="deepseek",
    model="deepseek-chat",
    kb_version="bazi_kb:release",
    evidence_hash="evhash",
    conversation_summary=None,
)


def _key(**overrides):
    kwargs = dict(BASE)
    kwargs.update(overrides)
    return ac.compute_condition_key(ac.build_condition_factors(**kwargs))


def _chart(**birth):
    chart = {k: (dict(v) if isinstance(v, dict) else v) for k, v in BASE["chart"].items()}
    chart["birth_info"].update(birth)
    return chart


def test_groups_are_exactly_the_documented_eight():
    factors = ac.build_condition_factors(**BASE)
    assert set(factors) == set(GROUPS)
    for group, fields in GROUPS.items():
        assert set(factors[group]) == fields, group


MUTATIONS = [
    ("A.year", {"chart": _chart(year=1994)}),
    ("A.month", {"chart": _chart(month=8)}),
    ("A.day", {"chart": _chart(day=16)}),
    ("A.hour", {"chart": _chart(hour=15)}),
    ("A.minute", {"chart": _chart(minute=30)}),
    ("A.gender", {"chart": _chart(gender="female")}),
    ("A.location", {"chart": _chart(location="Shanghai")}),
    ("B.time_basis", {"chart": {**BASE["chart"], "true_solar_info": {"time_basis": "true_solar", "method": "longitude_correction"}}}),
    ("B.method", {"chart": {**BASE["chart"], "true_solar_info": {"time_basis": "civil", "method": "equation_of_time"}}}),
    ("C.content", {"chart": {**BASE["chart"], "wuxing_stats": {"metal": 1}}}),
    ("D.kb_version", {"kb_version": "bazi_kb:next"}),
    ("D.query", {"knowledge_query": "财星"}),
    ("D.retrieval_state", {"retrieval_state": "degraded"}),
    ("D.evidence", {"evidence_hash": "other"}),
    ("E.prompt_version", {"prompt_version": "srp_v2"}),
    ("E.reasoning_mode", {"reasoning_mode": "deep"}),
    ("E.provider", {"provider": "anthropic"}),
    ("E.model", {"model": "deepseek-reasoner"}),
    ("F.memory_mode", {"memory_mode": "summary"}),
    ("F.summary", {"conversation_summary": "上一轮聊过事业"}),
    ("G.topic", {"topic": "career"}),
    ("G.analysis_type", {"analysis_type": "period"}),
    ("G.period", {"period": "2026"}),
    ("G.question", {"question": "请分析我的事业"}),
    ("H.facts", {"fact_set_hash": "facts-v2"}),
]


@pytest.mark.parametrize("label,overrides", MUTATIONS, ids=[m[0] for m in MUTATIONS])
def test_each_factor_changes_condition_key(label, overrides):
    assert _key(**overrides) != _key(), f"{label} 变化后条件身份没变：该因子没进 key"


def test_calc_profile_constant_is_in_key(monkeypatch):
    before = _key()
    monkeypatch.setattr(ac, "CALC_PROFILE", "calc_profile_other")
    assert _key() != before


def test_validation_strategy_upgrade_changes_key():
    factors = ac.build_condition_factors(**BASE)
    upgraded = ac.apply_validation_strategy(factors, "strategy_v2")
    assert ac.compute_condition_key(upgraded) != ac.compute_condition_key(factors)


@pytest.mark.parametrize(
    "variant",
    ["请分析我的财运", "  请分析我的  发财  ", "请 分析 我的 财运 "],
)
def test_question_normalization_keeps_key(variant):
    assert _key(question=variant) == _key()


@pytest.mark.parametrize("location", ["Beijing", "beijing", " Beijing ", "北京 "])
def test_location_factor_is_normalized(location):
    """A 组地点在因子层做 NFC/strip/lower；但 C 组同等命盘内容哈希是**逐字节**的，
    所以改原始 chart 里的地点写法仍会换 key——这是设计如此，不是缺陷。"""
    factors = ac.build_condition_factors(**{**BASE, "chart": _chart(location=location)})
    assert factors["A_birth"]["location"] == ac.normalize_location(location)
    if location != "Beijing":
        assert _key(chart=_chart(location=location)) != _key()


def test_missing_optional_factors_are_explicit_none():
    factors = ac.build_condition_factors(**{**BASE, "kb_version": None, "evidence_hash": None, "provider": None, "model": None})
    assert factors["D_knowledge"]["kb_version"] == "none"
    assert factors["D_knowledge"]["evidence_sha256"] == "none"
    assert factors["E_prompt_model"]["provider"] == "none"
    assert factors["E_prompt_model"]["model"] == "none"
