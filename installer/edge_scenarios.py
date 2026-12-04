"""P11 安装器边缘场景验证：中文/空格路径、升级中断、端口冲突、安装目录只读。

在真实 Windows 上运行（需要 Inno 安装器产物与 Windows API），产出 JSON 结果供
验收台账登记。仅验证「安装 + 启动 + 卸载」行为，不替代干净 Windows 与真实签名。

用法::

    python installer/edge_scenarios.py \
        --installer dist/installer/XuanJiZi-Setup-0.1.0-20261027d-noreg.exe \
        --old-installer dist/installer/XuanJiZi-Setup-0.1.0-20261023-noreg-nocomp.exe \
        --base .tmp/p11_edge \
        --out docs/acceptance/software-delivery/r13-2026-10-22/evidence/e83-edge-scenarios.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

APP_EXE = 'XuanJiZi.exe'
HEALTH_TIMEOUT = 60


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def list_files(root: str) -> list[str]:
    out: list[str] = []
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in filenames:
            out.append(os.path.relpath(os.path.join(dirpath, name), root))
    return sorted(out)


def run_installer(exe: str, target_dir: str, log_path: str, timeout: int = 900) -> int:
    args = [
        exe, '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/SP-',
        f'/DIR={target_dir}', f'/LOG={log_path}',
    ]
    proc = subprocess.run(args, capture_output=True, text=True, timeout=timeout,
                          encoding='utf-8', errors='replace')
    return proc.returncode


def run_uninstaller(target_dir: str, log_path: str, timeout: int = 300) -> int:
    unins = os.path.join(target_dir, 'unins000.exe')
    if not os.path.isfile(unins):
        return -1
    proc = subprocess.run([unins, '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART',
                           f'/LOG={log_path}'], capture_output=True, text=True,
                          timeout=timeout, encoding='utf-8', errors='replace')
    return proc.returncode


def kill_tree(pid: int) -> None:
    subprocess.run(['taskkill', '/T', '/F', '/PID', str(pid)],
                   capture_output=True, text=True)


def wait_health(port: int, timeout: int = HEALTH_TIMEOUT) -> dict | None:
    url = f'http://127.0.0.1:{port}/api/health'
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return json.loads(resp.read().decode('utf-8'))
        except Exception:
            time.sleep(0.5)
    return None


def launch_app(app_dir: str, local_appdata: str, port: int) -> subprocess.Popen:
    env = dict(os.environ)
    env['LOCALAPPDATA'] = local_appdata
    env.pop('BAZI_DB_PATH', None)
    env['BAZI_API_PORT'] = str(port)
    return subprocess.Popen([os.path.join(app_dir, APP_EXE), '--server-only'], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, encoding='utf-8', errors='replace')


def app_pids() -> list[int]:
    out = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq ' + APP_EXE, '/FO', 'CSV', '/NH'],
                         capture_output=True, text=True, encoding='utf-8', errors='replace')
    pids: list[int] = []
    for line in out.stdout.splitlines():
        parts = [p.strip('"') for p in line.split('","')]
        if len(parts) >= 2 and parts[1].isdigit():
            pids.append(int(parts[1]))
    return pids


def cleanup_app_processes() -> list[int]:
    """清掉本 harness 启动后残留的应用进程（PyInstaller 启动器终止后子进程仍存活）。"""
    killed: list[int] = []
    for pid in app_pids():
        kill_tree(pid)
        killed.append(pid)
    if killed:
        time.sleep(1)
    return killed


def stop_app(proc: subprocess.Popen) -> dict:
    """终止应用：按进程树杀，避免启动器被杀后真正的 server 子进程继续占端口。"""
    tree_killed = proc.poll() is None
    if tree_killed:
        kill_tree(proc.pid)
    try:
        code = proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        kill_tree(proc.pid)
        code = -9
    leftovers = cleanup_app_processes()
    return {'exit_code': code, 'tree_killed': tree_killed, 'leftovers_killed': leftovers}


def occupy_port(port: int) -> socket.socket:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(('127.0.0.1', port))
    sock.listen(1)
    return sock


def pick_free_port() -> int:
    """选本机可绑定的空闲端口；本会话 8000 落在保留区间，必须动态取端口。"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(('127.0.0.1', 0))
    port = sock.getsockname()[1]
    sock.close()
    return port


