# 验收验证 Runbook（独立审核可直接照跑）

> 生成：2026-11-03（Round 193，e272）。目的：让独立审核者用**一条条命令**复现本 run 的验证现状，而不必读 267 条证据。
> 口径：下表「当前预期」是 2026-11-03 的实测值；数字会随后续修复变化，**以 `evidence-index.json` 里最新证据为准**。

## 0. 环境前置（不做这两步会有假失败）

| 前置 | 做法 | 为什么 |
| --- | --- | --- |
| git 用 Windows 版 | `PATH="/c/Program Files/Git/cmd:$PATH"` 放到最前 | DSH bash 默认取 `/ucrt64/bin/git`（2.56），它与 `/usr/bin/sh.exe` 的 msys 命名对象冲突，`git clone --shared` 报 `NtCreateDirectoryObject ... 0xC0000022`（R-07，e257 有机制证据） |
| 可写临时目录 | `mkdir -p "$HOME/tmp" && export TMPDIR="$HOME/tmp" TEMP="$HOME/tmp" TMP="$HOME/tmp"`（任意可写目录均可） | 本机 `%TEMP%` 不可写 → `tempfile.gettempdir()` 回落到仓库根，pytest basetemp / PDF 临时文件会污染工作区并偶发 `PermissionError` |

解释器统一用 `./.venv/Scripts/python.exe`；Windows 上**不要**给外层设 `PYTHONIOENCODING=utf-8`（见 AGENTS.md Project Learnings）。

## 1. 台账与文档自洽（秒级）

| # | 命令 | 当前预期 | 说明 |
| --- | --- | --- | --- |
| 1.1 | `python scripts/check_ledger_consistency.py` | `RESULT: PASS` | 校验：证据 id 唯一、artifact 存在且 sha256 匹配、residue 的 `resolved_by` 存在、矩阵阶段合法、文档内 `eNNN` 引用都存在 |
| 1.2 | `python scripts/check_citation_integrity.py` | `PASS`，`rules=11310 chapter_ok=10855 chapter_mismatch=13 literal_missing=0`，并打印 `LEVELS literal=10855 chapter_confirmed=116 locator=13 multi=4 unresolved=322` | 逐字/书级 100%；五级定位口径见 e285；13 条章级错标待 T6（未授权改章名） |
| 1.3 | `python scripts/locator_report.py` | `TOTAL rules=11310 literal=10855 chapter_confirmed=116 locator=13 multi=4 unresolved=322` | 与 1.2 的 LEVELS 行必须逐项相等（两套独立实现互为交叉校验）；只报位置，不改数据 |
| 1.4 | `python scripts/q2_t7_prepare.py identity` | 5,196 例 / **111 位命主** / 开发集 41 / 剩余 **70** / 同身份重复题对 **17,190** | Q2 语料身份清单（只读）；跨文件重复对 17,380 与同身份 17,190 不可混用（e263 勘误、e282） |
| 1.5 | `python scripts/q2_t7_prepare.py v2` | 11 项 canonical 输入绑定（git HEAD、计算器、条件口径、KB、节气表、iztro 版本…），`frozen=false` | T7 v2 候选**准备**；不冻结、不替换、不重建 |
| 1.6 | `python scripts/q2_pool_pollution.py` | `70 → clean 69 / used_in_eval 0 / has_chart 1` | 候选池污染核查（只读）：0 位进过历史评测运行；1 位有本地命盘但无已发布档案 |
| 1.7 | `python scripts/q2_labeling_worklist.py` | `identities_pool 70 / proposed_rows 218 / sheet_rows 218` | Q2 标注准备件（e292）：70 位 × ≤4 条去重题面；量表为盲标（无 `dataset_answer`），标签列留空；**不产出标签** |
| 1.8 | `python scripts/q3_locator_candidates.py` | 五级计数与 1.2/1.3 相等；`proposals/q3-locator-candidates.json` 生成 | Q3 定位候选层（e290）：455 条非逐字规则给声明章/实际文件 SHA/行号/子标题/确认级别；只报位置，不改章名 |
| 1.10 | `python scripts/q2_core_judgment_worklist.py --n 200 --seed 20261104` | `selected=200 / pool_in_domain=4191 / skipped=0`；pytest `5 passed` | Q2 核心判断盲标工作表（e311）：200 位域内独立身份 × 旺衰/格局/用神；`proposals/q2-core-judgment-sheet.csv` 盲标（无系统值）、`…-key.csv` 仲裁者可见；prepared_not_labeled，**不产出准确率** |
| 1.11 | `python scripts/q2_core_judgment_score.py --check-only` | `rows=200 / identity_problems=0 / missing 200×3 / invalid 0`；pytest `9 passed` | Q2 判定管线（e312）：只校验完整性；正式判定加 `--out <report.json>`。口径预注册（每维 ≥95% + Wilson ≥90%），200 行需 ≥190 命中 |

