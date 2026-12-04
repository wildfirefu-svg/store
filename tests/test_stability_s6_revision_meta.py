#!/usr/bin/env python3
"""S6-2/S6-3 断言级补测：事实层不改写出生资料；修订候选必须能回读原因/差异/范围。

判据映射（docs/acceptance/software-delivery/r13-2026-10-22/stability-obligation-assertion-map.md）：

- 行 120 **S6-2「不篡改出生资料」原判 P**：既有事实操作用例只比对旧档案是否变化，
  没有断言 `charts` / `chart_versions` 的出生资料行不被事实层改写。
  → `test_s6_fact_layer_does_not_rewrite_birth_rows` 断言事实新增/撤回前后
    两类行的全部列、`/api/charts/{id}/data`、`/api/charts/{id}/versions/1` 逐字段不变；
     并断言随后生成的新条件档案只在 `H_facts` 上不同，`A_birth` / `C_chart_content` 不变。
- 行 121 **S6-3「候选修订有原因/差异/范围」原判 G**：既有用例只在请求侧传 reason，
  没有断言 reason 能被回读，也没有断言 diff / 适用范围字段。
  → `test_s6_revision_candidate_records_reason_diff_scope` 断言 reason、fact_ids、
     diff_json（base 档号/base 条件/新增事实/影响范围/状态语义）与 impact_scope 均可从
     POST 响应与 GET 列表回读；空原因被 422 拒绝且不产生候选。
- 行 122 **S6-4 既有判定 C**：`test_s6_revision_publish_keeps_old_version_readable`
  顺带复核「发布新版后旧版仍可读、正文原样」，并断言已 superseded 的档案不能再提修订。

全部离线：TestClient + stub 文本，零外呼、零真实模型调用。
"""
import importlib.util
import json
import os
import sqlite3
import sys
from contextlib import closing

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

spec = importlib.util.spec_from_file_location('api_server', 'api_server.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

from fastapi.testclient import TestClient
from stub_text import stub_analysis_text

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}
_CHART = {'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male'}
_MESSAGE = '请分析我的财运'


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


def _chat(client, chart_id, counter):
    resp = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': _MESSAGE,
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert resp.status_code == 200, resp.text
    done = [d for name, d in _parse_sse(resp.text) if name == 'done']
    assert done, f'未收到 done 事件：{resp.text[:400]}'
    return done[0]


def _db_rows(db_path):
    """直接读 SQLite，绕开 API，检查出生资料行是否被事实/修订层改写。"""
    with closing(sqlite3.connect(db_path)) as conn:
        conn.row_factory = sqlite3.Row
        charts = [dict(r) for r in conn.execute('SELECT * FROM charts ORDER BY chart_id')]
        versions = [dict(r) for r in conn.execute(
            'SELECT * FROM chart_versions ORDER BY chart_id, version')]
    return charts, versions


def _add_fact(client, chart_id, fact_type, fact_key, fact_value, note=None):
    body = {'fact_type': fact_type, 'fact_key': fact_key, 'fact_value': fact_value}
    if note:
        body['note'] = note
    resp = client.post(f'/api/charts/{chart_id}/facts', json=body, headers=_HEADERS)
    assert resp.status_code == 200, resp.text
    return resp.json()['fact']


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 's6meta.db'))
    api.data_store.init_db()
    api.chart_cache._cache.clear()
    api._ARCHIVE_INFLIGHT.clear()
    counter = []

    def stream(chart, msg, system_prompt=None):
        counter.append(msg)
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', stream)
    client = TestClient(api.app)
    resp = client.post('/api/chart', json=_CHART, headers=_HEADERS)
    assert resp.status_code == 200, resp.text
    return client, resp.json()['chart_id'], counter


