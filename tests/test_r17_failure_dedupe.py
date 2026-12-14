"""R-17 方案 ①：失败快照按规范化载荷 SHA-256 精确去重 + 逐次 attempt 审计。

覆盖：
1. 连续 5 次同载荷 failed：snapshots=1、attempts=5、主表行瘦身且读/视图/导出全部还原；
2. 不同正文或不同 evidence 不合并；
3. 8 线程并发写同一失败载荷：0 异常、1 快照、8 attempts；
4. 历史未瘦身 legacy failed 与 published/superseded 行逐字段不变且可读；
5. delete_chart 清除被删命主 attempts 与孤儿 snapshots，保留仍被其他命主引用的共享 snapshot；
6. /api/chat/stream 连续 3 次 SSE 校验失败：库中仅 1 份快照、3 条 attempts，且 list_chart_archives 仍返回 3 条完整记录。
"""
from __future__ import annotations

import importlib.util
import json
import sqlite3
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import data_store  # noqa: E402

CHART_BASE = {
    "birth_info": {"year": 1990, "month": 5, "day": 6, "hour": 9, "minute": 30, "gender": "male", "place": "北京"},
    "chart_data": {"pillars": {"year": "庚午", "month": "辛巳", "day": "己卯", "hour": "己巳"}},
}


@pytest.fixture()
def isolated_db(tmp_path, monkeypatch):
    path = tmp_path / "r17_dedupe.db"
    monkeypatch.setattr(data_store, "DB_PATH", str(path))
    data_store.init_db()
    data_store.save_chart("chart_a", "测试甲", CHART_BASE["birth_info"], CHART_BASE["chart_data"])
    data_store.save_chart("chart_b", "测试乙", CHART_BASE["birth_info"], CHART_BASE["chart_data"])
    return path


def _save_and_fail(
    chart_id: str = "chart_a",
    condition_key: str = "ck_r17_dedupe",
    narrative: str = "这是校验失败的长正文内容" * 20,
    evidence: list | None = None,
    structured: dict | None = None,
    reason: str = "validator:contradiction",
):
    factors = {"A_birth": {"year": 1990}, "H_facts": {"fact_set_hash": "h0"}}
    cand = data_store.save_archive_candidate(
        chart_id,
        condition_key,
        factors,
        "chat",
        "wealth",
        structured if structured is not None else {"local_analysis": {"judgments": [{"text": "p1"}]}, "validation": {"strategy": "rules-v1"}},
        evidence if evidence is not None else [{"id": "ev1", "source": "gejue"}],
        narrative,
    )
    return data_store.transition_archive(cand["id"], "failed", reason=reason, actor="validator")


def test_five_identical_failures_dedupe_snapshot_and_hydrate_reads(isolated_db):
    body = "同载荷失败正文：" + ("癸水弱需金水相助。" * 50)
    archived_ids = []
    for i in range(5):
        res = _save_and_fail(narrative=body, reason=f"validator:try_{i}")
        archived_ids.append(res["id"])
        assert res["status"] == "failed"
        assert res["narrative_text"] == body
        assert res["structured_json"]["local_analysis"]["judgments"] == [{"text": "p1"}]
        assert res["evidence_json"] == [{"id": "ev1", "source": "gejue"}]

    conn = sqlite3.connect(isolated_db)
    try:
        snap_count = conn.execute("SELECT COUNT(*) FROM archive_failure_snapshots").fetchone()[0]
        att_count = conn.execute("SELECT COUNT(*) FROM archive_failure_attempts").fetchone()[0]
        raw_rows = conn.execute(
            "SELECT id, structured_json, evidence_json, narrative_text FROM analysis_archives WHERE status = 'failed'"
        ).fetchall()
        view_rows = conn.execute(
            "SELECT id, structured_json, evidence_json, narrative_text FROM v_analysis_archives_effective WHERE status = 'failed'"
        ).fetchall()
    finally:
        conn.close()

    assert snap_count == 1
    assert att_count == 5
    assert len(raw_rows) == 5
    for _, s_json, e_json, n_text in raw_rows:
        assert s_json == "{}"
        assert e_json == "[]"
        assert n_text == ""
    assert len(view_rows) == 5
    for _, s_json, e_json, n_text in view_rows:
        assert n_text == body
        assert json.loads(e_json) == [{"id": "ev1", "source": "gejue"}]
        assert json.loads(s_json)["local_analysis"]["judgments"] == [{"text": "p1"}]

    by_cond = data_store.get_archive_by_condition("ck_r17_dedupe", status="failed")
    assert by_cond["narrative_text"] == body
    listed = data_store.list_chart_archives("chart_a", status="failed")
    assert len(listed) == 5 and all(item["narrative_text"] == body for item in listed)
    bundle = data_store.export_chart_bundle("chart_a")
    assert len(bundle["archives"]) == 5 and all(item["narrative_text"] == body for item in bundle["archives"])


def test_different_narrative_or_evidence_not_merged(isolated_db):
    _save_and_fail(narrative="版本一正文", evidence=[{"id": "ev1"}])
    _save_and_fail(narrative="版本二正文", evidence=[{"id": "ev1"}])
    _save_and_fail(narrative="版本一正文", evidence=[{"id": "ev2"}])

    conn = sqlite3.connect(isolated_db)
    try:
        snaps = conn.execute("SELECT COUNT(*) FROM archive_failure_snapshots").fetchone()[0]
        atts = conn.execute("SELECT COUNT(*) FROM archive_failure_attempts").fetchone()[0]
    finally:
        conn.close()
    assert snaps == 3
    assert atts == 3


