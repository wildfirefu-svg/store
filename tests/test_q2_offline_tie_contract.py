"""I9 同分合同：离线证据投票必须显式记录并列首选，而不是把并列伪装成独有首选。

合同（r193 裁定 §4.2 I9）：记录各字段与最终排序的实际定义，冻结同分并报告 tie，
不改变正确性口径。本测试用合成数据覆盖：并列最高分、答案在并列集合内、无并列。
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "evaluate_hybrid_offline.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("eval_hybrid_offline", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def mod(monkeypatch):
    module = _load_module()

    cases = [
        # 并列最高分：A 与 B 同为 1.0；答案 B。A→D 稳定序下 A 排第一，B 实际第 2。
        {"case_id": "tie-1", "answer": "B", "options": ["A. 甲", "B. 乙", "C. 丙", "D. 丁"], "domain": "career"},
        # 无并列：C 独占最高分且答案 C。
        {"case_id": "tie-2", "answer": "C", "options": ["A. 甲", "B. 乙", "C. 丙", "D. 丁"], "domain": "career"},
    ]
    monkeypatch.setattr(module, "_load_jsonl", lambda path: cases)
    monkeypatch.setattr(module, "_case_chart", lambda case: {"case_id": case["case_id"]})
    monkeypatch.setattr(module, "extract", lambda chart: {"text_blob": "", "structured": {}})

    class FakeIndex:
        def __init__(self, *args, **kwargs):
            pass

        def option_evidence(self, features, question, options, domain=None, k_per_option=2, retrieval_mode="x", **kwargs):
            case_id = question if question else "tie-1"
            if case_id == "tie-2":
                return {
                    "A": [{"score": 0.5}],
                    "B": [{"score": 0.5}],
                    "C": [{"score": 2.0}],
                    "D": [],
                }
            return {
                "A": [{"score": 1.0}],
                "B": [{"score": 1.0}],
                "C": [{"score": 0.25}],
                "D": [],
            }

    monkeypatch.setattr(module, "CaseIndex", FakeIndex)
    monkeypatch.setattr(module, "_case_question", lambda case: case["case_id"], raising=False)
    return module, cases


def test_tie_is_reported_and_does_not_change_correctness(mod):
    module, cases = mod
    # question 取 case_id 以便 FakeIndex 分辨用例
    for case in cases:
        case["question"] = case["case_id"]

    result = module.evaluate(
        dataset_path=Path("unused.jsonl"),
        corpus_path=Path("unused-corpus.jsonl"),
        retrieval_mode="option_grounded",
        dense_model=None,
        reranker_model=None,
    )

    assert result["total"] == 2
    assert result["tie_break"] == "label_order"

    # 并列用例：被显式记录，答案在并列集合内，但没有被算成「独有首选」
    assert result["top_ties"] == 1
    assert result["top_ties_contain_gold"] == 1
    assert result["top1_tied"] == 0
    tie_case = [c for c in result["per_case"] if c["case_id"] == "tie-1"][0]
    assert tie_case["top_tie"] is True
    assert tie_case["tied_top_labels"] == ["A", "B"]
    assert tie_case["tie_break"] == "label_order"
    assert tie_case["rank"] == 2  # A→D 稳定序先取 A，B 排第二
    assert tie_case["option_scores"] == {"A": 1.0, "B": 1.0, "C": 0.25, "D": 0.0}

    # 无并列用例：正常计入 gold_top1
    assert result["gold_top1"] == 1
    unique_case = [c for c in result["per_case"] if c["case_id"] == "tie-2"][0]
    assert unique_case["top_tie"] is False
    assert unique_case["tied_top_labels"] == ["C"]
    assert unique_case["rank"] == 1


def test_zero_score_options_are_not_dropped(mod):
    module, cases = mod
    for case in cases:
        case["question"] = case["case_id"]

    result = module.evaluate(
        dataset_path=Path("unused.jsonl"),
        corpus_path=Path("unused-corpus.jsonl"),
        retrieval_mode="option_grounded",
        dense_model=None,
        reranker_model=None,
    )
    for row in result["per_case"]:
        # 四个选项分始终齐全（空证据记 0，不省略键），便于下游对账
        assert set(row["option_scores"]) == {"A", "B", "C", "D"}
        assert row["option_scores"]["D"] == 0.0
