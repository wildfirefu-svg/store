# decisions.md — 有效授权与设计裁定登记

## 目标文件自带口径（本目标执行依据，非新裁定）
- D01–D13、R1/R2：见 `docs/superpowers/specs/2026-10-22-mvp-decisions.md`（待 P00 对账时复读核对）。
- §3 四项旧档案契约收口：legacy_unvalidated、failed 不直连 validated、基础命盘身份静态化、事实集合绑定版本。
- 优先级：用户最新明确指令 → 有效批准/裁定 → AGENTS → 本目标约束 → 历史摘要。

## 本轮决定（2026-10-22）
| # | 决定 | 依据 |
| --- | --- | --- |
| d-1 | run-id 取 `run-2026-10-22-a`（目录此前不存在，无覆盖） | §6 |
| d-2 | 四书线成果仅作依赖引用，验收/预算以四书专门 goal 为准 | 目标文件 §10/§283 |
| d-3 | 本轮只读对账＋建台账；不改 tracked 数据、不提交、不触碰真实用户库 | §5 |
| d-4 | P00 对账发现 Q1（架构模式）已有裁定：`docs/superpowers/specs/2026-10-22-q1-architecture-adjudication.md` 裁定**模式 B（服务编排模式）**——桌面仅壳、CLI/MCP/REST/桌面同进同进程 ServiceRuntime；P08/P11 以此为设计输入，不再重议 | `2026-10-22-q1-architecture-adjudication.md` |
| d-5 | Round 11 残留 r-1 已被 2026-10-23 新基线（`docs/CHART_CORE_TEST_BASELINE_2026-10-23.md`：2542 passed/0 failed）取代；r-1 转 superseded，全量绿以新一轮当前代码身份复跑为准 | ev-004/ev-007 |
| d-6 | 发现并行运行目录 `r13-2026-10-22/`（另一会话 session-2e4c6b99 建，P00/P02/P04 代码层已完成、证据更全）：本目录不废弃不合并，只记录差异并建议以 r13 为主权威、run-a 仅保留独立核查价值；合并或废弃须用户裁定 | ev-010 |
| d-7 | 裁定台账 `docs/handoffs/2026-10-22-codex-adjudication-ledger.md` 已全文读取并采纳（ADJ-20261022-001~014）。关键角色变化（ADJ-014）：r13 为主协调入口，其原执行者为协调者；run-a 转独立读取/差异提交，不写相同产品文件，不创建 convergence 文件（r13 协调者特许写入面），不创建 run-a `codex-adj-20261022-response.md`（尚未创建，按 ADJ-014 改由 r13 convergence 统一回执）。d-6 的目录选择问题已由 ADJ-014 裁定解决 | ADJ-014 |
| d-8 | R1 偏离不被接受（ADJ-006/011 维持原 §6 R1 删除裁定）：r-2 的"R1 保留内置后端"方案作废，待准备删除＋消费者同步迁移补丁方案（只读清单先行） | ADJ-006/011 |
| d-9 | r-4/r-5 处置口径（ADJ-007/012）：默认全部保留，逐对象只读分类与处置清单准备获准；禁止 unlock/remove/prune/clean/reset/stage/commit/push | ADJ-007/012 |

## 待裁定/待授权
- tracked 数据修改、git 提交/推送、真实模型调用预算、安装包构建与签名资源：均未授权，需要时按 §5 一次性提出带完整材料的请求。
