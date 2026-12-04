# 经典文本 RAG 召回接入 Implementation Plan v3（NEEDS_REVISION 收口版）

> **For agentic workers:** REQUIRED SUB-SKILL: superpowers:subagent-driven-development / executing-plans；逐任务 TDD，`- [ ]` 跟踪。
>
> **状态：设计已通过（DESIGN APPROVED，2026-10-07 终审 PASS），仍未授权实施。** 设计层经六轮对账（F-A~F-S）通过；**该 PASS 不证明测试已通过、不构成实施授权**。启动前置：R-A 授权 + A 硬前置 + B0 准入 + 集成基准。

**Goal:** 仅把绑定到已验收快照、完整记录哈希校验通过的 **PROD** 规则召回进 RAG，经真实开关融合进在线/离线**模型输入**，并可版本切换/回退。

**Tech Stack:** Python 3.11+、pytest、FastAPI(TestClient)、FastMCP；标准库。

## v3 关键不变量（测试必须强制）

1. **准入 fail-closed（三种运行态分列）**：**无准入清单** → **受控空召回**（空索引 + `admission_status="ADMISSION_MISSING"`，不抛异常、绝不静默全量）；**合法清单且 PROD 集为空（全部 QUARANTINE/PENDING）** → **正常运行、召回恒为零结果**（非故障态）；**清单存在但缺字段 / 快照 OID 缺失或非法 / 记录哈希不匹配 / 同身份重复 / PROD 无回执授权 / 登记状态 revoked** → **抛错拒绝经典通道服务**（不吞成空召回）。
2. **research 默认不提供**：不存在默认开的研究通道。
3. **开关即行为**：`classic_enabled=False` 时在线/离线链路**既不调用召回、也不注入**；True 时**离线**命中实际经过 RRF 融合（真实案例榜单+经典），**在线**为经典单源旁路证据块（无案例源，不虚构融合）——两链路契约分列，不得混用。
4. **删接线必失败**：端到端测试移除注入代码后必须变红。
5. 命中携带 `snapshot_commit + record_sha256 + source_slice`，引用可回读。

---

## File Structure

- Create: `scripts/classic_admission.py` — 准入清单**校验/加载**（fail-closed），`scripts/build_admission_manifest.py` — 清单**生成**
- Create: `scripts/classic_recall_protocol.py` / `_index.py` / `_retriever.py` / `_config.py`
- Modify: `hybrid_retrieval.py`、`rag_prompt_builder.py`（离线）、`benchmark/runners/run_benchmark.py`（离线调用方）、`api_server.py`（在线 + 修 `_import_tool`）、`mcp_server.py`
- Test: `tests/test_classic_recall_*.py`

`scripts/classic_recall_config.py`（唯一开关来源，避免散落常量）：

```python
# scripts/classic_recall_config.py
from __future__ import annotations
import os


def classic_enabled() -> bool:
    # 默认 False（fail-closed）；仅显式 1/true 开启
    return os.environ.get("CLASSIC_RECALL_ENABLED", "0").lower() in ("1", "true", "yes")


def classic_weight() -> float:
    try:
        return float(os.environ.get("CLASSIC_RECALL_WEIGHT", "1.0"))
    except ValueError:
        return 1.0
```

---

### Task 0: 准入清单 — 生成 + fail-closed 校验

**Files:** 复用/扩展 `scripts/build_admission_manifest.py`、`scripts/classic_admission.py`（核验核心与最小 TDD 已由主计划 A2.6 前置交付；本 Task 复用核验函数、补 `verify` 库存校验与剩余用例，不新造校验器）；Test `tests/test_classic_recall_admission.py`

清单结构（**绑定快照与完整记录哈希，不只绑 ID；并校验路径/版本/批准来源**）：

```json
{
  "schema_version": "1.0",
  "snapshot_commit": "<40-hex 已验收提交，必填，须可解析为 commit>",
  "approval_ref": "<专门的 classic_prod_admission 回执引用：id + sha，必填>",
  "created_at_utc": "<iso>",
  "records": [
    {"rule_id": "smth_241_014", "klass": "PROD",
     "source_path": "knowledge_base/classic_texts/sanmingtonghui/all_rules.json",
     "record_sha256": "<该记录 canonical JSON 的 sha256>"}
  ]
}
```

> **为什么哈希正确不等于获准**：记录内容自洽只证明"内容是某份内容"，不证明"它被批准进生产"。因此清单必须带**可信批准来源** `approval_ref`（指向下述专门的 `classic_prod_admission` 回执），且校验器要拒绝无批准来源的自声明 PROD；V 锚仅作验收身份核对，不提供权限。

- [ ] **Step 1: failing test**

> 契约核心：批准与清单都绑定**完整受信身份四元组** `(rule_id, record_sha256, source_path, snapshot_commit)`，**不是仅 ID**；校验返回**已验证完整记录列表**（不是 ID 集合）；并做"清单条目 ↔ 全库存"的**集合相等**对账，防止漏列/多列。

