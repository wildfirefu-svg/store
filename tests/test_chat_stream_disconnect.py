# -*- coding: utf-8 -*-
"""v1.1 批次 B 项 1：chat_stream 服务端断连止损。

客户端中断（AbortController / 断网）后，服务端必须：
1. 停止拉取上游模型 token（上游生成器被关闭）；
2. model_requests 账本记 'cancelled'；
3. 不发 done 事件、不走发布档案链。

负控：客户端未断连时，全流程照常完成（done + 'succeeded'）。
"""
from __future__ import annotations

import asyncio

import pytest

fastapi = pytest.importorskip("fastapi")

import api_server  # noqa: E402


class _FakeRequest:
    """最小 Request 桩：只在 is_disconnected() 上有意义。"""

    def __init__(self, disconnect_after=0, cancel_on_check=None):
        # 0 = 第一次探测即断连；N = 前 N 次返回 False，之后 True
        # cancel_on_check=N：第 N 次探测时抛 CancelledError（模拟 Starlette 取消响应任务）
        self._disconnect_after = disconnect_after
        self._cancel_on_check = cancel_on_check
        self._checks = 0

    async def is_disconnected(self) -> bool:
        self._checks += 1
        if self._cancel_on_check is not None and self._checks >= self._cancel_on_check:
            raise asyncio.CancelledError()
        return self._checks > self._disconnect_after


class _FakePromptEngine:
    prompt_version = "test_pv"
    reasoning_protocol = "xuanjizi_srp_v1"

    def __init__(self, reasoning_mode="normal", conversation_summary=None):
        pass

    def assemble(self, chart, pre_analysis, topic, question):
        return "system-prompt", "user-message"


class _ValidatorStub:
    ValidationRejected = Exception

    @staticmethod
    def strip_report_preface(text):
        return text

    @staticmethod
    def validate_report_claims(chart, text):
        return []

    @staticmethod
    def format_validation_note(issues):
        return ""


def _make_stub_stream(state):
    """40 条 text_delta + 1 条 message_delta；记录消费数与是否被关闭。"""

    def _stream(chart_json, user_message, conversation_history=None, system_prompt=None):
        try:
            for _ in range(40):
                state["consumed"] += 1
                yield {"type": "text_delta", "text": "生成中内容段落。"}
            state["consumed"] += 1
            yield {"type": "message_delta", "stop_reason": "end_turn"}
        finally:
            state["closed"] = True

    return _stream


async def _consume(resp):
    chunks = []
    async for chunk in resp.body_iterator:
        chunks.append(chunk if isinstance(chunk, str) else chunk.decode("utf-8"))
    return "".join(chunks)


def _apply_stubs(monkeypatch, stub_stream):
    monkeypatch.setattr(api_server, "_get_chart", lambda cid: {
        "chart_id": cid,
        "name": "测试命主",
        "gender": "male",
        "birth": "1988-02-20 11:00",
        "four_pillars": {},
    })
    monkeypatch.setattr(api_server, "_auto_analyze", lambda chart: {})
    monkeypatch.setattr(api_server, "_rag_enabled", lambda: False)
    monkeypatch.setattr(api_server, "_get_kb", lambda: (_ for _ in ()).throw(RuntimeError("kb unavailable in test")))
    monkeypatch.setattr(api_server, "PromptEngine", _FakePromptEngine)
    monkeypatch.setattr(api_server, "_stream_claude", stub_stream)
    monkeypatch.setattr(api_server, "bazi_report_validator", _ValidatorStub)

    published = []
    monkeypatch.setattr(api_server, "_publish_archive", lambda *a, **k: published.append((a, k)) or {"id": "arch_test"})

    finished = []
    monkeypatch.setattr(api_server.data_store, "start_model_request", lambda *a, **k: "req_test_1")
    monkeypatch.setattr(api_server.data_store, "finish_model_request",
                        lambda rid, status, error=None: finished.append((rid, status)))
    return published, finished


def _run_stream(chart_id, message, request):
    async def _run():
        resp = await api_server.chat_stream(
            chart_id=chart_id, message=message,
            reasoning_mode="normal", memory_mode="none",
            archive_id=None, topic=None, request=request,
        )
        return await _consume(resp)

    return asyncio.run(_run())


