"""Tests for scripts/probe_frozen_chart_parity.py (pure parts only)."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MODULE_PATH = ROOT / "scripts" / "probe_frozen_chart_parity.py"


def _module():
    spec = importlib.util.spec_from_file_location("probe_frozen_chart_parity", MODULE_PATH)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _chart(pillars, day_master="壬", direction="顺排", age=8.0):
    keys = ("year", "month", "day", "hour")
    fp = {k: {"gan": p[0], "zhi": p[1]} for k, p in zip(keys, pillars)}
    return {
        "four_pillars": fp,
        "day_master": {"gan": day_master},
        "dayun_summary": {"direction": direction, "starting_age": age},
    }


PILLARS = ("庚午", "辛巳", "壬午", "甲辰")


def test_compare_passes_on_identical_values():
    mod = _module()
    engine = {"pillars": dict(zip(("year", "month", "day", "hour"), PILLARS)),
              "day_master": "壬", "dayun_direction": "顺排", "starting_age": 8.0}
    assert mod.compare(engine, dict(engine)) == []


def test_compare_reports_day_pillar_mismatch():
    mod = _module()
    engine = {"pillars": dict(zip(("year", "month", "day", "hour"), PILLARS)),
              "day_master": "壬", "dayun_direction": "顺排", "starting_age": 8.0}
    payload = json.loads(json.dumps(engine))
    payload["pillars"]["day"] = "丙申"
    problems = mod.compare(engine, payload)
    assert any("pillars.day" in p and "丙申" in p for p in problems)


def test_compare_reports_starting_age_and_direction():
    mod = _module()
    engine = {"pillars": dict(zip(("year", "month", "day", "hour"), PILLARS)),
              "day_master": "壬", "dayun_direction": "顺排", "starting_age": 8.0}
    payload = json.loads(json.dumps(engine))
    payload["starting_age"] = 5.0
    payload["dayun_direction"] = "逆排"
    problems = mod.compare(engine, payload)
    assert any(p.startswith("starting_age") for p in problems)
    assert any(p.startswith("dayun_direction") for p in problems)


def test_payload_and_engine_extractors_agree_on_same_chart():
    mod = _module()
    chart = _chart(PILLARS)
    case = {"id": "X", "year": 1990, "month": 5, "day": 17, "hour": 9, "gender": "male"}
    assert mod.payload_values(chart) == mod.engine_values(case, compute=lambda *a: chart)


def test_load_cases_returns_requested_rows_in_order():
    mod = _module()
    cases = mod.load_cases(ids=("RND608", "SYS0000"))
    assert [c["id"] for c in cases] == ["RND608", "SYS0000"]
    assert cases[0]["hour"] == 23


def test_load_cases_rejects_unknown_id():
    mod = _module()
    with pytest.raises(ValueError):
        mod.load_cases(ids=("NO_SUCH_CASE",))
