#!/usr/bin/env python3
"""
玄机子 · 八字命理分析 — 桌面版
双击运行即可，无需手动启动服务、无需打开浏览器。
"""

import base64
import logging
import os
import re
import sys
import threading
import time

from config import API_PORT, LOG_FILE, LOG_LEVEL

logging.basicConfig(
    level=getattr(logging, LOG_LEVEL, logging.INFO),
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S',
    filename=LOG_FILE or None,
)
logger = logging.getLogger('desktop')


import user_data


def _get_base_path():
    """Get application root dir — dev mode uses the source dir."""
    return os.path.dirname(os.path.abspath(__file__))


if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
    # D05/D08：资源释放到用户目录（安装目录只读也可运行，升级不覆盖旧资源）
    try:
        BASE_PATH = user_data.bundle_resource_dir(sys._MEIPASS)
    except OSError as exc:  # R-62：窗口版没有控制台，失败必须说清路径与下一步
        user_data.report_startup_failure(
            '释放运行资源到用户目录', exc, detail=user_data.user_data_dir())
        raise SystemExit(1) from exc
    # 临时文件与 matplotlib 缓存都写用户目录，安装目录不落任何运行产物
    import tempfile
    _tmp = user_data.app_temp_dir()
    for _key in ('TMPDIR', 'TEMP', 'TMP'):
        os.environ[_key] = _tmp
    tempfile.tempdir = _tmp
    os.environ['MPLCONFIGDIR'] = user_data.mpl_config_dir()
else:
    BASE_PATH = _get_base_path()
os.chdir(BASE_PATH)
sys.path.insert(0, BASE_PATH)

import uvicorn
import webview

from api_server import app

HOST = "127.0.0.1"
PORT = API_PORT

_FILE_FILTERS = {
    ".pdf": ("PDF 报告 (*.pdf)", "所有文件 (*.*)"),
    ".db": ("数据库备份 (*.db)", "所有文件 (*.*)"),
    ".json": ("JSON 数据 (*.json)", "所有文件 (*.*)"),
    ".png": ("PNG 图片 (*.png)", "所有文件 (*.*)"),
}


def _sanitize_filename(filename: str, fallback: str = "xuanjizi_export.bin") -> str:
    raw = os.path.basename((filename or "").strip())
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", raw).strip(" .")
    return cleaned or fallback


class DesktopApi:
    """pywebview JS bridge for native file save & reveal in desktop mode."""

    def __init__(self) -> None:
        self._window = None
        self._saved_paths: set[str] = set()

    def _bind(self, window) -> None:
        self._window = window

    def save_file_base64(self, filename: str, b64_data: str) -> dict:
        if self._window is None:
            return {"saved": False, "error": "桌面窗口尚未就绪"}
        safe_name = _sanitize_filename(filename)
        ext = os.path.splitext(safe_name)[1].lower()
        file_types = _FILE_FILTERS.get(ext, ("所有文件 (*.*)",))
        dialog_type = getattr(getattr(webview, "FileDialog", None), "SAVE", 30)
        selected = self._window.create_file_dialog(
            dialog_type,
            save_filename=safe_name,
            file_types=file_types,
        )
        if not selected:
            return {"saved": False, "cancelled": True}
        target = selected[0] if isinstance(selected, (list, tuple)) else str(selected)
        if not target:
            return {"saved": False, "cancelled": True}
        raw = base64.b64decode(b64_data)
        parent = os.path.dirname(os.path.abspath(target))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(target, "wb") as fh:
            fh.write(raw)
        norm_path = os.path.abspath(target)
        self._saved_paths.add(norm_path)
        return {"saved": True, "path": norm_path, "bytes": len(raw)}

    def open_saved_file(self, path: str) -> dict:
        norm_path = os.path.abspath(path or "")
        if norm_path not in self._saved_paths or not os.path.isfile(norm_path):
            return {"opened": False, "error": "文件不存在或未在本次会话保存"}
        if hasattr(os, "startfile"):
            os.startfile(norm_path)  # noqa: S606
            return {"opened": True}
        return {"opened": False, "error": "当前系统不支持直接打开"}


def start_server():
    """Start FastAPI in a daemon thread."""
    uvicorn.run(app, host=HOST, port=PORT, log_level="warning")


def main():
    # 安装包/CI 验证用：只起本地服务，不打开窗口（P11 frozen 验收）
    if '--server-only' in sys.argv:
        start_server()
        return

    # Start server in background
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()

    # Wait for server to be ready
    url = f"http://{HOST}:{PORT}"
    server_ready = False
    for _ in range(30):
        try:
            import urllib.request
            urllib.request.urlopen(url + "/api/health", timeout=1)
            server_ready = True
            break
        except Exception:
            time.sleep(0.3)
    if not server_ready:
        logger.error(f"Server failed to start on {url} after 9 seconds")

    webview.settings["ALLOW_DOWNLOADS"] = True
    desktop_api = DesktopApi()

    # Create desktop window
    window = webview.create_window(
        title="玄机子 · 八字命理分析",
        url=url,
        width=1440,
        height=900,
        min_size=(1024, 680),
        text_select=True,
        confirm_close=True,
        js_api=desktop_api,
    )
    desktop_api._bind(window)
    icon_path = os.path.join(BASE_PATH, "static", "icons", "xuanjizi.ico")
    webview.start(debug=False, icon=icon_path if os.path.isfile(icon_path) else None)


if __name__ == "__main__":
    main()