def test_s6_fact_layer_does_not_rewrite_birth_rows(env):
    """S6-2：新增/撤回咨询事实不得改写出生资料（charts / chart_versions）。"""
    client, chart_id, counter = env
    db_path = api.data_store.DB_PATH

    first = _chat(client, chart_id, counter)
    assert first.get('archive_id') and first.get('condition_key')
    assert len(counter) == 1

    charts_before, versions_before = _db_rows(db_path)
    assert charts_before and charts_before[0]['birth_info'], '出生资料必须已持久化'
    assert charts_before[0]['chart_data']
    assert versions_before and versions_before[0]['birth_info']
    data_before = client.get(f'/api/charts/{chart_id}/data', headers=_HEADERS).json()
    version_before = client.get(f'/api/charts/{chart_id}/versions/1', headers=_HEADERS).json()

    child_fact = _add_fact(client, chart_id, 'life_event', '子女', '已有一子', '2026-10 当面确认')
    _add_fact(client, chart_id, 'career', 'job_change_2027', '2027 年换工作')
    retract = client.post(f'/api/charts/{chart_id}/facts/{child_fact["id"]}/retract', json={
        'reason': '用户更正：实际无子女',
    }, headers=_HEADERS)
    assert retract.status_code == 200, retract.text

    charts_after, versions_after = _db_rows(db_path)
    assert charts_after == charts_before, '事实层不得改写 charts 出生资料行'
    assert versions_after == versions_before, '事实层不得改写 chart_versions 行'
    assert client.get(f'/api/charts/{chart_id}/data', headers=_HEADERS).json() == data_before
    assert client.get(f'/api/charts/{chart_id}/versions/1', headers=_HEADERS).json() == version_before

    # 事实只应进入 H_facts：新条件档案的出生层/命盘内容层必须与旧档案一致
    second = _chat(client, chart_id, counter)
    assert second['condition_key'] != first['condition_key'], '新增事实必须改变条件身份'
    assert second['archive_id'] != first['archive_id']
    old_archive = api.data_store.get_archive(first['archive_id'])
    new_archive = api.data_store.get_archive(second['archive_id'])
    assert new_archive['condition_factors']['A_birth'] == old_archive['condition_factors']['A_birth']
    assert (new_archive['condition_factors']['C_chart_content']
            == old_archive['condition_factors']['C_chart_content'])
    assert (new_archive['condition_factors'].get('H_facts')
            != old_archive['condition_factors'].get('H_facts')), 'H_facts 必须变化'

    charts_after_generation, versions_after_generation = _db_rows(db_path)
    assert charts_after_generation == charts_before
    assert versions_after_generation == versions_before


def test_s6_revision_candidate_records_reason_diff_scope(env):
    """S6-3：修订候选的原因/差异/适用范围必须可回读，空原因不得产生候选。"""
    client, chart_id, counter = env
    base = _chat(client, chart_id, counter)
    base_id, base_key = base['archive_id'], base['condition_key']
    fact = _add_fact(client, chart_id, 'life_event', '子女', '已有一子')
    reason = '2026-10 用户补充子女事实，仅影响期运分析范围'

    resp = client.post(f'/api/archives/{base_id}/revisions', json={
        'fact_ids': [fact['id']], 'reason': reason,
    }, headers=_HEADERS)
    assert resp.status_code == 200, resp.text
    revision = resp.json()['revision']

    assert revision['status'] == 'proposed'
    assert revision['reason'] == reason, '修订原因必须原样回读'
    assert revision['fact_ids'] == [fact['id']]
    diff = revision['diff_json']
    assert diff['base_archive_id'] == base_id
    assert diff['base_condition_key'] == base_key
    assert [item['id'] for item in diff['added_facts']] == [fact['id']]
    assert diff['added_facts'][0]['fact_key'] == '子女'
    assert diff['added_facts'][0]['fact_value'] == '已有一子'
    assert diff['impact_scope'] == revision['impact_scope']
    assert diff['status_effect'] == 'proposal_only:published_archive_content_unchanged'
    for part in ('period_analysis_only:topic=wealth',
                 'base_chart_unchanged:True',
                 'birth_info_immutable:True'):
        assert part in revision['impact_scope'], f'影响范围缺少 {part}'

    listed = client.get(f'/api/archives/{base_id}/revisions', headers=_HEADERS)
    assert listed.status_code == 200, listed.text
    revisions = listed.json()['revisions']
    assert [item['id'] for item in revisions] == [revision['id']]
    assert revisions[0]['reason'] == reason
    assert revisions[0]['status'] == 'proposed'

    blank = client.post(f'/api/archives/{base_id}/revisions', json={
        'fact_ids': [fact['id']], 'reason': '   ',
    }, headers=_HEADERS)
    assert blank.status_code == 422, '空原因必须被拒绝'
    assert len(client.get(f'/api/archives/{base_id}/revisions',
                          headers=_HEADERS).json()['revisions']) == 1, '被拒请求不得留下候选'

    missing = client.post('/api/archives/archive_not_exist/revisions', json={
        'fact_ids': [fact['id']], 'reason': 'x',
    }, headers=_HEADERS)
    assert missing.status_code == 404


