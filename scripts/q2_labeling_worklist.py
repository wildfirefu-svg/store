"""Q2 标注工作清单（只读，零外呼）：为剩余可用命主生成人工标注工单与量表。

背景（裁定 r193 §T4）：≥200 独立命盘的标准不变；现有语料只有 111 位身份键候选，
41 位已用于开发集，剩 70 位（e284 核查 69 干净 / 1 有未分析命盘 / 0 已用于历史评测）。
本脚本只为这 70 位生成「可交给专业标注者」的工单与空量表，不产生任何标签、
不采购语料、不改数据集。

用法：
  python scripts/q2_labeling_worklist.py --out proposals/q2-labeling-worklist.json \
      --sheet proposals/q2-labeling-sheet.csv
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import unicodedata
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import q2_t7_prepare as prep  # noqa: E402  （复用身份键与数据集加载口径）

D = ROOT / "docs" / "acceptance" / "software-delivery" / "r13-2026-10-22"
MAX_CASES_PER_IDENTITY = 4


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def case_domain(case: dict) -> str:
    return str(case.get("domain") or "unknown")


def question_key(case: dict) -> str:
    return prep.norm(str(case.get("question") or ""))


def build_worklist() -> dict:
    cases = prep.load_cases()
    holdout_ids = set()
    if prep.HOLDOUT.exists():
        for line in prep.HOLDOUT.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                holdout_ids.add(json.loads(line).get("case_id"))

    grouped: dict[tuple, list[dict]] = {}
    for case in cases:
        grouped.setdefault(prep.identity_key(case), []).append(case)

    dev_keys = {
        prep.identity_key(case)
        for case in cases
        if case.get("case_id") in holdout_ids
    }
    pool_keys = [k for k in grouped if k not in dev_keys]

    identities = []
    for key in sorted(pool_keys, key=lambda k: prep.identity_label(k)):
        person_cases = sorted(grouped[key], key=lambda c: str(c.get("case_id")))
        birth = (person_cases[0].get("person") or {}).get("birth") or {}

        # 同身份内题干近似对（3-gram Jaccard≥0.8），只用于说明「同一题面多份拷贝」
        gram_sets = [prep.grams(str(c.get("question") or "")) for c in person_cases]
        dup_pairs = 0
        for i in range(len(person_cases)):
            for j in range(i + 1, len(person_cases)):
                if prep.jaccard(gram_sets[i], gram_sets[j]) >= 0.8:
                    dup_pairs += 1

        # 建议工单：按题型去重后，最多取 MAX_CASES_PER_IDENTITY 条，尽量覆盖不同主题
        picked: list[dict] = []
        seen_questions: set[str] = set()
        seen_domains: set[str] = set()
        for case in person_cases:
            if case.get("case_id") in holdout_ids:
                continue
            qk = question_key(case)
            if qk in seen_questions:
                continue
            domain = case_domain(case)
            if domain in seen_domains and len(seen_domains) < MAX_CASES_PER_IDENTITY:
                continue
            picked.append(case)
            seen_questions.add(qk)
            seen_domains.add(domain)
            if len(picked) >= MAX_CASES_PER_IDENTITY:
                break
        if not picked:  # 极端情况下退化为前 N 条（仍去重题面）
            picked = person_cases[:MAX_CASES_PER_IDENTITY]

        identities.append(
            {
                "identity": prep.identity_label(key),
                "identity_key": list(key),
                "birth": {
                    "year": birth.get("year"),
                    "month": birth.get("month"),
                    "day": birth.get("day"),
                    "hour": birth.get("hour"),
                    "minute": birth.get("minute"),
                },
                "gender": (person_cases[0].get("person") or {}).get("gender"),
                "place": birth.get("place"),
                "case_count": len(person_cases),
                "domains": sorted({case_domain(c) for c in person_cases}),
                "dup_pairs_within_identity": dup_pairs,
                "source_files": sorted({c.get("_file", "unknown") for c in person_cases}),
                "proposed_cases": [
                    {
                        "case_id": c.get("case_id"),
                        "domain": case_domain(c),
                        "question": str(c.get("question") or "")[:80],
                        "options_count": len(c.get("options") or []),
                        "dataset_answer": c.get("answer"),
                    }
                    for c in picked
                ],
            }
        )

    dataset_files = sorted(prep.DATASETS.glob("*.jsonl"))
    return {
        "schema": "q2-labeling-worklist@1",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "status": "prepared_not_labeled",
        "purpose": (
            "为 Q2（≥200 独立命盘）准备人工标注工单：现有可用身份 70 位，"
            "每位最多 %d 条去重题面；量表留空，等待专业标注者填写。"
            % MAX_CASES_PER_IDENTITY
        ),
        "inputs": {
            "datasets": [
                {"path": f.relative_to(ROOT).as_posix(), "sha256": sha256(f), "bytes": f.stat().st_size}
                for f in dataset_files
            ],
            "holdout": (
                {"path": prep.HOLDOUT.relative_to(ROOT).as_posix(), "sha256": sha256(prep.HOLDOUT)}
                if prep.HOLDOUT.exists()
                else None
            ),
        },
        "summary": {
            "total_cases": len(cases),
            "identities_total": len(grouped),
            "identities_dev": len(dev_keys),
            "identities_pool": len(identities),
            "proposed_rows": sum(len(i["proposed_cases"]) for i in identities),
            "max_cases_per_identity": MAX_CASES_PER_IDENTITY,
            "holdout_case_ids_excluded": len(holdout_ids),
        },
        "identities": identities,
        "boundaries": [
            "不产生任何标签；labeler_a/labeler_b/adjudicated 列留空",
            "不采购语料、不联系标注方、不调用模型（零外呼）",
            "不改 benchmark/datasets、tests/case_db.json 或任何被跟踪数据",
            "身份数仍为 70，距 ≥200 缺 130 位新命主，需 T4 授权后另行获取",
        ],
    }


def write_sheet(worklist: dict, path: Path) -> int:
    """盲标量表：不含 dataset_answer，避免标注者被数据集答案锚定。"""
    import csv

    path.parent.mkdir(parents=True, exist_ok=True)
    rows = 0
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "identity",
                "case_id",
                "domain",
                "question",
                "options_count",
                "labeler_a_verdict",
                "labeler_a_note",
                "labeler_b_verdict",
                "labeler_b_note",
                "adjudicated_verdict",
                "adjudication_note",
            ]
        )
        for ident in worklist["identities"]:
            for case in ident["proposed_cases"]:
                w.writerow(
                    [
                        ident["identity"],
                        case["case_id"],
                        case["domain"],
                        case["question"],
                        case["options_count"],
                        "",
                        "",
                        "",
                        "",
                        "",
                        "",
                    ]
                )
                rows += 1
    return rows


def write_key(worklist: dict, path: Path) -> int:
    """对照表（仅仲裁者使用）：identity/case_id/dataset_answer。"""
    import csv

    path.parent.mkdir(parents=True, exist_ok=True)
    rows = 0
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["identity", "case_id", "domain", "dataset_answer"])
        for ident in worklist["identities"]:
            for case in ident["proposed_cases"]:
                w.writerow([ident["identity"], case["case_id"], case["domain"], case["dataset_answer"]])
                rows += 1
    return rows


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(ROOT / "proposals" / "q2-labeling-worklist.json"))
    ap.add_argument("--sheet", default=str(ROOT / "proposals" / "q2-labeling-sheet.csv"))
    args = ap.parse_args(argv)

    worklist = build_worklist()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(worklist, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    rows = write_sheet(worklist, Path(args.sheet))
    key_rows = write_key(worklist, Path(args.sheet).with_name("q2-labeling-key.csv"))
    print(
        json.dumps(
            {**worklist["summary"], "sheet_rows": rows, "key_rows": key_rows, "out": str(out)},
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
