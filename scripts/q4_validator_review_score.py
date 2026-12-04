"""Q4 校验器人工判定计分器（只读；工作表未填时只做形状校验）。

口径来源：`q4-validator-review-packet.md` §3/§4。
- `blocked_nonempty` 组：`should_block=no` ⇒ 误拒（false reject）。
- `passed_nonempty` 组：`should_block=yes` ⇒ 漏拒（false accept）。
- `empty_body` 组：期望 `yes`（空正文该拦）；出现 `no` 记为空正文拦截的疑虑。

输出误拒率/漏拒率的点估计与 Wilson 区间，并与代理值 0.7273（=56/77，假定「被拦全为误判」）对照。

用法：
  python scripts/q4_validator_review_score.py --check-only
  python scripts/q4_validator_review_score.py --out <路径>.json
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
SHEET = ACC / "evidence/e270-raw/q4-validator-review-sheet.csv"
PROXY_FALSE_REJECT = 56 / 77

YES_NO = {
    "yes": True, "y": True, "是": True, "true": True,
    "no": False, "n": False, "否": False, "false": False,
}


def wilson_interval(successes: int, total: int, z: float = 1.96) -> tuple[float, float]:
    if total <= 0:
        return (0.0, 1.0)
    p = successes / total
    denom = 1 + z * z / total
    centre = p + z * z / (2 * total)
    margin = z * ((p * (1 - p) / total + z * z / (4 * total * total)) ** 0.5)
    return (max(0.0, (centre - margin) / denom), min(1.0, (centre + margin) / denom))


def load_rows(sheet: Path = SHEET) -> list[dict]:
    with sheet.open(encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _group(rows: list[dict], name: str) -> list[dict]:
    return [r for r in rows if (r.get("stratum") or "").strip() == name]


def score(rows: list[dict]) -> dict:
    blocked = _group(rows, "blocked_nonempty")
    passed = _group(rows, "passed_nonempty")
    empty = _group(rows, "empty_body")

    def collect(group: list[dict]) -> tuple[list[dict], list[dict], list[dict]]:
        yes, no, missing = [], [], []
        for r in group:
            raw = (r.get("should_block(yes/no)") or "").strip().lower()
            if not raw:
                missing.append({"row": r.get("row"), "call_id": r.get("call_id")})
            elif raw in YES_NO:
                (yes if YES_NO[raw] else no).append({"row": r.get("row"), "call_id": r.get("call_id"),
                                                     "problem_type": (r.get("problem_type") or "").strip()})
            else:
                missing.append({"row": r.get("row"), "call_id": r.get("call_id"), "bad_value": raw})
        return yes, no, missing

    b_yes, b_no, b_missing = collect(blocked)
    p_yes, p_no, p_missing = collect(passed)
    e_yes, e_no, e_missing = collect(empty)

    fr = len(b_no) / len(blocked) if blocked else None
    fa = len(p_yes) / len(passed) if passed else None
    fr_ci = wilson_interval(len(b_no), len(blocked)) if blocked else None
    fa_ci = wilson_interval(len(p_yes), len(passed)) if passed else None

    complete = not (b_missing or p_missing or e_missing)

    return {
        "rows_total": len(rows),
        "groups": {
            "blocked_nonempty": len(blocked),
            "passed_nonempty": len(passed),
            "empty_body": len(empty),
        },
        "false_reject": {
            "denominator": len(blocked),
            "count": len(b_no),
            "rate": round(fr, 6) if fr is not None else None,
            "wilson_95": [round(x, 6) for x in fr_ci] if fr_ci else None,
            "proxy_baseline": round(PROXY_FALSE_REJECT, 6),
            "delta_vs_proxy": round(fr - PROXY_FALSE_REJECT, 6) if fr is not None else None,
        },
        "false_accept": {
            "denominator": len(passed),
            "count": len(p_yes),
            "rate": round(fa, 6) if fa is not None else None,
            "wilson_95": [round(x, 6) for x in fa_ci] if fa_ci else None,
            "examples": p_yes,
        },
        "empty_body": {
            "denominator": len(empty),
            "should_block_yes": len(e_yes),
            "should_block_no": [{"row": r.get("row"), "call_id": r.get("call_id")} for r in e_no],
        },
        "blocked_problem_types": sorted({item["problem_type"] for item in b_yes if item["problem_type"]}),
        "missing": b_missing + p_missing + e_missing,
        "complete": complete,
        "verdict": (
            "not_scored_incomplete"
            if not complete
            else (
                "validator_precision_acceptable"
                if (fr is not None and fr <= 0.20 and (fa is None or fa == 0.0))
                else "needs_validator_fix"
            )
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Q4 校验器人工判定计分（只读）")
    ap.add_argument("--check-only", action="store_true")
    ap.add_argument("--sheet", default=str(SHEET))
    ap.add_argument("--out")
    args = ap.parse_args(argv)

    rows = load_rows(Path(args.sheet))
    report = {
        "schema": "q4-validator-review-score@1",
        "sheet": str(Path(args.sheet).relative_to(ROOT)).replace("\\", "/"),
        "rules": {
            "false_reject": "blocked_nonempty 组中 should_block=no 的比例",
            "false_accept": "passed_nonempty 组中 should_block=yes 的比例",
            "proxy_baseline": "56/77 ≈ 0.7273（假定被拦全为误判，无人工确认）",
            "verdict_rule": "误拒率 ≤0.20 且漏拒率 ==0 ⇒ validator_precision_acceptable；否则 needs_validator_fix（本阈值是执行方给定的工程判据，需裁定人确认）",
        },
        "scoring": score(rows),
    }

    s = report["scoring"]
    print(f"rows={s['rows_total']} groups={json.dumps(s['groups'], ensure_ascii=False)} missing={len(s['missing'])}")
    print(f"false_reject={s['false_reject']['count']}/{s['false_reject']['denominator']} false_accept={s['false_accept']['count']}/{s['false_accept']['denominator']}")
    print(f"verdict={s['verdict']}")

    if args.out and not args.check_only:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="")
        print(f"wrote {out}")

    if args.check_only:
        bad = [m for m in s["missing"] if "bad_value" in m]
        if bad:
            print("RESULT: FAIL (非法 should_block 值)")
            return 1
        print("RESULT: PASS (形状可读)")
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