```python
# tests/test_classic_recall_admission.py
import importlib.util
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[1]

def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

adm = _load("classic_admission", "scripts/classic_admission.py")

PATH_B = "knowledge_base/classic_texts/b/all_rules.json"
PATH_S = "knowledge_base/classic_texts/sanmingtonghui/all_rules.json"
# 冻结的四书库存路径（独立于任何清单；verify 必须核验 blobs 恰好覆盖它们）
CORPUS_PATHS = (PATH_B, PATH_S,
                "knowledge_base/classic_texts/ditiansui/all_rules.json",
                "knowledge_base/classic_texts/zipingzhenquan/all_rules.json")
adm.CORPUS_PATHS = CORPUS_PATHS   # 实施时为模块常量

def rule(rid="p1", rule="r1", original="o1"):
    return {"id": rid, "source_book": "b", "source_chapter": "1", "category": "c",
            "subject": "s", "condition": "d", "rule": rule, "original_text": original}

# 可信批准来自外部回执：完整身份四元组（不是 ID 集合）
def approvals(*pairs):
    return { (rid, sha, path, "a"*40) for rid, sha, path in pairs }

def _entry(rid, klass, sha, path):
    return {"rule_id": rid, "klass": klass, "source_path": path, "record_sha256": sha}

def _manifest(entries, commit="a"*40, approval="R:r1@deadbeef", schema="1.0"):
    return {"schema_version": schema, "snapshot_commit": commit,
            "approval_ref": approval, "records": entries}

# blobs 必须由调用方对 CORPUS_PATHS 逐一 cat-file 组装（缺书即验不出来）
def blobs_for(paths_rules):
    return dict(paths_rules)

FULL = {PATH_B: [rule()], PATH_S: [],
        "knowledge_base/classic_texts/ditiansui/all_rules.json": [],
        "knowledge_base/classic_texts/zipingzhenquan/all_rules.json": []}


def test_returns_verified_records_not_ids():
    e = _entry("p1", "PROD", adm.record_sha256(rule()), PATH_B)
    out = adm.verify(_manifest([e]), FULL, commit="a"*40,
                     approved=approvals(("p1", adm.record_sha256(rule()), PATH_B)))
    assert out[0]["rule_id"] == "p1" and out[0]["record"]["id"] == "p1"
    assert out[0]["record_sha256"] == adm.record_sha256(rule())
    assert out[0]["source_path"] == PATH_B and out[0]["snapshot_commit"] == "a"*40


def _valid_approved_state():
    """完整合法批准前态：p1 为 PROD 且四元组批准齐全、清单与库存对账通过。
    库存负例从这里单独变异 blobs，确保拒绝只能来自目标门（批准门已满足）。"""
    e = _entry("p1", "PROD", adm.record_sha256(rule()), PATH_B)
    m = _manifest([e])
    approved = approvals(("p1", adm.record_sha256(rule()), PATH_B))
    return m, approved


def test_whole_book_missing_from_blobs_rejected():
    """库存路径完整门负例。删掉 verify 的 blobs-coverage 检查后本用例必须变红：
    届时 listed==corpus 仍成立（PATH_S 为空、少掉的书无记录可比对），会假绿。"""
    m, approved = _valid_approved_state()
    partial = {PATH_B: [rule()], PATH_S: []}   # 少两本书（ditiansui/zipingzhenquan）
    with pytest.raises(adm.AdmissionError):
        adm.verify(m, partial, commit="a"*40, approved=approved)


def test_duplicate_id_within_same_blob_rejected():
    """库存重复 ID 门负例。删掉重复检查后本用例必须变红：
    _record_in_blob 取首条（内容相同）、哈希与批准都满足，会假绿。"""
    m, approved = _valid_approved_state()
    dup = {**FULL, PATH_B: [rule(), rule()]}   # 同路径两条同 ID
    with pytest.raises(adm.AdmissionError):
        adm.verify(m, dup, commit="a"*40, approved=approved)


def test_same_id_changed_content_even_if_manifest_hash_updated_rejected():
    changed = rule(rule="未批准内容")
    e = _entry("p1", "PROD", adm.record_sha256(changed), PATH_B)
    blob = {**FULL, PATH_B: [changed]}
    old_approval = approvals(("p1", adm.record_sha256(rule()), PATH_B))
    with pytest.raises(adm.AdmissionError):
        adm.verify(_manifest([e]), blob, commit="a"*40, approved=old_approval)


def test_blob_path_must_equal_manifest_path():
    e = _entry("p1", "PROD", adm.record_sha256(rule()), PATH_S)
    with pytest.raises(adm.AdmissionError):
        adm.verify(_manifest([e]), FULL, commit="a"*40, approved=set())


def test_missing_or_empty_manifest_rejected():
    for m in (None, {}):
        with pytest.raises(adm.AdmissionError):
            adm.verify(m, FULL, commit="a"*40, approved=set())


def _valid_state():
    """完整合法前态：一条 QUARANTINE，全部对账通过。"""
    e = _entry("p1", "QUARANTINE", adm.record_sha256(rule()), PATH_B)
    return _manifest([e]), FULL


def test_negatives_from_valid_state_single_field_mutation():
    m, blobs = _valid_state()
    # schema 变异
    with pytest.raises(adm.AdmissionError):
        adm.verify({**m, "schema_version": "999"}, blobs, commit="a"*40, approved=set())
    # commit 非十六进制变异
    with pytest.raises(adm.AdmissionError):
        adm.verify({**m, "snapshot_commit": "zzz"}, blobs, commit="zzz", approved=set())
    # 路径逃逸变异
    bad = dict(m); bad["records"] = [dict(m["records"][0], source_path="../etc/passwd")]
    with pytest.raises(adm.AdmissionError):
        adm.verify(bad, blobs, commit="a"*40, approved=set())


def test_prod_requires_matching_approval_quad():
    e = _entry("p1", "PROD", adm.record_sha256(rule()), PATH_B)
    with pytest.raises(adm.AdmissionError):
        adm.verify(_manifest([e]), FULL, commit="a"*40, approved=set())


def test_quarantine_returns_record_but_marked_not_prod():
    e = _entry("p1", "QUARANTINE", adm.record_sha256(rule()), PATH_B)
    out = adm.verify(_manifest([e]), FULL, commit="a"*40, approved=set())
    assert out[0]["klass"] == "QUARANTINE"


def test_duplicate_entry_rejected():
    e = _entry("p1","QUARANTINE",adm.record_sha256(rule()),PATH_B)
    with pytest.raises(adm.AdmissionError):
        adm.verify(_manifest([e, dict(e)]), FULL, commit="a"*40, approved=set())
```

- [ ] **Step 2: FAIL**（模块缺失）
- [ ] **Step 3: implementation**

```python
# scripts/classic_admission.py
from __future__ import annotations

import hashlib
import json
import re

REQUIRED_TOP = ("schema_version", "snapshot_commit", "approval_ref", "records")
REQUIRED_REC = ("rule_id", "klass", "source_path", "record_sha256")
VALID_KLASS = ("PROD", "QUARANTINE", "PENDING")
SUPPORTED_SCHEMA = "1.0"
ALLOWED_PREFIX = "knowledge_base/classic_texts/"
# 冻结的库存路径：与清单无关，verify 用它核验 blobs 覆盖完整
CORPUS_PATHS = (
    "knowledge_base/classic_texts/ditiansui/all_rules.json",
    "knowledge_base/classic_texts/zipingzhenquan/all_rules.json",
    "knowledge_base/classic_texts/qiongtongbaojian/all_rules.json",
    "knowledge_base/classic_texts/sanmingtonghui/all_rules.json",
)
_HEX40 = re.compile(r"^[0-9a-f]{40}$")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")

# 完整受信身份四元组
Identity = tuple  # (rule_id, record_sha256, source_path, snapshot_commit)


class AdmissionError(RuntimeError):
    pass


def record_sha256(record: dict) -> str:
    return hashlib.sha256(
        json.dumps(record, sort_keys=True, ensure_ascii=False,
                   separators=(",", ":")).encode("utf-8")).hexdigest()


def _valid_classic_path(path: str) -> bool:
    return (isinstance(path, str) and path.startswith(ALLOWED_PREFIX)
            and ".." not in path and path.endswith("/all_rules.json"))


def _record_in_blob(path: str, rid: str, blobs: dict) -> dict | None:
    # 按"清单声明的实际 blob 路径"找记录，而不是全局按 id 找。
    for r in blobs.get(path, []):
        if r.get("id") == rid:
            return r
    return None


def verify(manifest: dict | None, blobs: dict, *, commit: str,
           approved: set[Identity]) -> list[dict]:
    """返回已验证完整记录列表。blobs = {source_path: [records...]}，
    必须由调用方对 CORPUS_PATHS 逐一 `git cat-file blob <commit>:<path>` 组装，
    覆盖冻结的全部库存路径（少任何一本即失败）。"""
    if not isinstance(manifest, dict) or not manifest:
        raise AdmissionError("manifest missing/empty (fail-closed)")
    for k in REQUIRED_TOP:
        if k not in manifest:
            raise AdmissionError(f"manifest missing {k}")
    if manifest["schema_version"] != SUPPORTED_SCHEMA:
        raise AdmissionError(f"unsupported schema {manifest['schema_version']!r}")
    snap = str(manifest["snapshot_commit"])
    if not _HEX40.fullmatch(snap) or snap != str(commit):
        raise AdmissionError("snapshot_commit malformed/mismatch")
    if not str(manifest.get("approval_ref", "")).strip():
        raise AdmissionError("approval_ref missing")

    # 1) blobs 必须恰好覆盖冻结库存路径（整书漏列在集合相等前就被拒绝）
    if set(blobs) != set(CORPUS_PATHS):
        raise AdmissionError(
            f"blobs must cover exactly CORPUS_PATHS; missing="
            f"{sorted(set(CORPUS_PATHS) - set(blobs))[:2]} extra={sorted(set(blobs) - set(CORPUS_PATHS))[:2]}")
    # 2) 先查库存内重复 ID（set 消重前）
    for path, rs in blobs.items():
        ids = [r.get("id") for r in rs]
        if len(ids) != len(set(ids)):
            dup = sorted({i for i in ids if ids.count(i) > 1})
            raise AdmissionError(f"duplicate rule id in blob {path}: {dup[:2]}")

    # 3) 集合相等（清单条目 ↔ 全库存 路径×id）
    corpus = {(p, r.get("id")) for p, rs in blobs.items() for r in rs}
    listed, verified = set(), []
    for rec in manifest["records"]:
        for k in REQUIRED_REC:
            if k not in rec:
                raise AdmissionError(f"entry missing {k}")
        rid, path, sha, klass = (rec["rule_id"], rec["source_path"],
                                 rec["record_sha256"], rec["klass"])
        if klass not in VALID_KLASS:
            raise AdmissionError(f"bad klass {klass} for {rid}")
        if not _valid_classic_path(path):
            raise AdmissionError(f"illegal source_path: {path}")
        if not _HEX64.fullmatch(str(sha)):
            raise AdmissionError(f"bad record_sha256 for {rid}")
        key = (path, rid)
        if key in listed:
            raise AdmissionError(f"duplicate entry {key}")
        listed.add(key)
        rule = _record_in_blob(path, rid, blobs)
        if rule is None:
            raise AdmissionError(f"{rid} not found in declared blob {path}")
        if record_sha256(rule) != sha:
            raise AdmissionError(f"record hash mismatch: {rid}")
        if klass == "PROD":
            if (rid, sha, path, snap) not in approved:
                raise AdmissionError(f"PROD identity not in trusted approval: {rid}")
        verified.append({"rule_id": rid, "klass": klass, "source_path": path,
                         "snapshot_commit": snap, "record_sha256": sha,
                         "record": rule})

    if listed != corpus:
        missing = sorted(corpus - listed)
        extra = sorted(listed - corpus)
        raise AdmissionError(f"manifest/corpus mismatch missing={missing[:3]} extra={extra[:3]}")
    return verified


def prod_verified(verified: list[dict]) -> list[dict]:
    return [v for v in verified if v["klass"] == "PROD"]
```

