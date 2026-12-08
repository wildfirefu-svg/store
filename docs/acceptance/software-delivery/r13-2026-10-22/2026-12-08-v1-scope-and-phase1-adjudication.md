# 2026-12-08 v1.0 交付路线与 Phase 1 裁定记录

- **日期**：2026-12-08（Asia/Shanghai）
- **事项**：确定玄机子（XuanJiZi）v1.0 交付边界（路线 A：务实 v1.0 交付版）及 Phase 1 阻塞项集中裁定。
- **授权**：用户 2026-12-08 明确指令「按建议执行」（对应《项目分析、功能图谱与完成路径》中的路线 A 与 Phase 1–4 路径）。
- **关联文档**：
  - `docs/acceptance/software-delivery/r13-2026-10-22/2026-12-08-r88-r70-r87-closure.md`
  - `docs/handoffs/2026-12-08-classic-supply-id-review-package.md`
  - `docs/user/known-limitations.md`

## 裁定结论

| 事项 | 结论 | 依据与说明 |
|---|---|---|
| **交付口径** | **采纳路线 A（务实 v1.0 交付版）** | 交付 Windows 桌面端安装包 + 源码级 REST/MCP；明确披露安装包不含 MCP、无代码签名、本地库明文落盘、6 条 HKO 节气冲突与 2027+ 预测期 ΔT 偏差。 |
| **R-87 / R-86 门规卡点** | **采纳方案 C** | 允许 `resolved` 残留承托已裁定不可恢复的缺件（核实 `scripts/check_ledger_consistency.py` 已实现该规则）；丢失的 r126 安装器与清单不再追讨，改以新统一构建 + 外部备份副本替代。 |
| **S1 古籍供给身份（D1–D4）** | **批准 D2 定值** | 显式裁定以现行穷通 2312 取代冻结 2373，定值 `SUPPLY_ID = 51ae73630a23c449101131819f58e4ffee81820e995b244633ff5b09322068cd`；确认 D1/D3/D4 口径并在已知限制保留说明。 |
| **R-80（Docker）** | **纳入本轮 Phase 2 顺手修复** | 改动极小（补 `.dockerignore` + `docker-compose.yml` 注入 `BAZI_DB_PATH`），修复后仍注明本机无 Docker 环境需在有 Docker 主机复验。 |
| **Phase 2 工程收口清单** | **批准执行** | `app.spec` 防测试 WAL 进包（R-83/R-93）、C4 树静默门（R-91/R-92）、`test_classic_supply_wiring.py` 编码契约（R-82）、MCP 性别校验（R-75）、`data_store.py` 恢复重试与损坏库提示（R-73/R-78）、离线案例检索快速退化（R-76）、管理端点独立限流桶（R-85）、PDF 临时目录隔离（R-84）。 |

## 执行范围与禁止范围

- **本轮执行范围**：写入本裁定文件、实施上述 Phase 2 工程修复并补齐/运行对应单元测试与静态校验。
- **本轮禁止范围**：
  - 未获用户单次明示提交授权前，**不执行 `git commit` / `git push`**；
  - 不修改被跟踪的数据产物（`knowledge-base/*.json`、`tests/case_db.json`、`data/*.json`、`benchmark/datasets/*.jsonl`）；
  - 不在未同步重登哈希前直接改动被高频字节登记的既有台账正文（`status.md`、`final-acceptance-readiness.md`、`evidence-index.json`）。

## 未决项与下一步

1. 在具备正常 `_ssl`/`_ctypes` DLL 初始化能力的本机交互终端执行全量非 E2E 测试（`pytest -m "not e2e"`）及 `scripts/refreeze_v2_executor.py`（清零 R-04/R-05/R-66）并同步重登台账哈希。
2. 获用户明示授权后提交入库并在干净克隆复跑门禁（关闭 R-74），统一构建最终候选 `r136`。
3. 在未装 Python 的干净 Windows 实机上完成 `r136` 安装→起窗→核心流→升级→卸载闭环（关闭 R-90 / R-P11-1 / R-P11-4 / R-27）并完成最终验收签收。
