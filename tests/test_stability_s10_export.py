#!/usr/bin/env python3
"""S10-2 / S10-3 / S10-4 断言级补测（离线，零外呼、零付费调用）。

判据映射（docs/acceptance/software-delivery/r13-2026-10-22/stability-obligation-assertion-map.md）：

- 行 179 **S10-2「原始波动可统计」原判 P**：既有用例只断言单次 reserve/settle 各一条，
  没有断言逐次记录能聚合出波动统计口径。
  → `test_s10_raw_call_variance_is_aggregatable` 跑 3 次假调用（usage 逐次不同），
    断言账本里 reserve/settle 成对、settle 的 token/费用逐次波动可算极差与离散度、
    并与 `p081-summary-*.json` 的 spent/committed、`run*.json` 的 usage、
    `*.usage_audit.jsonl` 三方对账；call_id 前缀可把这批记录归属到同一批次。
- 行 180 **S10-3「离线/重复 PDF 正文与档案一致」原判 P**：既有用例只证明 PDF 来自该档案，
  没有逐字比对。
  → `test_s10_pdf_body_bound_to_frozen_archive` 断言同一档案重复导出正文逐字一致、
    PDF 正文覆盖该档案报告的全部二级标题、包含该档案冻结结论字段，封面 meta 绑定
    archive_id/命盘版本/档案状态；并如实记录既有契约：聊天正文 narrative_text 不进 PDF，
    一致性以冻结结论（structured_json.local_analysis）为准。
- 行 181 **S10-4「旧版始终导出旧内容」原判 P**：原证据 e23 是历史证据，非断言级。
  → `test_s10_old_version_pdf_unchanged_after_new_revision` 构造 v1 → 提修订 → 发布 v2，
    断言 v2 发布后导出 v1 的正文与 v1 发布时逐字一致（封面状态变为 superseded，
    且不含 v2 的档号/修订标记），而 v2 导出体现修订后的结论。

测试隔离：SQLite 走 tmp_path；反熵 runner 的账本/输出目录全部落在 tmp_path；
PDF 任务的文件（`report_<job_id>.pdf`）在取回后立即删除，不在仓库留下产物。
"""
import copy
import importlib.util
import io
import json
import os
import re
import statistics
import sys
import tempfile
import time
from pathlib import Path

import pytest
from pypdf import PdfReader

REPO = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(REPO))

spec = importlib.util.spec_from_file_location('api_server', 'api_server.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

from fastapi.testclient import TestClient
from stub_text import stub_analysis_text

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}
_CHART = {'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male'}
_MESSAGE = '请分析我的财运'
_META_RE = re.compile(r'^档案\s.*状态\s')


