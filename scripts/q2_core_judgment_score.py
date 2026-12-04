"""Score Q2 labels and report mechanical readiness, never final Q2 acceptance.

Reads the blind sheet (labeler columns filled by humans) and the key file (system
judgments), then reports per-dimension agreement: each labeler vs system, the
adjudicated column vs system, and labeler-A vs labeler-B, with Wilson lower bounds.

Nothing here fills labels or makes judgments: blank cells are *missing*, not wrong.
An ``无法判定`` cell is excluded from scoring and reported separately.
Uncertain coverage and unverified holdout/human provenance remain review obligations.
Exit 0 means this mode's checks are complete (at most READY_FOR_REVIEW),
1 means incomplete/insufficient/not met/pending, and 2 means input/output error.

Usage:
    python scripts/q2_core_judgment_score.py --sheet ... --key ... --out report.json
    python scripts/q2_core_judgment_score.py --sheet ... --key ... --check-only
"""

from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACC = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22"
DEFAULT_SHEET = ACC / "proposals/q2-core-judgment-sheet.csv"
DEFAULT_KEY = ACC / "proposals/q2-core-judgment-key.csv"
DEFAULT_MANIFEST = ACC / "proposals/q2-core-judgment-worklist.json"

GRADES = ("身旺", "身强", "中和", "身弱")
GRADE_BUCKETS = {"身旺": "偏强", "身强": "偏强", "中和": "中和", "身弱": "偏弱"}
YONGSHEN = ("印星", "比劫", "食伤", "财星", "官星")
UNDECIDED = "无法判定"
THRESHOLD_RATE = 0.95
THRESHOLD_WILSON = 0.90
MIN_CASES = 200
PATTERNS = ("正官", "七杀", "正财", "偏财", "正印", "偏印", "食神", "伤官",
            "月刃", "建禄", "羊刃", "无", "杂")
IMMUTABLE_COLUMNS = ("identity_id", "birth", "four_pillars", "day_master")
LABEL_COLUMNS = tuple(f"{who}_{dim}" for who in ("labeler_a", "labeler_b", "adjudicated")
                      for dim in ("grade", "pattern", "yongshen"))


def wilson_lower(successes: int, total: int, z: float = 1.96) -> float:
    """Lower bound of the Wilson score interval (95% two-sided by default)."""
    if total <= 0:
        return 0.0
    phat = successes / total
    denom = 1 + z * z / total
    centre = phat + z * z / (2 * total)
    margin = z * math.sqrt(phat * (1 - phat) / total + z * z / (4 * total * total))
    return max(0.0, (centre - margin) / denom)


def _norm_pattern(value: str) -> str:
    text = (value or "").strip().replace(" ", "")
    if text.endswith("格") and len(text) > 1:
        text = text[:-1]
    return text


def _norm_grade(value: str) -> str:
    text = (value or "").strip()
    aliases = {"身旺": "身旺", "身强": "身强", "旺": "身旺", "强": "身强",
               "中和": "中和", "平": "中和", "身弱": "身弱", "弱": "身弱"}
    return aliases.get(text, text)


def _norm_yongshen(value: str) -> str:
    text = (value or "").strip()
    aliases = {"印": "印星", "印星": "印星", "枭印": "印星",
               "比劫": "比劫", "比": "比劫", "劫": "比劫",
               "食伤": "食伤", "食神": "食伤", "伤官": "食伤",
               "财": "财星", "财星": "财星", "正财": "财星", "偏财": "财星",
               "官": "官星", "官星": "官星", "正官": "官星", "七杀": "官星", "杀": "官星"}
    return aliases.get(text, text)


DIMENSIONS = {
    "grade": ("labeler_{who}_grade", "system_grade", _norm_grade, GRADES),
    "pattern": ("labeler_{who}_pattern", "system_pattern", _norm_pattern, PATTERNS),
    "yongshen": ("labeler_{who}_yongshen", "system_yongshen", _norm_yongshen, YONGSHEN),
}


