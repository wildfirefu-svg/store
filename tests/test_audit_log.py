#!/usr/bin/env python3
"""P10：统一审计日志（R-P10-4）。

关键变更（命盘生命周期、档案状态迁移、咨询事实、修订、备份/恢复）
都落 audit_log；只记动作元数据，不含出生资料与分析正文；
GET /api/admin/audit 可按主体/动作过滤。
"""
import importlib.util
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import data_store  # noqa: E402

spec = importlib.util.spec_from_file_location('api_server', 'api_server.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

from fastapi.testclient import TestClient  # noqa: E402

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}


@pytest.fixture()
def db(tmp_path, monkeypatch):
    monkeypatch.setattr(data_store, 'DB_PATH', str(tmp_path / 'audit.db'))
    data_store.init_db()
    return data_store


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 'audit_api.db'))
    api.data_store.init_db()
    return TestClient(api.app)


_CHART = {'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'minute': 0,
          'gender': 'male', 'location': 'Beijing'}


def _chart_data():
    from bazi_calculator import compute_chart
    return json.loads(json.dumps(compute_chart(**_CHART), default=str))


def _seed_archive(db, chart_id, archive_id):
    """直接落一行 candidate 档案（满足发布门禁与 FK 的最小结构）。"""
    import sqlite3
    conn = sqlite3.connect(data_store.DB_PATH)
    conn.execute(
        """INSERT INTO analysis_archives
           (id, chart_id, condition_key, status, structured_json, evidence_json,
            narrative_text, chart_version)
           VALUES (?, ?, 'ck-audit', 'candidate', '{"k":1}',
                   '[{"kind":"rule_set","version":"rules-v1"}]', '正文', 1)""",
        (archive_id, chart_id))
    conn.commit()
    conn.close()


def _actions(db):
    return [r['action'] for r in db.list_audit_log()]


def test_chart_lifecycle_audited(db):
    chart_id = 'c-audit-1'
    v1 = db.save_chart(chart_id, '命主A', _CHART, _chart_data())
    assert v1 == 1
    db.save_chart(chart_id, '命主A改名', _CHART, _chart_data())      # 同内容改名
    v3 = db.save_chart(chart_id, '命主A', dict(_CHART, year=1994), _chart_data())  # 内容变化
    assert v3 == 2
    db.delete_chart(chart_id)
    acts = _actions(db)
    assert acts == ['chart_deleted', 'chart_version_added', 'chart_updated', 'chart_created']
    rows = db.list_audit_log(subject_type='chart', subject_id=chart_id)
    assert {r['subject_id'] for r in rows} == {chart_id}


def test_archive_transition_audited(db):
    chart_id = 'c-audit-2'
    db.save_chart(chart_id, '命主B', _CHART, _chart_data())
    archive_id = 'arc-audit-1'
    _seed_archive(db, chart_id, archive_id)
    db.transition_archive(archive_id, 'validated', reason='audit-test', actor='tester')
    db.transition_archive(archive_id, 'published', reason='audit-test', actor='tester')
    rows = db.list_audit_log(action='archive_transition')
    assert [r['detail']['to'] for r in rows] == ['published', 'validated']
    assert rows[0]['actor'] == 'tester'


def test_fact_and_revision_audited(db):
    chart_id = 'c-audit-3'
    db.save_chart(chart_id, '命主C', _CHART, _chart_data())
    fact = db.save_consultation_fact(chart_id, 'health', '职业', '教师')
    db.retract_consultation_fact(fact['id'], reason='口径有误', actor='tester')
    _seed_archive(db, chart_id, 'arc-audit-3')
    revision = db.save_archive_revision('arc-audit-3', chart_id, reason='补事实',
                                        fact_ids=[fact['id']], diff={})
    acts = _actions(db)
    assert 'fact_registered' in acts and 'fact_retracted' in acts
    assert 'revision_proposed' in acts
    row = db.list_audit_log(action='fact_retracted')[0]
    assert row['actor'] == 'tester' and row['detail']['reason'] == '口径有误'
    assert row['subject_id'] == fact['id']
    assert revision['status'] == 'proposed'


def test_backup_restore_audited(db, tmp_path):
    chart_id = 'c-audit-4'
    db.save_chart(chart_id, '命主D', _CHART, _chart_data())
    backup = db.backup_to(str(tmp_path / 'b.db'))
    assert backup['sha256']
    # 备份动作本身先于备份文件落审计（快照里只有更早的 chart_created）
    assert 'backup_created' in _actions(db)
    db.restore_from(str(tmp_path / 'b.db'))
    acts = _actions(db)
    assert 'restore_done' in acts
    # 审计随库备份/恢复持久：chart_created 在恢复后仍在
    assert 'chart_created' in acts


def test_audit_log_has_no_birth_content(db):
    chart_id = 'c-audit-5'
    db.save_chart(chart_id, '命主E', _CHART, _chart_data())
    blob = json.dumps(db.list_audit_log(limit=500), ensure_ascii=False)
    assert '1993' not in blob and 'Beijing' not in blob and '命主E' not in blob


def test_admin_audit_endpoint_filters(client):
    from bazi_calculator import compute_chart
    chart_id = 'c-audit-api'
    api.data_store.save_chart(chart_id, '命主F', _CHART, _chart_data())
    other = dict(_CHART, year=1990)
    api.data_store.save_chart('c-audit-api-2', '命主G', other,
                              json.loads(json.dumps(compute_chart(**other), default=str)))
    r = client.get('/api/admin/audit', params={'action': 'chart_created'}, headers=_HEADERS)
    assert r.status_code == 200, r.text
    rows = r.json()
    assert rows and all(row['action'] == 'chart_created' for row in rows)
    r2 = client.get('/api/admin/audit', params={'subject_id': chart_id}, headers=_HEADERS)
    assert r2.status_code == 200
    assert {row['subject_id'] for row in r2.json()} == {chart_id}
