"""M0-B pinned-object diagnostic. No repository imports or production writes.

python -B <this-file> --selftest   # memory-only controls
python -B <this-file> --write      # exclusive creation in this evidence directory
python -B <this-file> --verify     # recompute and compare, no writes
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path('G:/project/agent')
OUT = Path(__file__).resolve().parent
PIN = '8902635f5b33c37606cc0dd0ced60077af1dbbd4'
BOOK = 'knowledge_base/classic_texts/sanmingtonghui/'
SNAP = BOOK + 'formal/source_snapshots/b4e9be580dbecd3e233d3adbe163299f06c6ca5174309dc83e8f14433796aaa2/'
FREEZE = 'docs/superpowers/specs/2026-09-02-classic-texts-historical-record-freeze.json'
PROPOSALS = {
    'smth_160_005': (397, 408, '阳刃冲合岁君，勃然祸至', '阳刃'),
    'smth_241_014': (226, 228, '秋吉', '癸未日辛酉时'),
    'smth_257_004': (135, 138, '主带疾', '乙丑日丁丑时'),
    'smth_257_005': (139, 141, '夏吉', '乙丑日丁丑时'),
    'smth_257_006': (142, 144, '冬平', '乙丑日丁丑时'),
    'smth_257_015': (239, 242, '冬平常', '乙未日丁丑时'),
    'smth_258_013': (261, 263, '夏平', '乙酉日戊寅时'),
    'smth_258_017': (285, 288, '夏劳力', '乙亥日戊寅时'),
    'smth_259_018': (219, 221, '夏平', '乙巳日己卯时'),
    'smth_283_011': (256, 265, '春夏身旺，化鬼为官', '丁酉日癸卯时'),
    'smth_302_006': (163, 172, '时日并冲，忧伤妻子', '戊辰日壬戌时'),
    'smth_367_035': (2566, 2573, '财临旺地人多福', '财'),
    'smth_381_004': (154, 163, '干与支同，损财伤妻', '干与支同'),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canon(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def encoded(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def norm(text):
    require(isinstance(text, str), 'not_string')
    return re.sub(r'\s+', '', text)


def unique(items, key):
    out = {}
    for item in items:
        k = key(item)
        require(k not in out, 'duplicate_identity')
        out[k] = item
    return out


def decode(data):
    require(isinstance(data, bytes), 'missing_bytes')
    return data.decode('utf-8', errors='strict')


def read_raw(data, expected):
    text = decode(data)
    require(sha(data) == expected, 'raw_hash_mismatch')
    require(bool(norm(text)), 'empty_raw')
    return text


def json_load(data):
    return json.loads(decode(data))


def chapter_maps(chapters):
    require(all(type(c['chapter_index']) is int and c['chapter_index'] > 0 for c in chapters), 'bad_index')
    require(all(bool(norm(c['title'])) for c in chapters), 'empty_title')
    return unique(chapters, lambda c: c['chapter_index']), unique(chapters, lambda c: norm(c['title']))


def resolve(value, by_number, by_title):
    title = norm(value)
    if re.fullmatch(r'[0-9]+', title):
        require(int(title) in by_number, 'unknown_number')
        return int(title), 'numeric'
    require(title in by_title, 'unknown_title')
    return by_title[title]['chapter_index'], 'title'


def match(text, raw):
    needle = norm(text)
    require(bool(needle), 'empty_excerpt')
    require(isinstance(raw, str) and bool(norm(raw)), 'missing_raw')
    return needle in norm(raw)


def slice_ok(raw, start, end, expected):
    require(type(start) is int and type(end) is int, 'bad_coordinate')
    require(isinstance(expected, str) and bool(norm(expected)), 'empty_candidate')
    require(0 <= start < end <= len(raw), 'bad_bounds')
    require(raw[start:end] == expected, 'slice_mismatch')
    return True


def old_identity(record, entry):
    require(record['id'] == entry['id'] and sha(canon(record)) == entry['sha256'], 'OLD_HASH_MISMATCH')
    return True


def locations(text, needle):
    require(bool(needle), 'empty_search')
    return [[m.start(), m.start() + len(needle)] for m in re.finditer('(?=' + re.escape(needle) + ')', text)]


def normalized_locations(text, excerpt):
    require(bool(norm(excerpt)), 'empty_excerpt')
    offsets = [i for i, c in enumerate(text) if not c.isspace()]
    reduced = ''.join(text[i] for i in offsets)
    return [[offsets[a], offsets[b - 1] + 1] for a, b in locations(reduced, norm(excerpt))]


def selftest():
    results = []

    def check(name, fn, rejected=False):
        try:
            result = fn()
        except (ValueError, UnicodeDecodeError, TypeError) as exc:
            require(rejected, f'{name}: unexpected rejection {exc}')
            results.append({'name': name, 'expected': 'reject', 'actual': type(exc).__name__, 'pass': True})
        else:
            require(not rejected and result is not False, name + ': unexpected acceptance/failure')
            results.append({'name': name, 'expected': 'accept', 'actual': 'accept', 'pass': True})

    ch = [{'chapter_index': 1, 'title': '卷一·标题'}]
    nums, titles = chapter_maps(ch)
    check('numeric_mapping', lambda: resolve('1', nums, titles) == (1, 'numeric'))
    check('title_mapping_whitespace', lambda: resolve('卷一 · 标题', nums, titles) == (1, 'title'))
    check('unknown_number', lambda: resolve('2', nums, titles), True)
    check('unknown_title', lambda: resolve('未知', nums, titles), True)
    check('duplicate_chapter_number', lambda: chapter_maps(ch + [{'chapter_index': 1, 'title': '另一章'}]), True)
    check('ambiguous_normalized_title', lambda: chapter_maps(ch + [{'chapter_index': 2, 'title': '卷一 ·标题'}]), True)
    check('duplicate_rule_id', lambda: unique([{'id': 'a'}, {'id': 'a'}], lambda r: r['id']), True)
    check('utf8_raw', lambda: read_raw('正文'.encode(), sha('正文'.encode())) == '正文')
    check('missing_raw_bytes', lambda: read_raw(None, '0' * 64), True)
    check('bad_utf8', lambda: read_raw(b'\xff', sha(b'\xff')), True)
    check('empty_raw', lambda: read_raw(b'', sha(b'')), True)
    check('wrong_raw_hash', lambda: read_raw(b'x', '0' * 64), True)
    check('bad_json', lambda: json_load(b'{bad'), True)
    check('whitespace_match', lambda: match('夏 吉', '秋平，夏\n吉。'))
    check('punctuation_not_removed', lambda: match('秋吉。', '秋吉，') is False)
    check('empty_excerpt', lambda: match(' \n', 'text'), True)
    check('missing_raw_match', lambda: match('text', None), True)
    check('other_chapter_not_pass', lambda: match('夏吉', '冬平') is False and match('夏吉', '夏吉'))
    check('overlapping_locations', lambda: locations('aaa', 'aa') == [[0, 2], [1, 3]])
    check('normalized_offsets', lambda: normalized_locations('a \nbc', 'abc') == [[0, 5]])
    check('valid_slice', lambda: slice_ok('甲秋吉乙', 1, 3, '秋吉'))
    check('shifted_slice', lambda: slice_ok('甲秋吉乙', 2, 4, '秋吉'), True)
    check('empty_slice', lambda: slice_ok('甲秋吉乙', 1, 1, ''), True)
    check('out_of_bounds', lambda: slice_ok('甲秋吉乙', 1, 9, '秋吉'), True)
    check('negative_offset', lambda: slice_ok('甲秋吉乙', -1, 3, '秋吉'), True)
    check('wrong_raw_slice', lambda: slice_ok('甲冬平乙', 1, 3, '秋吉'), True)
    rec = {'id': 'a', 'original_text': ' 秋吉 ', 'extra': 1}
    entry = {'id': 'a', 'sha256': sha(canon(rec))}
    check('full_record_hash', lambda: old_identity(rec, entry))
    check('rehash_frozen_entry_rejected', lambda: old_identity(rec, {'id': 'a', 'sha256': sha(canon(entry))}), True)
    check('strip_changes_record_identity', lambda: old_identity({**rec, 'original_text': '秋吉'}, entry), True)
    check('extra_field_in_identity', lambda: old_identity({**rec, 'extra': 2}, entry), True)
    return results


def git(*args, data=None):
    p = subprocess.run(['git', '--no-optional-locks', '-C', str(ROOT), *args],
                       input=data, capture_output=True, timeout=90)
    require(p.returncode == 0, f'git failure {args}: {p.stderr.decode(errors="replace")}')
    return p.stdout


class Objects:
    def __init__(self):
        self.identities = {}

    def load(self, commit, paths):
        # Actual NUL-delimited tree names, not quote-escaped display paths.
        entries = git('ls-tree', '-r', '-z', commit).split(b'\0')
        tree = {}
        for entry in entries:
            if entry:
                info, name = entry.split(b'\t', 1)
                mode, kind, oid = info.split()
                tree[decode(name)] = (kind, oid)
        for path in paths:
            require(path in tree and tree[path][0] == b'blob', 'missing_blob:' + path)
        request = b''.join(tree[p][1] + b'\n' for p in paths)
        batch = git('cat-file', '--batch', data=request)
        pos, result = 0, {}
        for path in paths:
            end = batch.index(b'\n', pos)
            oid, kind, size = batch[pos:end].split()
            require(kind == b'blob' and oid == tree[path][1], 'batch_identity')
            size = int(size)
            content = batch[end + 1:end + 1 + size]
            require(len(content) == size and batch[end + 1 + size:end + 2 + size] == b'\n', 'batch_short_read')
            pos = end + 2 + size
            self.identities[commit + ':' + path] = {'commit': commit, 'path': path,
                'blob_oid': decode(oid), 'bytes': size, 'sha256': sha(content)}
            result[path] = content
        require(pos == len(batch), 'batch_extra_bytes')
        return result

    def identity(self, commit, path):
        return self.identities[commit + ':' + path]


def build():
    controls = selftest()
    objects = Objects()
    paths = [BOOK + x for x in ('all_rules.json', 'all_mcq.jsonl', 'chapter_list.txt', 'revision_manifest.json')]
    paths += [FREEZE, SNAP + 'source_manifest.json', 'scripts/generate_classic_historical_freeze.py', 'scripts/distill_lib.py']
    data = objects.load(PIN, paths)
    rules = json_load(data[BOOK + 'all_rules.json'])
    require(isinstance(rules, list), 'rules_not_array')
    rule_index = unique(rules, lambda r: r['id'])
    mcqs = [json.loads(line) for line in decode(data[BOOK + 'all_mcq.jsonl']).splitlines() if line.strip()]
    unique(mcqs, lambda m: m['id'])
    manifest = json_load(data[SNAP + 'source_manifest.json'])
    nums, titles = chapter_maps(manifest['chapters'])
    listed = []
    for line in decode(data[BOOK + 'chapter_list.txt']).splitlines():
        if line.strip():
            found = re.fullmatch(r'(\d+)\.\s*(.*?)\t(\S+)', line)
            require(found is not None, 'bad_chapter_line')
            listed.append({'chapter_index': int(found[1]), 'title': found[2], 'url': found[3]})
    ln, lt = chapter_maps(listed)
    require(set(ln) == set(nums) and set(lt) == set(titles), 'chapter_identity_sets')
    require(set(nums) == set(range(1, len(nums) + 1)), 'noncontiguous_chapters')
    for n, c in nums.items():
        require(norm(c['title']) == norm(ln[n]['title']) and c['url'] == ln[n]['url'], 'chapter_binding_mismatch')
    raw_paths = [SNAP + f'extracted/raw_{n:03d}.txt' for n in sorted(nums)]
    blobs = objects.load(PIN, raw_paths)
    raws = {n: read_raw(blobs[SNAP + f'extracted/raw_{n:03d}.txt'], nums[n]['extracted_text_sha256']) for n in nums}
    freeze = json_load(data[FREEZE])
    frozen_commit = freeze['frozen_at_commit']
    old_data = objects.load(frozen_commit, [BOOK + 'all_rules.json'])
    old_rules = json_load(old_data[BOOK + 'all_rules.json'])
    old_index = unique(old_rules, lambda r: r['id'])
    old_ord = {r['id']: i for i, r in enumerate(old_rules)}
    vector = freeze['books']['sanmingtonghui']['all_rules']
    require(objects.identity(frozen_commit, BOOK + 'all_rules.json')['blob_oid'] == vector['blob_oid'], 'frozen_blob_mismatch')
    require(len(old_data[BOOK + 'all_rules.json']) == vector['byte_size'], 'frozen_size_mismatch')
    require(Counter((r['id'], sha(canon(r))) for r in old_rules) == Counter((e['id'], e['sha256']) for e in vector['records']), 'frozen_vector_mismatch')
    frozen_entries = unique(vector['records'], lambda e: e['id'])
    scan, anomalies, forms = [], [], Counter()
    for ordinal, rule in enumerate(rules):
        n, form = resolve(rule['source_chapter'], nums, titles)
        forms[form] += 1
        ok = match(rule['original_text'], raws[n])
        scan.append({'id': rule['id'], 'array_index': ordinal, 'chapter_index': n,
                     'mapping_form': form, 'status': 'match' if ok else 'no_match'})
        if ok:
            continue
        rid = rule['id']
        require(rid in old_index and rid in frozen_entries, 'anomaly_not_frozen')
        old_identity(old_index[rid], frozen_entries[rid])
        require(old_index[rid] == rule, 'old_record_changed')
        raw = raws[n]
        proposal = None
        if rid in PROPOSALS:
            start, end, value, anchor = PROPOSALS[rid]
            slice_ok(raw, start, end, value)
            proposal = {'new_value': value, 'start': start, 'end': end, 'slice_verified': True,
                        'all_exact_occurrences_in_declared_raw': locations(raw, value),
                        'subject_anchor_hint': anchor, 'subject_anchor_occurrences': locations(raw, anchor),
                        'context_start': max(0, start - 200), 'context_end': min(len(raw), end + 200),
                        'context': raw[max(0, start - 200):min(len(raw), end + 200)],
                        'origin': 'historical proposal rechecked against pinned raw; not automatically discovered or approved'}
        linked = [{'jsonl_line_1based': i + 1, 'record_sha256': sha(canon(m)), 'record': m}
                  for i, m in enumerate(mcqs) if m.get('source_rule_id') == rid]
        hits = [{'chapter_index': k, 'raw_identity': objects.identity(PIN, SNAP + f'extracted/raw_{k:03d}.txt'),
                 'original_raw_spans': normalized_locations(v, rule['original_text'])}
                for k, v in sorted(raws.items()) if match(rule['original_text'], v)]
        anomalies.append({'book': 'sanmingtonghui', 'kind': 'all_rules', 'id': rid,
                          'array_index': ordinal, 'record': rule, 'record_sha256': sha(canon(rule)),
                          'aggregate_identity': objects.identity(PIN, BOOK + 'all_rules.json'),
                          'old_identity': objects.identity(frozen_commit, BOOK + 'all_rules.json'),
                          'old_array_index': old_ord[rid], 'old_record': old_index[rid],
                          'freeze_entry': frozen_entries[rid], 'target_count': 1, 'old_hash_verified': True,
                          'chapter_index': n, 'manifest_entry': nums[n], 'chapter_list_entry': ln[n],
                          'raw_identity': objects.identity(PIN, SNAP + f'extracted/raw_{n:03d}.txt'),
                          'raw_text': raw, 'declared_match': False, 'global_original_excerpt_hits': hits,
                          'original_subject_exact_occurrences': locations(raw, rule['subject']),
                          'proposal': proposal, 'linked_mcqs': linked,
                          'semantic_status': 'pending_separate_review', 'data_approval': None})
    anomalies.sort(key=lambda row: row['id'])
    passed = sum(row['status'] == 'match' for row in scan)
    require(passed + len(anomalies) == len(rules), 'accounting_mismatch')
    unresolved = [m['id'] for m in mcqs if m.get('source_rule_id') not in rule_index]
    bad = {row['id'] for row in anomalies}
    summary = {'rules': len(rules), 'mcqs': len(mcqs), 'chapters': len(nums), 'raw_read_and_hash_pass': len(raws),
               'match': passed, 'no_match': len(anomalies), 'mapping_forms': dict(forms),
               'empty_excerpt': 0, 'unmapped': 0, 'read_errors': 0, 'duplicate_ids': 0,
               'linked_mcqs_to_anomalies': sum(m.get('source_rule_id') in bad for m in mcqs),
               'unresolved_mcq_rule_ids': unresolved, 'ids': sorted(bad), 'selftests_passed': len(controls)}
    inputs = {'pin': PIN, 'tool_sha256': sha(Path(__file__).read_bytes()), 'python': sys.version,
              'git_version': decode(git('--version')).strip(), 'objects': objects.identities,
              'serialization': 'UTF-8 JSON sort_keys=True ensure_ascii=False indent=2 plus one LF',
              'record_hash': 'SHA256 UTF-8 json.dumps(full_record,sort_keys=True,ensure_ascii=False,separators=(comma,colon)); no strip',
              'mapping': 'ASCII numeric -> chapter_index; otherwise whitespace-stripped manifest title -> unique chapter_index; chapter list title and URL cross-check',
              'matching': 'nonempty excerpt; remove whitespace only; declared chapter substring',
              'coordinates': 'decoded Python Unicode character indices, zero-based half-open',
              'scope': 'pinned text binding diagnostic, not full source replay or chapter acceptance',
              'fail_closed': 'any invalid input raises before artifact writing; zero error counters only on successful complete scan',
              'proposal_policy': 'PROPOSALS are prior candidate hints; never used to select the anomaly set or force count 14'}
    return {'inputs.json': encoded(inputs), 'anomalies.json': encoded({'pin': PIN, 'rows': anomalies}),
            'raw-output/full-scan.json': encoded(scan), 'raw-output/probe-output.json': encoded(summary),
            'probe-selftest.txt': encoded(controls)}


def main():
    parser = argparse.ArgumentParser()
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--selftest', action='store_true')
    modes.add_argument('--write', action='store_true')
    modes.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.selftest:
        print(encoded(selftest()).decode(), end='')
        return
    outputs = build()
    if args.write:
        require(not any((OUT / p).exists() for p in outputs), 'output_exists_no_overwrite')
        for rel, data in outputs.items():
            path = OUT / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as f:
                f.write(data)
    else:
        for rel, data in outputs.items():
            require((OUT / rel).read_bytes() == data, 'replay_mismatch:' + rel)
    print(outputs['raw-output/probe-output.json'].decode(), end='')
    print(json.dumps({'mode': 'write' if args.write else 'verify', 'files': {p: sha(b) for p, b in outputs.items()}}, indent=2))


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
