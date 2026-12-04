#!/usr/bin/env python3
"""P10 备份 / 恢复 / 导出的行为测试（e476）。

`data_store.backup_to` / `restore_from` / `export_chart_bundle` 与它们的四个 HTTP 入口
（`/api/admin/backup`、`/api/admin/restore`、`/api/admin/backup/download`、
`/api/admin/restore/upload`）此前只有前端资产存在性检查，没有任何行为断言。
P10 的验收义务是「资料可迁移、可恢复」，所以这里把「备份一致」「恢复替换并保留原库」
「坏输入不动当前库」三件事钉住。
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sqlite3
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import data_store  # noqa: E402

BIRTH = {"year": 1990, "month": 5, "day": 17, "hour": 9, "gender": "男"}
CHART = {"pillars": {"year": "庚午", "month": "辛巳", "day": "丁亥", "hour": "乙巳"}}


@pytest.fixture()
def db(tmp_path, monkeypatch):
    path = tmp_path / "bazi.db"
    monkeypatch.setattr(data_store, "DB_PATH", str(path))
    data_store.init_db()
    data_store.save_chart("c-a", "命主甲", BIRTH, CHART)
    return path


def _charts(db_path: Path) -> set[str]:
    conn = sqlite3.connect(str(db_path))
    try:
        return {r[0] for r in conn.execute("SELECT chart_id FROM charts").fetchall()}
    finally:
        conn.close()


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ---------------------------------------------------------------- 备份


def test_backup_creates_consistent_copy_with_reported_sha(db, tmp_path):
    target = tmp_path / "out" / "copy.db"
    result = data_store.backup_to(str(target))

    assert target.is_file()
    assert result["path"] == str(target.resolve())
    assert result["bytes"] == target.stat().st_size
    assert result["sha256"] == _sha(target)
    assert _charts(target) == {"c-a"}


def test_backup_keeps_source_readable_and_is_audited(db, tmp_path):
    """备份不得损坏源库；同时落一条审计（不含出生资料）。"""
    data_store.backup_to(str(tmp_path / "copy.db"))

    assert _charts(db) == {"c-a"}
    assert data_store.get_chart("c-a")["chart_id"] == "c-a"
    rows = data_store.list_audit_log(action="backup_created")
    assert rows and rows[0]["action"] == "backup_created"
    assert "1990" not in json.dumps(rows, ensure_ascii=False)


# ---------------------------------------------------------------- 恢复


def test_restore_replaces_data_and_keeps_pre_restore_copy(db, tmp_path):
    snapshot = tmp_path / "snap.db"
    data_store.backup_to(str(snapshot))

    data_store.save_chart("c-b", "命主乙", BIRTH, CHART)
    assert _charts(db) == {"c-a", "c-b"}

    result = data_store.restore_from(str(snapshot))

    assert _charts(db) == {"c-a"}
    assert result["restored_from"] == str(snapshot.resolve())
    pre = Path(result["pre_restore_backup"])
    assert pre.is_file()
    assert _charts(pre) == {"c-a", "c-b"}


def test_restore_rejects_missing_file(db):
    with pytest.raises(FileNotFoundError):
        data_store.restore_from(str(db.parent / "nope.db"))


def test_two_restores_in_same_second_get_distinct_pre_restore_backups(db, tmp_path, monkeypatch):
    """e477：同秒两次恢复必须各自拿到独立回退副本，第一份不能被第二份覆盖。"""
    monkeypatch.setattr(data_store.time, "time", lambda: 1795220960.0)
    snapshot = tmp_path / "snap.db"
    data_store.backup_to(str(snapshot))

    data_store.save_chart("c-b", "命主乙", BIRTH, CHART)
    first = Path(data_store.restore_from(str(snapshot))["pre_restore_backup"])
    assert _charts(first) == {"c-a", "c-b"}

    data_store.save_chart("c-c", "命主丙", BIRTH, CHART)
    second = Path(data_store.restore_from(str(snapshot))["pre_restore_backup"])

    assert first != second
    assert first.is_file() and second.is_file()
    # 第二次恢复之后，第一份副本仍能读回它当时保存的数据
    assert _charts(first) == {"c-a", "c-b"}
    assert _charts(second) == {"c-a", "c-c"}


def test_pre_restore_path_is_reserved_exclusively(db, tmp_path, monkeypatch):
    """已存在的同名副本不会被覆盖：占位失败就换后缀。"""
    monkeypatch.setattr(data_store.time, "time", lambda: 1795220960.0)
    snapshot = tmp_path / "snap.db"
    data_store.backup_to(str(snapshot))

    occupied = Path(f"{db}.pre-restore-1795220960")
    occupied.write_bytes(b"someone else's copy")

    result = data_store.restore_from(str(snapshot))

    chosen = Path(result["pre_restore_backup"])
    assert chosen != occupied
    assert occupied.read_bytes() == b"someone else's copy"
    assert _charts(chosen) == {"c-a"}


def test_restore_rejects_non_database_and_keeps_current_data(db, tmp_path):
    bogus = tmp_path / "bogus.db"
    bogus.write_bytes(b"definitely not a sqlite file" * 10)

    with pytest.raises(ValueError) as excinfo:
        data_store.restore_from(str(bogus))

    assert "not a readable sqlite database" in str(excinfo.value)
    assert _charts(db) == {"c-a"}


def test_restore_rejects_backup_without_required_tables(db, tmp_path):
    hollow = tmp_path / "hollow.db"
    conn = sqlite3.connect(str(hollow))
    try:
        conn.execute("CREATE TABLE unrelated (id INTEGER)")
        conn.commit()
    finally:
        conn.close()

    with pytest.raises(ValueError) as excinfo:
        data_store.restore_from(str(hollow))

    assert "missing required tables" in str(excinfo.value)
    assert _charts(db) == {"c-a"}


def test_restore_rejects_truncated_file_and_keeps_current_data(db, tmp_path):
    good = tmp_path / "good.db"
    data_store.backup_to(str(good))
    truncated = tmp_path / "truncated.db"
    truncated.write_bytes(good.read_bytes()[:1200])  # header 在，页数据缺

    with pytest.raises(ValueError):
        data_store.restore_from(str(truncated))

    assert _charts(db) == {"c-a"}


# ---------------------------------------------------------------- 导出


def test_export_bundle_contains_chart_and_related_records(db):
    bundle = data_store.export_chart_bundle("c-a")

    assert bundle["export_version"] == 1
    assert bundle["chart"]["chart_id"] == "c-a"
    assert bundle["archives"] == []
    assert bundle["chat_history"] == []
    assert bundle["reports"] == {}  # 未生成报告时为空的 tab 映射
    json.dumps(bundle)  # 必须可 JSON 序列化（接口原样返回）

    with pytest.raises(KeyError):
        data_store.export_chart_bundle("no-such-chart")


# ---------------------------------------------------------------- HTTP 入口


@pytest.fixture()
def api(db, tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("api_server_backup", str(REPO / "api_server.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module.user_data, "user_data_dir", lambda: str(tmp_path / "userdata"))
    monkeypatch.setattr(module, "_BAZI_API_KEY", "")
    from fastapi.testclient import TestClient

    return module, TestClient(module.app)


def test_api_backup_then_restore_roundtrip(api, db, tmp_path):
    module, client = api
    target = tmp_path / "api-backup.db"

    created = client.post("/api/admin/backup", json={"path": str(target)})
    assert created.status_code == 200, created.text
    assert created.json()["sha256"] == _sha(target)

    data_store.save_chart("c-b", "命主乙", BIRTH, CHART)
    restored = client.post("/api/admin/restore", json={"path": str(target)})
    assert restored.status_code == 200, restored.text
    assert restored.json()["status"] == "ok"
    assert _charts(db) == {"c-a"}


def test_api_restore_maps_missing_file_to_404_and_bad_file_to_400(api, tmp_path):
    _module, client = api

    missing = client.post("/api/admin/restore", json={"path": str(tmp_path / "nope.db")})
    assert missing.status_code == 404

    bogus = tmp_path / "bogus.db"
    bogus.write_bytes(b"nope" * 100)
    bad = client.post("/api/admin/restore", json={"path": str(bogus)})
    assert bad.status_code == 400


def test_api_backup_download_serves_sqlite_with_sha_header(api):
    _module, client = api

    resp = client.post("/api/admin/backup/download")

    assert resp.status_code == 200, resp.text
    assert resp.headers["content-type"].startswith("application/octet-stream")
    assert "attachment" in resp.headers.get("content-disposition", "")
    assert resp.content.startswith(b"SQLite format 3")
    assert resp.headers["x-backup-sha256"] == hashlib.sha256(resp.content).hexdigest()


def test_api_restore_upload_roundtrip(api, db, tmp_path):
    _module, client = api
    snapshot = tmp_path / "upload-source.db"
    data_store.backup_to(str(snapshot))
    payload = snapshot.read_bytes()

    data_store.save_chart("c-b", "命主乙", BIRTH, CHART)
    resp = client.post(
        "/api/admin/restore/upload",
        files={"file": ("snapshot.db", payload, "application/octet-stream")},
    )

    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "ok"
    assert _charts(db) == {"c-a"}


def test_api_restore_upload_rejects_bad_file(api, db):
    _module, client = api

    resp = client.post(
        "/api/admin/restore/upload",
        files={"file": ("bogus.db", b"not a database", "application/octet-stream")},
    )

    assert resp.status_code == 400
    assert _charts(db) == {"c-a"}


def test_api_chart_export_returns_bundle_and_404(api):
    _module, client = api

    ok = client.get("/api/charts/c-a/export")
    assert ok.status_code == 200, ok.text
    assert ok.json()["chart"]["chart_id"] == "c-a"

    missing = client.get("/api/charts/nope/export")
    assert missing.status_code == 404


# ------------------------------------------- e478：覆盖写入阶段的原子性（已知缺口）


def test_pre_restore_backup_failure_leaves_db_and_no_empty_copy(db, tmp_path, monkeypatch):
    """回退副本本身写失败时：当前库不动，也不留 0 字节的假副本（e477 清理分支）。"""
    snapshot = tmp_path / "snap.db"
    data_store.backup_to(str(snapshot))
    data_store.save_chart("c-b", "命主乙", BIRTH, CHART)

    def boom(_target):
        raise OSError("disk full")

    monkeypatch.setattr(data_store, "backup_to", boom)
    with pytest.raises(OSError):
        data_store.restore_from(str(snapshot))

    assert _charts(db) == {"c-a", "c-b"}
    leftovers = [p for p in db.parent.glob("bazi.db.pre-restore-*") if p.stat().st_size == 0]
    assert leftovers == []


def test_mid_write_failure_leaves_db_unchanged(db, tmp_path, monkeypatch):
    """文档承诺「失败时当前库保持原样」——覆盖写入中途失败时也必须成立（R-39 修复后转正例）。"""
    snapshot = tmp_path / "snap.db"
    data_store.backup_to(str(snapshot))
    data_store.save_chart("c-b", "命主乙", BIRTH, CHART)
    before = _charts(db)

    real_connect = sqlite3.connect

    class HalfWay:
        def __init__(self, conn):
            self._conn = conn

        def backup(self, dst, **kwargs):
            # 写入中途失败：不动目标库，直接抛（R-39 修复后目标是临时库，
            # 换成「先删后抛」会因临时库还没有表而变成另一种失败）。
            raise OSError("simulated mid-write failure")

        def __getattr__(self, name):
            return getattr(self._conn, name)

    def fake_connect(path, *args, **kwargs):
        conn = real_connect(path, *args, **kwargs)
        if Path(str(path)).resolve() == snapshot.resolve():
            return HalfWay(conn)
        return conn

    monkeypatch.setattr(data_store.sqlite3, "connect", fake_connect)
    with pytest.raises(OSError):
        data_store.restore_from(str(snapshot))

    assert _charts(db) == before
    # 临时库不得残留（否则下次恢复会踩到半成品文件）
    assert list(db.parent.glob("bazi.db.restore-staging-*")) == []