def test_client_disconnected_before_first_token(monkeypatch):
    """请求进模型循环前客户端已断连：0 条上游事件被消费，账本记 cancelled，无 done。"""
    state = {"consumed": 0, "closed": False}
    published, finished = _apply_stubs(monkeypatch, _make_stub_stream(state))

    text = _run_stream("c_disc", "测试断连", _FakeRequest(disconnect_after=0))

    assert "event: tool" in text  # 流确实启动过
    assert "event: done" not in text
    # for-event 循环在首轮检查前已拉取 1 条在途事件，这是有界开销的下限
    assert state["consumed"] == 1
    assert state["closed"] is True
    assert published == []
    assert ("req_test_1", "cancelled") in finished


def test_client_disconnects_midstream(monkeypatch):
    """流式中途断连：上游消费被有界截断（远小于 40+1 全量），仍记 cancelled。"""
    state = {"consumed": 0, "closed": False}
    published, finished = _apply_stubs(monkeypatch, _make_stub_stream(state))

    # 探测发生在事件序 0/8/16/24…；前 3 次 False → 第 24 事件处发现断连
    text = _run_stream("c_disc", "测试中途断连", _FakeRequest(disconnect_after=3))

    assert "event: done" not in text
    assert 1 <= state["consumed"] <= 39
    assert state["closed"] is True
    assert published == []
    assert ("req_test_1", "cancelled") in finished


def test_stream_completes_when_client_stays_connected(monkeypatch):
    """负控：客户端全程在线 → done 照常、账本记 succeeded、上游全量消费。"""
    state = {"consumed": 0, "closed": False}
    published, finished = _apply_stubs(monkeypatch, _make_stub_stream(state))

    text = _run_stream("c_disc", "测试不断连", _FakeRequest(disconnect_after=10**6))

    assert "event: done" in text
    assert state["consumed"] == 41
    assert ("req_test_1", "succeeded") in finished
    assert ("req_test_1", "cancelled") not in finished


def test_validation_rejection_surfaces_in_done_event(monkeypatch):
    """v1.1 项 2：发布被规则校验拒收时，done 事件携带中文 validation_reasons 且不发档案。"""
    state = {"consumed": 0, "closed": False}
    published, finished = _apply_stubs(monkeypatch, _make_stub_stream(state))

    class _FakeIssue:
        code = "internal_contradiction"
        message = "测试拒收原因"

    class _FakeResult:
        blocking = [_FakeIssue()]

        def to_dict(self):
            return {"blocking_codes": [i.code for i in self.blocking]}

    def _reject(*a, **k):
        raise api_server.analysis_validator.ValidationRejected(_FakeResult())

    monkeypatch.setattr(api_server, "_publish_archive", _reject)

    text = _run_stream("c_disc", "测试校验拒收", _FakeRequest(disconnect_after=10**6))

    assert "event: done" in text
    assert "internal_contradiction：测试拒收原因" in text
    assert '"archive_id": null' in text
    # 模型调用本身完成，拒收只影响发布链
    assert ("req_test_1", "succeeded") in finished


def test_starlette_cancellation_still_cleans_up(monkeypatch):
    """真实链路行为：客户端断开时 Starlette 会取消响应任务，CancelledError
    在探测挂起点抛出（轮询竞争不过取消）。生成器须先完成清理
    （关上游生成器、账本记 cancelled、不发布、不发 done）再原样重抛。"""
    state = {"consumed": 0, "closed": False}
    published, finished = _apply_stubs(monkeypatch, _make_stub_stream(state))

    req = _FakeRequest(disconnect_after=10**6, cancel_on_check=2)

    async def _run():
        resp = await api_server.chat_stream(
            chart_id="c_disc", message="测试任务取消",
            reasoning_mode="normal", memory_mode="none",
            archive_id=None, topic=None, request=req,
        )
        chunks = []
        try:
            async for chunk in resp.body_iterator:
                chunks.append(chunk if isinstance(chunk, str) else chunk.decode("utf-8"))
        except asyncio.CancelledError:
            pass  # 消费端收到重抛的取消属预期
        return "".join(chunks)

    text = asyncio.run(_run())

    assert "event: tool" in text  # 流确实启动过
    assert "event: done" not in text
    assert state["closed"] is True
    assert 1 <= state["consumed"] <= 40
    assert published == []
    assert ("req_test_1", "cancelled") in finished
