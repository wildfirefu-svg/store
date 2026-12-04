"""Compare a frozen payload's /api/chart output with the in-process engine.

Why: the payload ships a frozen copy of bazi_calculator. `check_source_identity`
proves the sources are the same bytes, but not that the binary computes the same
charts. This probe asks the running payload for a few charts and compares the
four pillars, day master and 大运 summary with `compute_chart` in this process —
the entry point the API documents as the single calculation path.

Read-only: it starts the payload with an isolated TEMP/DB, posts births, and
never writes into the payload directory or the workspace's real data.

Usage:
    python scripts/probe_frozen_chart_parity.py --payload dist/r130/XuanJiZi
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES = Path("tests/case_db.json")

# Rows that the case database and the delivery entry point disagree on, plus a
# plain baseline. They are the cases where a frozen copy would drift first.
DEFAULT_IDS = ("SYS0000", "EDGE546", "RND608", "RND609", "EDGE545")


def load_cases(path: Path = CASES, ids: tuple[str, ...] = DEFAULT_IDS) -> list[dict]:
    """Return case rows from case_db.json for the requested ids, in order."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = data["cases"] if isinstance(data, dict) else data
    by_id = {row["id"]: row for row in rows}
    cases = []
    for cid in ids:
        row = by_id.get(cid)
        if row is None:
            raise ValueError(f"case_db 里没有 {cid}")
        cases.append(
            {
                "id": cid,
                "year": row["year"],
                "month": row["month"],
                "day": row["day"],
                "hour": row["hour"],
                "gender": row["gender"],
            }
        )
    return cases


def engine_values(case: dict, compute=None) -> dict:
    """Compute the values the probe compares, using the in-process engine."""
    if compute is None:  # pragma: no cover - imported lazily for speed
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from bazi_calculator import compute_chart as compute
    chart = compute(
        case["year"], case["month"], case["day"], case["hour"], 0, case["gender"],
        "北京",
    )
    fp = chart["four_pillars"]
    summary = chart.get("dayun_summary") or {}
    return {
        "pillars": {k: f"{fp[k]['gan']}{fp[k]['zhi']}" for k in ("year", "month", "day", "hour")},
        "day_master": chart["day_master"]["gan"],
        "dayun_direction": summary.get("direction", ""),
        "starting_age": round(float(summary.get("starting_age") or 0.0), 1),
    }


def payload_values(chart: dict) -> dict:
    """Extract the same comparison fields from a /api/chart response body."""
    fp = chart["four_pillars"]
    summary = chart.get("dayun_summary") or {}
    return {
        "pillars": {k: f"{fp[k]['gan']}{fp[k]['zhi']}" for k in ("year", "month", "day", "hour")},
        "day_master": chart["day_master"]["gan"],
        "dayun_direction": summary.get("direction", ""),
        "starting_age": round(float(summary.get("starting_age") or 0.0), 1),
    }


def compare(engine: dict, payload: dict) -> list[str]:
    """Return human-readable mismatches; an empty list means parity."""
    problems = []
    for key in ("year", "month", "day", "hour"):
        a, b = engine["pillars"][key], payload["pillars"][key]
        if a != b:
            problems.append(f"pillars.{key}: 引擎 {a} / 载荷 {b}")
    for key in ("day_master", "dayun_direction", "starting_age"):
        if engine[key] != payload[key]:
            problems.append(f"{key}: 引擎 {engine[key]!r} / 载荷 {payload[key]!r}")
    return problems


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _wait_health(port: int, deadline: float) -> bool:
    url = f"http://127.0.0.1:{port}/api/health"
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return True
        except (urllib.error.URLError, OSError):
            time.sleep(0.2)
    return False


def _post_chart(port: int, case: dict) -> dict:
    body = json.dumps(
        {
            "year": case["year"],
            "month": case["month"],
            "day": case["day"],
            "hour": case["hour"],
            "minute": 0,
            "gender": case["gender"],
            "location": "北京",
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"http://127.0.0.1:{port}/api/chart",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def run(payload: Path, cases: list[dict], runner=subprocess.run) -> int:
    exe = Path(payload) / "XuanJiZi.exe"
    if not exe.is_file():
        print(f"FAIL: 找不到载荷可执行文件 {exe}")
        return 2
    port = _free_port()
    work = Path(tempfile.mkdtemp(prefix="probe-parity-", dir=str(ROOT / ".tmp")))
    env = dict(os.environ)
    env.update(
        {
            "TEMP": str(work / "temp"),
            "TMP": str(work / "temp"),
            "BAZI_DB_PATH": str(work / "data" / "bazi.db"),
            "DEEPSEEK_API_KEY": "",
            "ANTHROPIC_API_KEY": "",
            "BAZI_API_PORT": str(port),
        }
    )
    (work / "temp").mkdir(parents=True, exist_ok=True)
    (work / "data").mkdir(parents=True, exist_ok=True)
    log = open(work / "payload.log", "wb")
    proc = subprocess.Popen(
        [str(exe), "--server-only"],
        cwd=str(work),
        env=env,
        stdout=log,
        stderr=subprocess.STDOUT,
    )
    try:
        if not _wait_health(port, time.monotonic() + 120):
            print("FAIL: 载荷在 120 s 内未就绪")
            return 2
        failures = 0
        for case in cases:
            engine = engine_values(case)
            try:
                payload = payload_values(_post_chart(port, case))
            except (urllib.error.URLError, OSError, KeyError) as exc:
                print(f"[FAIL] {case['id']}: 请求失败 {exc}")
                failures += 1
                continue
            problems = compare(engine, payload)
            if problems:
                failures += 1
                print(f"[FAIL] {case['id']}: " + "; ".join(problems))
            else:
                print(f"[ OK ] {case['id']}: " + " ".join(payload["pillars"].values()))
        verdict = "PASS" if failures == 0 else "FAIL"
        print(f"RESULT: {verdict} ({len(cases) - failures}/{len(cases)} 盘与引擎一致)")
        return 0 if failures == 0 else 1
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=20)
        except subprocess.TimeoutExpired:  # pragma: no cover
            proc.kill()
        log.close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--payload", required=True, help="载荷目录，例如 dist/r130/XuanJiZi")
    parser.add_argument("--ids", default=",".join(DEFAULT_IDS), help="case_db 里的用例 id，逗号分隔")
    args = parser.parse_args(argv)
    ids = tuple(x.strip() for x in args.ids.split(",") if x.strip())
    try:
        cases = load_cases(ids=ids)
    except (OSError, ValueError, KeyError) as exc:
        print(f"FAIL: 读取用例失败 {exc}")
        return 2
    return run(Path(args.payload), cases)


if __name__ == "__main__":
    sys.exit(main())
