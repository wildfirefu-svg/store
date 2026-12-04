#!/usr/bin/env python3
"""S6/P07：修订提案 → 校验 → 发布新版 → 旧版 superseded（内容不可变）。"""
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
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 'revision.db'))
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


def test_revision_publish_supersedes_old_archive(client, monkeypatch):
    monkeypatch.setattr(api, '_stream_claude', _stub())
    chart_id, base_id = _setup_published(client)
    base = client.get(f'/api/archives/{base_id}', headers=_HEADERS).json()
    base_narrative = base['narrative_text']

    fact_id = _add_fact(client, chart_id)
    revision_id = _propose(client, base_id, fact_id)

    chart = api._get_chart(chart_id)
    r = client.post(f'/api/archives/{base_id}/revisions/{revision_id}/publish', json={
        'narrative_text': stub_analysis_text(chart),
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    body = r.json()
    new_id = body['archive']['id']
    assert new_id != base_id
    assert body['archive']['status'] == 'published'
    assert body['archive']['chart_version'] == (base.get('chart_version') or 1)
    assert body['archive']['condition_key'] != base['condition_key']

    old = client.get(f'/api/archives/{base_id}', headers=_HEADERS).json()
    assert old['status'] == 'superseded'
    assert old['narrative_text'] == base_narrative, '旧版正文不得被改写'
    assert old['structured_json'] == base['structured_json']

    revision = client.get(f'/api/archives/{base_id}/revisions', headers=_HEADERS).json()['revisions'][0]
    assert revision['status'] == 'published'
    assert revision['new_archive_id'] == new_id

    # 旧版仍可渲染/导出
    r = client.post('/api/analyze', json={
        'chart_id': chart_id, 'mode': 1, 'archive_id': base_id,
    }, headers=_HEADERS)
    assert r.status_code == 200


def test_revision_publish_rejects_invalid_candidate(client, monkeypatch):
    monkeypatch.setattr(api, '_stream_claude', _stub())
    chart_id, base_id = _setup_published(client)
    fact_id = _add_fact(client, chart_id)
    revision_id = _propose(client, base_id, fact_id)

    r = client.post(f'/api/archives/{base_id}/revisions/{revision_id}/publish', json={
        'narrative_text': '【报告】日主庚金，身旺，用神为水。',
    }, headers=_HEADERS)
    assert r.status_code == 422, r.text

    # 校验失败：旧版仍 published，修订仍 proposed，没有新 published 档案
    old = client.get(f'/api/archives/{base_id}', headers=_HEADERS).json()
    assert old['status'] == 'published'
    revision = client.get(f'/api/archives/{base_id}/revisions', headers=_HEADERS).json()['revisions'][0]
    assert revision['status'] == 'proposed'
    listing = client.get('/api/archives', params={'chart_id': chart_id}, headers=_HEADERS).json()
    assert [a['id'] for a in listing['archives'] if a['status'] == 'published'] == [base_id]


def test_revision_cannot_be_published_twice(client, monkeypatch):
    monkeypatch.setattr(api, '_stream_claude', _stub())
    chart_id, base_id = _setup_published(client)
    fact_id = _add_fact(client, chart_id)
    revision_id = _propose(client, base_id, fact_id)
    chart = api._get_chart(chart_id)
    payload = {'narrative_text': stub_analysis_text(chart)}

    first = client.post(f'/api/archives/{base_id}/revisions/{revision_id}/publish',
                        json=payload, headers=_HEADERS)
    assert first.status_code == 200, first.text
    again = client.post(f'/api/archives/{base_id}/revisions/{revision_id}/publish',
                        json=payload, headers=_HEADERS)
    assert again.status_code == 409
