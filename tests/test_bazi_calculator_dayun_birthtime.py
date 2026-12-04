"""C2/C16 regression tests: 起运 must account for birth time and year boundary.

C2 bug: compute_chart calls calculate_dayun without birth hour/minute
(bazi_calculator.py:2138), so 起运天数 always counts from 00:00.
C16 bug: junction candidate search only scans terms of birth_year
(bazi_calculator.py:840/:856); 顺排 births after 大雪 have their next 节
(小寒) in the following year and 逆排 births before 小寒 have their prev 节
(大雪) in the previous year → empty candidates → hardcoded 15.0-day
fallback → starting age stuck at 5.0.
"""
from __future__ import annotations

import bazi_calculator as bc


def _starting_age(year, month, day, hour, gender='male'):
    chart = bc.compute_chart(year, month, day, hour, 0, gender, 'Beijing',
                             use_solar_time=True)
    return chart['dayun_summary']['starting_age']


def test_birth_hour_changes_starting_age():
    # 2024-04-02, 甲辰年男命 → 顺排；next 节 = 清明 2024-04-04
    # hour 0 vs 23 differs by ~0.96 day → ~0.3 岁 difference after /3
    early = _starting_age(2024, 4, 2, 0)
    late = _starting_age(2024, 4, 2, 23)
    assert early != late, (
        f'birth hour must affect 起运年龄 (both were {early}); '
        'compute_chart is not passing birth time into calculate_dayun')


def test_forward_direction_crosses_year_boundary():
    # 2024-12-25 男命（甲辰阳年 → 顺排），next 节 = 小寒 2025-01-05
    # delta ≈ 10.5 天 → 起运 ≈ 3.5；15 天兜底会给出 5.0
    age = _starting_age(2024, 12, 25, 12)
    assert 2.5 <= age <= 4.3, f'顺排跨年 起运应≈3.5，实得 {age}（疑似 15 天兜底）'


def test_backward_direction_crosses_year_boundary():
    # 2025-01-02 女命（未到立春，年柱仍是甲辰阳年 → 女命逆排），
    # prev 节 = 大雪 2024-12-06；delta ≈ 26-27 天 → 起运 ≈ 9.0
    age = _starting_age(2025, 1, 2, 12, gender='female')
    assert 7.5 <= age <= 10.0, f'逆排跨年 起运应≈9.0，实得 {age}（疑似 15 天兜底）'
