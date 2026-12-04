"""SSE 收据绑定门：源码改了旧收据必须作废，缺收据不能静默通过。"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _gate():
    spec = importlib.util.spec_from_file_location(
        "check_sse_evidence_binding", str(ROOT / "scripts" / "check_sse_evidence_binding.py")
    )
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _write_sources(root: Path, api_text: str = "a", claude_text: str = "b") -> None:
    (root / "api_server.py").write_text(api_text, encoding="utf-8")
    (root / "claude_api.py").write_text(claude_text, encoding="utf-8")


def _receipt(root: Path, gate, *, ok: bool = True, network: int = 0) -> Path:
    path = root / "sse-stream.json"
    path.write_text(
        json.dumps(
            {
                "ok": ok,
                "outbound_network_calls": network,
                "candidate": gate._verifier_module().candidate_sha256(root),
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return path


def test_missing_receipt_is_a_problem_not_a_pass(tmp_path):
    gate = _gate()
    _write_sources(tmp_path)
    problems = gate.evaluate(tmp_path / "nope.json", tmp_path)
    assert problems and "未核验" in problems[0]


def test_matching_candidate_passes(tmp_path):
    gate = _gate()
    _write_sources(tmp_path)
    assert gate.evaluate(_receipt(tmp_path, gate), tmp_path) == []


def test_source_change_invalidates_receipt(tmp_path):
    gate = _gate()
    _write_sources(tmp_path)
    receipt = _receipt(tmp_path, gate)
    _write_sources(tmp_path, claude_text="b-changed")
    problems = gate.evaluate(receipt, tmp_path)
    assert problems and "已过期" in problems[0] and "claude_api.py" in problems[0]


def test_failed_or_online_receipt_is_rejected(tmp_path):
    gate = _gate()
    _write_sources(tmp_path)
    assert any("FAIL 结论" in p for p in gate.evaluate(_receipt(tmp_path, gate, ok=False), tmp_path))
    assert any(
        "outbound_network_calls" in p for p in gate.evaluate(_receipt(tmp_path, gate, network=3), tmp_path)
    )


def test_missing_candidate_field_is_reported(tmp_path):
    gate = _gate()
    _write_sources(tmp_path)
    path = tmp_path / "sse-stream.json"
    path.write_text(json.dumps({"ok": True, "outbound_network_calls": 0}), encoding="utf-8")
    assert any("candidate_sha256" in p for p in gate.evaluate(path, tmp_path))


def test_main_exit_codes(tmp_path, capsys):
    gate = _gate()
    _write_sources(tmp_path)
    good = _receipt(tmp_path, gate)
    assert gate.main(["--receipt", str(good), "--root", str(tmp_path)]) == 0
    assert "RESULT: PASS" in capsys.readouterr().out

    assert gate.main(["--receipt", str(tmp_path / "missing.json"), "--root", str(tmp_path)]) == 1
    assert "RESULT: FAIL" in capsys.readouterr().out


def test_latest_receipt_picks_newest_file(tmp_path):
    """默认收据取「最新一份」：源码一改就在新批次写新收据，旧收据留在历史里。"""
    gate = _gate()
    acc = tmp_path / "docs/acceptance/software-delivery/r13-2026-10-22"
    old_dir = acc / "evidence/e461-raw"
    new_dir = acc / "evidence/e543-raw"
    old_dir.mkdir(parents=True)
    new_dir.mkdir(parents=True)
    old = old_dir / "sse-stream.json"
    new = new_dir / "sse-stream.json"
    old.write_text("{}", encoding="utf-8")
    new.write_text("{}", encoding="utf-8")
    import os
    import time
    os.utime(old, (time.time() - 100, time.time() - 100))
    found = gate.latest_receipt(acc)
    assert found == new


def test_latest_receipt_returns_none_when_absent(tmp_path):
    gate = _gate()
    assert gate.latest_receipt(tmp_path) is None
