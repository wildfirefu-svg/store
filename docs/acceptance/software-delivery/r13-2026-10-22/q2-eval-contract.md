# Q2 评测合同（零外呼整改，r181 §2.3）

> 状态：**合同定义 + 现状核实 + 缺口清单**。不是评测结论，不宣称 Q2 达标。
> 仓库：`G:\project\agent`（HEAD `3226bc8bc41c0f0becff8595eb2982eccbd17c3d`）。
> 行号以**当前工作树字节**为准。工作树为脏（`case_index.py`、`hybrid_retrieval.py` 等为既有改动，非本任务所改）。
> 配套测试：`tests/test_q2_eval_contract.py`（6 passed, 1 xfailed）。
> 零外呼：本文件与测试均未调用模型、未联网、未跑 200 题、未改产品代码/金标/受跟踪数据。
>
> **T5 更新（2026-11-03，r193 §4.2）**：本文「现状」章节是 r181 时点快照，部分缺陷已修复，最新合同见
> `docs/acceptance/software-delivery/r13-2026-10-22/r193-t5-eval-contract-fixes.md`。已被取代的现状条目：
> ① 条款 I1/I4：统一选项解析落地（`A)`/`A．`/`A:` 与 `A ` 同义；只剩标点不再产证据）；
> ② 条款 I3：渲染不再双前缀/位置-标签混用；③ I6：off-3 合法解析不再判 `unshuffle_map_failed`；
> ④ 证据条目由 8 键扩为 17 键（新增可解释分与同分字段）；⑤ 综合分不再把缺证据维度按 0 代入。
> 本文 §1–§3 的实测数值与 file:line 保留为历史依据，不再代表当前实现。

## 0. 权威依据与范围

| 依据 | 位置 | 要求 |
|---|---|---|
| 裁定 §2.3 第 2 条 | `docs/acceptance/software-delivery/r13-2026-10-22/2026-11-02-codex-r181-adjudication.md:42` | 统一 chart→features、选项标签/位置、证据正文、空值、同分及选项重标号/排列合同，补独立小 fixture；「当前正式结果首选 A95/B24/C36/D45，不能仅因旧来源字母 bug 已修便声称所有位置偏置已排除；核对跨选项来源去重的固定遍历顺序」 |
| 裁定 §2.3 第 3 条 | 同文件 `:43` | 明确 sparse/dense/RRF/option_score 各字段与最终排序实际定义，以可手算候选验证贡献；先修实现或报告合同，不为凑分改融合设计 |
| 裁定 §2.2 驳回理由 | 同文件 `:23-33` | e219 漏 `extract(chart)`；读不存在的 `text`（真实字段 `fact_excerpt`/`source_answer_option_text`）；无前缀选项取正文失败；空选项+空证据算全覆盖；e220 漏 `options[gold]` 正文 |
| goal Q2 行 | `docs/superpowers/plans/2026-10-22-xuanjizi-software-delivery-harness-goal.md:231` | 拟发布 holdout ≥200 独立命盘，核心判断一致率 ≥95%、Wilson 下界 ≥90% |
| goal 报告口径 | 同文件 `:239` | 报告总样本/可判样本/确定性覆盖率/uncertain 比例；不接受 all-uncertain 换高分 |
| A95/B24/C36/D45 出处 | `docs/acceptance/software-delivery/r13-2026-10-22/residue-registry.json:1045` | Round 175「修正后首选分布 A95/B24/C36/D45，指标仍随机水平」 |

**术语**：「证据」指 `case_index.option_evidence` 的返回值；「选项分」指 `option_score`；「源分」指 `_score`（检索相似度）。本文件中的「违约」= 与下述 C1–C6 任一条冲突。

## 1. 输入合同

### C1（chart→features）：必须先过真实入口，禁止读不存在的字段

唯一合法入口：`from bazi_features import extract`，`features = extract(chart)`。

仓库内三处参考实现完全一致：`rag_prompt_builder.py:209`、`benchmark/runners/run_benchmark.py:527-529`、`scripts/evaluate_hybrid_offline.py:99-100`。

