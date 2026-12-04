#!/usr/bin/env python3
"""S9 残余：证据状态三元（ok / empty / failed / conflict）必须可区分并随档案冻结。

plan §8.2 S9 要求证据三元可追溯；e181 只钉住「判断↔证据↔版本」，
这里补「检索状态与规则冲突」两种证据状态本身不能被抹平：
- ok：state=ok、degraded 为空；
- empty：state=empty、done.degraded 指明「知识检索为空」，档案仍可发布但带降级提示；
- failed：state=failed、done.degraded 指明「知识检索失败」，错误原文留在 evidence 里；
- conflict：rule_set.conflicts 非空时，done.conflict_note 必须给出并列提示。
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


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 's9states.db'))
    api.data_store.init_db()
    api.chart_cache._cache.clear()
    api._ARCHIVE_INFLIGHT.clear()
    return TestClient(api.app)


class _FakeKB:
    """最小知识库桩：只实现 chat 路径用到的 fulltext_search / close。"""

    def __init__(self, behaviour):
        self.behaviour = behaviour

    def fulltext_search(self, query, top_n=5):
        if self.behaviour == 'raise':
            raise RuntimeError('kb backend down')
        if self.behaviour == 'empty':
            return []
        return [{'text': '比劫夺财，兄弟争产', 'score': 0.9, 'source': 's9states_fixture'}]

    def close(self):
        return None


def _install_kb(monkeypatch, behaviour):
    monkeypatch.setattr(api, '_get_kb', lambda: _FakeKB(behaviour))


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


def _run(client, monkeypatch, chart_id):
    def fake_stream(chart_arg, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart_arg)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}
        return

    monkeypatch.setattr(api, '_stream_claude', fake_stream)
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': '请分析我的财运',
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert r.status_code == 200
    return _parse_done(r.text)


def _archive_evidence(done):
    archive = api.data_store.get_archive(done['archive_id'])
    evidence = archive['evidence_json']
    if isinstance(evidence, (bytes, bytearray)):
        evidence = evidence.decode('utf-8')
    if isinstance(evidence, str):
        evidence = json.loads(evidence)
    return archive, evidence


def _retrieval(evidence):
    for ev in evidence:
        if ev.get('kind') == 'knowledge_retrieval':
            return ev
    raise AssertionError('档案缺少 knowledge_retrieval 证据')


def _chart(client):
    r = client.post('/api/chart', json={
        'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()['chart_id']


def test_s9_state_ok_has_no_degraded_flag(client, monkeypatch):
    _install_kb(monkeypatch, 'ok')
    chart_id = _chart(client)
    done = _run(client, monkeypatch, chart_id)
    assert done['archive_id']
    assert done['degraded'] == ''
    archive, evidence = _archive_evidence(done)
    ret = _retrieval(evidence)
    assert ret['state'] == 'ok'
    assert ret['count'] >= 1
    assert ret.get('evidence_hash')


def test_s9_state_empty_is_recorded_not_silently_ok(client, monkeypatch):
    _install_kb(monkeypatch, 'empty')
    chart_id = _chart(client)
    done = _run(client, monkeypatch, chart_id)
    assert done['degraded'] == '知识检索为空'
    archive, evidence = _archive_evidence(done)
    ret = _retrieval(evidence)
    assert ret['state'] == 'empty'
    assert ret['count'] == 0
    assert archive['status'] == 'published'


def test_s9_state_failed_keeps_error_text(client, monkeypatch):
    _install_kb(monkeypatch, 'raise')
    chart_id = _chart(client)
    done = _run(client, monkeypatch, chart_id)
    assert done['degraded'] == '知识检索失败'
    archive, evidence = _archive_evidence(done)
    ret = _retrieval(evidence)
    assert ret['state'] == 'failed'
    assert 'kb backend down' in (ret.get('error') or '')
    assert ret['count'] == 0


def test_s9_conflict_pairs_are_surfaced_with_note(client, monkeypatch):
    _install_kb(monkeypatch, 'ok')
    chart_id = _chart(client)
    done = _run(client, monkeypatch, chart_id)
    archive, evidence = _archive_evidence(done)
    rule_sets = [ev for ev in evidence if ev.get('kind') == 'rule_set']
    assert rule_sets, '档案应冻结主题规则集'
    conflicts = rule_sets[0].get('conflicts') or []
    assert conflicts, '规则集应登记流派冲突对'
    assert done['conflict_note'].startswith('流派冲突')
    assert '两法并列保留' in done['conflict_note']
