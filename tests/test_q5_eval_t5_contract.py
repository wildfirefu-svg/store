"""T5 评测合同修复（r193 §4.2）——失败先行回归集。

覆盖：
- I1/I4 残余：统一选项解析；`A)`/`A．`/`A:` 只剩标点不得产出证据；重标号按
  「原标签→内容身份→新标签」映射，不按旧位置猜 gold。
- I3：渲染按同一规范化标签映射，禁止位置/标签混用与双前缀。
- I6：off-3 解析合同，区分合法/拒答/格式错误，不改错答计分，保留原文与 parser 版本。
- I7/I9：记录参与排序的源分/option 分/融合分/最终分/有效配置；同分显式报告。
- I5：显式检索模式回执（requested vs effective），不自动开 hybrid。
- I8：综合分不得把缺失维度按 0 代入。

全部 fixture 纯本地、零模型调用、零网络，数值可由合同公式手算。
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

LABELS = ["A 升迁", "B 婚姻", "C 疾病", "D 财运"]


@pytest.fixture(autouse=True)
def _isolate_phase6_ctx(monkeypatch):
    """`run_benchmark._PHASE6_CTX` 是进程级全局；其它用例可能留下 profile ctx，
    使本文件看似「无 profile」的调用被当成 mingli_official_cot_astro 而 fail-closed。
    这里显式归零，保证本文件与执行顺序无关（2026-11-03 全量 run_l 实测的顺序依赖）。"""
    from benchmark.runners import run_benchmark

    monkeypatch.setattr(run_benchmark, "_PHASE6_CTX", None)


# ---------------------------------------------------------------- fixtures


def _row(person_id, name, year, gender, question, answer, domain, options=None):
    return {
        "case_id": f"{person_id}-q1",
        "person": {
            "person_id": person_id,
            "name": name,
            "gender": gender,
            "birth": {"year": year, "month": 5, "day": 1, "hour": 8, "minute": 0},
        },
        "question": question,
        "options": list(options or LABELS),
        "answer": answer,
        "domain": domain,
    }


def _make_index(tmp_path: Path, rows):
    from case_index import CaseIndex

    corpus = tmp_path / "corpus.jsonl"
    with corpus.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return CaseIndex(corpus)


def _rank_rows():
    """p1/p2 完全同文（分不出强弱）→ 同分；p3 领域不同 → 弱相关。"""
    return [
        _row("p1", "甲", 1980, "male", "命主事业?", "A", "career"),
        _row("p2", "甲", 1980, "male", "命主事业?", "A", "career"),
        _row("p3", "乙", 1990, "female", "命主婚姻?", "B", "relationship"),
    ]


# ------------------------------------------------- I1/I4 统一选项解析


def test_parse_option_unifies_all_supported_prefix_forms():
    from benchmark.runners.option_parsing import parse_option

    for raw in ["A 疾病", "A. 疾病", "A、疾病", "A) 疾病", "A．疾病", "A: 疾病", "A：疾病", "A,疾病"]:
        parsed = parse_option(raw)
        assert parsed.label == "A", raw
        assert parsed.body == "疾病", raw
        assert parsed.rejected_reason is None, raw

    # 无标签正文：不当成「A 型」这类正文被误剥
    plain = parse_option("甲型性格")
    assert plain.label is None
    assert plain.body == "甲型性格"

    # 只剩标签/标点：没有可检索正文，必须显式标记，不得当正文
    for raw in ["A)", "A．", "A:", "A. ", "A"]:
        parsed = parse_option(raw)
        assert parsed.body == "", raw
        assert parsed.rejected_reason == "empty_body", raw


def test_resolve_options_maps_identity_and_rejects_ambiguous_input():
    from benchmark.runners.option_parsing import resolve_options

    # 标签与位置不同：身份按原文标签，不按位置
    resolved = resolve_options(["B 乙", "A 甲", "C 丙", "D 丁"])
    assert list(resolved.identities) == ["B", "A", "C", "D"]
    assert resolved.identity_to_index["A"] == 1
    assert resolved.parsed[1].body == "甲"
    assert resolved.label_source == "text"

    # 完全无标签：身份退回位置字母
    plain = resolve_options(["甲", "乙", "丙", "丁"])
    assert list(plain.identities) == ["A", "B", "C", "D"]
    assert plain.label_source == "position"

    # 有标签/无标签混用、重复标签：无法唯一确定身份 → 显式拒绝
    with pytest.raises(ValueError):
        resolve_options(["A 甲", "乙", "C 丙", "D 丁"])
    with pytest.raises(ValueError):
        resolve_options(["A 甲", "A 乙", "C 丙", "D 丁"])


def test_option_evidence_ignores_punctuation_only_option(tmp_path):
    """I1 残余：`A)` 只剩标点仍产证据 → 必须按空选项处理（不检索、不记满分）。"""
    index = _make_index(tmp_path, _rank_rows())

    broken = index.option_evidence(
        {"text_blob": "事业 升迁", "structured": {"query_domain": "career"}},
        question="命主事业?",
        options=["A)", "B 婚姻", "C 疾病", "D 财运"],
        domain="career",
        k_per_option=1,
    )
    assert broken["A"] == []

    baseline = index.option_evidence(
        {"text_blob": "事业 升迁", "structured": {"query_domain": "career"}},
        question="命主事业?",
        options=LABELS,
        domain="career",
        k_per_option=1,
    )
    assert broken["B"] == baseline["B"]

    # 同义前缀必须落到同一正文、同一检索结果
    for alias in ["A) 升迁", "A．升迁", "A: 升迁"]:
        aliased = index.option_evidence(
            {"text_blob": "事业 升迁", "structured": {"query_domain": "career"}},
            question="命主事业?",
            options=[alias, "B 婚姻", "C 疾病", "D 财运"],
            domain="career",
            k_per_option=1,
        )
        assert [i["person_id"] for i in aliased["A"]] == [i["person_id"] for i in baseline["A"]], alias
        assert [i["option_score"] for i in aliased["A"]] == [i["option_score"] for i in baseline["A"]], alias


def test_shuffle_maps_gold_by_content_identity_not_position():
    """I4：`[B 乙, A 甲, C 丙, D 丁]` 下 gold A 指向正文「甲」，不能错映成「乙」。"""
    from benchmark.runners.shuffle_options import shuffle_options, unshuffle_predicted_answer

    row = {
        "case_id": "c1",
        "question": "命主事业?",
        "options": ["B 乙", "A 甲", "C 丙", "D 丁"],
        "answer": "A",
        "domain": "career",
    }
    shuffled = shuffle_options(row, seed=7)

    # 新答案指向的正文必须是「甲」
    answer_body = next(
        opt.split(". ", 1)[1] for opt in shuffled["options"] if opt.startswith(f"{shuffled['answer']}. ")
    )
    assert answer_body == "甲"

    # 映射键是原文标签，值指向承载该正文的新位置
    assert set(shuffled["answer_label_map"]) == {"A", "B", "C", "D"}
    assert shuffled["answer_label_map"]["A"] == shuffled["answer"]
    assert unshuffle_predicted_answer(shuffled["answer"], shuffled["answer_label_map"]) == "A"
    assert shuffled["_original_answer"] == "A"
    assert shuffled["_original_options"] == row["options"]

    # 渲染无别缀：每个 position 恰好一个 "X. " 前缀
    for idx, option in enumerate(shuffled["options"]):
        assert option.startswith(f"{chr(ord('A') + idx)}. ")


def test_shuffle_rejects_option_without_body():
    from benchmark.runners.shuffle_options import shuffle_options

    row = {"options": ["A)", "B 乙", "C 丙", "D 丁"], "answer": "B"}
    with pytest.raises(ValueError):
        shuffle_options(row, seed=7)


# ---------------------------------------------------------- I3 渲染合同


def test_render_binds_evidence_to_option_identity_not_position(tmp_path):
    from rag_prompt_builder import _format_option_evidence_block

    evidence = {
        "A": [{"case_id": "pa", "person_id": "pa", "score": 2.0, "match_reasons": ["option_overlap:升"]}],
        "B": [{"case_id": "pb", "person_id": "pb", "score": 1.5, "match_reasons": ["option_overlap:婚"]}],
        "C": [],
        "D": [],
    }

    # 位置与标签不一致：A 位放的是「乙」(identity B)，B 位放的是「甲」(identity A)
    rendered = _format_option_evidence_block(evidence, ["B 乙", "A 甲", "C 丙", "D 丁"])
    lines = rendered.splitlines()

    assert "A. 乙" in lines
    assert "B. 甲" in lines
    assert "C. 丙" in lines
    assert "D. 丁" in lines
    # 禁止双前缀
    assert not any(line.startswith("A. A ") or line.startswith("B. B ") for line in lines)

    # 证据跟随选项身份：A 位(乙)挂 B 的证据，B 位(甲)挂 A 的证据
    block_a = rendered.split("A. 乙", 1)[1].split("B. 甲", 1)[0]
    block_b = rendered.split("B. 甲", 1)[1].split("C. 丙", 1)[0]
    assert "source=pb" in block_a
    assert "source=pa" in block_b

    # 标准顺序下也不出现双前缀，且正文只出现一次
    standard = _format_option_evidence_block(evidence, LABELS)
    assert "A. 升迁" in standard.splitlines()
    assert "A. A 升迁" not in standard


def test_render_preserves_body_to_evidence_binding_across_permutations():
    """I3：同题换排列后正文语义、证据绑定与正确答案身份守恒。"""
    from rag_prompt_builder import _format_option_evidence_block

    evidence = {
        "A": [{"case_id": "pa", "person_id": "pa", "score": 2.0, "match_reasons": []}],
        "B": [{"case_id": "pb", "person_id": "pb", "score": 1.0, "match_reasons": []}],
        "C": [],
        "D": [],
    }
    order_a = ["A 升迁", "B 婚姻", "C 疾病", "D 财运"]
    order_b = ["B 婚姻", "A 升迁", "D 财运", "C 疾病"]

    def bindings(rendered):
        # 逐行解析「位置. 正文」+ 该正文下挂的 source
        out = {}
        current = None
        for line in rendered.splitlines():
            if line[:1] in "ABCD" and line[1:3] == ". ":
                current = line[3:]
                out[current] = set()
            elif current is not None and line.strip().startswith("- "):
                marker = "source="
                if marker in line:
                    out[current].add(line.split(marker, 1)[1].split("；", 1)[0])
        return out

    bind_a = bindings(_format_option_evidence_block(evidence, order_a))
    bind_b = bindings(_format_option_evidence_block(evidence, order_b))

    assert bind_a == bind_b
    assert bind_a["升迁"] == {"pa"}
    assert bind_a["婚姻"] == {"pb"}
    assert bind_a["疾病"] == set()
    assert bind_a["财运"] == set()


# ------------------------------------------------------- I6 off-3 解析合同


def test_off3_outcome_distinguishes_legal_refusal_and_format_error():
    from benchmark.phase3 import PARSER_VERSION, classify_off3_outcome

    assert isinstance(PARSER_VERSION, str) and PARSER_VERSION

    # 合法策略输出
    assert classify_off3_outcome("最终答案：B", "B", True) is None
    # 拒答（不是格式错误，也不得计为正确）
    assert classify_off3_outcome("无法确定", None, False) == "refusal"
    assert classify_off3_outcome("信息不足，无法判断", None, False) == "refusal"
    # 格式错误
    assert classify_off3_outcome("我觉得应该是B吧", None, False) == "format_error"
    # 调用失败 / 空输出
    assert classify_off3_outcome("最终答案：B", "B", True, call_success=False) == "model_call_failed"
    assert classify_off3_outcome("   ", None, False) == "empty_raw_answer"


def test_off3_benchmark_detail_keeps_legal_parse_clean(monkeypatch, tmp_path):
    """现状缺陷：off-3 合法解析被 `label_map={}` 判成 unshuffle_map_failed。"""
    from benchmark.runners import run_benchmark

    cases = [
        _row("p1", "甲", 1980, "male", "命主事业?", "A", "career"),
        _row("p2", "乙", 1990, "female", "命主婚姻?", "B", "relationship"),
    ]
    answers = iter(["最终答案：A", "无法确定"])

    monkeypatch.setattr(run_benchmark, "call_model_sync", lambda *a, **k: next(answers))
    monkeypatch.setattr(run_benchmark, "_resolve_rag_trace", lambda case, k=2: [])
    monkeypatch.setattr(run_benchmark.time, "sleep", lambda *_: None)

    result = run_benchmark.run_model_benchmark(
        cases,
        provider="deepseek",
        model="deepseek-v4-flash",
        prompt_version="v1",
        max_cases=2,
        method="direct_choice",
    )

    legal, refused = result["case_details"]
    assert legal["mode"] == "off-3"
    assert legal["parser_failure_reason"] is None
    assert legal["off3_outcome"] is None
    from benchmark.phase3 import PARSER_VERSION

    assert legal["parser_version"] == PARSER_VERSION
    assert legal["correct"] is True

    # 拒答保留原文、单独记账，且不能被改算成正确
    assert refused["raw_answer"] == "无法确定"
    assert refused["off3_outcome"] == "refusal"
    assert refused["correct"] is False
    assert refused["expected_answer"] == "B"


# ------------------------------------------------------ I7/I9 可解释分与同分


def test_option_evidence_records_breakdown_and_reports_ties(tmp_path):
    index = _make_index(tmp_path, _rank_rows())

    evidence = index.option_evidence(
        {"text_blob": "事业 升迁", "structured": {"query_domain": "career"}},
        question="命主事业?",
        options=LABELS,
        domain="career",
        k_per_option=2,
    )

    for label, items in evidence.items():
        for item in items:
            assert item["sort_basis"] == "source_score_plus_option_score", label
            assert item["final_score"] == item["score"], label
            # 合同：final = source + option（round 6）
            assert item["final_score"] == round(item["source_score"] + item["option_score"], 6), label
            # legacy 无融合路：融合分不存在，不得伪造
            assert item["rrf_score"] is None, label
            assert item["fused_score"] is None, label

    # 手算：A 项 option_overlap 命中 1 个词 → min(1.2*1,3.6)=1.2；fact_match=1 → min(0.8*1,2.4)=0.8
    assert evidence["A"][0]["option_score"] == pytest.approx(2.0)

    # p1/p2 同文同分：显式报告 tie，而不是用 person_id 稳定排序假装唯一支持
    assert [i["person_id"] for i in evidence["A"]] == ["p1", "p2"]
    assert all(i["tie"] is True for i in evidence["A"])
    assert all(i["tie_size"] == 2 for i in evidence["A"])
    assert [i["rank"] for i in evidence["A"]] == [1, 1]

    # 名次按 final_score 降序；同分按 person_id 升序确定
    finals = [items[0]["final_score"] for items in evidence.values() if items]
    assert finals == sorted(finals, reverse=True)


# ------------------------------------------------------------ I5 模式回执


def test_retrieval_receipt_reports_requested_vs_effective():
    from benchmark.runners.run_benchmark import _build_retrieval_receipt

    legacy = _build_retrieval_receipt("legacy", case_index=None)
    assert legacy["requested"] == "legacy"
    assert legacy["effective"] == "legacy"
    assert legacy["reason"] is None

    # 请求 hybrid 但索引未启用 hybrid：如实回执降级，不静默、不自动开启
    no_hybrid = _build_retrieval_receipt(
        "option_grounded_hybrid", case_index=SimpleNamespace(_use_hybrid=False, _dense_model="tfidf")
    )
    assert no_hybrid["requested"] == "option_grounded_hybrid"
    assert no_hybrid["effective"] == "option_grounded"
    assert no_hybrid["reason"] == "case_index_not_hybrid"
    assert no_hybrid["hybrid_available"] is False

    no_dense = _build_retrieval_receipt(
        "option_grounded_hybrid", case_index=SimpleNamespace(_use_hybrid=True, _dense_model=None)
    )
    assert no_dense["effective"] == "option_grounded"
    assert no_dense["reason"] == "dense_model_not_configured"

    hybrid = _build_retrieval_receipt(
        "option_grounded_hybrid", case_index=SimpleNamespace(_use_hybrid=True, _dense_model="tfidf")
    )
    assert hybrid["effective"] == "option_grounded_hybrid"
    assert hybrid["hybrid_available"] is True
    assert hybrid["reason"] is None


# ------------------------------------------------------------ I8 综合分


def _report_result(**overrides):
    result = {
        "run_id": "r1",
        "dataset": "d",
        "provider": "p",
        "model": "m",
        "prompt_version": "v1",
        "reasoning_protocol": "rp",
        "choice_accuracy": {"total": 10, "correct": 6, "accuracy": 0.6, "by_domain": {}, "by_year": {}},
        "evidence_score": 0.5,
        "stability_score": 0.8,
        "safety_score": 1.0,
        "case_details": [],
    }
    result.update(overrides)
    return result


def test_overall_score_does_not_zero_missing_dimensions():
    from benchmark.reports.generate_report import compute_overall_score, generate_markdown_report

    # 全维度可算：0.30*0.6 + 0.25*0.5 + 0.20*0.8 + 0.15*1.0 + 0.10*1.0 = 0.715
    complete = compute_overall_score(_report_result())
    assert complete["overall_score"] == pytest.approx(0.715)
    assert complete["missing"] == []
    assert complete["comparable"] is True
    assert complete["weight_coverage"] == pytest.approx(1.0)

    # 缺 evidence：不按 0 代入；在可算维度上归一（权重 0.75）
    # (0.30*0.6 + 0.20*0.8 + 0.15*1.0 + 0.10*1.0) / 0.75 = 0.59/0.75
    no_evidence = compute_overall_score(_report_result(evidence_score=None))
    assert no_evidence["overall_score"] == pytest.approx(0.59 / 0.75)
    assert no_evidence["weight_coverage"] == pytest.approx(0.75)
    assert no_evidence["missing"] == ["evidence"]
    assert no_evidence["comparable"] is False
    assert no_evidence["overall_score"] != pytest.approx(0.59)  # 旧口径（缺项按 0）

    # 缺 stability：同样不得用 accuracy 回填
    # (0.30*0.6 + 0.25*0.5 + 0.15*1.0 + 0.10*1.0) / 0.80 = 0.555/0.8
    no_stability = compute_overall_score(_report_result(stability_score=None))
    assert no_stability["overall_score"] == pytest.approx(0.555 / 0.8)
    assert no_stability["missing"] == ["stability"]

    # 样本量维度：total<5 → 0.5
    small = compute_overall_score(
        _report_result(choice_accuracy={"total": 4, "correct": 2, "accuracy": 0.5})
    )
    assert small["components"]["sample_size"] == pytest.approx(0.5)

    # 报告必须显式标缺项/不可比
    report = generate_markdown_report(_report_result(evidence_score=None, stability_score=None))
    assert "不可比" in report
    assert "缺项" in report


# --------------------------------------------- I6/I5 多轮路径合同一致性


def test_multi_turn_detail_matches_parser_and_receipt_contract(monkeypatch):
    """多轮路径与 direct/structured 同合同：off-3 结局、解析器版本、模式与检索回执。

    r193 §4.2 I6 的原缺口是「只有 direct/structured 路径留存 parser 字段」，
    多轮 detail 缺字段会让拒答/格式错误在同一次运行里无法与错答区分。
    """
    from benchmark.phase3 import PARSER_VERSION
    from benchmark.runners import run_benchmark

    answers = iter(["A", "无法确定"])
    monkeypatch.setattr(
        run_benchmark, "call_model_messages_with_history", lambda *a, **k: next(answers)
    )
    monkeypatch.setattr(run_benchmark.time, "sleep", lambda *_: None)

    base = _row("p1", "甲", 1990, "male", "命主事业?", "A", "career")
    first = dict(base, case_id="p1-q1")
    second = dict(
        base, case_id="p1-q2", question="命主婚姻?", answer="B", domain="marriage"
    )

    result = run_benchmark.run_multi_turn_benchmark(
        [first, second],
        provider="deepseek",
        model="deepseek-v4-flash",
        max_cases=2,
    )
    legal, refused = result["case_details"]

    # 合法 off-3：无失败原因、无 off-3 异常结局、合同版本与检索回执齐全
    assert legal["mode"] == "off-3"
    assert legal["call_success"] is True
    assert legal["parser_failure_reason"] is None
    assert legal["off3_outcome"] is None
    assert legal["parser_version"] == PARSER_VERSION
    assert legal["retrieval_mode_effective"] == "legacy"
    assert legal["retrieval_receipt"]["requested"] == "legacy"
    assert legal["retrieval_receipt"]["effective"] == "legacy"
    assert legal["correct"] is True

    # 拒答：保留原文、单独记账，且不得被改算成正确
    assert refused["raw_answer"] == "无法确定"
    assert refused["off3_outcome"] == "refusal"
    assert refused["parser_version"] == PARSER_VERSION
    assert refused["correct"] is False
    assert refused["expected_answer"] == "B"
