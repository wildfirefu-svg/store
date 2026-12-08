# G-R1 合成覆盖对账（批次 14）

日期：2026-10-03（批次 35 收尾对账更新）。此表为源码、测试断言和突变清单对账，不是规格冻结。
依据：[规格 v0.4](../../docs/superpowers/plans/notes/classic-distillation-m0/2026-09-17-01/2026-09-22-q3-gr1-registration-spec-draft.md)，
原始字节 SHA-256：`36a49473951d7215e20016a37eca7a1d84d0727a7a5b7a0c260e2dafe5ffa485`。
所有测试引用位于本目录 tests/；生产文件、真实 A/S 和复审规格均不在修改范围内。

批次 13 的历史运行证据为 549 passed、70 项突变全部检出；数量不代表下表
全部要求完成。合成确认回调、SyntheticDecision 和独立内存见证均非真实信任锚。
目录隔离不等于 OS 权限隔离；本表没有远端 CI 或 Windows 部署认证结论。
批次 14 重新运行全实验：549 passed（18.25s），ruff E9/F 通过；未重跑 70 项突变。
另以 AST 核对表中 39 个唯一测试引用均存在，GR 主表按序恰含 24 项。
批次 15 新增 12 项状态对照，当前全实验 561 passed（24.18s），ruff E9/F 通过。
四项新定向内存突变已分别检出并纳入运行器；未重跑原 70 项，不宣称 74 项整体已通过。
批次 16 再增 9 项，当前全实验 570 passed（20.76s），ruff E9/F 通过；三项
历史/重试定向突变已检出。运行器累计 77 项，未作本轮全量突变通过声明。
批次 17 新增两种受控并发顺序，当前全实验 572 passed（20.98s），ruff E9/F
通过；删除 apply 串行锁的定向突变两项均失败。累计 78 项未本轮全量重跑。
批次 18 新增两项查询/写入交错对照，当前全实验 574 passed（21.84s），ruff
E9/F 通过；删查询锁突变两项混合快照均检出。累计 79 项未本轮全量重跑。
批次 19 新增六项部分尾截断对照，当前全实验 580 passed（24.82s），ruff E9/F
通过；吞错伪造成功、删除恢复锁存两项定向突变检出。累计 81 项未本轮全量重跑。
批次 20 新增两条完整本体路径并补无关恢复 revision 对照，全实验 582 passed
（35.15s），ruff E9/F 通过；九项专项突变定向检出后，统一运行累计 90 项，
基线通过、90 项全部 killed=true、退出码 0。44 个唯一测试引用经 AST 核对存在。
首次全实验默认临时根权限错误为 setup errors；独立 UUID 临时根重跑通过。
此累计结果仅覆盖运行器中列明的合成错误实现，不解除下表的适配/部署缺口。
批次 21 新增 QueryResponse 纯字节解析与 66 项测试，全实验 648 passed（22.19s），
ruff E9/F 通过。八项消费侧删门突变定向检出，运行器累计 98 项；既有 90 项
仅保留批次 20 的统一运行证据，本批不宣称 98 项统一重跑。请求绑定不能代替
对端认证；响应未携带的锁存历史与依赖闭包完整性仍依赖控制端重放和可信通道。
批次 22 增加管理响应校验与 32 项测试，全实验 680 passed（29.51s），ruff
E9/F 通过；六项新突变和八项受共用检查调整影响的旧突变全部定向检出。
104 项清单的名称及替换锚唯一性已核对，未统一运行累计 104 项。
批次 23 新增错误结果和离线 CLI，聚焦 82 passed，全实验 762 passed（27.95s），
ruff E9/F 通过；八项新突变定向检出。累计 112 项未统一重跑，已核对名称/锚唯一。
实际 CLI 子进程证据仅证明捕获响应的消费和 exit 映射，不证明对端认证或事务执行。
批次 24 增加 TaskScope/RoleGrant 的来源组合和 38 项测试，聚焦 117 passed，
全实验 800 passed（31.56s），ruff E9/F 通过。六项新内存突变定向检出，累计
118 项未统一重跑。声明消息完整等值与实读快照不证明任命语义或治理初始化；
scope/role 初始登记和恢复决定仍依赖合成 oracle，不据此关闭来源/角色门。
批次 25 新增四动作 state_change 来源适配及 31 项测试，聚焦 115 passed，
全实验 831 passed（29.87s），ruff E9/F 通过。六项新突变定向检出；累计
124 项未统一运行。已验消息与请求进入显式 assess 替身，不以 SourceCheck
verified 自动当新决定；语义、顺序、完整资格/依赖推导仍有合成 oracle 边界。
批次 26 本轮统一运行全部 124 项突变：基线通过、各项 killed=true 且 exit=1，
最终退出 0；另跑全实验 831 passed（28.58s），ruff E9/F 通过。运行前后
41 个代码/测试/pytest.ini 输入摘要全等；124 个名称/替换锚、55 个有效测试
引用、24 项 GR 主表已重新对账。本结果不能外推为所有未列错误或真实部署通过。
批次 27 新增状态变更 SQLite 集成 56 项，最终全实验 887 passed（40.45s），
ruff E9/F 通过；旁路来源/评估和删除重放锁存三项定向突变均检出，运行器退出 0。
127 项累计清单未本批统一重跑，既有 124 项统一证据保持批次 26 的时点限定。
批次 28 补 SQLite 恢复/撤销两顺序，独立子解释器重复十轮全部通过；
全实验 889 passed（45.44s），ruff E9/F 通过。删 store.apply 锁与 revision 门
两项新突变各 2 failed，均非超时或收集错误；累计 129 项未本批统一运行。
实际线程来源、事务及重开证据见
`test_state_change_store_concurrency.py::test_store_restore_revoke_serializes_checked_sources_and_transaction`。
只证明同一合成实例/连接的两线程，不证明跨进程、peer 认证或真实许可。
批次 29 补查询/写入顺序 × 恢复/撤销 × 本体/依赖共八项，十个独立子解释器
重复共 80 次通过；全实验 897 passed（47.28s），ruff E9/F 通过。删查询外层锁、
删完整查询 BEGIN/COMMIT 两项定向突变各 8 failed，普通深度/事务断言失败，
无收集错误或等待超时；累计 131 项未本批统一运行。完整响应、实际取锁、
partial write 的库外读取、四表和重开来源重放见
`test_query_store_concurrency.py::test_query_write_share_complete_transaction_snapshot`。
查询先行的停靠位于 _session_model 完成之后，不声称制造了 _load 内多 SELECT
之间的 torn-read；不证明跨实例/进程写入或外部最新性。
批次 30 未收口：首轮逐项 131 检出，但外层汇总失败且未完成结束比对；
更正控制后的完整复跑有两次基线 60 秒超时，一次在第四项全套目标 60 秒超时。
三次均核对 44 项输入前后字节全等；不拼接为本批 131 项统一通过。独立诊断
两次 897 passed（58.77s / 39.14s），实验 ruff E9/F 通过，慢因未确定；不证明
运行器超时已消除。131 名称/锚、63 覆盖引用、24 行 GR 机械对账未变；七门未关。
批次 31 修改运行器并新增 30 项控制，业务模块和既有断言未改；原 60 秒
子进程预算保留。旧全套目标一次运行在第七项超时，未计检出；前 14 项
明确改为既有 owner 测试文件、其余 117 项目标不变，完整基线仍跑全实验。
最终统一验证基线 927 passed（子进程 36.3853s），131/131 全部完成且
killed=true/exit=1/errors=0，运行器 exit 0、complete=true，总观察 162.22s。
45 项输入前后全等，清单摘要
`8f9d16206202c7ec8007fb2c0231b28307ca905e7981fd65a8cad36b8ee4b17b`。
三项运行器自身删门突变另计；已知内部等待异常和阶段错误不计检出，
完整性/错误计数有控制。有限异常列表不等于覆盖所有同步失败，计数不证明
来源真实性。实验 ruff E9/F、名称/锚/覆盖引用/GR 主表复核通过；不证明
历史慢因或未来不超时，不释放七门，下一项 _load 跨连接读取窗尚未执行。
批次 32 新增四项独立连接读取窗验证，运行模块未改。meta 游标完全耗尽/
关闭后同步注入实际写方 COMMIT：busy_timeout=0、原始 SQLITE_BUSY、四表
回滚、完整旧响应及未知头锁存/独立合成见证恢复已验，无线程/屏障等待。
聚焦 4 passed，十个子解释器重复 40 次通过；两项新定向突变各 4 failed，
普通断言检出，无阶段错误。旧 meta/新 events 根 cause 有另路内存 trace
证据，不冒称测试自身已断言负例 cause。全实验 931 passed（39.77s），
最终统一入口再跑 931 项基线及 133/133 突变，全部检出、exit 0，原预算不变；
46 个输入前后全等，摘要
`063fa61b57a201ba9f88ffc55f8458c871409fcd814de4dda96a96fd9f225285`。
ruff E9/F、133 名称/锚、64 覆盖引用/24 主表复核通过；不证明跨进程/认证/
真实最新性或生产恢复，也不证明历史超时根因。七门未关。

