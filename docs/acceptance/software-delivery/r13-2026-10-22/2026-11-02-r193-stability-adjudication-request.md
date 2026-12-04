# R193 稳定性裁定请求：S9 两个未闭合子句与 S10-3 口径（T1–T3）

- 日期：2026-11-02（Asia/Shanghai）
- 请求人：软件交付 harness 代理（lead）
- 关联裁定：[Round 168–181](2026-11-02-codex-r181-adjudication.md) §3（S 判据必须逐子句落到断言）
- 关联证据：**e238**（`evidence/e238-stability-obligation-supplement.json`、`evidence/e238-raw/`）、e236（映射表首版）、e237（R-17 原型）
- 关联文件：`stability-obligation-assertion-map.md`（权威映射）、`quality-gates.md`（Q5 与 S1–S10 行）
- 性质：**仅请求裁定**。除下文「已执行」的 1 处校验器修复外，未改其它产品行为、未改既有测试语义、未迁移/清残、未提交 Git、未调用真实付费模型。

## 1. 事实基线（已留证）

1. r181 §3 要求重做 S1–S10 义务→断言映射。首版映射 41 子句 = 27C/9P/5G（e236）。
2. 本轮按映射表「下一步」表补完 7 批（真进程、跨年、A–E），映射表就地更新为 **66 行子句 = 64C / 1P / 1G**。全量稳定性基线 `72 passed / 61.54s / exit 0`（e238）。
3. 补测中定位并**已修复**一处真实产品缺陷：`analysis_validator.py:35-37` 旺衰词表缺「身强」，而 `auto_analyzer.py:60-63` 实际产出 grade=「身强」→ 该 grade 下正文写「身弱」不触发 `base_judgment_flip`，错误候选被发布。修复后回归用例 `tests/test_stability_s9_semantic.py::test_s9_wangshuai_flip_detected_for_shen_qiang_base` 锁定拒绝行为（原为「缺口护栏」，本轮改为断言拒绝）。
4. 剩余未闭合只有 2 个子句（S9-2 语义支撑、S9-3 无证据不下确定结论），**都不是再补测试能闭合**，需产品行为改造；另 1 个口径问题（S10-3）。

## 2. T1：S9-3「不得无证据输出确定结论」当前不成立

- 现状断言：`tests/test_stability_s9_semantic.py::test_s9_missing_retrieval_evidence_still_publishes_deterministic_conclusion:220`（empty/failed 参数化）断言 **缺陷现状**——零引用、零不确定措辞的确定判断仍 `published`，正文不改写，唯一痕迹是 `degraded`（`知识检索为空`/`知识检索失败`）与 `knowledge_retrieval.state`。
- 根因：`validate_candidate` 只收到 evidence 列表，**拿不到 `retrieval.state`**；档案状态机没有 `uncertain` 终态。
- 闭合需要：把 retrieval.state 接入校验作为阻断/降级条件，或给档案加可区分 `uncertain` 终态。会推翻 `tests/test_stability_s9_states.py` 现有「empty/failed 仍 published」断言（`:141`/`:153`），属于产品行为变更。

## 3. T2：S9-2「引用真实但语义不支持」无任何检查

- 现状断言：`tests/test_stability_s9_semantic.py::test_s9_gap_real_but_irrelevant_citation_does_not_block_publish:288` 断言 **缺陷现状**——引用 id 与引文都真实、但引文内容与判断无关时仍发布。
- 根因：`analysis_validator.py` 对引用只有三类检查（id 在证据集 `unknown_citation`、引文逐字包含 `citation_misquote`、结论与预分析相反 `base_judgment_flip`），`grep -n "support|语义" analysis_validator.py` 零命中，无 claim↔evidence 支撑关系模型。
- 闭合需要：产品补「每条结论绑定能推出它的证据」的支撑关系（拒或降 uncertain），属设计与实现级改造。

## 4. T3：S10-3「PDF 正文与档案一致」口径

- 现状：PDF 正文来源是档案冻结的 `structured_json['local_analysis']` + `chart_version` 命盘；聊天 `narrative_text` 按产品设计**不进** PDF。
- 本轮已断言（`tests/test_stability_s10_export.py:275-311`）：同档两次导出 pypdf 抽文本逐字相等；报告全部 `## ` 标题出现在 PDF；冻结结论 `pattern.name`/`verdict`/`wangshuai.total` 出现在正文；封面 meta 绑定 `archive_id` 末 8 位/`命盘 v1`/`状态 published`；显式断言 `narrative_text` 不在 PDF。按「与档案冻结数据一致」口径判 C。
- 待裁定：若审核方要求字面「PDF 正文 == 聊天 narrative_text」，则需产品改造 PDF 渲染来源；否则维持当前口径并将该解释写入验收口径。

