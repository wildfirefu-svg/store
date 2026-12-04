"""R-21 修复门：混合检索里稠密分支是否真的影响到最终证据排序。

现状（Round 168 实测 e211）：`option_grounded_hybrid` 在 tfidf 与
paraphrase-multilingual-MiniLM 两种稠密后端下，200 条 holdout 的
逐例 gold_rank **完全一致**，说明稠密信号未进入最终排序。

本测试用 xfail(strict) 钉住该缺口：一旦修复（稠密真正参与融合），
下面的断言会转为通过，届时必须同步更新 R-21 与证据。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

import bazi_calculator  # noqa: E402
import bazi_features  # noqa: E402
from case_index import CaseIndex  # noqa: E402

_CORPUS = _ROOT / "benchmark/datasets/baziqa_contest8_2021_2025.jsonl"
_HOLDOUT = _ROOT / ".tmp/r166_holdout200.jsonl"
_ST_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


def _chart(person: dict):
    return bazi_calculator.compute_chart(
        year=int(person.get("birth_year") or 1990),
        month=int(person.get("birth_month") or 1),
        day=int(person.get("birth_day") or 1),
        hour=0,
        gender="male",
        location="Beijing",
    )


@pytest.mark.xfail(strict=True, reason="R-21：稠密分支未影响最终证据排序（Round 168 实测）")
def test_dense_backend_changes_option_evidence() -> None:
    if not _HOLDOUT.exists() or not _CORPUS.exists():
        pytest.skip("holdout 或语料缺失")
    cases = [json.loads(line) for line in _HOLDOUT.read_text(encoding="utf-8").splitlines() if line.strip()][:10]
    outputs = {}
    for model in ("tfidf", _ST_MODEL):
        index = CaseIndex(_CORPUS, use_hybrid=True, dense_model=model)
        per_case = []
        for case in cases:
            features = bazi_features.extract(_chart(case.get("person") or {}))
            evidence = index.option_evidence(
                features,
                question=str(case.get("question") or ""),
                options=list(case.get("options") or []),
                domain=case.get("domain"),
                k_per_option=2,
                retrieval_mode="option_grounded_hybrid",
            )
            per_case.append({k: [item.get("person_id") for item in v] for k, v in evidence.items()})
        outputs[model] = per_case

    left, right = outputs["tfidf"], outputs[_ST_MODEL]
    differing = sum(1 for a, b in zip(left, right) if a != b)
    assert differing >= max(1, len(cases) // 5), (
        f"稠密后端切换后仅 {differing}/{len(cases)} 例证据集不同，稠密分支实际未参与排序"
    )