批次 33 新增四项独立写方竞争，业务模块未改。胜方 before_commit 同步
调用败方，实际 BEGIN IMMEDIATE/SQLITE_BUSY、无来源调用、锁存及四表
完整提交边界已验。旧见证拒绝、新独立合成见证恢复、旧 revision 精确拒绝
与历史重试/重开均已对照。三项新突变各 4 failed；删 revision 门仅恢复
先行错误放行，撤销先行报不同码，不混称增写。额外 trace 证明成对删写事务
已自动提交并引出败方未知头拒绝，不算测试自身全部负例时序断言。
聚焦 34 passed、十子解释器重复四项 40 次通过；初次包装参数 TypeError
无有效阶段证据，已排除。单独全实验 935 passed（43.3434s），最终统一
入口基线 935 passed（40.7875s）及 136/136 突变全部检出，exit 0、
complete=true，总观察 177.82s。47 输入前后全等，清单摘要
`a11d99f8100575df5b4698f7b08f5cb6b9cfb18059579b327f2654cbf53ef2f5`。
原预算不变，无重试；ruff E9/F、136 名称/锚、65 覆盖引用/24 主表通过。
这是单进程独立连接的合成证据，不证明跨进程/认证/生产最新性或恢复裁定。

批次34新增八项恢复/独立写事务双向竞争，旧业务实现直接通过。两连接均
先READY，实际BEGIN IMMEDIATE busy、原始cause、来源/阶段空与败方仅
BEGIN trace已验；恢复meta游标耗尽/关闭后注入，不借隐式游标锁。四表
边界、busy阻断、旧/新见证、完整来源重放/查询/重试/重开均对账。
三突变各8失败：成对删恢复事务的peer逃逸、降级BEGIN后的写方COMMIT
busy错误位置及删READY reset均检出。聚焦最终38过、十子解释器重复80次过；
首轮控制数量漏改导致2失败，补齐数量后重跑，业务断言未放宽。首次全量
输出未取得，未计通过；有输出的单独回归943 passed（44.20s），最终统一
基线943过（41.7163s）+139/139检出/阶段错误0，exit0、complete=true，
观察181.06s、原预算与owner策略不变。48输入前后全等，清单摘要
`c366befb04c39dc9bb6f58e8761e8ba774a3ed1e40cb448e9374cc9decc65048`。
旧运行器原字节可重建、136项未改；ruff E9/F、139名称/锚、66引用/24主表
通过。不证明跨进程、认证、生产最新性或恢复裁定，不关闭任何治理门。

