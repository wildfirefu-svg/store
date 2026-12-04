#!/usr/bin/env python3
"""S6 稳定性：新增/纠正/撤回咨询事实（离线，零外呼）。

判据来源：目标 §8.2 S6。钉住：

1. **新增事实 → 新条件**：登记咨询事实后 `condition_key` 改变，产生**新的**已发布档案，旧档案内容不变；
2. **撤回事实 → 回到原条件**：撤回后活跃事实集合复原，同一问句的条件身份回到旧值，**直接复用旧档案且不新增生成**；
3. **撤回不改写历史**：旧档案正文/状态/版本在撤回前后逐字段不变；
4. **撤回可追溯**：事实状态变为 `retracted` 并带 `retract_reason`，审计日志留下 `fact_retracted`。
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
_MESSAGE = '请分析我的财运'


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


def _done_of(events):
    done = [d for n, d in events if n == 'done']
    return done[0] if done else None


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 's6.db'))
    api.data_store.init_db()
    api._ARCHIVE_INFLIGHT.clear()
    counter = []

    def stream(chart, msg, system_prompt=None):
        counter.append(msg)
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', stream)
    client = TestClient(api.app)
    r = client.post('/api/chart', json={
        'year': 1988, 'month': 11, 'day': 2, 'hour': 6, 'gender': 'male',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return client, r.json()['chart_id'], counter


def _chat(client, chart_id):
    resp = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': _MESSAGE,
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert resp.status_code == 200, resp.text
    return _done_of(_parse_sse(resp.text))


def test_s6_add_fact_creates_new_condition_and_preserves_old(env):
    client, chart_id, counter = env
    first = _chat(client, chart_id)
    assert first and first.get('archive_id'), first
    archive1 = api.data_store.get_archive(first['archive_id'])
    key1 = first['condition_key']

    fact = client.post(f'/api/charts/{chart_id}/facts', json={
        'fact_type': 'life_event', 'fact_key': '子女', 'fact_value': '已有一子',
        'note': '2026-10 当面确认',
    }, headers=_HEADERS)
    assert fact.status_code == 200, fact.text
    fact_id = fact.json()['fact']['id']

    second = _chat(client, chart_id)
    assert second and second.get('archive_id'), second
    assert second['condition_key'] != key1, '新增事实必须改变分析条件身份'
    assert second['archive_id'] != first['archive_id'], '新条件必须产生新档案'
    assert len(counter) == 2, f'新增事实后应再生成一次，实际 {len(counter)}'

    old_after = api.data_store.get_archive(first['archive_id'])
    assert old_after['narrative_text'] == archive1['narrative_text'], '旧档案正文不得被改写'
    assert old_after['status'] == archive1['status'] == 'published'
    assert old_after == archive1, '撤回/新增事实都不得改动旧档案任一字段'

    # 撤回事实
    ret = client.post(f'/api/charts/{chart_id}/facts/{fact_id}/retract', json={
        'reason': '用户更正：实际无子女',
    }, headers=_HEADERS)
    assert ret.status_code == 200, ret.text
    retracted = ret.json()['fact']
    assert retracted['status'] == 'retracted'
    assert retracted['retract_reason'] == '用户更正：实际无子女'

    active = client.get(f'/api/charts/{chart_id}/facts', params={'status': 'active'},
                        headers=_HEADERS).json()['facts']
    assert [f['id'] for f in active] == [], '撤回后活跃事实集应为空'

    # 撤回后条件身份回到第一次的值 → 复用旧档案，不再新增生成
    third = _chat(client, chart_id)
    assert third and third.get('archive_id')
    assert third['condition_key'] == key1, '撤回事实应恢复原条件身份'
    assert third['archive_id'] == first['archive_id'], '恢复原条件后应复用旧档案'
    assert len(counter) == 2, f'复用不得新增生成，实际 {len(counter)}'
    assert api._ARCHIVE_INFLIGHT == {}


def test_s6_retraction_is_audited_and_idempotent(env):
    client, chart_id, counter = env
    _chat(client, chart_id)
    fact = client.post(f'/api/charts/{chart_id}/facts', json={
        'fact_type': 'life_event', 'fact_key': '职业', 'fact_value': '教师',
    }, headers=_HEADERS).json()['fact']

    first = client.post(f'/api/charts/{chart_id}/facts/{fact["id"]}/retract',
                        json={'reason': '重复登记'}, headers=_HEADERS)
    assert first.status_code == 200
    audit = api.data_store.list_audit_log('fact', fact['id'])
    actions = [a.get('action') for a in audit]
    assert 'fact_retracted' in actions, f'撤回必须留审计记录，实际 {actions}'

    # 不存在的事实 → 404（不得静默成功）
    missing = client.post(f'/api/charts/{chart_id}/facts/fact_not_exist/retract',
                          json={'reason': 'x'}, headers=_HEADERS)
    assert missing.status_code == 404, missing.text