## 5. 请求裁定的选项（互斥，请裁定人选择或另授；也可只裁 T3 口径、把 T1/T2 排期）

- **选项 A（最小闭合，仅 T1）**：授权把 `retrieval.state` 传入 `validate_candidate`：state=empty/failed 时若无任何证据支撑则阻断（或降 uncertain），并允许相应修改 `tests/test_stability_s9_states.py` 的两条「仍 published」断言 + 新增拒绝/uncertain 断言。T2 维持缺口登记。
- **选项 B（A + T2 支撑关系）**：在 A 基础上补 claim↔evidence 支撑关系模型（设计文档 → 实现 → 回归），使「引用真实但语义不支持」被拒或降 uncertain。工作量最大，但能闭合 S9 全部子句。
- **选项 C（维持现状）**：S9 记「部分（8C/1P/1G）」长期挂账，Q5 不判通过，不再投入；只裁 T3 口径。
- 各选项均不涉及付费模型调用、生产数据替换、清残删除、正式再冻结或 Git 操作。若选 A/B，还需明确：是否允许为新增 `uncertain` 终态修改既有 s9_states 断言，以及是否接受「无证据→阻断」导致的历史档案回溯行为差异（仅影响新生成，不重算既有 published）。

## 6. 未决项与下一步

1. 待裁定 T1/T2/T3；裁定前 S9 不得按「已验证」登记、Q5 不得判「通过」。
2. 与稳定性无关的既定待审项（R-17 生产迁移、清残、付费诊断批、Git 提交）继续维持 r181 §4–§6 结论，不在本请求范围内。
3. 收到裁定后：按裁定实施 → 重跑全量稳定性基线 → 更新映射表/quality-gates/status → 登记新证据 → 提交独立审核。

## 7. T4（同日追补）：Q2 规模在现有语料内不可达，需裁定数据来源

- 实测（e239，`evidence/e239-q2-holdout-availability.json`）：200 题开发集仅 41 位命主；仓库全部 `benchmark/datasets/*.jsonl` 合并去重 **111 位独立命主**，剔除开发集后剩 **70 位**。Q2 要求「≥200 独立命盘」在现有数据内**不可能满足**。
- **事实补充（e263，2026-11-03 只读实测）**：按协议口径（3-gram Jaccard≥0.8、仅同命主内比较）跑全部 17 个数据集——并集 5,196 例 / **111 位命主**，内容去重后命主数仍为 111（去重只减重复题面）；跨文件重复题对 17,422 对（各文件互为同一批命主的切分），单文件内部也有冗余（`baziqa_contest8_2021_2025.jsonl` 688 例含 172 对重复，去重后约 516 题）。→ **不能靠拆题/切分补足规模，缺口是命主数（111，剔除开发集剩 70）**。
- 协议草案已写 `q2-holdout-protocol.md`（命主级隔离、内容去重、双人标注+仲裁、预注册阈值、指标分开报告），但执行需要：①新语料来源授权；②真实专业标注人；③真实模型评测的付费授权。
- 请求裁定：新语料走哪条路径（A 扩充官方题库采购 / B 自建专家标注 / C 合作方数据），预算与合规边界；未获授权前不采集、不采购、不付费、不由 AI 补位。
- **事实更正（e310，2026-11-04 只读盘点）**：上面「缺 130 独立命盘」把两种短缺混成一种。实测本地可出完整盘的**独立身份并集 4,326 位**（`benchmark/datasets` 111 + `tests/case_db.json` 4,128 + `data/cases_real_db.json` 97〔另 99 位时辰未知已排除〕+ `data/celebrity_cases.json` 64；与 datasets 不重叠的候选 **4,215 位**）。Q2 需要的是「200 位命盘的**专业核心判断参考**」，这是标注产能问题而非语料采购问题——因此 **B（自建专家标注）可直接用本地候选池起步**，A（采购）只在需要现成官方金标时才必要。标注前的筛选（哪些身份值得考）与独立性核查仍未做，见 `proposals/q2-extra-identity-pool.json` 与 `evidence/e310-q2-identity-supply.json`。

