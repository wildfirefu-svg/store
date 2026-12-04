#!/usr/bin/env python3
"""P10：故障矩阵——上游错误/异常/畸形输出/非法请求均不得发布半成品。"""
import importlib.util
import json
import os
import sys

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

spec = importlib.util.spec_from_file_location('api_server', 'api_server.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

from stub_text import stub_analysis_text

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}


def _parse_sse(text):
    events = []
    for block in text.split('\n\n'):
        if not block.strip():
            continue
        name = data = None
        for line in block.splitlines():
            if line.startswith('event:'):
                name = line[len('event:'):].strip()
            elif line.startswith('data:'):
                raw = line[len('data:'):].strip()
                try:
                    data = json.loads(raw)
                except json.JSONDecodeError:
                    data = raw
        if name:
            events.append((name, data))
    return events


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 'fault.db'))
    api.data_store.init_db()
    return TestClient(api.app)


def _make_chart(client):
    r = client.post('/api/chart', json={
        'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()['chart_id']


def _chat(client, chart_id, message='请分析我的财运'):
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': message,
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return _parse_sse(r.text)


def _done(events):
    return [d for n, d in events if n == 'done'][0]


def test_upstream_error_event_records_failed_and_publishes_nothing(client, monkeypatch):
    calls = []

    def fake_stream(chart, msg, system_prompt=None):
        calls.append(msg)
        yield {'type': 'text_delta', 'text': '正在分析…'}
        yield {'type': 'error', 'text': 'upstream timeout after 30s'}
        return

    monkeypatch.setattr(api, '_stream_claude', fake_stream)
    chart_id = _make_chart(client)
    events = _chat(client, chart_id)

    assert len(calls) == 1
    done = _done(events)
    assert done['archive_id'] is None, '上游错误不得发布档案'
    replies = [d['text'] for n, d in events if n == 'reply']
    assert any('⚠️' in r for r in replies)

    requests = api.data_store.list_model_requests(chart_id=chart_id, limit=5)
    assert requests and requests[0]['status'] == 'failed'
    assert 'timeout' in (requests[0]['error'] or '')


def test_upstream_exception_is_contained_not_500(client, monkeypatch):
    def fake_stream(chart, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': '开头…'}
        raise TimeoutError('upstream timed out')

    monkeypatch.setattr(api, '_stream_claude', fake_stream)
    chart_id = _make_chart(client)
    events = _chat(client, chart_id)

    done = _done(events)
    assert done['archive_id'] is None
    requests = api.data_store.list_model_requests(chart_id=chart_id, limit=5)
    assert requests[0]['status'] == 'failed'
    assert 'TimeoutError' in (requests[0]['error'] or '')


def test_malformed_output_rejected_by_validator(client, monkeypatch):
    def fake_stream(chart, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': '身弱。'}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', fake_stream)
    chart_id = _make_chart(client)
    events = _chat(client, chart_id)

    done = _done(events)
    assert done['archive_id'] is None, '校验不通过的候选不得发布'

    requests = api.data_store.list_model_requests(chart_id=chart_id, limit=5)
    assert requests[0]['status'] == 'succeeded', '上游调用本身成功，状态不应记为失败'

    rows = api.data_store.list_chart_archives(chart_id, status='published')
    assert rows == []


def test_invalid_chart_request_never_calls_model(client, monkeypatch):
    calls = []

    def fake_stream(chart, msg, system_prompt=None):
        calls.append(msg)
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', fake_stream)

    bad = client.post('/api/chart', json={
        'year': 1993, 'month': 13, 'day': 1, 'hour': 14, 'gender': 'male',
    }, headers=_HEADERS)
    assert bad.status_code == 422

    bad2 = client.get('/api/chat/stream', params={
        'chart_id': 'not-exist', 'message': 'hi',
    }, headers=_HEADERS)
    assert bad2.status_code == 200
    events = _parse_sse(bad2.text)
    replies = [d['text'] for n, d in events if n == 'reply']
    assert any('请先提供出生信息' in r for r in replies), '未知命盘应给出可恢复提示而非崩溃'
    assert calls == []


def test_client_disconnect_releases_single_flight(client, monkeypatch):
    """客户端中途断开：单飞登记必须释放，否则同条件下一次请求空等 120s。"""
    import time

    def slow_stream(chart, msg, system_prompt=None):
        for i in range(30):
            yield {'type': 'text_delta', 'text': f'第{i}段…'}
            time.sleep(0.2)

    monkeypatch.setattr(api, '_stream_claude', slow_stream)
    chart_id = _make_chart(client)

    params = {'chart_id': chart_id, 'message': '断开测试', 'reasoning_mode': 'normal',
              'memory_mode': 'none', 'report_tab': 'overview'}
    with client.stream('GET', '/api/chat/stream', params=params, headers=_HEADERS) as resp:
        assert resp.status_code == 200
        # 只读到第一段就退出，触发服务端写失败/取消路径
        for _ in resp.iter_lines():
            break

    time.sleep(0.2)
    started = time.monotonic()
    second = client.get('/api/chat/stream', params=params, headers=_HEADERS)
    elapsed = time.monotonic() - started
    assert second.status_code == 200
    assert elapsed < 10, f'单飞未被释放，第二次请求等待了 {elapsed:.1f}s'


def test_restore_rejects_corrupted_database(client, tmp_path):
    """损坏的备份文件必须拒收，且原库不受影响。"""
    chart_id = _make_chart(client)
    broken = tmp_path / 'broken.db'
    broken.write_bytes(b'this is not a sqlite database at all')

    r = client.post('/api/admin/restore', json={'path': str(broken)}, headers=_HEADERS)
    assert r.status_code == 400, r.text
    assert 'not a database' in r.text.lower() or 'integrity' in r.text.lower()

    # 原库仍可用
    got = client.get(f'/api/charts/{chart_id}', headers=_HEADERS)
    if got.status_code == 405:
        got = client.post('/api/chart', json={
            'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male',
        }, headers=_HEADERS)
    assert got.status_code == 200
