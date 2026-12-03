"""R-66：旧的 gejue 分类名与现行名必须返回同一组有序结果。

背景：分类体系更名后，旧名（婚姻断诀 / 大运流年诀 / 寿元疾厄诀）在现行知识库里一行都不剩，
按旧名查询会静默返回空——调用方无法区分「没有这类内容」和「这类内容改名了」。
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "knowledge-base"))

from bazi_kb import BaziKnowledgeBase  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
LIVE_DB = ROOT / "knowledge-base" / "bazi_kb.db"
SNAPSHOT = ROOT / "docs" / "phase8" / "marriage-capability" / "kb_snapshot.db"

PAIRS = [("婚姻断诀", "婚姻"), ("大运流年诀", "流年"), ("寿元疾厄诀", "疾病")]
KEY = lambda row: row.get("id") or row.get("rowid")  # noqa: E731


def _open(db: Path) -> BaziKnowledgeBase:
    kb = BaziKnowledgeBase(db_path=str(db))
    return kb


@pytest.fixture()
def live(tmp_path: Path):
    copy = tmp_path / "live.db"
    shutil.copyfile(LIVE_DB, copy)
    kb = _open(copy)
    yield kb
    kb.close()


@pytest.mark.parametrize("old,new", PAIRS)
def test_old_name_returns_same_rows_as_new(live, old, new):
    """现行库里旧名已无行，别名必须把它接到新名上，结果逐条同序。"""
    old_rows = live.search_gejue("", category=old, top_n=5)
    new_rows = live.search_gejue("", category=new, top_n=5)
    assert old_rows, f"{old} 应能取到行（别名归一后）"
    assert [KEY(r) for r in old_rows] == [KEY(r) for r in new_rows]


@pytest.mark.parametrize("old,new", PAIRS)
def test_new_name_still_works(live, old, new):
    """别名不得改变现行名的行为。"""
    assert old != new
    assert live.search_gejue("", category=new, top_n=5)


def test_old_name_no_longer_empty_in_db(live):
    """直接确认缺陷形态已消失：旧名查询返回非空。"""
    for old, _new in PAIRS:
        assert len(live.search_gejue("", category=old, top_n=3)) == 3


def test_unknown_category_still_empty(live):
    """未登记的分类名不得被"猜"到某个分类上。"""
    assert live.search_gejue("", category="根本不存在", top_n=5) == []


def test_query_filter_still_applies_with_alias(live):
    """别名只影响分类，不绕过 text/keywords 过滤。"""
    rows = live.search_gejue("决", category="婚姻断诀", top_n=5)
    assert all("决" in (r.get("text") or "") or "决" in (r.get("keywords") or "") for r in rows)


def test_snapshot_both_names_resolve(tmp_path: Path):
    """冻结快照的分类体系已归一：旧名无独立行，别名接到新名同组同序的同批行。

    别名的语义是「本名查不到时才退到别名」，不是「把两个分类合并」——
    2026-12 重冻结后快照是当前库的忠实副本，旧名一行不剩（分类归一的结果），
    旧名查询经别名回到新名那组；反过来新名查询不得因反向别名串到别的分类。
    """
    assert SNAPSHOT.exists(), SNAPSHOT
    copy = tmp_path / "snapshot.db"
    shutil.copyfile(SNAPSHOT, copy)
    kb = _open(copy)
    try:
        for old, new in PAIRS:
            old_rows = kb.search_gejue("", category=old, top_n=3)
            new_rows = kb.search_gejue("", category=new, top_n=3)
            assert old_rows, f"快照里 {old} 经别名应有行"
            assert [KEY(r) for r in old_rows] == [KEY(r) for r in new_rows]
            assert {r["category"] for r in new_rows} == {new}
    finally:
        kb.close()


def test_snapshot_file_untouched(tmp_path: Path):
    """只读比对不得改动受保护的冻结快照（e560 的教训）。"""
    import hashlib

    before = hashlib.sha256(SNAPSHOT.read_bytes()).hexdigest()
    copy = tmp_path / "snapshot.db"
    shutil.copyfile(SNAPSHOT, copy)
    kb = _open(copy)
    try:
        kb.search_gejue("", category="婚姻", top_n=3)
    finally:
        kb.close()
    assert hashlib.sha256(SNAPSHOT.read_bytes()).hexdigest() == before
