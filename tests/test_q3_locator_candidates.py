"""Q3 定位候选层（scripts/q3_locator_candidates.py）的单测。

定位候选层是 r193 §5 授权的「定位元数据层」：只给出带来源身份（文件 sha256 / 行号 /
规范化偏移 / 上文子标题）的候选，不改 source_chapter、不改章文件、不宣称章名归属已修正。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_citation_integrity as cci  # noqa: E402
import q3_locator_candidates as qlc  # noqa: E402

QT = qlc.CORPUS / "qiongtongbaojian"


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _report() -> dict:
    return qlc.build_candidates(QT)


def _items(report: dict, level: str) -> list[dict]:
    return [it for it in report["items"] if it["level"] == level]


def test_totals_match_checker_levels():
    rep = _report()
    assert hasattr(cci, "check_book")
    stats = cci.check_book(QT)["stats"]
    assert stats["level_literal"] == rep["literal"]
    assert stats["level_chapter_confirmed"] == rep["counts"]["chapter_confirmed"]
    assert stats["level_locator"] == rep["counts"]["locator"]
    assert stats["level_multi"] == rep["counts"]["multi"]
    assert stats["level_unresolved"] == rep["counts"]["unresolved"]
    assert stats["level_literal"] + sum(rep["counts"].values()) == stats["rules"]


def test_locator_items_carry_verifiable_source_identity():
    rep = _report()
    for it in _items(rep, "locator"):
        assert len(it["hits"]) == 1
        hit = it["hits"][0]
        path = QT / hit["file"]
        assert path.is_file()
        assert hit["file_sha256"] == _sha(path)
        assert hit["line"] >= 1 and hit["line_text"]
        norm_text = cci.norm(path.read_text(encoding="utf-8"))
        rules = {r["id"]: r for r in json.loads((QT / "all_rules.json").read_text(encoding="utf-8"))}
        expected = cci.norm(rules[it["id"]].get("original_text", ""))
        assert norm_text[hit["norm_start"]:hit["norm_end"]] == expected
        assert it["confidence"] in ("locator_match", "locator_match_with_subheading")


def test_may_bing_huo_rules_now_resolve_in_own_chapter_file():
    """r193 §5 例子的现状（R-26 切章 a0bde6e0 之后）：「五月丙火」规则已逐字落进
    raw_114_五月丙火.txt，章级 literal 直查命中——不再是「四月丙火文件子标题」下的
    locator 候选（旧断言编码的是切章前的语料状态，随 R-26 失效）。"""
    rep = _report()
    rules = json.loads((QT / "all_rules.json").read_text(encoding="utf-8"))
    may = [r for r in rules if cci.rule_chapter_key(r.get("source_chapter", "")) == "五月丙火"]
    assert may, "规则表里应仍有声明五月丙火的条目"
    chapter_text = cci.norm((QT / "raw_114_五月丙火.txt").read_text(encoding="utf-8"))
    for r in may:
        original = cci.norm(r.get("original_text", ""))
        assert original and original in chapter_text, f"{r['id']} 未逐字落在 raw_114_五月丙火.txt"
    leftover = [it for it in rep["items"] if it["source_chapter"] == "五月丙火"]
    assert leftover == [], "五月丙火 规则应全部 literal 命中，不再出现在分级候选报告里"


def test_multi_items_never_claim_single_location():
    rep = _report()
    for it in _items(rep, "multi"):
        assert len(it["hits"]) >= 2
        assert it["confidence"] == "ambiguous_multi_file"


def test_qiongtong_resolves_fully_after_r26_resplit():
    """R-26 切章（a0bde6e0）后穷通宝鉴 chapter_resolution 100%：不再有 unresolved 项。
    （旧断言「应有未解析项」编码的是切章前语料，随 R-26 失效。）"""
    rep = _report()
    assert _items(rep, "unresolved") == []


def test_unresolvable_names_keep_locator_evidence_on_synthetic_book(tmp_path):
    """机器行为锁定（合成语料，不依赖真实语料瞬态）：声明章名无同名章文件、
    正文能在别章逐字找到 → 分级 unresolved 且保留 hits 作定位证据。"""
    book = tmp_path / "synbook"
    book.mkdir()
    (book / "all_rules.json").write_text(
        json.dumps([{"id": "syn_1", "source_chapter": "不存在的章",
                     "original_text": "独特的一句正文"}], ensure_ascii=False), encoding="utf-8")
    (book / "raw_01_真实章.txt").write_text("开头\n独特的一句正文\n结尾\n", encoding="utf-8")
    rep = qlc.build_candidates(book)
    assert rep["literal"] == 0
    assert rep["counts"]["unresolved"] == 1
    it = rep["items"][0]
    assert it["chapter_name_resolvable"] is False
    assert it["confidence"] == "unresolved_name_with_locator_evidence"
    assert len(it["hits"]) == 1 and it["hits"][0]["file"] == "raw_01_真实章.txt"


def test_report_is_read_only():
    before = {p.name: _sha(p) for p in QT.glob("raw_*.txt")}
    rules_before = _sha(QT / "all_rules.json")
    _report()
    after = {p.name: _sha(p) for p in QT.glob("raw_*.txt")}
    assert before == after
    assert _sha(QT / "all_rules.json") == rules_before
