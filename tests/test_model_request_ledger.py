#!/usr/bin/env python3
"""P06/S5：外部模型请求账本（崩溃与响应未知必须留痕，半成品不发布）。"""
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

from stub_text import stub_analysis_text

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 'requests.db'))
    api.data_store.init_db()
    return TestClient(api.app)


def _make_chart(client):
    r = client.post('/api/chart', json={
        'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()['chart_id']


def _chat(client, chart_id, message):
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id,
        'message': message,
        'reasoning_mode': 'normal',
        'memory_mode': 'none',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.text


def test_crashed_stream_is_recorded_and_publishes_nothing(client, monkeypatch):
    def crashing_stream(chart, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': '【报告】日主庚金'}
        raise RuntimeError('upstream boom')

    monkeypatch.setattr(api, '_stream_claude', crashing_stream)

    chart_id = _make_chart(client)
    body = _chat(client, chart_id, '请分析我的财运')
    assert '生成中断' in body

    listing = client.get('/api/archives', params={'chart_id': chart_id}, headers=_HEADERS).json()
    assert listing['archives'] == [], '崩溃的半成品不得发布为档案'

    requests = client.get('/api/requests', params={'chart_id': chart_id}, headers=_HEADERS).json()
    assert len(requests['requests']) == 1
    row = requests['requests'][0]
    assert row['status'] == 'failed'
    assert 'RuntimeError' in (row['error'] or '')
    assert row['condition_key'], '请求账本需绑定分析条件身份'
    assert row['finished_at'], '失败的请求也必须写结束时间'


def test_completed_stream_is_recorded_as_succeeded(client, monkeypatch):
    def ok_stream(chart, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', ok_stream)

    chart_id = _make_chart(client)
    _chat(client, chart_id, '请分析我的财运')

    requests = client.get('/api/requests', params={'chart_id': chart_id}, headers=_HEADERS).json()
    assert len(requests['requests']) == 1
    assert requests['requests'][0]['status'] == 'succeeded'

    listing = client.get('/api/archives', params={'chart_id': chart_id}, headers=_HEADERS).json()
    assert len(listing['archives']) == 1
    assert listing['archives'][0]['status'] == 'published'


def test_stale_pending_request_is_recovered_as_unknown(client):
    chart_id = _make_chart(client)
    request_id = api.data_store.start_model_request(chart_id, 'cond-x', 'deepseek', 'deepseek-chat')

    recovered = api.data_store.recover_stale_model_requests(stale_after_seconds=0)
    assert recovered == 1

    rows = api.data_store.list_model_requests(chart_id, status='unknown')
    assert [r['id'] for r in rows] == [request_id]
    assert rows[0]['error'] == 'recovered_after_restart'
    assert rows[0]['finished_at']

    # 幂等：已经收敛的记录不会被再次改写
    assert api.data_store.recover_stale_model_requests(stale_after_seconds=0) == 0


def test_requests_endpoint_filters_and_rejects_unknown_status(client):
    chart_id = _make_chart(client)
    api.data_store.start_model_request(chart_id, 'cond-a', 'deepseek', 'deepseek-chat')
    failed_id = api.data_store.start_model_request(chart_id, 'cond-b', 'deepseek', 'deepseek-chat')
    api.data_store.finish_model_request(failed_id, 'unknown', 'timeout')

    only_unknown = client.get(
        '/api/requests', params={'chart_id': chart_id, 'status': 'unknown'}, headers=_HEADERS
    ).json()['requests']
    assert [r['id'] for r in only_unknown] == [failed_id]

    pending = client.get(
        '/api/requests', params={'chart_id': chart_id, 'status': 'pending'}, headers=_HEADERS
    ).json()['requests']
    assert len(pending) == 1 and pending[0]['status'] == 'pending'

    bad = client.get('/api/requests', params={'status': 'nope'}, headers=_HEADERS)
    assert bad.status_code == 422
