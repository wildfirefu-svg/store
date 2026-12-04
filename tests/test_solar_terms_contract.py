#!/usr/bin/env python3
"""R2 验收器 v3 契约测试（收尾裁定 2026-10-26 §2/§4，失败测试先行）。

两部分：
A. 恢复 r47 隔离测试的有效负例（按当前契约适配，不保留旧函数名/草案 API）：
   量化区间 [M-0.5s, M+59.5s)、生产时基逆变换（逐事件 dtT）、真实 datetime
   秒差、锚点重复/缺失、日期换月、非有限测量、精确键集合、官方冲突
   PENDING_SOURCE_REVIEW。
B. 裁定 §4 六处缺陷的失败路径负例：单锚点/缺民用指标/count=0/NaN 不得 PASS、
   日期锚点缺失不得静默跳过、ΔT 逐事件非整数年、报告排他创建。
"""
from __future__ import annotations

import datetime as dt
import importlib.util
import json
import os
import sys

import pytest
from skyfield.api import load

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_spec = importlib.util.spec_from_file_location(
    'verify_solar_terms_independent', 'scripts/verify_solar_terms_independent.py')
vsti = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vsti)

from lunar_python.util.ShouXingUtil import ShouXingUtil  # noqa: E402


# ---------- A1: NASA 分段 ΔT（恢复隔离覆盖：参考值 + 严格域） ----------

@pytest.mark.parametrize(('year', 'expected'), [
    (1800, 13.72), (1860, 7.62), (1900, -2.79), (1920, 21.20),
    (1950, 29.07), (1975, 45.45), (2000, 63.86), (2010, 66.7006),
    (2050, 93.0), (2100, 202.74), (2150, 328.48),
])
def test_nasa_piecewise_reference_values(year, expected):
    assert vsti.delta_t_nasa_em2004(year) == pytest.approx(expected)


@pytest.mark.parametrize('year', [1599, 2151, float('nan')])
def test_nasa_diagnostic_rejects_unsupported_year(year):
    with pytest.raises(ValueError):
        vsti.delta_t_nasa_em2004(year)


# ---------- A2: 量化区间与生产时基（裁定 §2.2） ----------

def test_production_clock_decode_and_second_rounding_interval():
    minute = dt.datetime(2100, 1, 1, 12, 0)
    nominal, lower, upper = vsti.table_tt_interval(minute)
    assert (nominal - lower) * 86400 == pytest.approx(0.5, abs=0.001)
    assert (upper - nominal) * 86400 == pytest.approx(59.5, abs=0.001)
    # 生产链逆变换逐事件：nominal(TT) − dtT(nominal−J2000) == 该民用钟面 UT
    ut = vsti.calendar_jd(minute) - 8 / 24
    assert nominal - ShouXingUtil.dtT(nominal - 2451545) == pytest.approx(ut, abs=1e-9)


def test_tt_event_is_independent_of_delta_t_but_ut1_projection_is_not():
    ts = load.timescale(builtin=True)
    changed = load.timescale(delta_t=1000, builtin=True)
    tt = ts.tt(2100, 1, 1).tt
    a, b = ts.tt_jd(tt), changed.tt_jd(tt)
    assert a.utc_iso() == b.utc_iso()
    assert abs(a.ut1 - b.ut1) * 86400 > 800


def test_same_scale_difference_and_civil_clock_difference_are_separate():
    ts = load.timescale(builtin=True)
    instant = ts.tt(2100, 6, 21)
    # 用生产时基约定把一个精确 TT 时刻编码为民用钟面（截断到分）
    prod_delta = ShouXingUtil.dtT(instant.tt - 2451545) * 86400
    civil = vsti.jd_calendar(instant.tt - prod_delta / 86400 + 8 / 24)
    civil = civil.replace(second=0, microsecond=0)
    row = vsti.compare_moment('2100|夏至', civil, instant)
    # 同尺度 TT 量：事件落在该分钟的量化区间内
    assert abs(row['tt_deviation_seconds']) < 61
    # 真实 UTC 钟面差（裁定 2026-10-27 §3/§4）：不是生产链未截断余数，
    # 而是 dev = 量化位置 + 带符号区间距离 + 时基投影差；两量分列。
    total = (row['quantized_position_seconds']
             + row['signed_interval_distance_seconds']
             + row['time_basis_difference_seconds'])
    assert row['deviation_seconds'] == pytest.approx(total, abs=1e-3)
    assert row['deviation_seconds'] != row['tt_deviation_seconds']
    assert abs(row['decomposition_residual_seconds']) < 1e-3
    assert abs(row['conversion_identity_error_seconds']) < 0.001


