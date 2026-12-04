# Round 193 T5 评测合同修复（I1 / I3 / I4 / I5 / I6 / I7 / I8 / I9）

日期：2026-11-03（Asia/Shanghai）。依据：`docs/acceptance/software-delivery/r13-2026-10-22/2026-11-03-codex-r193-adjudication.md` §4.2（T5 具体修复范围）与 §4.1（必须勘误项）。执行：本地代码/测试/合同，零外呼、零金标改动、零 Git 操作。

## 0 范围与边界

- 允许：修 I3/I6，补 I1/I4 残余反例、I7 可解释字段、I9 同分合同；I5 只做显式配置与有效模式留证；I8 只改综合分口径。
- 禁止（本轮未做）：改融合公式与排序语义、自动开启 hybrid、更换模型、下载依赖、改金标/受跟踪数据、把局部绿灯当完整合同。
- 全部改动文件：`benchmark/runners/option_parsing.py`（新增）、`case_index.py`、`rag_prompt_builder.py`、`benchmark/runners/shuffle_options.py`、`benchmark/runners/run_benchmark.py`、`benchmark/phase3.py`、`benchmark/reports/generate_report.py`、`tests/test_q5_eval_t5_contract.py`（新增）、`tests/test_q2_eval_contract.py`（缺陷断言更新）、`tests/test_rag_prompt_builder.py`（缺陷断言更新）。

## 1 必须勘误的事实（E1–E4，采纳裁定 §4.1，不重算）

| # | 旧口径 | 勘误后 | 说明 |
| --- | --- | --- | --- |
| E1 | 17,422 对内容重复 | **真正跨文件 17,380**；其余 **42 对是同文件内**重复 | 17,422 是全量边数，含同文件 42 对 |
| E2 | 688 例 172 对重复 | 172 对里**只有 6 对同命主**，其余 **166 对是跨命主同题干** | 去重协议按同命主比较，跨命主同题干不能计入该口径 |
| E3 | 688 − 172 = 516 题（去重后） | **按边集连通分量计为 615** | 172 是「对/边」不是「被去掉的题」；边数不能直接减题数 |
| E4 | 归档配对 42/126/14/18、McNemar p≈0.5966149 被读成「变准/变差」 | 算术正确，但**不得宣称变准**；e261 前态 `option_grounded` 与 e218 `hybrid/MiniLM` 不是同一配置 | 旧源码未完整归档认证，旧态复现身份**未闭合** |

当前诊断基线（裁定 §4.1 独立重算，采纳）：开发集 200 题、内存净化后 488 行语料、`option_grounded`/k=2/无 dense → **60/200、top2=105、mean_rank=2.435、首选 A75/B37/C42/D46**。本轮**未重算**任何准确率，也不以本轮修复宣称指标变化。

## 2 逐项修复

| 项 | 现状缺陷（修复前 file:line） | 修复后（file:line） | 合同 |
| --- | --- | --- | --- |
| I1/I4 统一解析 | `shuffle_options.py:9-14` 只认 `[".","、",")","．"]`，不认空格/`:`；`case_index.py:652-654` 的正则同样漏 `)`/`．`/`:`；只剩标点 `A)` 时 `_strip_prefix` 回退成原串 → 仍产证据 | 新模块 `benchmark/runners/option_parsing.py`：`parse_option:48`、`strip_label_prefix:68`、`render_option:73`、`resolve_options:78`；`case_index.py:637,654`、`benchmark/phase3.py:55`、`shuffle_options.py:19,30`、`rag_prompt_builder.py:117` 全部改走它 | 支持前缀 `A.`/`A、`/`A)`/`A．`/`A:`/`A：`/`A,`/`A，`/`A `；只剩标点→`body=""`（`rejected_reason="empty_body"`），不产证据；混合/重复/越界标签→`ValueError` 显式拒绝 |
| I4 重标号 | `shuffle_options` 用 `_LABELS[original_idx]` 按**旧位置**猜标签，`[B 乙,A 甲,C 丙,D 丁]` 时 gold A 错映成「乙」 | `shuffle_options.py:19-45`：身份 = 原文标签（无标签才退回位置），`label_map[身份]=新标签`，gold 按身份映射 | 原标签→内容身份→新标签；不改数据原金标 |
| I3 渲染 | `rag_prompt_builder.py:116-138` 按位置取 `options[i]`（自带 `A ` 前缀）拼 `f"{label}. {option_text}"` → 「A. A 升迁」双前缀；证据按标签取、正文按位置取（错配） | `rag_prompt_builder.py:117-140`：`resolve_options(options, strict=False)` 得到 identity↔position，位置 A–D 只做渲染标签，正文用 `parsed.body`，证据按 identity 绑定；缺项/空正文显式标「（缺项）/（空选项）」 | 同一规范化映射；禁止位置/标签混用与双前缀；换排列后正文语义、证据绑定、答案身份守恒 |
| I6 off-3 解析 | `run_benchmark.py` 三处调用 `classify_parser_failure(..., label_map=... or {})`，空 map 使**合法** off-3 解析被判 `unshuffle_map_failed`（phase3:199-202） | 调用点改 `or None`（`run_benchmark.py:1220,1530`）；新增 `classify_off3_outcome`（`benchmark/phase3.py:137`）与 `PARSER_VERSION="t5-v1"`（`:122`）；detail 增 `parser_version`/`off3_outcome`（`run_benchmark.py:1234-1235,1553-1554`） | 区分合法/拒答/格式错误/调用失败/空输出；不改错答计分；保留原始输出与 parser 版本 |
| I7/I9 可解释分与同分 | 证据条目只有 8 键，`score` 是「源分+option 分」终值，无法分辨贡献；同分只靠 `(-score, person_id,…)` 稳定排序，报告成「唯一支持」 | `case_index.py:889-892`（hybrid）与 `:996-1001`（legacy）记录 `_source_score/_option_score/_fused_score/_sort_basis`；`_annotate_ranking:921` 标 `_rank/_tie_size`；`_evidence_item:794-802` 输出 `source_score/option_score/rrf_score/fused_score/final_score/sort_basis/rank/tie/tie_size` | 记录真实参与排序的源分、option 分、融合/候选池分、最终分与有效配置；同分显式报告，不假装独有证据支持 |
| I5 模式回执 | `_resolve_option_evidence_trace` 不传 `retrieval_mode`（恒走默认），hybrid 请求静默降级；`retrieval_mode=='option_grounded'` 门不收集 hybrid 证据 | `run_benchmark.py:528` `_build_retrieval_receipt`；`:577` `_collect_option_trace`；三处门改 `in ('option_grounded','option_grounded_hybrid')`；detail 增 `retrieval_mode_effective`/`retrieval_receipt`（`:1192,1521,1698`） | 只做显式配置与有效模式留证；不自动启用/换模型/下载依赖；降级必须给原因 |
| I8 综合分 | `generate_report.py:51-57` 把缺失证据按 0 代入、`stability None` 用 accuracy 回填 | `generate_report.py:4-68`：`compute_overall_score`（可算维度归一 + `missing`/`weight_coverage`/`comparable`）+ `_format_overall_line`（缺项 → 「可算维度 X%，缺项：… → 不可比」） | 缺维度不得按 0 计；显式标缺项与不可比 |

