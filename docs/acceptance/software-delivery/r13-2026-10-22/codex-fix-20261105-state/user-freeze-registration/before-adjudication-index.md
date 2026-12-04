# 审核与裁定交接入口

维护日期：2026-11-04（Asia/Shanghai）。来源：用户明确要求“所有审核或裁定后的结果写入裁定文件，以便 DeepSeek Harness 读取和交接”。本文件是入口与摘要，执行前必须阅读对应裁定全文；不是新增验收通过证明。


## e313–e324 实施进展（2026-11-05，工程侧，无新裁定）

本节只记录**裁定到达后我按授权范围做了什么**，不是验收通过证明；上方裁定全文仍为准。

- **T6（R-26 切分面）**：e313 全库只读审计 619 个章文件，仅 5 个有切分问题（装两章 4：qtbj 
aw_113/
aw_132、zpzq 
aw_28/
aw_36；名实错位 1：
aw_138）。同轮自查更正：此前「紫平真诠 13 个文件章名不可解析」不成立——
aw_NN 是原书章序、chapter_list.txt 是另一套顺序且缺条；按正文首标题解析后未解析数为 0。**数据补丁仍未应用**（待 T6 授权）。
- **T7（再冻结）**：e321 决策包 proposals/t7-v2-decision-packet.json（decision_support_not_frozen）把引擎侧 19/58 差异、KB 侧 29 行分类差与 6/59 条不等价查询、再冻结会作废的 F 矩阵/P8 证据收敛成 A1/A2/B 三选，建议 A1。未冻结任何东西。
- **T4（Q2）**：e310 把缺口从「缺 130 命盘」更正为「缺 200 份专业参考标注」（本地身份供给 4,326、未重叠候选 4,215）；e311 出 200 行盲标表、e312 出判定器与标注手册（Wilson 门槛：200 行需 ≥190 命中）。**仍等 2 名专业标注人 + 1 名仲裁人**。
- **Q3/Q4**：e324 新增两条只读计分命令（q3_semantic_support_score.py / q4_validator_review_score.py），口径照抄包内预注册规则；Q4 的「误拒≤0.20、漏拒=0」明确标注为执行方判据、非 goal 原文，需裁定确认。**仍等人工填表**。
- **交付面机制**：e318 用户文档↔代码契约门禁（27 条 claim，已修 docs/user/data-and-privacy.md 两处过期表述）；e320 照用户文档真跑 17 步流程（发现并修正两处 API 形状假设错误）；e316/e323 状态块门禁（无条件键）。
- **回归基线**：run_s 3193 / run_t 3198 / run_u 3206 / run_v2 3216 / run_w 3216 passed，失败恒为同一 4 个 P8 冻结链用例（T7）；run_x 因会话重启中断（62%），改以 run_y 重跑（结果稍后登记入证据索引）。
- **台账**：entries=319（e313–e324）、residues 51 / open 17；三条门禁（ledger / doc_state / user_docs）均 PASS。T10 锁保留、无 Git 写、无付费调用、未改知识库与产品运行时代码（除住处：installer/ 与测试工具）。
## 最新实施交接：e316/e320 定向修复（2026-11-05）

- [实施记录与边界](codex-fix-20261105-state/2026-11-05-codex-state-flow-implementation.md)：状态门传播来源错误、显式绑定收据、固定六类计数、歧义拒绝与安全写入；用户流程实测数据效果，导出不再受50档案/500聊天上限截断。命主删除语义不扩大。
- [本轮文件身份](codex-fix-20261105-state/final-file-identities.json)；[当前基线指针](fullsuite-baseline.json)固定为已核原日志的e323，历史命令/退出码仅声明，不称独立捕获。较新未复核记录不按摘要自动取代。
- 实施状态以记录末尾实际验证为准；存在其他来源错误时readiness不刷新，状态门保持失败。9:08:54启动的并发全量期间有测试文件变化，不能称输入冻结的权威基线；无新增付费、数据替换、冻结、清锁、Git或真人验收权限，NOT_ACCEPTED。

## 最新定向裁定：e320 用户文档流程（2026-11-04）

- **先读 [e320裁定](codex-review-20261104-e320/2026-11-04-codex-e320-adjudication.md)**：保留17步真实HTTP冒烟，退回恢复/删除/导出/备份断言及真实请求覆盖门；五类故障仍17步PASS，不能据此验收业务效果。
- [离线反例与内存SQL证据](codex-review-20261104-e320/flow-review-probes.json)：删除命主当前仅解除关联、相关命盘资料保留，不能擅自扩大破坏性删除；导出还有默认50档案边界。允许具名本地验证/文档及只读完整导出修复。
- e323只补了固定键占位，e316实质缺口仍未闭合，现场不安全--write继续暂停；T4的check-only不评分。源/测试/文档须在全量运行结束后修改；运行中或未留完整收据不更新基线。无新增费用、数据替换、正式冻结、Git/清锁或goal权限，NOT_ACCEPTED。

## 最新定向裁定：e316 状态门 / e317 run_t（2026-11-04）

- **先读 [2026-11-04-codex-e316-e317-adjudication.md](2026-11-04-codex-e316-e317-adjudication.md)**：e316 保留方向、退回四组本地修正；当前现场 `--write` 暂停使用，先解决源失败吞掉、基线与计数错选、状态块歧义及编码失败截断。允许直接实施有界本地修复与隔离验证，不新增外部权限。
- run_t 原始日志确认3198 passed / 4 failed，四个失败与声明P8集合一致；接受为本机回归记录，不是全量通过。采集节点及运行前后源身份未获独立证明；嵌套自哈希和测试身份需补正。
- [12个隔离探针](codex-review-20261104-e316/state-gate-probes.json)及[复跑脚本](codex-review-20261104-e316/reproduce_state_gate.py)：仅损坏专用夹具，未对现场调用不安全写入。[同族代理核证](codex-review-20261104-e316/local-secondary-review.json)不是外部/真人验收。
- T4仍含候选资格、量表/覆盖率与盲标前提；190/200只是统计门槛。T6/T7/T10及其他外部边界不变，锁保留，整体NOT_ACCEPTED。登记时仅以安全助手同步已有七项元数据及已知SHA修订，不表示e316已修复。

## e312 后续实施状态（2026-11-04，用户“继续”）

- [本地修复实施记录](2026-11-04-codex-e312-implementation-record.md)：schema@2 分离统计/机械就绪/人工待审，CSV 身份与批次绑定、缺标/非法值/覆盖率及 CLI 回执已修；手册统一冻结后揭盲，原始候选/数据未重生成。
- 仓库 `.venv` 定向 **36 passed**；[原11探针重放](codex-review-20261104-e312-fix/fixed-case-receipt.json)符合预期，ruff/mypy通过。[同族代理窄审](codex-review-20261104-e312-fix/local-secondary-review.json)未发现新增可复现问题；均不代替外部/真人验收。
- 当前为 `LOCAL_MECHANICAL_FIX_VERIFIED / HOLDOUT_ELIGIBILITY_PENDING / HUMAN_LABELS_PENDING / NOT_ACCEPTED`。`READY_FOR_REVIEW` 只表示机械就绪，`final_acceptance=false`；没有把候选核为 eligible，没有真人结果。
- 原裁定规则仍有效。quality-gates.md 既有 SHA 漂移待对应变更者核证登记，未替其改签；不宣称本轮全量台账 PASS。锁保留、无 Git/付费/正式冻结/生产替换或 goal 操作。

## 最新定向裁定：e310–e312 Q2 准入门（2026-11-04）

- **先读 [2026-11-04-codex-e312-adjudication.md](2026-11-04-codex-e312-adjudication.md)**：准备件保留；判定门 `SCORING_GATE_NOT_READY`，候选 `HOLDOUT_ELIGIBILITY_PENDING`。允许有界本地整改与离线验证；不是 Q2 已通过，不得归纳成“只差真人”。
- 9 个原测试通过，但合成探针复现 35/35 越过 Wilson、缺标/非法值/重复身份判绿、key 冲突覆盖等。须分开统计达标与正式准入；≥200 合格独立案例、完整性/绑定、覆盖率评审均不得省略；不擅自改成每维必须 200 个可判的新目标。
- 盲态统一为 A/B 与仲裁结果冻结前不见 key 或含系统 core 的 worklist；候选来源/历史隔离/设置仍需核清。原 T12/T8 范围保持，不重开已闭合的 T11。锁保留；无新增付费、采购、正式冻结/替换、Git 或 goal 权限；整体 NOT_ACCEPTED。
- 本地证据：[11 个定向探针](codex-review-20261104-e312/score-gate-review.json)、[原测试日志](codex-review-20261104-e312/existing-score-tests.log)、[候选元数据复核](codex-review-20261104-e312/candidate-metadata-review.json)。不构成跨模型/真人独立验收，未重跑全量套件。

## 历史补充裁定：Round 193 T12 与 T10 锁（2026-11-03）

- **先读 [2026-11-03-codex-r193-t12-lock-adjudication.md](2026-11-03-codex-r193-t12-lock-adjudication.md)**：T12 选 A，允许从已发布档案回填冻结核心及真实 analysis_id；仅实施授权，尚无修复通过证明。T11/R-24 原快照继承缺口维持关闭。**实施状态（2026-11-03）**：T12 已按选项 A 由 e302 实现——`_frozen_core_projection` 从已发布档案投影 `{local_analysis,claims,validation}`，复用 `done`/`structured_summary`/复用审计三处同时回填，`analysis_id` 取 `save_analysis` 真实返回值，分析写失败与输出审计失败分别上报；`tests/test_q5_t12_reuse_core.py` 5 passed、受影响集 43 passed；R-25 关闭。仍属实施证据，不等于验收通过。
- T10 锁本次保留，不授权删除或 Git 写操作；`git add -n` 也会尝试取得索引锁。T8 沿原有条件的一次候选重建范围推进，不重复申请同范围时点裁定。
- 定向诊断：[独立收据](codex-review-20261103-r193-t12/t12-review.json)、[审核方复跑](codex-review-20261103-r193-t12/t12-review.root-replay.json)、[只读锁采样](codex-review-20261103-r193-t12/lock-readonly-snapshot.json)。仅抽取复用分支/内存 SQL 与纯 helper；不是全量 HTTP/E2E、e291–e297 全面验收或最终接受。
- 下方旧请求的“待批”、旧 T1–T12 汇总指针均不得覆盖本补充。原完整裁定实际覆盖 T1–T10；T11/T12 当前结论以本补充为准。整体 NOT_ACCEPTED；无新增付费、正式冻结/替换、清残、提交/推送或 goal 权限。

**Prior full engineering adjudication: [Round193 T1–T10](2026-11-03-codex-r193-adjudication.md); prior: [Round181](2026-11-02-codex-r181-adjudication.md).** T1/T2 structured claim-support contract; T3 frozen structured PDF scope confirmed; T4 exploratory pool only; T5 complete contracts without changing defaults/gold; T6 original data patch rejected; T7 historical chain preserved; T8 one candidate build after bounded prerequisites; T9 API/MCP 1900-2100 fail-closed; T10 exact archival scope before user Git authority. Offline 44 passed/1 xfailed. NOT_ACCEPTED; no model spend, data replacement, formal freeze, cleanup, Git write or goal operation.

