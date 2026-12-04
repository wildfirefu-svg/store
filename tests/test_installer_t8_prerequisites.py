"""T8 前置（一次候选构建的边界）零费用验证。

覆盖 `2026-11-03-codex-r193-adjudication.md` §1 T8 的四项本地前置：
1) 载荷新鲜度守卫（R-16：载荷早于运行时源码即拒绝）；
2) 单次构建边界（同名 setup 已存在须 `--allow-rebuild`）；
3) 双变体命令（default + noreg 两个不同产物名与清单名）；
4) 真实安装驱动的前置校验（sha 与 manifest 一致、变体注册表期望）。
不调用 iscc、不执行真实安装/卸载、零外呼。
"""
from __future__ import annotations

import importlib.util
import json
import os
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope='module')
def build_installer():
    return _load('build_installer_t8', 'installer/build_installer.py')


@pytest.fixture(scope='module')
def install_driver():
    return _load('install_driver_t8', 'installer/install_driver.py')


def test_variant_names_are_distinct_and_legacy_default_kept(build_installer):
    out = Path('dist/installer')
    default = build_installer.setup_path(out, '0.1.0', '20261103', True, True)
    noreg = build_installer.setup_path(out, '0.1.0', '20261103', False, True)
    nocomp = build_installer.setup_path(out, '0.1.0', '20261103', True, False)
    assert default.name == 'XuanJiZi-Setup-0.1.0-20261103.exe'
    assert noreg.name == 'XuanJiZi-Setup-0.1.0-20261103-noreg.exe'
    assert nocomp.name == 'XuanJiZi-Setup-0.1.0-20261103-nocomp.exe'
    assert len({default, noreg, nocomp}) == 3

    # 裁定 r135 §3.4：候选 manifest 带 build-id，旧 manifest.json 不被覆盖
    assert build_installer.manifest_path(out, '20261117r128', True, True).name == \
        'manifest-20261117r128.json'
    assert build_installer.manifest_path(out, '20261117r128', False, True).name == \
        'manifest-20261117r128-noreg.json'
    assert build_installer.manifest_path(out, '20261117r128', True, False).name == \
        'manifest-20261117r128-nocomp.json'


def test_rebuild_boundary_requires_explicit_flag(build_installer, tmp_path):
    target = tmp_path / 'setup.exe'
    assert build_installer.check_rebuild_allowed(target, False) is None  # 不存在→允许
    target.write_bytes(b'x')
    blocked = build_installer.check_rebuild_allowed(target, False)
    assert blocked and '--allow-rebuild' in blocked
    assert build_installer.check_rebuild_allowed(target, True) is None


def test_payload_freshness_rejects_stale_payload(build_installer, tmp_path):
    exe = tmp_path / 'XuanJiZi.exe'
    exe.write_bytes(b'payload')
    old = time.time() - 3600
    os.utime(exe, (old, old))
    (tmp_path / 'api_server.py').write_text('# changed\n', encoding='utf-8')

    problems = build_installer.check_payload_freshness(exe, tmp_path)
    assert problems and 'R-16' in problems[0]
    assert 'api_server.py' in problems[0]

    # 载荷比源码新 → 不存在新鲜度问题
    newer = time.time() + 60
    os.utime(exe, (newer, newer))
    assert build_installer.check_payload_freshness(exe, tmp_path) == []

    # 载荷缺失也拒绝
    missing = build_installer.check_payload_freshness(tmp_path / 'nope.exe', tmp_path)
    assert missing and '载荷缺失' in missing[0]


def test_newest_source_picks_latest_file(build_installer, tmp_path):
    for name, age in (('api_server.py', 300), ('data_store.py', 10)):
        path = tmp_path / name
        path.write_text('# x\n', encoding='utf-8')
        os.utime(path, (time.time() - age, time.time() - age))
    mtime, name = build_installer.newest_source(tmp_path)
    assert name == 'data_store.py' and mtime > 0

    empty = tmp_path / 'empty'
    empty.mkdir()
    assert build_installer.newest_source(empty) == (0.0, '')


