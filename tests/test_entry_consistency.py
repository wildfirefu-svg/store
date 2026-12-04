#!/usr/bin/env python3
"""REST 与 MCP 两个入口必须对同一出生数据给出同一结果。

两个入口背后应是同一个排盘引擎。若它们在某处分叉（时区、位置解析、节气口径、
起运方向），用户会看到「网页算出来和 MCP 算出来不一样」，而单侧测试永远发现不了。
本文件用固定样本把两边的四柱、日主、历法身份与起运口径钉在一起。

只依赖公开入口：`POST /api/chart` 与 `mcp_server.bazi_paipan`；性别一律用契约里的
`male`/`female`——非契约写法（如中文「男」）的归一口径见残留 R-75，不在此钉死。
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def api_client(tmp_path_factory):
    os.environ["BAZI_DB_PATH"] = str(tmp_path_factory.mktemp("entry-consistency") / "bazi.db")
    from fastapi.testclient import TestClient

    api = _load("api_server", REPO / "api_server.py")
    return TestClient(api.app)


try:
    _MCP = _load("mcp_server", REPO / "mcp_server.py")
except (ModuleNotFoundError, ImportError):  # 与 tests/test_mcp.py 同口径：缺 mcp 包时整文件跳过
    _MCP = None

pytestmark = pytest.mark.skipif(_MCP is None, reason="'mcp' package not installed")


@pytest.fixture(scope="module")
def mcp_module():
    return _MCP


CASES = [
    # (year, month, day, hour, minute, gender, location)
    (1993, 9, 3, 8, 30, "male", "Beijing"),
    (1990, 5, 12, 10, 30, "female", "Shanghai"),
    (2001, 12, 22, 23, 45, "male", "Urumqi"),
]
IDS = [f"{c[0]}-{c[1]:02d}-{c[2]:02d}-{c[5]}" for c in CASES]


def _api_chart(client, case) -> dict:
    y, mo, d, h, mi, gender, loc = case
    resp = client.post(
        "/api/chart",
        json={"year": y, "month": mo, "day": d, "hour": h, "minute": mi,
              "gender": gender, "location": loc},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _mcp_chart(mod, case) -> dict:
    y, mo, d, h, mi, gender, loc = case
    return json.loads(mod.bazi_paipan(y, mo, d, h, mi, gender, loc))


def _pillars(chart: dict) -> dict:
    return {k: (chart["four_pillars"][k]["gan"], chart["four_pillars"][k]["zhi"])
            for k in ("year", "month", "day", "hour")}


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_rest_and_mcp_agree_on_pillars(api_client, mcp_module, case):
    api_chart = _api_chart(api_client, case)
    mcp_chart = _mcp_chart(mcp_module, case)
    assert _pillars(api_chart) == _pillars(mcp_chart)
    assert api_chart["day_master"] == mcp_chart["day_master"]


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_rest_and_mcp_agree_on_calendar_and_engine_identity(api_client, mcp_module, case):
    api_chart = _api_chart(api_client, case)
    mcp_chart = _mcp_chart(mcp_module, case)
    for key in ("calc_version", "lunar_backend"):
        assert api_chart[key] == mcp_chart[key], key
    assert api_chart["birth_info"] == mcp_chart["birth_info"]


@pytest.mark.parametrize("case", CASES, ids=IDS)
def test_rest_and_mcp_agree_on_luck_cycle(api_client, mcp_module, case):
    api_chart = _api_chart(api_client, case)
    mcp_chart = _mcp_chart(mcp_module, case)
    api_summary = api_chart["dayun_summary"]
    mcp_summary = mcp_chart["dayun_summary"]
    for key in ("direction", "starting_age"):
        assert api_summary[key] == mcp_summary[key], key
    api_first = [(p["gan"], p["zhi"], p["start_age"]) for p in api_chart["da_yun"][:3]]
    mcp_first = [(p["gan"], p["zhi"], p["start_age"]) for p in mcp_chart["da_yun"][:3]]
    assert api_first == mcp_first


def test_gender_actually_changes_the_result(api_client, mcp_module):
    """反向校验：如果性别不改变结果，上面的「一致」就没有意义。"""
    male = (1993, 9, 3, 8, 30, "male", "Beijing")
    female = (1993, 9, 3, 8, 30, "female", "Beijing")
    api_male, api_female = _api_chart(api_client, male), _api_chart(api_client, female)
    mcp_male, mcp_female = _mcp_chart(mcp_module, male), _mcp_chart(mcp_module, female)
    assert api_male["dayun_summary"]["direction"] != api_female["dayun_summary"]["direction"]
    assert mcp_male["dayun_summary"]["direction"] == api_male["dayun_summary"]["direction"]
    assert mcp_female["dayun_summary"]["direction"] == api_female["dayun_summary"]["direction"]
    assert _pillars(api_male) == _pillars(api_female)
