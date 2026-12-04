#!/usr/bin/env python3
"""T1/T2 结构化 claim 支撑门（r193 裁定 §2）正负例（离线，零外呼）。

判据来源：`docs/acceptance/software-delivery/r13-2026-10-22/2026-11-03-codex-r193-adjudication.md`
§2（T1/T2）。核心要求：

1. 正式生成与修订发布都传同一冻结 retrieval state / 证据快照 / 分析条件，状态必须显式区分
   ok/empty/failed/conflicting/unknown，缺失不得默认 ok；
2. claim 带 ID 与来源绑定（chart facts / rule id+version / evidence id+version+span）；
3. 引文逐字匹配限定在其实际引用的来源与 span，禁止全 evidence 拼 corpus 交叉背书；
4. 可机核规则按规则+命盘核；不可机核自由文本保持 review_required；
5. 不新增整档 uncertain 终态绕过发布门；
6. 新验证策略版本纳入条件身份，旧策略档案不得被当前默认入口当作新策略已验证结果。

本文件钉住的必需正负例：本地依据+RAG 空、无依据确定断言、同词反向证据、错误来源绑定、
真实但无关引文、检索失败/缺失/冲突、合法不确定候选、策略版本入身份、旧档案不复用且可回读、
修订路径同门 + 修订继承冻结快照。
"""
from __future__ import annotations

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

import analysis_conditions
import analysis_validator
from stub_text import stub_analysis_text

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}

# 与 tests/test_analysis_validator.py 同形状：庚金日主、预分析身旺、用神甲木。
_CHART = {'four_pillars': {'day': {'gan': '庚', 'gan_wuxing': '金'}}}
_CONCLUSIONS = {
    'wangshuai': {'grade': '身旺'},
    'yongshen': {'ganzhi': '甲木'},
    'judgments': [{'text': '财星偏弱，取印比帮身', 'evidence': ['月令得令']}],
}
_BASE_TEXT = (
    '核心判断：日主庚金，身旺。依据：月令得令、得地、得势。'
    '反证据：日支见午火为官，存在一定约束。结论为解释性说明，不改变基础判断。'
)
_GOOD_TEXT = (
    '核心判断：日主庚金，身旺，喜用甲木。依据：月令得令、得地、得势。'
    '反证据：日支见午火为官，存在一定约束。结论为解释性说明，不改变基础判断。'
)


def _codes(result):
    return result.to_dict()['blocking_codes']


def _claims(result):
    return {claim['claim_id']: claim for claim in result.claims}


# ---------------------------------------------------------------------------
# 一、validator 层正负例：claim 支撑、来源绑定、检索状态
# ---------------------------------------------------------------------------

def test_local_facts_with_empty_retrieval_pass():
    """本地依据（命盘事实 + 已核验规则）+ RAG 为空 → 确定性结论仍可成立（裁定 §2-1/2）。"""
    result = analysis_validator.validate_candidate(
        _GOOD_TEXT, chart=_CHART, conclusions=_CONCLUSIONS,
        evidence=[], retrieval_state='empty',
    )
    assert result.ok, _codes(result)
    assert result.checks['retrieval_state'] == 'empty'
    claims = _claims(result)
    assert claims['claim:chart:day_master']['support_status'] == 'supported'
    assert claims['claim:chart:wangshuai']['basis'] == 'local_rule'
    assert claims['claim:chart:wangshuai']['rule_id'] == 'auto_analyzer.wangshuai'


def test_unverified_deterministic_claim_rejected():
    """无依据的确定断言（正文给用神、冻结结论里没有用神）→ 阻断。"""
    text = _GOOD_TEXT + '用神为水，可调候。'
    conclusions = {'wangshuai': {'grade': '身旺'}}  # 无 yongshen
    result = analysis_validator.validate_candidate(
        text, chart=_CHART, conclusions=conclusions,
        evidence=[], retrieval_state='empty',
    )
    assert not result.ok
    assert 'claim_support_unverified' in _codes(result)
    claim = _claims(result)['claim:text:yongshen']
    assert claim['support_status'] == 'unverified'


