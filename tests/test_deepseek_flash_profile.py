from __future__ import annotations

import json

import pytest

import claude_api
from scripts import p081_exec_runner as runner
from p081_budget_gate import BatchHttpSender, BudgetGate


def test_stream_flash_uses_maximum_even_with_old_generic_settings(monkeypatch):
    monkeypatch.setattr(claude_api, "MAX_TOKENS", 8000)
    monkeypatch.setenv("DEEPSEEK_THINKING", "disabled")
    payload = claude_api._build_deepseek_payload("system", {}, "hello", "deepseek-flash")
    assert payload["model"] == "deepseek-flash"
    assert payload["max_tokens"] == 393216
    assert payload["thinking"] == {"type": "enabled"}
    assert "max_context_tokens" not in payload


@pytest.mark.parametrize("base_url", ["https://api.deepseek.com/v1",
                                     "https://api.deepseek.com/v1/chat/completions"])
def test_default_flash_stream_posts_completion_endpoint_without_clipping(monkeypatch, base_url):
    from io import BytesIO

    captured = []
    message = "context " * 20000

    def open_request(req, **kwargs):
        captured.append(req)
        return BytesIO(b'data: {"choices":[{"delta":{"content":"answer"}}]}\n\n'
                       b'data: [DONE]\n\n')

    monkeypatch.setattr(claude_api, "ANTHROPIC_API_KEY", "sk-offline-test")
    monkeypatch.setattr(claude_api, "DEEPSEEK_MODEL", "deepseek-flash")
    monkeypatch.setattr(claude_api, "DEEPSEEK_BASE_URL", base_url)
    monkeypatch.setattr(claude_api.urllib.request, "urlopen", open_request)
    events = list(claude_api.stream_chat({}, message, system_prompt="system"))
    assert events == [{"type": "text_delta", "text": "answer"}]
    assert captured[0].full_url == "https://api.deepseek.com/v1/chat/completions"
    payload = json.loads(captured[0].data)
    assert payload["messages"][-1]["content"] == message
    assert payload["model"] == "deepseek-flash"
    assert payload["max_tokens"] == 393216
    assert payload["thinking"] == {"type": "enabled"}


@pytest.mark.parametrize("mode", [None, "enabled", "auto"])
def test_sync_flash_preserves_model_and_enabled_thinking(monkeypatch, mode):
    captured = []

    class Response:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def read(self):
            return json.dumps({"model": "deepseek-flash", "choices": [{
                "finish_reason": "stop", "message": {"content": "answer"},
            }]}).encode()

    def open_request(req, **kwargs):
        captured.append(json.loads(req.data))
        return Response()

    monkeypatch.setattr(claude_api, "ANTHROPIC_API_KEY", "sk-offline-test")
    monkeypatch.setattr(claude_api.urllib.request, "urlopen", open_request)
    text, meta = claude_api.call_model_messages_sync_with_meta(
        [{"role": "user", "content": "hello"}], provider="deepseek",
        model="deepseek-flash", thinking_mode=mode,
    )
    assert text == "answer"
    assert captured[0]["model"] == "deepseek-flash"
    assert captured[0]["max_tokens"] == 393216
    assert captured[0]["thinking"] == {"type": "enabled"}
    assert meta["thinking_mode"] == "enabled"


def test_sync_flash_cannot_disable_frozen_thinking(monkeypatch):
    def no_network(*args, **kwargs):
        pytest.fail("disabled Flash must be rejected before HTTP")

    monkeypatch.setattr(claude_api.urllib.request, "urlopen", no_network)
    with pytest.raises(ValueError, match="Flash.*thinking"):
        claude_api.call_model_messages_sync_with_meta(
            [], provider="deepseek", model="deepseek-flash", thinking_mode="disabled",
        )


def _sender(gate, transport, **overrides):
    options = dict(provider="deepseek", model="deepseek-flash", price_in=0.3,
                   price_out=1.2, max_in_tokens=1048576, max_out_tokens=393216,
                   endpoint=runner.ENDPOINT, transport=transport,
                   auth_headers={"Authorization": "Bearer offline-placeholder"})
    options.update(overrides)
    return BatchHttpSender(gate, **options)


def test_flash_gate_reserves_full_window_and_maximum_output(tmp_path):
    wires = []

    def transport(wire):
        wires.append(wire)
        return {"usage": {"prompt_tokens": 10, "completion_tokens": 20}}

    with_gate = BudgetGate(tmp_path / "ledger.jsonl", hard_cap_usd=50)
    try:
        sender = _sender(with_gate, transport)
        payload = sender.build_payload([{"role": "user", "content": "hello"}])
        assert payload["thinking"] == {"type": "enabled"}
        result = sender.send_payload("group", 1, payload)
        assert result["sent"] is True
        assert wires[0]["_retry_forbidden"] is True
        assert wires[0]["payload"]["max_tokens"] == 393216
        entries = [json.loads(row) for row in with_gate.ledger_path.read_text().splitlines()]
        reserve = next(row for row in entries if row["kind"] == "reserve")
        assert reserve["in_tokens"] == 1048576
        assert reserve["out_tokens"] == 393216
        assert reserve["reserved_cost_usd"] == pytest.approx(0.786432)
    finally:
        with_gate.close()


