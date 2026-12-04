"""R-19 修复门：`日主{干}{五行}身旺`（无逗号）的主语归因缺口。

现状（Round 154 实测）：`日主庚金身旺。日主庚金身弱。` 被 `_wangshuai_claims` 归为主题
`other`（因为前面的 `庚金` 以五行字结尾），于是既不算基础判断、也不算自相矛盾——
校验器对**最常见的写法之一**是漏检的。带逗号的 `日主庚金，身旺` 归因正常。

R-19 已按 r181 §5 修复：无逗号「日主庚金身旺」归日主，矛盾与翻转均可判。
"""

from __future__ import annotations

import pytest

from analysis_validator import validate_candidate

CHART = {'four_pillars': {'day': {'gan': '庚', 'gan_wuxing': '金'}}}
FILLER = '\n\n核心判断：命局整体偏强。\n依据：月令与日支生扶有力。\n不确定：个别流派存在分歧。\n'


def _validate(body: str):
    return validate_candidate(body + FILLER, chart=CHART)


def test_comma_form_is_attributed_to_day_master() -> None:
    """对照：带逗号的写法能被正确识别为日主（基线行为，修缺口时不能破坏）。"""
    result = _validate('日主庚金，身旺。日主庚金，身弱。')
    assert result.blocking
    assert 'internal_contradiction' in {i.code for i in result.issues}


def test_entity_claims_are_not_day_master_claims() -> None:
    """对照：财星/食伤的旺衰不能被当成日主判断。"""
    result = _validate('日主庚金，身旺。财星偏旺，食伤偏弱。')
    assert not result.blocking


def test_bare_day_master_form_contradiction_is_blocked() -> None:
    """缺口：无逗号写法下的自相矛盾必须被判 internal_contradiction。"""
    result = _validate('日主庚金身旺。日主庚金身弱。')
    assert result.blocking
    assert 'internal_contradiction' in {i.code for i in result.issues}


# --- R-19 反例集（r181 §5 点名要求覆盖的写法）--------------------------------
# 这些句子在结构上「像」日主旺衰判断，但语义上不是断言：单句陈述、五行/实体归因、
# 否定、定语修饰、引用他人结论、讨论某个「判定」本身。误判会造成真实的误拒。


def test_single_claim_is_not_a_contradiction() -> None:
    assert not _validate('日主庚金身弱。').blocking


def test_five_element_reading_is_not_day_master_claim() -> None:
    assert not _validate('日主庚金命局中木偏旺而火偏弱。').blocking


def test_negated_claim_is_not_a_contradiction() -> None:
    assert not _validate('不是说日主庚金身弱。').blocking
    assert not _validate('并非日主身弱。').blocking


def test_attributive_phrase_after_day_master_is_not_a_claim() -> None:
    """「表达能力偏弱」是定语不是延续谓语：曾把「日主庚金身旺，表达能力偏弱」判成自相矛盾。"""
    assert not _validate('日主庚金身旺，表达能力偏弱。').blocking


def test_quoting_pre_analysis_conclusion_is_not_an_assertion() -> None:
    """引用本地预分析/算法结论（「本地预分析结论：身强」）不算正方断言。"""
    assert not _validate('日主庚金偏弱。本地预分析结论：身强。').blocking


def test_discussing_a_judgment_is_not_making_it() -> None:
    """「身强判定下可担财」是在讨论判定，不是下判断。"""
    assert not _validate('日主庚金身旺，但身强判定下可担财。').blocking
