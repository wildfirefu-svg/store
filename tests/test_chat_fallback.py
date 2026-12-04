#!/usr/bin/env python3
"""R-50 回归：降级文案只陈述可复算的计数占比。

Codex e506 裁定（2026-11-23）要求验证四类情形：中文键、拼音键、混合别名、
缺统计；另加一条「无凭据 SSE 走到 done 且不产出正式档案」。
"""
import importlib.util
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

spec = importlib.util.spec_from_file_location('api_server', 'api_server.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

from fastapi.testclient import TestClient

import claude_api
import data_store

_API_KEY = getattr(api, '_BAZI_API_KEY', '')
_AUTH_HEADERS = {'Authorization': f'Bearer {_API_KEY}'} if _API_KEY else {}


def _client():
    client = TestClient(api.app)
    return client


def _chart(**wuxing_stats):
    chart = {
        'day_master': {'gan': '壬', 'wuxing': '水'},
        'four_pillars': {},
    }
    if wuxing_stats:
        chart['wuxing_stats'] = wuxing_stats
    return chart


@pytest.fixture(scope='module', autouse=True)
def _isolated_api_db(tmp_path_factory):
    original = data_store.DB_PATH
    db_path = str(tmp_path_factory.mktemp('fallback_db') / 'bazi_data.db')
    data_store.DB_PATH = db_path
    data_store.init_db()
    try:
        yield
    finally:
        data_store.DB_PATH = original


def test_recorded_case_reports_twelve_point_five_percent():
    """记录里的五项计数（金2 木1 水1 火4 土0）：1/8 必须显示 12.5%，不是 0%。"""
    text = api._generate_fallback(_chart(**{'金': 2, '木': 1, '水': 1, '火': 4, '土': 0}))
    assert '12.5%' in text
    assert '水 1 / 五行计数合计 8' in text
    assert '日主所属五行的计数占比' in text
    for word in ('身旺', '身弱', '中和'):
        assert word not in text


def test_pinyin_keys_are_read():
    """拼音键（bazi_calculator 真实产出）必须与中文键同结果。"""
    text = api._generate_fallback(_chart(jin=2, mu=1, shui=1, huo=4, tu=0))
    assert '12.5%' in text
    assert '水 1 / 五行计数合计 8' in text


def test_mixed_aliases_count_each_element_once():
    """中文与拼音同时存在时按中文优先，同一五行不得重复计。"""
    counts, known = api._wuxing_counts(
        {'金': 2, 'jin': 9, '水': 1, 'shui': 7, '木': 1, '火': 4, '土': 0}
    )
    assert known is True
    assert counts == {'金': 2, '木': 1, '水': 1, '火': 4, '土': 0}
    text = api._generate_fallback(_chart(
        金=2, jin=9, 水=1, shui=7, 木=1, 火=4, 土=0,
    ))
    assert '合计 8' in text
    assert '12.5%' in text


def test_missing_stats_says_insufficient():
    text = api._generate_fallback(_chart())
    assert '资料不足' in text
    assert '%' not in text
    for word in ('身旺', '身弱', '中和'):
        assert word not in text


def test_zero_total_says_insufficient():
    text = api._generate_fallback(_chart(**{'金': 0, '木': 0, '水': 0, '火': 0, '土': 0}))
    assert '资料不足' in text
    assert '%' not in text


def test_no_credentials_stream_reaches_done_without_archive(monkeypatch):
    """无模型凭据时 SSE 仍走到 done，且不产生正式档案（全程不出网）。"""
    monkeypatch.setattr(claude_api, 'ANTHROPIC_API_KEY', '')
    monkeypatch.setattr(claude_api, 'DEEPSEEK_API_KEY', '', raising=False)
    client = _client()
    r = client.post('/api/chart', json={
        'year': 1990, 'month': 5, 'day': 17, 'hour': 9, 'gender': 'male',
    }, headers=_AUTH_HEADERS)
    assert r.status_code == 200
    chart_id = r.json()['chart_id']

    with client.stream('GET', '/api/chat/stream', params={
        'chart_id': chart_id, 'message': '看看我的命盘',
    }, headers=_AUTH_HEADERS) as resp:
        assert resp.status_code == 200
        body = ''.join(resp.iter_text())

    events = [line for line in body.splitlines() if line.startswith('data: ')]
    assert events, body
    done = json.loads(events[-1][len('data: '):])
    assert done['archive_id'] is None
    assert 'degraded' in done
    assert data_store.list_chart_archives(chart_id) == []