## 批次 27 增量集成证据

| 范围 | 已验测试 | 限制 |
| --- | --- | --- |
| 四类状态变更跨重开/重试重验 | `test_state_change_store.py::test_change_cycle_reopened_replays_sources_even_on_historical_retry` | 合成来源/评估；两类历史恢复在当前第二世代撤销时仍只返回诊断，不加事件或重放之外的评估。 |
| 历史材料失效与锁存 | `test_state_change_store.py::test_historical_change_failure_reaches_adapter_and_latches` | 九类 × 三入口，精确重放前缀/根因与四表不变；检查选择反例不是正文解析覆盖。 |
| 新请求拒绝不误锁会话 | `test_state_change_store.py::test_new_change_rejection_preserves_valid_session_and_four_tables` | 仅在新请求进入时注入，历史重放保持合法；不推导真实批准资格。 |
| 两类恢复事务故障 | `test_state_change_store.py::test_change_fault_recovery_and_retry_do_not_duplicate_event_or_generation` | 20 项运行时/协议形异常钩子；合成见证与连接重开，非断电或生产恢复。 |
| 依赖跨重开及恢复后再失效 | `test_state_change_store.py::test_dependency_change_and_locks_survive_source_replay_and_reopen`；`test_state_change_store.py::test_dependency_recovery_keeps_downstream_latch_and_old_retry_cannot_clear_new_latch` | 状态动作确实经来源适配；上游恢复不清下游锁，旧重试不清新锁。真实来源语义/认证仍未实现。 |

