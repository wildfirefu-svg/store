#!/usr/bin/env python3
"""验收台账自洽性检查（只读、零外呼）。

校验四件事，全部基于磁盘实况，不看叙述：

1. `evidence-index.json`：条目 id 唯一、artifact 路径存在、sha256 与字节匹配；
2. `residue-registry.json`：`resolved_by` 里的证据 id 必须在索引中存在；
   `evidence` 路径必须存在；`status` 只能是 open/resolved；
3. `task-matrix.json`：阶段 id ⊆ P00..P12；引用的证据 id 必须在索引中存在；
4. `adjudication-index.md`：其中的相对链接目标必须存在；
5. 本目录 `*.md` 里引用的 `eNNN` 证据 id 必须在索引中存在（悬空引用会误导独立审核）；
6. `absent_artifacts`：已记录但已不存在的历史产物必须逐件具名登记（原 sha256、
   消失原因、可挂靠的残留、可读证据）。缺件可挂在 open 残留上，也可挂在**已结案
   且裁定丢失不可恢复**的 resolved 残留上：登记人证据必须出现在该残留的
   `resolved_by` 里，且 `clear_when` 必须写明不可恢复。重新出现或登记不全会 FAIL。

退出码：0 全部通过；1 有 FAIL 项；2 配置/读取错误。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DIR = ROOT / 'docs/acceptance/software-delivery/r13-2026-10-22'
VALID_PHASES = {f'P{i:02d}' for i in range(13)}


def sha_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve_candidates(acc: Path, rel: str) -> list[Path]:
    """旧条目的 sha256 映射有的按证据目录相对、有的按仓库相对，逐一尝试。"""
    rel = str(rel).replace('\\', '/')
    return [ROOT / rel, acc / rel, (acc / rel).resolve(), acc / 'evidence' / rel]


def norm_rel(rel) -> str:
    return str(rel or '').replace('\\', '/').strip()


def absent_paths_of(entry: dict) -> set[str]:
    """条目标注为「已记录但已不存在」的路径集合（规范化后）。"""
    return {norm_rel(item.get('path')) for item in as_list(entry.get('absent_artifacts'))
            if isinstance(item, dict) and norm_rel(item.get('path'))}


def check_evidence_index(acc: Path, failures: list[str], info: dict) -> dict[str, dict]:
    path = acc / 'evidence-index.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict):
        failures.append(f'evidence-index: 顶层必须是对象，实际 {type(data).__name__}')
        data = {}
    raw = data.get('entries')
    if not isinstance(raw, list):
        failures.append('evidence-index: entries 必须是数组（疑似被整体覆盖/截断），实际 '
                        f'{type(raw).__name__}')
        raw = []
    entries = raw
    seen: dict[str, int] = {}
    by_id: dict[str, dict] = {}
    for entry in entries:
        if not isinstance(entry, dict):
            failures.append(f'evidence-index: 条目必须是对象，实际 {type(entry).__name__}')
            continue
        eid = entry.get('id')
        if not eid:
            failures.append('evidence-index: 条目缺少 id')
            continue
        if not re.fullmatch(r'e\d+[a-z]?', str(eid)):
            failures.append(f'evidence-index: 非法条目 id {eid!r}（应形如 e341）')
            continue
        seen[eid] = seen.get(eid, 0) + 1
        by_id[eid] = entry
        artifacts = entry.get('artifacts') or []
        if isinstance(entry.get('artifact'), dict):
            artifacts = artifacts + [entry['artifact']]
        entry_absent = absent_paths_of(entry)
        for art in artifacts:
            if norm_rel(art.get('path')) in entry_absent:
                continue
            rel = str(art.get('path') or '').replace('\\', '/')
            if not rel:
                failures.append(f'{eid}: artifact 缺少 path')
                continue
            target = ROOT / rel
            if not target.is_file():
                failures.append(f'{eid}: artifact 不存在 {rel}')
                continue
            expect = art.get('sha256')
            if expect and sha_of(target) != expect:
                failures.append(f'{eid}: artifact 哈希不符 {rel}')
        mapping = entry.get('sha256') if isinstance(entry.get('sha256'), dict) else {}
        for rel, expect in mapping.items():
            if norm_rel(rel) in entry_absent:
                continue
            target = next((p for p in resolve_candidates(acc, rel) if p.is_file()), None)
            if target is None:
                failures.append(f'{eid}: sha256 映射路径不存在 {rel}')
            elif sha_of(target) != expect:
                failures.append(f'{eid}: sha256 映射哈希不符 {rel}')
    dup = [k for k, v in seen.items() if v > 1]
    if dup:
        failures.append(f'evidence-index: id 重复 {sorted(dup)}')
    info['evidence_entries'] = len(by_id)
    return by_id


WATERMARK_NAME = 'evidence-index-watermark.json'


def watermark_path(acc: Path) -> Path:
    return acc / WATERMARK_NAME


def max_entry_number(by_id: dict[str, dict]) -> int:
    nums = [int(m.group(1)) for eid in by_id if (m := re.match(r'e(\d+)', eid))]
    return max(nums) if nums else 0


def parse_watermark(acc: Path) -> dict:
    """严格解析水位线；只读检查与写入准备共用这一份规则。

    status: missing（首次初始化）/ invalid（存在但不可解析或不合法）/ ok。
    未知旧基准绝不当 0：任何非法类型、坏 JSON、不可读都返回 invalid 与具体问题。
    """
    path = watermark_path(acc)
    if not path.is_file():
        return {'status': 'missing', 'entries': None, 'max_id': None,
                'problems': [f'缺少水位线 {WATERMARK_NAME}']}
    try:
        raw = path.read_text(encoding='utf-8')
    except OSError as exc:
        return {'status': 'invalid', 'entries': None, 'max_id': None,
                'problems': [f'水位线不可读（{exc}）']}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        return {'status': 'invalid', 'entries': None, 'max_id': None,
                'problems': [f'水位线不是合法 JSON（{exc}）']}
    if not isinstance(data, dict):
        return {'status': 'invalid', 'entries': None, 'max_id': None,
                'problems': [f'水位线顶层必须是对象（实为 {type(data).__name__}）']}
    entries = data.get('entries')
    max_id = data.get('max_id')
    problems: list[str] = []
    entries_ok = isinstance(entries, int) and not isinstance(entries, bool) and entries >= 0
    if not entries_ok:
        problems.append(f'水位线 entries 必须是非负整数（实为 {entries!r}）')
    max_ok = isinstance(max_id, str) and bool(re.fullmatch(r'e\d+[a-z]?', max_id))
    if not max_ok:
        problems.append(f'水位线 max_id 必须是完整块标识 eNNN（实为 {max_id!r}）')
    if problems:
        return {'status': 'invalid', 'entries': entries if entries_ok else None,
                'max_id': max_id if max_ok else None, 'problems': problems}
    return {'status': 'ok', 'entries': entries, 'max_id': max_id, 'problems': [],
            'raw': raw}


def _ledger_identity(acc: Path) -> dict:
    index = acc / 'evidence-index.json'
    stat = index.stat()
    return {'sha256': sha_of(index), 'bytes': stat.st_size, 'mtime_ns': stat.st_mtime_ns}


def write_watermark(acc: Path, by_id: dict[str, dict], evidence_failures: list[str]) -> dict:
    """准备 → 核对输入身份 → 原子提交；任一未知失败都不推进。

    水位线只允许同时上调：条目数与最大编号各自都不得低于旧值；两者都相等时不重写。
    它不是防篡改机制——能写台账的人也能写水位线，这一点必须如实对外说明。
    """
    previous = parse_watermark(acc)
    if previous['status'] == 'invalid':
        raise ValueError('拒绝写水位线：旧水位线不合法，无法确定旧基准（'
                         + '；'.join(previous['problems']) + '）')
    if evidence_failures:
        raise ValueError(f'拒绝写水位线：台账结构预检失败 {len(evidence_failures)} 项'
                         f'（首项：{evidence_failures[0]}）')

    numbered = sorted((eid for eid in by_id if re.fullmatch(r'e\d+[a-z]?', eid)),
                      key=lambda eid: int(re.match(r'e(\d+)', eid).group(1)))
    candidate = {
        'entries': len(by_id),
        'max_id': numbered[-1] if numbered else 'e0',
        'note': '台账水位线：条目数/最大编号不得低于此处记录，用于发现整体覆盖或截断。',
    }
    candidate_num = int(re.match(r'e(\d+)', candidate['max_id']).group(1))

    if previous['status'] == 'ok':
        old_num = int(re.match(r'e(\d+)', previous['max_id']).group(1))
        if candidate['entries'] < previous['entries'] or candidate_num < old_num:
            raise ValueError(
                '拒绝下调水位线（旧 entries={} max_id={} → 候选 entries={} max_id={}）'.format(
                    previous['entries'], previous['max_id'], candidate['entries'], candidate['max_id']))
        if candidate['entries'] == previous['entries'] and candidate_num == old_num:
            return {'status': 'unchanged', 'before': {'entries': previous['entries'],
                                                      'max_id': previous['max_id']},
                    'after': dict(candidate)}

    path = watermark_path(acc)
    staged = path.with_name(WATERMARK_NAME + '.next')
    text = json.dumps(candidate, ensure_ascii=False, indent=2) + '\n'
    identity = _ledger_identity(acc)
    try:
        with staged.open('w', encoding='utf-8', newline='\n') as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
    except OSError as exc:
        raise ValueError(f'拒绝写水位线：候选无法写入（{exc}）') from exc

    current = _ledger_identity(acc)
    if current != identity:
        raise ValueError('拒绝写水位线：准备期间台账已变化（原像与候选均保留：'
                         f'{path.name} / {staged.name}；台账 sha256 {identity["sha256"][:12]}… → '
                         f'{current["sha256"][:12]}…）')
    try:
        os.replace(staged, path)
    except OSError as exc:
        raise ValueError(f'拒绝写水位线：原子替换失败（{exc}；候选保留在 {staged.name}）') from exc
    return {'status': 'written', 'before': {'entries': previous['entries'],
                                            'max_id': previous['max_id']} if previous['status'] == 'ok' else None,
            'after': dict(candidate), 'ledger_identity': identity}


def check_watermark(acc: Path, by_id: dict[str, dict], failures: list[str], info: dict) -> None:
    """条目数/最大编号相对水位线只增不减；水位线缺失或损坏都视为失败。"""
    parsed = parse_watermark(acc)
    if parsed['status'] == 'missing':
        failures.append(f'evidence-index: 缺少水位线 {WATERMARK_NAME}（无法发现整体覆盖/截断）')
        return
    if parsed['status'] == 'invalid':
        for problem in parsed['problems']:
            failures.append(f'evidence-index: {problem}')
        return
    expected_entries = parsed['entries']
    expected_max = parsed['max_id']
    expected_max_num = int(re.match(r'e(\d+)', expected_max).group(1))
    actual_entries = len(by_id)
    actual_max = max_entry_number(by_id)
    if actual_entries < expected_entries:
        failures.append(f'evidence-index: 条目数低于水位线（{actual_entries} < {expected_entries}）'
                        '，疑似被整体覆盖或截断')
    if actual_max < expected_max_num:
        failures.append(f'evidence-index: 最大编号低于水位线（e{actual_max} < {expected_max}）'
                        '，疑似被整体覆盖或截断')
    info['evidence_watermark'] = {'entries': expected_entries, 'max_id': expected_max,
                                  'actual_entries': actual_entries, 'actual_max_id': f'e{actual_max}'}


def as_list(value) -> list:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [value]
    return []


#: resolved 残留承托缺件时，`clear_when` 里必须出现的「丢失不可恢复」表述。
#: 缺件一旦挂到已结案残留上就不能再被追问，所以结案文本必须明确写下这一点，
#: 否则「关掉残留」会变成不经裁定就把缺件静默销账。
UNRECOVERABLE_MARKERS = ('不可恢复', '不可复原')


def _base_evidence_id(value) -> str:
    """e85a / e83d 这类子产物标识归到基条 e85（与 check_residues 同口径）。"""
    match = re.match(r'e\d+', str(value or '').strip())
    return match.group(0) if match else ''


def check_absent_artifacts(acc: Path, by_id: dict[str, dict], failures: list[str], info: dict) -> None:
    """逐件登记「已记录但已不存在」的历史产物（具名缺件，不是静默跳过）。

    每条必须写明原登记 sha256、具名消失原因、可挂靠的残留与可读证据。
    缺件可以挂在两类残留上：
      - `open`：仍在追查，缺件是未决事项；
      - `resolved`：已裁定丢失不可恢复。须同时满足「登记人证据在该残留的
        `resolved_by` 里」与「`clear_when` 写明不可恢复」，否则判定 FAIL。
    文件若重新出现、残留不存在/状态非法、原因/证据缺失、或同一路径又登记为存在，都判 FAIL。
    """
    path = acc / 'residue-registry.json'
    items = json.loads(path.read_text(encoding='utf-8')).get('items') or []
    residues = {str(item.get('id')): item for item in items if isinstance(item, dict)}
    seen: dict[str, str] = {}
    paths: list[str] = []
    carried_on_resolved = 0
    for eid, entry in by_id.items():
        present = {norm_rel(a.get('path')) for a in
                   (list(entry.get('artifacts') or [])
                    + ([entry['artifact']] if isinstance(entry.get('artifact'), dict) else []))
                   if isinstance(a, dict)}
        present |= {norm_rel(key) for key in (entry.get('sha256') or {})}
        for item in as_list(entry.get('absent_artifacts')):
            if not isinstance(item, dict):
                failures.append(f'{eid}: absent_artifacts 项必须是对象')
                continue
            rel = norm_rel(item.get('path'))
            if not rel or rel.startswith('/') or '..' in rel.split('/') or ':' in rel:
                failures.append(f'{eid}: absent_artifacts 路径非法 {item.get("path")!r}')
                continue
            if rel in present:
                failures.append(f'{eid}: {rel} 同时登记为存在与缺失')
            if (ROOT / rel).exists():
                failures.append(f'{eid}: {rel} 已登记缺失但磁盘上存在（过期豁免须删除）')
            if not re.fullmatch(r'[a-f0-9]{64}', str(item.get('sha256_recorded') or '')):
                failures.append(f'{eid}: {rel} 缺少合法的 sha256_recorded')
            if len(str(item.get('reason') or '').strip()) < 8:
                failures.append(f'{eid}: {rel} 缺少具名缺失原因')
            rid = str(item.get('residue') or '')
            residue = residues.get(rid)
            if residue is None:
                failures.append(f'{eid}: {rel} 关联残留 {rid!r} 不存在'
                                '（缺件不得悬空，也不得挂在已关闭残留下）')
            elif residue.get('status') == 'resolved':
                # C：resolved 残留可以承托「已裁定丢失不可恢复」的缺件，但必须能被
                # 该残留的结案证据解释，并且结案文本明确写下不可恢复。
                registered = _base_evidence_id(item.get('registered_by')) or _base_evidence_id(eid)
                resolved_by = {_base_evidence_id(x)
                               for x in as_list(residue.get('resolved_by'))}
                if registered not in resolved_by:
                    failures.append(
                        f'{eid}: {rel} 关联残留 {rid} 已结案，但登记人证据 {registered or "(未登记)"} '
                        '不在其 resolved_by 中（resolved 残留只能承托由该残留结案证据登记的缺件）')
                clear_when = str(residue.get('clear_when') or '')
                if not any(marker in clear_when for marker in UNRECOVERABLE_MARKERS):
                    failures.append(
                        f'{eid}: {rel} 关联残留 {rid} 已结案，但 clear_when 未写明丢失不可恢复'
                        f'（需含 {" / ".join(UNRECOVERABLE_MARKERS)}）')
                else:
                    carried_on_resolved += 1
            elif residue.get('status') != 'open':
                failures.append(f'{eid}: {rel} 关联残留 {rid!r} 状态非法（{residue.get("status")!r}）'
                                '——缺件只能挂在 open 或已裁定不可恢复的 resolved 残留上')
            ev = norm_rel(item.get('evidence'))
            ev_path = next((p for p in (acc / ev, ROOT / ev) if ev and p.is_file()), None)
            if ev_path is None:
                failures.append(f'{eid}: {rel} 缺件证据不存在 {item.get("evidence")!r}')
            reg = str(item.get('registered_by') or '')
            if reg.startswith('e') and reg not in by_id:
                failures.append(f'{eid}: {rel} 登记人证据 {reg} 不在索引中')
            if rel in seen:
                failures.append(f'{rel} 被重复登记为缺失（{seen[rel]} / {eid}）')
            seen[rel] = eid
            paths.append(rel)
    info['known_absent'] = len(paths)
    info['known_absent_paths'] = paths
    info['known_absent_carried_on_resolved'] = carried_on_resolved


def check_residues(acc: Path, by_id: dict[str, dict], failures: list[str], info: dict) -> None:
    path = acc / 'residue-registry.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    items = data.get('items') or []
    open_items: list[str] = []
    for item in items:
        rid = item.get('id')
        status = item.get('status')
        if status not in ('open', 'resolved'):
            failures.append(f'{rid}: status 非 open/resolved（实际 {status!r}）')
        if status == 'open':
            open_items.append(rid)
        for eid in as_list(item.get('resolved_by')):
            eid = str(eid).split()[0] if eid else ''
            if not eid or not eid.startswith('e'):
                continue
            # e85a / e83d 这类是同一证据条目内的子产物标识：基条存在即视为已登记
            base = re.match(r'e\d+', eid)
            base_id = base.group(0) if base else eid
            if eid not in by_id and base_id not in by_id:
                failures.append(f'{rid}: resolved_by 引用不存在的证据 {eid}')
        for ev in as_list(item.get('evidence')):
            rel = str(ev).replace('\\', '/').strip()
            if not rel or rel in by_id:
                continue
            if not (ROOT / rel).is_file():
                failures.append(f'{rid}: evidence 既非索引 id 也非存在路径 {rel}')
        for rel in as_list(item.get('resolved_by_paths')):
            rel = str(rel).replace('\\', '/')
            if not (ROOT / rel).is_file():
                failures.append(f'{rid}: resolved_by_paths 指向不存在的文件 {rel}')
        if status == 'resolved' and not (as_list(item.get('resolved_by'))
                                         or as_list(item.get('resolved_by_paths'))):
            failures.append(f'{rid}: 已 resolved 但未登记 resolved_by / resolved_by_paths')
    info['residues_total'] = len(items)
    info['residues_open'] = len(open_items)
    info['residues_open_ids'] = open_items


def check_task_matrix(acc: Path, by_id: dict[str, dict], failures: list[str], info: dict) -> None:
    path = acc / 'task-matrix.json'
    data = json.loads(path.read_text(encoding='utf-8'))
    tasks = data.get('tasks') or []
    phases: list[str] = []
    for task in tasks:
        pid = task.get('id') or task.get('phase')
        if pid:
            phases.append(pid)
            if pid not in VALID_PHASES:
                failures.append(f'task-matrix: 非法阶段 id {pid}')
        for eid in as_list(task.get('evidence')):
            eid = str(eid).split()[0]
            if not eid or eid in by_id:
                continue
            if (ROOT / eid.replace('\\', '/')).is_file():
                continue
            if eid.startswith('e') and eid[1:2].isdigit():
                failures.append(f'task-matrix {pid}: 引用不存在的证据 {eid}')
    info['task_matrix_phases'] = phases


def check_adjudication_links(acc: Path, failures: list[str], info: dict) -> None:
    path = acc / 'adjudication-index.md'
    text = path.read_text(encoding='utf-8')
    links = re.findall(r'\]\(([^)\s]+)\)', text)
    checked = missing = 0
    for link in links:
        if link.startswith(('http://', 'https://', '#')):
            continue
        target = (acc / link).resolve()
        checked += 1
        if not target.exists():
            failures.append(f'adjudication-index: 链接目标不存在 {link}')
            missing += 1
    info['adjudication_links'] = {'checked': checked, 'missing': missing}


def check_quality_gates(acc: Path, by_id: dict[str, dict], failures: list[str], info: dict) -> None:
    """质量门矩阵引用的证据必须存在；标「已验证/部分已验证」的行必须至少引用一条证据。"""
    path = acc / 'quality-gates.md'
    if not path.exists():
        failures.append('quality-gates.md 缺失')
        return
    text = path.read_text(encoding='utf-8')
    rows = cited = verified_rows = 0
    # Q 行的首格是「Q1 排盘正确性」这种「编号 + 名称」，只匹配「编号 + 竖线」会整批跳过 8 行 Q
    # （2026-11-19 e451 实测：旧正则只命中 10 条 S 行，18 行里 8 条 Q 从未被「已验证须引证据」检查）。
    row_re = re.compile(r'^\|\s*(Q\d|S\d+)(?=\s|\|)(.*)$', re.M)
    id_re = re.compile(r'(?<![A-Za-z0-9])e(\d{2,3})(?![0-9])')
    for match in row_re.finditer(text):
        gate, body = match.group(1), match.group(2)
        rows += 1
        ids = id_re.findall(body)
        cited += len(ids)
        for eid in ids:
            if f'e{eid}' not in by_id:
                failures.append(f'quality-gates {gate}: 引用不存在的证据 e{eid}')
        if '已验证' in body and not ids:
            failures.append(f'quality-gates {gate}: 标注已验证但未引用任何证据')
        if '已验证' in body:
            verified_rows += 1
    info['quality_gates'] = {'rows': rows, 'cited_ids': cited, 'verified_rows': verified_rows}


def check_doc_evidence_refs(acc: Path, by_id: dict[str, dict], failures: list[str], info: dict) -> None:
    """扫描本目录 Markdown 里出现的 eNNN 引用，确认都在证据索引中。"""
    pattern = re.compile(r'\be(\d{3})\b')
    checked = 0
    dangling: list[str] = []
    for path in sorted(acc.glob('*.md')):
        text = path.read_text(encoding='utf-8', errors='replace')
        for ref in sorted(set(pattern.findall(text))):
            checked += 1
            if f'e{ref}' not in by_id:
                dangling.append(f'{path.name}: e{ref}')
    for item in sorted(set(dangling)):
        failures.append(f'悬空证据引用：{item}')
    info['doc_evidence_refs'] = {'files': len(list(acc.glob('*.md'))), 'refs_checked': checked,
                                 'dangling': len(set(dangling))}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description='验收台账自洽性检查（只读）')
    ap.add_argument('--acceptance-dir', default=str(DEFAULT_DIR))
    ap.add_argument('--out', help='可选：把结果写成 JSON（排他创建）')
    ap.add_argument('--set-watermark', action='store_true',
                    help='把当前条目数/最大编号写成水位线（只允许上调）')
    args = ap.parse_args(argv)

    acc = Path(args.acceptance_dir)
    if not acc.is_dir():
        print(f'CONFIG ERROR: acceptance dir not found: {acc}', file=sys.stderr)
        return 2

    failures: list[str] = []
    info: dict = {}
    watermark_status = None
    try:
        by_id = check_evidence_index(acc, failures, info)
        if args.set_watermark:
            try:
                outcome = write_watermark(acc, by_id, list(failures))
                watermark_status = outcome['status']
                before = outcome.get('before')
                after = outcome.get('after') or {}
                if outcome['status'] == 'written':
                    print(f"watermark WRITTEN: entries={after.get('entries')} max_id={after.get('max_id')} "
                          f"(before {before})；原像={WATERMARK_NAME}，台账 sha256="
                          f"{outcome['ledger_identity']['sha256'][:12]}…")
                elif outcome['status'] == 'unchanged':
                    print(f"watermark unchanged: entries={after.get('entries')} max_id={after.get('max_id')} "
                          '（等值不重写）')
            except ValueError as exc:
                failures.append(str(exc))
        check_watermark(acc, by_id, failures, info)
        check_residues(acc, by_id, failures, info)
        check_absent_artifacts(acc, by_id, failures, info)
        check_task_matrix(acc, by_id, failures, info)
        check_adjudication_links(acc, failures, info)
        check_quality_gates(acc, by_id, failures, info)
        check_doc_evidence_refs(acc, by_id, failures, info)
    except (OSError, json.JSONDecodeError) as exc:
        print(f'CONFIG ERROR: {exc}', file=sys.stderr)
        return 2

    for line in failures:
        print(f'[FAIL] {line}')
    print(f"evidence_entries={info['evidence_entries']} residues={info['residues_total']} "
          f"open={info['residues_open']} links_checked={info['adjudication_links']['checked']} "
          f"known_absent={info.get('known_absent', 0)}")
    if failures:
        print(f'RESULT: FAIL ({len(failures)} issue(s))')
    elif watermark_status == 'written':
        print('RESULT: WATERMARK_WRITTEN_PENDING_REGISTRATION '
              '（已写入，需具名 SHA 登记该已知变化并复跑只读门，不是无区分的 PASS）')
    else:
        print('RESULT: PASS')

    if args.out:
        out = Path(args.out)
        if out.exists():
            print(f'CONFIG ERROR: output already exists: {out}', file=sys.stderr)
            return 2
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({'ok': not failures, 'failures': failures, 'info': info},
                                  ensure_ascii=False, indent=2), encoding='utf-8')
    return 0 if not failures else 1


if __name__ == '__main__':
    raise SystemExit(main())