## 2. 命盘正确性（分钟级）

| # | 命令 | 当前预期 | 说明 |
| --- | --- | --- | --- |
| 2.1 | `python scripts/verify_chart_acceptance.py` | `ALL PASS` | D0 官方锚点 13、D2 iztro full 2315 例、D3 性别/时辰/时区矩阵、D4 四柱 4319 例 |
| 2.2 | `python scripts/generate_solar_terms.py --check` | `PASS` | 节气表与独立算法一致；会点名 6 条历史边界冲突（R-P03-1，已登记） |

## 3. 服务与烟测

| # | 命令 | 当前预期 | 说明 |
| --- | --- | --- | --- |
| 3.1 | `python scripts/verify_runtime.py` | `verified` | 起 `api_server.py` 打 `/api/health` |
| 3.2 | `python scripts/verify_smoke.py` | `verified`，319 passed ≈33s | 四柱 + 前端资产聚焦烟测（**不等于全量**） |
| 3.3 | `python scripts/verify_ci.py` | `verified` | 校验 CI 配置结构（**不代表远程 CI 已过**） |

## 4. 测试套件

| # | 命令 | 当前预期 | 说明 |
| --- | --- | --- | --- |
| 4.1 | `pytest $(ls tests/test_stability_s*.py) tests/test_archive_multiprocess.py tests/test_benchmark_stability_score.py tests/test_q1_input_domain_guards.py tests/test_validator_subject_gap.py -q` | **87 passed / 0 xfailed ≈104s**（2026-11-03 复测） | S1–S10 义务断言 + 真实多进程 + Q1 输入域 + 校验器反例；T9 落地后原 strict xfail 已转正，故无 xfailed |
| 4.2 | `pytest tests/ -q -rs -m "not e2e" -p no:cacheprovider --timeout=180 --timeout-method=thread` | **3281 passed / 4 failed / 8 skipped / 7 deselected / 1 xfailed / 0 error（1030.61s ≈17.2min）**（run_aa，e327，2026-11-05；run_w/run_z/run_y 历史值保留在证据里；run_aa 期间外部审核方并发新增未跟踪测试，passed 数不可与历史 run 直接相减）；4 failed 恒为 4 个 P8 冻结链（T7） | 4 failed 固定为 `tests/test_phase8_marriage_capability.py` 的 P8 冻结链用例（T7），**不是新回归**；`xfailed` 为 `test_hybrid_dense_influence.py`（R-21） |
| 4.3 | `pytest tests/ -m e2e -q -p no:cacheprovider` | 7 passed ≈32s | 真实浏览器主流程（另注：Q8 的「8/8」来自 e174 打包 exe 的 8 个 checks，不是用例数） |

## 5. 交付身份（当前应 FAIL，原因明确）

| # | 命令 | 当前预期 | 说明 |
| --- | --- | --- | --- |
| 1.9 | `pytest tests/test_r17_read_compat.py -q` | **3 passed 0.87s** | R-17 增量 schema（表+视图）加在临时库后，现有档案读取逐字段不变、DDL 幂等、视图补 failed 正文、同载荷 1 快照 N attempt（e308）；不迁移生产库 |
| 5.1 | `python scripts/verify_release_manifest.py` | **exit 0，ALL PASS（0 warning）** | r125 候选已重建并重绑（e304，2026-11-03）；再改任何运行时源码会使此项回到 exit 1（R-16），需按 `p11-rebuild-runbook.md` 一次重建 |
| 5.2b | `python docs/acceptance/.../evidence/e305-raw/r305_packaged_e2e.py`（真实 Chromium 对 `dist/XuanJiZi/XuanJiZi.exe`） | **status PASS，8/8 checks**（e305，r125） | 打包载荷的浏览器级冒烟；零模型调用；需 playwright |
| 5.2 | 若 5.1 报出除新鲜度以外的 FAIL | 视为真缺陷 | e252 已加重复声明一致性校验（`installer.payload_exe_*`、`test_variant_*`） |

## 6. 已知不可在此环境完成的部分（不要当成失败）

| 项 | 原因 | 待谁 |
| --- | --- | --- |
| Q2「≥200 独立命盘」 | 现有语料并集只有 111 位独立命主（3-gram 去重后仍 111），剔除 41 位开发集剩 70 | T4（采购/自建/合作，需预算与合规） |
| Q3 语义支持人工判定 | 53 条抽检包已备（e269），verdict 留空 | 专业评审者 |
| Q4/R-P07-2 误拒/漏拒实测 | 39 条判定包已备（e270），verdict 留空 | 专业评审者 |
| M3 真人试用（2 专业 + 3 普通） | 需真实参与者，方案见 `m3-trial-plan.md` | 用户组织 |
| Anthropic 通道 | 无凭据 | 用户提供凭据或选择不做 |
| Git 台账提交 | `docs/acceptance` 从未被跟踪（`git ls-files` = 0） | T10 |

