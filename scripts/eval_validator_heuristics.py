#!/usr/bin/env python3
"""用已落盘的真实模型输出评估候选校验器启发式（R-P07-2，零外呼）。

背景：`analysis_validator.validate_candidate` 的旺衰极性词、章节标题、引用逐字核验
都是启发式规则；一直缺少「真实模型输出样本集」上的误拒/漏拒测量（R-P07-2）。
P081 真实调用已保存 112 份模型输出（`evidence/p081-runs/`），可离线回放评估。

本脚本：
- 只读运行明细，不发送请求、不写产品数据；
- 对每份输出调用 `validate_candidate`（chart 用运行明细里的 four_pillars 重建日干，
  conclusions/evidence 置空，因为旁路批次未保存这两者）；
- 统计阻断率、阻断原因分布、空/非空分组，给出「非空输出被启发式阻断」的误拒代理率。

限制（如实写入证据）：漏拒率无法测量（没有人工标注的坏样本集）；
conclusions/evidence 缺席意味着旺衰翻转、用神、引用类检查在本次评估中为 skipped。
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from analysis_validator import validate_candidate  # noqa: E402


def minimal_chart(four_pillars: dict | None) -> dict | None:
    day = (four_pillars or {}).get('day') or ''
    if len(day) < 1:
        return None
    gan = day[0]
    wuxing = {'甲': '木', '乙': '木', '丙': '火', '丁': '火', '戊': '土',
              '己': '土', '庚': '金', '辛': '金', '壬': '水', '癸': '水'}.get(gan, '')
    return {'four_pillars': {'day': {'gan': gan, 'gan_wuxing': wuxing}}}


def load_runs(root: Path) -> list[dict]:
    runs: list[dict] = []
    for phase_dir in sorted(root.glob('*')):
        if not phase_dir.is_dir():
            continue
        for group_dir in sorted(phase_dir.glob('*')):
            if not group_dir.is_dir():
                continue
            for run_file in sorted(group_dir.glob('run*.json')):
                doc = json.loads(run_file.read_text(encoding='utf-8'))
                doc['_source'] = str(run_file.relative_to(ROOT)).replace('\\', '/')
                doc['_phase'] = phase_dir.name
                runs.append(doc)
    return runs


def evaluate(runs: list[dict]) -> dict:
    rows = []
    for doc in runs:
        content = doc.get('content') or ''
        result = validate_candidate(content, chart=minimal_chart(doc.get('four_pillars')))
        blocking = [i.code for i in result.issues if i.severity == 'blocking']
        warnings = [i.code for i in result.issues if i.severity != 'blocking']
        rows.append({
            'call_id': doc.get('call_id'),
            'phase': doc.get('_phase'),
            'group': doc.get('group'),
            'chars': len(content.strip()),
            'ok': result.ok,
            'blocking': blocking,
            'warnings': warnings,
            'checks': result.checks,
            'source': doc.get('_source'),
        })

    total = len(rows)
    empty = [r for r in rows if r['chars'] == 0]
    nonempty = [r for r in rows if r['chars'] > 0]
    rejected = [r for r in rows if not r['ok']]
    rejected_nonempty = [r for r in nonempty if not r['ok']]
    blocking_counter = Counter(code for r in rows for code in r['blocking'])
    nonempty_blocking = Counter(code for r in rejected_nonempty for code in r['blocking'])
    warn_counter = Counter(code for r in rows for code in r['warnings'])
    phase_stats: dict[str, dict] = {}
    for r in rows:
        st = phase_stats.setdefault(r['phase'], {'runs': 0, 'empty': 0, 'rejected': 0, 'rejected_nonempty': 0})
        st['runs'] += 1
        st['empty'] += 1 if r['chars'] == 0 else 0
        st['rejected'] += 0 if r['ok'] else 1
        st['rejected_nonempty'] += 1 if (not r['ok'] and r['chars'] > 0) else 0

    def rate(n: int, d: int) -> float | None:
        return round(n / d, 4) if d else None

    return {
        'rows': rows,
        'summary': {
            'total_runs': total,
            'empty_content': len(empty),
            'nonempty_content': len(nonempty),
            'rejected_total': len(rejected),
            'rejected_empty': len([r for r in empty if not r['ok']]),
            'rejected_nonempty': len(rejected_nonempty),
            'rejection_rate_total': rate(len(rejected), total),
            'false_reject_proxy_rate': rate(len(rejected_nonempty), len(nonempty)),
            'blocking_reasons_total': dict(blocking_counter),
            'blocking_reasons_nonempty': dict(nonempty_blocking),
            'warning_reasons_total': dict(warn_counter),
            'per_phase': phase_stats,
            'skipped_checks': sorted({k for r in rows for k, v in r['checks'].items() if v == 'skipped'}),
            'note': ('空正文被判阻断属正确行为（产品不应发布空结论）；因此误拒代理率只看非空输出。'
                     'conclusions/evidence 未保存，旺衰翻转/用神/引用检查在本次评估中 skipped。'),
        },
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description='评估候选校验器启发式（只读、零外呼）')
    ap.add_argument('--runs-root', default=str(ROOT / 'docs/acceptance/software-delivery/r13-2026-10-22/evidence/p081-runs'))
    ap.add_argument('--out', required=True, help='输出 JSON（排他创建）')
    ap.add_argument('--dump-rows', action='store_true', help='在输出中包含逐条明细')
    args = ap.parse_args(argv)

    root = Path(args.runs_root)
    if not root.is_dir():
        print(f'CONFIG ERROR: runs root not found: {root}', file=sys.stderr)
        return 2
    runs = load_runs(root)
    if not runs:
        print(f'CONFIG ERROR: no run documents under {root}', file=sys.stderr)
        return 2
    result = evaluate(runs)
    out = {k: v for k, v in result.items() if k != 'rows'}
    out['rows_sample'] = result['rows'][:5]
    if args.dump_rows:
        out['rows'] = result['rows']

    path = Path(args.out)
    if path.exists():
        print(f'CONFIG ERROR: output already exists: {path}', file=sys.stderr)
        return 2
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')

    s = out['summary']
    print(f"runs={s['total_runs']} empty={s['empty_content']} nonempty={s['nonempty_content']}")
    print(f"rejected_total={s['rejected_total']} rejected_nonempty={s['rejected_nonempty']} "
          f"false_reject_proxy={s['false_reject_proxy_rate']}")
    print(f"blocking_nonempty={s['blocking_reasons_nonempty']}")
    print(f"saved: {path}")
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