`approved`（完整身份四元组集合）必须来自**专门的 PROD 准入回执**，不能复用豁免回执，也不能留到实施时临时定义。契约如下（本计划冻结，实施第一步照此核对 `classic_artifacts` 是否需扩展）：

```json
{
  "schema_version": "1.0",
  "kind": "classic_prod_admission",
  "admission_receipt_id": "<uuid>",
  "snapshot_commit": "<40-hex>",
  "approved": [
    {"rule_id": "smth_241_014",
     "record_sha256": "<64-hex>",
     "source_path": "knowledge_base/classic_texts/sanmingtonghui/all_rules.json",
     "permitted_by": "<derived_from 中授权本条的回执 sha>"}
  ],
  "scope": "classic_prod_recall",
  "derived_from": [
    {"ref": "<A6 数据批准回执 sha>", "role": "permission",
     "granted_scope": "classic_prod_recall"},
    {"ref": "<V 验收锚 sha>", "role": "acceptance"}
  ],
  "approver": "<用户/批准主体>",
  "approved_at": "<iso>"
}
```

> `derived_from` 每项带 `role`：`permission`（**唯一权限来源**，须含 `granted_scope`）或 `acceptance`（仅身份/验收核对，**不授权**）；空/未知 role 视为无效。

- `approved` 内**不含 snapshot_commit**——它由回执顶层统一绑定（一批次一快照），防单条走私。
- **授权真实性闭环（来源存在≠派生权限成立）**：`verify_prod_admission(receipt, *, commit, registry) -> set[Identity]` 必须把**三要件分别校验**，不得把不同来源取并集当权限：
  1. **授权客体匹配（权限的唯一来源）**：只从 `derived_from` 中**声明了生产召回权限（`granted_scope` 含 `classic_prod_recall`）的 permission 回执**计算权限集合 `perm_i`；本回执 `approved` 展开的四元组必须 **⊆ ⋃ perm_i**，且**逐条校验 `identity ∈ perm[permitted_by]`**（该条完整四元组必须出现在其 `permitted_by` 所指回执的授权集合内——不是只查并集与 scope）。**`derived_from` 之外的追加对象一律拒绝。**
  2. **验收身份匹配（必要但不授权）**：`derived_from` 中的 **V 验收锚只用于校验“被批准对象与其验收身份一致”**——V 锚的验收对象集合必须**覆盖** `approved` 的四元组客体；**V 验收不提供权限，不得计入 `perm_i`，也不得使未获 A6 生产批准的对象通过**。即：仅被 V 验收、无 A6 生产召回批准的记录 = 拒绝。
  3. **快照一致性**：本回执 `snapshot_commit` 必须等于每条 `derived_from` 回执记录的基准（或其后代提交；实施时以登记链字段为准核对）。
  4. **受信确认与当前状态**：approver 必须匹配登记链中的批准主体；消费时读取登记链的**当前状态**（active/paused/revoked——复用既有 A/S 登记轨的 current_registration 查询；状态不可得 → 视为 revoked）。登记（写入）与撤销后续另按登记轨授权，不在本计划内。
  5. **失败语义（统一为拒绝服务）**：任一要件失败 → **抛 `AdmissionError`** 并附具体拒绝原因（哪条、缺哪一要件）——回执无效/授权不成立/已撤销都属于"清单含 PROD 但授权不成立"的拒绝服务态，**不降级为空召回**；仅当回执结构合法且 `approved` 本身为空（合法零 PROD 回执）时才返回空集。

  对应 failing tests（同 Task 0；`verify_prod_admission` 与 `verify` 同在 `classic_admission.py`，下用 `adm`）：

  ```python
  def _receipt(entries, derived, commit="a"*40, scope="classic_prod_recall"):
      return {"schema_version": "1.0", "kind": "classic_prod_admission",
              "admission_receipt_id": "r1", "snapshot_commit": commit,
              "approved": entries, "scope": scope,
              "derived_from": derived, "approver": "u", "approved_at": "t"}

  # 完整合法前态：两个不同 permission 来源 + 一个验收来源；p1 在 PERM1、p2 在 PERM2；
  # 验收 ACC 同时覆盖 p1/p2。所有门（授权/验收/快照/主体/状态）在此前态都满足。
  SHA_P1, SHA_P2 = "b"*64, "c"*64
  COMMIT = "a"*40
  PERM1 = {"ref": "sha-a6-1", "role": "permission", "granted_scope": "classic_prod_recall"}
  PERM2 = {"ref": "sha-a6-2", "role": "permission", "granted_scope": "classic_prod_recall"}
  ACC   = {"ref": "sha-v",    "role": "acceptance"}
  E1 = {"rule_id": "p1", "record_sha256": SHA_P1, "source_path": PATH_B,
        "permitted_by": "sha-a6-1"}
  E2 = {"rule_id": "p2", "record_sha256": SHA_P2, "source_path": PATH_B,
        "permitted_by": "sha-a6-2"}

  def _legal_registry():
      return {
          "perm":   {"sha-a6-1": {("p1", SHA_P1, PATH_B)},
                     "sha-a6-2": {("p2", SHA_P2, PATH_B)}},
          "accept": {"sha-v": {("p1", SHA_P1, PATH_B),
                               ("p2", SHA_P2, PATH_B)}},
          "status": {"p1": "active", "p2": "active"},
          "snapshot": COMMIT,                    # 受信快照：各回执必须绑定此 commit
          "approver": "u"}                      # 受信批准主体


  def test_legal_receipt_returns_identity_set():
      out = adm.verify_prod_admission(
          _receipt([E1, E2], [PERM1, PERM2, ACC]), commit=COMMIT,
          registry=_legal_registry())
      assert out == {("p1", SHA_P1, PATH_B, COMMIT), ("p2", SHA_P2, PATH_B, COMMIT)}


  def test_legal_zero_prod_receipt_returns_empty_set():
      # approved 为空但仍带结构合法、已批准的零 PROD 回执 -> 空集（唯一合法空集路径）
      assert adm.verify_prod_admission(
          _receipt([], [PERM1, ACC]), commit=COMMIT,
          registry=_legal_registry()) == set()


  # 快照就绪锚：acceptance 的一种独立类型（不是 V 规则验收）。
  # 锚只绑库存投影哈希（内容事实），见主计划 A2.6；registry 提供该锚对应的投影哈希。
  READY = {"ref": "sha-ready", "role": "acceptance",
           "anchor_type": "snapshot_readiness"}

  def test_zero_prod_with_readiness_anchor_only_passes():
      # 无 permission 来源、仅就绪锚，approved==[] 且重算投影与锚一致 -> 空集通过
      reg = _legal_registry()
      reg["ready_inventory_sha"] = {"sha-ready": adm.inventory_projection_sha256(
          [(PATH_B, "p1", SHA_P1), (PATH_B, "p2", SHA_P2)])}
      assert adm.verify_prod_admission(
          _receipt([], [READY]), commit=COMMIT, registry=reg) == set()


  def test_nonzero_prod_readiness_anchor_cannot_replace_v():
      # 独立负例：approved 非空（p1），即使 permission 合法、且就绪锚投影哈希与
      # 重算库存投影一致（投影门通过），也不能用就绪锚替代 V 规则验收 -> 必须拒绝。
      # 关键：投影哈希必须与合法正例相同（不能用 "f"*64），否则删"非零 PROD 必须有 V
      # 覆盖"门后，投影门仍会兜底拒绝，造成假绿。本用例唯一拦截点就是非零/V 限定门。
      reg = _legal_registry()
      reg["ready_inventory_sha"] = {"sha-ready": adm.inventory_projection_sha256(
          [(PATH_B, "p1", SHA_P1), (PATH_B, "p2", SHA_P2)])}
      with pytest.raises(adm.AdmissionError):
          adm.verify_prod_admission(
              _receipt([E1], [PERM1, READY]), commit=COMMIT, registry=reg)


  def test_readiness_anchor_projection_mismatch_rejected():
      # 独立投影门：锚声称的投影哈希 != 按 snapshot_commit 重算值 -> 拒绝
      reg = _legal_registry()
      reg["ready_inventory_sha"] = {"sha-ready": "f"*64}
      with pytest.raises(adm.AdmissionError):
          adm.verify_prod_admission(
              _receipt([], [READY]), commit=COMMIT, registry=reg)


  def test_pointing_wrong_permission_source_rejected_while_all_else_valid():
      # 关键反例（消除假绿）：p2 既在权限并集（PERM2）、又被验收（ACC 覆盖 p2），
      # 但它的 permitted_by 错指 PERM1（PERM1 只授权 p1）。
      # 此时并集门、scope 门、验收门全部通过——只有"逐条 identity ∈ perm[permitted_by]"
      # 能拦截。删除该逐条门，本用例必须由红变绿（这是它存在的唯一理由）。
      reg = _legal_registry()
      e2_wrong = {**E2, "permitted_by": "sha-a6-1"}
      with pytest.raises(adm.AdmissionError):
          adm.verify_prod_admission(
              _receipt([E1, e2_wrong], [PERM1, PERM2, ACC]),
              commit=COMMIT, registry=reg)


  def test_acceptance_not_covering_object_rejected_even_though_permitted():
      # 独立验收覆盖门负例：p2 有合法 permission（PERM2），但验收集合不含 p2
      # -> 仅被授权、未被验收 = 拒绝（不能因有 permission 就放行）
      reg = _legal_registry()
      reg["accept"]["sha-v"] = {("p1", SHA_P1, PATH_B)}   # 验收只覆盖 p1
      with pytest.raises(adm.AdmissionError):
          adm.verify_prod_admission(
              _receipt([E1, E2], [PERM1, PERM2, ACC]),
              commit=COMMIT, registry=reg)


  def test_v_only_acceptance_raises():
      with pytest.raises(adm.AdmissionError):
          adm.verify_prod_admission(
              _receipt([E1], [ACC]), commit=COMMIT, registry=_legal_registry())


  def test_permission_without_scope_raises():
      reg = _legal_registry()
      no_scope = {"ref": "sha-a6-1", "role": "permission", "granted_scope": "other"}
      with pytest.raises(adm.AdmissionError):
          adm.verify_prod_admission(
              _receipt([E1], [no_scope, ACC]), commit=COMMIT, registry=reg)


  def test_snapshot_baseline_mismatch_rejected():
      # 独立"受信来源基准"门（与调用一致性门分离）：
      # 回执 snapshot_commit 保持 == 调用 commit（调用一致性门通过），
      # 仅把 registry.snapshot 改成另一提交 -> 删除来源基准门后本用例应变绿，
      # 证明它独立检验"回执绑定的提交必须是受信来源登记的基准"，而非被调用门兜底。
      reg = _legal_registry(); reg["snapshot"] = "d"*40
      with pytest.raises(adm.AdmissionError):
          adm.verify_prod_admission(
              _receipt([E1], [PERM1, ACC], commit=COMMIT),   # 回执=调用=COMMIT
              commit=COMMIT, registry=reg)                    # 但来源基准是 d*40


  def test_receipt_commit_argument_mismatch_rejected():
      # 独立"调用一致性"门（与上例互补）：回执 snapshot != 调用 commit
      with pytest.raises(adm.AdmissionError):
          adm.verify_prod_admission(
              _receipt([E1], [PERM1, ACC], commit="d"*40),
              commit=COMMIT, registry=_legal_registry())


  def test_wrong_approver_rejected():
      # 独立主体门：approver 不匹配受信批准主体
      reg = _legal_registry()
      r = _receipt([E1], [PERM1, ACC]); r["approver"] = "intruder"
      with pytest.raises(adm.AdmissionError):
          adm.verify_prod_admission(r, commit=COMMIT, registry=reg)


  def test_revoked_status_raises():
      reg = _legal_registry(); reg["status"]["p1"] = "revoked"
      with pytest.raises(adm.AdmissionError):
          adm.verify_prod_admission(
              _receipt([E1], [PERM1, ACC]), commit=COMMIT, registry=reg)


  def test_unknown_status_raises():
      reg = _legal_registry(); del reg["status"]["p1"]
      with pytest.raises(adm.AdmissionError):
          adm.verify_prod_admission(
              _receipt([E1], [PERM1, ACC]), commit=COMMIT, registry=reg)
  ```
