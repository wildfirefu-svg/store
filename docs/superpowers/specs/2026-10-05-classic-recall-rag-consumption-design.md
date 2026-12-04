# 经典文本 RAG 召回接入 — 消费路径设计（v1.0，设计已通过）

- 日期：2026-10-05
- 状态：设计已通过（DESIGN APPROVED，2026-10-07 终审 PASS）；**该 PASS 不证明测试已通过、不构成实施授权**。本文不是规格冻结；代码实施、数据迁移、提交、推送、部署或发布仍须分别授权。
- 上游依据：[蒸馏线治理与修复设计 v2.1](2026-09-17-classic-distillation-remediation-design.md)、M0-B 证据包（`fd8ffcf1…` / 清单 `d320ece7…`）、phase8/phase9a 消费链核查结论。
- 关联：本设计对应上游里程碑 M4（检索影响与迁移决策）的接入侧，不替代 M4 的对照实验与迁移裁定。

## 0. 本轮决策记录（用户 2026-10-05）

| 项 | 决策 |
| --- | --- |
| 合规路线 | 采用"合规化现有 `NON_COMPLIANT_CANDIDATE` 数据"，不重跑蒸馏 |
| 参数扩大 | 批准；累计预算上限 **≤ 8,000 次模型调用**，单一共享累计账本，禁止轮换账本 |
| 经典数据角色 | **RAG 召回语料**（须真实召回，非仅证据注入） |
| 消费路径 | **方案 B：专用检索模块 + `hybrid_retrieval` 融合** |
| H5 5 条规则 | **暂缓**（登记为残留，不视为关闭） |

**必须记录的限定**：合规路线下现有批次不重新蒸馏（三命通会 383/383、8043 规则、6103 MCQ 已在盘）。因此 `MAX_RULES_PER_SEGMENT 8→200` 等参数扩大**只约束未来任何新蒸馏运行**，对本次合规化不产生作用；≤8,000 次调用预算是"未来若确需再蒸馏"的护栏，不代表本批次会消耗该额度。

## 1. 目标与非目标

**目标**：把四书经典规则中**经生产准入判定为 PROD** 的子集，构建为产品侧可召回语料；以三层身份检索；**离线**经可开关 RRF 融合、**在线**以经典单源旁路证据（该链路无案例排名源）进入 RAG；接入在线聊天与离线评测真实调用链；召回引用绑定已验收快照、可溯源。

**非目标**（本轮明确不做）：

- 不重蒸馏、不改冻结参数作用于历史数据。
- 不让 hold/fail/待审记录进入生产召回（研究用途另立开关）。
- 不改动现有 KB 的 `person_id`/`entries` schema（方案 B 隔离）。
- 不迁移 phase9a/phase8 冻结输入（另立 M4 迁移决策，且裁定提前到 A2 之前）。
- 不另建简化通道绕过既有受信登记/凭据消费（Q3 登记轨）；不生成 V、不发布、不合并。

## 2. 现状与硬前置

### 2.1 现状（已核查）

- **产品链路零消费**：`api_server.py`、`mcp_server.py`、`case_index.py`、`case_dense_index.py`、`hybrid_retrieval.py`、`rag_prompt_builder.py` 均不读 `classic_texts`。
- 唯一读侧是离线链：`docs/phase9a/retrieval/retriever.py`（`strategy_s5` O(N) 子串扫描）与 `docs/phase8/marriage-capability/classic_texts_search.py`。
- **无任何经典索引**（无 BM25/TF-IDF/向量/ChromaDB 从经典构建）。
- `all_mcq.jsonl` 与 `source_rule_id` **无读侧消费者**。

### 2.2 硬前置（未满足则本设计不启动实施）

