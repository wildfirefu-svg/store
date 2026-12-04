#!/usr/bin/env python3
"""S5（真进程崩溃）：生成中断 / 发布后崩溃 → 已发布结果不丢、半成品不发布、
重启后请求账本可区分（pending → unknown）、重试不盲目重复收费。

r181 §3 指出现有 tests/test_stability_s5.py 只覆盖同进程内异常与超时接管，未覆盖
「发布前后进程崩溃」「崩溃后恢复/幂等」「不重复收费」。本文件用真实子进程 +
共享 SQLite（BAZI_DB_PATH 指向 tmp_path）制造两类崩溃：

  1) before_publish：流式生成中途 os._exit(9)
     → 档案 0 行（半成品不发布）、model_requests 留 1 条 pending；
     重启后 startup recover_stale_model_requests(0) → unknown + recovered_after_restart；
     再正常请求 → 恰好新增 1 条 succeeded + 1 份 published，崩掉的那次不被改写/不重复收费。
  2) after_publish：发布提交后、响应写回前 os._exit(9)
     → 库中已有 1 份 published（正文完整）且请求账本已 succeeded（结算先于发布）；
     重启后 published 逐字段不变、账本不被改写；
     同条件再请求 → reused=True、同一 archive_id、不新增 model_requests（0 次重复计费）。

零外呼：模型输出用 tests/stub_text.py 确定性桩；断言只依赖库内可审计字段。
"""
from __future__ import annotations

import json
import os
import socket
import threading
import sqlite3
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS_DIR = Path(__file__).resolve().parent
SERVER = TESTS_DIR / 's5_crash_server.py'
sys.path.insert(0, str(TESTS_DIR))

from stub_text import stub_analysis_text  # noqa: E402

PY = str(ROOT / '.venv' / 'Scripts' / 'python.exe')
if not Path(PY).exists():
    PY = sys.executable

MESSAGE = '请分析我的财运'
READY_TIMEOUT = 180.0   # 整机高负载时 uvicorn 冷启动可能远超 60s
CHAT_TIMEOUT = 120.0
CRASH_TIMEOUT = 30.0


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


class _Server:
    """真实 uvicorn 子进程；mode 为空表示正常桩（崩溃后的重启用）。"""

    def __init__(self, db: Path, mode: str = '', slow_ms: int = 0):
        env = dict(os.environ)
        env['BAZI_DB_PATH'] = str(db)
        env['BAZI_CORS_ORIGINS'] = 'http://localhost'
        env.pop('PYTHONIOENCODING', None)  # 项目教训：不设外层 PYTHONIOENCODING
        if mode:
            env['S5_CRASH_MODE'] = mode
        else:
            env.pop('S5_CRASH_MODE', None)
        if slow_ms:
            env['S5_SLOW_MS'] = str(slow_ms)
        else:
            env.pop('S5_SLOW_MS', None)
        self.proc, self.port = _spawn(SERVER, env)

    def stop(self) -> None:
        if self.proc.poll() is None:
            self.proc.terminate()
        try:
            self.proc.wait(timeout=20)
        except subprocess.TimeoutExpired:
            self.proc.kill()

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        self.stop()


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
                                timeout=CHAT_TIMEOUT) as r:
        return _parse_done(r.read().decode())


def _chat_until_crash(server: _Server, chart_id: str) -> None:
    crashed = False
    try:
        _chat(server.port, chart_id)
    except Exception:  # 连接被进程崩溃切断：正是被测场景
        crashed = True
    assert crashed, 'expected the chat request to be cut off by the crashing process'
    assert server.proc.wait(timeout=CRASH_TIMEOUT) == 9, 'child must die by os._exit(9)'


