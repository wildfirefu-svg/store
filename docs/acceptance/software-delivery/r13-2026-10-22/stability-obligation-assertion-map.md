# S1–S10 稳定性义务 → 精确测试断言映射

> 来源：目标 `docs/superpowers/plans/2026-10-22-xuanjizi-software-delivery-harness-goal.md` §8.2（行 241–254）。
> 依据：`2026-11-02-codex-r181-adjudication.md` §3 —— 本表**重做**，取代 `stability-evidence-map.md`（旧表只到「判据→文件」一行，不落到断言行，且把部分场景写成「已验证」）。
> 判定口径只有三档，且**只认断言是否真的检查该子句**：
> - **C（covered）**：有测试断言直接检查该子句，且该测试在基线中实跑通过；
> - **P（partial）**：有相关断言，但缺该子句的关键条件（缺什么写在「缺口」列）；
> - **G（gap）**：没有任何用例断言该子句。
>
> 测试条数、文件数、`passed` 总数**不作为达标依据**
>
> **引用名勘误（e385）**：S9-2 与 S9-3 两行原引用的 `test_real_but_unsupported_citation_is_rejected` / `test_local_grounded_deterministic_conclusion_still_publishes` / `test_no_evidence_claim_is_rejected` / `test_missing_retrieval_state_defaults_unknown` / `test_failed_and_conflicting_states_block` 五个名字在仓库中并不存在（e279 实现 claim 支撑门时改名），已更正为实际测试名（`test_real_but_irrelevant_citation_rejected` / `test_local_facts_with_empty_retrieval_pass` / `test_unverified_deterministic_claim_rejected` / `test_missing_retrieval_state_not_default_ok` / `test_non_ok_retrieval_state_rejects_external_support`），行号逐一核对为 131/71/85/148/165。判定结论（C）不变，但此后由 `scripts/check_stability_map.py` 机械校验引用是否真实存在。（r181 §3 明确要求）。新增用例只补针对性缺口，零真实费用。
>
> 基线（Round 193 补测后，证据 **e238**）：`./.venv/Scripts/python.exe -m pytest $(ls tests/test_stability_s*.py) tests/test_archive_multiprocess.py tests/test_benchmark_stability_score.py -q`
> → **72 passed, 1 warning in 61.54s（exit 0）**，日志 `.tmp_stability_baseline_r193_c.log`。
> 基线覆盖：S1–S10 全部稳定性用例（含本批新增 6 个文件）+ `test_archive_multiprocess.py`（真实 2×uvicorn 进程）+ 评分脚本用例。首轮映射基线为 49 passed/34.23s（e236），补测前中间基线 54 passed/40.03s。
> 本表判定随每次补测就地更新；**已闭合**的子句改为 C 并写入真实断言行，未闭合的 P/G 在文末「剩余未闭合」列出。

## 汇总

| 判据 | 子句数 | C | P | G | 结论 |
|---|---|---|---|---|---|
| S1 重复请求复用/先校验再发布 | 5 | 5 | 0 | 0 | 子句全部有断言 |
| S2 同义/反问/否定/换主题 | 5 | 5 | 0 | 0 | 基础盘行/版本/身份组不翻转已断言（批次 E） |
| S3 真进程重启/跨会话/跨入口 | 5 | 5 | 0 | 0 | 真进程（`test_stability_s3_process.py`）、跨年不重算（`test_stability_s3_year.py`）、跨入口（archive-detail + 页面报告 + PDF 绑同一 `archive_id`） |
| S4 ≥10 并发 + 真实多进程竞争 | 8 | 8 | 0 | 0 | 真实 10 并发跨 2 uvicorn 证据见 `test_stability_s4_process.py`；旧 `test_archive_multiprocess.py` 6 并发仍有效 |
| S5 中断/崩溃/未知/取消 | 9 | 9 | 0 | 0 | 崩溃前/后、崩溃重启幂等、真实 socket 断连已补（`test_stability_s5_crash.py`）；计费口径=外部调用账本行数 |
| S6 新增/纠正/撤回事实 | 5 | 5 | 0 | 0 | 出生资料不被事实操作改写、修订原因/差异/范围回读已补（`test_stability_s6_revision_meta.py`） |
| S7 排盘条件变更 | 6 | 6 | 0 | 0 | 改出生资料、真太阳时/子时规则、历法/节气版本均有档案链路断言（`test_stability_s7_rules.py`） |
| S8 维度影响面 | 8 | 8 | 0 | 0 | 子句全部有断言 |
| S9 证据与编造 | 11 | 11 | 0 | 0 | 语义支撑关系已落地（T1/T2 claim 支撑门，e279，`claims` 冻结进档案）；无证据不下确定结论由 `claim_support_unverified` 拒绝；修订版检索快照继承（R-24 关闭）；剩余：复用路径聊天面 `structured_summary` 不含 claims（R-25/T12，属产品行为选择） |
| S10 旁路/导出/旧版 | 5 | 5 | 0 | 0 | 波动统计可聚合、PDF 与冻结档案同源、旧版导出旧内容已补（`test_stability_s10_export.py`）；S10-3 口径见注 |

> 说明：上表是**覆盖状态**，不是验收状态。P/G 现有 **0 个子句**：S9-2「引用真实但语义不支持」与 S9-3「无证据不下确定结论」已由 T1/T2 结构化 claim 支撑门落地（e279），S9-1b 修订版检索快照由继承基版快照关闭（R-24 resolved，e279）。其余 S 判据的子句全部有断言级覆盖，但「断言级覆盖」不等于「独立审核通过」，也不等于 S 整体验收通过（r181 §3、P00 状态机）。

## S1 相同条件的重复请求与首次发布

判据原文：*相同规范化资料/规则/年份/模型/知识条件重复请求 → 已发布版本内容一致，后续正式分析请求模型调用数为 0；没有正式版时先校验再发布。*

