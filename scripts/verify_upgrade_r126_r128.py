#!/usr/bin/env python3
"""r126 → r128 覆盖升级验证（隔离目录、模拟用户配置、零外呼）。

验证的是**升级路径**本身：在隔离安装目录里先装已发布的 r126 noreg 安装器，用真实程序在
模拟的用户配置目录（`LOCALAPPDATA`）里落一份用户库与一条命盘，再用候选 r128 noreg 安装器
覆盖安装到**同一目录**，然后确认：主程序身份换成候选、旧用户库仍能读出那条命盘、
没有产生第二份库、安装目录里新载荷的模块齐备。

不测签名、不测干净 Windows、不写卸载键（noreg 变体）、不发布、不改已发布身份。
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
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

INSTALL_FLAGS = ['/VERYSILENT', '/SUPPRESSMSGBOXES', '/NOICONS', '/NORESTART']
SEED_CHART = {'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male'}
CANDIDATE_SHA256 = '387544ca16e9c2210e2805ff8a7e629b5045de1979af4cd5984af7c6e4dad5a5'


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b''):
            digest.update(chunk)
    return digest.hexdigest()


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return int(sock.getsockname()[1])


def run_installer(exe: Path, target: Path, temp: Path) -> dict:
    target.mkdir(parents=True, exist_ok=True)
    # 本机 %TEMP% 不可写：Inno 解包需要可写临时目录，否则静默返回 1
    temp.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, TEMP=str(temp), TMP=str(temp))
    started = time.time()
    result = subprocess.run([str(exe), *INSTALL_FLAGS, f'/DIR={target}'],
                            capture_output=True, env=env)
    return {
        'installer': str(exe),
        'installer_sha256': sha256_file(exe),
        'installer_bytes': exe.stat().st_size,
        'returncode': result.returncode,
        'seconds': round(time.time() - started, 1),
        'target': str(target),
        'stdout_tail': result.stdout.decode('utf-8', 'replace')[-400:],
        'stderr_tail': result.stderr.decode('utf-8', 'replace')[-400:],
    }


def kill_tree(pid: int) -> None:
    if os.name == 'nt':
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(pid)], capture_output=True)
        return
    try:
        os.kill(pid, 9)
    except ProcessLookupError:
        pass


class App:
    """用真实载荷起 `--server-only`，带可写 TEMP 与模拟用户配置目录。"""

    def __init__(self, exe: Path, profile: Path, temp: Path):
        self.exe = exe
        self.profile = profile
        self.temp = temp
        self.port = free_port()
        self.proc: subprocess.Popen | None = None

    def __enter__(self) -> 'App':
        for path in (self.profile, self.temp):
            path.mkdir(parents=True, exist_ok=True)
        env = dict(os.environ)
        env.update({
            'LOCALAPPDATA': str(self.profile),
            'TEMP': str(self.temp),
            'TMP': str(self.temp),
            'BAZI_API_KEY': '',
            'BAZI_API_PORT': str(self.port),
        })
        for key in ('DEEPSEEK_API_KEY', 'ANTHROPIC_API_KEY', 'DASHSCOPE_API_KEY',
                    'OPENAI_API_KEY', 'MOONSHOT_API_KEY', 'ZHIPU_API_KEY'):
            env.pop(key, None)
        creation = subprocess.CREATE_NEW_PROCESS_GROUP if os.name == 'nt' else 0
        # 冻结程序只认 --server-only，端口由 BAZI_API_PORT 决定（desktop_app.py:PORT）
        self.proc = subprocess.Popen(
            [str(self.exe), '--server-only'],
            env=env, cwd=str(self.exe.parent), stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, creationflags=creation,
        )
        try:
            self._await_health()
        except BaseException:
            # __enter__ 抛异常时 __exit__ 不会执行，必须在此清掉子进程树
            if self.proc.poll() is None:
                kill_tree(self.proc.pid)
            raise
        return self

    def _await_health(self) -> None:
        deadline = time.time() + 300
        while time.time() < deadline:
            if self.proc.poll() is not None:
                output = (self.proc.stdout.read() or b'').decode('utf-8', 'replace')[-600:]
                raise RuntimeError(f'app exited with {self.proc.returncode}: {output}')
            try:
                if self._get('/api/health').get('status') == 'ok':
                    return
            except (urllib.error.URLError, ConnectionError, OSError):
                pass
            time.sleep(1)
        raise RuntimeError('app did not become healthy in 300s')

    def __exit__(self, *_exc) -> None:
        if self.proc and self.proc.poll() is None:
            kill_tree(self.proc.pid)
            try:
                self.proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                pass

    def _get(self, path: str) -> dict:
        with urllib.request.urlopen(f'http://127.0.0.1:{self.port}{path}', timeout=10) as resp:
            return json.loads(resp.read().decode('utf-8'))

    def _post(self, path: str, payload: dict) -> dict:
        data = json.dumps(payload).encode('utf-8')
        request = urllib.request.Request(
            f'http://127.0.0.1:{self.port}{path}', data=data,
            headers={'Content-Type': 'application/json'}, method='POST')
        with urllib.request.urlopen(request, timeout=60) as resp:
            return json.loads(resp.read().decode('utf-8'))

    def charts(self) -> list:
        data = self._get('/api/charts')
        if isinstance(data, dict):
            return data.get('charts') or data.get('items') or []
        return data or []


def main() -> int:
    parser = argparse.ArgumentParser(description='r126 → r128 隔离目录覆盖升级验证')
    parser.add_argument('--r126-installer', default='dist/preserved/r126-20261117/installer/'
                                                  'XuanJiZi-Setup-0.1.0-20261105r126-noreg.exe')
    parser.add_argument('--r128-installer', default='dist/installer/'
                                                  'XuanJiZi-Setup-0.1.0-20261117r128-noreg.exe')
    parser.add_argument('--workdir', default='.tmp_upgrade_r126_r128')
    parser.add_argument('--json-out', default='')
    parser.add_argument('--keep', action='store_true', help='保留隔离目录（默认成功后删除）')
    args = parser.parse_args()

    workdir = Path(args.workdir).resolve()  # 相对路径会让冻结程序按自身 cwd 解析 LOCALAPPDATA
    if workdir.exists():
        print(f'RESULT: FAIL (隔离目录已存在，拒绝覆盖：{workdir})')
        return 2
    r126 = Path(args.r126_installer)
    r128 = Path(args.r128_installer)
    problems: list[str] = []
    for path in (r126, r128):
        if not path.exists():
            problems.append(f'缺少安装器：{path}')
    if problems:
        print('RESULT: FAIL (' + '；'.join(problems) + ')')
        return 2

    workdir.mkdir(parents=True)
    install_dir = workdir / 'install'
    profile = workdir / 'profile'
    temp = workdir / 'temp'
    facts: dict = {'workdir': str(workdir), 'install_dir': str(install_dir)}

    try:
        # 1) 装已发布的 r126（noreg，显式目录）
        step = run_installer(r126, install_dir, workdir / 'temp')
        facts['install_r126'] = step
        if step['returncode'] != 0:
            problems.append(f'r126 安装返回 {step["returncode"]}')
        exe = install_dir / 'XuanJiZi.exe'
        if not exe.exists():
            problems.append('r126 安装后没有主程序')
        else:
            facts['r126_exe'] = {'sha256': sha256_file(exe), 'bytes': exe.stat().st_size}

        # 2) 用 r126 在模拟用户配置里落库并建一条命盘
        if exe.exists():
            with App(exe, profile, temp) as app:
                chart = app._post('/api/chart', SEED_CHART)
                facts['seeded_chart_id'] = chart.get('chart_id')
                facts['r126_health'] = True
            db = profile / 'XuanJiZi' / 'bazi_data.db'
            facts['db_after_r126'] = {
                'path': str(db),
                'exists': db.exists(),
                'bytes': db.stat().st_size if db.exists() else 0,
                'sha256': sha256_file(db) if db.exists() else '',
            }
            if not db.exists():
                problems.append('r126 运行后没有落地用户库')

        files_before = sum(1 for _ in install_dir.rglob('*') if _.is_file())

        # 3) 覆盖安装候选 r128 到同一目录
        step = run_installer(r128, install_dir, workdir / 'temp')
        facts['install_r128'] = step
        if step['returncode'] != 0:
            problems.append(f'r128 覆盖安装返回 {step["returncode"]}')
        files_after = sum(1 for _ in install_dir.rglob('*') if _.is_file())
        facts['files_before'] = files_before
        facts['files_after'] = files_after

        # 4) 主程序身份换成候选，新载荷模块齐备
        if exe.exists():
            exe_sha = sha256_file(exe)
            facts['r128_exe'] = {'sha256': exe_sha, 'bytes': exe.stat().st_size}
            if exe_sha != CANDIDATE_SHA256:
                problems.append(f'覆盖后主程序不是候选身份：{exe_sha[:12]}')
        internal = install_dir / '_internal'
        markers = {
            'torch': (internal / 'torch').is_dir(),
            'transformers': (internal / 'transformers').is_dir(),
            'knowledge_base': any((internal).glob('knowledge-base*')) or (internal / 'knowledge-base').is_dir(),
        }
        facts['candidate_markers'] = markers
        for name, present in markers.items():
            if not present:
                problems.append(f'候选载荷缺 {name}')

        # 5) 用 r128 打开同一个用户配置：旧库里的命盘仍可读
        if exe.exists() and facts.get('seeded_chart_id'):
            with App(exe, profile, temp) as app:
                charts = app.charts()
                ids = [str(item.get('chart_id') or item.get('id') or '') for item in charts]
                facts['charts_after_upgrade'] = len(ids)
                facts['seeded_chart_visible'] = facts['seeded_chart_id'] in ids
                if not facts['seeded_chart_visible']:
                    problems.append('升级后旧命盘不可见（用户库未被沿用）')
                detail = app._get(f"/api/chart/{facts['seeded_chart_id']}")
                facts['seeded_chart_readable'] = bool(detail)
            db = profile / 'XuanJiZi' / 'bazi_data.db'
            facts['db_after_r128'] = {
                'exists': db.exists(),
                'bytes': db.stat().st_size if db.exists() else 0,
                'sha256': sha256_file(db) if db.exists() else '',
            }
            dbs = [path for path in profile.rglob('bazi_data.db')]
            facts['db_files'] = [str(path) for path in dbs]
            if len(dbs) != 1:
                problems.append(f'用户库出现 {len(dbs)} 份（应为 1 份）')
    finally:
        if not args.keep and not problems:
            shutil.rmtree(workdir, ignore_errors=True)
            facts['workdir_removed'] = True

    facts['problems'] = problems
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(facts, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({k: facts[k] for k in facts if k in
                      ('r126_exe', 'r128_exe', 'seeded_chart_visible', 'db_files',
                       'files_before', 'files_after')}, ensure_ascii=False))
    if problems:
        print('RESULT: FAIL (' + '；'.join(problems) + ')')
        return 1
    print('RESULT: PASS (r126→r128 覆盖升级：主程序换为候选、用户库沿用、旧命盘仍可读)')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
