#!/usr/bin/env python3
"""S8 残余：修订连载（v1→v2→v3）的累积影响面与非法起点。

要点：
- 每一版都从上一版发布，条件身份逐版只改 H_facts，基础层七组保持不变；
- 旧版本逐级 superseded，正文不被改写；
- 非 published 档案不能作为修订起点（409），避免从草稿/失败候选续写。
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
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 's8chain.db'))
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
    return chart_id, done['archive_id']


def _add_fact(client, chart_id, key, value):
    return client.post(f'/api/charts/{chart_id}/facts', json={
        'fact_type': 'career', 'fact_key': key, 'fact_value': value,
    }, headers=_HEADERS).json()['fact']['id']


def _publish_next(client, chart_id, base_id, fact_ids, reason):
    rev = client.post(f'/api/archives/{base_id}/revisions', json={
        'reason': reason, 'fact_ids': fact_ids,
    }, headers=_HEADERS).json()['revision']['id']
    chart = api._get_chart(chart_id)
    r = client.post(f'/api/archives/{base_id}/revisions/{rev}/publish', json={
        'narrative_text': stub_analysis_text(chart),
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()['archive']['id'], rev


def test_s8_chain_of_revisions_accumulates_only_fact_layer(monkeypatch, client):
    chart_id, v1 = _published(monkeypatch, client)
    base_row = api.data_store.get_archive(v1)
    base_factors = base_row['condition_factors']

    f1 = _add_fact(client, chart_id, 'job_change_2027', '2027 年换工作')
    v2, _ = _publish_next(client, chart_id, v1, [f1], '第一次补充事实')

    f2 = _add_fact(client, chart_id, 'move_2028', '2028 年迁居')
    v3, _ = _publish_next(client, chart_id, v2, [f1, f2], '第二次补充事实')

    assert len({v1, v2, v3}) == 3
    for vid in (v1, v2):
        assert api.data_store.get_archive(vid)['status'] == 'superseded', f'{vid} 应被取代'
    assert api.data_store.get_archive(v3)['status'] == 'published'

    # 每一版相对基线：只有 H_facts 变，其余七组与 chart_version 恒定
    for vid in (v2, v3):
        row = api.data_store.get_archive(vid)
        factors = row['condition_factors']
        for group in ('A_birth', 'B_calc_profile', 'C_chart_content',
                      'D_knowledge', 'E_prompt_model', 'F_memory', 'G_request'):
            assert factors[group] == base_factors[group], f'{vid}:{group} 不应变'
        assert factors['H_facts'] != base_factors['H_facts']
        assert row['chart_version'] == base_row['chart_version']
    # 两版之间也只在事实层不同
    f_v2 = api.data_store.get_archive(v2)['condition_factors']
    f_v3 = api.data_store.get_archive(v3)['condition_factors']
    for group in ('A_birth', 'B_calc_profile', 'C_chart_content',
                  'D_knowledge', 'E_prompt_model', 'F_memory', 'G_request'):
        assert f_v3[group] == f_v2[group], f'v2→v3 {group} 不应变'
    # 旧版正文保留原样
    assert api.data_store.get_archive(v1)['narrative_text'] == base_row['narrative_text']


def test_s8_revision_requires_published_base(monkeypatch, client):
    chart_id, v1 = _published(monkeypatch, client)
    f1 = _add_fact(client, chart_id, 'job_change_2027', '2027 年换工作')
    v2, _ = _publish_next(client, chart_id, v1, [f1], '补充事实')

    # 已被取代的 v1 不能再作为修订起点
    r = client.post(f'/api/archives/{v1}/revisions', json={
        'reason': '尝试从旧版续写', 'fact_ids': [f1],
    }, headers=_HEADERS)
    assert r.status_code == 409, r.text

    # 不存在的档案 → 404
    r = client.post('/api/archives/does-not-exist/revisions', json={
        'reason': 'x', 'fact_ids': [f1],
    }, headers=_HEADERS)
    assert r.status_code == 404, r.text

    # v2 才是可续写起点
    f2 = _add_fact(client, chart_id, 'move_2028', '2028 年迁居')
    v3, _ = _publish_next(client, chart_id, v2, [f1, f2], '从最新版续写')
    assert api.data_store.get_archive(v3)['status'] == 'published'
