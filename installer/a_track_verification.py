"""r77 §6.6 Windows A 轨补齐：安装后 exe 绑定 / 重启读取复用 / 备份恢复 / 真实两版升级。

在真实 Windows 上运行（需要 r66 与 20261023 两份真实产品版本安装器），产出 JSON 结果供
验收台账登记。主验收轨语义：全部判定基于**安装后**的 exe 与用户数据，不引用仓库 dist
载荷哈希以外的东西；dist 载荷哈希仅作安装后 exe 的绑定对照。

用法::

    python installer/a_track_verification.py \
        --new-installer dist/installer/XuanJiZi-Setup-0.1.0-20261027r66-noreg.exe \
        --old-installer dist/installer/XuanJiZi-Setup-0.1.0-20261023-noreg-nocomp.exe \
        --dist-payload-sha 20296b297db45513d31958e80fa940fd82c2dd2e659cddc3b4d7b01ceb184f17 \
        --base .tmp/p11_a_track_r84 \
        --out .tmp/p11_a_track_r84/evidence/a-track.json

交付安全化（r81 §5③）：--base 必须是不存在的专用新目录（已存在且非本工具创建即拒
绝，绝不递归删除既有路径）；--out 必须落在 --base 内；一切清理动作仅限 base 内部。
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edge_scenarios as es  # noqa: E402
import rollback_scenario as rb  # noqa: E402

class SafetyError(RuntimeError):
    """r81 §5③ 交付安全化：拒绝一切越界写入/清理。"""


def _within(path: str, base: str) -> bool:
    path_abs = os.path.abspath(path)
    base_abs = os.path.abspath(base)
    return os.path.commonpath([path_abs, base_abs]) == base_abs


def _reject_reparse(path: str) -> None:
    """r85 §4：路径祖先链上任何已存在重解析点（junction/symlink）一律拒绝。
    os.path.realpath 会解析 junction/symlink；与 normcase 后的 abspath 不一致
    即说明链上存在重解析点（abspath/commonpath 不防重解析，r85 windows 复核）。"""
    p = os.path.abspath(path)
    while True:
        if os.path.lexists(p):
            real = os.path.realpath(p)
            if os.path.normcase(real) != os.path.normcase(os.path.abspath(p)):
                raise SafetyError(
                    f'路径链上存在重解析点（junction/symlink），拒绝: {p} -> {real}')
        parent = os.path.dirname(p)
        if parent == p:
            return
        p = parent


def validate_base(base_arg: str) -> str:
    """r85 §4：只验证不创建——路径必须不存在（marker 不构成放行依据）且祖先链
    无重解析点。任何已存在路径一律拒绝（绝不 rmtree 既有路径）。"""
    base = os.path.abspath(base_arg)
    if os.path.lexists(base):
        raise SafetyError(
            f'--base 已存在，拒绝使用（须指定一个不存在的专用新目录；marker 不构成'
            f'放行依据，r85 §4）: {base}')
    _reject_reparse(base)
    return base


def prepare_base(base_arg: str) -> str:
    """验证并创建专用 base：任何已存在路径一律拒绝（绝不 rmtree 既有路径）。"""
    base = validate_base(base_arg)
    os.makedirs(base)
    with open(os.path.join(base, '.a_track_base'), 'x', encoding='utf-8') as fh:
        fh.write('created by installer/a_track_verification.py\n')
    return base


def resolve_out(out_arg: str, base: str) -> str:
    """输出路径必须落在 base 之内（拒绝 .. 逃逸、外部路径与重解析点逃逸）。"""
    out_abs = os.path.abspath(out_arg)
    if not _within(out_abs, base):
        raise SafetyError(
            f'--out 必须位于 --base 专用目录内（交付安全化，r81 §5③）: {out_abs}')
    out_real = os.path.realpath(out_abs)
    base_real = os.path.realpath(os.path.abspath(base))
    if os.path.commonpath([os.path.normcase(out_real), os.path.normcase(base_real)]) \
            != os.path.normcase(base_real):
        raise SafetyError(
            f'--out 经重解析点逃逸出 --base，拒绝（r85 §4）: {out_abs} -> {out_real}')
    return out_abs


def validate_installer(path: str) -> dict:
    """r85 §4：安装器身份在任何副作用之前验证（存在性 + sha256）。"""
    p = os.path.abspath(path)
    if not os.path.isfile(p):
        raise SafetyError(f'安装器文件不存在，拒绝启动流程: {p}')
    return {'path': p, 'sha256': es.sha256_file(p)}


def validate_dist_payload_sha(value: str) -> str:
    v = str(value or '').strip().lower()
    if len(v) != 64 or any(c not in '0123456789abcdef' for c in v):
        raise SafetyError(f'--dist-payload-sha 必须是 64 位十六进制 sha256: {value!r}')
    return v


def stop_owned(proc) -> dict:
    """r85 §4：仅终止本次运行启动的进程树（kill_tree 按 PID /T /F），不做镜像名
    全局清扫；镜像名清扫（cleanup_app_processes）只允许在真实用户环境的人工步骤，
    不属于本验证器。"""
    import subprocess
    tree_killed = proc.poll() is None
    if tree_killed:
        es.kill_tree(proc.pid)
    try:
        code = proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        es.kill_tree(proc.pid)
        code = -9
    return {'exit_code': code, 'tree_killed': tree_killed}


def guarded_rmtree(path: str, base: str) -> None:
    """仅允许删除 base 内部路径；base 外任何目标抛 SafetyError。"""
    if not _within(path, base):
        raise SafetyError(f'清理目标越界（不在 --base 内），拒绝: {path}')
    if os.path.exists(path):
        shutil.rmtree(path)


APP_EXE = es.APP_EXE
DB_REL = rb.DB_REL
BIRTHS = rb.BIRTHS


def http_post_download(port: int, path: str, save_to: str) -> tuple[bool, dict]:
    """POST 二进制下载（备份），保存文件并返回 {sha256_header, file_sha256, bytes}。"""
    url = f'http://127.0.0.1:{port}{path}'
    try:
        with urllib.request.urlopen(urllib.request.Request(url, method='POST'),
                                    timeout=60) as resp:
            data = resp.read()
            header = resp.headers.get('X-Backup-Sha256')
    except Exception as exc:  # noqa: BLE001
        return False, {'error': repr(exc)}
    with open(save_to, 'wb') as fh:
        fh.write(data)
    return True, {'sha256_header': header, 'file_sha256': es.sha256_file(save_to),
                  'bytes': len(data)}


def http_post_multipart(port: int, path: str, field: str, filepath: str) -> tuple[bool, dict | None]:
    """multipart/form-data 上传（恢复）。手工构造，避免引入外部依赖。"""
    boundary = '----a-track-boundary-7f3a'
    with open(filepath, 'rb') as fh:
        content = fh.read()
    body = (
        f'--{boundary}\r\n'
        f'Content-Disposition: form-data; name="{field}"; '
        f'filename="{os.path.basename(filepath)}"\r\n'
        f'Content-Type: application/octet-stream\r\n\r\n'
    ).encode('utf-8') + content + f'\r\n--{boundary}--\r\n'.encode('utf-8')
    url = f'http://127.0.0.1:{port}{path}'
    req = urllib.request.Request(url, data=body, method='POST', headers={
        'Content-Type': f'multipart/form-data; boundary={boundary}'})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return resp.status == 200, json.loads(resp.read().decode('utf-8'))
    except Exception as exc:  # noqa: BLE001
        return False, {'error': repr(exc)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--new-installer', required=True, help='r66 新版安装器（noreg）')
    parser.add_argument('--old-installer', required=True, help='20261023 旧版真实产品安装器')
    parser.add_argument('--dist-payload-sha', required=True,
                        help='r66 dist 载荷 XuanJiZi.exe 的 sha256（安装后 exe 绑定对照）')
    parser.add_argument('--base', default='.tmp/p11_a_track')
    parser.add_argument('--out', required=True)
    args = parser.parse_args(argv)

    # ── 阶段 0（r85 §4）：全部校验在任何副作用之前 ────────────────────
    try:
        base_abs = validate_base(args.base)          # 不存在 + 祖先链无重解析点
        out_path = resolve_out(args.out, base_abs)   # base 内 + 重解析逃逸拒绝
        installer_new = validate_installer(args.new_installer)
        installer_old = validate_installer(args.old_installer)
        payload_sha = validate_dist_payload_sha(args.dist_payload_sha)
    except SafetyError as exc:
        print(f'CONFIG ERROR: {exc}')
        return 2

    # ── 阶段 1：副作用仅限经验证的新建专用 base ────────────────────────
    base = prepare_base(base_abs)
    install_dir = os.path.join(base, 'app')
    log_dir = os.path.join(base, 'logs')
    os.makedirs(log_dir, exist_ok=True)
    local_appdata = os.path.join(base, 'localappdata')
    backup_file = os.path.join(base, 'a-track-backup.db')
    new_exe = os.path.join(install_dir, APP_EXE)
    port = es.pick_free_port()
    out: dict = {
        'generated_at': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
        'port': port,
        'installer_new': installer_new,
        'installer_old': installer_old,
        'dist_payload_sha_expected': payload_sha,
        'process_scope': 'owned_tree_only',
        'process_scope_note': 'r85 §4: 仅管理本次运行启动的进程树；不做镜像名全局清扫',
    }
    checks: list[tuple[str, bool, dict]] = []

    # ── A4 前半：真实旧版安装 → 建用户数据 ─────────────────────────────
    out['old_install_rc'] = es.run_installer(
        installer_old['path'], install_dir,
        os.path.join(log_dir, 'install_old.log'))
    old_exe = os.path.join(install_dir, APP_EXE)
    out['old_installed_exe_sha'] = es.sha256_file(old_exe) if os.path.isfile(old_exe) else None
    proc = es.launch_app(install_dir, local_appdata, port)
    health_old = es.wait_health(port)
    out['old_health'] = health_old
    checks.append(('old_version_health_ok', health_old is not None, health_old or {}))
    chart1, err1 = rb.create_chart(port, rb.BIRTHS[0], set()) \
        if health_old else (None, {'error': 'no health'})
    out['chart1_created_under_old'] = chart1
    out['chart1_create_error'] = err1
    checks.append(('chart1_created_under_old_version', bool(chart1), {'chart_id': chart1}))
    out['old_app_stop'] = stop_owned(proc)

    # ── A4 后半：真实两版升级 → 旧数据保留可读 ────────────────────────
    out['new_upgrade_rc'] = es.run_installer(
        installer_new['path'], install_dir,
        os.path.join(log_dir, 'install_new.log'))
    out['new_installed_exe_sha'] = es.sha256_file(new_exe) if os.path.isfile(new_exe) else None
    out['installed_exe_sha_matches_dist_payload'] = (
        out['new_installed_exe_sha'] == args.dist_payload_sha)
    checks.append(('A1_installed_exe_sha_matches_dist_payload',
                   out['installed_exe_sha_matches_dist_payload'],
                   {'installed': out['new_installed_exe_sha'],
                    'expected': args.dist_payload_sha}))
    proc = es.launch_app(install_dir, local_appdata, port)
    health_new = es.wait_health(port)
    out['new_health'] = health_new
    checks.append(('new_version_health_ok', health_new is not None, health_new or {}))
    reads1 = bool(chart1) and rb.chart_read_ok(port, chart1)
    out['new_version_reads_chart1'] = reads1
    checks.append(('A4_old_data_readable_after_upgrade', reads1, {'chart_id': chart1}))
    chart2, err2 = rb.create_chart(port, rb.BIRTHS[1], {chart1}) \
        if health_new else (None, {'error': 'no health'})
    out['chart2_created_under_new'] = chart2
    out['chart2_create_error'] = err2
    checks.append(('chart2_created_distinct_under_new',
                   bool(chart2 and chart2 != chart1), {'chart_id': chart2}))
    out['resource_dirs_after_upgrade'] = rb.resource_dirs(local_appdata)

    # ── A3：备份下载 → 上传恢复 → 数据可读 ────────────────────────────
    ok_dl, dl_info = http_post_download(port, '/api/admin/backup/download', backup_file)
    out['backup_download'] = dl_info
    sha_ok = bool(dl_info.get('sha256_header')) and \
        dl_info.get('sha256_header') == dl_info.get('file_sha256')
    checks.append(('A3_backup_download_200_with_sha', ok_dl and sha_ok, dl_info))
    ok_rs, rs_info = http_post_multipart(port, '/api/admin/restore/upload', 'file', backup_file)
    out['restore_upload'] = rs_info
    checks.append(('A3_restore_upload_200', ok_rs, rs_info or {}))
    reads_after_restore = bool(chart1) and bool(chart2) and \
        rb.chart_read_ok(port, chart1) and rb.chart_read_ok(port, chart2)
    out['charts_readable_after_restore'] = reads_after_restore
    checks.append(('A3_charts_readable_after_restore', reads_after_restore,
                   {'chart1': chart1, 'chart2': chart2}))
    out['new_app_stop'] = stop_owned(proc)

    # ── A2：重启读取/复用（同一安装，不再安装动作）────────────────────
    proc = es.launch_app(install_dir, local_appdata, port)
    health_restart = es.wait_health(port)
    out['restart_health'] = health_restart
    checks.append(('A2_restart_health_ok', health_restart is not None, health_restart or {}))
    reads_after_restart = bool(chart1) and bool(chart2) and \
        rb.chart_read_ok(port, chart1) and rb.chart_read_ok(port, chart2)
    out['charts_readable_after_restart'] = reads_after_restart
    checks.append(('A2_charts_readable_after_restart', reads_after_restart,
                   {'chart1': chart1, 'chart2': chart2}))
    out['restart_app_stop'] = stop_owned(proc)

    # ── A5：卸载 → 安装目录清空、用户数据保留 ─────────────────────────
    user_db_path = rb.user_db(local_appdata)
    out['user_db_sha_before_uninstall'] = es.sha256_file(user_db_path) \
        if os.path.isfile(user_db_path) else None
    out['uninstall_rc'] = es.run_uninstaller(install_dir, os.path.join(log_dir, 'uninstall.log'))
    out['dir_removed_after_wait'] = es.wait_dir_removed(install_dir, timeout=60)
    out['install_dir_cleared'] = es.dir_cleared(install_dir)
    out['install_dir_remaining'] = es.list_files(install_dir) \
        if os.path.isdir(install_dir) else []
    checks.append(('A5_uninstall_rc0', out['uninstall_rc'] == 0, {'rc': out['uninstall_rc']}))
    checks.append(('A5_install_dir_cleared', out['install_dir_cleared'], {}))
    out['user_data_preserved'] = os.path.isfile(user_db_path)
    out['user_db_sha_after_uninstall'] = es.sha256_file(user_db_path) \
        if os.path.isfile(user_db_path) else None
    checks.append(('A5_user_data_preserved', out['user_data_preserved'], {
        'sha_before': out['user_db_sha_before_uninstall'],
        'sha_after': out['user_db_sha_after_uninstall']}))

    out['checks'] = [{'name': n, 'ok': bool(o), 'detail': d} for n, o, d in checks]
    out['all_pass'] = all(o for _, o, _ in checks)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)  # out 已在阶段 0 验证
    with open(out_path, 'x', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    for n, o, _d in checks:
        print(f'{"PASS" if o else "FAIL"} {n}')
    print(f'RESULT: {"PASS" if out["all_pass"] else "FAIL"}')
    print(f'evidence: {out_path}')
    return 0 if out['all_pass'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
