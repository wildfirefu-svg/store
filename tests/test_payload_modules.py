"""载荷模块义务检查的测试（e430）。

纯函数用构造的模块表覆盖，真实载荷只在文件存在时冒烟，避免测试依赖 847 MB 产物。
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_payload_modules.py"


def load_module():
    spec = importlib.util.spec_from_file_location("check_payload_modules", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


checker = load_module()
ALL_MODULES = (
    list(checker.REQUIRED_MODULES)
    + list(checker.EXPECTED_DEPENDENCIES)
    + list(checker.EXCLUDED_BY_DESIGN)
    + list(checker.SENTINEL_MODULES)
)


def test_evaluate_all_present():
    facts = checker.evaluate(ALL_MODULES + ["torch.utils.data", "zeri.core"])
    assert facts["missing_required"] == []
    assert facts["missing_dependencies"] == []
    assert facts["missing_sentinels"] == []
    assert facts["required"]["zeri"] == 2


def test_evaluate_flags_missing_required():
    names = [m for m in ALL_MODULES if m != "hehun"]
    facts = checker.evaluate(names)
    assert facts["missing_required"] == ["hehun"]


def test_excluded_by_design_is_reported_not_failed():
    """R-48 排除的栈缺失只是信息，不构成失败（r131 干净构建）。"""
    names = [m for m in ALL_MODULES if m not in checker.EXCLUDED_BY_DESIGN]
    facts = checker.evaluate(names)
    assert facts["missing_dependencies"] == []
    assert facts["missing_required"] == []
    assert all(count == 0 for count in facts["excluded_by_design"].values())


def test_prefix_matching_is_not_loose():
    """`zeri` 不能被 `zerian` 之类的前缀冒充。"""
    names = [m for m in ALL_MODULES if m not in ("zeri", "hehun")] + ["zerian", "hehun_helper"]
    facts = checker.evaluate(names)
    assert facts["missing_required"] == ["zeri", "hehun"]


def test_missing_sentinel_marks_scanner_unreliable():
    names = [m for m in ALL_MODULES if m != "api_server"]
    facts = checker.evaluate(names)
    assert facts["missing_sentinels"] == ["api_server"]


def test_unreadable_payload_exits_two(tmp_path, capsys):
    bogus = tmp_path / "not-an-exe.exe"
    bogus.write_bytes(b"MZ not really a pyinstaller archive")
    code = checker.main(["--exe", str(bogus)])
    assert code == 2
    out = capsys.readouterr().out
    assert "不可采信" in out
    assert "PASS" not in out


def test_missing_file_exits_two(tmp_path):
    assert checker.main(["--exe", str(tmp_path / "absent.exe")]) == 2


@pytest.mark.parametrize(
    "exe_path",
    [
        ROOT / "dist" / "XuanJiZi" / "XuanJiZi.exe",
        ROOT / "dist" / "preserved" / "r126-20261117" / "payload" / "XuanJiZi.exe",
    ],
)
def test_real_payloads_give_a_verdict(exe_path: Path, tmp_path, capsys):
    """真实载荷（存在时）必须给出明确结论，不能靠崩溃冒充通过。"""
    if not exe_path.exists():
        pytest.skip(f"载荷不存在：{exe_path}")
    out = tmp_path / "mods.json"
    code = checker.main(["--exe", str(exe_path), "--json-out", str(out)])
    captured = capsys.readouterr().out
    assert code in (0, 1)
    assert "RESULT:" in captured
    assert out.exists()
