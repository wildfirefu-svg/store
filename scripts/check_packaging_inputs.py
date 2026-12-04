#!/usr/bin/env python3
"""打包输入义务检查（不执行构建）。

裁定 `2026-11-17-codex-r135-build-failure-adjudication.md` §3.2 要求：只为模块收集
修正 `app.spec` 的搜索路径，按实际文件来源绑定那七项 `Hidden import ... not found`，
并做**不执行构建**的解析/义务检查；不得靠删除 `hiddenimports` 消掉错误。

因此本脚本只做静态解析与文件存在性核对：

1. `app.spec` 的 `Analysis(...)` 入口必须是 `desktop_app.py`；
2. `pathex` 必须同时含仓库根与 `knowledge-base`；
3. 七项（`zeri`/`liunian_calendar`/`name_analysis`/`name_wuxing_data`/
   `case_retrieval`/`bazi_kb`/`hehun`）必须仍在 `hiddenimports` 里，且各自能在
   `knowledge-base/` 找到真实源码文件；
4. `datas` 仍保留 `templates`/`static`/`knowledge-base`/`prompts`；
5. `desktop_app.py` 仍有真实的 `from api_server import app`。

FAIL 时给出具体缺项；`RESULT:` 行供门禁电池解析。
"""
from __future__ import annotations

import argparse
import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SPEC = Path('app.spec')
ENTRY = Path('desktop_app.py')
KB = Path('knowledge-base')

#: r127 构建日志里的七项 `Hidden import ... not found`。
SEVEN = (
    'zeri',
    'liunian_calendar',
    'name_analysis',
    'name_wuxing_data',
    'case_retrieval',
    'bazi_kb',
    'hehun',
)

REQUIRED_DATAS = ('templates', 'static', 'knowledge-base', 'prompts')


def _const(node: ast.AST, env: dict):
    """受限静态求值：只接受字面量、已绑定名称、Path(...)/str(...) 与路径拼接。

    裁定 `2026-11-18-codex-e429-adjudication.md` §2 要求移除任意 `eval`：
    这里的表达式**一律不执行**，属性访问/下标/方法调用/推导式/格式化字符串全部拒绝，
    所以 `Path('x').write_text('probe')` 这类带副作用的写法会在解析阶段被判 FAIL。
    """
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        if node.id not in env:
            raise ValueError(f'未绑定的名称 {node.id!r}')
        return env[node.id]
    if isinstance(node, ast.Call):
        if node.keywords or len(node.args) != 1:
            raise ValueError('只接受单参数调用 Path(x) / str(x)')
        func = node.func
        if not (isinstance(func, ast.Name) and func.id in ('Path', 'str')):
            raise ValueError('不接受该调用（只允许 Path(x) / str(x)）')
        value = _const(node.args[0], env)
        return Path(value) if func.id == 'Path' else str(value)
    if isinstance(node, ast.BinOp):
        left, right = _const(node.left, env), _const(node.right, env)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Div):
            return Path(left) / right
        raise ValueError('不支持的运算符（只允许 + 与路径拼接 /）')
    if isinstance(node, ast.List):
        return [_const(item, env) for item in node.elts]
    if isinstance(node, ast.Tuple):
        return tuple(_const(item, env) for item in node.elts)
    raise ValueError(
        f'不支持的表达式 {type(node).__name__}（只接受字面量、Path/str、路径拼接与列表/元组）')


def _declared_root(tree: ast.Module):
    """取 spec 里 `root = Path(...)` 的真实声明；没有可解释声明时返回 None。"""
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign):
            targets = [t for t in stmt.targets if isinstance(t, ast.Name)]
            if any(t.id == 'root' for t in targets):
                return _const(stmt.value, {})
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name) \
                and stmt.target.id == 'root' and stmt.value is not None:
            return _const(stmt.value, {})
    return None


def _analysis_call(tree: ast.Module) -> ast.Call:
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id == 'Analysis':
            return node
    raise ValueError('app.spec 里没有 Analysis(...) 调用')


def _kwarg(call: ast.Call, name: str) -> ast.AST | None:
    for kw in call.keywords:
        if kw.arg == name:
            return kw.value
    return None


