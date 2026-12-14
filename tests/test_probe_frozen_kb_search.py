"""tests/test_probe_frozen_kb_search.py —— 载荷冒烟探针的判定逻辑（不启动载荷）。"""
from __future__ import annotations

import importlib.util
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("probe_frozen_kb_search", ROOT / "scripts" / "probe_frozen_kb_search.py")
assert SPEC and SPEC.loader
probe_mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(probe_mod)


@pytest.mark.parametrize(
    ("status", "count", "expected"),
    [
        (200, 7, True),
        (200, 0, False),
        (200, None, False),
        (500, None, False),
        (None, None, False),
    ],
)
def test_verdict_requires_200_and_nonempty_results(status, count, expected):
    assert probe_mod._verdict(status, count) is expected


def test_missing_payload_is_reported_not_raised(tmp_path):
    result = probe_mod.probe(tmp_path)
    assert result["ok"] is False
    assert "XuanJiZi.exe" in result["reason"]


@pytest.mark.parametrize(
    ("status", "count", "matched_source", "expected"),
    [
        (200, 5, True, True),
        (200, 5, False, False),
        (200, 0, True, False),
        (500, None, False, False),
    ],
)
def test_topic_verdict_requires_200_count_and_matched_source(status, count, matched_source, expected):
    assert probe_mod._topic_verdict(status, count, matched_source) is expected
