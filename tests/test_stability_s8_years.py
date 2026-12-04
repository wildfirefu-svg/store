"""S8 补测：真实年份段（1900/1950/2000/2024）下的条件因子影响面。

已由 e182（同条件维度的逐组 diff）与 e188/e189（修订影响面）覆盖五个维度；
本文件只补「真实年份跨度」这一残留：不同出生年份必须是 A_birth 与
C_chart_content 变，而 D_knowledge / E_prompt_model / F_memory / G_request /
H_facts 对同一提问、同一主题、同一模式**必须不变**。
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys

import pytest
from fastapi.testclient import TestClient

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def _load_api(tmp_path, monkeypatch):
    monkeypatch.setenv('LOCALAPPDATA', str(tmp_path / 'localappdata'))
    spec = importlib.util.spec_from_file_location('api_server', os.path.join(ROOT, 'api_server.py'))
    api = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(api)
    api.data_store.DB_PATH = str(tmp_path / 's8y.db')
    api.data_store.init_db()
    return api


def _stub(api, monkeypatch):
    def fake_stream(chart, msg, system_prompt=None, **kw):
        gan = (chart.get('day_master') or {}).get('gan', '')
        text = (
            f'日主{gan}是本命核心，命局层次清晰。'
            '事业方面宜稳中求进，财运方面以正财为主、偏财为辅。'
            '健康方面注意作息与情绪调节。'
            '感情方面重在沟通与包容，遇事不宜急躁。'
            '整体判断：格局可成，行运助身之时更能发挥。'
        )
        yield {'type': 'text_delta', 'text': text}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}
    monkeypatch.setattr(api, '_stream_claude', fake_stream)


def _sse(text):
    out = []
    for block in text.split('\n\n'):
        if not block.strip():
            continue
        ev = data = None
        for line in block.splitlines():
            if line.startswith('event:'):
                ev = line[6:].strip()
            elif line.startswith('data:'):
                try:
                    data = json.loads(line[5:].strip())
                except json.JSONDecodeError:
                    data = None
        if ev:
            out.append((ev, data))
    return out


YEARS = (1900, 1950, 2000, 2024)


def _make_chart(client, year):
    resp = client.post('/api/chart', json={
        'year': year, 'month': 6, 'day': 15, 'hour': 10, 'gender': 'male',
        'location': 'Beijing',
    })
    assert resp.status_code == 200, resp.text
    return resp.json()['chart_id']


def _identity(api, client, chart_id, message='请分析我的事业'):
    resp = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': message,
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    })
    events = _sse(resp.text)
    done = [d for name, d in events if name == 'done'][0]
    key = done.get('condition_key')
    assert key, done
    row = api.data_store.get_archive_by_condition(key, status='published')
    assert row is not None, f'no published archive for {key}'
    raw = row.get('condition_factors')
    factors = json.loads(raw) if isinstance(raw, str) else (raw or {})
    assert factors, row
    return key, factors


def test_s8_years_keep_knowledge_prompt_request_groups_fixed(tmp_path, monkeypatch):
    api = _load_api(tmp_path, monkeypatch)
    _stub(api, monkeypatch)
    client = TestClient(api.app)

    groups = {}
    for year in YEARS:
        cid = _make_chart(client, year)
        key, factors = _identity(api, client, cid)
        groups[year] = {'key': key, 'factors': factors}

    # 每个年份的条件身份互不相同（A_birth / C_chart_content 必然不同）
    keys = [groups[y]['key'] for y in YEARS]
    assert len(set(keys)) == len(YEARS), keys

    # C 层（命盘内容）必须逐年份不同；A 层（出生）也必然不同
    chart_shas = {groups[y]['factors']['C_chart_content']['chart_sha256'] for y in YEARS}
    assert len(chart_shas) == len(YEARS)

    # D/E/F/G/H 五组对同提问同模式必须完全一致（与出生年份无关）
    for group in ('D_knowledge', 'E_prompt_model', 'F_memory', 'G_request', 'H_facts'):
        values = {json.dumps(groups[y]['factors'][group], sort_keys=True, ensure_ascii=False) for y in YEARS}
        assert len(values) == 1, (group, values)


def test_s8_years_reuse_is_per_condition_not_per_year(tmp_path, monkeypatch):
    api = _load_api(tmp_path, monkeypatch)
    _stub(api, monkeypatch)
    client = TestClient(api.app)

    calls = {'n': 0}
    orig = api._stream_claude

    def counted(*a, **kw):
        calls['n'] += 1
        yield from orig(*a, **kw)

    monkeypatch.setattr(api, '_stream_claude', counted)

    cid = _make_chart(client, 1900)
    _identity(api, client, cid)
    first = calls['n']
    assert first == 1

    # 同条件重复：复用，不新增调用
    _identity(api, client, cid)
    assert calls['n'] == first

    # 换年份：条件不同 → 必然新生成一次
    cid2 = _make_chart(client, 2024)
    _identity(api, client, cid2)
    assert calls['n'] == first + 1
