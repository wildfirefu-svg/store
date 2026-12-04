"""kimi review v3: mechanical identity + evidence-pointer export from sealed evidence.

Reads only the sealed evidence files (anomalies.json, pending-approval-v1.json,
package-files.json) in this directory and writes kimi-review-v3-export.json.
Contains no semantic verdicts; those live in kimi-review-v3-report.md.
Fail-closed: any mismatch raises before writing.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canon(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode('utf-8')


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def locate(raw: str, phrase: str):
    hits = [[i, i + len(phrase)] for i in range(len(raw)) if raw.startswith(phrase, i)]
    require(bool(hits), 'phrase_not_found:' + phrase[:12])
    for s, e in hits:
        require(raw[s:e] == phrase, 'slice_mismatch:' + phrase[:12])
    return hits


def main():
    require(sha((HERE / 'package-files.json').read_bytes()) ==
            'fd8ffcf15f04312aabf363dca4f0cee7403a617bf56781825de439a8e39b8139', 'package identity')
    anom_bytes = (HERE / 'anomalies.json').read_bytes()
    draft_bytes = (HERE / 'pending-approval-v1.json').read_bytes()
    require(sha(anom_bytes) == 'd320ece7dff88d9b28ec7f257992bf3521a8f22cc8615fe0ce14ae46953b0098', 'anomalies identity')
    require(sha(draft_bytes) == '13d10d3f43e194e07808659a0d83176ab64f85294829e491550344519964b723', 'draft identity')
    rows = {r['id']: r for r in json.loads(anom_bytes)['rows']}
    draft = json.loads(draft_bytes)

    # Evidence phrases per rule item; every phrase is located in the row's embedded raw_text.
    phrases = {
        'smth_241_014': ['癸未日辛酉时，春贫，夏先难后易，秋吉，冬贵'],
        'smth_257_005': ['乙丑日丁丑时，秋生有权；主带疾；夏吉，冬平；春旺，贵寿。', '主带疾'],
        'smth_257_006': ['乙丑日丁丑时，秋生有权；主带疾；夏吉，冬平；春旺，贵寿。',
                         '乙未日丁丑时，辰戌丑未月，富。春寿长，秋名利，夏贫下，冬平常，申年月，武职三品。',
                         '冬平'],
        'smth_257_015': ['乙未日丁丑时，辰戌丑未月，富。春寿长，秋名利，夏贫下，冬平常，申年月，武职三品。'],
        'smth_258_013': ['乙酉日戊寅时，春生富，夏平、秋贵、寿促，冬吉。',
                         '乙未日戊寅时，春生有寿。秋贵显。夏平常，冬反复。'],
        'smth_258_017': ['乙亥日戊寅时，春吉，夏劳力，秋冬贵。'],
        'smth_259_018': ['乙巳日己卯时，春孤贫，夏平，秋带疾，冬贵。',
                         '乙卯日己卯时高，春生旺，为僧道，富足。夏平常',
                         '夏平'],
        'smth_283_011': ['丁酉日癸卯时，日时俱坐贵，最吉。春夏身旺，化鬼为官；秋冬身衰，勤苦。',
                         '若有倚托救助及身旺月，化鬼为官，吉'],
        'smth_302_006': ['戊辰日壬戌时，时日并冲，忧伤妻子，如土厚地方，大贵。'],
        'smth_160_005': ['阳刃冲合岁君，勃然祸至', '中间亦要详辨', '命旺秉气深厚',
                         '天月德及赦文解救', '亦无大咎', '其祸减半论', '日干无气，时逢阳刃不为凶'],
        'smth_257_004': ['乙丑日丁丑时，秋生有权；主带疾；夏吉，冬平；春旺，贵寿。', '主带疾'],
        'smth_296_014': ['戊申时丙辰时', '辰戌丑未月，贵'],
        'smth_367_035': ['财临旺地人多福，官遇长生命必荣', '二者必须身旺，方主有福荣贵'],
        'smth_381_004': ['干与支同，损财伤妻；岁运一类，破弃祖基。'],
    }

    rule_cands = {c['id']: c for c in draft['rules']}
    mcq_cands = {c['id']: c for c in draft['mcqs']}
    holds = {h['id']: h for h in draft['held_rules']}
    order_rules = ['smth_241_014', 'smth_257_005', 'smth_257_006', 'smth_257_015', 'smth_258_013',
                   'smth_258_017', 'smth_259_018', 'smth_283_011', 'smth_302_006']
    order_mcqs = ['smth_160_mcq_0005', 'smth_258_mcq_0016', 'smth_302_mcq_0006']
    order_holds = ['smth_160_005', 'smth_257_004', 'smth_296_014', 'smth_367_035', 'smth_381_004']

    items = []
    for rid in order_rules:
        row, cand = rows[rid], rule_cands[rid]
        require(sha(canon(row['record'])) == row['record_sha256'] == cand['old_record_sha256'], 'old hash:' + rid)
        require(sha(canon(cand['candidate_record'])) == cand['candidate_record_sha256'], 'new hash:' + rid)
        raw = row['raw_text']
        p = row['proposal']
        require(raw[p['start']:p['end']] == p['new_value'], 'candidate slice:' + rid)
        items.append({
            'id': rid, 'kind': 'rule', 'track': 'R9',
            'old_record_sha256': cand['old_record_sha256'],
            'candidate_record_sha256': cand['candidate_record_sha256'],
            'old_original_text': cand['fields']['original_text']['old'],
            'candidate_original_text': cand['fields']['original_text']['new'],
            'declared_chapter_index': row['chapter_index'],
            'raw_path': row['raw_identity']['path'], 'raw_sha256': row['raw_identity']['sha256'],
            'candidate_span': [p['start'], p['end']],
            'evidence_phrases': {ph: locate(raw, ph) for ph in phrases[rid]},
            'linked_mcqs': [{'id': m['record']['id'], 'record_sha256': m['record_sha256'],
                             'jsonl_line_1based': m['jsonl_line_1based']} for m in row['linked_mcqs']],
        })
    for mid in order_mcqs:
        cand = mcq_cands[mid]
        row = rows[cand['linked_rule_id']]
        require(sha(canon(cand['old_record'])) == cand['old_record_sha256'], 'mcq old:' + mid)
        require(sha(canon(cand['candidate_record'])) == cand['candidate_record_sha256'], 'mcq new:' + mid)
        linked_old = row['record_sha256']
        linked_new = rule_cands[cand['linked_rule_id']]['candidate_record_sha256'] if cand['linked_rule_id'] in rule_cands else None
        items.append({
            'id': mid, 'kind': 'mcq', 'track': 'Q3',
            'old_record_sha256': cand['old_record_sha256'],
            'candidate_record_sha256': cand['candidate_record_sha256'],
            'replacement': cand['replacement'],
            'linked_rule_id': cand['linked_rule_id'],
            'linked_rule_old_sha256': linked_old,
            'linked_rule_candidate_sha256': linked_new,
            'base_jsonl_line_1based': cand['base_jsonl_line_1based'],
        })
    for rid in order_holds:
        row = rows[rid]
        require(holds[rid]['old_record_sha256'] == row['record_sha256'], 'hold hash:' + rid)
        raw = row['raw_text']
        items.append({
            'id': rid, 'kind': 'rule', 'track': 'H5',
            'old_record_sha256': row['record_sha256'], 'candidate_record_sha256': None,
            'declared_chapter_index': row['chapter_index'],
            'raw_path': row['raw_identity']['path'], 'raw_sha256': row['raw_identity']['sha256'],
            'evidence_phrases': {ph: locate(raw, ph) for ph in phrases[rid]},
            'linked_mcqs': [{'id': m['record']['id'], 'record_sha256': m['record_sha256'],
                             'jsonl_line_1based': m['jsonl_line_1based']} for m in row['linked_mcqs']],
        })

    export = {
        'artifact_type': 'kimi_review_v3_mechanical_export', 'export_version': '1.0',
        'reviewer': {'actor_id': 'kimi', 'actor_kind': 'ai_agent'},
        'pin': draft['pin'],
        'evidence_package_sha256': draft['evidence_package_sha256'],
        'anomalies_sha256': draft['anomalies_sha256'],
        'candidate_list_sha256': sha(draft_bytes),
        'generator_sha256': sha(Path(__file__).read_bytes()),
        'hash_rule': 'SHA256 of compact canonical JSON of the full record; values re-exported from sealed files, never hand-copied',
        'coordinate_rule': 'decoded Unicode character indices, zero-based half-open, into raw_path text',
        'note': 'mechanical identities and evidence pointers only; semantic verdicts are in kimi-review-v3-report.md',
        'items': items,
    }
    require([i['id'] for i in items] == order_rules + order_mcqs + order_holds, 'item order')
    out = (json.dumps(export, sort_keys=True, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    target = HERE / 'kimi-review-v3-export.json'
    require(not target.exists(), 'refuse overwrite')
    with target.open('xb') as f:
        f.write(out)
    print(json.dumps({'result': 'PASS', 'export_sha256': sha(out), 'items': len(items)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
