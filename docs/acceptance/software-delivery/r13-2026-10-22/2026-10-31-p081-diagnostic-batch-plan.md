# P081 小批诊断计划（prepared / awaiting named authorization）

- 日期：2026-10-31
- 依据：`2026-10-31-codex-e136-adjudication.md` §5.4（小批诊断）+ `2026-10-31-codex-flash-max-adjudication.md`（配置方向已改为 Flash + thinking enabled + 模型最大上下文/输出，替代 e136 §5.4 的旧 16384 方向）
- 状态：**PREPARED，NOT EXECUTED**。本轮零外呼；任何真实请求须用户在当次消息中具名授权（见 §6）。

## 1 目的（只回答一个问题）

在**产品默认参数**下（Flash + thinking enabled + `max_tokens=393216` + 模型最大上下文），历史上产生空正文的样本是否仍产生空正文；若仍空，终止原因是什么（`finish_reason` 采样后才有答案）。本批**不用于**质量评分、不用于跨 provider 对比、不作为 R-P08-1 完成证据。

## 2 请求身份（冻结）

| 项 | 值 | 来源 |
|---|---|---|
| endpoint | `https://api.deepseek.com/v1/chat/completions` | `scripts/p081_exec_runner.py` |
| provider / model | `deepseek` / `deepseek-flash` | `deepseek_profile.py:FLASH_MODEL` |
| 上下文额度（费用预留基数） | 1,048,576 输入 token | `FLASH_CONTEXT_TOKENS` |
| 输出上限 | 393,216 | `FLASH_MAX_OUTPUT_TOKENS` |
| thinking | `{"type": "enabled"}` | `flash_generation_settings()` |
| 费率（保守峰值） | in 0.3 / out 1.2 USD per 1M | `FLASH_PRICE_IN/OUT` |
| 单次最坏预留 | `(1048576×0.3 + 393216×1.2)/1e6 = 0.786432 USD` | 计算值 |
| 凭据 | 仅 `.env` 的 `DEEPSEEK_API_KEY`（不外传、不入账本） | 本地 |

## 3 样本（5 组 × 2 次 = 10 次）

选组规则（可复算）：P1 主批中「正文为空」次数最多的组，取前 5 名。实测空正文计数：TC002 3、TC004 3、TC006 3、TC014 3、TC020 3（并列第 5），按组名排序取 **TC002、TC004、TC006、TC014、TC020**。空正文总计涉及 17 组 / 32 次，见 `evidence/p081-quality-report-v2-e136errata.json`。

- 每组 2 次（不是 5 次）：只判「是否仍空」，不做稳定性统计。
- 同组两次使用同一提示，但不构成 `archive_id` 复用（旁路面板不写入档案）。

## 4 费用上界

- 逐次最坏预留 0.786432 × 10 = **7.86432 USD**（此为上界，不是预计支出）。
- 累计账本已花 6.4916082 USD；若批准，本批**新增预算上限单独设为 USD 8**，与既有 USD 50 硬上限并行计（不重置已花额度）。80% 警告、100% 停止规则沿用费用门。
- 实际结算按 provider 返回 usage 退差；thinking 输出会显著抬高 `completion_tokens`，预计实际成本高于旧批的单次 0.046 USD 量级。

## 5 记录与判据

每次调用落盘（`scripts/p081_exec_runner.py` 已支持）：`call_id`、`requested_model`、`response_model`、`thinking_mode`、`max_out_tokens`、`finish_reason`、`content_class`（`ok`/`empty`/`whitespace`/`length_truncated`/`other_failure`）、`retrieval_status`（本批仍无检索证据快照，如实置空）、`candidate_validation`/`publish_status`（`not_applicable_bypass`/`not_published`）。

判据（本批只产出诊断结论）：
1. 10 次全部拿到 HTTP 200 且 usage 完整 → 否则按费用门停批并如实记录；
2. 若 10 次 `content_class` 全部或部分仍为 `empty` → 结论「在 Flash+thinking+393216 下空正文仍复现」，并列出对应 `finish_reason`；
3. 若 `empty`=0 → 结论「旧批空正文在旧参数（8000/无 thinking）下发生，新参数下未复现」，仍不因此宣称质量通过；
4. 任何情况下**不做**发布、不进档案链、不改 `known-limitations` 结论为「已验证」。

## 6 授权前置（缺一不可）

用户当次消息须明确给出：①批准本批执行 ②确认 5 组样本与每组 2 次 ③确认输出上限 393216 与 thinking enabled ④确认新增预算上限 USD 8（累计硬上限仍 50）⑤确认仅用本地 `DEEPSEEK_API_KEY`。

