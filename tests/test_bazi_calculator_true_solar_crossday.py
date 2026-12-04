"""C1 regression tests: true solar time correction crossing midnight.

Bug: calculate_true_solar_time wraps adjusted time with `% 1440`
(bazi_calculator.py:1877/1889/1896) and returns no day offset, so
compute_chart keeps the original date — the day pillar (and month/year
boundary near month/year turns) is computed for the wrong date.
"""
from __future__ import annotations

import bazi_calculator as bc


def test_day_offset_reported_backward():
    # 乌鲁木齐 87.6°E: longitude correction ≈ (87.6-120)*4 ≈ -130 min (+eot)
    # local 00:30 → true solar ≈ 22:2x on the PREVIOUS day
    hour, minute, _adj, _method, day_offset = bc.calculate_true_solar_time(0, 30, '乌鲁木齐', 5)
    assert day_offset == -1
    assert (hour, minute) != (0, 30)


def test_day_offset_reported_forward():
    # Tokyo 139.7°E tz+9: local 23:50 → UTC 14:50 → Beijing 22:50
    # → longitude correction ≈ +79 min (+eot) → ≈ 00:1x NEXT day
    hour, minute, _adj, _method, day_offset = bc.calculate_true_solar_time(23, 50, 'Tokyo', 5)
    assert day_offset == 1


def test_cross_midnight_backward_uses_previous_day_pillar():
    chart = bc.compute_chart(1990, 5, 15, 0, 30, 'male', '乌鲁木齐')
    expected = bc.get_day_pillar(1990, 5, 14)
    day = chart['four_pillars']['day']
    assert (day['gan'], day['zhi']) == expected
    assert chart['true_solar_info']['adjusted_time'].startswith('1990-05-14')


def test_cross_midnight_forward_uses_next_day_pillar():
    chart = bc.compute_chart(1990, 5, 15, 23, 50, 'male', 'Tokyo')
    expected = bc.get_day_pillar(1990, 5, 16)
    day = chart['four_pillars']['day']
    assert (day['gan'], day['zhi']) == expected
    assert chart['true_solar_info']['adjusted_time'].startswith('1990-05-16')


def test_no_cross_keeps_date():
    chart = bc.compute_chart(1990, 5, 15, 12, 0, 'male', 'Beijing')
    assert chart['true_solar_info']['adjusted_time'].startswith('1990-05-15')
