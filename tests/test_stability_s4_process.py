#!/usr/bin/env python3
"""S4（真进程竞争）：两个真实 uvicorn 进程共享一个 SQLite，10 个并发同条件请求
（5+5）→ 合并生成、恰好一份正式发布、全部拿到同一 archive_id。

r181 §3 指出现有 tests/test_stability_s4.py 的两进程只测 init_db，不能替代「同条件
生成/发布竞争」。tests/test_archive_multiprocess.py 已做 6 并发跨进程竞争，本文件按
plan §8.2 S4 的字面要求补 10 并发，并新增：
  - 全部 10 个响应持有同一 archive_id / condition_key / chart_version；
  - 库中恰好 1 份 published，无 candidate / validated 残留，落败候选记为
    superseded 且事件含 superseded_by:<获胜 id>；
  - 合并生成证据：真正生成（reused=False）的请求最多 2 个（每个进程至多一个生成
    方），model_requests 行数与之严格相等且状态 succeeded；
  - 半成品不发布：并发窗口内采样 published 行数始终 ≤1、且 published 正文从不为空；
    发布正文与完整确定性桩文本逐字相等（非截断/非空字节）；
  - 第二批 10 个并发请求全部复用，不再新增档案或模型请求。

零外呼：复用 tests/mp_archive_server.py（api._stream_claude 换成
tests/stub_text.py 桩）。隔离库：BAZI_DB_PATH 指向 tmp_path，绝不碰真实 bazi_data.db。
"""
from __future__ import annotations

import json
import os
import socket
import sqlite3
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS_DIR = Path(__file__).resolve().parent
SERVER = ROOT / 'tests' / 'mp_archive_server.py'
sys.path.insert(0, str(TESTS_DIR))

from stub_text import stub_analysis_text  # noqa: E402

PY = str(ROOT / '.venv' / 'Scripts' / 'python.exe')
if not Path(PY).exists():
    PY = sys.executable

MESSAGE = '请分析我的财运'
CONCURRENCY = 10
READY_TIMEOUT = 180.0   # 整机高负载时 uvicorn 冷启动可能远超 60s
REQUEST_TIMEOUT = 180.0


def _spawn(server: Path, env: dict) -> tuple[subprocess.Popen, int]:
    """拉起服务端并取回它自己绑定的端口。

    端口由子进程 bind 后回传（stdout 首行 `PORT <n>`），因此不存在「先探测空闲端口、
    再交给子进程」的竞态；整机高负载时也不会因为抢不到端口而启动失败。
    """
    proc = subprocess.Popen(
        [PY, str(server), '0'], cwd=str(ROOT), env=env,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        encoding='utf-8', errors='replace',
    )
    box: dict = {'port': None, 'log': []}

    def _drain() -> None:
        for line in proc.stdout:  # 持续排空，避免子进程写满管道阻塞
            box['log'].append(line)
            del box['log'][:-200]
            if box['port'] is None and line.startswith('PORT '):
                box['port'] = int(line.split()[1])

    reader = threading.Thread(target=_drain, daemon=True)
    reader.start()
    deadline = time.time() + READY_TIMEOUT
    while box['port'] is None and time.time() < deadline:
        if proc.poll() is not None:
            raise AssertionError(
                'server exited early: %s' % proc.returncode + ''.join(box['log']))
        time.sleep(0.05)
    if box['port'] is None:
        raise AssertionError('server did not report a port in %.0fs' % READY_TIMEOUT)
    port = int(box['port'])
    _wait_ready(port, proc, timeout=READY_TIMEOUT, log=box['log'])
    return proc, port


def _wait_ready(port: int, proc: subprocess.Popen, timeout: float = READY_TIMEOUT,
                log: list | None = None) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            raise AssertionError(
                'server exited early: %s' % proc.returncode + ''.join(log or []))
        try:
            with urllib.request.urlopen('http://127.0.0.1:%d/api/health' % port, timeout=0.5):
                return
        except Exception:
            time.sleep(0.2)
    raise AssertionError('server not ready in time')


def _post_chart(port: int) -> str:
    body = json.dumps({'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male'}).encode()
    req = urllib.request.Request(
        f'http://127.0.0.1:{port}/api/chart', data=body,
        headers={'Content-Type': 'application/json'}, method='POST',
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())['chart_id']


