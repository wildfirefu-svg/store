"""D10 晚子时规则：23:00 换日（2026-10-22-mvp-decisions.md）。

裁定原文：「首版采用 23:00 换日：日柱与子时时干共同按次日的日干计算；
不提供首版流派切换 UI。……接受 23:00–23:59 历史结果变化，必须形成新计算版本。」

期望值全部由「官方纪日锚点 + 纯日期差」独立推算，不使用被测引擎计算期望：
1949-10-01 = 甲子（cases_l1_anchors.json day_ganzhi_anchors），六十甲子按日递增。

同时锁定 D10 的边界约束：日柱换日不等于把出生民用日期、农历生日、月柱节气
时刻一律加一天。
"""
from __future__ import annotations

import datetime as _dt

import pytest

import bazi_calculator as bc

TIANGAN = '甲乙丙丁戊己庚辛壬癸'
DIZHI = '子丑寅卯辰巳午未申酉戌亥'

ANCHOR = _dt.date(1949, 10, 1)   # 甲子 (index 0)
ANCHOR_GAN, ANCHOR_ZHI = '甲', '子'


def _expected_day_ganzhi(d: _dt.date) -> tuple[str, str]:
    """由 1949-10-01=甲子 锚点按日差独立推算日柱。"""
    idx = (_dt.date(d.year, d.month, d.day) - ANCHOR).days % 60
    assert (ANCHOR_GAN, ANCHOR_ZHI) == (TIANGAN[0], DIZHI[0])
    return TIANGAN[idx % 10], DIZHI[idx % 12]


def _expected_zi_hour_stem(day_gan: str) -> str:
    """五鼠遁：子时时干 = 日干序×2 mod 10。"""
    return TIANGAN[(TIANGAN.index(day_gan) * 2) % 10]


def _chart(year, month, day, hour, minute=0, gender='male'):
    return bc.compute_chart(
        year=year, month=month, day=day, hour=hour, minute=minute,
        gender=gender, location='Beijing', use_solar_time=True,
    )


def test_late_zi_hour_switches_day_pillar():
    """23:00–23:59 出生：日柱取次日。"""
    chart = _chart(2024, 2, 10, 23, 30)
    expect = _expected_day_ganzhi(_dt.date(2024, 2, 11))
    got = (chart['four_pillars']['day']['gan'], chart['four_pillars']['day']['zhi'])
    assert got == expect
    # 与同一锚点系列的另一条独立事实交叉核对：2024-02-10 为甲辰，次日必为乙巳
    assert expect == ('乙', '巳')


def test_late_zi_hour_hour_stem_follows_next_day_stem():
    """23:00 出生：时柱为子时，时干按次日日干起（五鼠遁）。"""
    chart = _chart(2024, 2, 10, 23, 30)
    next_gan = _expected_day_ganzhi(_dt.date(2024, 2, 11))[0]
    hour = chart['four_pillars']['hour']
    assert (hour['gan'], hour['zhi']) == (_expected_zi_hour_stem(next_gan), '子')
    assert (hour['gan'], hour['zhi']) == ('丙', '子')


def test_before_23_keeps_current_day():
    """22:59 出生：日柱仍为当日，时柱为亥时。"""
    chart = _chart(2024, 2, 10, 22, 59)
    assert (chart['four_pillars']['day']['gan'], chart['four_pillars']['day']['zhi']) \
        == _expected_day_ganzhi(_dt.date(2024, 2, 10)) == ('甲', '辰')
    hour = chart['four_pillars']['hour']
    assert (hour['gan'], hour['zhi']) == ('乙', '亥')


def test_early_zi_hour_keeps_current_day():
    """00:00–00:59 出生：日柱当日，时干由当日日干起（早子时）。"""
    chart = _chart(2024, 2, 10, 0, 30)
    assert (chart['four_pillars']['day']['gan'], chart['four_pillars']['day']['zhi']) \
        == _expected_day_ganzhi(_dt.date(2024, 2, 10)) == ('甲', '辰')
    hour = chart['four_pillars']['hour']
    assert (hour['gan'], hour['zhi']) == ('甲', '子')


def test_day_switch_across_year_boundary():
    """跨年边界：12-31 23:30 的日柱等于次年 01-01 的日柱，且与 01-01 00:30 连续。"""
    late = _chart(2024, 12, 31, 23, 30)
    early = _chart(2025, 1, 1, 0, 30)
    expect_new_year = _expected_day_ganzhi(_dt.date(2025, 1, 1))
    got_late = (late['four_pillars']['day']['gan'], late['four_pillars']['day']['zhi'])
    got_early = (early['four_pillars']['day']['gan'], early['four_pillars']['day']['zhi'])
    assert got_late == expect_new_year
    assert got_early == expect_new_year
    assert got_late != _expected_day_ganzhi(_dt.date(2024, 12, 31))


def test_day_switch_does_not_move_civil_date_or_month_pillar():
    """日柱换日不得把民用日期、月柱一律加一天。"""
    late = _chart(2024, 2, 10, 23, 30)
    noon = _chart(2024, 2, 10, 12, 0)
    assert late['birth_info']['day'] == 10
    assert late['birth_info']['month'] == 2
    # 同一天内 23:30 与 12:00 未跨节气，年柱/月柱干支必须一致
    # （四柱字典里的十神字段随日主变化，故只比较干支本体）
    for key in ('year', 'month'):
        assert (late['four_pillars'][key]['gan'], late['four_pillars'][key]['zhi']) \
            == (noon['four_pillars'][key]['gan'], noon['four_pillars'][key]['zhi'])
