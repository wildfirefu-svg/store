#!/usr/bin/env python3
"""D05/D08 用户数据目录：默认库位置、打包资源释放与旧库一致性迁移。"""
import json
import os
import sqlite3
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import data_store
import user_data


def _windows_only():
    if os.name != 'nt':
        pytest.skip('用户库默认路径仅 Windows 生效')


def test_user_data_dir_uses_localappdata(tmp_path, monkeypatch):
    _windows_only()
    monkeypatch.setenv('LOCALAPPDATA', str(tmp_path))
    assert user_data.user_data_dir() == str(tmp_path / 'XuanJiZi')


def test_default_db_path_is_user_library(tmp_path, monkeypatch):
    _windows_only()
    monkeypatch.setenv('LOCALAPPDATA', str(tmp_path))
    assert user_data.default_db_path() == str(tmp_path / 'XuanJiZi' / 'bazi_data.db')


def test_app_temp_and_mpl_cache_live_in_user_dir(tmp_path, monkeypatch):
    _windows_only()
    monkeypatch.setenv('LOCALAPPDATA', str(tmp_path))
    assert user_data.app_temp_dir() == str(tmp_path / 'XuanJiZi' / 'tmp')
    assert os.path.isdir(user_data.app_temp_dir())
    assert user_data.mpl_config_dir() == str(tmp_path / 'XuanJiZi' / 'mpl-cache')
    assert os.path.isdir(user_data.mpl_config_dir())


def test_data_store_respects_explicit_env(tmp_path):
    db = tmp_path / 'explicit.db'
    env = os.environ.copy()
    env['BAZI_DB_PATH'] = str(db)
    out = subprocess.run(
        [sys.executable, '-c', 'import data_store; print(data_store.DB_PATH)'],
        cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        env=env, capture_output=True, text=True, check=True,
    ).stdout.strip()
    assert out == str(db)


def test_data_store_default_falls_back_to_user_library(tmp_path):
    _windows_only()
    env = os.environ.copy()
    env.pop('BAZI_DB_PATH', None)
    env['LOCALAPPDATA'] = str(tmp_path)
    out = subprocess.run(
        [sys.executable, '-c', 'import data_store; print(data_store.DB_PATH)'],
        cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        env=env, capture_output=True, text=True, check=True,
    ).stdout.strip()
    assert out == str(tmp_path / 'XuanJiZi' / 'bazi_data.db')


def test_get_conn_creates_missing_parent(tmp_path, monkeypatch):
    db = tmp_path / 'nested' / 'deep' / 'bazi_data.db'
    monkeypatch.setattr(data_store, 'DB_PATH', str(db))
    data_store.init_db()
    assert db.is_file()


def _make_meipass(root):
    (root / 'templates').mkdir(parents=True)
    (root / 'templates' / 'index.html').write_text('template', encoding='utf-8')
    (root / 'static').mkdir()
    (root / 'static' / 'app.js').write_text('js', encoding='utf-8')
    exe = root / 'fake_app.exe'
    exe.write_bytes(b'x' * 8)
    return exe


def test_bundle_resource_dir_extracts_to_user_dir(tmp_path):
    meipass = tmp_path / 'meipass'
    meipass.mkdir()
    exe = _make_meipass(meipass)
    target = user_data.bundle_resource_dir(str(meipass), str(exe), str(tmp_path / 'user'))
    assert (tmp_path / 'user' / 'resources').is_dir()
    assert os.access(os.path.join(target, 'templates', 'index.html'), os.R_OK)
    assert os.path.isfile(os.path.join(target, '.complete'))
    # 幂等：再次调用返回同一目录且不重新复制
    assert user_data.bundle_resource_dir(str(meipass), str(exe), str(tmp_path / 'user')) == target


def test_bundle_resource_dir_recovers_interrupted_extract(tmp_path):
    meipass = tmp_path / 'meipass'
    meipass.mkdir()
    exe = _make_meipass(meipass)
    root = str(tmp_path / 'user')
    target = user_data.bundle_resource_dir(str(meipass), str(exe), root)
    os.unlink(os.path.join(target, '.complete'))
    with open(os.path.join(target, 'junk.bin'), 'w', encoding='utf-8') as fh:
        fh.write('junk')
    rebuilt = user_data.bundle_resource_dir(str(meipass), str(exe), root)
    assert rebuilt == target
    assert not os.path.exists(os.path.join(rebuilt, 'junk.bin'))
    assert os.path.isfile(os.path.join(rebuilt, '.complete'))


def _make_db(path, value):
    conn = sqlite3.connect(path)
    try:
        conn.execute('CREATE TABLE t (v TEXT)')
        conn.execute('INSERT INTO t (v) VALUES (?)', (value,))
        conn.commit()
    finally:
        conn.close()


def _read_value(path):
    conn = sqlite3.connect(path)
    try:
        return conn.execute('SELECT v FROM t').fetchone()[0]
    finally:
        conn.close()


def test_migrate_legacy_db_copies_and_keeps_source(tmp_path):
    legacy = tmp_path / 'legacy.db'
    target = tmp_path / 'user' / 'bazi_data.db'
    _make_db(legacy, 'old')
    assert user_data.migrate_legacy_db(str(legacy), str(target)) == str(target)
    assert _read_value(target) == 'old'
    assert legacy.is_file(), '迁移不得删除源库'


def test_migrate_legacy_db_does_not_overwrite_target(tmp_path):
    legacy = tmp_path / 'legacy.db'
    target = tmp_path / 'bazi_data.db'
    _make_db(legacy, 'old')
    _make_db(target, 'new')
    assert user_data.migrate_legacy_db(str(legacy), str(target)) is None
    assert _read_value(target) == 'new'


def test_migrate_legacy_default_db_skips_when_env_override(tmp_path, monkeypatch):
    legacy = tmp_path / 'legacy.db'
    _make_db(legacy, 'old')
    monkeypatch.setenv('BAZI_DB_PATH', str(tmp_path / 'explicit.db'))
    assert data_store.migrate_legacy_default_db(
        legacy_path=str(legacy), target_path=str(tmp_path / 'target.db')) is None


def test_migrate_legacy_default_db_checks_exe_dir_when_frozen(tmp_path, monkeypatch):
    exe_dir = tmp_path / 'app'
    exe_dir.mkdir()
    _make_db(exe_dir / 'bazi_data.db', 'from_exe')
    target = tmp_path / 'user' / 'bazi_data.db'
    monkeypatch.delenv('BAZI_DB_PATH', raising=False)
    monkeypatch.setattr(data_store.sys, 'frozen', True, raising=False)
    monkeypatch.setattr(data_store.sys, 'executable', str(exe_dir / 'XuanJiZi.exe'))
    monkeypatch.setattr(data_store, '_default_db_path', lambda: str(target))
    assert data_store.migrate_legacy_default_db() == str(target)
    assert _read_value(target) == 'from_exe'