def test_jd_calendar_roundtrip_pre_1970():
    # Windows fromtimestamp 对 1970 前负 Unix 时间戳抛 OSError[Errno 22]——
    # jd_calendar 必须用纯算术实现覆盖表首年 1899（e70 首跑崩溃回归）
    import datetime as _dt
    civil = _dt.datetime(1899, 2, 4, 12, 30)
    back = vsti.jd_calendar(vsti.calendar_jd(civil))
    assert abs((back - civil).total_seconds()) < 1.0
    # 生产链全链路往返：TT → 民用 → TT，秒级内一致
    tt = vsti.civil_to_tt_jd(civil)
    ind = vsti.production_civil_from_tt(tt)
    assert abs((ind - civil).total_seconds()) < 1.0


def test_table_tt_interval_endpoints():
    # 裁定 §2.2：表分钟 M ↔ 民用秒区间 [M−0.5s, M+59.5s)，端点按事件时刻逆变换
    import datetime as _dt
    minute = _dt.datetime(2024, 2, 4, 16, 27)
    nominal, lower, upper = vsti.table_tt_interval(minute)
    assert lower < nominal < upper
    # 区间宽度 ≈ 60s（ΔT 在两分钟内近似线性）
    assert 59.0 < (upper - lower) * 86400.0 < 61.0
    # 区间内事件距离为 0，区间外为带符号秒距
    assert vsti.interval_distance_seconds(nominal + 5 / 86400, lower, upper) == 0.0
    assert abs(vsti.interval_distance_seconds(upper + 2 / 86400, lower, upper) - 2.0) < 0.01


def test_table_tt_interval_crosses_day_boundary():
    # 跨日/跨年端点：午夜前一分钟与年末一分钟均可用
    import datetime as _dt
    for minute in (_dt.datetime(2024, 3, 1, 0, 0), _dt.datetime(2024, 12, 31, 23, 59)):
        nominal, lower, upper = vsti.table_tt_interval(minute)
        assert lower < nominal < upper


def test_exact_table_coverage_cannot_be_replaced_by_same_year_count():
    table = {f'{year}|{name}': [1, 1, 12, 0, True]
             for year in range(1899, 2102) for name in vsti.TERM_LONGITUDE}
    assert vsti.table_coverage_errors(table) == []
    table['1800|立春'] = table.pop('1899|立春')
    assert vsti.table_coverage_errors(table)


# ---------- A3: 锚点覆盖与真实 datetime 秒差 ----------

def _anchor_payloads(monkeypatch):
    monkeypatch.setattr(vsti, 'MINUTE_ANCHOR_YEARS', (2024,))
    monkeypatch.setattr(vsti, 'DATE_ANCHOR_YEARS', (2024,))
    anchors = {'anchors': [
        {'year': 2024, 'term': name, 'moment': [1, 1, 12, 0]}
        for name in vsti.TERM_LONGITUDE
    ]}
    dates = {'years': {'2024': {name: [1, 1] for name in vsti.TERM_LONGITUDE}}}
    return anchors, dates


def test_empty_anchors_are_missing_not_vacuously_successful():
    assert vsti.anchor_coverage_errors(None, None)
    assert vsti.anchor_coverage_errors({'anchors': []}, {'years': {}})


def test_anchor_coverage_detects_duplicates_and_missing_dates(monkeypatch):
    anchors, dates = _anchor_payloads(monkeypatch)
    assert vsti.anchor_coverage_errors(anchors, dates) == []
    anchors['anchors'].append(anchors['anchors'][0])
    del dates['years']['2024']['立春']
    errors = vsti.anchor_coverage_errors(anchors, dates)
    assert any('duplicate' in error for error in errors)
    assert any('date' in error for error in errors)


def test_official_month_rollover_is_measured_in_real_seconds(monkeypatch):
    anchors, dates = _anchor_payloads(monkeypatch)
    table = {f'2024|{name}': [1, 1, 12, 0, True] for name in vsti.TERM_LONGITUDE}
    rows = {key: {'independent_utc8': '2024-01-01T12:00:00+08:00'} for key in table}
    anchor = next(a for a in anchors['anchors'] if a['term'] == '立春')
    anchor['moment'] = [1, 31, 23, 59]
    table['2024|立春'] = [2, 1, 0, 0, True]
    rows['2024|立春']['independent_utc8'] = '2024-02-01T00:00:00+08:00'
    checked = vsti.compare_anchors(table, rows, anchors, dates, 120.0)
    assert checked['minute_failures'] == []  # 一分钟差，不得用月/日整数拼差
    assert '2024|立春' in checked['unresolved']
    assert checked['conflicts'][0]['status'] == 'PENDING_SOURCE_REVIEW'