## R193 historical requests (now adjudicated by the current ruling)

> The following bullets preserve the implementation-side request at its original snapshot. Their old "unapproved" labels, candidate correctness claims and recommendations are NOT current decisions. Read [T1–T10 adjudication](2026-11-03-codex-r193-adjudication.md) and the latest T12 supplement for approved local scope, rejected proposals and remaining separate authority.

- [R193 original request](2026-11-02-r193-stability-adjudication-request.md): ten historical requests, now decided individually in the current ruling; original option text below is retained as request history only.
  - **T1/T2/T3（稳定性 S9/S10）**：T1 retrieval.state 未进校验、T2 无 claim↔evidence 语义支撑、T3 PDF 正文口径（PDF 取自档案 `structured_json['local_analysis']`，不含聊天 narrative）。未获裁定前 S9 不得登记「已验证」、Q5 不得判通过，不得据此改产品行为或既有 `s9_states` 断言。
  - **T4（Q2 语料规模）**：Q2 需 ≥200 独立命盘，e239 实测仓库全部题库并集仅 111 位命主（剔除开发集剩 70），需裁定新语料路径/预算/合规；未授权前零采集零付费。
  - **T5（Q2 实现缺口）**〔2026-11-03 更新：I1/I2/I4/I8 已按 r181 §2.3 零外呼修完并同输入重算（e261），本项收窄为 I3/I5/I6/I7/I9〕：评测合同已交付（e240，`q2-eval-contract.md` + 7 用例），确认排序依据是 `源分+option_score` 而非 RRF、A95/B24/C36/D45 非位置偏置实验；是否授权修复 I1–I9（A 修 I1–I4 并同批重算 / B 只修 I1/I3/I4 / C 全不修）；修实现会改变证据分配与指标数值。
  - **T6（R-18 数据补丁）**：只读核证（e241）13 条修正全部成立、4 条映射实测覆盖 116 条、e201 少覆 14 条戊土规则，补后投影章级有效率 99.83%；**可直接应用的补丁已备并逐条独立复核（e265）**：`proposals/r18-chapter-mapping-patch.json`（A 段 13/13、B 段 5 条别名覆盖 130 条、逐字命中 130/130），当前 `all_rules.json` 未改（sha256 `894901a1…`）；**另有扩展候选（e266）**：紫平真诠 156 条章名可反推（20 章名唯一=155 条、1 条歧义），应用后章名未解析 442→287，另需授权；是否授权改被跟踪 `all_rules.json` 并重生成 rules（A 全量 / B 仅 13 条 / C 延后）。
  - **T7（P8 再冻结）**：全量 run_f 仍剩 4 个 P8 冻结链失败（e242：4 failed/3033 passed/11 errors），只读核证两处漂移——起运改用精确节气（`computability_probe.json` days_to_junction 10.33→8.23）、KB 重生成（`kb_equivalence.json` source_hits 1→2，`kb_snapshot.db` 与实时库同 id 不同 category）；是否授权再冻结 tracked 冻结件（A 再冻结 / B 仅登记已知漂移不宣称通过 / C 先补等价性对照再定）；未获授权前不得改冻结件、不得重跑 P8 生成链。**选项 C 已完成（e267）**：引擎侧差异面确认仅限 dayun 时序字段（19/19 都是 dayun，大运干支 0 处变化，其余 39 项逐字节一致）；KB 侧不是正文漂移而是 **29 行分类标签代际差**（流年→大运流年诀 11、婚姻→婚姻断诀 10、疾病→寿元疾厄诀 8；live 产品库仍旧标签），故建议 T7 拆两步：引擎侧先再冻结、KB 侧先定分类代际（重生成 `bazi_kb.db` 需单独授权）。 **决策包已备（e321）**：`proposals/t7-v2-decision-packet.json` / `.md`（schema `t7-v2-decision-packet@1`、status `decision_support_not_frozen`）把 19 项差异逐条给出 frozen/current 对照（显式确认干支 0 处变化）、KB 侧 29 行分类差与 6 条不等价查询、再冻结会作废的 F 矩阵/P8 证据，并列出 T7-A1（仅引擎侧）/ T7-A2（两侧同时）/ T7-B（不回写）三选；**只汇总、不含任何冻结动作**。
  - **T8（载荷新鲜度 / R-16 复发）**：`verify_release_manifest.py` 实测 FAIL——载荷 `dist/XuanJiZi/XuanJiZi.exe` 构建于 2026-10-31 16:51:08，早于 `analysis_validator.py` 的 e238 修复（2026-11-02 11:51:22），交付身份 r124 已与工作树不一致（e246）。是否现在重建（A 立即重建并重跑冻结电池/安装循环 / B 等 T1/T2/T5 裁定后一次重建 / C 暂不重建且不宣称通过）；未获授权前不重建、不改 `dist/`、不宣称交付新鲜。**实施状态（2026-11-03，e304）**：已按 t12-lock 裁定 §T8 完成**一次**有界候选重建 r125（载荷 `1dd9cdd2…`/62,013,149 B、default `686577c9…`、noreg `0bfede46…`），`verify_release_manifest.py` ALL PASS（R-16 关闭），冻结电池 11/11、命盘验收 ALL PASS、e2e 7/7；noreg 真实安装→卸载→回滚干净通过，标准变体仍 exit 4（R-P11-4 复现，自动回滚）。干净 Windows 与签名仍未验证。
  - 同批实施侧证据 e238（映射 66 行 64C/1P/1G、72 passed、身强词表修复）**不构成批准**。
  - **T9（交付面输入域不一致）**：API 对超界年份/非法日期/越界时分/`hour_unknown` 一律 422 且不落库、候选接口 13 窗口不落库；但 MCP `bazi_paipan(1800,6,15)` 静默返回完整命盘、无降级字段（e255，strict xfail `tests/test_q1_input_domain_guards.py:107` 钉住）。是否与 API 同域拒绝（A 拒绝 / B 显式降级字段 / C 只登记差异）需裁定——库层可算 1900 年前（准确性套件含 1866–1898 历史人物），改口径会改变 MCP 产品能力边界。
  - **T10（验收台账未入版本控制）**：`git ls-files docs/acceptance` = **0**（未被 `.gitignore` 忽略，只是从未提交），而 `docs/acceptance/**` 承载全部 evidence-index（259 条）、status、裁定与门禁记录；`git status` 另有 704 个未跟踪文件、57 个已修改文件。独立审核与用户验收都需要这些材料可追溯，但提交/推送须由用户明示授权（AGENTS.md §11）。是否授权分阶段提交（A 现在就把台账+测试+文档单独提交 / B 等 T1–T9 定案后连同产品修复一次提交 / C 不提交、仅保留工作树）。
  - **T10 机械前置（2026-11-03，e294）**：`git add -n` 因陈旧 `.git/index.lock`（0 字节 / 2026-10-22 12:00 / 无 git 进程）失败；锁未删除（需用户明示）。只读复核：git 可见未跟踪 **2,979 文件 / 68.0 MB**（A 92 / B 54 / C-1 746 / C-2 2,087）。详见 `t10-commit-scope-plan.md` §6。
- [Historical decision brief](2026-11-02-r193-decision-brief.md): implementation-side suggestions only. Its ordering and options are superseded where specified by the current T1–T12 ruling; it does not authorize execution by itself.

## 读取与归档规则

历史交接确认：[Round 89 收尾记录](2026-10-30-codex-r89-handoff-review.md)。该次e135候选技术结论不变；无新输入停止轮询。其“不新增本地待办”限于当次交接，不覆盖后续e136、Round120及Round181基于新证据明确的定向本地项。e72 C路径已选定，最终接受与Git提交/推送分别授权；归档本身不恢复goal。

1. 续接先读 [decisions.md](decisions.md)、本索引，再读涉及事项的裁定全文及证据；未解决事项按裁定继续，不重复要求已有的同范围授权。
2. 每次审核/裁定先落盘，记录日期、来源与角色、事项、明确结论、依据、允许/禁止范围、未决项、下一步；随后更新本索引和 decisions.md，最终回复给出文件路径。
3. 新裁定明确其修订/替代的条款，历史裁定和证据原件保留；不能仅按文件时间推定全部旧裁定失效。实施方的状态汇报、请求和解释不自动覆盖审核结论。
4. 待审请求不等于已批准，允许实施不等于验收通过，工程裁定不等于用户逐条第一人称批准或最终产品接受。归档不自动恢复 Harness goal，也不授权付费调用、生产数据写入或提交推送。

## 已落盘的审核与裁定

