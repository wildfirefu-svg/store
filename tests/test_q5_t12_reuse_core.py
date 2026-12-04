#!/usr/bin/env python3
"""T12 复用契约：复用 done / 分析摘要 / 复用输出审计必须回填**原档案冻结核心**与真实 analysis_id。

判据来源：`2026-11-03-codex-r193-t12-lock-adjudication.md` §2（T12 选 A）：
- 唯一正式来源是命中且通过守卫的 `reused_archive.structured_json`；
- `analysis_id` 只能是本次 `save_analysis` 成功返回的真实 ID，失败为 null 并显式记录；
- 不得用当前重算/再校验结论冒充旧核心，且不新增模型/检索/重算调用。

本文件先写契约断言，随后实现修复（TDD）。
"""
from __future__ import annotations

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


@pytest.fixture()
def env(tmp_path, monkeypatch):
    path = str(tmp_path / 't12.db')
    monkeypatch.setattr(api.data_store, 'DB_PATH', path)
    api.data_store.init_db()
    api._ARCHIVE_INFLIGHT.clear()
    return path


def _client():
    return TestClient(api.app)


def _stub_model():
    calls = []

    def fake_stream(chart, msg, system_prompt=None):
        calls.append(msg)
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}
        return

    return calls, fake_stream


def _make_chart(client):
    r = client.post('/api/chart', json={
        'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()['chart_id']


def _chat(client, chart_id, message):
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': message,
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return _parse_sse(r.text)


def _done(events):
    return [d for n, d in events if n == 'done'][0]


def _count(db, table):
    conn = sqlite3.connect(db)
    try:
        return conn.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
    finally:
        conn.close()


def _latest_output_for_analysis(db, analysis_id):
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            'SELECT * FROM model_outputs WHERE analysis_id = ? ORDER BY rowid DESC LIMIT 1',
            (analysis_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def _publish_and_reuse(monkeypatch):
    calls, fake_stream = _stub_model()
    monkeypatch.setattr(api, '_stream_claude', fake_stream)
    client = _client()
    chart_id = _make_chart(client)
    first = _chat(client, chart_id, '财运如何？')
    assert _done(first).get('archive_id'), 'first call must publish'
    archive_id = _done(first)['archive_id']
    archive = api.data_store.get_archive(archive_id)
    archive_before = dict(archive)
    reuse = _chat(client, chart_id, '财运如何？')
    return client, chart_id, archive, archive_before, reuse, calls


def test_reuse_done_carries_real_analysis_id_and_frozen_core(env, monkeypatch):
    client, chart_id, archive, _before, reuse, calls = _publish_and_reuse(monkeypatch)
    done = _done(reuse)

    assert done.get('reused') is True
    analysis_id = done.get('analysis_id')
    assert analysis_id, 'reuse done 必须回填真实 analysis_id'

    row = api.data_store.get_analysis(analysis_id)
    assert row is not None and row['chart_id'] == chart_id
    assert row['ai_text'] == archive['narrative_text']

    frozen = archive['structured_json']
    summary = row['structured_summary']
    if isinstance(summary, str):
        summary = json.loads(summary or '{}')
    assert summary.get('archive_reuse') is True
    assert summary.get('archive_id') == archive['id']
    core = summary.get('core') or {}
    assert core.get('local_analysis') == frozen.get('local_analysis')
    assert core.get('claims') == frozen.get('claims')
    assert core.get('validation') == frozen.get('validation')

    # done 同样携带冻结核心，供客户端展示
    assert done.get('core', {}).get('local_analysis') == frozen.get('local_analysis')
    assert done.get('analysis_persisted') is True

    # 复用输出审计也记录冻结核心，而不是 null
    output = _latest_output_for_analysis(env, analysis_id)
    assert output is not None
    reasoning = json.loads(output['structured_reasoning_json'] or '{}')
    assert reasoning.get('local_analysis') == frozen.get('local_analysis')
    assert reasoning.get('reused') is True

    # 复用不新增模型调用
    assert len(calls) == 1


def test_reuse_ignores_current_recomputed_conclusions(env, monkeypatch):
    client, chart_id, archive, _before, reuse, _calls = _publish_and_reuse(monkeypatch)
    frozen = archive['structured_json']

    def flipped(chart):
        return {'day_master': 'X', 'wangshuai': {'grade': '身弱', 'total': 0},
                'judgments': [{'id': 'j1', 'verdict': 'flipped'}]}

    monkeypatch.setattr(api, '_auto_analyze', flipped)
    reuse2 = _chat(client, chart_id, '财运如何？')
    done = _done(reuse2)
    assert done.get('reused') is True
    assert done.get('core', {}).get('local_analysis') == frozen.get('local_analysis')
    assert done.get('core', {}).get('local_analysis') != flipped({})


def test_reuse_reports_analysis_write_failure_without_id(env, monkeypatch):
    client, chart_id, archive, archive_before, _reuse, _calls = _publish_and_reuse(monkeypatch)

    def boom(**kwargs):
        raise RuntimeError('disk full')

    monkeypatch.setattr(api.data_store, 'save_analysis', boom)
    reuse = _chat(client, chart_id, '财运如何？')
    done = _done(reuse)
    assert done.get('reused') is True
    assert done.get('analysis_id') is None
    assert done.get('analysis_persisted') is False
    assert 'disk full' in str(done.get('analysis_persist_error') or '')
    # 档案本身不受影响
    after = api.data_store.get_archive(archive['id'])
    assert after['narrative_text'] == archive_before['narrative_text']
    assert after['structured_json'] == archive_before['structured_json']


def test_reuse_reports_output_audit_failure_separately(env, monkeypatch):
    client, chart_id, archive, _before, _reuse, _calls = _publish_and_reuse(monkeypatch)

    def boom(**kwargs):
        raise RuntimeError('audit sink down')

    monkeypatch.setattr(api.data_store, 'save_model_output', boom)
    reuse = _chat(client, chart_id, '财运如何？')
    done = _done(reuse)
    assert done.get('reused') is True
    assert done.get('analysis_id'), '分析写入成功时必须保留真实 ID'
    assert done.get('analysis_persisted') is True
    assert done.get('output_audit_persisted') is False
    assert 'audit sink down' in str(done.get('output_audit_error') or '')
    assert api.data_store.get_analysis(done['analysis_id']) is not None


def test_missing_frozen_core_is_explicitly_unavailable(env, monkeypatch):
    client, chart_id, archive, _before, _reuse, _calls = _publish_and_reuse(monkeypatch)
    projection = getattr(api, '_frozen_core_projection', None)
    assert projection is not None, '需要 _frozen_core_projection 助手'

    assert projection({'structured_json': {}}) is None
    assert projection({'structured_json': {'local_analysis': {'day_master': '甲'}}}) == {
        'local_analysis': {'day_master': '甲'},
        'claims': [],
        'validation': {},
    }
    ok = projection(archive)
    assert ok['local_analysis'] == archive['structured_json']['local_analysis']
