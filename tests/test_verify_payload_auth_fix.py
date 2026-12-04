from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "verify_payload_auth_fix.py"


def _load():
    spec = importlib.util.spec_from_file_location("verify_payload_auth_fix", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MOD = _load()


def test_scan_code_collects_nested_constants():
    code = compile(
        'def outer():\n'
        '    def inner():\n'
        '        return "/api/auth/login"\n'
        '    return inner()\n',
        "<test>", "exec",
    )
    consts, _ = MOD.scan_code(code)
    assert "/api/auth/login" in consts


def test_scan_code_collects_names():
    code = compile(
        'def handler(request):\n'
        '    return _same_origin(request)\n',
        "<test>", "exec",
    )
    _, names = MOD.scan_code(code)
    assert "_same_origin" in names


def test_missing_payload_directory_is_reported(tmp_path):
    problems, facts = MOD.check_payload(tmp_path / "NoSuchPayload")
    assert problems and "auth.js" in problems[0]
    assert facts["auth_js"] is False


def test_payload_without_auth_js_reports_it(tmp_path):
    payload = tmp_path / "XuanJiZi"
    (payload / "_internal" / "static" / "js").mkdir(parents=True)
    problems, facts = MOD.check_payload(payload)
    assert facts["auth_js"] is False
    assert any("auth.js" in p for p in problems)
    assert any("无法从载荷解出 api_server" in p for p in problems)


@pytest.mark.skipif(not (ROOT / "dist" / "XuanJiZi" / "XuanJiZi.exe").is_file(),
                    reason="没有已构建载荷")
def test_real_payload_scan_runs_and_reports_concrete_items():
    """对真实载荷只要求「扫描能跑通并给出可核对的事实」，不钉死当前缺失项。"""
    payload = ROOT / "dist" / "XuanJiZi"
    problems, facts = MOD.check_payload(payload)
    assert facts["exe_bytes"] > 0
    assert len(facts["exe_sha256"]) == 64
    # 扫描器必须真的读到了代码常量，否则 FAIL 不可采信
    assert not any("扫描器自检失败" in p for p in problems)
    assert isinstance(problems, list)
