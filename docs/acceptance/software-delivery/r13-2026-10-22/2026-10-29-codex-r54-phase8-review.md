# Round 54 / e129 Phase8 候选工具定向审核

日期：2026-10-29（Asia/Shanghai）。依据：[r48 主裁定 §4](2026-10-29-codex-r48-adjudication.md)、[上轮分项审核](2026-10-29-codex-r48-phase8-review.md)、[方案 v2 §8–§11](r85-s2-refreeze-candidate-plan-20261028.md)、当前执行器/测试及 e129 永久归档。本文件交主审核登记；不授予正式冻结、生产替换或 Git 权限。

## 结论

**历史保护清单、无副作用静态接口核验及实际输入 dry-run 的新增部分通过；PRECHECK_NOT_READY 仍成立。** 不接受实施方将 e129 提升为全部三缺口闭环或 `PRECHECK_READY`。本轮不是要求重新审核古籍范围，而是当前测试接入清单反而违背已认可范围，且目标对账仍只验文件哈希，未实现 r48 明确要求的必要断言。

## 独立验证与认可范围

- `.venv/Scripts/python.exe -B -m pytest tests/test_refreeze_executor.py -q -p no:cacheprovider -o addopts= --basetemp <本次独占目录>/pytest`：**7 passed in 11.28s，exit 0**；禁插件自动加载、字节码和 pytest 缓存，移除外层 `PYTHONIOENCODING`。日志见 [stdout](codex-review-20261029-r54-phase8/pytest.stdout.log)、[stderr](codex-review-20261029-r54-phase8/pytest.stderr.log)，完整命令及探针结果见 [review-results.json](codex-review-20261029-r54-phase8/review-results.json)，探针源码见 [review_probe.py](codex-review-20261029-r54-phase8/review_probe.py)。
- 当前执行器与测试各自匹配 e129 归档原件。保护清单11个真实历史文件，加生产 KB、当前执行器及测试，共 **14个文件前后 SHA 一致**；仅证明该列明范围，不推断全仓或全文件系统。
- 正确的 `phase8_freeze_manifest.json`、`kb_equivalence.json`、`computability_probe.json` 已列入保护。审核仅在专用假历史目录分别修改或删除这三个文件：三次修改均导致摘要变化，三次缺失均抛出 `FileNotFoundError`。此项旧缺口关闭，不再要求返工。
- `_reconcile_interface_static(p8_dir)` 已按传入目录读源码，不导入原 `p8_reconcile`，认可修复；原文件不需要改造。合成快照、两查询等价性及四文件哈希回读仍有效。
- `run_dry_run` 现在读取9个真实输入的 SHA/bytes/mtime/Git 状态，列出 probe 双跑/dayun 为 NOT_RUN，并拒绝预先存在的计划目录；未创建正式 `refreeze-v2`。认可这些新增事实，不再称其“完全没有实际输入 dry-run”。

## 仍未满足的原条款

### 1. 目标对账仍未检查产物语义，且默认要求 manifest 自哈希

`scripts/refreeze_v2_executor.py:89` 的 `_reconcile_v2` 增加了非空字典及必需名称检查，修复空清单全绿；但之后只核对 SHA，没有检查数据库/schema、等价性查询结果、fallback、probe 双跑或 dayun 差异约束。

审核在专用假目录创建默认要求的全部6个文件，每个内容均为 `not a database or JSON report`，由另一个控制 manifest 登记正确字节 SHA。`_reconcile_v2` 返回 **6/6 ok，整体接受**。此反例没有修改真实 manifest 或历史文件。它说明“存在且字节匹配”仍被当作“必要对账通过”，正是 r48 §4.3 未完成项。

默认 `_V2_EXPECTED_ARTIFACTS` 同时含 `v2_manifest.json`。对实际该文件执行默认对账时，不含自身 SHA 条目即判缺项；将其自身 raw SHA 写回同文件又会改变被哈希字节。应沿用已选定设计：产物 SHA 清单排除 manifest 自身，manifest 身份在外部记录，不引入循环；不是要求重新选择 Git 基线。

补交最小内容：明确本批必要 schema/产物集合及相应语义断言；对缺字段、无效 JSON/DB、等价性不通过、probe 不一致、遗漏/坏报告等提供合成负例；分别记录哈希身份通过与语义通过。保持显式 base 读取，不修改原 reconcile。

### 2. dry-run 仍不是完整且一致的实际计划

方案 §2/§8 包含 `bazi_calculator.py` 与 `lunar_python`、Python解释器及依赖身份；当前 `_PLAN_INPUTS` 9项没有计算引擎，报告也没有解释器/依赖版本身份。计划 action 写“provenance 含依赖身份”不能代替当前预检登记。需补这些已约定身份，未知/未安装如实登记并判对应准备条件，不能仅凭其余9项存在返回整批就绪。

`run_dry_run(out_dir_planned=...)` 的报告头采用传入目录，但 `plan.planned_outputs`（源码325行）和调用描述仍硬编码全局 `P8_DIR/refreeze-v2`。审核传入本次专用的不存在目录，报告 `planned_out_dir` 指该目录、所有产物却指真实固定目录。应从同一显式计划目录派生路径，CLI明确使用或拒绝不支持的参数，避免审核计划与后续执行目标不同。

方案 v2 明确 equivalence×2/probe×2/dayun；当前计划/必需集合仅一份 equivalence，`run_precheck` 仍是原两查询和四文件回读，没有以合成输入走完整 probe/dayun/对账计划。实际批次未授权时保留 NOT_RUN 正确，但合成完整管道是 r48 已允许且要求的本地验证，不必等待正式冻结授权。

### 3. 测试接入清单把已关闭的古籍绑定错误迁入 v2

`_TEST_INTEGRATION_CHECKLIST` 首项将 `test_blob_sha_matches_frozen_commit` 标为 `future_binding=v2`，说明改按 v2 manifest SHA。方案修订 §9、r48 §4 都明确八份古籍不另冻，现有 `TestClassicTextsFreeze::test_blob_sha_matches_frozen_commit` 已按旧冻结 commit 校验且不在剩余四失败内，应保持原链，不能重新迁入新 KB manifest。

修订该清单：原古籍绑定留原链；剩余 KB/probe 对账明确实际类名及 node id、目标输入与保留断言。不要把 `test_reconcile_subtype_passes` 等原七节语义整体替换为 `_reconcile_v2` 的哈希布尔值；仅本批变化节读 v2，其余仍检验原链。此次只要求修正已交付计划，不授权修改实际测试基线。

## 执行边界与下一步

`run_execute` 未授权即 REFUSE 的现状保留；本次未调用正式执行入口，不因拒绝桩通过就判执行器已就绪。先补上述目标对账、实际计划/合成管道及接入清单，交定向证据再审。无需重跑维持性电池、R-08或全仓测试。

本审核没有读写 `.tmp`、没有调用原工具 main、没有正式生成或替换生产链、没有网络或密钥操作、没有 Git写入或 goal状态操作。唯一新增材料在本分项审核及其独占证据目录；负例均为新建合成文件，真实输入仅只读核验。