## 8. T5（同日追补）：Q2 评测合同已固定，但 I1–I9 实现缺口是否授权修复

- 合同与 fixture 已交付（e240，`q2-eval-contract.md`、`tests/test_q2_eval_contract.py`，6 passed + 1 strict xfailed）。核心结论：当前排序键是 `源分 + option_score`（`case_index.py:873`），RRF 分只记录不排序；A95/B24/C36/D45 是投票结果，不是位置偏置实验。
- 待修实现缺口（按对结论影响排序）：**I1** 空选项正文仍产出证据并计入覆盖（`case_index.py:910-912,976` + `run_benchmark.py:538`）；**I2** 跨选项来源去重遍历顺序依赖选项排列，排列改变证据分配（`case_index.py:961-975`，strict xfail 钉住）；**I3** 渲染按位置取正文、按字母取证据导致错配/双标签（`rag_prompt_builder.py:125-135`）；**I4** 重标号不认空格前缀（`benchmark/runners/shuffle_options.py:9-14`）；**I5–I9**（生产基准未启用 hybrid、off-3 误判 parser 失败、score 贡献不可拆、空 expected 记满覆盖、投票无 tie-break）。
- **状态更新（2026-11-03，e261）**：经复核 r181 §2.3 第 2/3 条（「统一…空值/同分/重标号/排列合同」「先修实现或报告合同，固定同一输入重算归档」）已授权此类零外呼修复，**I1/I2/I4/I8 已修完并同输入重算归档**（56/200→60/200，McNemar p=0.5966，不宣称变准；覆盖率因 200/200 无金标而不可测）。故以下选项**收窄为剩余 I3/I5/I6/I7/I9**（I3 改产品提示渲染、I6 改 off-3 解析、I5 决定 hybrid 是否属评测面、I7/I9 属字段可拆性与同分口径）。
- **修复会改变证据分配与离线指标数值**，属于评测行为改造，不是纯测试补充。请求裁定（针对剩余项）：
  - **选项 A**：授权修 I1–I4（合同违约、可解释为缺陷修复），在隔离 fixture + 既有 xfail 转正下验证，然后**同批用同一 200 题诊断集重算**并如实报告变化，不宣称 Q2 改善。
  - **选项 B**：只授权修 I1/I3/I4（不影响排序证据分配的两项 + 空选项覆盖），I2/I5–I9 维持缺口登记。
  - **选项 C**：全部不修，仅把 I/R 缺口写入 Q2 口径与审核材料，等 Q2 数据来源（T4）解决后随新语料与新基准一并整改。
- 各选项均不含付费模型调用；重算仅用现有离线/本地路径。若选 A/B，需明确「允许改动 `case_index.py`/`rag_prompt_builder.py`/`shuffle_options.py`/`run_benchmark.py` 的评测行为」以及「允许把 e226 等历史手算/指标标注为口径作废而非数据篡改」。

## 9. T6（同日追补）：R-18 章名修正候选已只读核证，是否授权应用数据补丁

- 依据 r181 §7「允许只读候选核证及检查器修正」，已完成（e241）：
  1. **检查器修正**（`scripts/check_citation_integrity.py`，未跟踪文件）：规则侧 `source_chapter` 与文件侧一样剥数字前缀，解决 r181 指出的 `114_` 前缀不可解析；`chapter_mismatch_but_in_book` 改为只在章级定位失败时累计，消除已正确匹配被重复计数。
  2. **13 条修正候选全部成立**：目标章文件存在、原文在目标章、声明章文件内**没有**该原文（当时判为真错标）——**e290 更正**：其中 12 条其实是「章名正确、`raw_113_四月丙火.txt` 混装了五月丙火正文」，仅 `qtbj_015_008` 一条属规则来源与正文真不一致；详见 `q3-locator-layer-findings.md`；e201 的 proposed_chapter 正确，问题只在检查器口径。
  3. **4 条总论映射**：实测覆盖 **116** 条规则（e201 记 114，差 2，以实测为准），映射目标章均能字面命中。
  4. **e201 缺口新发现**：14 条 `qtbj_095_*` 声明「正二月戊土」，原文实际在 `raw_138_三春戊土.txt`，e201 未覆盖；补 1 条假设映射后投影章级有效率 **99.22% → 99.83%**，不再有 mismatch/unresolved，仅余 4 条真实多章通用句。
  5. **补丁已备，可直接应用（e265，未应用）**：`proposals/r18-chapter-mapping-patch.json`（人读版 `proposals/r18-chapter-mapping-patch.md`），复核脚本 `evidence/e265-raw/verify-13-corrections.py`、`verify-aliases.py`。A 段 13 条规则级 `source_chapter` 修正，逐条独立复核 **13/13**（原文在建议目标章文件、且不在声明章文件）；B 段 5 条章级别名（三春甲木→raw_095、三秋甲木→raw_098、三春乙木→raw_101、三夏乙木→raw_103、正二月戊土→raw_138），覆盖 **130** 条规则，逐字命中 27/27、32/32、32/32、25/25、14/14，目标文件全部存在。应用后须重跑 `check_citation_integrity.py`：预期 `chapter_mismatch` 13→0、章级有效率 →99.83%、`literal_missing` 仍 0。当前 `all_rules.json` sha256 `894901a1a6e9095d7201245fbe4231b94c4e09d36aea372ff9090c26502c5007`（906,027 B）**未变**。
