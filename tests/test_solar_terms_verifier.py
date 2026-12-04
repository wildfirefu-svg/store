#!/usr/bin/env python3
"""验证验收器 v4.1 契约（2026-10-27 裁定 §3/§4 + r67 裁定 §2）。

覆盖：
1. NASA Espenak-Meeus 2004 分段 ΔT（2050-2150 段含 -0.5628*(2150-y) 项），
   2100 → 202.74s（旧误标单一式给 230.88s）；域外/非有限严格拒绝。
2. 容差解析：正式只允许有限 120s；NaN/inf/任意浮点一律拒绝（§4 行3）。
3. PASS 判据 = evaluate_gates 单一实现（r67 §2④）：超容差、官方冲突待核、
   锚点缺失、分解恒等式超差、UTC/UT1 链不闭合或缺闭合行、来源标签无效
   任一 → FAIL；完成归因 ≠ 精度门。
4. 覆盖分列（r67 §2②）：declared_coverage（两链均在声明来源内）与
   out_of_coverage（UT1 外推/无新增闰秒假设）按来源标签判定，非事件年份。
5. UTC 四口径（r67 §2①）：1961 前无 UTC 体制（民用即 UT1）、1961–1972
   IERS 漂移段声明式（1972-03-20=42.184s，v4 曾 42.410s）、1972-01-01 起
   整秒闰秒体制、上次闰秒后冻结；skyfield 1972 前回溯 UTC 为闰秒外推
   （ΔAT 恒 10），漂移段差异逐行存证不参与链门。
"""
import datetime as dt
import importlib.util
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


def test_nasa_delta_t_segments():
    # 2050-2150 段（含 -0.5628*(2150-y)）：2100 → 202.74（裁定核对值）
    assert vsti.delta_t_nasa_em2004(2100) == pytest.approx(202.74, abs=0.01)
    # 2050 边界 → 93.0（NASA 页面明示值）
    assert vsti.delta_t_nasa_em2004(2050) == pytest.approx(93.0, abs=0.01)
    # 2005-2050 段：2024 → 62.92 + 0.32217*24 + 0.005589*576
    assert vsti.delta_t_nasa_em2004(2024) == pytest.approx(73.871344, abs=0.01)
    # 1900-1920 段：1900 → -2.79
    assert vsti.delta_t_nasa_em2004(1900) == pytest.approx(-2.79, abs=0.01)
    # 旧误标单一式在 2100 给 230.88，与新分段值必须不同
    assert abs(vsti.delta_t_nasa_em2004(2100) - (-20 + 32 * ((2100 - 1820) / 100) ** 2)) > 20


def test_nasa_delta_t_strict_domain():
    # 收尾裁定 §2.6：NASA 式仅作诊断，域外/非有限输入必须拒绝（不得静默外推）
    with pytest.raises(ValueError):
        vsti.delta_t_nasa_em2004(1500)
    with pytest.raises(ValueError):
        vsti.delta_t_nasa_em2004(2200)
    with pytest.raises(ValueError):
        vsti.delta_t_nasa_em2004(float('nan'))


def test_old_single_formula_symbol_removed():
    assert not hasattr(vsti, 'delta_t_espenak_meeus'), '误标的单一式符号必须移除'


def test_lunar_python_dtcalc_anchor():
    # 裁定核对值：lunar_python dtCalc(2100) = 186.56785s
    assert ShouXingUtil.dtCalc(2100) == pytest.approx(186.56785, abs=0.01)