未获上述授权前，`scripts/p081_exec_runner.py --phase P0|P1|P2` 一律不得以真实 transport 运行（本轮零调用）。

## 修订（2026-10-31，Round 123，e166）——按 r120 §5 补齐执行准备

上一版是"计划草稿"，不能直接当可执行授权附件。本节给出离线验收通过的准备件；**仍未获得付费授权**。

### 1. 可直接执行的完整命令（全新专用账本 + 输出目录 + 双限额）

```bat
.venv\Scripts\python.exe scripts\p081_exec_runner.py ^
  --phase P0 ^
  --groups TC002,TC004,TC006,TC014,TC020 --runs 2 ^
  --model deepseek-flash --price-in 0.3 --price-out 1.2 ^
  --max-out-tokens 393216 --timeout 180 ^
  --hard-cap 8 ^
  --parent-ledger docs/acceptance/software-delivery/r13-2026-10-22/evidence/p081-ledger.jsonl ^
  --parent-cap 50 ^
  --ledger docs/acceptance/software-delivery/r13-2026-10-22/evidence/p081-diag2-ledger.jsonl ^
  --out-dir docs/acceptance/software-delivery/r13-2026-10-22/evidence/p081-diag2-runs
```

发送前校验（runner 内置，见 `dual_cap` 字段）：父账本已付 + 父未结算 + 本批最坏（10 × 0.786432 = 7.86432）≤ 50；本批账本必须不存在（新建）、且不得等于父账本；`--hard-cap 8` 不得小于本批最坏。**不得把父账本 cap 改成 8，也不得与其他批次共享余额。**

### 2. 80% 暂停如实保留

单次最坏 0.786432、本批 cap 8 → 预警线 6.4。若每次都顶格结算：前 8 次 6.291456，**第 9 次发送前 6.291456 + 0.786432 = 7.077888 ≥ 6.4 → PAUSE（exit 4）**。因此申请口径是「**最多 10 次，可能提前暂停**」；若 usage 正常退差则可能跑满，也不能说"第 9 次必停"。暂停后不自动确认、不抬 cap、不换账本续跑。

### 3. usage 不完整必须持久停批

sender 缺 usage 分支已改为：顶格入账（estimated=True，不释放）→ 持久写 `<ledger>.batch_stop.log` → 抛错（exit 3）。重启时若存在持久批停，**必须提供外部授权文件**才可开新批：

```bat
echo {"authorized_by":"<用户/批次来源>","batch_id":"p081-diag2"} > diag2-auth.json
... --batch-auth-file diag2-auth.json --append-ledger
```

只给 `--new-batch-note` 不构成授权（离线电池 S5 已验：无授权文件 → 拒绝续发，发送数不变）。

### 4. 正文与终止原因两轴记录

run 文档新增 `content_axis`（empty/whitespace/nonempty）、`termination_axis`（stop/length/other/unknown）、`identity_status`（identity_ok/identity_drift/identity_unknown）；汇总新增 `axes.content_by_termination` 交集与 `axes.identity_status` 计数。`content_class` 保留但不作为判空依据——**空正文 + length 会同时记在 empty 与 length 上，不会从判空中漏掉**。缺 model 记 `identity_unknown`，缺 `finish_reason` 记 `unknown`，都不算成功。

### 5. 收紧实验解释

`p081-run-config.json` 新增 `flash_params_effective`（max_tokens 取自实际发送值 + `deepseek_profile.flash_generation_settings()` 来源，明确 `config.MAX_TOKENS` 只是非 Flash 默认）与 `bypass_equivalence`（level=bypass_partial，差异列 3 条：system_prompt 缺产品 chart_block 追加段、stream=false vs 产品 SSE、未带 conclusions/evidence 全量）。旧 P1/P2 的写法固定为「8000 输出上限 / 未显式指定 thinking」，不写"无 thinking"；模型+模式+额度三者同批变化，不单独归因。`candidate_validation=not_applicable_bypass`、`publish_status=not_published` 保留，不用该批关闭 M1/候选发布/正式质量评测。

### 6. 离线验收结果

`evidence/e166-r120s5-diagnostic-offline-battery.json`：**8/8 PASS**（假 transport，零付费调用）——双限额通过/不足拒绝、账本同路径拒绝、80% 暂停、缺 usage 停批+重启无授权拒绝+有授权放行、两轴与 identity_unknown、身份漂移停批、汇总含两轴与失败明细。
