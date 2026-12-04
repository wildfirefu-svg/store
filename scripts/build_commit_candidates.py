#!/usr/bin/env python3
"""生成具名提交候选清单（只读，不提交、不暂存、不改 Git 状态）。

r120 §6 要求：后续先按内容/用途筛选出具名提交候选及数据项，再等该次用户明确提交授权。
本脚本把 `git status --porcelain` 的结果按用途分类，输出：
- 分组候选（每个分组是一个可命名的提交单元，含文件数/字节数/哈希摘要）；
- 需要逐项确认的 tracked 数据变更；
- 明确排除的运行残留、审核产物、本地配置与凭据；
- 禁止提交项（.env 等）单独列出。

不执行任何 git 写操作；不读取 .env 内容（只按路径排除）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# 明确排除：运行残留 / 构建产物 / 缓存 / 会话临时
RUNTIME_RESIDUE = (
    '.cache/', '.chromadb_case_index/', 'dist/', 'build/', '.pytest_cache/',
    '__pycache__/', '.tmp/', '.better-harness/', 'node_modules/',
    '.reasonix/', '.tmp-inst', '.tmp-pr-body.md',
    'pytest-of-', 'review-pytest-', 'experiments/',
)
RESIDUE_DIR_PREFIXES = ('tmp', 'neg_', 'diag', 'e1', 'e2', 'e3', 'e9', 'p11edge_', 'p11edge')
# 根级测试/诊断运行时残留（PDF 报告、探针 JSON、日志、临时目录）
RESIDUE_PREFIXES = ('report_', 'diag', 'e125_', 'e128_', 'e126_', 'tmp_', 'p081_')
RESIDUE_SUFFIXES = ('.pdf', '.log', '.tmp', '.jsonl')
SECRETS = ('.env',)
REVIEW_ARTIFACTS = ('docs/acceptance/software-delivery/r13-2026-10-22/codex-review-',)

# 需要逐项确认的 tracked 数据（AGENTS.md §4：不可擅改）
TRACKED_DATA_SUFFIXES = ('.json', '.jsonl', '.db', '.bsp')
TRACKED_DATA_DIRS = ('knowledge-base/', 'data/', 'benchmark/datasets/')

def classify(path: str) -> str:
    p = path.replace('\\', '/')
    if p in SECRETS or p.endswith('/.env') or p.endswith('/.env.local'):
        return 'forbidden_secret'
    if any(p.startswith(x) for x in REVIEW_ARTIFACTS):
        return 'review_artifact_excluded'
    if any(p.startswith(x) for x in RUNTIME_RESIDUE):
        return 'runtime_residue_excluded'
    if '/' not in p and (p.startswith(RESIDUE_PREFIXES) or p.endswith(RESIDUE_SUFFIXES)
                         or p.startswith('_') or 'tmp' in p or 'probe' in p or p.endswith('.json')):
        return 'runtime_residue_excluded'
    if '/' in p and p.split('/')[0].startswith(RESIDUE_DIR_PREFIXES):
        return 'runtime_residue_excluded'
    if '/' not in p and p.endswith('.md'):
        return 'docs'
    if p == 'tests/case_db.json':
        return 'tracked_data_needs_confirmation'
    if any(p.startswith(x) for x in TRACKED_DATA_DIRS) and p.endswith(TRACKED_DATA_SUFFIXES):
        return 'tracked_data_needs_confirmation'
    if p == '.env.example':
        return 'config_example'
    if p.startswith('docs/acceptance/software-delivery/'):
        return 'acceptance_ledger'
    if p.startswith('docs/'):
        return 'docs'
    if p.startswith('tests/'):
        return 'tests'
    if p.startswith('installer/') or p.startswith('scripts/') or p.endswith('.spec'):
        return 'tooling'
    if p.startswith('static/') or p.startswith('templates/'):
        return 'frontend_assets'
    if p.endswith('.py') or p.endswith('.toml') or p.endswith('.txt') or p.endswith('.yml'):
        return 'product_runtime'
    return 'other'


def sha256(path: Path) -> str | None:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def status_entries() -> list[dict]:
    out = subprocess.run(['git', 'status', '--porcelain=v1', '-z', '--untracked-files=all'], cwd=ROOT,
                         capture_output=True, check=True).stdout.decode('utf-8', 'replace')
    parts = [p for p in out.split('\0') if p]
    entries: list[dict] = []
    i = 0
    while i < len(parts):
        chunk = parts[i]
        code, path = chunk[:2], chunk[3:]
        i += 1
        if code.startswith('R') and i < len(parts):  # rename: 下一段是原路径
            i += 1
        entries.append({'code': code.strip(), 'path': path})
    return entries


def build() -> dict:
    groups: dict[str, list[dict]] = {}
    for e in status_entries():
        cat = classify(e['path'])
        full = ROOT / e['path']
        groups.setdefault(cat, []).append({
            'path': e['path'].replace('\\', '/'),
            'status': e['code'],
            'bytes': full.stat().st_size if full.is_file() else None,
            'sha256': sha256(full) if full.is_file() else None,
        })

    def digest(items: list[dict]) -> str:
        h = hashlib.sha256()
        for it in sorted(items, key=lambda x: x['path']):
            h.update((it['path'] + '|' + str(it['sha256']) + '\n').encode('utf-8'))
        return h.hexdigest()

    candidates = []
    for name, items in sorted(groups.items()):
        candidates.append({'category': name, 'files': len(items),
                           'bytes': sum((i['bytes'] or 0) for i in items),
                           'digest': digest(items), 'paths': [i['path'] for i in items]})
    return {
        'generated_by': 'scripts/build_commit_candidates.py',
        'note': '只读清单：不提交、不暂存、不改 Git 状态；分组按用途，提交须用户逐次授权',
        'total_changed': sum(len(v) for v in groups.values()),
        'groups': candidates,
        'excluded': {
            'runtime_residue': [i['path'] for i in groups.get('runtime_residue_excluded', [])],
            'review_artifacts': [i['path'] for i in groups.get('review_artifact_excluded', [])],
        },
        'forbidden': [i['path'] for i in groups.get('forbidden_secret', [])],
        'needs_confirmation': [i['path'] for i in groups.get('tracked_data_needs_confirmation', [])],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description='具名提交候选清单（只读）')
    ap.add_argument('--out', required=True)
    args = ap.parse_args(argv)
    data = build()
    out = Path(args.out)
    if out.exists():
        print(f'CONFIG ERROR: output already exists: {out}', file=sys.stderr)
        return 2
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"changed={data['total_changed']} groups={len(data['groups'])} "
          f"forbidden={len(data['forbidden'])} needs_confirmation={len(data['needs_confirmation'])}")
    for g in data['groups']:
        print(f"  {g['category']:34s} {g['files']:4d} files")
    print(f"saved: {out}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
