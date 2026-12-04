#!/usr/bin/env python3
"""S8 残余：修订发布这一维度切换的影响面必须精确。

e182 覆盖了 provider/model/prompt/知识检索/出生/时段 六类切换；
这里补「新增事实 → 提出修订 → 发布新版」这条：条件身份只应改变 H_facts，
C_chart_content / D_knowledge / E_prompt_model 等基础层必须不变；
候选非法时不得产生任何副作用。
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
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 's8rev.db'))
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


def _stub():
    def fake_stream(chart, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}
        return
    return fake_stream


def _published(monkeypatch, client):
    monkeypatch.setattr(api, '_stream_claude', _stub())
    chart_id = client.post('/api/chart', json={
        'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male',
    }, headers=_HEADERS).json()['chart_id']
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': '请分析我的财运',
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    done = [d for n, d in _parse_sse(r.text) if n == 'done'][0]
    return chart_id, done['archive_id'], done['condition_key']


def _factors(client, archive_id):
    row = api.data_store.get_archive(archive_id)
    return row['condition_factors'], row


def test_s8_revision_publish_changes_only_fact_group(monkeypatch, client):
    chart_id, base_id, base_key = _published(monkeypatch, client)
    base_factors, base_row = _factors(client, base_id)

    fact = client.post(f'/api/charts/{chart_id}/facts', json={
        'fact_type': 'career', 'fact_key': 'job_change_2027', 'fact_value': '2027 年换工作',
    }, headers=_HEADERS).json()['fact']['id']
    rev = client.post(f'/api/archives/{base_id}/revisions', json={
        'reason': '补充 2027 换工作事实', 'fact_ids': [fact],
    }, headers=_HEADERS).json()['revision']['id']

    chart = api._get_chart(chart_id)
    r = client.post(f'/api/archives/{base_id}/revisions/{rev}/publish', json={
        'narrative_text': stub_analysis_text(chart),
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    new_id = r.json()['archive']['id']
    assert new_id != base_id

    new_factors, new_row = _factors(client, new_id)
    for group in ('A_birth', 'B_calc_profile', 'C_chart_content',
                  'D_knowledge', 'E_prompt_model', 'F_memory', 'G_request'):
        assert new_factors[group] == base_factors[group], f'{group} 不应因新增事实改变'
    assert new_factors['H_facts'] != base_factors['H_facts'], 'H_facts 必须变化'
    assert new_row['condition_key'] != base_key
    assert new_row['chart_version'] == base_row['chart_version'], '修订不换命盘版本'
    assert (new_factors['C_chart_content'].get('chart_sha256')
            == base_factors['C_chart_content'].get('chart_sha256'))


def test_s8_invalid_revision_candidate_has_no_side_effects(monkeypatch, client):
    chart_id, base_id, _ = _published(monkeypatch, client)
    before = api.data_store.get_archive(base_id)
    before_count = len(api.data_store.get_published_archives_by_chart(chart_id)
                       if hasattr(api.data_store, 'get_published_archives_by_chart') else [])

    fact = client.post(f'/api/charts/{chart_id}/facts', json={
        'fact_type': 'health', 'fact_key': 'checkup_2027', 'fact_value': '2027 年体检',
    }, headers=_HEADERS).json()['fact']['id']
    rev = client.post(f'/api/archives/{base_id}/revisions', json={
        'reason': '补充体检事实', 'fact_ids': [fact],
    }, headers=_HEADERS).json()['revision']['id']

    r = client.post(f'/api/archives/{base_id}/revisions/{rev}/publish', json={
        'narrative_text': '【报告】日主庚金，身旺，用神为水。',
    }, headers=_HEADERS)
    assert r.status_code == 422, r.text

    after = api.data_store.get_archive(base_id)
    assert after == before, '候选非法时原档案必须逐字段不变'
    pending = api.data_store.get_archive_revision(rev)
    assert pending['status'] == 'proposed', '校验失败后修订仍为 proposed'
    assert not pending.get('new_archive_id'), '不得指向任何新档案'
    if hasattr(api.data_store, 'get_published_archives_by_chart'):
        assert len(api.data_store.get_published_archives_by_chart(chart_id)) == before_count
