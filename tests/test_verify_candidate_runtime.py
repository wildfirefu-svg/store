"""`scripts/verify_candidate_runtime.py` 的可离线验证部分（e434 裁定 §2）。

启动候选 exe 的那条路径需要真实载荷，不在离线测试里跑；这里核：
纯函数、进程所有权清理语义、「候选缺失必须失败」、以及每条判据的**反面**（否则脚本会退化成永远 PASS）。
"""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SECRET = "SESSION-SECRET-VALUE"


def _load():
    spec = importlib.util.spec_from_file_location(
        'verify_candidate_runtime', ROOT / 'scripts/verify_candidate_runtime.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


vr = _load()


def _cand(tmp_path, ttl=60):
    return vr.Candidate(exe=tmp_path / 'XuanJiZi.exe', port=5555,
                        log_path=tmp_path / 'logs' / 'cand.log', ttl=ttl,
                        data_dir=tmp_path / 'logs' / 'scratch')


def _fake_requests(same_origin_status=200, cookie_flags="HttpOnly; Max-Age=60; SameSite=lax",
                   chart_status=200, stream_status=200, stream_ctype="text/event-stream",
                   stream_body=b"event: reply\ndata: {}\n\n", pdf_status=200,
                   bearer_status=200, logout_then=401, expired_status=401):
    """按 URL 分派的假 HTTP 客户端，用来驱动 _run_checks 的每条判据。"""

    counter = {"login": 0}

    def fake(url, *, method="GET", body=None, headers=None, timeout=30.0):
        headers = headers or {}
        if url.endswith("/api/health"):
            return 200, {}, b'{}'
        if url.endswith("/api/auth/login"):
            key = json.loads(body.decode() or "{}").get("key")
            if key == vr.API_KEY:
                counter["login"] += 1
                value = f"{SECRET}-{counter['login']}"
                return 200, {"Set-Cookie": f"bazi_session={value}; {cookie_flags}"}, b'{}'
            return 401, {}, b'{}'
        if url.endswith("/api/auth/logout"):
            return 200, {}, b'{}'
        if url.endswith("/api/admin/backup/download"):
            return (401 if "Cookie" not in headers else 200), {}, b''
        if url.endswith("/api/chart"):
            return chart_status, {}, json.dumps({"chart_id": "c1"}).encode()
        if "/api/chat/stream" in url:
            return stream_status, {"Content-Type": stream_ctype}, stream_body
        if url.endswith("/api/analyze/pdf"):
            return pdf_status, {}, b'{"job_id":"j1"}'
        if url.endswith("/api/charts/save"):
            origin = headers.get("Origin", "")
            if "evil" in origin:
                return 403, {}, b'{"detail":"cross-origin"}'
            return same_origin_status, {}, b'{}'
        if url.endswith("/api/charts"):
            if "Authorization" in headers:
                return bearer_status, {}, b'[]'
            if "Cookie" not in headers:
                return 401, {}, b'{}'
            # 第 2 次登录拿到的 cookie 模拟「已过期」，其余（含重启前那次重登）仍有效
            expired = headers.get("Cookie", "").endswith("-2")
            return (expired_status if expired else 200), {}, b'[]'
        return 404, {}, b''

    return fake


def _details(checks):
    return " | ".join(c["detail"] for c in checks)


def test_free_port_is_bindable():
    port = vr._free_port()
    assert 1024 < port < 65536


def test_cookie_extracted_from_set_cookie_header():
    headers = {'Set-Cookie': f'bazi_session={SECRET}; HttpOnly; Path=/; SameSite=lax'}
    assert vr._cookie_from(headers) == f'bazi_session={SECRET}'
    assert 'HttpOnly' in vr._set_cookie_raw(headers)


def test_cookie_absent_returns_empty():
    assert vr._cookie_from({'Content-Type': 'application/json'}) == ''
    assert vr._set_cookie_raw({'Content-Type': 'application/json'}) == ''


def test_cookie_attrs_flags():
    attrs = vr._cookie_attrs(f'bazi_session={SECRET}; HttpOnly; Max-Age=60; SameSite=lax')
    assert attrs["httponly"] and attrs["max_age"] and attrs["samesite"] and not attrs["secure"]


def test_missing_exe_fails_closed(tmp_path, capsys):
    rc = vr.main(['--exe', str(tmp_path / 'nope.exe'), '--json-out', str(tmp_path / 'o.json')])
    assert rc == 2
    assert 'RESULT: FAIL' in capsys.readouterr().out


def test_json_out_records_checks(tmp_path, monkeypatch):
    exe = tmp_path / 'XuanJiZi.exe'
    exe.write_bytes(b'MZ')
    monkeypatch.setattr(vr.Candidate, 'start', lambda self: True)
    monkeypatch.setattr(vr.Candidate, 'stop', lambda self: True)
    monkeypatch.setattr(vr, '_run_checks', lambda cand: ([
        {'check': 'a', 'status': 'PASS', 'detail': 'ok'},
        {'check': 'b', 'status': 'PASS', 'detail': 'ok'},
    ], {'cookie': 'bazi_session=x', 'valid_before_restart': True}))
    monkeypatch.setattr(vr, '_restart_check',
                        lambda cand, ctx: {'check': 'c', 'status': 'PASS', 'detail': 'ok'})

    out = tmp_path / 'report.json'
    assert vr.main(['--exe', str(exe), '--json-out', str(out)]) == 0
    data = json.loads(out.read_text(encoding='utf-8'))
    assert data['ok'] is True and data['verified'] == 4 and data['failed'] == 0


def test_any_failed_check_fails_the_run(tmp_path, monkeypatch):
    exe = tmp_path / 'XuanJiZi.exe'
    exe.write_bytes(b'MZ')
    monkeypatch.setattr(vr.Candidate, 'start', lambda self: True)
    monkeypatch.setattr(vr.Candidate, 'stop', lambda self: True)
    monkeypatch.setattr(vr, '_run_checks', lambda cand: ([
        {'check': 'a', 'status': 'PASS', 'detail': 'ok'},
        {'check': 'b', 'status': 'FAIL', 'detail': 'bad'},
    ], {'cookie': 'bazi_session=x', 'valid_before_restart': False}))
    monkeypatch.setattr(vr, '_restart_check',
                        lambda cand, ctx: {'check': 'c', 'status': 'PASS', 'detail': 'ok'})
    assert vr.main(['--exe', str(exe)]) == 1


def test_not_verified_is_not_a_pass(tmp_path, monkeypatch):
    """无法验证的项不能被算成通过：整体必须是 FAIL，并单列 not_verified。"""
    exe = tmp_path / 'XuanJiZi.exe'
    exe.write_bytes(b'MZ')
    monkeypatch.setattr(vr.Candidate, 'start', lambda self: True)
    monkeypatch.setattr(vr.Candidate, 'stop', lambda self: True)
    monkeypatch.setattr(vr, '_run_checks', lambda cand: ([
        {'check': 'a', 'status': 'PASS', 'detail': 'ok'},
        {'check': 'sse', 'status': 'NOT_VERIFIED', 'detail': 'no provider'},
    ], {'cookie': 'bazi_session=x', 'valid_before_restart': True}))
    monkeypatch.setattr(vr, '_restart_check',
                        lambda cand, ctx: {'check': 'c', 'status': 'PASS', 'detail': 'ok'})
    out = tmp_path / 'r.json'
    assert vr.main(['--exe', str(exe), '--json-out', str(out)]) == 1
    data = json.loads(out.read_text(encoding='utf-8'))
    assert data['not_verified'] == 1 and data['ok'] is False


def test_start_redirects_temp_clears_provider_env(tmp_path, monkeypatch):
    mod = _load()
    exe = tmp_path / "XuanJiZi.exe"
    exe.write_bytes(b"stub")
    captured = {}

    class _Proc:
        pid = 1234

        def poll(self):
            return 1

    def _fake_popen(cmd, **kwargs):
        captured.update(kwargs["env"])
        return _Proc()

    monkeypatch.setattr(mod.subprocess, "Popen", _fake_popen)
    monkeypatch.setattr(mod, "_wait_health", lambda *a, **k: False)
    monkeypatch.setattr(mod, "_create_kill_job", lambda: None)
    monkeypatch.setattr(mod, "_assign_to_job", lambda handle, pid: True)
    monkeypatch.setenv("DEEPSEEK_API_KEY", "leaked-provider-key")
    cand = mod.Candidate(exe=exe, port=1, log_path=tmp_path / "logs" / "cand.log", ttl=60)
    assert cand.start() is False
    scratch = tmp_path / "logs" / "candidate-scratch"
    assert captured["TEMP"] == str(scratch / "temp")
    assert captured["TMP"] == str(scratch / "temp")
    assert captured["LOCALAPPDATA"] == str(scratch / "localappdata")
    assert (scratch / "temp").is_dir() and (scratch / "localappdata").is_dir()
    assert captured["BAZI_SESSION_TTL"] == "60"
    assert "DEEPSEEK_API_KEY" not in captured
    assert cand.ownership_ok is False


def test_ownership_ok_requires_job_and_assignment(tmp_path, monkeypatch):
    mod = _load()
    exe = tmp_path / "XuanJiZi.exe"
    exe.write_bytes(b"stub")

    class _Proc:
        pid = 4321

        def poll(self):
            return 1

    monkeypatch.setattr(mod.subprocess, "Popen", lambda cmd, **kw: _Proc())
    monkeypatch.setattr(mod, "_wait_health", lambda *a, **k: False)
    monkeypatch.setattr(mod, "_create_kill_job", lambda: 7)
    monkeypatch.setattr(mod, "_assign_to_job", lambda handle, pid: False)
    cand = mod.Candidate(exe=exe, port=1, log_path=tmp_path / "c.log")
    cand.start()
    assert cand.ownership_ok is False


def test_stop_closes_job_and_reports_residue(tmp_path, monkeypatch):
    mod = _load()
    closed = []
    monkeypatch.setattr(mod, "_close_job", lambda handle: closed.append(handle))
    monkeypatch.setattr(mod, "_pid_alive", lambda pid: True)

    class _Proc:
        pid = 4242

        def poll(self):
            return None

        def terminate(self):
            pass

        def wait(self, timeout=None):
            return 0

    cand = mod.Candidate(exe=tmp_path / 'X.exe', port=1, log_path=tmp_path / 'c.log')
    cand.proc = _Proc()
    cand.job = 99
    assert cand.stop() is False
    assert closed == [99]


def test_stop_returns_true_when_nothing_left(tmp_path, monkeypatch):
    mod = _load()
    monkeypatch.setattr(mod, "_close_job", lambda handle: None)
    monkeypatch.setattr(mod, "_pid_alive", lambda pid: False)
    cand = mod.Candidate(exe=tmp_path / 'X.exe', port=1, log_path=tmp_path / 'c.log')
    cand.job = 5
    assert cand.stop() is True


def test_restart_check_requires_cookie_valid_before_restart(tmp_path):
    cand = _cand(tmp_path)
    result = vr._restart_check(cand, {'cookie': 'bazi_session=x',
                                      'valid_before_restart': False,
                                      'valid_before_restart_status': 401})
    assert result['status'] == 'FAIL'
    assert '未在旧实例上证明可用' in result['detail']


def test_run_checks_details_never_contain_cookie_value(tmp_path, monkeypatch):
    mod = _load()
    monkeypatch.setattr(mod, "_request", _fake_requests())
    monkeypatch.setattr(mod.time, "sleep", lambda *_: None)
    cand = _cand(tmp_path, ttl=0)
    cand.ownership_ok = True
    checks, context = mod._run_checks(cand)
    assert SECRET not in _details(checks)
    assert context['cookie'].startswith(f'bazi_session={SECRET}')
    assert context['valid_before_restart'] is True


def test_same_origin_write_must_be_200_not_merely_non_403(tmp_path, monkeypatch):
    """204/302 之类不能被当成功——裁定要求绑 200。"""
    mod = _load()
    monkeypatch.setattr(mod, "_request", _fake_requests(same_origin_status=204))
    monkeypatch.setattr(mod.time, "sleep", lambda *_: None)
    cand = _cand(tmp_path, ttl=0)
    cand.ownership_ok = True
    checks, _ = mod._run_checks(cand)
    same_origin = next(c for c in checks if c['check'] == '同源写成功')
    assert same_origin['status'] == 'FAIL'


def test_restart_judgement_uses_unexpired_cookie(tmp_path, monkeypatch):
    """过期 cookie 换实例也会 401；判据必须用重登后仍有效的 cookie。"""
    mod = _load()
    monkeypatch.setattr(mod, "_request", _fake_requests())
    monkeypatch.setattr(mod.time, "sleep", lambda *_: None)
    cand = _cand(tmp_path, ttl=0)
    cand.ownership_ok = True
    checks, context = mod._run_checks(cand)
    expired = next(c for c in checks if '到期后失效' in c['check'])
    assert expired['status'] == 'PASS'
    # 到期检查之后重登一次，上下文里的 cookie 与它不同
    assert context['valid_before_restart'] is True


def test_stream_and_pdf_are_not_verified_without_provider(tmp_path, monkeypatch):
    mod = _load()
    monkeypatch.setattr(mod, "_request", _fake_requests(
        stream_status=200,
        stream_body=b'event: error\ndata: {"text": "DEEPSEEK_API_KEY is not configured"}\n\n'))
    monkeypatch.setattr(mod.time, "sleep", lambda *_: None)
    cand = _cand(tmp_path, ttl=0)
    cand.ownership_ok = True
    checks, _ = mod._run_checks(cand)
    sse = next(c for c in checks if c['check'] == '流式（SSE）路径')
    assert sse['status'] == 'NOT_VERIFIED'


def test_bearer_client_path_checked(tmp_path, monkeypatch):
    mod = _load()
    monkeypatch.setattr(mod, "_request", _fake_requests(bearer_status=403))
    monkeypatch.setattr(mod.time, "sleep", lambda *_: None)
    cand = _cand(tmp_path, ttl=0)
    cand.ownership_ok = True
    checks, _ = mod._run_checks(cand)
    bearer = next(c for c in checks if c['check'] == 'Bearer 客户端可访问业务端点')
    assert bearer['status'] == 'FAIL'


def test_ownership_failure_surfaces_as_check(tmp_path, monkeypatch):
    mod = _load()
    monkeypatch.setattr(mod, "_request", _fake_requests())
    monkeypatch.setattr(mod.time, "sleep", lambda *_: None)
    cand = _cand(tmp_path, ttl=0)
    cand.ownership_ok = False
    checks, _ = mod._run_checks(cand)
    ownership = next(c for c in checks if c['check'] == '进程按实例所有权托管')
    assert ownership['status'] == 'FAIL'


def test_chart_creation_for_stream_pdf_sends_origin(tmp_path, monkeypatch):
    """cookie 认证的写操作要过同源检查；建盘请求不带 Origin 会被 403，导致 SSE/PDF 白记 NOT_VERIFIED。"""
    mod = _load()
    seen = {}
    base_fake = _fake_requests()

    def spy(url, *, method="GET", body=None, headers=None, timeout=30.0):
        if url.endswith("/api/chart"):
            seen.update(headers or {})
        return base_fake(url, method=method, body=body, headers=headers, timeout=timeout)

    monkeypatch.setattr(mod, "_request", spy)
    monkeypatch.setattr(mod.time, "sleep", lambda *_: None)
    cand = _cand(tmp_path, ttl=0)
    cand.ownership_ok = True
    checks, _ = mod._run_checks(cand)
    assert seen.get("Origin") == f"http://127.0.0.1:{cand.port}"
    assert next(c for c in checks if c['check'] == 'PDF 报告路径')['status'] == 'PASS'


def test_chart_creation_failure_records_not_verified(tmp_path, monkeypatch):
    mod = _load()
    monkeypatch.setattr(mod, "_request", _fake_requests(chart_status=403))
    monkeypatch.setattr(mod.time, "sleep", lambda *_: None)
    cand = _cand(tmp_path, ttl=0)
    cand.ownership_ok = True
    checks, _ = mod._run_checks(cand)
    for name in ('流式（SSE）路径', 'PDF 报告路径'):
        assert next(c for c in checks if c['check'] == name)['status'] == 'NOT_VERIFIED'


def test_kill_job_returns_none_off_windows(monkeypatch):
    mod = _load()
    monkeypatch.setattr(mod.os, "name", "posix")
    assert mod._create_kill_job() is None


def test_job_object_really_kills_descendants(tmp_path):
    """用无业务载荷的父子进程验证「实例所有权」清理是真生效，而不是只发 taskkill。"""
    mod = _load()
    if mod.os.name != "nt":
        import pytest
        pytest.skip("Job Object 语义只在 Windows 上存在")
    import subprocess as sp
    import time as _time

    job = mod._create_kill_job()
    assert job, "创建 Job Object 失败"
    pid_file = tmp_path / "child.pid"
    script = (
        "import subprocess, sys, time\n"
        "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(120)'])\n"
        f"open(r'{pid_file}', 'w').write(str(p.pid))\n"
        "time.sleep(120)\n"
    )
    parent = sp.Popen([sys.executable, "-c", script])
    try:
        assert mod._assign_to_job(job, parent.pid), "把父进程放进 Job Object 失败"
        deadline = _time.time() + 20
        while _time.time() < deadline and not pid_file.exists():
            _time.sleep(0.1)
        assert pid_file.exists(), "子进程没有起来"
        child_pid = int(pid_file.read_text().strip())
        assert mod._pid_alive(child_pid)

        mod._close_job(job)  # 关句柄 → 内核连带杀掉整个 job
        deadline = _time.time() + 20
        while _time.time() < deadline and (mod._pid_alive(parent.pid) or mod._pid_alive(child_pid)):
            _time.sleep(0.2)
        assert not mod._pid_alive(parent.pid), "父进程仍存活"
        assert not mod._pid_alive(child_pid), "子进程仍存活——实例所有权清理没有生效"
    finally:
        mod._close_job(job)
        if parent.poll() is None:
            parent.kill()
        parent.wait(timeout=10)