- **未做**：未改 `all_rules.json`、未重生成 rules、未重跑 phase8、未改任何被跟踪数据。
  - 6. **扩展候选：紫平真诠 156 条章名可反推（e266，未应用）**：该册章文件为 `raw_01.txt…raw_58.txt`（不含章名），检查器按名解析必然失败。按原文逐字命中反推：20 个章名唯一确定（**155** 条规则）、1 个章名歧义（「三十九、论偏官」1 条，`raw_36/83/84/92` 同分）。另发现两处结构问题：`chapter_list.txt` 行号 ≠ 章名自身编号（第 45 行=「一、论干支」）；章名重号（「三十九、论偏官」与「三十九、论偏官格」并存）。提案 `proposals/r18-zipingzhenquan-chapter-aliases.json`；应用后该册 `chapter_ok` 0→155、Q3「章名未解析」442→287。**歧义 1 条需人工指定**，本项属 R-18 扩展、另需授权。
  - 7. **空章文件实测（e268）**：穷通宝鉴 115 个章文件中有 4 个为 **0 字节**（`raw_096_三春甲木.txt`、`raw_099_三秋甲木.txt`、`raw_102_三春乙木.txt`、`raw_104_三夏乙木.txt`），其余三册各 0 个。这 4 章声明的 **116 条**规则原文 **100%** 落在对应「总论」文件中（27/27、32/32、32/32、25/25）→ B 段别名方向由数据形态决定、不是猜测；同时暴露「蒸馏未填充专用章文件」的数据缺口，不影响逐字比对结论（逐字比对仍 100%）。
- 请求裁定（数据补丁授权）：
  - **选项 A**：授权应用「13 条章名修正 + 4 条总论映射（116 条实测）+ 1 条戊土映射（14 条）」，即直接执行 `proposals/r18-chapter-mapping-patch.json`，同步重生成 qiongtongbaojian rules 并重跑引文检查器，允许 tracked 数据文件变更（须在补丁前后留 sha256 与逐条 diff）。
  - **选项 B**：只授权应用 13 条修正（真错标），总论映射与戊土映射延后（映射属编次口径，需版本学确认，见 R-20）。
  - **选项 C**：全部延后，维持 R-18 open，仅保留检查器修正与 e241 只读核证结论。
- 若选 A/B，需要明确是否接受「章级指标变化会影响 e196/e202 历史口径」，以及是否允许修改被跟踪数据 `knowledge_base/classic_texts/qiongtongbaojian/all_rules.json`（当前仓库规则：不得改被跟踪数据产物）。

**补充（e290，2026-11-03，只读定位层）**：已按裁定「只在定位层完善有来源身份的定位候选」落地 `proposals/q3-locator-candidates.json`——13 条 locator 全部带文件 SHA256/行号/规范化偏移/上文子标题；其中 **12 条是声明「五月丙火」的规则落在 `raw_113_四月丙火.txt` 的「五月丙火：」子标题下**，1 条（`qtbj_015_008`）落在 `raw_114_五月丙火.txt`；4 条 multi、322 条章名不可解析也有位置证据。同时发现语料切章缺陷（raw_113 混装两章、raw_114 仅 395 B 尾部、raw_109 缺该句）→ 新增 **R-26**。据此确认：原 13 条「改章名」提案方向错误（章名多为正确、错在切章），请求 T6 按位置证据人工裁决，不做整批改写。

