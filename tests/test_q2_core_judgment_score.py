"""Q2 core-judgment scoring tests: agreement math, Wilson bound, missing/invalid handling."""

from __future__ import annotations

import csv
import copy
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/q2_core_judgment_score.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("q2_core_judgment_score", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def mod():
    return _load_module()


def _write_pair(tmp_path: Path, key_rows: list[dict], fill) -> tuple[Path, Path]:
    key = tmp_path / "key.csv"
    with key.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=[
            "identity_id", "birth", "system_grade", "system_grade_total",
            "system_pattern", "system_pattern_verdict", "system_yongshen", "rule_version"])
        writer.writeheader()
        writer.writerows(key_rows)
    sheet = tmp_path / "sheet.csv"
    columns = ["identity_id", "birth", "four_pillars", "day_master",
               "labeler_a_grade", "labeler_a_pattern", "labeler_a_yongshen", "labeler_a_note",
               "labeler_b_grade", "labeler_b_pattern", "labeler_b_yongshen", "labeler_b_note",
               "adjudicated_grade", "adjudicated_pattern", "adjudicated_yongshen", "adjudicated_note"]
    with sheet.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns)
        writer.writeheader()
        for row in key_rows:
            writer.writerow({"identity_id": row["identity_id"], "birth": row["birth"],
                             "four_pillars": "甲子/乙丑/丙寅/丁卯", "day_master": "丙火",
                             **fill(row)})
    return sheet, key


def _key_rows(n: int = 10) -> list[dict]:
    grades = ["身旺", "身强", "中和", "身弱"]
    patterns = ["正财格", "七杀格", "月刃格", "伤官格", "正官格"]
    yong = ["印星", "比劫", "食伤", "财星", "官星"]
    return [{
        "identity_id": f"1990-01-{i + 1:02d}T08:00|male",
        "birth": f"1990-01-{i + 1:02d} 08:00 male",
        "system_grade": grades[i % len(grades)],
        "system_grade_total": "50",
        "system_pattern": patterns[i % len(patterns)],
        "system_pattern_verdict": "成格",
        "system_yongshen": yong[i % len(yong)],
        "rule_version": "rules-v1",
    } for i in range(n)]


def _perfect(row: dict) -> dict:
    out: dict = {}
    for who in ("labeler_a", "labeler_b", "adjudicated"):
        prefix = who if who.startswith("labeler") else "adjudicated"
        out[f"{prefix}_grade"] = row["system_grade"]
        out[f"{prefix}_pattern"] = row["system_pattern"]
        out[f"{prefix}_yongshen"] = row["system_yongshen"]
        out[f"{prefix}_note"] = ""
    return out


def _wrong(row: dict) -> dict:
    filled = _perfect(row)
    filled["adjudicated_grade"] = "中和" if row["system_grade"] != "中和" else "身弱"
    filled["adjudicated_pattern"] = "杂格"
    filled["adjudicated_yongshen"] = "比劫" if row["system_yongshen"] != "比劫" else "官星"
    return filled


def test_wilson_lower_is_below_point_estimate(mod):
    assert mod.wilson_lower(10, 10) < 1.0
    assert mod.wilson_lower(10, 10) > 0.6
    assert mod.wilson_lower(0, 10) == 0.0
    assert mod.wilson_lower(0, 0) == 0.0
    assert mod.wilson_lower(95, 100) > mod.wilson_lower(90, 100)


def test_small_perfect_sample_cannot_clear_wilson_bound(mod, tmp_path):
    """20/20 = 100% but Wilson lower ~0.84 < 0.90 -> must NOT be reported as meeting."""
    key_rows = _key_rows(20)
    sheet, key = _write_pair(tmp_path, key_rows, _perfect)
    rows, key_map, _ = mod.load_rows(sheet, key)
    stats = mod.score(rows, key_map)["adjudicated"]["grade"]
    assert stats["rate"] == 1.0
    assert stats["wilson_lower"] < mod.THRESHOLD_WILSON
    assert stats["meets_threshold"] is False


