#!/usr/bin/env python3
"""P05：规则来源可定位、检索状态可区分（缺失/空/失败/冲突）。

目标文档 §7 P05：每条重要判断可定位到规则/来源/适用条件/反证据；
检索 empty 与 retrieval failed 必须区分，失败不能默认为“无反证”。
"""
import importlib.util
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import auto_analyzer
import rule_registry
from bazi_calculator import compute_chart
from analysis_conditions import build_condition_factors, compute_condition_key

spec = importlib.util.spec_from_file_location('api_server', 'api_server.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

from fastapi.testclient import TestClient

from stub_text import stub_analysis_text

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}


def _chart():
    r = compute_chart(1993, 7, 15, 14, 0, 'male', 'Beijing', False)
    return json.loads(json.dumps(r, default=str))


# ---------- 规则登记 ----------

def test_every_judgment_carries_rule_metadata():
    conclusions = auto_analyzer.auto_analyze(_chart())
    judgments = conclusions['judgments']
    assert len(judgments) >= 5
    for j in judgments:
        assert j.get('rule_id'), f'judgment without rule_id: {j.get("name")}'
        assert j.get('rule_source'), f'judgment without rule_source: {j.get("name")}'
        assert j.get('applicability'), f'judgment without applicability: {j.get("name")}'
        assert j['rule_id'] in rule_registry.RULES_BY_ID


def test_registry_is_versioned_and_sourced():
    assert rule_registry.RULES_VERSION.startswith('rules-v')
    assert len(rule_registry.RULES_BY_ID) >= 7
    for rid, rule in rule_registry.RULES_BY_ID.items():
        assert rid.startswith('R-'), f'规则 id 规则不符: {rid}'
        assert rule['source'] and '《' in rule['source'], f'规则缺书名来源: {rid}'
        assert rule['applicability'], f'规则缺适用条件: {rid}'


def test_conflicting_rules_keep_both_side_conditions():
    conflicts = rule_registry.CONFLICTS
    assert conflicts, '用神至少存在一对需要并列保留的冲突规则'
    for left, right in conflicts:
        assert left in rule_registry.RULES_BY_ID and right in rule_registry.RULES_BY_ID
        assert rule_registry.RULES_BY_ID[left].get('conflicts_with'), '冲突规则须声明适用条件'
        assert rule_registry.RULES_BY_ID[right].get('conflicts_with'), '冲突规则须声明适用条件'


# ---------- 检索状态 ----------

@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 'p05.db'))
    api.data_store.init_db()
    return TestClient(api.app)


def _make_chart(client):
    r = client.post('/api/chart', json={
        'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()['chart_id']


def _chat(client, chart_id, monkeypatch, kb_impl):
    def ok_stream(chart, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', ok_stream)
    monkeypatch.setattr(api, '_get_kb', kb_impl)
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': '请分析我的财运',
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    rows = api.data_store.list_chart_archives(chart_id)
    return rows[0]


class _FakeKb:
    def __init__(self, rows):
        self._rows = rows

    def fulltext_search(self, query, limit):
        return self._rows

    def close(self):
        pass


def _retrieval(row):
    evidence = row.get('evidence_json')
    if isinstance(evidence, str):
        evidence = json.loads(evidence or '[]')
    for item in evidence or []:
        if isinstance(item, dict) and item.get('kind') == 'knowledge_retrieval':
            return item
    return {}


def test_retrieval_failure_is_recorded_as_failed(client, monkeypatch):
    def boom():
        raise RuntimeError('kb unavailable')

    chart_id = _make_chart(client)
    row = _chat(client, chart_id, monkeypatch, boom)
    retrieval = _retrieval(row)
    assert retrieval.get('state') == 'failed', retrieval
    assert 'kb unavailable' in (retrieval.get('error') or '')
    assert retrieval.get('query')


def test_retrieval_empty_is_distinct_from_failure(client, monkeypatch):
    chart_id = _make_chart(client)
    row = _chat(client, chart_id, monkeypatch, lambda: _FakeKb([]))
    retrieval = _retrieval(row)
    assert retrieval.get('state') == 'empty', retrieval
    assert retrieval.get('error') is None


def test_retrieval_ok_records_snapshot_hash(client, monkeypatch):
    rows = [{'text': '财星得令，身旺可担财。'}, {'text': '比劫夺财需防。'}]
    chart_id = _make_chart(client)
    row = _chat(client, chart_id, monkeypatch, lambda: _FakeKb(rows))
    retrieval = _retrieval(row)
    assert retrieval.get('state') == 'ok', retrieval
    assert retrieval.get('count') == 2
    assert len(retrieval.get('evidence_hash') or '') == 64


def test_retrieval_state_changes_condition_identity():
    base = {
        'A_birth': {'year': 1993, 'month': 7, 'day': 15, 'hour': 14},
        'B_calc_profile': {'profile': 'p'},
        'C_chart_content': {'chart_sha256': 'c'},
        'D_knowledge': {'kb_version': 'kb:release', 'query': '财运 财星 投资',
                        'evidence_sha256': 'a' * 64, 'retrieval_state': 'ok'},
        'E_prompt_model': {'prompt_version': 'v1'},
        'F_memory': {'memory_mode': 'none'},
        'G_request': {'topic': 'wealth', 'question': '请分析我的财运'},
        'H_facts': {'fact_set_hash': 'none'},
    }
    ok = json.loads(json.dumps(base))
    failed = json.loads(json.dumps(base))
    failed['D_knowledge']['retrieval_state'] = 'failed'
    assert compute_condition_key(ok) != compute_condition_key(failed), \
        '检索失败与检索成功不得共用同一条件身份'
