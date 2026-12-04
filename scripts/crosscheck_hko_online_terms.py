"""Cross-check solar-term *calendar dates* against the HKO online calendar.

This is a date-level companion to ``scripts/verify_solar_terms_independent.py``:

* ``verify_solar_terms_independent.py`` judges the *time of day* of every row with
  independent astronomy (and separates real-UTC vs production clock metrics).
* This script only asks one question per row: does the calendar date in
  ``knowledge-base/solar_terms.json`` agree with the date printed in the official
  Hong Kong Observatory online calendar for that year?

The official PDFs are downloaded, not tracked: fetch
``https://www.hko.gov.hk/tc/gts/time/calendar/pdf/files/<year>.pdf`` (TC) or
``/en/...`` for each year, keep them outside the repo (``.tmp/hko_cal`` by default),
and pass ``--pdf-dir``. The PDF text layer drops the term names when read with
``pdftotext``, so the terms are recovered from their fixed month order: the HKO
calendar prints one Gregorian month per block with the two terms of that month.

Output is a JSON evidence report (created exclusively, never overwritten) that
records every compared row, the exact file digests of the PDFs used, and the
tool versions involved.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TABLE_PATH = os.path.join(ROOT, "knowledge-base", "solar_terms.json")
DEFAULT_PDF_DIR = os.path.join(ROOT, ".tmp", "hko_cal")
SOURCE_URL_TC = "https://www.hko.gov.hk/tc/gts/time/calendar/pdf/files/{year}.pdf"
SOURCE_PAGE = "https://www.hko.gov.hk/tc/gts/time/conversion.htm"

FIRST_YEAR = 1901
LAST_YEAR = 2100

# HKO prints the two terms of each Gregorian month in month order.
MONTH_TERMS = {
    1: ("小寒", "大寒"),
    2: ("立春", "雨水"),
    3: ("惊蛰", "春分"),
    4: ("清明", "谷雨"),
    5: ("立夏", "小满"),
    6: ("芒种", "夏至"),
    7: ("小暑", "大暑"),
    8: ("立秋", "处暑"),
    9: ("白露", "秋分"),
    10: ("寒露", "霜降"),
    11: ("立冬", "小雪"),
    12: ("大雪", "冬至"),
}
MONTH_RE = re.compile(r"^\s*(\d{1,2})\s+:?\s*(\d{1,2})\s*$")
SECOND_RE = re.compile(r"^\s+:?\s*(\d{1,2})\s*$")


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def pdf_text(path: str) -> str:
    result = subprocess.run(
        ["pdftotext", "-layout", path, "-"],
        check=True,
        capture_output=True,
    )
    return result.stdout.decode("utf-8", "replace")


def parse_month_days(text: str) -> dict[int, list[int]]:
    """Map Gregorian month -> the two term days printed for that month."""
    found: dict[int, list[int]] = {}
    month = None
    for line in text.splitlines():
        match = MONTH_RE.match(line)
        if match:
            month = int(match.group(1))
            found[month] = [int(match.group(2))]
            continue
        match = SECOND_RE.match(line)
        if match and month is not None:
            found[month].append(int(match.group(1)))
    return found


def parse_terms(path: str) -> tuple[dict[int, int], str | None]:
    """Return {month: [d1, d2]} flattened to {term_index: month}, plus the two days."""
    try:
        text = pdf_text(path)
    except (OSError, subprocess.CalledProcessError) as exc:
        return {}, f"pdftotext failed: {exc}"
    months = parse_month_days(text)
    if sorted(months) != list(range(1, 13)):
        return {}, f"expected months 1-12, found {sorted(months)}"
    for month, days in months.items():
        if len(days) != 2:
            return {}, f"month {month} has {len(days)} term days: {days}"
    return months, None


def load_table() -> dict[str, list]:
    with open(TABLE_PATH, encoding="utf-8") as handle:
        return json.load(handle)


def table_datetime(entry: list) -> str:
    month, day, hour, minute = (int(value) for value in entry[:4])
    return f"{month:02d}-{day:02d}T{hour:02d}:{minute:02d}"


def collect(pdf_dir: str) -> dict:
    table = load_table()
    compared: list[dict] = []
    mismatches: list[dict] = []
    parse_errors: list[dict] = []
    file_digests: dict[str, str] = {}
    missing_years: list[int] = []
    for year in range(FIRST_YEAR, LAST_YEAR + 1):
        path = os.path.join(pdf_dir, f"{year}.pdf")
        if not os.path.isfile(path):
            missing_years.append(year)
            continue
        file_digests[f"{year}.pdf"] = sha256_file(path)
        months, error = parse_terms(path)
        if error:
            parse_errors.append({"year": year, "error": error})
            continue
        for month, days in months.items():
            terms = MONTH_TERMS[month]
            for index, day in enumerate(days):
                key = f"{year}|{terms[index]}"
                official = f"{month:02d}-{day:02d}"
                entry = table.get(key)
                if entry is None:
                    parse_errors.append(
                        {"year": year, "error": f"table key missing: {key}"}
                    )
                    continue
                table_md = f"{int(entry[0]):02d}-{int(entry[1]):02d}"
                row = {
                    "key": key,
                    "official_md": official,
                    "table_md": table_md,
                    "table_datetime": table_datetime(entry),
                }
                compared.append(row)
                if official != table_md:
                    mismatches.append(row)
    covered_keys = {row["key"] for row in compared}
    uncovered = [key for key in table if key not in covered_keys]
    compared.sort(key=lambda row: row["key"])
    mismatches.sort(key=lambda row: row["key"])
    uncovered.sort()
    return {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "script": {
            "path": os.path.relpath(os.path.abspath(__file__), ROOT),
            "sha256": sha256_file(os.path.abspath(__file__)),
        },
        "source": {
            "url_template": SOURCE_URL_TC,
            "page": SOURCE_PAGE,
            "pdf_dir": os.path.relpath(os.path.abspath(pdf_dir), ROOT),
            "pdf_dir_is_tracked": False,
            "pdf_count": len(file_digests),
            "pdf_sha256": dict(sorted(file_digests.items())),
            "pdftotext": subprocess.run(
                ["pdftotext", "-v"], capture_output=True, text=True, check=False
            ).stdout.splitlines()[0],
        },
        "coverage": {
            "years_expected": LAST_YEAR - FIRST_YEAR + 1,
            "years_compared": LAST_YEAR
            - FIRST_YEAR
            + 1
            - len(missing_years)
            - len(parse_errors),
            "years_missing": missing_years,
            "rows_compared": len(compared),
            "rows_in_table": len(table),
            "rows_not_covered": len(uncovered),
            "uncovered_keys": uncovered,
        },
        "summary": {
            "match": len(compared) - len(mismatches),
            "mismatch": len(mismatches),
            "parse_errors": len(parse_errors),
        },
        "mismatches": mismatches,
        "parse_errors": parse_errors,
        "rows": compared,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf-dir", default=DEFAULT_PDF_DIR)
    parser.add_argument("--report", required=True)
    args = parser.parse_args()

    report = collect(args.pdf_dir)
    with open(args.report, "x", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2, sort_keys=True)
        handle.write("\n")

    summary = report["summary"]
    coverage = report["coverage"]
    print(
        f"rows compared: {coverage['rows_compared']} ({coverage['years_compared']} years)"
    )
    print(f"rows not covered: {coverage['rows_not_covered']}")
    print(
        f"match={summary['match']} mismatch={summary['mismatch']} "
        f"parse_errors={summary['parse_errors']}"
    )
    for row in report["mismatches"]:
        print(
            f"  {row['key']}: official {row['official_md']} vs table "
            f"{row['table_md']} ({row['table_datetime']})"
        )
    for error in report["parse_errors"]:
        print(f"  PARSE ERROR {error['year']}: {error['error']}")
    ok = (
        summary["parse_errors"] == 0
        and not coverage["years_missing"]
        and coverage["rows_not_covered"] == len(coverage["uncovered_keys"])
    )
    print(f"RESULT: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
