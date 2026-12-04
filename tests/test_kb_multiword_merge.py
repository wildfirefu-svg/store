#!/usr/bin/env python3
"""R-14 修法 C：普通多词查询的逐词候选合并（r120 §3 合同）。

契约要点（`docs/acceptance/.../2026-10-31-codex-r120-adjudication.md` §3）：
- 只在 `search_gejue`（真正拥有 FTS MATCH 的地方）实现一次；`fulltext_search` 继续调用它；
- 只对「无 FTS 操作符/引号」的普通空白分隔多词输入生效；
- 单词、显式 AND/OR/NOT、引号短语及其他 FTS 语法保持原语义；
- 按稳定记录 ID 去重，重复命中保留最佳 rank；合并后按 (rank, 稳定ID) 排序再截 top_n；
- category 分支不借本次改写；不修改真实库，测试用临时/内存库；
- 期望值来自独立小 fixture 的语义推导，不是「真库结果数等于 5」。
"""

from __future__ import annotations

import importlib.util
import sqlite3
from pathlib import Path

import pytest

KB_SCRIPT = Path(__file__).resolve().parents[1] / 'knowledge-base' / 'bazi_kb.py'


def _load_kb():
    spec = importlib.util.spec_from_file_location('bazi_kb_under_test', KB_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


GEJUE_ROWS = [
    # id, category, text, baihua, keywords
    ('g1', '财运', '身旺财弱 富屋贫人', '身强而财轻者，富屋贫人', '身旺 财弱'),
    ('g2', '格局', '用神为财 格局端正', '财为用神则格局端正', '用神 格局 调候'),
    ('g3', '格局', '格局以月令为先', '格局取月令为先', '格局 月令'),
    ('g4', '婚姻', '财星受制 婚迟', '财星受制则婚迟', '财 婚迟'),
]


@pytest.fixture()
def kb(tmp_path):
    module = _load_kb()
    db = tmp_path / 'kb.db'
    conn = sqlite3.connect(db)
    conn.executescript("""
        CREATE TABLE gejue (id TEXT PRIMARY KEY, category TEXT, tags TEXT,
                            text TEXT, baihua TEXT, keywords TEXT);
        CREATE VIRTUAL TABLE gejue_fts USING fts5(
            id, text, baihua, keywords, content='gejue', content_rowid='rowid');
    """)
    for row in GEJUE_ROWS:
        conn.execute('INSERT INTO gejue (id, category, text, baihua, keywords) VALUES (?,?,?,?,?)', row)
    conn.execute("INSERT INTO gejue_fts (gejue_fts) VALUES ('rebuild')")
    conn.commit()
    conn.close()
    base = module.BaziKnowledgeBase(db_path=str(db))
    yield base
    base.close()


def _ids(rows):
    return [r['id'] for r in rows]


def test_plain_multiword_cross_document_hits(kb):
    """逐词命中可跨文档合并：旧 FTS 隐式 AND 为 0，修后两词各自命中都会出现。"""
    old = kb._connect().execute(
        'SELECT rowid FROM gejue_fts WHERE gejue_fts MATCH ?', ('身旺 调候',)).fetchall()
    assert old == [], 'fixture 前提：没有任何一行同时含 身旺 与 调候'
    rows = kb.search_gejue('身旺 调候')
    assert set(_ids(rows)) == {'g1', 'g2'}


def test_duplicate_candidates_are_deduped_by_id(kb):
    """同一行被多个词命中时只出现一次。"""
    rows = kb.search_gejue('身旺 财弱')
    assert _ids(rows).count('g1') == 1


def test_repeated_calls_are_stable(kb):
    """同分/重复查询顺序稳定（不依赖 JOIN 或集合遍历顺序）。"""
    first = _ids(kb.search_gejue('格局 用神'))
    second = _ids(kb.search_gejue('格局 用神'))
    assert first == second
    assert set(first) == {'g2', 'g3'}


def test_top_n_truncates_after_merge(kb):
    rows = kb.search_gejue('身旺 用神 格局 财弱', top_n=2)
    assert len(rows) == 2


def test_single_word_semantics_unchanged(kb):
    """单词仍走原 MATCH 语义。"""
    expected = kb._connect().execute(
        'SELECT id FROM gejue_fts WHERE gejue_fts MATCH ? ORDER BY rank', ('身旺',)).fetchall()
    assert _ids(kb.search_gejue('身旺')) == [r['id'] for r in expected]


def test_explicit_and_operator_is_not_merged(kb):
    """显式 AND 保持 FTS 语义（fixture 里无同时含两词的行 → 0）。"""
    assert kb.search_gejue('身旺 AND 调候') == []


def test_quoted_phrase_is_not_merged(kb):
    """引号短语保持 FTS 短语语义（无连续短语 → 0）。"""
    assert kb.search_gejue('"身旺 调候"') == []


def test_negation_operator_keeps_fts_semantics(kb):
    """NOT 属于 FTS 语法，不得被当成普通多词合并。"""
    rows = kb.search_gejue('财 NOT 婚迟')
    assert 'g4' not in _ids(rows)


def test_category_branch_untouched(kb):
    """category 分支仍走原来的 LIKE 语义。"""
    rows = kb.search_gejue('身旺', category='财运')
    assert _ids(rows) == ['g1']


def test_missing_fts_table_falls_back_to_like(tmp_path):
    """FTS 表缺失（OperationalError）时保持 LIKE 兜底（整串 LIKE，语义不变）。"""
    module = _load_kb()
    db = tmp_path / 'nofts.db'
    conn = sqlite3.connect(db)
    conn.executescript("""
        CREATE TABLE gejue (id TEXT PRIMARY KEY, category TEXT, tags TEXT,
                            text TEXT, baihua TEXT, keywords TEXT);
    """)
    conn.execute('INSERT INTO gejue (id, category, text, keywords) VALUES (?,?,?,?)',
                 ('x1', '财运', '身旺 财弱', '身旺 财弱'))
    conn.commit()
    conn.close()
    base = module.BaziKnowledgeBase(db_path=str(db))
    try:
        rows = base.search_gejue('身旺 财弱')
        assert _ids(rows) == ['x1']
    finally:
        base.close()