| 文件 | 事项与结论 | 修订关系/执行边界 |
| --- | --- | --- |
| [2026-11-03 Round193 T1–T12](2026-11-03-codex-r193-adjudication.md) | Structured support and correct source binding; retain PDF snapshot scope; finish eval/parser contracts; reject wrong chapter patch; canonical KB categories preserved; MCP hard domain guard | Bounded local implementation and conditional candidate rebuild only; no purchased data, professional proxy signoff, tracked rules replacement, formal freeze, cleanup or Git authority; NOT_ACCEPTED |
| [2026-11-02 Round168–181审核](2026-11-02-codex-r181-adjudication.md) | Q2因果结论退回、200题仅41命主；R17选前向快照去重/全审计，R19原型有新误拒；诊断认可部分但剩两组缺口；清残路径逃逸，R18/R20候选仍限核证；29 passed/1 xfailed | 局部更新R120后续实施及e219/e220/e224声明；先做同范围本地修复/离线协议；不授权消费、删除、生产数据修改、冻结或Git，NOT_ACCEPTED，不操作goal |
| [2026-10-31 Round120审核](2026-10-31-codex-r120-adjudication.md) | r92三件身份及发布清单通过；118 passed/1 skipped；R14采用C限定合同；校验器原型与诊断准备仍有可复现本地缺口，指标勘误 | 局部更新Flash载荷现状及e136后续整改；允许同范围定向本地修复/离线准备，不授权USD8消费、生产替换、冻结或Git，NOT_ACCEPTED，不操作goal |
| [2026-10-31 Flash最大配置实施](2026-10-31-codex-flash-max-adjudication.md) | 用户明确选择最新Flash+思考+最大上下文/输出；源码与离线请求捕获86 passed | 局部替代e136§5第4项配置方向；保留其质量与跨入口缺口。未新外呼/重建载荷/修改goal/提交推送 |
| [2026-10-22 首版13项及R1/R2裁定](../../../superpowers/specs/2026-10-22-mvp-decisions.md) | D01–D13 产品/排盘口径与补充 R1/R2 | 基础方向；不代表工程完成或完整排盘验收已通过 |
| [2026-10-23 R1与时基裁定](2026-10-23-codex-r1-time-basis-adjudication.md) | R1按修正范围允许实施；R2旧e49的PASS不能关闭验收 | R1批次与禁止清理范围仍按全文；R2后续修正见下两份 |
| [2026-10-26 收尾复核与门语义裁定](2026-10-26-codex-closeout-adjudication.md) | 允许真实量化区间比较，民用±120秒门保留；拒绝e62归因；要求本地修复 | 只修正对应比较方法和归因，不授权生产换表或最终交付 |
| [2026-10-27 e72终核与v3复核](2026-10-27-codex-e72-adjudication.md) | e72选C补核权威资料；六冲突/R2仍OPEN；v3民用指标换口径、时间链与证据漂移仍待修复 | e72阶段执行裁定，后续落实与缺口见Round 55–67审核。纠正“323已消除/仅剩外部”等结论；保留TT量化区间兼容性检查 |
| [2026-10-27 Round 55–67审核](2026-10-27-codex-r67-adjudication.md) | 认可v4恢复全表323项FAIL及本机限定证据；历史分期/逐行缺测门仍须修；DB候选双构建一致且与当前库逻辑相同，不能靠重建/改SHA解决五失败 | 续接e72裁定，纠正e75/e79/e81/readiness过度声明；允许最小本地修正与新路径候选验证，不授权付费、生产替换或最终验收 |
| [2026-10-27 Round 71审核](2026-10-27-codex-r71-adjudication.md) | 认可v4.1实际修复，75项聚焦复验通过；六冲突维持待核；否决e99“再冻结是唯一修复”的归因，Windows/P12包退回修正 | 按全文局部替代r67相关现状判断；允许新路径候选准备，不批准正式再冻结、历史覆写、生产替换、付费调用或提交推送 |
| [2026-10-27 Round 71预算审核](2026-10-27-codex-r71-budget-review.md) | 选定20组fixture、两provider各5次；建议固定USD 50，最多212个真实HTTP模型请求；不足时停止未完成，禁止缩样本凑通过 | 技术方案已明确；用户实际费用与本地凭据使用授权仍未取得，发送前费用预留等离线门须先完成 |
| [2026-10-28 Round 77审核](2026-10-28-codex-r77-adjudication.md) | 认可v4.2/绑定测试/候选准备/观测声明撤回；Phase8六查询与19项独立依据、费用发送门及外部操作包步骤仍待本地完成 | 局部更新r71完成状态；拒绝正式再冻结，不授权消费、生产替换、提交推送或最终验收；不操作goal状态 |
| [2026-10-28 Round 81审核](2026-10-28-codex-r81-adjudication.md) | 认可六查询分类来源及19项起运限定核证、89项聚焦复验；预算超时预留、发送适配器和干净机操作包仍待完成 | 局部更新r77完成状态，不授权费用、正式冻结、生产替换、提交推送或最终验收；不操作goal状态 |
| [2026-10-28 Round 85审核](2026-10-28-codex-r85-adjudication.md) | 认可e114身份补充、e115超时修复和e116部分安全措施；105项聚焦复验通过；真实发送及Windows主入口安全/操作包仍有本地缺口 | 仅局部更新r81现状，不授权费用、正式冻结、生产替换、提交推送或最终验收；不操作goal状态 |
| [2026-10-28 Round 96审核](2026-10-28-codex-r96-adjudication.md) | 认可正常ID及顶层身份修复、Windows主入口和进程范围修复；121项复验通过；实际发送/恢复、人工操作包及再冻结方案仍待本地修正 | 局部更新r85完成范围，拒绝“纯外部”；e121未获执行认可，不授权费用、冻结、生产替换、提交推送或最终接受；不操作goal |
| [2026-10-28 e124周期审核](2026-10-28-codex-e124-adjudication.md) | 认可空ID/payload/恢复机械修复及手册部分修正；128项复验；实际发送、输入计数/异常停止和人工步骤仍有缺口；v2范围设计认可、执行器预检未就绪 | 局部更新r96；允许既有范围本地准备与离线预检，不授权费用、正式冻结、生产替换、Git或最终接受；不操作goal |
| [2026-10-29 Round48审核](2026-10-29-codex-r48-adjudication.md) | 认可具体HTTP/基本映射/同对象停止、Windows v5主要判据及合成预检演示；138项复验；实际发送保证、两处手册命令、实际批次预检仍未闭环 | 局部更新e124；不再称无HTTP实现，不重开已认可项；本地准备可继续，不授权费用、正式冻结、生产替换、Git或最终接受；不操作goal |
| [2026-10-29 Round54审核](2026-10-29-codex-r54-adjudication.md) | 54项定向pytest通过；Windows主要材料通过；关闭重定向等及历史清单，费用和候选预检仍有本地项；拒绝PRECHECK_READY | 局部更新r48；停止维持轮询正确，已关闭项不返工；不授权费用、正式冻结、生产替换、Git或最终接受；不操作goal |
| [2026-10-29 e130/e131审核](2026-10-29-codex-e131-adjudication.md) | 58项定向测试通过；关闭usage留证/HTTPS主机/计划API路径/古籍方向；字节上界与默认manifest/语义/大运贯通仍有反例 | 局部更新r54，不把已实施说成未实施；仍PAID_SEND_NOT_READY / PRECHECK_NOT_READY，正式执行未授权，不操作goal |
| [2026-10-29 e132审核](2026-10-29-codex-e132-adjudication.md) | 64项定向测试通过；关闭默认manifest/原失败摘要/有效大运及计划一致性；剩余输入预留来源绑定和源义务/缺链/聚合入口 | 局部更新e131，选定完整窗口预留替代继续猜局部模板；不授权消费、冻结、生产替换、Git或最终验收，不操作goal |
| [2026-10-29 e133审核](2026-10-29-codex-e133-adjudication.md) | 67项定向测试通过；费用工程PASS，预算旧上界直接勘误；聚合与缺失源等关闭，候选仅余唯一性/有效绑定比较源两组 | 局部更新e132；不再列费用代码待办，支出与正式冻结仍未授权，外部及Git门保留，不操作goal |
| [2026-10-30 e134审核](2026-10-30-codex-e134-adjudication.md) | 查询唯一性、路径/SHA绑定通过，候选仅余比较角色完整probe校验；7引用匹配；18项通过/1环境失败如实分列 | 局部更新e133；预算v4认可、费用PASS延续；归因勘误，不将执行桩冒充可用；不授权费用/冻结/Git，不操作goal |
| [2026-10-30 e135审核](2026-10-30-codex-e135-adjudication.md) | 统一probe内容门通过，默认聚合正例及12个负例核证，PRECHECK_READY（仅预检）；23项通过/1环境失败分列 | 关闭e134最后缺口，保留环境与正式入口边界；费用工程PASS延续，不授权消费/冻结/生产替换/Git/最终验收，不操作goal |
| [2026-10-30 Round89交接确认](2026-10-30-codex-r89-handoff-review.md) | e135交接登记一致，停止无新信息轮询；仅文档核对，未复跑测试/全量哈希 | 不替代e135；C路径无需重复同范围批准，最终接受与Git权限分列，不新增执行授权或代码待办 |
| [2026-10-31 e136审核](2026-10-31-codex-e136-adjudication.md) | 112次调用与账本核对通过；54项费用测试通过；质量统计勘误、默认产品请求与旁路差异、真实复用未覆盖 | R-P08-1部分完成，允许定向离线准备；不改全局MAX_TOKENS、不授权新批消费/冻结/生产替换/Git，整体NOT_ACCEPTED |
| [2026-10-27 归档与交接约定](decisions.md) | 本次用户要求落实为仓库规范、goal续接规则和本索引 | 仅改变记录/读取流程，不改变技术验收、权限或目标状态 |

配套复核证据：[v4.1门禁输入契约复核](2026-10-27-codex-v41-gate-review.md)、[Phase8归因复核](2026-10-27-codex-r71-phase8-review.md)、[75项聚焦验证](codex-review-20261027-r71/focused.meta.json)、[哈希引用复核](codex-review-20261027-r71/index-hashes.json)、[20组样本清单](codex-review-20261027-r71/q6-20-groups.json)。配套材料不独立扩大主裁定的权限。

Round 77配套：[Phase8复核](2026-10-28-codex-r77-phase8-review.md)、[预算/Windows/P12执行材料复核](2026-10-28-codex-r77-execution-review.md)、[80项复验](codex-review-20261028-r77/focused.meta.json)、[v4.2行数据对比](codex-review-20261028-r77/v42-comparison.json)、[本轮SHA复核](codex-review-20261028-r77/index-hashes.json)。配套复核不代替主裁定或真实外部验收。

Round 81配套：[Phase8复核](2026-10-28-codex-r81-phase8-review.md)、[预算门复核](2026-10-28-codex-r81-budget-review.md)、[89项复验](codex-review-20261028-r81/focused.meta.json)。配套复核不扩大主裁定或代替外部验收。

Round 85配套：[预算门复核](2026-10-28-codex-r85-budget-review.md)、[Windows复核](2026-10-28-codex-r85-windows-review.md)、[105项复验](codex-review-20261028-r85/focused.meta.json)、[e114–e117哈希核对](codex-review-20261028-r85/e114-e117-hashes.json)。配套复核不代替主裁定或实际外部验收。

Round 96配套：[费用发送路径复核](2026-10-28-codex-r96-budget-review.md)、[Windows分项复核](2026-10-28-codex-r96-windows-review.md)、[121项复验](codex-review-20261028-r96/focused.meta.json)、[19个哈希引用核对](codex-review-20261028-r96/e118-e122-hashes.json)、[再冻结输入路径核对](codex-review-20261028-r96/plan-input-paths.json)。配套材料不扩大主裁定权限。

e124周期配套：[费用发送路径复核](2026-10-28-codex-e124-budget-review.md)、[Windows操作包v4复核](2026-10-28-codex-e124-windows-review.md)、[128项复验](codex-review-20261028-e124/focused.meta.json)、[10个哈希引用核对](codex-review-20261028-e124/artifact-hashes.json)、[对账接口审查](codex-review-20261028-e124/reconcile-interface.json)。范围设计认可不等于执行授权或最终验收。

Round48配套：[费用发送复核](2026-10-29-codex-r48-budget-review.md)、[Windows v5复核](2026-10-29-codex-r48-windows-review.md)、[Phase8执行器复核](2026-10-29-codex-r48-phase8-review.md)、[138项复验](codex-review-20261029-r48/focused.meta.json)、[7个哈希引用核对](codex-review-20261029-r48/artifact-hashes.json)。范围和探针首次失败记录见主裁定；分项材料不扩大权限或代替真实外部验收。

Round54配套：[费用复核](2026-10-29-codex-r54-budget-review.md)、[Windows v6复核](2026-10-29-codex-r54-windows-review.md)、[候选工具复核](2026-10-29-codex-r54-phase8-review.md)、[47项命令记录](codex-review-20261029-r54-budget/run-meta.json)、[7项与合成反例](codex-review-20261029-r54-phase8/review-results.json)、[6个哈希引用](codex-review-20261029-r54/artifact-hashes.json)。只做定向复核，不代替实机/真实provider或正式冻结授权。

