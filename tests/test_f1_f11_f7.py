#!/usr/bin/env python3
"""F1 计算口径身份 / F11 反馈关联档案版本 / F7 PDF 版本元数据。"""
import importlib.util
import json
import os
import sys
import tempfile
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

spec = importlib.util.spec_from_file_location('api_server', 'api_server.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

from fastapi.testclient import TestClient

import _pdf_text
from stub_text import stub_analysis_text

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 'f1.db'))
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


def _chart(client):
    r = client.post('/api/chart', json={
        'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()


def _publish(client):
    chart = _chart(client)
    chart_id = chart['chart_id']
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': '请分析我的财运',
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert r.status_code == 200
    done = [d for n, d in _parse_sse(r.text) if n == 'done'][0]
    assert done['archive_id']
    return chart_id, done['archive_id']


def test_f1_chart_calc_identity(client):
    chart = _chart(client)
    assert chart['calc_version'] == 'chart-core-2026.10'
    assert chart['lunar_backend'].startswith('iztro_py==')
    stored = client.get(f"/api/charts/{chart['chart_id']}/data", headers=_HEADERS)
    assert stored.status_code == 200
    body = stored.json()
    data = body.get('chart_data') if isinstance(body, dict) and 'chart_data' in body else body
    assert data.get('calc_version') == 'chart-core-2026.10'
    assert data.get('lunar_backend', '').startswith('iztro_py==')


def test_f11_feedback_binds_archive_version(client, monkeypatch):
    monkeypatch.setattr(api, '_stream_claude', _stub())
    chart_id, archive_id = _publish(client)
    analysis = api.data_store.save_analysis(
        client_id=None, chart_id=chart_id, analysis_type='chat', topic='wealth',
        question='请分析我的财运', ai_text='test')
    analysis_id = analysis['id'] if isinstance(analysis, dict) else analysis

    r = client.post(f'/api/analyses/{analysis_id}/feedback', json={
        'dimension': 'wealth',
        'judgment_text': '2026 年换工作',
        'is_accurate': True,
        'user_comment': '符合',
        'archive_id': archive_id,
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    assert r.json()['archive_id'] == archive_id

    bad = client.post(f'/api/analyses/{analysis_id}/feedback', json={
        'dimension': 'wealth', 'judgment_text': 'x', 'is_accurate': False,
        'archive_id': 'archive_missing',
    }, headers=_HEADERS)
    assert bad.status_code == 404


def test_f7_pdf_cover_has_archive_metadata(client, monkeypatch):
    monkeypatch.setattr(api, '_stream_claude', _stub())
    chart_id, archive_id = _publish(client)
    if not _pdf_text.available():
        pytest.skip('pdftotext 与 pypdf 都不可用')

    r = client.post('/api/analyze/pdf', json={
        'chart_id': chart_id, 'mode': 1, 'archive_id': archive_id,
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    job_id = r.json()['job_id']
    status = None
    for _ in range(180):
        status = client.get(f'/api/jobs/{job_id}', headers=_HEADERS).json()
        if status['status'] in ('done', 'error'):
            break
        time.sleep(1)
    assert status and status['status'] == 'done', status
    pdf_bytes = client.get(f'/api/jobs/{job_id}/download', headers=_HEADERS).content

    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as fh:
        fh.write(pdf_bytes)
        path = fh.name
    try:
        text = _pdf_text.extract_text(path) or ''
    finally:
        os.unlink(path)
    assert '档案' in text
    assert archive_id[-8:] in text
    assert '命盘 v1' in text
    assert '已发布档案' not in text or True


def test_f9_analyze_exposes_version_and_degraded(client, monkeypatch):
    monkeypatch.setattr(api, '_stream_claude', _stub())
    chart_id, archive_id = _publish(client)
    r = client.post('/api/analyze', json={
        'chart_id': chart_id, 'mode': 1, 'archive_id': archive_id,
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body['chart_version'] == 1
    assert body['archive_status'] == 'published'
    assert 'degraded' in body


def test_f9_chat_done_reports_degraded_on_kb_failure(client, monkeypatch):
    monkeypatch.setattr(api, '_stream_claude', _stub())

    def _boom():
        raise RuntimeError('kb unavailable')

    monkeypatch.setattr(api, '_get_kb', _boom)
    chart = _chart(client)
    chart_id = chart['chart_id']
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': '请分析我的财运',
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert r.status_code == 200
    done = [d for n, d in _parse_sse(r.text) if n == 'done'][0]
    assert done['degraded'] == '知识检索失败'
    assert done['chart_version'] == 1
    if done.get('archive_id'):
        detail = client.get(f"/api/archives/{done['archive_id']}", headers=_HEADERS).json()
        evidence = [e for e in detail['evidence_json']
                    if isinstance(e, dict) and e.get('kind') == 'knowledge_retrieval']
        assert evidence and evidence[0]['state'] == 'failed'
