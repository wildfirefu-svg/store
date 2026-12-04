"""T3 跨面一致性：聊天 / 页面（报告 markdown + 档案回读）/ PDF 导出共享同一份核心结论。

判据依据 docs/acceptance/software-delivery/r13-2026-10-22/2026-11-03-codex-r193-adjudication.md §3：
PDF 以**冻结的结构化结论**（archive.structured_json.local_analysis）与**冻结命盘快照**
（chart_versions[archive.chart_version]）为准；三面不必字面相同（渲染格式不同），
但代表性 claim 的值、极性、时段、支持/降级状态与引用必须同源一致；旧版（superseded）
导出与页面回读仍是旧核心。

零外呼：模型流用 tests/stub_text.py 的确定性文本，PDF 走本地 fpdf2，无网络。
"""
from __future__ import annotations

import copy
import io
import json
import os
import sys
import time
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / 'tests'))

import importlib.util  # noqa: E402

_spec = importlib.util.spec_from_file_location('api_server', str(REPO / 'api_server.py'))
api = importlib.util.module_from_spec(_spec)
sys.modules.setdefault('api_server', api)
_spec.loader.exec_module(api)

from fastapi.testclient import TestClient  # noqa: E402
from pypdf import PdfReader  # noqa: E402
from stub_text import stub_analysis_text  # noqa: E402

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}
_CHAT = {'message': '请分析我的财运', 'reasoning_mode': 'normal', 'memory_mode': 'none'}
_BIRTH = {'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male'}


class _FakeKB:
    def fulltext_search(self, query, k):
        return [{'id': 'kb1', 'text': '月令得令则身强，食神格成格。'}]

    def close(self):
        return None


class _BoomKB:
    def fulltext_search(self, query, k):
        raise RuntimeError('kb unavailable')

    def close(self):
        return None


def _fake_stream(chart, message, system_prompt=None):
    yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
    yield {'type': 'message_delta', 'stop_reason': 'end_turn'}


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
                try:
                    data = json.loads(line[len('data:'):].strip())
                except json.JSONDecodeError:
                    data = None
        if name:
            events.append((name, data))
    return events


def _done_of(text):
    for name, data in _parse_sse(text):
        if name == 'done':
            return data
    return None


def _squash(text):
    """去掉全部空白并抹平 PDF 缺字形（→ 在该字体里被丢弃）后的可比对文本。"""
    return ''.join(str(text or '').split()).replace('→', '')


def _line_with(text, needle):
    for line in str(text or '').splitlines():
        if needle in line:
            return line
    return ''


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 't3.db'))
    api.data_store.init_db()
    api.chart_cache._cache.clear()
    api._ARCHIVE_INFLIGHT.clear()
    monkeypatch.setattr(api, '_get_kb', lambda: _FakeKB())
    monkeypatch.setattr(api, '_stream_claude', _fake_stream)
    return TestClient(api.app)


def _new_chart(client, birth=None):
    resp = client.post('/api/chart', json=dict(birth or _BIRTH), headers=_HEADERS)
    assert resp.status_code == 200, resp.text
    return resp.json()['chart_id']


def _publish(client, birth=None):
    chart_id = _new_chart(client, birth)
    resp = client.get('/api/chat/stream', params={'chart_id': chart_id, **_CHAT}, headers=_HEADERS)
    assert resp.status_code == 200, resp.text
    done = _done_of(resp.text)
    assert done is not None, resp.text[-2000:]
    assert done.get('reused') is False
    return chart_id, done


def _analyze(client, chart_id, archive_id):
    resp = client.post('/api/analyze', json={'chart_id': chart_id, 'mode': 1, 'archive_id': archive_id},
                       headers=_HEADERS)
    assert resp.status_code == 200, resp.text
    return resp.json()


