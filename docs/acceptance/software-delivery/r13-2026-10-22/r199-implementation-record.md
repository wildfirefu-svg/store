# R-199 四项裁定实施记录（第 131 批 / e494）

日期：2026-11-22，Asia/Shanghai。依据：[用户裁定](2026-11-22-user-r199-four-approvals-adjudication.md)。
本轮**改了产品源码**（api_server.py、data_store.py、requirements*.txt、ruff.toml）与测试——这是自第 1 批以来
第一次按具名裁定动手改产品面；此前 130 批是只读门禁加固。不构建交付包、不外呼模型、不提交、不推送。

## 1. 总览

| 项 | 裁定 | 状态 | 关键验证 |
|---|---|---|---|
| R-37 | 静态目录/模板按仓库根解析，不依赖 cwd | 已修 | `tests/test_api_paths.py`（子进程 `cwd=tmp_path`）2 passed |
| R-39 | `restore_from` 原子换入 | 已修 | `tests/test_backup_restore.py` 18 passed（摘掉 strict xfail） |
| R-40 | `playwright` 移出产品依赖 | 已修 | `check_requirements_contract.py` PASS（`tooling=0 dev_deps=9`） |
| R-41 | 聊天流接 `bazi_report_validator` + RAG 注入 | 已修 | `tests/test_api.py` 两条 skip 转真跑；SSE 24 项离线核验 PASS |
| R-46 | `ruff check .` 排除评审副本 | 已修 | `check_ci_lint_scope.py` PASS（全树 0 error） |
| R-45/R-47 | 三个报告脚本转 pytest 断言 | 已转 | 6 条新断言；`check_test_file_collection.py` 声明表清空后 0 零节点 |
| 20 条无 phase 残留 | 按影响面补 `phase` | 已补 | `check_phase_matrix.py` `phases=13 issues=0` |

合并跑：`pytest tests/test_api.py tests/test_api_paths.py tests/test_backup_restore.py tests/test_consistency.py
tests/test_bingyao.py tests/test_gejue_search.py tests/test_gate_battery.py tests/test_check_test_file_collection.py -q`
→ **110 passed / 69.45 s**。

## 2. 逐项实施

### R-37 `api_server.py` 静态目录用 cwd 相对路径

- 改动：`BASE_DIR = Path(__file__).resolve().parent`；`/static` 挂载、四个 `templates/*.html` 的 `open()`、
  `benchmark.html` 的 `FileResponse` 全部改成 `BASE_DIR` 绝对路径。原先在非仓库根启动会
  `RuntimeError: Directory 'static' does not exist`（`api_server.py:397` 旧行号）。
- 未改：`_import_tool` 里四处 `'knowledge-base/x.py'` 相对路径——`os.path.isfile` 判否后会回落
  `import`，不在崩溃路径上；不改是为避免顺手扩大改动面。
- 验证：`tests/test_api_paths.py` 用子进程把 `cwd` 设到临时目录、`BAZI_DB_PATH` 隔离，断言
  `BASE` 指向仓库根、`/` 与 `/static/app.js` 均 200。

### R-39 `data_store.restore_from` 非原子覆盖

- 改动：先在同目录写 `bazi.db.restore-staging-<pid>-<ms>`，`src.backup(dst)` 写 staging；异常时删 staging 再抛；
  `finally` 关源连接；换入前删陈旧 `-wal`/`-shm`（活动库是 WAL，`data_store.py:72`）；最后 `os.replace`。
- 测试：摘掉 `tests/test_backup_restore.py` 的 `@pytest.mark.xfail(strict=True, reason="R-39…")`；
  fake `backup` 改为只抛异常（原来还会 `DELETE FROM charts`，但 staging 库此时无表，会变成
  `sqlite3.OperationalError: no such table: charts`，测的就不是原问题了）；新增断言残留 staging 文件为空。
- 边界：崩溃在 `os.replace` 之前只会留下 staging 文件，不会出现半套库。

### R-40 `playwright` 在生产依赖里

- 改动：`requirements.txt` 删掉两行（注释 + `playwright>=1.40.0`）；`requirements-dev.txt` 增同样一行并注明用途；
  `scripts/check_requirements_contract.py` 的 `TOOLING_ALLOWED` 置空。
- 验证：门输出 `imports=13 deps=13 tooling=0 dev_deps=9`。

### R-46 lint 扫描面

- 改动：`ruff.toml` 的 `extend-exclude` 增加 `docs/acceptance`（Codex 评审副本含故意写坏的探针，
  例如 `p8_reconcile.py` 的 invalid-syntax）与 `evidence`（候选运行时快照含整份 torch 源码）。
- 验证：`ruff check .` → `All checks passed!`；`check_ci_lint_scope.py` → `ruff_rc=0 errors=0 review=0 product=0`。
- 已知非阻断噪声：仓库根的历史临时目录（`bazi_verify_runtime_*`、`e478-*`、`.tmp_rt/`）仍被扫到并打出
  `Invalid # noqa directive` 警告，不影响退出码。

