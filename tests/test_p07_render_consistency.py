#!/usr/bin/env python3
"""P07：渲染入口与所绑档案的结构一致性（R-P07-1）。

报告/PDF 渲染绑定已发布档案时，调用方若同时传入 conclusions，
必须与档案冻结的结构化结论一致；不一致 409，不得借档案名义渲染另一份结论。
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

from fastapi.testclient import TestClient  # noqa: E402

from stub_text import stub_analysis_text  # noqa: E402

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 'p07r.db'))
    api.data_store.init_db()
    return TestClient(api.app)


def _make_chart(client):
    r = client.post('/api/chart', json={
        'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()['chart_id']


def _publish_archive(client, chart_id, monkeypatch):
    def ok_stream(chart, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', ok_stream)
    monkeypatch.setattr(api, '_get_kb', lambda: None)
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': '请分析我的格局',
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    rows = api.data_store.list_chart_archives(chart_id)
    assert rows and rows[0].get('status') == 'published', rows[:1]
    return rows[0]


def _archived_conclusions(archive):
    raw = archive.get('structured_json')
    if isinstance(raw, str):
        raw = json.loads(raw or '{}')
    return raw


def test_matching_conclusions_render_ok(client, monkeypatch):
    """白盒：与档案派生结论一致的传入（含部分子集）必须放行。

    外部客户端拿不到派生视图原文（详情端点返回冻结 blob），UI 绑档案时
    不传 conclusions；此处直接用服务端派生结果验证护栏不误伤。
    """
    chart_id = _make_chart(client)
    archive = _publish_archive(client, chart_id, monkeypatch)
    conclusions, _a = api._archive_conclusions(archive['id'], chart_id)
    partial = {'cross_validation': conclusions['cross_validation']}
    for payload in (conclusions, partial):
        r = client.post('/api/analyze', json={
            'chart_id': chart_id, 'mode': 1, 'archive_id': archive['id'],
            'conclusions': payload,
        }, headers=_HEADERS)
        assert r.status_code == 200, r.text
        assert r.json()['archive_id'] == archive['id']


def test_unknown_key_rejected_409(client, monkeypatch):
    chart_id = _make_chart(client)
    archive = _publish_archive(client, chart_id, monkeypatch)
    conclusions, _a = api._archive_conclusions(archive['id'], chart_id)
    injected = json.loads(json.dumps(conclusions))
    injected['fabricated_field'] = '捏造'
    r = client.post('/api/analyze', json={
        'chart_id': chart_id, 'mode': 1, 'archive_id': archive['id'],
        'conclusions': injected,
    }, headers=_HEADERS)
    assert r.status_code == 409, r.text


def test_tampered_conclusions_rejected_409(client, monkeypatch):
    chart_id = _make_chart(client)
    archive = _publish_archive(client, chart_id, monkeypatch)
    conclusions = _archived_conclusions(archive)
    tampered = json.loads(json.dumps(conclusions))
    tampered['wangshuai'] = '身弱' if conclusions.get('wangshuai') != '身弱' else '身旺'
    r = client.post('/api/analyze', json={
        'chart_id': chart_id, 'mode': 1, 'archive_id': archive['id'],
        'conclusions': tampered,
    }, headers=_HEADERS)
    assert r.status_code == 409, r.text
    assert 'R-P07-1' in r.json().get('detail', '')


def test_tampered_conclusions_rejected_for_pdf(client, monkeypatch):
    chart_id = _make_chart(client)
    archive = _publish_archive(client, chart_id, monkeypatch)
    conclusions = _archived_conclusions(archive)
    tampered = json.loads(json.dumps(conclusions))
    tampered['pattern'] = '从格'
    r = client.post('/api/analyze/pdf', json={
        'chart_id': chart_id, 'mode': 1, 'archive_id': archive['id'],
        'conclusions': tampered,
    }, headers=_HEADERS)
    assert r.status_code == 409, r.text


def test_archive_bound_render_without_conclusions_unchanged(client, monkeypatch):
    chart_id = _make_chart(client)
    archive = _publish_archive(client, chart_id, monkeypatch)
    r = client.post('/api/analyze', json={
        'chart_id': chart_id, 'mode': 1, 'archive_id': archive['id'],
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
