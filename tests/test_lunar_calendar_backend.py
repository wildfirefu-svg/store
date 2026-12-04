"""C12/D01 验收：iztro 为唯一生产后端、l2s 春节落 1 月可解、失败显式报错。

期望值由独立参考 lunar_python 生成（Lunar.fromYmd(y, 1, 1).getSolar() 等），
不经过被测引擎，符合 D01「不得同源自证」。
"""
import importlib.util
import sys

import pytest

import lunar_calendar as lc

# lunar_python 独立参考：农历正月初一 → 公历（春节）
SPRING_FESTIVAL = {
    1990: (1990, 1, 27),
    1993: (1993, 1, 23),
    2004: (2004, 1, 22),
    2012: (2012, 1, 23),
    2020: (2020, 1, 25),
    2023: (2023, 1, 22),
}


def test_l2s_spring_festival_in_january():
    """C12 回归：旧桥从 date(ly, 2, 1) 起扫 400 天，春节落 1 月时静默返回恒等值。"""
    for year, expected in SPRING_FESTIVAL.items():
        assert lc.lunar_to_solar(year, 1, 1) == expected


def test_l2s_early_lunar_month_before_february():
    """农历 1990 正月初五 = 1990-01-31（旧桥从 2/1 起扫，命中不了 → 返回恒等值）。"""
    assert lc.lunar_to_solar(1990, 1, 5) == (1990, 1, 31)


def test_l2s_leap_month():
    """2023 闰二月初一 = 2023-03-22（独立参考 lunar_python）。"""
    assert lc.lunar_to_solar(2023, 2, 1, True) == (2023, 3, 22)


def test_roundtrip_sample():
    for solar in [(1900, 1, 31), (1990, 1, 31), (2023, 3, 22)]:
        assert lc.lunar_to_solar(*lc.solar_to_lunar(*solar)) == solar


def test_single_interpreter_only():
    """D01：只使用应用自身解释器，不再探测其他解释器。"""
    assert lc._IZTRO_PYTHON == sys.executable
    assert not hasattr(lc, '_find_python')


def test_r1_builtin_implementation_removed():
    """R1（2026-10-23 裁定）：内置年表/算法/回退开关必须整体删除，不得残留。"""
    assert not hasattr(lc, '_ALLOW_BUILTIN_FALLBACK')
    assert not hasattr(lc, '_builtin_solar_to_lunar')
    assert not hasattr(lc, '_builtin_lunar_to_solar')
    assert not hasattr(lc, '_LUNAR_YEARS')


def test_no_silent_fallback(monkeypatch):
    """D01：缺依赖/转换失败必须抛结构化错误，不能静默返回内置近似值。"""
    monkeypatch.setattr(lc, '_iztro_solar_to_lunar', None)
    monkeypatch.setattr(lc, '_iztro_lunar_to_solar', None)
    with pytest.raises(lc.LunarConversionError) as ei:
        lc.solar_to_lunar(2000, 1, 1)
    err = ei.value.to_dict()
    assert err['code'] == 'lunar_conversion_failed'
    assert err['operation'] == 'solar_to_lunar'
    assert 'iztro_py' in err['reason']


def test_r1_backend_unavailable_fails_closed(monkeypatch):
    """R1：后端不可用/失败一律显式报错，任何年份（表内外）都无回退。"""
    monkeypatch.setattr(lc, '_call_iztro', lambda *a, **k: None)
    for year in (1899, 1900, 1990, 2000, 2100, 2101):
        with pytest.raises(lc.LunarConversionError) as ei:
            lc.solar_to_lunar(year, 6, 1)
        d = ei.value.to_dict()
        assert d['operation'] == 'solar_to_lunar'
        assert 'iztro' in d['reason']
        with pytest.raises(lc.LunarConversionError):
            lc.lunar_to_solar(year, 1, 1)


def test_r1_iztro_failure_fails_closed(monkeypatch):
    """R1：iztro 调用返回异常结果（None）也必须显式失败，不得静默。"""
    monkeypatch.setattr(lc, '_call_iztro', lambda *a, **k: None)
    with pytest.raises(lc.LunarConversionError) as ei:
        lc.lunar_to_solar(2023, 2, 1, True)
    assert ei.value.to_dict()['operation'] == 'lunar_to_solar'


def test_api_returns_structured_error(monkeypatch):
    """REST 口径：转换失败 → 422 + {'error': {...}}，与 MCP 的 to_dict 同源。"""
    spec = importlib.util.spec_from_file_location('api_server_lunar', 'api_server.py')
    api = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(api)
    from fastapi.testclient import TestClient

    monkeypatch.setattr(lc, '_call_iztro', lambda *a, **k: None)
    client = TestClient(api.app)
    r = client.post('/api/chart', json={
        'year': 2000, 'month': 1, 'day': 1, 'hour': 12, 'minute': 0,
        'gender': 'male', 'location': 'Beijing',
    })
    assert r.status_code == 422, r.text
    assert r.json()['error']['code'] == 'lunar_conversion_failed'
