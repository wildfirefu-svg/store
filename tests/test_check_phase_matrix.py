"""`scripts/check_phase_matrix.py` 的隔离夹具测试（e466 §2 同族：门要么跑，要么别写）。

阶段矩阵（P01–P12 + P00）此前只被手工跑过一次、没进电池也没测试——本文件把
「矩阵与 task-matrix / 台账 / 残留注册表三者必须对得上」这件事钉住。
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "scripts/check_phase_matrix.py"
ACC_REL = "docs/acceptance/software-delivery/r13-2026-10-22"
PHASES = [f"P{n:02d}" for n in range(13)]
HEADER = (
    "| 阶段 | 名称 | 实现状态 | 证据锚 | 关联未验收残留 | 交付阻断残留 |\n"
    "|---|---|---|---|---|---|\n"
)


def load():
    spec = importlib.util.spec_from_file_location("phase_matrix", MODULE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _rows(overrides: dict[str, list[str]] | None = None) -> str:
    overrides = overrides or {}
    lines = []
    for phase in PHASES:
        cells = overrides.get(phase, [phase, f"阶段{phase}", "implemented", "e001", "—", "无"])
        lines.append("| " + " | ".join(cells) + " |")
    return HEADER + "\n".join(lines) + "\n"


def build(tmp_path: Path, matrix: str | None = None, tasks: dict | None = None,
          entries: list[str] | None = None, residues: list[dict] | None = None,
          unattributed: str = "") -> Path:
    base = tmp_path / ACC_REL
    base.mkdir(parents=True, exist_ok=True)
    task_rows = tasks or {
        p: {"id": p, "name": f"阶段{p}", "status": "implemented", "evidence": ["e001"]}
        for p in PHASES
    }
    (base / "task-matrix.json").write_text(
        json.dumps({"tasks": [{**v, "id": k} for k, v in task_rows.items()]}, ensure_ascii=False),
        encoding="utf-8")
    ids = entries if entries is not None else ["e001"]
    (base / "evidence-index.json").write_text(
        json.dumps({"entries": [{"id": i} for i in ids]}, ensure_ascii=False), encoding="utf-8")
    (base / "residue-registry.json").write_text(
        json.dumps({"items": residues or []}, ensure_ascii=False), encoding="utf-8")
    text = matrix if matrix is not None else _rows()
    if unattributed:
        text += "\n## 未归阶段的未验收残留\n\n" + unattributed + "\n"
    (base / "p01-p12-completion-matrix.md").write_text(text, encoding="utf-8")
    return tmp_path


def test_consistent_matrix_passes(tmp_path):
    root = build(tmp_path)
    assert load().evaluate(root) == []


def test_status_mismatch_is_reported(tmp_path):
    root = build(tmp_path, matrix=_rows({"P03": ["P03", "阶段P03", "prepared", "e001", "—", "无"]}))
    issues = load().evaluate(root)
    assert any("P03" in i and "task-matrix" in i for i in issues), issues


def test_missing_phase_row_is_reported(tmp_path):
    matrix = _rows().replace("| P07 | 阶段P07 | implemented | e001 | — | 无 |\n", "")
    root = build(tmp_path, matrix=matrix)
    issues = load().evaluate(root)
    assert any("P07" in i and "缺这一行" in i for i in issues), issues


def test_unknown_evidence_anchor_is_reported(tmp_path):
    root = build(tmp_path, matrix=_rows({"P05": ["P05", "阶段P05", "implemented", "e999", "—", "无"]}))
    issues = load().evaluate(root)
    assert any("e999" in i for i in issues), issues


def test_phase_residue_must_be_listed(tmp_path):
    residues = [{"id": "R-77", "status": "open", "phase": "P08"}]
    root = build(tmp_path, residues=residues)
    issues = load().evaluate(root)
    assert any("R-77" in i and "漏写" in i for i in issues), issues


def test_unattributed_open_residue_needs_reason(tmp_path):
    residues = [{"id": "R-88", "status": "open"}]
    root = build(tmp_path, residues=residues, unattributed="- R-88：原因太短")
    issues = load().evaluate(root)
    assert any("R-88" in i and "太短" in i for i in issues), issues


def test_duplicate_phase_row_is_reported(tmp_path):
    matrix = _rows() + "| P02 | 阶段P02 | implemented | e001 | — | 无 |\n"
    root = build(tmp_path, matrix=matrix)
    issues = load().evaluate(root)
    assert any("P02" in i and "不止一行" in i for i in issues), issues


def test_extra_phase_row_is_rejected(tmp_path):
    """e467 §3 反例一：矩阵多出 P13，旧实现只遍历预期的 13 行，直接放行。"""
    matrix = _rows() + "| P13 | 多出来的阶段 | implemented | e001 | — | 无 |\n"
    root = build(tmp_path, matrix=matrix)
    issues = load().evaluate(root)
    assert any("P13" in i and "之外" in i for i in issues), issues


def test_evidence_from_another_phase_is_rejected(tmp_path):
    """e467 §3 反例二：把证据换成台账里存在、但不是该阶段的条目。"""
    tasks = {p: {"id": p, "name": f"阶段{p}", "status": "implemented", "evidence": ["e001"]} for p in PHASES}
    tasks["P00"]["evidence"] = ["e001"]
    matrix = _rows({"P00": ["P00", "阶段P00", "implemented", "e001", "—", "无"],
                    "P01": ["P01", "阶段P01", "implemented", "e002", "—", "无"]})
    root = build(tmp_path, matrix=matrix, tasks=tasks, entries=["e001", "e002"])
    issues = load().evaluate(root)
    assert any("e002" in i and "不是 task-matrix.json 里本阶段的证据" in i for i in issues), issues


def test_invalid_phase_value_is_not_masked_by_unattributed_section(tmp_path):
    """e467 §3 反例三：残留写了非法 phase 值，却被列进「暂未归类」小节蒙混过关。"""
    residues = [
        {"id": "R-01", "status": "open", "phase": "P99", "subject": "写错阶段的残留"},
        {"id": "R-02", "status": "open", "subject": "真的没归阶段"},
    ]
    unattributed = "- R-01：暂未归类\n- R-02：暂未归类"
    root = build(tmp_path, residues=residues, unattributed=unattributed)
    issues = load().evaluate(root)
    assert any("R-01" in i and "P99" in i and "不是 P00–P12" in i for i in issues), issues


def test_blocking_residue_must_appear_in_delivery_column(tmp_path):
    """e469：registry 里 blocks_delivery: true 的 open 残留，必须写进「交付阻断残留」列。"""
    residues = [{"id": "R-70", "status": "open", "phase": "P08", "blocks_delivery": True}]
    matrix = _rows({"P08": ["P08", "阶段P08", "implemented", "e001", "R-70", "无"]})
    root = build(tmp_path, matrix=matrix, residues=residues)
    issues = load().evaluate(root)
    assert any("P08" in i and "交付阻断残留" in i and "漏写 R-70" in i for i in issues), issues


def test_non_blocking_residue_in_delivery_column_is_rejected(tmp_path):
    """非阻断残留（blocks_delivery 缺省/False）写进阻断列，会把「能交」说成「不能交」。"""
    residues = [{"id": "R-71", "status": "open", "phase": "P08", "blocks_delivery": False}]
    matrix = _rows({"P08": ["P08", "阶段P08", "implemented", "e001", "R-71", "R-71"]})
    root = build(tmp_path, matrix=matrix, residues=residues)
    issues = load().evaluate(root)
    assert any("P08" in i and "交付阻断残留" in i and "不是交付阻断项" in i for i in issues), issues


def test_resolved_blocking_residue_is_not_required(tmp_path):
    """已结案的阻断项不该再出现在阻断列。"""
    residues = [{"id": "R-72", "status": "resolved", "phase": "P08", "blocks_delivery": True}]
    matrix = _rows({"P08": ["P08", "阶段P08", "implemented", "e001", "—", "R-72"]})
    root = build(tmp_path, matrix=matrix, residues=residues)
    issues = load().evaluate(root)
    assert any("P08" in i and "不是交付阻断项" in i for i in issues), issues


def test_blocker_column_missing_is_reported(tmp_path):
    """旧格式（5 列）矩阵必须被拒，而不是把第 5 列当阻断列读。"""
    matrix = _rows({"P08": ["P08", "阶段P08", "implemented", "e001", "—"]})
    root = build(tmp_path, matrix=matrix)
    issues = load().evaluate(root)
    assert any("P08" in i and "列数不足" in i for i in issues), issues