def set_readonly(root: str, readonly: bool) -> None:
    flag = '+' if readonly else '-'
    subprocess.run(['attrib', f'{flag}R', '/S', '/D', root], capture_output=True, text=True)


def wait_dir_removed(path: str, timeout: int = 60) -> bool:
    """Inno 卸载器退出码先返回、自身进程随后才删除目录；等目录真正消失再判定。"""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if not os.path.isdir(path):
            return True
        time.sleep(1)
    return False


def inno_temp_leftover(name: str) -> bool:
    """Inno 卸载器自拷贝的临时文件（is-*.tmp），出现在目录删除竞态里，非产品文件。"""
    base = os.path.basename(name)
    return base.startswith('is-') and base.endswith('.tmp')


def dir_cleared(path: str) -> bool:
    """安装目录已删除，或只剩 Inno 卸载器自拷贝临时文件。"""
    if not os.path.isdir(path):
        return True
    return all(inno_temp_leftover(name) for name in list_files(path))


def scenario_path(scenario_dir: str) -> dict:
    install_dir = os.path.join(scenario_dir, '安装 目录', '玄机 子')
    log_dir = os.path.join(scenario_dir, 'logs')
    os.makedirs(log_dir, exist_ok=True)
    return {'install_dir': install_dir, 'log_dir': log_dir,
            'local_appdata': os.path.join(scenario_dir, 'localappdata')}


def install_and_run(installer: str, paths: dict, port: int) -> dict:
    result: dict = {'port': port}
    result['install_rc'] = run_installer(
        installer, paths['install_dir'], os.path.join(paths['log_dir'], 'install.log'))
    app_exe = os.path.join(paths['install_dir'], APP_EXE)
    result['app_exe_sha'] = sha256_file(app_exe) if os.path.isfile(app_exe) else None
    files = list_files(paths['install_dir']) if os.path.isdir(paths['install_dir']) else []
    result['file_count'] = len(files)
    result['files_before_run'] = files
    result['stray_tmp_dirs'] = [d for d in os.listdir(paths['install_dir'])
                                if d.startswith('tmp')] \
        if os.path.isdir(paths['install_dir']) else []
    proc = launch_app(paths['install_dir'], paths['local_appdata'], port)
    result['health'] = wait_health(port)
    result['app_stop'] = stop_app(proc)
    user_dir = os.path.join(paths['local_appdata'], 'XuanJiZi')
    result['user_data'] = sorted(os.listdir(user_dir)) if os.path.isdir(user_dir) else []
    result['install_dir_new_files_after_run'] = sorted(
        set(list_files(paths['install_dir'])) - set(files)) \
        if os.path.isdir(paths['install_dir']) else []
    return result


def scenario_a(installer: str, scenario_dir: str, port: int) -> dict:
    paths = scenario_path(scenario_dir)
    out = install_and_run(installer, paths, port)
    out['uninstall_rc'] = run_uninstaller(
        paths['install_dir'], os.path.join(paths['log_dir'], 'uninstall.log'))
    wait_dir_removed(paths['install_dir'])
    out['install_dir_remaining'] = list_files(paths['install_dir']) \
        if os.path.isdir(paths['install_dir']) else []
    out['install_dir_cleared'] = dir_cleared(paths['install_dir'])
    out['user_data_after_uninstall'] = sorted(
        os.listdir(os.path.join(paths['local_appdata'], 'XuanJiZi'))) \
        if os.path.isdir(os.path.join(paths['local_appdata'], 'XuanJiZi')) else []
    out['install_dir'] = paths['install_dir']
    return out


