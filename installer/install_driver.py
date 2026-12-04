#!/usr/bin/env python3
"""真实安装驱动（T8 前置）：静默安装 → 校验文件与注册表事实 → 静默卸载 → 校验回滚干净。

用法：
    python installer/install_driver.py --dry-run
    python installer/install_driver.py --setup dist/installer/XuanJiZi-Setup-0.1.0-20261103.exe
    python installer/install_driver.py --variant noreg --keep     # 不执行卸载，保留现场
    python installer/install_driver.py --setup ... --install-dir G:\\project\\agent\\.tmp\\install_verify

判定口径（`2026-11-03-codex-r193-adjudication.md` §1 T8）：
- 安装成功不等于验收；本驱动只回答「这套安装包在本机能装、文件与清单一致、注册表行为符合变体声明、能卸干净」。
- `--expect-regkey` 默认按 manifest 的 `uninstall_regkey` 推断；noreg 变体必须**没有**卸载键。
- 失败即停，不重试安装；任何步骤失败都返回非 0 并输出报告。

收据（`2026-11-05-codex-e330-e331-adjudication.md` §2 的执行对照要求）：
- 每次调用都写 `--log-dir` 下的回执 JSON（安装/卸载 Inno `/LOG` 也落同一目录），
  记录 setup 与 sha、目标目录与来源、起止时间、退出码及其来源、安装后可执行文件实测 sha、
  安装目录文件数、证书签名状态未知项**不臆造**。控制台输出与回执同源。

限制：只在 Windows 上有意义；不负责签名、不验证 GUI 交互、不替代干净机器验收。
"""
from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / 'dist' / 'installer'
LOG_DIR = OUT_DIR / 'logs'
INSTALL_DIR = Path(os.environ.get('LOCALAPPDATA', str(Path.home() / 'AppData' / 'Local'))) / 'Programs' / 'XuanJiZi'
DEFAULT_INSTALL_DIR = INSTALL_DIR
UNINSTALL_KEY = r'Software\Microsoft\Windows\CurrentVersion\Uninstall'


def _sha256(path: Path) -> str:
    import hashlib

    h = hashlib.sha256()
    with path.open('rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _now() -> str:
    return _dt.datetime.now().astimezone().replace(microsecond=0).isoformat()


def _log_arg(path: Path) -> tuple[list[str], str | None]:
    """Inno `/LOG=` 参数；路径含空格时不传（避免命令行引号歧义），并说明原因。"""
    if ' ' in str(path):
        return [], f'日志路径含空格，未传 /LOG（{path}）'
    return [f'/LOG={path}'], None


def pick_setup(explicit: str | None) -> Path:
    if explicit:
        return Path(explicit)
    candidates = sorted(OUT_DIR.glob('XuanJiZi-Setup-*.exe'), key=lambda p: p.stat().st_mtime, reverse=True)
    if not candidates:
        raise FileNotFoundError(f'未找到安装包：{OUT_DIR}/XuanJiZi-Setup-*.exe')
    return candidates[0]


def manifest_for(setup: Path) -> dict:
    for name in ('manifest.json', *(f'manifest-{v}.json' for v in ('noreg', 'nocomp', 'noreg-nocomp'))):
        path = OUT_DIR / name
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding='utf-8'))
        if setup.name in str(data.get('setup', '')):
            return data
    raise FileNotFoundError(f'找不到与 {setup.name} 匹配的 manifest（{OUT_DIR}/manifest*.json）')


def uninstall_key_present() -> tuple[bool, list[str]]:
    try:
        import winreg
    except ImportError:  # 非 Windows
        return False, []
    hits: list[str] = []
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY) as key:
            index = 0
            while True:
                try:
                    sub = winreg.EnumKey(key, index)
                except OSError:
                    break
                index += 1
                if 'xuanjizi' in sub.lower():
                    hits.append(sub)
    except OSError:
        return False, []
    return bool(hits), hits


def driver_env() -> dict[str, str]:
    """安装器需要可写的临时目录；系统 %TEMP% 不可写时回落到仓库 .tmp。

    Inno Setup 解包失败会以 exit 1 静默中止（本机受管会话 %TEMP% 拒写即如此），
    这里显式给子进程一个可写 TMP/TEMP/TMPDIR，避免把环境缺陷误判成安装包缺陷。
    """
    env = dict(os.environ)
    tmp_root = Path(env.get('TMPDIR') or env.get('TEMP') or env.get('TMP') or os.path.join(os.getcwd(), '.tmp'))
    try:
        tmp_root.mkdir(parents=True, exist_ok=True)
        probe = tmp_root / f'.driver-probe-{os.getpid()}'
        probe.write_text('ok', encoding='utf-8')
        probe.unlink()
        return env
    except OSError:
        fallback = ROOT / '.tmp' / 'installer_tmp'
        fallback.mkdir(parents=True, exist_ok=True)
        env.update({'TMP': str(fallback), 'TEMP': str(fallback), 'TMPDIR': str(fallback)})
        return env


