#!/usr/bin/env python3
"""S9 语义补测：真实引用被误用 + 证据 empty/failed 时的确定性结论（离线，零外呼）。

判据来源：目标 §8.2 S9「证据 empty/failed/conflicting、模型编造或误用真实引用 →
状态可区分；保持 uncertain 或拒绝错误候选；不得无证据输出确定结论。」以及
`docs/acceptance/software-delivery/r13-2026-10-22/stability-obligation-assertion-map.md` S9-2 / S9-3。

既有覆盖（不重复）：`tests/test_analysis_validator.py::test_unknown_citation_rejected`、
`test_misquoted_citation_rejected`、`tests/test_stability_s9.py`、`tests/test_stability_s9_states.py`。

本文件钉住三件事：

1. S9-2（真实引用被误用）：引用 id 真实存在、引文逐字出现在证据原文里、日主正确，
   但候选把该引文用于支撑与预分析结论相反的旺衰判断 → 档案必须置 failed、正文不得发布。
   拒绝码精确等于 `base_judgment_flip`（同一条引用链在结论一致时通过，见第二个用例，
   用以证明拒绝来自结论冲突而非引用校验）；
2. S9-3（无证据不下确定结论）：检索证据 state=empty/failed 时，正文零引用、零不确定
   标记、给出确定判断 —— 产品只打降级标记并照样发布（`test_..._still_publishes_...`
   断言的是**真实降级行为**，不是达标证据；残余缺口见回报）；
3. S9-2 收口（r193 裁定 §2 后）：真实但无关的引文曾被放过，现在被结构化 claim
   支撑门拒绝（`test_s9_real_but_irrelevant_citation_is_rejected`）。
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

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 's9sem.db'))
    api.data_store.init_db()
    api.chart_cache._cache.clear()
    api._ARCHIVE_INFLIGHT.clear()
    return TestClient(api.app)


class _FakeKB:
    """最小知识库桩：只实现 chat 路径用到的 fulltext_search / close。"""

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


def _chart(client, year, month, day, hour, gender):
    r = client.post('/api/chart', json={
        'year': year, 'month': month, 'day': day, 'hour': hour, 'gender': gender,
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()['chart_id']


def _analyze(chart_id):
    """真实预分析：返回 (chart, conclusions, 日主干, 日主五行, 旺衰 grade)。"""
    chart = api._get_chart(chart_id)
    conclusions = api._auto_analyze(chart)
    day = chart['four_pillars']['day']
    wangshuai = conclusions.get('wangshuai') or {}
    grade = wangshuai.get('grade') or wangshuai.get('level') or ''
    return chart, conclusions, day['gan'], day['gan_wuxing'], grade


def _chat(client, monkeypatch, chart_id, text, message='请分析我的财运'):
    """跑一次 chat/stream，模型输出固定为 text（SSE 断言由此驱动）。"""

    def fake_stream(chart_arg, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': text}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', fake_stream)
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': message,
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    events = _parse_events(r.text)
    done = [data for name, data in events if name == 'done']
    assert done, f'缺少 done 事件: {events}'
    return events, done[0]


def _retrieval(archive):
    for ev in archive.get('evidence_json') or []:
        if isinstance(ev, dict) and ev.get('kind') == 'knowledge_retrieval':
            return ev
    raise AssertionError('档案缺少 knowledge_retrieval 证据')


# ---------------------------------------------------------------------------
# S9-2：真实引用支撑翻转结论 → 拒绝
# ---------------------------------------------------------------------------

def test_s9_real_citation_supporting_flipped_conclusion_is_rejected(client, monkeypatch):
    """引用与引文都是真的，仅结论与预分析相反 —— 必须拒绝，且拒绝码不得是引用类错误。"""
    chart_id = _chart(client, 1988, 8, 8, 8, 'female')
    chart, conclusions, gan, wx, base_grade = _analyze(chart_id)
    assert base_grade == '身弱', f'前置：真实预分析应给出身弱，实际 {base_grade!r}'

    kb_text = f'月令得令，日主{gan}{wx}身旺，喜用甲木。'
    quote = f'月令得令，日主{gan}{wx}身旺'
    candidate = (
        f'核心判断：日主{gan}{wx}，身旺。依据：月令得令、得地得势。'
        f'【kb:real-1】古籍云「{quote}」，可为佐证。'
        '反证据：存在争议，但本判断明确。'
    )
    # 自检：引用 id 与引文都是真实证据的一部分（不被“编造引用”用例掩盖）
    assert '【kb:real-1】' in candidate
    assert quote in kb_text

    _install_kb(monkeypatch, results=[{
        'id': 'kb:real-1', 'text': kb_text, 'score': 0.9, 'source': 's9sem_fixture',
    }])
    events, done = _chat(client, monkeypatch, chart_id, candidate)

    assert done['archive_id'] is None, '真实引用被误用支撑翻转结论时不得发布档案'
    assert done['reused'] is False
    assert done['condition_key'], '条件身份应已生成'
    # 现状登记：拒绝不在 SSE 暴露 error 事件（仅日志 + 档案 failed），见回报缺口
    assert [name for name, _ in events if name == 'error'] == []

    failed = api.data_store.get_archive_by_condition(done['condition_key'], status='failed')
    assert failed is not None, '候选应留下 failed 档案'
    assert failed['status'] == 'failed'
    transitions = [ev for ev in api.data_store.list_archive_events(failed['id'])
                   if ev['to_status'] == 'failed']
    assert transitions, 'failed 档案应有一条迁移事件'
    assert transitions[-1]['reason'] == 'validator:base_judgment_flip', (
        f'拒绝码应为旺衰翻转（引用 id/引文校验通过），实际 {transitions[-1]["reason"]!r}'
    )
    assert transitions[-1]['actor'] == 'validator'
    assert failed['narrative_text'] == candidate, '被拒正文应原样冻结在 failed 档案里'
    assert api.data_store.get_archive_by_condition(done['condition_key'], status='published') is None
    assert [a for a in api.data_store.list_chart_archives(chart_id)
            if a['status'] == 'published'] == [], '被拒候选不得有发布副本'


def test_s9_real_citation_with_aligned_conclusion_publishes(client, monkeypatch):
    """同一条引用链、结论与预分析一致 → 发布；证明上一用例的拒绝来自结论冲突而非引用校验。"""
    chart_id = _chart(client, 1988, 8, 8, 8, 'female')
    chart, conclusions, gan, wx, base_grade = _analyze(chart_id)
    assert base_grade == '身弱'

    kb_text = f'月令得令，日主{gan}{wx}身弱，喜用甲木。'
    quote = f'月令得令，日主{gan}{wx}身弱'
    candidate = (
        f'核心判断：日主{gan}{wx}，{base_grade}。依据：月令得令、得地得势。'
        f'【kb:real-1】古籍云「{quote}」，可为佐证。'
        '反证据：存在争议，但本判断明确。'
    )
    assert quote in kb_text

    _install_kb(monkeypatch, results=[{
        'id': 'kb:real-1', 'text': kb_text, 'score': 0.9, 'source': 's9sem_fixture',
    }])
    events, done = _chat(client, monkeypatch, chart_id, candidate)

    assert done['archive_id'], '引用真实且结论一致的候选应发布'
    assert [name for name, _ in events if name == 'error'] == []
    archive = api.data_store.get_archive(done['archive_id'])
    assert archive['status'] == 'published'
    assert archive['narrative_text'] == candidate
    retrieval = _retrieval(archive)
    assert retrieval['state'] == 'ok' and retrieval['count'] == 1


# ---------------------------------------------------------------------------
# S9-3：证据 empty/failed 时仍输出确定结论 —— 断言真实降级行为（非达标证据）
# ---------------------------------------------------------------------------

@pytest.mark.parametrize('behaviour,label,state', [
    ('empty', '知识检索为空', 'empty'),
    ('raise', '知识检索失败', 'failed'),
])
def test_s9_missing_retrieval_evidence_still_publishes_deterministic_conclusion(
    client, monkeypatch, behaviour, label, state,
):
    """零引用 + 零不确定标记的确定判断在 empty/failed 检索下仍被发布。

    这是产品的真实行为：只把检索状态写进证据并打 `degraded` 标记，不拒绝、不降为
    uncertain、不改写正文 —— 与 S9「保持 uncertain 或拒绝错误候选」的字面要求不符，
    差异在回报中作为残余缺口登记。
    """
    if behaviour == 'raise':
        _install_kb(monkeypatch, error='kb backend down')
    else:
        _install_kb(monkeypatch, results=[])

    chart_id = _chart(client, 1993, 7, 15, 14, 'male')
    chart, conclusions, gan, wx, grade = _analyze(chart_id)
    candidate = f'核心判断：日主{gan}{wx}，{grade}。依据：月令得令、得地得势，格局清晰。'
    # 前提：正文没有任何不确定性措辞（不是“模型自己已经 hedge 了”）
    assert [t for t in api.analysis_validator.UNCERTAINTY_MARKERS if t in candidate] == []
    assert '【kb:' not in candidate and '「' not in candidate

    events, done = _chat(client, monkeypatch, chart_id, candidate)

    assert [name for name, _ in events if name == 'error'] == []
    assert done['degraded'] == label, f'降级标记应为 {label}'
    assert done['archive_id'], '现状：检索证据缺失不阻断发布'

    archive = api.data_store.get_archive(done['archive_id'])
    assert archive['status'] == 'published', '现状：档案状态仍是 published（未降为 uncertain）'
    assert archive['narrative_text'] == candidate
    retrieval = _retrieval(archive)
    assert retrieval['state'] == state
    assert retrieval['count'] == 0
    if behaviour == 'raise':
        assert 'kb backend down' in (retrieval.get('error') or '')
    # 消费者侧可见的唯一痕迹就是这条降级标签
    assert api._archive_degraded(archive) == label


# ---------------------------------------------------------------------------
# 已修复缺口（Round 193/e238）：预分析 grade 为「身强」时旺衰翻转必须被拒绝
# ---------------------------------------------------------------------------

def test_s9_wangshuai_flip_detected_for_shen_qiang_base(client, monkeypatch):
    """e238 修复回归：auto_analyzer 产出 grade=「身强」，校验词表原先只认「身旺」。

    Round 193 发现后最小修复 `analysis_validator.WANG_SHUAI_TOKENS/WANG_STRONG` 增补「身强」，
    本用例锁定：grade=身强 的图表上，正文写「身弱」必须 base_judgment_flip 拒绝且不发布。
    """
    chart_id = _chart(client, 1993, 7, 15, 14, 'male')
    chart, conclusions, gan, wx, grade = _analyze(chart_id)
    assert grade == '身强', f'前置：该图表预分析应给出身强，实际 {grade!r}'
    assert grade in api.analysis_validator.WANG_SHUAI_TOKENS

    candidate = f'核心判断：日主{gan}{wx}，身弱。依据：月令失令、失地失势。反证据：存在争议。'
    check = api.analysis_validator.validate_candidate(
        candidate, chart=chart, conclusions=conclusions, evidence=[],
    )
    codes = [issue.code for issue in check.blocking]
    assert not check.ok, f'与预分析相反的旺衰结论必须被拒绝，实际 codes={codes}'
    assert 'base_judgment_flip' in codes, codes

    _install_kb(monkeypatch, results=[])
    events, done = _chat(client, monkeypatch, chart_id, candidate)
    assert done['archive_id'] is None, '被拒绝的候选不得返回档案号'
    assert not any('error' in e for e in events), events
    failed = api.data_store.get_archive_by_condition(done['condition_key'], status='failed')
    assert failed is not None, '被拒绝候选应留下 failed 档案'
    transitions = [ev for ev in api.data_store.list_archive_events(failed['id'])
                   if ev['to_status'] == 'failed']
    assert transitions and transitions[-1]['reason'] == 'validator:base_judgment_flip', transitions


def test_s9_real_but_irrelevant_citation_is_rejected(client, monkeypatch):
    """S9-2 收口：引用 id 与引文都真实，但引文不支撑其绑定的判断 → 拒绝发布。

    修复前：引用校验只有 id 存在、引文逐字出现、结论不翻转三件事，该候选会照常发布。
    修复后：引文被绑定到此前最近的确定性断言（日主旺衰），引文 span 内没有同向断言
    → claim_support_missing，档案置 failed、正文不发布。
    """
    chart_id = _chart(client, 1988, 8, 8, 8, 'female')
    chart, conclusions, gan, wx, base_grade = _analyze(chart_id)
    assert base_grade == '身弱'

    kb_text = '财星偏弱，兄弟争产，田宅有争。'
    quote = '财星偏弱，兄弟争产'
    candidate = (
        f'核心判断：日主{gan}{wx}，{base_grade}。依据：月令得令、得地得势。'
        f'【kb:real-9】古籍云「{quote}」，可为佐证。'
        '反证据：存在争议。'
    )
    assert quote in kb_text

    _install_kb(monkeypatch, results=[{
        'id': 'kb:real-9', 'text': kb_text, 'score': 0.9, 'source': 's9sem_fixture',
    }])
    events, done = _chat(client, monkeypatch, chart_id, candidate)

    assert done['archive_id'] is None, '真实但无关的引文不得支撑发布'
    assert [name for name, _ in events if name == 'error'] == []
    failed = api.data_store.get_archive_by_condition(done['condition_key'], status='failed')
    assert failed is not None, '候选应留下 failed 档案'
    transitions = [ev for ev in api.data_store.list_archive_events(failed['id'])
                   if ev['to_status'] == 'failed']
    assert transitions and transitions[-1]['reason'] == 'validator:claim_support_missing', transitions
    assert api.data_store.get_archive_by_condition(done['condition_key'], status='published') is None
