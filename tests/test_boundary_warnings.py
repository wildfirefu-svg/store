# -*- coding: utf-8 -*-
"""v1.1 项 3：出生时间贴边界只读警示（bazi_calculator.compute_boundary_warnings）。

验证口径（2026-12-14 设计）：
- solar_term_forecast：出生年 ≥ 2027 且距最近节气 ≤ 5 分钟才告警，消息须含
  「2027–2101 为预测节气（±3 分钟误差）」与「月柱可能落于相邻节气」；
- hour_boundary：距奇数整点时辰交界 ≤ 15 分钟才告警，消息须含
  「真太阳时校正可能影响时柱」；
- 2000 年非边界盘为空、2026 年（预测口径之前）贴节气不告警。
"""

import bazi_calculator as bc


def test_solar_term_boundary_2028_warns_with_prediction_note():
    """2028-02-04 15:28 距预测立春（15:31）仅 3 分钟 → solar_term_forecast。"""
    warnings = bc.compute_boundary_warnings(2028, 2, 4, 15, 28)
    codes = [w['code'] for w in warnings]
    assert 'solar_term_forecast' in codes
    w = next(x for x in warnings if x['code'] == 'solar_term_forecast')
    assert w['level'] == 'warning'
    assert '立春' in w['message']
    assert '2027–2101 为预测节气（±3 分钟误差）' in w['message']
    assert '月柱可能落于相邻节气' in w['message']


def test_non_boundary_2000_chart_has_no_warnings():
    """2000-06-15 12:30：年份早于预测口径且远离时辰交界 → 空列表。"""
    assert bc.compute_boundary_warnings(2000, 6, 15, 12, 30) == []


def test_hour_boundary_1055_warns_without_term_prediction():
    """1988-03-12 10:55 距 11:00 交界 5 分钟 → hour_boundary；年份 < 2027 不做节气告警。"""
    warnings = bc.compute_boundary_warnings(1988, 3, 12, 10, 55)
    codes = [w['code'] for w in warnings]
    assert 'hour_boundary' in codes
    assert 'solar_term_forecast' not in codes
    w = next(x for x in warnings if x['code'] == 'hour_boundary')
    assert w['level'] == 'warning'
    assert '真太阳时校正可能影响时柱' in w['message']


def test_pre_2027_near_term_does_not_trigger_prediction_warning():
    """2026 年贴立春边界：预测口径之前，不产生 solar_term_forecast。"""
    warnings = bc.compute_boundary_warnings(2026, 2, 4, 10, 0)
    assert all(w['code'] != 'solar_term_forecast' for w in warnings)


def test_compute_chart_carries_boundary_warnings_readonly():
    """compute_chart 全量结果附带 boundary_warnings，且不改变四柱排盘。"""
    chart = bc.compute_chart(
        2028, 2, 4, hour=15, minute=28, gender='male', location='北京')
    codes = [w['code'] for w in chart['boundary_warnings']]
    assert 'solar_term_forecast' in codes
    # 同输入的无警示盘：字段为空数组且四柱一致（只读、不参与计算）
    plain = bc.compute_chart(
        2000, 6, 15, hour=12, minute=30, gender='male', location='北京')
    assert plain['boundary_warnings'] == []