### R-41 聊天流的两条接线义务

- 改动（`api_server.py`）：
  - `_rag_enabled()`：`BAZI_RAG` ∈ {1,true,yes,on}；开启时把
    `_similar_cases_section(chart)`（标题「类似命例（仅供参考，非当前命主）」）拼进 system prompt。
  - `_validation_note(chart, text)`：调 `bazi_report_validator`，返回（去寒暄后的正文，校验提示）。
  - 流式侧：新增 `pending` 缓冲——未进入正式报告（`_FORMAL_REPORT_START` 未命中）前最多压
    `_PRELUDE_HOLD_CHARS=40` 字符（硬上限 400），命中报告开头即剥离寒暄，避免「好的，我将…」先吐给用户。
  - 收尾：校验提示非空时作为独立 reply 事件下发，并计入 `final_text`（原先的 `final_text = report_text or reply_text` 删除）。
- 验证：`tests/test_api.py` 两条 skip 摘除后真跑（断言提示含「系统校验提示」「火库为戌」且寒暄不出现；RAG 开启时
  system prompt 含「类似命例」「非当前命主」）；`pytest -k chat_stream` 7 passed。
- 顺带证明未破坏既有流式行为：重采 SSE 收据
  `scripts/verify_sse_stream.py --receipt …/evidence/e461-raw/sse-stream.json` → 24 项全 ok、
  `candidate_sha256=6caa034abdb2…`、`outbound_network_calls=0`。收据已过期问题由重采解决（不手改旧摘要）。

### R-45 / R-47 三个「名字叫 test_」的报告脚本

- `tests/test_consistency.py`：抽出 `PATTERNS_PATH`、`MILESTONE=90`、`_load_patterns()`、`consistency_score()`
  （惩罚 errors×2 + warnings，满分 total×5），新增 `test_patterns_corpus_loads`、
  `test_no_rule_errors_and_consistency_meets_milestone`（实测 97.3% ≥ 90）。
- `tests/test_bingyao.py`：样本提为模块常量 `CASES`，新增两条断言（知识库病药齐备、样本标注完整）。
- `tests/test_gejue_search.py`：新增两条断言（查询语料非空、阈值助手为整数）。
- 三个报告 JSON（`tests/consistency_report.json` 等）都被 git 跟踪，pytest 路径**只算不写盘**。
- 声明表收缩：`scripts/check_test_file_collection.py` 的 `ZERO_NODE_DECLARED` → `{}`；
  `scripts/affected_tests.py` 的 `NON_PYTEST_SCRIPTS` → `{}`。门复跑 `files=318 nodes=4361 zero_node=0 residues=73`。
- 连带：`tests-skip-inventory.md` 删掉两行已不再 skip 的登记（46→44 行），`check_skip_inventory.py` PASS。

### 20 条无 phase 残留归属

| phase | 残留 | 依据 |
|---|---|---|
| P03 | R-44 | 知识准入（四书冻结与准入） |
| P05 | R-04、R-05、R-15、R-18、R-20、R-21、R-26 | 知识库/冻结数据/章节口径 |
| P06 | R-P06-7 | 付费诊断批 |
| P07 | R-17 | 评测/口径 |
| P08 | R-P08-1 | 付费诊断批 |
| P09 | R-P09-1、R-45、R-47 | 报告脚本口径与诊断批 |
| P10 | R-27、R-28、R-P10-2 | 桌面端/服务鉴权与诊断批 |
| P11 | R-P11-1、R-P11-4 | 安装/签名/外部资源 |
| P12 | R-30 | 发布与回滚 |
| P10 | R-42 | junction 守卫环境（未批准，仍 open） |

补完后 `p01-p12-completion-matrix.md` 删掉「未归阶段的未验收残留」整节，阶段行集合由
`check_phase_matrix.py` 重算（`phases=13 issues=0`）。

## 3. 台账与身份

- `residue-registry.json`：7 条翻 resolved（R-37/R-39/R-40/R-41/R-45/R-46/R-47，`resolved_by=["e494"]`），
  20 条补 `phase`。结果 `items=73 open=27 resolved=46`。
- `source-identity.json` 用 `scripts/record_source_identity.py --apply` 重录（46 个产品文件，
  `identity_sha256=f5bd5331121ac0c0…`）——源码身份跟着本轮真实改动走，不由手改。
- `evidence/e494-raw/`：9 份命令原始输出（ruff、ci-lint-scope、requirements-contract、skip-inventory、
  phase-matrix、test-file-collection、三组 pytest），全部 rc=0。

## 4. 仍未完成（不在本轮授权内）

R-42（junction 守卫环境）、R-27/R-28（桌面端 401 / MCP token）、A（提交推送）、B（USD 8 付费批）、
C（再冻结 + R-18）、D（Q2 范围）、F（r126→r128 发布身份）以及外部六项仍待裁/待资源；整体结论仍
**NOT_ACCEPTED**。