def test_real_citation_with_counter_evidence_rejected():
    """同词反向证据：引文真实、被引来源真实，但引文断言与它支撑的判断相反 → 阻断。"""
    source = '日主庚金身弱，喜用甲木，月令失令。'
    text = (
        _BASE_TEXT + '【kb:c1】古籍云「日主庚金身弱」，可为佐证。'
    )
    assert '日主庚金身弱' in source
    result = analysis_validator.validate_candidate(
        text, chart=_CHART, conclusions=_CONCLUSIONS,
        evidence=[('kb:c1', source)], retrieval_state='ok',
    )
    assert not result.ok
    assert 'claim_support_counter_evidence' in _codes(result)


def test_quote_must_come_from_its_cited_source():
    """错误来源绑定：引文逐字存在，但出自另一个 evidence id → 阻断（禁止拼 corpus）。"""
    texts = {'kb:a': '甲乙丙丁，戊己庚辛。', 'kb:b': '壬癸子丑，寅卯辰巳。'}
    text = (
        '核心判断：日主庚金，身旺，喜用甲木。依据：月令得令、得地、得势。'
        '【kb:a】古籍云「壬癸子丑，寅卯辰巳」，可为佐证。'
        '反证据：日支见午火为官，存在一定约束。结论为解释性说明。'
    )
    result = analysis_validator.validate_candidate(
        text, chart=_CHART, conclusions=_CONCLUSIONS,
        evidence=[('kb:a', texts['kb:a']), ('kb:b', texts['kb:b'])],
        retrieval_state='ok',
    )
    assert not result.ok
    assert 'citation_source_mismatch' in _codes(result)


def test_real_but_irrelevant_citation_rejected():
    """真实但无关引文：id 与引文都真实，引文不支撑其绑定的旺衰断言 → 阻断。"""
    source = '财星偏弱，兄弟争产，田宅有争。'
    text = (
        '核心判断：日主庚金，身旺，喜用甲木。依据：月令得令、得地、得势。'
        '【kb:c2】古籍云「财星偏弱，兄弟争产」，可为佐证。'
        '反证据：日支见午火为官，存在一定约束。结论为解释性说明。'
    )
    assert '财星偏弱，兄弟争产' in source
    result = analysis_validator.validate_candidate(
        text, chart=_CHART, conclusions=_CONCLUSIONS,
        evidence=[('kb:c2', source)], retrieval_state='ok',
    )
    assert not result.ok
    assert 'claim_support_missing' in _codes(result)


def test_missing_retrieval_state_not_default_ok():
    """缺失检索状态不得默认 ok：带绑定引文但未传 state → unknown 且外部支撑被阻断。"""
    source = '日主庚金身旺，喜用甲木。'
    text = (
        '核心判断：日主庚金，身旺，喜用甲木。依据：月令得令、得地、得势。'
        '【kb:c3】古籍云「日主庚金身旺」，可为佐证。'
        '反证据：日支见午火为官，存在一定约束。结论为解释性说明。'
    )
    result = analysis_validator.validate_candidate(
        text, chart=_CHART, conclusions=_CONCLUSIONS, evidence=[('kb:c3', source)],
    )
    assert not result.ok
    assert result.checks['retrieval_state'] == 'unknown'
    assert 'external_evidence_unavailable' in _codes(result)


@pytest.mark.parametrize('state', ['failed', 'conflicting'])
def test_non_ok_retrieval_state_rejects_external_support(state):
    """检索失败 / 证据冲突：外部引文不得作为确定性支撑 → 阻断，且状态如实记录。"""
    source = '日主庚金身旺，喜用甲木。'
    text = (
        '核心判断：日主庚金，身旺，喜用甲木。依据：月令得令、得地、得势。'
        '【kb:c4】古籍云「日主庚金身旺」，可为佐证。'
        '反证据：日支见午火为官，存在一定约束。结论为解释性说明。'
    )
    result = analysis_validator.validate_candidate(
        text, chart=_CHART, conclusions=_CONCLUSIONS,
        evidence=[('kb:c4', source)], retrieval_state=state,
    )
    assert not result.ok
    assert result.checks['retrieval_state'] == state
    assert 'external_evidence_unavailable' in _codes(result)