def _read_csv(path: Path, required: tuple[str, ...]) -> tuple[list[dict], list[str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        fields = reader.fieldnames or []
        problems = [f"{path.name}: 缺少列 {col}" for col in required if col not in fields]
        problems += [f"{path.name}: 重复列 {col}" for col, n in Counter(fields).items() if n > 1]
        rows = []
        for line, row in enumerate(reader, 2):
            if None in row or any(v is None for v in row.values()):
                problems.append(f"{path.name}:{line}: 列数与表头不符")
            rows.append({k: v or "" for k, v in row.items() if k is not None})
    return rows, problems


def _identity_problems(rows: list[dict], key_rows: dict[str, dict]) -> list[str]:
    ids = [r.get("identity_id", "") for r in rows]
    problems = ["sheet: 空 identity_id"] if any(not ident.strip() for ident in ids) else []
    problems += [f"sheet: 重复身份 {ident}" for ident, n in Counter(ids).items() if n > 1]
    problems += [f"sheet 身份不在 key 中: {ident}" for ident in sorted(set(ids) - set(key_rows))]
    problems += [f"key 身份不在 sheet 中: {ident}" for ident in sorted(set(key_rows) - set(ids))]
    return problems


def load_rows(sheet_path: Path, key_path: Path) -> tuple[list[dict], dict[str, dict], list[str]]:
    key_list, problems = _read_csv(key_path, ("identity_id", "birth", "rule_version") +
                                   tuple(d[1] for d in DIMENSIONS.values()))
    sheet_rows, sheet_problems = _read_csv(sheet_path, IMMUTABLE_COLUMNS + LABEL_COLUMNS)
    problems += sheet_problems
    key_rows: dict[str, dict] = {}
    for row in key_list:
        ident = row.get("identity_id", "")
        if not ident.strip() or ident in key_rows:
            problems.append(f"key: 空或重复身份 {ident!r}")
            continue
        key_rows[ident] = row
        if not row.get("birth", "").strip() or not row.get("rule_version", "").strip():
            problems.append(f"key {ident}: 缺少出生资料或规则版本")
        for dim, (_, column, norm, allowed) in DIMENSIONS.items():
            if norm(row.get(column, "")) not in allowed:
                problems.append(f"key {ident}: 非法 {dim}")
    problems += _identity_problems(sheet_rows, key_rows)
    for row in sheet_rows:
        ident = row.get("identity_id", "")
        if ident in key_rows and row.get("birth") != key_rows[ident].get("birth"):
            problems.append(f"{ident}: sheet/key 出生资料不一致")
    return sheet_rows, key_rows, problems


def _manifest_problems(path: Path, rows: list[dict], key_rows: dict[str, dict], key_path: Path) -> list[str]:
    doc = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(doc, dict) or doc.get("schema") not in (
        "q2-core-judgment-worklist@1", "q2-core-judgment-worklist@2"):
        return ["manifest: 不支持的结构或版本"]
    records = doc.get("records")
    if not isinstance(records, list) or any(not isinstance(r, dict) for r in records):
        return ["manifest: records 非法"]
    problems: list[str] = []
    ids = [r.get("identity_id") for r in records]
    if any(not isinstance(ident, str) or not ident.strip() for ident in ids) or len(set(ids)) != len(ids):
        return ["manifest: 空或重复身份"]
    if doc.get("selected") != len(records) or set(ids) != {r.get("identity_id") for r in rows}:
        problems.append("manifest: 数量或身份义务集不一致")
    if (doc.get("files") or {}).get("key_sha256") != hashlib.sha256(key_path.read_bytes()).hexdigest():
        problems.append("manifest: key SHA 不一致")
    expected = {r["identity_id"]: r for r in records}
    for row in rows:
        ident = row.get("identity_id", "")
        record = expected.get(ident, {})
        for column in IMMUTABLE_COLUMNS:
            if not record.get(column) or row.get(column) != record.get(column):
                problems.append(f"manifest {ident}: {column} 与冻结盘面不一致")
        core = record.get("core")
        if isinstance(core, dict):
            for field in ("grade", "pattern", "yongshen", "rule_version"):
                column = field if field == "rule_version" else f"system_{field}"
                if key_rows.get(ident, {}).get(column) != core.get(field):
                    problems.append(f"manifest {ident}: 系统预测 {field} 不一致")
    return problems


def validate(sheet_rows: list[dict], vocabulary: bool = True) -> dict:
    """Check completeness/vocabulary without scoring. Blank != wrong, it is missing."""
    missing = {"labeler_a": 0, "labeler_b": 0, "adjudicated": 0}
    invalid: list[str] = []
    for row in sheet_rows:
        ident = row.get("identity_id", "")
        for who in ("labeler_a", "labeler_b", "adjudicated"):
            cells = [row.get(f"labeler_{who.split('_')[-1]}_{dim}", "") for dim in DIMENSIONS] \
                if who.startswith("labeler") else [row.get(f"adjudicated_{dim}", "") for dim in DIMENSIONS]
            if not all(str(c or "").strip() for c in cells):
                missing[who] += 1
        if vocabulary:
            for who in ("labeler_a", "labeler_b", "adjudicated"):
                prefix = who if who.startswith("labeler") else "adjudicated"
                for dim, (_, _, norm, allowed) in DIMENSIONS.items():
                    value = norm(row.get(f"{prefix}_{dim}", ""))
                    if value and value not in allowed + (UNDECIDED,):
                        invalid.append(f"{ident} {prefix}_{dim}={value!r} 非法")
    return {"missing_rows": missing, "invalid_cells": invalid,
            "complete": all(v == 0 for v in missing.values()) and not invalid}


def _agree(rows: list[dict], key_rows: dict[str, dict], who: str | None) -> dict:
    """Agreement stats for one labeler column set (or adjudicated) vs system, per dimension."""
    out: dict[str, dict] = {}
    for dim, (label_tpl, key_col, norm, allowed) in DIMENSIONS.items():
        scored = hit = 0
        undecided = 0
        missing = invalid = 0
        buckets_scored = buckets_hit = 0
        for row in rows:
            ident = row.get("identity_id", "")
            if ident not in key_rows:
                continue
            key_row = key_rows[ident]
            if who is None:
                cell = row.get(f"adjudicated_{dim}", "")
            elif who.startswith("labeler"):
                suffix = who.split("_")[-1]
                cell = row.get(f"labeler_{suffix}_{dim}", "")
            else:  # pragma: no cover - defensive
                cell = ""
            value = norm(cell)
            if not value or value == UNDECIDED:
                if value == UNDECIDED:
                    undecided += 1
                else:
                    missing += 1
                continue
            if value not in allowed:
                invalid += 1
                continue
            system = norm(key_row.get(key_col, ""))
            scored += 1
            if value == system:
                hit += 1
            if dim == "grade":
                label = value if value in GRADE_BUCKETS else ""
                sys_label = system if system in GRADE_BUCKETS else ""
                if label and sys_label:
                    buckets_scored += 1
                    if GRADE_BUCKETS[label] == GRADE_BUCKETS[sys_label]:
                        buckets_hit += 1
        entry: dict[str, object] = {
            "scored": scored,
            "hit": hit,
            "rate": (hit / scored) if scored else None,
            "wilson_lower": wilson_lower(hit, scored) if scored else None,
            "undecided": undecided,
            "missing": missing,
            "invalid": invalid,
            "coverage": scored / len(rows) if rows else 0.0,
            "meets_threshold": bool(scored) and (hit / scored) >= THRESHOLD_RATE
                               and wilson_lower(hit, scored) >= THRESHOLD_WILSON,
        }
        if dim == "grade":
            entry["bucketed"] = {
                "scored": buckets_scored,
                "hit": buckets_hit,
                "rate": (buckets_hit / buckets_scored) if buckets_scored else None,
                "note": "身旺/身强 合并为「偏强」后的诊断口径，不作准入",
            }
        out[dim] = entry
    return out


def score(rows: list[dict], key_rows: dict[str, dict]) -> dict:
    result = {
        "labeler_a": _agree(rows, key_rows, "labeler_a"),
        "labeler_b": _agree(rows, key_rows, "labeler_b"),
        "adjudicated": _agree(rows, key_rows, None),
        "inter_labeler": {},
        "thresholds": {"rate": THRESHOLD_RATE, "wilson_lower": THRESHOLD_WILSON},
    }
    for dim in DIMENSIONS:
        scored = hit = 0
        for row in rows:
            a = _norm_grade(row.get(f"labeler_a_{dim}", "")) if dim == "grade" else (
                _norm_pattern(row.get(f"labeler_a_{dim}", "")) if dim == "pattern"
                else _norm_yongshen(row.get(f"labeler_a_{dim}", "")))
            b = _norm_grade(row.get(f"labeler_b_{dim}", "")) if dim == "grade" else (
                _norm_pattern(row.get(f"labeler_b_{dim}", "")) if dim == "pattern"
                else _norm_yongshen(row.get(f"labeler_b_{dim}", "")))
            if not a or not b or UNDECIDED in (a, b):
                continue
            scored += 1
            hit += int(a == b)
        result["inter_labeler"][dim] = {
            "scored": scored, "hit": hit, "rate": (hit / scored) if scored else None,
            "disagreements": scored - hit,
        }
    result["verdict"] = _verdict(result["adjudicated"])
    result["verdict"]["metric_all_meet"] = result["verdict"]["all_meet"]
    result["verdict"]["scope"] = "diagnostic_mechanical_checks_not_final_admission"
    result["verdict"]["all_meet"] = bool(
        result["verdict"]["metric_all_meet"] and validate(rows)["complete"]
        and not _identity_problems(rows, key_rows)
        and len({r.get("identity_id") for r in rows}) >= MIN_CASES
        and all(s["coverage"] == 1.0 for s in result["adjudicated"].values()))
    return result


def _verdict(adjudicated: dict) -> dict:
    per_dim = {dim: bool(stats["meets_threshold"]) for dim, stats in adjudicated.items()}
    return {
        "per_dimension": per_dim,
        "all_meet": all(per_dim.values()),
        "note": (
            "准入按仲裁列对系统值的精确一致率与 Wilson 下界判定（每维 ≥95% / ≥90%）；"
            "仅为诊断统计，不代表 holdout 资格、真人来源或最终接受；"
            "缺填不计错，无法判定单列；覆盖率不足交评审。"
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sheet", type=Path, default=DEFAULT_SHEET)
    parser.add_argument("--key", type=Path, default=DEFAULT_KEY)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--manifest", type=Path, default=None,
                        help="冻结的抽样/盘面/key 身份清单；不代表 holdout 已获人工准入")
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args(argv)

    manifest = args.manifest
    if manifest is None and args.sheet.resolve() == DEFAULT_SHEET.resolve() and args.key.resolve() == DEFAULT_KEY.resolve():
        manifest = DEFAULT_MANIFEST
    rows: list[dict] = []
    key_rows: dict[str, dict] = {}
    try:
        rows, key_rows, problems = load_rows(args.sheet, args.key)
        if manifest is not None and not problems:
            problems += _manifest_problems(manifest, rows, key_rows, args.key)
    except (OSError, ValueError, csv.Error, TypeError, AttributeError) as exc:
        problems = [f"输入读取/结构错误: {type(exc).__name__}: {exc}"]
    validation = validate(rows)
    report: dict[str, object] = {
        "schema": "q2-core-judgment-score@2",
        "counts": {"sheet_rows": len(rows), "key_rows": len(key_rows)},
        "identity_problems": problems,
        "validation": validation,
        "input_sha256": {name: hashlib.sha256(path.read_bytes()).hexdigest()
                         for name, path in (("sheet", args.sheet), ("key", args.key), ("manifest", manifest))
                         if path is not None and path.is_file()},
    }
    summary: dict[str, object] = {
        "rows": len(rows),
        "identity_problems": len(problems),
        "missing": validation["missing_rows"],
        "invalid_cells": len(validation["invalid_cells"]),
    }
    if args.check_only:
        code = 2 if problems else (0 if validation["complete"] else 1)
        summary["complete"] = validation["complete"] and not problems
    else:
        scoring = score(rows, key_rows)
        report["scoring"] = scoring
        unique = len({r.get("identity_id") for r in rows})
        if problems:
            status, code = "INPUT_ERROR", 2
        elif not validation["complete"]:
            status, code = "INCOMPLETE", 1
        elif unique < MIN_CASES:
            status, code = "INSUFFICIENT_SAMPLE", 1
        elif any(s["coverage"] < 1.0 for s in scoring["adjudicated"].values()):
            status, code = "PENDING_REVIEW", 1
        elif not scoring["verdict"]["metric_all_meet"]:
            status, code = "METRIC_NOT_MET", 1
        elif manifest is None:
            status, code = "PENDING_REVIEW", 1
        else:
            status, code = "READY_FOR_REVIEW", 0
        report["admission"] = {
            "status": status, "mechanical_checks_pass": status == "READY_FOR_REVIEW",
            "unique_cases": unique, "minimum_cases": MIN_CASES,
            "manifest_bound": manifest is not None and not problems,
            "external_review_required": ["holdout_eligibility", "human_label_provenance",
                                         "preregistered_rubric_and_coverage_policy", "final_acceptance"],
            "final_acceptance": False,
        }
        summary["metric_all_meet"] = scoring["verdict"]["metric_all_meet"]
        summary["admission"] = report["admission"]
    if args.out:
        raw = json.dumps(report, ensure_ascii=False, indent=2).encode("utf-8", errors="strict")
        try:
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("xb") as stream:
                stream.write(raw)
        except OSError as exc:
            summary["output_error"] = str(exc)
            code = 2
    print(json.dumps(summary, ensure_ascii=True))
    return code


if __name__ == "__main__":
    sys.exit(main())
