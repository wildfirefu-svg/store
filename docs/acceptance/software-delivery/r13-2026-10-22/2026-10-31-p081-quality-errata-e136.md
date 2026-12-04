# P081 质量事实勘误（依据 e136 裁定 §3）

- 日期：2026-10-31
- 依据：`2026-10-31-codex-e136-adjudication.md`（§3 质量事实勘误、§4 关键原因、§5 定向本地项）
- 性质：**实施方工程勘误**，不是新裁定，不改变 e136 的结论（记账核对通过、产品质量与 M1 跨入口未通过、R-P08-1 仅部分完成、整体 NOT_ACCEPTED）
- 原件保留：`evidence/p081-summary-final.json`（sha256 `6ab490aa58489ff33930bb98be4507198a441b257a74c39c54e9cfc1e0c4ed67`）、`evidence/p081-p{0,1,2}-run.log`、`r-p08-1-execution-record-20261030.md`（sha256 `9811b41f9822fd48d943f107fff8cc2622b318c72c1efd68717c10eb123e9af6`）均未改写。

## 1 被撤回或被更正的说法

| 位置 | 原表述 | 更正后（可核对事实） |
|---|---|---|
| `known-limitations.md` §6、P081 汇报 | 「33 次命中 8000 上限，其中 32 次的 reasoning 占满预算、正文为 0」 | 交集只有 **11 次**：P1 触顶 33、正文为空 32、**交集 11**、空但未触顶 21。不得把两个集合说成包含关系 |
| `p081-quality-report.json`（v1） | 单一 `truncation_rate` | 改称 **`completion_at_cap_proxy_rate`**（P1 0.33 / P2 0.1）：本批未采样 `finish_reason`，0.33 只是 `completion_tokens>=8000` 的代理率，不是经终止原因核证的截断率 |
| 同上 | 字符均值未标口径 | 明确为**平均值且含空正文**：P1 1792.08（范围 0–7332）、P2 3331.4（范围 0–5606） |
| P081 汇报 | 「P2 复用 10 次（同 archive_id）」 | P2 只是**同组同题重发**，面板未创建 `archive_id`、未走发布链；cache 命中率 0.9922 只证明 provider 提示缓存 |
| 同上 | 「质量在 DeepSeek 单路 20 组范围内可陈述」 | 只能是「**8000 tokens / 未指定 thinking 的旁路实验**」结果；产品默认 16384 输出上限 + thinking 默认 disabled（`config.py:78`、`claude_api.py:448`），旁路未追加 slim_chart/stream/temperature |
| 执行记录 §4 | 质量问题未标注检索缺口 | 补充：P1/P2 全部 110 次 `kb_gejue_count=0`，无知识库检索证据快照，不能追溯具体歌诀/规则条目 |
| 同上 | 终止原因未登记 | 补充：34 条空正文的 `reasoning_tokens` 等于 `completion_tokens`（支持「可见答案预算被推理耗尽」），但 `finish_reason` 未采样，**逐条终止原因 UNKNOWN**，不做进一步推断 |

## 2 更正后的权威口径

质量报告以 **v2** 为准：`evidence/p081-quality-report-v2-e136errata.json`（sha256 `49a85d01cd56c0879d910fe63832bed90eaf49abaa70cbd662cbd4fd42733452`，14,527 B），同字节副本保留在 `evidence/p081-quality-report.json`（live 路径）。生成入口 **可复跑**：`python scripts/p081_quality_report.py`（sha256 `a8999b8d3d8f6b6d1bda12f05560fc2414b1227a5777f3ec035348181177c33e`），只读运行明细与账本、零网络。

v2 关键字段（与 e136 §3 一致）：

| 阶段 | 空正文 | 触顶 | 交集 | 空且未触顶 | 代理率 | 均值（范围） | cache 命中 |
|---|---|---|---|---|---|---|---|
| P1（100 次） | 32 | 33 | 11 | 21 | 0.33 | 1792.08（0–7332） | 0.8206 |
| P2（10 次） | 2 | 1 | 1 | 1 | 0.1 | 3331.4（0–5606） | 0.9922 |

## 3 证据处理缺陷（如实登记）

`evidence/p081-quality-report.json` 的 **v1 原始字节未被保留**：本会话在生成 v2 时直接重写了该路径。索引中登记的 v1 身份（sha256 `3bc5cd6811573b645bc4b38b3baf3bb1d758553673671c1012d6426622dbbd33`）作为其唯一凭据保留在 `evidence-index.json` 的 `revisions` 中，diff 无法复原。这是证据保全上的执行缺陷，不改变任何数值结论；后续同类更正一律**先冻结新名字副本再切换 live 路径**。

## 4 不变结论

- 记账与费用门核对通过（112 唯一 call_id ↔ 112 reserve/112 settle/112 usage；累计 6.4916082 USD；峰值 7.86295488 < USD 50；P0 顶格差额 1.36970064 保留不改写）。
- R-P08-1 仍**只部分完成**，保留「DeepSeek 跨入口发布与复用未覆盖」；R-P06-7 / R-P07-2 / R-P09-1 不得因此变绿。
- 真实付费调用未获新授权；2026-10-31 的 Flash 配置切换为离线实施（`deepseek_profile.py` + 86 passed），**零外呼**。
- 整体交付仍 NOT_ACCEPTED；六冲突 PENDING_SOURCE_REVIEW；干净 Windows / Add-Remove / 再冻结执行 / P12 真人评审 / 提交推送均未获授权。
