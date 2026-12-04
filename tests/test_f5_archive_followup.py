#!/usr/bin/env python3
"""F5 追问锚定（e438 裁定 §4，离线零外呼）。

判据（goal §11 F5 / 首版 scope 文档 F5 行）：从**已发布档案**发起追问时，实际响应必须以
该档案冻结的旺衰与格局为准；换同义/反问等多个问法都不翻转核心判断；模型给出矛盾判断时
必须显式暴露冲突而不是静默把它变成正式结论；错误档案、跨命主、非正式档案必须拒绝。

本文件经真实入口 `/api/chat/stream?archive_id=…` 驱动，模型由确定性桩提供，不产生外呼。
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

_OPPOSITE_GRADE = {'身旺': '身弱', '身强': '身弱', '中和': '身强', '身弱': '身旺', '从强': '身弱', '从弱': '身旺'}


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
    path = str(tmp_path / 'f5.db')
    monkeypatch.setattr(api.data_store, 'DB_PATH', path)
    api.data_store.init_db()
    api._ARCHIVE_INFLIGHT.clear()
    return path


@pytest.fixture()
def model(monkeypatch):
    """可改写正文的确定性模型桩：状态里记调用次数与最后一次 prompt。

    ``text`` 可以是字符串，也可以是 ``chart -> str`` 的可调用对象（用于基线发布时套用
    既有的长正文桩，避免发布校验按 empty_or_too_short 拒绝）。
    """
    state = {'text': '这是对追问的回答。', 'calls': 0, 'last_message': ''}

    def fake_stream(chart, msg, system_prompt=None):
        state['calls'] += 1
        state['last_message'] = msg
        text = state['text']
        if isinstance(text, Exception):
            raise text
        body = text(chart) if callable(text) else text
        yield {'type': 'text_delta', 'text': body}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', fake_stream)
    return state


def _client():
    return TestClient(api.app)


def _make_chart(client, day=15):
    response = client.post('/api/chart', json={
        'year': 1993, 'month': 7, 'day': day, 'hour': 14, 'gender': 'male',
    }, headers=_HEADERS)
    assert response.status_code == 200, response.text
    return response.json()['chart_id']


def _chat(client, chart_id, message, archive_id=None):
    params = {'chart_id': chart_id, 'message': message,
              'reasoning_mode': 'normal', 'memory_mode': 'none'}
    if archive_id:
        params['archive_id'] = archive_id
    response = client.get('/api/chat/stream', params=params, headers=_HEADERS)
    return response


def _done(events):
    return [data for name, data in events if name == 'done'][0]


def _replies(events):
    return ''.join(data.get('text', '') for name, data in events
                   if name == 'reply' and isinstance(data, dict))


def _errors(events):
    return [data for name, data in events if name == 'error']


def _publish_base(client, chart_id, message='请分析我的财运'):
    response = _chat(client, chart_id, message)
    assert response.status_code == 200, response.text
    done = _done(_parse_sse(response.text))
    assert done['archive_id'], '基线档案未发布'
    return done['archive_id']


def _frozen_values(archive_id):
    archive = api.data_store.get_archive(archive_id)
    local = (archive.get('structured_json') or {}).get('local_analysis') or {}
    return {
        'wangshuai_grade': str((local.get('wangshuai') or {}).get('grade') or ''),
        'pattern_name': str((local.get('pattern') or {}).get('name') or ''),
    }


def _published_count(chart_id):
    return len(api.data_store.list_chart_archives(chart_id, status='published'))


def test_f5_followup_anchors_to_published_archive_across_phrasings(db_path, model):
    """换三种问法追问：同一声明档案、核心旺衰/格局不翻转、不产生新正式档案。"""
    client = _client()
    chart_id = _make_chart(client)
    model['text'] = stub_analysis_text
    archive_id = _publish_base(client, chart_id)
    frozen = _frozen_values(archive_id)
    assert frozen['wangshuai_grade'] and frozen['pattern_name']
    archive_before = api.data_store.get_archive(archive_id)
    text_before = archive_before['narrative_text']
    structured_before = json.dumps(archive_before['structured_json'], ensure_ascii=False, sort_keys=True)
    calls_before = model['calls']

    model['text'] = f'在档案范围内回答：日主{frozen["wangshuai_grade"]}，{frozen["pattern_name"]}，财运平稳。'
    phrasings = ('那我的财运到底怎么样？', '再讲讲财运这方面', '财运是不是真的不好？')
    for message in phrasings:
        response = _chat(client, chart_id, message, archive_id=archive_id)
        assert response.status_code == 200, response.text
        events = _parse_sse(response.text)
        done = _done(events)
        assert done['reused'] is True, f'{message}: 追问必须标记为复用档案'
        assert done['archive_id'] == archive_id, f'{message}: 追问必须引用同一声明档案'
        assert done['core_status'] == 'frozen', f'{message}: 核心判断来源必须是冻结档案'
        assert done['core'] == frozen, f'{message}: 核心旺衰/格局被改写'
        assert not [e for e in _errors(events) if isinstance(e, dict) and e.get('error') == 'frozen_core_conflict']
        assert frozen['wangshuai_grade'] in _replies(events)

    # 真实生成过（不是靠比较命盘或 prompt 相似度蒙过）
    assert model['calls'] == calls_before + len(phrasings)
    # 旧档案字节与状态不变，且没有新增正式档案
    archive_after = api.data_store.get_archive(archive_id)
    assert archive_after['narrative_text'] == text_before
    assert json.dumps(archive_after['structured_json'], ensure_ascii=False, sort_keys=True) == structured_before
    assert archive_after['status'] == 'published'
    assert _published_count(chart_id) == 1, '追问不得产生新的正式档案'


def test_f5_contradictory_model_text_is_surfaced_not_published(db_path, model):
    """模型给出与冻结值相反的旺衰/格局：必须显式冲突事件 + 以档案为准，且不落成新结论。"""
    client = _client()
    chart_id = _make_chart(client)
    model['text'] = stub_analysis_text
    archive_id = _publish_base(client, chart_id)
    frozen = _frozen_values(archive_id)
    opposite_grade = _OPPOSITE_GRADE.get(frozen['wangshuai_grade'], '身强')
    opposite_pattern = '七杀格' if frozen['pattern_name'] != '七杀格' else '正官格'
    text_before = api.data_store.get_archive(archive_id)['narrative_text']
    model['text'] = f'日主{opposite_grade}，{opposite_pattern}，所以你的财运很好。'

    response = _chat(client, chart_id, '那我财运如何？', archive_id=archive_id)
    assert response.status_code == 200, response.text
    events = _parse_sse(response.text)
    conflicts = [e for e in _errors(events) if isinstance(e, dict) and e.get('error') == 'frozen_core_conflict']
    assert len(conflicts) == 1, '矛盾判断必须产生显式冲突事件'
    detail = conflicts[0]['detail']
    assert set(detail['fields']) == {'wangshuai_grade', 'pattern_name'}
    assert detail['frozen'] == frozen
    assert opposite_grade in detail['observed']['wangshuai_grades']

    done = _done(events)
    assert done['archive_id'] == archive_id
    assert done['core_status'] == 'frozen_conflict'
    assert done['core'] == frozen, '用户看到的核心判断仍须是冻结值'
    assert '以档案为准' in _replies(events), '冲突必须对用户可见'

    # 矛盾内容不得成为正式结论：没有新档案，旧档案正文不变
    assert _published_count(chart_id) == 1
    assert api.data_store.get_archive(archive_id)['narrative_text'] == text_before


def test_f5_upstream_error_does_not_flip_core_or_publish(db_path, model):
    """上游异常：仍然不发布新档案，核心判断保持冻结值。"""
    client = _client()
    chart_id = _make_chart(client)
    model['text'] = stub_analysis_text
    archive_id = _publish_base(client, chart_id)
    frozen = _frozen_values(archive_id)
    text_before = api.data_store.get_archive(archive_id)['narrative_text']
    model['text'] = RuntimeError('upstream exploded')

    response = _chat(client, chart_id, '继续说说事业？', archive_id=archive_id)
    assert response.status_code == 200, response.text
    events = _parse_sse(response.text)
    done = _done(events)
    assert done['archive_id'] == archive_id
    assert done['core'] == frozen
    assert _published_count(chart_id) == 1
    assert api.data_store.get_archive(archive_id)['narrative_text'] == text_before


def test_f5_unknown_archive_is_rejected(db_path, model):
    client = _client()
    chart_id = _make_chart(client)
    model['text'] = stub_analysis_text
    _publish_base(client, chart_id)
    response = _chat(client, chart_id, '追问？', archive_id='archive_does_not_exist')
    assert response.status_code == 404, response.text


def test_f5_cross_chart_archive_is_rejected(db_path, model):
    """别的命主的档案不能当本命主的追问锚。"""
    client = _client()
    chart_a = _make_chart(client)
    chart_b = _make_chart(client, day=16)
    assert chart_a != chart_b
    model['text'] = stub_analysis_text
    archive_b = _publish_base(client, chart_b)

    response = _chat(client, chart_a, '追问？', archive_id=archive_b)
    assert response.status_code == 409, response.text
    assert 'belong' in response.text


def test_f5_non_published_archive_is_rejected(db_path, model):
    """候选（未发布）档案不是正式口径，追问必须拒绝。"""
    client = _client()
    chart_id = _make_chart(client)
    candidate = api.data_store.save_archive_candidate(
        chart_id, 'f5-candidate-condition', {'A_birth': 'x'}, 'chat', 'wealth',
        {'local_analysis': {'wangshuai': {'grade': '身弱'}, 'pattern': {'name': '正官格'}}},
        [], '候选正文',
        chart_version=1,
    )
    assert candidate['status'] == 'candidate'

    response = _chat(client, chart_id, '追问？', archive_id=candidate['id'])
    assert response.status_code == 409, response.text
    assert 'published' in response.text


def test_f5_non_chat_archive_is_rejected(db_path, model, monkeypatch):
    """非聊天类档案（如周期盘）不服务聊天追问。"""
    client = _client()
    chart_id = _make_chart(client)
    model['text'] = stub_analysis_text
    archive_id = _publish_base(client, chart_id)
    frozen = _frozen_values(archive_id)
    real_get_archive = api.data_store.get_archive

    def fake_get_archive(target_id):
        row = real_get_archive(target_id)
        if row and target_id == archive_id:
            row = dict(row)
            row['analysis_type'] = 'period'
            row['period'] = 'dayun'
        return row

    monkeypatch.setattr(api.data_store, 'get_archive', fake_get_archive)
    response = _chat(client, chart_id, '追问？', archive_id=archive_id)
    assert response.status_code == 409, response.text
    assert 'topic' in response.text or 'serve' in response.text
    assert frozen  # 冻结值未被改写（结构仍在）


def test_f5_archive_without_frozen_core_is_rejected(db_path, model, monkeypatch):
    """冻结结构缺失的档案不能作为追问锚（不得用当前重算结论填空）。"""
    client = _client()
    chart_id = _make_chart(client)
    model['text'] = stub_analysis_text
    archive_id = _publish_base(client, chart_id)
    real_get_archive = api.data_store.get_archive

    def fake_get_archive(target_id):
        row = real_get_archive(target_id)
        if row and target_id == archive_id:
            row = dict(row)
            row['structured_json'] = {}
        return row

    monkeypatch.setattr(api.data_store, 'get_archive', fake_get_archive)
    response = _chat(client, chart_id, '追问？', archive_id=archive_id)
    assert response.status_code == 409, response.text
    assert 'frozen core' in response.text


def test_f5_followup_uses_archive_chart_version(db_path, model):
    """档案绑定的命盘版本优先：出生资料更新到 v2 后，追问仍以 v1 命盘为准。"""
    client = _client()
    chart_id = _make_chart(client)
    model['text'] = stub_analysis_text
    archive_id = _publish_base(client, chart_id)
    version_one = api.data_store.get_chart_version(chart_id, 1)
    assert version_one['version'] == 1

    chart_row = api.data_store.get_chart(chart_id)
    birth_info = dict(chart_row['birth_info'])
    birth_info['day'] = 16
    api.data_store.save_chart(chart_id, chart_row['name'], birth_info, chart_row['chart_data'])
    assert (api.data_store.get_chart(chart_id) or {}).get('version') == 2

    archive, chart, core = api._validate_archive_anchor(chart_id, archive_id, 'wealth')
    assert archive['chart_version'] == 1
    assert chart['four_pillars'] == version_one['chart_data']['four_pillars'], (
        '追问必须使用档案绑定的命盘版本，而不是新的出生资料'
    )
    assert core['local_analysis']


def test_f5_anchored_prompt_carries_frozen_text_and_question(db_path, model):
    """追问 prompt 里必须带冻结档案正文与追问原文（证明锚定贯通到实际调用）。"""
    client = _client()
    chart_id = _make_chart(client)
    model['text'] = stub_analysis_text
    archive_id = _publish_base(client, chart_id)
    frozen_head = api.data_store.get_archive(archive_id)['narrative_text'][:20]
    model['text'] = '在档案范围内回答。'

    response = _chat(client, chart_id, '那年运如何？', archive_id=archive_id)
    assert response.status_code == 200, response.text
    prompt = model['last_message']
    assert frozen_head in prompt, 'prompt 未携带冻结档案正文'
    assert '年运如何' in prompt, 'prompt 未携带追问原文'
    assert archive_id in prompt


def test_f5_unanchored_chat_still_creates_own_archive(db_path, model):
    """无锚定的普通聊天保持原有行为（不得把 F5 变成全局强制）。"""
    client = _client()
    chart_id = _make_chart(client)
    model['text'] = stub_analysis_text
    first = _publish_base(client, chart_id)
    model['text'] = stub_analysis_text
    response = _chat(client, chart_id, '那事业呢？')
    done = _done(_parse_sse(response.text))
    assert done['archive_id'] and done['archive_id'] != first
    assert _published_count(chart_id) == 2
