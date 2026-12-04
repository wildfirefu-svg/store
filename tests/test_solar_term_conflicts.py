#!/usr/bin/env python3
"""`scripts/report_solar_term_conflicts.py` 的偏移计算契约（e81）。

六条冲突的「采官方日期所需偏移」是判定"历史口径差异 vs 抄录错误"的关键数字，
这里固定三种边界：官方日期在次日（正偏移）、官方日期在前一日（负偏移）、日期本就一致。
"""
import datetime as dt
import importlib.util
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_spec = importlib.util.spec_from_file_location(
    'report_solar_term_conflicts', 'scripts/report_solar_term_conflicts.py')
rstc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rstc)


def test_shift_forward_when_official_date_is_next_day():
    real = dt.datetime(1912, 11, 22, 23, 48, 7, 414205)
    assert rstc.required_shift_seconds(real, '1912-11-23') == pytest.approx(712.586, abs=1e-3)


def test_shift_backward_when_official_date_is_previous_day():
    real = dt.datetime(1928, 6, 22, 0, 6, 22, 61496)
    assert rstc.required_shift_seconds(real, '1928-06-21') == pytest.approx(-382.061, abs=1e-3)


def test_zero_shift_when_dates_already_match():
    real = dt.datetime(2024, 3, 20, 11, 6, 0)
    assert rstc.required_shift_seconds(real, '2024-03-20') == 0.0


def test_non_adjacent_date_is_rejected():
    real = dt.datetime(2024, 3, 20, 11, 6, 0)
    with pytest.raises(ValueError):
        rstc.required_shift_seconds(real, '2024-03-25')


def test_official_dates_cover_the_six_conflicts():
    assert sorted(rstc.OFFICIAL_DATES) == sorted([
        '1912|小雪', '1913|秋分', '1917|大雪', '1927|白露', '1928|夏至', '1979|大寒'])
