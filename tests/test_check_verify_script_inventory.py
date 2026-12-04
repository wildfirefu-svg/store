"""`scripts/check_verify_script_inventory.py` 的隔离夹具测试（e465）。"""
from __future__ import annotations

import importlib.util
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "scripts/check_verify_script_inventory.py"

HEADER = "| 脚本 | 归类 | 说明 |\n|---|---|---|\n"


def load():
    spec = importlib.util.spec_from_file_location("verify_inventory", MODULE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build(tmp_path: Path, rows: str, gates: str = '("scripts/verify_in_battery.py", "pass")',
          battery_text: str | None = None) -> tuple[Path, Path]:
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "scripts").mkdir(exist_ok=True)
    acc = tmp_path / "docs/acceptance/software-delivery/r13-2026-10-22"
    acc.mkdir(parents=True, exist_ok=True)
    (tmp_path / "scripts/verify_in_battery.py").write_text("print('RESULT: PASS')\n", encoding="utf-8")
    (tmp_path / "scripts/verify_manual_one.py").write_text("print('RESULT: PASS')\n", encoding="utf-8")
    (tmp_path / "scripts/verify_needs_input.py").write_text("print('RESULT: PASS')\n", encoding="utf-8")
    (tmp_path / "scripts/run_gate_battery.py").write_text(
        battery_text if battery_text is not None else f"GATES = [{gates}]\n", encoding="utf-8"
    )
    (tmp_path / "AGENTS.md").write_text("跑 `python scripts/verify_manual_one.py` 做手动核验。\n", encoding="utf-8")
    (acc / "acceptance-verification-runbook.md").write_text("# runbook\n", encoding="utf-8")
    (acc / "verify-scripts-inventory.md").write_text(HEADER + rows, encoding="utf-8")
    return tmp_path, acc


CONSISTENT = (
    "| `scripts/verify_in_battery.py` | battery | 每轮电池 |\n"
    "| `scripts/verify_manual_one.py` | manual | AGENTS.md §9 点名 |\n"
    "| `scripts/verify_needs_input.py` | on-demand | 需要候选载荷与安装器才会跑 |\n"
)


def test_consistent_inventory_passes(tmp_path):
    root, acc = build(tmp_path, CONSISTENT)
    assert load().evaluate(root, acc) == []


def test_unclassified_script_is_reported(tmp_path):
    rows = CONSISTENT.replace("| `scripts/verify_needs_input.py` | on-demand | 需要候选载荷与安装器才会跑 |\n", "")
    root, acc = build(tmp_path, rows)
    issues = load().evaluate(root, acc)
    assert any("清单没归类" in i and "verify_needs_input" in i for i in issues), issues


def test_stale_row_is_reported(tmp_path):
    rows = CONSISTENT + "| `scripts/verify_gone.py` | on-demand | 早年的核验脚本 |\n"
    root, acc = build(tmp_path, rows)
    issues = load().evaluate(root, acc)
    assert any("已不存在" in i and "verify_gone" in i for i in issues), issues


def test_battery_kind_must_be_in_gates(tmp_path):
    root, acc = build(tmp_path, CONSISTENT, gates='"scripts/other.py"')
    issues = load().evaluate(root, acc)
    assert any("标为 battery 但不在" in i for i in issues), issues


def test_manual_kind_must_be_named_in_docs(tmp_path):
    rows = CONSISTENT.replace("| `scripts/verify_needs_input.py` | on-demand | 需要候选载荷与安装器才会跑 |",
                              "| `scripts/verify_needs_input.py` | manual | 有人说它是手动的 |")
    root, acc = build(tmp_path, rows)
    issues = load().evaluate(root, acc)
    assert any("标为 manual" in i for i in issues), issues


def test_on_demand_requires_a_real_note(tmp_path):
    rows = CONSISTENT.replace("需要候选载荷与安装器才会跑", "待定")
    root, acc = build(tmp_path, rows)
    issues = load().evaluate(root, acc)
    assert any("说明过短" in i for i in issues), issues


def test_unknown_kind_is_rejected(tmp_path):
    rows = CONSISTENT.replace("| on-demand | 需要候选载荷与安装器才会跑", "| someday | 需要候选载荷与安装器才会跑")
    root, acc = build(tmp_path, rows)
    issues = load().evaluate(root, acc)
    assert any("不在" in i for i in issues), issues


def test_duplicate_row_is_reported(tmp_path):
    rows = CONSISTENT + "| `scripts/verify_manual_one.py` | manual | 又写了一遍 |\n"
    root, acc = build(tmp_path, rows)
    issues = load().evaluate(root, acc)
    assert any("不止一行" in i for i in issues), issues


def test_missing_inventory_file_is_reported(tmp_path):
    root, acc = build(tmp_path, CONSISTENT)
    (acc / "verify-scripts-inventory.md").unlink()
    issues = load().evaluate(root, acc)
    assert any("缺少 verify 脚本清单" in i for i in issues), issues


def test_main_exit_codes(tmp_path, capsys, monkeypatch):
    module = load()
    root_ok, _ = build(tmp_path / "ok", CONSISTENT)
    monkeypatch.setattr("sys.argv", ["x", "--root", str(root_ok)])
    assert module.main() == 0
    assert "RESULT: PASS" in capsys.readouterr().out

    root_bad, _ = build(tmp_path / "bad", CONSISTENT.replace("| `scripts/verify_needs_input.py` | on-demand | 需要候选载荷与安装器才会跑 |\n", ""))
    monkeypatch.setattr("sys.argv", ["x", "--root", str(root_bad)])
    assert module.main() == 1
    assert "RESULT: FAIL" in capsys.readouterr().out


# --- e466：四组隔离反例（原先全都不报错） -------------------------------------

def test_comment_only_mention_does_not_count_as_gate(tmp_path):
    battery = '# GATES = ("scripts/verify_in_battery.py", "pass")\nGATES = []\n'
    root, acc = build(tmp_path, CONSISTENT, battery_text=battery)
    issues = load().evaluate(root, acc)
    assert any("标为 battery 但不在" in i for i in issues), issues


def test_slow_gate_is_not_the_default_battery(tmp_path):
    battery = 'GATES = []\nSLOW_GATES = (("scripts/verify_in_battery.py", "pass"),)\n'
    root, acc = build(tmp_path, CONSISTENT, battery_text=battery)
    issues = load().evaluate(root, acc)
    assert any("标为 battery 但不在" in i for i in issues), issues


def test_gate_declared_on_demand_is_reverse_inconsistent(tmp_path):
    rows = CONSISTENT.replace("| `scripts/verify_in_battery.py` | battery | 每轮电池 |",
                              "| `scripts/verify_in_battery.py` | on-demand | 需要候选载荷才会跑 |")
    root, acc = build(tmp_path, rows)
    issues = load().evaluate(root, acc)
    assert any("反向不一致" in i and "verify_in_battery" in i for i in issues), issues


def test_misspelled_kind_is_reported_alongside_duplicate(tmp_path):
    rows = CONSISTENT + "| `scripts/verify_manual_one.py` | Battery | 又写了一遍，类别还写错 |\n"
    root, acc = build(tmp_path, rows)
    issues = load().evaluate(root, acc)
    assert any("不止一行" in i for i in issues), issues
    assert any("不在" in i and "Battery" in i for i in issues), issues