## 10. T7（同日追补）：P8 冻结件与当前引擎/KB 内容漂移，是否授权再冻结

- 依据：全量套件第三次复跑（e242，`evidence/e242-fullsuite-rebaseline-and-env-leak.json`）为 **4 failed / 3033 passed / 11 errors（620.90s，exit 1）**，4 failed 与 e195 完全相同，全部是 `tests/test_phase8_marriage_capability.py` 的 P8 冻结链用例（R-04/R-05「冻结链待再冻结授权」）。
- Round 193 只读重生成核证（`evidence/e242-raw/r04_r05_drift_report.json`、`diagnose_r04_r05_drift.py`）定位到两处独立漂移：
  1. **计算引擎漂移**：`docs/phase8/marriage-capability/computability_probe.json` 首个差异在 index 1218；`mingli_ftb_0002#k2` 的 `days_to_junction` 冻结值 10.33 → 当前 8.23，起运年龄 3 → 2、years 1977-1986 → 1976-1985。根因是本次交付早已改写的起运/交运计算：`bazi_calculator.py` 新增 `_find_jie_junction` / `_solar_term_jd`，用 `solar_terms.json` 精确节气替代近似公式（C16 改进），P8 冻结件仍按旧引擎。
  2. **KB 内容漂移**：`docs/phase8/marriage-capability/kb_equivalence.json` 首个差异在 index 1128；`mingli_ftb_0026#k1#q2`（search_gejue，婚姻/姻缘）`source_hits` 1 → 2、ids/order/content_equal 全 false。根因是实时 `knowledge-base/bazi_kb.db`（untracked 生成物）与 tracked `kb_snapshot.db` 的 gejue 行分类不同：两库 id 集合一致（976 行），但存在同 id 不同 category（例 `hydj_006` 实时库为「婚姻」并被「姻缘」命中）。
- **未做**：未修改任何 tracked 冻结件（`computability_probe.json`、`kb_equivalence.json`、`kb_snapshot.db` 等）、未重跑 P8 生成链、未把 4 个失败改判通过、未回退引擎改动。
- 请求裁定（再冻结/回退口径）：
  - **选项 A**：授权**再冻结**——允许按当前引擎与 KB 重新生成 `docs/phase8/marriage-capability/` 下 tracked 冻结件并重跑 P8/S8 验收，同时明确旧 F 矩阵/P8 证据作废、需重新出具；冻结件须固定新身份（`CALC_VERSION`、KB 生成脚本 sha、`bazi_kb.db` sha256）。**代价**：旧证据失效、需重跑，且接受 AB 股「改引擎即改验收件」的开销。
  - **选项 B**：**不回写**冻结件——把 4 个用例在 Q7/P8 口径中登记为「历史冻结件 vs 当前引擎的已知漂移」，`quality-gates` 不宣称 P8 全绿；P8/S8 验收声明降级，等最终交付前再决定是否再冻结。
  - **选项 C**：先补**等价性验证**再决定——把 C16 节气/起运改动的「新旧引擎差异集」写成独立对照报告（零费用、只读），确认差异面是否仅限于起运/交运类字段；确认后再选 A 或 B。若差异面超出预期，需评估回退 `bazi_calculator.py` 的起运改动。
- 各选项均零外呼、零付费；涉及 tracked 文件变更（A）属再冻结授权范围，未获授权前不得执行。
- **选项 C 已执行（e267，2026-11-03，零费用只读）**：按当前引擎/KB 重生成两个冻结件并做字段级 diff（不是首字节 diff）：
  1. **引擎侧差异面确认仅限起运/交运**：computability 58 项中 19 项不同、**全部是 `dayun`**；大运干支序列 **0 处变化**，只有 `days_to_junction`（−2.12~+1.11 天）、`starting_age`（≤0.7 岁）、`start_age/end_age/years`（5 条跨桶）变化；流年 19 + 四化 19 + 其他 1 **共 39 项逐字节一致**。→ 选项 C 的判据成立，引擎侧再冻结属可解释的时序精化，风险低。
  2. **KB 侧不是正文漂移，而是分类代际差**：gejue 表两库均 976 行、id 集合与正文**完全相同**，但 **29 行 category 不同**——`流年→大运流年诀` 11 行、`婚姻→婚姻断诀` 10 行、`疾病→寿元疾厄诀` 8 行；冻结快照用的是细分后的**新**分类名，live 产品库 `knowledge-base/bazi_kb.db` 仍是**旧**分类名（另有 `wuyun_liuqi/yangzhai/ziwei_patterns` 三张新产品表）。连带 59 条等价查询中 6 条不等价：4 条按「婚姻断诀」过滤 → live 0 命中、2 条按「婚姻」过滤 → live 命中变多；快照侧命中数与冻结值逐条一致（1/0/1/1/2/1），差异出在 live 库。
  3. **直接后果**：不能「整包再冻结」——KB 侧若照 live 冻结，等于把**旧分类标签**固化成新基线；若照 snapshot 冻结，则产品库与验收基线分类不一致。故建议 **T7 拆两步**：①引擎侧按当前实现再冻结（低风险，差异已定性）；②KB 侧先定分类代际（重生成产品库 `bazi_kb.db` 属产品数据变更，需单独授权）再冻结。两步本轮均未执行。
