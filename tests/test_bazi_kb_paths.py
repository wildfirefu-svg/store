"""R-51：打包版知识库的路径解析（源码树 vs 冻结 onedir）。

冻结版里 `__file__` 指向 `_internal`，而 datas 把 `knowledge-base/` 整个放在
`_internal/knowledge-base/`；按 `__file__` 拼 db 路径会新建一个空库，
`/api/kb/search` 因此 500。这里把两种布局都钉住。
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
KB_MODULE = REPO / "knowledge-base" / "bazi_kb.py"


def _load(name: str = "bazi_kb_paths_probe"):
    spec = importlib.util.spec_from_file_location(name, KB_MODULE)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_source_tree_uses_its_own_directory():
    module = _load()
    assert Path(module.KB_DIR) == (REPO / "knowledge-base").resolve()
    assert (Path(module.KB_DIR) / "bazi_kb.db").is_file()


def test_frozen_layout_points_at_datas_directory(tmp_path, monkeypatch):
    runtime = tmp_path / "_internal"
    (runtime / "knowledge-base").mkdir(parents=True)
    (runtime / "knowledge-base" / "bazi_kb.db").write_bytes(b"")

    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(runtime), raising=False)
    module = _load("bazi_kb_paths_frozen")

    assert Path(module.KB_DIR) == runtime / "knowledge-base"
    kb = module.BaziKnowledgeBase()
    assert Path(kb.db_path) == runtime / "knowledge-base" / "bazi_kb.db"
    assert Path(kb.db_path).is_file()


def test_frozen_falls_back_to_executable_directory(tmp_path, monkeypatch):
    """没有 _MEIPASS 时（某些 onefile 变体）退回可执行文件所在目录下的 knowledge-base。"""
    install = tmp_path / "XuanJiZi"
    (install / "knowledge-base").mkdir(parents=True)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.delattr(sys, "_MEIPASS", raising=False)
    monkeypatch.setattr(sys, "executable", str(install / "XuanJiZi.exe"), raising=False)
    module = _load("bazi_kb_paths_no_meipass")
    assert Path(module.KB_DIR) == install / "knowledge-base"


def test_source_tree_search_still_works():
    """路径改动不影响源码树的检索：正官能查到结果。"""
    module = _load("bazi_kb_paths_search")
    kb = module.BaziKnowledgeBase()
    try:
        results = kb.fulltext_search("正官", top_n=3)
    finally:
        kb.close()
    assert results, "源码树知识库应能检索到「正官」"