## 3 接口与字段变更

### 3.1 `benchmark/runners/option_parsing.py`（新增，纯 stdlib）

```python
parse_option(raw) -> ParsedOption(label: str|None, body: str, rejected_reason: str|None)
strip_label_prefix(raw) -> str
render_option(label, body) -> str                  # 恰一个 "X. " 前缀
resolve_options(options, *, strict=True) -> OptionSet(parsed, identities, label_source, identity_to_index)
```

- `strict=True`（shuffle / 置换 / gold 身份相关）：空正文、混合标签、重复标签、越界标签 → `ValueError`。
- `strict=False`（检索/渲染容错）：冲突输入退回位置字母，绝不猜 gold。

### 3.2 证据条目字段（`case_index.py:_evidence_item`）

旧 8 键（`case_id`/`person_id`/`score`/`stance`/`match_reasons`/`fact_excerpt`/`source_domain`/`source_answer_option_text`）保留；新增 9 键：

| 键 | 语义 |
| --- | --- |
| `source_score` | 进入排序前的源相似度（BM25/结构化/图谱加权和） |
| `option_score` | `_score_option_evidence` 的选项分（`1.2×命中词数` 截 3.6 + `0.8×事实命中` 截 2.4） |
| `rrf_score` | 融合候选池分（`Σ1/(60+rank)`）；稀疏路为 `None`（不伪造） |
| `fused_score` | `rrf_score + option_score`；稀疏路为 `None` |
| `final_score` | 实际排序键 = `round(source_score + option_score, 6)`，与 `score` 同值 |
| `sort_basis` | 恒为 `source_score_plus_option_score`（本轮不改排序语义） |
| `rank` | 候选池内名次（1 起） |
| `tie` / `tie_size` | 同分标记与同分规模（同分不隐藏） |

### 3.3 run_benchmark 逐例 detail 新增

`retrieval_mode_effective`、`retrieval_receipt`（`requested`/`effective`/`hybrid_available`/`dense_model`/`reason`）、`parser_version`、`off3_outcome`（`None`=合法 / `refusal` / `format_error` / `model_call_failed` / `empty_raw_answer`；on-3 恒 `None`）。

### 3.4 `benchmark/reports/generate_report.py`

`compute_overall_score(result) -> {overall_score, weight_coverage, missing, comparable, components}`；权重仍为 0.30/0.25/0.20/0.15/0.10，仅在可算维度上归一；`Safety` 缺项显示 `N/A（缺项）`。

## 4 验证（实跑）

```text
.venv/Scripts/python.exe -m pytest tests/test_q5_eval_t5_contract.py -q
→ 12 passed

.venv/Scripts/python.exe -m pytest <T5+受影响 12 文件> -q
→ 95 passed

.venv/Scripts/python.exe -m pytest <benchmark/phase3/case_index/report/runner 相关 33 文件> -q
→ 969 passed, 1 skipped, 1 xfailed

.venv/Scripts/python.exe -m ruff check case_index.py rag_prompt_builder.py benchmark/phase3.py \
  benchmark/runners/option_parsing.py benchmark/runners/shuffle_options.py \
  benchmark/runners/run_benchmark.py benchmark/reports/generate_report.py \
  tests/test_q5_eval_t5_contract.py tests/test_q2_eval_contract.py tests/test_rag_prompt_builder.py
→ All checks passed
```

新增用例（`tests/test_q5_eval_t5_contract.py`，12 个）：

| 用例 | 覆盖 |
| --- | --- |
| `test_parse_option_unifies_all_supported_prefix_forms` | I1 同义前缀 + 只剩标点→`empty_body` |
| `test_resolve_options_maps_identity_and_rejects_ambiguous_input` | I4 身份映射 + 混合/重复标签拒绝 |
| `test_option_evidence_ignores_punctuation_only_option` | I1 残余：`A)` 不产证据；`A)`/`A．`/`A:` 与 `A ` 同结果 |
| `test_shuffle_maps_gold_by_content_identity_not_position` | I4 `[B 乙,A 甲,C 丙,D 丁]` gold A→「甲」 |
| `test_shuffle_rejects_option_without_body` | 不支持输入显式拒绝 |
| `test_render_binds_evidence_to_option_identity_not_position` | I3 无双前缀、证据跟随身份 |
| `test_render_preserves_body_to_evidence_binding_across_permutations` | I3 换排列后绑定守恒 |
| `test_off3_outcome_distinguishes_legal_refusal_and_format_error` | I6 分类 |
| `test_off3_benchmark_detail_keeps_legal_parse_clean` | I6 调用点：合法 → 无失败原因；拒答 → 原文保留、`correct=False` |
| `test_option_evidence_records_breakdown_and_reports_ties` | I7/I9 手算 `option_score=2.0`、`final=source+option`、tie/tie_size/rank |
| `test_retrieval_receipt_reports_requested_vs_effective` | I5 回执与降级原因 |
| `test_overall_score_does_not_zero_missing_dimensions` | I8 手算 0.715 / 0.59÷0.75 / 0.555÷0.80、报告含「不可比」「缺项」 |

## 5 未闭合项

