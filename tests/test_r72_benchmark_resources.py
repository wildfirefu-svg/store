"""R-72：案例检索基准盘的资源根、跨 CWD 一致性与缺资源诊断。"""
from __future__ import annotations

import json
import os
import sys
import types
from pathlib import Path

import pytest
from fastapi import HTTPException

REPO = Path(__file__).resolve().parent.parent
KB = REPO / "knowledge-base"
sys.path.insert(0, str(KB))

import case_retrieval as cr  # noqa: E402


def _features(chart_path: Path) -> dict:
    return cr.extract_case_features(str(chart_path))


def _first_chart() -> Path:
    for bm in cr.BENCHMARK_CASES:
        p = REPO / "tests" / "benchmark_charts" / f'{bm["id"]}_{bm["name"]}.json'
        if p.exists():
            return p
    pytest.skip("仓库内没有基准盘")


def test_benchmark_dir_in_source_mode_points_into_repo():
    d = cr.benchmark_dir()
    assert Path(d) == REPO / "tests" / "benchmark_charts"
    assert Path(d).is_dir()


def test_benchmark_dir_uses_meipass_when_frozen(tmp_path, monkeypatch):
    meipass = tmp_path / "_internal"
    (meipass / "tests" / "benchmark_charts").mkdir(parents=True)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(meipass), raising=False)
    assert Path(cr.benchmark_dir()) == meipass / "tests" / "benchmark_charts"


def test_same_input_same_order_from_two_cwds(tmp_path, monkeypatch):
    chart = _first_chart()
    feats = _features(chart)
    monkeypatch.chdir(tmp_path)
    first = [c["id"] for c in cr.simple_match(feats, 5)]
    other = tmp_path / "nested"
    other.mkdir()
    monkeypatch.chdir(other)
    second = [c["id"] for c in cr.simple_match(feats, 5)]
    assert first and first == second


def test_missing_benchmark_dir_raises_with_path(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path / "no_such_root"), raising=False)
    feats = {"dm_wu": "水", "month_zhi": "子", "strongest_wu": "水", "wu_counts": {}}
    with pytest.raises(cr.CaseBenchmarkResourcesMissing) as ei:
        cr.simple_match(feats, 3)
    assert getattr(ei.value, "benchmark_resources_missing", False) is True
    assert "benchmark charts not found" in str(ei.value)
    assert "no_such_root" in str(ei.value)


def test_present_but_empty_dir_is_legit_zero_hit(tmp_path, monkeypatch):
    (tmp_path / "_internal" / "tests" / "benchmark_charts").mkdir(parents=True)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path / "_internal"), raising=False)
    feats = {"dm_wu": "水", "month_zhi": "子", "strongest_wu": "水", "wu_counts": {}}
    assert cr.simple_match(feats, 3) == []


def test_frozen_layout_reads_packaged_charts(tmp_path, monkeypatch):
    src = _first_chart()
    layout = tmp_path / "_internal" / "tests" / "benchmark_charts"
    layout.mkdir(parents=True)
    for bm in cr.BENCHMARK_CASES[:2]:
        p = REPO / "tests" / "benchmark_charts" / f'{bm["id"]}_{bm["name"]}.json'
        if p.exists():
            (layout / p.name).write_bytes(p.read_bytes())
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path / "_internal"), raising=False)
    feats = _features(src)
    got = cr.simple_match(feats, 5)
    assert 0 < len(got) <= 2
    assert all(Path(cr.benchmark_dir()).name == "benchmark_charts" for _ in [0])


def _fake_module(match_impl):
    """只暴露 simple_match/extract_case_features，不提供 CaseRetriever（走回退分支）。"""
    mod = types.ModuleType("fake_case_retrieval")
    mod.extract_case_features = lambda path: {}
    mod.simple_match = match_impl
    return mod


def test_rest_returns_503_on_missing_resources(monkeypatch):
    import api_server

    def boom(feats, top_n):
        raise cr.CaseBenchmarkResourcesMissing("benchmark charts not found: X")

    monkeypatch.setattr(api_server, "_get_case_retrieval", lambda: _fake_module(boom))
    monkeypatch.setattr(api_server, "_get_chart", lambda cid: {"chart_id": cid, "chart_data": {}})
    req = api_server.CaseSearchRequest(chart_id="abc", top_n=3)
    with pytest.raises(HTTPException) as ei:
        api_server.tool_case_search(req)
    assert ei.value.status_code == 503
    assert ei.value.detail["error"] == "case_resources_missing"


def test_rest_passes_through_other_errors(monkeypatch):
    import api_server

    def boom(feats, top_n):
        raise RuntimeError("other")

    monkeypatch.setattr(api_server, "_get_case_retrieval", lambda: _fake_module(boom))
    monkeypatch.setattr(api_server, "_get_chart", lambda cid: {"chart_id": cid, "chart_data": {}})
    req = api_server.CaseSearchRequest(chart_id="abc", top_n=3)
    with pytest.raises(RuntimeError):
        api_server.tool_case_search(req)


def test_benchmark_resources_reports_counts():
    info = cr.benchmark_resources()
    assert info["exists"] is True
    assert info["chart_files"] >= 1
    assert info["expected_cases"] == len(cr.BENCHMARK_CASES)
