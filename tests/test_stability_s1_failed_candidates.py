#!/usr/bin/env python3
"""S1 残余：校验失败的候选如何留存（现状固化 + R-17 量化）。

现状（2026-10-31 实测）：同一条件每次生成失败都写一条 status='failed' 的候选行，
**按尝试次数线性累加**、不做去重也不设保留上限。本用例把这一现状钉住，
避免将来悄悄改变留存策略；清理策略本身未定，见 residue R-17。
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

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}
_BAD = '日主庚金，身旺；又论日主庚金，身弱。'


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 's1failed.db'))
    api.data_store.init_db()
    api.chart_cache._cache.clear()
    api._ARCHIVE_INFLIGHT.clear()
    return TestClient(api.app)


def _parse_sse(text):
    out = []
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
        if name:
            out.append((name, data))
    return out


def _bad_stream():
    def fake(chart, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': _BAD}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}
        return
    return fake


def test_s1_failed_candidates_persist_per_attempt(monkeypatch, client):
    monkeypatch.setattr(api, '_stream_claude', _bad_stream())
    chart_id = client.post('/api/chart', json={
        'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male',
    }, headers=_HEADERS).json()['chart_id']

    keys = set()
    for _ in range(3):
        r = client.get('/api/chat/stream', params={
            'chart_id': chart_id, 'message': '请分析我的财运',
            'reasoning_mode': 'normal', 'memory_mode': 'none',
        }, headers=_HEADERS)
        done = [d for n, d in _parse_sse(r.text) if n == 'done'][0]
        assert done.get('archive_id') is None          # 失败不返回档号
        keys.add(done.get('condition_key'))
    assert len(keys) == 1                              # 条件身份相同

    key = keys.pop()
    # 注意：get_archive_by_condition 只返回**最新一条**，要数全部必须用 list_chart_archives
    failed = [r for r in api.data_store.list_chart_archives(chart_id, 'failed')
              if r['condition_key'] == key]
    published = api.data_store.get_archive_by_condition(key, 'published')
    assert published is None                           # 从未发布
    # 现状：每次尝试各留一条 failed 行（线性累加，见 R-17 未定策略）
    assert len(failed) == 3, f'现状应为每次尝试一条 failed 行，实际 {len(failed)}'
    assert len({row['id'] for row in failed}) == 3
    for row in failed:
        assert row['status'] == 'failed'
        assert row['narrative_text'].strip(), '失败候选仍保留被拒正文用于追溯'
