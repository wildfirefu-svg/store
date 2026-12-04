#!/usr/bin/env python3
"""S4 稳定性：真实多进程竞争发布同条件档案（离线，零外呼）。

判据来源：目标 §8.2 S4 ——「增加真实多进程竞争测试，不能仅测同协程锁」。
`tests/test_stability_s4.py` 用的是同进程 asyncio/线程 + 桩模型，证明的是
`_ARCHIVE_INFLIGHT_*` 的等待-复用路径；本文件换一个层：**10 个独立操作系统进程**
同时对同一个 SQLite 库发布同一 `condition_key` 的档案，验证

1. 只有 1 个进程发布成功，其余 9 个都以 `ArchiveConflictError` 失败（唯一部分索引
   `idx_archive_one_published` 在跨进程写入下仍然生效）；
2. 库里恰好 1 份 `published`，且没有半成品（9 份仍是 `validated`）；
3. 失败方留下的是可重试状态，不是脏数据——`archive_events` 里不出现双份发布事件。

不调用任何模型、不联网：进程只做 `save_archive_candidate` → `transition_archive`
两次本地写。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKERS = 10
CONDITION_KEY = 'chart-core-2026.10|topic=财运|period=2026'

_CHILD = textwrap.dedent(
    '''
    import json, sys, time
    sys.path.insert(0, sys.argv[1])
    import data_store

    chart_id, condition_key, start_at = sys.argv[2], sys.argv[3], float(sys.argv[4])
    data_store.init_db()

    # 所有工人对齐到同一时刻起跑，制造真实的重叠窗口
    while time.time() < start_at:
        time.sleep(0.001)

    archive = data_store.save_archive_candidate(
        chart_id=chart_id,
        condition_key=condition_key,
        condition_factors={'topic': '财运', 'period': '2026'},
        analysis_type='chat',
        topic='财运',
        structured_json={'summary': '桩结论'},
        evidence_json=[{'source': 'stub', 'quote': '桩证据'}],
        narrative_text='桩叙述',
    )
    data_store.transition_archive(archive['id'], 'validated', reason='stub', actor='test')
    try:
        data_store.transition_archive(archive['id'], 'published', reason='stub', actor='test')
    except data_store.ArchiveConflictError as exc:
        print(json.dumps({'outcome': 'conflict', 'error': str(exc)[:120]}))
    else:
        print(json.dumps({'outcome': 'published', 'archive_id': archive['id']}))
    '''
)


def _prepare_db(tmp_path: Path) -> str:
    db_path = str(tmp_path / 's4-multiprocess.db')
    env = dict(os.environ, BAZI_DB_PATH=db_path)
    subprocess.run(
        [sys.executable, '-c', _bootstrap_source()],
        cwd=str(ROOT), env=env, check=True, capture_output=True,
    )
    return db_path


def _bootstrap_source() -> str:
    return textwrap.dedent(
        '''
        import sys
        sys.path.insert(0, %r)
        import data_store
        data_store.init_db()
        data_store.save_chart('chart-s4', 'S4', {'year': 1993}, {'pillars': ['甲子']})
        '''
        % str(ROOT)
    )


def test_ten_processes_publish_same_condition_exactly_once(tmp_path):
    db_path = _prepare_db(tmp_path)
    env = dict(os.environ, BAZI_DB_PATH=db_path)
    start_at = __import__('time').time() + 1.0

    procs = [
        subprocess.Popen(
            [sys.executable, '-c', _CHILD, str(ROOT), 'chart-s4', CONDITION_KEY, str(start_at)],
            cwd=str(ROOT), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        for _ in range(WORKERS)
    ]
    results = []
    for proc in procs:
        out, err = proc.communicate(timeout=120)
        if proc.returncode != 0:
            raise AssertionError(f'worker failed rc={proc.returncode}\nstdout={out}\nstderr={err}')
        results.append(json.loads(out.strip().splitlines()[-1]))

    published = [r for r in results if r['outcome'] == 'published']
    conflicts = [r for r in results if r['outcome'] == 'conflict']
    assert len(published) == 1, results
    assert len(conflicts) == WORKERS - 1, results

    import data_store

    os.environ_backup = data_store.DB_PATH
    data_store.DB_PATH = db_path
    try:
        conn = data_store._get_conn()
        try:
            rows = conn.execute(
                "SELECT status, COUNT(*) FROM analysis_archives WHERE condition_key = ? GROUP BY status",
                (CONDITION_KEY,),
            ).fetchall()
            events = conn.execute(
                "SELECT COUNT(*) FROM archive_events WHERE to_status = 'published'"
            ).fetchone()[0]
        finally:
            conn.close()
    finally:
        data_store.DB_PATH = os.environ_backup

    counts = {status: count for status, count in rows}
    assert counts.get('published') == 1, counts
    assert counts.get('validated') == WORKERS - 1, counts
    assert events == 1, events
