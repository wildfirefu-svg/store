# Round 48 / e126 再冻结候选工具分项审核

日期：2026-10-29（Asia/Shanghai）。依据：[e124 主裁定 §4](2026-10-28-codex-e124-adjudication.md)、[方案 v2](r85-s2-refreeze-candidate-plan-20261028.md)、当前 `scripts/refreeze_v2_executor.py`、其四项测试和 e126 永久证据。仅审核本地准备，不执行正式再冻结，不修改生产库、原链、产品代码或注册表；本文件交主审核登记。

## 结论

**认可独立工具位置、合成快照/查询冒烟与未授权执行拒绝；PRECHECK_NOT_READY 仍成立。** e126 的 PASS 只能表示该两查询合成演示通过，不能表示已完成 e124 §4 的候选执行器及实际批次 dry-run。方案的限定范围与外部 manifest 哈希设计继续认可，无需重新讨论八份古籍范围，也无需改动旧 `p8_reconcile.py` 才能完成此准备。

## 独立证据

- 在新建专用目录运行四项现有测试：**4 passed in 0.74s，exit 0**。命令、stdout/stderr、前后身份及合成结果见 [review-results.json](codex-review-20261029-r48-phase8/review-results.json)，[审核探针](codex-review-20261029-r48-phase8/review_probe.py)。使用 `-B`、禁 pytest 插件自动加载与缓存；未使用外层 PYTHONIOENCODING。
- 同一 `run_precheck` 在该目录中另跑一次，合成 equivalence 2/2、排除表 DROP、产物哈希回读为 PASS。执行器源码、测试文件、真实旧 manifest/快照/等价性/探针、生产 KB 共七项文件前后 SHA 一致。此项身份验证范围明确，不声称整个工作区无改动。
- 负例只修改审核目录内假历史的 `phase8_freeze_manifest.json`，`_history_digest` 前后仍为相同空字典；另以缺 `sha_entries` 的假 manifest 调用磁盘核验，得到空结果且 `all(...)` 为真。没有修改真实历史或真实 manifest。
- 未访问 `.tmp`、未运行原 phase8 main、未运行任何真实再冻结或网络请求。

## 待完成的本地条款

### 1. 交付实际批次 dry-run，区分演示与执行就绪

当前 `run_precheck` 只生成 synthetic_source / synthetic_qset / snapshot / equivalence / 自写 manifest；`provenance` 仅 tool 和 mode，`run_execute` 是永久拒绝桩。没有读取并展示方案 §2/§8 的真实输入身份，没有实际新链目标输出计划、probe 双跑/dayun 差异检查，也没有逐项测试接入清单。

未授权时 `run_execute` 拒绝是正确边界；不能据此要求现在生成真实冻结物。但“已授权后才能写实际执行器”的理解不成立：e124 已允许在独立工具位置完成准备。下一份 dry-run 应在不生成正式产物的情况下列出当时实际输入路径与 SHA/bytes/mtime/Git 状态、最终新目录及各输出路径、依赖版本、应执行断言及其状态。尚未运行的断言标 NOT_RUN，不能由两条合成查询填 PASS。列明旧 classic_texts 绑定仍读旧冻结 commit，新 KB/等价性/探针/manifest 哪些测试未来读 v2；保留断言语义与历史 unknown。实现可继续以合成输入验证完整计划/检查入口，正式目录和授权门保留。

### 2. 修复历史身份核对遗漏

`_HISTORY_FILES`（源码29–33行）写的是不存在的 `p8_freeze_manifest.json`，实际是 `phase8_freeze_manifest.json`，并遗漏本次明确要保留的原 `kb_equivalence.json`、`computability_probe.json`。因此 e126 的 `history_unchanged=true` 没有覆盖这些文件。本审核的假历史负例已复现真实文件名被漏掉。

采用明确的本批历史保护清单，必需项缺失应报告缺失并停止，不能被 `if exists()` 静默省略。只需覆盖本批承诺原样保留的历史对象，无需建设全仓文件监控。负例应验证实际旧 manifest/等价性/探针文件的变更或缺失会使预检失败；全部在合成目录操作。

### 3. 显式目录检查入口须检查计划中的目标与必要断言

`_manifest_disk_check` 只核对自己生成的四个文件的 raw SHA，这个有限检查有效，但不能称为原七节 reconcile 的等价替代。它还以 `.get('sha_entries', {})` 接受缺字段，空清单不产生失败。应把 v2 实际所需的 manifest schema、产物集合、哈希策略、KB 等价性与 probe 对账等必要检查列明，在独立检查入口显式传入输入/输出目录；缺项/坏 schema/缺产物及不一致应失败。旧七节中不属本批范围的检查保留原链，不要求全部迁入 v2。

`_reconcile_interface_gap()` 不接受传入的 `p8_dir`，始终导入全局原目录；模块导入会运行原 `CHECKS`。这只能再次确认旧接口缺口，不能证明 `--p8-dir` 所选 v2 目录已完成对账。无需改原模块或环境注入：独立目标检查器继续采用显式路径即可。不要把“旧接口改造须另行产品授权”当作本地准备阻断理由。

## 授权与交接边界

上述是既有 e124 §4 本地准备的完成标准，不新增古籍冻结或全产品重构任务。e126 演示与四项测试通过予以保留；补交实际 dry-run、历史保护负例和 v2 检查/测试接入清单后再判执行就绪。正式生成、生产替换及 Git 提交/推送各自仍需用户明确授权。本审核不授予这些权限，不改变 goal 或最终验收状态。
