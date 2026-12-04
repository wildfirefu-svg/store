#!/usr/bin/env python3
"""PDF job must run in-process (P02 frozen-path fix).

When the desktop app is frozen by PyInstaller, ``sys.executable`` is the GUI
shell, not a Python interpreter. The PDF job used to spawn
``[sys.executable, "report_to_pdf.py", ...]`` which would relaunch the shell
instead of rendering a PDF. These tests pin the in-process contract.
"""
import importlib.util
import os
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_spec = importlib.util.spec_from_file_location('api_server_pdf', 'api_server.py')
api = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(api)

from bazi_calculator import compute_chart


@pytest.fixture()
def chart():
    return compute_chart(1993, 7, 15, 14, 0, 'male', 'Beijing', False)


def test_pdf_job_never_spawns_subprocess(chart, monkeypatch):
    calls = []

    def _boom(*args, **kwargs):
        calls.append((args, kwargs))
        raise AssertionError('PDF job must not spawn a subprocess')

    monkeypatch.setattr(subprocess, 'run', _boom)
    monkeypatch.setattr(subprocess, 'Popen', _boom)

    job_id = 'test-inproc-no-spawn'
    api._pdf_jobs.pop(job_id, None)
    api._run_pdf_job(job_id, chart, {}, 1, 'dark')

    job = api._pdf_jobs[job_id]
    pdf_path = job.get('pdf_path', '')
    try:
        assert calls == []
        assert job['status'] == 'done', job.get('error')
        assert os.path.isfile(pdf_path)
        assert os.path.getsize(pdf_path) > 1000
    finally:
        if pdf_path and os.path.isfile(pdf_path):
            os.unlink(pdf_path)
        api._pdf_jobs.pop(job_id, None)
