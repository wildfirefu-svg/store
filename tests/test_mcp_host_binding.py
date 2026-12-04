"""R-28 定向验证：MCP SSE 监听主机默认 loopback、显式可配、坏值拒绝、stdio 不受影响。

本机绑定验证在子进程里真起一次 SSE 服务，用 `netstat` 确认监听地址是 `127.0.0.1`，
不是 `0.0.0.0`（2026-11-17 裁定 §3）。
"""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PY = str(ROOT / ".venv/Scripts/python.exe") if (ROOT / ".venv/Scripts/python.exe").exists() else sys.executable


def _import_config(env_value: str | None) -> str:
    code = "import config; print(config.MCP_HOST)"
    env = {k: v for k, v in os.environ.items() if k != "BAZI_MCP_HOST"}
    if env_value is not None:
        env["BAZI_MCP_HOST"] = env_value
    out = subprocess.run([PY, "-c", code], cwd=ROOT, capture_output=True, text=True, env=env, timeout=60)
    assert out.returncode == 0, out.stderr
    return out.stdout.strip()


def test_default_is_loopback():
    assert _import_config(None) == "127.0.0.1"


def test_explicit_host_is_honoured():
    assert _import_config("192.168.1.10") == "192.168.1.10"


def test_blank_host_stays_empty_for_startup_rejection():
    # 显式设为空串不能被静默当成未设置——启动时必须拒绝
    assert _import_config("") == ""


def _run_sse(port: int, host_env: str | None) -> subprocess.Popen:
    env = {k: v for k, v in os.environ.items() if k != "BAZI_MCP_HOST"}
    if host_env is not None:
        env["BAZI_MCP_HOST"] = host_env
    # 子进程的中文拒绝信息必须按固定编码输出，否则父进程按默认编码读会 UnicodeDecodeError
    # （本机控制台是 GBK，子进程默认写 GBK，而断言按 utf-8 解码 → 读到 None 造成假失败）。
    env["PYTHONIOENCODING"] = "utf-8"
    return subprocess.Popen(
        [PY, "mcp_server.py", "--transport", "sse", "--port", str(port)],
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _listening_address(port: int) -> str | None:
    out = subprocess.run(["netstat", "-an"], capture_output=True, text=True, timeout=60)
    for line in out.stdout.splitlines():
        if f":{port}" in line and "LISTEN" in line.upper():
            return line.split()[1]
    return None


@pytest.mark.parametrize("host_env,expected", [(None, "127.0.0.1"), ("127.0.0.1", "127.0.0.1")])
def test_sse_binds_loopback_by_default(host_env, expected):
    port = _free_port()
    proc = _run_sse(port, host_env)
    try:
        addr = None
        for _ in range(40):
            time.sleep(0.25)
            addr = _listening_address(port)
            if addr:
                break
        assert addr, "SSE 服务没有进入 LISTEN 状态"
        assert addr.startswith(expected), f"监听地址是 {addr}，期望 {expected}"
    finally:
        proc.kill()
        proc.wait(timeout=30)


def test_freed_port_released_after_kill():
    port = _free_port()
    proc = _run_sse(port, None)
    try:
        for _ in range(40):
            time.sleep(0.25)
            if _listening_address(port):
                break
    finally:
        proc.kill()
        proc.wait(timeout=30)
    time.sleep(0.5)
    assert _listening_address(port) is None


def test_blank_host_refused_at_startup():
    proc = _run_sse(_free_port(), "")
    out, _ = proc.communicate(timeout=120)
    assert proc.returncode != 0
    assert "BAZI_MCP_HOST 为空" in out


def test_invalid_host_refused_at_startup():
    proc = _run_sse(_free_port(), "not a host")
    out, _ = proc.communicate(timeout=120)
    assert proc.returncode != 0
    assert "BAZI_MCP_HOST 非法" in out


def test_stdio_transport_unaffected():
    """stdio 路径不碰 host：关掉 stdin 应正常结束，不报 host 相关错误。"""
    env = {k: v for k, v in os.environ.items() if k != "BAZI_MCP_HOST"}
    env["BAZI_MCP_HOST"] = "not a host"  # stdio 不该因此失败
    proc = subprocess.run(
        [PY, "mcp_server.py"], cwd=ROOT, input="", capture_output=True, text=True, env=env, timeout=120
    )
    assert "BAZI_MCP_HOST" not in (proc.stdout + proc.stderr)
