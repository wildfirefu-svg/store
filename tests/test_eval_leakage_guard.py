"""R-22：评测语料不得包含被测 holdout 用例（case 级守卫）。"""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from case_index import CaseIndex


def _write(path: Path, rows: list[dict]) -> Path:
    path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    return path


def _case(case_id: str) -> dict:
    return {
        "case_id": case_id,
        "person_id": case_id,
        "question": f"问题{case_id}",
        "answer": "A",
        "options": ["A", "B", "C", "D"],
        "person": {"birth": {"year": 1990, "month": 6, "day": 15, "hour": 12, "minute": 0}, "gender": "male"},
    }


def test_corpus_containing_forbidden_case_id_is_rejected(tmp_path: Path) -> None:
    corpus = _write(tmp_path / "corpus_clean.jsonl", [_case("P001-Q1"), _case("H-1")])
    with pytest.raises(ValueError, match="holdout case"):
        CaseIndex(corpus, forbid_case_ids={"H-1"})


def test_corpus_without_forbidden_cases_loads(tmp_path: Path) -> None:
    corpus = _write(tmp_path / "corpus_clean.jsonl", [_case("P001-Q1"), _case("P001-Q2")])
    index = CaseIndex(corpus, forbid_case_ids={"H-1"})
    assert len(index._cases) == 2


def test_evaluate_rejects_leaky_corpus(tmp_path: Path) -> None:
    from scripts.evaluate_hybrid_offline import evaluate

    dataset = _write(tmp_path / "holdout_sample.jsonl", [_case("H-1"), _case("H-2")])
    corpus = _write(tmp_path / "corpus_leaky.jsonl", [_case("P001-Q1"), _case("H-1")])
    # evaluate() 直接写 os.environ；显式快照/还原，避免 BAZI_RAG 泄漏到后续用例
    keys = ("BAZI_RAG", "BAZI_RAG_CORPUS")
    saved = {k: os.environ.get(k) for k in keys}
    try:
        with pytest.raises(ValueError, match="holdout case"):
            evaluate(dataset_path=dataset, corpus_path=corpus, retrieval_mode="option_grounded", dense_model=None, reranker_model=None)
    finally:
        for key, prior in saved.items():
            if prior is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = prior