| # | 子句 | 断言位置 | 断言内容 | 判定 |
|---|---|---|---|---|
| S1-1 | 同条件重复请求 → 已发布版本内容一致 | `tests/test_stability_s2.py::test_s2_synonym_reverse_negation_and_topic_change_are_distinct_conditions:98` | `:116` `again['reused'] is True`；`:117` `again['archive_id'] == base_archive`；`:141/142` 既有档案 `status == 'published'` 且 `narrative_text` 前后完全相同 | C |
| S1-1 | 同上（首版发布契约） | `tests/test_stability_s1.py::test_s1_first_valid_candidate_publishes_v1:104` | `:119` `status == 'published'`；`:120` `chart_version == 1`；`:121` 正文非空 | C |
| S1-2 | 后续正式分析请求模型调用数为 0 | `tests/test_stability_s2.py::test_s2_synonym_reverse_negation_and_topic_change_are_distinct_conditions:98` | `:118` `len(calls) == 1`（同文重复不再调模型）；`tests/test_stability_s2.py::test_s2_topic_change_does_not_reuse_other_topic_archive:158` `:176` 同主题同文重复 `len(calls) == 2` 不增长 | C |
| S1-3 | 没有正式版时先校验再发布 | `tests/test_stability_s1.py::test_s1_first_candidate_is_validated_before_publish:89` | `:95` 校验失败不得返回 `archive_id`；`:99/100` 该条件无 `published`；`:101` 有 `failed` 候选 | C |
| S1-3 | 同上（失败候选逐次留存） | `tests/test_stability_s1_failed_candidates.py::test_s1_failed_candidates_persist_per_attempt:63` | `:76` 不返回档号；`:85` 从未 `published`；`:87` 3 次尝试 → 3 条 `failed`；`:88` id 互异；`:90` `status == 'failed'`；`:91` 保留正文可追溯 | C |

残留（不改变本判据判定）：失败候选清理/去重策略未定 → **R-17**（r181 §4 已选定「完整规范化载荷 hash 精确去重 + attempt 逐次元数据」的方案 B，本轮给出增量方案）。

## S2 问法变化与主题隔离

判据原文：*同义不同问法、反问/否定、不同咨询主题 → 基础盘和既有核心判断不翻转；适用年份/主题不错误复用；不同解释绑定正确档案。*

| # | 子句 | 断言位置 | 断言内容 | 判定 |
|---|---|---|---|---|
| S2-1 | 既有核心判断不翻转 | `tests/test_stability_s2.py:98` | `:141/142` 新增同义/反问/否定条件后，基线档案仍 `published` 且正文逐字不变 | C |
| S2-1 | **基础盘**不翻转（行/版本/身份组） | `tests/test_stability_s2.py:98` | 同义/反问/否定四问句后：`:157–174` 区块断言 `get_chart()` 的 `chart_id/name/birth_info/chart_data/version` 与基线快照逐字段相等；`:163` `chart_versions` 仍只有 `[1]`；`:164` v1 `chart_data` 逐字节等于基线；`:166–173` 四份档案的 `A_birth` 与 `C_chart_content.chart_sha256` 均等于基线值（换问法只动请求层） | C |
| S2-2 | 同义/反问/否定/换主题不错误复用 | `tests/test_stability_s2.py:98` | `:122/123` 同义问句必新档；`:128/129` 反问必新档；`:134/136` 否定必新档；`:143–146` 新档均已发布且正文非空 | C |
| S2-2 | 换主题不跨主题复用 | `tests/test_stability_s2.py::test_s2_topic_change_does_not_reuse_other_topic_archive:158` | `:169/170` 婚姻不复用财运档案；`:171` 调用数 2；`:174/175` 同主题同文才复用；`:176` 不新增调用 | C |
| S2-3 | 不同解释绑定正确档案 | `tests/test_stability_s2.py:98` | `:149–155` 四条不同问句 → 四个互不相同的 `condition_key` | C |

S2-1 补法结果（零费用，2026-11-02 Round 193 批次 E）：直接在既有用例内加断言（未新建文件），`tests/test_stability_s2.py` **2 passed in 2.28s**；基线快照在首档发布后冻结（`:106–116` 区域），最终比对见 `:157–174`。局限（不改变判定）：只覆盖 chat 问句变化，不含「换年份后再换问法」的组合路径（年份层已由 S8 覆盖）。

## S3 真进程重启、跨会话、跨入口

判据原文：*真进程重启、跨会话、跨入口 → 读取同一持久版本；重启和服务端当前年份不悄悄重算基础盘。*

