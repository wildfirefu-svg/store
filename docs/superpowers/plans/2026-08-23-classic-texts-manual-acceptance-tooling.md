# 经典文本候选数据人工验收工具链 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现设计 v4.6（已批准，LOCAL_ONLY）定义的离线人工验收工具链：确定性抽样清单、609 规则 + 382 MCQ 审核包、审核结果 schema 校验、二审与仲裁状态机、扩样计算、判定状态机与 fake 数据端到端测试。

**Architecture:** 三个 `scripts/` 平铺模块（common / sampling / review），核心逻辑为纯函数 + 两种数据源（`git show <candidate_commit>:<path>` 与目录 fake 数据），全部输出为 LF 确定性 JSON；阈值比较一律整数交叉相乘（无浮点）。测试分三层：小合成 fixture 单测、冻结候选提交的真实数据集成测试（离线、无模型 API）、精确复刻真实人口/边界/零产出计数的 fake 数据端到端场景。

**Tech Stack:** Python 3.11 标准库（hashlib/json/subprocess/re/collections），pytest，git plumbing（只读 `show`/`cat-file`/`hash-object`）。

**关联设计:** `docs/superpowers/specs/2026-08-20-classic-texts-candidate-acceptance-design.md`（v4.6，已批准 LOCAL_ONLY；批准原文 SHA-256 `010b93566ffd79683a37da19d7ac40d1825337098968d64303eb0f98e5f95f8f`）

---

## 0. 范围与冻结口径

### 0.1 范围内

1. 确定性抽样清单（`sample_manifest_v1.json`）与扩样清单（`expansion_manifest_v1.json`）。
2. 609 条规则、382 条 MCQ 的审核包（`review_packet_v1.json`）。
3. 审核结果 schema 与校验（primary / second-review / arbitration 三个文件，SHA 绑定链）。
4. 二审与仲裁状态机（`SECOND_REVIEW_PENDING → ADJUDICATED_CRITICAL | ARBITRATION_PENDING → ADJUDICATED_CRITICAL | ADJUDICATED_NON_CRITICAL`）。
5. 扩样计算（逐层 `added_s = min(k_s, remaining_s)`，与首轮不相交）。
6. 判定状态机（§6.2 优先级 INTEGRITY → BOUNDARY → STRATUM_CASCADE → REJECT_GATE → EXPAND_GATE → ACCEPT）与 `final_acceptance_package_v1.json` 组装。
7. fake 数据端到端测试（ACCEPT / 各类 REJECT / EXPAND 两轮 / 完整性失败）。

### 0.2 范围外（明确不做）

- 不调用任何模型 API；不执行 Phase 8；不触碰正式门禁。
- 不做 audit commit + annotated tag（§8.3 发布链，仅最终 verdict 为 ACCEPT 后另立审批）。
- 不做远端发布、Git LFS、历史重写；不修改冻结链（`CLASSIC_ACCEPTANCE_FREEZE_V1` / `scripts/generate_acceptance_manifests.py` / 两个已冻结 manifest）。
- 不启动真实人工审核（本计划交付工具 + fake smoke；真实审核另行启动）。

### 0.3 冻结口径（本计划内唯一解释，实现不得偏离）

| # | 口径 | 依据 |
|---|---|---|
| F1 | **k 公式为准**：卷十一层 k_mcq = **7**（设计表 8 为残留笔误，2026-08-23 项目负责人裁定"公式为准"）；MCQ 随机合计 **128**、边界 **194**、总量 **382**；规则 609 不变（随机 342 + 边界 267） | 设计 §4.2 公式（3% 规则 / 2% MCQ、min 5、round_half_up）+ 用户裁定 |
| F2 | 非三命通会三书各为**单层 stratum，stratum_index = 1**（哈希输入编码为字符串 `"1"`） | 设计 §4.2"其余三书（精确 k）"无分层 |
| F3 | `ADJUDICATED_NON_CRITICAL` 的 canonical severity = **minor**（计入 minor-only 分子；条目 canonical verdict 重算） | 设计 §6.2/§6.4"移出 critical 计数，继续后续门禁"的最严解释 |
| F4 | `STRATUM_CASCADE` 仅对**规则**生效（§6.2 规则 3 字面只写 `rule_critical_fail_rate`）；覆盖 sample manifest 中全部 strata（含单层书）；MCQ 由 REJECT_GATE 的 M_b 覆盖 | 设计 §6.2 |
| F5 | 全部阈值比较用**整数交叉相乘**（`critical*100 > pct*reviewed`），无浮点；比率在报告中以 `"c/r"` 字符串呈现 | 可机械复算 |
| F6 | 边界门基于 **canonical（裁决后）** findings：任一边界条目存留 canonical critical → REJECT | 设计 §6.2 规则 2 + §6.4 |
| F7 | 每轮 primary 版本配齐**自己的**二审回执（覆盖该版本全部 critical）；扩样后"重跑 ADJUDICATION"（§6.4），旧 critical 一并重裁 | 设计 §6.4 |
| F8 | primary 无 critical 时二审回执可省略；有 ≥1 critical 时 `decide --second` 必填；二审有分歧时 `--arbitration` 必填 | 设计 §8.2 + fail-closed |
| F9 | 扩样分母 = 全部唯一已审项（首轮随机 + 边界 + 扩样）；扩样作用于触发书 × 触发类型的**全部 strata** | 设计 §6.3 |
| F10 | chapter manifest 读取按 **LF 规范化字节**计 SHA-256（CRLF 工作区不破坏冻结绑定 `8687f681…`） | 与冻结身份域一致（LF canonical） |
| F11 | `decide` 从数据源**机械重推**完整性事实（零产出章 raw 存在性 + 3 个 drift 文件存在性），不信任 packet 内嵌值 | fail-closed |
| F12 | 运行产物一律写 `--out <dir>`（真实运行用 `.tmp/` 下运行目录）；不写跟踪目录 | 仓库记忆约束 |

### 0.4 冻结数字（真实数据，已用冻结章节 manifest 实算核对）

- sanmingtonghui 分层人口（rule/mcq）：s1 1542/777、s2 74/59、s3 708/593、s4 291/211、s5 1320/1226、s6 1274/1187、s7 1108/843、s8 505/367、s9 1221/840；合计 8043/6103。
- k_rules（按层）：46、5、21、9、40、38、33、15、37 → **244**；k_mcq：16、5、12、5、25、24、17、**7**、17 → **128**。
- 其余三书 k：qiongtongbaojian 69/42、ditiansui 24/13、zipingzhenquan 5/5。
- 边界章（ch 1、80、81、90、163、185、245、305、347、368、383）实测：规则 **267**、MCQ **194**（逐章 14/14、1/1、2/2、15/14、28/4、40/38、35/32、15/14、12/9、81/49、24/17）。
- 总量：规则 342+267 = **609**；MCQ 128+194 = **382**；合计 **991** 项。
- 零产出章：0 规则 {25, 56, 72}；0 MCQ {25, 26, 56, 72, 112}。
- 黄金向量（冻结 SEED 编码）：
  - `sample_score("sanmingtonghui","rule",1,"smth_001_r0000") = c54f87a08f89fee93cc4f33b66f480b8c6e0c7601b100a1c306483aa2a2b2a73`
  - `expand_score("sanmingtonghui","rule",1,"smth_001_r0000") = 4eb4053ed0c04a01b5d63d5f99aa6f95911f2c0add7410524607c32514781f0a`
  - SEED bytes hex = `00a5c0de20260820`，十进制 46655431411894304。

### 0.5 文件结构

- Create: `scripts/classic_acceptance_common.py` — 冻结常量、长度前缀编码与哈希抽样键、§2.3 归一化、k 公式、DataSource（Git/Dir）、CLI flag 解析。
- Create: `scripts/classic_acceptance_sampling.py` — `sample` / `expand` 子命令；sample manifest 与 expansion manifest 生成。
- Create: `scripts/classic_acceptance_review.py` — `packet` / `validate-primary` / `validate-second` / `validate-arbitration` / `decide` / `finalize` 子命令。
- Create: `tests/classic_acceptance_fixtures.py` — 共享测试基建（非测试文件，不被收集）。
- Create: `tests/test_classic_acceptance_sampling.py` — common + sampling 单测 + 真实数据集成。
- Create: `tests/test_classic_acceptance_review.py` — packet / schema 校验 / 裁决 / 判定单测 + 真实 packet 集成。
- Create: `tests/test_classic_acceptance_e2e.py` — fake 数据端到端场景。
- Modify: `docs/superpowers/specs/2026-08-20-classic-texts-candidate-acceptance-design.md` — k 表勘误（Task 0）+ 实施计划交叉链接（Task 10）。

命名与风格：模块 `snake_case`、`from __future__ import annotations`、fail-closed `require()`、LF 序列化 `json.dumps(ensure_ascii=False, indent=2) + "\n"`（与 `generate_acceptance_manifests.py` 一致）。ruff 基线仅 E9/F821。

---

### Task 0: 设计文档 k 表勘误（公式为准）

**Files:**
- Modify: `docs/superpowers/specs/2026-08-20-classic-texts-candidate-acceptance-design.md`

- [ ] **Step 1: 修正 §4.2 两张表与 §4.4 工作量**

对设计文档做 5 处修改（`Grep` 定位 `卷十一` 行）：

1. `| 8 | 卷十一 | 347–367 | 505 | 15 | 367 | 8 |` → `| 8 | 卷十一 | 347–367 | 505 | 15 | 367 | 7 |`
2. `| 合计 | | | 8043 | **244** | 6103 | **129** |` → `| 合计 | | | 8043 | **244** | 6103 | **128** |`
3. 在"其余三书"表格（zipingzhenquan 行）之后、`### 4.3` 之前插入：

```markdown
> **勘误（2026-08-23，项目负责人裁定"公式为准"）**：上两表中卷十一层 k_mcq 原记 8，与冻结公式冲突（`367 × 2% = 7.34`，round_half_up → **7**），系残留手工值笔误。k 一律由公式派生（k_mcq(卷十一)=7），MCQ 随机合计 **128**、总量 **382**（§4.4 已同步修正）；其余 12 个 k 值与全部人口/边界计数经冻结章节 manifest 实算核对一致。抽样工具按公式复算 k 并记入 `sample_manifest.json`，不内嵌手工覆盖。
```

4. `- MCQ：随机 129+42+13+5 = **189** + 边界 194 = **383**；` → `- MCQ：随机 128+42+13+5 = **188** + 边界 194 = **382**；`
5. `- 合计 **609 规则 + 383 MCQ + 零产出/完整性项**，约 **3–5 人日**。（废弃 v2 的"约660=631"手工和。）` → `- 合计 **609 规则 + 382 MCQ + 零产出/完整性项**，约 **3–5 人日**。（废弃 v2 的"约660=631"手工和；MCQ 总量 382 系 2026-08-23 勘误，见 §4.2。）`

- [ ] **Step 2: 验证锚点测试仍通过（勘误不触碰锚点行）**

Run: `python -m pytest tests/test_generate_acceptance_manifests.py -q -k "anchor_record or design_doc"`
Expected: 全部 PASS（`test_anchor_record_matches_design_doc` 只检查锚点 OID 存在于文档，勘误行不影响）。

- [ ] **Step 3: Commit**

```bash
git add docs/superpowers/specs/2026-08-20-classic-texts-candidate-acceptance-design.md
git commit -m "docs(acceptance): k-table errata - formula over table (s8 k_mcq 8->7, MCQ total 382)"
```

---

### Task 1: 共享基础模块 + 测试基建

**Files:**
- Create: `scripts/classic_acceptance_common.py`
- Create: `tests/classic_acceptance_fixtures.py`
- Test: `tests/test_classic_acceptance_sampling.py`（本任务先建此文件，装 common 的单测；后续任务向其追加）

- [ ] **Step 1: 写失败测试（黄金向量 + 编码 + k 公式 + 归一化）**

创建 `tests/test_classic_acceptance_sampling.py`：

```python
"""Tests for the classic-texts manual-acceptance tooling (design v4.6, LOCAL_ONLY).

Layer 1: shared common module (frozen SEED encoding, k formula, §2.3
normalization, data sources). Layer 2 (appended by later tasks): sampling
unit + real-data integration. Everything runs offline; real-data tests read
the frozen candidate commit 51eb92b via `git show` (no model API, no Phase 8).
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import classic_acceptance_common as c
import classic_acceptance_fixtures as fixtures


def test_length_prefixed_no_delimiter_ambiguity():
    assert (c.length_prefixed(b"ab") + c.length_prefixed(b"c")
            != c.length_prefixed(b"a") + c.length_prefixed(b"bc"))


def test_seed_matches_design():
    assert c.SEED_BYTES == bytes.fromhex("00a5c0de20260820")
    assert int.from_bytes(c.SEED_BYTES, "big") == c.SEED == 46655431411894304


def test_score_golden_vectors():
    assert c.sample_score("sanmingtonghui", "rule", 1, "smth_001_r0000") == \
        "c54f87a08f89fee93cc4f33b66f480b8c6e0c7601b100a1c306483aa2a2b2a73"
    assert c.expand_score("sanmingtonghui", "rule", 1, "smth_001_r0000") == \
        "4eb4053ed0c04a01b5d63d5f99aa6f95911f2c0add7410524607c32514781f0a"


def test_score_stable_and_distinct():
    args = ("sanmingtonghui", "rule", 1, "smth_001_r0001")
    assert c.sample_score(*args) == c.sample_score(*args)
    assert c.sample_score(*args) != c.sample_score("sanmingtonghui", "rule", 2, "smth_001_r0001")
    assert c.sample_score(*args) != c.sample_score("qiongtongbaojian", "rule", 1, "smth_001_r0001")
    assert c.sample_score(*args) != c.sample_score("sanmingtonghui", "mcq", 1, "smth_001_r0001")
    assert c.sample_score(*args) != c.expand_score(*args)


def test_round_half_up_and_compute_k():
    assert c.round_half_up_int(734, 100) == 7       # 7.34 -> 7 (s8 mcq errata F1)
    assert c.round_half_up_int(1554, 100) == 16     # 15.54 -> 16
    assert c.round_half_up_int(242, 100) == 2       # 2.42 -> 2 (below min anyway)
    assert c.compute_k(1542, 3) == 46
    assert c.compute_k(74, 3) == 5                  # 2.22 -> 2, min 5
    assert c.compute_k(367, 2) == 7                 # errata: NOT 8
    assert c.compute_k(155, 2) == 5                 # 3.1 -> 3, min 5


def test_normalize_for_source_match():
    assert c.normalize_for_source_match("甲己 合\r\n而不 合\t") == "甲己合而不合"
    assert c.normalize_for_source_match("，。；") == "，。；"  # punctuation untouched (F: §2.3)


def test_dir_source_read_and_exists():
    base = fixtures.tmp_dir("acceptance_common")
    try:
        (base / "sub").mkdir()
        (base / "sub" / "f.txt").write_bytes("内容\n".encode("utf-8"))
        src = c.DirSource(base)
        assert src.read_bytes("sub/f.txt") == "内容\n".encode("utf-8")
        assert src.exists("sub/f.txt")
        assert not src.exists("sub/missing.txt")
        with pytest.raises(RuntimeError, match="missing path"):
            src.read_bytes("sub/missing.txt")
    finally:
        fixtures.rmtree_force(base)


def test_git_source_rejects_short_commit():
    with pytest.raises(RuntimeError, match="40-hex"):
        c.GitSource(Path("."), "51eb92b")


def test_git_source_reads_frozen_candidate():
    src = c.GitSource(fixtures.ROOT, fixtures.COMMIT)
    blob = src.read_bytes("knowledge_base/classic_texts/zipingzhenquan/all_rules.json")
    assert blob.startswith(b"[")
    assert src.exists("knowledge_base/classic_texts/zipingzhenquan/all_rules.json")
    assert not src.exists("knowledge_base/classic_texts/zipingzhenquan/DOES_NOT_EXIST.json")
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest tests/test_classic_acceptance_sampling.py -q`
Expected: collection error / `ModuleNotFoundError: No module named 'classic_acceptance_common'`

- [ ] **Step 3: 实现 `scripts/classic_acceptance_common.py`**

