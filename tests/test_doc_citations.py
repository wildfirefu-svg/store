"""`scripts/check_doc_citations.py` 的回归：存在的通过、改名/删除的必 FAIL、缩写与通配跳过、json 不被切成 js。"""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location("check_doc_citations", ROOT / "scripts/check_doc_citations.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def _doc(tmp_path: Path, body: str) -> Path:
    p = tmp_path / "doc.md"
    p.write_text(body, encoding="utf-8")
    return p


def test_existing_paths_pass(tmp_path):
    mod = _load()
    (tmp_path / "scripts").mkdir()
    (tmp_path / "scripts" / "real.py").write_text("x = 1\n", encoding="utf-8")
    doc = _doc(tmp_path, "见 `scripts/real.py` 与 `scripts/real.py:12`。\n")
    problems, stats = mod.check(tmp_path, [doc])
    assert problems == []
    assert stats["references"] >= 1


def test_missing_path_fails(tmp_path):
    mod = _load()
    doc = _doc(tmp_path, "见 `scripts/gone.py`。\n")
    problems, _ = mod.check(tmp_path, [doc])
    assert any("scripts/gone.py" in p for p in problems)


def test_abbreviated_and_glob_tokens_are_skipped(tmp_path):
    mod = _load()
    doc = _doc(tmp_path, "`docs/acceptance/.../x.py`、`tests/test_*.py`、`scripts/<ver>.py`\n")
    problems, stats = mod.check(tmp_path, [doc])
    assert problems == []
    assert stats["references"] == 0


def test_json_not_truncated_to_js(tmp_path):
    mod = _load()
    (tmp_path / "knowledge-base").mkdir()
    (tmp_path / "knowledge-base" / "solar_terms.json").write_text("{}", encoding="utf-8")
    doc = _doc(tmp_path, "见 `knowledge-base/solar_terms.json`。\n")
    problems, _ = mod.check(tmp_path, [doc])
    assert problems == []
    assert mod.extract_tokens("`knowledge-base/solar_terms.json`") == {"knowledge-base/solar_terms.json"}


def test_bare_filenames_are_ignored(tmp_path):
    mod = _load()
    doc = _doc(tmp_path, "`app.js`、`README.md` 这类裸文件名不参与核验。\n")
    problems, stats = mod.check(tmp_path, [doc])
    assert problems == []
    assert stats["references"] == 0


def test_doc_missing_reports_which_doc(tmp_path):
    mod = _load()
    problems, _ = mod.check(tmp_path, [Path("nope.md")])
    assert any("文档不存在" in p for p in problems)


def test_real_default_docs_pass():
    """现行 6 份文档必须全部自洽（零缺失路径）。"""
    mod = _load()
    problems, stats = mod.check(mod.ROOT, mod.DEFAULT_DOCS)
    assert problems == [], problems
    assert stats["docs"] == 7


def test_section_numbers_must_be_unique(tmp_path):
    mod = _load()
    doc = _doc(tmp_path, "## 1. 甲\n\n## 1. 乙\n\n## 2. 丙\n")
    problems, _ = mod.check(tmp_path, [doc])
    assert any("章节编号重复" in p for p in problems)


def test_section_number_gap_fails(tmp_path):
    mod = _load()
    doc = _doc(tmp_path, "## 1. 甲\n\n## 2. 乙\n\n## 4. 丁\n")
    problems, _ = mod.check(tmp_path, [doc])
    assert any("不连续" in p for p in problems)


def test_decimal_subsection_not_treated_as_duplicate(tmp_path):
    mod = _load()
    doc = _doc(tmp_path, "## 0. 甲\n\n## 0.1 补\n\n## 1. 乙\n")
    problems, _ = mod.check(tmp_path, [doc])
    assert problems == []


def test_doc_without_numbered_sections_is_fine(tmp_path):
    mod = _load()
    doc = _doc(tmp_path, "## 历史原文\n\n## A. 对照表\n")
    problems, _ = mod.check(tmp_path, [doc])
    assert problems == []