def test_legitimate_uncertain_candidate_passes():
    """合法不确定候选：不做确定性断言 → 不阻断（review_required/uncertain 允许发布）。"""
    text = (
        '核心判断：日主庚金，旺衰尚不确定，本稿不做定论。依据：现有材料有限，需复核。'
        '反证据：存在争议。结论为解释性说明，尚不能确定。'
    )
    result = analysis_validator.validate_candidate(
        text, chart=_CHART, conclusions=_CONCLUSIONS,
        evidence=[], retrieval_state='empty',
    )
    assert result.ok, _codes(result)


def test_claims_record_ids_and_provenance():
    """claim 必须带 ID 与来源绑定：命盘事实、规则 ID/版本、evidence ID/版本/span。"""
    source = '日主庚金身旺，喜用甲木。'
    text = _BASE_TEXT + '【kb:c5】古籍云「日主庚金身旺」，可为佐证。'
    result = analysis_validator.validate_candidate(
        text, chart=_CHART, conclusions=_CONCLUSIONS,
        evidence=[('kb:c5', source, 'release-1')], retrieval_state='ok',
    )
    assert result.ok, _codes(result)
    claims = _claims(result)
    wang = claims['claim:chart:wangshuai']
    assert wang['chart_facts']['day_gan'] == '庚'
    assert wang['rule_version'], '规则 claim 必须带版本'
    local = claims['claim:rule:0']
    assert local['basis'] == 'local_rule'
    assert local['evidence'] and local['evidence'][0]['id'].startswith('local:')
    bound = claims['claim:text:wangshuai:0']
    assert bound['evidence'], '被引文支撑的 claim 必须记录证据来源'
    assert bound['evidence'][0]['id'] == 'kb:c5'
    assert bound['evidence'][0]['version'] == 'release-1'
    assert bound['evidence'][0]['span']
    assert result.checks.get('claims_supported'), '至少一个 claim 被引文/本地依据支撑'


def test_validation_strategy_enters_condition_identity():
    """新验证策略版本必须进入分析条件身份；策略升级改变条件 key（裁定 §2-6）。"""
    kwargs = dict(
        chart=_CHART, chart_id='c' * 16, question='请分析我的财运', topic='wealth',
        analysis_type=analysis_conditions.ANALYSIS_TYPE_CHAT, prompt_version='prompt-v1',
        reasoning_mode='normal', memory_mode='none', provider='p', model='m',
        kb_version='bazi_kb:release', evidence_hash='none', conversation_summary='',
    )
    factors = analysis_conditions.build_condition_factors(**kwargs)
    assert factors['E_prompt_model']['validation_strategy'] == (
        analysis_validator.VALIDATION_STRATEGY_VERSION)
    old_key = analysis_conditions.compute_condition_key(factors)
    upgraded = analysis_conditions.apply_validation_strategy(factors, 'claim-support-v2')
    assert analysis_conditions.compute_condition_key(upgraded) != old_key
    assert analysis_validator.RETRIEVAL_STATES == (
        'ok', 'empty', 'failed', 'conflicting', 'unknown')


# ---------------------------------------------------------------------------
# 二、产品路径：冻结快照、复用守卫、修订同门
# ---------------------------------------------------------------------------

@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 's9claim.db'))
    api.data_store.init_db()
    api.chart_cache._cache.clear()
    api._ARCHIVE_INFLIGHT.clear()
    return TestClient(api.app)


class _FakeKB:
    def __init__(self, results=None, error=None):
        self.results = results or []
        self.error = error

    def fulltext_search(self, query, top_n=5):
        if self.error:
            raise RuntimeError(self.error)
        return list(self.results)

    def close(self):
        return None


def _install_kb(monkeypatch, results=None, error=None):
    monkeypatch.setattr(api, '_get_kb', lambda: _FakeKB(results, error))


