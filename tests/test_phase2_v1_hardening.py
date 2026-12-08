"""Phase 2 v1.0 工程收口回归测试（R-73/75/76/78/80/83/84/85/91/92/93）。"""

from __future__ import annotations

import json
import os
import pathlib
import sqlite3
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_app_spec_excludes_kb_wal_and_test_db():
    spec_text = (ROOT / "app.spec").read_text(encoding="utf-8")
    assert "_filter_kb_datas" in spec_text
    assert "a.datas = _filter_kb_datas(a.datas)" in spec_text

    ns = {"Path": pathlib.Path}
    snippet = spec_text.split("a = Analysis(", 1)[0]
    exec(compile(snippet, "app.spec", "exec"), ns)
    filter_fn = ns["_filter_kb_datas"]

    sample_toc = [
        ("knowledge-base/bazi_kb.py", "G:/project/agent/knowledge-base/bazi_kb.py", "DATA"),
        ("knowledge-base/bazi_kb.db", "G:/project/agent/knowledge-base/bazi_kb.db", "DATA"),
        ("knowledge-base/bazi_kb.db-wal", "G:/project/agent/knowledge-base/bazi_kb.db-wal", "DATA"),
        ("knowledge-base/bazi_kb.db-shm", "G:/project/agent/knowledge-base/bazi_kb.db-shm", "DATA"),
        ("knowledge-base/_test_bazi_kb.db", "G:/project/agent/knowledge-base/_test_bazi_kb.db", "DATA"),
        ("knowledge-base/.chroma_db/index.bin", "G:/project/agent/knowledge-base/.chroma_db/index.bin", "DATA"),
        ("templates/index.html", "G:/project/agent/templates/index.html", "DATA"),
    ]
    kept = [row[0] for row in filter_fn(sample_toc)]
    assert kept == [
        "knowledge-base/bazi_kb.py",
        "knowledge-base/bazi_kb.db",
        "templates/index.html",
    ]


def test_build_preflight_c4_detects_dirty_git_tree(tmp_path, monkeypatch):
    import sys

    sys.path.insert(0, str(ROOT / "scripts"))
    import check_build_preflight as preflight

    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)

    def _fake_run(status_stdout, rc=0):
        def _runner(cmd, **kwargs):
            if "rev-parse" in cmd:
                return subprocess.CompletedProcess(cmd, 0, stdout="deadbeef1234\n", stderr="")
            return subprocess.CompletedProcess(cmd, rc, stdout=status_stdout, stderr="")
        return _runner

    # 干净工作树应通过 C4
    monkeypatch.setattr(preflight.subprocess, "run", _fake_run(""))
    facts, problems = {}, []
    preflight.check_git_cleanliness(repo, facts, problems, allow_dirty=False)
    assert problems == []
    assert facts["git_tree"]["head"] == "deadbeef1234"
    assert facts["git_tree"]["dirty_tracked_count"] == 0

    # 修改已跟踪文件后应阻断
    monkeypatch.setattr(preflight.subprocess, "run", _fake_run(" M api_server.py\n"))
    facts2, problems2 = {}, []
    preflight.check_git_cleanliness(repo, facts2, problems2, allow_dirty=False)
    assert len(problems2) == 1
    assert "C4" in problems2[0]
    assert facts2["git_tree"]["dirty_tracked_count"] == 1

    # allow_dirty=True 时仅记录不阻断
    facts3, problems3 = {}, []
    preflight.check_git_cleanliness(repo, facts3, problems3, allow_dirty=True)
    assert problems3 == []

    # git 命令失败时应 fail-closed
    monkeypatch.setattr(preflight.subprocess, "run", _fake_run("", rc=128))
    facts4, problems4 = {}, []
    preflight.check_git_cleanliness(repo, facts4, problems4, allow_dirty=False)
    assert len(problems4) == 1


