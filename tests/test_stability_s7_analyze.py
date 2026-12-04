#!/usr/bin/env python3
"""S7 残余：AI 报告渲染（/api/analyze）与对话复用交错时的稳定性。

plan §8.2 S7 要求「全组合交错」。e183 已覆盖建盘/工具/对话/导出交错；
这里补 report 渲染（/api/analyze，本地渲染、不调模型）这条组合，断言：
- 以 archive_id 渲染报告不改变已发布档案行，也不新增模型调用；
- 渲染与对话交错后，同条件对话仍复用原档案。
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

from stub_text import stub_analysis_text

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}


@pytest.fixture()
def db_path(tmp_path, monkeypatch):
    path = str(tmp_path / 's7a.db')
    monkeypatch.setattr(api.data_store, 'DB_PATH', path)
    api.data_store.init_db()
    api.chart_cache._cache.clear()
    api._ARCHIVE_INFLIGHT.clear()
    return path


def _client(monkeypatch):
    calls = {'n': 0}

    def fake_stream(chart_arg, msg, system_prompt=None):
        calls['n'] += 1
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart_arg)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', fake_stream)
    return TestClient(api.app), calls


def _chart(client):
    r = client.post('/api/chart', json={
        'year': 1987, 'month': 3, 'day': 21, 'hour': 6, 'gender': 'female',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()['chart_id']


def _parse_done(text):
    for block in text.split('\n\n'):
        if not block.strip():
            continue
        name = data = None
        for line in block.splitlines():
            if line.startswith('event:'):
                name = line[len('event:'):].strip()
            elif line.startswith('data:'):
                try:
                    data = json.loads(line[len('data:'):].strip())
                except json.JSONDecodeError:
                    data = None
        if name == 'done':
            return data
    raise AssertionError('no done event')


def _chat(client, chart_id, message):
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': message,
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert r.status_code == 200
    return _parse_done(r.text)


def test_s7_analyze_renders_from_archive_without_mutating_it(db_path, monkeypatch):
    client, calls = _client(monkeypatch)
    chart_id = _chart(client)
    done = _chat(client, chart_id, '请分析我的事业')
    assert calls['n'] == 1 and done['archive_id']

    before = api.data_store.get_archive(done['archive_id'])
    r = client.post('/api/analyze', json={
        'chart_id': chart_id, 'archive_id': done['archive_id'], 'mode': 1,
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body.get('report', '').strip(), '报告内容不应为空'
    assert body.get('archive_id') == done['archive_id']
    assert calls['n'] == 1, '报告渲染不得调用模型'

    after = api.data_store.get_archive(done['archive_id'])
    assert after == before, '渲染报告不得改动已发布档案'


def test_s7_analyze_interleaves_with_chat_reuse(db_path, monkeypatch):
    client, calls = _client(monkeypatch)
    chart_id = _chart(client)
    first = _chat(client, chart_id, '请分析我的婚姻')
    client.post('/api/analyze', json={
        'chart_id': chart_id, 'archive_id': first['archive_id'], 'mode': 1,
    }, headers=_HEADERS)

    second = _chat(client, chart_id, '请分析我的婚姻')
    assert calls['n'] == 1, '渲染报告后同条件对话仍须复用，不得新增调用'
    assert second['archive_id'] == first['archive_id']

    archives = api.data_store.get_archive_by_condition(
        api.data_store.get_archive(first['archive_id'])['condition_key'], status='published')
    assert archives and archives['id'] == first['archive_id'], '不得因渲染产生新档案版本'
