"""P00–P12 完成矩阵机械门的行为。"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

import check_task_matrix as ctm  # noqa: E402


def _fixture(tmp_path: Path, rows: list[dict] | None = None) -> tuple[Path, Path]:
    root = tmp_path / "root"
    acc = root / "docs/acceptance/x"
    (acc / "evidence").mkdir(parents=True)
    (root / "scripts").mkdir(parents=True)
    (root / "scripts" / "rule_registry.py").write_text("x = 1\n", encoding="utf-8")
    (acc / "evidence" / "p00-file-identity.json").write_text("{}", encoding="utf-8")
    (acc / "evidence-index.json").write_text(
        json.dumps({"entries": [{"id": "e01"}, {"id": "e02b"}]}), encoding="utf-8"
    )
    if rows is None:
        rows = [
            {"id": f"P{i:02d}", "status": "implemented", "notes": "", "evidence": ["e01"]}
            for i in range(13)
        ]
    (acc / "task-matrix.json").write_text(json.dumps({"tasks": rows}), encoding="utf-8")
    return acc, root


def test_complete_matrix_passes(tmp_path):
    acc, root = _fixture(tmp_path)
    assert ctm.check(acc, root) == []


def test_missing_row_is_reported(tmp_path):
    rows = [
        {"id": f"P{i:02d}", "status": "implemented", "notes": "", "evidence": ["e01"]}
        for i in range(12)
    ]
    acc, root = _fixture(tmp_path, rows)
    problems = ctm.check(acc, root)
    assert any("缺行" in p and "P12" in p for p in problems)


def test_duplicate_and_unknown_id(tmp_path):
    rows = [
        {"id": f"P{i:02d}", "status": "implemented", "notes": "", "evidence": ["e01"]}
        for i in range(13)
    ]
    rows.append({"id": "P01", "status": "implemented", "notes": "", "evidence": ["e01"]})
    rows.append({"id": "P99", "status": "implemented", "notes": "", "evidence": ["e01"]})
    acc, root = _fixture(tmp_path, rows)
    problems = ctm.check(acc, root)
    assert any("重复行" in p and "P01" in p for p in problems)
    assert any("未知任务 id" in p and "P99" in p for p in problems)


def test_bad_status_and_missing_notes(tmp_path):
    rows = [
        {"id": f"P{i:02d}", "status": "implemented", "notes": "", "evidence": ["e01"]}
        for i in range(13)
    ]
    rows[3] = {"id": "P03", "status": "done", "notes": "", "evidence": ["e01"]}
    rows[11] = {"id": "P11", "status": "prepared", "notes": "  ", "evidence": ["e01"]}
    acc, root = _fixture(tmp_path, rows)
    problems = ctm.check(acc, root)
    assert any("status='done'" in p for p in problems)
    assert any("P11" in p and "notes" in p for p in problems)


def test_implemented_requires_evidence_id(tmp_path):
    rows = [
        {"id": f"P{i:02d}", "status": "implemented", "notes": "", "evidence": ["e01"]}
        for i in range(13)
    ]
    rows[5] = {"id": "P05", "status": "implemented", "notes": "", "evidence": ["rule_registry.py"]}
    acc, root = _fixture(tmp_path, rows)
    problems = ctm.check(acc, root)
    assert any("P05" in p and "eNNN" in p for p in problems)


def test_unknown_evidence_id_and_paths(tmp_path):
    rows = [
        {"id": f"P{i:02d}", "status": "implemented", "notes": "", "evidence": ["e01"]}
        for i in range(13)
    ]
    rows[0]["evidence"] = ["e999"]
    rows[1]["evidence"] = ["evidence/p00-file-identity.json", "scripts/rule_registry.py#D_x", "rule_registry.py"]
    rows[2]["evidence"] = ["scripts/nope.py"]
    acc, root = _fixture(tmp_path, rows)
    problems = ctm.check(acc, root)
    assert any("e999" in p for p in problems)
    assert any("scripts/nope.py" in p for p in problems)
    assert not any("p00-file-identity.json" in p for p in problems)
    assert not any("rule_registry.py#" in p for p in problems)


def test_non_array_tasks(tmp_path):
    acc, root = _fixture(tmp_path)
    (acc / "task-matrix.json").write_text(json.dumps({"tasks": {}}), encoding="utf-8")
    assert ctm.check(acc, root) == ["task-matrix.json: tasks 必须是数组"]


def test_broken_json(tmp_path):
    acc, root = _fixture(tmp_path)
    (acc / "task-matrix.json").write_text("{not json", encoding="utf-8")
    problems = ctm.check(acc, root)
    assert len(problems) == 1 and "读不出" in problems[0]
