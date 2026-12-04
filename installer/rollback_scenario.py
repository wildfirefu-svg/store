"""P11 升级回滚场景：v1 建库 → v2 升级 → 回退 v1 exe 读旧库/旧资源（R-P11-3）。

在真实 Windows 上运行（需要 v1/v2 两份 Inno 安装器产物），产出 JSON 结果供验收台账
登记。只验证本机会话内的回滚路径，不替代干净 Windows（R-P11-1）与签名验证。

用法::

    python installer/rollback_scenario.py \
        --installer dist/installer/XuanJiZi-Setup-0.1.0-20261027d-noreg.exe \
        --old-installer dist/installer/XuanJiZi-Setup-0.1.0-20261023-noreg-nocomp.exe \
        --base .tmp/p11_rollback \
        --out docs/acceptance/software-delivery/r13-2026-10-22/evidence/e85-rollback-scenario.json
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

APP_EXE = es.APP_EXE
DB_REL = os.path.join('XuanJiZi', 'bazi_data.db')

BIRTHS = [
    {'year': 1990, 'month': 5, 'day': 15, 'hour': 10, 'minute': 30,
     'gender': 'male', 'location': 'Beijing'},
    {'year': 1985, 'month': 11, 'day': 3, 'hour': 20, 'minute': 45,
     'gender': 'female', 'location': 'Shanghai'},
]


def http_json(method: str, port: int, path: str, payload: dict | None = None,
              timeout: int = 30) -> dict | None:
    url = f'http://127.0.0.1:{port}{path}'
    data = json.dumps(payload).encode('utf-8') if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode('utf-8'))
    except Exception:
        return None


def chart_ids(port: int) -> list[str]:
    rows = http_json('GET', port, '/api/charts') or []
    ids = []
    for row in rows:
        cid = row.get('chart_id') or row.get('id')
        if cid:
            ids.append(str(cid))
    return sorted(ids)


def chart_read_ok(port: int, chart_id: str) -> bool:
    data = http_json('GET', port, f'/api/charts/{chart_id}/data')
    return isinstance(data, dict) and len(data) > 0


def resource_dirs(local_appdata: str) -> list[str]:
    root = os.path.join(local_appdata, 'XuanJiZi', 'resources')
    return sorted(os.listdir(root)) if os.path.isdir(root) else []


def user_db(local_appdata: str) -> str:
    return os.path.join(local_appdata, DB_REL)


def create_chart(port: int, birth: dict, known_ids: set[str]) -> tuple[str | None, dict | None]:
    """建盘并返回 (新 chart_id, 失败详情)。新 id = 建盘后列表与已知集合的差分。"""
    resp = http_json('POST', port, '/api/chart', birth)
    if resp is None:
        return None, {'error': 'POST /api/chart failed or non-JSON'}
    new_ids = set(chart_ids(port)) - known_ids
    if not new_ids:
        return None, {'error': 'no new chart_id after POST', 'known_ids': sorted(known_ids)}
    return sorted(new_ids)[0], None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--installer', required=True, help='v2 新版安装器')
    parser.add_argument('--old-installer', required=True, help='v1 旧版安装器')
    parser.add_argument('--base', default='.tmp/p11_rollback')
    parser.add_argument('--out', required=True)
    args = parser.parse_args()

    pre_cleanup = es.cleanup_app_processes()
    base = os.path.abspath(args.base)
    shutil.rmtree(base, ignore_errors=True)
    os.makedirs(base, exist_ok=True)
    install_dir = os.path.join(base, 'app')
    log_dir = os.path.join(base, 'logs')
    os.makedirs(log_dir, exist_ok=True)
    local_appdata = os.path.join(base, 'localappdata')
    v1_snapshot = os.path.join(base, 'v1_snapshot')
    v2 = os.path.abspath(args.installer)
    v1 = os.path.abspath(args.old_installer)
    port = es.pick_free_port()
    out: dict = {
        'generated_at': time.strftime('%Y-%m-%dT%H:%M:%S%z'),
        'port': port,
        'installer_v2': {'path': args.installer, 'sha256': es.sha256_file(v2)},
        'installer_v1': {'path': args.old_installer, 'sha256': es.sha256_file(v1)},
        'pre_run_leftovers_killed': pre_cleanup,
    }

    # 1) 安装 v1 并建用户数据
    out['v1_install_rc'] = es.run_installer(
        v1, install_dir, os.path.join(log_dir, 'install_v1.log'))
    v1_exe = os.path.join(install_dir, APP_EXE)
    out['v1_exe_sha'] = es.sha256_file(v1_exe) if os.path.isfile(v1_exe) else None
    proc = es.launch_app(install_dir, local_appdata, port)
    out['v1_health'] = es.wait_health(port)
    chart1, chart1_err = create_chart(port, BIRTHS[0], set()) if out['v1_health'] else (None, None)
    out['chart1_created_under_v1'] = chart1
    out['chart1_create_error'] = chart1_err
    out['v1_reads_chart1'] = bool(chart1) and chart_read_ok(port, chart1)
    out['v1_app_stop'] = es.stop_app(proc)
    out['resource_dirs_after_v1'] = resource_dirs(local_appdata)

    # 2) 快照 v1 安装目录（回滚载荷）
    shutil.copytree(install_dir, v1_snapshot)
    out['v1_snapshot_files'] = len(es.list_files(v1_snapshot))

    # 3) 升级 v2 并验证新版本可读 v1 数据、再建一条新数据
    out['v2_upgrade_rc'] = es.run_installer(
        v2, install_dir, os.path.join(log_dir, 'install_v2.log'))
    v2_exe = os.path.join(install_dir, APP_EXE)
    out['v2_exe_sha'] = es.sha256_file(v2_exe) if os.path.isfile(v2_exe) else None
    proc = es.launch_app(install_dir, local_appdata, port)
    out['v2_health'] = es.wait_health(port)
    out['v2_reads_chart1'] = bool(chart1) and chart_read_ok(port, chart1)
    db_before_chart2 = user_db(local_appdata)
    out['db_sha_before_chart2'] = es.sha256_file(db_before_chart2) \
        if os.path.isfile(db_before_chart2) else None
    chart2, chart2_err = create_chart(port, BIRTHS[1], {chart1}) \
        if out['v2_health'] else (None, None)
    out['chart2_created_under_v2'] = chart2
    out['chart2_create_error'] = chart2_err
    out['chart2_distinct_from_chart1'] = bool(chart2 and chart2 != chart1)
    out['v2_reads_chart2'] = bool(chart2) and chart_read_ok(port, chart2)
    out['v2_app_stop'] = es.stop_app(proc)
    out['resource_dirs_after_v2'] = resource_dirs(local_appdata)
    db = user_db(local_appdata)
    out['db_sha_after_v2'] = es.sha256_file(db) if os.path.isfile(db) else None

    # 4) 回退：以 v1 快照整体替换安装目录后启动旧 exe
    shutil.rmtree(install_dir, ignore_errors=True)
    shutil.copytree(v1_snapshot, install_dir)
    out['rollback_exe_sha'] = es.sha256_file(v1_exe) if os.path.isfile(v1_exe) else None
    proc = es.launch_app(install_dir, local_appdata, port)
    out['rollback_health'] = es.wait_health(port)
    out['v1_reads_chart1_after_rollback'] = bool(chart1) and chart_read_ok(port, chart1)
    out['v1_reads_chart2_after_rollback'] = bool(chart2) and chart_read_ok(port, chart2)
    out['rollback_app_stop'] = es.stop_app(proc)
    out['resource_dirs_after_rollback'] = resource_dirs(local_appdata)
    out['db_sha_after_rollback'] = es.sha256_file(db) if os.path.isfile(db) else None

    # 5) 卸载（v1 卸载器）并验证用户库保留
    out['uninstall_rc'] = es.run_uninstaller(
        install_dir, os.path.join(log_dir, 'uninstall.log'))
    es.wait_dir_removed(install_dir)
    out['install_dir_remaining'] = es.list_files(install_dir) \
        if os.path.isdir(install_dir) else []
    out['install_dir_cleared'] = es.dir_cleared(install_dir)
    out['db_preserved_after_uninstall'] = os.path.isfile(db)
    out['db_sha_after_uninstall'] = es.sha256_file(db) \
        if os.path.isfile(db) else None

    checks = {
        'E_v1_install_rc0': out.get('v1_install_rc') == 0,
        'E_v1_health_ok': bool(out.get('v1_health')),
        'E_v1_chart_created_and_read': bool(out.get('v1_reads_chart1')),
        'E_upgrade_rc0': out.get('v2_upgrade_rc') == 0,
        'E_v2_exe_differs': out.get('v2_exe_sha') not in (None, out.get('v1_exe_sha')),
        'E_v2_health_ok': bool(out.get('v2_health')),
        'E_v2_reads_v1_chart': bool(out.get('v2_reads_chart1')),
        'E_v2_second_chart_ok': bool(out.get('chart2_distinct_from_chart1')
                                     and out.get('v2_reads_chart2')),
        'E_v1_resource_dir_retained': all(
            d in (out.get('resource_dirs_after_v2') or [])
            for d in (out.get('resource_dirs_after_v1') or [])),
        'E_rollback_exe_sha_restored':
            out.get('rollback_exe_sha') == out.get('v1_exe_sha'),
        'E_v1_health_ok_after_rollback': bool(out.get('rollback_health')),
        'E_v1_reads_both_charts_after_rollback': bool(
            out.get('v1_reads_chart1_after_rollback')
            and out.get('v1_reads_chart2_after_rollback')),
        'E_db_sha_unchanged_by_rollback':
            out.get('db_sha_after_rollback') == out.get('db_sha_after_v2'),
        'E_uninstall_rc0': out.get('uninstall_rc') == 0,
        'E_dir_cleared': bool(out.get('install_dir_cleared')),
        'E_user_db_preserved': bool(out.get('db_preserved_after_uninstall'))
        and out.get('db_sha_after_uninstall') == out.get('db_sha_after_v2'),
    }
    out['checks'] = checks
    out['ok'] = all(checks.values())

    out_path = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, 'x', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print(json.dumps(checks, ensure_ascii=False, indent=1))
    print('RESULT:', 'PASS' if out['ok'] else 'FAIL')
    return 0 if out['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
