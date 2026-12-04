#!/usr/bin/env python3
"""S9 稳定性：结论 → 证据 → 版本 三元组可追溯（离线，零外呼）。

判据来源：目标 §8.2 S9。从已发布档案出发，钉住：

1. 每条带证据的「结论」在 `evidence_json` 中有对应 `local_rule` 记录（judgment 文本前缀匹配）；
2. 证据记录保留 rule_id / rule_source / applicability，并含非空 evidence 明细；
3. 检索证据（`knowledge_retrieval`）与规则集证据（`rule_set`）随档案冻结，rule_set.version 与结论 rule_version 一致、conflicts 结构化存在；
4. 版本三元可回查：档案 `chart_version` 在 `chart_versions` 表中存在且行内 content_hash 非空；`condition_factors` 记录 prompt_version 与 rule 版本相关身份；
5. 同一图表再次生成（不同主题）时，新档案的 chart_version 与图表现行版本一致，旧档案版本不被改写。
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
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 's9.db'))
    api.data_store.init_db()
    api._ARCHIVE_INFLIGHT.clear()

    calls = []

    def fake_stream(chart, msg, system_prompt=None):
        calls.append(msg)
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', fake_stream)
    client = TestClient(api.app)
    r = client.post('/api/chart', json={
        'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return client, r.json()['chart_id'], calls


def _chat(client, chart_id, message):
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': message,
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return _parse_sse(r.text)


def _done(events):
    return [d for n, d in events if n == 'done'][0]


def _evidence(archive_id, client):
    return client.get(f'/api/archives/{archive_id}', headers=_HEADERS).json()['evidence_json']


def test_s9_judgments_map_to_evidence_records(env):
    client, chart_id, calls = env
    done = _done(_chat(client, chart_id, '请分析我的财运'))
    assert done['reused'] is False and done['archive_id']
    archive_id = done['archive_id']
    detail = client.get(f'/api/archives/{archive_id}', headers=_HEADERS).json()

    judgments = [j for j in (detail['structured_json'] or {}).get('judgments') or [] if isinstance(j, dict)]
    with_evidence = [j for j in judgments if (j.get('evidence') or j.get('basis'))]
    assert with_evidence, '规则引擎应产出带证据的判断'

    ev = _evidence(archive_id, client)
    local = [e for e in ev if e.get('kind') == 'local_rule']
    assert local, '证据链缺少 local_rule 记录'

    for j in with_evidence:
        text = str(j.get('text') or j.get('conclusion') or '')[:300]
        matched = [e for e in local if e.get('judgment') == text]
        assert matched, f'判断无对应证据记录: {text[:60]}'
        rec = matched[0]
        assert rec.get('evidence'), '证据明细不得为空'
        assert rec.get('rule_id') or rec.get('rule_source'), '证据须能追到规则来源'


def test_s9_retrieval_and_rule_set_frozen_with_archive(env):
    client, chart_id, calls = env
    done = _done(_chat(client, chart_id, '请分析我的财运'))
    archive_id = done['archive_id']
    detail = client.get(f'/api/archives/{archive_id}', headers=_HEADERS).json()
    ev = detail['evidence_json']

    rule_sets = [e for e in ev if e.get('kind') == 'rule_set']
    if rule_sets:
        rs = rule_sets[0]
        rule_version = (detail['structured_json']['local_analysis'] or {}).get('rule_version')
        assert rs.get('version') == rule_version, (rs.get('version'), rule_version)
        assert isinstance(rs.get('conflicts'), list), '规则冲突对必须结构化冻结'

    retrievals = [e for e in ev if e.get('kind') == 'knowledge_retrieval']
    assert retrievals, '知识检索须随档案冻结（即使命中为空）'
    kr = retrievals[0]
    assert 'query' in kr and 'state' in kr


def test_s9_arithmetic_versions_traceable(env):
    client, chart_id, calls = env
    done = _done(_chat(client, chart_id, '请分析我的财运'))
    archive_id = done['archive_id']
    detail = client.get(f'/api/archives/{archive_id}', headers=_HEADERS).json()

    cv = int(detail.get('chart_version') or 1)
    version_row = api.data_store.get_chart_version(chart_id, cv)
    assert version_row, f'档案声明的 chart_version={cv} 在 chart_versions 中不存在'
    assert (version_row.get('content_hash') or '').strip(), '图表版本必须记录内容哈希'

    factors = detail.get('condition_factors') or {}
    if isinstance(factors, str):
        factors = json.loads(factors)
    assert factors, '条件身份不得为空'
    # 条件身份按 A–H 八组分列冻结（出生/排盘/图表内容/知识/提示与模型/记忆/请求/事实）
    for group in ('A_birth', 'B_calc_profile', 'C_chart_content', 'D_knowledge',
                  'E_prompt_model', 'F_memory', 'G_request', 'H_facts'):
        assert group in factors, f'条件身份缺少分组 {group}'

    prompt_model = factors['E_prompt_model']
    assert prompt_model.get('prompt_version'), '条件身份应记录提示词版本'
    engine = api.PromptEngine(reasoning_mode=prompt_model.get('reasoning_mode') or 'normal')
    assert prompt_model['prompt_version'] == engine.prompt_version

    knowledge = factors['D_knowledge']
    assert knowledge.get('evidence_sha256'), '知识证据哈希必须入条件身份'
    assert knowledge.get('retrieval_state'), '检索状态必须入条件身份'
    assert factors['C_chart_content'].get('chart_sha256'), '图表内容哈希必须入条件身份'


def test_s9_new_archive_uses_current_chart_version(env):
    client, chart_id, calls = env
    first = _done(_chat(client, chart_id, '请分析我的财运'))
    old_detail = client.get(f'/api/archives/{first["archive_id"]}', headers=_HEADERS).json()
    old_version = int(old_detail.get('chart_version') or 1)

    # 图表未变更 → 新主题仍是同一 chart_version
    second = _done(_chat(client, chart_id, '请分析我的婚姻'))
    assert second['archive_id'] != first['archive_id']
    new_detail = client.get(f'/api/archives/{second["archive_id"]}', headers=_HEADERS).json()
    assert int(new_detail.get('chart_version') or 1) == old_version

    # 旧档案版本不被新生成改写
    again = client.get(f'/api/archives/{first["archive_id"]}', headers=_HEADERS).json()
    assert int(again.get('chart_version') or 1) == old_version
    assert again['narrative_text'] == old_detail['narrative_text']