def scenario_b(installer: str, old_installer: str, scenario_dir: str, port: int) -> dict:
    paths = scenario_path(scenario_dir)
    out: dict = {'port': port, 'old_install_rc': run_installer(
        old_installer, paths['install_dir'], os.path.join(paths['log_dir'], 'install_old.log'))}
    app_exe = os.path.join(paths['install_dir'], APP_EXE)
    out['old_exe_sha'] = sha256_file(app_exe) if os.path.isfile(app_exe) else None
    proc = launch_app(paths['install_dir'], paths['local_appdata'], port)
    out['old_health'] = wait_health(port)
    out['old_app_stop'] = stop_app(proc)
    user_dir = os.path.join(paths['local_appdata'], 'XuanJiZi')
    os.makedirs(user_dir, exist_ok=True)
    marker = os.path.join(user_dir, 'upgrade_marker.txt')
    with open(marker, 'w', encoding='utf-8') as fh:
        fh.write('user-data-marker\n')
    setup = subprocess.Popen(
        [installer, '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/SP-',
         f'/DIR={paths["install_dir"]}', f'/LOG={os.path.join(paths["log_dir"], "install_interrupted.log")}'],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(5)
    kill_tree(setup.pid)
    try:
        setup.wait(timeout=20)
    except subprocess.TimeoutExpired:
        pass
    out['interrupted_rc'] = setup.returncode
    out['interrupted_exe_sha'] = sha256_file(app_exe) if os.path.isfile(app_exe) else None
    out['interrupted_files'] = list_files(paths['install_dir']) if os.path.isdir(paths['install_dir']) else []
    out['interrupt_keeps_app'] = os.path.isfile(app_exe)
    proc = launch_app(paths['install_dir'], paths['local_appdata'], port)
    out['interrupted_health'] = wait_health(port)
    out['interrupted_app_stop'] = stop_app(proc)
    out['upgrade_rc'] = run_installer(
        installer, paths['install_dir'], os.path.join(paths['log_dir'], 'install_final.log'))
    out['final_exe_sha'] = sha256_file(app_exe) if os.path.isfile(app_exe) else None
    proc = launch_app(paths['install_dir'], paths['local_appdata'], port)
    out['final_health'] = wait_health(port)
    out['final_app_stop'] = stop_app(proc)
    out['user_data_after_upgrade'] = sorted(
        os.listdir(user_dir)) if os.path.isdir(user_dir) else []
    out['marker_preserved'] = os.path.isfile(marker)
    out['uninstall_rc'] = run_uninstaller(
        paths['install_dir'], os.path.join(paths['log_dir'], 'uninstall.log'))
    wait_dir_removed(paths['install_dir'])
    out['install_dir_remaining'] = list_files(paths['install_dir']) \
        if os.path.isdir(paths['install_dir']) else []
    out['install_dir_cleared'] = dir_cleared(paths['install_dir'])
    out['user_data_after_uninstall'] = sorted(
        os.listdir(user_dir)) if os.path.isdir(user_dir) else []
    return out


def scenario_c(installer: str, scenario_dir: str) -> dict:
    paths = scenario_path(scenario_dir)
    port = pick_free_port()
    out: dict = {'port': port, 'install_rc': run_installer(
        installer, paths['install_dir'], os.path.join(paths['log_dir'], 'install.log'))}
    sock = occupy_port(port)
    try:
        proc = launch_app(paths['install_dir'], paths['local_appdata'], port)
        try:
            out['conflict_exit'] = proc.wait(timeout=40)
            out['conflict_output'] = (proc.stdout.read() if proc.stdout else '')[-2000:]
        except subprocess.TimeoutExpired:
            kill_tree(proc.pid)
            out['conflict_exit'] = 'timeout'
            out['conflict_output'] = ''
    finally:
        sock.close()
    out['leftovers_before_release'] = cleanup_app_processes()
    proc = launch_app(paths['install_dir'], paths['local_appdata'], port)
    out['health_after_release'] = wait_health(port)
    out['app_stop'] = stop_app(proc)
    out['uninstall_rc'] = run_uninstaller(
        paths['install_dir'], os.path.join(paths['log_dir'], 'uninstall.log'))
    return out


def scenario_d(installer: str, scenario_dir: str, port: int) -> dict:
    paths = scenario_path(scenario_dir)
    out: dict = {'port': port, 'install_rc': run_installer(
        installer, paths['install_dir'], os.path.join(paths['log_dir'], 'install.log'))}
    before = list_files(paths['install_dir'])
    set_readonly(paths['install_dir'], True)
    try:
        proc = launch_app(paths['install_dir'], paths['local_appdata'], port)
        out['health_readonly'] = wait_health(port)
        out['app_stop'] = stop_app(proc)
    finally:
        set_readonly(paths['install_dir'], False)
    after = list_files(paths['install_dir'])
    out['install_dir_new_files'] = sorted(set(after) - set(before))
    out['uninstall_rc'] = run_uninstaller(
        paths['install_dir'], os.path.join(paths['log_dir'], 'uninstall.log'))
    wait_dir_removed(paths['install_dir'])
    out['install_dir_remaining'] = list_files(paths['install_dir']) \
        if os.path.isdir(paths['install_dir']) else []
    out['install_dir_cleared'] = dir_cleared(paths['install_dir'])
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--installer', required=True)
    parser.add_argument('--old-installer', default=None)
    parser.add_argument('--base', default='.tmp/p11_edge')
    parser.add_argument('--out', required=True)
    args = parser.parse_args()

    pre_cleanup = cleanup_app_processes()
    base = os.path.abspath(args.base)
    shutil.rmtree(base, ignore_errors=True)
    os.makedirs(base, exist_ok=True)
    installer = os.path.abspath(args.installer)
    old = os.path.abspath(args.old_installer) if args.old_installer else None

    results: dict = {
        'generated_at': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
        'installer': {'path': args.installer, 'sha256': sha256_file(installer)},
        'old_installer': {'path': args.old_installer, 'sha256': sha256_file(old)} if old else None,
        'scenarios': {},
        'pre_run_leftovers_killed': pre_cleanup,
    }
    results['scenarios']['A_chinese_space_path'] = scenario_a(
        installer, os.path.join(base, 'A'), pick_free_port())
    if old:
        results['scenarios']['B_upgrade_interrupted'] = scenario_b(
            installer, old, os.path.join(base, 'B'), pick_free_port())
    results['scenarios']['C_port_conflict'] = scenario_c(
        installer, os.path.join(base, 'C'))
    results['scenarios']['D_install_dir_readonly'] = scenario_d(
        installer, os.path.join(base, 'D'), pick_free_port())

    checks = {
        'A_install_rc0': results['scenarios']['A_chinese_space_path'].get('install_rc') == 0,
        'A_health_ok': bool(results['scenarios']['A_chinese_space_path'].get('health')),
        'A_uninstall_rc0': results['scenarios']['A_chinese_space_path'].get('uninstall_rc') == 0,
        'A_dir_cleared': bool(results['scenarios']['A_chinese_space_path'].get('install_dir_cleared')),
        'A_no_install_dir_writes': results['scenarios']['A_chinese_space_path'].get('install_dir_new_files_after_run') == [],
        'C_conflict_exits': isinstance(results['scenarios']['C_port_conflict'].get('conflict_exit'), int),
        'C_recovers': bool(results['scenarios']['C_port_conflict'].get('health_after_release')),
        'D_readonly_health_ok': bool(results['scenarios']['D_install_dir_readonly'].get('health_readonly')),
        'D_dir_cleared': bool(results['scenarios']['D_install_dir_readonly'].get('install_dir_cleared')),
        'D_no_install_dir_writes': results['scenarios']['D_install_dir_readonly'].get('install_dir_new_files') == [],
    }
    if old:
        b = results['scenarios']['B_upgrade_interrupted']
        checks.update({
            'B_old_health_ok': bool(b.get('old_health')),
            'B_interrupt_keeps_app': bool(b.get('interrupt_keeps_app')),
            'B_final_health_ok': bool(b.get('final_health')),
            'B_marker_preserved': bool(b.get('marker_preserved')),
            'B_uninstall_rc0': b.get('uninstall_rc') == 0,
            'B_dir_cleared': bool(b.get('install_dir_cleared')),
        })
    results['checks'] = checks
    results['ok'] = all(checks.values())

    out_path = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, 'x', encoding='utf-8') as fh:
        json.dump(results, fh, ensure_ascii=False, indent=2)
    print(json.dumps(checks, ensure_ascii=False, indent=1))
    print('RESULT:', 'PASS' if results['ok'] else 'FAIL')
    return 0 if results['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
