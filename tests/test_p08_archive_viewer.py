#!/usr/bin/env python3
"""P08：档案查看入口（历史版读取）— 列表/详情端点与页面、PDF 同源取数。"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

spec = importlib.util.spec_from_file_location('api_server', 'api_server.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

import _pdf_text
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
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 'viewer.db'))
    api.data_store.init_db()
    api._ARCHIVE_INFLIGHT.clear()
    return TestClient(api.app)


def _make_chart(client, year=1993, month=7, day=15, hour=14):
    r = client.post('/api/chart', json={
        'year': year, 'month': month, 'day': day, 'hour': hour, 'gender': 'male',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()['chart_id']


def _stub_model():
    calls = []

    def fake_stream(chart, msg, system_prompt=None):
        calls.append(msg)
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}
        return

    return calls, fake_stream


def _chat(client, chart_id, message):
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': message,
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return _parse_sse(r.text)


def _publish_one(client, monkeypatch):
    calls, fake = _stub_model()
    monkeypatch.setattr(api, '_stream_claude', fake)
    chart_id = _make_chart(client)
    events = _chat(client, chart_id, '请分析我的财运')
    done = [d for n, d in events if n == 'done'][0]
    assert done['archive_id']
    return chart_id, done['archive_id'], calls


def test_archive_detail_serves_published_version(client, monkeypatch):
    chart_id, archive_id, _ = _publish_one(client, monkeypatch)

    r = client.get(f'/api/archives/{archive_id}', headers=_HEADERS)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body['id'] == archive_id
    assert body['chart_id'] == chart_id
    assert body['status'] == 'published'
    assert body['narrative_text']
    assert body['structured_json'].get('local_analysis')
    assert body['evidence_json']


def test_archive_detail_404_for_unknown_id(client):
    r = client.get('/api/archives/archive_missing', headers=_HEADERS)
    assert r.status_code == 404


def test_archive_list_can_include_history_statuses(client, monkeypatch):
    chart_id, archive_id, _ = _publish_one(client, monkeypatch)

    published = client.get('/api/archives', params={'chart_id': chart_id}, headers=_HEADERS).json()
    assert [a['id'] for a in published['archives']] == [archive_id]

    everything = client.get('/api/archives', params={'chart_id': chart_id, 'status': ''},
                            headers=_HEADERS).json()
    assert archive_id in [a['id'] for a in everything['archives']]


def test_page_report_and_pdf_read_archive_conclusions(client, monkeypatch):
    chart_id, archive_id, _ = _publish_one(client, monkeypatch)
    detail = client.get(f'/api/archives/{archive_id}', headers=_HEADERS).json()

    page = client.post('/api/analyze', json={
        'chart_id': chart_id, 'mode': 1, 'archive_id': archive_id,
    }, headers=_HEADERS)
    assert page.status_code == 200, page.text
    assert page.json()['archive_id'] == archive_id

    if not _pdf_text.available():
        pytest.skip('pdftotext 与 pypdf 都不可用，跳过 PDF 提取文本比对')

    pdf = client.post('/api/analyze/pdf', json={
        'chart_id': chart_id, 'mode': 1, 'archive_id': archive_id,
    }, headers=_HEADERS)
    assert pdf.status_code == 200, pdf.text
    job_id = pdf.json()['job_id']

    status = None
    for _ in range(150):
        status = client.get(f'/api/jobs/{job_id}', headers=_HEADERS).json()
        if status['status'] in ('done', 'error'):
            break
        time.sleep(0.2)
    assert status and status['status'] == 'done', status

    pdf_bytes = client.get(f'/api/jobs/{job_id}/download', headers=_HEADERS).content
    assert pdf_bytes[:4] == b'%PDF'
    import tempfile
    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as fh:
        fh.write(pdf_bytes)
        pdf_path = fh.name
    try:
        text = _pdf_text.extract_text(pdf_path) or ''
    finally:
        os.unlink(pdf_path)
    day = detail['structured_json']['local_analysis'].get('day') or {}
    if day.get('gan'):
        assert day['gan'] in text, f'PDF 未包含档案结构化结论日主 {day["gan"]}'
    assert '日主' in text
