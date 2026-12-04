"""在候选 exe 上做运行时鉴权复验（裁定 r135 §4 + e434 裁定 §2）。

静态门（`verify_payload_auth_fix.py`）只能证明归档里有那几个常量与符号；这里启动**候选载荷本身**，
按真实 HTTP 路径核运行时义务：

1. 未认证的业务请求被拒（401）；
2. 错误凭据登录被拒（401）；
3. 正确凭据登录签发 HttpOnly 会话 cookie（明细只记属性布尔值，**不写 cookie 值**）；
4. 带会话 cookie 的业务请求通过；
5. cookie 认证下的**跨源写**被拒（403）；
6. 同源写绑定**成功状态 200**（不再是「只要不是 403 就算过」）；
7. `Authorization: Bearer` 客户端路径可访问业务端点（无 Origin、无 cookie）；
8. 登出后同一 cookie 立刻失效（401）；
9. 会话到期后失效（`BAZI_SESSION_TTL=60`，等 62 秒）；
10. 需要鉴权的下载/导出端点在未认证时被拒；
11. **重启**使一个此前仍有效的会话失效：先证明该 cookie 在旧实例上 200，再证明新实例 401；
12. 流式（`/api/chat/stream`）与 PDF（`/api/analyze/pdf`）义务：无 provider 凭据时记 `NOT_VERIFIED`，
    不算通过也不算失败——但整体 RESULT 仍会是 FAIL，因为有未核项。

进程按**实例所有权**清理：Windows 上把子进程放进 Job Object（`KILL_ON_JOB_CLOSE`），停止时关闭句柄由内核
连带杀掉全部后代；不再按映像名杀进程，也不依赖父 PID 是否还活着。清理后核一次「进程真的不在了」，
核不干净如实判 FAIL。**本脚本不构建、不安装、不改产品文件。**
"""

from __future__ import annotations

import argparse
import ctypes
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_EXE = ROOT / "dist/XuanJiZi/XuanJiZi.exe"
TTL = 60
API_KEY = "runtime-verify-key"
# 这些是「继承来的 provider 凭据」，验证时必须清掉，否则流式/PDF 会真外呼
PROVIDER_ENV = ("DEEPSEEK_API_KEY", "ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN",
                "OPENAI_API_KEY", "DEEPSEEK_BASE_URL", "ANTHROPIC_BASE_URL")

_JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE = 0x2000
_JOB_OBJECT_EXTENDED_LIMIT_INFORMATION = 9


class _JobBasicLimits(ctypes.Structure):
    _fields_ = [("PerProcessUserTimeLimit", ctypes.c_int64),
                ("PerJobUserTimeLimit", ctypes.c_int64),
                ("LimitFlags", ctypes.c_uint32),
                ("MinimumWorkingSetSize", ctypes.c_size_t),
                ("MaximumWorkingSetSize", ctypes.c_size_t),
                ("ActiveProcessLimit", ctypes.c_uint32),
                ("Affinity", ctypes.c_size_t),
                ("PriorityClass", ctypes.c_uint32),
                ("SchedulingClass", ctypes.c_uint32)]


class _JobIoCounters(ctypes.Structure):
    _fields_ = [(n, ctypes.c_uint64) for n in
                ("ReadOperationCount", "WriteOperationCount", "OtherOperationCount",
                 "ReadTransferCount", "WriteTransferCount", "OtherTransferCount")]


class _JobExtendedLimits(ctypes.Structure):
    _fields_ = [("BasicLimitInformation", _JobBasicLimits),
                ("IoInfo", _JobIoCounters),
                ("ProcessMemoryLimit", ctypes.c_size_t),
                ("JobMemoryLimit", ctypes.c_size_t),
                ("PeakProcessMemoryUsed", ctypes.c_size_t),
                ("PeakJobMemoryUsed", ctypes.c_size_t)]