- chart 形状（`run_benchmark.py:_case_chart:429` 的产物）：`four_pillars{year,month,day,hour}` 各 `{gan,zhi}`、`day_master{gan,wuxing}`、`birth_info{year,gender}`、`query_domain`、`query_text`。缺字段不抛错（`bazi_features.py:54-118` 全程 `_safe`），但缺失会静默丢失特征。
- features 形状（`bazi_features.py:118`）：**恰两个键** `text_blob`（str，≤600 字）与 `structured`（dict，17 键：`day_master_gan`/`day_master_wuxing`/`year_gan`/`year_zhi`/`month_gan`/`month_zhi`/`day_zhi`/`hour_gan`/`hour_zhi`/`gender`/`birth_year`/`birth_decade`/`month_main_qi`/`branches`/`query_domain`/`query_text`/`wuxing_stats`/`shishen_stats`）。
- **禁止**：①把原始 chart 直接传给 `CaseIndex.option_evidence`（e219 缺陷，`features["text_blob"]` 会退化为空）；②读 `features["text"]` 或 `features["structured"]["text"]`（不存在，实测 `set(features) == {"text_blob","structured"}`）。

验证：`tests/test_q2_eval_contract.py::test_chart_to_features_uses_real_entry_and_has_no_text_field`。

### C2（选项标签/位置）：标签以**文本前缀**为权威，其余一律按标签映射

数据集中 options 的真实格式是 `"A 普通家庭"`（字母 + **空格** + 正文），不是 `"A. 正文"`。

- 标签来源（`case_index.py:636-640`）：`text[:1] in {"A","B","C","D"}` → 取该字母；否则 `"ABCD"[index]` 位置兜底。**标签由正文决定，与位置解耦**（实测 `["B 甲","A 乙","C 丙","D 丁"] → ["B","A","C","D"]`）。
- 正文清洗（`case_index.py:652-654`）：`re.sub(r"^[A-D][\.、\s]*", "", text)`，只剥一层前缀。
- **渲染侧现状违约（I3）**：`rag_prompt_builder.py:125-135` 用**位置**取正文 `options[i]`、用**文本字母**取证据 `option_evidence[label]`。当正文标签顺序 ≠ 位置顺序时两者错配；且正文自带 `"A "` 前缀时渲染成 `A. A 普通家庭` 双标签。
- **重标号现状违约（I4）**：`benchmark/runners/shuffle_options.py:9-14` 的 `_strip_prefix` 只在 `text[1] ∈ {".","、",")","．"}` 时剥前缀，**不认空格**；`_relabel:17-18` 再生成为 `"新字母. 旧字母 正文"`。实测 `shuffle_options({"options":["A 普通家庭",...],"answer":"B"}, seed=7)` → `['A. D 财运','B. B 婚姻','C. A 普通家庭','D. C 疾病']`，`_clean_option_text` 只剥掉 `"A. "`，残留 `'D 财运'` 等旧字母。

**关于 A95/B24/C36/D45 的口径**（裁定要求核对，结论是**不能**据此声称位置偏置已排除）：

- 该分布来自 `scripts/evaluate_hybrid_offline.py:120-122` 的投票口径：`option_scores[label] = items[0].score`，再 `sorted(option_scores.items(), key=lambda x: -x[1])`。它衡量的是「每选项 top-1 证据条目的 score 排序」，**不是**独立的位置偏置实验。
- A 首选 95/200（47.5%）显著高于 25% 随机水平，但 `items[0].score` 是「源分 + 选项分」的混合量（§2.1 C5），无法把「位置/字母偏好」与「证据支持」分离。
- 同分时该排序只按 `-score`，稳定排序退化为 A→B→C→D（A 优先），这是**另一个字母偏好来源**（见 R4）。
- 因此 A95 既不能证明也不能否定位置偏置；要排除位置偏置必须补「同题选项随机重排后首选分布」对照，且需先修 I2/I3/I4。

### C3（证据正文）：只允许读 8 个真实字段

`CaseIndex._evidence_item`（`case_index.py:768-786`）返回**恰 8 键**：

| 字段 | 来源 | 说明 |
|---|---|---|
| `case_id` | `case.case_id or person_id` | |
| `person_id` | `case.person_id` | 去重键 |
| `score` | `case._score`（`_evidence_item:780`） | 源分 + 选项分（legacy）/ 同（hybrid） |
| `stance` | 常量 `"related"` | |
| `match_reasons` | `case.match_reasons` + 选项命中原因 | 形如 `option_overlap:…`、`fact_match:4` |
| `fact_excerpt` | `_fact_excerpt_for_option:679` → 命中词最多的 fact（≤420 字） | e219 该读这里 |
| `source_domain` | `_primary_domain(case, domain)` | |
| `source_answer_option_text` | `_source_answer_option_text:656` = facts 中首个 `"问题 -> 答案选项"` 的右侧 | 语料里答案选项正文；**≠ 当前题正确答案** |

