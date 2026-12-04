#!/usr/bin/env python3
"""S7：出生资料/命盘内容变化生成新 chart_version，旧档案绑定旧版本、不被改写。"""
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
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 'versions.db'))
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


def _chart(client, year=1993, month=7, day=15, hour=14):
    r = client.post('/api/chart', json={
        'year': year, 'month': month, 'day': day, 'hour': hour, 'gender': 'male',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()


def _chat(client, chart_id, message='请分析我的财运'):
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': message,
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return _parse_sse(r.text)


def _save(client, chart_id, birth_info, chart_data):
    r = client.post('/api/charts/save', json={
        'chart_id': chart_id, 'name': '命主', 'birth_info': birth_info, 'chart_data': chart_data,
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text


def test_save_same_content_keeps_version(client):
    birth = {'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male', 'location': 'Beijing'}
    chart = {'four_pillars': {'day': {'gan': '甲'}}, 'x': 1}
    assert api.data_store.save_chart('c_same', 'n', birth, chart) == 1
    assert api.data_store.save_chart('c_same', 'n', birth, chart) == 1
    assert len(api.data_store.list_chart_versions('c_same')) == 1


def test_content_change_creates_new_immutable_version(client):
    birth = {'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male', 'location': 'Beijing'}
    chart1 = {'four_pillars': {'day': {'gan': '甲'}}}
    chart2 = {'four_pillars': {'day': {'gan': '乙'}}}
    assert api.data_store.save_chart('c_ver', 'n', birth, chart1) == 1
    assert api.data_store.save_chart('c_ver', 'n', birth, chart2) == 2
    # 旧版本内容保持不可变
    v1 = api.data_store.get_chart_version('c_ver', 1)
    assert v1['chart_data'] == chart1
    cur = api.data_store.get_chart('c_ver')
    assert cur['version'] == 2 and cur['chart_data'] == chart2


def test_old_archive_keeps_old_chart_version(client, monkeypatch):
    monkeypatch.setattr(api, '_stream_claude', _stub())
    old_chart = _chart(client)
    chart_id = old_chart['chart_id']
    first = _chat(client, chart_id)
    done1 = [d for n, d in first if n == 'done'][0]
    archive_id = done1['archive_id']
    assert archive_id

    detail = client.get(f'/api/archives/{archive_id}', headers=_HEADERS).json()
    assert detail['chart_version'] == 1

    # 改出生资料 → 新 chart_version（同 chart_id 不允许原地改旧内容）
    new_chart = _chart(client, year=1994, month=3, day=2, hour=8)
    _save(client, chart_id, {
        'year': 1994, 'month': 3, 'day': 2, 'hour': 8, 'minute': 0,
        'gender': 'male', 'location': 'Beijing',
    }, new_chart)

    row = api.data_store.get_chart(chart_id)
    assert row['version'] == 2
    assert row['chart_data'] == new_chart
    assert api.data_store.get_chart_version(chart_id, 1)['chart_data'] == old_chart

    # 旧档案仍按旧命盘渲染，不被新出生资料改写
    resolved = api._chart_for_archive(chart_id, detail)
    assert resolved == old_chart

    old_page = client.post('/api/analyze', json={
        'chart_id': chart_id, 'mode': 1, 'archive_id': archive_id,
    }, headers=_HEADERS)
    assert old_page.status_code == 200, old_page.text
    current_page = client.post('/api/analyze', json={
        'chart_id': chart_id, 'mode': 1,
    }, headers=_HEADERS)
    assert current_page.status_code == 200
    assert old_page.json()['report'] != current_page.json()['report']

    # 新条件的分析产生新档案并绑定版本 2
    second = _chat(client, chart_id)
    done2 = [d for n, d in second if n == 'done'][0]
    assert done2['reused'] is False
    assert done2['archive_id'] and done2['archive_id'] != archive_id
    detail2 = client.get(f"/api/archives/{done2['archive_id']}", headers=_HEADERS).json()
    assert detail2['chart_version'] == 2