| # | 子句 | 断言位置 | 断言内容 | 判定 |
|---|---|---|---|---|
| S3-1 | 跨会话多日复用同一持久版本 | `tests/test_stability_s3.py::test_s3_aged_archive_is_reused_after_restart_without_new_calls:96` | `:111` 同条件 `archive_id` 相同；`:110` 模型调用仍为 1；`:114` `created_at` 仍为 2026-10-21（复用不刷写） | C（进程内；真进程证据见下行） |
| S3-1 | 内容与工具在复用后仍可用 | `tests/test_stability_s3.py::test_s3_aged_archive_content_and_tools_stay_available:117` | `:131` 多日后档案正文可取回；`:134` `/api/tools/zeri` 200；`:135` 工具与读取不触发模型 | C |
| S3-1 | **真进程**重启 | `tests/test_stability_s3_process.py::test_s3_real_os_process_reuses_published_archive_without_model_calls:235` | 子进程用独立解释器/独立 `importlib` 加载 api_server、仅共享 `BAZI_DB_PATH` 临时库；`:256` 子进程 `pid != 父 pid`；`:260–263` done 的 `archive_id`/`condition_key`/`reused=True`/`chart_version` 与父一致；`:265` 子进程 `model_calls == 0`；`:267` archive-detail 正文与父已发布正文逐字相等；`:270` `chart_data` sha256 不变（基础盘未重算）；`:272–280` DB 中 archives/published/model_requests 行数、`created_at`、正文长度均不变。`tests/test_stability_s3_process.py::test_s3_two_successive_real_processes_keep_one_published_version:283`：连续两真进程均 `reused=True`、0 调用（`:297–301`），前后 DB snapshot 完全相等且恰 1 份 published（`:304/305`） | C |
| S3-1 | 跨入口读取同一版本 | `tests/test_stability_s3_process.py:235`；`tests/test_p08_archive_viewer.py::test_page_report_and_pdf_read_archive_conclusions:123`；`tests/test_stability_s10_export.py::test_s10_pdf_body_bound_to_frozen_archive:275` | 真子进程经 archive-detail 读到同一发布正文（s3_process `:266/267` 逐字）；页面报告与 PDF 入口均绑定同一 `archive_id`（p08 `:130/131` 页面渲染 `archive_id` 一致；`:139/148/151` PDF 任务完成），PDF 封面 meta 绑定 `archive_id` 末 8 位/`命盘 v1`/`状态 published`（s10_export `:306–309`）、正文含档案冻结结论（`:302–303`）、重复导出逐字一致（`:290`）。入口范围：HTTP chat、archive-detail、页面报告、PDF（`mcp_server.py` 无档案读接口，仅排盘/检索工具；桌面端复用同一 HTTP API） | C |
| S3-2 | 服务端当前年份不悄悄重算基础盘 | `tests/test_stability_s3_year.py::test_server_year_rollover_does_not_recompute_base_chart:131` | 把 `api.date` 换成返回 2027-06-15 的假日期（`:142/143`）后请求同一条件：`:152` 同 `archive_id`；`:153/154` 同 `condition_key` 且 `reused=True`；`:155` 无新模型调用；`:157/158` `chart_data`/`chart_version` 与跨年前逐字节相等；`:159` 无新 `chart_version`；`:160–162` 条件因子逐字节不变且不含 `current_year`；`:163/164` `created_at`/`published_at` 不被刷写；`:165/166` 档案数/请求数不变。负向护栏：复用路径把 `api.compute_chart` 换成「被调用即失败」（`:145–149`），跨年复用仍通过 → 复用不重算基础盘。`test_condition_identity_is_stable_across_two_server_years:169`：两个服务端年份下 `condition_key`/`condition_factors` 相同、`A_birth.year==1987`、`period` 为空 | C（chat 条件；period 分析的目标年份由请求显式给出，未在跨年时钟下重测） |

补法结果（2026-11-02 Round 193）：`tests/test_stability_s3_process.py`（2 passed）覆盖真进程重启/复用；`tests/test_stability_s3_year.py`（2 passed）用假日期 2027 覆盖「服务端当前年份不重算基础盘/不进条件身份」并加 `compute_chart` 负向护栏；跨入口由 archive-detail + 页面报告 + PDF 三入口绑定同一 `archive_id` 覆盖（见上表，MCP 无档案读面已记录）。

## S4 ≥10 并发同条件与真实多进程竞争

判据原文：*至少 10 个并发同条件请求 → 合并生成、至多一个正式发布、全部同一版本；增加真实多进程竞争测试，不能仅测同协程锁。*

| # | 子句 | 断言位置 | 断言内容 | 判定 |
|---|---|---|---|---|
| S4-1 | ≥10 并发合并生成 | `tests/test_stability_s4.py::test_s4_ten_concurrent_same_condition_generates_once:77` | `:106` 真实生成调用恰好 1 次；`:108` 至少一个非复用（有真正生成者）；`:109` ≥8 个请求复用 | C |
| S4-1 | ≥10 并发跨真实多进程合并生成 | `tests/test_stability_s4_process.py::test_ten_concurrent_requests_two_processes_publish_exactly_one_archive:229` | 2 个真实 uvicorn 进程 + barrier 对齐 10 请求（5+5）；`:263` `analyses == 10`（全部被服务）；`:276` 真实生成方 1–2 个；`:277/280/281` `model_requests` 行数 == 生成方数且全 succeeded、losers == owners−1 | C |
| S4-2 | 全部同一版本 | `tests/test_stability_s4.py:77` | `:104` 10 个响应的 `archive_id` 集合大小为 1；`:113` 该档案 `status == 'published'` 且正文非空 | C |
| S4-2 | 跨进程 10 并发同一版本/同条件 | `tests/test_stability_s4_process.py:229` | `:238/240–242` 10 个响应都带 archive_id/condition_key 且 reused 合法；`:246–248` archive_id/condition_key/chart_version 三个集合各自大小为 1；`:260–262` 响应与 DB winner 一致；`:301–308` 第二批 10 并发全 `reused=True`、同一 archive_id、不新增档案/请求 | C |
| S4-3 | 至多一个正式发布 | `tests/test_archive_multiprocess.py::test_two_processes_publish_single_archive:112` | `:141` 该条件在 DB 中 `published` 档案恰好 1 条；`:152` 无残留 `validated`；`:159` 落败候选 `archive_events` 含 `superseded_by:` | C |
| S4-3 | 并发窗口内无双发布/无空正文 | `tests/test_stability_s4_process.py:229` | `:254` DB 恰 1 份 published 且 id 属于响应集合；`:266` statuses ⊆ {published, superseded}（无 candidate/validated 残留）；`:270` 每份 superseded 事件含 `superseded_by:`；`:287–289` 10ms 轮询采样 `max_published <= 1`、`empty_published == 0`、无读错误；`:294` published 正文 == 完整确定性桩输出（非截断/空） | C |
| S4-4 | 真实多进程竞争（非仅同协程锁） | `tests/test_archive_multiprocess.py:112`（fixture `two_servers:83`）+ `tests/test_stability_s4_process.py:229` | 前者：`tests/mp_archive_server.py` 起 **2 个真实 uvicorn 进程**、共享同一临时 SQLite（`BAZI_DB_PATH`），6 个请求跨进程并发；`:121` 响应 `archive_id` 唯一；`:122` 无 `done=False`；`:125` `condition_key` 唯一；`:145/146` 响应与 DB 一致。后者把并发提到 **10 请求 2 进程**并加 10ms 双发布采样 | C |
| S4-5 | 多进程并发初始化不崩（R-13 回归） | `tests/test_stability_s4.py::test_s4_two_processes_init_same_db_concurrently:117` | `:138` 两个子进程 `returncode == 0`；`:139` 均输出 `ok` | C（辅助护栏，不能单独代表 S4） |

