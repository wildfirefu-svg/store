#!/usr/bin/env python3
"""Verify that app.spec declares every module the runtime loads dynamically.

PyInstaller only sees static imports. Modules pulled in through
``api_server._import_tool`` / ``lunar_calendar`` / ``report_to_pdf`` are
invisible to it and silently missing from the frozen build unless they are
listed in ``hiddenimports``. This gate fails when a dynamically loaded local
module is not declared, or when a dependency that the PDF path needs is
excluded.

Usage: python scripts/verify_spec_closure.py
Exit code 0 = closure ok, 1 = missing declarations / illegal excludes.
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = ROOT / 'app.spec'
API = ROOT / 'api_server.py'
REPORT_PDF = ROOT / 'report_to_pdf.py'
PROMPT_ENGINE = ROOT / 'prompt_engine.py'

# D07: the PDF chart path keeps matplotlib/numpy in the frozen build.
REQUIRED_PRESENT = {'matplotlib', 'matplotlib.pyplot', 'numpy'}

# 本地模块来源：仓库根与 `knowledge-base/`。先前只查仓库根，把七个本地模块当成
# 第三方静默跳过，删掉声明仍 PASS（e466 隔离反例：22 个 hiddenimports 通过）。

# r127 构建失败裁定要求保留的七项本地模块（e466 §3）。
REQUIRED_LOCAL = {
    'zeri', 'liunian_calendar', 'name_analysis', 'name_wuxing_data',
    'case_retrieval', 'bazi_kb', 'hehun',
}


def _local_module_path(name: str, root: Path = ROOT) -> Path | None:
    """本地模块的实际来源文件；找不到才算第三方/标准库，跳过。"""
    for directory in (root, root / 'knowledge-base'):
        candidate = directory / f'{name}.py'
        if candidate.is_file():
            return candidate
    return None


def _literal_names(node: ast.AST | None) -> set[str] | None:
    """字面量列表/元组里的字符串；不是字面量返回 None（未核，不能当空集）。"""
    if not isinstance(node, (ast.List, ast.Tuple)):
        return None
    return {e.value for e in node.elts if isinstance(e, ast.Constant) and isinstance(e.value, str)}


def _spec_lists(text: str) -> tuple[set[str], set[str], list[str]]:
    """只认真正被 `Analysis(...)` 消费的声明。

    e467 §3：原先用 `ast.walk()` 收集**任何**同名关键字，别处一个无关调用带上
    `hiddenimports=['zeri']` 就能替搜不到声明的 Analysis 蒙混过关。这里绑定唯一
    顶层 `Analysis(...)` 调用；找不到、多于一个、或参数不是字面量，都报「未核」。
    """
    problems: list[str] = []
    tree = ast.parse(text)
    calls = [
        node.value
        for node in tree.body
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call)
        and isinstance(node.value.func, ast.Name) and node.value.func.id == 'Analysis'
    ]
    if not calls:
        return set(), set(), ["找不到顶层 `Analysis(...)` 调用：无法绑定 hiddenimports/excludes（未核）"]
    if len(calls) > 1:
        return set(), set(), [f"发现 {len(calls)} 个 `Analysis(...)` 调用：无法确定声明归属（未核）"]
    hidden: set[str] = set()
    excludes: set[str] = set()
    for keyword in calls[0].keywords:
        if keyword.arg not in ('hiddenimports', 'excludes'):
            continue
        values = _literal_names(keyword.value)
        target = hidden if keyword.arg == 'hiddenimports' else excludes
        if values is None:
            problems.append(f"`Analysis(...)` 的 {keyword.arg} 不是字面量列表：无法静态核验（未核）")
            continue
        target.update(values)
    return hidden, excludes, problems


def _import_tool_modules(text: str) -> set[str]:
    """Modules passed to _import_tool('name', 'file.py') or similar lazy helpers."""
    found: set[str] = set()
    tree = ast.parse(text)
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == '_import_tool':
            if node.args and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
                found.add(node.args[0].value)
    return found


def _spec_literal_modules(text: str) -> set[str]:
    """Modules loaded through importlib spec_from_file_location(..., 'x.py')."""
    found: set[str] = set()
    for match in re.finditer(r"spec_from_file_location\(\s*['\"]([\w.]+)['\"]", text):
        name = match.group(1)
        if not name.startswith('.'):
            found.add(name)
    for match in re.finditer(r"['\"](\w+)\.py['\"]", text):
        found.add(match.group(1))
    return found


def evaluate(spec: Path, root: Path = ROOT) -> list[str]:
    """返回问题清单；`root` 可指向隔离副本，便于用「删掉七项声明」的 spec 复验反例。"""
    if not spec.is_file():
        return [f'missing {spec}']
    hidden, excludes, problems = _spec_lists(spec.read_text(encoding='utf-8'))

    def _read(path: Path) -> str:
        return path.read_text(encoding='utf-8') if path.is_file() else ''

    dynamic = set()
    dynamic |= _import_tool_modules(_read(root / 'api_server.py'))
    dynamic |= _spec_literal_modules(_read(root / 'api_server.py'))
    dynamic |= _spec_literal_modules(_read(root / 'report_to_pdf.py'))
    dynamic |= _spec_literal_modules(_read(root / 'prompt_engine.py'))
    # 'api_server' itself imports these lazily by bare name in _import_tool calls
    for name in sorted(dynamic):
        if _local_module_path(name, root) is None:
            continue  # third-party or stdlib, out of scope
        if name not in hidden:
            problems.append(f'dynamic module {name!r} missing from hiddenimports')

    # 动态加载看不出这七项时也必须声明（r127 裁定口径），并且要能找到本地来源。
    for name in sorted(REQUIRED_LOCAL):
        source = _local_module_path(name, root)
        if source is None:
            problems.append(f'required local module {name!r} 在仓库根与 knowledge-base/ 里找不到 .py')
        elif name not in hidden:
            problems.append(f'required local module {name!r} ({source.parent.name}/{source.name}) missing from hiddenimports')

    for name in sorted(REQUIRED_PRESENT):
        if name in excludes:
            problems.append(f'{name!r} is excluded but required by the PDF chart path')

    must_have = {'report_to_pdf', 'chart_to_image'}
    for name in sorted(must_have):
        if name not in hidden:
            problems.append(f'{name!r} missing from hiddenimports')

    return problems


def main() -> int:
    spec = Path(sys.argv[1]) if len(sys.argv) > 1 else SPEC
    problems = evaluate(spec)
    if problems:
        for problem in problems:
            print(f'[FAIL] {problem}')
        print(f'=== SUMMARY: {len(problems)} problem(s)')
        print(f'RESULT: FAIL ({len(problems)} problem(s))')
        return 1
    hidden, _, _ = _spec_lists(spec.read_text(encoding='utf-8'))
    print(f'[PASS] hiddenimports={len(hidden)} modules, dynamic closure declared, PDF deps present')
    print('=== SUMMARY: ALL PASS')
    print('RESULT: PASS (0 problem(s))')
    return 0


if __name__ == '__main__':
    sys.exit(main())
