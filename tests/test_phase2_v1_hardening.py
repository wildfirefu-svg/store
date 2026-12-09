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


def test_r96_conftest_isolates_user_data_dir_and_preserves_real_db():
    import hashlib
    import sys

    sys.path.insert(0, str(ROOT))
    import data_store
    import user_data
    from tests import conftest as tc

    real_db = tc.real_user_db_path()
    before = (
        (real_db.stat().st_size, hashlib.sha256(real_db.read_bytes()).hexdigest())
        if (real_db is not None and real_db.is_file())
        else None
    )

    assert "xjz_pytest_appdata_" in os.environ.get("LOCALAPPDATA", "")
    assert "xjz_pytest_appdata_" in user_data.default_db_path()
    if real_db is not None:
        assert os.path.abspath(data_store.DB_PATH) != os.path.abspath(str(real_db))

    # 实际写一条记录，验证落入隔离库且真实用户库零变动
    data_store.init_db()
    data_store.save_chart("r96_probe_id", "r96_probe", {"year": 2000}, {"four_pillars": {}})
    assert data_store.get_chart("r96_probe_id") is not None

    if real_db is not None:
        if before is None:
            assert not real_db.exists()
        else:
            after = (real_db.stat().st_size, hashlib.sha256(real_db.read_bytes()).hexdigest())
            assert after == before



def test_build_preflight_rejects_tree_change_after_build(tmp_path, monkeypatch):
    """R-91：构建后重算指纹，构建窗口内源码变化必须拒绝生成安装器。"""
    import sys

    sys.path.insert(0, str(ROOT / "scripts"))
    import check_build_preflight as preflight

    repo = tmp_path / "repo"
    (repo / ".git").mkdir(parents=True)
    dirty = {"value": ""}

    def _runner(cmd, **kwargs):
        if "rev-parse" in cmd:
            return subprocess.CompletedProcess(cmd, 0, stdout="deadbeef1234\n", stderr="")
        return subprocess.CompletedProcess(cmd, 0, stdout=dirty["value"], stderr="")

    monkeypatch.setattr(preflight.subprocess, "run", _runner)

    before = preflight.git_fingerprint(repo)
    after_same = preflight.git_fingerprint(repo)
    assert preflight.compare_fingerprints(before, after_same) == []

    # 构建窗口内改动已跟踪文件 -> 拒绝
    dirty["value"] = " M api_server.py\n"
    after_dirty = preflight.git_fingerprint(repo)
    problems = preflight.compare_fingerprints(before, after_dirty)
    assert len(problems) == 1
    assert "改动集合" in problems[0]

    # HEAD 变化 -> 拒绝
    problems = preflight.compare_fingerprints(
        {"state": "ok", "head": "aaa", "dirty_tracked": []},
        {"state": "ok", "head": "bbb", "dirty_tracked": []},
    )
    assert len(problems) == 1 and "HEAD" in problems[0]

    # 指纹不可用 -> fail-closed，不放行
    problems = preflight.compare_fingerprints(
        {"state": "error"}, {"state": "ok", "head": "bbb", "dirty_tracked": []})
    assert len(problems) == 1


def test_build_installer_aborts_when_preflight_guard_fails(tmp_path, monkeypatch):
    """R-91：安装器入口在指纹不一致时返回非零、不调用 iscc。"""
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "build_installer_r91", ROOT / "installer" / "build_installer.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    preflight_json = tmp_path / "preflight.json"
    preflight_json.write_text(json.dumps({"git_tree": {"head": "deadbeef"}}), encoding="utf-8")

    monkeypatch.setattr(mod.shutil, "which", lambda name: "iscc")
    monkeypatch.setattr(mod, "check_payload_freshness", lambda *a, **k: [])
    compiled = {"n": 0}

    def _fail_guard(cmd, **kwargs):
        if "--verify-after" in cmd:
            return subprocess.CompletedProcess(cmd, 1, stdout="[FAIL] 指纹变化\n", stderr="")
        compiled["n"] += 1
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr(mod.subprocess, "run", _fail_guard)
    rc = mod.main(["--build-id", "20991231r999", "--preflight-json", str(preflight_json)])
    assert rc == 7
    assert compiled["n"] == 0


def test_release_manifest_rejects_sqlite_sidecars_in_payload(tmp_path):
    """R-93：载荷目录出现 .db-wal/.db-shm 必须判失败。"""
    import sys

    sys.path.insert(0, str(ROOT / "scripts"))
    import verify_release_manifest as vrm

    payload = tmp_path / "payload"
    (payload / "knowledge-base").mkdir(parents=True)
    (payload / "knowledge-base" / "bazi_kb.db").write_bytes(b"db")

    failures: list[str] = []
    vrm.check_payload_sqlite_sidecars(failures, str(payload))
    assert failures == []

    (payload / "knowledge-base" / "bazi_kb.db-wal").write_bytes(b"wal")
    (payload / "knowledge-base" / "bazi_kb.db-shm").write_bytes(b"shm")
    vrm.check_payload_sqlite_sidecars(failures, str(payload))
    assert len(failures) == 1
    assert "bazi_kb.db-wal" in failures[0] and "bazi_kb.db-shm" in failures[0]


def test_pdf_temp_dir_avoids_process_cwd(tmp_path):
    """R-84：PDF 临时产物落在用户数据目录，不污染进程 CWD。"""
    import sys

    sys.path.insert(0, str(ROOT))
    pytest.importorskip("fastapi")
    try:
        import api_server
    except Exception as exc:  # 环境缺依赖时不算失败，但必须显式跳过
        pytest.skip(f"api_server 导入不可用：{exc}")

    temp_dir = pathlib.Path(api_server._pdf_temp_dir()).resolve()
    assert temp_dir != pathlib.Path.cwd().resolve()
    assert "agent" not in temp_dir.parts[:1]


def test_case_retrieval_degrades_offline_without_local_model(tmp_path, monkeypatch):
    """R-76：未显式开启在线下载且缺本地权重时，chroma 快速退化为 simple_match。"""
    import sys
    import time

    sys.path.insert(0, str(ROOT))
    sys.path.insert(0, str(ROOT / "knowledge-base"))
    monkeypatch.delenv("BAZI_CASE_VECTOR_ONLINE", raising=False)
    monkeypatch.delenv("HF_HUB_OFFLINE", raising=False)
    monkeypatch.delenv("TRANSFORMERS_OFFLINE", raising=False)
    try:
        import case_retrieval
    except Exception as exc:
        pytest.skip(f"case_retrieval 依赖不可用：{exc}")

    retriever = case_retrieval.CaseRetriever(
        chroma_persist_dir=str(tmp_path / "chroma-absent"))
    started = time.monotonic()
    available = retriever._init_chroma()
    elapsed = time.monotonic() - started

    assert available is False
    assert os.environ["HF_HUB_OFFLINE"] == "1"
    assert elapsed < 60, f"离线退化耗时 {elapsed:.1f}s，超出有界范围"


