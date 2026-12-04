"""goal §11 要求 ↔ 交付包清单对表门的离线用例。"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'check_goal11_requirements.py'

GOAL_ITEMS = [
    '安装产物及 SHA-256',
    '源码/工作树/依赖/知识/模型配置身份清单',
    'F1–F11 与 P01–P12 完成矩阵',
    'Q1–Q8 和 S1–S10 原始证据索引',
    '独立参考与专业评审材料',
    '真实模型调用与费用汇总',
    '迁移/升级/备份恢复记录',
    '使用说明',
    '已知限制',
    '全部问题处理结论',
    '独立审核和用户最终验收引用',
]


def _load():
    spec = importlib.util.spec_from_file_location('check_goal11_requirements', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def mod():
    return _load()


def _goal(extra: str = '') -> str:
    return ('## 11. 最终交付包与 goal 完成判据\n\n至少提交：' + '、'.join(GOAL_ITEMS) + '。' + extra +
            '\n\n同时满足以下条件，才能把整个 goal 标为 complete：\n')


def _checklist(items=None, statuses=None) -> str:
    items = items or GOAL_ITEMS
    statuses = statuses or ['已有'] * len(items)
    lines = ['| # | goal §11 要求 | 状态 | 当前产物 | 缺口 / 说明 |',
             '| --- | --- | --- | --- | --- |']
    for index, (item, status) in enumerate(zip(items, statuses), start=1):
        lines.append(f'| {index} | {item} | **{status}** | `x.json` | 说明 |')
    return '\n'.join(lines) + '\n'


def _write(tmp_path, goal_text='', checklist_text=''):
    goal = tmp_path / 'goal.md'
    checklist = tmp_path / 'checklist.md'
    goal.write_text(goal_text or _goal(), encoding='utf-8')
    checklist.write_text(checklist_text or _checklist(), encoding='utf-8')
    return goal, checklist


def test_normalize_unifies_and_and_dash(mod):
    assert mod.normalize('Q1–Q8 和 S1–S10') == mod.normalize('Q1-Q8 与 S1-S10')
    assert mod.normalize('**已有** `x`') == '已有x'


def test_real_repository_passes(mod):
    problems, facts = mod.check(ROOT)
    assert problems == []
    assert facts['goal_items'] == 11
    assert facts['checklist_rows'] == 11


def test_missing_goal_marker_fails(tmp_path, mod):
    goal, checklist = _write(tmp_path, goal_text='## 11.\n\n没有那句要求。\n')
    problems, _ = mod.check(tmp_path, goal=goal, checklist=checklist)
    assert any('找不到「至少提交：」' in problem for problem in problems)


def test_too_few_goal_items_fails(tmp_path, mod):
    goal, checklist = _write(tmp_path, goal_text=_goal().replace('安装产物及 SHA-256、', ''))
    problems, _ = mod.check(tmp_path, goal=goal, checklist=checklist)
    assert any('必须正好 11 项' in problem for problem in problems)


def test_marker_only_in_wrong_section_fails(tmp_path, mod):
    """e443 裁定 §1 反例 1：§10 里有同一句话、§11 是另一段正文 → 不得认 §10 的列表。"""
    text = (
        '## 10. 当前接续提示\n\n至少提交：' + '、'.join(GOAL_ITEMS) + '。\n\n'
        '## 11. 最终交付包与 goal 完成判据\n\n这里只有判据，没有要求句。\n'
    )
    goal, checklist = _write(tmp_path, goal_text=text)
    problems, _ = mod.check(tmp_path, goal=goal, checklist=checklist)
    assert any('§11 内找不到「至少提交：」' in problem for problem in problems)


def test_both_sides_twelve_items_fails(tmp_path, mod):
    """e443 裁定 §1 反例 2：goal 与清单都增到 12 项，不得因为两边一致就算通过。"""
    grown = GOAL_ITEMS + ['额外的第十二项']
    goal, checklist = _write(
        tmp_path,
        goal_text='## 11. 判据\n\n至少提交：' + '、'.join(grown) + '。\n',
        checklist_text=_checklist(items=grown),
    )
    problems, _ = mod.check(tmp_path, goal=goal, checklist=checklist)
    assert any('必须正好 11 项' in problem for problem in problems)


def test_duplicate_declaration_fails(tmp_path, mod):
    """e443 裁定 §1 反例 3：§11 里再加一句同名列表，重复义务不能被静默忽略。"""
    extra = '\n至少提交：只有一项额外义务。\n'
    goal, checklist = _write(tmp_path, goal_text=_goal(extra))
    problems, _ = mod.check(tmp_path, goal=goal, checklist=checklist)
    assert any('义务声明必须唯一' in problem for problem in problems)


def test_unrelated_header_with_numbered_rows_fails(tmp_path, mod):
    """e443 裁定 §1 反例 4：表头换成无关表、保留同样的编号行 → 不算主表。"""
    body = _checklist().replace('| # | goal §11 要求 | 状态 | 当前产物 | 缺口 / 说明 |',
                                '| # | 备注 | 状态 | 其他 | 说明 |')
    goal, checklist = _write(tmp_path, checklist_text=body)
    problems, _ = mod.check(tmp_path, goal=goal, checklist=checklist)
    assert any('没找到表头为' in problem for problem in problems)


def test_empty_item_from_double_dunhao_fails(tmp_path, mod):
    """e443 裁定 §1 反例 5：一个顿号改成两个，空项不得被静默过滤掉。"""
    text = _goal().replace('安装产物及 SHA-256、', '安装产物及 SHA-256、、', 1)
    goal, checklist = _write(tmp_path, goal_text=text)
    problems, _ = mod.check(tmp_path, goal=goal, checklist=checklist)
    assert any('空项' in problem for problem in problems)


def test_row_count_mismatch_fails(tmp_path, mod):
    goal, checklist = _write(tmp_path, checklist_text=_checklist(items=GOAL_ITEMS[:10]))
    problems, _ = mod.check(tmp_path, goal=goal, checklist=checklist)
    assert any('清单列了 10 项' in problem for problem in problems)


def test_reworded_item_fails(tmp_path, mod):
    broken = list(GOAL_ITEMS)
    broken[5] = '模型调用的花费情况'
    goal, checklist = _write(tmp_path, checklist_text=_checklist(items=broken))
    problems, _ = mod.check(tmp_path, goal=goal, checklist=checklist)
    assert any('第 6 项与 goal 不一致' in problem for problem in problems)


def test_dropped_item_fails(tmp_path, mod):
    shrunk = GOAL_ITEMS[:9] + [GOAL_ITEMS[10]]
    goal, checklist = _write(tmp_path, checklist_text=_checklist(items=shrunk))
    problems, _ = mod.check(tmp_path, goal=goal, checklist=checklist)
    assert any('清单列了 10 项' in problem for problem in problems)


def test_extra_item_fails(tmp_path, mod):
    grown = GOAL_ITEMS + ['额外的第十二项']
    goal, checklist = _write(tmp_path, checklist_text=_checklist(items=grown))
    problems, _ = mod.check(tmp_path, goal=goal, checklist=checklist)
    assert any('清单列了 12 项' in problem for problem in problems)


def test_illegal_status_fails(tmp_path, mod):
    statuses = ['已完成'] + ['已有'] * 10
    goal, checklist = _write(tmp_path, checklist_text=_checklist(statuses=statuses))
    problems, _ = mod.check(tmp_path, goal=goal, checklist=checklist)
    assert any('状态词非法' in problem for problem in problems)


def test_numbering_gap_fails(tmp_path, mod):
    text = _checklist().replace('| 4 |', '| 14 |', 1)
    goal, checklist = _write(tmp_path, checklist_text=text)
    problems, _ = mod.check(tmp_path, goal=goal, checklist=checklist)
    assert any('编号是 14' in problem for problem in problems)


def test_json_out_and_exit_code(tmp_path, mod, monkeypatch, capsys):
    goal, checklist = _write(tmp_path, checklist_text=_checklist(items=GOAL_ITEMS[:10]))
    out = tmp_path / 'sub' / 'goal11.json'
    argv = ['check_goal11_requirements.py', '--root', str(tmp_path), '--goal', str(goal),
            '--checklist', str(checklist), '--json-out', str(out)]
    monkeypatch.setattr(sys, 'argv', argv)
    assert mod.main() == 1
    assert out.is_file()
    assert '"ok": false' in out.read_text(encoding='utf-8')
    assert 'RESULT: FAIL' in capsys.readouterr().out


def test_pass_exit_code(tmp_path, mod, monkeypatch):
    goal, checklist = _write(tmp_path)
    monkeypatch.setattr(sys, 'argv',
                        ['check_goal11_requirements.py', '--root', str(tmp_path),
                         '--goal', str(goal), '--checklist', str(checklist)])
    assert mod.main() == 0
