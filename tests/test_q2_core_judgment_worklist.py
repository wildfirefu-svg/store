"""Q2 core-judgment worklist tests: blind sheet, key isolation, determinism, condition identity."""

from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/q2_core_judgment_worklist.py"


def _load_module():
    spec = importlib.util.spec_from_file_location("q2_core_judgment_worklist", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def mod():
    return _load_module()


def _pool(*items):
    return {"schema": "q2-extra-identity-pool@1", "count": len(items), "items": list(items)}


def _item(year, month, day, hour=12, minute=0, gender="male", source="tests/case_db.json", place=None):
    item = {"year": year, "month": month, "day": day, "hour": hour,
            "minute": minute, "gender": gender, "source": source, "note": ""}
    if place is not None:
        item["place"] = place
    return item


def test_identity_key_is_stable_gender_sensitive_and_place_bearing(mod):
    a = mod.identity_key(_item(1990, 5, 12, 8, 30, "male"))
    b = mod.identity_key(_item(1990, 5, 12, 8, 30, "MALE"))
    c = mod.identity_key(_item(1990, 5, 12, 8, 30, "female"))
    assert a == b and a != c
    assert a.startswith("1990-05-12T08:30|male|")
    assert a.count("|") == 2


def test_build_worklist_filters_domain_and_dedupes(mod):
    pool = _pool(
        _item(1328, 10, 21),           # out of supported domain
        _item(1899, 12, 31),           # out of supported domain
        _item(1900, 1, 1),             # boundary, kept
        _item(1900, 1, 1),             # duplicate identity
        _item(2100, 12, 31),           # boundary, kept
        _item(2101, 1, 1),             # out of supported domain
    )
    work = mod.build_worklist(pool, n=2, seed=1)
    assert work["pool_items"] == 6
    assert work["pool_in_domain"] == 3  # 1900-01-01 (twice) and 2100-12-31
    assert work["pool_charts_unique"] == 2
    assert work["computed_ok"] == 2
    assert work["charts_unique_computed"] == 2
    assert work["underfilled"] is False
    ids = [r["identity_id"] for r in work["records"]]
    assert ids == sorted(ids)


def test_same_birth_across_genders_is_one_chart(mod):
    """Q2 needs >=200 *independent charts*; a gender variant is the same natal chart."""
    pool = _pool(
        _item(1989, 12, 25, 8, 0, "female", place="Beijing"),
        _item(1989, 12, 25, 8, 0, "male", place="Beijing"),      # same chart
        _item(1989, 12, 25, 8, 0, "male", source="data/celebrity_cases.json", place="Beijing"),
    )
    work = mod.build_worklist(pool, n=10, seed=5)
    assert work["sampled"] == 1
    assert work["computed_ok"] == 1
    assert work["charts_unique_computed"] == 1
    assert mod.chart_key(_item(1989, 12, 25, 8, 0, "female", place="Beijing")) == mod.chart_key(
        _item(1989, 12, 25, 8, 0, "male", place="Beijing"))


def test_place_alias_collapses_but_distinct_places_keep_distinct_ids(mod):
    """Beijing / 北京 are one computation condition; 北京 / 上海 are two, with distinct ids."""
    beijing = mod.chart_key(_item(1989, 12, 25, 8, 0, "male", place="Beijing"))
    beijing_cn = mod.chart_key(_item(1989, 12, 25, 8, 0, "male", place="北京"))
    shanghai = mod.chart_key(_item(1989, 12, 25, 8, 0, "male", place="上海"))
    assert beijing == beijing_cn
    assert beijing != shanghai

    pool = _pool(
        _item(1989, 12, 25, 8, 0, "male", place="Beijing"),
        _item(1989, 12, 25, 8, 0, "female", place="北京"),   # alias of the same condition
        _item(1989, 12, 25, 8, 0, "male", place="上海"),     # genuinely different condition
    )
    work = mod.build_worklist(pool, n=10, seed=5)
    assert work["sampled"] == 2
    assert work["charts_unique_sampled"] == 2
    ids = [r["identity_id"] for r in work["records"]]
    assert len(ids) == len(set(ids)) == 2
    assert {i.rsplit("|", 1)[1] for i in ids} == {mod.resolve_place("Beijing")["label"],
                                                  mod.resolve_place("上海")["label"]}


def test_unsupported_place_is_rejected_not_silently_uncorrected(mod):
    work = mod.build_worklist(_pool(_item(1990, 1, 1, 10, 0, place="Atlantis")), n=5, seed=1)
    assert work["computed_ok"] == 0
    assert work["rejected"] and "place_unsupported" in work["rejected"][0]["reason"]
    assert work["underfilled"] is True


def test_compute_failure_is_not_counted_as_delivered(mod):
    """A chart that fails to compute must not inflate charts_unique/selected."""
    pool = _pool(_item(1989, 12, 25, 8, 0, "male"), _item(1989, 12, 25, 9, 0, "male", place="Atlantis"))
    work = mod.build_worklist(pool, n=2, seed=1)
    assert work["rejected"] and work["computed_ok"] == 1
    assert work["charts_unique_computed"] == 1
    assert work["underfilled"] is True
    assert work["shortfall"] == 1

    bad_day = _pool(_item(1989, 12, 25, 8, 0, "male"), _item(1989, 12, 32, 8, 0, "male"))
    work = mod.build_worklist(bad_day, n=2, seed=1)
    assert work["computed_failed"] == 1
    assert work["computed_ok"] == 1
    assert work["charts_unique_computed"] == 1
    assert work["charts_unique_sampled"] == 2
    assert work["underfilled"] is True
    assert work["skipped"][0]["stage"] == "compute"


def test_selection_is_deterministic_for_seed(mod):
    pool = _pool(*[_item(1950 + i, 1, 1, i % 24, 0, "male" if i % 2 else "female") for i in range(30)])
    first = [r["identity_id"] for r in mod.build_worklist(pool, n=10, seed=7)["records"]]
    second = [r["identity_id"] for r in mod.build_worklist(pool, n=10, seed=7)["records"]]
    other = [r["identity_id"] for r in mod.build_worklist(pool, n=10, seed=8)["records"]]
    assert first == second
    assert first != other
    assert len(first) == 10


def test_sheet_is_blind_and_key_holds_system_values(mod, tmp_path):
    pool = _pool(*[_item(1970 + i, 6, 15, 10, 0, "male") for i in range(3)])
    work = mod.build_worklist(pool, n=3, seed=3)
    sheet, key = tmp_path / "sheet.csv", tmp_path / "key.csv"
    mod.write_sheet(work["records"], sheet)
    mod.write_key(work["records"], key)

    sheet_rows = list(csv.DictReader(sheet.open(encoding="utf-8-sig")))
    key_rows = list(csv.DictReader(key.open(encoding="utf-8-sig")))
    assert len(sheet_rows) == len(key_rows) == 3
    assert list(sheet_rows[0]) == list(mod.SHEET_COLUMNS)
    assert "place" in sheet_rows[0] and sheet_rows[0]["place"]
    # no system judgment leaks into the blind sheet
    for row in sheet_rows:
        for column in ("labeler_a_grade", "labeler_a_pattern", "labeler_a_yongshen",
                       "labeler_b_grade", "adjudicated_grade"):
            assert row[column] == ""
        assert row["four_pillars"] and row["four_pillars"] != "None/None/None/None"
        assert "/" in row["four_pillars"] and row["day_master"]
    # key carries the reference values for the adjudicator
    for row in key_rows:
        assert row["system_grade"]
        assert row["system_pattern"]
        assert row["rule_version"]
    assert {r["identity_id"] for r in sheet_rows} == {r["identity_id"] for r in key_rows}


def test_place_provenance_distinguishes_default_from_declared(mod):
    """Pool rows carry no birthplace; a defaulted 北京 must not read as a declared one."""
    work = mod.build_worklist(_pool(_item(1990, 1, 1, 10, 0)), n=1, seed=1)
    rec = work["records"][0]
    assert rec["place_source"] == "default_beijing"
    assert rec["place"] == mod.resolve_place(None)["label"] == "北京"

    declared = mod.build_worklist(_pool(_item(1990, 1, 1, 10, 0, place="上海")), n=1, seed=1)
    assert declared["records"][0]["place_source"] == "declared"
    assert declared["records"][0]["place"] == "上海"


def test_place_provenance_never_leaks_into_blind_sheet_or_key(mod, tmp_path):
    work = mod.build_worklist(_pool(_item(1970, 6, 15, 10, 0)), n=1, seed=3)
    sheet, key = tmp_path / "sheet.csv", tmp_path / "key.csv"
    mod.write_sheet(work["records"], sheet)
    mod.write_key(work["records"], key)
    assert list(csv.DictReader(sheet.open(encoding="utf-8-sig")).fieldnames) == list(mod.SHEET_COLUMNS)
    assert "place_source" not in mod.SHEET_COLUMNS and "place_source" not in mod.KEY_COLUMNS
    assert "place_source" not in sheet.read_text(encoding="utf-8-sig")
    assert "place_source" not in key.read_text(encoding="utf-8-sig")
    assert "default_beijing" in work["selection_rule"]


def test_main_writes_manifest_with_hashes_and_condition(mod, tmp_path):
    pool_path = tmp_path / "pool.json"
    pool_path.write_text(json.dumps(_pool(_item(1985, 3, 3, 6, 0, "female"))), encoding="utf-8")
    out, sheet, key = tmp_path / "w.json", tmp_path / "s.csv", tmp_path / "k.csv"
    code = mod.main(["--pool", str(pool_path), "--n", "5", "--seed", "11",
                     "--out", str(out), "--sheet", str(sheet), "--key", str(key)])
    assert code == 0
    manifest = json.loads(out.read_text(encoding="utf-8"))
    assert manifest["schema"] == "q2-core-judgment-worklist@2"
    assert manifest["status"] == "prepared_not_labeled"
    assert manifest["eligibility"] == "HOLDOUT_ELIGIBILITY_PENDING"
    assert manifest["selected"] == manifest["computed_ok"] == 1
    assert manifest["computation_settings"]["engine_version"]
    assert manifest["files"]["sheet_sha256"] and manifest["files"]["key_sha256"]
    assert manifest["not_proved"]
    assert any("default_beijing" in line for line in manifest["not_proved"])
