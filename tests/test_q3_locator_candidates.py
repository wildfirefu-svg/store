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


def test_may_bing_huo_items_show_subheading_evidence():
    """裁定 §5 的例子：声明「五月丙火」的规则落在 四月丙火 文件的「五月丙火：」子标题下。"""
    rep = _report()
    hits = [it for it in rep["items"]
            if it["source_chapter"] == "五月丙火" and it["level"] == "locator"]
    assert hits, "应有声明五月丙火的定位候选"
    for it in hits:
        hit = it["hits"][0]
        assert hit["file"] == "raw_113_四月丙火.txt"
        assert hit["subheading"]["text"].startswith("五月丙火")
        assert it["confidence"] == "locator_match_with_subheading"


def test_multi_items_never_claim_single_location():
    rep = _report()
    for it in _items(rep, "multi"):
        assert len(it["hits"]) >= 2
        assert it["confidence"] == "ambiguous_multi_file"


def test_unresolvable_chapter_names_keep_locator_candidates():
    rep = _report()
    unresolved = _items(rep, "unresolved")
    assert unresolved
    named = [it for it in unresolved if not it["chapter_name_resolvable"]]
    assert named, "应有「声明章名无同名章文件」的项"
    with_hits = [it for it in named if it["hits"]]
    assert with_hits, "至少部分未解析项应带定位候选（否则无法人工复核）"
    for it in with_hits:
        assert it["confidence"] == "unresolved_name_with_locator_evidence"


def test_report_is_read_only():
    before = {p.name: _sha(p) for p in QT.glob("raw_*.txt")}
    rules_before = _sha(QT / "all_rules.json")
    _report()
    after = {p.name: _sha(p) for p in QT.glob("raw_*.txt")}
    assert before == after
    assert _sha(QT / "all_rules.json") == rules_before
