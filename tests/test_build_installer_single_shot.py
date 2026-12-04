"""安装器构建的“单次执行路径”测试（裁定 r135 §3.3/§3.4）。

三条硬约束：
- 每个变体**至多一次** `iscc` 调用，失败不自动重试；
- 不得做 `OUT_DIR.glob('*.tmp')` 式的范围不明清理；
- 暂存目录与候选 manifest 用本批次专属新路径，已存在即拒绝、不覆盖旧记录。
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location(
        'build_installer_single_shot', ROOT / 'installer/build_installer.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


bi = _load()


def _workspace(tmp_path: Path) -> tuple[Path, Path]:
    """搭一个假的 dist 载荷目录与输出目录。"""
    dist = tmp_path / 'dist/XuanJiZi'
    dist.mkdir(parents=True)
    (dist / 'XuanJiZi.exe').write_bytes(b'MZ-fake')
    out = tmp_path / 'dist/installer'
    out.mkdir(parents=True)
    iss = tmp_path / 'xuanjizi.iss'
    iss.write_text('; fake\n', encoding='utf-8')
    return dist, out


@pytest.fixture
def wired(tmp_path: Path, monkeypatch):
    dist, out = _workspace(tmp_path)
    monkeypatch.setattr(bi, 'DIST_APP', dist)
    monkeypatch.setattr(bi, 'OUT_DIR', out)
    monkeypatch.setattr(bi, 'ISS', tmp_path / 'xuanjizi.iss')
    monkeypatch.setattr(bi, 'STAGE_ROOT', tmp_path / 'build')

    def fake_copytree(src, dst, **kwargs):
        Path(dst).mkdir(parents=True)
        (Path(dst) / 'XuanJiZi.exe').write_bytes((Path(src) / 'XuanJiZi.exe').read_bytes())
        return dst

    monkeypatch.setattr(bi.shutil, 'copytree', fake_copytree)
    monkeypatch.setattr(bi, 'check_payload_freshness', lambda *a, **k: [])
    monkeypatch.setattr(bi.shutil, 'which', lambda name: 'iscc')
    return SimpleNamespace(dist=dist, out=out, tmp=tmp_path, monkeypatch=monkeypatch)


def _args(**over):
    base = dict(version='0.1.0', build_id='20261117r128', variant='default',
                no_compression=False, allow_rebuild=False, no_uninstall_regkey=False)
    base.update(over)
    return SimpleNamespace(**base)


def test_manifest_and_stage_are_batch_specific():
    assert bi.manifest_path(Path('out'), '20261117r128', True, True).name == \
        'manifest-20261117r128.json'
    assert bi.manifest_path(Path('out'), '20261117r128', False, True).name == \
        'manifest-20261117r128-noreg.json'
    assert bi.stage_dir('20261117r128').name == 'XuanJiZi'
    assert 'installer-stage-20261117r128' in bi.stage_dir('20261117r128').as_posix()


def test_single_iscc_call_success(wired, monkeypatch):
    calls: list[list[str]] = []

    def fake_run(cmd, **kwargs):
        calls.append(list(cmd))
        setup = Path(cmd[-2].split('=', 1)[1] if cmd[-2].startswith('/D') else '')
        # 由 OutputBaseFilename 决定名字不方便，这里直接按 build_id 造文件
        (wired.out / 'XuanJiZi-Setup-0.1.0-20261117r128.exe').write_bytes(b'setup')
        return subprocess.CompletedProcess(cmd, 0, '', '')

    monkeypatch.setattr(bi.subprocess, 'run', fake_run)
    stage = bi.stage_dir('20261117r128')
    manifest = bi.build_one(_args(), 'iscc', True, True, stage)

    assert len(calls) == 1, calls
    assert any(c.startswith('/DStageDir=') for c in calls[0])
    assert manifest['setup'].endswith('XuanJiZi-Setup-0.1.0-20261117r128.exe')
    written = wired.out / 'manifest-20261117r128.json'
    assert written.is_file()
    assert json.loads(written.read_text(encoding='utf-8'))['build_id'] == '20261117r128'


def test_iscc_failure_does_not_retry_and_keeps_tmp(wired, monkeypatch):
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(list(cmd))
        return subprocess.CompletedProcess(cmd, 1, 'boom', 'boom')

    monkeypatch.setattr(bi.subprocess, 'run', fake_run)
    survivor = wired.out / 'leftover.tmp'
    survivor.write_bytes(b'do-not-touch')

    with pytest.raises(RuntimeError) as excinfo:
        bi.build_one(_args(), 'iscc', True, True, bi.stage_dir('20261117r128'))

    assert len(calls) == 1, '失败不得重试'
    assert '不重试' in str(excinfo.value)
    assert survivor.exists(), '不得做范围不明清理'


def test_existing_stage_refused(wired, monkeypatch):
    stage = bi.stage_dir('20261117r128')
    stage.mkdir(parents=True)
    called = []
    monkeypatch.setattr(bi.subprocess, 'run', lambda *a, **k: called.append(a))

    with pytest.raises(RuntimeError) as excinfo:
        bi.build_one(_args(), 'iscc', True, True, stage)

    assert '暂存目录已存在' in str(excinfo.value)
    assert called == []


def test_existing_candidate_manifest_refused(wired, monkeypatch):
    stage = bi.stage_dir('20261117r128')
    (wired.out / 'manifest-20261117r128.json').write_text('{}', encoding='utf-8')
    monkeypatch.setattr(bi.subprocess, 'run', lambda *a, **k: None)

    with pytest.raises(RuntimeError) as excinfo:
        bi.build_one(_args(), 'iscc', True, True, stage)

    assert '候选 manifest 已存在' in str(excinfo.value)


def test_main_two_variants_two_calls(wired, monkeypatch):
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(list(cmd))
        text = ' '.join(cmd)
        suffix = '-noreg' if 'NoUninstallRegKey' in text else ''
        (wired.out / f'XuanJiZi-Setup-0.1.0-20261117r128{suffix}.exe').write_bytes(b'setup')
        return subprocess.CompletedProcess(cmd, 0, '', '')

    monkeypatch.setattr(bi.subprocess, 'run', fake_run)
    assert bi.main(['--build-id', '20261117r128', '--variant', 'both']) == 0
    assert len(calls) == 2, '两个变体各一次'
    assert {p.name for p in wired.out.glob('manifest-*.json')} == {
        'manifest-20261117r128.json', 'manifest-20261117r128-noreg.json'}


def test_main_refuses_existing_stage_before_iscc(wired, monkeypatch):
    bi.stage_dir('20261117r128').mkdir(parents=True)
    monkeypatch.setattr(bi.subprocess, 'run', lambda *a, **k: (_ for _ in ()).throw(
        AssertionError('不应调用 iscc')))
    assert bi.main(['--build-id', '20261117r128']) == 5


def test_second_variant_not_started_after_failure(wired, monkeypatch):
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(list(cmd))
        return subprocess.CompletedProcess(cmd, 1, 'boom', 'boom')

    monkeypatch.setattr(bi.subprocess, 'run', fake_run)
    assert bi.main(['--build-id', '20261117r128', '--variant', 'both']) == 1
    assert len(calls) == 1, '前一变体失败后，后一变体不得启动'


def test_main_refuses_existing_first_manifest_before_iscc(wired, monkeypatch):
    """裁定 e429 §3：第一变体 manifest 已存在时，零次 iscc、零产物。"""
    (wired.out / 'manifest-20261117r128.json').write_text('{}', encoding='utf-8')
    monkeypatch.setattr(bi.subprocess, 'run', lambda *a, **k: (_ for _ in ()).throw(
        AssertionError('不应调用 iscc')))
    assert bi.main(['--build-id', '20261117r128', '--variant', 'both']) == 6
    assert not (wired.out / 'XuanJiZi-Setup-0.1.0-20261117r128.exe').exists()
    assert not bi.stage_dir('20261117r128').exists()


def test_main_refuses_existing_second_manifest_before_iscc(wired, monkeypatch):
    """裁定 e429 §3 复现反例：第二变体 manifest 冲突必须在第一次编译前被发现。"""
    (wired.out / 'manifest-20261117r128-noreg.json').write_text('{}', encoding='utf-8')
    monkeypatch.setattr(bi.subprocess, 'run', lambda *a, **k: (_ for _ in ()).throw(
        AssertionError('不应调用 iscc')))
    assert bi.main(['--build-id', '20261117r128', '--variant', 'both']) == 6
    assert not (wired.out / 'XuanJiZi-Setup-0.1.0-20261117r128.exe').exists()
    assert not bi.stage_dir('20261117r128').exists()
    assert not bi.stage_dir('20261117r128', False, True).exists()
