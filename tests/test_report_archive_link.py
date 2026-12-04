#!/usr/bin/env python3
"""P06：页面报告页与聊天发布档案同源（reports 行绑定 archive_id）。"""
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
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 'report_link.db'))
    api.data_store.init_db()
    return TestClient(api.app)


def _make_chart(client, year=1993, month=7, day=15, hour=14):
    r = client.post('/api/chart', json={
        'year': year, 'month': month, 'day': day, 'hour': hour, 'gender': 'male',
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
    return _parse_sse(r.text)


def _stub_stream():
    def fake_stream(chart, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}
        return
    return fake_stream


def test_chat_publish_binds_report_tab_to_archive(client, monkeypatch):
    monkeypatch.setattr(api, '_stream_claude', _stub_stream())
    chart_id = _make_chart(client)
    _chat(client, chart_id, '请分析我的财运')
    done = [d for n, d in _chat(client, chart_id, '请分析我的财运') if n == 'done'][0]
    assert done['archive_id']

    links = client.get(f'/api/charts/{chart_id}/reports/archives', headers=_HEADERS).json()
    assert links, '发布后报告页应当出现档案链接'
    matched = [v for v in links.values() if v['archive_id'] == done['archive_id']]
    assert matched, f'报告页未绑定已发布档案: {links}'
    assert matched[0]['content'].startswith('核心判断：')

    tab = [k for k, v in links.items() if v['archive_id'] == done['archive_id']][0]
    assert client.get(f'/api/charts/{chart_id}/reports', headers=_HEADERS).json()[tab] == matched[0]['content']


def test_manual_report_save_accepts_archive_id(client, monkeypatch):
    monkeypatch.setattr(api, '_stream_claude', _stub_stream())
    chart_id = _make_chart(client)
    _chat(client, chart_id, '请分析我的财运')
    done = [d for n, d in _chat(client, chart_id, '请分析我的财运') if n == 'done'][0]

    r = client.post('/api/charts/reports/save', json={
        'chart_id': chart_id, 'tab_id': 'overview',
        'content': '手工编辑内容', 'archive_id': done['archive_id'],
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text

    links = client.get(f'/api/charts/{chart_id}/reports/archives', headers=_HEADERS).json()
    assert links['overview'] == {'content': '手工编辑内容', 'archive_id': done['archive_id']}


def test_analyze_renders_published_archive(client, monkeypatch):
    monkeypatch.setattr(api, '_stream_claude', _stub_stream())
    chart_id = _make_chart(client)
    _chat(client, chart_id, '请分析我的财运')
    done = [d for n, d in _chat(client, chart_id, '请分析我的财运') if n == 'done'][0]

    r = client.post('/api/analyze', json={
        'chart_id': chart_id, 'mode': 1, 'archive_id': done['archive_id'],
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body['archive_id'] == done['archive_id']
    assert body['condition_key'] == done['condition_key']
    assert body['report']


def test_analyze_unknown_archive_returns_404(client, monkeypatch):
    monkeypatch.setattr(api, '_stream_claude', _stub_stream())
    chart_id = _make_chart(client)
    r = client.post('/api/analyze', json={
        'chart_id': chart_id, 'mode': 1, 'archive_id': 'arch_missing',
    }, headers=_HEADERS)
    assert r.status_code == 404


def test_analyze_archive_of_other_chart_returns_409(client, monkeypatch):
    monkeypatch.setattr(api, '_stream_claude', _stub_stream())
    chart_a = _make_chart(client)
    _chat(client, chart_a, '请分析我的财运')
    done = [d for n, d in _chat(client, chart_a, '请分析我的财运') if n == 'done'][0]
    chart_b = _make_chart(client, year=1988, month=2, day=20, hour=10)
    r = client.post('/api/analyze', json={
        'chart_id': chart_b, 'mode': 1, 'archive_id': done['archive_id'],
    }, headers=_HEADERS)
    assert r.status_code == 409
