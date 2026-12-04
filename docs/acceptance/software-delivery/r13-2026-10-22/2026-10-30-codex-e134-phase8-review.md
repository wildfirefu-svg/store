# e134 phase8 定向工程复核

日期：2026-10-30（Asia/Shanghai）。范围仅为 [e133 裁定 §4](2026-10-29-codex-e133-adjudication.md) 两组旧要求；不复开费用门、古籍范围、正式 19 项执行或其他阶段。

**结论：查询 ID 组通过；比较源路径与 SHA 绑定通过，但“有效 probe”仍只检查外壳，角色源校验尚有一个具体缺口。因此候选整体仍为 PRECHECK_NOT_READY。** `run_execute` 的拒绝桩及真实 19 项 NOT_RUN 属于未授权边界，本次不以它们增加工程阻断。

## 1. 通过的部分

当前源码对等价行在转集合前检查非空字符串 ID 和唯一性。独立合成聚合验证：完整覆盖后追加重复 query_id、源义务列表追加重复 ID、源义务列表追加空字符串，均返回 `ok=False`。正常小集合返回 `ok=True`。另在子进程内仅把 `_QSET` 追加其完整首行，实际 `run_precheck` 返回 FAIL，原因是产出的等价行重复被拦；未改源码。不能仅凭调用端仍存在集合推导，就另宣告该已观察到的重复源输入被放行。

比较源现在要求 baseline/candidate 自声明路径与受托绑定一致、实际 SHA 与绑定及报告一致，并拒绝 `{}`、未绑定或缺失文件。使用默认 v2 五内部产物集，明确绑定独立的 `baseline_original.json` 与新的 `v2_probe_run1.json`，正常旧链/新链角色聚合返回 True。说明不必把旧链搬到新的内部产物集合，也不必以文件名决定能否作为角色来源。

实际合成 `run_precheck(out_dir=审核专用新目录)` 为 PASS，`full_checks_ok=True`、有效大运可计算数 1、变体差异 3、双跑一致。计划目录保持不存在。证据见 [独立结果](codex-review-20261030-e134-phase8/review-results.json)、[合成预检](codex-review-20261030-e134-phase8/precheck.json)、[源重复真实预检](codex-review-20261030-e134-phase8/source-duplicate-precheck.json)。

## 2. 唯一保留缺口：比较角色未复用完整 probe 有效性检查

`scripts/refreeze_v2_executor.py:390` 的 `_load_bound` 只检查 schema_version 及 engine/items/summary 容器类型；随后角色 `check_ids` 转集合核覆盖，不核已读行的唯一性。相比独立 `probe_run` 分支，比较角色没有校验 total、重复 item_id 或合法四态。

独立构造默认 v2 聚合的正常旧链/新链比较正例，然后只修改被明确允许的 baseline 来源，记录它的新真实 SHA，并用同一真实差异函数生成对应差异报告。候选侧双跑、等价行及全部内部 SHA 仍正确。以下三种无效来源均被聚合判绿：

| 仅改变 baseline 来源 | 实际完整聚合 |
|---|---|
| 追加重复 item_id，同时令 summary.total 与行数自洽 | True |
| summary.total 改为 999，items 仍两条 | True |
| 一条 computability_status 改为 `not_a_valid_status` | True |

完整回执分别位于 [重复项](codex-review-20261030-e134-phase8/negative_bound_duplicate_probe_id/full-result.json)、[错误摘要](codex-review-20261030-e134-phase8/negative_bound_wrong_probe_summary/full-result.json)、[非法状态](codex-review-20261030-e134-phase8/negative_bound_illegal_probe_status/full-result.json)。这些是 e133 已要求“有效 probe＋按角色核验”的未完成部分，不是新增外部验收标准。

最小修正只需让每个绑定角色先通过与正常 probe 相同的有效性断言，再核其源义务和复算差异：item_id 非空唯一、total 与行数一致、合法四态及已有状态计数一致。不要依赖来源文件名包含 `probe_run` 才走该检查；旧链 baseline 和 variant 也必须一致。保留本次正常受绑定旧/新链正例及三种负例即可；不要求重跑费用、天文全表、维持电池或真实 19 项。

## 3. 测试和环境分列

系统 `python` 实际为 Python 3.14.6，当前测试结果为 **18 passed / 1 failed**。唯一失败是 `test_dry_run_real_inputs_no_writes` 预期 PASS，而当前解释器缺 jplephem、lunar_python、numpy、skyfield 身份，工具按已有规则返回 NOT_READY。该失败属于本次解释器的依赖不足，不能据此推翻已有环境的 e134 dry-run PASS，也不作为新产品缺口；本次不能宣称 19 项独立全绿。完整输出为 [pytest stdout](codex-review-20261030-e134-phase8/pytest.stdout.log) 和 [该解释器 dry-run](codex-review-20261030-e134-phase8/dry-run.json)。

另尝试既有 `.venv/Scripts/python.exe`，在多次有界等待后仍未返回输出，已中断自己的 exec 会话，exit=1；该次没有完成的 pytest 回执，不计通过，不修环境、不安装包。记录在 [配置环境尝试](codex-review-20261030-e134-phase8/configured-environment-attempt.json)。独立聚合反例及合成全管道结果均已完成，不依赖该次未完成尝试。

列明 15 个源码、测试、生产输入及冻结历史文件，前后 SHA 一致，见 [身份记录](codex-review-20261030-e134-phase8/protected-identities.json)。仅证明列明范围，不能扩大为整个文件系统未变。

## 4. 边界与交接

本次仅在审核专用新目录生成合成证据，未读取或改写 `.tmp`，未改产品源码、生产库、旧冻结物，未联网、使用凭据、执行真实调用、正式冻结、Git 操作或操作 goal。e134 归档 producer 含 `.tmp` 源路径，因此只读其源码和留存报告，没有执行该 producer。

查询 ID 与路径/SHA 绑定不返工。仅完成 §2 的角色有效性统一后，再针对同一小集合确认 PRECHECK_READY；正式执行、付费、干净 Windows、真人审核及最终接受仍按主裁定保留各自授权和验收边界。