def _db(db: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(db, timeout=10.0)
    conn.row_factory = sqlite3.Row
    return conn


def _archives(db: Path) -> list[dict]:
    conn = _db(db)
    try:
        return [dict(r) for r in conn.execute(
            'SELECT * FROM analysis_archives ORDER BY created_at, id').fetchall()]
    finally:
        conn.close()


def _requests(db: Path) -> list[dict]:
    conn = _db(db)
    try:
        return [dict(r) for r in conn.execute(
            'SELECT * FROM model_requests ORDER BY started_at, id').fetchall()]
    finally:
        conn.close()


def _chart_data(db: Path, chart_id: str) -> dict:
    conn = _db(db)
    try:
        row = conn.execute('SELECT chart_data FROM charts WHERE chart_id=?', (chart_id,)).fetchone()
        assert row is not None, 'chart row missing'
        return json.loads(row['chart_data'])
    finally:
        conn.close()


@pytest.fixture()
def isolated_db(tmp_path):
    return tmp_path / 's5_crash.db'


def test_crash_during_generation_publishes_nothing_and_retry_charges_once(isolated_db):
    db = isolated_db
    with _Server(db, mode='before_publish') as crashing:
        chart_id = _post_chart(crashing.port)
        _chat_until_crash(crashing, chart_id)

    # 1) 半成品不发布：没有任何档案行（candidate/validated/published 都不该出现）
    assert _archives(db) == [], 'a crash mid-generation must leave no archive row'
    requests = _requests(db)
    assert len(requests) == 1, f'expected one pending request, got {requests}'
    crashed_req = requests[0]
    assert crashed_req['status'] == 'pending'
    assert crashed_req['finished_at'] is None
    assert crashed_req['condition_key'], 'condition identity must be recorded before the call'
    assert crashed_req['chart_id'] == chart_id

    # 2) 重启：startup 恢复把崩溃留下的 pending 标成 unknown，且不谎报成功
    with _Server(db) as restarted:
        recovered = _requests(db)
        assert len(recovered) == 1, 'restart must not fabricate or duplicate request rows'
        assert recovered[0]['id'] == crashed_req['id']
        assert recovered[0]['status'] == 'unknown', (
            f"uncertain outcome must be recorded as unknown, got {recovered[0]['status']}"
        )
        assert recovered[0]['error'] == 'recovered_after_restart'
        assert recovered[0]['finished_at'] is not None

        # 3) 显式重试：恰好一次新的成功生成 + 一份 published；崩掉的那次不被改写
        done = _chat(restarted.port, chart_id)
        assert done.get('archive_id'), done
        assert done.get('reused') is False

        after = _requests(db)
        assert len(after) == 2, (
            'recovery must not silently re-charge; retry is exactly one new request, got '
            + json.dumps([r['status'] for r in after])
        )
        assert after[0]['id'] == crashed_req['id'] or after[1]['id'] == crashed_req['id']
        old = [r for r in after if r['id'] == crashed_req['id']][0]
        assert old['status'] == 'unknown', 'the crashed attempt must stay unknown, not be settled'
        fresh = [r for r in after if r['id'] != crashed_req['id']][0]
        assert fresh['status'] == 'succeeded'
        assert fresh['finished_at'] is not None
        assert fresh['condition_key'] == crashed_req['condition_key']

        rows = _archives(db)
        assert len(rows) == 1, f'expected exactly one archive after retry, got {rows}'
        assert rows[0]['status'] == 'published'
        assert rows[0]['id'] == done['archive_id']
        expected = stub_analysis_text(_chart_data(db, chart_id)).strip()
        assert expected
        assert (rows[0]['narrative_text'] or '').strip() == expected


def test_crash_after_publish_keeps_published_archive_and_never_recharges(isolated_db):
    db = isolated_db
    with _Server(db, mode='after_publish') as crashing:
        chart_id = _post_chart(crashing.port)
        _chat_until_crash(crashing, chart_id)

    # 1) 发布已提交：恰好一份 published，正文是完整模型输出
    rows = _archives(db)
    assert len(rows) == 1, f'published archive must survive the crash, got {rows}'
    winner = rows[0]
    assert winner['status'] == 'published'
    expected = stub_analysis_text(_chart_data(db, chart_id)).strip()
    assert (winner['narrative_text'] or '').strip() == expected, 'published text must be complete'
    frozen = {k: winner[k] for k in (
        'id', 'condition_key', 'chart_version', 'narrative_text',
        'created_at', 'published_at', 'status')}

    # 结算发生在发布之前：调用本身已成功 → 账本 succeeded，重启不得把它改成 unknown/重发
    requests = _requests(db)
    assert len(requests) == 1, requests
    settled = requests[0]
    assert settled['status'] == 'succeeded'
    assert settled['finished_at'] is not None

    # 2) 重启：published 逐字段不变；已成功结算的请求不得被恢复流程改写或重发
    with _Server(db) as restarted:
        rows_after_restart = _archives(db)
        assert len(rows_after_restart) == 1
        assert {k: rows_after_restart[0][k] for k in frozen} == frozen, (
            'published archive must not be rewritten by crash recovery/restart'
        )
        recovered = _requests(db)
        assert len(recovered) == 1, 'restart must not fabricate a retry/duplicate request'
        assert recovered[0]['id'] == settled['id']
        assert recovered[0]['status'] == 'succeeded', (
            'a call settled before the crash must stay succeeded, not be re-flagged unknown'
        )

        # 3) 同条件再请求：复用已发布版本，0 次模型调用、0 次重复计费
        calls_before = len(_requests(db))
        done = _chat(restarted.port, chart_id)
        assert done.get('reused') is True, done
        assert done.get('archive_id') == frozen['id']
        assert done.get('chart_version') == frozen['chart_version']
        assert len(_requests(db)) == calls_before, 'reuse must not register a model request'
        rows_final = _archives(db)
        assert len(rows_final) == 1, 'reuse must not create a second archive version'
        assert {k: rows_final[0][k] for k in frozen} == frozen


def test_real_socket_disconnect_does_not_break_publish_or_recharge(isolated_db):
    """真实 socket 级取消：流式读到一半断开 → 不得发布半成品、单飞不得卡死，
    重试/复用保持「至多一份 published、至多一次计费」；重启恢复幂等。
    """
    db = isolated_db
    with _Server(db, mode='slow', slow_ms=40) as server:
        chart_id = _post_chart(server.port)
        query = urllib.parse.urlencode({
            'chart_id': chart_id, 'message': MESSAGE,
            'reasoning_mode': 'normal', 'memory_mode': 'none',
        })
        resp = urllib.request.urlopen(
            f'http://127.0.0.1:{server.port}/api/chat/stream?{query}', timeout=CHAT_TIMEOUT,
        )
        first = resp.read(120)  # 先真实读到流开头，再模拟用户中途取消
        assert first, 'expected some SSE bytes before cancelling'
        resp.close()

        # 1) 断开后服务端可能中止也可能完成：两种结局都必须满足发布/账本不变量
        deadline = time.time() + 30
        while time.time() < deadline:
            reqs = _requests(db)
            rows = _archives(db)
            settled = bool(rows) or (reqs and reqs[0]['status'] != 'pending')
            if settled:
                break
            time.sleep(0.1)
        reqs = _requests(db)
        rows = _archives(db)
        assert len(reqs) == 1, f'exactly one external call for the cancelled request, got {reqs}'
        assert len(rows) <= 1

        # 2) 重试不得被单飞卡死；若首请求已完成则必须复用同一份已发布档案
        started = time.time()
        done = _chat(server.port, chart_id)
        assert time.time() - started < 30, 'stale single-flight blocked the retry'
        assert done.get('archive_id'), done

        rows = _archives(db)
        assert len(rows) == 1, f'at most/exactly one published archive after retry, got {rows}'
        winner = rows[0]
        assert winner['status'] == 'published'
        assert winner['id'] == done['archive_id']
        expected = stub_analysis_text(_chart_data(db, chart_id)).strip()
        assert (winner['narrative_text'] or '').strip() == expected, (
            'a cancelled stream must never leave a partial archive published'
        )

        reqs = _requests(db)
        statuses = [r['status'] for r in reqs]
        if reqs[0]['status'] == 'pending':
            # 首请求被真实中止：重试是新的成功调用，旧记录保持 pending 待重启恢复
            assert statuses == ['pending', 'succeeded'], statuses
        else:
            # 首请求已完成：重试应当复用，不再新增计费
            assert statuses == ['succeeded'], statuses
            assert done.get('reused') is True

    # 3) 重启恢复：pending → unknown（不谎报成功）；已发布档案逐字段不变
    frozen = {k: winner[k] for k in ('id', 'condition_key', 'chart_version', 'narrative_text')}
    before_statuses = [r['status'] for r in _requests(db)]
    with _Server(db) as restarted:
        recovered = [r['status'] for r in _requests(db)]
        assert recovered.count('unknown') == before_statuses.count('pending'), (
            f'every crashed/cancelled pending call must be recovered as unknown: {recovered}'
        )
        assert recovered.count('succeeded') == before_statuses.count('succeeded')
        assert _archives(db)[0]['id'] == frozen['id']
        assert {k: _archives(db)[0][k] for k in frozen} == frozen

        calls_before = len(_requests(db))
        again = _chat(restarted.port, chart_id)
        assert again.get('reused') is True
        assert again.get('archive_id') == frozen['id']
        assert len(_requests(db)) == calls_before, 'reuse after recovery must not call the model'