def _create_kill_job():
    """建一个「句柄一关就杀掉全部后代」的 Job Object；失败返回 None。"""
    if os.name != "nt":
        return None
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateJobObjectW.restype = ctypes.c_void_p
        handle = k32.CreateJobObjectW(None, None)
        if not handle:
            return None
        info = _JobExtendedLimits()
        info.BasicLimitInformation.LimitFlags = _JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        ok = k32.SetInformationJobObject(ctypes.c_void_p(handle),
                                         _JOB_OBJECT_EXTENDED_LIMIT_INFORMATION,
                                         ctypes.byref(info), ctypes.sizeof(info))
        if not ok:
            k32.CloseHandle(ctypes.c_void_p(handle))
            return None
        return handle
    except (OSError, AttributeError):
        return None


def _assign_to_job(handle, pid: int) -> bool:
    if os.name != "nt" or not handle:
        return False
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.OpenProcess.restype = ctypes.c_void_p
        proc = k32.OpenProcess(0x1F0FFF, False, pid)  # PROCESS_ALL_ACCESS
        if not proc:
            return False
        try:
            return bool(k32.AssignProcessToJobObject(ctypes.c_void_p(handle), ctypes.c_void_p(proc)))
        finally:
            k32.CloseHandle(ctypes.c_void_p(proc))
    except (OSError, AttributeError):
        return False


def _close_job(handle) -> None:
    if os.name != "nt" or not handle:
        return
    try:
        ctypes.WinDLL("kernel32", use_last_error=True).CloseHandle(ctypes.c_void_p(handle))
    except (OSError, AttributeError):
        pass


def _pid_alive(pid: int) -> bool:
    if os.name != "nt":
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False
    try:
        out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"],
                             capture_output=True, text=True, timeout=30, check=False).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return str(pid) in out


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _request(url: str, *, method: str = "GET", body: bytes | None = None,
             headers: dict | None = None, timeout: float = 30.0):
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read()
    except Exception as exc:  # noqa: BLE001 - 连接失败也要作为证据返回
        return None, {}, str(exc).encode()