## GR01–GR24

“已有”仅指实际代码及断言；“缺口”包括未覆盖反例、未实现适配和独立授权门。
不得把一个通用删门突变等同于规格要求的多个具体错误实现。

| 要求 | 已有证据（代表入口） | 缺口或边界 |
| --- | --- | --- |
| GR01 | `test_sources.py::test_synthetic_805_byte_record_requires_original_terminator`；`test_protocol.py::test_json_rejects_bad_bytes` | 合成原字节与 JSON 门；真实来源完整投影及真实性仍待 R1 重放和受保护适配。 |
| GR02 | `test_checks.py::test_verifier_name_and_verified_result_do_not_replace_confirmation`；`test_approval_context.py::test_both_source_gates_required`；`test_role_context.py::test_projection_refs_must_equal_selected_checked_messages_before_callbacks`；`test_role_context.py::test_snapshot_binds_projection_check_and_same_source_bytes` | 已补角色/scope 投影的完整消息关联和同字节消费；初始登记与状态变更仍用决定表，未实现治理初始化或生产任命/恢复语义核验。 |
| GR03 | `test_bindings.py::test_changed_rule_requires_independently_rebound_scope`；`test_bindings.py::test_ki_exact_closed_set`；`test_approvals.py::test_synchronizing_new_hash_does_not_expand_field_scope` | 对象、KI、字段身份门已有；不证明语义或可信任务清单部署，字母语义门不可由哈希门替代。 |
| GR04 | `test_state.py::test_gr04_05_empty_gate`；`test_approval_store.py::test_dependency_block_and_latch_survive_A_reopen` | 空数组与三种合法迁移、依赖跨重开已有；真实主体与权限未验。 |
| GR05 | `test_state.py::test_gr04_05_empty_gate`；`test_state.py::test_dependency_omission_cycle_missing_and_illegal_transition`；`test_state.py::test_gr22_independent_rejection_then_complete_recovery`；`test_state_change.py::test_recovery_rejection_preserves_state_after_reaching_exact_set` | 非空数组、恢复缺/旧决定的完整快照拒绝已有；来源/确认拒绝与旧决定顺序现经适配层进入状态模型。不证明真实消息语义。 |
| GR06 | `test_state.py::test_gr19_dependency_recovery_does_not_clear_downstream`；`test_state.py::test_gr20_generation_binding_and_rebind`；`test_state_change.py::test_verified_sources_do_not_bypass_dependency_state_or_clear_locks` | 自动清下游、按名取最新世代突变已检出；来源通过仍须锁内核对依赖和失效全集。真实恢复来源解释/资格推导未实现。 |
| GR07 | `test_state.py::test_gr07_controlled_restore_revoke_lock_order`；`test_state.py::test_gr07_08_concurrency_and_idempotency`；`test_state_change_store_concurrency.py::test_store_restore_revoke_serializes_checked_sources_and_transaction`；`test_independent_writer_concurrency.py::test_independent_writers_busy_recovery_and_stale_revision` | 内存/同实例 SQLite 两顺序与独立连接写方竞争均已有。独立败方真实 BEGIN IMMEDIATE busy、锁存、旧见证拒绝/新见证恢复后旧 revision 拒绝，来源/事务/完整四表/重开和历史重试核对。成对删事务、删 busy 锁存及删 revision 门分别检出；非跨进程或生产裁决。 |
| GR08 | `test_state.py::test_gr07_08_concurrency_and_idempotency`；`test_store.py::test_concurrent_threads_one_expected_revision`；`test_mutation_responses.py::test_first_commit_and_revoked_retry_keep_event_and_current_separate` | 同 revision、幂等 ID 和当前状态已有；消费侧分别验证首次事件与重试时当前诊断，不把旧成功当现行许可；不能外推为所有恢复动作竞争闭环。 |
| GR09 | `test_sources.py::test_same_bytes_and_single_read_under_replacement`；`test_checks.py::test_check_snapshot_not_replaced_by_confirmation_callback`；`test_reviews.py::test_resolver_cannot_change_the_review_snapshot`；`test_approval_composition.py::test_callback_mutation_does_not_change_consumed_request_or_checks` | 已验字节消费及回调替换对照；真实文件/Git/通道适配器尚无，不能宣称其 TOCTOU 已解决。 |
| GR10 | `test_store.py::test_real_child_exit_during_transaction`；`test_store.py::test_consistent_old_snapshot_requires_independent_latestness`；`test_approval_store.py::test_A_commit_fault_independent_witness_and_retry`；`test_recovery_writer_concurrency.py::test_recovery_writer_lock_order_and_explicit_recovery` | 真实子进程退出/抛错与单进程独立恢复/写连接竞争已有。恢复失败不保留READY、旧头拒绝/新见证恢复、完整四表与重开/重试均对账；BEGIN-only门区分延迟到COMMIT才busy。非断电、底层提交不确定、跨进程或受保护恢复见证验收。 |
| GR11 | `test_protocol.py::test_unknown_field_and_repo_and_noncanonical`；`test_state.py::test_query_requires_reached_minimum_revision`；`test_responses.py::test_response_binds_actual_request_bytes_not_only_reusable_request_id`；`test_responses.py::test_single_bad_response_field_rejected`；`test_mutation_responses.py::test_current_reuses_full_query_contract_and_mutation_request_binding`；`test_errors.py::test_single_bad_error_field` | 查询/管理/错误响应纯字节解析及身份/revision 门已有；无可信 peer 或认证传输适配，字段绑定不证明应答来源，事件哈希格式不能证明真实性。 |
| GR12 | 未实施真实冒充控制端实验 | G-R3：攻击应答实际到达认证路径、消费业务字段前拒绝、正牌/伪造双对照。须独立系统授权。 |
| GR13 | 未实施真实候选权限攻击实验 | G-R3：控制根、父路径重解析、程序/配置/凭据保护；创建账户、ACL 调整及部署不在现授权内。 |
| GR14 | 未实施跨进程认证查询与重连 | G-R3：每次重连认证、端点替换及重放；SQLite 连接重开不能替代。 |
| GR15 | `test_protocol.py::test_query_diagnostic_mode_only`；`test_state.py::test_experimental_repo_only`；`test_store.py::test_create_never_overwrites_and_open_missing_never_creates`；`test_responses.py::test_single_bad_response_field_rejected`；`test_cli.py::test_real_subprocess_old_success_reports_current_revocation`；`test_cli.py::test_bad_cli_arguments_exit_two` | 合成 repo、空操作集、严格诊断布尔及离线 CLI 非法模式/参数拒绝已有；诊断退出 0 可与当前 revoked 并存。无 V/发布入口，不能声称生产隔离已验。 |
| GR16 | 未实施合成副作用协议 | 规格要求独立授权副作用范围；当前无 V、发布或执行许可入口，不以诊断查询成功代替。 |
| GR17 | `test_state.py::test_gr17_empty_register_and_snapshot_cannot_mutate_model`；`test_state.py::test_query_requires_reached_minimum_revision` | 核心空态/登记/不可达区分已有；不可达对照仅为合成 minimum_revision。 |
| GR18 | `test_state.py::test_gr04_05_empty_gate`；`test_state.py::test_gr18c_old_pause_and_old_decision_are_separate_gates`；`test_state.py::test_gr18_full_body_path_never_latches_self` | 两条完整本体路径逐步核对状态、自身事件及 L 为空；本体与依赖并存见下表，真实恢复来源仍缺。 |
| GR19 | `test_state.py::test_gr19_dependency_recovery_does_not_clear_downstream` | 三阶段精确 reasons 与“上游恢复自动清下游”专门突变均已有合成证据。 |
| GR20 | `test_state.py::test_gr20_generation_binding_and_rebind`；`test_state.py::test_gr20_historical_generations_and_locks_survive_reauthorization` | 旧世代完整节点/锁存/事件前缀保留、依赖撤销及新世代后仍阻断；按名最新世代专项突变已检出，细项见下。 |
| GR21 | `test_state.py::test_gr21_transitive_multicause_diamond_dedup`；`test_state.py::test_transitive_only_invalidation_is_not_lost` | 四因、传递和去重已有；transitive-dependency 与“仅选首因”突变均已检出。 |
| GR22 | `test_state.py::test_gr22_multiple_invalidations_and_gr23_retry_no_unlock`；`test_state.py::test_gr22_independent_rejection_then_complete_recovery` | 同前态漏项、错 revision、旧/缺决定、拒绝后精确原因与全集恢复成功已有；最新锁存、删新决定门、部分集合仍清锁三类突变均已检出。 |
| GR23 | `test_state.py::test_gr23_recovery_retry_preserves_later_invalidation`；`test_state.py::test_gr07_controlled_restore_revoke_lock_order` | 八组合重试、完整快照不变和两种受控并发顺序已有；清锁重试/串行锁突变检出，新决定门见 GR22。各证据为合成内存路径，不替代真实来源和恢复执行器。 |
| GR24 | `test_state.py::test_gr24_missing_dependency_is_error_not_absent_or_empty_reasons`；`test_state.py::test_gr24_query_snapshot_stays_at_one_revision`；`test_store.py::test_partial_event_tail_refuses_and_requires_explicit_recovery`；`test_approval_store.py::test_A_replay_rechecks_materials_and_latches`；`test_query_store_concurrency.py::test_query_write_share_complete_transaction_snapshot`；`test_load_store_concurrency.py::test_load_window_blocks_external_commit_and_latches_unknown_head` | 缺失依赖、来源失败、内存/同实例 SQLite 快照、部分尾截断已有。独立连接 meta 耗尽/关闭后的写入窗已验：真实 COMMIT busy 拒绝/四表回滚/完整旧响应，随后提交成功、未知头锁存及独立合成见证恢复。成对删查询事务在提交逃逸断言检出；旧 meta/新 events 的 metadata revision 根 cause 另有内存 trace 证据，不算测试自身负例 cause 断言。不证明跨进程、认证、生产最新性或断电恢复；截尾只改事件表，四表一致回滚另有见证对照。 |

