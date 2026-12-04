#!/usr/bin/env python3
"""水位线写入路径的具名反例（对应 2026-11-06-codex-e341-adjudication.md §2 A/B/C）。"""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'check_ledger_consistency.py'


def _load():
    spec = importlib.util.spec_from_file_location('check_ledger_consistency_wm', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _build(tmp_path: Path) -> Path:
    acc = tmp_path / 'acc'
    (acc / 'evidence').mkdir(parents=True)
    art = acc / 'evidence' / 'a.txt'
    art.write_bytes(b'hello')
    (acc / 'quality-gates.md').write_text(
        '| 门 | 判据 | 状态 | 证据 |' + chr(10) + '|---|---|---|---|' + chr(10) +
        '| Q1 | 节气精度 | **已验证**（e01） | 合成台账 |' + chr(10), encoding='utf-8')
    (acc / 'residue-registry.json').write_text(
        json.dumps({'items': [{'id': 'R-01', 'status': 'open'}]}, ensure_ascii=False), encoding='utf-8')
    (acc / 'task-matrix.json').write_text(
        json.dumps({'tasks': [{'id': 'P01', 'evidence': ['e01']}]}, ensure_ascii=False), encoding='utf-8')
    (acc / 'adjudication-index.md').write_text('- [e01](evidence/a.txt)\n', encoding='utf-8')
    _write_index(acc, ['e01'])
    _write_watermark(acc, {'entries': 1, 'max_id': 'e01'})
    return acc


def _write_index(acc: Path, ids: list[str]) -> None:
    art = acc / 'evidence' / 'a.txt'
    entries = [{'id': eid,
                'artifacts': [{'path': 'evidence/a.txt', 'sha256': _sha(art), 'bytes': 5}]}
               for eid in ids]
    (acc / 'evidence-index.json').write_text(
        json.dumps({'entries': entries}, ensure_ascii=False), encoding='utf-8')


def _write_watermark(acc: Path, payload) -> None:
    (acc / 'evidence-index-watermark.json').write_text(
        payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False), encoding='utf-8')


def _run(module, acc: Path, *extra: str) -> tuple[int, str]:
    module.ROOT = acc
    buf = io.StringIO()
    with redirect_stdout(buf), redirect_stderr(buf):
        code = module.main(['--acceptance-dir', str(acc), *extra])
    return code, buf.getvalue()


def test_max_id_only_regression_is_refused_without_writing(tmp_path):
    module = _load()
    acc = _build(tmp_path)
    _write_watermark(acc, {'entries': 1, 'max_id': 'e02'})
    before = (acc / 'evidence-index-watermark.json').read_bytes()

    code, out = _run(module, acc, '--set-watermark')

    assert code == 1, out
    assert '拒绝下调水位线' in out
    assert (acc / 'evidence-index-watermark.json').read_bytes() == before


def test_entries_regression_is_refused_without_writing(tmp_path):
    module = _load()
    acc = _build(tmp_path)
    _write_watermark(acc, {'entries': 3, 'max_id': 'e01'})
    before = (acc / 'evidence-index-watermark.json').read_bytes()

    code, out = _run(module, acc, '--set-watermark')

    assert code == 1, out
    assert '拒绝下调水位线' in out
    assert (acc / 'evidence-index-watermark.json').read_bytes() == before


def test_equal_watermark_is_not_rewritten(tmp_path):
    module = _load()
    acc = _build(tmp_path)
    path = acc / 'evidence-index-watermark.json'
    before_bytes = path.read_bytes()
    before_mtime = path.stat().st_mtime_ns

    code, out = _run(module, acc, '--set-watermark')

    assert code == 0, out
    assert 'watermark unchanged' in out
    assert path.read_bytes() == before_bytes
    assert path.stat().st_mtime_ns == before_mtime


def test_legal_advance_reports_written_pending_registration(tmp_path):
    module = _load()
    acc = _build(tmp_path)
    _write_index(acc, ['e01', 'e02'])

    code, out = _run(module, acc, '--set-watermark')

    assert code == 0, out
    assert 'watermark WRITTEN' in out
    assert 'WATERMARK_WRITTEN_PENDING_REGISTRATION' in out
    wm = json.loads((acc / 'evidence-index-watermark.json').read_text(encoding='utf-8'))
    assert (wm['entries'], wm['max_id']) == (2, 'e02')
    assert not (acc / 'evidence-index-watermark.json.next').exists()


def test_initial_creation_when_watermark_missing(tmp_path):
    module = _load()
    acc = _build(tmp_path)
    (acc / 'evidence-index-watermark.json').unlink()

    code, out = _run(module, acc, '--set-watermark')

    assert code == 0, out
    assert 'watermark WRITTEN' in out
    wm = json.loads((acc / 'evidence-index-watermark.json').read_text(encoding='utf-8'))
    assert (wm['entries'], wm['max_id']) == (1, 'e01')


def test_invalid_watermark_shapes_fail_readonly_and_refuse_write(tmp_path):
    module = _load()
    bad_payloads = [
        '[]',
        {'entries': 1, 'max_id': 'invalid'},
        {'entries': -1, 'max_id': 'e01'},
        {'entries': True, 'max_id': 'e01'},
        {'entries': 'corrupt', 'max_id': 'e01'},
        {'entries': 1, 'max_id': '01'},
        '{not json',
    ]
    for payload in bad_payloads:
        acc = _build(tmp_path / f'case{abs(hash(str(payload))) % 100000}')
        _write_watermark(acc, payload)
        before = (acc / 'evidence-index-watermark.json').read_bytes()

        code, out = _run(module, acc)
        assert code == 1, (payload, out)
        assert 'watermark' in out.lower() or '水位线' in out

        code, out = _run(module, acc, '--set-watermark')
        assert code == 1, (payload, out)
        assert '旧水位线不合法' in out
        assert (acc / 'evidence-index-watermark.json').read_bytes() == before


def test_structural_ledger_failure_blocks_write(tmp_path):
    module = _load()
    acc = _build(tmp_path)
    (acc / 'evidence-index.json').write_text(
        json.dumps({'entries': [{'id': 'e01'}, 'e02']}, ensure_ascii=False), encoding='utf-8')
    before = (acc / 'evidence-index-watermark.json').read_bytes()

    code, out = _run(module, acc, '--set-watermark')

    assert code == 1, out
    assert '台账结构预检失败' in out
    assert (acc / 'evidence-index-watermark.json').read_bytes() == before


def test_concurrent_ledger_change_aborts_without_replacing(tmp_path, monkeypatch):
    module = _load()
    acc = _build(tmp_path)
    _write_index(acc, ['e01', 'e02'])
    before = (acc / 'evidence-index-watermark.json').read_bytes()
    original = module._ledger_identity

    def drifting(acc_path: Path) -> dict:
        # 首次调用返回真实身份；写入候选后再次调用时报告已变化。
        identity = original(acc_path)
        if getattr(drifting, 'called', False):
            identity = dict(identity, sha256='f' * 64)
        drifting.called = True
        return identity

    monkeypatch.setattr(module, '_ledger_identity', drifting)
    code, out = _run(module, acc, '--set-watermark')

    assert code == 1, out
    assert '准备期间台账已变化' in out
    assert (acc / 'evidence-index-watermark.json').read_bytes() == before
    assert (acc / 'evidence-index-watermark.json.next').exists()
