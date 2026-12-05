"""Tests for scripts/check_secret_leaks.py (bounded secret scan)."""

from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location(
        "check_secret_leaks", ROOT / "scripts" / "check_secret_leaks.py"
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _repo(tmp_path: Path, files: dict[str, str], track: bool = True) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    for rel, text in files.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    if track:
        subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    return repo


def test_placeholders_are_not_reported(tmp_path: Path):
    module = _load()
    repo = _repo(tmp_path, {
        ".env.example": "BAZI_API_KEY=\nANTHROPIC_API_KEY=sk-ant-your-key-here\n",
        "docs/guide.md": "curl -H 'Authorization: Bearer YOUR_API_KEY' http://localhost:8000\n",
        "config.py": "API_KEY = os.environ.get('BAZI_API_KEY')\n",
    })
    count, problems, excluded = module.scan(repo)
    assert problems == []
    assert count == 3
    assert sum(excluded.values()) >= 2


def test_real_looking_key_is_reported(tmp_path: Path):
    module = _load()
    repo = _repo(tmp_path, {
        "logs/server.log": "2026-11-09 INFO auth BAZI_API_KEY=prodkey123456 enabled\n",
        "logs/session.log": "GET /api/charts cookie bazi_session=AbCdEfGhIjKlMnOpQrStUvWxYz123456\n",
    })
    count, problems, _excluded = module.scan(repo)
    assert count == 2
    assert len(problems) == 2
    assert any("api_key_assignment" in p for p in problems)
    assert any("session_cookie" in p for p in problems)


def test_untracked_files_are_out_of_scope(tmp_path: Path):
    module = _load()
    repo = _repo(tmp_path, {"tracked.md": "nothing here\n"}, track=False)
    (repo / "scratch.log").write_text("BAZI_API_KEY=prodkey123456\n", encoding="utf-8")
    count, problems, _excluded = module.scan(repo)
    assert count == 0
    assert problems == []


def test_non_git_root_fails_cleanly(tmp_path: Path, capsys):
    module = _load()
    not_a_repo = tmp_path / "plain"
    not_a_repo.mkdir()
    assert module.main(["--root", str(not_a_repo)]) == 1
    assert "不是 git 仓库" in capsys.readouterr().out


def test_main_passes_on_clean_repo(tmp_path: Path):
    module = _load()
    repo = _repo(tmp_path, {"notes.md": "no secrets here\n"})
    assert module.main(["--root", str(repo)]) == 0

def test_leak_report_is_masked(tmp_path: Path):
    module = _load()
    repo = _repo(tmp_path, {"config.json": '{"BAZI_API_KEY": "supersecretvalue123"}\n'})
    _count, problems, _excluded = module.scan(repo)
    assert problems
    joined = " ".join(problems)
    assert "supersecretvalue123" not in joined
    assert "已脱敏" in joined


def test_payload_scan_flags_baked_in_key(tmp_path: Path):
    module = _load()
    payload = tmp_path / "payload"
    (payload / "_internal").mkdir(parents=True)
    (payload / "XuanJiZi.exe").write_bytes(b"MZ\x00\x00BAZI_API_KEY=bakedkey123456\x00")
    (payload / "_internal" / "clean.bin").write_bytes(b"nothing here")
    files, total, problems = module.scan_payload(payload)
    assert files == 2 and total > 0
    assert any("baked_in" not in p and "api_key_assignment" in p for p in problems)
    assert "bakedkey123456" not in " ".join(problems)


def test_payload_scan_reports_missing_dir(tmp_path: Path):
    module = _load()
    files, total, problems = module.scan_payload(tmp_path / "nope")
    assert files == 0 and total == 0
    assert any("载荷目录不存在" in p for p in problems)

def test_vendor_prefixed_keys_are_detected(tmp_path: Path):
    module = _load()
    repo = _repo(tmp_path, {
        # AWS 文档样例 AKIAIOSFODNN7EXAMPLE 已被扫描器豁免（e693 归因），改用同格式的合成值。
        "config/aws.env": "AKIAQ7Z2X4N8V6M1P3R5\n",
        "config/gh.env": "ghp_0123456789abcdefghijABCDEFGHIJ0123\n",
        "config/slack.env": "xoxb-123456789012-abcdefghijkl\n",
        "config/g.json": '{"k": "AIzaSyA1234567890abcdefghijklmnopqrstuv"}\n',
    })
    _count, problems, _excluded = module.scan(repo)
    names = " ".join(problems)
    assert "aws_access_key" in names
    assert "github_token" in names
    assert "slack_token" in names
    assert "google_api_key" in names

