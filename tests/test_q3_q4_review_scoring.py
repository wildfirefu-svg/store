"""Q3/Q4 人工判定计分器的机制自检（合成数据，不依赖活工作表是否已填）。"""

from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def q3():
    return _load("q3_score", "scripts/q3_semantic_support_score.py")


@pytest.fixture(scope="module")
def q4():
    return _load("q4_score", "scripts/q4_validator_review_score.py")


def _write_csv(path: Path, header: list[str], rows: list[dict]) -> Path:
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=header)
        w.writeheader()
        for r in rows:
            w.writerow(r)
    return path


# ---------------- Q3 ----------------


def test_q3_all_support_claims_100(q3, tmp_path: Path) -> None:
    rows = [{"row": str(i), "stratum": "random_locatable", "rule_id": f"r{i}", "verdict": "support"} for i in range(1, 5)]
    sheet = _write_csv(tmp_path / "q3.csv", ["row", "stratum", "rule_id", "verdict"], rows)
    s = q3.score(q3.load_rows(sheet))
    assert s["answered"] == 4 and s["invalid"] == []
    assert s["claim_100_percent"] is True
    assert s["verdict"] == "supported_100"
    assert s["support_share_strict"] == 1.0


def test_q3_one_unsupported_blocks_the_100_percent_claim(q3, tmp_path: Path) -> None:
    rows = [
        {"row": "1", "stratum": "random_locatable", "rule_id": "a", "verdict": "support"},
        {"row": "2", "stratum": "random_locatable", "rule_id": "b", "verdict": "support"},
        {"row": "3", "stratum": "t6_alias_dependent", "rule_id": "c", "verdict": "unsupported"},
    ]
    sheet = _write_csv(tmp_path / "q3.csv", ["row", "stratum", "rule_id", "verdict"], rows)
    s = q3.score(q3.load_rows(sheet))
    assert s["counts"]["unsupported"] == 1
    assert s["packet_rule_unsupported_must_be_zero"] is False
    assert s["claim_100_percent"] is False
    assert s["verdict"] == "not_100_needs_data_fix_or_downgrade"
    assert s["support_share_strict"] == pytest.approx(2 / 3, rel=1e-6)


def test_q3_partial_and_unclear_are_not_counted_as_support(q3, tmp_path: Path) -> None:
    rows = [
        {"row": "1", "stratum": "s", "rule_id": "a", "verdict": "support"},
        {"row": "2", "stratum": "s", "rule_id": "b", "verdict": "partial"},
        {"row": "3", "stratum": "s", "rule_id": "c", "verdict": "unclear"},
    ]
    sheet = _write_csv(tmp_path / "q3.csv", ["row", "stratum", "rule_id", "verdict"], rows)
    s = q3.score(q3.load_rows(sheet))
    assert s["support_share_decided"] == pytest.approx(1 / 3, rel=1e-6)
    assert s["claim_100_percent"] is False


def test_q3_incomplete_and_invalid_are_reported_not_scored(q3, tmp_path: Path) -> None:
    rows = [
        {"row": "1", "stratum": "s", "rule_id": "a", "verdict": "support"},
        {"row": "2", "stratum": "s", "rule_id": "b", "verdict": ""},
        {"row": "3", "stratum": "s", "rule_id": "c", "verdict": "maybe"},
    ]
    sheet = _write_csv(tmp_path / "q3.csv", ["row", "stratum", "rule_id", "verdict"], rows)
    s = q3.score(q3.load_rows(sheet))
    assert len(s["missing"]) == 1
    assert len(s["invalid"]) == 1
    assert s["verdict"] == "not_scored_incomplete"


def test_q3_live_sheet_is_readable_and_unfilled(q3) -> None:
    rows = q3.load_rows()
    assert len(rows) == 53
    s = q3.score(rows)
    # 真实工作表当前未填：只验证形状可读，不制造「已判定」的假象
    assert s["rows_total"] == 53
    assert s["missing"] or s["answered"] == 53


# ---------------- Q4 ----------------


def _q4_rows(blocked: list[str], passed: list[str], empty: list[str]) -> list[dict]:
    out = []
    i = 0
    for group, values in (("blocked_nonempty", blocked), ("passed_nonempty", passed), ("empty_body", empty)):
        for v in values:
            i += 1
            out.append({"row": str(i), "stratum": group, "call_id": f"c{i}", "should_block(yes/no)": v})
    return out


def test_q4_false_reject_and_false_accept_rates(q4, tmp_path: Path) -> None:
    rows = _q4_rows(blocked=["no", "no", "yes", "yes"], passed=["no", "no", "yes"], empty=["yes", "yes"])
    header = ["row", "stratum", "call_id", "should_block(yes/no)"]
    sheet = _write_csv(tmp_path / "q4.csv", header, rows)
    s = q4.score(q4.load_rows(sheet))
    assert s["false_reject"]["count"] == 2 and s["false_reject"]["denominator"] == 4
    assert s["false_reject"]["rate"] == 0.5
    assert s["false_accept"]["count"] == 1 and s["false_accept"]["denominator"] == 3
    assert s["complete"] is True
    # 误拒 0.5 > 0.20 或漏拒 >0 → 需要修校验器
    assert s["verdict"] == "needs_validator_fix"


def test_q4_clean_result_is_acceptable(q4, tmp_path: Path) -> None:
    rows = _q4_rows(blocked=["yes"] * 5, passed=["no"] * 5, empty=["yes"] * 2)
    header = ["row", "stratum", "call_id", "should_block(yes/no)"]
    sheet = _write_csv(tmp_path / "q4.csv", header, rows)
    s = q4.score(q4.load_rows(sheet))
    assert s["false_reject"]["rate"] == 0.0
    assert s["false_accept"]["rate"] == 0.0
    assert s["verdict"] == "validator_precision_acceptable"


def test_q4_proxy_baseline_is_reported_for_comparison(q4) -> None:
    rows = q4.load_rows()
    s = q4.score(rows)
    assert s["false_reject"]["proxy_baseline"] == pytest.approx(56 / 77, rel=1e-6)
    assert s["groups"] == {"blocked_nonempty": 12, "passed_nonempty": 21, "empty_body": 6}


def test_q4_incomplete_sheet_is_not_scored(q4, tmp_path: Path) -> None:
    rows = _q4_rows(blocked=["no", ""], passed=["yes"], empty=["yes"])
    header = ["row", "stratum", "call_id", "should_block(yes/no)"]
    sheet = _write_csv(tmp_path / "q4.csv", header, rows)
    s = q4.score(q4.load_rows(sheet))
    assert s["complete"] is False
    assert s["verdict"] == "not_scored_incomplete"


def test_q4_out_writes_json_report(q4, tmp_path: Path) -> None:
    out = tmp_path / "report.json"
    assert q4.main(["--out", str(out)]) == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["schema"] == "q4-validator-review-score@1"
    assert "scoring" in data