## §11.2 七个子项（完整展开）

| 子项 | 已有证据 | 待补 |
| --- | --- | --- |
| GR18-a | `test_state.py::test_gr18a_bad_self_recovery`；正确恢复见 `test_state.py::test_gr18c_old_pause_and_old_decision_are_separate_gates` | 核心正反例分散；维持重复项走格式门、其他错集合走精确门的区分。 |
| GR18-b | `test_state.py::test_gr18b_exact_self_and_dependency_reinstate` | 已补独立前态五种错误集合与各自全集成功；直接断言 L 仅含依赖、不含 p，成功后同世代且清锁。去自身/接受任一项两突变已分别检出。 |
| GR18-c | `test_state.py::test_gr18c_old_pause_and_old_decision_are_separate_gates` | 核心双门分离已覆盖；不得把 revision 冲突当集合门或新决定门证据。 |
| GR20-a | `test_state.py::test_gr20a_c_old_pause_excluded_and_old_revoke_cannot_reauthorize` | 同前态无关 revision 拒绝已有；允许额外项、旧自身 PAUSE 纳入 needed 两项专项突变定向检出。 |
| GR20-b | `test_state.py::test_gr18b_and_gr20b_complete_self_and_dependency_locks`；`test_state.py::test_gr20_historical_generations_and_locks_survive_reauthorization` | 全集新世代成功和旧世代 L 全集保留已断言；清旧锁存、仅最新依赖锁存突变均由本子项定向检出。 |
| GR20-c | `test_state.py::test_gr20a_c_old_pause_excluded_and_old_revoke_cannot_reauthorize`；`test_state.py::test_gr20_historical_generations_and_locks_survive_reauthorization` | 旧历史与完整节点保留已有；先增世代后校验、信任请求中的旧撤销 revision 两项专项突变已检出。 |
| GR18/20-d | `test_state.py::test_gr22_independent_rejection_then_complete_recovery`；`test_state.py::test_gr23_recovery_retry_preserves_later_invalidation` | 双项乱序/重复、精确集合但旧或缺决定，以及两种恢复后的失效重试已有。内存重试只返回诊断，不重跑 oracle，不据此宣称真实授权重核。 |

