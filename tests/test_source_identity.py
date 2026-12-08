"""`scripts/check_source_identity.py` / `record_source_identity.py` 的隔离夹具测试（e463）。"""
from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parents[1] / "scripts"


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPT_DIR / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


RECORD = load("record_source_identity")
CHECK = load("check_source_identity")


def make_repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "static/js").mkdir(parents=True)
    (root / "templates").mkdir()
    (root / "scripts").mkdir()
    (root / "tests").mkdir()
    (root / "api_server.py").write_text("app = object()\n", encoding="utf-8")
    (root / "claude_api.py").write_text("def call(): ...\n", encoding="utf-8")
    (root / "app.spec").write_text("# spec\n", encoding="utf-8")
    (root / "requirements.txt").write_text("fastapi\n", encoding="utf-8")
    (root / "ruff.toml").write_text("line-length = 100\n", encoding="utf-8")
    (root / "static/js/api.js").write_text("export const a = 1;\n", encoding="utf-8")
    (root / "templates/index.html").write_text("<html></html>\n", encoding="utf-8")
    (root / "scripts/check_x.py").write_text("# 不在产品面\n", encoding="utf-8")
    (root / "tests/test_x.py").write_text("# 不在产品面\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    return root


def write_record(root: Path, record: dict | None = None) -> Path:
    acc = root / RECORD.ACC_REL
    acc.mkdir(parents=True, exist_ok=True)
    payload = record if record is not None else {"schema": 1, **RECORD.build_record(root)}
    path = acc / RECORD.RECORD
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return path


def test_product_files_are_root_only_and_exclude_scripts(tmp_path):
    root = make_repo(tmp_path)
    files = RECORD.product_files(root)
    assert "api_server.py" in files
    assert "static/js/api.js" in files
    assert "templates/index.html" in files
    assert "scripts/check_x.py" not in files
    assert "tests/test_x.py" not in files
    assert not any(f.startswith("scripts/") for f in files)


def test_record_roundtrip_is_green(tmp_path):
    root = make_repo(tmp_path)
    write_record(root)
    assert CHECK.evaluate(root) == []


def test_changed_source_is_reported(tmp_path):
    root = make_repo(tmp_path)
    write_record(root)
    (root / "api_server.py").write_text("app = object()  # 改了\n", encoding="utf-8")
    issues = CHECK.evaluate(root)
    assert any("api_server.py" in i and "源码已变" in i for i in issues), issues


def test_new_tracked_product_file_is_reported(tmp_path):
    root = make_repo(tmp_path)
    write_record(root)
    (root / "new_module.py").write_text("x = 1\n", encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    issues = CHECK.evaluate(root)
    assert any("新增但身份未录" in i and "new_module.py" in i for i in issues), issues


def test_removed_file_is_reported(tmp_path):
    root = make_repo(tmp_path)
    write_record(root)
    (root / "claude_api.py").unlink()
    subprocess.run(["git", "rm", "-q", "--cached", "claude_api.py"], cwd=root, check=True)
    issues = CHECK.evaluate(root)
    assert any("已不在跟踪集" in i and "claude_api.py" in i for i in issues), issues


def test_identity_sha256_tampering_is_reported(tmp_path):
    root = make_repo(tmp_path)
    record = {"schema": 1, **RECORD.build_record(root)}
    record["identity_sha256"] = "0" * 64
    write_record(root, record)
    issues = CHECK.evaluate(root)
    assert any("identity_sha256" in i for i in issues), issues


def test_file_count_mismatch_is_reported(tmp_path):
    root = make_repo(tmp_path)
    record = {"schema": 1, **RECORD.build_record(root)}
    record["file_count"] = record["file_count"] + 1
    write_record(root, record)
    issues = CHECK.evaluate(root)
    assert any("file_count" in i for i in issues), issues


def test_missing_record_is_reported(tmp_path):
    root = make_repo(tmp_path)
    issues = CHECK.evaluate(root)
    assert any("缺少源码身份记录" in i for i in issues), issues


def test_identity_changes_when_any_file_changes(tmp_path):
    root = make_repo(tmp_path)
    before = RECORD.build_record(root)["identity_sha256"]
    (root / "static/js/api.js").write_text("export const a = 2;\n", encoding="utf-8")
    after = RECORD.build_record(root)["identity_sha256"]
    assert before != after, "任一产品文件改动都必须改变合并身份"


def test_identity_ignores_line_endings(tmp_path):
    """同一提交在不同检出下必须算出同一身份（e702）。

    主工作树里 `requirements-lock.txt`、`user_data.py` 是 CRLF、干净克隆里是 LF；
    按原始字节算身份时，克隆里的 `check_source_identity` 必然报「源码已变」——锚定的就
    成了「这台机器的检出」而不是「这个提交」。Git 判定未修改用的也是归一后内容。
    """
    root = make_repo(tmp_path)
    write_record(root)
    (root / "requirements.txt").write_bytes(b"fastapi\r\n")
    assert CHECK.evaluate(root) == []


def test_identity_still_changes_when_only_content_changes(tmp_path):
    root = make_repo(tmp_path)
    write_record(root)
    (root / "requirements.txt").write_bytes(b"fastapi\r\nuvicorn\r\n")
    issues = CHECK.evaluate(root)
    assert any("requirements.txt: 源码已变" in i for i in issues), issues
