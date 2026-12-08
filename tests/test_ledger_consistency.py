#!/usr/bin/env python3
"""`scripts/check_ledger_consistency.py` 的负例与正例测试（只读、零外呼）。

检查器上线时只在真实台账上跑出 PASS——那只能证明「当前没问题」，不能证明
「坏了会报错」。这里用合成台账把每条检查都反过来验一遍：

- 一致性台账 → PASS；
- 缺 artifact / 哈希不符 / id 重复 → FAIL；
- residue 状态非法 / resolved_by 指向不存在证据 / resolved 缺 resolved_by → FAIL；
- task-matrix 非法阶段 id / 引用不存在证据 → FAIL；
- adjudication-index 链接目标缺失 → FAIL。

注意：检查器用模块级 `ROOT` 解析 artifact 路径，测试里把它指到合成台账目录；
输出用 `redirect_stdout` 捕获，避免 Windows 控制台 GBK 编码把中文断言搅乱。
"""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'check_ledger_consistency.py'


def _load():
    spec = importlib.util.spec_from_file_location('check_ledger_consistency', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _build(tmp_path: Path, *, artifact_bytes: bytes = b'hello') -> Path:
    acc = tmp_path / 'acc'
    (acc / 'evidence').mkdir(parents=True)
    art = acc / 'evidence' / 'a.txt'
    art.write_bytes(artifact_bytes)
    (acc / 'quality-gates.md').write_text(
        '| 门 | 判据 | 状态 | 证据 |' + chr(10) + '|---|---|---|---|' + chr(10) +
        '| Q1 | 节气精度 | **已验证**（e01） | 合成台账 |' + chr(10),
        encoding='utf-8')
    (acc / 'evidence-index.json').write_text(json.dumps({
        'entries': [{'id': 'e01', 'artifacts': [
            {'path': 'evidence/a.txt', 'sha256': _sha(art), 'bytes': len(artifact_bytes)}]}]
    }, ensure_ascii=False), encoding='utf-8')
    (acc / 'residue-registry.json').write_text(json.dumps({
        'items': [{'id': 'R-01', 'status': 'open'}]}, ensure_ascii=False), encoding='utf-8')
    (acc / 'evidence-index-watermark.json').write_text(json.dumps({
        'entries': 1, 'max_id': 'e01'}, ensure_ascii=False), encoding='utf-8')
    (acc / 'task-matrix.json').write_text(json.dumps({
        'tasks': [{'id': 'P01', 'evidence': ['e01']}]}, ensure_ascii=False), encoding='utf-8')
    (acc / 'adjudication-index.md').write_text('- [e01](evidence/a.txt)\n', encoding='utf-8')
    return acc


def _run(module, acc: Path) -> tuple[int, str]:
    module.ROOT = acc
    buf = io.StringIO()
    with redirect_stdout(buf), redirect_stderr(buf):
        code = module.main(['--acceptance-dir', str(acc)])
    return code, buf.getvalue()


def _checker():
    return _load()


def test_consistent_ledger_passes(tmp_path):
    module = _checker()
    code, out = _run(module, _build(tmp_path))
    assert code == 0, out
    assert 'RESULT: PASS' in out


def test_missing_artifact_fails(tmp_path):
    module = _checker()
    acc = _build(tmp_path)
    (acc / 'evidence' / 'a.txt').unlink()
    code, out = _run(module, acc)
    assert code == 1
    assert 'artifact 不存在' in out


def test_hash_mismatch_fails(tmp_path):
    module = _checker()
    acc = _build(tmp_path)
    (acc / 'evidence' / 'a.txt').write_bytes(b'tampered')
    code, out = _run(module, acc)
    assert code == 1
    assert '哈希不符' in out


def test_duplicate_id_fails(tmp_path):
    module = _checker()
    acc = _build(tmp_path)
    data = json.loads((acc / 'evidence-index.json').read_text(encoding='utf-8'))
    data['entries'].append(dict(data['entries'][0]))
    (acc / 'evidence-index.json').write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    code, out = _run(module, acc)
    assert code == 1
    assert 'id 重复' in out


def test_bad_residue_status_and_unknown_evidence_fail(tmp_path):
    module = _checker()
    acc = _build(tmp_path)
    (acc / 'residue-registry.json').write_text(json.dumps({'items': [
        {'id': 'R-01', 'status': 'done'},
        {'id': 'R-02', 'status': 'resolved', 'resolved_by': ['e99']},
        {'id': 'R-03', 'status': 'resolved'},
    ]}, ensure_ascii=False), encoding='utf-8')
    code, out = _run(module, acc)
    assert code == 1
    assert 'status 非 open/resolved' in out
    assert 'resolved_by 引用不存在的证据 e99' in out
    assert '已 resolved 但未登记' in out


def test_bad_phase_and_unknown_task_evidence_fail(tmp_path):
    module = _checker()
    acc = _build(tmp_path)
    (acc / 'task-matrix.json').write_text(json.dumps({'tasks': [
        {'id': 'P99', 'evidence': ['e01']},
        {'id': 'P02', 'evidence': ['e77']},
    ]}, ensure_ascii=False), encoding='utf-8')
    code, out = _run(module, acc)
    assert code == 1
    assert '非法阶段 id P99' in out
    assert '引用不存在的证据 e77' in out


def test_missing_link_fails(tmp_path):
    module = _checker()
    acc = _build(tmp_path)
    (acc / 'adjudication-index.md').write_text('- [gone](evidence/nope.md)\n', encoding='utf-8')
    code, out = _run(module, acc)
    assert code == 1
    assert '链接目标不存在' in out


def test_quality_gates_unknown_evidence_fails(tmp_path):
    module = _checker()
    acc = _build(tmp_path)
    (acc / 'quality-gates.md').write_text(
        '| Q1 | 节气精度 | **已验证**（e01、e99） | 合成台账 |\n', encoding='utf-8')
    code, out = _run(module, acc)
    assert code == 1
    assert '引用不存在的证据 e99' in out


def test_quality_gates_verified_without_evidence_fails(tmp_path):
    module = _checker()
    acc = _build(tmp_path)
    (acc / 'quality-gates.md').write_text(
        '| S1 | 稳定性 | **已验证** | 无引用 |\n', encoding='utf-8')
    code, out = _run(module, acc)
    assert code == 1
    assert '标注已验证但未引用任何证据' in out


def test_entries_not_a_list_fails_cleanly(tmp_path):
    """整体覆盖事故形态：entries 被写成整数时必须 FAIL，而不是抛 TypeError。"""
    module = _checker()
    acc = _build(tmp_path)
    (acc / 'evidence-index.json').write_text(
        json.dumps({'entries': 335}, ensure_ascii=False), encoding='utf-8')
    code, out = _run(module, acc)
    assert code == 1, out
    assert 'entries 必须是数组' in out
    assert 'RESULT: FAIL' in out


def test_non_object_entry_fails(tmp_path):
    module = _checker()
    acc = _build(tmp_path)
    (acc / 'evidence-index.json').write_text(
        json.dumps({'entries': ['e01']}, ensure_ascii=False), encoding='utf-8')
    code, out = _run(module, acc)
    assert code == 1
    assert '条目必须是对象' in out


def test_truncated_index_below_watermark_fails(tmp_path):
    module = _checker()
    acc = _build(tmp_path)
    (acc / 'evidence-index-watermark.json').write_text(
        json.dumps({'entries': 2, 'max_id': 'e02'}, ensure_ascii=False), encoding='utf-8')
    code, out = _run(module, acc)
    assert code == 1
    assert '条目数低于水位线' in out
    assert '最大编号低于水位线' in out


def test_missing_watermark_fails(tmp_path):
    module = _checker()
    acc = _build(tmp_path)
    (acc / 'evidence-index-watermark.json').unlink()
    code, out = _run(module, acc)
    assert code == 1
    assert '缺少水位线' in out


def test_set_watermark_raises_and_refuses_to_lower(tmp_path):
    module = _checker()
    acc = _build(tmp_path)
    module.ROOT = acc
    data = json.loads((acc / 'evidence-index.json').read_text(encoding='utf-8'))
    data['entries'].append({'id': 'e02'})
    (acc / 'evidence-index.json').write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    buf = io.StringIO()
    with redirect_stdout(buf), redirect_stderr(buf):
        code = module.main(['--acceptance-dir', str(acc), '--set-watermark'])
    assert code == 0, buf.getvalue()
    wm = json.loads((acc / 'evidence-index-watermark.json').read_text(encoding='utf-8'))
    assert (wm['entries'], wm['max_id']) == (2, 'e02')
    # 删掉一条后既不能下调水位线，也不能通过校验
    (acc / 'evidence-index.json').write_text(
        json.dumps({'entries': data['entries'][:1]}, ensure_ascii=False), encoding='utf-8')
    buf = io.StringIO()
    with redirect_stdout(buf), redirect_stderr(buf):
        code = module.main(['--acceptance-dir', str(acc), '--set-watermark'])
    assert code == 1, buf.getvalue()
    assert '拒绝下调水位线' in buf.getvalue()
    assert json.loads((acc / 'evidence-index-watermark.json')
                      .read_text(encoding='utf-8'))['entries'] == 2


def test_quality_row_with_name_is_not_skipped(tmp_path):
    """Q 行首格是「Q1 排盘正确性」；旧正则要求编号后紧跟竖线，8 条 Q 行整批逃过检查（e451）。"""
    module = _checker()
    acc = _build(tmp_path)
    (acc / 'quality-gates.md').write_text(
        '| Q1 排盘正确性 | 节气精度 | **已验证** | 无引用 |\n', encoding='utf-8')
    code, out = _run(module, acc)
    assert code == 1
    assert 'quality-gates Q1: 标注已验证但未引用任何证据' in out


def _add_absent(acc: Path, **overrides) -> dict:
    item = {'path': 'dist/gone.exe', 'sha256_recorded': 'a' * 64,
            'reason': '2026-12-03 dist/ 被删且无备份（R-86）', 'residue': 'R-01',
            'evidence': 'evidence/a.txt', 'registered_by': 'e02'}
    item.update(overrides)
    data = json.loads((acc / 'evidence-index.json').read_text(encoding='utf-8'))
    data['entries'].append({'id': 'e02', 'absent_artifacts': [item]})
    (acc / 'evidence-index.json').write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    return item


def test_absent_artifact_registered_passes_and_is_reported(tmp_path):
    """缺件逐件具名登记（原 sha256 + 原因 + open 残留 + 证据）后，门应 PASS 但仍计数可见。"""
    module = _checker()
    acc = _build(tmp_path)
    _add_absent(acc)
    code, out = _run(module, acc)
    assert code == 0, out
    assert 'known_absent=1' in out


def test_absent_artifact_that_reappears_fails(tmp_path):
    module = _checker()
    acc = _build(tmp_path)
    (acc / 'dist').mkdir()
    (acc / 'dist' / 'gone.exe').write_bytes(b'back')
    _add_absent(acc)
    code, out = _run(module, acc)
    assert code == 1, out
    assert '已登记缺失但磁盘上存在' in out


def _resolve_residue(acc: Path, rid: str = 'R-01', **fields) -> None:
    reg = json.loads((acc / 'residue-registry.json').read_text(encoding='utf-8'))
    for item in reg['items']:
        if item['id'] == rid:
            item.update(fields)
    (acc / 'residue-registry.json').write_text(json.dumps(reg, ensure_ascii=False), encoding='utf-8')


def test_absent_artifact_under_closed_residue_fails(tmp_path):
    """已结案残留默认不能承托缺件：登记人证据不在 resolved_by、clear_when 也没写不可恢复。"""
    module = _checker()
    acc = _build(tmp_path)
    _add_absent(acc)
    _resolve_residue(acc, status='resolved', resolved_by=['e01'])
    code, out = _run(module, acc)
    assert code == 1, out
    assert '已结案' in out
    assert '不在其 resolved_by 中' in out
    assert '未写明丢失不可恢复' in out


def test_absent_artifact_on_resolved_unrecoverable_residue_passes(tmp_path):
    """C：已结案残留可以承托「已裁定不可恢复」的缺件，前提是登记人证据被该残留结案引言。"""
    module = _checker()
    acc = _build(tmp_path)
    _add_absent(acc)
    _resolve_residue(acc, status='resolved', resolved_by=['e02'],
                     clear_when='原字节不可恢复，缺件按具名登记处理，不再要求恢复')
    code, out = _run(module, acc)
    assert code == 0, out
    assert 'known_absent=1' in out


def test_absent_artifact_on_resolved_residue_without_registrar_fails(tmp_path):
    module = _checker()
    acc = _build(tmp_path)
    _add_absent(acc)
    _resolve_residue(acc, status='resolved', resolved_by=['e01'],
                     clear_when='原字节不可恢复')
    code, out = _run(module, acc)
    assert code == 1, out
    assert '登记人证据 e02 不在其 resolved_by 中' in out
    assert '未写明丢失不可恢复' not in out


def test_absent_artifact_on_resolved_residue_without_declaration_fails(tmp_path):
    module = _checker()
    acc = _build(tmp_path)
    _add_absent(acc)
    _resolve_residue(acc, status='resolved', resolved_by=['e02'],
                     clear_when='2026-12-08 已处理（未说明丢失是否可恢复）')
    code, out = _run(module, acc)
    assert code == 1, out
    assert '未写明丢失不可恢复' in out
    assert '不在其 resolved_by 中' not in out


def test_absent_artifact_without_evidence_fails(tmp_path):
    module = _checker()
    acc = _build(tmp_path)
    _add_absent(acc, evidence='evidence/not-there.json')
    code, out = _run(module, acc)
    assert code == 1, out
    assert '缺件证据不存在' in out


def test_absent_artifact_also_registered_present_fails(tmp_path):
    module = _checker()
    acc = _build(tmp_path)
    item = _add_absent(acc, path='evidence/a.txt')
    data = json.loads((acc / 'evidence-index.json').read_text(encoding='utf-8'))
    data['entries'][-1]['artifacts'] = [
        {'path': 'evidence/a.txt', 'sha256': item['sha256_recorded']}]
    (acc / 'evidence-index.json').write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    code, out = _run(module, acc)
    assert code == 1, out
    assert '同时登记为存在与缺失' in out