结论：r181 §3 指出的「两进程只测 init_db」**在 `test_stability_s4.py` 内成立，但不覆盖全仓**——真实多进程生成/发布竞争证据一直存在于 `tests/test_archive_multiprocess.py`，且在本轮基线中实跑通过（49 passed 含该文件）。本表据此纠正 `quality-gates.md` 的旧表述；teammate 仍会补一条 **10 进程**同条件竞争用例，把并发规模也拉到判据下限。

## S5 中断、崩溃、响应未知、取消

判据原文：*生成中断、发布前后崩溃、响应未知、取消 → 已发布结果不丢，半成品不发布；有恢复/幂等和调用不确定记录，不盲目重复收费。*

| # | 子句 | 断言位置 | 断言内容 | 判定 |
|---|---|---|---|---|
| S5-1 | 半成品不发布（上游报错） | `tests/test_stability_s5.py::test_s5_upstream_error_does_not_publish:79` | `:94` 报错响应无 `archive_id`；`:98` 该条件无 `published`；`:95` 错误经 ⚠️ 传到前端；`:99` 只调用 1 次；`:100` in-flight 释放 | C |
| S5-1 | 半成品不发布（生成器异常） | `tests/test_stability_s5.py::test_s5_generator_crash_releases_inflight_and_retry_works:103` | `:117` 无已发布档案；`:119` in-flight 释放；`:129` 崩溃后同条件可重试成功；`:130` 尝试 2 次；`:131` in-flight 空 | C |
| S5-1 | 半成品不发布（账本侧） | `tests/test_model_request_ledger.py::test_crashed_stream_is_recorded_and_publishes_nothing:49` | `:58` 记录「生成中断」；`:61` 档案表空；`:66` `status='failed'`；`:67` 错误含 `RuntimeError` | C |
| S5-2 | 已发布结果不丢（发布后崩溃 → 重启） | `tests/test_stability_s5_crash.py::test_crash_after_publish_keeps_published_archive_and_never_recharges:243` | 真子进程在 publish 提交后 `os._exit(9)`：`:251/253/255` 崩溃后仍有且仅有 1 份 `published` 且正文==完整桩文本；`:262/264/265` 账本已 `succeeded`（结算先于发布）；`:270/271` 重启后该行逐字段不变；`:275–277` 结算过的请求不被改写/重发；`:284–290` 同条件再请求 `reused=True`、同档同版本、0 新增请求、0 第二版本 | C |
| S5-2b | 半成品不发布（生成中崩溃 → 重启） | `tests/test_stability_s5_crash.py::test_crash_during_generation_publishes_nothing_and_retry_charges_once:189` | 真子进程流式生成中途 `os._exit(9)`：`:196` 档案表 0 行（candidate/validated/published 皆无）；`:198–203` 仅 1 条 `pending` 且条件身份/chart 已记录；`:208–214` 重启把 pending 恢复为 `unknown`+`recovered_after_restart`，不谎报成功 | C |
| S5-3 | 响应未知的恢复/幂等（真崩溃重启） | `tests/test_stability_s5_crash.py:189` | `:208–214` 真进程崩溃留下的 `pending` 在重启 startup `recover_stale_model_requests(0)` 后变 `unknown`+`recovered_after_restart`+`finished_at`；`:218–232` 显式重试只新增 1 条 `succeeded`，旧记录保持 `unknown` 不被改写；`tests/test_model_request_ledger.py:91` 仍提供「重复恢复 `recovered==0`」幂等断言 | C |
| S5-4 | 调用不确定记录可查 | `tests/test_model_request_ledger.py:49`、`:91` | `:66/67` 失败原因落库；`:99/100` unknown + 恢复原因落库；`tests/test_model_request_ledger.py::test_requests_endpoint_filters_and_rejects_unknown_status:107` `:116/121/124` 可按状态查询、非法状态 422 | C |
| S5-5 | 不盲目重复收费 | `tests/test_stability_s5_crash.py:189`、`:243`、`:293` | `:222` 崩溃+显式重试合计**恰好 2 条** requests（1 unknown + 1 succeeded，不多不少）；`:228` 崩溃那条永不改判成功；`:283` 发布后崩溃重启再请求不新增 model_request；`:347–349` 真实 socket 断连后重试要么复用（0 新增调用）要么新增 1 次成功调用，绝不重复结算 | C（口径：产品无按次计费金额字段，按「外部调用账本行数」计费口径断言；见下方说明） |
| S5-6 | 取消/断连（真实 socket） | `tests/test_stability_s5_crash.py::test_real_socket_disconnect_does_not_break_publish_or_recharge:293` | 真 uvicorn + 慢速流，读到 120B 后关闭 socket：`:308` 确认真实读到流；`:322/323` 该请求恰 1 次外部调用、档案 ≤1；`:328` 重试 <30s 不被单飞卡死；`:332–337` 最终恰 1 份 published 且正文==完整桩文本（无半成品）；`:345/348` 账本结局只允许「pending+succeeded」或「单个 succeeded」；重启后 pending 全部转 unknown（`:356`）且已发布档不变（`:360/361`）。既有 `tests/test_stability_s5.py:169`（`:190` 同进程断连释放 in-flight）仍有效 | C |

补法结果（零费用，2026-11-02 Round 193 批次 B）：`tests/test_stability_s5_crash.py` 3 用例 **3 passed in 9.29s** + 子进程脚本 `tests/s5_crash_server.py`（`before_publish`/`after_publish`/`slow` 三种桩模式，零外呼）。

