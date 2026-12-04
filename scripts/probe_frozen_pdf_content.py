"""载荷冒烟探针：冻结版导出的 PDF 报告必须与排盘结果对得上（不是只看字节数）。

用法：
    python scripts/probe_frozen_pdf_content.py --payload dist/r130/XuanJiZi
    python scripts/probe_frozen_pdf_content.py --payload .tmp/m2-noreg/installdir

为什么需要它：e513 只验了「PDF 生成了、223,302 B、8 页、4 图、2 个内嵌字体」——
那证明的是文件结构，不是报告里写了什么。一个把日主写错、或者把降级文案写成
「身弱（日主占比 0%）」的报告，字节数与页数一样会看起来正常。所以这里把 PDF 的
文本抽出来，和同一次排盘返回的字段逐项对照。

判据三条：
1) PDF 文本非空；
2) 排盘里的日主天干/日主五行、四柱天干地支，都要在报告文本里出现；
3) 不许出现已知的错误文案（R-50 的「日主占比 0%」、旧错句「四合出深度报告」、堆栈行）。

探针只读：隔离 TEMP 与临时 BAZI_DB_PATH，不读模型凭据，不写安装目录。
"""
from __future__ import annotations

import argparse
import io
import json
import os
import pathlib
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

KEYS = (
    "DEEPSEEK_API_KEY", "ANTHROPIC_API_KEY", "OPENAI_API_KEY",
    "MOONSHOT_API_KEY", "DASHSCOPE_API_KEY", "ZHIPU_API_KEY", "BAZI_API_KEY",
)

FORBIDDEN = (
    "身弱（日主占比0%）",
    "身弱(日主占比0%)",
    "四合出深度报告",
    "Traceback (most recent call last)",
)

BIRTH = {"year": 1990, "month": 5, "day": 17, "hour": 9, "minute": 0,
         "gender": "male", "location": "北京"}

# 三个互不相同的命盘：基准、立夏前后（节气边界）、女命跨年（阴阳年干顺逆排分界）。
MATRIX = (
    BIRTH,
    {"year": 1990, "month": 5, "day": 6, "hour": 2, "minute": 0, "gender": "male", "location": "北京"},
    {"year": 1985, "month": 12, "day": 31, "hour": 23, "minute": 30, "gender": "female", "location": "上海"},
)


def parse_birth(text: str) -> dict:
    """`y,m,d,h,mi,gender[,city]` → `/api/chart` 的请求体；格式错就抛 ValueError。"""
    parts = [p.strip() for p in text.split(",")]
    if len(parts) < 6:
        raise ValueError(f"出生资料至少 6 段（年,月,日,时,分,性别），实得 {len(parts)}")
    try:
        year, month, day, hour, minute = (int(x) for x in parts[:5])
    except ValueError as exc:
        raise ValueError(f"前五段必须是整数：{exc}") from exc
    gender = parts[5]
    if gender not in ("male", "female"):
        raise ValueError(f"性别只接受 male/female，实得 {gender!r}")
    return {"year": year, "month": month, "day": day, "hour": hour, "minute": minute,
            "gender": gender, "location": parts[6] if len(parts) > 6 and parts[6] else "北京"}


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def expected_tokens(chart: dict) -> list[str]:
    """排盘里必须能在报告正文找到的字：日主天干与五行、四柱干支（去重保序）。"""
    tokens: list[str] = []
    day_master = chart.get("day_master") or {}
    if isinstance(day_master, dict):
        tokens.append(str(day_master.get("gan") or ""))
        tokens.append(str(day_master.get("wuxing") or ""))
    pillars = chart.get("four_pillars") or {}
    if isinstance(pillars, dict):
        for key in ("year", "month", "day", "hour"):
            pillar = pillars.get(key) or {}
            if isinstance(pillar, dict):
                tokens.append(str(pillar.get("gan") or ""))
                tokens.append(str(pillar.get("zhi") or ""))
    seen: set[str] = set()
    ordered: list[str] = []
    for token in tokens:
        if token and token not in seen:
            seen.add(token)
            ordered.append(token)
    return ordered


