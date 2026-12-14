"""R-28 回归：MCP SSE 端点在 BAZI_API_KEY 非空时强制 Bearer 鉴权。"""

from __future__ import annotations

import asyncio
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_mcp_server():
    spec = importlib.util.spec_from_file_location("mcp_server_for_sse_auth_test", ROOT / "mcp_server.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_MCP = _load_mcp_server()


class _RecordingApp:
    """假内层 ASGI app：记录是否被放行，并回一个 200。"""

    def __init__(self):
        self.calls = []

    async def __call__(self, scope, receive, send):
        self.calls.append(scope.get("path"))
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"{}"})


def _drive(middleware, path, auth=None):
    messages = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        messages.append(message)

    headers = [(b"authorization", auth.encode("latin-1"))] if auth is not None else []
    scope = {"type": "http", "method": "GET", "path": path, "headers": headers}
    asyncio.run(middleware(scope, receive, send))
    return messages


def _status(messages):
    for message in messages:
        if message["type"] == "http.response.start":
            return message["status"]
    return None


def _header(messages, name):
    for message in messages:
        if message["type"] == "http.response.start":
            for key, value in message.get("headers") or []:
                if key.decode("latin-1").lower() == name:
                    return value.decode("latin-1")
    return None


def test_empty_key_passes_through_without_header():
    inner = _RecordingApp()
    middleware = _MCP._BearerAuthMiddleware(inner, "")
    messages = _drive(middleware, "/sse")
    assert inner.calls == ["/sse"]
    assert _status(messages) == 200


def test_protected_endpoints_block_missing_header():
    inner = _RecordingApp()
    middleware = _MCP._BearerAuthMiddleware(inner, "secret-key")
    for path in ("/sse", "/messages/?session_id=abc", "/messages/xyz"):
        messages = _drive(middleware, path)
        assert _status(messages) == 401, path
        assert _header(messages, "www-authenticate") == "Bearer", path
    assert inner.calls == []


def test_wrong_or_malformed_credentials_rejected():
    inner = _RecordingApp()
    middleware = _MCP._BearerAuthMiddleware(inner, "secret-key")
    for auth in ("Bearer wrong-key", "Basic secret-key", "secret-key", "Bearer  "):
        messages = _drive(middleware, "/sse", auth=auth)
        assert _status(messages) == 401, auth
    assert inner.calls == []


def test_correct_bearer_passes():
    inner = _RecordingApp()
    middleware = _MCP._BearerAuthMiddleware(inner, "secret-key")
    messages = _drive(middleware, "/sse", auth="Bearer secret-key")
    assert inner.calls == ["/sse"]
    assert _status(messages) == 200
    # scheme 大小写与多余空白同样放行
    messages = _drive(middleware, "/messages/xyz", auth="bearer   secret-key  ")
    assert _status(messages) == 200
    assert inner.calls == ["/sse", "/messages/xyz"]


def test_unprotected_paths_pass_without_credentials():
    inner = _RecordingApp()
    middleware = _MCP._BearerAuthMiddleware(inner, "secret-key")
    messages = _drive(middleware, "/docs")
    assert _status(messages) == 200
    assert inner.calls == ["/docs"]


def test_load_auth_key_env_first_then_file(tmp_path, monkeypatch):
    monkeypatch.setenv("BAZI_API_KEY", "env-key")
    assert _MCP._load_auth_key() == "env-key"
    monkeypatch.setenv("BAZI_API_KEY", "")
    key_file = tmp_path / ".bazi_api_key"
    key_file.write_text("  file-key  \n", encoding="utf-8")
    assert _MCP._load_auth_key(str(key_file)) == "file-key"
    missing = tmp_path / "missing"
    assert _MCP._load_auth_key(str(missing)) == ""


def test_sse_app_is_wrappable():
    """SSE 启动路径依赖 mcp.sse_app() 存在且可被中间件包裹。"""
    app = _MCP.mcp.sse_app()
    assert callable(app)
    wrapped = _MCP._BearerAuthMiddleware(app, "secret-key")
    assert callable(wrapped)
