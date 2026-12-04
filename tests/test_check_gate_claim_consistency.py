"""`scripts/check_gate_claim_consistency.py` 的隔离测试（e482）。

被测行为：质量门清单里「某门禁脚本全过」的宣称，必须与该脚本在电池里的预期（pass / known-fail）一致。
关键反例是真实缺陷：Q8 曾宣称 `verify_release_manifest.py` ALL PASS，而它在电池里是 known-fail:R-36；
同格里顺带提到的已结案残留号（R-16）不能算交代当前失败。
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import check_gate_claim_consistency as gate  # noqa: E402

ROW_HEAD = "| # | 门 | 状态 | 依据 |\n|---|---|---|---|\n"

BATTERY = """GATES = (
    ("scripts/check_alpha.py", "pass"),
    ("scripts/check_delta.py", "known-fail:R-36"),
)
SLOW_GATES = ()
"""


def _make(tmp_path: Path, rows: str, *, inventory: str = "", with_scripts=("check_alpha", "check_delta")) -> tuple[Path, Path]:
    root = tmp_path / "root"
    acc = root / "docs" / "acc"
    (root / "scripts").mkdir(parents=True)
    (acc).mkdir(parents=True)
    (root / "scripts" / "run_gate_battery.py").write_text(BATTERY, encoding="utf-8")
    for name in with_scripts:
        (root / "scripts" / f"{name}.py").write_text("print('x')\n", encoding="utf-8")
    (acc / "quality-gates.md").write_text("# gates\n\n" + ROW_HEAD + rows, encoding="utf-8")
    if inventory:
        (acc / "verify-scripts-inventory.md").write_text("# inventory\n\n| 脚本 | 类别 | 说明 |\n|---|---|---|\n" + inventory, encoding="utf-8")
    return acc, root


def test_claim_matching_pass_expectation_is_clean(tmp_path):
    acc, root = _make(tmp_path, "| Q1 | 部分 | `scripts/check_alpha.py` **ALL PASS 0 warning** | x |\n")

    problems, facts = gate.evaluate(acc, root)

    assert problems == []
    assert facts["claims"] == 1


def test_claim_against_known_fail_is_reported(tmp_path):
    acc, root = _make(tmp_path, "| Q8 | 部分 | `scripts/check_delta.py` **ALL PASS 0 warning** | x |\n")

    problems, _ = gate.evaluate(acc, root)

    assert len(problems) == 1
    assert "known-fail" in problems[0] and "R-36" in problems[0]


def test_acknowledging_the_failure_in_words_is_clean(tmp_path):
    acc, root = _make(tmp_path, "| Q8 | 部分 | `scripts/check_delta.py` 按设计 FAIL（载荷早于源码） | x |\n")

    assert gate.evaluate(acc, root)[0] == []


def test_acknowledging_with_the_bound_residue_is_clean(tmp_path):
    acc, root = _make(tmp_path, "| Q8 | 部分 | `scripts/check_delta.py` 现为 R-36 | x |\n")

    assert gate.evaluate(acc, root)[0] == []


def test_mentioning_a_different_closed_residue_does_not_count(tmp_path):
    """真实缺陷形态：宣称全过，顺手提一句已关闭的 R-16，不算交代 R-36。"""
    acc, root = _make(
        tmp_path,
        "| Q8 | 部分 | `scripts/check_delta.py` **ALL PASS 0 warning**（**R-16 由 e330 再次关闭**） | x |\n",
    )

    problems, _ = gate.evaluate(acc, root)

    assert len(problems) == 1, problems


def test_reference_to_missing_script_is_reported(tmp_path):
    acc, root = _make(tmp_path, "| Q1 | 部分 | `scripts/check_missing.py` | x |\n")

    problems, _ = gate.evaluate(acc, root)

    assert any("不存在" in p for p in problems)


def test_gate_script_without_registered_run_path_is_reported(tmp_path):
    acc, root = _make(
        tmp_path,
        "| Q1 | 部分 | `scripts/check_orphan.py` | x |\n",
        with_scripts=("check_alpha", "check_delta", "check_orphan"),
    )

    problems, _ = gate.evaluate(acc, root)

    assert any("既不在电池" in p for p in problems)


def test_manual_entrypoint_counts_as_registered(tmp_path):
    acc, root = _make(
        tmp_path,
        "| Q7 | 部分 | `scripts/verify_flow.py` 已真跑 PASS | x |\n",
        inventory="| scripts/verify_flow.py | manual | AGENTS.md §9 点名 |\n",
        with_scripts=("check_alpha", "check_delta", "verify_flow"),
    )

    assert gate.evaluate(acc, root)[0] == []


def test_measurement_script_claims_are_out_of_scope(tmp_path):
    """测量工具（q2_*）不是门，行内措辞不归本门管辖。"""
    acc, root = _make(
        tmp_path,
        "| Q2 | 部分 | 用 `scripts/q2_pool.py` 实测 2,609 个命盘 ALL PASS | x |\n",
        with_scripts=("check_alpha", "check_delta", "q2_pool"),
    )

    assert gate.evaluate(acc, root)[0] == []


def test_missing_quality_gates_document_is_reported(tmp_path):
    root = tmp_path / "root"
    (root / "scripts").mkdir(parents=True)
    (root / "scripts" / "run_gate_battery.py").write_text(BATTERY, encoding="utf-8")

    problems, _ = gate.evaluate(root / "docs" / "acc" / "nowhere", root)

    assert problems and "缺少" in problems[0]


def test_main_exit_codes(tmp_path, capsys):
    good_acc, good_root = _make(tmp_path / "ok", "| Q1 | 部分 | `scripts/check_alpha.py` | x |\n")
    bad_acc, bad_root = _make(tmp_path / "bad", "| Q8 | 部分 | `scripts/check_delta.py` **ALL PASS** | x |\n")

    assert gate.main(["--acc", str(good_acc), "--root", str(good_root)]) == 0
    assert gate.main(["--acc", str(bad_acc), "--root", str(bad_root)]) == 1

    out = capsys.readouterr().out
    assert "RESULT: PASS" in out and "RESULT: FAIL" in out


@pytest.mark.parametrize("claim", ["ALL PASS", "全部通过", "0 warning", "0 failure"])
def test_all_claim_wordings_are_recognised(tmp_path, claim):
    acc, root = _make(tmp_path / claim.replace(" ", "_"), f"| Q8 | 部分 | `scripts/check_delta.py` {claim} | x |\n")

    problems, _ = gate.evaluate(acc, root)

    assert len(problems) == 1, problems
