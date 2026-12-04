#!/usr/bin/env python3
"""P06 / S6：咨询事实登记与修订提案（不篡改出生资料、不改已发布档案内容）。

契约 docs/superpowers/specs/2026-10-21-analysis-archive-revision-contract.md：
- 新增/纠正事实不得改写出生资料；
- 旧版本内容不可改，变更必须显示原因、差异、影响范围与谱系；
- 模型不得直接修改出生资料。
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
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 'facts.db'))
    api.data_store.init_db()
    return TestClient(api.app)


def _make_chart(client):
    r = client.post('/api/chart', json={
        'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()['chart_id']


def _stub_model():
    def fake_stream(chart, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}
    return fake_stream


def _published_archive(client, monkeypatch):
    monkeypatch.setattr(api, '_stream_claude', _stub_model())
    chart_id = _make_chart(client)
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': '请分析我的财运',
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    for block in r.text.split('\n\n'):
        if 'event: done' in block:
            for line in block.splitlines():
                if line.startswith('data:'):
                    done = json.loads(line[len('data:'):].strip())
                    return chart_id, done['archive_id']
    raise AssertionError('no done event')


def test_create_and_list_facts(client):
    chart_id = _make_chart(client)
    r = client.post(f'/api/charts/{chart_id}/facts', json={
        'fact_type': 'life_event', 'fact_key': '2023换工作', 'fact_value': '2023 年 5 月进入新公司，收入提高',
        'source': 'user_stated',
    }, headers=_HEADERS)
    assert r.status_code in (200, 201), r.text
    fact = r.json()['fact']
    assert fact['id']
    assert fact['status'] == 'active'
    assert fact['fact_key'] == '2023换工作'

    listed = client.get(f'/api/charts/{chart_id}/facts', headers=_HEADERS).json()['facts']
    assert [f['id'] for f in listed] == [fact['id']]


def test_duplicate_fact_is_idempotent(client):
    chart_id = _make_chart(client)
    payload = {'fact_type': 'life_event', 'fact_key': '搬迁', 'fact_value': '2020 年搬到上海'}
    first = client.post(f'/api/charts/{chart_id}/facts', json=payload, headers=_HEADERS).json()['fact']
    second = client.post(f'/api/charts/{chart_id}/facts', json=payload, headers=_HEADERS).json()['fact']
    assert first['id'] == second['id'], '同键同值重复登记不得产生第二份事实'


def test_fact_does_not_touch_birth_info(client):
    chart_id = _make_chart(client)
    before = api.data_store.get_chart(chart_id)['birth_info']
    client.post(f'/api/charts/{chart_id}/facts', json={
        'fact_type': 'life_event', 'fact_key': 'x', 'fact_value': 'y',
    }, headers=_HEADERS)
    after = api.data_store.get_chart(chart_id)['birth_info']
    assert before == after, '登记事实不得改写出生资料'


def test_retract_fact(client):
    chart_id = _make_chart(client)
    fact = client.post(f'/api/charts/{chart_id}/facts', json={
        'fact_type': 'life_event', 'fact_key': '离婚', 'fact_value': '2019 年离婚',
    }, headers=_HEADERS).json()['fact']

    r = client.post(f'/api/charts/{chart_id}/facts/{fact["id"]}/retract',
                    json={'reason': '当事人更正：未离婚'}, headers=_HEADERS)
    assert r.status_code == 200, r.text
    assert r.json()['fact']['status'] == 'retracted'

    active = client.get(f'/api/charts/{chart_id}/facts', params={'status': 'active'},
                        headers=_HEADERS).json()['facts']
    assert fact['id'] not in [f['id'] for f in active]


def test_revision_proposal_records_diff_without_mutating_archive(client, monkeypatch):
    chart_id, archive_id = _published_archive(client, monkeypatch)
    base_before = api.data_store.get_archive(archive_id)

    fact = client.post(f'/api/charts/{chart_id}/facts', json={
        'fact_type': 'life_event', 'fact_key': '2023换工作', 'fact_value': '2023 年进入新公司',
    }, headers=_HEADERS).json()['fact']

    r = client.post(f'/api/archives/{archive_id}/revisions', json={
        'fact_ids': [fact['id']],
        'reason': '新增事实改变了财运动应年份',
    }, headers=_HEADERS)
    assert r.status_code in (200, 201), r.text
    revision = r.json()['revision']
    assert revision['status'] == 'proposed'
    assert revision['archive_id'] == archive_id
    assert revision['reason'] == '新增事实改变了财运动应年份'
    diff = revision['diff_json'] if isinstance(revision['diff_json'], dict) else json.loads(revision['diff_json'])
    assert diff['added_facts'][0]['id'] == fact['id']
    assert diff['impact_scope'], '修订必须声明影响范围'

    base_after = api.data_store.get_archive(archive_id)
    assert base_before['narrative_text'] == base_after['narrative_text']
    assert base_before['status'] == base_after['status'] == 'published', '提案不得改动已发布档案'

    revisions = client.get(f'/api/archives/{archive_id}/revisions', headers=_HEADERS).json()['revisions']
    assert [rv['id'] for rv in revisions] == [revision['id']]


def test_new_fact_changes_condition_identity(client, monkeypatch):
    """S6/S8：新增事实必须产生新的分析条件，不得复用旧档案。"""
    chart_id, archive_id = _published_archive(client, monkeypatch)
    before = client.get('/api/archives', params={'chart_id': chart_id},
                        headers=_HEADERS).json()['archives'][0]

    client.post(f'/api/charts/{chart_id}/facts', json={
        'fact_type': 'life_event', 'fact_key': '2023换工作', 'fact_value': '2023 年进入新公司',
    }, headers=_HEADERS)

    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': '请分析我的财运',
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    done = None
    for block in r.text.split('\n\n'):
        if 'event: done' in block:
            for line in block.splitlines():
                if line.startswith('data:'):
                    done = json.loads(line[len('data:'):].strip())
    assert done is not None
    assert done['reused'] is False, '事实集变化后不得复用旧档案'
    assert done['condition_key'] != before['condition_key']
    assert done['archive_id'] != archive_id

    published = client.get('/api/archives', params={'chart_id': chart_id},
                           headers=_HEADERS).json()['archives']
    assert len(published) == 2, '旧档案保留，新事实产生新版本'


def test_revision_rejects_bad_input(client, monkeypatch):
    chart_id, archive_id = _published_archive(client, monkeypatch)

    missing_fact = client.post(f'/api/archives/{archive_id}/revisions', json={
        'fact_ids': ['fact_does_not_exist'], 'reason': 'x',
    }, headers=_HEADERS)
    assert missing_fact.status_code == 404, missing_fact.text

    no_reason = client.post(f'/api/archives/{archive_id}/revisions', json={
        'fact_ids': [], 'reason': '   ',
    }, headers=_HEADERS)
    assert no_reason.status_code in (400, 422), no_reason.text

    assert client.post('/api/archives/archive_missing/revisions', json={
        'fact_ids': [], 'reason': 'x',
    }, headers=_HEADERS).status_code == 404
