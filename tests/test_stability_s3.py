#!/usr/bin/env python3
"""S3：跨会话（多日）复用边界。

plan §8.2 S3 要求「跨会话多日复用」有据。e23/e139 已覆盖同会话、重启后复用；
这里把档案时间推到 5 天前，并换一个「新进程」（新 TestClient + 重新 init_db）
再请求同一条件，断言仍然复用同一档案、零新增模型调用，且工具与档案读取都不受影响。
"""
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

from stub_text import stub_analysis_text

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}
_AGED = '2026-10-26 08:00:00'


@pytest.fixture()
def db_path(tmp_path, monkeypatch):
    path = str(tmp_path / 's3.db')
    monkeypatch.setattr(api.data_store, 'DB_PATH', path)
    api.data_store.init_db()
    api.chart_cache._cache.clear()
    api._ARCHIVE_INFLIGHT.clear()
    return path


def _client():
    return TestClient(api.app)


def _chart(client, monkeypatch):
    calls = {'n': 0}

    def fake_stream(chart_arg, msg, system_prompt=None):
        calls['n'] += 1
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart_arg)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', fake_stream)
    r = client.post('/api/chart', json={
        'year': 1987, 'month': 3, 'day': 21, 'hour': 6, 'gender': 'female',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()['chart_id'], calls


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


def _age(db_path, archive_id, stamp=_AGED):
    conn = sqlite3.connect(db_path)
    try:
        conn.execute('UPDATE analysis_archives SET created_at=? WHERE id=?', (stamp, archive_id))
        conn.commit()
    finally:
        conn.close()


def test_s3_aged_archive_is_reused_after_restart_without_new_calls(db_path, monkeypatch):
    client = _client()
    chart_id, calls = _chart(client, monkeypatch)
    first = _chat(client, chart_id, '请分析我的事业')
    assert calls['n'] == 1 and first['archive_id']
    _age(db_path, first['archive_id'], '2026-10-21 09:15:00')

    # 新进程：重新初始化数据层与缓存，仍指向同一个库文件
    api.data_store.init_db()
    api.chart_cache._cache.clear()
    api._ARCHIVE_INFLIGHT.clear()
    client2 = _client()

    second = _chat(client2, chart_id, '请分析我的事业')
    assert calls['n'] == 1, '跨多日后同条件必须复用，不得新增模型调用'
    assert second['archive_id'] == first['archive_id']

    aged = api.data_store.get_archive(first['archive_id'])
    assert aged['created_at'].startswith('2026-10-21'), '档案时间应保持 5 天前（不被复用刷写）'


def test_s3_aged_archive_content_and_tools_stay_available(db_path, monkeypatch):
    client = _client()
    chart_id, calls = _chart(client, monkeypatch)
    first = _chat(client, chart_id, '请分析我的健康')
    _age(db_path, first['archive_id'], '2026-10-20 07:30:00')

    api.data_store.init_db()
    api.chart_cache._cache.clear()
    client2 = _client()

    detail = client2.get(f"/api/archives/{first['archive_id']}", headers=_HEADERS)
    assert detail.status_code == 200
    body = detail.json()
    text = body.get('narrative_text') or body.get('text') or ''
    assert text.strip(), '多日后档案正文仍应可取回'

    zeri = client2.post('/api/tools/zeri', json={'chart_id': chart_id, 'purpose': '出行'}, headers=_HEADERS)
    assert zeri.status_code == 200, zeri.text
    assert calls['n'] == 1, '工具与档案读取不得触发模型调用'
