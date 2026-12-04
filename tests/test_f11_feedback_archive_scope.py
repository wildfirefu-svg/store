#!/usr/bin/env python3
"""F11：反馈与「具体判断 + 档案版本」的关联校验（离线，不碰真实库）。

F11 判据是「用户反馈与具体判断、档案版本关联保存」，反例是「反馈只挂到对话，无法定位到是哪一版哪条判断」。
`api_server.api_save_feedback` 保存 `dimension` / `judgment_text` / `archive_id`；此前只校验档案**存在**，
不校验它是否属于这条分析所在的命盘——把 B 命盘的档案挂到 A 命盘的反馈上也会存下去，
那正是「定位不到是哪一版」的变体：记录看起来带版本，实际指错了对象。

本文件把这条缺口钉成可执行的回归（R-31，e459 按 e458 裁定最小修复后转正例）：
- 同命盘的档案必须被接受（正例）；
- 跨命盘的档案必须被拒绝（409，且不落库）；
- 档案缺 `chart_id` 同样拒绝（归属无法验证）；
- 不带档案的反馈维持原行为（不因档案校验被误伤）。
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import api_server as api


class _Req:
    def __init__(self, archive_id: str | None) -> None:
        self.dimension = "wealth"
        self.judgment_text = "身旺，喜食伤生财"
        self.is_accurate = True
        self.user_comment = ""
        self.archive_id = archive_id


def _patch(monkeypatch, analysis_chart: str, archive_chart: str) -> list[dict]:
    saved: list[dict] = []
    monkeypatch.setattr(
        api.data_store,
        "get_analysis",
        lambda analysis_id: {"id": analysis_id, "chart_id": analysis_chart, "archive_id": None},
    )
    monkeypatch.setattr(
        api.data_store,
        "get_archive",
        lambda archive_id: {"id": archive_id, "chart_id": archive_chart, "status": "published"},
    )
    monkeypatch.setattr(
        api.data_store,
        "save_feedback",
        lambda **kwargs: saved.append(kwargs) or {"id": "fb1", **kwargs},
    )
    return saved


def test_feedback_accepts_archive_of_same_chart(monkeypatch):
    saved = _patch(monkeypatch, analysis_chart="chart-a", archive_chart="chart-a")
    result = api.api_save_feedback("analysis-a", _Req("archive-a"))
    assert result["archive_id"] == "archive-a"
    assert saved and saved[0]["judgment_text"] == "身旺，喜食伤生财"


def test_feedback_rejects_missing_archive(monkeypatch):
    _patch(monkeypatch, analysis_chart="chart-a", archive_chart="chart-a")
    monkeypatch.setattr(api.data_store, "get_archive", lambda archive_id: None)
    with pytest.raises(api.HTTPException) as exc:
        api.api_save_feedback("analysis-a", _Req("archive-ghost"))
    assert exc.value.status_code == 404


def test_feedback_rejects_archive_of_other_chart(monkeypatch):
    saved = _patch(monkeypatch, analysis_chart="chart-a", archive_chart="chart-b")
    with pytest.raises(api.HTTPException) as exc:
        api.api_save_feedback("analysis-a", _Req("archive-b"))
    assert exc.value.status_code == 409
    assert saved == []


def test_feedback_rejects_archive_without_chart_id(monkeypatch):
    saved = _patch(monkeypatch, analysis_chart="chart-a", archive_chart="chart-a")
    monkeypatch.setattr(
        api.data_store,
        "get_archive",
        lambda archive_id: {"id": archive_id, "status": "published"},
    )
    with pytest.raises(api.HTTPException) as exc:
        api.api_save_feedback("analysis-a", _Req("archive-a"))
    assert exc.value.status_code == 409
    assert saved == []


def test_feedback_without_archive_still_saves(monkeypatch):
    saved = _patch(monkeypatch, analysis_chart="chart-a", archive_chart="chart-a")
    result = api.api_save_feedback("analysis-a", _Req(None))
    assert result["archive_id"] is None
    assert saved and saved[0]["archive_id"] is None
