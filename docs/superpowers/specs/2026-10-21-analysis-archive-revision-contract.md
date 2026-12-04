# 结构化分析档案与修订契约（Phase 4/6/7 的设计基线）

- 日期：2026-10-21（Asia/Shanghai）
- 状态：DRAFT v1，作为后续代码改造的前置契约；未冻结前不得据此批量改代码
- 上游：产品稳定性十二阶段路径；范围冻结见 `2026-10-21-mvp-scope-and-acceptance.md`
- 设计铁律：**先校验，再发布；证据不足时固定保留"不确定／存在分歧"；绝不把第一次生成的答案永久缓存来换稳定。**

---

## 0. 本目标（2026-10-22 软件交付 Goal）强制收口四项

本节优先级高于下文其余条款；下文与本节冲突处按本节执行。

1. **旧报告不得因迁移即 published**：`analyses`/`reports` 表中历史内容迁移后一律标 `legacy_unvalidated`（保留原文与来源映射），只有重新经过 §5.3 校验通过才可发布新档案。历史可读 ≠ 历史结论已获证明。
2. **failed/rejected 不得直接转 validated**：重试必须创建新的候选与新的生成事件，保留失败证据；状态图中不存在 failed→validated 的边。
3. **基础命盘身份不得包含系统当天**：现行 `compute_chart` 含 `date.today()` 生成的流年字段（如 liu_nian），基础盘身份（chart_content_hash / 静态分析条件）只能覆盖出生资料与规则决定的静态内容；显式分析年份决定时段结果，导出时间属展示元数据，二者都不得混入静态身份。
4. **新增事实不得形成身份盲区**：base/period 分析分别绑定其适用事实集合（`fact_set_hash`，含每条事实的内容版本）；聊天摘要只进入解释上下文（属 identity 的"记忆"因子），不得凭普通追问重写核心判断。

## 1. 为什么需要这份契约（现状差距，全部有代码证据）

| # | 现状 | 证据 | 后果 |
|---|---|---|---|
| G1 | 聊天入口每次必重新请求模型，无任何复用判断 | api_server.py:1527 `_stream_claude(...)` 无条件调用 | 同一问题每次新结论 → 漂移的直接来源 |
| G2 | `input_hash` 只含 chart_id/message/report_tab/prompt_version/reasoning_mode/memory_mode | api_server.py:1572-1581 | 命盘内容、知识库版本、检索证据、模型名、对话摘要内容变化都不会产生新身份 → 该复用的不复用、不该复用的乱复用 |
| G3 | `analyses` 表无状态、无版本、无修订链 | data_store.py:97-110 | 无法区分正式/候选/已废止；改口无痕 |
| G4 | 报告缓存 `reports(chart_id, tab_id)` 与分析历史 `analyses` 是两套数据源 | data_store.py:65-72 vs 97-110；写入口 api_server.py:570-573 | 聊天、报告页、PDF 可各说一套 |
| G5 | `charts.chart_data` 为单份 JSON blob，无计算版本、无历法后端声明 | data_store.py:47-54；全仓无 CALC_VERSION 常量 | 排盘代码或历法库升级后，旧盘是否还有效无法判定 |
| G6 | 农历转换依赖 iztro_py，缺失时**静默回退**内置表 | lunar_calendar.py:92-105 | 同资料在不同机器排出不同命盘，且无任何提示 |
| G7 | 检索失败静默吞掉：相似案例异常→`[]`，歌诀检索异常→空 | prompt_engine.py:89-90；api_server.py:1494-1495 | "没检索到证据"与"检索失败"无法区分，证据快照无从谈起 |
| G8 | 命主/盘关系：改出生资料即换 chart_id（内容寻址 md5），旧盘与新盘无谱系 | api_server.py:274-276 | "同一个人修正了出生时辰"在数据里变成两个无关的人 |
| G9 | 降级产物（API 失败 fallback）与正式分析同库同表，无状态区分 | api_server.py:1634 `_generate_fallback`；1556-1568 照常 save_analysis | 断网时的兜底文本可被当作正式报告导出 |