def check(root: Path = ROOT) -> tuple[list[str], dict]:
    problems: list[str] = []
    facts: dict = {}

    spec = root / SPEC
    if not spec.is_file():
        return [f'缺少 {SPEC.as_posix()}'], facts

    try:
        tree = ast.parse(spec.read_text(encoding='utf-8'), filename=str(spec))
    except SyntaxError as exc:
        return [f'app.spec 语法错误：{exc}'], facts
    try:
        call = _analysis_call(tree)
    except ValueError as exc:
        return [str(exc)], facts

    # 0. 绑定 spec 自己声明的 root：不虚构默认值，解释不了就 FAIL
    try:
        declared = _declared_root(tree)
    except ValueError as exc:
        return [f'app.spec 的 root 声明不可解释：{exc}'], facts
    if declared is None:
        return ['app.spec 没有可解释的 `root = ...` 声明，无法绑定真实输入'
                '（不用虚构默认 root 继续校验）'], facts
    spec_base = root / Path(declared)
    env = {'root': Path(declared)}
    facts['spec_root'] = Path(declared).as_posix()

    def ev(node: ast.AST, label: str):
        try:
            return _const(node, env)
        except ValueError as exc:
            problems.append(f'{label} 不可解析：{exc}')
            return None

    # 1. 入口脚本
    if not call.args:
        problems.append('Analysis(...) 没有位置参数（入口脚本）')
        scripts: list[str] = []
    else:
        value = ev(call.args[0], 'Analysis 入口脚本')
        scripts = list(value) if isinstance(value, list) else ([] if value is None else [value])
    facts['scripts'] = scripts
    if scripts != ['desktop_app.py']:
        problems.append(f'Analysis 入口应为 [\'desktop_app.py\']，实际 {scripts!r}')
    if not (root / ENTRY).is_file():
        problems.append('缺少 desktop_app.py')

    # 2. pathex 必须含 spec root 与它下面的 knowledge-base
    pathex_node = _kwarg(call, 'pathex')
    pathex: list[str] = []
    if pathex_node is None:
        problems.append('Analysis(...) 没有 pathex')
    else:
        value = ev(pathex_node, 'pathex')
        if value is not None:
            try:
                pathex = [Path(item).as_posix() for item in value]
            except TypeError as exc:
                problems.append(f'pathex 不是路径列表：{exc}')
    facts['pathex'] = pathex
    root_entry = Path(declared).as_posix()
    kb_entry = (Path(declared) / KB).as_posix()
    for need in (root_entry, kb_entry):
        if need not in pathex:
            problems.append(f'pathex 缺少 {need!r}（七项 hidden import 在 spec root 下的 '
                            'knowledge-base/ 里）')

    # 3. 七项 hiddenimports 保留且能在 spec 声明的 root 下定位到源码
    hidden_node = _kwarg(call, 'hiddenimports')
    hidden: list[str] = []
    if hidden_node is None:
        problems.append('Analysis(...) 没有 hiddenimports')
    else:
        value = ev(hidden_node, 'hiddenimports')
        if value is not None:
            hidden = list(value)
    facts['hiddenimports_count'] = len(hidden)
    missing_hidden = [m for m in SEVEN if m not in hidden]
    if missing_hidden:
        problems.append(f'hiddenimports 缺项（不得靠删除消错）：{missing_hidden}')

    facts['module_sources'] = {}
    for module in SEVEN:
        source = None
        for cand in (spec_base / KB / f'{module}.py',
                     spec_base / KB / module / '__init__.py'):
            if cand.is_file():
                try:
                    source = cand.relative_to(root).as_posix()
                except ValueError:
                    source = cand.as_posix()
                break
        facts['module_sources'][module] = source
        if source is None:
            problems.append(
                f'{module} 在 spec root（{Path(declared).as_posix()}）下的 knowledge-base/ '
                '找不到源码：真实 root 偏移会让这项义务不可达')
        elif kb_entry not in pathex:
            problems.append(f'{module} 有源码但 pathex 没指到 {kb_entry!r}，Analysis 仍找不到')

    # 4. datas 关键目录（相对 spec root 必须真实存在）
    datas_node = _kwarg(call, 'datas')
    datalist: list[tuple] = []
    if datas_node is None:
        problems.append('Analysis(...) 没有 datas')
    else:
        value = ev(datas_node, 'datas')
        if value is not None:
            datalist = [tuple(x) for x in value if isinstance(x, (list, tuple))]
            if len(datalist) != len(value):
                problems.append('datas 含非二元组元素（不可解释的声明）')
    facts['datas'] = [list(x) for x in datalist]
    kept = {str(src) for src, *_ in datalist}
    for need in REQUIRED_DATAS:
        if need not in kept:
            problems.append(f'datas 缺少 {need!r}')
        elif not (spec_base / need).exists():
            problems.append(f'datas 声明的 {need!r} 在 spec root（{Path(declared).as_posix()}）'
                            '下不存在')

    # 5. 入口脚本真的导入 api_server
    entry = root / ENTRY
    if entry.is_file():
        tree = ast.parse(entry.read_text(encoding='utf-8'), filename=str(entry))
        imported = any(
            isinstance(node, ast.ImportFrom) and node.module == 'api_server'
            and any(alias.name == 'app' for alias in node.names)
            for node in ast.walk(tree)
        )
        facts['entry_imports_api_server'] = imported
        if not imported:
            problems.append('desktop_app.py 缺少 `from api_server import app`（注释不算）')

    return problems, facts


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="打包输入义务检查（只读，不执行构建）")
    ap.add_argument('--root', type=Path, default=ROOT)
    ap.add_argument('--json-out', type=Path, default=None)
    args = ap.parse_args(argv)

    problems, facts = check(args.root)
    print(f"pathex={','.join(facts.get('pathex') or []) or '-'}")
    print(f"hiddenimports={facts.get('hiddenimports_count', '-')} "
          f"seven_bound={sum(1 for v in (facts.get('module_sources') or {}).values() if v)}/7")
    for module, source in (facts.get('module_sources') or {}).items():
        print(f"  {module}: {source or 'MISSING'}")
    print(f"datas={','.join(src for src, _ in facts.get('datas') or []) or '-'}")
    for issue in problems:
        print(f'[FAIL] {issue}')
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(
            json.dumps({'ok': not problems, 'problems': problems, **facts},
                       ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f"RESULT: {'PASS' if not problems else 'FAIL'} ({len(problems)} issue(s))")
    return 0 if not problems else 1


if __name__ == '__main__':
    sys.exit(main())