def _concl(**over):
    """v4.1 契约下构造一份全绿 conclusions，再按用例覆写个别字段。"""
    c = {
        'count': 4872, 'expected_count': 4872,
        'row_keys': [f'k{i}' for i in range(4872)],
        'nonfinite_measures': [], 'missing_measures': [],
        'table_errors': [], 'anchor_errors': [], 'anchor_failures': [],
        'conflicts': [],
        'anchor_count': 48, 'anchor_expected': 48,
        'tolerance_seconds': 120.0, 'astronomy_tolerance_seconds': 2.0,
        'civil_out_of_tolerance': 0,
        'max_abs_dev_civil_seconds': 40.0,
        'declared_coverage_rows': 3096, 'out_of_coverage_rows': 1776,
        'rows_missing_utc_chain_closure': [],
        'rows_missing_ut1_chain_closure': [],
        'declared_coverage_civil_out_of_tolerance': 0,
        'declared_coverage_max_abs_dev_civil_seconds': 40.0,
        'out_of_coverage_max_abs_dev_civil_seconds': float('nan'),
        'utc_drift_regime_rows': 0,
        'max_abs_utc_drift_regime_closure_seconds': float('nan'),
        'max_abs_dev_tt_seconds': 0.8,
        'max_abs_identity_error_seconds': 1e-6,
        'max_abs_decomposition_residual_seconds': 1e-6,
        'max_abs_utc_chain_closure_seconds': 0.0,
        'max_abs_ut1_chain_closure_seconds': 0.0,
        'offset_sources_valid': True,
        'prediction_labels_valid': True,
        'row_contract_violations': [],
    }
    c.update(over)
    return c


def test_pass_gate_requires_zero_over_tolerance():
    gates = vsti.evaluate_gates(_concl(
        civil_out_of_tolerance=323, max_abs_dev_civil_seconds=178.9,
        conflicts=[{'key': '1912|小雪'}]))
    assert gates['precision_civil_pass'] is False
    assert gates['official_conflicts_pending'] == 1
    assert gates['ok'] is False, '超差 323 项不得输出 PASS'


def test_official_conflicts_are_pending_not_pass():
    gates = vsti.evaluate_gates(_concl(conflicts=[{'key': f'k{i}'} for i in range(6)]))
    assert gates['precision_civil_pass'] is True
    assert gates['official_conflicts_pending'] == 6
    assert gates['ok'] is False, '官方冲突待核未清零不得关闭'


def test_missing_anchors_fail():
    gates = vsti.evaluate_gates(_concl(
        anchor_errors=['minute anchor file missing'], anchor_count=0))
    assert gates['anchors_pass'] is False
    assert gates['ok'] is False


def test_civil_dev_decomposition_identity_per_row():
    # 分解恒等式（裁定 §4 行2）：dev_civil = 量化位置 + 带符号区间距离 + 时基差
    ts = load.timescale(builtin=True)
    minute = dt.datetime(2100, 3, 20, 21, 3)
    nominal, _, _ = vsti.table_tt_interval(minute)
    row = vsti.compare_moment('2100|春分', minute, ts.tt_jd(nominal))
    total = (row['quantized_position_seconds']
             + row['signed_interval_distance_seconds']
             + row['time_basis_difference_seconds'])
    assert row['deviation_seconds'] == pytest.approx(total, abs=1e-3)
    assert abs(row['decomposition_residual_seconds']) < 1e-3
    # 生产钟面（旧 v3 冒充“真实 UTC”的口径）说 ≈0；真实 UTC 投影差 >100s
    assert row['model_deviation_seconds'] == pytest.approx(0.0, abs=1.0)
    assert row['deviation_seconds'] > 100.0, \
        '真实 UTC 投影与生产钟面差 ≈117s，v3 的 40s 不可当作 UTC 差'
    assert abs(row['utc_chain_closure_error_seconds']) < 1.0


def test_utc_offset_declared_leap_regime_boundaries():
    # r67 §2①：v4 曾把体制起点错取首条闰秒日 1972-07-01（得 42.410s）
    ts = load.timescale(builtin=True)
    minute = dt.datetime(1972, 3, 20, 0, 0)
    instant = ts.utc(minute.year, minute.month, minute.day,
                     minute.hour, minute.minute)
    tt_jd = float(instant.tt)
    offset, source, closure = vsti.utc_offset_seconds(tt_jd, instant)
    assert offset == pytest.approx(42.184, abs=1e-6), '1972 上半年闰秒数=0 → 42.184s'
    assert source == 'iers_leap_seconds'
    assert abs(closure) < 1.0, '闰秒体制内 skyfield 实现必须闭合声明值'
    # 1972-01-10 同样 42.184（体制起点 1972-01-01，非 07-01）
    instant2 = ts.utc(1972, 1, 10)
    offset2, source2, _ = vsti.utc_offset_seconds(float(instant2.tt), instant2)
    assert offset2 == pytest.approx(42.184, abs=1e-6)
    assert source2 == 'iers_leap_seconds'


