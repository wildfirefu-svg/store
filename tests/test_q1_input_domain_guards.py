#!/usr/bin/env python3
"""Q1 输入域与未定性处理：未知时辰 / 超界年份 / 非法日期在交付面上的实际行为。

Q1 判据原文（goal §8.1）：「未知时辰、超界年份等边界输入不得静默生成正式盘；
未定性必须在结果里可区分」。本文件只断言**已实现的行为**，不改产品代码：

- API（`POST /api/chart`）有完整输入域守卫：年份 1900–2100、真实日历日期、
  0–23 时、`hour_unknown=True` 时拒绝并指向候选接口。
- `POST /api/chart/candidates` 覆盖当日 13 个时辰窗口，且不落库。
- MCP `bazi_paipan` 自 e275（T9 裁定 A）起与 API 统一 1900–2100 硬拒绝：越界抛
  `ValueError`（`code='out_of_domain'`）且不进入计算器，非法日期/时分同样 fail-closed。
  原「MCP 无同等守卫、用 strict xfail 钉住」的表述随实现失效，于 e364 更正。
"""
from __future__ import annotations

import importlib.util
import json
import os
import sqlite3
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

spec = importlib.util.spec_from_file_location('api_server', 'api_server.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

from fastapi.testclient import TestClient

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}
_BIRTH = dict(year=1993, month=7, day=15, hour=14, minute=0, gender='male', location='Beijing')


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 'domain.db'))
    api.data_store.init_db()
    api.chart_cache._cache.clear()
    api._ARCHIVE_INFLIGHT.clear()
    return TestClient(api.app)


def _chart_count():
    with sqlite3.connect(api.data_store.DB_PATH) as conn:
        return conn.execute('SELECT COUNT(*) FROM charts').fetchone()[0]


def test_api_rejects_year_outside_supported_domain(client):
    """年份超出 1900–2100 必须 422，且不写库。"""
    for year in (1800, 1899, 2101, 2200):
        r = client.post('/api/chart', json={**_BIRTH, 'year': year}, headers=_HEADERS)
        assert r.status_code == 422, (year, r.status_code, r.text[:200])
    assert _chart_count() == 0


def test_api_rejects_impossible_calendar_date_and_hour(client):
    """不存在的日期、越界月/日/时必须 422，不得静默修正。"""
    bad = [
        {'year': 2001, 'month': 2, 'day': 30},
        {'year': 1993, 'month': 13, 'day': 1},
        {'year': 1993, 'month': 7, 'day': 32},
        {'year': 1993, 'month': 7, 'day': 15, 'hour': 24},
        {'year': 1993, 'month': 7, 'day': 15, 'minute': 60},
    ]
    for patch in bad:
        r = client.post('/api/chart', json={**_BIRTH, **patch}, headers=_HEADERS)
        assert r.status_code == 422, (patch, r.status_code, r.text[:200])
    assert _chart_count() == 0


def test_api_hour_unknown_refuses_formal_chart_and_points_to_candidates(client):
    """时辰未知不得生成正式盘：422 + 可机读错误码 + 指向候选接口，且不落库。"""
    r = client.post('/api/chart', json={**_BIRTH, 'hour_unknown': True}, headers=_HEADERS)
    assert r.status_code == 422
    detail = r.json()['detail']
    assert detail['code'] == 'hour_unknown'
    assert '/api/chart/candidates' in detail['message']
    assert _chart_count() == 0


def test_candidates_cover_thirteen_windows_and_persist_nothing(client):
    """候选接口给出 13 个时辰窗口与未定性声明，且不产生正式盘。"""
    r = client.post('/api/chart/candidates', json={**_BIRTH, 'hour_unknown': True}, headers=_HEADERS)
    assert r.status_code == 200
    body = r.json()
    assert body['count'] == 13
    assert len(body['candidates']) == 13
    assert '13' in body['uncertainty'] and 'hour_unknown' in body['uncertainty']
    assert '未选定' in body['note']
    assert _chart_count() == 0


def _mcp_module():
    try:
        spec = importlib.util.spec_from_file_location('mcp_server', 'mcp_server.py')
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except (ModuleNotFoundError, ImportError):
        return None


def test_mcp_paipan_rejects_out_of_domain_year(monkeypatch):
    """T9 裁定 A：MCP 与 API 统一 1900–2100 硬拒绝，且越界不得进入计算。"""
    mod = _mcp_module()
    if mod is None:
        pytest.skip("'mcp' package not installed")

    calls = []
    real_compute = mod.compute_chart

    def spy_compute(*args, **kwargs):
        calls.append(args[:3])
        return real_compute(*args, **kwargs)

    monkeypatch.setattr(mod, 'compute_chart', spy_compute)

    for year in (1800, 1899, 2101, 2200):
        with pytest.raises(ValueError) as exc:
            mod.bazi_paipan(year, 6, 15)
        body = json.loads(str(exc.value))
        assert body['code'] == 'out_of_domain'
        assert '1900' in body['message'] and '2100' in body['message']
        assert {'field': 'year', 'value': year, 'min': 1900, 'max': 2100} in body['problems']
        assert all(1900 <= c[0] <= 2100 for c in calls), '越界不得调用计算器'

    # 域内仍可正常出盘（1899/2101 只是缓冲，不是支持域）
    payload = json.loads(mod.bazi_paipan(1900, 6, 15))
    assert payload['birth_info']['year'] == 1900
    assert calls, '域内必须真正计算'


def test_mcp_paipan_rejects_impossible_date_and_clock(monkeypatch):
    """T9：无效日期/时分在 MCP 入口同样 fail-closed。"""
    mod = _mcp_module()
    if mod is None:
        pytest.skip("'mcp' package not installed")
    cases = [
        (2001, 2, 30, 0, 0, 'invalid_calendar_date'),
        (2001, 13, 1, 0, 0, None),
        (2001, 1, 32, 0, 0, None),
        (2001, 1, 1, 24, 0, None),
        (2001, 1, 1, 0, 60, None),
    ]
    for year, month, day, hour, minute, reason in cases:
        with pytest.raises(ValueError) as exc:
            mod.bazi_paipan(year, month, day, hour=hour, minute=minute)
        body = json.loads(str(exc.value))
        assert body['code'] == 'out_of_domain'
        if reason:
            assert any(p.get('reason') == reason for p in body['problems'])
