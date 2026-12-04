#!/usr/bin/env python3
"""S10 稳定性：旁路（P081 验收路径）与产品运行环境隔离（离线，零外呼）。

判据来源：目标 §8.2 S10。钉住：

1. 旁路运行**只写自己的输出目录与账本**，不新增/不改写用户数据目录（`LOCALAPPDATA`）下的任何文件；
2. 旁路运行**不写产品 SQLite 库**（不产生档案、不写 chart、不改既有库字节）；
3. 旁路账本只含本次调用，且预算/审计文件落在账本同目录，不散落到仓库或用户目录。
"""
import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _snapshot(root):
    out = {}
    if not root.exists():
        return out
    for p in root.rglob('*'):
        if p.is_file():
            out[str(p.relative_to(root))] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


@pytest.fixture()
def runner_env(tmp_path, monkeypatch):
    monkeypatch.setenv('LOCALAPPDATA', str(tmp_path / 'userdata'))
    monkeypatch.setenv('BAZI_USER_DATA_DIR', str(tmp_path / 'userdata' / 'XuanJiZi'))
    user_dir = tmp_path / 'userdata'
    user_dir.mkdir()

    # 产品库：旁路不得写入
    db_path = tmp_path / 'userdata' / 'XuanJiZi' / 'bazi.db'
    runner = _load('p081_exec_runner', REPO / 'scripts' / 'p081_exec_runner.py')

    from stub_text import stub_analysis_text  # noqa: E402

    calls = []

    def fake_transport(*, timeout_seconds=120.0, opener=None):
        """与真实 http_transport 同形：工厂 → wire 消费者（返回解析后的 JSON dict）。"""

        def _send(wire):
            assert wire.get('_retry_forbidden') is True, 'wire 必须带 _retry_forbidden'
            payload = wire['payload']
            calls.append(payload)
            return {
                'model': payload.get('model'),
                'choices': [{'message': {'content': stub_analysis_text({})},
                             'finish_reason': 'stop'}],
                'usage': {'prompt_tokens': 100, 'completion_tokens': 200,
                          'total_tokens': 300},
            }

        return _send

    monkeypatch.setattr(runner, 'http_transport', fake_transport)
    return runner, tmp_path, user_dir, db_path, calls


def test_s10_bypass_writes_only_its_own_dirs(runner_env, monkeypatch):
    runner, tmp_path, user_dir, db_path, calls = runner_env
    monkeypatch.setenv('DEEPSEEK_API_KEY', 'unit-test-placeholder')
    out_dir = tmp_path / 'bypass_out'
    ledger = tmp_path / 'bypass_ledger.jsonl'

    before_user = _snapshot(user_dir)
    rc = runner.main(['--phase', 'P0', '--groups', 'TC001', '--runs', '1',
                      '--hard-cap', '50', '--ledger', str(ledger),
                      '--out-dir', str(out_dir)])
    assert rc == 0, f'旁路应当成功，实际 rc={rc}'
    assert calls, '应当发生一次（假）调用'

    after_user = _snapshot(user_dir)
    assert after_user == before_user, (
        '旁路运行改动了用户数据目录：'
        f'{sorted(set(after_user) - set(before_user))} / {sorted(set(before_user) - set(after_user))}')
    assert not db_path.exists(), '旁路不得创建产品数据库'

    assert (out_dir / 'TC001' / 'run1.json').exists(), '明细必须写在 --out-dir 下'
    assert ledger.exists(), '账本必须写在 --ledger 指定位置'
    assert (tmp_path / 'bypass_ledger.usage_audit.jsonl').exists(), 'usage 审计应在账本同目录'

    rows = [json.loads(line) for line in ledger.read_text(encoding='utf-8').splitlines() if line.strip()]
    kinds = [r.get('kind') for r in rows]
    assert kinds.count('reserve') == 1 and kinds.count('settle') == 1, kinds
    assert all(r.get('call_id', '').startswith('P0-TC001') for r in rows), '账本只应含本次调用'

    # 仓库根不应冒出新产物（S10 的另一种污染形态）
    assert not (REPO / 'bypass_ledger.jsonl').exists()
    assert not (REPO / 'bypass_out').exists()


def test_s10_bypass_does_not_touch_existing_product_db(runner_env, monkeypatch):
    runner, tmp_path, user_dir, db_path, calls = runner_env
    monkeypatch.setenv('DEEPSEEK_API_KEY', 'unit-test-placeholder')
    db_path.parent.mkdir(parents=True, exist_ok=True)
    db_path.write_bytes(b'SQLite format 3\x00' + b'\x00' * 128)  # 占位产品库
    before = hashlib.sha256(db_path.read_bytes()).hexdigest()

    rc = runner.main(['--phase', 'P0', '--groups', 'TC001', '--runs', '1',
                      '--hard-cap', '50', '--ledger', str(tmp_path / 'l2.jsonl'),
                      '--out-dir', str(tmp_path / 'o2')])
    assert rc == 0
    assert hashlib.sha256(db_path.read_bytes()).hexdigest() == before, '旁路不得改写既有产品库'
