"""离线 SSE 核验脚本自身的行为：候选绑定、全项通过、失败退出码。"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _script():
    spec = importlib.util.spec_from_file_location(
        "verify_sse_stream", str(ROOT / "scripts" / "verify_sse_stream.py")
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_candidate_sha_binds_both_source_files(tmp_path):
    mod = _script()
    for name, body in (("api_server.py", "a"), ("claude_api.py", "b")):
        (tmp_path / name).write_text(body, encoding="utf-8")
    first = mod.candidate_sha256(tmp_path)
    assert set(first["sources"]) == {"api_server.py", "claude_api.py"}
    assert first["candidate_sha256"] == mod.candidate_sha256(tmp_path)["candidate_sha256"]

    (tmp_path / "claude_api.py").write_text("b2", encoding="utf-8")
    assert mod.candidate_sha256(tmp_path)["candidate_sha256"] != first["candidate_sha256"], (
        "上游客户端一改，候选绑定就必须变；否则收据会替旧代码背书"
    )


def test_offline_verification_covers_auth_events_errors_and_reuse():
    mod = _script()
    receipt = mod.verify(None)
    assert receipt["ok"] is True, [c for c in receipt["checks"] if not c["ok"]]
    checks = {c["check"]: c["ok"] for c in receipt["checks"]}
    for name in (
        "unauthenticated_stream_is_401",
        "login_issues_httponly_session",
        "cookie_only_sse_is_200_event_stream",
        "stream_ends_with_single_done",
        "first_stream_publishes_archive",
        "reuse_stream_marks_reused",
        "reuse_calls_no_model",
        "upstream_error_is_terminated_with_done",
        "upstream_error_marks_ledger_failed",
        "publish_recovers_after_error",
        "logout_revokes_sse_access",
    ):
        assert checks.get(name) is True, f"缺少或未通过：{name}"
    assert receipt["outbound_network_calls"] == 0
    assert receipt["model_calls_stubbed"] is True
    assert len(receipt["checks"]) >= 20


def test_receipt_never_records_a_session_cookie_value():
    """证物会被提交与扫描：会话值不得进收据（e505 由 check_secret_leaks 抓出）。"""
    mod = _script()
    receipt = mod.verify(None)
    blob = json.dumps(receipt, ensure_ascii=False)
    assert "bazi_session=" not in blob, "收据里不得出现会话 cookie 的值"
    cookie_check = next(c for c in receipt["checks"] if c["check"] == "login_issues_httponly_session")
    assert "cookie_attrs=" in cookie_check["detail"] and "HttpOnly" in cookie_check["detail"]


def test_main_writes_receipt_and_returns_zero_on_pass(tmp_path, capsys):
    mod = _script()
    receipt_path = tmp_path / "sse.json"
    code = mod.main(["--receipt", str(receipt_path)])
    assert code == 0
    data = json.loads(receipt_path.read_text(encoding="utf-8"))
    assert data["ok"] is True and data["kind"] == "sse_offline_stub_verification"
    assert "RESULT: PASS" in capsys.readouterr().out


def test_main_returns_nonzero_when_a_check_fails(tmp_path, monkeypatch, capsys):
    mod = _script()

    def fake_verify(_receipt):
        return {
            "kind": "sse_offline_stub_verification",
            "candidate": {"candidate_sha256": "0" * 64, "sources": {}},
            "checks": [{"check": "stream_ends_with_single_done", "ok": False, "detail": "two done events"}],
            "ok": False,
        }

    monkeypatch.setattr(mod, "verify", fake_verify)
    code = mod.main(["--receipt", str(tmp_path / "x.json")])
    assert code == 1
    out = capsys.readouterr().out
    assert "RESULT: FAIL" in out and "stream_ends_with_single_done" in out
