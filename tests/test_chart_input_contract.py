#!/usr/bin/env python3
"""R-64 / R-56：排盘必须显式给性别；更新已有命盘不得被空载荷抹掉。

裁定来源：docs/acceptance/software-delivery/r13-2026-10-22/2026-11-26-codex-e541-adjudication.md
"""
from __future__ import annotations

import importlib.util
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

spec = importlib.util.spec_from_file_location('api_server', 'api_server.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

from fastapi.testclient import TestClient

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}
BASE = {'year': 1990, 'month': 5, 'day': 17, 'hour': 9, 'minute': 0, 'location': '北京'}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 'contract.db'))
    api.data_store.init_db()
    api.chart_cache._cache.clear()
    return TestClient(api.app)


def _chart_rows(client):
    r = client.get('/api/charts', headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()


# ---------- R-64：创建命盘必须显式给性别 ----------


@pytest.mark.parametrize('payload', [
    {**BASE},                       # 完全省略 gender
    {**BASE, 'gender': ''},         # 空串
    {**BASE, 'gender': 'Male'},     # 大小写不符
    {**BASE, 'gender': 'x'},
])
def test_chart_requires_explicit_gender(client, payload):
    r = client.post('/api/chart', json=payload, headers=_HEADERS)
    assert r.status_code == 422, r.text


def test_rejected_chart_writes_nothing(client):
    before = len(_chart_rows(client))
    assert client.post('/api/chart', json=BASE, headers=_HEADERS).status_code == 422
    after = _chart_rows(client)
    assert len(after) == before, f'被拒绝的请求不应落库：{after}'


def test_explicit_genders_keep_their_own_chart_id_and_direction(client):
    male = client.post('/api/chart', json={**BASE, 'gender': 'male'}, headers=_HEADERS)
    female = client.post('/api/chart', json={**BASE, 'gender': 'female'}, headers=_HEADERS)
    assert male.status_code == 200 and female.status_code == 200
    m, f = male.json(), female.json()
    assert m['chart_id'] != f['chart_id']
    assert m['dayun_summary']['direction'] != f['dayun_summary']['direction']
    # 复测同一显式输入：ID 与大运方向稳定
    again = client.post('/api/chart', json={**BASE, 'gender': 'male'}, headers=_HEADERS).json()
    assert again['chart_id'] == m['chart_id']
    assert again['dayun_summary']['direction'] == m['dayun_summary']['direction']


def test_candidates_endpoint_also_requires_gender(client):
    r = client.post('/api/chart/candidates', json=BASE, headers=_HEADERS)
    assert r.status_code == 422, r.text
    ok = client.post('/api/chart/candidates', json={**BASE, 'gender': 'male'}, headers=_HEADERS)
    assert ok.status_code == 200, ok.text


def test_solar_time_still_allows_omitted_gender(client):
    """裁定明确保留：/api/solar-time 只算时间，可省略性别。"""
    r = client.post('/api/solar-time', json={**BASE}, headers=_HEADERS)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body['adjusted_hour'] == 9 or body['adjusted_minute'] != 0


# ---------- R-56：部分更新不得清空已有内容 ----------


def _seed(client):
    chart = client.post('/api/chart', json={**BASE, 'gender': 'male'}, headers=_HEADERS).json()
    cid = chart['chart_id']
    stored = api.data_store.get_chart(cid)
    assert stored is not None
    return cid, stored


def test_save_with_only_chart_id_keeps_content_and_version(client):
    cid, stored = _seed(client)
    r = client.post('/api/charts/save', json={'chart_id': cid}, headers=_HEADERS)
    assert r.status_code == 200, r.text
    after = api.data_store.get_chart(cid)
    assert after['version'] == stored['version']
    assert after['birth_info'] == stored['birth_info']
    assert after['chart_data'] == stored['chart_data']
    assert after['name'] == stored['name']


def test_empty_objects_do_not_wipe_existing_chart(client):
    cid, stored = _seed(client)
    r = client.post('/api/charts/save', json={
        'chart_id': cid, 'name': '', 'birth_info': {}, 'chart_data': {},
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    after = api.data_store.get_chart(cid)
    assert after['birth_info'] == stored['birth_info']
    assert after['chart_data'] == stored['chart_data']
    assert after['name'] == stored['name']
    assert after['version'] == stored['version']


def test_rename_keeps_version_and_content(client):
    cid, stored = _seed(client)
    r = client.post('/api/charts/save', json={'chart_id': cid, 'name': '改个名字'}, headers=_HEADERS)
    assert r.status_code == 200, r.text
    after = api.data_store.get_chart(cid)
    assert after['name'] == '改个名字'
    assert after['version'] == stored['version']
    assert after['chart_data'] == stored['chart_data']


def test_partial_update_of_chart_data_bumps_version(client):
    cid, stored = _seed(client)
    new_chart = dict(stored['chart_data'])
    new_chart['note_marker'] = 'r56'
    r = client.post('/api/charts/save', json={'chart_id': cid, 'chart_data': new_chart}, headers=_HEADERS)
    assert r.status_code == 200, r.text
    after = api.data_store.get_chart(cid)
    assert after['version'] == stored['version'] + 1
    assert after['birth_info'] == stored['birth_info']
    old = api.data_store.get_chart_version(cid, stored['version'])
    assert old['chart_data'] == stored['chart_data']


def test_new_chart_without_data_is_rejected(client):
    r = client.post('/api/charts/save', json={'chart_id': 'brand-new-id'}, headers=_HEADERS)
    assert r.status_code == 422, r.text
    assert api.data_store.get_chart('brand-new-id') is None


def test_new_chart_with_data_is_created(client):
    r = client.post('/api/charts/save', json={
        'chart_id': 'explicit-new', 'name': '新盘',
        'birth_info': {'year': 1990, 'gender': 'male'},
        'chart_data': {'four_pillars': {'day': {'gan': '壬'}}},
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    assert r.json()['version'] == 1
    assert api.data_store.get_chart('explicit-new')['version'] == 1
