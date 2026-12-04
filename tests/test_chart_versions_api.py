#!/usr/bin/env python3
"""P01：F2 命盘版本 API——旧版本原样读回（S7 之上的 API 面）。

GET /api/charts/{id}/versions 列出版本与当前标记；
GET /api/charts/{id}/versions/{v} 按版本读回不可变命盘内容。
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

import data_store  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}

_BIRTH = {'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'minute': 0,
          'gender': 'male', 'location': 'Beijing'}


def _chart_data(year=1993):
    from bazi_calculator import compute_chart
    return json.loads(json.dumps(
        compute_chart(year, 7, 15, 14, 0, 'male', 'Beijing', False), default=str))


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 'f2.db'))
    api.data_store.init_db()
    return TestClient(api.app)


def _seed_two_versions(chart_id='c-f2'):
    b1 = dict(_BIRTH)
    b2 = dict(_BIRTH, year=1994)
    v1 = api.data_store.save_chart(
        chart_id, '命主V1', b1,
        {'four_pillars': {'day': {'gan': '甲', 'zhi': '子'}}, 'birth_info': dict(b1)})
    v2 = api.data_store.save_chart(
        chart_id, '命主V2', b2,
        {'four_pillars': {'day': {'gan': '乙', 'zhi': '丑'}}, 'birth_info': dict(b2)})
    assert v2 == 2
    return chart_id


def test_versions_list_marks_current(client):
    chart_id = _seed_two_versions()
    r = client.get(f'/api/charts/{chart_id}/versions', headers=_HEADERS)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body['current_version'] == 2
    versions = {v['version']: v for v in body['versions']}
    assert set(versions) == {1, 2}
    assert versions[2]['is_current'] is True
    assert versions[1]['is_current'] is False


def test_version_detail_reads_back_immutable_content(client):
    chart_id = _seed_two_versions()
    v1 = client.get(f'/api/charts/{chart_id}/versions/1', headers=_HEADERS).json()
    v2 = client.get(f'/api/charts/{chart_id}/versions/2', headers=_HEADERS).json()
    assert v1['is_current'] is False and v2['is_current'] is True
    assert v1['chart_data']['birth_info']['year'] == 1993
    assert v2['chart_data']['birth_info']['year'] == 1994
    assert v1['chart_data']['four_pillars']['day']['gan'] == '甲'
    assert v2['chart_data']['four_pillars']['day']['gan'] == '乙'
    assert v1['content_hash'] != v2['content_hash']


def test_version_missing_and_chart_missing(client):
    chart_id = _seed_two_versions()
    r = client.get(f'/api/charts/{chart_id}/versions/9', headers=_HEADERS)
    assert r.status_code == 404
    r = client.get('/api/charts/c-not-exist/versions', headers=_HEADERS)
    assert r.status_code == 404
