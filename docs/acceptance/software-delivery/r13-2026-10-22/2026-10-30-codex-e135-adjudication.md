# e135 统一 probe 有效性门裁定

日期：2026-10-30（Asia/Shanghai）。来源：用户 Round 71 交付及定向复核请求。角色：Codex 工程审核；不代替用户最终接受或真人验收。

## 1. 结论与替代范围

**REVIEW_PASSED；候选预检正式改判 PRECHECK_READY（仅预检）。** e134 §3 唯一剩余的统一 probe 内容门缺口关闭；局部替代 [e134 主裁定](2026-10-30-codex-e134-adjudication.md) §3、§6 对该项的 PRECHECK_NOT_READY 判断。历史原件保留，其他已关闭项及授权边界延续。

这是现有预检契约审核通过，不是承诺任何解释器都具备执行依赖，也不表示 `run_execute` 拒绝桩已成为可用的正式执行入口。无需为同一已关闭缺口再次等待本地准备授权或重复修复。

| 事项 | 本轮有效状态 |
| --- | --- |
| 候选工具预检契约 | REVIEW_PASSED / PRECHECK_READY |
| 费用门及预算 v4 工程结论 | LOCAL_ENGINEERING_PASS 延续 |
| 真实费用及凭据使用 | PAID_EXECUTION_NOT_AUTHORIZED |
| 正式再冻结及生产替换 | EXECUTION_NOT_AUTHORIZED；正式入口可用性另列 |
| 完整产品交付 | NOT_ACCEPTED |

## 2. 独立依据

已读实现和实际聚合入口：`_probe_content_errors` 一份实现由直接 probe 分支及 `_load_bound` 调用，覆盖 baseline、candidate/variant。身份正确后继续检查内容，再进行义务核对与差异复算。

独立复核以默认五内部产物调用实际 `_full_v2_checks`：四态合法正例聚合通过；baseline、variant、直接产物分别注入重复 item_id、错误 total、非法状态、错误状态计数，共 **12 个负例全部拒绝**。每个负例同步实际文件及相关 SHA，身份门均通过，故不是借身份错误代替内容拒绝。合法 missing_input、semantic_gap 等四态保持可表达，不要求全变为 computable。独占新目录的合成 `run_precheck` 也得到 PASS / full_checks_ok=True。

完整依据见 [分项复核](2026-10-30-codex-e135-phase8-review.md)、[实际正负例结果](codex-review-20261030-e135-gate/review-results.json)、[合成预检](codex-review-20261030-e135-gate/precheck.json)。这组证据关闭 e134 原缺口，不增加新的 schema、输入计费或大运任务。

审核绑定源码 SHA256：

- 执行器：`3bb271978b868832492d0d53f43147af59c5afd81bc79de4a0205c0ef33d9776`。
- 对应测试：`7b418617bbe3d614ed4496bcec109383050d502f53e853626579979d73fedb60`。

[限定哈希复核](codex-review-20261030-e135/artifact-hashes.json) 确认六个 e135 引用及一个预算 v4 引用的 SHA/字节数匹配，四组源码与归档绑定匹配；费用代码及测试保持 e133 身份，不重复运行费用 50 项。不是本轮重做全索引 258 项审计。[保护记录](codex-review-20261030-e135-gate/protected-identities.json) 的十五个显式文件前后 SHA 一致，不外推为全工作区、全文件系统或对象库不变。

## 3. 测试与环境限定

实施方 74 passed 与本轮独立结果分列。本轮系统 Python 为 **23 passed / 1 failed**；唯一失败是 dry-run 测试期望 PASS，该解释器缺少 jplephem、lunar_python、numpy、skyfield 四项安装元数据身份，实际按契约返回 NOT_READY。仓库 `.venv` 尝试 25 秒超时，仅有十四个进度点，无完整回执，不计通过。见 [命令元数据](codex-review-20261030-e135-gate/pytest-meta.json) 及分项报告的完整日志。

缺依赖的系统解释器仍为环境 NOT_READY，不得用于宣称真实执行就绪；这不重新打开已由独立矩阵及合成预检核证的内容门缺口。本轮没有修复依赖环境，也没有取得该环境完整 24 项或两文件 74 项全绿证据。正式执行前仍须将实际入口、依赖身份、输入、输出路径绑定到该次授权。

## 4. 执行与禁止范围

允许 Harness 将 e134 最后一个内容门事项登记关闭，并引用本文件更新候选预检状态为 PRECHECK_READY。已认可的查询唯一性、比较路径/SHA、费用工程和预算 v4 不再返工；收尾归因继续采用 e134 §5 分项口径。

本裁定不授权真实模型消费、凭据读取使用、正式再冻结、生产库或节气表替换、覆写冻结历史、提交推送、签名或最终验收。不修改 goal 状态，不以执行拒绝桩或正式十九项尚未运行再增列本轮预检代码阻断。

## 5. 未决项与下一步

外部待办保留：六官方日期冲突 PENDING_SOURCE_REVIEW（323 项超差未豁免）、USD 50 预算及凭据授权、干净 Windows 与 Add/Remove Programs 回执、正式再冻结及生产替换授权、P12 真人试用与独立审核、用户最终接受及具名 Git 授权。历史“452 项变更”不是本轮重新核定的提交范围。

下一步只需将本裁定登记到交接台账，关闭原内容门待审项；等待具体外部输入或授权。无新信息时停止维持轮询、R-08 观察及全量收口，不用重复测试替代外部验收。
