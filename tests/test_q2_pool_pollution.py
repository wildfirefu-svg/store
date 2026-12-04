"""Q2 候选池污染核查脚本的单测（只读逻辑）。"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import q2_pool_pollution as q  # noqa: E402


def test_identity_from_birth_normalizes_gender_and_place():
    a = q.identity_from_birth({"year": 1990, "month": 3, "day": 12, "hour": 9, "minute": 0,
                               "place": "中国 大陆。"}, "Male")
    b = q.identity_from_birth({"year": 1990, "month": 3, "day": 12, "hour": 9, "minute": 0,
                               "location": "中国大陆"}, "male")
    assert a == b


def test_person_id_regex_matches_dataset_ids_only():
    text = "P025-Q1 male_19540318_P025 以及 random_123 token"
    assert set(q.PERSON_ID_RE.findall(text)) == {"male_19540318_P025"}


def test_scan_runs_finds_person_ids_in_text_files(tmp_path):
    (tmp_path / "run1.json").write_text('{"used": "male_19540318_P025"}', encoding="utf-8")
    (tmp_path / "ignored.bin").write_bytes(b"male_19540318_P025")
    hits = q.scan_runs({"male_19540318_P025"}, tmp_path)
    assert list(hits) == ["male_19540318_P025"]
    assert hits["male_19540318_P025"][0].endswith("run1.json")


def test_scan_db_matches_chart_identity_and_lists_published(tmp_path):
    db = tmp_path / "t.db"
    con = sqlite3.connect(db)
    con.execute("create table charts (chart_id text, birth_info text)")
    con.execute("create table analysis_archives (id text, chart_id text, status text)")
    con.execute("insert into charts values (?,?)", (
        "c1", json.dumps({"year": 1990, "month": 3, "day": 12, "hour": 9, "minute": 0,
                          "gender": "male", "place": "中国大陆"}, ensure_ascii=False)))
    con.execute("insert into charts values (?,?)", (
        "c2", json.dumps({"year": 2000, "month": 1, "day": 1, "hour": 1, "minute": 1,
                          "gender": "female", "place": "x"}, ensure_ascii=False)))
    con.execute("insert into analysis_archives values ('a1','c1','published')")
    con.commit()
    con.close()

    key = q.identity_from_birth({"year": 1990, "month": 3, "day": 12, "hour": 9, "minute": 0,
                                 "place": "中国大陆"}, "male")
    out = q.scan_db(db, {key})
    assert [c["chart_id"] for c in out["charts"]] == ["c1"]
    assert out["published_archives"][0]["archive_id"] == "a1"


def test_scan_db_missing_file_is_reported_not_raised(tmp_path):
    out = q.scan_db(tmp_path / "nope.db", set())
    assert out["exists"] is False
