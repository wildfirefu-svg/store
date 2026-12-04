#!/usr/bin/env python3
"""M1 交付：同一份出生资料与固定条件，跨重启/跨聊天-页面-PDF 读取同一份已校验发布档案。

离线固定内容口径：模型由确定性桩提供，不产生任何付费调用。
真实 provider 的 M1 复验（DeepSeek/Anthropic）仍待模型预算授权，见 residue R-P09-1。
"""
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
def db_path(tmp_path, monkeypatch):
    path = str(tmp_path / 'm1.db')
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


def _reply(events):
    replies = [d['text'] for n, d in events if n == 'reply' and isinstance(d, dict)]
    return replies[-1] if replies else ''


def _render_pdf(client, chart_id, archive_id, mode=1):
    r = client.post('/api/analyze/pdf', json={
        'chart_id': chart_id, 'mode': mode, 'archive_id': archive_id,
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    job_id = r.json()['job_id']
    status = None
    for _ in range(200):
        status = client.get(f'/api/jobs/{job_id}', headers=_HEADERS).json()
        if status['status'] in ('done', 'error'):
            break
        time.sleep(0.2)
    assert status and status['status'] == 'done', status
    pdf_bytes = client.get(f'/api/jobs/{job_id}/download', headers=_HEADERS).content
    assert pdf_bytes[:4] == b'%PDF'
    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as fh:
        fh.write(pdf_bytes)
        path = fh.name
    try:
        return _pdf_text.extract_text(path) or ''
    finally:
        os.unlink(path)


def test_m1_cross_entry_single_published_archive(db_path, monkeypatch):
    calls, fake_stream = _stub_model()
    monkeypatch.setattr(api, '_stream_claude', fake_stream)
    client = _client()
    chart_id = _make_chart(client)

    # 1) 聊天入口：生成 → 校验 → 发布
    first = _chat(client, chart_id, '请分析我的财运')
    done1 = _done(first)
    assert done1['reused'] is False and done1['archive_id']
    archive_id = done1['archive_id']
    narrative = _reply(first)
    assert narrative.strip()
    assert len(calls) == 1

    # 2) 档案详情：可回读发布内容、结构化结论与证据
    detail = client.get(f'/api/archives/{archive_id}', headers=_HEADERS).json()
    assert detail['status'] == 'published'
    assert detail['narrative_text'] == narrative
    structured = detail['structured_json']['local_analysis']
    assert structured
    assert detail['evidence_json']

    # 3) 页面入口：报告页自动绑定同一 archive_id（发布时写账）
    reports = client.get(f'/api/charts/{chart_id}/reports/archives', headers=_HEADERS).json()
    bound = [v for v in reports.values() if v.get('archive_id') == archive_id]
    assert bound, reports
    assert bound[0]['content'] == narrative

    page = client.post('/api/analyze', json={
        'chart_id': chart_id, 'mode': 1, 'archive_id': archive_id,
    }, headers=_HEADERS)
    assert page.status_code == 200 and page.json()['archive_id'] == archive_id
    assert '日主' in page.json()['report']
    assert len(calls) == 1, '页面入口复用已发布内容，不得新增模型调用'

    # 4) PDF 入口：同一档案快照（提取文本验证）
    if not _pdf_text.available():
        pytest.skip('pdftotext 与 pypdf 都不可用，跳过 PDF 正文一致性')
    pdf_text = _render_pdf(client, chart_id, archive_id)
    day = (detail['structured_json']['local_analysis'].get('day') or {})
    if day.get('gan'):
        assert day['gan'] in pdf_text
    assert '日主' in pdf_text
    assert len(calls) == 1, 'PDF 导出复用已发布内容，不得新增模型调用'

    # 5) 模拟进程重启：清空进程内缓存后重新建客户端，只读数据库
    api._ARCHIVE_INFLIGHT.clear()
    client2 = _client()
    again = _chat(client2, chart_id, '请分析我的财运')
    done2 = _done(again)
    assert done2['reused'] is True
    assert done2['archive_id'] == archive_id
    assert _reply(again) == narrative
    assert len(calls) == 1, '重启后同条件不得再次调用模型'

    # 6) 修订提案：记录原因/事实，不改已发布正文与状态
    rev = client2.post(f'/api/archives/{archive_id}/revisions', json={
        'reason': '用户补充：今年刚换工作', 'fact_ids': [],
    }, headers=_HEADERS)
    assert rev.status_code in (200, 201), rev.text
    after = client2.get(f'/api/archives/{archive_id}', headers=_HEADERS).json()
    assert after['status'] == 'published'
    assert after['narrative_text'] == narrative
    revisions = client2.get(f'/api/archives/{archive_id}/revisions', headers=_HEADERS).json()['revisions']
    assert len(revisions) == 1 and revisions[0]['reason']

    # 7) 新增咨询事实：新条件 → 新候选发布，旧版仍可回读
    fact = client2.post(f'/api/charts/{chart_id}/facts', json={
        'fact_type': 'career', 'fact_key': 'job_change_2026',
        'fact_value': '2026 年换工作',
    }, headers=_HEADERS)
    assert fact.status_code == 200, fact.text
    third = _chat(client2, chart_id, '请分析我的财运')
    done3 = _done(third)
    assert done3['reused'] is False
    assert done3['archive_id'] != archive_id
    assert len(calls) == 2

    old = client2.get(f'/api/archives/{archive_id}', headers=_HEADERS).json()
    assert old['status'] == 'published' and old['narrative_text'] == narrative
    old_page = client2.post('/api/analyze', json={
        'chart_id': chart_id, 'mode': 1, 'archive_id': archive_id,
    }, headers=_HEADERS)
    assert old_page.status_code == 200

    # 8) 旧版重复导出：正文与该档案一致（允许导出时间等元数据差异）
    pdf_again = _render_pdf(client2, chart_id, archive_id)
    assert pdf_again == pdf_text, '同一档案重复导出的正文不一致'