def _load_module(name, path):
    module_spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(module_spec)
    sys.modules[name] = module
    module_spec.loader.exec_module(module)
    return module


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


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 's10export.db'))
    api.data_store.init_db()
    api.chart_cache._cache.clear()
    api._ARCHIVE_INFLIGHT.clear()

    def stream(chart, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', stream)
    return TestClient(api.app)


def _publish(client):
    chart_resp = client.post('/api/chart', json=_CHART, headers=_HEADERS)
    assert chart_resp.status_code == 200, chart_resp.text
    chart_id = chart_resp.json()['chart_id']
    resp = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': _MESSAGE,
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert resp.status_code == 200, resp.text
    done = [d for name, d in _parse_sse(resp.text) if name == 'done']
    assert done and done[0].get('archive_id'), f'未收到发布完成事件：{resp.text[:400]}'
    return chart_id, done[0]['archive_id']


def _pdf_text(content):
    reader = PdfReader(io.BytesIO(content))
    return '\n'.join((page.extract_text() or '') for page in reader.pages)


def _meta_line(text):
    for line in text.splitlines():
        stripped = line.strip()
        if _META_RE.match(stripped):
            return stripped
    return ''


def _body_lines(text):
    """去掉封面 meta 行后的正文行；用于逐字比对同一档案两次导出。"""
    return [line.strip() for line in text.splitlines()
            if line.strip() and not _META_RE.match(line.strip())]


def _cleanup_pdf(job_id):
    candidates = {(api._pdf_jobs.get(job_id) or {}).get('pdf_path'),
                  str(REPO / f'report_{job_id}.pdf'),
                  os.path.join(tempfile.gettempdir(), f'report_{job_id}.pdf')}
    for path in candidates:
        if path and os.path.isfile(path):
            try:
                os.unlink(path)
            except OSError:
                pass


def _export_pdf(client, chart_id, archive_id):
    resp = client.post('/api/analyze/pdf', json={
        'chart_id': chart_id, 'mode': 1, 'archive_id': archive_id,
    }, headers=_HEADERS)
    assert resp.status_code == 200, resp.text
    job_id = resp.json()['job_id']
    try:
        payload = None
        for _ in range(150):
            status_resp = client.get(f'/api/jobs/{job_id}', headers=_HEADERS)
            assert status_resp.status_code == 200, status_resp.text
            payload = status_resp.json()
            if payload['status'] == 'done':
                break
            assert payload['status'] != 'error', f'PDF 任务失败：{payload.get("error")}'
            time.sleep(0.2)
        assert payload and payload['status'] == 'done', f'PDF 任务未完成：{payload}'
        downloaded = client.get(f'/api/jobs/{job_id}/download', headers=_HEADERS)
        assert downloaded.status_code == 200, downloaded.text
        assert downloaded.content[:4] == b'%PDF', '下载内容不是 PDF'
        return downloaded.content
    finally:
        _cleanup_pdf(job_id)


# ---------------------------------------------------------------------------
# S10-2：反熵批次逐次记录的波动必须可聚合、可三方对账
# ---------------------------------------------------------------------------

def _tree(root):
    return sorted(str(path.relative_to(root)) for path in root.rglob('*'))


def test_s10_raw_call_variance_is_aggregatable(tmp_path, monkeypatch):
    user_dir = tmp_path / 'userdata' / 'XuanJiZi'
    user_dir.mkdir(parents=True)
    monkeypatch.setenv('LOCALAPPDATA', str(tmp_path / 'userdata'))
    monkeypatch.setenv('BAZI_USER_DATA_DIR', str(user_dir))
    monkeypatch.setenv('DEEPSEEK_API_KEY', 'unit-test-placeholder')
    user_before = _tree(user_dir)

    runner = _load_module('p081_exec_runner_s10var', REPO / 'scripts' / 'p081_exec_runner.py')
    usages = [
        {'prompt_tokens': 1000, 'completion_tokens': 2000, 'total_tokens': 3000},
        {'prompt_tokens': 1100, 'completion_tokens': 2100, 'total_tokens': 3200},
        {'prompt_tokens': 1200, 'completion_tokens': 2200, 'total_tokens': 3400},
    ]
    calls = []

    def fake_transport(*, timeout_seconds=120.0, opener=None):
        def _send(wire):
            assert wire.get('_retry_forbidden') is True, '旁路调用必须显式禁止重试'
            payload = wire['payload']
            calls.append(payload)
            return {
                'model': payload.get('model'),
                'choices': [{'message': {'content': stub_analysis_text({})},
                             'finish_reason': 'stop'}],
                'usage': dict(usages[len(calls) - 1]),
            }
        return _send

    monkeypatch.setattr(runner, 'http_transport', fake_transport)

    out_dir = tmp_path / 'bypass_out'
    ledger = tmp_path / 'bypass_ledger.jsonl'
    rc = runner.main([
        '--phase', 'P0', '--groups', 'TC001', '--runs', '3',
        '--hard-cap', '50', '--ledger', str(ledger), '--out-dir', str(out_dir),
    ])
    assert rc == 0
    assert len(calls) == 3, f'应发生 3 次假调用，实际 {len(calls)}'

    entries = [json.loads(line) for line in
               ledger.read_text(encoding='utf-8').splitlines() if line.strip()]
    reserves = [e for e in entries if e['kind'] == 'reserve']
    settles = [e for e in entries if e['kind'] == 'settle']
    assert len(reserves) == 3, f'每次调用应有一条 reserve，实际 {len(reserves)}'
    assert len(settles) == 3, f'每次调用应有一条 settle，实际 {len(settles)}'
    assert all(e['cost_usd'] is None for e in reserves), 'reserve 不得携带已结算费用'
    assert len({e['reserved_cost_usd'] for e in reserves}) == 1, \
        '同一参数下预留上限必须稳定可比'
    assert all(str(e['call_id']).startswith('P0-TC001') for e in entries), \
        'call_id 前缀必须能把这批记录归属到 P0/TC001 批次'

    ordered = sorted(settles, key=lambda e: e['run_idx'])
    assert [(e['in_tokens'], e['out_tokens']) for e in ordered] == \
        [(u['prompt_tokens'], u['completion_tokens']) for u in usages], \
        'settle 必须记录逐次真实 usage'

    costs = [e['cost_usd'] for e in ordered]
    assert len(set(costs)) == 3, '逐次费用应逐 run 不同（本次假 provider 每 run 用量递增）'
    assert max(costs) > min(costs)
    assert statistics.pstdev(costs) > 0, '费用序列应可算出非零离散度'

    summary = json.loads((out_dir / 'p081-summary-P0.json').read_text(encoding='utf-8'))
    assert summary['calls'] == 3
    assert summary['spent_usd'] == pytest.approx(sum(costs), abs=1e-9), \
        '汇总 spent 必须等于逐次 settle 费用之和'
    assert summary['committed_usd'] == pytest.approx(sum(costs), abs=1e-9)
    assert summary['reserved_usd'] == 0, '全部结算后不得残留预留'
    mean_cost = sum(costs) / len(costs)
    assert mean_cost == pytest.approx(summary['spent_usd'] / summary['calls'], abs=1e-12)
    assert (max(costs) - min(costs)) > 0 and mean_cost > 0

    for index, usage in enumerate(usages, start=1):
        run_doc = json.loads((out_dir / 'TC001' / f'run{index}.json').read_text(encoding='utf-8'))
        assert (run_doc['usage']['prompt_tokens'], run_doc['usage']['completion_tokens']) == \
            (usage['prompt_tokens'], usage['completion_tokens']), \
            f'run{index}.json 的 usage 必须与 settle 对账'
        assert run_doc['call_id'] in {e['call_id'] for e in ordered}

    audit_path = ledger.with_suffix('.usage_audit.jsonl')
    assert audit_path.is_file(), '旁路批次必须产出 usage 审计明细'
    audits = [json.loads(line) for line in
              audit_path.read_text(encoding='utf-8').splitlines() if line.strip()]
    assert [(a['call_id'],
             a['provider_usage']['prompt_tokens'],
             a['provider_usage']['completion_tokens']) for a in audits] == \
        [(e['call_id'], e['in_tokens'], e['out_tokens']) for e in ordered], \
        'usage 审计明细必须与账本 settle 逐条一致'

    # 旁路不得污染产品库/用户目录/仓库根
    assert _tree(user_dir) == user_before, '旁路运行改动了用户数据目录'
    assert not (user_dir / 'bazi_data.db').exists(), '旁路不得创建产品数据库'
    assert not (REPO / 'bypass_ledger.jsonl').exists(), '账本不得落到仓库根'
    assert not (REPO / 'bypass_out').exists(), '输出目录不得落到仓库根'


# ---------------------------------------------------------------------------
# S10-3：PDF 正文来自冻结档案，重复导出逐字一致
# ---------------------------------------------------------------------------

def test_s10_pdf_body_bound_to_frozen_archive(client):
    chart_id, archive_id = _publish(client)
    report_resp = client.post('/api/analyze', json={
        'chart_id': chart_id, 'mode': 1, 'archive_id': archive_id,
    }, headers=_HEADERS)
    assert report_resp.status_code == 200, report_resp.text
    report = report_resp.json()
    assert report['archive_id'] == archive_id, '报告必须绑定所导出的档案'
    markdown = report['report']

    text_first = _pdf_text(_export_pdf(client, chart_id, archive_id))
    text_second = _pdf_text(_export_pdf(client, chart_id, archive_id))
    assert text_first == text_second, '同一档案重复导出必须逐字一致（离线确定性）'

    heads = [line[3:].strip() for line in markdown.splitlines() if line.startswith('## ')]
    assert len(heads) >= 5, f'报告 markdown 章节标题过少：{heads}'
    assert any(head.startswith('一、') for head in heads)
    for head in heads:
        assert head in text_first, f'PDF 正文缺少档案报告章节：{head}'

    conclusions = api.data_store.get_archive(archive_id)['structured_json']['local_analysis']
    pattern = conclusions.get('pattern') or {}
    wangshuai = conclusions.get('wangshuai') or {}
    for expected in (pattern.get('name'), pattern.get('verdict'), str(wangshuai.get('total'))):
        assert expected and expected != 'None', '档案冻结结论应包含格局/旺衰字段'
        assert expected in text_first, f'PDF 正文缺少档案冻结结论字段 {expected!r}'

    meta = _meta_line(text_first)
    assert meta, 'PDF 封面必须带档案 meta 行'
    assert archive_id[-8:] in meta, '封面必须绑定本档案 archive_id'
    assert '命盘 v1' in meta
    assert '状态 published' in meta
    # 既有契约：聊天正文 narrative_text 不进入 PDF；「与档案一致」以冻结结论为准，不作伪造断言
    assert api.data_store.get_archive(archive_id)['narrative_text'] not in text_first


# ---------------------------------------------------------------------------
# S10-4：新版发布后，旧版导出必须仍是旧内容
# ---------------------------------------------------------------------------

def test_s10_old_version_pdf_unchanged_after_new_revision(client):
    chart_id, v1_id = _publish(client)
    before_archive = api.data_store.get_archive(v1_id)
    text_before = _pdf_text(_export_pdf(client, chart_id, v1_id))
    body_before = _body_lines(text_before)
    meta_before = _meta_line(text_before)
    assert '状态 published' in meta_before
    assert v1_id[-8:] in meta_before

    fact = client.post(f'/api/charts/{chart_id}/facts', json={
        'fact_type': 'life_event', 'fact_key': '子女', 'fact_value': '已有一子',
    }, headers=_HEADERS)
    assert fact.status_code == 200, fact.text
    fact_id = fact.json()['fact']['id']
    revision_resp = client.post(f'/api/archives/{v1_id}/revisions', json={
        'reason': '2026-10 用户补充子女事实，仅影响期运分析范围', 'fact_ids': [fact_id],
    }, headers=_HEADERS)
    assert revision_resp.status_code == 200, revision_resp.text
    revision_id = revision_resp.json()['revision']['id']

    # 让 v2 的冻结结论与 v1 明显不同（不改正文，避免触发正文/结论一致性校验）
    conclusions = copy.deepcopy(before_archive['structured_json']['local_analysis'])
    conclusions['pattern']['name'] = '食神格-修订标记X'
    conclusions['wangshuai']['grade'] = '身强-修订标记Y'
    publish = client.post(f'/api/archives/{v1_id}/revisions/{revision_id}/publish', json={
        'narrative_text': stub_analysis_text(api._get_chart(chart_id)),
        'conclusions': conclusions,
    }, headers=_HEADERS)
    assert publish.status_code == 200, publish.text
    published = publish.json()
    v2_id = published['archive']['id']
    assert v2_id != v1_id
    assert published['superseded_archive_id'] == v1_id

    text_after = _pdf_text(_export_pdf(client, chart_id, v1_id))
    assert _body_lines(text_after) == body_before, \
        'v2 发布后导出 v1，正文必须与 v1 发布时逐字一致'
    meta_after = _meta_line(text_after)
    assert v1_id[-8:] in meta_after, '旧版导出仍必须绑定旧档案编号'
    assert '状态 superseded' in meta_after, '旧档案状态必须反映为 superseded'
    assert v2_id[-8:] not in meta_after, '导出 v1 不得混入 v2 档号'
    assert '修订标记X' not in text_after and '修订标记Y' not in text_after

    text_v2 = _pdf_text(_export_pdf(client, chart_id, v2_id))
    meta_v2 = _meta_line(text_v2)
    assert v2_id[-8:] in meta_v2 and '状态 published' in meta_v2
    assert v1_id[-8:] not in meta_v2
    assert '食神格-修订标记X' in text_v2 and '身强-修订标记Y' in text_v2, \
        'v2 导出必须体现本次修订后的冻结结论'
    assert _body_lines(text_v2) != body_before, 'v2 正文不得等同于旧版正文'

    # 再次导出 v1，仍与最初逐字一致（旧版导出不随后续发布漂移）
    text_v1_again = _pdf_text(_export_pdf(client, chart_id, v1_id))
    assert _body_lines(text_v1_again) == body_before
