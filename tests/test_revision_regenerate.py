#!/usr/bin/env python3
"""R-P06-7：修订重生成走既有模型流式链路（SSE）+ 请求账本 + 前端确认入口的后端面。"""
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
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 'revision_regen.db'))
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


def _stub():
    def fake_stream(chart, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}
        return
    return fake_stream


def _setup_published(client):
    r = client.post('/api/chart', json={
        'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    chart_id = r.json()['chart_id']
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': '请分析我的财运',
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert r.status_code == 200
    done = [d for n, d in _parse_sse(r.text) if n == 'done'][0]
    assert done['archive_id']
    return chart_id, done['archive_id']


def _add_fact(client, chart_id):
    r = client.post(f'/api/charts/{chart_id}/facts', json={
        'fact_type': 'career', 'fact_key': 'job_change_2026', 'fact_value': '2026 年换工作',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()['fact']['id']


def _propose(client, archive_id, fact_id, reason='补充 2026 换工作事实'):
    r = client.post(f'/api/archives/{archive_id}/revisions', json={
        'reason': reason, 'fact_ids': [fact_id],
    }, headers=_HEADERS)
    assert r.status_code in (200, 201), r.text
    return r.json()['revision']['id']


def _regenerate(client, archive_id, revision_id):
    return client.get(
        f'/api/archives/{archive_id}/revisions/{revision_id}/regenerate/stream',
        headers=_HEADERS)


def test_revision_regenerate_stream_publishes_new_archive(client, monkeypatch):
    monkeypatch.setattr(api, '_stream_claude', _stub())
    chart_id, base_id = _setup_published(client)
    base_narrative = client.get(f'/api/archives/{base_id}', headers=_HEADERS).json()['narrative_text']
    fact_id = _add_fact(client, chart_id)
    revision_id = _propose(client, base_id, fact_id)

    r = _regenerate(client, base_id, revision_id)
    assert r.status_code == 200, r.text
    events = _parse_sse(r.text)
    done = [d for n, d in events if n == 'done']
    assert done, r.text
    new_id = done[0].get('archive_id')
    assert new_id and new_id != base_id

    new_archive = client.get(f'/api/archives/{new_id}', headers=_HEADERS).json()
    assert new_archive['status'] == 'published'
    old = client.get(f'/api/archives/{base_id}', headers=_HEADERS).json()
    assert old['status'] == 'superseded'
    assert old['narrative_text'] == base_narrative, '旧版正文不得被改写'

    revision = client.get(f'/api/archives/{base_id}/revisions', headers=_HEADERS).json()['revisions'][0]
    assert revision['status'] == 'published'
    assert revision['new_archive_id'] == new_id

    # 请求账本：本次重生成计入且成功
    reqs = api.data_store.list_model_requests(chart_id, None, 100)
    regen_reqs = [q for q in reqs if q.get('condition_key') == new_archive.get('condition_key')]
    assert regen_reqs, '修订重生成必须计入请求账本'
    assert regen_reqs[-1]['status'] == 'succeeded'


def test_revision_regenerate_upstream_failure_keeps_proposed(client, monkeypatch):
    monkeypatch.setattr(api, '_stream_claude', _stub())
    chart_id, base_id = _setup_published(client)

    def failing_stream(chart, msg, system_prompt=None):
        yield {'type': 'error', 'text': 'upstream_boom'}
        return
    monkeypatch.setattr(api, '_stream_claude', failing_stream)
    fact_id = _add_fact(client, chart_id)
    revision_id = _propose(client, base_id, fact_id)

    r = _regenerate(client, base_id, revision_id)
    assert r.status_code == 200, r.text
    events = _parse_sse(r.text)
    done = [d for n, d in events if n == 'done']
    assert done and not done[0].get('archive_id')

    old = client.get(f'/api/archives/{base_id}', headers=_HEADERS).json()
    assert old['status'] == 'published'
    revision = client.get(f'/api/archives/{base_id}/revisions', headers=_HEADERS).json()['revisions'][0]
    assert revision['status'] == 'proposed'

    reqs = api.data_store.list_model_requests(chart_id, None, 100)
    assert reqs, '失败也要留账'
    # 账本按新→旧排列：重生成请求必须落 failed（按状态断言，不依赖同秒并列时的行序）
    failed_reqs = [q for q in reqs if q['status'] == 'failed']
    assert failed_reqs, '上游失败必须落账 failed'


def test_revision_regenerate_validation_rejected_keeps_proposed(client, monkeypatch):
    monkeypatch.setattr(api, '_stream_claude', _stub())
    chart_id, base_id = _setup_published(client)

    def bad_stream(chart, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': '【报告】日主庚金，身旺，用神为水。'}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}
        return
    monkeypatch.setattr(api, '_stream_claude', bad_stream)
    fact_id = _add_fact(client, chart_id)
    revision_id = _propose(client, base_id, fact_id)

    r = _regenerate(client, base_id, revision_id)
    assert r.status_code == 200, r.text
    events = _parse_sse(r.text)
    errs = [d for n, d in events if n == 'error']
    assert errs, '校验拒绝必须以 error 事件明示'
    done = [d for n, d in events if n == 'done']
    assert done and not done[0].get('archive_id')

    old = client.get(f'/api/archives/{base_id}', headers=_HEADERS).json()
    assert old['status'] == 'published'
    revision = client.get(f'/api/archives/{base_id}/revisions', headers=_HEADERS).json()['revisions'][0]
    assert revision['status'] == 'proposed'


def test_revision_regenerate_rejects_already_decided(client, monkeypatch):
    monkeypatch.setattr(api, '_stream_claude', _stub())
    chart_id, base_id = _setup_published(client)
    fact_id = _add_fact(client, chart_id)
    revision_id = _propose(client, base_id, fact_id)

    chart = api._get_chart(chart_id)
    first = client.post(f'/api/archives/{base_id}/revisions/{revision_id}/publish',
                        json={'narrative_text': stub_analysis_text(chart)}, headers=_HEADERS)
    assert first.status_code == 200, first.text

    r = _regenerate(client, base_id, revision_id)
    assert r.status_code == 409, r.text