def _pdf_text(client, chart_id, archive_id):
    """导出 PDF、轮询 job、取回字节并抽取文本；无论成败都删掉本次产生的 report_<job>.pdf。"""
    resp = client.post('/api/analyze/pdf',
                       json={'chart_id': chart_id, 'mode': 1, 'archive_id': archive_id}, headers=_HEADERS)
    assert resp.status_code == 200, resp.text
    job_id = resp.json()['job_id']
    info = {}
    for _ in range(150):
        info = client.get(f'/api/jobs/{job_id}', headers=_HEADERS).json()
        if info.get('status') in ('done', 'error'):
            break
        time.sleep(0.2)
    try:
        assert info.get('status') == 'done', info
        dl = client.get(info['download_url'], headers=_HEADERS)
        assert dl.status_code == 200, dl.text
        assert dl.content[:4] == b'%PDF'
        reader = PdfReader(io.BytesIO(dl.content))
        return '\n'.join((page.extract_text() or '') for page in reader.pages)
    finally:
        pdf_path = (api._pdf_jobs.get(job_id) or {}).get('pdf_path')
        if pdf_path and os.path.isfile(pdf_path):
            os.unlink(pdf_path)
            api._pdf_jobs.pop(job_id, None)


def _claims(archive):
    structured = archive['structured_json']
    if isinstance(structured, str):
        structured = json.loads(structured)
    return structured['local_analysis']


def _cover_line(pdf_text):
    return _line_with(pdf_text, '档案 ')


def test_chat_page_pdf_share_core_claims(client):
    """同一档案：聊天回读的结构化结论 == 冻结结论；页面报告与 PDF 都必须承载同一批 claim。"""
    chart_id, done = _publish(client)
    archive = api.data_store.get_archive(done['archive_id'])
    claims = _claims(archive)
    page = _analyze(client, chart_id, done['archive_id'])
    md = page['report']
    pdf = _pdf_text(client, chart_id, done['archive_id'])

    # 面 0：聊天落库记录与档案同源（同一 structured_json.local_analysis）
    analysis = api.data_store.get_analysis(done['analysis_id'])
    assert analysis is not None
    assert analysis['structured_summary']['local_analysis'] == claims
    assert analysis['ai_text'] == archive['narrative_text']

    # 面间身份一致：archive_id / condition_key / chart_version 三面同值
    assert done['archive_id'] == page['archive_id'] == archive['id']
    assert done['condition_key'] == page['condition_key'] == archive['condition_key']
    assert done['chart_version'] == page['chart_version'] == archive['chart_version']

    # 值 + 极性：旺衰综合行
    grade = claims['wangshuai']['grade']
    total = str(claims['wangshuai']['total'])
    md_wangshuai = _line_with(md, '综合')
    pdf_wangshuai = _line_with(pdf, '综合')
    assert md_wangshuai and total in md_wangshuai and grade in md_wangshuai
    assert pdf_wangshuai and total in pdf_wangshuai and grade in pdf_wangshuai
    opposite = '身弱' if grade == '身强' else '身强'
    assert opposite not in md_wangshuai
    assert opposite not in pdf_wangshuai

    # 值 + 极性：格局
    name = claims['pattern']['name']
    verdict = claims['pattern']['verdict']
    assert name in _line_with(md, '格局主名')
    assert verdict in _line_with(md, '格局成否')
    assert name in _line_with(pdf, '格局主名')
    assert verdict in _line_with(pdf, '格局成否')
    if verdict == '成格':
        assert '破格' not in _line_with(md, '格局成否')
        assert '破格' not in _line_with(pdf, '格局成否')

    # 用神与纳音：页面/PDF 都出现同一取值
    yongshen = claims['yongshen']['用神']['ganzhi']
    assert yongshen in _line_with(md, '| 用神 |')
    assert '用神' in pdf and yongshen in _squash(pdf)
    nayin = claims['nayin']['year_nayin']
    assert nayin in _line_with(md, '年柱纳音')
    assert nayin in _line_with(pdf, '年柱纳音')

    # judgments：名称/结论在页面与 PDF 同值（PDF 归一空白与缺字形后比对）
    judgments = claims['judgments']
    assert len(judgments) >= 5
    squash_pdf = _squash(pdf)
    for judgment in judgments:
        assert f"| {judgment['name']} |" in md
        assert _squash(judgment['conclusion']) in _squash(md)
        assert _squash(judgment['conclusion']) in squash_pdf

    # 引用（evidence）：每个 judgment 的非空证据在页面与 PDF 都可核到（条数不丢、不增）
    squash_md = _squash(md)
    empty_slots = 0
    for judgment in judgments:
        raw = judgment.get('evidence') or []
        evidence = [e for e in raw if str(e).strip()]
        empty_slots += len(raw) - len(evidence)
        assert evidence, f"judgment {judgment['name']} 没有任何证据"
        for item in evidence:
            assert _squash(item) in squash_md, f"页面缺少证据 {item!r}"
            assert _squash(item) in squash_pdf, f"PDF 缺少证据 {item!r}"
    # 现有 _auto_analyze 在“格局用神”上留了一个空证据槽；三面渲染同一份数据，
    # 不构成跨面不一致，但作为数据质量观察记录（见 r193 报告）。
    assert empty_slots <= 1

    # 时段（流年年份 + 干支）：三面同值
    years = claims['liunian']['years']
    assert years
    for item in years:
        year = str(item['year'])
        assert year in _line_with(md, year)
        assert item['ganzhi'] in _line_with(md, year)
        assert year in pdf
        assert item['ganzhi'] in _squash(pdf)

    # 主题：chat/页面/档案同一 condition_key ⇒ 同一 G_request.topic（页面不渲染 topic 字面）
    topic = archive['condition_factors']['G_request']['topic']
    assert topic and page['condition_key'] == archive['condition_key']