- **决策包（e321，2026-11-04，零费用只读汇总）**：`proposals/t7-v2-decision-packet.json` / `.md`（schema `t7-v2-decision-packet@1`、status `decision_support_not_frozen`）。19 项差异逐条给出 frozen/current 对照（`days_to_junction`、`starting_age(_exact)`、首运 `start_age/end_age/years`、干支），并显式确认 **19 项干支全部相同**；KB 侧列 29 行分类差与 6 条不等价查询；另列「再冻结会改变/作废什么」（`computability_probe.json` 的 dayun 时序字段、P8 四个用例期望值、旧 F 矩阵与 P8 证据包），以及三选：
  - **T7-A1**：仅引擎侧再冻结（KB 不动）——风险低，但需批准一次再冻结并允许按新基线重写 P8 期望值、重跑 F 矩阵；
  - **T7-A2**：两侧同时再冻结——会把未裁决的分类代际固化，风险高；
  - **T7-B**：不回写，只把 4 个失败登记为已知漂移（或改 xfail + 写明原因）——交付物仍带 4 个失败用例，需在验收材料中承认。
  建议 **T7-A1 + 单独裁决 KB 分类代际**。请在三者中择一。


## 11. T8（同日追补）：交付载荷新鲜度门禁 FAIL（R-16 复发），重建时点需裁定

- 依据：`evidence/e246-verification-entries-and-freshness.json`（含 `e246-raw/release-manifest-check.log`）。
- 事实：`scripts/verify_release_manifest.py` → **exit 1 FAIL**：
  - `[FAIL] 载荷早于运行时源码（R-16）：dist/XuanJiZi/XuanJiZi.exe 构建于 2026-10-31 16:51:08，但 analysis_validator.py 修改于 2026-11-02 11:51:22；请重建载荷`
  - 载荷 mtime `2026-10-31T16:51:08.530640`，`analysis_validator.py` mtime `2026-11-02T11:51:22.303823`。
- 根因：e238 的 S9 身强词表产品修复（`analysis_validator.py:35-37`）发生在 r124 载荷构建之后；不是构建脚本缺陷。R-16 曾在 r92（e152）关闭，本轮因运行时源码再次变更而**复发**，属既有"改运行时源码须重建载荷"约定的执行缺口。
- 影响：交付身份 r124 与当前工作树不再一致；§11 判据 4「证据绑定同一最终版本」由「部分满足」退回**不满足**；`quality-gates.md` Q8 与 `goal-11-deliverable-matrix.md` 第 1 行已如实标注。
- **未做**：未重建载荷、未改 `dist/`、未重跑冻结电池（11/11）与安装循环（4/4）。
- 为何不立即重建：T1/T2/T5 若获授权会再次改动运行时（`analysis_validator.py`、`rag_prompt_builder.py`、`case_index.py` 等），现在重建会被立即作废，并浪费一次冻结电池与安装循环。
- 请求裁定（重建时点，互斥）：
  - **选项 A**：**立即重建**——按当前工作树重建载荷与双安装器，重跑冻结电池 11/11、noreg 安装循环 4/4、发布清单校验，刷新 r125 身份与 SHA（会消耗一次完整构建，若随后 T1/T2/T5 获批需再建一次）。
  - **选项 B**：**等 T1/T2/T5 裁定后一次性重建**（推荐）——先把待裁项收口，再统一重建与复验，避免两次构建与两次冻结电池；期间交付身份保持 r124 并明示"不新鲜"。
  - **选项 C**：**暂不重建也不宣称通过**——维持 R-16 open，等用户最终验收前再决定；矩阵判据 4 持续不满足。
