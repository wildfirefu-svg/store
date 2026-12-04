# status.md — 软件交付目标运行台账（run-2026-10-22-a）

创建：2026-10-22 11:33（Asia/Shanghai）｜执行方：DSH 会话（本 goal 第 1 轮）

## 当前相位
P00（恢复真实现场并固定交付口径）— awaiting_review（ADJ-005/010 维持：P00 暂不正式关闭；收敛回执由 r13 协调入口统一提交，见 ADJ-014）。

## ADJ 入账（2026-10-22，裁定台账 docs/handoffs/2026-10-22-codex-adjudication-ledger.md）
- ADJ-001：B 限定技术里程碑验收通过（m01130 子目标可按此限定关闭）；过程偏差不追认。
- ADJ-002：a5c1 包装失败（meta_parse）维持；98 passed 独立测试证据有效，分层引用。
- ADJ-003：rail 身份变化已归属获批夹具补依赖批（163294B/EDB615A1→164342B/9F65C0A3），以后用新钉值。
- ADJ-004：g34 限定技术验收 PASS（233 passed/14 deselected）；B2 对账表 b2-acceptance-map.md 为四书线待办（不属本目录写入面）。
- ADJ-005/010：P00 不正式关闭；P01 文本准备获准继续。
- ADJ-006/011：R1 偏离拒绝，r-2 维持 partially-resolved→待删除迁移补丁方案（d-8）。
- ADJ-007/012：r-4/r-5 默认保留，只读分类清单准备获准（d-9）。
- ADJ-008/013：P04 只读设计对账获准；r13 为协调者，本目录提供独立读取差异作审查输入。
- ADJ-009：G34 前修复包装五处 `$(…)`→`$((…))` 文本差异如实登记，技术结果成立。
- ADJ-014：d-6 目录选择问题已裁定——r13 主协调入口、run-a 独立核查/历史记录保留；物理不合并；run-a 不另建 response 回执文件。

## round-3/4 对账结论（实测溯源）
- r-1 superseded：Round 11 的 7 failed 明细已溯源（chart-core-acceptance §13.4），被 `docs/CHART_CORE_TEST_BASELINE_2026-10-23.md`（2542 passed/0 failed；§14 Round 12 修复后 2546/0）取代；全量绿仍须 P03 以当前代码身份复跑。
- r-2 partially-resolved：R2 已实施（skyfield 适配器＋de440.bsp）；R1 偏离原裁定——内置后端保留（`_ALLOW_BUILTIN_FALLBACK=False`＋`_builtin_*` 存在），待用户裁定。
- r-3 resolved-documented：6 条节气 midnight-boundary 分歧已在证据文档定性。
- Q1＝模式 B（服务编排）已裁定（decisions.md d-4），P08/P11 以此为设计输入。
- r-8 corrected：§3 八项依据全部存在（此前文件名误判）；D12 设计文档存在、实施验收未确认（r-7）。
- 台账一致性修复：本文件与 residue-registry.json 在 round-3 未落盘，round-4 按盘上实测重写。

## 下一步
1. P04 差距映射（只读）已完成初版：book 面契约（`2026-10-21-analysis-archive-revision-contract.md`）与 person 面（`data_store.py` 16 表）已盘点，四缺口＝chart_version / canonical sha256 / 旧版本不可变 / consultation_fact 专表。注意：r13 已实施 P04 代码层（Round 17，63 passed/2 skipped），本目录继续独立准备的边际价值低——待 d-6 口径裁定后再决定是否深入。
2. 用户确认 P00 收口后进入 P01（冻结首版功能与用户验收；决策点＝R1/R2/206 项归属）。

## 真实阻断
- 四书线 G3/G4 与 B 批已交付、待其专门 goal 仲裁验收；本目标不重签。
- tracked 数据修改、提交/推送、真实模型预算均未获本目标授权。

## 最新已验证事实（本轮只读实测，exit 0）
- 主工作区 `G:\project\agent`：HEAD `3226bc8bc41c0f0becff8595eb2982eccbd17c3d`，分支 `main`，与目标文件 §10 观察点一致。
- 未提交变更 206 项＝24 M＋182 ??；含核心文件改动（`bazi_calculator.py`、`api_server.py`、`mcp_server.py`、`lunar_calendar.py`、`claude_api.py`、`RELEASE_MANIFEST.txt`、`README.md`、`AGENTS.md`、`.env.example`）及大量 `.tmp-tN-*` 工作脚本、`test_*.json`、`report_*.pdf`×10。HEAD 不代表交付身份。
- worktree：主工作区＋7 个持久 worktree（含 `G:/project/agent-a15-integration` @8902635f `codex/a15-integration`＝四书线集成位置）＋3 个 pytest 临时 worktree（1 个 locked，残留待处置登记）。
- `docs/acceptance/` 此前仅有 `chart-core-2026-10-22.md`、`golden-adjudication-2026-10-22.md`；software-delivery 下现存在**两个并行运行目录**：本目录（11:33 建）与 `r13-2026-10-22/`（另一会话 session-2e4c6b99，P00/P02/P04 代码层已完成、证据更全）——合并口径待裁定（d-6）。

（round-1 三步已完成并并入上文结论；当前待办见"下一步"。）

## 真实阻断
- 四书线 G3/G4 与 B 批已交付、待其专门 goal 仲裁验收；本目标不重签。
- tracked 数据修改、提交/推送、真实模型预算均未获本目标授权。
- 双运行目录冲突：`r13-2026-10-22/` 与本目录并行推进同一目标且进度更靠前；合并/废弃/以谁为主待裁定（decisions.md d-6，建议以 r13 为主权威）。
