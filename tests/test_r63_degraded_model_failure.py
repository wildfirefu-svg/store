#!/usr/bin/env python3
"""R-63：模型调用失败必须出现在 done.degraded，且与检索失败原因并存。

缺陷现场见 evidence/e540-raw（模型不可达时正文写「AI 服务暂不可用」，
但 done.degraded 为空字符串），修复后两条原因都要能被机器读到。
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

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}
_BIRTH = {
    'year': 1990, 'month': 5, 'day': 17, 'hour': 9, 'minute': 0,
    'gender': 'male', 'location': '北京',
}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 'r63.db'))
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
                name = line.split(':', 1)[1].strip()
            elif line.startswith('data:'):
                data = line.split(':', 1)[1].strip()
        if name:
            events.append((name, data))
    return events


def _failing_stream(*_args, **_kwargs):
    yield {'type': 'error', 'text': '[WinError 10061] 目标计算机积极拒绝'}


def _chart(client):
    r = client.post('/api/chart', json=_BIRTH)
    assert r.status_code == 200, r.text
    return r.json()['chart_id']


def _done(client, chart_id):
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': '请分析我的财运',
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    raws = [d for n, d in _parse_sse(r.text) if n == 'done']
    assert raws, r.text[:2000]
    return json.loads(raws[0])


def test_model_failure_sets_done_degraded(client, monkeypatch):
    monkeypatch.setattr(api, '_stream_claude', _failing_stream)
    done = _done(client, _chart(client))
    assert done['degraded'] == '模型调用失败'


def test_model_and_kb_failure_both_reported(client, monkeypatch):
    monkeypatch.setattr(api, '_stream_claude', _failing_stream)

    def _boom():
        raise RuntimeError('kb unavailable')

    monkeypatch.setattr(api, '_get_kb', _boom)
    done = _done(client, _chart(client))
    parts = done['degraded'].split('；')
    assert '模型调用失败' in parts
    assert '知识检索失败' in parts


def test_healthy_stream_reports_no_degraded(client, monkeypatch):
    def _ok(*_args, **_kwargs):
        yield {'type': 'text_delta', 'text': '日主壬水。'}

    monkeypatch.setattr(api, '_stream_claude', _ok)
    done = _done(client, _chart(client))
    assert done['degraded'] == ''
