# 四书蒸馏完成并接入项目 — 主计划（工作顺序）

> **For agentic workers:** 本文件是有序主计划（master plan），下游细粒度任务见 [B 接入实施计划](2026-10-05-classic-recall-rag-integration.md) 与后续各阶段实施计划。步骤用 `- [ ]` 跟踪。
>
> **状态：设计已通过（DESIGN APPROVED，2026-10-07 终审 PASS），仍未授权执行。** 该 PASS 不证明任何测试已通过、不构成实施/数据/合并授权；每个阶段与每类写入动作仍须单独授权。授权门记号：`[授权:模型]` `[授权:数据写入]` `[授权:归档外置]` `[授权:代码]` `[授权:合并/发布]` `[裁定:用户]`。

**决策基线（2026-10-05）**：合规路线（不重跑）；参数扩大批准，累计 **≤8,000 次调用** + 单一共享帐本；经典数据角色 = RAG 召回语料；消费路径 = 方案 B；H5 5 条暂缓。

**完成定义（两个层级，不可混用）**——区分"阶段性可发布"与"全部完成"：

- **L-STAGE 阶段性可发布（可接入 RAG）**：六类验收每类为 **PASS 或已登记残留（REGISTERED RESIDUE）**，且**生产准入清单**已按残留把未通过项排除出生产召回。允许在风险显式登记时宣告本线阶段性可发布。
- **L-FULL 全部完成（蒸馏线收口）**：所有已知缺陷记录**实际修复并再验收**，残留清零——不存在 hold/fail 记录。**L-STAGE ≠ L-FULL。**

