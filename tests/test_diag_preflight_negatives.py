"""r181 §6.1 两项负例：父账本缺失/坏行不得当 0；响应缺 model/finish_reason 不得判 ok。"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("p081_exec_runner", ROOT / "scripts/p081_exec_runner.py")
mod = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(mod)


def test_missing_parent_ledger_rejected_in_strict_mode(tmp_path):
    missing = tmp_path / "nope.jsonl"
    assert mod._ledger_totals(missing)["paid"] == 0.0          # 非严格模式仍可读（本批）
    try:
        mod._ledger_totals(missing, strict=True)
    except ValueError as exc:
        assert "不存在" in str(exc)
    else:
        raise AssertionError("父账本缺失必须拒绝")


def test_bad_json_parent_ledger_rejected(tmp_path):
    bad = tmp_path / "bad.jsonl"
    bad.write_text('{"kind":"reserve","call_id":"a","reserved_cost_usd":1.0}\nnot-json\n', encoding="utf-8")
    tot = mod._ledger_totals(bad)
    assert tot["bad_lines"] == 1
    try:
        mod._ledger_totals(bad, strict=True)
    except ValueError as exc:
        assert "不是合法 JSON" in str(exc)
    else:
        raise AssertionError("父账本坏行必须拒绝")


def test_valid_parent_ledger_totals(tmp_path):
    ok = tmp_path / "ok.jsonl"
    ok.write_text(
        json.dumps({"kind": "reserve", "call_id": "a", "reserved_cost_usd": 0.5}) + "\n"
        + json.dumps({"kind": "settle", "call_id": "a", "cost_usd": 0.3}) + "\n", encoding="utf-8")
    t = mod._ledger_totals(ok, strict=True)
    assert abs(t["paid"] - 0.3) < 1e-9 and t["bad_lines"] == 0


def test_response_missing_model_is_protocol_error():
    errs = mod._response_protocol_errors({"choices": [{"finish_reason": "stop"}]})
    assert any("model" in e for e in errs)


def test_response_missing_finish_reason_is_protocol_error():
    errs = mod._response_protocol_errors({"model": "deepseek-flash", "choices": [{"message": {}}]})
    assert any("finish_reason" in e for e in errs)


def test_response_missing_choices_is_protocol_error():
    errs = mod._response_protocol_errors({"model": "deepseek-flash"})
    assert any("choices" in e for e in errs)


def test_complete_response_has_no_protocol_error():
    errs = mod._response_protocol_errors(
        {"model": "deepseek-flash", "choices": [{"finish_reason": "stop", "message": {"content": "x"}}]})
    assert errs == []