**没有** `text` 字段（e219 缺陷②）；也没有 `_score`（内部排序键不外泄到 evidence）。报告/分析脚本不得读 `evidence[...]["text"]`。

### C4（空值/缺失/同分/重标号/排列）矩阵（2026-11-03 更新：I1/I2/I4/I8 已修，见 §3.4）

| 场景 | 合同要求 | 现状（实测/源码） | 锚点 | 判定 |
|---|---|---|---|---|
| 空选项正文 `""` | 不产生证据、不计覆盖 | `_option_label` 位置兜底为 A；仍返回条目，`score>0`（来自题面检索），`match_reasons=[]`；覆盖按 `len()` 记为 1 | `case_index.py:910-912,976`；`run_benchmark.py:538` | ~~违约 I1~~ **已修（e261）** |
| 选项无重叠词 | option_score=0，不得记满分 | `(0.0, [])`；无 facts 时只有 base 3.6，不送 bonus | `case_index.py:752-766`、`:679-697` | 成立 |
| 缺失 `expected_evidence` | 不得当满覆盖 | `if not expected: return coverage 1.0` | `benchmark/scorers/evidence_score.py:11-16` | ~~违约 I8~~ **已修（e261）** |
| 同分（检索） | 排序确定 | `(-_score, person_id, birth_year, name)` 四元键 | `case_index.py:613-620`、`:890-898` | 成立 |
| 同分（投票） | 排序确定且与排列无关 | 并列最高分显式记录 `top_tie`/`tied_top_labels`，同分仍按 A→D 稳定序（`tie_break="label_order"`），正确性口径不变 | `scripts/evaluate_hybrid_offline.py:120-160` | 已按 I9 合同报告（e301）：200 例重算 0 次并列，指标不变 |
| 选项重标号（shuffle） | 新标签 + 正文去旧前缀 | 空格格式不剥 → 双标签 | `benchmark/runners/shuffle_options.py:9-14,17-18` | ~~违约 I4~~ **已修（e261）** |
| 证据标签与正文配对 | 按标签配对 | 渲染按位置配对 | `rag_prompt_builder.py:125-135` | **违约 I3** |
| 选项排列不变性 | 同一 label 证据不随排列变 | A/B 首选来源互换（A:p1→p2、B:p2→p1） | `case_index.py:961-975` | ~~违约 I2~~ **已修（e261）** |

## 2. 评分合同

### C5（字段与最终排序）

| 字段 | 实际定义 | 出处 |
|---|---|---|
| sparse 源分 `_score` | `round(bm25 + structured_weight·structured + chart + semantic_weight·semantic + vector_weight·vector, 6)`；bm25 `k1=1.5,b=0.75`；权重默认 `structured=1.0`、`semantic=1.0`、`vector=1.5`（向量默认关闭） | `case_index.py:376-396`、`436-481`、`397-424`、`426-434`、`:610`、`:628` |
| dense 源分 | 仅在配置了 dense 索引时存在：`_score=round(sim,6)`、`match_reasons=["dense_sim:…"]`；无索引时 `return []` | `case_index.py:788-836`（空判 `:794`） |
| `_rrf_score` | `Σ_routes 1/(k+rank)`，`k=60`，rank 从 1 起；单路 1/61≈0.016393，双路并列≈0.032787 | `hybrid_retrieval.py:37`、`:46` |
| `fusion_rank` | RRF 排序位次（从 1 起） | `hybrid_retrieval.py:47` |
| `option_score` | `round(min(1.2·unique_hits, 3.6) + min(0.8·fact_match, 2.4), 6)`；`unique_hits = 选项词 ∩ case.text_blob`，选项词来自 `_option_overlap_terms`（短语 + 3/4-gram + 领域词，按 `(-len,词)` 排序） | `case_index.py:752-766`、`:671-677` |
| `_fused_score` | `round(_rrf_score + option_score, 6)`（**只记录，不用于排序**） | `case_index.py:872` |
| 最终 `_score`（hybrid） | `round(源 _score + option_score, 6)` | `case_index.py:873` |
| 最终 `_score`（legacy） | 同上 | `case_index.py:945` |
| `_sort_basis` | 常量 `"source_score_plus_option_score"` | `case_index.py:871` |
| 最终排序 | 降序 `(_score, person_id, birth_year, name)` | `case_index.py:890-898`（hybrid）、`:948-955`（legacy） |
| 候选池 | `k_pool = max(k_per_option*10, 20)`；`hybrid_retrieve` 融合后截 `[:k_pool]` | `case_index.py:845`、`hybrid_retrieval.py:62` |
| 跨选项去重 | 按 `labels[:4]`（=选项列表顺序）逐个 option：首位候选中若 person_id 已被前序选项占用、且本选项还有未用候选，则跳过；每选项仅把**第 1 名**记入 `used_top_sources`；若本选项所有候选都已用过则不再跳过 | `case_index.py:961-975` |

