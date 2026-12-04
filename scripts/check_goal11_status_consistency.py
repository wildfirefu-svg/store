#!/usr/bin/env python3
"""goal §11 的 11 项在两份文档里的状态必须逐项一致（e454，2026-11-19）。

`check_goal11_requirements.py` 只核对「goal 的 11 句要求」与清单**文字**逐项相同，
`check_delivery_checklist.py` / `check_goal11_matrix.py` 各自核**自己那份**文档的行数、
编号与路径。没有人比较两份文档给同一项写下的状态，于是可以出现：

    matrix  第 1 项「部分（本机闭环）」   checklist 第 1 项「已有」
    matrix  第 10 项「已具备」            checklist 第 10 项「部分」

两份各自都「4 / 6 / 1」，合计数字还能对上——因为**换了哪几项凑成 4 而已**。合计一致不代表
逐项一致，本门补这一层：

1. 两份文档都必须给出 1..11 的编号行（缺行、重号即 FAIL）；
2. 状态词必须落在词表内，并按口径归一：`已具备`/`已有` → 已有，`缺`/`缺失` → 缺失，
   `部分（…）` 的括注不影响判定；
3. 同一编号在两份文档里的归一值必须相同；
4. 任何文档正文里写死的合计（如「已有 4 / 部分 6 / 缺失 1」）必须等于逐行统计值——
   合计是结论，不能比行更权威。

只做一致性，不判断某项到底该是哪个状态；状态本身归裁定。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACC = ROOT / 'docs/acceptance/software-delivery/r13-2026-10-22'
MATRIX = ACC / 'goal-11-deliverable-matrix.md'
CHECKLIST = ACC / 'delivery-package-checklist.md'
DIVERGENCES = ACC / 'goal11-status-divergences.md'
REGISTRY = ACC / 'residue-registry.json'
EXPECTED_ITEMS = 11

CANON = {
    '已有': '已有', '已具备': '已有', '具备': '已有',
    '部分': '部分', '不完整': '部分',
    '缺失': '缺失', '缺': '缺失', '无': '缺失',
}
STATUS_WORD_RE = re.compile(r'^(已有|已具备|具备|部分|不完整|缺失|缺|无)(?:（[^）]*）)?$')
TOTAL_RE = re.compile(r'(?:已有|已具备)\s*(\d+)\s*[/／、]\s*部分\s*(\d+)\s*[/／、]\s*(?:缺失|缺)\s*(\d+)')


def _rel(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def canonical_status(cell: str) -> str | None:
    """状态单元格 → 归一值；不认识时返回 None。"""
    text = cell.replace('**', '').strip()
    if not STATUS_WORD_RE.match(text):
        return None
    return CANON[text.split('（', 1)[0].strip()]


def parse_rows(text: str, header: tuple[str, str, str]) -> tuple[dict[int, str], dict[int, str], list[str]]:
    """只解析表头为 `header` 的那张表 → (编号 → 归一状态, 编号 → 原始单元格, problems)。

    `header` 用前三个单元格（如 `('#', '交付物', '状态')`），避免误吃同一文档里的其它编号表
    （清单的 5 条完成判据表也是 1..5，混进来会报「编号重复」）。
    """
    statuses: dict[int, str] = {}
    raw: dict[int, str] = {}
    problems: list[str] = []
    in_table = False
    for line in text.split('\n'):
        if not line.startswith('|'):
            in_table = False
            continue
        cells = [cell.replace('**', '').strip() for cell in line.strip().strip('|').split('|')]
        if len(cells) >= 3 and tuple(cells[:3]) == header:
            in_table = True
            continue
        if not in_table or len(cells) < 3 or not cells[0].isdigit():
            continue
        num = int(cells[0])
        if num in statuses:
            problems.append(f'编号 {num} 重复出现')
            continue
        status = canonical_status(cells[2])
        if status is None:
            problems.append(f'第 {num} 项状态词非法：{cells[2]!r}')
            continue
        statuses[num] = status
        raw[num] = cells[2].strip()
    if not statuses and not problems:
        problems.append(f'没找到表头为 {header} 的主表')
    return statuses, raw, problems


def parse_totals(text: str) -> list[tuple[int, int, int]]:
    """正文（非表格行）里写死的合计（已有/部分/缺失）。

    只扫非表格行：表格行里的数字往往说的是**别的**矩阵（例如第 3 项正文里的
    「F1–F11 已有 2 / 部分 8 / 缺失 1」），拿它来核 §11 合计必然误报。
    """
    totals: list[tuple[int, int, int]] = []
    for line in text.split('\n'):
        if line.startswith('|'):
            continue
        totals.extend((int(a), int(b), int(c)) for a, b, c in TOTAL_RE.findall(line))
    return totals


def count(statuses: dict[int, str]) -> dict[str, int]:
    return {name: sum(1 for value in statuses.values() if value == name)
            for name in ('已有', '部分', '缺失')}



def load_declared(path: Path) -> tuple[dict[int, tuple[str, str, str]], list[str]]:
    """已声明的状态分歧 → ({编号: (matrix 状态, checklist 状态, 残留号)}, problems)。

    分歧不能靠「两份都 4/6/1」蒙过去，也不允许一条都没有就静默：每条必须在
    `goal11-status-divergences.md` 里具名（哪一项、两边各是什么、归属哪条残留）。
    """
    declared: dict[int, tuple[str, str, str]] = {}
    problems: list[str] = []
    if not path.is_file():
        return declared, problems
    header_seen = False
    for line in path.read_text(encoding='utf-8').split('\n'):
        if not line.startswith('|'):
            header_seen = False
            continue
        cells = [cell.replace('**', '').strip() for cell in line.strip().strip('|').split('|')]
        if len(cells) >= 5 and tuple(cells[:4]) == ('#', 'matrix 状态', 'checklist 状态', '残留'):
            header_seen = True
            continue
        if not header_seen or len(cells) < 5 or not cells[0].isdigit():
            continue
        num = int(cells[0])
        if num in declared:
            problems.append(f'第 {num} 项的分歧声明重复')
            continue
        declared[num] = (cells[1], cells[2], cells[3])
    return declared, problems


def open_residues(root: Path) -> set[str]:
    registry = root / REGISTRY.relative_to(ROOT)
    if not registry.is_file():
        return set()
    data = json.loads(registry.read_text(encoding='utf-8'))
    items = data.get('items') if isinstance(data, dict) else None
    if not isinstance(items, list):
        return set()
    return {str(i.get('id')) for i in items
            if isinstance(i, dict) and str(i.get('status', '')).lower() == 'open'}


def check(root: Path = ROOT) -> tuple[list[str], dict]:
    acc = root / ACC.relative_to(ROOT)
    paths = {
        'matrix': (acc / MATRIX.name, ('#', '交付物', '状态')),
        'checklist': (acc / CHECKLIST.name, ('#', 'goal §11 要求', '状态')),
    }
    problems: list[str] = []
    facts: dict = {'docs': {}}

    texts: dict[str, str] = {}
    parsed: dict[str, dict[int, str]] = {}
    for key, (path, header) in paths.items():
        if not path.is_file():
            problems.append(f'{_rel(path, root)}: 文件不存在')
            continue
        text = path.read_text(encoding='utf-8')
        texts[key] = text
        statuses, raw, row_problems = parse_rows(text, header)
        problems.extend(f'{_rel(path, root)}: {p}' for p in row_problems)
        parsed[key] = statuses
        facts['docs'][key] = {'rows': len(statuses), 'counts': count(statuses), 'raw': raw}
        missing = [n for n in range(1, EXPECTED_ITEMS + 1) if n not in statuses]
        if missing:
            problems.append(f'{_rel(path, root)}: 缺第 {missing} 项')
        if len(statuses) != EXPECTED_ITEMS:
            problems.append(
                f'{_rel(path, root)}: 解析到 {len(statuses)} 项，必须正好 {EXPECTED_ITEMS} 项')
        for total in parse_totals(text):
            got = count(statuses)
            if total != (got['已有'], got['部分'], got['缺失']):
                problems.append(
                    f'{_rel(path, root)}: 正文写死合计 {total[0]}/{total[1]}/{total[2]} 与逐行统计 '
                    f"{got['已有']}/{got['部分']}/{got['缺失']} 不符")

    if 'matrix' in parsed and 'checklist' in parsed:
        left, right = parsed['matrix'], parsed['checklist']
        diverged = []
        for num in range(1, EXPECTED_ITEMS + 1):
            if num not in left or num not in right:
                continue
            if left[num] != right[num]:
                diverged.append(num)
        facts['diverged_items'] = diverged
        facts['matrix_counts'] = facts['docs']['matrix']['counts']
        facts['checklist_counts'] = facts['docs']['checklist']['counts']
        declared, declared_problems = load_declared(acc / DIVERGENCES.name)
        problems.extend(declared_problems)
        opens = open_residues(root)
        for num, (left_status, right_status, residue) in sorted(declared.items()):
            if num not in left or num not in right:
                continue
            live = (left[num], right[num])
            if live != (left_status, right_status):
                problems.append(
                    f'第 {num} 项的分歧声明已过期：声明 matrix={left_status!r} '
                    f'checklist={right_status!r}，实际 matrix={live[0]!r} checklist={live[1]!r}')
            if residue not in opens:
                problems.append(f'第 {num} 项的分歧声明指向的残留 {residue} 不在 open 清单里')
        undeclared = [n for n in diverged if n not in declared]
        declared_live = [n for n in diverged if n in declared]
        facts['declared_divergences'] = declared_live
        facts['undeclared_divergences'] = undeclared
        for num in undeclared:
            problems.append(
                f'第 {num} 项状态分歧未声明：只写在两份文档里，没有进 '
                f'{DIVERGENCES.name}（matrix={left[num]!r}（原文 '
                f'{facts["docs"]["matrix"]["raw"][num]!r}） checklist={right[num]!r}（原文 '
                f'{facts["docs"]["checklist"]["raw"][num]!r}））')
    return problems, facts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='goal §11 两份文档的逐项状态一致性')
    parser.add_argument('--root', default=str(ROOT))
    parser.add_argument('--json-out', default='')
    args = parser.parse_args(argv)

    root = Path(args.root)
    try:
        problems, facts = check(root)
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
    matrix_counts = facts.get('matrix_counts', {})
    checklist_counts = facts.get('checklist_counts', {})
    print(
        f"matrix={matrix_counts.get('已有', 0)}/{matrix_counts.get('部分', 0)}/{matrix_counts.get('缺失', 0)} "
        f"checklist={checklist_counts.get('已有', 0)}/{checklist_counts.get('部分', 0)}/"
        f"{checklist_counts.get('缺失', 0)} divergent={len(facts.get('diverged_items', []))} "
        f"declared={len(facts.get('declared_divergences', []))}")
    if problems:
        print(f'RESULT: FAIL ({len(problems)} issue(s))')
        return 1
    diverged = facts.get('diverged_items', [])
    if diverged:
        print(f'RESULT: PASS（{len(diverged)} 项分歧均已登记在 {DIVERGENCES.name}；'
              '正文合计与逐行统计一致，未发现未声明分歧）')
    else:
        print('RESULT: PASS（两份文档 11 项状态逐项一致，正文合计与逐行统计一致）')
    return 0


if __name__ == '__main__':
    sys.exit(main())