def _parse_done(text: str) -> dict:
    for block in text.split('\n\n'):
        if 'event: done' in block:
            for line in block.splitlines():
                if line.startswith('data:'):
                    return json.loads(line[len('data:'):].strip())
    raise AssertionError(f'no done event in SSE response: {text[:400]}')


def _chat(port: int, chart_id: str) -> dict:
    query = urllib.parse.urlencode({
        'chart_id': chart_id, 'message': MESSAGE,
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    })
    with urllib.request.urlopen(f'http://127.0.0.1:{port}/api/chat/stream?{query}',
                                timeout=REQUEST_TIMEOUT) as r:
        return _parse_done(r.read().decode())


def _concurrent_chat(ports, chart_id: str) -> list[dict]:
    """所有请求在 barrier 上对齐后同时发出，保证竞争发生在同一时间窗。"""
    barrier = threading.Barrier(len(ports))

    def _one(port):
        barrier.wait(timeout=60)
        return _chat(port, chart_id)

    with ThreadPoolExecutor(max_workers=len(ports)) as pool:
        return list(pool.map(_one, ports))


class _PublisherWatch:
    """并发窗口内轮询库：published 不得瞬时多于 1，也不得出现空正文的已发布行。"""

    def __init__(self, db):
        self.db = db
        self.max_published = 0
        self.empty_published = 0
        self.error = None
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        conn = sqlite3.connect(self.db, timeout=5.0)
        try:
            while not self._stop.is_set():
                try:
                    n = conn.execute(
                        "SELECT COUNT(*) FROM analysis_archives WHERE status='published'"
                    ).fetchone()[0]
                    self.max_published = max(self.max_published, n)
                    empty = conn.execute(
                        "SELECT COUNT(*) FROM analysis_archives WHERE status='published'"
                        " AND (narrative_text IS NULL OR TRIM(narrative_text)='')"
                    ).fetchone()[0]
                    if empty:
                        self.empty_published += 1
                except sqlite3.Error as exc:  # 读到锁冲突即记录，不掩盖
                    self.error = exc
                time.sleep(0.01)
        finally:
            conn.close()

    def __enter__(self):
        self._thread.start()
        return self

    def __exit__(self, *exc_info):
        self._stop.set()
        self._thread.join(timeout=10)


def _snapshot(db, chart_id):
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    try:
        published = [dict(r) for r in conn.execute(
            "SELECT * FROM analysis_archives WHERE status='published'").fetchall()]
        rows = [dict(r) for r in conn.execute(
            'SELECT * FROM analysis_archives ORDER BY created_at').fetchall()]
        requests = [dict(r) for r in conn.execute('SELECT * FROM model_requests').fetchall()]
        analyses = conn.execute(
            'SELECT COUNT(*) c FROM analyses WHERE chart_id=?', (chart_id,)).fetchone()['c']
        chart = conn.execute(
            'SELECT chart_data FROM charts WHERE chart_id=?', (chart_id,)).fetchone()
        assert chart is not None, 'chart row missing'
        return {
            'published': published,
            'rows': rows,
            'requests': requests,
            'analyses': analyses,
            'chart_data': json.loads(chart['chart_data']),
        }
    finally:
        conn.close()


def _conn_events(db, archive_id):
    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    try:
        return [
            dict(r) for r in conn.execute(
                'SELECT archive_id, from_status, to_status, reason, actor'
                ' FROM archive_events WHERE archive_id = ? ORDER BY id',
                (archive_id,),
            ).fetchall()
        ]
    finally:
        conn.close()


@pytest.fixture()
def two_servers(tmp_path):
    db = tmp_path / 's4_process.db'
    env = dict(os.environ)
    env['BAZI_DB_PATH'] = str(db)
    env['BAZI_CORS_ORIGINS'] = 'http://localhost'
    # 项目教训：不设 PYTHONIOENCODING；显式 utf-8 + replace 容错解码子进程输出。
    env.pop('PYTHONIOENCODING', None)
    procs = []
    ports = []
    try:
        for _ in range(2):
            proc, port = _spawn(SERVER, env)
            procs.append(proc)
            ports.append(port)
        yield ports, db
    finally:
        for proc in procs:
            proc.terminate()
        for proc in procs:
            try:
                proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                proc.kill()


