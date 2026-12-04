#!/usr/bin/env python3
"""P05：主题规则清单登记（R-P05-1）与冲突并列展示（R-P05-2）。

目标 §7 P05：跨流派冲突保留适用条件，单一 UI 口径不能靠删证据掩盖争议；
提示词分支（sihechu/career/marriage）规则散在 PromptEngine，须登记进 rule_registry。
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import prompt_engine  # noqa: E402
import rule_registry  # noqa: E402
import _pdf_text  # noqa: E402

spec = importlib.util.spec_from_file_location('api_server', 'api_server.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

from fastapi.testclient import TestClient  # noqa: E402

from stub_text import stub_analysis_text  # noqa: E402

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}

_CONFLICT_IDS = {rid for pair in rule_registry.CONFLICTS for rid in pair}


# ---------- R-P05-1：主题规则清单 ----------

def test_theme_rules_registered_for_every_prompt_branch():
    assert set(rule_registry.THEME_RULES) == set(prompt_engine.SYSTEM_PROMPTS), \
        '每个提示词分支都必须有登记的规则清单'
    for topic, ids in rule_registry.THEME_RULES.items():
        assert ids, f'{topic}: 规则清单为空'
        for rid in ids:
            assert rid in rule_registry.RULES_BY_ID, f'{topic}: 未登记的规则 {rid}'


def test_conflict_pair_preserved_in_every_theme():
    for topic, ids in rule_registry.THEME_RULES.items():
        missing = _CONFLICT_IDS - set(ids)
        assert not missing, f'{topic}: 冲突规则被主题口径裁掉 {missing}'


def test_theme_rule_ids_unknown_topic_falls_back():
    ids = rule_registry.theme_rule_ids('nonexistent')
    assert ids == rule_registry.THEME_RULES['sihechu']


# ---------- R-P05-2：档案冻结冲突对与展示 ----------

@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 'p05b.db'))
    api.data_store.init_db()
    return TestClient(api.app)


def _make_chart(client):
    r = client.post('/api/chart', json={
        'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()['chart_id']


def _publish_archive(client, chart_id, monkeypatch):
    def ok_stream(chart, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', ok_stream)
    monkeypatch.setattr(api, '_get_kb', lambda: None)
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': '请分析我的格局与用神',
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    rows = api.data_store.list_chart_archives(chart_id)
    assert rows and rows[0].get('status') == 'published', rows[:1]
    return rows[0]


def _rule_set(archive):
    evidence = archive.get('evidence_json')
    if isinstance(evidence, str):
        evidence = json.loads(evidence or '[]')
    for item in evidence or []:
        if isinstance(item, dict) and item.get('kind') == 'rule_set':
            return item
    return {}


def test_published_archive_freezes_theme_and_conflicts(client, monkeypatch):
    chart_id = _make_chart(client)
    archive = _publish_archive(client, chart_id, monkeypatch)
    rule_set = _rule_set(archive)
    assert rule_set.get('version'), rule_set
    assert set(rule_set.get('theme_rule_ids') or []) == set(rule_registry.THEME_RULES['sihechu'])
    conflicts = rule_set.get('conflicts') or []
    assert conflicts, '发布档案未登记冲突对'
    pair = conflicts[0]
    assert (pair['left'] or {}).get('name') and (pair['right'] or {}).get('name')
    note = api._archive_conflict_note(archive)
    assert '流派冲突' in note and '并列保留' in note


def test_analyze_response_carries_conflict_note(client, monkeypatch):
    chart_id = _make_chart(client)
    archive = _publish_archive(client, chart_id, monkeypatch)
    r = client.post('/api/analyze', json={
        'chart_id': chart_id, 'mode': 1, 'archive_id': archive['id'],
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    body = r.json()
    assert '流派冲突' in body.get('conflict_note') or '', body.get('conflict_note')
    assert body.get('conflict_note') == api._archive_conflict_note(
        json.loads(json.dumps(archive, default=str)))


def test_pdf_cover_renders_conflict_note(tmp_path):
    pytest.importorskip('fpdf')
    if not _pdf_text.available():
        pytest.skip('pdftotext 与 pypdf 都不可用')
    md = tmp_path / 'r.md'
    md.write_text('# 测试报告\n\n核心判断：日主丙火生于未月，身弱。\n', encoding='utf-8')
    pdf = tmp_path / 'r.pdf'
    import report_to_pdf
    report_to_pdf.generate_pdf(str(md), str(pdf), meta={
        'archive_id': 'a' * 32, 'chart_version': 2, 'archive_status': 'published',
        'conflict_note': '流派冲突 调候×格局用神（两法并列保留）',
    })
    out = _pdf_text.extract_text(pdf) or ''
    assert '流派冲突' in out and '并列保留' in out