计费口径说明（不改变判定）：产品当前**没有**按次金额账本，`model_requests` 是唯一的「外部调用是否发生」审计表（`model_outputs.cost_estimate` 在 API 主链路未写入）。因此 S5-5 的「不重复收费」以「崩溃/恢复/重试后 `model_requests` 行数与状态」为可验证代理指标；金额级断言必须等计费字段接入产品后才可能，属超出本 goal §8.2 字面范围的增强，**不作为本轮准入条件**。

## S6 咨询事实的新增、纠正、撤回

判据原文：*新增/纠正/撤回咨询事实 → 不篡改出生资料；候选修订有原因/差异/范围；旧版本仍可回读。*

| # | 子句 | 断言位置 | 断言内容 | 判定 |
|---|---|---|---|---|
| S6-1 | 新增事实 → 新条件/新档案，旧档不动 | `tests/test_stability_s6.py::test_s6_add_fact_creates_new_condition_and_preserves_old:86` | `:102` 条件身份改变；`:103` 新档号；`:104` 生成 2 次；`:107/108/109` 旧档案正文/状态/全字段不变 | C |
| S6-1 | 撤回 → 审计 + 幂等 + 恢复原条件复用 | `tests/test_stability_s6.py::test_s6_retraction_is_audited_and_idempotent:133` | `:117` `status='retracted'`；`:118` `retract_reason` 保留；`:122` 活动事实集为空；`:127` 条件身份恢复为 key1；`:128` 复用旧档案；`:129` 复用不新增生成；`:145` 审计含 `fact_retracted`；`:150` 撤回不存在事实 404 | C |
| S6-2 | 不篡改出生资料 | `tests/test_stability_s6_revision_meta.py::test_s6_fact_layer_does_not_rewrite_birth_rows:110` | 新增事实+撤回事实+生成第二条件档案后：`:137/138` sqlite3 直读 `charts` 行与 `chart_versions` 行逐字段不变；`:139/140` `GET /api/charts/{id}/data` 与 `/versions/1` 响应不变；`:148–150` 新档 `condition_factors['A_birth']` 与 `C_chart_content.chart_sha256` 与旧档相等；`:151/152` `H_facts.fact_set_hash` 必须变化（证明动的是事实层）；`:144` 条件身份随事实改变 | C |
| S6-3 | 候选修订有原因/差异/范围 | `tests/test_stability_s6_revision_meta.py::test_s6_revision_candidate_records_reason_diff_scope:157` | `:174` `reason` 原样回读；`:175` `fact_ids`；`:177–183` `diff_json` 五键（`base_archive_id`/`base_condition_key`/`added_facts` 含 key+value/`impact_scope`/`status_effect='proposal_only:published_archive_content_unchanged'`）；`:186/187` `impact_scope` 三段（`period_analysis_only:topic=wealth`、`base_chart_unchanged:True`、`birth_info_immutable:True`）；`:193/194` 列表接口回读一致；`:199–201` 空 reason 422 且不留候选。发布侧 `test_s6_revision_publish_keeps_old_version_readable:204`：`:233` 旧档 `superseded`；`:236` 冻结字段不变；`:239/240` 旧正文原样；`:244–248` 修订落 `published`+`new_archive_id`+`decided_by='user'`+时间戳；`:254–256` 七组因子不变而 `H_facts` 变；`:262` superseded 档再提修订 409 | C |
| S6-4 | 旧版本仍可回读 | `tests/test_stability_s6.py:86`、`tests/test_stability_s8_chain.py::test_s8_chain_of_revisions_accumulates_only_fact_layer:96` | s6 `:107/108/109` 旧档正文/状态不变；s8_chain `:109` 旧版 `superseded`；`:128` v1 正文原样；`tests/test_stability_s8_revision.py::test_s8_invalid_revision_candidate_has_no_side_effects:113` `:132` 非法候选下原档逐字段不变 | C |

## S7 排盘条件变更 → 新版本 + 旧结果留存

判据原文：*改出生资料、真太阳时/子时规则、历法后端/节气版本 → 新 chart_version 和条件身份；旧结果保留，不能同 ID 改内容。*

| # | 子句 | 断言位置 | 断言内容 | 判定 |
|---|---|---|---|---|
| S7-1 | 改出生资料 → 新 `chart_version`，旧版不可变 | `tests/test_chart_versions.py::test_old_archive_keeps_old_chart_version:105` | `:115` 旧档案 `chart_version == 1`；`:125` 保存新出生资料后 `version == 2`；`:127` `get_chart_version(chart_id, 1)['chart_data'] == old_chart` | C |
| S7-1 | 旧结果保留：旧档案按旧命盘渲染，新条件另建档案 | `tests/test_chart_versions.py:105` | `:131` `_chart_for_archive(...) == old_chart`；`:141` 旧档报告 ≠ 当前报告；`:146/147` 新条件 `reused is False` 且新档号；`:149` 新档 `chart_version == 2` | C |
| S7-2 | 真太阳时/子时**规则**变化 → 新版本+旧留存 | `tests/test_stability_s7_rules.py::test_s7_zi_hour_rule_change_bumps_version_and_keeps_old_archive:116` | 子时换日规则改（`ZI_HOUR_SWITCH_HOUR=24` + `CALC_PROFILE` 改口径）：`:140` 同 `chart_id`；`:142` 日柱变；`:146` `version == 2`；`:148` v1 日柱仍是旧值；`:150` 版本列表 `[2,1]`；`:153` 新条件 `reused is False`；`:157` 新档 `chart_version == 2`；`:158` 新 `condition_key`；`:159` 新 `B_calc_profile.profile`；`:160` 正文随盘变；`:164–168` 旧档 `chart_version/condition_key/正文/status` 不变且 v1 盘可回读 | C |
| S7-2 | 真太阳时校正规则变化 → 新版本+旧留存 | `tests/test_stability_s7_rules.py::test_s7_true_solar_rule_change_bumps_version_and_keeps_old_archive:171` | `:178/179` 基线 `longitude_correction` 且校正非 0；`:195` 同 `chart_id`；`:197–200` 规则改后 `no_correction`、`unavailable`、`adjusted_time` 变；`:202` 时辰变；`:205` `version == 2`；`:206` v1 `true_solar_info` 原样；`:209` 新条件 `reused is False`；`:211–213` 新档 `chart_version == 2`、新身份、`C_chart_content.chart_sha256` 变；`:217–220` 旧档 `chart_version/condition_key/正文/status` 不变 | C |
| S7-3 | 历法后端/节气版本变化 → 新版本+旧留存 | `tests/test_stability_s7_rules.py::test_s7_calendar_backend_version_change_bumps_version_and_identity:223` | `:229` 基线 `calc_version`；`:246` 同 `chart_id`；`:247` 柱法未变；`:248/249` 新 `calc_version`/`lunar_backend`；`:250` `version == 2`；`:251` v1 `calc_version` 原样；`:255` 新条件 `reused is False`；`:257–260` 新档 `chart_version == 2`、新身份、`B_calc_profile` 与 `C` 均变；`:264–268` 旧档一致且 `status='published'` | C |
| S7-4 | 不能同 ID 改内容 | `tests/test_chart_versions.py::test_content_change_creates_new_immutable_version:92` | `:96/97` 内容变 → version 1→2；`:99/100` v1 内容仍是 `chart1`；`:101/102` 当前内容为 `chart2` | C |