## 2. 实体模型（档案分层）

```
person（命主）
 └── chart_version（命盘版本）        ← 出生资料或排盘口径变化 → 新版本
      ├── base_analysis（基础分析）   ← 每 chart_version 至多一个 published
      │    └── analysis_revision（修订链）
      ├── period_analysis（时段分析） ← 按 (主题, 年份区间) 键控，可有多个
      │    └── analysis_revision（修订链）
      └── consultation_fact（咨询事实）← 用户在对话中新增的真实信息
```

| 实体 | 内容 | 身份键 | 变化规则 |
|---|---|---|---|
| person | 姓名、性别、标签、备注 | person_id（随机） | 资料编辑不产生新版本（出生资料除外——那属于 chart 输入） |
| chart_version | 规范化出生输入 + 排盘参数 + 完整命盘 JSON + 计算版本 + 历法后端 | chart_content_hash（见 §3.1） | 出生资料/排盘口径任何变化 → 新 chart_version，谱系列 `derived_from` 指旧版 |
| base_analysis | 旺衰、格局、用神等核心结构化判断 + 证据 + 争议 + 状态 | (chart_version_id, base_rule_set_version) | 规则/知识版本变 → 新分析版本；同人同盘同规则 → 复用 |
| period_analysis | 指定年份区间/主题的结论（流年、事业段、婚恋段） | (chart_version_id, topic, period_key, condition_key) | 切年份只影响对应 period；不影响 base |
| consultation_fact | 用户陈述的真实事件/信息（含录入时间、来源） | fact_id | 只增不改；纠错 = 新 fact + 作废旧 fact |
| analysis_revision | 一次修订：新版本指针 + 原因 + 差异摘要 + 影响范围 + 旧版本指针 | revision_id | 任何已发布结论的变更必须经由 revision 产生 |

**分离理由**（对应路径 Phase 4）：改问题措辞只可能命中 period_analysis 的复用或新增，永远触不到 chart_version；修正出生时间只新建 chart_version 与其谱系，旧版分析仍可追溯；新增咨询事实只新增 fact 和（可能的）修订候选，不篡改历史。

## 3. 身份与哈希（消灭 G2/G5/G6/G8）

### 3.1 chart_content_hash（命盘内容身份）

```
sha256( canonical_json({
    birth: {year,month,day,hour,minute,gender,location_normalized,lunar_input?},
    calc:  {use_solar_time, true_solar_method, timezone_offset, zi_hour_rule,
            calc_version, lunar_backend, lunar_backend_version},
    chart: <完整命盘 JSON>
}) )
```

- `location_normalized`：地点规范化（城市→标准名+经度），消灭"Beijing"/"北京"双身份（G8 的一半）。
- `zi_hour_rule`：子时换日规则（晚子时算次日/当日），首版固定一种并显式记录。
- `calc_version`：新增常量，排盘口径变更即递增（G5）。
- `lunar_backend/version`：iztro_py 或 builtin 及版本（G6）；首版冻结策略见 MVP 文档 §7 待裁定-1。

### 3.2 analysis_condition_key（分析条件身份，复用的唯一判据）

```
sha256( canonical_json({
    chart_content_hash,            # 含全部命盘内容与排盘口径（不含 date.today() 生成的流年）
    topic, period_key,             # 分析主题与时段
    question_normalized,           # 见 §3.3
    fact_set_hash,                 # 本档案适用的事实集合内容哈希（§0-4）
    prompt_version, reasoning_protocol, reasoning_mode,
    model: {provider, model},      # 模型身份进键：换模型 = 新条件
    knowledge: {kb_version, retrieval_config_version,
                evidence_snapshot_hash},   # 见 §3.4
    memory: {conversation_summary_hash}    # 摘要内容哈希，不是 id
}) )
```

与现状 input_hash 的差异：补齐命盘完整内容、知识/检索版本与证据快照、模型身份、摘要内容、适用事实集合（G2 全量修复）。

### 3.3 question_normalized 与"同义不同问法"