- 上游 A 阶段合规化完成：P0-1 freeze 漂移关闭（**须在 C0 迁移裁定之后**）、P0-2 tar 持久化；M2 修订按**逐项数据批准**推进——已批准项各自完成 V（可为 0 项），语义 pass（`smth_241_014`、`smth_258_mcq_0016`）仅是候选资格、不构成批准；API 生成链按 [主计划 A4](file:///g:/project/agent/docs/superpowers/plans/2026-10-05-distillation-completion-master-plan.md) 的历史豁免路线处理（政策豁免、不转 full，内容门不豁免）。
- **生产准入清单建立**：版本绑定的 `admission-manifest`（PROD/QUARANTINE/PENDING 三分类）存在，且未通过项被排除出生产召回（主计划 B0）。
- **受信登记/凭据消费前置**：接入不得另建简化通道绕过既有 Q3 受信登记轨；若发布/写操作需要登记/凭据，须走既有授权链。
- 集成基准裁定：`main` vs `origin/main` 分叉与目标集成线确定。
- 本次实施所需的隔离开发根与测试根经批准。

### 2.3 两个贯穿性约束

1. **身份分层**：`rule_id`（逻辑，业务稳定）、内容身份（旧称 `canonical_key`，**随内容变**）、位置键 `classic:{path}:{line}:{id}`（位置敏感）。引用用内容身份并绑定已验收快照，业务身份用 `rule_id`，位置键仅诊断——不把内容键当稳定业务主键。
2. **目录隔离**：产品读 `knowledge-base/`（连字符），经典在 `knowledge_base/classic_texts/`（下划线），二者当前零重叠；方案 B 不改产品 KB 目录。

## 3. 方案 B 设计

### 3.1 模块划分

| `scripts/build_admission_manifest.py`（新增，B0） | 生成版本绑定的三分类准入清单（PROD/QUARANTINE/PENDING） |
| `scripts/classic_recall_protocol.py`（新增） | 三层身份：逻辑 ID / 内容身份 / 位置诊断；规范化文本域与过滤域 |
| `scripts/classic_recall_index.py`（新增） | **按准入清单**从 `all_rules.json` 加载 PROD 子集构建 BM25；`top_k` fail-closed |
| `scripts/classic_recall_retriever.py`（新增） | `retrieve()` 接口，返回带三层身份与已验收快照绑定的命中 |
| `hybrid_retrieval.py`（修改） | 带权 N 路 RRF；经典源**默认 OFF**、可显式开启；异构身份融合前适配 |
| `rag_prompt_builder.py`（修改，离线链） | **全分支**注入经典证据段（含 `enable_rag=False`/`option_grounded` 早返回） |
| `api_server.py`（修改，在线链） | `POST /api/classic/recall` + **在线 SSE 链真实接线**（方案 α） |
| `mcp_server.py`（修改） | 新增 `classic_recall` tool |
| `tests/test_classic_recall_*.py`（新增） | 准入/协议/索引/检索/融合/入口/提示词/**端到端接线** TDD |

### 3.2 记录身份（三层，不可混用）

- **逻辑 ID `rule_id`**：业务稳定身份（如 `smth_241_014`），不随摘录/字段修改而变。
- **内容身份 `content_identity`**：按生产算法（[distill_lib._canonical_key](file:///g:/project/agent/scripts/distill_lib.py#L1630-L1639)）对 7 字段重算的 SHA；**随内容修改而变**，用作引用与内容寻址主键。
- **位置诊断 `position_key`**：`classic:{相对路径}:{1-based 行号}:{id}`，仅定位/诊断，不作召回主键。
- **命中引用**绑定"已验收快照"：`content_identity` + 固定提交 + 完整记录哈希 + 原文切片；不能用会随内容变的键冒充稳定业务 ID。
- 过滤域：`source_book`、`source_chapter`（首次使其可过滤）。

### 3.3 索引与检索

- **准入过滤（verified-records 接口）**：加载器只接收 `classic_admission.verify(...) → prod_verified(...)` 返回的**完整已验证记录**（含 record + record_sha256 + source_path + snapshot_commit），不重读裸 `all_rules.json`、不以 `by_id` 集合为界；QUARANTINE/PENDING 结构上不可进生产召回。权限须显式覆盖 `classic_prod_recall`，V 仅核验验收身份、不授权；PROD 授权唯一来源是专门的 **`classic_prod_admission` permission 回执**（契约见 [B 计划 Task 0](file:///g:/project/agent/docs/superpowers/plans/2026-10-05-classic-recall-rag-integration.md) / 主计划 B0.2：`role: permission|acceptance` 分离、`approved ⊆ ⋃perm_i`、登记链状态消费）；**三种运行态**：无准入清单 → 受控空召回（`ADMISSION_MISSING`）；合法清单且 PROD 集为空 → 正常运行、召回恒为零结果；清单声明 PROD 但回执缺失/无效或授权状态不可得 → 拒绝经典通道服务。
- 检索文本域：`rule + original_text + subject + condition + category`（与 phase8 `SEARCH_FIELDS` 口径一致）。
- 引擎：BM25 基线 → TF-IDF → 可选向量；先交付 BM25。
- 边界：`top_k` 必须为正整数，`0/-1` fail-closed（v1 曾实测返回 1 命中，已修）。
- 融合（**仅离线链**）：经典源接入 RRF，权重可配置、**默认关闭**；案例源（`person_id`）与经典源（`content_identity`）在融合前各适配为统一融合键。**在线链无案例排名源，不虚构融合**——经典以单源旁路证据块注入（见 3.5）。

### 3.4 服务入口

- REST：`POST /api/classic/recall`，入参 `{query, top_k, books?, chapters?}`；返回命中含三层身份。
- MCP：`classic_recall` tool，签名对齐。
- 动态加载服务端模块时须先注册 `sys.modules`（v1 的 dataclass 动态加载故障已实测、已修）。

### 3.5 真实接线（在线 + 离线）

- **在线**：问题经 [api_server SSE 链](file:///g:/project/agent/api_server.py#L1515-L1524)，在 `PromptEngine.assemble` 产出的模型输入旁注入经典证据（方案 α：旁路 `recall_block_for_online` 单源块，不改 `PromptEngine`、不虚构融合）。
- **离线**：[rag_prompt_builder.build_system_prompt](file:///g:/project/agent/rag_prompt_builder.py) 的**所有分支**注入经典证据段；端到端断言"问题→命中→进入最终模型输入"。

### 3.6 与 phase9a / 冻结输入的关系

- phase9a 继续用其冻结位置键；产品索引走 `content_identity`。两者**不自动同步**。
- 迁移裁定（C0）**提前到 A2 冻结修复之前**：真实消费者按 `commit:path` 读取，只改 SHA 不改变输入；新旧快照并存、显式选择，提交/blob/索引/审计共同绑定。

## 4. 接口草案

```python
# scripts/classic_recall_retriever.py
from dataclasses import dataclass

@dataclass(frozen=True)
class RecallHit:
    rule_id: str               # 逻辑 ID（业务稳定）
    content_identity: str      # 内容身份（引用/内容寻址；随内容变）
    source_book: str
    source_chapter: str
    rule: str
    original_text: str
    subject: str
    condition: str
    score: float
    position_key: str          # 位置诊断，非主键
    snapshot_commit: str       # 已验收快照提交（来源绑定）
    record_sha256: str         # 完整记录 canonical JSON 哈希（来源绑定）
    source_slice: str          # original_text 原文切片引用（来源绑定）

def retrieve(query: str, top_k: int = 10,
             books: list[str] | None = None,
             chapters: list[str] | None = None) -> list[RecallHit]: ...
```

## 5. 验收标准

- **准入**：生产召回结果中不存在任何 QUARANTINE/PENDING（含残留册 15 条）记录；research 开关默认不提供。**运行态三分**：无准入清单 → 受控空召回（`ADMISSION_MISSING`，服务继续）；合法清单且 PROD 集为空 → 正常运行、召回恒为零结果；清单声明 PROD 但回执缺失/无效、授权不成立/登记已撤销或状态不可得 → 拒绝经典通道服务（不吞成空召回）。
- 召回：对冻结查询集，PROD 记录可被 `retrieve()` 命中；`content_identity` 可回读同一记录；`top_k<=0` 被拒绝。
- 融合（仅离线链）：经典源默认 OFF，开启后可加权；案例/经典异构身份不串键；在线链为单源旁路，不做融合断言。
- 引用：每条命中含三层身份 + 固定提交 + 完整记录哈希 + 原文切片，可追到已验收快照。
- **真实接线（双链都必须，不是至少一条）**：**在线 GET SSE 链**（`recall_block_for_online` 单源旁路，删注入即红）与**离线提示词链**（含外层 `suppress_rag=True 且 suppress_apb=True` 的 L545-546 早返回、内层四个早返回、正常 RAG 融合）**各自都要有"命中进入最终模型输入"的端到端断言**，非仅端点/helper 存在；两链验收缺一不可。
- 隔离：不修改 `knowledge-base/` 现有 schema；产品 KB 检索行为无回归。
- 溯源分层：机械召回指标与语义正确性分别报告，不以一类 PASS 替代另一类。
- 与 M4 对照实验衔接：查询集、模型、配置、阈值运行前冻结；指标含召回、引用正确性、答案质量、延迟、内存。

## 6. 授权门

| 门 | 须批准范围 | 本设计不包含 |
| --- | --- | --- |
| R-A 实施 | 精确新增/修改文件清单、隔离开发根、测试根 | 数据迁移、提交、推送 |
| R-B 入口开放 | REST 端点与 MCP tool 的开放范围 | 生产发布、外网暴露 |
| R-C 对照实验 | 隔离目录、索引、模型、缓存、资源范围 | 重冻结、消费者版本切换 |

## 7. 风险

- 分词口径与 BM25 参数影响召回；需在 M4 实验内冻结后调优。
- `content_identity`（即生产 `canonical_key` 算法的召回侧命名）依赖生产算法一致；算法若变更须重算索引并重验。
- 新增入口扩大攻击面；开放范围须受 R-B 约束。
- 若 A 阶段合规化未落地，本设计**不得启动**（硬前置）。

## 8. 更新后的总体执行清单

> 本节编号与内容已对齐 [主计划](file:///g:/project/agent/docs/superpowers/plans/2026-10-05-distillation-completion-master-plan.md)（2026-10-05 修订）；完成定义为"PASS 或已登记残留"。此前含"转 full"的 A 段为修订前版本，已废弃。

### A. 蒸馏合规化（数据侧）

- [ ] A1 未来运行预算护栏：单一共享帐本（≤8,000，禁轮换，超限 fail-closed）；历史 10 个 project ledger（`run_ledger_count=399`，预占累计 7,757）仅审计保留、不合并不回填
- [ ] A1.5 建立"干净工作区门协议"：pre-run manifest + 冻结工作区 + 测后指纹核对，产出 `authoritative_merge_gate=true`
- [ ] A2 关闭 P0-1（在 C0 迁移裁定之后）：3 处 blob SHA 漂移按已裁定基线更新或回退，经 A1.5 门协议重跑，并增 `commit:path == blob_sha` 消费身份验证；旧 `a6d5e0c/b9745b3` receipt 不作关闭依据
- [ ] A3 关闭 P0-2：归档 tar 落独立持久 artifact store 并出回执
- [ ] A4 历史批次核验豁免政策（**不转 full**）：扩展受控豁免项 + 否决测试，四书走 E→R→B1；禁伪造 run_manifest、禁用于未来运行
- [ ] A5 M1 工具链：复用 `rail-amendment-1.1` WIP，补 TDD 矩阵
- [ ] A5.5 MCQ 修订契约设计与批准（Q3 硬前置，`rule_amendment` 不覆盖 MCQ）
- [ ] A6 M2 数据修订（语义 pass 2：`smth_241_014`、`smth_258_mcq_0016`；**语义 pass≠数据批准，逐项单独放行、不强制捆绑**）；hold 11 保持不变；fail 4（H5）隔离
- [ ] A6-R 残留改稿/复审（L-FULL）：hold 11 + fail 4 逐条修复再验收，残留清零方可"全部完成"
- [ ] A7 P04 三书来源链真实重放
- [ ] A8 P03 章节完成验收 + 383 章分层人工抽检政策（运行前冻结）与 `progress.done` 更新
- [ ] A9 数据侧四类验收 + 残留登记册（**15 条**：hold 11 + fail 4，均标"未修复"入册）

### B. 召回接入（本设计）

- [ ] B1 方案 B 设计复审 + R-A 授权；前置=阶段 A 硬前置齐
- [ ] B2 身份分层落实（`rule_id` 逻辑 / `content_identity` 内容引用 / `position_key` 诊断；命中绑定已验收快照）
- [ ] B3 经典索引模块（BM25 → TF-IDF → 向量）
- [ ] B4 融合层接入 `hybrid_retrieval`（离线真案例 RRF，可开关、可加权；在线单源旁路不虚构融合）
- [ ] B5 RAG 提示词经典证据槽
- [ ] B6 REST + MCP 入口
- [ ] B7 MCQ 接入（可选，另议）
- [ ] B8 冻结输入迁移决策（M4，另立）
- [ ] B9 M4 对照实验（召回/引用/答案证据/性能）
- [ ] B10 工程修复 P06/P07/P08（M5）
- [ ] B11 入口开放范围裁定（鉴权/外网边界）

### C. 发布与治理

- [ ] 各层独立差异、独立测试、独立批准，不混装提交
- [ ] main 集成：10 worktree 提交清单 + 1317 万行大对象裁定 + 桌面端范围 + 完整分支差异审核 + 明确合并批准 + 目标提交 CI

## 9. 下一步

1. 复审本设计（确认 §8 已与主计划同构、无"转 full"残留）。
2. A 阶段合规化推进：优先 A1.5 门协议（解 B1 卡点）与 A1 护栏（解 B2 卡点）。
3. 阶段 A 硬前置满足且获 R-A 授权后，按 [B 接入实施计划](file:///g:/project/agent/docs/superpowers/plans/2026-10-05-classic-recall-rag-integration.md) 执行 B3–B10；在此之前不写代码。
