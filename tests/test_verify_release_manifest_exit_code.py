"""`scripts/verify_release_manifest.py` 的退出码契约。

此前该脚本的退出码没有任何测试钉住：打印 `RESULT: FAIL` 却 `return 0` 这类回归
不会让测试套件变红。这里只断言两条分支的返回值和入口处的 `sys.exit` 接线，
不读真实 `dist/`（载荷新鲜度属于 `check_payload_freshness` 的职责，不应让本测试
随载荷构建时点漂移）。
"""
from __future__ import annotations

import ast
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "verify_release_manifest.py"


def _load():
    spec = importlib.util.spec_from_file_location("verify_release_manifest", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MOD = _load()


def _isolate(monkeypatch, tmp_path: Path) -> None:
    """把输入面切到空目录：不读真实清单、不扫真实入口闭包、不看真实载荷。"""
    manifest = tmp_path / "RELEASE_MANIFEST.txt"
    manifest.write_text("", encoding="utf-8")
    monkeypatch.setattr(MOD, "ROOT", str(tmp_path))
    monkeypatch.setattr(MOD, "MANIFEST_PATH", str(manifest))
    monkeypatch.setattr(MOD, "REQUIRED_DATA", ())
    monkeypatch.setattr(MOD, "compute_closure", lambda: set())
    monkeypatch.setattr(MOD, "check_artifact_freshness", lambda *args, **kwargs: None)


def test_main_returns_zero_when_nothing_fails(monkeypatch, tmp_path, capsys):
    _isolate(monkeypatch, tmp_path)
    assert MOD.main() == 0
    assert "RESULT: PASS (0 failure(s)" in capsys.readouterr().out


def test_main_returns_one_when_a_failure_is_recorded(monkeypatch, tmp_path, capsys):
    _isolate(monkeypatch, tmp_path)
    monkeypatch.setattr(MOD, "REQUIRED_DATA", ("knowledge-base/missing.json",))
    assert MOD.main() == 1
    out = capsys.readouterr().out
    assert "[FAIL] 必需知识数据未列入清单: knowledge-base/missing.json" in out
    assert "RESULT: FAIL (1 failure(s)" in out


def test_entry_point_exits_with_main_status():
    source = SCRIPT.read_text(encoding="utf-8")
    block = None
    for node in ast.parse(source).body:
        if not isinstance(node, ast.If):
            continue
        test = ast.get_source_segment(source, node.test) or ""
        if "__name__" in test and "__main__" in test:
            block = ast.get_source_segment(source, node) or ""
    assert block is not None, "缺少 __main__ 入口"
    assert "main()" in block
    assert "sys.exit" in block or "SystemExit" in block