def test_s6_revision_publish_keeps_old_version_readable(env):
    """S6-4 复核：发布修订后旧档案仍可回读、正文原样；旧档不能再提修订。"""
    client, chart_id, counter = env
    base = _chat(client, chart_id, counter)
    base_id = base['archive_id']
    before = api.data_store.get_archive(base_id)
    assert before['status'] == 'published'
    fact = _add_fact(client, chart_id, 'career', 'job_change_2027', '2027 年换工作')
    reason = '补充 2027 换工作事实'
    revision = client.post(f'/api/archives/{base_id}/revisions', json={
        'fact_ids': [fact['id']], 'reason': reason,
    }, headers=_HEADERS).json()['revision']

    publish = client.post(f'/api/archives/{base_id}/revisions/{revision["id"]}/publish', json={
        'narrative_text': stub_analysis_text(api._get_chart(chart_id)),
    }, headers=_HEADERS)
    assert publish.status_code == 200, publish.text
    payload = publish.json()
    new_id = payload['archive']['id']
    assert new_id != base_id
    assert payload['superseded_archive_id'] == base_id

    # 旧版仍可回读，且除状态外的冻结内容逐字段不变
    old = api.data_store.get_archive(base_id)
    assert old['status'] == 'superseded'
    for field in ('narrative_text', 'structured_json', 'condition_factors',
                  'chart_version', 'condition_key', 'topic'):
        assert old[field] == before[field], f'发布新版不得改写旧档案 {field}'
    detail = client.get(f'/api/archives/{base_id}', headers=_HEADERS)
    assert detail.status_code == 200, detail.text
    assert detail.json()['status'] == 'superseded'
    assert detail.json()['narrative_text'] == before['narrative_text']

    # 修订记录保留原因并标记已发布
    stored = api.data_store.get_archive_revision(revision['id'])
    assert stored['status'] == 'published'
    assert stored['reason'] == reason, '发布后原因仍必须可回读'
    assert stored['new_archive_id'] == new_id
    assert stored['decided_by'] == 'user'
    assert stored['decided_at'] and stored['published_at']

    # 新版条件只改 H_facts
    new = api.data_store.get_archive(new_id)
    for group in ('A_birth', 'B_calc_profile', 'C_chart_content', 'D_knowledge',
                  'E_prompt_model', 'F_memory', 'G_request'):
        assert new['condition_factors'][group] == before['condition_factors'][group], \
            f'{group} 不应因修订发布改变'
    assert new['condition_factors'].get('H_facts') != before['condition_factors'].get('H_facts')

    # 已 superseded 的档案不得再提修订
    again = client.post(f'/api/archives/{base_id}/revisions', json={
        'fact_ids': [fact['id']], 'reason': '重复提议',
    }, headers=_HEADERS)
    assert again.status_code == 409, again.text

    # 全程出生资料行不变
    charts, versions = _db_rows(api.data_store.DB_PATH)
    assert charts and charts[0]['birth_info'] and charts[0]['chart_data']
    assert versions and versions[0]['birth_info']
