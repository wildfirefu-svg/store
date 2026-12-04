#!/usr/bin/env python3
"""S5 稳定性：生成中断/崩溃/取消/响应未知（离线，零外呼）。

判据来源：目标 §8.2 S5。钉住「失败不留半成品、也不把并发请求永久挂住」：

1. **上游报错**：模型流返回 error → 不得发布档案（`done.archive_id` 为空），错误要传到前端；
2. **生成方抛异常**：请求整体失败但不留半成品，且 in-flight 条目必须释放，后续同条件可重新生成；
3. **条目过期接管**：等太久（超过 STALE）后，后来者接管生成而不是无限等待；
4. **客户端取消**：断开连接后 in-flight 条目同样要释放。

全部使用确定性桩，不产生付费调用。
"""
import importlib.util
import json
import os
import sys
import threading
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

spec = importlib.util.spec_from_file_location('api_server', 'api_server.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

from fastapi.testclient import TestClient
from stub_text import stub_analysis_text

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}


def _parse_sse(text):
    events = []
    for block in text.split('\n\n'):
        if not block.strip():
            continue
        name = data = None
        for line in block.splitlines():
            if line.startswith('event:'):
                name = line[len('event:'):].strip()
            elif line.startswith('data:'):
                raw = line[len('data:'):].strip()
                try:
                    data = json.loads(raw)
                except json.JSONDecodeError:
                    data = raw
        if name:
            events.append((name, data))
    return events


def _done_of(events):
    done = [d for n, d in events if n == 'done']
    return done[0] if done else None


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 's5.db'))
    api.data_store.init_db()
    api._ARCHIVE_INFLIGHT.clear()
    client = TestClient(api.app)
    r = client.post('/api/chart', json={
        'year': 1995, 'month': 3, 'day': 8, 'hour': 10, 'gender': 'female',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return client, r.json()['chart_id']


def _chat(client, chart_id, message='请分析我的财运'):
    return client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': message,
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)


def test_s5_upstream_error_does_not_publish(env, monkeypatch):
    client, chart_id = env
    calls = []

    def failing_stream(chart, msg, system_prompt=None):
        calls.append(msg)
        yield {'type': 'text_delta', 'text': '未完成的分析片段'}
        yield {'type': 'error', 'text': 'upstream_timeout'}

    monkeypatch.setattr(api, '_stream_claude', failing_stream)
    resp = _chat(client, chart_id)
    assert resp.status_code == 200
    events = _parse_sse(resp.text)
    done = _done_of(events)
    assert done is not None, '流式接口应以 done 收尾（带错误态）'
    assert not done.get('archive_id'), f'上游报错不得发布档案，实际 {done.get("archive_id")}'
    assert any('⚠️' in str(d) for _, d in events), f'错误应传到前端：{events}'

    published = api.data_store.get_archive_by_condition(done.get('condition_key') or '', status='published')
    assert not published, f'失败请求不得发布档案，实际 {published}'
    assert len(calls) == 1
    assert api._ARCHIVE_INFLIGHT == {}, f'报错后 in-flight 应释放：{api._ARCHIVE_INFLIGHT}'


def test_s5_generator_crash_releases_inflight_and_retry_works(env, monkeypatch):
    client, chart_id = env
    attempts = []

    def crashing_stream(chart, msg, system_prompt=None):
        attempts.append(msg)
        raise RuntimeError('generator exploded')
        yield  # pragma: no cover —— 保持生成器语义

    monkeypatch.setattr(api, '_stream_claude', crashing_stream)
    resp = _chat(client, chart_id)
    assert resp.status_code == 200
    done = _done_of(_parse_sse(resp.text))
    assert done is not None
    assert not done.get('archive_id'), '崩溃不得留下已发布档案'

    assert api._ARCHIVE_INFLIGHT == {}, f'崩溃后 in-flight 未释放：{api._ARCHIVE_INFLIGHT}'
    assert len(attempts) == 1

    def ok_stream(chart, msg, system_prompt=None):
        attempts.append(msg)
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', ok_stream)
    done2 = _done_of(_parse_sse(_chat(client, chart_id).text))
    assert done2 and done2.get('archive_id'), f'崩溃后同条件应能重试成功：{done2}'
    assert len(attempts) == 2
    assert api._ARCHIVE_INFLIGHT == {}


def test_s5_stale_entry_is_taken_over(env, monkeypatch):
    """等待超过 STALE 时限后应接管生成，而不是无限挂住。"""
    client, chart_id = env
    calls = []

    def failing_stream(chart, msg, system_prompt=None):
        calls.append(msg)
        yield {'type': 'error', 'text': 'first_attempt_failed'}

    monkeypatch.setattr(api, '_stream_claude', failing_stream)
    done = _done_of(_parse_sse(_chat(client, chart_id).text))
    key = (done or {}).get('condition_key')
    assert key, f'done 应带条件身份（S4/S5 合并依赖它）：{done}'
    assert not done.get('archive_id')
    assert api._ARCHIVE_INFLIGHT == {}

    # 人为放入一个早就该过期的 in-flight 条目（没有任何人会 set 它的事件）
    api._ARCHIVE_INFLIGHT[key] = (threading.Event(), time.monotonic() - 10_000)
    monkeypatch.setattr(api, 'ARCHIVE_INFLIGHT_STALE_SECONDS', 0.001)

    def ok_stream(chart, msg, system_prompt=None):
        calls.append(msg)
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', ok_stream)
    started = time.monotonic()
    done2 = _done_of(_parse_sse(_chat(client, chart_id).text))
    elapsed = time.monotonic() - started
    assert done2 and done2.get('archive_id'), f'过期条目应被接管并成功发布：{done2}'
    assert len(calls) == 2, '接管者必须真正生成一次'
    assert elapsed < 30, f'接管不应长时间等待，实际 {elapsed:.1f}s'
    assert api._ARCHIVE_INFLIGHT == {}


def test_s5_client_cancel_releases_inflight(env, monkeypatch):
    """客户端中途断开：in-flight 条目必须释放，否则同条件请求会被挂住。"""
    client, chart_id = env
    release = threading.Event()

    def blocking_stream(chart, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': '开始生成'}
        release.wait(timeout=10)
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', blocking_stream)
    try:
        with client.stream('GET', '/api/chat/stream', params={
            'chart_id': chart_id, 'message': '请分析我的财运',
            'reasoning_mode': 'normal', 'memory_mode': 'none',
        }, headers=_HEADERS) as resp:
            assert resp.status_code == 200
            next(resp.iter_lines(), None)
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline and api._ARCHIVE_INFLIGHT:
            time.sleep(0.1)
        assert api._ARCHIVE_INFLIGHT == {}, f'取消后 in-flight 未释放：{api._ARCHIVE_INFLIGHT}'
    finally:
        release.set()