- 精确复用只看规范化后完全相同的问题（去空白/标点/大小写）。
- 同义不同问法**不复用**正式结论，而是走"锚定解释"：新问答可以新生成，但系统提示中强制注入同 chart_version 已发布的核心判断，且输出校验（§5.3）拒绝与之矛盾的候选。这样红线 2（改问法不翻转）由校验保证，而不是靠扩大缓存键。

### 3.4 evidence_snapshot（证据快照）

每次正式分析持久化：检索查询、命中的条目 ID 列表、排序、各条目内容哈希、知识库版本、检索配置版本。
- 检索失败必须显式记录 `retrieval_status: failed|empty|ok`（消灭 G7 的静默）。
- 证据不足/冲突 → 结论字段取值 `uncertain`，附双方证据；该状态本身是稳定结论，允许被复用（红线 6）。

## 4. 状态生命周期（消灭 G3/G9）

```
candidate ──校验通过──▶ validated ──发布──▶ published ──被修订──▶ superseded
    │                       
    └──校验失败──▶ rejected（重试=新 candidate + 新生成事件，不复活旧行）

failed（生成中断/降级产物）── 只能通过重试生成新候选 ──▶ candidate（新记录）
legacy_unvalidated（迁移而来的历史内容）── 只有重新校验通过 ──▶ 新 published 档案
```

| 状态 | 含义 | 可见性 |
|---|---|---|
| candidate | 模型/规则刚产出，未校验 | 流式过程可见，但标注"生成中，未校验" |
| validated | 通过一致性校验（§5.3），待发布 | 内部 |
| published | 该 condition_key 的唯一正式结论 | 全入口唯一可读 |
| superseded | 被修订取代，内容冻结保留 | 历史可查，标注取代者 |
| rejected | 校验失败（与证据/既有结论矛盾） | 历史可查（质量分析用） |
| failed | 生成中断、降级 fallback | 可见但永不冒充正式分析（G9） |
| legacy_unvalidated | 旧 `analyses`/`reports` 迁移内容，未按本契约校验 | 历史入口可读，明确标注"未校验"，禁止作为正式分析被追问/导出 |
| retired | 生成器/后端整体退役（如 D1 内置后端） | 只作历史证据，不参与任何发布路径 |

**事件表**：每次状态迁移写 `archive_event(id, archive_id, from_status, to_status, actor, reason, payload_hash, created_at)`，与档案行分离——内容不可变，生命周期靠事件回溯。发布事件的 `payload_hash` 必须等于该版本 `structured_json` 的规范化哈希。

不变量：**每个 (chart_version_id, condition_key) 至多一个 published**。并发请求由数据库唯一约束 + 单例生成事务保证（红线 3）；后到请求等待先前者完成后直接读其结果。

## 5. 生成、校验与修订流程

### 5.1 同条件请求（聊天/报告/PDF 共用）

1. 计算 condition_key。
2. 查档案：存在 published → 直接返回（模型调用数 = 0）。
3. 不存在 → 生成候选（流式输出给用户，标"未校验"）→ §5.3 校验 → 通过则 validated→published 入库；失败则 rejected，用户看到"该结论未通过校验"及原因，**不落 published**。
4. 生成中断/降级 → failed 入库（可追溯），UI 标注。

### 5.2 修订触发

- 新增 consultation_fact、修正出生资料（新 chart_version 的映射修订）、规则/知识库升级后的主动重估——均先产**修订候选**，走与新生成相同的校验。
- 修订发布时写 analysis_revision：原因（谁触发、什么事实/版本变化）、结构化差异（哪些判断字段变、从何值到何值）、影响范围（受波及的 topic/period 清单）、旧版本指针。
- 旧版本置 superseded，**字节不再变**；历史入口永远能打开当时内容。

### 5.3 候选校验（Phase 7 核心，首版最小集）

