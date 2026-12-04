# P081 真实执行 P0 校准结果与两项待裁定事项

日期：2026-10-30（Asia/Shanghai）。性质：**执行请求/工程事实记录**，不是裁定，不构成对任何计费语义或预算口径的批准。

## 1. P0 校准事实（1 次真实请求，已发生）

- 授权依据：用户 2026-10-30「批准按预算单 v4 执行真实模型验收，总费用上限 USD 50、最多 212 次请求，严格沿用费用门和停止规则。仅授权使用我指定的本地凭据。」
- 凭据：仅 `.env` 的 `DEEPSEEK_API_KEY` 存在；**无 `ANTHROPIC_API_KEY`** → 冻结计划的双 provider 中 Anthropic 分支无法执行。
- 执行器：`scripts/p081_exec_runner.py`（构造与产品聊天生成路径一致：`compute_chart` → `auto_analyze` → `PromptEngine.assemble` → KB 歌诀追加；发送经 `BatchHttpSender`，官方窗口 1048576 输入预留、唯一 call_id、单次 HTTP、不重试）。
- 请求：TC001（1989-01-15 08:00 男），system 1,743 字符 + user 26,226 字符（JSON 序列化 40,758 字节），`max_tokens=4000`，endpoint `https://api.deepseek.com/v1/chat/completions`。
- 结果：**HTTP 成功**；usage 实测 `prompt_tokens=10933`、`completion_tokens=3997`、`total_tokens=14930`。
- 费用门结论：usage 含未冻结维度 → 按「顶格 estimated」结算 **1.39996032 USD** 并**持久批停止**；账本/审计/停止日志/运行配置均已在 `evidence/` 落盘（`p081-ledger.jsonl`、`p081-ledger.usage_audit.jsonl`、`p081-ledger.batch_stop.log`、`p081-runs/p081-run-config.json`、`p081-runs/p081-summary-P0.json`、`p081-p0-run.log`）。
- 按冻结牌价（in 1.32 / out 3.96 每百万 token）该调用的**实际成本 = 0.03025968 USD**；门按保守顶格多计 **1.36970064 USD**（estimated=true，仍在 USD 50 上限内）。

## 2. 待裁定事项 A：DeepSeek 实际 usage 形状未在冻结维度集内

观测（`provider_usage` 原样）：

```
prompt_tokens=10933, completion_tokens=3997, total_tokens=14930,
prompt_cache_hit_tokens=0, prompt_cache_miss_tokens=10933,
prompt_tokens_details={"cached_tokens":0},
completion_tokens_details={"reasoning_tokens":3997}
```

数值一致性：`hit + miss = 10933 = prompt_tokens`；`cached_tokens ⊂ prompt_tokens`；`reasoning_tokens ⊂ completion_tokens`。即四个未冻结字段均为**分部/派生字段，不额外计费**（官方文档 api-docs.deepseek.com 的 usage 说明）。

- 现状：`KNOWN_USAGE_DIMENSIONS` 为冻结集（r48 §2③/e132 口径），未知维度一律顶格 + 停批。**每次调用都会携带这四字段 → 现口径下无法完成任何一次标准确结算的批量执行。**
- 提案（需批准后方可改码）：把四字段加入冻结集并标注为**派生分部（不计费）**，计费仍只取 `prompt_tokens`/`completion_tokens`；并在 `map_usage` 增加一致性断言（`hit+miss==prompt`，不成立则仍按顶格 + 停批）。反例测试与证据补齐后交付复核。
- 备选：不扩展（则真实批量执行在现门口径下不可行，费用门视为未就绪）。

## 3. 待裁定事项 B：输出上限 4000 导致截断

`completion_tokens=3997` 触及 `max_tokens=4000` 上限（产品聊天同样会在 `max_tokens` 处截断并提示「继续」）。预算单 v3.2 的申请口径为 out≤4,000；若按 4,000 继续，20 组×5 次的报告将系统性截断，影响 Q6「旁生生成质量」判读。

- 选项 1：维持 4,000（节省费用，记录截断，质量判读只对已生成部分）；
- 选项 2：提高至 8,000 或 16,384（每次预留 out 成本提高：8,000→0.03168；16,384→0.06488；实际成本按 usage 结算），并在预算单追加口径修订；
- 选项 3：维持 4,000 但每组允许 1 次「继续」追加调用（会消耗 212 次上限中的次数）。

## 4. 待裁定事项 C：Anthropic 分支缺失凭据

冻结计划为双 provider 各 5 次/组。本地仅 DeepSeek 凭据。

- 选项 1：深求单路执行（P0 1 + P1 20×5 + P2 10 = 111 次，约为原 212 次的一半）；
- 选项 2：等待补充 `ANTHROPIC_API_KEY` 后再执行双路。

## 5. 需要用户决定的顺序

1. A（usage 维度扩展）——不批则无法继续；
2. B（输出上限）；
3. C（是否单路执行）。

已发生的 1.39996032 USD 计入账本（estimated）；本文件不请求报销或调整账本，仅记录实际与顶格之差。
