"""R-67：五运六气 / 阳宅 / 紫微三张表必须能被现有 KB 搜索查到，并带 text 进入聊天上下文。"""
from __future__ import annotations

import shutil
import sqlite3
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
KB_SCRIPT_DIR = REPO_ROOT / "knowledge-base"
SOURCE_DB = KB_SCRIPT_DIR / "bazi_kb.db"


def _kb(tmp_path):
    import sys

    sys.path.insert(0, str(KB_SCRIPT_DIR))
    import bazi_kb

    copy = tmp_path / "kb.db"
    shutil.copy(SOURCE_DB, copy)
    return bazi_kb.BaziKnowledgeBase(db_path=str(copy))


@pytest.mark.parametrize(
    "query,source",
    [
        ("五运六气", "wuyun_liuqi"),
        ("阳宅", "yangzhai"),
        ("紫微斗数", "ziwei_patterns"),
        ("土运", "wuyun_liuqi"),
        ("八字缺火", "yangzhai"),
        ("紫府同宫", "ziwei_patterns"),
    ],
)
def test_topic_and_row_words_hit_their_table(tmp_path, query, source):
    kb = _kb(tmp_path)
    try:
        rows = kb.fulltext_search(query, 5)
    finally:
        kb.close()
    assert rows, f"{query} 没有命中任何记录"
    assert rows[0]["_source"] == source
    assert rows[0]["text"].strip()


def test_unrelated_query_returns_nothing(tmp_path):
    kb = _kb(tmp_path)
    try:
        assert kb.fulltext_search("完全无关的词", 5) == []
    finally:
        kb.close()


def test_top_limit_is_respected(tmp_path):
    kb = _kb(tmp_path)
    try:
        assert len(kb.fulltext_search("五运六气", 3)) == 3
    finally:
        kb.close()


def test_gejue_order_is_preserved(tmp_path):
    """歌诀优先：查「正官」首条仍来自 gejue，不被新表挤到前面。"""
    kb = _kb(tmp_path)
    try:
        rows = kb.fulltext_search("正官", 5)
    finally:
        kb.close()
    assert rows
    assert rows[0].get("_source") is None
    assert "正官" in rows[0]["text"]


def test_chat_context_expression_yields_content(tmp_path):
    """聊天流取上下文的写法（api_server.py:2917）在三张表上也要非空。"""
    kb = _kb(tmp_path)
    try:
        for query in ("五运六气", "阳宅", "紫微斗数"):
            kb_gejue = [r.get("text", "")[:200] for r in kb.fulltext_search(query, 5) if r.get("text")]
            assert len(kb_gejue) == 5
            assert all(s.strip() for s in kb_gejue)
    finally:
        kb.close()


def test_source_rows_are_real_records(tmp_path):
    """返回的行必须能在库里按 id 找回来，不是拼出来的字符串。"""
    kb = _kb(tmp_path)
    try:
        row = kb.fulltext_search("阳宅", 1)[0]
    finally:
        kb.close()
    copy = tmp_path / "kb.db"
    conn = sqlite3.connect(f"file:{copy}?mode=ro", uri=True)
    try:
        hit = conn.execute("SELECT problem FROM yangzhai WHERE id = ?", (row["id"],)).fetchone()
    finally:
        conn.close()
    assert hit is not None
    assert hit[0] == row["problem"]


def test_kb_query_folds_message_topics():
    """api_server 的检索词拼装：页签词不变，消息里点名的主题才追加（R-67）。"""
    from api_server import _kb_query_for

    table = {'wealth': '财运 财星 投资', 'health': '健康 疾病 寿元 身体'}
    assert _kb_query_for('wealth', '我今年财运如何', table) == '财运 财星 投资'
    assert _kb_query_for('health', '我这几年五运六气如何', table) == '健康 疾病 寿元 身体 五运六气'
    assert _kb_query_for('health', '健康饮食', table) == '健康 疾病 寿元 身体'
    assert _kb_query_for('unknown', '阳宅怎么布置', table) == '格局 用神 阳宅'