1. **证据一致**：候选引用的命盘事实必须存在于该 chart_version；引用经典必须命中 evidence_snapshot 中的条目（防编造出处）。
2. **内部一致**：候选不得与同 chart_version 已 published 的核心判断矛盾（旺衰、格局、用神方向）。矛盾 → rejected 或转 uncertain，绝不覆盖。
3. **完整性**：必填结构（核心判断/证据链/反证据/分项/建议）齐全；缺 → rejected。
4. **降级诚实**：fallback 产物只能 failed，不得进入校验流程（G9）。
5. 校验器本身确定性（规则代码），**不用模型给模型打分当统计概率**。

## 6. 与现有 schema 的映射（改造方向，非本次实施清单）

| 现有 | 去向 |
|---|---|
| charts(chart_data blob) | 拆出 chart_versions 表：规范化输入、排盘参数、calc_version、lunar_backend、content_hash、derived_from、chart JSON；旧 charts 迁移为首个版本 |
| analyses | 增加 status、condition_key、chart_version_id、period_key、validated_at、published_at、evidence_snapshot_ref；analysis_type='chat' 的追问记录保留但不再作为正式结论载体 |
| model_outputs | 保留为"生成记录"（候选的原始证据），通过 analysis_id 挂到具体版本；input_hash 升级为 condition_key（§3.2） |
| reports(chart_id, tab_id) | **废弃为缓存语义**：报告页/PDF 改为实时渲染 published 版本内容；如需导出快照，存导出记录（指向版本号）而非另一份正文（消灭 G4 双源） |
| consultation_fact | 新表；life_events 与之合并或映射（life_events 已有 chart_id/event_year/domain/title，可迁移） |
| conversation_summaries | 保留；其内容哈希进入 condition_key |

迁移原则：旧数据迁移为 published 初代版本并标注 `migrated: true`；迁移脚本幂等，可重复执行；不删旧表，先双读后切换（具体计划属 Phase 4 实施文档）。

## 7. 入口约束（Phase 8 的契约前哨）

- 聊天、报告页、PDF **只读 published**；流式生成中内容标"未校验"。
- 任何入口不得提供"编辑出生资料后原地保存"——只有"保存为新版本"。
- UI 固定展示：当前版本号、依据、争议/不确定、修订历史入口。
- PDF 页脚：chart_content_hash 短码 + 分析版本号 + 生成时间（导出时间不影响正文一致性判定，见 MVP F7）。

## 8. 可验证性（本契约的验收测试清单 → Phase 6/9 实施）

| 测试 | 断言 |
|---|---|
| T1 同条件复用 | mock 模型；同 condition_key 二次请求模型调用=0，返回逐字节相同的 published |
| T2 跨重启 | 重启进程后 T1 仍成立 |
| T3 并发 | N 并发同条件请求 → 恰好一次生成，全部拿到同一版本 |
| T4 改问法 | 同义问题集 → 核心判断字段与已发布版一致（校验拒绝矛盾候选） |
| T5 修订 | 新增 fact → 修订候选 → 发布后旧版 superseded 且字节不变、revision 记录原因/差异/范围 |
| T6 出生资料修正 | 新 chart_version，旧版及其分析可原样打开 |
| T7 降级诚实 | mock 模型异常 → 产物 failed，导出/报告入口拒绝将其当正式分析 |
| T8 检索失败 | mock 检索异常 → evidence_snapshot 记 failed，结论转 uncertain 而非静默无证据 |
| T9 缓存旁路 | 评测模式关闭复用 → 同条件重复生成 N 次，输出候选波动报告（质量指标，不作通过/失败） |
| T10 换模型/知识库 | condition_key 变化 → 新版本独立评测；旧报告仍可查 |

## 9. 明确不解决的事（防止范围膨胀）

- 不定义命理规则本身的正确性（那是 Phase 3/5 与评测的事）。
- 不引入向量检索/RAG 改造细节（知识供给层 Phase 5 自定，但 evidence_snapshot 格式以此为准）。
- 不规定 UI 视觉设计。
- 不改 benchmark/ 评测线口径（内部评测继续独立演进，但稳定性指标 T9 复用本契约的旁路模式）。