def test_two_hundred_rows_at_190_hits_meets_threshold(mod, tmp_path):
    key_rows = _key_rows(200)
    first_wrong = {row["identity_id"] for row in key_rows[:10]}
    sheet, key = _write_pair(
        tmp_path, key_rows,
        lambda row: _wrong(row) if row["identity_id"] in first_wrong else _perfect(row))
    rows, key_map, _ = mod.load_rows(sheet, key)
    result = mod.score(rows, key_map)
    for dim in ("grade", "pattern", "yongshen"):
        stats = result["adjudicated"][dim]
        assert stats["scored"] == 200 and stats["hit"] == 190
        assert stats["rate"] == 0.95
        assert stats["wilson_lower"] >= mod.THRESHOLD_WILSON
        assert stats["meets_threshold"] is True
    assert result["verdict"]["all_meet"] is True


def test_one_hit_short_of_190_fails_verdict(mod, tmp_path):
    key_rows = _key_rows(200)
    wrong = {row["identity_id"] for row in key_rows[:11]}
    sheet, key = _write_pair(
        tmp_path, key_rows,
        lambda row: _wrong(row) if row["identity_id"] in wrong else _perfect(row))
    rows, key_map, _ = mod.load_rows(sheet, key)
    result = mod.score(rows, key_map)
    assert result["adjudicated"]["grade"]["hit"] == 189
    assert result["verdict"]["all_meet"] is False


def test_perfect_sheet_agrees_on_all_labelers(mod, tmp_path):
    key_rows = _key_rows(12)
    sheet, key = _write_pair(tmp_path, key_rows, _perfect)
    rows, key_map, problems = mod.load_rows(sheet, key)
    assert problems == []
    assert mod.validate(rows)["complete"] is True
    result = mod.score(rows, key_map)
    for who in ("labeler_a", "labeler_b", "adjudicated"):
        for dim in ("grade", "pattern", "yongshen"):
            assert result[who][dim]["scored"] == 12
            assert result[who][dim]["hit"] == 12
    assert result["inter_labeler"]["grade"]["rate"] == 1.0


def test_synonyms_are_normalized(mod, tmp_path):
    key_rows = _key_rows(4)
    sheet, key = _write_pair(tmp_path, key_rows, _perfect)
    rows, key_map, _ = mod.load_rows(sheet, key)
    short = {"身旺": "旺", "身强": "强", "身弱": "弱",
             "印星": "印", "比劫": "比劫", "食伤": "食伤", "财星": "财", "官星": "官"}
    sheet_rows = []
    for row in rows:
        copy = dict(row)
        copy["labeler_b_grade"] = short.get(row["adjudicated_grade"], row["adjudicated_grade"])
        copy["labeler_b_yongshen"] = short.get(row["adjudicated_yongshen"], row["adjudicated_yongshen"])
        sheet_rows.append(copy)
    result = mod.score(sheet_rows, key_map)
    assert result["labeler_b"]["yongshen"]["hit"] == 4
    assert result["labeler_b"]["grade"]["hit"] == 4


def test_undecided_is_excluded_not_wrong(mod, tmp_path):
    key_rows = _key_rows(5)
    sheet, key = _write_pair(tmp_path, key_rows, _perfect)
    rows, key_map, _ = mod.load_rows(sheet, key)
    mutated = []
    for index, row in enumerate(rows):
        copy = dict(row)
        if index == 0:
            copy["adjudicated_grade"] = mod.UNDECIDED
        mutated.append(copy)
    grade = mod.score(mutated, key_map)["adjudicated"]["grade"]
    assert grade["undecided"] == 1
    assert grade["scored"] == 4 and grade["hit"] == 4


def test_missing_and_invalid_labels_are_reported(mod, tmp_path):
    key_rows = _key_rows(3)
    sheet, key = _write_pair(tmp_path, key_rows, _perfect)
    rows, _, _ = mod.load_rows(sheet, key)
    rows[0] = dict(rows[0])
    rows[0]["labeler_a_pattern"] = ""
    rows[1] = dict(rows[1])
    rows[1]["adjudicated_yongshen"] = "土"
    validation = mod.validate(rows)
    assert validation["complete"] is False
    assert validation["missing_rows"]["labeler_a"] == 1
    assert any("adjudicated_yongshen" in issue for issue in validation["invalid_cells"])


def test_main_writes_report(mod, tmp_path):
    key_rows = _key_rows(200)
    sheet, key = _write_pair(tmp_path, key_rows, _perfect)
    out = tmp_path / "report.json"
    code = mod.main(["--sheet", str(sheet), "--key", str(key), "--out", str(out)])
    # Metrics can pass, but an unbound batch is not an admitted holdout.
    assert code == 1
    report = json.loads(out.read_text(encoding="utf-8"))
    assert report["schema"] == "q2-core-judgment-score@2"
    assert report["counts"]["sheet_rows"] == 200
    assert report["validation"]["complete"] is True
    assert report["scoring"]["verdict"]["all_meet"] is True
    assert report["admission"]["status"] == "PENDING_REVIEW"


