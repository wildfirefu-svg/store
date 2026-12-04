#!/usr/bin/env python3
"""把 goal §11「至少提交」的 11 项要求与交付包清单逐项对表（e447 按 e443 裁定加固）。

`check_delivery_checklist.py` 核的是清单自身结构；它不看 goal 文件，所以清单可以把某项要求改写、合并、
漏掉而仍然全绿。本检查补这一层对表，并把解析边界收紧到「只能是 §11 那一节、只能是一次声明、只能是 11 项」：

1. **绑定章节**：只在标题为 `## 11` 的那一节里找「至少提交：」。正文别处（例如 §10 的接续提示）出现同一句话
   不算——按 `split(marker, 1)` 全文取第一处的写法会取到错误章节。
2. **唯一声明**：该节内「至少提交：」必须恰好出现一次；同一节里再加一句同名列表即 FAIL（重复义务不能被忽略）。
3. **恰好 11 项、无空项**：按 `、` 切分后必须是 11 个非空项。把 `、` 写成 `、、` 产生的空项不能被静默过滤掉，
   也不能因为「双方都多了一项」而凑成 12 对 12。
4. **清单只认主表**：必须解析到表头为 `| # | goal §11 要求 | 状态 | 当前产物 | 缺口 / 说明 |` 的那张表；
   把表头改成无关表、保留编号行不再算数；出现两张候选主表即 FAIL。
5. **11 行编号 1..11**：行数必须正好 11、编号连续从 1 开始、状态词合法。

只做对表，不评价一项要求是否已满足——那是清单第 3 列与各自的门的事。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOAL = ROOT / 'docs/superpowers/plans/2026-10-22-xuanjizi-software-delivery-harness-goal.md'
CHECKLIST = ROOT / 'docs/acceptance/software-delivery/r13-2026-10-22/delivery-package-checklist.md'
STATUSES = ('已有', '部分', '缺失')
MARKER = '至少提交：'
EXPECTED_ITEMS = 11
SECTION_RE = re.compile(r'^##\s*11[.、．]?\s*\S')
NEXT_SECTION_RE = re.compile(r'^##\s*\d+[.、．]?\s')
HEADER_CELLS = ('#', 'goal §11 要求', '状态', '当前产物')


def _rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def normalize(text: str) -> str:
    """去掉排版差异：空白、反引号、加粗星号，统一连接号与「和/与」。"""
    text = text.replace('**', '').replace('`', '')
    text = re.sub(r'\s+', '', text)
    text = text.replace('–', '-').replace('—', '-').replace('－', '-')
    return text.replace('和', '与')


def _section(text: str, pattern: re.Pattern[str], next_pattern: re.Pattern[str]) -> str | None:
    """取出标题匹配 `pattern` 的那一节正文（到下一个同级标题为止）。"""
    lines = text.split('\n')
    start = None
    for index, line in enumerate(lines):
        if pattern.match(line.strip()):
            start = index + 1
            break
    if start is None:
        return None
    end = len(lines)
    for index in range(start, len(lines)):
        if next_pattern.match(lines[index].strip()):
            end = index
            break
    return '\n'.join(lines[start:end])


def load_goal_items(goal: Path) -> tuple[list[str], list[str]]:
    problems: list[str] = []
    text = goal.read_text(encoding='utf-8')
    body = _section(text, SECTION_RE, NEXT_SECTION_RE)
    if body is None:
        return [], [f'{_rel(goal)}: 找不到 `## 11` 这一节']
    occurrences = body.count(MARKER)
    if occurrences == 0:
        return [], [f'{_rel(goal)}: §11 内找不到「{MARKER}」']
    if occurrences > 1:
        problems.append(f'{_rel(goal)}: §11 内「{MARKER}」出现 {occurrences} 次，义务声明必须唯一')
    sentence = body.split(MARKER, 1)[1].split('。', 1)[0]
    raw_items = sentence.split('、')
    items = [part.strip() for part in raw_items]
    empty = [index for index, part in enumerate(items) if not part]
    if empty:
        problems.append(
            f'{_rel(goal)}: 「至少提交」里有 {len(empty)} 个空项（连续顿号），'
            f'位置 {[i + 1 for i in empty]}')
    items = [part for part in items if part]
    if len(items) != EXPECTED_ITEMS:
        problems.append(f'{_rel(goal)}: 「至少提交」切出 {len(items)} 项，必须正好 {EXPECTED_ITEMS} 项')
    return items, problems


def load_checklist_rows(checklist: Path) -> tuple[list[dict], list[str]]:
    problems: list[str] = []
    lines = checklist.read_text(encoding='utf-8').split('\n')
    tables: list[list[dict]] = []
    current: list[dict] | None = None
    header_ok = False
    for line in lines:
        if not line.startswith('|'):
            if header_ok and current is not None:
                tables.append(current)
                current, header_ok = None, False
            continue
        cells = [cell.strip() for cell in line.strip().strip('|').split('|')]
        if len(cells) < 4:
            continue
        stripped = tuple(cell.replace('**', '').strip() for cell in cells[:4])
        if stripped == HEADER_CELLS:
            header_ok, current = True, []
            continue
        if not header_ok:
            continue
        if cells[0].isdigit() and len(cells) >= 5:
            current.append({
                'num': int(cells[0]),
                'requirement': cells[1],
                'status': cells[2].replace('**', '').strip(),
            })
    if header_ok and current is not None:
        tables.append(current)

    tables = [table for table in tables if table]
    if not tables:
        problems.append(
            f'{_rel(checklist)}: 没找到表头为 `| # | goal §11 要求 | 状态 | 当前产物 |` 的交付主表')
        return [], problems
    if len(tables) > 1:
        problems.append(f'{_rel(checklist)}: 找到 {len(tables)} 张候选交付主表，主表必须唯一')
    rows = tables[0]
    for row in rows:
        if row['status'] not in STATUSES:
            problems.append(f'清单第 {row["num"]} 行状态词非法：{row["status"]!r}')
    if len(rows) != EXPECTED_ITEMS:
        problems.append(f'{_rel(checklist)}: 主表有 {len(rows)} 行，必须正好 {EXPECTED_ITEMS} 行')
    for index, row in enumerate(rows):
        if row['num'] != index + 1:
            problems.append(f'清单第 {index + 1} 项编号是 {row["num"]}')
    return rows, problems


def check(root: Path = ROOT, goal: Path | None = None,
          checklist: Path | None = None) -> tuple[list[str], dict]:
    goal = goal or (root / GOAL.relative_to(ROOT))
    checklist = checklist or (root / CHECKLIST.relative_to(ROOT))
    problems: list[str] = []
    facts: dict = {}

    items, item_problems = load_goal_items(goal)
    problems.extend(item_problems)
    rows, row_problems = load_checklist_rows(checklist)
    problems.extend(row_problems)
    facts['goal_items'] = len(items)
    facts['checklist_rows'] = len(rows)
    if not items or not rows:
        return problems, facts

    if len(rows) != len(items):
        problems.append(f'goal §11 要求 {len(items)} 项，清单列了 {len(rows)} 项')
    for index, (item, row) in enumerate(zip(items, rows)):
        if normalize(item) != normalize(row['requirement']):
            problems.append(
                f'第 {index + 1} 项与 goal 不一致：goal={item!r} 清单={row["requirement"]!r}')
    facts['pairs'] = [{'num': row['num'], 'status': row['status'],
                       'requirement': row['requirement']} for row in rows]
    return problems, facts


def main() -> int:
    parser = argparse.ArgumentParser(description='goal §11 要求 ↔ 交付包清单对表')
    parser.add_argument('--root', default=str(ROOT))
    parser.add_argument('--goal', default='')
    parser.add_argument('--checklist', default='')
    parser.add_argument('--json-out', default='')
    args = parser.parse_args()

    root = Path(args.root)
    try:
        problems, facts = check(
            root,
            goal=Path(args.goal) if args.goal else None,
            checklist=Path(args.checklist) if args.checklist else None,
        )
    except (OSError, ValueError) as exc:
        print(f'RESULT: FAIL (读入失败：{exc})')
        return 2

    payload = {'ok': not problems, 'problems': problems, **facts}
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    for problem in problems:
        print(f'[FAIL] {problem}')
    counts = {status: sum(1 for row in facts.get('pairs', []) if row['status'] == status)
              for status in STATUSES}
    print(f"goal_items={facts.get('goal_items', 0)} checklist_rows={facts.get('checklist_rows', 0)} "
          f"status_counts={counts}")
    if problems:
        print(f'RESULT: FAIL ({len(problems)} issue(s))')
        return 1
    print('RESULT: PASS（goal §11 的 11 项与清单逐项一致）')
    return 0


if __name__ == '__main__':
    sys.exit(main())