1. **I5 只回执、不启用**：`run_benchmark._get_bench_case_index` 构造 `CaseIndex(corpus)` 未传 `use_hybrid`，故 `option_grounded_hybrid` 请求必被回执为 `effective=option_grounded, reason=case_index_not_hybrid`。dense 依赖（sentence-transformers / MiniLM）本轮未安装、未验证，**不宣称 dense 生效**。
2. **I7 融合分仍不参与排序**：`sort_basis` 固定 `source_score_plus_option_score`；按 RRF 排序是行为变更，需单独授权（R-21）。
3. **I9 只报告不裁决**：同分仍按 `(-score, person_id, birth_year, name)` 定首个，但已显式标 `tie/tie_size`；报告聚合表尚未消费该字段（属报告口径后续）。
4. **off-3 字段覆盖路径**：仅在单次调用与两阶段路径写入；`run_multi_turn_benchmark` 不解析选项标签，未加 `off3_outcome`。
5. **`benchmark/runners/per_option_scorer.py` 的 `normalize_option:28` 仍是独立正则**（认 `)` 但不认 `:`/`．`），且 `score_options` 的 label 按位置 `chr(ord("A")+idx)`；它属于 phase4 独立打分路径，改它会改 `phase4_option_scores`，本轮未动，登记为 I1 的残余面。
6. **缺陷断言更新（登记）**：`tests/test_rag_prompt_builder.py` 4 行由「A. A 升迁」改为「A. 升迁」；`tests/test_q2_eval_contract.py` 证据条目断言由「恰 8 键」改为「旧 8 键 ⊂ 新 17 键 = 全集」。两处原断言把缺陷固化，最小改动，未动其余用例。
7. **历史实验身份**：旧源码未完整归档认证（裁定 §4.1 未闭合项），本轮不反演、不补猜原字节；200 题不再作独立 holdout。**item 7 已部分落地**：诊断集/语料/参数/当前源码身份/逐例输出固定在 §7（探索性重算 60/200、top2=105、mean_rank=2.430，与 §4.1 的 2.435 差异已在 §7.4 归因登记）；旧源码与独立 evidence 目录仍缺（§7.6）。

## 6 边界声明

未改产品融合公式/排序语义、未改金标与受跟踪数据、未运行真实模型或联网、未执行 Git 操作（无 commit/branch/checkout/worktree，未改索引）、未重算 LLM 准确率（§7 仅为纯本地检索排序的探索性重算，零模型调用）、未把局部绿灯当完整合同验收。

## 7 诊断集重算与身份归档（item 7，探索性，零外呼）

### 7.1 固定参数与数据身份

| 项 | 值 |
|---|---|
| 入口 | `scripts.evaluate_hybrid_offline.evaluate（纯本地检索打分，无 LLM 调用、无网络）` |
| 诊断集 | `docs/acceptance/software-delivery/r13-2026-10-22/evidence/e209-raw/holdout200.jsonl`（200 行，sha256 `b5ce7f35736d284c97451e7ea12aec26fc81310ef5d0e7e75f9254ef83cddd12`） |
| 语料 | `benchmark/datasets/baziqa_contest8_2021_2025.jsonl` 688 行，按 holdout case_id 内存过滤后 **488 行**（sha256 `9701093770dacbfda40683670b884d0481ef2f6178cbae883f2d5a09e63f4568`） |
| 检索模式 | `option_grounded`（非 hybrid） |
| k_per_option | 2 |
| dense / reranker | 均为 `None`；`BAZI_RAG_VECTOR` 未设置 → 向量分支显式关闭（沿用 r193 复算口径，不宣称 dense 生效） |
| 说明 | 重算只作探索性报告；200 题不再作为独立 holdout（裁定 §4.1/§4.2） |

### 7.2 当前源码身份（sha256 / bytes）

| 文件 | bytes | sha256 |
|---|---:|---|
| `case_index.py` | 46754 | `83c0cf1fb7e41ba0d8f11adfa3bf2d9ab03abc26bd8f66d7e05049ae861b0e15` |
| `rag_prompt_builder.py` | 13602 | `8a6b1defabc42507599fbd70967cbb25fa5d4af9cdaec66a4c0b8c511066437f` |
| `benchmark/phase3.py` | 27114 | `fa05448bf5bc41269a8934b6696716ceee58910dc9cdf0608feb997fd1dc064d` |
| `benchmark/runners/option_parsing.py` | 4612 | `c0484ad9d373db87b7c2b76d1c27af4688948f09f93e645bbc333334d370a9c0` |
| `benchmark/runners/shuffle_options.py` | 2278 | `4faf43695349c2eacef31b7d18b838854e70933fea09f4dbafc4968151c59405` |
| `benchmark/runners/run_benchmark.py` | 108874 | `2c5131430a166869d433e5bc2547b591d8c3e869decc5daf369fc11875b56bcd` |
| `benchmark/reports/generate_report.py` | 10023 | `493cd5efd0e68ac1af65940930403509232175ecd1a14bf38da9c07da0607333` |
| `scripts/evaluate_hybrid_offline.py` | 7612 | `a6f9e7ebd0f0308645063f6243c8653c8a8226072708fbb4257b059c882d9d9d` |

### 7.3 重算结果（修复后当前源码）

| 指标 | 值 |
|---|---|
| gold top-1 | **60/200 = 0.3** |
| gold top-2 | **105/200 = 0.525** |
| mean rank | **2.43** |
| 各题首选分布 | A75 / B37 / C42 / D46 |

| domain | total | top1 | top1_rate |
|---|---:|---:|---:|
| annual_fortune | 6 | 1 | 0.1667 |
| career | 32 | 12 | 0.375 |
| family | 16 | 7 | 0.4375 |
| health | 9 | 3 | 0.3333 |
| relationship | 44 | 16 | 0.3636 |
| study | 9 | 3 | 0.3333 |
| unknown | 76 | 16 | 0.2105 |
| wealth | 8 | 2 | 0.25 |

### 7.4 与裁定 §4.1 对照

| 指标 | r193 §4.1 记录 | 本轮重算 | 是否一致 |
|---|---|---|---|
| top-1 | 60/200 | 60/200 | 一致 |
| top-2 | 105 | 105 | 一致 |
| 首选分布 | A75/B37/C42/D46 | A75/B37/C42/D46 | 一致 |
| mean_rank | 2.435 | 2.43 | **不一致（差 0.005）** |

