"""Q2 core-judgment labeling worklist: blinded sheets for professional reference labels.

For each selected chart (independent natal chart, computed under one declared condition) we
compute the chart and the system's deterministic core judgments locally, then emit:

* ``--sheet``  blind CSV for two independent labelers + one adjudicator (no system values)
* ``--key``    system predictions for the coordinator only, sealed until labels and arbitration freeze
* ``--out``    JSON manifest with counts, seed, condition, selection rule and file paths

No model call, no retrieval, no network. Selection is deterministic for a seed.

Contract notes (2026-11-06 correction, e339):

* The dedupe key is the *normalized computation condition*: birth minute + canonical place
  (resolved through the engine's own location resolver, so ``Beijing`` and ``北京`` collapse to
  the same condition) + the declared engine setting fingerprint. Gender is not part of it.
* The record id embeds the same canonical place, so two records that differ only by place can
  never share an id; an unsupported place is rejected explicitly instead of silently computing
  without correction.
* ``charts_unique`` is reported twice: over the sample and over the *successfully computed*
  records. A chart that fails to compute is never counted as a delivered sample.

Usage:
    python scripts/q2_core_judgment_worklist.py --n 200 --seed 20261104
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_POOL = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22/proposals/q2-extra-identity-pool.json"
DEFAULT_OUT = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22/proposals/q2-core-judgment-worklist.json"
DEFAULT_SHEET = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22/proposals/q2-core-judgment-sheet.csv"
DEFAULT_KEY = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22/proposals/q2-core-judgment-key.csv"

SCHEMA = "q2-core-judgment-worklist@2"
DOMAIN_MIN, DOMAIN_MAX = 1900, 2100
GRADE_CHOICES = "身旺|身强|中和|身弱"
SHEET_COLUMNS = [
    "identity_id", "birth", "place", "four_pillars", "day_master",
    "labeler_a_grade", "labeler_a_pattern", "labeler_a_yongshen", "labeler_a_note",
    "labeler_b_grade", "labeler_b_pattern", "labeler_b_yongshen", "labeler_b_note",
    "adjudicated_grade", "adjudicated_pattern", "adjudicated_yongshen", "adjudicated_note",
]
KEY_COLUMNS = [
    "identity_id", "birth", "place", "system_grade", "system_grade_total",
    "system_pattern", "system_pattern_verdict", "system_yongshen", "rule_version",
]


def birth_text(item: dict) -> str:
    return (
        f"{int(item['year']):04d}-{int(item['month']):02d}-{int(item['day']):02d}"
        f"T{int(item['hour']):02d}:{int(item['minute']):02d}"
    )


PLACE_ALIASES = {
    # romanized / variant forms -> the engine's own Chinese place key
    "beijing": "北京", "peking": "北京", "北京市": "北京",
    "shanghai": "上海", "上海市": "上海",
    "guangzhou": "广州", "shenzhen": "深圳", "chengdu": "成都",
    "hangzhou": "杭州", "wuhan": "武汉", "nanjing": "南京",
    "tianjin": "天津", "xi'an": "西安", "xian": "西安", "chongqing": "重庆",
}


def resolve_place(place: str | None) -> dict | None:
    """Resolve a place string to one specific computation condition, or None if unsupported.

    The engine silently accepts unknown/coarse places: a bare ``Beijing`` only yields a
    timezone-only fallback while ``北京`` yields the real longitude correction, and an unknown
    string yields ``no_correction``. Left alone those would mix different computation
    conditions under one label, so aliases are mapped first and any coarse/unknown result is
    rejected explicitly (``None``) instead of being computed.
    """
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    import bazi_calculator

    raw = (place or "Beijing").strip()
    canonical_input = PLACE_ALIASES.get(raw.casefold(), raw)
    bazi_calculator._find_location_info(canonical_input)
    info = dict(getattr(bazi_calculator, "_solar_time_last_info", {}) or {})
    if info.get("source") in (None, "", "none", "country_fallback"):
        return None
    label = info.get("matched_city") or f"{info.get('source')}:{info.get('longitude')}:{info.get('tz_offset')}"
    return {
        "input": raw,
        "canonical": canonical_input,
        "label": label,
        "source": info.get("source"),
        "longitude": info.get("longitude"),
        "tz_offset": info.get("tz_offset"),
    }


def computation_settings() -> dict:
    """The one declared condition this batch is computed under (engine values, not guesses)."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    import bazi_calculator

    return {
        "calendar": "gregorian input + engine lunar backend",
        "lunar_backend": getattr(bazi_calculator, "LUNAR_BACKEND", "unknown"),
        "engine_version": getattr(bazi_calculator, "CALC_VERSION", "unknown"),
        "time_basis": getattr(bazi_calculator, "TIME_BASIS_CIVIL", "civil"),
        "timezone": "place-derived (Asia/Shanghai for Chinese places)",
        "true_solar": "engine default longitude correction (civil input)",
        "day_boundary": f"zi-hour switch at {getattr(bazi_calculator, 'ZI_HOUR_SWITCH_HOUR', 23)}:00",
        "place_key": "PLACE_ALIASES -> engine 地名（matched_city/longitude）；coarse/unknown 显式拒绝",
    }


