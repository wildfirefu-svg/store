"""Q2 packet audit: bind the blind packet to its frozen inputs and to a named comparison set.

The audit exists to answer one question only: *does this packet's 200 case times overlap the
development corpora, under a comparison basis that is actually parseable and hashed?* It never
scores labels and never decides admission.

Contract (e339 §2 closure):

* input/frozen binding is delegated to the scorer's strict readers
  (``q2_core_judgment_score.load_rows`` / ``_manifest_problems``) plus the sheet/key SHA binding,
  place/chart-key binding and computation-settings fingerprint recorded in the manifest;
* the comparison set is a **named obligation list** (path + sha256 + case count); a missing,
  extra or changed file is ``unverified`` — never "zero overlap";
* every line of every obligation file must be a JSON object with a parseable birth and gender;
  a legal-JSON array (or a broken line) is ``unverified``, not a skipped row;
* a structural failure always still writes a machine-readable receipt;
* ``with_datasets_gender_aware`` is computed only on normalized (birth minute, gender) pairs from
  sources that actually declare gender; otherwise it is ``null`` and never silently copied from
  the gender-blind count.

Exit codes: 0 = verified and clean, 1 = verified with problems, 2 = unverified (input/obligation), 3 = internal error.

Usage:
    python scripts/q2_packet_audit.py [--sheet ...] [--key ...] [--manifest ...] [--obligations ...]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import unicodedata
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from q2_core_judgment_score import IMMUTABLE_COLUMNS, _manifest_problems, load_rows  # noqa: E402
from q2_core_judgment_worklist import resolve_place  # noqa: E402

RUN = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22"
DEFAULT_SHEET = RUN / "proposals/q2-core-judgment-sheet.csv"
DEFAULT_KEY = RUN / "proposals/q2-core-judgment-key.csv"
DEFAULT_MANIFEST = RUN / "proposals/q2-core-judgment-worklist.json"
DEFAULT_OBLIGATIONS = RUN / "proposals/q2-dataset-obligations.json"
DEFAULT_DATASETS = ROOT / "benchmark/datasets/*.jsonl"
DEFAULT_OUT = RUN / "evidence/q340-packet-audit.json"

SETTINGS_KEYS = ("calendar", "lunar_backend", "engine_version", "time_basis", "timezone",
                 "true_solar", "day_boundary", "place_key")
FINGERPRINT_PARTS = ("engine_version", "lunar_backend", "time_basis", "day_boundary")
GENDERS = {"male": "male", "m": "male", "男": "male",
           "female": "female", "f": "female", "女": "female"}


class Unverified(Exception):
    """A source/obligation problem that makes the overlap basis unusable."""


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _rel(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(ROOT)).replace("\\", "/")
    except ValueError:
        return str(Path(path).resolve()).replace("\\", "/")


def _resolve(path: Path) -> Path:
    return path if path.is_absolute() else ROOT / path


def _norm_place(text: str) -> str:
    cleaned = unicodedata.normalize("NFKC", str(text or "")).strip().lower()
    return "".join(ch for ch in cleaned if ch.isalnum())


def _parse_birth(text: str) -> tuple[int, int, int, int, int] | None:
    tokens = str(text or "").split()
    if not tokens:
        return None
    head = tokens[0]
    if "T" in head:
        try:
            date_part, time_part = head.split("T", 1)
        except ValueError:
            return None
        rest = tokens[1:]
    else:
        if len(tokens) < 2:
            return None
        date_part, time_part, rest = head, tokens[1], tokens[2:]
    try:
        year, month, day = (int(piece) for piece in date_part.split("-"))
        hour, minute = (int(piece) for piece in time_part.split(":"))
    except ValueError:
        return None
    return _minute_or_none(year, month, day, hour, minute)


def _minute_or_none(year: int, month: int, day: int, hour: int, minute: int) -> tuple | None:
    """Reject out-of-range calendar fields so both sheet and dataset paths agree."""
    if not (1 <= month <= 12 and 1 <= day <= 31 and 0 <= hour <= 23 and 0 <= minute <= 59):
        return None
    return (year, month, day, hour, minute)


def _parse_gender(text: str) -> str | None:
    return GENDERS.get(str(text or "").strip().lower())


def _sheet_records(rows: list[dict]) -> list[dict]:
    """Parse each sheet row into minute/gender/place; raise Unverified on any unparseable row."""
    records: list[dict] = []
    for index, row in enumerate(rows, 2):
        minute = _parse_birth(row.get("birth", ""))
        if minute is None:
            raise Unverified(f"sheet:{index}: 出生资料不可解析 {row.get('birth')!r}")
        tokens = str(row.get("birth", "")).split()
        tail = tokens[2:] if len(tokens) > 2 and "T" not in tokens[1] else tokens[1:]
        gender = _parse_gender(tail[0]) if tail else None
        if gender is None:
            raise Unverified(f"sheet:{index}: 出生资料缺可识别性别 {row.get('birth')!r}")
        place = str(row.get("place") or "").strip()
        if not place and len(tail) > 1:
            place = " ".join(tail[1:]).strip()
        if not place:
            raise Unverified(f"sheet:{index}: 缺少出生地，无法绑定计算条件")
        records.append({"identity_id": str(row.get("identity_id") or "").strip(),
                        "minute": minute, "gender": gender, "place": place})
    return records


def _iso(minute: tuple[int, int, int, int, int]) -> str:
    return f"{minute[0]:04d}-{minute[1]:02d}-{minute[2]:02d}T{minute[3]:02d}:{minute[4]:02d}"


def _manifest_doc(path: Path) -> dict:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        raise Unverified(f"manifest: 无法读取 {path}（{exc}）") from exc
    except json.JSONDecodeError as exc:
        raise Unverified(f"manifest: JSON 解析失败 {exc}") from exc
    if not isinstance(doc, dict):
        raise Unverified(f"manifest: 顶层必须是对象，实际为 {type(doc).__name__}")
    if not doc:
        raise Unverified("manifest: 空对象，缺少必需结构")
    for key in ("schema", "records", "files", "computation_settings", "settings_fingerprint"):
        if key not in doc:
            raise Unverified(f"manifest: 缺少必需键 {key}")
    settings = doc.get("computation_settings")
    if not isinstance(settings, dict):
        raise Unverified("manifest: computation_settings 必须是对象")
    missing_settings = [key for key in SETTINGS_KEYS if not str(settings.get(key) or "").strip()]
    if missing_settings:
        raise Unverified(f"manifest: computation_settings 缺少 {missing_settings}")
    fingerprint = str(doc.get("settings_fingerprint") or "").strip()
    expected = "|".join(str(settings[key]) for key in FINGERPRINT_PARTS)
    if fingerprint != expected:
        raise Unverified(f"manifest: settings_fingerprint 与 computation_settings 不一致"
                         f"（记录 {fingerprint!r}，可复算 {expected!r}）")
    return doc


def _load_obligations(path: Path) -> dict:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError) as exc:
        raise Unverified(f"obligations: 无法读取 {path}（{exc}）") from exc
    except json.JSONDecodeError as exc:
        raise Unverified(f"obligations: JSON 解析失败 {exc}") from exc
    if not isinstance(doc, dict):
        raise Unverified(f"obligations: 顶层必须是对象，实际为 {type(doc).__name__}")
    files = doc.get("files")
    if not isinstance(files, list) or not files:
        raise Unverified("obligations: files 必须是非空数组")
    entries: list[dict] = []
    for index, item in enumerate(files, 1):
        if not isinstance(item, dict) or not str(item.get("path") or "").strip():
            raise Unverified(f"obligations: 第 {index} 项缺少 path")
        sha = str(item.get("sha256") or "").strip().lower()
        if len(sha) != 64 or any(ch not in "0123456789abcdef" for ch in sha):
            raise Unverified(f"obligations: 第 {index} 项 sha256 非法")
        cases = item.get("cases")
        if not isinstance(cases, int) or cases < 0:
            raise Unverified(f"obligations: 第 {index} 项 cases 非法")
        entries.append({"path": str(item["path"]).replace("\\", "/"),
                        "sha256": sha, "cases": cases})
    paths = [entry["path"] for entry in entries]
    if len(set(paths)) != len(paths):
        raise Unverified("obligations: 文件路径重复")
    return {"path": _rel(path), "files": entries,
            "schema": str(doc.get("schema") or ""), "glob": str(doc.get("glob") or "")}


def _dataset_scan(obligations: dict, datasets_glob: str) -> tuple[list[dict], dict]:
    """Read exactly the named obligation files; missing/extra/changed/structure-bad is unverified."""
    import glob

    expected = {_rel(_resolve(Path(item["path"]))): item for item in obligations["files"]}
    matched = {_rel(Path(name)): Path(name) for name in glob.glob(datasets_glob)}
    missing = sorted(set(expected) - set(matched))
    unexpected = sorted(set(matched) - set(expected))
    if missing:
        raise Unverified(f"obligations: 义务集缺文件 {missing[:5]}（共 {len(missing)} 份）")
    if unexpected:
        raise Unverified(f"obligations: 语料目录存在义务集外文件 {unexpected[:5]}")

    sources: list[dict] = []
    comparison: list[dict] = []
    minutes: set[tuple] = set()
    genders: set[tuple] = set()
    identity_keys: set[tuple] = set()
    with_gender = 0
    cases_total = 0
    for rel in sorted(expected):
        path = matched[rel]
        item = expected[rel]
        try:
            data = path.read_bytes()
        except OSError as exc:
            raise Unverified(f"datasets: 无法读取 {rel}（{exc}）") from exc
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise Unverified(f"datasets: {rel} 非 UTF-8 编码（{exc}）") from exc
        actual_sha = hashlib.sha256(data).hexdigest()
        if actual_sha != item["sha256"]:
            raise Unverified(f"datasets: {rel} 内容变化（记录 {item['sha256'][:12]}…，实读 {actual_sha[:12]}…）")
        cases = 0
        for lineno, line in enumerate(text.splitlines(), 1):
            line = line.strip()
            if not line:
                continue
            cases += 1
            try:
                record = json.loads(line)
            except json.JSONDecodeError as exc:
                raise Unverified(f"datasets: {rel}:{lineno} JSON 解析失败 {exc}") from exc
            if not isinstance(record, dict):
                raise Unverified(f"datasets: {rel}:{lineno} 行结构非法（{type(record).__name__}，要求对象）")
            minute, gender, place = _dataset_case(record, rel, lineno)
            minutes.add(minute)
            identity_keys.add(minute + (gender or "", _norm_place(place)))
            if gender:
                genders.add(minute + (gender,))
                with_gender += 1
        cases_total += cases
        if cases != item["cases"]:
            raise Unverified(f"datasets: {rel} 行数与义务集不符（记录 {item['cases']}，实读 {cases}）")
        sources.append({"path": rel, "role": "dataset", "bytes": len(data), "sha256": actual_sha,
                        "cases": cases, "identity_keys": 0, "birth_minutes": 0, "errors": []})
        comparison.append({"path": rel, "expected_sha256": item["sha256"], "actual_sha256": actual_sha,
                           "match": True, "cases_expected": item["cases"], "cases_actual": cases})
    return sources, {"files": comparison, "missing": missing, "unexpected": unexpected,
                     "cases": cases_total, "minutes": minutes, "genders": genders,
                     "identity_keys": identity_keys, "cases_with_gender": with_gender}


def _dataset_case(record: dict, rel: str, lineno: int) -> tuple[tuple, str | None, str]:
    holder = record.get("person") if isinstance(record.get("person"), dict) else {}
    birth = holder.get("birth") if isinstance(holder.get("birth"), dict) else None
    if birth is None:
        chart_input = record.get("chart_input")
        if isinstance(chart_input, dict):
            birth = chart_input.get("birth") if isinstance(chart_input.get("birth"), dict) else chart_input
    if not isinstance(birth, dict):
        raise Unverified(f"datasets: {rel}:{lineno} 缺少可解析出生资料")
    try:
        raw = (int(birth["year"]), int(birth["month"]), int(birth["day"]),
               int(birth.get("hour", 0)), int(birth.get("minute", 0)))
    except (KeyError, TypeError, ValueError) as exc:
        raise Unverified(f"datasets: {rel}:{lineno} 出生字段非法（{exc}）") from exc
    minute = _minute_or_none(*raw)
    if minute is None:
        raise Unverified(f"datasets: {rel}:{lineno} 出生字段超出日历范围 {raw!r}")
    gender = _parse_gender(str(holder.get("gender") or record.get("gender") or ""))
    place = str(birth.get("place") or record.get("place") or "")
    return minute, gender, place


def _sheet_sources(sheet: Path, key: Path) -> list[dict]:
    sources = []
    for path, role in ((sheet, "sheet"), (key, "key")):
        if not path.is_file():
            raise Unverified(f"{role}: 缺少文件 {path}")
        try:
            data = path.read_bytes()
        except OSError as exc:
            raise Unverified(f"{role}: 无法读取 {path}（{exc}）") from exc
        sources.append({"path": _rel(path), "role": role, "bytes": len(data),
                        "sha256": hashlib.sha256(data).hexdigest()})
    return sources


def _identity_binding(rows: list[dict], records: list[dict], manifest_records: dict) -> list[str]:
    problems: list[str] = []
    for row, parsed in zip(rows, records):
        ident = parsed["identity_id"]
        record = manifest_records.get(ident)
        if record is None:
            problems.append(f"manifest: 冻结盘面缺少身份 {ident}")
            continue
        iso = _iso(parsed["minute"])
        if record.get("place") != parsed["place"]:
            problems.append(f"manifest {ident}: 出生地不一致（盘面 {record.get('place')!r} ≠ sheet {parsed['place']!r}）")
        expected_id = f"{iso}|{parsed['gender']}|{parsed['place']}"
        if ident != expected_id:
            problems.append(f"sheet: identity_id 与规范化条件不一致（{ident} ≠ {expected_id}）")
        expected_chart = f"{iso}|{parsed['place']}"
        if record.get("chart_key") != expected_chart:
            problems.append(f"manifest {ident}: chart_key 未绑定规范化条件（{record.get('chart_key')!r} ≠ {expected_chart}）")
    return problems


def _place_problems(rows: list[dict], records: list[dict], manifest_records: dict) -> list[str]:
    """出生地必须解析到真实经度校正；引擎对未知地名会静默按无校正计算（e348）。"""
    problems: list[str] = []
    for row, parsed in zip(rows, records):
        ident = parsed["identity_id"]
        raw = str(row.get("place") or parsed["place"] or "").strip()
        resolved = resolve_place(raw)
        if resolved is None:
            problems.append(f"sheet {ident}: 出生地 {raw!r} 无法解析到经度校正，不得进入批次")
            continue
        if resolved.get("longitude") is None:
            problems.append(
                f"sheet {ident}: 出生地 {raw!r} 只有时区无经度（source={resolved.get('source')!r}），不得进入批次")
            continue
        record = manifest_records.get(ident) or {}
        frozen = str(record.get("place") or "").strip()
        frozen_resolved = resolve_place(frozen) if frozen else None
        if frozen_resolved is None:
            problems.append(f"manifest {ident}: 冻结盘面出生地 {frozen!r} 无法解析到经度校正")
        elif frozen_resolved.get("label") != resolved.get("label"):
            problems.append(
                f"manifest {ident}: 冻结盘面出生地解析结果 {frozen_resolved.get('label')!r} "
                f"≠ sheet {resolved.get('label')!r}")
    return problems


def _manifest_record_index(doc: dict) -> tuple[dict, list[str], list[str]]:
    """Index frozen manifest records; duplicates and structural defects must not be silently merged."""
    items = doc.get("records")
    if not isinstance(items, list):
        raise Unverified("manifest: records 必须是数组")
    index: dict[str, dict] = {}
    ids: list[str] = []
    problems: list[str] = []
    for position, rec in enumerate(items, 1):
        if not isinstance(rec, dict):
            raise Unverified(f"manifest: records[{position}] 不是对象")
        ident = str(rec.get("identity_id") or "").strip()
        if not ident:
            raise Unverified(f"manifest: records[{position}] 缺少 identity_id")
        ids.append(ident)
        index.setdefault(ident, rec)
    duplicates = [ident for ident, count in Counter(ids).items() if count > 1]
    if duplicates:
        problems.append(f"manifest: records 中 identity_id 重复 {duplicates[:5]}")
    return index, ids, problems


def audit(sheet: Path, key: Path, manifest: Path, obligations_path: Path, datasets_glob: str) -> dict:
    sources: list[dict] = []
    problems: list[str] = []

    sheet_sources = _sheet_sources(sheet, key)
    sources.extend(sheet_sources)
    actual_sha = {source["role"]: source["sha256"] for source in sheet_sources}

    rows, key_rows, strict_problems = load_rows(sheet, key)
    problems.extend(strict_problems)

    doc = _manifest_doc(manifest)
    sources.append({"path": _rel(manifest), "role": "manifest",
                    "bytes": manifest.stat().st_size, "sha256": sha256_of(manifest)})
    files_binding = doc.get("files") if isinstance(doc.get("files"), dict) else {}
    for role in ("sheet", "key"):
        recorded = str(files_binding.get(f"{role}_sha256") or "").strip().lower()
        if recorded != actual_sha[role]:
            raise Unverified(f"manifest: 冻结 {role} SHA 不一致（记录 {recorded[:12]}…，实读 {actual_sha[role][:12]}…）")
    try:
        problems.extend(_manifest_problems(manifest, rows, key_rows, key))
    except (ValueError, TypeError, AttributeError, json.JSONDecodeError) as exc:
        raise Unverified(f"manifest: 结构校验失败 {type(exc).__name__}: {exc}") from exc

    records = _sheet_records(rows)
    if len(records) != len(rows):
        raise Unverified("sheet: 存在未能解析的记录")
    manifest_records, manifest_record_ids, record_problems = _manifest_record_index(doc)
    problems.extend(record_problems)
    problems.extend(_identity_binding(rows, records, manifest_records))
    problems.extend(_place_problems(rows, records, manifest_records))

    ids = [record["identity_id"] for record in records]
    if len(ids) != len(set(ids)):
        problems.append(f"sheet: identity_id 不唯一 {[k for k, n in Counter(ids).items() if n > 1][:5]}")
    for field in ("selected", "computed_ok", "computed_failed", "charts_unique_computed"):
        if not isinstance(doc.get(field), int):
            raise Unverified(f"manifest: {field} 必须是整数")
    if doc["selected"] != doc["computed_ok"] + doc["computed_failed"]:
        problems.append("manifest: selected ≠ computed_ok + computed_failed")
    if doc["computed_failed"]:
        problems.append(f"manifest: computed_failed={doc['computed_failed']}（失败项不得计入交付）")
    if doc["selected"] != len(rows):
        problems.append(f"manifest: selected={doc['selected']} 不等于 sheet 行数 {len(rows)}")
    if len(manifest_record_ids) != len(rows):
        problems.append(f"manifest: records 条数 {len(manifest_record_ids)} 不等于 sheet 行数 {len(rows)}")
    if doc["charts_unique_computed"] != len(set(ids)):
        problems.append("manifest: charts_unique_computed 与 sheet 唯一身份数不一致")
    if doc.get("underfilled"):
        problems.append(f"manifest: underfilled=true（shortfall={doc.get('shortfall')}）")
    leaked = [column for column in ("system_grade", "system_pattern", "system_yongshen", "rule_version")
              if rows and column in rows[0]]
    if leaked:
        problems.append(f"sheet: 泄漏系统列 {leaked}")
    filled = sum(1 for row in rows for column, value in row.items()
                 if column and column.startswith(("labeler_", "adjudicated_")) and str(value or "").strip())
    if filled:
        problems.append(f"sheet: 存在已填写的标注单元 {filled} 处（审前应为空）")

    obligations = _load_obligations(obligations_path)
    dataset_sources, dataset_facts = _dataset_scan(obligations, datasets_glob)
    for entry in dataset_sources:
        entry["identity_keys"] = len(dataset_facts["identity_keys"])
        entry["birth_minutes"] = len(dataset_facts["minutes"])
    sources.extend(dataset_sources)

    sheet_minutes = {record["minute"] for record in records}
    sheet_pairs = {(record["minute"], record["gender"]) for record in records}
    overlap_minutes = sorted(sheet_minutes & dataset_facts["minutes"])
    if dataset_facts["cases_with_gender"]:
        overlap_gender_aware = sorted(sheet_pairs & dataset_facts["genders"])
        gender_aware_basis = ("归一化出生分钟 + 归一化性别；仅取显式声明性别的语料行 "
                              f"({dataset_facts['cases_with_gender']} 例)；其余 "
                              f"{dataset_facts['cases'] - dataset_facts['cases_with_gender']} 例不参与该口径")
    else:
        overlap_gender_aware = None
        gender_aware_basis = None
    if overlap_minutes:
        problems.append(f"overlap: {len(overlap_minutes)} 例与开发语料出生分钟相同（holdout 须与开发集零重叠）")
    if overlap_gender_aware:
        problems.append(f"overlap: {len(overlap_gender_aware)} 例性别感知口径相同")

    return {
        "schema": "q2-packet-audit@2",
        "status": "clean" if not problems else "problems",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "inputs": {"sheet": _rel(sheet), "key": _rel(key), "manifest": _rel(manifest),
                   "obligations": obligations["path"], "datasets_glob": _rel(Path(datasets_glob))},
        "sources": sources,
        "obligations": {"schema": obligations["schema"], "files": obligations["files"],
                        "comparison": dataset_facts["files"], "missing": dataset_facts["missing"],
                        "unexpected": dataset_facts["unexpected"]},
        "counts": {
            "sheet_rows": len(rows), "sheet_unique_ids": len(set(ids)),
            "key_rows": len(key_rows), "datasets_files": len(dataset_sources),
            "datasets_cases": dataset_facts["cases"],
            "dataset_identity_keys": len(dataset_facts["identity_keys"]),
            "dataset_birth_minutes": len(dataset_facts["minutes"]),
            "dataset_cases_with_gender": dataset_facts["cases_with_gender"],
            "sheet_birth_minutes": len(sheet_minutes),
        },
        "overlap": {
            "basis": "归一化出生分钟（性别盲）；对比集为义务集内所有语料行",
            "with_datasets": len(overlap_minutes),
            "gender_aware_basis": gender_aware_basis,
            "with_datasets_gender_aware": (None if overlap_gender_aware is None
                                           else len(overlap_gender_aware)),
            "sample": [_iso(minute) for minute in overlap_minutes[:10]],
        },
        "problems": problems,
    }


def _failure_receipt(args: argparse.Namespace, exc: BaseException | None) -> dict:
    detail = [] if exc is None else [f"{type(exc).__name__}: {exc}"]
    result = {
        "schema": "q2-packet-audit@2",
        "status": "unverified",
        "generated_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "inputs": {"sheet": _rel(args.sheet), "key": _rel(args.key), "manifest": _rel(args.manifest),
                   "obligations": _rel(args.obligations), "datasets_glob": _rel(Path(args.datasets))},
        "sources": [],
        "obligations": {"files": [], "comparison": [], "missing": [], "unexpected": []},
        "counts": {},
        "overlap": {"basis": "不可用（输入或义务集未验）", "with_datasets": None,
                    "gender_aware_basis": None, "with_datasets_gender_aware": None, "sample": []},
        "problems": detail,
    }
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sheet", type=Path, default=DEFAULT_SHEET)
    parser.add_argument("--key", type=Path, default=DEFAULT_KEY)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--obligations", type=Path, default=DEFAULT_OBLIGATIONS)
    parser.add_argument("--datasets", default=str(DEFAULT_DATASETS))
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)

    try:
        result = audit(args.sheet, args.key, args.manifest, args.obligations, args.datasets)
    except Unverified as exc:
        result = _failure_receipt(args, exc)
    except Exception as exc:  # noqa: BLE001 - a receipt must survive any failure
        result = _failure_receipt(args, exc)

    try:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError as exc:
        print(json.dumps({"status": "unverified", "error": f"无法写出收据: {exc}"}, ensure_ascii=True))
        return 3

    print(json.dumps({
        "status": result["status"],
        "overlap_with_datasets": result["overlap"]["with_datasets"],
        "overlap_gender_aware": result["overlap"]["with_datasets_gender_aware"],
        "problems": result["problems"],
        "out": _rel(args.out),
    }, ensure_ascii=False))
    return {"clean": 0, "problems": 1, "unverified": 2}.get(result["status"], 3)


if __name__ == "__main__":
    sys.exit(main())
