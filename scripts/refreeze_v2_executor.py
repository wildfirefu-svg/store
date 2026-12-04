# -*- coding: utf-8 -*-
"""phase8 冻结链 v2 候选执行器（e124 §4 + r48 §4）——prepared，离线预检与实际批次 dry-run。

裁定边界（e124 §4 / r48 §4）：
  - 独立工具位置：全部路径显式传参，禁 env 注入；绝不 import/执行 p8_reconcile
    （其 CHECKS 为模块级常量、无目录参数——接口缺口按源码静态核验登记，不作
    目标对账，无副作用导入）。
  - `--precheck`（缺省）：合成沙箱全管道（snapshot→equivalence→显式对账），验证
    ①写入全落沙箱输出目录 ②真实 p8 目录前后字节零改动（保护清单补全：缺文件
    或哈希变化一律 FAIL）③v2 读 v2 自洽。
  - `--dry-run`：实际批次预检——读取当时真实输入身份（sha/bytes/mtime/git 状态）、
    列出计划输出路径/调用/断言；probe 双跑、dayun 差异、测试接入在正式授权执行前
    一律 NOT_RUN；输出目录不得预先创建，dry-run 本身零写入。
  - `--execute`：真实产物生成，须方案 §6 三前提（用户明示授权+审核认可+生产库
    哈希一致）；授权未登记前 fail-closed。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
import subprocess
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P8_DIR = ROOT / "docs/phase8/marriage-capability"

# r48 §4②：本批保护清单（补全）——缺文件或哈希变化一律 FAIL，不静默跳过
_HISTORY_FILES = [
    "phase8_freeze_manifest.json",      # 修正：实际文件名（非 p8_freeze_manifest.json）
    "kb_snapshot.db",
    "classic_texts_freeze.json",
    "kb_equivalence.json",              # 补：原等价性报告
    "computability_probe.json",         # 补：原可计算性探针
    "kb_query_set.json",
    "required_knowledge.jsonl",
    "p8_kb_snapshot.py",
    "p8_probe.py",
    "p8_reconcile.py",
    "p8_freeze.py",
]

# 方案 §2/§8 实际输入清单（dry-run 身份登记对象）
_PLAN_INPUTS = [
    ("gejue_core", "knowledge-base/gejue_core.json"),
    ("required_knowledge", "docs/phase8/marriage-capability/required_knowledge.jsonl"),
    ("kb_query_set", "docs/phase8/marriage-capability/kb_query_set.json"),
    ("mingli_160", "docs/phase7/phase7-mingli-v4flash-nt-20260811-r2/mingli_160.jsonl"),
    ("prod_db", "knowledge-base/bazi_kb.db"),
    ("solar_terms", "knowledge-base/solar_terms.json"),
    ("generator", "docs/phase8/marriage-capability/p8_kb_snapshot.py"),
    ("prober", "docs/phase8/marriage-capability/p8_probe.py"),
    ("freezer", "docs/phase8/marriage-capability/p8_freeze.py"),
]

# v2 产物必需集合（显式对账；缺项即 FAIL）
_V2_EXPECTED_ARTIFACTS = [
    "v2_kb_snapshot.db", "v2_equivalence_live_vs_v2.json",
    "v2_probe_run1.json", "v2_probe_run2.json", "v2_dayun_diffs.json",
    "v2_manifest.json",
]

# e131 §4②：内部 SHA 产物集（sha_entries 必须覆盖；manifest 自身排除——
# 其字节 SHA 由外部收据记录，自身入表即 FAIL）
_V2_SHA_ARTIFACTS = [a for a in _V2_EXPECTED_ARTIFACTS if a != "v2_manifest.json"]


def _sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _history_digest(p8_dir: Path) -> dict[str, str]:
    """r48 §4②：保护清单内每个文件都必须存在；缺失=FAIL（不静默跳过）。"""
    digest = {}
    missing = []
    for name in _HISTORY_FILES:
        p = p8_dir / name
        if p.exists():
            digest[name] = _sha256(p)
        else:
            missing.append(name)
    if missing:
        raise FileNotFoundError(
            f"history protection list incomplete, missing: {missing} "
            f"(r48 §4②: 缺文件必须失败)")
    return digest


def _reconcile_v2(manifest_path: Path, base_dir: Path,
                  required_artifacts: list[str] | None = None) -> list[dict]:
    """r48 §4③：显式对账入口——必需 schema + 非空产物集 + 哈希核验；缺项一律 FAIL。"""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    rows: list[dict] = []
    if not isinstance(manifest, dict) or "sha_entries" not in manifest:
        return [{"file": "<manifest>", "ok": False,
                 "detail": "missing sha_entries (required schema)"}]
    entries = manifest["sha_entries"]
    if not isinstance(entries, dict) or not entries:
        return [{"file": "<manifest>", "ok": False,
                 "detail": "empty sha_entries (non-empty artifact set required)"}]
    required = (required_artifacts if required_artifacts is not None
                else _V2_SHA_ARTIFACTS)
    missing_expected = [a for a in required if a not in entries]
    if missing_expected:
        rows.append({"file": "<manifest>", "ok": False,
                     "detail": f"required artifacts missing from manifest: "
                               f"{missing_expected}"})
    if manifest_path.name in entries:
        rows.append({"file": "<manifest>", "ok": False,
                     "detail": "manifest self-hash inside sha_entries "
                               "(byte SHA must be recorded by external receipt)"})
    for name in sorted(entries):
        p = base_dir / name
        if not p.exists():
            rows.append({"file": name, "ok": False, "detail": "missing"})
            continue
        got = _sha256(p)
        rows.append({"file": name, "ok": got == entries[name],
                     "detail": "ok" if got == entries[name]
                     else f"{got[:8]}!={entries[name][:8]}"})
    return rows


def _leaf_diff(iid, b, c, prefix, items):
    """递归叶子级差异：dict 逐键下钻，字段用点路径（result.days）。"""
    if isinstance(b, dict) and isinstance(c, dict):
        for k in sorted(set(b) | set(c)):
            _leaf_diff(iid, b.get(k), c.get(k),
                       f"{prefix}.{k}" if prefix else k, items)
        return
    if b != c:
        items.append({"item_id": iid, "field": prefix or "<item>",
                      "old": b, "new": c})


def _diff_probe_outputs(base: dict, cand: dict) -> dict:
    """e131 §4④：真实差异函数——逐 item/字段比较两份 probe 输出。

    返回 {schema_version, items:[{item_id, field, old, new}], total}；
    同值输入 → 零差异；改一字段 → 准确报 item_id/field/old/new。"""
    b = {it.get("item_id"): it for it in base.get("items", [])
         if isinstance(it, dict)}
    c = {it.get("item_id"): it for it in cand.get("items", [])
         if isinstance(it, dict)}
    items: list[dict] = []
    for iid in sorted(set(b) | set(c)):
        bi, ci = b.get(iid), c.get(iid)
        if bi == ci:
            continue
        if bi is None:
            items.append({"item_id": iid, "field": "<item>", "old": None,
                          "new": "<present in candidate only>"})
            continue
        if ci is None:
            items.append({"item_id": iid, "field": "<item>", "old":
                          "<present in baseline only>", "new": None})
            continue
        _leaf_diff(iid, bi, ci, "", items)
    return {"schema_version": "1.0", "items": items, "total": len(items)}


def _probe_content_errors(doc: dict) -> list[str]:
    """e134 §3：统一的 probe 内容有效性检查（一份实现，四处复用）。

    直接产物、baseline、candidate/variant 均须先过本门：
    summary.total==len(items)；item_id 非空字符串且唯一；
    computability_status 属于既定四态；summary 状态计数与行一致。"""
    errs: list[str] = []
    items = doc.get("items")
    summ = doc.get("summary") or {}
    if summ.get("total") != len(items):
        errs.append(f"probe summary total {summ.get('total')!r} != "
                    f"len(items) {len(items)}")
        return errs
    ids = [it.get("item_id") for it in items if isinstance(it, dict)]
    if len(ids) != len(items) or any(
            not isinstance(i, str) or not i for i in ids) \
            or len(set(ids)) != len(ids):
        errs.append("probe items: item_id missing/dup/type")
        return errs
    legal = {"computable", "missing_input", "no_interface", "semantic_gap"}
    statuses = [it.get("computability_status") for it in items
                if isinstance(it, dict)]
    bad = sorted({s for s in statuses if s not in legal})
    if bad:
        errs.append(f"probe items: illegal computability_status {bad} "
                    f"(legal: {sorted(legal)})")
        return errs
    mismatch = [s for s in legal
                if s in summ and summ[s] != statuses.count(s)]
    if mismatch:
        errs.append(f"probe summary status counts mismatch: {mismatch}")
    return errs


def _semantic_checks(base_dir: Path, required_artifacts: list[str],
                     manifest_path: Path, *,
                     expected_equivalence_ids: dict[str, set] | None = None,
                     expected_probe_item_ids: dict[str, set] | None = None,
                     dayun_source_bindings: dict | None = None,
                     ) -> list[dict]:
    """r54 §4① + e132 §4 + e133 §4：必要语义对账（与字节 SHA 身份核验分报）。

    对必需产物做最小结构/内容断言；坏产物必须产生 FAIL 行：
      - *.db：SQLite 可打开、快照必需表存在、排除表不存在
      - *equivalence*.json：schema（queries/summary）、summary.ok==summary.total、
        每行必需键（ids_equal/order_equal/content_equal/fallback_used 布尔）+
        **源义务集绑定**（expected_equivalence_ids[产物名] 缺失/多出/空 → FAIL；
        e132 §4：数量自洽不能证明覆盖完整）+
        **行内 query_id 非空唯一、义务集本身不得重复/非法**（e133 §4.1）
      - *probe_run{1,2}.json / *probe_variant.json：可解析、schema、双跑字节一致 +
        **源义务集绑定**（expected_probe_item_ids[产物名]）
      - *dayun_diffs.json：items/total + 真实差异函数复算；**比较源缺失/不可解析
        → FAIL**（e132 §4）+ **比较源绑定**（e133 §4.2：baseline/candidate 须为
        显式声明路径+已核验 SHA 的本批来源，且为有效 probe 结构；未绑定/错身份/
        错结构/缺源均 FAIL；不允许以未登记文件充当比较源）
      - manifest：sha_entries 不含 manifest 自身（外部收据记录自身字节 SHA）
    """
    rows: list[dict] = []

    def row(name, ok, detail):
        rows.append({"file": name, "kind": "semantic", "ok": bool(ok),
                     "detail": detail})

    def check_ids(name, got_ids, oblig_map):
        """e132 §4：义务集绑定——缺失/多出/空集均 FAIL。

        e133 §4.1：义务集本身必须为非空字符串且唯一（源输入的重复/非法 ID
        直接拒绝，不得经 set() 静默合并）。"""
        oblig_list = (oblig_map or {}).get(name)
        if oblig_list is None:
            row(name, False, "expected id obligation set not provided "
                             "(e132 §4: source obligations must be explicit)")
            return False
        bad_oblig = [x for x in oblig_list
                     if not isinstance(x, str) or not x]
        if bad_oblig or len(set(oblig_list)) != len(oblig_list):
            row(name, False, f"source obligation ids invalid/duplicate: "
                             f"bad={bad_oblig[:5]} dup="
                             f"{len(oblig_list) - len(set(oblig_list))}")
            return False
        oblig = set(oblig_list)
        got = set(got_ids)
        missing = sorted(str(x) for x in oblig - got)
        extra = sorted(str(x) for x in got - oblig)
        if not oblig or missing or extra:
            row(name, False, f"id obligations not covered: missing={missing} "
                             f"extra={extra} expected={len(oblig)}")
            return False
        return True

    import sqlite3
    for name in required_artifacts:
        p = base_dir / name
        if not p.exists():
            continue  # 缺失已由身份对账行记录
        if name.endswith(".db"):
            if "snapshot" not in name:
                row(name, True, "source db (table assertions apply to snapshot only)")
                continue
            try:
                with sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True) as c:
                    tables = {r[0] for r in c.execute(
                        "SELECT name FROM sqlite_master "
                        "WHERE type IN ('table','virtual')")}
                import importlib.util
                spec = importlib.util.spec_from_file_location(
                    "p8ks_sem", P8_DIR / "p8_kb_snapshot.py")
                mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(mod)
                missing_t = [t for t in mod.SNAPSHOT_TABLES if t not in tables]
                leftover = [t for t in mod.EXCLUDED_TABLES if t in tables]
                if missing_t or leftover:
                    row(name, False, f"missing_tables={missing_t} "
                                     f"excluded_leftover={leftover}")
                else:
                    row(name, True, f"tables ok ({len(tables)})")
            except sqlite3.DatabaseError as exc:
                row(name, False, f"not a readable sqlite db: {exc}")
        elif "equivalence" in name:
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                qs, summ = data.get("queries"), data.get("summary")
                if not isinstance(qs, list) or not isinstance(summ, dict):
                    row(name, False, "equivalence schema: queries/summary missing")
                    continue
                need = {"query_id", "ok", "ids_equal", "order_equal",
                        "content_equal", "fallback_used"}
                bad = [q.get("query_id") for q in qs
                       if not isinstance(q, dict)
                       or not need.issubset(q)
                       or not all(isinstance(q[k], bool) for k in
                                  ("ok", "ids_equal", "order_equal",
                                   "content_equal", "fallback_used"))]
                if bad:
                    row(name, False, f"rows missing/bad keys: {bad[:5]}")
                    continue
                # e133 §4.1：行内 query_id 非空字符串且唯一（重复行不得静默合并）
                qids = [q.get("query_id") for q in qs]
                dup_bad = [x for x in qids
                           if not isinstance(x, str) or not x]
                if dup_bad or len(set(qids)) != len(qids):
                    row(name, False, f"query_id invalid/duplicate: "
                                     f"bad={dup_bad[:5]} dup="
                                     f"{len(qids) - len(set(qids))}")
                    continue
                # e131 §4③：从行复算摘要——成功行必须真成功（四布尔 True 且
                # fallback_used False）；fallback_used 行不算成功
                recomputed_ok = sum(
                    1 for q in qs
                    if q.get("ok") is True and q.get("fallback_used") is False
                    and q.get("ids_equal") is True
                    and q.get("order_equal") is True
                    and q.get("content_equal") is True)
                fallback_rows = sum(1 for q in qs if q.get("fallback_used") is True)
                if (summ.get("total") != len(qs)
                        or summ.get("ok") != recomputed_ok):
                    row(name, False, f"summary not reproducible from rows: "
                                     f"summary={summ} recomputed_ok="
                                     f"{recomputed_ok} total={len(qs)}")
                elif recomputed_ok != len(qs) or fallback_rows:
                    row(name, False, f"equivalence must be all-success without "
                                     f"fallback: ok={recomputed_ok}/{len(qs)} "
                                     f"fallback_rows={fallback_rows}")
                else:
                    # e132 §4：源义务集绑定——预期 query_id 从该批源文件推导
                    ok_ids = check_ids(name, [q.get("query_id") for q in qs],
                                       expected_equivalence_ids)
                    if ok_ids:
                        row(name, True, f"ok==total=={summ['total']} "
                                        f"(recomputed from rows, fallback=0, "
                                        f"obligations covered)")
            except (json.JSONDecodeError, AttributeError) as exc:
                row(name, False, f"not parseable equivalence json: {exc}")
        elif "probe_run" in name:
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                items = data.get("items")
                summ = data.get("summary")
                ok = (data.get("schema_version") == "1.0"
                      and isinstance(data.get("engine"), dict)
                      and isinstance(items, list)
                      and isinstance(summ, dict))
                if not ok:
                    row(name, False, "probe schema: schema_version/engine/"
                                     "items/summary")
                    continue
                # e131 §4③ / e134 §3：统一 probe 内容有效性门
                cerrs = _probe_content_errors(data)
                if cerrs:
                    row(name, False, "; ".join(cerrs))
                    continue
                twin = name.replace("run1", "run2") if name.endswith(
                    ("run1.json", "run2.json")) else None
                # e132 §4：源义务集绑定——预期 item_id 从该批 required_knowledge
                # 推导（probe 删必需案例 → 缺 id → FAIL）
                ids = [it.get("item_id") for it in items
                       if isinstance(it, dict)]
                if not check_ids(name, ids, expected_probe_item_ids):
                    continue
                if twin and (base_dir / twin).exists():
                    if p.read_bytes() != (base_dir / twin).read_bytes():
                        row(name, False, f"double-run bytes differ: {name} vs {twin}")
                    else:
                        row(name, True, f"double-run byte-identical "
                                        f"(items={len(items)})")
                else:
                    row(name, True, f"schema ok (items={len(items)})")
            except json.JSONDecodeError as exc:
                row(name, False, f"not parseable probe json: {exc}")
        elif "dayun_diffs" in name:
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                items = data.get("items")
                if not isinstance(items, list) or data.get("total") != len(items):
                    row(name, False, f"dayun diff schema: items/total mismatch "
                                     f"(total={data.get('total')!r})")
                    continue
                # e133 §4.2：比较源绑定——baseline/candidate 须为显式声明路径
                # +已核验 SHA 的本批来源；未绑定/错身份/错结构/缺源均 FAIL。
                binding = (dayun_source_bindings or {}).get(name)
                if not binding:
                    row(name, False, "dayun comparison sources not bound "
                                     "(e133 §4.2: explicit baseline/candidate "
                                     "paths+identities required)")
                    continue
                # e133 §4.2：报告自声明的比较源必须与绑定路径一致
                mismatch = [role for role in ("baseline", "candidate")
                            if data.get(role)
                            != (binding.get(role) or {}).get("path")]
                if mismatch:
                    row(name, False, f"dayun report references unbound "
                                     f"source(s): {mismatch} (declared "
                                     f"{[data.get(r) for r in mismatch]!r} "
                                     f"!= bound "
                                     f"{[(binding.get(r) or {}).get('path') for r in mismatch]!r})")
                    continue
                import hashlib as _hashlib

                def _load_bound(role):
                    decl = binding.get(role) or {}
                    path = decl.get("path")
                    want_sha = decl.get("sha256")
                    if not isinstance(path, str) or not path \
                            or not isinstance(want_sha, str) or not want_sha:
                        return None, f"{role} binding incomplete"
                    fp = base_dir / path
                    if not fp.exists():
                        return None, f"{role} source missing: {path}"
                    sha = _hashlib.sha256(fp.read_bytes()).hexdigest()
                    if sha != want_sha:
                        return None, (f"{role} source identity mismatch: "
                                      f"{path} sha {sha[:12]} != declared "
                                      f"{want_sha[:12]}")
                    try:
                        d = json.loads(fp.read_text(encoding="utf-8"))
                    except json.JSONDecodeError as exc:
                        return None, f"{role} source not parseable: {exc}"
                    if not (isinstance(d, dict)
                            and d.get("schema_version") == "1.0"
                            and isinstance(d.get("engine"), dict)
                            and isinstance(d.get("items"), list)
                            and isinstance(d.get("summary"), dict)):
                        return None, (f"{role} source is not a valid probe "
                                      f"structure: {path}")
                    # e134 §3：绑定比较角色须过与直接产物相同的 probe
                    # 内容有效性门（重复 item_id/错误 total/非法状态均拒）
                    perrs = _probe_content_errors(d)
                    if perrs:
                        return None, (f"{role} source invalid probe content: "
                                      f"{path}: {'; '.join(perrs)}")
                    if data.get(f"{role}_sha256") != want_sha:
                        return None, (f"{role} sha not self-declared in "
                                      f"dayun report ({role}_sha256)")
                    return d, None

                bdoc, berr = _load_bound("baseline")
                cdoc, cerr = _load_bound("candidate")
                errs = [e for e in (berr, cerr) if e]
                if errs:
                    row(name, False, "; ".join(errs))
                    continue
                recomputed = _diff_probe_outputs(bdoc, cdoc)
                reported = {k: data.get(k)
                            for k in ("schema_version", "items", "total")}
                if recomputed != reported:
                    row(name, False, f"dayun diffs not reproducible via real "
                                     f"diff function: reported total="
                                     f"{data.get('total')}, recomputed="
                                     f"{recomputed['total']}")
                    continue
                # 角色源义务：比较源的 item_id 须满足其声明路径的义务集
                ok_ids = True
                for role, doc in (("baseline", bdoc), ("candidate", cdoc)):
                    if not check_ids(binding[role]["path"],
                                     [it.get("item_id")
                                      for it in doc["items"]],
                                     expected_probe_item_ids):
                        ok_ids = False
                if ok_ids:
                    row(name, True, f"dayun diffs reproduce via real diff "
                                    f"function (items={len(items)}, sources "
                                    f"bound+valid)")
            except json.JSONDecodeError as exc:
                row(name, False, f"not parseable dayun json: {exc}")

    if not manifest_path.exists():
        rows.append({"file": str(manifest_path), "kind": "semantic", "ok": False,
                     "detail": "manifest missing (semantic check cannot run)"})
        return rows
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest_path.name in manifest.get("sha_entries", {}):
        row(manifest_path.name, False, "manifest self-hash inside sha_entries "
                                       "(must be recorded by external receipt)")
    else:
        row(manifest_path.name, True, "manifest excluded from own sha_entries")
    return rows


def _full_v2_checks(base_dir: Path, required_artifacts: list[str],
                    manifest_path: Path, **semantic_kwargs) -> dict:
    """e132 §4：实际计划将采用的**聚合检查入口**——身份对账（_reconcile_v2）
    ∧ 语义对账（_semantic_checks）合取判定，防只调 SHA 入口漏掉语义。
    返回 {reconcile_rows, semantic_rows, ok}；ok = 两部分全部行 ok。"""
    reconcile_rows = _reconcile_v2(manifest_path, base_dir,
                                   required_artifacts=required_artifacts)
    semantic_rows = _semantic_checks(base_dir, required_artifacts,
                                     manifest_path, **semantic_kwargs)
    ok = (all(r.get("ok") for r in reconcile_rows)
          and all(r.get("ok") for r in semantic_rows))
    return {"reconcile_rows": reconcile_rows, "semantic_rows": semantic_rows,
            "ok": bool(ok)}


def _reconcile_interface_static(p8_dir: Path) -> dict:
    """r48 §4③：p8_reconcile 接口缺口——源码静态核验（不 import、不执行）。"""
    text = (p8_dir / "p8_reconcile.py").read_text(encoding="utf-8")
    fns = re.findall(r"^def (subtype_check|probe_check|required_knowledge_check|"
                     r"audit_check|c1_check|kb_equivalence_check|"
                     r"manifest_disk_check)\(", text, re.M)
    has_params = [f for f in fns if re.search(
        rf"^def {f}\([^)]*\w", text, re.M) and not re.search(
        rf"^def {f}\(\)\s*->", text, re.M)]
    return {"interface": "informational only (not a target reconcile)",
            "check_functions": fns,
            "functions_with_directory_params": has_params,
            "default_main_reads_fixed_P8_DIR": "P8_DIR = REPO /" in text,
            "conclusion": "p8_reconcile 现无显式传参接口；本工具以 _reconcile_v2 "
                          "显式对账替代，静态核验无副作用导入。"}


def _git_state(path: Path) -> dict:
    """路径级 git 状态（tracked/modified/untracked + HEAD 摘要）。"""
    rel = path.relative_to(ROOT).as_posix()
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT,
                          capture_output=True, text=True).stdout.strip()[:12]
    st = subprocess.run(["git", "status", "--porcelain", "--", rel], cwd=ROOT,
                        capture_output=True, text=True).stdout.strip()
    state = "untracked" if st.startswith("??") else (
        "modified" if st else "clean_or_ignored")
    tracked = subprocess.run(
        ["git", "ls-files", "--error-unmatch", rel], cwd=ROOT,
        capture_output=True).returncode == 0
    return {"head": head, "porcelain": st[:120], "state": state,
            "tracked": tracked}


def _input_identities() -> list[dict]:
    rows = []
    for name, rel in _PLAN_INPUTS:
        p = ROOT / rel
        if not p.exists():
            rows.append({"name": name, "path": rel, "exists": False})
            continue
        import datetime
        rows.append({"name": name, "path": rel, "exists": True,
                     "sha256": _sha256(p), "bytes": p.stat().st_size,
                     "mtime": datetime.datetime.fromtimestamp(
                         p.stat().st_mtime, datetime.timezone.utc
                     ).strftime("%Y-%m-%dT%H:%M:%SZ"),
                     "git": _git_state(p)})
    return rows


def _build_synthetic_source(db_path: Path) -> None:
    with sqlite3.connect(db_path) as c:
        c.executescript("""
        CREATE TABLE gejue(id TEXT PRIMARY KEY, category TEXT, text TEXT,
                           keywords TEXT, baihua TEXT);
        CREATE VIRTUAL TABLE gejue_fts USING fts5(text, keywords);
        CREATE TABLE shishen_combos(id TEXT PRIMARY KEY, combo TEXT, detail TEXT);
        CREATE TABLE shensha(id TEXT PRIMARY KEY, name TEXT, meaning TEXT);
        CREATE TABLE nayin(id TEXT PRIMARY KEY, gan_zhi TEXT, na TEXT);
        CREATE TABLE bingyao(id TEXT PRIMARY KEY, disease TEXT, symptom TEXT);
        CREATE TABLE xiangyi(id TEXT PRIMARY KEY, gan_or_zhi TEXT, note TEXT);
        CREATE TABLE ziwei_patterns(id TEXT PRIMARY KEY, name TEXT);
        CREATE TABLE yangzhai(id TEXT PRIMARY KEY, name TEXT);
        CREATE TABLE wuyun_liuqi(id TEXT PRIMARY KEY, name TEXT);
        """)
        c.execute("INSERT INTO gejue VALUES('g1','婚姻','百年好合','结婚|婚姻','x')")
        c.execute("INSERT INTO gejue VALUES('g2','婚姻','琴瑟和鸣','婚姻','x')")
        c.execute("INSERT INTO gejue_fts(rowid,text,keywords) VALUES(1,'百年好合','结婚|婚姻')")
        c.execute("INSERT INTO gejue_fts(rowid,text,keywords) VALUES(2,'琴瑟和鸣','婚姻')")
        c.execute("INSERT INTO shishen_combos VALUES('s1','官星透干','x')")
        c.execute("INSERT INTO shensha VALUES('h1','红鸾','婚喜')")
        c.execute("INSERT INTO nayin VALUES('n1','甲子','金')")
        c.execute("INSERT INTO bingyao VALUES('b1','火症','上火')")
        c.execute("INSERT INTO xiangyi VALUES('x1','甲','合')")
        for t, n in (("ziwei_patterns", "z"), ("yangzhai", "y"), ("wuyun_liuqi", "w")):
            c.execute(f"INSERT INTO {t} VALUES('{n}','{n}')")


_QSET = {"queries": [
    {"query_id": "pre-1", "entrypoint": "search_gejue",
     "args": {"query": "婚姻", "category": "婚姻"}, "top_n": 5},
    {"query_id": "pre-2", "entrypoint": "search_shensha",
     "args": {"name": "红鸾"}, "top_n": None},
]}

# r48 §4 补交/r54 §4③ 修正：测试接入清单——**八古籍不另冻**，blob 绑定测试留原链；
# 仅本批 KB/probe/manifest 相关断言节未来读 v2（断言语义不变）
_TEST_INTEGRATION_CHECKLIST = [
    # e131 §4⑤：node id 用实际类名/函数名（pytest -k 可定位）
    {"test": ("tests/test_phase8_marriage_capability.py::"
              "TestClassicTextsFreeze::test_blob_sha_matches_frozen_commit"),
     "future_binding": "original",
     "detail": "r54 §4③：八古籍不另冻（方案 §9）——blob 绑定按原冻结 commit a06a3373"
               "校验，三文件漂移由 frozen-commit 绑定语义吸收，本测试不改读 v2"},
    {"test": ("tests/test_phase8_marriage_capability.py::"
              "TestKbEquivalence::test_regeneration_deterministic"),
     "future_binding": "v2",
     "detail": "本批 KB/等价性断言节：读 v2 equivalence 基线（59/59 live vs v2）"},
    {"test": ("tests/test_phase8_marriage_capability.py::"
              "TestComputabilityProbe::test_double_run_byte_identical"),
     "future_binding": "v2",
     "detail": "本批 probe 断言节：读 v2 probe 双跑产物（字节一致门不变）"},
    {"test": ("tests/test_phase8_marriage_capability.py::"
              "TestReconcileSubtype::test_reconcile_subtype_passes"),
     "future_binding": "v2",
     "detail": "本批 manifest 对账节：读 v2 manifest（_reconcile_v2 显式传参）"},
    {"test": ("tests/test_phase8_marriage_capability.py::"
              "TestReconcileSubtype::test_reconcile_full_sections"),
     "future_binding": "v2",
     "detail": "同上"},
    {"test": "tests/test_refreeze_executor.py",
     "future_binding": "original+v2",
     "detail": "历史保护清单两链共用；断言语义不变"},
]


def _dependency_identities() -> dict:
    """r54 §4②：计算引擎与依赖身份（manifest provenance 必登）。"""
    import importlib.metadata as importlib_metadata
    import platform
    bc = ROOT / "bazi_calculator.py"
    deps = {"interpreter": {"python_version": platform.python_version(),
                            "executable": sys.executable}}
    for dist in ("lunar_python", "skyfield", "jplephem", "numpy"):
        try:
            deps[dist] = {"version": importlib_metadata.version(dist)}
        except importlib_metadata.PackageNotFoundError:
            deps[dist] = {"version": None}
    if bc.exists():
        deps["bazi_calculator"] = {"path": "bazi_calculator.py",
                                   "sha256": _sha256(bc),
                                   "bytes": bc.stat().st_size}
    return deps


def run_precheck(p8_dir: Path = P8_DIR, out_dir: Path | None = None) -> dict:
    """合成沙箱预检：全管道 + 显式对账 + 历史保护（清单补全版）。"""
    out_dir = (out_dir or ROOT / ".tmp" /
               f"refreeze_precheck_{uuid.uuid4().hex[:8]}").resolve()
    if out_dir.exists():
        raise SystemExit(f"CONFIG ERROR: --out-dir 已存在: {out_dir}")
    history_before = _history_digest(p8_dir)
    sandbox_root = out_dir.parent
    root_list_before = sorted(p.name for p in sandbox_root.iterdir())
    out_dir.mkdir(parents=True, exist_ok=False)

    src_db = out_dir / "synthetic_source.db"
    _build_synthetic_source(src_db)
    qset_path = out_dir / "synthetic_qset.json"
    qset_path.write_text(json.dumps(_QSET, ensure_ascii=False), encoding="utf-8")

    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "p8_kb_snapshot_mod", p8_dir / "p8_kb_snapshot.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)

    snap_info = mod.snapshot_db(src_db, out_dir / "candidate_kb_snapshot.db",
                                mod.SNAPSHOT_TABLES, mod.EXCLUDED_TABLES)
    # r54 §4②：完整合成贯通——equivalence×2（含 FTS/fallback 路径）+ probe×2 + dayun
    qset1 = out_dir / "synthetic_qset.json"
    qset1.write_text(json.dumps(_QSET, ensure_ascii=False), encoding="utf-8")
    qset2_data = {"queries": [
        {"query_id": "pre-3", "entrypoint": "search_gejue",
         "args": {"query": "婚姻", "category": None}, "top_n": 5},
        {"query_id": "pre-4", "entrypoint": "search_nayin",
         "args": {"gan": "甲", "zhi": "子"}, "top_n": None},
    ]}
    qset2 = out_dir / "synthetic_qset2.json"
    qset2.write_text(json.dumps(qset2_data, ensure_ascii=False), encoding="utf-8")
    eq1 = mod.run_equivalence(qset1, [], src_db,
                              out_dir / "candidate_kb_snapshot.db",
                              out_dir / "equivalence_run1.json")
    eq2 = mod.run_equivalence(qset2, [], src_db,
                              out_dir / "candidate_kb_snapshot.db",
                              out_dir / "equivalence_run2.json")
    # probe×2：合成 required_knowledge + cases160（畸形输入→missing_input 亦有效语义）
    spec_probe = importlib.util.spec_from_file_location(
        "p8_probe_mod", p8_dir / "p8_probe.py")
    pmod = importlib.util.module_from_spec(spec_probe)
    spec_probe.loader.exec_module(pmod)
    rk = out_dir / "synthetic_required_knowledge.jsonl"
    # c1 = 缺年月日负例（missing_input）；c2 = 完整出生输入正例（dayun 可计算）
    rk.write_text("\n".join([
        json.dumps({"case_id": "c1", "items": [
            {"item_type": "computation", "item_id": "c1-it1",
             "computation_type": "dayun", "target_years": ["2030"]}]},
            ensure_ascii=False),
        json.dumps({"case_id": "c2", "items": [
            {"item_type": "computation", "item_id": "c2-it1",
             "computation_type": "dayun", "target_years": ["2030"]}]},
            ensure_ascii=False),
    ]) + "\n", encoding="utf-8")
    cases = out_dir / "synthetic_cases160.jsonl"
    # c1 = 缺年月日负例（missing_input）；c2 = 完整出生输入正例（dayun 可计算）
    full_birth = {"official_astro": {"chinese_date": "甲子 丙寅 戊午 壬子"}}
    cases.write_text("\n".join([
        json.dumps({"case_id": "c1",
                    "chart_input": {"official_astro":
                                    {"chinese_date": "甲子 丙寅 戊午 壬子"}},
                    "birth_info": {"gender": "男"}}, ensure_ascii=False),
        json.dumps({"case_id": "c2",
                    "chart_input": {"official_astro": dict(full_birth[
                        "official_astro"])},
                    "birth_info": {"gender": "男", "year": 1990,
                                   "month": 6, "day": 15}},
                   ensure_ascii=False),
    ]) + "\n", encoding="utf-8")
    pmod.run_probe(rk, cases, out_dir / "candidate_probe_run1.json")
    pmod.run_probe(rk, cases, out_dir / "candidate_probe_run2.json")
    # e131 §4④：真实差异函数——同源双跑必须零差异；改 c2 已知字段（day 15→16）
    # 的变体跑必须经 _diff_probe_outputs 准确报 item/field/old/new
    probe1 = json.loads((out_dir / "candidate_probe_run1.json").read_text(
        encoding="utf-8"))
    probe2 = json.loads((out_dir / "candidate_probe_run2.json").read_text(
        encoding="utf-8"))
    same_source_diff = _diff_probe_outputs(probe1, probe2)
    variant_cases = out_dir / "synthetic_cases160_variant.jsonl"
    variant_cases.write_text("\n".join([
        json.dumps({"case_id": "c1",
                    "chart_input": {"official_astro":
                                    {"chinese_date": "甲子 丙寅 戊午 壬子"}},
                    "birth_info": {"gender": "男"}}, ensure_ascii=False),
        json.dumps({"case_id": "c2",
                    "chart_input": {"official_astro":
                                    {"chinese_date": "甲子 丙寅 戊午 壬子"}},
                    "birth_info": {"gender": "男", "year": 1990,
                                   "month": 6, "day": 16}},
                   ensure_ascii=False),
    ]) + "\n", encoding="utf-8")
    pmod.run_probe(rk, variant_cases,
                   out_dir / "candidate_probe_variant.json")
    probe_variant = json.loads((out_dir / "candidate_probe_variant.json")
                               .read_text(encoding="utf-8"))
    dayun_diffs = _diff_probe_outputs(probe1, probe_variant)
    # e133 §4.2：比较源身份自声明（绑定另由调用方以 dayun_source_bindings
    # 显式传入语义检查，两者一致性受核验）
    probe1_path = out_dir / "candidate_probe_run1.json"
    variant_path = out_dir / "candidate_probe_variant.json"
    dayun_diffs.update({"baseline": "candidate_probe_run1.json",
                        "baseline_sha256": _sha256(probe1_path),
                        "candidate": "candidate_probe_variant.json",
                        "candidate_sha256": _sha256(variant_path)})
    (out_dir / "candidate_dayun_diffs.json").write_text(
        json.dumps(dayun_diffs, ensure_ascii=False, indent=1),
        encoding="utf-8")
    artifacts = {p.name: _sha256(p) for p in sorted(out_dir.iterdir())
                 if p.is_file()}
    manifest_path = out_dir / "candidate_manifest.json"
    manifest_path.write_text(json.dumps(
        {"status": "prepared_precheck", "sha_entries": artifacts,
         "provenance": {"tool": "refreeze_v2_executor",
                        "mode": "precheck_synthetic"}},
        ensure_ascii=False, indent=1), encoding="utf-8")
    required_pre = ["candidate_kb_snapshot.db", "equivalence_run1.json",
                    "equivalence_run2.json", "candidate_probe_run1.json",
                    "candidate_probe_run2.json", "candidate_probe_variant.json",
                    "candidate_dayun_diffs.json",
                    "synthetic_source.db", "synthetic_qset.json"]
    disk_rows = _reconcile_v2(manifest_path, out_dir,
                              required_artifacts=required_pre)
    # e132 §4：聚合检查入口（身份∧语义合取）+ 源义务集从该批合成源推导
    eq1_ids = {q["query_id"] for q in _QSET.get("queries", [])}
    eq2_ids = {q["query_id"] for q in qset2_data.get("queries", [])}
    probe_ids = {it.get("item_id") for line in rk.read_text(
        encoding="utf-8").splitlines() if line.strip()
        for it in json.loads(line).get("items", [])}
    # e133 §4.2：比较源绑定——baseline/candidate 路径+已核验身份（本批来源）
    dayun_bindings = {"candidate_dayun_diffs.json": {
        "baseline": {"path": "candidate_probe_run1.json",
                     "sha256": _sha256(probe1_path)},
        "candidate": {"path": "candidate_probe_variant.json",
                      "sha256": _sha256(variant_path)}}}
    full = _full_v2_checks(
        out_dir, required_pre, manifest_path,
        expected_equivalence_ids={"equivalence_run1.json": eq1_ids,
                                  "equivalence_run2.json": eq2_ids},
        expected_probe_item_ids={"candidate_probe_run1.json": probe_ids,
                                 "candidate_probe_run2.json": probe_ids,
                                 "candidate_probe_variant.json": probe_ids,
                                 "candidate_probe_run1.json": probe_ids,
                                 "candidate_probe_variant.json": probe_ids},
        dayun_source_bindings=dayun_bindings)
    semantic_rows = full["semantic_rows"]
    disk_rows = full["reconcile_rows"]
    computable = sum(1 for it in probe1.get("items", [])
                     if isinstance(it, dict)
                     and it.get("computability_status") == "computable")

    dropped = sorted(set(mod.EXCLUDED_TABLES) - set(snap_info["tables"]))
    strays = sorted(p.name for p in sandbox_root.iterdir()
                    if p.name not in root_list_before
                    and p.name != out_dir.name)
    history_after = _history_digest(p8_dir)
    probe1_b = (out_dir / "candidate_probe_run1.json").read_bytes()
    probe2_b = (out_dir / "candidate_probe_run2.json").read_bytes()
    report = {
        "mode": "precheck_synthetic",
        "sandbox_out_dir": str(out_dir),
        "snapshot_tables": snap_info["tables"],
        "excluded_tables_dropped": dropped,
        "excluded_tables_all_dropped": dropped == sorted(mod.EXCLUDED_TABLES),
        "equivalence_run1_summary": eq1["summary"],
        "equivalence_run2_summary": eq2["summary"],
        "equivalence_all_ok": (
            eq1["summary"]["ok"] == eq1["summary"]["total"]
            and eq2["summary"]["ok"] == eq2["summary"]["total"]),
        "probe_double_run_byte_identical": probe1_b == probe2_b,
        "probe_variant_summary": {
            "total": probe_variant.get("summary", {}).get("total"),
            "computable": sum(1 for it in probe_variant.get("items", [])
                              if isinstance(it, dict)
                              and it.get("computability_status")
                              == "computable")},
        "probe_computable_items": computable,
        "dayun_same_source_diff_zero": same_source_diff["total"] == 0,
        "dayun_variant_diff_total": dayun_diffs["total"],
        "dayun_variant_diff_nonempty": dayun_diffs["total"] >= 1,
        "reconcile_rows": disk_rows,
        "reconcile_all_ok": bool(disk_rows) and all(r["ok"] for r in disk_rows),
        "semantic_rows": semantic_rows,
        "semantic_all_ok": bool(semantic_rows) and all(
            r["ok"] for r in semantic_rows),
        "full_checks_ok": bool(full.get("ok")),
        "writes_outside_out_dir": strays,
        "history_unchanged": history_before == history_after,
        "history_digest": history_after,
        "reconcile_interface_static": _reconcile_interface_static(p8_dir),
        "verdict": None,
    }
    report["verdict"] = "PASS" if (
        report["excluded_tables_all_dropped"] and report["equivalence_all_ok"]
        and report["probe_double_run_byte_identical"]
        and report["probe_computable_items"] >= 1
        and report["dayun_same_source_diff_zero"]
        and report["dayun_variant_diff_nonempty"]
        and report["full_checks_ok"]
        and not report["writes_outside_out_dir"]
        and report["history_unchanged"]) else "FAIL"
    return report


def run_dry_run(p8_dir: Path = P8_DIR,
                out_dir_planned: Path | None = None) -> dict:
    """r48 §4①：实际批次 dry-run——真实输入身份+计划输出/调用/断言；零写入。

    probe 双跑/dayun 差异/测试接入为计划项（NOT_RUN），须授权后 --execute 产出。"""
    out_dir_planned = (out_dir_planned or P8_DIR / "refreeze-v2").resolve()
    if out_dir_planned.exists():
        raise SystemExit(f"CONFIG ERROR: 计划输出目录已存在: {out_dir_planned}")
    history = _history_digest(p8_dir)  # 缺文件=FAIL（不静默）
    inputs = _input_identities()
    missing = [r for r in inputs if not r.get("exists")]
    deps = _dependency_identities()
    # r54 §4②：统一显式派生——所有输出路径都从 out_dir_planned 派生
    planned = {
        "out_dir": str(out_dir_planned),
        "steps": [
            {"step": 1, "action": "precheck（本文件 --precheck，合成沙箱）",
             "status": "PLAN"},
            {"step": 2,
             "action": "snapshot_db(prod_db → v2_kb_snapshot.db, "
                       "SNAPSHOT_TABLES, EXCLUDED_TABLES)",
             "status": "PLAN"},
            {"step": 3,
             "action": "run_equivalence(kb_query_set, PROBE_QUERIES, prod_db, "
                       "v2_kb_snapshot.db, v2_equivalence_live_vs_v2.json)",
             "status": "PLAN", "assert": "ok == total == 59"},
            {"step": 4,
             "action": "p8_probe.run_probe(required_knowledge.jsonl, "
                       "mingli_160.jsonl, v2_probe_run{1,2}.json) ×2",
             "status": "NOT_RUN", "assert": "双跑字节一致"},
            {"step": 5,
             "action": "dayun 差异报告 v2_dayun_diffs.json（19 项逐字段）",
             "status": "NOT_RUN", "assert": "与独立轨一致或逐项登记"},
            {"step": 6,
             "action": "v2_manifest.json（status=prepared/awaiting_review，"
                       "sha_entries=全部输入+产物〔不含 manifest 自身〕，"
                       "provenance 含 git 状态与依赖身份）",
             "status": "PLAN"},
            {"step": 7,
             "action": "_full_v2_checks(v2_manifest.json, out_dir) 聚合入口"
                       "（e132 §4：身份对账 ∧ 语义对账合取——含源义务集/缺链拒绝）",
             "status": "PLAN", "assert": "聚合 ok=True（两部分全部行 ok）"},
        ],
        "planned_outputs": [str(out_dir_planned / a)
                            for a in _V2_EXPECTED_ARTIFACTS],
    }
    # e131 §4⑤：依赖缺失/未知列入不足清单并影响就绪（不再只看输入存在）
    insufficient = (
        [{"kind": "input_missing", "path": r.get("path"), "name": r.get("name")}
         for r in missing]
        + [{"kind": "dependency_unknown", "name": k}
           for k, v in sorted(deps.items())
           if isinstance(v, dict) and k not in ("interpreter",
                                                "bazi_calculator")
           and v.get("version") is None]
        + ([{"kind": "engine_identity_missing", "name": "bazi_calculator"}]
           if "bazi_calculator" not in deps else []))
    report = {
        "mode": "dry_run_real_inputs",
        "planned_out_dir": str(out_dir_planned),
        "out_dir_pre_created": False,
        "input_identities": inputs,
        "dependency_identities": deps,
        "inputs_missing": missing,
        "insufficient": insufficient,
        "history_protected": sorted(history),
        "plan": planned,
        "test_integration_checklist": _TEST_INTEGRATION_CHECKLIST,
        "binding_rule": ("历史 unknown 永不补写；五失败测试仅改基线常量"
                         "（冻结 commit→v2 manifest sha），断言语义不变；"
                         "哪些测试读原链/哪些读 v2 见 checklist"),
        "verdict": "PASS" if not insufficient else "NOT_READY",
    }
    return report


def run_execute(*_args, **_kwargs) -> dict:
    raise SystemExit(
        "REFUSE: --execute 需方案 §6 三前提全部登记（用户明示授权+审核认可+生产库"
        "哈希与 e99 一致）后方可启用；当前仅 --precheck/--dry-run 可用。")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--precheck", action="store_true", help="合成沙箱离线预检（缺省）")
    ap.add_argument("--dry-run", action="store_true",
                    help="实际批次 dry-run（真实输入身份+计划，零写入）")
    ap.add_argument("--execute", action="store_true", help="真实产物生成（须三前提）")
    ap.add_argument("--out-dir", default="", help="预检输出目录（必须不存在）")
    ap.add_argument("--p8-dir", default=str(P8_DIR))
    args = ap.parse_args(argv)
    if args.execute:
        run_execute()
        return 2
    if args.dry_run:
        # e131 §4⑤：CLI --out-dir 实际传给 dry-run（计划输出目录显式派生）
        out_dir = Path(args.out_dir) if args.out_dir else None
        report = run_dry_run(Path(args.p8_dir), out_dir)
    else:
        out_dir = Path(args.out_dir) if args.out_dir else None
        report = run_precheck(Path(args.p8_dir), out_dir)
    print(json.dumps({k: v for k, v in report.items()
                      if k not in ("history_digest", "reconcile_rows",
                                   "input_identities")},
                     ensure_ascii=False, indent=1))
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
