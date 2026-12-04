#!/usr/bin/env python3
"""S1：没有已发布版本时，候选仍必须先校验再发布。

对应 plan §8.2 S1「无正式版时先校验再发布」：
- 首个候选必须走校验；校验不通过 → 不产生 published 档案（只能留 failed 候选）；
- 校验通过 → 直接产生 v1 published 档案（不需要先有旧版才能发布）。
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
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 's1.db'))
    api.data_store.init_db()
    api.chart_cache._cache.clear()
    api._ARCHIVE_INFLIGHT.clear()
    return TestClient(api.app)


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


def _chart(client):
    r = client.post('/api/chart', json={
        'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()['chart_id']


def _stream(client, chart_id):
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': '请分析我的财运',
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert r.status_code == 200
    return [d for n, d in _parse_sse(r.text) if n == 'done'][0]


def _by_status(key, status):
    """按条件身份查该状态的档案（走 data_store，避免直连测试库路径）。"""
    return api.data_store.get_archive_by_condition(key, status=status)


def _contradictory_stream(chart):
    """日主同时被断言身旺与身弱 → 校验层必须 blocking。"""
    def fake_stream(chart_arg, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': '【报告】日主庚金，身旺，用神为水。'}
        yield {'type': 'text_delta', 'text': '又论日主庚金，身弱，喜印比帮扶。'}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}
        return
    return fake_stream


def test_s1_first_candidate_is_validated_before_publish(client, monkeypatch):
    """没有任何已发布版本时，校验失败的候选不得变成 published。"""
    monkeypatch.setattr(api, '_stream_claude', _contradictory_stream(None))
    chart_id = _chart(client)

    done = _stream(client, chart_id)
    assert done.get('archive_id') is None, '校验失败不得对外返回 archive_id'
    key = done.get('condition_key')
    assert key, 'done 事件应带 condition_key 以便定位条件身份'

    assert api.data_store.get_archive_by_condition(key, status='published') is None
    assert _by_status(key, 'published') is None, '不得产生正式版'
    assert _by_status(key, 'failed') is not None, '校验失败须落 failed 候选'


def test_s1_first_valid_candidate_publishes_v1(client, monkeypatch):
    """首个通过校验的候选直接成为 v1 正式版。"""
    def fake_stream(chart_arg, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart_arg)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}
        return

    monkeypatch.setattr(api, '_stream_claude', fake_stream)
    chart_id = _chart(client)

    done = _stream(client, chart_id)
    archive_id = done.get('archive_id')
    assert archive_id, f'通过校验应返回 archive_id：{done}'

    archive = api.data_store.get_archive(archive_id)
    assert archive['status'] == 'published'
    assert int(archive.get('chart_version') or 0) == 1
    assert archive.get('narrative_text')


def test_s1_retry_after_rejection_publishes_once(client, monkeypatch):
    """校验失败后同条件重试成功 → 只留一份 published（无并发重复发布）。"""
    monkeypatch.setattr(api, '_stream_claude', _contradictory_stream(None))
    chart_id = _chart(client)
    first = _stream(client, chart_id)
    assert first.get('archive_id') is None

    def fake_stream(chart_arg, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart_arg)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}
        return

    monkeypatch.setattr(api, '_stream_claude', fake_stream)
    second = _stream(client, chart_id)
    assert second.get('archive_id'), '重试通过后应发布'

    key = second.get('condition_key')
    published = api.data_store.get_archive_by_condition(key, status='published')
    assert published and published['id'] == second['archive_id']
