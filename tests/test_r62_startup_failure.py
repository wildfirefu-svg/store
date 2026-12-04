#!/usr/bin/env python3
"""R-62：冻结版启动失败必须给出路径、原因和下一步，而不是「双击没反应」。

缺陷现场：evidence/e538-raw/payload.log（346 B，`desktop_app.py:34` 模块级
`bundle_resource_dir` 抛 `PermissionError: [WinError 5]`，窗口版 exe 无控制台，
traceback 进了被丢弃的流）。
"""
import os
import pathlib
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import user_data  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_failure_writes_log_with_path_and_next_step(tmp_path, monkeypatch):
    monkeypatch.setenv('LOCALAPPDATA', str(tmp_path))
    exc = PermissionError(5, '拒绝访问', str(tmp_path / 'XuanJiZi' / 'resources'))
    log = user_data.report_startup_failure(
        '释放运行资源到用户目录', exc, detail=str(tmp_path / 'XuanJiZi'), show_dialog=False)
    assert log is not None
    text = pathlib.Path(log).read_text(encoding='utf-8')
    assert '玄机子启动失败' in text
    assert 'PermissionError' in text
    assert '拒绝访问' in text
    assert str(tmp_path / 'XuanJiZi') in text
    assert '建议' in text


def test_failure_survives_unwritable_dirs(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(user_data, '_startup_log_candidates', lambda: [str(tmp_path / 'no' / 'way')])

    def _deny(*_a, **_k):
        raise PermissionError(5, '拒绝访问')

    monkeypatch.setattr(user_data.os, 'makedirs', _deny)
    log = user_data.report_startup_failure('测试阶段', RuntimeError('boom'), show_dialog=False)
    assert log is None
    err = capsys.readouterr().err
    assert '玄机子启动失败' in err
    assert 'boom' in err


def test_frozen_startup_exits_non_zero_with_message(tmp_path):
    snippet = pathlib.Path(tmp_path) / 'boot.py'
    snippet.write_text(
        'import sys, user_data\n'
        'sys.frozen = True\n'
        'sys._MEIPASS = "."\n'
        'def boom(*a, **k):\n'
        "    raise PermissionError(5, '拒绝访问', r'X:\\\\XuanJiZi\\\\resources')\n"
        'user_data.bundle_resource_dir = boom\n'
        'user_data._show_startup_dialog = lambda text: None\n'
        'import runpy\n'
        'runpy.run_path("desktop_app.py", run_name="__main__")\n',
        encoding='utf-8',
    )
    env = dict(os.environ, LOCALAPPDATA=str(tmp_path),
               PYTHONPATH=str(ROOT), PYTHONIOENCODING='utf-8')
    proc = subprocess.run([sys.executable, str(snippet)], cwd=str(ROOT), env=env,
                          capture_output=True, text=True, encoding='utf-8', errors='replace')
    assert proc.returncode == 1, proc.stderr
    assert '玄机子启动失败' in proc.stderr
    assert '释放运行资源到用户目录' in proc.stderr
    assert '建议' in proc.stderr
    logs = list(pathlib.Path(tmp_path).rglob('startup-error.log'))
    assert logs, proc.stderr
