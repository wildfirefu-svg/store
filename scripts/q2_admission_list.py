"""Q2 holdout 逐身份机械核对清单：把「谁可以进批次、为什么」做成逐行可审的机械产物。

`2026-11-07-codex-e349-adjudication.md` 之后的合同：
1. **失败必须传递**：完整审计非 clean、输入解析/绑定/计数出问题、批次为空，都不得以「逐行未命中局部规则」
   为由给通过/exit 0；全局问题与逐行问题分列，作用域不混。
2. **四柱最小格式**：恰四段、每段恰两个合法干支；日主为「天干+五行」且与该天干一致（仍只做冻结盘面
   内部自洽，不重跑排盘/天文）。
3. **状态分列**：标注进度、资格、正式分发是三个独立字段，不是「标注格从 0 变非零就晋级」的状态机。

机械条件（缺一即该行 BLOCKED）：
出生地能解析到具体经度与时区；出生分钟（含性别感知口径）与开发语料零重叠；同命盘在表内唯一；
四柱/日主格式与自洽；冻结盘面带完整系统结论与来源。
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

import q2_packet_audit as audit_mod  # noqa: E402
from q2_core_judgment_worklist import resolve_place  # noqa: E402

ACC = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22"
DEFAULT_SHEET = ACC / "proposals/q2-core-judgment-sheet.csv"
DEFAULT_KEY = ACC / "proposals/q2-core-judgment-key.csv"
DEFAULT_MANIFEST = ACC / "proposals/q2-core-judgment-worklist.json"
DEFAULT_OBLIGATIONS = ACC / "proposals/q2-dataset-obligations.json"
DEFAULT_DATASETS = str(ROOT / "benchmark/datasets/*.jsonl")

STEMS = "甲乙丙丁戊己庚辛壬癸"
BRANCHES = "子丑寅卯辰巳午未申酉戌亥"
STEM_ELEMENT = {"甲": "木", "乙": "木", "丙": "火", "丁": "火", "戊": "土", "己": "土",
                "庚": "金", "辛": "金", "壬": "水", "癸": "水"}
DAY_MASTER_RE = re.compile(rf"^([{STEMS}])([木火土金水])$")

MECHANICAL_CLEAN = "CLEAN"
MECHANICAL_BLOCKED = "BLOCKED"
LABELING_NONE = "PREPARED_NOT_LABELED"
LABELING_IN_PROGRESS = "LABELING_IN_PROGRESS"
LABELING_DONE = "LABELS_FILLED"
ELIGIBILITY_PENDING = "HOLDOUT_ELIGIBILITY_PENDING"
DISTRIBUTION_NOT_READY = "NOT_READY_FOR_FORMAL_DISTRIBUTION"

PENDING_ELIGIBILITY_ITEMS = [
    "原始个案出处与使用历史（文件级 source 不能替代）",
    "专业参考标注（≥2 名标注人 + 仲裁，含仲裁理由留痕）",
    "评测设置与口径的预注册（量表、覆盖、分组隔离）",
    "许可与再分发条件",
]


def pillar_format_problems(four_pillars: str, day_master: str) -> list[str]:
    """四柱最小格式 + 日主格式/自洽；只校验冻结资料内部，不做排盘复算。"""
    problems: list[str] = []
    text = str(four_pillars or "").strip()
    parts = [part.strip() for part in text.split("/")] if text else []
    if len(parts) != 4:
        problems.append(f"四柱不是恰四段（得到 {len(parts)} 段）")
    for index, part in enumerate(parts, start=1):
        if len(part) != 2:
            problems.append(f"第 {index} 柱不是两个字符：{part!r}")
        elif part[0] not in STEMS or part[1] not in BRANCHES:
            problems.append(f"第 {index} 柱不是合法干支：{part!r}")
    master = str(day_master or "").strip()
    match = DAY_MASTER_RE.match(master)
    if not match:
        problems.append(f"日主格式不是「天干+五行」：{master!r}")
        return problems
    stem, element = match.group(1), match.group(2)
    if STEM_ELEMENT[stem] != element:
        problems.append(f"日主五行与天干不符：{master!r}")
    if len(parts) == 4 and len(parts[2]) == 2 and parts[2][0] in STEMS and parts[2][0] != stem:
        problems.append(f"日主天干不是日柱天干：日柱 {parts[2]!r} 日主 {master!r}")
    return problems


def day_master_consistent(four_pillars: str, day_master: str) -> bool:
    """兼容入口：四柱与日主都合法且自洽才算 True。"""
    return not pillar_format_problems(four_pillars, day_master)


def chart_key_of(record: dict) -> str:
    return audit_mod._iso(record["minute"]) + "|" + record["place"]


def row_problems(record: dict, manifest_record: dict, minutes: set, genders: set, seen: dict) -> list[str]:
    """单行机械条件；`seen` 是已出现的 chart_key → 次数。"""
    problems: list[str] = []
    resolved = resolve_place(record["place"])
    if resolved is None:
        problems.append(f"出生地 {record['place']!r} 无法解析到经度校正")
    elif not str(resolved.get("longitude") or "").strip():
        problems.append(f"出生地 {record['place']!r} 只有时区没有经度")
    if record["minute"] in minutes:
        problems.append("出生分钟与开发语料重叠")
    if (record["minute"], record["gender"]) in genders:
        problems.append("出生分钟+性别与开发语料重叠")
    if seen.get(chart_key_of(record), 0) > 1:
        problems.append("同一命盘在批次内重复")
    if not manifest_record:
        problems.append("冻结盘面缺少该身份")
        return problems
    problems.extend(pillar_format_problems(manifest_record.get("four_pillars", ""),
                                           manifest_record.get("day_master", "")))
    core = manifest_record.get("core") if isinstance(manifest_record.get("core"), dict) else {}
    missing = [key for key in ("grade", "pattern", "yongshen", "rule_version") if not str(core.get(key) or "").strip()]
    if missing:
        problems.append(f"冻结盘面系统结论缺 {missing}")
    if not str(manifest_record.get("source") or "").strip():
        problems.append("冻结盘面缺来源字段")
    return problems


def status_fields(rows: list[dict], labels_filled: int, global_problems: list[str]) -> dict:
    """三个独立状态 + 机械状态；空批次、全局问题都算机械不通过。"""
    blocked_rows = [row for row in rows if row["problems"]]
    mechanical = MECHANICAL_BLOCKED if (global_problems or blocked_rows or not rows) else MECHANICAL_CLEAN
    if labels_filled <= 0:
        labeling = LABELING_NONE
    elif labels_filled >= 3 * len(rows) and rows and not blocked_rows:
        labeling = LABELING_DONE
    else:
        labeling = LABELING_IN_PROGRESS
    return {
        "mechanical": mechanical,
        "labeling": labeling if mechanical == MECHANICAL_CLEAN else LABELING_NONE,
        "eligibility": ELIGIBILITY_PENDING,
        "distribution": DISTRIBUTION_NOT_READY,
        "rows_blocked": len(blocked_rows),
        "global_problems": list(global_problems),
    }


def build(sheet: Path, key: Path, manifest: Path, obligations: Path, datasets_glob: str) -> dict:
    packet = audit_mod.audit(sheet, key, manifest, obligations, datasets_glob)
    if packet["status"] == "unverified":
        raise audit_mod.Unverified("；".join(packet["problems"]) or "审计未能核验输入")
    rows, _key_rows, row_load_problems = audit_mod.load_rows(sheet, key)
    doc = audit_mod._manifest_doc(manifest)
    records = audit_mod._sheet_records(rows)
    manifest_records, _ids, record_problems = audit_mod._manifest_record_index(doc)
    _files, facts = audit_mod._dataset_scan(audit_mod._load_obligations(obligations), datasets_glob)

    labels_filled = sum(1 for row in rows for column, value in row.items()
                        if column and column.startswith(("labeler_", "adjudicated_")) and str(value or "").strip())
    seen: dict[str, int] = {}
    for record in records:
        seen[chart_key_of(record)] = seen.get(chart_key_of(record), 0) + 1

    live: list[dict] = []
    for record in records:
        manifest_record = manifest_records.get(record["identity_id"], {})
        problems = row_problems(record, manifest_record, facts["minutes"], facts["genders"], seen)
        resolved = resolve_place(record["place"]) or {}
        live.append({
            "identity_id": record["identity_id"],
            "chart_key": chart_key_of(record),
            "place": record["place"],
            "longitude": resolved.get("longitude"),
            "timezone": resolved.get("tz_offset"),
            "four_pillars": manifest_record.get("four_pillars"),
            "day_master": manifest_record.get("day_master"),
            "source": manifest_record.get("source"),
            "problems": problems,
        })

    global_problems: list[str] = []
    if packet["status"] != "clean":
        global_problems.extend(f"完整审计：{item}" for item in packet["problems"])
    global_problems.extend(f"sheet/key 解析：{item}" for item in row_load_problems)
    global_problems.extend(f"冻结盘面记录：{item}" for item in record_problems)
    if not live:
        global_problems.append("批次为空：0 行不能给机械通过")

    status = status_fields(live, labels_filled, global_problems)
    return {
        "schema": "q2-admission-list@2",
        "generated_at": datetime.now().astimezone().replace(microsecond=0).isoformat(),
        "status": status,
        "global_problems": list(global_problems),
        "contract": {
            "mechanical": "逐行机械条件与全局审计都通过才算 CLEAN；全局失败阻断批次结论，但不会被伪造成「每一行都坏了」",
            "labeling": "标注进度：PREPARED_NOT_LABELED / LABELING_IN_PROGRESS / LABELS_FILLED，独立于资格与分发",
            "eligibility": "资格待核（来源、使用历史、评测设置、许可、覆盖/分组），需具名回执才能改变",
            "distribution": "正式 holdout 分发状态；SUPPLIER 端机械通过不改变此项",
        },
        "packet": {
            "sheet": {"path": audit_mod._rel(sheet), "sha256": audit_mod.sha256_of(sheet),
                      "bytes": sheet.stat().st_size},
            "key": {"path": audit_mod._rel(key), "sha256": audit_mod.sha256_of(key),
                    "bytes": key.stat().st_size},
            "manifest": {"path": audit_mod._rel(manifest), "sha256": audit_mod.sha256_of(manifest),
                         "bytes": manifest.stat().st_size},
            "obligations": {"path": audit_mod._rel(obligations), "sha256": audit_mod.sha256_of(obligations)},
            "settings_fingerprint": doc.get("settings_fingerprint"),
            "audit_status": packet["status"],
            "audit_problems": packet["problems"],
        },
        "counts": {
            "rows": len(live),
            "charts_unique": len(seen),
            "rows_blocked": status["rows_blocked"],
            "global_problems": len(global_problems),
            "labels_filled": labels_filled,
            "dev_dataset_cases": facts["cases"],
            "dev_dataset_minutes": len(facts["minutes"]),
        },
        "pending_eligibility_items": PENDING_ELIGIBILITY_ITEMS,
        "manual_items_not_judged": [
            "专业参考标注（≥2 名标注人 + 仲裁）尚未开始",
            "盲态分发与量表预注册需审核确认",
            "批次是否可用于正式评测由裁定决定，本文件只给机械核对",
        ],
        "rows": live,
    }


def write_csv(report: dict, path: Path) -> None:
    status = report["status"]
    packet = report["packet"]
    fields = ["identity_id", "chart_key", "place", "longitude", "timezone",
              "four_pillars", "day_master", "source", "problems",
              "mechanically_blocked", "mechanical_status", "labeling_status",
              "eligibility_status", "distribution_status",
              "packet_manifest_path", "packet_manifest_sha256", "packet_sheet_sha256"]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in report["rows"]:
            writer.writerow({
                **{key: row.get(key) for key in ("identity_id", "chart_key", "place", "longitude", "timezone",
                                                 "four_pillars", "day_master", "source")},
                "problems": "; ".join(row["problems"]),
                "mechanically_blocked": bool(row["problems"]),
                "mechanical_status": status["mechanical"],
                "labeling_status": status["labeling"],
                "eligibility_status": status["eligibility"],
                "distribution_status": status["distribution"],
                "packet_manifest_path": packet["manifest"]["path"],
                "packet_manifest_sha256": packet["manifest"]["sha256"],
                "packet_sheet_sha256": packet["sheet"]["sha256"],
            })


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Q2 holdout 逐身份机械核对清单")
    parser.add_argument("--sheet", type=Path, default=DEFAULT_SHEET)
    parser.add_argument("--key", type=Path, default=DEFAULT_KEY)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--obligations", type=Path, default=DEFAULT_OBLIGATIONS)
    parser.add_argument("--datasets", default=DEFAULT_DATASETS)
    parser.add_argument("--out-json", type=Path)
    parser.add_argument("--out-csv", type=Path)
    parser.add_argument("--check-only", action="store_true", help="只判机械准入，不写文件")
    args = parser.parse_args(argv)

    try:
        report = build(args.sheet, args.key, args.manifest, args.obligations, args.datasets)
    except audit_mod.Unverified as exc:
        print(json.dumps({"mechanical": "UNVERIFIED", "reason": str(exc)}, ensure_ascii=False, indent=2))
        return 2
    if not args.check_only:
        if args.out_json:
            args.out_json.parent.mkdir(parents=True, exist_ok=True)
            args.out_json.write_text(json.dumps(report, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        if args.out_csv:
            args.out_csv.parent.mkdir(parents=True, exist_ok=True)
            write_csv(report, args.out_csv)
    print(json.dumps({"status": report["status"], "counts": report["counts"]}, ensure_ascii=False, indent=2))
    return 0 if report["status"]["mechanical"] == MECHANICAL_CLEAN else 1


if __name__ == "__main__":
    raise SystemExit(main())
