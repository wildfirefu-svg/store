"""`desktop_app.py` 的启动路径测试（e470）。

背景：桌面版是 goal 要求的主要交付形态（Windows 双击即用、pywebview + 本地 FastAPI），
但到 e470 为止 `tests/` 与 `scripts/` 里**没有任何一处**引用 `desktop_app.py`——
它既不在快速启动流里，也不在任何门里。也就是说：改坏窗口尺寸、健康检查循环、
`--server-only` 分支或 `start_server()` 的 host/port，全量套件都不会变红。

本文件只测得起、测得住的部分（不真开窗口）：
1. `_get_base_path()` 指向模块所在目录；
2. `start_server()` 把 host/port/log_level 原样交给 `uvicorn.run`；
3. `main()` 的 `--server-only` 分支只起服务、不建窗口（P11 frozen 验收用的形状）；
4. 正常分支：健康检查 30 次仍失败时**照旧建窗口**、参数与 URL 正确、`webview.start()` 被调用；
5. 健康检查一次成功时不再空转。
"""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "desktop_app.py"


@pytest.fixture(scope="module")
def desktop():
    """导入 desktop_app，并把导入期的 chdir 副作用恢复掉。"""
    before = os.getcwd()
    try:
        spec = importlib.util.spec_from_file_location("desktop_app_under_test", MODULE_PATH)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        yield module
    finally:
        os.chdir(before)


def test_base_path_points_at_module_directory(desktop):
    assert Path(desktop._get_base_path()).resolve() == MODULE_PATH.parent


def test_start_server_passes_host_port_and_log_level(desktop, monkeypatch):
    calls = []
    monkeypatch.setattr(desktop.uvicorn, "run", lambda app, **kw: calls.append((app, kw)))
    desktop.start_server()
    assert len(calls) == 1
    app, kwargs = calls[0]
    assert app is desktop.app
    assert kwargs["host"] == "127.0.0.1"
    assert kwargs["port"] == desktop.PORT
    assert kwargs["log_level"] == "warning"


def test_server_only_branch_skips_window(desktop, monkeypatch):
    started = []
    windows = []
    monkeypatch.setattr(sys, "argv", ["desktop_app.py", "--server-only"])
    monkeypatch.setattr(desktop, "start_server", lambda: started.append(True))
    monkeypatch.setattr(desktop.webview, "create_window", lambda **kw: windows.append(kw))
    desktop.main()
    assert started == [True]
    assert windows == []


def test_health_loop_gives_up_after_30_tries_but_still_opens_window(desktop, monkeypatch):
    attempts = []
    sleeps = []
    windows = []
    started = []

    def boom(url, timeout=None):
        attempts.append(url)
        raise OSError("not up yet")

    import urllib.request

    monkeypatch.setattr(sys, "argv", ["desktop_app.py"])
    monkeypatch.setattr(urllib.request, "urlopen", boom)
    monkeypatch.setattr(desktop.time, "sleep", lambda seconds: sleeps.append(seconds))
    monkeypatch.setattr(desktop.webview, "create_window", lambda **kw: windows.append(kw) or object())
    monkeypatch.setattr(desktop.webview, "start", lambda **kw: started.append(kw))
    desktop.main()

    expected_url = f"http://{desktop.HOST}:{desktop.PORT}"
    assert attempts == [expected_url + "/api/health"] * 30
    assert sleeps == [0.3] * 30
    assert len(windows) == 1
    window = windows[0]
    assert window["url"] == expected_url
    assert (window["width"], window["height"]) == (1440, 900)
    assert window["min_size"] == (1024, 680)
    assert window["confirm_close"] is True
    assert window["text_select"] is True
    assert window["title"].startswith("玄机子")
    assert started == [{"debug": False}]


def test_health_loop_stops_at_first_success(desktop, monkeypatch):
    attempts = []
    sleeps = []
    windows = []

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def ok(url, timeout=None):
        attempts.append(url)
        return Response()

    import urllib.request

    monkeypatch.setattr(sys, "argv", ["desktop_app.py"])
    monkeypatch.setattr(urllib.request, "urlopen", ok)
    monkeypatch.setattr(desktop.time, "sleep", lambda seconds: sleeps.append(seconds))
    monkeypatch.setattr(desktop.webview, "create_window", lambda **kw: windows.append(kw) or object())
    monkeypatch.setattr(desktop.webview, "start", lambda **kw: None)
    desktop.main()

    assert len(attempts) == 1
    assert sleeps == []
    assert len(windows) == 1


def test_window_url_uses_config_port_not_hardcoded(desktop):
    """端口来自 config.API_PORT；写死 8000 就会和改过端口的部署打架。"""
    from config import API_PORT

    assert desktop.PORT == API_PORT