```python
"""Shared constants and helpers for the classic-texts manual-acceptance tooling.

Implements design v4.6 (Approved LOCAL_ONLY): §2.3 source-match
normalization, §4.1 deterministic length-prefixed hash sampling keys, §4.2
k formula (3% rules / 2% MCQ, min 5, round_half_up), and the frozen §6.2
thresholds. LOCAL_ONLY tooling: no model API, no Phase 8, no formal gate,
no remote publication.

k-table errata (2026-08-23, owner-approved "formula wins"): design §4.2
records k_mcq(stratum 8)=8, contradicting the frozen formula
(367*2% = 7.34 -> round_half_up -> 7). The FORMULA is authoritative:
k_mcq(stratum 8)=7, MCQ totals random 128 + boundary 194 = 382.
Rules stay 609 (random 342 + boundary 267).
"""
from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

BOOKS = ["sanmingtonghui", "qiongtongbaojian", "ditiansui", "zipingzhenquan"]
BOOK_ROOT = "knowledge_base/classic_texts"
BOUNDARY_CHAPTERS = [1, 80, 81, 90, 163, 185, 245, 305, 347, 368, 383]
# Design §4.2: sanmingtonghui strata (index, chapter_lo, chapter_hi).
SANMING_STRATA = [
    (1, 1, 80), (2, 81, 89), (3, 90, 162), (4, 163, 184), (5, 185, 244),
    (6, 245, 304), (7, 305, 346), (8, 347, 367), (9, 368, 383),
]
# Design §2.1: phase8 drift files whose existence is rule-1 INTEGRITY.
DRIFT_FILES = [
    f"{BOOK_ROOT}/qiongtongbaojian/all_rules.json",
    f"{BOOK_ROOT}/qiongtongbaojian/quarantine_rules.jsonl",
    f"{BOOK_ROOT}/sanmingtonghui/all_rules.json",
]
SEED = 0xA5C0DE20260820
SEED_BYTES = SEED.to_bytes(8, "big")
SEED_DECIMAL = 46655431411894304
EXPAND_TAG = bytes([0x45, 0x58, 0x50])          # b"EXP", design §6.3
K_RULE_PCT = 3
K_MCQ_PCT = 2
K_MIN = 5
STRATUM_CASCADE_PCT = 8                          # §6.2 rule 3, rules only (F4)
REJECT_PCT = 5                                   # §6.2 rule 4
EXPAND_LOW_PCT = 2                               # §6.2 rule 5
MINOR_REJECT_PCT = 15                            # §6.2 rule 4

CRITICAL_CATEGORIES = {"distortion", "answer_wrong", "unsupported",
                       "hallucination", "source_mismatch"}
MINOR_CATEGORIES = {"wording", "condition_omission", "option_noise", "citation_bias"}
VERDICTS = {"PASS", "PASS_WITH_MINOR", "FAIL"}


def require(cond, msg):
    if not cond:
        raise RuntimeError(msg)


def length_prefixed(data: bytes) -> bytes:
    """u32 big-endian length prefix; kills delimiter ambiguity (design §4.1)."""
    return len(data).to_bytes(4, "big") + data


def _lp(value: str) -> bytes:
    return length_prefixed(value.encode("utf-8"))


def sample_score(book: str, item_type: str, stratum_index: int, item_id: str) -> str:
    key = (length_prefixed(SEED_BYTES) + _lp(book) + _lp(item_type)
           + _lp(str(stratum_index)) + _lp(item_id))
    return hashlib.sha256(key).hexdigest()


def expand_score(book: str, item_type: str, stratum_index: int, item_id: str) -> str:
    key = (length_prefixed(SEED_BYTES) + length_prefixed(EXPAND_TAG) + _lp(book)
           + _lp(item_type) + _lp(str(stratum_index)) + _lp(item_id))
    return hashlib.sha256(key).hexdigest()


_WS_RE = re.compile(r"\s+", re.UNICODE)


def normalize_for_source_match(text: str) -> str:
    """Design §2.3: remove ALL Unicode whitespace; punctuation is NOT folded;
    traditional/simplified is NOT converted."""
    return _WS_RE.sub("", text)


def round_half_up_int(numerator: int, denominator: int) -> int:
    require(denominator > 0, "round_half_up_int: denominator must be positive")
    return (2 * numerator + denominator) // (2 * denominator)


def compute_k(population: int, pct: int) -> int:
    """Frozen k formula (design §4.2): max(K_MIN, round_half_up(pop*pct/100))."""
    return max(K_MIN, round_half_up_int(population * pct, 100))


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def lf_bytes(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def serialize_json(obj) -> bytes:
    """Deterministic LF JSON (same convention as generate_acceptance_manifests)."""
    return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def load_json(source, rel: str):
    return json.loads(lf_bytes(source.read_bytes(rel)).decode("utf-8"))


def load_jsonl(source, rel: str):
    lines = lf_bytes(source.read_bytes(rel)).decode("utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def parse_flags(argv):
    """--name value pairs; repeatable flags collect into lists."""
    flags = {}
    positional = []
    i = 0
    while i < len(argv):
        arg = argv[i]
        if arg.startswith("--"):
            name = arg[2:]
            value = argv[i + 1] if i + 1 < len(argv) else None
            flags.setdefault(name, []).append(value)
            i += 2
        else:
            positional.append(arg)
            i += 1
    return flags, positional


def flag1(flags, name):
    values = flags.get(name) or []
    require(len(values) == 1, f"--{name} must be given exactly once (got {len(values)})")
    require(bool(values[0]), f"--{name} requires a value")
    return values[0]


def flag_opt(flags, name):
    values = flags.get(name) or []
    require(len(values) <= 1, f"--{name} may be given at most once")
    return values[0] if values and values[0] else None


def flagn(flags, name):
    return [v for v in (flags.get(name) or []) if v]


class DirSource:
    """Filesystem data source (fake/test runs and offline inspection)."""
    kind = "dir"

    def __init__(self, root):
        self.root = Path(root)

    def read_bytes(self, rel: str) -> bytes:
        path = self.root / rel
        if not path.is_file():
            raise RuntimeError(f"data source missing path: {rel}")
        return path.read_bytes()

    def exists(self, rel: str) -> bool:
        return (self.root / rel).is_file()


class GitSource:
    """Reads candidate data via `git show <commit>:<path>` (LF blob bytes)."""
    kind = "git"

    def __init__(self, repo_root, commit: str):
        self.repo = Path(repo_root)
        require(re.fullmatch(r"[0-9a-f]{40}", commit),
                "GitSource commit must be a full 40-hex sha")
        self.commit = commit

    def _git(self, args, check=True):
        result = subprocess.run(["git", "-C", str(self.repo)] + args, capture_output=True)
        if check and result.returncode != 0:
            raise RuntimeError(
                f"git {' '.join(args)} failed: "
                f"{result.stderr.decode('utf-8', 'replace')[:300]}")
        return result

    def read_bytes(self, rel: str) -> bytes:
        return self._git(["show", f"{self.commit}:{rel}"]).stdout

    def exists(self, rel: str) -> bool:
        result = self._git(["cat-file", "-t", f"{self.commit}:{rel}"], check=False)
        return result.returncode == 0 and result.stdout.decode("utf-8").strip() == "blob"


def build_source(flags):
    """Exactly one of --candidate-commit <40-hex> / --data-root <dir>."""
    commit = flag_opt(flags, "candidate-commit")
    data_root = flag_opt(flags, "data-root")
    require(bool(commit) != bool(data_root),
            "exactly one of --candidate-commit <40-hex> or --data-root <dir> is required")
    if commit:
        require(re.fullmatch(r"[0-9a-f]{40}", commit),
                "--candidate-commit must be a full 40-hex sha")
        return (GitSource(Path(__file__).resolve().parents[1], commit),
                {"kind": "git", "candidate_commit": commit})
    return DirSource(data_root), {"kind": "dir", "root": str(data_root)}
```

- [ ] **Step 4: 实现 `tests/classic_acceptance_fixtures.py`**

```python
"""Shared fixtures for the classic-texts manual-acceptance tooling tests.

Everything runs offline: tiny synthetic datasets live under gitignored .tmp/
(NEVER pytest tmp dirs - sandbox permission issues), the big fake dataset
(Task appended later) reproduces the EXACT real populations/strata/boundary/
zero-chapter counts, and real-data tests read the frozen candidate commit
via `git show`. Not collected by pytest (no test_ prefix).
"""
import json
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
COMMIT = "51eb92b5e332fd425e241c940ec4c45c243db6ed"
REAL_CHMAN = ROOT / "docs/superpowers/specs/2026-08-20-classic-texts-chapter-identity-manifest.json"
REAL_IDENTITY = ROOT / "docs/superpowers/specs/2026-08-20-classic-texts-candidate-identity-manifest.json"
REAL_ANCHOR = ROOT / "docs/superpowers/specs/2026-08-20-classic-texts-freeze-anchor-record.json"

sys.path.insert(0, str(SCRIPTS))
import classic_acceptance_common as c  # noqa: E402


def rmtree_force(path):
    def _chmod_retry(func, p, _exc):
        try:
            os.chmod(p, 0o700)
            func(p)
        except OSError:
            pass
    shutil.rmtree(path, onerror=_chmod_retry)


def tmp_dir(prefix):
    path = ROOT / ".tmp" / f"{prefix}_{uuid.uuid4().hex[:8]}"
    path.mkdir(parents=True, exist_ok=True)
    return path


def run_cli(script, *args):
    result = subprocess.run([sys.executable, str(SCRIPTS / script), *args],
                            capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
    assert result.returncode == 0, \
        f"{script} {' '.join(args)} failed:\n{result.stdout}\n{result.stderr}"
    return result.stdout


def sha256_file(path):
    return c.sha256_bytes(c.lf_bytes(Path(path).read_bytes()))


def write_json(path, obj):
    Path(path).write_bytes((json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def finding(severity, category):
    return {"severity": severity, "category": category, "evidence_text": "evidence",
            "note": "", "reviewer": "reviewer-1", "reviewed_at": "2026-08-23T00:00:00"}


def critical():
    return finding("critical", "distortion")


def minor():
    return finding("minor", "wording")


# ---- tiny dataset: 4 sanmingtonghui chapters (1,2,3 in stratum 1; 85 in
# stratum 2; ch1 is a boundary chapter) + 8 rules / 8 mcqs per other book.
# Sampling totals: rules random 25 (s1:5, s2:5, others:5*3) + boundary 2 = 27;
# mcq likewise 27; packet items 54.
TINY_CHAPTERS = {1: (2, 2), 2: (6, 6), 3: (6, 6), 85: (6, 6)}
TINY_SNAP = "knowledge_base/classic_texts/sanmingtonghui/formal/source_snapshots/" + "e" * 64


def build_tiny_dataset(base):
    base = Path(base)
    rules, mcqs, chapters = [], [], []
    for ci, (nr, nm) in sorted(TINY_CHAPTERS.items()):
        raw_rel = f"{TINY_SNAP}/extracted/raw_{ci:03d}.txt"
        p = base / raw_rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"第{ci}章 原文 甲乙丙丁。\n", encoding="utf-8", newline="\n")
        rule_ids = [f"tiny_{ci:03d}_r{i:03d}" for i in range(nr)]
        mcq_ids = [f"tiny_{ci:03d}_m{i:03d}" for i in range(nm)]
        chapters.append({"chapter_index": ci, "title": f"第{ci}章", "is_legacy": ci <= 80,
                         "raw_source_path": raw_rel, "rule_ids": rule_ids, "mcq_ids": mcq_ids,
                         "rule_count": nr, "mcq_count": nm,
                         "zero_rule": nr == 0, "zero_mcq": nm == 0})
        for i in range(nr):
            rules.append({"id": f"tiny_{ci:03d}_r{i:03d}", "category": "测试", "subject": "测试",
                          "condition": "测试条件", "rule": f"第{ci}章规则{i}。",
                          "original_text": "原文 甲乙丙丁", "source_book": "三命通会",
                          "source_chapter": str(ci)})
        for i in range(nm):
            mcqs.append({"question": f"第{ci}章问题{i}？",
                         "options": {"A": "对", "B": "错", "C": "否", "D": "疑"},
                         "answer": "A", "explanation": "解释。", "difficulty": "初级",
                         "category": "测试", "source_rule_id": f"tiny_{ci:03d}_r000",
                         "id": f"tiny_{ci:03d}_m{i:03d}"})
    sm_dir = base / "knowledge_base" / "classic_texts" / "sanmingtonghui"
    write_json(sm_dir / "all_rules.json", rules)
    (sm_dir / "all_mcq.jsonl").write_bytes(
        "".join(json.dumps(m, ensure_ascii=False) + "\n" for m in mcqs).encode("utf-8"))
    for book in ("qiongtongbaojian", "ditiansui", "zipingzhenquan"):
        bdir = base / "knowledge_base" / "classic_texts" / book
        bdir.mkdir(parents=True, exist_ok=True)
        brules = [{"id": f"{book}_r{i:03d}", "category": "测试", "subject": "测试",
                   "condition": "测试", "rule": f"{book}规则{i}。",
                   "original_text": f"{book}原文{i}", "source_book": book,
                   "source_chapter": f"一、{book}节{i}"} for i in range(8)]
        bmcqs = [{"question": f"{book}问题{i}？",
                  "options": {"A": "对", "B": "错", "C": "否", "D": "疑"},
                  "answer": "A", "explanation": "解释。", "difficulty": "初级",
                  "category": "测试", "source_rule_id": f"{book}_r{i:03d}",
                  "id": f"{book}_m{i:03d}"} for i in range(8)]
        write_json(bdir / "all_rules.json", brules)
        (bdir / "all_mcq.jsonl").write_bytes(
            "".join(json.dumps(m, ensure_ascii=False) + "\n" for m in bmcqs).encode("utf-8"))
    (base / "knowledge_base" / "classic_texts" / "qiongtongbaojian"
     / "quarantine_rules.jsonl").write_bytes(b'{"id": "tiny_q_1"}\n')
    chman = {"schema_version": "1.0", "chapter_count": len(chapters),
             "zero_rule_chapters": [], "zero_mcq_chapters": [], "chapters": chapters}
    chman_path = base / "chapter_manifest.json"
    write_json(chman_path, chman)
    return base, chman_path
```

- [ ] **Step 5: 运行测试确认通过**

Run: `python -m pytest tests/test_classic_acceptance_sampling.py -q`
Expected: 10 passed

- [ ] **Step 6: Commit**

```bash
git add scripts/classic_acceptance_common.py tests/classic_acceptance_fixtures.py tests/test_classic_acceptance_sampling.py
git commit -m "feat(acceptance): shared constants, hash sampling keys, data sources"
```

---

### Task 2: 确定性抽样 + sample manifest（`sample` 子命令）

**Files:**
- Create: `scripts/classic_acceptance_sampling.py`
- Test: `tests/test_classic_acceptance_sampling.py`（追加）

- [ ] **Step 1: 写失败测试（tiny 单测 + 真实数据集成）**

向 `tests/test_classic_acceptance_sampling.py` 追加：

```python
import json

import classic_acceptance_sampling as sampling


def test_tiny_sample_totals_and_disjoint():
    base = fixtures.tmp_dir("acceptance_tiny")
    try:
        data, chman_path = fixtures.build_tiny_dataset(base)
        man, chman_sha = sampling.load_chapter_manifest(chman_path)
        source = c.DirSource(data)
        manifest = sampling.build_sample_manifest(
            man, source, {"kind": "dir", "root": str(data)}, chman_sha)
        assert manifest["totals"] == {"rule": {"random": 25, "boundary": 2, "total": 27},
                                      "mcq": {"random": 25, "boundary": 2, "total": 27}}
        assert manifest["k_table"]["sanmingtonghui"] == {"rule": {"1": 5, "2": 5},
                                                         "mcq": {"1": 5, "2": 5}}
        assert manifest["k_table"]["qiongtongbaojian"] == {"rule": {"1": 5}, "mcq": {"1": 5}}
        assert manifest["boundary_samples"]["sanmingtonghui"]["rule"] == \
            ["tiny_001_r000", "tiny_001_r001"]
        bset = (set(manifest["boundary_samples"]["sanmingtonghui"]["rule"])
                | set(manifest["boundary_samples"]["sanmingtonghui"]["mcq"]))
        for book in c.BOOKS:
            for item_type in ("rule", "mcq"):
                for ids in manifest["samples"][book][item_type].values():
                    assert not (set(ids) & bset)
        again = sampling.build_sample_manifest(
            man, source, {"kind": "dir", "root": str(data)}, chman_sha)
        assert c.serialize_json(again) == c.serialize_json(manifest)
        # selection matches an independent recomputation over the same primitives
        eligible = [f"tiny_002_r{i:03d}" for i in range(6)] + \
                   [f"tiny_003_r{i:03d}" for i in range(6)]
        expected = sorted(sorted(eligible,
                                 key=lambda i: (c.sample_score("sanmingtonghui", "rule", 1, i), i))[:5])
        assert manifest["samples"]["sanmingtonghui"]["rule"]["1"] == expected
        assert manifest["chapter_manifest_sha256"] == fixtures.sha256_file(chman_path)
        assert manifest["normalization"]["function"] == "normalize_for_source_match"
    finally:
        fixtures.rmtree_force(base)


def test_load_chapter_manifest_rejects_bad_structures():
    base = fixtures.tmp_dir("acceptance_chman")
    try:
        bad_dup = {"chapters": [
            {"chapter_index": 1, "raw_source_path": "a.txt", "rule_ids": ["r1"], "mcq_ids": []},
            {"chapter_index": 1, "raw_source_path": "a.txt", "rule_ids": [], "mcq_ids": []}]}
        p = base / "dup.json"
        fixtures.write_json(p, bad_dup)
        with pytest.raises(RuntimeError, match="duplicate chapter_index"):
            sampling.load_chapter_manifest(p)
        bad_twice = {"chapters": [
            {"chapter_index": 1, "raw_source_path": "a.txt", "rule_ids": ["r1"], "mcq_ids": []},
            {"chapter_index": 2, "raw_source_path": "b.txt", "rule_ids": ["r1"], "mcq_ids": []}]}
        p2 = base / "twice.json"
        fixtures.write_json(p2, bad_twice)
        with pytest.raises(RuntimeError, match="multiple chapters"):
            sampling.load_chapter_manifest(p2)
    finally:
        fixtures.rmtree_force(base)


def test_tiny_cli_sample():
    base = fixtures.tmp_dir("acceptance_tiny_cli")
    try:
        data, chman_path = fixtures.build_tiny_dataset(base)
        out = base / "out"
        fixtures.run_cli("classic_acceptance_sampling.py", "sample",
                         "--chapter-manifest", str(chman_path),
                         "--data-root", str(data), "--out", str(out))
        manifest = fixtures.read_json(out / "sample_manifest_v1.json")
        assert manifest["totals"]["rule"]["total"] == 27
        assert manifest["chapter_manifest_sha256"] == fixtures.sha256_file(chman_path)
        assert manifest["generator"]["path"] == "scripts/classic_acceptance_sampling.py"
        assert len(manifest["generator"]["sha256_lf"]) == 64
        assert len(manifest["generator"]["blob_oid"]) == 40
        assert manifest["seed"] == {"hex": "00a5c0de20260820", "decimal": 46655431411894304}
    finally:
        fixtures.rmtree_force(base)


# ---- real-data integration (offline: git show on the frozen candidate commit)

@pytest.fixture(scope="module")
def real_manifest():
    man, chman_sha = sampling.load_chapter_manifest(fixtures.REAL_CHMAN)
    source = c.GitSource(fixtures.ROOT, fixtures.COMMIT)
    desc = {"kind": "git", "candidate_commit": fixtures.COMMIT}
    return sampling.build_sample_manifest(man, source, desc, chman_sha), chman_sha


def test_real_totals_and_k(real_manifest):
    manifest, _ = real_manifest
    assert manifest["totals"] == {"rule": {"random": 342, "boundary": 267, "total": 609},
                                  "mcq": {"random": 128, "boundary": 194, "total": 382}}  # 129-1 (F1 errata)
    assert manifest["k_table"]["sanmingtonghui"]["rule"] == {
        "1": 46, "2": 5, "3": 21, "4": 9, "5": 40, "6": 38, "7": 33, "8": 15, "9": 37}
    assert manifest["k_table"]["sanmingtonghui"]["mcq"] == {
        "1": 16, "2": 5, "3": 12, "4": 5, "5": 25, "6": 24, "7": 17, "8": 7, "9": 17}
    assert manifest["k_table"]["qiongtongbaojian"] == {"rule": {"1": 69}, "mcq": {"1": 42}}
    assert manifest["k_table"]["ditiansui"] == {"rule": {"1": 24}, "mcq": {"1": 13}}
    assert manifest["k_table"]["zipingzhenquan"] == {"rule": {"1": 5}, "mcq": {"1": 5}}


def test_real_boundary_and_disjoint(real_manifest):
    manifest, _ = real_manifest
    chman = json.loads(c.lf_bytes(fixtures.REAL_CHMAN.read_bytes()).decode("utf-8"))
    expected = {"rule": [], "mcq": []}
    for ch in chman["chapters"]:
        if ch["chapter_index"] in c.BOUNDARY_CHAPTERS:
            expected["rule"].extend(ch["rule_ids"])
            expected["mcq"].extend(ch["mcq_ids"])
    assert manifest["boundary_samples"]["sanmingtonghui"] == {
        "rule": sorted(expected["rule"]), "mcq": sorted(expected["mcq"])}
    bset = set(expected["rule"]) | set(expected["mcq"])
    for book in c.BOOKS:
        for item_type in ("rule", "mcq"):
            for ids in manifest["samples"][book][item_type].values():
                assert not (set(ids) & bset)


def test_real_bindings_to_frozen_chain(real_manifest):
    manifest, chman_sha = real_manifest
    anchor = json.loads(fixtures.REAL_ANCHOR.read_text(encoding="utf-8"))
    assert chman_sha == anchor["manifests"][
        "2026-08-20-classic-texts-chapter-identity-manifest.json"]
    identity_sha = c.sha256_bytes(c.lf_bytes(fixtures.REAL_IDENTITY.read_bytes()))
    assert identity_sha == anchor["manifests"][
        "2026-08-20-classic-texts-candidate-identity-manifest.json"]
    identity = json.loads(fixtures.REAL_IDENTITY.read_text(encoding="utf-8"))
    frozen = {f["path"]: f["sha256_lf"] for f in identity["groups"]["output_files"]}
    assert manifest["data_file_sha256_lf"] == frozen
    common_path = Path(__file__).resolve().parents[1] / "scripts" / "classic_acceptance_common.py"
    assert manifest["normalization"]["sha256_lf"] == \
        c.sha256_bytes(c.lf_bytes(common_path.read_bytes()))


def test_real_determinism(real_manifest):
    manifest, _ = real_manifest
    man, chman_sha = sampling.load_chapter_manifest(fixtures.REAL_CHMAN)
    source = c.GitSource(fixtures.ROOT, fixtures.COMMIT)
    again = sampling.build_sample_manifest(
        man, source, {"kind": "git", "candidate_commit": fixtures.COMMIT}, chman_sha)
    assert c.serialize_json(again) == c.serialize_json(manifest)
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest tests/test_classic_acceptance_sampling.py -q`
Expected: `ModuleNotFoundError: No module named 'classic_acceptance_sampling'`