def _replace_csv(path, rows, fieldnames=None):
    fields = fieldnames or list(rows[0])
    with path.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _score_cli(mod, tmp_path, rows, key, manifest=None, check_only=False):
    sheet = tmp_path / 'returned.csv'
    _replace_csv(sheet, rows)
    out = tmp_path / 'report.json'
    argv = ['--sheet', str(sheet), '--key', str(key), '--out', str(out)]
    if manifest:
        argv += ['--manifest', str(manifest)]
    if check_only:
        argv.append('--check-only')
    code = mod.main(argv)
    return code, json.loads(out.read_text(encoding='utf-8'))


def _bound_manifest(tmp_path, rows, key):
    manifest = tmp_path / 'manifest.json'
    manifest.write_text(json.dumps({
        'schema': 'q2-core-judgment-worklist@1', 'status': 'prepared_not_labeled',
        'selected': len(rows), 'files': {
            'key_sha256': hashlib.sha256(key.read_bytes()).hexdigest()},
        'records': [{name: row[name] for name in (
            'identity_id', 'birth', 'four_pillars', 'day_master')} for row in rows],
    }), encoding='utf-8')
    return manifest


@pytest.mark.parametrize('failure', ['missing_a', 'missing_adjudication', 'invalid', 'undecided'])
def test_incomplete_invalid_or_low_coverage_cannot_admit(mod, tmp_path, failure):
    sheet, key = _write_pair(tmp_path, _key_rows(200), _perfect)
    rows, _, _ = mod.load_rows(sheet, key)
    if failure == 'missing_a':
        rows[0]['labeler_a_grade'] = ''
    elif failure == 'missing_adjudication':
        rows[0]['adjudicated_grade'] = ''
    elif failure == 'invalid':
        rows[0]['labeler_a_grade'] = 'bad_grade'
    else:
        for row in rows[35:]:
            for dim in mod.DIMENSIONS:
                row[f'adjudicated_{dim}'] = mod.UNDECIDED
    code, report = _score_cli(mod, tmp_path, rows, key)
    assert code != 0
    assert report['admission']['status'] != 'PASS'
    assert report['scoring']['verdict']['all_meet'] is False
    if failure == 'undecided':
        assert report['scoring']['adjudicated']['grade']['scored'] == 35
        assert report['scoring']['adjudicated']['grade']['coverage'] == 0.175
        assert report['admission']['status'] == 'PENDING_REVIEW'


def test_35_perfect_is_statistically_good_but_too_small(mod, tmp_path):
    sheet, key = _write_pair(tmp_path, _key_rows(35), _perfect)
    rows, km, _ = mod.load_rows(sheet, key)
    assert mod.wilson_lower(35, 35) > 0.90
    assert mod.score(rows, km)['verdict']['all_meet'] is False
    code, report = _score_cli(mod, tmp_path, rows, key)
    assert code == 1
    assert report['admission']['status'] == 'INSUFFICIENT_SAMPLE'


@pytest.mark.parametrize('failure', ['duplicate_sheet', 'duplicate_key', 'unknown_id', 'bad_header'])
def test_bad_input_leaves_error_report_instead_of_green_or_traceback(mod, tmp_path, failure):
    sheet, key = _write_pair(tmp_path, _key_rows(200), _perfect)
    rows, _, _ = mod.load_rows(sheet, key)
    if failure == 'duplicate_sheet':
        rows = [copy.deepcopy(rows[0]) for _ in rows]
    elif failure == 'duplicate_key':
        with key.open(encoding='utf-8-sig') as stream:
            kr = list(csv.DictReader(stream))
        conflict = {**kr[0], 'system_grade': '身弱'}
        _replace_csv(key, [conflict] + kr)
    elif failure == 'unknown_id':
        rows[0]['identity_id'] = 'unknown-id'
    else:
        del rows[0]['identity_id']
        rows = [{k: v for k, v in r.items() if k != 'identity_id'} for r in rows]
    code, report = _score_cli(mod, tmp_path, rows, key)
    assert code == 2
    assert report['identity_problems']
    assert report['admission']['status'] == 'INPUT_ERROR'


