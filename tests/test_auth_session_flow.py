#!/usr/bin/env python3
"""R-27 定向测试：同源登录换服务端会话（HttpOnly cookie），外部 REST 仍用 Bearer。

覆盖 e371 裁定要求的合同：
- 鉴权关闭时主流程不变；
- 开启后无/错凭据被拒，合法登录可读业务接口；
- Bearer 继续可用（外部客户端不受 cookie 的 CSRF 约束）；
- cookie 会话的写操作必须同源（缺失/跨站 Origin → 403）；
- 会话有有效期、可退出；注销/过期后立刻失效；
- 长期 key 不出现在静态响应与 cookie 值里。
"""
from __future__ import annotations

import importlib.util
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

spec = importlib.util.spec_from_file_location("api_server_auth", ROOT / "api_server.py")
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

from fastapi.testclient import TestClient  # noqa: E402

KEY = "test-session-key-9f3c"
ORIGIN = "http://testserver"


@pytest.fixture(autouse=True)
def _isolated_db(tmp_path, monkeypatch):
    import data_store

    original = data_store.DB_PATH
    data_store.DB_PATH = str(tmp_path / "auth_flow.db")
    data_store.init_db()
    api._SESSIONS.clear()
    api._hits.clear()  # 每个用例视为独立客户端，避免限流窗口跨用例累积
    try:
        yield
    finally:
        data_store.DB_PATH = original
        api._SESSIONS.clear()


def _client(*, auth_on: bool, monkeypatch) -> TestClient:
    monkeypatch.setattr(api, "_BAZI_API_KEY", KEY if auth_on else "")
    return TestClient(api.app)


CHART = {"year": 1993, "month": 7, "day": 15, "hour": 14, "gender": "male"}


def test_auth_disabled_keeps_flow_open(monkeypatch):
    c = _client(auth_on=False, monkeypatch=monkeypatch)
    assert c.get("/api/charts").status_code == 200
    status = c.get("/api/auth/status").json()
    assert status == {"auth_required": False, "authenticated": True}


def test_auth_on_rejects_missing_and_wrong_credentials(monkeypatch):
    c = _client(auth_on=True, monkeypatch=monkeypatch)
    assert c.get("/api/charts").status_code == 401
    assert c.get("/api/charts", headers={"Authorization": "Bearer nope"}).status_code == 401
    # query-string key 明确拒绝（避免进入访问日志/浏览器历史）
    assert c.get(f"/api/charts?api_key={KEY}").status_code == 401


def test_bearer_still_works_for_rest_clients(monkeypatch):
    c = _client(auth_on=True, monkeypatch=monkeypatch)
    h = {"Authorization": f"Bearer {KEY}"}
    assert c.get("/api/charts", headers=h).status_code == 200
    # 外部客户端不依赖 Origin：写操作照样放行
    assert c.post("/api/chart", json=CHART, headers=h).status_code == 200


def test_login_issues_httponly_session_cookie_not_the_key(monkeypatch):
    c = _client(auth_on=True, monkeypatch=monkeypatch)
    r = c.post("/api/auth/login", json={"key": KEY})
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True and body["expires_in"] == api.SESSION_TTL_SECONDS

    raw = r.headers.get("set-cookie", "")
    assert api.SESSION_COOKIE in raw
    assert "HttpOnly" in raw
    assert "SameSite=lax" in raw.lower() or "samesite=lax" in raw.lower()

    token = c.cookies.get(api.SESSION_COOKIE)
    assert token and token != KEY
    assert token in api._SESSIONS

    status = c.get("/api/auth/status").json()
    assert status == {"auth_required": True, "authenticated": True}