def test_flash_maximum_still_respects_budget_before_transport(tmp_path):
    gate = BudgetGate(tmp_path / "ledger.jsonl", hard_cap_usd=0.5)
    try:
        sender = _sender(gate, lambda wire: pytest.fail("over-budget HTTP"))
        result = sender.send_payload("group", 1, sender.build_payload([
            {"role": "user", "content": "hello"},
        ]))
        assert result["sent"] is False
        assert result["state"] == "abort"
        assert gate.committed() == 0
    finally:
        gate.close()


def test_flash_context_is_not_mistaken_for_a_one_megabyte_payload_limit(tmp_path):
    message = "word " * 225000
    wires = []

    def transport(wire):
        wires.append(wire)
        return {"usage": {"prompt_tokens": 300000, "completion_tokens": 20}}

    gate = BudgetGate(tmp_path / "ledger.jsonl", hard_cap_usd=50)
    try:
        sender = _sender(gate, transport)
        result = sender.send_payload("group", 1, sender.build_payload([
            {"role": "user", "content": message},
        ]))
        assert result["sent"] is True
        assert wires[0]["payload"]["messages"][0]["content"] == message
    finally:
        gate.close()


@pytest.mark.parametrize("thinking", [None, {"type": "disabled"},
                                    {"type": "enabled", "extra": True}])
def test_flash_gate_refuses_mode_drift_without_transport(tmp_path, thinking):
    gate = BudgetGate(tmp_path / "ledger.jsonl", hard_cap_usd=50)
    try:
        sender = _sender(gate, lambda wire: pytest.fail("invalid profile sent"))
        payload = sender.build_payload([{"role": "user", "content": "hello"}])
        if thinking is None:
            payload.pop("thinking", None)
        else:
            payload["thinking"] = thinking
        with pytest.raises(RuntimeError, match="Flash.*thinking"):
            sender.send_payload("group", 1, payload)
        assert gate.committed() == 0
    finally:
        gate.close()


@pytest.mark.parametrize("overrides", [{"max_out_tokens": 8000},
                                      {"max_in_tokens": 10000},
                                      {"price_in": 0.01}])
def test_flash_gate_refuses_profile_limit_or_fee_drift(tmp_path, overrides):
    gate = BudgetGate(tmp_path / "ledger.jsonl", hard_cap_usd=50)
    try:
        with pytest.raises(ValueError, match="Flash.*profile"):
            _sender(gate, None, **overrides)
    finally:
        gate.close()


def test_runner_sends_flash_profile_and_records_termination(tmp_path, monkeypatch):
    wires = []

    def transport(wire):
        wires.append(wire)
        return {"id": "offline-response", "model": "deepseek-flash-20261001",
                "choices": [{"finish_reason": "length", "message": {"content": "text"}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 20}}

    monkeypatch.setenv("DEEPSEEK_API_KEY", "offline-placeholder")
    monkeypatch.setattr(runner, "http_transport", lambda **kwargs: transport)
    monkeypatch.setattr(runner, "_load_kb", lambda: None)
    monkeypatch.setattr(runner, "build_prompt", lambda *args: ("system", "hello", {}))
    output = tmp_path / "runs"
    assert runner.main(["--phase", "P0", "--groups", "TC001", "--runs", "1",
                        "--ledger", str(tmp_path / "ledger.jsonl"),
                        "--out-dir", str(output)]) == 0
    assert len(wires) == 1
    payload = wires[0]["payload"]
    assert payload["model"] == "deepseek-flash"
    assert payload["max_tokens"] == 393216
    assert payload["thinking"] == {"type": "enabled"}
    config = json.loads((output / "p081-run-config.json").read_text(encoding="utf-8"))
    assert config["context_window_tokens"] == 1048576
    assert config["thinking_mode"] == "enabled"
    run = json.loads((output / "TC001/run1.json").read_text(encoding="utf-8"))
    assert run["finish_reason"] == "length"
    assert run["requested_model"] == "deepseek-flash"
    assert run["response_model"] == "deepseek-flash-20261001"
    assert run["identity_drift"] is False
    assert config["product_binding"]["product_default_max_tokens"] == 16384
    assert config["product_binding"]["max_tokens_differs_from_product_default"] is True


def test_runner_stops_on_response_model_drift(tmp_path, monkeypatch):
    wires = []

    def transport(wire):
        wires.append(wire)
        return {"id": "drifted", "model": "deepseek-chat",
                "choices": [{"finish_reason": "stop", "message": {"content": "x"}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 20}}

    monkeypatch.setenv("DEEPSEEK_API_KEY", "offline-placeholder")
    monkeypatch.setattr(runner, "http_transport", lambda **kwargs: transport)
    monkeypatch.setattr(runner, "_load_kb", lambda: None)
    monkeypatch.setattr(runner, "build_prompt", lambda *args: ("system", "hello", {}))
    output = tmp_path / "runs"
    with pytest.raises(SystemExit) as exc:
        runner.main(["--phase", "P0", "--groups", "TC001", "--runs", "2",
                     "--ledger", str(tmp_path / "ledger.jsonl"),
                     "--out-dir", str(output)])
    assert exc.value.code == 5
    assert len(wires) == 1  # 漂移即停，绝不继续烧钱
    run = json.loads((output / "TC001/run1.json").read_text(encoding="utf-8"))
    assert run["identity_drift"] is True
    assert run["response_model"] == "deepseek-chat"