@pytest.mark.parametrize('failure', ['chart_changed', 'key_changed', 'manifest_duplicates'])
def test_manifest_binds_immutable_chart_and_prediction_bytes(mod, tmp_path, failure):
    sheet, key = _write_pair(tmp_path, _key_rows(200), _perfect)
    rows, _, _ = mod.load_rows(sheet, key)
    manifest = _bound_manifest(tmp_path, rows, key)
    if failure == 'chart_changed':
        rows[0]['four_pillars'] = '甲子/甲子/甲子/甲子'
    elif failure == 'key_changed':
        with key.open('ab') as stream:
            stream.write(b'\n')
    else:
        doc = json.loads(manifest.read_text(encoding='utf-8'))
        doc['records'][1] = doc['records'][0]
        manifest.write_text(json.dumps(doc), encoding='utf-8')
    code, report = _score_cli(mod, tmp_path, rows, key, manifest)
    assert code == 2
    assert report['admission']['status'] == 'INPUT_ERROR'


def test_bound_perfect_batch_is_ready_for_review_not_final_acceptance(mod, tmp_path):
    sheet, key = _write_pair(tmp_path, _key_rows(200), _perfect)
    rows, _, _ = mod.load_rows(sheet, key)
    code, report = _score_cli(mod, tmp_path, rows, key, _bound_manifest(tmp_path, rows, key))
    assert code == 0
    assert report['admission']['status'] == 'READY_FOR_REVIEW'
    assert report['admission']['final_acceptance'] is False
    assert 'holdout_eligibility' in report['admission']['external_review_required']


def test_check_only_blank_sheet_is_incomplete(mod, tmp_path):
    sheet, key = _write_pair(tmp_path, _key_rows(2), lambda r: {})
    rows, _, _ = mod.load_rows(sheet, key)
    code, report = _score_cli(mod, tmp_path, rows, key, check_only=True)
    assert code == 1
    assert report['validation']['complete'] is False
    assert 'scoring' not in report


def test_duplicate_header_is_rejected(mod, tmp_path):
    sheet, key = _write_pair(tmp_path, _key_rows(200), _perfect)
    raw = sheet.read_text(encoding='utf-8-sig')
    sheet.write_text(raw.replace('identity_id,birth', 'identity_id,identity_id', 1), encoding='utf-8-sig')
    _, _, problems = mod.load_rows(sheet, key)
    assert problems


def test_unknown_pattern_is_invalid_not_a_new_rubric(mod, tmp_path):
    sheet, key = _write_pair(tmp_path, _key_rows(200), _perfect)
    rows, _, _ = mod.load_rows(sheet, key)
    rows[0]['adjudicated_pattern'] = '结果出来后新发明格'
    code, report = _score_cli(mod, tmp_path, rows, key)
    assert code == 1
    assert report['validation']['invalid_cells']
    assert report['scoring']['adjudicated']['pattern']['invalid'] == 1


def test_missing_input_still_leaves_input_error_report(mod, tmp_path):
    out = tmp_path / 'report.json'
    code = mod.main(['--sheet', str(tmp_path / 'missing.csv'), '--out', str(out)])
    assert code == 2
    assert json.loads(out.read_text(encoding='utf-8'))['admission']['status'] == 'INPUT_ERROR'


def test_existing_report_is_preserved(mod, tmp_path):
    sheet, key = _write_pair(tmp_path, _key_rows(200), _perfect)
    out = tmp_path / 'report.json'
    out.write_bytes(b'original evidence')
    code = mod.main(['--sheet', str(sheet), '--key', str(key), '--out', str(out)])
    assert code == 2
    assert out.read_bytes() == b'original evidence'


@pytest.mark.parametrize('bad_doc', [[], {'schema': 'wrong'},
                                    {'schema': 'q2-core-judgment-worklist@1', 'records': [1]}])
def test_malformed_manifest_is_machine_readable_error(mod, tmp_path, bad_doc):
    sheet, key = _write_pair(tmp_path, _key_rows(200), _perfect)
    rows, _, _ = mod.load_rows(sheet, key)
    manifest = tmp_path / 'bad.json'
    manifest.write_text(json.dumps(bad_doc), encoding='utf-8')
    code, report = _score_cli(mod, tmp_path, rows, key, manifest)
    assert code == 2
    assert report['admission']['status'] == 'INPUT_ERROR'
