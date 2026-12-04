"""Q3 语义支持判定计分器（只读；工作表未填时只做形状校验）。

口径来源：`q3-semantic-support-review-packet.md` §2/§3。
- verdict 四档：support / partial / unsupported / unclear。
- 包的预注册规则：`unsupported > 0` ⇒ **不得**把 Q3 描述为 100%。
- 本脚本额外给出 strict / bounded 两个视角，避免把 partial 当 support：
  * `support_share_decided` = support /（support+partial+unsupported+unclear 中已填者）
  * `support_share_strict` = support /（support+partial+unsupported）
  * `claim_100_percent` = 已填满 且 unsupported==0 且 partial==0 且 unclear==0

用法：
  python scripts/q3_semantic_support_score.py --check-only
  python scripts/q3_semantic_support_score.py --out <路径>.json
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
ACC = ROOT / "docs" / "acceptance" / "software-delivery" / "r13-2026-10-22"
SHEET = ACC / "evidence/e269-raw/q3-semantic-review-sheet.csv"
SAMPLE = ACC / "evidence/e269-raw/q3-semantic-sample.json"

VERDICTS = ("support", "partial", "unsupported", "unclear")
NORMALIZE = {
    "support": "support", "支持": "support",
    "partial": "partial", "partial_support": "partial", "部分支持": "partial",
    "unsupported": "unsupported", "不支持": "unsupported",
    "unclear": "unclear", "无法判定": "unclear",
}


def wilson_lower(successes: int, total: int, z: float = 1.96) -> float:
    if total <= 0:
        return 0.0
    p = successes / total
    denom = 1 + z * z / total
    centre = p + z * z / (2 * total)
    margin = z * ((p * (1 - p) / total + z * z / (4 * total * total)) ** 0.5)
    return max(0.0, (centre - margin) / denom)


def load_rows(sheet: Path = SHEET) -> list[dict]:
    with sheet.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def score(rows: list[dict]) -> dict:
    counts = {v: 0 for v in VERDICTS}
    invalid: list[dict] = []
    missing: list[dict] = []
    by_stratum: dict[str, dict] = {}

    for row in rows:
        raw = (row.get("verdict") or "").strip()
        key = NORMALIZE.get(raw.lower()) or NORMALIZE.get(raw)
        stratum = (row.get("stratum") or "unknown").strip() or "unknown"
        bucket = by_stratum.setdefault(stratum, {"total": 0, **{v: 0 for v in VERDICTS}})
        bucket["total"] += 1
        if not raw:
            missing.append({"row": row.get("row"), "rule_id": row.get("rule_id")})
            continue
        if key is None:
            invalid.append({"row": row.get("row"), "rule_id": row.get("rule_id"), "verdict": raw})
            continue
        counts[key] += 1
        bucket[key] += 1

    answered = sum(counts.values())
    decided_support_bearing = counts["support"] + counts["partial"] + counts["unsupported"]
    complete = answered == len(rows) and not invalid

    return {
        "rows_total": len(rows),
        "answered": answered,
        "missing": missing,
        "invalid": invalid,
        "counts": counts,
        "by_stratum": by_stratum,
        "support_share_decided": round(counts["support"] / answered, 6) if answered else None,
        "support_share_strict": (
            round(counts["support"] / decided_support_bearing, 6) if decided_support_bearing else None
        ),
        "support_wilson_lower": (
            round(wilson_lower(counts["support"], decided_support_bearing), 6)
            if decided_support_bearing else None
        ),
        "packet_rule_unsupported_must_be_zero": counts["unsupported"] == 0,
        "claim_100_percent": bool(complete) and all(counts[v] == 0 for v in ("partial", "unsupported", "unclear")),
        "verdict": (
            "not_scored_incomplete" if not complete
            else ("supported_100" if all(counts[v] == 0 for v in ("partial", "unsupported", "unclear"))
                  else "not_100_needs_data_fix_or_downgrade")
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Q3 语义支持判定计分（只读）")
    ap.add_argument("--check-only", action="store_true")
    ap.add_argument("--sheet", default=str(SHEET))
    ap.add_argument("--out")
    args = ap.parse_args(argv)

    rows = load_rows(Path(args.sheet))
    report = {
        "schema": "q3-semantic-support-score@1",
        "sheet": str(Path(args.sheet).relative_to(ROOT)).replace("\\", "/"),
        "sample": str(SAMPLE.relative_to(ROOT)).replace("\\", "/"),
        "rules": {
            "verdicts": list(VERDICTS),
            "packet_rule": "unsupported>0 ⇒ 不得把 Q3 描述为 100%（见 q3-semantic-support-review-packet.md §3）",
            "claim_100_percent": "已填满 且 partial/unsupported/unclear 均为 0",
        },
        "scoring": score(rows),
    }

    s = report["scoring"]
    print(f"rows={s['rows_total']} answered={s['answered']} missing={len(s['missing'])} invalid={len(s['invalid'])}")
    print(f"counts={json.dumps(s['counts'], ensure_ascii=False)}")
    print(f"verdict={s['verdict']}")

    if args.out and not args.check_only:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="")
        print(f"wrote {out}")

    if args.check_only:
        # 未填完属于预期状态，不算失败；非法值或缺段才失败
        if s["invalid"]:
            print("RESULT: FAIL (非法 verdict 值)")
            return 1
        print("RESULT: PASS (形状可读)")
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
