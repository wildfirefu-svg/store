"""`check_goal11_status_consistency.py` 的隔离夹具（e454）。"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    'check_goal11_status_consistency', ROOT / 'scripts/check_goal11_status_consistency.py')
mod = importlib.util.module_from_spec(_spec)
assert _spec and _spec.loader
sys.modules.setdefault('check_goal11_status_consistency', mod)
_spec.loader.exec_module(mod)

ACC_REL = Path('docs/acceptance/software-delivery/r13-2026-10-22')
MATRIX_HEADER = '| # | 交付物 | 状态 | 实体 | 缺口 |\n|---|---|---|---|---|\n'
CHECK_HEADER = ('| # | goal §11 要求 | 状态 | 当前产物 | 缺口 / 说明 |\n'
                '|---|---|---|---|---|\n')

STATUSES = ['已有', '部分', '部分', '部分', '部分', '部分', '已有', '已有', '已有', '部分', '缺失']


def _matrix_rows(statuses: list[str]) -> str:
    lines = []
    for index, status in enumerate(statuses, 1):
        lines.append(f'| {index} | 要求 {index} | {status} | 实体 {index} | 缺口 {index} |')
    return '\n'.join(lines) + '\n'


def _checklist_rows(statuses: list[str]) -> str:
    lines = []
    for index, status in enumerate(statuses, 1):
        lines.append(f'| {index} | 要求 {index} | **{status}** | 实体 {index} | 缺口 {index} |')
    return '\n'.join(lines) + '\n'


def _write(tmp_path: Path, matrix_body: str, checklist_body: str,
           matrix_head: str = '', checklist_head: str = '') -> Path:
    acc = tmp_path / ACC_REL
    acc.mkdir(parents=True, exist_ok=True)
    (acc / 'goal-11-deliverable-matrix.md').write_text(
        '# 矩阵\n\n' + (matrix_head or '') + MATRIX_HEADER + matrix_body + '\n', encoding='utf-8')
    (acc / 'delivery-package-checklist.md').write_text(
        '# 清单\n\n' + (checklist_head or '') + CHECK_HEADER + checklist_body + '\n', encoding='utf-8')
    return tmp_path


def _write_divergences(tmp_path: Path, rows: list[tuple[int, str, str, str]]) -> None:
    acc = tmp_path / ACC_REL
    body = '| # | matrix 状态 | checklist 状态 | 残留 | 说明 |\n|---|---|---|---|---|\n'
    for num, left, right, residue in rows:
        body += f'| {num} | {left} | {right} | {residue} | 说明 |\n'
    (acc / 'goal11-status-divergences.md').write_text(body, encoding='utf-8')


def _write_registry(tmp_path: Path, statuses: dict[str, str]) -> None:
    import json
    acc = tmp_path / ACC_REL
    data = {'items': [{'id': k, 'status': v} for k, v in statuses.items()]}
    (acc / 'residue-registry.json').write_text(json.dumps(data), encoding='utf-8')


def test_identical_statuses_pass(tmp_path):
    root = _write(tmp_path, _matrix_rows(STATUSES), _checklist_rows(STATUSES))
    problems, facts = mod.check(root)
    assert problems == []
    assert facts['diverged_items'] == []
    assert facts['matrix_counts'] == {'已有': 4, '部分': 6, '缺失': 1}


def test_same_totals_but_different_items_fails(tmp_path):
    """两份都 4/6/1，但凑成 4 的项不同——合计一致掩盖逐项不一致。"""
    matrix = ['部分', '部分', '部分', '部分', '部分', '部分', '已有', '已有', '已有', '已有', '缺失']
    checklist = list(STATUSES)
    root = _write(tmp_path, _matrix_rows(matrix), _checklist_rows(checklist))
    problems, facts = mod.check(root)
    assert facts['matrix_counts'] == facts['checklist_counts'] == {'已有': 4, '部分': 6, '缺失': 1}
    assert facts['diverged_items'] == [1, 10]
    assert any('第 1 项状态分歧未声明' in p for p in problems)
    assert any('第 10 项状态分歧未声明' in p for p in problems)


def test_declared_divergence_with_open_residue_passes(tmp_path):
    matrix = ['部分', '部分', '部分', '部分', '部分', '部分', '已有', '已有', '已有', '已有', '缺失']
    root = _write(tmp_path, _matrix_rows(matrix), _checklist_rows(STATUSES))
    _write_registry(tmp_path, {'R-34': 'open'})
    _write_divergences(tmp_path, [(1, '部分', '已有', 'R-34'), (10, '已有', '部分', 'R-34')])
    problems, facts = mod.check(root)
    assert problems == []
    assert facts['declared_divergences'] == [1, 10]
    assert facts['undeclared_divergences'] == []


def test_undeclared_third_divergence_fails(tmp_path):
    matrix = ['部分', '部分', '部分', '部分', '部分', '部分', '已有', '已有', '已有', '已有', '缺失']
    matrix[2] = '已有'
    root = _write(tmp_path, _matrix_rows(matrix), _checklist_rows(STATUSES))
    _write_registry(tmp_path, {'R-34': 'open'})
    _write_divergences(tmp_path, [(1, '部分', '已有', 'R-34'), (10, '已有', '部分', 'R-34')])
    problems, facts = mod.check(root)
    assert facts['undeclared_divergences'] == [3]
    assert any('第 3 项状态分歧未声明' in p for p in problems)


def test_stale_declaration_fails(tmp_path):
    matrix = ['部分', '部分', '部分', '部分', '部分', '部分', '已有', '已有', '已有', '已有', '缺失']
    root = _write(tmp_path, _matrix_rows(matrix), _checklist_rows(STATUSES))
    _write_registry(tmp_path, {'R-34': 'open'})
    _write_divergences(tmp_path, [(1, '缺失', '已有', 'R-34'), (10, '已有', '部分', 'R-34')])
    problems, _ = mod.check(root)
    assert any('分歧声明已过期' in p for p in problems)


def test_declared_residue_must_be_open(tmp_path):
    matrix = ['部分', '部分', '部分', '部分', '部分', '部分', '已有', '已有', '已有', '已有', '缺失']
    root = _write(tmp_path, _matrix_rows(matrix), _checklist_rows(STATUSES))
    _write_registry(tmp_path, {'R-34': 'resolved'})
    _write_divergences(tmp_path, [(1, '部分', '已有', 'R-34'), (10, '已有', '部分', 'R-34')])
    problems, _ = mod.check(root)
    assert any('不在 open 清单里' in p for p in problems)


def test_status_synonyms_are_not_divergence(tmp_path):
    matrix = list(STATUSES)
    checklist = list(STATUSES)
    matrix[0] = '已具备'
    matrix[10] = '缺'
    checklist[0] = '已有'
    checklist[10] = '缺失'
    matrix[2] = '部分（本机闭环）'
    root = _write(tmp_path, _matrix_rows(matrix), _checklist_rows(checklist))
    problems, _ = mod.check(root)
    assert problems == []


def test_missing_row_fails(tmp_path):
    root = _write(tmp_path, _matrix_rows(STATUSES[:-1]), _checklist_rows(STATUSES))
    problems, _ = mod.check(root)
    assert any('必须正好 11 项' in p for p in problems)


def test_illegal_status_word_fails(tmp_path):
    matrix = list(STATUSES)
    matrix[3] = '差不多'
    root = _write(tmp_path, _matrix_rows(matrix), _checklist_rows(STATUSES))
    problems, _ = mod.check(root)
    assert any('状态词非法' in p for p in problems)


def test_duplicate_number_fails(tmp_path):
    body = _matrix_rows(STATUSES)
    body += '| 1 | 要求 1 | 已有 | 实体 | 缺口 |\n'
    root = _write(tmp_path, body, _checklist_rows(STATUSES))
    problems, _ = mod.check(root)
    assert any('重复出现' in p for p in problems)


def test_other_numbered_table_is_ignored(tmp_path):
    """清单的 5 条完成判据表也是 1..5；混进主表解析会误报「编号重复」。"""
    extra = ('\n| # | 完成判据 | 状态 | 证据 |\n|---|---|---|---|\n'
             '| 1 | 判据一 | 已有 | e1 |\n| 2 | 判据二 | 部分 | e2 |\n')
    root = _write(tmp_path, _matrix_rows(STATUSES), _checklist_rows(STATUSES) + extra)
    problems, facts = mod.check(root)
    assert problems == []
    assert facts['docs']['checklist']['rows'] == 11


def test_prose_totals_must_match_rows(tmp_path):
    root = _write(tmp_path, _matrix_rows(STATUSES), _checklist_rows(STATUSES),
                  matrix_head='- 合计：已有 2 / 部分 8 / 缺失 1\n')
    problems, _ = mod.check(root)
    assert any('正文写死合计 2/8/1' in p for p in problems)


def test_totals_inside_table_rows_are_ignored(tmp_path):
    """第 3 项正文里的「F1–F11 已有 2 / 部分 8 / 缺失 1」说的是别的矩阵。"""
    matrix = list(STATUSES)
    body = _matrix_rows(matrix).replace(
        '| 实体 3 |', '| F1–F11 已有 2 / 部分 8 / 缺失 1 |', 1)
    root = _write(tmp_path, body, _checklist_rows(STATUSES))
    problems, _ = mod.check(root)
    assert problems == []


def test_main_exit_codes(tmp_path, capsys):
    root = _write(tmp_path, _matrix_rows(STATUSES), _checklist_rows(STATUSES))
    assert mod.main(['--root', str(root)]) == 0
    assert 'RESULT: PASS' in capsys.readouterr().out

    bad = list(STATUSES)
    bad[0] = '缺失'
    root = _write(tmp_path / 'bad', _matrix_rows(bad), _checklist_rows(STATUSES))
    assert mod.main(['--root', str(root)]) == 1
    assert 'RESULT: FAIL' in capsys.readouterr().out


def test_missing_document_fails(tmp_path):
    acc = tmp_path / ACC_REL
    acc.mkdir(parents=True, exist_ok=True)
    (acc / 'goal-11-deliverable-matrix.md').write_text(MATRIX_HEADER + _matrix_rows(STATUSES),
                                                       encoding='utf-8')
    problems, _ = mod.check(tmp_path)
    assert any('文件不存在' in p for p in problems)


@pytest.mark.parametrize('cell, expected', [
    ('已有', '已有'), ('**部分**', '部分'), ('部分（本机闭环）', '部分'),
    ('已具备', '已有'), ('缺', '缺失'), ('缺失', '缺失'), ('差不多', None),
])
def test_canonical_status(cell, expected):
    assert mod.canonical_status(cell) == expected