e130/e131配套：[费用复核](2026-10-29-codex-e130-budget-review.md)、[候选工具复核](2026-10-29-codex-e131-phase8-review.md)、[50项命令记录](codex-review-20261029-e131-budget/run-meta.json)、[8项及合成反例](codex-review-20261029-e131-phase8/review-results.json)、[官方计数依据核对](codex-review-20261029-e131/official-token-basis.json)、[6个哈希引用](codex-review-20261029-e131/artifact-hashes.json)。不扩大权限，不代替真实费用、正式冻结或最终接受。

e132配套：[费用复核](2026-10-29-codex-e132-budget-review.md)、[候选复核](2026-10-29-codex-e132-phase8-review.md)、[50项及无网探针](codex-review-20261029-e132-budget/review-results.json)、[14项及默认格式反例](codex-review-20261029-e132-phase8/review-results.json)、[窗口依据](codex-review-20261029-e132/official-input-basis.json)、[8个哈希引用](codex-review-20261029-e132/artifact-hashes.json)。工程方案明确不构成USD50、凭据或正式冻结授权。

e133配套：[费用工程PASS复核](2026-10-29-codex-e133-budget-review.md)、[候选复核](2026-10-29-codex-e133-phase8-review.md)、[50项及16探针](codex-review-20261029-e133-budget/review-results.json)、[17项及默认v2反例](codex-review-20261029-e133-phase8/review-results.json)、[比较引用探针](codex-review-20261029-e133-phase8/reference-probes.json)、[8个哈希引用](codex-review-20261029-e133/artifact-hashes.json)。费用申请以主裁定§3勘误为现行附件，工程PASS不代替费用授权。

e134配套：[候选分项](2026-10-30-codex-e134-phase8-review.md)、[聚合正负例](codex-review-20261030-e134-phase8/review-results.json)、[测试与环境](codex-review-20261030-e134-phase8/pytest-meta.json)、[6个e134及预算v4引用](codex-review-20261030-e134/artifact-hashes.json)。只审核现有前置契约，不以已绑定SHA替代内容有效性，不代签外部验收。

e135配套：[统一内容门分项](2026-10-30-codex-e135-phase8-review.md)、[默认聚合正负例](codex-review-20261030-e135-gate/review-results.json)、[测试与环境](codex-review-20261030-e135-gate/pytest-meta.json)、[7个限定引用及源码绑定](codex-review-20261030-e135/artifact-hashes.json)。关闭原预检缺口，不把PRECHECK_READY外推为所有解释器就绪、正式入口可用或执行授权。

## e72当次续接摘要（历史，后续见最新裁定）

以下保留e72裁定当次的交接摘要，不是当前完成状态；已实施部分和新增缺口按上方Round 55–67裁定全文续接。本索引不重新宣告验收通过：

- **本地工作**：保留生产模型钟面一致性指标，同时恢复真实UTC指标；分别验证UTC/UT1/TT链；严格固定正式容差与必需来源；恢复相应测试意图；修正相关台账结论与历史README追加后的证据身份。
- **六官方冲突**：选C继续查权威原始资料及口径，维持PENDING_SOURCE_REVIEW；不按多实现同侧、午夜接近或签字直接改绿，不修改生产表/官方参考。
- **验证边界**：本轮裁定实测50项聚焦测试通过；未重算全4872天文根，未认定全量回归或完整软件通过。115个哈希引用中114匹配，e64隔离README追加导致1项漂移，详见裁定原件。
- **外部工作**：真实provider预算、干净Windows主流程与四边缘场景、P12真人试用和独立审核仍待验收；不以归档代签。

## 待审材料与证据（不构成批准）

- [e72六条冲突终核请求](r-p03-1-conflict-final-review-request.md)：已由2026-10-27裁定选择C，不能继续当作A/B/C尚未裁定。
- [原门语义请求](r-p03-1-gate-semantics-adjudication-request.md)：按2026-10-26裁定的区间比较及2026-10-27的UTC修正边界续接。
- [2026-10-27时钟探针](2026-10-27-codex-v3-clock-probe.json)、[聚焦验证命令与退出码](codex-review-20261027/focused.meta.json)、[哈希复核](codex-review-20261027/index-hashes.json)。
- [最终验收就绪矩阵](final-acceptance-readiness.md)是实施方材料，其中“仅剩外部”等归类受2026-10-27裁定纠正，不是最终交付接受记录。该文件已追加「勘误（2026-10-27，e75）」节。
- [v4 真实 UTC 勘误 e75](r-p03-1-v4-errata-20261027.md)：2026-10-27 裁定 §4 五项本地修正的实施结果与结论更正（e74 复算：测定期 0/3072 超差，预测期 323/1800 超差；分解残差 4.3e-5s；双链闭合 3.9e-5s；容差只收有限 120s；证据链逐行留证）。属实施方工程勘误，不是新的裁定，也不能据此关闭六条官方冲突或宣告验收。
- [R-P03-1 C 路径来源检索 e79](r-p03-1-c-path-source-search-20261027.md)：2026-10-27 裁定选 C 后的权威资料补核日志。FOUND：HKO 页面明示节气数据来自 HMNAO/USNO、时间为 UTC+8；HKO 时标 1904 起 GMT+8、1972 起 UTC。PARTIAL：HKO 网站 XML 仅当年+2 年（六年份 404）；NAOJ 暦要项机读仅 1946+。NOT_FOUND：HKO 历史节气勘误通告。结论：六条仍 PENDING_SOURCE_REVIEW，未改判、未关闭；日志末尾给出交给裁定人的最小请求。属实施方材料，不是新裁定。
- [HKO 在线历书日期级全量核对 e80](evidence/e80-hko-online-calendar-crosscheck.json)：1901–2100 共 4800 行日期核对，4794 一致、6 行不一致即六冲突、72 行（1899/1900/2101）无在线 PDF，解析错误 0。只覆盖日期一致性；六冲突维持 PENDING_SOURCE_REVIEW，属实施方材料，不是新裁定。
- [统一待裁定清单（Round 64 更新）](final-acceptance-readiness.md)：五项外部授权/验收要件的当前事实与本机证据链摘要（现行口径见该文件 §C 与文末「修订（2026-10-31，e148）」节）（六冲突补核 e79/e80/e81、模型预算 R-P08-1 系、干净 Windows R-P11-1/4、R-04/R-05 重建授权、P12/M3 验收）。属实施方汇总，不是新裁定。
- [C 路径量化汇总 e81](r-p03-1-c-path-consolidated-20261027.md)：六条冲突采官方日期所需偏移+712.6/+438.1/−59.5/−325.6/−382.1/+5.6 秒（max 11m52.6s），实算与表差 ≤59.5s、距午夜 ≤12min；结论为历史历表/取整口径差异形态，官方基线不可得故归因不下钻；六冲突维持 PENDING_SOURCE_REVIEW。属实施方材料，不是新裁定。

### Round 68 待审材料补充（2026-10-27）

- **e97**（`evidence/e97-solar-terms-v41-official-utc.json` + `e97-run.log`）：v4.1 全量验收——
  落实 r67 §2①–④；结果 declared_coverage_pass=True、323 覆盖外超差、六冲突 PENDING。
- **e98**（`r-p03-2-v41-errata-20261027.md`）：实施方工程勘误——撤回无页码 USNO 附注、
  修正 e94 元数据 U+0007、勘误 e74/e75 v4 声明。非新裁定，不能据此关闭六冲突或宣告验收。

### 2026-10-27（Round 70）待审材料追加（实施方产出，非裁定）

- `r-p08-1-budget-proposal-20261027.md`：R-P08-1 预算单草案（Q6 规模 212 次调用估算、费用公式、硬上限三选项、单一账本与完成判据）。性质=方案申请，未获授权不发生付费调用；需裁定硬上限/20 组清单/双路径/授权方式四项。
- `r-p11-clean-windows-operation-pack-20261027.md`：R-P11-1/R-P11-4 干净 Windows 操作包（r66 双安装器哈希、标准变体 Add/Remove 验证、三工具复跑判据、缺陷 vs 环境限制判读）。性质=外部执行手册；结论以干净机实测回传为准。
- 同轮 e100（v4.1 后工作树复验 75p/manifest ALL PASS/smoke verified）；e101 登记两文档与 `installer/frozen_battery.py`（由 .tmp/frozen_verify_e87.py 晋升，ruff 过）。

### 2026-10-27（Round 71）待审材料追加（实施方产出，非裁定）

- `r-p12-trial-review-pack-20261027.md`：P12/M3 真人评审材料包（三路参与者材料、主流程记录表、专业评审指引含六冲突引介、问题分级与冻结处理口径、独立审核包索引）。性质=待执行材料，需真实参与者回传记录；六冲突评审意见仅为用户裁定输入。e102 登记。

- **e106（Round 75）**：HKO 1912/1913/1979 PDF 原件核证——观测标注不存在，r67 §2⑤/r71 §4 要求的撤回已执行；六冲突维持 PENDING_SOURCE_REVIEW。

### Round 73–77 待审材料追加（实施方产出，非裁定）

- **e104（Round 73）**：`r71-phase8-candidate/` 候选链（candidate_kb_snapshot.db 12 表、live 自洽 59/59、冻结 vs 候选 53/59 恰 6 条语义差异、probe 双跑字节一致、19 项大运逐字段差异、candidate_manifest.json prepared/awaiting_review）。禁默认 main、未触碰冻结历史与生产 DB。
- **e105（Round 74）**：预算单修订 v2 收口 + 费用门离线 stub 三场景 PASS（上界 $37.50710784、超限拒启动、漂移硬停 $49.992）；**非执行授权**（paid_execution_authorized=false）。
- **e106（Round 75）**：HKO 1912/1913/1979 PDF 原件核证——观测标注不存在，r67 §2⑤/r71 §4 撤回已执行；六冲突维持 PENDING_SOURCE_REVIEW。
- **e107（Round 76）**：产品范围变更清单（46 modified + 409 untracked 分类；knowledge-base/solar_terms.json 单列 tracked_data_candidate_update，head 3624 键→work 4872 键）。提交授权的输入材料，不构成提交动作。
- **e108（Round 77）**：Round 75/76 文档变更后最终工作树适用回归——80 passed / manifest ALL PASS / smoke verified，全 exit 0。

### Round 78–81 待审材料追加（实施方产出，非裁定）

- **e109（Round 78）**：六查询语义核证——根因反转：类别「婚姻断诀→婚姻」迁移 commit `c6f3c570`（2026-05-28）早于冻结 commit `a06a3373`（2026-08-11），冻结时点 kb_snapshot.db 本身陈旧；六差异由单一类别改名机械解释；e99 归因②据此再勘误。
- **e110（Round 78）**：19 项起运差异独立节气依据逐项核证 19/19 与独立轨一致。
- **e111（Round 79）**：发送前门 `scripts/p081_budget_gate.py`（已付+未结算预留+下次最坏≤硬上限；80% PAUSE 需 confirm 留痕；缺 usage 顶格 estimated；孤儿保守；排他锁）+ 9 单元测试 + 端到端电池 4/4 PASS；预算单 v3（r77 §6.5 三处修正）。**非执行授权**（paid_execution_authorized=false）。
- **e112（Round 80）**：Windows A 轨补齐 14/14 PASS（安装后 exe 绑定/重启读取复用/备份恢复/真实两版升级 20261023→r66/卸载用户数据保留）；本机 -noreg，R-P11-1/4 仍外部。
- **e113（Round 81）**：收口电池 focused 89 passed + manifest ALL PASS + smoke exit 0；readiness 阻断集收缩为纯外部六项。
- 以上均为实施方产出，待下一轮独立审核复核；不构成验收通过证明，六冲突维持 PENDING_SOURCE_REVIEW。

