#!/usr/bin/env python3
"""P07 端到端：未通过校验的模型候选不得成为正式档案。

校验层 test_analysis_validator.py 覆盖规则本身；本文件证明 HTTP 入口的
发布路径：聊天流返回了不合规文本 -> 不发布、不绑定报告页、done 事件不带 archive_id。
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


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 'gate.db'))
    api.data_store.init_db()
    return TestClient(api.app)


def _make_chart(client):
    r = client.post('/api/chart', json={
        'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()['chart_id']


def _chat(client, chart_id):
    return client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': '请分析我的财运',
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)


def _done_event(response):
    for block in response.text.split('\n\n'):
        if 'event: done' in block:
            for line in block.splitlines():
                if line.startswith('data:'):
                    return json.loads(line[len('data:'):].strip())
    raise AssertionError('no done event: ' + response.text[:200])


def test_forged_candidate_is_not_published(client, monkeypatch):
    def forged_stream(chart, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': '【报告】日主甲木，身弱，用神为金。'}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', forged_stream)
    chart_id = _make_chart(client)
    response = _chat(client, chart_id)
    assert response.status_code == 200, response.text

    done = _done_event(response)
    assert not done.get('archive_id'), '未通过校验的候选不得返回档案号'
    assert done.get('reused') is not True

    listing = client.get('/api/archives', params={'chart_id': chart_id},
                         headers=_HEADERS).json()
    assert listing['archives'] == [], '未通过校验的候选不得落成正式档案'

    reports = client.get('/api/charts/{0}/reports'.format(chart_id),
                         headers=_HEADERS).json()
    assert reports.get('reports') in (None, {}), '未发布档案不得绑定报告页'


def test_rejected_candidate_keeps_failed_archive_audit(client, monkeypatch):
    def forged_stream(chart, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': '【报告】日主甲木，身弱，用神为金。'}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', forged_stream)
    chart_id = _make_chart(client)
    _chat(client, chart_id)

    rows = api.data_store.list_chart_archives(chart_id)
    assert len(rows) == 1, '被拒候选应留下 failed 审计行供诊断'
    assert rows[0]['status'] == 'failed'
    events = api.data_store.list_archive_events(rows[0]['id'])
    assert any(
        e['to_status'] == 'failed' and (e.get('reason') or '').startswith('validator:')
        for e in events
    ), events