补法结果（零费用，2026-11-02 Round 193 批次 A）：`tests/test_stability_s7_rules.py` 3 用例 **3 passed in 2.24s**——用真实 `/api/chart`+聊天发布链路，monkeypatch 规则/口径后断言 version 递增、旧档 `chart_version`/正文不变、新条件身份与旧条件不相等。局限（不改变判定）：规则切换以进程内 monkeypatch 模拟，未验「真实升级安装后旧库启动」路径；该路径仍属 R-16 安装升级批次。

## S8 年份/模型/prompt/知识/检索切换的影响面

判据原文：*切年份、换 provider/model/prompt/规则/知识/检索 → 对应身份变化，新候选独立校验；基础层与时段层影响范围正确，无错误复用。*

| # | 子句 | 断言位置 | 断言内容 | 判定 |
|---|---|---|---|---|
| S8-1 | 切年份 → 身份变化，基础层变、时段层按规则 | `tests/test_stability_s8.py::test_s8_year_changes_base_layer_but_period_change_does_not:119` | `:130` 换年份身份变；`:133` A/C 层 `chart_sha256` 变；`:138` 换时段身份变；`:139` 仅换时段时 `C_chart_content` 不变 | C |
| S8-1 | 年份复用是「按条件」不是「按年」 | `tests/test_stability_s8_years.py::test_s8_years_reuse_is_per_condition_not_per_year:121` | `:138` 首年生成 1 次；`:142` 同条件复用不新增；`:147` 换年份必新生成 | C |
| S8-1 | 同提问下知识/prompt/请求组不随年份漂移 | `tests/test_stability_s8_years.py::test_s8_years_keep_knowledge_prompt_request_groups_fixed:96` | `:109` 每年身份互异；`:113` C 层 sha 逐年不同；`:118` D/E/F/G/H 五组对同一提问完全一致 | C |
| S8-2 | 换 provider/model/prompt/知识/检索 → 对应组单独变 | `tests/test_stability_s8.py::test_s8_provider_and_model_change_provider_group_only:61` `:72/74/75`；`test_s8_prompt_version_change_is_isolated:78` `:95/96`；`test_s8_knowledge_and_retrieval_change_isolated:99` `:113/114/115/116` | 身份变化，且只有目标因子组变化，其余组保持不变 | C |
| S8-2 | 切回原配置必须复现原身份（无残留漂移） | `tests/test_stability_s8.py::test_s8_same_inputs_reuse_and_revert_reproduces_identity:143` | `:151` 同条件同身份；`:155` 切换后不同；`:159` 切回必须复现原身份 | C |
| S8-3 | 新候选独立校验（非法候选零副作用） | `tests/test_stability_s8_revision.py::test_s8_invalid_revision_candidate_has_no_side_effects:113` | `:129` 422；`:132` 原档案逐字段不变；`:134` 修订仍 `proposed`；`:135` 不指向新档；`:137` `published` 数不变 | C |
| S8-3 | 修订链只累积事实层 | `tests/test_stability_s8_chain.py::test_s8_chain_of_revisions_accumulates_only_fact_layer:96` | `:107` 三版互异；`:110` v3 `published`；`:118` 其余七组不变；`:119` H 变；`:120` `chart_version` 不变；`:126` v2→v3 仅事实层变 | C |
| S8-3 | 修订必须以已发布版为起点 | `tests/test_stability_s8_chain.py::test_s8_revision_requires_published_base:131` | `:140` 用被取代的 v1 作起点 → 409；`:146` 不存在档案 → 404；`:151` v3 仍 `published` | C |

残留（不改变判定）：1900 以前年份、时辰未知/真太阳时等非常规**输入**未覆盖——这属于 S7-2 的输入侧，按 S7 补测计划一并处理。

## S9 证据状态、编造与误用

判据原文：*证据 empty/failed/conflicting、模型编造或误用真实引用 → 状态可区分；保持 uncertain 或拒绝错误候选；不得无证据输出确定结论。*