- **边界（已核实）**：`classic_artifacts.verify_approval_receipt` 校验的是**生成链豁免回执**（E→R），字段为 `exemption_request_sha256/baseline_commit/...`，**不承载也不推导** PROD 四元组授权；"修订溯源通过"≠"生产准入资格"。

- [ ] Step 4: 运行示例测试并验证 PASS（`verify` 10 项 + `verify_prod_admission` 14 项 = 24；后者尚未实现、未执行）→ **Step 5: Commit** `feat(classic-recall): frozen corpus+dup checks; prod-admission receipt with permission/acceptance split`（须另获当次提交授权）

---

### Task 1: 身份协议

- [ ] 实现与测试同 v2 Task 1（`logical_id` / `content_identity` / `position_key`），`content_identity` 对缺失字段 fail-closed；固定向量断言 `3efb5e34…` / `df83a0b4…`。
- [ ] Commit `feat(classic-recall): three-layer identity`

---

### Task 2: BM25 索引（top_k fail-closed；直接装配 Task 0 的 verified records）

**关键设计**：`load_index` 接收 Task 0 `classic_admission.verify(...)` 返回的**完整已验证记录**（已含 `record` + `record_sha256` + `source_path` + `snapshot_commit`），本身不读盘、不再要 ID 集合——校验与建索引之间不丢哈希基准。

签名：

```python
def load_index(verified_records: list[dict], *, snapshot_commit: str) -> ClassicIndex: ...
```

- [ ] failing tests

