"""稳定性判据 S8（plan §8.2）：切换年份、provider/model、prompt、规则/知识/检索时，
对应身份必须变化；基础层与时段层的影响范围要正确，不能错误复用。

被测函数：api_server._build_archive_identity（条件身份的唯一构造点）。
本用例只断言「身份与影响范围」，不发起任何模型调用。
"""

from __future__ import annotations

import json

import pytest


@pytest.fixture()
def api(tmp_path, monkeypatch):
    import importlib.util
    import pathlib
    import sys

    root = pathlib.Path(__file__).resolve().parents[1]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    spec = importlib.util.spec_from_file_location("api_server_s8", root / "api_server.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    monkeypatch.setattr(module.data_store, "DB_PATH", str(tmp_path / "s8.db"))
    module.data_store.init_db()
    return module


def _make_chart(api, birth):
    """直接调 compute_chart 构造图表对象（不落库；条件身份只需要 chart 本身）。"""
    chart = api.compute_chart(
        birth["year"], birth["month"], birth["day"], birth["hour"],
        birth["minute"], birth["gender"], "Beijing",
    )
    chart_id = f"chart_{birth['year']}_{birth['month']}_{birth['day']}_{birth['hour']}"
    chart["chart_id"] = chart_id
    return {"chart_id": chart_id, "chart": chart}


BIRTH_A = {"year": 1993, "month": 7, "day": 15, "hour": 14, "minute": 0, "gender": "male"}
BIRTH_B = {"year": 1994, "month": 7, "day": 15, "hour": 14, "minute": 0, "gender": "male"}


def _identity(api, chart_id, chart, *, message="请分析我的财运", tab="sihechu",
              reasoning_mode="normal", kb_gejue=None, kb_state=None):
    factors, key = api._build_archive_identity(
        chart_id, chart, message, tab, reasoning_mode, "none", None,
        kb_gejue or [], kb_state,
    )
    return json.loads(json.dumps(factors, ensure_ascii=False, default=str)), key


def _changed_groups(before, after):
    return sorted(g for g in before if before[g] != after.get(g))


def test_s8_provider_and_model_change_provider_group_only(api, monkeypatch):
    chart_detail = _make_chart(api, BIRTH_A)
    chart = chart_detail["chart"] if "chart" in chart_detail else chart_detail
    chart_id = chart_detail.get("chart_id") or chart_detail.get("id")

    monkeypatch.setattr(api.claude_api, "get_ai_config", lambda: {"provider": "deepseek", "model": "deepseek-flash"})
    factors_a, key_a = _identity(api, chart_id, chart)

    monkeypatch.setattr(api.claude_api, "get_ai_config", lambda: {"provider": "anthropic", "model": "claude-sonnet-4-6"})
    factors_b, key_b = _identity(api, chart_id, chart)

    assert key_a != key_b, "换 provider/model 必须改变条件身份"
    changed = _changed_groups(factors_a, factors_b)
    assert changed == ["E_prompt_model"], f"只应影响提示与模型维度，实际变化 {changed}"
    assert factors_b["E_prompt_model"]["provider"] == "anthropic"


def test_s8_prompt_version_change_is_isolated(api, monkeypatch):
    detail = _make_chart(api, BIRTH_A)
    chart = detail["chart"]
    chart_id = detail["chart_id"]

    class _StubEngine:
        """只替换 prompt_version 来源，验证「换 prompt → 只动 E_prompt_model」。"""

        def __init__(self, *args, **kwargs):
            self.reasoning_mode = kwargs.get("reasoning_mode") or "normal"
            self.prompt_version = f"stub-prompt-{self.reasoning_mode}"

    monkeypatch.setattr(api, "PromptEngine", _StubEngine)

    factors_a, key_a = _identity(api, chart_id, chart, reasoning_mode="normal")
    factors_b, key_b = _identity(api, chart_id, chart, reasoning_mode="deep")

    assert key_a != key_b, "换 prompt 版本必须改变条件身份"
    assert _changed_groups(factors_a, factors_b) == ["E_prompt_model"],         "换 prompt 只应影响提示与模型维度"


def test_s8_knowledge_and_retrieval_change_isolated(api):
    detail = _make_chart(api, BIRTH_A)
    chart = detail["chart"] if "chart" in detail else detail
    chart_id = detail.get("chart_id") or detail.get("id")

    keep_a = [{"id": "bianxi_001", "text": "格局以月令为提纲"}]
    keep_b = [{"id": "bianxi_002", "text": "用神取平衡"}]
    factors_a, key_a = _identity(api, chart_id, chart, kb_gejue=keep_a,
                                 kb_state={"query": "格局 用神", "state": "ok"})
    factors_b, key_b = _identity(api, chart_id, chart, kb_gejue=keep_b,
                                 kb_state={"query": "格局 用神", "state": "ok"})
    factors_c, key_c = _identity(api, chart_id, chart, kb_gejue=keep_a,
                                 kb_state={"query": "格局 用神", "state": "degraded"})

    assert key_a != key_b, "换知识证据必须改变条件身份"
    assert key_a != key_c, "检索状态变化必须改变条件身份"
    assert _changed_groups(factors_a, factors_b) == ["D_knowledge"]
    assert _changed_groups(factors_a, factors_c) == ["D_knowledge"]


def test_s8_year_changes_base_layer_but_period_change_does_not(api):
    detail_a = _make_chart(api, BIRTH_A)
    chart_a = detail_a["chart"] if "chart" in detail_a else detail_a
    chart_id_a = detail_a.get("chart_id") or detail_a.get("id")

    detail_b = _make_chart(api, BIRTH_B)
    chart_b = detail_b["chart"] if "chart" in detail_b else detail_b
    chart_id_b = detail_b.get("chart_id") or detail_b.get("id")

    factors_a, key_a = _identity(api, chart_id_a, chart_a)
    factors_b, key_b = _identity(api, chart_id_b, chart_b, message="请分析我的1994年流年")
    assert key_a != key_b, "换年份/出生资料必须改变条件身份"

    # 基础层（图表内容）随出生变化——不能复用同一 chart 内容
    assert factors_a["C_chart_content"]["chart_sha256"] != factors_b["C_chart_content"]["chart_sha256"]

    # 仅切换时段（换 tab/message）时，基础层图表内容必须保持不变
    factors_c, key_c = _identity(api, chart_id_a, chart_a, message="请分析我的财运", tab="sihechu")
    factors_d, key_d = _identity(api, chart_id_a, chart_a, message="请分析我的财运", tab="liunian")
    assert key_c != key_d, "换时段必须改变条件身份"
    assert factors_c["C_chart_content"] == factors_d["C_chart_content"], \
        "仅换时段不得改变基础层图表内容"


def test_s8_same_inputs_reuse_and_revert_reproduces_identity(api, monkeypatch):
    detail = _make_chart(api, BIRTH_A)
    chart = detail["chart"] if "chart" in detail else detail
    chart_id = detail.get("chart_id") or detail.get("id")

    monkeypatch.setattr(api.claude_api, "get_ai_config", lambda: {"provider": "deepseek", "model": "deepseek-flash"})
    _, key_first = _identity(api, chart_id, chart)
    _, key_again = _identity(api, chart_id, chart)
    assert key_first == key_again, "同条件重复请求必须复用同一身份"

    monkeypatch.setattr(api.claude_api, "get_ai_config", lambda: {"provider": "deepseek", "model": "deepseek-v4-pro"})
    _, key_switched = _identity(api, chart_id, chart)
    assert key_switched != key_first

    monkeypatch.setattr(api.claude_api, "get_ai_config", lambda: {"provider": "deepseek", "model": "deepseek-flash"})
    _, key_back = _identity(api, chart_id, chart)
    assert key_back == key_first, "切回原 provider/model 必须复现原身份，不得产生错误复用或新身份"
