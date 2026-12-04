"""离线评估 option evidence 排序，无需调用 LLM。"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from bazi_features import extract
from case_index import CaseIndex


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with Path(path).open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    return rows


def _case_chart(case: dict[str, Any]) -> dict[str, Any]:
    """复现 benchmark/runners/run_benchmark.py 中的 chart 构造逻辑。"""
    chart = (case or {}).get("chart_input") or {}
    if not chart:
        person = (case or {}).get("person") or {}
        birth = person.get("birth") or {}
        chart = {
            "four_pillars": {},
            "day_master": {},
            "birth_info": {
                "year": birth.get("year"),
                "month": birth.get("month"),
                "day": birth.get("day"),
                "hour": birth.get("hour"),
                "minute": birth.get("minute"),
                "gender": person.get("gender") or "",
            },
        }
    if case and isinstance(chart, dict):
        chart = dict(chart)
        chart["query_domain"] = case.get("domain") or "unknown"
        options = case.get("options") or []
        chart["query_text"] = " ".join(
            [str(case.get("question") or "")] + [str(opt) for opt in options]
        )
    return chart


def _extract_option_label(text: str) -> str:
    text = str(text or "").strip()
    if text and text[0].upper() in "ABCD":
        return text[0].upper()
    return ""


def evaluate(
    dataset_path: Path,
    corpus_path: Path,
    retrieval_mode: str,
    dense_model: str | None,
    reranker_model: str | None,
    dense_cache_path: Path | None = None,
    option_evidence_k: int = 2,
) -> dict[str, Any]:
    os.environ["BAZI_RAG"] = "1"
    os.environ["BAZI_RAG_CORPUS"] = str(corpus_path)

    cases = _load_jsonl(dataset_path)
    holdout_ids: set[str] = set()
    for c in cases:
        for value in (c.get("case_id"), (c.get("person") or {}).get("person_id")):
            if value:
                holdout_ids.add(str(value))
    index = CaseIndex(
        corpus_path,
        use_hybrid=(retrieval_mode == "option_grounded_hybrid"),
        dense_model=dense_model,
        dense_cache_path=dense_cache_path,
        reranker_model=reranker_model,
        forbid_case_ids=holdout_ids,
    )

    top1 = 0
    top1_tied = 0
    top_ties = 0
    top_ties_contain_gold = 0
    top2 = 0
    ranks: list[int] = []
    per_case: list[dict[str, Any]] = []

    for case in cases:
        chart = _case_chart(case)
        features = extract(chart)
        options = list(case.get("options") or [])
        answer = str(case.get("answer") or "").upper()

        evidence = index.option_evidence(
            features,
            question=str(case.get("question") or ""),
            options=options,
            domain=case.get("domain") or chart.get("query_domain"),
            k_per_option=option_evidence_k,
            retrieval_mode=retrieval_mode,
        )

        # 根据每个选项的 top-1 evidence source_answer_option_text 构建投票
        # 投票口径（R-23 修正）：只用「该选项自身 top-1 证据的分」，不再把分数转移给
        # 证据来源答案的字母——旧口径会把 A/C/D 的证据分累加到语料里最常见的来源标签上，
        # 造成选项排序几乎恒定（实测 186/200 首选 B），与证据无关。
        option_scores: dict[str, float] = {}
        for label in ["A", "B", "C", "D"]:
            items = evidence.get(label) or []
            option_scores[label] = float(items[0].get("score", 0.0)) if items else 0.0

        ranked = sorted(option_scores.items(), key=lambda x: -x[1])
        rank_of_gold = next(
            (i for i, (label, _) in enumerate(ranked, start=1) if label == answer),
            None,
        )

        # I9 同分合同：同分不伪装成「独有首选」——把并列最高分显式记录并报告，
        # 但不改变判定口径（同分仍按 A→D 稳定序取首位，正确性口径不变）。
        top_score = ranked[0][1]
        tied_top = [label for label, score in ranked if score == top_score]
        is_top_tie = len(tied_top) > 1

        if rank_of_gold == 1:
            top1 += 1
            if is_top_tie:
                top1_tied += 1
        if is_top_tie:
            top_ties += 1
            if answer in tied_top:
                top_ties_contain_gold += 1
        if rank_of_gold is not None and rank_of_gold <= 2:
            top2 += 1
        if rank_of_gold is not None:
            ranks.append(rank_of_gold)

        per_case.append({
            "case_id": case.get("case_id"),
            "domain": case.get("domain") or chart.get("query_domain"),
            "answer": answer,
            "rank": rank_of_gold,
            "ranked_options": [label for label, _ in ranked],
            "option_scores": {label: round(score, 6) for label, score in ranked},
            "top_tie": is_top_tie,
            "tied_top_labels": tied_top,
            "tie_break": "label_order",
        })

    total = len(cases)
    by_domain: dict[str, dict[str, int]] = {}
    for row in per_case:
        d = row.get("domain") or "unknown"
        slot = by_domain.setdefault(d, {"total": 0, "top1": 0})
        slot["total"] += 1
        if row.get("rank") == 1:
            slot["top1"] += 1
    for slot in by_domain.values():
        slot["top1_rate"] = round(slot["top1"] / slot["total"], 4) if slot["total"] else 0.0
    return {
        "total": total,
        "answer_accuracy_no_llm": top1 / total if total else 0.0,
        "answer_accuracy_note": "证据投票（无 LLM）直接选出的选项与标准答案一致的比例；不等同于 LLM 生成的答案准确率",
        "by_domain": by_domain,
        "retrieval_mode": retrieval_mode,
        "dense_model": dense_model,
        "reranker_model": reranker_model,
        "gold_top1": top1,
        "gold_top1_rate": top1 / total if total else 0.0,
        "gold_top2": top2,
        "gold_top2_rate": top2 / total if total else 0.0,
        "top1_tied": top1_tied,
        "top_ties": top_ties,
        "top_ties_rate": top_ties / total if total else 0.0,
        "top_ties_contain_gold": top_ties_contain_gold,
        "tie_break": "label_order",
        "tie_note": (
            "I9 同分合同：并列最高分按 A→D 稳定序取首位，正确性口径不变；"
            "top_ties 为「无独有首选」的用例数，top1_tied 为其中被计入 gold_top1 的数量"
        ),
        "mean_rank": sum(ranks) / len(ranks) if ranks else None,
        "per_case": per_case,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Hybrid retrieval 离线评估")
    parser.add_argument("--dataset", required=True, help="holdout JSONL 路径")
    parser.add_argument("--corpus", required=True, help="语料库 JSONL 路径")
    parser.add_argument(
        "--retrieval-mode",
        default="option_grounded",
        choices=["option_grounded", "option_grounded_hybrid"],
        help="检索模式",
    )
    parser.add_argument("--dense-model", default=None, help="例如 BAAI/bge-small-zh-v1.5 或 tfidf")
    parser.add_argument("--dense-cache", default=None, help="稠密索引缓存路径（默认：.cache/dense_<model>.pkl）")
    parser.add_argument("--reranker-model", default=None, help="例如 BAAI/bge-reranker-v2-m3")
    parser.add_argument("--option-evidence-k", type=int, default=2)
    parser.add_argument("--output", default=None, help="JSON 输出路径（默认 stdout）")
    args = parser.parse_args(argv)

    result = evaluate(
        dataset_path=Path(args.dataset),
        corpus_path=Path(args.corpus),
        retrieval_mode=args.retrieval_mode,
        dense_model=args.dense_model,
        reranker_model=args.reranker_model,
        dense_cache_path=Path(args.dense_cache) if args.dense_cache else None,
        option_evidence_k=args.option_evidence_k,
    )

    out = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        Path(args.output).write_text(out, encoding="utf-8")
    else:
        print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
