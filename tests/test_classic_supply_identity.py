"""classic_supply_identity 的自洽性测试（不碰产品库、不调模型）。

覆盖六件事：
1. 内置清单的字节数与 SUPPLY_ID 一致（verify_manifest 每次重算，不信任常量）。
2. 清单的成员结构完整（七成员、file 成员带 path、derived/constant 不带 path）。
3. token() 按固定语法产出；ALGO_PARAMS 常量自洽且 `selected` 必须带齐规则 ID 与块摘要。
4. 两段派生常量（40 条排除 ID、7 条章题修正）的形状与条数。
5. 两段常量的字节/摘要漂移必须抛错，且 verify_pinned_members 报 ok=False。
6. 清单能从盘上输入重算（末条读两书 all_rules.json，仅此一处读语料）。
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import pathlib

import pytest

MODULE_PATH = (
    pathlib.Path(__file__).resolve().parents[1]
    / "knowledge-base"
    / "classic_supply_identity.py"
)


def _load_module():
    spec = importlib.util.spec_from_file_location("classic_supply_identity", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


identity = _load_module()

SHA256_HEX = "a" * 64


def test_manifest_sha_matches_declared_supply_id():
    ok, sha, size = identity.verify_manifest()
    assert ok is True
    assert sha == identity.SUPPLY_ID
    assert sha == "51ae73630a23c449101131819f58e4ffee81820e995b244633ff5b09322068cd"
    assert size == identity.SUPPLY_MANIFEST_BYTES == 1275


def test_manifest_sha_is_recomputed_not_read_from_constant():
    """把常量改坏不影响重算结果——证明 SUPPLY_ID 不是被信任的输入。"""

    expected = hashlib.sha256(identity.manifest_bytes()).hexdigest()
    assert identity.manifest_sha256() == expected
    assert identity.SUPPLY_MANIFEST_JSON.encode("utf-8") == identity.manifest_bytes()


def test_manifest_is_stable_json_with_seven_members():
    payload = json.loads(identity.SUPPLY_MANIFEST_JSON)
    assert payload["schema"] == identity.SCHEMA == "classic-supply-manifest-v4"
    assert payload["book_order"] == ["qiongtongbaojian", "zipingzhenquan"]
    assert len(payload["members"]) == 7
    by_name = {member["name"]: member for member in payload["members"]}
    assert set(by_name) == {
        "rules/qiongtongbaojian",
        "rules/zipingzhenquan",
        "chapter/qiongtongbaojian",
        "chapter/zipingzhenquan",
        "excluded_rule_ids",
        "chapter_corrections",
        "topic_kw_map",
    }
    for member in payload["members"]:
        assert set(member) <= {"name", "kind", "bytes", "items", "sha256", "path"}
        assert len(member["sha256"]) == 64
        assert member["bytes"] > 0
        # 解释性文字不进规范化载荷：这是 v4 相对 v3 的唯一结构性差别
        assert "derivation" not in member
        assert "from" not in member


def test_file_members_carry_path_and_derived_members_do_not():
    payload = json.loads(identity.SUPPLY_MANIFEST_JSON)
    for member in payload["members"]:
        if member["kind"] == "file":
            assert member["path"].startswith("knowledge_base/classic_texts/")
            assert member["path"].endswith("/all_rules.json")
        else:
            assert "path" not in member


def test_algo_params_constant_is_approved_and_self_consistent():
    ok, sha, size = identity.verify_algo_params()
    assert ok is True
    assert identity.ALGO_PARAMS_BYTES == 309
    assert size == 309
    assert identity._is_sha256_hex(identity.ALGO_PARAMS_SHA)
    assert sha == identity.ALGO_PARAMS_SHA
    # 审定的定值：与用户批准的提案逐字节一致
    assert identity.ALGO_PARAMS_SHA == (
        "87170ea5aa17d0a4dbd7729f7c477a56f1b790737c93a960aea2a37db46e435d"
    )
    assert identity.ALGO_VERSION == "classic-select-v1"


def test_algo_params_payload_keeps_approved_knobs():
    payload = json.loads(identity.ALGO_PARAMS_JSON)
    assert payload["line_limit"] == 240
    assert payload["max_injected"] == 1
    assert payload["min_candidates"] == 3
    assert payload["exclude_by"] == ["id", "body"]
    assert payload["flatten"] == "all_whitespace"
    assert payload["length_filter"] == "before_count"
    assert payload["dedupe_key"] == [
        "rule_text",
        "original_text",
        "subject",
        "condition",
    ]
    assert payload["scoring"] == ["hit_count_desc", "first_hit_asc", "rule_id_asc"]
    assert payload["terms"] == ["topic_kw_map"]
    # (b) 换定：字段值就是运行期的单字符 U+0000（JSON 文本里写作 6 字符转义 \u0000）
    assert payload["separator"] == "\x00"
    assert len(payload["separator"]) == 1


def test_algo_params_separator_equals_runtime_separator():
    """(b) 换定的实质：JSON 里的 separator 与运行期分隔符是同一个字符。"""

    spec = importlib.util.spec_from_file_location(
        "classic_rule_supply_for_separator", MODULE_PATH.parent / "classic_rule_supply.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    assert json.loads(identity.ALGO_PARAMS_JSON)["separator"] == module._SEPARATOR


def test_algo_params_verify_reports_drift_on_bytes(monkeypatch):
    monkeypatch.setattr(identity, "ALGO_PARAMS_BYTES", 308)
    ok, _, size = identity.verify_algo_params()
    assert ok is False
    assert size == 309


def test_algo_params_verify_reports_drift_on_sha(monkeypatch):
    monkeypatch.setattr(identity, "ALGO_PARAMS_SHA", "0" * 64)
    ok, sha, _ = identity.verify_algo_params()
    assert ok is False
    assert sha != "0" * 64


def test_token_builds_with_approved_algo_params():
    token = identity.token(identity.STATE_VERIFIED_EMPTY)
    assert token == (
        "v3|supply=51ae73630a23c449101131819f58e4ffee81820e995b244633ff5b09322068cd"
        "|algo=classic-select-v1:"
        "87170ea5aa17d0a4dbd7729f7c477a56f1b790737c93a960aea2a37db46e435d"
        "|state=verified_empty|rule=-|block=-"
    )
    assert identity.token(identity.STATE_UNVERIFIED).endswith(
        "|state=unverified|rule=-|block=-"
    )


def test_token_rejects_unknown_state(monkeypatch):
    monkeypatch.setattr(identity, "ALGO_PARAMS_SHA", SHA256_HEX)
    with pytest.raises(ValueError, match="unknown_state"):
        identity.token("off")


def test_token_requires_rule_id_and_block_for_selected(monkeypatch):
    monkeypatch.setattr(identity, "ALGO_PARAMS_SHA", SHA256_HEX)
    with pytest.raises(ValueError, match="selected_requires_rule_id"):
        identity.token("selected", "-", SHA256_HEX)
    with pytest.raises(ValueError, match="selected_requires_block_sha256"):
        identity.token("selected", "qtbj_021_003", "-")
    with pytest.raises(ValueError, match="selected_requires_block_sha256"):
        identity.token("selected", "qtbj_021_003", "A" * 64)


def test_token_builds_exact_string_for_selected(monkeypatch):
    monkeypatch.setattr(identity, "ALGO_PARAMS_SHA", SHA256_HEX)
    token = identity.token("selected", "qtbj_021_003", "b" * 64)
    assert token == (
        "v3|supply=51ae73630a23c449101131819f58e4ffee81820e995b244633ff5b09322068cd"
        "|algo=classic-select-v1:" + SHA256_HEX +
        "|state=selected|rule=qtbj_021_003|block=" + "b" * 64
    )


def test_token_drops_rule_and_block_for_empty_states(monkeypatch):
    monkeypatch.setattr(identity, "ALGO_PARAMS_SHA", SHA256_HEX)
    for state in (identity.STATE_VERIFIED_EMPTY, identity.STATE_UNVERIFIED):
        token = identity.token(state, "qtbj_021_003", "b" * 64)
        assert token.endswith("|state=%s|rule=-|block=-" % state)


def test_three_states_are_distinct_and_closed_set():
    assert len(identity.STATES) == 3
    assert identity.STATES == frozenset(
        {"selected", "verified_empty", "unverified"}
    )
    assert "none" not in identity.STATES


# --- 两段派生常量：排除集与章题修正 ---------------------------------------


def test_excluded_rule_ids_are_forty_sorted_unique():
    ids = identity.excluded_rule_ids()
    assert len(ids) == 40
    assert list(ids) == sorted(ids)
    assert len(set(ids)) == 40
    assert ids[0] == "qtbj_008_015"
    assert ids[-1] == "zpzq_005_000"
    assert sum(1 for item in ids if item.startswith("qtbj_")) == 39
    assert sum(1 for item in ids if item.startswith("zpzq_")) == 1


def test_chapter_corrections_are_seven_rows_sorted_by_claimed():
    rows = identity.chapter_corrections()
    assert len(rows) == 7
    claimed = [row["claimed"] for row in rows]
    assert claimed == sorted(claimed)
    assert len(set(claimed)) == 7
    for row in rows:
        assert set(row) == {"actual", "claimed", "rules"}
        assert row["actual"] != row["claimed"]
        assert row["rules"] >= 1
    # 七组条数合计应等于穷通「单命中但章题错位」的规则数
    assert sum(row["rules"] for row in rows) == 141


def test_chapter_correction_map_round_trips_and_keeps_known_pairs():
    mapping = identity.chapter_correction_map()
    assert mapping["正月丙火"] == "五月丙火"
    assert mapping["正二月戊土"] == "三春戊土"
    assert mapping["三春甲木"] == "三春甲木总论"
    assert len(mapping) == 7


def test_verify_pinned_members_matches_manifest():
    ok, details = identity.verify_pinned_members()
    assert ok is True
    assert [item[0] for item in details] == [
        "excluded_rule_ids",
        "chapter_corrections",
    ]
    assert details[0][1] is True and details[1][1] is True
    assert details[0][2:] == (
        601,
        "37e3ae553a6828ccfb13e9236248f54659469db92a5807e18dbaeed71cd88802",
    )
    assert details[1][2:] == (
        461,
        "4b2c509d63db5544f34baef9a24c4bf0705e3174c1b9a7bef5d442167e690be1",
    )


def test_pinned_constants_are_verbatim_members():
    """常量文本就是清单成员的逐字节载荷，不是重新序列化的近似物。"""

    payload = json.loads(identity.SUPPLY_MANIFEST_JSON)
    members = {member["name"]: member for member in payload["members"]}
    for name, text in (
        ("excluded_rule_ids", identity.EXCLUDED_RULE_IDS_JSON),
        ("chapter_corrections", identity.CHAPTER_CORRECTIONS_JSON),
    ):
        raw = text.encode("utf-8")
        member = members[name]
        assert len(raw) == member["bytes"]
        assert hashlib.sha256(raw).hexdigest() == member["sha256"]
        assert member["kind"] == "derived"


def test_excluded_rule_ids_fail_closed_when_payload_drifts(monkeypatch):
    monkeypatch.setattr(
        identity, "EXCLUDED_RULE_IDS_JSON", identity.EXCLUDED_RULE_IDS_JSON + " "
    )
    with pytest.raises(RuntimeError, match="pinned_bytes_mismatch:excluded_rule_ids"):
        identity.excluded_rule_ids()
    ok, details = identity.verify_pinned_members()
    assert ok is False
    assert details[0][1] is False


def test_chapter_corrections_fail_closed_when_digest_drifts(monkeypatch):
    monkeypatch.setattr(identity, "CHAPTER_CORRECTIONS_SHA256", "c" * 64)
    with pytest.raises(
        RuntimeError, match="pinned_sha256_mismatch:chapter_corrections"
    ):
        identity.chapter_corrections()
    ok, details = identity.verify_pinned_members()
    assert ok is False
    assert details[1][1] is False


def _load_builder():
    spec = importlib.util.spec_from_file_location(
        "build_classic_supply_manifest",
        MODULE_PATH.parents[1] / "scripts" / "build_classic_supply_manifest.py",
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_manifest_rebuilds_from_corpus_and_keeps_number_collisions():
    """清单必须能从盘上输入重算，且章表按章名去重。

    回归：旧生成器按章节序号合并，把 ``三十九、论偏官``（1 条）吞进
    ``三十九、论偏官格``（11 条），章表记成 20/586，导致前者规则无章可查。
    """

    text, rows = _load_builder().build()
    assert text == identity.SUPPLY_MANIFEST_JSON
    assert len(rows) == len(json.loads(identity.SUPPLY_MANIFEST_JSON)["members"])

    root = MODULE_PATH.parents[1]
    chapters = {}
    for book in ("qiongtongbaojian", "zipingzhenquan"):
        payload = json.loads(
            (root / "knowledge_base" / "classic_texts" / book / "all_rules.json")
            .read_text(encoding="utf-8")
        )
        rules = payload["rules"] if isinstance(payload, dict) else payload
        chapters[book] = sorted({rule["source_chapter"] for rule in rules})

    assert len(chapters["zipingzhenquan"]) == 21
    assert "三十九、论偏官" in chapters["zipingzhenquan"]
    assert "三十九、论偏官格" in chapters["zipingzhenquan"]
    assert len(chapters["qiongtongbaojian"]) == 106
