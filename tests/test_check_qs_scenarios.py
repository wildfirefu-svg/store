"""场景行完整性门单测（e451）：删掉整行 Q/S 后，既有门都照旧 PASS，本门必须 FAIL。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_qs_scenarios as qs  # noqa: E402

QG = "\n".join([f"| {gid} 名称 | 判据 | 状态 | 证据 |" for gid in qs.QUALITY_IDS + qs.STABILITY_IDS])
SM = "\n".join([f"| {sid} 义务 | 汇总 | 子句 | C | 0 | 0 |" for sid in qs.STABILITY_IDS]
              + [f"| {sid}-1 | 子句说明 | C（单元级） | tests/x.py:1 | 备注 |" for sid in qs.STABILITY_IDS])


def _acc(tmp_path: Path, qg: str = QG, sm: str = SM) -> Path:
    acc = tmp_path / "acc"
    acc.mkdir(exist_ok=True)
    (acc / "quality-gates.md").write_text(qg, encoding="utf-8")
    (acc / "stability-obligation-assertion-map.md").write_text(sm, encoding="utf-8")
    return acc


def test_complete_documents_pass(tmp_path):
    assert qs.check(_acc(tmp_path)) == []


def test_missing_quality_row_fails(tmp_path):
    qg = "\n".join(l for l in QG.splitlines() if not l.startswith("| Q6"))
    problems = qs.check(_acc(tmp_path, qg=qg))
    assert any("缺场景行 Q6" in p for p in problems)


def test_missing_stability_row_fails(tmp_path):
    qg = "\n".join(l for l in QG.splitlines() if not l.startswith("| S9"))
    problems = qs.check(_acc(tmp_path, qg=qg))
    assert any("缺场景行 S9" in p for p in problems)


def test_missing_stability_summary_fails(tmp_path):
    sm = "\n".join(l for l in SM.splitlines() if not l.startswith("| S4 "))
    problems = qs.check(_acc(tmp_path, sm=sm))
    assert any("缺 S4 汇总行" in p for p in problems)


def test_stability_summary_without_details_fails(tmp_path):
    sm = "\n".join(l for l in SM.splitlines() if not l.startswith("| S1-"))
    problems = qs.check(_acc(tmp_path, sm=sm))
    assert any("S1 没有明细行" in p for p in problems)


def test_duplicate_summary_is_reported(tmp_path):
    sm = SM + "\n| S2 义务 | 汇总 | 子句 | C | 0 | 0 |"
    problems = qs.check(_acc(tmp_path, sm=sm))
    assert any("S2: 汇总行重复出现" in p for p in problems)


def test_missing_documents_fail(tmp_path):
    acc = tmp_path / "empty"
    acc.mkdir(exist_ok=True)
    problems = qs.check(acc)
    assert any("quality-gates.md 不存在" in p for p in problems)
    assert any("稳定性义务映射不存在" in p for p in problems)


def test_main_exit_codes(tmp_path, capsys):
    assert qs.main(["--acc", str(_acc(tmp_path))]) == 0
    assert "RESULT: PASS" in capsys.readouterr().out
    qg = "\n".join(l for l in QG.splitlines() if not l.startswith("| Q8"))
    assert qs.main(["--acc", str(_acc(tmp_path, qg=qg))]) == 1
    assert "RESULT: FAIL" in capsys.readouterr().out
