#!/usr/bin/env python3
"""P04：同条件复用已发布档案（聊天入口不重复调用模型）。"""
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
        name = None
        data = None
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
    # data_store 是进程内共享模块：用 monkeypatch 保证测试结束后恢复真实 DB 路径
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 'archive.db'))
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
    return _parse_sse(r.text)


def _stub_model():
    calls = []

    def fake_stream(chart, msg, system_prompt=None):
        calls.append(msg)
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}
        return

    return calls, fake_stream


def test_same_condition_reuses_published_archive(client, monkeypatch):
    calls, fake_stream = _stub_model()
    monkeypatch.setattr(api, '_stream_claude', fake_stream)

    chart_id = _make_chart(client)
    first = _chat(client, chart_id, '请分析我的财运')
    done1 = [d for n, d in first if n == 'done'][0]
    assert done1['reused'] is False
    assert done1['archive_id']
    assert len(calls) == 1

    again = _chat(client, chart_id, '  请分析我的  发财 ')
    done2 = [d for n, d in again if n == 'done'][0]
    assert done2['reused'] is True
    assert done2['archive_id'] == done1['archive_id']
    assert len(calls) == 1, '同义问法不得再次调用模型'
    assert done2['condition_key'] == done1['condition_key']

    reply1 = [d['text'] for n, d in first if n == 'reply'][-1]
    reply2 = [d['text'] for n, d in again if n == 'reply'][-1]
    assert reply1 == reply2


def test_different_question_creates_new_archive(client, monkeypatch):
    calls, fake_stream = _stub_model()
    monkeypatch.setattr(api, '_stream_claude', fake_stream)

    chart_id = _make_chart(client)
    _chat(client, chart_id, '请分析我的财运')
    second = _chat(client, chart_id, '请分析我的健康')
    done = [d for n, d in second if n == 'done'][0]
    assert done['reused'] is False
    assert len(calls) == 2

    listing = client.get('/api/archives', params={'chart_id': chart_id}, headers=_HEADERS).json()
    assert len(listing['archives']) == 2
    for archive in listing['archives']:
        assert archive['status'] == 'published'
        assert archive['evidence_json']
        assert archive['structured_json']


def test_reuse_survives_cache_clear(client, monkeypatch):
    calls, fake_stream = _stub_model()
    monkeypatch.setattr(api, '_stream_claude', fake_stream)

    chart_id = _make_chart(client)
    _chat(client, chart_id, '请分析我的财运')
    assert len(calls) == 1

    # 模拟重启：内存图表缓存清空，档案仍在 SQLite
    api.chart_cache._cache.clear()
    again = _chat(client, chart_id, '请分析我的财运')
    done = [d for n, d in again if n == 'done'][0]
    assert done['reused'] is True
    assert len(calls) == 1


def test_losing_candidate_marked_superseded(client):
    """并发发布落败：候选收敛为 superseded 并记录胜者，不留无主 validated 行（R-P06-6）。"""
    chart_id = _make_chart(client)
    ds = api.data_store
    key = 'race-condition-key'
    conclusions = {
        'local_analysis': {'pattern': '正官格'},
        'judgments': [{'text': '身旺用财', 'evidence': ['月令得令']}],
        'wangshuai': '身旺',
        'pattern': '正官格',
    }
    text = (
        '核心判断：正官格，身旺，用财。依据：月令得令、得地得势支撑上述解释。'
        '反证据：日支官星与格局存在一定约束。以上为解释性说明，不改变基础判断。'
    )
    winner = api._publish_archive(chart_id, key, {}, 'chat', conclusions, text)
    with pytest.raises(ds.ArchiveConflictError):
        api._publish_archive(chart_id, key, {}, 'chat', conclusions, text + '（并发落败副本）')

    loser = ds.get_archive_by_condition(key, status='superseded')
    assert loser and loser['id'] != winner['id']
    events = ds.list_archive_events(loser['id'])
    assert ('validated', 'superseded') in [(e['from_status'], e['to_status']) for e in events]
    assert any(f'superseded_by:{winner["id"]}' in (e['reason'] or '') for e in events)


def test_archive_records_state_history(client, monkeypatch):
    _, fake_stream = _stub_model()
    monkeypatch.setattr(api, '_stream_claude', fake_stream)

    chart_id = _make_chart(client)
    first = _chat(client, chart_id, '请分析我的财运')
    archive_id = [d for n, d in first if n == 'done'][0]['archive_id']

    events = api.data_store.list_archive_events(archive_id)
    transitions = [(e['from_status'], e['to_status']) for e in events]
    assert transitions == [
        (None, 'candidate'),
        ('candidate', 'validated'),
        ('validated', 'published'),
    ]
