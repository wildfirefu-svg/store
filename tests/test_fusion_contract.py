"""r181 §2.3：RRF 融合分的合同——融合分显式可见，且「按 _score 排序会丢弃融合位次」是既有行为。"""
from __future__ import annotations

import hybrid_retrieval


def test_rrf_fuse_exposes_fused_score_and_rank():
    a = [{"person_id": "p1"}, {"person_id": "p2"}, {"person_id": "p3"}]
    b = [{"person_id": "p3"}, {"person_id": "p4"}, {"person_id": "p1"}]
    fused = hybrid_retrieval.rrf_fuse([a, b])
    ranks = {it["person_id"]: it["fusion_rank"] for it in fused}
    scores = {it["person_id"]: it["_rrf_score"] for it in fused}
    # p1: 1/61 + 1/63, p3: 1/63 + 1/61 → 同分，按首次出现位次 p1 在前
    assert ranks["p1"] == 1 and ranks["p3"] == 2
    assert abs(scores["p1"] - (1/61 + 1/63)) < 1e-12
    assert "fusion_rank" not in a[0] and "_rrf_score" not in a[0], "输入项不得被就地污染"


def test_rrf_fuse_does_not_rewrite_source_score():
    a = [{"person_id": "p1", "_score": 0.9}, {"person_id": "p2", "_score": 0.1}]
    b = [{"person_id": "p2"}]
    fused = hybrid_retrieval.rrf_fuse([a, b])
    by_id = {it["person_id"]: it for it in fused}
    # p2 融合分更高（两次出现），但源 _score 仍保留原值——说明按 _score 排序会得到相反结论
    assert by_id["p2"]["_rrf_score"] > by_id["p1"]["_rrf_score"]
    assert by_id["p2"]["_score"] == 0.1
    assert by_id["p1"]["_score"] == 0.9


def test_hybrid_retrieve_truncates_after_fusion():
    fused = hybrid_retrieval.hybrid_retrieve(
        sparse_fn=lambda: [{"person_id": f"p{i}"} for i in range(5)],
        dense_fn=lambda: [{"person_id": "d1"}],
        top_k=2,
    )
    assert len(fused) == 2
    assert all("fusion_rank" in it for it in fused)