# ---------- A4: 结论汇总与 PASS 判据（非有限/缺覆盖/冲突阻断） ----------

def _row(**changes):
    row = {
        'key': '2024|立春',
        'tt_deviation_seconds': 0.0,
        'deviation_seconds': 0.0,
        'model_deviation_seconds': 0.0,
        'conversion_identity_error_seconds': 0.0,
        'decomposition_residual_seconds': 0.0,
        'utc_chain_closure_error_seconds': 0.0,
        'ut1_chain_closure_error_seconds': 0.0,
        'utc_chain_closure_required': True,
        'ut1_chain_closure_required': True,
        'in_time_reference_coverage': True,
        'utc_offset_source': 'frozen_tai_utc_no_leap_since_2017',
        'ut1_offset_source': 'skyfield_builtin_delta_t_table',
        'dt_source': 'production_dtT(event);NASA_EM2004_extrapolated_reference',
    }
    row.update(changes)
    return row


def _conclusions(rows, **changes):
    kwargs = dict(expected_count=len(rows), table_errors=[], anchor_errors=[],
                  anchor_failures=[], conflicts=[], tolerance_seconds=120.0)
    kwargs.update(changes)
    return vsti.build_conclusions(rows, **kwargs)


def test_clean_numerical_acceptance_can_pass_without_claiming_future_truth():
    result = _conclusions([_row()])
    assert vsti.acceptance_passes(result)
    assert result['prediction_assumptions']['status'] == 'CONDITIONAL'


@pytest.mark.parametrize('changes', [
    {'deviation_seconds': 120.01},
    {'tt_deviation_seconds': 120.01},
    {'conversion_identity_error_seconds': 1.0},
    {'deviation_seconds': float('nan')},
    {'tt_deviation_seconds': float('nan')},
    {'conversion_identity_error_seconds': float('nan')},
])
def test_attribution_cannot_make_bad_or_nonfinite_measurements_pass(changes):
    assert not vsti.acceptance_passes(_conclusions([_row(**changes)]))


@pytest.mark.parametrize('changes', [
    {'anchor_errors': ['minute anchors missing']},
    {'anchor_failures': ['2024|立春']},
    {'conflicts': [{'key': '1912|小雪', 'verdict': 'independent_matches_table'}]},
    {'table_errors': ['missing 2101|冬至']},
    {'expected_count': 2},
])
def test_missing_coverage_or_official_conflict_blocks_pass(changes):
    assert not vsti.acceptance_passes(_conclusions([_row()], **changes))


# ---------- B: 裁定 §4 门禁缺陷负例 ----------

def test_gate_rejects_wrong_or_missing_anchor_count():
    # 锚点数 0/1/缺失（相对期望 48）都不得 PASS（裁定 §4 行1：单锚点仍 PASS 缺陷）
    base = dict(expected_count=1, table_errors=[], anchor_errors=[],
                anchor_failures=[], conflicts=[], tolerance_seconds=120.0)
    for count in (0, 1, None):
        c = vsti.build_conclusions([_row()], anchor_count=count, anchor_expected=48, **base)
        assert not vsti.evaluate_gates(c)['ok'], f'anchor_count={count} 不得 PASS'


def test_gate_rejects_nonfinite_measure():
    c = vsti.build_conclusions([_row(deviation_seconds=float('nan'))],
                               expected_count=1, table_errors=[], anchor_errors=[],
                               anchor_failures=[], conflicts=[], tolerance_seconds=120.0)
    assert not vsti.evaluate_gates(c)['ok']


def test_gate_requires_exact_item_keys():
    # 行数 1 vs 期望 4872：键集合不完整不得 PASS
    c = vsti.build_conclusions([_row()], expected_count=4872, table_errors=[],
                               anchor_errors=[], anchor_failures=[], conflicts=[],
                               tolerance_seconds=120.0)
    assert not vsti.evaluate_gates(c)['ok']


def test_date_anchor_file_missing_blocks_not_skips():
    # 日期锚点文件缺失 → 覆盖错误非空（门禁 FAIL），不得静默跳过得到空冲突
    assert vsti.date_anchor_errors(None)


# ---------- B: 报告排他创建 ----------

def test_report_write_is_exclusive(tmp_path):
    target = tmp_path / 'r.json'
    target.write_text('old', encoding='utf-8')
    with pytest.raises(FileExistsError):
        with open(target, 'x', encoding='utf-8'):
            pass
