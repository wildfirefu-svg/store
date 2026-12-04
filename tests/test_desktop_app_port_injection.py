"""桌面端端口必须来自配置，不能写死（e470 裁定要求的可复现反例）。

e470 裁定：把 `PORT = API_PORT` 换成 `PORT = 8000`，原来的六项桌面测试仍全绿——
说明它们证明不了「端口来自配置」。本文件在**导入之前**用环境变量注入非默认端口，
再核对服务监听、健康探测 URL 与窗口 URL 都用同一个注入值；最后拿一份把端口写死
`8000` 的副本跑同一套断言，它必须失败。

判据（裁定原文）：原实现通过、写死端口的副本失败。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
INJECTED_PORT = 18123
DEFAULT_PORT = 8000

# 子进程探针：真实导入 desktop_app（含 config/api_server），但把 uvicorn / 线程 /
# urllib / webview 换成记录器，于是「监听什么端口、探测什么 URL、窗口指向什么」都能读出来。
PROBE = r'''
import importlib.util
import json
import os
import sys
import urllib.request

mutant_path = os.environ.get("PROBE_DESKTOP_PATH")
if mutant_path:
    spec = importlib.util.spec_from_file_location("desktop_app_mutant", mutant_path)
    desktop = importlib.util.module_from_spec(spec)
    sys.modules["desktop_app_mutant"] = desktop
    spec.loader.exec_module(desktop)
else:
    import desktop_app as desktop

captured = {}


def fake_run(app, host=None, port=None, log_level=None):
    captured["uvicorn"] = {"host": host, "port": port, "log_level": log_level}


class FakeThread:
    def __init__(self, target=None, daemon=None):
        self.target = target
        self.daemon = daemon

    def start(self):
        captured["thread_target_ran"] = True
        if self.target:
            self.target()


def fake_urlopen(url, timeout=None):
    captured.setdefault("probe_urls", []).append(url)
    return object()


def fake_create_window(**kwargs):
    captured["window"] = kwargs
    return object()


desktop.uvicorn.run = fake_run
desktop.threading.Thread = FakeThread
urllib.request.urlopen = fake_urlopen
desktop.webview.create_window = fake_create_window
desktop.webview.start = lambda *a, **k: captured.setdefault("webview_start", k)

desktop.start_server()
desktop.main()

window = captured.get("window", {})
print("@@PROBE@@" + json.dumps({
    "desktop_port": desktop.PORT,
    "host": desktop.HOST,
    "uvicorn": captured.get("uvicorn"),
    "probe_url": (captured.get("probe_urls") or [None])[0],
    "probe_count": len(captured.get("probe_urls") or []),
    "window_url": window.get("url"),
    "window_width": window.get("width"),
    "window_height": window.get("height"),
    "thread_target_ran": captured.get("thread_target_ran"),
    "webview_start": captured.get("webview_start"),
}))
'''


def _run_probe(tmp_path: Path, port: int, source: str | None = None) -> dict:
    env = os.environ.copy()
    env["BAZI_API_PORT"] = str(port)
    env["BAZI_DB_PATH"] = str(tmp_path / "probe.db")
    env.pop("PROBE_DESKTOP_PATH", None)
    mutant: Path | None = None
    if source is not None:
        # 副本必须放在仓库根：desktop_app 会 os.chdir(BASE_PATH)，而 api_server 以相对
        # 路径挂载 `static`——放到别处会在导入期就以「Directory 'static' does not exist」崩掉，
        # 那就成了一次假失败（失败原因不是端口）。
        mutant = ROOT / f"desktop_app_mutant_{os.getpid()}_{tmp_path.name}.py"
        mutant.write_text(source, encoding="utf-8")
        env["PROBE_DESKTOP_PATH"] = str(mutant)
    try:
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", "-c", PROBE],
            cwd=str(ROOT),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=300,
        )
    finally:
        if mutant is not None:
            mutant.unlink(missing_ok=True)
    assert proc.returncode == 0, f"探针退出码 {proc.returncode}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr[-4000:]}"
    marker = "@@PROBE@@"
    assert marker in proc.stdout, proc.stdout[-2000:]
    return json.loads(proc.stdout.split(marker, 1)[1].strip().splitlines()[0])


def _assert_port_flows(payload: dict, port: int) -> None:
    """一份实现是否真的把注入端口带到了监听、探测与窗口。"""
    assert payload["desktop_port"] == port, f"PORT 没用注入值：{payload['desktop_port']} != {port}"
    assert payload["uvicorn"]["port"] == port, f"uvicorn 监听端口错：{payload['uvicorn']}"
    assert payload["uvicorn"]["host"] == "127.0.0.1"
    assert payload["uvicorn"]["log_level"] == "warning"
    assert payload["thread_target_ran"] is True
    expected_url = f"http://127.0.0.1:{port}"
    assert payload["probe_url"] == expected_url + "/api/health", payload["probe_url"]
    assert payload["probe_count"] == 1, "健康探测应在第一次成功即停"
    assert payload["window_url"] == expected_url, payload["window_url"]
    assert payload["window_width"] == 1400 and payload["window_height"] == 900
    assert payload["webview_start"] == {"debug": False}


def test_injected_port_reaches_listen_probe_and_window(tmp_path):
    payload = _run_probe(tmp_path, INJECTED_PORT)
    _assert_port_flows(payload, INJECTED_PORT)


def test_two_different_ports_both_flow(tmp_path):
    for port in (INJECTED_PORT, INJECTED_PORT + 7):
        payload = _run_probe(tmp_path / str(port), port)
        _assert_port_flows(payload, port)


def test_hardcoded_port_copy_is_rejected(tmp_path):
    """判据：把 `PORT = API_PORT` 改成写死 `8000`，同一套断言必须失败。"""
    source = (ROOT / "desktop_app.py").read_text(encoding="utf-8")
    assert "PORT = API_PORT" in source
    mutant = source.replace("PORT = API_PORT", f"PORT = {DEFAULT_PORT}")
    assert f"PORT = {DEFAULT_PORT}" in mutant
    payload = _run_probe(tmp_path, INJECTED_PORT, mutant)
    assert payload["desktop_port"] == DEFAULT_PORT
    with pytest.raises(AssertionError):
        _assert_port_flows(payload, INJECTED_PORT)
