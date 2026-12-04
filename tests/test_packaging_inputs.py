"""打包输入义务检查（`scripts/check_packaging_inputs.py`）的回归测试。

对应裁定 `2026-11-17-codex-r135-build-failure-adjudication.md` §3.2：允许为七项
`Hidden import ... not found` 修 `app.spec` 搜索路径，但**不得删除 hiddenimports**，
且必须有“不执行构建”的解析/义务检查。这里既验真仓库现状，也用合成 spec 验负例。
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str = 'check_packaging_inputs'):
    spec = importlib.util.spec_from_file_location(name, ROOT / 'scripts/check_packaging_inputs.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gate = _load()

SPEC_TEMPLATE = """# -*- mode: python ; coding: utf-8 -*-
import sys
from pathlib import Path

root = Path('.')

a = Analysis(
    ['desktop_app.py'],
    pathex=[str(root), str(root / 'knowledge-base')],
    binaries=[],
    datas=[('templates', 'templates'), ('static', 'static'),
           ('knowledge-base', 'knowledge-base'), ('prompts', 'prompts')],
    hiddenimports=[{hidden}],
)
"""

SEVEN = ("'zeri', 'liunian_calendar', 'name_analysis', 'name_wuxing_data', "
         "'case_retrieval', 'bazi_kb', 'hehun'")


def _fixture(tmp_path: Path, *, hidden: str = SEVEN, pathex: str | None = None,
             drop_module: str | None = None, import_api: bool = True,
             analysis: bool = True, root_literal: str | None = "'.'") -> Path:
    kb = tmp_path / 'knowledge-base'
    kb.mkdir()
    for data_dir in ('templates', 'static', 'prompts'):
        (tmp_path / data_dir).mkdir()
    for name in ('zeri', 'liunian_calendar', 'name_analysis', 'name_wuxing_data',
                 'case_retrieval', 'bazi_kb', 'hehun'):
        if name == drop_module:
            continue
        (kb / f'{name}.py').write_text('X = 1\n', encoding='utf-8')
    spec = SPEC_TEMPLATE.format(hidden=hidden)
    if pathex is not None:
        spec = spec.replace("pathex=[str(root), str(root / 'knowledge-base')]", f"pathex={pathex}")
    if root_literal is None:
        spec = spec.replace("root = Path('.')", "root = None  # 声明不可解释")
    elif root_literal != "'.'":
        spec = spec.replace("root = Path('.')", f"root = Path({root_literal})")
    if not analysis:
        spec = spec.replace('Analysis(', 'NotAnalysis(')
    (tmp_path / 'app.spec').write_text(spec, encoding='utf-8')
    entry = "from api_server import app\n" if import_api else "# from api_server import app\n"
    (tmp_path / 'desktop_app.py').write_text(entry, encoding='utf-8')
    return tmp_path


def test_real_repository_passes():
    problems, facts = gate.check(ROOT)
    assert problems == [], problems
    assert facts['pathex'] == ['.', 'knowledge-base']
    assert all(facts['module_sources'][m] for m in gate.SEVEN)


def test_fixture_passes(tmp_path: Path):
    problems, facts = gate.check(_fixture(tmp_path))
    assert problems == []
    assert facts['entry_imports_api_server'] is True


def test_hiddenimport_removed_fails(tmp_path: Path):
    """不得靠删除 hiddenimports 消掉 'not found'。"""
    hidden = ', '.join(f"'{m}'" for m in gate.SEVEN if m != 'hehun')
    problems, _ = gate.check(_fixture(tmp_path, hidden=hidden))
    assert any('hiddenimports 缺项' in p and 'hehun' in p for p in problems)


def test_missing_pathex_fails(tmp_path: Path):
    problems, _ = gate.check(_fixture(tmp_path, pathex='[str(root)]'))
    assert any('pathex 缺少' in p and 'knowledge-base' in p for p in problems)


def test_module_file_missing_fails(tmp_path: Path):
    problems, facts = gate.check(_fixture(tmp_path, drop_module='bazi_kb'))
    assert facts['module_sources']['bazi_kb'] is None
    assert any('bazi_kb' in p and '找不到源码' in p for p in problems), problems


def test_datas_missing_dir_fails(tmp_path: Path):
    root = _fixture(tmp_path)
    spec = root / 'app.spec'
    spec.write_text(spec.read_text(encoding='utf-8').replace("('prompts', 'prompts')", ''),
                    encoding='utf-8')
    problems, _ = gate.check(root)
    assert any("datas 缺少 'prompts'" in p for p in problems)


def test_entry_commented_import_fails(tmp_path: Path):
    """注释里的 `from api_server import app` 不算。"""
    problems, facts = gate.check(_fixture(tmp_path, import_api=False))
    assert facts['entry_imports_api_server'] is False
    assert any('desktop_app.py 缺少' in p for p in problems)


def test_no_analysis_call_fails(tmp_path: Path):
    problems, _ = gate.check(_fixture(tmp_path, analysis=False))
    assert any('没有 Analysis' in p for p in problems)


def test_json_out_written(tmp_path: Path):
    root = _fixture(tmp_path)
    out = tmp_path / 'report.json'
    assert gate.main(['--root', str(root), '--json-out', str(out)]) == 0
    data = json.loads(out.read_text(encoding='utf-8'))
    assert data['ok'] is True and data['hiddenimports_count'] >= len(gate.SEVEN)


def test_failure_exit_code(tmp_path: Path):
    root = _fixture(tmp_path, pathex='[str(root)]')
    assert gate.main(['--root', str(root)]) == 1


def test_spec_root_offset_makes_obligations_unreachable(tmp_path: Path):
    """裁定 e429 §2 负例一：spec 的真实 root 偏移时，义务不可达必须 FAIL。

    旧实现把 root 硬编码成 ``Path('.')``，所以 ``root = Path('nonexistent')``
    仍报 pathex 正常——它验证的是自身预置环境，不是这个 spec 的实际输入。
    """
    problems, facts = gate.check(_fixture(tmp_path, root_literal="'nonexistent'"))
    assert problems, 'root 偏移必须 FAIL'
    assert facts['spec_root'] == 'nonexistent'
    assert any('不可达' in p for p in problems), problems
    unreachable = [p for p in problems if '不可达' in p]
    assert len(unreachable) == 7, problems


def test_side_effect_expression_rejected_and_marker_not_written(tmp_path: Path):
    """裁定 e429 §2 负例二：带副作用的表达式必须被拒，且不得产生 marker 文件。"""
    marker = tmp_path / 'marker.txt'
    pathex = f"[str(Path({str(marker)!r}).write_text('probe'))]"
    problems, _facts = gate.check(_fixture(tmp_path, pathex=pathex))
    assert any('pathex 不可解析' in p for p in problems), problems
    assert not marker.exists(), '表达式不得被执行'


def test_missing_root_declaration_fails(tmp_path: Path):
    problems, _facts = gate.check(_fixture(tmp_path, root_literal=None))
    assert any('root' in p for p in problems), problems