- 各选项均零外呼、零付费、不改被跟踪数据；重建本身不涉及 Git 提交（仍须单独授权）。

## 12. T9（同日追补）：MCP 与 API 的出生年份域不一致，超界年份静默出盘

- 事实（e255，2026-11-02 16:12 实测，临时库、零外呼）：
  - `POST /api/chart` 对年份 1800/1899/2101/2200、2 月 30 日、13 月、32 日、24 时、60 分一律 **422**，全过程 `charts` 表 **0 行**；`hour_unknown=true` 返回 422 `detail.code='hour_unknown'` 并指向 `/api/chart/candidates`；候选接口返回 **13** 个时辰窗口与未定性声明、不落库。
  - `MCP bazi_paipan(1800, 6, 15)` **静默返回完整命盘**（年柱 庚申，`birth_info.year=1800`），返回体**没有** warning/warnings/error/degraded 任何降级信号。
  - 文档口径：`api_server.py:277` `year ge=1900 le=2100`；`scripts/generate_solar_terms.py:33` 出生年份支持域 1900–2100（表额外生成 1899/2101 作起运缓冲）。
- 为何是「口径决策」而非纯缺陷：库层 `compute_chart` 设计上可算 1900 年前——准确性套件 `tests/generate_suite.py:64-65,76-78` 就包含 1866–1898 出生的历史人物（孙中山 1866、居里夫人 1867、爱因斯坦 1879、鲁迅 1881、蒋介石 1887、毛泽东 1893、周恩来 1898）。因此「MCP 是否与 API 同域拒绝」会改变 MCP 的产品能力边界，不是单纯补校验。
- 请求裁定（互斥）：
  - **选项 A**：**与 API 对齐**——`mcp_server._calc_chart` 增加 1900–2100 校验，超界抛 `ValueError` 并给可机读提示（MCP 不再能排 1900 年前历史人物）。
  - **选项 B**：**显式降级而非拒绝**——超界仍出盘，但在返回体加 `accuracy_domain`/`degraded` 字段说明「超出 1900–2100 支持域，节气可能不精确」（需前端/PDF 展示配合，改的是产品输出合同）。
  - **选项 C**：**不动产品**，只在用户文档与 MCP 工具说明写明「API 支持域 1900–2100、MCP 未设域校验」，并把该差异登记为已知限制（当前 strict xfail 用例保留）。
- 影响与代价：A/B 均改产品运行时代码（A 改 1 处 + 测试转正；B 改返回合同 + 前端展示 + 可能触发 T8 重建）；C 零改动但交付面继续不一致。三者都零外呼、零付费。
- 相关证据与用例：`evidence/e255-q1-input-domain-guards.json`、`tests/test_q1_input_domain_guards.py`（4 passed + 1 strict xfailed）。

## 13. T10（2026-11-03 追补）：验收台账全部未入版本控制

- 事实：`git ls-files docs/acceptance` = **0**；`docs/acceptance/**` 未被 `.gitignore` 忽略，只是从未 `git add`。该目录承载 `evidence-index.json`（现 259 条证据）、`status.md`、`decisions.md`、全部裁定与门禁记录、`evidence/eNNN*` 原始日志。
- 风险：这些是独立审核与最终验收的唯一可追溯材料；不提交意味着换机器/清理工作树即丢失，且审核方无法用 `git log` 核对「何时留下了哪份证据」。当前 `git status` 为 704 未跟踪 + 57 已修改。
- 请求裁定（提交与推送须用户明示授权，AI 不得自行提交）：
  - **选项 A**：现在把验收台账（`docs/acceptance/**`）连同本轮测试与文档改动单独提交一次，产品修复另起提交；提交信息写清证据编号。
  - **选项 B**：等 T1–T9 定案后，把产品修复 + 测试 + 台账一次提交（历史更整齐，但期间台账仍裸在工作树）。
  - **选项 C**：不提交，仅保留工作树与离线证据包（则需接受「台账无版本历史」这一缺陷，并在最终验收材料里如实写明）。

## 14. T11（2026-11-03 追补）：修订版档案缺检索证据快照（R-24）

