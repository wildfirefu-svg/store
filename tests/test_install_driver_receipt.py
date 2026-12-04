#!/usr/bin/env python3
"""安装驱动回执测试（TASK: e346）：每次调用都留结构化回执，失败也留。

对应 `2026-11-05-codex-e330-e331-adjudication.md` §2：安装执行链的退出码来源、目标目录、
setup 身份、Inno 日志路径必须能从驱动本身的产物里读到，而不是靠事后抄控制台。
真实安装不在这里执行：安装器进程被假实现替换，只验证回执契约。
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'installer' / 'install_driver.py'


def _load():
    spec = importlib.util.spec_from_file_location('install_driver_receipt', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _fake_install(module, tmp_path, *, regkey: bool = False, exe_sha: str | None = None):
    out = tmp_path / 'installer'
    out.mkdir(parents=True, exist_ok=True)
    setup = out / 'XuanJiZi-Setup-0.1.0-20261105r126-noreg.exe'
    setup.write_bytes(b'setup-bytes')
    sha = module._sha256(setup)
    install_dir = tmp_path / 'install_target'
    install_dir.mkdir()
    (install_dir / 'XuanJiZi.exe').write_bytes(b'payload-bytes')
    (install_dir / 'unins000.exe').write_bytes(b'uninstaller')
    (install_dir / 'sub').mkdir()
    (install_dir / 'sub' / 'dll.bin').write_bytes(b'dll')
    payload_sha = module._sha256(install_dir / 'XuanJiZi.exe')
    (out / ('manifest.json' if regkey else 'manifest-noreg.json')).write_text(json.dumps({
        'setup': f'dist/installer/{setup.name}',
        'setup_sha256': sha,
        'app_exe_sha256': exe_sha or payload_sha,
        'uninstall_regkey': regkey,
    }), encoding='utf-8')
    module.OUT_DIR = out
    module.INSTALL_DIR = install_dir
    module.DEFAULT_INSTALL_DIR = install_dir
    module.LOG_DIR = tmp_path / 'logs'
    return setup, install_dir


def _patch_processes(module, monkeypatch, *, install_rc: int, uninstall_rc: int = 0):
    calls: list[list[str]] = []

    def fake_run_installer(setup, *, extra_args, timeout=300):
        calls.append(['install', str(setup), *extra_args])
        return subprocess.CompletedProcess(args=[str(setup)], returncode=install_rc, stdout='', stderr='')

    def fake_run(cmd, *args, **kwargs):
        calls.append(['uninstall' if 'unins000.exe' in str(cmd[0]) else 'other', *map(str, cmd)])
        if 'unins000.exe' in str(cmd[0]):
            target = module.INSTALL_DIR
            for child in sorted(target.rglob('*'), reverse=True):
                child.unlink() if child.is_file() else child.rmdir()
            target.rmdir()
        return subprocess.CompletedProcess(args=cmd, returncode=uninstall_rc, stdout='', stderr='')

    monkeypatch.setattr(module, 'run_installer', fake_run_installer)
    monkeypatch.setattr(module.subprocess, 'run', fake_run)
    monkeypatch.setattr(module, 'uninstall_key_present', lambda: (False, []))
    return calls


def test_success_writes_receipt_with_measured_facts(tmp_path, monkeypatch, capsys):
    module = _load()
    setup, install_dir = _fake_install(module, tmp_path)
    expected_exe_sha = module._sha256(install_dir / 'XuanJiZi.exe')
    calls = _patch_processes(module, monkeypatch, install_rc=0)

    assert module.main(['--setup', str(setup)]) == 0
    payload = json.loads(capsys.readouterr().out)

    receipt = Path(payload['receipt'])
    assert receipt.is_file() and receipt.parent == tmp_path / 'logs'
    on_disk = json.loads(receipt.read_text(encoding='utf-8'))
    assert on_disk == payload
    assert on_disk['result'] == 'ok' and on_disk['ok'] is True
    assert on_disk['setup_sha256'] == module._sha256(setup)
    assert on_disk['install_exit'] == 0 and on_disk['install_exit_source'] == 'subprocess.returncode'
    assert on_disk['install_dir'] == str(install_dir)
    assert on_disk['install_dir_source'] == '%LOCALAPPDATA%/Programs/XuanJiZi'
    assert on_disk['post_install_exe_sha256'] == expected_exe_sha
    assert on_disk['install_file_count'] == 3
    assert on_disk['uninstall_exit'] == 0
    assert on_disk['duration_s'] is not None and on_disk['started_at'] <= on_disk['finished_at']
    assert on_disk['installer_log'].endswith('.log')
    assert any(c[0] == 'install' and any(a.startswith('/DIR=') for a in c) for c in calls)


def test_install_failure_still_writes_receipt(tmp_path, monkeypatch, capsys):
    module = _load()
    setup, _ = _fake_install(module, tmp_path)
    _patch_processes(module, monkeypatch, install_rc=4)

    assert module.main(['--setup', str(setup)]) == 1
    payload = json.loads(capsys.readouterr().out)

    on_disk = json.loads(Path(payload['receipt']).read_text(encoding='utf-8'))
    assert on_disk['result'] == 'failed' and on_disk['ok'] is False
    assert on_disk['install_exit'] == 4
    assert '安装退出码 4' in on_disk['error']
    assert [s['step'] for s in on_disk['steps']] == ['preflight', 'abort']
    assert on_disk['install_file_count'] if 'install_file_count' in on_disk else True


def test_explicit_install_dir_is_recorded(tmp_path, monkeypatch, capsys):
    module = _load()
    setup, install_dir = _fake_install(module, tmp_path)
    _patch_processes(module, monkeypatch, install_rc=0)
    target = tmp_path / 'explicit_target'
    target.mkdir()
    (target / 'XuanJiZi.exe').write_bytes(b'payload-bytes')
    (target / 'unins000.exe').write_bytes(b'uninstaller')
    expected_exe_sha = module._sha256(target / 'XuanJiZi.exe')

    assert module.main(['--setup', str(setup), '--install-dir', str(target)]) == 0
    payload = json.loads(capsys.readouterr().out)
    on_disk = json.loads(Path(payload['receipt']).read_text(encoding='utf-8'))

    assert on_disk['install_dir'] == str(target)
    assert on_disk['install_dir_source'] == 'cli --install-dir'
    assert on_disk['post_install_exe_sha256'] == expected_exe_sha


def test_explicit_install_dir_verifies_that_dir_not_module_default(tmp_path, monkeypatch, capsys):
    """--install-dir 必须校验实际目标目录；读模块级 INSTALL_DIR 会误判（e347 回归）。"""
    module = _load()
    setup, default_dir = _fake_install(module, tmp_path)
    module.INSTALL_DIR = tmp_path / 'empty_default'  # 默认目录不存在，作为诱饵
    _patch_processes(module, monkeypatch, install_rc=0)
    target = tmp_path / 'explicit_target'
    target.mkdir()
    (target / 'XuanJiZi.exe').write_bytes(b'payload-bytes')
    (target / 'unins000.exe').write_bytes(b'uninstaller')
    expected_exe_sha = module._sha256(target / 'XuanJiZi.exe')

    assert module.main(['--setup', str(setup), '--install-dir', str(target)]) == 0
    payload = json.loads(capsys.readouterr().out)

    assert payload['install_dir'] == str(target)
    assert payload['post_install_exe_sha256'] == expected_exe_sha
    assert payload['install_file_count'] == 2
    assert payload['install_problems'] == []
    assert payload['uninstall_problems'] == []


def test_log_dir_with_spaces_skips_log_flag_but_says_so(tmp_path, monkeypatch, capsys):
    module = _load()
    setup, _ = _fake_install(module, tmp_path)
    calls = _patch_processes(module, monkeypatch, install_rc=0)
    spaced = tmp_path / 'logs with space'

    assert module.main(['--setup', str(setup), '--log-dir', str(spaced)]) == 0
    payload = json.loads(capsys.readouterr().out)

    assert payload['installer_log'] is None
    assert '/LOG' in payload['installer_log_note']
    assert not any(a.startswith('/LOG=') for c in calls for a in c)
    assert Path(payload['receipt']).parent == spaced


def test_sha_mismatch_refused_before_running_installer(tmp_path, monkeypatch, capsys):
    module = _load()
    setup, _ = _fake_install(module, tmp_path, exe_sha=None)
    manifest = module.OUT_DIR / 'manifest-noreg.json'
    data = json.loads(manifest.read_text(encoding='utf-8'))
    data['setup_sha256'] = 'deadbeef'
    manifest.write_text(json.dumps(data), encoding='utf-8')
    calls = _patch_processes(module, monkeypatch, install_rc=0)

    assert module.main(['--setup', str(setup)]) == 1
    payload = json.loads(capsys.readouterr().out)

    assert calls == []
    assert payload['result'] == 'failed'
    assert 'sha 与 manifest 不一致' in payload['error']
    assert Path(payload['receipt']).is_file()
