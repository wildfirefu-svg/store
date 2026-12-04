"""R-23 回归：评测的选项投票不得把某选项证据的分转移给证据来源答案的字母。

旧实现按 `source_answer_option_text` 的字母把分数累加到「来源选项」，导致分数向语料里
最常见的来源字母聚集（实测 186/200 首选 B），与证据无关；本测试钉住修正后的语义。
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import evaluate_hybrid_offline as ev  # noqa: E402


class _FakeIndex:
    def __init__(self, evidence: dict):
        self._evidence = evidence

    def option_evidence(self, *args, **kwargs):  # noqa: D401
        return self._evidence


def _case():
    return {
        "case_id": "T-1",
        "question": "q",
        "answer": "A",
        "options": ["A. a", "B. b", "C. c", "D. d"],
        "person": {"birth": {"year": 1990, "month": 1, "day": 1, "hour": 12, "gender": "male"}},
    }


def test_vote_ignores_source_answer_label(monkeypatch, tmp_path):
    evidence = {
        # 每个选项自身的分很低，但「来源答案」都指向 B —— 旧实现会让 B 被抬到第一
        "A": [{"score": 10.0, "source_answer_option_text": "B. x"}],
        "B": [{"score": 1.0, "source_answer_option_text": "B. y"}],
        "C": [{"score": 9.0, "source_answer_option_text": "B. z"}],
        "D": [{"score": 8.0, "source_answer_option_text": "B. w"}],
    }
    ds = tmp_path / "ds.jsonl"
    ds.write_text(json.dumps(_case(), ensure_ascii=False) + "\n", encoding="utf-8")
    corpus = tmp_path / "corpus.jsonl"
    corpus.write_text("", encoding="utf-8")

    def fake_load_corpus(*args, **kwargs):
        return [{"person": {}}]

    # evaluate() 直接写 os.environ；pytest 的 delenv 对不存在的键不留 undo，
    # 故显式快照/还原，避免 BAZI_RAG 泄漏到后续用例。
    _ENV_KEYS = ("BAZI_RAG", "BAZI_RAG_CORPUS")
    _saved = {k: os.environ.get(k) for k in _ENV_KEYS}
    monkeypatch.setattr(ev, "CaseIndex", lambda *a, **kw: _FakeIndex(evidence))
    monkeypatch.setattr(ev, "_case_chart", lambda case: {"name": "x", "query_domain": None})
    monkeypatch.setattr(ev, "extract", lambda chart: {})

    try:
        out = ev.evaluate(
            dataset_path=ds,
            corpus_path=corpus,
            retrieval_mode="option_grounded",
            dense_model=None,
            reranker_model=None,
        )
    finally:
        for key, prior in _saved.items():
            if prior is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = prior
    row = out["per_case"][0]
    # 修正后：正确选项 A（10.0）应排第一；旧实现会被 B 的累积分压过
    assert row["ranked_options"][0] == "A"
    assert row["rank"] == 1
