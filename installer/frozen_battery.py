# -*- coding: utf-8 -*-
"""Frozen battery: launch the built bundle and verify the full runtime surface.

Extends the e69 scope with R-P10-1 coverage (e87/e94 lineage).

Launches dist/XuanJiZi/XuanJiZi.exe --server-only on a free port, then verifies:
health / index(data-tools-modal) / chart / analyze / PDF / archives / versions / audit
/ served app.js wiring markers / backup download with sha header.
Exit 0 only if all checks pass.
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

EXE = str(Path(__file__).resolve().parent.parent / "dist" / "XuanJiZi" / "XuanJiZi.exe")

results: list[tuple[str, bool, str]] = []


def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


PORT = free_port()
BASE = f"http://127.0.0.1:{PORT}"


def req(method: str, path: str, body: dict | None = None, timeout: int = 60):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, method=method,
                               headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(r, timeout=timeout) as resp:
        return resp.status, resp.read(), dict(resp.headers)


def check(name: str, ok: bool, detail: str):
    results.append((name, ok, detail))
    print(("[PASS] " if ok else "[FAIL] ") + name + " :: " + detail, flush=True)


def main() -> int:
    env = dict(os.environ, BAZI_API_PORT=str(PORT))
    proc = subprocess.Popen([EXE, "--server-only"], env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        code = 0
        waited = 0
        for i in range(45):
            time.sleep(2)
            waited = (i + 1) * 2
            try:
                code, _, _ = req("GET", "/api/health", timeout=5)
                break
            except Exception:
                continue
        check("health", code == 200, f"HTTP {code} after {waited}s on port {PORT}")

        st, body, _ = req("GET", "/")
        check("index_data_tools_modal", st == 200 and b"data-tools-modal" in body,
              f"HTTP {st}, data-tools-modal {'present' if b'data-tools-modal' in body else 'MISSING'}")

        st, body, _ = req("GET", "/static/app.js")
        wiring = sum(1 for m in (b"admin/backup/download", b"admin/restore/upload", b"charts/")
                     if m in body)
        check("app_js_wiring_served", st == 200 and wiring == 3,
              f"HTTP {st}, wiring markers {wiring}/3, {len(body)} bytes")

        st, body, _ = req("POST", "/api/chart",
                          {"year": 1993, "month": 7, "day": 15, "hour": 14, "minute": 0,
                           "gender": "male"})
        d = json.loads(body)
        fp = d.get("four_pillars", {})
        yz = (fp.get("year", {}).get("gan", ""), fp.get("year", {}).get("zhi", ""))
        check("chart", st == 200 and yz == ("癸", "酉"), f"HTTP {st}, year pillar {yz}")

        st, body, _ = req("POST", "/api/analyze",
                          {"chart_id": d["chart_id"], "question": "请分析我的事业",
                           "report_tab": "career"})
        txt = body.decode("utf-8", "replace")
        check("analyze", st == 200 and len(txt) > 200, f"HTTP {st}, {len(txt)} chars")

        st, body, _ = req("POST", "/api/analyze/pdf",
                          {"chart_id": d["chart_id"], "question": "请分析我的事业",
                           "report_tab": "career"}, timeout=120)
        job = json.loads(body)
        check_url = job.get("check_url", "")
        pdf_bytes = b""
        pdf_status = "?"
        for _ in range(60):
            time.sleep(1)
            st2, body2, _ = req("GET", check_url, timeout=10)
            jd = json.loads(body2)
            pdf_status = jd.get("status", "?")
            if pdf_status in ("done", "error"):
                if pdf_status == "done":
                    st3, pdf_bytes, _ = req("GET", jd["download_url"], timeout=30)
                break
        is_pdf = pdf_bytes[:5] == b"%PDF-"
        check("pdf", is_pdf and len(pdf_bytes) > 10000,
              f"submit HTTP {st}, job status {pdf_status}, {len(pdf_bytes)} bytes, header {pdf_bytes[:5]!r}")

        st, body, _ = req("GET", f"/api/archives?chart_id={d['chart_id']}")
        check("archives", st == 200, f"HTTP {st}")

        st, body, _ = req("GET", f"/api/charts/{d['chart_id']}/versions")
        check("versions", st == 200, f"HTTP {st}")

        st, body, _ = req("GET", "/api/admin/audit")
        check("audit", st == 200, f"HTTP {st}")

        st, body, hdrs = req("POST", "/api/admin/backup/download")
        sha = next((v for k, v in hdrs.items() if k.lower() == "x-backup-sha256"), "")
        check("backup_download", st == 200 and len(body) > 100000 and len(sha) == 64,
              f"HTTP {st}, {len(body)} bytes, x-backup-sha256={sha[:16]}…")

        st, body, _ = req("GET", f"/api/charts/{d['chart_id']}/export")
        ok_exp = st == 200
        if ok_exp:
            exp = json.loads(body)
            ok_exp = exp.get("export_version") is not None and "chart" in exp
        check("chart_export_bundle", ok_exp, f"HTTP {st}, export_version present")

        failed = [n for n, ok, _ in results if not ok]
        print(f"=== SUMMARY: {len(results) - len(failed)}/{len(results)} PASS ===")
        return 1 if failed else 0
    finally:
        proc.kill()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            pass
        _kill_stray_bundle_processes()


def _kill_stray_bundle_processes() -> None:
    """清理本载荷路径下仍存活的进程（PyInstaller 引导进程/子进程）。

    只按 ExecutablePath 精确匹配 EXE，绝不按进程名清场，避免误杀用户正在运行的应用。
    """
    script = (
        "Get-Process XuanJiZi -ErrorAction SilentlyContinue | "
        f"Where-Object {{ $_.Path -eq '{EXE}' }} | ForEach-Object {{ $_.Kill() }}"
    )
    try:
        subprocess.run(["powershell", "-NoProfile", "-Command", script],
                       capture_output=True, timeout=30, check=False)
    except (OSError, subprocess.SubprocessError):
        pass


if __name__ == "__main__":
    sys.exit(main())