def test_concurrent_identical_failures_produce_single_snapshot(isolated_db):
    barrier = threading.Barrier(8)
    errors = []

    def worker(idx: int) -> None:
        try:
            barrier.wait(timeout=10)
            _save_and_fail(condition_key="ck_concurrent", narrative="并发相同失败正文", reason=f"c:{idx}")
        except Exception as exc:  # noqa: BLE001
            errors.append(repr(exc))

    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(worker, range(8)))

    assert errors == []
    conn = sqlite3.connect(isolated_db)
    try:
        snaps = conn.execute("SELECT COUNT(*) FROM archive_failure_snapshots").fetchone()[0]
        atts = conn.execute("SELECT COUNT(*) FROM archive_failure_attempts").fetchone()[0]
    finally:
        conn.close()
    assert snaps == 1
    assert atts == 8


def test_legacy_and_published_rows_remain_intact(isolated_db):
    pub = data_store.save_archive_candidate(
        "chart_a", "ck_pub", {"A": 1}, "chat", "wealth",
        {"local_analysis": {"judgments": [{"text": "ok"}]}}, [{"id": "ev_pub"}], "已发布报告正文",
    )
    data_store.transition_archive(pub["id"], "validated", reason="ok", validated_by="rules-v1")
    data_store.transition_archive(pub["id"], "published", reason="ok", validated_by="rules-v1")

    conn = sqlite3.connect(isolated_db)
    try:
        conn.execute(
            """INSERT INTO analysis_archives (
                   id, chart_id, chart_version, condition_key, condition_factors,
                   analysis_type, topic, period, status, structured_json, evidence_json, narrative_text
               ) VALUES ('legacy_fail_1', 'chart_a', 1, 'ck_leg', '{}', 'chat', 'career', NULL,
                         'failed', '{"leg":1}', '[{"id":"leg"}]', '旧版未瘦身失败正文')"""
        )
        conn.commit()
    finally:
        conn.close()

    _save_and_fail(narrative="新去重失败正文")

    assert data_store.get_archive(pub["id"])["narrative_text"] == "已发布报告正文"
    legacy = data_store.get_archive("legacy_fail_1")
    assert legacy["narrative_text"] == "旧版未瘦身失败正文"
    assert legacy["structured_json"] == {"leg": 1}
    assert legacy["evidence_json"] == [{"id": "leg"}]


def test_delete_chart_prunes_orphan_snapshots_but_preserves_shared(isolated_db):
    shared_body = "跨命主共享载荷正文"
    _save_and_fail(chart_id="chart_a", condition_key="ck_shared", narrative=shared_body)
    _save_and_fail(chart_id="chart_b", condition_key="ck_shared", narrative=shared_body)
    _save_and_fail(chart_id="chart_a", condition_key="ck_only_a", narrative="仅属于甲的失败正文")

    data_store.delete_chart("chart_a")

    conn = sqlite3.connect(isolated_db)
    try:
        snaps = conn.execute("SELECT narrative_text FROM archive_failure_snapshots").fetchall()
        atts = conn.execute("SELECT COUNT(*) FROM archive_failure_attempts").fetchone()[0]
    finally:
        conn.close()

    assert [r[0] for r in snaps] == [shared_body]
    assert atts == 1
    remain = data_store.list_chart_archives("chart_b", status="failed")
    assert len(remain) == 1 and remain[0]["narrative_text"] == shared_body


def test_sse_repeated_validation_failures_dedupe_snapshots(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("api_server_r17_e2e", ROOT / "api_server.py")
    assert spec and spec.loader
    api = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(api)

    db_path = tmp_path / "sse_r17.db"
    monkeypatch.setattr(api.data_store, "DB_PATH", str(db_path))
    api.data_store.init_db()
    api.chart_cache._cache.clear()
    api._ARCHIVE_INFLIGHT.clear()

    def fake_stream(chart, msg, system_prompt=None):
        yield {"type": "text_delta", "text": "日主庚金，身旺；又论日主庚金，身弱。"}
        yield {"type": "message_delta", "stop_reason": "end_turn"}

    monkeypatch.setattr(api, "_stream_claude", fake_stream)
    headers = {"Authorization": f"Bearer {api._BAZI_API_KEY}"} if getattr(api, "_BAZI_API_KEY", "") else {}
    client = TestClient(api.app)
    chart_id = client.post(
        "/api/chart",
        json={"year": 1993, "month": 7, "day": 15, "hour": 14, "gender": "male"},
        headers=headers,
    ).json()["chart_id"]

    for _ in range(3):
        resp = client.get(
            "/api/chat/stream",
            params={"chart_id": chart_id, "message": "请分析我的财运", "reasoning_mode": "normal", "memory_mode": "none"},
            headers=headers,
        )
        assert resp.status_code == 200

    conn = sqlite3.connect(db_path)
    try:
        snaps = conn.execute("SELECT COUNT(*) FROM archive_failure_snapshots").fetchone()[0]
        atts = conn.execute("SELECT COUNT(*) FROM archive_failure_attempts").fetchone()[0]
    finally:
        conn.close()

    assert snaps == 1
    assert atts == 3
    listed = api.data_store.list_chart_archives(chart_id, "failed")
    assert len(listed) == 3
    assert all("身旺" in row["narrative_text"] for row in listed)