def test_main_fails_closed_on_stale_payload_without_iscc(build_installer, tmp_path, monkeypatch, capsys):
    dist_app = tmp_path / 'dist' / 'XuanJiZi'
    dist_app.mkdir(parents=True)
    exe = dist_app / 'XuanJiZi.exe'
    exe.write_bytes(b'payload')
    old = time.time() - 3600
    os.utime(exe, (old, old))
    src_root = tmp_path / 'src'
    src_root.mkdir()
    (src_root / 'api_server.py').write_text('# newer\n', encoding='utf-8')

    monkeypatch.setattr(build_installer, 'DIST_APP', dist_app)
    monkeypatch.setattr(build_installer, 'STAGE_ROOT', tmp_path / 'stage')
    monkeypatch.setattr(build_installer, 'OUT_DIR', tmp_path / 'out')
    monkeypatch.setattr(build_installer, 'ROOT', src_root)

    rc = build_installer.main(['--version', '9.9.9', '--build-id', 'test'])
    err = capsys.readouterr().err
    assert rc == 3
    assert 'R-16' in err and 'api_server.py' in err


def _write_fake_install(install_driver, tmp_path, *, regkey: bool, sha_mismatch: bool = False):
    out = tmp_path / 'installer'
    out.mkdir()
    setup = out / f'XuanJiZi-Setup-0.1.0-20261103{"" if regkey else "-noreg"}.exe'
    setup.write_bytes(b'setup-bytes')
    manifest_name = 'manifest.json' if regkey else 'manifest-noreg.json'
    sha = install_driver._sha256(setup)
    (out / manifest_name).write_text(json.dumps({
        'setup': f'dist/installer/{setup.name}',
        'setup_sha256': 'deadbeef' if sha_mismatch else sha,
        'app_exe_sha256': 'a' * 64,
        'uninstall_regkey': regkey,
    }), encoding='utf-8')
    install_driver.OUT_DIR = out
    install_driver.INSTALL_DIR = tmp_path / 'Programs' / 'XuanJiZi'
    install_driver.DEFAULT_INSTALL_DIR = install_driver.INSTALL_DIR
    install_driver.LOG_DIR = tmp_path / 'logs'
    return setup


def test_install_driver_dry_run_accepts_matching_manifest(install_driver, tmp_path, monkeypatch, capsys):
    setup = _write_fake_install(install_driver, tmp_path, regkey=False)
    assert install_driver.main(['--dry-run', '--setup', str(setup)]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload['ok'] is True and payload['dry_run'] is True
    assert payload['expected_uninstall_regkey'] is False
    assert payload['setup_sha256'] == payload['manifest_sha256']


def test_install_driver_dry_run_rejects_sha_mismatch(install_driver, tmp_path, capsys):
    setup = _write_fake_install(install_driver, tmp_path, regkey=True, sha_mismatch=True)
    assert install_driver.main(['--dry-run', '--setup', str(setup)]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload['ok'] is False
    assert 'sha 与 manifest 不一致' in payload['error']


def test_install_driver_rejects_missing_setup(install_driver, tmp_path, capsys):
    install_driver.OUT_DIR = tmp_path / 'none'
    assert install_driver.main(['--dry-run']) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload['ok'] is False and '未找到安装包' in payload['error']


def test_driver_env_falls_back_when_temp_unwritable(install_driver, tmp_path, monkeypatch):
    blocker = tmp_path / 'not-a-dir'
    blocker.write_text('x', encoding='utf-8')
    bad = blocker / 'child'
    monkeypatch.setenv('TMPDIR', str(bad))
    monkeypatch.delenv('TEMP', raising=False)
    monkeypatch.delenv('TMP', raising=False)
    env = install_driver.driver_env()
    fallback = install_driver.ROOT / '.tmp' / 'installer_tmp'
    assert env['TMP'] == str(fallback)
    assert env['TEMP'] == str(fallback) and env['TMPDIR'] == str(fallback)
    assert fallback.is_dir()


def test_driver_env_keeps_writable_temp(install_driver, tmp_path, monkeypatch):
    monkeypatch.setenv('TMPDIR', str(tmp_path))
    monkeypatch.delenv('TEMP', raising=False)
    monkeypatch.delenv('TMP', raising=False)
    env = install_driver.driver_env()
    assert 'TMP' not in env and 'TEMP' not in env
    assert env['TMPDIR'] == str(tmp_path)

