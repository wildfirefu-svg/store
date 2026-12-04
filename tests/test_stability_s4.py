#!/usr/bin/env python3
"""S4 稳定性：≥10 并发同条件请求、多进程竞争（离线，零外呼）。

判据来源：目标 §8.2 S4。本文件钉住：

1. **同进程 10 并发同条件**：只允许一次真实生成，其余请求等待后复用同一已发布档案
   （`_ARCHIVE_INFLIGHT_*` 的等待-复用路径），最终全部拿到同一 archive_id，且模型只被调用一次。
2. **多进程并发初始化**：两个进程同时对同一数据库执行 `init_db()` 不得因 `_ensure_columns`
   的 TOCTOU 而崩溃（R-13 的回归护栏，e93 修复）。

模型由确定性桩提供，不产生任何付费调用。
"""
import importlib.util
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor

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


@pytest.fixture()
def db_path(tmp_path, monkeypatch):
    path = str(tmp_path / 's4.db')
    monkeypatch.setattr(api.data_store, 'DB_PATH', path)
    api.data_store.init_db()
    api._ARCHIVE_INFLIGHT.clear()
    return path


def _stub_model(counter, lock, delay=0.15):
    def fake_stream(chart, msg, system_prompt=None):
        with lock:
            counter.append(msg)
        time.sleep(delay)  # 拉长生成窗口，制造真实的并发重叠
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}
        return

    return fake_stream


def test_s4_ten_concurrent_same_condition_generates_once(db_path, monkeypatch):
    counter, lock = [], threading.Lock()
    monkeypatch.setattr(api, '_stream_claude', _stub_model(counter, lock))
    client = TestClient(api.app)
    r = client.post('/api/chart', json={
        'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    chart_id = r.json()['chart_id']

    message = '请分析我的财运'
    barrier = threading.Barrier(10)

    def one_call(_):
        barrier.wait(timeout=30)  # 尽量让 10 个请求同时进入
        resp = client.get('/api/chat/stream', params={
            'chart_id': chart_id, 'message': message,
            'reasoning_mode': 'normal', 'memory_mode': 'none',
        }, headers=_HEADERS)
        assert resp.status_code == 200, resp.text
        done = [d for n, d in _parse_sse(resp.text) if n == 'done'][0]
        return done

    with ThreadPoolExecutor(max_workers=10) as pool:
        results = list(pool.map(one_call, range(10)))

    archive_ids = {r['archive_id'] for r in results}
    assert len(archive_ids) == 1, f'同条件并发必须收敛到同一档案，实际 {archive_ids}'
    assert all(r['archive_id'] for r in results)
    assert len(counter) == 1, f'同条件并发只允许一次真实生成，实际调用 {len(counter)} 次'
    reused_flags = [r['reused'] for r in results]
    assert any(flag is False for flag in reused_flags), '至少一个请求是真正的生成者'
    assert sum(1 for flag in reused_flags if flag) >= 8, f'其余请求应复用，实际 {reused_flags}'

    # 落库只有一份该条件的已发布档案
    row = api.data_store.get_archive(list(archive_ids)[0])
    assert row and row['status'] == 'published'
    assert row['narrative_text'].strip()


def test_s4_two_processes_init_same_db_concurrently(tmp_path):
    """R-13 回归护栏：两个进程同时 init_db 不得因 _ensure_columns TOCTOU 崩溃。"""
    db_file = tmp_path / 's4_mp.db'
    script = (
        'import sys, importlib.util\n'
        'sys.path.insert(0, r"%s")\n'
        'spec = importlib.util.spec_from_file_location("api_server", "api_server.py")\n'
        'api = importlib.util.module_from_spec(spec)\n'
        'spec.loader.exec_module(api)\n'
        'api.data_store.DB_PATH = sys.argv[1]\n'
        'api.data_store.init_db()\n'
        'print("ok")\n'
    ) % os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    procs = [
        subprocess.Popen([sys.executable, '-c', script, str(db_file)],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        for _ in range(2)
    ]
    outs = [p.communicate(timeout=180) for p in procs]
    for proc, (out, err) in zip(procs, outs):
        assert proc.returncode == 0, f'并发 init_db 崩溃：{err[-800:]}'
        assert 'ok' in out