```python
def test_load_consumes_verified_records():
    ix = idx.load_index(VERIFIED, snapshot_commit="a"*40)
    assert [r["rule_id"] for r in ix.records] == ["p1"]


def test_rejects_missing_hash_basis_and_swap_after_verify():
    import pytest
    with pytest.raises(TypeError):
        idx.load_index(VERIFIED)                                  # 缺 snapshot_commit
    with pytest.raises(idx.IndexInputError):
        idx.load_index([{"record": RULE, "source_path": P}],      # 缺 record_sha256
                       snapshot_commit="a"*40)
    tampered = dict(VERIFIED[0]); tampered["record"] = dict(RULE, rule="被替换")
    with pytest.raises(idx.IndexInputError):
        idx.load_index([tampered], snapshot_commit="a"*40)       # id 不变、内容换 -> 拒绝


def test_quarantine_records_can_be_excluded():
    prod = classic_admission.prod_verified(VERIFIED_MIXED)       # 只装 PROD
    assert idx.load_index(prod, snapshot_commit="a"*40).records == [...]  # 仅 PROD
```

- [ ] 实现：`load_index` 对每条断言四要素齐全、再算一次 `record_sha256(record)` 必须等于随附值（二次复核），不一致/缺字段抛 `IndexInputError`；收录调 `proto.to_index_record`。**不读任何磁盘文件。** 生产索引的输入是 `prod_verified(verify(...))`。`search` 保留 `top_k>=1`。
- [ ] Commit `feat(classic-recall): index assembles verified records; swap rejected`

---

### Task 3: 检索器（修动态加载；RecallHit 带来源绑定）

**Files:** `scripts/classic_recall_retriever.py`；改两服务端 `_import_tool`（exec 前 `sys.modules[name]=mod`）。

`RecallHit` 在 v2 字段上**新增**：

```python
    snapshot_commit: str       # 已验收提交
    record_sha256: str         # 完整记录 canonical JSON sha
    source_slice: str          # original_text（原文切片引用，可回读）
```

- [ ] `get_index()` 流程（**读提交内容用 `git cat-file blob`，不是 `rev-parse`**；两种失败模式分列）：
  1. 读 `CLASSIC_ADMISSION`；**路径缺失或文件不存在 → 受控空召回**：返回空索引并带 `admission_status="ADMISSION_MISSING"`（服务继续、经典零结果、状态显式暴露；**不抛异常、不吞日志**）——"没有授权"是合法运行态；
  2. 清单存在但**验签失败**（schema/OID/哈希漂移/重复/PROD 无回执授权/登记状态 revoked）→ **抛 `AdmissionError`（拒绝经典通道服务）**——这是异常/篡改态，不是空授权态，禁止吞成空召回；
  3. 正常：解析 `approval_ref` 回执 → `verify_prod_admission(receipt, commit=snapshot_commit, registry)` 得 `approved` 四元组 → **对 `CORPUS_PATHS` 全部四条路径**逐一 `git cat-file blob <snapshot_commit>:<path>` 组装 `blobs`（空书得空列表；**不按清单条目推导读取路径**，否则空书会被覆盖门误拒）→ `verify(...)` → `load_index(prod_verified(verified), snapshot_commit=...)`。
- [ ] failing test：①无 `CLASSIC_ADMISSION` → `get_index()` 返回空索引且 `admission_status=="ADMISSION_MISSING"`、`retrieve()` 返回 `[]`；②清单声明 1 条 PROD 但 `approved` 为空 → 抛 `AdmissionError`（不被吞成空召回）；③monkeypatch cat-file 与清单不符（换内容/错路径/漏列）分别抛错；④`_to_hit` 填充 `snapshot_commit/record_sha256/source_slice`。
- [ ] 首次真实加载集成测试：动态 import（含 sys.modules 注册）后构造 `RecallHit` 不报错。
- [ ] Commit `feat(classic-recall): controlled empty recall without receipt; hard-fail on tampered admission`

---

### Task 4: RRF 融合契约（仅在"有真实案例排名"的链路使用）