def test_utc_offset_drift_regime_uses_official_iers_segments():
    # r67 §2①：1961–1972 漂移段声明值；1965-06-15 活跃段 1965-03-01
    # （a=3.6401300, MJD0=38761, b=0.001296）→ TT−UTC = 36.0379700
    ts = load.timescale(builtin=True)
    instant = ts.utc(1965, 6, 15)
    utc_jd = vsti.calendar_jd(dt.datetime(1965, 6, 15))
    assert vsti._declared_tt_utc_offset(utc_jd) == pytest.approx(36.0379700, abs=1e-9)
    offset, source, closure = vsti.utc_offset_seconds(float(instant.tt), instant)
    assert source == 'iers_utc_drift_1961_1971_declared'
    assert offset == pytest.approx(36.0379700, abs=1e-9), \
        '漂移段民用钟面必须用官方 IERS 声明值'
    # skyfield 1972 前回溯 UTC 为闰秒外推（ΔAT 恒 10 → 42.184），与官方差
    # ≈6.146s 属已知实现限制，必须逐行存证为 closure 而非掩盖
    assert closure == pytest.approx(42.184 - 36.0379700, abs=1e-6)
    assert closure > vsti.CHAIN_TOLERANCE_SECONDS, \
        '漂移段 closure 是 skyfield 限制证据，不参与链门但不得抹零'


def test_utc_offset_pre1961_is_ut1_not_utc():
    # 1961 前无 UTC 体制：民用即 UT1/GMT，无声明值可闭合
    ts = load.timescale(builtin=True)
    instant = ts.utc(1950, 3, 21)
    offset, source, closure = vsti.utc_offset_seconds(float(instant.tt), instant)
    assert source == 'pre1961_no_utc_regime_civil_is_ut1_gmt'
    assert closure is None
    assert offset == pytest.approx((float(instant.tt) - float(instant.ut1)) * 86400.0,
                                   abs=1e-9)
    with pytest.raises(ValueError):
        vsti._declared_tt_utc_offset(2435000.5)  # 1955 → 无 UTC 声明值


def test_row_missing_required_chain_closure_fails():
    # r67 §2③：闭合应为存在却为 None 的行直接 FAIL（不得被零值行掩盖）
    rows = [{
        'key': '2024|春分', 'deviation_seconds': 24.0,
        'model_deviation_seconds': 0.5, 'tt_deviation_seconds': 0.2,
        'conversion_identity_error_seconds': 1e-7,
        'decomposition_residual_seconds': 1e-7,
        'utc_chain_closure_error_seconds': None,
        'utc_chain_closure_required': True,
        'ut1_chain_closure_error_seconds': 0.0,
        'ut1_chain_closure_required': True,
        'in_time_reference_coverage': True,
        'utc_offset_source': 'frozen_tai_utc_no_leap_since_2017',
        'ut1_offset_source': 'skyfield_builtin_delta_t_table',
        'dt_source': 'production_dtT(event);NASA_EM2004_extrapolated_reference',
    }]
    c = vsti.build_conclusions(rows, expected_count=1, table_errors=[],
                               anchor_errors=[], anchor_failures=[],
                               conflicts=[], tolerance_seconds=120.0)
    assert c['rows_missing_utc_chain_closure'] == ['2024|春分']
    gates = vsti.evaluate_gates(c)
    assert gates['utc_chain_closure_present'] is False
    assert gates['ok'] is False


@pytest.mark.parametrize(('raw', 'experimental', 'expected'), [
    ('2.0', False, (120.0, True)),
    ('2', False, (120.0, True)),
    ('2.0', True, (120.0, True)),
    ('3.0', True, (180.0, False)),
    ('nan', True, None),
    ('nan', False, None),
    ('inf', True, None),
    ('-inf', False, None),
])
def test_tolerance_parsing_rejects_nonfinite_and_arbitrary(raw, experimental, expected):
    # 裁定 §4 行3：NaN/inf 曾被静默当作“跳过超差”；正式验收只允许 120s
    if expected is None:
        with pytest.raises(ValueError):
            vsti.resolve_tolerance_seconds(raw, experimental)
    else:
        assert vsti.resolve_tolerance_seconds(raw, experimental) == expected


