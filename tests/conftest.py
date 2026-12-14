"""全局测试数据目录隔离夹具（R-96）。

在任何测试模块导入 `user_data` / `data_store` / `api_server` 之前，将进程级
`LOCALAPPDATA` 与 `BAZI_DB_PATH` 重定向到会话专属临时目录，杜绝测试读写本机真实
`%LOCALAPPDATA%\\XuanJiZi\\bazi_data.db`。
"""
from __future__ import annotations

import atexit
import os
import pathlib
import shutil
import sys
import tempfile

# 记录进入 pytest 前的真实用户目录，供隔离回归断言核对
_ORIG_LOCALAPPDATA = os.environ.get("LOCALAPPDATA", "")
os.environ.setdefault("_XJZ_REAL_LOCALAPPDATA", _ORIG_LOCALAPPDATA)

_SESSION_DATA_ROOT = tempfile.mkdtemp(prefix="xjz_pytest_appdata_")
_SESSION_DB_PATH = os.path.join(_SESSION_DATA_ROOT, "XuanJiZi", "bazi_data.db")
os.makedirs(os.path.dirname(_SESSION_DB_PATH), exist_ok=True)

# Playwright 浏览器仍指向真实用户目录（重定向 LOCALAPPDATA 会让 E2E 找不到浏览器）
if _ORIG_LOCALAPPDATA:
    os.environ.setdefault(
        "PLAYWRIGHT_BROWSERS_PATH", os.path.join(_ORIG_LOCALAPPDATA, "ms-playwright")
    )

os.environ["LOCALAPPDATA"] = _SESSION_DATA_ROOT
os.environ["BAZI_DB_PATH"] = _SESSION_DB_PATH


def _cleanup_session_data_root() -> None:
    shutil.rmtree(_SESSION_DATA_ROOT, ignore_errors=True)


atexit.register(_cleanup_session_data_root)


def ensure_isolated_data_store(db_path: str | None = None) -> str:
    """强制将已导入或即将导入的 `data_store` 绑定到临时数据库路径。"""
    target = db_path or _SESSION_DB_PATH
    os.makedirs(os.path.dirname(os.path.abspath(target)), exist_ok=True)
    os.environ["BAZI_DB_PATH"] = target
    ds = sys.modules.get("data_store")
    if ds is not None and getattr(ds, "DB_PATH", None) != target:
        ds.DB_PATH = target
        ds.init_db()
    return target


def real_user_db_path() -> pathlib.Path | None:
    """返回本机真实用户库路径（若无原始 LOCALAPPDATA 则返回 None）。"""
    real_base = os.environ.get("_XJZ_REAL_LOCALAPPDATA", "").strip()
    if not real_base:
        return None
    return pathlib.Path(real_base) / "XuanJiZi" / "bazi_data.db"