## 7. 复现本 runbook 后怎么写结论

- 逐条记录「命令 → exit code → 尾部 3 行」，存成一条新证据（artifacts 放日志），再据实更新 `quality-gates.md`。
- 只有 1.x、2.x、3.x、4.1–4.3 全绿且 5.1 的新鲜度 FAIL 被 T8 修掉，才谈得上「可交付」；其余人工项没做完，不能写「整体通过」。

## 8. 活文档状态一致性（e316）

```bash
python scripts/check_doc_state_claims.py
```

预期：`RESULT: PASS` 且 `state=` 里 entries/residues/links 与当前证据源一致。
FAIL 可能来自来源错误、块格式错误或数值漂移，必须先读具体错误；坏 SHA、缺来源、重复块/键不能用 `--write` 修成通过。全量基线只读 `fullsuite-baseline.json` 显式绑定的已登记收据与原始日志，固定核对 passed/failed/skipped/deselected/xfailed/errors 六类数字，不从摘要选“最新”。历史 e323 的命令/退出码仅为执行方声明，原日志数字与身份可复核；不得补称独立进程捕获。

仅对来源均通过、块唯一且格式合法的数值漂移使用 `python scripts/check_doc_state_claims.py --write`。写前严格编码并保存原像，块外字节不变；失败保留现场，不自动重试/回滚。写后在 `state-write-receipts/` 留收据；若 readiness 有活动 SHA 引用，写入后应返回非零待登记，按具名修订核对原像/新像并更新这些引用，再分别复跑状态门与台账门。不要把写入成功当成门禁通过，也不要为未知来源改签。


## 9. 用户文档↔代码契约（e318）

```bash
python scripts/check_user_docs_contract.py
```

预期：`RESULT: PASS` 且 `claims_checked=30`。
语义：每条 claim 要求「文档里出现锚点（纯文本包含）」且「代码里出现字面量（纯文本包含）」，任一缺失即 FAIL 并打印条目。
该门禁上线当轮查出两处真实文档缺陷并已修正：默认库路径（应为 `%LOCALAPPDATA%\XuanJiZi\bazi_data.db`）与「备份/恢复/导出桌面界面未接入」（与 `static/app.js:386-445` 已接线、R-P10-1=resolved 矛盾）。
配套测试：`pytest tests/test_user_docs_contract.py -q` → 预期 `8 passed`（含缺锚点/缺字面量/缺文件/单双反斜杠回归负例）。
它只证明文本一致，不证明用户照文档操作一定成功；页面内提示、安装器文案、PDF 封面不在覆盖范围内。

## 10. 用户文档流程实跑（e320）

```bash
python scripts/verify_quickstart_flow.py
```

预期：`RESULT: PASS evidence=<专用目录>/flow-result.json`。收据包含子进程、源码前后身份、实际请求 method/path/status 与已完成阶段；覆盖仅指文档反引号里的显式 METHOD/path，不是所有 UI 操作。
它起专用 `api_server.py` 子进程（loopback 随机端口），隔离 `BAZI_DB_PATH`、`LOCALAPPDATA`、`XDG_DATA_HOME` 与日志，设置临时专用服务鉴权，清空两家模型 Key。只对本轮合成资料执行创建/删除/恢复，无真实模型调用；保留专用目录与日志，不清理用户目录。
验收包括非空聊天/报告及超过分页上限的完整导出、两份备份各自的 SHA/SQLite/内容、删除原盘并创建哨兵后恢复基准、恢复前副本、命主删除仅解除关联的现行语义，以及单独删除命盘。配套反例：`pytest tests/test_verify_quickstart_flow.py tests/test_export_completeness.py -q`；无操作恢复、假创建/删除、坏列表/导出/备份与缺真实调用均应拒绝。
它不覆盖：聊天流（需模型）、PDF 渲染、pywebview 桌面窗口、干净 Windows 安装。

## 11. Q3/Q4 人工判定计分（e324）

评审者填完两张表后，用下面两条命令出结论（都只读，不写工作表）：

```bash
python scripts/q3_semantic_support_score.py --out .tmp/q3-score.json
python scripts/q4_validator_review_score.py --out .tmp/q4-score.json
```

预期（未填时）：
- Q3：`rows=53 answered=0 missing=53 invalid=0` / `verdict=not_scored_incomplete`
- Q4：`rows=39 groups={"blocked_nonempty": 12, "passed_nonempty": 21, "empty_body": 6}` / `verdict=not_scored_incomplete`

填完后 Q3 看 `claim_100_percent` 与 `support_share_strict`；Q4 看 `false_reject.rate` / `false_accept.rate` 及其 Wilson 区间。
Q4 的「误拒 ≤0.20 且漏拒 0」阈值是执行方工程判据，**不是 goal 原文**，需裁定人确认后才可当准入线。
