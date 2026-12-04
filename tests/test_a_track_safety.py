# -*- coding: utf-8 -*-
"""r81 §5③ 交付安全化：a_track_verification 输出必须限于经验证新建的专用 base 目录。

红测试（Round 84）：
- prepare_base：拒绝已存在目录（不得 rmtree 既有路径）；新建并返回绝对路径。
- resolve_out：拒绝 base 外的输出路径；base 内路径放行。
- run_guarded_cleanup：清理动作只允许作用于 base 内部路径。
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

_SPEC = importlib.util.spec_from_file_location(
    'a_track_verification',
    Path(__file__).resolve().parents[1] / 'installer' / 'a_track_verification.py')
atv = importlib.util.module_from_spec(_SPEC)
sys.modules.setdefault('a_track_verification', atv)
_SPEC.loader.exec_module(atv)


def test_prepare_base_refuses_existing_directory(tmp_path: Path) -> None:
    existing = tmp_path / 'exists'
    existing.mkdir()
    (existing / 'precious.txt').write_text('do-not-touch', encoding='utf-8')
    with pytest.raises(atv.SafetyError):
        atv.prepare_base(str(existing))
    # 原目录内容原封不动
    assert (existing / 'precious.txt').read_text(encoding='utf-8') == 'do-not-touch'


def test_prepare_base_creates_and_returns_abs_path(tmp_path: Path) -> None:
    target = tmp_path / 'fresh' / 'base'
    got = atv.prepare_base(str(target))
    assert os.path.isabs(got)
    assert Path(got).is_dir()


# ---- r85 §4：任何已存在路径一律拒绝（marker 不构成放行依据）----

def test_prepare_base_rejects_existing_even_with_marker(tmp_path: Path) -> None:
    existing = tmp_path / 'reused'
    existing.mkdir()
    (existing / '.a_track_base').write_text('created by installer/a_track_verification.py\n',
                                            encoding='utf-8')
    (existing / 'stale.json').write_text('stale', encoding='utf-8')
    with pytest.raises(atv.SafetyError):
        atv.prepare_base(str(existing))
    # 未触既有内容
    assert (existing / 'stale.json').read_text(encoding='utf-8') == 'stale'


# ---- r85 §4：重解析点（junction/symlink）拒绝 ----

def _make_junction(link: Path, target: Path) -> bool:
    import subprocess
    r = subprocess.run(['cmd', '/c', 'mklink', '/J', str(link), str(target)],
                       capture_output=True, text=True)
    return r.returncode == 0 and link.exists()


def test_prepare_base_rejects_junction(tmp_path: Path) -> None:
    real = tmp_path / 'real_target'
    real.mkdir()
    link = tmp_path / 'junction_base'
    if not _make_junction(link, real):
        pytest.skip('mklink /J unavailable in this environment')
    with pytest.raises(atv.SafetyError):
        atv.prepare_base(str(link))


def test_resolve_out_rejects_junction_escape(tmp_path: Path) -> None:
    base = Path(atv.prepare_base(str(tmp_path / 'b')))
    outside = tmp_path / 'outside_real'
    outside.mkdir()
    link = base / 'jump'
    if not _make_junction(link, outside):
        pytest.skip('mklink /J unavailable in this environment')
    # abspath 在 base 内，但 realpath 经 junction 逃逸到 base 外 → 拒绝
    with pytest.raises(atv.SafetyError):
        atv.resolve_out(str(base / 'jump' / 'out.json'), str(base))


# ---- r85 §4：主入口在任何副作用之前完成全部校验；进程管理仅限本次运行进程树 ----

_ARGV_TMPL = [
    '--new-installer', '{new}',
    '--old-installer', '{old}',
    '--dist-payload-sha', '{sha}',
    '--base', '{base}',
    '--out', '{out}',
]


def _fake_installers(tmp_path: Path) -> tuple[Path, Path, str]:
    content = b'NEW-EXE-PAYLOAD' * 512
    new = tmp_path / 'new-setup.exe'
    new.write_bytes(content)
    old = tmp_path / 'old-setup.exe'
    old.write_bytes(b'OLD-EXE-PAYLOAD' * 512)
    import hashlib
    return new, old, hashlib.sha256(content).hexdigest()


def _forbid(monkeypatch, name: str):
    calls: list = []

    def boom(*a, **k):
        calls.append((a, k))
        raise AssertionError(f'{name} must not be called in this scenario')
    monkeypatch.setattr(atv.es, name, boom)
    return calls


def test_main_refuses_existing_base_before_any_side_effect(tmp_path, monkeypatch, capsys):
    existing = tmp_path / 'exists'
    existing.mkdir()
    (existing / 'precious.txt').write_text('keep', encoding='utf-8')
    new, old, sha = _fake_installers(tmp_path)
    cleanup_calls = []
    monkeypatch.setattr(atv.es, 'cleanup_app_processes',
                        lambda: cleanup_calls.append(1) or [])
    install_calls = _forbid(monkeypatch, 'run_installer')
    argv = [a.format(new=new, old=old, sha=sha, base=str(existing),
                     out=str(tmp_path / 'out.json')) for a in _ARGV_TMPL]
    rc = atv.main(argv)
    assert rc == 2
    assert install_calls == []          # 拒绝发生在任何安装动作之前
    assert cleanup_calls == []          # r85 探针反例：拒绝前不得清理
    assert (existing / 'precious.txt').read_text(encoding='utf-8') == 'keep'
    assert 'CONFIG ERROR' in capsys.readouterr().out


def test_main_validates_out_before_base_creation(tmp_path, monkeypatch, capsys):
    new, old, sha = _fake_installers(tmp_path)
    base = tmp_path / 'fresh_base'
    install_calls = _forbid(monkeypatch, 'run_installer')
    argv = [a.format(new=new, old=old, sha=sha, base=str(base),
                     out=str(tmp_path / 'outside.json')) for a in _ARGV_TMPL]
    rc = atv.main(argv)
    assert rc == 2
    assert install_calls == []
    assert not base.exists()            # base 尚未创建（验证先于副作用）
    assert 'CONFIG ERROR' in capsys.readouterr().out


def test_main_rejects_missing_installer_before_side_effects(tmp_path, monkeypatch, capsys):
    _new, old, _sha = _fake_installers(tmp_path)
    base = tmp_path / 'fresh_base'
    cleanup_calls = []
    monkeypatch.setattr(atv.es, 'cleanup_app_processes',
                        lambda: cleanup_calls.append(1) or [])
    argv = [a.format(new=str(tmp_path / 'missing.exe'), old=old, sha='0' * 64,
                     base=str(base), out=str(base / 'out.json')) for a in _ARGV_TMPL]
    rc = atv.main(argv)
    assert rc == 2
    assert cleanup_calls == []
    assert not base.exists()
    assert 'CONFIG ERROR' in capsys.readouterr().out


def test_main_rejects_malformed_dist_payload_sha(tmp_path, monkeypatch, capsys):
    new, old, _sha = _fake_installers(tmp_path)
    base = tmp_path / 'fresh_base'
    _forbid(monkeypatch, 'run_installer')
    argv = [a.format(new=new, old=old, sha='deadbeef', base=str(base),
                     out=str(base / 'out.json')) for a in _ARGV_TMPL]
    rc = atv.main(argv)
    assert rc == 2
    assert not base.exists()


def test_main_happy_path_owned_tree_only(tmp_path, monkeypatch, capsys):
    """全 stub 主流程：验证清理仅限本次运行进程树（无镜像名全局扫）。"""
    new, old, sha = _fake_installers(tmp_path)
    base = tmp_path / 'b'
    cleanup_calls = []
    monkeypatch.setattr(atv.es, 'cleanup_app_processes',
                        lambda: cleanup_calls.append(1) or [])
    stop_app_calls = _forbid(monkeypatch, 'stop_app')  # 不得用全局扫版 stop_app

    class FakeProc:
        pid = 4242

        def poll(self):
            return None

        def wait(self, timeout=None):
            return 0

    monkeypatch.setattr(atv.es, 'kill_tree', lambda pid: None)
    counter = {'n': 0}

    def fake_run_installer(exe, target, log):
        Path(target).mkdir(parents=True, exist_ok=True)
        payload = b'NEW-EXE-PAYLOAD' * 512 if 'new-setup' in str(exe) \
            else b'OLD-EXE-PAYLOAD' * 512
        (Path(target) / atv.APP_EXE).write_bytes(payload)
        Path(log).parent.mkdir(parents=True, exist_ok=True)
        Path(log).write_text('stub install', encoding='utf-8')
        return 0

    monkeypatch.setattr(atv.es, 'run_installer', fake_run_installer)
    monkeypatch.setattr(atv.es, 'launch_app',
                        lambda app_dir, lad, port: FakeProc())
    monkeypatch.setattr(atv.es, 'wait_health', lambda port, timeout=60: {'status': 'ok'})
    monkeypatch.setattr(atv.es, 'run_uninstaller', lambda target, log: 0)
    monkeypatch.setattr(atv.es, 'wait_dir_removed', lambda path, timeout=60: True)
    monkeypatch.setattr(atv.es, 'dir_cleared', lambda path: True)
    monkeypatch.setattr(atv.es, 'list_files', lambda path: [])
    chart_n = {'n': 0}

    def fake_create_chart(port, birth, known):
        chart_n['n'] += 1
        return f'chart-{chart_n["n"]}', None

    monkeypatch.setattr(atv.rb, 'create_chart', fake_create_chart)
    monkeypatch.setattr(atv.rb, 'chart_read_ok', lambda port, cid: True)
    monkeypatch.setattr(atv.rb, 'resource_dirs', lambda lad: [])

    def fake_user_db(lad):
        p = Path(lad)
        p.mkdir(parents=True, exist_ok=True)
        db = p / 'bazi.db'
        if not db.exists():
            db.write_bytes(b'sqlite-stub')
        return str(db)

    monkeypatch.setattr(atv.rb, 'user_db', fake_user_db)

    def fake_download(port, path, save_to):
        content = b'SQLITE-BACKUP-STUB'
        Path(save_to).write_bytes(content)
        import hashlib
        digest = hashlib.sha256(content).hexdigest()
        return True, {'sha256_header': digest, 'file_sha256': digest,
                      'bytes': len(content)}

    monkeypatch.setattr(atv, 'http_post_download', fake_download)
    monkeypatch.setattr(atv, 'http_post_multipart',
                        lambda port, path, field, filepath: (True, {'status': 'ok'}))

    out_path = base / 'evidence' / 'a-track.json'
    argv = [a.format(new=new, old=old, sha=sha, base=str(base), out=str(out_path))
            for a in _ARGV_TMPL]
    rc = atv.main(argv)
    assert rc == 0, capsys.readouterr().out
    assert cleanup_calls == []          # 全程无镜像名全局清扫
    assert stop_app_calls == []         # 全程不用全局扫版 stop_app
    report = json.loads(out_path.read_text(encoding='utf-8'))
    assert report['all_pass'] is True
    assert report['process_scope'] == 'owned_tree_only'
    # 安装器身份在验证阶段固定（与流程内一致）
    assert report['installer_new']['path'] == str(new)
    assert len(report['installer_new']['sha256']) == 64


def test_resolve_out_inside_base_ok(tmp_path: Path) -> None:
    base = atv.prepare_base(str(tmp_path / 'b'))
    got = atv.resolve_out(os.path.join(base, 'evidence', 'out.json'), base)
    assert got.startswith(os.path.abspath(base))


def test_resolve_out_outside_base_refused(tmp_path: Path) -> None:
    base = atv.prepare_base(str(tmp_path / 'b'))
    with pytest.raises(atv.SafetyError):
        atv.resolve_out(str(tmp_path / 'outside.json'), base)
    # 相对路径逃逸（..）同样拒绝
    with pytest.raises(atv.SafetyError):
        atv.resolve_out(os.path.join(base, '..', 'escape.json'), base)


def test_guarded_rmtree_only_inside_base(tmp_path: Path) -> None:
    base = Path(atv.prepare_base(str(tmp_path / 'b')))
    inside = base / 'sub'
    inside.mkdir()
    (inside / 'x.txt').write_text('x', encoding='utf-8')
    outside = tmp_path / 'outside'
    outside.mkdir()
    (outside / 'keep.txt').write_text('keep', encoding='utf-8')

    atv.guarded_rmtree(str(inside), str(base))
    assert not inside.exists()

    with pytest.raises(atv.SafetyError):
        atv.guarded_rmtree(str(outside), str(base))
    assert (outside / 'keep.txt').read_text(encoding='utf-8') == 'keep'
