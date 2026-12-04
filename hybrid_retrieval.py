from __future__ import annotations

from collections.abc import Callable
from typing import Any


def rrf_fuse(
    rankings: list[list[dict[str, Any]]],
    k: int = 60,
    id_key: str = "person_id",
) -> list[dict[str, Any]]:
    """对多个排序列表做 Reciprocal Rank Fusion。

    得分 = sum(1 / (k + rank))，rank 从 1 开始。
    返回统一排序后的列表，返回的 dict 是输入中首次出现项的浅拷贝。

    合同（r181 §2.3）：融合结果把融合分显式写在 `_rrf_score`、融合位次写在
    `fusion_rank`；**不改写输入项的 `_score`**（那是各源自身的相似度分）。
    调用方若按 `_score` 排序，融合位次会被上游分数覆盖——需要融合语义时必须
    按 `_rrf_score` 排序，不得继续沿用 `_score`。
    """
    if not rankings:
        return []

    scores: dict[str, float] = {}
    first_seen: dict[str, dict[str, Any]] = {}
    first_rank: dict[str, int] = {}

    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            item_id = str(item.get(id_key, ""))
            if not item_id:
                continue
            if item_id not in first_seen:
                first_seen[item_id] = dict(item)
                first_rank[item_id] = rank
            scores[item_id] = scores.get(item_id, 0.0) + 1.0 / (k + rank)

    ranked_ids = sorted(
        scores.keys(),
        key=lambda iid: (-scores[iid], first_rank[iid], iid),
    )
    fused: list[dict[str, Any]] = []
    for fusion_rank, iid in enumerate(ranked_ids, start=1):
        item = first_seen[iid]
        item["_rrf_score"] = scores[iid]
        item["fusion_rank"] = fusion_rank
        fused.append(item)
    return fused


def hybrid_retrieve(
    sparse_fn: Callable[[], list[dict[str, Any]]],
    dense_fn: Callable[[], list[dict[str, Any]]],
    top_k: int = 20,
    k: int = 60,
) -> list[dict[str, Any]]:
    """分别从稀疏源和稠密源取排序结果，RRF 融合后返回 top-K 候选池。"""
    sparse = sparse_fn()
    dense = dense_fn()
    fused = rrf_fuse([sparse, dense], k=k)
    return fused[:top_k]
