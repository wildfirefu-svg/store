"""Summarise the six R-P03-1 date conflicts from the e74 verifier report.

For each conflicting row this prints the table minute, the official HKO date, the
independent real-UTC+8 instant recomputed by ``verify_solar_terms_independent.py``
(e74), and the signed time shift that would be needed for the official date to be
right. The shifts are the whole point: if every conflict needs only a sub-13-minute
shift, the disagreement is a historical computation/rounding convention difference,
not a transcription or astronomy error.

The official dates below are transcribed from HKO's online calendar PDFs
(see ``evidence/e80-hko-online-calendar-crosscheck.json`` and ``mismatches``).
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E74_PATH = os.path.join(
    ROOT,
    "docs",
    "acceptance",
    "software-delivery",
    "r13-2026-10-22",
    "evidence",
    "e74-solar-terms-v4-real-utc.json",
)

OFFICIAL_DATES = {
    "1912|小雪": "1912-11-23",
    "1913|秋分": "1913-09-24",
    "1917|大雪": "1917-12-07",
    "1927|白露": "1927-09-08",
    "1928|夏至": "1928-06-21",
    "1979|大寒": "1979-01-21",
}


def required_shift_seconds(real: dt.datetime, official_date: str) -> float:
    """Signed seconds the instant would have to move to land on the official date."""
    target = dt.date.fromisoformat(official_date)
    if real.date() == target:
        return 0.0
    if real.date() == target + dt.timedelta(days=1):
        # Real instant is just after midnight on the day following the official date.
        midnight = dt.datetime.combine(target + dt.timedelta(days=1), dt.time(0, 0))
        return -(real - midnight).total_seconds()
    if real.date() == target - dt.timedelta(days=1):
        # Real instant is just before midnight on the day before the official date.
        midnight = dt.datetime.combine(target, dt.time(0, 0))
        return (midnight - real).total_seconds()
    raise ValueError(f"{real.isoformat()} is not adjacent to {official_date}")


def collect() -> list[dict]:
    with open(E74_PATH, encoding="utf-8") as handle:
        report = json.load(handle)
    rows = {row["key"]: row for row in report["rows"]}
    conflicts = []
    for key, official_date in OFFICIAL_DATES.items():
        row = rows[key]
        real = dt.datetime.fromisoformat(row["utc8_real"])
        conflicts.append(
            {
                "key": key,
                "table": row["table"],
                "table_civil": row["utc8_model"],
                "official_date": official_date,
                "real_utc8": row["utc8_real"],
                "deviation_seconds": row["deviation_seconds"],
                "required_shift_seconds": required_shift_seconds(real, official_date),
            }
        )
    return conflicts


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", help="write the rows as JSON to this path")
    args = parser.parse_args()
    conflicts = collect()
    for row in conflicts:
        print(
            f"{row['key']}: table {row['table']} | official {row['official_date']} | "
            f"real {row['real_utc8']} | shift {row['required_shift_seconds']:+.1f}s"
        )
    shifts = [abs(row["required_shift_seconds"]) for row in conflicts]
    print(f"max |required shift| = {max(shifts):.1f}s")
    if args.out:
        with open(args.out, "x", encoding="utf-8") as handle:
            json.dump(conflicts, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
