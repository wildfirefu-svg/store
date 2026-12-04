"""跨入口工具一致性：MCP 工具与 REST `/api/tools/*` 对同一输入必须给同一结论（e637）。

e636 发现 MCP 排盘对性别静默按女命处理（R-75），说明「两个入口说的是一件事」此前从未被验证。
本文件把 REST 的 `/api/tools/*`、`/api/kb/*`、`/api/solar-time` 与 MCP 的对应工具逐一对照：
同一份出生数据、同样的参数，两边解析出的结论必须逐字段相同（不计包装层的键名差异）。
"""

from __future__ import annotations

import importlib.util
import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

REPO = Path(__file__).resolve().parents[1]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


_api = _load("api_server", REPO / "api_server.py")

try:
    _mcp = _load("mcp_server", REPO / "mcp_server.py")
except (ModuleNotFoundError, ImportError):  # 与 tests/test_mcp.py 同口径
    _mcp = None

pytestmark = pytest.mark.skipif(_mcp is None, reason="'mcp' package not installed")

BIRTH = (1990, 5, 12, 10, 30, "male", "北京")
SECOND = (1988, 11, 3, 14, 20, "female", "上海")


@pytest.fixture()
def api_client(tmp_path, monkeypatch):
    monkeypatch.setenv("BAZI_DB_PATH", str(tmp_path / "parity.db"))
    return TestClient(_api.app)


def _chart_id(api_client, birth):
    year, month, day, hour, minute, gender, location = birth
    resp = api_client.post("/api/chart", json={
        "year": year, "month": month, "day": day, "hour": hour,
        "minute": minute, "gender": gender, "location": location,
    })
    assert resp.status_code == 200, resp.text
    return resp.json()["chart_id"]


def _mcp_json(fn, *args, **kwargs):
    return json.loads(fn(*args, **kwargs))


def test_solar_time_matches(api_client):
    year, month, day, hour, minute, _gender, location = BIRTH
    rest = api_client.post("/api/solar-time", json={
        "year": year, "month": month, "day": day, "hour": hour,
        "minute": minute, "location": location,
    })
    assert rest.status_code == 200, rest.text
    rest_body = rest.json()
    mcp_body = _mcp_json(_mcp.bazi_true_solar_time, year, month, day, hour, minute, location)

    # 两边的键名不同（REST 给 original_hour/adjusted_hour/…，MCP 给 "10:19" 这类字符串），
    # 所以按语义对齐后再比：同一分钟数、同一校正量、同一方法。
    assert mcp_body["adjusted"] == f'{rest_body["adjusted_hour"]:02d}:{rest_body["adjusted_minute"]:02d}'
    assert mcp_body["offset_minutes"] == rest_body["adjustment_minutes"]
    assert mcp_body["method"] == rest_body["method"]


def test_zeri_dates_match(api_client):
    chart_id = _chart_id(api_client, BIRTH)
    rest = api_client.post("/api/tools/zeri", json={
        "chart_id": chart_id, "year": 2027, "month": 3, "purpose": "结婚", "top_n": 5,
    })
    assert rest.status_code == 200, rest.text
    year, month, day, hour, minute, gender, location = BIRTH
    mcp_body = _mcp_json(
        _mcp.bazi_zeri, year, month, day, hour, minute, gender, location,
        target_year=2027, target_month=3, purpose="结婚", top_n=5,
    )

    assert mcp_body["dates"] == rest.json()["dates"]


def test_liunian_calendar_matches(api_client):
    chart_id = _chart_id(api_client, BIRTH)
    rest = api_client.post("/api/tools/liunian", json={"chart_id": chart_id, "target_year": 2027})
    assert rest.status_code == 200, rest.text
    year, month, day, hour, minute, gender, location = BIRTH
    mcp_body = _mcp_json(
        _mcp.bazi_liunian, year, month, day, hour, minute, gender, location, target_year=2027)
    assert mcp_body == rest.json()


def test_name_eval_matches(api_client):
    chart_id = _chart_id(api_client, BIRTH)
    rest = api_client.post("/api/tools/name/eval", json={
        "chart_id": chart_id, "name": "张伟明", "gender": "male",
    })
    assert rest.status_code == 200, rest.text
    year, month, day, hour, minute, gender, location = BIRTH
    mcp_body = _mcp_json(
        _mcp.bazi_name_eval, year, month, day, hour, minute, gender, location, name="张伟明")
    assert mcp_body == rest.json()


def test_name_gen_matches(api_client):
    chart_id = _chart_id(api_client, BIRTH)
    rest = api_client.post("/api/tools/name/gen", json={
        "chart_id": chart_id, "surname": "张", "gender": "male", "top_n": 5,
    })
    assert rest.status_code == 200, rest.text
    year, month, day, hour, minute, gender, location = BIRTH
    mcp_body = _mcp_json(
        _mcp.bazi_name_gen, year, month, day, hour, minute, gender, location,
        surname="张", top_n=5)
    # MCP 把结果包成 {surname, gender, count, names}，REST 直接返回列表
    assert mcp_body["names"] == rest.json()


def test_kb_search_matches(api_client):
    rest = api_client.get("/api/kb/search", params={"q": "财运", "top": 3})
    assert rest.status_code == 200, rest.text
    mcp_body = _mcp_json(_mcp.bazi_kb_search, "财运", 3)
    assert mcp_body == rest.json()


def test_kb_stats_matches(api_client):
    rest = api_client.get("/api/kb/stats")
    assert rest.status_code == 200, rest.text
    mcp_body = _mcp_json(_mcp.bazi_kb_stats)
    assert mcp_body == rest.json()


def test_compare_matches(api_client):
    id1 = _chart_id(api_client, BIRTH)
    id2 = _chart_id(api_client, SECOND)
    rest = api_client.post("/api/tools/compare", json={"chart_id1": id1, "chart_id2": id2})
    assert rest.status_code == 200, rest.text
    mcp_body = _mcp_json(_mcp.bazi_compare, *BIRTH, *SECOND)
    assert mcp_body == rest.json()


# 未纳入对照：/api/tools/case/search 与 MCP bazi_case_search。
# 两者共用 case_retrieval，但 `mode='auto'` 会加载 sentense-transformers 稠密模型
# （paraphrase-multilingual-MiniLM-L12-v2），本机无外网时 HuggingFace 连接超时、
# 单次调用可挂数分钟，不适合放进有界回归清单。稠密分支本身属 R-21（待裁定）。
