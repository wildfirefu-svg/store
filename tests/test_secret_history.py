"""Tests for scripts/check_secret_history.py (git blob history scan)."""

from __future__ import annotations

import importlib.util
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load():
    spec = importlib.util.spec_from_file_location(
        "check_secret_history", ROOT / "scripts" / "check_secret_history.py"
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


def _repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "dev@example.invalid")
    _git(repo, "config", "user.name", "dev")
    return repo


def _commit(repo: Path, files: dict[str, str], message: str) -> None:
    for rel, text in files.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", message)


def test_secret_removed_from_worktree_is_still_found(tmp_path: Path):
    module = _load()
    repo = _repo(tmp_path)
    _commit(repo, {"app.log": "BAZI_API_KEY=prodkey123456\n"}, "add log")
    _commit(repo, {"app.log": "rotated\n"}, "scrub log")
    res = module.scan(repo)
    assert res["candidates"] >= 2
    assert res["text_blobs_scanned"] >= 2
    assert any("api_key_assignment" in p for p in res["problems"])


def test_json_form_assignment_is_detected(tmp_path: Path):
    module = _load()
    repo = _repo(tmp_path)
    _commit(repo, {"config.json": '{"BAZI_API_KEY": "prodkey123456"}\n'}, "json config")
    res = module.scan(repo)
    assert any("api_key_assignment" in p for p in res["problems"])


def test_report_does_not_echo_the_secret(tmp_path: Path):
    module = _load()
    repo = _repo(tmp_path)
    _commit(repo, {"config.json": '{"BAZI_API_KEY": "supersecretvalue"}\n'}, "json config")
    res = module.scan(repo)
    assert res["problems"]
    joined = " ".join(res["problems"])
    assert "supersecretvalue" not in joined
    assert "已脱敏" in joined


def test_placeholders_in_history_are_ignored(tmp_path: Path):
    module = _load()
    repo = _repo(tmp_path)
    _commit(repo, {".env.example": "BAZI_API_KEY=your-auth-key-here\n"}, "example env")
    _commit(repo, {"docs/guide.md": "curl -H 'Authorization: Bearer YOUR_API_KEY'\n"}, "docs")
    assert module.scan(repo)["problems"] == []


def test_binary_blobs_are_skipped(tmp_path: Path):
    module = _load()
    repo = _repo(tmp_path)
    blob = repo / "image.bin"
    blob.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00BAZI_API_KEY=prodkey123456")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "binary")
    assert module.scan(repo)["problems"] == []


def test_missing_object_in_batch_is_a_problem():
    module = _load()
    wanted = ["aaaa1111", "bbbb2222"]
    batch = b"aaaa1111 missing\n"
    parsed, scanned, problems = module.parse_batch(batch, wanted, {})
    assert parsed == 0 and scanned == 0
    assert any("批读取缺对象" in p for p in problems)
    assert any("批读取不完整" in p for p in problems)


def test_truncated_batch_is_a_problem():
    module = _load()
    wanted = ["aaaa1111", "bbbb2222"]
    body = b"hello\n"
    batch = b"aaaa1111 blob 6\n" + body + b"\n"
    parsed, scanned, problems = module.parse_batch(batch, wanted, {"aaaa1111": {"x.txt"}})
    assert parsed == 1 and scanned == 1
    assert any("批读取不完整" in p for p in problems)


def test_main_reports_pass_on_clean_history(tmp_path: Path, capsys):
    module = _load()
    repo = _repo(tmp_path)
    _commit(repo, {"notes.md": "nothing secret\n"}, "init")
    assert module.main(["--root", str(repo)]) == 0
    out = capsys.readouterr().out
    assert "PASS" in out and "候选" in out


def test_main_fails_on_leak(tmp_path: Path):
    module = _load()
    repo = _repo(tmp_path)
    _commit(repo, {"session.log": "bazi_session=AbCdEfGhIjKlMnOpQrStUvWxYz123456\n"}, "log")
    assert module.main(["--root", str(repo)]) == 1

def test_offline_placeholder_bearer_is_ignored(tmp_path: Path):
    module = _load()
    repo = _repo(tmp_path)
    _commit(repo, {"tests/test_stub.py": 'h = {"Authorization": "Bearer OFFLINE-PLACEHOLDER"}\n'}, "stub")
    assert module.scan(repo)['problems'] == []


def test_unreachable_blob_found_only_when_requested(tmp_path: Path):
    module = _load()
    repo = _repo(tmp_path)
    _commit(repo, {'app.py': 'print(1)\n'}, 'base')
    blob = subprocess.run(
        ['git', 'hash-object', '-w', '--stdin'], cwd=repo, check=True,
        input=b'BAZI_API_KEY=danglingkey123456\n', capture_output=True,
    ).stdout.decode().strip()
    assert blob
    assert module.scan(repo)['problems'] == []
    res = module.scan(repo, include_unreachable=True)
    assert res['unreachable_blobs'] >= 1
    assert any('api_key_assignment' in p for p in res['problems'])

def test_vendor_prefixed_key_in_history_is_detected(tmp_path: Path):
    module = _load()
    repo = _repo(tmp_path)
    # 不用 AWS 文档样例 AKIAIOSFODNN7EXAMPLE：它已被扫描器作为公开样例豁免
    # （e693 的归因表把它写进了 git 对象），用它做夹具测不到「真密钥会被发现」。
    _commit(repo, {"deploy.sh": "export AWS_KEY=AKIAQ7Z2X4N8V6M1P3R5\n"}, "add deploy")
    _commit(repo, {"deploy.sh": "export AWS_KEY=<from-secrets-manager>\n"}, "scrub")
    res = module.scan(repo)
    assert any("aws_access_key" in p for p in res["problems"])