**合同表述（C5）**：hybrid 分支的最终名次 = 按「源分 + 选项分」降序；RRF 分只决定候选池，不参与最终排序；`option_score` 只由该选项自身的词命中产生，不得把分数转移给证据来源选项的字母（R-23，`evaluate_hybrid_offline.py:113-116`）。

### C5 手算验证（可直接对拍）

**语料**：两个假候选（只用于验证公式，非真实数据）`px/py/pz`，源分 `0.9 / 0.5 / 0.1`；sparse 顺序 `[px,py,pz]`，dense 顺序 `[py,pz]`；`k=60`。

先算 RRF：

| 候选 | sparse rank | dense rank | `_rrf_score` |
|---|---|---|---|
| px | 1 | — | 1/61 = **0.016393** |
| py | 2 | 1 | 1/62 + 1/61 = **0.032522** |
| pz | 3 | 2 | 1/63 + 1/62 = **0.032002** |

再看选项 `"A 普通家庭"` 的 `option_score`（`_option_overlap_terms` 词集 = 普通家庭/普通家/通家庭/家庭，4 词）：

- `px.text_blob="无关"` → 0 命中 → `min(0,3.6)+min(0,2.4)` = **0.0**
- `py/pz.text_blob` 含「普通家庭」→ 4 命中 → base `min(4.8,3.6)=3.6`；facts 含「B 普通家庭」4 词命中 → bonus `min(3.2,2.4)=2.4` → **6.0**

合成与名次：

| 候选 | 源 `_score` | option_score | 最终 `_score` | `_fused_score` |
|---|---|---|---|---|
| py | 0.5 | 6.0 | **6.5** | 6.032522 |
| pz | 0.1 | 6.0 | **6.1** | 6.032002 |
| px | 0.9 | 0.0 | **0.9** | 0.016393 |

名次 `[py, pz, px]`。注意 `px` 的 `_fused_score` 最小但仍排第 3 —— 说明排序键确实是 `_score` 而非融合分。

**判别用例**：把选项换成无重叠的 `"A 毫不相关"`（option_score 全 0）：

| 候选 | 源 `_score` = 最终 `_score` | `_rrf_score` |
|---|---|---|
| px | **0.9** | 0.016393 |
| py | **0.5** | 0.032522 |
| pz | **0.1** | 0.032002 |

最终名次 `[px, py, pz]`；若按 `_rrf_score` 排序则是 `[py, pz, px]` —— 两种口径在此可区分，证明最终排序依据是源分而非 RRF。两条均已在测试中按上表数值断言（`pytest.approx`）。

### 与 e226 声明（`evidence/e226-q2-score-contract.json`）的差异

| e226 声明 | 实际 | 影响 |
|---|---|---|
| `final_sort = 按 (_score+option_score) 降序` | 正确，但缺 `person_id/birth_year/name` 三键 tie-break，也未提去重后处理 | 同分案例无法复算 |
| `rrf 单路 0.0154–0.0164` | 只在 rank≤5 成立；`k_pool` 最大 20（`k_per_option=2` 时）→ 最深层 1/80 = **0.0125** | 分数量级归因偏窄 |
| 手算例 `option_score = 0.3 / 1.2 / 2.4` | `0.3` **不可达**：最小非零值是 1.2（1 词命中），可达值只有 `{1.2,2.4,3.6}+{0,0.8,1.6,2.4}` | 该表只能验「加法与排序方向」，不能验 option_score 本身 |
| `not_claimed: 未改产品排序语义` | legacy 分支确实未改；但 hybrid 分支在生产基准路径**从未启用**（I5） | 「融合设计未变」与「融合设计未被评测」是两件事 |