def verdict(text: str, chart: dict) -> dict:
    """判定：文本非空、排盘字都在、已知错误文案不出现。"""
    missing = [token for token in expected_tokens(chart) if token not in text]
    forbidden_hit = [phrase for phrase in FORBIDDEN if phrase in text]
    ok = bool(text.strip()) and not missing and not forbidden_hit
    return {"ok": ok, "missing": missing, "forbidden_hit": forbidden_hit,
            "expected": len(expected_tokens(chart))}


def extract_text(blob: bytes) -> str:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(blob))
    return "\n".join((page.extract_text() or "") for page in reader.pages)


def _get_json(port: int, path: str, payload: dict | None = None, timeout: float = 30):
    data = None
    headers = {}
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data,
                                 headers=headers, method="POST" if payload else "GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def probe(payload: pathlib.Path, birth: dict | None = None) -> dict:
    exe = payload / "XuanJiZi.exe"
    if not exe.is_file():
        return {"ok": False, "reason": f"找不到载荷可执行文件：{exe}"}
    port = _free_port()
    root = pathlib.Path(os.environ.get("PDF_PROBE_ROOT") or ".tmp")
    root.mkdir(parents=True, exist_ok=True)
    work = pathlib.Path(tempfile.mkdtemp(prefix="pdf-probe-", dir=str(root)))
    (work / "data").mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env["TEMP"] = str(work)
    env["TMP"] = str(work)
    env["BAZI_DB_PATH"] = str(work / "data" / "probe.db")
    env["BAZI_API_PORT"] = str(port)
    for key in KEYS:
        env.pop(key, None)
    log_path = work / "server.log"
    log = log_path.open("wb")
    proc = subprocess.Popen([str(exe), "--server-only"], cwd=str(payload), env=env,
                            stdout=log, stderr=subprocess.STDOUT)
    try:
        t0 = time.time()
        while time.time() - t0 < 180:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=2) as resp:
                    if resp.status == 200:
                        break
            except Exception:  # noqa: BLE001 - 没就绪就继续等
                time.sleep(0.4)
            if proc.poll() is not None:
                break
        ready = round(time.time() - t0, 2)
        _, chart = _get_json(port, "/api/chart", payload=birth or BIRTH)
        chart_id = chart.get("chart_id")
        _, job = _get_json(port, "/api/analyze/pdf", payload={"chart_id": chart_id, "template": "dark"})
        job_id = job.get("job_id")
        started = time.time()
        state = {}
        while time.time() - started < 180:
            _, state = _get_json(port, f"/api/jobs/{job_id}")
            if state.get("status") in ("done", "error"):
                break
            time.sleep(1)
        if state.get("status") != "done":
            return {"ok": False, "reason": f"PDF 任务未完成：{state.get('status')}", "job": job_id}
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/jobs/{job_id}/download", timeout=120) as resp:
            blob = resp.read()
        text = extract_text(blob)
        result = verdict(text, chart)
        result.update({"payload": str(payload), "birth": birth or BIRTH, "ready_s": ready, "chart_id": chart_id,
                       "pdf_bytes": len(blob), "text_chars": len(text),
                       "elapsed_s": round(time.time() - started, 1)})
        return result
    finally:
        proc.kill()
        proc.wait(timeout=30)
        log.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="冻结载荷 PDF 报告内容冒烟探针")
    parser.add_argument("--payload", default="dist/r130/XuanJiZi", help="载荷目录（含 XuanJiZi.exe）")
    parser.add_argument("--birth", help="单个命盘：y,m,d,h,mi,gender[,city]")
    parser.add_argument("--matrix", action="store_true", help="跑 MATRIX 里的三个命盘（基准/节气边界/女命跨年）")
    args = parser.parse_args()
    payload = pathlib.Path(args.payload)
    if args.matrix:
        cases = list(MATRIX)
    elif args.birth:
        cases = [parse_birth(args.birth)]
    else:
        cases = [BIRTH]
    results = [probe(payload, birth) for birth in cases]
    ok = all(r.get("ok") for r in results)
    print(json.dumps(results if len(results) > 1 else results[0], ensure_ascii=False, indent=1))
    print(f"RESULT: PASS（{sum(1 for r in results if r.get('ok'))}/{len(results)} 个命盘）" if ok
          else "RESULT: FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
