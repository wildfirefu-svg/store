# e132 候选执行器定向工程复核

日期：2026-10-29。范围仅续接 [e131 §3](2026-10-29-codex-e131-adjudication.md) 已列的 manifest 集合、语义重算与覆盖、真实合成大运和计划一致性；不要求迁移旧七节，不执行正式冻结。证据与复现脚本在 [独立审核目录](codex-review-20261029-e132-phase8/review.py)。

## 已关闭部分

- 默认 `_reconcile_v2` 已采用 `_V2_SHA_ARTIFACTS`，内部集合排除 manifest 自身，并拒绝自身入表及缺内部产物。按本次预检产生的真实 producer 产物改名成默认 v2 集合后，默认身份核验及独立语义核验均通过，原自哈希矛盾关闭。
- equivalence 已从行复算成功数，成功必须 ok/ids/order/content 全真且 fallback 为假；原「失败行+成功摘要」反例拒绝。probe 总量、唯一非空 item_id、四态与已列摘要计数不一致会被拒绝。这些修复认可，不再列为未实施。
- 独立显式目录 precheck 为 PASS：完整出生 c2 得到 computable=1，probe 两跑一致，同源差异为零；改变生日的变体通过真实函数得到三项差异。原 missing_input-only、恒写空报告缺陷关闭。真实19项仍 NOT_RUN，不以本审核生成正式产物。
- dry-run 依赖不足影响 NOT_READY；numpy 身份已列；CLI `--out-dir` 确实传给 run_dry_run；实际测试类名/方法存在，古籍 blob 测试继续 original 绑定。该组修复关闭。

## 尚未闭合的原语义要求

1. **数量自洽仍不能证明覆盖完整。** `_semantic_checks`（约227–277行）只核当前文件中的行和摘要，没有对输入查询/required_knowledge 推导出的义务集合核对。将本次 producer 产生的 equivalence 两行替换成空集、摘要改为 total=ok=0，或复制同一 query_id 两次，均可通过；probe 双跑同时删去 c2、重算摘要，仍可通过。三个反例都刷新了沙箱 manifest SHA，说明身份对账也无法补足这项语义。这里要求绑定该批查询ID/必需 computation item_id，不是要求所有合法 missing_input 一律失败。
2. **大运报告缺链时仍放行。** `_semantic_checks` 的 dayun 分支（约313–336行）只有引用文件存在才真实复算，否则返回 `ok=True`，文字为 files not resolvable。指向不存在的旧/新 probe 并自报零差异可全绿。应要求本批显式基线/候选可解析且身份正确，缺任一即 FAIL；有效同源零差异和现有变体正例不返工。
3. **计划所指检查入口仍只有 SHA。** dry-run 步骤7称 `_reconcile_v2` 为“身份+语义”，但函数实际只调用哈希核验；把 dayun 摘要 total 改为999并重记SHA，默认该入口仍全绿，独立 `_semantic_checks` 才返回失败。合成 precheck 已正确分别调用两者，需把将使用的目标检查明确合并两种结果或在计划中显式列出两次调用并合取判定，避免未来按步骤7单独调用而漏掉语义。无需改旧 p8_reconcile。

上述缺口均属于 e131 原有覆盖、缺闭合拒绝及目标检查接线要求，故建议继续 **PRECHECK_NOT_READY / EXECUTION_NOT_AUTHORIZED**。已关闭项不返工；只补覆盖绑定、缺链拒绝和真实计划检查接线的定向负例。run_execute 继续拒绝未授权执行是正确行为，本次不要求启用它。

## 验证与权限范围

[pytest记录](codex-review-20261029-e132-phase8/pytest.log)：仓库 `.venv`、禁第三方插件自动加载/缓存/字节码，14 passed（97.20秒）；[独立预检](codex-review-20261029-e132-phase8/precheck.json)与[实际输入 dry-run](codex-review-20261029-e132-phase8/dry-run.json)分列。详见 [完整反例与身份记录](codex-review-20261029-e132-phase8/review-results.json)。dry-run 计划目标未创建。所有合成写入仅在本次独占审核目录；列明16个源码/生产/旧冻结文件前后 SHA 相同，仅证明所列文件，不外推全盘。未触碰 .tmp，未运行安装器、ACL、付费模型、正式冻结、生产替换或 Git 提交/推送。
