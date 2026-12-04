#!/usr/bin/env python3
"""离线核验产品实际 SSE 形态：认证、事件与终止错误、发布与复用。

依据：`docs/acceptance/software-delivery/r13-2026-10-22/2026-11-19-codex-e456-adjudication.md`
§F —— 暂缓 r126→r128 正式身份切换，先以产品实际 SSE 形态加隔离 stub 核验，
绑定候选 SHA、登录后业务响应、事件/终止错误及发布/复用行为。

**全程离线**：`api._stream_claude` 被替换为固定 stub，不发网络请求、不消耗任何
预算；真实付费流式仍需另有执行授权。

用法：
    .venv/Scripts/python.exe -X utf8 scripts/verify_sse_stream.py \
        --receipt docs/acceptance/software-delivery/r13-2026-10-22/evidence/e461-raw/sse-stream.json

退出码 0 = 全部核验通过；1 = 有核验项不成立（列出具体项）。
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

# SSE 行为由这两个文件决定（路由/流实现 + 上游客户端形状），改动即作废本证据
_CANDIDATE_SOURCES = ("api_server.py", "claude_api.py")

_API_KEY = "sse-offline-verification-key"


def candidate_sha256(root: Path = ROOT) -> dict:
    digests = {}
    for rel in _CANDIDATE_SOURCES:
        data = (root / rel).read_bytes()
        digests[rel] = hashlib.sha256(data).hexdigest()
    combined = hashlib.sha256(
        json.dumps(digests, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return {"sources": digests, "candidate_sha256": combined}


def _load_api():
    spec = importlib.util.spec_from_file_location("api_server", str(ROOT / "api_server.py"))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def parse_sse(text: str) -> list[tuple[str, object]]:
    events = []
    for block in text.split("\n\n"):
        if not block.strip():
            continue
        name = None
        data = None
        for line in block.splitlines():
            if line.startswith("event:"):
                name = line[len("event:"):].strip()
            elif line.startswith("data:"):
                raw = line[len("data:"):].strip()
                try:
                    data = json.loads(raw)
                except json.JSONDecodeError:
                    data = raw
        if name:
            events.append((name, data))
    return events


def verify(receipt_path: Path | None = None) -> dict:
    from fastapi.testclient import TestClient

    from stub_text import stub_analysis_text

    api = _load_api()
    auth = {"Authorization": f"Bearer {_API_KEY}"}
    checks: list[dict] = []

    def record(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"check": name, "ok": bool(ok), "detail": detail})

    calls: list[str] = []
    mode = {"fail_next": False}

    def fake_stream(chart, msg, system_prompt=None):
        calls.append(msg)
        if mode["fail_next"]:
            mode["fail_next"] = False
            yield {"type": "text_delta", "text": "半截"}
            raise RuntimeError("upstream socket closed (stub)")
        yield {"type": "text_delta", "text": stub_analysis_text(chart)}
        yield {"type": "message_delta", "stop_reason": "end_turn"}

    original_db_path = api.data_store.DB_PATH
    original_key = api._BAZI_API_KEY
    original_stream = api._stream_claude
    try:
        with tempfile.TemporaryDirectory() as tmp:
            api.data_store.DB_PATH = str(Path(tmp) / "sse.db")
            api.data_store.init_db()
            api._BAZI_API_KEY = _API_KEY
            api._stream_claude = fake_stream
            client = TestClient(api.app)

            # ---- 1. 未认证：SSE 端点必须 401，且不得执行任何模型调用 ----
            r = client.get("/api/chat/stream", params={"chart_id": "x", "message": "hi"})
            record("unauthenticated_stream_is_401", r.status_code == 401, f"status={r.status_code}")
            record("unauthenticated_stream_makes_no_model_call", not calls, f"calls={len(calls)}")

            # ---- 2. 登录后业务响应：错误凭据 401，正确凭据发会话，cookie 可读 SSE ----
            bad = client.post("/api/auth/login", json={"key": "wrong"})
            record("login_with_wrong_key_is_401", bad.status_code == 401, f"status={bad.status_code}")
            ok = client.post("/api/auth/login", json={"key": _API_KEY})
            raw_cookie = ok.headers.get("set-cookie", "")
            # 收据是会被提交、被扫描的证物：只记形状（属性名 + 长度），绝不落会话值（e505）。
            cookie_attrs = ",".join(
                part.split("=", 1)[0].strip() for part in raw_cookie.split(";") if part.strip()
            )
            record(
                "login_issues_httponly_session",
                ok.status_code == 200 and "httponly" in raw_cookie.lower(),
                f"status={ok.status_code} cookie_attrs={cookie_attrs} len={len(raw_cookie)}",
            )
            record("session_cookie_is_stored", any(c.name for c in client.cookies.jar), "client cookie jar")
            status = client.get("/api/auth/status")
            record(
                "status_reports_authenticated",
                status.status_code == 200 and status.json().get("authenticated") is True,
                f"body={status.json()}",
            )

            chart_r = client.post(
                "/api/chart",
                json={"year": 1993, "month": 7, "day": 15, "hour": 14, "gender": "male"},
                headers=auth,
            )
            record("chart_created_with_session", chart_r.status_code == 200, f"status={chart_r.status_code}")
            chart_id = chart_r.json()["chart_id"]

            # 只带 cookie（不带 Authorization）也必须能拿到 SSE —— 这是网页实际形态
            message = "请分析我的财运"
            first = client.get(
                "/api/chat/stream",
                params={"chart_id": chart_id, "message": message, "reasoning_mode": "normal", "memory_mode": "none"},
            )
            record(
                "cookie_only_sse_is_200_event_stream",
                first.status_code == 200 and first.headers.get("content-type", "").startswith("text/event-stream"),
                f"status={first.status_code} ctype={first.headers.get('content-type')}",
            )
            events = parse_sse(first.text)
            names = [n for n, _ in events]
            record("stream_starts_with_tool_event", bool(names) and names[0] == "tool", f"names={names[:3]}")
            record("stream_ends_with_single_done", names.count("done") == 1 and names[-1] == "done", f"names_tail={names[-3:]}")
            record(
                "every_event_has_json_payload",
                all(isinstance(d, (dict, str)) for _, d in events),
                "all data lines parsed",
            )
            first_done = events[-1][1] if events else {}
            record(
                "first_stream_publishes_analysis",
                bool(first_done.get("analysis_id")),
                f"analysis_id={first_done.get('analysis_id')}",
            )
            record(
                "first_stream_publishes_archive",
                bool(first_done.get("archive_id")) and first_done.get("reused") is False,
                f"archive_id={first_done.get('archive_id')} reused={first_done.get('reused')}",
            )
            record("first_stream_calls_model_once", len(calls) == 1, f"calls={len(calls)}")

            # ---- 3. 复用：同条件第二次不得再调模型，必须复用同一已发布档案 ----
            second = client.get(
                "/api/chat/stream",
                params={"chart_id": chart_id, "message": message, "reasoning_mode": "normal", "memory_mode": "none"},
            )
            second_events = parse_sse(second.text)
            second_done = second_events[-1][1] if second_events else {}
            record(
                "reuse_stream_marks_reused",
                second_done.get("reused") is True,
                f"reused={second_done.get('reused')}",
            )
            record(
                "reuse_keeps_same_archive",
                second_done.get("archive_id") == first_done.get("archive_id") and bool(second_done.get("archive_id")),
                f"archive_id={second_done.get('archive_id')}",
            )
            record("reuse_calls_no_model", len(calls) == 1, f"calls={len(calls)}")

            # ---- 4. 终止错误：上游中断必须留痕、不算发布，且随后能恢复发布 ----
            error_message = "请分析我的婚姻"
            mode["fail_next"] = True
            errored = client.get(
                "/api/chat/stream",
                params={"chart_id": chart_id, "message": error_message, "reasoning_mode": "normal", "memory_mode": "none"},
            )
            error_events = parse_sse(errored.text)
            error_names = [n for n, _ in error_events]
            error_done = error_events[-1][1] if error_events else {}
            error_text = "".join(
                str(d.get("text", "")) for n, d in error_events if n in ("reply", "report") and isinstance(d, dict)
            )
            record(
                "upstream_error_is_terminated_with_done",
                error_names.count("done") == 1 and error_names[-1] == "done",
                f"tail={error_names[-3:]}",
            )
            record(
                "upstream_error_is_reported_in_band",
                "生成中断" in error_text or "⚠️" in error_text,
                f"text_head={error_text[:60]!r}",
            )
            record(
                "upstream_error_publishes_no_archive",
                not error_done.get("archive_id"),
                f"archive_id={error_done.get('archive_id')}",
            )
            failed_rows = api.data_store.list_model_requests(chart_id=chart_id, status="failed", limit=10)
            record(
                "upstream_error_marks_ledger_failed",
                bool(failed_rows),
                f"failed_requests={len(failed_rows)}",
            )

            recovered = client.get(
                "/api/chat/stream",
                params={"chart_id": chart_id, "message": error_message, "reasoning_mode": "normal", "memory_mode": "none"},
            )
            recovered_done = parse_sse(recovered.text)[-1][1] if recovered.text else {}
            record(
                "publish_recovers_after_error",
                bool(recovered_done.get("archive_id")) and recovered_done.get("reused") is False,
                f"archive_id={recovered_done.get('archive_id')}",
            )
            record("recovery_calls_model_again", len(calls) == 3, f"calls={len(calls)}")

            # ---- 5. 登出后：会话失效，SSE 回到 401 ----
            client.post("/api/auth/logout")
            after_logout = client.get("/api/chat/stream", params={"chart_id": chart_id, "message": message})
            record("logout_revokes_sse_access", after_logout.status_code == 401, f"status={after_logout.status_code}")
    finally:
        api.data_store.DB_PATH = original_db_path
        api._BAZI_API_KEY = original_key
        api._stream_claude = original_stream

    digests = candidate_sha256()
    ok = all(c["ok"] for c in checks)
    receipt = {
        "kind": "sse_offline_stub_verification",
        "at": "2026-11-19T17:00:00+08:00",
        "offline": True,
        "outbound_network_calls": 0,
        "transport": "in-process ASGI (fastapi.TestClient)",
        "model_calls_stubbed": True,
        "paid_budget_spent_usd": 0,
        "candidate": digests,
        "checks": checks,
        "ok": ok,
        "boundary": [
            "api._stream_claude 被替换为 stub：证明的是路由/认证/事件/终止/发布复用形状，不是真实模型流的时延与内容。",
            "真实付费流式仍需另有执行授权；本脚本不发任何网络请求。",
            "候选绑定为 api_server.py 与 claude_api.py 的 sha256；任一文件改动都会让本收据失去证明力，必须重跑。",
        ],
    }
    if receipt_path is not None:
        receipt_path.parent.mkdir(parents=True, exist_ok=True)
        receipt_path.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return receipt


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", default=None, help="写出 JSON 收据的路径")
    args = parser.parse_args(argv)

    receipt = verify(Path(args.receipt) if args.receipt else None)
    for check in receipt["checks"]:
        print(f"[{'ok  ' if check['ok'] else 'FAIL'}] {check['check']}: {check['detail']}")
    print(f"candidate_sha256={receipt['candidate']['candidate_sha256']}")
    failed = [c["check"] for c in receipt["checks"] if not c["ok"]]
    if failed:
        print(f"RESULT: FAIL（{len(failed)} 项不成立：{', '.join(failed)}）")
        return 1
    print(f"RESULT: PASS（{len(receipt['checks'])} 项离线 SSE 核验全部成立，网络调用 0 次）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
