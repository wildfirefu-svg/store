"""verify_upgrade_r126_r128 的离线用例：安装器环境、失败清理、隔离目录拒绝覆盖。

真实覆盖升级要跑两个安装器与两次载荷启动（约 2 分钟、写入 GB 级文件），
不放进 pytest；这里只钉住那些在本机踩过坑的行为。
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'verify_upgrade_r126_r128.py'


def _load():
    spec = importlib.util.spec_from_file_location('verify_upgrade_r126_r128', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def mod():
    return _load()


def test_run_installer_passes_writable_temp(tmp_path, mod, monkeypatch):
    """本机 %TEMP% 不可写时 Inno 静默返回 1，所以必须显式覆盖 TEMP/TMP。"""
    captured = {}

    def fake_run(argv, **kwargs):
        captured['argv'] = argv
        captured['env'] = kwargs['env']
        return subprocess.CompletedProcess(argv, 0, b'', b'')

    monkeypatch.setattr(mod.subprocess, 'run', fake_run)
    target = tmp_path / 'install'
    temp = tmp_path / 'temp'
    setup = tmp_path / 'setup.exe'
    setup.write_bytes(b'MZ')
    facts = mod.run_installer(setup, target, temp)

    assert captured['env']['TEMP'] == str(temp)
    assert captured['env']['TMP'] == str(temp)
    assert any(part.startswith('/DIR=') for part in captured['argv'])
    assert facts['returncode'] == 0


def test_run_installer_records_nonzero(tmp_path, mod, monkeypatch):
    def fake_run(argv, **kwargs):
        return subprocess.CompletedProcess(argv, 1, b'', b'init failed')

    monkeypatch.setattr(mod.subprocess, 'run', fake_run)
    setup = tmp_path / 'setup.exe'
    setup.write_bytes(b'MZ')
    facts = mod.run_installer(setup, tmp_path / 'install', tmp_path / 'temp')

    assert facts['returncode'] == 1
    assert 'init failed' in facts['stderr_tail']


def test_free_port_is_bindable(mod):
    import socket

    port = mod.free_port()
    assert 1024 < port < 65536
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', port))


def test_enter_cleans_up_when_health_never_ok(tmp_path, mod, monkeypatch):
    """__enter__ 抛异常时 __exit__ 不会执行，必须自己清进程树。"""
    killed = []

    class FakeProc:
        pid = 4242
        returncode = None

        def poll(self):
            return None

    monkeypatch.setattr(mod.subprocess, 'Popen', lambda *a, **k: FakeProc())
    monkeypatch.setattr(mod, 'kill_tree', lambda pid: killed.append(pid))

    def boom(self):
        raise RuntimeError('app did not become healthy in 300s')

    monkeypatch.setattr(mod.App, '_await_health', boom)

    with pytest.raises(RuntimeError):
        with mod.App(tmp_path / 'XuanJiZi.exe', tmp_path / 'profile', tmp_path / 'temp'):
            pass
    assert killed == [4242]


def test_main_refuses_existing_workdir(tmp_path, mod, monkeypatch, capsys):
    workdir = tmp_path / 'busy'
    workdir.mkdir()
    monkeypatch.setattr(sys, 'argv', ['verify_upgrade_r126_r128.py', '--workdir', str(workdir)])

    assert mod.main() == 2
    assert str(workdir) in capsys.readouterr().out
