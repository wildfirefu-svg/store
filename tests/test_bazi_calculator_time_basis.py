"""D11 真太阳时口径：显式区分「民用钟表时间 / 已是真太阳时」，禁止重复校正。

裁定依据：2026-10-22-mvp-decisions.md D11
- 默认输入 = 出生地民用钟表时间，由服务端自动校正；
- 必须显式区分两种口径，禁止重复校正；
- `use_solar_time=True` 的旧语义是「已校正、跳过服务端校正」，不得直接反转；
- 缺地点/时区时必须明确标注无法校正，不得冒充已校正。
"""
from __future__ import annotations

import importlib.util

import pytest

import bazi_calculator as bc

BASE = dict(year=2000, month=1, day=15, hour=8, minute=12, gender='male')


def _chart(**kw):
    args = {**BASE, **kw}
    return bc.compute_chart(**args)


# ── 引擎层：口径等价与冲突 ─────────────────────────────────────────────

def test_civil_basis_equals_default():
    """time_basis='civil' 与默认行为完全一致（服务端自动校正）。"""
    a = _chart(location='马来西亚')
    b = _chart(location='马来西亚', time_basis='civil')
    assert a['four_pillars'] == b['four_pillars']
    assert a['true_solar_info']['adjustment_minutes'] == b['true_solar_info']['adjustment_minutes']


def test_true_solar_basis_equals_use_solar_time_true():
    """time_basis='true_solar' 等价于旧 use_solar_time=True：不再二次校正。"""
    a = _chart(location='马来西亚', use_solar_time=True)
    b = _chart(location='马来西亚', time_basis='true_solar')
    assert b['true_solar_info']['adjustment_minutes'] == 0
    assert b['four_pillars'] == a['four_pillars']
    assert b['true_solar_info']['method'] == a['true_solar_info']['method']


def test_conflicting_civil_basis_with_use_solar_time_raises():
    """显式声明民用时间又同时声明已校正 = 冲突，必须拒绝而不是猜。"""
    with pytest.raises(ValueError):
        _chart(location='马来西亚', use_solar_time=True, time_basis='civil')


def test_invalid_time_basis_raises():
    with pytest.raises(ValueError):
        _chart(location='北京', time_basis='lunar')


# ── 引擎层：口径与校正状态显式化 ───────────────────────────────────────

def test_civil_input_reports_applied_correction():
    info = _chart(location='马来西亚')['true_solar_info']
    assert info['time_basis'] == 'civil'
    assert info['correction'] == 'applied'
    assert info['location_matched'] is True


def test_true_solar_input_reports_skipped_correction():
    info = _chart(location='马来西亚', time_basis='true_solar')['true_solar_info']
    assert info['time_basis'] == 'true_solar'
    assert info['correction'] == 'skipped_already_true_solar'


def test_unknown_location_marks_correction_unavailable():
    """缺地点不能冒充已校正：必须显式 unavailable，且不产生任何校正量。"""
    info = _chart(location='Atlantis')['true_solar_info']
    assert info['time_basis'] == 'civil'
    assert info['correction'] == 'unavailable'
    assert info['location_matched'] is False
    assert info['adjustment_minutes'] == 0
    assert info['day_offset'] == 0


# ── API 层 ──────────────────────────────────────────────────────────────

def _api_client():
    spec = importlib.util.spec_from_file_location('api_server_time_basis', 'api_server.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    from fastapi.testclient import TestClient
    headers = {}
    key = getattr(mod, '_BAZI_API_KEY', '')
    if key:
        headers['Authorization'] = f'Bearer {key}'
    return TestClient(mod.app), headers


def test_api_accepts_time_basis_true_solar():
    client, headers = _api_client()
    r = client.post('/api/chart', json={**BASE, 'location': '马来西亚',
                                       'time_basis': 'true_solar'}, headers=headers)
    assert r.status_code == 200
    info = r.json()['true_solar_info']
    assert info['time_basis'] == 'true_solar'
    assert info['correction'] == 'skipped_already_true_solar'
    assert info['adjustment_minutes'] == 0


def test_api_rejects_conflicting_basis():
    client, headers = _api_client()
    r = client.post('/api/chart', json={**BASE, 'location': '马来西亚',
                                       'use_solar_time': True,
                                       'time_basis': 'civil'}, headers=headers)
    assert r.status_code == 422


def test_api_unknown_location_reports_unavailable():
    client, headers = _api_client()
    r = client.post('/api/chart', json={**BASE, 'location': 'Atlantis'}, headers=headers)
    assert r.status_code == 200
    info = r.json()['true_solar_info']
    assert info['correction'] == 'unavailable'
    assert info['location_matched'] is False


def test_short_alias_requires_exact_match():
    """D11：3 字母以内别名只能整体匹配，不能把任意含 'la' 的字符串当成洛杉矶。"""
    assert bc._find_location_info('LA')[1] == 'international_city'
    assert bc._find_location_info('Atlantis') == (None, None, None)
