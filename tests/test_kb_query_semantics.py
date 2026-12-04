"""歌诀检索语义的现状固化与待修标记（R-14，e140 复现）。

背景：`api_server.py` 的 `topic_kw_map` 八条主题查询都是空格分隔多词，
而 `knowledge-base/bazi_kb.py:fulltext_search` 直接把整串交给
`gejue_fts MATCH ?`——FTS5 对多个词按隐式 AND 处理，且零命中时不回落 LIKE。
结果是所有主题查询恒返回 0 条，聊天提示里的「相关经典歌诀」段落永不出现。

2026-10-31 R-14 修法 C（r120 §3）已落地：`search_gejue` 对普通空白分隔多词
改为逐词取候选、按稳定 ID 去重保留最佳 rank、按 (rank, rowid) 截断；
单词/显式 AND/OR/NOT/引号短语与 category 分支保持原语义。

本文件现在固化：
1) 单词查询可检索（知识库本身没坏）；
2) 主题多词查询能返回命中（原协议门已转为通过断言）；
3) 「命运」这类单词零命中仍不回落 LIKE（回落语义未被本次修复改变）；
4) 取名主题仍为 0——那是知识供给缺口（R-15），不是检索缺陷。
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

KB_PATH = Path(__file__).resolve().parents[1] / 'knowledge-base' / 'bazi_kb.py'


def _kb():
    spec = importlib.util.spec_from_file_location('kb_query_semantics', KB_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.BaziKnowledgeBase()


@pytest.fixture(scope='module')
def kb():
    return _kb()


def test_single_term_query_finds_gejue(kb):
    """单词命中说明 gejue 表与 FTS 索引本身可用（e140 实测「格局」32 条）。"""
    hits = kb.fulltext_search('格局', 5)
    assert hits, 'gejue 单词检索不应为空'
    assert all(isinstance(h.get('text', ''), str) for h in hits)


def test_topic_queries_are_multiword_in_api_server():
    """固化的前提：产品八个主题查询没有一个是单词。"""
    source = (Path(__file__).resolve().parents[1] / 'api_server.py').read_text(encoding='utf-8')
    for query in ('财运 财星 投资', '婚姻 夫妻 感情 配偶', '事业 官运 官职 升迁',
                  '健康 疾病 寿元 身体', '格局 用神 旺衰 命运', '命盘 格局 用神 运势',
                  '流年 太岁 运势 吉凶'):
        assert f"'{query}'" in source
        assert ' ' in query


def test_topic_multiword_query_returns_hits(kb):
    """R-14 修法 C 后：主题多词查询返回命中（原 xfail(strict) 门已按契约转正）。"""
    hits = kb.fulltext_search('格局 用神 旺衰 命运', 5)
    assert hits, '主题多词查询应返回歌诀（R-14 修法 C 已落地）'
    assert len(hits) <= 5


def test_name_topic_still_empty_is_content_gap(kb):
    """取名主题（取名 姓名）仍 0 条：属知识供给缺口 R-15，不是检索缺陷。"""
    assert kb.fulltext_search('取名 姓名', 5) == []


def test_zero_hit_does_not_fall_back_to_like(kb):
    """零命中不回落 LIKE：LIKE 能命中的短语，FTS 零命中后仍返回空。"""
    # 「命运」在部分 text 中出现（LIKE 可命中 3 行），但 FTS 单词命中为 0。
    assert kb.fulltext_search('命运', 5) == []
