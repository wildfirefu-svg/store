#!/usr/bin/env python3
"""S7 稳定性：组合维度交错执行不互相污染（离线，零外呼）。

判据来源：目标 §8.2 S7（静态盘 + 对话 + PDF/导出 + 工具 + 组合交错）。

钉住四件事：
1. 工具与导出请求**不产生档案、不调用模型**；
2. 交错执行与顺序执行得到**同一组档案**（同一 condition_key、无重复、无丢失）；
3. 两个命主交错对话后，各自档案仍绑定自己的 chart_id，正文互不改写；
4. 交错过程中重复同条件请求仍复用同一档案（不因交错产生新版本）。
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

BIRTH_A = {'year': 1995, 'month': 3, 'day': 8, 'hour': 10, 'gender': 'female'}
BIRTH_B = {'year': 1988, 'month': 11, 'day': 2, 'hour': 21, 'gender': 'male'}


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
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 's7.db'))
    api.data_store.init_db()
    api._ARCHIVE_INFLIGHT.clear()
    client = TestClient(api.app)
    return client, monkeypatch


def _new_chart(client, birth):
    r = client.post('/api/chart', json=birth, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()['chart_id']


def _stub_model(monkeypatch, calls):
    def good_stream(chart, msg, system_prompt=None):
        calls.append(msg)
        text = stub_analysis_text(chart)
        yield {'type': 'text_delta', 'text': text}
        yield {'type': 'done', 'text': text}

    monkeypatch.setattr(api, '_stream_claude', good_stream)


def _chat(client, chart_id, message='请分析我的财运'):
    return client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': message,
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)


def _archives(client, chart_id):
    """`/reports/archives` 返回 {topic: {content, archive_id}}。"""
    r = client.get(f'/api/charts/{chart_id}/reports/archives', headers=_HEADERS)
    assert r.status_code == 200, r.text
    body = r.json()
    if isinstance(body, dict):
        return [{'topic': topic, **payload} for topic, payload in body.items() if isinstance(payload, dict)]
    return body


def test_s7_tools_and_export_do_not_create_archives(env):
    client, monkeypatch = env
    calls = []
    _stub_model(monkeypatch, calls)
    chart_id = _new_chart(client, BIRTH_A)

    before = len(_archives(client, chart_id))

    # 工具：择日
    r = client.post('/api/tools/zeri', json={
        'chart_id': chart_id, 'year': 2026, 'month': 1, 'purpose': '结婚',
    }, headers=_HEADERS)
    assert r.status_code == 200, f'择日工具应成功：{r.status_code} {r.text}'

    # 工具：取名评估
    r2 = client.post('/api/tools/name/eval', json={
        'chart_id': chart_id, 'name': '王子涵', 'gender': 'male',
    }, headers=_HEADERS)
    assert r2.status_code == 200, f'取名评估应成功：{r2.status_code} {r2.text}'

    # 导出（JSON bundle）
    r3 = client.get(f'/api/charts/{chart_id}/export', headers=_HEADERS)
    assert r3.status_code == 200, r3.text

    after = len(_archives(client, chart_id))
    assert before == after, f'工具/导出不得创建档案：{before} → {after}'
    assert calls == [], f'工具/导出不得触发模型调用：{calls}'


def test_s7_interleaved_matches_sequential(env):
    client, monkeypatch = env
    calls = []
    _stub_model(monkeypatch, calls)

    # 交错：建盘A → 工具 → 建盘B → 对话A → 导出 → 对话B
    a = _new_chart(client, BIRTH_A)
    client.post('/api/tools/zeri', json={'chart_id': a, 'year': 2026, 'month': 2, 'purpose': '出行'},
                headers=_HEADERS)
    b = _new_chart(client, BIRTH_B)
    _chat(client, a)
    client.get(f'/api/charts/{b}/export', headers=_HEADERS)
    _chat(client, b)

    archives_a = _archives(client, a)
    archives_b = _archives(client, b)
    assert len(archives_a) == 1, f'A 应恰有 1 份档案：{archives_a}'
    assert len(archives_b) == 1, f'B 应恰有 1 份档案：{archives_b}'
    assert len(calls) == 2, f'恰好两次模型调用（各命主一次），实际 {len(calls)}'

    ids_a = {x.get('archive_id') for x in archives_a}
    ids_b = {x.get('archive_id') for x in archives_b}
    assert ids_a and ids_b, '两份档案都应有 archive_id'
    assert ids_a.isdisjoint(ids_b), '不同命主的档案不得共用 archive_id'

    # 交错后再重复同条件请求：必须复用，不得新增档案
    _chat(client, a)
    again = _archives(client, a)
    assert len(again) == 1, '同条件重复请求不得新增档案'
    assert {x.get('archive_id') for x in again} == ids_a, '同条件重复必须复用同一档案'
    assert len(calls) == 2, f'复用不得触发新模型调用，实际 {len(calls)}'


def test_s7_chat_on_one_chart_does_not_touch_other(env):
    client, monkeypatch = env
    calls = []
    _stub_model(monkeypatch, calls)

    a = _new_chart(client, BIRTH_A)
    b = _new_chart(client, BIRTH_B)
    _chat(client, a)
    row_a_before = _archives(client, a)[0]

    _chat(client, b)  # 交错：对另一命主生成
    row_a_after = _archives(client, a)[0]
    assert row_a_after == row_a_before, '对 B 生成不得改写 A 的档案行'

    archives_b = _archives(client, b)
    assert len(archives_b) == 1
    assert archives_b[0].get('content') and row_a_before.get('content'), '两份档案都应有正文'
    assert archives_b[0]['archive_id'] != row_a_before['archive_id']