## 3. 现状实现 / 报告口径缺口 / 实现缺口

### 3.1 现状实现（已核实，本任务不改）

1. chart→features 有唯一入口，三处调用一致（`rag_prompt_builder.py:209`、`run_benchmark.py:528-529`、`evaluate_hybrid_offline.py:99-100`）。
2. 标签来自正文首字母（`case_index.py:636-640`），正文清洗单层（`:652-654`）。
3. 证据仅 8 字段（`:768-786`），无 `text`。
4. `option_score` 只用该选项自身词命中（`:752-766`），不含来源字母转移（R-23 已修）。
5. 检索同分四元 tie-break（`:613-620`、`:890-898`）。
6. 生产基准路径（`run_benchmark`）走 legacy 分支：`CaseIndex(corpus)` 未传 `use_hybrid`（`run_benchmark.py:469`），`option_evidence` 未传 `retrieval_mode`（`:530`）→ 默认 `"option_grounded"`。hybrid 仅在 `scripts/evaluate_hybrid_offline.py:86` 启用。
7. benchmark detail 只在 `retrieval_mode == 'option_grounded'` 时收集选项证据（`run_benchmark.py:1123,1451,1618`）→ `option_grounded_hybrid` 模式下 `option_evidence`/`option_evidence_coverage` 恒为空。

### 3.2 报告口径缺口（不改产品代码即可修，但会影响历史结论的表述）

- **R1**：A95/B24/C36/D45 缺区间与样本独立性说明（同一 200 题反复使用；共同命主）；应写成「首选分布 + Wilson 区间 + 与 25% 的检验」，不得写成「位置偏置已排除」。
- **R2**：`option_evidence_coverage` 是**存在计数**（`run_benchmark.py:538`），不是支持计数；空选项也会 +1。报告不得把该指标当「证据覆盖」。
- **R3**：`evidence_coverage`（`benchmark/scorers/evidence_score.py:11-16`）在 `expected_evidence` 为空时返回 `1.0`，与 §2.2 第四项同类缺陷；报告须单列「无可判证据」样本，不得计入平均覆盖。
- **R4**：离线投票同分 A 优先（`evaluate_hybrid_offline.py:122` 只按 `-score`）；任何「首选分布」都需注明该 tie-break 方向。
- **R5**：e226 手算表的 `option_score=0.3` 不可达、RRF 值域偏窄（见 §2.3）——该文件可作为「排序方向」证据，不可作为「分数量级」证据。
- **R6**（历史）：`benchmark/outputs/phase6_6b1/...` 的 `parser_failure_reason="unshuffle_map_failed"` 与 `mode="off-3"` 并存（详见 I6），凡按该字段统计的失败率均偏高。

### 3.3 实现缺口（I1/I2/I4/I8 已于 2026-11-03 按 r181 §2.3 修复，其余 open）

