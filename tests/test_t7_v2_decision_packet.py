"""T7 v2 决策包合同：只汇总决策输入，不得冒充冻结件或交付身份。"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PR = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22/proposals"


def _packet() -> dict:
    return json.loads((PR / "t7-v2-decision-packet.json").read_text(encoding="utf-8"))


def test_packet_is_decision_support_not_frozen() -> None:
    p = _packet()
    assert p["schema"] == "t7-v2-decision-packet@1"
    assert p["status"] == "decision_support_not_frozen"
    forbidden = " ".join(p["authorization"]["not_allowed"])
    assert "正式再冻结" in forbidden
    assert "覆盖 docs/phase8/** 冻结件" in forbidden


def test_packet_engine_side_matches_equivalence_evidence() -> None:
    p = _packet()
    eng = p["engine_side"]
    assert eng["items_total"] == 58
    assert eng["items_differing"] == 19
    assert eng["differing_by_computation_type"] == {"dayun": 19}
    assert eng["pillar_ganzhi_changes"] == 0
    diffs = eng["differing_items"]
    assert len(diffs) == 19
    # 每个差异项都必须是 dayun，且干支未变——这正是「可解释的时序精化」的判据
    for item in diffs:
        assert item["computation_type"] == "dayun"
        assert item["first_pillar_ganzhi"]["frozen"] == item["first_pillar_ganzhi"]["current"]


def test_packet_kb_side_records_category_generation_gap() -> None:
    p = _packet()
    kb = p["kb_side"]
    assert kb["queries_total"] == 59
    assert kb["queries_differing"] == 6
    assert kb["gejue_table"]["rows_with_different_category"] == 29
    assert kb["gejue_table"]["category_transitions"] == {
        "流年→大运流年诀": 11,
        "婚姻→婚姻断诀": 10,
        "疾病→寿元疾厄诀": 8,
    }


def test_packet_states_three_options_and_not_proved() -> None:
    p = _packet()
    ids = [o["id"] for o in p["options"]]
    assert ids == ["T7-A1", "T7-A2", "T7-B"]
    assert p["recommendation"]
    assert len(p["not_proved"]) >= 3


def test_packet_markdown_exists_and_is_labelled_not_frozen() -> None:
    md = (PR / "t7-v2-decision-packet.md").read_text(encoding="utf-8")
    assert "T7 v2 决策包（未冻结）" in md
    assert "decision_support_not_frozen" in md
    assert "T7-A1" in md and "T7-B" in md