def test_tolerance_non_formal_requires_explicit_flag():
    with pytest.raises(ValueError):
        vsti.resolve_tolerance_seconds('3.0', False)


@pytest.mark.parametrize('over', [
    {'max_abs_decomposition_residual_seconds': 59.507},
    {'max_abs_identity_error_seconds': 5.0},
    {'max_abs_utc_chain_closure_seconds': 5.0},
    {'max_abs_ut1_chain_closure_seconds': 5.0},
    {'offset_sources_valid': False},
    {'declared_coverage_civil_out_of_tolerance': 1},
    {'rows_missing_utc_chain_closure': ['1965|夏至']},
    {'rows_missing_ut1_chain_closure': ['2100|春分']},
    {'row_contract_violations': [{'key': '2024|春分',
                                  'problems': ['in_time_reference_coverage:缺失'
                                               '(来源推导应为True)']}]},
    {'missing_measures': ['2100|春分']},
    {'prediction_labels_valid': False},
])
def test_v4_gates_block_pass(over):
    # 裁定 §4 行1–行2：e70 曾把 59.5s 残差留在“全绿”报告里；r67 §2③：缺闭合行不得过
    gates = vsti.evaluate_gates(_concl(**over))
    assert gates['ok'] is False


def test_declared_coverage_and_out_of_coverage_are_separated():
    rows = [
        {'key': '2024|春分', 'deviation_seconds': 24.0,
         'model_deviation_seconds': 0.5, 'tt_deviation_seconds': 0.2,
         'conversion_identity_error_seconds': 1e-7,
         'decomposition_residual_seconds': 1e-7,
         'utc_chain_closure_error_seconds': 0.0,
         'utc_chain_closure_required': True,
         'ut1_chain_closure_error_seconds': 0.0,
         'ut1_chain_closure_required': True,
         'in_time_reference_coverage': True,
         'utc_offset_source': 'frozen_tai_utc_no_leap_since_2017',
         'ut1_offset_source': 'skyfield_builtin_delta_t_table',
         'dt_source': 'production_dtT(event);NASA_EM2004_extrapolated_reference'},
        {'key': '2100|春分', 'deviation_seconds': 658.0,
         'model_deviation_seconds': 40.0, 'tt_deviation_seconds': 0.2,
         'conversion_identity_error_seconds': 1e-7,
         'decomposition_residual_seconds': 1e-7,
         'utc_chain_closure_error_seconds': 0.0,
         'utc_chain_closure_required': True,
         'ut1_chain_closure_error_seconds': None,
         'ut1_chain_closure_required': False,
         'in_time_reference_coverage': False,
         'utc_offset_source': 'assumed_no_future_leaps',
         'ut1_offset_source': 'skyfield_builtin_delta_t_extrapolation',
         'dt_source': 'production_dtT(event);NASA_EM2004_extrapolated_reference'},
    ]
    c = vsti.build_conclusions(rows, expected_count=2, table_errors=[],
                               anchor_errors=[], anchor_failures=[],
                               conflicts=[], tolerance_seconds=120.0)
    assert c['declared_coverage_rows'] == 1
    assert c['out_of_coverage_rows'] == 1
    assert c['declared_coverage_civil_out_of_tolerance'] == 0
    assert c['declared_coverage_max_abs_dev_civil_seconds'] == pytest.approx(24.0)
    assert c['out_of_coverage_max_abs_dev_civil_seconds'] == pytest.approx(658.0)
    assert c['missing_measures'] == []
    # UT1 链外推行闭合残差为 None 是合法标注；UTC 链必须闭合
    assert c['max_abs_ut1_chain_closure_seconds'] == 0.0
    assert c['max_abs_utc_chain_closure_seconds'] == 0.0