def run_installer(setup: Path, *, extra_args: list[str], timeout: int = 300) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(setup), *extra_args],
        capture_output=True, text=True, errors='replace', timeout=timeout,
        env=driver_env(),
    )


def install_facts(manifest: dict, install_dir: Path | None = None) -> tuple[list[str], dict]:
    """安装后实测事实：可执行文件 sha、安装目录文件数、卸载程序是否存在。

    install_dir 必须由调用方显式传入实际目标目录：main 里的 --install-dir 是局部变量，
    读模块级 INSTALL_DIR 会去校验默认目录（历史缺陷，e347 修复）。
    """
    install_dir = INSTALL_DIR if install_dir is None else install_dir
    problems: list[str] = []
    facts: dict = {'install_dir': str(install_dir)}
    exe = install_dir / 'XuanJiZi.exe'
    if not exe.is_file():
        problems.append(f'安装目录缺可执行文件：{exe}')
        return problems, facts
    expected = str(manifest.get('app_exe_sha256', ''))
    actual = _sha256(exe)
    facts['post_install_exe_sha256'] = actual
    facts['install_file_count'] = sum(1 for p in install_dir.rglob('*') if p.is_file())
    if expected and actual != expected:
        problems.append(f'安装后可执行文件 sha 与清单不一致：{actual} != {expected}')
    uninstaller = install_dir / 'unins000.exe'
    facts['uninstaller_present'] = uninstaller.is_file()
    if not uninstaller.is_file():
        problems.append(f'缺卸载程序：{uninstaller}')
    return problems, facts


def verify_uninstalled(install_dir: Path | None = None) -> list[str]:
    install_dir = INSTALL_DIR if install_dir is None else install_dir
    problems: list[str] = []
    if (install_dir / 'XuanJiZi.exe').exists():
        problems.append(f'卸载后仍存在可执行文件：{install_dir / "XuanJiZi.exe"}')
    present, hits = uninstall_key_present()
    if present:
        problems.append(f'卸载后仍存在 HKCU 卸载键：{hits}')
    return problems


def finish(report: dict, code: int, log_dir: Path) -> int:
    """写回执（成功/失败/跳过都写）并打印同源报告。"""
    report['finished_at'] = _now()
    started = report.get('started_at')
    if started:
        try:
            report['duration_s'] = round((_dt.datetime.fromisoformat(report['finished_at'])
                                          - _dt.datetime.fromisoformat(started)).total_seconds(), 3)
        except ValueError:
            report['duration_s'] = None
    report['result'] = 'ok' if code == 0 else 'failed'
    log_dir.mkdir(parents=True, exist_ok=True)
    stamp = _dt.datetime.now().strftime('%Y%m%d-%H%M%S')
    receipt = log_dir / f'install-driver-{stamp}.json'
    report['receipt'] = str(receipt)
    text = json.dumps(report, ensure_ascii=False, indent=2)
    try:
        receipt.write_text(text + '\n', encoding='utf-8')
    except OSError as exc:  # 写不了回执也不能把「没回执」说成成功
        report.pop('receipt', None)
        report['receipt_error'] = f'{type(exc).__name__}: {exc}'
        code = code or 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return code