## 剩余接口边界（批次 26 只读核对）

| 缺口 | 当前实际调用点 | 不能替代的材料/能力 |
| --- | --- | --- |
| 治理初始化及初始资格 | `q3_registry_role_context.py:38` 的 scope_context、`:49` 的 role_context 只返回 ProjectionContext；`q3_registry_checks.py:83` 调用合成 confirm | 候选外配置与管理员任命、真实核验者资格和当前角色状态；不得用候选角色证明自己。 |
| 真实恢复决定语义与先后 | `q3_registry_state_change.py:37` 的 assess 接受请求字节和快照，返回测试 SyntheticDecision；内核 `q3_registry_state.py:175` 起校验集合/顺序 | 消息是否明确指定 action/对象/世代/恢复范围并在失效后作出，须独立语义消费；不把 verified 或 revision 范围当证明。 |
| 认证通道与产品入口 | `q3_registry_cli.py:64` 仅读 stdin 捕获响应；当前 api_server.py / mcp_server.py / desktop_app.py 未发现 Q3 模块引用 | 消费前 peer 认证、管理员/查询身份、真实传输和管理事务入口；离线 exit 0 不等于生产许可。 |
| 生产恢复基础与最新性 | `q3_registry_store.py:135` 的 recover_for_test 使用 SyntheticWitness | 候选外最新性保持、恢复裁定及受保护检查点；测试见证与同盘状态不能自证生产恢复依据。 |