- [ ] **Step 3: 实现 `scripts/classic_acceptance_sampling.py`（本任务实现 `sample`；`expand` 由 Task 7 追加）**

```python
"""Deterministic sampling for the classic-texts manual acceptance (design
v4.6, Approved LOCAL_ONLY; §4 initial sampling, §6.3 expansion).

Subcommands:
    sample   initial sample manifest: per-stratum random samples + mandatory
             boundary items (all rules/MCQs of the boundary chapters)
    expand   (added later) expansion-round manifest for (book, type) pairs a
             decision report marked EXPAND

Deterministic: sha256 over length-prefixed fields with the frozen SEED;
identical inputs produce byte-identical manifests (LF JSON). k is always
derived from the frozen formula (never a hand-listed table). LOCAL_ONLY
tooling: no model API, no Phase 8, no formal gate, no remote publication.
"""
from __future__ import annotations

import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import classic_acceptance_common as c

SAMPLING_ALGO_VERSION = "1.0"
GENERATOR_PATH = "scripts/classic_acceptance_sampling.py"


def stratum_of(book: str, chapter_index) -> int:
    """sanmingtonghui: chapter-range strata; other books: single stratum 1 (F2)."""
    if book != "sanmingtonghui":
        return 1
    for index, lo, hi in c.SANMING_STRATA:
        if lo <= chapter_index <= hi:
            return index
    raise RuntimeError(f"chapter {chapter_index!r} outside sanmingtonghui strata")


def load_chapter_manifest(path) -> tuple:
    """Parse + structurally validate the (frozen) chapter manifest.
    Returns (manifest, sha256_of_lf_bytes)."""
    data = c.lf_bytes(Path(path).read_bytes())
    man = json.loads(data.decode("utf-8"))
    chapters = man.get("chapters")
    c.require(isinstance(chapters, list) and chapters,
              "chapter manifest: chapters[] missing/empty")
    seen_ci, seen_rule, seen_mcq = set(), set(), set()
    for ch in chapters:
        ci = ch.get("chapter_index")
        c.require(isinstance(ci, int), f"chapter_index not int: {ci!r}")
        c.require(ci not in seen_ci, f"duplicate chapter_index {ci}")
        seen_ci.add(ci)
        c.require(ch.get("raw_source_path"), f"chapter {ci}: raw_source_path missing")
        for key in ("rule_ids", "mcq_ids"):
            c.require(isinstance(ch.get(key), list), f"chapter {ci}: {key} not a list")
        for rid in ch["rule_ids"]:
            c.require(rid not in seen_rule, f"rule {rid} mapped to multiple chapters")
            seen_rule.add(rid)
        for mid in ch["mcq_ids"]:
            c.require(mid not in seen_mcq, f"mcq {mid} mapped to multiple chapters")
            seen_mcq.add(mid)
    return man, c.sha256_bytes(data)


def load_universe(chapter_manifest, source):
    """{(book, type): {item_id: chapter_index|None}} + sha256_lf per data file.

    sanmingtonghui membership comes from the chapter manifest (authoritative);
    the book files are cross-checked against it. Other books map to stratum 1
    with chapter None."""
    universe = {}
    file_shas = {}
    sm_rules, sm_mcqs = {}, {}
    for ch in chapter_manifest["chapters"]:
        for rid in ch["rule_ids"]:
            sm_rules[rid] = ch["chapter_index"]
        for mid in ch["mcq_ids"]:
            sm_mcqs[mid] = ch["chapter_index"]
    universe[("sanmingtonghui", "rule")] = sm_rules
    universe[("sanmingtonghui", "mcq")] = sm_mcqs
    for book in c.BOOKS:
        rules_rel = f"{c.BOOK_ROOT}/{book}/all_rules.json"
        mcq_rel = f"{c.BOOK_ROOT}/{book}/all_mcq.jsonl"
        rules_bytes = source.read_bytes(rules_rel)
        file_shas[rules_rel] = c.sha256_bytes(c.lf_bytes(rules_bytes))
        file_shas[mcq_rel] = c.sha256_bytes(c.lf_bytes(source.read_bytes(mcq_rel)))
        rule_ids = [r["id"] for r in json.loads(rules_bytes.decode("utf-8"))]
        mcq_ids = [m["id"] for m in c.load_jsonl(source, mcq_rel)]
        c.require(len(rule_ids) == len(set(rule_ids)), f"{book}: duplicate rule ids")
        c.require(len(mcq_ids) == len(set(mcq_ids)), f"{book}: duplicate mcq ids")
        if book == "sanmingtonghui":
            c.require(set(rule_ids) == set(sm_rules),
                      "sanmingtonghui: all_rules.json ids != chapter manifest rule_ids")
            c.require(set(mcq_ids) == set(sm_mcqs),
                      "sanmingtonghui: all_mcq.jsonl ids != chapter manifest mcq_ids")
        else:
            universe[(book, "rule")] = {iid: None for iid in rule_ids}
            universe[(book, "mcq")] = {iid: None for iid in mcq_ids}
    return universe, file_shas


def boundary_items(chapter_manifest):
    """All rule/mcq ids of the boundary chapters (design §4.3)."""
    out = {"rule": [], "mcq": []}
    for ch in chapter_manifest["chapters"]:
        if ch["chapter_index"] in c.BOUNDARY_CHAPTERS:
            out["rule"].extend(ch["rule_ids"])
            out["mcq"].extend(ch["mcq_ids"])
    return {"rule": sorted(out["rule"]), "mcq": sorted(out["mcq"])}


def compute_k_table(book: str, item_type: str, population: dict) -> dict:
    """k per stratum from FULL stratum populations (frozen formula, F1)."""
    pops = defaultdict(int)
    for iid, chapter in population.items():
        pops[stratum_of(book, chapter)] += 1
    pct = c.K_RULE_PCT if item_type == "rule" else c.K_MCQ_PCT
    return {s: c.compute_k(n, pct) for s, n in sorted(pops.items())}


def take_random_sample(book: str, item_type: str, population: dict, exclude: set, k_table: dict) -> dict:
    """Top-k by (sample_score, item_id) among non-excluded items, per stratum
    (design §4.1/§4.3: random frame excludes boundary items)."""
    eligible = defaultdict(list)
    for iid, chapter in population.items():
        if iid not in exclude:
            eligible[stratum_of(book, chapter)].append(iid)
    samples = {}
    for stratum in sorted(eligible):
        ranked = sorted(eligible[stratum],
                        key=lambda iid: (c.sample_score(book, item_type, stratum, iid), iid))
        k = k_table[stratum]
        c.require(len(ranked) >= k,
                  f"{book}/{item_type} stratum {stratum}: only {len(ranked)} "
                  f"non-boundary items for k={k}")
        samples[stratum] = sorted(ranked[:k])
    return samples


def generator_identity():
    data = c.lf_bytes(Path(__file__).read_bytes())
    result = subprocess.run(
        ["git", "-C", str(Path(__file__).resolve().parents[1]), "hash-object", "--stdin"],
        input=data, capture_output=True)
    c.require(result.returncode == 0, "git hash-object failed")
    return {"path": GENERATOR_PATH, "sha256_lf": c.sha256_bytes(data),
            "blob_oid": result.stdout.decode("utf-8").strip(),
            "algorithm_version": SAMPLING_ALGO_VERSION}


def build_sample_manifest(chapter_manifest, source, source_desc, chman_sha):
    universe, file_shas = load_universe(chapter_manifest, source)
    boundary = boundary_items(chapter_manifest)
    samples, k_table, strata_info = {}, {}, {}
    for book in c.BOOKS:
        samples[book] = {}
        k_table[book] = {}
        populations = {}
        for item_type in ("rule", "mcq"):
            population = universe[(book, item_type)]
            pops = defaultdict(int)
            for iid, chapter in population.items():
                pops[stratum_of(book, chapter)] += 1
            populations[item_type] = pops
            kt = compute_k_table(book, item_type, population)
            k_table[book][item_type] = {str(s): k for s, k in kt.items()}
            exclude = set(boundary["rule"] if item_type == "rule" else boundary["mcq"])
            picked = take_random_sample(book, item_type, population, exclude, kt)
            samples[book][item_type] = {str(s): ids for s, ids in picked.items()}
        strata_info[book] = [
            {"index": s,
             "population": {"rule": populations["rule"].get(s, 0),
                            "mcq": populations["mcq"].get(s, 0)}}
            for s in sorted(set(populations["rule"]) | set(populations["mcq"]))]
    totals = {}
    for item_type in ("rule", "mcq"):
        random_total = sum(len(ids) for book in c.BOOKS
                           for ids in samples[book][item_type].values())
        totals[item_type] = {"random": random_total, "boundary": len(boundary[item_type]),
                             "total": random_total + len(boundary[item_type])}
    boundary_by_book = {book: {"rule": [], "mcq": []} for book in c.BOOKS}
    boundary_by_book["sanmingtonghui"] = boundary
    return {
        "schema_version": "1.0",
        "kind": "sample_manifest_v1",
        "algorithm_version": SAMPLING_ALGO_VERSION,
        "seed": {"hex": c.SEED_BYTES.hex(), "decimal": c.SEED_DECIMAL},
        "data_source": source_desc,
        "chapter_manifest_sha256": chman_sha,
        "data_file_sha256_lf": file_shas,
        "generator": generator_identity(),
        "normalization": {
            "module": "scripts/classic_acceptance_common.py",
            "function": "normalize_for_source_match",
            "sha256_lf": c.sha256_bytes(c.lf_bytes(
                (Path(__file__).parent / "classic_acceptance_common.py").read_bytes())),
        },
        "strata": strata_info,
        "k_table": k_table,
        "boundary_chapters": c.BOUNDARY_CHAPTERS,
        "samples": samples,
        "boundary_samples": boundary_by_book,
        "totals": totals,
    }


def cmd_sample(argv):
    flags, _ = c.parse_flags(argv)
    chman_path = c.flag1(flags, "chapter-manifest")
    out_dir = Path(c.flag1(flags, "out"))
    source, source_desc = c.build_source(flags)
    chapter_manifest, chman_sha = load_chapter_manifest(chman_path)
    manifest = build_sample_manifest(chapter_manifest, source, source_desc, chman_sha)
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = c.serialize_json(manifest)
    path = out_dir / "sample_manifest_v1.json"
    path.write_bytes(payload)
    print("sample manifest:", path)
    print("sha256:", c.sha256_bytes(payload))
    print("totals:", manifest["totals"])


def main(argv):
    c.require(argv, "usage: classic_acceptance_sampling.py <sample|expand> [flags]")
    cmd = argv[0]
    try:
        if cmd == "sample":
            cmd_sample(argv[1:])
        else:
            raise RuntimeError(f"unknown subcommand: {cmd!r} (expected sample|expand)")
    except RuntimeError as e:
        print(f"{cmd} FAILED: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m pytest tests/test_classic_acceptance_sampling.py -q`
Expected: 全部通过（含真实数据 4 项：609/382、k 表、边界 267/194、锚点/身份绑定、确定性）

- [ ] **Step 5: Commit**

```bash
git add scripts/classic_acceptance_sampling.py tests/test_classic_acceptance_sampling.py
git commit -m "feat(acceptance): deterministic initial sampling + sample manifest"
```

---

### Task 3: 审核包生成（`packet` 子命令）

**Files:**
- Create: `scripts/classic_acceptance_review.py`
- Test: `tests/test_classic_acceptance_review.py`（新建）

- [ ] **Step 1: 写失败测试（tiny packet + 真实 packet）**

创建 `tests/test_classic_acceptance_review.py`：

```python
"""Tests for the classic-texts manual-acceptance review tooling (packet,
schema validation, adjudication, decision state machine, final package).

Unit tests run on tiny synthetic fixtures under .tmp/; the real-packet test
reads the frozen candidate commit via `git show` (offline, no model API).
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import classic_acceptance_common as c
import classic_acceptance_fixtures as fixtures
import classic_acceptance_sampling as sampling
import classic_acceptance_review as review


@pytest.fixture(scope="module")
def tiny():
    base = fixtures.tmp_dir("acceptance_review_tiny")
    data, chman_path = fixtures.build_tiny_dataset(base)
    man, chman_sha = sampling.load_chapter_manifest(chman_path)
    source = c.DirSource(data)
    sm = sampling.build_sample_manifest(
        man, source, {"kind": "dir", "root": str(data)}, chman_sha)
    yield base, data, chman_path, man, source, sm
    fixtures.rmtree_force(base)


def test_packet_tiny(tiny):
    base, data, chman_path, man, source, sm = tiny
    sm_sha = c.sha256_bytes(c.serialize_json(sm))
    packet = review.build_packet(sm, [], man, source, sm_sha, [])
    assert packet["sample_manifest_sha256"] == sm_sha
    assert packet["expansion_manifests_sha256"] == []
    assert len(packet["items"]) == 54
    expected_keys = set()
    for book in c.BOOKS:
        for item_type in ("rule", "mcq"):
            for ids in sm["samples"][book][item_type].values():
                expected_keys.update((book, item_type, i) for i in ids)
    for item_type in ("rule", "mcq"):
        expected_keys.update(("sanmingtonghui", item_type, i)
                             for i in sm["boundary_samples"]["sanmingtonghui"][item_type])
    assert {(e["book"], e["type"], e["id"]) for e in packet["items"]} == expected_keys
    mcq_entries = [e for e in packet["items"] if e["type"] == "mcq"]
    assert all("source_rule" in e for e in mcq_entries)
    assert all(e["source_rule"]["id"] == e["content"]["source_rule_id"] for e in mcq_entries)
    sm_entries = [e for e in packet["items"] if e["book"] == "sanmingtonghui"]
    assert all(e["source_chapter"] in (1, 2, 3, 85) for e in sm_entries)
    assert all(e["boundary"] == (e["source_chapter"] == 1) for e in sm_entries)
    assert set(packet["chapters"]) == {"1", "2", "3", "85"}
    assert packet["chapters"]["1"]["raw_text"].startswith("第1章")
    assert packet["chapters"]["1"]["raw_source_path"].endswith("raw_001.txt")
    sm_all = [e for e in packet["items"] if e["book"] == "sanmingtonghui"]
    assert all(e["original_text_in_raw"] for e in sm_all)   # §2.3 hint (fake data matches)
    assert packet["integrity"]["zero_output_chapters"] == []
    assert packet["integrity"]["source_missing_chapters"] == []
    assert packet["integrity"]["missing_drift_files"] == []
    assert all(d["exists"] for d in packet["integrity"]["drift_files"])
    assert packet["generator"]["path"] == "scripts/classic_acceptance_review.py"
    # byte-deterministic
    again = review.build_packet(sm, [], man, source, sm_sha, [])
    assert c.serialize_json(again) == c.serialize_json(packet)


def test_packet_cli_tiny(tiny):
    base, data, chman_path, man, source, sm = tiny
    sm_path = base / "sample_manifest_v1.json"
    sm_path.write_bytes(c.serialize_json(sm))
    out = base / "packet_out"
    fixtures.run_cli("classic_acceptance_review.py", "packet",
                     "--sample-manifest", str(sm_path),
                     "--chapter-manifest", str(chman_path),
                     "--data-root", str(data), "--out", str(out))
    packet = fixtures.read_json(out / "review_packet_v1.json")
    assert len(packet["items"]) == 54
    assert packet["sample_manifest_sha256"] == fixtures.sha256_file(sm_path)


@pytest.fixture(scope="module")
def real_packet():
    man, chman_sha = sampling.load_chapter_manifest(fixtures.REAL_CHMAN)
    source = c.GitSource(fixtures.ROOT, fixtures.COMMIT)
    sm = sampling.build_sample_manifest(
        man, source, {"kind": "git", "candidate_commit": fixtures.COMMIT}, chman_sha)
    packet = review.build_packet(
        sm, [], man, source, c.sha256_bytes(c.serialize_json(sm)), [])
    return packet, sm


def test_real_packet(real_packet):
    packet, sm = real_packet
    assert len(packet["items"]) == 991  # 609 rules + 382 mcq (F1 errata)
    assert [z["chapter_index"] for z in packet["integrity"]["zero_output_chapters"]] == \
        [25, 26, 56, 72, 112]
    assert all(z["raw_exists"] for z in packet["integrity"]["zero_output_chapters"])
    assert packet["integrity"]["source_missing_chapters"] == []
    assert packet["integrity"]["missing_drift_files"] == []
    assert all(d["exists"] for d in packet["integrity"]["drift_files"])
    for e in packet["items"]:
        assert e["content"]["id"] == e["id"]
        if e["type"] == "mcq":
            assert e["source_rule"]["id"] == e["content"]["source_rule_id"]
        if e["book"] == "sanmingtonghui":
            assert packet["chapters"][str(e["source_chapter"])]["raw_text"] is not None
            assert isinstance(e["original_text_in_raw"], bool)   # hint, judgment stays human
    assert all(ch["raw_text"] is not None for ch in packet["chapters"].values())
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest tests/test_classic_acceptance_review.py -q`
Expected: `ModuleNotFoundError: No module named 'classic_acceptance_review'`

- [ ] **Step 3: 实现 `scripts/classic_acceptance_review.py`（本任务：骨架 + `packet`）**

