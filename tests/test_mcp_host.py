#!/usr/bin/env python3
"""R-28 回归：MCP SSE 只监听本机回环，非回环在启动前拒绝。

Codex e506 裁定（2026-11-23）选 a：仅接受明确的本机回环绑定，默认
127.0.0.1；非回环/通配/任意主机名在开始监听之前拒绝；localhost 归一为
数值回环；stdio 用法不变。这里既测归一化函数，也真的起一次服务确认
监听地址落在 127.0.0.1。
"""
import importlib.util
import os
import socket
import subprocess
import sys
import time

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)

spec = importlib.util.spec_from_file_location('mcp_server', os.path.join(REPO, 'mcp_server.py'))
mcp_server = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mcp_server)

PYTHON = sys.executable


def _free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def _decode(blob):
    for encoding in ('utf-8', 'gbk'):
        try:
            return blob.decode(encoding)
        except UnicodeDecodeError:
            continue
    return blob.decode('utf-8', errors='replace')


def _can_connect(port, host='127.0.0.1'):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def test_loopback_aliases_are_normalized():
    assert mcp_server.resolve_sse_host('127.0.0.1') == '127.0.0.1'
    assert mcp_server.resolve_sse_host('localhost') == '127.0.0.1'
    assert mcp_server.resolve_sse_host('  LOCALHOST  ') == '127.0.0.1'
    assert mcp_server.resolve_sse_host('127.0.0.7') == '127.0.0.7'
    assert mcp_server.resolve_sse_host('::1') == '::1'


@pytest.mark.parametrize('value', [
    '', '   ', '0.0.0.0', '::', '192.168.1.10', '10.0.0.1', 'example.com', 'bazi.local',
])
def test_non_loopback_hosts_are_rejected_before_listening(value):
    with pytest.raises(SystemExit) as excinfo:
        mcp_server.resolve_sse_host(value)
    assert '回环' in str(excinfo.value.code)


def test_loopback_config_actually_listens():
    """真的起一次服务：BAZI_MCP_HOST=127.0.0.1 时端口可连，且只绑回环。"""
    port = _free_port()
    env = dict(os.environ)
    env['BAZI_MCP_HOST'] = '127.0.0.1'
    env['PYTHONIOENCODING'] = 'cp936'
    proc = subprocess.Popen(
        [PYTHON, '-B', 'mcp_server.py', '--transport', 'sse', '--port', str(port)],
        cwd=REPO, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    try:
        deadline = time.time() + 90
        listening = False
        while time.time() < deadline:
            if proc.poll() is not None:
                break
            if _can_connect(port):
                listening = True
                break
            time.sleep(0.25)
        assert listening, _decode(proc.stdout.read() if proc.poll() is not None else b'')
        assert _can_connect(port, '127.0.0.1')
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=15)
        except subprocess.TimeoutExpired:
            proc.kill()


def test_non_loopback_config_refuses_to_start():
    port = _free_port()
    env = dict(os.environ)
    env['BAZI_MCP_HOST'] = '0.0.0.0'
    env['PYTHONIOENCODING'] = 'cp936'
    proc = subprocess.run(
        [PYTHON, '-B', 'mcp_server.py', '--transport', 'sse', '--port', str(port)],
        cwd=REPO, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120,
    )
    output = _decode(proc.stdout)
    assert proc.returncode != 0, output
    assert '不是本机回环地址' in output, output
    assert not _can_connect(port), '拒绝启动后不应留下监听端口'