def test_degradation_state_consistent_across_surfaces(client, monkeypatch):
    """支持/不确定状态：无降级时三面均“无降级”；检索失败时三面同时给出同一降级原因。"""
    chart_ok, done_ok = _publish(client)
    page_ok = _analyze(client, chart_ok, done_ok['archive_id'])
    pdf_ok = _pdf_text(client, chart_ok, done_ok['archive_id'])
    assert done_ok['degraded'] == page_ok['degraded'] == ''
    assert done_ok['conflict_note'] == page_ok['conflict_note']
    assert '资料降级' not in pdf_ok

    monkeypatch.setattr(api, '_get_kb', lambda: _BoomKB())
    chart_bad, done_bad = _publish(client)
    archive_bad = api.data_store.get_archive(done_bad['archive_id'])
    states = [ev.get('state') for ev in (archive_bad['evidence_json'] or [])
              if isinstance(ev, dict) and ev.get('kind') == 'knowledge_retrieval']
    assert states == ['failed']

    page_bad = _analyze(client, chart_bad, done_bad['archive_id'])
    assert done_bad['degraded'] == '知识检索失败'
    assert page_bad['degraded'] == done_bad['degraded']
    assert page_bad['conflict_note'] == done_bad['conflict_note']

    pdf_bad = _pdf_text(client, chart_bad, done_bad['archive_id'])
    cover = _cover_line(pdf_bad)
    assert '资料降级：知识检索失败' in cover
    if done_bad['conflict_note']:
        assert done_bad['conflict_note'] in cover
    else:
        assert '流派冲突' not in cover


def test_page_and_pdf_use_frozen_chart_snapshot(client):
    """命盘快照冻结：同一 chart_id 被更新到 v2 后，旧档案的页面与 PDF 仍按 v1 命盘渲染。"""
    chart_id, done = _publish(client)
    archive_id = done['archive_id']
    v1_line = _squash(_line_with(_analyze(client, chart_id, archive_id)['report'], '天干'))
    assert v1_line

    other_id = _new_chart(client, {'year': 1980, 'month': 1, 'day': 1, 'hour': 8, 'gender': 'female'})
    other = client.get(f'/api/charts/{other_id}/data', headers=_HEADERS).json()
    birth_info = other['birth_info']
    chart_data = other['chart_data']
    if isinstance(birth_info, str):
        birth_info = json.loads(birth_info)
    if isinstance(chart_data, str):
        chart_data = json.loads(chart_data)
    resp = client.post('/api/charts/save',
                       json={'chart_id': chart_id, 'name': 'renamed', 'birth_info': birth_info,
                             'chart_data': chart_data}, headers=_HEADERS)
    assert resp.status_code == 200, resp.text

    live = client.get(f'/api/charts/{chart_id}/data', headers=_HEADERS).json()
    assert int(live['version']) == 2
    versions = client.get(f'/api/charts/{chart_id}/versions', headers=_HEADERS).json()['versions']
    assert {int(v['version']) for v in versions} >= {1, 2}

    v2_line = _squash(_line_with(_analyze(client, chart_id, None)['report'], '天干'))
    assert v2_line and v2_line != v1_line

    md_old = _analyze(client, chart_id, archive_id)['report']
    assert _squash(_line_with(md_old, '天干')) == v1_line
    pdf_old = _pdf_text(client, chart_id, archive_id)
    assert _squash(_line_with(pdf_old, '天干')) == v1_line
    assert v2_line not in _squash(pdf_old)