```python
"""Review tooling for the classic-texts manual acceptance (design v4.6,
Approved LOCAL_ONLY; §5 findings, §6 decision state machine, §8 receipt chain).

Subcommands:
    packet               generate the human-review packet (items + raw texts
                         + mechanical integrity report)
    validate-primary     (added later) validate primary_review_package_v1.json
    validate-second      (added later) validate second_review_receipt_v1.json
    validate-arbitration (added later) validate arbitration_receipt_v1.json
    decide               (added later) adjudicate + run the frozen state machine
    finalize             (added later) assemble final_acceptance_package_v1.json

All thresholds use integer cross-multiplication (no floats). All artifacts
are LF-deterministic JSON written to --out. LOCAL_ONLY tooling: no model API,
no Phase 8, no formal gate, no remote publication, no audit tag.
"""
from __future__ import annotations

import json
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import classic_acceptance_common as c
import classic_acceptance_sampling as sampling

REVIEW_ALGO_VERSION = "1.0"
REVIEW_GENERATOR_PATH = "scripts/classic_acceptance_review.py"


def load_json_file(path):
    return json.loads(c.lf_bytes(Path(path).read_bytes()).decode("utf-8"))


def sha256_file(path):
    return c.sha256_bytes(c.lf_bytes(Path(path).read_bytes()))


def review_generator_identity():
    data = c.lf_bytes(Path(__file__).read_bytes())
    result = subprocess.run(
        ["git", "-C", str(Path(__file__).resolve().parents[1]), "hash-object", "--stdin"],
        input=data, capture_output=True)
    c.require(result.returncode == 0, "git hash-object failed")
    return {"path": REVIEW_GENERATOR_PATH, "sha256_lf": c.sha256_bytes(data),
            "blob_oid": result.stdout.decode("utf-8").strip(),
            "algorithm_version": REVIEW_ALGO_VERSION}


def integrity_check(chapter_manifest, source):
    """Design §6.2 rule 1 (mechanical, re-derived from the data source, F11):
    zero-output chapters' raw_source_path existence + phase8 drift files."""
    zero_chs = [ch for ch in chapter_manifest["chapters"]
                if ch.get("zero_rule") or ch.get("zero_mcq")]
    return {
        "zero_output_chapters": [
            {"chapter_index": ch["chapter_index"],
             "raw_source_path": ch["raw_source_path"],
             "raw_exists": source.exists(ch["raw_source_path"]),
             "zero_rule": bool(ch.get("zero_rule")),
             "zero_mcq": bool(ch.get("zero_mcq"))}
            for ch in zero_chs],
        "source_missing_chapters": [ch["chapter_index"] for ch in zero_chs
                                    if not source.exists(ch["raw_source_path"])],
        "drift_files": [{"path": p, "exists": source.exists(p)} for p in c.DRIFT_FILES],
        "missing_drift_files": [p for p in c.DRIFT_FILES if not source.exists(p)],
    }


def build_packet(sample_manifest, expansion_manifests, chapter_manifest, source,
                 sample_manifest_sha, expansion_shas):
    """Human-review packet: every sampled item with full content, the source
    rule for MCQs, raw chapter text for sanmingtonghui, and the mechanical
    integrity report (design §2/§3.3/§8.1 inputs)."""
    rules_by_book, mcqs_by_book = {}, {}
    for book in c.BOOKS:
        rules_by_book[book] = {r["id"]: r for r in
                               c.load_json(source, f"{c.BOOK_ROOT}/{book}/all_rules.json")}
        mcqs_by_book[book] = {m["id"]: m for m in
                              c.load_jsonl(source, f"{c.BOOK_ROOT}/{book}/all_mcq.jsonl")}
    chapter_of = {}
    for ch in chapter_manifest["chapters"]:
        for iid in ch["rule_ids"] + ch["mcq_ids"]:
            chapter_of[iid] = ch["chapter_index"]

    entries = []

    def add(book, item_type, iid, stratum, boundary, rnd):
        if item_type == "rule":
            content = rules_by_book[book].get(iid)
            c.require(content is not None, f"{book}: rule {iid} missing from all_rules.json")
        else:
            content = mcqs_by_book[book].get(iid)
            c.require(content is not None, f"{book}: mcq {iid} missing from all_mcq.jsonl")
        entry = {"book": book, "type": item_type, "id": iid, "stratum": stratum,
                 "boundary": boundary, "round": rnd, "content": content}
        if item_type == "mcq":
            srid = content.get("source_rule_id")
            srule = rules_by_book[book].get(srid)
            c.require(srule is not None,
                      f"{book}: mcq {iid} source_rule_id {srid!r} not found")
            entry["source_rule"] = srule
        if book == "sanmingtonghui":
            ci = chapter_of.get(iid)
            c.require(ci is not None, f"sanmingtonghui item {iid} not in chapter manifest")
            entry["source_chapter"] = ci
        entries.append(entry)

    for book in c.BOOKS:
        for item_type in ("rule", "mcq"):
            for s, ids in sample_manifest["samples"][book][item_type].items():
                for iid in ids:
                    add(book, item_type, iid, int(s), False, 1)
    for item_type in ("rule", "mcq"):
        for iid in sample_manifest["boundary_samples"]["sanmingtonghui"][item_type]:
            add("sanmingtonghui", item_type, iid,
                sampling.stratum_of("sanmingtonghui", chapter_of[iid]), True, 1)
    for em in expansion_manifests:
        for book, types in em["expansions"].items():
            for item_type, strata in types.items():
                for s, info in strata.items():
                    for iid in info["new_ids"]:
                        add(book, item_type, iid, int(s), False, em["round"])

    entries.sort(key=lambda e: (e["book"], e["type"], e["id"]))
    needed = {e["source_chapter"] for e in entries if e["book"] == "sanmingtonghui"}
    zero_ci = {ch["chapter_index"] for ch in chapter_manifest["chapters"]
               if ch.get("zero_rule") or ch.get("zero_mcq")}
    chapters = {}
    for ch in chapter_manifest["chapters"]:
        ci = ch["chapter_index"]
        if ci not in needed and ci not in zero_ci:
            continue
        exists_ = source.exists(ch["raw_source_path"])
        chapters[str(ci)] = {
            "title": ch.get("title"),
            "raw_source_path": ch["raw_source_path"],
            "raw_exists": exists_,
            "raw_text": (source.read_bytes(ch["raw_source_path"]).decode("utf-8")
                         if exists_ else None),
        }
    # design §2.3 mechanical hint for every sanmingtonghui item: is the
    # (source) rule's original_text found in the chapter's raw text after
    # whitespace-stripped normalization? The reviewer still makes the
    # source_mismatch call; this is only a frozen-rule pre-check.
    for e in entries:
        if e["book"] != "sanmingtonghui":
            continue
        raw = chapters[str(e["source_chapter"])]["raw_text"] or ""
        base_text = (e["source_rule"]["original_text"] if e["type"] == "mcq"
                     else e["content"].get("original_text", ""))
        e["original_text_in_raw"] = (c.normalize_for_source_match(base_text)
                                     in c.normalize_for_source_match(raw))
    return {
        "schema_version": "1.0",
        "kind": "review_packet_v1",
        "sample_manifest_sha256": sample_manifest_sha,
        "expansion_manifests_sha256": expansion_shas,
        "generator": review_generator_identity(),
        "chapters": chapters,
        "items": entries,
        "integrity": integrity_check(chapter_manifest, source),
    }


def cmd_packet(argv):
    flags, _ = c.parse_flags(argv)
    sm_path = c.flag1(flags, "sample-manifest")
    chman_path = c.flag1(flags, "chapter-manifest")
    out_dir = Path(c.flag1(flags, "out"))
    expansion_paths = c.flagn(flags, "expansion-manifest")
    sample_manifest = load_json_file(sm_path)
    expansions = [load_json_file(p) for p in expansion_paths]
    chapter_manifest, _ = sampling.load_chapter_manifest(chman_path)
    source, _ = c.build_source(flags)
    packet = build_packet(sample_manifest, expansions, chapter_manifest, source,
                          sha256_file(sm_path), [sha256_file(p) for p in expansion_paths])
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = c.serialize_json(packet)
    path = out_dir / "review_packet_v1.json"
    path.write_bytes(payload)
    print("review packet:", path)
    print("items:", len(packet["items"]), "chapters:", len(packet["chapters"]))
    print("integrity:", packet["integrity"]["source_missing_chapters"],
          packet["integrity"]["missing_drift_files"])


def main(argv):
    c.require(argv, "usage: classic_acceptance_review.py "
                     "<packet|validate-primary|validate-second|validate-arbitration|decide|finalize> [flags]")
    cmd = argv[0]
    try:
        if cmd == "packet":
            cmd_packet(argv[1:])
        else:
            raise RuntimeError(f"unknown subcommand: {cmd!r}")
    except RuntimeError as e:
        print(f"{cmd} FAILED: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m pytest tests/test_classic_acceptance_review.py -q`
Expected: 全部通过（tiny 54 项；真实 991 项、零产出章 [25,26,56,72,112]、drift 齐全）

- [ ] **Step 5: Commit**

```bash
git add scripts/classic_acceptance_review.py tests/test_classic_acceptance_review.py
git commit -m "feat(acceptance): review packet generation"
```

---

### Task 4: primary 包 schema 校验（`validate-primary`）

**Files:**
- Modify: `scripts/classic_acceptance_review.py`（追加）
- Test: `tests/test_classic_acceptance_review.py`（追加）

- [ ] **Step 1: 写失败测试**

向 `tests/test_classic_acceptance_review.py` 追加：

```python
def _mini_sample_manifest():
    return {
        "schema_version": "1.0", "kind": "sample_manifest_v1",
        "samples": {
            "sanmingtonghui": {"rule": {"1": ["a", "b"]}, "mcq": {"1": ["m1"]}},
            "qiongtongbaojian": {"rule": {"1": ["q1"]}, "mcq": {"1": []}},
            "ditiansui": {"rule": {"1": []}, "mcq": {"1": []}},
            "zipingzhenquan": {"rule": {"1": []}, "mcq": {"1": []}},
        },
        "boundary_samples": {
            "sanmingtonghui": {"rule": ["x"], "mcq": []},
            "qiongtongbaojian": {"rule": [], "mcq": []},
            "ditiansui": {"rule": [], "mcq": []},
            "zipingzhenquan": {"rule": [], "mcq": []},
        },
    }


def _primary_entry(book, type_, iid, verdict="PASS", findings=None):
    return {"item": {"book": book, "type": type_, "id": iid, "source_chapter": 1},
            "verdict": verdict, "findings": findings or []}


def _mini_primary():
    items = [_primary_entry("sanmingtonghui", "rule", "a"),
             _primary_entry("sanmingtonghui", "rule", "b"),
             _primary_entry("sanmingtonghui", "rule", "x"),
             _primary_entry("sanmingtonghui", "mcq", "m1"),
             _primary_entry("qiongtongbaojian", "rule", "q1")]
    return {"schema_version": "1.0", "kind": "primary_review_package",
            "sample_manifest_sha256": "0" * 64, "expansion_manifests_sha256": [],
            "items": items, "overall_stats": {}, "zero_output_report": [],
            "reviewer_list": ["r1"]}


def test_validate_primary_ok():
    review.validate_primary(_mini_primary(), _mini_sample_manifest(), [], "0" * 64, [])


def test_validate_primary_sha_binding():
    p = _mini_primary()
    p["sample_manifest_sha256"] = "1" * 64
    with pytest.raises(RuntimeError, match="sample manifest"):
        review.validate_primary(p, _mini_sample_manifest(), [], "0" * 64, [])


def test_validate_primary_coverage_missing_and_extra():
    p = _mini_primary()
    p["items"] = p["items"][:-1]
    with pytest.raises(RuntimeError, match="coverage"):
        review.validate_primary(p, _mini_sample_manifest(), [], "0" * 64, [])
    p = _mini_primary()
    p["items"].append(_primary_entry("qiongtongbaojian", "rule", "ghost"))
    with pytest.raises(RuntimeError, match="coverage"):
        review.validate_primary(p, _mini_sample_manifest(), [], "0" * 64, [])
    p = _mini_primary()
    p["items"].append(_primary_entry("sanmingtonghui", "rule", "a"))
    with pytest.raises(RuntimeError, match="duplicate"):
        review.validate_primary(p, _mini_sample_manifest(), [], "0" * 64, [])


def test_validate_primary_verdict_consistency():
    p = _mini_primary()
    p["items"][0] = _primary_entry("sanmingtonghui", "rule", "a", "PASS_WITH_MINOR",
                                   [fixtures.minor(), fixtures.minor()])
    review.validate_primary(p, _mini_sample_manifest(), [], "0" * 64, [])
    p["items"][0] = _primary_entry("sanmingtonghui", "rule", "a", "PASS", [fixtures.minor()])
    with pytest.raises(RuntimeError, match="inconsistent"):
        review.validate_primary(p, _mini_sample_manifest(), [], "0" * 64, [])
    p["items"][0] = _primary_entry("sanmingtonghui", "rule", "a", "PASS",
                                   [fixtures.critical()])
    with pytest.raises(RuntimeError, match="inconsistent"):
        review.validate_primary(p, _mini_sample_manifest(), [], "0" * 64, [])
    p["items"][0] = _primary_entry("sanmingtonghui", "rule", "a", "FAIL",
                                   [fixtures.critical(), fixtures.minor()])
    review.validate_primary(p, _mini_sample_manifest(), [], "0" * 64, [])


def test_validate_primary_category_and_field_enums():
    p = _mini_primary()
    p["items"][0] = _primary_entry("sanmingtonghui", "rule", "a", "FAIL",
                                   [{"severity": "critical", "category": "wording",
                                     "evidence_text": "e", "reviewer": "r",
                                     "reviewed_at": "t"}])
    with pytest.raises(RuntimeError, match="critical category"):
        review.validate_primary(p, _mini_sample_manifest(), [], "0" * 64, [])
    p = _mini_primary()
    p["items"][0] = _primary_entry("sanmingtonghui", "rule", "a", "MAYBE")
    with pytest.raises(RuntimeError, match="invalid verdict"):
        review.validate_primary(p, _mini_sample_manifest(), [], "0" * 64, [])
    p = _mini_primary()
    p["items"][0] = _primary_entry("sanmingtonghui", "rule", "a", "FAIL",
                                   [{"severity": "critical", "category": "distortion",
                                     "evidence_text": " ", "reviewer": "r",
                                     "reviewed_at": "t"}])
    with pytest.raises(RuntimeError, match="evidence_text"):
        review.validate_primary(p, _mini_sample_manifest(), [], "0" * 64, [])
    p = _mini_primary()
    p.pop("reviewer_list")
    with pytest.raises(RuntimeError, match="reviewer_list"):
        review.validate_primary(p, _mini_sample_manifest(), [], "0" * 64, [])


def test_validate_primary_cli(tiny):
    base, data, chman_path, man, source, sm = tiny
    sm_path = base / "sample_manifest_v1.json"
    sm_path.write_bytes(c.serialize_json(sm))
    primary = _mini_primary()
    primary["sample_manifest_sha256"] = fixtures.sha256_file(sm_path)
    items = []
    for book in c.BOOKS:
        for item_type in ("rule", "mcq"):
            for ids in sm["samples"][book][item_type].values():
                items.extend(_primary_entry(book, item_type, i) for i in ids)
    for item_type in ("rule", "mcq"):
        items.extend(_primary_entry("sanmingtonghui", item_type, i)
                     for i in sm["boundary_samples"]["sanmingtonghui"][item_type])
    primary["items"] = items
    p_path = base / "primary_review_package_v1.json"
    fixtures.write_json(p_path, primary)
    fixtures.run_cli("classic_acceptance_review.py", "validate-primary",
                     "--primary", str(p_path), "--sample-manifest", str(sm_path))
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest tests/test_classic_acceptance_review.py -q`
Expected: 新增用例 FAIL / ERROR：`AttributeError: module 'classic_acceptance_review' has no attribute 'validate_primary'`

- [ ] **Step 3: 实现（追加到 `scripts/classic_acceptance_review.py`）**

```python
def required_item_keys(sample_manifest, expansion_manifests):
    """{(book, type, id)} the primary package must cover exactly
    (initial random + boundary + all expansion rounds, F9)."""
    refs = set()
    for book in c.BOOKS:
        for item_type in ("rule", "mcq"):
            for ids in sample_manifest["samples"][book][item_type].values():
                refs.update((book, item_type, iid) for iid in ids)
    for item_type in ("rule", "mcq"):
        refs.update(("sanmingtonghui", item_type, iid)
                    for iid in sample_manifest["boundary_samples"]["sanmingtonghui"][item_type])
    for em in expansion_manifests:
        for book, types in em["expansions"].items():
            for item_type, strata in types.items():
                for info in strata.values():
                    refs.update((book, item_type, iid) for iid in info["new_ids"])
    return refs


def validate_primary(primary, sample_manifest, expansions, sample_manifest_sha, expansion_shas):
    """Design §5/§8.1: verdict values, finding enums, verdict-finding
    consistency, exact item coverage, SHA bindings."""
    c.require(primary.get("schema_version") == "1.0", "primary: schema_version != 1.0")
    c.require(primary.get("kind") == "primary_review_package", "primary: wrong kind")
    c.require(primary.get("sample_manifest_sha256") == sample_manifest_sha,
              "primary does not bind the sample manifest (SHA mismatch)")
    c.require((primary.get("expansion_manifests_sha256") or []) == expansion_shas,
              "primary expansion_manifests_sha256 mismatch")
    required = required_item_keys(sample_manifest, expansions)
    actual = set()
    for entry in primary.get("items", []):
        item = entry.get("item") or {}
        key = (item.get("book"), item.get("type"), item.get("id"))
        c.require(all(isinstance(x, str) and x for x in key),
                  f"primary item missing book/type/id: {item}")
        c.require(key not in actual, f"primary duplicate item: {key}")
        actual.add(key)
        verdict = entry.get("verdict")
        c.require(verdict in c.VERDICTS, f"{key}: invalid verdict {verdict!r}")
        findings = entry.get("findings")
        c.require(isinstance(findings, list), f"{key}: findings not a list")
        n_crit = n_min = 0
        for f in findings:
            sev, cat = f.get("severity"), f.get("category")
            c.require(sev in ("critical", "minor"), f"{key}: invalid severity {sev!r}")
            c.require(isinstance(f.get("evidence_text"), str) and f["evidence_text"].strip(),
                      f"{key}: evidence_text missing/empty")
            c.require(isinstance(f.get("reviewer"), str) and f["reviewer"].strip(),
                      f"{key}: reviewer missing")
            c.require(isinstance(f.get("reviewed_at"), str) and f["reviewed_at"].strip(),
                      f"{key}: reviewed_at missing")
            if sev == "critical":
                c.require(cat in c.CRITICAL_CATEGORIES,
                          f"{key}: invalid critical category {cat!r}")
                n_crit += 1
            else:
                c.require(cat in c.MINOR_CATEGORIES,
                          f"{key}: invalid minor category {cat!r}")
                n_min += 1
        expected_verdict = "FAIL" if n_crit else ("PASS_WITH_MINOR" if n_min else "PASS")
        c.require(verdict == expected_verdict,
                  f"{key}: verdict {verdict} inconsistent with findings "
                  f"({n_crit} critical, {n_min} minor)")
    c.require(actual == required,
              f"primary item coverage mismatch: missing={sorted(required - actual)[:5]} "
              f"extra={sorted(actual - required)[:5]}")
    c.require(isinstance(primary.get("reviewer_list"), list) and primary["reviewer_list"],
              "primary reviewer_list missing/empty")
    c.require(isinstance(primary.get("zero_output_report"), list),
              "primary zero_output_report missing")
    c.require(isinstance(primary.get("overall_stats"), dict), "primary overall_stats missing")


def cmd_validate_primary(argv):
    flags, _ = c.parse_flags(argv)
    primary_path = c.flag1(flags, "primary")
    sm_path = c.flag1(flags, "sample-manifest")
    expansion_paths = c.flagn(flags, "expansion-manifest")
    primary = load_json_file(primary_path)
    sample_manifest = load_json_file(sm_path)
    expansions = [load_json_file(p) for p in expansion_paths]
    validate_primary(primary, sample_manifest, expansions,
                     sha256_file(sm_path), [sha256_file(p) for p in expansion_paths])
    print("primary review package OK:", primary_path)
```

并把 `main()` 的 dispatch 分支替换为：

```python
        if cmd == "packet":
            cmd_packet(argv[1:])
        elif cmd == "validate-primary":
            cmd_validate_primary(argv[1:])
        else:
            raise RuntimeError(f"unknown subcommand: {cmd!r}")
```

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m pytest tests/test_classic_acceptance_review.py -q`
Expected: 全部通过

- [ ] **Step 5: Commit**

```bash
git add scripts/classic_acceptance_review.py tests/test_classic_acceptance_review.py
git commit -m "feat(acceptance): primary review package schema validation"
```

---

### Task 5: 二审 / 仲裁回执校验（`validate-second` / `validate-arbitration`）

**Files:**
- Modify: `scripts/classic_acceptance_review.py`（追加）
- Test: `tests/test_classic_acceptance_review.py`（追加）

- [ ] **Step 1: 写失败测试**

向 `tests/test_classic_acceptance_review.py` 追加：

```python
def _primary_with_criticals():
    p = _mini_primary()
    p["items"][0] = _primary_entry("sanmingtonghui", "rule", "a", "FAIL",
                                   [fixtures.critical(), fixtures.critical()])
    return p