### Round 82 待审材料追加（实施方产出，非裁定）

- **e114（Round 82）**：r81 §5① 候选输入身份补充表——三级区分（生成时登记/HEAD blob 可归属强推断/生成时未知如实标注）；manifest 缺失产物补列；不覆盖旧 manifest、不重建候选。执行缺口如实登记：source_db sha 首写尾段有误已按 manifest 原文逐字修正。
- 以上为实施方产出，待下一轮独立审核复核；不构成验收通过证明，六冲突维持 PENDING_SOURCE_REVIEW。

### Round 83 待审材料追加（实施方产出，非裁定）

- **e115（Round 83）**：r81 §5② 费用门修正——cancel(sent) 未知费用不释放、try_reserve 原子、nan/inf 拒绝、settle usage 字段完整才降预留、recover_stale_lock 显式确认恢复、BatchSendAdapter（transport 注入/串行排他/身份核对）；TDD 20 passed + 电池 7/7 PASS（S6 为真实 os._exit 崩溃子进程）；e111 四点勘误登记（tests 9/三份账本+事前拒绝/C 负例标注/归档脚本 ROOT），原件不改。非执行授权（paid_execution_authorized=false）。
- 以上为实施方产出，待下一轮独立审核复核；不构成验收通过证明，六冲突维持 PENDING_SOURCE_REVIEW。

### Round 84–85 待审材料追加（实施方产出，非裁定）

- **e116（Round 84）**：r81 §5③——a_track_verification.py 交付安全化（专用新 base 拒绝既有路径/输出限 base 内/越界清理拒绝；TDD 5 测试+CLI 负探针 exit 2）；A 轨人工操作包 §6 修订 v2（exe 身份/重启/备份恢复/两版升级，UAC/杀软先留证）。
- **e117（Round 85）**：收口电池 105 passed + manifest ALL PASS + smoke verified（PYTHONIOENCODING 假失败留痕更正）。
- 以上为实施方产出待独立审核复核；不构成验收通过证明，六冲突维持 PENDING_SOURCE_REVIEW。

- [e118](evidence/e118-r85-s3-send-path-battery.json)（Round 86，2026-10-28）r85 §3 发送路径边界电池 7/7（零 HTTP）+ 28 项单测——待审材料；不构成真实 provider 验收，不解除六冲突/预算授权等待。

- [e119](evidence/e119-a-track-main-entry-r85s4.log)（Round 87，2026-10-28）r85 §4 主入口安全化（13 单测+3 CLI 负探针+操作包 v3）——待审材料；A 轨验收判定仍待干净 Windows 实测。

- [e120](evidence/e120-post-r85-worktree-battery.log)（Round 88，2026-10-28）Round 86–87 变更后收口电池（121 passed/manifest/smoke 全 exit 0）——待审材料；不构成验收证明，六冲突维持 PENDING_SOURCE_REVIEW。

- [e121](r85-s2-refreeze-candidate-plan-20261028.md)（Round 89，2026-10-28）r85 §2 候选新版本具体方案（prepared/awaiting_authorization，只备不做）——待审材料；执行须用户明示授权，不构成验收证明。

- [e122](evidence/e122-full-suite-post-r91.log)（Round 92，2026-10-28）Round 68–91 变更后全量非 E2E 基线（2826 passed/4 failed/11 errors，failed=phase8 冻结链既有簇、errors=msys git 环境限定，新增产品回归=0）——待审材料；不构成验收证明，六冲突维持 PENDING_SOURCE_REVIEW。

- [e123](evidence/e123-r96-s2-send-path-battery.json)（Round 39，2026-10-28）r96 §2 费用门最小整改闭环（35 passed + e123 7/7 离线电池）——待审材料；不构成预算授权或验收证明。

- [操作包 v4](r-p11-clean-windows-operation-pack-20261027.md)（Round 40，2026-10-28）r96 §3 六项路径/判读修正（§8.1–8.6）——待审材料。

- [再冻结方案修订 v2](r85-s2-refreeze-candidate-plan-20261028.md)（Round 41，2026-10-28）r96 §4 四点修订（路径/范围/执行器/两权分取）——待审材料。

- [e124 收口电池](evidence/e124-post-r96-worktree-battery.log)（Round 42，2026-10-28）r96 周期最终工作树验证（focused 128+manifest+smoke）——待审材料。

- [操作包修订 v5](r-p11-clean-windows-operation-pack-20261027.md)（Round 43，2026-10-28）e124 §3 四处手册修正（§9.1–9.5）——待审材料。

- [e125 电池](evidence/e125-r124-s2-sender-battery.json)（Round 44，2026-10-28）e124 §2 三项（真实单次 HTTP/全字段上界/批停止）5/5 PASS——待审材料。

- [e126 预检报告](evidence/e126-refreeze-executor-precheck.json)（Round 45，2026-10-28）e124 §4 执行器离线预检 PASS（含 reconcile_interface_gap 登记）——待审材料。

- [e127 收口电池](evidence/e127-post-e124-cycle-battery.log)（Round 46，2026-10-28）e124 周期后最终工作树验证（focused 138 passed+manifest+smoke）——待审材料。

- [e128 电池](evidence/e128-r48-s2-gate-fixes-battery.json)（Round 52，2026-10-29）r48 §2 五项修复 5/5 PASS——待审材料。
- [操作包修订 v6](r-p11-clean-windows-operation-pack-20261027.md)（Round 52，2026-10-29）r48 §3 两处命令修正（§10.1–10.2）——待审材料。

- [e129 执行器 dry-run+预检](evidence/e129-refreeze-dry-run-real-inputs.json)（Round 53，2026-10-29）r48 §4 三缺口修复证据（含 e129-precheck-r48s4.json）——待审材料。

- [e130 电池](evidence/e130-r54-s2-battery.json)（Round 56，2026-10-29）r54 §2 三处收口（字节上界/usage 审计/endpoint 配对）5/5 PASS——待审材料。

- [e131 执行器语义预检+dry-run](evidence/e131-refreeze-dry-run-r54s4.json)（Round 57，2026-10-29）r54 §4 三组修复证据（含 e131-refreeze-semantic-precheck-r54s4.json）——待审材料。


- [e132 双证据](evidence/e132-refreeze-semantic-precheck-e131s4-full.json)（Round 58，2026-10-29）e131 周期四组缺口整改：计费输入界/manifest 集合拆分/语义复算/合成大运贯通+一致性，precheck+dry-run PASS——待审材料。


- [e133 三证据](evidence/e133-refreeze-precheck-e132s4-full.json)（Round 59，2026-10-29）e132 周期两组定向整改：完整窗口预留来源绑定（费用电池 9/9）+ 源义务绑定/dayun 缺链拒绝/_full_v2_checks 聚合入口——待审材料。


- [e134 三证据](evidence/e134-refreeze-precheck-e133s4-full.json)（Round 62，2026-10-29）e133 周期 §4.1/§4.2 定向修复：行/源 ID 唯一性 + 比较源绑定（7/7 反例矩阵含同目录与兄弟目录未绑定）——待审材料。费用输入界按 e133 §3 改列本地工程 PASS（付费未授权）。


- [e135 三证据](evidence/e135-refreeze-precheck-e134s3-full.json)（Round 71，2026-10-30）e134 §3 统一 probe 有效性门（`_probe_content_errors` 四处复用；电池 7/7 含三反例×两角色）——**已裁定（2026-10-30 [e135 裁定](2026-10-30-codex-e135-adjudication.md)）：REVIEW_PASSED / PRECHECK_READY（仅预检）**；登记见 status.md Round 74。

- [P081 P0 校准与三项待裁定](2026-10-30-p081-p0-usage-dimensions-request.md)（2026-10-30）1 次真实 DeepSeek 请求已发生（顶格计 1.39996032 USD、批停止）；待裁：A usage 维度扩展、B 输出上限 4000 截断、C 仅 DeepSeek 单路——执行请求，非裁定、不构成批准。

### P081 P0 待裁定项的处理（2026-10-30）

[e136 真实执行](evidence/p081-summary-final.json) 对应的 [P0 申请](2026-10-30-p081-p0-usage-dimensions-request.md) 已由用户当轮直接决定并执行，未走工程裁定通道：

- **A** usage 维度扩展：批准为派生不计费字段（计费仍取 prompt/completion tokens），加一致性断言，不符仍顶格停批；已补 4 项反例测试（54 passed）。
- **B** 输出上限：提高到 8000（实测仍 32/100 正文为空，已登记 known-limitations §6）。
- **C** Anthropic 分支：无凭据，记录为未执行而非通过。

工程侧不作为审核结论；本项不需重复裁定。

- [e136 裁定](2026-10-31-codex-e136-adjudication.md)（2026-10-31）DeepSeek 真实调用记账**核对通过**；产品质量与 M1 跨入口未通过；整体 NOT_ACCEPTED——已裁定（e137 为本轮勘误落地）。
- [flash-max 裁定](2026-10-31-codex-flash-max-adjudication.md)（2026-10-31）Flash + thinking enabled + 模型最大上下文/输出已实施并离线验证（86 passed）；新真实诊断批次须具名授权——已裁定（e137 计划待授权）。

- [e138 身份绑定证据](evidence/e138-r79-identity-binding.json)（Round 79，2026-10-31）e136 §5.2 本地项：product_binding 显式登记 + 响应漂移即停（exit 5），零外呼、87 passed——待审材料。

- [e139 M1 跨入口复用证据](evidence/e139-m1-cross-entry-reuse.json)（Round 80，2026-10-31）e136 §5.5 离线机制验证：同一 archive_id + 发布状态 + 聊天/页面/PDF 同源 + 无新增 provider 发送（18 passed）——待审材料。

- [e140 歌诀检索恒为空复现](evidence/e140-chat-kb-query-zero-hits.json)（Round 80b，2026-10-31）多词 FTS AND 语义致八主题零命中；R-14 登记，修复待授权——待审材料。

- [e141 形状门扩展](evidence/e141-gate-product-shape-extension.json)（Round 81，2026-10-31）验收请求键集=产品键集，仅 stream 差异显式登记；90 passed——待审材料。

- [e142 R-14 现状固化](evidence/e142-kb-query-semantics-pinning.json)（Round 82，2026-10-31）单词可检索/主题多词恒零/零命中不回落；xfail(strict) 修复门；未改产品——待审材料。

- [e143 R-14 三修法召回量化](evidence/e143-r14-fix-recall-matrix.json)（Round 83，2026-10-31）current 全 0；A/C 均 5/5；B 全 0；name 主题为 R-15 供给缺口；建议 C——待审材料。