def _wait_health(base: str, proc: subprocess.Popen, timeout: float = 300.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            return False
        status, _, _ = _request(f"{base}/api/health", timeout=3)
        if status == 200:
            return True
        time.sleep(1.5)
    return False


class Candidate:
    def __init__(self, exe: Path, port: int, log_path: Path, ttl: int = TTL,
                 data_dir: Path | None = None):
        self.exe, self.port, self.log_path, self.ttl = exe, port, log_path, ttl
        self.proc: subprocess.Popen | None = None
        self.job = None
        self.ownership_ok = False
        self.data_dir = data_dir or (log_path.parent / "candidate-scratch")
        self.base = f"http://127.0.0.1:{port}"

    def start(self) -> bool:
        env = dict(os.environ)
        scratch = self.data_dir
        (scratch / "temp").mkdir(parents=True, exist_ok=True)
        (scratch / "localappdata").mkdir(parents=True, exist_ok=True)
        for name in PROVIDER_ENV:
            env.pop(name, None)
        env.update({
            # 本机 %TEMP% 对当前令牌不可写，PyInstaller 引导器会以
            # "Could not create temporary directory!" / 退出码 -1 立即终止，
            # 因此验证时把 TEMP/TMP/LOCALAPPDATA 指到可写临时目录。
            "TEMP": str(scratch / "temp"),
            "TMP": str(scratch / "temp"),
            "LOCALAPPDATA": str(scratch / "localappdata"),
            "BAZI_API_KEY": API_KEY,
            "BAZI_API_PORT": str(self.port),
            "BAZI_API_HOST": "127.0.0.1",
            "BAZI_SESSION_TTL": str(self.ttl),
            "BAZI_LOG_LEVEL": "INFO",
        })
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.job = _create_kill_job()
        handle = self.log_path.open("wb")
        try:
            self.proc = subprocess.Popen([str(self.exe), "--server-only"], env=env,
                                         stdout=handle, stderr=subprocess.STDOUT,
                                         cwd=str(self.exe.parent))
        except OSError:
            handle.close()
            return False
        self.ownership_ok = bool(self.job) and _assign_to_job(self.job, self.proc.pid)
        return _wait_health(self.base, self.proc)

    def stop(self) -> bool:
        """停进程并核「真的不在了」；返回 False 表示还有残留。"""
        proc = self.proc
        pid = getattr(proc, "pid", None)
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                proc.kill()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    pass
        if self.job:
            _close_job(self.job)
            self.job = None
        if pid and _pid_alive(pid):
            return False
        return True


def _set_cookie_raw(headers: dict) -> str:
    for k, v in headers.items():
        if k.lower() == "set-cookie":
            return v
    return ""


def _cookie_from(headers: dict) -> str:
    for k, v in headers.items():
        if k.lower() != "set-cookie":
            continue
        first = v.split(";")[0]
        if first.startswith("bazi_session="):
            return first
    return ""


def _post_json(base: str, path: str, payload: dict, headers: dict | None = None):
    body = json.dumps(payload).encode()
    h = {"Content-Type": "application/json"}
    h.update(headers or {})
    return _request(base + path, method="POST", body=body, headers=h)


def _cookie_attrs(raw: str) -> dict:
    low = raw.lower()
    attrs = {"httponly": "httponly" in low, "samesite": "samesite" in low,
             "secure": "secure" in low}
    attrs["max_age"] = "max-age" in low
    return attrs


def _run_checks(cand: Candidate) -> tuple[list[dict], dict]:
    checks: list[dict] = []
    base = cand.base
    host = f"127.0.0.1:{cand.port}"

    def add(name, ok, detail, status: str | None = None):
        checks.append({"check": name, "detail": detail,
                       "status": status or ("PASS" if ok else "FAIL")})

    status, _, _ = _request(f"{base}/api/health")
    add("health 可访问", status == 200, f"GET /api/health → {status}")

    add("进程按实例所有权托管", cand.ownership_ok,
        "Job Object 已创建并接管子进程" if cand.ownership_ok
        else "Job Object 创建或接管失败（无法保证后代进程被杀）")

    status, _, _ = _request(f"{base}/api/charts")
    add("未认证业务请求被拒", status == 401, f"GET /api/charts（无凭据）→ {status}")

    status, _, _ = _post_json(base, "/api/auth/login", {"key": "wrong-key"})
    add("错误凭据登录被拒", status == 401, f"POST /api/auth/login(wrong) → {status}")

    status, headers, _ = _post_json(base, "/api/auth/login", {"key": API_KEY})
    raw = _set_cookie_raw(headers)
    cookie = _cookie_from(headers)
    attrs = _cookie_attrs(raw)
    add("登录签发会话 cookie", status == 200 and bool(cookie),
        f"POST /api/auth/login → {status}; 有会话 cookie={bool(cookie)}")
    add("会话 cookie 属性齐全", attrs["httponly"] and attrs["max_age"],
        f"HttpOnly={attrs['httponly']} Max-Age={attrs['max_age']} "
        f"SameSite={attrs['samesite']} Secure={attrs['secure']}")

    status, _, _ = _request(f"{base}/api/charts", headers={"Cookie": cookie})
    add("会话 cookie 通过业务请求", status == 200, f"GET /api/charts(cookie) → {status}")
    session_valid_before_restart = status == 200

    status, _, _ = _post_json(base, "/api/charts/save", {"chart_id": "x"},
                              {"Cookie": cookie, "Origin": "http://evil.example"})
    add("cookie 跨源写被拒", status == 403, f"POST /api/charts/save(Origin=evil) → {status}")

    status, _, _ = _post_json(base, "/api/charts/save", {"chart_id": "x"},
                              {"Cookie": cookie, "Origin": f"http://{host}"})
    add("同源写成功", status == 200, f"POST /api/charts/save(Origin 同源) → {status}（要求 200）")

    status, _, _ = _request(f"{base}/api/charts", headers={"Authorization": f"Bearer {API_KEY}"})
    add("Bearer 客户端可访问业务端点", status == 200,
        f"GET /api/charts(Authorization: Bearer, 无 Origin) → {status}")

    status, _, _ = _request(f"{base}/api/admin/backup/download", method="POST")
    add("需鉴权的下载端点未认证被拒", status == 401,
        f"POST /api/admin/backup/download（无凭据）→ {status}")

    extra = _stream_and_pdf_checks(cand, cookie, checks)

    status, _, _ = _post_json(base, "/api/auth/logout", {}, {"Cookie": cookie})
    status_after, _, _ = _request(f"{base}/api/charts", headers={"Cookie": cookie})
    add("登出后 cookie 立即失效", status_after == 401,
        f"logout → {status}; 之后 GET /api/charts(cookie) → {status_after}")

    status, headers, _ = _post_json(base, "/api/auth/login", {"key": API_KEY})
    exp_cookie = _cookie_from(headers)
    time.sleep(cand.ttl + 2)
    status_exp, _, _ = _request(f"{base}/api/charts", headers={"Cookie": exp_cookie})
    add(f"会话 {cand.ttl}s 到期后失效", status_exp == 401,
        f"等待 {cand.ttl + 2}s 后 GET /api/charts(过期 cookie) → {status_exp}")

    # 重启判据要用**仍在有效期**的 cookie：先重登（新 cookie，未过期），并当场证明它在旧实例上可用
    status, headers, _ = _post_json(base, "/api/auth/login", {"key": API_KEY})
    fresh_cookie = _cookie_from(headers)
    status_alive, _, _ = _request(f"{base}/api/charts", headers={"Cookie": fresh_cookie})
    context = {
        "cookie": fresh_cookie,
        "valid_before_restart": status_alive == 200 and bool(fresh_cookie),
        "valid_before_restart_status": status_alive,
        "earlier_session_valid": session_valid_before_restart,
        "extra": extra,
    }
    return checks, context


def _stream_and_pdf_checks(cand: Candidate, cookie: str, checks: list[dict]) -> dict:
    """流式与 PDF 义务：能核就核，缺 provider 就如实记 NOT_VERIFIED。"""
    base = cand.base
    origin = f"http://127.0.0.1:{cand.port}"
    out: dict = {}
    # cookie 认证的写操作要求同源，建盘请求必须带 Origin，否则 403（不是路径不通）
    status, _, body = _post_json(base, "/api/chart",
                                 {"year": 1990, "month": 5, "day": 20, "hour": 10,
                                  "minute": 0, "gender": "male", "location": "Beijing"},
                                 {"Cookie": cookie, "Origin": origin})
    chart_id = ""
    if status in (200, 201):
        try:
            chart_id = json.loads(body.decode("utf-8")).get("chart_id", "")
        except (ValueError, AttributeError):
            chart_id = ""
    out["chart_id"] = chart_id
    if not chart_id:
        checks.append({"check": "流式（SSE）路径", "status": "NOT_VERIFIED",
                       "detail": f"无法建盘（POST /api/chart → {status}），流式路径未核"})
        checks.append({"check": "PDF 报告路径", "status": "NOT_VERIFIED",
                       "detail": f"无法建盘（POST /api/chart → {status}），PDF 路径未核"})
        return out

    status, headers, body = _request(f"{base}/api/chat/stream?chart_id={chart_id}"
                                     f"&message=ping", headers={"Cookie": cookie}, timeout=20)
    ctype = next((v for k, v in headers.items() if k.lower() == "content-type"), "")
    text = body[:200].decode("utf-8", "replace") if body else ""
    is_stream = status == 200 and "text/event-stream" in ctype.lower()
    provider_missing = any(marker in text for marker in ("api_key", "API_KEY", "未配置", "provider"))
    if is_stream and not provider_missing:
        checks.append({"check": "流式（SSE）路径", "status": "PASS",
                       "detail": f"GET /api/chat/stream → {status} {ctype}"})
    elif is_stream and provider_missing:
        checks.append({"check": "流式（SSE）路径", "status": "NOT_VERIFIED",
                       "detail": f"SSE 已建立（{status} {ctype}），但事件里是 provider 缺失提示"})
    else:
        checks.append({"check": "流式（SSE）路径", "status": "FAIL",
                       "detail": f"GET /api/chat/stream → {status} {ctype!r}；响应前 200 字={text!r}"})
    out["stream_status"] = status

    status, _, body = _post_json(base, "/api/analyze/pdf", {"chart_id": chart_id},
                                 {"Cookie": cookie, "Origin": origin})
    text = body[:200].decode("utf-8", "replace") if body else ""
    if status in (200, 201, 202):
        checks.append({"check": "PDF 报告路径", "status": "PASS",
                       "detail": f"POST /api/analyze/pdf → {status}"})
    elif status == 401:
        checks.append({"check": "PDF 报告路径", "status": "FAIL",
                       "detail": "带 cookie 仍 401"})
    else:
        checks.append({"check": "PDF 报告路径", "status": "NOT_VERIFIED",
                       "detail": f"POST /api/analyze/pdf → {status}；响应前 200 字={text!r}"})
    out["pdf_status"] = status
    return out


def _restart_check(cand: Candidate, context: dict) -> dict:
    cookie = context.get("cookie", "")
    if not context.get("valid_before_restart"):
        return {"check": "重启使仍有效的会话失效", "status": "FAIL",
                "detail": f"重启前该 cookie 未在旧实例上证明可用（"
                          f"GET /api/charts → {context.get('valid_before_restart_status')}）"}
    cleanup_ok = cand.stop()
    if not cleanup_ok:
        return {"check": "重启使仍有效的会话失效", "status": "FAIL",
                "detail": "旧实例进程树未清理干净，重启不可信"}
    port = _free_port()
    fresh = Candidate(cand.exe, port,
                      cand.log_path.with_name(cand.log_path.stem + "-restart.log"),
                      cand.ttl, cand.data_dir)
    if not fresh.start():
        fresh.stop()
        return {"check": "重启使仍有效的会话失效", "status": "FAIL", "detail": "重启后服务未就绪"}
    try:
        status, _, _ = _request(f"{fresh.base}/api/charts", headers={"Cookie": cookie})
        return {"check": "重启使仍有效的会话失效",
                "status": "PASS" if status == 401 else "FAIL",
                "detail": f"重启前 200、重启后 GET /api/charts(同一 cookie) → {status}"}
    finally:
        fresh.stop()


def _summarize(checks: list[dict]) -> tuple[int, int, int]:
    failed = sum(1 for c in checks if c["status"] == "FAIL")
    not_verified = sum(1 for c in checks if c["status"] == "NOT_VERIFIED")
    passed = sum(1 for c in checks if c["status"] == "PASS")
    return passed, failed, not_verified


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--exe", default=str(DEFAULT_EXE))
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--json-out")
    ap.add_argument("--log-dir", default="evidence/candidate-runtime")
    args = ap.parse_args(argv)

    exe = Path(args.exe)
    if not exe.is_file():
        print(f"[FAIL] 候选载荷不存在：{exe}")
        print("RESULT: FAIL (1 issue(s))")
        return 2

    port = args.port or _free_port()
    log_dir = ROOT / args.log_dir
    log = log_dir / f"candidate-{int(time.time())}.log"
    cand = Candidate(exe, port, log, data_dir=log_dir / "candidate-scratch"
                     / f"run-{int(time.time())}")
    facts = {"exe": str(exe), "exe_bytes": exe.stat().st_size, "port": port, "checks": []}

    if not cand.start():
        cand.stop()
        facts["checks"] = [{"check": "候选进程启动", "status": "FAIL",
                            "detail": f"启动了 {exe.name} 但 /api/health 未就绪，见日志 {log}"}]
    else:
        try:
            checks, context = _run_checks(cand)
            checks.append(_restart_check(cand, context))
            facts["checks"] = checks
        finally:
            if not cand.stop():
                facts["checks"].append({"check": "验证后进程树清理", "status": "FAIL",
                                        "detail": "停止后仍有残留进程"})
            else:
                facts["checks"].append({"check": "验证后进程树清理", "status": "PASS",
                                        "detail": "Job Object 关闭后无残留"})

    for c in facts["checks"]:
        print(f"[{c['status']:>12}] {c['check']}：{c['detail']}")
    passed, failed, not_verified = _summarize(facts["checks"])
    facts.update({"verified": passed, "failed": failed,
                  "not_verified": not_verified, "total": len(facts["checks"])})
    facts["ok"] = failed == 0 and not_verified == 0

    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(facts, ensure_ascii=False, indent=1), encoding="utf-8")

    if failed or not_verified:
        print(f"RESULT: FAIL ({failed} issue(s), {not_verified} not_verified)")
        return 1
    print(f"RESULT: PASS ({passed} 项运行时义务在候选载荷上通过)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