- 事实（e274，2026-11-03 实测，临时库、零外呼）：同一条命盘的 baseline 聊天档案 `evidence_json` 含
  `{kind:'knowledge_retrieval', state:'ok', count:…}`；对该档案发布修订版（新增咨询事实）后，修订版
  `evidence_json` **只有** `rule_set`，**没有** `knowledge_retrieval`。
- 机制：修订发布走 `_publish_revision_archive`（`api_server.py:2079`）→ `_publish_archive`（`api_server.py:1877`）
  时未传 `retrieval`，因此 `_archive_evidence()` 只追加 rule_set；`_archive_degraded()`（`api_server.py:1440`）
  对修订版恒返回空串，评审只读修订版时看不到检索状态。
- 影响：S9-1「检索随档案冻结（即使命中空）」对修订版档案不成立；映射表已把该子句记为 **S9-1b = P（R-24）**。
- 请求裁定（互斥）：
  - **选项 A**：修订发布时**继承 baseline 的 `knowledge_retrieval` 快照**（原样复制 state/count/query/evidence_sha256），
    并在其中追加 `inherited_from: <baseline_archive_id>`；零外呼，改 `_publish_revision_archive` 1 处 + 测试转正。
  - **选项 B**：写入 `{kind:'knowledge_retrieval', state:'reused_from', source_archive_id:…}`，
    语义更诚实（修订未重新检索），但下游展示/汇总需识别新 state。
  - **选项 C**：不改产品，仅在文档写明「修订版不含检索快照，检索依据回看 baseline 档案」，
    并把 S9-1b 保持 P 计入未达标项。
- 代价：A/B 都改产品运行时代码（B 还需前端/PDF 展示配合），且与 T8 重建时机相关；三者零外呼。
- 相关证据与用例：`evidence/e274-q5-core-content-consistency.json`、
  `tests/test_q5_core_content_consistency.py::test_revision_with_new_wording_keeps_core_bytes`（锁定现状）。

## 15. T12（2026-11-03 追补）：复用路径的聊天面是否必须携带结构化 claim

**事实（e278，`tests/test_p03_cross_surface_claims.py` 实测）**：同一条件第二次请求命中已发布档案时，done 事件带 `reused: true` 但**没有** `analysis_id`；该次 `analyses.structured_summary` 只有 `{archive_reuse, archive_id, condition_key}`，`model_output.local_analysis` 为 `None`。因此「聊天面的正式核心结论/状态/依据」在复用路径上不能独立核验，只能经 `archive_id` 回到已发布档案定位；首次生成路径与页/PDF 面则完整。

**为何需要裁定**：r193 §3 要求「聊天/页面/PDF 的正式核心结论、状态、依据必须同源一致」。当前三面在**数据层**同源（e278 断言通过），但复用请求这一「聊天面输出」自身不含 claim；是否算「聊天面缺失」取决于对「聊天面」的定义（每次响应都必须带 claim，还是以 archive_id 引用即算一致）。

**选项**
- A. 复用 done 携带 `analysis_id` 与继承自已发布档案的冻结 structured claim（值/极性/支持状态/引用 ID），并在测试中断言四字段与档案相等。改动：`api_server` 复用分支（analysis 记录写入处）+ 前端展示可选；风险低、改动面小。
- B. 文档层改判据：明确「复用面以 `archive_id` + 已发布档案为唯一权威，聊天面不重复承载 claim」，并把 e278 的断言固定在该口径。零产品改动，但需要审定改判据本身。
- C. 保持现状只登记（R-25 open），留待 M3 真人试用观察是否影响理解。

**建议**：A（与 r193 §3「三面同源一致」最直接相容，改动小；且复用路径本就复用同一冻结结论，回填不引入新校验路径）。若优先级让位于 T1/T2，可先 B 固定口径、M3 后再按 A 升级。

**决策输入（e299，2026-11-03）**：实测仓库根 `bazi_data.db` 4 条已发布档案均无 `claims`/`validation`/`knowledge_retrieval`（T1/T2 之前生成，仅 4/4 有 `local_analysis`）；但复用前置要求档案 `validation_strategy == claim-support-v1`，`_archive_validation_strategy` 对无记录档案返回空串（`api_server.py:1900-1906`），故 **legacy 档案在复用路径天然 fail-closed、永不被复用**（守卫 `api_server.py:2474-2500`，`tests/test_s9_claim_support.py:429` 钉住）。因此选项 A 无需处理历史回填，代价约 25–35 行 + 2 个测试调整；详见 `r193-t12-reuse-claim-options.md`。
