from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("gate_state_mod", ROOT / "scripts/check_gate_state_requirements.py")
mod = importlib.util.module_from_spec(_spec)
assert _spec and _spec.loader
_spec.loader.exec_module(mod)

GATES = (("scripts/a.py", "A"), ("scripts/b.py", "B"))
SLOW = (("scripts/s.py", "S"),)


def _row(script: str, status: str, ready: bool, kind: str | None = None, reason: str | None = None) -> dict:
    row = {"script": script, "expect": "pass", "clone_status": status, "clone_ready": ready}
    if kind is not None:
        row["reason_kind"] = kind
    if reason is not None:
        row["reason"] = reason
    return row


def _manifest(tmp_path: Path, rows: list[dict], slow: list[dict] | None = None, totals: dict | None = None) -> Path:
    data = {
        "schema": "xuanjizi.gate-state-requirements",
        "version": 1,
        "reason_kinds": {"ledger_state": "需要未入库台账", "local_env": "本机环境差异"},
        "declared_totals": totals or {"battery_gates": 2, "clone_ready": 1, "needs_local_state": 1},
        "battery_gates": rows,
        "slow_gates": slow if slow is not None else [
            {"script": "scripts/s.py", "clone_status": "pass", "clone_ready": True}
        ],
    }
    path = tmp_path / "gate-state-requirements.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def _clean_rows() -> list[dict]:
    return [
        _row("scripts/a.py", "pass", True),
        _row("scripts/b.py", "fail", False, "ledger_state", "台账本体未入库"),
    ]


def test_current_manifest_matches_battery():
    problems, info = mod.check()
    assert problems == []
    assert info["gates"] == 63
    assert info["clone_ready"] == 33
    assert info["needs_local_state"] == 30


def test_gate_set_must_match_battery(tmp_path):
    rows = _clean_rows() + [_row("scripts/c.py", "pass", True)]
    problems, _ = mod.check(_manifest(tmp_path, rows), gates=GATES, slow_gates=SLOW)
    assert any("scripts/c.py" in p and "陈旧条目" in p for p in problems)
    problems, _ = mod.check(_manifest(tmp_path, _clean_rows()[:1]), gates=GATES, slow_gates=SLOW)
    assert any("scripts/b.py" in p and "未登记" in p for p in problems)


def test_ready_flag_must_agree_with_status(tmp_path):
    rows = [_row("scripts/a.py", "pass", False, "ledger_state", "说不通"), _clean_rows()[1]]
    problems, _ = mod.check(_manifest(tmp_path, rows), gates=GATES, slow_gates=SLOW)
    assert any("clone_ready=False 与 clone_status=pass 矛盾" in p for p in problems)


def test_uncloneable_gate_needs_declared_kind_and_reason(tmp_path):
    rows = [_clean_rows()[0], _row("scripts/b.py", "fail", False, "made_up", "")]
    problems, _ = mod.check(_manifest(tmp_path, rows), gates=GATES, slow_gates=SLOW)
    assert any("reason_kind='made_up' 不在 reason_kinds" in p for p in problems)
    assert any("scripts/b.py: 不可克隆跑的门必须写 reason" in p for p in problems)


def test_clone_ready_gate_must_not_carry_reason(tmp_path):
    rows = [_row("scripts/a.py", "pass", True, "ledger_state", "自相矛盾"), _clean_rows()[1]]
    problems, _ = mod.check(_manifest(tmp_path, rows), gates=GATES, slow_gates=SLOW)
    assert any("仍写 reason/reason_kind" in p for p in problems)


def test_declared_totals_must_follow_per_gate_counts(tmp_path):
    bad = {"battery_gates": 2, "clone_ready": 5, "needs_local_state": 1}
    problems, _ = mod.check(_manifest(tmp_path, _clean_rows(), totals=bad), gates=GATES, slow_gates=SLOW)
    assert any("declared_totals.clone_ready=5" in p for p in problems)


def test_slow_gates_must_cover_battery_slow_list(tmp_path):
    problems, _ = mod.check(_manifest(tmp_path, _clean_rows(), slow=[]), gates=GATES, slow_gates=SLOW)
    assert any("scripts/s.py: 在电池 SLOW_GATES 里但 slow_gates 未登记" in p for p in problems)


def test_clone_report_must_agree_gate_by_gate(tmp_path):
    report = {"facts": {"gates": [
        {"script": "scripts/a.py", "status": "pass"},
        {"script": "scripts/b.py", "status": "pass"},
    ]}}
    path = tmp_path / "battery.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    problems, info = mod.check(_manifest(tmp_path, _clean_rows()), gates=GATES, slow_gates=SLOW,
                               clone_report=path)
    assert info["observed"] == 2
    assert any("scripts/b.py: 实测 pass 与分类表 fail 不符" in p for p in problems)


def test_clone_report_missing_gate_is_incomplete_evidence(tmp_path):
    report = {"facts": {"gates": [{"script": "scripts/a.py", "status": "pass"}]}}
    path = tmp_path / "battery.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    problems, _ = mod.check(_manifest(tmp_path, _clean_rows()), gates=GATES, slow_gates=SLOW,
                            clone_report=path)
    assert any("scripts/b.py: 克隆实测报告里没有这门的结果" in p for p in problems)


def test_unreadable_manifest_is_reported_not_raised(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text("{not json", encoding="utf-8")
    problems, _ = mod.check(path, gates=GATES, slow_gates=SLOW)
    assert any("分类表读不出来" in p for p in problems)