| ID | 缺口 | file:line | 违反 | 可复现输入 |
|---|---|---|---|---|
| I1 **已修** | 空选项正文仍返回证据条目并计入覆盖 | `case_index.py:910-912,976`；`run_benchmark.py:538` | C4/C6 | `option_evidence(features, question="", options=["","B 贫穷"], k_per_option=1)` → `coverage["A"]==1`，条目 `match_reasons==[]`、`score>0`；`per_option_scorer.normalize_option` 与检索侧标签规则已统一（e300） |
| I2 **已修** | 跨选项去重遍历顺序 = 选项列表顺序，导致排列改变证据分配 | `case_index.py:961-975` | C2/C4（排列不变性） | 同题 `["A 普通家庭","B 贫穷","C 中产","D 大富"]` vs `["C 中产","A 普通家庭","D 大富","B 贫穷"]` → A 证据 p1 vs p2 |
| I3 | 渲染按位置取正文、按字母取证据 → 错配 + 双标签 | `rag_prompt_builder.py:125-135` | C2 | `_format_option_evidence_block({"A":[pa]}, ["B 甲","A 乙","C 丙","D 丁"])` → `A. B 甲` 旁挂 A 证据 |
| I4 **已修** | shuffle 不认空格前缀，重标号后残留旧字母 | `benchmark/runners/shuffle_options.py:9-14,17-18` | C2/C4（重标号） | `shuffle_options({"options":["A 普通家庭","B 婚姻","C 疾病","D 财运"],"answer":"B"}, seed=7)` → `'A. D 财运'` |
| I5 | 生产基准路径永不启用 hybrid，且 hybrid 模式不收集选项证据 | `run_benchmark.py:469,530,1123/1451/1618`；`case_index.py:934` | C5（可评测性） | 任何 `run_benchmark` 运行中 `_use_hybrid` 恒 False；`retrieval_mode="option_grounded_hybrid"` 时 detail 无选项证据 |
| I6 | off-3（不 shuffle）模式成功解析也判 `unshuffle_map_failed` | `benchmark/phase3.py:199-202` + `run_benchmark.py:1186,1494`（`label_map=... or {}`） | C4（缺失语义） | `classify_parser_failure("最终答案：B","B",True,label_map={})` → `"unshuffle_map_failed"` |
| I7 | evidence 的 `score` 混装源分与选项分，消费端无法拆分贡献 | `case_index.py:780,873,945` | C5（可解释性） | 任一条目 `score` 无法区分是检索相似度还是选项命中 |
| I8 **已修** | 空 `expected_evidence` 记为满覆盖 | `benchmark/scorers/evidence_score.py:11-16` | C4 | `score_evidence_coverage([], ["x"])["coverage"] == 1.0` |
| I9 | 离线投票同分按 A→D 稳定顺序，未固定 tie-break | `scripts/evaluate_hybrid_offline.py:122` | C4/C5 | **已修（e301）**：`per_case` 记 `option_scores`/`top_tie`/`tied_top_labels`/`tie_break`，聚合记 `top1_tied`/`top_ties`/`top_ties_rate`/`top_ties_contain_gold`；同分仍按 A→D 稳定序且不改判定口径（只报告不裁决）。同输入重算 200 例：**top_ties=0、top1_tied=0**（无全零分用例），故 tie-break 在本配置下未影响任何指标；检索排序侧 `_tie_size` 由 e280 提供。测试 `tests/test_q2_offline_tie_contract.py`（2 passed） |

### 3.4 修复后的同输入重算（e261，2026-11-03）

修复范围（只改 harness 层，未动 `rag_prompt_builder.py`、未改融合算法设计）：
`case_index.py:913-932,971-999`（I1 空选项不检索/不计覆盖；I2 去重遍历改为与排列无关的固定序）、
`benchmark/runners/shuffle_options.py:7-21`（I4 正则剥前缀，含空格格式）、
`benchmark/scorers/evidence_score.py:11-19,71-92`（I8 空期望返回 `coverage=None`+`excluded`，聚合只用有金标行）、
`benchmark/runners/run_benchmark.py:46-49,1146/1283/1466/1633,2051,2102-2107` 与
`benchmark/reports/generate_report.py:37-41,73-77,128-136,150-156`（分项报告与 None 展示）。

输入（固定同一输入/参数）：`evidence/e209-raw/holdout200.jsonl`（200 行 / 41 命主）、
`.tmp/r171_corpus_clean.jsonl`（净化语料；`benchmark/datasets/*.jsonl` 与 holdout id 重叠，CaseIndex 会拒绝索引）、
`retrieval_mode=option_grounded`、`option_evidence_k=2`、无 dense/reranker。

| 指标 | 修复前（e218 口径，可复现） | 修复后（I1+I2） |
|---|---|---|
| 离线投票选中率 gold_top1 | 56/200 = 28.0% | **60/200 = 30.0%** |
| top2 | 103/200 = 51.5% | 105/200 = 52.5% |
| 平均名次 | 2.450 | 2.435 |
| 首选字母分布 | A108 / B28 / C32 / D32 | A75 / B37 / C42 / D46 |
| Wilson 95% | [22.24%, 34.59%] | [24.07%, 36.68%] |
| 对 25% 的精确二项 p | 0.327582 | 0.102976 |

