#!/usr/bin/env python3
"""构建 Windows 安装器（Inno Setup）：先暂存 dist 产物，再编译，避免直接压缩被占用/锁定文件。

用法：
    python installer/build_installer.py [--version 0.1.0] [--build-id 20261023] [--variant default|noreg|both]
    python installer/build_installer.py --allow-rebuild        # 显式允许覆盖同名 setup

T8 前置（`2026-11-03-codex-r193-adjudication.md` §1 T8）：
- 单次构建边界：目标 setup 已存在时默认拒绝重建，须显式 `--allow-rebuild`；
- 载荷新鲜度：`dist/XuanJiZi/XuanJiZi.exe` 早于运行时源码即失败（R-16），不允许把旧载荷打成新版本；
- 双变体命令：`--variant both` 一次构建 default 与 noreg（不写 HKCU 卸载键）两个变体。

依赖：iscc（Inno Setup 6/7）在 PATH；dist/XuanJiZi 已由 PyInstaller 生成。
输出：dist/installer/XuanJiZi-Setup-<version>-<build-id>[-noreg][-nocomp].exe 与 manifest*.json。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST_APP = ROOT / 'dist' / 'XuanJiZi'
STAGE_ROOT = ROOT / 'build'
OUT_DIR = ROOT / 'dist' / 'installer'
ISS = ROOT / 'installer' / 'xuanjizi.iss'

# 参与“正式分析”运行时行为的源码：任何一个比载荷新，载荷就不能作为新候选版本。
RUNTIME_SOURCES = (
    'api_server.py',
    'archive_contract.py',
    'bazi_report_validator.py',
    'chart_to_image.py',
    'claude_api.py',
    'config.py',
    'data_store.py',
    'analysis_validator.py',
    'analysis_conditions.py',
    'auto_analyzer.py',
    'bazi_calculator.py',
    'bazi_features.py',
    'case_index.py',
    'deepseek_profile.py',
    'lunar_calendar.py',
    'mcp_server.py',
    'desktop_app.py',
    'prompt_engine.py',
    'report_builder.py',
    'report_to_pdf.py',
    'rule_registry.py',
    'user_data.py',
)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def _iter_runtime_source_candidates(root: Path):
    for name in RUNTIME_SOURCES:
        yield name, root / name
    # R-81：knowledge-base/*.py 由运行时动态加载并随包发布，修改后旧载荷同样过期。
    kb_dir = root / 'knowledge-base'
    if kb_dir.is_dir():
        for kb_py in sorted(kb_dir.glob('*.py')):
            if kb_py.name.startswith('_test_'):
                continue
            yield f'knowledge-base/{kb_py.name}', kb_py


def newest_source(root: Path | None = None) -> tuple[float, str]:
    """返回 (mtime, 相对路径)；缺失文件跳过。"""
    root = root or ROOT
    newest = (0.0, '')
    for name, path in _iter_runtime_source_candidates(root):
        if not path.is_file():
            continue
        mtime = path.stat().st_mtime
        if mtime > newest[0]:
            newest = (mtime, name)
    return newest


def check_payload_freshness(exe: Path, root: Path | None = None) -> list[str]:
    """载荷早于任一运行时源码即返回问题列表（空列表=新鲜）。"""
    root = root or ROOT
    if not exe.is_file():
        return [f'载荷缺失：{exe}']
    payload_mtime = exe.stat().st_mtime
    src_mtime, src_name = newest_source(root)
    if src_mtime and payload_mtime < src_mtime:
        return [
            '载荷早于运行时源码（R-16）：'
            f'{exe} 构建于 {datetime.fromtimestamp(payload_mtime).isoformat(timespec="seconds")}，'
            f'但 {src_name} 修改于 {datetime.fromtimestamp(src_mtime).isoformat(timespec="seconds")}；'
            '请先重建载荷'
        ]
    return []


def variant_suffix(uninstall_regkey: bool, compression: bool) -> str:
    return ('' if uninstall_regkey else '-noreg') + ('' if compression else '-nocomp')


def setup_path(out_dir: Path, version: str, build_id: str, uninstall_regkey: bool,
               compression: bool) -> Path:
    return out_dir / f'XuanJiZi-Setup-{version}-{build_id}{variant_suffix(uninstall_regkey, compression)}.exe'


def stage_dir(build_id: str, uninstall_regkey: bool = True,
              compression: bool = True) -> Path:
    """本批次 + 本变体专用暂存目录（裁定 §3.4）：新路径、已存在即拒绝，不复用不清理。

    变体后缀进目录名，是为了让 `--variant both` 的第二个变体也有自己的新暂存目录，
    而不是复用第一个变体留下的目录。
    """
    suffix = variant_suffix(uninstall_regkey, compression)
    return STAGE_ROOT / f'installer-stage-{build_id}{suffix}' / 'XuanJiZi'


def manifest_path(out_dir: Path, build_id: str, uninstall_regkey: bool,
                  compression: bool) -> Path:
    """候选 manifest 用批次专属文件名；旧 manifest.json 保留不覆盖（裁定 §3.4）。"""
    return out_dir / f'manifest-{build_id}{variant_suffix(uninstall_regkey, compression)}.json'


def check_rebuild_allowed(target: Path, allow_rebuild: bool) -> str | None:
    """单次构建边界：同名产物已存在且未显式允许重建时返回错误信息。"""
    if target.exists() and not allow_rebuild:
        return (f'目标已存在：{target.name}；构建边界要求显式 --allow-rebuild 才会覆盖'
                '（T8：一次只出一个候选版本）')
    return None


def build_one(args: argparse.Namespace, iscc: str, uninstall_regkey: bool,
              compression: bool, stage: Path, dist_app: Path | None = None) -> dict:
    """构建单个变体并写 manifest；失败抛 RuntimeError。

    裁定 §3.3：每变体**至多一次 iscc 调用**、禁自动重试、禁范围不明清理
    （不再 `OUT_DIR.glob('*.tmp')` 全目录删，也不重建暂存目录）；首次失败即停。
    """
    exe = stage / 'XuanJiZi.exe'
    setup = setup_path(OUT_DIR, args.version, args.build_id, uninstall_regkey, compression)
    cmd = [iscc, f'/DAppVersion={args.version}', f'/DBuildId={args.build_id}',
           f'/DStageDir={stage}']
    if not uninstall_regkey:
        cmd.append('/DNoUninstallRegKey=1')
    if not compression:
        cmd.append('/DNoCompression=1')
    cmd.append(str(ISS))

    # 暂存目录必须是本批次的新路径：已存在即拒绝，不删除、不复用、不重试。
    if stage.exists():
        raise RuntimeError(f'暂存目录已存在：{stage}；本次不允许复用或清理（裁定 §3.4）')
    candidate_manifest = manifest_path(OUT_DIR, args.build_id, uninstall_regkey, compression)
    if candidate_manifest.exists():
        raise RuntimeError(f'候选 manifest 已存在：{candidate_manifest}；不覆盖旧记录')
    stage.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(dist_app or DIST_APP, stage)

    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, errors='replace')
    if proc.returncode != 0:
        sys.stderr.write(proc.stdout)
        sys.stderr.write(proc.stderr)
        raise RuntimeError(f'iscc failed (rc={proc.returncode})；本次不重试、不清理')
    if not setup.is_file():
        raise RuntimeError(f'setup not produced: {setup}')

    src_mtime, src_name = newest_source(ROOT)
    manifest = {
        'setup': str(setup.relative_to(ROOT)).replace('\\', '/'),
        'setup_sha256': sha256(setup),
        'setup_bytes': setup.stat().st_size,
        'app_exe_sha256': sha256(exe),
        'app_exe_bytes': exe.stat().st_size,
        'version': args.version,
        'build_id': args.build_id,
        'built_at': datetime.now().astimezone().isoformat(timespec='seconds'),
        'iscc': iscc,
        'signed': False,
        'uninstall_regkey': uninstall_regkey,
        'compression': compression,
        'variant': variant_suffix(uninstall_regkey, compression).lstrip('-') or 'default',
        'payload_mtime': datetime.fromtimestamp(exe.stat().st_mtime).astimezone().isoformat(timespec='seconds'),
        'newest_runtime_source': src_name,
        'newest_runtime_source_mtime': (
            datetime.fromtimestamp(src_mtime).astimezone().isoformat(timespec='seconds') if src_mtime else None),
        'freshness_ok': not check_payload_freshness(exe, ROOT),
    }
    candidate_manifest.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--version', default='0.1.0')
    parser.add_argument('--build-id', default='20261023')
    parser.add_argument('--variant', choices=('default', 'noreg', 'both'), default='default',
                        help='default=常规安装包；noreg=不写 HKCU 卸载键；both=一次构建两个变体')
    parser.add_argument('--no-compression', action='store_true',
                        help='不压缩（受管环境压缩句柄失败时用于测试变体）')
    parser.add_argument('--allow-rebuild', action='store_true',
                        help='允许覆盖同名 setup（默认拒绝，保持“单次构建边界”）')
    parser.add_argument('--dist-app', default=None,
                        help='载荷目录（默认 dist/XuanJiZi）；新候选可用专属目录，避免覆盖旧载荷')
    parser.add_argument('--preflight-json', default=None,
                        help='R-91：开工前 check_build_preflight.py --json-out 的记录；'
                             '编译前重算指纹，构建窗口内源码变化即拒绝生成安装器')
    # 兼容旧调用：与 --variant 等价。
    parser.add_argument('--no-uninstall-regkey', action='store_true',
                        help='等价于 --variant noreg（保留旧参数）')
    args = parser.parse_args(argv)

    if args.no_uninstall_regkey and args.variant not in ('noreg', 'both'):
        args.variant = 'noreg'

    dist_app = Path(args.dist_app).resolve() if args.dist_app else DIST_APP
    exe = stage_dir(args.build_id) / 'XuanJiZi.exe'
    if not (dist_app / 'XuanJiZi.exe').is_file():
        print(f'dist app not found: {dist_app / "XuanJiZi.exe"}', file=sys.stderr)
        return 1

    freshness = check_payload_freshness(dist_app / 'XuanJiZi.exe')
    if freshness:
        for problem in freshness:
            print(f'[FAIL] {problem}', file=sys.stderr)
        return 3

    plan: list[tuple[bool, bool]] = []
    if args.variant == 'both':
        plan = [(True, not args.no_compression), (False, not args.no_compression)]
    else:
        plan = [(args.variant != 'noreg', not args.no_compression)]

    # 裁定 e429 §3：完整计划（setup/stage/manifest）必须在**第一次编译前**统一派生并全部检查，
    # 任一目标已存在即拒绝——不允许先编译第一变体、再发现第二变体冲突。
    jobs = [(regkey, comp,
             setup_path(OUT_DIR, args.version, args.build_id, regkey, comp),
             stage_dir(args.build_id, regkey, comp),
             manifest_path(OUT_DIR, args.build_id, regkey, comp))
            for regkey, comp in plan]

    for _regkey, _comp, target, _stage, _manifest in jobs:
        problem = check_rebuild_allowed(target, args.allow_rebuild)
        if problem:
            print(f'[FAIL] {problem}', file=sys.stderr)
            return 4

    for _regkey, _comp, _target, stage, _manifest in jobs:
        if stage.exists():
            print(f'[FAIL] 暂存目录已存在：{stage}；本次不允许复用或清理（裁定 §3.4）',
                  file=sys.stderr)
            return 5

    for _regkey, _comp, _target, _stage, candidate_manifest in jobs:
        if candidate_manifest.exists():
            print(f'[FAIL] 候选 manifest 已存在：{candidate_manifest}；不覆盖旧记录'
                  '（全计划预检，裁定 e429 §3）', file=sys.stderr)
            return 6

    iscc = shutil.which('iscc') or shutil.which('iscc.exe')
    if not iscc:
        print('iscc not found in PATH (install Inno Setup)', file=sys.stderr)
        return 1

    if args.preflight_json:
        # R-91：构建前后重算受构建影响路径的指纹；构建窗口内源码变化即拒绝生成安装器。
        guard = subprocess.run(
            [sys.executable, str(ROOT / 'scripts' / 'check_build_preflight.py'),
             '--root', str(ROOT), '--verify-after', str(args.preflight_json)],
            cwd=str(ROOT), capture_output=True, text=True, errors='replace',
        )
        if guard.returncode != 0:
            print('[FAIL] 构建期间源码指纹与开工前不一致，拒绝生成安装器（R-91）：',
                  file=sys.stderr)
            print((guard.stdout + guard.stderr).strip(), file=sys.stderr)
            return 7

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    for regkey, comp, _target, stage, _manifest in jobs:
        try:
            results.append(build_one(args, iscc, regkey, comp, stage, dist_app))
        except RuntimeError as exc:
            print(f'[FAIL] {exc}', file=sys.stderr)
            return 1
    print(json.dumps(results if len(results) > 1 else results[0], ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
