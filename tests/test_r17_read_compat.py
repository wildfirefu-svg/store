"""R-17 增量去重：在隔离库上验证「加表 + 读取兼容」不改变现有读取行为。

依据 r181 §4 方案 B（快照按完整规范化载荷 hash 精确去重、attempt 逐次独立保留），
以及 e237 的隔离库原型。本测试只碰临时库，不迁移生产库、不改产品代码。
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import data_store  # noqa: E402

# e237 设计里的增量 schema（表 + 读取视图），原样照抄以验证「读取兼容」
DDL = """
CREATE TABLE IF NOT EXISTS archive_failure_snapshots (
    id TEXT PRIMARY KEY,
    payload_hash TEXT NOT NULL UNIQUE,
    condition_key TEXT NOT NULL,
    condition_factors TEXT NOT NULL,
    analysis_type TEXT,
    topic TEXT,
    period TEXT,
    chart_version INTEGER NOT NULL DEFAULT 1,
    structured_json TEXT NOT NULL,
    evidence_json TEXT NOT NULL,
    narrative_text TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS archive_failure_attempts (
    attempt_id TEXT PRIMARY KEY,
    snapshot_id TEXT NOT NULL,
    archive_id TEXT NOT NULL,
    attempted_at TEXT NOT NULL,
    failure_reason TEXT NOT NULL,
    request_version TEXT,
    validator_version TEXT,
    actor TEXT NOT NULL DEFAULT 'system'
);
CREATE INDEX IF NOT EXISTS idx_attempts_archive ON archive_failure_attempts(archive_id);
CREATE VIEW IF NOT EXISTS v_analysis_archives_effective AS
SELECT a.id,
       a.chart_id,
       a.chart_version,
       a.condition_key,
       a.analysis_type,
       a.topic,
       a.period,
       a.status,
       COALESCE(NULLIF(a.structured_json, '{}'), s.structured_json) AS structured_json,
       COALESCE(NULLIF(a.evidence_json, '[]'), s.evidence_json) AS evidence_json,
       COALESCE(NULLIF(a.narrative_text, ''), s.narrative_text) AS narrative_text
FROM analysis_archives a
LEFT JOIN archive_failure_attempts t ON t.archive_id = a.id
LEFT JOIN archive_failure_snapshots s ON s.id = t.snapshot_id;
"""

CHART = {
    "chart_id": "chart_r17_compat",
    "name": "R17 兼容",
    "birth_info": {"year": 1990, "month": 5, "day": 6, "hour": 9, "minute": 30, "gender": "male", "place": "北京"},
    "chart_data": {"pillars": {"year": "庚午", "month": "辛巳", "day": "己卯", "hour": "己巳"}},
}


@pytest.fixture()
def db(tmp_path, monkeypatch):
    path = tmp_path / "r17.db"
    monkeypatch.setattr(data_store, "DB_PATH", str(path))
    data_store.init_db()
    data_store.save_chart(CHART["chart_id"], CHART["name"], CHART["birth_info"], CHART["chart_data"])
    return path


def _make_archives():
    """造一条已发布 + 一条 failed，模拟真实读写面。"""
    factors = {"A_birth": {"year": 1990}, "H_facts": {"fact_set_hash": "h1"}}
    published = data_store.save_archive_candidate(
        CHART["chart_id"], "ck_r17_pub", factors, "full", "事业",
        {"local_analysis": {"judgments": []}}, [{"id": "ev1"}], "已发布正文",
    )
    for status in ("validated", "published"):
        data_store.transition_archive(published["id"], status, reason="test")
    failed = data_store.save_archive_candidate(
        CHART["chart_id"], "ck_r17_fail", factors, "full", "事业",
        {"local_analysis": {"judgments": [{"judgment": "x"}]}}, [{"id": "ev2"}], "失败候选正文",
    )
    data_store.transition_archive(failed["id"], "failed", reason="validator:truncated_response")
    return published["id"], failed["id"]


def _snapshot(archive_ids):
    out = {}
    for aid in archive_ids:
        out[aid] = data_store.get_archive(aid)
    out["by_condition_pub"] = data_store.get_archive_by_condition("ck_r17_pub")
    out["by_condition_fail"] = data_store.get_archive_by_condition("ck_r17_fail")
    return json.loads(json.dumps(out, ensure_ascii=False, sort_keys=True))


def test_adding_incremental_tables_does_not_change_reads(db):
    pub_id, fail_id = _make_archives()
    before = _snapshot([pub_id, fail_id])

    # 加表（等价于生产迁移的 DDL 部分），再重读
    conn = sqlite3.connect(db)
    try:
        conn.executescript(DDL)
        conn.commit()
    finally:
        conn.close()

    after = _snapshot([pub_id, fail_id])
    assert before == after, "加增量表后现有读取结果必须逐字段不变"

    # 幂等：重复执行 DDL 不报错
    conn = sqlite3.connect(db)
    try:
        conn.executescript(DDL)
        conn.commit()
    finally:
        conn.close()
    assert _snapshot([pub_id, fail_id]) == before


def test_view_hydrates_failed_body_from_snapshot(db):
    pub_id, fail_id = _make_archives()
    conn = sqlite3.connect(db)
    try:
        conn.executescript(DDL)
        payload = {"structured_json": {"local_analysis": {"judgments": []}},
                   "evidence_json": [{"id": "ev2"}], "narrative_text": "失败候选正文"}
        conn.execute(
            "INSERT INTO archive_failure_snapshots (id, payload_hash, condition_key, condition_factors,"
            " analysis_type, topic, period, chart_version, structured_json, evidence_json, narrative_text, created_at)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            ("snap1", "hash1", "ck_r17_fail", "{}", "full", "事业", None, 1,
             json.dumps(payload["structured_json"]), json.dumps(payload["evidence_json"]),
             payload["narrative_text"], "2026-11-04T12:00:00+08:00"),
        )
        conn.execute(
            "INSERT INTO archive_failure_attempts (attempt_id, snapshot_id, archive_id, attempted_at,"
            " failure_reason, request_version, validator_version, actor) VALUES (?,?,?,?,?,?,?,?)",
            ("att1", "snap1", fail_id, "2026-11-04T12:00:01+08:00", "validator:truncated_response",
             "req-v1", "claim-support-v1", "system"),
        )
        conn.commit()
        rows = conn.execute("SELECT id, status, narrative_text FROM v_analysis_archives_effective ORDER BY id").fetchall()
    finally:
        conn.close()
    by_id = {r[0]: r for r in rows}
    assert by_id[fail_id][1] == "failed"
    assert by_id[fail_id][2] == "失败候选正文"  # 视图从快照补正文（产品行本身已有正文时优先产品行）
    assert by_id[pub_id][1] == "published"


def test_same_payload_dedupes_snapshot_but_keeps_attempts(db):
    _make_archives()
    conn = sqlite3.connect(db)
    try:
        conn.executescript(DDL)
        for i in range(3):
            conn.execute(
                "INSERT OR IGNORE INTO archive_failure_snapshots (id, payload_hash, condition_key, condition_factors,"
                " analysis_type, topic, period, chart_version, structured_json, evidence_json, narrative_text, created_at)"
                " VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                ("snap_same", "same_hash", "ck_x", "{}", "full", "事业", None, 1, "{}", "[]", "同一载荷",
                 "2026-11-04T12:00:00+08:00"),
            )
            conn.execute(
                "INSERT INTO archive_failure_attempts (attempt_id, snapshot_id, archive_id, attempted_at,"
                " failure_reason, request_version, validator_version, actor) VALUES (?,?,?,?,?,?,?,?)",
                (f"att{i}", "snap_same", f"arch{i}", "2026-11-04T12:00:00+08:00", "boom", "req-v1", "v1", "system"),
            )
        conn.commit()
        snaps = conn.execute(
            "SELECT COUNT(*) FROM archive_failure_snapshots WHERE payload_hash = ?", ("same_hash",)
        ).fetchone()[0]
        atts = conn.execute(
            "SELECT COUNT(*) FROM archive_failure_attempts WHERE snapshot_id = ?", ("snap_same",)
        ).fetchone()[0]
    finally:
        conn.close()
    assert snaps == 1 and atts == 3, "同载荷只存一份快照，attempt 逐次保留"