def test_out_of_coverage_deviation_does_not_enter_verified_precision():
    # 覆盖外超 120s 不影响 declared_coverage 门，但全行严格门与 ok 仍 FAIL
    gates = vsti.evaluate_gates(_concl(
        civil_out_of_tolerance=192, declared_coverage_civil_out_of_tolerance=0,
        out_of_coverage_rows=1776, declared_coverage_rows=3096,
        out_of_coverage_max_abs_dev_civil_seconds=178.9))
    assert gates['declared_coverage_pass'] is True
    assert gates['precision_civil_pass'] is False
    assert gates['out_of_coverage_conditional'] is True
    assert gates['ok'] is False


def test_astronomy_gate_separate_from_civil():
    gates = vsti.evaluate_gates(_concl(
        civil_out_of_tolerance=323, max_abs_dev_civil_seconds=178.9,
        max_abs_dev_tt_seconds=1.9))
    assert gates['astronomy_pass'] is True, '区间距离 1.9s<2s 应通过'
    assert gates['precision_civil_pass'] is False
    assert gates['ok'] is False


_TT_JD_2024 = 2460389.5008  # 2024-03-20 00:00 UTC 附近的 TT JD（MJD≈60389）


def _contract_row(key='2024|春分', tt_jd=_TT_JD_2024, **over):
    row = {
        'key': key, 'tt_jd': tt_jd, 'deviation_seconds': 24.0,
        'model_deviation_seconds': 0.5, 'tt_deviation_seconds': 0.2,
        'conversion_identity_error_seconds': 1e-7,
        'decomposition_residual_seconds': 1e-7,
        'utc_chain_closure_error_seconds': 0.0,
        'utc_chain_closure_required': True,
        'ut1_chain_closure_error_seconds': 0.0,
        'ut1_chain_closure_required': True,
        'in_time_reference_coverage': True,
        'utc_offset_source': 'frozen_tai_utc_no_leap_since_2017',
        'ut1_offset_source': 'skyfield_builtin_delta_t_table',
        'dt_source': 'production_dtT(event);NASA_EM2004_extrapolated_reference',
    }
    row.update(over)
    return row


def _build(rows):
    return vsti.build_conclusions(rows, expected_count=len(rows), table_errors=[],
                                  anchor_errors=[], anchor_failures=[],
                                  conflicts=[], tolerance_seconds=120.0)


def test_row_missing_self_reported_markers_fails():
    # r71 §2 门复核负例1：删掉自报 required/coverage 标记 → 来源推导义务仍在，
    # 标记缺失即 FAIL（不得“缺标记就跳过检查”）
    row = _contract_row()
    for f in ('utc_chain_closure_required', 'ut1_chain_closure_required',
              'in_time_reference_coverage'):
        del row[f]
    c = _build([row])
    assert len(c['row_contract_violations']) == 1
    assert any('缺失' in p for p in c['row_contract_violations'][0]['problems'])
    gates = vsti.evaluate_gates(c)
    assert gates['row_contract_pass'] is False
    assert gates['ok'] is False


def test_row_source_era_mismatch_fails():
    # r71 §2 门复核负例2：2024 行谎标漂移段来源（想借漂移标签豁免 UTC 闭合
    # 门）→ 时代推导（MJD≥57754 只允许冻结/假设）直接判违规
    row = _contract_row(utc_offset_source='iers_utc_drift_1961_1971_declared',
                        utc_chain_closure_error_seconds=99.0)
    c = _build([row])
    assert len(c['row_contract_violations']) == 1
    assert any('与事件时代不符' in p
               for p in c['row_contract_violations'][0]['problems'])
    gates = vsti.evaluate_gates(c)
    assert gates['row_contract_pass'] is False
    assert gates['ok'] is False


def test_row_conflicting_required_flag_fails():
    # r71 §2 门复核：自报 required=False 与来源推导 True 冲突 → FAIL
    row = _contract_row(utc_chain_closure_required=False)
    c = _build([row])
    assert any('冲突' in p for p in c['row_contract_violations'][0]['problems'])
    assert vsti.evaluate_gates(c)['ok'] is False


def test_contract_consistent_row_passes():
    # 正例：自报标记与来源推导一致 → 无契约违规（其余门另测）
    c = _build([_contract_row()])
    assert c['row_contract_violations'] == []
    assert vsti.evaluate_gates(c)['row_contract_pass'] is True
