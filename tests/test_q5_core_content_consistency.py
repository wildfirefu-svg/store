#!/usr/bin/env python3
"""Q5 第二子句：正式版本结构化核心一致，措辞变化只允许发生在锚定解释。

goal line 234：`Q5 稳定与复用 | 下列 S1–S10 全部通过；正式版本的结构化核心内容保持一致。
措辞自然变化只允许发生在锚定解释，不得改变核心字段、条件和引用含义。`

S1–S10 由 `tests/test_stability_s*.py` 与
`docs/acceptance/software-delivery/r13-2026-10-22/stability-obligation-assertion-map.md` 覆盖；
本文件补第二半的三个可执行断言：

1. 已发布档案的结构化核心必须等于由**绑定命盘版本重算**的确定性分析
   （核心内容不来自模型措辞，模型只写正文）；
2. 修订换措辞（新增事实、正文改写）后，结构化核心与冻结的规则集/检索状态逐字节不变，
   只有正文措辞与事实层身份（H_facts）可以变；
3. 措辞若改变核心判断（旺衰翻转），必须被拒且不留下任何副作用。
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

from auto_analyzer import auto_analyze
from stub_text import stub_analysis_text

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}
_CORE_KEYS = ('local_analysis', 'judgments', 'wangshuai', 'pattern')


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 'q5core.db'))
    api.data_store.init_db()
    api.chart_cache._cache.clear()
    api._ARCHIVE_INFLIGHT.clear()
    return TestClient(api.app)


def _parse_sse(text):
    out = []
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
        if name:
            out.append((name, data))
    return out


def _stub():
    def fake_stream(chart, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}
        return
    return fake_stream


def _published(monkeypatch, client):
    monkeypatch.setattr(api, '_stream_claude', _stub())
    chart_id = client.post('/api/chart', json={
        'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male',
    }, headers=_HEADERS).json()['chart_id']
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': '请分析我的财运',
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    done = [d for n, d in _parse_sse(r.text) if n == 'done'][0]
    return chart_id, done['archive_id']


def _json(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False)


def _core(row):
    structured = row.get('structured_json') or {}
    return {key: _json(structured.get(key)) for key in _CORE_KEYS}


def _rule_set(row):
    return [
        {key: ev.get(key) for key in ('kind', 'version', 'topic')}
        for ev in (row.get('evidence_json') or [])
        if isinstance(ev, dict) and ev.get('kind') == 'rule_set'
    ]


def _publish_revision_with_narrative(client, chart_id, base_id, narrative):
    fact = client.post(f'/api/charts/{chart_id}/facts', json={
        'fact_type': 'career', 'fact_key': 'job_change_2027', 'fact_value': '2027 年换工作',
    }, headers=_HEADERS).json()['fact']['id']
    revision = client.post(f'/api/archives/{base_id}/revisions', json={
        'reason': '补充 2027 换工作事实', 'fact_ids': [fact],
    }, headers=_HEADERS).json()['revision']['id']
    return client.post(f'/api/archives/{base_id}/revisions/{revision}/publish', json={
        'narrative_text': narrative,
    }, headers=_HEADERS)


def test_published_core_equals_recomputed_analysis(monkeypatch, client):
    """核心内容由命盘版本决定，不由模型措辞决定。"""
    chart_id, archive_id = _published(monkeypatch, client)
    row = api.data_store.get_archive(archive_id)
    version = int(row['chart_version'])
    chart_row = api.data_store.get_chart_version(chart_id, version)
    assert chart_row and chart_row.get('chart_data'), '档案绑定的命盘版本必须可回读'

    recomputed = auto_analyze(chart_row['chart_data'])
    assert _json(row['structured_json']['local_analysis']) == _json(recomputed)
    # 核心判断确有内容可验，不是空壳
    assert recomputed['judgments'], '确定性分析必须给出判断'
    assert recomputed['wangshuai']['grade']
    assert recomputed['pattern']


def test_revision_with_new_wording_keeps_core_bytes(monkeypatch, client):
    """新增事实 + 正文改写：核心与冻结证据不变，措辞可变，旧版仍原样回读。"""
    chart_id, base_id = _published(monkeypatch, client)
    base = api.data_store.get_archive(base_id)
    alt_narrative = base['narrative_text'] + (
        '\n\n补充说明：以下展开以命局用神为纲，2027 年换工作后的节奏在文末单独说明。'
    )

    r = _publish_revision_with_narrative(client, chart_id, base_id, alt_narrative)
    assert r.status_code == 200, r.text
    new_id = r.json()['archive']['id']
    assert new_id != base_id
    new = api.data_store.get_archive(new_id)

    assert new['narrative_text'] == alt_narrative
    assert new['narrative_text'] != base['narrative_text'], '措辞确实变了'
    assert _core(new) == _core(base), '结构化核心不得随措辞或事实变化'
    assert new['chart_version'] == base['chart_version']
    assert _rule_set(new) == _rule_set(base), '冻结的规则集不得因措辞/事实变化'
    # T1/T2（r193 裁定 §2-1/§2-6）：修订发布继承基础档案冻结的证据快照与检索状态，
    # 与正式生成共用同一支撑门 —— 不再允许「修订版无证据快照」的缺口（residue R-24 已修）。
    def _kind(row, kind):
        return [ev for ev in (row['evidence_json'] or [])
                if isinstance(ev, dict) and ev.get('kind') == kind]

    base_retrieval = _kind(base, 'knowledge_retrieval')
    new_retrieval = _kind(new, 'knowledge_retrieval')
    assert base_retrieval and new_retrieval, '修订版必须继承检索快照'
    assert new_retrieval[0] == base_retrieval[0], '检索状态必须与基版一致'
    base_snapshot = _kind(base, 'evidence_snapshot')
    new_snapshot = _kind(new, 'evidence_snapshot')
    assert new_snapshot and base_snapshot
    assert new_snapshot[0]['items'] == base_snapshot[0]['items'], '证据快照必须继承'
    assert new['structured_json']['validation']['retrieval_state'] == base_retrieval[0]['state']
    assert new['condition_factors']['H_facts'] != base['condition_factors']['H_facts']

    old = api.data_store.get_archive(base_id)
    assert old['status'] == 'superseded'
    assert old['narrative_text'] == base['narrative_text'], '旧版正文冻结，不被新措辞覆盖'
    assert _core(old) == _core(base)


def test_wording_that_flips_core_judgment_is_rejected(monkeypatch, client):
    """措辞改变核心判断（旺衰翻转）→ 拒绝，且无副作用。"""
    chart_id, base_id = _published(monkeypatch, client)
    base = api.data_store.get_archive(base_id)
    grade = base['structured_json']['local_analysis']['wangshuai']['grade']
    assert grade in ('身旺', '身强', '偏旺', '从旺'), f'fixture 应落在偏强侧，实际 {grade}'

    r = _publish_revision_with_narrative(client, chart_id, base_id, '日主丁火，身弱。')
    assert r.status_code == 422, r.text
    payload = r.json()
    assert 'base_judgment_flip' in _json(payload), f'应命中旺衰翻转，实际 {payload}'

    after = api.data_store.get_archive(base_id)
    assert after == base, '拒绝后原档案必须逐字段不变'
