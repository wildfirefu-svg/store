# R-P08-1 真实模型执行记录（2026-10-30）

执行方：DeepSeek Harness（agent）。授权：用户当轮明示（见 `decisions.md` Round 77）。

## 1. 授权与边界

- 范围：按 [预算单 v4](r-p08-1-budget-proposal-20261027.md) 执行真实模型验收；**USD 50 硬上限、最多 212 次请求**；严格沿用费用门与停止规则（80% 暂停 / 100% 停止 / 未知或不可核验费用顶格 + 批停止）。
- 凭据：仅用户指定的本地 `.env` 内 `DEEPSEEK_API_KEY`；密钥不写入账本、证据、日志或代码，运行时只从进程环境读取。
- 三项决定（用户）：A 把 DeepSeek 实际返回的 cache/待理字段作为**派生不计费**字段纳入冻结集（计费仍取 `prompt_tokens`/`completion_tokens`，加一致性断言）；B 输出上限 **8000**；C **DeepSeek 单路**（Anthropic 分支因无 `ANTHROPIC_API_KEY` 记「凭据缺失、未执行」）。
- 不授权：提交/推送、正式再冻结、生产库或节气表替换、最终验收。

## 2. 方法（旁路生成复刻，不改产品运行时）

每条请求按产品等价链路构造，但与产品 HTTP 端点解耦（旁路）：

1. 排盘：`bazi_calculator.compute_chart(year, month, day, hour, minute, gender, location, use_solar_time, time_basis)`——输入取自冻结 fixtures `tests/test_charts.json` 的 20 组（TC001/002/004/005/006/007/008/009/013/014/015/016/020/021/024/025/049/050/086/087）。
2. 结构化分析：`auto_analyzer.auto_analyze(chart)` → `PromptEngine(reasoning_mode="normal").assemble(chart, pre_analysis, topic="sihechu", question=Q)`，Q 为固定问题（格局用神、事业财运婚姻健康、大运流年，并要求给出依据）。
3. 知识库歌诀：`BaziKnowledgeBase().fulltext_search("格局 用神 旺衰 命运", 5)`（与 `api_server` 的 `topic_kw_map['sihechu']` 行为一致；多词查询返回 0 条属当前产品行为）。
4. 发送：`https://api.deepseek.com/v1/chat/completions`，`model=deepseek-v4-pro`，`max_tokens=8000`；经 `scripts/p081_budget_gate.py` 的 `BatchHttpSender`（call_id 自生成、payload 身份与形状冻结、逐次最坏预留 1048576 输入 token、禁隐式重试、批停止持久、原始 usage 审计）。

运行器：`scripts/p081_exec_runner.py`（本轮新增；只读 fixtures、只写 `evidence/` 下账本与明细）。

## 3. 调用计划与实际

| 阶段 | 计划 | 说明 |
| --- | --- | --- |
| P0 校准 | 1 次 | 首次暴露 usage 维度未冻结 → 顶格结算 + 批停止（见 §4） |
| P0b 校准 | 1 次 | 决定 A/B 后重跑同一组，确认标准结算 |
| P1 主批 | 20 组 × 5 次 = 100 次 | 每组重复 5 次用于一致性观察 |
| P2 复用 | 10 次 | 复用/追加请求（按预算单口径） |
| 合计 | 112 次 | ≤ 212 次上限；Anthropic 分支 0 次（无凭据） |

## 4. P0 校准发现的两处产品/契约问题（已按用户决定处理）

1. **usage 维度未冻结**：DeepSeek 实际返回 `prompt_cache_hit_tokens`/`prompt_cache_miss_tokens`/`prompt_tokens_details`/`completion_tokens_details`，费用门按「未冻结维度」顶格 1.39996032 USD 并批停止（实际成本 0.03025968 USD，多计 1.36970064）。→ 用户决定 A：纳入冻结集为派生字段 + 一致性断言（`hit+miss==prompt`、details 为父字段子集；不符仍顶格 + 停批），并补 4 项测试（54 passed）。
2. **输出被截断**：`max_tokens` 分别以 4000、8000 命中（`completion_tokens≈max_tokens`）。→ 用户决定 B：上限 8000；仍可能截断，已写入 [known-limitations](../../../user/known-limitations.md) §6。

## 5. 证据清单

- 账本：`evidence/p081-ledger.jsonl`（reserve/settle/stop/resume 逐行，含成本与预算占用）。
- 原始 usage 审计：`evidence/p081-ledger.usage_audit.jsonl`（按 call_id 保存 provider 原样 usage；不含对话与凭据）。
- 批停止/恢复：`evidence/p081-ledger.batch_stop.log`。
- 运行明细：`evidence/p081-runs/`（每次请求的 prompt 身份、四柱、usage、耗时、content）。
- 汇总：`evidence/p081-summary-final.json`、`evidence/p081-quality-report.json`、`evidence/p081-p1-run.log`、`evidence/p081-p2-run.log`。

> 说明：P1 进程启动早于 `usage_inconsistencies` 审计字段补丁，故 P1 的 usage 审计行缺该键；一致性断言本身在该批仍强制执行（违例即顶格 + 停批），P2 批起含该键。
