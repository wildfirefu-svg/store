"""Build an approval DRAFT only. No production mutation or migration entrypoint."""
from __future__ import annotations

import ast
import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIN = '8902635f5b33c37606cc0dd0ced60077af1dbbd4'
PACKAGE = 'fd8ffcf15f04312aabf363dca4f0cee7403a617bf56781825de439a8e39b8139'
ANOMALIES = 'd320ece7dff88d9b28ec7f257992bf3521a8f22cc8615fe0ce14ae46953b0098'
RULES = ['smth_241_014', 'smth_257_005', 'smth_257_006', 'smth_257_015',
         'smth_258_013', 'smth_258_017', 'smth_259_018', 'smth_283_011', 'smth_302_006']
MCQS = {
    'smth_160_mcq_0005': ('A', '选项B准确反映了这一规则。', '选项A准确反映了这一规则。'),
    'smth_258_mcq_0016': ('B', '故答案为C。', '故答案为B。'),
    'smth_302_mcq_0006': ('C', '故以B为正确。', '故以C为正确。'),
}
HOLDS = {
    'smth_160_005': 'exceptions_and_condition_scope',
    'smth_257_004': 'autumn_disease_clause_scope',
    'smth_296_014': 'source_subject_day_vs_hour',
    'smth_367_035': 'missing_body_strength_condition',
    'smth_381_004': 'unsupported_day_pillar_examples_and_interpretation',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def canonical(record):
    return json.dumps(record, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()


def main():
    require(sys.argv[1:] in (['--write'], ['--verify']), 'usage: --write|--verify')
    require(sha((HERE / 'package-files.json').read_bytes()) == PACKAGE, 'package identity')
    require(sha((HERE / 'anomalies.json').read_bytes()) == ANOMALIES, 'anomalies identity')
    for item in json.loads((HERE / 'package-files.json').read_bytes()):
        b = (HERE / item['path']).read_bytes()
        require(len(b) == item['bytes'] and sha(b) == item['sha256'], 'sealed member drift')
    rows = json.loads((HERE / 'anomalies.json').read_bytes())['rows']
    index = {row['id']: row for row in rows}
    require(len(index) == len(rows) and set(index) == set(RULES) | set(HOLDS), 'partition')
    require(not set(RULES) & set(HOLDS), 'overlap')
    p = subprocess.run(['git', '--no-optional-locks', '-C', 'G:/project/agent', 'show',
                        PIN + ':scripts/distill_lib.py'], capture_output=True, timeout=60)
    require(p.returncode == 0, p.stderr.decode(errors='replace'))
    expected = json.loads((HERE / 'inputs.json').read_bytes())['objects'][PIN + ':scripts/distill_lib.py']
    require(sha(p.stdout) == expected['sha256'], 'key producer identity')
    funcs = [node for node in ast.parse(p.stdout.decode()).body
             if isinstance(node, ast.FunctionDef) and node.name == '_canonical_key']
    require(len(funcs) == 1, 'key producer missing')
    ns = {'json': json, 'hashlib': hashlib}
    exec(compile(ast.Module(body=funcs, type_ignores=[]), '<pinned-pure-key-function>', 'exec'), ns)
    candidates, mcq_candidates = [], []
    for rid in RULES:
        row = index[rid]
        old = row['record']
        require(sha(canonical(old)) == row['record_sha256'] == row['freeze_entry']['sha256'], 'old rule hash')
        proposal = row['proposal']
        value = proposal['new_value']
        require(row['raw_text'][proposal['start']:proposal['end']] == value and value.strip(), 'basis')
        new = copy.deepcopy(old)
        new['original_text'] = value
        new['canonical_key'] = ns['_canonical_key'](new)
        changed = sorted(k for k in old.keys() | new.keys() if old.get(k) != new.get(k))
        require(set(changed) <= {'original_text', 'canonical_key'} and 'original_text' in changed, 'rule whitelist')
        candidates.append({'id': rid, 'kind': 'rule', 'status': 'DRAFT_NOT_APPROVED',
            'path': row['aggregate_identity']['path'], 'base_array_index': row['array_index'],
            'old_record': old, 'candidate_record': new,
            'old_record_sha256': row['record_sha256'], 'candidate_record_sha256': sha(canonical(new)),
            'fields': {k: {'old': old[k], 'new': new[k]} for k in ('original_text', 'canonical_key')},
            'actual_changed_fields': changed,
            'basis': {**row['raw_identity'], 'start': proposal['start'], 'end': proposal['end']},
            'subject_anchor_hint': proposal['subject_anchor_hint'],
            'semantic_evidence': 'sealed disposition.md row ' + rid,
            'linked_mcq_ids': [x['record']['id'] for x in row['linked_mcqs']],
            'blockers': ['semantic_review_and_exact_value_approval', 'M1_qualified_toolchain',
                         'consumer_coupling_and_historical_compatibility_checks'],
            'data_approval': None})
    for row in rows:
        for linked in row['linked_mcqs']:
            old = linked['record']
            if old['id'] not in MCQS:
                continue
            answer, old_text, new_text = MCQS[old['id']]
            require(old['answer'] == answer and old['explanation'].count(old_text) == 1, 'MCQ precondition')
            require(sha(canonical(old)) == linked['record_sha256'], 'MCQ old hash')
            new = copy.deepcopy(old)
            new['explanation'] = old['explanation'].replace(old_text, new_text, 1)
            changed = [k for k in old if old[k] != new[k]]
            require(changed == ['explanation'], 'MCQ whitelist')
            mcq_candidates.append({'id': old['id'], 'kind': 'mcq', 'status': 'DRAFT_UNSUPPORTED_BY_RULE_AMENDMENT',
                'path': 'knowledge_base/classic_texts/sanmingtonghui/all_mcq.jsonl',
                'base_jsonl_line_1based': linked['jsonl_line_1based'], 'linked_rule_id': row['id'],
                'old_record': old, 'candidate_record': new,
                'old_record_sha256': linked['record_sha256'], 'candidate_record_sha256': sha(canonical(new)),
                'fields': {'explanation': {'old': old['explanation'], 'new': new['explanation']}},
                'replacement': {'old': old_text, 'new': new_text, 'count': 1},
                'unchanged_answer': answer, 'actual_changed_fields': changed,
                'legacy_consistency_flag_is_not_new_attestation': True,
                'blockers': ['separate_MCQ_revision_contract', 'flag_semantics_decision',
                             'linked_rule_semantics_review', 'exact_field_value_approval'], 'data_approval': None})
    require(len(candidates) == 9 and len(mcq_candidates) == 3, 'candidate counts')
    draft = {'artifact_type': 'approval_draft_not_revision_manifest', 'draft_version': '1.0',
             'status': 'DRAFT_NOT_APPROVED', 'pin': PIN, 'evidence_package_sha256': PACKAGE,
             'anomalies_sha256': ANOMALIES, 'builder_sha256': sha(Path(__file__).read_bytes()),
             'canonical_key_producer': expected, 'rules': candidates, 'mcqs': mcq_candidates,
             'held_rules': [{'id': rid, 'reason': reason, 'status': 'HOLD_NO_DATA_CHANGE',
                             'old_record_sha256': index[rid]['record_sha256'], 'data_approval': None}
                            for rid, reason in HOLDS.items()],
             'limits': ['not a manifest 1.1 instance', 'no T/R/C/V authorization',
                        'MCQ 3 is orthogonal to the 9/5 rule partition',
                        'candidate hashes identify proposed objects, not approved or accepted objects']}
    data = (json.dumps(draft, sort_keys=True, ensure_ascii=False, indent=2) + '\n').encode()
    outputs = {'pending-approval-v1.json': data,
               'pending-approval-v1.sha256': (sha(data) + '  pending-approval-v1.json\n').encode()}
    if sys.argv[1] == '--write':
        require(not any((HERE / name).exists() for name in outputs), 'refuse overwrite')
        for name, content in outputs.items():
            with (HERE / name).open('xb') as f:
                f.write(content)
    else:
        for name, content in outputs.items():
            require((HERE / name).read_bytes() == content, 'draft replay mismatch:' + name)
    print(json.dumps({'result': 'PASS', 'draft_sha256': sha(data), 'rules': 9, 'mcqs': 3, 'held_rules': 5,
                      'production_writes': 0, 'approved_entries': 0}, ensure_ascii=False))


if __name__ == '__main__':
    main()
