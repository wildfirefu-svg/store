#!/usr/bin/env python3
"""S3（真进程）：另一个 OS 进程 + 独立解释器复用同一已发布档案，零新增模型调用。

plan §8.2 S3（docs/superpowers/plans/2026-10-22-xuanjizi-software-delivery-harness-goal.md）
要求「真进程重启、跨会话、跨入口 → 读取同一持久版本；重启和服务端当前年份不悄悄
重算基础盘」。r181 §3 指出现有 tests/test_stability_s3.py 只是进程内清缓存 + 新
TestClient，不能证明「另一个 OS 进程 + 独立解释器」。

本文件补真实进程证据：父进程（本 pytest 进程）发布档案并把时间推到 5 天前，再用
.venv 解释器启动真实子进程（`python -c`）连同一个隔离 SQLite 库请求同一条件，断言
子进程 done 事件复用同一 archive_id / condition_key / chart_version、正文跨入口逐字
一致、零模型调用，且库中档案行数/时间/基础盘数据都不变。

零外呼：子进程把 api._stream_claude 换成 tests/stub_text.py 的确定性桩；一旦复用
失效会走生成路径，model_calls 变正，测试立刻失败（不静默）。
未覆盖范围：pywebview 桌面端与 MCP 入口——离线不可用，报告中列明。
"""
import importlib.util
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TESTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(TESTS_DIR))

_spec = importlib.util.spec_from_file_location('api_server', str(ROOT / 'api_server.py'))
api = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(api)

from fastapi.testclient import TestClient  # noqa: E402

from stub_text import stub_analysis_text  # noqa: E402

_PY = str(ROOT / '.venv' / 'Scripts' / 'python.exe')
if not Path(_PY).exists():
    _PY = sys.executable

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}
_MESSAGE = '请分析我的事业'
_AGED = '2026-10-21 09:15:00'

# 子进程脚本：独立解释器 + 独立模块对象，只有磁盘上的 SQLite 与父进程共享。
# 参数：ROOT、TESTS_DIR、api_server.py、chart_id、message、archive_id。
_CHILD = r'''
import hashlib
import importlib.util
import json
import os
import sys

root, tests_dir, api_path, chart_id, message, archive_id = sys.argv[1:7]
sys.path.insert(0, root)
sys.path.insert(0, tests_dir)

spec = importlib.util.spec_from_file_location('api_server', api_path)
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

from stub_text import stub_analysis_text

calls = []


def _stub(chart, msg, system_prompt=None):
    calls.append(1)
    yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
    yield {'type': 'message_delta', 'stop_reason': 'end_turn'}


api._stream_claude = _stub
api.data_store.init_db()
api.chart_cache._cache.clear()
api._ARCHIVE_INFLIGHT.clear()

from fastapi.testclient import TestClient

headers = {'Authorization': 'Bearer ' + api._BAZI_API_KEY} if getattr(api, '_BAZI_API_KEY', '') else {}
client = TestClient(api.app)


def parse_done(text):
    for block in text.split('\n\n'):
        if 'event: done' not in block:
            continue
        for line in block.splitlines():
            if line.startswith('data:'):
                return json.loads(line[len('data:'):].strip())
    return None


reply = client.get('/api/chat/stream', params={
    'chart_id': chart_id, 'message': message,
    'reasoning_mode': 'normal', 'memory_mode': 'none',
}, headers=headers)
detail = client.get('/api/archives/' + archive_id, headers=headers)
db_chart = api.data_store.get_chart(chart_id) or {}
archive = api.data_store.get_archive(archive_id) or {}

payload = {
    'pid': os.getpid(),
    'status_code': reply.status_code,
    'done': parse_done(reply.text),
    'model_calls': len(calls),
    'archive_detail_status': detail.status_code,
    'archive_detail_text': (detail.json().get('narrative_text') or '') if detail.status_code == 200 else '',
    'archive_status': archive.get('status'),
    'archive_created_at': archive.get('created_at'),
    'chart_version': db_chart.get('version'),
    'chart_hash': hashlib.sha256(json.dumps(
        db_chart.get('chart_data'), sort_keys=True, ensure_ascii=False, default=str,
    ).encode('utf-8')).hexdigest(),
}
print('@@S3@@' + json.dumps(payload))
'''


@pytest.fixture()
def db_env(tmp_path, monkeypatch):
    """隔离库：环境变量（子进程继承）+ 模块全局双保险，初始化为空库。"""
    path = tmp_path / 's3_process.db'
    monkeypatch.setenv('BAZI_DB_PATH', str(path))
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(path))
    api.data_store.init_db()
    api.chart_cache._cache.clear()
    api._ARCHIVE_INFLIGHT.clear()
    try:
        yield str(path)
    finally:
        api.chart_cache._cache.clear()
        api._ARCHIVE_INFLIGHT.clear()


def _publish(client, monkeypatch, calls):
    def fake_stream(chart_arg, msg, system_prompt=None):
        calls['n'] += 1
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart_arg)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}

    monkeypatch.setattr(api, '_stream_claude', fake_stream)
    resp = client.post('/api/chart', json={
        'year': 1987, 'month': 3, 'day': 21, 'hour': 6, 'gender': 'female',
    }, headers=_HEADERS)
    assert resp.status_code == 200, resp.text
    chart_id = resp.json()['chart_id']
    return chart_id, _chat(client, chart_id)


def _chat(client, chart_id):
    resp = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': _MESSAGE,
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert resp.status_code == 200
    return _parse_done(resp.text)


def _parse_done(text):
    for block in text.split('\n\n'):
        if 'event: done' not in block:
            continue
        for line in block.splitlines():
            if line.startswith('data:'):
                return json.loads(line[len('data:'):].strip())
    raise AssertionError('no done event')


