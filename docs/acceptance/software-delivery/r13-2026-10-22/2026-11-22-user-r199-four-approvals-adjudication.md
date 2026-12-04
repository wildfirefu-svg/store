# 用户裁定：R-199 四项（E 类打包 / lint 扫描面 / 报告脚本转断言 / 残留相位补齐）

日期：2026-11-22，Asia/Shanghai。依据：用户对 `adjudication-request-20261119-r156.md` §2B 相关四个问题
的**明确选择**（逐项原文见下）。这是执行授权，不是最终验收、不是产品发布、也不是 Git 提交授权。

## 1. 批准项

| # | 裁定 | 用户选择 | 执行边界 |
|---|---|---|---|
| 1 | **E 类最小源码修改打包批准**：R-37、R-39、R-40、R-41 | 「打包批准这 4 项」 | 只改这 4 项对应代码与测试；每项一条可失败的验证；不改无关代码风格 |
| 2 | **R-46 lint 扫描面**：`ruff check .` 在交付树上红（51 条全在 `docs/acceptance/**/codex-review-*/` 评审副本，产品源码 0 条） | 「批准 ruff 排除证据目录」 | 只改 `ruff.toml` 的 `extend-exclude`；不格式化、不改写历史证据副本 |
| 3 | **R-45 / R-47 报告脚本口径**：三个「名字叫 test_ 但只有 `run()`」的文件 | 「转成 pytest 断言」 | 新增 pytest 断言入口；指标阈值若本就达不到，如实保留为已知失败并挂残留，不放宽阈值 |
| 4 | **20 条无 `phase` 残留的相位归属** | 「授权补 phase 字段」 | 按登记表 `next_action`/影响面逐条补 `phase`，然后重算 `p01-p12-completion-matrix.md` 的阶段行集合 |

## 2. 明确不在本次授权内

- **R-42**（junction/符号链接守卫）：仍缺可执行环境，本次未批准改写测试写法。
- **R-27 / R-28**（桌面端 401、MCP token）：属 §2 E 项旧清单，本次未单独选择，维持待裁。
- **A（提交/推送）、B（USD 8 付费批）、C（再冻结 + R-18 章名）、D（Q2 范围）、F（r126→r128 发布身份）**：未回答，维持待裁。
- 不改被跟踪数据（`knowledge-base/*.json`、`tests/case_db.json`、`data/*.json`、`benchmark/datasets/*.jsonl`）；
  不构建交付包、不外呼模型、不提交、不推送。

## 3. 执行约束

1. 每项改动前后各留一份可复算证据（命令 + 原始输出），进 `evidence/eNNN-raw/`，并在 `evidence-index.json` 立条。
2. 关残留必须走 `check_residues.py` 的 `resolved_by` 语义：`resolved_by` 指向实际完成该修复的证据 id；
   `clear_when` 写的东西没被真正验证过，就把残留留在 open。
3. 全量电池必须复跑至 `RESULT: PASS`；任何因本次改动新增的失败，不许用「known-fail」抹平。
4. 本次不改整体结论：整体仍 **NOT_ACCEPTED**；判据 1–5 中依赖干净 Windows、M3 真人、独立审核的部分不受影响。

## 4. 执行入口

实施记录：[r199-implementation-record.md](r199-implementation-record.md)（随每批追加；未完成前本行为「进行中」）。
