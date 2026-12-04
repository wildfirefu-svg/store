# T12 决策输入：复用路径的冻结 claim 快照（2026-11-03，e299）

- 依据：`2026-11-03-codex-r193-adjudication.md` §2①（正式生成与修订发布都传同一冻结 retrieval state/证据快照）与 §T3 结论（正式核心结论、状态、依据同源一致）。
- 现状缺陷：复用分支写 `structured_summary` 只含 `{archive_reuse, archive_id, condition_key}`，done 事件无 `analysis_id`，页面/PDF 能读档案但复用路径不携带冻结 claim 支撑（G-T3-1 / R-25）。
- 本文只补充**决策所需事实与实施代价**，不代表已授权改动。

## 1 关键事实（实测 + 代码）

| 事实 | 值 | 来源 |
| --- | --- | --- |
| 仓库根 `bazi_data.db` 已发布档案 | 4 条 | 直读 sqlite |
| 其中带 `evidence_json.claims` / `validation` / `knowledge_retrieval` | **0 / 0 / 0** | 同上（这 4 条是 T1/T2 之前生成的） |
| 其中带 `structured_json.local_analysis` | 4 / 4 | 同上 |
| 用户目录库档案 | 0 条（55 图表） | 同上 |
| 复用前置：档案 `validation_strategy` 必须等于当前 `claim-support-v1` | `_archive_validation_strategy` 对无记录档案返回空串 → 永不复用 | `api_server.py:1900-1906`、复用守卫 `api_server.py:2474-2500` |
| 旧策略不复用已被测试钉住 | `tests/test_s9_claim_support.py::test_old_strategy_archive_not_reused_fail_closed:429` | 测试 |

**推论**：legacy（pre-gate）已发布档案在复用路径上**天然被排除**（fail-closed），因此「复用档案没有 claim 快照」这一最坏情况不会出现在复用时——复用只可能发生在当前策略下发布的档案上，而这些档案一定带 `claims`/`validation`/`knowledge_retrieval`。这让 T12 的方案选择不必再处理「回填历史档案」的复杂分支。

## 2 三个选项的实施代价

| 选项 | 改动 | 代价 | 风险 |
| --- | --- | --- | --- |
| **A 回填冻结 claim**（推荐） | 复用分支 `structured_summary` 增 `analysis_id`(复用登录的 analysis id)、`archive_analysis_id`、`validation_strategy`、`validation_ok`、`claim_count`、`knowledge_retrieval.state`、`inherited_from`=archive_id；done 事件同字段 | 约 25–35 行（`api_server.py` 一处分支 + done 事件字典）；测试改 `tests/test_p03_cross_surface_claims.py:185-191` 与新增复用断言 | 低：数据来自同一条已发布档案，不重新校验、不改变发布门 |
| B `state=reused_from` + `source_archive_id` | 只标来源，不给 claim 细节 | 约 10 行 | 中：审核方无法从复用事件核到 claim，仍需读档案；S9「依据同源」仍靠间接 |
| C 只写文档 | 0 | 低 | 高：G-T3-1 保持 open，T3 判据无法完全闭合 |

## 3 若选 A 的最小实施清单（未执行）

1. `api_server.py` 复用分支：从 `reused_archive` 读 `evidence_json` 的 `claims`/`validation`/`knowledge_retrieval` 与 `structured_json.local_analysis` 的摘要，写入 `structured_summary`（**不复制大对象**：claims 只存 `claim_count` + `claim_ids`，正文/证据仍指向档案）。
2. done 事件：补 `analysis_id`、`archive_analysis_id`、`validation_strategy`、`validation_ok`、`inherited_from`、`knowledge_retrieval_state`。
3. 测试：
   - `tests/test_p03_cross_surface_claims.py` 复用断言改为「done 的 claim 摘要 == 档案 claims 摘要、`inherited_from` == archive_id」；
   - 新增 `tests/test_t12_reuse_claim_inheritance.py`：①复用 done 携带与档案一致的 claim 摘要；②legacy 档案不被复用（fail-closed，引用既有 e279 用例）；③复用不新增模型调用、不改档案字节。
4. 文档：`quality-gates.md` Q5/Q8 行、`stability-obligation-assertion-map.md` S9-1b 行、`adjudication-index.md` T12 条目状态。

## 4 不主张

- 不主张 A 能替代真实模型/真人样本上的验证（Q3/Q4 人工判定仍缺）。
- 不主张复用事件需要重新跑校验器（复用语义是「沿用已发布版本」，不是「重新发布」）。
- 本文件不构成实施授权；A/B/C 由裁定方选择。
