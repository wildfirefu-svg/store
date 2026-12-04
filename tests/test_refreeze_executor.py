# -*- coding: utf-8 -*-
"""refreeze_v2_executor 测试（e124 §4 + r48 §4）。"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location(
        "refreeze_v2_executor", ROOT / "scripts" / "refreeze_v2_executor.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_precheck_passes_and_is_isolated(tmp_path):
    mod = _load()
    out_dir = tmp_path / "v2"
    report = mod.run_precheck(out_dir=out_dir)
    assert report["verdict"] == "PASS", report
    assert report["equivalence_all_ok"]
    assert report["probe_double_run_byte_identical"]
    assert report["excluded_tables_all_dropped"]
    assert report["reconcile_all_ok"] and report["reconcile_rows"]
    assert report["semantic_all_ok"] and report["semantic_rows"]
    assert not [r for r in report["semantic_rows"] if not r["ok"]]
    assert report["writes_outside_out_dir"] == []
    assert report["history_unchanged"]
    for name in ("candidate_kb_snapshot.db", "equivalence_run1.json",
                 "equivalence_run2.json", "candidate_probe_run1.json",
                 "candidate_probe_run2.json", "candidate_dayun_diffs.json",
                 "candidate_manifest.json"):
        assert (out_dir / name).exists(), name


def test_history_protection_list_complete_and_fails_on_missing(tmp_path):
    mod = _load()
    # 假历史目录：清单内文件齐全
    fake = tmp_path / "p8"
    fake.mkdir()
    for name in mod._HISTORY_FILES:
        (fake / name).write_text("x", encoding="utf-8")
    d1 = mod._history_digest(fake)
    # 缺失（改名）→ FAIL
    (fake / "phase8_freeze_manifest.json").rename(fake / "p8_freeze_manifest.json")
    with pytest.raises(FileNotFoundError):
        mod._history_digest(fake)
    # 静态核验：清单含 r48 §4② 要求的三个文件
    for required in ("phase8_freeze_manifest.json", "kb_equivalence.json",
                     "computability_probe.json"):
        assert required in mod._HISTORY_FILES
    assert d1


def test_reconcile_v2_fails_on_missing_or_empty_sha_entries(tmp_path):
    mod = _load()
    m = tmp_path / "m.json"
    m.write_text("{}", encoding="utf-8")
    rows = mod._reconcile_v2(m, tmp_path)
    assert rows and rows[0]["ok"] is False and "sha_entries" in rows[0]["detail"]
    m.write_text(json.dumps({"sha_entries": {}}), encoding="utf-8")
    rows = mod._reconcile_v2(m, tmp_path)
    assert rows and rows[0]["ok"] is False and "empty" in rows[0]["detail"]
    # 缺必需产物
    m.write_text(json.dumps({"sha_entries": {"only.txt": "x"}}), encoding="utf-8")
    rows = mod._reconcile_v2(m, tmp_path)
    assert any("required artifacts missing" in r["detail"] for r in rows)


def test_semantic_checks_fail_on_bad_artifacts(tmp_path):
    """r54 §4①：语义对账分报——坏产物必须 FAIL（身份对账不可替代）。"""
    mod = _load()
    # 坏 equivalence：summary 与行数不一致
    (tmp_path / "v2_equivalence_live_vs_v2.json").write_text(json.dumps(
        {"queries": [{"query_id": "q1", "ok": True, "ids_equal": True,
                      "order_equal": True, "content_equal": True,
                      "fallback_used": False}],
         "summary": {"total": 1, "ok": 0}}), encoding="utf-8")
    # 双跑不一致的 probe
    (tmp_path / "v2_probe_run1.json").write_text(
        '{"schema_version":"1.0","engine":{},"items":[]}', encoding="utf-8")
    (tmp_path / "v2_probe_run2.json").write_text('{"x":1}', encoding="utf-8")
    # total 不一致的 dayun
    (tmp_path / "v2_dayun_diffs.json").write_text(
        json.dumps({"items": [{"a": 1}], "total": 5}), encoding="utf-8")
    # 自哈希入 sha_entries 的 manifest
    (tmp_path / "v2_manifest.json").write_text(json.dumps(
        {"sha_entries": {"v2_manifest.json": "x"}}), encoding="utf-8")
    required = ["v2_equivalence_live_vs_v2.json", "v2_probe_run1.json",
                "v2_probe_run2.json", "v2_dayun_diffs.json",
                "v2_manifest.json"]
    rows = mod._semantic_checks(tmp_path, required,
                                tmp_path / "v2_manifest.json")
    bad = {r["file"] for r in rows if not r["ok"]}
    assert {"v2_equivalence_live_vs_v2.json", "v2_probe_run1.json",
            "v2_dayun_diffs.json", "v2_manifest.json"} <= bad


def test_dry_run_real_inputs_no_writes():
    mod = _load()
    report = mod.run_dry_run()
    assert report["verdict"] == "PASS"
    assert report["out_dir_pre_created"] is False
    assert not Path(report["planned_out_dir"]).exists()  # 零写入
    assert report["inputs_missing"] == []
    ids = report["input_identities"]
    names = {r["name"] for r in ids}
    assert {"gejue_core", "required_knowledge", "kb_query_set", "mingli_160",
            "prod_db", "solar_terms"} <= names
    for r in ids:
        if r.get("exists"):
            assert len(r["sha256"]) == 64 and "git" in r
    statuses = {s["action"]: s["status"] for s in report["plan"]["steps"]}
    not_run = [k for k, v in statuses.items() if v == "NOT_RUN"]
    assert len(not_run) >= 2  # probe 双跑 + dayun 差异未运行
    assert len(report["test_integration_checklist"]) >= 5
    assert any(t["future_binding"] == "v2"
               for t in report["test_integration_checklist"])
    # r54 §4③：古籍 blob 绑定测试必须留原链
    blob = next(t for t in report["test_integration_checklist"] if "blob" in t["test"])
    assert blob["future_binding"] == "original"
    # r54 §4②：依赖身份 + 统一派生
    deps = report["dependency_identities"]
    assert {"interpreter", "lunar_python", "bazi_calculator"} <= set(deps)
    assert deps["bazi_calculator"]["sha256"]
    outs = report["plan"]["planned_outputs"]
    assert outs and all(o.startswith(report["planned_out_dir"]) for o in outs)


def test_reconcile_interface_static_no_side_effect_import(tmp_path):
    mod = _load()
    # 坏语法 p8_reconcile.py：若实现做 import/exec 将炸 → 证明纯静态
    fake = tmp_path / "p8"
    fake.mkdir()
    (fake / "p8_reconcile.py").write_text("def broken(:\n", encoding="utf-8")
    info = mod._reconcile_interface_static(fake)
    assert info["check_functions"] == []
    assert "静态" in info["conclusion"]


def test_precheck_refuses_existing_out_dir(tmp_path):
    mod = _load()
    out_dir = tmp_path / "v2"
    out_dir.mkdir()
    (out_dir / "keep.txt").write_text("precious", encoding="utf-8")
    with pytest.raises(SystemExit, match="已存在"):
        mod.run_precheck(out_dir=out_dir)
    assert (out_dir / "keep.txt").read_text(encoding="utf-8") == "precious"


def test_execute_is_fail_closed_without_registered_authorization():
    mod = _load()
    with pytest.raises(SystemExit, match="REFUSE"):
        mod.run_execute()


# ---------- e131 §4 复核：负例矩阵与精确性 ----------

def test_semantic_equivalence_recompute_catches_fake_summary(tmp_path):
    """行全 False + 摘要自报 ok=total → 必须拒（e131 §4③ 反例）。"""
    mod = _load()
    (tmp_path / "v2_equivalence_live_vs_v2.json").write_text(json.dumps(
        {"queries": [{"query_id": "q1", "ok": False, "ids_equal": True,
                      "order_equal": True, "content_equal": True,
                      "fallback_used": True}],
         "summary": {"total": 1, "ok": 1}}), encoding="utf-8")
    rows = mod._semantic_checks(
    tmp_path, ["v2_equivalence_live_vs_v2.json"], tmp_path / "m.json")
    eq = [r for r in rows if "equivalence" in r["file"]]
    assert eq and eq[0]["ok"] is False


def test_semantic_probe_total_mismatch_and_status_legality(tmp_path):
    """items=1/summary.total=999 拒；合法四态放行；未知状态拒；e132 §4 义务集
    绑定（未提供→FAIL；缺必需案例→FAIL；义务集覆盖→PASS）。"""
    mod = _load()
    items = [{"item_id": "i1", "computability_status": "missing_input"}]
    good = {"schema_version": "1.0", "engine": {}, "items": items,
            "summary": {"total": 1, "missing_input": 1}}
    (tmp_path / "v2_probe_run1.json").write_text(json.dumps(good),
                                                 encoding="utf-8")
    (tmp_path / "v2_probe_run2.json").write_text(json.dumps(good),
                                                 encoding="utf-8")
    required = ["v2_probe_run1.json", "v2_probe_run2.json"]
    (tmp_path / "m.json").write_text(
        json.dumps({"sha_entries": {"x": "y"}}), encoding="utf-8")
    # 未提供义务集 → FAIL（e132 §4：数量自洽不能证明覆盖完整）
    rows = mod._semantic_checks(tmp_path, required, tmp_path / "m.json")
    assert any("obligation set not provided" in r["detail"]
               for r in rows if "probe" in r["file"])
    # 义务集覆盖 {"i1"} → PASS
    oblig = {n: {"i1"} for n in required}
    assert all(r["ok"] for r in mod._semantic_checks(
        tmp_path, required, tmp_path / "m.json",
        expected_probe_item_ids=oblig))
    # 义务集含缺失案例（probe 删 c2 反例）→ FAIL
    assert any(not r["ok"] for r in mod._semantic_checks(
        tmp_path, required, tmp_path / "m.json",
        expected_probe_item_ids={n: {"i1", "c2-it1"} for n in required}))
    # total 不一致
    bad = dict(good, summary={"total": 999, "missing_input": 1})
    (tmp_path / "v2_probe_run1.json").write_text(json.dumps(bad),
                                                 encoding="utf-8")
    assert any(not r["ok"] for r in mod._semantic_checks(
        tmp_path, required, tmp_path / "m.json",
        expected_probe_item_ids=oblig))
    # 未知状态
    bad2 = dict(good, items=[dict(items[0], computability_status="weird")],
                summary={"total": 1, "weird": 1})
    (tmp_path / "v2_probe_run1.json").write_text(json.dumps(bad2),
                                                 encoding="utf-8")
    assert any(not r["ok"] for r in mod._semantic_checks(
        tmp_path, required, tmp_path / "m.json",
        expected_probe_item_ids=oblig))


# ---------- e133 §4.1/4.2：重复行/源 ID 非法 + 比较源绑定 ----------

def _probe_doc(items):
    return {"schema_version": "1.0", "engine": {}, "items": items,
            "summary": {"total": len(items)}}


def test_semantic_equivalence_duplicate_and_invalid_ids(tmp_path):
    """e133 §4.1：义务覆盖完整后追加重复 query_id 仍拒；源义务集重复/非法拒。"""
    mod = _load()
    rows_q = [{"query_id": "q1", "ok": True, "ids_equal": True,
               "order_equal": True, "content_equal": True,
               "fallback_used": False}]
    dup = rows_q + [dict(rows_q[0])]  # 完整覆盖 + 重复行
    (tmp_path / "v2_equivalence_live_vs_v2.json").write_text(json.dumps(
        {"queries": dup, "summary": {"total": 2, "ok": 2}}),
        encoding="utf-8")
    (tmp_path / "m.json").write_text(
        json.dumps({"sha_entries": {"x": "y"}}), encoding="utf-8")
    # 义务集 {q1}（转 set 后会静默合并）→ 必须仍拒（行重复）
    rows = mod._semantic_checks(
        tmp_path, ["v2_equivalence_live_vs_v2.json"], tmp_path / "m.json",
        expected_equivalence_ids={"v2_equivalence_live_vs_v2.json": {"q1"}})
    assert any("duplicate" in r["detail"] for r in rows
               if "equivalence" in r["file"])
    # 源义务集含非法 id（空串）→ 拒
    rows = mod._semantic_checks(
        tmp_path, ["v2_equivalence_live_vs_v2.json"], tmp_path / "m.json",
        expected_equivalence_ids={"v2_equivalence_live_vs_v2.json": ["q1", ""]})
    assert any("invalid/duplicate" in r["detail"] for r in rows
               if "equivalence" in r["file"])
    # 源义务集重复 id → 拒（set() 合并前校验）
    rows = mod._semantic_checks(
        tmp_path, ["v2_equivalence_live_vs_v2.json"], tmp_path / "m.json",
        expected_equivalence_ids={"v2_equivalence_live_vs_v2.json":
                                  ["q1", "q1"]})
    assert any("invalid/duplicate" in r["detail"] for r in rows
               if "equivalence" in r["file"])
    # 正常小集合正例：无重复、义务覆盖 → ok
    (tmp_path / "v2_equivalence_live_vs_v2.json").write_text(json.dumps(
        {"queries": rows_q, "summary": {"total": 1, "ok": 1}}),
        encoding="utf-8")
    rows = mod._semantic_checks(
        tmp_path, ["v2_equivalence_live_vs_v2.json"], tmp_path / "m.json",
        expected_equivalence_ids={"v2_equivalence_live_vs_v2.json": {"q1"}})
    assert all(r["ok"] for r in rows if "equivalence" in r["file"])


def _dayun_fixture(tmp_path, baseline_items, candidate_items):
    mod = _load()
    b = _probe_doc(baseline_items)
    c = _probe_doc(candidate_items)
    (tmp_path / "v2_probe_run1.json").write_text(json.dumps(b),
                                                encoding="utf-8")
    (tmp_path / "v2_probe_variant.json").write_text(json.dumps(c),
                                                    encoding="utf-8")
    diff = mod._diff_probe_outputs(b, c)
    diff.update({"baseline": "v2_probe_run1.json",
                 "baseline_sha256": mod._sha256(
                     tmp_path / "v2_probe_run1.json"),
                 "candidate": "v2_probe_variant.json",
                 "candidate_sha256": mod._sha256(
                     tmp_path / "v2_probe_variant.json")})
    (tmp_path / "v2_dayun_diffs.json").write_text(json.dumps(diff),
                                                 encoding="utf-8")
    (tmp_path / "v2_manifest.json").write_text(
        json.dumps({"sha_entries": {"x": "y"}}), encoding="utf-8")
    return mod


_BIND = {"v2_dayun_diffs.json": {
    "baseline": {"path": "v2_probe_run1.json", "sha256": None},
    "candidate": {"path": "v2_probe_variant.json", "sha256": None}}}


def _fill_sha(mod, tmp_path, bind):
    import hashlib
    for spec in bind.values():
        for role in ("baseline", "candidate"):
            fp = tmp_path / spec[role]["path"]
            spec[role]["sha256"] = hashlib.sha256(
                fp.read_bytes()).hexdigest()
    return bind


def test_semantic_dayun_source_binding(tmp_path):
    """e133 §4.2：未绑定拒；错身份拒；坏结构（{}）拒；绑定+义务覆盖放行。"""
    base_items = [{"item_id": "i1", "computability_status": "computable",
                   "result": {"days": 10.5}}]
    cand_items = [{"item_id": "i1", "computability_status": "computable",
                   "result": {"days": 8.23}}]
    mod = _dayun_fixture(tmp_path, base_items, cand_items)
    bind = _fill_sha(mod, tmp_path, json.loads(json.dumps(_BIND)))
    oblig = {"v2_probe_run1.json": {"i1"},
             "v2_probe_variant.json": {"i1"}}
    # 未绑定（不传 dayun_source_bindings）→ FAIL
    rows = mod._semantic_checks(
        tmp_path, ["v2_dayun_diffs.json"], tmp_path / "v2_manifest.json",
        expected_probe_item_ids=oblig)
    assert any("not bound" in r["detail"] for r in rows
               if "dayun" in r["file"])
    # 错身份（declared sha 改错）→ FAIL
    wrong = json.loads(json.dumps(bind))
    wrong["v2_dayun_diffs.json"]["baseline"]["sha256"] = "0" * 64
    rows = mod._semantic_checks(
        tmp_path, ["v2_dayun_diffs.json"], tmp_path / "v2_manifest.json",
        expected_probe_item_ids=oblig, dayun_source_bindings=wrong)
    assert any("identity mismatch" in r["detail"] for r in rows
               if "dayun" in r["file"])
    # 坏结构：比较源替换为 {}（差异函数把它当空列表自报空差异）→ 必须拒
    # 先重绑 {} 的真实 SHA，使结构校验（而非身份校验）成为拒因
    (tmp_path / "v2_probe_variant.json").write_text("{}", encoding="utf-8")
    bad_bind = _fill_sha(mod, tmp_path, json.loads(json.dumps(_BIND)))
    rows = mod._semantic_checks(
        tmp_path, ["v2_dayun_diffs.json"], tmp_path / "v2_manifest.json",
        expected_probe_item_ids=oblig, dayun_source_bindings=bad_bind)
    assert any("not a valid probe" in r["detail"] for r in rows
               if "dayun" in r["file"])
    # 绑定+义务覆盖+结构有效 → ok（真实差异复算一致）
    mod2 = _dayun_fixture(tmp_path, base_items, cand_items)
    bind2 = _fill_sha(mod2, tmp_path, json.loads(json.dumps(_BIND)))
    rows = mod2._semantic_checks(
        tmp_path, ["v2_dayun_diffs.json"], tmp_path / "v2_manifest.json",
        expected_probe_item_ids=oblig, dayun_source_bindings=bind2)
    assert any(r["ok"] and "bound+valid" in r["detail"]
               for r in rows if "dayun" in r["file"])


def test_diff_probe_outputs_exact_and_zero():
    mod = _load()
    a = {"schema_version": "1.0", "items": [
        {"item_id": "i1", "computability_status": "computable",
         "result": {"x": 1, "days": 10.5}},
        {"item_id": "i2", "computability_status": "computable",
         "result": {"y": 2}}]}
    assert mod._diff_probe_outputs(a, a)["total"] == 0  # 同值零差异
    b = json.loads(json.dumps(a))
    b["items"][0]["result"]["days"] = 8.23
    d = mod._diff_probe_outputs(a, b)
    assert d["total"] == 1
    it = d["items"][0]
    assert (it["item_id"], it["field"]) == ("i1", "result.days")
    assert (it["old"], it["new"]) == (10.5, 8.23)


def test_reconcile_v2_default_excludes_manifest_and_fails_self_hash(tmp_path):
    """默认集合不含 manifest；manifest 进 sha_entries 必须 FAIL（e131 §4②）。"""
    mod = _load()
    assert "v2_manifest.json" not in mod._V2_SHA_ARTIFACTS
    assert "v2_manifest.json" in mod._V2_EXPECTED_ARTIFACTS
    m = tmp_path / "v2_manifest.json"
    m.write_text(json.dumps(
        {"sha_entries": {"v2_manifest.json": "x"}}), encoding="utf-8")
    rows = mod._reconcile_v2(m, tmp_path)
    assert any("self" in r["detail"] or "manifest" in r["detail"]
               for r in rows if not r["ok"])
    # 缺内部产物 → FAIL
    m.write_text(json.dumps(
        {"sha_entries": {"v2_equivalence_live_vs_v2.json": "x"}}),
        encoding="utf-8")
    rows = mod._reconcile_v2(m, tmp_path)
    assert any("required artifacts missing" in r["detail"] for r in rows)


def test_dry_run_dependency_unknown_makes_not_ready(monkeypatch, tmp_path):
    """依赖版本未知 → NOT_READY（e131 §4⑤）。"""
    mod = _load()
    real = mod._dependency_identities
    monkeypatch.setattr(mod, "_dependency_identities",
                        lambda: {**real(), "numpy": {"version": None}})
    report = mod.run_dry_run(out_dir_planned=tmp_path / "v2")
    assert report["verdict"] == "NOT_READY"
    assert any(i["kind"] == "dependency_unknown" and i["name"] == "numpy"
               for i in report["insufficient"])


def test_test_integration_checklist_node_ids_and_bindings():
    mod = _load()
    cl = {t["test"]: t["future_binding"]
          for t in mod._TEST_INTEGRATION_CHECKLIST}
    assert len(cl) >= 5
    assert any(k.endswith("test_blob_sha_matches_frozen_commit")
               and v == "original" for k, v in cl.items())
    assert any(v == "v2" for v in cl.values())
    assert any("TestClassicTextsFreeze" in k or "TestKbEquivalence" in k
               or "TestComputabilityProbe" in k or "TestReconcileSubtype" in k
               for k in cl)


# ---------- e132 §4：源义务绑定 / dayun 缺链拒绝 / 聚合检查入口 ----------

def test_semantic_equivalence_obligation_binding(tmp_path):
    """e132 §4：equivalence 义务集——未提供/空集/多出/缺失 query_id 均 FAIL。"""
    mod = _load()
    name = "v2_equivalence_live_vs_v2.json"
    (tmp_path / name).write_text(json.dumps(
        {"queries": [{"query_id": "q1", "ok": True, "ids_equal": True,
                      "order_equal": True, "content_equal": True,
                      "fallback_used": False}],
         "summary": {"total": 1, "ok": 1}}), encoding="utf-8")
    (tmp_path / "m.json").write_text(
        json.dumps({"sha_entries": {"x": "y"}}), encoding="utf-8")
    rows = mod._semantic_checks(tmp_path, [name], tmp_path / "m.json")
    assert any("obligation set not provided" in r["detail"] for r in rows)
    assert all(r["ok"] for r in mod._semantic_checks(
        tmp_path, [name], tmp_path / "m.json",
        expected_equivalence_ids={name: {"q1"}}))
    for oblig in ({name: set()}, {name: {"q1", "q2"}}, {name: {"qx"}}):
        assert any(not r["ok"] for r in mod._semantic_checks(
            tmp_path, [name], tmp_path / "m.json",
            expected_equivalence_ids=oblig))


def test_dayun_missing_comparison_sources_fails(tmp_path):
    """e132 §4：dayun 比较源缺失/不可解析 → FAIL（废除放行分支）。"""
    mod = _load()
    name = "candidate_dayun_diffs.json"
    (tmp_path / name).write_text(json.dumps(
        {"schema_version": "1.0", "items": [], "total": 0,
         "baseline": "nope1.json", "candidate": "nope2.json"}),
        encoding="utf-8")
    (tmp_path / "m.json").write_text(
        json.dumps({"sha_entries": {"x": "y"}}), encoding="utf-8")
    rows = mod._semantic_checks(tmp_path, [name], tmp_path / "m.json")
    d = [r for r in rows if name in r["file"]]
    assert d and d[0]["ok"] is False and "comparison sources" in d[0]["detail"]


def test_full_v2_checks_aggregates_identity_and_semantics(tmp_path):
    """e132 §4：聚合入口 = 身份 ∧ 语义合取——SHA 被改但语义坏 → ok=False。"""
    mod = _load()
    name = "candidate_probe_run1.json"
    good = {"schema_version": "1.0", "engine": {}, "items": [
        {"item_id": "i1", "computability_status": "missing_input"}],
        "summary": {"total": 1, "missing_input": 1}}
    (tmp_path / name).write_text(json.dumps(good), encoding="utf-8")
    m = tmp_path / "v2_manifest.json"
    import hashlib as _h
    sha = _h.sha256((tmp_path / name).read_bytes()).hexdigest()
    m.write_text(json.dumps({"sha_entries": {name: sha}}), encoding="utf-8")
    required = [name]
    # 语义义务缺失 → 聚合 FAIL（即使身份全对）
    full = mod._full_v2_checks(tmp_path, required, m)
    assert full["ok"] is False
    # 义务覆盖 → 全对 ok=True
    full2 = mod._full_v2_checks(
        tmp_path, required, m,
        expected_probe_item_ids={name: {"i1"}})
    assert full2["ok"] is True
    assert full2["reconcile_rows"] and full2["semantic_rows"]
    # 摘要 total 篡改+重记 SHA → 身份对得过但语义拒（phase8 review 反例）
    bad = dict(good, summary={"total": 999, "missing_input": 1})
    (tmp_path / name).write_text(json.dumps(bad), encoding="utf-8")
    sha2 = _h.sha256((tmp_path / name).read_bytes()).hexdigest()
    m.write_text(json.dumps({"sha_entries": {name: sha2}}), encoding="utf-8")
    full3 = mod._full_v2_checks(
        tmp_path, required, m,
        expected_probe_item_ids={name: {"i1"}})
    assert full3["ok"] is False


def _run_dayun(mod, tmp_path, oblig):
    bind = _fill_sha(mod, tmp_path, json.loads(json.dumps(_BIND)))
    return mod._semantic_checks(
        tmp_path, ["v2_dayun_diffs.json"], tmp_path / "v2_manifest.json",
        expected_probe_item_ids=oblig, dayun_source_bindings=bind)


def test_bound_baseline_duplicate_item_id_rejected(tmp_path):
    """e134 §3 反例 1：绑定 baseline 追加重复 item_id → 内容门拒。"""
    base = [{"item_id": "i1", "computability_status": "computable",
             "result": {"days": 10.5}}]
    cand = [{"item_id": "i1", "computability_status": "computable",
             "result": {"days": 8.23}}]
    mod = _dayun_fixture(tmp_path, base, cand)
    fp = tmp_path / "v2_probe_run1.json"
    doc = json.loads(fp.read_text(encoding="utf-8"))
    doc["items"].append(dict(doc["items"][0]))       # 重复 item_id
    doc["summary"]["total"] = len(doc["items"])      # 摘要同步造假
    doc["summary"]["computable"] = len(doc["items"])
    fp.write_text(json.dumps(doc), encoding="utf-8")
    # dayun 报告与绑定同步新 SHA（审核区做法），内容门成为唯一拒因
    diff = json.loads((tmp_path / "v2_dayun_diffs.json")
                      .read_text(encoding="utf-8"))
    diff["baseline_sha256"] = mod._sha256(fp)
    (tmp_path / "v2_dayun_diffs.json").write_text(json.dumps(diff),
                                                  encoding="utf-8")
    rows = _run_dayun(mod, tmp_path,
                      {"v2_probe_run1.json": {"i1"},
                       "v2_probe_variant.json": {"i1"}})
    assert any("invalid probe content" in r["detail"] for r in rows
               if not r["ok"])


def test_bound_baseline_wrong_total_rejected(tmp_path):
    """e134 §3 反例 2：绑定 baseline summary.total=999 → 内容门拒。"""
    base = [{"item_id": "i1", "computability_status": "computable",
             "result": {"days": 10.5}}]
    cand = [{"item_id": "i1", "computability_status": "computable",
             "result": {"days": 8.23}}]
    mod = _dayun_fixture(tmp_path, base, cand)
    fp = tmp_path / "v2_probe_run1.json"
    doc = json.loads(fp.read_text(encoding="utf-8"))
    doc["summary"]["total"] = 999
    fp.write_text(json.dumps(doc), encoding="utf-8")
    diff = json.loads((tmp_path / "v2_dayun_diffs.json")
                      .read_text(encoding="utf-8"))
    diff["baseline_sha256"] = mod._sha256(fp)
    (tmp_path / "v2_dayun_diffs.json").write_text(json.dumps(diff),
                                                  encoding="utf-8")
    rows = _run_dayun(mod, tmp_path,
                      {"v2_probe_run1.json": {"i1"},
                       "v2_probe_variant.json": {"i1"}})
    assert any("invalid probe content" in r["detail"] for r in rows
               if not r["ok"])


def test_bound_variant_illegal_status_rejected(tmp_path):
    """e134 §3 反例 3（candidate 角色）：绑定 variant 非法状态 → 内容门拒。"""
    base = [{"item_id": "i1", "computability_status": "computable",
             "result": {"days": 10.5}}]
    cand = [{"item_id": "i1", "computability_status": "computable",
             "result": {"days": 8.23}}]
    mod = _dayun_fixture(tmp_path, base, cand)
    fp = tmp_path / "v2_probe_variant.json"
    doc = json.loads(fp.read_text(encoding="utf-8"))
    doc["items"][0]["computability_status"] = "not_a_valid_status"
    fp.write_text(json.dumps(doc), encoding="utf-8")
    diff = json.loads((tmp_path / "v2_dayun_diffs.json")
                      .read_text(encoding="utf-8"))
    diff["candidate_sha256"] = mod._sha256(fp)
    (tmp_path / "v2_dayun_diffs.json").write_text(json.dumps(diff),
                                                  encoding="utf-8")
    rows = _run_dayun(mod, tmp_path,
                      {"v2_probe_run1.json": {"i1"},
                       "v2_probe_variant.json": {"i1"}})
    assert any("invalid probe content" in r["detail"] for r in rows
               if not r["ok"])


def test_bound_valid_pair_still_passes_content_gate(tmp_path):
    """正例回归：合法绑定对仍过内容门并复算一致。"""
    base = [{"item_id": "i1", "computability_status": "computable",
             "result": {"days": 10.5}}]
    cand = [{"item_id": "i1", "computability_status": "computable",
             "result": {"days": 8.23}}]
    mod = _dayun_fixture(tmp_path, base, cand)
    rows = _run_dayun(mod, tmp_path,
                      {"v2_probe_run1.json": {"i1"},
                       "v2_probe_variant.json": {"i1"}})
    assert any("sources bound+valid" in r["detail"] for r in rows
               if r["ok"])


def test_probe_content_errors_helper_matrix():
    """helper 本体：四态合法/重复 id/total 不符/计数不符矩阵。"""
    mod = _load()
    good = {"summary": {"total": 2, "computable": 1, "missing_input": 1},
            "items": [{"item_id": "a", "computability_status": "computable"},
                      {"item_id": "b", "computability_status":
                       "missing_input"}]}
    assert mod._probe_content_errors(good) == []
    dup = json.loads(json.dumps(good))
    dup["items"].append(dict(dup["items"][0]))
    dup["summary"]["total"] = 3
    dup["summary"]["computable"] = 2
    assert "item_id" in "; ".join(mod._probe_content_errors(dup))
    tot = json.loads(json.dumps(good))
    tot["summary"]["total"] = 999
    assert "total" in "; ".join(mod._probe_content_errors(tot))
    ill = json.loads(json.dumps(good))
    ill["items"][1]["computability_status"] = "weird"
    assert "illegal computability_status" in "; ".join(
        mod._probe_content_errors(ill))
    cnt = json.loads(json.dumps(good))
    cnt["summary"]["computable"] = 2
    assert "counts mismatch" in "; ".join(mod._probe_content_errors(cnt))