def settings_fingerprint(settings: dict) -> str:
    return "|".join(str(settings.get(k, "")) for k in
                    ("engine_version", "lunar_backend", "time_basis", "day_boundary"))


def _place_label(item: dict) -> str:
    resolved = resolve_place(item.get("place"))
    if resolved is None:
        return f"unsupported:{(item.get('place') or '').strip().casefold()}"
    return resolved["label"]


def identity_key(item: dict) -> str:
    """Record id: birth minute + gender + canonical place (unique across computation conditions)."""
    return f"{birth_text(item)}|{(item.get('gender') or '').lower()}|{_place_label(item)}"


def chart_key(item: dict) -> str:
    """Dedupe key for one independent natal chart under the declared condition.

    Gender is deliberately NOT part of the key: it changes luck-cycle direction but not the
    natal chart a professional judges for 旺衰/格局/用神, so two gender variants of one birth
    are one chart. The canonical place IS part of it: a different resolved location is a
    different computation condition and must stay a separate record.
    """
    return f"{birth_text(item)}|{_place_label(item)}"


def in_domain(item: dict) -> bool:
    return DOMAIN_MIN <= int(item["year"]) <= DOMAIN_MAX


def _core_from_analysis(analysis: dict) -> dict:
    wangshuai = analysis.get("wangshuai") or {}
    pattern = analysis.get("pattern") or {}
    yongshen = analysis.get("yongshen") or {}
    yong = yongshen.get("用神") if isinstance(yongshen.get("用神"), dict) else {}
    return {
        "grade": wangshuai.get("grade") or "",
        "total": str(wangshuai.get("total") or ""),
        "pattern": pattern.get("name") or "",
        "pattern_verdict": pattern.get("verdict") or "",
        "yongshen": (yong or {}).get("ganzhi") or "",
        "rule_version": analysis.get("rule_version") or "",
    }


def _pillar_text(fp: dict) -> str:
    def _pillar(k: str) -> str:
        node = fp.get(k)
        if isinstance(node, dict):
            return f"{node.get('gan', '')}{node.get('zhi', '')}"
        return str(node or "")

    return "/".join(_pillar(k) for k in ("year", "month", "day", "hour"))