def _age(db_path, archive_id):
    conn = sqlite3.connect(db_path)
    try:
        conn.execute('UPDATE analysis_archives SET created_at=? WHERE id=?', (_AGED, archive_id))
        conn.commit()
    finally:
        conn.close()


def _snapshot(db_path, archive_id):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            'SELECT status, created_at, chart_version, narrative_text'
            ' FROM analysis_archives WHERE id=?', (archive_id,),
        ).fetchone()
        assert row is not None, 'archive row missing'
        return {
            'archives': conn.execute('SELECT COUNT(*) c FROM analysis_archives').fetchone()['c'],
            'published': conn.execute(
                "SELECT COUNT(*) c FROM analysis_archives WHERE status='published'"
            ).fetchone()['c'],
            'requests': conn.execute('SELECT COUNT(*) c FROM model_requests').fetchone()['c'],
            'status': row['status'],
            'created_at': row['created_at'],
            'chart_version': row['chart_version'],
            'narrative_len': len(row['narrative_text'] or ''),
        }
    finally:
        conn.close()


def _run_child(chart_id, archive_id, db_path, timeout=180):
    env = dict(os.environ)
    env['BAZI_DB_PATH'] = str(db_path)
    # 项目教训：不要设 PYTHONIOENCODING；用显式 utf-8 + errors='replace' 容错解码。
    env.pop('PYTHONIOENCODING', None)
    return subprocess.run(
        [_PY, '-c', _CHILD, str(ROOT), str(TESTS_DIR), str(ROOT / 'api_server.py'),
         chart_id, _MESSAGE, archive_id],
        cwd=str(ROOT), env=env, capture_output=True, text=True,
        encoding='utf-8', errors='replace', timeout=timeout,
    )


def _payload(stdout):
    for line in reversed(stdout.splitlines()):
        if line.startswith('@@S3@@'):
            return json.loads(line[len('@@S3@@'):])
    raise AssertionError('child produced no payload, stdout tail:\n' + stdout[-2000:])


def _chart_hash(chart_data):
    import hashlib

    return hashlib.sha256(
        json.dumps(chart_data, sort_keys=True, ensure_ascii=False, default=str).encode('utf-8')
    ).hexdigest()


def test_s3_real_os_process_reuses_published_archive_without_model_calls(db_env, monkeypatch):
    client = TestClient(api.app)
    calls = {'n': 0}
    chart_id, first = _publish(client, monkeypatch, calls)
    assert calls['n'] == 1
    assert first['reused'] is False, f'first request must generate, got {first}'
    archive_id = first['archive_id']
    assert archive_id

    _age(db_env, archive_id)  # 跨会话：把已发布档案推到 5 天前
    before = _snapshot(db_env, archive_id)
    chart_data = api.data_store.get_chart(chart_id)['chart_data']
    parent_hash = _chart_hash(chart_data)
    parent_narrative = api.data_store.get_archive(archive_id)['narrative_text']
    assert parent_narrative.strip()

    child = _run_child(chart_id, archive_id, db_env)
    assert child.returncode == 0, (
        f'child interpreter failed rc={child.returncode}\nSTDERR:\n{child.stderr[-4000:]}'
    )
    payload = _payload(child.stdout)
    assert payload['pid'] != os.getpid(), 'child must be a distinct OS process from the test session'
    done = payload['done']
    assert done, 'child got no done event'
    assert payload['status_code'] == 200
    assert done['archive_id'] == archive_id, 'new OS process must read the same published version'
    assert done['condition_key'] == first['condition_key']
    assert done['reused'] is True, f'new OS process must reuse, not regenerate: {done}'
    assert done['chart_version'] == first['chart_version']

    assert payload['model_calls'] == 0, 'cross-process reuse must not call the model at all'
    assert payload['archive_detail_status'] == 200
    assert payload['archive_detail_text'].strip() == parent_narrative.strip(), (
        'SSE entry and archive-detail entry must serve identical published text'
    )
    assert payload['chart_hash'] == parent_hash, 'persisted base chart must not be silently recomputed'
    assert payload['chart_version'] == before['chart_version']
    assert payload['archive_status'] == 'published'
    assert payload['archive_created_at'] == before['created_at']

    after = _snapshot(db_env, archive_id)
    assert after['archives'] == before['archives'] == 1
    assert after['published'] == 1
    assert after['requests'] == before['requests'], 'no new model request may be registered'
    assert after['created_at'] == before['created_at'], 'reuse must not refresh archive timestamp'
    assert after['narrative_len'] == before['narrative_len']


def test_s3_two_successive_real_processes_keep_one_published_version(db_env, monkeypatch):
    client = TestClient(api.app)
    calls = {'n': 0}
    chart_id, first = _publish(client, monkeypatch, calls)
    archive_id = first['archive_id']
    _age(db_env, archive_id)
    before = _snapshot(db_env, archive_id)

    for attempt in range(2):
        child = _run_child(chart_id, archive_id, db_env)
        assert child.returncode == 0, (
            f'child {attempt} failed rc={child.returncode}\nSTDERR:\n{child.stderr[-4000:]}'
        )
        payload = _payload(child.stdout)
        assert payload['pid'] != os.getpid(), 'child must be a distinct OS process'
        assert payload['done'], f'child {attempt} got no done event'
        assert payload['done']['archive_id'] == archive_id
        assert payload['done']['reused'] is True
        assert payload['model_calls'] == 0, f'child {attempt} must not call the model'

    after = _snapshot(db_env, archive_id)
    assert after == before, 'successive real-process restarts must not alter the single published version'
    assert after['archives'] == 1 and after['published'] == 1