def _second_receipt(agree0=True, agree1=True):
    return {"schema_version": "1.0", "kind": "second_review_receipt_v1",
            "primary_sha256": "0" * 64,
            "reviewer": "r2", "reviewed_at": "t",
            "entries": [
                {"book": "sanmingtonghui", "type": "rule", "id": "a",
                 "finding_index": 0, "first_severity": "critical",
                 "first_category": "distortion", "agree": agree0,
                 "evidence_text": "e", "reviewer": "r2", "reviewed_at": "t"},
                {"book": "sanmingtonghui", "type": "rule", "id": "a",
                 "finding_index": 1, "first_severity": "critical",
                 "first_category": "distortion", "agree": agree1,
                 "evidence_text": "e", "reviewer": "r2", "reviewed_at": "t"},
            ]}


def _arb_receipt(decisions):
    return {"schema_version": "1.0", "kind": "arbitration_receipt_v1",
            "primary_sha256": "0" * 64, "second_review_sha256": "1" * 64,
            "reviewer_first": "r1", "reviewer_second": "r2",
            "arbitrator": "r3", "reviewed_at": "t",
            "entries": [
                {"book": "sanmingtonghui", "type": "rule", "id": "a",
                 "finding_index": idx, "decision": d, "reasoning": "why",
                 "arbitrator": "r3", "reviewed_at": "t"}
                for idx, d in decisions.items()]}


def test_validate_second_ok_and_failures():
    review.validate_second(_second_receipt(), _primary_with_criticals(), "0" * 64)
    bad = _second_receipt()
    bad["primary_sha256"] = "9" * 64
    with pytest.raises(RuntimeError, match="bind the primary"):
        review.validate_second(bad, _primary_with_criticals(), "0" * 64)
    missing = _second_receipt()
    missing["entries"] = missing["entries"][:1]
    with pytest.raises(RuntimeError, match="cover exactly all critical"):
        review.validate_second(missing, _primary_with_criticals(), "0" * 64)
    extra = _second_receipt()
    extra["entries"].append(dict(extra["entries"][0], finding_index=7))
    with pytest.raises(RuntimeError, match="cover exactly all critical"):
        review.validate_second(extra, _primary_with_criticals(), "0" * 64)
    noagree = _second_receipt()
    noagree["entries"][0].pop("agree")
    with pytest.raises(RuntimeError, match="agree"):
        review.validate_second(noagree, _primary_with_criticals(), "0" * 64)
    # no criticals in primary -> receipt entries must be empty
    review.validate_second({"schema_version": "1.0",
                            "kind": "second_review_receipt_v1",
                            "primary_sha256": "0" * 64, "entries": []},
                           _mini_primary(), "0" * 64)


def test_validate_arbitration_ok_and_failures():
    second = _second_receipt(agree0=True, agree1=False)
    review.validate_arbitration(_arb_receipt({1: "critical"}),
                                _primary_with_criticals(), second, "0" * 64, "1" * 64)
    review.validate_arbitration(_arb_receipt({1: "non_critical"}),
                                _primary_with_criticals(), second, "0" * 64, "1" * 64)
    bad_bind = _arb_receipt({1: "critical"})
    bad_bind["second_review_sha256"] = "2" * 64
    with pytest.raises(RuntimeError, match="second review"):
        review.validate_arbitration(bad_bind, _primary_with_criticals(), second,
                                     "0" * 64, "1" * 64)
    with pytest.raises(RuntimeError, match="cover exactly all"):
        review.validate_arbitration(_arb_receipt({}), _primary_with_criticals(),
                                     second, "0" * 64, "1" * 64)
    bad_decision = _arb_receipt({1: "maybe"})
    with pytest.raises(RuntimeError, match="decision"):
        review.validate_arbitration(bad_decision, _primary_with_criticals(), second,
                                     "0" * 64, "1" * 64)


def test_critical_and_disagreement_refs():
    assert review.critical_refs(_primary_with_criticals()) == {
        ("sanmingtonghui", "rule", "a", 0), ("sanmingtonghui", "rule", "a", 1)}
    assert review.critical_refs(_mini_primary()) == set()
    second = _second_receipt(agree0=True, agree1=False)
    assert review.disagreement_refs(second) == {("sanmingtonghui", "rule", "a", 1)}
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest tests/test_classic_acceptance_review.py -q`
Expected: `AttributeError: ... has no attribute 'validate_second'`

- [ ] **Step 3: 实现（追加到 `scripts/classic_acceptance_review.py`）**

```python
def critical_refs(primary):
    """{(book, type, id, finding_index)} for EVERY critical finding (§8.2)."""
    out = set()
    for entry in primary["items"]:
        item = entry["item"]
        for idx, f in enumerate(entry.get("findings", [])):
            if f.get("severity") == "critical":
                out.add((item["book"], item["type"], item["id"], idx))
    return out


def validate_second(second, primary, primary_sha):
    """Design §8.2: the receipt must bind the primary SHA and cover exactly
    all critical findings, each with a boolean agree verdict."""
    c.require(second.get("schema_version") == "1.0",
              "second review receipt: schema_version != 1.0")
    c.require(second.get("kind") == "second_review_receipt_v1",
              "second review receipt: wrong kind")
    c.require(second.get("primary_sha256") == primary_sha,
              "second review receipt does not bind the primary package (SHA mismatch)")
    required = critical_refs(primary)
    seen = set()
    for e in second.get("entries", []):
        ref = (e.get("book"), e.get("type"), e.get("id"), e.get("finding_index"))
        c.require(ref not in seen, f"second review duplicate entry: {ref}")
        seen.add(ref)
        c.require(isinstance(e.get("agree"), bool),
                  f"second review entry missing agree bool: {ref}")
        c.require(isinstance(e.get("evidence_text"), str) and e["evidence_text"].strip(),
                  f"second review entry missing evidence_text: {ref}")
        c.require(isinstance(e.get("reviewer"), str) and e["reviewer"].strip(),
                  f"second review entry missing reviewer: {ref}")
    c.require(seen == required,
              f"second review must cover exactly all critical findings: "
              f"missing={sorted(required - seen)[:5]} extra={sorted(seen - required)[:5]}")


def disagreement_refs(second):
    return {(e["book"], e["type"], e["id"], e["finding_index"])
            for e in second.get("entries", []) if not e["agree"]}


def validate_arbitration(arbitration, primary, second, primary_sha, second_sha):
    """Design §8.2: binds primary+second SHAs and covers exactly all
    second-review disagreements; decision in {critical, non_critical}."""
    c.require(arbitration.get("schema_version") == "1.0",
              "arbitration receipt: schema_version != 1.0")
    c.require(arbitration.get("kind") == "arbitration_receipt_v1",
              "arbitration receipt: wrong kind")
    c.require(arbitration.get("primary_sha256") == primary_sha,
              "arbitration receipt does not bind the primary package (SHA mismatch)")
    c.require(arbitration.get("second_review_sha256") == second_sha,
              "arbitration receipt does not bind the second review receipt (SHA mismatch)")
    required = disagreement_refs(second)
    seen = set()
    for e in arbitration.get("entries", []):
        ref = (e.get("book"), e.get("type"), e.get("id"), e.get("finding_index"))
        c.require(ref not in seen, f"arbitration duplicate entry: {ref}")
        seen.add(ref)
        c.require(e.get("decision") in ("critical", "non_critical"),
                  f"arbitration invalid decision {e.get('decision')!r}: {ref}")
        c.require(isinstance(e.get("reasoning"), str) and e["reasoning"].strip(),
                  f"arbitration entry missing reasoning: {ref}")
    c.require(seen == required,
              f"arbitration must cover exactly all second-review disagreements: "
              f"missing={sorted(required - seen)[:5]} extra={sorted(seen - required)[:5]}")


def cmd_validate_second(argv):
    flags, _ = c.parse_flags(argv)
    second_path = c.flag1(flags, "second")
    primary_path = c.flag1(flags, "primary")
    second = load_json_file(second_path)
    primary = load_json_file(primary_path)
    validate_second(second, primary, sha256_file(primary_path))
    print("second review receipt OK:", second_path)


def cmd_validate_arbitration(argv):
    flags, _ = c.parse_flags(argv)
    arbitration_path = c.flag1(flags, "arbitration")
    primary_path = c.flag1(flags, "primary")
    second_path = c.flag1(flags, "second")
    arbitration = load_json_file(arbitration_path)
    primary = load_json_file(primary_path)
    second = load_json_file(second_path)
    validate_arbitration(arbitration, primary, second,
                         sha256_file(primary_path), sha256_file(second_path))
    print("arbitration receipt OK:", arbitration_path)
```

dispatch 分支增加：

```python
        elif cmd == "validate-second":
            cmd_validate_second(argv[1:])
        elif cmd == "validate-arbitration":
            cmd_validate_arbitration(argv[1:])
```

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m pytest tests/test_classic_acceptance_review.py -q`
Expected: 全部通过

- [ ] **Step 5: Commit**

```bash
git add scripts/classic_acceptance_review.py tests/test_classic_acceptance_review.py
git commit -m "feat(acceptance): second-review and arbitration receipt validation"
```

---

### Task 6: 裁决 + 判定状态机 + `decide`

**Files:**
- Modify: `scripts/classic_acceptance_review.py`（追加）
- Test: `tests/test_classic_acceptance_review.py`（追加）

- [ ] **Step 1: 写失败测试**

向 `tests/test_classic_acceptance_review.py` 追加：

```python
# ---- canonicalize (§6.4 ADJUDICATION) ----

def test_canonicalize_all_paths():
    primary = _mini_primary()
    primary["items"][0] = _primary_entry(
        "sanmingtonghui", "rule", "a", "FAIL",
        [fixtures.critical(), fixtures.critical(), fixtures.minor()])
    second = _second_receipt(agree0=True, agree1=False)
    arb = _arb_receipt({1: "non_critical"})
    canonical = review.canonicalize(primary, second, arb)
    by_idx = {f["finding_index"]: f for f in canonical
              if (f["book"], f["type"], f["id"]) == ("sanmingtonghui", "rule", "a")}
    assert by_idx[0]["severity"] == "critical"
    assert by_idx[0]["state"] == "ADJUDICATED_CRITICAL"
    assert by_idx[1]["severity"] == "minor"                      # F3
    assert by_idx[1]["state"] == "ADJUDICATED_NON_CRITICAL"
    assert by_idx[2]["severity"] == "minor"
    assert by_idx[2]["state"] == "PRIMARY_MINOR"
    verdicts = review.item_verdicts(canonical)
    assert verdicts[("sanmingtonghui", "rule", "a")] == "FAIL"   # idx0 critical remains


def test_canonicalize_missing_receipts_fail_closed():
    primary = _primary_with_criticals()
    with pytest.raises(RuntimeError, match="lacks a second-review entry"):
        review.canonicalize(primary, None, None)
    second = _second_receipt(agree0=False, agree1=False)
    with pytest.raises(RuntimeError, match="lacks an arbitration entry"):
        review.canonicalize(primary, second, None)
    arb_missing_one = _arb_receipt({0: "critical"})
    with pytest.raises(RuntimeError, match="lacks an arbitration entry"):
        review.canonicalize(primary, second, arb_missing_one)


def test_item_verdicts():
    canonical = [
        {"book": "b", "type": "rule", "id": "i1", "finding_index": 0,
         "severity": "critical", "category": "distortion", "state": "ADJUDICATED_CRITICAL"},
        {"book": "b", "type": "rule", "id": "i2", "finding_index": 0,
         "severity": "minor", "category": "wording", "state": "PRIMARY_MINOR"},
    ]
    verdicts = review.item_verdicts(canonical)
    assert verdicts == {("b", "rule", "i1"): "FAIL", ("b", "rule", "i2"): "PASS_WITH_MINOR"}
    assert verdicts.get(("b", "rule", "absent"), "PASS") == "PASS"


# ---- integrity_check (§6.2 rule 1, F11) ----

def test_integrity_check():
    base = fixtures.tmp_dir("acceptance_integrity")
    try:
        man = {"chapters": [
            {"chapter_index": 25, "rule_ids": [], "mcq_ids": [],
             "raw_source_path": "raw/25.txt", "zero_rule": True, "zero_mcq": True},
            {"chapter_index": 26, "rule_ids": ["r1"], "mcq_ids": [],
             "raw_source_path": "raw/26.txt", "zero_rule": False, "zero_mcq": True},
        ]}
        (base / "raw").mkdir(parents=True)
        for ci in (25, 26):
            (base / "raw" / f"{ci}.txt").write_text("原文", encoding="utf-8")
        for p in c.DRIFT_FILES:
            q = base / p
            q.parent.mkdir(parents=True, exist_ok=True)
            q.write_text("{}", encoding="utf-8")
        src = c.DirSource(base)
        res = review.integrity_check(man, src)
        assert res["source_missing_chapters"] == []
        assert res["missing_drift_files"] == []
        assert [z["chapter_index"] for z in res["zero_output_chapters"]] == [25, 26]
        (base / "raw" / "25.txt").unlink()
        res = review.integrity_check(man, src)
        assert res["source_missing_chapters"] == [25]
        (base / c.DRIFT_FILES[1]).unlink()
        res = review.integrity_check(man, src)
        assert res["missing_drift_files"] == [c.DRIFT_FILES[1]]
    finally:
        fixtures.rmtree_force(base)


# ---- item_meta_map + compute_metrics ----

def test_item_meta_map_and_metrics():
    sm = _mini_sample_manifest()
    chman = {"chapters": [
        {"chapter_index": 1, "rule_ids": ["x"], "mcq_ids": []},
        {"chapter_index": 2, "rule_ids": ["a", "b"], "mcq_ids": ["m1"]},
    ]}
    meta = review.item_meta_map(sm, [], chman)
    assert meta[("sanmingtonghui", "rule", "x")] == {"stratum": 1, "boundary": True}
    assert meta[("sanmingtonghui", "rule", "a")] == {"stratum": 1, "boundary": False}
    assert meta[("qiongtongbaojian", "rule", "q1")] == {"stratum": 1, "boundary": False}
    verdicts = {("sanmingtonghui", "rule", "a"): "FAIL",
                ("sanmingtonghui", "mcq", "m1"): "PASS_WITH_MINOR"}
    metrics, stratum_rule, boundary_crit = review.compute_metrics(verdicts, meta)
    assert metrics[("sanmingtonghui", "rule")] == {
        "reviewed": 3, "critical_items": 1, "minor_only_items": 0}
    assert metrics[("sanmingtonghui", "mcq")] == {
        "reviewed": 1, "critical_items": 0, "minor_only_items": 1}
    assert metrics[("qiongtongbaojian", "rule")] == {
        "reviewed": 1, "critical_items": 0, "minor_only_items": 0}
    assert stratum_rule[("sanmingtonghui", 1)] == {"reviewed": 3, "critical_items": 1}
    assert boundary_crit == {}
    verdicts[("sanmingtonghui", "rule", "x")] = "FAIL"
    _, _, boundary_crit2 = review.compute_metrics(verdicts, meta)
    assert boundary_crit2 == {("sanmingtonghui", "rule"): 1}


# ---- decide_state (§6.2 priority + integer edges, F4/F5) ----

def _m(reviewed, critical, minor=0):
    return {"reviewed": reviewed, "critical_items": critical, "minor_only_items": minor}


CLEAN = {"source_missing_chapters": [], "missing_drift_files": []}


def test_decide_state_edges():
    # exactly 2%: not in expand band -> ACCEPT
    s = review.decide_state({("b", "rule"): _m(100, 2)}, {}, {}, CLEAN, [])
    assert s["verdict"] == "ACCEPT"
    # just above 2%: EXPAND
    s = review.decide_state({("b", "rule"): _m(100, 3)}, {}, {}, CLEAN, [])
    assert s["verdict"] == "EXPAND"
    assert s["pending_expands"] == [{"book": "b", "type": "rule"}]
    # exactly 5%: still expand band (<= 5%)
    s = review.decide_state({("b", "rule"): _m(100, 5)}, {}, {}, CLEAN, [])
    assert s["verdict"] == "EXPAND"
    # just above 5%: REJECT_GATE
    s = review.decide_state({("b", "rule"): _m(100, 6)}, {}, {}, CLEAN, [])
    assert s["verdict"] == "REJECT" and s["fired_rules"] == ["REJECT_GATE"]
    # already-expanded pair still in band: fail-closed REJECT, no second expansion
    s = review.decide_state({("b", "rule"): _m(100, 3)}, {}, {}, CLEAN,
                            [{"book": "b", "type": "rule"}])
    assert s["verdict"] == "REJECT" and s["fired_rules"] == ["EXPAND_GATE"]
    # expanded pair diluted to <= 2%: ACCEPT
    s = review.decide_state({("b", "rule"): _m(200, 4)}, {}, {}, CLEAN,
                            [{"book": "b", "type": "rule"}])
    assert s["verdict"] == "ACCEPT"


def test_decide_state_priority_order():
    # boundary critical beats stratum cascade and reject gate
    s = review.decide_state({("b", "rule"): _m(100, 50)},
                            {("b", 2): {"reviewed": 7, "critical_items": 1}},
                            {("b", "rule"): 1}, CLEAN, [])
    assert s["fired_rules"] == ["BOUNDARY"]
    # stratum cascade beats reject gate (1/7 > 8%)
    s = review.decide_state({("b", "rule"): _m(100, 1)},
                            {("b", 2): {"reviewed": 7, "critical_items": 1}},
                            {}, CLEAN, [])
    assert s["fired_rules"] == ["STRATUM_CASCADE"]
    # integrity beats everything
    s = review.decide_state({("b", "rule"): _m(100, 50)},
                            {("b", 2): {"reviewed": 7, "critical_items": 1}},
                            {("b", "rule"): 3},
                            {"source_missing_chapters": [25],
                             "missing_drift_files": []}, [])
    assert s["fired_rules"] == ["INTEGRITY"]
    # drift-file missing alone also fires
    s = review.decide_state({("b", "rule"): _m(100, 0)}, {}, {},
                            {"source_missing_chapters": [],
                             "missing_drift_files": ["some/path"]}, [])
    assert s["fired_rules"] == ["INTEGRITY"]


def test_decide_state_minor_gate():
    s = review.decide_state({("b", "mcq"): _m(100, 0, 16)}, {}, {}, CLEAN, [])
    assert s["fired_rules"] == ["REJECT_GATE"]
    s = review.decide_state({("b", "mcq"): _m(100, 0, 15)}, {}, {}, CLEAN, [])
    assert s["verdict"] == "ACCEPT"
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest tests/test_classic_acceptance_review.py -q`
Expected: `AttributeError: ... has no attribute 'canonicalize'`

- [ ] **Step 3: 实现（追加到 `scripts/classic_acceptance_review.py`）**