def test_mcp_gender_validation_rejects_invalid_values():
    import sys

    sys.path.insert(0, str(ROOT))
    # 直接编译提取 _VALID_GENDERS 与 _validate_gender，避免因环境 _ssl 阻塞 FastMCP 导入
    src = (ROOT / "mcp_server.py").read_text(encoding="utf-8")
    start = src.index("_VALID_GENDERS =")
    end = src.index("def _calc_chart(")
    ns = {"json": json}
    exec(compile(src[start:end], "mcp_server.py", "exec"), ns)
    validate = ns["_validate_gender"]

    assert validate("male") == "male"
    assert validate(" FEMALE ") == "female"
    for bad in ("unknown", "", "男", None, 123):
        with pytest.raises(ValueError) as exc_info:
            validate(bad)
        payload = json.loads(str(exc_info.value))
        assert payload["code"] == "invalid_gender"
        assert payload["field"] == "gender"


def test_data_store_corrupt_db_gives_actionable_error(tmp_path, monkeypatch):
    import sys

    sys.path.insert(0, str(ROOT))
    import data_store

    corrupt = tmp_path / "corrupt.db"
    corrupt.write_bytes(b"not a valid sqlite database header" * 16)
    monkeypatch.setattr(data_store, "DB_PATH", str(corrupt))
    with pytest.raises(RuntimeError, match="用户数据库损坏或无法读取"):
        data_store.init_db()


def test_data_store_restore_retries_transient_permission_error(tmp_path, monkeypatch):
    import sys

    sys.path.insert(0, str(ROOT))
    import data_store

    # 准备合法源备份库
    src_db = tmp_path / "backup.db"
    conn = sqlite3.connect(str(src_db))
    conn.executescript(
        "CREATE TABLE charts(chart_id TEXT PRIMARY KEY);"
        "CREATE TABLE chat_history(id INTEGER PRIMARY KEY);"
        "CREATE TABLE reports(id INTEGER PRIMARY KEY);"
    )
    conn.commit()
    conn.close()

    # 准备目标活动库
    live_db = tmp_path / "live.db"
    monkeypatch.setattr(data_store, "DB_PATH", str(live_db))
    data_store.init_db()

    # 模拟 os.replace 首次遇 PermissionError，第二次成功
    real_replace = os.replace
    calls = {"n": 0}

    def flaky_replace(src, dst):
        calls["n"] += 1
        if calls["n"] == 1:
            raise PermissionError("simulated transient lock")
        return real_replace(src, dst)

    monkeypatch.setattr(os, "replace", flaky_replace)
    res = data_store.restore_from(str(src_db))
    assert res["restored_from"] == str(src_db.resolve())
    assert calls["n"] == 2


def test_config_isolates_admin_backup_restore_rate_limits():
    import sys

    sys.path.insert(0, str(ROOT))
    import config

    assert "/api/admin/backup" in config.RATE_LIMITS
    assert "/api/admin/restore" in config.RATE_LIMITS


def test_docker_ignore_and_compose_db_path():
    ignore = (ROOT / ".dockerignore").read_text(encoding="utf-8")
    for pattern in (".venv/", "evidence/", "docs/", ".tmp/"):
        assert pattern in ignore

    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert compose.count("BAZI_DB_PATH=/app/data/charts/bazi_data.db") == 2


def test_build_installer_freshness_covers_knowledge_base_py(tmp_path):
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "build_installer_r81", ROOT / "installer" / "build_installer.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    exe = tmp_path / "XuanJiZi.exe"
    exe.write_bytes(b"exe")
    os.utime(exe, (1000, 1000))

    kb_dir = tmp_path / "knowledge-base"
    kb_dir.mkdir()
    kb_mod = kb_dir / "bazi_kb.py"
    kb_mod.write_text("# updated\n", encoding="utf-8")
    os.utime(kb_mod, (2000, 2000))

    problems = mod.check_payload_freshness(exe, tmp_path)
    assert len(problems) == 1
    assert "knowledge-base/bazi_kb.py" in problems[0]

