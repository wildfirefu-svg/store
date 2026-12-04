#!/usr/bin/env python3
"""P06 / R-P06-3：跨进程并发同条件只发布一份档案。

进程内单飞（_ARCHIVE_INFLIGHT）只在单进程中生效；这里用两个真实 uvicorn 进程
共享同一个 SQLite 库，验证跨进程时由 DB 局部唯一索引兜底：至多一份 published。

契约 docs/superpowers/specs/2026-10-21-analysis-archive-revision-contract.md：
「数据库保证同条件至多一个正式发布版本；正常并发合并生成。」
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SERVER = ROOT / 'tests' / 'mp_archive_server.py'
PY = str(ROOT / '.venv' / 'Scripts' / 'python.exe')
if not Path(PY).exists():
    PY = sys.executable

MESSAGE = '请分析我的财运'


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def _wait_ready(port: int, proc: subprocess.Popen, timeout: float = 60.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            out = proc.stdout.read() if proc.stdout else ''
            raise AssertionError(f'server exited early: {proc.returncode}\n{out}')
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{port}/api/health', timeout=0.5):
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
    with urllib.request.urlopen(f'http://127.0.0.1:{port}/api/chat/stream?{query}', timeout=180) as r:
        return _parse_done(r.read().decode())


@pytest.fixture()
def two_servers(tmp_path):
    db = tmp_path / 'mp_archive.db'
    env = dict(os.environ)
    env['BAZI_DB_PATH'] = str(db)
    env['BAZI_CORS_ORIGINS'] = 'http://localhost'
    procs = []
    ports = []
    for _ in range(2):
        port = _free_port()
        proc = subprocess.Popen(
            [PY, str(SERVER), str(port)], cwd=str(ROOT), env=env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        )
        procs.append(proc)
        ports.append(port)
    try:
        for port, proc in zip(ports, procs):
            _wait_ready(port, proc)
        yield ports, db
    finally:
        for proc in procs:
            proc.terminate()
        for proc in procs:
            try:
                proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                proc.kill()


def test_two_processes_publish_single_archive(two_servers):
    (port_a, port_b), db = two_servers
    chart_id = _post_chart(port_a)

    targets = [port_a, port_b, port_a, port_b, port_a, port_b]
    with ThreadPoolExecutor(max_workers=len(targets)) as pool:
        dones = list(pool.map(lambda p: _chat(p, chart_id), targets))

    archive_ids = {d.get('archive_id') for d in dones}
    assert len(archive_ids) == 1, f'expected one archive_id across processes, got {archive_ids}'
    assert all(d.get('done') is not False for d in dones)

    keys = {d.get('condition_key') for d in dones}
    assert len(keys) == 1, f'expected one condition_key, got {keys}'

    import sqlite3  # noqa: PLC0415

    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    try:
        published = conn.execute(
            "select id, condition_key, status from analysis_archives where status='published'"
        ).fetchall()
        rows = conn.execute(
            "select id, condition_key, status, topic from analysis_archives order by created_at"
        ).fetchall()
    finally:
        conn.close()

    assert len(published) == 1, (
        f'expected exactly one published archive in the shared DB, got {len(published)}: '
        + json.dumps([dict(r) for r in rows], ensure_ascii=False)
    )
    assert published[0]['condition_key'] in keys
    assert archive_ids == {published[0]['id']}, (
        f'responses and DB disagree: dones={archive_ids}, db={published[0]["id"]}'
    )

    # 并发落败的候选不得留下无主 validated 行：应被收敛为 superseded（R-P06-6）
    orphans = [r for r in rows if r['status'] == 'validated']
    assert not orphans, (
        'losing concurrent candidates must not stay validated: '
        + json.dumps([dict(r) for r in orphans], ensure_ascii=False)
    )
    losers = [r for r in rows if r['status'] == 'superseded']
    for loser in losers:
        events = conn_events(db, loser['id'])
        assert any('superseded_by:' in (e['reason'] or '') for e in events), (
            f'superseded archive {loser["id"]} must record superseded_by reason, got {events}'
        )


def conn_events(db, archive_id):
    import sqlite3  # noqa: PLC0415

    conn = sqlite3.connect(db)
    conn.row_factory = sqlite3.Row
    try:
        return [
            dict(r) for r in conn.execute(
                'select archive_id, from_status, to_status, reason, actor'
                ' from archive_events where archive_id = ? order by id',
                (archive_id,),
            ).fetchall()
        ]
    finally:
        conn.close()