def build_worklist(pool: dict, n: int, seed: int) -> dict:
    """Select charts and compute their natal chart + core judgments (no model calls)."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    import auto_analyzer
    import bazi_calculator

    settings = computation_settings()
    settings_fp = settings_fingerprint(settings)

    items = [i for i in pool.get("items", []) if in_domain(i)]
    rejected: list[dict] = []
    supported: list[dict] = []
    for item in items:
        resolved = resolve_place(item.get("place"))
        if resolved is None:
            rejected.append({
                "identity_input": f"{birth_text(item)}|{(item.get('gender') or '').lower()}",
                "place": item.get("place"),
                "reason": "place_unsupported: 引擎无法解析该出生地，静默按无校正计算会混入不同条件",
            })
            continue
        declared = item.get("settings")
        if isinstance(declared, dict) and any(
            declared.get(k) not in (None, settings.get(k))
            for k in ("engine_version", "lunar_backend", "time_basis", "day_boundary")
        ):
            rejected.append({
                "identity_input": f"{birth_text(item)}|{(item.get('gender') or '').lower()}",
                "place": item.get("place"),
                "reason": "settings_conflict: 条目声明了与本批不同的历法/换日/引擎条件",
            })
            continue
        supported.append(item)

    # dedupe by normalized computation condition, keeping first occurrence
    seen: dict[str, dict] = {}
    for item in supported:
        key = chart_key(item)
        if key not in seen:
            seen[key] = item
    ordered = sorted(seen.values(), key=lambda i: (
        int(i["year"]), int(i["month"]), int(i["day"]), int(i["hour"]), int(i["minute"]),
        (i.get("gender") or ""), (i.get("source") or ""),
    ))
    rng = random.Random(seed)
    picked = list(ordered)
    rng.shuffle(picked)
    picked = picked[:n]

    records, skipped = [], []
    for item in sorted(picked, key=identity_key):
        key = identity_key(item)
        resolved = resolve_place(item.get("place")) or {}
        try:
            chart = bazi_calculator.compute_chart(
                int(item["year"]), int(item["month"]), int(item["day"]),
                int(item["hour"]), int(item["minute"]),
                (item.get("gender") or "male"), resolved.get("canonical") or item.get("place") or "Beijing",
            )
            analysis = auto_analyzer.auto_analyze(chart)
        except Exception as exc:  # pragma: no cover - defensive, recorded not raised
            skipped.append({"identity_id": key, "stage": "compute",
                            "reason": f"{type(exc).__name__}: {exc}"[:200]})
            continue
        dm = chart.get("day_master") or {}
        records.append({
            "identity_id": key,
            "birth": f"{key[:16].replace('T', ' ')} {(item.get('gender') or '').lower()}",
            "place": resolved.get("label") or "",
            # Pool items carry no birthplace, so ``resolve_place(None)`` returns the engine
            # default (北京). Recording the provenance keeps that assumption visible instead
            # of letting a defaulted city read as a declared one.
            "place_source": "declared" if item.get("place") else "default_beijing",
            "four_pillars": _pillar_text(chart.get("four_pillars") or {}),
            "day_master": f"{dm.get('gan', '')}{dm.get('wuxing', '')}" if isinstance(dm, dict) else str(dm),
            "source": item.get("source") or "",
            "core": _core_from_analysis(analysis),
            "chart_key": chart_key(item),
        })

    clusters: dict[str, list[str]] = {}
    for rec in records:
        clusters.setdefault(rec["four_pillars"], []).append(rec["identity_id"])
    duplicate_clusters = [
        {"four_pillars": pillars, "identity_ids": ids}
        for pillars, ids in clusters.items() if len(ids) > 1
    ]
    return {
        "schema": SCHEMA,
        "status": "prepared_not_labeled",
        "eligibility": "HOLDOUT_ELIGIBILITY_PENDING",
        "seed": seed,
        "computation_settings": settings,
        "settings_fingerprint": settings_fp,
        "requested": n,
        "pool_items": len(pool.get("items", [])),
        "pool_in_domain": len(items),
        "pool_supported": len(supported),
        "pool_rejected": len(rejected),
        "rejected": rejected,
        "pool_charts_unique": len(ordered),
        "sampled": len(picked),
        "charts_unique_sampled": len({chart_key(i) for i in picked}),
        "computed_ok": len(records),
        "computed_failed": len(skipped),
        "charts_unique_computed": len({r["chart_key"] for r in records}),
        "underfilled": len(records) < n,
        "shortfall": max(0, n - len(records)),
        "selected": len(records),
        "skipped": skipped,
        "duplicate_pillar_clusters": duplicate_clusters,
        "selection_rule": (
            "pool 按 1900–2100 支持域过滤；出生地先过 PLACE_ALIASES 映射为引擎地名再解析经纬度，"
            "coarse（仅时区）或无法解析的地点显式拒绝；"
            "按规范化计算条件（出生时刻 + 归一出生地 + 引擎条件指纹，性别不入键）去重；"
            "按 (year,month,day,hour,minute,gender,source) 排序后用 random.Random(seed).shuffle 取前 n；"
            "逐条本地排盘 + 本地规则核心判断，零模型调用；抽中即计算，失败项计入 computed_failed，不静默补抽；"
            "池条目未声明出生地时按引擎默认地（北京）计算，逐条以 place_source=default_beijing 标注，"
            "不等于该命主真实出生于北京（本批 200/200 均为默认）"
        ),
        "records": records,
    }


def write_sheet(records: list[dict], path: Path) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=SHEET_COLUMNS)
        writer.writeheader()
        for rec in records:
            writer.writerow({
                "identity_id": rec["identity_id"],
                "birth": rec["birth"],
                "place": rec["place"],
                "four_pillars": rec["four_pillars"],
                "day_master": rec["day_master"],
                **{c: "" for c in SHEET_COLUMNS[5:]},
            })


def write_key(records: list[dict], path: Path) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=KEY_COLUMNS)
        writer.writeheader()
        for rec in records:
            core = rec["core"]
            writer.writerow({
                "identity_id": rec["identity_id"],
                "birth": rec["birth"],
                "place": rec["place"],
                "system_grade": core["grade"],
                "system_grade_total": core["total"],
                "system_pattern": core["pattern"],
                "system_pattern_verdict": core["pattern_verdict"],
                "system_yongshen": core["yongshen"],
                "rule_version": core["rule_version"],
            })


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pool", type=Path, default=DEFAULT_POOL)
    parser.add_argument("--n", type=int, default=200)
    parser.add_argument("--seed", type=int, default=20261104)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--sheet", type=Path, default=DEFAULT_SHEET)
    parser.add_argument("--key", type=Path, default=DEFAULT_KEY)
    args = parser.parse_args(argv)

    pool = json.loads(args.pool.read_text(encoding="utf-8"))
    worklist = build_worklist(pool, args.n, args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    write_sheet(worklist["records"], args.sheet)
    write_key(worklist["records"], args.key)
    worklist["files"] = {
        "sheet": str(args.sheet.relative_to(ROOT)).replace("\\", "/"),
        "key": str(args.key.relative_to(ROOT)).replace("\\", "/"),
        "sheet_sha256": hashlib.sha256(args.sheet.read_bytes()).hexdigest(),
        "key_sha256": hashlib.sha256(args.key.read_bytes()).hexdigest(),
    }
    worklist["dimensions"] = ["grade(旺衰)", "pattern(格局)", "yongshen(用神)"]
    worklist["not_proved"] = [
        "标注人填写的判断本身未产生（prepared_not_labeled）",
        "未逐例核清来源/原记录、使用历史、隔离、许可与主题覆盖（正式 holdout 准入仍待逐项核验）",
        "未验证标注人与系统之间的独立性或信度",
        "抽中 200 条全部计算成功不证明池内其他条目的计算条件同样可解析",
        "出生地未经声明：池条目无 place 字段，200 条均按引擎默认 北京 计算（place_source=default_beijing），"
        "真太阳时/经度条件与命主真实出生地可能不同",
    ]
    args.out.write_text(json.dumps(worklist, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "requested": worklist["requested"],
        "sampled": worklist["sampled"],
        "computed_ok": worklist["computed_ok"],
        "computed_failed": worklist["computed_failed"],
        "charts_unique_computed": worklist["charts_unique_computed"],
        "underfilled": worklist["underfilled"],
        "pool_in_domain": worklist["pool_in_domain"],
        "pool_rejected": worklist["pool_rejected"],
        "sheet": worklist["files"]["sheet"],
        "key": worklist["files"]["key"],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