此为实现边界核对，非部署方案冻结、领域语义审核或治理裁定。真实接口须先
补齐相关规格与授权，不为越过缺口而把测试回调改名成受信服务。

## 后续顺序与授权分界

1. GR18-b 完整成功、GR22 同前态错值/旧决定与完整状态断言、双项乱序已补。
   历史世代保留及恢复重试也已补；不把测试覆盖缺口称作已发现运行缺陷。
2. 内存恢复/撤销屏障竞争、GR24 同 revision 快照、部分尾截断与吞错对照已补；
   九项规格点名状态突变已补；批次 26 已统一执行累计 124 项并全部检出。
3. 合成角色/scope 初始登记及状态变更仍靠决定表；查询/管理/错误响应纯字节
   解析及离线合成 CLI exit 映射已有。真实来源、响应认证、产品服务/管理 CLI
   和完整准入适配仍缺；角色/scope 声明消息组合已补，但不替代治理初始化。
   状态变更现消费 state_change 来源，再调用请求绑定的 assess 合成替身；
   不能据此证明新决定语义、实时角色资格或完整治理依赖推导。
   离线消费捕获响应不开始管理事务或提供传输认证。
   状态变更适配与 SQLite 重放/重开/失败锁存、受控恢复/撤销竞争已补合成
   验证，SQLite 查询/写入受控快照也已补；批次 31 在明确调整前 14 项
   owner 测试目标、保留原预算后，统一完成 131 项验证。批次 32 已补 _load
   跨连接读取窗及未知头锁存，最终统一完成 133 项验证。批次 33 已补独立
   SQLite 写方恢复/撤销竞争及 busy 锁存后恢复，统一完成 136 项验证。
   批次34已补独立恢复与写事务双向竞争，统一完成139项验证。下一有限项
   为合成层收尾对账及真实接口/七门前置材料清单，现已在批次35完成，见
   [CLOSEOUT.md](CLOSEOUT.md)；本轮未重跑批次34测试。后续转入生产接入
   规格/逐文件清单草案，不释放真实材料或系统授权门，不以持续增加同层
   测试代替部署条件或宣称G-R2关闭。
4. 实际身份/SID、权限、受保护根、服务通道、恢复信任、真实材料登记均保留独立门；
   不为补测试而创建账户、改 ACL、部署服务或消费真实 A。GR16 也不自动启动。

F-R1-DEPLOY、CHANNEL、SOURCE、ROLE、STATE、STORAGE、FILES 七项未关闭：
合成代码可提供规格和测试证据，但不能替用户裁定治理/恢复身份、集成基准或冻结规格。
A 未登记，V 未生成，数据字段批准仍为既有一条；不解除 HOLD、不关闭 M0-B、不提交推送。
