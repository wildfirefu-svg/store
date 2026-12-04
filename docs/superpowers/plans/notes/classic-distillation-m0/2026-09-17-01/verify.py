"""Separate read-only reconstruction, using pinned production pure hash functions.

--record exclusively creates raw-output/independent-check.json; otherwise reads only.
This is a second implementation by the same agent, not an independent human signoff.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = Path('G:/project/agent')


def check(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def git(*args, data=None):
    result = subprocess.run(['git', '--no-optional-locks', '-C', str(ROOT), *args],
                            input=data, capture_output=True, timeout=90)
    check(result.returncode == 0, result.stderr.decode(errors='replace'))
    return result.stdout


def main():
    inputs = json.loads((OUT / 'inputs.json').read_bytes())
    pin = inputs['pin']
    identities = inputs['objects']
    check(digest((OUT / 'probe.py').read_bytes()) == inputs['tool_sha256'], 'probe_identity')
    trees = {}
    for commit in {i['commit'] for i in identities.values()}:
        entries = git('ls-tree', '-r', '-z', commit).split(b'\0')
        trees[commit] = {e.split(b'\t', 1)[1].decode(): e.split(b'\t', 1)[0].split()[2].decode()
                         for e in entries if e}
    keys = sorted(identities)
    stream = git('cat-file', '--batch', data=''.join(identities[k]['blob_oid'] + '\n' for k in keys).encode())
    cursor, blobs = 0, {}
    for key in keys:
        entry = identities[key]
        check(trees[entry['commit']][entry['path']] == entry['blob_oid'], 'tree_binding')
        nl = stream.index(b'\n', cursor)
        oid, kind, count = stream[cursor:nl].split()
        count = int(count)
        content = stream[nl + 1:nl + 1 + count]
        check(kind == b'blob' and oid.decode() == entry['blob_oid'], 'blob_binding')
        check(len(content) == entry['bytes'] and digest(content) == entry['sha256'], 'content_identity')
        check(stream[nl + 1 + count:nl + 2 + count] == b'\n', 'batch_separator')
        cursor = nl + 2 + count
        blobs[key] = content
    check(cursor == len(stream), 'batch_end')

    def read(path, commit=pin):
        return blobs[commit + ':' + path]

    def normalized(s):
        return ''.join(s.split())

    book = 'knowledge_base/classic_texts/sanmingtonghui/'
    source_path = next(v['path'] for v in identities.values() if v['path'].endswith('/source_manifest.json'))
    source = json.loads(read(source_path))
    chapters = source['chapters']
    numbers = [x['chapter_index'] for x in chapters]
    titles = [normalized(x['title']) for x in chapters]
    check(len(numbers) == len(set(numbers)) == len(set(titles)), 'chapter_duplicates')
    raws = {}
    for ch in chapters:
        path = source_path.removesuffix('source_manifest.json') + f'extracted/raw_{ch["chapter_index"]:03d}.txt'
        content = read(path)
        check(digest(content) == ch['extracted_text_sha256'], 'manifest_raw_hash')
        raws[ch['chapter_index']] = content.decode('utf-8')
    rules = json.loads(read(book + 'all_rules.json'))
    check(len({r['id'] for r in rules}) == len(rules), 'rule_id_duplicates')
    computed_scan = []
    for i, r in enumerate(rules):
        value = normalized(r['source_chapter'])
        if value.isascii() and value.isdecimal():
            ch = int(value)
            form = 'numeric'
        else:
            found = [x['chapter_index'] for x in chapters if normalized(x['title']) == value]
            check(len(found) == 1, 'nonunique_title')
            ch, form = found[0], 'title'
        check(ch in raws and bool(normalized(r['original_text'])), 'missing_or_empty')
        ok = normalized(r['original_text']) in normalized(raws[ch])
        computed_scan.append({'id': r['id'], 'array_index': i, 'chapter_index': ch,
                              'mapping_form': form, 'status': 'match' if ok else 'no_match'})
    check(computed_scan == json.loads((OUT / 'raw-output/full-scan.json').read_bytes()), 'independent_full_scan')
    anomaly_file = OUT / 'anomalies.json'
    rows = json.loads(anomaly_file.read_bytes())['rows']
    check({r['id'] for r in rows} == {r['id'] for r in computed_scan if r['status'] == 'no_match'}, 'anomaly_set')
    freeze_path = next(v['path'] for v in identities.values() if v['path'].endswith('historical-record-freeze.json'))
    freeze = json.loads(read(freeze_path))
    old = json.loads(read(book + 'all_rules.json', freeze['frozen_at_commit']))
    mcqs = [json.loads(x) for x in read(book + 'all_mcq.jsonl').decode().splitlines() if x.strip()]

    # Extract only the three reviewed pure function definitions. No module imports or top-level execution.
    producer = ast.parse(read('scripts/generate_classic_historical_freeze.py').decode())
    names = {'_canonical', '_sha256_bytes', '_record_entry'}
    nodes = [n for n in producer.body if isinstance(n, ast.FunctionDef) and n.name in names]
    check({n.name for n in nodes} == names, 'production_hash_functions_missing')
    namespace = {'json': json, 'hashlib': hashlib}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), '<pinned-pure-hash-functions>', 'exec'), namespace)
    record_entry = namespace['_record_entry']
    target_vector = freeze['books']['sanmingtonghui']['all_rules']['records']
    check(Counter((r['id'], record_entry(r)['sha256']) for r in old) ==
          Counter((r['id'], r['sha256']) for r in target_vector), 'production_frozen_hash_parity')
    for row in rows:
        record = rules[row['array_index']]
        check(record == row['record'] == old[row['old_array_index']] == row['old_record'], 'full_old_object')
        check(record_entry(record)['sha256'] == row['record_sha256'] == row['freeze_entry']['sha256'], 'production_row_hash')
        raw = raws[row['chapter_index']]
        check(raw == row['raw_text'], 'embedded_raw')
        p = row['proposal']
        if p:
            check(0 <= p['start'] < p['end'] <= len(raw) and raw[p['start']:p['end']] == p['new_value'], 'candidate_slice')
            occurrences = [[m.start(), m.start() + len(p['new_value'])]
                           for m in re.finditer('(?=' + re.escape(p['new_value']) + ')', raw)]
            check(occurrences == p['all_exact_occurrences_in_declared_raw'], 'all_occurrences')
        expected_mcqs = [(i + 1, m) for i, m in enumerate(mcqs) if m.get('source_rule_id') == row['id']]
        check([(m['jsonl_line_1based'], m['record']) for m in row['linked_mcqs']] == expected_mcqs, 'mcq_association')
        for m in row['linked_mcqs']:
            check(record_entry(m['record'])['sha256'] == m['record_sha256'], 'mcq_hash')
    result = {'scope': 'same-agent separate implementation; no semantic or independent reviewer approval',
              'result': 'PASS', 'verified_objects': len(blobs), 'full_scan_count': len(computed_scan),
              'anomaly_count': len(rows), 'anomalies_sha256': digest(anomaly_file.read_bytes()),
              'production_frozen_records_hash_verified': len(old),
              'verifier_sha256': digest(Path(__file__).read_bytes())}
    output = (json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + '\n').encode()
    if '--record' in sys.argv:
        with (OUT / 'raw-output/independent-check.json').open('xb') as f:
            f.write(output)
    print(output.decode(), end='')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
