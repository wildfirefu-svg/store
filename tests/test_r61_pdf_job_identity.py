"""R-61：PDF 任务身份跨重启可认、确认退出标 interrupted、只清自己的临时文件。"""
from __future__ import annotations

import json
import pathlib

import data_store


def _tmp_db(tmp_path, monkeypatch):
    monkeypatch.setattr(data_store, 'DB_PATH', str(tmp_path / 'bazi.db'))
    monkeypatch.setattr(data_store, '_DB_PATH_OVERRIDE', str(tmp_path / 'bazi.db'), raising=False)
    return tmp_path / 'bazi.db'


def test_job_roundtrip_done(tmp_path, monkeypatch):
    _tmp_db(tmp_path, monkeypatch)
    data_store.start_pdf_job('job-1', 'chart-1')
    assert data_store.get_pdf_job('job-1')['status'] == 'processing'
    data_store.finish_pdf_job('job-1', 'done', filename='report_job-1.pdf')
    row = data_store.get_pdf_job('job-1')
    assert row['status'] == 'done'
    assert row['filename'] == 'report_job-1.pdf'
    assert row['finished_at']


def test_interrupt_marks_only_processing(tmp_path, monkeypatch):
    _tmp_db(tmp_path, monkeypatch)
    data_store.start_pdf_job('job-a', 'chart-a')
    data_store.start_pdf_job('job-b', 'chart-b')
    data_store.finish_pdf_job('job-b', 'done', filename='b.pdf')
    assert data_store.interrupt_active_pdf_jobs('interrupted_by_shutdown') == 1
    assert data_store.get_pdf_job('job-a')['status'] == 'interrupted'
    assert data_store.get_pdf_job('job-a')['error'] == 'interrupted_by_shutdown'
    assert data_store.get_pdf_job('job-b')['status'] == 'done'
    # 幂等：再来一次不会改动任何东西
    assert data_store.interrupt_active_pdf_jobs() == 0


def test_unknown_status_rejected(tmp_path, monkeypatch):
    _tmp_db(tmp_path, monkeypatch)
    data_store.start_pdf_job('job-x')
    try:
        data_store.finish_pdf_job('job-x', 'nonsense')
    except ValueError as exc:
        assert 'nonsense' in str(exc)
    else:  # pragma: no cover
        raise AssertionError('expected ValueError')


def test_job_status_endpoint_reads_persisted_interrupted(tmp_path, monkeypatch):
    """进程重启后内存里没有该任务，但库里记着 interrupted —— 不能再回 404。"""
    import api_server
    from fastapi.testclient import TestClient

    _tmp_db(tmp_path, monkeypatch)
    client = TestClient(api_server.app)

    data_store.start_pdf_job('job-persist', 'chart-1')
    data_store.interrupt_active_pdf_jobs('recovered_after_restart')
    with api_server._pdf_jobs_lock:
        api_server._pdf_jobs.pop('job-persist', None)

    resp = client.get('/api/jobs/job-persist')
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body['status'] == 'interrupted'
    assert body['error'] == 'recovered_after_restart'
    assert body['download_url'] is None


def test_unknown_job_still_404(tmp_path, monkeypatch):
    import api_server
    from fastapi.testclient import TestClient

    _tmp_db(tmp_path, monkeypatch)
    client = TestClient(api_server.app)
    resp = client.get('/api/jobs/never-existed')
    assert resp.status_code == 404
    assert json.loads(resp.text)['detail']


def test_repo_has_no_job_schema_drift():
    """账本状态词与 R-61 契约一一对应（防止以后静默加状态又没人处理）。"""
    assert data_store.PDF_JOB_STATUSES == ('processing', 'done', 'error', 'interrupted')
    assert pathlib.Path('data_store.py').is_file()