- [e144 R-14 修法 C 执行前置分析](evidence/e144-r14-fix-plan-prepared.json)（Round 84，2026-10-31）prepared：改动面/代价/档案键影响/回归清单/回滚，待授权执行——待审材料。

- [e145 R-14 补丁预验证](evidence/e145-r14-patch-prevrified.json)（Round 85，2026-10-31）.tmp 副本上 7 主题 0→5、name 仍 0、单词路径不变；产品零改动——待审材料。

- [e146 诊断批离线彩排](evidence/e146-p081-diag-rehearsal.json)（Round 86，2026-10-31）runner 全流程零外呼 10 次 rc=0，分类/身份/额度实测——待审材料。

- [e147 已知限制校正](evidence/e147-known-limitations-refresh.json)（Round 87，2026-10-31）使用说明/已知限制四处更正（R-15、R-14 预验证、基线 2769、编号范围）——待审材料。

- [e149 聚焦回归](evidence/e149-post-r88-focused-regression.json)（Round 89，2026-10-31）248 passed / 1 xfailed / exit 0；零外呼——待审材料。

- [e150 使用说明](evidence/e150-quickstart-guide.json)（Round 90，2026-10-31）`docs/user/quickstart.md` 8 节 + README 入口；含 6 条事实核验与 1 处更正——待审材料。

- [e151 §11 矩阵与迁移记录](evidence/e151-goal11-matrix-and-migration-record.json)（Round 91，2026-10-31）11 项交付物对照（缺 1 项）+ 迁移/升级/备份恢复实测与未验分节——待审材料。

- [e152 载荷重建 r92](evidence/e152-r92-rebuild-and-verify.json)（Round 92，2026-10-31）R-16：清单补 deepseek_profile.py、载荷+双变体安装器重建、电池 11/11、安装循环 4/4——待审材料。

- [e153 产物新鲜度门禁](evidence/e153-release-freshness-guard.json)（Round 93，2026-10-31）verify_release_manifest 新增第 6 项：载荷不得早于运行时源码、清单声明 SHA 须等于实测；负例 exit 1 已验证。

- [e154 全量非 E2E 基线](evidence/e154-full-suite-baseline-r94.json)（Round 94，2026-10-31）2899 passed / 5 failed / 11 errors / 1 xfailed；失败全部归因已知残留（R-04/R-05、R-07、R-08）；Q7 已更新。

- [e155 R-08 根因定位](evidence/e155-r08-hf-hub-hang-diagnosis.json)（Round 95，2026-10-31）HF Hub 在线探测挂起 656.9s vs 离线 7.8s（81×）；test 层声明离线，单测 17.16s passed；全量复验待下次电池。

- [e156 全量复验](evidence/e156-full-suite-r96-r08-verified.json)（Round 96，2026-10-31）2900 passed / 4 failed / 11 errors；test_case_retrieval 不再失败；R-08 关闭；套件时长 -243.9s。

- [e157 校验器启发式定量](evidence/e157-validator-heuristics-report.json)（Round 97，2026-10-31）111 份真实输出：空正文 34 全阻断（正确）、非空 77 中 70 阻断（0.9091），其中 internal_contradiction 27 为旺衰词子串误报；修法待授权。

- [e158 校验器修法原型](evidence/e158-validator-fix-prototype.json)（Round 98，2026-10-31）.tmp 预验证：IC 27→6（-78%），blocked 70→64（主因为截断）；落地需授权+2 反例测试。

- [e159 台账自洽检查](evidence/e159-ledger-consistency-report.json)（Round 99，2026-10-31）`scripts/check_ledger_consistency.py` 74→0 issue；修引用与路径，不修结论。

- [e160 E2E 全绿](evidence/e160-e2e-playwright-report.json)（Round 100，2026-10-31）`-m e2e` 7 passed（真实 Chromium + 真服务）。

- [e161 台账检查器负例](evidence/e161-ledger-checker-negative-tests.json)（Round 101，2026-10-31）7 passed：缺 artifact/哈希不符/id 重复/悬空引用/非法阶段/坏链接均能报错。

- [e162 使用说明修正](evidence/e162-quickstart-max-tokens-precision.json)（Round 102，2026-10-31）BAZI_MAX_TOKENS 对 Flash 通道不生效，已注明覆盖关系。

- [e163 四门禁快照](evidence/e163-delivery-gates-snapshot.json)（Round 120，2026-10-31）smoke/manifest/台账/哈希审计全绿；附待授权与外部项清单。

- [e164 R-14 修法 C 落地](evidence/e164-r14-method-c-landed.json)（Round 121，2026-10-31）按 r120 §3 合同：逐词候选/稳定去重/(rank,rowid) 排序；10 fixture 测试 + 51 passed；真实库只读 7 主题 0→5；R-14 resolved、R-15 保留。

- [e165 校验器 r120 §4 修复](evidence/e165-validator-r120s4-fix.json)（Round 122，2026-10-31）111 份重放：矛盾 27→0、注入 1→0、截断 64→64（20 触顶/44 低于上限，finish_reason UNKNOWN）；解除 6、新增 0；回归 48 passed。

- [e166 诊断批执行准备离线闭环](evidence/e166-r120s5-diagnostic-offline.json)（Round 123，2026-10-31）双限额/80% 暂停/缺 usage 持久停批+授权续发/两轴记录/旁路等价登记；电池 8/8 PASS（零付费）；USD 8 仍未授权。

- [e167 r124 有界重建](evidence/e167-r124-rebuild-binding.json)（Round 124，2026-10-31）载荷 6f893bba…/安装器 std 27464036…、noreg 546b42ea…；manifest 绑定 r124 ALL PASS；冻结电池 11/11、安装循环 4/4；未签名、干净 Windows 未验。

- [e168 具名提交候选清单](evidence/e168-git-commit-candidates-report.json)（Round 125，2026-10-31）6050 条目分 7 组；排除审核输入 2014/运行残留 3275；tracked 数据 1 项待确认；未 add/commit/push。

- [e169 载荷内 R-14 运行时验证](evidence/e169-r124-bundle-kb-retrieval.json)（Round 126，2026-10-31）r124 载荷 `/api/kb/search` 多词=5（修复前 0）、单词=5 不变、取名=0（R-15）；零模型调用。

- [e170 r124 四边缘回退复跑](evidence/e170-r124-edge-and-rollback.json)（Round 127，2026-10-31）edge 16/16、rollback 16/16 均 PASS，绑定 r124 载荷 6f893bba…与 noreg 安装器 546b42ea…；干净 Windows/签名/HKCU 仍未验证。

- [e171 R-14 对 phase8 基线影响](evidence/e171-r14-impact-report.json)（Round 128，2026-10-31）59 条重放 mismatches=0、该集无空格多词查询→再冻结对照集仍有效；受影响面为 api_server 主题检索（7 主题 0→5、取名仍 0）；附 len(dict) 测量口径教训。

- [e172 阻断集校准与提交清单 v2](evidence/e172-git-commit-candidates-v2.json)（Round 129，2026-10-31）待授权收窄为诊断批/提交范围/残留清理；清单在清理 R126 残留后重算——待审材料。

- [e173 §11 交付物矩阵刷新](evidence/e173-goal11-matrix-refresh.json)（Round 130，2026-10-31）矩阵数字与版本对齐 r124；第 11 项仍缺——待审材料。

- [e174 载荷浏览器冒烟](evidence/e174-r124-packaged-browser-smoke.json)（Round 131，2026-10-31）r124 打包版 8/8（含弹窗真实打开）、零控制台错误、零模型调用——待审材料。

- [e175 产品变更后全量基线](evidence/e175-full-suite-post-product-changes.json)（Round 132，2026-10-31）2931 passed/4 failed/11 errors；失败与错误组成与 e156 一致，产品变更无新增回归——待审材料。

- [e176 质量门矩阵校准](evidence/e176-quality-gates-calibration.json)（Round 133，2026-10-31）Q1–Q8 与 S1–S10 按 §8 判据重写；更正 R2 已退役与 323 结论撤回——待审材料。

- [e177 S2/S4 稳定性用例](evidence/e177-s2-s4-stability-tests.json)（Round 134，2026-10-31）同义/反问/否定/换主题不复用+同文严格复用；10 并发 1 次生成、两进程 init_db 不崩——待审材料。

- [e178 S5 中断/崩溃/取消用例](evidence/e178-s5-interrupt-cancel-tests.json)（Round 135，2026-10-31）失败不发布+in-flight 释放可重试+过期接管+断开释放，4 passed——待审材料。

- [e179 S6 事实新增/撤回用例](evidence/e179-s6-fact-retraction-tests.json)（Round 136，2026-10-31）条件身份变化→另建档案、撤回→复原并复用、旧档案逐字段不变、撤回留痕与 404，2 passed——待审材料。

- [e180 S10 旁路隔离用例](evidence/e180-s10-bypass-isolation-tests.json)（Round 137，2026-10-31）只写自身目录、用户目录快照不变、产品库字节不变、账本仅本次，2 passed——待审材料。

- [e181 S9 证据三元用例](evidence/e181-s9-evidence-triple-tests.json)（Round 138，2026-10-31）判断↔证据一一对应、检索/规则集冻结、A–H 八组身份、chart_version 可回查，4 passed——待审材料。

- [e182 S8 维度影响面用例](evidence/e182-s8-dimension-scope-tests.json)（Round 139，2026-10-31）逐组 diff 断言五类变更的影响范围，5 passed——待审材料。

- [e183 S7 组合交错用例](evidence/e183-s7-interleaving-tests.json)（Round 140，2026-10-31）工具/导出零调用零档案、交错=顺序、跨命主不串档；3 passed——待审材料。

- [e184 S1 首发布校验用例](evidence/e184-s1-first-publish-validation-tests.json)（Round 141，2026-10-31）无正式版时先校验再发布；3 passed——待审材料。

- [e185 S9 证据状态三元用例](evidence/e185-s9-evidence-state-tests.json)（Round 142，2026-10-31）ok/empty/failed/conflict 四态冻结与提示；4 passed——待审材料。

- [e186 S3 多日复用用例](evidence/e186-s3-multiday-reuse-tests.json)（Round 143，2026-10-31）5 天前档案 + 新进程仍复用、时间戳不刷写、工具与档案可用；2 passed——待审材料。

- [e187 S7 报告渲染交错](evidence/e187-s7-analyze-interleave-tests.json)（Round 144，2026-10-31）渲染不改编档案/不新增版本/零调用、渲染后仍复用；2 passed——待审材料。

- [e188 S8 修订影响面](evidence/e188-s8-revision-scope-tests.json)（Round 145，2026-10-31）发布仅改 H_facts、chart_version 与 C_chart_content 不变；非法候选零副作用；2 passed——待审材料。

- [e189 S8 修订连载](evidence/e189-s8-revision-chain-tests.json)（Round 146，2026-10-31）v1→v2→v3 只累积 H_facts、旧版 superseded 正文不改、非 published 起点 409；2 passed——待审材料。

- [e190 S1 失败候选留存](evidence/e190-s1-failed-candidate-retention.json)（Round 147，2026-10-31）线性累加实测 3 次=3 行、正文保留；清理策略未定 → 新登记 R-17——待审材料。