| # | 子句 | 断言位置 | 断言内容 | 判定 |
|---|---|---|---|---|
| S9-1 | empty/failed/conflicting 状态可区分 | `tests/test_stability_s9_states.py::test_s9_state_ok_has_no_degraded_flag:119` | `:124` `degraded == ''`；`:127` `state='ok'`；`:128` count≥1；`:129` `evidence_hash` | C |
| S9-1 | empty 不得静默当 ok | `tests/test_stability_s9_states.py::test_s9_state_empty_is_recorded_not_silently_ok:132` | `:136` `degraded=='知识检索为空'`；`:139` `state='empty'`；`:140` count==0；`:141` 仍 `published` | C |
| S9-1 | failed 保留错误文本 | `tests/test_stability_s9_states.py::test_s9_state_failed_keeps_error_text:144` | `:148` `degraded=='知识检索失败'`；`:151` `state='failed'`；`:152` error 含 `'kb backend down'`；`:153` count==0 | C |
| S9-1 | conflicting 冲突对随档案冻结并提示 | `tests/test_stability_s9_states.py::test_s9_conflict_pairs_are_surfaced_with_note:156` | `:162` 规则集冻结；`:164` 冲突对登记；`:165` `conflict_note` 以「流派冲突」开头；`:166` 含「两法并列保留」 | C |
| S9-1b | 「检索随档案冻结」对**修订版**档案同样成立 | `tests/test_q5_core_content_consistency.py::test_revision_with_new_wording_keeps_core_bytes` | `:152` 起断言修订版 `evidence_json` 含 `knowledge_retrieval` 且 `state`/`evidence_snapshot.items` 与基版一致（`test_s9_claim_support.py::test_revision_publishes_with_inherited_snapshot:400` 同断言）；产品侧 `api_server.py:2193-2199` 继承基版冻结快照 | C（e279，R-24 已关闭） |
| S9-2 | 编造引用 → 拒绝 | `tests/test_analysis_validator.py::test_unknown_citation_rejected:75` | `:82` `unknown_citation` 阻断；`tests/test_analysis_validator.py::test_misquoted_citation_rejected:85` `:92` `citation_misquote` 阻断 | C（校验器单元级） |
| S9-2 | 真实引用 + 结论与预分析冲突 → 拒绝 | `tests/test_stability_s9_semantic.py::test_s9_real_citation_supporting_flipped_conclusion_is_rejected:139` | `:143` 前置 `grade==身弱`；`:153/154` 引用 id 与引文逐字自检；`:161` SSE `archive_id is None`；`:165` 无 error 事件；`:168/169` failed 档案存在；`:172/173` 拒绝码精确 `validator:base_judgment_flip`；`:176` actor=validator；`:177` 被拒正文原文冻结；`:178/179` 该条件与图表均无 published。正控 `test_s9_real_citation_with_aligned_conclusion_publishes:183`（`:196/:203/:206/:207/:209` 同引用链结论一致即发布） | C |
| S9-2 | 「身强」grade 的翻转也必须被拦 | `tests/test_stability_s9_semantic.py::test_s9_wangshuai_flip_detected_for_shen_qiang_base:269` | 前置 `:271` grade==身强；`:272` token 已在词表；`:278/279` `not check.ok` 且码 `base_judgment_flip`；`:283` 不返回档号；`:286/288` failed 档案与该拒绝码。**产品修复 e238**：`analysis_validator.py:35-37` `WANG_SHUAI_TOKENS`/`WANG_STRONG` 增补「身强」（原缺口：auto_analyzer.py:60-63 产出「身强」但校验词表只认「身旺」） | C |
| S9-2 | **引用真实但语义不支持** → 拒绝/uncertain | `tests/test_s9_claim_support.py::test_real_but_irrelevant_citation_rejected:131` + `tests/test_stability_s9_semantic.py:293` | `:137/141` 引文 id 与逐字命中真实、但 claim 与引文 span 无支撑关系 → 拒绝码 `validator:claim_support_missing`；`:150/151` 无 published；原「缺口现状」断言已改为正确行为断言。支撑关系实现：`analysis_validator.py:416 _apply_quote_support` / `:747` 支撑门 | C（e279） |
| S9-3 | 不得无证据输出确定结论 | `tests/test_s9_claim_support.py::test_local_facts_with_empty_retrieval_pass:71`、`::test_unverified_deterministic_claim_rejected:85`、`::test_missing_retrieval_state_not_default_ok:148`、`::test_non_ok_retrieval_state_rejects_external_support:165` | `:78` 仅命盘事实/本地规则支撑→确定性结论仍发布（RAG empty 不失效）；`:92/95` 无支撑 claim → `claim_support_unverified` 拒绝；`:155` 缺 state 归一 `unknown` 不得默认 ok；`:172/175` failed/conflicting 阻断。产品入口 `api_server.py:1956/1970` 传冻结 state | C（e279） |
| S9-4 | 判断↔证据↔版本可追溯 | `tests/test_stability_s9.py::test_s9_judgments_map_to_evidence_records:91` | `:109` 每条判断能对上证据记录；`:111` evidence 非空；`:112` 能追到 `rule_id/rule_source`；`test_s9_arithmetic_versions_traceable:135` `:143/144/149/153/156/158/161/162/163` 八组因子与 `chart_version/evidence_sha256/retrieval_state` 齐全 | C |

## S10 旁路生成、离线导出、导出旧版

判据原文：*缓存旁路重复生成、离线导出、导出旧版 → 旁路不污染生产，原始波动可统计；离线/重复 PDF 正文与档案一致，旧版始终导出旧内容。*

