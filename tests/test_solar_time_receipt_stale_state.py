"""R-65 / e552：用户已校正真太阳时（time_basis=true_solar）时，回执不得泄漏上一次查询的地点信息。

背景：`compute_chart` 在 true_solar 分支不调用 `calculate_true_solar_time`，
但随后仍从模块级 `_solar_time_last_info` 读取经度/城市/时区——
同一进程里前一次若查过北京，本次回执就会写成「北京、116.4°」。
"""
from __future__ import annotations

import bazi_calculator as bc


def _solar_my_chart():
    # 与 tests/bazi_snapshot_helper.py 的 SNAPSHOT_CASES['solar_my'] 同一输入
    return bc.compute_chart(2000, 1, 15, 8, 12, 'male', '马来西亚', True)


def test_user_adjusted_solar_time_has_no_location_fields():
    chart = _solar_my_chart()
    info = chart['true_solar_info']
    assert info['time_basis'] == 'true_solar'
    assert info['method'] == 'user_adjusted'
    assert info['location_status'] == 'not_applicable'
    assert info['longitude'] is None
    assert info['tz_offset'] is None
    assert info['location_source'] is None
    assert info['location_canonical'] is None
    assert info['location_matched'] is False


def test_stale_state_from_previous_lookup_does_not_leak():
    bc.compute_chart(1993, 7, 15, 14, 0, 'male', 'Beijing', False)
    info = _solar_my_chart()['true_solar_info']
    assert info['longitude'] is None, f'泄漏了上一次查询的经度: {info["longitude"]}'
    assert info['location_canonical'] is None, f'泄漏了上一次查询的城市: {info["location_canonical"]}'


def test_civil_time_still_reports_matched_location():
    info = bc.compute_chart(1993, 7, 15, 14, 0, 'male', 'Beijing', False)['true_solar_info']
    assert info['location_status'] == 'matched'
    assert info['longitude'] == 116.4
    assert info['location_canonical'] == '北京'