**范围澄清（据真实架构，已核实）**：
- **离线 benchmark**：`CaseIndex` 同时产出**案例排名**，经典与案例在此做**真 RRF 融合**（`fuse_with_classic(case_rankings, query)`，`case_rankings` 来自 `case_index` 的真实输出，非空、非 `[]`）。
- **在线 GET 聊天链**：当前**没有 CaseIndex/案例排名**（只有 KB 歌诀全文检索，[api_server.py:1488-1495](file:///g:/project/agent/api_server.py#L1488-L1495)）。因此在线**不宣称 RRF**——它把经典召回作为**旁路证据块**注入（经典单源，不叫"案例+经典融合"）。若未来在线引入 CaseIndex，另立项再开融合。

**Files:** `hybrid_retrieval.py`、`scripts/classic_recall_pipeline.py`

- [ ] failing test（针对离线真融合）

```python
def test_offline_real_case_and_classic_ranked_and_fused():
    cases = [{"fusion_id": "case:p1", ...}]   # 来自 case_index 真实 top_k（非空）
    monkeypatch ... classic 召回 -> [{"fusion_id": "classic:c1", "_dict": {...}}]
    fused = p.fuse_with_classic(cases, query="阳刃")
    ids = {x["fusion_id"] for x in fused}
    assert "case:p1" in ids and "classic:c1" in ids   # 两真实源都在


def test_online_does_not_claim_fusion(monkeypatch):
    # 在线没有案例源：输出块是经典单源文本，且不含"案例"语义；开关关则空
    block = p.recall_block_for_online("阳刃")     # 内部只召回经典、不拼案例
    assert isinstance(block, str)
```

- [ ] 实现 `classic_recall_pipeline.py`（`fusion_id` 适配保留）：
  - `fuse_with_classic(case_rankings, query, ...)`：离线专用；`case_rankings` 必须是传入的真实榜单，每条案例先适配 `fusion_id="case:..."`；经典源配 `fusion_id="classic:..."` 与 `classic_weight()`。
  - **在线新增** `recall_block_for_online(question)`：开关关返回 `""`（零调用）；开则召回经典、直接格式化为证据文本（不走 RRF、不假装案例）。

```python
# classic_recall_pipeline.py（关键签名，输出统一为 list[dict]）
from dataclasses import asdict


def _classic_items(query, **kw):
    """返回 list[dict]（RecallHit.asdict），供 prompt formatter 直接消费。"""
    return [asdict(h) for h in rr.retrieve(query, **kw)]


def fuse_with_classic(case_rankings, query, enabled=None, top_k=20):
    # 案例项适配 case: 前缀；经典项适配 classic: 前缀并带 _dict 供提示词
    ranked_cases = [{"fusion_id": f"case:{c.get('person_id') or c.get('case_id')}",
                     "_case": c} for c in case_rankings]
    on = classic_enabled() if enabled is None else enabled
    sources = [lambda r=ranked_cases: r]
    weights = [1.0]
    if on:
        classics = [{"fusion_id": f"classic:{h.content_identity}",
                     "_dict": asdict(h)} for h in rr.retrieve(query, top_k=top_k)]
        if classics:
            sources.append(lambda c=classics: c)
            weights.append(classic_weight())
    return hr.hybrid_retrieve_multi(sources, id_key="fusion_id",
                                    top_k=top_k, weights=weights)


def classic_evidence_dicts(query, enabled=None):
    """离线 prompt 入参：list[dict] 或 None；关闭零调用。"""
    if not (classic_enabled() if enabled is None else enabled):
        return None
    return _classic_items(query, top_k=5) or None


def recall_block_for_online(question, enabled=None):
    if not (classic_enabled() if enabled is None else enabled):
        return ""
    return format_classic_block(_classic_items(question, top_k=5))
```

> **输出类型统一**：pipeline 对外只给 `list[dict]`（`asdict(RecallHit)`），与 prompt formatter 的 `list[dict]` 入参一致；产品代码不直接传 `RecallHit` 对象给 formatter。
>
> **贯通测试（#5）**：Task 7/8 必须包含一条用**真实 `RecallHit` 对象**经 `retrieve → asdict → format_classic_block/四预算 → 最终提示词` 的用例（不喂手工字典），验证字段名（`content_identity/source_book/rule` 等）端到端对得上；`format_classic_block` 由 pipeline 与 `rag_prompt_builder` 共用同一实现（建议放 pipeline，prompt 模块 import），避免两处字段名漂移。
- [ ] `hybrid_retrieval.py` 保留 `rrf_fuse_weighted/hybrid_retrieve_multi`；删除独立 `CLASSIC_SOURCE_ENABLED` 常量，开关单一来源 = config。
- [ ] Commit `feat(hybrid): real case+classic RRF offline; online classic block (no fake fusion)`

---

### Task 5: REST + MCP 入口（受同一开关）

- [ ] REST `POST /api/classic/recall`：处理函数先判 `classic_enabled()`，False 返回 `{"enabled": false, "hits": []}` 且**不实例化检索器**（测试断言 `_get_classic_recall` 未被调用）；True 才召回。
- [ ] MCP `classic_recall` 同样在关闭时返回禁用提示且不加载。
- [ ] 修两文件 `_import_tool`（sys.modules）。
- [ ] Commit `feat(api/mcp): classic recall gated by single switch`

---

### Task 6: 离线提示词逐分支完整实现（修占位与早返回）

**Files:** `rag_prompt_builder.py`；Test `tests/test_classic_recall_prompt.py`

实现要求（**不用含 `...` 的 f-string**；保留 base/few-shot；经典块受预算保护，不被尾部截断）：

- [ ] 签名加 `classic_evidence: list[dict] | None = None`；顶部计算一次 `classic_block`。
- [ ] **四条路径**（补 v3 漏掉的 legacy 有案例分支；[rag_prompt_builder.py:227-244](file:///g:/project/agent/rag_prompt_builder.py#L227-L244)）：
  1. `enable_rag=False`
  2. `option_grounded(_hybrid)`
  3. **legacy 有案例**（`top_k_cases` 非空）
  4. legacy 无案例
  每条都要把 `classic_block` 并入最终 `injection`，无任何绕过。
- [ ] **预算算法（冻结单一接口与行为，不留两方案）**：切分接口定为——`base_system` 整体即"必要基础指令"（benchmark 传入的 `SYSTEM_PROMPT_BENCHMARK`/`SYSTEM_PROMPT` 本就是纯指令段，**不要求调用方再标记**）；其余三块为 classic / evidence / few-shot。新函数：

```python
MAX_CLASSIC_CHARS = 2000
MAX_FEWSHOT_CHARS = 1500   # few-shot 块总字符上限（新增；既有 MAX_FEWSHOT_* 为条目级）

def _compose_four_blocks(*, instruction: str, classic_block: str,
                         evidence_block: str, fewshot_block: str,
                         total: int = MAX_TOTAL_CHARS) -> str:
    """经典证据非空时的优先级与额度：instruction ≤ total−MAX_CLASSIC−MAX_FEWSHOT；
    classic 整块（含标签与分隔符）≤ MAX_CLASSIC_CHARS；evidence 条目从尾减；
    fewshot 受条目级与 MAX_FEWSHOT_CHARS 双上限。无自由叙述块可牺牲。"""
```

**适用范围（关键，消除与兼容回归的冲突）**：新预算 **仅在 `classic_evidence` 非空（经典开启）时启用**。`classic_evidence=None` 时**完全走原 `_compose_prompt` 路径，不设新上限、不抛错**——已实测原路径：5000 字正常返回、20000 字截成 8000 字、均不抛错。因此"超大指令抛错"只发生在经典开启时。

**新预算超预算行为（仅经典开启时；核算含标签/分隔符）**：
1. **指令上限是公式**：`len(instruction) > total − MAX_CLASSIC_CHARS − MAX_FEWSHOT_CHARS` → **抛 ValueError**（经典开启时）。
2. **classic 预算核算（预留截断标记长度）**：`MAX_CLASSIC_CHARS` 计整块（标签 `<经典条文>`/`</经典条文>`、每条 `- [hash] ` 前缀与换行都计入）；截断标记常量 `TRUNC_MARK = "…（截断）"`，其长度 `len(TRUNC_MARK)` **必须预先从该条可用空间中扣除**（截满再追加会多出该长度，外部复算 2000→2005）。**新条目的可用长度 = MAX_CLASSIC_CHARS − 已用字节 − 本条前缀与分隔符 − （预计截断时）len(TRUNC_MARK)**，按字符截断后再追加标记；条目从尾丢弃但至少保留 1 条（该条按上式截断）。**直接断言整块 `len(classic_block) ≤ MAX_CLASSIC_CHARS`**（不只断言总提示词 ≤8000）。
3. **evidence 超额**：条目按分数从尾部减，块头保留。
4. **few-shot**：受既有条目级上限 + `MAX_FEWSHOT_CHARS` 总上限双约束。
5. 由 1 保证指令不超限、2 保证 classic 有预留，函数对任意输入保证 `len(输出) ≤ total`。
- [ ] **经典关闭兼容回归**：`classic_evidence=None` 时**必须走原路径**，输出与原 `_compose_prompt` 结果**字节一致**：`assert p_new == p_old`；并覆盖原路径两种大输入——**5000 字正常返回、20000 字截成 8000 字，均不抛错**。
- [ ] failing tests（必须覆盖）：

```python
HITS = [{"content_identity": "abc", "source_book": "三命通会",
         "source_chapter": "卷一", "rule": "阳刃凶", "score": 1.0}]

def test_rag_disabled_keeps_base_and_adds_classic():
    p = rpb.build_system_prompt("BASEPROMPT", {}, None, enable_rag=False, classic_evidence=HITS)
    assert "BASEPROMPT" in p and "阳刃凶" in p and "..." not in p.split("阳刃凶")[0][-3:]

def test_option_grounded_branch_has_classic():
    class CI:
        def option_evidence(self, *a, **k): return {"A": [], "B": [], "C": [], "D": []}
    p = rpb.build_system_prompt("BASE", {}, CI(), enable_rag=True,
        retrieval_mode="option_grounded", options=["a","b","c","d"], classic_evidence=HITS)
    assert "BASE" in p and "阳刃凶" in p

def test_legacy_no_cases_still_injects():
    class Empty:
        def top_k_cases(self, *a, **k): return []
    p = rpb.build_system_prompt("BASE", {}, Empty(), enable_rag=True, classic_evidence=HITS)
    assert "阳刃凶" in p and "BASE" in p

def test_no_evidence_no_classic_tag():
    p = rpb.build_system_prompt("BASE", {}, None, enable_rag=False)
    assert "<经典条文>" not in p

def test_legacy_with_cases_injects_classic():
    class WithCases:
        def top_k_cases(self, *a, **k):
            return [{"case_id": "c1", "person_id": "p1"}]
    p = rpb.build_system_prompt("BASE", {}, WithCases(), enable_rag=True, classic_evidence=HITS)
    assert "阳刃凶" in p and "BASE" in p


def test_classic_off_output_unchanged_from_original_compose():
    # classic_evidence=None → 必须走原路径，与 _compose_prompt 字节一致
    p_new = rpb.build_system_prompt("BASE", {}, WithRealCases(), enable_rag=True)
    p_old = original_compose_reference(...)   # 固定基线串，实施时以内联期望或快照
    assert p_new == p_old
    assert "<经典条文>" not in p_new


def test_classic_off_large_inputs_use_original_path_no_raise():
    # 关闭场景（真 None，不传 HITS）：原路径行为——5000 字正常、20000 字截 8000、均不抛错
    p5k = rpb.build_system_prompt("命" * 5000, {}, None, enable_rag=False)
    assert len(p5k) == 5000 and "<经典条文>" not in p5k
    p20k = rpb.build_system_prompt("命" * 20000, {}, None, enable_rag=False)
    assert len(p20k) == rpb.MAX_TOTAL_CHARS          # 8000


def test_oversized_instruction_with_classic_on_raises():
    # 经典开启时才受新预算：20000 字指令 > total−MAX_CLASSIC−MAX_FEWSHOT → 抛错
    import pytest
    with pytest.raises(ValueError):
        rpb.build_system_prompt("命" * 20000, {}, None,
                                enable_rag=False, classic_evidence=HITS)


def test_legal_large_base_keeps_classic_and_within_budget():
    # 合法上限的指令（经典开启）：经典仍完整在输出
    max_instruction = rpb.MAX_TOTAL_CHARS - rpb.MAX_CLASSIC_CHARS - rpb.MAX_FEWSHOT_CHARS
    p = rpb.build_system_prompt("命" * (max_instruction - 1), {}, None,
                                enable_rag=False, classic_evidence=HITS)
    assert len(p) <= rpb.MAX_TOTAL_CHARS and "阳刃凶" in p


def test_first_classic_entry_over_limit_truncated_with_marker():
    huge = [{"content_identity": "big", "source_book": "三命通会",
             "source_chapter": "卷一", "rule": "长" * 3000, "score": 1.0}]
    p = rpb.build_system_prompt("BASE", {}, None, enable_rag=False, classic_evidence=huge)
    block = rpb.extract_classic_block(p)          # 抽出经典块单独核验
    assert len(block) <= rpb.MAX_CLASSIC_CHARS    # 整块严格 ≤ 2000（含标签/标记）
    assert "…（截断）" in block and "（截断）" in p
    assert len(p) <= rpb.MAX_TOTAL_CHARS


def test_classic_only_without_cases_or_rag():
    # suppress_rag / 无案例索引（benchmark 早返回场景）也要能只给经典
    p = rpb.build_system_prompt("BASE", {}, None, enable_rag=False, classic_evidence=HITS)
    assert "阳刃凶" in p
```

- [ ] Commit `feat(rag): classic evidence on all 4 branches; budget protects classic block`

---

### Task 7: 离线真实调用方接线（benchmark，覆盖早返回与"仅经典"）

> 仅新增 `build_system_prompt` 参数不产生消费。且有两层早返回：
> - **外层 [_resolve_system_prompt](file:///g:/project/agent/benchmark/runners/run_benchmark.py#L544-L554)**：当 `suppress_rag=True 且 suppress_apb=True` 时在 [L545-546](file:///g:/project/agent/benchmark/runners/run_benchmark.py#L545-L546) **直接 `return SYSTEM_PROMPT_BENCHMARK`**——内层调用次数为 0，**只改内层四个早返回无法覆盖它**。
> - **内层 [_resolve_system_prompt_inner](file:///g:/project/benchmark/runners/run_benchmark.py#L557-L600)** 另有多个早返回，只改 586/572 两处不能覆盖。

**Files:** `benchmark/runners/run_benchmark.py`、`rag_prompt_builder.py`（Task 6）

需要接线/覆盖的路径（逐条）：

| 路径 | 位置 | 处理 |
| --- | --- | --- |
| **外层 `suppress_rag=True 且 suppress_apb=True`** | [L545-546](file:///g:/project/agent/benchmark/runners/run_benchmark.py#L545-L546) | **在此提前取经典证据**；经典开 → `SYSTEM_PROMPT + classic_block`（仅经典），经典关 → 维持基准。**必须改外层**，否则该组合下经典永远到不了内层 |
| `suppress_rag` 或 `BAZI_RAG!=1` 且无 few-shot | [567-569](file:///g:/project/agent/benchmark/runners/run_benchmark.py#L567-L569) | 先取经典证据；开启时 `SYSTEM_PROMPT + classic_block` |
| 同上但有 few-shot | [570-580](file:///g:/project/agent/benchmark/runners/run_benchmark.py#L570-L580) | 传 `classic_evidence`（Task 6 enable_rag=False 分支） |
| RAG 开但 `case_index is None` | [584-585](file:///g:/project/agent/benchmark/runners/run_benchmark.py#L584-L585) | **仅经典、无案例**也要注入 |
| RAG 正常 | [586-598](file:///g:/project/agent/benchmark/runners/run_benchmark.py#L586-L598) | 传 `classic_evidence`（真实融合，见下） |

实现：外层与内层各自在返回前计算一次经典证据（关闭为 None、零调用）；外层双 suppress 路径**单独取一次**（不能依赖内层）。**离线证据来自真实融合**：正常 RAG 路径先用 `case_index.top_k_cases(...)` 得真实案例榜单，调 `fuse_with_classic(...)` 融合后取经典 `_dict`；外层/内层早返回（无案例）用单源经典块。

**开关正交（2×2）**：`suppress_rag` 关案例 RAG；`CLASSIC_RECALL_ENABLED` 独立控制经典。`suppress_rag=True 且 classic 开` → 无案例块、**有经典块**；`suppress_rag=True 且 classic 关` → 完全无注入。

- [ ] failing tests（删任一接线即红）：
  1. **外层双 suppress + 经典开**（直接调 `_resolve_system_prompt(suppress_rag=True, suppress_apb=True)`）→ 含标记，且断言 `_resolve_system_prompt_inner` 调用次数为 0 时标记仍在（证明外层自己注入）；
  2. **外层双 suppress + 经典关** → 等于 `SYSTEM_PROMPT_BENCHMARK`、无标记；
  3. `BAZI_RAG!=1` 无 few-shot + 经典开（569）；
  4. `case_index=None` + 经典开（585，仅经典）；
  5. 正常 RAG：真实 `top_k_cases` 非空 + 经典开 → 经 `fuse_with_classic`，案例与经典标记都在（断言调了融合函数）；
  6. `suppress_rag × classic` 2×2 注入/不注入正确；
  7. 经典关 → 各路径无标记、召回计数 0，提示词与现状字节一致。
  用 monkeypatch 让融合入口返回带 `经典标记离线` 的真实结构 `_dict`；每条删除对应接线必须变红。
- [ ] Commit `feat(benchmark): outer double-suppress injection; real case+classic fusion; orthogonal switches`

---

### Task 8: 在线端到端（经典单源旁路 + 删接线即失败 + GET 路由）

**范围（与 Task 4 澄清一致）**：在线链无案例排名源（[api_server.py:1488-1495](file:///g:/project/agent/api_server.py#L1488-L1495) 只有 KB 歌诀检索），**不使用 `fuse_with_classic`、不宣称 RRF**；产品路径唯一入口是 `recall_block_for_online`（经典单源旁路块）。离线的融合契约见 Task 4/7，两者不得混用。

**Files:** `api_server.py`；`scripts/classic_recall_pipeline.py`（`recall_block_for_online`）；Test `tests/test_classic_recall_wiring_e2e.py`

- [ ] Step 1 failing（**真实 GET SSE 路由**，非 POST、非纯函数）：用 `TestClient.get("/api/chat/stream", params={...})`（路由见 [api_server.py:1429](file:///g:/project/agent/api_server.py#L1429)），monkeypatch：
  - `classic_enabled()=True`；
  - **替换 `recall_block_for_online`** 为返回含标记 `经典标记XYZ` 的块（在线无案例源，单源旁路，**不 mock 融合函数**）；
  - 替换 `_stream_claude` 捕获 `system_prompt/enriched_msg` 后 yield done。
  - 断言捕获输入含 `经典标记XYZ`。
- [ ] Step 2 关闭：`classic_enabled()=False` 时块为空、模型输入无标记、召回调用计数 0。
- [ ] Step 3 **删接线即红**：删除 SSE 中对 `recall_block_for_online` 的调用/追加行，Step 1 失败。
- [ ] 实现：SSE 内在 [kb_gejue 注入点 1522](file:///g:/project/agent/api_server.py#L1522-L1523) 旁加 `block = classic_recall_pipeline.recall_block_for_online(message)`，非空则追加 `enriched_msg`；**不调用 `fuse_with_classic`**（在线无案例榜单，避免虚构融合）。
- [ ] Commit `feat(api): online GET chat injects classic recall block (single-source, no fake RRF)`

> 仅当 GET 路由因鉴权/会话依赖无法在 TestClient 驱动时，才允许抽纯函数兜底；但仍必须保留一条**真实 GET 路由 → 捕获模型输入**的用例，纯函数测试不能替代它。

---

### Task 9: 版本切换 / 回退 + 消费身份验证

**Files:** `scripts/classic_recall_retriever.py`、新增切换脚本（建议 `scripts/switch_classic_snapshot.py`）；Test
- [ ] 索引按 `snapshot_commit` 版本化存放/缓存；切换 = 更换绑定 commit 与对应 admission 清单后重建。
- [ ] failing test：构造 v1/v2 两个快照（同 ID 不同内容→不同 `record_sha256`），切换后召回的 `snapshot_commit/record_sha256/source_slice` 随之改变；回退回 v1 后命中恢复 v1 值。
- [ ] **消费身份验证（复用 A2.5，非本任务新做）**：记录级 `commit:path` 比对由独立前置 [主计划 A2.5](file:///g:/project/agent/docs/superpowers/plans/2026-10-05-distillation-completion-master-plan.md) 的 `verify_classic_record_identity.py` 完成（用 `git cat-file blob <oid>:<path>` 读记录；`git rev-parse` 只给 blob OID，不能读记录）。本任务只**消费其通过结论**并在索引装载时二次比对随附 `record_sha256`，避免 A↔B 循环。
- [ ] 提供回退演练：上一版索引/清单保留可一键切回；测试覆盖回退路径。
- [ ] Commit `feat(classic-recall): snapshot versioning, rollback, consumer identity verify`

---

### Task 10: 聚焦回归与真实加载门

- [ ] 全量 `tests/test_classic_recall_*.py` PASS；`ruff check .`；`scripts/affected_tests.py --run`。
- [ ] 真实数据冒烟（非 fake）：用一份**测试用 admission 清单——四书全库存记录列齐（满足集合相等），仅 1–2 条标 PROD、其余显式 QUARANTINE/PENDING**（不能只放 1–2 条，否则覆盖门/集合相等失败），绑定测试 commit；REST/helper 返回且仅返回这 1–2 条命中，每条命中三新字段可回读同一记录；确认默认开关关闭时线上/离线均无经典注入。

## Self-Review

- 文档层五项对账（不等于终审裁定、规格冻结或实施验证通过）：
  1. **库存独立冻结**：`CORPUS_PATHS` 为模块常量；`verify` 先断言 blobs 恰好覆盖四书路径（整书漏列即拒）、再查每路径内重复 ID（set 消重前）、最后集合相等；整书漏列与同路径重复 ID 两个负例（已由外部复审内存重放验证：10 项通过、删门即红）。
  2. **PROD 授权与验收分离**：`classic_prod_admission` schema（`derived_from` 带 `role: permission|acceptance`，permission 须含 `granted_scope`；acceptance 分两型——**V 规则验收锚**与**快照就绪锚 `anchor_type:"snapshot_readiness"`**）；**逐条** `identity ∈ perm[permitted_by]`（不是只查并集），V 验收锚**仅作规则身份匹配、不授权**；**就绪锚仅在 `approved==[]` 时有效**（零 PROD：无 permission、仅就绪锚、投影重算一致→空集），**非零 PROD 不得用就绪锚替代 V**；另核快照一致性、批准主体、登记链当前状态。**失败语义：任一要件失败抛 `AdmissionError`**（不吞错降级），仅"结构合法、已批准的零 PROD 回执（V+permission 空批准，或仅就绪锚且投影一致）"返回空集。已列 **14 项**测试（11 项 V/permission 体系：正例/合法零 PROD/指错来源/验收未覆盖/V-only/无 scope/快照基准/调用一致/主体/revoked/状态缺失；**+3 项就绪锚**：仅就绪锚零 PROD 通过、非零 PROD 就绪锚替 V 拒绝（**其投影哈希与合法正例一致**，唯一拦截点是非零/V 限定门，删门即假绿）、投影不符拒绝），均**仅有定义、未执行**；`classic_artifacts.verify_approval_receipt` 只覆盖豁免链，不承载 PROD 权限。就绪锚绑定的库存投影哈希域（排除 `approval_ref` 等授权引用，破哈希循环）见主计划 A2.6。
  3. **旧 RRF 要求清除**：B 计划头部不变量 3 按链路分列；Task 8 删除 `_hit`/`fuse_with_classic` 旧解包，改单源旁路；Task 4 测试 `_hit`→`_dict`；主计划 BW3 同步。
  4. **预算适用范围**：`base_system` 整体=指令；**新预算仅在 `classic_evidence` 非空时启用**——指令上限为 `total−MAX_CLASSIC−MAX_FEWSHOT`，超限抛错；classic 整块含标签/分隔符，fewshot 总限为 `MAX_FEWSHOT_CHARS`。无经典证据走原路径、不设新上限；`None` 的兼容断言为 `p_new == p_old`（原路径 5000 字正常、20000 字截至 8000，均不抛错）。上述新预算与兼容用例仍为待实施要求，不是已通过的产品测试。
  5. **运行态三分（区分空召回 / 合法零 PROD / 拒绝服务）**：无准入清单 → 受控空召回（`ADMISSION_MISSING`，服务继续）；结构合法且已批准的零 PROD 回执 → 正常运行、召回恒零结果；清单含 PROD 但验签失败/授权不成立/已撤销 → `AdmissionError` 拒绝经典通道服务。
- 负例纪律：schema/OID/路径负例从完整合法前态单字段变异（`_valid_state`/`_valid_approved_state`），批准门不兜底；权限负例从 `_legal_registry()` 完整合法前态（含两 permission 来源、验收、快照、主体、状态）单独变异，关键"指错来源"反例保证删逐条门即红。**突变验证范围（校准，不得夸大）**：schema/OID/路径负例与库存两门负例**均已内存执行**（外部复审重放 10 项通过）；其中**仅库存两门**完成过"删目标门 → 负例变红"的删门突变验证；`verify_prod_admission` 的 14 项测试（含"指错来源""验收未覆盖""非零 PROD 就绪锚替 V""投影不符"等独立门反例）**仅有定义、未执行**——属实施阶段，不因设计终审而视为已通过。
- 前轮结论保持：残留 15、GET `/api/chat/stream`、`cat-file` 读记录、fail-closed、四元组批准、verified-records 接口、清单↔库存集合相等。
- 实施首确认点：对接受信登记链中的 `classic_prod_admission` 及其显式生产召回权限来源；字段级数据批准本身不自动授予生产消费权。**无准入清单**可受控空召回；合法且零 PROD 的清单可得到零结果；**清单含 PROD 但权限空集、回执缺失/无效或状态不可得**必须 `AdmissionError`，不得把“尚未获准”一概吞成空召回。实际登记、实施、提交均仍需对应授权。

## Execution Handoff

v3 保存于 `docs/superpowers/plans/2026-10-05-classic-recall-rag-integration.md`。仍需 R-A/代码授权与 A 硬前置；之后选 ①Subagent-Driven 或 ②Inline 执行。
