"""供给层接线测试：exclude_bodies 生效方式 + 既有选择行为的刻画。

末尾三条长度与去重用例原为 ADJ-20261128-005 指出的三处缺陷，已在
第 2b 步修正（先过滤再计数、逐条跳过超长候选、主体与条件进去重键），
故按约定摘掉 xfail 转为契约用例：任何人让缺陷复活，这里立即红。
"""

from __future__ import annotations

import importlib.util
import os
import pathlib

MODULE_PATH = (
    pathlib.Path(__file__).resolve().parents[1]
    / "knowledge-base"
    / "classic_rule_supply.py"
)


def _load_module():
    spec = importlib.util.spec_from_file_location("classic_rule_supply", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


supply = _load_module()


def _rule(rule_id, rule_text, original_text, **extra):
    payload = {"id": rule_id, "rule": rule_text, "original_text": original_text}
    payload.update(extra)
    return payload


# --- exclude_bodies -------------------------------------------------------


def test_exclude_bodies_drops_rows_by_body():
    rules = [
        _rule("qtbj_001", "官星得地，主贵。", "官星得地"),
        _rule("qtbj_002", "财旺生官。", "财旺生官"),
    ]
    rows = supply.candidate_rows(rules, exclude_bodies=["官星得地"])
    assert [row["rule_id"] for row in rows] == ["qtbj_002"]


def test_exclude_bodies_normalises_whitespace_before_matching():
    rules = [_rule("qtbj_001", "官星得地，主贵。", "官 星\n得\t地")]
    assert supply.candidate_rows(rules, exclude_bodies=["官星得地"]) == []


def test_exclude_bodies_survives_rule_id_reassignment():
    """正文级排除不依赖 ID：同正文换两个 ID 也都要被挡掉。"""

    rules = [
        _rule("qtbj_new_1", "官星得地，主贵。", "官星得地"),
        _rule("qtbj_new_2", "官星得地，主贵。", "官星得地"),
    ]
    rows = supply.candidate_rows(rules, exclude_bodies=["官星得地"])
    assert rows == []


def test_exclude_bodies_ignores_blank_entries():
    rules = [_rule("qtbj_001", "官星得地，主贵。", "官星得地")]
    rows = supply.candidate_rows(rules, exclude_bodies=["", None, "   "])
    assert [row["rule_id"] for row in rows] == ["qtbj_001"]


def test_exclude_bodies_does_not_match_rule_text():
    """排除只看原文；释义恰好等于某条被排除正文时不得误伤。"""

    rules = [_rule("qtbj_001", "官星得地", "财旺生官")]
    rows = supply.candidate_rows(rules, exclude_bodies=["官星得地"])
    assert [row["rule_id"] for row in rows] == ["qtbj_001"]


def test_excluded_ids_and_bodies_combine_as_union():
    rules = [
        _rule("qtbj_001", "甲。", "甲甲"),
        _rule("qtbj_002", "乙。", "乙乙"),
        _rule("qtbj_003", "丙。", "丙丙"),
    ]
    rows = supply.candidate_rows(
        rules, excluded_ids=["qtbj_001"], exclude_bodies=["乙乙"]
    )
    assert [row["rule_id"] for row in rows] == ["qtbj_003"]


def test_exclude_bodies_default_is_noop():
    rules = [_rule("qtbj_001", "甲。", "甲甲")]
    assert supply.candidate_rows(rules) == supply.candidate_rows(
        rules, exclude_bodies=()
    )


# --- 既有行为刻画（当前应通过） -------------------------------------------


def test_select_rule_returns_no_eligible_rule_below_threshold():
    rows = supply.candidate_rows(
        [
            _rule("qtbj_001", "甲木春月。", "甲木春月喜丙"),
            _rule("qtbj_002", "甲火秋月。", "甲火秋月喜丁"),
        ]
    )
    result = supply.select_rule(["甲"], rows)
    assert result["status"] == "no_eligible_rule"
    assert result["candidate_count"] == 2
    assert result["line"] is None


def test_select_rule_returns_single_line_when_threshold_met():
    rows = supply.candidate_rows(
        [
            _rule("qtbj_001", "甲木春月。", "甲木春月喜丙"),
            _rule("qtbj_002", "乙木春月。", "乙木春月喜丙"),
            _rule("qtbj_003", "丙火春月。", "丙火春月喜壬"),
        ]
    )
    result = supply.select_rule(["春月"], rows)
    assert result["status"] == "selected"
    assert result["candidate_count"] == 3
    assert result["rule_id"] == "qtbj_001"
    assert result["candidate_rule_ids"] == ["qtbj_001"]
    assert result["line"].startswith("- 释义：")
    assert "\n" not in result["line"]
    assert len(result["line"]) <= supply.LINE_LIMIT


def test_render_line_uses_fixed_separator():
    row = {"rule_text": "甲木春月。", "original_text": "甲木春月喜丙"}
    assert supply.render_line(row) == "- 释义：甲木春月。 ｜ 原文：甲木春月喜丙"


def test_exclude_bodies_can_drop_below_threshold():
    rules = [
        _rule("qtbj_001", "甲木春月。", "甲木春月喜丙"),
        _rule("qtbj_002", "乙木春月。", "乙木春月喜丙"),
        _rule("qtbj_003", "丙火夏月。", "丙火夏月喜壬"),
    ]
    rows = supply.candidate_rows(rules, exclude_bodies=["丙火夏月喜壬"])
    assert [row["rule_id"] for row in rows] == ["qtbj_001", "qtbj_002"]
    assert supply.select_rule(["春月"], rows)["status"] == "no_eligible_rule"


# --- 已修复缺陷（ADJ-20261128-005）的回归契约 ----------------------------

def test_count_should_apply_after_line_length_filter():
    too_long = "甲" * 300
    rules = [
        _rule("qtbj_001", "甲木春月。", "甲木春月喜丙"),
        _rule("qtbj_002", "乙木春月。", "乙木春月喜丙"),
        _rule("qtbj_003", "丙火春月。", too_long),
    ]
    rows = supply.candidate_rows(rules, exclude_bodies=[])
    # 期望：第三条因超长不可渲染，过滤后只剩 2 条，未达阈值
    assert supply.select_rule(["春月"], rows)["status"] == "no_eligible_rule"


def test_should_skip_overlong_top_candidate():
    too_long = "甲" * 300
    rules = [
        _rule("qtbj_001", "甲木春月。", too_long),
        _rule("qtbj_002", "乙木春月。", "乙木春月喜丙"),
        _rule("qtbj_003", "丙火春月。", "丙火春月喜壬"),
        _rule("qtbj_004", "丁火春月。", "丁火春月喜甲"),
    ]
    rows = supply.candidate_rows(rules)
    result = supply.select_rule(["春月"], rows)
    # 期望：跳过超长的第一名，注入第二名
    assert result["status"] == "selected"
    assert result["rule_id"] == "qtbj_002"


def test_same_text_different_subject_must_not_merge():
    rules = [
        _rule("qtbj_001", "官星得地。", "官星得地", subject="男命", condition="身弱"),
        _rule("qtbj_002", "官星得地。", "官星得地", subject="女命", condition="身强"),
    ]
    rows = supply.candidate_rows(rules)
    # 期望：同文异义各自成行，共 2 条
    assert len(rows) == 2


# --- 追加片段拼法（ADJ-20261130-002 §2：查档与发送必须同一片段） ----------

def test_compose_fragment_without_line_equals_legacy_output():
    """关态/可信空态：片段与旧实现逐字节相同（否则等于偷偷改了提示词）。"""

    gejue = ["甲歌", "乙歌", "丙歌", "丁歌"]
    legacy = "\n\n## 相关经典歌诀（参考）\n" + "\n".join(f"- {g}" for g in gejue[:3])
    assert supply.compose_fragment(gejue, None) == legacy


def test_compose_fragment_with_line_keeps_three_items_total():
    gejue = ["甲歌", "乙歌", "丙歌", "丁歌"]
    line = "- 释义：官星得地 ｜ 原文：官星得地"
    fragment = supply.compose_fragment(gejue, line)
    assert fragment.endswith(line)
    assert fragment.count("- ") == 3  # 两条歌诀 + 一条规则行，绝不出现第四条
    assert "丙歌" not in fragment


def test_compose_fragment_empty_inputs_is_empty_string():
    assert supply.compose_fragment(None, None) == ""
    assert supply.compose_fragment([], None) == ""


def test_supply_state_maps_only_selected_to_selected():
    assert supply.supply_state({"status": "selected"}) == "selected"
    # 未达阈值与「候选全超长」都是「已核验、合格数为 0」，不是故障
    assert supply.supply_state({"status": "no_eligible_rule"}) == "verified_empty"
    assert supply.supply_state({"status": "line_too_long"}) == "verified_empty"


# --- 因子表接线：关态一个字节都不变（甲：条件包含） ----------------------

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _load_analysis_conditions():
    import sys

    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    import importlib

    return importlib.import_module("analysis_conditions")


def test_apply_classic_supply_off_returns_same_object():
    ac = _load_analysis_conditions()
    factors = {"D_knowledge": {"kb_version": "bazi_kb:release"}}
    out = ac.apply_classic_supply(factors, "")
    assert out is factors
    assert "classic_supply" not in out["D_knowledge"]


def test_apply_classic_supply_token_changes_key_only_when_present():
    ac = _load_analysis_conditions()
    base = {
        "D_knowledge": {"kb_version": "bazi_kb:release"},
        "G_request": {"topic": "marriage"},
    }
    with_token = ac.apply_classic_supply(base, "v3|supply=x")
    assert with_token["D_knowledge"]["classic_supply"] == "v3|supply=x"
    assert with_token["D_knowledge"]["kb_version"] == "bazi_kb:release"
    assert with_token["G_request"] == base["G_request"]
    assert "classic_supply" not in base["D_knowledge"]  # 不改入参
    assert ac.compute_condition_key(with_token) != ac.compute_condition_key(base)


# --- api_server 接线：关 / 开 / 故障三态（子进程真 import，避免污染用例） --

PROBE = r'''
import json
import os
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, {root!r})
import api_server

gejue = ["甲歌", "乙歌", "丙歌", "丁歌"]
query = "婚姻 夫妻 感情 配偶"

os.environ.pop("BAZI_CLASSIC_SUPPLY", None)
off = api_server._classic_supply_decision(query, gejue)

os.environ["BAZI_CLASSIC_SUPPLY"] = "1"
on = api_server._classic_supply_decision(query, gejue)

os.environ.pop("BAZI_CLASSIC_SUPPLY", None)
forced_on = api_server._classic_supply_decision(query, gejue, True)

os.environ["BAZI_CLASSIC_SUPPLY"] = "1"


def _boom():
    raise RuntimeError("pin mismatch")


api_server._CLASSIC_RULES_CACHE.clear()
api_server._load_classic_rules = _boom
broken = api_server._classic_supply_decision(query, gejue)

os.environ["BAZI_CLASSIC_SUPPLY"] = "1"
forced_off = api_server._classic_supply_decision(query, gejue, False)
print("@@RESULT@@" + json.dumps({{"off": off, "on": on, "forced_on": forced_on, "broken": broken, "forced_off": forced_off}}, ensure_ascii=False))
'''


def _run_probe():
    import json
    import subprocess
    import sys

    env = dict(os.environ)
    env.pop("BAZI_CLASSIC_SUPPLY", None)
    env["PYTHONUTF8"] = "1"
    proc = subprocess.run(
        [sys.executable, "-B", "-c", PROBE.format(root=str(ROOT))],
        cwd=str(ROOT), env=env, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=180,
    )
    assert proc.returncode == 0, proc.stderr[-2000:]
    marker = "@@RESULT@@"
    line = [x for x in proc.stdout.splitlines() if x.startswith(marker)][-1]
    return json.loads(line[len(marker):])


def test_api_supply_decision_off_matches_legacy_bytes():
    import hashlib

    result = _run_probe()["off"]
    gejue = ["甲歌", "乙歌", "丙歌", "丁歌"]
    legacy = "\n\n## 相关经典歌诀（参考）\n" + "\n".join(f"- {g}" for g in gejue[:3])
    assert result["state"] is None
    assert result["token"] == ""
    assert result["fragment"] == legacy
    assert result["blocks_archive"] is False


def test_api_supply_decision_on_produces_pinned_token():
    import hashlib

    result = _run_probe()["on"]
    assert result["state"] in ("selected", "verified_empty")
    assert result["token"].startswith("v3|supply=ecf621d33cbbefc0af6cdda5d21c78bc38a96a2904b48cd97009ca655c3662db")
    assert "algo=classic-select-v1:87170ea5" in result["token"]
    assert result["blocks_archive"] is False
    if result["state"] == "selected":
        assert "state=selected" in result["token"]
        block = result["token"].rsplit("block=", 1)[-1]
        assert block == hashlib.sha256(result["fragment"].encode("utf-8")).hexdigest()
    else:
        assert "state=verified_empty" in result["token"]


def test_api_supply_decision_failure_degrades_to_unverified():
    result = _run_probe()["broken"]
    assert result["state"] == "unverified"
    assert result["blocks_archive"] is True
    assert "state=unverified" in result["token"]
    gejue = ["甲歌", "乙歌", "丙歌", "丁歌"]
    legacy = "\n\n## 相关经典歌诀（参考）\n" + "\n".join(f"- {g}" for g in gejue[:3])
    assert result["fragment"] == legacy  # 故障不改变提示词


def test_request_override_forces_on_when_env_off():
    """v1.1 项 5：环境关时，请求级 override=True 走供给链并携带现行 SUPPLY_ID。"""
    result = _run_probe()["forced_on"]
    assert result["state"] in ("selected", "verified_empty")
    assert result["token"].startswith("v3|supply=ecf621d33cbbefc0af6cdda5d21c78bc38a96a2904b48cd97009ca655c3662db")
    assert result["blocks_archive"] is False


def test_request_override_forces_off_when_env_on():
    """v1.1 项 5：环境开时，请求级 override=False 关闭供给：空令牌、片段与关态逐字节一致。"""
    probe = _run_probe()
    result = probe["forced_off"]
    assert result["state"] is None
    assert result["token"] == ""
    assert result["fragment"] == probe["off"]["fragment"]
    assert result["blocks_archive"] is False


def test_probe_output_independent_of_outer_utf8_flag():
    """外层带不带 PYTHONUTF8，探针结果必须逐字节相同。

    编码固定点在 _run_probe 内部（子进程 stdout 与 env 都在函数里定死）；
    本用例防的是把固定点挪回外层环境：那样默认 GBK 环境下的中文 fragment
    会被父进程按 utf-8 解成 U+FFFD，断言静默失效而不是报错。
    """
    import json

    saved = os.environ.get("PYTHONUTF8")
    try:
        os.environ.pop("PYTHONUTF8", None)
        without_flag = _run_probe()
        os.environ["PYTHONUTF8"] = "1"
        with_flag = _run_probe()
    finally:
        os.environ.pop("PYTHONUTF8", None)
        if saved is not None:
            os.environ["PYTHONUTF8"] = saved

    def dump(result):
        return json.dumps(result, ensure_ascii=False, sort_keys=True)

    assert dump(without_flag) == dump(with_flag), (
        "外层 PYTHONUTF8 影响了探针输出：编码固定点必须留在 _run_probe 内部"
    )