```python
def canonicalize(primary, second, arbitration):
    """Design §6.4 ADJUDICATION: every critical finding resolves to
    ADJUDICATED_CRITICAL (second review agrees, or arbitration upholds) or
    ADJUDICATED_NON_CRITICAL (arbitration downgrades; canonical severity
    becomes minor, F3). Minor findings pass through as PRIMARY_MINOR.
    Returns the canonical findings list."""
    second_by_ref = {(e["book"], e["type"], e["id"], e["finding_index"]): e
                     for e in (second or {}).get("entries", [])}
    arb_by_ref = {(e["book"], e["type"], e["id"], e["finding_index"]): e
                  for e in (arbitration or {}).get("entries", [])}
    canonical = []
    for entry in primary["items"]:
        item = entry["item"]
        for idx, f in enumerate(entry.get("findings", [])):
            base = {"book": item["book"], "type": item["type"], "id": item["id"],
                    "finding_index": idx, "category": f.get("category")}
            if f.get("severity") != "critical":
                canonical.append({**base, "severity": "minor", "state": "PRIMARY_MINOR"})
                continue
            ref = (item["book"], item["type"], item["id"], idx)
            e = second_by_ref.get(ref)
            c.require(e is not None, f"critical finding {ref} lacks a second-review entry")
            if e["agree"]:
                canonical.append({**base, "severity": "critical",
                                  "state": "ADJUDICATED_CRITICAL"})
                continue
            a = arb_by_ref.get(ref)
            c.require(a is not None,
                      f"disputed critical finding {ref} lacks an arbitration entry")
            if a["decision"] == "critical":
                canonical.append({**base, "severity": "critical",
                                  "state": "ADJUDICATED_CRITICAL"})
            else:
                canonical.append({**base, "severity": "minor",
                                  "state": "ADJUDICATED_NON_CRITICAL"})
    return canonical


def item_verdicts(canonical):
    """{(book, type, id): verdict} recomputed from canonical findings only."""
    crit, minor = defaultdict(int), defaultdict(int)
    for f in canonical:
        key = (f["book"], f["type"], f["id"])
        if f["severity"] == "critical":
            crit[key] += 1
        else:
            minor[key] += 1
    return {key: ("FAIL" if crit[key] else "PASS_WITH_MINOR")
            for key in set(crit) | set(minor)}


def item_meta_map(sample_manifest, expansions, chapter_manifest):
    """{(book, type, id): {"stratum": int, "boundary": bool}} for every
    reviewed item (initial random + boundary + expansion rounds, F9)."""
    meta = {}

    def put(key, stratum, boundary):
        c.require(key not in meta, f"duplicate reviewed item key: {key}")
        meta[key] = {"stratum": stratum, "boundary": boundary}

    for book in c.BOOKS:
        for item_type in ("rule", "mcq"):
            for s, ids in sample_manifest["samples"][book][item_type].items():
                for iid in ids:
                    put((book, item_type, iid), int(s), False)
    chapter_of = {}
    for ch in chapter_manifest["chapters"]:
        for iid in ch["rule_ids"] + ch["mcq_ids"]:
            chapter_of[iid] = ch["chapter_index"]
    for item_type in ("rule", "mcq"):
        for iid in sample_manifest["boundary_samples"]["sanmingtonghui"][item_type]:
            put(("sanmingtonghui", item_type, iid),
                sampling.stratum_of("sanmingtonghui", chapter_of[iid]), True)
    for em in expansions:
        for book, types in em["expansions"].items():
            for item_type, strata in types.items():
                for s, info in strata.items():
                    for iid in info["new_ids"]:
                        put((book, item_type, iid), int(s), False)
    return meta


def compute_metrics(verdicts, meta):
    """Per (book,type) book-level metrics, per (book,stratum) rule metrics,
    and boundary critical counts — all on canonical verdicts (F5/F6)."""
    metrics = defaultdict(lambda: {"reviewed": 0, "critical_items": 0, "minor_only_items": 0})
    stratum_rule = defaultdict(lambda: {"reviewed": 0, "critical_items": 0})
    boundary_crit = defaultdict(int)
    for key, m in meta.items():
        book, item_type, _iid = key
        verdict = verdicts.get(key, "PASS")
        mm = metrics[(book, item_type)]
        mm["reviewed"] += 1
        if verdict == "FAIL":
            mm["critical_items"] += 1
            if m["boundary"]:
                boundary_crit[(book, item_type)] += 1
            if item_type == "rule":
                stratum_rule[(book, m["stratum"])]["critical_items"] += 1
        elif verdict == "PASS_WITH_MINOR":
            mm["minor_only_items"] += 1
        if item_type == "rule":
            stratum_rule[(book, m["stratum"])]["reviewed"] += 1
    return metrics, stratum_rule, boundary_crit


def decide_state(metrics, stratum_rule, boundary_crit, integrity, expanded_pairs):
    """Design §6.2 priority order (REJECT first). Integer cross-multiplication
    only (F5): rate > pct% <=> items*100 > pct*reviewed."""
    if integrity["source_missing_chapters"] or integrity["missing_drift_files"]:
        return {"verdict": "REJECT", "fired_rules": ["INTEGRITY"], "pending_expands": []}
    for (_book, _item_type), n in sorted(boundary_crit.items()):
        if n > 0:
            return {"verdict": "REJECT", "fired_rules": ["BOUNDARY"], "pending_expands": []}
    for (_book, _stratum), m in sorted(stratum_rule.items()):
        if m["critical_items"] * 100 > c.STRATUM_CASCADE_PCT * m["reviewed"]:
            return {"verdict": "REJECT", "fired_rules": ["STRATUM_CASCADE"],
                    "pending_expands": []}
    for (_book, _item_type), m in sorted(metrics.items()):
        if m["critical_items"] * 100 > c.REJECT_PCT * m["reviewed"]:
            return {"verdict": "REJECT", "fired_rules": ["REJECT_GATE"], "pending_expands": []}
        if m["minor_only_items"] * 100 > c.MINOR_REJECT_PCT * m["reviewed"]:
            return {"verdict": "REJECT", "fired_rules": ["REJECT_GATE"], "pending_expands": []}
    pending = []
    for (book, item_type), m in sorted(metrics.items()):
        in_band = (m["critical_items"] * 100 > c.EXPAND_LOW_PCT * m["reviewed"]
                   and m["critical_items"] * 100 <= c.REJECT_PCT * m["reviewed"])
        if not in_band:
            continue
        if {"book": book, "type": item_type} in expanded_pairs:
            return {"verdict": "REJECT", "fired_rules": ["EXPAND_GATE"], "pending_expands": []}
        pending.append({"book": book, "type": item_type})
    if pending:
        return {"verdict": "EXPAND", "fired_rules": ["EXPAND_GATE"], "pending_expands": pending}
    return {"verdict": "ACCEPT", "fired_rules": [], "pending_expands": []}


def _serialize_book_type_metrics(metrics):
    out = {}
    for (book, item_type), m in sorted(metrics.items()):
        out.setdefault(book, {})[item_type] = {
            "reviewed": m["reviewed"],
            "critical_items": m["critical_items"],
            "critical_rate": f"{m['critical_items']}/{m['reviewed']}",
            "minor_only_items": m["minor_only_items"],
            "minor_rate": f"{m['minor_only_items']}/{m['reviewed']}"}
    return out


def _serialize_stratum_metrics(stratum_rule):
    out = {}
    for (book, stratum), m in sorted(stratum_rule.items()):
        out.setdefault(book, {})[str(stratum)] = {
            "reviewed": m["reviewed"],
            "critical_items": m["critical_items"],
            "critical_rate": f"{m['critical_items']}/{m['reviewed']}"}
    return out


def cmd_decide(argv):
    flags, _ = c.parse_flags(argv)
    primary_path = c.flag1(flags, "primary")
    sm_path = c.flag1(flags, "sample-manifest")
    chman_path = c.flag1(flags, "chapter-manifest")
    out_dir = Path(c.flag1(flags, "out"))
    expansion_paths = c.flagn(flags, "expansion-manifest")
    second_path = c.flag_opt(flags, "second")
    arbitration_path = c.flag_opt(flags, "arbitration")
    primary = load_json_file(primary_path)
    sample_manifest = load_json_file(sm_path)
    expansions = [load_json_file(p) for p in expansion_paths]
    validate_primary(primary, sample_manifest, expansions,
                     sha256_file(sm_path), [sha256_file(p) for p in expansion_paths])
    for p, em in zip(expansion_paths, expansions):
        c.require(em.get("kind") == "expansion_manifest_v1", f"{p}: not an expansion manifest")
        c.require(em.get("sample_manifest_sha256") == sha256_file(sm_path),
                  f"{p}: does not bind the sample manifest")
    criticals = critical_refs(primary)
    second = arbitration = None
    if criticals:
        c.require(second_path,
                  "primary has critical findings: --second <receipt> is required")
        second = load_json_file(second_path)
        validate_second(second, primary, sha256_file(primary_path))
        if disagreement_refs(second):
            c.require(arbitration_path,
                      "second review disagrees on criticals: --arbitration <receipt> is required")
            arbitration = load_json_file(arbitration_path)
            validate_arbitration(arbitration, primary, second,
                                 sha256_file(primary_path), sha256_file(second_path))
    canonical = canonicalize(primary, second, arbitration)
    verdicts = item_verdicts(canonical)
    chapter_manifest, _ = sampling.load_chapter_manifest(chman_path)
    source, _ = c.build_source(flags)
    integrity = integrity_check(chapter_manifest, source)
    meta = item_meta_map(sample_manifest, expansions, chapter_manifest)
    metrics, stratum_rule, boundary_crit = compute_metrics(verdicts, meta)
    expanded_pairs = []
    for em in expansions:
        for pair in em.get("expanded_pairs", []):
            if pair not in expanded_pairs:
                expanded_pairs.append(pair)
    state = decide_state(metrics, stratum_rule, boundary_crit, integrity, expanded_pairs)
    report = {
        "schema_version": "1.0",
        "kind": "decision_report_v1",
        "primary_sha256": sha256_file(primary_path),
        "second_review_sha256": sha256_file(second_path) if second_path else None,
        "arbitration_sha256": sha256_file(arbitration_path) if arbitration_path else None,
        "sample_manifest_sha256": sha256_file(sm_path),
        "expansion_manifests_sha256": [sha256_file(p) for p in expansion_paths],
        "expanded_pairs": expanded_pairs,
        "adjudication": {
            "canonical_findings": canonical,
            "second_review_entries": len(second["entries"]) if second else 0,
            "arbitration_entries": len(arbitration["entries"]) if arbitration else 0,
        },
        "metrics": _serialize_book_type_metrics(metrics),
        "stratum_rule_metrics": _serialize_stratum_metrics(stratum_rule),
        "boundary_critical_items": {f"{book}/{item_type}": n
                                    for (book, item_type), n in sorted(boundary_crit.items())},
        "integrity": integrity,
        "fired_rules": state["fired_rules"],
        "verdict": state["verdict"],
        "pending_expands": state["pending_expands"],
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "decision_report_v1.json").write_bytes(c.serialize_json(report))
    print("verdict:", state["verdict"], "| fired:", state["fired_rules"],
          "| pending_expands:", state["pending_expands"])
```

dispatch 分支增加：

```python
        elif cmd == "decide":
            cmd_decide(argv[1:])
```

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m pytest tests/test_classic_acceptance_review.py -q`
Expected: 全部通过

- [ ] **Step 5: Commit**

```bash
git add scripts/classic_acceptance_review.py tests/test_classic_acceptance_review.py
git commit -m "feat(acceptance): adjudication + frozen decision state machine"
```

---

### Task 7: 扩样（`expand` 子命令）

**Files:**
- Modify: `scripts/classic_acceptance_sampling.py`（追加）
- Test: `tests/test_classic_acceptance_sampling.py`（追加）

- [ ] **Step 1: 写失败测试**

向 `tests/test_classic_acceptance_sampling.py` 追加：

```python
import subprocess


