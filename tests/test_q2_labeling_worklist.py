"""Q2 标注工单（r193 §T4「开发/标注准备」）——只读、无标签。

钉住三件事：
1. 工单覆盖仓库跟踪语料（3 份 / 100 例）的「剩余可用身份 20 位」（36 位身份 - 16 位开发集）。
   完整 17 份语料（含外部 14 份）时为 70 位（111 - 41），见 2026-12-15 数据可得性裁定；
   且不含开发集（holdout200）的任何 case_id；
2. 量表标签列必须留空（本轮只准备工单，不产出标签）；
3. 每位身份的建议工单行数受限（≤4），且 case_id 可在数据集内追溯。
"""

from __future__ import annotations

import csv
import io
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import q2_labeling_worklist as wl  # noqa: E402


def _holdout_ids() -> set[str]:
    path = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22/evidence/e209-raw/holdout200.jsonl"
    if not path.exists():
        return set()
    return {
        json.loads(line)["case_id"]
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    }


def _dataset_case_ids() -> set[str]:
    ids: set[str] = set()
    for f in sorted((ROOT / "benchmark/datasets").glob("*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                ids.add(json.loads(line).get("case_id"))
    return ids


def test_worklist_covers_pool_excludes_holdout_and_leaves_labels_empty(tmp_path: Path):
    worklist = wl.build_worklist()
    summary = worklist["summary"]

    assert worklist["status"] == "prepared_not_labeled"
    assert summary["identities_total"] == 36
    assert summary["identities_dev"] == 16
    assert summary["identities_pool"] == 20
    assert summary["holdout_case_ids_excluded"] == 200
    assert len(worklist["identities"]) == 20

    rows = wl.write_sheet(worklist, tmp_path / "sheet.csv")
    key_rows = wl.write_key(worklist, tmp_path / "key.csv")
    assert rows == summary["proposed_rows"] == key_rows

    text = (tmp_path / "sheet.csv").read_text(encoding="utf-8-sig")
    records = list(csv.DictReader(io.StringIO(text)))
    assert len(records) == rows
    # 盲标：量表不得携带数据集答案（对照表另存，仅仲裁者可见）
    assert "dataset_answer" not in records[0]
    assert "dataset_answer" in (tmp_path / "key.csv").read_text(encoding="utf-8-sig").splitlines()[0]

    # 1) 开发集 case_id 不得出现在工单里
    holdout = _holdout_ids()
    assert holdout, "holdout200 缺失时本用例没有意义"
    assert not ({r["case_id"] for r in records} & holdout)

    # 2) 标签列全空（本轮不产出标签）
    for record in records:
        assert record["labeler_a_verdict"] == ""
        assert record["labeler_a_note"] == ""
        assert record["labeler_b_verdict"] == ""
        assert record["labeler_b_note"] == ""
        assert record["adjudicated_verdict"] == ""
        assert record["adjudication_note"] == ""

    # 3) 每位身份 ≤4 行，且 case_id 可在数据集内追溯
    per_identity = Counter(r["identity"] for r in records)
    assert max(per_identity.values()) <= 4
    assert set(records[0].keys()) >= {"identity", "case_id", "domain", "question"}

    dataset_ids = _dataset_case_ids()
    assert {r["case_id"] for r in records} <= dataset_ids
