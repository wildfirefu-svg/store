"""D05/D08 用户数据目录：用户库、打包资源释放与旧库迁移。

Windows 使用 ``%LOCALAPPDATA%\\XuanJiZi``；其他平台回落到 ``~/.local/share/XuanJiZi``。
显式 ``BAZI_DB_PATH`` 始终优先（见 ``data_store``），本模块只提供默认值。
"""
from __future__ import annotations

import os
import shutil
import sqlite3
import sys
import tempfile
import time

APP_DIR_NAME = 'XuanJiZi'
RESOURCE_SUBDIRS = ('templates', 'static', 'knowledge-base', 'prompts')


def user_data_dir() -> str:
    """用户数据根目录（库、备份、释放的打包资源都在这里）。"""
    if os.name == 'nt':
        base = os.environ.get('LOCALAPPDATA') or os.path.join(
            os.path.expanduser('~'), 'AppData', 'Local')
    else:
        base = os.environ.get('XDG_DATA_HOME') or os.path.join(
            os.path.expanduser('~'), '.local', 'share')
    return os.path.join(base, APP_DIR_NAME)


def default_db_path() -> str:
    """用户库默认位置；非 Windows 保持源码目录（本地开发/CI 兼容）。"""
    if os.name == 'nt':
        return os.path.join(user_data_dir(), 'bazi_data.db')
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bazi_data.db')


def app_temp_dir() -> str:
    """应用临时目录（PDF/matplotlib 等写这里，绝不写安装目录）。"""
    path = os.path.join(user_data_dir(), 'tmp')
    os.makedirs(path, exist_ok=True)
    return path


def mpl_config_dir() -> str:
    """matplotlib 字体缓存目录（避免在安装目录生成随机 tmp 目录）。"""
    path = os.path.join(user_data_dir(), 'mpl-cache')
    os.makedirs(path, exist_ok=True)
    return path


def _startup_log_candidates() -> list[str]:
    """启动失败时还能写日志的地方：用户目录、临时目录、程序数据目录、当前目录。"""
    candidates = []
    for key in ('LOCALAPPDATA', 'APPDATA', 'USERPROFILE'):
        value = os.environ.get(key)
        if value:
            candidates.append(os.path.join(value, 'XuanJiZi', 'logs'))
    candidates.append(os.path.join(tempfile.gettempdir(), 'XuanJiZi'))
    candidates.append(os.path.join(os.getcwd(), '.xuanjizi'))
    seen = []
    for path in candidates:
        if path not in seen:
            seen.append(path)
    return seen


def report_startup_failure(context: str, exc: BaseException,
                           detail: str | None = None,
                           show_dialog: bool = True) -> str | None:
    """把启动失败写成用户能看懂的一句话，并尽力留一份日志。

    R-62：窗口版 exe 没有控制台，异常不能只抛进 stderr。
    返回日志路径（写不进去时返回 None）；无论是否写成功都会抛出 SystemExit(1) 之前先打印。
    """
    reason = f'{type(exc).__name__}: {exc}'
    lines = [
        '玄机子启动失败',
        f'时间: {time.strftime("%Y-%m-%d %H:%M:%S")}',
        f'阶段: {context}',
        f'原因: {reason}',
    ]
    if detail:
        lines.append(f'位置: {detail}')
    lines.append('建议: 确认该目录可写（杀毒软件是否拦截）、以当前用户身份重试，或换一个用户账户。')
    message = '\n'.join(lines)

    log_path = None
    for directory in _startup_log_candidates():
        try:
            os.makedirs(directory, exist_ok=True)
            candidate = os.path.join(directory, 'startup-error.log')
            with open(candidate, 'a', encoding='utf-8') as fh:
                fh.write(message + '\n\n')
            log_path = candidate
            break
        except OSError:
            continue

    text = message if log_path is None else f'{message}\n日志: {log_path}'
    print(text, file=sys.stderr)
    if show_dialog:
        _show_startup_dialog(text)
    return log_path


def _show_startup_dialog(text: str) -> None:
    """Windows 上弹一个最小对话框；失败就静默（不能因为提示本身再崩一次）。"""
    if os.name != 'nt':
        return
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, text, '玄机子启动失败', 0x10)
    except Exception:  # noqa: BLE001 - 提示失败不能掩盖原始错误
        pass


def bundle_resource_dir(meipass: str, exe_path: str | None = None,
                        root: str | None = None) -> str:
    """把打包资源释放到用户目录，按 exe 身份分目录；安装目录只读也可运行。

    只有 ``.complete`` 标记存在才算完整释放：中断留下的半成品目录会被清理重建，
    升级到新 exe 时使用新目录、不覆盖旧版本资源（可回滚）。
    """
    exe = exe_path or sys.executable
    st = os.stat(exe)
    bundle_key = f'{st.st_size}-{int(st.st_mtime)}'
    base = root or user_data_dir()
    target = os.path.join(base, 'resources', bundle_key)
    marker = os.path.join(target, '.complete')
    if os.path.isfile(marker):
        return target
    shutil.rmtree(target, ignore_errors=True)
    os.makedirs(target, exist_ok=True)
    for subdir in RESOURCE_SUBDIRS:
        src = os.path.join(meipass, subdir)
        dst = os.path.join(target, subdir)
        if os.path.isdir(src) and not os.path.isdir(dst):
            shutil.copytree(src, dst)
    with open(marker, 'w', encoding='utf-8') as fh:
        fh.write(bundle_key)
    return target


def migrate_legacy_db(legacy_path: str, target_path: str) -> str | None:
    """一致性迁移旧库到用户库：源不存在/目标已存在/同一路径时不动任何文件。"""
    if not legacy_path or not target_path:
        return None
    if os.path.abspath(legacy_path) == os.path.abspath(target_path):
        return None
    if not os.path.isfile(legacy_path) or os.path.exists(target_path):
        return None
    parent = os.path.dirname(os.path.abspath(target_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    src = sqlite3.connect(legacy_path, timeout=30.0)
    try:
        dst = sqlite3.connect(target_path, timeout=30.0)
        try:
            src.backup(dst)
        finally:
            dst.close()
    finally:
        src.close()
    return target_path