| # | 子句 | 断言位置 | 断言内容 | 判定 |
|---|---|---|---|---|
| S10-1 | 旁路只写自己的目录，不碰用户目录/产品库 | `tests/test_stability_s10.py::test_s10_bypass_writes_only_its_own_dirs:77` | `:87` rc=0；`:91` 用户目录前后一致；`:94` 不建产品库；`:96/97/98` 明细/账本/usage 均在 `--out-dir`/`--ledger`；`:106/107` 仓库根无旁路文件 | C |
| S10-1 | 既有产品库字节不变 | `tests/test_stability_s10.py::test_s10_bypass_does_not_touch_existing_product_db:110` | `:120` rc=0；`:121` 既有产品库 `sha256` 前后一致 | C |
| S10-2 | 原始波动可统计（调用/费用账本） | `tests/test_stability_s10_export.py::test_s10_raw_call_variance_is_aggregatable:190` | 真实跑 `scripts/p081_exec_runner.py`（假 provider，3 runs，零外呼）：`:216–223` 3 次调用 ↔ 3 `reserve`/3 `settle`；`:224/225` reserve 无 `cost_usd` 且预留上限一致；`:227` `call_id` 前缀可归属批次；`:231` settle usage 逐 run 一致；`:236–238` 三次费用互不相同且 `max>min`、`statistics.pstdev>0`；`:242–245` `spent_usd`/`committed_usd` == Σsettle 且 `reserved_usd==0`；`:247/248` 均值/极差口径；`:252–255` `run*.json` usage 与账本对账；`:258–262` `<ledger>.usage_audit.jsonl` 与 settle 逐条一致；`:268–271` 用户目录树不变/不建 `bazi_data.db`/仓库根无旁路产物 | C |
| S10-3 | 离线/重复 PDF 正文与档案一致 | `tests/test_stability_s10_export.py::test_s10_pdf_body_bound_to_frozen_archive:275`（另 `tests/test_p07_render_consistency.py:66` `:81/82`、`tests/test_p08_archive_viewer.py:123` `:139/148/151`） | 同档两次导出 pypdf 抽文本**逐字相等**（`:290`）；报告 11 个 `## ` 标题逐个出现在 PDF（`:293–296`）；档案冻结结论 `pattern.name`/`verdict`/`wangshuai.total` 出现在正文（`:302–303`）；封面 meta 唯一且绑定 `archive_id` 末 8 位/`命盘 v1`/`状态 published`（`:306–309`）；**显式断言 `narrative_text` 不在 PDF**（`:311`）。**口径注**：PDF 正文来源=档案冻结 `structured_json['local_analysis']` + `chart_version` 命盘，聊天 `narrative_text` 按产品设计不进 PDF——「与档案一致」按此口径判定；字面「PDF 正文==narrative_text」不成立，见待裁定 T3 | C（口径见注） |
| S10-4 | 旧版始终导出旧内容 | `tests/test_stability_s10_export.py::test_s10_old_version_pdf_unchanged_after_new_revision:314` | v1 导出 → 新增事实并发布 v2 → 再导 v1：去掉封面 meta 行后正文与发布前**逐行相等**（`:353`）；封面仍绑 v1 末 8 位且 `状态 superseded`，不含 v2 档号与修订标记（`:356–359`）；v2 导出含 v2 档号/`状态 published`/两个修订标记且正文 ≠ v1（`:363–367`）；再导 v1 仍等于最初正文（`:371`）。历史证据 e23 仅作旁证 | C |

## 剩余未闭合（需裁定或产品改造，不是“再补测试”能闭合）

| 项 | 子句 | 现状 | 需要什么 | 待裁定 |
|---|---|---|---|---|
| T1 | S9-3 不得无证据输出确定结论 | **已实施（e279）**：`retrieval.state` 归一（ok/empty/failed/conflicting/unknown）进 `validate_candidate`，无支撑确定性 claim 拒绝（`claim_support_unverified`/`_missing`）；本地命盘事实/规则支撑的确定性结论不因 RAG 空失效 | C（e279） |
| T2 | S9-2 引用真实但语义不支持 → 拒绝/uncertain | **已实施（e279）**：`analysis_validator.py:460 _build_claims` + `:416 _apply_quote_support` + `:747` 支撑门，claim 绑定 evidence id/version/span 并逐字校验，真实但无关引文 → `claim_support_missing` | C（e279） |
| T3 | S10-3「PDF 正文与档案一致」口径 | 已断言：重复导出逐字一致、正文覆盖报告章节、含冻结结论字段、封面绑 `archive_id`/状态；并显式断言 `narrative_text` 不在 PDF | 若审核方要求字面「PDF 正文 == 聊天 `narrative_text`」，需产品改造 PDF 渲染来源 | 口径裁定（当前按「与档案冻结数据一致」判定 C） |
| R-24 | S9-1b 修订版档案检索快照 | **已关闭（e279）**：`_publish_revision_archive` 继承基版 `evidence_snapshot` 与 `knowledge_retrieval`，修订版 `retrieval_state` 与基版一致 | resolved |

## 补测批次执行记录（Round 193）

| 批次 | 文件 | 覆盖子句 | 实跑 |
|---|---|---|---|
| 真进程 | `tests/test_stability_s3_process.py`、`tests/test_stability_s4_process.py` | S3-1 真进程、S4 跨进程 10 并发 | 3 passed 6.07s（另 `test_archive_multiprocess.py` 1 passed） |
| S3-2 | `tests/test_stability_s3_year.py` | S3-2 服务端年份漂移 | 2 passed 1.38s |
| A | `tests/test_stability_s7_rules.py` | S7-2、S7-3 | 3 passed 2.24s |
| B | `tests/test_stability_s5_crash.py`（+`tests/s5_crash_server.py`） | S5-2/2b/3/5/6 | 3 passed 9.29s |
| C | `tests/test_stability_s9_semantic.py` | S9-2 冲突/身强、S9-3 现状、语义支撑缺口 | 6 passed 2.59s |
| D | `tests/test_stability_s6_revision_meta.py`、`tests/test_stability_s10_export.py` | S6-2/S6-3、S10-2/3/4 | 6 passed 11.22s |
| E | `tests/test_stability_s2.py`（就地加断言） | S2-1 | 2 passed 2.28s |
| 全量基线 | 上述全部 + 既有稳定性文件 + 多进程 + 评分 | S1–S10 | **72 passed 61.54s exit 0**（e238） |

> 每批完成后：重跑基线 → 更新本表判定与断言行 → 登记新证据 → `python scripts/check_ledger_consistency.py` 自洽 → 再提交独立审核；**不自行把 S 判据改「已验证」**。本轮另含一处产品修复（`analysis_validator.py` 旺衰词表增补「身强」，见 S9-2 行），已绑定回归用例与基线。
