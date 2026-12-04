"""歌诀检索回归门（e488 裁定 §1，e490 落地）。

这是**真的 pytest 断言**：拿冻结的查询集跑真实检索，按裁定口径计命中——
每题 Top-1 类别相符，或 Top-3 结果里含任一期望标签，计为命中；阈值 80%，用整数比较。
空题集必须抛错；检索返回空结果计为未命中。

另外四条是定向证据：低于阈值必须被识别、80% 边界算通过、空结果记未命中、
类别与标签同时命中只算一次。这些用合成 searcher，不依赖真实检索内容。
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "tests" / "test_gejue_search.py"


def _load():
    spec = importlib.util.spec_from_file_location("gejue_search_script", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


GJ = _load()


def test_frozen_query_set_is_intact():
    """裁定要求冻结现有全量查询：静默删题会让命中率失去意义。"""
    assert len(GJ.QUERIES) == 50
    for item in GJ.QUERIES:
        assert set(item) >= {"query", "expect_cat", "expect_tags"}
        assert isinstance(item["expect_tags"], list) and item["expect_tags"]


def test_real_retrieval_meets_threshold():
    hits, total, details = GJ.score(GJ.QUERIES, GJ.search)
    assert total == 50
    assert len(details) == total
    assert GJ.meets_threshold(hits, total), (
        f"歌诀检索命中 {hits}/{total} = {hits * 100 / total:.1f}% < {GJ.THRESHOLD}%"
    )


def test_below_threshold_is_detected():
    def always_unrelated(query, top_k=3):
        return [{"category": "无关", "tags": []}]

    hits, total, _ = GJ.score(GJ.QUERIES, always_unrelated)
    assert hits == 0
    assert not GJ.meets_threshold(hits, total)


def test_boundary_exactly_threshold_passes():
    queries = [
        {"query": f"q{i}", "expect_cat": "婚姻", "expect_tags": []} for i in range(5)
    ]

    def four_of_five(query, top_k=3):
        return [{"category": "婚姻" if int(query[1:]) < 4 else "财运", "tags": []}]

    hits, total, _ = GJ.score(queries, four_of_five)
    assert (hits, total) == (4, 5)
    assert GJ.meets_threshold(hits, total)  # 正好 80% 算通过
    assert not GJ.meets_threshold(hits, total, threshold=81)


def test_empty_result_counts_as_miss():
    hits, total, details = GJ.score(GJ.QUERIES[:3], lambda query, top_k=3: [])
    assert (hits, total) == (0, 3)
    assert all(not d["hit"] for d in details)


def test_empty_query_set_is_rejected():
    with pytest.raises(ValueError):
        GJ.score([], GJ.search)


def test_category_and_tag_hit_counts_once():
    one = [{"query": "x", "expect_cat": "婚姻", "expect_tags": ["应期"]}]

    def both(query, top_k=3):
        return [{"category": "婚姻", "tags": ["应期"]}]

    hits, total, details = GJ.score(one, both)
    assert (hits, total) == (1, 1)
    assert details[0]["cat_match"] and details[0]["got_tags_match"]


def test_threshold_uses_integer_comparison():
    assert GJ.meets_threshold(4, 5)
    assert not GJ.meets_threshold(79, 100)
    assert GJ.meets_threshold(80, 100)
    with pytest.raises(ValueError):
        GJ.meets_threshold(0, 0)