- [e191 R-17 影响量化](evidence/e191-r17-growth-impact.json)（Round 148，2026-10-31）单行≈43 KB、1 万行≈410 MB、第 31 次起 429 拦截；清理策略待授权——待审材料。

- [e192 S8 真实年份段](evidence/e192-s8-year-segment-tests.json)（Round 149，2026-10-31）1900/1950/2000/2024：A/C 变、D/E/F/G/H 恒定；S8 改判已验证——待审材料。

- [e193 质量门交叉检查](evidence/e193-gates-crosscheck.json)（Round 150，2026-10-31）Q*/S* 引用存在性 + 已验证须有证据；负例 2 例、真实台账 PASS——待审材料。

- [e194 S10 补正 + 判据对照表](evidence/e194-s10-fix-and-stability-map.json)（Round 151，2026-10-31）S10 改判已验证(e180)、新增 stability-evidence-map（41 用例）、提交清单 v3——待审材料。

- [e195 全量基线](evidence/e195-full-suite-post-stability-tests.json)（Round 152，2026-10-31）2975 passed / 4 failed / 11 errors，新增 44 用例全过、失败组成不变——待审材料。

- [e196 引文字面完整性](evidence/e196-citation-integrity.json)（Round 153，2026-10-31）11310 条规则引文全部字面可查（missing=0）、章级 83.5%、133 条章名归属不准（R-18）——待审材料。

- [e197 校验器合成负例检出率](evidence/e197-validator-synthetic-defects.json)（Round 154，2026-10-31）注入/空/错日主 100%、截断 92.2%、自相矛盾仅 23.4% → 定位 R-19 主语归因缺口并加修复门——待审材料。

- [e198 待裁定事项备忘](2026-10-31-open-decisions-memo.md)（Round 155，2026-10-31）6 项待批 + 外部 5 项，一页决策材料（非授权）——待审材料。

- [e199 R-19 修复原型](evidence/e199-r19-fix-prototype.json)（Round 156，2026-10-31）合成矛盾 0/77→77/77、真实输出决策 0 变化；未应用到产品——待审材料。

- [e200 R-18 重新分类](evidence/e200-r18-reclassification.json)（Round 157，2026-10-31）133 条拆为 114 总论命名粒度 / 14 真错标 / 3 多章 / 2 待查——待审材料。

- [e201 R-18 修复提案](evidence/e201-r18-fix-proposal.json)（Round 158，2026-10-31）映射 114 + 章名修正 13 + 多章 6，章级 83.5%→≈99%，未应用——待审材料。

- [e202 检查器口径修复](evidence/e202-citation-checker-fixes.json)（Round 159，2026-10-31）raw_full 与 U+00B7 两处缺陷修复后重测：章级 83.5%→97.15%、真错标 13、literal_missing 0；新登记 R-20——待审材料。

- [e203 R-20 映射实测](evidence/e203-r20-ziping-mapping.json)（Round 160，2026-10-31）子平真诠 156 条逐章主导文件实测命中；raw 两套编次 + 3 处异常 → **未应用**，待人工确认——待审材料。

- [e204 决策备忘修订](evidence/e204-open-decisions-memo-r161.json)（Round 161，2026-10-31）六项待批 + R-20 专业确认项；R-18 数字更正为 97.15%/13 条——待审材料。

- [e205 五道门禁快照](evidence/e205-delivery-gates-r162.json)（Round 162，2026-10-31）smoke/manifest/台账自洽/审计 418/E2E 7 passed；首跑 GBK 假失败已复跑更正——待审材料。

- [e206 门禁环境防护](evidence/e206-smoke-env-guard.json)（Round 163，2026-10-31）verify_smoke 剔除 PYTHONIOENCODING/PYTHONUTF8，污染环境下仍 verified——待审材料。

- [e207 验证入口补跑](evidence/e207-verification-entrypoints.json)（Round 164，2026-10-31）verify_ci/skill_sync/runtime 全通过 + 刷新过期 claims 聚合（0 失败）——待审材料。

- [e208 已知限制补全](evidence/e208-known-limitations-defects.json)（Round 165，2026-10-31）known-limitations §7 基线 e195 + 新增 §8 四类缺陷——待审材料。

- [e209 Q2 holdout 盘点](evidence/e209-q2-holdout-inventory.json)（Round 166，2026-10-31）200 唯一 holdout、离线检索 top1 30.5%/top2 56.5%、无 LLM——待审材料。

- [e210 混合检索对照](evidence/e210-q2-hybrid-retrieval-comparison.json)（Round 167，2026-10-31）200 holdout 上 hybrid top1 39.5%/top2 68.5%，优于单路 30.5%/56.5%；零 LLM——待审材料。

- [e211 稠密分支未生效](evidence/e211-hybrid-dense-influence.json)（Round 168，2026-10-31）tfidf 与 MiniLM 在 200 holdout 上逐例一致 → R-21 + e210 归因更正——待审材料。

- [e212 R-21 加权原型](evidence/e212-r21-dense-weight-prototype.json)（Round 169，2026-10-31）稠密加权 dev 升/test 降，W 越大越差 → 简单加权不可行——待审材料。

- [e213 答案级下限](evidence/e213-q2-answer-level-lower-bound.json)（Round 170，2026-10-31）200 holdout 证据投票命中 39.5%，分领域 study 66.7%/unknown 32.9%；零 LLM——待审材料。

- [e214 Q2 泄漏审计](evidence/e214-q2-leakage-audit-and-clean-metrics.json)（Round 171，2026-10-31）200/200 holdout 在语料内；剔除后 top1 39.5%→28.5%；R-22 登记——待审材料。

- [e215 R-22 语料守卫](evidence/e215-r22-corpus-leakage-guard.json)（Round 172，2026-10-31）含 holdout 语料被拒（41/241）、干净语料指标与 e214 一致、3 单测——待审材料。

- [e216 干净口径答案级下限](evidence/e216-q2-answer-lower-bound-clean.json)（Round 173，2026-10-31）28.5%（57/200），较污染口径降 11pp；瓶颈在检索——待审材料。

- [e217 投票层信号检验](evidence/e217-q2-vote-signal-vs-chance.json)（Round 174，2026-10-31）选项排序与随机不可区分（p=0.25/0.83、χ²=2.96）——待审材料。

- [e218 R-23 投票缺陷修正](evidence/e218-r23-vote-fix.json)（Round 175，2026-10-31）186/200 首选恒 B → 修正后分布平衡、指标仍随机——待审材料。

- [e219 Q2 备选投票规则](evidence/e219-q2-alt-vote-rules.json)（Round 176，2026-10-31）四规则均随机（21.5%–25.5%）——待审材料。

- [e220 语料-答案覆盖对照](evidence/e220-q2-corpus-answer-coverage.json)（Round 177，2026-10-31）正确/错误选项覆盖度无差别（0.2238 vs 0.2208）——待审材料。

- [e221 决策备忘修订](evidence/e221-open-decisions-memo-r178.json)（Round 178，2026-10-31）7 项待批 + Q2 六步论证链——决策材料，非授权。

- [e222 清残 dry-run](evidence/e222-residue-cleanup-dryrun.json)（Round 179，2026-10-31）实测 3.6 GB、零删除、列出 .cache 禁区——待审材料。

- [e223 清残脚本](evidence/e223-cleanup-script-guarded.json)（Round 180，2026-10-31）默认 dry-run/禁区硬编码/5 项守卫测试；零删除——待审材料。

- [e225 清残脚本逃逸修复](evidence/e225-cleanup-escape-fix.json)（Round 182，2026-11-02）r181 §6.2 五类逃逸反例全部拒绝、6 passed、零删除——待审材料。

- [e226 Q2 分数量级合同](evidence/e226-q2-score-contract.json)（Round 183，2026-11-02）融合分/源分分字段、手算示例、撤回 e219/e220——待审材料。

- [e227 覆盖率合同重算](evidence/e227-q2-coverage-contract-recompute.json)（Round 184，2026-11-02）正确合同下指标饱和（194/200 相等）→ 旧结论不可复现；给出下一版设计——待审材料。

- [e228 判别性实验守门](evidence/e228-q2-evidence-discrimination-guard.json)（Round 185，2026-11-02）20 例守门不通过（n_ev 恒 3、cov 0.0125、exp_hit 0），不上全量——待审材料。

- [e229 词级召回实验（未完成）](evidence/e229-q2-recall-join-bug.json)（Round 186，2026-11-02）self-join bug + guard TypeError，无有效指标——待审材料。

- [e230 干净语料与 join 双根因](evidence/e230-q2-clean-corpus-and-join-diagnosis.json)（Round 187，2026-11-02）语料误筛 50 条 + 内部记录不能作原始 join；未产出指标——待审材料。

- [e231 Q2 分词缺陷根因](evidence/e231-q2-tokenizer-defect.json)（Round 188，2026-11-02）最长汉字串当 token → 覆盖率恒 0；e220/e227/e228/e229 数值全部失效——待审材料。

- [e232 Q2 bigram 首份测量](evidence/e232-q2-bigram-measurement.json)（Round 189，2026-11-02）opt_recall gold 0.2333/差 +0.0113/z=-1.571 不显著；exp_recall 退化——待审材料。

- [e233 Q2 语义层测量](evidence/e233-q2-semantic-measurement.json)（Round 190，2026-11-02）200 例 gold 0.2756/差 +0.0079/99正101负/z=-0.141 无信号；守门小样本为波动——待审材料。

- [e234 R-19 归因与截断修复](evidence/e234-r19-attribution-and-truncation-fix.json)（Round 191，2026-11-02）r181 §5 四点落地、strict xfail 转正、36 passed——待审材料。

- [e235 诊断批两项负例](evidence/e235-diag-preflight-two-negatives.json)（Round 192，2026-11-02）协议不完整停批 + 父账本 strict；7 passed——待审材料。