def test_ten_concurrent_requests_two_processes_publish_exactly_one_archive(two_servers):
    (port_a, port_b), db = two_servers
    chart_id = _post_chart(port_a)
    ports = [port_a if i % 2 == 0 else port_b for i in range(CONCURRENCY)]

    with _PublisherWatch(db) as watch:
        dones = _concurrent_chat(ports, chart_id)

    # 1) 10 个请求都被真实服务，且全部指向同一版本
    assert len(dones) == CONCURRENCY
    for i, done in enumerate(dones):
        assert done.get('archive_id'), f'request {i} got no archive_id: {done}'
        assert done.get('condition_key'), f'request {i} got no condition_key: {done}'
        assert done.get('reused') in (True, False), f'request {i} bad reused flag: {done}'
    archive_ids = {d['archive_id'] for d in dones}
    condition_keys = {d['condition_key'] for d in dones}
    chart_versions = {d['chart_version'] for d in dones}
    assert len(archive_ids) == 1, f'expected one archive_id, got {archive_ids}'
    assert len(condition_keys) == 1, f'expected one condition_key, got {condition_keys}'
    assert len(chart_versions) == 1, f'expected one chart_version, got {chart_versions}'

    # 2) 数据库：恰好一份正式发布，半成品不发布，落败候选可审计
    snap = _snapshot(db, chart_id)
    published = snap['published']
    rows = snap['rows']
    assert len(published) == 1, (
        'expected exactly one published archive, got '
        + json.dumps([{k: r.get(k) for k in ('id', 'status', 'condition_key')} for r in rows],
                     ensure_ascii=False)
    )
    winner = published[0]
    assert winner['id'] in archive_ids, 'responses and DB disagree'
    assert winner['condition_key'] in condition_keys
    assert winner['chart_version'] in chart_versions
    assert snap['analyses'] == CONCURRENCY, 'every request must be served (analysis logged)'

    statuses = {r['status'] for r in rows}
    assert statuses <= {'published', 'superseded'}, f'residual half-baked rows: {statuses}'
    losers = [r for r in rows if r['status'] == 'superseded']
    for loser in losers:
        events = _conn_events(db, loser['id'])
        assert any('superseded_by:' in (e['reason'] or '') for e in events), (
            f'superseded archive {loser["id"]} must record superseded_by reason, got {events}'
        )

    # 3) 合并生成：真正生成方每进程至多一个，模型请求行数与生成方严格相等
    owners = [d for d in dones if d['reused'] is False]
    assert 1 <= len(owners) <= 2, f'unexpected number of real generators: {len(owners)}'
    assert len(snap['requests']) == len(owners), (
        f'model_requests={len(snap["requests"])} must equal generators={len(owners)}'
    )
    assert all(r['status'] == 'succeeded' for r in snap['requests'])
    assert len(losers) == len(owners) - 1, (
        f'every losing generator must leave one superseded candidate, '
        f'losers={len(losers)} owners={len(owners)}'
    )

    # 4) 半成品不发布：并发窗口内 published 从不多于 1、从不为空正文
    assert watch.max_published <= 1, f'transient double publish observed: {watch.max_published}'
    assert watch.empty_published == 0, 'a published archive had empty narrative during the race'
    assert watch.error is None, f'DB read error while watching: {watch.error!r}'

    # 5) 已发布正文是完整确定性桩文本（不是截断/空字节/半成品）
    expected_text = stub_analysis_text(snap['chart_data']).strip()
    assert expected_text
    assert (winner['narrative_text'] or '').strip() == expected_text, (
        'published narrative must equal the complete deterministic model output'
    )

    # 6) 第二批 10 个并发请求：全部复用，不再新增发布或模型请求
    ids_before = {r['id'] for r in rows}
    second = _concurrent_chat(ports, chart_id)
    assert len(second) == CONCURRENCY
    for i, done in enumerate(second):
        assert done.get('reused') is True, f'second wave request {i} must reuse: {done}'
        assert done.get('archive_id') == winner['id'], f'second wave request {i} version changed'
    after = _snapshot(db, chart_id)
    assert {r['id'] for r in after['rows']} == ids_before, 'second wave must not create archives'
    assert len(after['requests']) == len(owners), 'second wave must not register model requests'
    assert len(after['published']) == 1