**关键约束（据 2026-10-05 独立复核）**：
1. **登记残留不等于已修复**。残留项在残留册中始终标注"未修复/未关闭"，不得因登记而改写为 resolved 或从缺陷统计中移除。任何"全部完成"声明必须要求残留清零。
2. **"全部完成"不得由 L-STAGE 推导**。两份独立报告分别呈现；对外发布若声称"全部完成"，须先满足 L-FULL。
3. 残留的**实际修复**走 [A6 之后的改稿/复审批次](#a6-之后改稿复审批次l-full-路径)，不并入 A6 本批（A6 只做当前已 pass 项）。

---

## 阶段总览与依赖

```text
阶段0 治理/基准裁定 ──► 阶段A 蒸馏合规化 ──► 阶段B 召回接入 ──► 阶段C 迁移/对照实验(M4)
                                   │                    │                    │
                                   └──► 阶段D 工程修复(M5，可并行) ──────────┘
                                                        ▼
                                             阶段E 综合验收(M6)与发布
```

关键路径：`0 → C0 → A1.5 → A2 → A2.6 → A2.5 → A5 → A5.5 → A6 → A4 → (A 硬前置齐，含 A2.6 清单) → B → C → E`。
可并行：D（M5）与 A/B 并行；A1/A3/A7/A8 与 A5 并行；阶段0 的只读项可先行。**A2.6（生产记录级清单）→ A2.5（独立核验该清单）**：先生产后核验，B 复用其通过结论，不存在生产者循环。

---

## 阶段 0：治理与基准裁定（前置门）

| # | 动作 | 前置 | 产出/验收 | 门 |
| --- | --- | --- | --- | --- |
| 0.1 | M0 任务1 收口：权威查询远端 main，记录本地 main / origin/main / WIP HEAD 三者关系与分叉，提交候选集成线与迁移方式 | 远端只读授权 | 身份表 + 分叉对账 + 候选集成线 | `[裁定:用户]` |
| 0.2 | M0-C/任务6 四项补核（P04 三书来源链现状、P05 三文件差异+消费入口、P07 flaky 事件、phase9a 新 key 消费链） | 只读 | 四项证据记录（缺项列未完成） | 只读 |
| 0.3 | M0-B 收口：受理 kimi v3 独立语义复审、复核清单/证据包、对 R9+Q3 给出逐条数据子集批准；H5 登记为暂缓残留 | 0.2 部分完成 | M0-B 关闭裁定 | `[裁定:用户]` |
| 0.4 | M0 任务7：授权/处置台账对账 + M0 总复审报告 | 0.1–0.3 | M0 总复审报告 | `[裁定:用户]` |

**阶段门**：M0 关闭后，M1/M2 阻断解除。

---

## 阶段 A：蒸馏合规化（数据侧）

- [ ] **A1 未来运行预算护栏（≤8,000，不回填历史）** `[授权:模型]` `[授权:数据写入]`
  前置：0.4。
  定位：本任务**只约束未来任何新蒸馏运行**，与合规化本批无关（本批不重跑、不消耗该额度，见 [消费路径设计 §0](file:///g:/project/agent/docs/superpowers/specs/2026-10-05-classic-recall-rag-consumption-design.md)）。
  动作：
  1. 为未来运行建立**单一共享累计帐本**，硬上限 8,000 次调用；同一 `experiment_id` 下禁止多帐本/轮换（针对 10 帐本绕 700 上限的旧问题）；超限 fail-closed 拒绝继续调用。
  2. 参数护栏（基线 8/3/3 + 已批扩大值）与上限一起冻结到协议。
  3. **历史帐本处置**：现有 **10 个 project ledger**（`run_ledger_count = 399`；10 个账本预占累计 7,757 次，为原 `approved_project_cap=700` 的约 11 倍）是**非合规证据**，仅作审计保留；**不合并进新帐本、不回填、不用于凑额度**；新帐本从 0 起算。
     取证：[A 阶段只读诊断](file:///g:/project/agent/docs/superpowers/plans/notes/classic-distillation-m0/2026-10-05-01/2026-10-05-A-phase-readonly-diagnostics.md) §A1 引 [api_ledger_audit.json](file:///g:/project/agent/knowledge_base/classic_texts/sanmingtonghui/formal/api_ledger_archive/api_ledger_audit.json)。注意此处是 **1 个 project ledger + 对应 399 个 run ledger**，不是 10 个独立实验；勿读成"10 次运行"。
     与 §0 的"399/10 帐本（7,757）"是同一份账本的两个计数维度，非两组独立账本。
  验收（可执行命令，不靠口头声明）：
  - 帐本唯一：`(Get-ChildItem <未来运行目录> -Filter 'proj_ledger*.json').Count` 必须为 1。
  - 上限可复算：解析该帐本 `reserved + made <= 8000`，断言成立；构造第 8001 次调用的测试必须被拒绝。
  - 历史隔离：断言新帐本不含任何 `sanming-303-completion` 旧 experiment_id 条目。

- [ ] **A1.5 建立"干净工作区门协议"（A2 硬前置）** `[授权:代码]`
  背景（已取证）：现存 [non_e2e_gate_receipt.json](file:///g:/project/agent/docs/phase8/marriage-capability/non_e2e_gate_receipt.json) 的 `tested_commit=a6d5e0c` ≠ 承载 JUnit 的 `b9745b3`、`worktree_frozen=false`、`authoritative_merge_gate=false`、`exit_code=1`；其自身已声明不能作正式合并门证据。**故 A2 不得以该旧 receipt 或任何脏工作区绿作为关闭依据。**
  动作（TDD，复用 receipt 已列的 `next_formal_gate_requirements`）：
  1. 门脚本在测试**前**原子写 pre-run manifest：HEAD OID、`git status --porcelain` 原始字节、tracked-diff SHA、untracked 集合、输入指纹（四书数据 blob 列表）。
  2. 要求从**干净工作区**启动；测试期间冻结工作区（禁止 tracked 改动/新增门证据文件，JUnit 写到获批的独立证据目录而非仓库内）。
  3. 测试**后**重算 HEAD / tracked-diff SHA / 输入指纹并与 pre-run 比对；任一漂移即判门无效。
  4. 只有上述全部一致且 exit 0，才发布 authoritative JUnit + receipt（`authoritative_merge_gate=true`）。
  验收：门脚本对"运行中改 tracked 文件""HEAD 前进""输入指纹漂移"三个突变分别失败；干净运行产出 `authoritative_merge_gate=true`。

- [ ] **A2 关闭 P0-1 冻结漂移** `[裁定:用户]` `[授权:数据写入]`
  前置：**C0 迁移裁定（须先完成，见阶段 C）** + 0.4 + A1.5。
  **顺序约束（2026-10-05 复核）**：真实消费者按 `commit:path` 读取，**只改冻结 SHA 不改变输入**、还可能破坏一致性。因此 A2 不得先于 C0 动冻结；必须在新旧快照并存方案既定后执行，并与提交/blob/索引/审计结果共同绑定。
  动作：对 3 处漂移（`qiongtongbaojian/all_rules.json`、`qiongtongbaojian/quarantine_rules.jsonl`、`sanmingtonghui/all_rules.json`）二选一——按 C0 已裁定的目标基线更新 `classic_texts_freeze.json` 的 blob SHA，或回退对应数据；随后**经 A1.5 门协议**重跑非 E2E 全量门。
  验收（写死判定，不留解释空间）：
  - 漂移归零（逐文件比对冻结 SHA 与 HEAD blob，须输出 0 mismatch）：

    ```powershell
    python -c "import json,subprocess; f=json.load(open('docs/phase8/marriage-capability/classic_texts_freeze.json',encoding='utf-8')); bad=[x['path'] for x in f['files'] if subprocess.run(['git','rev-parse',\"HEAD:\"+x['path']],capture_output=True,text=True).stdout.strip()!=x['blob_sha']]; print('mismatch',len(bad),bad); raise SystemExit(1 if bad else 0)"
    ```

  - 门证据为 authoritative：新 receipt `authoritative_merge_gate=true` 且 `exit_code=0`、pre/post 指纹一致；**旧 `a6d5e0c/b9745b3` receipt 明确不计入**。
  - **消费身份验证（独立前置，解除 A↔B 循环）**：在 B 实施**之前**由一个独立只读脚本完成记录级核验——对冻结/准入清单中每条记录，用 `git cat-file blob <snapshot_commit>:<source_path>`（或 `git show <oid>:<path>`）读出**该提交内文件内容**，按 `id` 定位记录并计算 canonical 记录哈希，断言等于清单 `record_sha256`。注意：`git rev-parse <oid>:<path>` 只给 blob OID、**读不到记录**，不能用于记录级比对。该脚本作为独立任务 **A2.5**（不依赖 B 代码），B Task 9 只复用其结论、不再反向作为 A2 前置，从而消除"A2 等 B、B 等 A"的循环。
  - 确定性失败项（freeze drift test）必须转 PASS；PDF MemoryError 类间歇项须单独复跑确认并在报告分列，不计入确定性门结论。

- [ ] **A2.5 记录级消费身份核验（独立前置，不依赖 B）** `[授权:代码]`
  动作：新增独立只读脚本（建议 `scripts/verify_classic_record_identity.py`），对准入/冻结清单逐条用 `git cat-file blob <snapshot_commit>:<source_path>` 取文件内容，按 `id` 定位记录算 canonical 记录哈希，比对清单 `record_sha256`；同时校验 `source_path` 真实存在、`snapshot_commit` 为 40 位十六进制可解析提交。
  验收：正确清单全过；错误路径/非法 OID/改后记录/缺失记录四类负例各被拒绝并输出具体 ID。此为 B Task 9 复用的前置结论，**不放在 B 阶段**。

- [ ] **A2.6 准入清单准备：工具与记录级清单生产（B0/A2.5 的生产者前置）** `[授权:代码]` `[授权:数据写入]`
  背景（对账发现的生产者循环）：B 实施前要求 B0 清单已存在，但清单生成器/校验器原放在 B Task 0；且现有 freeze 仅文件级 `{path, blob_sha, commit}`，A2.5 的记录级核验没有现成输入。
  动作：
  1. 新增最小生成器 `scripts/build_admission_manifest.py`（本任务交付，先于 B）：遍历**冻结的 CORPUS_PATHS 全部四书路径**，对钉定 `snapshot_commit` 逐路径 `git cat-file blob` 解析记录，产出**记录级清单**（每条 `{rule_id, klass, source_path, record_sha256}`，默认全部 `QUARANTINE`；PROD 提升仅由 permission 回执驱动，生成器不接受手工改 klass）。
  2. **核验核心前置交付（消除"校验器在 B、A2.6 却要先核验"的循环）**：把 `classic_admission.py` 的**核验函数**（`verify_prod_admission` + 其依赖的回执解析/登记链读取/库存投影重算/三要件核对）与其 TDD 在本任务（A2.6）一并交付并通过。B 计划 Task 0 共定义 **14 项** `verify_prod_admission` 测试，其中**以下用例必须在 A2.6 完成前全部通过、不得留作 B 的剩余用例**：
     - **11 项 V/permission 体系**：正例、合法零 PROD、指错 `permitted_by` 来源（删逐条门即假绿）、验收未覆盖、V-only、无 scope、快照来源基准门、调用一致性门、主体不符、revoked、状态缺失；
     - **3 项就绪锚（新零 PROD 路径，强制前置）**：仅就绪锚（无 permission）零 PROD 通过、**非零 PROD 用就绪锚替 V 拒绝（投影哈希与正例一致，唯一拦截点是非零/V 限定门）**、就绪锚投影不符拒绝。
     **B Task 0 只复用该核验核心并补 `verify`（库存校验）与其自身测试，不再新造校验器、也不补这 14 项中的任何一项**，从而打破"A2.6 等 B 的校验器、B 又等 A2.6"的循环。
  3. 产出首份记录级清单数据文件（绑定本快照提交），作为 A2.5 记录级核验与 B0 的直接输入——**B0 的"清单已建立"由本任务满足**。
  4. 生成器与核验器仍为两个组件，分别有独立负例，避免自产自验。
  验收：清单覆盖四书全库存（含空书显式空分类）；核验核心最小 TDD 通过；每条 record_sha256 可被 A2.5 独立复核；负例（路径越界/缺书/重复 ID）在生成器即拒绝。
  **零 PROD 回执路径（必须显式定义，不能默认绕过）**：首份清单默认全 QUARANTINE（合法零 PROD），但 `classic_prod_admission` 回执的 `approval_ref` 必填，不能因为"没有 PROD"就不验证回执。
  - **验收锚身份提前固定（不依赖晚于 A2.6 的 A6/V），且必须排除哈希循环**：零 PROD 回执**不引用未来的 A6 数据批准或生产 V**。其 `derived_from` 的 acceptance 项指向一个**在本步骤即固定身份的"快照就绪锚"**（snapshot-readiness anchor，`anchor_type: "snapshot_readiness"`）。
    - **破循环（关键）**：锚**不得绑定含 `approval_ref` 的完整清单**——否则形成 `清单(approval_ref→回执) → 回执(derived_from→锚) → 锚(→清单哈希)` 的哈希循环（三者互相引用，任一字节变化使全部哈希不可解）。做法是定义一个**独立库存投影** `inventory_projection`：仅由四书 blob 的**内容事实**派生，字段域固定为 `(source_path, rule_id, record_sha256)` 的规范化（canonical JSON：键排序、无空白差异、路径排序），**显式排除 `klass`、`approval_ref`、`permitted_by` 及一切授权/批准引用**。
    - 锚内容 = `{anchor_type:"snapshot_readiness", snapshot_commit, scope:"classic_prod_recall", inventory_projection_sha256}`，其哈希只依赖库存事实，**不依赖清单的授权字段或回执**。
    - 单向绑定（无环）：`锚 → inventory_projection（内容事实）`；`最终清单 → 锚（存锚哈希）→ 回执（清单的 approval_ref 存回执哈希）`。即箭头方向 `内容事实 → 锚 → 清单 → 回执`，回执不再回指清单哈希（它只在核验时按 `snapshot_commit` 现算投影并与锚比对），循环消除。
    - 该锚证明的是"**该快照库存投影结构就绪、且清单未声明任何 PROD（approved 为空）**"，不是规则验收。零 PROD 闭环因此不需要等待 A6 的逐项批准（后者只在将来提升 PROD 时才需要）。
  - 闭环：①**准备**——生成器先产出 `inventory_projection`（内容事实）并算其 canonical 哈希，再产出**快照就绪锚**（绑投影哈希）、零 PROD 清单（`klass` 全 QUARANTINE，`approval_ref` 待回执落定后单向回填）与回执草稿（`approved: []`、`derived_from:[{role:"acceptance", anchor_type:"snapshot_readiness", ref:<锚>}]`、绑定 `snapshot_commit`）；②**批准**——用户裁定"确认库存投影与锚一致、本快照无记录获准生产召回"（`[裁定:用户]`，非数据批准）；③**核验**——A2.6 已交付的 `verify_prod_admission` 对零 PROD 回执：按 `snapshot_commit` 重算 `inventory_projection_sha256` 与锚比对、确认 `approved==[]`，通过后返回**空集**；缺锚/投影不符/锚类型错/`approved` 非空却只给就绪锚，均抛 `AdmissionError`。将来首个 PROD 出现时，改由 A6 产生 permission 来源 **且 V 验收锚覆盖该对象**，重新出非零 PROD 回执（就绪锚不能替代非零 PROD 的 V）。
  即：**"受控空召回"（无清单文件，服务降级）与"合法零 PROD"（有结构合法、已批准的空批准回执）是两种不同运行态**，后者必须走完准备→批准→核验。

- [ ] **A3 关闭 P0-2 归档外置** `[授权:归档外置]`
  前置：0.4。动作：将 tar（`cf9845…d7cf9`，7,127,040 字节）复制到独立持久 artifact store，生成绑定 URI/SHA/大小的外部回执。
  验收：外部存储回执存在且可校验；不再依赖本机 gitignored 文件。

- [ ] **A4 历史批次核验豁免政策（不转 full）** `[裁定:用户]` `[授权:代码]` `[授权:数据写入]`
  背景（已取证）：四书 `provenance.json` 均无 `run_manifest`、`verification_level=partial`；`full` 只在蒸馏当时归档冻结 run manifest 时由 [fill_missing_chapters.py:717-727](file:///g:/project/agent/scripts/fill_missing_chapters.py#L717-L727) 置位，该 manifest 含事前意图不可事后补造。**合规不重跑路线下物理上无法转 full**。用户 2026-10-05 裁定：**政策豁免，不转 full**。
  现有机制与缺口：仓库已有 `E → R → B1` 历史豁免链（[make_historical_exemption.py](file:///g:/project/agent/scripts/make_historical_exemption.py)），但白名单 `EXEMPT_ALLOWLIST=("missing_upstream_response_body",)`（[classic_artifacts.py:1350](file:///g:/project/agent/scripts/classic_artifacts.py#L1350)）**不含** API 生成链核验，不能直接覆盖本情形。
  动作（按顺序）：
  1. `[裁定:用户]` 先批准"豁免 API 生成链 full、以替代证据放行"的**政策文本**：明确豁免项、替代证据（artifact manifest 完整性 + 内容门 G1–G9 + 人工抽检 + 账本审计）、以及哪些检查**不豁免**（内容完整性、质量门、未来生成溯源——沿用 `NON_EXEMPT_ALLOWLIST`）。
  2. `[授权:代码]` 在 TDD 下扩展豁免协议：新增一个受控豁免项（如 `missing_archived_run_manifest_for_historical_batch`），保持"豁免生成链、不豁免内容门"的语义；禁止把豁免用于未来新运行（未来运行仍必须 `full`）。
     **必须含否决测试（fail-closed，防"内容门不豁免"沦为口头承诺）**：
     - 白名单外的豁免项（如直接传 `"quality_gates"`、`"artifact_integrity"` 或任意未知串）调用 `verify_exemption_request` 必须抛错拒绝（沿用 [classic_artifacts.py:1365-1366](file:///g:/project/agent/scripts/classic_artifacts.py#L1365-L1366) 的子集校验）。
     - `exempted_checks` 与 `non_exempt_checks` 交集非空必须拒绝（已有规则，补回归）。
     - 豁免项用于"未来生成"（无历史 `baseline_commit` 绑定 / 标记为新运行）必须拒绝。
     - 内容门任一为红时，即使豁免请求结构合法也不得放行（集成级断言）。
  3. `[授权:数据写入]` 为四书分别走 `E（执行方提交）→ R（批准方回执，执行方不自批）→ B1`，绑定 `baseline_commit` 与 artifact manifest SHA。
  验收：四书豁免 R 回执经独立复核通过；质量报告在"已豁免生成链、内容门全绿"下放行；未来运行的 `full` 要求不被削弱。
  禁止：不得回写/伪造 `run_manifest`；不得直接把 `verification_level` 改成 `full`；不得把该豁免作为未来蒸馏的默认通道。

- [ ] **A5 v9 WIP 审核复用（M1）** `[授权:代码]`
  前置：0.4（M0-A 快照已验证仍一致，可作固定输入）。动作：逐项审核 `rail-amendment-1.1` 3 文件 WIP（`classic_artifacts.py`、`generate_quality_report.py`、`test_revision_rail.py`）；补 TDD 矩阵与历史兼容证据。
  验收：测试矩阵通过、与已提交 1.0 基线差异审查完成；不含数据修改。

- [ ] **A5.5 MCQ 修订契约设计与批准（Q3 硬前置）** `[裁定:用户]` `[授权:代码]`
  背景（已取证）：现有 `rule_amendment` 仅覆盖规则，**不覆盖 MCQ**，禁止冒充 rule 修改或直接改聚合绕轨（见 [field-level-disposition-plan §4](file:///g:/project/agent/docs/superpowers/plans/notes/classic-distillation-m0/2026-09-17-01/2026-09-17-field-level-disposition-plan.md)）。
  动作：另行设计并复审 MCQ 修改契约——目标身份、旧/新完整哈希、允许字段白名单（候选仅 `explanation`）、重放多重集、重复修改拒绝、历史兼容与回归门禁；裁定 `_consistency_verified` 既有语义。
  验收：契约获批并有测试矩阵；未获批前 A6 的 Q3 子项不得实施。

- [ ] **A6 批准子集数据修订（M2，逐条放行，禁止按组打包）** `[授权:数据写入]` `[裁定:用户]`
  前置：A5 + A5.5 + 0.3 的**逐条**批准。
  **审核基线（2026-10-05 更正，取代 v3 报告汇总）**：以 [kimi v3 覆盖补充说明](file:///g:/project/agent/docs/superpowers/plans/notes/classic-distillation-m0/2026-09-17-01/kimi-review-v3-coverage-supplement.md) 为准——条目结论 **pass 2 / hold 11 / fail 4**（v3 报告的"pass 3 / hold 14"已废止）。**`smth_258_017` 由 pass 更正为 hold（E12）**，`smth_241_014` 仍 pass；Q3 中仅 `smth_258_mcq_0016`（组合 B）候选级 pass。
  动作：按**最新固定对象**重建批准矩阵，分流——
  - **本批可直接落地（pass 2）**：`smth_241_014`（规则）、`smth_258_mcq_0016`（题，组合 B）。
  - **语义 pass ≠ 数据批准**：pass 2 仅表示这两项**具备**进入逐条 C/V 的语义资格，**不构成**数据批准，也**不强制两项一起**进入 C/V。每项是否落地、何时落地由用户对**该项**单独的数据批准决定；未获该项批准前保持原状。两项可分别独立放行（一个先、另一个后，或都不放）。
  - **hold 11**：`smth_257_005`、`smth_257_006`、`smth_257_015`、`smth_258_013`、**`smth_258_017`**、`smth_259_018`、`smth_283_011`、`smth_302_006`、`smth_302_mcq_0006`、`smth_257_004`、`smth_381_004`——保持原状，不默认通过，改稿/补证后另审。
  - **fail 4（H5 隔离维持）**：`smth_160_mcq_0005`、`smth_160_005`、`smth_296_014`、`smth_367_035`——当前对象已确认不符合，进入残留并暂缓。
  **组合边界（E11/E12 硬约束）**：
  - **组合 A（旧规则＋旧题）= fail**（旧题字母矛盾）；**组合 B（旧规则＋候选题）= 候选级 pass**；**组合 C（候选规则＋候选题）= 未审核**。
  - **禁止把规则修改与题修改强制捆绑提交**：`smth_258_017` 规则已转 hold，若与 `smth_258_mcq_0016` 一起落地即变成组合 C——须**保留组合 B 的旧规则**，题的候选按组合 B 单独审核放行；规则候选（若日后改稿）另审、独立绑定。
  - 任何"改规则＋改题"的联合变更必须先按契约 §7 重新绑定并生成独立审核记录，不得挪用组合 B 结论。
  可落地项走 `T→R→C→真实候选验证→逐条批准→V→默认复验`。
  **机械判定（按逐项批准集，不预设数量）**：本批进入 C/V 的目标集合 = **用户对各项单独数据批准的 ID 集合 `APPROVED_THIS_BATCH`**（可能是空集、单元素、或两元素中的若干个；不强制等于两个）。以该集合对候选 manifest 做集合相等断言：集合外 ID 一律不得出现；`{smth_241_014, smth_258_mcq_0016}` 之外的 hold/fail 记录字节、`canonical_key`、MCQ 外键在本批前后逐字节不变。语义 pass 仅决定"有资格进入候选"，是否在集合内只看逐项批准。
  验收：候选 CLI 达 `PENDING_ACCEPTANCE`/exit 4 → 逐条验收 → V 后修订层 ACCEPTED、无退化；未批准/未决项保持原状，不把"hold 若干"报告成整组完成。

<a id="a6-之后改稿复审批次l-full-路径"></a>

- [ ] **A6-R 残留改稿与复审批次（L-FULL 路径）** `[裁定:用户]` `[授权:代码]` `[授权:数据写入]`
  前置：A6 完成；残留册建立（A9）。动作：对 hold 11 + fail 4 逐条产出改稿或补证（`smth_257_004` 句读裁定、`smth_383_004` 校释依据、`smth_160_005` 例外字段扩展方案、`smth_367_035` 身旺条件方案、`smth_296_014` 校勘等），对每条重新走独立审核与组合绑定，通过后从残留册移除。
  验收：残留册条目归零方可声明 **L-FULL 全部完成**；本批次与 A6 分开报告，不合并计数。

- [ ] **A7 三书来源链（P04）** `[授权:模型]` `[授权:归档外置]`
  前置：0.4。动作：滴天髓/子平真诠/穷通宝鉴逐书建可重放来源链（原始材料→提取→章节→记录身份映射 + 固定哈希），执行真实来源重放。
  验收：来源链可重复验证，失败项可定位；无法验证部分保持 FAIL/BLOCKED。

- [ ] **A8 章节完成验收（P03/G7）** `[授权:数据写入]` `[裁定:用户]`
  前置：0.4。动作：先冻结"章节完成"标准**与人工抽检政策**，再建章节台账（身份链/raw 绑定/规则候选/MCQ 候选/缺口/人工审核/进度），逐章验收后再更新 `progress.done`。
  抽检政策（`[裁定:用户]`，运行前冻结，不事后调）：383 章采用分层抽样——每类（赋诀稠密章 / 常理论断章 / 已修订章）设最低样本数与随机种子；已修订章（R9 涉及）100% 人工核；抽样曲线、合格阈值、不合格扩样规则写入政策文本。
  验收：新增 done 每章有完成证据；G7 可从清单与 progress 复算；抽检按冻结政策执行并留抽样记录（种子、章号、结论）。

- [ ] **A9 数据侧六类验收 + 残留登记册（M6 前置）**
  前置：A2/A4/A6/A7/A8。动作：汇总修订溯源、内容质量、章节完成、来源验证四类结果；建立**残留登记册** `residue-registry`，逐条记录未关闭项。
  残留登记册最小字段：`id / 层级（修订溯源·内容·章节·来源·检索·CI）/ 现状（hold/fail/暂缓/未决）/ 未修复（强制标"未修复"）/ 证据指针 / 责任人 / 解除条件 / 引入批次`。
  **首批必须含 A6 剩余的 15 条**（hold 11：`smth_257_005`、`smth_257_006`、`smth_257_015`、`smth_258_013`、`smth_258_017`、`smth_259_018`、`smth_283_011`、`smth_302_006`、`smth_302_mcq_0006`、`smth_257_004`、`smth_381_004`；fail 4：`smth_160_mcq_0005`、`smth_160_005`、`smth_296_014`、`smth_367_035`），不得漏计。
  验收（**仅 L-STAGE**）：四类结果为 PASS 或 REGISTERED RESIDUE，且每条残留字段齐备、均标"未修复"；此验收**不构成** L-FULL。

**阶段 A 硬前置判定（进入阶段 B 的条件）**：四书 P0-1/P0-2 关闭、A4 历史豁免 R 回执经独立复核通过（生成链按政策豁免、内容门全绿）、A6 中**所有已逐项批准项**各自完成 V（批准几项完成几项，可为 0）、**生产准入清单**（见 §B0）已建立且未通过项被排除出生产召回；未来新运行仍要求 `verification_level=full`，本豁免不削弱该要求。

---

## 阶段 B：召回接入（应用侧）

> 细粒度 RED→GREEN 任务见重写后的 [B 接入实施计划](2026-10-05-classic-recall-rag-integration.md)。阶段 B 现分三个前置子块：**B0 生产准入**、**B* 召回内核（合成数据开发）**、**BW 真实产品接线**。

### B0 生产数据准入清单（决定"哪些记录可进生产召回"）

<a id="b0"></a>

- [ ] **B0.1 三分类准入清单** `[裁定:用户]`：建立版本绑定的**生产准入清单** `admission-manifest`，把四书规则分成三类：
  - **可消费（PROD）**：来源/章节/内容门通过且未列入残留册的规则。
  - **隔离（QUARANTINE）**：hold/fail/暂缓记录（A9 残留册的 15 条及其所属条目）。
  - **待审核（PENDING）**：尚无验收结论的记录。
  **默认策略**：只有 PROD 进入生产索引；QUARANTINE/PENDING 默认**不进生产召回**（研究用途若要包含，必须走独立 `research` 开关并单独标注来源）。
- [ ] **B0.2 版本与内容绑定（fail-closed）**：清单每条绑定 `snapshot_commit + source_path + record_sha256`（完整记录 canonical JSON 哈希），**不只绑 ID**；**无清单 → 受控空召回**；**清单存在但字段缺失 / 快照 OID 缺失或不匹配 / 同 ID 内容哈希漂移 / 同身份重复 → 拒绝经典通道服务**——禁止 None/缺省回退为全量（已探针复现 v2 的 fail-open）。库存路径独立冻结（`CORPUS_PATHS`），整书漏列与同路径重复 ID 均拒绝。
  **PROD 授权来源（草案三要件分列）**：仅接受专门的 `classic_prod_admission` 回执——权限**唯一来源**是显式授予 `classic_prod_recall` scope 的 A6 批准来源（`approved ⊆ ⋃perm_i`，追加对象一律拒）；**V 验收锚仅作身份匹配、不授权**（仅 V 验收无生产批准 = 拒绝）；`verify_prod_admission` 另核快照一致性并消费登记链当前 active/paused/revoked 状态（不可得则无有效权限）。豁免回执（`verify_approval_receipt`）不承载 PROD 授权，普通字段级数据批准也不自动产生生产消费权。**运行时行为分列（三种运行态）**：无准入清单 → 受控空召回（空索引 + `ADMISSION_MISSING` 状态，服务继续）；合法清单且 PROD 集为空 → 正常运行、召回恒为零结果（非故障态）；清单声明 PROD 但回执缺失/无效、授权不成立/已撤销或状态不可得 → 拒绝经典通道服务（不吞成空召回）。
- [ ] **B0.3 机械判定**：对四书全量做分类计数（PROD+QUARANTINE+PENDING = 总数）；构造"缺清单/哈希漂移/同 ID 换未审内容/重复身份"四个负例必须被拒绝；research 通道默认不提供。
  验收：未通过项**结构上**无法进入生产召回（同 ID 改成未审内容也不能继承 PROD，因 record_sha256 已变）。

### B* 召回内核（用合成数据开发，不提前消费真实未准数据）

- [ ] **B1 设计复审 + R-A 授权** `[裁定:用户]` `[授权:代码]`：前置=阶段 A 硬前置齐；批准文件清单、隔离开发根、以及**与既有受信登记/凭据消费的关系**（不得另建简化通道绕过 Q3 登记轨）。
- [ ] **B2 身份分层裁定**：区分**逻辑 ID**（`rule_id`，稳定）、**内容身份**（`content_identity`，随内容变）、**位置诊断**（`position_key`，仅诊断）。命中引用绑定"已验收快照"。
- [ ] **B3 协议模块**：`scripts/classic_recall_protocol.py`（**修复**：动态加载需 `sys.modules` 注册，见 B 计划 Task 1）。
- [ ] **B4 BM25 索引 + 准入过滤**：`scripts/classic_recall_index.py`（**修复**：`top_k<=0` 边界；只装载经 `classic_admission.verify` 校验的 PROD 完整记录，不读裸文件）。
- [ ] **B5 检索器**：`scripts/classic_recall_retriever.py`（**修复**：避免 dataclass 动态加载陷阱或用注册方案）。
- [ ] **B6 带权 N 路 RRF + 真实开关（离线）**：`hybrid_retrieval.py` 新增函数；经典源默认**关闭**的可配置开关（默认 off，可显式开启/加权）；解决案例与规则的异构身份（各自 id_key 适配）。**在线不经 RRF**（单源旁路，见 BW1/BW3）。
- [ ] **B7 REST 入口**：`POST /api/classic/recall` `[授权:代码]`。
- [ ] **B8 MCP 入口**：`classic_recall` tool。
- [ ] **B9 聚焦回归**：特性全测 + `ruff` + `affected_tests.py --run`。

### BW 真实产品接线（补齐"问题→检索→融合→模型输入"）

- [ ] **BW1 在线聊天接线（方案 α）** `[授权:代码]`：在 [api_server SSE 链](file:///g:/project/agent/api_server.py#L1515-L1524) 的 `kb_gejue` 注入旁接入；**用 TestClient 驱动聊天流、替换模型函数捕获最终输入**做端到端断言——开启时标记文本必须进入模型输入、且**删除注入行测试即变红**；关闭时不调用召回、不注入。采用方案 α（旁路），不改 `PromptEngine.assemble`。
- [ ] **BW2 离线评测接线（改真实调用方）**：除 `rag_prompt_builder` 全分支注入外，**必须改 [run_benchmark._resolve_system_prompt_inner](file:///g:/project/agent/benchmark/runners/run_benchmark.py#L557-L595)**，把受开关控制的 `classic_evidence` 传进 `build_system_prompt`；仅加参数不改调用方不产生消费。
- [ ] **BW3 开关即行为（按链路分列）**：`classic_enabled` 单一配置来源（默认 false），关闭=在线/离线均零召回调用且零注入；开启=**离线**命中实际经过 RRF 融合（真实 `CaseIndex` 案例榜单＋经典），**在线**为经典单源旁路证据块（该链路无案例排名源，不虚构融合）；REST/MCP 关闭时返回禁用且不加载检索器。与 `suppress_rag` 正交（2×2）。
  验收：在线与离线都有"删接线即红"的端到端用例，非仅 helper/端点存在。

### B11 入口开放范围

- [ ] **B11 开放范围裁定** `[裁定:用户]`：REST/MCP 鉴权边界（`BAZI_API_KEY`）、是否外网、是否经 Q3 受信登记前置；research 通道默认不提供。

**阶段门**：召回可复算、引用可溯源（绑定已验收快照）、未准数据不进生产召回、真实产品链路有端到端证据、产品 KB 无回归。

---

## 阶段 C：发布验收与迁移（迁移裁定已提前）

> **顺序修正（据 2026-10-05 复核）**：真实消费者读取的是 `commit:path`，只改冻结 SHA **不改变输入**，反而可能破坏一致性。故"迁移裁定"提前到 **A2 之前**，且冻结修复与新/旧快照绑定必须一起做。

- [ ] **C0 迁移裁定提前** `[裁定:用户]` **（须在 A2 冻结修复之前完成）**：先裁定 `classic_texts_freeze.json` 的目标基线与新旧快照并存方式；A2 的"更新冻结/回退数据"必须在已裁定基线上执行，并与**提交、blob、索引及审计结果共同绑定**。
- [ ] **C1 新旧快照并存**：旧快照与其结果**保留**；新快照独立标识；两者可分别复算，消费者显式选择。
- [ ] **C2 对照实验** `[授权:模型]`：合成/隔离范围内，对相同查询集、模型、配置、评价方法比较对照/实验组；查询集与阈值运行前冻结。
  验收：召回、**引用正确性**、答案质量、**延迟、内存**分别报告（沿用来源正确性口径）。
- [ ] **C3 版本发布与回退（须有实施任务，非仅条目）** `[裁定:用户]`：按 [B 计划 Task 9](file:///g:/project/agent/docs/superpowers/plans/2026-10-05-classic-recall-rag-integration.md) 落地索引按 `snapshot_commit` 版本化、`switch_classic_snapshot` 切换/回退脚本与回退演练；目标提交 CI、鉴权、切换/回退验证通过后才决定上线范围。回退必须可在不重新蒸馏的前提下一键切回上一版索引+清单。
- [ ] **C4 D-R 决策** `[裁定:用户]`：给出"保持/迁移/暂缓"明确决策及证据。

---

## 阶段 D：工程修复（M5，可与 A/B 并行）

- [ ] **D1 closure 上下文（P06）** `[授权:代码]`：优先核验并复用 `--no-legacy` 显式输入模式，补缺口；覆盖功能分支/合并/main/缺比较对象/真实源变更场景。
- [ ] **D2 flaky 根因（P07）** `[授权:代码]`：按 run/attempt/job/SHA/平台留证，先稳定复现再区分原因；无证据不预设结论。
- [ ] **D3 Windows 真实进程（P08）** `[授权:代码]`：独立真实 Windows 进程树测试，与假件测试分列。

---

## 阶段 E：综合验收与发布（M6 + 发布）

- [ ] **E1 六类验收汇总（M6，按带残留收口口径）** `[裁定:用户]`：绑定明确提交的分层报告；每类为 PASS 或 REGISTERED RESIDUE，残留册字段齐备；附未决项与发布决策。
- [ ] **E2 main 集成** `[授权:合并/发布]`：完整分支差异审核 + 集成方案 + 明确合并批准。
  输入要求（已取证现状）：
  - **分支/worktree 显式枚举**：当前 10 个 worktree——`agent`(main)、`agent-acceptance`(acceptance/task1)、`agent-clean`(integration/classic-texts-clean)、`agent-gr1`(codex/q3-trust-registration)、`agent-phase8`(task/phase8-marriage-capability)、`agent-phase9a-gold`(task/phase9a-gold)、`agent-sanming-main`(task/rail-amendment-1.1) 及 3 个 pytest 临时。E2 必须列出各功能分支将纳入/遗漏的提交，不能只比单一分支。
  - **历史大对象**：provenance 提交曾含约 1317 万行（见 [NON_COMPLIANT_CANDIDATE](file:///g:/project/agent/knowledge_base/classic_texts/NON_COMPLIANT_CANDIDATE.md)）；E2 前裁定是否处理仓库膨胀。
  - **桌面端**：明确 `desktop_app.py` 是否随 REST/MCP 同步接入经典召回；若纳入，补对应 UI 入口与验证，否则在发布范围显式排除。
- [ ] **E3 目标提交 CI 全绿** `[授权:合并/发布]`：目标提交上跑全量 `test`（含 lint/mypy）。
- [ ] **E4 发布决策与执行** `[授权:合并/发布]`：按范围发布；检索迁移不作为规则修订的隐含副作用。

## 跨计划编号映射

- 本计划阶段 B 的对应关系：B0→[B 计划](file:///g:/project/agent/docs/superpowers/plans/2026-10-05-classic-recall-rag-integration.md) Task 0（准入）、B3→Task 1（协议）、B4→Task 2（索引）、B5→Task 3（检索器）、B6→Task 4（融合/开关）、**B7+B8→Task 5（REST+MCP 入口）**、BW2 离线→Task 6/7（提示词+调用方）、BW1 在线→Task 8（GET 端到端）、C3 回退→Task 9（版本/回退/消费身份）、B9→Task 10（回归）；B1/B2/B11 为主计划独有（授权、身份裁定、开放范围）。
- 阶段 A 的 A5/A6/A7/A8/A9 对应上游 M1/M2/M3 与设计六类验收；A4 为 2026-10-05 新增的历史豁免路线（原设计未列）。

---

## 贯穿性约束

- 每类工作线独立差异、独立测试、独立批准；**不把数据、进度、工具常量、来源政策、检索迁移混入一个提交**。
- 失败先诊断，不自动改冻结点、重写历史、重生成工件或合并；延期不等于关闭。
- 每次提交/推送须用户当次明示授权；不使用破坏性 Git 命令。
- 证据分层：机械复算 / 静态追踪 / 语义审核 / 真实执行 不得互相替代。

## 立即可做（无需额外授权）

- [ ] 阶段 0.2 四项补核的只读部分（P04 脚本定位、P05 三文件差异、phase9a 消费链追踪）。
- [ ] A1.5 门脚本的**只读设计**（精确字段、命令、失败矩阵），不写入仓库脚本。
- [ ] A4 政策文本草案（豁免项/不豁免项/替代证据/失效条件），供你裁定，不落豁免记录。
- [ ] A5 的 WIP 3 文件差异逐项审核准备（基于已验证一致的保全快照）。
