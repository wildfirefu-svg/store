#!/usr/bin/env python3
"""Run a focused smoke test and record the result for harness evidence."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RESULT_DIR = PROJECT_ROOT / ".better-harness"
RESULT_FILE = RESULT_DIR / "verify-smoke.result.json"
CLAIM = "focused smoke tests passed"


def _sanitized_env() -> dict:
    """Drop PYTHONIOENCODING so inherited UTF-8 stdout cannot break child tests.

    AGENTS.md §14: setting PYTHONIOENCODING=utf-8 for the outer process makes
    children emit UTF-8 while tests decode with the local code page (GBK),
    producing UnicodeDecodeError and false failures (seen twice: e91a, e205).
    """
    env = dict(os.environ)
    for name in ("PYTHONIOENCODING", "PYTHONUTF8"):
        env.pop(name, None)
    return env


def find_python() -> str:
    venv_python = PROJECT_ROOT / ".venv" / "Scripts" / "python.exe"
    if venv_python.exists():
        return str(venv_python)
    venv_python_posix = PROJECT_ROOT / ".venv" / "bin" / "python"
    if venv_python_posix.exists():
        return str(venv_python_posix)
    return sys.executable


def main() -> int:
    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    python = find_python()
    # Fast, core pytest files: calculator pillars + frontend asset checks,
    # plus the phase6 experiment focused suites so the verified smoke layer
    # intersects the active experiment change surface.
    command = [
        python,
        "-m",
        "pytest",
        "tests/test_bazi_calculator_pillars.py",
        "tests/test_frontend_assets.py",
        "tests/test_phase6_6b1.py",
        "tests/test_phase6_6b2.py",
        "-q",
        "--tb=short",
    ]

    started_at = datetime.now(timezone.utc).isoformat()
    proc = subprocess.run(
        command,
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        env=_sanitized_env(),
        encoding="utf-8",
        errors="replace",
    )
    finished_at = datetime.now(timezone.utc).isoformat()

    passed = proc.returncode == 0
    result = {
        "claim": CLAIM,
        "status": "verified" if passed else "failed",
        "command": " ".join(command),
        "exitCode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "startedAt": started_at,
        "finishedAt": finished_at,
    }

    RESULT_FILE.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps({"claim": result["claim"], "status": result["status"], "exitCode": result["exitCode"]}))
    return proc.returncode


if __name__ == "__main__":
    sys.exit(main())
