#!/usr/bin/env python3
"""S3-2：服务端「当前年份」不得悄悄重算基础盘或改变条件身份。

plan §8.2 S3 要求「重启和服务端当前年份不悄悄重算基础盘」有断言级证据。
现有 test_stability_s3.py / test_stability_s3_process.py 只证明复用中
chart_data/chart_version 不被重算，没有伪造跨年时钟。这里把 api_server.date
换成一个返回「下一年」的假日期，再请求同一条件：

- 条件身份与已发布档案不变（同 condition_key / 同 archive_id / reused=True）；
- 基础盘行与版本不被重写（chart_data 逐字节相等、chart_versions 不新增）；
- 不新增模型调用、不新增档案、created_at/published_at 不被刷写；
- 条件因子不含任何服务端当前时间字段（A_birth 的出生年除外、chat 的 period 为空）。
"""
import datetime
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
_MESSAGE = '请分析我的事业'


class _NextYearDate(datetime.date):
    """模拟「服务器时钟已到 2027 年」，其余 date 语义保持真实。"""

    @classmethod
    def today(cls):
        return cls(2027, 6, 15)


@pytest.fixture()
def db_path(tmp_path, monkeypatch):
    path = str(tmp_path / 's3_year.db')
    monkeypatch.setattr(api.data_store, 'DB_PATH', path)
    api.data_store.init_db()
    api.chart_cache._cache.clear()
    api._ARCHIVE_INFLIGHT.clear()
    return path


def _client():
    return TestClient(api.app)


def _chart(client, monkeypatch, calls):
    def fake_stream(chart_arg, msg, system_prompt=None):
        calls['n'] += 1
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart_arg)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', fake_stream)
    r = client.post('/api/chart', json={
        'year': 1987, 'month': 3, 'day': 21, 'hour': 6, 'gender': 'female',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()['chart_id']


def _parse_done(text):
    for block in text.split('\n\n'):
        if not block.strip():
            continue
        name = data = None
        for line in block.splitlines():
            if line.startswith('event:'):
                name = line[len('event:'):].strip()
            elif line.startswith('data:'):
                try:
                    data = json.loads(line[len('data:'):].strip())
                except json.JSONDecodeError:
                    data = None
        if name == 'done':
            return data
    raise AssertionError('no done event')


def _chat(client, chart_id):
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': _MESSAGE,
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert r.status_code == 200
    return _parse_done(r.text)


def _snapshot(db_path, chart_id, archive_id):
    conn = sqlite3.connect(db_path)
    try:
        chart = conn.execute(
            'SELECT chart_id, chart_data FROM charts WHERE chart_id=?', (chart_id,)
        ).fetchone()
        versions = conn.execute(
            'SELECT COUNT(*), MAX(version) FROM chart_versions WHERE chart_id=?', (chart_id,)
        ).fetchone()
        archive = conn.execute(
            'SELECT condition_key, condition_factors, created_at, published_at, status'
            ' FROM analysis_archives WHERE id=?', (archive_id,)
        ).fetchone()
        archives = conn.execute('SELECT COUNT(*) FROM analysis_archives').fetchone()[0]
        requests = conn.execute('SELECT COUNT(*) FROM model_requests').fetchone()[0]
        return {
            'chart_version': versions[1],
            'chart_data': chart[1],
            'chart_versions': versions[0],
            'condition_key': archive[0],
            'condition_factors': json.loads(archive[1] or '{}'),
            'created_at': archive[2],
            'published_at': archive[3],
            'status': archive[4],
            'archives': archives,
            'requests': requests,
        }
    finally:
        conn.close()


def test_server_year_rollover_does_not_recompute_base_chart(db_path, monkeypatch):
    calls = {'n': 0}
    client = _client()
    chart_id = _chart(client, monkeypatch, calls)
    first = _chat(client, chart_id)
    assert calls['n'] == 1 and first['archive_id'], first
    before = _snapshot(db_path, chart_id, first['archive_id'])
    assert before['status'] == 'published'
    assert before['archives'] == 1 and before['requests'] == 1

    # 服务器时钟跨到 2027：仍必须命中同一持久版本，基础盘不得重算
    monkeypatch.setattr(api, 'date', _NextYearDate)
    assert api.date.today().year == 2027

    # 负向护栏：复用路径一旦偷偷重算基础盘，compute_chart 必被调用 → 直接失败
    def _no_recompute(*args, **kwargs):
        raise AssertionError('复用路径不得重新 compute_chart')

    monkeypatch.setattr(api, 'compute_chart', _no_recompute)
    second = _chat(client, chart_id)

    assert second['archive_id'] == first['archive_id'], '跨年后必须复用已发布版本'
    assert second['condition_key'] == first['condition_key']
    assert second['reused'] is True, f'跨年后不得重新生成: {second}'
    assert calls['n'] == 1, '跨年后不得产生新的模型调用'
    after = _snapshot(db_path, chart_id, first['archive_id'])
    assert after['chart_data'] == before['chart_data'], '基础盘 chart_data 不得被当前年份重算'
    assert after['chart_version'] == before['chart_version']
    assert after['chart_versions'] == before['chart_versions'], '不得新增 chart_version'
    assert after['condition_key'] == before['condition_key'], '服务端当前年份不得进入条件身份'
    assert after['condition_factors'] == before['condition_factors']
    assert 'current_year' not in (after['condition_factors'] or {}), '条件因子不得混入服务端当前年份'
    assert after['created_at'] == before['created_at'], '复用不得刷写档案时间'
    assert after['published_at'] == before['published_at']
    assert after['archives'] == before['archives'] == 1
    assert after['requests'] == before['requests'], '不得新增 model_requests'


def test_condition_identity_is_stable_across_two_server_years(db_path, monkeypatch):
    calls = {'n': 0}
    client = _client()
    chart_id = _chart(client, monkeypatch, calls)
    first = _chat(client, chart_id)
    assert first['archive_id'] and calls['n'] == 1
    before = _snapshot(db_path, chart_id, first['archive_id'])

    monkeypatch.setattr(api, 'date', _NextYearDate)
    second = _chat(client, chart_id)
    archive_after = _snapshot(db_path, chart_id, first['archive_id'])

    assert second['condition_key'] == before['condition_key']
    assert archive_after['condition_key'] == before['condition_key']
    assert archive_after['condition_factors'] == before['condition_factors']
    # chat 条件不携带目标年份；period 为空，A_birth 只含出生资料
    assert archive_after['condition_factors'].get('period') in (None, '')
    assert archive_after['condition_factors']['A_birth']['year'] == 1987
    assert calls['n'] == 1
