"""Q2 评测输入/评分合同回归测试（r181 §2.3 零外呼整改）。

合同定义见 docs/acceptance/software-delivery/r13-2026-10-22/q2-eval-contract.md。
本文件只断言、不修改产品行为：

- 全部 fixture 本地可手算，零模型调用、零网络。
- 产品实现违反合同处，用 ``strict xfail``（修好后 XPASS 会失败，强制同步合同）或
  显式「现状断言」标注，并在注释里给出 file:line 与原因；不假装通过。
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bazi_features import extract
from case_index import CaseIndex

# 一个真实形状的 chart：四项四柱 + day_master + birth_info + query_*。
# 字段形状取自 benchmark/runners/run_benchmark.py:_case_chart 拼装的产物。
CHART = {
    "four_pillars": {
        "year": {"gan": "庚", "zhi": "申"},
        "month": {"gan": "甲", "zhi": "申"},
        "day": {"gan": "己", "zhi": "巳"},
        "hour": {"gan": "壬", "zhi": "申"},
    },
    "day_master": {"gan": "己", "wuxing": "土"},
    "birth_info": {"year": 1980, "gender": "female"},
    "query_domain": "family",
    "query_text": "出身? A 贫穷 B 普通家庭",
}

# 两命主的极小语料：p1 的事实正文里含「普通家庭」，p2 不含。
ROWS = [
    {
        "case_id": "c1",
        "domain": "family",
        "question": "出身?",
        "options": ["A 贫穷", "B 普通家庭"],
        "answer": "B",
        "person": {
            "person_id": "p1",
            "name": "甲",
            "gender": "female",
            "birth": {"year": 1980, "month": 8, "day": 24},
        },
    },
    {
        "case_id": "c2",
        "domain": "family",
        "question": "父亲?",
        "options": ["A 普通", "B 破裂"],
        "answer": "A",
        "person": {
            "person_id": "p2",
            "name": "乙",
            "gender": "male",
            "birth": {"year": 1985, "month": 1, "day": 2},
        },
    },
]


def _make_index(tmp_path: Path) -> CaseIndex:
    corpus = tmp_path / "mini_corpus.jsonl"
    corpus.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in ROWS) + "\n",
        encoding="utf-8",
    )
    return CaseIndex(corpus)


def test_chart_to_features_uses_real_entry_and_has_no_text_field():
    """合同 C1：chart 必须先经 bazi_features.extract 变成 features，再进入检索。

    对应裁定 §2.2：e219 把原始 chart 直接传给 option_evidence，输入合同不同；
    其规则又读 evidence 中不存在的 ``text`` 字段。
    """
    features = extract(CHART)

    assert features["text_blob"] == (
        "日主己土，生于申月（本气庚），年柱庚申，日支巳，时柱壬申，"
        "性别female，生于1980年代，问题领域家庭，"
        "题目选项出身? A 贫穷 B 普通家庭，地支申申巳申"
    )
    structured = features["structured"]
    assert structured["day_master_gan"] == "己"
    assert structured["day_master_wuxing"] == "土"
    assert structured["month_zhi"] == "申"
    assert structured["month_main_qi"] == "庚"
    assert structured["birth_decade"] == 1980
    assert structured["query_domain"] == "family"
    assert structured["query_text"] == CHART["query_text"]

    # e219 缺陷：读 features["text"] / features["structured"]["text"]。
    # 真实入口只返回这两个键，且 structured 内没有 "text"。
    assert set(features) == {"text_blob", "structured"}
    assert "text" not in structured

    # 缺字段的 chart 不抛错，且由四柱推导日主与五行（bazi_features.py:56-118）。
    minimal = extract({"four_pillars": {"day": {"gan": "甲"}}})
    assert minimal["structured"]["day_master_gan"] == "甲"
    assert minimal["structured"]["day_master_wuxing"] == "木"
    assert minimal["text_blob"] == "日主甲木，问题领域综合"


def test_option_label_and_hand_calculated_option_score(tmp_path):
    """合同 C2/C4：选项标签来自文本前缀；option_score 可手算；空值不记满分。

    手算依据 case_index.py:752-766：
      hits = 选项词 ∩ case.text_blob
      base = min(1.2 * len(unique_hits), 3.6)
      fact_bonus = min(0.8 * fact_match_score, 2.4)
      option_score = round(base + fact_bonus, 6)
    """
    index = _make_index(tmp_path)

    # 标签由文本首字母决定（case_index.py:636-640），与选项位置解耦。
    assert [
        index._option_label(i, option)
        for i, option in enumerate(["A 普通家庭", "B 婚姻", "C 疾病", "D 财运"])
    ] == ["A", "B", "C", "D"]
    assert [
        index._option_label(i, option)
        for i, option in enumerate(["B 甲", "A 乙", "C 丙", "D 丁"])
    ] == ["B", "A", "C", "D"]
    # 完全没有前缀的选项才回退到位置。
    assert [
        index._option_label(i, option) for i, option in enumerate(["甲", "乙"])
    ] == ["A", "B"]

    assert CaseIndex._clean_option_text("A 普通家庭") == "普通家庭"
    # 4 个不重复命中：普通家庭 / 普通家 / 通家庭 / 家庭，按 (-len, 词) 排序。
    assert CaseIndex._option_overlap_terms("A 普通家庭") == [
        "普通家庭",
        "普通家",
        "通家庭",
        "家庭",
    ]

    p1 = next(case for case in index._cases if case["person_id"] == "p1")
    score, reasons = index._score_option_evidence(p1, "A 普通家庭")
    # base = min(1.2 * 4, 3.6) = 3.6；fact_match = 4 词 → bonus = min(0.8 * 4, 2.4) = 2.4
    assert score == 6.0
    assert reasons == ["option_overlap:普通家庭,普通家,通家庭,家庭", "fact_match:4"]

    # 无 facts：只有 base，不送 fact_bonus，也不记满分。
    assert index._score_option_evidence(
        {"text_blob": "普通家庭", "facts": []}, "A 普通家庭"
    ) == (3.6, ["option_overlap:普通家庭,普通家,通家庭,家庭"])

    # 完全无重叠 / 空选项正文：0.0，绝不记满分（§2.2 第四项缺陷）。
    assert index._score_option_evidence(p1, "A 贫穷") == (0.0, [])
    assert index._score_option_evidence(p1, "") == (0.0, [])

    # 证据条目字段集（case_index.py:768-786）：既有 8 个可追溯字段，没有 "text"；
    # T5（r193 §4.2 I7）再补 9 个可解释分/同分字段，其余键不得随意增长。
    evidence = index.option_evidence(
        {"text_blob": "出身", "structured": {}},
        question="",
        options=["A 普通家庭", "B 贫穷"],
        k_per_option=1,
    )
    assert set(evidence) == {"A", "B", "C", "D"}
    item = evidence["A"][0]
    traceable = {
        "case_id",
        "person_id",
        "score",
        "stance",
        "match_reasons",
        "fact_excerpt",
        "source_answer_option_text",
        "source_domain",
    }
    explainable = {
        "source_score",
        "option_score",
        "rrf_score",
        "fused_score",
        "final_score",
        "sort_basis",
        "rank",
        "tie",
        "tie_size",
    }
    assert traceable <= set(item)
    assert set(item) == traceable | explainable
    assert "text" not in item
    assert item["fact_excerpt"] == "出身? -> B 普通家庭"
    assert item["source_answer_option_text"] == "B 普通家庭"
    assert item["stance"] == "related"


def test_tie_break_is_deterministic_and_permutation_invariance_is_a_gap(tmp_path):
    """合同 C3：同分排序确定；标签→文本映射在选项排列下不变。

    但「证据分配」在排列下并不不变 —— 这是实现缺口 I2，用 strict xfail 记录。
    """
    index = _make_index(tmp_path)

    # 全 0 分时按 (person_id, birth_year, name) 升序，确定性 tie-break。
    tied = index.top_k_cases({"text_blob": "zzz", "structured": {}}, k=5)
    assert [(case["person_id"], case["_score"]) for case in tied] == [
        ("p1", 0.0),
        ("p2", 0.0),
    ]

    options_a = ["A 普通家庭", "B 贫穷", "C 中产", "D 大富"]
    options_b = ["C 中产", "A 普通家庭", "D 大富", "B 贫穷"]
    labels_a = [index._option_label(i, option) for i, option in enumerate(options_a)]
    labels_b = [index._option_label(i, option) for i, option in enumerate(options_b)]
    assert labels_a == ["A", "B", "C", "D"]
    assert labels_b == ["C", "A", "D", "B"]
    by_label_a = {label: options_a[i] for i, label in enumerate(labels_a)}
    by_label_b = {label: options_b[i] for i, label in enumerate(labels_b)}
    assert by_label_a == by_label_b


def test_option_evidence_is_permutation_invariant(tmp_path):
    """合同 C3：选项换位后，同一 label 的证据来源不变（缺口 I2 已修）。"""
    index = _make_index(tmp_path)
    options_a = ["A 普通家庭", "B 贫穷", "C 中产", "D 大富"]
    options_b = ["C 中产", "A 普通家庭", "D 大富", "B 贫穷"]
    features = {"text_blob": "出身", "structured": {}}

    evidence_a = index.option_evidence(
        features, question="", options=options_a, k_per_option=1
    )
    evidence_b = index.option_evidence(
        features, question="", options=options_b, k_per_option=1
    )

    def sources(evidence):
        return {
            label: [item["person_id"] for item in evidence.get(label) or []]
            for label in "ABCD"
        }

    assert sources(evidence_a) == sources(evidence_b)


def test_hybrid_final_sort_is_source_score_plus_option_score(tmp_path, monkeypatch):
    """合同 C5：hybrid 分支最终按「源 _score + option_score」排序，RRF 只进候选池。

    手算（case_index.py:838-898 + hybrid_retrieval.py:37,46-47）：
      k=60；sparse 顺序 [px,py,pz]，dense 顺序 [py,pz]
      rrf(px) = 1/61
      rrf(py) = 1/62 + 1/61
      rrf(pz) = 1/63 + 1/62
      option_score("A 普通家庭")：px 无命中=0.0，py/pz 各 4 命中+4 词=6.0
      _score = 源 _score + option_score → px 0.9、py 6.5、pz 6.1
    """
    index = _make_index(tmp_path)
    index._use_hybrid = True

    px = {
        "person_id": "px",
        "case_id": "cx",
        "name": "X",
        "birth_year": 1970,
        "text_blob": "无关",
        "facts": [],
        "_score": 0.9,
    }
    py = {
        "person_id": "py",
        "case_id": "cy",
        "name": "Y",
        "birth_year": 1971,
        "text_blob": "普通家庭",
        "facts": ["q -> B 普通家庭"],
        "_score": 0.5,
    }
    pz = {
        "person_id": "pz",
        "case_id": "cz",
        "name": "Z",
        "birth_year": 1972,
        "text_blob": "普通家庭 普通家",
        "facts": ["q -> B 普通家庭"],
        "_score": 0.1,
    }
    monkeypatch.setattr(
        index, "top_k_cases", lambda features, k=20: [dict(px), dict(py), dict(pz)]
    )
    monkeypatch.setattr(
        index, "top_k_cases_dense", lambda query, k=20: [dict(py), dict(pz)]
    )
    features = {"text_blob": "q", "structured": {}, "option_query": "q 选项 普通家庭"}

    ranked = index._option_evidence_hybrid(features, "A 普通家庭", k_per_option=3)

    assert [(case["person_id"], case["_score"]) for case in ranked] == [
        ("py", 6.5),
        ("pz", 6.1),
        ("px", 0.9),
    ]
    assert all(
        case["_sort_basis"] == "source_score_plus_option_score" for case in ranked
    )
    # RRF 分只作为候选池/贡献记录，不参与最终排序。
    assert ranked[0]["_rrf_score"] == pytest.approx(1 / 61 + 1 / 62)
    assert ranked[1]["_rrf_score"] == pytest.approx(1 / 62 + 1 / 63)
    assert ranked[2]["_rrf_score"] == pytest.approx(1 / 61)
    assert ranked[0]["_fused_score"] == pytest.approx(1 / 61 + 1 / 62 + 6.0)


def test_final_sort_ignores_rrf_order_when_option_score_is_zero(tmp_path, monkeypatch):
    """合同 C5 的判别用例：option_score 全 0 时，最终顺序必须回到源 _score，

    而不是 RRF 顺序。若改成按 _rrf_score/_fused_score 排序，顺序会翻转。
    """
    index = _make_index(tmp_path)
    index._use_hybrid = True

    cases = [
        {
            "person_id": "px",
            "name": "X",
            "birth_year": 1970,
            "text_blob": "无关",
            "facts": [],
            "_score": 0.9,
        },
        {
            "person_id": "py",
            "name": "Y",
            "birth_year": 1971,
            "text_blob": "普通家庭",
            "facts": [],
            "_score": 0.5,
        },
        {
            "person_id": "pz",
            "name": "Z",
            "birth_year": 1972,
            "text_blob": "普通家庭 普通家",
            "facts": [],
            "_score": 0.1,
        },
    ]
    monkeypatch.setattr(
        index, "top_k_cases", lambda features, k=20: [dict(c) for c in cases]
    )
    monkeypatch.setattr(
        index, "top_k_cases_dense", lambda query, k=20: [dict(cases[1]), dict(cases[2])]
    )
    features = {"text_blob": "q", "structured": {}, "option_query": "q 选项 毫不相关"}

    ranked = index._option_evidence_hybrid(features, "A 毫不相关", k_per_option=3)

    # option_score 全 0 → _score 保持源相似度顺序 px > py > pz。
    assert [(case["person_id"], case["_score"]) for case in ranked] == [
        ("px", 0.9),
        ("py", 0.5),
        ("pz", 0.1),
    ]
    # 若按 RRF 排序则是 py > pz > px —— 两种口径在这里可区分。
    by_rrf = sorted(ranked, key=lambda case: -case["_rrf_score"])
    assert [case["person_id"] for case in by_rrf] == ["py", "pz", "px"]
    # option_score 全 0 时 _fused_score 就等于 _rrf_score（前者 round 到 6 位）。
    assert all(
        case["_fused_score"] == round(case["_rrf_score"], 6) for case in ranked
    )


def test_empty_option_text_contributes_no_support_and_no_coverage(
    tmp_path,
):
    """合同 C6：空选项正文不产生证据，也不被算作覆盖（缺口 I1 已修）。

    空正文（缺项或只剩标签）在 ``case_index.option_evidence`` 里直接返回空列表，
    因此 ``run_benchmark._resolve_option_evidence_trace`` 的
    ``len(evidence.get(label) or [])`` 覆盖口径自然为 0。
    """
    index = _make_index(tmp_path)

    evidence = index.option_evidence(
        {"text_blob": "出身", "structured": {}},
        question="",
        options=["", "B 贫穷"],
        k_per_option=1,
    )
    assert evidence["A"] == []
    # 越界缺项（C/D）同样是空选项，不得靠题面检索冒充候选。
    assert evidence["C"] == []
    assert evidence["D"] == []
    coverage = {label: len(evidence.get(label) or []) for label in "ABCD"}
    assert coverage == {"A": 0, "B": 1, "C": 0, "D": 0}



def test_shuffle_options_strips_space_separated_label_prefix():
    """合同 C4：标签前缀为「A 」（空格分隔）时也必须剥掉，避免重标号出双标签。

    旧实现只认 ``.、)．`` 分隔符，``A 财运`` 被当作正文，重标号后变成
    ``B. A 财运``（缺口 I4）。
    """
    from benchmark.runners.shuffle_options import _strip_prefix, shuffle_options

    assert _strip_prefix("A 财运") == "财运"
    assert _strip_prefix("B、婚姻") == "婚姻"
    assert _strip_prefix("C) 疾病") == "疾病"
    assert _strip_prefix("事业") == "事业"

    row = {"options": ["A 财运", "B 婚姻", "C 疾病", "D 事业"], "answer": "A"}
    out = shuffle_options(row, seed=7)

    bodies = [option.split(". ", 1)[1] for option in out["options"]]
    assert sorted(bodies) == sorted(["财运", "婚姻", "疾病", "事业"])
    assert not any(body[:2] in {"A ", "B ", "C ", "D "} for body in bodies)

    # 答案字母跟着正文走：新答案指向的主体必须仍是「财运」。
    answer_body = out["options"]["ABCD".index(out["answer"])].split(". ", 1)[1]
    assert answer_body == "财运"
