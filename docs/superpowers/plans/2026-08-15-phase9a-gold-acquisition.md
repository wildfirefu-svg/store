# Phase 9A-Gold item-centered 人工 Gold 采集 Implementation Plan（v32）

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 按 v1.8 规约建立 item-centered 人工 Gold（112 项，A 提议 + B 盲审 + C 裁决），产出 `GOLD_READY / GOLD_BLOCKED_ACQUISITION` 之一终态并密封。

**Architecture:** 纯本地零 LLM API；复用 Phase 9A 冻结语料。阶段机：`None → config_frozen → code_frozen → sealed`。关键顺序：**基线 → builder 生成草稿 config → validator 校验草稿 → 人工确认/修改 → validator 重校验 → Task 2 原子冻结最终 config → 7 个独立工具任务逐冻结 → code_frozen → A 采集 → HN sample/r1 packet/verification packet 冻结 → B/C 盲审 + r2/r3 → finalize 双终态 + reconcile + guard 验证**。

**Tech Stack:** Python 3.11+、sqlite3（只读 URI）、git object 读取、pytest、ruff（E9/F821 基线）。

**设计依据：** `docs/superpowers/specs/2026-08-14-phase9a-gold-data-spec.md` v1.8（commit `ad97083`，APPROVED（第 16 轮设计审核通过，取代 v1.7）：C 裁决四态状态机与优先级、六枚举 blocked_reason 与生产者所有权、blocked_detail_code、positives/no_positive_evidence 互斥、阶段级 BLOCKED 边界）。
**前置冻结：** Phase 9A（manifest_v4 sealed）+ Phase 9A-R1（manifest_v5 sealed）。

**命令约定：** PowerShell；路径基于 `__file__`；commit 用显式 pathspec；pre-commit stash 冲突可原样重试一次，禁止 `--no-verify`。

**CLI 生产入口约定（P24-P0-2/P25-P0-1/P25-P0-2）：** 所有 gold CLI 统一经外部最小 bootstrap 启动。
每个新 PowerShell 会话先执行一次初始化（单引号 here-string 原样赋值、无变量展开；全文与测试常量 `BOOTSTRAP_CMD` 逐字一致）：

```powershell
$BOOTSTRAP = @'
import hashlib,json,subprocess,sys,types
from pathlib import Path
t=subprocess.run(['git','rev-parse','--show-toplevel'],capture_output=True,text=True)
if t.returncode!=0 or not t.stdout.strip():
    raise SystemExit('BOOTSTRAP_REPO_ROOT_UNRESOLVED')
R=Path(t.stdout.strip()).resolve()
argv=sys.argv[1:]
gi=(argv.index('--gold-dir') if '--gold-dir' in argv else None)
gd=(Path(argv[gi+1]) if gi is not None else R/'docs/phase9a/gold')
m=json.loads((gd/'gold_manifest.json').read_bytes())
e=m['entries']['gold_launch_py']
if e['strategy']!='git_canonical_lf':
    raise SystemExit('BOOTSTRAP_LAUNCHER_STRATEGY_UNEXPECTED')
p=Path(e['path'])
p=(p.resolve() if p.is_absolute() else (R/p).resolve())
b=p.read_bytes()
d=hashlib.sha256(b.replace(b'\r\n',b'\n')).hexdigest()
g=subprocess.run(['git','-C',str(R),'show','HEAD:docs/phase9a/gold/gold_launch.py'],capture_output=True)
if g.returncode!=0 or not g.stdout:
    raise SystemExit('BOOTSTRAP_GIT_ANCHOR_UNAVAILABLE')
a=hashlib.sha256(g.stdout.replace(b'\r\n',b'\n')).hexdigest()
if d!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_GIT_DRIFT')
if e['sha256']!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_SHA_MISMATCH')
mod=types.ModuleType('gold_launch')
mod.__file__=str(p)
sys.modules['gold_launch']=mod
exec(compile(b,str(p),'exec'),mod.__dict__)
mod.bootstrap_main(argv)
'@
```

然后（P26-P0-2：**每个生产 Run 必须是单一自包含 PowerShell invocation**——代理每次命令启动独立 shell，
变量不跨调用保存，“先初始化会话再运行”会退回空命令 exit 0 静默空跑；赋值、执行、输出断言必须同块完成，
断言失败即 throw，fail-closed 不依赖人工检查 Expected）：

```powershell
$BOOTSTRAP = @'
<上方 here-string 全文，逐字复制>
'@
$out = & .venv/Scripts/python.exe -c $BOOTSTRAP <logical_name> [--gold-dir DIR] [--stage STAGE] [impl args...] 2>&1
if ($LASTEXITCODE -ne 0 -or "$out" -notmatch '<expected business output>') { throw "bootstrap run failed: $out" }
```

各 Task 的 Run 块均按此模板内联 here-string 全文（不使用跨块变量）。
时序纪律（P26-P0-3）：目标代码的 git HEAD 锚要求可执行字节已提交——首次运行某目标的 bootstrap 命令前，
该目标文件与其冻结 manifest 条目必须已 commit（否则 TARGET_GIT_ANCHOR_UNAVAILABLE fail-closed）。
仓库根定位（P26-中优）：bootstrap 用 `git rev-parse --show-toplevel` 解析仓库根（不依赖 cwd；
非仓库/ git 不可用 → BOOTSTRAP_REPO_ROOT_UNRESOLVED fail-closed），与“路径基于 __file__”的文档约定一致。

**输出断言纪律（P25-P0-1）：** `$BOOTSTRAP` 未初始化时 `python -c ""` 会 exit 0 静默空跑——每条生产命令执行后
必须核对 Expected 的业务输出行（如 `gold config validation passed` / `reconcile_gold passed` /
`finalize_gold: acquisition_verdict=...`）；exit 0 但无预期输出 = bootstrap 未生效，视为失败。
**bootstrap 信任锚（P25-P0-2）：** launcher 完整性由 git HEAD blob 独立锚绑定（三方一致：磁盘字节 == git 提交字节 ==
manifest 条目 SHA，git_canonical_lf 口径）——协调篡改 manifest + 工作区 launcher 无法通过（git 历史重写超出威胁模型，
可由远程/审计发现）；安全门一律 if/raise，禁用 assert（`python -O`/PYTHONOPTIMIZE 会删除 assert）。
`gold_launch.py` 与五个目标文件（含 finalize_gold）的直接执行均已禁用（DIRECT_EXECUTION_DISABLED）。
**提交纪律：** 每个 commit 前先 `git status --porcelain` + `git diff --cached --name-only` 核对暂存清单，防止卷入并行蒸馏线 churn。
**测试纪律：** 所有测试用 tmp fixture/镜像，真实调用生产函数验证本 Task 行为；禁止依赖未来任务产物；no-network monkeypatch 禁止工具链意外读取网络或 LLM API。

---

## v32 revision notes

本次 v32 局部修订针对计划 v31 复审（第 31 轮）的 1 项非阻断加固建议（spec v1.8 继续 PASS，commit `ad97083`）：

- **中优** `validate_reusable_bv_rows` 中 `recomputed.get(sid, [])` 把「缺少重算证据」当成「真实零候选」：现场空候选行配合 `recomputed={}` 会被互相印证而放行（已复现）。当前 Task 11 为全部 expected steps 生成该映射，故不阻断现有调用链，但缺证据即等于失去独立证据。修复：缺 key 改为明确拒绝（`BV_RESULTS_RECOMPUTE_MISSING`），并以 `recomputed[sid]` 直取；`test_reuse_gate_binds_item_and_count` 补两个负向/正向断言——「空候选行 + 空 recomputed」被拒，「真实零候选 + 明确零重算证据」仍可复用。

---

## 输入基线（Task 0 复核）

| 输入 | 路径 | 用途 |
|---|---|---|
| KB 快照（只读） | `docs/phase8/marriage-capability/kb_snapshot.db` | 冻结语料 |
| classic_texts 冻结版 | `docs/phase8/marriage-capability/classic_texts_freeze.json` + git object | 冻结语料 |
| 112 项清单 | `docs/phase9a/retrieval/item_query_map.json` | item 定义来源 |
| Phase 8 语义源 | `docs/phase8/marriage-capability/required_knowledge.jsonl` + `knowledge_audit.jsonl` | required_term/query_specs 来源 |
| Phase 8 manifest | `docs/phase8/marriage-capability/phase8_freeze_manifest.json` | 上游冻结基线 |
| Phase 9A manifest | `docs/phase9a/retrieval/manifest_v4.json` | 上游冻结基线 |
| Phase 9A 检索器 | `docs/phase9a/retrieval/retriever.py` | canonical_key 解析 + doc_text（只读复用，不修改） |

---

## Task 0: 基线验证 + 输入 SHA 记录

**Files:**
- Create: `docs/phase9a/gold/upstream_inputs_sha.json`
- Test: `tests/test_phase9a_gold.py`

- [ ] **Step 1: 复核 Phase 9A/R1 对账与输入存在性**

Run:
```powershell
.venv/Scripts/python.exe docs/phase9a/retrieval/reconcile9a.py
.venv/Scripts/python.exe docs/phase9a/r1/reconcile_r1.py
.venv/Scripts/python.exe docs/phase8/marriage-capability/p8_reconcile.py
Test-Path docs/phase9a/retrieval/item_query_map.json
Test-Path docs/phase8/marriage-capability/required_knowledge.jsonl
Test-Path docs/phase8/marriage-capability/knowledge_audit.jsonl
Test-Path docs/phase8/marriage-capability/phase8_freeze_manifest.json
```
Expected: 三个 reconcile exit 0 无 FAIL；全部 True。

- [ ] **Step 2: 写失败测试**

`tests/test_phase9a_gold.py`（新建文件，顶部 helper）：
```python
import hashlib
import importlib.util
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
P9 = REPO / "docs" / "phase9a" / "retrieval"
P9R1 = REPO / "docs" / "phase9a" / "r1"
PG = REPO / "docs" / "phase9a" / "gold"
P8 = REPO / "docs" / "phase8" / "marriage-capability"

sys.path.insert(0, str(P8))
sys.path.insert(0, str(P9))
sys.path.insert(0, str(PG))


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_module(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, REPO / rel)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


# P24-P0-2/P25-P0-2: 外部最小 bootstrap（固定命令，无文件可篡改）：
# 1) 读 gd manifest 取 gold_launch_py 条目；2) 磁盘字节按 git_canonical_lf 口径核验；
# 3) manifest 身份由独立锚绑定——git HEAD blob（协调篡改 manifest+工作区 launcher 无法通过）；
# 4) 三方一致（磁盘 == git == 条目）后对同一 validated bytes compile+exec → bootstrap_main。
# 安全门一律 if/raise（禁用 assert：python -O/PYTHONOPTIMIZE 会删除 assert）。
# 与命令约定段 $BOOTSTRAP here-string 逐字一致。
BOOTSTRAP_CMD = """
import hashlib,json,subprocess,sys,types
from pathlib import Path
t=subprocess.run(['git','rev-parse','--show-toplevel'],capture_output=True,text=True)
if t.returncode!=0 or not t.stdout.strip():
    raise SystemExit('BOOTSTRAP_REPO_ROOT_UNRESOLVED')
R=Path(t.stdout.strip()).resolve()
argv=sys.argv[1:]
gi=(argv.index('--gold-dir') if '--gold-dir' in argv else None)
gd=(Path(argv[gi+1]) if gi is not None else R/'docs/phase9a/gold')
m=json.loads((gd/'gold_manifest.json').read_bytes())
e=m['entries']['gold_launch_py']
if e['strategy']!='git_canonical_lf':
    raise SystemExit('BOOTSTRAP_LAUNCHER_STRATEGY_UNEXPECTED')
p=Path(e['path'])
p=(p.resolve() if p.is_absolute() else (R/p).resolve())
b=p.read_bytes()
d=hashlib.sha256(b.replace(b'\\r\\n',b'\\n')).hexdigest()
g=subprocess.run(['git','-C',str(R),'show','HEAD:docs/phase9a/gold/gold_launch.py'],capture_output=True)
if g.returncode!=0 or not g.stdout:
    raise SystemExit('BOOTSTRAP_GIT_ANCHOR_UNAVAILABLE')
a=hashlib.sha256(g.stdout.replace(b'\\r\\n',b'\\n')).hexdigest()
if d!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_GIT_DRIFT')
if e['sha256']!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_SHA_MISMATCH')
mod=types.ModuleType('gold_launch')
mod.__file__=str(p)
sys.modules['gold_launch']=mod
exec(compile(b,str(p),'exec'),mod.__dict__)
mod.bootstrap_main(argv)
"""


class TestGoldBaseline:
    def test_upstream_inputs_sha(self):
        sha = _load_json(PG / "upstream_inputs_sha.json")
        assert sha["schema_version"] == "1.0"
        p8m = _load_json(P8 / "phase8_freeze_manifest.json")
        # P24-P0-1: phase8_freeze_manifest 的 entries 是 list（按 path 去重）——与生成脚本同一 path 索引口径
        p8_by_path = {e["path"]: e for e in p8m["entries"]}
        assert len(p8_by_path) == len(p8m["entries"])  # path 唯一
        rk = "docs/phase8/marriage-capability/required_knowledge.jsonl"
        ka = "docs/phase8/marriage-capability/knowledge_audit.jsonl"
        assert sha["required_knowledge_sha256"] == p8_by_path[rk]["sha256"]
        assert sha["knowledge_audit_sha256"] == p8_by_path[ka]["sha256"]

    def test_kb_snapshot_raw_sha(self):
        # P24-P0-1: kb_snapshot.db 在 Phase 8 manifest 有条目且 strategy=raw_bytes——raw-byte SHA 与条目单源一致
        sha = _load_json(PG / "upstream_inputs_sha.json")
        expected = hashlib.sha256((P8 / "kb_snapshot.db").read_bytes()).hexdigest()
        assert sha["kb_snapshot_sha256"] == expected
        p8m = _load_json(P8 / "phase8_freeze_manifest.json")
        kb = {e["path"]: e for e in p8m["entries"]}["docs/phase8/marriage-capability/kb_snapshot.db"]
        assert kb["strategy"] == "raw_bytes" and kb["sha256"] == expected
```

- [ ] **Step 3: 运行确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldBaseline -q`
Expected: FAIL。

- [ ] **Step 4: 生成 upstream_inputs_sha.json（manifest 单源 + kb_snapshot raw-byte SHA）**

```python
import hashlib
import json, sys
from pathlib import Path
sys.path.insert(0, "docs/phase8/marriage-capability")
sys.path.insert(0, "docs/phase9a/retrieval")
import phase9a_manifest as pm
P8 = Path("docs/phase8/marriage-capability")
PG = Path("docs/phase9a/gold")
p8m = json.loads((P8 / "phase8_freeze_manifest.json").read_text(encoding="utf-8"))
p9m = json.loads((Path("docs/phase9a/retrieval") / "manifest_v4.json").read_text(encoding="utf-8"))
# P23-P0-1: phase8_freeze_manifest 的 entries 是 list（按 path 去重），不是逻辑名 dict——按 path 建唯一索引
p8_by_path: dict[str, dict] = {}
for _e in p8m["entries"]:
    if _e["path"] in p8_by_path:
        sys.exit(f"P8_MANIFEST_DUPLICATE_PATH: {_e['path']}")
    p8_by_path[_e["path"]] = _e


def _p8_digest(rel_path: str) -> str:
    """P23-P0-1: 按条目自身 strategy 重算磁盘字节 digest（不只信 manifest 记录值）。"""
    e = p8_by_path.get(rel_path)
    if e is None:
        sys.exit(f"P8_MANIFEST_ENTRY_MISSING: {rel_path}")
    raw = Path(rel_path).read_bytes()
    s = e["strategy"]
    if s == "raw_bytes":
        return hashlib.sha256(raw).hexdigest()
    if s == "git_canonical_lf":
        return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
    if s == "json_canonical":
        obj = json.loads(raw.decode("utf-8"))
        return hashlib.sha256((json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")).hexdigest()
    if s == "jsonl_canonical":
        lines = [l for l in raw.decode("utf-8").splitlines() if l.strip()]
        payload = "".join(json.dumps(json.loads(l), sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n" for l in lines)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()
    sys.exit(f"P8_UNKNOWN_STRATEGY: {s}")


RK = "docs/phase8/marriage-capability/required_knowledge.jsonl"
KA = "docs/phase8/marriage-capability/knowledge_audit.jsonl"
KB = "docs/phase8/marriage-capability/kb_snapshot.db"
CF = "docs/phase8/marriage-capability/classic_texts_freeze.json"


def _p8_verified(rel_path: str) -> str:
    d = _p8_digest(rel_path)
    if d != p8_by_path[rel_path]["sha256"]:
        sys.exit(f"UPSTREAM_SHA_DRIFT: {rel_path} (disk vs p8 manifest)")
    return d


out = {
    "schema_version": "1.0",
    # P23-P0-1: 按条目自身 strategy 重算磁盘字节并与 p8 manifest 记录双确认
    "required_knowledge_sha256": _p8_verified(RK),
    "knowledge_audit_sha256": _p8_verified(KA),
    "item_query_map_sha256": p9m["entries"]["item_query_map"]["sha256"],
    # 冻结语料快照：raw-byte SHA（搜索执行器运行时重算比对，CORPUS_SHA_MISMATCH 门）；kb 条目即 raw_bytes，与 p8 记录双确认
    "kb_snapshot_sha256": _p8_verified(KB),
    # classic freeze：本字段用 raw-byte 口径（validate/corpus 门同口径重算）；另按 p8 条目（json_canonical）交叉确认与 Phase 8 冻结一致
    "classic_texts_freeze_sha256": hashlib.sha256((P8 / "classic_texts_freeze.json").read_bytes()).hexdigest(),
    "note": "required_knowledge/knowledge_audit 为 p8 条目 jsonl_canonical 口径；kb/classic 本字段为 raw-byte SHA；均经磁盘重算双确认",
}
if _p8_digest(CF) != p8_by_path[CF]["sha256"]:
    sys.exit("UPSTREAM_SHA_DRIFT: classic_texts_freeze (p8 canonical cross-check)")
PG.mkdir(parents=True, exist_ok=True)
(PG / "upstream_inputs_sha.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
print("upstream_inputs_sha written")
```

- [ ] **Step 5: 测试转绿 + Commit**

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldBaseline -q`
Expected: PASS。
```powershell
git add -- docs/phase9a/gold/upstream_inputs_sha.json tests/test_phase9a_gold.py
git diff --cached --name-only
git commit -m "feat(phase9a-gold): baseline validation + upstream inputs SHA (single-source from manifests)"
```

---

## Task 1a: config builder 生成草稿 config + 独立可信 launcher

**Files:**
- Create: `docs/phase9a/gold/build_gold_config.py`
- Create: `docs/phase9a/gold/gold_launch.py`（P23-P0-4：独立冻结的最小可信 CLI launcher，全部 CLI 生产入口的唯一信任门面；
  build_gold_config 自身在 bootstrap 时序下先运行后冻结，保留直接执行，属人工监督例外）
- Test: `tests/test_phase9a_gold.py`

**失败状态（生产函数必须显式 exit）：**
- `UPSTREAM_SHA_MISMATCH`：upstream_inputs_sha.json 与 manifest 记录不一致
- `ITEM_COUNT_NOT_112`：item_query_map 解析后不是 112 项
- `DUPLICATE_ITEM_ID`：存在重复 item_id

**生产入口：** `build_gold_config.py --output-dir DIR`

- [ ] **Step 1: 写失败测试**

```python
def _json_canonical_sha(raw: bytes) -> str:
    obj = json.loads(raw.decode("utf-8"))
    return hashlib.sha256((json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")).hexdigest()


def _mirror_config_manifest(tmp_path: Path, upstream_override: dict | None = None) -> Path:
    """P28-P0-1: 构造临时 gd——复制真实 config_frozen manifest，可选把 upstream_inputs_sha 换成
    自洽（条目摘要同步重算）的篡改副本，用于验证 builder 的上游绑定确实生效且 fail-closed。"""
    real = _load_json(PG / "gold_manifest.json")
    gd = tmp_path / "gd"
    gd.mkdir(parents=True)
    entries = {k: dict(v) for k, v in real["entries"].items()
               if k in ("build_gold_config_py", "upstream_inputs_sha", "upstream_manifest_v4")}
    if upstream_override is not None:
        base = _load_json(PG / "upstream_inputs_sha.json")
        base.update(upstream_override)
        raw = (json.dumps(base, ensure_ascii=False, indent=1) + "\n").encode("utf-8")
        p = gd / "upstream_inputs_sha.tampered.json"
        p.write_bytes(raw)
        entries["upstream_inputs_sha"] = {"path": str(p), "strategy": "json_canonical", "sha256": _json_canonical_sha(raw)}
    (gd / "gold_manifest.json").write_bytes(
        (json.dumps({"schema_version": "1.0", "stage": "config_frozen", "entries": entries}, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    return gd


class TestGoldConfigBuilder:
    def test_builder_requires_frozen_self_and_upstream(self):
        m = _load_json(PG / "gold_manifest.json")
        assert "build_gold_config_py" in m["entries"]
        assert "upstream_inputs_sha" in m["entries"]
        # P28-P0-1: manifest_v4 本体也是被消费的上游身份记录，必须在 builder 执行前冻结
        assert "upstream_manifest_v4" in m["entries"]
        # P15-P0-4: manifest helper 本体在 config 阶段冻结（publisher gate / finalize 预检的信任根）
        assert "phase9a_manifest_py" in m["entries"]
        # P18-P0-1: 信任链依赖 p8_freeze 同样冻结
        assert "p8_freeze_py" in m["entries"]
        # P23-P0-4: 独立可信 launcher 同样冻结（全部 CLI 生产入口的唯一信任门面）
        assert "gold_launch_py" in m["entries"]

    def test_builder_generates_all_draft_configs(self, tmp_path):
        builder = _load_module("build_gold_config", "docs/phase9a/gold/build_gold_config.py")
        out_dir = tmp_path / "gold"
        out_dir.mkdir()
        builder.main(PG, output_dir=out_dir)
        for name in (
            "gold_item_definitions.json",
            "gold_search_plans.json",
            "gold_b_verification_plans.json",
            "gold_hn_qc_config.json",
            "gold_guard_config.json",
            "gold_roles.json",
        ):
            assert (out_dir / name).exists(), name
        defs = json.loads((out_dir / "gold_item_definitions.json").read_text(encoding="utf-8"))
        assert len(defs["items"]) == 112

    def test_builder_p8_manifest_list_regression(self, tmp_path):
        # P26-P0-1: 真实 Phase 8 manifest 回归——entries 是 list（非逻辑名 dict），builder.main 全链路可运行
        p8m = _load_json(P8 / "phase8_freeze_manifest.json")
        assert isinstance(p8m["entries"], list) and len(p8m["entries"]) == 28
        paths = [e["path"] for e in p8m["entries"]]
        assert len(set(paths)) == len(paths)  # path 唯一
        assert "docs/phase8/marriage-capability/required_knowledge.jsonl" in paths
        assert "docs/phase8/marriage-capability/knowledge_audit.jsonl" in paths
        builder = _load_module("build_gold_config", "docs/phase9a/gold/build_gold_config.py")
        out_dir = tmp_path / "gold_p8"
        builder.main(PG, output_dir=out_dir)  # 旧 dict 读法在此 TypeError；path 索引 + strategy 重算可运行
        assert len(json.loads((out_dir / "gold_item_definitions.json").read_text(encoding="utf-8"))["items"]) == 112

    def test_builder_rejects_upstream_inputs_byte_drift(self, tmp_path):
        # P28-P0-1: upstream_inputs_sha 磁盘字节被换（条目摘要未同步）→ 冻结门/本地复核必须 fail-closed
        builder = _load_module("build_gold_config", "docs/phase9a/gold/build_gold_config.py")
        gd = _mirror_config_manifest(tmp_path)
        m = json.loads((gd / "gold_manifest.json").read_bytes().decode("utf-8"))
        e = m["entries"]["upstream_inputs_sha"]
        p = Path(e["path"])
        p = p if p.is_absolute() else (REPO / p)
        tampered = tmp_path / "upstream_drift.json"
        obj = json.loads(p.read_bytes().decode("utf-8"))
        obj["kb_snapshot_sha256"] = "0" * 64
        tampered.write_bytes((json.dumps(obj, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
        e["path"] = str(tampered)  # 条目摘要保持原值 → 磁盘 != 记录
        (gd / "gold_manifest.json").write_bytes(
            (json.dumps(m, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
        out_dir = tmp_path / "gold_drift"
        with pytest.raises(SystemExit) as ei:
            builder.main(gd, output_dir=out_dir)
        assert "SHA drift before use" in str(ei.value) or "UPSTREAM_SHA_MISMATCH" in str(ei.value)
        assert not out_dir.exists() or not (out_dir / "gold_item_definitions.json").exists()

    def test_builder_rejects_item_query_map_three_way_drift(self, tmp_path):
        # P28-P0-1: upstream 副本自洽（条目摘要同步重算）但 item_query_map_sha256 被改 →
        # 三方核对（frozen upstream vs manifest_v4 条目）必须 fail-closed，此前只比现场 manifest_v4 会放过
        builder = _load_module("build_gold_config", "docs/phase9a/gold/build_gold_config.py")
        gd = _mirror_config_manifest(tmp_path, {"item_query_map_sha256": "a" * 64})
        with pytest.raises(SystemExit) as ei:
            builder.main(gd, output_dir=tmp_path / "gold_3way")
        assert "item_query_map (frozen upstream vs manifest_v4 entry)" in str(ei.value)
        assert not (tmp_path / "gold_3way" / "gold_item_definitions.json").exists()

    def test_builder_dependencies_resolve_from_passed_gd(self, tmp_path):
        # P28-P0-1: gd 是依赖解析根——同一份真实 PG 内容放进临时 gd 也必须跑通（不再硬编码 PG/P9）
        builder = _load_module("build_gold_config", "docs/phase9a/gold/build_gold_config.py")
        gd = _mirror_config_manifest(tmp_path / "ok")
        out_dir = tmp_path / "ok" / "out"
        builder.main(gd, output_dir=out_dir)
        assert len(json.loads((out_dir / "gold_item_definitions.json").read_text(encoding="utf-8"))["items"]) == 112
```

- [ ] **Step 2: 运行确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldConfigBuilder -q`
Expected: FAIL。

- [ ] **Step 3: 实现 build_gold_config.py**

```python
"""Phase 9A-Gold：从 Phase 8/9A 冻结数据生成 config 草稿（112 项定义 + 搜索计划 + B verification 计划 + HN QC + guard + roles 模板）。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent.parent
P9 = REPO / "docs" / "phase9a" / "retrieval"
P8 = REPO / "docs" / "phase8" / "marriage-capability"
PG = REPO / "docs" / "phase9a" / "gold"


def _atomic_json(path: Path, payload: dict) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    json.loads(tmp.read_text(encoding="utf-8"))
    os.replace(tmp, path)


def _digest(raw: bytes, strategy: str) -> str:
    """四策略 SHA（与 p8_freeze / phase9a_manifest 同口径，单点定义避免分支漂移）。"""
    if strategy == "raw_bytes":
        return hashlib.sha256(raw).hexdigest()
    if strategy == "git_canonical_lf":
        return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
    if strategy == "json_canonical":
        obj = json.loads(raw.decode("utf-8"))
        return hashlib.sha256((json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")).hexdigest()
    if strategy == "jsonl_canonical":
        lines = [l for l in raw.decode("utf-8").splitlines() if l.strip()]
        payload = "".join(json.dumps(json.loads(l), sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n" for l in lines)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()
    sys.exit(f"UNKNOWN_STRATEGY: {strategy}")


def _entry_path(rel: str) -> Path:
    """manifest 条目 path → 绝对路径（仓库内相对路径按 REPO 解析；镜像/临时目录的绝对路径原样使用）。"""
    p = Path(rel.replace("\\", "/"))
    return p if p.is_absolute() else REPO / p


def main(gd: Path, output_dir: Path | None = None) -> None:
    out = output_dir or gd
    sys.path.insert(0, str(P9))
    sys.path.insert(0, str(P8))
    import phase9a_manifest as pm
    # P28-P0-1: 冻结集含 upstream_manifest_v4——manifest_v4 本体也是被消费的上游身份记录，必须 freeze-before-use
    pm.verify_frozen(gd / "gold_manifest.json", ["build_gold_config_py", "upstream_inputs_sha", "upstream_manifest_v4"], required_stage="config_frozen")
    # P28-P0-1: 依赖一律从传入 gd 的 Gold manifest 解析（不再硬编码 PG/P9）。manifest 单次读取后，
    # 每个被消费的条目再做「单次读盘 + 按条目 strategy 复核」，解析只消费返回的已验证字节——
    # 保证「被验证的字节 == 被消费的字节」，消除 verify→reopen 窗口。
    entries = json.loads((gd / "gold_manifest.json").read_bytes().decode("utf-8")).get("entries", {})

    def _validated_entry(entry: dict, label: str) -> bytes:
        raw = _entry_path(entry["path"]).read_bytes()
        if _digest(raw, entry["strategy"]) != entry["sha256"]:
            sys.exit(f"UPSTREAM_SHA_MISMATCH: {label} (disk vs manifest record)")
        return raw

    def _validated(name: str) -> bytes:
        e = entries.get(name)
        if e is None:
            sys.exit(f"UPSTREAM_NOT_FROZEN: {name}")
        return _validated_entry(e, name)

    upstream = json.loads(_validated("upstream_inputs_sha").decode("utf-8"))
    p9m = json.loads(_validated("upstream_manifest_v4").decode("utf-8"))
    # P26-P0-1: phase8_freeze_manifest 的 entries 是 list（按 path 去重），不是逻辑名 dict。
    # 该文件不在 Gold manifest 冻结集内，但其被取用的每个值都与已冻结的 upstream_inputs_sha 双确认
    # （rk/ka：frozen upstream == p8 条目值 == 磁盘重算值），身份由冻结的 upstream 传递锚定。
    p8m = json.loads((P8 / "phase8_freeze_manifest.json").read_bytes().decode("utf-8"))
    p8_by_path: dict[str, dict] = {}
    for _e in p8m["entries"]:
        if _e["path"] in p8_by_path:
            sys.exit(f"P8_MANIFEST_DUPLICATE_PATH: {_e['path']}")
        p8_by_path[_e["path"]] = _e

    def _p8_validated(rel_path: str) -> bytes:
        """P27-P0-2: 单次读取 + 按 p8 条目 strategy 核验磁盘字节，返回同一份已验证字节
        （后续解析只消费返回字节，不再重开文件——消除 verify→reopen 窗口）。"""
        e = p8_by_path.get(rel_path)
        if e is None:
            sys.exit(f"P8_MANIFEST_ENTRY_MISSING: {rel_path}")
        return _validated_entry(e, rel_path)

    base = "docs/phase8/marriage-capability/"
    rk_rel = base + "required_knowledge.jsonl"
    ka_rel = base + "knowledge_audit.jsonl"
    rk_raw = _p8_validated(rk_rel)
    if upstream["required_knowledge_sha256"] != p8_by_path[rk_rel]["sha256"]:
        sys.exit("UPSTREAM_SHA_MISMATCH: required_knowledge (frozen upstream vs p8 manifest)")
    audit_raw = _p8_validated(ka_rel)
    if upstream["knowledge_audit_sha256"] != p8_by_path[ka_rel]["sha256"]:
        sys.exit("UPSTREAM_SHA_MISMATCH: knowledge_audit (frozen upstream vs p8 manifest)")
    # P28-P0-1: item_query_map 三方核对——已冻结 upstream 记录值 == manifest_v4 条目值 == 磁盘重算值；
    # 文件路径也取自 manifest_v4 条目（不再硬编码 P9/item_query_map.json）。
    iqm_entry = p9m["entries"].get("item_query_map")
    if iqm_entry is None:
        sys.exit("UPSTREAM_SHA_MISMATCH: item_query_map (manifest_v4 entry missing)")
    if upstream["item_query_map_sha256"] != iqm_entry["sha256"]:
        sys.exit("UPSTREAM_SHA_MISMATCH: item_query_map (frozen upstream vs manifest_v4 entry)")
    item_map = json.loads(_validated_entry(iqm_entry, "item_query_map").decode("utf-8"))
    # P27-P0-2: rk/audit 从已核验字节解析（不重开文件）
    rk = {r["case_id"]: r for r in (json.loads(l) for l in rk_raw.decode("utf-8").splitlines() if l.strip())}
    audit = {r["case_id"]: r for r in (json.loads(l) for l in audit_raw.decode("utf-8").splitlines() if l.strip())}
    items = []
    for item in item_map["items"]:
        case_id = item["case_id"]
        item_id = item["item_id"]
        req_term = ""
        if case_id in audit:
            for audit_item in audit[case_id]["items"]:
                if audit_item["item_id"] == item_id:
                    req_term = audit_item.get("prompt_evidence", {}).get("required_term", "")
                    break
        query_specs = []
        if case_id in rk:
            for rk_item in rk[case_id]["items"]:
                if rk_item["item_id"] == item_id:
                    query_specs = rk_item.get("query_specs", [])
                    break
        query_terms = []
        for qs in query_specs:
            args = qs.get("args", {})
            term = args.get("query") or args.get("name") or args.get("combo_name") or (args.get("gan", "") + args.get("zhi", "")) or args.get("gan_or_zhi", "")
            if term:
                query_terms.append(term)
        items.append({
            "item_id": item_id,
            "case_id": case_id,
            "required_term": req_term,
            "query_specs": query_specs,
            "item_description": f"required_term={req_term}; query_terms={','.join(query_terms[:3])}",
            "upstream": {
                "required_knowledge_path": "docs/phase8/marriage-capability/required_knowledge.jsonl",
                "required_knowledge_sha256": upstream["required_knowledge_sha256"],
                "knowledge_audit_path": "docs/phase8/marriage-capability/knowledge_audit.jsonl",
                "knowledge_audit_sha256": upstream["knowledge_audit_sha256"],
            },
        })
    items.sort(key=lambda i: i["item_id"])
    if len(items) != 112:
        sys.exit(f"ITEM_COUNT_NOT_112: {len(items)}")
    item_ids = [i["item_id"] for i in items]
    if len(set(item_ids)) != len(item_ids):
        sys.exit("DUPLICATE_ITEM_ID")
    out.mkdir(parents=True, exist_ok=True)
    _atomic_json(out / "gold_item_definitions.json", {"schema_version": "1.0", "items": items})
    plans = []
    corpus_sha = upstream["kb_snapshot_sha256"]
    for item in items:
        item_id = item["item_id"]
        terms = [t for t in item["required_term"].split("|") if t.strip()] or [item_id]
        plans.append({
            "item_id": item_id,
            "steps": [
                {"step_id": f"{item_id}_s1", "step_type": "positive_search", "entrypoint": "search_gejue", "args": {"query": terms[0], "category": "婚姻"}, "query_terms": terms, "filters": {}, "corpus_snapshot_sha256": corpus_sha},
                {"step_id": f"{item_id}_hn_s1", "step_type": "hard_negative_search", "entrypoint": "search_gejue", "args": {"query": terms[0], "category": "婚姻"}, "query_terms": terms, "filters": {"exclude_relevant": True}, "corpus_snapshot_sha256": corpus_sha},
            ],
        })
    _atomic_json(out / "gold_search_plans.json", {"schema_version": "1.0", "plans": plans})
    bv_plans = []
    for item in items:
        item_id = item["item_id"]
        terms = [t for t in item["required_term"].split("|") if t.strip()] or [item_id]
        bv_plans.append({
            "item_id": item_id,
            "steps": [{"step_id": f"{item_id}_bv1", "step_type": "b_verification", "entrypoint": "search_gejue", "args": {"query": terms[0], "category": "婚姻"}, "query_terms": terms, "filters": {}, "corpus_snapshot_sha256": corpus_sha}],
        })
    _atomic_json(out / "gold_b_verification_plans.json", {"schema_version": "1.0", "plans": bv_plans})
    _atomic_json(out / "gold_hn_qc_config.json", {
        "schema_version": "1.0", "seed": 20260814, "ratio": 0.2, "stratify_by": "item_id",
        "sample_count_formula": "ceil(total_hn * 0.2)", "per_item_min_formula": "floor(n_hn_i * 0.2)",
        "remainder_allocation": "item_id 字典序逐层 +1", "overflow_return": "缺口回流剩余层（同序继续补足）",
        "rng": "random.Random(20260814) 全局单实例", "note": "样本列表先于 r1 盲审包构造冻结",
    })
    _atomic_json(out / "gold_guard_config.json", {
        "schema_version": "1.0",
        "protected_paths": [
            "docs/phase9a/gold/gold_v1.json",
            "docs/phase9a/gold/gold_manifest.json",
        ],
        "activation": "GOLD_RECEIPT 发布后激活；guard 自行读取 receipt 并重算 manifest SHA 验证绑定；激活前校验 receipt.artifacts 与 reconcile_gold.expected_artifact_set 精确一致",
        "note": "修订必须新建 gold_v2.json；receipt.artifacts 由 finalize_gold 按 expected_artifact_set(rounds) 生成，guard 不再维护 non_manifest_artifacts",
    })
    _atomic_json(out / "gold_roles.json", {
        "schema_version": "1.0", "curator_A": "PLACEHOLDER_HUMAN_A", "curator_B": "PLACEHOLDER_HUMAN_B", "curator_C": None,
        "note": "采集前必须人工填写为互不相同的人类身份；C 可选但须采集前冻结；未指定或身份相同 → BLOCKED_ROLE_ASSIGNMENT",
    })
    print(f"gold config draft written: {len(items)} items")


def _main_impl(gd: Path, argv: list[str]) -> None:
    """P27-P0-1: CLI 业务入口——由外部 bootstrap → launcher 从已验证字节模块调用。
    gd 是依赖解析根（Gold manifest 所在目录），output_dir 仅在显式给出时覆盖产物落盘位置；
    builder 先提交+冻结使 git 锚生效，再经 bootstrap 生成配置——顶层代码不再先于校验执行。"""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=None)
    args = parser.parse_args(argv)
    main(gd, output_dir=args.output_dir)


if __name__ == "__main__":
    # P27-P0-1: 直接执行已禁用——生产入口统一走外部 bootstrap：
    # python -c "$BOOTSTRAP" build_gold_config_py
    sys.exit("DIRECT_EXECUTION_DISABLED: use bootstrap build_gold_config_py")
```

- [ ] **Step 3b: 创建独立可信 launcher `gold_launch.py`（P23-P0-4：全部 CLI 生产入口的唯一信任门面）**

```python
"""Phase 9A-Gold：最小可信 CLI launcher（独立冻结文件；目标模块不提供直接 __main__ 生产入口）。

P23-P0-4: 同文件 launcher 无法阻止被篡改目标脚本的顶层代码先执行（Python 必先执行磁盘文件才能到达
其 __main__ 块）。本文件是独立信任入口：顶层只有 import/常量/def；执行任何目标前完成两级信任链
可信加载与目标条目冻结核验——目标磁盘字节漂移时，其顶层代码从不被执行。
本文件自身在 Task 1a 以 git_canonical_lf 冻结（gold_launch_py）；完整性由外部 bootstrap 的
git HEAD 独立锚绑定（P25-P0-2：磁盘字节 == git 提交字节 == manifest 条目三方一致才可执行；
协调篡改 manifest + 工作区文件无法通过；安全门 if/raise，python -O 不失效）。

用法（经外部 bootstrap，直接执行已禁用）：
  python -c "$BOOTSTRAP" <logical_name> [--gold-dir DIR] [--stage STAGE] [impl args...]
目标模块必须提供 _main_impl(gd: Path, argv: list[str])。
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import types
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent.parent
PG = REPO / "docs" / "phase9a" / "gold"

# P26-P0-3: 可执行 logical → 仓库路径 allowlist（冻结在本文件内；本文件字节由外部 bootstrap 的
# git HEAD 锚绑定，因此 allowlist 不可被 manifest/工作区协调篡改绕过）
EXECUTABLE_ALLOWLIST = {
    "p8_freeze_py": "docs/phase8/marriage-capability/p8_freeze.py",
    "phase9a_manifest_py": "docs/phase9a/retrieval/phase9a_manifest.py",
    "retriever_py": "docs/phase9a/retrieval/retriever.py",
    "build_gold_config_py": "docs/phase9a/gold/build_gold_config.py",
    "validate_gold_config_py": "docs/phase9a/gold/validate_gold_config.py",
    "gold_read_access_py": "docs/phase9a/gold/gold_read_access.py",
    "gold_search_exec_py": "docs/phase9a/gold/gold_search_exec.py",
    "gold_hn_sampler_py": "docs/phase9a/gold/gold_hn_sampler.py",
    "gold_blind_packet_builder_py": "docs/phase9a/gold/gold_blind_packet_builder.py",
    "gold_unblind_mapper_py": "docs/phase9a/gold/gold_unblind_mapper.py",
    "b_workspace_publisher_py": "docs/phase9a/gold/b_workspace_publisher.py",
    "gold_validate_py": "docs/phase9a/gold/gold_validate.py",
    "reconcile_gold_py": "docs/phase9a/gold/reconcile_gold.py",
    "finalize_gold_py": "docs/phase9a/gold/finalize_gold.py",
    # P27-P0-3: 三个持久化 producer 脚本（Task 10/11/12，取代 inline 脚本）同样受锚
    "gold_freeze_snapshot_py": "docs/phase9a/gold/gold_freeze_snapshot.py",
    "gold_build_packets_py": "docs/phase9a/gold/gold_build_packets.py",
    "gold_blind_round_py": "docs/phase9a/gold/gold_blind_round.py",
}


def _git_anchor_check(logical: str, entry: dict, repo_root: Path) -> None:
    """P26-P0-3: 可执行目标双重绑定（本函数随 launcher 字节受 git 锚保护）：
    (a) logical 必须在 allowlist；(b) 条目 path 解析后必须等于 allowlist 仓库路径
    （manifest 指向副本/别处即拒绝 TARGET_PATH_NOT_ALLOWED）；
    (c) 磁盘字节与 git HEAD blob 独立比对（git_canonical_lf 口径）——协调篡改 manifest 条目+目标文件无法通过。"""
    allowed_rel = EXECUTABLE_ALLOWLIST.get(logical)
    if allowed_rel is None:
        sys.exit(f"TARGET_NOT_IN_ALLOWLIST: {logical}")
    allowed = (repo_root / allowed_rel).resolve()
    path = Path(entry["path"])
    path = path.resolve() if path.is_absolute() else (repo_root / path).resolve()
    if path != allowed:
        sys.exit(f"TARGET_PATH_NOT_ALLOWED: {logical}")
    proc = subprocess.run(["git", "-C", str(repo_root), "show", f"HEAD:{allowed_rel}"], capture_output=True)
    if proc.returncode != 0 or not proc.stdout:
        sys.exit(f"TARGET_GIT_ANCHOR_UNAVAILABLE: {logical}")
    disk = path.read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(disk).hexdigest() != hashlib.sha256(proc.stdout.replace(b"\r\n", b"\n")).hexdigest():
        sys.exit(f"TARGET_GIT_DRIFT: {logical}")


def _trusted_one(logical: str, entry: dict, repo_root: Path, err: str):
    """P19-P0-1: 单模块可信加载（TOCTOU 闭合）：唯一一次 read_bytes → 策略核验 → compile+exec 注入。"""
    path = Path(entry["path"])
    path = path.resolve() if path.is_absolute() else (repo_root / path).resolve()
    if not path.exists():
        sys.exit(f"{err}: {logical} (file missing)")
    validated_bytes = path.read_bytes()
    strategy = entry.get("strategy")
    if strategy == "raw_bytes":
        digest = hashlib.sha256(validated_bytes).hexdigest()
    elif strategy == "git_canonical_lf":
        digest = hashlib.sha256(validated_bytes.replace(b"\r\n", b"\n")).hexdigest()
    else:
        sys.exit(f"{err}: {logical} (unsupported strategy for trusted load: {strategy})")
    if digest != entry["sha256"]:
        sys.exit(f"{err}: {logical} (independent SHA mismatch)")
    mod_name = path.stem
    saved = sys.modules.get(mod_name)
    mod = types.ModuleType(mod_name)
    mod.__file__ = str(path)
    sys.modules[mod_name] = mod
    try:
        exec(compile(validated_bytes, str(path), "exec"), mod.__dict__)
    except BaseException:
        if saved is not None:
            sys.modules[mod_name] = saved
        else:
            sys.modules.pop(mod_name, None)
        raise
    return mod


def _trusted_chain(entries: dict, repo_root: Path, err: str):
    """P19-M-1: 两级信任链事务加载（p8_freeze → phase9a_manifest）；任一级失败恢复两级原缓存。"""
    dep_entry = entries.get("p8_freeze_py")
    if dep_entry is None or dep_entry.get("strategy") != "raw_bytes":
        sys.exit(f"{err}: p8_freeze_py (entry missing or strategy not raw_bytes)")
    dep_saved = sys.modules.get("p8_freeze")

    def _restore_dep() -> None:
        if dep_saved is not None:
            sys.modules["p8_freeze"] = dep_saved
        else:
            sys.modules.pop("p8_freeze", None)

    _trusted_one("p8_freeze_py", dep_entry, repo_root, err)
    helper_entry = entries.get("phase9a_manifest_py")
    if helper_entry is None or helper_entry.get("strategy") != "raw_bytes":
        _restore_dep()
        sys.exit(f"{err}: phase9a_manifest_py (entry missing or strategy not raw_bytes)")
    try:
        return _trusted_one("phase9a_manifest_py", helper_entry, repo_root, err)
    except BaseException:
        _restore_dep()
        raise


def launch(logical: str, gd: Path, argv: list[str], required_stage: str | None = None) -> None:
    """P23-P0-4/P0-5/P26-P0-3: 信任链可信加载 → allowlist+git 锚核验信任链两级与目标
    （协调篡改 manifest+目标文件无法通过）→ 已核验 helper 校验目标条目 →
    从冻结字节加载目标模块 → 显式传入 gd/argv 调用其 _main_impl（目标不再自推导根目录）。"""
    manifest = json.loads((gd / "gold_manifest.json").read_text(encoding="utf-8"))
    entries = manifest.get("entries", {})
    # P26-P0-3: 信任链两级同样过 allowlist + git 锚（launcher 执行的一切可执行字节均被独立锚绑定）
    for dep_logical in ("p8_freeze_py", "phase9a_manifest_py"):
        dep_entry = entries.get(dep_logical)
        if dep_entry is None:
            sys.exit(f"TRUST_CHAIN_NOT_FROZEN: {dep_logical} (entry missing)")
        _git_anchor_check(dep_logical, dep_entry, REPO)
    pm = _trusted_chain(entries, REPO, "TRUST_CHAIN_NOT_FROZEN")
    pm.verify_frozen(gd / "gold_manifest.json", [logical], required_stage=required_stage)
    entry = entries.get(logical)
    if entry is None:
        sys.exit(f"TRUST_CHAIN_NOT_FROZEN: {logical} (entry missing)")
    _git_anchor_check(logical, entry, REPO)
    mod = _trusted_one(logical, entry, REPO, "TRUST_CHAIN_NOT_FROZEN")
    mod._main_impl(gd, argv)


def bootstrap_main(argv: list[str]) -> None:
    """P24-P0-2: 由外部 bootstrap（固定 -c 命令，已核验本文件字节后 compile+exec）调用的入口：
    解析 <logical> [--gold-dir DIR] [--stage S] [impl args...] → launch()。"""
    if not argv:
        sys.exit("usage: bootstrap <logical_name> [--gold-dir DIR] [--stage STAGE] [impl args...]")
    logical = argv[0]
    gd = PG
    required_stage = None
    rest: list[str] = []
    i = 1
    while i < len(argv):
        if argv[i] == "--gold-dir" and i + 1 < len(argv):
            gd = Path(argv[i + 1])
            i += 2
        elif argv[i] == "--stage" and i + 1 < len(argv):
            required_stage = argv[i + 1]
            i += 2
        else:
            rest.append(argv[i])
            i += 1
    launch(logical, gd, rest, required_stage)


if __name__ == "__main__":
    # P24-P0-2: 直接执行已禁用——launcher 只能由外部 bootstrap（固定命令，无文件可篡改）从已核验字节
    # compile+exec 启动；否则篡改 launcher 顶层代码会在自身 SHA 被检查前执行（自证循环上移）
    sys.exit("DIRECT_EXECUTION_DISABLED: start via the external bootstrap command (plan command conventions)")
```

- [ ] **Step 4: 初始化 gold_manifest 并冻结 builder + launcher**

```python
import sys
from pathlib import Path
sys.path.insert(0, "docs/phase8/marriage-capability")
sys.path.insert(0, "docs/phase9a/retrieval")
import phase9a_manifest as pm
PG = Path("docs/phase9a/gold")
m = PG / "gold_manifest.json"
pm.set_stage(m, "config_frozen")
pm.freeze(m, {
    "upstream_manifest_v4": (Path("docs/phase9a/retrieval") / "manifest_v4.json", "json_canonical"),
    "upstream_inputs_sha": (PG / "upstream_inputs_sha.json", "json_canonical"),
    "build_gold_config_py": (PG / "build_gold_config.py", "git_canonical_lf"),
    # P15-P0-4/P16-P0-2: manifest helper 本体在 config 阶段冻结（策略 raw_bytes：消费方在导入前用 hashlib 独立核验字节，消除自证循环）；
    # 首冻结是 config 阶段人工监督下的 bootstrap，此后运行期全部独立核验
    "phase9a_manifest_py": (Path("docs/phase9a/retrieval") / "phase9a_manifest.py", "raw_bytes"),
    # P18-P0-1: 信任链依赖 p8_freeze.py（phase9a_manifest 顶部 import 它）同样冻结；加载 helper 前先独立核验并执行它
    "p8_freeze_py": (Path("docs/phase8/marriage-capability") / "p8_freeze.py", "raw_bytes"),
    # P23-P0-4/P25-P0-2: 独立可信 launcher 同样冻结（全部 CLI 生产入口的唯一信任门面；
    # 策略 git_canonical_lf：bootstrap 的 git HEAD 独立锚与条目/磁盘三方同口径比对）
    "gold_launch_py": (PG / "gold_launch.py", "git_canonical_lf"),
})
print("gold_manifest initialized at config_frozen; builder + manifest helper + launcher frozen")
```

**P27-P0-1 时序（git 锚前提）：** builder/launcher 必须先提交（代码+manifest 进 HEAD，锚生效），再经 bootstrap 运行 builder（直接执行已禁用）：
```powershell
git add -- docs/phase9a/gold/build_gold_config.py docs/phase9a/gold/gold_launch.py docs/phase9a/gold/gold_manifest.json
git diff --cached --name-only
git commit -m "feat(phase9a-gold): manifest initialized; builder + helper + launcher frozen (git anchor prerequisite)"
```

Run（P26-P0-2/P27-P0-1：单一自包含 invocation，经 bootstrap → launcher → 冻结字节 builder）：
```powershell
$BOOTSTRAP = @'
import hashlib,json,subprocess,sys,types
from pathlib import Path
t=subprocess.run(['git','rev-parse','--show-toplevel'],capture_output=True,text=True)
if t.returncode!=0 or not t.stdout.strip():
    raise SystemExit('BOOTSTRAP_REPO_ROOT_UNRESOLVED')
R=Path(t.stdout.strip()).resolve()
argv=sys.argv[1:]
gi=(argv.index('--gold-dir') if '--gold-dir' in argv else None)
gd=(Path(argv[gi+1]) if gi is not None else R/'docs/phase9a/gold')
m=json.loads((gd/'gold_manifest.json').read_bytes())
e=m['entries']['gold_launch_py']
if e['strategy']!='git_canonical_lf':
    raise SystemExit('BOOTSTRAP_LAUNCHER_STRATEGY_UNEXPECTED')
p=Path(e['path'])
p=(p.resolve() if p.is_absolute() else (R/p).resolve())
b=p.read_bytes()
d=hashlib.sha256(b.replace(b'\r\n',b'\n')).hexdigest()
g=subprocess.run(['git','-C',str(R),'show','HEAD:docs/phase9a/gold/gold_launch.py'],capture_output=True)
if g.returncode!=0 or not g.stdout:
    raise SystemExit('BOOTSTRAP_GIT_ANCHOR_UNAVAILABLE')
a=hashlib.sha256(g.stdout.replace(b'\r\n',b'\n')).hexdigest()
if d!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_GIT_DRIFT')
if e['sha256']!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_SHA_MISMATCH')
mod=types.ModuleType('gold_launch')
mod.__file__=str(p)
sys.modules['gold_launch']=mod
exec(compile(b,str(p),'exec'),mod.__dict__)
mod.bootstrap_main(argv)
'@
$out = & .venv/Scripts/python.exe -c $BOOTSTRAP build_gold_config_py 2>&1
if ($LASTEXITCODE -ne 0 -or "$out" -notmatch 'gold config draft written: 112 items') { throw "bootstrap run failed: $out" }
```
Expected: 无 throw（即 `gold config draft written: 112 items`）。

- [ ] **Step 5: 测试转绿 + Commit（config 草稿产物；builder/launcher/manifest 已在前置 commit）**

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldConfigBuilder -q`
Expected: PASS。
```powershell
git add -- docs/phase9a/gold/gold_item_definitions.json docs/phase9a/gold/gold_search_plans.json docs/phase9a/gold/gold_b_verification_plans.json docs/phase9a/gold/gold_hn_qc_config.json docs/phase9a/gold/gold_guard_config.json docs/phase9a/gold/gold_roles.json tests/test_phase9a_gold.py
git diff --cached --name-only
git commit -m "feat(phase9a-gold): draft configs generated via bootstrap-anchored builder (112 items)"
```

---

## Task 1b: config validator 校验草稿 + 冻结 validator

**Files:**
- Create: `docs/phase9a/gold/validate_gold_config.py`
- Test: `tests/test_phase9a_gold.py`

**失败状态：**
- `SCHEMA_VERSION_MISMATCH`
- `ITEM_COUNT_NOT_112`
- `ITEMS_NOT_SORTED`
- `DUPLICATE_ITEM_ID`
- `MISSING_FIELDS`
- `UPSTREAM_SHA_MISSING`
- `POSITIVE_STEP_MISSING`
- `HN_STEP_MISSING`
- `PLAN_ITEM_NOT_IN_DEFINITIONS`

**生产入口（P23-P0-4：经独立冻结的可信 launcher）：** `python docs/phase9a/gold/gold_launch.py validate_gold_config_py --stage config_frozen`

- [ ] **Step 1: 写失败测试（独立测试向量）**

```python
class TestGoldConfigValidator:
    def test_validator_frozen_before_use(self):
        m = _load_json(PG / "gold_manifest.json")
        assert "validate_gold_config_py" in m["entries"]

    def test_validator_rejects_bad_item_definitions(self, tmp_path):
        validator = _load_module("validate_gold_config", "docs/phase9a/gold/validate_gold_config.py")
        bad_defs = tmp_path / "gold_item_definitions.json"
        bad_defs.write_text(json.dumps({"schema_version": "1.0", "items": [{"item_id": "x"}]}), encoding="utf-8")
        proc = subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, 'docs/phase9a/gold'); from pathlib import Path; from validate_gold_config import validate_item_definitions; validate_item_definitions(Path(r'{bad_defs}'))"], capture_output=True, text=True, cwd=REPO)
        assert proc.returncode != 0
        assert "MISSING_FIELDS" in proc.stderr or "ITEM_COUNT" in proc.stderr  # sys.exit 消息在 stderr

    def test_validator_accepts_valid_draft(self, tmp_path):
        validator = _load_module("validate_gold_config", "docs/phase9a/gold/validate_gold_config.py")
        defs = json.loads((PG / "gold_item_definitions.json").read_text(encoding="utf-8"))
        plans = json.loads((PG / "gold_search_plans.json").read_text(encoding="utf-8"))
        validator.validate_item_definitions(PG / "gold_item_definitions.json")
        validator.validate_search_plans(PG / "gold_search_plans.json", {i["item_id"] for i in defs["items"]})

    def test_validator_recomputes_upstream_sha(self):
        validator = _load_module("validate_gold_config", "docs/phase9a/gold/validate_gold_config.py")
        # P0-1: 验证 P8 路径存在且 validate_upstream_sha 不因 NameError 失败
        validator.validate_upstream_sha(PG / "upstream_inputs_sha.json")
```

- [ ] **Step 2: 运行确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldConfigValidator -q`
Expected: FAIL。

- [ ] **Step 3: 实现 validate_gold_config.py**

```python
"""Phase 9A-Gold：config 草稿校验器（schema + 112 项覆盖 + 上游 SHA 一致性 + 搜索计划完整性）。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent.parent
P9 = REPO / "docs" / "phase9a" / "retrieval"
PG = REPO / "docs" / "phase9a" / "gold"
P8 = REPO / "docs" / "phase8" / "marriage-capability"


def validate_item_definitions(path: Path) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != "1.0":
        sys.exit("SCHEMA_VERSION_MISMATCH")
    items = data.get("items", [])
    if len(items) != 112:
        sys.exit(f"ITEM_COUNT_NOT_112: {len(items)}")
    item_ids = [i["item_id"] for i in items]
    if item_ids != sorted(item_ids):
        sys.exit("ITEMS_NOT_SORTED")
    if len(set(item_ids)) != 112:
        sys.exit("DUPLICATE_ITEM_ID")
    for item in items:
        required = {"item_id", "case_id", "required_term", "query_specs", "item_description", "upstream"}
        if not required <= set(item):
            sys.exit(f"MISSING_FIELDS: item {item.get('item_id')} {required - set(item)}")
        upstream = item["upstream"]
        if not upstream.get("required_knowledge_sha256") or not upstream.get("knowledge_audit_sha256"):
            sys.exit(f"UPSTREAM_SHA_MISSING: item {item['item_id']}")


def validate_search_plans(path: Path, item_ids: set[str]) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != "1.0":
        sys.exit("SCHEMA_VERSION_MISMATCH")
    plans = data.get("plans", [])
    if len(plans) != 112:
        sys.exit(f"ITEM_COUNT_NOT_112: plans {len(plans)}")
    seen = set()
    for plan in plans:
        if plan["item_id"] not in item_ids:
            sys.exit(f"PLAN_ITEM_NOT_IN_DEFINITIONS: {plan['item_id']}")
        if plan["item_id"] in seen:
            sys.exit(f"DUPLICATE_PLAN_ITEM_ID: {plan['item_id']}")
        seen.add(plan["item_id"])
        steps = plan.get("steps", [])
        step_ids = [s["step_id"] for s in steps]
        if len(step_ids) != len(set(step_ids)):
            sys.exit(f"DUPLICATE_STEP_ID: {plan['item_id']}")
        if not any(s["step_type"] == "positive_search" for s in steps):
            sys.exit(f"POSITIVE_STEP_MISSING: {plan['item_id']}")
        if not any(s["step_type"] == "hard_negative_search" for s in steps):
            sys.exit(f"HN_STEP_MISSING: {plan['item_id']}")


def validate_roles(path: Path) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != "1.0":
        sys.exit("SCHEMA_VERSION_MISMATCH")
    a, b = data.get("curator_A"), data.get("curator_B")
    if not a or not b or a == b:
        sys.exit("BLOCKED_ROLE_ASSIGNMENT")
    c = data.get("curator_C")
    if c and c in {a, b}:
        sys.exit("BLOCKED_ROLE_ASSIGNMENT")


def validate_bv_plans(path: Path, item_ids: set[str]) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != "1.0":
        sys.exit("SCHEMA_VERSION_MISMATCH")
    plans = data.get("plans", [])
    if len(plans) != 112:
        sys.exit(f"ITEM_COUNT_NOT_112: bv plans {len(plans)}")
    seen = set()
    for plan in plans:
        if plan["item_id"] not in item_ids:
            sys.exit(f"PLAN_ITEM_NOT_IN_DEFINITIONS: {plan['item_id']}")
        if plan["item_id"] in seen:
            sys.exit(f"DUPLICATE_PLAN_ITEM_ID: {plan['item_id']}")
        seen.add(plan["item_id"])
        steps = plan.get("steps", [])
        if not steps or not all(s["step_type"] == "b_verification" for s in steps):
            sys.exit(f"BV_STEP_TYPE_MISSING: {plan['item_id']}")
        if len(steps) != 1:
            sys.exit(f"BV_STEP_COUNT_NOT_ONE: {plan['item_id']}")


def validate_b_verification_step_coverage(path: Path, item_ids: set[str]) -> None:
    """每个 item 在 gold_b_verification_plans.json 中恰好有一条 b_verification 步骤。"""
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != "1.0":
        sys.exit("SCHEMA_VERSION_MISMATCH")
    plans = data.get("plans", [])
    if len(plans) != 112:
        sys.exit(f"ITEM_COUNT_NOT_112: bv plans {len(plans)}")
    seen = set()
    for plan in plans:
        if plan["item_id"] not in item_ids:
            sys.exit(f"PLAN_ITEM_NOT_IN_DEFINITIONS: {plan['item_id']}")
        if plan["item_id"] in seen:
            sys.exit(f"DUPLICATE_PLAN_ITEM_ID: {plan['item_id']}")
        seen.add(plan["item_id"])
        steps = plan.get("steps", [])
        if len(steps) != 1 or steps[0].get("step_type") != "b_verification":
            sys.exit(f"B_VERIFICATION_STEP_COVERAGE_MISSING: {plan['item_id']}")


def validate_hn_qc_config(path: Path) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != "1.0":
        sys.exit("SCHEMA_VERSION_MISMATCH")
    required = {"seed", "ratio", "stratify_by", "sample_count_formula", "per_item_min_formula", "remainder_allocation", "overflow_return", "rng"}
    if not required <= set(data):
        sys.exit(f"HN_QC_CONFIG_MISSING: {required - set(data)}")
    if data["stratify_by"] != "item_id" or not 0 < data["ratio"] <= 1:
        sys.exit("HN_QC_CONFIG_INVALID")


def validate_guard_config(path: Path) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema_version") != "1.0":
        sys.exit("SCHEMA_VERSION_MISMATCH")
    if not data.get("protected_paths"):
        sys.exit("GUARD_CONFIG_NO_PROTECTED_PATHS")


def validate_upstream_sha(path: Path) -> None:
    """上游 SHA 重算校验（不信存储值，直接重算比对）。
    P23-P0-1: phase8_freeze_manifest 的 entries 是 list——按 path 建索引；
    required_knowledge/knowledge_audit 按条目自身 strategy 重算磁盘字节，同时比对记录值与重算值。"""
    import hashlib
    data = json.loads(path.read_text(encoding="utf-8"))
    p8m = json.loads((P8 / "phase8_freeze_manifest.json").read_text(encoding="utf-8"))
    p8_by_path = {e["path"]: e for e in p8m["entries"]}

    def _digest(rel: str) -> tuple[dict, str]:
        e = p8_by_path.get(rel)
        if e is None:
            sys.exit(f"P8_MANIFEST_ENTRY_MISSING: {rel}")
        raw = (REPO / rel).read_bytes()
        s = e["strategy"]
        if s == "raw_bytes":
            return e, hashlib.sha256(raw).hexdigest()
        if s == "git_canonical_lf":
            return e, hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
        if s == "json_canonical":
            obj = json.loads(raw.decode("utf-8"))
            return e, hashlib.sha256((json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")).hexdigest()
        if s == "jsonl_canonical":
            lines = [l for l in raw.decode("utf-8").splitlines() if l.strip()]
            payload = "".join(json.dumps(json.loads(l), sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n" for l in lines)
            return e, hashlib.sha256(payload.encode("utf-8")).hexdigest()
        sys.exit(f"P8_UNKNOWN_STRATEGY: {s}")

    base = "docs/phase8/marriage-capability/"
    e, d = _digest(base + "required_knowledge.jsonl")
    if data["required_knowledge_sha256"] != e["sha256"] or d != e["sha256"]:
        sys.exit("UPSTREAM_SHA_DRIFT: required_knowledge")
    e, d = _digest(base + "knowledge_audit.jsonl")
    if data["knowledge_audit_sha256"] != e["sha256"] or d != e["sha256"]:
        sys.exit("UPSTREAM_SHA_DRIFT: knowledge_audit")
    e, d = _digest(base + "kb_snapshot.db")
    if data["kb_snapshot_sha256"] != d or d != e["sha256"]:
        sys.exit("UPSTREAM_SHA_DRIFT: kb_snapshot")
    # P21-P0-2: classic freeze 重算比较（raw-byte 口径，与本字段记录一致）+ p8 条目（json_canonical）交叉确认
    if data["classic_texts_freeze_sha256"] != hashlib.sha256((P8 / "classic_texts_freeze.json").read_bytes()).hexdigest():
        sys.exit("UPSTREAM_SHA_DRIFT: classic_texts_freeze")
    e, d = _digest(base + "classic_texts_freeze.json")
    if d != e["sha256"]:
        sys.exit("UPSTREAM_SHA_DRIFT: classic_texts_freeze (p8 canonical cross-check)")


def _main_impl(gd: Path, argv: list[str]) -> None:
    """P22-P0-3/P23-P0-5: 业务实现——由独立 launcher（gold_launch.py）从已验证字节模块调用；
    gd 显式传入（不再使用模块全局 PG，镜像/自定义根目录闭合）。
    validator 在 config 冻结前运行（校验草稿），只校验自身已冻结；config 条目在 Task 2 才入 manifest。"""
    validate_upstream_sha(gd / "upstream_inputs_sha.json")
    validate_item_definitions(gd / "gold_item_definitions.json")
    defs = json.loads((gd / "gold_item_definitions.json").read_text(encoding="utf-8"))
    item_ids = {i["item_id"] for i in defs["items"]}
    validate_search_plans(gd / "gold_search_plans.json", item_ids)
    validate_bv_plans(gd / "gold_b_verification_plans.json", item_ids)
    validate_b_verification_step_coverage(gd / "gold_b_verification_plans.json", item_ids)
    validate_hn_qc_config(gd / "gold_hn_qc_config.json")
    validate_guard_config(gd / "gold_guard_config.json")
    if not _is_placeholder_roles(gd / "gold_roles.json"):
        validate_roles(gd / "gold_roles.json")
    print("gold config validation passed")


def _is_placeholder_roles(path: Path) -> bool:
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("curator_A") == "PLACEHOLDER_HUMAN_A" or data.get("curator_B") == "PLACEHOLDER_HUMAN_B"


if __name__ == "__main__":
    # P23-P0-4: 直接执行已禁用——生产入口统一走独立冻结的 gold_launch.py（可信 launcher）：
    # python docs/phase9a/gold/gold_launch.py validate_gold_config_py --stage config_frozen
    sys.exit("DIRECT_EXECUTION_DISABLED: use gold_launch.py validate_gold_config_py --stage config_frozen")
```

- [ ] **Step 4: 冻结 validator → 运行校验 → 测试转绿 → Commit**

```python
import sys
from pathlib import Path
sys.path.insert(0, "docs/phase8/marriage-capability")
sys.path.insert(0, "docs/phase9a/retrieval")
import phase9a_manifest as pm
PG = Path("docs/phase9a/gold")
pm.freeze(PG / "gold_manifest.json", {"validate_gold_config_py": (PG / "validate_gold_config.py", "git_canonical_lf")})
print("validator frozen")
```

**P26-P0-3 时序（git 锚前提）：** bootstrap 的目标 git HEAD 锚要求可执行字节已提交——先提交代码与冻结 manifest，再运行 bootstrap 校验（否则 TARGET_GIT_ANCHOR_UNAVAILABLE）：
```powershell
git add -- docs/phase9a/gold/validate_gold_config.py docs/phase9a/gold/gold_manifest.json tests/test_phase9a_gold.py
git diff --cached --name-only
git commit -m "feat(phase9a-gold): config validator frozen (git anchor prerequisite for bootstrap runs)"
```

Run（P26-P0-2：单一自包含 invocation——赋值+执行+输出断言同块，失败即 throw）：
```powershell
$BOOTSTRAP = @'
import hashlib,json,subprocess,sys,types
from pathlib import Path
t=subprocess.run(['git','rev-parse','--show-toplevel'],capture_output=True,text=True)
if t.returncode!=0 or not t.stdout.strip():
    raise SystemExit('BOOTSTRAP_REPO_ROOT_UNRESOLVED')
R=Path(t.stdout.strip()).resolve()
argv=sys.argv[1:]
gi=(argv.index('--gold-dir') if '--gold-dir' in argv else None)
gd=(Path(argv[gi+1]) if gi is not None else R/'docs/phase9a/gold')
m=json.loads((gd/'gold_manifest.json').read_bytes())
e=m['entries']['gold_launch_py']
if e['strategy']!='git_canonical_lf':
    raise SystemExit('BOOTSTRAP_LAUNCHER_STRATEGY_UNEXPECTED')
p=Path(e['path'])
p=(p.resolve() if p.is_absolute() else (R/p).resolve())
b=p.read_bytes()
d=hashlib.sha256(b.replace(b'\r\n',b'\n')).hexdigest()
g=subprocess.run(['git','-C',str(R),'show','HEAD:docs/phase9a/gold/gold_launch.py'],capture_output=True)
if g.returncode!=0 or not g.stdout:
    raise SystemExit('BOOTSTRAP_GIT_ANCHOR_UNAVAILABLE')
a=hashlib.sha256(g.stdout.replace(b'\r\n',b'\n')).hexdigest()
if d!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_GIT_DRIFT')
if e['sha256']!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_SHA_MISMATCH')
mod=types.ModuleType('gold_launch')
mod.__file__=str(p)
sys.modules['gold_launch']=mod
exec(compile(b,str(p),'exec'),mod.__dict__)
mod.bootstrap_main(argv)
'@
$out = & .venv/Scripts/python.exe -c $BOOTSTRAP validate_gold_config_py --stage config_frozen 2>&1
if ($LASTEXITCODE -ne 0 -or "$out" -notmatch 'gold config validation passed') { throw "bootstrap run failed: $out" }
```
Expected: 无 throw（即 `gold config validation passed`）。

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldConfigValidator -q`
Expected: PASS。

**P27-中优1（不再二次 commit）：** 上方前置 commit 已暂存 validator + 冻结 manifest + 测试文件；bootstrap 校验与 pytest 均为只读验证，不产生任何新文件——此处不再执行第二次 `git add/commit`（否则 `git commit` 因 “nothing to commit” 失败）。校验输出 `gold config validation passed` 且 pytest 全绿即 Task 1b 完成，直接进入 ⏸ 人工暂停点。

**⏸ 暂停点（人工）：** 人工填写 `gold_roles.json`（A/B 互不相同人类身份；C 可选但须在采集前冻结）+ 审核 `gold_search_plans.json`（112 项搜索计划完整性与合理性）。**未完成前不得执行 Task 2 的最终 config 冻结**。

---

## Task 1c: 人工修改后 validator 重校验（validator 不再修改，无迁移链问题）

**Files:**
- Modify: `docs/phase9a/gold/gold_roles.json`（人工填写身份）
- Modify: `docs/phase9a/gold/gold_search_plans.json`（人工审核后可补充）
- Test: `tests/test_phase9a_gold.py`

**生产入口：** 人工修改后再次运行 `validate_gold_config.py`（此时 roles 非占位符 → 自动执行 validate_roles 分支）

- [ ] **Step 1: 确认 Task 1b 已含 roles 校验测试**

Task 1b 测试已覆盖：

```python
class TestGoldConfigValidatorAfterHumanEdit:
    def test_roles_real_identities(self):
        roles = _load_json(PG / "gold_roles.json")
        assert roles["curator_A"] != "PLACEHOLDER_HUMAN_A"
        assert roles["curator_B"] != "PLACEHOLDER_HUMAN_B"
        assert roles["curator_A"] != roles["curator_B"]
        if roles.get("curator_C"):
            assert roles["curator_C"] not in {roles["curator_A"], roles["curator_B"]}

    def test_revalidator_catches_role_collision(self, tmp_path):
        validator = _load_module("validate_gold_config", "docs/phase9a/gold/validate_gold_config.py")
        bad_roles = tmp_path / "gold_roles.json"
        bad_roles.write_text(json.dumps({"schema_version": "1.0", "curator_A": "same", "curator_B": "same", "curator_C": None}), encoding="utf-8")
        try:
            validator.validate_roles(bad_roles)
            raised = False
        except SystemExit:
            raised = True
        assert raised
```

- [ ] **Step 2: 人工修改 roles/search plans → 运行重校验 → Commit**

Run（P26-P0-2：单一自包含 invocation，here-string 全文与 Task 1b Step 4 逐字相同）：
```powershell
$BOOTSTRAP = @'
import hashlib,json,subprocess,sys,types
from pathlib import Path
t=subprocess.run(['git','rev-parse','--show-toplevel'],capture_output=True,text=True)
if t.returncode!=0 or not t.stdout.strip():
    raise SystemExit('BOOTSTRAP_REPO_ROOT_UNRESOLVED')
R=Path(t.stdout.strip()).resolve()
argv=sys.argv[1:]
gi=(argv.index('--gold-dir') if '--gold-dir' in argv else None)
gd=(Path(argv[gi+1]) if gi is not None else R/'docs/phase9a/gold')
m=json.loads((gd/'gold_manifest.json').read_bytes())
e=m['entries']['gold_launch_py']
if e['strategy']!='git_canonical_lf':
    raise SystemExit('BOOTSTRAP_LAUNCHER_STRATEGY_UNEXPECTED')
p=Path(e['path'])
p=(p.resolve() if p.is_absolute() else (R/p).resolve())
b=p.read_bytes()
d=hashlib.sha256(b.replace(b'\r\n',b'\n')).hexdigest()
g=subprocess.run(['git','-C',str(R),'show','HEAD:docs/phase9a/gold/gold_launch.py'],capture_output=True)
if g.returncode!=0 or not g.stdout:
    raise SystemExit('BOOTSTRAP_GIT_ANCHOR_UNAVAILABLE')
a=hashlib.sha256(g.stdout.replace(b'\r\n',b'\n')).hexdigest()
if d!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_GIT_DRIFT')
if e['sha256']!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_SHA_MISMATCH')
mod=types.ModuleType('gold_launch')
mod.__file__=str(p)
sys.modules['gold_launch']=mod
exec(compile(b,str(p),'exec'),mod.__dict__)
mod.bootstrap_main(argv)
'@
$out = & .venv/Scripts/python.exe -c $BOOTSTRAP validate_gold_config_py --stage config_frozen 2>&1
if ($LASTEXITCODE -ne 0 -or "$out" -notmatch 'gold config validation passed') { throw "bootstrap run failed: $out" }
```
Expected: 无 throw（含 roles 校验分支）。

```powershell
git add -- docs/phase9a/gold/gold_roles.json docs/phase9a/gold/gold_search_plans.json
git diff --cached --name-only
git commit -m "feat(phase9a-gold): human-edited config re-validated (roles + search plans)"
```

---

## Task 2: 原子冻结最终 config（config_frozen 完成）

**Files:**
- Modify: `docs/phase9a/gold/gold_manifest.json`（追加冻结全部最终 config 条目）
- Test: `tests/test_phase9a_gold.py`

**冻结集合（spec v1.7 §8）：**
- `gold_item_definitions`
- `gold_roles`
- `gold_search_plans`
- `gold_b_verification_plans`
- `gold_hn_qc_config`
- `gold_guard_config`

**生产入口：** 一段 inline Python 脚本（如下）

- [ ] **Step 1: 写失败测试**

```python
class TestGoldConfigFinal:
    def test_all_config_frozen(self):
        m = _load_json(PG / "gold_manifest.json")
        for name in ("gold_item_definitions", "gold_roles", "gold_search_plans", "gold_b_verification_plans", "gold_hn_qc_config", "gold_guard_config", "retriever_py", "p8_corpus_db"):
            assert name in m["entries"], f"{name} not frozen"
        assert m["stage"] == "config_frozen"

    def test_config_frozen_no_tool_entries_yet(self):
        m = _load_json(PG / "gold_manifest.json")
        assert "gold_read_access_py" not in m["entries"]
```

- [ ] **Step 2: 运行确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldConfigFinal -q`
Expected: FAIL（部分 config 未 freeze）。

- [ ] **Step 3: 原子冻结全部最终 config 条目**

```python
import sys
from pathlib import Path
sys.path.insert(0, "docs/phase8/marriage-capability")
sys.path.insert(0, "docs/phase9a/retrieval")
import phase9a_manifest as pm
PG = Path("docs/phase9a/gold")
pm.freeze(PG / "gold_manifest.json", {
    "gold_item_definitions": (PG / "gold_item_definitions.json", "json_canonical"),
    "gold_roles": (PG / "gold_roles.json", "json_canonical"),
    "gold_search_plans": (PG / "gold_search_plans.json", "json_canonical"),
    "gold_b_verification_plans": (PG / "gold_b_verification_plans.json", "json_canonical"),
    "gold_hn_qc_config": (PG / "gold_hn_qc_config.json", "json_canonical"),
    "gold_guard_config": (PG / "gold_guard_config.json", "json_canonical"),
})
# P0-2: 上游工具与语料条目必须显式冻结，供 finalize 动态输入预检使用
pm.freeze(PG / "gold_manifest.json", {
    "retriever_py": (Path("docs/phase9a/retrieval/retriever.py"), "git_canonical_lf"),
    "p8_corpus_db": (Path("docs/phase8/marriage-capability/kb_snapshot.db"), "raw_bytes"),
})
print("all final config frozen")
```

- [ ] **Step 4: 测试转绿 + Commit**

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldConfigFinal -q`
Expected: PASS。
```powershell
git add -- docs/phase9a/gold/gold_manifest.json tests/test_phase9a_gold.py
git diff --cached --name-only
git commit -m "feat(phase9a-gold): final config atomically frozen (config_frozen complete)"
```

---

## Task 3: read-access wrapper（gold_read_access.py）

**Files:**
- Create: `docs/phase9a/gold/gold_read_access.py`
- Test: `tests/test_phase9a_gold.py`

**输入 schema：**
- `canonical_key: str`（如 `kb:gejue:hy_002`）
- `role: str` ∈ {"curator_A", "publisher"}（P20-P0-3：curator_B = packet-only，不得直接读原始语料；publisher 仅供机械发布器使用，必须写独立日志，不得写入 A 的 attestation 日志）
- `log_path: Path`（access log 路径）

**输出 schema（追加 JSONL 行）：**
```json
{"ts": "2026-08-15T10:00:00", "role": "curator_A", "canonical_key": "kb:gejue:hy_002", "source_dir": "docs/phase8/marriage-capability"}
```

**失败状态：**
- `NOT_STAGE_READY`：manifest stage 不在 {config_frozen, code_frozen}（Task 3–8 开发期 stage=config_frozen；Task 9 统一推进 code_frozen 后生产运行）
- `CANONICAL_KEY_NOT_FOUND`：无法在冻结语料解析或正文为空
- `ROLE_NOT_ALLOWED`：role 不是 A/publisher 之一（P20-P0-3：curator_B = packet-only，禁止直接读原始语料）
- `CORPUS_DB_DRIFT` / `CLASSIC_FREEZE_DRIFT` / `CLASSIC_BLOB_IDENTITY_MISMATCH` / `CORPUS_INPUT_NOT_FROZEN`（P21-P0-2：语料依赖首次使用前完整校验，漂移即拒绝且不留输出）
- `TRUST_CHAIN_NOT_FROZEN`（P19/P20：信任链或业务模块条目缺失/漂移/加载失败）

**纯函数算法：**
1. 阶段门（P19/P20）：读 manifest，stage ∈ {config_frozen, code_frozen}；两级可信加载（p8_freeze → helper，已核验字节）后由 helper 校验自身条目
2. 可信加载已核验字节的 `retriever`（P20-P0-2，不再普通 import）；`retriever.doc_text(canonical_key)` → {"text", "category", "fields"}；行不存在/正文为空 → fail-closed
3. 追加 JSONL 行到 log_path
4. 返回 text

**生产入口：** `gold_read_access.py read --key KEY --role ROLE --log LOG_PATH`

- [ ] **Step 1: 写失败测试**

```python
# P20-中优2/P21-中优1: 九个生产入口的可信加载器参数化矩阵——每个入口都真实执行（暴露漏导入等运行时缺陷，
# 证明 compile() 门不足）：冷启动、换字节窗口、同名缓存投毒、二级失败事务恢复；
# 业务链绑定另由集成测试证明（read_corpus 冷启动、镜像 E2E、正式 CLI subprocess）
TRUSTED_ENTRY_POINTS = [
    ("gold_launch", "docs/phase9a/gold/gold_launch.py"),
    ("gold_read_access", "docs/phase9a/gold/gold_read_access.py"),
    ("gold_search_exec", "docs/phase9a/gold/gold_search_exec.py"),
    ("gold_blind_packet_builder", "docs/phase9a/gold/gold_blind_packet_builder.py"),
    ("gold_unblind_mapper", "docs/phase9a/gold/gold_unblind_mapper.py"),
    ("b_workspace_publisher", "docs/phase9a/gold/b_workspace_publisher.py"),
    ("finalize_gold", "docs/phase9a/gold/finalize_gold.py"),
    ("gold_validate", "docs/phase9a/gold/gold_validate.py"),
    ("reconcile_gold", "docs/phase9a/gold/reconcile_gold.py"),
]


def _real_chain_entries():
    helper = P9 / "phase9a_manifest.py"
    dep = P8 / "p8_freeze.py"
    return {
        "p8_freeze_py": {"path": str(dep), "strategy": "raw_bytes", "sha256": hashlib.sha256(dep.read_bytes()).hexdigest()},
        "phase9a_manifest_py": {"path": str(helper), "strategy": "raw_bytes", "sha256": hashlib.sha256(helper.read_bytes()).hexdigest()},
    }


@pytest.mark.parametrize("mod_name,mod_path", TRUSTED_ENTRY_POINTS)
def test_loader_cold_start(mod_name, mod_path, monkeypatch):
    # 无 P8/P9 sys.path、无预置缓存 → 信任链自足加载并绑定真实两级（同时暴露漏导入 NameError）
    mod = _load_module(mod_name, mod_path)
    monkeypatch.delitem(sys.modules, "phase9a_manifest", raising=False)
    monkeypatch.delitem(sys.modules, "p8_freeze", raising=False)
    monkeypatch.setattr(sys, "path", [p for p in sys.path if "marriage-capability" not in p and "phase9a" not in p])
    pm = mod._trusted_chain(_real_chain_entries(), REPO, "TEST")
    assert Path(pm.__file__).resolve() == (P9 / "phase9a_manifest.py").resolve()
    assert Path(sys.modules["p8_freeze"].__file__).resolve() == (P8 / "p8_freeze.py").resolve()


@pytest.mark.parametrize("mod_name,mod_path", TRUSTED_ENTRY_POINTS)
def test_loader_byte_swap_window(mod_name, mod_path, tmp_path, monkeypatch):
    # 首次读取后立即换盘 → 执行的必须是核验字节（TOCTOU 闭合；换字节窗口在加载器层封死，
    # 业务模块经同一 _trusted_one 加载，窗口同样不存在）
    mod = _load_module(mod_name, mod_path)
    probe = tmp_path / "trust_probe.py"
    probe.write_text("MARKER = 'GOOD'\n", encoding="utf-8")
    target = probe.resolve()
    entry = {"path": str(probe), "strategy": "raw_bytes", "sha256": hashlib.sha256(probe.read_bytes()).hexdigest()}
    real_read = Path.read_bytes
    state = {"swapped": False}

    def racing_read(self):
        data = real_read(self)
        if Path(self).resolve() == target and not state["swapped"]:
            state["swapped"] = True
            probe.write_text("MARKER = 'EVIL'\n", encoding="utf-8")
        return data

    monkeypatch.setattr(Path, "read_bytes", racing_read)
    loaded = mod._trusted_one("trust_probe_py", entry, tmp_path, "TEST")
    assert state["swapped"] and loaded.MARKER == "GOOD"


@pytest.mark.parametrize("mod_name,mod_path", TRUSTED_ENTRY_POINTS)
def test_loader_cache_poison_ignored(mod_name, mod_path, tmp_path, monkeypatch):
    # 同路径假缓存（属性被替换）→ 不被复用，重新执行核验字节
    import types
    mod = _load_module(mod_name, mod_path)
    probe = tmp_path / "trust_probe.py"
    probe.write_text("MARKER = 'GOOD'\n", encoding="utf-8")
    entry = {"path": str(probe), "strategy": "raw_bytes", "sha256": hashlib.sha256(probe.read_bytes()).hexdigest()}
    fake = types.ModuleType("trust_probe")
    fake.__file__ = str(probe.resolve())
    fake.MARKER = "POISON"
    monkeypatch.setitem(sys.modules, "trust_probe", fake)
    loaded = mod._trusted_one("trust_probe_py", entry, tmp_path, "TEST")
    assert loaded.MARKER == "GOOD"


@pytest.mark.parametrize("mod_name,mod_path", TRUSTED_ENTRY_POINTS)
def test_loader_chain_transaction_restore(mod_name, mod_path, tmp_path, monkeypatch):
    # 第二级失败 → 第一级缓存也恢复（两级事务）
    import types
    mod = _load_module(mod_name, mod_path)
    dep = tmp_path / "p8_freeze.py"
    dep.write_text("DEP = 'loaded'\n", encoding="utf-8")
    helper = tmp_path / "phase9a_manifest.py"
    helper.write_text("raise RuntimeError('boom')\n", encoding="utf-8")
    entries = {
        "p8_freeze_py": {"path": str(dep), "strategy": "raw_bytes", "sha256": hashlib.sha256(dep.read_bytes()).hexdigest()},
        "phase9a_manifest_py": {"path": str(helper), "strategy": "raw_bytes", "sha256": hashlib.sha256(helper.read_bytes()).hexdigest()},
    }
    sentinel = types.ModuleType("p8_freeze")
    sentinel.MARK = "original"
    monkeypatch.setitem(sys.modules, "p8_freeze", sentinel)
    with pytest.raises(RuntimeError, match="boom"):
        mod._trusted_chain(entries, tmp_path, "TEST")
    assert sys.modules["p8_freeze"] is sentinel


def test_business_module_poison_ignored(tmp_path, monkeypatch):
    # P20-P0-2: retriever/builder/reconcile 的同名假缓存不被使用——可信加载执行冻结条目的已核验字节
    import types
    ra = _load_module("gold_read_access", "docs/phase9a/gold/gold_read_access.py")
    fake_ret = types.ModuleType("retriever")
    fake_ret.doc_text = lambda key: {"text": "POISON"}
    monkeypatch.setitem(sys.modules, "retriever", fake_ret)
    text = ra.read_corpus("kb:gejue:hy_002", role="curator_A", log_path=tmp_path / "a.jsonl")
    assert text != "POISON" and text  # 端到端：执行的是冻结 retriever，非投毒缓存

    bpub = _load_module("b_workspace_publisher", "docs/phase9a/gold/b_workspace_publisher.py")
    fake_b = types.ModuleType("gold_blind_packet_builder")
    fake_b.POISON = True
    monkeypatch.setitem(sys.modules, "gold_blind_packet_builder", fake_b)
    bmod = bpub._trusted_business("gold_blind_packet_builder_py")
    assert not getattr(bmod, "POISON", False) and hasattr(bmod, "validate_bv_labels")

    fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
    fake_rc = types.ModuleType("reconcile_gold")
    fake_rc.POISON = True
    monkeypatch.setitem(sys.modules, "reconcile_gold", fake_rc)
    rcmod = fin._trusted_business_gd(PG, "reconcile_gold_py")
    assert not getattr(rcmod, "POISON", False) and hasattr(rcmod, "expected_artifact_set")


@pytest.mark.parametrize("script_rel,logical,stage,extra_argv", [
    ("docs/phase9a/gold/reconcile_gold.py", "reconcile_gold_py", "sealed", []),
    ("docs/phase9a/gold/gold_hn_sampler.py", "gold_hn_sampler_py", "sealed", ["--proposals", "x.json", "--output", "y.json"]),
    ("docs/phase9a/gold/validate_gold_config.py", "validate_gold_config_py", "config_frozen", []),
    ("docs/phase9a/gold/finalize_gold.py", "finalize_gold_py", "code_frozen", []),
])
def test_launcher_rejects_tampered_target_before_toplevel_exec(script_rel, logical, stage, extra_argv, tmp_path):
    # P23-P0-4: 篡改目标脚本（顶层植入 marker 写入副作用）→ 独立 launcher 在加载目标前拒绝，
    # 目标顶层代码从不执行（marker 不产生）——同文件 launcher 无法证明这一点（Python 必先执行磁盘顶层）
    import subprocess
    real = (REPO / script_rel).read_bytes()
    script = tmp_path / Path(script_rel).name
    marker = tmp_path / "evil_marker.txt"
    tampered = real + f'\nwith open(r"{marker}", "w", encoding="utf-8") as _mf:\n    _mf.write("EVIL_TOPLEVEL_EXECUTED")\n'.encode("utf-8")
    script.write_bytes(tampered)
    mirror = tmp_path / "gold"
    mirror.mkdir()
    helper = P9 / "phase9a_manifest.py"
    dep = P8 / "p8_freeze.py"
    entries = {
        "p8_freeze_py": {"path": str(dep), "strategy": "raw_bytes", "sha256": hashlib.sha256(dep.read_bytes()).hexdigest()},
        "phase9a_manifest_py": {"path": str(helper), "strategy": "raw_bytes", "sha256": hashlib.sha256(helper.read_bytes()).hexdigest()},
        "gold_launch_py": {"path": str(REPO / "docs" / "phase9a" / "gold" / "gold_launch.py"), "strategy": "git_canonical_lf",
                           "sha256": hashlib.sha256((REPO / "docs" / "phase9a" / "gold" / "gold_launch.py").read_bytes().replace(b"\r\n", b"\n")).hexdigest()},
        logical: {"path": str(script), "strategy": "git_canonical_lf", "sha256": hashlib.sha256(real.replace(b"\r\n", b"\n")).hexdigest()},
    }
    (mirror / "gold_manifest.json").write_text(json.dumps({"schema_version": "1.0", "stage": stage, "entries": entries}), encoding="utf-8")
    launcher = REPO / "docs" / "phase9a" / "gold" / "gold_launch.py"
    proc = subprocess.run([sys.executable, "-c", BOOTSTRAP_CMD, logical, "--gold-dir", str(mirror), "--stage", stage] + extra_argv,
                          capture_output=True, text=True, cwd=str(REPO))
    assert proc.returncode != 0
    assert "passed" not in proc.stdout  # 任何业务成功输出前拒绝
    assert "SHA drift" in (proc.stdout + proc.stderr) or "NOT_FROZEN" in (proc.stdout + proc.stderr)
    assert not marker.exists()  # 篡改目标的顶层副作用从未执行（launcher 先核验后加载冻结字节）


def test_launcher_runs_untampered_sampler_mirror(tmp_path):
    # P23-P0-5: 未篡改 sampler 经独立 launcher 在镜像目录成功执行（gd/argv 显式传递闭合；
    # 条目指真实文件，镜像只提供 gd 与业务输入）
    import subprocess
    real_rel = "docs/phase9a/gold/gold_hn_sampler.py"
    real_bytes = (REPO / real_rel).read_bytes()
    mirror = tmp_path / "gold"
    mirror.mkdir()
    helper = P9 / "phase9a_manifest.py"
    dep = P8 / "p8_freeze.py"
    entries = {
        "p8_freeze_py": {"path": str(dep), "strategy": "raw_bytes", "sha256": hashlib.sha256(dep.read_bytes()).hexdigest()},
        "phase9a_manifest_py": {"path": str(helper), "strategy": "raw_bytes", "sha256": hashlib.sha256(helper.read_bytes()).hexdigest()},
        "gold_launch_py": {"path": "docs/phase9a/gold/gold_launch.py", "strategy": "git_canonical_lf",
                           "sha256": hashlib.sha256((REPO / "docs" / "phase9a" / "gold" / "gold_launch.py").read_bytes().replace(b"\r\n", b"\n")).hexdigest()},
        "gold_hn_sampler_py": {"path": real_rel, "strategy": "git_canonical_lf", "sha256": hashlib.sha256(real_bytes.replace(b"\r\n", b"\n")).hexdigest()},
    }
    (mirror / "gold_manifest.json").write_text(json.dumps({"schema_version": "1.0", "stage": "code_frozen", "entries": entries}), encoding="utf-8")
    proposals = tmp_path / "proposals.json"
    proposals.write_text(json.dumps({"schema_version": "1.0", "items": {
        "i1": {"hard_negatives": [{"canonical_key": "a"}, {"canonical_key": "b"}]},
        "i2": {"hard_negatives": [{"canonical_key": "c"}]},
    }}), encoding="utf-8")
    out = tmp_path / "sample.json"
    proc = subprocess.run([sys.executable, "-c", BOOTSTRAP_CMD, "gold_hn_sampler_py",
                           "--gold-dir", str(mirror), "--proposals", str(proposals), "--output", str(out)],
                          capture_output=True, text=True, cwd=str(REPO))
    assert proc.returncode == 0, proc.stderr
    assert json.loads(out.read_text(encoding="utf-8"))["seed"] == 20260814


def test_launcher_runs_untampered_validator_mirror(tmp_path):
    # P23-P0-5: 未篡改 validator 经独立 launcher 在镜像 config 目录成功执行（gd 闭合：业务输入全部来自镜像）
    import subprocess
    real_rel = "docs/phase9a/gold/validate_gold_config.py"
    real_bytes = (REPO / real_rel).read_bytes()
    mirror = tmp_path / "gold"
    mirror.mkdir()
    for name in ("upstream_inputs_sha.json", "gold_item_definitions.json", "gold_search_plans.json",
                 "gold_b_verification_plans.json", "gold_hn_qc_config.json", "gold_guard_config.json", "gold_roles.json"):
        (mirror / name).write_bytes((PG / name).read_bytes())
    helper = P9 / "phase9a_manifest.py"
    dep = P8 / "p8_freeze.py"
    entries = {
        "p8_freeze_py": {"path": str(dep), "strategy": "raw_bytes", "sha256": hashlib.sha256(dep.read_bytes()).hexdigest()},
        "phase9a_manifest_py": {"path": str(helper), "strategy": "raw_bytes", "sha256": hashlib.sha256(helper.read_bytes()).hexdigest()},
        "gold_launch_py": {"path": "docs/phase9a/gold/gold_launch.py", "strategy": "git_canonical_lf",
                           "sha256": hashlib.sha256((REPO / "docs" / "phase9a" / "gold" / "gold_launch.py").read_bytes().replace(b"\r\n", b"\n")).hexdigest()},
        "validate_gold_config_py": {"path": real_rel, "strategy": "git_canonical_lf", "sha256": hashlib.sha256(real_bytes.replace(b"\r\n", b"\n")).hexdigest()},
    }
    (mirror / "gold_manifest.json").write_text(json.dumps({"schema_version": "1.0", "stage": "config_frozen", "entries": entries}), encoding="utf-8")
    proc = subprocess.run([sys.executable, "-c", BOOTSTRAP_CMD, "validate_gold_config_py",
                           "--gold-dir", str(mirror), "--stage", "config_frozen"],
                          capture_output=True, text=True, cwd=str(REPO))
    assert proc.returncode == 0, proc.stderr
    assert "gold config validation passed" in proc.stdout


def test_bootstrap_rejects_tampered_launcher_toplevel(tmp_path):
    # P24-P0-2: 篡改 launcher 顶层（植入 marker 写入副作用）→ 外部 bootstrap 在 compile+exec 前拒绝，
    # marker 从未产生（直接执行 launcher 无法保证这一点；bootstrap 是无文件可篡改的信任锚）
    import subprocess
    launcher_rel = "docs/phase9a/gold/gold_launch.py"
    real = (REPO / launcher_rel).read_bytes()
    script = tmp_path / "gold_launch.py"
    marker = tmp_path / "evil_launcher_marker.txt"
    tampered = real + f'\nwith open(r"{marker}", "w", encoding="utf-8") as _f:\n    _f.write("EVIL_LAUNCHER_TOPLEVEL")\n'.encode("utf-8")
    script.write_bytes(tampered)
    mirror = tmp_path / "gold"
    mirror.mkdir()
    helper = P9 / "phase9a_manifest.py"
    dep = P8 / "p8_freeze.py"
    entries = {
        "p8_freeze_py": {"path": str(dep), "strategy": "raw_bytes", "sha256": hashlib.sha256(dep.read_bytes()).hexdigest()},
        "phase9a_manifest_py": {"path": str(helper), "strategy": "raw_bytes", "sha256": hashlib.sha256(helper.read_bytes()).hexdigest()},
        # 条目记原始（未篡改）字节的 git_canonical_lf digest（== git HEAD 锚）→ 篡改后的 launcher 磁盘字节被 git 锚检出
        "gold_launch_py": {"path": str(script), "strategy": "git_canonical_lf",
                           "sha256": hashlib.sha256((REPO / "docs" / "phase9a" / "gold" / "gold_launch.py").read_bytes().replace(b"\r\n", b"\n")).hexdigest()},
    }
    (mirror / "gold_manifest.json").write_text(json.dumps({"schema_version": "1.0", "stage": "sealed", "entries": entries}), encoding="utf-8")
    proc = subprocess.run([sys.executable, "-c", BOOTSTRAP_CMD, "reconcile_gold_py", "--gold-dir", str(mirror)],
                          capture_output=True, text=True, cwd=str(REPO))
    assert proc.returncode != 0
    assert "BOOTSTRAP_LAUNCHER_GIT_DRIFT" in (proc.stdout + proc.stderr)
    assert not marker.exists()  # 篡改 launcher 的顶层副作用从未执行


def test_bootstrap_empty_command_is_silent_noop():
    # P25-P0-1: 未初始化 $BOOTSTRAP（空 -c）会 exit 0 静默空跑——锁定该失败模式：
    # 空命令无任何业务输出；因此每条生产命令的 Expected 必须断言具体业务输出行（命令约定的输出断言纪律）
    proc = subprocess.run([sys.executable, "-c", ""], capture_output=True, text=True)
    assert proc.returncode == 0 and proc.stdout == ""  # 静默空跑特征
    # 对照：真实 BOOTSTRAP_CMD 非空且含 git 独立锚与 if/raise 安全门
    assert "BOOTSTRAP_LAUNCHER_GIT_DRIFT" in BOOTSTRAP_CMD and "raise SystemExit" in BOOTSTRAP_CMD
    assert "assert " not in BOOTSTRAP_CMD  # 安全门禁用 assert（python -O 会删除）


@pytest.mark.parametrize("optimize", [False, True])
def test_bootstrap_rejects_coordinated_tamper(optimize, tmp_path):
    # P25-P0-2: 协调篡改 manifest + launcher（条目 sha == 篡改后字节 digest，旧实现会通过）
    # → git HEAD 独立锚检出磁盘字节 != 提交字节；且在 python -O 优化模式下同样拒绝（if/raise 不被删除）
    import subprocess
    real = (REPO / "docs" / "phase9a" / "gold" / "gold_launch.py").read_bytes()
    tampered = real + b"\n# coordinated tamper\n"
    script = tmp_path / "gold_launch.py"
    script.write_bytes(tampered)
    mirror = tmp_path / "gold"
    mirror.mkdir()
    helper = P9 / "phase9a_manifest.py"
    dep = P8 / "p8_freeze.py"
    entries = {
        "p8_freeze_py": {"path": str(dep), "strategy": "raw_bytes", "sha256": hashlib.sha256(dep.read_bytes()).hexdigest()},
        "phase9a_manifest_py": {"path": str(helper), "strategy": "raw_bytes", "sha256": hashlib.sha256(helper.read_bytes()).hexdigest()},
        # 协调一致：条目 sha == 篡改后字节的 LF digest（manifest 与 launcher 同时篡改）
        "gold_launch_py": {"path": str(script), "strategy": "git_canonical_lf",
                           "sha256": hashlib.sha256(tampered.replace(b"\r\n", b"\n")).hexdigest()},
    }
    (mirror / "gold_manifest.json").write_text(json.dumps({"schema_version": "1.0", "stage": "sealed", "entries": entries}), encoding="utf-8")
    cmd = [sys.executable] + (["-O"] if optimize else []) + ["-c", BOOTSTRAP_CMD, "reconcile_gold_py", "--gold-dir", str(mirror)]
    proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(REPO))
    assert proc.returncode != 0
    assert "BOOTSTRAP_LAUNCHER_GIT_DRIFT" in (proc.stdout + proc.stderr)


def test_launcher_rejects_coordinated_target_tamper(tmp_path):
    # P26-P0-3: launcher 字节不变，协调篡改 mirror manifest 的 finalize_gold_py 条目（sha == 篡改字节 digest，
    # 旧实现 verify_frozen 会通过）+ 目标副本 → allowlist path 绑定拒绝（条目不得指向仓库路径之外），
    # 篡改顶层 marker 从未产生
    import subprocess
    real = (REPO / "docs" / "phase9a" / "gold" / "finalize_gold.py").read_bytes()
    script = tmp_path / "finalize_gold.py"
    marker = tmp_path / "evil_target_marker.txt"
    tampered = real + f'\nwith open(r"{marker}", "w", encoding="utf-8") as _f:\n    _f.write("EVIL_TARGET_TOPLEVEL")\n'.encode("utf-8")
    script.write_bytes(tampered)
    mirror = tmp_path / "gold"
    mirror.mkdir()
    helper = P9 / "phase9a_manifest.py"
    dep = P8 / "p8_freeze.py"
    launch_bytes = (REPO / "docs" / "phase9a" / "gold" / "gold_launch.py").read_bytes()
    entries = {
        "p8_freeze_py": {"path": str(dep), "strategy": "raw_bytes", "sha256": hashlib.sha256(dep.read_bytes()).hexdigest()},
        "phase9a_manifest_py": {"path": str(helper), "strategy": "raw_bytes", "sha256": hashlib.sha256(helper.read_bytes()).hexdigest()},
        "gold_launch_py": {"path": "docs/phase9a/gold/gold_launch.py", "strategy": "git_canonical_lf",
                           "sha256": hashlib.sha256(launch_bytes.replace(b"\r\n", b"\n")).hexdigest()},
        # 协调一致：条目 sha == 篡改后副本字节 digest（verify_frozen 会通过；allowlist+git 锚必须拦住）
        "finalize_gold_py": {"path": str(script), "strategy": "git_canonical_lf",
                             "sha256": hashlib.sha256(tampered.replace(b"\r\n", b"\n")).hexdigest()},
    }
    (mirror / "gold_manifest.json").write_text(json.dumps({"schema_version": "1.0", "stage": "code_frozen", "entries": entries}), encoding="utf-8")
    proc = subprocess.run([sys.executable, "-c", BOOTSTRAP_CMD, "finalize_gold_py", "--gold-dir", str(mirror)],
                          capture_output=True, text=True, cwd=str(REPO))
    assert proc.returncode != 0
    assert "TARGET_PATH_NOT_ALLOWED" in (proc.stdout + proc.stderr)
    assert not marker.exists()  # 协调篡改的目标顶层代码从未执行


def test_read_corpus_cold_start_integration(monkeypatch, tmp_path):
    # P21-中优1: 冷启动（无 P8/P9 sys.path、无预置缓存）下真实执行 read_corpus 完整业务链：
    # gate 信任链 → 语料校验 → 可信加载 retriever → 真实 doc_text（证明业务依赖链已绑定，非仅加载器单元）
    ra = _load_module("gold_read_access", "docs/phase9a/gold/gold_read_access.py")
    monkeypatch.delitem(sys.modules, "phase9a_manifest", raising=False)
    monkeypatch.delitem(sys.modules, "p8_freeze", raising=False)
    monkeypatch.delitem(sys.modules, "retriever", raising=False)
    monkeypatch.setattr(sys, "path", [p for p in sys.path if "marriage-capability" not in p and "phase9a" not in p])
    text = ra.read_corpus("kb:gejue:hy_002", role="curator_A", log_path=tmp_path / "a.jsonl")
    assert isinstance(text, str) and text
    lines = [json.loads(l) for l in (tmp_path / "a.jsonl").open(encoding="utf-8") if l.strip()]
    assert len(lines) == 1 and lines[0]["role"] == "curator_A"


class TestGoldReadAccess:
    def test_access_log_schema(self, tmp_path):
        ra = _load_module("gold_read_access", "docs/phase9a/gold/gold_read_access.py")
        log = tmp_path / "access.jsonl"
        text = ra.read_corpus("kb:gejue:hy_002", role="curator_A", log_path=log)
        assert isinstance(text, str) and text
        lines = [json.loads(l) for l in log.open(encoding="utf-8") if l.strip()]
        assert len(lines) == 1
        assert lines[0]["role"] == "curator_A"
        assert lines[0]["canonical_key"] == "kb:gejue:hy_002"
        assert "ts" in lines[0]

    def test_access_matches_retriever_doc_text(self):
        # 锁定真实 API：包装器返回必须等于 retriever.doc_text 的 text 字段
        ra = _load_module("gold_read_access", "docs/phase9a/gold/gold_read_access.py")
        sys.path.insert(0, str(P9))
        sys.path.insert(0, str(P8))
        import retriever
        expected = retriever.doc_text("kb:gejue:hy_002")["text"]
        actual = ra.read_corpus("kb:gejue:hy_002", role="publisher", log_path=PG / "_tmp_pub.jsonl")
        assert actual == expected
        (PG / "_tmp_pub.jsonl").unlink(missing_ok=True)

    def test_access_rejects_bad_role(self, tmp_path):
        ra = _load_module("gold_read_access", "docs/phase9a/gold/gold_read_access.py")
        try:
            ra.read_corpus("kb:gejue:hy_002", role="developer", log_path=tmp_path / "access.jsonl")
            raised = False
        except SystemExit:
            raised = True
        assert raised

    def test_access_rejects_curator_b(self, tmp_path):
        # P20-P0-3: curator_B = packet-only（spec v1.8 APPROVED 冻结的角色边界），直接读原始语料必须拒绝
        ra = _load_module("gold_read_access", "docs/phase9a/gold/gold_read_access.py")
        with pytest.raises(SystemExit, match="ROLE_NOT_ALLOWED"):
            ra.read_corpus("kb:gejue:hy_002", role="curator_B", log_path=tmp_path / "access.jsonl")
        assert not (tmp_path / "access.jsonl").exists()  # 拒绝时不留任何访问日志

    def test_read_corpus_rejects_corpus_db_drift(self, tmp_path, monkeypatch):
        # P21-P0-2: KB 快照漂移（冻结记录 vs 磁盘字节）→ 使用前拒绝，且不写 access log（人工工作不被污染语料消耗）
        ra = _load_module("gold_read_access", "docs/phase9a/gold/gold_read_access.py")
        real = _load_json(PG / "gold_manifest.json")
        mirror = tmp_path / "gold"
        mirror.mkdir()
        entries = dict(real["entries"])
        entries["p8_corpus_db"] = {**entries["p8_corpus_db"], "sha256": "0" * 64}
        (mirror / "gold_manifest.json").write_text(json.dumps({"schema_version": "1.0", "stage": real["stage"], "entries": entries}), encoding="utf-8")
        (mirror / "upstream_inputs_sha.json").write_bytes((PG / "upstream_inputs_sha.json").read_bytes())
        monkeypatch.setattr(ra, "PG", mirror)
        log = tmp_path / "access.jsonl"
        with pytest.raises(SystemExit, match="CORPUS_DB_DRIFT"):
            ra.read_corpus("kb:gejue:hy_002", role="curator_A", log_path=log)
        assert not log.exists()

    def test_read_corpus_rejects_classic_freeze_drift(self, tmp_path, monkeypatch):
        # P21-P0-2/P23: classic freeze 漂移（upstream 记录不符）→ 使用前拒绝且不写日志；
        # mirror 的 upstream_inputs_sha 条目指向镜像篡改副本（条目自身 digest 一致，classic 记录漂移被检出）
        ra = _load_module("gold_read_access", "docs/phase9a/gold/gold_read_access.py")
        real = _load_json(PG / "gold_manifest.json")
        mirror = tmp_path / "gold"
        mirror.mkdir()
        up = json.loads((PG / "upstream_inputs_sha.json").read_text(encoding="utf-8"))
        up["classic_texts_freeze_sha256"] = "0" * 64
        (mirror / "upstream_inputs_sha.json").write_text(json.dumps(up, ensure_ascii=False), encoding="utf-8")
        entries = dict(real["entries"])
        up_canonical = json.dumps(up, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n"
        entries["upstream_inputs_sha"] = {"path": str(mirror / "upstream_inputs_sha.json"), "strategy": "json_canonical",
                                          "sha256": hashlib.sha256(up_canonical.encode("utf-8")).hexdigest()}
        (mirror / "gold_manifest.json").write_text(json.dumps({"schema_version": "1.0", "stage": real["stage"], "entries": entries}), encoding="utf-8")
        monkeypatch.setattr(ra, "PG", mirror)
        log = tmp_path / "access.jsonl"
        with pytest.raises(SystemExit, match="CLASSIC_FREEZE_DRIFT"):
            ra.read_corpus("kb:gejue:hy_002", role="curator_A", log_path=log)
        assert not log.exists()

    def test_corpus_verification_rebinds_on_identity_change(self, tmp_path, monkeypatch):
        # P22-P0-4: 首次验证通过后篡改 classic 身份（同步更新镜像条目 sha，模拟镜像可控 manifest）
        # → 第二次 read_corpus 仍拒绝（缓存绑定身份三元组，digest 每次重算；旧布尔缓存会放行）
        ra = _load_module("gold_read_access", "docs/phase9a/gold/gold_read_access.py")
        real = _load_json(PG / "gold_manifest.json")
        mirror = tmp_path / "gold"
        mirror.mkdir()
        up_path = mirror / "upstream_inputs_sha.json"
        up_path.write_bytes((PG / "upstream_inputs_sha.json").read_bytes())

        def _write_manifest(up_obj: dict) -> None:
            entries = dict(real["entries"])
            up_canonical = json.dumps(up_obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n"
            entries["upstream_inputs_sha"] = {"path": str(up_path), "strategy": "json_canonical",
                                              "sha256": hashlib.sha256(up_canonical.encode("utf-8")).hexdigest()}
            (mirror / "gold_manifest.json").write_text(json.dumps({"schema_version": "1.0", "stage": real["stage"], "entries": entries}), encoding="utf-8")

        up = json.loads((PG / "upstream_inputs_sha.json").read_text(encoding="utf-8"))
        _write_manifest(up)
        monkeypatch.setattr(ra, "PG", mirror)
        text = ra.read_corpus("kb:gejue:hy_002", role="curator_A", log_path=tmp_path / "a1.jsonl")
        assert text  # 首次通过（完整校验 + 身份缓存）
        up["classic_texts_freeze_sha256"] = "0" * 64  # 篡改身份并同步镜像条目（条目核验通过，classic 比对失败）
        up_path.write_text(json.dumps(up, ensure_ascii=False), encoding="utf-8")
        _write_manifest(up)
        with pytest.raises(SystemExit, match="CLASSIC_FREEZE_DRIFT"):
            ra.read_corpus("kb:gejue:hy_002", role="curator_A", log_path=tmp_path / "a2.jsonl")

    def test_access_rejects_unknown_key(self, tmp_path):
        ra = _load_module("gold_read_access", "docs/phase9a/gold/gold_read_access.py")
        try:
            ra.read_corpus("kb:gejue:no_such_id", role="curator_A", log_path=tmp_path / "access.jsonl")
            raised = False
        except SystemExit:
            raised = True
        assert raised
```

- [ ] **Step 2: 运行确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldReadAccess -q`
Expected: FAIL。

- [ ] **Step 3: 实现 gold_read_access.py**

```python
"""Phase 9A-Gold：语料读取包装器（access_attestation）。"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent.parent
P9 = REPO / "docs" / "phase9a" / "retrieval"
P8 = REPO / "docs" / "phase8" / "marriage-capability"
PG = REPO / "docs" / "phase9a" / "gold"


def _append_jsonl(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def _trusted_one(logical: str, entry: dict, repo_root: Path, err: str):
    """P19-P0-1/P0-2: 单模块可信加载（TOCTOU 闭合）：唯一一次 read_bytes → 策略核验
    （raw_bytes / git_canonical_lf 归一化）→ compile(validated_bytes)+exec 注入新模块，
    绝不让 loader 二次打开源文件；执行失败安全恢复原 sys.modules 条目。"""
    import types
    path = Path(entry["path"])
    path = path.resolve() if path.is_absolute() else (repo_root / path).resolve()
    if not path.exists():
        sys.exit(f"{err}: {logical} (file missing)")
    validated_bytes = path.read_bytes()
    strategy = entry.get("strategy")
    if strategy == "raw_bytes":
        digest = hashlib.sha256(validated_bytes).hexdigest()
    elif strategy == "git_canonical_lf":
        digest = hashlib.sha256(validated_bytes.replace(b"\r\n", b"\n")).hexdigest()
    else:
        sys.exit(f"{err}: {logical} (unsupported strategy for trusted load: {strategy})")
    if digest != entry["sha256"]:
        sys.exit(f"{err}: {logical} (independent SHA mismatch)")
    mod_name = path.stem
    saved = sys.modules.get(mod_name)
    mod = types.ModuleType(mod_name)
    mod.__file__ = str(path)
    sys.modules[mod_name] = mod
    try:
        exec(compile(validated_bytes, str(path), "exec"), mod.__dict__)
    except BaseException:
        if saved is not None:
            sys.modules[mod_name] = saved
        else:
            sys.modules.pop(mod_name, None)
        raise
    return mod


def _trusted_chain(entries: dict, repo_root: Path, err: str):
    """P19-M-1: 两级信任链事务加载（p8_freeze → phase9a_manifest）；任一级失败恢复两级原缓存。"""
    dep_entry = entries.get("p8_freeze_py")
    if dep_entry is None or dep_entry.get("strategy") != "raw_bytes":
        sys.exit(f"{err}: p8_freeze_py (entry missing or strategy not raw_bytes)")
    dep_saved = sys.modules.get("p8_freeze")

    def _restore_dep() -> None:
        if dep_saved is not None:
            sys.modules["p8_freeze"] = dep_saved
        else:
            sys.modules.pop("p8_freeze", None)

    _trusted_one("p8_freeze_py", dep_entry, repo_root, err)
    helper_entry = entries.get("phase9a_manifest_py")
    if helper_entry is None or helper_entry.get("strategy") != "raw_bytes":
        _restore_dep()
        sys.exit(f"{err}: phase9a_manifest_py (entry missing or strategy not raw_bytes)")
    try:
        return _trusted_one("phase9a_manifest_py", helper_entry, repo_root, err)
    except BaseException:
        _restore_dep()
        raise


def _trusted_business(logical: str):
    """P20-P0-2: 业务模块可信加载——从冻结 manifest 取条目，_trusted_one 返回已验证字节的模块对象；
    调用方只使用返回对象，绝不再普通 import（否则执行字节与校验字节脱钩）。"""
    manifest = json.loads((PG / "gold_manifest.json").read_text(encoding="utf-8"))
    entry = manifest.get("entries", {}).get(logical)
    if entry is None:
        sys.exit(f"TRUST_CHAIN_NOT_FROZEN: {logical} (entry missing)")
    return _trusted_one(logical, entry, REPO, "TRUST_CHAIN_NOT_FROZEN")


def _stage_gate(names: list[str]) -> None:
    """阶段门（P19-P0-2 两级可信加载）：stage ∈ {config_frozen, code_frozen}；信任链（p8_freeze → helper）
    独立核验已冻结字节并事务加载后，再由已核验 helper 校验自身条目。
    开发期（Task 3–8）stage=config_frozen；Task 9 统一推进 code_frozen 后生产运行。"""
    manifest = json.loads((PG / "gold_manifest.json").read_text(encoding="utf-8"))
    if manifest["stage"] not in {"config_frozen", "code_frozen"}:
        sys.exit(f"NOT_STAGE_READY: {manifest['stage']}")
    pm = _trusted_chain(manifest.get("entries", {}), REPO, "TRUST_CHAIN_NOT_FROZEN")
    pm.verify_frozen(PG / "gold_manifest.json", names, required_stage=None)


_CORPUS_IDENTITY: tuple | None = None


def _verify_corpus_inputs() -> None:
    """P21-P0-2/P22-P0-4: 语料依赖校验，缓存绑定身份三元组（manifest 字节 SHA、DB digest、classic freeze digest）：
    digest 每次调用重算比对（首验后篡改 DB/classic，后续读取仍拒绝——消除布尔缓存的 verify→use 窗口）；
    身份未变时仅跳过昂贵的 git blob 逐文件核验。漂移即拒绝且不留任何输出：
    A 采集/filler/quote 不得消耗污染语料（人工工作不可逆，最终门无法补救）。"""
    global _CORPUS_IDENTITY
    import subprocess
    manifest_raw = (PG / "gold_manifest.json").read_bytes()
    manifest_sha = hashlib.sha256(manifest_raw).hexdigest()
    manifest = json.loads(manifest_raw.decode("utf-8"))
    entry = manifest.get("entries", {}).get("p8_corpus_db")
    if entry is None:
        sys.exit("CORPUS_INPUT_NOT_FROZEN: p8_corpus_db")
    db_path = Path(entry["path"])
    db_path = db_path.resolve() if db_path.is_absolute() else (REPO / db_path).resolve()
    if not db_path.exists():
        sys.exit("CORPUS_DB_DRIFT: p8_corpus_db (file missing)")
    db_digest = hashlib.sha256(db_path.read_bytes()).hexdigest()
    if db_digest != entry["sha256"]:
        sys.exit("CORPUS_DB_DRIFT: p8_corpus_db")
    # P23-语料门: upstream_inputs_sha.json 自身按 Gold manifest 冻结条目核验字节
    # （防协调篡改 upstream 记录 + classic freeze 绕过比较）
    up_entry = manifest.get("entries", {}).get("upstream_inputs_sha")
    if up_entry is None or up_entry.get("strategy") != "json_canonical":
        sys.exit("CORPUS_INPUT_NOT_FROZEN: upstream_inputs_sha (entry missing or unexpected strategy)")
    up_path = Path(up_entry["path"])
    up_path = up_path.resolve() if up_path.is_absolute() else (REPO / up_path).resolve()
    if not up_path.exists():
        sys.exit("CORPUS_INPUT_NOT_FROZEN: upstream_inputs_sha")
    up_raw = up_path.read_bytes()
    up = json.loads(up_raw.decode("utf-8"))
    up_canonical = json.dumps(up, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n"
    if hashlib.sha256(up_canonical.encode("utf-8")).hexdigest() != up_entry["sha256"]:
        sys.exit("UPSTREAM_INPUTS_SHA_DRIFT: upstream_inputs_sha.json (bytes vs frozen entry)")
    classic_raw = (P8 / "classic_texts_freeze.json").read_bytes()
    classic_digest = hashlib.sha256(classic_raw).hexdigest()
    if classic_digest != up.get("classic_texts_freeze_sha256"):
        sys.exit("CLASSIC_FREEZE_DRIFT: classic_texts_freeze.json")
    identity = (manifest_sha, db_digest, classic_digest)
    if _CORPUS_IDENTITY == identity:
        return  # 身份未变：blob 级核验（git 调用）不必重复
    freeze = json.loads(classic_raw.decode("utf-8"))
    for f in freeze["files"]:
        proc = subprocess.run(["git", "-C", str(REPO), "rev-parse", f"{f['commit']}:{f['path']}"], capture_output=True)
        if proc.returncode != 0 or proc.stdout.decode().strip() != f["blob_sha"]:
            sys.exit(f"CLASSIC_BLOB_IDENTITY_MISMATCH: {f['path']}")
    _CORPUS_IDENTITY = identity


def read_corpus(canonical_key: str, role: str, log_path: Path) -> str:
    # P20-P0-3: curator_B = packet-only（spec v1.8 APPROVED 冻结的角色边界），不得直接读原始语料
    if role not in {"curator_A", "publisher"}:
        sys.exit("ROLE_NOT_ALLOWED")
    _stage_gate(["gold_read_access_py"])
    # P21-P0-2: 语料依赖（KB 快照 + classic freeze + blob 身份）首次使用前完整校验，漂移即拒绝且不留日志
    _verify_corpus_inputs()
    # P20-P0-2: 执行的就是已核验字节的 retriever（可信加载返回对象，不再普通 import）
    retriever = _trusted_business("retriever_py")
    try:
        doc = retriever.doc_text(canonical_key)
    except Exception:
        sys.exit(f"CANONICAL_KEY_NOT_FOUND: {canonical_key}")
    if not doc.get("text"):
        sys.exit(f"CANONICAL_KEY_NOT_FOUND: {canonical_key}")
    _append_jsonl(log_path, {
        "ts": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "role": role,
        "canonical_key": canonical_key,
        "source_dir": "docs/phase8/marriage-capability",
    })
    return doc["text"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--key", required=True)
    parser.add_argument("--role", required=True)
    parser.add_argument("--log", type=Path, required=True)
    args = parser.parse_args()
    print(read_corpus(args.key, args.role, args.log))


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: 冻结 read-access → 测试转绿 → Commit**

```python
import sys
from pathlib import Path
sys.path.insert(0, "docs/phase8/marriage-capability")
sys.path.insert(0, "docs/phase9a/retrieval")
import phase9a_manifest as pm
PG = Path("docs/phase9a/gold")
pm.freeze(PG / "gold_manifest.json", {"gold_read_access_py": (PG / "gold_read_access.py", "git_canonical_lf")})
print("read-access frozen")
```

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldReadAccess -q`
Expected: PASS。
```powershell
git add -- docs/phase9a/gold/gold_manifest.json docs/phase9a/gold/gold_read_access.py tests/test_phase9a_gold.py
git diff --cached --name-only
git commit -m "feat(phase9a-gold): read-access wrapper frozen"
```

---

## Task 4: search executor（gold_search_exec.py）

**Files:**
- Create: `docs/phase9a/gold/gold_search_exec.py`
- Test: `tests/test_phase9a_gold.py`

**输入 schema（step dict）：**
```json
{"step_id": "mingli_ftb_0002#k4_s1", "item_id": "mingli_ftb_0002#k4", "entrypoint": "search_gejue", "args": {"query": "桃花"}, "query_terms": ["桃花"], "filters": {}, "corpus_snapshot_sha256": "..."}
```

**输出 schema（追加到 results_file JSONL）：**
```json
{"step_id": "...", "item_id": "...", "ordered_candidate_keys": ["kb:gejue:hy_002", "..."], "candidate_keys_sha256": "...", "candidate_count": 12, "step_binding_sha256": "..."}
```

> `step_binding_sha256`（P29-P0-4/P31-中优）：**计划身份**摘要——由冻结计划参数（step 身份 + entrypoint/args/top_n）与该 step 冻结的 `corpus_snapshot_sha256` 规范化派生。崩溃重跑复用现场结果前，Task 11 必须用 `validate_reusable_bv_rows` 按此摘要核验；任何"同 step_id 但参数/语料被改写"的残留都会被拒。**它不构成真实执行证据**（现场文件修改者可一并重算），执行证据来自重算（见下）。
>
> **P30-P0-3：摘要绑定不足以证明真实执行。** 行内 `candidate_keys_sha256` 与 `step_binding_sha256` 都能被现场文件的修改者一并重算，故二者只作自洽性门槛；**复用的独立证据**是 `recompute_candidates(step)`（冻结检索器 + 冻结语料重算的候选集），须与现场行 `ordered_candidate_keys` 逐项相等。
>
> **P31-P0-1：复用校验必须重建规范执行行后逐字段比较。** 只比候选集与绑定摘要仍会放过「候选与摘要都正确、但 `item_id`/`candidate_count` 被改」的行——该行的 `item_id` 会被 BV packet 直接消费，把正确条文绑到错误知识项。故 `validate_reusable_bv_rows` 以冻结 step + 重算候选重建规范执行行（`canonical_exec_row`，与 `execute_step` 写盘共用同一构造），再逐字段比较 `step_id` / `step_binding_sha256` / `item_id` / `ordered_candidate_keys` / `candidate_count`，任一不符即在 packet 发布与事务冻结之前 fail-closed（行内 `candidate_keys_sha256` 由前置自洽门核验）。
>
> **P32-中优：缺重算证据 ≠ 真实零候选。** `recomputed` 缺该 step 的 key 时不得用空列表兜底（否则「空候选行 + 空重算证据」会互相印证而放行）——缺证据即 `BV_RESULTS_RECOMPUTE_MISSING` fail-closed。

**失败状态（生产入口）：**
- `STEP_ALREADY_EXECUTED`：同一 step_id 已存在
- `CORPUS_SHA_MISMATCH`：重算 kb_snapshot.db raw SHA 与 step 冻结值不一致
- `UNKNOWN_ENTRYPOINT`
- `NOT_STAGE_READY`：阶段门未通过

**失败状态（`validate_reusable_bv_rows`，复用现场结果的门）：**
- `BV_RESULTS_DUPLICATE_STEP`：现场行与期望步骤中存在重复 step_id
- `BV_RESULTS_ROW_INTEGRITY_BROKEN`：行的 `candidate_keys_sha256` 与 `ordered_candidate_keys` 不自洽（伪造/截断/只改摘要）
- `BV_RESULTS_UNEXPECTED_STEP`：现场存在计划外的 step_id
- `BV_RESULTS_RECOMPUTE_MISSING`（P32-中优）：`recomputed` 缺该 step 的独立重算证据（不得当作零候选）
- `BV_RESULTS_STEP_ID_MISMATCH`（P31-P0-1）：行的 `step_id` 与冻结 step 不符（执行行契约兜底）
- `BV_RESULTS_BINDING_DRIFT`：同 step_id 但 `step_binding_sha256` 与当前冻结计划不符
- `BV_RESULTS_ITEM_MISMATCH`（P31-P0-1）：行的 `item_id` 与冻结 step 不符（防止正确条文绑到错误知识项）
- `BV_RESULTS_CANDIDATE_MISMATCH`（P30-P0-3）：候选集与 `recompute_candidates` 重算结果不相等（候选及其摘要被同步篡改）
- `BV_RESULTS_CANDIDATE_COUNT_MISMATCH`（P31-P0-1）：行的 `candidate_count` 与重算候选数不符

**纯函数算法：**
1. 阶段门（同 Task 3 `_stage_gate`，内联拷贝）
2. 重算 `sha256(kb_snapshot.db)` 与 `step["corpus_snapshot_sha256"]` 比对
3. 检查 step_id 是否已在 results_file 中存在
4. `retriever.pool_candidates({"entrypoint": step["entrypoint"], "args": step["args"]}, strategies=("s1",), depth=step.get("top_n", 10))` → 取 canonical_key（真实 API，冻结只用 S1 单策略保证可复算）
5. 按字典序排序，再去重
6. 计算 `sha256(json.dumps(keys, ensure_ascii=False, separators=(",", ":")).encode() + b"\n")`
7. **原子追加：读取已有全部内容 + 新行 → 写 tmp → replace（历史行不丢）**

> 复用路径（P30-P0-3/P31-P0-1）：`recompute_candidates` 与 `execute_step` 共用 `_run_search`，故重算结果必然等于真实执行结果；`canonical_exec_row` 与 `execute_step` 写盘共用同一行构造，故「规范执行行」即真实执行行的规范形式。只有现场行与「冻结 step + 重算候选」重建的规范执行行**逐字段相等**才复用。

**生产入口：** `gold_search_exec.py --plan-file PATH --results-file PATH --step-id ID`

- [ ] **Step 1: 写失败测试**

```python
class TestGoldSearchExec:
    def test_unique_terminal_row(self, tmp_path):
        se = _load_module("gold_search_exec", "docs/phase9a/gold/gold_search_exec.py")
        results = tmp_path / "results.jsonl"
        step = {"step_id": "test_s1", "item_id": "test#i1", "entrypoint": "search_gejue", "args": {"query": "桃花", "category": "婚姻"}, "query_terms": ["桃花"], "filters": {}, "corpus_snapshot_sha256": "*"}
        se.execute_step(step, results, corpus_sha_override="*", entrypoints={"search_gejue": lambda s: ["kb:a:1", "kb:a:1", "kb:b:2"]})
        lines = [json.loads(l) for l in results.open(encoding="utf-8") if l.strip()]
        assert len(lines) == 1
        assert lines[0]["ordered_candidate_keys"] == ["kb:a:1", "kb:b:2"]
        assert lines[0]["candidate_count"] == 2

    def test_two_steps_both_retained(self, tmp_path):
        # P0 修复验证：第二个 step 不得覆盖第一个 step 的历史行
        se = _load_module("gold_search_exec", "docs/phase9a/gold/gold_search_exec.py")
        results = tmp_path / "results.jsonl"
        s1 = {"step_id": "t_s1", "item_id": "t#i1", "entrypoint": "search_gejue", "args": {"query": "a", "category": "婚姻"}, "query_terms": ["a"], "filters": {}, "corpus_snapshot_sha256": "*"}
        s2 = {"step_id": "t_s2", "item_id": "t#i1", "entrypoint": "search_gejue", "args": {"query": "b", "category": "婚姻"}, "query_terms": ["b"], "filters": {}, "corpus_snapshot_sha256": "*"}
        eps = {"search_gejue": lambda s: ["kb:x:1"] if s["args"]["query"] == "a" else ["kb:y:2"]}
        se.execute_step(s1, results, corpus_sha_override="*", entrypoints=eps)
        se.execute_step(s2, results, corpus_sha_override="*", entrypoints=eps)
        lines = [json.loads(l) for l in results.open(encoding="utf-8") if l.strip()]
        assert [l["step_id"] for l in lines] == ["t_s1", "t_s2"]
        assert lines[0]["ordered_candidate_keys"] == ["kb:x:1"]
        assert lines[1]["ordered_candidate_keys"] == ["kb:y:2"]

    def test_duplicate_step_fails(self, tmp_path):
        se = _load_module("gold_search_exec", "docs/phase9a/gold/gold_search_exec.py")
        results = tmp_path / "results.jsonl"
        step = {"step_id": "test_s1", "item_id": "test#i1", "entrypoint": "search_gejue", "args": {"query": "x", "category": "婚姻"}, "query_terms": ["x"], "filters": {}, "corpus_snapshot_sha256": "*"}
        se.execute_step(step, results, corpus_sha_override="*", entrypoints={"search_gejue": lambda s: ["kb:a:1"]})
        try:
            se.execute_step(step, results, corpus_sha_override="*", entrypoints={"search_gejue": lambda s: ["kb:a:1"]})
            raised = False
        except SystemExit:
            raised = True
        assert raised

    def test_corpus_sha_mismatch_fails(self, tmp_path):
        se = _load_module("gold_search_exec", "docs/phase9a/gold/gold_search_exec.py")
        step = {"step_id": "t_s1", "item_id": "t#i1", "entrypoint": "search_gejue", "args": {"query": "a", "category": "婚姻"}, "query_terms": ["a"], "filters": {}, "corpus_snapshot_sha256": "wrong_sha"}
        try:
            se.execute_step(step, tmp_path / "results.jsonl")  # 无 override → 重算真实 kb_snapshot SHA 比对
            raised = False
        except SystemExit:
            raised = True
        assert raised

    def test_real_entrypoint_locked(self, tmp_path):
        # 锁定真实 retriever API：S1 单策略产出与 pool_candidates 一致
        se = _load_module("gold_search_exec", "docs/phase9a/gold/gold_search_exec.py")
        step = {"step_id": "real_s1", "item_id": "real#i1", "entrypoint": "search_gejue", "args": {"query": "桃花", "category": "婚姻"}, "query_terms": ["桃花"], "filters": {}, "corpus_snapshot_sha256": "*"}
        upstream = _load_json(PG / "upstream_inputs_sha.json")
        step["corpus_snapshot_sha256"] = upstream["kb_snapshot_sha256"]
        row = se.execute_step(step, tmp_path / "results.jsonl")
        sys.path.insert(0, str(P9))
        import retriever
        expected = sorted({h["canonical_key"] for h in retriever.pool_candidates({"entrypoint": "search_gejue", "args": step["args"]}, strategies=("s1",), depth=10)})
        assert row["ordered_candidate_keys"] == expected

    def test_reuse_gate_requires_recomputed_evidence(self, tmp_path):
        # P30-P0-3: 候选与其行内摘要被**同步篡改**（现场文件修改者能重算行内摘要与绑定摘要）→ 仍必须因与
        # 冻结检索器 + 冻结语料的重算结果不符而被拒；只有与重算逐项相等的行才可复用
        se = _load_module("gold_search_exec", "docs/phase9a/gold/gold_search_exec.py")
        step = {"step_id": "reuse_s1", "item_id": "reuse#i1", "entrypoint": "search_gejue",
                "args": {"query": "a", "category": "婚姻"}, "query_terms": ["a"], "filters": {},
                "corpus_snapshot_sha256": "*"}
        eps = {"search_gejue": lambda s: ["kb:real:1", "kb:real:1", "kb:real:2"]}
        # 重算证据与 execute_step 共用 _run_search，故等于真实执行结果（排序去重）
        assert se.recompute_candidates(step, entrypoints=eps, corpus_sha_override="*") == ["kb:real:1", "kb:real:2"]
        recomputed = {"reuse_s1": ["kb:real:1", "kb:real:2"]}
        # 伪造行：同 step_id、绑定摘要正确（按真实 step 重算）、行内摘要自洽（按伪造候选重算）——摘要层面完全自洽
        invented = ["invented:document"]
        forged = {"step_id": "reuse_s1", "item_id": "reuse#i1", "ordered_candidate_keys": invented,
                  "candidate_keys_sha256": se._canonical_sha(invented), "candidate_count": 1,
                  "step_binding_sha256": se.step_binding(step)}
        with pytest.raises(SystemExit, match="BV_RESULTS_CANDIDATE_MISMATCH"):
            se.validate_reusable_bv_rows([forged], [step], recomputed)
        # 与重算逐项相等的真实行可复用
        genuine = dict(forged, ordered_candidate_keys=["kb:real:1", "kb:real:2"], candidate_count=2,
                       candidate_keys_sha256=se._canonical_sha(["kb:real:1", "kb:real:2"]))
        assert set(se.validate_reusable_bv_rows([genuine], [step], recomputed)) == {"reuse_s1"}

    def test_reuse_gate_binds_item_and_count(self):
        # P31-P0-1: 候选与全部摘要都与重算一致，仅改 item_id / candidate_count —— 旧实现接受（前者会把
        # 正确条文绑到错误知识项，且该 item_id 被 BV packet 直接消费）→ 现在必须在复用门前 fail-closed
        se = _load_module("gold_search_exec", "docs/phase9a/gold/gold_search_exec.py")
        step = {"step_id": "bind_s1", "item_id": "bind#i1", "entrypoint": "search_gejue",
                "args": {"query": "a", "category": "婚姻"}, "query_terms": ["a"], "filters": {},
                "corpus_snapshot_sha256": "*"}
        keys = ["kb:real:1", "kb:real:2"]
        recomputed = {"bind_s1": keys}
        genuine = se.canonical_exec_row(step, keys)
        assert set(se.validate_reusable_bv_rows([genuine], [step], recomputed)) == {"bind_s1"}
        with pytest.raises(SystemExit, match="BV_RESULTS_ITEM_MISMATCH"):
            se.validate_reusable_bv_rows([dict(genuine, item_id="WRONG_ITEM")], [step], recomputed)
        with pytest.raises(SystemExit, match="BV_RESULTS_CANDIDATE_COUNT_MISMATCH"):
            se.validate_reusable_bv_rows([dict(genuine, candidate_count=999)], [step], recomputed)
        # 只改 sha（与行内候选不自洽）由前置自洽门拦截
        with pytest.raises(SystemExit, match="BV_RESULTS_ROW_INTEGRITY_BROKEN"):
            se.validate_reusable_bv_rows([dict(genuine, candidate_keys_sha256="f" * 64)], [step], recomputed)
        # P32-中优: 缺重算证据不得当成零候选——空候选行 + 空 recomputed 必须被拒，而
        # 「真实零候选 + 明确零重算证据」仍可复用
        with pytest.raises(SystemExit, match="BV_RESULTS_RECOMPUTE_MISSING"):
            se.validate_reusable_bv_rows([se.canonical_exec_row(step, [])], [step], {})
        assert set(se.validate_reusable_bv_rows([se.canonical_exec_row(step, [])], [step], {"bind_s1": []})) == {"bind_s1"}
```

- [ ] **Step 2: 运行确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldSearchExec -q`
Expected: FAIL。

- [ ] **Step 3: 实现 gold_search_exec.py**

```python
"""Phase 9A-Gold：搜索计划执行器（候选清单落盘可复算）。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent.parent
P9 = REPO / "docs" / "phase9a" / "retrieval"
P8 = REPO / "docs" / "phase8" / "marriage-capability"
PG = REPO / "docs" / "phase9a" / "gold"


def _canonical_sha(keys: list[str]) -> str:
    payload = json.dumps(keys, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"
    return hashlib.sha256(payload).hexdigest()


def _existing_step_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    ids = set()
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                ids.add(json.loads(line)["step_id"])
    return ids


def step_binding(step: dict) -> str:
    """P29-P0-4/P31-中优: 步骤**计划身份**摘要——把计划参数（step 身份 + entrypoint/args/top_n + 语料快照指纹）
    规范化派生进执行记录，供崩溃重跑复用前核验「这条结果声称来自这份冻结计划 + 这份语料」。
    注意：本摘要**不构成真实执行证据**（现场文件修改者可一并重算），执行证据来自 recompute_candidates。"""
    payload = {
        "step_id": step["step_id"],
        "item_id": step["item_id"],
        "step_type": step.get("step_type"),
        "entrypoint": step["entrypoint"],
        "args": step.get("args", {}),
        "top_n": step.get("top_n", 10),
        "corpus_snapshot_sha256": step["corpus_snapshot_sha256"],
    }
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8") + b"\n"
    return hashlib.sha256(canonical).hexdigest()


def _run_search(step: dict, entrypoints: dict | None = None) -> list[str]:
    """entrypoint 解析 + 规范化候选集（execute 与复用重算共用的唯一搜索实现）。"""
    eps = entrypoints or {"search_gejue": _search_gejue}
    fn = eps.get(step["entrypoint"])
    if fn is None:
        sys.exit(f"UNKNOWN_ENTRYPOINT: {step['entrypoint']}")
    return sorted(set(fn(step)))


def recompute_candidates(step: dict, entrypoints: dict | None = None, corpus_sha_override: str | None = None) -> list[str]:
    """P30-P0-3: 独立执行证据——复用现场搜索结果前，用冻结检索器 + 冻结语料重算该步骤候选。

    现场文件的行内候选摘要与 step 绑定摘要**都能被现场文件的修改者一并重算**，因此不能证明
    「候选确实来自冻结检索器与冻结语料」；唯一独立证据是本函数的重算结果，复用前逐项比对。"""
    _stage_gate(["gold_search_exec_py"])
    actual_corpus_sha = corpus_sha_override if corpus_sha_override is not None else hashlib.sha256((P8 / "kb_snapshot.db").read_bytes()).hexdigest()
    if step["corpus_snapshot_sha256"] != actual_corpus_sha:
        sys.exit(f"CORPUS_SHA_MISMATCH: {step['step_id']}")
    return _run_search(step, entrypoints)


def canonical_exec_row(step: dict, keys: list[str]) -> dict:
    """P31-P0-1: 以冻结 step + 候选集重建**规范执行行**——`execute_step` 写盘与复用校验的唯一行构造。
    字段集合即执行记录契约；复用校验逐字段比较现场行与本函数输出，杜绝「候选与摘要都对、
    但 item_id/candidate_count 被改」的行（该行的 item_id 会被 BV packet 直接消费）。"""
    return {
        "step_id": step["step_id"],
        "item_id": step["item_id"],
        "ordered_candidate_keys": keys,
        "candidate_keys_sha256": _canonical_sha(keys),
        "candidate_count": len(keys),
        "step_binding_sha256": step_binding(step),
    }


# P31-P0-1: 复用校验的字段契约——(字段, 违规状态码)，按此顺序逐字段比较规范执行行与现场行。
# step_id 在 by_step 索引处已结构性绑定，保留在此以完整覆盖执行行契约；candidate_keys_sha256 不在本表：
# 它与行内候选不自洽时由前置的行内自洽门（BV_RESULTS_ROW_INTEGRITY_BROKEN）拦截，候选被同步改写时
# 由 ordered_candidate_keys 一项拦截，故无独立分支。
_BV_ROW_FIELD_CODES = (
    ("step_id", "BV_RESULTS_STEP_ID_MISMATCH"),
    ("step_binding_sha256", "BV_RESULTS_BINDING_DRIFT"),
    ("item_id", "BV_RESULTS_ITEM_MISMATCH"),
    ("ordered_candidate_keys", "BV_RESULTS_CANDIDATE_MISMATCH"),
    ("candidate_count", "BV_RESULTS_CANDIDATE_COUNT_MISMATCH"),
)


def validate_reusable_bv_rows(prior_rows: list[dict], expected_steps: list[dict], recomputed: dict[str, list[str]]) -> dict[str, dict]:
    """P29-P0-4/P30-P0-3/P31-P0-1/P32-中优: 现场残留搜索结果的可复用性校验（纯函数，fail-closed）。

    只有同时满足下列条件的既有记录才可复用：行内候选摘要自洽、step 集合精确等于本次计划
    （拒绝重复与额外步骤）、`recomputed` 含该 step 的重算证据（缺证据即拒绝，不得当成零候选）、
    且**现场行与「冻结 step + 重算候选」重建的规范执行行逐字段相等**
    （step_id / step_binding_sha256 / item_id / ordered_candidate_keys / candidate_count；
    行内 candidate_keys_sha256 由前置的自洽门核验）。
    行内摘要与绑定摘要可被现场文件修改者同步重算，故仅靠它们不足以证明真实执行；
    任何违规直接退出——绝不把未经校验的现场结果静默折叠进正式证据。"""
    by_step: dict[str, dict] = {}
    for row in prior_rows:
        sid = row.get("step_id")
        if sid in by_step:
            sys.exit(f"BV_RESULTS_DUPLICATE_STEP: {sid}")
        if row.get("candidate_keys_sha256") != _canonical_sha(row.get("ordered_candidate_keys", [])):
            sys.exit(f"BV_RESULTS_ROW_INTEGRITY_BROKEN: {sid}")
        by_step[sid] = row
    expected: dict[str, dict] = {}
    for step in expected_steps:
        if step["step_id"] in expected:
            sys.exit(f"BV_RESULTS_DUPLICATE_STEP: {step['step_id']}")
        expected[step["step_id"]] = step
    extra = sorted(set(by_step) - set(expected))
    if extra:
        sys.exit(f"BV_RESULTS_UNEXPECTED_STEP: {extra[:5]}")
    for sid, step in expected.items():
        row = by_step.get(sid)
        if row is None:
            continue
        # P32-中优: 缺重算证据 ≠ 真实零候选——`recomputed` 缺 key 时不得把空列表当成独立证据放行
        if sid not in recomputed:
            sys.exit(f"BV_RESULTS_RECOMPUTE_MISSING: {sid}")
        want = canonical_exec_row(step, recomputed[sid])
        for field, code in _BV_ROW_FIELD_CODES:
            if row.get(field) != want[field]:
                sys.exit(f"{code}: {sid} ({field})")
    return by_step


def _trusted_one(logical: str, entry: dict, repo_root: Path, err: str):
    """P19-P0-1/P0-2: 单模块可信加载（TOCTOU 闭合）：唯一一次 read_bytes → 策略核验
    （raw_bytes / git_canonical_lf 归一化）→ compile(validated_bytes)+exec 注入新模块，
    绝不让 loader 二次打开源文件；执行失败安全恢复原 sys.modules 条目。"""
    import types
    path = Path(entry["path"])
    path = path.resolve() if path.is_absolute() else (repo_root / path).resolve()
    if not path.exists():
        sys.exit(f"{err}: {logical} (file missing)")
    validated_bytes = path.read_bytes()
    strategy = entry.get("strategy")
    if strategy == "raw_bytes":
        digest = hashlib.sha256(validated_bytes).hexdigest()
    elif strategy == "git_canonical_lf":
        digest = hashlib.sha256(validated_bytes.replace(b"\r\n", b"\n")).hexdigest()
    else:
        sys.exit(f"{err}: {logical} (unsupported strategy for trusted load: {strategy})")
    if digest != entry["sha256"]:
        sys.exit(f"{err}: {logical} (independent SHA mismatch)")
    mod_name = path.stem
    saved = sys.modules.get(mod_name)
    mod = types.ModuleType(mod_name)
    mod.__file__ = str(path)
    sys.modules[mod_name] = mod
    try:
        exec(compile(validated_bytes, str(path), "exec"), mod.__dict__)
    except BaseException:
        if saved is not None:
            sys.modules[mod_name] = saved
        else:
            sys.modules.pop(mod_name, None)
        raise
    return mod


def _trusted_chain(entries: dict, repo_root: Path, err: str):
    """P19-M-1: 两级信任链事务加载（p8_freeze → phase9a_manifest）；任一级失败恢复两级原缓存。"""
    dep_entry = entries.get("p8_freeze_py")
    if dep_entry is None or dep_entry.get("strategy") != "raw_bytes":
        sys.exit(f"{err}: p8_freeze_py (entry missing or strategy not raw_bytes)")
    dep_saved = sys.modules.get("p8_freeze")

    def _restore_dep() -> None:
        if dep_saved is not None:
            sys.modules["p8_freeze"] = dep_saved
        else:
            sys.modules.pop("p8_freeze", None)

    _trusted_one("p8_freeze_py", dep_entry, repo_root, err)
    helper_entry = entries.get("phase9a_manifest_py")
    if helper_entry is None or helper_entry.get("strategy") != "raw_bytes":
        _restore_dep()
        sys.exit(f"{err}: phase9a_manifest_py (entry missing or strategy not raw_bytes)")
    try:
        return _trusted_one("phase9a_manifest_py", helper_entry, repo_root, err)
    except BaseException:
        _restore_dep()
        raise


def _stage_gate(names: list[str]) -> None:
    manifest = json.loads((PG / "gold_manifest.json").read_text(encoding="utf-8"))
    if manifest["stage"] not in {"config_frozen", "code_frozen"}:
        sys.exit(f"NOT_STAGE_READY: {manifest['stage']}")
    # P19-P0-2: 两级可信加载（独立核验已冻结字节，TOCTOU 闭合），再由已核验 helper 校验调用方条目
    pm = _trusted_chain(manifest.get("entries", {}), REPO, "TRUST_CHAIN_NOT_FROZEN")
    pm.verify_frozen(PG / "gold_manifest.json", names, required_stage=None)


def _trusted_business(logical: str):
    """P20-P0-2: 业务模块可信加载——从冻结 manifest 取条目，_trusted_one 返回已验证字节的模块对象；
    调用方只使用返回对象，绝不再普通 import。"""
    manifest = json.loads((PG / "gold_manifest.json").read_text(encoding="utf-8"))
    entry = manifest.get("entries", {}).get(logical)
    if entry is None:
        sys.exit(f"TRUST_CHAIN_NOT_FROZEN: {logical} (entry missing)")
    return _trusted_one(logical, entry, REPO, "TRUST_CHAIN_NOT_FROZEN")


def execute_step(step: dict, results_file: Path, entrypoints: dict | None = None, corpus_sha_override: str | None = None) -> dict:
    _stage_gate(["gold_search_exec_py"])
    # CORPUS_SHA_MISMATCH 门：重算 kb_snapshot.db raw SHA（override 仅供测试）
    actual_corpus_sha = corpus_sha_override if corpus_sha_override is not None else hashlib.sha256((P8 / "kb_snapshot.db").read_bytes()).hexdigest()
    if step["corpus_snapshot_sha256"] != actual_corpus_sha:
        sys.exit(f"CORPUS_SHA_MISMATCH: {step['step_id']}")
    if step["step_id"] in _existing_step_ids(results_file):
        sys.exit(f"STEP_ALREADY_EXECUTED: {step['step_id']}")
    keys = _run_search(step, entrypoints)
    # P31-P0-1: 执行行与复用校验共用同一规范构造（含 step_binding 计划身份绑定，复用前由
    # validate_reusable_bv_rows 逐字段核验）
    row = canonical_exec_row(step, keys)
    # 原子追加：保留历史全部内容 + 新行（不得只写新行后 replace）
    results_file.parent.mkdir(parents=True, exist_ok=True)
    existing = results_file.read_text(encoding="utf-8") if results_file.exists() else ""
    tmp = results_file.with_name(results_file.name + ".tmp")
    tmp.write_text(existing + json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    os.replace(tmp, results_file)
    return row


def _search_gejue(step: dict) -> list[str]:
    """真实 API：retriever.pool_candidates S1 单策略（可复算）。P20-P0-2：可信加载已核验字节的 retriever。"""
    retriever = _trusted_business("retriever_py")
    hits = retriever.pool_candidates({"entrypoint": step["entrypoint"], "args": step["args"]}, strategies=("s1",), depth=step.get("top_n", 10))
    return [h["canonical_key"] for h in hits]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--plan-file", type=Path, required=True)
    parser.add_argument("--results-file", type=Path, required=True)
    parser.add_argument("--step-id", required=True)
    args = parser.parse_args()
    plan = json.loads(args.plan_file.read_text(encoding="utf-8"))
    step = next(s for p in plan["plans"] for s in p["steps"] if s["step_id"] == args.step_id)
    execute_step(step, args.results_file)


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: 冻结 search-exec → 测试转绿 → Commit**

```python
import sys
from pathlib import Path
sys.path.insert(0, "docs/phase8/marriage-capability")
sys.path.insert(0, "docs/phase9a/retrieval")
import phase9a_manifest as pm
PG = Path("docs/phase9a/gold")
pm.freeze(PG / "gold_manifest.json", {"gold_search_exec_py": (PG / "gold_search_exec.py", "git_canonical_lf")})
print("search-exec frozen")
```

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldSearchExec -q`
Expected: PASS。
```powershell
git add -- docs/phase9a/gold/gold_manifest.json docs/phase9a/gold/gold_search_exec.py tests/test_phase9a_gold.py
git diff --cached --name-only
git commit -m "feat(phase9a-gold): search executor frozen"
```

---

## Task 5: HN stratified sampler（gold_hn_sampler.py）

**Files:**
- Create: `docs/phase9a/gold/gold_hn_sampler.py`
- Test: `tests/test_phase9a_gold.py`

**输入 schema：**
```python
candidates: dict[str, list[str]]  # item_id -> list of canonical_key
seed: int
ratio: float
```

**输出 schema：**
```json
{"schema_version": "1.0", "seed": 20260814, "ratio": 0.2, "sampled": {"item_id": ["kb:...", ...]}, "not_sampled": {"item_id": ["kb:...", ...]}}
```

**失败状态：**
- `RATIO_OUT_OF_RANGE`
- `EMPTY_CANDIDATE_SET`
- `DETERMINISM_MISMATCH`（内部校验）

**纯函数算法（与 spec §6 逐字对齐）：**
1. 候选排序键：每 item 内 canonical_key 字典序排序
2. 分层维度：item_id
3. 每层最低：`floor(n_hn_i * ratio)`
4. 全局目标：`ceil(total_hn * ratio)`
5. 余数分配：按 item_id 字典序逐层 +1 直到 R 用尽或该层候选用尽
6. 回流语义：round-robin 保证每层配额 ≤ 池容量（某层达池上限后余量继续给后续层 +1），等价于规约的"缺口回流剩余层"
7. RNG：`random.Random(seed)` 全局单实例；每层内用该实例无放回抽取该层配额数

**生产入口（P23-P0-4：经独立冻结的可信 launcher；目标文件直接执行已禁用）：** `python docs/phase9a/gold/gold_launch.py gold_hn_sampler_py --proposals PATH --output PATH`

- [ ] **Step 1: 写失败测试**

```python
class TestGoldHNSampler:
    def test_vector_a_no_remainder(self):
        # 独立手工计算 oracle（非调用生产函数）：
        # pools: a=10, b=10, c=5 → total=25, target=ceil(25*0.2)=5；floors=2,2,1（和=5）→ 余数 0
        sampler = _load_module("gold_hn_sampler", "docs/phase9a/gold/gold_hn_sampler.py")
        candidates = {
            "item_a": [f"k{i:02d}" for i in range(10)],
            "item_b": [f"k{i:02d}" for i in range(10, 20)],
            "item_c": [f"k{i:02d}" for i in range(20, 25)],
        }
        result = sampler.sample_hn(candidates, seed=20260814, ratio=0.2)
        counts = {item: len(v) for item, v in result["sampled"].items()}
        assert counts == {"item_a": 2, "item_b": 2, "item_c": 1}
        for item, keys in result["sampled"].items():
            assert set(keys) <= set(candidates[item])
            assert keys == sorted(keys)

    def test_vector_b_remainder_round_robin(self):
        # pools: a=3, b=3, c=4 → total=10, target=ceil(10*0.2)=2；floors=0,0,0；余数 2
        # 逐层 +1（字典序）：item_a +1，item_b +1 → 配额 a=1,b=1,c=0
        # 错误实现（一次性把余数给第一层）会得出 a=2 —— 本测试将其拦截
        sampler = _load_module("gold_hn_sampler", "docs/phase9a/gold/gold_hn_sampler.py")
        candidates = {"item_a": ["a1", "a2", "a3"], "item_b": ["b1", "b2", "b3"], "item_c": ["c1", "c2", "c3", "c4"]}
        result = sampler.sample_hn(candidates, seed=20260814, ratio=0.2)
        counts = {item: len(v) for item, v in result["sampled"].items()}
        assert counts == {"item_a": 1, "item_b": 1, "item_c": 0}

    def test_vector_c_pool_cap_round_robin(self):
        # pools: a=1, b=5 → total=6, target=ceil(6*0.2)=2；floors=0,1；余数 1
        # round-robin：a +1（达到池上限 1）→ 配额 a=1,b=1
        sampler = _load_module("gold_hn_sampler", "docs/phase9a/gold/gold_hn_sampler.py")
        candidates = {"item_a": ["x"], "item_b": ["b1", "b2", "b3", "b4", "b5"]}
        result = sampler.sample_hn(candidates, seed=20260814, ratio=0.2)
        assert result["sampled"]["item_a"] == ["x"]
        assert len(result["sampled"]["item_b"]) == 1
        assert result["not_sampled"]["item_a"] == []
        assert len(result["not_sampled"]["item_b"]) == 4

    def test_deterministic_across_calls(self):
        sampler = _load_module("gold_hn_sampler", "docs/phase9a/gold/gold_hn_sampler.py")
        candidates = {"item_a": [f"k{i}" for i in range(10)], "item_b": [f"m{i}" for i in range(7)]}
        r1 = sampler.sample_hn(candidates, seed=20260814, ratio=0.2)
        r2 = sampler.sample_hn(candidates, seed=20260814, ratio=0.2)
        assert r1 == r2
```

- [ ] **Step 2: 运行确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldHNSampler -q`
Expected: FAIL。

- [ ] **Step 3: 实现 gold_hn_sampler.py**

```python
"""Phase 9A-Gold：hard negative 分层抽样器（可复算）。"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent.parent
PG = REPO / "docs" / "phase9a" / "gold"


def _compute_stratified_sample(candidates: dict[str, list[str]], seed: int, ratio: float) -> dict[str, list[str]]:
    if not 0 < ratio <= 1:
        sys.exit("RATIO_OUT_OF_RANGE")
    if not candidates or all(not v for v in candidates.values()):
        sys.exit("EMPTY_CANDIDATE_SET")
    sorted_items = sorted(candidates)
    pools = {item: sorted(set(candidates[item])) for item in sorted_items if candidates[item]}
    sorted_items = sorted(pools)
    total = sum(len(pools[item]) for item in sorted_items)
    target = math.ceil(total * ratio)
    quotas = {item: math.floor(len(pools[item]) * ratio) for item in sorted_items}
    remaining = target - sum(quotas.values())
    # 余数分配：item_id 字典序 round-robin 逐层 +1，直到余数用尽或全部层达池上限
    while remaining > 0:
        progressed = False
        for item in sorted_items:
            if remaining <= 0:
                break
            if quotas[item] < len(pools[item]):
                quotas[item] += 1
                remaining -= 1
                progressed = True
        if not progressed:
            sys.exit("EMPTY_CANDIDATE_SET: target exceeds total pool")
    # 抽样：全局单实例 RNG，按字典序逐层无放回抽取（round-robin 已保证 quota ≤ 池容量，无回流分支）
    rng = random.Random(seed)
    sampled = {}
    for item in sorted_items:
        sampled[item] = sorted(rng.sample(pools[item], quotas[item]))
    return sampled


def sample_hn(candidates: dict[str, list[str]], seed: int, ratio: float) -> dict:
    sampled = _compute_stratified_sample(candidates, seed, ratio)
    not_sampled = {}
    for item, pool in candidates.items():
        s = set(sampled.get(item, []))
        not_sampled[item] = sorted(k for k in sorted(set(pool)) if k not in s)
    return {
        "schema_version": "1.0",
        "seed": seed,
        "ratio": ratio,
        "sampled": sampled,
        "not_sampled": not_sampled,
    }


def sample_list_bytes(payload: dict) -> bytes:
    """P28-P0-2: 样本列表的规范化字节（单点定义；写盘与冻结共用同一份字节）。"""
    return (json.dumps(payload, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


def write_sample_list(payload: dict, path: Path) -> None:
    raw = sample_list_bytes(payload)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(raw)
    json.loads(tmp.read_text(encoding="utf-8"))
    os.replace(tmp, path)


def _main_impl(gd: Path, argv: list[str]) -> None:
    """P22-P0-3/P23-P0-5: 业务实现——由独立 launcher（gold_launch.py）调用；gd/argv 显式传入
    （--gold-dir 由 launcher 消费不进 argv；未篡改镜像命令不再因未知参数失败）。"""
    parser = argparse.ArgumentParser()
    parser.add_argument("--proposals", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=20260814)
    parser.add_argument("--ratio", type=float, default=0.2)
    args = parser.parse_args(argv)
    proposals = json.loads(args.proposals.read_text(encoding="utf-8"))
    candidates = {item_id: [hn["canonical_key"] for hn in item["hard_negatives"]] for item_id, item in proposals["items"].items()}
    payload = sample_hn(candidates, args.seed, args.ratio)
    write_sample_list(payload, args.output)


if __name__ == "__main__":
    # P23-P0-4: 直接执行已禁用——生产入口统一走独立冻结的 gold_launch.py：
    # python docs/phase9a/gold/gold_launch.py gold_hn_sampler_py --proposals PATH --output PATH
    sys.exit("DIRECT_EXECUTION_DISABLED: use gold_launch.py gold_hn_sampler_py --proposals PATH --output PATH")
```

- [ ] **Step 4: 冻结 HN sampler → 测试转绿 → Commit**

```python
import sys
from pathlib import Path
sys.path.insert(0, "docs/phase8/marriage-capability")
sys.path.insert(0, "docs/phase9a/retrieval")
import phase9a_manifest as pm
PG = Path("docs/phase9a/gold")
pm.freeze(PG / "gold_manifest.json", {"gold_hn_sampler_py": (PG / "gold_hn_sampler.py", "git_canonical_lf")})
print("HN sampler frozen")
```

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldHNSampler -q`
Expected: PASS。
```powershell
git add -- docs/phase9a/gold/gold_manifest.json docs/phase9a/gold/gold_hn_sampler.py tests/test_phase9a_gold.py
git diff --cached --name-only
git commit -m "feat(phase9a-gold): HN stratified sampler frozen"
```

---

## Task 6: packet/receipt publisher（gold_blind_packet_builder.py）

**Files:**
- Create: `docs/phase9a/gold/gold_blind_packet_builder.py`
- Test: `tests/test_phase9a_gold.py`

**输入 schema：**
```python
round_num: int
proposals: dict[str, dict]  # item_id -> {"positives": [...], "hard_negatives": [...], "status": "..."}
sampled_hn: dict[str, list[str]]  # item_id -> sampled canonical_keys for this round
confirmed_positives: list[tuple[str, str]]  # (item_id, canonical_key) pool for controls
fillers: dict[str, list[str]] | None  # item_id -> filler keys; None triggers default filler algorithm
seed: int
trigger_condition_met: bool  # r2/r3 only
```

**输出 schema：**
- `gold_blind_review_packet_rN.jsonl` 每行：`{"blind_id": "blind_r1_001", "item_id": "...", "canonical_key": "...", "document_text": "..."}`
- `gold_blind_packet_types_rN.json`（**类型 sidecar，A/发布器域，不交付 B**）：`{"round": 1, "types": {"blind_r1_001": "positive_proposal | hard_negative | positive_control | filler"}, "packet_sha256": "..."}`
- `BLIND_PACKET_RECEIPT_rN.json`：`{"packet_sha256": "...", "packet_lines": 120, "candidate_keys_sha256": "...", "types_sha256": "...", "round": 1}`

**失败状态：**
- `NOT_STAGE_READY`：阶段门未通过
- `R2_R3_TRIGGER_FALSE`：round_num>1 但 trigger_condition_met=False
- `NO_CONFIRMED_POSITIVE_FOR_CONTROL`：positive_control pool 为空
- `FILLER_POOL_EXHAUSTED`：某 item filler 候选不足
- `LABEL_RECEIPT_PACKET_MISMATCH` / `LABEL_RECEIPT_TYPES_UNBOUND` / `LABEL_BLIND_ID_COVERAGE_INCOMPLETE` / `LABEL_DUPLICATE_BLIND_ID` / `LABEL_NOT_FOUR_STATE` / `LABEL_NOTE_EMPTY`（`build_label_receipt_from_bytes` 门）

**纯函数算法：**
1. 阶段门（同 Task 3）
2. 若 round_num > 1 则断言 trigger_condition_met
3. 构建条目：
   - positive proposal 条目（类型标记仅内部，不写入 packet，写入 sidecar）
   - sampled_hn 条目
   - positive_control 条目：从 confirmed_positives 按 (item_id, canonical_key) 字典序排序；优先无放回；数量 = 该轮真实 HN 条数；不足时按序循环抽取并标记 reused
   - filler 条目：n_filler_i = ceil(max(n_positive_i, n_sampled_hn_i) * 0.5)；候选池 = `corpus_keys()`（从 kb_snapshot.db 全表 + classic_texts_freeze.json 枚举，真实 API 见实现）字典序排除已用 key；RNG = random.Random(20260815 + stable_hash(item_id))；无放回抽取
4. 全局打乱：random.Random(20260815 + round_num)
5. 分配 blind_id：`blind_r{N}_001` 起
6. 通过 gold_read_access 填充 document_text（**role=publisher，写独立日志 gold_access_log_publisher.jsonl，不得写 A 的 attestation 日志**）
7. 写 packet 文件（仅 4 字段，无类型泄露）+ 写类型 sidecar；计算 receipt（含 types_sha256）

**本文件首冻版必须同时包含**（供 Task 12 使用，append-only manifest 禁后续追加改 SHA）：`build_label_receipt_from_bytes` + 路径包装 `build_label_receipt`（纯字节派生：被验证 packet receipt 的类型摘要绑定进 label receipt；拒绝重复 blind_id/未知 label/空 note/覆盖不全，见 §Task 12 说明）、`check_r2_trigger`、`check_r3_trigger`、`validate_bv_labels`（P12-P0-2：publisher/READY/BLOCKED 共用的 BV 完整性 validator）。

**生产入口：** `gold_blind_packet_builder.py publish --round N --proposals PATH --sampled-hn PATH --controls-json PATH --out-dir DIR`

- [ ] **Step 1: 写失败测试**

```python
class TestGoldBlindPacketBuilder:
    def test_stable_hash_golden_value(self):
        builder = _load_module("gold_blind_packet_builder", "docs/phase9a/gold/gold_blind_packet_builder.py")
        expected = int.from_bytes(hashlib.sha256("mingli_ftb_0002#k4".encode("utf-8")).digest()[:8], "big")
        assert builder.stable_hash("mingli_ftb_0002#k4") == expected

    def test_r2_trigger_fail_closed(self):
        builder = _load_module("gold_blind_packet_builder", "docs/phase9a/gold/gold_blind_packet_builder.py")
        try:
            builder.build_packet(round_num=2, proposals={}, sampled_hn={}, confirmed_positives=[], seed=20260816, trigger_condition_met=False)
            raised = False
        except SystemExit:
            raised = True
        assert raised

    def test_packet_no_type_leak_and_sidecar(self, tmp_path):
        builder = _load_module("gold_blind_packet_builder", "docs/phase9a/gold/gold_blind_packet_builder.py")
        packet, types = builder.build_packet(
            round_num=1,
            proposals={"i1": {"positives": [{"canonical_key": "kb:p:1"}], "hard_negatives": [{"canonical_key": "kb:h:1"}]}},
            sampled_hn={"i1": ["kb:h:1"]},
            confirmed_positives=[("i0", "kb:p:0")],
            seed=20260815,
            read_corpus=lambda key: f"text of {key}",
            all_keys=[f"kb:f:{i}" for i in range(100)],
        )
        for row in packet:
            assert set(row) == {"blind_id", "item_id", "canonical_key", "document_text"}
        # sidecar 覆盖全部 blind_id 且类型合法；per-blind-id 元数据对象含 source_positive_ref / reused / round
        assert set(types) == {row["blind_id"] for row in packet}
        assert set(t["proposal_type"] for t in types.values()) <= {"positive_proposal", "hard_negative", "positive_control", "filler"}
        for meta in types.values():
            if meta["proposal_type"] == "positive_control":
                assert meta["source_positive_ref"]
                assert isinstance(meta["reused"], bool)
            else:
                assert meta["source_positive_ref"] is None
                assert meta["reused"] is None

    def test_label_receipt_hardening(self, tmp_path):
        builder = _load_module("gold_blind_packet_builder", "docs/phase9a/gold/gold_blind_packet_builder.py")
        packet_path = tmp_path / "packet.jsonl"
        packet_path.write_text(
            json.dumps({"blind_id": "b1", "item_id": "i1", "canonical_key": "k1", "document_text": "t1"}) + "\n"
            + json.dumps({"blind_id": "b2", "item_id": "i2", "canonical_key": "k2", "document_text": "t2"}) + "\n",
            encoding="utf-8")
        packet_sha = hashlib.sha256(packet_path.read_bytes()).hexdigest()
        types_raw = b'{"round": 1, "types": {}, "packet_sha256": "' + packet_sha.encode("utf-8") + b'"}\n'
        packet_receipt = {"packet_sha256": packet_sha, "types_sha256": hashlib.sha256(types_raw).hexdigest()}
        ok_labels = tmp_path / "ok.jsonl"
        ok_labels.write_text(
            json.dumps({"blind_id": "b1", "label": "relevant", "note": "n"}) + "\n"
            + json.dumps({"blind_id": "b2", "label": "irrelevant", "note": "n"}) + "\n", encoding="utf-8")
        receipt = builder.build_label_receipt(ok_labels, packet_path, packet_receipt, round_num=1)
        assert receipt["blind_id_set_sha256"] == hashlib.sha256(
            json.dumps(["b1", "b2"], ensure_ascii=False).encode("utf-8") + b"\n").hexdigest()
        # P29-P0-1: 类型摘要必须绑定进 receipt（否则 unblind 侧 TYPES_SHA_MISMATCH 必然触发）
        assert receipt["types_sha256"] == packet_receipt["types_sha256"]
        # packet receipt 缺 types_sha256 → fail-closed（不得派生无类型绑定的 receipt）
        with pytest.raises(SystemExit, match="LABEL_RECEIPT_TYPES_UNBOUND"):
            builder.build_label_receipt(ok_labels, packet_path, {"packet_sha256": packet_sha}, round_num=1)
        # 重复 blind_id → fail
        dup = tmp_path / "dup.jsonl"
        dup.write_text(json.dumps({"blind_id": "b1", "label": "relevant", "note": "n"}) + "\n"
                       + json.dumps({"blind_id": "b1", "label": "irrelevant", "note": "n"}) + "\n", encoding="utf-8")
        with pytest.raises(SystemExit):
            builder.build_label_receipt(dup, packet_path, packet_receipt, round_num=1)
        # 未知 label → fail
        bad = tmp_path / "bad.jsonl"
        bad.write_text(json.dumps({"blind_id": "b1", "label": "maybe", "note": "n"}) + "\n"
                       + json.dumps({"blind_id": "b2", "label": "relevant", "note": "n"}) + "\n", encoding="utf-8")
        with pytest.raises(SystemExit):
            builder.build_label_receipt(bad, packet_path, packet_receipt, round_num=1)
        # 空 note → fail
        nonote = tmp_path / "nonote.jsonl"
        nonote.write_text(json.dumps({"blind_id": "b1", "label": "relevant", "note": ""}) + "\n"
                          + json.dumps({"blind_id": "b2", "label": "relevant", "note": "n"}) + "\n", encoding="utf-8")
        with pytest.raises(SystemExit):
            builder.build_label_receipt(nonote, packet_path, packet_receipt, round_num=1)

    def test_r2_r3_triggers(self):
        builder = _load_module("gold_blind_packet_builder", "docs/phase9a/gold/gold_blind_packet_builder.py")
        clean_map = {"map": {"b1": {"proposal_type": "hard_negative", "derived": "confirmed"}}}
        assert builder.check_r2_trigger(clean_map) is False
        dirty_map = {"map": {"b1": {"proposal_type": "hard_negative", "derived": "rejected"}}}
        assert builder.check_r2_trigger(dirty_map) is True
        r2_map = {"map": {"b1": {"proposal_type": "hard_negative", "item_id": "i1", "canonical_key": "k", "derived": "rejected"}}}
        assert builder.check_r3_trigger(r2_map, {}) is False
        assert builder.check_r3_trigger(r2_map, {"i1@k": {"replacement_ref": "i1@k2", "trace_step_refs": []}}) is False
        assert builder.check_r3_trigger(r2_map, {"i1@k": {"replacement_ref": "i1@k2", "trace_step_refs": ["s1@k2"]}}) is True

    def test_validate_bv_labels_shared_validator(self):
        # P12-P0-2: publisher/READY/BLOCKED 共用的 BV 完整性 validator 单元测试
        builder = _load_module("gold_blind_packet_builder", "docs/phase9a/gold/gold_blind_packet_builder.py")
        packets = [{"step_id": "i1_bv1", "item_id": "i1", "canonical_key": "k1", "document_text": "完整条文正文内容"}]
        ok = [{"step_id": "i1_bv1", "item_id": "i1", "canonical_key": "k1", "verification_label": "relevant", "note": "n", "evidence_quote": "条文正文"}]
        builder.validate_bv_labels(packets, ok)
        # 重复三元组 → fail
        with pytest.raises(SystemExit, match="BV_LABEL_DUPLICATE_TRIPLE"):
            builder.validate_bv_labels(packets, ok + ok)
        # quote 非 packet 文本子串 → fail
        bad_quote = [{"step_id": "i1_bv1", "item_id": "i1", "canonical_key": "k1", "verification_label": "relevant", "note": "n", "evidence_quote": "不存在的文本"}]
        with pytest.raises(SystemExit, match="BV_LABEL_EVIDENCE_QUOTE_NOT_IN_DOCUMENT"):
            builder.validate_bv_labels(packets, bad_quote)
        # relevant 无 quote → fail
        no_quote = [{"step_id": "i1_bv1", "item_id": "i1", "canonical_key": "k1", "verification_label": "relevant", "note": "n"}]
        with pytest.raises(SystemExit, match="BV_LABEL_EVIDENCE_QUOTE_MISSING"):
            builder.validate_bv_labels(packets, no_quote)
        # 覆盖不相等 → fail
        with pytest.raises(SystemExit, match="BV_LABEL_COVERAGE_INCOMPLETE"):
            builder.validate_bv_labels(packets, [])
        # P13-M-1: packet 重复三元组 → fail（不静默折叠）；labels 无重复，确保先命中 packet 检查
        with pytest.raises(SystemExit, match="BV_PACKET_DUPLICATE_TRIPLE"):
            builder.validate_bv_labels(packets + packets, ok)
        # 非四态 → fail；空 note → fail
        bad_label = [{"step_id": "i1_bv1", "item_id": "i1", "canonical_key": "k1", "verification_label": "maybe", "note": "n"}]
        with pytest.raises(SystemExit, match="BV_LABEL_NOT_FOUR_STATE"):
            builder.validate_bv_labels(packets, bad_label)
        empty_note = [{"step_id": "i1_bv1", "item_id": "i1", "canonical_key": "k1", "verification_label": "irrelevant", "note": ""}]
        with pytest.raises(SystemExit, match="BV_LABEL_NOTE_EMPTY"):
            builder.validate_bv_labels(packets, empty_note)
```

- [ ] **Step 2: 运行确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldBlindPacketBuilder -q`
Expected: FAIL。

- [ ] **Step 3: 实现 gold_blind_packet_builder.py（含 Task 12 的 `build_label_receipt_from_bytes` / `build_label_receipt` / `check_r2_trigger` / `check_r3_trigger` 一并写入，避免后续 SHA 漂移）**

```python
"""Phase 9A-Gold：混合盲审包与 receipt 发布器。"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent.parent
P9 = REPO / "docs" / "phase9a" / "retrieval"
P8 = REPO / "docs" / "phase8" / "marriage-capability"
PG = REPO / "docs" / "phase9a" / "gold"


def stable_hash(item_id: str) -> int:
    return int.from_bytes(hashlib.sha256(item_id.encode("utf-8")).digest()[:8], "big")


def _canonical_sha(keys: list[str]) -> str:
    payload = json.dumps(sorted(set(keys)), ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"
    return hashlib.sha256(payload).hexdigest()


def _select_controls(confirmed_positives: list[tuple[str, str]], n: int) -> list[tuple[str, str, bool]]:
    """返回 (item_id, canonical_key, reused)。优先无放回，不足按序循环。"""
    pool = sorted(set(confirmed_positives))
    if not pool and n > 0:
        sys.exit("NO_CONFIRMED_POSITIVE_FOR_CONTROL")
    out = []
    used = 0
    while len(out) < n:
        idx = len(out) % len(pool)
        out.append((pool[idx][0], pool[idx][1], used >= len(pool)))
        used += 1
    return out


def _select_fillers(item_id: str, used_keys: set[str], all_keys: list[str], n: int) -> list[str]:
    pool = [k for k in sorted(set(all_keys)) if k not in used_keys]
    if len(pool) < n:
        sys.exit(f"FILLER_POOL_EXHAUSTED: {item_id} need {n} have {len(pool)}")
    rng = random.Random(20260815 + stable_hash(item_id))
    return sorted(rng.sample(pool, n))


def _trusted_one(logical: str, entry: dict, repo_root: Path, err: str):
    """P19-P0-1/P0-2: 单模块可信加载（TOCTOU 闭合）：唯一一次 read_bytes → 策略核验
    （raw_bytes / git_canonical_lf 归一化）→ compile(validated_bytes)+exec 注入新模块，
    绝不让 loader 二次打开源文件；执行失败安全恢复原 sys.modules 条目。"""
    import types
    path = Path(entry["path"])
    path = path.resolve() if path.is_absolute() else (repo_root / path).resolve()
    if not path.exists():
        sys.exit(f"{err}: {logical} (file missing)")
    validated_bytes = path.read_bytes()
    strategy = entry.get("strategy")
    if strategy == "raw_bytes":
        digest = hashlib.sha256(validated_bytes).hexdigest()
    elif strategy == "git_canonical_lf":
        digest = hashlib.sha256(validated_bytes.replace(b"\r\n", b"\n")).hexdigest()
    else:
        sys.exit(f"{err}: {logical} (unsupported strategy for trusted load: {strategy})")
    if digest != entry["sha256"]:
        sys.exit(f"{err}: {logical} (independent SHA mismatch)")
    mod_name = path.stem
    saved = sys.modules.get(mod_name)
    mod = types.ModuleType(mod_name)
    mod.__file__ = str(path)
    sys.modules[mod_name] = mod
    try:
        exec(compile(validated_bytes, str(path), "exec"), mod.__dict__)
    except BaseException:
        if saved is not None:
            sys.modules[mod_name] = saved
        else:
            sys.modules.pop(mod_name, None)
        raise
    return mod


def _trusted_chain(entries: dict, repo_root: Path, err: str):
    """P19-M-1: 两级信任链事务加载（p8_freeze → phase9a_manifest）；任一级失败恢复两级原缓存。"""
    dep_entry = entries.get("p8_freeze_py")
    if dep_entry is None or dep_entry.get("strategy") != "raw_bytes":
        sys.exit(f"{err}: p8_freeze_py (entry missing or strategy not raw_bytes)")
    dep_saved = sys.modules.get("p8_freeze")

    def _restore_dep() -> None:
        if dep_saved is not None:
            sys.modules["p8_freeze"] = dep_saved
        else:
            sys.modules.pop("p8_freeze", None)

    _trusted_one("p8_freeze_py", dep_entry, repo_root, err)
    helper_entry = entries.get("phase9a_manifest_py")
    if helper_entry is None or helper_entry.get("strategy") != "raw_bytes":
        _restore_dep()
        sys.exit(f"{err}: phase9a_manifest_py (entry missing or strategy not raw_bytes)")
    try:
        return _trusted_one("phase9a_manifest_py", helper_entry, repo_root, err)
    except BaseException:
        _restore_dep()
        raise


def _stage_gate(names: list[str]) -> None:
    manifest = json.loads((PG / "gold_manifest.json").read_text(encoding="utf-8"))
    if manifest["stage"] not in {"config_frozen", "code_frozen"}:
        sys.exit(f"NOT_STAGE_READY: {manifest['stage']}")
    # P19-P0-2: 两级可信加载（独立核验已冻结字节，TOCTOU 闭合），再由已核验 helper 校验调用方条目
    pm = _trusted_chain(manifest.get("entries", {}), REPO, "TRUST_CHAIN_NOT_FROZEN")
    pm.verify_frozen(PG / "gold_manifest.json", names, required_stage=None)


def _trusted_business(logical: str):
    """P20-P0-2: 业务模块可信加载——从冻结 manifest 取条目，_trusted_one 返回已验证字节的模块对象；
    调用方只使用返回对象，绝不再普通 import。"""
    manifest = json.loads((PG / "gold_manifest.json").read_text(encoding="utf-8"))
    entry = manifest.get("entries", {}).get(logical)
    if entry is None:
        sys.exit(f"TRUST_CHAIN_NOT_FROZEN: {logical} (entry missing)")
    return _trusted_one(logical, entry, REPO, "TRUST_CHAIN_NOT_FROZEN")


_CORPUS_IDENTITY: tuple | None = None


def _verify_corpus_inputs() -> None:
    """P21-P0-2/P22-P0-4: 语料依赖校验（与 read_access 同逻辑，各自内联）：缓存绑定身份三元组
    （manifest SHA、DB digest、classic digest），digest 每次重算比对；身份未变仅跳过 git blob 逐文件核验。"""
    global _CORPUS_IDENTITY
    import subprocess
    manifest_raw = (PG / "gold_manifest.json").read_bytes()
    manifest_sha = hashlib.sha256(manifest_raw).hexdigest()
    manifest = json.loads(manifest_raw.decode("utf-8"))
    entry = manifest.get("entries", {}).get("p8_corpus_db")
    if entry is None:
        sys.exit("CORPUS_INPUT_NOT_FROZEN: p8_corpus_db")
    db_path = Path(entry["path"])
    db_path = db_path.resolve() if db_path.is_absolute() else (REPO / db_path).resolve()
    if not db_path.exists():
        sys.exit("CORPUS_DB_DRIFT: p8_corpus_db (file missing)")
    db_digest = hashlib.sha256(db_path.read_bytes()).hexdigest()
    if db_digest != entry["sha256"]:
        sys.exit("CORPUS_DB_DRIFT: p8_corpus_db")
    # P23-语料门: upstream_inputs_sha.json 自身按 Gold manifest 冻结条目核验字节
    # （防协调篡改 upstream 记录 + classic freeze 绕过比较）
    up_entry = manifest.get("entries", {}).get("upstream_inputs_sha")
    if up_entry is None or up_entry.get("strategy") != "json_canonical":
        sys.exit("CORPUS_INPUT_NOT_FROZEN: upstream_inputs_sha (entry missing or unexpected strategy)")
    up_path = Path(up_entry["path"])
    up_path = up_path.resolve() if up_path.is_absolute() else (REPO / up_path).resolve()
    if not up_path.exists():
        sys.exit("CORPUS_INPUT_NOT_FROZEN: upstream_inputs_sha")
    up_raw = up_path.read_bytes()
    up = json.loads(up_raw.decode("utf-8"))
    up_canonical = json.dumps(up, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n"
    if hashlib.sha256(up_canonical.encode("utf-8")).hexdigest() != up_entry["sha256"]:
        sys.exit("UPSTREAM_INPUTS_SHA_DRIFT: upstream_inputs_sha.json (bytes vs frozen entry)")
    classic_raw = (P8 / "classic_texts_freeze.json").read_bytes()
    classic_digest = hashlib.sha256(classic_raw).hexdigest()
    if classic_digest != up.get("classic_texts_freeze_sha256"):
        sys.exit("CLASSIC_FREEZE_DRIFT: classic_texts_freeze.json")
    identity = (manifest_sha, db_digest, classic_digest)
    if _CORPUS_IDENTITY == identity:
        return
    freeze = json.loads(classic_raw.decode("utf-8"))
    for f in freeze["files"]:
        proc = subprocess.run(["git", "-C", str(REPO), "rev-parse", f"{f['commit']}:{f['path']}"], capture_output=True)
        if proc.returncode != 0 or proc.stdout.decode().strip() != f["blob_sha"]:
            sys.exit(f"CLASSIC_BLOB_IDENTITY_MISMATCH: {f['path']}")
    _CORPUS_IDENTITY = identity


def corpus_keys() -> list[str]:
    """冻结语料全量 canonical_key（真实 API：kb_snapshot.db 全表 + classic_texts_freeze.json 枚举）。"""
    import sqlite3
    # P21-P0-2: 语料依赖首次使用前完整校验（filler 构造不得消耗漂移语料）
    _verify_corpus_inputs()
    # P20-P0-2: 可信加载已核验字节的 retriever（不再普通 import）
    retriever = _trusted_business("retriever_py")
    keys = []
    conn = sqlite3.connect((P8 / "kb_snapshot.db").resolve().as_uri() + "?mode=ro", uri=True)
    try:
        for table in ("gejue", "shensha", "shishen_combos", "nayin", "bingyao", "xiangyi"):
            keys += [retriever.canonical_key("kb", table, row[0]) for row in conn.execute(f"SELECT id FROM {table}").fetchall()]
    finally:
        conn.close()
    freeze = json.loads((P8 / "classic_texts_freeze.json").read_text(encoding="utf-8"))
    for f in freeze["files"]:
        if "quarantine" in f["path"]:
            continue
        n = len(retriever._parse_frozen(f["path"], f["commit"]))
        keys += [retriever.canonical_key("classic", f["path"], i + 1, "?") for i in range(n)]
    return sorted(set(keys))


def build_packet(
    round_num: int,
    proposals: dict[str, dict],
    sampled_hn: dict[str, list[str]],
    confirmed_positives: list[tuple[str, str]],
    seed: int,
    trigger_condition_met: bool = True,
    read_corpus: callable | None = None,
    all_keys: list[str] | None = None,
) -> tuple[list[dict], dict[str, dict]]:
    """返回 (packet_rows, types)：types 为 blind_id → 元数据对象（写 sidecar，不写入 packet）。
    r1 的 confirmed_positives 必须为空列表；r2/r3 的 confirmed_positives 只能来自前序轮次 unblind map 中
    proposal_type == "positive_proposal" 且 derived == "confirmed" 的条目。
    """
    if round_num > 1 and not trigger_condition_met:
        sys.exit("R2_R3_TRIGGER_FALSE")
    if read_corpus is None:
        _stage_gate(["gold_blind_packet_builder_py"])
    read_fn = read_corpus or _default_read_corpus
    keys_source = all_keys if all_keys is not None else corpus_keys()
    internal_entries = []  # (item_id, canonical_key, internal_type, source_positive_ref, reused)
    for item_id in sorted(proposals):
        item = proposals[item_id]
        used = set()
        pos = item.get("positives", [])
        hn = sampled_hn.get(item_id, [])
        for p in pos:
            internal_entries.append((item_id, p["canonical_key"], "positive_proposal", None, None))
            used.add(p["canonical_key"])
        for k in hn:
            internal_entries.append((item_id, k, "hard_negative", None, None))
            used.add(k)
        n_filler = math.ceil(max(len(pos), len(hn)) * 0.5)
        fillers = _select_fillers(item_id, used, keys_source, n_filler)
        for k in fillers:
            internal_entries.append((item_id, k, "filler", None, None))
    n_hn = sum(len(v) for v in sampled_hn.values())
    if round_num == 1:
        # P0-4: r1 不放 positive controls（避免未确认正例污染）
        controls = []
    else:
        # r2/r3 只使用已确认 positive controls
        controls = _select_controls(confirmed_positives, n_hn)
    for item_id, key, reused in controls:
        source_ref = f"{item_id}@{key}"
        internal_entries.append((item_id, key, "positive_control", source_ref, reused))
    # 全局打乱（轮次派生 seed）
    rng = random.Random(20260815 + round_num)
    shuffled = internal_entries[:]
    rng.shuffle(shuffled)
    packet, types = [], {}
    for idx, (item_id, key, internal_type, source_ref, reused) in enumerate(shuffled, start=1):
        blind_id = f"blind_r{round_num}_{idx:03d}"
        packet.append({
            "blind_id": blind_id,
            "item_id": item_id,
            "canonical_key": key,
            "document_text": read_fn(key),
        })
        types[blind_id] = {
            "proposal_type": internal_type,
            "source_positive_ref": source_ref,
            "reused": reused,
            "round": round_num,
        }
    return packet, types


def packet_bytes(packet: list[dict]) -> bytes:
    """P28-P0-2: packet 的规范化字节（单点定义；写盘与 receipt 派生共用同一份字节）。"""
    return "".join(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n" for row in packet).encode("utf-8")


def types_sidecar_bytes(packet_raw: bytes, types: dict[str, dict], round_num: int) -> bytes:
    """P28-P0-2: 类型 sidecar 字节——packet_sha256 直接由传入的 packet 字节计算（不重读磁盘）。"""
    payload = {"round": round_num, "types": types, "packet_sha256": hashlib.sha256(packet_raw).hexdigest()}
    return (json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode("utf-8")


def packet_receipt_from_bytes(packet_raw: bytes, types_raw: bytes) -> dict:
    """P28-P0-2: receipt 由「即将被冻结的同一份字节」派生——被验证的字节 == 被冻结的字节 == receipt 绑定字节。"""
    packet_rows = [json.loads(l) for l in packet_raw.decode("utf-8").splitlines() if l.strip()]
    return {
        "packet_sha256": hashlib.sha256(packet_raw).hexdigest(),
        "packet_lines": len(packet_rows),
        "candidate_keys_sha256": _canonical_sha([r["canonical_key"] for r in packet_rows]),
        "types_sha256": hashlib.sha256(types_raw).hexdigest(),
    }


def receipt_bytes(receipt: dict) -> bytes:
    """P28-P0-2/中优2: receipt 的规范化字节（与 _atomic_write_json 同口径：indent=1 + sort_keys + 尾换行）。"""
    return (json.dumps(receipt, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode("utf-8")


def write_packet(packet: list[dict], path: Path) -> None:
    path.write_bytes(packet_bytes(packet))


def write_types_sidecar(packet: list[dict], types: dict[str, dict], round_num: int, path: Path) -> str:
    """写类型 sidecar（A/发布器域）；返回 sidecar SHA。"""
    raw = types_sidecar_bytes(packet_bytes(packet), types, round_num)
    path.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def build_packet_receipt(packet_path: Path, types_path: Path) -> dict:
    """基于已落盘文件计算 receipt（避免内存重算与实际字节不一致）。"""
    return packet_receipt_from_bytes(packet_path.read_bytes(), types_path.read_bytes())


VALID_LABELS = {"relevant", "partially_relevant", "irrelevant", "uncertain"}


def build_label_receipt_from_bytes(labels_raw: bytes, packet_raw: bytes, packet_receipt: dict, round_num: int) -> dict:
    """P29-P0-1: label receipt 的唯一派生入口（纯字节消费，不重开磁盘）。

    除原有的重复 blind_id / 未知 label / 空 note / 覆盖不全校验外，必须把**已验证 packet receipt
    的类型摘要**绑定进 label receipt（`types_sha256`）——否则 unblind 侧的 `TYPES_SHA_MISMATCH`
    在任何 r1 合法输入下都必然触发（旧实现缺该字段）。packet 字节与 packet receipt 的 SHA 绑定
    也在本函数内闭合，避免把校验责任推给调用方（fail-closed：`LABEL_RECEIPT_TYPES_UNBOUND`）。"""
    bound_types_sha = (packet_receipt or {}).get("types_sha256")
    if not bound_types_sha:
        sys.exit("LABEL_RECEIPT_TYPES_UNBOUND")
    packet_sha = hashlib.sha256(packet_raw).hexdigest()
    if packet_receipt.get("packet_sha256") != packet_sha:
        sys.exit("LABEL_RECEIPT_PACKET_MISMATCH")
    labels = [json.loads(l) for l in labels_raw.decode("utf-8").splitlines() if l.strip()]
    packets = [json.loads(l) for l in packet_raw.decode("utf-8").splitlines() if l.strip()]
    label_ids = [r["blind_id"] for r in labels]
    if len(label_ids) != len(set(label_ids)):
        sys.exit("LABEL_DUPLICATE_BLIND_ID")
    for r in labels:
        if r.get("label") not in VALID_LABELS:
            sys.exit(f"LABEL_NOT_FOUR_STATE: {r.get('label')}")
        if not r.get("note"):
            sys.exit(f"LABEL_NOTE_EMPTY: {r['blind_id']}")
    if set(label_ids) != {r["blind_id"] for r in packets}:
        sys.exit("LABEL_BLIND_ID_COVERAGE_INCOMPLETE")
    return {
        "round": round_num,
        "label_sha256": hashlib.sha256(labels_raw).hexdigest(),
        "packet_sha256": packet_sha,
        "types_sha256": bound_types_sha,
        "label_lines": len(labels),
        "packet_lines": len(packets),
        "blind_id_set_sha256": hashlib.sha256(
            json.dumps(sorted(label_ids), ensure_ascii=False).encode("utf-8") + b"\n").hexdigest(),
    }


def build_label_receipt(labels_path: Path, packet_path: Path, packet_receipt: dict, round_num: int) -> dict:
    """路径包装（离线复算/单元测试用）：每次调用各读一次；生产链一律走 from_bytes 单读版本。"""
    return build_label_receipt_from_bytes(labels_path.read_bytes(), packet_path.read_bytes(), packet_receipt, round_num)


def check_r2_trigger(r1_unblind_map: dict) -> bool:
    """r2 触发：r1 抽查的 hard_negative 中存在 rejected/uncertain。"""
    return any(
        e["proposal_type"] == "hard_negative" and e["derived"] in {"rejected", "uncertain"}
        for e in r1_unblind_map["map"].values()
    )


def validate_bv_labels(packet_rows: list[dict], label_rows: list[dict]) -> None:
    """P12-P0-2: BV 完整性 validator（纯函数）：publisher/READY/BLOCKED 三路径共用同一实现。
    拒绝重复三元组；label 集合与 packet 候选集合精确相等；四态枚举；note 非空；
    relevant/partially_relevant 必须有 evidence_quote 且是 packet document_text 子串（冻结 packet，非实时语料）。"""
    label_keys = []
    for r in label_rows:
        key = (r["step_id"], r["item_id"], r["canonical_key"])
        if key in label_keys:
            sys.exit(f"BV_LABEL_DUPLICATE_TRIPLE: {key}")
        label_keys.append(key)
    # P13-M-1: 同时拒绝 packet 重复三元组（不再静默折叠 set）
    packet_keys = []
    for r in packet_rows:
        key = (r["step_id"], r["item_id"], r["canonical_key"])
        if key in packet_keys:
            sys.exit(f"BV_PACKET_DUPLICATE_TRIPLE: {key}")
        packet_keys.append(key)
    if set(label_keys) != set(packet_keys):
        sys.exit(f"BV_LABEL_COVERAGE_INCOMPLETE: missing={sorted(set(packet_keys) - set(label_keys))} extra={sorted(set(label_keys) - set(packet_keys))}")
    packet_by_key = {(r["step_id"], r["item_id"], r["canonical_key"]): r["document_text"] for r in packet_rows}
    for r in label_rows:
        if r.get("verification_label") not in VALID_LABELS:
            sys.exit(f"BV_LABEL_NOT_FOUR_STATE: {r.get('verification_label')}")
        if not r.get("note"):
            sys.exit(f"BV_LABEL_NOTE_EMPTY: {r.get('item_id')} {r.get('canonical_key')}")
        if r["verification_label"] in {"relevant", "partially_relevant"}:
            quote = r.get("evidence_quote")
            if not quote:
                sys.exit(f"BV_LABEL_EVIDENCE_QUOTE_MISSING: {r.get('item_id')} {r.get('canonical_key')}")
            key = (r["step_id"], r["item_id"], r["canonical_key"])
            if quote not in packet_by_key[key]:
                sys.exit(f"BV_LABEL_EVIDENCE_QUOTE_NOT_IN_DOCUMENT: {r.get('item_id')} {r.get('canonical_key')}")


def check_r3_trigger(r2_unblind_map: dict, hn_replacements: dict[str, dict]) -> bool:
    """r3 触发：扩审后存在 rejected HN，且该 HN 在 replacement map 中有有效替换（附 trace_step_refs）。"""
    for e in r2_unblind_map["map"].values():
        if e["proposal_type"] == "hard_negative" and e["derived"] == "rejected":
            ref = f"{e['item_id']}@{e['canonical_key']}"
            repl = hn_replacements.get(ref)
            if repl and repl.get("trace_step_refs"):
                return True
    return False


def parse_r3_replacements(raw: bytes) -> dict[str, dict]:
    """P28-P0-3: 从已验证字节解析 + 校验 replacement map（纯函数，不触碰磁盘）。
    producer 据此实现「单次读取 → 校验 → 用同一份字节冻结 → 之后只消费该字节」。"""
    data = json.loads(raw.decode("utf-8"))
    if data.get("schema_version") != "1.0":
        sys.exit("R3_REPLACEMENT_SCHEMA_MISMATCH")
    out = {}
    for repl in data.get("replacements", []):
        orig = repl.get("original_hn_ref")
        if not orig or "@" not in orig:
            sys.exit(f"R3_REPLACEMENT_INVALID_REF: {orig}")
        trace = repl.get("trace_step_refs", [])
        if not trace or not all("@" in t for t in trace):
            sys.exit(f"R3_REPLACEMENT_MISSING_TRACE: {orig}")
        out[orig] = repl
    return out


def build_r3_replacements(replacements_path: Path) -> dict[str, dict]:
    """读取 gold_hn_replacement_map.json；返回 original_hn_ref -> replacement dict，并校验 trace_step_refs。"""
    if not replacements_path.exists():
        return {}
    return parse_r3_replacements(replacements_path.read_bytes())


def _default_read_corpus(key: str) -> str:
    """机械发布器：role=publisher，写独立日志，不污染 A attestation。P20-P0-2：可信加载已核验字节的 gold_read_access。"""
    ra = _trusted_business("gold_read_access_py")
    return ra.read_corpus(key, role="publisher", log_path=PG / "gold_access_log_publisher.jsonl")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--round", type=int, required=True)
    parser.add_argument("--proposals", type=Path, required=True)
    parser.add_argument("--sampled-hn", type=Path, required=True)
    parser.add_argument("--confirmed-positives", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--trigger", action="store_true")
    args = parser.parse_args()
    proposals = json.loads(args.proposals.read_text(encoding="utf-8"))["items"]
    sampled_hn = json.loads(args.sampled_hn.read_text(encoding="utf-8"))["sampled"]
    controls = json.loads(args.confirmed_positives.read_text(encoding="utf-8"))
    packet, types = build_packet(args.round, proposals, sampled_hn, controls, seed=20260815, trigger_condition_met=args.trigger)
    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    packet_path = out_dir / f"gold_blind_review_packet_r{args.round}.jsonl"
    types_path = out_dir / f"gold_blind_packet_types_r{args.round}.json"
    write_packet(packet, packet_path)
    write_types_sidecar(packet, types, args.round, types_path)
    receipt = build_packet_receipt(packet_path, types_path)
    receipt["round"] = args.round
    (out_dir / f"BLIND_PACKET_RECEIPT_r{args.round}.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: 冻结 packet builder → 测试转绿 → Commit**

```python
import sys
from pathlib import Path
sys.path.insert(0, "docs/phase8/marriage-capability")
sys.path.insert(0, "docs/phase9a/retrieval")
import phase9a_manifest as pm
PG = Path("docs/phase9a/gold")
pm.freeze(PG / "gold_manifest.json", {"gold_blind_packet_builder_py": (PG / "gold_blind_packet_builder.py", "git_canonical_lf")})
print("packet builder frozen")
```

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldBlindPacketBuilder -q`
Expected: PASS。
```powershell
git add -- docs/phase9a/gold/gold_manifest.json docs/phase9a/gold/gold_blind_packet_builder.py tests/test_phase9a_gold.py
git diff --cached --name-only
git commit -m "feat(phase9a-gold): blind packet builder frozen"
```

---

## Task 7: unblind / state machine（gold_unblind_mapper.py）

**Files:**
- Create: `docs/phase9a/gold/gold_unblind_mapper.py`
- Test: `tests/test_phase9a_gold.py`

**输入 schema（P29-P0-2：纯字节派生入口 `build_unblind_map`，CLI `unblind` 只是单读包装）：**
```python
round_num: int
packet_raw: bytes       # 单次读取的 packet 字节
labels_raw: bytes       # 单次读取的 labels 字节
types_raw: bytes        # 单次读取的类型 sidecar 字节
receipt: dict           # B_LABEL_RECEIPT_rN.json 解析结果（含 types_sha256）
```

**输出 schema：**
- `gold_blind_unblind_map_rN.json`：
```json
{
  "round": 1,
  "packet_sha256": "...",
  "label_sha256": "...",
  "map": {
    "blind_r1_001": {"proposal_type": "positive_proposal", "item_id": "...", "canonical_key": "...", "label": "relevant", "derived": "confirmed"},
    "...": "..."
  }
}
```

**失败状态：**
- `RECEIPT_MISSING`
- `PACKET_SHA_MISMATCH`
- `LABEL_SHA_MISMATCH`
- `TYPES_SHA_MISMATCH`：sidecar 字节与 receipt 绑定不一致
- `TYPES_PACKET_BINDING_BROKEN`：sidecar 内 packet_sha256 与 packet 不一致
- `TYPES_COVERAGE_INCOMPLETE`：sidecar 未覆盖全部 blind_id
- `BLIND_ID_NOT_IN_LABELS`
- `LABEL_NOT_FOUR_STATE`

**纯函数算法（`build_unblind_map`）：**
1. 校验 receipt 的 `packet_sha256` / `label_sha256` / `types_sha256` 与三份**传入字节**逐一相等（不重开磁盘）
2. 校验 types sidecar 内部 `packet_sha256` == packet 字节 SHA；sidecar types keys 精确覆盖全部 blind_id
3. 从传入字节解析 packet（blind_id -> canonical_key/item_id）与 labels（blind_id -> label）
4. 对每条 blind_id 按 sidecar 类型 + FOUR_STATE_MAP 得到 derived 结果（**禁止默认类型**）
5. 输出 map（绑定 packet SHA + label SHA + types SHA）

**生产入口（CLI 单读包装）：** `gold_unblind_mapper.py --round N --packet PATH --labels PATH --receipt PATH --types PATH --output PATH`

- [ ] **Step 1: 写失败测试**

```python
class TestGoldUnblindMapper:
    def test_four_state_map_frozen(self):
        m = _load_module("gold_unblind_mapper", "docs/phase9a/gold/gold_unblind_mapper.py")
        assert m.FOUR_STATE_MAP[("positive_proposal", "relevant")] == "confirmed"
        assert m.FOUR_STATE_MAP[("positive_proposal", "irrelevant")] == "disagreement"
        assert m.FOUR_STATE_MAP[("hard_negative", "irrelevant")] == "confirmed"
        assert m.FOUR_STATE_MAP[("hard_negative", "relevant")] == "rejected"
        assert m.FOUR_STATE_MAP[("positive_control", "relevant")] == "diagnostic_only"
        assert m.FOUR_STATE_MAP[("filler", "irrelevant")] == "diagnostic_only"

    def test_unblind_receipt_mismatch_fails(self, tmp_path):
        mapper = _load_module("gold_unblind_mapper", "docs/phase9a/gold/gold_unblind_mapper.py")
        packet = tmp_path / "packet.jsonl"
        packet.write_text(json.dumps({"blind_id": "b1", "item_id": "i1", "canonical_key": "k1"}) + "\n", encoding="utf-8")
        labels = tmp_path / "labels.jsonl"
        labels.write_text(json.dumps({"blind_id": "b1", "label": "relevant"}) + "\n", encoding="utf-8")
        receipt = tmp_path / "receipt.json"
        receipt.write_text(json.dumps({"packet_sha256": "bad", "label_sha256": "bad", "types_sha256": "bad"}), encoding="utf-8")
        try:
            mapper.unblind(round_num=1, packet_path=packet, labels_path=labels, receipt_path=receipt, types_path=tmp_path / "types.json", output=tmp_path / "out.json")
            raised = False
        except SystemExit:
            raised = True
        assert raised

    def test_unblind_uses_sidecar_types(self, tmp_path):
        # P0 修复验证：类型必须来自 sidecar，不得默认 positive_proposal
        mapper = _load_module("gold_unblind_mapper", "docs/phase9a/gold/gold_unblind_mapper.py")
        packet = tmp_path / "packet.jsonl"
        packet.write_text(json.dumps({"blind_id": "b1", "item_id": "i1", "canonical_key": "k1"}) + "\n", encoding="utf-8")
        labels = tmp_path / "labels.jsonl"
        labels.write_text(json.dumps({"blind_id": "b1", "label": "relevant"}) + "\n", encoding="utf-8")
        types_path = tmp_path / "types.json"
        types_path.write_text(json.dumps({"round": 1, "types": {"b1": {"proposal_type": "hard_negative"}}, "packet_sha256": hashlib.sha256(packet.read_bytes()).hexdigest()}), encoding="utf-8")
        receipt = tmp_path / "receipt.json"
        receipt.write_text(json.dumps({
            "packet_sha256": hashlib.sha256(packet.read_bytes()).hexdigest(),
            "label_sha256": hashlib.sha256(labels.read_bytes()).hexdigest(),
            "types_sha256": hashlib.sha256(types_path.read_bytes()).hexdigest(),
        }), encoding="utf-8")
        out = mapper.unblind(round_num=1, packet_path=packet, labels_path=labels, receipt_path=receipt, types_path=types_path, output=tmp_path / "out.json")
        # hard_negative + relevant → rejected（若错误默认 positive_proposal 会得出 confirmed）
        assert out["map"]["b1"]["derived"] == "rejected"
        assert out["map"]["b1"]["proposal_type"] == "hard_negative"
```

- [ ] **Step 2: 运行确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldUnblindMapper -q`
Expected: FAIL。

- [ ] **Step 3: 实现 gold_unblind_mapper.py**

```python
"""Phase 9A-Gold：解盲映射与四态状态机。"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent.parent
P9 = REPO / "docs" / "phase9a" / "retrieval"
P8 = REPO / "docs" / "phase8" / "marriage-capability"
PG = REPO / "docs" / "phase9a" / "gold"


def _trusted_one(logical: str, entry: dict, repo_root: Path, err: str):
    """P19-P0-1/P0-2: 单模块可信加载（TOCTOU 闭合）：唯一一次 read_bytes → 策略核验
    （raw_bytes / git_canonical_lf 归一化）→ compile(validated_bytes)+exec 注入新模块，
    绝不让 loader 二次打开源文件；执行失败安全恢复原 sys.modules 条目。"""
    import types
    path = Path(entry["path"])
    path = path.resolve() if path.is_absolute() else (repo_root / path).resolve()
    if not path.exists():
        sys.exit(f"{err}: {logical} (file missing)")
    validated_bytes = path.read_bytes()
    strategy = entry.get("strategy")
    if strategy == "raw_bytes":
        digest = hashlib.sha256(validated_bytes).hexdigest()
    elif strategy == "git_canonical_lf":
        digest = hashlib.sha256(validated_bytes.replace(b"\r\n", b"\n")).hexdigest()
    else:
        sys.exit(f"{err}: {logical} (unsupported strategy for trusted load: {strategy})")
    if digest != entry["sha256"]:
        sys.exit(f"{err}: {logical} (independent SHA mismatch)")
    mod_name = path.stem
    saved = sys.modules.get(mod_name)
    mod = types.ModuleType(mod_name)
    mod.__file__ = str(path)
    sys.modules[mod_name] = mod
    try:
        exec(compile(validated_bytes, str(path), "exec"), mod.__dict__)
    except BaseException:
        if saved is not None:
            sys.modules[mod_name] = saved
        else:
            sys.modules.pop(mod_name, None)
        raise
    return mod


def _trusted_chain(entries: dict, repo_root: Path, err: str):
    """P19-M-1: 两级信任链事务加载（p8_freeze → phase9a_manifest）；任一级失败恢复两级原缓存。"""
    dep_entry = entries.get("p8_freeze_py")
    if dep_entry is None or dep_entry.get("strategy") != "raw_bytes":
        sys.exit(f"{err}: p8_freeze_py (entry missing or strategy not raw_bytes)")
    dep_saved = sys.modules.get("p8_freeze")

    def _restore_dep() -> None:
        if dep_saved is not None:
            sys.modules["p8_freeze"] = dep_saved
        else:
            sys.modules.pop("p8_freeze", None)

    _trusted_one("p8_freeze_py", dep_entry, repo_root, err)
    helper_entry = entries.get("phase9a_manifest_py")
    if helper_entry is None or helper_entry.get("strategy") != "raw_bytes":
        _restore_dep()
        sys.exit(f"{err}: phase9a_manifest_py (entry missing or strategy not raw_bytes)")
    try:
        return _trusted_one("phase9a_manifest_py", helper_entry, repo_root, err)
    except BaseException:
        _restore_dep()
        raise


def _stage_gate(names: list[str]) -> None:
    manifest = json.loads((PG / "gold_manifest.json").read_text(encoding="utf-8"))
    if manifest["stage"] not in {"config_frozen", "code_frozen"}:
        sys.exit(f"NOT_STAGE_READY: {manifest['stage']}")
    # P19-P0-2: 两级可信加载（独立核验已冻结字节，TOCTOU 闭合），再由已核验 helper 校验调用方条目
    pm = _trusted_chain(manifest.get("entries", {}), REPO, "TRUST_CHAIN_NOT_FROZEN")
    pm.verify_frozen(PG / "gold_manifest.json", names, required_stage=None)


def _trusted_business(logical: str):
    """P20-P0-2: 业务模块可信加载——从冻结 manifest 取条目，_trusted_one 返回已验证字节的模块对象；
    调用方只使用返回对象，绝不再普通 import。"""
    manifest = json.loads((PG / "gold_manifest.json").read_text(encoding="utf-8"))
    entry = manifest.get("entries", {}).get(logical)
    if entry is None:
        sys.exit(f"TRUST_CHAIN_NOT_FROZEN: {logical} (entry missing)")
    return _trusted_one(logical, entry, REPO, "TRUST_CHAIN_NOT_FROZEN")


FOUR_STATE_MAP = {
    ("positive_proposal", "relevant"): "confirmed",
    ("positive_proposal", "partially_relevant"): "disagreement",
    ("positive_proposal", "irrelevant"): "disagreement",
    ("positive_proposal", "uncertain"): "disagreement",
    ("hard_negative", "irrelevant"): "confirmed",
    ("hard_negative", "relevant"): "rejected",
    ("hard_negative", "partially_relevant"): "rejected",
    ("hard_negative", "uncertain"): "uncertain",
    ("positive_control", "relevant"): "diagnostic_only",
    ("positive_control", "partially_relevant"): "diagnostic_only",
    ("positive_control", "irrelevant"): "diagnostic_only",
    ("positive_control", "uncertain"): "diagnostic_only",
    ("filler", "relevant"): "diagnostic_only",
    ("filler", "partially_relevant"): "diagnostic_only",
    ("filler", "irrelevant"): "diagnostic_only",
    ("filler", "uncertain"): "diagnostic_only",
}

VALID_LABELS = {"relevant", "partially_relevant", "irrelevant", "uncertain"}


def build_unblind_map(round_num: int, packet_raw: bytes, labels_raw: bytes, types_raw: bytes, receipt: dict) -> dict:
    """P29-P0-2: 解盲映射的唯一派生入口（纯字节消费，不重开磁盘）。

    校验与派生只消费调用方传入的三份字节 + receipt：packet/labels/类型 sidecar 各自恰好读取一次，
    被校验字节 == 被派生字节 == 调用方随后冻结的字节。类型只来自 sidecar 元数据对象，无默认值。"""
    packet_sha = hashlib.sha256(packet_raw).hexdigest()
    if receipt.get("packet_sha256") != packet_sha:
        sys.exit("PACKET_SHA_MISMATCH")
    if receipt.get("label_sha256") != hashlib.sha256(labels_raw).hexdigest():
        sys.exit("LABEL_SHA_MISMATCH")
    if types_raw is None or hashlib.sha256(types_raw).hexdigest() != receipt.get("types_sha256"):
        sys.exit("TYPES_SHA_MISMATCH")
    sidecar = json.loads(types_raw.decode("utf-8"))
    if sidecar.get("packet_sha256") != packet_sha:
        sys.exit("TYPES_PACKET_BINDING_BROKEN")
    packet_rows = [json.loads(l) for l in packet_raw.decode("utf-8").splitlines() if l.strip()]
    label_rows = [json.loads(l) for l in labels_raw.decode("utf-8").splitlines() if l.strip()]
    types = sidecar["types"]
    if set(types) != {r["blind_id"] for r in packet_rows}:
        sys.exit("TYPES_COVERAGE_INCOMPLETE")
    packet_by_blind = {r["blind_id"]: r for r in packet_rows}
    labels_by_blind = {}
    for r in label_rows:
        if r["blind_id"] in labels_by_blind:
            sys.exit(f"LABEL_DUPLICATE_BLIND_ID: {r['blind_id']}")
        labels_by_blind[r["blind_id"]] = r
    result_map = {}
    for blind_id, prow in packet_by_blind.items():
        label_row = labels_by_blind.get(blind_id)
        if label_row is None:
            sys.exit(f"BLIND_ID_NOT_IN_LABELS: {blind_id}")
        label = label_row["label"]
        if label not in VALID_LABELS:
            sys.exit(f"LABEL_NOT_FOUR_STATE: {label}")
        ptype = types[blind_id]["proposal_type"]  # 类型只来自 sidecar 元数据对象，无默认值
        derived = FOUR_STATE_MAP[(ptype, label)]
        result_map[blind_id] = {
            "proposal_type": ptype,
            "item_id": prow["item_id"],
            "canonical_key": prow["canonical_key"],
            "label": label,
            "derived": derived,
        }
    return {
        "round": round_num,
        "packet_sha256": packet_sha,
        "label_sha256": receipt["label_sha256"],
        "types_sha256": receipt["types_sha256"],
        "map": result_map,
    }


def unblind_map_bytes(um: dict) -> bytes:
    """P29-P0-2: unblind map 的规范化字节（与 `_atomic_write_json` 同口径：indent=1 + sort_keys + 尾换行）。"""
    return (json.dumps(um, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode("utf-8")


def unblind(round_num: int, packet_path: Path, labels_path: Path, receipt_path: Path, types_path: Path, output: Path) -> dict:
    """离线/CLI 单读包装：packet/labels/receipt/sidecar 各读取一次，派生与落盘消费同一份字节。"""
    _stage_gate(["gold_unblind_mapper_py"])
    if not receipt_path.exists():
        sys.exit("RECEIPT_MISSING")
    if not types_path.exists():
        sys.exit("TYPES_SHA_MISMATCH")
    receipt = json.loads(receipt_path.read_bytes().decode("utf-8"))
    out = build_unblind_map(round_num, packet_path.read_bytes(), labels_path.read_bytes(),
                            types_path.read_bytes(), receipt)
    output.write_bytes(unblind_map_bytes(out))
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--round", type=int, required=True)
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--types", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    unblind(args.round, args.packet, args.labels, args.receipt, args.types, args.output)


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: 冻结 unblind mapper → 测试转绿 → Commit**

```python
import sys
from pathlib import Path
sys.path.insert(0, "docs/phase8/marriage-capability")
sys.path.insert(0, "docs/phase9a/retrieval")
import phase9a_manifest as pm
PG = Path("docs/phase9a/gold")
pm.freeze(PG / "gold_manifest.json", {"gold_unblind_mapper_py": (PG / "gold_unblind_mapper.py", "git_canonical_lf")})
print("unblind mapper frozen")
```

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldUnblindMapper -q`
Expected: PASS。
```powershell
git add -- docs/phase9a/gold/gold_manifest.json docs/phase9a/gold/gold_unblind_mapper.py tests/test_phase9a_gold.py
git diff --cached --name-only
git commit -m "feat(phase9a-gold): unblind mapper frozen"
```

---

## Task 8: validator / reconcile（gold_validate.py + reconcile_gold.py）

**Files:**
- Create: `docs/phase9a/gold/gold_validate.py`
- Create: `docs/phase9a/gold/reconcile_gold.py`
- Test: `tests/test_phase9a_gold.py`

**失败状态（gold_validate）：**
- `TRUST_CHAIN_NOT_FROZEN` / `DYNAMIC_INPUT_NOT_FROZEN`（P19–P21：可信加载与动态输入单次读取+本地 digest 核验）
- `FREEZE_PREVALIDATED_CONFLICT`（P22-P0-1：已验证 digest 与既冻结条目冲突/sealed 下不一致，写入前 fail-closed，manifest 字节不变）
- `DEFINITIONS_READ_BYTE_DRIFT`（P21-P0-1：definitions verify→read 窗口检出，校验字节与读取字节强一致）
- `ITEM_COUNT_NOT_112`
- `ITEM_DEFINITIONS_MISSING`（P18-P0-3：四方集合对账的冻结基准缺失，直接失败不得跳过）
- `DUPLICATE_ITEM_ID_IN_GOLD`（P17-P0-2：重复 item_id，重复不能代替遗漏）
- `ITEM_SET_MISMATCH_DEFINITIONS` / `ITEM_SET_MISMATCH_PROPOSALS` / `ITEM_SET_MISMATCH_RECOMPUTED`（P17-P0-2：四方 item 集合不精确相等）
- `TERMINAL_STATE_MISMATCH`（P16-P0-4：重算终态与产物不一致）
- `BLOCKED_FIELD_ON_NON_BLOCKED_STATUS`（P17-中优：非 BLOCKED 状态携带阻塞字段）
- `BLOCKED_REASON_NOT_PRODUCIBLE_BY_A`（P16-P0-1：A snapshot 填写非 ACQUISITION_BLOCKED 的派生 reason）
- `STATUS_INVALID`
- `HARD_NEGATIVE_STATUS_INVALID`
- `BLOCKED_WITHOUT_REASON`
- `CANONICAL_KEY_UNRESOLVED`
- `EVIDENCE_QUOTE_NOT_SUBSTRING`
- `TRACE_REF_UNRESOLVED`
- `CANDIDATE_SET_MISMATCH`
- `REVIEWED_SET_MISMATCH`
- `BLOCKED_EVIDENCE_MISSING`
- `BLOCKED_EVIDENCE_INCOMPLETE`
- `B_VERIFICATION_COVERAGE_INCOMPLETE`
- `HN_SAMPLE_ALGORITHM_MISMATCH`

**失败状态（reconcile_gold）：**
- `MANIFEST_STAGE_NOT_SEALED`
- `RECEIPT_ARTIFACT_SET_MISMATCH`
- `RECEIPT_ARTIFACT_META_MISMATCH`
- `RECEIPT_MANIFEST_SHA_MISMATCH`
- `ARTIFACT_SHA_MISMATCH`
- `BLIND_PACKET_RECEIPT_CHAIN_BROKEN`
- `LABEL_RECEIPT_CHAIN_BROKEN`
- `UNBLIND_MAP_BINDING_BROKEN`
- `TYPES_FILE_MISSING`
- `TYPES_COVERAGE_INCOMPLETE`
- `ACCESS_LOG_B_CORPUS_READ`

**纯函数算法（gold_validate，完整生产版）：**
1. 结构校验：112 项、状态枚举、BLOCKED 组合约束、positive resolution 枚举
2. 引用完整性：`trace_step_refs` 格式 `step_id@canonical_key`，且 key ∈ 该 step 的 ordered_candidate_keys
3. evidence_quote 必须是 `retriever.doc_text(canonical_key).text` 的子串（可注入 stub）
4. 审阅对账：每个非 BLOCKED item 的全部正例检索 step，reviewed 候选集合 == ordered_candidate_keys（严格相等）
5. no_positive：executed_step_ids == 计划全部正例 step；B verification 标签恰好覆盖全部 `_bv` 候选且全 irrelevant
6. HN sample 重算：调 gold_hn_sampler 算法，与冻结 sample list 精确相等
7. 分歧闭合：各轮 unblind map 中 derived=disagreement 的 positive，必须有 C 裁决或 item BLOCKED

**纯函数算法（reconcile_gold，完整生产版）：**
1. stage == sealed；receipt 存在
2. receipt.manifest_sha256 == sha256(json_canonical(manifest))
3. artifact 集合精确相等（版本化规则）
4. 逐项核对 artifact SHA/size 与 manifest 条目
5. 盲审 receipt 链：packet receipt 绑 packet SHA+行数；label receipt 绑 label SHA+packet SHA+行数+blind_id 集合 SHA（重算）；unblind map 绑 packet/label/types SHA
6. access log 无 curator_B 语料读取（packet_only 证据）
7. receipt 统计与 gold_v1 一致

**生产入口（P23-P0-4：均经独立冻结的可信 launcher gold_launch.py——两级信任链可信加载 → 已核验 helper 校验目标条目 → 从冻结字节加载目标模块并调用其 _main_impl(gd, argv)；目标文件直接执行已禁用）：**
- `python docs/phase9a/gold/gold_launch.py gold_validate_py --gold-dir DIR`
- `python docs/phase9a/gold/gold_launch.py reconcile_gold_py --gold-dir DIR`

- [ ] **Step 1: 写失败测试（独立测试向量）**

```python
class TestGoldValidateAndReconcile:
    def test_validate_rejects_invalid_status(self):
        validator = _load_module("gold_validate", "docs/phase9a/gold/gold_validate.py")
        bad = {"schema_version": "1.0", "item_count": 112, "acquisition_verdict": "GOLD_READY", "items": [{"item_id": "x", "status": "weird"}] * 112}
        with pytest.raises(SystemExit):
            validator.validate_structure(bad)

    def test_validate_evidence_quote_substring(self):
        validator = _load_module("gold_validate", "docs/phase9a/gold/gold_validate.py")
        pos = {"canonical_key": "kb:t:1", "evidence_quote": "不存在的句子", "trace_step_refs": ["s1@kb:t:1"], "resolution": "confirmed"}
        results_by_step = {"s1": {"ordered_candidate_keys": ["kb:t:1"]}}
        with pytest.raises(SystemExit):
            validator.validate_positives({"item_id": "i", "positives": [pos]}, results_by_step, doc_text_fn=lambda k: "真实条文内容")
        # 子串真实 → 通过
        pos2 = dict(pos, evidence_quote="真实条文")
        validator.validate_positives({"item_id": "i", "positives": [pos2]}, results_by_step, doc_text_fn=lambda k: "真实条文内容")

    def test_validate_trace_ref_resolves_candidate(self):
        validator = _load_module("gold_validate", "docs/phase9a/gold/gold_validate.py")
        pos = {"canonical_key": "kb:t:1", "evidence_quote": "真实", "trace_step_refs": ["s1@kb:other:9"], "resolution": "confirmed"}
        results_by_step = {"s1": {"ordered_candidate_keys": ["kb:t:1"]}}
        with pytest.raises(SystemExit):
            validator.validate_positives({"item_id": "i", "positives": [pos]}, results_by_step, doc_text_fn=lambda k: "真实条文")

    def test_reconcile_rejects_receipt_manifest_mismatch(self, tmp_path):
        reconciler = _load_module("reconcile_gold", "docs/phase9a/gold/reconcile_gold.py")
        with pytest.raises(SystemExit):
            reconciler.check_receipt_manifest_binding({"manifest_sha256": "bad"}, {"stage": "sealed", "entries": {}})

    def test_blocked_detail_requires_all_planned_steps(self):
        # P13-P0-3: 计划两步、只执行一步且为空 → SEARCH_EXECUTED_NO_CANDIDATE 必须失败；全部执行且为空才通过
        validator = _load_module("gold_validate", "docs/phase9a/gold/gold_validate.py")
        item = {"item_id": "i1", "blocked_reason": "ACQUISITION_BLOCKED", "blocked_detail_code": "SEARCH_EXECUTED_NO_CANDIDATE"}
        blocked_mark = {"item_id": "i1", "step_id": "i1_block", "step_type": "no_positive_review", "blocked_reason": "ACQUISITION_BLOCKED", "blocked_at": "t"}
        recs_partial = [
            {"item_id": "i1", "step_id": "i1_s1", "step_type": "positive_search", "reviewed_canonical_keys": []},
            blocked_mark,
        ]
        results_partial = {"i1_s1": {"ordered_candidate_keys": []}}
        with pytest.raises(SystemExit, match="BLOCKED_DETAIL_EVIDENCE_MISMATCH"):
            validator.validate_blocked_evidence(item, recs_partial, results_partial, [], lambda k: "t", [], {}, planned_positive_step_ids=["i1_s1", "i1_s2"])
        # 全部计划步骤已执行且候选为空 → 通过
        recs_full = recs_partial + [{"item_id": "i1", "step_id": "i1_s2", "step_type": "positive_search", "reviewed_canonical_keys": []}]
        results_full = {"i1_s1": {"ordered_candidate_keys": []}, "i1_s2": {"ordered_candidate_keys": []}}
        validator.validate_blocked_evidence(item, recs_full, results_full, [], lambda k: "t", [], {}, planned_positive_step_ids=["i1_s1", "i1_s2"])

    def test_c_adjudicated_rejected_semantics(self):
        # P13-P0-2: C=irrelevant 裁决拒绝 → C_ADJUDICATED_REJECTED 证据核验；未裁决 pair 不得标该 reason
        validator = _load_module("gold_validate", "docs/phase9a/gold/gold_validate.py")
        item = {"item_id": "i1", "blocked_reason": "C_ADJUDICATED_REJECTED"}
        blocked_mark = {"item_id": "i1", "step_id": "i1_block", "step_type": "no_positive_review", "blocked_reason": "C_ADJUDICATED_REJECTED", "blocked_at": "t"}
        recs = [blocked_mark]
        um = {"map": {"b1": {"proposal_type": "positive_proposal", "item_id": "i1", "canonical_key": "k1", "label": "irrelevant", "derived": "disagreement"}}}
        with pytest.raises(SystemExit, match="BLOCKED_EVIDENCE_MISSING"):
            validator.validate_blocked_evidence(item, recs, {}, [], lambda k: "t", [um], {}, planned_positive_step_ids=[])
        # C=irrelevant 裁决存在 → 通过
        validator.validate_blocked_evidence(item, recs, {}, [], lambda k: "t", [um], {("i1", "k1"): "irrelevant"}, planned_positive_step_ids=[])
        # 已删除枚举 A_B_DISAGREEMENT_UNRESOLVED → BLOCKED_REASON_UNKNOWN（P15-P0-3：生产路径不可达，人工亦不可用）
        item2 = {"item_id": "i1", "blocked_reason": "A_B_DISAGREEMENT_UNRESOLVED"}
        blocked_mark2 = {"item_id": "i1", "step_id": "i1_block", "step_type": "no_positive_review", "blocked_reason": "A_B_DISAGREEMENT_UNRESOLVED", "blocked_at": "t"}
        with pytest.raises(SystemExit, match="BLOCKED_REASON_UNKNOWN"):
            validator.validate_blocked_evidence(item2, [blocked_mark2], {}, [], lambda k: "t", [um], {("i1", "k1"): "irrelevant"}, planned_positive_step_ids=[])
        # P14-P0-1: C_ADJUDICATION_INCONCLUSIVE —— 至少一个 pair 裁决为 partial/uncertain
        item3 = {"item_id": "i1", "blocked_reason": "C_ADJUDICATION_INCONCLUSIVE"}
        blocked_mark3 = {"item_id": "i1", "step_id": "i1_block", "step_type": "no_positive_review", "blocked_reason": "C_ADJUDICATION_INCONCLUSIVE", "blocked_at": "t"}
        validator.validate_blocked_evidence(item3, [blocked_mark3], {}, [], lambda k: "t", [um], {("i1", "k1"): "uncertain"}, planned_positive_step_ids=[])
        with pytest.raises(SystemExit, match="BLOCKED_EVIDENCE_MISSING"):
            validator.validate_blocked_evidence(item3, [blocked_mark3], {}, [], lambda k: "t", [um], {}, planned_positive_step_ids=[])

    def test_load_c_adjudication_rejects_conflicts_and_bad_labels(self, tmp_path):
        # P14-M-2/P29-中优: 共用加载器冻结前完整 schema 校验——目标字段齐全 / 重复 pair / 非四态枚举 /
        # rationale 非空 / 裁决目标属于待裁决集合（越权裁决拒绝）
        validator = _load_module("gold_validate", "docs/phase9a/gold/gold_validate.py")

        def _write(rows):
            (tmp_path / "gold_c_adjudication.jsonl").write_text(
                "".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")

        _write([{"item_id": "i1", "canonical_key": "k1", "c_label": "relevant", "rationale": "r1"},
                {"item_id": "i1", "canonical_key": "k1", "c_label": "irrelevant", "rationale": "r2"}])
        with pytest.raises(SystemExit, match="CONFLICTING_C_ADJUDICATION"):
            validator.load_c_adjudication(tmp_path)
        _write([{"item_id": "i1", "canonical_key": "k1", "c_label": "maybe", "rationale": "r"}])
        with pytest.raises(SystemExit, match="C_LABEL_UNKNOWN"):
            validator.load_c_adjudication(tmp_path)
        _write([{"item_id": "i1", "canonical_key": "k1", "c_label": "irrelevant", "rationale": "   "}])
        with pytest.raises(SystemExit, match="C_ADJUDICATION_RATIONALE_EMPTY"):
            validator.load_c_adjudication(tmp_path)
        _write([{"canonical_key": "k1", "c_label": "irrelevant", "rationale": "r"}])
        with pytest.raises(SystemExit, match="C_ADJUDICATION_TARGET_INVALID"):
            validator.load_c_adjudication(tmp_path)
        _write([{"item_id": "i1", "canonical_key": "k1", "c_label": "irrelevant", "rationale": "r"}])
        with pytest.raises(SystemExit, match="C_ADJUDICATION_NOT_PENDING"):
            validator.load_c_adjudication(tmp_path, pending_keys={("i2", "k2")})
        assert validator.load_c_adjudication(tmp_path, pending_keys={("i1", "k1")}) == {("i1", "k1"): "irrelevant"}

    def test_pending_c_adjudication_keys_from_unblind_maps(self):
        # P29-中优: 待裁决集合 = 「B 判 disagreement 的 positive_proposal」；hard_negative 与 confirmed 不入集合；
        # 同一 pair 以后一轮 unblind map 覆盖前序（与 derive_final_items 的 last_derived 口径一致）
        validator = _load_module("gold_validate", "docs/phase9a/gold/gold_validate.py")
        um1 = {"map": {
            "b1": {"item_id": "i1", "canonical_key": "k1", "proposal_type": "positive_proposal", "derived": "disagreement"},
            "b2": {"item_id": "i1", "canonical_key": "k2", "proposal_type": "hard_negative", "derived": "disagreement"},
            "b3": {"item_id": "i2", "canonical_key": "k3", "proposal_type": "positive_proposal", "derived": "confirmed"},
            "b4": {"item_id": "i3", "canonical_key": "k4", "proposal_type": "filler", "derived": "diagnostic_only"},
        }}
        assert validator.pending_c_adjudication_keys([um1]) == {("i1", "k1")}
        um2 = {"map": {"b9": {"item_id": "i1", "canonical_key": "k1", "proposal_type": "positive_proposal", "derived": "confirmed"}}}
        assert validator.pending_c_adjudication_keys([um1, um2]) == set()

    def test_reconcile_check_all_entries_detects_drift(self, tmp_path):
        # P26-P0-5: 终态对账核验全部 entries（不只 receipt artifacts）——条目指向文件篡改 → ENTRY_DRIFT_AT_RECONCILE
        rec = _load_module("reconcile_gold", "docs/phase9a/gold/reconcile_gold.py")
        helper = P9 / "phase9a_manifest.py"
        dep = P8 / "p8_freeze.py"
        base_entries = {
            "p8_freeze_py": {"path": str(dep), "strategy": "raw_bytes", "sha256": hashlib.sha256(dep.read_bytes()).hexdigest()},
            "phase9a_manifest_py": {"path": str(helper), "strategy": "raw_bytes", "sha256": hashlib.sha256(helper.read_bytes()).hexdigest()},
        }
        # _init_strategies 需要 gd manifest 的信任链条目
        (tmp_path / "gold_manifest.json").write_text(json.dumps({"schema_version": "1.0", "stage": "sealed", "entries": base_entries}), encoding="utf-8")
        f = tmp_path / "tool.py"
        f.write_text("X = 1\n", encoding="utf-8")
        manifest = {"schema_version": "1.0", "stage": "sealed", "entries": dict(base_entries, **{
            "tool_py": {"path": str(f), "strategy": "raw_bytes", "sha256": hashlib.sha256(f.read_bytes()).hexdigest()},
        })}
        rec.check_all_entries(tmp_path, manifest)  # 未漂移 → 通过
        f.write_text("X = 2\n", encoding="utf-8")
        with pytest.raises(SystemExit, match="ENTRY_DRIFT_AT_RECONCILE"):
            rec.check_all_entries(tmp_path, manifest)

    def test_reconcile_blind_id_set_sha_recompute(self, tmp_path):
        reconciler = _load_module("reconcile_gold", "docs/phase9a/gold/reconcile_gold.py")
        labels = tmp_path / "labels.jsonl"
        labels.write_text(json.dumps({"blind_id": "b1", "label": "relevant", "note": "n"}) + "\n", encoding="utf-8")
        expected = hashlib.sha256(json.dumps(["b1"], ensure_ascii=False).encode("utf-8") + b"\n").hexdigest()
        assert reconciler.recompute_blind_id_set_sha(labels) == expected

    def test_reconcile_check_disk_against_manifest(self, tmp_path):
        reconciler = _load_module("reconcile_gold", "docs/phase9a/gold/reconcile_gold.py")
        artifact = tmp_path / "gold_v1.json"
        artifact.write_text(json.dumps({"x": 1}), encoding="utf-8")
        sha = hashlib.sha256(artifact.read_bytes()).hexdigest()
        manifest = {"schema_version": "1.0", "stage": "code_frozen", "entries": {
            "gold_v1": {"path": str(artifact), "strategy": "raw_bytes", "sha256": sha},
        }}
        reconciler.check_disk_against_manifest(tmp_path, manifest, ["gold_v1.json"])
        bad_manifest = {"schema_version": "1.0", "stage": "code_frozen", "entries": {
            "gold_v1": {"path": str(artifact), "strategy": "raw_bytes", "sha256": "0" * 64},
        }}
        with pytest.raises(SystemExit):
            reconciler.check_disk_against_manifest(tmp_path, bad_manifest, ["gold_v1.json"])

    def test_reconcile_check_receipt_meta_against_manifest(self, tmp_path):
        reconciler = _load_module("reconcile_gold", "docs/phase9a/gold/reconcile_gold.py")
        artifact = tmp_path / "gold_v1.json"
        artifact.write_text(json.dumps({"x": 1}), encoding="utf-8")
        sha = hashlib.sha256(artifact.read_bytes()).hexdigest()
        manifest = {"schema_version": "1.0", "stage": "code_frozen", "entries": {
            "gold_v1": {"path": str(artifact), "strategy": "raw_bytes", "sha256": sha},
        }}
        receipt = {"artifacts": ["gold_v1.json"], "artifact_meta": {"gold_v1.json": {"sha256": sha, "strategy": "raw_bytes"}}}
        reconciler.check_receipt_meta_against_manifest(tmp_path, receipt, manifest)
        bad_receipt = {"artifacts": ["gold_v1.json"], "artifact_meta": {"gold_v1.json": {"sha256": "0" * 64, "strategy": "raw_bytes"}}}
        with pytest.raises(SystemExit):
            reconciler.check_receipt_meta_against_manifest(tmp_path, bad_receipt, manifest)
```

- [ ] **Step 2: 运行确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldValidateAndReconcile -q`
Expected: FAIL。

- [ ] **Step 3: 实现 gold_validate.py + reconcile_gold.py（完整生产代码，无 TODO）**

gold_validate.py：
```python
"""Phase 9A-Gold：终态数据校验器（完整生产版）。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent.parent
P9 = REPO / "docs" / "phase9a" / "retrieval"
P8 = REPO / "docs" / "phase8" / "marriage-capability"

VALID_STATUS = {"anchored", "no_relevant_document_found_under_frozen_plan", "BLOCKED_ACQUISITION", "BLOCKED_HARD_NEGATIVE_ACQUISITION"}
VALID_HN_STATUS = {"found", "no_hard_negative_found", "not_applicable"}

# P12-P0-4: blocked_detail_code 冻结枚举（人工输入/derive/validator 共用）；每个 code 均有可机械核验的来源证据
BLOCKED_DETAIL_CODES = {"SEARCH_EXECUTED_NO_CANDIDATE", "CANDIDATE_REVIEW_INCOMPLETE"}

# P14-M-2: C 裁决四态枚举
VALID_C_LABELS = {"relevant", "partially_relevant", "irrelevant", "uncertain"}


def _load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    return [json.loads(l) for l in path.open(encoding="utf-8") if l.strip()]


def validate_structure(gold: dict) -> None:
    if gold.get("item_count") != 112 or len(gold.get("items", [])) != 112:
        sys.exit("ITEM_COUNT_NOT_112")
    # P17-P0-2: 拒绝重复 item_id（重复不能代替遗漏；112 行但唯一集 <112 即失败）
    ids = [i["item_id"] for i in gold["items"]]
    if len(set(ids)) != len(ids):
        sys.exit(f"DUPLICATE_ITEM_ID_IN_GOLD: {sorted({x for x in ids if ids.count(x) > 1})[:5]}")
    for item in gold["items"]:
        if item["status"] not in VALID_STATUS:
            sys.exit(f"STATUS_INVALID: {item['status']}")
        if item["status"].startswith("BLOCKED"):
            if item.get("hard_negative_status") != "not_applicable":
                sys.exit("HARD_NEGATIVE_STATUS_INVALID")
            if not item.get("blocked_reason"):
                sys.exit("BLOCKED_WITHOUT_REASON")
        elif item.get("hard_negative_status") not in VALID_HN_STATUS:
            sys.exit(f"HARD_NEGATIVE_STATUS_INVALID: {item.get('hard_negative_status')}")
        for p in item.get("positives", []):
            if p.get("resolution") not in {"confirmed", "third_party_adjudicated"}:
                sys.exit(f"POSITIVE_RESOLUTION_INVALID: {item['item_id']}")
            if not p.get("evidence_quote"):
                sys.exit(f"EVIDENCE_QUOTE_MISSING: {item['item_id']}")


def validate_positives(item: dict, results_by_step: dict[str, dict], doc_text_fn) -> None:
    """引用完整性 + evidence_quote 子串真实。"""
    for p in item.get("positives", []):
        refs = p.get("trace_step_refs", [])
        if not refs:
            sys.exit(f"TRACE_REF_UNRESOLVED: {item['item_id']} no refs")
        for ref in refs:
            step_id, _, key = ref.partition("@")
            row = results_by_step.get(step_id)
            if row is None or key not in row["ordered_candidate_keys"]:
                sys.exit(f"TRACE_REF_UNRESOLVED: {ref}")
        text = doc_text_fn(p["canonical_key"])
        if p["evidence_quote"] not in text:
            sys.exit(f"EVIDENCE_QUOTE_NOT_SUBSTRING: {item['item_id']} {p['canonical_key']}")


def validate_reviewed_coverage(item_id: str, plan_step_ids: list[str], results_by_step: dict[str, dict], acquisition_records: list[dict]) -> None:
    """P0-8: 按 step 逐条核对：每个 plan_step_id 必须在 acquisition log 中存在执行记录，
    且该 step 的 reviewed_canonical_keys 与 search results 的 ordered_candidate_keys 精确相等。
    """
    recs_by_step = {}
    for r in acquisition_records:
        if r.get("item_id") == item_id and r.get("step_id") in plan_step_ids:
            if r["step_id"] in recs_by_step:
                sys.exit(f"DUPLICATE_STEP_ID_IN_ACQUISITION_LOG: {item_id} {r['step_id']}")
            recs_by_step[r["step_id"]] = r
    for step_id in plan_step_ids:
        row = results_by_step.get(step_id)
        if row is None:
            sys.exit(f"CANDIDATE_SET_MISMATCH: {item_id} step {step_id} not executed")
        rec = recs_by_step.get(step_id)
        if rec is None:
            sys.exit(f"REVIEWED_STEP_MISSING: {item_id} {step_id}")
        reviewed = set(rec.get("reviewed_canonical_keys", []))
        candidates = set(row["ordered_candidate_keys"])
        if reviewed != candidates:
            sys.exit(f"REVIEWED_SET_MISMATCH: {item_id} {step_id} reviewed={sorted(reviewed)} candidates={sorted(candidates)}")


def _shared_bv_validator(gd: Path, packet_rows: list[dict], label_rows: list[dict]) -> None:
    """P12-P0-2/P20-P0-2: 委托 gold_blind_packet_builder.validate_bv_labels（可信加载已核验字节，gd manifest 条目），
    保证 publisher/READY/BLOCKED 三路径共用同一 validator。"""
    builder = _trusted_business_gd(gd, "gold_blind_packet_builder_py")
    builder.validate_bv_labels(packet_rows, label_rows)


def pending_c_adjudication_keys(unblind_maps: list[dict]) -> set[tuple[str, str]]:
    """P29-中优: 待裁决集合——只有「B 判 disagreement 的 positive_proposal」才允许/需要 C 裁决
    （与 derive_final_items 的 C 分支消费条件一致：同 (item_id, canonical_key, proposal_type)
    以最后一轮 unblind map 覆盖前序，仅 disagreement 进入 4091 行的 C 查找）。"""
    last_derived: dict[tuple[str, str, str], str] = {}
    for um in unblind_maps:
        for e in um["map"].values():
            last_derived[(e["item_id"], e["canonical_key"], e["proposal_type"])] = e["derived"]
    return {(item_id, key) for (item_id, key, ptype), derived in last_derived.items()
            if ptype == "positive_proposal" and derived == "disagreement"}


def load_c_adjudication(gd: Path, validated: dict[str, bytes] | None = None,
                        pending_keys: set[tuple[str, str]] | None = None) -> dict[tuple[str, str], str]:
    """P14-M-2/P29-中优: C 裁决加载（finalizer 与 validator 共用）——冻结前完整 schema 校验：
    目标字段齐全（C_ADJUDICATION_TARGET_INVALID）→ 同一 pair 不重复（CONFLICTING_C_ADJUDICATION）
    → 四态枚举（C_LABEL_UNKNOWN）→ rationale 非空（C_ADJUDICATION_RATIONALE_EMPTY）
    → 裁决目标必须属于待裁决集合（C_ADJUDICATION_NOT_PENDING，越权裁决拒绝）。
    pending_keys 为 None 时跳过待裁决集合门（离线单读/未提供轮次时）；生产冻结路径必须传入。
    P21-P0-1: 优先消费已验证字节。"""
    c_adj: dict[tuple[str, str], str] = {}
    raw = _rv(gd, validated, "gold_c_adjudication", "gold_c_adjudication.jsonl")
    if raw is None:
        return c_adj
    for row in (l for l in raw.decode("utf-8").splitlines() if l.strip()):
        r = json.loads(row)
        if not r.get("item_id") or not r.get("canonical_key"):
            sys.exit(f"C_ADJUDICATION_TARGET_INVALID: {sorted(r.keys())}")
        key = (r["item_id"], r["canonical_key"])
        if key in c_adj:
            sys.exit(f"CONFLICTING_C_ADJUDICATION: {key}")
        if r.get("c_label") not in VALID_C_LABELS:
            sys.exit(f"C_LABEL_UNKNOWN: {key} {r.get('c_label')}")
        if not (r.get("rationale") or "").strip():
            sys.exit(f"C_ADJUDICATION_RATIONALE_EMPTY: {key}")
        if pending_keys is not None and key not in pending_keys:
            sys.exit(f"C_ADJUDICATION_NOT_PENDING: {key}")
        c_adj[key] = r["c_label"]
    return c_adj


def validate_proposals_snapshot(snapshot: dict, expected_item_ids: set[str] | None = None) -> None:
    """P16-P0-3/P0-1/P17-P0-2: proposal snapshot 冻结前 schema 校验（Task 10 调用，先于 append-only manifest 冻结）：
    item 集合与冻结定义精确相等（拒绝遗漏/额外 ID）；positives/no_positive_evidence 互斥；
    无条件字段所有权（非 BLOCKED 状态不得携带阻塞字段；A 声明 BLOCKED 仅允许 ACQUISITION_BLOCKED + 冻结 detail code）；
    derive 内对应检查为二次防御门。"""
    items = snapshot.get("items", {})
    # P17-P0-2: 冻结前 item 集合完整性（与 gold_item_definitions 精确相等）
    if expected_item_ids is not None and set(items) != expected_item_ids:
        sys.exit(f"SNAPSHOT_ITEM_SET_MISMATCH: missing={sorted(expected_item_ids - set(items))[:5]} extra={sorted(set(items) - expected_item_ids)[:5]}")
    for item_id, item in items.items():
        if item.get("positives") and item.get("no_positive_evidence"):
            sys.exit(f"POSITIVES_NO_POSITIVE_EVIDENCE_CONFLICT: {item_id}")
        # P17-中优: 无条件校验字段所有权——非 BLOCKED 状态不得携带阻塞字段
        blocked_fields = [f for f in ("blocked_reason", "blocked_detail_code") if item.get(f) is not None]
        if not item.get("status", "").startswith("BLOCKED") and blocked_fields:
            sys.exit(f"BLOCKED_FIELD_ON_NON_BLOCKED_STATUS: {item_id} {blocked_fields}")
        if item.get("status", "").startswith("BLOCKED"):
            reason = item.get("blocked_reason")
            if reason != "ACQUISITION_BLOCKED":
                sys.exit(f"BLOCKED_REASON_NOT_PRODUCIBLE_BY_A: {item_id} {reason}")
            detail = item.get("blocked_detail_code")
            if detail not in BLOCKED_DETAIL_CODES:
                sys.exit(f"BLOCKED_DETAIL_CODE_UNKNOWN: {item_id} {detail}")


def derive_final_items(proposals: dict, unblind_maps: list[dict], b_verification_labels: dict[str, list[dict]], c_adjudication: dict[tuple[str, str], str], sampled_r1: dict[str, list[str]], hn_replacements: dict[str, dict] | None = None, zero_candidate_ids: set[str] | None = None) -> list[dict]:
    """P16-P0-4: A/B 结果机械合并（唯一裁决规则，不得改写）——finalizer 与 validator 共用的单一纯函数。
    validator 用同一实现重算全部终态并与 gold_v1 精确比较（TERMINAL_STATE_MISMATCH）。
    含 not_sampled 语义：未抽中 HN 不阻塞；r3 拒绝 HN 可经 replacement 重新闭合；
    zero_candidate_ids 来自 B verification receipt，用于接受零候选 no-positive 项。"""
    last_derived = {}
    for um in unblind_maps:
        for e in um["map"].values():
            if e["proposal_type"] in {"positive_proposal", "hard_negative"}:
                last_derived[(e["item_id"], e["canonical_key"]), e["proposal_type"]] = e["derived"]
    items = []
    for item_id in sorted(proposals):
        item = proposals[item_id]
        # P15-P0-2/P16-P0-3: positives 与 no_positive_evidence 互斥（spec v1.8；二次防御门，冻结前已由 validate_proposals_snapshot 校验）
        if item.get("positives") and item.get("no_positive_evidence"):
            sys.exit(f"POSITIVES_NO_POSITIVE_EVIDENCE_CONFLICT: {item_id}")
        out = {"item_id": item_id, "collection_trace_ref": f"trace_{item_id.replace('#', '_')}"}
        if item.get("status", "").startswith("BLOCKED"):
            out["status"] = item["status"]
            out["hard_negative_status"] = "not_applicable"
            # P16-P0-1: producer 所有权——A snapshot 仅允许 ACQUISITION_BLOCKED + detail code（B/C 结果未知）
            reason = item.get("blocked_reason")
            if reason != "ACQUISITION_BLOCKED":
                sys.exit(f"BLOCKED_REASON_NOT_PRODUCIBLE_BY_A: {item_id} {reason}")
            out["blocked_reason"] = reason
            detail = item.get("blocked_detail_code")
            if detail not in BLOCKED_DETAIL_CODES:
                sys.exit(f"BLOCKED_DETAIL_CODE_UNKNOWN: {item_id} {detail}")
            out["blocked_detail_code"] = detail
            items.append(out)
            continue
        # P17-中优: 非 BLOCKED 状态不得携带阻塞字段（无条件字段所有权；冻结前 validate_proposals_snapshot 已拦，此为二次防御）
        if item.get("blocked_reason") is not None or item.get("blocked_detail_code") is not None:
            sys.exit(f"BLOCKED_FIELD_ON_NON_BLOCKED_STATUS: {item_id}")
        positives = []
        c_missing = False  # P14-P0-1: 存在无 C 裁决的 disagreement pair（对齐 spec v1.8 状态机）
        c_inconclusive = False  # P14-P0-1: 存在 C=partial/uncertain 裁决的 pair（独立 reason）
        c_rejected = False  # P13-P0-2: 存在 C=irrelevant 裁决拒绝的 proposal（已闭合，非未解决分歧）
        for p in item.get("positives", []):
            d = last_derived.get(((item_id, p["canonical_key"]), "positive_proposal"))
            if d == "confirmed":
                positives.append({**p, "resolution": "confirmed"})
            elif d == "disagreement":
                c = c_adjudication.get((item_id, p["canonical_key"]))
                # P14-P0-1: C 裁决四态状态机（spec v1.8；多 pair 优先级 INCONCLUSIVE > MISSING > HN > REJECTED）
                if c == "relevant":
                    positives.append({**p, "resolution": "third_party_adjudicated"})
                elif c == "irrelevant":
                    # 已裁决拒绝：proposal 排除，不构成未解决分歧（锚定优先：其他 confirmed 存在则 anchored）
                    c_rejected = True
                elif c in {"partially_relevant", "uncertain"}:
                    # 已裁决但不明确：独立 reason C_ADJUDICATION_INCONCLUSIVE（完整性优先）
                    c_inconclusive = True
                elif c is None:
                    # 无裁决：pair 未闭合 → C_MISSING（完整性优先）
                    c_missing = True
                else:
                    sys.exit(f"C_LABEL_UNKNOWN: {item_id} {p['canonical_key']} {c}")
        sampled_keys = set(sampled_r1.get(item_id, []))
        hn_out, hn_blocked = [], False
        for hn in item.get("hard_negatives", []):
            key = hn["canonical_key"]
            d = last_derived.get(((item_id, key), "hard_negative"))
            if d == "confirmed":
                hn_out.append({**hn, "b_reviewed": True, "b_review_result": "confirmed"})
            elif d in {"rejected", "uncertain"}:
                repl = (hn_replacements or {}).get(f"{item_id}@{key}")
                if repl:
                    repl_key = repl["replacement_ref"].split("@", 1)[1]
                    repl_d = last_derived.get(((item_id, repl_key), "hard_negative"))
                    if repl_d == "confirmed":
                        hn_out.append({**hn, "b_reviewed": True, "b_review_result": "replaced_confirmed", "replacement_ref": repl["replacement_ref"]})
                    elif repl_d in {"rejected", "uncertain"} or repl_d is None:
                        hn_blocked = True
                    else:
                        hn_blocked = True
                else:
                    hn_blocked = True
            elif d is None:
                if key in sampled_keys:
                    sys.exit(f"HN_SAMPLED_UNLABELED: {item_id} {key}")  # 抽中但无标签 = 覆盖失败
                hn_out.append({**hn, "b_reviewed": False, "b_review_result": "not_sampled"})  # r1 正常路径
            else:
                hn_blocked = True
        if c_inconclusive:
            # P14-P0-1: C=partial/uncertain → 独立 reason（优先级最高，完整性优先）
            out["status"] = "BLOCKED_ACQUISITION"
            out["blocked_reason"] = "C_ADJUDICATION_INCONCLUSIVE"
        elif c_missing:
            # P14-P0-1: 无 C 裁决 → C_MISSING（完整性优先）
            out["status"] = "BLOCKED_ACQUISITION"
            out["blocked_reason"] = "C_MISSING"
        elif hn_blocked:
            out["status"] = "BLOCKED_HARD_NEGATIVE_ACQUISITION"
            out["blocked_reason"] = "HARD_NEGATIVE_REJECTED"
        elif item.get("no_positive_evidence") and not positives:
            bv = b_verification_labels.get(item_id, [])
            zero_candidates = zero_candidate_ids or set()
            # P0-5: B verification receipt 显式记录零候选时，可直接接受 no_positive
            if item_id in zero_candidates:
                out["status"] = "no_relevant_document_found_under_frozen_plan"
            elif bv and {r["verification_label"] for r in bv} == {"irrelevant"}:
                out["status"] = "no_relevant_document_found_under_frozen_plan"
            else:
                out["status"] = "BLOCKED_ACQUISITION"
                out["blocked_reason"] = "NO_POSITIVE_VERIFICATION_FAILED"
        elif c_rejected and not positives:
            # P13-P0-2/P15-P0-1: 全部 proposal 被 C 裁决拒绝（irrelevant）且无其他 confirmed positives（锚定优先）
            out["status"] = "BLOCKED_ACQUISITION"
            out["blocked_reason"] = "C_ADJUDICATED_REJECTED"
        elif positives:
            out["status"] = "anchored"
        else:
            out["status"] = "BLOCKED_ACQUISITION"
            out["blocked_reason"] = "ACQUISITION_BLOCKED"
            # P12-P0-4: 默认 generic reason 不可通过；必须携带冻结 blocked_detail_code
            detail = item.get("blocked_detail_code")
            if detail not in BLOCKED_DETAIL_CODES:
                sys.exit(f"BLOCKED_DETAIL_CODE_UNKNOWN: {item_id} {detail}")
            out["blocked_detail_code"] = detail
        out["positives"] = positives
        out["hard_negatives"] = hn_out
        if out["status"].startswith("BLOCKED"):
            out["hard_negative_status"] = "not_applicable"
        elif item.get("hard_negatives"):
            out["hard_negative_status"] = "found"
        elif item.get("hard_negative_status") == "no_hard_negative_found":
            out["hard_negative_status"] = "no_hard_negative_found"
        else:
            out["hard_negative_status"] = "not_applicable"
        items.append(out)
    return items


def validate_blocked_evidence(item: dict, acquisition_records: list[dict], results_by_step: dict[str, dict], bv_labels: list[dict], doc_fn, unblind_maps: list[dict], c_adj: dict[tuple[str, str], str], hn_repl_map: dict[str, dict] | None = None, planned_positive_step_ids: list[str] | None = None) -> None:
    """P0-1: BLOCKED 项必须有 acquisition log 记录其 blocked_reason、blocked_at，且 positives/HN/no-positive 证据已被处理。
    finalizer 派生记录仅作汇总标记，不能替代来源证据；必须按 blocked_reason 分支核验真实冻结证据。"""
    item_id = item["item_id"]
    if not item.get("blocked_reason"):
        sys.exit(f"BLOCKED_WITHOUT_REASON: {item_id}")
    item_recs = [r for r in acquisition_records if r.get("item_id") == item_id]
    blocked_recs = [r for r in item_recs if r.get("blocked_reason")]
    if not blocked_recs or not all(r.get("blocked_reason") for r in blocked_recs):
        sys.exit(f"BLOCKED_EVIDENCE_MISSING: {item_id}")
    processed = any(
        r.get("step_type") in {"positive_search", "hard_negative_search", "no_positive_review"}
        for r in item_recs
    )
    if not processed:
        sys.exit(f"BLOCKED_EVIDENCE_INCOMPLETE: {item_id}")
    # P0-1: 按 blocked_reason 分支核验真实来源证据；从冻结 proposal snapshot 与 unblind map 联合核验
    reason = item["blocked_reason"]
    # P16-M-1: 记录的 blocked_reason 必须与最终 item reason 精确一致（finalizer 汇总与 A 采集期标记同源）
    for r in blocked_recs:
        if r["blocked_reason"] != reason:
            sys.exit(f"BLOCKED_REASON_RECORD_MISMATCH: {item_id} {r.get('step_id')}")
    # P15-P0-3: A_B_DISAGREEMENT_UNRESOLVED 枚举已删除（snapshot 冻结先于 B 盲审，人工不可预知分歧）；
    # 未裁决分歧一律 C_MISSING，残留旧枚举 → BLOCKED_REASON_UNKNOWN
    if reason == "HARD_NEGATIVE_REJECTED":
        # P12-M-1: 必须存在至少一个 rejected/uncertain sampled HN，且该 HN 无成功 r3 replacement（按冻结 replacement map 与最终派生结果机械核验）
        repl_map = hn_repl_map or {}
        last_derived: dict[tuple[str, str], str] = {}
        for um in unblind_maps:
            for e in um["map"].values():
                if e["proposal_type"] == "hard_negative":
                    last_derived[(e["item_id"], e["canonical_key"])] = e["derived"]
        unresolved = False
        for (iid, key), derived in last_derived.items():
            if iid != item_id or derived not in {"rejected", "uncertain"}:
                continue
            repl = repl_map.get(f"{item_id}@{key}")
            if repl:
                repl_key = repl["replacement_ref"].split("@", 1)[1]
                if last_derived.get((item_id, repl_key)) == "confirmed":
                    continue  # 该 rejected HN 已被 replacement confirmed 闭合，不构成阻塞证据
            unresolved = True
        if not unresolved:
            sys.exit(f"BLOCKED_EVIDENCE_MISSING: {item_id} no unresolved rejected/uncertain HN")
    elif reason == "NO_POSITIVE_VERIFICATION_FAILED":
        # P13-P0-4: 完整性已由 validate_dir 入口的共享 validator 统一核验；此处只做聚合语义判断
        item_bv = [r for r in bv_labels if r["item_id"] == item_id]
        if not item_bv:
            sys.exit(f"BLOCKED_EVIDENCE_MISSING: {item_id} no BV labels")
        if all(r["verification_label"] == "irrelevant" for r in item_bv):
            sys.exit(f"BLOCKED_EVIDENCE_CONFLICT: {item_id} BV labels all irrelevant but blocked as verification failed")
    elif reason == "C_ADJUDICATED_REJECTED":
        # P13-P0-2: 存在 disagreement pair 被 C 裁决为 irrelevant（已裁决拒绝，非未解决分歧）
        found_rejected = False
        for um in unblind_maps:
            for e in um["map"].values():
                if e["item_id"] == item_id and e["proposal_type"] == "positive_proposal" and e["derived"] == "disagreement":
                    c = c_adj.get((item_id, e["canonical_key"]))
                    if c is None:
                        sys.exit(f"BLOCKED_EVIDENCE_MISSING: {item_id} disagreement {e['canonical_key']} not adjudicated")
                    if c == "irrelevant":
                        found_rejected = True
                    elif c != "relevant":
                        sys.exit(f"BLOCKED_EVIDENCE_CONFLICT: {item_id} {e['canonical_key']} adjudicated {c} but blocked as C_ADJUDICATED_REJECTED")
        if not found_rejected:
            sys.exit(f"BLOCKED_EVIDENCE_MISSING: {item_id} no C=irrelevant adjudicated proposal")
    elif reason == "C_ADJUDICATION_INCONCLUSIVE":
        # P14-P0-1: 至少一个 disagreement pair 被 C 裁决为 partial/uncertain（已裁决但不明确；优先级最高，其余 pair 可为任意状态）
        found_inconclusive = any(
            c_adj.get((e["item_id"], e["canonical_key"])) in {"partially_relevant", "uncertain"}
            for um in unblind_maps for e in um["map"].values()
            if e["item_id"] == item_id and e["proposal_type"] == "positive_proposal" and e["derived"] == "disagreement"
        )
        if not found_inconclusive:
            sys.exit(f"BLOCKED_EVIDENCE_MISSING: {item_id} no partial/uncertain adjudicated proposal")
    elif reason == "C_MISSING":
        # P14-P0-1: 至少一个 disagreement pair 无 C 裁决（优先级低于 INCONCLUSIVE，其余 pair 可已裁决）
        found_missing = any(
            (e["item_id"], e["canonical_key"]) not in c_adj
            for um in unblind_maps for e in um["map"].values()
            if e["item_id"] == item_id and e["proposal_type"] == "positive_proposal" and e["derived"] == "disagreement"
        )
        if not found_missing:
            sys.exit(f"BLOCKED_EVIDENCE_MISSING: {item_id} no unadjudicated disagreement for C_MISSING")
    elif reason == "ACQUISITION_BLOCKED":
        # P12-P0-4: 删除无约束兜底；必须携带冻结 blocked_detail_code，并按 code 机械核验阻塞条件
        detail = item.get("blocked_detail_code")
        if detail not in BLOCKED_DETAIL_CODES:
            sys.exit(f"BLOCKED_DETAIL_CODE_UNKNOWN: {item_id} {detail}")
        pos_recs = [r for r in item_recs if r.get("step_type") == "positive_search"]
        if not pos_recs:
            sys.exit(f"BLOCKED_DETAIL_EVIDENCE_MISSING: {item_id} {detail}")
        if detail == "SEARCH_EXECUTED_NO_CANDIDATE":
            # P13-P0-3: logged step_ids 必须精确等于冻结计划的全部 positive_search step_ids（只记录一步/遗漏步骤不得通过），
            # 且每个 planned step 的执行结果存在且候选清单为空
            planned = set(planned_positive_step_ids or [])
            if not planned:
                sys.exit(f"BLOCKED_DETAIL_EVIDENCE_MISSING: {item_id} no planned positive steps provided")
            logged = {r["step_id"] for r in pos_recs}
            if logged != planned:
                sys.exit(f"BLOCKED_DETAIL_EVIDENCE_MISMATCH: {item_id} {detail} logged={sorted(logged)} planned={sorted(planned)}")
            for sid in planned:
                row = results_by_step.get(sid)
                if row is None or row["ordered_candidate_keys"]:
                    sys.exit(f"BLOCKED_DETAIL_EVIDENCE_MISMATCH: {item_id} {detail} step {sid}")
        else:  # CANDIDATE_REVIEW_INCOMPLETE
            # 至少一个已执行 positive_search step 的 reviewed 集合与候选集合不相等；logged 不得超出冻结计划
            planned = set(planned_positive_step_ids or [])
            logged = {r["step_id"] for r in pos_recs}
            if planned and not logged <= planned:
                sys.exit(f"BLOCKED_DETAIL_EVIDENCE_MISMATCH: {item_id} {detail} logged out of plan: {sorted(logged - planned)}")
            if not any(
                r["step_id"] in results_by_step
                and set(r.get("reviewed_canonical_keys", [])) != set(results_by_step[r["step_id"]]["ordered_candidate_keys"])
                for r in pos_recs
            ):
                sys.exit(f"BLOCKED_DETAIL_EVIDENCE_MISMATCH: {item_id} {detail}")
    else:
        sys.exit(f"BLOCKED_REASON_UNKNOWN: {item_id} {reason}")


def validate_no_positive(item: dict, plan_step_ids: list[str], bv_step_ids: list[str], results_by_step: dict[str, dict], bv_labels: list[dict], zero_candidate_ids: set[str] | None = None) -> None:
    """P0-6: no_positive 双审：每个 bv_step_id 必须已执行；执行结果为空集的物品必须被 receipt 显式记录；
    非空集时 B verification 标签必须恰好覆盖全部候选且全 irrelevant。"""
    evidence = item.get("no_positive_evidence", {})
    if sorted(evidence.get("executed_step_ids", [])) != sorted(plan_step_ids):
        sys.exit(f"NO_POSITIVE_EXECUTION_INCOMPLETE: {item['item_id']}")
    for sid in bv_step_ids:
        if sid not in results_by_step:
            sys.exit(f"B_VERIFICATION_STEP_NOT_EXECUTED: {item['item_id']} {sid}")
    expected_pairs = {(sid, k) for sid in bv_step_ids for k in results_by_step[sid]["ordered_candidate_keys"]}
    zero_candidates = zero_candidate_ids or set()
    if bv_step_ids:
        is_zero_candidate = all(not results_by_step[sid]["ordered_candidate_keys"] for sid in bv_step_ids)
        if is_zero_candidate != (item["item_id"] in zero_candidates):
            sys.exit(f"B_VERIFICATION_ZERO_CANDIDATE_MISMATCH: {item['item_id']}")
    if not expected_pairs:
        return
    # P13-P0-4: 完整性已由 validate_dir 入口的共享 validator 统一核验；此处只做聚合语义判断（覆盖相等 + 全 irrelevant）
    # P0-2: 覆盖主键统一为 (step_id, item_id, canonical_key)
    labeled_pairs = {(r["step_id"], r["item_id"], r["canonical_key"]) for r in bv_labels if r["item_id"] == item["item_id"]}
    expected_triples = {(sid, item["item_id"], k) for sid in bv_step_ids for k in results_by_step[sid]["ordered_candidate_keys"]}
    if expected_triples != labeled_pairs:
        sys.exit(f"B_VERIFICATION_COVERAGE_INCOMPLETE: {item['item_id']}")
    labels = {r["verification_label"] for r in bv_labels if r["item_id"] == item["item_id"]}
    if labels != {"irrelevant"}:
        sys.exit(f"B_VERIFICATION_AGGREGATION_FAILED: {item['item_id']} {sorted(labels)}")


def validate_hn_sample(gd: Path, validated: dict[str, bytes] | None = None) -> None:
    """HN sample 重算：与冻结算法输出精确相等。P20-P0-2：可信加载已核验字节的 gold_hn_sampler；
    P21-P0-1：输入优先消费已验证字节。"""
    sampler = _trusted_business_gd(gd, "gold_hn_sampler_py")
    sample = _rv_json(gd, validated, "gold_hn_qc_sample_list", "gold_hn_qc_sample_list.json")
    proposals = _rv_json(gd, validated, "gold_proposals_snapshot", "gold_proposals_snapshot.json", {"items": {}})["items"]
    candidates = {item_id: [hn["canonical_key"] for hn in item.get("hard_negatives", [])] for item_id, item in proposals.items()}
    candidates = {k: v for k, v in candidates.items() if v}
    expected = sampler._compute_stratified_sample(candidates, seed=sample["seed"], ratio=sample["ratio"])
    if {k: sorted(v) for k, v in expected.items()} != {k: sorted(v) for k, v in sample["sampled"].items() if v}:
        sys.exit("HN_SAMPLE_ALGORITHM_MISMATCH")


def validate_disagreement_closed(gold: dict, unblind_maps: list[dict], c_adjudication: dict[tuple[str, str], str]) -> None:
    """分歧闭合：derived=disagreement 的 positive 必须有 C 裁决（任意 label，完整映射）或 item BLOCKED。"""
    status_by_item = {i["item_id"]: i["status"] for i in gold["items"]}
    for um in unblind_maps:
        for e in um["map"].values():
            if e["proposal_type"] == "positive_proposal" and e["derived"] == "disagreement":
                closed = (e["item_id"], e["canonical_key"]) in c_adjudication or status_by_item[e["item_id"]].startswith("BLOCKED")
                if not closed:
                    sys.exit(f"DISAGREEMENT_UNCLOSED: {e['item_id']} {e['canonical_key']}")


def _strategy_digest(raw: bytes, strategy: str) -> str:
    """P21-P0-1: 与 p8_freeze 冻结口径逐字一致的本地 digest（对已读取字节计算，不重开文件）。
    helper 被前置 sealed phase（manifest_v5）冻结不可修改，故消费方内联同口径实现。"""
    if strategy == "raw_bytes":
        return hashlib.sha256(raw).hexdigest()
    if strategy == "git_canonical_lf":
        return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
    if strategy == "json_canonical":
        obj = json.loads(raw.decode("utf-8"))
        canonical = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n"
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    if strategy == "jsonl_canonical":
        lines = [l for l in raw.decode("utf-8").splitlines() if l.strip()]
        canonical = "".join(json.dumps(json.loads(l), sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n" for l in lines)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    sys.exit(f"UNKNOWN_STRATEGY: {strategy}")


def _rv(gd: Path, validated: dict[str, bytes] | None, logical: str, filename: str) -> bytes | None:
    """P21-P0-1/P22-P0-2: validated 模式严格只返回映射内容——缺项 = optional absent（None），
    绝不磁盘 fallback（未冻结的 C 裁决/replacement map/日志不得进入验证链）；
    validated=None（仅单元级直接调用）时单次读取磁盘。返回 None 表示可选输入不存在。"""
    if validated is not None:
        return validated.get(logical)
    p = gd / filename
    return p.read_bytes() if p.exists() else None


def _rv_json(gd: Path, validated: dict[str, bytes] | None, logical: str, filename: str, default=None):
    raw = _rv(gd, validated, logical, filename)
    return json.loads(raw.decode("utf-8")) if raw is not None else default


def _rv_jsonl(gd: Path, validated: dict[str, bytes] | None, logical: str, filename: str) -> list[dict]:
    raw = _rv(gd, validated, logical, filename)
    if raw is None:
        return []
    return [json.loads(l) for l in raw.decode("utf-8").splitlines() if l.strip()]


def _load_search_results(gd: Path, validated: dict[str, bytes] | None = None) -> dict[str, dict]:
    """M-4: 直接读取 A/B verification 两个 component 文件并合并，避免依赖半成品 merged 文件。
    M-1: 显式拒绝重复 step_id。P21-P0-1: 优先消费已验证字节。"""
    results: dict[str, dict] = {}
    for logical, filename in (("gold_search_results_a", "gold_search_results_a.jsonl"),
                              ("gold_search_results_bv", "gold_search_results_bv.jsonl")):
        for row in _rv_jsonl(gd, validated, logical, filename):
            if row["step_id"] in results:
                sys.exit(f"DUPLICATE_STEP_ID: {row['step_id']}")
            results[row["step_id"]] = row
    return results


_CORPUS_IDENTITY: tuple | None = None


def _verify_corpus_inputs(gd: Path) -> None:
    """P23-语料门: final validator 的 doc_text 读取同样经过语料验证门（与 read_access/builder 同一契约）：
    upstream_inputs_sha 按条目核验字节 + p8_corpus_db digest + classic freeze 记录比对 + 每文件 git blob 身份；
    缓存绑定身份三元组，digest 每次重算（gd 参数版：镜像场景用镜像 manifest/条目）。"""
    global _CORPUS_IDENTITY
    import subprocess
    manifest_raw = (gd / "gold_manifest.json").read_bytes()
    manifest_sha = hashlib.sha256(manifest_raw).hexdigest()
    entries = json.loads(manifest_raw.decode("utf-8")).get("entries", {})
    up_entry = entries.get("upstream_inputs_sha")
    if up_entry is None or up_entry.get("strategy") != "json_canonical":
        sys.exit("CORPUS_INPUT_NOT_FROZEN: upstream_inputs_sha (entry missing or unexpected strategy)")
    up_path = Path(up_entry["path"])
    up_path = up_path.resolve() if up_path.is_absolute() else (REPO / up_path).resolve()
    if not up_path.exists():
        sys.exit("CORPUS_INPUT_NOT_FROZEN: upstream_inputs_sha")
    up_raw = up_path.read_bytes()
    up = json.loads(up_raw.decode("utf-8"))
    up_canonical = json.dumps(up, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n"
    if hashlib.sha256(up_canonical.encode("utf-8")).hexdigest() != up_entry["sha256"]:
        sys.exit("UPSTREAM_INPUTS_SHA_DRIFT: upstream_inputs_sha.json (bytes vs frozen entry)")
    db_entry = entries.get("p8_corpus_db")
    if db_entry is None:
        sys.exit("CORPUS_INPUT_NOT_FROZEN: p8_corpus_db")
    db_path = Path(db_entry["path"])
    db_path = db_path.resolve() if db_path.is_absolute() else (REPO / db_path).resolve()
    if not db_path.exists():
        sys.exit("CORPUS_DB_DRIFT: p8_corpus_db (file missing)")
    db_digest = hashlib.sha256(db_path.read_bytes()).hexdigest()
    if db_digest != db_entry["sha256"]:
        sys.exit("CORPUS_DB_DRIFT: p8_corpus_db")
    classic_raw = (P8 / "classic_texts_freeze.json").read_bytes()
    classic_digest = hashlib.sha256(classic_raw).hexdigest()
    if classic_digest != up.get("classic_texts_freeze_sha256"):
        sys.exit("CLASSIC_FREEZE_DRIFT: classic_texts_freeze.json")
    identity = (manifest_sha, db_digest, classic_digest)
    if _CORPUS_IDENTITY == identity:
        return
    freeze = json.loads(classic_raw.decode("utf-8"))
    for f in freeze["files"]:
        proc = subprocess.run(["git", "-C", str(REPO), "rev-parse", f"{f['commit']}:{f['path']}"], capture_output=True)
        if proc.returncode != 0 or proc.stdout.decode().strip() != f["blob_sha"]:
            sys.exit(f"CLASSIC_BLOB_IDENTITY_MISMATCH: {f['path']}")
    _CORPUS_IDENTITY = identity


def _default_doc_text(gd: Path, key: str) -> str:
    # P23-语料门: doc_text 读取前经过同一语料验证门（evidence quote 校验不得基于漂移语料）
    _verify_corpus_inputs(gd)
    # P20-P0-2: 可信加载已核验字节的 retriever（gd manifest 条目；镜像场景为镜像合成实现）
    retriever = _trusted_business_gd(gd, "retriever_py")
    return retriever.doc_text(key)["text"]


def validate_dir(gd: Path, doc_text_fn=None, gold: dict | None = None, acquisition_log_path: Path | None = None, validated: dict[str, bytes] | None = None) -> None:
    # P21-P0-1: validated 提供时（finalizer/CLI 预检已单次读取+核验）全部输入从已验证字节解析，不再重开文件
    gold = gold or _rv_json(gd, validated, "gold_v1", "gold_v1.json")
    validate_structure(gold)
    results_by_step = _load_search_results(gd, validated)
    search_plans = (_rv_json(gd, validated, "gold_search_plans", "gold_search_plans.json", {"plans": []}) or {}).get("plans", [])
    bv_plans = (_rv_json(gd, validated, "gold_b_verification_plans", "gold_b_verification_plans.json", {"plans": []}) or {}).get("plans", [])
    search_steps_by_item = {p["item_id"]: p["steps"] for p in search_plans}
    bv_steps_by_item = {p["item_id"]: p["steps"] for p in bv_plans}
    bv_labels = _rv_jsonl(gd, validated, "gold_b_verification_labels", "gold_b_verification_labels.jsonl")
    # P12-P0-2: BV packet 行供共用 validator（镜像 E2E 时 gd≠工具目录，不得用 __file__ 推路径）
    bv_packet_rows = _rv_jsonl(gd, validated, "gold_b_verification_packet", "gold_b_verification_packet.jsonl")
    # P12-M-1: 冻结 replacement map 供 HARD_NEGATIVE_REJECTED 分支机械核验
    hn_repl_map: dict[str, dict] = {}
    repl_data = _rv_json(gd, validated, "gold_hn_replacement_map", "gold_hn_replacement_map.json")
    if repl_data is not None:
        for repl in repl_data.get("replacements", []):
            if repl.get("original_hn_ref"):
                hn_repl_map[repl["original_hn_ref"]] = repl
    # P0-5: 优先从显式 staging 路径读取 acquisition log，否则回退到正式日志
    if acquisition_log_path is not None:
        acquisition_records = _load_jsonl(acquisition_log_path)
    else:
        acquisition_records = _rv_jsonl(gd, validated, "gold_acquisition_log", "gold_acquisition_log.jsonl")
        if not acquisition_records:
            acquisition_records = _rv_jsonl(gd, validated, "gold_acquisition_log_a", "gold_acquisition_log_a.jsonl")
    # P0-5: 读取 B verification 零候选 receipt
    bv_receipt = _rv_json(gd, validated, "B_VERIFICATION_PACKET_RECEIPT", "B_VERIFICATION_PACKET_RECEIPT.json")
    zero_candidate_ids = set(bv_receipt.get("zero_candidate_item_ids", [])) if bv_receipt else set()
    # P0-6: zero_candidate_item_ids 必须与实际执行结果精确匹配
    actual_zero_candidates = set()
    for item in gold["items"]:
        bv_steps = bv_steps_by_item.get(item["item_id"], [])
        bv_step_ids_all = [s["step_id"] for s in bv_steps if s["step_type"] == "b_verification"]
        if bv_step_ids_all and all(sid in results_by_step and not results_by_step[sid]["ordered_candidate_keys"] for sid in bv_step_ids_all):
            actual_zero_candidates.add(item["item_id"])
    if actual_zero_candidates != zero_candidate_ids:
        sys.exit(f"ZERO_CANDIDATE_SET_MISMATCH: receipt={sorted(zero_candidate_ids)} actual={sorted(actual_zero_candidates)}")
    doc_fn = doc_text_fn or (lambda k: _default_doc_text(gd, k))
    # P13-P0-4: 入口对完整 BV packet+labels 调用一次共享 validator（零候选残留 label、anchored 残留异常 label、packet 重复三元组均在此拦截）；分支函数只做聚合语义判断
    _shared_bv_validator(gd, bv_packet_rows, bv_labels)
    unblind_maps = []
    if validated is not None:
        # P21-P0-1: 从已验证字节收集全部轮次 unblind map（不再 glob 重开文件）
        for k in sorted(validated):
            if k.startswith("gold_blind_unblind_map_r"):
                unblind_maps.append(json.loads(validated[k].decode("utf-8")))
    else:
        for p in sorted(gd.glob("gold_blind_unblind_map_r*.json")):
            unblind_maps.append(json.loads(p.read_bytes().decode("utf-8")))
    # P13-P0-2/P14-M-2/P29-中优: c_adj 为完整四态映射；加载逻辑与 finalizer 共用
    # （拒绝目标缺字段/重复 pair/非四态/空 rationale/越权目标——pending 集合由各轮 unblind map 派生）
    c_adj = load_c_adjudication(gd, validated, pending_keys=pending_c_adjudication_keys(unblind_maps))
    # P16-P0-4: 与 finalizer 共用同一派生实现重算全部 112 项终态；逐 item 与 gold_v1 精确比较
    # status + blocked_reason + blocked_detail_code（TERMINAL_STATE_MISMATCH），拒绝低优先级/错误 reason
    proposals = _rv_json(gd, validated, "gold_proposals_snapshot", "gold_proposals_snapshot.json", {"items": {}})["items"]
    sample = _rv_json(gd, validated, "gold_hn_qc_sample_list", "gold_hn_qc_sample_list.json", {"sampled": {}})
    bv_labels_by_item: dict[str, list[dict]] = {}
    for r in bv_labels:
        bv_labels_by_item.setdefault(r["item_id"], []).append(r)
    recomputed = {i["item_id"]: i for i in derive_final_items(proposals, unblind_maps, bv_labels_by_item, c_adj, sample["sampled"], hn_repl_map, zero_candidate_ids)}
    # P17-P0-2/P18-P0-3: 冻结定义/proposal/重算/产物四方 item_id 集合精确相等（拒绝重复代替遗漏、额外 ID）；
    # definitions 缺失直接失败（不得 if exists 跳过；其冻结 SHA 已由动态输入预检保证）
    gold_ids = [i["item_id"] for i in gold["items"]]
    if len(set(gold_ids)) != len(gold_ids):
        sys.exit(f"DUPLICATE_ITEM_ID_IN_GOLD: {sorted({x for x in gold_ids if gold_ids.count(x) > 1})[:5]}")
    defs_raw = _rv(gd, validated, "gold_item_definitions", "gold_item_definitions.json")
    if defs_raw is None:
        sys.exit("ITEM_DEFINITIONS_MISSING")
    def_ids = {d["item_id"] for d in json.loads(defs_raw.decode("utf-8"))["items"]}
    if def_ids != set(gold_ids):
        sys.exit(f"ITEM_SET_MISMATCH_DEFINITIONS: missing={sorted(def_ids - set(gold_ids))[:5]} extra={sorted(set(gold_ids) - def_ids)[:5]}")
    if set(proposals) != set(gold_ids):
        sys.exit(f"ITEM_SET_MISMATCH_PROPOSALS: missing={sorted(set(proposals) - set(gold_ids))[:5]} extra={sorted(set(gold_ids) - set(proposals))[:5]}")
    if set(recomputed) != set(gold_ids):
        sys.exit(f"ITEM_SET_MISMATCH_RECOMPUTED: missing={sorted(set(recomputed) - set(gold_ids))[:5]} extra={sorted(set(gold_ids) - set(recomputed))[:5]}")
    for item in gold["items"]:
        search_steps = search_steps_by_item.get(item["item_id"], [])
        bv_steps = bv_steps_by_item.get(item["item_id"], [])
        pos_steps = [s["step_id"] for s in search_steps if s["step_type"] == "positive_search"]
        bv_step_ids = [s["step_id"] for s in bv_steps if s["step_type"] == "b_verification"]
        # P16-P0-4: 精确比较重算终态（confirmed+irrelevant 必须 anchored；声明低优先级/错误 reason 均拒绝）
        exp = recomputed.get(item["item_id"])
        if (exp is None or exp["status"] != item["status"]
                or exp.get("blocked_reason") != item.get("blocked_reason")
                or exp.get("blocked_detail_code") != item.get("blocked_detail_code")):
            sys.exit(f"TERMINAL_STATE_MISMATCH: {item['item_id']} expected_status={exp and exp['status']} expected_reason={exp and exp.get('blocked_reason')}")
        if item["status"].startswith("BLOCKED"):
            validate_blocked_evidence(item, acquisition_records, results_by_step, bv_labels, doc_fn, unblind_maps, c_adj, hn_repl_map, pos_steps)
            continue
        hn_step_ids = [s["step_id"] for s in search_steps if s["step_type"] == "hard_negative_search"]
        validate_reviewed_coverage(item["item_id"], pos_steps + hn_step_ids, results_by_step, acquisition_records)
        if item["status"] == "anchored":
            validate_positives(item, results_by_step, doc_fn)
        elif item["status"] == "no_relevant_document_found_under_frozen_plan":
            validate_no_positive(item, pos_steps, bv_step_ids, results_by_step, bv_labels, zero_candidate_ids)
    validate_hn_sample(gd, validated=validated)
    validate_disagreement_closed(gold, unblind_maps, c_adj)


def _trusted_one(logical: str, entry: dict, repo_root: Path, err: str):
    """P19-P0-1/P0-2: 单模块可信加载（TOCTOU 闭合）：唯一一次 read_bytes → 策略核验
    （raw_bytes / git_canonical_lf 归一化）→ compile(validated_bytes)+exec 注入新模块，
    绝不让 loader 二次打开源文件；执行失败安全恢复原 sys.modules 条目。"""
    import types
    path = Path(entry["path"])
    path = path.resolve() if path.is_absolute() else (repo_root / path).resolve()
    if not path.exists():
        sys.exit(f"{err}: {logical} (file missing)")
    validated_bytes = path.read_bytes()
    strategy = entry.get("strategy")
    if strategy == "raw_bytes":
        digest = hashlib.sha256(validated_bytes).hexdigest()
    elif strategy == "git_canonical_lf":
        digest = hashlib.sha256(validated_bytes.replace(b"\r\n", b"\n")).hexdigest()
    else:
        sys.exit(f"{err}: {logical} (unsupported strategy for trusted load: {strategy})")
    if digest != entry["sha256"]:
        sys.exit(f"{err}: {logical} (independent SHA mismatch)")
    mod_name = path.stem
    saved = sys.modules.get(mod_name)
    mod = types.ModuleType(mod_name)
    mod.__file__ = str(path)
    sys.modules[mod_name] = mod
    try:
        exec(compile(validated_bytes, str(path), "exec"), mod.__dict__)
    except BaseException:
        if saved is not None:
            sys.modules[mod_name] = saved
        else:
            sys.modules.pop(mod_name, None)
        raise
    return mod


def _trusted_chain(entries: dict, repo_root: Path, err: str):
    """P19-M-1: 两级信任链事务加载（p8_freeze → phase9a_manifest）；任一级失败恢复两级原缓存。"""
    dep_entry = entries.get("p8_freeze_py")
    if dep_entry is None or dep_entry.get("strategy") != "raw_bytes":
        sys.exit(f"{err}: p8_freeze_py (entry missing or strategy not raw_bytes)")
    dep_saved = sys.modules.get("p8_freeze")

    def _restore_dep() -> None:
        if dep_saved is not None:
            sys.modules["p8_freeze"] = dep_saved
        else:
            sys.modules.pop("p8_freeze", None)

    _trusted_one("p8_freeze_py", dep_entry, repo_root, err)
    helper_entry = entries.get("phase9a_manifest_py")
    if helper_entry is None or helper_entry.get("strategy") != "raw_bytes":
        _restore_dep()
        sys.exit(f"{err}: phase9a_manifest_py (entry missing or strategy not raw_bytes)")
    try:
        return _trusted_one("phase9a_manifest_py", helper_entry, repo_root, err)
    except BaseException:
        _restore_dep()
        raise


def _trusted_business_gd(gd: Path, logical: str):
    """P20-P0-2: 业务模块可信加载（gd 参数版：镜像 E2E 时从镜像 manifest 取条目）——
    _trusted_one 返回已验证字节的模块对象；调用方只使用返回对象，绝不再普通 import。"""
    manifest = json.loads((gd / "gold_manifest.json").read_text(encoding="utf-8"))
    entry = manifest.get("entries", {}).get(logical)
    if entry is None:
        sys.exit(f"TRUST_CHAIN_NOT_FROZEN: {logical} (entry missing)")
    return _trusted_one(logical, entry, REPO, "TRUST_CHAIN_NOT_FROZEN")


def _read_verified_bytes(entry: dict, name: str) -> bytes:
    """P21-P0-1: 单次读取 + 本地同口径 digest 核验（不依赖 helper 重读）。"""
    path = Path(entry["path"])
    path = path.resolve() if path.is_absolute() else (REPO / path).resolve()
    if not path.exists():
        sys.exit(f"DYNAMIC_INPUT_NOT_FROZEN: {name} (file missing)")
    raw = path.read_bytes()
    if _strategy_digest(raw, entry["strategy"]) != entry["sha256"]:
        sys.exit(f"DYNAMIC_INPUT_NOT_FROZEN: {name} (SHA drift)")
    return raw


def verify_and_read_inputs(gd: Path) -> dict[str, bytes]:
    """P21-P0-1: 单次读取全部动态输入字节并按冻结策略独立核验；返回不可变字节映射供
    validate_dir 消费（verify→parse 窗口闭合；finalizer 与 CLI 共用同一实现）。"""
    manifest = json.loads((gd / "gold_manifest.json").read_bytes().decode("utf-8"))
    entries = manifest.get("entries", {})
    rounds = sorted({int(k.split("_r")[1].split(".")[0]) for k in entries if "gold_blind_review_packet_r" in k})
    required = [
        "gold_proposals_snapshot", "gold_hn_qc_sample_list",
        "gold_search_plans", "gold_b_verification_plans",
        "gold_search_results_a", "gold_search_results_bv",
        "gold_b_verification_labels", "gold_b_verification_packet",
        "B_VERIFICATION_PACKET_RECEIPT", "gold_item_definitions", "upstream_inputs_sha",
    ]
    for r in rounds:
        required.append(f"gold_blind_unblind_map_r{r}")
    validated: dict[str, bytes] = {}
    for name in required:
        entry = entries.get(name)
        if entry is None:
            sys.exit(f"DYNAMIC_INPUT_NOT_FROZEN: {name} (entry missing)")
        validated[name] = _read_verified_bytes(entry, name)
    # 可选输入：条目存在则同样单次读取+核验入 validated（不存在则 validate_dir 内部 fallback）
    for name in ("gold_hn_replacement_map", "gold_c_adjudication", "gold_acquisition_log_a", "gold_acquisition_log"):
        if name in entries:
            validated[name] = _read_verified_bytes(entries[name], name)
    return validated


def _rel_path(p: Path) -> str:
    """P22-P0-1: 与 helper _rel 口径一致——仓库根相对 posix 路径；目录外（tmp 镜像）原样保存。"""
    try:
        return p.resolve().relative_to(REPO).as_posix()
    except ValueError:
        return str(p)


def _freeze_resume(journal_dir: Path, manifest_path: Path) -> None:
    """P24-P0-3/P25-P0-5: 崩溃恢复/发布阶段（同一实现）——
    冲突门前置（任何修改之前）：manifest 既有条目只能缺失或与 journal 三元组完全一致，
    同名异绑定 fail-closed（FREEZE_RESUME_CONFLICT，manifest 与目标均不修改，append-only 不被 resume 绕过）；
    journal 副本自身 digest 不符 → FREEZE_JOURNAL_CORRUPT。
    然后从 journal 字节副本幂等重放：目标 digest 已匹配则跳过；否则 tmp→核验→replace；
    全部就位后原子追加 manifest（条目已一致则不写），最后删除 journal。"""
    journal = json.loads((journal_dir / "journal.json").read_bytes().decode("utf-8"))
    manifest = json.loads(manifest_path.read_bytes().decode("utf-8")) if manifest_path.exists() else {"schema_version": "1.0", "stage": None, "entries": {}}
    # P25-P0-5: 冲突门 + 副本核验（全部在目标/manifest 修改之前）
    for item in journal["items"]:
        copy_path = journal_dir / f"{item['name']}.bytes"
        if not copy_path.exists() or _strategy_digest(copy_path.read_bytes(), item["strategy"]) != item["digest"]:
            sys.exit(f"FREEZE_JOURNAL_CORRUPT: {item['name']} (journal copy digest mismatch)")
        want = {"path": item["manifest_path"], "strategy": item["strategy"], "sha256": item["digest"]}
        existing = manifest["entries"].get(item["name"])
        if existing is not None and existing != want:
            sys.exit(f"FREEZE_RESUME_CONFLICT: {item['name']} existing entry differs from journal (append-only violated)")
    # P26-P0-4: stage 门——journal 记录事务启动 stage；resume 时当前 stage 必须与事务允许状态一致：
    # sealed 下仅当全部条目三元组已完全一致才允许幂等目标重放与 journal 清理；
    # 缺失/不一致 → 拒绝（不得向 sealed manifest 新增条目）；非 sealed 下 stage 必须等于启动 stage
    stage_now = manifest.get("stage")
    if stage_now == "sealed":
        for item in journal["items"]:
            want = {"path": item["manifest_path"], "strategy": item["strategy"], "sha256": item["digest"]}
            if manifest["entries"].get(item["name"]) != want:
                sys.exit(f"FREEZE_RESUME_SEALED_REJECTED: {item['name']} (cannot add or differ entries in sealed manifest)")
    elif stage_now != journal.get("stage_at_start"):
        sys.exit(f"FREEZE_RESUME_STAGE_MISMATCH: journal started at {journal.get('stage_at_start')}, manifest now {stage_now}")
    # 发布目标（幂等）
    for item in journal["items"]:
        target = Path(item["target"])
        if target.exists() and _strategy_digest(target.read_bytes(), item["strategy"]) == item["digest"]:
            continue  # 已发布（幂等跳过）
        raw = (journal_dir / f"{item['name']}.bytes").read_bytes()
        tmp = target.with_name(target.name + ".tmp")
        tmp.write_bytes(raw)
        if _strategy_digest(tmp.read_bytes(), item["strategy"]) != item["digest"]:
            tmp.unlink(missing_ok=True)
            sys.exit(f"FREEZE_PREVALIDATED_PUBLISH_FAILED: {item['name']} (published bytes digest mismatch)")
        os.replace(tmp, target)
    # manifest 追加（幂等：条目已一致则不写）
    changed = False
    for item in journal["items"]:
        want = {"path": item["manifest_path"], "strategy": item["strategy"], "sha256": item["digest"]}
        if manifest["entries"].get(item["name"]) != want:
            manifest["entries"][item["name"]] = want
            changed = True
    if changed:
        tmp = manifest_path.with_name(manifest_path.name + ".tmp")
        tmp.write_bytes(json.dumps(manifest, ensure_ascii=False, indent=1).encode("utf-8") + b"\n")
        json.loads(tmp.read_bytes().decode("utf-8"))  # 写后校验：不可解析即中断，不替换
        os.replace(tmp, manifest_path)
    shutil.rmtree(journal_dir)


def freeze_prevalidated(manifest_path: Path, items: dict[str, tuple[Path, str, str, bytes]]) -> None:
    """P22-P0-1/P23-P0-2/P23-P0-3/P24-P0-3: 多文件原子冻结事务（journal + resume）：
    阶段0 若存在未完成 journal → 先 resume（幂等收敛上次崩溃现场）；
    阶段1 全量冲突检查（{path, strategy, sha256} 三元组精确；sealed 同口径；任何失败 manifest/磁盘不变）；
    阶段2 写 journal（意图清单 + 全部 validated bytes 副本）——journal 完整落盘后才动目标文件；
    阶段3+4 复用 _freeze_resume：逐目标 tmp→核验→replace，全部就位后原子追加 manifest，最后删 journal。
    崩溃语义：manifest 只在全部目标就位后更新；任何中途失败现场 = manifest 未含新条目（消费方 verify 拒绝）
    + journal 存在 → 下次调用 resume 从副本幂等收敛，不存在“部分发布且不可恢复”终态。
    items: {logical: (path, strategy, validated_digest, validated_bytes)}。"""
    journal_dir = manifest_path.parent / "freeze_journal.tmp"
    staging_dir = manifest_path.parent / "freeze_journal.staging"
    # 阶段0a（P25-P0-4）: 未激活 staging 残留（上次阶段2崩溃）→ 安全丢弃（未激活 = 未生效，不会阻塞恢复）
    if staging_dir.exists():
        shutil.rmtree(staging_dir)
    # 阶段0b: 已激活 journal → resume（幂等收敛上次崩溃现场）
    if journal_dir.exists():
        _freeze_resume(journal_dir, manifest_path)
    manifest = json.loads(manifest_path.read_bytes().decode("utf-8")) if manifest_path.exists() else {"schema_version": "1.0", "stage": None, "entries": {}}
    sealed = manifest.get("stage") == "sealed"
    # 阶段1：精确冲突检查（写入前完成全部检查）
    for name, (p, strategy, digest, _raw) in items.items():
        existing = manifest["entries"].get(name)
        want = {"path": _rel_path(p), "strategy": strategy, "sha256": digest}
        if sealed:
            if existing != want:
                sys.exit(f"FREEZE_PREVALIDATED_CONFLICT: manifest sealed; {name}")
        elif existing is not None and existing != want:
            sys.exit(f"FREEZE_PREVALIDATED_CONFLICT: {name} existing entry differs (append-only violated)")
    if sealed:
        return  # 幂等核验通过，不写盘
    # 阶段2（P25-P0-4）: 先在独立 staging 目录完整写入并核验 journal，再目录级原子 rename 激活——
    # 副本/journal.json 写入中崩溃只留未激活 staging（下次调用安全丢弃），不会出现“目录存在但 journal.json 缺失”的永久阻塞
    staging_dir.mkdir(parents=True)
    journal_items = []
    for name, (p, strategy, digest, raw) in items.items():
        (staging_dir / f"{name}.bytes").write_bytes(raw)
        journal_items.append({"name": name, "target": str(p), "manifest_path": _rel_path(p), "strategy": strategy, "digest": digest})
    jtmp = staging_dir / "journal.json.tmp"
    # P26-P0-4: journal 记录事务启动 stage（resume 的 stage 门基准）
    jtmp.write_bytes(json.dumps({"schema_version": "1.0", "stage_at_start": manifest.get("stage"), "items": journal_items}, ensure_ascii=False, indent=1).encode("utf-8") + b"\n")
    os.replace(jtmp, staging_dir / "journal.json")
    # 激活前核验 staging 完整性（全部副本 digest 匹配才激活）
    _staged = json.loads((staging_dir / "journal.json").read_bytes().decode("utf-8"))
    for item in _staged["items"]:
        copy_path = staging_dir / f"{item['name']}.bytes"
        if not copy_path.exists() or _strategy_digest(copy_path.read_bytes(), item["strategy"]) != item["digest"]:
            shutil.rmtree(staging_dir)
            sys.exit(f"FREEZE_JOURNAL_STAGING_CORRUPT: {item['name']}")
    # 目录级原子激活（此刻 journal_dir 必不存在：阶段0 已清理）
    os.rename(staging_dir, journal_dir)
    # 阶段3+4：发布目标 + 追加 manifest + 清 journal（与崩溃恢复同一实现，幂等）
    _freeze_resume(journal_dir, manifest_path)


def freeze_validated_snapshot(pg: Path, defs_ids: set[str]) -> None:
    """P21-P0-1/P22-P0-1: Task 10 冻结协议——单次读取四输入字节 → 本地同口径 digest →
    对 snapshot 字节执行 validate_proposals_snapshot → freeze_prevalidated 用已验证 digest 原子追加
    （不再读取源文件：竞态窗口不存在；任何失败发生在写入前，manifest 字节不变）。"""
    files = {
        "gold_proposals_snapshot": (pg / "gold_proposals_snapshot.json", "json_canonical"),
        "gold_search_results_a": (pg / "gold_search_results_a.jsonl", "jsonl_canonical"),
        "gold_access_log_a": (pg / "gold_access_log_a.jsonl", "jsonl_canonical"),
        "gold_acquisition_log_a": (pg / "gold_acquisition_log_a.jsonl", "jsonl_canonical"),
    }
    items: dict[str, tuple[Path, str, str, bytes]] = {}
    for name, (p, strategy) in files.items():
        raw = p.read_bytes()
        digest = _strategy_digest(raw, strategy)
        if name == "gold_proposals_snapshot":
            validate_proposals_snapshot(json.loads(raw.decode("utf-8")), expected_item_ids=defs_ids)
        items[name] = (p, strategy, digest, raw)
    freeze_prevalidated(pg / "gold_manifest.json", items)


def _main_impl(gd: Path, argv: list[str]) -> None:
    """P22-P0-3/P23-P0-4: CLI 业务实现——由独立 launcher（gold_launch.py）调用（launcher 已两级可信加载
    并核验 gold_validate_py 条目；本模块即已验证字节）。全量动态输入单次读取+核验后以 validated 字节执行
    validate_dir（声明与实现一致；不再需要 _cli_precheck 自证）。"""
    validated = verify_and_read_inputs(gd)
    validate_dir(gd, validated=validated)
    print("gold_validate passed")


if __name__ == "__main__":
    # P23-P0-4: 直接执行已禁用——生产入口统一走独立冻结的 gold_launch.py：
    # python docs/phase9a/gold/gold_launch.py gold_validate_py --gold-dir DIR
    sys.exit("DIRECT_EXECUTION_DISABLED: use gold_launch.py gold_validate_py --gold-dir DIR")
```

reconcile_gold.py（完整生产版）：
```python
"""Phase 9A-Gold：对账脚本（完整生产版）。"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

STRATEGY_FN = None  # 延迟初始化（由两级可信加载提供，不再普通 import）
REPO = Path(__file__).resolve().parent.parent.parent.parent
PG = REPO / "docs" / "phase9a" / "gold"


def _trusted_one(logical: str, entry: dict, repo_root: Path, err: str):
    """P19-P0-1/P21-P0-3: 单模块可信加载（TOCTOU 闭合；自包含 import）。"""
    import hashlib
    import types
    path = Path(entry["path"])
    path = path.resolve() if path.is_absolute() else (repo_root / path).resolve()
    if not path.exists():
        sys.exit(f"{err}: {logical} (file missing)")
    validated_bytes = path.read_bytes()
    strategy = entry.get("strategy")
    if strategy == "raw_bytes":
        digest = hashlib.sha256(validated_bytes).hexdigest()
    elif strategy == "git_canonical_lf":
        digest = hashlib.sha256(validated_bytes.replace(b"\r\n", b"\n")).hexdigest()
    else:
        sys.exit(f"{err}: {logical} (unsupported strategy for trusted load: {strategy})")
    if digest != entry["sha256"]:
        sys.exit(f"{err}: {logical} (independent SHA mismatch)")
    mod_name = path.stem
    saved = sys.modules.get(mod_name)
    mod = types.ModuleType(mod_name)
    mod.__file__ = str(path)
    sys.modules[mod_name] = mod
    try:
        exec(compile(validated_bytes, str(path), "exec"), mod.__dict__)
    except BaseException:
        if saved is not None:
            sys.modules[mod_name] = saved
        else:
            sys.modules.pop(mod_name, None)
        raise
    return mod


def _trusted_chain(entries: dict, repo_root: Path, err: str):
    """P19-M-1/P21-P0-3: 两级信任链事务加载（p8_freeze → phase9a_manifest）；任一级失败恢复两级原缓存。"""
    dep_entry = entries.get("p8_freeze_py")
    if dep_entry is None or dep_entry.get("strategy") != "raw_bytes":
        sys.exit(f"{err}: p8_freeze_py (entry missing or strategy not raw_bytes)")
    dep_saved = sys.modules.get("p8_freeze")

    def _restore_dep() -> None:
        if dep_saved is not None:
            sys.modules["p8_freeze"] = dep_saved
        else:
            sys.modules.pop("p8_freeze", None)

    _trusted_one("p8_freeze_py", dep_entry, repo_root, err)
    helper_entry = entries.get("phase9a_manifest_py")
    if helper_entry is None or helper_entry.get("strategy") != "raw_bytes":
        _restore_dep()
        sys.exit(f"{err}: phase9a_manifest_py (entry missing or strategy not raw_bytes)")
    try:
        return _trusted_one("phase9a_manifest_py", helper_entry, repo_root, err)
    except BaseException:
        _restore_dep()
        raise


def _init_strategies(gd: Path) -> None:
    global STRATEGY_FN
    if STRATEGY_FN is not None:
        return
    # P21-P0-3/P23-P0-5: 用调用方显式 gd 的 manifest（镜像场景 gd≠默认 PG，不再 __file__ 推导），
    # 经两级可信加载取已核验 helper（不再普通 import 自证）
    manifest = json.loads((gd / "gold_manifest.json").read_text(encoding="utf-8"))
    pm = _trusted_chain(manifest.get("entries", {}), REPO, "TRUST_CHAIN_NOT_FROZEN")
    STRATEGY_FN = pm.STRATEGY_FN


def json_canonical_sha(payload: dict) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n").hexdigest()


def check_receipt_manifest_binding(receipt: dict, manifest: dict) -> None:
    if receipt.get("manifest_sha256") != json_canonical_sha(manifest):
        sys.exit("RECEIPT_MANIFEST_SHA_MISMATCH")


def recompute_blind_id_set_sha(labels_path: Path) -> str:
    ids = sorted(json.loads(l)["blind_id"] for l in labels_path.open(encoding="utf-8") if l.strip())
    return hashlib.sha256(json.dumps(ids, ensure_ascii=False).encode("utf-8") + b"\n").hexdigest()


def expected_artifact_set(rounds: list[int]) -> set[str]:
    base = {
        "gold_v1.json", "gold_acquisition_log.jsonl", "gold_search_results.jsonl",
        "gold_access_log.jsonl", "gold_b_verification_labels.jsonl",
        "gold_b_verification_packet.jsonl", "B_VERIFICATION_PACKET_RECEIPT.json", "GOLD_CLOSURE.md",
        "gold_hn_qc_sample_list.json",
    }
    for r in rounds:
        base |= {
            f"gold_blind_review_packet_r{r}.jsonl", f"gold_b_labels_r{r}.jsonl",
            f"gold_blind_unblind_map_r{r}.json", f"BLIND_PACKET_RECEIPT_r{r}.json",
            f"B_LABEL_RECEIPT_r{r}.json",
        }
    return base


def check_disk_against_manifest(gd: Path, manifest: dict, artifacts: list[str]) -> None:
    """P0-1: verify each artifact file exists and its SHA/strategy matches the manifest entry. No artifact_meta required."""
    _init_strategies(gd)
    entries_by_name = {Path(e["path"]).name: e for e in manifest["entries"].values()}
    for name in artifacts:
        path = gd / name
        if not path.exists():
            sys.exit(f"ARTIFACT_SHA_MISMATCH: {name} missing")
        entry = entries_by_name.get(name)
        if entry is None:
            sys.exit(f"ARTIFACT_SHA_MISMATCH: {name} not in manifest")
        if STRATEGY_FN[entry["strategy"]](path) != entry["sha256"]:
            sys.exit(f"ARTIFACT_SHA_MISMATCH: {name}")


def check_receipt_meta_against_manifest(gd: Path, receipt: dict, manifest: dict) -> None:
    """P0-1: verify receipt artifact_meta SHA and strategy match manifest entries, and size if present."""
    entries_by_name = {Path(e["path"]).name: e for e in manifest["entries"].values()}
    for name in receipt["artifacts"]:
        entry = entries_by_name.get(name)
        if entry is None:
            sys.exit(f"ARTIFACT_SHA_MISMATCH: {name} not in manifest")
        meta = receipt.get("artifact_meta", {}).get(name, {})
        if meta.get("sha256") != entry["sha256"] or meta.get("strategy") != entry["strategy"]:
            sys.exit(f"RECEIPT_ARTIFACT_META_MISMATCH: {name}")
        if meta.get("size") not in (None, (gd / name).stat().st_size):
            sys.exit(f"ARTIFACT_SHA_MISMATCH: {name} size drift")


def check_artifact_shas(gd: Path, manifest: dict, receipt: dict) -> None:
    """P0-1: backward-compatible thin wrapper: verify both disk and receipt meta."""
    check_disk_against_manifest(gd, manifest, receipt["artifacts"])
    check_receipt_meta_against_manifest(gd, receipt, manifest)


def check_blind_chain(gd: Path, rounds: list[int]) -> None:
    """每轮 receipt 绑定链：packet receipt → label receipt → unblind map。"""
    for r in rounds:
        packet = gd / f"gold_blind_review_packet_r{r}.jsonl"
        labels = gd / f"gold_b_labels_r{r}.jsonl"
        pr = json.loads((gd / f"BLIND_PACKET_RECEIPT_r{r}.json").read_text(encoding="utf-8"))
        if pr["packet_sha256"] != hashlib.sha256(packet.read_bytes()).hexdigest():
            sys.exit(f"BLIND_PACKET_RECEIPT_CHAIN_BROKEN: r{r} packet sha")
        if pr["packet_lines"] != len([l for l in packet.open(encoding="utf-8") if l.strip()]):
            sys.exit(f"BLIND_PACKET_RECEIPT_CHAIN_BROKEN: r{r} lines")
        lr = json.loads((gd / f"B_LABEL_RECEIPT_r{r}.json").read_text(encoding="utf-8"))
        if lr["label_sha256"] != hashlib.sha256(labels.read_bytes()).hexdigest():
            sys.exit(f"LABEL_RECEIPT_CHAIN_BROKEN: r{r} label sha")
        if lr["packet_sha256"] != pr["packet_sha256"]:
            sys.exit(f"LABEL_RECEIPT_CHAIN_BROKEN: r{r} packet binding")
        # P29-P0-1: label receipt 的类型摘要必须回指该轮 packet receipt 的类型摘要（解盲校验的绑定源）
        if lr.get("types_sha256") != pr.get("types_sha256"):
            sys.exit(f"LABEL_RECEIPT_CHAIN_BROKEN: r{r} types binding")
        if lr["label_lines"] != len([l for l in labels.open(encoding="utf-8") if l.strip()]):
            sys.exit(f"LABEL_RECEIPT_CHAIN_BROKEN: r{r} label lines")
        if lr["blind_id_set_sha256"] != recompute_blind_id_set_sha(labels):
            sys.exit(f"LABEL_RECEIPT_CHAIN_BROKEN: r{r} blind_id set")
        um = json.loads((gd / f"gold_blind_unblind_map_r{r}.json").read_text(encoding="utf-8"))
        if um["packet_sha256"] != pr["packet_sha256"] or um["label_sha256"] != lr["label_sha256"]:
            sys.exit(f"UNBLIND_MAP_BINDING_BROKEN: r{r}")
        types = gd / f"gold_blind_packet_types_r{r}.json"
        # P0-6: sidecar 必须存在且 SHA 匹配，types keys 必须精确覆盖 packet blind_ids
        if not types.exists():
            sys.exit(f"TYPES_FILE_MISSING: r{r}")
        types_sha = hashlib.sha256(types.read_bytes()).hexdigest()
        if not pr.get("types_sha256") or types_sha != pr["types_sha256"]:
            sys.exit(f"UNBLIND_MAP_BINDING_BROKEN: r{r} types")
        types_data = json.loads(types.read_text(encoding="utf-8"))
        packet_blind_ids = {json.loads(l)["blind_id"] for l in packet.open(encoding="utf-8") if l.strip()}
        if set(types_data.get("types", {}).keys()) != packet_blind_ids:
            sys.exit(f"TYPES_COVERAGE_INCOMPLETE: r{r}")


def check_b_isolation(gd: Path) -> None:
    access_log = gd / "gold_access_log.jsonl"
    if access_log.exists():
        for l in access_log.open(encoding="utf-8"):
            if l.strip() and json.loads(l).get("role") == "curator_B":
                sys.exit("ACCESS_LOG_B_CORPUS_READ")


def _control_stats(gd: Path, rounds: list[int]) -> dict[str, int | float]:
    """从各轮类型 sidecar 重算 positive control 统计。"""
    total = reused = 0
    unique_refs = set()
    for r in rounds:
        path = gd / f"gold_blind_packet_types_r{r}.json"
        if not path.exists():
            continue
        types = json.loads(path.read_text(encoding="utf-8")).get("types", {})
        for meta in types.values():
            if meta.get("proposal_type") != "positive_control":
                continue
            total += 1
            ref = meta.get("source_positive_ref")
            if ref:
                unique_refs.add(ref)
            if meta.get("reused"):
                reused += 1
    return {
        "controls_total": total,
        "controls_unique": len(unique_refs),
        "controls_reused": reused,
        "control_reuse_rate": (reused / total) if total else 0.0,
    }


def check_stats(gd: Path, receipt: dict) -> None:
    gold = json.loads((gd / "gold_v1.json").read_text(encoding="utf-8"))
    stats = receipt.get("stats", {})
    anchored = sum(1 for i in gold["items"] if i["status"] == "anchored")
    no_positive = sum(1 for i in gold["items"] if i["status"] == "no_relevant_document_found_under_frozen_plan")
    blocked = sum(1 for i in gold["items"] if i["status"].startswith("BLOCKED"))
    if stats and (stats.get("anchored") != anchored or stats.get("no_positive") != no_positive or stats.get("blocked") != blocked):
        sys.exit("RECEIPT_STATS_MISMATCH")
    if receipt.get("acquisition_verdict") != gold["acquisition_verdict"]:
        sys.exit("RECEIPT_STATS_MISMATCH: verdict")
    manifest = json.loads((gd / "gold_manifest.json").read_text(encoding="utf-8"))
    rounds = sorted({int(k.split("_r")[1].split(".")[0]) for k in manifest["entries"] if "gold_blind_review_packet_r" in k})
    cstat = _control_stats(gd, rounds)
    for k in ("controls_total", "controls_unique", "controls_reused", "control_reuse_rate"):
        if stats.get(k) != cstat[k]:
            sys.exit(f"RECEIPT_STATS_MISMATCH: {k}")


def check_all_entries(gd: Path, manifest: dict) -> None:
    """P26-P0-5: 终态对账核验全部 manifest entries（不只 receipt artifacts）——逐个按条目策略重算磁盘 digest；
    采集后任何代码/数据/语料条目漂移 → ENTRY_DRIFT_AT_RECONCILE（不得通过终态对账）。"""
    _init_strategies(gd)
    for logical, entry in sorted(manifest["entries"].items()):
        path = Path(entry["path"])
        path = path.resolve() if path.is_absolute() else (REPO / path).resolve()
        if not path.exists() or STRATEGY_FN[entry["strategy"]](path) != entry["sha256"]:
            sys.exit(f"ENTRY_DRIFT_AT_RECONCILE: {logical}")


def _main_impl(gd: Path, argv: list[str]) -> None:
    """P22-P0-3/P23-P0-5: 业务实现——由独立 launcher（gold_launch.py）从已验证字节模块调用；
    gd 显式传入（不再 argparse --gold-dir、不再 __file__ 推导默认；镜像下读正确 manifest）。"""
    manifest = json.loads((gd / "gold_manifest.json").read_text(encoding="utf-8"))
    if manifest.get("stage") != "sealed":
        sys.exit("MANIFEST_STAGE_NOT_SEALED")
    # P26-P0-5: 全量 manifest entries 重算（采集后任何模块/数据漂移在终态对账被拒）
    check_all_entries(gd, manifest)
    if not (gd / "GOLD_RECEIPT.json").exists():
        sys.exit("RECEIPT_MISSING")
    receipt = json.loads((gd / "GOLD_RECEIPT.json").read_text(encoding="utf-8"))
    check_receipt_manifest_binding(receipt, manifest)
    rounds = sorted({int(k.split("_r")[1].split(".")[0]) for k in manifest["entries"] if "gold_blind_review_packet_r" in k})
    expected = expected_artifact_set(rounds)
    actual = set(receipt["artifacts"])
    if actual != expected:
        sys.exit(f"RECEIPT_ARTIFACT_SET_MISMATCH: missing={sorted(expected - actual)[:5]} extra={sorted(actual - expected)[:5]}")
    check_artifact_shas(gd, manifest, receipt)
    check_blind_chain(gd, rounds)
    check_b_isolation(gd)
    check_stats(gd, receipt)
    print("reconcile_gold passed")


if __name__ == "__main__":
    # P23-P0-4: 直接执行已禁用——Task 13 正式对账入口统一走独立冻结的 gold_launch.py：
    # python docs/phase9a/gold/gold_launch.py reconcile_gold_py --gold-dir docs/phase9a/gold
    sys.exit("DIRECT_EXECUTION_DISABLED: use gold_launch.py reconcile_gold_py --gold-dir DIR")
```

**v9 计划明确：** Task 8 两个脚本均为完整生产代码，无 TODO/补全委托。

- [ ] **Step 4: 冻结 validator + reconcile → 测试转绿 → Commit**

```python
import sys
from pathlib import Path
sys.path.insert(0, "docs/phase8/marriage-capability")
sys.path.insert(0, "docs/phase9a/retrieval")
import phase9a_manifest as pm
PG = Path("docs/phase9a/gold")
pm.freeze(PG / "gold_manifest.json", {
    "gold_validate_py": (PG / "gold_validate.py", "git_canonical_lf"),
    "reconcile_gold_py": (PG / "reconcile_gold.py", "git_canonical_lf"),
})
print("validator + reconcile frozen")
```

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldValidateAndReconcile -q`
Expected: PASS。
```powershell
git add -- docs/phase9a/gold/gold_manifest.json docs/phase9a/gold/gold_validate.py docs/phase9a/gold/reconcile_gold.py tests/test_phase9a_gold.py
git diff --cached --name-only
git commit -m "feat(phase9a-gold): validator + reconcile frozen"
```

---

## Task 9: finalizer / guard（finalize_gold.py + guard_data_artifacts.py）

**Files:**
- Create: `docs/phase9a/gold/finalize_gold.py`
- Modify: `.qoder/hooks/guard_data_artifacts.py`
- Test: `tests/test_phase9a_gold.py`

**失败状态（finalize_gold）：**
- `GOLD_V1_ALREADY_EXISTS`（one-shot：code_frozen 阶段 gold_v1 已存在 = partial publish，fail-closed）
- `MANIFEST_NOT_CODE_FROZEN`：stage 不是 code_frozen（也不是 sealed 恢复分支）
- `DYNAMIC_INPUT_NOT_FROZEN`：动态输入（含信任链 p8_freeze_py/phase9a_manifest_py 与 gold_item_definitions）未冻结、字节漂移或加载来源不一致（P18：导入前独立核验并始终从核验路径重新执行）
- `ARTIFACT_BYTES_MISMATCH`：恢复分支中产物 SHA 与 manifest 不一致
- `HN_SAMPLED_UNLABELED`：已抽中 HN 无派生结果（标签覆盖失败）

**失败状态（guard）：**
- `RECEIPT_MANIFEST_SHA_MISMATCH`
- `GUARD_CONFIG_NOT_FROZEN`：manifest 无 gold_guard_config 条目
- `GUARD_CONFIG_SHA_DRIFT`：guard config 磁盘字节与冻结 SHA 不一致
- `GUARD_CODE_NOT_FROZEN`：manifest 无 reconcile_gold_py 条目或代码 SHA 漂移

**纯函数算法（finalize_gold，完整生产版）：**
1. 恢复分支：stage==sealed 且 receipt 存在 → 校验 receipt 绑定 + artifact SHA（幂等，漂移 fail-closed）；stage==sealed 无 receipt → 校验产物 SHA 与 manifest 一致后补发 receipt
2. 正常分支：stage 必须 == code_frozen；gold_v1 已存在 → fail-closed
3. `derive_final_items` 机械合并（含 not_sampled 语义）
4. 写 gold_v1.json / gold_acquisition_log.jsonl（A log + 各轮标签/解盲摘要 + bv 标签 + C 裁决）/ gold_search_results.jsonl（A + bv 合并）/ gold_access_log.jsonl（A + publisher）/ GOLD_CLOSURE.md（固定行）
5. freeze 全部 sealed 条目 → set_stage("sealed") → 发布 GOLD_RECEIPT.json（绑定 sealed manifest SHA + 版本化 artifact 集合 + 逐项 meta）

**A/B 结果机械合并规则（含 not_sampled 语义，P0 修复）：**
- 正例：A proposal + B confirmed → resolution=confirmed；分歧 → C relevant → third_party_adjudicated，否则 BLOCKED_ACQUISITION
- HN：派生结果 confirmed → b_reviewed=true/confirmed；rejected/uncertain → BLOCKED_HARD_NEGATIVE_ACQUISITION；**无派生结果且未抽中（r1 正常路径的 80%）→ b_reviewed=false/b_review_result=not_sampled，不阻塞**；无派生结果但已抽中 → 标签覆盖失败 fail-closed
- hard_negative_status：A 有 HN 候选 → found；A 声明完整 hn 计划无候选 → no_hard_negative_found；BLOCKED → not_applicable
- no_positive：B verification 全 irrelevant → no_relevant_document_found_under_frozen_plan；否则 BLOCKED

**纯函数算法（guard，自验绑定）：**
1. 读取 GOLD_RECEIPT.json；不存在 → 返回 None（未激活）
2. 重算 receipt.manifest_sha256 == sha256(json_canonical(manifest))，不一致 → fail-closed
3. 校验 manifest 含 gold_guard_config 条目且磁盘文件 json_canonical SHA == 条目 SHA
4. 返回 guard config（含 protected_paths）

**生产入口：**
- `finalize_gold.py --gold-dir DIR`
- guard hook 在 pre-commit 中调用 `load_gold_guard_config(receipt_path)`

- [ ] **Step 1: 写失败测试（含 not_sampled READY 正例与 BLOCKED 反例）**

```python
class TestGoldFinalizerAndGuard:
    def _deriv(self, ptype, derived):
        return {"map": {"b1": {"proposal_type": ptype, "item_id": "i1", "canonical_key": "k1", "label": "x", "derived": derived}}}

    def test_derive_r1_ready_with_not_sampled_hn(self):
        # P0 修复验证：r1 无扩审，抽中 HN confirmed + 未抽中 HN → GOLD_READY（not_sampled 不阻塞）
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        proposals = {"i1": {
            "positives": [{"canonical_key": "p1", "evidence_quote": "e", "trace_step_refs": ["s1@p1"]}],
            "hard_negatives": [{"canonical_key": "h1"}, {"canonical_key": "h2"}],
        }}
        maps = [{"map": {
            "b1": {"proposal_type": "positive_proposal", "item_id": "i1", "canonical_key": "p1", "label": "relevant", "derived": "confirmed"},
            "b2": {"proposal_type": "hard_negative", "item_id": "i1", "canonical_key": "h1", "label": "irrelevant", "derived": "confirmed"},
        }}]
        items = fin.derive_final_items(proposals, maps, {}, {}, sampled_r1={"i1": ["h1"]})
        assert len(items) == 1 and items[0]["status"] == "anchored"
        assert items[0]["positives"][0]["resolution"] == "confirmed"
        hn_by_key = {h["canonical_key"]: h for h in items[0]["hard_negatives"]}
        assert hn_by_key["h1"]["b_review_result"] == "confirmed"
        assert hn_by_key["h2"]["b_reviewed"] is False and hn_by_key["h2"]["b_review_result"] == "not_sampled"
        assert items[0]["hard_negative_status"] == "found"

    def test_derive_rejected_hn_blocks(self):
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        proposals = {"i1": {"positives": [{"canonical_key": "p1", "evidence_quote": "e", "trace_step_refs": ["s1@p1"]}], "hard_negatives": [{"canonical_key": "h1"}]}}
        maps = [{"map": {
            "b1": {"proposal_type": "positive_proposal", "item_id": "i1", "canonical_key": "p1", "label": "relevant", "derived": "confirmed"},
            "b2": {"proposal_type": "hard_negative", "item_id": "i1", "canonical_key": "h1", "label": "relevant", "derived": "rejected"},
        }}]
        items = fin.derive_final_items(proposals, maps, {}, {}, sampled_r1={"i1": ["h1"]})
        assert items[0]["status"] == "BLOCKED_HARD_NEGATIVE_ACQUISITION"
        assert items[0]["hard_negative_status"] == "not_applicable"

    def test_derive_disagreement_without_c_blocks(self):
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        proposals = {"i1": {"positives": [{"canonical_key": "p1", "evidence_quote": "e", "trace_step_refs": ["s1@p1"]}], "hard_negatives": []}}
        maps = [{"map": {"b1": {"proposal_type": "positive_proposal", "item_id": "i1", "canonical_key": "p1", "label": "irrelevant", "derived": "disagreement"}}}]
        items = fin.derive_final_items(proposals, maps, {}, {}, sampled_r1={})
        assert items[0]["status"] == "BLOCKED_ACQUISITION"
        # P14-P0-1: 无 C 裁决 → C_MISSING（不再落入 generic ACQUISITION_BLOCKED）
        assert items[0]["blocked_reason"] == "C_MISSING"
        # C 裁决 relevant → third_party_adjudicated
        items2 = fin.derive_final_items(proposals, maps, {}, {("i1", "p1"): "relevant"}, sampled_r1={})
        assert items2[0]["status"] == "anchored" and items2[0]["positives"][0]["resolution"] == "third_party_adjudicated"
        # P13-P0-2: C 裁决 irrelevant → 已裁决拒绝，BLOCKED + C_ADJUDICATED_REJECTED（非 UNRESOLVED/C_MISSING）
        items3 = fin.derive_final_items(proposals, maps, {}, {("i1", "p1"): "irrelevant"}, sampled_r1={})
        assert items3[0]["status"] == "BLOCKED_ACQUISITION" and items3[0]["blocked_reason"] == "C_ADJUDICATED_REJECTED"
        # P14-P0-1: C 裁决 uncertain → 独立 reason C_ADJUDICATION_INCONCLUSIVE（非 A_B_DISAGREEMENT_UNRESOLVED）
        items4 = fin.derive_final_items(proposals, maps, {}, {("i1", "p1"): "uncertain"}, sampled_r1={})
        assert items4[0]["status"] == "BLOCKED_ACQUISITION" and items4[0]["blocked_reason"] == "C_ADJUDICATION_INCONCLUSIVE"

    def test_derive_multi_pair_precedence(self):
        # P15-P0-1: 混合 confirmed/C 状态多 pair item 终态（spec v1.8 优先级冻结）
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        proposals = {"i1": {"positives": [
            {"canonical_key": "p1", "evidence_quote": "e", "trace_step_refs": ["s1@p1"]},
            {"canonical_key": "p2", "evidence_quote": "e", "trace_step_refs": ["s1@p2"]},
        ], "hard_negatives": []}}
        maps = [{"map": {
            "b1": {"proposal_type": "positive_proposal", "item_id": "i1", "canonical_key": "p1", "label": "relevant", "derived": "confirmed"},
            "b2": {"proposal_type": "positive_proposal", "item_id": "i1", "canonical_key": "p2", "label": "irrelevant", "derived": "disagreement"},
        }}]
        # confirmed + 无裁决 → 完整性优先：无条件 BLOCKED + C_MISSING，confirmed positive 仍记录
        items = fin.derive_final_items(proposals, maps, {}, {}, sampled_r1={})
        assert items[0]["status"] == "BLOCKED_ACQUISITION" and items[0]["blocked_reason"] == "C_MISSING"
        assert items[0]["positives"][0]["resolution"] == "confirmed"
        # confirmed + C=irrelevant → 锚定优先：pair 已闭合，anchored
        items2 = fin.derive_final_items(proposals, maps, {}, {("i1", "p2"): "irrelevant"}, sampled_r1={})
        assert items2[0]["status"] == "anchored" and len(items2[0]["positives"]) == 1
        # confirmed + C=uncertain → 完整性优先：无条件 BLOCKED + C_ADJUDICATION_INCONCLUSIVE
        items3 = fin.derive_final_items(proposals, maps, {}, {("i1", "p2"): "uncertain"}, sampled_r1={})
        assert items3[0]["status"] == "BLOCKED_ACQUISITION" and items3[0]["blocked_reason"] == "C_ADJUDICATION_INCONCLUSIVE"

    def test_derive_rejects_positives_with_no_positive_evidence(self):
        # P15-P0-2: positives 与 no_positive_evidence 互斥（spec v1.8）→ derive fail-closed（二次防御门）
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        proposals = {"i1": {
            "positives": [{"canonical_key": "p1", "evidence_quote": "e", "trace_step_refs": ["s1@p1"]}],
            "no_positive_evidence": {"executed_step_ids": ["i1_s1"], "all_candidates_reviewed": True},
        }}
        with pytest.raises(SystemExit, match="POSITIVES_NO_POSITIVE_EVIDENCE_CONFLICT"):
            fin.derive_final_items(proposals, [{"map": {}}], {}, {}, sampled_r1={})

    def test_derive_rejects_a_snapshot_derived_reasons(self):
        # P16-P0-1: producer 所有权——A snapshot 填写 C_MISSING/HN 类 reason → fail-closed
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        proposals = {"i1": {
            "status": "BLOCKED_ACQUISITION", "blocked_reason": "C_MISSING",
            "positives": [], "hard_negatives": [],
        }}
        with pytest.raises(SystemExit, match="BLOCKED_REASON_NOT_PRODUCIBLE_BY_A"):
            fin.derive_final_items(proposals, [{"map": {}}], {}, {}, sampled_r1={})

    def test_validate_proposals_snapshot_gates(self):
        # P16-P0-3/P17: 冻结前 schema 校验——集合完整性 + 互斥 + producer 所有权 + detail code + 字段所有权
        gv = _load_module("gold_validate", "docs/phase9a/gold/gold_validate.py")
        ok = {"items": {"i1": {"positives": [{"canonical_key": "p1", "evidence_quote": "e", "trace_step_refs": ["s1@p1"]}]}}}
        gv.validate_proposals_snapshot(ok)
        # P17-P0-2: item 集合与冻结定义不精确相等（遗漏 i2）→ 拒绝
        with pytest.raises(SystemExit, match="SNAPSHOT_ITEM_SET_MISMATCH"):
            gv.validate_proposals_snapshot(ok, expected_item_ids={"i1", "i2"})
        # 额外 ID → 拒绝
        with pytest.raises(SystemExit, match="SNAPSHOT_ITEM_SET_MISMATCH"):
            gv.validate_proposals_snapshot({"items": {"i1": {}, "iX": {}}}, expected_item_ids={"i1", "i2"})
        bad_both = {"items": {"i1": {"positives": [{"canonical_key": "p1"}], "no_positive_evidence": {"executed_step_ids": ["s1"]}}}}
        with pytest.raises(SystemExit, match="POSITIVES_NO_POSITIVE_EVIDENCE_CONFLICT"):
            gv.validate_proposals_snapshot(bad_both)
        bad_reason = {"items": {"i1": {"status": "BLOCKED_ACQUISITION", "blocked_reason": "HARD_NEGATIVE_REJECTED"}}}
        with pytest.raises(SystemExit, match="BLOCKED_REASON_NOT_PRODUCIBLE_BY_A"):
            gv.validate_proposals_snapshot(bad_reason)
        bad_detail = {"items": {"i1": {"status": "BLOCKED_ACQUISITION", "blocked_reason": "ACQUISITION_BLOCKED"}}}
        with pytest.raises(SystemExit, match="BLOCKED_DETAIL_CODE_UNKNOWN"):
            gv.validate_proposals_snapshot(bad_detail)
        # P17-中优: 非 BLOCKED 状态携带阻塞字段 → 拒绝（实测 status=anchored + blocked_reason=C_MISSING 曾被接受）
        bad_field = {"items": {"i1": {"status": "anchored", "blocked_reason": "C_MISSING"}}}
        with pytest.raises(SystemExit, match="BLOCKED_FIELD_ON_NON_BLOCKED_STATUS"):
            gv.validate_proposals_snapshot(bad_field)

    def test_freeze_validated_snapshot_window_and_immutability(self, tmp_path, monkeypatch):
        # P22-P0-1: freeze_prevalidated 不再读取源文件——validate→freeze 竞态窗口不存在；
        # 且任何失败发生在写入前，manifest 字节保持不变（不污染 append-only）
        gv = _load_module("gold_validate", "docs/phase9a/gold/gold_validate.py")
        pg = tmp_path / "gold"
        pg.mkdir()
        good = {"schema_version": "1.0", "items": {f"i{i:03d}": {} for i in range(1, 113)}}
        for name in ("gold_search_results_a.jsonl", "gold_access_log_a.jsonl", "gold_acquisition_log_a.jsonl"):
            (pg / name).write_text("", encoding="utf-8")
        snap = pg / "gold_proposals_snapshot.json"
        snap.write_text(json.dumps(good, ensure_ascii=False), encoding="utf-8")
        defs_ids = {f"i{i:03d}" for i in range(1, 113)}
        good_digest = gv._strategy_digest(json.dumps(good, ensure_ascii=False).encode("utf-8"), "json_canonical")
        # (a) 竞态换盘：首次读取（校验）后立即替换磁盘——freeze_prevalidated 不重读，冻结的仍是 GOOD digest
        evil = {"schema_version": "1.0", "items": {f"i{i:03d}": {} for i in range(1, 112)}}
        target = snap.resolve()
        real_read = Path.read_bytes
        state = {"swapped": False}

        def racing_read(self):
            data = real_read(self)
            if Path(self).resolve() == target and not state["swapped"]:
                state["swapped"] = True
                snap.write_text(json.dumps(evil, ensure_ascii=False), encoding="utf-8")
            return data

        monkeypatch.setattr(Path, "read_bytes", racing_read)
        gv.freeze_validated_snapshot(pg, defs_ids)
        assert state["swapped"]  # 窗口确实被触发
        monkeypatch.undo()
        m = json.loads((pg / "gold_manifest.json").read_bytes().decode("utf-8"))
        assert m["entries"]["gold_proposals_snapshot"]["sha256"] == good_digest  # EVIL 未进入 manifest
        # P23-P0-2: 磁盘字节已恢复为已验证字节——digest(磁盘) == manifest 条目（不得 GOOD SHA → EVIL 文件）
        assert gv._strategy_digest(snap.read_bytes(), "json_canonical") == good_digest
        # (b) validate 失败（非法 snapshot）→ manifest 字节不变
        before = (pg / "gold_manifest.json").read_bytes()
        bad = {"schema_version": "1.0", "items": {f"i{i:03d}": {} for i in range(1, 112)}}  # 缺 i112
        snap.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
        with pytest.raises(SystemExit, match="SNAPSHOT_ITEM_SET_MISMATCH"):
            gv.freeze_validated_snapshot(pg, defs_ids)
        assert (pg / "gold_manifest.json").read_bytes() == before  # 失败未污染 append-only manifest
        # (c) append-only 冲突：合法但 digest 与已冻结不同 → 写入前拒绝，manifest 不变
        other = {"schema_version": "1.0", "items": {f"i{i:03d}": {} for i in range(1, 113)}, "note": "changed"}
        snap.write_text(json.dumps(other, ensure_ascii=False), encoding="utf-8")
        with pytest.raises(SystemExit, match="FREEZE_PREVALIDATED_CONFLICT"):
            gv.freeze_validated_snapshot(pg, defs_ids)
        assert (pg / "gold_manifest.json").read_bytes() == before

    def test_freeze_prevalidated_rejects_same_sha_different_binding(self, tmp_path):
        # P23-P0-3: 同 digest、不同 path/strategy 的既有条目不得被静默改写（append-only 精确到三元组）
        gv = _load_module("gold_validate", "docs/phase9a/gold/gold_validate.py")
        mp = tmp_path / "gold_manifest.json"
        raw = b'{"a": 1}\n'
        digest = gv._strategy_digest(raw, "json_canonical")
        mp.write_text(json.dumps({"schema_version": "1.0", "stage": None, "entries": {
            "x": {"path": "docs/phase9a/gold/other.json", "strategy": "json_canonical", "sha256": digest},
        }}), encoding="utf-8")
        before = mp.read_bytes()
        with pytest.raises(SystemExit, match="FREEZE_PREVALIDATED_CONFLICT"):
            gv.freeze_prevalidated(mp, {"x": (tmp_path / "x.json", "json_canonical", digest, raw)})
        assert mp.read_bytes() == before  # 写入前拒绝，manifest 不变
        # 同 path 同 sha 但 strategy 不同 → 同样拒绝
        mp.write_text(json.dumps({"schema_version": "1.0", "stage": None, "entries": {
            "x": {"path": gv._rel_path(tmp_path / "x.json"), "strategy": "raw_bytes", "sha256": digest},
        }}), encoding="utf-8")
        before2 = mp.read_bytes()
        with pytest.raises(SystemExit, match="FREEZE_PREVALIDATED_CONFLICT"):
            gv.freeze_prevalidated(mp, {"x": (tmp_path / "x.json", "json_canonical", digest, raw)})
        assert mp.read_bytes() == before2

    def _make_freeze_fixture(self, tmp_path):
        gv = _load_module("gold_validate", "docs/phase9a/gold/gold_validate.py")
        pg = tmp_path / "gold"
        pg.mkdir()
        good = {"schema_version": "1.0", "items": {f"i{i:03d}": {} for i in range(1, 113)}}
        for name in ("gold_search_results_a.jsonl", "gold_access_log_a.jsonl", "gold_acquisition_log_a.jsonl"):
            (pg / name).write_text("", encoding="utf-8")
        (pg / "gold_proposals_snapshot.json").write_text(json.dumps(good, ensure_ascii=False), encoding="utf-8")
        return gv, pg, {f"i{i:03d}" for i in range(1, 113)}

    def test_freeze_transaction_second_file_failure_resumes(self, tmp_path, monkeypatch):
        # P24-P0-3: 多文件事务——第二个目标发布中崩溃 → manifest 未更新 + journal 留存；重跑 resume 幂等收敛
        import os as os_mod
        gv, pg, defs_ids = self._make_freeze_fixture(tmp_path)
        real_replace = os_mod.replace
        calls = {"n": 0}

        def flaky_replace(src, dst):
            calls["n"] += 1
            if calls["n"] == 3:  # journal.json(1) + 第一目标(2) 之后，第二目标发布时崩溃
                raise OSError("simulated crash mid-transaction")
            return real_replace(src, dst)

        monkeypatch.setattr(os_mod, "replace", flaky_replace)
        with pytest.raises(OSError):
            gv.freeze_validated_snapshot(pg, defs_ids)
        monkeypatch.undo()
        # 失败现场：journal 留存；manifest 未含新条目（消费方 verify 会拒绝，不会读到半事务状态）
        mp = pg / "gold_manifest.json"
        assert (pg / "freeze_journal.tmp" / "journal.json").exists()
        assert not mp.exists() or "gold_proposals_snapshot" not in json.loads(mp.read_bytes().decode("utf-8"))["entries"]
        # 重跑 → 阶段0 resume 幂等收敛：全部条目落定、journal 清除、磁盘字节与条目一致
        gv.freeze_validated_snapshot(pg, defs_ids)
        m = json.loads(mp.read_bytes().decode("utf-8"))
        assert "gold_proposals_snapshot" in m["entries"] and "gold_acquisition_log_a" in m["entries"]
        assert not (pg / "freeze_journal.tmp").exists()
        snap_digest = gv._strategy_digest((pg / "gold_proposals_snapshot.json").read_bytes(), "json_canonical")
        assert snap_digest == m["entries"]["gold_proposals_snapshot"]["sha256"]

    def test_freeze_transaction_crash_before_manifest_resumes(self, tmp_path, monkeypatch):
        # P24-P0-3: 目标全部发布后、manifest replace 前崩溃 → 目标已新、manifest 未更新、journal 留存；重跑收敛
        import os as os_mod
        gv, pg, defs_ids = self._make_freeze_fixture(tmp_path)
        real_replace = os_mod.replace
        calls = {"n": 0}

        def flaky_replace(src, dst):
            calls["n"] += 1
            if calls["n"] == 6:  # journal(1) + 四目标(2-5) 之后，manifest 提交前崩溃
                raise OSError("crash before manifest commit")
            return real_replace(src, dst)

        monkeypatch.setattr(os_mod, "replace", flaky_replace)
        with pytest.raises(OSError):
            gv.freeze_validated_snapshot(pg, defs_ids)
        monkeypatch.undo()
        assert (pg / "freeze_journal.tmp" / "journal.json").exists()
        assert not (pg / "gold_manifest.json").exists()  # manifest 未提交
        # 重跑 → resume 补齐 manifest、清除 journal
        gv.freeze_validated_snapshot(pg, defs_ids)
        m = json.loads((pg / "gold_manifest.json").read_bytes().decode("utf-8"))
        assert len([k for k in m["entries"] if k.startswith("gold_")]) == 4
        assert not (pg / "freeze_journal.tmp").exists()

    def test_freeze_journal_staging_crash_recovers(self, tmp_path, monkeypatch):
        # P25-P0-4: 首个 journal 副本写入中崩溃 → 只留未激活 staging；下次调用安全丢弃并重跑收敛（不永久阻塞）
        gv, pg, defs_ids = self._make_freeze_fixture(tmp_path)
        real_wb = Path.write_bytes
        calls = {"n": 0}

        def flaky_wb(self, data):
            if self.parent.name == "freeze_journal.staging" and self.name.endswith(".bytes"):
                calls["n"] += 1
                if calls["n"] == 1:
                    raise OSError("crash during first journal copy write")
            return real_wb(self, data)

        monkeypatch.setattr(Path, "write_bytes", flaky_wb)
        with pytest.raises(OSError):
            gv.freeze_validated_snapshot(pg, defs_ids)
        monkeypatch.undo()
        assert (pg / "freeze_journal.staging").exists()  # 未激活残留
        assert not (pg / "freeze_journal.tmp").exists()  # 从未激活
        assert not (pg / "gold_manifest.json").exists()
        # 重跑：staging 被安全丢弃，事务完整收敛
        gv.freeze_validated_snapshot(pg, defs_ids)
        m = json.loads((pg / "gold_manifest.json").read_bytes().decode("utf-8"))
        assert "gold_proposals_snapshot" in m["entries"]
        assert not (pg / "freeze_journal.staging").exists() and not (pg / "freeze_journal.tmp").exists()

    def test_freeze_journal_activation_crash_recovers(self, tmp_path, monkeypatch):
        # P25-P0-4: journal.json 写入中断（staging 内 replace 崩溃）→ 未激活 staging 丢弃重跑收敛
        import os as os_mod
        gv, pg, defs_ids = self._make_freeze_fixture(tmp_path)
        real_replace = os_mod.replace

        def flaky(src, dst):
            if Path(dst).parent.name == "freeze_journal.staging":
                raise OSError("crash writing journal.json")
            return real_replace(src, dst)

        monkeypatch.setattr(os_mod, "replace", flaky)
        with pytest.raises(OSError):
            gv.freeze_validated_snapshot(pg, defs_ids)
        monkeypatch.undo()
        assert (pg / "freeze_journal.staging").exists()
        assert not (pg / "freeze_journal.tmp").exists()
        gv.freeze_validated_snapshot(pg, defs_ids)
        assert "gold_proposals_snapshot" in json.loads((pg / "gold_manifest.json").read_bytes().decode("utf-8"))["entries"]
        assert not (pg / "freeze_journal.staging").exists()

    def test_freeze_resume_rejects_conflicting_manifest_entry(self, tmp_path, monkeypatch):
        # P25-P0-5: journal 留存期间 manifest 被写入同名异绑定条目 → resume 冲突门 fail-closed，
        # manifest 与目标均不被修改（append-only 不被 resume 绕过）
        import os as os_mod
        gv, pg, defs_ids = self._make_freeze_fixture(tmp_path)
        real_replace = os_mod.replace
        calls = {"n": 0}

        def flaky(src, dst):
            calls["n"] += 1
            if calls["n"] == 6:  # journal 激活后、manifest 提交前崩溃 → journal 留存
                raise OSError("crash before manifest commit")
            return real_replace(src, dst)

        monkeypatch.setattr(os_mod, "replace", flaky)
        with pytest.raises(OSError):
            gv.freeze_validated_snapshot(pg, defs_ids)
        monkeypatch.undo()
        assert (pg / "freeze_journal.tmp" / "journal.json").exists()
        # 事故/攻击：manifest 被写入同名但不同绑定的条目
        (pg / "gold_manifest.json").write_text(json.dumps({"schema_version": "1.0", "stage": None, "entries": {
            "gold_proposals_snapshot": {"path": "docs/phase9a/gold/gold_proposals_snapshot.json", "strategy": "json_canonical", "sha256": "0" * 64},
        }}), encoding="utf-8")
        before = (pg / "gold_manifest.json").read_bytes()
        with pytest.raises(SystemExit, match="FREEZE_RESUME_CONFLICT"):
            gv.freeze_validated_snapshot(pg, defs_ids)
        assert (pg / "gold_manifest.json").read_bytes() == before  # resume 未覆盖冲突条目

    def test_freeze_resume_rejects_sealed_manifest_new_entry(self, tmp_path, monkeypatch):
        # P26-P0-4: journal 激活后、manifest 提交前崩溃，随后 manifest 进入 sealed（条目缺失）
        # → resume 拒绝向 sealed 新增（FREEZE_RESUME_SEALED_REJECTED），sealed manifest 字节不变，journal 保留待人工介入
        import os as os_mod
        gv, pg, defs_ids = self._make_freeze_fixture(tmp_path)
        real_replace = os_mod.replace
        calls = {"n": 0}

        def flaky(src, dst):
            calls["n"] += 1
            if calls["n"] == 6:  # journal 激活后、manifest 提交前崩溃
                raise OSError("crash before manifest commit")
            return real_replace(src, dst)

        monkeypatch.setattr(os_mod, "replace", flaky)
        with pytest.raises(OSError):
            gv.freeze_validated_snapshot(pg, defs_ids)
        monkeypatch.undo()
        assert (pg / "freeze_journal.tmp" / "journal.json").exists()
        (pg / "gold_manifest.json").write_text(json.dumps({"schema_version": "1.0", "stage": "sealed", "entries": {}}), encoding="utf-8")
        before = (pg / "gold_manifest.json").read_bytes()
        with pytest.raises(SystemExit, match="FREEZE_RESUME_SEALED_REJECTED"):
            gv.freeze_validated_snapshot(pg, defs_ids)
        assert (pg / "gold_manifest.json").read_bytes() == before  # sealed manifest 未被写入
        assert (pg / "freeze_journal.tmp").exists()  # journal 保留（人工介入现场）

    def test_derive_sampled_but_unlabeled_fails(self):
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        proposals = {"i1": {"positives": [{"canonical_key": "p1", "evidence_quote": "e", "trace_step_refs": ["s1@p1"]}], "hard_negatives": [{"canonical_key": "h1"}]}}
        maps = [{"map": {"b1": {"proposal_type": "positive_proposal", "item_id": "i1", "canonical_key": "p1", "label": "relevant", "derived": "confirmed"}}}]
        with pytest.raises(SystemExit):
            fin.derive_final_items(proposals, maps, {}, {}, sampled_r1={"i1": ["h1"]})  # h1 抽中但无标签

    def test_finalize_one_shot(self, tmp_path):
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        mirror = tmp_path / "gold"
        mirror.mkdir()
        (mirror / "gold_v1.json").write_text("{}", encoding="utf-8")
        (mirror / "gold_manifest.json").write_text(json.dumps({"schema_version": "1.0", "stage": "code_frozen", "entries": {}}), encoding="utf-8")
        with pytest.raises(SystemExit):
            fin.main(gold_dir=mirror)

    def test_finalize_dynamic_input_missing_exits_before_read(self, tmp_path):
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        mirror = tmp_path / "gold"
        mirror.mkdir()
        (mirror / "finalize_gold.py").write_text("# stub\n", encoding="utf-8")
        (mirror / "gold_validate.py").write_text("# stub\n", encoding="utf-8")
        entries = {
            "finalize_gold_py": {"path": str(mirror / "finalize_gold.py"), "strategy": "raw_bytes", "sha256": hashlib.sha256((mirror / "finalize_gold.py").read_bytes()).hexdigest()},
            "gold_validate_py": {"path": str(mirror / "gold_validate.py"), "strategy": "raw_bytes", "sha256": hashlib.sha256((mirror / "gold_validate.py").read_bytes()).hexdigest()},
        }
        (mirror / "gold_manifest.json").write_text(json.dumps({"schema_version": "1.0", "stage": "code_frozen", "entries": entries}), encoding="utf-8")
        with pytest.raises(SystemExit, match="DYNAMIC_INPUT_NOT_FROZEN"):
            fin.main(gold_dir=mirror)

    def test_conflicting_c_adjudication_fails(self, tmp_path):
        # P12-P0-3: 同一 (item_id, canonical_key) 的第二条裁决（含矛盾结论）fail-closed，不得静默覆盖
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        gd = tmp_path / "gold"
        gd.mkdir()
        (gd / "gold_proposals_snapshot.json").write_text(json.dumps({"schema_version": "1.0", "items": {}}), encoding="utf-8")
        (gd / "gold_c_adjudication.jsonl").write_text(
            json.dumps({"item_id": "i1", "canonical_key": "k1", "c_label": "relevant", "rationale": "r1"}) + "\n"
            + json.dumps({"item_id": "i1", "canonical_key": "k1", "c_label": "irrelevant", "rationale": "r2"}) + "\n",
            encoding="utf-8")
        with pytest.raises(SystemExit, match="CONFLICTING_C_ADJUDICATION"):
            fin._load_inputs(gd, rounds=[])
        # 完全重复的第二条同样 fail-closed
        (gd / "gold_c_adjudication.jsonl").write_text(
            json.dumps({"item_id": "i1", "canonical_key": "k1", "c_label": "relevant", "rationale": "r1"}) + "\n"
            + json.dumps({"item_id": "i1", "canonical_key": "k1", "c_label": "relevant", "rationale": "r1"}) + "\n",
            encoding="utf-8")
        with pytest.raises(SystemExit, match="CONFLICTING_C_ADJUDICATION"):
            fin._load_inputs(gd, rounds=[])

    def test_finalize_rejects_tampered_builder(self, tmp_path):
        # P13-P0-1: 冻结后篡改 gold_blind_packet_builder.py → finalize 在动态导入执行前拒绝（gold_validate 经 _shared_bv_validator 执行 builder 代码）
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        mirror = tmp_path / "gold"
        mirror.mkdir()
        names = [
            "finalize_gold.py", "gold_validate.py", "gold_blind_packet_builder.py",
            "gold_hn_sampler.py", "reconcile_gold.py",
            "gold_proposals_snapshot.json", "gold_hn_qc_sample_list.json",
            "gold_search_plans.json", "gold_b_verification_plans.json",
            "gold_search_results_a.jsonl", "gold_search_results_bv.jsonl",
            "gold_b_verification_labels.jsonl", "gold_b_verification_packet.jsonl",
            "B_VERIFICATION_PACKET_RECEIPT.json", "gold_access_log_a.jsonl",
            "gold_access_log_publisher.jsonl", "gold_acquisition_log_a.jsonl",
            "retriever.py", "kb_snapshot.db",
        ]
        for name in names:
            (mirror / name).write_text("# stub\n", encoding="utf-8")
        logical = {
            "finalize_gold_py": "finalize_gold.py", "gold_validate_py": "gold_validate.py",
            "gold_blind_packet_builder_py": "gold_blind_packet_builder.py",
            "gold_hn_sampler_py": "gold_hn_sampler.py", "reconcile_gold_py": "reconcile_gold.py",
            "gold_proposals_snapshot": "gold_proposals_snapshot.json",
            "gold_hn_qc_sample_list": "gold_hn_qc_sample_list.json",
            "gold_search_plans": "gold_search_plans.json",
            "gold_b_verification_plans": "gold_b_verification_plans.json",
            "gold_search_results_a": "gold_search_results_a.jsonl",
            "gold_search_results_bv": "gold_search_results_bv.jsonl",
            "gold_b_verification_labels": "gold_b_verification_labels.jsonl",
            "gold_b_verification_packet": "gold_b_verification_packet.jsonl",
            "B_VERIFICATION_PACKET_RECEIPT": "B_VERIFICATION_PACKET_RECEIPT.json",
            "gold_access_log_a": "gold_access_log_a.jsonl",
            "gold_access_log_publisher": "gold_access_log_publisher.jsonl",
            "gold_acquisition_log_a": "gold_acquisition_log_a.jsonl",
            "retriever_py": "retriever.py", "p8_corpus_db": "kb_snapshot.db",
        }
        entries = {
            k: {"path": str(mirror / v), "strategy": "raw_bytes",
                "sha256": hashlib.sha256((mirror / v).read_bytes()).hexdigest()}
            for k, v in logical.items()
        }
        # P17-P0-1/P18-P0-1: helper 与信任链依赖 entry 指向真实模块——核验并执行同一真实文件，避免“核验 stub、执行仓库 helper”
        _real_helper = P9 / "phase9a_manifest.py"
        _real_dep = P8 / "p8_freeze.py"
        entries["phase9a_manifest_py"] = {"path": str(_real_helper), "strategy": "raw_bytes",
                                          "sha256": hashlib.sha256(_real_helper.read_bytes()).hexdigest()}
        entries["p8_freeze_py"] = {"path": str(_real_dep), "strategy": "raw_bytes",
                                   "sha256": hashlib.sha256(_real_dep.read_bytes()).hexdigest()}
        (mirror / "gold_manifest.json").write_text(json.dumps({"schema_version": "1.0", "stage": "code_frozen", "entries": entries}), encoding="utf-8")
        # 冻结后篡改 builder 字节 → 动态输入预检必须拒绝
        (mirror / "gold_blind_packet_builder.py").write_text("# tampered\n", encoding="utf-8")
        with pytest.raises(SystemExit, match="DYNAMIC_INPUT_NOT_FROZEN: gold_blind_packet_builder_py"):
            fin.main(gold_dir=mirror)

    def test_guard_verifies_receipt_binding_and_config_sha(self, tmp_path):
        guard = _load_module("guard_data_artifacts", ".qoder/hooks/guard_data_artifacts.py")
        gc = {"schema_version": "1.0", "protected_paths": ["docs/phase9a/gold/gold_v1.json"]}
        gc_sha = hashlib.sha256(json.dumps(gc, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n").hexdigest()
        code_stub = tmp_path / "reconcile_gold.py"
        code_stub.write_text(
            "def expected_artifact_set(rounds):\n"
            "    return {\n"
            "        'gold_v1.json', 'gold_acquisition_log.jsonl', 'gold_search_results.jsonl',\n"
            "        'gold_access_log.jsonl', 'gold_b_verification_labels.jsonl',\n"
            "        'gold_b_verification_packet.jsonl', 'B_VERIFICATION_PACKET_RECEIPT.json', 'GOLD_CLOSURE.md',\n"
            "        'gold_hn_qc_sample_list.json',\n"
            "    }\n",
            encoding="utf-8")
        code_sha = hashlib.sha256(code_stub.read_bytes()).hexdigest()
        manifest = {"schema_version": "1.0", "stage": "sealed", "entries": {
            "gold_guard_config": {"path": "docs/phase9a/gold/gold_guard_config.json", "strategy": "json_canonical", "sha256": gc_sha},
            "reconcile_gold_py": {"path": str(code_stub), "strategy": "raw_bytes", "sha256": code_sha},
        }}
        m_sha = hashlib.sha256(json.dumps(manifest, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n").hexdigest()
        base_artifacts = sorted({
            "gold_v1.json", "gold_acquisition_log.jsonl", "gold_search_results.jsonl",
            "gold_access_log.jsonl", "gold_b_verification_labels.jsonl",
            "gold_b_verification_packet.jsonl", "B_VERIFICATION_PACKET_RECEIPT.json", "GOLD_CLOSURE.md",
            "gold_hn_qc_sample_list.json",
        })
        (tmp_path / "gold_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        (tmp_path / "gold_guard_config.json").write_text(json.dumps(gc), encoding="utf-8")
        (tmp_path / "GOLD_RECEIPT.json").write_text(json.dumps({"manifest_sha256": m_sha, "artifacts": base_artifacts}), encoding="utf-8")
        config = guard.load_gold_guard_config(receipt_path=tmp_path / "GOLD_RECEIPT.json", manifest_path=tmp_path / "gold_manifest.json")
        assert config["protected_paths"] == ["docs/phase9a/gold/gold_v1.json"]
        # receipt 绑定错误 → fail-closed
        (tmp_path / "GOLD_RECEIPT.json").write_text(json.dumps({"manifest_sha256": "bad", "artifacts": ["gold_guard_config.json"]}), encoding="utf-8")
        with pytest.raises(SystemExit):
            guard.load_gold_guard_config(receipt_path=tmp_path / "GOLD_RECEIPT.json", manifest_path=tmp_path / "gold_manifest.json")
        # artifact 集合不匹配 → fail-closed
        (tmp_path / "GOLD_RECEIPT.json").write_text(json.dumps({"manifest_sha256": m_sha, "artifacts": []}), encoding="utf-8")
        with pytest.raises(SystemExit):
            guard.load_gold_guard_config(receipt_path=tmp_path / "GOLD_RECEIPT.json", manifest_path=tmp_path / "gold_manifest.json")
        # guard config 磁盘漂移 → fail-closed
        (tmp_path / "GOLD_RECEIPT.json").write_text(json.dumps({"manifest_sha256": m_sha, "artifacts": base_artifacts}), encoding="utf-8")
        (tmp_path / "gold_guard_config.json").write_text(json.dumps({**gc, "protected_paths": []}), encoding="utf-8")
        with pytest.raises(SystemExit):
            guard.load_gold_guard_config(receipt_path=tmp_path / "GOLD_RECEIPT.json", manifest_path=tmp_path / "gold_manifest.json")
```

- [ ] **Step 2: 运行确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldFinalizerAndGuard -q`
Expected: FAIL。

- [ ] **Step 3: 实现 finalize_gold.py + 修改 guard**

finalize_gold.py（完整生产版）：
```python
"""Phase 9A-Gold：双终态发布脚本。"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent.parent
P9 = REPO / "docs" / "phase9a" / "retrieval"
P8 = REPO / "docs" / "phase8" / "marriage-capability"
PG = REPO / "docs" / "phase9a" / "gold"


def _artifact_set(rounds: list[int]) -> set[str]:
    base = {
        "gold_v1.json", "gold_acquisition_log.jsonl", "gold_search_results.jsonl",
        "gold_access_log.jsonl", "gold_b_verification_labels.jsonl",
        "gold_b_verification_packet.jsonl", "B_VERIFICATION_PACKET_RECEIPT.json", "GOLD_CLOSURE.md",
    }
    for r in rounds:
        base |= {
            f"gold_blind_review_packet_r{r}.jsonl",
            f"gold_b_labels_r{r}.jsonl",
            f"gold_blind_unblind_map_r{r}.json",
            f"BLIND_PACKET_RECEIPT_r{r}.json",
            f"B_LABEL_RECEIPT_r{r}.json",
        }
    base.add("gold_hn_qc_sample_list.json")
    return base


_TRUSTED_GV = None  # P20-P0-2: main 可信加载后绑定的 gold_validate 模块对象（生产路径唯一合法来源）


def derive_final_items(proposals: dict, unblind_maps: list[dict], b_verification_labels: dict[str, list[dict]], c_adjudication: dict[tuple[str, str], str], sampled_r1: dict[str, list[str]], hn_replacements: dict[str, dict] | None = None, zero_candidate_ids: set[str] | None = None) -> list[dict]:
    """P16-P0-4/P20-P0-2: 委托已可信加载的 gold_validate.derive_final_items（main 绑定对象优先；
    未绑定时从冻结 manifest 可信加载——任何路径执行的都是已核验字节，绝不普通 import）；
    validator 用同一实现重算唯一 status+blocked_reason(+detail) 并与产物精确比较，拒绝低优先级/错误 reason。"""
    gv = _TRUSTED_GV if _TRUSTED_GV is not None else _trusted_business_gd(PG, "gold_validate_py")
    return gv.derive_final_items(proposals, unblind_maps, b_verification_labels, c_adjudication, sampled_r1, hn_replacements, zero_candidate_ids)


def _load_inputs(gd: Path, rounds: list[int], validated: dict[str, bytes]) -> tuple[dict, list[dict], dict, dict, dict[str, dict]]:
    # P21-P0-1: 全部输入从已验证字节解析（verify→parse 同一份字节，窗口闭合）
    proposals = json.loads(validated["gold_proposals_snapshot"].decode("utf-8"))["items"]
    unblind_maps = [json.loads(validated[f"gold_blind_unblind_map_r{r}"].decode("utf-8")) for r in rounds]
    bv_labels: dict[str, list[dict]] = {}
    for row in (l for l in validated["gold_b_verification_labels"].decode("utf-8").splitlines() if l.strip()):
        r = json.loads(row)
        # P0-2: 保留完整 label 记录（含 step_id），供三元组对账
        bv_labels.setdefault(r["item_id"], []).append(r)
    # P14-M-2/P20-P0-2/P21-P0-1/P29-中优: C 裁决加载与 validator 共用同一实现（消费已验证字节）；
    # 待裁决集合由本轮 unblind maps 派生 → 越权/空 rationale/非四态裁决在此 fail-closed
    if _TRUSTED_GV is None:
        sys.exit("TRUSTED_GV_NOT_BOUND")
    c_adj = _TRUSTED_GV.load_c_adjudication(gd, validated, pending_keys=_TRUSTED_GV.pending_c_adjudication_keys(unblind_maps))
    hn_replacements: dict[str, dict] = {}
    if "gold_hn_replacement_map" in validated:
        repl_data = json.loads(validated["gold_hn_replacement_map"].decode("utf-8"))
        if repl_data.get("schema_version") != "1.0":
            sys.exit("HN_REPLACEMENT_SCHEMA_MISMATCH")
        for repl in repl_data.get("replacements", []):
            ref = repl.get("original_hn_ref")
            if ref and "@" in ref:
                hn_replacements[ref] = repl
    return proposals, unblind_maps, bv_labels, c_adj, hn_replacements


def _rounds(gd: Path) -> list[int]:
    return sorted(int(p.stem.split("_r")[1]) for p in gd.glob("gold_blind_unblind_map_r*.json"))


def _rounds_from_manifest(manifest: dict) -> list[int]:
    return sorted({int(k.split("_r")[1].split(".")[0]) for k in manifest["entries"] if "gold_blind_review_packet_r" in k})


def _strategy_digest(raw: bytes, strategy: str) -> str:
    """P21-P0-1: 与 p8_freeze 冻结口径逐字一致的本地 digest（对已读取字节计算，不重开文件；
    helper 被前置 sealed phase 冻结不可修改，故消费方内联同口径实现）。"""
    if strategy == "raw_bytes":
        return hashlib.sha256(raw).hexdigest()
    if strategy == "git_canonical_lf":
        return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
    if strategy == "json_canonical":
        obj = json.loads(raw.decode("utf-8"))
        canonical = json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n"
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    if strategy == "jsonl_canonical":
        lines = [l for l in raw.decode("utf-8").splitlines() if l.strip()]
        canonical = "".join(json.dumps(json.loads(l), sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n" for l in lines)
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    sys.exit(f"UNKNOWN_STRATEGY: {strategy}")


def _verify_dynamic_inputs_frozen(gd: Path, manifest: dict, rounds: list[int]) -> dict[str, bytes]:
    """P0-2/P0-4/P21-P0-1: 单次读取全部动态输入 → 按冻结策略本地独立核验 digest（不依赖 helper 重读）→
    数据类输入返回不可变字节映射（代码/语料库条目核验后不入映射，由可信加载器消费）。
    后续 _load_inputs/validate_dir 只从返回字节解析：verify→parse 窗口闭合。"""
    required = [
        "gold_proposals_snapshot", "gold_hn_qc_sample_list",
        "gold_search_plans", "gold_b_verification_plans",
        "gold_search_results_a", "gold_search_results_bv",
        "gold_b_verification_labels", "gold_b_verification_packet",
        "B_VERIFICATION_PACKET_RECEIPT",
        "gold_access_log_a", "gold_access_log_publisher",
        "gold_acquisition_log_a",
        "gold_hn_sampler_py", "reconcile_gold_py", "gold_validate_py", "gold_blind_packet_builder_py", "phase9a_manifest_py",
    ]
    for r in rounds:
        required.extend([
            f"gold_blind_review_packet_r{r}",
            f"gold_blind_packet_types_r{r}",
            f"BLIND_PACKET_RECEIPT_r{r}",
            f"gold_b_labels_r{r}",
            f"B_LABEL_RECEIPT_r{r}",
            f"gold_blind_unblind_map_r{r}",
        ])
    if 3 in rounds:
        required.append("gold_hn_replacement_map")
    # P0-4: retriever_py 与 p8_corpus_db 必须无条件冻结
    # P18-P0-3: gold_item_definitions（四方 item 集合对账的冻结基准）必须无条件冻结，缺失/漂移直接失败
    # P18-P0-1: 信任链依赖 p8_freeze_py 同样必检
    # P25-P0-6: upstream_inputs_sha 入必检清单并入 validated（classic 预期身份从已验证字节解析）
    required.extend(["retriever_py", "p8_corpus_db", "gold_item_definitions", "p8_freeze_py", "upstream_inputs_sha"])
    # P21-P0-1: 可选输入（C 裁决/合并日志）条目存在则同样单次读取+核验入 validated
    validated: dict[str, bytes] = {}
    entries = manifest.get("entries", {})
    for name in required + [n for n in ("gold_c_adjudication", "gold_acquisition_log", "gold_hn_replacement_map") if n in entries and n not in required]:
        entry = entries.get(name)
        if entry is None:
            sys.exit(f"DYNAMIC_INPUT_NOT_FROZEN: {name} (entry missing)")
        path = Path(entry["path"])
        path = path.resolve() if path.is_absolute() else (REPO / path).resolve()
        if not path.exists():
            sys.exit(f"DYNAMIC_INPUT_NOT_FROZEN: {name} (file missing)")
        raw = path.read_bytes()
        if _strategy_digest(raw, entry["strategy"]) != entry["sha256"]:
            sys.exit(f"DYNAMIC_INPUT_NOT_FROZEN: {name} (SHA drift)")
        if not name.endswith("_py") and name != "p8_corpus_db":
            validated[name] = raw
    return validated


RECHECK_EXEMPT: set[str] = set()  # P26-P0-5: 无需现场存在的条目必须显式列名+理由；当前为空（全部 entries 必须在场且字节一致）


def _recheck_inputs_on_disk(gd: Path, manifest: dict, validated: dict[str, bytes]) -> None:
    """P23-P0-6/P24-P0-4: seal/发布前重核对——(a) 全部 validated 数据输入；(b) 实际消费的语料与代码条目
    （p8_corpus_db/retriever/upstream/工具——它们不入 validated 但被链路消费）；(c) classic freeze（身份来自
    upstream 记录，不在 manifest）——当前磁盘 digest 必须仍等于冻结身份。
    任何漂移 → *_DRIFT_BEFORE_SEAL fail-closed（不得 seal、不得发布 receipt/产物；归档现场必须可复算）。"""
    entries = manifest.get("entries", {})

    def _check(logical: str) -> None:
        entry = entries.get(logical)
        if entry is None:
            sys.exit(f"INPUT_DRIFT_BEFORE_SEAL: {logical} (entry missing)")
        path = Path(entry["path"])
        path = path.resolve() if path.is_absolute() else (REPO / path).resolve()
        if not path.exists() or _strategy_digest(path.read_bytes(), entry["strategy"]) != entry["sha256"]:
            sys.exit(f"INPUT_DRIFT_BEFORE_SEAL: {logical}")

    for logical in validated:
        _check(logical)
    # P26-P0-5: 统一遍历全部 manifest entries 重算（不再硬编码子集——gold_launch_py/finalize_gold_py/
    # gold_read_access_py/gold_search_exec_py/gold_unblind_mapper_py/b_workspace_publisher_py/validate_gold_config_py
    # 等全部代码条目同样核对）；豁免名单必须显式列名+理由（当前为空：全部条目必须在场且字节一致）
    for logical in sorted(entries):
        if logical in RECHECK_EXEMPT:
            continue
        _check(logical)
    # P25-P0-6: classic 预期 SHA 从 validated["upstream_inputs_sha"]（预检已核验字节）解析——
    # 不再二次打开 upstream 文件（两次读取间替换可让预期身份来自未冻结字节的 TOCTOU 闭合）；
    # upstream 磁盘字节由上方 _check 重核对，classic 当前字节单独重算比对
    if "upstream_inputs_sha" not in validated:
        sys.exit("INPUT_DRIFT_BEFORE_SEAL: upstream_inputs_sha (not in validated set)")
    up = json.loads(validated["upstream_inputs_sha"].decode("utf-8"))
    classic = P8 / "classic_texts_freeze.json"
    if not classic.exists() or hashlib.sha256(classic.read_bytes()).hexdigest() != up.get("classic_texts_freeze_sha256"):
        sys.exit("CLASSIC_DRIFT_BEFORE_SEAL: classic_texts_freeze.json")


def _concat_jsonl(gd: Path, out_path: Path, sources: list[str], tags: list[str], validated: dict[str, bytes] | None = None) -> None:
    """M-3/P22-P0-2: merge JSONL sources（validated 模式消费已验证字节，不重读磁盘）and atomically write the result."""
    lines = []
    for logical, tag in zip(sources, tags):
        if validated is not None:
            raw = validated.get(logical)
            src_lines = raw.decode("utf-8").splitlines() if raw is not None else []
        else:
            p = gd / f"{logical}.jsonl"
            src_lines = p.read_text(encoding="utf-8").splitlines() if p.exists() else []
        for l in src_lines:
            if l.strip():
                row = json.loads(l)
                row["_source"] = tag
                lines.append(json.dumps(row, ensure_ascii=False, sort_keys=True))
    _atomic_write_text(out_path, "".join(l + "\n" for l in lines))


def _build_staging_acquisition_log(gd: Path, final_items: list[dict], rounds: list[int], validated: dict[str, bytes]) -> Path:
    """P0-5/P21-P0-1: generate a staging acquisition log before validation; do NOT freeze or publish to final path.
    Includes original A records, B/BV/C source records, and finalizer-derived BLOCKED records.
    全部源记录从已验证字节解析（不再重开文件）。Returns the staging path.
    """
    # P0-5: 只合并含 step_id 的结构化记录；原始 B labels 无 step_id，不能当搜索步骤日志
    sources = [("gold_acquisition_log_a", "curator_A"), ("gold_b_verification_labels", "curator_B_verification")]
    lines = []
    seen_pairs = set()
    for logical, tag in sources:
        raw = validated.get(logical)
        if raw is None:
            continue
        for l in raw.decode("utf-8").splitlines():
            if l.strip():
                row = json.loads(l)
                row["_source"] = tag
                pair = (row.get("item_id"), row.get("step_id"))
                if pair in seen_pairs:
                    sys.exit(f"DUPLICATE_STEP_ID_IN_SOURCE: {pair}")
                seen_pairs.add(pair)
                lines.append(json.dumps(row, ensure_ascii=False, sort_keys=True))
    # P12-P0-3: C 裁决去重主键收紧为 (item_id, canonical_key)；同一 pair 的第二条（含矛盾）裁决 fail-closed
    c_raw = validated.get("gold_c_adjudication")
    if c_raw is not None:
        seen_c = set()
        for l in c_raw.decode("utf-8").splitlines():
            if l.strip():
                row = json.loads(l)
                row["_source"] = "curator_C"
                key = (row.get("item_id"), row.get("canonical_key"))
                if key in seen_c:
                    sys.exit(f"CONFLICTING_C_ADJUDICATION: {key}")
                seen_c.add(key)
                lines.append(json.dumps(row, ensure_ascii=False, sort_keys=True))
    # P12-M-2: B 混合盲审派生记录（从各轮 unblind map 机械生成，独立 step_id；controls/fillers 为诊断性不入日志）
    for r in rounds:
        um_raw = validated.get(f"gold_blind_unblind_map_r{r}")
        if um_raw is None:
            continue
        um = json.loads(um_raw.decode("utf-8"))
        for blind_id, e in um["map"].items():
            if e["proposal_type"] not in {"positive_proposal", "hard_negative"}:
                continue
            step_id = f"{e['item_id']}_r{r}_{blind_id}"
            pair = (e["item_id"], step_id)
            if pair in seen_pairs:
                sys.exit(f"DUPLICATE_STEP_ID_IN_STAGING: {pair}")
            seen_pairs.add(pair)
            lines.append(json.dumps({
                "item_id": e["item_id"],
                "step_id": step_id,
                "step_type": "blind_review_derived",
                "round": r,
                "blind_id": blind_id,
                "canonical_key": e["canonical_key"],
                "proposal_type": e["proposal_type"],
                "b_label": e["label"],
                "derived": e["derived"],
                "_source": "curator_B_blind_derived",
            }, ensure_ascii=False, sort_keys=True))
    blocked_at = datetime.datetime.now(datetime.timezone.utc).isoformat()
    for item in final_items:
        if not item["status"].startswith("BLOCKED"):
            continue
        # P0-1: finalizer 汇总记录使用独立 step_id，避免与 A 原始记录冲突
        step_id = f"{item['item_id']}_finalizer_summary"
        pair = (item["item_id"], step_id)
        if pair in seen_pairs:
            sys.exit(f"DUPLICATE_STEP_ID_IN_STAGING: {pair}")
        seen_pairs.add(pair)
        rec = {
            "item_id": item["item_id"],
            "step_id": step_id,
            "step_type": "finalizer_summary",
            "blocked_reason": item.get("blocked_reason", "ACQUISITION_BLOCKED"),
            "blocked_at": blocked_at,
            "derived_by": "finalizer",
        }
        lines.append(json.dumps(rec, ensure_ascii=False, sort_keys=True))
    staging_path = gd / "gold_acquisition_log_staging.jsonl"
    _atomic_write_text(staging_path, "".join(l + "\n" for l in lines))
    return staging_path


def _control_stats(gd: Path, rounds: list[int], validated: dict[str, bytes] | None = None) -> dict[str, int | float]:
    """从各轮类型 sidecar 统计 positive control 使用情况。P22-P0-2: validated 模式消费已验证字节。"""
    total = reused = 0
    unique_refs = set()
    for r in rounds:
        logical = f"gold_blind_packet_types_r{r}"
        if validated is not None:
            raw = validated.get(logical)
            if raw is None:
                continue
            types = json.loads(raw.decode("utf-8")).get("types", {})
        else:
            path = gd / f"gold_blind_packet_types_r{r}.json"
            if not path.exists():
                continue
            types = json.loads(path.read_text(encoding="utf-8")).get("types", {})
        for meta in types.values():
            if meta.get("proposal_type") != "positive_control":
                continue
            total += 1
            ref = meta.get("source_positive_ref")
            if ref:
                unique_refs.add(ref)
            if meta.get("reused"):
                reused += 1
    return {
        "controls_total": total,
        "controls_unique": len(unique_refs),
        "controls_reused": reused,
        "control_reuse_rate": (reused / total) if total else 0.0,
    }


def _write_closure(gd: Path, gold: dict, rounds: list[int], validated: dict[str, bytes] | None = None) -> None:
    items = gold["items"]
    anchored = sum(1 for i in items if i["status"] == "anchored")
    no_positive = sum(1 for i in items if i["status"] == "no_relevant_document_found_under_frozen_plan")
    blocked = sum(1 for i in items if i["status"].startswith("BLOCKED"))
    cstat = _control_stats(gd, rounds, validated)
    closure = "\n".join([
        "# GOLD_CLOSURE",
        f"verdict: {gold['acquisition_verdict']}",
        f"item_count: {len(items)}",
        f"anchored: {anchored}",
        f"no_positive: {no_positive}",
        f"blocked: {blocked}",
        f"blind_rounds: {len(rounds)}",
        f"controls_total: {cstat['controls_total']}",
        f"controls_unique: {cstat['controls_unique']}",
        f"controls_reused: {cstat['controls_reused']}",
        f"control_reuse_rate: {cstat['control_reuse_rate']:.4f}",
        "isolation: B=packet_only A=access_attestation",
        "control_diagnostic: 见 GOLD_RECEIPT.stats（controls_total / controls_unique / controls_reused / control_reuse_rate）",
    ]) + "\n"
    _atomic_write_text(gd / "GOLD_CLOSURE.md", closure)


def _atomic_write_json(path: Path, payload: dict) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    json.loads(tmp.read_text(encoding="utf-8"))
    os.replace(tmp, path)


def _atomic_write_text(path: Path, payload: str) -> None:
    """M-3: atomic text write (tmp -> os.replace)."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(payload, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def _trusted_one(logical: str, entry: dict, repo_root: Path, err: str):
    """P19-P0-1: 单模块可信加载（TOCTOU 闭合）：唯一一次 read_bytes → 按条目策略独立核验
    （raw_bytes / git_canonical_lf 归一化）→ compile(validated_bytes) + exec 注入新模块命名空间，
    绝不让 loader 二次打开源文件；执行失败安全恢复原 sys.modules 条目。与 publisher 同逻辑，各自内联保持文件独立。"""
    import types
    raw = entry["path"]
    path = Path(raw)
    path = path.resolve() if path.is_absolute() else (repo_root / path).resolve()
    if not path.exists():
        sys.exit(f"{err}: {logical} (file missing)")
    validated_bytes = path.read_bytes()
    strategy = entry.get("strategy")
    if strategy == "raw_bytes":
        digest = hashlib.sha256(validated_bytes).hexdigest()
    elif strategy == "git_canonical_lf":
        digest = hashlib.sha256(validated_bytes.replace(b"\r\n", b"\n")).hexdigest()
    else:
        sys.exit(f"{err}: {logical} (unsupported strategy for trusted load: {strategy})")
    if digest != entry["sha256"]:
        sys.exit(f"{err}: {logical} (independent SHA mismatch)")
    mod_name = path.stem
    saved = sys.modules.get(mod_name)
    mod = types.ModuleType(mod_name)
    mod.__file__ = str(path)
    sys.modules[mod_name] = mod
    try:
        exec(compile(validated_bytes, str(path), "exec"), mod.__dict__)
    except BaseException:
        if saved is not None:
            sys.modules[mod_name] = saved
        else:
            sys.modules.pop(mod_name, None)
        raise
    return mod


def _trusted_chain(entries: dict, repo_root: Path, err: str):
    """P18-P0-1/P19-M-1: 两级信任链事务加载（p8_freeze → phase9a_manifest）：任一级失败恢复两级原缓存。"""
    dep_entry = entries.get("p8_freeze_py")
    if dep_entry is None or dep_entry.get("strategy") != "raw_bytes":
        sys.exit(f"{err}: p8_freeze_py (entry missing or strategy not raw_bytes)")
    dep_saved = sys.modules.get("p8_freeze")

    def _restore_dep() -> None:
        if dep_saved is not None:
            sys.modules["p8_freeze"] = dep_saved
        else:
            sys.modules.pop("p8_freeze", None)

    _trusted_one("p8_freeze_py", dep_entry, repo_root, err)
    helper_entry = entries.get("phase9a_manifest_py")
    if helper_entry is None or helper_entry.get("strategy") != "raw_bytes":
        _restore_dep()
        sys.exit(f"{err}: phase9a_manifest_py (entry missing or strategy not raw_bytes)")
    try:
        return _trusted_one("phase9a_manifest_py", helper_entry, repo_root, err)
    except BaseException:
        _restore_dep()
        raise


def _trusted_business_gd(gd: Path, logical: str):
    """P20-P0-2: 业务模块可信加载（gd 参数版：镜像 E2E 时从镜像 manifest 取条目）——
    _trusted_one 返回已验证字节的模块对象；调用方只使用返回对象，绝不再普通 import。"""
    manifest = json.loads((gd / "gold_manifest.json").read_text(encoding="utf-8"))
    entry = manifest.get("entries", {}).get(logical)
    if entry is None:
        sys.exit(f"TRUST_CHAIN_NOT_FROZEN: {logical} (entry missing)")
    return _trusted_one(logical, entry, REPO, "TRUST_CHAIN_NOT_FROZEN")


def _publish_receipt(gd: Path, validated: dict[str, bytes] | None = None) -> None:
    # P20-P0-2: 可信加载已核验字节的 reconcile_gold（不再普通 import）
    rc = _trusted_business_gd(gd, "reconcile_gold_py")
    manifest = json.loads((gd / "gold_manifest.json").read_text(encoding="utf-8"))
    rounds = _rounds_from_manifest(manifest)
    artifacts = sorted(rc.expected_artifact_set(rounds))
    entries_by_name = {Path(e["path"]).name: e for e in manifest["entries"].values()}
    meta = {}
    gold = None
    for name in artifacts:
        entry = entries_by_name.get(name)
        if entry is None:
            # P0-7: 移除 raw SHA 回退；未入 manifest 的 artifact 必须失败，禁止破坏密封契约
            sys.exit(f"ARTIFACT_NOT_IN_MANIFEST: {name}")
        # P24-P0-5: 单次读取每个 artifact → 按 manifest 条目核验 digest → meta/verdict/stats 全部来自这一份字节
        # （seal 与 receipt 之间篡改 gold_v1/输出 → ARTIFACT_BYTES_MISMATCH，不得为漂移输出签发完成标记）
        path = gd / name
        if not path.exists():
            sys.exit(f"ARTIFACT_BYTES_MISMATCH: {name} missing at publish")
        raw = path.read_bytes()
        if _strategy_digest(raw, entry["strategy"]) != entry["sha256"]:
            sys.exit(f"ARTIFACT_BYTES_MISMATCH: {name} (disk drifted from frozen entry at receipt publish)")
        meta[name] = {"sha256": entry["sha256"], "size": len(raw), "strategy": entry["strategy"]}
        if name == "gold_v1.json":
            gold = json.loads(raw.decode("utf-8"))
    if gold is None:
        sys.exit("ARTIFACT_BYTES_MISMATCH: gold_v1.json not in artifact set")
    cstat = _control_stats(gd, rounds, validated)
    receipt = {
        "manifest_sha256": rc.json_canonical_sha(manifest),
        "artifacts": artifacts,
        "artifact_meta": meta,
        "acquisition_verdict": gold["acquisition_verdict"],
        "stats": {
            "anchored": sum(1 for i in gold["items"] if i["status"] == "anchored"),
            "no_positive": sum(1 for i in gold["items"] if i["status"] == "no_relevant_document_found_under_frozen_plan"),
            "blocked": sum(1 for i in gold["items"] if i["status"].startswith("BLOCKED")),
            "blind_rounds": len(rounds),
            **cstat,
        },
        "published_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    _atomic_write_json(gd / "GOLD_RECEIPT.json", receipt)


def main(gold_dir: Path | None = None) -> None:
    gd = gold_dir or PG
    sys.path.insert(0, str(P9))
    sys.path.insert(0, str(P8))
    sys.path.insert(0, str(Path(__file__).resolve().parent))  # 工具目录自身（镜像 E2E 时 gd≠工具目录）
    # P16-P0-2/P19-P0-1: 信任链（p8_freeze → phase9a_manifest）在任何依赖前独立核验已冻结字节并事务加载（TOCTOU 闭合）
    _pre = json.loads((gd / "gold_manifest.json").read_text(encoding="utf-8"))
    pm = _trusted_chain(_pre.get("entries", {}), REPO, "DYNAMIC_INPUT_NOT_FROZEN")
    manifest = _pre
    manifest_rounds = _rounds_from_manifest(manifest)
    disk_rounds = _rounds(gd)
    if disk_rounds != manifest_rounds:
        sys.exit(f"MANIFEST_DISK_ROUND_MISMATCH: manifest={manifest_rounds} disk={disk_rounds}")
    # P0-2/P0-4/P21-P0-1: 单次读取+本地 digest 核验全部动态输入，返回不可变字节映射；后续解析/派生只消费这些字节
    validated = _verify_dynamic_inputs_frozen(gd, manifest, manifest_rounds)
    # P20-P0-2: 可信加载已核验字节的 reconcile_gold 与 gold_validate；后续全流程只使用返回对象
    rc = _trusted_business_gd(gd, "reconcile_gold_py")
    global _TRUSTED_GV
    _TRUSTED_GV = _trusted_business_gd(gd, "gold_validate_py")
    # 恢复分支（spec §8 恢复协议）：sealed 阶段只验证/补发 receipt；动态输入 SHA 已在预检阶段验证，此处不再重复读取
    if manifest["stage"] == "sealed":
        if (gd / "GOLD_RECEIPT.json").exists():
            try:
                receipt = json.loads((gd / "GOLD_RECEIPT.json").read_text(encoding="utf-8"))
            except Exception as exc:
                sys.exit(f"GOLD_RECEIPT_CORRUPT: {exc}")
            rc.check_receipt_manifest_binding(receipt, manifest)
            expected = rc.expected_artifact_set(manifest_rounds)
            if set(receipt["artifacts"]) != expected:
                sys.exit(f"RECEIPT_ARTIFACT_SET_MISMATCH: missing={sorted(expected - set(receipt['artifacts']))[:5]} extra={sorted(set(receipt['artifacts']) - expected)[:5]}")
            rc.check_stats(gd, receipt)
            rc.check_blind_chain(gd, manifest_rounds)
            rc.check_b_isolation(gd)
            rc.check_receipt_meta_against_manifest(gd, receipt, manifest)
            rc.check_disk_against_manifest(gd, manifest, receipt["artifacts"])
            print("finalize_gold: already sealed; receipt verified (idempotent)")
            return
        expected_artifacts = sorted(rc.expected_artifact_set(manifest_rounds))
        rc.check_disk_against_manifest(gd, manifest, expected_artifacts)
        _publish_receipt(gd, validated)
        print("finalize_gold: receipt reissued (sealed-without-receipt recovery)")
        return
    if manifest["stage"] != "code_frozen":
        sys.exit(f"MANIFEST_NOT_CODE_FROZEN: {manifest['stage']}")
    if (gd / "gold_v1.json").exists():
        sys.exit("GOLD_V1_ALREADY_EXISTS")  # one-shot：partial publish fail-closed
    proposals, unblind_maps, bv_labels, c_adj, hn_replacements = _load_inputs(gd, manifest_rounds, validated)
    rounds = manifest_rounds
    sample = json.loads(validated["gold_hn_qc_sample_list"].decode("utf-8"))
    # P0-5/P21-P0-1: B verification 零候选 receipt 从已验证字节解析
    zero_candidate_ids = set(json.loads(validated["B_VERIFICATION_PACKET_RECEIPT"].decode("utf-8")).get("zero_candidate_item_ids", []))
    final_items = derive_final_items(proposals, unblind_maps, bv_labels, c_adj, sample["sampled"], hn_replacements, zero_candidate_ids)
    # P0-2: seal/receipt 前跑完整 gold_validate；112 项/覆盖/冻结集合/双审闭合/BLOCKED 证据未通过则退出
    verdict = "GOLD_READY" if not [i for i in final_items if i["status"].startswith("BLOCKED")] else "GOLD_BLOCKED_ACQUISITION"
    gold = {"schema_version": "1.0", "item_count": 112, "acquisition_verdict": verdict, "items": final_items}
    # P0-5: generate staging acquisition log (not frozen, not final path) and validate from it
    staging_log_path = _build_staging_acquisition_log(gd, final_items, rounds, validated)
    try:
        _TRUSTED_GV.validate_dir(gd, gold=gold, acquisition_log_path=staging_log_path, validated=validated)
    except SystemExit as exc:
        sys.exit(f"FINALIZE_VALIDATION_FAILED: {exc}")
    # P23-P0-6: seal/发布前重核对——预读后磁盘漂移则不得 seal/发布任何产物（归档现场必须可复算）
    _recheck_inputs_on_disk(gd, manifest, validated)
    # P0-5: validation passed → atomically publish staging → final acquisition log and freeze
    final_log_path = gd / "gold_acquisition_log.jsonl"
    _atomic_write_text(final_log_path, staging_log_path.read_text(encoding="utf-8"))
    staging_log_path.unlink()
    pm.freeze(gd / "gold_manifest.json", {"gold_acquisition_log": (final_log_path, "jsonl_canonical")})
    # M-4/M-3/P22-P0-2: after validation, atomically merge remaining artifacts（消费已验证字节，不重读磁盘）
    _concat_jsonl(gd, gd / "gold_search_results.jsonl",
                  ["gold_search_results_a", "gold_search_results_bv"],
                  ["A_search", "B_verification"], validated)
    _atomic_write_json(gd / "gold_v1.json", gold)
    _concat_jsonl(gd, gd / "gold_access_log.jsonl",
                  ["gold_access_log_a", "gold_access_log_publisher"],
                  ["curator_A", "publisher"], validated)
    _write_closure(gd, gold, rounds, validated)
    # 冻结 sealed 条目 → sealed → RECEIPT 最后发布
    entries = {
        "gold_v1": (gd / "gold_v1.json", "json_canonical"),
        "gold_search_results": (gd / "gold_search_results.jsonl", "jsonl_canonical"),
        "gold_access_log": (gd / "gold_access_log.jsonl", "jsonl_canonical"),
        "GOLD_CLOSURE": (gd / "GOLD_CLOSURE.md", "raw_bytes"),
    }
    pm.freeze(gd / "gold_manifest.json", entries)
    pm.set_stage(gd / "gold_manifest.json", "sealed")
    _publish_receipt(gd, validated)
    print(f"finalize_gold: acquisition_verdict={verdict}, manifest sealed, GOLD_RECEIPT published")


def _main_impl(gd: Path, argv: list[str]) -> None:
    """P25-P0-3: CLI 业务入口——由外部 bootstrap → launcher 从已验证字节模块调用（gd 显式传入）；
    发布/seal/receipt 的最终执行者同样不得绕过信任门面直接执行。"""
    main(gold_dir=gd)


if __name__ == "__main__":
    # P25-P0-3: 直接执行已禁用——生产入口统一走外部 bootstrap：
    # python -c "$BOOTSTRAP" finalize_gold_py --gold-dir docs/phase9a/gold
    sys.exit("DIRECT_EXECUTION_DISABLED: use bootstrap finalize_gold_py --gold-dir DIR")
```

guard_data_artifacts.py 修改（在现有 hook 中新增，自验 receipt→manifest 绑定 + guard config 条目 SHA）：
```python
def load_gold_guard_config(receipt_path: Path, manifest_path: Path) -> dict | None:
    if not receipt_path.exists():
        return None  # 未激活
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    expected = hashlib.sha256(json.dumps(manifest, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n").hexdigest()
    if receipt.get("manifest_sha256") != expected:
        sys.exit("RECEIPT_MANIFEST_SHA_MISMATCH")
    entry = manifest.get("entries", {}).get("gold_guard_config")
    if entry is None:
        sys.exit("GUARD_CONFIG_NOT_FROZEN")
    gc_path = manifest_path.with_name("gold_guard_config.json")
    config = json.loads(gc_path.read_text(encoding="utf-8"))
    gc_actual = hashlib.sha256(json.dumps(config, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n").hexdigest()
    if gc_actual != entry["sha256"]:
        sys.exit("GUARD_CONFIG_SHA_DRIFT")
    # M-2/P20-P0-2: reconcile_gold 可信加载——单次读字节、独立核验（按冻结策略）、compile+exec 注入局部模块对象；
    # TOCTOU 闭合且不受 sys.modules 缓存投毒影响（不普通 import）
    repo = manifest_path.resolve().parent.parent.parent.parent
    code_entry = manifest.get("entries", {}).get("reconcile_gold_py")
    if code_entry is None:
        sys.exit("GUARD_CODE_NOT_FROZEN")
    code_path = Path(code_entry["path"])
    code_path = code_path.resolve() if code_path.is_absolute() else (repo / code_path).resolve()
    if not code_path.exists():
        sys.exit("GUARD_CODE_NOT_FROZEN")
    validated_bytes = code_path.read_bytes()
    strategy = code_entry.get("strategy")
    if strategy == "raw_bytes":
        digest = hashlib.sha256(validated_bytes).hexdigest()
    elif strategy == "git_canonical_lf":
        digest = hashlib.sha256(validated_bytes.replace(b"\r\n", b"\n")).hexdigest()
    else:
        sys.exit("GUARD_CODE_NOT_FROZEN")
    if digest != code_entry["sha256"]:
        sys.exit("GUARD_CODE_NOT_FROZEN")
    import types
    reconcile_gold = types.ModuleType("reconcile_gold")
    reconcile_gold.__file__ = str(code_path)
    exec(compile(validated_bytes, str(code_path), "exec"), reconcile_gold.__dict__)
    # P0-1: receipt.artifacts 必须精确等于 expected_artifact_set(rounds)，而非完整 manifest entries
    rounds = sorted({int(k.split("_r")[1].split(".")[0]) for k in manifest["entries"] if "gold_blind_review_packet_r" in k})
    expected = reconcile_gold.expected_artifact_set(rounds)
    if set(receipt.get("artifacts", [])) != expected:
        sys.exit("GUARD_RECEIPT_ARTIFACT_SET_MISMATCH")
    return config
```

**v9 计划明确：** finalize_gold.py 为完整生产代码（含恢复协议：sealed+receipt 幂等验证 / sealed-without-receipt 补发 / partial publish 与字节漂移 fail-closed），无 TODO/补全委托。guard 不接受外部 `receipt_valid` 布尔参数。

- [ ] **Step 4: 冻结 finalize + guard → 推进 code_frozen → 测试转绿 → Commit**

```python
import sys
from pathlib import Path
sys.path.insert(0, "docs/phase8/marriage-capability")
sys.path.insert(0, "docs/phase9a/retrieval")
import phase9a_manifest as pm
PG = Path("docs/phase9a/gold")
m = PG / "gold_manifest.json"
pm.freeze(m, {
    "finalize_gold_py": (PG / "finalize_gold.py", "git_canonical_lf"),
    "guard_data_artifacts_py": (Path(".qoder/hooks/guard_data_artifacts.py"), "git_canonical_lf"),
})
pm.set_stage(m, "code_frozen")
print("finalize + guard frozen; stage=code_frozen")
```

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldFinalizerAndGuard -q`
Expected: PASS。
```powershell
git add -- docs/phase9a/gold/gold_manifest.json docs/phase9a/gold/finalize_gold.py .qoder/hooks/guard_data_artifacts.py tests/test_phase9a_gold.py
git diff --cached --name-only
git commit -m "feat(phase9a-gold): finalizer + guard frozen; code_frozen"
```

---

## Task 10: A 采集并冻结 proposal/HN/no-positive 快照

**Files:**
- Create: `docs/phase9a/gold/gold_proposals_snapshot.json`
- Create: `docs/phase9a/gold/gold_search_results_a.jsonl`
- Create: `docs/phase9a/gold/gold_access_log_a.jsonl`
- Create: `docs/phase9a/gold/gold_acquisition_log_a.jsonl`
- Modify: `docs/phase9a/gold/gold_manifest.json`
- Test: `tests/test_phase9a_gold.py`

**gold_proposals_snapshot.json schema：**
```json
{
  "schema_version": "1.0",
  "items": {
    "mingli_ftb_0002#k4": {
      "status": "anchored | no_relevant_document_found_under_frozen_plan | BLOCKED_ACQUISITION | BLOCKED_HARD_NEGATIVE_ACQUISITION",
      "blocked_reason": "（A 仅可填）ACQUISITION_BLOCKED；其余五类（HARD_NEGATIVE_REJECTED | NO_POSITIVE_VERIFICATION_FAILED | C_MISSING | C_ADJUDICATED_REJECTED | C_ADJUDICATION_INCONCLUSIVE）由 finalizer 派生",
      "blocked_detail_code": "SEARCH_EXECUTED_NO_CANDIDATE | CANDIDATE_REVIEW_INCOMPLETE（仅 blocked_reason=ACQUISITION_BLOCKED 时必填）",
      "positives": [{"canonical_key": "...", "evidence_quote": "...", "trace_step_refs": ["0002k4_s1@..."]}],
      "hard_negatives": [{"canonical_key": "...", "collision_terms": [...], "evidence_quote": "...", "why_negative": "...", "trace_step_refs": ["0002k4_hn_s1@..."]}],
      "no_positive_evidence": {"executed_step_ids": [...], "all_candidates_reviewed": true}
    }
  }
}
```

**P16-P0-1 生产者所有权（spec v1.8 冻结）：** A snapshot（B/C 审核前冻结）仅允许 `ACQUISITION_BLOCKED + blocked_detail_code`（采集期可知的阻塞）；HN/BV/C 类 reason 依赖 B/C 结果，A 冻结时不可知，禁止填写——冻结前 `validate_proposals_snapshot` 与 derive 双重 fail-closed（`BLOCKED_REASON_NOT_PRODUCIBLE_BY_A`）。C 人工输入只写四态 `c_label`；validator 不生产 reason，用共用派生实现重算并与产物精确比较。

**P0-2 冻结契约：** `blocked_reason` 全集为上述六个机器枚举（spec v1.8 APPROVED，commit `ad97083`）；`A_B_DISAGREEMENT_UNRESOLVED` 已删除（P15-P0-3）：proposal snapshot 冻结先于 B 盲审，人工不可预知 A/B 分歧；未裁决分歧一律 `C_MISSING`。

**P14-P0-1/P15-P0-1 C 裁决四态状态机与优先级（spec v1.8 冻结）：** 无裁决 → `C_MISSING`；relevant → third_party_adjudicated；irrelevant → pair 闭合拒绝，锚定优先（有其他 confirmed positives → anchored，否则 `C_ADJUDICATED_REJECTED`，不进 no_positive 流程）；partial/uncertain → `C_ADJUDICATION_INCONCLUSIVE`。**完整性优先**：无裁决与 partial/uncertain 任一存在即 item 无条件 BLOCKED（已确认 positives 仍记录在 item 内）；多 pair 优先级：`C_ADJUDICATION_INCONCLUSIVE > C_MISSING > HARD_NEGATIVE_REJECTED > C_ADJUDICATED_REJECTED`。

**P15-P0-2 互斥契约（spec v1.8 冻结）：** 同一 item 不得同时提交 positive proposals 与 no_positive_evidence；违反 → derive fail-closed（`POSITIVES_NO_POSITIVE_EVIDENCE_CONFLICT`）。

**P12-P0-4 冻结契约：** `blocked_reason=ACQUISITION_BLOCKED` 时必须同时填写 `blocked_detail_code`，仅允许两个机器枚举（定义于 `gold_validate.BLOCKED_DETAIL_CODES`，人工输入/derive/validator 共用）；每个 code 的来源证据由 validator 机械核验：`SEARCH_EXECUTED_NO_CANDIDATE` = 冻结计划全部 positive_search step 均已执行（logged == planned）且候选清单均为空；`CANDIDATE_REVIEW_INCOMPLETE` = 至少一个已执行 positive_search step 的 reviewed 集合与候选集合不相等，且 logged 不超出冻结计划。无 detail code 的 generic reason 一律 fail-closed。

**P13-M-2 spec 同步（已 APPROVED）：** 本计划依赖的 schema 变更已由 spec v1.8 冻结（commit `ad97083`，APPROVED，取代 v1.7）：C 裁决四态状态机与完整性/锚定优先级、六枚举 blocked_reason 与生产者所有权（`A_B_DISAGREEMENT_UNRESOLVED` 已删除）、positives/no_positive_evidence 互斥、blocked_detail_code、阶段级 BLOCKED 只 fail-closed 退出不入 gold_v1。

**⏸ 暂停点（人工主体）：** curator_A 使用冻结工具执行：
1. 对每 item 执行搜索计划：`gold_search_exec.py --plan-file ... --step-id ... --results-file gold_search_results_a.jsonl`
2. 经 `gold_read_access.py` 读取语料，自动记录 `gold_access_log_a.jsonl`
3. 在 `gold_proposals_snapshot.json` 中填写 positives / hard_negatives / no_positive_evidence
4. 将 A 的判定过程写入 `gold_acquisition_log_a.jsonl`（每行一个 step 轨迹；`reviewed_canonical_keys` 必填；BLOCKED 项须在同一 item 最后补 `blocked_reason` + `blocked_at`）

**A 采集完成后冻结快照——持久化 producer `gold_freeze_snapshot.py`（P27-P0-3：取代未落盘 inline 脚本；完整生产版）：**
```python
"""Phase 9A-Gold：A 采集快照冻结 producer（Task 10；经 bootstrap → launcher 执行）。

P27-P0-3: 本文件以 git_canonical_lf 冻结（gold_freeze_snapshot_py）、提交进 HEAD（git 锚生效）后，
经外部 bootstrap → launcher（allowlist + git HEAD 锚）加载执行；内部工具加载复用 launcher 的
allowlist+锚+可信加载（不再仅依赖 manifest SHA）。
P27-P0-4: 全部输入经 _read_validated 单次读取+核验，解析/裁决/冻结只消费 validated 字节。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent.parent
PG = REPO / "docs" / "phase9a" / "gold"


def _strategy_digest(raw: bytes, strategy: str) -> str:
    """P21-P0-1: 与 p8_freeze 冻结口径逐字一致的本地 digest（对已读取字节计算，不重开文件）。"""
    if strategy == "raw_bytes":
        return hashlib.sha256(raw).hexdigest()
    if strategy == "git_canonical_lf":
        return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
    if strategy == "json_canonical":
        obj = json.loads(raw.decode("utf-8"))
        return hashlib.sha256((json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")).hexdigest()
    if strategy == "jsonl_canonical":
        lines = [l for l in raw.decode("utf-8").splitlines() if l.strip()]
        payload = "".join(json.dumps(json.loads(l), sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n" for l in lines)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()
    sys.exit(f"UNKNOWN_STRATEGY: {strategy}")


def _gold_launch():
    """P27-P0-3: 复用 bootstrap 已核验加载的 gold_launch 模块（allowlist + git 锚 + 可信加载）；
    producer 自身经 launcher 加载，故 sys.modules['gold_launch'] 必为已验证字节模块——未绑定即 fail-closed。"""
    gl = sys.modules.get("gold_launch")
    if gl is None:
        sys.exit("PRODUCER_LAUNCHER_NOT_BOUND: run via bootstrap")
    return gl


def _anchor_and_load(logical: str, entries: dict):
    """P27-P0-3: 经 launcher 的 allowlist + git HEAD 锚 + 可信加载执行工具（协调篡改 manifest+工具文件无法通过）。"""
    gl = _gold_launch()
    entry = entries.get(logical)
    if entry is None:
        sys.exit(f"TRUST_CHAIN_NOT_FROZEN: {logical} (entry missing)")
    gl._git_anchor_check(logical, entry, REPO)
    return gl._trusted_one(logical, entry, REPO, "TRUST_CHAIN_NOT_FROZEN")


def _read_validated(gd: Path, logicals: list[str]) -> dict[str, bytes]:
    """P27-P0-4: 按冻结条目单次读取+本地 digest 核验，返回 validated 映射；
    所有解析/裁决/冻结只消费该映射（verify→use 窗口闭合）。"""
    manifest = json.loads((gd / "gold_manifest.json").read_bytes().decode("utf-8"))
    entries = manifest.get("entries", {})
    validated: dict[str, bytes] = {}
    for logical in logicals:
        entry = entries.get(logical)
        if entry is None:
            sys.exit(f"PRODUCER_INPUT_NOT_FROZEN: {logical}")
        path = Path(entry["path"])
        path = path.resolve() if path.is_absolute() else (REPO / path).resolve()
        if not path.exists():
            sys.exit(f"PRODUCER_INPUT_NOT_FROZEN: {logical} (file missing)")
        raw = path.read_bytes()
        if _strategy_digest(raw, entry["strategy"]) != entry["sha256"]:
            sys.exit(f"PRODUCER_INPUT_DRIFT: {logical}")
        validated[logical] = raw
    return validated


def _main_impl(gd: Path, argv: list[str]) -> None:
    """P27-P0-3/P0-4: Task 10 冻结协议——definitions 经 _read_validated 单次核验后解析；
    helper/validator 经 allowlist+git 锚可信加载；gv.freeze_validated_snapshot 完成
    单次读取→digest→validate→journal 事务冻结（失败时 manifest 字节不变）。"""
    manifest = json.loads((gd / "gold_manifest.json").read_bytes().decode("utf-8"))
    entries = manifest.get("entries", {})
    pm = _anchor_and_load("phase9a_manifest_py", entries)
    gv = _anchor_and_load("gold_validate_py", entries)
    # P18-P0-3/P21-P0-1/P27-P0-4: definitions 冻结身份核验 + 单次读取解析（同一份字节）
    validated = _read_validated(gd, ["gold_item_definitions"])
    pm.verify_frozen(gd / "gold_manifest.json", ["gold_item_definitions"], required_stage=None)
    _defs = json.loads(validated["gold_item_definitions"].decode("utf-8"))["items"]
    gv.freeze_validated_snapshot(gd, {d["item_id"] for d in _defs})
    print("A acquisition snapshot frozen (validated-bytes freeze protocol)")


if __name__ == "__main__":
    # P27-P0-3: 直接执行已禁用——生产入口统一走外部 bootstrap：
    # python -c "$BOOTSTRAP" gold_freeze_snapshot_py --gold-dir docs/phase9a/gold
    sys.exit("DIRECT_EXECUTION_DISABLED: use bootstrap gold_freeze_snapshot_py")
```

**冻结 producer + Commit（P27-P0-3 git 锚前提：先提交后 bootstrap 运行）：**
```python
import sys
from pathlib import Path
sys.path.insert(0, "docs/phase8/marriage-capability")
sys.path.insert(0, "docs/phase9a/retrieval")
import phase9a_manifest as pm
PG = Path("docs/phase9a/gold")
pm.freeze(PG / "gold_manifest.json", {"gold_freeze_snapshot_py": (PG / "gold_freeze_snapshot.py", "git_canonical_lf")})
print("freeze-snapshot producer frozen")
```
```powershell
git add -- docs/phase9a/gold/gold_freeze_snapshot.py docs/phase9a/gold/gold_manifest.json
git diff --cached --name-only
git commit -m "feat(phase9a-gold): snapshot freeze producer persisted + frozen (git anchor prerequisite)"
```

Run（P26-P0-2/P27-P0-3：单一自包含 invocation，here-string 全文与命令约定段逐字相同）：
```powershell
$BOOTSTRAP = @'
import hashlib,json,subprocess,sys,types
from pathlib import Path
t=subprocess.run(['git','rev-parse','--show-toplevel'],capture_output=True,text=True)
if t.returncode!=0 or not t.stdout.strip():
    raise SystemExit('BOOTSTRAP_REPO_ROOT_UNRESOLVED')
R=Path(t.stdout.strip()).resolve()
argv=sys.argv[1:]
gi=(argv.index('--gold-dir') if '--gold-dir' in argv else None)
gd=(Path(argv[gi+1]) if gi is not None else R/'docs/phase9a/gold')
m=json.loads((gd/'gold_manifest.json').read_bytes())
e=m['entries']['gold_launch_py']
if e['strategy']!='git_canonical_lf':
    raise SystemExit('BOOTSTRAP_LAUNCHER_STRATEGY_UNEXPECTED')
p=Path(e['path'])
p=(p.resolve() if p.is_absolute() else (R/p).resolve())
b=p.read_bytes()
d=hashlib.sha256(b.replace(b'\r\n',b'\n')).hexdigest()
g=subprocess.run(['git','-C',str(R),'show','HEAD:docs/phase9a/gold/gold_launch.py'],capture_output=True)
if g.returncode!=0 or not g.stdout:
    raise SystemExit('BOOTSTRAP_GIT_ANCHOR_UNAVAILABLE')
a=hashlib.sha256(g.stdout.replace(b'\r\n',b'\n')).hexdigest()
if d!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_GIT_DRIFT')
if e['sha256']!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_SHA_MISMATCH')
mod=types.ModuleType('gold_launch')
mod.__file__=str(p)
sys.modules['gold_launch']=mod
exec(compile(b,str(p),'exec'),mod.__dict__)
mod.bootstrap_main(argv)
'@
$out = & .venv/Scripts/python.exe -c $BOOTSTRAP gold_freeze_snapshot_py --gold-dir docs/phase9a/gold 2>&1
if ($LASTEXITCODE -ne 0 -or "$out" -notmatch 'A acquisition snapshot frozen') { throw "bootstrap run failed: $out" }
```
Expected: 无 throw（即 `A acquisition snapshot frozen (validated-bytes freeze protocol)`）。

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py -q`
Expected: PASS（测试仅检查文件存在与 manifest 条目）。
```powershell
git add -- docs/phase9a/gold/gold_manifest.json docs/phase9a/gold/gold_proposals_snapshot.json docs/phase9a/gold/gold_search_results_a.jsonl docs/phase9a/gold/gold_access_log_a.jsonl docs/phase9a/gold/gold_acquisition_log_a.jsonl tests/test_phase9a_gold.py
git diff --cached --name-only
git commit -m "feat(phase9a-gold): A acquisition snapshots frozen"
```

---

## Task 11: 生成 HN sample + r1 packet + verification packet 并冻结

**Files:**
- Create: `docs/phase9a/gold/gold_hn_qc_sample_list.json`
- Create: `docs/phase9a/gold/gold_blind_review_packet_r1.jsonl`
- Create: `docs/phase9a/gold/BLIND_PACKET_RECEIPT_r1.json`
- Create: `docs/phase9a/gold/gold_b_verification_packet.jsonl`
- Create: `docs/phase9a/gold/B_VERIFICATION_PACKET_RECEIPT.json`
- Modify: `docs/phase9a/gold/gold_manifest.json`
- Test: `tests/test_phase9a_gold.py`

**产物构造顺序与冻结语义（P28-P0-2 单事务字节一致 + P29-P0-5 两事务冻结顺序）：**

1. 构造顺序：HN sample 列表 → r1 packet（+ 类型 sidecar + receipt）→ verification packet（+ receipt）
2. 全部产物在内存成形为字节，receipt 由**同一份字节**派生；不再「写盘 → `pm.freeze` 重新读盘」
3. **P29-P0-5（spec §11.3）：样本必须先于 r1 构造冻结 → 拆两个 journal 事务**——
   事务 A 只发布 `gold_hn_qc_sample_list`；事务 A 落定后 `_read_validated` 回读其冻结字节，
   r1 盲审包只用这份 `sampled` 构造；事务 B 再原子发布 r1/BV 六个目标。被验证的字节 == 被冻结的字节 == 落盘字节
4. 任一事中断 → 该事务 manifest 未追加、journal 留存，重跑幂等 resume 收敛；
   样本已由事务 A 落定则不会被回滚，恢复后顺序仍满足「样本先于 r1」
5. **P29-P0-3**：无 no-positive item 时 BV 搜索零执行、`gold_search_results_bv.jsonl` 不产生——空结果显式表示为 `b""` 并纳入事务 B 冻结（不得无条件 `read_bytes` 抛错）
6. **P29-P0-4/P30-P0-3/P31-P0-1/P32-中优**：崩溃重跑复用现场 `gold_search_results_bv.jsonl` 前必须经 `se.validate_reusable_bv_rows`——行内摘要自洽 + 步骤集合精确 + **`recomputed` 含该 step 的重算证据**（缺证据即 `BV_RESULTS_RECOMPUTE_MISSING`，不得把缺 key 当成零候选）+ **现场行与「冻结 step + `se.recompute_candidates` 重算候选」重建的规范执行行（`se.canonical_exec_row`）逐字段相等**（`step_id`/`step_binding_sha256`/`item_id`/`ordered_candidate_keys`/`candidate_count`；行内 `candidate_keys_sha256` 由自洽门核验）；行内/绑定摘要都能被现场文件修改者同步重算，不足以自证真实执行，而只比候选集会让改过的 `item_id` 把正确条文绑到错误知识项；拒绝重复/额外/缺重算证据/绑定漂移/item 不符/候选不符/计数不符行
7. **P30-P0-2**：现场结果**单次读取**——解析、复核、复用判定与 `_stage()` 全部由同一份字节派生（旧实现校验 `final_rows` 后再 `read_bytes()` 入事务，两次读取之间换盘会让 packet 与冻结搜索证据来自不同结果）；空集以 `b""` 入事务

**生产脚本——持久化 producer `gold_build_packets.py`（P27-P0-3：取代未落盘 inline 脚本；完整生产版）：**

```python
"""Phase 9A-Gold：HN sample + r1 盲审包 + B verification 包 producer（Task 11；经 bootstrap → launcher 执行）。

P27-P0-3: 本文件以 git_canonical_lf 冻结（gold_build_packets_py）、提交进 HEAD 后经外部 bootstrap →
launcher（allowlist + git HEAD 锚）加载执行；内部工具经 launcher 的 allowlist+锚+可信加载。
P27-P0-4: snapshot/BV plans 等输入经 _read_validated 单次读取+核验，解析/派生/冻结只消费 validated 字节
（搜索参数被短暂替换但保留相同 step ID 的场景无法进入产物）。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent.parent
PG = REPO / "docs" / "phase9a" / "gold"


def _strategy_digest(raw: bytes, strategy: str) -> str:
    """P21-P0-1: 与 p8_freeze 冻结口径逐字一致的本地 digest（对已读取字节计算）。"""
    if strategy == "raw_bytes":
        return hashlib.sha256(raw).hexdigest()
    if strategy == "git_canonical_lf":
        return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
    if strategy == "json_canonical":
        obj = json.loads(raw.decode("utf-8"))
        return hashlib.sha256((json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")).hexdigest()
    if strategy == "jsonl_canonical":
        lines = [l for l in raw.decode("utf-8").splitlines() if l.strip()]
        payload = "".join(json.dumps(json.loads(l), sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n" for l in lines)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()
    sys.exit(f"UNKNOWN_STRATEGY: {strategy}")


def _gold_launch():
    """P27-P0-3: 复用 bootstrap 已核验加载的 gold_launch 模块；未绑定即 fail-closed。"""
    gl = sys.modules.get("gold_launch")
    if gl is None:
        sys.exit("PRODUCER_LAUNCHER_NOT_BOUND: run via bootstrap")
    return gl


def _anchor_and_load(logical: str, entries: dict):
    """P27-P0-3: 经 launcher 的 allowlist + git HEAD 锚 + 可信加载执行工具。"""
    gl = _gold_launch()
    entry = entries.get(logical)
    if entry is None:
        sys.exit(f"TRUST_CHAIN_NOT_FROZEN: {logical} (entry missing)")
    gl._git_anchor_check(logical, entry, REPO)
    return gl._trusted_one(logical, entry, REPO, "TRUST_CHAIN_NOT_FROZEN")


def _read_validated(gd: Path, logicals: list[str]) -> dict[str, bytes]:
    """P27-P0-4: 按冻结条目单次读取+本地 digest 核验，返回 validated 映射（解析只消费该映射）。"""
    manifest = json.loads((gd / "gold_manifest.json").read_bytes().decode("utf-8"))
    entries = manifest.get("entries", {})
    validated: dict[str, bytes] = {}
    for logical in logicals:
        entry = entries.get(logical)
        if entry is None:
            sys.exit(f"PRODUCER_INPUT_NOT_FROZEN: {logical}")
        path = Path(entry["path"])
        path = path.resolve() if path.is_absolute() else (REPO / path).resolve()
        if not path.exists():
            sys.exit(f"PRODUCER_INPUT_NOT_FROZEN: {logical} (file missing)")
        raw = path.read_bytes()
        if _strategy_digest(raw, entry["strategy"]) != entry["sha256"]:
            sys.exit(f"PRODUCER_INPUT_DRIFT: {logical}")
        validated[logical] = raw
    return validated


_TASK11_ARTIFACTS: dict[str, tuple[str, str]] = {
    "gold_hn_qc_sample_list": ("gold_hn_qc_sample_list.json", "json_canonical"),
    "gold_blind_review_packet_r1": ("gold_blind_review_packet_r1.jsonl", "jsonl_canonical"),
    "gold_blind_packet_types_r1": ("gold_blind_packet_types_r1.json", "json_canonical"),
    "BLIND_PACKET_RECEIPT_r1": ("BLIND_PACKET_RECEIPT_r1.json", "json_canonical"),
    "gold_b_verification_packet": ("gold_b_verification_packet.jsonl", "jsonl_canonical"),
    "B_VERIFICATION_PACKET_RECEIPT": ("B_VERIFICATION_PACKET_RECEIPT.json", "json_canonical"),
    "gold_search_results_bv": ("gold_search_results_bv.jsonl", "jsonl_canonical"),
}
# P28-中优1: gold_access_log_publisher 不在本 Task 冻结集内——r2/r3（Task 12 build-round）仍会追加语料读取，
# 该日志由 Task 12 c-freeze 在全部轮次读取完成后单次读取并冻结（append-only 下唯一一次冻结）。


def _main_impl(gd: Path, argv: list[str]) -> None:
    """P27-P0-3/P0-4: Task 11 producer——工具经 allowlist+git 锚可信加载；输入从 validated 字节解析。

    P28-P0-2: 消除「验证的字节 != 冻结的字节」窗口——全部产物在内存成形为字节，receipt 由
    同一份字节派生，最后一次 freeze_prevalidated journal 事务原子发布目标 + 追加 manifest
    （原先每段 write→pm.freeze 都会重新读盘，替换物可进入 manifest）。任一环节失败 → manifest
    不含新条目且 journal 留存，重跑先幂等 resume 再判定完整性收敛。

    P29-P0-5: 按 spec §11.3「HN 抽查样本先于 r1 构造冻结」拆成两个事务——事务 A 单独发布
    样本，事务 B 发布 r1/BV 产物；r1 构造只消费事务 A 落定后回读的冻结样本字节。两个事务
    之间的中断（A 已落定、B 未完成）由重跑幂等收敛，且恢复后顺序仍满足「样本先于 r1」。

    P30-P0-2/P0-3/P31-P0-1: 现场 BV 搜索结果**单次读取**（解析、复核、复用判定与 `_stage()` 共用该份
    字节派生出的最终行），复用前以 `se.recompute_candidates`（冻结检索器 + 冻结语料）逐项复核
    ——行内/绑定摘要可被现场文件修改者同步重算，不足以自证真实执行；且复核是**逐字段**比较
    「冻结 step + 重算候选」重建的规范执行行，改过的 item_id/candidate_count 一律拒绝。
    """
    manifest = json.loads((gd / "gold_manifest.json").read_bytes().decode("utf-8"))
    entries = manifest.get("entries", {})
    gv = _anchor_and_load("gold_validate_py", entries)
    # P28-P0-2: 上次事务若中断（journal 留存），先以空集幂等收敛——发布 journal 字节副本 +
    # 追加 manifest + 清除 journal；随后 completeness 判定直接返回，append-only 日志不被再次追加而漂移
    if (gd / "freeze_journal.tmp").exists():
        gv.freeze_prevalidated(gd / "gold_manifest.json", {})
    entries_now = json.loads((gd / "gold_manifest.json").read_bytes().decode("utf-8")).get("entries", {})
    complete = True
    for name, (fname, _strategy) in _TASK11_ARTIFACTS.items():
        e = entries_now.get(name)
        p = gd / fname
        if e is None or not p.exists() or _strategy_digest(p.read_bytes(), e["strategy"]) != e["sha256"]:
            complete = False
            break
    if complete:
        print("HN sample + r1 packet + verification packet frozen")
        return
    sampler = _anchor_and_load("gold_hn_sampler_py", entries)
    builder = _anchor_and_load("gold_blind_packet_builder_py", entries)
    se = _anchor_and_load("gold_search_exec_py", entries)
    ra = _anchor_and_load("gold_read_access_py", entries)
    # P27-P0-4: 输入单次读取+核验，解析只消费 validated 字节
    validated = _read_validated(gd, ["gold_proposals_snapshot", "gold_b_verification_plans"])
    snapshot = json.loads(validated["gold_proposals_snapshot"].decode("utf-8"))
    bv_plans = json.loads(validated["gold_b_verification_plans"].decode("utf-8"))["plans"]

    def _pub_read(key: str) -> str:
        """P28-P0-2: 语料读取一律落到传入 gd 的发布日志（不再写死真实 PG）——镜像/临时 gd 可运行。"""
        return ra.read_corpus(key, role="publisher", log_path=gd / "gold_access_log_publisher.jsonl")

    def _stage(bucket: dict, logical: str, raw: bytes) -> None:
        """P28-P0-2: 产物字节入指定事务集（发布前解析校验 + digest 由同一份字节计算），不单独落盘/冻结。"""
        fname, strategy = _TASK11_ARTIFACTS[logical]
        if logical in bucket:
            sys.exit(f"PRODUCER_DUPLICATE_STAGE: {logical}")
        text = raw.decode("utf-8")
        if strategy == "json_canonical":
            json.loads(text)
        elif strategy == "jsonl_canonical":
            for line in text.splitlines():
                if line.strip():
                    json.loads(line)
        bucket[logical] = (gd / fname, strategy, _strategy_digest(raw, strategy), raw)

    # 1. HN 抽查样本：P29-P0-5（spec §11.3「HN 抽查样本先于 r1 构造冻结」）——样本先进独立事务 A
    #    单独发布落定；r1 盲审包只消费事务 A 冻结后回读的样本字节，绝不用中间内存对象构造。
    hn_candidates = {item_id: [hn["canonical_key"] for hn in item["hard_negatives"]] for item_id, item in snapshot["items"].items()}
    sample_list = sampler.sample_hn(hn_candidates, seed=20260814, ratio=0.2)
    tx_a: dict[str, tuple[Path, str, str, bytes]] = {}
    _stage(tx_a, "gold_hn_qc_sample_list", sampler.sample_list_bytes(sample_list))
    gv.freeze_prevalidated(gd / "gold_manifest.json", tx_a)
    # 事务 A 落定后从冻结条目单次读取+核验：r1 构造的 sampled 必然等于已冻结字节
    sampled_frozen = json.loads(_read_validated(gd, ["gold_hn_qc_sample_list"])["gold_hn_qc_sample_list"].decode("utf-8"))["sampled"]

    # 2. r1 blind packet（含类型 sidecar；publisher 日志独立，不碰 A attestation）
    # P0-4: r1 不放 positive controls（未确认正例不得污染 B 盲审）
    items: dict[str, tuple[Path, str, str, bytes]] = {}
    confirmed = []
    packet, packet_types = builder.build_packet(
        round_num=1,
        proposals=snapshot["items"],
        sampled_hn=sampled_frozen,
        confirmed_positives=confirmed,
        seed=20260815,
        trigger_condition_met=True,
        read_corpus=_pub_read,
    )
    packet_raw = builder.packet_bytes(packet)
    types_raw = builder.types_sidecar_bytes(packet_raw, packet_types, 1)
    receipt1 = builder.packet_receipt_from_bytes(packet_raw, types_raw)
    receipt1["round"] = 1
    _stage(items, "gold_blind_review_packet_r1", packet_raw)
    _stage(items, "gold_blind_packet_types_r1", types_raw)
    _stage(items, "BLIND_PACKET_RECEIPT_r1", builder.receipt_bytes(receipt1))

    # 3. B verification packet（no-positive 子集；bv 结果写独立文件，不碰 A 冻结文件）
    no_positive_items = [item_id for item_id, item in snapshot["items"].items() if item["status"] == "no_relevant_document_found_under_frozen_plan"]
    bv_results_file = gd / "gold_search_results_bv.jsonl"
    # P29-P0-4: 期望步骤集合由冻结 bv_plans 展开（前序循环内逐个 next() 改为一次性展开，复用/执行共用同一集合）
    expected_steps = [step for item_id in no_positive_items
                      for step in next(p for p in bv_plans if p["item_id"] == item_id)["steps"]]
    # P30-P0-3/P31-P0-1: 复用的**独立证据**——用冻结检索器 + 冻结语料重算每个期望步骤候选。现场行的行内
    # 摘要与绑定摘要都能被现场文件修改者一并重算，不能自证真实执行；validate_reusable_bv_rows 还会用
    # 「冻结 step + 重算候选」重建规范执行行逐字段比对，改过的 item_id/candidate_count 同样被拒
    recomputed = {step["step_id"]: se.recompute_candidates(step) for step in expected_steps}
    # P30-P0-2: 现场结果**单次读取**——解析、复核、复用判定与入事务（_stage）全部由这一份字节派生。
    # 旧实现「读一次校验 final_rows → 再 read_bytes 入事务」，两次读取之间换盘会让 packet 与冻结证据来自不同结果
    existing_raw = bv_results_file.read_bytes() if bv_results_file.exists() else b""
    prior_rows = [json.loads(l) for l in existing_raw.decode("utf-8").splitlines() if l.strip()]
    prior_by_step = se.validate_reusable_bv_rows(prior_rows, expected_steps, recomputed)
    rows_by_step: dict[str, dict] = dict(prior_by_step)
    for step in expected_steps:
        # P28-P0-2: 已执行步骤复用既有行（execute_step 对重复 step_id 硬退出，复用使崩溃重跑可收敛）
        if step["step_id"] not in rows_by_step:
            rows_by_step[step["step_id"]] = se.execute_step(step, bv_results_file)
    # 最终行由已校验行 + 本次执行行在内存成形；复核后冻结的字节即此处成形的字节（无第二次读取）
    final_rows = [rows_by_step[step["step_id"]] for step in expected_steps]
    final_by_step = se.validate_reusable_bv_rows(final_rows, expected_steps, recomputed)
    if len(final_by_step) != len(expected_steps):
        sys.exit("BV_RESULTS_ROW_SET_MISMATCH")
    final_raw = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in final_rows).encode("utf-8")
    verification_results = [final_by_step[step["step_id"]] for step in expected_steps]
    # verification packet 仅含 candidate text，不含 A 结论；publisher 角色 + 独立日志
    # P0-2: packet 必须包含 step_id，供下游 labels/receipt 三元组对账
    bv_packet = [{"step_id": r["step_id"], "item_id": r["item_id"], "canonical_key": k, "document_text": _pub_read(k)} for r in verification_results for k in r["ordered_candidate_keys"]]
    bv_raw = builder.packet_bytes(bv_packet)
    # P0-5: 显式记录哪些 no-positive item 在 B verification 中零候选
    zero_candidate_item_ids = [item_id for item_id in no_positive_items if not any(r["item_id"] == item_id and r["ordered_candidate_keys"] for r in verification_results)]
    bv_receipt = {
        # P28-P0-2: receipt 绑定「即将被冻结的字节」，不再重读 bv_path
        "packet_sha256": hashlib.sha256(bv_raw).hexdigest(),
        "packet_lines": len(bv_packet),
        "candidate_keys_sha256": builder._canonical_sha([r["canonical_key"] for r in bv_packet]),
        "zero_candidate_item_ids": zero_candidate_item_ids,
    }
    _stage(items, "gold_b_verification_packet", bv_raw)
    _stage(items, "B_VERIFICATION_PACKET_RECEIPT", builder.receipt_bytes(bv_receipt))
    # append-only 副作用日志（搜索执行器自行原子追加）：全部追加完成后单次读取入事务集，
    # 事务发布的就是这份已读字节——冻结值与验证值必然一致
    # （P28-中优1: gold_access_log_publisher 不在此冻结——r2/r3 追加后由 Task 12 c-freeze 冻结）
    # P29-P0-3: 无 no-positive item（全部 anchored）时搜索循环不执行、文件不存在 → 空结果显式表示为 b""，
    # 仍纳入事务发布（冻结零字节），消除无条件 read_bytes 触发的 FileNotFoundError
    # P30-P0-2: 入事务的就是上面复核过的 final_raw（单次读取派生），不再二次 read_bytes
    _stage(items, "gold_search_results_bv", final_raw)

    # 4. 单一 journal 事务 B：原子发布 r1 + BV 产物 + 追加 manifest（崩溃 → manifest 无新条目，重跑幂等 resume）
    #    P29-P0-5: 样本已由事务 A 先冻结——本事务崩溃不会回滚样本，重跑 resume 后顺序天然仍是「样本先于 r1」
    gv.freeze_prevalidated(gd / "gold_manifest.json", items)
    print("HN sample + r1 packet + verification packet frozen")


if __name__ == "__main__":
    # P27-P0-3: 直接执行已禁用——生产入口统一走外部 bootstrap：
    # python -c "$BOOTSTRAP" gold_build_packets_py --gold-dir docs/phase9a/gold
    sys.exit("DIRECT_EXECUTION_DISABLED: use bootstrap gold_build_packets_py")
```

**冻结 producer + Commit（P27-P0-3 git 锚前提：先提交后 bootstrap 运行）：**
```python
import sys
from pathlib import Path
sys.path.insert(0, "docs/phase8/marriage-capability")
sys.path.insert(0, "docs/phase9a/retrieval")
import phase9a_manifest as pm
PG = Path("docs/phase9a/gold")
pm.freeze(PG / "gold_manifest.json", {"gold_build_packets_py": (PG / "gold_build_packets.py", "git_canonical_lf")})
print("build-packets producer frozen")
```
```powershell
git add -- docs/phase9a/gold/gold_build_packets.py docs/phase9a/gold/gold_manifest.json
git diff --cached --name-only
git commit -m "feat(phase9a-gold): packet build producer persisted + frozen (git anchor prerequisite)"
```

Run（P26-P0-2/P27-P0-3：单一自包含 invocation，here-string 全文与命令约定段逐字相同）：
```powershell
$BOOTSTRAP = @'
import hashlib,json,subprocess,sys,types
from pathlib import Path
t=subprocess.run(['git','rev-parse','--show-toplevel'],capture_output=True,text=True)
if t.returncode!=0 or not t.stdout.strip():
    raise SystemExit('BOOTSTRAP_REPO_ROOT_UNRESOLVED')
R=Path(t.stdout.strip()).resolve()
argv=sys.argv[1:]
gi=(argv.index('--gold-dir') if '--gold-dir' in argv else None)
gd=(Path(argv[gi+1]) if gi is not None else R/'docs/phase9a/gold')
m=json.loads((gd/'gold_manifest.json').read_bytes())
e=m['entries']['gold_launch_py']
if e['strategy']!='git_canonical_lf':
    raise SystemExit('BOOTSTRAP_LAUNCHER_STRATEGY_UNEXPECTED')
p=Path(e['path'])
p=(p.resolve() if p.is_absolute() else (R/p).resolve())
b=p.read_bytes()
d=hashlib.sha256(b.replace(b'\r\n',b'\n')).hexdigest()
g=subprocess.run(['git','-C',str(R),'show','HEAD:docs/phase9a/gold/gold_launch.py'],capture_output=True)
if g.returncode!=0 or not g.stdout:
    raise SystemExit('BOOTSTRAP_GIT_ANCHOR_UNAVAILABLE')
a=hashlib.sha256(g.stdout.replace(b'\r\n',b'\n')).hexdigest()
if d!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_GIT_DRIFT')
if e['sha256']!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_SHA_MISMATCH')
mod=types.ModuleType('gold_launch')
mod.__file__=str(p)
sys.modules['gold_launch']=mod
exec(compile(b,str(p),'exec'),mod.__dict__)
mod.bootstrap_main(argv)
'@
$out = & .venv/Scripts/python.exe -c $BOOTSTRAP gold_build_packets_py --gold-dir docs/phase9a/gold 2>&1
if ($LASTEXITCODE -ne 0 -or "$out" -notmatch 'HN sample \+ r1 packet \+ verification packet frozen') { throw "bootstrap run failed: $out" }
```
Expected: 无 throw（即 `HN sample + r1 packet + verification packet frozen`）。

- [ ] **Step 1: 写失败测试**

```python
class TestGoldPackets:
    def test_hn_sample_frozen_before_r1(self):
        m = _load_json(PG / "gold_manifest.json")
        assert "gold_hn_qc_sample_list" in m["entries"]
        assert "gold_blind_review_packet_r1" in m["entries"]

    def test_blind_packet_no_type_leak(self):
        packet = [json.loads(l) for l in (PG / "gold_blind_review_packet_r1.jsonl").open(encoding="utf-8") if l.strip()]
        assert packet
        for p in packet:
            assert {"blind_id", "item_id", "canonical_key", "document_text"} <= set(p)
            for forbidden in ("proposal_type", "curator", "reason", "_type"):
                assert forbidden not in p

    def test_verification_packet_receipt(self):
        assert (PG / "gold_b_verification_packet.jsonl").exists()
        assert (PG / "B_VERIFICATION_PACKET_RECEIPT.json").exists()
        receipt = _load_json(PG / "B_VERIFICATION_PACKET_RECEIPT.json")
        assert receipt["packet_sha256"]
        assert receipt["packet_lines"] >= 0

    @staticmethod
    def _mirror_manifest(producer, mirror: Path) -> None:
        """镜像 gd：复制真实 manifest 但剔除 Task 11 产物条目，表示「本 producer 尚未运行」。
        否则真实运行后再跑测试会命中 FREEZE_PREVALIDATED_CONFLICT（既有条目为仓库相对路径）。"""
        m = json.loads((PG / "gold_manifest.json").read_bytes().decode("utf-8"))
        for name in producer._TASK11_ARTIFACTS:
            m["entries"].pop(name, None)
        (mirror / "gold_manifest.json").write_bytes(json.dumps(m, ensure_ascii=False, indent=1).encode("utf-8") + b"\n")

    def test_task11_producer_crash_between_transactions_then_resume(self, tmp_path, monkeypatch):
        # P29-P0-5: 样本（事务 A）先于 r1/BV（事务 B）冻结。在 B 的首个目标发布处注入真实 os.replace 失败
        # → 崩溃点落在两个事务之间：样本已落定、B 未落定；重跑幂等收敛且样本摘要不变。
        import os
        _load_module("gold_launch", "docs/phase9a/gold/gold_launch.py")  # 绑定 sys.modules["gold_launch"]
        producer = _load_module("gold_build_packets", "docs/phase9a/gold/gold_build_packets.py")
        mirror = tmp_path / "gold"
        mirror.mkdir()
        # 工具条目复用真实 manifest（路径指向已提交字节，git 锚成立）；动态输入指向真实 PG（只读）
        self._mirror_manifest(producer, mirror)
        real_replace = os.replace
        state = {"fired": False}

        def flaky_replace(src, dst):
            if not state["fired"] and Path(dst).name == "gold_blind_review_packet_r1.jsonl":
                state["fired"] = True
                raise OSError("simulated crash during transaction B publish")
            return real_replace(src, dst)

        monkeypatch.setattr(os, "replace", flaky_replace)
        with pytest.raises(OSError):
            producer._main_impl(mirror, [])
        monkeypatch.undo()
        assert state["fired"]  # 崩溃确实发生在事务 B 的目标发布阶段（而非构造阶段）
        m = _load_json(mirror / "gold_manifest.json")
        # 事务 A 已完整落定：样本先于 r1 冻结
        assert "gold_hn_qc_sample_list" in m["entries"]
        sample_sha_at_crash = m["entries"]["gold_hn_qc_sample_list"]["sha256"]
        # 事务 B 未落定：r1/BV 全部产物不在 manifest，journal 留存 → 中断点确实落在两事务之间
        for name in ("gold_blind_review_packet_r1", "gold_blind_packet_types_r1", "BLIND_PACKET_RECEIPT_r1",
                     "gold_b_verification_packet", "B_VERIFICATION_PACKET_RECEIPT", "gold_search_results_bv"):
            assert name not in m["entries"], name
        assert (mirror / "freeze_journal.tmp" / "journal.json").exists()
        # 重跑 → 先幂等 resume 事务 B，再判完整性收敛 → 全部条目落定、journal 清除、样本摘要不被改写
        producer._main_impl(mirror, [])
        m2 = _load_json(mirror / "gold_manifest.json")
        for name in ("gold_hn_qc_sample_list", "gold_blind_review_packet_r1", "gold_blind_packet_types_r1",
                     "BLIND_PACKET_RECEIPT_r1", "gold_b_verification_packet", "B_VERIFICATION_PACKET_RECEIPT",
                     "gold_search_results_bv"):
            assert name in m2["entries"], name
        assert m2["entries"]["gold_hn_qc_sample_list"]["sha256"] == sample_sha_at_crash
        # P28-中优1: publisher 访问日志不在本事务冻结集（r2/r3 仍会追加，由 Task 12 c-freeze 冻结）
        assert "gold_access_log_publisher" not in m2["entries"]
        assert not (mirror / "freeze_journal.tmp").exists()
        # receipt 绑定字节 == 发布字节 == 磁盘字节（验证的字节 == 冻结的字节）
        pkt = mirror / "gold_blind_review_packet_r1.jsonl"
        assert _load_json(mirror / "BLIND_PACKET_RECEIPT_r1.json")["packet_sha256"] == hashlib.sha256(pkt.read_bytes()).hexdigest()
        # 幂等再跑：全部已冻结且字节一致 → 不重复执行/追加（manifest 不变）
        producer._main_impl(mirror, [])
        assert _load_json(mirror / "gold_manifest.json") == m2

    def test_task11_empty_bv_results_frozen_as_empty_bytes(self, tmp_path, monkeypatch):
        # P29-P0-3: 全部 item 均 anchored（无 no-positive item）→ BV 搜索循环不执行、gold_search_results_bv.jsonl
        # 不产生。空结果必须显式表示为 b"" 并纳入事务冻结，而不是无条件 read_bytes 抛 FileNotFoundError。
        _load_module("gold_launch", "docs/phase9a/gold/gold_launch.py")
        producer = _load_module("gold_build_packets", "docs/phase9a/gold/gold_build_packets.py")
        real_read_validated = producer._read_validated

        def fake_read_validated(gd, logicals):
            out = real_read_validated(gd, logicals)
            if "gold_proposals_snapshot" in out:
                # 保留真实键位（r1 构造仍需真实语料键），仅把全部状态改写为 anchored → BV 空集
                snap = json.loads(out["gold_proposals_snapshot"].decode("utf-8"))
                for item in snap["items"].values():
                    item["status"] = "anchored"
                out["gold_proposals_snapshot"] = json.dumps(snap, ensure_ascii=False).encode("utf-8")
            return out

        monkeypatch.setattr(producer, "_read_validated", fake_read_validated)
        mirror = tmp_path / "gold"
        mirror.mkdir()
        self._mirror_manifest(producer, mirror)
        producer._main_impl(mirror, [])
        m = _load_json(mirror / "gold_manifest.json")
        assert "gold_search_results_bv" in m["entries"]
        bv = mirror / "gold_search_results_bv.jsonl"
        assert bv.exists() and bv.read_bytes() == b""
        assert m["entries"]["gold_search_results_bv"]["sha256"] == hashlib.sha256(b"").hexdigest()

    def test_task11_bv_results_single_read_then_frozen(self, tmp_path, monkeypatch):
        # P30-P0-2: 冻结的搜索结果必须与构造 BV packet 的行来自**同一份**已校验字节。旧实现在「读一次
        # 校验 final_rows + 构造 packet」之后仍会 read_bytes 入事务——该次读取若已被换盘，packet 与冻结证据
        # 将来自不同结果。这里让「结果文件首次写入之后的任何读取」返回被替换字节：替换物绝不能进入 manifest。
        import os
        _load_module("gold_launch", "docs/phase9a/gold/gold_launch.py")
        producer = _load_module("gold_build_packets", "docs/phase9a/gold/gold_build_packets.py")
        mirror = tmp_path / "gold"
        mirror.mkdir()
        self._mirror_manifest(producer, mirror)
        bv_path = mirror / "gold_search_results_bv.jsonl"
        tampered = (json.dumps({"step_id": "swapped", "item_id": "swapped", "ordered_candidate_keys": ["kb:SWAP:1"],
                                "candidate_keys_sha256": "0" * 64, "candidate_count": 1,
                                "step_binding_sha256": "0" * 64}, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
        state = {"written": False}
        real_read_bytes, real_replace = Path.read_bytes, os.replace

        def marking_replace(src, dst):
            if Path(dst) == bv_path:
                state["written"] = True
            return real_replace(src, dst)

        def swapping_read_bytes(self):
            if Path(self) == bv_path and state["written"]:
                return tampered
            return real_read_bytes(self)

        monkeypatch.setattr(os, "replace", marking_replace)
        monkeypatch.setattr(Path, "read_bytes", swapping_read_bytes)
        producer._main_impl(mirror, [])
        monkeypatch.undo()
        frozen = bv_path.read_bytes()
        assert frozen and tampered != frozen          # 换盘字节未落盘
        assert b"SWAP" not in frozen
        m = _load_json(mirror / "gold_manifest.json")
        assert m["entries"]["gold_search_results_bv"]["sha256"] == producer._strategy_digest(frozen, "jsonl_canonical")
        assert m["entries"]["gold_search_results_bv"]["sha256"] != producer._strategy_digest(tampered, "jsonl_canonical")
        # 同源性：冻结 BV packet 的候选必须全部出现在冻结结果文件对应 step 的候选集中
        # （packet 由被校验行构造；结果文件被冻结的字节即同一批行——换盘字节两者都对不上）
        res_by_step = {json.loads(l)["step_id"]: json.loads(l)["ordered_candidate_keys"]
                       for l in frozen.decode("utf-8").splitlines() if l.strip()}
        assert res_by_step
        for l in (mirror / "gold_b_verification_packet.jsonl").read_text(encoding="utf-8").splitlines():
            if l.strip():
                prow = json.loads(l)
                assert prow["canonical_key"] in res_by_step[prow["step_id"]]
        assert all(v != ["kb:SWAP:1"] for v in res_by_step.values())

    def test_producer_rejects_forged_bv_result_rows(self, tmp_path, monkeypatch):
        # P29-P0-4/P30-P0-3: 崩溃重跑不得把未验证的现场搜索结果冻成正式证据。植入「相同 step_id、候选被伪造」
        # 的残留（含候选与其行内摘要**同步篡改**、绑定摘要重算正确的版本），必须被拒且不得进入 manifest/正式产物。
        _load_module("gold_launch", "docs/phase9a/gold/gold_launch.py")
        producer = _load_module("gold_build_packets", "docs/phase9a/gold/gold_build_packets.py")
        se = _load_module("gold_search_exec", "docs/phase9a/gold/gold_search_exec.py")
        base = json.loads((PG / "gold_proposals_snapshot.json").read_bytes().decode("utf-8"))
        plans = json.loads((PG / "gold_b_verification_plans.json").read_bytes().decode("utf-8"))["plans"]
        target_item = sorted(base["items"])[0]
        step = next(p for p in plans if p["item_id"] == target_item)["steps"][0]
        forged_keys = ["kb:FORGED:1"]
        # 同 step_id、行内摘要自洽，但绑定摘要由被篡改的参数派生 → 与冻结计划步骤不符
        forged = {
            "step_id": step["step_id"],
            "item_id": step["item_id"],
            "ordered_candidate_keys": forged_keys,
            "candidate_keys_sha256": se._canonical_sha(forged_keys),
            "candidate_count": 1,
            "step_binding_sha256": se.step_binding({**step, "args": {"query": "HACKED"}}),
        }
        assert forged["step_binding_sha256"] != se.step_binding(step)
        # P30-P0-3: 全自洽伪造行（绑定摘要按真实 step 重算、行内摘要按伪造候选重算）——摘要层面无破绽，
        # 只能靠与冻结检索器 + 冻结语料的重算证据区分。此处用真实 step 的重算结果作为证据。
        recomputed = {step["step_id"]: se.recompute_candidates(step)}
        sync_tampered = dict(forged, step_binding_sha256=se.step_binding(step))
        assert sync_tampered["candidate_keys_sha256"] == se._canonical_sha(sync_tampered["ordered_candidate_keys"])
        with pytest.raises(SystemExit, match="BV_RESULTS_CANDIDATE_MISMATCH"):
            se.validate_reusable_bv_rows([sync_tampered], [step], recomputed)
        # 纯函数门：残留各自被独立拒绝（recomputed 为冻结检索器 + 冻结语料的重算证据）
        with pytest.raises(SystemExit, match="BV_RESULTS_BINDING_DRIFT"):
            se.validate_reusable_bv_rows([forged], [step], recomputed)
        with pytest.raises(SystemExit, match="BV_RESULTS_DUPLICATE_STEP"):
            se.validate_reusable_bv_rows([forged, dict(forged)], [step], recomputed)
        with pytest.raises(SystemExit, match="BV_RESULTS_UNEXPECTED_STEP"):
            se.validate_reusable_bv_rows([forged], [], recomputed)
        with pytest.raises(SystemExit, match="BV_RESULTS_ROW_INTEGRITY_BROKEN"):
            se.validate_reusable_bv_rows([dict(forged, candidate_keys_sha256="f" * 64)], [step], recomputed)
        # 端到端：producer 命中该残留 → fail-closed，r1/BV 产物一律不发布（残留不得入档）
        real_read_validated = producer._read_validated

        def fake_read_validated(gd, logicals):
            out = real_read_validated(gd, logicals)
            if "gold_proposals_snapshot" in out:
                snap = json.loads(out["gold_proposals_snapshot"].decode("utf-8"))
                for item in snap["items"].values():
                    item["status"] = "anchored"
                snap["items"][target_item]["status"] = "no_relevant_document_found_under_frozen_plan"
                out["gold_proposals_snapshot"] = json.dumps(snap, ensure_ascii=False).encode("utf-8")
            return out

        monkeypatch.setattr(producer, "_read_validated", fake_read_validated)
        mirror = tmp_path / "gold"
        mirror.mkdir()
        self._mirror_manifest(producer, mirror)
        (mirror / "gold_search_results_bv.jsonl").write_bytes(
            (json.dumps(forged, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
        with pytest.raises(SystemExit, match="BV_RESULTS_BINDING_DRIFT"):
            producer._main_impl(mirror, [])
        m = _load_json(mirror / "gold_manifest.json")
        assert "gold_search_results_bv" not in m["entries"]
        assert "gold_b_verification_packet" not in m["entries"]
        assert not (mirror / "gold_b_verification_packet.jsonl").exists()
        assert not (mirror / "gold_blind_review_packet_r1.jsonl").exists()
        # P31-P0-1: 候选与全部摘要都与重算一致，仅改 item_id / 仅改 candidate_count 的残留——旧实现
        # 直接放行（前者把正确条文绑到错误知识项），现在必须在 packet 发布与事务冻结之前被拒
        keys = recomputed[step["step_id"]]
        for field, value, code in (("item_id", "WRONG_ITEM", "BV_RESULTS_ITEM_MISMATCH"),
                                   ("candidate_count", 999, "BV_RESULTS_CANDIDATE_COUNT_MISMATCH")):
            tampered = se.canonical_exec_row(step, keys)
            tampered[field] = value
            m2 = tmp_path / f"gold_{field}"
            m2.mkdir()
            self._mirror_manifest(producer, m2)
            (m2 / "gold_search_results_bv.jsonl").write_bytes(
                (json.dumps(tampered, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8"))
            with pytest.raises(SystemExit, match=code):
                producer._main_impl(m2, [])
            mm = _load_json(m2 / "gold_manifest.json")
            assert "gold_search_results_bv" not in mm["entries"]
            assert "gold_b_verification_packet" not in mm["entries"]
            assert not (m2 / "gold_b_verification_packet.jsonl").exists()
            assert not (m2 / "gold_blind_review_packet_r1.jsonl").exists()
```

- [ ] **Step 2: 运行确认失败 → 执行脚本 → 测试转绿 → Commit**

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldPackets -q`
Expected: FAIL → PASS after script。
```powershell
git add -- docs/phase9a/gold/gold_manifest.json docs/phase9a/gold/gold_hn_qc_sample_list.json docs/phase9a/gold/gold_blind_review_packet_r1.jsonl docs/phase9a/gold/gold_blind_packet_types_r1.json docs/phase9a/gold/BLIND_PACKET_RECEIPT_r1.json docs/phase9a/gold/gold_b_verification_packet.jsonl docs/phase9a/gold/B_VERIFICATION_PACKET_RECEIPT.json docs/phase9a/gold/gold_search_results_bv.jsonl tests/test_phase9a_gold.py
git diff --cached --name-only
git commit -m "feat(phase9a-gold): HN sample + r1 packet + B verification packet frozen"
```

---

## Task 12: B/C 盲审 + 解盲 + r2/r3 五件套冻结

**Files:**
- Create: `docs/phase9a/gold/gold_blind_round.py`（P27-P0-3：盲审轮次编排 producer，经 bootstrap → launcher 执行；取代 Task 12 全部 inline 编排）
- Create: `docs/phase9a/gold/b_workspace_publisher.py`
- Create: `docs/phase9a/gold/gold_b_label_template.jsonl`
- Create: `docs/phase9a/gold/gold_b_labels_rN.jsonl`
- Create: `docs/phase9a/gold/B_LABEL_RECEIPT_rN.json`
- Create: `docs/phase9a/gold/gold_blind_unblind_map_rN.json`
- Create: `docs/phase9a/gold/gold_b_verification_labels.jsonl`
- Create: `docs/phase9a/gold/gold_c_adjudication.jsonl`（C 裁决记录）
- Modify: `docs/phase9a/gold/gold_access_log_publisher.jsonl`（r1/BV 见 Task 11，r2/r3 见 build-round 追加；**P28-中优1：c-freeze 在全部轮次读取完成后单次读取并冻结**）
- Modify: `docs/phase9a/gold/gold_manifest.json`
- Test: `tests/test_phase9a_gold.py`

**B label 模板（每行）：**
```json
{"blind_id": "blind_r1_001", "item_id": "...", "canonical_key": "...", "label": "relevant", "note": "必填", "packet_sha256": "..."}
```

**B label receipt schema（P29-P0-1：`types_sha256` 来自已验证 packet receipt，构成解盲类型校验的绑定源）：**
```json
{"round": 1, "label_sha256": "...", "packet_sha256": "...", "types_sha256": "...", "label_lines": 120, "packet_lines": 120, "blind_id_set_sha256": "..."}
```

**B verification label schema（每行）：**
```json
{"step_id": "0002k4_bv1", "item_id": "...", "canonical_key": "...", "verification_label": "relevant", "note": "...", "evidence_quote": "..."}
```

**C adjudication schema（每行）：**
```json
{"item_id": "...", "canonical_key": "...", "c_label": "relevant", "rationale": "...", "adjudicated_at": "..."}
```

**生产入口（P27-P0-3：本 Task 全部编排经持久化 producer `gold_blind_round.py` → 外部 bootstrap → launcher 执行；producer 内部经 `_anchor_and_load`（allowlist + git HEAD 锚）加载 `b_workspace_publisher`/`builder`/`mapper`/`gv`/`ra`，r2/r3 derive 输入经 `_read_validated` 单次核验，全部产物经 `gv.freeze_prevalidated` 单事务原子发布（被验证字节 == 被冻结字节 == 落盘字节）；`b_workspace_publisher.py` 各函数为被调用库）：**
- `gold_blind_round.py <publish|finalize|build-round|bv-publish|bv-finalize|c-freeze> [--round N]`：盲审轮次编排唯一生产入口（直接执行已禁用 DIRECT_EXECUTION_DISABLED）
- `b_workspace_publisher.publish_to_b_workspace(...)`：盲审 round 发布器；校验 `BLIND_PACKET_RECEIPT_rN` SHA 后复制 packet + label 模板 + `gold_item_definitions.json` + instructions 到 B workspace
- `b_workspace_publisher.verify_and_publish_b_label_receipt(...)`：盲审 B labels 返回后按序执行：workspace 精确集合校验 → schema/coverage 校验 → canonical JSONL 原子发布 PG labels → 基于 PG labels 构造 receipt → receipt 最后原子发布；任何失败 PG labels/receipt 均不落盘。**P29-P0-1/P0-2：labels/packet/packet receipt/类型 sidecar 各恰好读取一次，校验（`build_label_receipt_from_bytes`）与 receipt 派生消费同一份字节（label receipt 绑定 packet receipt 的 `types_sha256`）→ 返回 `{"labels","packet","types","receipt"}` 字节映射，调用方据此单事务冻结 + 解盲（不再事后重读 labels/receipt/types）**
- `b_workspace_publisher.publish_to_bv_workspace(...)`：B verification 发布器；复制 `gold_b_verification_packet.jsonl` + label 模板 + `gold_item_definitions.json` + instructions + `B_VERIFICATION_PACKET_RECEIPT.json` 到独立 B verification workspace
- `b_workspace_publisher.verify_and_publish_bv_label_receipt(...)`：**P28-P0-4：单次读取 workspace labels（验证与发布消费同一份字节）→ 共用 `validate_bv_labels` 完整校验（四态 + 覆盖 + packet SHA 绑定）+ workspace 无额外文件 → 计算 canonical JSONL 载荷 → 原子发布 PG labels（受控恢复：字节一致才幂等，否则 `BV_LABELS_BYTE_DRIFT` fail-closed）→ 返回已发布字节，调用方据此冻结**
- `gold_unblind_mapper.py --round N --packet ... --labels ... --receipt ... --types ... --output ...`
- `builder.check_r2_trigger(r1_unblind_map)` / `builder.check_r3_trigger(r2_unblind_map, replacements)`

B workspace 允许文件集合：`{packet}.jsonl`、`gold_b_labels_rN.jsonl`、`gold_b_label_template.jsonl`、`gold_item_definitions.json`、`instructions.md`。B verification workspace 额外包含 `B_VERIFICATION_PACKET_RECEIPT.json`。禁止复制 sidecar、A attestation、unblind map 等任何可能泄露类型或来源的文件。

```python
"""Phase 9A-Gold：B workspace 发布器（B 隔离 + label receipt 原子校验链）。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent.parent
PG = REPO / "docs" / "phase9a" / "gold"

B_WORKSPACE_ALLOWED_FILES = {"{packet}.jsonl", "gold_b_labels_rN.jsonl", "gold_b_label_template.jsonl", "gold_item_definitions.json", "instructions.md"}

# P14-M-1: crash hook（仅测试注入；生产恒为 None）：在 PG labels 已 replace、receipt 未发布的窗口回调
_after_labels_published_hook = None


def _trusted_one(logical: str, entry: dict, repo_root: Path, err: str):
    """P19-P0-1: 单模块可信加载（TOCTOU 闭合）：唯一一次 read_bytes → 按条目策略独立核验
    （raw_bytes / git_canonical_lf 归一化）→ compile(validated_bytes) + exec 注入新模块命名空间，
    绝不让 loader 二次打开源文件；执行失败安全恢复原 sys.modules 条目。"""
    import types
    raw = entry["path"]
    path = Path(raw)
    path = path.resolve() if path.is_absolute() else (repo_root / path).resolve()
    if not path.exists():
        sys.exit(f"{err}: {logical} (file missing)")
    validated_bytes = path.read_bytes()
    strategy = entry.get("strategy")
    if strategy == "raw_bytes":
        digest = hashlib.sha256(validated_bytes).hexdigest()
    elif strategy == "git_canonical_lf":
        digest = hashlib.sha256(validated_bytes.replace(b"\r\n", b"\n")).hexdigest()
    else:
        sys.exit(f"{err}: {logical} (unsupported strategy for trusted load: {strategy})")
    if digest != entry["sha256"]:
        sys.exit(f"{err}: {logical} (independent SHA mismatch)")
    mod_name = path.stem
    saved = sys.modules.get(mod_name)
    mod = types.ModuleType(mod_name)
    mod.__file__ = str(path)
    sys.modules[mod_name] = mod
    try:
        exec(compile(validated_bytes, str(path), "exec"), mod.__dict__)
    except BaseException:
        if saved is not None:
            sys.modules[mod_name] = saved
        else:
            sys.modules.pop(mod_name, None)
        raise
    return mod


def _trusted_chain(entries: dict, repo_root: Path, err: str):
    """P18-P0-1/P19-M-1: 两级信任链事务加载（p8_freeze → phase9a_manifest）：
    任一级失败恢复两级 sys.modules 原缓存后重抛/退出；helper 执行时 import p8_freeze 命中已核验模块。"""
    dep_entry = entries.get("p8_freeze_py")
    if dep_entry is None or dep_entry.get("strategy") != "raw_bytes":
        sys.exit(f"{err}: p8_freeze_py (entry missing or strategy not raw_bytes)")
    dep_saved = sys.modules.get("p8_freeze")

    def _restore_dep() -> None:
        if dep_saved is not None:
            sys.modules["p8_freeze"] = dep_saved
        else:
            sys.modules.pop("p8_freeze", None)

    _trusted_one("p8_freeze_py", dep_entry, repo_root, err)
    helper_entry = entries.get("phase9a_manifest_py")
    if helper_entry is None or helper_entry.get("strategy") != "raw_bytes":
        _restore_dep()
        sys.exit(f"{err}: phase9a_manifest_py (entry missing or strategy not raw_bytes)")
    try:
        return _trusted_one("phase9a_manifest_py", helper_entry, repo_root, err)
    except BaseException:
        _restore_dep()
        raise


def _trusted_business(logical: str):
    """P20-P0-2: 业务模块可信加载——从冻结 manifest 取条目，_trusted_one 返回已验证字节的模块对象；
    调用方只使用返回对象，绝不再普通 import。"""
    manifest = json.loads((PG / "gold_manifest.json").read_text(encoding="utf-8"))
    entry = manifest.get("entries", {}).get(logical)
    if entry is None:
        sys.exit(f"TRUST_CHAIN_NOT_FROZEN: {logical} (entry missing)")
    return _trusted_one(logical, entry, REPO, "TRUST_CHAIN_NOT_FROZEN")


def _freeze_gate() -> None:
    """P16-P0-2/P19-P0-1/P20-P0-2: freeze-before-use 门。信任链（p8_freeze → helper）独立核验已冻结字节并
    事务加载（TOCTOU 闭合，见 _trusted_one/_trusted_chain）；helper 通过后才用它校验 publisher/builder 条目。
    stage 必须已达 code_frozen（code_frozen 或 sealed；sealed 下仅幂等恢复且 SHA 仍需一致）。先于 builder 可信加载执行。"""
    manifest = json.loads((PG / "gold_manifest.json").read_text(encoding="utf-8"))
    if manifest.get("stage") not in {"code_frozen", "sealed"}:
        sys.exit(f"B_PUBLISHER_STAGE_NOT_CODE_FROZEN: {manifest.get('stage')}")
    # P18-P0-1/P19-P0-1: 信任链（p8_freeze → phase9a_manifest）独立核验已冻结字节并事务加载（TOCTOU 闭合）
    pm = _trusted_chain(manifest.get("entries", {}), REPO, "B_PUBLISHER_INPUT_NOT_FROZEN")
    for name in ("b_workspace_publisher_py", "gold_blind_packet_builder_py"):
        try:
            pm.verify_frozen(PG / "gold_manifest.json", [name], required_stage=None)
        except SystemExit as exc:
            sys.exit(f"B_PUBLISHER_INPUT_NOT_FROZEN: {name} ({exc})")


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _json_bytes(payload: dict) -> bytes:
    """P29-P0-2: canonical JSON 字节（indent=1 + sort_keys + 尾换行）——内存派生字节与落盘字节同口径，
    供调用方直接冻结「即将写入的同一份字节」，不再事后重读磁盘。"""
    return (json.dumps(payload, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode("utf-8")


def _atomic_write_json(path: Path, payload: dict) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(_json_bytes(payload))
    json.loads(tmp.read_text(encoding="utf-8"))
    os.replace(tmp, path)


def _atomic_write_text(path: Path, payload: str) -> None:
    """P12-P0-1: canonical JSONL 原子写（逐行文本，非 JSON 数组，保证 jsonl_canonical SHA 口径与逐行可读）。"""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(payload, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def _allowed_files(packet_name: str, labels_template_name: str, labels_name: str | None = None,
                   item_defs_name: str | None = None, receipt_name: str | None = None) -> set[str]:
    allowed = {packet_name, labels_template_name, "instructions.md"}
    if item_defs_name:
        allowed.add(item_defs_name)
    if receipt_name:
        allowed.add(receipt_name)
    if labels_name:
        allowed.add(labels_name)
    return allowed


def _publish_b_workspace_common(packet_receipt_path: Path, packet_path: Path, labels_template_path: Path,
                                  item_defs_path: Path, workspace: Path, receipt_path: Path | None = None) -> None:
    """P0-5: common B workspace isolation: verify receipt, empty workspace, copy allowed files, check exact set."""
    receipt = json.loads(packet_receipt_path.read_text(encoding="utf-8"))
    if receipt.get("packet_sha256") != _sha256_file(packet_path):
        sys.exit("B_WORKSPACE_PACKET_RECEIPT_MISMATCH")
    if not labels_template_path.exists():
        sys.exit("B_WORKSPACE_LABEL_TEMPLATE_MISSING")
    if not item_defs_path.exists():
        sys.exit("B_WORKSPACE_ITEM_DEFINITIONS_MISSING")
    if workspace.exists() and any(workspace.iterdir()):
        sys.exit("B_WORKSPACE_NOT_EMPTY")
    workspace.mkdir(parents=True, exist_ok=True)
    (workspace / packet_path.name).write_bytes(packet_path.read_bytes())
    (workspace / labels_template_path.name).write_bytes(labels_template_path.read_bytes())
    (workspace / item_defs_path.name).write_bytes(item_defs_path.read_bytes())
    (workspace / "instructions.md").write_text(
        "B curator: label each row with relevant/partially_relevant/irrelevant/uncertain and a note. "
        "gold_item_definitions.json provides item context but must not be modified or removed.\n",
        encoding="utf-8")
    if receipt_path is not None:
        (workspace / receipt_path.name).write_bytes(receipt_path.read_bytes())
    actual = {p.name for p in workspace.iterdir()}
    expected = _allowed_files(packet_path.name, labels_template_path.name, item_defs_name=item_defs_path.name,
                              receipt_name=receipt_path.name if receipt_path else None)
    if actual != expected:
        sys.exit(f"B_WORKSPACE_EXTRA_FILES: {sorted(actual - expected)}")


def publish_to_b_workspace(packet_receipt_path: Path, packet_path: Path, labels_template_path: Path,
                             item_defs_path: Path, b_workspace: Path) -> Path:
    """P0-5: blind round publisher: packet + label template + item definitions + instructions -> B workspace."""
    _freeze_gate()
    _publish_b_workspace_common(packet_receipt_path, packet_path, labels_template_path, item_defs_path, b_workspace)
    return b_workspace


def publish_to_bv_workspace(bv_packet_receipt_path: Path, bv_packet_path: Path, labels_template_path: Path,
                            item_defs_path: Path, bv_workspace: Path) -> Path:
    """P0-5: B verification publisher: verification packet + label template + item definitions + instructions + receipt -> B verification workspace."""
    _freeze_gate()
    _publish_b_workspace_common(bv_packet_receipt_path, bv_packet_path, labels_template_path, item_defs_path,
                                bv_workspace, receipt_path=bv_packet_receipt_path)
    return bv_workspace


def verify_and_publish_b_label_receipt(labels_path: Path, labels_template_path: Path, packet_path: Path,
                                       packet_receipt_path: Path, round_num: int,
                                       receipt_path: Path, b_workspace: Path | None = None,
                                       pg_labels_path: Path | None = None,
                                       types_path: Path | None = None) -> dict[str, bytes | None]:
    """P13-P0-5 受控恢复契约（诚实 receipt-last 语义，禁止静默覆盖人工数据）：
    a) receipt 已存在：验证其与 PG labels + 本次输入绑定一致后幂等返回，禁止覆盖；
    b) PG labels 已存在但无 receipt（crash 窗口）：仅当 canonical 字节与本次输入完全一致时补发 receipt；
    c) 字节不一致：fail-closed。正常路径：workspace 校验 → schema/coverage 校验 → canonical JSONL 原子发布 PG labels
    → 基于 PG labels 构造 receipt → receipt 最后原子发布。

    P29-P0-1/P0-2: labels / packet / packet receipt /（可选）类型 sidecar 各恰好读取一次；
    校验（`builder.build_label_receipt_from_bytes`）、receipt 派生与解盲全部消费这几份字节；
    label receipt 绑定已验证 packet receipt 的 `types_sha256`（缺失则 `LABEL_RECEIPT_TYPES_UNBOUND`）。
    P30-P0-1: labels 读取后**先**规范化为 canonical JSONL 字节，receipt 绑定、发布与返回的都是这份
    字节——旧实现 receipt 绑定人工文件原始字节而解盲消费 canonical 字节，合法标签只要键序/空白不同即
    `LABEL_SHA_MISMATCH`。返回本次校验/发布/冻结所用的字节映射 `{"labels", "packet", "types", "receipt"}`——
    调用方据此单事务冻结 + 解盲，不再事后重读任何输入。"""
    # P14-P0-4/P20-P0-2: freeze-before-use 门后可信加载 builder——执行的 builder 就是门校验的已核验字节
    _freeze_gate()
    builder = _trusted_business("gold_blind_packet_builder_py")
    # 1) workspace 精确集合校验（先于任何发布动作；盲审 round workspace 不含 receipt）
    if b_workspace is not None:
        actual = {p.name for p in b_workspace.iterdir()}
        expected = _allowed_files(packet_path.name, labels_template_path.name, labels_name=labels_path.name,
                                  item_defs_name="gold_item_definitions.json")
        if actual != expected:
            sys.exit(f"B_WORKSPACE_EXTRA_FILES_ON_RETURN: {sorted(actual - expected)}")
    # 2) 单次读取：packet receipt / labels / packet /（可选）类型 sidecar
    packet_receipt = json.loads(packet_receipt_path.read_bytes().decode("utf-8"))
    labels_raw = labels_path.read_bytes()
    packet_raw = packet_path.read_bytes()
    types_raw = types_path.read_bytes() if types_path is not None else None
    if types_raw is not None and hashlib.sha256(types_raw).hexdigest() != packet_receipt.get("types_sha256"):
        sys.exit(f"LABEL_RECEIPT_TYPES_MISMATCH: r{round_num}")
    # 3) P30-P0-1: 读取后立即形成 canonical JSONL 字节（逐行 sort_keys）——schema 校验、receipt 派生、
    #    发布、返回与解盲全部消费这份 canonical 字节。人工文件的键序/空白不得造成
    #    「receipt 绑定的字节 != 解盲消费的字节」（旧实现 receipt 绑定 labels_raw、返回 payload_raw → LABEL_SHA_MISMATCH）
    rows = [json.loads(l) for l in labels_raw.decode("utf-8").splitlines() if l.strip()]
    labels_canonical = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in rows).encode("utf-8")
    # 4) schema/coverage 校验 + receipt 派生（同一份 canonical 字节；P29-P0-1 类型摘要绑定在此闭合）
    label_receipt = builder.build_label_receipt_from_bytes(labels_canonical, packet_raw, packet_receipt, round_num)
    target = pg_labels_path if pg_labels_path is not None else labels_path
    # P13-P0-5 a) receipt 已存在 → 幂等返回，禁止覆盖
    if receipt_path.exists():
        if not target.exists():
            sys.exit("B_LABEL_RECOVERY_INCONSISTENT: receipt exists but PG labels missing")
        if target.read_bytes() != labels_canonical:
            sys.exit(f"B_LABELS_BYTE_DRIFT: {target}")
        existing = json.loads(receipt_path.read_bytes().decode("utf-8"))
        if existing != label_receipt:
            sys.exit("B_LABEL_RECEIPT_CONFLICT: existing receipt differs from recomputed binding")
    else:
        # P13-P0-5 b/c) PG labels 已存在但无 receipt（crash 窗口）：字节一致才补发，否则 fail-closed
        if target.exists():
            if target.read_bytes() != labels_canonical:
                sys.exit(f"B_LABELS_BYTE_DRIFT: {target}")
        else:
            _atomic_write_text(target, labels_canonical.decode("utf-8"))
            # P14-M-1: crash 窗口回调（仅测试注入）：此刻 labels 已 replace、receipt 未发布
            if _after_labels_published_hook is not None:
                _after_labels_published_hook(target, receipt_path)
        # 5) receipt 最后原子发布（receipt 存在 ⇔ 发布链全部成功或已受控恢复）
        _atomic_write_json(receipt_path, label_receipt)
    return {"labels": labels_canonical, "packet": packet_raw, "types": types_raw, "receipt": _json_bytes(label_receipt)}


def verify_and_publish_bv_label_receipt(bv_labels_path: Path, bv_packet_path: Path, bv_packet_receipt_path: Path,
                                        bv_workspace: Path | None = None,
                                        pg_labels_path: Path | None = None) -> bytes:
    """P12-P0-4/P14-P0-4/P20-P0-2: B verification labels 返回后：freeze 门 → 可信加载 builder → packet SHA 绑定
    → 共用 validate_bv_labels 完整 validator → workspace 精确集合校验 → canonical JSONL 原子发布 PG labels。

    P28-P0-4: 单次读取 workspace labels（验证与发布消费同一份字节，不再校验后重读）；
    受控恢复：PG labels 已存在时仅当字节完全一致才幂等通过，否则 fail-closed。
    返回已发布的 canonical 字节——调用方据此冻结（被验证字节 == 被冻结字节 == 落盘字节）。"""
    _freeze_gate()
    builder = _trusted_business("gold_blind_packet_builder_py")
    bv_receipt = json.loads(bv_packet_receipt_path.read_bytes().decode("utf-8"))
    # P28-P0-4: labels/packet 各单次读取，后续校验只消费这份字节
    labels_raw = bv_labels_path.read_bytes()
    labels = [json.loads(l) for l in labels_raw.decode("utf-8").splitlines() if l.strip()]
    packet_raw = bv_packet_path.read_bytes()
    packets = [json.loads(l) for l in packet_raw.decode("utf-8").splitlines() if l.strip()]
    if hashlib.sha256(packet_raw).hexdigest() != bv_receipt["packet_sha256"]:
        sys.exit("BV_LABEL_RECEIPT_PACKET_MISMATCH")
    # P12-P0-2: publisher/READY/BLOCKED 共用同一个 BV 完整性 validator（重复三元组/覆盖相等/四态/note/quote 子串）
    builder.validate_bv_labels(packets, labels)
    if bv_workspace is not None:
        actual = {p.name for p in bv_workspace.iterdir()}
        expected = _allowed_files(bv_packet_path.name, "gold_b_label_template.jsonl", labels_name=bv_labels_path.name,
                                  item_defs_name="gold_item_definitions.json",
                                  receipt_name=bv_packet_receipt_path.name)
        if actual != expected:
            sys.exit(f"B_WORKSPACE_EXTRA_FILES_ON_RETURN: {sorted(actual - expected)}")
    # P28-P0-4: canonical JSONL 载荷（逐行 sort_keys）→ 原子发布 PG labels（受控恢复：字节一致才幂等）
    payload = "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in labels)
    target = pg_labels_path if pg_labels_path is not None else bv_labels_path
    if target.exists():
        if target.read_bytes() != payload.encode("utf-8"):
            sys.exit(f"BV_LABELS_BYTE_DRIFT: {target}")
    else:
        _atomic_write_text(target, payload)
    return payload.encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    blind = sub.add_parser("publish-blind")
    blind.add_argument("--packet-receipt", type=Path, required=True)
    blind.add_argument("--packet", type=Path, required=True)
    blind.add_argument("--labels-template", type=Path, required=True)
    blind.add_argument("--item-defs", type=Path, required=True)
    blind.add_argument("--b-workspace", type=Path, required=True)
    bv = sub.add_parser("publish-bv")
    bv.add_argument("--packet-receipt", type=Path, required=True)
    bv.add_argument("--packet", type=Path, required=True)
    bv.add_argument("--labels-template", type=Path, required=True)
    bv.add_argument("--item-defs", type=Path, required=True)
    bv.add_argument("--b-workspace", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "publish-blind":
        publish_to_b_workspace(args.packet_receipt, args.packet, args.labels_template, args.item_defs, args.b_workspace)
    else:
        publish_to_bv_workspace(args.packet_receipt, args.packet, args.labels_template, args.item_defs, args.b_workspace)
```

**r2/r3 五件套（每轮）：**
1. `gold_blind_review_packet_rN.jsonl`
2. `BLIND_PACKET_RECEIPT_rN.json`
3. `gold_b_labels_rN.jsonl`
4. `B_LABEL_RECEIPT_rN.json`
5. `gold_blind_unblind_map_rN.json`

**失败状态：**
- `LABEL_RECEIPT_PACKET_MISMATCH`
- `LABEL_BLIND_ID_COVERAGE_INCOMPLETE`
- `R2_TRIGGER_NOT_MET`
- `R3_TRIGGER_NOT_MET`
- `NO_C_FOR_DISAGREEMENT`（C 未冻结时首个分歧）

- [ ] **Step 1: 写失败测试（生产链断言；单元级 label receipt/trigger 测试已在 Task 6）**

```python
class TestGoldBlindReview:
    def test_r1_chain_frozen(self):
        m = _load_json(PG / "gold_manifest.json")
        # P27-P0-3: 编排 producer 与 bpub 均须冻结（bootstrap → launcher → allowlist+git 锚加载前提）
        for name in ("gold_blind_round_py", "b_workspace_publisher_py", "gold_b_labels_r1", "B_LABEL_RECEIPT_r1", "gold_blind_unblind_map_r1"):
            assert name in m["entries"], f"{name} not frozen"

    def test_r1_unblind_map_binding(self):
        um = _load_json(PG / "gold_blind_unblind_map_r1.json")
        pr = _load_json(PG / "BLIND_PACKET_RECEIPT_r1.json")
        lr = _load_json(PG / "B_LABEL_RECEIPT_r1.json")
        assert um["packet_sha256"] == pr["packet_sha256"]
        assert um["label_sha256"] == lr["label_sha256"]
        assert um["types_sha256"] == pr["types_sha256"]

    def test_c_adjudication_schema(self):
        if (PG / "gold_c_adjudication.jsonl").exists():
            rows = [json.loads(l) for l in (PG / "gold_c_adjudication.jsonl").open(encoding="utf-8") if l.strip()]
            for r in rows:
                assert r["c_label"] in {"relevant", "partially_relevant", "irrelevant", "uncertain"}
                assert r["rationale"]

    def test_b_workspace_rejects_non_empty(self, tmp_path):
        bpub = _load_module("b_workspace_publisher", "docs/phase9a/gold/b_workspace_publisher.py")
        packet = tmp_path / "gold_blind_review_packet_r1.jsonl"
        packet.write_text(json.dumps({"blind_id": "b1", "item_id": "i1", "canonical_key": "k1", "document_text": "t"}) + "\n", encoding="utf-8")
        receipt = tmp_path / "BLIND_PACKET_RECEIPT_r1.json"
        receipt.write_text(json.dumps({"packet_sha256": hashlib.sha256(packet.read_bytes()).hexdigest()}), encoding="utf-8")
        template = tmp_path / "gold_b_label_template.jsonl"
        template.write_text("", encoding="utf-8")
        item_defs = tmp_path / "gold_item_definitions.json"
        item_defs.write_text(json.dumps({"schema_version": "1.0", "items": []}), encoding="utf-8")
        ws = tmp_path / "b_ws"
        ws.mkdir()
        (ws / "extra.txt").write_text("x", encoding="utf-8")
        with pytest.raises(SystemExit, match="B_WORKSPACE_NOT_EMPTY"):
            bpub.publish_to_b_workspace(receipt, packet, template, item_defs, ws)

    def test_b_workspace_rejects_extra_files_on_return(self, tmp_path):
        bpub = _load_module("b_workspace_publisher", "docs/phase9a/gold/b_workspace_publisher.py")
        packet = tmp_path / "gold_blind_review_packet_r1.jsonl"
        packet.write_text(json.dumps({"blind_id": "b1", "item_id": "i1", "canonical_key": "k1", "document_text": "t"}) + "\n", encoding="utf-8")
        pr = hashlib.sha256(packet.read_bytes()).hexdigest()
        receipt = tmp_path / "BLIND_PACKET_RECEIPT_r1.json"
        receipt.write_text(json.dumps({"packet_sha256": pr}), encoding="utf-8")
        template = tmp_path / "gold_b_label_template.jsonl"
        template.write_text("", encoding="utf-8")
        item_defs = tmp_path / "gold_item_definitions.json"
        item_defs.write_text(json.dumps({"schema_version": "1.0", "items": []}), encoding="utf-8")
        labels = tmp_path / "gold_b_labels_r1.jsonl"
        labels.write_text(json.dumps({"blind_id": "b1", "label": "relevant", "note": "n"}) + "\n", encoding="utf-8")
        ws = tmp_path / "b_ws"
        bpub.publish_to_b_workspace(receipt, packet, template, item_defs, ws)
        # B 返回 labels 后 workspace 被注入额外文件
        (ws / "stolen_sidecar.json").write_text("{}", encoding="utf-8")
        with pytest.raises(SystemExit, match="B_WORKSPACE_EXTRA_FILES_ON_RETURN"):
            bpub.verify_and_publish_b_label_receipt(labels, template, packet, receipt, 1, tmp_path / "B_LABEL_RECEIPT_r1.json", ws)

    def test_b_label_publish_failure_leaves_no_artifacts(self, tmp_path):
        # P13-P0-5: 前置校验（发布动作前）失败，PG labels 与 receipt 均不落盘
        bpub = _load_module("b_workspace_publisher", "docs/phase9a/gold/b_workspace_publisher.py")
        packet = tmp_path / "gold_blind_review_packet_r1.jsonl"
        packet.write_text(json.dumps({"blind_id": "b1", "item_id": "i1", "canonical_key": "k1", "document_text": "t"}) + "\n", encoding="utf-8")
        pr = hashlib.sha256(packet.read_bytes()).hexdigest()
        receipt = tmp_path / "BLIND_PACKET_RECEIPT_r1.json"
        receipt.write_text(json.dumps({"packet_sha256": pr}), encoding="utf-8")
        template = tmp_path / "gold_b_label_template.jsonl"
        template.write_text("", encoding="utf-8")
        item_defs = tmp_path / "gold_item_definitions.json"
        item_defs.write_text(json.dumps({"schema_version": "1.0", "items": []}), encoding="utf-8")
        ws = tmp_path / "b_ws"
        bpub.publish_to_b_workspace(receipt, packet, template, item_defs, ws)
        # B 在 workspace 内写回 labels，然后 workspace 被注入额外文件
        ws_labels = ws / "gold_b_labels_r1.jsonl"
        ws_labels.write_text(json.dumps({"blind_id": "b1", "label": "relevant", "note": "n"}) + "\n", encoding="utf-8")
        (ws / "stolen_sidecar.json").write_text("{}", encoding="utf-8")
        pg_labels = tmp_path / "pg_gold_b_labels_r1.jsonl"
        label_receipt = tmp_path / "B_LABEL_RECEIPT_r1.json"
        with pytest.raises(SystemExit, match="B_WORKSPACE_EXTRA_FILES_ON_RETURN"):
            bpub.verify_and_publish_b_label_receipt(ws_labels, template, packet, receipt, 1, label_receipt, ws, pg_labels_path=pg_labels)
        assert not pg_labels.exists()
        assert not label_receipt.exists()

    def test_b_label_publish_crash_recovery(self, tmp_path):
        # P13-P0-5: crash 窗口（PG labels 已发布、receipt 未发布）可恢复；字节漂移 fail-closed；receipt 幂等
        bpub = _load_module("b_workspace_publisher", "docs/phase9a/gold/b_workspace_publisher.py")
        packet = tmp_path / "gold_blind_review_packet_r1.jsonl"
        packet.write_text(json.dumps({"blind_id": "b1", "item_id": "i1", "canonical_key": "k1", "document_text": "t"}) + "\n", encoding="utf-8")
        pr = hashlib.sha256(packet.read_bytes()).hexdigest()
        packet_receipt = tmp_path / "BLIND_PACKET_RECEIPT_r1.json"
        packet_receipt.write_text(json.dumps({"packet_sha256": pr, "types_sha256": hashlib.sha256(b"types\n").hexdigest()}), encoding="utf-8")
        template = tmp_path / "gold_b_label_template.jsonl"
        template.write_text("", encoding="utf-8")
        item_defs = tmp_path / "gold_item_definitions.json"
        item_defs.write_text(json.dumps({"schema_version": "1.0", "items": []}), encoding="utf-8")
        ws = tmp_path / "b_ws"
        bpub.publish_to_b_workspace(packet_receipt, packet, template, item_defs, ws)
        # B 在 workspace 内写回 labels（键序故意非 canonical）
        ws_labels = ws / "gold_b_labels_r1.jsonl"
        ws_labels.write_text(json.dumps({"label": "relevant", "note": "n", "blind_id": "b1"}) + "\n", encoding="utf-8")
        pg_labels = tmp_path / "pg_gold_b_labels_r1.jsonl"
        label_receipt = tmp_path / "B_LABEL_RECEIPT_r1.json"
        canonical = json.dumps({"blind_id": "b1", "label": "relevant", "note": "n"}, ensure_ascii=False, sort_keys=True) + "\n"
        # crash 窗口：PG labels 已按 canonical 字节落盘、receipt 未发布 → 补发 receipt，labels 字节不变
        pg_labels.write_text(canonical, encoding="utf-8")
        out = bpub.verify_and_publish_b_label_receipt(ws_labels, template, packet, packet_receipt, 1, label_receipt, ws, pg_labels_path=pg_labels)
        assert label_receipt.exists()
        assert pg_labels.read_text(encoding="utf-8") == canonical
        # 幂等：receipt 已存在且绑定一致 → 重跑返回一致 receipt，不覆盖
        before = label_receipt.read_text(encoding="utf-8")
        out2 = bpub.verify_and_publish_b_label_receipt(ws_labels, template, packet, packet_receipt, 1, label_receipt, ws, pg_labels_path=pg_labels)
        assert out2 == out and label_receipt.read_text(encoding="utf-8") == before
        # 漂移：receipt 删除后 PG labels 字节与本次输入不一致 → fail-closed，receipt 不得补发
        label_receipt.unlink()
        pg_labels.write_text(canonical + json.dumps({"blind_id": "b1", "label": "irrelevant", "note": "tampered"}, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
        with pytest.raises(SystemExit, match="B_LABELS_BYTE_DRIFT"):
            bpub.verify_and_publish_b_label_receipt(ws_labels, template, packet, packet_receipt, 1, label_receipt, ws, pg_labels_path=pg_labels)
        assert not label_receipt.exists()

    def test_b_label_publish_reads_each_input_once(self, tmp_path, monkeypatch):
        # P29-P0-2: labels / packet / packet receipt / 类型 sidecar 各恰好读取一次
        bpub = _load_module("b_workspace_publisher", "docs/phase9a/gold/b_workspace_publisher.py")
        packet = tmp_path / "gold_blind_review_packet_r1.jsonl"
        packet.write_text(json.dumps({"blind_id": "b1", "item_id": "i1", "canonical_key": "k1", "document_text": "t"}) + "\n", encoding="utf-8")
        packet_raw = packet.read_bytes()
        types = tmp_path / "gold_blind_packet_types_r1.json"
        types.write_text(json.dumps({"round": 1, "packet_sha256": hashlib.sha256(packet_raw).hexdigest(),
                                     "types": {"b1": {"proposal_type": "hard_negative"}}}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        types_raw = types.read_bytes()
        packet_receipt = tmp_path / "BLIND_PACKET_RECEIPT_r1.json"
        packet_receipt.write_text(json.dumps({"packet_sha256": hashlib.sha256(packet_raw).hexdigest(),
                                              "types_sha256": hashlib.sha256(types_raw).hexdigest()}), encoding="utf-8")
        labels = tmp_path / "gold_b_labels_r1.jsonl"
        labels.write_text(json.dumps({"blind_id": "b1", "label": "relevant", "note": "n"}) + "\n", encoding="utf-8")
        template = tmp_path / "gold_b_label_template.jsonl"
        template.write_text("", encoding="utf-8")
        pg_labels = tmp_path / "pg_gold_b_labels_r1.jsonl"
        receipt_out = tmp_path / "B_LABEL_RECEIPT_r1.json"
        watched = {p.resolve(): 0 for p in (labels, packet, packet_receipt, types)}
        real_read = Path.read_bytes

        def counting_read(self):
            rp = Path(self).resolve()
            if rp in watched:
                watched[rp] += 1
            return real_read(self)

        monkeypatch.setattr(Path, "read_bytes", counting_read)
        bpub.verify_and_publish_b_label_receipt(labels, template, packet, packet_receipt, 1, receipt_out, None,
                                                pg_labels_path=pg_labels, types_path=types)
        monkeypatch.undo()
        assert watched == {p.resolve(): 1 for p in (labels, packet, packet_receipt, types)}

    def test_b_label_publish_then_unblind_positive_chain(self, tmp_path):
        # P29-P0-1: publisher → unblind 完整正向链：label receipt 绑定 packet receipt 的 types_sha256，
        # 解盲消费 publisher 返回的同一份字节（旧实现此链必然 TYPES_SHA_MISMATCH）
        bpub = _load_module("b_workspace_publisher", "docs/phase9a/gold/b_workspace_publisher.py")
        mapper = _load_module("gold_unblind_mapper", "docs/phase9a/gold/gold_unblind_mapper.py")
        packet = tmp_path / "gold_blind_review_packet_r1.jsonl"
        packet.write_text(json.dumps({"blind_id": "b1", "item_id": "i1", "canonical_key": "k1", "document_text": "t"}) + "\n", encoding="utf-8")
        packet_raw = packet.read_bytes()
        packet_sha = hashlib.sha256(packet_raw).hexdigest()
        types = tmp_path / "gold_blind_packet_types_r1.json"
        types.write_text(json.dumps({"round": 1, "packet_sha256": packet_sha,
                                     "types": {"b1": {"proposal_type": "hard_negative", "source_positive_ref": None,
                                                      "reused": None, "round": 1}}}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        types_raw = types.read_bytes()
        packet_receipt = tmp_path / "BLIND_PACKET_RECEIPT_r1.json"
        packet_receipt.write_text(json.dumps({"packet_sha256": packet_sha, "packet_lines": 1, "candidate_keys_sha256": "",
                                              "types_sha256": hashlib.sha256(types_raw).hexdigest(), "round": 1},
                                             ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        template = tmp_path / "gold_b_label_template.jsonl"
        template.write_text("", encoding="utf-8")
        item_defs = tmp_path / "gold_item_definitions.json"
        item_defs.write_text(json.dumps({"schema_version": "1.0", "items": []}), encoding="utf-8")
        ws = tmp_path / "b_ws"
        bpub.publish_to_b_workspace(packet_receipt, packet, template, item_defs, ws)
        ws_labels = ws / "gold_b_labels_r1.jsonl"
        ws_labels.write_text(json.dumps({"blind_id": "b1", "label": "relevant", "note": "n"}) + "\n", encoding="utf-8")
        pg_labels = tmp_path / "pg_gold_b_labels_r1.jsonl"
        receipt_out = tmp_path / "B_LABEL_RECEIPT_r1.json"
        res = bpub.verify_and_publish_b_label_receipt(ws_labels, template, packet, packet_receipt, 1, receipt_out, ws,
                                                     pg_labels_path=pg_labels, types_path=types)
        lr = json.loads(res["receipt"].decode("utf-8"))
        assert lr["types_sha256"] == hashlib.sha256(types_raw).hexdigest()   # 类型摘要绑定进 label receipt
        assert res["receipt"] == receipt_out.read_bytes()                    # 返回字节 == 落盘字节
        assert res["labels"] == pg_labels.read_bytes()
        # 解盲消费同一份字节 → hard_negative + relevant → rejected
        um = mapper.build_unblind_map(1, res["packet"], res["labels"], res["types"], lr)
        assert um["map"]["b1"]["derived"] == "rejected"
        assert um["types_sha256"] == lr["types_sha256"]

    def test_b_label_publish_canonicalizes_noncanonical_labels(self, tmp_path):
        # P30-P0-1: 人工 labels 键序/空白非 canonical 时，receipt 绑定、发布、返回与解盲必须消费同一份
        # canonical 字节——旧实现 receipt 绑定原始字节而解盲消费 canonical 字节，合法标签也 LABEL_SHA_MISMATCH
        bpub = _load_module("b_workspace_publisher", "docs/phase9a/gold/b_workspace_publisher.py")
        mapper = _load_module("gold_unblind_mapper", "docs/phase9a/gold/gold_unblind_mapper.py")
        packet = tmp_path / "gold_blind_review_packet_r1.jsonl"
        packet.write_text(json.dumps({"blind_id": "b1", "item_id": "i1", "canonical_key": "k1", "document_text": "t"}) + "\n", encoding="utf-8")
        packet_raw = packet.read_bytes()
        packet_sha = hashlib.sha256(packet_raw).hexdigest()
        types = tmp_path / "gold_blind_packet_types_r1.json"
        types.write_text(json.dumps({"round": 1, "packet_sha256": packet_sha,
                                     "types": {"b1": {"proposal_type": "hard_negative", "source_positive_ref": None,
                                                      "reused": None, "round": 1}}}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        types_raw = types.read_bytes()
        packet_receipt = tmp_path / "BLIND_PACKET_RECEIPT_r1.json"
        packet_receipt.write_text(json.dumps({"packet_sha256": packet_sha, "packet_lines": 1, "candidate_keys_sha256": "",
                                              "types_sha256": hashlib.sha256(types_raw).hexdigest(), "round": 1},
                                             ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        template = tmp_path / "gold_b_label_template.jsonl"
        template.write_text("", encoding="utf-8")
        # 合法标签，但键序非 canonical 且含多余空白（人工文件常态）
        labels = tmp_path / "gold_b_labels_r1.jsonl"
        labels.write_text('  {"note": "n",  "label": "relevant",   "blind_id": "b1"}  \n', encoding="utf-8")
        pg_labels = tmp_path / "pg_gold_b_labels_r1.jsonl"
        receipt_out = tmp_path / "B_LABEL_RECEIPT_r1.json"
        res = bpub.verify_and_publish_b_label_receipt(labels, template, packet, packet_receipt, 1, receipt_out, None,
                                                     pg_labels_path=pg_labels, types_path=types)
        lr = json.loads(res["receipt"].decode("utf-8"))
        canonical = (json.dumps({"blind_id": "b1", "label": "relevant", "note": "n"}, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
        # receipt 绑定 / 返回 / 落盘三者是同一份 canonical 字节
        assert lr["label_sha256"] == hashlib.sha256(canonical).hexdigest()
        assert res["labels"] == canonical == pg_labels.read_bytes()
        # 解盲消费返回字节 → 不再 LABEL_SHA_MISMATCH
        um = mapper.build_unblind_map(1, res["packet"], res["labels"], res["types"], lr)
        assert um["map"]["b1"]["derived"] == "rejected"

    def test_b_publisher_freeze_gate_rejects_builder_drift(self, tmp_path, monkeypatch):
        # P14-P0-4: builder 冻结后漂移 → B labels 尚未发布即拒绝（门先于 builder 导入执行，不依赖 workspace fixture）
        bpub = _load_module("b_workspace_publisher", "docs/phase9a/gold/b_workspace_publisher.py")
        mirror = tmp_path / "gold"
        mirror.mkdir()
        # P17-P0-1/P18-P0-1: helper 与信任链依赖 entry 指向真实模块（核验并执行同一真实文件）
        real_helper = P9 / "phase9a_manifest.py"
        real_helper_sha = hashlib.sha256(real_helper.read_bytes()).hexdigest()
        real_dep = P8 / "p8_freeze.py"
        builder_stub = mirror / "gold_blind_packet_builder.py"
        builder_stub.write_text("# tampered on disk\n", encoding="utf-8")
        pub_stub = mirror / "b_workspace_publisher.py"
        pub_stub.write_text("# stub\n", encoding="utf-8")
        entries = {
            # builder 登记冻结时（未篡改）的 SHA → 与磁盘字节漂移
            "gold_blind_packet_builder_py": {"path": str(builder_stub), "strategy": "raw_bytes", "sha256": hashlib.sha256(b"# frozen original\n").hexdigest()},
            "b_workspace_publisher_py": {"path": str(pub_stub), "strategy": "raw_bytes", "sha256": hashlib.sha256(pub_stub.read_bytes()).hexdigest()},
            "phase9a_manifest_py": {"path": str(real_helper), "strategy": "raw_bytes", "sha256": real_helper_sha},
            "p8_freeze_py": {"path": str(real_dep), "strategy": "raw_bytes", "sha256": hashlib.sha256(real_dep.read_bytes()).hexdigest()},
        }
        (mirror / "gold_manifest.json").write_text(json.dumps({"schema_version": "1.0", "stage": "code_frozen", "entries": entries}), encoding="utf-8")
        monkeypatch.setattr(bpub, "PG", mirror)
        pg_labels = tmp_path / "pg_gold_b_labels_r1.jsonl"
        label_receipt = tmp_path / "B_LABEL_RECEIPT_r1.json"
        # 段1: helper 核验通过（真实模块、缓存来源一致）→ builder 漂移被依赖方校验捕获
        with pytest.raises(SystemExit, match="B_PUBLISHER_INPUT_NOT_FROZEN: gold_blind_packet_builder_py"):
            bpub.verify_and_publish_b_label_receipt(tmp_path / "labels.jsonl", tmp_path / "template.jsonl", tmp_path / "packet.jsonl", tmp_path / "pr.json", 1, label_receipt, None, pg_labels_path=pg_labels)
        assert not pg_labels.exists()
        assert not label_receipt.exists()
        # 段2: stage 非 code_frozen → 拒绝
        (mirror / "gold_manifest.json").write_text(json.dumps({"schema_version": "1.0", "stage": "config_frozen", "entries": entries}), encoding="utf-8")
        with pytest.raises(SystemExit, match="B_PUBLISHER_STAGE_NOT_CODE_FROZEN"):
            bpub.verify_and_publish_b_label_receipt(tmp_path / "labels.jsonl", tmp_path / "template.jsonl", tmp_path / "packet.jsonl", tmp_path / "pr.json", 1, label_receipt, None, pg_labels_path=pg_labels)
        # 段3: helper 字节漂移（entry SHA 与真实文件不符）→ 独立核验拒绝（不依赖被校验代码）
        bad_helper = dict(entries)
        bad_helper["phase9a_manifest_py"] = {"path": str(real_helper), "strategy": "raw_bytes", "sha256": "0" * 64}
        (mirror / "gold_manifest.json").write_text(json.dumps({"schema_version": "1.0", "stage": "code_frozen", "entries": bad_helper}), encoding="utf-8")
        with pytest.raises(SystemExit, match="independent SHA mismatch"):
            bpub.verify_and_publish_b_label_receipt(tmp_path / "labels.jsonl", tmp_path / "template.jsonl", tmp_path / "packet.jsonl", tmp_path / "pr.json", 1, label_receipt, None, pg_labels_path=pg_labels)
        # 段4（P18-P0-2）: 同路径假缓存预置（__file__ 指向真实 helper、verify_frozen 被替换为静默放行）
        # → 旧逻辑会复用缓存并放行；新逻辑始终从核验路径重新执行真实字节，假缓存不被使用，builder 漂移照拒
        import types
        (mirror / "gold_manifest.json").write_text(json.dumps({"schema_version": "1.0", "stage": "code_frozen", "entries": entries}), encoding="utf-8")
        fake_calls = []
        fake = types.ModuleType("phase9a_manifest")
        fake.__file__ = str(real_helper)  # 同路径缓存（旧逻辑的来源检查会通过）
        fake.verify_frozen = lambda *a, **k: fake_calls.append(1)  # 若被复用会静默放行 builder 漂移
        monkeypatch.setitem(sys.modules, "phase9a_manifest", fake)
        with pytest.raises(SystemExit, match="B_PUBLISHER_INPUT_NOT_FROZEN: gold_blind_packet_builder_py"):
            bpub.verify_and_publish_b_label_receipt(tmp_path / "labels.jsonl", tmp_path / "template.jsonl", tmp_path / "packet.jsonl", tmp_path / "pr.json", 1, label_receipt, None, pg_labels_path=pg_labels)
        assert not fake_calls  # 假缓存模块的 verify_frozen 从未被执行

    def test_b_publisher_gate_cold_start_self_sufficient(self, tmp_path, monkeypatch):
        # P18-P0-1: 冷启动（sys.path 无 P8/P9、sys.modules 无 p8_freeze/phase9a_manifest）→ 信任链自足加载，
        # 证明生产冷启动不会 ModuleNotFoundError: p8_freeze（测试全局 sys.path 不能掩盖）
        bpub = _load_module("b_workspace_publisher", "docs/phase9a/gold/b_workspace_publisher.py")
        real_helper = P9 / "phase9a_manifest.py"
        real_dep = P8 / "p8_freeze.py"
        mirror = tmp_path / "gold"
        mirror.mkdir()
        pub_stub = mirror / "b_workspace_publisher.py"
        pub_stub.write_text("# stub\n", encoding="utf-8")
        builder_stub = mirror / "gold_blind_packet_builder.py"
        builder_stub.write_text("# stub\n", encoding="utf-8")
        entries = {
            "phase9a_manifest_py": {"path": str(real_helper), "strategy": "raw_bytes", "sha256": hashlib.sha256(real_helper.read_bytes()).hexdigest()},
            "p8_freeze_py": {"path": str(real_dep), "strategy": "raw_bytes", "sha256": hashlib.sha256(real_dep.read_bytes()).hexdigest()},
            "b_workspace_publisher_py": {"path": str(pub_stub), "strategy": "raw_bytes", "sha256": hashlib.sha256(pub_stub.read_bytes()).hexdigest()},
            "gold_blind_packet_builder_py": {"path": str(builder_stub), "strategy": "raw_bytes", "sha256": hashlib.sha256(builder_stub.read_bytes()).hexdigest()},
        }
        (mirror / "gold_manifest.json").write_text(json.dumps({"schema_version": "1.0", "stage": "code_frozen", "entries": entries}), encoding="utf-8")
        monkeypatch.setattr(bpub, "PG", mirror)
        # 模拟独立冷启动：清除缓存模块 + 移除 P8/P9/PG 目录路径
        monkeypatch.delitem(sys.modules, "phase9a_manifest", raising=False)
        monkeypatch.delitem(sys.modules, "p8_freeze", raising=False)
        monkeypatch.setattr(sys, "path", [p for p in sys.path if "marriage-capability" not in p and "phase9a" not in p])
        bpub._freeze_gate()  # 不得抛 ModuleNotFoundError / NOT_FROZEN
        # 执行的就是核验的真实文件（信任链两级均绑定）
        import phase9a_manifest as bound_pm
        import p8_freeze as bound_dep
        assert Path(bound_pm.__file__).resolve() == real_helper.resolve()
        assert Path(bound_dep.__file__).resolve() == real_dep.resolve()

    def test_trusted_one_executes_validated_bytes_not_disk(self, tmp_path, monkeypatch):
        # P19-P0-1: 核验与执行之间文件被替换（TOCTOU 窗口）→ 执行的必须是核验字节，不是磁盘新字节
        # （旧实现 exec_module 二次读盘会执行 EVIL；新实现单次 read_bytes + compile(validated_bytes)）
        bpub = _load_module("b_workspace_publisher", "docs/phase9a/gold/b_workspace_publisher.py")
        mod_file = tmp_path / "trust_probe.py"
        mod_file.write_text("MARKER = 'GOOD'\n", encoding="utf-8")
        target = mod_file.resolve()
        good_sha = hashlib.sha256(mod_file.read_bytes()).hexdigest()  # monkeypatch 前取真实磁盘字节
        entry = {"path": str(mod_file), "strategy": "raw_bytes", "sha256": good_sha}
        real_read = Path.read_bytes
        state = {"swapped": False}

        def racing_read(self):
            data = real_read(self)
            if Path(self).resolve() == target and not state["swapped"]:
                state["swapped"] = True
                mod_file.write_text("MARKER = 'EVIL'\n", encoding="utf-8")  # 首次读取后立即换字节
            return data

        monkeypatch.setattr(Path, "read_bytes", racing_read)
        mod = bpub._trusted_one("trust_probe_py", entry, tmp_path, "TEST")
        assert state["swapped"]  # 窗口确实被触发
        assert mod.MARKER == "GOOD"  # 执行的是核验字节，未被 EVIL 替换

    def test_trusted_chain_restores_dep_cache_on_helper_failure(self, tmp_path, monkeypatch):
        # P19-M-1: 第二级（helper）失败 → 第一级（p8_freeze）缓存也被恢复（两级事务）
        import types
        bpub = _load_module("b_workspace_publisher", "docs/phase9a/gold/b_workspace_publisher.py")
        dep = tmp_path / "p8_freeze.py"
        dep.write_text("DEP = 'loaded'\n", encoding="utf-8")
        helper = tmp_path / "phase9a_manifest.py"
        helper.write_text("raise RuntimeError('boom')\n", encoding="utf-8")
        entries = {
            "p8_freeze_py": {"path": str(dep), "strategy": "raw_bytes", "sha256": hashlib.sha256(dep.read_bytes()).hexdigest()},
            "phase9a_manifest_py": {"path": str(helper), "strategy": "raw_bytes", "sha256": hashlib.sha256(helper.read_bytes()).hexdigest()},
        }
        sentinel = types.ModuleType("p8_freeze")
        sentinel.MARK = "original"
        monkeypatch.setitem(sys.modules, "p8_freeze", sentinel)
        with pytest.raises(RuntimeError, match="boom"):
            bpub._trusted_chain(entries, tmp_path, "TEST")
        assert sys.modules["p8_freeze"] is sentinel  # 第一级缓存已恢复，未被半成品污染

    def test_b_label_publish_crash_window_hook(self, tmp_path, monkeypatch):
        # P14-M-1: 注入 hook 证明真实函数路径经过“labels 已 replace、receipt 未发布”窗口并可受控恢复
        bpub = _load_module("b_workspace_publisher", "docs/phase9a/gold/b_workspace_publisher.py")
        packet = tmp_path / "gold_blind_review_packet_r1.jsonl"
        packet.write_text(json.dumps({"blind_id": "b1", "item_id": "i1", "canonical_key": "k1", "document_text": "t"}) + "\n", encoding="utf-8")
        pr = hashlib.sha256(packet.read_bytes()).hexdigest()
        packet_receipt = tmp_path / "BLIND_PACKET_RECEIPT_r1.json"
        packet_receipt.write_text(json.dumps({"packet_sha256": pr, "types_sha256": hashlib.sha256(b"types\n").hexdigest()}), encoding="utf-8")
        template = tmp_path / "gold_b_label_template.jsonl"
        template.write_text("", encoding="utf-8")
        item_defs = tmp_path / "gold_item_definitions.json"
        item_defs.write_text(json.dumps({"schema_version": "1.0", "items": []}), encoding="utf-8")
        ws = tmp_path / "b_ws"
        bpub.publish_to_b_workspace(packet_receipt, packet, template, item_defs, ws)
        ws_labels = ws / "gold_b_labels_r1.jsonl"
        ws_labels.write_text(json.dumps({"label": "relevant", "note": "n", "blind_id": "b1"}) + "\n", encoding="utf-8")
        pg_labels = tmp_path / "pg_gold_b_labels_r1.jsonl"
        label_receipt = tmp_path / "B_LABEL_RECEIPT_r1.json"
        canonical = json.dumps({"blind_id": "b1", "label": "relevant", "note": "n"}, ensure_ascii=False, sort_keys=True) + "\n"
        seen = {}
        def crash_hook(target, receipt_path):
            seen["labels_exists"] = target.exists()
            seen["labels_bytes"] = target.read_bytes()
            seen["receipt_exists"] = receipt_path.exists()
            raise SystemExit("SIMULATED_CRASH")
        monkeypatch.setattr(bpub, "_after_labels_published_hook", crash_hook)
        with pytest.raises(SystemExit, match="SIMULATED_CRASH"):
            bpub.verify_and_publish_b_label_receipt(ws_labels, template, packet, packet_receipt, 1, label_receipt, ws, pg_labels_path=pg_labels)
        # crash 窗口现场：labels 已 replace（canonical 字节），receipt 未发布
        assert seen["labels_exists"] is True and seen["receipt_exists"] is False
        assert seen["labels_bytes"] == canonical.encode("utf-8")
        assert not label_receipt.exists()
        # 移除 hook 重跑 → 受控恢复（labels 已存在无 receipt，字节一致）补发 receipt，labels 字节不变
        monkeypatch.setattr(bpub, "_after_labels_published_hook", None)
        bpub.verify_and_publish_b_label_receipt(ws_labels, template, packet, packet_receipt, 1, label_receipt, ws, pg_labels_path=pg_labels)
        assert label_receipt.exists()
        assert pg_labels.read_text(encoding="utf-8") == canonical

    def test_bv_workspace_allowed_files(self, tmp_path):
        bpub = _load_module("b_workspace_publisher", "docs/phase9a/gold/b_workspace_publisher.py")
        packet = tmp_path / "gold_b_verification_packet.jsonl"
        packet.write_text(json.dumps({"blind_id": "b1", "item_id": "i1", "canonical_key": "k1", "document_text": "t"}) + "\n", encoding="utf-8")
        pr = hashlib.sha256(packet.read_bytes()).hexdigest()
        receipt = tmp_path / "B_VERIFICATION_PACKET_RECEIPT.json"
        receipt.write_text(json.dumps({"packet_sha256": pr}), encoding="utf-8")
        template = tmp_path / "gold_b_label_template.jsonl"
        template.write_text("", encoding="utf-8")
        item_defs = tmp_path / "gold_item_definitions.json"
        item_defs.write_text(json.dumps({"schema_version": "1.0", "items": []}), encoding="utf-8")
        ws = tmp_path / "bv_ws"
        bpub.publish_to_bv_workspace(receipt, packet, template, item_defs, ws)
        assert {p.name for p in ws.iterdir()} == {
            "gold_b_verification_packet.jsonl", "gold_b_label_template.jsonl",
            "gold_item_definitions.json", "instructions.md", "B_VERIFICATION_PACKET_RECEIPT.json",
        }

    def test_r3_replacement_byte_swap_not_entering_manifest(self, tmp_path):
        # P28-P0-3: replacement map 单次读取 → parse_r3_replacements 校验 → 用同一份字节 freeze；
        # 校验后磁盘被换 → manifest 记录的是已验证字节（staging 覆盖磁盘），swap 不进入产物
        builder = _load_module("gold_blind_packet_builder", "docs/phase9a/gold/gold_blind_packet_builder.py")
        gv = _load_module("gold_validate", "docs/phase9a/gold/gold_validate.py")
        repl = tmp_path / "gold_hn_replacement_map.json"
        good = {"schema_version": "1.0", "replacements": [
            {"original_hn_ref": "i1@h1", "replacement_ref": "i1@h9", "trace_step_refs": ["s1@h9"]}]}
        evil = {"schema_version": "1.0", "replacements": [
            {"original_hn_ref": "i1@h2", "replacement_ref": "i1@h8", "trace_step_refs": ["s1@h8"]}]}
        repl.write_text(json.dumps(good, ensure_ascii=False), encoding="utf-8")
        raw = repl.read_bytes()  # 单次读取
        assert "i1@h1" in builder.parse_r3_replacements(raw)  # 校验消费同一份字节
        repl.write_text(json.dumps(evil, ensure_ascii=False), encoding="utf-8")  # 校验后换盘
        mp = tmp_path / "gold_manifest.json"
        gv.freeze_prevalidated(mp, {"gold_hn_replacement_map": (
            repl, "json_canonical", gv._strategy_digest(raw, "json_canonical"), raw)})
        m = json.loads(mp.read_bytes().decode("utf-8"))
        assert m["entries"]["gold_hn_replacement_map"]["sha256"] == gv._strategy_digest(raw, "json_canonical")  # 非 EVIL
        assert gv._strategy_digest(repl.read_bytes(), "json_canonical") == m["entries"]["gold_hn_replacement_map"]["sha256"]  # 落盘 == 冻结
        assert "i1@h2" not in repl.read_text(encoding="utf-8")  # EVIL 未落盘

    def test_bv_labels_byte_swap_not_published(self, tmp_path, monkeypatch):
        # P28-P0-4: publisher 单次读取 workspace labels；读取后换盘 → 发布/返回的仍是被验证字节
        bpub = _load_module("b_workspace_publisher", "docs/phase9a/gold/b_workspace_publisher.py")
        packet = tmp_path / "gold_b_verification_packet.jsonl"
        packet.write_text(json.dumps({"step_id": "s1", "item_id": "i1", "canonical_key": "k1", "document_text": "the text"},
                                     ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
        receipt = tmp_path / "B_VERIFICATION_PACKET_RECEIPT.json"
        receipt.write_text(json.dumps({"packet_sha256": hashlib.sha256(packet.read_bytes()).hexdigest()}), encoding="utf-8")
        ws = tmp_path / "bv_ws"
        ws.mkdir()
        ws_labels = ws / "gold_b_verification_labels.jsonl"
        good = {"step_id": "s1", "item_id": "i1", "canonical_key": "k1", "verification_label": "irrelevant", "note": "good"}
        evil = {"step_id": "s1", "item_id": "i1", "canonical_key": "k1", "verification_label": "irrelevant", "note": "EVIL"}
        ws_labels.write_text(json.dumps(good, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
        target = ws_labels.resolve()
        real_read = Path.read_bytes
        state = {"swapped": False}

        def racing_read(self):
            data = real_read(self)
            if Path(self).resolve() == target and not state["swapped"]:
                state["swapped"] = True
                ws_labels.write_text(json.dumps(evil, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
            return data

        monkeypatch.setattr(Path, "read_bytes", racing_read)
        pg_labels = tmp_path / "pg_gold_b_verification_labels.jsonl"
        out = bpub.verify_and_publish_bv_label_receipt(ws_labels, packet, receipt, None, pg_labels_path=pg_labels)
        monkeypatch.undo()
        assert state["swapped"]  # 窗口确实被触发
        assert "EVIL" not in pg_labels.read_text(encoding="utf-8")  # 发布的不是换盘后的字节
        assert out == (json.dumps(good, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")

    def test_illegal_c_adjudication_does_not_pollute_manifest(self, tmp_path):
        # P28-P0-5: c-freeze 语义 = 单次读取 → load_c_adjudication 完整校验（fail-closed）→ 同一份字节冻结；
        # 非法裁决（重复 pair / 未知枚举）在写入前退出，manifest 字节不变；合法裁决正常冻结
        gv = _load_module("gold_validate", "docs/phase9a/gold/gold_validate.py")
        mp = tmp_path / "gold_manifest.json"
        mp.write_text(json.dumps({"schema_version": "1.0", "stage": None, "entries": {}}), encoding="utf-8")
        before = mp.read_bytes()

        def c_freeze(c_path: Path, pending_keys=None) -> None:
            c_raw = c_path.read_bytes()
            gv.load_c_adjudication(tmp_path, validated={"gold_c_adjudication": c_raw}, pending_keys=pending_keys)
            gv.freeze_prevalidated(mp, {"gold_c_adjudication": (
                c_path, "jsonl_canonical", gv._strategy_digest(c_raw, "jsonl_canonical"), c_raw)})

        c_path = tmp_path / "gold_c_adjudication.jsonl"
        c_path.write_text(
            json.dumps({"item_id": "i1", "canonical_key": "k1", "c_label": "relevant", "rationale": "r1"}, sort_keys=True) + "\n"
            + json.dumps({"item_id": "i1", "canonical_key": "k1", "c_label": "irrelevant", "rationale": "r2"}, sort_keys=True) + "\n",
            encoding="utf-8")
        with pytest.raises(SystemExit, match="CONFLICTING_C_ADJUDICATION"):
            c_freeze(c_path)
        assert mp.read_bytes() == before
        c_path.write_text(json.dumps({"item_id": "i1", "canonical_key": "k1", "c_label": "maybe", "rationale": "r"}, sort_keys=True) + "\n",
                         encoding="utf-8")
        with pytest.raises(SystemExit, match="C_LABEL_UNKNOWN"):
            c_freeze(c_path)
        assert mp.read_bytes() == before
        # P29-中优: rationale 非空 + 越权目标（不在待裁决集合）同样在写入前退出
        c_path.write_text(json.dumps({"item_id": "i1", "canonical_key": "k1", "c_label": "irrelevant", "rationale": "  "}, sort_keys=True) + "\n",
                         encoding="utf-8")
        with pytest.raises(SystemExit, match="C_ADJUDICATION_RATIONALE_EMPTY"):
            c_freeze(c_path)
        assert mp.read_bytes() == before
        c_path.write_text(json.dumps({"item_id": "i1", "canonical_key": "k1", "c_label": "irrelevant", "rationale": "r"}, sort_keys=True) + "\n",
                         encoding="utf-8")
        with pytest.raises(SystemExit, match="C_ADJUDICATION_NOT_PENDING"):
            c_freeze(c_path, pending_keys={("i2", "k2")})
        assert mp.read_bytes() == before
        c_freeze(c_path, pending_keys={("i1", "k1")})
        assert "gold_c_adjudication" in json.loads(mp.read_bytes().decode("utf-8"))["entries"]
```

- [ ] **Step 1b: 冻结 + 提交 b_workspace_publisher + label template（git 锚前提，producer 运行前）**

```python
import sys
from pathlib import Path
sys.path.insert(0, "docs/phase8/marriage-capability")
sys.path.insert(0, "docs/phase9a/retrieval")
import phase9a_manifest as pm
PG = Path("docs/phase9a/gold")
# 空 label 模板：B 使用同文件路径写回 labels
(PG / "gold_b_label_template.jsonl").write_text("", encoding="utf-8")
pm.freeze(PG / "gold_manifest.json", {
    "b_workspace_publisher_py": (PG / "b_workspace_publisher.py", "git_canonical_lf"),
    "gold_b_label_template": (PG / "gold_b_label_template.jsonl", "raw_bytes"),
})
print("b_workspace_publisher + label template frozen")
```
```powershell
git add -- docs/phase9a/gold/b_workspace_publisher.py docs/phase9a/gold/gold_b_label_template.jsonl docs/phase9a/gold/gold_manifest.json
git diff --cached --name-only
git commit -m "feat(phase9a-gold): b_workspace_publisher + label template frozen (git anchor prerequisite)"
```

**P27-P0-3 时序：** bpub/template 必须先提交（git HEAD 锚生效），Step 1c 的 producer 才能在 Step 2 经 `_anchor_and_load`（`git show HEAD:docs/phase9a/gold/b_workspace_publisher.py`）加载它们；否则 TARGET_GIT_ANCHOR_UNAVAILABLE fail-closed。

- [ ] **Step 1c: 创建盲审轮次编排 producer `gold_blind_round.py` + 冻结 + 提交（P27-P0-3：取代 Task 12 全部 inline 编排脚本）**

```python
"""Phase 9A-Gold：B/C 盲审轮次编排 producer（Task 12；经 bootstrap → launcher 执行）。

P27-P0-3: 本文件以 git_canonical_lf 冻结（gold_blind_round_py）、提交进 HEAD（git 锚生效）后，
经外部 bootstrap → launcher（allowlist + git HEAD 锚）加载执行；内部工具（bpub/builder/mapper/gv/ra）
经 launcher 的 allowlist+锚+可信加载（取代仅依赖 manifest SHA 的 inline _tb/_trusted_one）。
P27-P0-4: r2/r3 derive 输入（snapshot/sample/unblind map）经 _read_validated 单次读取+核验，
解析/派生/冻结只消费 validated 字节（搜索参数被短暂替换但保留相同 step ID 的场景无法进入产物）。
P28-P0-3: r3 replacement map 单次读取 → parse_r3_replacements(raw) 校验 → freeze_prevalidated 以同一份字节
冻结 → 之后只消费该字节（旧实现的 freeze → verify_frozen → 再读一次存在 verify→reopen 窗口）。
P28-中优1: 全部产物（packet/types/receipt/labels/receipt/unblind map/C 裁决）与 Task 11 共用
freeze_prevalidated staging+journal 发布器——在内存成形为字节、receipt 由同一份字节派生、单事务原子发布
（被验证字节 == 被冻结字节 == 落盘字节；旧实现的 write→pm.freeze 会重新读盘）。

子命令（每个为一次 bootstrap invocation，人工打标为命令间暂停点）：
  publish --round N      发布第 N 轮 B workspace（等待人工四态打标）
  finalize --round N     人工回标后：校验发布 receipt → 解盲 → 冻结五件套
  build-round --round N  构建 r2/r3 盲审包（N=2|3；触发不满足则跳过）
  bv-publish             发布 B verification workspace
  bv-finalize            B verification 回标后校验并冻结 labels（publisher 原子发布 canonical 字节并返回）
  c-freeze               冻结 C 裁决记录（如产生）+ publisher 访问日志（全部轮次语料读取完成后唯一冻结）
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent.parent
PG = REPO / "docs" / "phase9a" / "gold"


def _strategy_digest(raw: bytes, strategy: str) -> str:
    """P21-P0-1: 与 p8_freeze 冻结口径逐字一致的本地 digest（对已读取字节计算，不重开文件）。"""
    if strategy == "raw_bytes":
        return hashlib.sha256(raw).hexdigest()
    if strategy == "git_canonical_lf":
        return hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest()
    if strategy == "json_canonical":
        obj = json.loads(raw.decode("utf-8"))
        return hashlib.sha256((json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")).hexdigest()
    if strategy == "jsonl_canonical":
        lines = [l for l in raw.decode("utf-8").splitlines() if l.strip()]
        payload = "".join(json.dumps(json.loads(l), sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n" for l in lines)
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()
    sys.exit(f"UNKNOWN_STRATEGY: {strategy}")


def _gold_launch():
    """P27-P0-3: 复用 bootstrap 已核验加载的 gold_launch 模块（allowlist + git 锚 + 可信加载）；
    producer 自身经 launcher 加载，故 sys.modules['gold_launch'] 必为已验证字节模块——未绑定即 fail-closed。"""
    gl = sys.modules.get("gold_launch")
    if gl is None:
        sys.exit("PRODUCER_LAUNCHER_NOT_BOUND: run via bootstrap")
    return gl


def _anchor_and_load(logical: str, entries: dict):
    """P27-P0-3: 经 launcher 的 allowlist + git HEAD 锚 + 可信加载执行工具（协调篡改 manifest+工具文件无法通过）。"""
    gl = _gold_launch()
    entry = entries.get(logical)
    if entry is None:
        sys.exit(f"TRUST_CHAIN_NOT_FROZEN: {logical} (entry missing)")
    gl._git_anchor_check(logical, entry, REPO)
    return gl._trusted_one(logical, entry, REPO, "TRUST_CHAIN_NOT_FROZEN")


def _read_validated(gd: Path, logicals: list[str]) -> dict[str, bytes]:
    """P27-P0-4: 按冻结条目单次读取+本地 digest 核验，返回 validated 映射；
    所有解析/派生/冻结只消费该映射（verify→use 窗口闭合）。"""
    manifest = json.loads((gd / "gold_manifest.json").read_bytes().decode("utf-8"))
    entries = manifest.get("entries", {})
    validated: dict[str, bytes] = {}
    for logical in logicals:
        entry = entries.get(logical)
        if entry is None:
            sys.exit(f"PRODUCER_INPUT_NOT_FROZEN: {logical}")
        path = Path(entry["path"])
        path = path.resolve() if path.is_absolute() else (REPO / path).resolve()
        if not path.exists():
            sys.exit(f"PRODUCER_INPUT_NOT_FROZEN: {logical} (file missing)")
        raw = path.read_bytes()
        if _strategy_digest(raw, entry["strategy"]) != entry["sha256"]:
            sys.exit(f"PRODUCER_INPUT_DRIFT: {logical}")
        validated[logical] = raw
    return validated


def _main_impl(gd: Path, argv: list[str]) -> None:
    """P27-P0-3/P0-4/P0-5: Task 12 盲审轮次编排——工具经 allowlist+git 锚可信加载；
    r2/r3 derive 输入从 validated 字节解析；全部产物经 freeze_prevalidated 单事务原子发布
    （被验证字节 == 被冻结字节 == 落盘字节）。"""
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["publish", "finalize", "build-round", "bv-publish", "bv-finalize", "c-freeze"])
    parser.add_argument("--round", type=int, default=None)
    args = parser.parse_args(argv)

    manifest = json.loads((gd / "gold_manifest.json").read_bytes().decode("utf-8"))
    entries = manifest.get("entries", {})
    gv = _anchor_and_load("gold_validate_py", entries)
    bpub = _anchor_and_load("b_workspace_publisher_py", entries)
    builder = _anchor_and_load("gold_blind_packet_builder_py", entries)
    mapper = _anchor_and_load("gold_unblind_mapper_py", entries)
    ra = _anchor_and_load("gold_read_access_py", entries)

    def _freeze(items: dict[str, tuple[Path, str, str, bytes]]) -> None:
        """P28-中优1: 与 Task 11 共用 staging/journal 发布器——单事务原子发布目标 + 追加 manifest。"""
        gv.freeze_prevalidated(gd / "gold_manifest.json", items)

    def _pub_read(key: str) -> str:
        """P28-中优1: r2/r3 语料读取落到传入 gd 的 publisher 日志（不写死真实 PG）；
        该日志在全部轮次读取完成后由 c-freeze 单次读取+冻结。"""
        return ra.read_corpus(key, role="publisher", log_path=gd / "gold_access_log_publisher.jsonl")

    if args.command == "publish":
        r = args.round
        if r is None:
            sys.exit("BLIND_ROUND_MISSING: publish requires --round")
        bpub.publish_to_b_workspace(gd / f"BLIND_PACKET_RECEIPT_r{r}.json", gd / f"gold_blind_review_packet_r{r}.jsonl",
                                    gd / "gold_b_label_template.jsonl", gd / "gold_item_definitions.json", gd / f"b_workspace_r{r}")
        print(f"round {r}: B workspace published (await human labels)")
        return

    if args.command == "finalize":
        r = args.round
        if r is None:
            sys.exit("BLIND_ROUND_MISSING: finalize requires --round")
        packet_path = gd / f"gold_blind_review_packet_r{r}.jsonl"
        pr_path = gd / f"BLIND_PACKET_RECEIPT_r{r}.json"
        types_path = gd / f"gold_blind_packet_types_r{r}.json"
        ws = gd / f"b_workspace_r{r}"
        labels_path = ws / f"gold_b_labels_r{r}.jsonl"
        pg_labels = gd / f"gold_b_labels_r{r}.jsonl"
        receipt_out = gd / f"B_LABEL_RECEIPT_r{r}.json"
        um_path = gd / f"gold_blind_unblind_map_r{r}.json"
        # workspace 精确集合校验 → schema/coverage 校验 → canonical JSONL 原子发布 PG labels → receipt 最后发布；
        # P29-P0-1/P0-2: labels/packet/receipt/类型 sidecar 各恰好读取一次，返回这几份字节供解盲与冻结
        # （label receipt 已绑定 packet receipt 的 types_sha256，解盲侧不再出现 TYPES_SHA_MISMATCH 假阴）
        res = bpub.verify_and_publish_b_label_receipt(labels_path, gd / "gold_b_label_template.jsonl", packet_path,
                                                      pr_path, r, receipt_out, ws, pg_labels_path=pg_labels,
                                                      types_path=types_path)
        # 解盲（仅在 receipt 发布后）：派生只消费 publisher 返回的同一份字节，map 字节在内存成形
        um = mapper.build_unblind_map(r, res["packet"], res["labels"], res["types"],
                                      json.loads(res["receipt"].decode("utf-8")))
        um_raw = mapper.unblind_map_bytes(um)
        # 单事务五件套：labels/receipt/unblind map 与 r2/r3 的 packet/types/receipt 同契约（被验证字节 == 被冻结字节）
        _freeze({
            f"gold_b_labels_r{r}": (pg_labels, "jsonl_canonical", _strategy_digest(res["labels"], "jsonl_canonical"), res["labels"]),
            f"B_LABEL_RECEIPT_r{r}": (receipt_out, "json_canonical", _strategy_digest(res["receipt"], "json_canonical"), res["receipt"]),
            f"gold_blind_unblind_map_r{r}": (um_path, "json_canonical", _strategy_digest(um_raw, "json_canonical"), um_raw),
        })
        print(f"round {r} five-piece set frozen")
        return

    if args.command == "build-round":
        r = args.round
        if r not in (2, 3):
            sys.exit(f"BLIND_ROUND_INVALID: build-round expects --round 2|3, got {r}")
        # P0-4: r2/r3 controls 只能来自 r1 已确认 positive（um1 从 validated 字节解析）
        um1 = json.loads(_read_validated(gd, ["gold_blind_unblind_map_r1"])["gold_blind_unblind_map_r1"].decode("utf-8"))
        confirmed = [(e["item_id"], e["canonical_key"]) for e in um1["map"].values()
                     if e["proposal_type"] == "positive_proposal" and e["derived"] == "confirmed"]
        items: dict[str, tuple[Path, str, str, bytes]] = {}
        if r == 2:
            if not builder.check_r2_trigger(um1):
                print("round 2 not triggered (r1-only)")
                return
            # P27-P0-4: snapshot/sample 从 validated 字节解析（不再循环内重读磁盘）
            v2 = _read_validated(gd, ["gold_proposals_snapshot", "gold_hn_qc_sample_list"])
            snapshot = json.loads(v2["gold_proposals_snapshot"].decode("utf-8"))
            sample = json.loads(v2["gold_hn_qc_sample_list"].decode("utf-8"))
            sampled_keys = {item_id: set(keys) for item_id, keys in sample["sampled"].items()}
            not_sampled: dict[str, list] = {}
            stripped: dict[str, dict] = {}
            for item_id, item in snapshot["items"].items():
                ns = [h["canonical_key"] for h in item.get("hard_negatives", []) if h["canonical_key"] not in sampled_keys.get(item_id, set())]
                if ns:
                    not_sampled[item_id] = ns
                    stripped[item_id] = {"positives": [], "hard_negatives": [{"canonical_key": k} for k in ns]}
            packet, types = builder.build_packet(round_num=2, proposals=stripped, sampled_hn={k: v for k, v in not_sampled.items() if v},
                                                 confirmed_positives=confirmed, seed=20260815, trigger_condition_met=True,
                                                 read_corpus=_pub_read)
        else:
            repl_path = gd / "gold_hn_replacement_map.json"
            if not repl_path.exists():
                print("round 3 not triggered (no replacement map)")
                return
            # P28-P0-3: replacement map freeze-before-use——单次读取人工文件 → parse_r3_replacements(raw)
            # 校验（fail-closed）→ freeze_prevalidated 以同一份字节冻结 → 之后只消费该 raw（无 verify→reopen 窗口）
            repl_raw = repl_path.read_bytes()
            replacements = builder.parse_r3_replacements(repl_raw)
            items["gold_hn_replacement_map"] = (repl_path, "json_canonical",
                                               _strategy_digest(repl_raw, "json_canonical"), repl_raw)
            # P27-P0-4: um2 从 validated 字节解析
            um2 = json.loads(_read_validated(gd, ["gold_blind_unblind_map_r2"])["gold_blind_unblind_map_r2"].decode("utf-8"))
            if not builder.check_r3_trigger(um2, replacements):
                print("round 3 not triggered (trigger condition unmet)")
                return
            sampled_hn: dict[str, list] = {}
            stripped = {}
            for _orig_ref, repl in replacements.items():
                repl_item_id, _, repl_key = repl["replacement_ref"].partition("@")
                sampled_hn.setdefault(repl_item_id, []).append(repl_key)
            for item_id, keys in sampled_hn.items():
                stripped[item_id] = {"positives": [], "hard_negatives": [{"canonical_key": k} for k in keys]}
            packet, types = builder.build_packet(round_num=3, proposals=stripped, sampled_hn={k: v for k, v in sampled_hn.items() if v},
                                                 confirmed_positives=confirmed, seed=20260815, trigger_condition_met=True,
                                                 read_corpus=_pub_read)
        # P28-中优1: packet/类型 sidecar/receipt 在内存成形为字节，receipt 由同一份字节派生，
        # 与 r3 的 replacement map 同批经单次 freeze_prevalidated 事务原子发布（被验证字节 == 被冻结字节）
        packet_path = gd / f"gold_blind_review_packet_r{r}.jsonl"
        types_path = gd / f"gold_blind_packet_types_r{r}.json"
        receipt_path = gd / f"BLIND_PACKET_RECEIPT_r{r}.json"
        packet_raw = builder.packet_bytes(packet)
        types_raw = builder.types_sidecar_bytes(packet_raw, types, r)
        rec = builder.packet_receipt_from_bytes(packet_raw, types_raw)
        rec["round"] = r
        rec_raw = builder.receipt_bytes(rec)
        items.update({
            f"gold_blind_review_packet_r{r}": (packet_path, "jsonl_canonical", _strategy_digest(packet_raw, "jsonl_canonical"), packet_raw),
            f"gold_blind_packet_types_r{r}": (types_path, "json_canonical", _strategy_digest(types_raw, "json_canonical"), types_raw),
            f"BLIND_PACKET_RECEIPT_r{r}": (receipt_path, "json_canonical", _strategy_digest(rec_raw, "json_canonical"), rec_raw),
        })
        _freeze(items)
        print(f"round {r} packet + receipt frozen (trigger met)")
        return

    if args.command == "bv-publish":
        bpub.publish_to_bv_workspace(gd / "B_VERIFICATION_PACKET_RECEIPT.json", gd / "gold_b_verification_packet.jsonl",
                                     gd / "gold_b_label_template.jsonl", gd / "gold_item_definitions.json", gd / "b_workspace_verification")
        print("B verification workspace published (await human labels)")
        return

    if args.command == "bv-finalize":
        ws = gd / "b_workspace_verification"
        bv_labels = ws / "gold_b_verification_labels.jsonl"
        pg_bv = gd / "gold_b_verification_labels.jsonl"
        # P28-P0-4: publisher 单次读取 workspace labels → 共用 validate_bv_labels 完整校验 →
        # canonical JSONL 原子发布 PG labels → 返回已发布字节；冻结的正是这份字节（不再校验后重读）
        bv_raw = bpub.verify_and_publish_bv_label_receipt(bv_labels, gd / "gold_b_verification_packet.jsonl",
                                                          gd / "B_VERIFICATION_PACKET_RECEIPT.json", ws, pg_labels_path=pg_bv)
        _freeze({"gold_b_verification_labels": (pg_bv, "jsonl_canonical",
                                                _strategy_digest(bv_raw, "jsonl_canonical"), bv_raw)})
        print("B verification labels frozen")
        return

    # c-freeze
    entries_now = json.loads((gd / "gold_manifest.json").read_bytes().decode("utf-8")).get("entries", {})
    items = {}
    msg = "no C adjudication produced (skip freeze)"
    c_path = gd / "gold_c_adjudication.jsonl"
    if c_path.exists():
        c_raw = c_path.read_bytes()
        # P28-P0-5/P29-中优: 单次读取 → 共用 load_c_adjudication 完整校验（目标字段齐全 + 重复 pair +
        # 四态枚举 + rationale 非空 + 裁决目标属于待裁决集合，全部 fail-closed）→ 同一份字节
        # freeze_prevalidated（非法裁决在写入前退出，manifest 字节不变）
        um_logicals = sorted(k for k in entries_now if k.startswith("gold_blind_unblind_map_r"))
        um_maps = [json.loads(v.decode("utf-8")) for v in _read_validated(gd, um_logicals).values()]
        gv.load_c_adjudication(gd, validated={"gold_c_adjudication": c_raw},
                               pending_keys=gv.pending_c_adjudication_keys(um_maps))
        items["gold_c_adjudication"] = (c_path, "jsonl_canonical", _strategy_digest(c_raw, "jsonl_canonical"), c_raw)
        msg = "C adjudication frozen"
    # P28-中优1: publisher 访问日志在全部轮次语料读取完成后（r1/BV 见 Task 11，r2/r3 见 build-round）
    # 于此单次读取并冻结——append-only 下唯一一次冻结，覆盖全部读取记录（冻结前日志仍可累积）
    pub_path = gd / "gold_access_log_publisher.jsonl"
    if "gold_access_log_publisher" not in entries_now and pub_path.exists():
        pub_raw = pub_path.read_bytes()
        items["gold_access_log_publisher"] = (pub_path, "jsonl_canonical", _strategy_digest(pub_raw, "jsonl_canonical"), pub_raw)
    if items:
        _freeze(items)
    print(f"{msg}; publisher access log frozen")
    return


if __name__ == "__main__":
    # P27-P0-3: 直接执行已禁用——生产入口统一走外部 bootstrap：
    # python -c "$BOOTSTRAP" gold_blind_round_py --gold-dir docs/phase9a/gold <command> [--round N]
    sys.exit("DIRECT_EXECUTION_DISABLED: use bootstrap gold_blind_round_py <command> [--round N]")
```

**冻结 producer + Commit（P27-P0-3 git 锚前提：先提交后 bootstrap 运行）：**
```python
import sys
from pathlib import Path
sys.path.insert(0, "docs/phase8/marriage-capability")
sys.path.insert(0, "docs/phase9a/retrieval")
import phase9a_manifest as pm
PG = Path("docs/phase9a/gold")
pm.freeze(PG / "gold_manifest.json", {"gold_blind_round_py": (PG / "gold_blind_round.py", "git_canonical_lf")})
print("blind-round producer frozen")
```
```powershell
git add -- docs/phase9a/gold/gold_blind_round.py docs/phase9a/gold/gold_manifest.json
git diff --cached --name-only
git commit -m "feat(phase9a-gold): blind-round orchestration producer persisted + frozen (git anchor prerequisite)"
```

- [ ] **Step 2: r1 完整命令链（bootstrap publish → 人工打标 → bootstrap finalize → commit）**

Run（P26-P0-2/P27-P0-3：单一自包含 invocation；经 bootstrap → launcher → 冻结字节 gold_blind_round 发布 r1 B workspace）：
```powershell
$BOOTSTRAP = @'
import hashlib,json,subprocess,sys,types
from pathlib import Path
t=subprocess.run(['git','rev-parse','--show-toplevel'],capture_output=True,text=True)
if t.returncode!=0 or not t.stdout.strip():
    raise SystemExit('BOOTSTRAP_REPO_ROOT_UNRESOLVED')
R=Path(t.stdout.strip()).resolve()
argv=sys.argv[1:]
gi=(argv.index('--gold-dir') if '--gold-dir' in argv else None)
gd=(Path(argv[gi+1]) if gi is not None else R/'docs/phase9a/gold')
m=json.loads((gd/'gold_manifest.json').read_bytes())
e=m['entries']['gold_launch_py']
if e['strategy']!='git_canonical_lf':
    raise SystemExit('BOOTSTRAP_LAUNCHER_STRATEGY_UNEXPECTED')
p=Path(e['path'])
p=(p.resolve() if p.is_absolute() else (R/p).resolve())
b=p.read_bytes()
d=hashlib.sha256(b.replace(b'\r\n',b'\n')).hexdigest()
g=subprocess.run(['git','-C',str(R),'show','HEAD:docs/phase9a/gold/gold_launch.py'],capture_output=True)
if g.returncode!=0 or not g.stdout:
    raise SystemExit('BOOTSTRAP_GIT_ANCHOR_UNAVAILABLE')
a=hashlib.sha256(g.stdout.replace(b'\r\n',b'\n')).hexdigest()
if d!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_GIT_DRIFT')
if e['sha256']!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_SHA_MISMATCH')
mod=types.ModuleType('gold_launch')
mod.__file__=str(p)
sys.modules['gold_launch']=mod
exec(compile(b,str(p),'exec'),mod.__dict__)
mod.bootstrap_main(argv)
'@
$out = & .venv/Scripts/python.exe -c $BOOTSTRAP gold_blind_round_py --gold-dir docs/phase9a/gold publish --round 1 2>&1
if ($LASTEXITCODE -ne 0 -or "$out" -notmatch 'round 1: B workspace published') { throw "bootstrap run failed: $out" }
```
Expected: 无 throw（即 `round 1: B workspace published (await human labels)`）。

**⏸ 暂停点（人工主体）：** curator_B 在 `docs/phase9a/gold/b_workspace_r1/` 内按 `gold_b_label_template.jsonl` 对每行四态打标（relevant/partially_relevant/irrelevant/uncertain + note 必填），写回同路径 `gold_b_labels_r1.jsonl`。**未完成前不得执行 finalize**。

Run（P26-P0-2/P27-P0-3：人工回标后，经 bootstrap 执行校验发布 receipt → 解盲 → 冻结五件套）：
```powershell
$BOOTSTRAP = @'
import hashlib,json,subprocess,sys,types
from pathlib import Path
t=subprocess.run(['git','rev-parse','--show-toplevel'],capture_output=True,text=True)
if t.returncode!=0 or not t.stdout.strip():
    raise SystemExit('BOOTSTRAP_REPO_ROOT_UNRESOLVED')
R=Path(t.stdout.strip()).resolve()
argv=sys.argv[1:]
gi=(argv.index('--gold-dir') if '--gold-dir' in argv else None)
gd=(Path(argv[gi+1]) if gi is not None else R/'docs/phase9a/gold')
m=json.loads((gd/'gold_manifest.json').read_bytes())
e=m['entries']['gold_launch_py']
if e['strategy']!='git_canonical_lf':
    raise SystemExit('BOOTSTRAP_LAUNCHER_STRATEGY_UNEXPECTED')
p=Path(e['path'])
p=(p.resolve() if p.is_absolute() else (R/p).resolve())
b=p.read_bytes()
d=hashlib.sha256(b.replace(b'\r\n',b'\n')).hexdigest()
g=subprocess.run(['git','-C',str(R),'show','HEAD:docs/phase9a/gold/gold_launch.py'],capture_output=True)
if g.returncode!=0 or not g.stdout:
    raise SystemExit('BOOTSTRAP_GIT_ANCHOR_UNAVAILABLE')
a=hashlib.sha256(g.stdout.replace(b'\r\n',b'\n')).hexdigest()
if d!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_GIT_DRIFT')
if e['sha256']!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_SHA_MISMATCH')
mod=types.ModuleType('gold_launch')
mod.__file__=str(p)
sys.modules['gold_launch']=mod
exec(compile(b,str(p),'exec'),mod.__dict__)
mod.bootstrap_main(argv)
'@
$out = & .venv/Scripts/python.exe -c $BOOTSTRAP gold_blind_round_py --gold-dir docs/phase9a/gold finalize --round 1 2>&1
if ($LASTEXITCODE -ne 0 -or "$out" -notmatch 'round 1 five-piece set frozen') { throw "bootstrap run failed: $out" }
```
Expected: 无 throw（即 `round 1 five-piece set frozen`）。

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldBlindReview -q`
Expected: PASS。
```powershell
git add -- docs/phase9a/gold/gold_manifest.json docs/phase9a/gold/gold_b_labels_r1.jsonl docs/phase9a/gold/B_LABEL_RECEIPT_r1.json docs/phase9a/gold/gold_blind_unblind_map_r1.json tests/test_phase9a_gold.py
git diff --cached --name-only
git commit -m "feat(phase9a-gold): r1 blind review five-piece set frozen (labels+receipt+unblind map)"
```

- [ ] **Step 3: r2/r3 条件分支（经 bootstrap 持久化 producer；不触发则跳过并在 commit 信息记录 r1-only）**

前置：r2/r3 的 derive 输入（snapshot/sample/um1/um2/replacement map）全部由 `gold_blind_round.py build-round` 经 `_read_validated` 单次读取+核验后解析（P27-P0-4）；`confirmed_positives` 只能从 r1 unblind map 中 `proposal_type == "positive_proposal"` 且 `derived == "confirmed"` 的条目推导。**P28-中优2：r3 replacement map 先单次读取人工文件 → `builder.parse_r3_replacements(raw)` fail-closed 校验 → 以同一份字节 `freeze_prevalidated` → 之后只消费该 raw（无 verify→reopen 窗口）；r2/r3 packet/类型 sidecar/receipt 在内存成形为字节，receipt 由同一份字节派生，与 replacement map 同批经单次 `freeze_prevalidated` 事务原子发布（被验证字节 == 被冻结字节 == 落盘字节，与 r1 同契约）。**

**r2（触发则构建盲审包 → 发布 → 人工打标 → finalize → commit）：**

Run（P26-P0-2/P27-P0-3：bootstrap build-round --round 2；触发不满足输出 `round 2 not triggered (r1-only)` 并跳过）：
```powershell
$BOOTSTRAP = @'
import hashlib,json,subprocess,sys,types
from pathlib import Path
t=subprocess.run(['git','rev-parse','--show-toplevel'],capture_output=True,text=True)
if t.returncode!=0 or not t.stdout.strip():
    raise SystemExit('BOOTSTRAP_REPO_ROOT_UNRESOLVED')
R=Path(t.stdout.strip()).resolve()
argv=sys.argv[1:]
gi=(argv.index('--gold-dir') if '--gold-dir' in argv else None)
gd=(Path(argv[gi+1]) if gi is not None else R/'docs/phase9a/gold')
m=json.loads((gd/'gold_manifest.json').read_bytes())
e=m['entries']['gold_launch_py']
if e['strategy']!='git_canonical_lf':
    raise SystemExit('BOOTSTRAP_LAUNCHER_STRATEGY_UNEXPECTED')
p=Path(e['path'])
p=(p.resolve() if p.is_absolute() else (R/p).resolve())
b=p.read_bytes()
d=hashlib.sha256(b.replace(b'\r\n',b'\n')).hexdigest()
g=subprocess.run(['git','-C',str(R),'show','HEAD:docs/phase9a/gold/gold_launch.py'],capture_output=True)
if g.returncode!=0 or not g.stdout:
    raise SystemExit('BOOTSTRAP_GIT_ANCHOR_UNAVAILABLE')
a=hashlib.sha256(g.stdout.replace(b'\r\n',b'\n')).hexdigest()
if d!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_GIT_DRIFT')
if e['sha256']!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_SHA_MISMATCH')
mod=types.ModuleType('gold_launch')
mod.__file__=str(p)
sys.modules['gold_launch']=mod
exec(compile(b,str(p),'exec'),mod.__dict__)
mod.bootstrap_main(argv)
'@
$out = & .venv/Scripts/python.exe -c $BOOTSTRAP gold_blind_round_py --gold-dir docs/phase9a/gold build-round --round 2 2>&1
if ($LASTEXITCODE -ne 0 -or "$out" -notmatch 'round 2 (packet|not triggered)') { throw "bootstrap run failed: $out" }
```
Expected: 无 throw（`round 2 packet + receipt frozen (trigger met)` 或 `round 2 not triggered (r1-only)`）。

若 r2 触发：重复 Step 2 的 publish/finalize 命令链，将 `--round 1` 换为 `--round 2`（bootstrap publish --round 2 → ⏸ 人工在 b_workspace_r2 打标 → bootstrap finalize --round 2），随后单独 commit r2 五件套。

**r3（先人工写 replacement map，再触发构建）：**

前置（人工/策展人）：写入/更新 `docs/phase9a/gold/gold_hn_replacement_map.json`（**P28-P0-3 freeze-before-use 单次读取**：build-round 内部单次 `read_bytes()` 人工文件 → `parse_r3_replacements(raw)` fail-closed 校验 → 以同一份字节 `freeze_prevalidated`（与 packet/types/receipt 同批事务）→ 之后只消费该 raw，再从 validated 字节解析 um2 构建；无 verify→reopen 窗口）。

Run（P26-P0-2/P27-P0-3/P0-7：bootstrap build-round --round 3；无 replacement map 或触发不满足则跳过）：
```powershell
$BOOTSTRAP = @'
import hashlib,json,subprocess,sys,types
from pathlib import Path
t=subprocess.run(['git','rev-parse','--show-toplevel'],capture_output=True,text=True)
if t.returncode!=0 or not t.stdout.strip():
    raise SystemExit('BOOTSTRAP_REPO_ROOT_UNRESOLVED')
R=Path(t.stdout.strip()).resolve()
argv=sys.argv[1:]
gi=(argv.index('--gold-dir') if '--gold-dir' in argv else None)
gd=(Path(argv[gi+1]) if gi is not None else R/'docs/phase9a/gold')
m=json.loads((gd/'gold_manifest.json').read_bytes())
e=m['entries']['gold_launch_py']
if e['strategy']!='git_canonical_lf':
    raise SystemExit('BOOTSTRAP_LAUNCHER_STRATEGY_UNEXPECTED')
p=Path(e['path'])
p=(p.resolve() if p.is_absolute() else (R/p).resolve())
b=p.read_bytes()
d=hashlib.sha256(b.replace(b'\r\n',b'\n')).hexdigest()
g=subprocess.run(['git','-C',str(R),'show','HEAD:docs/phase9a/gold/gold_launch.py'],capture_output=True)
if g.returncode!=0 or not g.stdout:
    raise SystemExit('BOOTSTRAP_GIT_ANCHOR_UNAVAILABLE')
a=hashlib.sha256(g.stdout.replace(b'\r\n',b'\n')).hexdigest()
if d!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_GIT_DRIFT')
if e['sha256']!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_SHA_MISMATCH')
mod=types.ModuleType('gold_launch')
mod.__file__=str(p)
sys.modules['gold_launch']=mod
exec(compile(b,str(p),'exec'),mod.__dict__)
mod.bootstrap_main(argv)
'@
$out = & .venv/Scripts/python.exe -c $BOOTSTRAP gold_blind_round_py --gold-dir docs/phase9a/gold build-round --round 3 2>&1
if ($LASTEXITCODE -ne 0 -or "$out" -notmatch 'round 3 (packet|not triggered)') { throw "bootstrap run failed: $out" }
```
Expected: 无 throw（`round 3 packet + receipt frozen (trigger met)` 或 `round 3 not triggered (...)`）。

若 r3 触发：重复 Step 2 的 publish/finalize 命令链，将 `--round 1` 换为 `--round 3`，随后单独 commit r3 五件套。

每产生一轮，立即单独 commit 该轮五件套（模板，N 替换为实际轮号）：
```powershell
git add -- docs/phase9a/gold/gold_manifest.json docs/phase9a/gold/gold_blind_review_packet_rN.jsonl docs/phase9a/gold/gold_blind_packet_types_rN.json docs/phase9a/gold/BLIND_PACKET_RECEIPT_rN.json docs/phase9a/gold/gold_b_labels_rN.jsonl docs/phase9a/gold/B_LABEL_RECEIPT_rN.json docs/phase9a/gold/gold_blind_unblind_map_rN.json
git diff --cached --name-only
git commit -m "feat(phase9a-gold): rN blind review five-piece set frozen"
```
（r3 轮另需 `git add -- docs/phase9a/gold/gold_hn_replacement_map.json`；build-round 已将其 freeze 进 manifest。）

- [ ] **Step 4: B verification labels（经 bootstrap；独立 B verification workspace）**

Run（P26-P0-2/P27-P0-3：bootstrap bv-publish 发布独立 B verification workspace）：
```powershell
$BOOTSTRAP = @'
import hashlib,json,subprocess,sys,types
from pathlib import Path
t=subprocess.run(['git','rev-parse','--show-toplevel'],capture_output=True,text=True)
if t.returncode!=0 or not t.stdout.strip():
    raise SystemExit('BOOTSTRAP_REPO_ROOT_UNRESOLVED')
R=Path(t.stdout.strip()).resolve()
argv=sys.argv[1:]
gi=(argv.index('--gold-dir') if '--gold-dir' in argv else None)
gd=(Path(argv[gi+1]) if gi is not None else R/'docs/phase9a/gold')
m=json.loads((gd/'gold_manifest.json').read_bytes())
e=m['entries']['gold_launch_py']
if e['strategy']!='git_canonical_lf':
    raise SystemExit('BOOTSTRAP_LAUNCHER_STRATEGY_UNEXPECTED')
p=Path(e['path'])
p=(p.resolve() if p.is_absolute() else (R/p).resolve())
b=p.read_bytes()
d=hashlib.sha256(b.replace(b'\r\n',b'\n')).hexdigest()
g=subprocess.run(['git','-C',str(R),'show','HEAD:docs/phase9a/gold/gold_launch.py'],capture_output=True)
if g.returncode!=0 or not g.stdout:
    raise SystemExit('BOOTSTRAP_GIT_ANCHOR_UNAVAILABLE')
a=hashlib.sha256(g.stdout.replace(b'\r\n',b'\n')).hexdigest()
if d!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_GIT_DRIFT')
if e['sha256']!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_SHA_MISMATCH')
mod=types.ModuleType('gold_launch')
mod.__file__=str(p)
sys.modules['gold_launch']=mod
exec(compile(b,str(p),'exec'),mod.__dict__)
mod.bootstrap_main(argv)
'@
$out = & .venv/Scripts/python.exe -c $BOOTSTRAP gold_blind_round_py --gold-dir docs/phase9a/gold bv-publish 2>&1
if ($LASTEXITCODE -ne 0 -or "$out" -notmatch 'B verification workspace published') { throw "bootstrap run failed: $out" }
```
Expected: 无 throw（即 `B verification workspace published (await human labels)`）。

**⏸ 暂停点（人工主体）：** B verification curator 在 `docs/phase9a/gold/b_workspace_verification/` 内按 `gold_b_label_template.jsonl` 填写 `gold_b_verification_labels.jsonl`（四态 + note + evidence_quote），写回同路径。

Run（人工回标后校验并冻结；P0-5 独立 workspace 精确文件集合校验）：
```powershell
$BOOTSTRAP = @'
import hashlib,json,subprocess,sys,types
from pathlib import Path
t=subprocess.run(['git','rev-parse','--show-toplevel'],capture_output=True,text=True)
if t.returncode!=0 or not t.stdout.strip():
    raise SystemExit('BOOTSTRAP_REPO_ROOT_UNRESOLVED')
R=Path(t.stdout.strip()).resolve()
argv=sys.argv[1:]
gi=(argv.index('--gold-dir') if '--gold-dir' in argv else None)
gd=(Path(argv[gi+1]) if gi is not None else R/'docs/phase9a/gold')
m=json.loads((gd/'gold_manifest.json').read_bytes())
e=m['entries']['gold_launch_py']
if e['strategy']!='git_canonical_lf':
    raise SystemExit('BOOTSTRAP_LAUNCHER_STRATEGY_UNEXPECTED')
p=Path(e['path'])
p=(p.resolve() if p.is_absolute() else (R/p).resolve())
b=p.read_bytes()
d=hashlib.sha256(b.replace(b'\r\n',b'\n')).hexdigest()
g=subprocess.run(['git','-C',str(R),'show','HEAD:docs/phase9a/gold/gold_launch.py'],capture_output=True)
if g.returncode!=0 or not g.stdout:
    raise SystemExit('BOOTSTRAP_GIT_ANCHOR_UNAVAILABLE')
a=hashlib.sha256(g.stdout.replace(b'\r\n',b'\n')).hexdigest()
if d!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_GIT_DRIFT')
if e['sha256']!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_SHA_MISMATCH')
mod=types.ModuleType('gold_launch')
mod.__file__=str(p)
sys.modules['gold_launch']=mod
exec(compile(b,str(p),'exec'),mod.__dict__)
mod.bootstrap_main(argv)
'@
$out = & .venv/Scripts/python.exe -c $BOOTSTRAP gold_blind_round_py --gold-dir docs/phase9a/gold bv-finalize 2>&1
if ($LASTEXITCODE -ne 0 -or "$out" -notmatch 'B verification labels frozen') { throw "bootstrap run failed: $out" }
```
Expected: 无 throw（即 `B verification labels frozen`）。
```powershell
git add -- docs/phase9a/gold/gold_manifest.json docs/phase9a/gold/gold_b_verification_labels.jsonl
git diff --cached --name-only
git commit -m "feat(phase9a-gold): B verification labels frozen"
```

- [ ] **Step 5: C adjudication 冻结（如产生；经 bootstrap c-freeze）**

Run（P26-P0-2/P27-P0-3：无 C 裁决则输出 `no C adjudication produced (skip freeze)` 并跳过）：
```powershell
$BOOTSTRAP = @'
import hashlib,json,subprocess,sys,types
from pathlib import Path
t=subprocess.run(['git','rev-parse','--show-toplevel'],capture_output=True,text=True)
if t.returncode!=0 or not t.stdout.strip():
    raise SystemExit('BOOTSTRAP_REPO_ROOT_UNRESOLVED')
R=Path(t.stdout.strip()).resolve()
argv=sys.argv[1:]
gi=(argv.index('--gold-dir') if '--gold-dir' in argv else None)
gd=(Path(argv[gi+1]) if gi is not None else R/'docs/phase9a/gold')
m=json.loads((gd/'gold_manifest.json').read_bytes())
e=m['entries']['gold_launch_py']
if e['strategy']!='git_canonical_lf':
    raise SystemExit('BOOTSTRAP_LAUNCHER_STRATEGY_UNEXPECTED')
p=Path(e['path'])
p=(p.resolve() if p.is_absolute() else (R/p).resolve())
b=p.read_bytes()
d=hashlib.sha256(b.replace(b'\r\n',b'\n')).hexdigest()
g=subprocess.run(['git','-C',str(R),'show','HEAD:docs/phase9a/gold/gold_launch.py'],capture_output=True)
if g.returncode!=0 or not g.stdout:
    raise SystemExit('BOOTSTRAP_GIT_ANCHOR_UNAVAILABLE')
a=hashlib.sha256(g.stdout.replace(b'\r\n',b'\n')).hexdigest()
if d!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_GIT_DRIFT')
if e['sha256']!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_SHA_MISMATCH')
mod=types.ModuleType('gold_launch')
mod.__file__=str(p)
sys.modules['gold_launch']=mod
exec(compile(b,str(p),'exec'),mod.__dict__)
mod.bootstrap_main(argv)
'@
$out = & .venv/Scripts/python.exe -c $BOOTSTRAP gold_blind_round_py --gold-dir docs/phase9a/gold c-freeze 2>&1
if ($LASTEXITCODE -ne 0 -or "$out" -notmatch 'publisher access log frozen') { throw "bootstrap run failed: $out" }
```
Expected: 无 throw（`C adjudication frozen; publisher access log frozen` 或 `no C adjudication produced (skip freeze); publisher access log frozen`）。**P28-中优1：publisher 访问日志（r1/BV 见 Task 11，r2/r3 见 build-round 的追加）在此单次读取并冻结——append-only 下唯一一次冻结，覆盖全部轮次语料读取记录。**
```powershell
# 若产生 C 裁决：
git add -- docs/phase9a/gold/gold_manifest.json docs/phase9a/gold/gold_c_adjudication.jsonl docs/phase9a/gold/gold_access_log_publisher.jsonl
# 若无 C 裁决（仅 publisher 访问日志）：
# git add -- docs/phase9a/gold/gold_manifest.json docs/phase9a/gold/gold_access_log_publisher.jsonl
git diff --cached --name-only
git commit -m "feat(phase9a-gold): C adjudication + publisher access log frozen"
```

---

## Task 13: finalize + reconcile + guard 验证

**Files:**
- Create: `docs/phase9a/gold/gold_v1.json`
- Create: `docs/phase9a/gold/gold_acquisition_log.jsonl`（合并 A/B/C 轨迹）
- Create: `docs/phase9a/gold/gold_search_results.jsonl`（合并 A + B verification）
- Create: `docs/phase9a/gold/gold_access_log.jsonl`（合并 A + publisher）
- Create: `docs/phase9a/gold/GOLD_CLOSURE.md`
- Create: `docs/phase9a/gold/GOLD_RECEIPT.json`
- Modify: `docs/phase9a/gold/gold_manifest.json`（sealed）
- Test: `tests/test_phase9a_gold.py`

**A/B 结果机械合并规则（唯一实现 = Task 9 `derive_final_items`，含 not_sampled 语义）：**
- 正例 confirmed：A proposal + B relevant → positives resolution=confirmed
- 正例分歧：A proposal + B 非 relevant → 查 C adjudication（完整四态，spec v1.8 状态机）：C=relevant → third_party_adjudicated；C=irrelevant → pair 闭合拒绝，锚定优先（有其他 confirmed positives → anchored，否则 BLOCKED_ACQUISITION + C_ADJUDICATED_REJECTED）；C=partial/uncertain → 完整性优先，无条件 BLOCKED_ACQUISITION + C_ADJUDICATION_INCONCLUSIVE；无 C 裁决 → 完整性优先，无条件 BLOCKED + C_MISSING（多 pair 优先级 INCONCLUSIVE > MISSING > HN > REJECTED）
- HN confirmed：派生 confirmed → b_reviewed=true, b_review_result=confirmed
- HN rejected/uncertain → BLOCKED_HARD_NEGATIVE_ACQUISITION（replacement 仅一次机会，走 r3；已被 confirmed replacement 闭合的 HN 不再构成阻塞证据）
- HN 未抽中且无派生 → b_reviewed=false, b_review_result=not_sampled，**不阻塞 GOLD_READY**
- no_positive：B verification 全 irrelevant → no_relevant_document_found_under_frozen_plan；否则 BLOCKED

**最终 artifact 命名与 spec v1.8 一致：**
- `gold_v1.json`
- `gold_acquisition_log.jsonl`
- `gold_search_results.jsonl`
- `gold_access_log.jsonl`
- `GOLD_CLOSURE.md`
- `GOLD_RECEIPT.json`

**GOLD_RECEIPT artifact 集合（版本化，按实际轮数 N）：**
基础项 + 每轮 r1..N 五件套 + B verification 两件套 + HN sample。

- [ ] **Step 1: 写失败测试（终态契约）**

```python
class TestGoldSealed:
    def test_manifest_sealed(self):
        m = _load_json(PG / "gold_manifest.json")
        assert m["stage"] == "sealed"
        assert "gold_v1" in m["entries"]
        assert "GOLD_CLOSURE" in m["entries"]

    def test_gold_v1_112_items(self):
        gold = _load_json(PG / "gold_v1.json")
        assert gold["item_count"] == 112
        assert len(gold["items"]) == 112
        assert gold["acquisition_verdict"] in {"GOLD_READY", "GOLD_BLOCKED_ACQUISITION"}
        for item in gold["items"]:
            assert item["status"] in {"anchored", "no_relevant_document_found_under_frozen_plan", "BLOCKED_ACQUISITION", "BLOCKED_HARD_NEGATIVE_ACQUISITION"}
            if item["status"].startswith("BLOCKED"):
                assert item["hard_negative_status"] == "not_applicable"
                assert item["blocked_reason"]

    def test_receipt_binds_sealed_manifest(self):
        receipt = _load_json(PG / "GOLD_RECEIPT.json")
        m = _load_json(PG / "gold_manifest.json")
        gold = _load_json(PG / "gold_v1.json")
        assert receipt["manifest_sha256"] == hashlib.sha256(json.dumps(m, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n").hexdigest()
        assert "GOLD_RECEIPT" not in m["entries"]
        assert "gold_v1.json" in receipt["artifacts"]
        assert receipt["acquisition_verdict"] == gold["acquisition_verdict"]

    def test_reconcile_gold_exit_zero(self):
        # P24-P0-2/P0-6: 终态对账经外部 bootstrap → launcher → 冻结字节 reconcile（直接执行已禁用）
        proc = subprocess.run([sys.executable, "-c", BOOTSTRAP_CMD, "reconcile_gold_py"],
                              capture_output=True, text=True, encoding="utf-8", cwd=REPO)
        assert proc.returncode == 0, proc.stdout + proc.stderr
        assert "FAIL" not in proc.stdout
        assert "reconcile_gold passed" in proc.stdout

    def test_guard_verifies_receipt_binding(self):
        guard = _load_module("guard_data_artifacts", ".qoder/hooks/guard_data_artifacts.py")
        config = guard.load_gold_guard_config(receipt_path=PG / "GOLD_RECEIPT.json", manifest_path=PG / "gold_manifest.json")
        assert config is not None
        assert "docs/phase9a/gold/gold_v1.json" in config["protected_paths"]
```

- [ ] **Step 2: 运行确认失败**

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldSealed -q`
Expected: FAIL。

- [ ] **Step 3: 运行 finalize（双终态发布；P25-P0-3：经外部 bootstrap → launcher → 冻结字节模块）**

Run（P26-P0-2：单一自包含 invocation；finalize_gold.py 直接执行已禁用）：
```powershell
$BOOTSTRAP = @'
import hashlib,json,subprocess,sys,types
from pathlib import Path
t=subprocess.run(['git','rev-parse','--show-toplevel'],capture_output=True,text=True)
if t.returncode!=0 or not t.stdout.strip():
    raise SystemExit('BOOTSTRAP_REPO_ROOT_UNRESOLVED')
R=Path(t.stdout.strip()).resolve()
argv=sys.argv[1:]
gi=(argv.index('--gold-dir') if '--gold-dir' in argv else None)
gd=(Path(argv[gi+1]) if gi is not None else R/'docs/phase9a/gold')
m=json.loads((gd/'gold_manifest.json').read_bytes())
e=m['entries']['gold_launch_py']
if e['strategy']!='git_canonical_lf':
    raise SystemExit('BOOTSTRAP_LAUNCHER_STRATEGY_UNEXPECTED')
p=Path(e['path'])
p=(p.resolve() if p.is_absolute() else (R/p).resolve())
b=p.read_bytes()
d=hashlib.sha256(b.replace(b'\r\n',b'\n')).hexdigest()
g=subprocess.run(['git','-C',str(R),'show','HEAD:docs/phase9a/gold/gold_launch.py'],capture_output=True)
if g.returncode!=0 or not g.stdout:
    raise SystemExit('BOOTSTRAP_GIT_ANCHOR_UNAVAILABLE')
a=hashlib.sha256(g.stdout.replace(b'\r\n',b'\n')).hexdigest()
if d!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_GIT_DRIFT')
if e['sha256']!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_SHA_MISMATCH')
mod=types.ModuleType('gold_launch')
mod.__file__=str(p)
sys.modules['gold_launch']=mod
exec(compile(b,str(p),'exec'),mod.__dict__)
mod.bootstrap_main(argv)
'@
$out = & .venv/Scripts/python.exe -c $BOOTSTRAP finalize_gold_py --gold-dir docs/phase9a/gold 2>&1
if ($LASTEXITCODE -ne 0 -or "$out" -notmatch 'finalize_gold: acquisition_verdict=') { throw "bootstrap run failed: $out" }
```
Expected: 无 throw（即 `finalize_gold: acquisition_verdict=GOLD_READY|GOLD_BLOCKED_ACQUISITION, manifest sealed, GOLD_RECEIPT published`）。

- [ ] **Step 4: reconcile_gold exit 0 → 测试转绿 → Commit**

Run（P26-P0-2：单一自包含 invocation；reconcile_gold.py 直接执行已禁用）：
```powershell
$BOOTSTRAP = @'
import hashlib,json,subprocess,sys,types
from pathlib import Path
t=subprocess.run(['git','rev-parse','--show-toplevel'],capture_output=True,text=True)
if t.returncode!=0 or not t.stdout.strip():
    raise SystemExit('BOOTSTRAP_REPO_ROOT_UNRESOLVED')
R=Path(t.stdout.strip()).resolve()
argv=sys.argv[1:]
gi=(argv.index('--gold-dir') if '--gold-dir' in argv else None)
gd=(Path(argv[gi+1]) if gi is not None else R/'docs/phase9a/gold')
m=json.loads((gd/'gold_manifest.json').read_bytes())
e=m['entries']['gold_launch_py']
if e['strategy']!='git_canonical_lf':
    raise SystemExit('BOOTSTRAP_LAUNCHER_STRATEGY_UNEXPECTED')
p=Path(e['path'])
p=(p.resolve() if p.is_absolute() else (R/p).resolve())
b=p.read_bytes()
d=hashlib.sha256(b.replace(b'\r\n',b'\n')).hexdigest()
g=subprocess.run(['git','-C',str(R),'show','HEAD:docs/phase9a/gold/gold_launch.py'],capture_output=True)
if g.returncode!=0 or not g.stdout:
    raise SystemExit('BOOTSTRAP_GIT_ANCHOR_UNAVAILABLE')
a=hashlib.sha256(g.stdout.replace(b'\r\n',b'\n')).hexdigest()
if d!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_GIT_DRIFT')
if e['sha256']!=a:
    raise SystemExit('BOOTSTRAP_LAUNCHER_SHA_MISMATCH')
mod=types.ModuleType('gold_launch')
mod.__file__=str(p)
sys.modules['gold_launch']=mod
exec(compile(b,str(p),'exec'),mod.__dict__)
mod.bootstrap_main(argv)
'@
$out = & .venv/Scripts/python.exe -c $BOOTSTRAP reconcile_gold_py --gold-dir docs/phase9a/gold 2>&1
if ($LASTEXITCODE -ne 0 -or "$out" -notmatch 'reconcile_gold passed') { throw "bootstrap run failed: $out" }
if ("$out" -match 'FAIL') { throw "reconcile FAIL: $out" }
```
Expected: 无 throw（即 `reconcile_gold passed` 且无 FAIL；P24-P0-2：正式对账入口经外部 bootstrap → launcher → 冻结字节模块）。
Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py -q`
Expected: PASS。
```powershell
git add -- docs/phase9a/gold/gold_manifest.json docs/phase9a/gold/gold_v1.json docs/phase9a/gold/gold_acquisition_log.jsonl docs/phase9a/gold/gold_search_results.jsonl docs/phase9a/gold/gold_access_log.jsonl docs/phase9a/gold/GOLD_CLOSURE.md docs/phase9a/gold/GOLD_RECEIPT.json tests/test_phase9a_gold.py
# r2/r3 轮次产物已在 Task 12 产生时逐轮单独 commit；此处不重复暂存
git diff --cached --name-only
git commit -m "chore(phase9a-gold): sealed + GOLD_RECEIPT published (acquisition_verdict=...)"
```

- [ ] **Step 5: guard 验证（零修改验证，不动 sealed 产物）**

```powershell
.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldSealed::test_guard_verifies_receipt_binding -q
```
Expected: PASS（guard 自行读取 GOLD_RECEIPT 并重算 manifest SHA 后返回 protected_paths）。禁止用实际修改 sealed 产物的方式测试。

---

## Task 14: 双终态隔离镜像 E2E + 恢复链测试

**Files:**
- Test: `tests/test_phase9a_gold.py`

**目标（中优修复）：** 在 tmp 镜像中端到端验证 READY/BLOCKED 双终态、partial publish、sealed-without-receipt 补发、重复运行、字节漂移恢复链。不碰真实 PG 产物。

- [ ] **Step 1: 写镜像 E2E 测试**

```python
class TestGoldDualTerminalMirror:
    def _build_mirror(self, tmp_path, case):
        """构造 112 项合成镜像：满足 finalize + gold_validate + reconcile 全链路。"""
        sampler = _load_module("gold_hn_sampler", "docs/phase9a/gold/gold_hn_sampler.py")
        mirror = tmp_path / "gold"
        mirror.mkdir()
        real = _load_json(PG / "gold_manifest.json")
        tool_names = {
            "finalize_gold_py", "gold_validate_py", "reconcile_gold_py",
            "gold_hn_sampler_py", "gold_blind_packet_builder_py",
            "gold_unblind_mapper_py", "b_workspace_publisher_py", "phase9a_manifest_py", "p8_freeze_py", "gold_launch_py",
            # P26-P0-5: seal 前全量 entries 重核对需要镜像 manifest 含全部代码条目
            "gold_read_access_py", "gold_search_exec_py", "validate_gold_config_py",
        }
        entries = {k: v for k, v in real["entries"].items() if k in tool_names}

        item_ids = [f"i{i:03d}" for i in range(1, 113)]
        proposals = {}
        sampled = {}
        not_sampled = {}
        search_results = []
        search_plans = []
        bv_plans = []
        packet_rows = []
        label_rows = []
        umap = {
            "round": 1, "packet_sha256": "", "label_sha256": "",
            "types_sha256": "", "map": {},
        }
        bid = 1
        for item_id in item_ids:
            pos_key = f"p{item_id}"
            hn1 = f"h{item_id}1"
            hn2 = f"h{item_id}2"
            proposals[item_id] = {
                "positives": [{"canonical_key": pos_key, "evidence_quote": f"text of {pos_key}", "trace_step_refs": [f"{item_id}_s1@{pos_key}"]}],
                "hard_negatives": [{"canonical_key": hn1}, {"canonical_key": hn2}],
            }
            search_results.append({"step_id": f"{item_id}_s1", "item_id": item_id, "ordered_candidate_keys": [pos_key], "executed_at": "t"})
            search_results.append({"step_id": f"{item_id}_hn_s1", "item_id": item_id, "ordered_candidate_keys": [hn1, hn2], "executed_at": "t"})
            search_plans.append({
                "item_id": item_id,
                "steps": [
                    {"step_id": f"{item_id}_s1", "step_type": "positive_search"},
                    {"step_id": f"{item_id}_hn_s1", "step_type": "hard_negative_search"},
                ],
            })
            bv_plans.append({
                "item_id": item_id,
                "steps": [{"step_id": f"{item_id}_bv1", "step_type": "b_verification"}],
            })

        candidates = {item_id: [hn["canonical_key"] for hn in proposals[item_id]["hard_negatives"]] for item_id in item_ids}
        sample_list = sampler.sample_hn(candidates, seed=20260814, ratio=0.2)
        sampled = sample_list["sampled"]
        not_sampled = sample_list["not_sampled"]
        for item_id in item_ids:
            pos_key = f"p{item_id}"
            pid = f"blind_r1_{bid:03d}"
            bid += 1
            if case == "ready":
                umap["map"][pid] = {
                    "proposal_type": "positive_proposal", "item_id": item_id,
                    "canonical_key": pos_key, "label": "relevant", "derived": "confirmed",
                }
                packet_rows.append({"blind_id": pid, "item_id": item_id, "canonical_key": pos_key, "document_text": f"text of {pos_key}"})
                label_rows.append({"blind_id": pid, "label": "relevant", "note": "n"})
            else:
                umap["map"][pid] = {
                    "proposal_type": "positive_proposal", "item_id": item_id,
                    "canonical_key": pos_key, "label": "irrelevant", "derived": "disagreement",
                }
                packet_rows.append({"blind_id": pid, "item_id": item_id, "canonical_key": pos_key, "document_text": f"text of {pos_key}"})
                label_rows.append({"blind_id": pid, "label": "irrelevant", "note": "n"})
            for hk in sampled.get(item_id, []):
                hid = f"blind_r1_{bid:03d}"
                bid += 1
                umap["map"][hid] = {
                    "proposal_type": "hard_negative", "item_id": item_id,
                    "canonical_key": hk, "label": "irrelevant", "derived": "confirmed",
                }
                packet_rows.append({"blind_id": hid, "item_id": item_id, "canonical_key": hk, "document_text": f"text of {hk}"})
                label_rows.append({"blind_id": hid, "label": "irrelevant", "note": "n"})

        (mirror / "gold_proposals_snapshot.json").write_text(
            json.dumps({"schema_version": "1.0", "items": proposals}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8")
        (mirror / "gold_hn_qc_sample_list.json").write_text(
            json.dumps({"schema_version": "1.0", "seed": 20260814, "ratio": 0.2, "sampled": sampled, "not_sampled": not_sampled}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8")
        (mirror / "gold_blind_unblind_map_r1.json").write_text(
            json.dumps(umap, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        (mirror / "gold_search_plans.json").write_text(
            json.dumps({"schema_version": "1.0", "plans": search_plans}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8")
        (mirror / "gold_b_verification_plans.json").write_text(
            json.dumps({"schema_version": "1.0", "plans": bv_plans}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8")
        (mirror / "gold_search_results_a.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in search_results),
            encoding="utf-8")
        acquisition_logs = []
        for item_id in item_ids:
            pos_key = f"p{item_id}"
            hn1 = f"h{item_id}1"
            hn2 = f"h{item_id}2"
            acquisition_logs.append({"item_id": item_id, "step_id": f"{item_id}_s1", "step_type": "positive_search", "reviewed_canonical_keys": [pos_key]})
            acquisition_logs.append({"item_id": item_id, "step_id": f"{item_id}_hn_s1", "step_type": "hard_negative_search", "reviewed_canonical_keys": [hn1, hn2]})
        # P0-3: 镜像不预写 future blocked records；由 finalizer 派生
        (mirror / "gold_acquisition_log_a.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in acquisition_logs),
            encoding="utf-8")
        (mirror / "gold_b_verification_packet.jsonl").write_text("", encoding="utf-8")
        (mirror / "gold_b_verification_labels.jsonl").write_text("", encoding="utf-8")
        (mirror / "gold_access_log_a.jsonl").write_text("", encoding="utf-8")
        (mirror / "gold_access_log_publisher.jsonl").write_text("", encoding="utf-8")
        (mirror / "gold_c_adjudication.jsonl").write_text("", encoding="utf-8")
        (mirror / "gold_search_results_bv.jsonl").write_text("", encoding="utf-8")

        packet_path = mirror / "gold_blind_review_packet_r1.jsonl"
        labels_path = mirror / "gold_b_labels_r1.jsonl"
        packet_path.write_text(
            "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in packet_rows),
            encoding="utf-8")
        labels_path.write_text(
            "".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n" for r in label_rows),
            encoding="utf-8")
        packet_sha = hashlib.sha256(packet_path.read_bytes()).hexdigest()
        label_sha = hashlib.sha256(labels_path.read_bytes()).hexdigest()
        # P0-6/M-4: 生成真实 sidecar 并计算 SHA；sidecar 包含 round/packet_sha256 与完整 type 元数据
        types_data = {
            "round": 1,
            "packet_sha256": packet_sha,
            "types": {
                bid: {
                    "proposal_type": umap["map"][bid]["proposal_type"],
                    "source_positive_ref": None,
                    "reused": None,
                    "round": 1,
                } for bid in umap["map"]
            },
        }
        types_path = mirror / "gold_blind_packet_types_r1.json"
        types_path.write_text(json.dumps(types_data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        types_sha = hashlib.sha256(types_path.read_bytes()).hexdigest()
        umap["packet_sha256"] = packet_sha
        umap["label_sha256"] = label_sha
        umap["types_sha256"] = types_sha
        (mirror / "gold_blind_unblind_map_r1.json").write_text(
            json.dumps(umap, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        (mirror / "BLIND_PACKET_RECEIPT_r1.json").write_text(json.dumps({
            "packet_sha256": packet_sha,
            "packet_lines": len(packet_rows),
            "candidate_keys_sha256": "",
            "types_sha256": types_sha,
            "round": 1,
        }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        blind_ids = sorted(r["blind_id"] for r in label_rows)
        (mirror / "B_LABEL_RECEIPT_r1.json").write_text(json.dumps({
            "round": 1,
            "label_sha256": label_sha,
            "packet_sha256": packet_sha,
            "types_sha256": types_sha,
            "label_lines": len(label_rows),
            "packet_lines": len(packet_rows),
            "blind_id_set_sha256": hashlib.sha256(
                json.dumps(blind_ids, ensure_ascii=False).encode("utf-8") + b"\n").hexdigest(),
        }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        # P0-6: 镜像 bv 结果为空 → 全部 item 为零候选；P0-3 不预写 future blocked records
        (mirror / "B_VERIFICATION_PACKET_RECEIPT.json").write_text(json.dumps({
            "packet_sha256": hashlib.sha256(b"").hexdigest(),
            "packet_lines": 0,
            "candidate_keys_sha256": "",
            "zero_candidate_item_ids": item_ids,
        }, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

        # P0-5: B workspace 需要 item definitions
        item_defs = {
            "schema_version": "1.0",
            "items": [
                {"item_id": i, "query_text": f"query {i}", "canonical_keys": [proposals[i]["positives"][0]["canonical_key"]] + [h["canonical_key"] for h in proposals[i]["hard_negatives"]]}
                for i in item_ids
            ],
        }
        (mirror / "gold_item_definitions.json").write_text(
            json.dumps(item_defs, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

        # P0-2/P0-4: 用逻辑名（无扩展名）和对应策略注册动态输入
        sys.path.insert(0, "docs/phase8/marriage-capability")
        sys.path.insert(0, "docs/phase9a/retrieval")
        import phase9a_manifest as pm
        dynamic_inputs = {
            "gold_proposals_snapshot": (mirror / "gold_proposals_snapshot.json", "json_canonical"),
            "gold_hn_qc_sample_list": (mirror / "gold_hn_qc_sample_list.json", "json_canonical"),
            "gold_search_plans": (mirror / "gold_search_plans.json", "json_canonical"),
            "gold_b_verification_plans": (mirror / "gold_b_verification_plans.json", "json_canonical"),
            "gold_search_results_a": (mirror / "gold_search_results_a.jsonl", "jsonl_canonical"),
            "gold_search_results_bv": (mirror / "gold_search_results_bv.jsonl", "jsonl_canonical"),
            "gold_b_verification_labels": (mirror / "gold_b_verification_labels.jsonl", "jsonl_canonical"),
            "gold_b_verification_packet": (mirror / "gold_b_verification_packet.jsonl", "jsonl_canonical"),
            "B_VERIFICATION_PACKET_RECEIPT": (mirror / "B_VERIFICATION_PACKET_RECEIPT.json", "json_canonical"),
            "gold_access_log_a": (mirror / "gold_access_log_a.jsonl", "jsonl_canonical"),
            "gold_access_log_publisher": (mirror / "gold_access_log_publisher.jsonl", "jsonl_canonical"),
            "gold_acquisition_log_a": (mirror / "gold_acquisition_log_a.jsonl", "jsonl_canonical"),
            "gold_item_definitions": (mirror / "gold_item_definitions.json", "json_canonical"),
            "gold_blind_review_packet_r1": (mirror / "gold_blind_review_packet_r1.jsonl", "jsonl_canonical"),
            "gold_blind_packet_types_r1": (mirror / "gold_blind_packet_types_r1.json", "json_canonical"),
            "BLIND_PACKET_RECEIPT_r1": (mirror / "BLIND_PACKET_RECEIPT_r1.json", "json_canonical"),
            "gold_b_labels_r1": (mirror / "gold_b_labels_r1.jsonl", "jsonl_canonical"),
            "B_LABEL_RECEIPT_r1": (mirror / "B_LABEL_RECEIPT_r1.json", "json_canonical"),
            "gold_blind_unblind_map_r1": (mirror / "gold_blind_unblind_map_r1.json", "json_canonical"),
        }
        # P20-P0-2: mirror 的 retriever 条目写合成实现（可信加载执行的就是它；doc_text 语义与镜像数据一致），
        # 不再复制真实字节后靠 monkeypatch sys.modules 打补丁（可信加载每次从条目字节重新执行，patch 不应生效）
        mirror_retriever = mirror / "retriever.py"
        mirror_retriever.write_text(
            "def doc_text(key):\n"
            "    return {'text': f'text of {key}'}\n",
            encoding="utf-8")
        dynamic_inputs["retriever_py"] = (mirror_retriever, "git_canonical_lf")
        # P23-语料门: upstream_inputs_sha 复制真实文件入镜像（validator 语料门按条目核验其字节）
        (mirror / "upstream_inputs_sha.json").write_bytes((PG / "upstream_inputs_sha.json").read_bytes())
        dynamic_inputs["upstream_inputs_sha"] = (mirror / "upstream_inputs_sha.json", "json_canonical")
        # p8_corpus_db 仍复制真实字节（仅 SHA 校验，不执行）
        if "p8_corpus_db" in real.get("entries", {}):
            src = Path(real["entries"]["p8_corpus_db"]["path"])
            dst = mirror / src.name
            if src.exists():
                dst.write_bytes(src.read_bytes())
            dynamic_inputs["p8_corpus_db"] = (dst, real["entries"]["p8_corpus_db"]["strategy"])
        # 工具条目已在 entries 中；用 pm.freeze 以正确策略注册全部动态输入
        (mirror / "gold_manifest.json").write_text(
            json.dumps({"schema_version": "1.0", "stage": "code_frozen", "entries": entries}, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n",
            encoding="utf-8")
        pm.freeze(mirror / "gold_manifest.json", dynamic_inputs)
        return mirror

    def _patch_retriever(self, monkeypatch):
        # P20-P0-2: 镜像链路的可信加载执行 mirror/retriever.py 合成实现（_build_mirror 写入），
        # 不再依赖 monkeypatch sys.modules；保留签名兼容既有调用点
        return

    def test_ready_mirror_end_to_end(self, tmp_path, monkeypatch):
        self._patch_retriever(monkeypatch)
        mirror = self._build_mirror(tmp_path, "ready")
        # P27-P0-5: READY 终态链经正式生产入口（外部 bootstrap → launcher → 冻结字节 finalize_gold._main_impl），
        # 取代 _load_module(...); fin.main(...) 直调——后者绕过 bootstrap/allowlist/git 锚/_main_impl，
        # 无法证明 finalizer 生产入口可运行。镜像 manifest 的工具条目指向真实已提交字节，git 锚成立。
        import subprocess
        fin_cmd = [sys.executable, "-c", BOOTSTRAP_CMD, "finalize_gold_py", "--gold-dir", str(mirror)]
        fin_proc = subprocess.run(fin_cmd, capture_output=True, text=True, encoding="utf-8", cwd=str(REPO))
        assert fin_proc.returncode == 0, fin_proc.stdout + fin_proc.stderr
        assert "finalize_gold: acquisition_verdict=GOLD_READY" in fin_proc.stdout
        gold = _load_json(mirror / "gold_v1.json")
        assert gold["acquisition_verdict"] == "GOLD_READY"
        assert _load_json(mirror / "gold_manifest.json")["stage"] == "sealed"
        receipt = _load_json(mirror / "GOLD_RECEIPT.json")
        assert receipt["manifest_sha256"]
        assert receipt["stats"]["anchored"] == 112
        # M-4: sidecar 包含 round/packet_sha256 与完整 type 元数据
        types = _load_json(mirror / "gold_blind_packet_types_r1.json")
        assert types["round"] == 1
        assert types["packet_sha256"] == _load_json(mirror / "BLIND_PACKET_RECEIPT_r1.json")["packet_sha256"]
        for meta in types["types"].values():
            assert set(meta) >= {"proposal_type", "source_positive_ref", "reused", "round"}
        # P21-M-2/P24-P0-2/P27-P0-5: reconcile 同样经外部 bootstrap → launcher → 冻结字节（与 Task 13 正式入口一致）
        cmd = [sys.executable, "-c", BOOTSTRAP_CMD, "reconcile_gold_py", "--gold-dir", str(mirror)]
        proc = subprocess.run(cmd, capture_output=True, text=True, cwd=str(REPO))
        assert proc.returncode == 0, proc.stderr
        assert "reconcile_gold passed" in proc.stdout
        # corruption hook：篡改 sealed 产物后正式入口必须拒绝（证明生产命令执行的是冻结字节校验逻辑）
        corrupted = json.loads((mirror / "gold_v1.json").read_text(encoding="utf-8"))
        corrupted["item_count"] = 111
        (mirror / "gold_v1.json").write_text(json.dumps(corrupted, ensure_ascii=False), encoding="utf-8")
        proc2 = subprocess.run(cmd, capture_output=True, text=True, cwd=str(REPO))
        assert proc2.returncode != 0

    def test_blocked_mirror_end_to_end(self, tmp_path, monkeypatch):
        self._patch_retriever(monkeypatch)
        mirror = self._build_mirror(tmp_path, "blocked")
        # P27-P0-5: BLOCKED 终态链同样经正式生产入口（外部 bootstrap → launcher → 冻结字节 finalize_gold._main_impl），
        # 不再 _load_module(...); fin.main(...) 直调——两条终态链均证明 finalizer 生产入口可运行。
        import subprocess
        fin_cmd = [sys.executable, "-c", BOOTSTRAP_CMD, "finalize_gold_py", "--gold-dir", str(mirror)]
        fin_proc = subprocess.run(fin_cmd, capture_output=True, text=True, encoding="utf-8", cwd=str(REPO))
        assert fin_proc.returncode == 0, fin_proc.stdout + fin_proc.stderr
        assert "finalize_gold: acquisition_verdict=GOLD_BLOCKED_ACQUISITION" in fin_proc.stdout
        gold = _load_json(mirror / "gold_v1.json")
        assert gold["acquisition_verdict"] == "GOLD_BLOCKED_ACQUISITION"
        blocked = [i for i in gold["items"] if i["status"].startswith("BLOCKED")]
        assert len(blocked) == 112 and all(i["blocked_reason"] for i in blocked)
        log = [json.loads(l) for l in (mirror / "gold_acquisition_log.jsonl").open(encoding="utf-8") if l.strip()]
        assert log
        # P21-M-2/P24-P0-2/P27-P0-5: 同样经外部 bootstrap → launcher 执行最终对账
        proc = subprocess.run([sys.executable, "-c", BOOTSTRAP_CMD, "reconcile_gold_py", "--gold-dir", str(mirror)],
                              capture_output=True, text=True, encoding="utf-8", cwd=str(REPO))
        assert proc.returncode == 0, proc.stderr

    def test_finalize_consumes_verified_bytes_not_disk(self, tmp_path, monkeypatch):
        # P21-P0-1/P23-P0-6: finalizer verify→parse 窗口——预检首次读取 proposals 后立即换盘：
        # 派生/校验消费已验证字节（GOOD），但 seal 前重核对发现磁盘漂移 → 不得 seal/发布任何产物
        self._patch_retriever(monkeypatch)
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        mirror = self._build_mirror(tmp_path, "ready")
        snap = mirror / "gold_proposals_snapshot.json"
        target = snap.resolve()
        real_read = Path.read_bytes
        state = {"swapped": False}

        def racing_read(self):
            data = real_read(self)
            if Path(self).resolve() == target and not state["swapped"]:
                state["swapped"] = True
                snap.write_text(json.dumps({"schema_version": "1.0", "items": {}}), encoding="utf-8")
            return data

        monkeypatch.setattr(Path, "read_bytes", racing_read)
        with pytest.raises(SystemExit, match="INPUT_DRIFT_BEFORE_SEAL"):
            fin.main(gold_dir=mirror)
        assert state["swapped"]  # 窗口确实被触发
        # 漂移不得 seal/发布：无产物、无 receipt、stage 仍 code_frozen
        assert not (mirror / "gold_v1.json").exists()
        assert not (mirror / "GOLD_RECEIPT.json").exists()
        assert _load_json(mirror / "gold_manifest.json")["stage"] == "code_frozen"

    @pytest.mark.parametrize("logical", ["gold_launch_py", "gold_read_access_py", "finalize_gold_py"])
    def test_seal_rejects_any_code_entry_drift(self, logical, tmp_path, monkeypatch):
        # P26-P0-5: 采集后任一代码条目漂移（含 v24 硬编码集合遗漏的 launcher/read_access/finalizer 自身）
        # → seal 前全量 entries 重核对拒绝，不得 seal/发布
        self._patch_retriever(monkeypatch)
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        mirror = self._build_mirror(tmp_path, "ready")
        m = json.loads((mirror / "gold_manifest.json").read_text(encoding="utf-8"))
        m["entries"][logical]["sha256"] = "0" * 64  # 模拟该代码采集后漂移（条目与磁盘不符）
        (mirror / "gold_manifest.json").write_text(json.dumps(m, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
        with pytest.raises(SystemExit, match="INPUT_DRIFT_BEFORE_SEAL"):
            fin.main(gold_dir=mirror)
        assert not (mirror / "GOLD_RECEIPT.json").exists()
        assert not (mirror / "gold_v1.json").exists()

    def test_seal_rejects_corpus_drift_after_validation(self, tmp_path, monkeypatch):
        # P24-P0-4: validation 通过后、seal 前篡改语料（mirror 的 KB 副本）→ INPUT_DRIFT_BEFORE_SEAL，不得 seal/发布
        self._patch_retriever(monkeypatch)
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        mirror = self._build_mirror(tmp_path, "ready")
        orig = fin._recheck_inputs_on_disk

        def racing_recheck(gd, manifest, validated):
            db = gd / "kb_snapshot.db"
            db.write_bytes(db.read_bytes() + b"tampered-after-validation")
            return orig(gd, manifest, validated)

        monkeypatch.setattr(fin, "_recheck_inputs_on_disk", racing_recheck)
        with pytest.raises(SystemExit, match="INPUT_DRIFT_BEFORE_SEAL"):
            fin.main(gold_dir=mirror)
        assert not (mirror / "GOLD_RECEIPT.json").exists()
        assert _load_json(mirror / "gold_manifest.json")["stage"] == "code_frozen"

    def test_seal_rejects_classic_drift_before_seal(self, tmp_path, monkeypatch):
        # P24-P0-4: classic freeze 身份漂移（recheck 时 P8 指向篡改目录）→ CLASSIC_DRIFT_BEFORE_SEAL
        self._patch_retriever(monkeypatch)
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        mirror = self._build_mirror(tmp_path, "ready")
        fake_p8 = tmp_path / "p8"
        fake_p8.mkdir()
        (fake_p8 / "classic_texts_freeze.json").write_text('{"schema_version": "1.0", "files": []}', encoding="utf-8")
        orig = fin._recheck_inputs_on_disk

        def late_patch(gd, manifest, validated):
            monkeypatch.setattr(fin, "P8", fake_p8)  # 验证后、seal 前 classic 身份漂移
            return orig(gd, manifest, validated)

        monkeypatch.setattr(fin, "_recheck_inputs_on_disk", late_patch)
        with pytest.raises(SystemExit, match="CLASSIC_DRIFT_BEFORE_SEAL"):
            fin.main(gold_dir=mirror)
        assert not (mirror / "GOLD_RECEIPT.json").exists()

    def test_seal_recheck_upstream_second_read_window(self, tmp_path, monkeypatch):
        # P25-P0-6: classic 预期身份取自 validated 字节——预检首读 upstream 后换盘（篡改 classic 记录），
        # recheck 的磁盘重核对检出漂移 → INPUT_DRIFT_BEFORE_SEAL（预期身份不被未冻结字节替换，旧二次读取会被绕过）
        self._patch_retriever(monkeypatch)
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        mirror = self._build_mirror(tmp_path, "ready")
        target = (mirror / "upstream_inputs_sha.json").resolve()
        real_read = Path.read_bytes
        state = {"swapped": False}

        def racing_read(self):
            data = real_read(self)
            if Path(self).resolve() == target and not state["swapped"]:
                state["swapped"] = True
                evil = json.loads(data.decode("utf-8"))
                evil["classic_texts_freeze_sha256"] = "f" * 64  # 若预期身份取自二次读取，将指向不存在的 classic 身份
                target.write_text(json.dumps(evil, ensure_ascii=False), encoding="utf-8")
            return data

        monkeypatch.setattr(Path, "read_bytes", racing_read)
        with pytest.raises(SystemExit, match="INPUT_DRIFT_BEFORE_SEAL"):
            fin.main(gold_dir=mirror)
        assert state["swapped"]
        assert not (mirror / "GOLD_RECEIPT.json").exists()

    def test_receipt_rejects_gold_v1_drift_after_seal(self, tmp_path, monkeypatch):
        # P24-P0-5: seal 后、receipt 发布前篡改 gold_v1 → 不得为漂移输出签发完成标记
        self._patch_retriever(monkeypatch)
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        mirror = self._build_mirror(tmp_path, "ready")
        orig = fin._publish_receipt

        def racing_publish(gd, validated=None):
            gv_path = gd / "gold_v1.json"
            data = json.loads(gv_path.read_text(encoding="utf-8"))
            data["item_count"] = 111
            gv_path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            return orig(gd, validated)

        monkeypatch.setattr(fin, "_publish_receipt", racing_publish)
        with pytest.raises(SystemExit, match="ARTIFACT_BYTES_MISMATCH"):
            fin.main(gold_dir=mirror)
        assert not (mirror / "GOLD_RECEIPT.json").exists()

    def test_validated_mode_ignores_unfrozen_optional(self, tmp_path, monkeypatch):
        # P22-P0-2: validated 模式禁止磁盘 fallback——磁盘上未冻结的 C 裁决（含矛盾重复 pair）不被消费；
        # 若回退读盘，load_c_adjudication 必抛 CONFLICTING_C_ADJUDICATION
        self._patch_retriever(monkeypatch)
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        gv = _load_module("gold_validate", "docs/phase9a/gold/gold_validate.py")
        mirror = self._build_mirror(tmp_path, "ready")
        fin.main(gold_dir=mirror)
        validated = gv.verify_and_read_inputs(mirror)
        assert "gold_c_adjudication" not in validated  # 未冻结 → 不在映射
        (mirror / "gold_c_adjudication.jsonl").write_text(
            json.dumps({"item_id": "i001", "canonical_key": "k", "c_label": "relevant"}) + "\n"
            + json.dumps({"item_id": "i001", "canonical_key": "k", "c_label": "irrelevant"}) + "\n",
            encoding="utf-8")
        gold = _load_json(mirror / "gold_v1.json")
        gv.validate_dir(mirror, gold=gold, validated=validated)  # 不抛 = 未消费未冻结磁盘文件

    def test_validate_dir_rejects_wrong_blocked_reason(self, tmp_path, monkeypatch):
        # P16-P0-4: validator 用共用派生实现重算终态；声明低优先级/错误 reason → TERMINAL_STATE_MISMATCH
        self._patch_retriever(monkeypatch)
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        gv = _load_module("gold_validate", "docs/phase9a/gold/gold_validate.py")
        mirror = self._build_mirror(tmp_path, "blocked")
        fin.main(gold_dir=mirror)
        gold = _load_json(mirror / "gold_v1.json")
        # 篡改：C_MISSING → C_ADJUDICATED_REJECTED（重算结果仍为 C_MISSING，低优先级 reason 被拒）
        gold["items"][0]["blocked_reason"] = "C_ADJUDICATED_REJECTED"
        with pytest.raises(SystemExit, match="TERMINAL_STATE_MISMATCH"):
            gv.validate_dir(mirror, gold=gold)

    def test_validate_dir_rejects_duplicate_item(self, tmp_path, monkeypatch):
        # P17-P0-2: 重复不能代替遗漏——112 行但唯一集 111（末项替换为首项副本）→ 拒绝
        self._patch_retriever(monkeypatch)
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        gv = _load_module("gold_validate", "docs/phase9a/gold/gold_validate.py")
        mirror = self._build_mirror(tmp_path, "ready")
        fin.main(gold_dir=mirror)
        gold = _load_json(mirror / "gold_v1.json")
        assert len(gold["items"]) == 112 and len({i["item_id"] for i in gold["items"]}) == 112
        gold["items"][-1] = dict(gold["items"][0])  # 重复首项、遗漏末项
        with pytest.raises(SystemExit, match="DUPLICATE_ITEM_ID_IN_GOLD"):
            gv.validate_dir(mirror, gold=gold)

    def test_finalize_rejects_missing_definitions(self, tmp_path, monkeypatch):
        # P18-P0-3: gold_item_definitions 缺失 → 动态输入预检直接失败（不得 if exists 跳过）
        self._patch_retriever(monkeypatch)
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        mirror = self._build_mirror(tmp_path, "ready")
        (mirror / "gold_item_definitions.json").unlink()
        with pytest.raises(SystemExit, match="DYNAMIC_INPUT_NOT_FROZEN: gold_item_definitions"):
            fin.main(gold_dir=mirror)

    def test_finalize_rejects_definitions_drift(self, tmp_path, monkeypatch):
        # P18-P0-3: gold_item_definitions 冻结后字节漂移 → 预检拒绝
        self._patch_retriever(monkeypatch)
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        mirror = self._build_mirror(tmp_path, "ready")
        defs = json.loads((mirror / "gold_item_definitions.json").read_text(encoding="utf-8"))
        defs["items"][0]["item_description"] = "tampered"
        (mirror / "gold_item_definitions.json").write_text(json.dumps(defs, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        with pytest.raises(SystemExit, match="DYNAMIC_INPUT_NOT_FROZEN: gold_item_definitions"):
            fin.main(gold_dir=mirror)

    def test_validate_dir_rejects_missing_definitions(self, tmp_path, monkeypatch):
        # P18-P0-3: validate_dir 中 definitions 缺失直接失败
        self._patch_retriever(monkeypatch)
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        gv = _load_module("gold_validate", "docs/phase9a/gold/gold_validate.py")
        mirror = self._build_mirror(tmp_path, "ready")
        fin.main(gold_dir=mirror)
        gold = _load_json(mirror / "gold_v1.json")
        (mirror / "gold_item_definitions.json").unlink()
        with pytest.raises(SystemExit, match="ITEM_DEFINITIONS_MISSING"):
            gv.validate_dir(mirror, gold=gold)

    def test_validate_dir_rejects_definitions_set_mismatch(self, tmp_path, monkeypatch):
        # P18-P0-3: definitions 含额外 ID（与产物集合不一致）→ 拒绝
        self._patch_retriever(monkeypatch)
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        gv = _load_module("gold_validate", "docs/phase9a/gold/gold_validate.py")
        mirror = self._build_mirror(tmp_path, "ready")
        fin.main(gold_dir=mirror)
        gold = _load_json(mirror / "gold_v1.json")
        defs = json.loads((mirror / "gold_item_definitions.json").read_text(encoding="utf-8"))
        defs["items"].append({"item_id": "i999"})
        (mirror / "gold_item_definitions.json").write_text(json.dumps(defs, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        with pytest.raises(SystemExit, match="ITEM_SET_MISMATCH_DEFINITIONS"):
            gv.validate_dir(mirror, gold=gold)

    def test_partial_publish_fail_closed(self, tmp_path, monkeypatch):
        self._patch_retriever(monkeypatch)
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        mirror = self._build_mirror(tmp_path, "ready")
        (mirror / "gold_v1.json").write_text("{}", encoding="utf-8")
        with pytest.raises(SystemExit):
            fin.main(gold_dir=mirror)

    def test_duplicate_run_idempotent(self, tmp_path, monkeypatch):
        self._patch_retriever(monkeypatch)
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        rec = _load_module("reconcile_gold", "docs/phase9a/gold/reconcile_gold.py")
        mirror = self._build_mirror(tmp_path, "ready")
        fin.main(gold_dir=mirror)
        before = _load_json(mirror / "GOLD_RECEIPT.json")
        fin.main(gold_dir=mirror)
        assert _load_json(mirror / "GOLD_RECEIPT.json") == before
        rec.main(gold_dir=mirror)

    def test_sealed_without_receipt_reissue(self, tmp_path, monkeypatch):
        self._patch_retriever(monkeypatch)
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        rec = _load_module("reconcile_gold", "docs/phase9a/gold/reconcile_gold.py")
        mirror = self._build_mirror(tmp_path, "ready")
        fin.main(gold_dir=mirror)
        (mirror / "GOLD_RECEIPT.json").unlink()
        fin.main(gold_dir=mirror)
        assert (mirror / "GOLD_RECEIPT.json").exists()
        rec.main(gold_dir=mirror)

    def test_byte_drift_fail_closed(self, tmp_path, monkeypatch):
        self._patch_retriever(monkeypatch)
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        mirror = self._build_mirror(tmp_path, "ready")
        fin.main(gold_dir=mirror)
        gold = _load_json(mirror / "gold_v1.json")
        gold["items"][0]["status"] = "tampered"
        (mirror / "gold_v1.json").write_text(json.dumps(gold), encoding="utf-8")
        with pytest.raises(SystemExit):
            fin.main(gold_dir=mirror)

    def test_finalize_no_network(self, tmp_path, monkeypatch):
        import socket
        import subprocess
        import urllib.request
        class NoNetworkSocket:
            def __init__(self, *args, **kwargs):
                raise RuntimeError("NETWORK_CALL_BLOCKED")
        def _block(*a, **k):
            raise RuntimeError("NETWORK_CALL_BLOCKED")
        monkeypatch.setattr(socket, "socket", NoNetworkSocket)
        monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("NETWORK_CALL_BLOCKED")))
        monkeypatch.setattr(subprocess, "run", _block)
        monkeypatch.setattr(subprocess, "Popen", _block)
        monkeypatch.setattr(subprocess, "call", _block)
        # 注意： mechanical barrier，最佳 effort；socket 已覆盖大部分网络访问。
        self._patch_retriever(monkeypatch)
        fin = _load_module("finalize_gold", "docs/phase9a/gold/finalize_gold.py")
        rec = _load_module("reconcile_gold", "docs/phase9a/gold/reconcile_gold.py")
        mirror = self._build_mirror(tmp_path, "ready")
        fin.main(gold_dir=mirror)
        rec.main(gold_dir=mirror)
```

- [ ] **Step 2: 运行确认失败 → 修复 → 转绿 → Commit**

Run: `.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py::TestGoldDualTerminalMirror -q`
Expected: 全绿（依赖 Task 9 完整实现）。
```powershell
git add -- tests/test_phase9a_gold.py
git diff --cached --name-only
git commit -m "test(phase9a-gold): dual-terminal mirror E2E + recovery chain tests"
```

---

## 任务总览（v27 结构）

| Task | 内容 | 阶段 |
|---|---|---|
| 0 | 基线验证 + upstream SHA | config 前 |
| 1a | builder 生成草稿 config | config_frozen |
| 1b | validator 校验草稿 + 冻结 | config_frozen |
| 1c | 人工修改后 validator 重校验（⏸ 暂停点） | config_frozen |
| 2 | 原子冻结全部最终 config | config_frozen |
| 3 | read-access wrapper | code_frozen |
| 4 | search executor | code_frozen |
| 5 | HN stratified sampler | code_frozen |
| 6 | packet/receipt publisher | code_frozen |
| 7 | unblind/state machine | code_frozen |
| 8 | validator + reconcile | code_frozen |
| 9 | finalizer + guard → stage=code_frozen | code_frozen |
| 10 | A 采集快照（⏸ 暂停点） | code_frozen |
| 11 | HN sample + r1 packet + verification packet | code_frozen |
| 12 | B/C 盲审 + r2/r3 五件套（⏸ 暂停点） | code_frozen |
| 13 | finalize 双终态 + reconcile + guard | sealed |
| 14 | 双终态镜像 E2E + 恢复链测试 | sealed 后 |

## 验证命令集（收尾必跑）

```powershell
# 静态门禁
.venv/Scripts/python.exe -m ruff check .
# 聚焦回归（含本计划全部测试类）
.venv/Scripts/python.exe -m pytest tests/test_phase9a_gold.py -q
# no-network 约束：本计划全部工具零外部 API；若 CI 环境需要显式隔离，用 monkeypatch socket 或 `-p no:cacheprovider` 断网验证
# 非 E2E 全量回归（合并前）
.venv/Scripts/python.exe -m pytest -m "not e2e" -q
# focused smoke（pre-commit 同层）
.venv/Scripts/python.exe scripts/verify_smoke.py
```

## 完成定义（对齐规约 v1.8 §11）

1. 规约通过审核（spec v1.8 已 APPROVED：commit `ad97083`，第 16 轮设计审核通过，取代 v1.7；含 C 裁决四态状态机与优先级、生产者所有权、blocked_detail_code 枚举、positives/no_positive_evidence 互斥、阶段级 BLOCKED 不入 gold_v1，见 Task 10 P16/P17 契约）
2. gold_roles.json 指定 A、B 两名互不相同人类身份（C 可选但须采集前冻结；未冻结时首个分歧即 BLOCKED）
3. config 冻结链正确：builder 草稿 → validator 校验 → 人工修改 → validator 重校验 → Task 2 原子冻结全部最终 config；code 阶段全部工具条目冻结（含各轮盲审包 SHA 与 B verification packet SHA 先于 B 查看；HN 抽样先于 r1 构造冻结）
4. 采集完成或明确阻塞：112 项全部有终态状态记录
5. 双审闭合：各轮盲审包四态标签冻结后解盲（receipt 绑定链完整，含 blind_id 集合 SHA）；每条 positive 有 resolution；每个分歧有 C 裁决（任意 label，按 spec v1.8 状态机闭合）或 BLOCKED；no_positive 有 B 结构化复核（聚合规则满足）
6. 机器校验全过：canonical key 可解析、evidence_quote 子串真实、候选清单落盘可复算、reviewed == candidates 严格相等、trace_step_refs 引用完整、hard negative 分层抽样精确等于算法输出
7. 终态 GOLD_READY 或 GOLD_BLOCKED_ACQUISITION；两分支都完整发布证据（RECEIPT 版本化集合；blocked 项过程记录存在）；最终 artifact 命名与 spec v1.8 一致
8. sealed + GOLD_RECEIPT 发布，reconcile_gold exit 0；禁改守护激活（guard 自行读取 receipt 并重算 manifest SHA 验证绑定，不依赖外部布尔）
9. 全程零 LLM API；GOLD_CLOSURE 如实记录隔离等级（B=packet_only，A=access_attestation）与 filler/control 分布诊断

## 反过拟合与纪律（冻结）

- 不得为过门修改规则、judgment 或验证集；QC 只审计不改标签；正式评测产物只生成一次（one-shot 门）
- 不为凑齐 112 项强行裁决分歧；不把采集失败改写为"未找到"（BLOCKED 是合法终态）
- 不允许 AI 参与标注（零 LLM API）；不复用 R1 盲评材料作为 Gold 候选
- 不修改 Phase 9A / R1 任何 sealed 产物
- Gold 不用于 44 道已知婚姻题的准确率声明；效果声明以密封集为准
- 密封婚姻集数据不进入 Gold 采集
