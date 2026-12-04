#!/usr/bin/env python3
"""R-37：api_server 必须在任意工作目录下都能 import 并服务静态资源。

旧实现把 `static/`、`templates/*.html` 写成相对进程工作目录的路径，非仓库根启动
时 import 期就抛 `RuntimeError: Directory 'static' does not exist`，页面与静态资源
一并失效。这里用子进程换工作目录跑真实 import + 两个真实请求来钉住，而不是断言
源码里「有没有写成 BASE_DIR」。
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

PROBE = """
import sys
sys.path.insert(0, REPO)
import api_server
from fastapi.testclient import TestClient

client = TestClient(api_server.app)
print("BASE", api_server.BASE_DIR)
print("INDEX", client.get("/").status_code)
print("STATIC", client.get("/static/benchmark.html").status_code)
"""


def test_api_imports_and_serves_from_foreign_cwd(tmp_path):
    code = f"REPO = {str(REPO)!r}\n" + PROBE
    env = dict(os.environ)
    env["BAZI_DB_PATH"] = str(tmp_path / "isolated.db")
    env.pop("PYTHONPATH", None)

    proc = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(tmp_path),  # 故意不在仓库根
        capture_output=True,
        env=env,
    )
    out = proc.stdout.decode("utf-8", errors="replace")

    assert proc.returncode == 0, out + proc.stderr.decode("utf-8", errors="replace")
    assert f"BASE {REPO}" in out
    assert "INDEX 200" in out
    assert "STATIC 200" in out


def test_base_dir_is_repo_root():
    import api_server

    assert api_server.BASE_DIR == REPO
    assert (api_server.BASE_DIR / "static" / "benchmark.html").is_file()