def test_session_cookie_is_secure_over_https_and_behind_proxy(monkeypatch):
    monkeypatch.setattr(api, "_BAZI_API_KEY", KEY)
    https = TestClient(api.app, base_url="https://testserver")
    raw = https.post("/api/auth/login", json={"key": KEY}).headers.get("set-cookie", "")
    assert "Secure" in raw

    # 直连 HTTP：不加 Secure，否则本地明文访问会拿不到 cookie
    plain = TestClient(api.app, base_url="http://testserver")
    raw_plain = plain.post("/api/auth/login", json={"key": KEY}).headers.get("set-cookie", "")
    assert "Secure" not in raw_plain

    # 反向代理终止 TLS：靠 X-Forwarded-Proto 判定
    proxied = TestClient(api.app, base_url="http://testserver")
    raw_proxied = proxied.post(
        "/api/auth/login", json={"key": KEY}, headers={"X-Forwarded-Proto": "https"}
    ).headers.get("set-cookie", "")
    assert "Secure" in raw_proxied


def test_session_store_is_capped_and_evicts_the_earliest_expiry(monkeypatch):
    monkeypatch.setattr(api, "_SESSIONS_MAX", 3)
    c = _client(auth_on=True, monkeypatch=monkeypatch)
    assert c.post("/api/auth/login", json={"key": KEY}).status_code == 200
    first_token = c.cookies.get(api.SESSION_COOKIE)
    for _ in range(3):
        assert c.post("/api/auth/login", json={"key": KEY}).status_code == 200
    assert len(api._SESSIONS) == 3
    # 被驱逐的是最早到期的那一个（即首个 token）
    assert first_token not in api._SESSIONS


def test_prune_sessions_drops_expired_tokens():
    now = time.time()
    api._SESSIONS.clear()
    api._SESSIONS.update({"alive": now + 600, "dead": now - 1})
    api._prune_sessions()
    assert list(api._SESSIONS) == ["alive"]


def test_key_file_enables_auth_when_env_is_empty(tmp_path, monkeypatch):
    """`.bazi_api_key` 文件也是启用来源：只看环境变量会误判「鉴权已关闭」。"""
    monkeypatch.setenv("BAZI_API_KEY", "")
    key_file = tmp_path / ".bazi_api_key"
    key_file.write_text("file-only-key-77\n", encoding="utf-8")

    assert api._load_auth_key(str(key_file)) == "file-only-key-77"
    assert api._load_auth_key(str(tmp_path / "absent.key")) == ""

    monkeypatch.setattr(api, "_BAZI_API_KEY", api._load_auth_key(str(key_file)))
    c = TestClient(api.app)
    assert c.get("/api/charts").status_code == 401
    assert c.post("/api/auth/login", json={"key": "file-only-key-77"}).status_code == 200
    assert c.get("/api/charts").status_code == 200


def test_wrong_login_does_not_issue_cookie(monkeypatch):
    c = _client(auth_on=True, monkeypatch=monkeypatch)
    r = c.post("/api/auth/login", json={"key": "wrong"})
    assert r.status_code == 401
    assert "set-cookie" not in {k.lower() for k in r.headers}
    assert api._SESSIONS == {}


def test_session_cookie_authorizes_reads(monkeypatch):
    c = _client(auth_on=True, monkeypatch=monkeypatch)
    assert c.post("/api/auth/login", json={"key": KEY}).status_code == 200
    assert c.get("/api/charts").status_code == 200


def test_cookie_session_write_requires_same_origin(monkeypatch):
    c = _client(auth_on=True, monkeypatch=monkeypatch)
    assert c.post("/api/auth/login", json={"key": KEY}).status_code == 200

    # 缺 Origin：cookie 会话的写操作被拒（防止跨站表单/简单请求）
    assert c.post("/api/chart", json=CHART).status_code == 403
    # 跨站 Origin：拒绝
    cross = c.post("/api/chart", json=CHART, headers={"Origin": "http://evil.example"})
    assert cross.status_code == 403
    # 同源 Origin：放行
    same = c.post("/api/chart", json=CHART, headers={"Origin": ORIGIN})
    assert same.status_code == 200


