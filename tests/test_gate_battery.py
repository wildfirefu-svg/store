from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("mod", ROOT / "scripts/run_gate_battery.py")
mod = importlib.util.module_from_spec(_spec)
assert _spec and _spec.loader
_spec.loader.exec_module(mod)


def _fake_root(tmp_path: Path, monkeypatch, name: str, body: str) -> Path:
    script = tmp_path / "scripts" / f"{name}.py"
    script.parent.mkdir(parents=True, exist_ok=True)
    script.write_text(body, encoding="utf-8")
    monkeypatch.setattr(mod, "_venv_python", lambda root: Path(sys.executable).resolve())
    return script


def _fake_registry(tmp_path: Path, statuses: dict[str, str] | None = None) -> None:
    """最小残留注册表，让 known-fail 的 open 校验有据可查。"""
    data = {"items": [{"id": k, "status": v} for k, v in (statuses or {"R-30": "open"}).items()]}
    target = tmp_path / "docs/acceptance/software-delivery/r13-2026-10-22/residue-registry.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data), encoding="utf-8")


def _symptoms(monkeypatch, *words: str) -> None:
    monkeypatch.setattr(mod, "KNOWN_FAIL_SYMPTOMS", {"scripts/g1.py": tuple(words)})


def test_guard_rejects_missing_venv(tmp_path):
    problems, facts = mod.check(tmp_path)
    assert any("找不到项目虚拟环境解释器" in p for p in problems)
    assert facts["gates"] == []


