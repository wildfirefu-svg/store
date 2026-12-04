"""Q2 packet audit must bind inputs, obligations and labels — never turn a null into "zero overlap"."""

from __future__ import annotations

import csv
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

SHEET_COLUMNS = [
    "identity_id", "birth", "place", "four_pillars", "day_master",
    "labeler_a_grade", "labeler_a_pattern", "labeler_a_yongshen", "labeler_a_note",
    "labeler_b_grade", "labeler_b_pattern", "labeler_b_yongshen", "labeler_b_note",
    "adjudicated_grade", "adjudicated_pattern", "adjudicated_yongshen", "adjudicated_note",
]
KEY_COLUMNS = [
    "identity_id", "birth", "place", "four_pillars",
    "system_grade", "system_pattern", "system_yongshen", "rule_version",
]
SETTINGS = {
    "calendar": "gregorian input + engine lunar backend",
    "lunar_backend": "iztro_py==0.3.5",
    "engine_version": "chart-core-test",
    "time_basis": "civil",
    "timezone": "place-derived",
    "true_solar": "engine default longitude correction",
    "day_boundary": "zi-hour switch at 23:00",
    "place_key": "PLACE_ALIASES -> engine place",
}
FINGERPRINT = "|".join(SETTINGS[key] for key in
                       ("engine_version", "lunar_backend", "time_basis", "day_boundary"))


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location(
        "q2_packet_audit", ROOT / "scripts/q2_packet_audit.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _rows(count: int = 2) -> list[dict]:
    out = []
    for index in range(count):
        minute = 30 + index
        day = 12 + index
        out.append({
            "identity_id": f"1990-05-{day:02d}T08:{minute:02d}|male|北京",
            "birth": f"1990-05-{day:02d} 08:{minute:02d} male",
            "place": "北京",
            "four_pillars": "庚午/辛巳/己丑/戊辰",
            "day_master": "己土",
        })
    return out


def _write_csv(path: Path, columns: list[str], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow({column: row.get(column, "") for column in columns})


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_packet(tmp_path: Path, rows: list[dict], *, sheet_patch: dict | None = None,
                  key_patch: dict | None = None, manifest_patch: dict | None = None) -> dict:
    sheet = tmp_path / "sheet.csv"
    _write_csv(sheet, SHEET_COLUMNS, [{**row, **(sheet_patch or {})} for row in rows])
    key = tmp_path / "key.csv"
    _write_csv(key, KEY_COLUMNS, [{
        "identity_id": row["identity_id"], "birth": row["birth"], "place": row["place"],
        "four_pillars": row["four_pillars"], "system_grade": "身弱",
        "system_pattern": "正印格", "system_yongshen": "印星", "rule_version": "rules-1",
        **(key_patch or {}),
    } for row in rows])

    records = []
    for row in rows:
        minute = row["identity_id"].split("|")[0]
        records.append({
            "identity_id": row["identity_id"], "birth": row["birth"], "place": row["place"],
            "four_pillars": row["four_pillars"], "day_master": row["day_master"],
            "chart_key": f"{minute}|{row['place']}",
            "core": {"grade": "身弱", "total": "12", "pattern": "正印格",
                     "pattern_verdict": "待救", "yongshen": "印星", "rule_version": "rules-1"},
        })
    doc = {
        "schema": "q2-core-judgment-worklist@2",
        "status": "prepared_not_labeled",
        "seed": 20261104,
        "selected": len(rows),
        "computed_ok": len(rows),
        "computed_failed": 0,
        "charts_unique_computed": len(rows),
        "underfilled": False,
        "shortfall": 0,
        "records": records,
        "files": {"sheet_sha256": _sha(sheet), "key_sha256": _sha(key)},
        "computation_settings": dict(SETTINGS),
        "settings_fingerprint": FINGERPRINT,
    }
    doc.update(manifest_patch or {})
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    return {"sheet": sheet, "key": key, "manifest": manifest, "rows": rows}


def _case(year: int, month: int, day: int, hour: int, minute: int, *, gender: str = "male") -> dict:
    return {
        "case_id": f"{year}{month:02d}{day:02d}",
        "person": {"gender": gender, "birth": {
            "year": year, "month": month, "day": day,
            "hour": hour, "minute": minute, "place": "北京"}},
        "question": "格局如何",
        "options": ["正印格", "偏印格"],
        "answer": "A",
    }


def _obligations(tmp_path: Path, files: dict[str, int]) -> Path:
    entries = []
    for name, cases in files.items():
        path = tmp_path / "datasets" / name
        entries.append({"path": str(path), "sha256": _sha(path), "cases": cases})
    obligations = tmp_path / "obligations.json"
    obligations.write_text(json.dumps({
        "schema": "q2-dataset-obligations@1",
        "glob": str(tmp_path / "datasets" / "*.jsonl"),
        "files": entries,
    }, ensure_ascii=False), encoding="utf-8")
    return obligations


def _dataset(tmp_path: Path, files: dict[str, list[dict]]) -> Path:
    directory = tmp_path / "datasets"
    directory.mkdir(exist_ok=True)
    for name, cases in files.items():
        (directory / name).write_text(
            "".join(json.dumps(case, ensure_ascii=False) + "\n" for case in cases),
            encoding="utf-8")
    return directory


def _run(mod, packet: dict, obligations: Path, datasets: Path, out: Path) -> tuple[int, dict]:
    code = mod.main([
        "--sheet", str(packet["sheet"]), "--key", str(packet["key"]),
        "--manifest", str(packet["manifest"]), "--obligations", str(obligations),
        "--datasets", str(datasets / "*.jsonl"), "--out", str(out),
    ])
    return code, json.loads(out.read_text(encoding="utf-8"))


def _rows_with_place(place: str, count: int = 2) -> list[dict]:
    rows = _rows(count)
    for row in rows:
        row["identity_id"] = row["identity_id"].replace("北京", place)
        row["place"] = place
    return rows


def test_unsupported_place_is_not_clean(mod, tmp_path):
    """引擎对未知地名会静默按无经度校正计算，审计必须拒绝而不是放行（e348）。"""
    packet = _write_packet(tmp_path, _rows_with_place("Unknownville"))
    datasets = _dataset(tmp_path, {"a.jsonl": [_case(1975, 3, 2, 10, 0)]})
    obligations = _obligations(tmp_path, {"a.jsonl": 1})

    code, result = _run(mod, packet, obligations, datasets, tmp_path / "out.json")

    assert code == 1
    assert result["status"] == "problems"
    assert any("无法解析到经度校正" in problem for problem in result["problems"])


def test_international_city_place_is_supported(mod, tmp_path):
    """有经度的国际城市是合法条件，不得被出生地校验误拒。"""
    packet = _write_packet(tmp_path, _rows_with_place("Tokyo"))
    datasets = _dataset(tmp_path, {"a.jsonl": [_case(1975, 3, 2, 10, 0)]})
    obligations = _obligations(tmp_path, {"a.jsonl": 1})

    code, result = _run(mod, packet, obligations, datasets, tmp_path / "out.json")

    assert code == 0, result["problems"]


def test_clean_packet_reports_zero_overlap_with_hashed_obligations(mod, tmp_path):
    packet = _write_packet(tmp_path, _rows(2))
    datasets = _dataset(tmp_path, {"a.jsonl": [_case(1975, 3, 2, 10, 0)]})
    obligations = _obligations(tmp_path, {"a.jsonl": 1})

    code, result = _run(mod, packet, obligations, datasets, tmp_path / "out.json")

    assert code == 0, result["problems"]
    assert result["status"] == "clean"
    assert result["overlap"]["with_datasets"] == 0
    assert result["obligations"]["comparison"][0]["match"] is True
    roles = {source.get("role") for source in result["sources"]}
    assert roles == {"sheet", "key", "manifest", "dataset"}
    for source in result["sources"]:
        assert len(source["sha256"]) == 64


def test_overlap_with_datasets_is_reported(mod, tmp_path):
    packet = _write_packet(tmp_path, _rows(2))
    datasets = _dataset(tmp_path, {"a.jsonl": [_case(1990, 5, 12, 8, 30)]})
    obligations = _obligations(tmp_path, {"a.jsonl": 1})

    code, result = _run(mod, packet, obligations, datasets, tmp_path / "out.json")

    assert code == 1
    assert result["status"] == "problems"
    assert result["overlap"]["with_datasets"] == 1
    assert result["overlap"]["sample"] == ["1990-05-12T08:30"]


def test_gender_aware_overlap_compares_gender(mod, tmp_path):
    rows = _rows(2)
    rows[0]["identity_id"] = "1990-05-12T08:30|female|北京"
    rows[0]["birth"] = "1990-05-12 08:30 female"
    packet = _write_packet(tmp_path, rows)
    datasets = _dataset(tmp_path, {"a.jsonl": [_case(1990, 5, 12, 8, 30, gender="male")]})
    obligations = _obligations(tmp_path, {"a.jsonl": 1})

    code, result = _run(mod, packet, obligations, datasets, tmp_path / "out.json")

    assert code == 1
    assert result["overlap"]["with_datasets"] == 1
    assert result["overlap"]["with_datasets_gender_aware"] == 0
    assert "性别" in result["overlap"]["gender_aware_basis"]


def test_missing_dataset_source_is_unverified_not_zero(mod, tmp_path):
    packet = _write_packet(tmp_path, _rows(2))
    _dataset(tmp_path, {"a.jsonl": [_case(1975, 3, 2, 10, 0)]})
    obligations = _obligations(tmp_path, {"a.jsonl": 1})

    code, result = _run(mod, packet, obligations, tmp_path / "missing", tmp_path / "out.json")

    assert code == 2
    assert result["status"] == "unverified"
    assert result["overlap"]["with_datasets"] is None


def test_one_of_two_obligation_files_missing_is_unverified(mod, tmp_path):
    packet = _write_packet(tmp_path, _rows(2))
    datasets = _dataset(tmp_path, {"a.jsonl": [_case(1975, 3, 2, 10, 0)],
                                   "b.jsonl": [_case(1976, 4, 3, 11, 0)]})
    obligations = _obligations(tmp_path, {"a.jsonl": 1, "b.jsonl": 1})
    (datasets / "b.jsonl").unlink()

    code, result = _run(mod, packet, obligations, datasets, tmp_path / "out.json")

    assert code == 2
    assert any("缺文件" in problem for problem in result["problems"])


def test_extra_matched_file_outside_obligations_is_unverified(mod, tmp_path):
    packet = _write_packet(tmp_path, _rows(2))
    datasets = _dataset(tmp_path, {"a.jsonl": [_case(1975, 3, 2, 10, 0)],
                                   "extra.jsonl": [_case(1977, 5, 4, 12, 0)]})
    obligations = _obligations(tmp_path, {"a.jsonl": 1})

    code, result = _run(mod, packet, obligations, datasets, tmp_path / "out.json")

    assert code == 2
    assert any("义务集外" in problem for problem in result["problems"])


def test_changed_dataset_content_is_unverified(mod, tmp_path):
    packet = _write_packet(tmp_path, _rows(2))
    datasets = _dataset(tmp_path, {"a.jsonl": [_case(1975, 3, 2, 10, 0)]})
    obligations = _obligations(tmp_path, {"a.jsonl": 1})
    (datasets / "a.jsonl").write_text(
        json.dumps(_case(1975, 3, 2, 10, 1), ensure_ascii=False) + "\n", encoding="utf-8")

    code, result = _run(mod, packet, obligations, datasets, tmp_path / "out.json")

    assert code == 2
    assert any("内容变化" in problem for problem in result["problems"])


def test_empty_manifest_object_is_unverified(mod, tmp_path):
    packet = _write_packet(tmp_path, _rows(2))
    packet["manifest"].write_text("{}", encoding="utf-8")
    datasets = _dataset(tmp_path, {"a.jsonl": [_case(1975, 3, 2, 10, 0)]})
    obligations = _obligations(tmp_path, {"a.jsonl": 1})

    code, result = _run(mod, packet, obligations, datasets, tmp_path / "out.json")

    assert code == 2
    assert result["status"] == "unverified"
    assert result["overlap"]["with_datasets"] is None


def test_wrong_frozen_key_sha_is_unverified(mod, tmp_path):
    packet = _write_packet(tmp_path, _rows(2))
    doc = json.loads(packet["manifest"].read_text(encoding="utf-8"))
    doc["files"]["key_sha256"] = "0" * 64
    packet["manifest"].write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    datasets = _dataset(tmp_path, {"a.jsonl": [_case(1975, 3, 2, 10, 0)]})
    obligations = _obligations(tmp_path, {"a.jsonl": 1})

    code, result = _run(mod, packet, obligations, datasets, tmp_path / "out.json")

    assert code == 2
    assert any("SHA 不一致" in problem for problem in result["problems"])


def test_bad_sheet_birth_is_unverified_and_keeps_receipt(mod, tmp_path):
    packet = _write_packet(tmp_path, _rows(2), sheet_patch={"birth": "not-a-birth"})
    datasets = _dataset(tmp_path, {"a.jsonl": [_case(1975, 3, 2, 10, 0)]})
    obligations = _obligations(tmp_path, {"a.jsonl": 1})

    code, result = _run(mod, packet, obligations, datasets, tmp_path / "out.json")

    assert code == 2
    assert result["status"] == "unverified"
    assert result["overlap"]["with_datasets"] is None
    assert result["problems"]


def test_duplicate_key_identity_with_illegal_grade_is_not_clean(mod, tmp_path):
    rows = _rows(2)
    rows[1]["identity_id"] = rows[0]["identity_id"]
    rows[1]["birth"] = rows[0]["birth"]
    packet = _write_packet(tmp_path, rows, key_patch={"system_grade": "非法值"})
    datasets = _dataset(tmp_path, {"a.jsonl": [_case(1975, 3, 2, 10, 0)]})
    obligations = _obligations(tmp_path, {"a.jsonl": 1})

    code, result = _run(mod, packet, obligations, datasets, tmp_path / "out.json")

    assert code != 0
    assert result["status"] != "clean"


def test_json_array_dataset_line_is_unverified_with_receipt(mod, tmp_path):
    packet = _write_packet(tmp_path, _rows(2))
    datasets = tmp_path / "datasets"
    datasets.mkdir()
    (datasets / "a.jsonl").write_text("[]\n", encoding="utf-8")
    obligations = _obligations(tmp_path, {"a.jsonl": 1})
    out = tmp_path / "out.json"

    code, result = _run(mod, packet, obligations, datasets, out)

    assert code == 2
    assert result["status"] == "unverified"
    assert out.exists()


def test_non_utf8_dataset_is_unverified(mod, tmp_path):
    packet = _write_packet(tmp_path, _rows(2))
    datasets = tmp_path / "datasets"
    datasets.mkdir()
    (datasets / "a.jsonl").write_bytes(b"\xff\xfe\x00bad")
    obligations = _obligations(tmp_path, {"a.jsonl": 1})

    code, result = _run(mod, packet, obligations, datasets, tmp_path / "out.json")

    assert code == 2
    assert result["status"] == "unverified"


def test_missing_obligations_file_is_unverified(mod, tmp_path):
    packet = _write_packet(tmp_path, _rows(2))
    datasets = _dataset(tmp_path, {"a.jsonl": [_case(1975, 3, 2, 10, 0)]})

    code, result = _run(mod, packet, tmp_path / "absent-obligations.json", datasets,
                        tmp_path / "out.json")

    assert code == 2
    assert result["status"] == "unverified"


def test_filled_label_cell_is_a_problem(mod, tmp_path):
    packet = _write_packet(tmp_path, _rows(2), sheet_patch={"labeler_a_grade": "身弱"})
    datasets = _dataset(tmp_path, {"a.jsonl": [_case(1975, 3, 2, 10, 0)]})
    obligations = _obligations(tmp_path, {"a.jsonl": 1})

    code, result = _run(mod, packet, obligations, datasets, tmp_path / "out.json")

    assert code == 1
    assert any("已填写" in problem for problem in result["problems"])


def test_underfilled_manifest_is_a_problem(mod, tmp_path):
    packet = _write_packet(tmp_path, _rows(2), manifest_patch={"underfilled": True, "shortfall": 3})
    datasets = _dataset(tmp_path, {"a.jsonl": [_case(1975, 3, 2, 10, 0)]})
    obligations = _obligations(tmp_path, {"a.jsonl": 1})

    code, result = _run(mod, packet, obligations, datasets, tmp_path / "out.json")

    assert code == 1
    assert any("underfilled" in problem for problem in result["problems"])


def test_dataset_birth_out_of_calendar_range_is_unverified(mod, tmp_path):
    packet = _write_packet(tmp_path, _rows(2))
    datasets = _dataset(tmp_path, {"a.jsonl": [_case(1975, 13, 2, 10, 0)]})
    obligations = _obligations(tmp_path, {"a.jsonl": 1})

    code, result = _run(mod, packet, obligations, datasets, tmp_path / "out.json")

    assert code == 2
    assert result["status"] == "unverified"
    assert any("超出日历范围" in problem for problem in result["problems"])


def test_sheet_birth_out_of_calendar_range_is_unverified(mod, tmp_path):
    packet = _write_packet(tmp_path, _rows(2), sheet_patch={"birth": "1990-13-01 08:00 male"})
    datasets = _dataset(tmp_path, {"a.jsonl": [_case(1975, 3, 2, 10, 0)]})
    obligations = _obligations(tmp_path, {"a.jsonl": 1})

    code, result = _run(mod, packet, obligations, datasets, tmp_path / "out.json")

    assert code == 2
    assert result["status"] == "unverified"


def test_duplicate_manifest_record_is_not_clean(mod, tmp_path):
    packet = _write_packet(tmp_path, _rows(2))
    doc = json.loads(packet["manifest"].read_text(encoding="utf-8"))
    doc["records"].append(dict(doc["records"][0]))
    packet["manifest"].write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    datasets = _dataset(tmp_path, {"a.jsonl": [_case(1975, 3, 2, 10, 0)]})
    obligations = _obligations(tmp_path, {"a.jsonl": 1})

    code, result = _run(mod, packet, obligations, datasets, tmp_path / "out.json")

    assert code == 1
    assert any("identity_id 重复" in problem for problem in result["problems"])


def test_manifest_record_without_identity_is_unverified(mod, tmp_path):
    packet = _write_packet(tmp_path, _rows(2))
    doc = json.loads(packet["manifest"].read_text(encoding="utf-8"))
    doc["records"].append({"chart_key": "1975-03-02T10:00|北京"})
    packet["manifest"].write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    datasets = _dataset(tmp_path, {"a.jsonl": [_case(1975, 3, 2, 10, 0)]})
    obligations = _obligations(tmp_path, {"a.jsonl": 1})

    code, result = _run(mod, packet, obligations, datasets, tmp_path / "out.json")

    assert code == 2
    assert result["status"] == "unverified"