def _chart(client):
    r = client.post('/api/chart', json={
        'year': 1988, 'month': 8, 'day': 8, 'hour': 8, 'gender': 'female',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()['chart_id']


def _parse_events(text):
    events = []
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
            events.append((name, data))
    return events


def _chat(client, monkeypatch, chart_id, text):
    def fake_stream(chart_arg, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': text}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', fake_stream)
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': '请分析我的财运',
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    events = _parse_events(r.text)
    done = [data for name, data in events if name == 'done']
    assert done, f'缺少 done 事件: {events}'
    return events, done[0]


def _evidence(row, kind):
    return [ev for ev in (row.get('evidence_json') or [])
            if isinstance(ev, dict) and ev.get('kind') == kind]


def test_published_archive_freezes_snapshot_strategy_and_claims(client, monkeypatch):
    """发布档案冻结证据快照 + 检索状态 + 验证策略 + claim 集合。"""
    chart_id = _chart(client)
    chart = api._get_chart(chart_id)
    text = stub_analysis_text(chart)
    _install_kb(monkeypatch, results=[{
        'id': 'kb:real-1', 'text': f'日主{chart["four_pillars"]["day"]["gan"]}身弱，喜用甲木。',
        'score': 0.9, 'source': 's9claim_fixture',
    }])
    _events, done = _chat(client, monkeypatch, chart_id, text)
    assert done['archive_id'], '本地依据支撑的候选应发布'

    row = api.data_store.get_archive(done['archive_id'])
    snapshot = _evidence(row, 'evidence_snapshot')
    assert len(snapshot) == 1, '必须冻结证据快照'
    assert snapshot[0]['retrieval']['state'] == 'ok'
    assert snapshot[0]['items'][0]['id'] == 'kb:real-1'
    assert _evidence(row, 'knowledge_retrieval')[0]['state'] == 'ok'

    strategy = _evidence(row, 'validation_strategy')
    assert strategy and strategy[0]['version'] == analysis_validator.VALIDATION_STRATEGY_VERSION
    assert strategy[0]['retrieval_state'] == 'ok'

    structured = row['structured_json']
    assert structured['validation']['strategy'] == analysis_validator.VALIDATION_STRATEGY_VERSION
    assert structured['validation']['checks']['retrieval_state'] == 'ok'
    assert structured['claims'], '档案必须冻结 claim 集合'
    assert any(c['claim_id'] == 'claim:chart:day_master' for c in structured['claims'])


def test_retrieval_failed_chat_blocks_external_citation(client, monkeypatch):
    """产品路径的「检索失败」负例：带引文的候选在 state=failed 时被拒绝，状态如实冻结。"""
    chart_id = _chart(client)
    chart = api._get_chart(chart_id)
    gan = chart['four_pillars']['day']['gan']
    text = stub_analysis_text(chart) + f'【kb:gone】古籍云「日主{gan}身旺」，可为佐证。'
    _install_kb(monkeypatch, error='kb down')
    _events, done = _chat(client, monkeypatch, chart_id, text)

    assert done['archive_id'] is None, '检索失败时外部引文不得支撑发布'
    failed = api.data_store.get_archive_by_condition(done['condition_key'], status='failed')
    assert failed is not None
    transitions = [ev for ev in api.data_store.list_archive_events(failed['id'])
                   if ev['to_status'] == 'failed']
    reason = transitions[-1]['reason']
    assert 'external_evidence_unavailable' in reason, reason
    assert _evidence(failed, 'knowledge_retrieval')[0]['state'] == 'failed'
    assert _evidence(failed, 'validation_strategy')[0]['retrieval_state'] == 'failed'


def _new_revision(client, chart_id, base_id):
    """新增可核事实后建修订：H_facts 变化使修订条件身份与基版不同（可进入发布门）。"""
    fact = client.post(f'/api/charts/{chart_id}/facts', json={
        'fact_type': 'career', 'fact_key': 'job_change_2027', 'fact_value': '2027 年换工作',
    }, headers=_HEADERS)
    assert fact.status_code == 200, fact.text
    r = client.post(f'/api/archives/{base_id}/revisions', json={
        'reason': '补充 2027 换工作事实', 'fact_ids': [fact.json()['fact']['id']],
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()['revision']['id']


def test_revision_publish_uses_same_gate(client, monkeypatch):
    """修订发布与正式生成共用同一支撑门：外来引文在修订路径同样被拒绝。"""
    chart_id = _chart(client)
    chart = api._get_chart(chart_id)
    _install_kb(monkeypatch, results=[])
    _events, done = _chat(client, monkeypatch, chart_id, stub_analysis_text(chart))
    base_id = done['archive_id']
    assert base_id

    revision_id = _new_revision(client, chart_id, base_id)
    r = client.post(f'/api/archives/{base_id}/revisions/{revision_id}/publish', json={
        'narrative_text': stub_analysis_text(chart) + '【kb:nope】古籍云「月令得令。」，可为佐证。',
    }, headers=_HEADERS)
    assert r.status_code == 422, r.text
    detail = r.json()['detail']
    codes = detail.get('blocking_codes') or []
    assert 'unknown_citation' in codes, detail
    assert api.data_store.get_archive(base_id)['status'] == 'published', '被拒修订不得影响基版'


def test_revision_inherits_frozen_snapshot(client, monkeypatch):
    """修订发布继承基础档案冻结的证据快照与检索状态（同门、同一证据口径）。"""
    chart_id = _chart(client)
    chart = api._get_chart(chart_id)
    gan = chart['four_pillars']['day']['gan']
    _install_kb(monkeypatch, results=[{
        'id': 'kb:real-1', 'text': f'日主{gan}身弱，喜用甲木，月令失令。',
        'score': 0.9, 'source': 's9claim_fixture',
    }])
    _events, done = _chat(client, monkeypatch, chart_id, stub_analysis_text(chart))
    base_id = done['archive_id']
    base = api.data_store.get_archive(base_id)
    base_snapshot = _evidence(base, 'evidence_snapshot')[0]

    revision_id = _new_revision(client, chart_id, base_id)
    r = client.post(f'/api/archives/{base_id}/revisions/{revision_id}/publish', json={
        'narrative_text': stub_analysis_text(chart) + '补充：以上为解释性说明。',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    new_id = r.json()['archive']['id']
    new = api.data_store.get_archive(new_id)

    snapshot = _evidence(new, 'evidence_snapshot')[0]
    assert snapshot['retrieval']['state'] == 'ok'
    assert snapshot['items'] == base_snapshot['items'], '修订版必须继承同一证据快照'
    assert _evidence(new, 'validation_strategy')[0]['retrieval_state'] == 'ok'
    assert new['structured_json']['validation']['checks']['retrieval_state'] == 'ok'


def test_pre_strategy_archive_not_reused_and_fails_closed_on_revision(client, monkeypatch):
    """旧策略档案：不被当前入口复用（条件身份已含策略），只读可回查；修订 fail-closed。"""
    chart_id = _chart(client)
    chart = api._get_chart(chart_id)
    legacy = api.data_store.save_archive_candidate(
        chart_id=chart_id,
        condition_key='legacy-strategy-key',
        condition_factors={},
        analysis_type='chat',
        topic='wealth',
        structured_json={'local_analysis': {}, 'judgments': [],
                         'wangshuai': {}, 'pattern': {}},
        evidence_json=[{'kind': 'local_rule', 'judgment': '旧策略判断',
                        'evidence': ['旧依据'], 'rule_id': None,
                        'rule_source': None, 'applicability': None}],
        narrative_text='旧策略正文',
    )
    legacy_id = legacy['id']
    api.data_store.transition_archive(legacy_id, 'validated', actor='system',
                                      validated_by='rules-v1')
    api.data_store.transition_archive(legacy_id, 'published', actor='system')
    assert api._archive_validation_strategy(api.data_store.get_archive(legacy_id)) == ''

    _install_kb(monkeypatch, results=[])
    _events, done = _chat(client, monkeypatch, chart_id, stub_analysis_text(chart))
    assert done['reused'] is False, '旧策略档案不得被当新策略已验证结果复用'
    assert done['archive_id'] and done['archive_id'] != legacy_id

    # 旧档案保留可读/可导出，不批量重算
    r = client.get(f'/api/archives/{legacy_id}', headers=_HEADERS)
    assert r.status_code == 200
    assert r.json()['status'] == 'published'

    # 修订旧档案：无冻结快照 → 证据空 + unknown（fail-closed），不得声称 ok
    revision_id = _new_revision(client, chart_id, legacy_id)
    r = client.post(f'/api/archives/{legacy_id}/revisions/{revision_id}/publish', json={
        'narrative_text': stub_analysis_text(chart),
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    new = api.data_store.get_archive(r.json()['archive']['id'])
    snapshot = _evidence(new, 'evidence_snapshot')[0]
    assert snapshot['retrieval']['state'] == 'unknown', '旧档案无快照必须 fail-closed'
    assert snapshot['items'] == []
    assert new['condition_factors']['D_knowledge']['retrieval_state'] == 'unknown'
