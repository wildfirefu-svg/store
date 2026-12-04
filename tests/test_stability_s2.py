#!/usr/bin/env python3
"""S2 稳定性：同义问句 / 反问 / 否定式提问 / 换主题的条件身份与复用边界（离线，零外呼）。

判据来源：目标 §8.2 S2。本文件钉住三条不变量：

1. **只有完全同形的条件才复用**：问句文本参与条件身份，因此同义改写、反问、否定式提问
   各自产生新条件、新档案，绝不复用他人档案（避免把 A 问句的结论当成 B 问句的答案）。
2. **复用是严格的**：同文重复请求复用同一档案，且不新增模型调用。
3. **新增条件不得改写既有档案**：新条件生成后，旧档案正文与状态保持不变。

模型由确定性桩提供，不产生任何付费调用。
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
def db_path(tmp_path, monkeypatch):
    path = str(tmp_path / 's2.db')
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


def test_s2_synonym_reverse_negation_and_topic_change_are_distinct_conditions(db_path, monkeypatch):
    calls, fake_stream = _stub_model()
    monkeypatch.setattr(api, '_stream_claude', fake_stream)
    client = _client()
    chart_id = _make_chart(client)

    # 1) 基线：首次提问 → 新档案
    base_msg = '请分析我的财运'
    first = _done(_chat(client, chart_id, base_msg))
    assert first['reused'] is False and first['archive_id']
    base_archive = first['archive_id']
    base_detail = client.get(f'/api/archives/{base_archive}', headers=_HEADERS).json()
    assert base_detail['status'] == 'published'
    base_text = base_detail['narrative_text']
    assert len(calls) == 1
    # S2-1 基线快照：后续同义/反问/否定提问都不得动基础盘
    _chart_row = api.data_store.get_chart(chart_id)
    _chart_frozen = {k: _chart_row[k] for k in
                     ('chart_id', 'name', 'birth_info', 'chart_data', 'version')}
    _chart_data_frozen = api.data_store.get_chart_version(chart_id, 1)['chart_data']
    _birth_frozen = api.data_store.get_archive(base_archive)['condition_factors']['A_birth']
    _chart_sha_frozen = api.data_store.get_archive(base_archive)[
        'condition_factors']['C_chart_content']['chart_sha256']

    # 2) 同文重复 → 严格复用，不新增调用
    again = _done(_chat(client, chart_id, base_msg))
    assert again['reused'] is True
    assert again['archive_id'] == base_archive
    assert len(calls) == 1, '同文重复请求不得再次调用模型'

    # 3) 同义改写 → 新条件、新档案（不得复用别人的结论）
    synonym = _done(_chat(client, chart_id, '帮我看看财运怎么样'))
    assert synonym['reused'] is False, '同义问句与原文条件不同，必须生成新档案而不是复用'
    assert synonym['archive_id'] != base_archive
    assert len(calls) == 2

    # 4) 反问式 → 新条件、新档案
    rhetorical = _done(_chat(client, chart_id, '我的财运难道真的不好吗？'))
    assert rhetorical['reused'] is False
    assert rhetorical['archive_id'] not in (base_archive, synonym['archive_id'])
    assert len(calls) == 3

    # 5) 否定式（换了主题域）→ 新条件、新档案
    negated = _done(_chat(client, chart_id, '不要只看财运，也说说我的事业'))
    assert negated['reused'] is False
    assert negated['archive_id'] not in (base_archive, synonym['archive_id'],
                                         rhetorical['archive_id'])
    assert len(calls) == 4

    # 6) 既有档案不被新条件改写
    after = client.get(f'/api/archives/{base_archive}', headers=_HEADERS).json()
    assert after['status'] == 'published'
    assert after['narrative_text'] == base_text, '新增条件不得改写既有归档正文'
    for archive_id in {synonym['archive_id'], rhetorical['archive_id'], negated['archive_id']}:
        detail = client.get(f'/api/archives/{archive_id}', headers=_HEADERS).json()
        assert detail['status'] == 'published'
        assert detail['narrative_text'].strip()

    # 7) 四条条件身份互不相同（同一命主、同一模型配置）
    keys = set()
    for archive_id in (base_archive, synonym['archive_id'], rhetorical['archive_id'],
                       negated['archive_id']):
        row = api.data_store.get_archive(archive_id)
        assert row and row.get('condition_key')
        keys.add(row['condition_key'])
    assert len(keys) == 4, f'四个不同问句必须对应四个条件身份，实际 {len(keys)}'

    # 8) S2-1 基础盘不翻转：换问法只应改变「问句/请求层」，不得重算或改写基础命盘
    chart_now = api.data_store.get_chart(chart_id)
    assert chart_now is not None
    assert {k: chart_now[k] for k in _chart_frozen} == _chart_frozen, (
        '换问法不得改写基础盘行（出生资料/命盘内容/当前版本）'
    )
    versions = api.data_store.list_chart_versions(chart_id)
    assert [v['version'] for v in versions] == [1], (
        f'换问法不得产生新 chart_version，实际 {[v["version"] for v in versions]}'
    )
    assert api.data_store.get_chart_version(chart_id, 1)['chart_data'] == _chart_data_frozen
    for archive_id in (base_archive, synonym['archive_id'], rhetorical['archive_id'],
                       negated['archive_id']):
        factors = api.data_store.get_archive(archive_id)['condition_factors']
        assert factors['A_birth'] == _birth_frozen, '换问法不得改变 A_birth 身份组'
        assert factors['C_chart_content']['chart_sha256'] == _chart_sha_frozen, (
            '换问法不得改变 C_chart_content 的命盘指纹'
        )


def test_s2_topic_change_does_not_reuse_other_topic_archive(db_path, monkeypatch):
    """换主题（财运 → 婚姻）必须另建档案；跨主题复用属于错配。"""
    calls, fake_stream = _stub_model()
    monkeypatch.setattr(api, '_stream_claude', fake_stream)
    client = _client()
    chart_id = _make_chart(client)

    wealth = _done(_chat(client, chart_id, '请分析我的财运'))
    assert wealth['reused'] is False and len(calls) == 1

    marriage = _done(_chat(client, chart_id, '请分析我的婚姻'))
    assert marriage['reused'] is False, '不同主题不得复用其他主题的已发布档案'
    assert marriage['archive_id'] != wealth['archive_id']
    assert len(calls) == 2

    marriage_now = _done(_chat(client, chart_id, '请分析我的婚姻'))
    assert marriage_now['reused'] is True
    assert marriage_now['archive_id'] == marriage['archive_id']
    assert len(calls) == 2, '同主题同文重复请求不得再次调用模型'
