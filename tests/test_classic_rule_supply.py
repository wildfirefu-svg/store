"""classic_rule_supply 的合成夹具测试（不读真实语料、不碰产品库、不调模型）。"""

from __future__ import annotations

import ast
import importlib.util
import json
import pathlib

import pytest

MODULE_PATH = pathlib.Path(__file__).resolve().parents[1] / "knowledge-base" / "classic_rule_supply.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("classic_rule_supply", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


supply = _load_module()


def _rule(rule_id, rule_text, original_text, **extra):
    payload = {"id": rule_id, "rule": rule_text, "original_text": original_text}
    payload.update(extra)
    return payload


@pytest.fixture()
def rules_path(tmp_path):
    path = tmp_path / "all_rules.json"
    path.write_text(
        json.dumps(
            [
                _rule("b_002", "官星得地，主贵。", "官星得地"),
                _rule("b_001", "财旺生官。", "财旺生官"),
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return path


def test_flatten_removes_all_whitespace():
    assert supply.flatten("  甲 木\n\t春月 ") == "甲木春月"
    assert supply.flatten(None) == ""


def test_load_rules_reads_list(rules_path):
    assert [item["id"] for item in supply.load_rules(rules_path)] == ["b_002", "b_001"]


def test_load_rules_rejects_mapping(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"id": "x"}), encoding="utf-8")
    with pytest.raises(ValueError):
        supply.load_rules(path)


def test_candidate_rows_applies_exclusions_and_requires_fields():
    rows = supply.candidate_rows(
        [
            _rule("r1", "财旺生官。", "财旺生官"),
            _rule("r2", "官星得地。", "官星得地"),
            _rule("r3", "", "官星得地"),
        ],
        excluded_ids=["r2"],
    )
    assert [row["rule_id"] for row in rows] == ["r1"]


def test_dedupe_keeps_lowest_rule_id():
    rows = supply.candidate_rows(
        [
            _rule("z9", "财旺生官。", "财旺生官"),
            _rule("z1", "财旺生官。", "财旺生官"),
        ]
    )
    assert [row["rule_id"] for row in rows] == ["z1"]


def test_term_shared_by_both_fields_counts_once():
    rows = supply.candidate_rows([_rule("r1", "财旺生官。", "财旺生官")])
    scored = supply.score_rows(["财旺", "生官"], rows)
    assert scored[0][0] == -2
    scored_single = supply.score_rows(["财旺"], rows)
    assert scored_single[0][0] == -1
    assert scored_single[0][3] == [0]
    assert len(scored_single) == 1


def test_below_threshold_returns_no_eligible_rule():
    rows = supply.candidate_rows(
        [
            _rule("r1", "财运通达。", "财运通达"),
            _rule("r2", "财运亨通。", "财运亨通"),
        ]
    )
    result = supply.select_rule(["财运"], rows)
    assert result["status"] == "no_eligible_rule"
    assert result["candidate_count"] == 2
    assert result["line"] is None
    assert result["rule_id"] is None


def test_threshold_met_injects_exactly_one():
    rows = supply.candidate_rows(
        [
            _rule("r1", "财运通达。", "财运通达"),
            _rule("r2", "财星高照。", "财星高照"),
            _rule("r3", "财旺生官。", "财旺生官"),
        ]
    )
    result = supply.select_rule(["财运", "财星", "财旺"], rows)
    assert result["status"] == "selected"
    assert result["candidate_count"] == 3
    assert result["rule_id"] == "r1"
    assert result["line"] == "- 释义：财运通达。 ｜ 原文：财运通达"


def test_selection_ranks_by_hit_count_then_index_then_id():
    rows = supply.candidate_rows(
        [
            _rule("r1", "财星旺。", "财星"),
            _rule("r2", "财运亨通。", "财星"),
            _rule("r3", "财运旺相。", "财运"),
            _rule("r4", "其他。", "其他"),
        ]
    )
    result = supply.select_rule(["财运", "财星"], rows)
    assert result["status"] == "selected"
    assert result["rule_id"] == "r2"
    assert result["matched_terms"] == ["财运", "财星"]
    assert result["line"] == "- 释义：财运亨通。 ｜ 原文：财星"


def test_line_too_long_top_candidate_is_skipped_not_injected():
    """超长候选不注入，也不挡住后面能整行渲染的候选（ADJ-20261128-005②）。"""

    long_text = "财" * 200
    rows = supply.candidate_rows(
        [
            _rule("r1", long_text, long_text),
            _rule("r2", "财运通达。", "财运通达"),
            _rule("r3", "财旺生官。", "财旺生官"),
            _rule("r4", "财星高照。", "财星高照"),
        ]
    )
    result = supply.select_rule(["财"], rows)
    assert result["status"] == "selected"
    assert result["rule_id"] == "r2"
    assert result["line"] == "- 释义：财运通达。 ｜ 原文：财运通达"
    assert result["candidate_count"] == 3
    assert result["candidate_rule_ids"] == ["r2"]


def test_line_too_long_when_every_candidate_overflows():
    """全部候选都超长时才报 line_too_long，且计数为 0（不能整行渲染者不算候选）。"""

    long_text = "财" * 200
    rows = supply.candidate_rows(
        [
            _rule("r1", long_text, long_text),
            _rule("r2", long_text + "。", long_text + "。"),
            _rule("r3", long_text + "旺", long_text + "旺"),
        ]
    )
    result = supply.select_rule(["财"], rows)
    assert result["status"] == "line_too_long"
    assert result["rule_id"] is None
    assert result["line"] is None
    assert result["candidate_count"] == 0
    assert result["candidate_rule_ids"] == []


def test_selection_is_deterministic():
    rows = supply.candidate_rows(
        [
            _rule("r1", "财运通达。", "财运通达"),
            _rule("r2", "财运亨通。", "财运亨通"),
            _rule("r3", "财运旺相。", "财运旺相"),
        ]
    )
    assert supply.select_rule(["财运"], rows) == supply.select_rule(["财运"], rows)


def test_module_does_not_import_sqlite3_or_open_for_write():
    tree = ast.parse(MODULE_PATH.read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    assert "sqlite3" not in imported
    assert imported <= {"__future__", "json", "re", "typing"}
    source = MODULE_PATH.read_text(encoding="utf-8")
    assert '"w"' not in source and "'w'" not in source