def test_main_reports_missing_venv_without_crash(tmp_path, capsys):
    """没有 .venv 时 check() 提前返回，main() 不能因缺 undeclared 键抛 KeyError（R-74 现场踩到）。"""
    rc = mod.main(["--root", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 2
    assert "找不到项目虚拟环境解释器" in out
    assert "未声明 0 个" in out


def test_expected_pass_ok(tmp_path, monkeypatch):
    _fake_root(tmp_path, monkeypatch, "g1", "print('RESULT: PASS (fine)')\n")
    problems, facts = mod.check(tmp_path, (("scripts/g1.py", "pass"),))
    assert problems == []
    assert facts["passed"] == 1


def test_expected_pass_but_fail(tmp_path, monkeypatch):
    _fake_root(tmp_path, monkeypatch, "g1", "import sys\nprint('RESULT: FAIL (1 issue)')\nsys.exit(2)\n")
    problems, facts = mod.check(tmp_path, (("scripts/g1.py", "pass"),))
    assert any("预期 PASS" in p for p in problems)
    assert facts["gates"][0]["status"] == "fail"


def test_pass_line_with_nonzero_rc_fails(tmp_path, monkeypatch):
    _fake_root(tmp_path, monkeypatch, "g1", "import sys\nprint('RESULT: PASS')\nsys.exit(1)\n")
    problems, _ = mod.check(tmp_path, (("scripts/g1.py", "pass"),))
    assert problems


def test_no_result_line_fails(tmp_path, monkeypatch):
    _fake_root(tmp_path, monkeypatch, "g1", "print('hello')\n")
    problems, facts = mod.check(tmp_path, (("scripts/g1.py", "pass"),))
    assert any("没有 RESULT 行" in p for p in problems)
    assert facts["gates"][0]["rc"] == 0


def test_known_fail_matches(tmp_path, monkeypatch):
    _fake_registry(tmp_path)
    _symptoms(monkeypatch, "10 chains")
    _fake_root(tmp_path, monkeypatch, "g1", "import sys\nprint('RESULT: FAIL (10 chains)')\nsys.exit(2)\n")
    problems, facts = mod.check(tmp_path, (("scripts/g1.py", "known-fail:R-30"),))
    assert problems == []
    assert facts["known_fail"] == 1
    assert "命中症状" in facts["gates"][0]["detail"]


def test_known_fail_silently_green_is_rejected(tmp_path, monkeypatch):
    _fake_registry(tmp_path)
    _symptoms(monkeypatch, "10 chains")
    _fake_root(tmp_path, monkeypatch, "g1", "print('RESULT: PASS')\n")
    problems, _ = mod.check(tmp_path, (("scripts/g1.py", "known-fail:R-30"),))
    assert any("不许静默变绿" in p for p in problems)


def test_known_fail_reason_drift_is_rejected(tmp_path, monkeypatch):
    """仍是 FAIL，但失败原因换了件——按设计 FAIL 不能继续自动合格。"""
    _fake_registry(tmp_path)
    _symptoms(monkeypatch, "10 chains")
    _fake_root(tmp_path, monkeypatch, "g1",
               "import sys\nprint('[FAIL] 新问题：某个文件不见了')\nprint('RESULT: FAIL (1 issue)')\nsys.exit(2)\n")
    problems, facts = mod.check(tmp_path, (("scripts/g1.py", "known-fail:R-30"),))
    assert any("声明症状一条都没出现" in p for p in problems)
    assert facts["gates"][0]["status"] == "fail"


def test_known_fail_without_declared_symptom_is_rejected(tmp_path, monkeypatch):
    _fake_registry(tmp_path)
    _fake_root(tmp_path, monkeypatch, "g1", "import sys\nprint('RESULT: FAIL (10 chains)')\nsys.exit(2)\n")
    problems, _ = mod.check(tmp_path, (("scripts/g1.py", "known-fail:R-30"),))
    assert any("没有声明症状" in p for p in problems)


def test_known_fail_residue_no_longer_open_is_rejected(tmp_path, monkeypatch):
    _fake_registry(tmp_path, {"R-30": "resolved"})
    _symptoms(monkeypatch, "10 chains")
    _fake_root(tmp_path, monkeypatch, "g1", "import sys\nprint('RESULT: FAIL (10 chains)')\nsys.exit(2)\n")
    problems, _ = mod.check(tmp_path, (("scripts/g1.py", "known-fail:R-30"),))
    assert any("已不在残留注册表的 open 清单里" in p for p in problems)


def test_known_fail_without_residue_id_is_rejected(tmp_path, monkeypatch):
    _fake_registry(tmp_path)
    _fake_root(tmp_path, monkeypatch, "g1", "import sys\nprint('RESULT: FAIL (x)')\nsys.exit(2)\n")
    problems, _ = mod.check(tmp_path, (("scripts/g1.py", "known-fail:"),))
    assert any("没有写明是哪条已知失败" in p for p in problems)


def test_missing_script_fails(tmp_path, monkeypatch):
    monkeypatch.setattr(mod, "_venv_python", lambda root: Path(sys.executable).resolve())
    problems, facts = mod.check(tmp_path, (("scripts/nope.py", "pass"),))
    assert any("门禁脚本不存在" in p for p in problems)
    assert facts["gates"][0]["detail"] == "missing"


def test_timeout_is_failure(tmp_path, monkeypatch):
    _fake_root(tmp_path, monkeypatch, "g1", "import time\ntime.sleep(5)\n")
    problems, _ = mod.check(tmp_path, (("scripts/g1.py", "pass"),), timeout=1)
    assert any("超时" in p for p in problems)


def test_unknown_expectation_fails(tmp_path, monkeypatch):
    _fake_root(tmp_path, monkeypatch, "g1", "print('RESULT: PASS')\n")
    problems, _ = mod.check(tmp_path, (("scripts/g1.py", "weird"),))
    assert any("未知预期" in p for p in problems)


def test_gates_match_documented_scripts():
    """GATES 必须是仓库里真实存在的检查脚本，且不重复。"""
    names = [rel for rel, _ in mod.GATES]
    assert len(names) == len(set(names))
    for rel, expect in mod.GATES:
        assert (ROOT / rel).is_file(), rel
        assert expect == "pass" or expect.startswith("known-fail:")
    known = [rel for rel, expect in mod.GATES if expect.startswith("known-fail:")]
    # 两条「设计上就红」：R-30 断链（修订链）、开工前置门（输出目录已有保全载荷）。
    # 交付载荷核对（R-36）自 e690 起随载荷重建转绿，因此不写死在预期里：它的红只随
    # 「载荷是否早于运行时源码」出现，写死会在载荷重建后反过来把本测试变红。
    # CI lint 扫描面（R-46）已在 e494 按用户裁定排除评审副本，转为 "pass" 门。
    assert sorted(known) == [
        "scripts/check_build_preflight.py",
        "scripts/check_revision_chains.py",
    ]
    for rel, expect in mod.GATES:
        if expect.startswith("known-fail:"):
            assert expect.split(":", 1)[1].strip(), f"{rel} 的 known-fail 没写原因"
            assert mod.KNOWN_FAIL_SYMPTOMS.get(rel), f"{rel} 的 known-fail 没声明症状"


def test_real_repository_two_fast_gates():
    """真跑两条快门，覆盖 subprocess/解析/退出码的真实接线。

    不断言 problems == []：登记过程中台账必然短暂落后于被改文件，那时 ledger 门会真 FAIL，
    断言「必须绿」会让本测试在每一轮中途误报。这里只核接线是否真的发生了。
    """
    problems, facts = mod.check(
        ROOT, (("scripts/check_ledger_consistency.py", "pass"), ("scripts/check_residues.py", "pass"))
    )
    assert len(facts["gates"]) == 2
    for g in facts["gates"]:
        assert isinstance(g["rc"], int)
        assert g["result"], g["script"]
        assert g["result"].startswith(("RESULT: PASS", "RESULT: FAIL")), g["result"]
    assert isinstance(problems, list)


def test_main_json_out(tmp_path, monkeypatch, capsys):
    _fake_root(tmp_path, monkeypatch, "g1", "print('RESULT: PASS')\n")
    out = tmp_path / "battery.json"
    rc = mod.main(["--root", str(tmp_path), "--json-out", str(out)])
    # --root 指向 tmp_path 时 GATES 里的真脚本都不存在 → FAIL，但 JSON 仍要落盘
    assert rc == 2
    assert out.is_file()
    assert "不存在" in out.read_text(encoding="utf-8")


def test_undeclared_check_script_fails(tmp_path, monkeypatch):
    """存在一个 check_*.py 却既不在 GATES 也不在 SLOW_GATES → 必须报出来。"""
    _fake_root(tmp_path, monkeypatch, "check_orphan", "print('RESULT: PASS')\n")
    problems, facts = mod.check(tmp_path, ())
    assert facts["undeclared"] == ["scripts/check_orphan.py"]
    assert any("既未接入 GATES 也未在 SLOW_GATES 声明" in p for p in problems)


def test_declared_slow_gate_not_flagged_as_orphan(tmp_path, monkeypatch):
    _fake_root(tmp_path, monkeypatch, "check_slow", "print('RESULT: PASS')\n")
    monkeypatch.setattr(mod, "SLOW_GATES", (("scripts/check_slow.py", "pass"),))
    problems, facts = mod.check(tmp_path, ())
    assert facts["undeclared"] == []
    assert not any("既未接入" in p for p in problems)


def test_declared_scripts_is_gates_union_slow():
    declared = mod.declared_scripts(mod.GATES)
    for rel, _ in mod.GATES:
        assert rel in declared
    for rel, _ in mod.SLOW_GATES:
        assert rel in declared
        assert rel not in {r for r, _ in mod.GATES}