### Round 193 实施侧证据（2026-11-02 至 11-03，待审材料，非裁定）
> 本段由实施方维护，仅登记产出与自测事实；裁定以 [Round193 T1–T12](2026-11-03-codex-r193-adjudication.md) 与 [Round181](2026-11-02-codex-r181-adjudication.md) 为准。T11 为 e274 实测后新增的待裁定项。
- **T12（复用路径聊天面无结构化 claim，新）**：复用 done 无 `analysis_id`、`structured_summary` 仅 `{archive_reuse, archive_id, condition_key}`（e278 / R-25）。选项 A 复用 done 携带继承的冻结 claim / B 文档改判据（以 archive_id 为唯一权威）/ C 仅登记；建议 A。
- **T11（修订版档案缺检索快照，新）**：修订版 `evidence_json` 只有 `rule_set`、无 `knowledge_retrieval`（baseline 有 `state=ok`），`_archive_degraded` 对修订版恒为空（`_publish_revision_archive` api_server.py:2079 → `_publish_archive` api_server.py:1877 未传 retrieval），S9-1 对修订版不成立（e274）。选项 A 继承 baseline 快照 + `inherited_from` / B `state=reused_from` + `source_archive_id` / C 只写文档。 **实施状态（2026-11-03）**：T1/T2 落地时已按选项 A 实现——`_publish_revision_archive` 继承基版 `evidence_snapshot` 与 `knowledge_retrieval` 并用同一 claim 支撑门（api_server.py:2193-2199，e279）；R-24 已关闭（resolved_by=e279）；由 `tests/test_s9_claim_support.py:400`、`tests/test_q5_core_content_consistency.py:152` 覆盖。
- e236（Round 193，Q5 稳定与复用）按 r181 §3 重做 S1–S10 义务→精确断言映射（41 子句：27 C / 9 P / 5 G），补 S3 真进程复用（2 passed）与跨年不（无单文件条目，见 evidence-index）
- e237（Round 193，S1 失败候选留存（R-17））R-17 方案 B 增量去重：新增 payload_hash 快照表 + 逐次 attempt 表 + 读取兼容视图；隔离库原型 8 项全过（同载荷去重/读（无单文件条目，见 evidence-index）
- e238（Round 193，Q5 稳定与复用）S1–S10 稳定性义务补测 5 批 + 真进程/跨年 2 批全部落地：映射表 66 行 64C/1P/1G，P/G 从 14 降至 2（S9-2 语义支撑（无单文件条目，见 evidence-index）
- e239（Round 193，Q2 规则与证据）Q2 冻结 200 题为诊断/开发集并出 holdout 协议草案；实测仓库全部 benchmark/datasets/*.jsonl 合并去重后仅 111（无单文件条目，见 evidence-index）
- e240（Round 193，Q2 规则与依据）按 r181 §2.3 第 2–3 项交付 Q2 评测合同与手算 fixture：C1–C6 输入/评分合同逐条以代码行与 7 用例核实，手算两组候选排序证（无单文件条目，见 evidence-index）
- e241（Round 193，Q3 引文与章名）R-18 只读核证（r181 §7）：修好检查器两侧章名归一与 mismatch_but_in_book 双计后，13 条章名修正候选全部成立（目标章文件存（无单文件条目，见 evidence-index）
- e242（Round 193，Q7 工程可靠性 / P08 冻结链复核）Round 193 全量套件三次复跑（3029/8/11 → 3032/5/11 → 3033 passed/4 failed/11 errors）；新增 （无单文件条目，见 evidence-index）
- e243（Round 193，§11 交付包索引刷新）Round 193 收口：把 §11 交付物对照矩阵从 Round 130 刷新到当前口径（evidence-index 170→238、residues （无单文件条目，见 evidence-index）
- e244（Round 193，Q7 工程可靠性）Round 193 变更后的本地机械门禁复验：R193 新增/改动文件 ruff 0 错、全部被跟踪 *.py ruff 0 错、mypy 8 文件 0 错（无单文件条目，见 evidence-index）
- e245（Round 193，Q8 交付与试用）goal §9 的 e2e 入口复跑：`pytest tests/ -m e2e` → 7 passed / 3058 deselected / 32.30（无单文件条目，见 evidence-index）
- e246（Round 193，P01 排盘与验证入口 / Q1 / Q8）goal §9 其余验证入口复跑：release manifest 新鲜度门禁 FAIL（R-16 复发：载荷 2026-10-31 16:51:08 早于（无单文件条目，见 evidence-index）
- e247（Round 193，P12 真实试用 / Q8）新建 M3 真实试用执行方案 `m3-trial-plan.md`：2 名专业评审 + 3 名普通试用（不可 AI 补位）、知情同意与隐私最小化、会话脚本、（无单文件条目，见 evidence-index）
- e248（Round 193，P12 交付交接 / §11）刷新最终验收就绪矩阵：新增 §0 现行口径（243 证、48/17 残留、r124 新鲜度 FAIL、run_f 3033/4/11、T1–T8），重写交付（无单文件条目，见 evidence-index）
- e249（Round 193，P12 使用说明 / 交付物 8）使用说明补「升级与回滚（安装版）」一节：升级=新安装包覆盖安装、数据在 %LOCALAPPDATA%\XuanJiZi 不删；回滚=旧安装包覆盖、必要时用升（无单文件条目，见 evidence-index）
- e250（Round 193，P11 交付身份绑定）release-manifest 四个重复字段（payload_exe_sha256/bytes、test_variant_sha256/bytes）与磁盘（无单文件条目，见 evidence-index）
- e251（Round 193，P11 交付身份绑定）release-manifest 四个重复字段（payload_exe_sha256/bytes、test_variant_sha256/bytes）与磁盘（无单文件条目，见 evidence-index）
- e252（Round 193，P11 / 门禁硬化）release-manifest 身份门禁补查重复字段（payload_exe_*、test_variant_*）与实测一致，7 项回归测试钉住 e250 （无单文件条目，见 evidence-index）
- e253（Round 193，P00 交接 / 待裁定）R193 待裁定项决策简报：T1–T8 逐项建议选项、最小改动面、风险与依赖顺序（先 T3/T4/T5/T6 → 再 T1/T2 → 最后 T7/T8）；明（无单文件条目，见 evidence-index）
- e254（Round 193，P02 全量回归）门禁硬化（e252）后的全量非 E2E 回归 run_g：3040 passed / 4 failed / 11 errors（622.09s），失败与错误（无单文件条目，见 evidence-index）
- e255（Round 193，P02 交付面输入域）Q1 输入域实测：API 对超界年份/非法日期/越界时分/hour_unknown 全 422 且不落库，候选 13 窗口不落库；MCP bazi_paip（无单文件条目，见 evidence-index）
- e256（Round 193，P05 分析校验 / R-19）R-19 残余误拒修复：定语/引用预分析结论/讨论判定本身不再算日主旺衰断言；111 份真实输出重放 internal_contradiction 12→0（无单文件条目，见 evidence-index）
- e257（Round 193，Q7 全量回归 / 交付面稳定性）全量 run_j：3061 passed / 4 failed（恰为 4 个已知 P8）/ 0 error / 1055.09s；修掉我新增进程测试的端口 （无单文件条目，见 evidence-index）
- e258（Round 193，Q5/Q7 回归复验 + 交接材料刷新）e256 校验器改动后稳定性/Q1 回归复验 85 passed + 1 xfailed（两次一致）；就绪矩阵与交付物矩阵刷新（entries 253、T1（无单文件条目，见 evidence-index）
- e259（Round 193，台账自洽 / 交接可核）check_ledger_consistency.py 新增第 5 项不变量：acceptance 目录 Markdown 的 eNNN 引用不得悬空；负例（无单文件条目，见 evidence-index）
- e260（Round 193，Q4/Q8 口径核对）口径核对：Q8「8/8」是打包版 8 项检查、e245「7/7」是 7 条 pytest e2e（实测 collect 7 条，无缺失）；Q4 行数值刷新为（无单文件条目，见 evidence-index）
- e261（Round 193，Q2 离线评测合同（r181 §2.3 零外呼整改））按 r181 §2.3 第 2/3 条修 Q2 评测合同实现缺口 I1/I2/I4/I8（空选项不计覆盖与不占去重名额、跨选项去重改为与排列无关固定序、sh（无单文件条目，见 evidence-index）
- e262（Round 193，P00 门禁复验 / Q7）e261 改动后门禁复验：affected_tests 判定 FULL_SUITE；verify_smoke/verify_runtime 均 verifi（无单文件条目，见 evidence-index）
- e263（Round 193，Q2 语料独立性（T4 事实））按 q2-holdout-protocol 口径只读实测 17 个数据集：并集 5,196 例 / 111 位命主；3-gram Jaccard≥0.8 内（无单文件条目，见 evidence-index）
- e264（Round 193，P00 交接 / 待裁定）裁定台账更新：新增 T10（验收台账 `docs/acceptance/**` 全部未入版本控制，`git ls-files` = 0、未被 ignore；（无单文件条目，见 evidence-index）
- e265（Round 193，Q3 引用与事实 / T6 决策支持（只读 + 提案，未应用））Q3 复跑切成三段口径：逐字/书级 11310/11310=100%（literal_missing=0）；章级在 10,868 条有章可归中 10,855（无单文件条目，见 evidence-index）
- e266（Round 193，Q3 引用与事实 / R-18 只读候选（提案，未应用））紫平真诠 156 条规则章级归属只读反推：章文件 raw_01..raw_58 不含章名，检查器按名解析必然失败；按原文逐字命中反推得 20 个章名唯一确定（无单文件条目，见 evidence-index）
- e267（Round 193，T7 决策支持（r181 §10 选项 C 只读等价性验证））按当前引擎/KB 重生成 P8 两个冻结件并做字段级 diff：computability 58 项中 19 项不同、**全部是 dayun**，差异只在起（无单文件条目，见 evidence-index）
- e268（Round 193，P04 知识库/引文溯源（Q3））穷通宝鉴 115 个章文件里 4 个为 0 字节；这 4 章声明的 116 条规则原文 100% 命中对应总论文件（27/27、32/32、32/32、25（无单文件条目，见 evidence-index）
- e269（Round 193，P04 知识库/引文溯源（Q3 人工语义抽检））Q3 人工语义抽检包已备但未判定：可复现分层抽出 53 条（随机可定位 30、T6 别名依赖 10、T6 修正 13），原文逐字命中 53/53，verdi（无单文件条目，见 evidence-index）
- e270（Round 193，P07 校验器（Q4 人工真值））Q4/R-P07-2 人工判定抽检包已备但未判定：39 条（非空被拦 12 抽样测误拒、非空通过 21 全取测漏拒、空正文 6），verdict 留空；0.（无单文件条目，见 evidence-index）
- e271（Round 193，P00 交接 / 台账自洽）task-matrix.json 阶段 evidence 锚点与 evidence-index 按 phase 机械对齐：13 行共 219 条引用（去重 （无单文件条目，见 evidence-index）
- e272（Round 193，P00 交接 / 独立审核入口）新增 acceptance-verification-runbook.md：按「环境前置 → 台账自洽 → 命盘正确性 → 服务烟测 → 测试套件 → 交付（无单文件条目，见 evidence-index）
- e273（Round 193，P12 M3 试用材料）附录 C 合成样例实测可排盘（S1–S4）；修正 S2 口径（true_solar 分支不做经度校正、只演示子时换日），新增 S4 覆盖跨午夜回退（day_（无单文件条目，见 evidence-index）
- e274（Round 193，P09 质量与稳定性评测）Q5 第二子句新增可执行断言（核心==按绑定命盘重算、修订换措辞后核心不变、核心翻转被拒）；3 passed，合并 10 passed；同时登记新缺口 R-（无单文件条目，见 evidence-index）
- e275（Round 193，P02 交付面输入域）T9 裁定 A 落地：MCP 共用入口 fail-closed 1900–2100（含无效日期/时分），越界不计算不落库；原 xfail 转正式断言，31 （无单文件条目，见 evidence-index）
- e276（Round 193，P01/T10 归档准备）T10 只读盘点 2604 文件/54.0MB 四类划分、密钥 2 命中均误报、3 个大对象外置建议、三批次候选与提交前置；未做任何 Git 写操作。（无单文件条目，见 evidence-index）