差异登记（不补猜）：逐例 rank 分布为本轮 60/45/44/51（和 486），与 2.435 对应的 60/45/43/52 差 1 例。已做 A/B 归因：把 `_clean_option_text` / `_option_label` 临时恢复为修复前实现后重算，`mean_rank` 仍为 2.430、逐例 rank 无一变化，故该 0.005 差异**不出自本轮 T5 改动**；其来源（r193 侧口径/分母/语料过滤细节）未定位，不宣称一致，也不回改本轮实现。

### 7.5 逐例输出（JSONL，200 行，字段：case_id / domain / answer / rank / ranked_options）

```jsonl
{"case_id": "P025-Q1", "domain": "wealth", "answer": "C", "rank": 1, "ranked_options": ["C", "B", "D", "A"]}
{"case_id": "P025-Q2", "domain": "family", "answer": "A", "rank": 1, "ranked_options": ["A", "D", "C", "B"]}
{"case_id": "P025-Q3", "domain": "unknown", "answer": "C", "rank": 4, "ranked_options": ["A", "D", "B", "C"]}
{"case_id": "P025-Q4", "domain": "health", "answer": "C", "rank": 1, "ranked_options": ["C", "A", "B", "D"]}
{"case_id": "P025-Q5", "domain": "family", "answer": "B", "rank": 1, "ranked_options": ["B", "A", "D", "C"]}
{"case_id": "P026-Q6", "domain": "career", "answer": "C", "rank": 4, "ranked_options": ["D", "A", "B", "C"]}
{"case_id": "P026-Q7", "domain": "relationship", "answer": "D", "rank": 4, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P026-Q8", "domain": "unknown", "answer": "D", "rank": 4, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P026-Q9", "domain": "unknown", "answer": "B", "rank": 4, "ranked_options": ["C", "D", "A", "B"]}
{"case_id": "P026-Q10", "domain": "unknown", "answer": "A", "rank": 1, "ranked_options": ["A", "C", "B", "D"]}
{"case_id": "P027-Q11", "domain": "study", "answer": "C", "rank": 3, "ranked_options": ["B", "D", "C", "A"]}
{"case_id": "P027-Q12", "domain": "career", "answer": "A", "rank": 2, "ranked_options": ["D", "A", "B", "C"]}
{"case_id": "P027-Q13", "domain": "relationship", "answer": "C", "rank": 1, "ranked_options": ["C", "A", "D", "B"]}
{"case_id": "P027-Q14", "domain": "annual_fortune", "answer": "D", "rank": 4, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P027-Q15", "domain": "unknown", "answer": "A", "rank": 1, "ranked_options": ["A", "D", "C", "B"]}
{"case_id": "P028-Q16", "domain": "unknown", "answer": "B", "rank": 1, "ranked_options": ["B", "A", "C", "D"]}
{"case_id": "P028-Q17", "domain": "career", "answer": "A", "rank": 1, "ranked_options": ["A", "D", "B", "C"]}
{"case_id": "P028-Q18", "domain": "career", "answer": "D", "rank": 1, "ranked_options": ["D", "B", "C", "A"]}
{"case_id": "P028-Q19", "domain": "relationship", "answer": "D", "rank": 1, "ranked_options": ["D", "B", "A", "C"]}
{"case_id": "P028-Q20", "domain": "health", "answer": "C", "rank": 3, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P029-Q21", "domain": "relationship", "answer": "D", "rank": 4, "ranked_options": ["A", "C", "B", "D"]}
{"case_id": "P029-Q22", "domain": "career", "answer": "D", "rank": 2, "ranked_options": ["A", "D", "B", "C"]}
{"case_id": "P029-Q23", "domain": "family", "answer": "A", "rank": 1, "ranked_options": ["A", "B", "D", "C"]}
{"case_id": "P029-Q24", "domain": "unknown", "answer": "B", "rank": 2, "ranked_options": ["D", "B", "C", "A"]}
{"case_id": "P029-Q25", "domain": "health", "answer": "C", "rank": 2, "ranked_options": ["B", "C", "A", "D"]}
{"case_id": "P030-Q26", "domain": "study", "answer": "D", "rank": 1, "ranked_options": ["D", "A", "C", "B"]}
{"case_id": "P030-Q27", "domain": "unknown", "answer": "D", "rank": 4, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P030-Q28", "domain": "relationship", "answer": "D", "rank": 4, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P030-Q29", "domain": "career", "answer": "A", "rank": 1, "ranked_options": ["A", "C", "B", "D"]}
{"case_id": "P030-Q30", "domain": "unknown", "answer": "A", "rank": 4, "ranked_options": ["B", "D", "C", "A"]}
{"case_id": "P031-Q31", "domain": "career", "answer": "C", "rank": 3, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P031-Q32", "domain": "family", "answer": "B", "rank": 2, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P031-Q33", "domain": "career", "answer": "A", "rank": 1, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P031-Q34", "domain": "career", "answer": "A", "rank": 4, "ranked_options": ["D", "C", "B", "A"]}
{"case_id": "P031-Q35", "domain": "unknown", "answer": "D", "rank": 4, "ranked_options": ["B", "C", "A", "D"]}
{"case_id": "P033-Q36", "domain": "career", "answer": "A", "rank": 3, "ranked_options": ["C", "D", "A", "B"]}
{"case_id": "P033-Q37", "domain": "unknown", "answer": "B", "rank": 3, "ranked_options": ["A", "D", "B", "C"]}
{"case_id": "P033-Q38", "domain": "unknown", "answer": "D", "rank": 1, "ranked_options": ["D", "C", "A", "B"]}
{"case_id": "P033-Q39", "domain": "relationship", "answer": "D", "rank": 1, "ranked_options": ["D", "C", "B", "A"]}
{"case_id": "P033-Q40", "domain": "career", "answer": "C", "rank": 2, "ranked_options": ["A", "C", "B", "D"]}
{"case_id": "P017-Q1", "domain": "unknown", "answer": "A", "rank": 4, "ranked_options": ["D", "B", "C", "A"]}
{"case_id": "P017-Q2", "domain": "relationship", "answer": "C", "rank": 4, "ranked_options": ["D", "A", "B", "C"]}
{"case_id": "P017-Q3", "domain": "unknown", "answer": "C", "rank": 3, "ranked_options": ["D", "B", "C", "A"]}
{"case_id": "P017-Q4", "domain": "family", "answer": "C", "rank": 3, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P017-Q5", "domain": "unknown", "answer": "B", "rank": 2, "ranked_options": ["A", "B", "D", "C"]}
{"case_id": "P018-Q6", "domain": "study", "answer": "B", "rank": 4, "ranked_options": ["C", "A", "D", "B"]}
{"case_id": "P018-Q7", "domain": "relationship", "answer": "B", "rank": 3, "ranked_options": ["C", "D", "B", "A"]}
{"case_id": "P018-Q8", "domain": "unknown", "answer": "A", "rank": 3, "ranked_options": ["B", "C", "A", "D"]}
{"case_id": "P018-Q9", "domain": "unknown", "answer": "D", "rank": 3, "ranked_options": ["C", "A", "D", "B"]}
{"case_id": "P018-Q10", "domain": "family", "answer": "B", "rank": 1, "ranked_options": ["B", "D", "A", "C"]}
{"case_id": "P019-Q11", "domain": "family", "answer": "D", "rank": 3, "ranked_options": ["B", "A", "D", "C"]}
{"case_id": "P019-Q12", "domain": "career", "answer": "C", "rank": 1, "ranked_options": ["C", "D", "A", "B"]}
{"case_id": "P019-Q13", "domain": "relationship", "answer": "D", "rank": 2, "ranked_options": ["C", "D", "B", "A"]}
{"case_id": "P019-Q14", "domain": "career", "answer": "C", "rank": 2, "ranked_options": ["B", "C", "A", "D"]}
{"case_id": "P019-Q15", "domain": "unknown", "answer": "B", "rank": 1, "ranked_options": ["B", "C", "A", "D"]}
{"case_id": "P020-Q16", "domain": "career", "answer": "A", "rank": 2, "ranked_options": ["C", "A", "B", "D"]}
{"case_id": "P020-Q17", "domain": "unknown", "answer": "A", "rank": 3, "ranked_options": ["C", "B", "A", "D"]}
{"case_id": "P020-Q18", "domain": "relationship", "answer": "B", "rank": 2, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P020-Q19", "domain": "unknown", "answer": "A", "rank": 4, "ranked_options": ["B", "D", "C", "A"]}
{"case_id": "P020-Q20", "domain": "unknown", "answer": "D", "rank": 2, "ranked_options": ["A", "D", "C", "B"]}
{"case_id": "P021-Q21", "domain": "unknown", "answer": "A", "rank": 2, "ranked_options": ["C", "A", "B", "D"]}
{"case_id": "P021-Q22", "domain": "relationship", "answer": "B", "rank": 2, "ranked_options": ["C", "B", "A", "D"]}
{"case_id": "P021-Q23", "domain": "unknown", "answer": "B", "rank": 4, "ranked_options": ["D", "C", "A", "B"]}
{"case_id": "P021-Q24", "domain": "unknown", "answer": "C", "rank": 2, "ranked_options": ["D", "C", "B", "A"]}
{"case_id": "P021-Q25", "domain": "study", "answer": "B", "rank": 2, "ranked_options": ["A", "B", "D", "C"]}
{"case_id": "P022-Q26", "domain": "unknown", "answer": "A", "rank": 3, "ranked_options": ["D", "B", "A", "C"]}
{"case_id": "P022-Q27", "domain": "career", "answer": "D", "rank": 2, "ranked_options": ["C", "D", "A", "B"]}
{"case_id": "P022-Q28", "domain": "wealth", "answer": "D", "rank": 4, "ranked_options": ["B", "A", "C", "D"]}
{"case_id": "P022-Q29", "domain": "unknown", "answer": "C", "rank": 4, "ranked_options": ["D", "B", "A", "C"]}
{"case_id": "P022-Q30", "domain": "unknown", "answer": "B", "rank": 1, "ranked_options": ["B", "D", "A", "C"]}
{"case_id": "P023-Q31", "domain": "unknown", "answer": "D", "rank": 2, "ranked_options": ["C", "D", "B", "A"]}
{"case_id": "P023-Q32", "domain": "wealth", "answer": "C", "rank": 3, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P023-Q33", "domain": "unknown", "answer": "A", "rank": 1, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P023-Q34", "domain": "relationship", "answer": "C", "rank": 3, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P023-Q35", "domain": "relationship", "answer": "B", "rank": 2, "ranked_options": ["A", "B", "D", "C"]}
{"case_id": "P024-Q36", "domain": "family", "answer": "C", "rank": 4, "ranked_options": ["B", "A", "D", "C"]}
{"case_id": "P024-Q37", "domain": "relationship", "answer": "C", "rank": 4, "ranked_options": ["B", "D", "A", "C"]}
{"case_id": "P024-Q38", "domain": "career", "answer": "B", "rank": 3, "ranked_options": ["A", "D", "B", "C"]}
{"case_id": "P024-Q39", "domain": "career", "answer": "A", "rank": 1, "ranked_options": ["A", "D", "B", "C"]}
{"case_id": "P024-Q40", "domain": "unknown", "answer": "B", "rank": 3, "ranked_options": ["C", "D", "B", "A"]}
{"case_id": "P009-Q1", "domain": "unknown", "answer": "B", "rank": 3, "ranked_options": ["D", "A", "B", "C"]}
{"case_id": "P009-Q2", "domain": "unknown", "answer": "C", "rank": 2, "ranked_options": ["D", "C", "B", "A"]}
{"case_id": "P009-Q3", "domain": "unknown", "answer": "B", "rank": 2, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P009-Q4", "domain": "relationship", "answer": "A", "rank": 2, "ranked_options": ["C", "A", "D", "B"]}
{"case_id": "P009-Q5", "domain": "unknown", "answer": "D", "rank": 1, "ranked_options": ["D", "C", "A", "B"]}
{"case_id": "P010-Q6", "domain": "family", "answer": "A", "rank": 3, "ranked_options": ["D", "C", "A", "B"]}
{"case_id": "P010-Q7", "domain": "family", "answer": "B", "rank": 2, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P010-Q8", "domain": "relationship", "answer": "B", "rank": 3, "ranked_options": ["D", "A", "B", "C"]}
{"case_id": "P010-Q9", "domain": "unknown", "answer": "D", "rank": 4, "ranked_options": ["A", "C", "B", "D"]}
{"case_id": "P010-Q10", "domain": "unknown", "answer": "D", "rank": 2, "ranked_options": ["A", "D", "C", "B"]}
{"case_id": "P011-Q11", "domain": "relationship", "answer": "D", "rank": 4, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P011-Q12", "domain": "annual_fortune", "answer": "D", "rank": 1, "ranked_options": ["D", "A", "B", "C"]}
{"case_id": "P011-Q13", "domain": "wealth", "answer": "C", "rank": 2, "ranked_options": ["B", "C", "A", "D"]}
{"case_id": "P011-Q14", "domain": "relationship", "answer": "C", "rank": 4, "ranked_options": ["B", "D", "A", "C"]}
{"case_id": "P011-Q15", "domain": "career", "answer": "D", "rank": 1, "ranked_options": ["D", "B", "A", "C"]}
{"case_id": "P012-Q16", "domain": "unknown", "answer": "C", "rank": 3, "ranked_options": ["D", "A", "C", "B"]}
{"case_id": "P012-Q17", "domain": "study", "answer": "A", "rank": 3, "ranked_options": ["B", "C", "A", "D"]}
{"case_id": "P012-Q18", "domain": "relationship", "answer": "A", "rank": 1, "ranked_options": ["A", "C", "B", "D"]}
{"case_id": "P012-Q19", "domain": "unknown", "answer": "C", "rank": 2, "ranked_options": ["D", "C", "B", "A"]}
{"case_id": "P012-Q20", "domain": "health", "answer": "C", "rank": 4, "ranked_options": ["B", "D", "A", "C"]}
{"case_id": "P013-Q21", "domain": "unknown", "answer": "B", "rank": 1, "ranked_options": ["B", "C", "A", "D"]}
{"case_id": "P013-Q22", "domain": "unknown", "answer": "C", "rank": 1, "ranked_options": ["C", "B", "D", "A"]}
{"case_id": "P013-Q23", "domain": "relationship", "answer": "C", "rank": 3, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P013-Q24", "domain": "annual_fortune", "answer": "B", "rank": 2, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P013-Q25", "domain": "unknown", "answer": "B", "rank": 2, "ranked_options": ["C", "B", "A", "D"]}
{"case_id": "P014-Q26", "domain": "unknown", "answer": "C", "rank": 3, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P014-Q27", "domain": "unknown", "answer": "A", "rank": 1, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P014-Q28", "domain": "unknown", "answer": "C", "rank": 3, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P014-Q29", "domain": "wealth", "answer": "C", "rank": 3, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P014-Q30", "domain": "unknown", "answer": "D", "rank": 4, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P015-Q31", "domain": "wealth", "answer": "B", "rank": 4, "ranked_options": ["A", "D", "C", "B"]}
{"case_id": "P015-Q32", "domain": "study", "answer": "D", "rank": 4, "ranked_options": ["B", "A", "C", "D"]}
{"case_id": "P015-Q33", "domain": "relationship", "answer": "C", "rank": 4, "ranked_options": ["D", "A", "B", "C"]}
{"case_id": "P015-Q34", "domain": "unknown", "answer": "D", "rank": 4, "ranked_options": ["B", "C", "A", "D"]}
{"case_id": "P015-Q35", "domain": "unknown", "answer": "A", "rank": 4, "ranked_options": ["C", "D", "B", "A"]}
{"case_id": "P016-Q36", "domain": "relationship", "answer": "C", "rank": 3, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P016-Q37", "domain": "relationship", "answer": "C", "rank": 3, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "P016-Q38", "domain": "career", "answer": "B", "rank": 1, "ranked_options": ["B", "D", "C", "A"]}
{"case_id": "P016-Q39", "domain": "unknown", "answer": "B", "rank": 4, "ranked_options": ["A", "C", "D", "B"]}
{"case_id": "P016-Q40", "domain": "wealth", "answer": "D", "rank": 1, "ranked_options": ["D", "C", "A", "B"]}
{"case_id": "guangdong_female_19800824_P001-Q1", "domain": "unknown", "answer": "B", "rank": 4, "ranked_options": ["D", "C", "A", "B"]}
{"case_id": "guangdong_female_19800824_P001-Q2", "domain": "study", "answer": "B", "rank": 1, "ranked_options": ["B", "C", "A", "D"]}
{"case_id": "guangdong_female_19800824_P001-Q3", "domain": "career", "answer": "D", "rank": 4, "ranked_options": ["C", "B", "A", "D"]}
{"case_id": "guangdong_female_19800824_P001-Q4", "domain": "unknown", "answer": "C", "rank": 3, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "guangdong_female_19800824_P001-Q5", "domain": "relationship", "answer": "C", "rank": 3, "ranked_options": ["D", "B", "C", "A"]}
{"case_id": "chaozhou_male_19720108_P002-Q6", "domain": "unknown", "answer": "D", "rank": 2, "ranked_options": ["B", "D", "C", "A"]}
{"case_id": "chaozhou_male_19720108_P002-Q7", "domain": "relationship", "answer": "C", "rank": 2, "ranked_options": ["D", "C", "B", "A"]}
{"case_id": "chaozhou_male_19720108_P002-Q8", "domain": "career", "answer": "D", "rank": 3, "ranked_options": ["A", "B", "D", "C"]}
{"case_id": "chaozhou_male_19720108_P002-Q9", "domain": "family", "answer": "C", "rank": 3, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "chaozhou_male_19720108_P002-Q10", "domain": "unknown", "answer": "A", "rank": 4, "ranked_options": ["C", "D", "B", "A"]}
{"case_id": "male_19611230_P003-Q11", "domain": "unknown", "answer": "B", "rank": 3, "ranked_options": ["A", "D", "B", "C"]}
{"case_id": "male_19611230_P003-Q12", "domain": "relationship", "answer": "A", "rank": 1, "ranked_options": ["A", "D", "C", "B"]}
{"case_id": "male_19611230_P003-Q13", "domain": "career", "answer": "B", "rank": 1, "ranked_options": ["B", "D", "A", "C"]}
{"case_id": "male_19611230_P003-Q14", "domain": "unknown", "answer": "A", "rank": 4, "ranked_options": ["B", "C", "D", "A"]}
{"case_id": "male_19611230_P003-Q15", "domain": "unknown", "answer": "C", "rank": 4, "ranked_options": ["A", "D", "B", "C"]}
{"case_id": "female_19831028_P004-Q16", "domain": "relationship", "answer": "B", "rank": 1, "ranked_options": ["B", "A", "C", "D"]}
{"case_id": "female_19831028_P004-Q17", "domain": "relationship", "answer": "A", "rank": 1, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "female_19831028_P004-Q18", "domain": "relationship", "answer": "A", "rank": 4, "ranked_options": ["C", "B", "D", "A"]}
{"case_id": "female_19831028_P004-Q19", "domain": "relationship", "answer": "D", "rank": 4, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "female_19831028_P004-Q20", "domain": "relationship", "answer": "A", "rank": 1, "ranked_options": ["A", "B", "D", "C"]}
{"case_id": "male_19710412_P005-Q21", "domain": "relationship", "answer": "B", "rank": 2, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "male_19710412_P005-Q22", "domain": "relationship", "answer": "A", "rank": 2, "ranked_options": ["D", "A", "B", "C"]}
{"case_id": "male_19710412_P005-Q23", "domain": "career", "answer": "C", "rank": 2, "ranked_options": ["A", "C", "D", "B"]}
{"case_id": "male_19710412_P005-Q24", "domain": "unknown", "answer": "B", "rank": 2, "ranked_options": ["C", "B", "A", "D"]}
{"case_id": "male_19710412_P005-Q25", "domain": "health", "answer": "B", "rank": 3, "ranked_options": ["A", "D", "B", "C"]}
{"case_id": "female_19830326_P006-Q26", "domain": "relationship", "answer": "B", "rank": 1, "ranked_options": ["B", "D", "A", "C"]}
{"case_id": "female_19830326_P006-Q27", "domain": "relationship", "answer": "A", "rank": 3, "ranked_options": ["B", "D", "A", "C"]}
{"case_id": "female_19830326_P006-Q28", "domain": "relationship", "answer": "B", "rank": 4, "ranked_options": ["A", "C", "D", "B"]}
{"case_id": "female_19830326_P006-Q29", "domain": "unknown", "answer": "D", "rank": 2, "ranked_options": ["C", "D", "A", "B"]}
{"case_id": "female_19830326_P006-Q30", "domain": "unknown", "answer": "B", "rank": 4, "ranked_options": ["C", "D", "A", "B"]}
{"case_id": "female_19800921_P007-Q31", "domain": "study", "answer": "C", "rank": 4, "ranked_options": ["D", "A", "B", "C"]}
{"case_id": "female_19800921_P007-Q32", "domain": "relationship", "answer": "D", "rank": 1, "ranked_options": ["D", "C", "B", "A"]}
{"case_id": "female_19800921_P007-Q33", "domain": "unknown", "answer": "D", "rank": 4, "ranked_options": ["C", "B", "A", "D"]}
{"case_id": "female_19800921_P007-Q34", "domain": "annual_fortune", "answer": "D", "rank": 3, "ranked_options": ["B", "C", "D", "A"]}
{"case_id": "female_19800921_P007-Q35", "domain": "unknown", "answer": "D", "rank": 4, "ranked_options": ["A", "C", "B", "D"]}
{"case_id": "male_20070131_P008-Q36", "domain": "health", "answer": "B", "rank": 3, "ranked_options": ["D", "A", "B", "C"]}
{"case_id": "male_20070131_P008-Q37", "domain": "wealth", "answer": "C", "rank": 2, "ranked_options": ["D", "C", "A", "B"]}
{"case_id": "male_20070131_P008-Q38", "domain": "unknown", "answer": "A", "rank": 1, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "male_20070131_P008-Q39", "domain": "unknown", "answer": "D", "rank": 1, "ranked_options": ["D", "C", "B", "A"]}
{"case_id": "male_20070131_P008-Q40", "domain": "family", "answer": "C", "rank": 4, "ranked_options": ["D", "A", "B", "C"]}
{"case_id": "guangdong_female_19511114_P001-Q1", "domain": "unknown", "answer": "B", "rank": 4, "ranked_options": ["C", "D", "A", "B"]}
{"case_id": "guangdong_female_19511114_P001-Q2", "domain": "relationship", "answer": "D", "rank": 1, "ranked_options": ["D", "A", "B", "C"]}
{"case_id": "guangdong_female_19511114_P001-Q3", "domain": "career", "answer": "B", "rank": 4, "ranked_options": ["D", "A", "C", "B"]}
{"case_id": "guangdong_female_19511114_P001-Q4", "domain": "unknown", "answer": "A", "rank": 4, "ranked_options": ["C", "D", "B", "A"]}
{"case_id": "guangdong_female_19511114_P001-Q5", "domain": "unknown", "answer": "B", "rank": 2, "ranked_options": ["C", "B", "A", "D"]}
{"case_id": "hongkong_female_19870705_P002-Q6", "domain": "health", "answer": "D", "rank": 1, "ranked_options": ["D", "B", "C", "A"]}
{"case_id": "hongkong_female_19870705_P002-Q7", "domain": "career", "answer": "B", "rank": 1, "ranked_options": ["B", "D", "C", "A"]}
{"case_id": "hongkong_female_19870705_P002-Q8", "domain": "career", "answer": "D", "rank": 1, "ranked_options": ["D", "B", "A", "C"]}
{"case_id": "hongkong_female_19870705_P002-Q9", "domain": "relationship", "answer": "D", "rank": 2, "ranked_options": ["A", "D", "C", "B"]}
{"case_id": "hongkong_female_19870705_P002-Q10", "domain": "family", "answer": "B", "rank": 1, "ranked_options": ["B", "C", "A", "D"]}
{"case_id": "miyazaki_male_19830421_P003-Q11", "domain": "family", "answer": "B", "rank": 4, "ranked_options": ["D", "C", "A", "B"]}
{"case_id": "miyazaki_male_19830421_P003-Q12", "domain": "career", "answer": "B", "rank": 3, "ranked_options": ["A", "D", "B", "C"]}
{"case_id": "miyazaki_male_19830421_P003-Q13", "domain": "career", "answer": "D", "rank": 2, "ranked_options": ["A", "D", "C", "B"]}
{"case_id": "miyazaki_male_19830421_P003-Q14", "domain": "relationship", "answer": "C", "rank": 1, "ranked_options": ["C", "D", "A", "B"]}
{"case_id": "miyazaki_male_19830421_P003-Q15", "domain": "unknown", "answer": "A", "rank": 4, "ranked_options": ["B", "C", "D", "A"]}
{"case_id": "singapore_male_19930408_P004-Q16", "domain": "family", "answer": "C", "rank": 1, "ranked_options": ["C", "D", "A", "B"]}
{"case_id": "singapore_male_19930408_P004-Q17", "domain": "unknown", "answer": "D", "rank": 1, "ranked_options": ["D", "C", "B", "A"]}
{"case_id": "singapore_male_19930408_P004-Q18", "domain": "career", "answer": "B", "rank": 3, "ranked_options": ["C", "D", "B", "A"]}
{"case_id": "singapore_male_19930408_P004-Q19", "domain": "relationship", "answer": "A", "rank": 1, "ranked_options": ["A", "D", "B", "C"]}
{"case_id": "singapore_male_19930408_P004-Q20", "domain": "annual_fortune", "answer": "B", "rank": 2, "ranked_options": ["A", "B", "C", "D"]}
{"case_id": "malaysia_male_19880110_P005-Q21", "domain": "career", "answer": "D", "rank": 1, "ranked_options": ["D", "B", "C", "A"]}
{"case_id": "malaysia_male_19880110_P005-Q22", "domain": "unknown", "answer": "A", "rank": 3, "ranked_options": ["C", "B", "A", "D"]}
{"case_id": "malaysia_male_19880110_P005-Q23", "domain": "relationship", "answer": "D", "rank": 1, "ranked_options": ["D", "B", "A", "C"]}
{"case_id": "malaysia_male_19880110_P005-Q24", "domain": "relationship", "answer": "A", "rank": 1, "ranked_options": ["A", "C", "B", "D"]}
{"case_id": "malaysia_male_19880110_P005-Q25", "domain": "unknown", "answer": "B", "rank": 2, "ranked_options": ["D", "B", "C", "A"]}
{"case_id": "malaysia_male_19730824_P006-Q26", "domain": "unknown", "answer": "A", "rank": 1, "ranked_options": ["A", "D", "C", "B"]}
{"case_id": "malaysia_male_19730824_P006-Q27", "domain": "unknown", "answer": "B", "rank": 3, "ranked_options": ["C", "A", "B", "D"]}
{"case_id": "malaysia_male_19730824_P006-Q28", "domain": "annual_fortune", "answer": "B", "rank": 3, "ranked_options": ["C", "D", "B", "A"]}
{"case_id": "malaysia_male_19730824_P006-Q29", "domain": "unknown", "answer": "D", "rank": 2, "ranked_options": ["A", "D", "C", "B"]}
{"case_id": "malaysia_male_19730824_P006-Q30", "domain": "health", "answer": "C", "rank": 1, "ranked_options": ["C", "A", "B", "D"]}
{"case_id": "taiwan_female_19880215_P007-Q31", "domain": "family", "answer": "A", "rank": 1, "ranked_options": ["A", "D", "C", "B"]}
{"case_id": "taiwan_female_19880215_P007-Q32", "domain": "unknown", "answer": "C", "rank": 2, "ranked_options": ["B", "C", "D", "A"]}
{"case_id": "taiwan_female_19880215_P007-Q33", "domain": "relationship", "answer": "B", "rank": 1, "ranked_options": ["B", "D", "C", "A"]}
{"case_id": "taiwan_female_19880215_P007-Q34", "domain": "unknown", "answer": "D", "rank": 4, "ranked_options": ["C", "A", "B", "D"]}
{"case_id": "taiwan_female_19880215_P007-Q35", "domain": "unknown", "answer": "B", "rank": 2, "ranked_options": ["C", "B", "D", "A"]}
{"case_id": "beijing_male_19700722_P008-Q36", "domain": "study", "answer": "C", "rank": 1, "ranked_options": ["C", "B", "D", "A"]}
{"case_id": "beijing_male_19700722_P008-Q37", "domain": "career", "answer": "A", "rank": 3, "ranked_options": ["C", "B", "A", "D"]}
{"case_id": "beijing_male_19700722_P008-Q38", "domain": "career", "answer": "D", "rank": 2, "ranked_options": ["A", "D", "C", "B"]}
{"case_id": "beijing_male_19700722_P008-Q39", "domain": "health", "answer": "C", "rank": 3, "ranked_options": ["A", "D", "C", "B"]}
{"case_id": "beijing_male_19700722_P008-Q40", "domain": "unknown", "answer": "A", "rank": 1, "ranked_options": ["A", "D", "B", "C"]}
```

### 7.6 归档限制（未闭合）

1. **旧源码不可归档**：裁定 §4.1 已判「旧源码未完整归档认证」，r193 复核自身的 `codex-review-20261103-r193/eval_reproduce.py` 反演 e261 diff 也失败（其 `eval-review.json` 记 `old_reconstruction_failure`）。因此本文件只能固定**当前**源码 + 数据身份 + 逐例输出；「新旧源码对照重算」缺可信旧字节，未做、不补猜。
2. **独立 evidence 目录未落地**：task-6 写范围只含本文件，故 7.1–7.5 以文档内联方式固定（含逐例 JSONL 与全部 sha256），未在 `evidence/` 下新建 JSON/目录。若需字节级归档（原样 JSON 文件、语料快照副本），需另给写范围。
3. 本轮为 `option_grounded` 单臂；hybrid/dense 不可测（依赖未装），不声称 dense 生效、不以单模式证明另一模式。
