"""T7 v2 引擎侧数值提案的合同测试（不跑 probe，只校验结构/分类逻辑/已落盘提案）。"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PROPOSAL = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22/proposals/t7-v2-engine-values.json"


def _module():
    from scripts import t7_v2_engine_values as mod

    return mod


def test_summarize_classifies_differing_and_identical_items():
    mod = _module()
    frozen = [
        {"item_id": "a#k1", "computation_type": "dayun", "starting_age": 10.33},
        {"item_id": "b#k1", "computation_type": "liunian", "year": 2024},
        {"item_id": "c#k1", "computation_type": "liunian", "year": 2025},
    ]
    current = [
        {"item_id": "a#k1", "computation_type": "dayun", "starting_age": 8.23},
        {"item_id": "b#k1", "computation_type": "liunian", "year": 2024},
        {"item_id": "c#k1", "computation_type": "liunian", "year": 2025, "note": "ignored"},
    ]
    summary = mod.summarize(frozen, current)
    assert summary["total"] == 3
    assert summary["differing"] == 1
    assert summary["identical"] == 2
    assert summary["missing_in_current"] == []
    assert summary["differing_items"][0]["item_id"] == "a#k1"
    assert summary["differing_items"][0]["fields"] == ["starting_age"]
    assert summary["differing_items"][0]["frozen"]["starting_age"] == 10.33


def test_summarize_reports_missing_items_without_counting_them_as_differing():
    mod = _module()
    frozen = [{"item_id": "a#k1", "x": 1}, {"item_id": "b#k1", "x": 2}]
    current = [{"item_id": "a#k1", "x": 1}]
    summary = mod.summarize(frozen, current)
    assert summary["differing"] == 0
    assert summary["identical"] == 1
    assert summary["missing_in_current"] == ["b#k1"]


def test_binding_fingerprint_covers_engine_and_probe_inputs():
    mod = _module()
    info = mod.binding()
    assert set(info["files"]) == {
        "bazi_calculator.py",
        "analysis_conditions.py",
        "knowledge-base/bazi_kb.db",
        "knowledge_base/classic_texts/qiongtongbaojian/all_rules.json",
        "docs/phase8/marriage-capability/required_knowledge.jsonl",
        "docs/phase8/marriage-capability/computability_probe.json",
    }
    assert all(len(v) == 64 for v in info["files"].values() if v)
    assert info["candidate_manifest"].endswith("t7-v2-candidate-manifest.json")


@pytest.mark.skipif(not PROPOSAL.exists(), reason="提案文件尚未生成")
def test_checked_in_proposal_is_candidate_only_and_reproduces_e267_counts():
    doc = json.loads(PROPOSAL.read_text(encoding="utf-8"))
    assert doc["schema"] == "t7-v2-engine-values@1"
    assert doc["status"] == "candidate_only_not_frozen"
    assert len(doc["engine_side_values"]) == 58
    vs = doc["vs_frozen"]
    assert vs["total"] == 58
    assert vs["differing"] == 19, "引擎侧差异必须仍是 e267 记录的 19 项（dayun 时序）"
    assert vs["identical"] == 39
    assert all(item["computation_type"] == "dayun" or item["item_id"] for item in vs["differing_items"])
    assert any("不得作为再冻结完成" in line for line in doc["limits"])


@pytest.mark.skipif(not PROPOSAL.exists(), reason="提案文件尚未生成")
def test_proposal_records_are_sorted_and_have_stable_ids():
    doc = json.loads(PROPOSAL.read_text(encoding="utf-8"))
    ids = [item["item_id"] for item in doc["engine_side_values"]]
    assert ids == sorted(ids)
    assert len(set(ids)) == len(ids) == 58