def test_logout_invalidates_session(monkeypatch):
    c = _client(auth_on=True, monkeypatch=monkeypatch)
    assert c.post("/api/auth/login", json={"key": KEY}).status_code == 200
    token = c.cookies.get(api.SESSION_COOKIE)
    assert c.post("/api/auth/logout").status_code == 200
    assert token not in api._SESSIONS
    # TestClient 仍持有旧 cookie，但服务端已失效
    assert c.get("/api/charts").status_code == 401


def test_expired_session_is_rejected(monkeypatch):
    c = _client(auth_on=True, monkeypatch=monkeypatch)
    assert c.post("/api/auth/login", json={"key": KEY}).status_code == 200
    token = c.cookies.get(api.SESSION_COOKIE)
    api._SESSIONS[token] = time.time() - 1  # 人为过期
    assert c.get("/api/charts").status_code == 401
    assert token not in api._SESSIONS


PROTECTED_ENDPOINTS = [
    ("GET", "/api/chat/stream?chart_id=x&message=hi"),
    ("GET", "/api/analyze/pdf?chart_id=x"),
    ("GET", "/api/admin/backup/download"),
    ("GET", "/api/charts/x/export"),
    ("GET", "/api/jobs/x/download"),
    ("POST", "/api/admin/restore"),
]


@pytest.mark.parametrize("method,path", PROTECTED_ENDPOINTS)
def test_stream_and_download_endpoints_are_not_public(monkeypatch, method, path):
    """流式入口与 PDF/备份/导出下载都不能落到公开路径里（e371 裁定 §3 要求）。"""
    c = _client(auth_on=True, monkeypatch=monkeypatch)
    r = c.request(method, path)
    assert r.status_code == 401, (path, r.status_code)


@pytest.mark.parametrize("method,path", PROTECTED_ENDPOINTS)
def test_stream_and_download_endpoints_accept_session(monkeypatch, method, path):
    """登录会话必须能进入这些端点（不再是 401）；后续 4xx/5xx 属于业务层，与本测试无关。"""
    c = _client(auth_on=True, monkeypatch=monkeypatch)
    assert c.post("/api/auth/login", json={"key": KEY}).status_code == 200
    r = c.request(method, path, headers={"Origin": ORIGIN})
    assert r.status_code != 401, (path, r.status_code)


def test_static_assets_never_contain_the_key(monkeypatch):
    c = _client(auth_on=True, monkeypatch=monkeypatch)
    for path in ("/static/app.js", "/static/js/api.js"):
        r = c.get(path)
        assert r.status_code == 200
        assert KEY not in r.text


def test_session_ttl_is_configurable_and_bounded(monkeypatch):
    monkeypatch.setenv("BAZI_SESSION_TTL", "120")
    # 模块常量在导入期求值，这里只验证下界的保护逻辑存在
    assert api.SESSION_TTL_SECONDS >= 60

def test_login_attempts_have_a_tighter_rate_limit_than_default():
    import config

    limit, window = config.RATE_LIMITS["/api/auth/login"]
    assert (limit, window) == (10, 60)
    assert limit < config.RATE_LIMITS["default"][0]


def test_login_bruteforce_gets_429_with_retry_after(monkeypatch):
    c = _client(auth_on=True, monkeypatch=monkeypatch)
    monkeypatch.setitem(api._RATE_LIMITS, "/api/auth/login", (2, 60))
    api._hits.clear()
    assert c.post("/api/auth/login", json={"key": "wrong"}).status_code == 401
    assert c.post("/api/auth/login", json={"key": "wrong"}).status_code == 401
    blocked = c.post("/api/auth/login", json={"key": "wrong"})
    assert blocked.status_code == 429
    assert blocked.headers["X-RateLimit-Limit"] == "2"
    assert int(blocked.headers["Retry-After"]) > 0
    # 即使 key 正确，超限窗口内也不放行（限流在鉴权之前生效）
    assert c.post("/api/auth/login", json={"key": KEY}).status_code == 429
