"""D09 剩余项：1899/2101 缓冲节气 + `verified` 标志与时刻精确度解耦。

裁定原文（2026-10-22-mvp-decisions.md D09）：
- 主表 1900–2100 共 201×24，另需 1899/2101 缓冲节气供起运跨年查询（不扩展出生年份支持域）；
- `verified` 不得仅因脚本生成成功便全部置 true，须区分计算来源、跨实现核对与官方核验；
  引擎若借该标志决定是否比较时分，需明确调整标志语义或读取逻辑。
"""
from __future__ import annotations

import datetime as _dt

import bazi_calculator as bc


def _load():
    return bc._load_solar_terms()


def test_table_has_buffer_years():
    table = _load()
    for year in (1899, 1900, 2100, 2101):
        keys = [k for k in table if k.startswith(f'{year}|')]
        assert len(keys) == 24, f'{year} 应有 24 个节气，实际 {len(keys)}'
    # 出生支持域不变：仍以 1900-2100 为准（表多出的只是缓冲）
    assert '1899|立春' in table and '2101|立春' in table


def test_forward_junction_uses_2101_buffer():
    """2100-12-30 之后的下一节是 2101 小寒，必须读表而不是公式兜底。"""
    expected = bc._jie_moment_from_table(2101, '小寒')
    assert expected is not None
    got = bc._find_jie_junction(_dt.datetime(2100, 12, 30, 12, 0), '顺排')
    assert got == expected


def test_backward_junction_uses_1899_buffer():
    """1900-01-03 之前的近节是 1899 大雪，必须读表而不是公式兜底。"""
    expected = bc._jie_moment_from_table(1899, '大雪')
    assert expected is not None
    got = bc._find_jie_junction(_dt.datetime(1900, 1, 3, 12, 0), '逆排')
    assert got == expected


def test_verified_flag_no_longer_gates_minute_comparison(monkeypatch):
    """第五位 True/False 不再决定是否按分钟比较；只有缺钟点(-1)才退化为日期级。"""
    real = dict(_load())

    # 真实表：2024 惊蛰 3/5 10:22，10:00 出生仍在雨水（寅月）
    monkeypatch.setattr(bc, '_solar_term_lookup', dict(real))
    assert bc.get_solar_term_info(2024, 3, 5, 10, 0)[0] == '雨水'

    # 同上但第五位改成 False：仍按分钟比较 → 结果不变
    patched = dict(real)
    patched['2024|惊蛰'] = [3, 5, 10, 22, False]
    monkeypatch.setattr(bc, '_solar_term_lookup', patched)
    assert bc.get_solar_term_info(2024, 3, 5, 10, 0)[0] == '雨水'

    # 钟点缺失(-1)即使第五位为 True，也退化为日期级：当天即算已过 → 惊蛰
    patched_date_only = dict(real)
    patched_date_only['2024|惊蛰'] = [3, 5, -1, 0, True]
    monkeypatch.setattr(bc, '_solar_term_lookup', patched_date_only)
    info = bc.get_solar_term_info(2024, 3, 5, 10, 0)
    assert info[0] == '惊蛰'
    assert info[1] == bc.JIE_MONTH_BRANCH['惊蛰']