def test_expand_unit_min_formula_and_disjoint():
    base = fixtures.tmp_dir("acceptance_expand")
    try:
        data, chman_path = fixtures.build_tiny_dataset(base)
        # hand-made sample manifest: s1 initial random = 10 of 12 eligible,
        # s2 initial random = all 6 (remaining 0)
        s1_all = [f"tiny_002_r{i:03d}" for i in range(6)] + \
                 [f"tiny_003_r{i:03d}" for i in range(6)]
        s2_all = [f"tiny_085_r{i:03d}" for i in range(6)]
        sm = {
            "schema_version": "1.0", "kind": "sample_manifest_v1",
            "samples": {
                "sanmingtonghui": {"rule": {"1": s1_all[:10], "2": s2_all},
                                   "mcq": {"1": [], "2": []}},
                "qiongtongbaojian": {"rule": {"1": []}, "mcq": {"1": []}},
                "ditiansui": {"rule": {"1": []}, "mcq": {"1": []}},
                "zipingzhenquan": {"rule": {"1": []}, "mcq": {"1": []}},
            },
            "boundary_samples": {
                "sanmingtonghui": {"rule": ["tiny_001_r000", "tiny_001_r001"], "mcq": []},
                "qiongtongbaojian": {"rule": [], "mcq": []},
                "ditiansui": {"rule": [], "mcq": []},
                "zipingzhenquan": {"rule": [], "mcq": []},
            },
        }
        sm_path = base / "sample_manifest_v1.json"
        sm_path.write_bytes(c.serialize_json(sm))
        report = {"kind": "decision_report_v1",
                  "sample_manifest_sha256": c.sha256_bytes(c.serialize_json(sm)),
                  "expansion_manifests_sha256": [],
                  "verdict": "EXPAND",
                  "pending_expands": [{"book": "sanmingtonghui", "type": "rule"}]}
        report_path = base / "decision_report_v1.json"
        report_path.write_bytes(c.serialize_json(report))
        out = base / "out"
        fixtures.run_cli("classic_acceptance_sampling.py", "expand",
                         "--sample-manifest", str(sm_path),
                         "--decision-report", str(report_path),
                         "--chapter-manifest", str(chman_path),
                         "--data-root", str(data), "--out", str(out))
        exp = fixtures.read_json(out / "expansion_manifest_v1.json")
        assert exp["kind"] == "expansion_manifest_v1"
        assert exp["round"] == 1
        assert exp["expanded_pairs"] == [{"book": "sanmingtonghui", "type": "rule"}]
        rule_exp = exp["expansions"]["sanmingtonghui"]["rule"]
        # s1: population 14, initial 10, boundary 2 -> remaining 2 -> added min(k=5, 2)=2
        assert rule_exp["1"]["population"] == 14
        assert rule_exp["1"]["initial_random"] == 10
        assert rule_exp["1"]["boundary"] == 2
        assert rule_exp["1"]["k"] == 5
        assert rule_exp["1"]["added"] == 2
        assert rule_exp["1"]["new_ids"] == sorted(set(s1_all) - set(s1_all[:10]))
        # s2: population 6, initial 6, boundary 0 -> remaining 0 -> added 0
        assert rule_exp["2"]["population"] == 6
        assert rule_exp["2"]["added"] == 0
        assert rule_exp["2"]["new_ids"] == []
        assert exp["totals"]["sanmingtonghui"]["rule"] == 2
        # determinism
        out2 = base / "out2"
        fixtures.run_cli("classic_acceptance_sampling.py", "expand",
                         "--sample-manifest", str(sm_path),
                         "--decision-report", str(report_path),
                         "--chapter-manifest", str(chman_path),
                         "--data-root", str(data), "--out", str(out2))
        assert (out2 / "expansion_manifest_v1.json").read_bytes() == \
            (out / "expansion_manifest_v1.json").read_bytes()
        # binding failure: report does not bind this sample manifest
        bad = dict(report)
        bad["sample_manifest_sha256"] = "0" * 64
        bad_path = base / "bad_report.json"
        bad_path.write_bytes(c.serialize_json(bad))
        result = subprocess.run(
            [sys.executable, str(fixtures.SCRIPTS / "classic_acceptance_sampling.py"),
             "expand", "--sample-manifest", str(sm_path), "--decision-report", str(bad_path),
             "--chapter-manifest", str(chman_path), "--data-root", str(data),
             "--out", str(base / "out_bad")],
            capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert result.returncode != 0
        assert "does not bind" in result.stdout + result.stderr
        # no pending expands -> refuse
        empty = dict(report)
        empty["pending_expands"] = []
        empty_path = base / "empty_report.json"
        empty_path.write_bytes(c.serialize_json(empty))
        result = subprocess.run(
            [sys.executable, str(fixtures.SCRIPTS / "classic_acceptance_sampling.py"),
             "expand", "--sample-manifest", str(sm_path), "--decision-report", str(empty_path),
             "--chapter-manifest", str(chman_path), "--data-root", str(data),
             "--out", str(base / "out_empty")],
            capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert result.returncode != 0
        assert "pending_expands" in result.stdout + result.stderr
    finally:
        fixtures.rmtree_force(base)
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest tests/test_classic_acceptance_sampling.py -q -k expand`
Expected: exit code != 0（`run_cli` 断言失败：unknown subcommand `expand`）

- [ ] **Step 3: 实现（追加到 `scripts/classic_acceptance_sampling.py`）**

```python
def cmd_expand(argv):
    flags, _ = c.parse_flags(argv)
    sm_path = c.flag1(flags, "sample-manifest")
    report_path = c.flag1(flags, "decision-report")
    chman_path = c.flag1(flags, "chapter-manifest")
    out_dir = Path(c.flag1(flags, "out"))
    source, _ = c.build_source(flags)
    sm_sha = c.sha256_bytes(c.lf_bytes(Path(sm_path).read_bytes()))
    report_sha = c.sha256_bytes(c.lf_bytes(Path(report_path).read_bytes()))
    sample_manifest = json.loads(c.lf_bytes(Path(sm_path).read_bytes()).decode("utf-8"))
    c.require(sample_manifest.get("kind") == "sample_manifest_v1",
              "sample manifest: wrong kind")
    report = json.loads(c.lf_bytes(Path(report_path).read_bytes()).decode("utf-8"))
    c.require(report.get("kind") == "decision_report_v1",
              "decision report: wrong kind")
    c.require(report.get("sample_manifest_sha256") == sm_sha,
              "decision report does not bind this sample manifest")
    pending = report.get("pending_expands") or []
    c.require(pending, "decision report has no pending_expands; nothing to expand")
    chapter_manifest, _ = load_chapter_manifest(chman_path)
    universe, _ = load_universe(chapter_manifest, source)
    boundary = boundary_items(chapter_manifest)
    expansions = {}
    totals = {}
    for pair in pending:
        book, item_type = pair["book"], pair["type"]
        population = universe[(book, item_type)]
        k_table = compute_k_table(book, item_type, population)
        bset = set(boundary["rule"] if item_type == "rule" else boundary["mcq"])
        initial = set()
        for ids in sample_manifest["samples"][book][item_type].values():
            initial.update(ids)
        chapter_of = {}
        if book == "sanmingtonghui":
            for ch in chapter_manifest["chapters"]:
                for iid in ch["rule_ids"] + ch["mcq_ids"]:
                    chapter_of[iid] = ch["chapter_index"]
        remaining = defaultdict(list)
        for iid, chapter in population.items():
            if iid not in bset and iid not in initial:
                remaining[stratum_of(book, chapter)].append(iid)
        pops = defaultdict(int)
        for iid, chapter in population.items():
            pops[stratum_of(book, chapter)] += 1
        per_stratum = {}
        added_total = 0
        for stratum in sorted(set(pops) | set(remaining)):
            ranked = sorted(remaining.get(stratum, []),
                            key=lambda iid: (c.expand_score(book, item_type, stratum, iid), iid))
            k = k_table.get(stratum, 0)
            added = min(k, len(ranked))                     # design §6.3
            per_stratum[str(stratum)] = {
                "population": pops.get(stratum, 0),
                "initial_random": len(sample_manifest["samples"][book][item_type]
                                      .get(str(stratum), [])),
                "boundary": sum(1 for iid in bset
                                if stratum_of(book, chapter_of.get(iid)) == stratum),
                "k": k,
                "added": added,
                "new_ids": sorted(ranked[:added]),
            }
            added_total += added
        selected = [iid for info in per_stratum.values() for iid in info["new_ids"]]
        c.require(not (set(selected) & (initial | bset)),
                  f"expansion overlap with initial sample/boundary for {book}/{item_type}")
        expansions.setdefault(book, {})[item_type] = per_stratum
        totals.setdefault(book, {})[item_type] = added_total
    manifest = {
        "schema_version": "1.0",
        "kind": "expansion_manifest_v1",
        "algorithm_version": SAMPLING_ALGO_VERSION,
        "round": 1 + len(report.get("expansion_manifests_sha256") or []),
        "sample_manifest_sha256": sm_sha,
        "decision_report_sha256": report_sha,
        "expanded_pairs": pending,
        "generator": generator_identity(),
        "expansions": expansions,
        "totals": totals,
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    payload = c.serialize_json(manifest)
    path = out_dir / "expansion_manifest_v1.json"
    path.write_bytes(payload)
    print("expansion manifest:", path)
    print("sha256:", c.sha256_bytes(payload))
    print("totals:", totals)
```

dispatch 分支替换为：

```python
        if cmd == "sample":
            cmd_sample(argv[1:])
        elif cmd == "expand":
            cmd_expand(argv[1:])
        else:
            raise RuntimeError(f"unknown subcommand: {cmd!r} (expected sample|expand)")
```

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m pytest tests/test_classic_acceptance_sampling.py -q`
Expected: 全部通过

- [ ] **Step 5: Commit**

```bash
git add scripts/classic_acceptance_sampling.py tests/test_classic_acceptance_sampling.py
git commit -m "feat(acceptance): per-stratum expansion round (min(k, remaining), disjoint)"
```

---

### Task 8: final acceptance package（`finalize`）

**Files:**
- Modify: `scripts/classic_acceptance_review.py`（追加）
- Test: `tests/test_classic_acceptance_review.py`（追加）

- [ ] **Step 1: 写失败测试**

向 `tests/test_classic_acceptance_review.py` 追加：

```python
def test_finalize_requires_terminal_verdict():
    report = {"kind": "decision_report_v1", "verdict": "EXPAND",
              "primary_sha256": "0" * 64, "sample_manifest_sha256": "1" * 64,
              "second_review_sha256": None, "arbitration_sha256": None,
              "expansion_manifests_sha256": []}
    with pytest.raises(RuntimeError, match="terminal verdict"):
        review.check_finalize(report)


def test_finalize_chain(tmp):
    base, data, chman_path, man, source, sm = tiny
    sm_path = base / "sample_manifest_v1.json"
    sm_path.write_bytes(c.serialize_json(sm))
    primary = _mini_primary()
    primary["sample_manifest_sha256"] = fixtures.sha256_file(sm_path)
    items = []
    for book in c.BOOKS:
        for item_type in ("rule", "mcq"):
            for ids in sm["samples"][book][item_type].values():
                items.extend(_primary_entry(book, item_type, i) for i in ids)
    for item_type in ("rule", "mcq"):
        items.extend(_primary_entry("sanmingtonghui", item_type, i)
                     for i in sm["boundary_samples"]["sanmingtonghui"][item_type])
    primary["items"] = items
    p_path = base / "primary_ok.json"
    fixtures.write_json(p_path, primary)
    out = base / "finalize_out"
    fixtures.run_cli("classic_acceptance_review.py", "decide",
                     "--primary", str(p_path), "--sample-manifest", str(sm_path),
                     "--chapter-manifest", str(chman_path),
                     "--data-root", str(data), "--out", str(out))
    report_path = out / "decision_report_v1.json"
    assert fixtures.read_json(report_path)["verdict"] == "ACCEPT"
    fixtures.run_cli("classic_acceptance_review.py", "finalize",
                     "--decision-report", str(report_path), "--primary", str(p_path),
                     "--sample-manifest", str(sm_path), "--out", str(out))
    final = fixtures.read_json(out / "final_acceptance_package_v1.json")
    assert final["final_verdict"] == "ACCEPT"
    assert final["primary_sha256"] == fixtures.sha256_file(p_path)
    assert final["decision_report_sha256"] == fixtures.sha256_file(report_path)
    assert final["sample_manifest_sha256"] == fixtures.sha256_file(sm_path)
    assert final["second_review_sha256"] is None
    assert final["arbitration_sha256"] is None
    assert final["reviewer_list"] == ["r1"]
    # tampered primary must fail the SHA binding check
    other_primary = json.loads(json.dumps(primary))
    other_primary["items"][0]["verdict"] = "PASS_WITH_MINOR"
    other_primary["items"][0]["findings"] = [fixtures.minor()]
    other = base / "primary_other.json"
    fixtures.write_json(other, other_primary)
    result = subprocess.run(
        [sys.executable, str(fixtures.SCRIPTS / "classic_acceptance_review.py"),
         "finalize", "--decision-report", str(report_path), "--primary", str(other),
         "--sample-manifest", str(sm_path), "--out", str(base / "finalize_bad")],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert result.returncode != 0
    assert "does not bind" in result.stdout + result.stderr
```

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest tests/test_classic_acceptance_review.py -q -k finalize`
Expected: `AttributeError: ... has no attribute 'check_finalize'` / unknown subcommand `finalize`

- [ ] **Step 3: 实现（追加到 `scripts/classic_acceptance_review.py`）**

```python
def check_finalize(report):
    c.require(report.get("kind") == "decision_report_v1",
              "finalize: not a decision report")
    c.require(report.get("verdict") in ("ACCEPT", "REJECT"),
              f"finalize requires a terminal verdict (ACCEPT|REJECT), "
              f"got {report.get('verdict')!r}")


def cmd_finalize(argv):
    import datetime
    flags, _ = c.parse_flags(argv)
    report_path = c.flag1(flags, "decision-report")
    primary_path = c.flag1(flags, "primary")
    sm_path = c.flag1(flags, "sample-manifest")
    out_dir = Path(c.flag1(flags, "out"))
    expansion_paths = c.flagn(flags, "expansion-manifest")
    second_path = c.flag_opt(flags, "second")
    arbitration_path = c.flag_opt(flags, "arbitration")
    report = load_json_file(report_path)
    primary = load_json_file(primary_path)
    check_finalize(report)
    c.require(report.get("primary_sha256") == sha256_file(primary_path),
              "decision report does not bind this primary package")
    c.require(report.get("sample_manifest_sha256") == sha256_file(sm_path),
              "decision report does not bind this sample manifest")
    exp_shas = [sha256_file(p) for p in expansion_paths]
    c.require((report.get("expansion_manifests_sha256") or []) == exp_shas,
              "decision report expansion bindings mismatch")
    if report.get("second_review_sha256"):
        c.require(second_path and sha256_file(second_path) == report["second_review_sha256"],
                  "--second <receipt> must match the decision report binding")
    if report.get("arbitration_sha256"):
        c.require(arbitration_path
                  and sha256_file(arbitration_path) == report["arbitration_sha256"],
                  "--arbitration <receipt> must match the decision report binding")
    package = {
        "schema_version": "1.0",
        "kind": "final_acceptance_package_v1",
        "final_verdict": report["verdict"],
        "decision_report_sha256": sha256_file(report_path),
        "primary_sha256": report["primary_sha256"],
        "second_review_sha256": report.get("second_review_sha256"),
        "arbitration_sha256": report.get("arbitration_sha256"),
        "sample_manifest_sha256": report["sample_manifest_sha256"],
        "expansion_manifests_sha256": exp_shas,
        "reviewer_list": primary.get("reviewer_list"),
        "generated_at": datetime.date.today().isoformat(),
    }
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "final_acceptance_package_v1.json").write_bytes(c.serialize_json(package))
    print("final acceptance package:", out_dir / "final_acceptance_package_v1.json")
    print("final verdict:", package["final_verdict"])
```

dispatch 分支增加：

```python
        elif cmd == "finalize":
            cmd_finalize(argv[1:])
```

- [ ] **Step 4: 运行测试确认通过**

Run: `python -m pytest tests/test_classic_acceptance_review.py -q`
Expected: 全部通过

- [ ] **Step 5: Commit**

```bash
git add scripts/classic_acceptance_review.py tests/test_classic_acceptance_review.py
git commit -m "feat(acceptance): final acceptance package assembly"
```

---

### Task 9: fake 数据端到端

**Files:**
- Modify: `tests/classic_acceptance_fixtures.py`（追加大 fake 数据集 + 审核填写辅助）
- Create: `tests/test_classic_acceptance_e2e.py`

- [ ] **Step 1: 向 `tests/classic_acceptance_fixtures.py` 追加**

```python
# ---- big fake dataset: EXACT real populations / strata / boundary counts /
# zero-output chapters (design §3.3/§4.2/§4.3 with the F1 errata).
STRATA = [(1, 1, 80), (2, 81, 89), (3, 90, 162), (4, 163, 184), (5, 185, 244),
          (6, 245, 304), (7, 305, 346), (8, 347, 367), (9, 368, 383)]
POP = {1: (1542, 777), 2: (74, 59), 3: (708, 593), 4: (291, 211), 5: (1320, 1226),
       6: (1274, 1187), 7: (1108, 843), 8: (505, 367), 9: (1221, 840)}
BOUNDARY_COUNTS = {1: (14, 14), 80: (1, 1), 81: (2, 2), 90: (15, 14), 163: (28, 4),
                   185: (40, 38), 245: (35, 32), 305: (15, 14), 347: (12, 9),
                   368: (81, 49), 383: (24, 17)}
ZERO_RULE = {25, 56, 72}
ZERO_MCQ = {25, 26, 56, 72, 112}
OTHER_POP = {"qiongtongbaojian": (2312, 2120), "ditiansui": (799, 646),
             "zipingzhenquan": (156, 155)}
FAKE_SNAP = "knowledge_base/classic_texts/sanmingtonghui/formal/source_snapshots/" + "f" * 64


def _distribute(total, chapters):
    assert total >= len(chapters) >= 1
    base, extra = divmod(total - len(chapters), len(chapters))
    return {ci: 1 + base + (1 if i < extra else 0) for i, ci in enumerate(chapters)}


def build_fake_dataset(base):
    base = Path(base)
    rule_counts, mcq_counts = {}, {}
    for _idx, lo, hi in STRATA:
        pop_r, pop_m = POP[_idx]
        chs = list(range(lo, hi + 1))
        dist_r = [ci for ci in chs if ci not in ZERO_RULE and ci not in BOUNDARY_COUNTS]
        dist_m = [ci for ci in chs if ci not in ZERO_MCQ and ci not in BOUNDARY_COUNTS]
        b_r = sum(BOUNDARY_COUNTS[ci][0] for ci in chs if ci in BOUNDARY_COUNTS)
        b_m = sum(BOUNDARY_COUNTS[ci][1] for ci in chs if ci in BOUNDARY_COUNTS)
        counts_r = _distribute(pop_r - b_r, dist_r)
        counts_m = _distribute(pop_m - b_m, dist_m)
        for ci in chs:
            rule_counts[ci] = (BOUNDARY_COUNTS[ci][0] if ci in BOUNDARY_COUNTS
                               else counts_r.get(ci, 0))
            mcq_counts[ci] = (BOUNDARY_COUNTS[ci][1] if ci in BOUNDARY_COUNTS
                              else counts_m.get(ci, 0))
    assert sum(rule_counts.values()) == 8043
    assert sum(mcq_counts.values()) == 6103
    assert {ci for ci, n in rule_counts.items() if n == 0} == ZERO_RULE
    assert {ci for ci, n in mcq_counts.items() if n == 0} == ZERO_MCQ
    assert all(rule_counts[ci] > 0 for ci in range(1, 384) if mcq_counts[ci] > 0)
    chapters, rules, mcqs = [], [], []
    for ci in range(1, 384):
        raw_rel = f"{FAKE_SNAP}/extracted/raw_{ci:03d}.txt"
        p = base / raw_rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"第{ci}章 原文内容 其一。\n第{ci}章 原文内容 其二。\n",
                     encoding="utf-8", newline="\n")
        rule_ids = [f"smth_{ci:03d}_r{i:04d}" for i in range(rule_counts[ci])]
        mcq_ids = [f"smth_{ci:03d}_m{i:04d}" for i in range(mcq_counts[ci])]
        chapters.append({"chapter_index": ci, "title": f"第{ci}章·测试",
                         "is_legacy": ci <= 80, "raw_source_path": raw_rel,
                         "rule_ids": rule_ids, "mcq_ids": mcq_ids,
                         "rule_count": len(rule_ids), "mcq_count": len(mcq_ids),
                         "zero_rule": ci in ZERO_RULE, "zero_mcq": ci in ZERO_MCQ})
        for i in range(rule_counts[ci]):
            rules.append({"id": f"smth_{ci:03d}_r{i:04d}", "category": "测试",
                          "subject": "测试", "condition": "测试条件",
                          "rule": f"第{ci}章测试规则{i}。",
                          "original_text": f"第{ci}章 原文内容其一",
                          "source_book": "三命通会", "source_chapter": str(ci)})
        for i in range(mcq_counts[ci]):
            mcqs.append({"question": f"第{ci}章测试问题{i}？",
                         "options": {"A": "对", "B": "错", "C": "否", "D": "疑"},
                         "answer": "A", "explanation": "测试解释。",
                         "difficulty": "初级", "category": "测试",
                         "source_rule_id": f"smth_{ci:03d}_r0000",
                         "id": f"smth_{ci:03d}_m{i:04d}"})
    sm_dir = base / "knowledge_base" / "classic_texts" / "sanmingtonghui"
    write_json(sm_dir / "all_rules.json", rules)
    (sm_dir / "all_mcq.jsonl").write_bytes(
        "".join(json.dumps(m, ensure_ascii=False) + "\n" for m in mcqs).encode("utf-8"))
    for book, (nr, nm) in OTHER_POP.items():
        bdir = base / "knowledge_base" / "classic_texts" / book
        bdir.mkdir(parents=True, exist_ok=True)
        brules = [{"id": f"{book}_r{i:05d}", "category": "测试", "subject": "测试",
                   "condition": "测试", "rule": f"{book}测试规则{i}。",
                   "original_text": f"{book}原文{i}", "source_book": book,
                   "source_chapter": f"一、测试节{i}"} for i in range(nr)]
        bmcqs = [{"question": f"{book}测试问题{i}？",
                  "options": {"A": "对", "B": "错", "C": "否", "D": "疑"},
                  "answer": "A", "explanation": "测试解释。", "difficulty": "初级",
                  "category": "测试", "source_rule_id": f"{book}_r{i:05d}",
                  "id": f"{book}_m{i:05d}"} for i in range(nm)]
        write_json(bdir / "all_rules.json", brules)
        (bdir / "all_mcq.jsonl").write_bytes(
            "".join(json.dumps(m, ensure_ascii=False) + "\n" for m in bmcqs).encode("utf-8"))
    (base / "knowledge_base" / "classic_texts" / "qiongtongbaojian"
     / "quarantine_rules.jsonl").write_bytes(b'{"id": "fake_q_1"}\n')
    chman = {"schema_version": "1.0", "chapter_count": 383,
             "zero_rule_chapters": sorted(ZERO_RULE),
             "zero_mcq_chapters": sorted(ZERO_MCQ), "chapters": chapters}
    chman_path = base / "chapter_manifest.json"
    write_json(chman_path, chman)
    return base, chman_path


# ---- review-fill helpers (fake reviewers) ----

def make_primary(packet_path, out_path, verdicts=None, default="PASS"):
    packet = read_json(packet_path)
    items = []
    for e in packet["items"]:
        key = (e["book"], e["type"], e["id"])
        verdict, findings = (verdicts or {}).get(key, (default, []))
        items.append({"item": {"book": e["book"], "type": e["type"], "id": e["id"],
                               "source_chapter": e.get("source_chapter")},
                      "verdict": verdict, "findings": findings})
    primary = {"schema_version": "1.0", "kind": "primary_review_package",
               "sample_manifest_sha256": packet["sample_manifest_sha256"],
               "expansion_manifests_sha256": packet.get("expansion_manifests_sha256") or [],
               "items": items, "overall_stats": {"note": "recomputed by decide"},
               "zero_output_report": packet["integrity"]["zero_output_chapters"],
               "reviewer_list": ["e2e-reviewer-1"]}
    write_json(out_path, primary)
    return str(out_path)


def make_second(primary_path, out_path, agree=None, default_agree=True):
    primary = read_json(primary_path)
    entries = []
    for entry in primary["items"]:
        item = entry["item"]
        for idx, f in enumerate(entry["findings"]):
            if f["severity"] != "critical":
                continue
            ref = (item["book"], item["type"], item["id"], idx)
            a = agree.get(ref, default_agree) if agree else default_agree
            entries.append({"book": item["book"], "type": item["type"], "id": item["id"],
                            "finding_index": idx, "first_severity": "critical",
                            "first_category": f["category"], "agree": a,
                            "evidence_text": "e2e second review evidence",
                            "reviewer": "e2e-reviewer-2",
                            "reviewed_at": "2026-08-23T00:00:00"})
    receipt = {"schema_version": "1.0", "kind": "second_review_receipt_v1",
               "primary_sha256": sha256_file(primary_path), "entries": entries,
               "reviewer": "e2e-reviewer-2", "reviewed_at": "2026-08-23T00:00:00"}
    write_json(out_path, receipt)
    return str(out_path)


def make_arbitration(primary_path, second_path, out_path, decisions=None,
                     default_decision="critical"):
    second = read_json(second_path)
    entries = []
    for e in second["entries"]:
        if e["agree"]:
            continue
        ref = (e["book"], e["type"], e["id"], e["finding_index"])
        d = decisions.get(ref, default_decision) if decisions else default_decision
        entries.append({"book": e["book"], "type": e["type"], "id": e["id"],
                        "finding_index": e["finding_index"], "decision": d,
                        "reasoning": "e2e arbitration reasoning",
                        "arbitrator": "e2e-arbitrator",
                        "reviewed_at": "2026-08-23T00:00:00"})
    receipt = {"schema_version": "1.0", "kind": "arbitration_receipt_v1",
               "primary_sha256": sha256_file(primary_path),
               "second_review_sha256": sha256_file(second_path),
               "reviewer_first": "e2e-reviewer-1", "reviewer_second": "e2e-reviewer-2",
               "arbitrator": "e2e-arbitrator", "reviewed_at": "2026-08-23T00:00:00",
               "entries": entries}
    write_json(out_path, receipt)
    return str(out_path)
```

- [ ] **Step 2: 创建 `tests/test_classic_acceptance_e2e.py`（失败测试）**

```python
"""Fake-data end-to-end tests for the classic-texts manual acceptance.

The fake dataset reproduces the EXACT real stratum populations, boundary
chapter counts and zero-output chapters, so the e2e asserts the real frozen
totals (609 rules + 382 MCQ) and every §6.2 decision path. Fully offline:
no model API, no Phase 8, no network, no writes outside .tmp/.
"""
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import classic_acceptance_common as c
import classic_acceptance_fixtures as fixtures


@pytest.fixture(scope="module")
def big():
    base = fixtures.tmp_dir("acceptance_e2e")
    data, chman_path = fixtures.build_fake_dataset(base / "data")
    yield base, data, chman_path
    fixtures.rmtree_force(base)


def _initial_sample(big, run_name):
    base, data, chman_path = big
    run = base / run_name
    run.mkdir(parents=True, exist_ok=True)
    fixtures.run_cli("classic_acceptance_sampling.py", "sample",
                     "--chapter-manifest", str(chman_path),
                     "--data-root", str(data), "--out", str(run))
    return run / "sample_manifest_v1.json"


def _packet(big, run, sm_path, expansion=None):
    base, data, chman_path = big
    args = ["classic_acceptance_review.py", "packet", "--sample-manifest", str(sm_path)]
    if expansion:
        args += ["--expansion-manifest", str(expansion)]
    args += ["--chapter-manifest", str(chman_path), "--data-root", str(data),
             "--out", str(run)]
    fixtures.run_cli(*args)
    return run / "review_packet_v1.json"


def _decide(big, run, primary, sm_path, second=None, arbitration=None, expansion=None):
    base, data, chman_path = big
    args = ["classic_acceptance_review.py", "decide", "--primary", str(primary)]
    if second:
        args += ["--second", str(second)]
    if arbitration:
        args += ["--arbitration", str(arbitration)]
    if expansion:
        args += ["--expansion-manifest", str(expansion)]
    args += ["--sample-manifest", str(sm_path), "--chapter-manifest", str(chman_path),
             "--data-root", str(data), "--out", str(run)]
    fixtures.run_cli(*args)
    return fixtures.read_json(run / "decision_report_v1.json")


def test_e2e_sample_totals(big):
    sm_path = _initial_sample(big, "run_totals")
    sm = fixtures.read_json(sm_path)
    assert sm["totals"] == {"rule": {"random": 342, "boundary": 267, "total": 609},
                            "mcq": {"random": 128, "boundary": 194, "total": 382}}
    assert sm["k_table"]["sanmingtonghui"]["mcq"]["8"] == 7   # F1 errata


def test_e2e_accept(big):
    sm_path = _initial_sample(big, "run_accept")
    run = big[0] / "run_accept"
    packet = _packet(big, run, sm_path)
    assert len(fixtures.read_json(packet)["items"]) == 991
    primary = fixtures.make_primary(packet, run / "primary_review_package_v1.json")
    report = _decide(big, run, primary, sm_path)
    assert report["verdict"] == "ACCEPT"
    assert report["fired_rules"] == []
    assert report["second_review_sha256"] is None
    assert report["metrics"]["zipingzhenquan"]["rule"]["critical_rate"] == "0/5"
    fixtures.run_cli("classic_acceptance_review.py", "finalize",
                     "--decision-report", str(run / "decision_report_v1.json"),
                     "--primary", primary, "--sample-manifest", str(sm_path),
                     "--out", str(run))
    final = fixtures.read_json(run / "final_acceptance_package_v1.json")
    assert final["final_verdict"] == "ACCEPT"


def test_e2e_boundary_critical_reject(big):
    run = big[0] / "run_boundary"
    sm_path = _initial_sample(big, "run_boundary")
    sm = fixtures.read_json(sm_path)
    bid = sm["boundary_samples"]["sanmingtonghui"]["rule"][0]
    packet = _packet(big, run, sm_path)
    primary = fixtures.make_primary(
        packet, run / "primary_review_package_v1.json",
        {("sanmingtonghui", "rule", bid): ("FAIL", [fixtures.critical()])})
    second = fixtures.make_second(primary, run / "second_review_receipt_v1.json")
    report = _decide(big, run, primary, sm_path, second=second)
    assert report["verdict"] == "REJECT"
    assert report["fired_rules"] == ["BOUNDARY"]


def test_e2e_boundary_arbitration(big):
    run = big[0] / "run_arbitration"
    sm_path = _initial_sample(big, "run_arbitration")
    sm = fixtures.read_json(sm_path)
    bid = sm["boundary_samples"]["sanmingtonghui"]["rule"][0]
    ref = ("sanmingtonghui", "rule", bid, 0)
    packet = _packet(big, run, sm_path)
    primary = fixtures.make_primary(
        packet, run / "primary_review_package_v1.json",
        {("sanmingtonghui", "rule", bid): ("FAIL", [fixtures.critical()])})
    second = fixtures.make_second(primary, run / "second_review_receipt_v1.json",
                                  agree={ref: False})
    # arbitration upholds -> REJECT
    arb = fixtures.make_arbitration(primary, second, run / "arbitration_receipt_v1.json")
    report = _decide(big, run, primary, sm_path, second=second, arbitration=arb)
    assert report["verdict"] == "REJECT"
    assert report["fired_rules"] == ["BOUNDARY"]
    # arbitration downgrades -> boundary critical removed, item becomes minor-only
    arb2 = fixtures.make_arbitration(primary, second, run / "arbitration_receipt_v2.json",
                                     decisions={ref: "non_critical"})
    report2 = _decide(big, run, primary, sm_path, second=second, arbitration=arb2)
    assert report2["verdict"] == "ACCEPT"
    assert report2["metrics"]["sanmingtonghui"]["rule"]["minor_only_items"] == 1


def test_e2e_stratum_cascade_reject(big):
    run = big[0] / "run_cascade"
    sm_path = _initial_sample(big, "run_cascade")
    sm = fixtures.read_json(sm_path)
    iid = sm["samples"]["sanmingtonghui"]["rule"]["2"][0]   # random s2 item
    packet = _packet(big, run, sm_path)
    primary = fixtures.make_primary(
        packet, run / "primary_review_package_v1.json",
        {("sanmingtonghui", "rule", iid): ("FAIL", [fixtures.critical()])})
    second = fixtures.make_second(primary, run / "second_review_receipt_v1.json")
    report = _decide(big, run, primary, sm_path, second=second)
    assert report["verdict"] == "REJECT"
    assert report["fired_rules"] == ["STRATUM_CASCADE"]      # 1/7 > 8%


def test_e2e_reject_gate(big):
    run = big[0] / "run_gate"
    sm_path = _initial_sample(big, "run_gate")
    sm = fixtures.read_json(sm_path)
    mid = sm["samples"]["zipingzhenquan"]["mcq"]["1"][0]
    packet = _packet(big, run, sm_path)
    primary = fixtures.make_primary(
        packet, run / "primary_review_package_v1.json",
        {("zipingzhenquan", "mcq", mid): ("FAIL", [fixtures.critical()])})
    second = fixtures.make_second(primary, run / "second_review_receipt_v1.json")
    report = _decide(big, run, primary, sm_path, second=second)
    assert report["verdict"] == "REJECT"
    assert report["fired_rules"] == ["REJECT_GATE"]          # 1/5 = 20% > 5%


def test_e2e_minor_gate_reject(big):
    run = big[0] / "run_minor"
    sm_path = _initial_sample(big, "run_minor")
    sm = fixtures.read_json(sm_path)
    mid = sm["samples"]["zipingzhenquan"]["mcq"]["1"][0]
    packet = _packet(big, run, sm_path)
    primary = fixtures.make_primary(
        packet, run / "primary_review_package_v1.json",
        {("zipingzhenquan", "mcq", mid): ("PASS_WITH_MINOR", [fixtures.minor()])})
    report = _decide(big, run, primary, sm_path)
    assert report["verdict"] == "REJECT"
    assert report["fired_rules"] == ["REJECT_GATE"]          # 1/5 = 20% > 15%


def test_e2e_expand_then_accept(big):
    base, data, chman_path = big
    r1 = base / "run_expand_r1"
    r1.mkdir(parents=True, exist_ok=True)
    sm_path = r1 / "sample_manifest_v1.json"
    fixtures.run_cli("classic_acceptance_sampling.py", "sample",
                     "--chapter-manifest", str(chman_path),
                     "--data-root", str(data), "--out", str(r1))
    sm = fixtures.read_json(sm_path)
    # 15 criticals on RANDOM items of strata 1/5/6:
    # stratum rates 4/61, 6/80, 5/73 (all < 8%); book rate 15/511 in (2%, 5%]
    verdicts = {}
    for s, n in (("1", 4), ("5", 6), ("6", 5)):
        for iid in sm["samples"]["sanmingtonghui"]["rule"][s][:n]:
            verdicts[("sanmingtonghui", "rule", iid)] = ("FAIL", [fixtures.critical()])
    packet = _packet(big, r1, sm_path)
    primary = fixtures.make_primary(packet, r1 / "primary_review_package_v1.json", verdicts)
    second = fixtures.make_second(primary, r1 / "second_review_receipt_v1.json")
    report = _decide(big, r1, primary, sm_path, second=second)
    assert report["verdict"] == "EXPAND"
    assert report["pending_expands"] == [{"book": "sanmingtonghui", "type": "rule"}]
    assert report["metrics"]["sanmingtonghui"]["rule"] == {
        "reviewed": 511, "critical_items": 15, "critical_rate": "15/511",
        "minor_only_items": 0, "minor_rate": "0/511"}
    # expansion round: every stratum adds k_s -> 244 new items, disjoint
    fixtures.run_cli("classic_acceptance_sampling.py", "expand",
                     "--sample-manifest", str(sm_path),
                     "--decision-report", str(r1 / "decision_report_v1.json"),
                     "--chapter-manifest", str(chman_path),
                     "--data-root", str(data), "--out", str(r1))
    exp_path = r1 / "expansion_manifest_v1.json"
    exp = fixtures.read_json(exp_path)
    assert exp["expanded_pairs"] == [{"book": "sanmingtonghui", "type": "rule"}]
    assert sum(info["added"] for info in
               exp["expansions"]["sanmingtonghui"]["rule"].values()) == 244
    old_ids = set()
    for ids in sm["samples"]["sanmingtonghui"]["rule"].values():
        old_ids.update(ids)
    old_ids.update(sm["boundary_samples"]["sanmingtonghui"]["rule"])
    new_ids = set()
    for info in exp["expansions"]["sanmingtonghui"]["rule"].values():
        new_ids.update(info["new_ids"])
    assert not (new_ids & old_ids)
    # round 2: all new items PASS -> 15/755 <= 2% -> ACCEPT
    r2 = base / "run_expand_r2"
    r2.mkdir(parents=True, exist_ok=True)
    packet2 = _packet(big, r2, sm_path, expansion=exp_path)
    assert len(fixtures.read_json(packet2)["items"]) == 1235   # 991 + 244
    primary2 = fixtures.make_primary(packet2, r2 / "primary_review_package_v1.json", verdicts)
    second2 = fixtures.make_second(primary2, r2 / "second_review_receipt_v1.json")
    report2 = _decide(big, r2, primary2, sm_path, second=second2, expansion=exp_path)
    assert report2["verdict"] == "ACCEPT"
    assert report2["expanded_pairs"] == [{"book": "sanmingtonghui", "type": "rule"}]
    assert report2["metrics"]["sanmingtonghui"]["rule"]["critical_rate"] == "15/755"
    fixtures.run_cli("classic_acceptance_review.py", "finalize",
                     "--decision-report", str(r2 / "decision_report_v1.json"),
                     "--primary", primary2, "--second", second2,
                     "--sample-manifest", str(sm_path),
                     "--expansion-manifest", str(exp_path), "--out", str(r2))
    final = fixtures.read_json(r2 / "final_acceptance_package_v1.json")
    assert final["final_verdict"] == "ACCEPT"
    assert final["expansion_manifests_sha256"] == [fixtures.sha256_file(exp_path)]


def test_e2e_expanded_pair_fail_closed(big):
    base, data, chman_path = big
    r1 = base / "run_fc_r1"
    r1.mkdir(parents=True, exist_ok=True)
    sm_path = r1 / "sample_manifest_v1.json"
    fixtures.run_cli("classic_acceptance_sampling.py", "sample",
                     "--chapter-manifest", str(chman_path),
                     "--data-root", str(data), "--out", str(r1))
    sm = fixtures.read_json(sm_path)
    verdicts = {}
    for s, n in (("1", 4), ("5", 6), ("6", 5)):
        for iid in sm["samples"]["sanmingtonghui"]["rule"][s][:n]:
            verdicts[("sanmingtonghui", "rule", iid)] = ("FAIL", [fixtures.critical()])
    packet = _packet(big, r1, sm_path)
    primary = fixtures.make_primary(packet, r1 / "primary_review_package_v1.json", verdicts)
    second = fixtures.make_second(primary, r1 / "second_review_receipt_v1.json")
    report = _decide(big, r1, primary, sm_path, second=second)
    assert report["verdict"] == "EXPAND"
    fixtures.run_cli("classic_acceptance_sampling.py", "expand",
                     "--sample-manifest", str(sm_path),
                     "--decision-report", str(r1 / "decision_report_v1.json"),
                     "--chapter-manifest", str(chman_path),
                     "--data-root", str(data), "--out", str(r1))
    exp_path = r1 / "expansion_manifest_v1.json"
    exp = fixtures.read_json(exp_path)
    # round 2: +16 criticals on NEW items of strata 3/7/9 (2/57, 3/81, 11/179
    # all < 8%); book rate 31/755 in (2%, 5%] with the pair already expanded
    new_by_stratum = exp["expansions"]["sanmingtonghui"]["rule"]
    picks = (new_by_stratum["3"]["new_ids"][:2] + new_by_stratum["7"]["new_ids"][:3]
             + new_by_stratum["9"]["new_ids"][:11])
    assert len(picks) == 16
    for iid in picks:
        verdicts[("sanmingtonghui", "rule", iid)] = ("FAIL", [fixtures.critical()])
    r2 = base / "run_fc_r2"
    r2.mkdir(parents=True, exist_ok=True)
    packet2 = _packet(big, r2, sm_path, expansion=exp_path)
    primary2 = fixtures.make_primary(packet2, r2 / "primary_review_package_v1.json", verdicts)
    second2 = fixtures.make_second(primary2, r2 / "second_review_receipt_v1.json")
    report2 = _decide(big, r2, primary2, sm_path, second=second2, expansion=exp_path)
    assert report2["verdict"] == "REJECT"
    assert report2["fired_rules"] == ["EXPAND_GATE"]          # fail-closed, no 2nd expand
    assert report2["metrics"]["sanmingtonghui"]["rule"]["critical_rate"] == "31/755"


def test_e2e_integrity_reject(big):
    base, data, chman_path = big
    for name, rel in (("raw", f"{fixtures.FAKE_SNAP}/extracted/raw_025.txt"),
                      ("drift", "knowledge_base/classic_texts/qiongtongbaojian/quarantine_rules.jsonl")):
        copy = fixtures.tmp_dir(f"acceptance_e2e_integrity_{name}")
        shutil.copytree(data, copy / "data")
        (copy / "data" / rel).unlink()
        run = copy / "run"
        run.mkdir(parents=True, exist_ok=True)
        fixtures.run_cli("classic_acceptance_sampling.py", "sample",
                         "--chapter-manifest", str(chman_path),
                         "--data-root", str(copy / "data"), "--out", str(run))
        sm_path = run / "sample_manifest_v1.json"
        args = ["classic_acceptance_review.py", "packet", "--sample-manifest", str(sm_path),
                "--chapter-manifest", str(chman_path), "--data-root", str(copy / "data"),
                "--out", str(run)]
        fixtures.run_cli(*args)
        primary = fixtures.make_primary(run / "review_packet_v1.json",
                                        run / "primary_review_package_v1.json")
        report = _decide_paths(run, primary, sm_path, chman_path, copy / "data")
        assert report["verdict"] == "REJECT"
        assert report["fired_rules"] == ["INTEGRITY"]
        assert report["integrity"]["source_missing_chapters"] == ([25] if name == "raw" else [])
        assert report["integrity"]["missing_drift_files"] == (
            [] if name == "raw" else ["knowledge_base/classic_texts/qiongtongbaojian/quarantine_rules.jsonl"])
        fixtures.rmtree_force(copy)


def _decide_paths(run, primary, sm_path, chman_path, data_root):
    fixtures.run_cli("classic_acceptance_review.py", "decide", "--primary", str(primary),
                     "--sample-manifest", str(sm_path),
                     "--chapter-manifest", str(chman_path),
                     "--data-root", str(data_root), "--out", str(run))
    return fixtures.read_json(run / "decision_report_v1.json")
```

- [ ] **Step 3: 运行测试确认通过**

Run: `python -m pytest tests/test_classic_acceptance_e2e.py -q`
Expected: 10 passed（首次全链路：991 项 packet、EXPAND 244 项扩样、ACCEPT/REJECT 各路径）

- [ ] **Step 4: 全量回归**

Run: `python -m pytest tests/test_classic_acceptance_sampling.py tests/test_classic_acceptance_review.py tests/test_classic_acceptance_e2e.py tests/test_generate_acceptance_manifests.py -q`
Expected: 全部通过（冻结链测试不受影响）

- [ ] **Step 5: Commit**

```bash
git add tests/classic_acceptance_fixtures.py tests/test_classic_acceptance_e2e.py
git commit -m "test(acceptance): fake-data end-to-end scenarios (609+382, expand, fail-closed)"
```

---

### Task 10: 计划归档与交叉链接（已在计划提交时完成，实施者从 Task 0 开始）

计划文档与设计文档头部的交叉链接已在计划提交时以独立 docs commit 完成（本节仅为归档说明，无实施步骤）：

- 设计文档头部关联行新增：`- 实施计划：docs/superpowers/plans/2026-08-23-classic-texts-manual-acceptance-tooling.md（TDD 任务分解；工具链 fake smoke 通过后再启动真实人工审核）`
- 提交信息：`docs(acceptance): add TDD implementation plan for manual-acceptance tooling`

实施完成判据（Task 9 Step 4 已含）：四个相关测试文件全绿 + `python scripts/verify_smoke.py` 通过；真实运行产物留在 `.tmp/`，不提交。

---

## 附：CLI 速查（实现完成后真实运行的入口）

```powershell
# 1) 初始抽样（真实数据：冻结候选提交 + 冻结章节 manifest；产物在 .tmp/）
python scripts/classic_acceptance_sampling.py sample `
  --chapter-manifest docs/superpowers/specs/2026-08-20-classic-texts-chapter-identity-manifest.json `
  --candidate-commit 51eb92b5e332fd425e241c940ec4c45c243db6ed `
  --out .tmp/classic_acceptance_run/r1

# 2) 审核包
python scripts/classic_acceptance_review.py packet `
  --sample-manifest .tmp/classic_acceptance_run/r1/sample_manifest_v1.json `
  --chapter-manifest docs/superpowers/specs/2026-08-20-classic-texts-chapter-identity-manifest.json `
  --candidate-commit 51eb92b5e332fd425e241c940ec4c45c243db6ed `
  --out .tmp/classic_acceptance_run/r1

# 3) 人工填写 primary_review_package_v1.json（schema 见 §8.1 + Task 4 校验器）
python scripts/classic_acceptance_review.py validate-primary `
  --primary <path> --sample-manifest <path> [--expansion-manifest <path>]...

# 4) 二审/仲裁回执（全部 critical 必须覆盖）+ 校验
python scripts/classic_acceptance_review.py validate-second --second <path> --primary <path>
python scripts/classic_acceptance_review.py validate-arbitration --arbitration <path> --primary <path> --second <path>

# 5) 判定（verdict: ACCEPT | REJECT | EXPAND）
python scripts/classic_acceptance_review.py decide `
  --primary <path> [--second <path>] [--arbitration <path>] `
  --sample-manifest <path> [--expansion-manifest <path>]... `
  --chapter-manifest docs/superpowers/specs/2026-08-20-classic-texts-chapter-identity-manifest.json `
  --candidate-commit 51eb92b5e332fd425e241c940ec4c45c243db6ed `
  --out <run-dir>

# 6) 扩样（verdict == EXPAND 时；输出 expansion_manifest_v1.json）
python scripts/classic_acceptance_sampling.py expand `
  --sample-manifest <path> --decision-report <path> `
  --chapter-manifest docs/superpowers/specs/2026-08-20-classic-texts-chapter-identity-manifest.json `
  --candidate-commit 51eb92b5e332fd425e241c940ec4c45c243db6ed `
  --out <run-dir>

# 7) 终局组装（verdict 为 ACCEPT/REJECT 时）
python scripts/classic_acceptance_review.py finalize `
  --decision-report <path> --primary <path> [--second <path>] [--arbitration <path>] `
  --sample-manifest <path> [--expansion-manifest <path>]... --out <run-dir>
```

> 真实运行完成后**不**自动做 audit commit / annotated tag / 远端发布——那些属于 §8.3 发布链与正式门禁前置条件，维持 BLOCKED，仅当最终 verdict 为 `ACCEPT` 且逐项另行批准后执行。