- 修复前数字与 e218 逐位一致（含 Wilson 区间与二项 p），说明「同一输入/参数」成立，重算不是换了题。
- 配对 McNemar（修前错→修后对 18、修前对→修后错 14、都对 42）：exact p = **0.596615** → 差异不显著。
- 200 例中 87 例选项排序发生变化，首选分布明显从 A 向 C/D 分散 → 旧分布混有排列顺序效应。
- **证据覆盖率在本数据集上不可测**：200/200 例都没有 `expected_evidence`，I8 修复后该指标分母为 0。
  此前报告的「证据覆盖 100%」是空期望记满分的产物，不是检索覆盖能力；现已输出 `coverage=None` + `excluded_no_expected_evidence`。
- 不声称修复后更准；也不据此声称有无信号（样本 41 命主，规模问题见 T4）。

## 4. 测试映射（`tests/test_q2_eval_contract.py`）

| 用例 | 覆盖条款 | 说明 |
|---|---|---|
| `test_chart_to_features_uses_real_entry_and_has_no_text_field` | C1 | 真实 `extract` 入口、text_blob 逐字、无 `text` 字段、缺字段不抛错 |
| `test_option_label_and_hand_calculated_option_score` | C2/C3 | 标签文本优先、`option_score` 手算 6.0/3.6/0.0、item 8 键 |
| `test_tie_break_is_deterministic_and_permutation_invariance_is_a_gap` | C4 | 同分确定性、标签→正文映射在排列下不变 |
| `test_option_evidence_is_permutation_invariant` | C4 | I2 已修（e261）：四个排列下同 label 证据来源与正文一致（原 strict xfail 转正） |
| `test_hybrid_final_sort_is_source_score_plus_option_score` | C5 | RRF/option_score/最终分逐项手算对拍 |
| `test_final_sort_ignores_rrf_order_when_option_score_is_zero` | C5 | 判别用例：最终排序 ≠ RRF 排序 |
| `test_empty_option_text_contributes_no_support_and_no_coverage` | C4/C6 | I1 已修（e261）：空选项 `[]`、coverage 0、且不占去重名额 |
| `test_shuffle_options_strips_space_separated_label_prefix` | C4 | I4 已修（e261）：空格前缀剥除、seed=7 无双重标签、answer 仍指向正文 |

运行：`./.venv/Scripts/python.exe -m pytest tests/test_q2_eval_contract.py -q` → `14 passed`（2026-11-03，I2 转正后）。

## 5. 边界声明与待裁定

**本轮（2026-11-03，e261）做了**：按 r181 §2.3 第 2/3 条修 I1/I2/I4/I8 并在同一输入上重算（§3.4），改的是评测与报告 harness（`case_index.py`、`benchmark/runners/*`、`benchmark/scorers/evidence_score.py`、`benchmark/reports/generate_report.py`、本文件的测试映射）。

**仍未做**：未改产品运行时代码（`rag_prompt_builder.py`/`api_server.py` 未动）、未改 `tests/` 既有业务测试、未改金标/受跟踪数据、未提交 git、未调用模型、未联网、未声称 Q2 达标、未修 I3/I5/I6/I7/I9。

**待裁定**：
1. ~~I1–I4、I6 是否授权修~~ → I1/I2/I4 已于 e261 修完并重算归档；I6 已修并可回归：e280 以新增 `classify_off3_outcome` 区分合法/拒答/格式错误、不改旧 `classify_parser_failure` 语义（direct/structured 路径）；e291 把同一合同扩展到多轮路径（`run_multi_turn_benchmark` 的 detail 补齐 `mode`/`call_success`/`parser_version`/`off3_outcome`/`retrieval_mode_effective`/`retrieval_receipt`，由 `tests/test_q5_eval_t5_contract.py::test_multi_turn_detail_matches_parser_and_receipt_contract` 钉住）。**仍待裁定**：I3（产品提示渲染，会改模型输入）。
2. I5 决定「hybrid 是否属于 Q2 正式评测面」——若不启用，§2.3 第 3 条的 RRF 部分只能作为库函数合同验收，不能作为评测结论依据。
3. `expected_evidence` 为空时的覆盖口径（I8/R3）是数据裁定还是实现裁定，需与标注协议一并定义（goal `:239`）。
4. A95/B24/C36/D45 的置信区间与多重比较口径（R1）由谁出，是否需要按议题分层。