def main(argv: list[str] | None = None) -> int:
    global INSTALL_DIR
    parser = argparse.ArgumentParser()
    parser.add_argument('--setup', default=None, help='安装包路径；缺省取 dist/installer 下最新')
    parser.add_argument('--install-dir', default=None,
                        help='安装目标目录（显式 /DIR）；缺省为 %%LOCALAPPDATA%%\\Programs\\XuanJiZi')
    parser.add_argument('--log-dir', default=str(LOG_DIR), help='Inno 安装日志与驱动回执目录')
    parser.add_argument('--expect-regkey', choices=('yes', 'no', 'auto'), default='auto')
    parser.add_argument('--keep', action='store_true', help='安装后不卸载（保留现场供人工查看）')
    parser.add_argument('--dry-run', action='store_true', help='只校验前置与清单，不执行安装')
    parser.add_argument('--timeout', type=int, default=300)
    args = parser.parse_args(argv)

    log_dir = Path(args.log_dir)
    report: dict = {'steps': [], 'ok': False, 'started_at': _now(), 'log_dir': str(log_dir),
                    'interpreter': sys.version.split()[0]}
    try:
        if args.install_dir:
            INSTALL_DIR = Path(args.install_dir)
            report['install_dir_source'] = 'cli --install-dir'
        else:
            INSTALL_DIR = DEFAULT_INSTALL_DIR
            report['install_dir_source'] = '%LOCALAPPDATA%/Programs/XuanJiZi'
        setup = pick_setup(args.setup)
        report['setup'] = str(setup)
        if not setup.is_file():
            raise FileNotFoundError(f'安装包不存在：{setup}')
        manifest = manifest_for(setup)
        report['manifest_setup'] = manifest.get('setup')
        report['manifest_sha256'] = manifest.get('setup_sha256')
        actual_sha = _sha256(setup)
        report['setup_sha256'] = actual_sha
        if manifest.get('setup_sha256') and actual_sha != manifest['setup_sha256']:
            raise RuntimeError('安装包 sha 与 manifest 不一致，拒绝驱动安装')
        expected_regkey = (str(manifest.get('uninstall_regkey')) == 'True'
                           if args.expect_regkey == 'auto' else args.expect_regkey == 'yes')
        report['expected_uninstall_regkey'] = expected_regkey
        report['install_dir'] = str(INSTALL_DIR)
        report['steps'].append({'step': 'preflight', 'ok': True})
        if args.dry_run:
            report['ok'] = True
            report['dry_run'] = True
            return finish(report, 0, log_dir)

        install_log = log_dir / f'inno-install-{_dt.datetime.now().strftime("%Y%m%d-%H%M%S")}.log'
        log_args, log_note = _log_arg(install_log)
        if log_note:
            report['installer_log_note'] = log_note
        extra = ['/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/SP-', f'/DIR={INSTALL_DIR}', *log_args]
        proc = run_installer(setup, extra_args=extra, timeout=args.timeout)
        report['install_exit'] = proc.returncode
        report['install_exit_source'] = 'subprocess.returncode'
        report['installer_log'] = str(install_log) if log_args else None
        if proc.returncode != 0:
            report['install_output'] = ((proc.stdout or '')[-2000:] + (proc.stderr or '')[-2000:]).strip()
            raise RuntimeError(f'安装退出码 {proc.returncode}')
        problems, facts = install_facts(manifest, INSTALL_DIR)
        report.update(facts)
        present, hits = uninstall_key_present()
        report['uninstall_regkey_present'] = present
        report['uninstall_regkey_hits'] = hits
        if present != expected_regkey:
            problems.append(f'卸载键存在性与变体声明不符：expected={expected_regkey} actual={present} {hits}')
        report['install_problems'] = problems
        report['steps'].append({'step': 'install+verify', 'ok': not problems})
        if problems:
            raise RuntimeError('安装后校验失败：' + '；'.join(problems))

        if args.keep:
            report['steps'].append({'step': 'uninstall', 'ok': True, 'skipped': True})
            report['ok'] = True
            return finish(report, 0, log_dir)

        uninstaller = INSTALL_DIR / 'unins000.exe'
        uninstall_log = log_dir / f'inno-uninstall-{_dt.datetime.now().strftime("%Y%m%d-%H%M%S")}.log'
        unlog_args, unlog_note = _log_arg(uninstall_log)
        if unlog_note:
            report['uninstaller_log_note'] = unlog_note
        unproc = subprocess.run([str(uninstaller), '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', *unlog_args],
                                capture_output=True, text=True, errors='replace', timeout=args.timeout,
                                env=driver_env())
        report['uninstall_exit'] = unproc.returncode
        report['uninstall_exit_source'] = 'subprocess.returncode'
        report['uninstaller_log'] = str(uninstall_log) if unlog_args else None
        problems = verify_uninstalled(INSTALL_DIR)
        report['uninstall_problems'] = problems
        report['steps'].append({'step': 'uninstall+verify', 'ok': not problems})
        if problems:
            raise RuntimeError('卸载后校验失败：' + '；'.join(problems))
        report['ok'] = True
        return finish(report, 0, log_dir)
    except Exception as exc:  # 驱动脚本：任何失败都要留下结构化回执
        report['error'] = f'{type(exc).__name__}: {exc}'
        report['steps'].append({'step': 'abort', 'ok': False})
        return finish(report, 1, log_dir)


if __name__ == '__main__':
    raise SystemExit(main())
