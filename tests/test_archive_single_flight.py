#!/usr/bin/env python3
"""P06 / S4：同条件并发只发布一份档案，且各请求得到同一版本。

契约 docs/superpowers/specs/2026-10-21-analysis-archive-revision-contract.md：
「数据库保证同条件至多一个正式发布版本；正常并发合并生成。」
"""
import importlib.util
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

spec = importlib.util.spec_from_file_location('api_server', 'api_server.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

from fastapi.testclient import TestClient

from stub_text import stub_analysis_text

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}
_MESSAGE = '请分析我的财运'


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 'single_flight.db'))
    api.data_store.init_db()
    return TestClient(api.app)


def _parse_done(text):
    for block in text.split('\n\n'):
        if 'event: done' in block:
            for line in block.splitlines():
                if line.startswith('data:'):
                    return json.loads(line[len('data:'):].strip())
    raise AssertionError('no done event in SSE response')


def _make_chart(client):
    r = client.post('/api/chart', json={
        'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()['chart_id']


def _stub_model(delay=0.05):
    calls = []
    guard = threading.Lock()

    def fake_stream(chart, msg, system_prompt=None):
        with guard:
            calls.append(msg)
        time.sleep(delay)
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    return calls, fake_stream


def test_concurrent_same_condition_publishes_once(client, monkeypatch):
    calls, fake_stream = _stub_model()
    monkeypatch.setattr(api, '_stream_claude', fake_stream)
    chart_id = _make_chart(client)

    def worker():
        local = TestClient(api.app)
        r = local.get('/api/chat/stream', params={
            'chart_id': chart_id,
            'message': _MESSAGE,
            'reasoning_mode': 'normal',
            'memory_mode': 'none',
        }, headers=_HEADERS)
        assert r.status_code == 200, r.text
        return _parse_done(r.text)

    with ThreadPoolExecutor(max_workers=6) as pool:
        dones = [f.result() for f in [pool.submit(worker) for _ in range(6)]]

    archive_ids = {d['archive_id'] for d in dones}
    assert len(archive_ids) == 1, f'并发应得到同一版本: {archive_ids}'
    assert all(d['archive_id'] for d in dones)

    published = api.data_store.list_chart_archives(chart_id, status='published')
    assert len(published) == 1, f'同条件只能有一个正式发布版本: {len(published)}'
    assert published[0]['id'] in archive_ids
    assert len(calls) == 1, f'同条件并发应合并生成，实际模型调用 {len(calls)} 次'


def test_publish_race_falls_back_to_published_version(client, monkeypatch):
    """竞态兜底：预检查未命中、生成期间别人已发布时，不得产生第二份发布。"""
    calls, fake_stream = _stub_model(delay=0)
    monkeypatch.setattr(api, '_stream_claude', fake_stream)
    chart_id = _make_chart(client)

    first = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': _MESSAGE,
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    first_done = _parse_done(first.text)
    assert first_done['archive_id']

    real_lookup = api.data_store.get_archive_by_condition
    state = {'pre_checked': False}

    def flaky_lookup(condition_key, status=None):
        if status == 'published' and not state['pre_checked']:
            state['pre_checked'] = True
            return None   # 模拟预检查未命中
        return real_lookup(condition_key, status=status)

    monkeypatch.setattr(api.data_store, 'get_archive_by_condition', flaky_lookup)

    second = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': _MESSAGE,
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    second_done = _parse_done(second.text)

    assert second_done['reused'] is False
    assert second_done['archive_id'] == first_done['archive_id'], \
        '竞态失败方必须回落到已发布版本，而不是另发一份'
    published = api.data_store.list_chart_archives(chart_id, status='published')
    assert len(published) == 1