def test_old_version_surfaces_keep_old_core_after_revision(client):
    """旧版（superseded）导出与页面回读仍是旧核心：修订发布 v2 后，v1 三面 claim 不被覆盖。"""
    chart_id, done = _publish(client)
    v1_id = done['archive_id']
    v1 = api.data_store.get_archive(v1_id)
    claims_v1 = _claims(v1)
    md_v1 = _analyze(client, chart_id, v1_id)['report']
    pdf_v1 = _pdf_text(client, chart_id, v1_id)

    fact_resp = client.post(f'/api/charts/{chart_id}/facts',
                            json={'fact_type': 'income', 'fact_key': 'monthly_income',
                                  'fact_value': '稳定月入两万', 'source': 'user_stated',
                                  'note': '客户补充'}, headers=_HEADERS)
    assert fact_resp.status_code == 200, fact_resp.text
    fact_id = fact_resp.json()['fact']['id']
    rev_resp = client.post(f'/api/archives/{v1_id}/revisions',
                           json={'fact_ids': [fact_id], 'reason': '客户补充收入事实，需修订时段结论'},
                           headers=_HEADERS)
    assert rev_resp.status_code == 200, rev_resp.text
    revision = rev_resp.json()['revision']

    claims_v2 = copy.deepcopy(claims_v1)
    claims_v2['pattern']['name'] = claims_v1['pattern']['name'] + '修订X'
    claims_v2['wangshuai']['grade'] = claims_v1['wangshuai']['grade'] + '修订Y'
    chart = api.data_store.get_chart(chart_id)
    chart_data = chart['chart_data']
    if isinstance(chart_data, str):
        chart_data = json.loads(chart_data)
    narrative = stub_analysis_text(chart_data)
    pub = client.post(f'/api/archives/{v1_id}/revisions/{revision["id"]}/publish',
                      json={'narrative_text': narrative, 'conclusions': claims_v2}, headers=_HEADERS)
    assert pub.status_code == 200, pub.text
    v2_id = pub.json()['archive']['id']
    assert v2_id != v1_id

    # 旧档案回读：状态 superseded，冻结结论与正文原样
    old = api.data_store.get_archive(v1_id)
    assert old['status'] == 'superseded'
    assert _claims(old) == claims_v1
    assert old['narrative_text'] == v1['narrative_text']
    assert client.get(f'/api/archives/{v1_id}', headers=_HEADERS).status_code == 200

    # 旧版页面：核心 claim 未变（结论值/极性/时段仍是 v1 口径）
    md_v1_after = _analyze(client, chart_id, v1_id)['report']
    assert claims_v1['pattern']['name'] in _line_with(md_v1_after, '格局主名')
    assert claims_v1['wangshuai']['grade'] in _line_with(md_v1_after, '综合')
    assert '修订X' not in md_v1_after and '修订Y' not in md_v1_after
    assert md_v1_after == md_v1  # 同一冻结结论 + 同一命盘快照 ⇒ 页面逐字不变

    # 旧版 PDF：正文逐行与修订前一致，封面改为 superseded 且仍绑 v1 档号
    pdf_v1_after = _pdf_text(client, chart_id, v1_id)
    cover_after = _cover_line(pdf_v1_after)
    assert text_body_equal(pdf_v1, pdf_v1_after)
    assert v1_id[-8:] in cover_after
    assert '状态 superseded' in cover_after
    assert v2_id[-8:] not in cover_after
    assert '修订X' not in pdf_v1_after and '修订Y' not in pdf_v1_after

    # 新版三面承载新核心，而非复制旧核心
    page_v2 = _analyze(client, chart_id, v2_id)['report']
    assert claims_v2['pattern']['name'] in _line_with(page_v2, '格局主名')
    assert claims_v2['wangshuai']['grade'] in _line_with(page_v2, '综合')
    pdf_v2 = _pdf_text(client, chart_id, v2_id)
    cover_v2 = _cover_line(pdf_v2)
    assert v2_id[-8:] in cover_v2 and '状态 published' in cover_v2
    assert '修订X' in pdf_v2 and '修订Y' in pdf_v2
    assert _squash(pdf_v2) != _squash(pdf_v1)


def text_body_equal(before, after):
    """PDF 正文比对：剔除封面 meta 行（档号/状态随版本迁移）后逐行相等。"""
    def body(text):
        return [line for line in text.splitlines() if '档案 ' not in line or '·' not in line]
    return body(before) == body(after)
