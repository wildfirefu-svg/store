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
| 1.1 | `python scripts/check_ledger_consistency.py` | `RESULT: PASS` | 校验：证据 id 唯一、artifact 存在且 sha256 匹配、residue 的 `resolved_by` 存在、矩阵阶段合法、文档内 `eNNN` 引用都存在；`entries` 必须是数组、条目必须是对象、id 必须形如 `e341`；条目数/最大编号不得低于 `evidence-index-watermark.json`（只允许上调，e341） |
| 1.2 | `python scripts/check_citation_integrity.py` | `PASS`，`rules=11310 chapter_ok=10855 chapter_mismatch=13 literal_missing=0`，并打印 `LEVELS literal=10855 chapter_confirmed=116 locator=13 multi=4 unresolved=322` | 逐字/书级 100%；五级定位口径见 e285；13 条章级错标待 T6（未授权改章名） |
| 1.3 | `python scripts/locator_report.py` | `TOTAL rules=11310 literal=10855 chapter_confirmed=116 locator=13 multi=4 unresolved=322` | 与 1.2 的 LEVELS 行必须逐项相等（两套独立实现互为交叉校验）；只报位置，不改数据 |
| 1.4 | `python scripts/q2_t7_prepare.py identity` | 5,196 例 / **111 位命主** / 开发集 41 / 剩余 **70** / 同身份重复题对 **17,190** | Q2 语料身份清单（只读）；跨文件重复对 17,380 与同身份 17,190 不可混用（e263 勘误、e282） |
| 1.5 | `python scripts/q2_t7_prepare.py v2` | 11 项 canonical 输入绑定（git HEAD、计算器、条件口径、KB、节气表、iztro 版本…），`frozen=false` | T7 v2 候选**准备**；不冻结、不替换、不重建 |
| 1.6 | `python scripts/q2_pool_pollution.py` | `70 → clean 69 / used_in_eval 0 / has_chart 1` | 候选池污染核查（只读）：0 位进过历史评测运行；1 位有本地命盘但无已发布档案 |
| 1.7 | `python scripts/q2_labeling_worklist.py` | `identities_pool 70 / proposed_rows 218 / sheet_rows 218` | Q2 标注准备件（e292）：70 位 × ≤4 条去重题面；量表为盲标（无 `dataset_answer`），标签列留空；**不产出标签** |
| 1.8 | `python scripts/q3_locator_candidates.py` | 五级计数与 1.2/1.3 相等；`proposals/q3-locator-candidates.json` 生成 | Q3 定位候选层（e290）：455 条非逐字规则给声明章/实际文件 SHA/行号/子标题/确认级别；只报位置，不改章名 |
| 1.10 | `python scripts/q2_core_judgment_worklist.py --n 200 --seed 20261104` | `requested=200 / sampled=200 / computed_ok=200 / computed_failed=0 / charts_unique_computed=200 / pool_in_domain=4191 / pool_charts_unique=2609 / underfilled=false`；pytest `9 passed` | Q2 核心判断盲标工作表（e311 首版 / e338 按独立命盘 / **e339 按规范化计算条件**）：200 个域内独立**命盘** × 旺衰/格局/用神；地点经 `PLACE_ALIASES` 归一到引擎地名，`country_fallback`/unknown 显式拒绝；`charts_unique_computed` 只计成功排盘；旧包保全于 `proposals/preserved/q2-packet-e338/`；准入清单 `q2-holdout-admission-checklist.md`；`proposals/q2-core-judgment-sheet.csv` 盲标（无系统值）、`…-key.csv` 仲裁者可见；prepared_not_labeled，**不产出准确率** | 审计拒绝门 e340：`scripts/q2_packet_audit.py --out …/evidence/e340-packet-audit.json` → `clean`/exit 0（17 份具名义务文件 / 5,196 例 / 两种口径零重叠）；反例（空 manifest、坏出生字段、错误冻结 SHA、重复 key + 非法 grade、JSON 数组行、缺一份义务集）必须得到 `unverified`/exit 2 或 `problems`/exit 1，不得报 clean；本次裁定要求的 `--obligations` 缺省指向 `proposals/q2-dataset-obligations.json`。
| 1.11 | `python scripts/q2_core_judgment_score.py --check-only` | `rows=200 / identity_problems=0 / missing 200×3 / invalid 0`；`python scripts/q2_packet_audit.py` → `status=clean / overlap 0`（17 个 datasets 文件逐份 sha256） | Q2 判定管线（e312）：只校验完整性；正式判定加 `--out <report.json>`。口径预注册（每维 ≥95% + Wilson ≥90%），200 行需 ≥190 命中。包审计（e339）：缺来源/坏行 → `unverified` + exit 2，null 不转 0 |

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
| 4.2 | `pytest tests/ -q -rs -m "not e2e" -p no:cacheprovider --timeout=180 --timeout-method=thread` | **3281 passed / 4 failed / 8 skipped / 7 deselected / 1 xfailed / 0 error（1030.61s ≈17.2min）**（run_aa，e327，2026-11-05；run_w/run_z/run_y 历史值保留在证据里；run_aa 期间外部审核方并发新增未跟踪测试，passed 数不可与历史 run 直接相减）；**pinned baseline 仍是 e323**（`fullsuite-baseline.json`，由定向裁定选定），run_aa 只作为最新自测，未擅自改钉；**e328 复核：run_aa 启动于 09:29，其后 09:51:35 有 4 个代码/测试文件变化（`scripts/check_doc_state_claims.py`、`scripts/verify_quickstart_flow.py`、`tests/test_doc_state_claims.py`、`tests/test_verify_quickstart_flow.py`），故 run_aa 只是历史运行记录，**既不证明输入冻结，也不代表当前源码的全量结果**，且按用户 2026-11-05 冻结裁定不得自动重跑；4 failed 恒为 4 个 P8 冻结链（T7） | 4 failed 固定为 `tests/test_phase8_marriage_capability.py` 的 P8 冻结链用例（T7），**不是新回归**；`xfailed` 为 `test_hybrid_dense_influence.py`（R-21） |
| 4.3 | `pytest tests/ -m e2e -q -p no:cacheprovider` | 7 passed ≈32s | 真实浏览器主流程（另注：Q8 的「8/8」来自 e174 打包 exe 的 8 个 checks，不是用例数） |
| 4.4 | `ruff check --no-cache <git ls-files '*.py'>` 与 `mypy` | **ruff exit 0（324 个被跟踪 .py，`All checks passed!`）**、**mypy exit 0（`Success: no issues found in 8 source files`）**（e329，2026-11-05 现场） | CI 的两条机械门。**注意**：工作树直接 `ruff check .` 会报 50 条（e329 实测），全部来自未跟踪的 `docs/acceptance/**/pytest-system/**` 故意坏样本、被跟踪代码 0 条 → 本地全树扫描不等于 CI 门；若将来提交验收证据目录，须在 `ruff.toml` 显式排除这些样本（T10 范围） |

## 5. 交付身份（当前应 PASS：r126 / e330）

| # | 命令 | 当前预期 | 说明 |
| --- | --- | --- | --- |
| 1.9 | `pytest tests/test_r17_read_compat.py -q` | **3 passed 0.87s** | R-17 增量 schema（表+视图）加在临时库后，现有档案读取逐字段不变、DDL 幂等、视图补 failed 正文、同载荷 1 快照 N attempt（e308）；不迁移生产库 |
| 5.1 | `python scripts/verify_release_manifest.py` | **exit 0，ALL PASS（0 warning）** | r126 候选按 T8 既有具名范围一次重建并重绑（e330，2026-11-05；载荷 `491734fa…`、default `47b9dd0f…`、noreg `e8097716…`）；**再改任何运行时源码会使此项回到 exit 1（R-16），需重新一次候选构建**，不得复用旧 r125 身份覆盖新产物 |
| 5.2b | `python docs/acceptance/.../evidence/e305-raw/r305_packaged_e2e.py`（真实 Chromium 对 `dist/XuanJiZi/XuanJiZi.exe`） | **status PASS，8/8 checks**（e305，r125 载荷） | 打包载荷的浏览器级冒烟；零模型调用；需 playwright。**r126 已复跑 8/8（e331，2026-11-05）**：脚本由本行脚本复制、只改输出文件名，exe SHA 与 r126 载荷逐字相同；e331 的原始脚本与日志在 `evidence/e331-raw/` |
| 5.2 | 若 5.1 报出除新鲜度以外的 FAIL | 视为真缺陷 |
| 5.3 | `python -m PyInstaller app.spec --noconfirm --distpath dist --workpath build` → `python installer/build_installer.py --version 0.1.0 --build-id <id> --variant both` → `python scripts/verify_release_manifest.py` | 三次均 exit 0；`build_installer` 输出两变体 `freshness_ok: true`（e330 实测：载荷 62,011,457 B、default 89,642,996 B、noreg 89,642,987 B） | T8 的一次候选构建顺序。`build_installer.py` 内置两道闸：载荷过期 exit 3、无 `--allow-rebuild` exit 4（e277）；新 build-id 必须与旧件不同，旧身份先复制到 `dist/preserved/` 保全 |
| 5.4 | `python installer/frozen_battery.py`；`python installer/install_driver.py --setup <noreg setup> --expect-regkey no` | 电池 **11/11 PASS**（e330，r126）；默认目录安装 **exit 1 / install_exit 4 / `错误 5: 拒绝访问` 后自动回滚**（R-P11-6）；加 `/DIR=<可写目录>` 则安装 exit 0、安装后 exe SHA 与载荷逐字相同、卸载 exit 0 且目录清空；**按 e336 勘误：日志只证 659 条文件安装记录（「660 文件」是执行方声明），且 2 个开始菜单快捷方式项因「错误 5」失败并被静默放行 → 应表述为「载荷文件安装成功、快捷方式未创建」** | 装/卸驱动参数为 `--setup/--install-dir/--log-dir/--expect-regkey/--keep/--dry-run/--timeout`（仍**没有 `--variant`**）。`--install-dir` 直接生成 `/DIR=`；每次调用（含 dry-run、keep、失败）都在 `--log-dir` 下写 `install-driver-<stamp>.json` 回执，记录目标目录来源、`install_exit_source`、安装后实测 exe sha、安装目录文件数、Inno `/LOG` 路径（路径含空格时跳过并说明），控制台输出与回执同源（e346）；写不出回执即非 0。**`--install-dir` 下的安装后校验必须针对该目录**：`install_facts(manifest, install_dir)` 在 e347 前读模块级 `INSTALL_DIR`，会把显式目录的成功安装误判成「安装目录缺可执行文件」并 exit 1。默认目录失败只在本会话复现；**e332** 已用 High IL 启动 + 三个工作区外路径（Programs / LocalAppData / Windows\Temp 全 exit 4，工作区 exit 0）+ 旧 r125 同路径同样失败，把根因收窄为**本会话对受限子进程的工作区外写入限制**，排除「安装器缺陷」「路径 ACL」「r126 回归」三种解释；**仍不得据此判定正常用户会话失败**，需 R-P11-1 环境复核。e252 已加重复声明一致性校验（`installer.payload_exe_*`、`test_variant_*`）；逐次调用对照与缺证清单见 `r126-install-execution-errata-20261105.md`（e336） |
| 5.5 | `python .tmp_e335_upgrade.py`（脚本副本：`evidence/e335-raw/r335_upgrade_scenario.py`） | **16/16 PASS**（e335）：装 r125 → 建命盘+命主 → 同目录覆盖装 r126 → exe 变 r126 载荷、旧命盘 9030 B 可读、`/api/admin/audit` 200 → 卸载 exit 0 且目录清空 → 用户库 282,624 B 逐字节保留 | 覆盖升级/回滚链路的**当前载荷**实测（零模型调用）。关键坑：`Popen.terminate()` 只杀 PyInstaller 启动器，其子进程仍锁住安装目录的 `XuanJiZi.exe`，覆盖安装会 `DeleteFile 失败；错误代码 5` → exit 5；必须按安装目录**精确路径** Kill 残留进程后再装/删 |

## 6. 已知不可在此环境完成的部分（不要当成失败）

| 项 | 原因 | 待谁 |
| --- | --- | --- |
| Q2「≥200 独立命盘」 | 现有语料并集只有 111 位独立命主（3-gram 去重后仍 111），剔除 41 位开发集剩 70 | T4（采购/自建/合作，需预算与合规） |
| Q3 语义支持人工判定 | 53 条抽检包已备（e269），verdict 留空 | 专业评审者 |
| Q4/R-P07-2 误拒/漏拒实测 | 39 条判定包已备（e270），verdict 留空 | 专业评审者 |
| M3 真人试用（2 专业 + 3 普通） | 需真实参与者，方案见 `m3-trial-plan.md` | 用户组织 |
| Anthropic 通道 | 无凭据 | 用户提供凭据或选择不做 |
| Git 台账提交 | `docs/acceptance` 从未被跟踪（`git ls-files` = 0） | T10 |
| 默认目录静默安装 | 本会话 `%LOCALAPPDATA%\Programs\XuanJiZi` 写入被拒（错误 5），双变体均回滚（R-P11-6） | 干净 Windows / 正常用户会话 |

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

预期：`RESULT: PASS` 且 `claims_checked=39`（e384 起新增「会话修复状态 / MCP 默认监听 / README 登录限流 / 装卸驱动开关」四条；e404 起再加「README 会话有效期变量」一条）。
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

**e333（2026-11-05）当前源码复跑**：13 阶段全 PASS（205 档案/501 消息完整导出、两备份 SHA/SQLite/内容、删除原盘+哨兵后恢复、命主删除仅解除关联、单独删命盘、真实 restore_done 审计），source_before == source_after（运行期间源码未变）、model_calls=0；服务子进程退出码 1 属关机后正常退出，不计失败。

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

## 12. quality-gates 数字绑定（e361）

```powershell
python scripts/check_quality_gates_numbers.py
```

`RESULT: PASS` 表示 Q7 引用的 pinned 证据 id / 计数、Q8 引用的载荷与双安装器 SHA 前缀、载荷字节数、build id 均与
`release-manifest.json`、`fullsuite-baseline.json` 及其 receipt 一致，且两条已撤回结论未回到 Q7 行。
该门目前**未接入 CI**，属本仓可手动运行的一致性门；它不证明产物本身正确，只证明文档引用的数字没过期。

## 13. 会话鉴权现场复验（e378–e382，源码级；r126 载荷尚未包含）

`BAZI_API_KEY` 是 **REST 专用**：它不保护 MCP（见 `docs/user/known-limitations.md` §4.2），MCP 默认还监听 `0.0.0.0`（e377）。
设置后浏览器/桌面端必须走同源登录换 HttpOnly 会话，裸 `Authorization: Bearer` 仍可用于脚本客户端。

复验顺序（全部只读，零模型调用；探针脚本在 `evidence/e378-raw/`–`e382-raw/`）：

```powershell
# 1) 鉴权关闭：桌面/网页照常，无登录框
python .tmp/.tmp_e378_off.py

# 2) 鉴权开启：401 → 登录 200（HttpOnly+SameSite=Lax，响应里不含 key）→ 会话读 200
#    跨源写 403、同源写 200、Bearer 200、登出后 401
python .tmp/.tmp_e378_probe.py

# 3) 流式/下载/导出入口不漏认证：六个端点无凭据必 401，会话与 Bearer 可进
python .tmp/.tmp_e379_endpoints.py

# 4) 登录暴力猜解预算：前 10 次 401，第 11 次 429，窗口内正确 key 也 429
python .tmp/.tmp_e380_probe.py

# 5) 重启不续：A 进程的 cookie 在 B 进程必须 401，B 内重新登录 200
python .tmp/.tmp_e381_restart.py
```

单测：`python -m pytest tests/test_auth_session_flow.py -q` → 当前 **25 passed**（含过期会话、跨源写拒绝、静态资产不含 key、登录限流）。

边界：r126 已发布载荷**不含**会话鉴权与登录限流（源码已就位，发布更新需另行具名授权）；
未在真实 pywebview 窗口跑（无 GUI 会话），桌面流程只在 HTTP/Origin 层与 Playwright Chromium（e378）上验证。

## 14. S 映射引用门（e385）

```
python scripts/check_stability_map.py
```

- `RESULT: PASS` 表示：每个判定为 C 的明细行都给出了**真实存在**的 `tests/<file>.py:行号` 或 `::节点`（节点须在 `pytest --collect-only` 里）、各 S 的 `C+P+G` 与其子句数一致、P/G 行都写了缺口。
- 常用参数：`--no-collect` 只做静态检查（不启动 pytest 收集）；`--map <path>` 指定别的映射文件。
- 它**不**判断 C 的语义是否成立，也不替代实跑；只是防止「映射写着覆盖、测试早已改名或删除」这类漂移。

## 15. 现行文档路径引用门（e386）

```
python scripts/check_doc_citations.py
```

- 扫描对象：`quality-gates.md`、`acceptance-verification-runbook.md`、`goal-11-deliverable-matrix.md`、`final-acceptance-readiness.md`（可用 `--paths` 换成别的文件）。
- 规则：文档里点名的 `tests/…py`、`scripts/…py`、`installer/…py`、`static/…js`、`docs/…md`、`benchmark/…`、`knowledge-base/…`、`data/…` 必须真实存在；含 `...`/`…`/`*`/`<` 的缩写与通配跳过；裸文件名（如 `app.js`）不核验。
- 现场：4 份文档 **81 个路径引用全部存在**，`RESULT: PASS`。
- 它只管「路径是否还在」，不判断引用是否恰当；语义正确性仍靠人工复核。

编号唯一性也在这道门里：带 `## N.` 的文档要求编号唯一、连续（起点可不为 0，
`## 0.1` 这类小数点小节不算重号）。2026-11-16 修 runbook 时发现 `19./20.` 被写成三级标题、
`21.` 出现两次，就是这条检查抓出来的。

## 16. 工作树身份快照（e387）

```powershell
# 生成（约 11 秒：5,822 个文件、1.10 GB）
python scripts/snapshot_identity.py --out docs/acceptance/software-delivery/r13-2026-10-22/evidence/e387-raw/worktree-identity.json
# 比对（任何增/删/改都 exit 1，并列出前 20 条）
python scripts/snapshot_identity.py --check docs/acceptance/software-delivery/r13-2026-10-22/evidence/e387-raw/worktree-identity.json
```

覆盖：`git --no-optional-locks ls-files` 的全部被跟踪文件（5,118）+ 未跟踪但属源码类的文件（704：`scripts/ tests/ static/ templates/ installer/ knowledge-base/ benchmark/` 与根目录 `.py`）。
不覆盖：`docs/` 证据与运行产物（9,942）、`pytest-of-Administrator/`、`.tmp-inst/` 等——按顶层目录计数记在 `meta.untracked_excluded`。
快照含 HEAD/分支/dirty 条数、Python 版本、11 个关键依赖版本、知识库主文件字节身份、以及**只记名字不记值**的模型/服务环境变量。

## 17. 完成矩阵门（e388）

```powershell
python scripts/check_task_matrix.py     # 期望：RESULT: PASS
```

核验三件事：①`task-matrix.json` 恰有 P00–P12 13 行（无缺、无重、无未知 id）；②`status` ∈ implemented / prepared / in_progress / pending / blocked，且非 implemented 行必须有 notes；③`evidence` 每项可解析——`eNNN`（可带字母后缀）须在 `evidence-index.json`，路径引用（先剥 `#锚点` 与 ` §…`）须在仓库根/验收目录/`evidence/` 或模块目录存在，裸文件名须在根目录、`scripts/`、`installer/`、`static/`、`static/js/`、`knowledge-base/` 之一存在。
implemented 行还必须有至少一个 `eNNN` 引用——否则「完成」可能只挂在一份无名文件上。

## 18. 残留登记表门（e389）

```powershell
python scripts/check_residues.py     # 期望：RESULT: PASS（可能带 WARN）
```

失败项：id 重复、status 不在 {open, resolved}、resolved 缺 resolved_by、open 带 resolved_by、`evidence`/`resolved_by`/`progress[].evidence` 里出现台账不存在的 `eNNN`、progress 不是数组。
警告项（不失败）：resolved 但既无 `evidence` 也无 `evidence_note` —— 关闭了却指不到证据，无法事后补造。

## 19. Q2–Q5 数字绑定（e390）

`python scripts/check_quality_gates_numbers.py` 现在同时绑定 Q2–Q5：

| 行 | 数字 | 机读来源 |
| --- | --- | --- |
| Q2 | 4,326 / 4,215 | `evidence/e310-q2-identity-supply.json` |
| Q3 | 10,855 / 322 / 11,310 | `evidence-index.json` 的 `e354.result.levels` |
| Q4 | 56 / 0.7273 | `e355.result.reproduced_values` |
| Q5 | 67 个子句 | `stability-obligation-assertion-map.md` 明细行数 |

行不存在时跳过（供最小 fixture 使用）；数字漂移会逐项报出「哪一行、哪个数字、与什么来源不符」。

## 20. 交付包清单（e391）

`docs/acceptance/software-delivery/r13-2026-10-22/delivery-package-checklist.md` 把 goal §11 的 11 项提交物与 5 条完成判据逐条对到当前产物，标「已有 / 部分 / 缺失」。

该文件已纳入 `scripts/check_doc_citations.py`：文档里点名的每个 `tests/ scripts/ installer/ static/ docs/ benchmark/ knowledge-base/ data/` 路径都必须真实存在（现场：5 份文档 / 93 个引用 / 0 缺失）。清单里的状态判断仍由人写，门只保证「指到的路径不假」。

## 21. 秘密泄漏扫描（e396）

```
python scripts/check_secret_leaks.py --payload
```

预期：`RESULT: PASS (扫描 N 个文件，0 处泄漏；M 处占位/标识符已按白名单排除)`。

- 范围：`git --no-optional-locks ls-files` 的受跟踪文件 + `.tmp/*.log` + `evidence/**/*.{log,json}`；**不做全仓 rglob**（会扫进 `.venv`，实测 >120 s）。
- 模式：`BAZI_API_KEY=…`、`Authorization: Bearer …`、`bazi_session=…`、`sk-ant-…`、`sk-…`。
- 白名单只含占位符与代码标识符（`your-auth-key-here`、`YOUR_API_KEY`、`sk-ant-your-key-here`、`_load_auth_key` 等），`.env.example` 整份跳过。
- 发现疑似的真实 key 时退出码 1 并逐条打印 `文件:行号`。

历史面（e397）：

```
python scripts/check_secret_history.py --unreachable
```

预期：`RESULT: PASS (历史 N 个 blob 中扫描 M 个文本 blob，0 处泄漏)`。

- 走 `git rev-list --objects --all` + `git cat-file --batch`，**每个唯一 blob 只读一次**；>2 MiB 的 blob 与含 NUL 的二进制跳过。
- 计数口径：`对象`＝`rev-list --objects --all` 列出的条目（2026-11-09 实测 13,229，**含 refs/stash**）；`blob`＝其中类型为 blob 的 7,243；`超限跳过`＝>2 MiB 的 36；`候选`＝送批文件的 **7,207**；`文本扫描`＝实际做模式匹配的 7,057（余下为含 NUL 的二进制）。
- 命中报告**不输出凭据原文**，只给 文件/blob/模式名/值长度/首字符；批读取缺对象或解析数不符一律 FAIL，不会静默 PASS。
- 能抓到「提交过、后来删掉」的 key——工作树扫描看不到这类。
- 只读（`--no-optional-locks`），不改仓库。

TLS 下 cookie 属性（e398）：用自签证书起 `uvicorn.run(..., ssl_certfile=…, ssl_keyfile=…)`，登录后检查 `Set-Cookie`：
HTTPS 必须带 `Secure`，同代码 HTTP 必须不带；`X-Forwarded-Proto: https` 视同 HTTPS。复跑脚本 `evidence/e398-raw/e398_tls_probe.py`（需要 `cryptography` 生成自签证书）。

## 22. 环境变量文档门（e405）

```bash
python scripts/check_env_docs.py
```

只认六个对外模块（`config.py` / `api_server.py` / `mcp_server.py` / `desktop_app.py` /
`claude_api.py` / `case_reranker.py`）里 `os.environ.get("X"…)` / `getenv("X")` 出现的变量，
要求每个 X 在 `README.md`、`.env.example`、`docs/user/*.md` 至少一处以独立词元出现。

判据：`RESULT: PASS` 表示「模块用到的 38 个变量都有文档说明」，不代表说明文字本身准确；
脚本/测试内部变量（`BAZIQA_*`、`PHASE6_UPDATE_GOLDEN` 等）不在检查面内。

## 23. 载荷会话鉴权修复核验（e406，C8 判据）

```bash
.venv/Scripts/python.exe -X utf8 scripts/verify_payload_auth_fix.py
```

服务端模块被编进 PyInstaller 归档，明文 grep 不到，所以脚本用 `CArchiveReader` 打开载荷 exe、
取 PYZ 里 `api_server` 的代码对象，检查四类事实：前端 `_internal/static/js/auth.js` 是否存在、
三个 `/api/auth/*` 路由常量、`_same_origin` 符号、`BAZI_SESSION_TTL` 常量。

判读：
- `RESULT: PASS` = 载荷确实含会话鉴权修复（前端浮层 + 三路由 + 同源校验 + 可配时长）。
- `RESULT: FAIL (n)` = 逐项列出缺失。必须同时确认「扫描器自检」没有报错——脚本先验证能读到
  `/api/charts` 这类既有常量；读不到就说明解析失效，那次 FAIL 不可采信。
- 只能证明「代码里有这些路由/符号」，不能证明运行时行为正确；行为面仍由 runbook §13 的现场复验负责。

## 24. 发布候选载荷一键核验链（e407）

```bash
.venv/Scripts/python.exe -X utf8 scripts/verify_release_candidate.py \
  --json-out docs/acceptance/software-delivery/r13-2026-10-22/evidence/eNNN-raw/release-candidate-<build>.json
```

按顺序跑三步既有只读检查，再补一份载荷身份清单：

1. `verify_release_manifest.py` —— 载荷是否早于运行时源码（R-16）；
2. `verify_payload_auth_fix.py` —— 载荷是否含会话鉴权修复（C8）；
3. `check_secret_leaks.py --payload-only` —— 载荷内是否泄漏凭据；
4. 载荷身份：文件数、总字节、顶层 exe 的 bytes/sha256。

判读：`RESULT: PASS` 才算载荷合格；`FAIL` 会打印失败步骤名。**重建后必须用它复核**，
并用 `--json-out` 把报告写进当轮证据目录；报告里的 exe sha256 应与交付身份登记一致。

## 25. 环境门输入完整性 + 双层证据合同 v2（e408，未切换）

### 24.1 环境文档门：六个模块是必需输入

```bash
.venv/Scripts/python.exe -X utf8 scripts/check_env_docs.py
```

输出首行同时给 `modules_expected=6 modules_read=N`。缺失、不可读、空文件、语法无法解析
任一发生即 `RESULT: FAIL` 并逐条列出模块名——**不能把「没扫到」当成「没有变量」**。
`--root` 指向其他目录时同样要求六模块齐全，空目录不再能骗出 PASS。

### 24.2 双层证据合同 v2（候选，尚未切换默认门禁）

```bash
# 只读：把现有台账逐条判成 CURRENT_BYTES / DRIFTED / UNRECOVERED
.venv/Scripts/python.exe -X utf8 scripts/evidence_snapshot.py \
  --repo-root . --acc-root docs/acceptance/software-delivery/r13-2026-10-22 \
  --dry-run-migration --out <本轮证据目录>/migration-candidates.json
```

- 历史层：`evidence/snapshots/<sha[:2]>/<sha>` 内容寻址，校验只读快照字节，源文件后来变没变都不影响；
- 当前层：`current-artifacts.json` 每个逻辑路径一份基线，缺项/未授权变化/清单损坏一律 FAIL；
- 适用性：清单收据记录 `checker_sha256`，检查器变了旧 PASS 不再自动适用。

**本轮只跑只读候选与离线测试，没有迁移任何历史条目、没有切换门禁。**

## 26. 证据快照迁移计划（e410，只读）

```bash
.venv/Scripts/python.exe -X utf8 scripts/evidence_migration_plan.py \
  --acc-root docs/acceptance/software-delivery/r13-2026-10-22 \
  --json-out docs/acceptance/software-delivery/r13-2026-10-22/evidence/<eNNN>-raw/migration-plan.json
```

迁移到「不可变快照 + 当前清单」前，逐 artifact 分三档：

- `PRISTINE` —— 现状字节与登记哈希一致，可当登记时点字节直接快照；
- `REVISED` —— 条目带 `sha256_revisions`，或路径属于滚动文档/门禁脚本（`decisions.md`、
  `adjudication-index.md`、`status.md`、`quality-gates.md`、runbook、readiness、`scripts/`、`tests/`）：
  登记时点字节已不可得，只能按「迁移时采集」归档并显式标注；
- `MISSING` —— 文件不存在，标 `UNRECOVERED`，退出码 1，不得编造。

只读：不建快照库、不写当前清单、不改台账。2026-11-16 现场：404 条 / 1,315 artifact →
`PRISTINE 944 / REVISED 371 / MISSING 0`。

## 27. 旧台账门与新快照合同的并行对账（e411，只读）

```bash
.venv/Scripts/python.exe -X utf8 scripts/evidence_reconcile.py \
  --acc-root docs/acceptance/software-delivery/r13-2026-10-22 \
  --json-out docs/acceptance/software-delivery/r13-2026-10-22/evidence/<eNNN>-raw/reconcile.json
```

对每个 artifact 同时算两侧结论，再按组合计数：

| 旧侧（`check_ledger_consistency`） | 新侧（快照合同） | 含义 |
| --- | --- | --- |
| `LEGACY_OK` | `PRISTINE` | 两侧一致，可直接快照 |
| `LEGACY_OK` | `REVISED` | 字节对得上，但登记时点不可得 → 迁移时采集 |
| `LEGACY_REVISED` | `REVISED` | 旧门靠具名修订通过，新侧同样只能采集 |
| `LEGACY_BROKEN` | `REVISED` / `MISSING` | 旧门此时本就 FAIL，迁移前必须处理 |

判读：`LEGACY_BROKEN` 与 `snapshot_missing` 必须都为 0，退出码才为 0；报告里
`divergences.legacy_ok_but_revised` 列出「旧门认为没问题、但迁移只能标采集时点」的条目。
旧门的汇总判定也会写进报告的 `legacy_gate` 字段（`--skip-legacy-run` 可跳过那一次子进程）。

## 28. 门禁自身的有界回归（e413，清单与用例数由 e421 对表、e423 续加）

```powershell
.venv\Scripts\python.exe -X utf8 -m pytest `
  tests/test_ledger_consistency.py tests/test_doc_state_claims.py `
  tests/test_user_docs_contract.py tests/test_quality_gates_numbers.py `
  tests/test_doc_citations.py tests/test_stability_map_check.py `
  tests/test_task_matrix_check.py tests/test_residue_registry_check.py `
  tests/test_env_docs_check.py tests/test_doc_identity_check.py `
  tests/test_revision_chains.py tests/test_rebuild_readiness.py `
  tests/test_secret_leaks.py tests/test_secret_history.py `
  tests/test_snapshot_identity.py tests/test_evidence_snapshot.py `
  tests/test_evidence_migration_plan.py tests/test_evidence_reconcile.py `
  tests/test_verify_payload_auth_fix.py tests/test_verify_release_candidate.py `
  tests/test_auth_session_flow.py tests/test_round_ledger_coverage.py `
  tests/test_goal11_matrix.py tests/test_mcp_host_binding.py `
  tests/test_build_preflight.py `
  tests/test_packaging_inputs.py tests/test_build_installer_single_shot.py `
  tests/test_runbook_regression_list.py `
  tests/test_gate_battery.py `
  tests/test_payload_modules.py tests/test_verify_candidate_runtime.py `
  tests/test_delivery_checklist.py tests/test_qs_evidence_index.py `
  tests/test_f_completion_matrix.py tests/test_identity_manifest.py tests/test_f4_condition_factors.py tests/test_f11_feedback_archive_scope.py `
  tests/test_f5_archive_followup.py tests/test_verify_upgrade_r126_r128.py `
  tests/test_check_goal11_requirements.py tests/test_installer_identity.py `
  tests/test_verify_quickstart_flow.py tests/test_quickstart_contract_floor.py `
  tests/test_stability_s4_multiprocess.py tests/test_entry_tools_parity.py `
  -q --timeout=300
```

预期 `655 passed`（＝`--collect-only` 收集数；本机 2026-12-08 实测 **655 collected**——e699 的 5 个 Phase 2 用例与第 333 批新增的 `test_main_reports_missing_venv_without_crash` 使 e637 的 640 过期；早先那条需要建符号链接的用例已不在本机跳过）。这个数字不是手写常量：`scripts/check_runbook_regression_list.py --check-count` 现场跑 `--collect-only` 核对，测试增加时两者会一起报错；清单本身与该检查的 `CANONICAL` 集合对表（多列、少列、列了不存在的文件都 FAIL）。

这是门禁与鉴权相关的有界回归，**不是**全量套件证明；全量基线仍是冻结的 `e323`。

## 28.9 依赖锁一致性门（e635，只读）

交付包第 2 项要「依赖身份清单」。仓库根有 `requirements-lock.txt`（154 条 pin），但它此前没被任何地方引用——
锁文件存在却不约束任何东西，构建时环境漂移无从发现。

```
.venv\Scripts\python.exe scripts/check_dependency_lock.py
.venv\Scripts\python.exe scripts/check_dependency_lock.py --lock <path> --json-out <path>
```

- 判据三条：锁文件存在且 ≥50 条 pin（防空文件假绿）；锁里每条 pin 在当前环境以同版本安装；环境里不许有锁外的包。
- 实测：`RESULT: PASS (锁 154 条 pin 与当前环境逐条一致：missing=0 / extra=0 / drift=0)`。
- 负向自检：把一份锁副本的 `fastapi==0.136.3` 改成 `0.1.0` → 打红（版本漂移）；删掉 fastapi 那行 → 打红（环境有但锁无）。
- 边界：只证明「当前解释器」与锁一致；不证明锁里的包在别的机器可安装，也不证明构建产物与锁同源（那要看 F 项重建时记录的构建环境）。

## 29. 文档产物身份门（e414）

```powershell
.venv\Scripts\python.exe -X utf8 scripts/check_doc_identity.py
```

扫描现行文档里形如 `| <产物> | <字节> | \`<sha256>\` |` 的表格行，把产物路径解析成磁盘文件，
重新计算字节数与 SHA-256 与文档所写比对；带省略号（`9d0300e2…`）的历史节选跳过。

预期 `RESULT: PASS (5 行产物身份与磁盘字节一致)`。**一行都没核到也会判 FAIL**——避免文档格式变化导致假 PASS。
覆盖 `README.md`、`docs/user/p11-packaging-checklist.md`、`final-acceptance-readiness.md`、`delivery-package-checklist.md`。

## 30. R-27 重建作业书（e415，计划未执行）

作业书本身在 [`r27-rebuild-playbook.md`](r27-rebuild-playbook.md)，本节只说怎么用它。

- 它**不是**执行记录：重建需要 `2026-11-17-pending-decisions-memo.md` §2 的具名授权，授权前任何步骤都不得运行。
- 判据链条：构建 → `verify_payload_auth_fix.py`（必须 6/6）→ `verify_release_candidate.py`（三步全绿）→ 十道文档门。
- 文档同步清单（六处现行文案 + 三处历史记录**不得改**）与契约门锚点的连带影响写在第 6、7 节。
- 本文件已纳入 `check_doc_citations.py` 的现行文档清单（第 7 份），其中引用的路径都会被核验存在性。

## 31. 文档产物身份门（e414/e416）

```powershell
.venv\Scripts\python.exe -X utf8 scripts/check_doc_identity.py
```

现行义务来自 `docs/acceptance/software-delivery/r13-2026-10-22/release-manifest.json` 的
`bundle.exe` / `installer.path` / `installer.test_variant`。带「现行/当前/发布」标签的小节必须覆盖这三项，
写完整字节与 SHA-256；历史小节可用节选（`…`），单独计为 `skipped`，不参与当前覆盖。

预期 `RESULT: PASS (5 行产物身份与磁盘字节一致;1 个现行小节覆盖 3 项必备产物;历史节选 skipped=1)`。

拒绝规则（对应 e414 裁定 §2 三条反例）：大小非数字、哈希非 64 位十六进制且非节选、现行小节写节选、
声明路径不存在、裸文件名零匹配或多匹配、现行表缺任一必备产物——全部 FAIL。

## 32. 修订链连续性检查（e417，当前 FAIL，报据）

台账里 410 条记录用多种写法描述同一件事（`sha256_previous/sha256_current`、`previous/current`、
`sha256` + `path`、`sha256_previous` 为嵌套字典、路径用反斜杠或 `../../` 逃逸）。迁移到
「快照 + 当前清单」之前必须先知道：同一条链的每次跳转是否首尾相接。

```
.venv\Scripts\python.exe scripts/check_revision_chains.py            # 有断链即 exit 1
.venv\Scripts\python.exe scripts/check_revision_chains.py --report-only  # 只出报告
.venv\Scripts\python.exe scripts/check_revision_chains.py --json-out <path>
```

判据：按规范化路径分组，每条记录是一条有向边 `prev → cur`；链头（`cur` 从未作为任何边的 `prev`）
应为 1。多于 1 即有未记录的中间态。报告同时给出链头哈希、悬空 `prev`、重复边数与 schema 计数。

现场（2026-11-17）：**10 条链 / 41 条边 / 2 条不连续**。
`README.md`（11 边 / 8 状态 / 链头 2：`53ee763a`、`f8ece235`、重复边 5）与
`docs/user/known-limitations.md`（12 边 / 14 状态 / 链头 2：`53ee763a`、`f50761bd`）。
另有 6 条记录缺 `prev` 或 `cur`、1 条无 `path`（e73）。

**历史态可恢复性（同轮探针）。** 对这两条链的 22 个记录状态逐一找字节来源：README 只有 1 个提交
（2026-07-02，`d9791bf5`），known-limitations 有 0 个提交；`docs/` 与验收目录内 9,521 个文件里只有
`codex-fix-20261105-state/unowned-known-limitations-observed.md` 命中一个历史态（`12f25fd6`）。
结论：**20 / 22 个历史态在 git、在磁盘、在证据目录里都不存在**，断链无法靠现有字节补齐。

**这不是判断，是边界。** 本门只说明「链断了、断处字节找不回」，不判断是否阻塞迁移，也不改历史记录；
revising 台账使其“看起来连续”属于伪造，禁止。

## 33. R-27 重建准备度检查（e418 首版 / e419 收紧，只读）

```
.venv\Scripts\python.exe scripts/check_rebuild_readiness.py --json-out <path>
```

**e418 裁定点出的五个放行缺口，e419 已逐条堵上**（每条都有正反例测试）：

1. **真实入口是必需输入**：`desktop_app.py` 缺失即 FAIL；`app.spec` 用 AST 解析 `Analysis(...)` 实参，
   注释里出现 `desktop_app.py` 不算；`desktop_app.py` 必须有真实的 `from api_server import app` 语句（注释里不算）。
2. **帮助必须成功退出**：`build_installer.py --help` 的 `returncode` 必须 0，且从 `--variant` 那一行解析
   具名 choices，必须含 `default/noreg/both`；异常、非零、帮助不可解析都拒绝——关键词出现不能代替成功退出。
3. **`--root` 贯穿全部输入**：源码、产物、作业书默认值、锚点解析都用传入 root；锚点路径只允许 root 内相对路径，
   绝对路径与 `..` 逃逸一律 FAIL（合成目录 vs 主仓库同名不同内容的反例已固定）。
4. **行号必须 1..实际行数**：0 与负数不再被 Python 负索引放过。
5. **短引文不再算通过**：引文按 `…` 切段后若没有任何 ≥6 字片段，报「证据不足」并 FAIL；片段必须按引用顺序出现在该行。
6. **义务可见**：作业书用 `<!-- machine-anchors: … -->` 声明机器必核锚点；声明了却解析不出来、
   表格里有却未声明、候选行有行号但引文格式不合法，都单独列为 FAIL；无行号的人工项列在输出里，
   **不计为已核**——「剩下一条能解析」不再等于全表可核。

现场（2026-11-17，e419）：`pyinstaller=6.22.3 iscc=ok help_rc=0 anchors=3 declared=3 artifacts=3` →
`RESULT: PASS (0 issue(s))`，另打印三条待核人工项（`acceptance-verification-runbook.md` §13 标题、
`docs/user/p11-packaging-checklist.md` 三行、readiness/交付包清单载荷身份）。

**边界**：只证明「作业书里的机器可核前提成立」，不证明构建会成功、不证明产物可发布、不证明 C8 满足
（C8 的运行时义务见作业书 §10）。不运行 PyInstaller、不触发安装。

## 34. 运行台账「当前口径」段的手写数字检查（e420，只读）

`check_doc_state_claims.py` 除了校验 `final-acceptance-readiness.md` 的机器状态块，还检查 `status.md`
的 `## 当前口径` 小节**不得再手写现状数字**：

```
.venv\Scripts\python.exe scripts/check_doc_state_claims.py
```

- 该小节必须恰好出现一次；缺失或重复即 FAIL——不能靠「没有这一段」静默通过。
- 小节内出现 `**数字**`、`水位线 <数字>`、`九门/十门/十一门 PASS`、`<数字> claims` 任一形态即 FAIL，
  并提示改用机器状态块。历史教训：第 60 批后这段落后十余轮，写到 e404 时仍是旧值而无人发现。
- 检查函数在**调用时**解析默认路径（`doc: Path | None = None`），不在导入期绑定——绑定默认值会让
  `--doc` 与测试替换失效，与 e418 裁定的 `root` 缺陷同类。

**边界**：只证明「运行台账不再维护第二份手写现状」，不证明机器状态块本身正确（那是同一脚本前一半的职责），
也不改任何历史批次正文。

## 35. 有界回归清单与门禁集合对表（e421，只读）

§28 的命令是每轮收尾要跑的，原先列 15 个测试、写死 `166 passed`；此后新增六个门禁测试文件
（`test_ledger_consistency`、`test_doc_state_claims`、`test_user_docs_contract`、
`test_doc_identity_check`、`test_revision_chains`、`test_rebuild_readiness`）与一个
`test_runbook_regression_list`，文档仍停在旧清单——照它跑就漏掉新增门禁的回归。

```
.venv\Scripts\python.exe scripts/check_runbook_regression_list.py
.venv\Scripts\python.exe scripts/check_runbook_regression_list.py --check-count
```

- 结构核对（默认）：§28 代码块里的 `tests/test_*.py` 必须与脚本内 `CANONICAL`（共 22 个文件）完全一致；
  少列、多列、重复、列了不存在的文件、小节缺失、解析不到任何文件都 FAIL——空清单不能算通过。
- 用例数核对（`--check-count`）：跑一次 `pytest --collect-only` 比对 §28 里写的「预期 N passed」，
  现为 `303 passed`。测试一多，这个数字就会与收集数分叉，所以它必须可现场核对，而不是手写常量。
- 新增测试文件时必须同次改三处：脚本 `CANONICAL`、§28 命令、§28 的预期数字。

**边界**：只证明「文档里那串命令与门禁测试集合一致、数字与收集数一致」，不证明这些测试在当前环境下真的会通过
（那是 §28 命令自身的职责），也不替代全量套件（基线仍是冻结的 `e323`）。

## 36. 一键门禁电池（e422，只读）

此前每轮收尾靠手写 shell 循环跑十余个门：漏一个、名字打错、或者误用系统 `python`，都只表现为
「输出少一行」。现在电池固化为脚本，检查清单就是 `GATES` 常量。

```
.venv\Scripts\python.exe scripts/run_gate_battery.py
.venv\Scripts\python.exe scripts/run_gate_battery.py --json-out evidence/gate-battery.json
```

- 每门必须有 `RESULT:` 行；没有 `RESULT` 行、`rc` 与结论不符都判 FAIL——「什么都没输出」不能算通过。
- `check_revision_chains.py` 标为 `known-fail:R-30`：它按设计 FAIL，但**突然变绿**同样 FAIL——已知缺口不许静默消失。
- 用非项目虚拟环境解释器启动时直接拒绝（系统 `python` 缺依赖会让 `check_stability_map.py` 的
  `--collect-only` 全错，产出整片假 FAIL）。
- 任一门与预期不符 → 整体退出码 2，并逐条打印 `[FAIL]`。

- 证据文件是**冻结**的：`evidence/e422-raw/gate-battery.*` 已被台账登记哈希，重跑时别把
  `--json-out` 指回该路径（会改哈希→下一轮 ledger 门 FAIL、再跑又改，形成振荡）；要留存新一轮输出请写到新目录。

**边界**：电池只汇总既有门的结论，不产生新判据；它绿不等于验收通过（整体仍 NOT_ACCEPTED），也不替代全量套件
（基线仍是冻结的 `e323`）。

## 37. 台账覆盖门：每个条目都要进运行台账（e423，只读）

`status.md` 的逐轮台账已三次被发现有整段漏记（e368 补 39–50 批、e403 补 51–60 批、e420 补 61–64 批），
每次都是偶然翻到。现在把「每个证据条目必须出现在台账里」变成判据：

```
.venv\Scripts\python.exe scripts/check_round_ledger_coverage.py
```

- 条目要么在正文被点名（或落在 `e405–e419` 这类区间里，区间只算粗略覆盖、单独计 `in_range_only`），
  要么在 `## 台账覆盖缺口（历史）` 小节里具名登记并给出理由。缺口**可见但不假装已覆盖**。
- 缺口行的 id 必须在台账、理由不得短于 8 字、不得重复登记；id 形态非法也 FAIL。
- 台账解析不到任何条目、或有未覆盖条目却缺缺口小节 → FAIL（不许「没东西可查」当通过）。
- 缺口条目后来补了叙述只打 `[WARN]` 提示可从缺口表移除，不判 FAIL——避免为了清警告而改文档。

现场（2026-11-17）：`entries=417 in_ledger=399 in_range_only=1 in_gap=18 missing=0 stale_gap=0` → PASS。
缺口小节里 18 条是批次台账建立前的早期条目，理由只引用台账标题，**不补写过程叙述**。

**边界**：只证明「条目有落点」，不证明落点写得对；它不校验批次内容的正确性，也不替代 `e417` 的修订链检查。

## 38. goal §11 交付物矩阵的结构与实体核对（e424，只读）

`goal-11-deliverable-matrix.md` 是审核方「哪一项齐了、差什么」的那张表，此前只能手读。本轮把它变成可核：

```
.venv\Scripts\python.exe scripts/check_goal11_matrix.py
```

- 行数必须为 11、编号 1..11 无重复无缺号；状态词只能是 `已具备`/`部分`/`缺`（可带括号补充）。
- `部分`/`缺` 必须写缺口；`已具备` 必须有实体；状态分类合计必须等于行数（e391 出过「11 项、合计 12」的矛盾）。
- 正文点名的**文件**路径必须存在（相对仓库、验收目录、`evidence/`、`docs/user/` 解析；`evidence/eNNN` 只要求台账里有该 id）；
  哈希、符号名、`*` 通配、`evidence/e97` 这类编号前缀不算路径。
- 现场（2026-11-17）：`rows=11 status_counts={已具备 5, 部分 5, 缺 1} paths_checked=39 paths_missing=0` → PASS。

**本轮由它抓出并修正两处真缺陷**：①第 1 行只有 4 列（缺口被并进实体列）；②第 3 行写「F1–F11 验收见
`evidence/e72`（19 项 F 级验收）」，核对 e72 实为 r-p03-1 冲突终审请求，**没有任何 F 矩阵**——该行状态由
`已具备` 降为 `部分`，缺口写明「F1–F11 完成矩阵缺失」。

**边界**：只核结构与路径存在，**不判断某条引用是否真的支撑该行结论**（上面第 ② 条正是它抓不到、需人工核的那类）；
不构成验收声明。

## 39. 覆盖门的解析与分母修正（e425，只读，勘误 e423）

e423 首版被裁定（`2026-11-17-codex-e423-adjudication.md` §1）指出五处误绿，本节对应修正后的行为：

- **缺口小节只按独立整行二级标题识别**：`## 台账覆盖缺口…` 必须独占一行。正文里用反引号引用小节名
  （`status.md` 里就有）不算标题；三级标题 `### 台账覆盖缺口` 判「形似但不合法」FAIL；出现两处标题 FAIL。
  此前 `text.find` 会命中正文引用，把真实缺口节的 18 个 id 算成「正文已点名」。
- **缺口声明先识别、再校验**：`- <id>：<理由>`。id 形态非法（如 `- eBAD：…`）、缺冒号、理由 <8 字都 FAIL；
  畸形声明不再被正则悄悄过滤后当作通过。
- **证据索引先整体验结构**：`entries` 必须是列表、每行必须是含字符串 `id` 的对象、id 形态合法且唯一。
  坏行不被丢弃，分母也不按「剩下的好行」缩小。
- **交集扣除后的计数与总数一致**（原始列之间有交集，不是互斥分类）：`exact`（正文点名）/`range_only`（只被 `e405–e419` 这类区间覆盖）/`gap`（仅在缺口节登记），
  三者交集单列 `overlap_*`，并断言 `exact + range_only + gap - overlap == 唯一 id 数`。此前直接相加会重复计数。
- 现场（2026-11-17）：`entries=419 unique=419 exact=401 range_only=1 gap=18 overlap=1 missing=0` → PASS；
  缺口节的 `e47` 同时被区间覆盖，输出 `[WARN]` 但不删历史声明。

**边界**：区间写法只表达「被引用过」，不证明该条被逐条叙述；本门不判断自然语言叙述的真实性。

## 40. MCP SSE 监听地址（e426，R-28 选项 B）

`config.MCP_HOST` 读 `BAZI_MCP_HOST`：未设置 → `127.0.0.1`；显式设为空串 → 保持空，启动即
`SystemExit('BAZI_MCP_HOST 为空…')`（不静默回退）；含非法字符 → `SystemExit('BAZI_MCP_HOST 非法…')`。
`mcp_server.py --transport sse` 用该值绑 `mcp.settings.host`，非 loopback 时打 warning 说明该端口
**不受 `BAZI_API_KEY` 保护**；stdio 路径完全不读该变量。

验证（`tests/test_mcp_host_binding.py`，9 passed）：默认值、显式值、空串保留、非法值拒绝、stdio 不受影响，
以及**真实起一次 SSE 服务**后用 `netstat` 确认 `LISTENING` 行是 `127.0.0.1:<port>` 而不是 `0.0.0.0`。

**这不是 MCP 鉴权**：只是暴露面收窄。安装版是否包含该修正要看载荷重建（C8），R-28 的鉴权部分仍 open。

## 41. R-30 的 DECLARED_GAP 路线（e427，只读声明）

按裁定 §2 选项 A：`r30-declared-gap.md` 登记断链事实——两条不连续的链（`README.md`、
`docs/user/known-limitations.md`）、悬空 `prev`、`AMBIGUOUS` 的 `53ee763a`、检索范围与命中、
`UNRECOVERED` 状态，以及**本次采集时刻**的前向链起点。

- 不补造历史边、不把旧 FAIL 改写成 PASS、不从分母剔除缺口、不为让电池转绿改预期。
- `check_revision_chains.py` 继续按设计 FAIL（电池里标 `known-fail:R-30`，变绿也 FAIL）。
- 迁移与默认门切换仍**未授权**，需另按具名方案复核。

## 42. 一次构建的开工前置门（e428，只读）

2026-11-17 候选构建 `20261117r127` 在提交 64 秒后被 PyInstaller 拒绝：

```
ERROR: The output directory "G:\project\agent\dist\XuanJiZi" is not empty.
       Please remove all its contents or use the -y option (remove output directory without confirmation).
```

PKG/EXE 已生成、**COLLECT 未执行**，旧 r126 onedir 未被改动；按作业书的一次消费规则，这次额度
已经用掉。问题不在 PyInstaller 严格，而在**作业书里没有「开工前先看输出目录」这一步**。

```
.venv\Scripts\python.exe -X utf8 scripts/check_build_preflight.py --build-id 20261117r127
.venv\Scripts\python.exe -X utf8 scripts/check_build_preflight.py --build-id <id> \
    --authorization-ref <写明该 build-id 的授权文件>            # 输出目录非空时必须给
```

- **输出目录**：`dist/XuanJiZi` 非空即 FAIL（打印文件数/字节/载荷字节与 SHA），除非
  `--authorization-ref` 指向 root 内一份**写明该 build-id** 的文件；越出 root、不存在、不含该 id 都 FAIL。
  这一条把「注定在 COLLECT 失败的命令」挡在消费额度之前。
- **可复原保全**：`dist/preserved/*/preservation-inventory.json` 必须至少有一份自查通过——清单 `verification.ok`、
  `missing/extra/mismatch` 为空、`copied == declared`、清单声明的文件数与字节数**等于目录实际**、
  副本 `payload/XuanJiZi.exe` 与**当前**载荷同哈希、`RELEASE_MANIFEST.txt` 同哈希。自查不过的副本会列进
  输出（「待核，不计为可复原」），但只有**一份都没有**时才 FAIL。
- **目标身份**：`dist/installer/XuanJiZi-Setup-<version>-<build-id>{,-noreg}.exe` 不得已存在；
  build-id 不得等于现行交付身份 `20261105r126`（禁止同身份覆盖）。

现场（2026-11-17，无授权）：`payload=dist/XuanJiZi/XuanJiZi.exe 62011457 491734fa…`、
`output_dir=nonempty files=658 bytes=172019020`、`preserved_matching=1 unusable=0`、
两个目标安装器 `absent` → `RESULT: FAIL (1 issue(s))`，唯一阻塞就是输出目录（待裁定）。
`tests/test_build_preflight.py` **15 passed**；门禁电池 15→16 门，本门标
`known-fail:输出目录有载荷，开工前须具名授权`。

**边界**：只证明「现在提交这条构建不会因为可预见的原因白烧额度」，不运行 PyInstaller、不改产物、
不判断构建能否成功，也**不构成对构建的授权**。


## 43. 打包输入义务（e429，只读，不执行构建）

裁定 `2026-11-17-codex-r135-build-failure-adjudication.md` §3.2：允许为收集阶段那七项
`Hidden import ... not found` 修 `app.spec` 的**搜索路径**，但**不得删除 hiddenimports**，
且必须有不执行构建的解析/义务检查。

```
.venv\Scripts\python.exe -X utf8 scripts/check_packaging_inputs.py
.venv\Scripts\python.exe -X utf8 scripts/check_packaging_inputs.py --json-out <新路径>.json
```

AST 解析 `app.spec` 里的 `Analysis(...)`（不 import、不跑 PyInstaller）核五件事：

- **入口**：`['desktop_app.py']`；且 `desktop_app.py` 里有真实的 `from api_server import app`
  （注释里的同名字符串不算）。
- **`pathex`**：必须同时含 `.` 与 `knowledge-base`——七项隐藏导入的源码（`zeri.py`、
  `liunian_calendar.py`、`name_analysis.py`、`name_wuxing_data.py`、`case_retrieval.py`、
  `bazi_kb.py`、`hehun.py`）都在 `knowledge-base/` 下，仓库根找不到，这就是收集期报 not found 的原因。
- **`hiddenimports`**：七项必须仍在列表里，且各自在 `knowledge-base/` 有 `.py` 或包 `__init__.py`。
  删条目来消错会 FAIL。
- **`datas`**：`templates` / `static` / `knowledge-base` / `prompts` 四项必须保留。
- 表达式解析失败（`pathex` 写成读不懂的形式）报 problem，不静默放过。

现场（2026-11-17）：`pathex=.,knowledge-base hiddenimports=29 seven_bound=7/7` →
`RESULT: PASS (0 issue(s))`。`tests/test_packaging_inputs.py` **10 passed**（真仓库 + 8 条负例）；
门禁电池 16→17 门。

**边界**：只证明输入声明在解析层面自洽、七项源码确实可达；**不执行构建**，不判断 PyInstaller 收集
是否真成功，也不构成构建授权。

## 44. 安装器构建的单次执行路径（e429，只读）

同一裁定 §3.3/§3.4：此前 `installer/build_installer.py` 对 iscc **最多重试 3 次**，并会在输出目录
`OUT_DIR.glob('*.tmp')` 做范围不明清理；暂存目录与 manifest 名字也与批次无关，第二次构建会覆盖第一次。

```
.venv\Scripts\python.exe -X utf8 installer/build_installer.py --version 0.1.0 \
    --build-id <批次 id> --variant default|noreg|both      # 每变体至多一次 iscc，失败不重试
```

- **暂存目录**：`build/installer-stage-<build-id><变体后缀>/XuanJiZi`，变体后缀进目录名
  （否则 `--variant both` 的第二个变体会撞上第一个的暂存目录）；**已存在即拒绝**，不复用、不清理。
- **候选 manifest**：`manifest-<build-id>[-noreg][-nocomp].json`；旧 `manifest.json` 不被覆盖。
- **iscc 单次**：去掉 `for attempt in range(1, 4)` 重试与 `*.tmp` 清理；rc≠0 立即抛
  「本次不重试、不清理」。`main()` 先对全部暂存目录做存在性检查（已存在返回 5，**一次 iscc 都不调**），
  再逐变体构建，**前一变体失败则后一变体不启动**。
- **`.iss` 的 Source**：改由 `/DStageDir=<暂存目录>` 传入；未传时默认仍指旧固定路径，向后兼容。

`tests/test_build_installer_single_shot.py` **8 passed**（批次命名、单次成功、失败不重试且不动已有
`*.tmp`、暂存目录已存在即拒且不调 iscc、候选 manifest 已存在即拒、`both` 恰两次、前置检查返回 5、
前一变体失败后不启动）；`tests/test_installer_t8_prerequisites.py` 按新签名同步。

**边界**：只证明执行路径是「一次、专用路径、失败即停」；不运行 iscc，不构建安装器，不改变安装目录、
功能与权限。

## 45. 载荷模块义务（e430，只读，不启动应用）

`python scripts/check_payload_modules.py --exe dist/XuanJiZi/XuanJiZi.exe [--json-out …]`：
用 `PyInstaller.archive.readers.CArchiveReader` 取出载荷内 `PYZ.pyz`，再用 `ZlibArchiveReader`
读模块表，检查 `app.spec` 的 `hiddenimports` 里那七项（`zeri`、`liunian_calendar`、
`name_analysis`、`name_wuxing_data`、`case_retrieval`、`bazi_kb`、`hehun`）是否真的在归档中，
以及它们拉进来的 `torch`/`transformers`/`sklearn` 是否也在。

**为什么需要它**：r126 交付载荷只有 **2,087** 个模块，七项全部缺失、三个依赖也缺失——
`Hidden import ... not found` 从来不是排版噪音，而是这些功能在运行期必然 `ModuleNotFoundError`。
r128 载有 **8,836** 个模块，七项齐全（`torch` 2,276、`transformers` 1,982、`sklearn` 237），
代价是体积从 172 MB 涨到 847 MB：补齐功能的真实成本，不是无端膨胀。

**自检**：`api_server`/`config` 读不到时判「扫描器自检失败」，退出码 2、结论不可采信；
载荷不可读同样退出码 2。`RESULT: PASS` 只表示模块存在，**不表示功能可用**——功能要运行时验证。

`tests/test_payload_modules.py` **9 passed**（全在/缺必需/缺依赖/前缀不冒充/缺哨兵/不可读退出 2/
文件不存在退出 2/两个真实载荷都给明确结论）。

## 46. 候选运行验证（e430 建立；e432 解除环境阻塞，2026-11-18）

`scripts/verify_candidate_runtime.py --exe <载荷> --port <空闲端口> [--json-out …]` 以
`--server-only` 启动载荷（临时 `LOCALAPPDATA`、`BAZI_API_KEY`、`BAZI_SESSION_TTL`），轮询
`/api/health` 后核 10 项：健康、无会话时 `authenticated=false`、登录拿到 `bazi_session` cookie、
`HttpOnly`、`Max-Age ≈ TTL`、无 cookie 打 `/api/charts` 得 401、带 cookie 非 401、登出、
超过 TTL 后 401、**重启后旧 cookie 失效**。`tests/test_verify_candidate_runtime.py` **6 passed**
（假 exe 桩：全绿、缺 401、缺 `HttpOnly`、TTL 未生效、重启后旧会话仍有效、`--json-out` 落盘）。

**根因已查明（e432，2026-11-18）：本机 `%TEMP%` 对当前令牌不可写。**
`C:\Users\Administrator\AppData\Local\Temp` 目录存在、`os.access(W_OK)` 也返回真，
但真正写入抛 `PermissionError: [Errno 13] Permission denied`；`tempfile.gettempdir()` 因此退到
当前工作目录。PyInstaller 冻结程序启动时必须在临时目录落引导文件，于是直接失败：

- 最小复现：`--onefile --console` 打的 `hello.exe` → 退出码 **-1**，stderr 只有
  `[PYI-29296:ERROR] Could not create temporary directory!`；把 `TEMP`/`TMP` 指向可写目录后
  同一 exe → 退出码 0，正常打印解释器版本。证据 `evidence/e432-raw/{temp-writability.txt,frozen-hello-stderr.txt}`。
- 这解释了此前三份载荷（r128、r126 保全副本、r125 单文件）**同一 1.5–2 秒、退出码 4294967295（-1）**
  的下场：不是构建缺陷，也不是「机器环境未明变化」，而是验证进程继承了不可写的 `TEMP`。

**处置**：`Candidate.start()` 现在把 `TEMP`/`TMP`/`LOCALAPPDATA` 重定向到
`<日志目录>/candidate-scratch/{temp,localappdata}`，并在源码注释里写明原因；
`tests/test_verify_candidate_runtime.py` 加一条回归测试锁住这三个重定向（**7 passed**）。
重定向后对候选 r128 现场跑：

```
RESULT: PASS (11 项运行时义务在候选载荷上通过)
```

11 项分别是：`/api/health` 200；无凭据 `GET /api/charts` 401；错误凭据登录 401；登录签发
`HttpOnly` 且 `Max-Age=60` 的 `bazi_session`；带 cookie 业务请求 200；**跨源写 `Origin=evil`
被拒 403**；同源写未被误拦 200；需鉴权的备份下载无凭据 401；登出后 cookie 立即失效（401）；
会话 60 s 到期后 401；**重启后旧 cookie 失效**。原始输出 `evidence/e432-raw/{runtime-r128.txt,runtime-r128.json}`。

**边界**：这证明候选载荷**能跑**且 R-27 的会话鉴权在冻结产物上确实生效；它不构成发布验收——
安装器未构建、未签名、未分发，C8 仍需随正式发布那一步复验。

*历史（e430 时的判断，已被本节的根因取代，保留以备对照）*：先前把三份载荷同一下场归因为「机器环境
自 2026-11-03 后发生变化（安全软件/运行时/系统更新之一）」，并把 C8 运行侧记 `NOT_VERIFIED`；
该归因**不准确**——真实原因是 `%TEMP%` 不可写，可用重定向绕开，不需要换机器也不需要换载荷。

## 47. 打包输入解析：绑定 spec 真实 root，不执行任何表达式（e431）

裁定 `2026-11-18-codex-e429-adjudication.md` §2 指出：`scripts/check_packaging_inputs.py` 曾用 `eval`
求值 spec 表达式，且把 `root` 固定成 `Path('.')`——因此 `root = Path('nonexistent')` 的 spec 仍被判 PASS，
而 pathex 里的 `Path(...).write_text('probe')` **真的写出文件**。现在：

- **移除全部 `eval`**：`_const()` 只用受限 AST 解析，接受字面量、已绑定名称、`Path(x)`/`str(x)`、`+` 与路径拼接 `/`、列表/元组；属性访问、下标、方法调用、推导式一律在解析期 FAIL，绝不执行。
- **绑定 spec 自己声明的 root**：`_declared_root()` 读 `root = Path(...)`，`spec_base = 仓库根 / 该声明`；七项源码与四个 datas 目录都在 `spec_base` 下核对。声明缺失或不可解释 → FAIL，不再用虚构默认 root 续算。
- **pathex 义务按真实 root 表达**：必须同时出现 `root` 本身与 `root/knowledge-base`；root 偏移后知识库不在声明位置，七项逐一报「真实 root 偏移会让这项义务不可达」。

现场：`pathex=.,knowledge-base hiddenimports=29 seven_bound=7/7` → `RESULT: PASS (0 issue(s))`。
`tests/test_packaging_inputs.py` 10→**13 passed**（新增 root 偏移、带副作用表达式被拒且 marker 不生成、缺 root 声明三条）。
本门 PASS 只表示**输入合同可核**，不表示 PyInstaller 最终收集成功；产物义务由 §45 的模块门与裁定链核对。

## 48. 安装器全计划预检（e431）

裁定 e429 §3：`build_one()` 只查本变体 manifest，`main()` 又只预检 setup 与 stage，于是「第二变体 manifest 已存在」
的反例会**先编译第一变体、再报冲突**。现在 `main()` 为完整计划统一派生 `(变体, setup, stage, manifest)` 四元组，
在**第一次 `copytree`/iscc 之前**依次核完全部目标：

| 冲突 | 退出码 | 副作用 |
|---|---|---|
| setup 已存在且未 `--allow-rebuild` | 4 | 无 |
| 任一变体暂存目录已存在 | 5 | 无 |
| **任一变体候选 manifest 已存在** | **6** | **零次 iscc、零 setup、零暂存** |

`build_one()` 的临近复查保留（纵深防御）。`tests/test_build_installer_single_shot.py` 8→**10 passed**：
第一/第二变体 manifest 已存在均零次调用、无第一变体新产物与新暂存；两变体成功仍恰两次调用。

## 49. r128 执行实况与额度（e431 交接）

裁定 e429 §4 要求先交接既有构建的真实状态，不以「未提交」当事实。现场记录：

- 命令 `.venv\Scripts\python.exe -m PyInstaller -y --workpath build/r128 app.spec`，**exit 0**、耗时 **327 秒**；
  授权来源 = r135 裁定 §4；`build/r128` 现存（直接子目录 `app`）。
- 输入：`app.spec`（pathex 含 `knowledge-base`）、`desktop_app.py`、`dist/XuanJiZi` 的 658 文件旧载荷（构建时被 `-y` 覆盖前为 r126，已保全到 `dist/preserved/r126-20261117/`）。
- 输出：`dist/XuanJiZi/XuanJiZi.exe` **263,230,562 B / `387544ca…`**；**顶层 `dist/XuanJiZi.exe` 被同一次构建改写为同一身份**（不再是 r127 失败时的 62,016,857 B / `5c73f6bd…`）。
- 消费状态：**首次调用即已消费**，不重试、不删 workpath 当未消费、不新增身份绕过；额度未恢复。
- 运行侧 `NOT_VERIFIED`（见 §46）：三份载荷同法失败、源码同法健康。

## 50. r128 候选安装器构建（e433，2026-11-18，每变体一次）

按 r135 裁定 §4 后半段：载荷构建成功后，两个新身份安装器各构建一次（禁 `--allow-rebuild`，前一变体失败则后一不得启动）。命令与结果：

```
.venv/Scripts/python.exe installer/build_installer.py --version 0.1.0 --build-id 20261117r128 --variant default
  rc=0  dist/installer/XuanJiZi-Setup-0.1.0-20261117r128.exe        372,717,150 B  80a3c2c4668cd6a9…
.venv/Scripts/python.exe installer/build_installer.py --version 0.1.0 --build-id 20261117r128 --variant noreg
  rc=0  dist/installer/XuanJiZi-Setup-0.1.0-20261117r128-noreg.exe  372,717,159 B  8d4e0c13a2b4250b…
```

- 每个变体各自一次 iscc 调用，无重试；暂存目录 `build/installer-stage-20261117r128{,-noreg}/XuanJiZi`，候选清单 `dist/installer/manifest-20261117r128{,-noreg}.json`（旧默认 `manifest.json` 未覆盖）。
- `app_exe_sha256` 均为 `387544ca16e9…`（= r128 载荷），`signed=false`，`freshness_ok=true`（最新运行期源码 `mcp_server.py` 2026-11-17T16:03:19+08:00 早于载荷 mtime 2026-11-17T17:53:49+08:00）。
- 原始日志与身份表：`evidence/e433-raw/{installer-default.log,installer-noreg.log,installer-identities.json}`。

**候选链结果**（`scripts/verify_release_candidate.py --payload dist/XuanJiZi`，rc=1）：

| 步骤 | 结果 | 说明 |
|---|---|---|
| `release_manifest` | **FAIL（预期内）** | `release-manifest.json` 仍描述已发布 r126（`491734fa…` / 62,011,457 B），与候选 r128（`387544ca…` / 263,230,562 B）不一致；改这份清单属于「正式发布」动作，未授权 |
| `payload_auth_fix` | PASS | 三条鉴权路由、`_same_origin`、`BAZI_SESSION_TTL` 均在 PYZ 中 |
| `payload_secret_scan` | PASS | 0 处泄漏，5,677 文件 / 874,495,340 B |

**边界**：安装器是**未发布候选**——未签名（`signed=false`）、未安装到真实目录、未分发；`release-manifest.json`、`p11-packaging-checklist.md` 的已发布身份**仍是 r126**，不得把候选身份写成发布结论。

## 51. 安装器静默安装验证（e434，2026-11-18，隔离目录）

r128 的 `noreg` 安装器（不写 HKCU 卸载键）在**仓库内临时目录**静默安装一次，用于证明安装器不是"能生成但装不出来"：

```
dist/installer/XuanJiZi-Setup-0.1.0-20261117r128-noreg.exe \
  /VERYSILENT /SUPPRESSMSGBOXES /NOICONS /NORESTART /DIR=G:\project\agent\.tmp_rt\install-verify
  rc=0
```

- 安装结果 5,679 文件 / 880,511,365 B，`XuanJiZi.exe` 263,230,562 B / `387544ca16e9…`（与候选载荷同一身份）。
- 副作用核验：`reg query HKCU\…\Uninstall /s /f XuanJiZi` **0 匹配**（noreg 变体不写卸载键）；`/NOICONS` 使开始菜单无快捷方式（扫描确认）。
- 对**安装后的 exe** 再跑一遍运行义务：**11/11 PASS**（与候选载荷结论一致），证据 `evidence/e434-raw/{installed-identity.json,installed-runtime.txt,installed-runtime.json,inno-install.log,install-side-effects.txt}`。
- 收尾：`taskkill /F /IM XuanJiZi.exe` 后删除 `.tmp_rt/install-verify`，未在真实安装目录、未建快捷方式、未写卸载键。

**同日修正（同轮）**：验证脚本 `Candidate.stop()` 原先只杀父进程，三次重新验证各留下一个残留实例（`XuanJiZi.exe` 占住载荷文件，导致安装目录删不掉）。现在停止后追加 `taskkill /F /T /PID <pid>` 清进程树，并加回归测试锁住该行为；`tests/test_verify_candidate_runtime.py` **8 passed**。

**边界**：这是候选验证，不是发布安装——没有装到 `{localappdata}\Programs\XuanJiZi`、没有签名、没有分发；`default` 变体（写 HKCU 卸载键 + 桌面图标任务）本轮**未安装验证**。

**勘误（2026-11-18，e436，按 e434 裁定 §1；原日志与原结论保留不改）**：

1. 上文「`/NOICONS` 使开始菜单无快捷方式」**归因错误**。安装日志里两条开始菜单 `Icon entry` 都是**因错误 5（拒绝访问）被环境拒绝**，不是被 `/NOICONS` 抑制的。准确表述：本次安装**没有观察到开始菜单快捷方式**，原因是环境拒绝写入，不能据此推断 `/NOICONS` 生效。
2. 安装日志的令牌是 **Administrative**，不是普通用户；本轮结论**不覆盖**普通账号安装。
3. noreg 的「HKCU 卸载键 0 匹配」只对该次查询范围成立，不是「安装器从不写 HKCU」的证明（写卸载键的是 default 变体）。
4. 上文收尾用 `taskkill /F /IM XuanJiZi.exe`（**按映像名**）清理，与 e434 裁定 §2 冲突；新的验证路径改为按**实例所有权**清理（Job Object `KILL_ON_JOB_CLOSE`），不按映像名杀进程。



## 52. 最终交付包清单的结构门（e435，2026-11-18，只读）

`docs/acceptance/software-delivery/r13-2026-10-22/delivery-package-checklist.md` 把 goal §11 的 11 项提交物与 5 条完成判据逐条对到真实产物。它是执行方自查表，长期只靠人读——2026-11-09（e391）写完后到 e435 一直停在 r126 口径（R-27 仍写「只在源码」、残留仍写 55/19、证据仍写 385 条）。

```powershell
.venv\Scripts\python.exe -X utf8 scripts/check_delivery_checklist.py --json-out evidence/e435-raw/delivery-checklist.json
```

预期：`RESULT: PASS`，且 `items=11 criteria=5 paths_missing=0 evidence_unknown=0`。

机械核验的内容：

| 面 | 规则 |
| --- | --- |
| 结构 | 提交物恰好 11 行、完成判据恰好 5 行，编号 1..N 连续无重复；列数不足即 FAIL |
| 状态词 | 只允许 `已有` / `部分` / `缺失`；分类合计必须等于行数 |
| 断言 | `已有` 必须有可核产物（反引号路径）；`部分` / `缺失` 必须写缺口 |
| 路径 | 正文反引号里的仓库路径必须存在：带目录的按仓库根解析，裸文件名依次在仓库根、验收目录、`scripts/`、`docs/user/` 下找 |
| 证据 | `evidence/eNNN` 必须是台账里真实存在的 id（坏行不丢弃） |
| 身份 | 必须同时写出**已发布**载荷（`release-manifest.json` 的 `bundle.exe_sha256`）与**当前候选**载荷（`dist/XuanJiZi/XuanJiZi.exe` 现算）两个完整 SHA-256 |

**它不判断结论对错**：一行写「已有」并带上一个存在的路径就能过结构门；某条引用是否真支撑该行结论仍要人核（e424 那类误引正是结构门抓不到的）。

配套测试 `tests/test_delivery_checklist.py` → **12 passed**（缺行 / 非法状态词 / 部分无缺口 / 已有无路径 / 路径不存在 / 幽灵证据 id / 缺已发布 SHA / 缺候选 SHA / 候选载荷不存在 / 台账坏了 / 真仓库冒烟）。

**本轮对表换来的事实修正**：清单从 r126 口径改为「已发布 r126 + 未发布候选 r128」双身份；第 3 行按 e424 结论写明 **F1–F11 矩阵缺失**；第 9 行改为 R-27 在候选 r128 上静态 6/6（e430）与运行 11/11（e432）通过、r126 已发布载荷不含；第 7 行补「r126→r128 升级记录未做」；第 10 行残留改 56 条 / open 20 并列出 R-30。

## 53. 候选运行时义务复验（e436，2026-11-18，按 e434 裁定 §2 重写）

`scripts/verify_candidate_runtime.py` 起候选 exe（`--server-only`）并按真实 HTTP 路径核运行时义务。e434 裁定指出上一版四处不成立，本轮按裁定重写：

```powershell
.venv\Scripts\python.exe -X utf8 scripts/verify_candidate_runtime.py `
  --exe dist/XuanJiZi/XuanJiZi.exe --json-out evidence/e436-raw/candidate-runtime-r128-v2.json
```

| 裁定缺口 | 旧实现 | 现实现 |
| --- | --- | --- |
| 进程清理不保证结束本轮进程树 | `terminate()` + 等父 PID + `taskkill /F /T`；启动失败分支不清理 | 子进程放进 **Job Object**（`KILL_ON_JOB_CLOSE`），`stop()` 关句柄由内核连带杀全部后代；正常/失败/重启/异常路径都调 `stop()`，并核「进程真不在」；`taskkill` 只按 PID、不再按映像名 |
| 重启判据用了过期 cookie | 拿 TTL 到期后的 cookie 去换实例，401 无意义 | 到期检查后**重登**取新 cookie，先证它在旧实例上 200，再证新实例 401 |
| 同源写只要不是 403 就算过 | `status != 403` | 绑定 **200**；其它状态码即 FAIL |
| 会话值可能进明细、缺 Bearer/流式/PDF | 明细里出现过 `Set-Cookie` 片段 | 明细只记 cookie 属性布尔值；补 `Authorization: Bearer`（无 Origin）、`/api/chat/stream`、`/api/analyze/pdf` |

其它约束：`TEMP`/`TMP`/`LOCALAPPDATA` 指到本批固定临时目录；启动前**清除继承的 provider 凭据**（`DEEPSEEK_API_KEY` 等六项），避免验证过程真外呼；建盘等 cookie 认证的写操作带同源 `Origin`（否则 403 会被误记成「路径不通」）。

`NOT_VERIFIED` **不算通过**：只要出现未核项，`RESULT` 就是 `FAIL (n issue(s), m not_verified)`，退出码 1。

**r128 实测（2026-11-18）**：17 项 → **16 PASS / 0 FAIL / 1 NOT_VERIFIED**，`RESULT: FAIL (0 issue(s), 1 not_verified)`。
- 通过项含：health、无凭据 401、错误凭据 401、登录签发会话、cookie 属性（HttpOnly/Max-Age/SameSite）、带 cookie 200、跨源写 403、**同源写 200**、Bearer 200、未认证下载 401、登出后 401、TTL 60s 到期 401、**重启使仍有效会话失效**、Job Object 接管、验证后无残留。
- 未核项：**流式 SSE**——连接已建立（`200 text/event-stream`），但事件内容是 provider 缺失提示；离线验证按设计清空 provider 凭据，故生成侧不核。
- PDF 路径对候选载荷返回 200（建盘 + 生成任务受理）。

**边界**：这只证明候选载荷在本机的运行时鉴权行为，**不是** C8 的完整证明，也不含真实模型生成质量、安装后用户配置下的行为。涉及 provider 的生成侧结论仍记 `NOT_VERIFIED`。

## 54. Q1–Q8 与 S1–S10 原始证据索引的可追性门（e437，2026-11-18，只读）

goal §11 要求交付「Q1–Q8 和 S1–S10 原始证据索引」。这两组判据分别写在
`quality-gates.md`（Q1–Q8 行）与 `stability-evidence-map.md`（S1–S10 行）里，长期只靠人读——
行里引用的 `eNNN` 是否还在台账、引用的证据文件是否还在盘上，此前没有机器核。

```powershell
.venv\Scripts\python.exe -X utf8 scripts/check_qs_evidence_index.py --json-out evidence/e437-raw/qs-evidence-index.json
```

预期：`RESULT: PASS`，且 `q_rows=8 s_rows=10 ids_unknown=0`。

| 面 | 规则 |
| --- | --- |
| 行完整 | Q1–Q8 每项恰好一行、S1–S10 每项恰好一行；缺行/重复行/越界编号（如 `Q9`）都 FAIL |
| 引用义务 | 每行至少引用一个 `eNNN`；**不引用就等于没有原始证据索引**，FAIL |
| 台账存在 | 引用的 id 必须在 `evidence-index.json` 里；拼错或已不存在的 id FAIL（不会再静默通过） |
| 产物在盘 | 被引用证据登记的产物至少要有一个真实存在；全都不在盘上 FAIL |
| 证据路径 | 行内写的 `evidence/<文件>` 必须存在 |

**现场（2026-11-18）**：`q_rows=8 s_rows=10 ids_checked=99 ids_unknown=0 ledger_entries=431` → PASS。

**不证明**：判据本身达标与否、结论是否成立。本门只回答「每项判据能否追到台账里且在盘上的原始证据」——
Q2 的标注产能、Q7 的全量回归基线、S* 的 T3/T4 口径等实质问题，仍以各自证据与裁定为准。

## 55. F1–F11 完成矩阵的结构门（e438，2026-11-18，只读）

goal §11 要求交付「F1–F11 完成矩阵」。e424 抓到过一条不成立的引用（交付包清单写「F1–F11 验收见
`evidence/e72`（19 项 F 级验收）」，而 e72 是冲突终审请求、仓库里根本没有那份产物）——矩阵本身没有行、
没有状态词、引用的测试文件是否存在，此前也没人核。

```powershell
.venv\Scripts\python.exe -X utf8 scripts/check_f_completion_matrix.py --json-out evidence/e438-raw/f-completion-matrix.json
```

预期：`RESULT: PASS`，且 `rows=11 tests_missing=0 ids_unknown=0`。

| 面 | 规则 |
| --- | --- |
| 行完整 | F1–F11 每项恰好一行；缺行/重复/越界编号（如 `F12`）都 FAIL |
| 状态词 | 只允许 `已有` / `部分` / `缺失`，**去加粗后严格匹配**（前缀写法 `已有待判定` 判非法），三者合计必须等于行数（e391 的「11 项、分类合计 12」就是这类矛盾） |
| 已有须有测试 | 标 `已有` 的行必须引用至少一个真实存在的 `tests/…py` **文件**；目录（`tests/`）、含 `..` 跳转的路径、解析后不在 `tests/` 内的路径都 FAIL；`::node`/`:line` 后缀不算路径部分 |
| 部分/缺失须写缺口 | 缺口列少于 6 个字符 FAIL——「部分」而不说差什么等于没有矩阵 |
| 证据可解析 | 引用的证据 id（`evidence/eNNN` 或裸 `eNNN` 两种写法都认）必须在 `evidence-index.json` 里；拼错即 FAIL |

**现场（2026-11-18，按 e438 裁定 §2 加固后）**：`rows=11 status_counts={'已有': 2, '部分': 8, '缺失': 1} tests_checked=24 tests_missing=0 ids_unknown=0` → PASS。

**e438 裁定 §2 的四条反例**（此前都得到「零问题」）：把测试引用换成目录 `tests/`、换成 `tests/../api_server.py`、
把证据换成裸编号且该编号不存在、把状态换成 `已有待判定`。四条现在各有定向测试（`tests/test_f_completion_matrix.py`）。

**不证明**：某一项是否真的达到验收判据。`已有` 只表示「引用了存在的测试文件」，`部分`/`缺失` 的缺口
描述也不由机器判断对错。路径可解析只证明引用存在，覆盖度仍要看对应测试节点与实际断言。
F1–F11 的最终判定权在独立审核与用户验收，本表是执行方自查。

## 56. 身份清单门（e439，2026-11-18，只读）

goal §11 第 2 项要求「源码/工作树/依赖/知识/模型配置身份清单」。此前这份东西散在四处：`evidence/e387-raw/worktree-identity.json`（文件树）、`release-manifest.json`（载荷）、venv 实际版本（无记录）、`config.py` 里的模型默认值（无记录）。没人能一眼核「这一版到底是什么」。

```powershell
.venv\Scripts\python.exe -X utf8 scripts/build_identity_manifest.py --out evidence/e439-raw/identity-manifest.json
.venv\Scripts\python.exe -X utf8 scripts/check_identity_manifest.py            # 默认只核稳定块；加 --with-tree 再复算全树
```

`build_identity_manifest.py` 合成 schema=`xuanjizi.identity/1` 的清单：`source`（git HEAD/分支/文件数/全树 `tree_sha256`）、`runtime`、`dependencies`（venv 实际版本）、`knowledge`（`knowledge-base/bazi_kb.db`）、`model_config`（`config.py` 的 `*_MODEL` 环境变量名与默认值表达式 + `prompts/` 逐文件哈希）、`payload`（已发布 r126 与未发布候选 r128 的 exe、四个安装器）、`credentials`（**只记变量是否存在**，并写明无已批准真实调用与无计费记录）。写出时**拒绝覆盖已存在文件**。

| 面 | 硬失败 | 只告警 |
| --- | --- | --- |
| 依赖 | 新增/消失/版本变化 | — |
| 运行时 | Python 版本变化 | 平台串变化 |
| 知识库 | 哈希/字节变化 | — |
| 模型配置 | `*_MODEL` 变量或默认值变化、`prompts/` 逐文件哈希变化 | — |
| 载荷 | 已发布或候选 exe 身份变化、安装器身份变化、缺 SHA-256 | — |
| 声明 | `approved_real_calls=true` 却无 `approval_ref`、字段非布尔 | — |
| 源码 | — | git HEAD 变化、全树 `tree_sha256` 变化（登记轮次内属预期，需重采） |

**现场（2026-11-18）**：清单 `files=5981 deps=155 prompts=7 installers=4`、`tree_sha256=b9b0ea00…`、`head=3226bc8b…`；比对 `RESULT: PASS`（1 条告警＝默认未复算全树；电池与日常核稳定块，登记时加 `--with-tree`）。

**不证明**：清单只说明「记录与现状一致」，不说明身份已被批准发布，也不构成对真实模型调用或费用的任何声明（`credentials` 明确写 false）。

## 57. F 门按 e438 裁定加固与矩阵勘误（e440，2026-11-18，只读）

e438 裁定 §2 用四份矩阵变体证明原门是「有限的形态检查」，§3 要求按判据修订矩阵状态。本轮做了两件事：

1. `scripts/check_f_completion_matrix.py` 收窄放行面：状态词严格匹配（去加粗，不再 `startswith`）、测试引用必须是 `tests/` 内的真实 `.py`（目录/`..` 跳转/解析逃逸都拒）、证据 id 两种写法都核、未知 id 明报。定向测试从 15 条增至 **21 passed / 1 skipped**（跳过的是本机不允许建符号链接那条）。
2. 矩阵按 §3 勘误：F4、F11 由 `已有` 降 `部分`（同条件全因子覆盖、反馈回读定位到该版本具体判断尚未证明）；F5 维持 `缺失` 并列出相邻的 S2 用例（**不能代替**）；F7 删掉「缺正文文本层比对」（S10 已从两份 PDF 提取文本断言相等），缺口改为封面历法/真太阳时/地点一致性；F10 缺口细化为「真正送出本地预分析的降级支路 + 入库状态 + 界面标注」。派生 **已有 2 / 部分 8 / 缺失 1**。

**不证明**：状态判定本身正确——`部分` 与 `已有` 的边界仍需独立审核；F5 的离线回归（按 §4 批准范围）尚未写，矩阵不会因为门变绿而晋级。

## 58. F5 追问锚定已发布档案（e441，2026-11-18，离线零外呼）

e438 裁定 §4 批准的最小源码修改：`/api/chat/stream` 增加**可选** `archive_id` 锚
（`api_server.py` 的 `chat_stream(... archive_id: str | None = Query(None))`）。

- 带锚时走 `_validate_archive_anchor(chart_id, archive_id, report_tab)` →
  `_anchored_followup_stream(...)`：命盘取**档案绑定的 `chart_version`**，prompt 携带该档案
  冻结正文 + 追问原文，`done.core` 恒为 `_frozen_core_values(core)`，`reused=true`，
  `analysis_id=null`——追问不发布新档案、不改写旧档案。
- 拒绝（409/404）：档案不存在（404）、跨命主、非 `published`、非聊天类且不同主题、
  所绑命盘版本缺失、冻结结构缺失（不用当前重算结论填空）。
- 模型正文与冻结旺衰/格局冲突时，发 `error: frozen_core_conflict`（附 `fields`/`frozen`/
  `observed`），正文追加「与本档案冻结判断不一致，已以档案为准」，`done.core_status`
  为 `frozen_conflict`——矛盾内容不得成为用户看到的正式判断。
- 不带锚的普通聊天行为不变（仍按条件身份生成新档案，S2 不变量不受影响）。

回归：`tests/test_f5_archive_followup.py`（11 项，三种问法锚定、矛盾冲突、上游异常、
404/409 四种拒绝、命盘版本绑定、prompt 携带冻结正文、无锚行为不变）。
前端只有 `static/js/api.js` 透传 `archive_id`，**尚无选择档案锚的交互**——真实用户路径
端到端未验，F5 在矩阵里仍是 `部分`。

## 59. r126 → r128 覆盖升级验证（e442，只读，需两个安装器在盘）

`scripts/verify_upgrade_r126_r128.py` 在**隔离目录**里做一次完整覆盖升级，不碰真实安装位置：

1. 用已发布 r126 noreg 安装器静默装到 `--workdir/install`；
2. 起 `--server-only`，建一条命盘，记录用户库字节与 sha256；
3. 用候选 r128 noreg 安装器覆盖装到同一目录，核主程序 sha 等于 `387544ca…`、`_internal` 下 torch / transformers / knowledge-base 齐备；
4. 再起 r128，核第 2 步的命盘仍可列出、可读，用户库仍只有一份；
5. `RESULT: PASS` 才表示「旧库在新载荷下可用」。

三个本机坑（都已修进脚本）：

- 本机 `%TEMP%` 对当前令牌不可写，Inno 安装器会**静默返回 1 且无输出** → 必须给 `TEMP`/`TMP` 一个可写目录；
- PyInstaller 冻结程序要以自身目录为 `cwd` 启动，否则引导阶段退出码 `-1`；
- 冻结程序没有 `--port` 参数，端口只能通过 `BAZI_API_PORT` 给。

`--workdir` 会被 `resolve()` 成绝对路径：相对路径会被冻结程序按自己的 `cwd` 解析，`LOCALAPPDATA` 于是落进安装目录里，看起来像「健康检查一直不 ok」。`__enter__` 里启动失败会自己 `kill_tree`，因为异常发生在 `__enter__` 时 `__exit__` 不执行，否则会留下孤儿进程占住载荷文件。

边界：脚本只证明**前向覆盖升级**与用户库沿用；`default` 变体（HKCU 卸载键 + 桌面任务）、干净机、升级失败回退都不在本脚本范围内，未测即 `NOT_VERIFIED`。

## 60. goal §11 要求 ↔ 交付包清单对表（e443，只读）

`scripts/check_goal11_requirements.py` 补一层 `check_delivery_checklist.py` 看不到的东西：清单自身可以全绿，
但它**有没有把 goal §11 那 11 项要求照原样收进来**，只有对着 goal 文件比才知道。

1. 从 goal 文件 §11 的「至少提交：……」一句切出要求项（切不出 11 项即 FAIL，不允许「少一项也算过」）；
2. 从交付包清单第 2 列读「goal §11 要求」；
3. 两边按规范化文本**逐项、按顺序**比对——只统一 `和`/`与`、`–`/`-`、空白与反引号、加粗星号；
4. 清单行数不等于要求数、编号错位、状态词不在 `已有|部分|缺失` 内，都 FAIL。

现场 `goal_items=11 checklist_rows=11 status_counts={'已有': 4, '部分': 4, '缺失': 3}` → `RESULT: PASS`。

边界：本门只证明「清单没有漏项、没有改写要求」；一项要求是否真的满足，仍由清单第 3 列与该要求各自的门决定。

## 61. 依赖锁文件与身份清单 v2（e444，2026-11-19，只读）

goal §11 第 2 项此前记的是「依赖取自 venv 实际版本，不是锁文件」。这一轮补上锁：

```powershell
.venv\Scripts\python.exe -m pip freeze > requirements-lock.txt
.venv\Scripts\python.exe -X utf8 scripts/build_identity_manifest.py --out evidence/e444-raw/identity-manifest-v2.json
.venv\Scripts\python.exe -X utf8 scripts/check_identity_manifest.py
```

`requirements-lock.txt` 是 `pip freeze` 的 154 条 `name==version`（`pip` 自身不在 freeze 输出内，属预期）；
`build_identity_manifest.py` 把它记成 `dependency_lock`（`path`/`sha256`/`bytes`/逐行 `pinned`）。
`check_identity_manifest.py` 新增强失败三条：清单缺 `dependency_lock`、锁文件缺失或哈希变化、锁文件的 pin
版本与 venv 实际版本不符（同一包出现两个版本即 FAIL）。默认核对的清单改为 v2（`evidence/e444-raw/…`），
e439 的 v1 清单作为历史证据冻结保留，`--manifest` 仍可指向它。

| 面 | 硬失败 |
| --- | --- |
| 锁文件 | 清单无 `dependency_lock`；`requirements-lock.txt` 缺失；`sha256` 变化 |
| 一致性 | 锁文件 pin 与 venv 已安装版本不一致（逐包比对） |

**现场（2026-11-19）**：`requirements-lock.txt` 2,994 B / `56f8bda1…` / 154 条 pin；v2 清单 `files=5982 deps=155`，
`locked-not-installed=[] installed-not-locked=['pip'] version_mismatch=[]`；比对 `RESULT: PASS`（1 条告警＝未复算全树）。

**不证明**：锁文件是 `pip freeze` 快照，**不是**可重建锁——没有哈希校验（`--require-hashes`）、没有平台/索引约束，
在另一台机器上按它安装不保证得到逐字节相同的 wheel；能证明的只是「登记当时的解释器里装的就是这些版本」。
`tests/test_identity_manifest.py` 24 passed（新增 5 条：清单缺锁、锁文件缺失、哈希漂移、pin 漂移、pin 与 venv 不一致）。

## 62. F4 条件身份 A–H 逐因子断言（e445，2026-11-19，只读）

F4 判据是「同条件复用同一档案、**条件任一因子变化不得复用**」。此前 `tests/test_archive_contract.py` 只覆盖
model / chart 内容 / fact_set_hash 三项，「缓存键含全因子」这句话没被逐字段核过。

`tests/test_f4_condition_factors.py` 补上逐因子断言（**36 passed**）：

1. **分组结构**：`build_condition_factors` 的顶层键必须恰好是 A_birth…H_facts 八组，每组字段集合与契约一致
   （因子被悄悄挪走或改名即 FAIL；`decisions.md` 已写「分组结构本身是不变量，测试须显式断言分组存在」）。
2. **逐字段变动换 key**：25 个字段各变一次（A 组七个出生字段、B 组 `time_basis`/`method`、C 组命盘内容、
   D 组 `kb_version`/`query`/`retrieval_state`/`evidence_sha256`、E 组 `prompt_version`/`reasoning_mode`/`provider`/`model`、
   F 组 `memory_mode`/`summary_sha256`、G 组 `topic`/`analysis_type`/`period`/`question`、H 组 `fact_set_hash`），
   任何一个不动 key 就 FAIL。
3. **常量与版本**：monkeypatch `CALC_PROFILE` 必须换 key；`apply_validation_strategy` 升版必须换 key。
4. **归一化等价**：问句的空白/句内空格/同义词写法保持同 key；A 组地点做 NFC/strip/lower。
5. **缺省值显式**：`kb_version`/`evidence_hash`/`provider`/`model` 为 None 时写成 `none` 而不是消失。

**一处口径纠正**：最初我写了「地点大小写变化应保持同 key」，跑出来是 FAIL。核对后是我的断言错了——
A 组地点确实归一化，但 C 组用 `chart_content_hash(chart)` 对原始命盘**逐字节**哈希，
所以改原始 chart 里的地点写法本就该换 key（那是另一个命盘内容）。测试改成断言「A 组值被归一化」+「原始命盘变化换 key」。

**不证明**：同义词表是否覆盖全部口语说法、跨版本因子演化是否需要重算历史档案；也不证明档案层真的用这个 key 复用
（那由 `test_archive_reuse.py` / `test_archive_single_flight.py` 覆盖）。

## 63. F11 反馈的档案归属（e446，2026-11-19，离线零外呼）

F11 要求「用户反馈与具体判断、档案版本关联保存」。实现里 `POST /api/analyses/{id}/feedback` 已保存
`dimension` / `judgment_text` / `archive_id`，但 `api_save_feedback` 对 `archive_id` 只做存在性检查：

```python
if req.archive_id and not data_store.get_archive(req.archive_id):
    raise HTTPException(404, f"Archive not found: {req.archive_id}")
```

没有校验这个档案是否属于该分析所在的命盘。把 B 命盘的档案挂到 A 命盘的反馈上也会存下去——记录**看起来**带版本，
实际指向另一个命盘，正是判据反例「无法定位到是哪一版哪条判断」的变体。

`tests/test_f11_feedback_archive_scope.py`（2 passed / 1 xfailed）把它钉成可执行回归：

| 用例 | 期望 | 现状 |
| --- | --- | --- |
| 同命盘档案 | 接受，落库带 `judgment_text` | 绿 |
| 档案不存在 | 404 | 绿 |
| 跨命盘档案 | 409，且不落库 | 绿（e459 落地；隔离库 HTTP 复核见 `evidence/e459-raw/r31-flow.txt`） |

`strict=True` 是这里的要点：产品一旦补上归属校验，该用例会 XPASS 并**使整轮失败**，强制同时更新矩阵与残留登记，
该用例原为 strict xfail：产品补上归属校验时会 XPASS 并**使整轮失败**，强制同时更新矩阵与残留登记。e459 按 e458 裁定补上校验后已摘除 xfail 转为正例（见 §80），R-31 结案。

**未做（需裁定）**：归属校验本身是产品修改，本轮只登记缺陷与回归，未改 `api_server.py`。

## 64. goal §11 对表门的五个假绿（e447，2026-11-19，按 e443 裁定 §1）

上一版 `scripts/check_goal11_requirements.py` 能被五种写法骗过，每一种都能让「11 项逐条一致」这句话失真：

| 假绿写法 | 旧行为 | 现在 |
| --- | --- | --- |
| 「至少提交」只出现在 §10 接续提示，§11 是另一段正文 | 全文 `split(marker, 1)` 取到 §10 的列表 → PASS | 先把章节切到 `## 11`，只在该节里找标记 |
| goal 与清单**同时**增到 12 项 | 两边一致 → PASS | 项数必须**正好 11**，多一项也 FAIL |
| §11 里再写一句「至少提交：……」（重复义务） | 取第一句 → PASS | 该节内标记出现 >1 次即 FAIL |
| 清单表头换成无关表，保留 `1..11` 编号行 | 只要有编号行就收 → PASS | 只认表头 `| # | goal §11 要求 | 状态 | 当前产物 |`，且主表必须唯一 |
| 一个顿号写成两个（产生空项） | 空项被过滤 → PASS | 空项单列 FAIL（不再静默过滤） |

对应负例在 `tests/test_check_goal11_requirements.py`：`test_marker_only_in_wrong_section_fails`、
`test_both_sides_twelve_items_fails`、`test_duplicate_declaration_fails`、
`test_unrelated_header_with_numbered_rows_fails`、`test_empty_item_from_double_dunhao_fails`，
连同原有 12 条 → **17 passed**。

**边界**：本门只证明「清单第 2 列就是 goal §11 那 11 项、顺序与措辞未被改写」，不证明任何一项已经满足；
状态词与实体由 `check_delivery_checklist.py` 核，内容对不对由各自的门与裁定核。

## 65. 滚动文档登记哈希的批量刷新（e447，2026-11-19）

台账门要求每条 artifact 的 `sha256` 等于磁盘**现状**字节，没有「滚动文档」豁免。e446 在 09:04 登记后，
runbook 又追加了 §61–§64，62 条引用 runbook 的历史条目（e272…e446）随之全部报「artifact 哈希不符」，
`check_doc_state_claims.py` 因同一批失败（两个门共 64 条 FAIL）。

根因不是文件被改，而是**登记时点字节与现行字节不是同一份**。核对其余滚动文档的登记值：
`decisions.md` 76 处、`adjudication-index.md` 79 处、`quality-gates.md` 31 处、`status.md` 16 处、
`goal-11-deliverable-matrix.md` 18 处、`delivery-package-checklist.md` 7 处、`final-acceptance-readiness.md`
12 处引用，各只有**一个** distinct 登记值且等于现行字节——既有口径是每批收尾把这些文档的登记哈希刷到
现行字节，e446 之后漏了这一次。

做法（可复现）：

```powershell
.venv\Scripts\python.exe -X utf8 scripts/refresh_rolling_hashes.py            # dry-run，只报要改什么
.venv\Scripts\python.exe -X utf8 scripts/refresh_rolling_hashes.py --apply \
  --receipt docs/acceptance/software-delivery/r13-2026-10-22/evidence/e447-raw/refresh-rolling-hashes.json
```

- 白名单是 11 份滚动文档（`ROLLING_DOCS`）；白名单内只改 `sha256` 与 `bytes` 两个字段，不动 `path`、不动条目顺序；
- 白名单外（产品代码、测试、证据文件，以及台账目录内非白名单文档）的哈希不符一律**拒绝**并 exit 1——
  那要么是证据被改、要么是文件坏了，必须按缺陷处理，不能靠刷新盖过去；
- 默认 dry-run，`--apply` 才写，写入前逐路径逐条目出 JSON 收据。

现场：`artifacts_to_refresh=62 paths=1`（只有 runbook），`distinct_recorded=1`，`refused=0`。

**边界**：刷新**不证明**登记时点就是现在这份字节——恰恰相反，它等于承认那一刻的字节已不可得。
根治是 §24.2/§26 的不可变快照合同（滚动文档按采集时点归档，显式标 REVISED），迁移与默认门切换仍未授权。
在此之前，只要 runbook 继续每轮追加，就还有下一次刷新；把它固化成脚本只是让「漏做」变成 dry-run 一眼可见的输出，
并没有消除这个台账结构缺陷。


## 66. 残留条目的可问责门（e449，2026-11-19）

`check_residues.py` 只查机械一致性：id 唯一、`status` 在词表内、`eNNN` 能解析、关闭的条目有 `resolved_by`。
它不查条目本身**能不能被第三方审核**——open 的条目有没有写清「是什么问题、谁负责、怎么才能关、证据在哪」。
审核方逐条问「这条在等谁」时，台账必须答得上来。

**字段词汇是异构的**（57 条实测）：问题陈述在 `subject|title|summary|detail|notes`，负责人在 `owner|owner_phase|phase`，
出口在 `resolution|eliminate|clear_when|fix_proposal|next_action|prep`，证据在
`evidence|evidence_artifacts|evidence_extra|evidence_note|evidence_ids|resolved_by` 与 `progress[].evidence`。
按单字段读会把合规条目误判成缺失（第一版只认 `subject`，25 条被误报）。

新增 `scripts/check_residue_accountability.py`（并集词表，退出码 0/1），四条判据：

1. 任何条目必须有问题陈述；
2. `open` 条目必须有负责人；
3. `open` 条目必须有出口——`progress` / `round_notes` 只是历史叙述，**不算**出口；
4. `open` 条目必须有证据锚（含 `progress[].evidence`）；
5. `evidence_ids` 若存在必须是 `eNNN` 数组，且每个都在 `evidence-index.json` 里真实存在。

**开发中撞到自己的两个假绿**（都已留成用例钉住）：通用「`progress` 非空即算填了」会让缺 `owner` 的条目在 owner
检查上通过（R-17 的 `progress[0].evidence` 正好触发），故 `progress` 兜底只用于证据检查；兜底函数写了却没接进
证据分支，R-31 这类「只有 `progress[].evidence`」的条目会被误判缺失。

**补齐的 8 条**（只加字段，不删原文）：R-15 / R-18 / R-20 / R-21 owner→P05（知识供给与检索证据），R-17 owner→P04
（保留策略落在 `data_store` 档案存储层），R-21 补 `next_action`（按 e212：简单加权已否掉，改「稠密仅扩池」或换重排器，
须 dev 调参 + 未见年验证），R-P08-1 补 `evidence_ids`（e105 / e118 / e133 / e136），R-P09-1 补 `clear_when` + e105，
R-P11-4 补 e82。R-31 靠 `progress[].evidence=e446` 直接通过。

**顺带发现的文档勘误**：R-P11-4 的散文引用 `e84`，现行台账里没有这个编号（e82→e83→e85）。补引用时只登记 e82，
散文原文保留，悬空编号记在这里——`check_residues.py` 只扫结构化字段里的引用，所以台账门没报。

```powershell
.venv\Scripts\python.exe -X utf8 scripts/check_residue_accountability.py
# residues=57 open=21 flagged=0
# RESULT: PASS
```

修前状态用「现行登记表删除本轮新增字段」重建后跑同一门：`residues=57 open=21 flagged=10`，
见 `evidence/e449-raw/before-fix-flagged.txt`（文件头写明是重建，不是原始字节快照）。门已加入
`run_gate_battery.py`（第 24 门）。

**边界**：本门只判「四件事各有落点」，**不判**问题是否已解决、出口是否合理、负责人是否真会做——那是审核方与用户的判断。
补字段也没有让任何一条变「已解决」：open 仍 21 条。

## 67. 已登记脚本 / JSON 的具名修订（e449，2026-11-19）

§65 的 `refresh_rolling_hashes.py` 只覆盖本目录 11 份滚动 Markdown。脚本与 JSON 也被多轮条目登记
（`run_gate_battery.py` 13 条、`residue-registry.json` 13 条），一改就同时失效 26 个登记对象。手工改 26 处容易漏字段，
故新增 `scripts/revise_artifact_hashes.py`：

- 对每个 `--path` 找全部登记条目，磁盘 sha 与登记值相同 → 跳过（幂等，可重复跑）；
- 不同 → 追加 `revisions[{sha256_previous, sha256_current, bytes_previous, bytes_current, registered_by, round, at, reason}]`，
  并把该 artifact 的 `sha256` / `bytes` 改成现状；
- 台账里没人登记过该路径 → **拒绝**（新文件应进新条目的 `artifacts`，不是修订）；
- 默认 dry-run，`--apply` 落盘，`--receipt` 出 JSON 收据。

链连续性按 `check_revision_chains.py` 的口径：新边的 `prev` 取条目当前 `sha256`，也就是上一条修订的 `cur`。

用例 `tests/test_revise_artifact_hashes.py`（9 passed）里有一条专门钉住「`plan()` 之后 `apply()` 必须真的落盘」：第一版 `apply()` 把 `plan()` 解析出的 artifact 字典直接改，又自己重新解析了一遍台账，改的是另一份对象——dry-run 输出完全正常，磁盘上 `sha256` 一个字没变。这种 bug 只在「跑完门还红」时才暴露。
现场 `paths=2 changes=26`：`scripts/run_gate_battery.py` 13 条 → `900cf8b8…`（6385 B）、
`residue-registry.json` 13 条 → `621eb29c…`（101895 B）。

## 68. 门存在但从未被跑：电池的覆盖漏口（e450，2026-11-19）

发现：`scripts/check_*.py` 共 27 个，而 `run_gate_battery.py` 的 `GATES` 只有 24 条。
`check_citation_integrity.py`、`check_secret_leaks.py`、`check_secret_history.py` 三个门
从创建起就没有被任何一轮电池覆盖过——电池只固定列表，没人比较「磁盘上有什么」与
「列表里写了什么」，于是新增门默认不跑，而「gate battery: PASS」照旧成立。

实测代价（真跑一遍才知道哪些能进每轮）：

- `check_citation_integrity.py`：0.97 s，11,310 条规则、`literal_missing=0`、章级解析 97.2% → 够快。
- `check_secret_history.py`：19.89 s，13,229 对象 / 7,243 unique blob / 7,057 文本扫描 / 0 处泄漏 → 够快。
- `check_secret_leaks.py`：170.53 s，4,787 文件 / 0 处泄漏 → 不进每轮，但必须显式声明。

处置：

1. `GATES` 增加 `check_citation_integrity.py` 与 `check_secret_history.py`（26 门）。
2. 新增 `SLOW_GATES`（`check_secret_leaks.py`，`SLOW_REASONS` 写明 170s/4787 文件）与 `--include-slow`；
   默认跳过的门在输出里逐条声明，不再静默。
3. 新增 `undeclared_gates()`：磁盘上的 `check_*.py` 既不在 `GATES` 也不在 `SLOW_GATES` 就整体 FAIL，
   输出 `check_* 覆盖：27 门已声明 / 未声明 N 个`。

第二处假绿：`check_citation_integrity.py` 只打印 `TOTAL ... -> PASS`，没有 `RESULT:` 行；
电池按 `RESULT:` 归类，第一次接入时判 `没有 RESULT 行（rc=0）—— 无法判断，不能算通过`。
已补 `RESULT: PASS|FAIL (literal_missing N 条 / rules M 条)`，
`tests/test_check_citation_integrity_levels.py` 用 PASS/FAIL 两个分支钉住（6 passed）。

现场：`gate battery: 24 pass / 2 known-fail / 26 total`，覆盖 `27 门已声明 / 未声明 0 个`，
未纳入本轮的只有 `check_secret_leaks.py` 且在输出里逐条声明。

边界：覆盖守卫只保证「每个门被声明过」，不保证门守的东西是对的；`check_secret_leaks.py`
仍须在每次提交/推送前手跑一次（`--include-slow` 或单独调），因为 170 s 不适合每轮。
## 69. Q/S 场景表的完整性与 Q 行漏检（e451，2026-11-19）

两件事，都是「表在、检查没覆盖全」：

1. **Q 行整批漏检**：`scripts/check_ledger_consistency.py` 的 `check_quality_gates()` 用
   `^\|\s*(Q\d|S\d+)\s*\|` 取行，而 `quality-gates.md` 里 Q 行首格是「Q1 排盘正确性」这种
   编号+名称，于是 18 行里只检查了 10 条 S 行，**8 条 Q 行从来没被「已验证须引证据」规则看过**。
   改成 `^\|\s*(Q\d|S\d+)(?=\s|\|)` 后重扫 18 行、0 条真违规（安全放宽），
   并加 `test_quality_row_with_name_is_not_skipped` 钉住。
2. **没有门检查「场景表是否齐全」**：Q1–Q8 / S1–S10 是 goal §6 的质量门与稳定性义务，
   表里漏一条没人发现。新增 `scripts/check_qs_scenarios.py`：`quality-gates.md` 必须每个编号至少一行；
   `stability-obligation-assertion-map.md` 必须 S1–S10 汇总行齐全、每个 S 至少一条明细行、
   汇总行重复要报。已接入电池（27 门，`check_*` 覆盖 28 声明 / 0 未声明）。

边界：门只证明「表里有这一条」，不判断该条内容是否达标；达标仍靠 Q/S 各自证据与裁定。

## 70. 自伤事故：截断编辑删掉 8 个既有用例并重建（e451，2026-11-19）

给 `tests/test_verify_quickstart_flow.py`（**未被 git 跟踪**，`git status` = `??`）加 auth stub 时，
我用 `text[:index(标记)]` 把自己刚追加的一条坏用例「截掉」，但该用例记在文件尾部用例组之后，
于是它后面的 8 个既有用例被一并删除：

- `test_as_list_normalizes_shapes`
- `test_current_documented_endpoints_have_planned_actions`
- `test_documented_endpoints_are_all_exercised`
- `test_endpoint_obligation_uses_observed_successful_requests`
- `test_endpoint_regex_extracts_method_and_path`
- `test_gap_detection_reports_missing_endpoint`
- `test_invalid_chart_list_is_never_empty_success`（6 个参数）
- `test_script_covers_core_documented_flows`

**为什么救不回来**：文件未被跟踪（`git log --all --` 为空）、唯一副本 `tests/__pycache__/*.pyc`
被同一次 pytest 覆盖（mtime = 删除后那次运行）、`git fsck --lost-found --dangling` 里搜不到该内容。

**恢复方式**：按 `.pytest_cache/v/cache/nodeids` 里的 25 个用例名逐个重建，断言按可读源码重写：
正则抽取、`doc_script_gaps()` 报告、`documented_endpoints() ⊆ EXERCISED`（fresh import，不受 fixture
的打桩影响）、核心流程清单、`_as_list()` 的 6 个反例、观测请求归一化到模板。当前 `24 passed`。
**重建版不是原字节，断言强度无法自证与原版等价**——已登记残留 R-32 等独立复核。

教训（已可执行）：对未跟踪文件做「截断到某处」的编辑必须先把全文备份或用 `git add -N` 纳入索引；
删除类操作只用精确的 `old_string` 替换，不用 `index()` 切片。

## 71. 文档-契约不一致：auth 三端点未进快速启动流（e451，2026-11-19）

全量套件首跑（现行工作树）**5 failed / 3,884 passed / 13 skipped / 7 deselected / 2 xfailed**，
其中 4 条是 `tests/test_phase8_marriage_capability.py`（R-04/R-05，等 C 类裁定），第 5 条是新的：

```
tests/test_verify_quickstart_flow.py::test_current_documented_endpoints_have_planned_actions
assert flow.documented_endpoints() <= set(flow.EXERCISED)
Extra items: ('POST','/api/auth/logout') ('GET','/api/auth/status') ('POST','/api/auth/login')
```

根因不是代码坏，是**硬契约被新文档触发**：`scripts/verify_quickstart_flow.py` 的
`documented_endpoints()` 扫 `docs/user/*.md` 里所有反引号 `METHOD /api/...` 子句，要求它们都在
`EXERCISED` 里「真被调用」。e378（2026-11-09）实现同源登录后，`docs/user/known-limitations.md:62`
写上了三个 auth 端点，`EXERCISED` 没同步。

处置（让契约继续硬，不写白名单）：flow 增 `with_headers()` 与 `_auth_flow()`，服务仍以
`BAZI_API_KEY=<随机>` 启动，逐步真跑：匿名 `GET /api/auth/status`（`auth_required=true`、
`authenticated=false`）→ 错 key `POST /api/auth/login` 401 → 正确 key 200 且 `Set-Cookie` 含
`HttpOnly` → 只带 cookie 的 `status`（`authenticated=true`）与 `GET /api/charts` 200 →
`POST /api/auth/logout` 200 → **旧 cookie 再取 charts 必须 401**（撤销可验证）。
`EXERCISED` 增三条。测试侧 stub 同步实现三端点，并加 `logout_noop` 故障参数：
会话不真撤销必须被抓。

复跑：`scripts/verify_quickstart_flow.py` RESULT PASS；`tests/test_verify_quickstart_flow.py` 24 passed；
全量套件 6 failed, 3897 passed, 13 skipped, 7 deselected, 2 xfailed, 2 warnings in 802.78s (0:13:22)（4 条 phase8 等 C 类裁定，2 条 sanming 为偶发，见 §72）。

边界：只证明本机源码路径的会话签发/使用/撤销；r126 载荷未含该修复，R-27 仍 open；
`stream=true` 验收形状仍等 F 类裁定。

## 72. 偶发：全量运行下 sanming 快照发布的 `os.replace` 被拒（e451，2026-11-19）

现行工作树全量套件第二次运行（6 failed, 3897 passed, 13 skipped, 7 deselected, 2 xfailed, 2 warnings in 802.78s (0:13:22)）里，`tests/test_fetch_sanming_chapters.py` 多出 2 条失败：

```
PermissionError: [WinError 5] 拒绝访问。: '...	est_restore_requires_exact_me0ormal\.staging'
  -> '...ormal\source_snapshotsŬ1dcc2...'
scriptsetch_sanming_chapters.py:118
```

即 `build_and_publish_snapshot()` 用 `os.replace(staging, target)` 原子发布快照目录时被拒。
单独跑该文件 `14 passed in 0.57s`（`evidence/e451-raw/sanming-isolated.txt`），所以不是确定性缺陷：
最可能是全量运行时目录里已有句柄（前序用例/扫描器/AV 实时扫描）导致的 Windows 目录改名竞争。

处置：本轮**不改产品脚本**（加有界重试或 `shutil.move` 回退都是行为改动，属 E 类裁定范围），
登记残留 R-33，附「全量失败 + 单独通过」两份证据。若立项，最小修法是
`for attempt in range(5): try: os.replace(...); break except PermissionError: time.sleep(0.1)`，
且保持「目标已存在但 manifest 漂移必须拒绝」的既有语义。

边界：这不影响「快照内容正确性」，只影响发布动作在并发/扫描下的成功率；S10 稳定性证据里应把这两种运行形态分开记。

## 73. Q/S 判据行点名的测试位置（e452，2026-11-19）

`quality-gates.md` 的 Q1–Q8 行与 `stability-evidence-map.md` 的 S1–S10 行用
`tests/<file>.py`、`tests/<file>.py:LINE`、`tests/<file>.py::node` 支撑「已验证/已覆盖」。此前没有任何门看这些位置：

- `check_ledger_consistency.py` 只要求 Q/S 行标「已验证」时必须引一个**台账证据 id**；
- `check_qs_evidence_index.py` 只核 eNNN 是否在台账、`evidence/…` 路径是否存在；
- `check_stability_map.py` 只核**S 义务映射表**的 `tests/…` 断言位置。

于是文件改名、用例删除、行号漂走后，那一行「已验证」照旧成立。新增
`scripts/check_quality_gate_citations.py`（第 28 道门）补这一格：

1. 引用的 `tests/…py` 必须存在；
2. `:LINE`（含 `:580/649/1193/1206` 这种一行多段分组）必须在文件行数内，且**落在某个
   `def test_*` / `class Test*` 之内**——比 `check_stability_map.py` 的「不超文件长度」更严，
   import、常量与 helper 上的行号不再算数；
3. `::node` 必须出现在该文件 `pytest --collect-only` 的结果里（`--no-collect` 只做静态核）。

现场：`sources=2 citations=24 files=22 lines=4 nodes=1` → `RESULT: PASS`（Q1 的
`test_mcp_paipan_rejects_out_of_domain_year`、Q7 的 `tests/test_phase8_marriage_capability.py:580/649/1193/1206`
四段失败行全部落在被测函数体内）。自造反例 11 条（文件缺失、行号越界、行号落在 helper/import、
用例改名、多行组含坏段、`--no-collect` 跳过 collect、`main` 两种退出码）全绿。

首版正则 `(?::(\d+)|::node)` 只吃掉多行组的第一段（`lines=1`），已改为
`(?::(\d+(?:/\d+)*)|::node)` 并按 `/` 拆分逐段校验。

边界：本门只证「引用可解析到真实测试」，**不核 prose 里的运行数字**（如 Q7「4 failed」、
Q4「16 用例」仍是叙述，需要时用对应证据或复跑），也不复跑用例证明判据成立——判据达标仍由
Q/S 证据与裁定决定。

## 74. known-fail 不能等于「怎么坏都算合格」（e453，2026-11-19）

`run_gate_battery.py` 对 known-fail 的判据原本只有两条：退出码非 0、输出以 `RESULT: FAIL` 开头。
这意味着**失败原因换了件也照样「按设计 FAIL」**——`check_revision_chains.py` 若真出现一条新的
不连续链、`check_build_preflight.py` 若因别的条件失败，电池都会不动声色地算合格。

收紧三处：

1. `KNOWN_FAIL_SYMPTOMS` 给每个 known-fail 门声明症状子串，输出里**一条都不出现**即 FAIL
   （「该门的失败原因已不是当初裁定的那件，须重新裁定」）；没有声明症状也 FAIL。
2. `known-fail:` 后必须写明残留号或一句话原因，空即 FAIL。
3. 形如 `known-fail:R-30` 的残留号必须在 `residue-registry.json` 里仍是 `open`；已关闭或查无此条即 FAIL。

现场症状（2026-11-19）：`check_build_preflight.py` 命中「需 --authorization-ref」（输出目录
5,677 文件 / 874,495,340 B）；`check_revision_chains.py` 命中「不连续」（2 条，README 记 R-30）。
电池输出因此从 `按设计 FAIL（R-30）` 变成 `按设计 FAIL（R-30；命中症状「不连续」）`——**哪个症状
支撑了这个「合格」必须写在证据里**。`tests/test_gate_battery.py` 20 passed（新增症状漂移、未声明
症状、残留已关闭、残留号为空四条反例）。

边界：症状是子串匹配，只证「失败的样子没变」，不证根因；症状措辞被改写会让电池 FAIL 并逼重新
裁定——这是有意的，宁可吵一次也不要让 known-fail 变成静音区。

## 75. 两份文档的逐项状态从来没人对过（e454，2026-11-19）

`check_goal11_requirements.py` 只核对「goal 的 11 句要求」与清单**文字**逐项相同，
`check_delivery_checklist.py` 与 `check_goal11_matrix.py` 各自核**自己那份**文档的行数、编号与路径。
没有人比较两份文档给同一项写下的状态——于是：

    matrix    第 1 项「部分（本机闭环）」   checklist 第 1 项「已有」
    matrix    第 10 项「已具备」            checklist 第 10 项「部分」

两份各自都算出 **4 / 6 / 1**，合计还能对上，因为**换了哪几项凑成 4**。合计一致不是逐项一致，
而「已有 4 / 部分 6 / 缺失 1」这个派生目标是 e443 明确要的——只对合计就等于只核了它的一半。

新增 `scripts/check_goal11_status_consistency.py`（第 29 道门）：

1. 两份文档都必须有 1..11 的行（缺行、重号、词表外状态即 FAIL）；状态按口径归一
   （`已具备`/`已有` → 已有，`缺`/`缺失` → 缺失，`部分（…）` 的括注不参与判定）；
2. 同一编号在两份文档里的归一值必须相同；
3. 分歧不是一律 FAIL 也不是一律放过：每条必须在 `goal11-status-divergences.md` 里具名
   （哪一项、两边各是什么、归属哪条残留），且该残留必须仍 open；**未声明的新分歧** FAIL，
   **已改到一致却还留着的旧声明**也 FAIL；
4. 正文里写死的合计（如「已有 4 / 部分 6 / 缺失 1」）必须等于逐行统计——只扫非表格行，
   因为第 3 项正文里的「F1–F11 已有 2 / 部分 8 / 缺失 1」说的是**别的矩阵**（这条是我第一版
   把整份文档都扫进去时误报出来的）。

现场：`matrix=4/6/1 checklist=4/6/1 divergent=2 declared=2`，两条分歧登记为 **R-34**（待裁定
口径：第 1 项按「实体存在」还是「可交付」判？第 10 项在 23 条残留未关时能否算「已具备」？）。
`tests/test_check_goal11_status_consistency.py` 22 passed（同合计不同项、未声明新分歧、
陈旧声明、残留已关、别的编号表不被误吃、合计与行不符、退出码两支）。

边界：本门只做一致性，不判断某项到底该是哪个状态——状态本身归裁定；`goal11-status-divergences.md`
只登记分歧，不替裁定下结论。

## 76. 待裁定请求里的数字也是手写的（e455，2026-11-19）

`adjudication-request-*.md` 第 1 节那张表是**裁定方唯一的现状口径**——用户照着它决定批不批。
表里的 entries、残留/open、链接、构建身份、全量基线、电池门数、最近工程轮全是手写的，
于是它停在 entries 442 / 残留 57 / open 21 / 电池 23 门 / 最近工程轮 e447，
而现场已经是 449 / 60 / 24 / 29 门 / e454，差了一整批登记。

这不是笔误，是结构性缺陷：**给决定用的那份文件，恰好没有门看**。

新增 `scripts/check_adjudication_request_facts.py`（第 30 道门）：

1. 取 `adjudication-request-*.md` 里文件名最大的那份（日期编码）作为现行口径——顺手保证
   「现行请求文件存在且唯一最新」，删掉它不会让门静默通过；
2. 第 1 节五行必须都在（台账 / 交付构建 / 全量基线 / 门禁电池 / 最近工程轮）——**删行比写错更隐蔽**；
3. 逐行从机读来源复算：台账数字走状态块的 `actual_state()`；构建号与载荷 sha 前缀走
   `release-manifest.json`；全量基线走 `fullsuite-baseline.json` 指向的收据，**逐项比**
   （文档只写它关心的几项，机读状态多出的 `0 errors` 不算漂移；但缺 `passed`/`failed` 一定报）；
   电池门数与 pass/known-fail 数**静态**推导自 `run_gate_battery.GATES`（不实跑电池，
   实跑结果另存 `evidence/<轮次>-raw/gate-battery.txt`）；最近工程轮取台账最后一条 id。

现场修了 6 处漂移后 `RESULT: PASS`；`tests/test_check_adjudication_request_facts.py` 21 passed
（缺行、entries/残留/链接各自漂移、构建号漂移、载荷前缀漂移、基线字段级不符、基线漏写 failed、
基线写了机读状态没有的项、电池门数/pass/known-fail 各自漂移、无请求文件、陈旧夹具、真实仓库）。

边界：本门只证明「裁定方看到的是现状」，**不证明该批准或该拒绝**，也不证明批准后的效果；
它也管不到第 2 节的论证质量——那一节仍需人工审。首次运行即抓到「电池 23 门」这类
**已过期四轮**的数字，正是本门存在的理由。

## 77. 状态写入收据从没被读过（e456，2026-11-19）

`check_doc_state_claims.py --write` 每改写一次 `final-acceptance-readiness.md` 的机器状态块，
就在 `state-write-receipts/<uuid>/` 留下 `prepared.json` + `written.json`，状态写着
`WRITTEN_PENDING_SHA_REGISTRATION_AND_VERIFICATION`——「已写，待登记与核验」。

**没有任何门读过这些收据**。于是 154 次写入的「待登记」从没被核对过：写进去的哈希有没有
进台账、最后一次写入是不是就是磁盘上那份文件、有没有哪次写入谁也没看见——全靠人记得。
这跟 §76 是同一类病：**留了凭证，但没人验证凭证**。

新增 `scripts/check_state_write_receipts.py`（第 31 道门）：

1. 每份收据的 `prepared.json` / `written.json` 必须在、状态词与 sha 形状合口径；
2. `final_acceptance` 必须为 `false`——收据不许自称最终验收；
3. `after_sha256` 必须落得了地：等于当前文件哈希、出现在台账该路径的登记/修订里、
   或等于另一份收据的 `before_sha256`（后续写入把它推走了）。落不了地即 FAIL；
4. **最后一份收据的 `after_sha256` 必须等于磁盘上那份文件的当前哈希**——否则磁盘上的状态块
   不是任何一次被记录过的写入产生的；
5. 输入快照不得缺项：`evidence-index-watermark.json` 是后加的第 6 个输入，前 25 份缺它属历史事实，
   **第 26 份起再缺就是新的漏快照**，FAIL。

现场：`receipts=154 noop=30 legacy_without_watermark=25 orphan_after=0 latest_matches_disk=True`。
空写（before == after，30 份）不判违规、只计数——它不伪造任何东西，只是浪费一份收据。

边界：本门核「写了什么、有没有被看见」，**不**核写进去的数字对不对（那是
`check_doc_state_claims.py`），也不核交付是否可接受。

## 78. 被引用的证据从来没有哈希（e457，2026-11-19）

台账门只核它**登记过**的路径：登记过的必须 bytes 与 sha 对得上。但文档还会**引用**台账没登记的
`evidence/...` 文件——这类引用没有任何根：文件可以被改、被截断、被替换，而所有门照旧全绿，
因为压根没有一份记录下来的哈希可以比对。

为此新增 `scripts/check_evidence_citations.py`（第 32 道门）：

1. 只看**活的滚动文档**（13 份：runbook / decisions / status / adjudication-index / quality-gates /
   readiness / matrix / checklist / f1-f11 / r27 / q2 / 请求 / 分歧声明）。历史评审日志里那些
   `--json-out evidence/...` 命令示例与 `gate-battery.*` 通配符是冻结文本，不算「声称文件存在」。
2. 引用 = `evidence/...` 且带文件扩展名。
3. **存在的文件必须已在台账登记**；不存在的引用只计数并列出（`unresolved`），不判失败——命令示例
   与通配符本来就指向未来/目录。

现场：`live_docs=13 citations=295 unregistered=30 unresolved=27` → **FAIL**，28 个文件（30 处引用）
从未登记过哈希，例如 `evidence/e12-chat-archive-suite.txt`、`evidence/e76-full-suite-v4.log`、
`evidence/e88-golden-provenance.json`、`evidence/p08-version-list.png`。

处置：把这 28 个文件登记进来（e457），并在登记里写明**边界**——这是「从此不再漂移」的锚，
不是「当时就是这样」的证明。补登记与产出之间有几十天，若期间被改过，本次登记看不出来。
为此开 **R-35**（declare gap，open）：独立审核要么接受这个锚，要么按被引用处的结论重新产出。

`unresolved` 的 27 条留在输出里可见，不进失败集：其中绝大多数是 e72 之前正文里的命令示例与
`evidence/e136`、`evidence/e272-acceptance-verification-runbook.json` 这类被正文当作「应该存在的产物」
写下的路径——后者是**文档虚构了产物**，属另一类病（`check_adjudication_request_facts` 只管第 1 节），
本轮只列不判，避免把冻结历史文本当成今天的承诺。

## 79. 收据门证明不了闭环：五处加固与 R-34 结案（e458，2026-11-19）

e458 裁定原文（`2026-11-19-codex-e456-adjudication.md`）认可三件事：12 passed / 7.73 s 独立复跑、
e456 登记的 15 份文件身份一致、156 份收据的 `before.bin` 与声明哈希全部匹配；**但**同时指出：
收据门当前能证明的只是「写入前后字节自洽」，证明不了「这次写入确实落了台账」——中间那一步可以被空写、
被别的收据、被更早的快照、被另一份台账冒充。据此批准五处定向加固，本轮全部落地：

1. **历史缺项只按具名 UUID 放行**。`LEGACY_MISSING_WATERMARK` 由「任何早于某个时间点的收据」收窄成
   实测出的 25 个具体 UUID，且只允许缺 `evidence-index-watermark.json` 一项；其余缺项一律 FAIL。
   早先按时间放宽，等于「越老越可信」，而老收据恰恰是最没有哈希锚的那批。
2. **两阶段一致**。`prepared.json` 与 `written.json` 都必须存在且是对象；两份 `final_acceptance`
   必须**严格为 false**（以前只判「不是 true」，`null`/缺失都能混过去）；两阶段 `sources` 必须相等，
   且与 `before`/`after` 互核。
3. **真读字节**。`before.bin` 必须存在、字节的 sha256 必须等于 `before_sha256`；`candidate.bin`
   缺失属正常（只有两阶段流程才写）。
4. **后继佐证只认可确认衔接**。判定后继的规则从「mtime 更晚」改为「另一份收据的 `before` 恰好等于
   我的 `after`」，且自身、更早、无关空写的 before 都不算；无法确认先后的一律进 `unlanded` 桶，
   不许拿 mtime 讲故事。
5. **台账必须读同一个 root**。`registered_hashes(root, path)` 里台账路径取自传入的 root，不再用
   进程级 `ROOT`；路径 `\`→`/` 归一；旧式 `sha256` 映射只有在**独占单键**时才认对应的
   `sha256_revisions`，多键映射一律判归属不明。

报告也从「一律 PASS/FAIL」改成四个桶：`registered`（台账已登记）、`successor`（有后继原像佐证）、
`disk`（现盘匹配）、`unlanded`（无法落地），外加 `interrupted`（`prepared` 已写、`written` 缺失的
中断现场）单列待核——中断现场以前会被算作「成功」。

现场：`receipts=156 noop=30 legacy_without_watermark=25 interrupted=0`，
`landing: registered=146 successor=10 disk=0 unlanded=0 latest_matches_disk=True`。10 份后继佐证与
e458 复核时「10 份 after 未直接匹配台账」的数字对得上，说明这份门现在能自己说出差额来自哪里。

**边界（必须一起读）**：收据门仍只校验「状态块写入」这一条链路的状态机；它不校验状态块里写的
数字是否正确（那是 `check_doc_state_claims.py` 的活），也不覆盖 `--apply` 之外的任何写入路径。

**R-34 结案**。裁定认为第 1 项原要求是「安装产物及 SHA-256」，只判断交付件实体与身份，签名、默认安装、
干净机、发布授权各有各的条件核查，因此裁为「已有」；第 10 项原要求是「全部问题处理结论」，仍有未形成
结论或回执的事项，裁为「部分」。两份现行表已同步（矩阵用自身词表写作「已具备」，
`check_goal11_matrix.py` 只认 `已具备/部分/缺`），`goal11-status-divergences.md` 的两条分歧按记录撤销，
撤销前原文快照存 `evidence/e458-raw/goal11-status-divergences-before.md`，registry 中 R-34 置为
`resolved`（`resolved_by: e458`）。

**两次全量套件运行列为历史执行记录**。裁定第 2 条要求：e451 的两跑（`evidence/e451-raw/fullsuite.txt`
5 failed / 3,884 passed；`fullsuite-after-auth.txt` 6 failed / 3,897 passed）在台账内按「历史执行记录」
对待——它们没有可引用的常设授权来源，属**执行偏离**（在未取得 B 类/数据类授权前自行扩大了验证范围），
本轮在此明确登记，仍保留其失效：基线继续采用 e323，不使用 e451 的口径做任何「通过」声明。

**仍未授权**：提交/推送、付费诊断批（USD 8）、被跟踪数据的再冻结修改、Q2 阈值（Q4/Q6）、
r126→r128 发布身份切换；发布签名与干净 Windows 仍由外部补。整体 **NOT_ACCEPTED**。
## 80. R-31 归属校验落地（e459，2026-11-19）

e458 裁定 §3-E 批准 R-31 最小修复：按「本次分析所属命盘」拒绝无关档案，同盘合法反馈与「档案不存在」的原行为不动。

**改动**（`api_server.api_save_feedback`，十余行）：先取 `analysis = data_store.get_analysis(analysis_id)`（不再只做真值判断），
再取档案；档案存在性 404 之后，要求 `archive.get("chart_id") == analysis.get("chart_id")`，不符 409 且不落库；
档案行缺 `chart_id` 同样 409（归属无法验证）。无 `archive_id` 的反馈路径完全不变。

**「可验证版本」的口径**：本端点不新增 schema。版本身份由档案自带 `analysis_archives.chart_version` 提供，
且现在档案必须与本分析同盘，`archive_id → (chart_id, chart_version)` 可逐项核对；`analyses` 表本身没有版本列，
所以「分析当时是哪一版命盘」无法在本端点对表——这一点如实记在此处，若裁定方要求按分析版本再卡一层，需先加列（产品 schema 变更）。

**验证**：`tests/test_f11_feedback_archive_scope.py` 的 strict xfail 摘除转正例，文件 **4 passed**
（同盘接受并落库、档案不存在 404、跨盘 409 且 `saved == []`、档案缺 chart_id 409）；
`tests/test_f1_f11_f7.py` / `tests/test_clients_api.py` 合并跑 **11 passed / 1 skipped**（PDF 依赖缺失）。
另按裁定要求做**隔离库 + 真实 HTTP** 复核（`evidence/e459-raw/r31-flow.txt`，脚本 `.tmp/e459_r31_flow.py` 未登记）：
临时目录独立 `BAZI_DB_PATH` → 两条命盘、A 盘分析、A/B 各一条 published 档案 → 起真实 `uvicorn api_server:app`
→ 跨盘 409（`{"detail":"Archive belongs to a different chart"}`）、同盘 200、缺档 404，
直接读 sqlite `feedback` 表**只有 1 行**且 `archive_id=archive-a`，错绑未入库。

**边界**：只堵「档案归属」这一条路径。档案状态（candidate/published）仍未在反馈处校验；`data_store.save_feedback`
本身也不校验归属（本修复在 API 交界处，其他直调该函数的路径没有此保证）。整体仍 NOT_ACCEPTED。

## 81. R-33：sanming 目录改名偶发 WinError 5 的定向修（e460，2026-11-19）

**现场**：e451 第二次全量套件里 `tests/test_fetch_sanming_chapters.py` 两条失败在 `scripts/fetch_sanming_chapters.py` 的 `os.replace(staging, target)`（把 `.staging` 目录改名为 `source_snapshots/<snapshot_sha>`）。同一份代码单独跑该文件 14 passed、首次全量也未失败 → 非确定性。

**为什么不是数据问题**：内容与哈希闭环（extracted/pointer/manifest/archive 四层校验）全部发生在改名之前，改名失败时 staging 还在且未被引用；失败形态是 Windows 上目录成员仍被别的进程持有句柄（索引器/AV/前序用例残留句柄），不是字节不一致。

**修法**：新增 `_publish_dir(src, dst, attempts=6, delay=0.05)`——有界重试 `os.replace`，仅捕 `PermissionError`，退避递增；重试耗尽时**不清理 staging**，直接抛原始 `PermissionError` 并在消息里点名现场路径。**未**采用 `shutil.move` 回退（会变成复制 + 半发布态，正是 e458 §3 边界禁止的），也未改「目标已存在但 manifest 漂移必须拒绝」的语义（那段在改名之前，未触碰）。

**验证**：新增 `tests/test_sanming_publish_retry.py` 3 passed——①注入两次瞬态 `PermissionError` 后第三次真的改名成功（`calls["dir"]==3`）且不残留 staging；②一直锁死时抛错且 staging 与 `extracted/` 仍在、`source_snapshots/` 为空（现场保留）；③`attempts=4` 时只睡 3 次且退避为 `[0.01,0.02,0.03]`（不是固定间隔空转）。相关四个文件 40 passed；原两条失败用例连跑 3 次均 2 passed。

**边界**：复现是**注入式**（人为让 `os.replace` 抛 `PermissionError`），证明的是「这种失败会被重试吸收、耗尽时留现场」，**不证明**真实机器上的目录竞争已消失。R-33 仍 open，`clear_when` 为「连续 3 次全量套件里该文件 0 失败并留证」。

## 82. R-32：8 个被删用例的逐项复核表（e460，2026-11-19）

**产物**：`r32-reconstructed-tests-review.md`——把 8 个原节点名逐条对到现在的节点（含参数化形态）、被测代码位置（如 `_as_list()` 在 `scripts/verify_quickstart_flow.py:88-95`）、真实义务、正例与负例。

**表里写死的三件事**：①现在该文件 `--collect-only` 是 24 nodes，8 个原节点名都有对应；②每条约束都能追到被测脚本的具体位置，不是凭空造断言；③**不能**证明重建版与原版断言逐字等价——原注释、变量名、断言顺序、是否还有第七条断言都无从恢复，`test_invalid_chart_list_is_never_empty_success` 的参数 id 还是 pytest 的 `bad1…bad5` 索引名而非语义名。

**所以 R-32 不因本表关闭**，只是从「8 个用例没了」收窄成「重建版断言强度待独立审核逐条确认」。审核方若要求原版等价，只有接受现状或从外部副本恢复两条路。

## 83. 离线 SSE 形态核验与候选绑定门（e461，2026-11-19）

**依据**：e458 §F —— 暂缓 r126→r128 身份切换，`stream=true` 先以产品实际 SSE 形态加隔离 stub 核验，绑定候选 SHA、登录后业务响应、事件/终止错误及发布/复用。

**做了什么**：`scripts/verify_sse_stream.py`（离线，进程内 ASGI）用 `api._stream_claude` 的 stub 走真实路由，24 项核验：

- **认证**：未认证 `GET /api/chat/stream` → 401 且模型调用 0 次；错 key 登录 401；正确 key 登录 200 且 `Set-Cookie` 含 `HttpOnly`；只带 cookie（不带 `Authorization`，网页真实形态）也能拿到 `text/event-stream`；登出后同一请求回到 401。
- **事件形状**：首帧是 `tool`，每帧 `data:` 都能 JSON 解析，`done` 恰好一次且是最后一帧。
- **发布**：首跑 `done.analysis_id` 与 `done.archive_id` 均非空、`reused=false`，模型只被调用 1 次。
- **复用**：同条件第二次 `reused=true`、`archive_id` 与首次相同、模型调用仍为 1 次（复用已发布档案，不再花预算）。
- **终止错误**：stub 在流中间抛 `RuntimeError` → 流内出现「⚠️ 生成中断，未发布结论」+ 降级文案，仍以 `done` 收尾；`done.archive_id` 为空即未发布；模型请求账本留下 1 条 `failed`；同一条件再次请求能正常发布（证明单飞登记已释放，S4 契约不因异常卡死）。
- **候选绑定**：收据记录 `api_server.py` 与 `claude_api.py` 的 sha256 及其组合值，当前为 `aa20964d85ee…`。

**新增第 33 道门** `scripts/check_sse_evidence_binding.py`：收据里的 `candidate_sha256` 必须等于按当前磁盘重算的值，否则 FAIL 并要求重跑；收据缺失也 FAIL（「未核验」不能算通过）；收据自报 `FAIL` 或 `outbound_network_calls != 0` 同样 FAIL。这样源码一改，旧 SSE 结论立刻作废，不会替旧代码背书。

**边界**：核验对象是路由/认证/事件/终止/发布复用形状，**不是**真实模型流的时延与内容；全程进程内 ASGI，出站网络 0 次、付费 0 USD；真实付费流式仍需另行执行授权，r126→r128 身份切换继续暂缓。

## 84. API 路由清单与覆盖缺口（e462，2026-11-19）

**为什么新增**：此前没有门回答「产品到底暴露了多少路由、各自被文档和快速启动流覆盖到什么程度」。已有两道门都只管一个方向——`check_quality_gate_citations.py` 保证「文档写的被跑到」，`check_evidence_citations.py` 保证「引用的证据有哈希」——于是代码里新增的路由可以既不写文档、也不进快速启动流，全部检查照旧绿。

**新产物** `api-route-inventory.md`：`api_server.py` 的 81 条路由（装饰器 + `app.api_route`，排除 FastAPI 自带 `/docs` `/redoc` `/openapi.json` `/docs/oauth2-redirect`）逐条列出状态：

- `documented` 9 条：`docs/user/*.md` 有反引号 `` `METHOD /api/…` `` 子句；
- `exercised` 10 条：在 `verify_quickstart_flow.EXERCISED` 里，被真实起服务的快速启动流调用过，但用户文档没写；
- `gap` 62 条：两者皆无——**当前没有任何一层证明它可用**。

**新门** `scripts/check_api_route_inventory.py`（第 34 道）：清单必须与代码**双向**一致（代码加了路由没进表 FAIL、表里留了已删除的路由 FAIL），每行状态必须等于当场从 `api_server.py` / `docs/user/*.md` / `EXERCISED` 重算的结果（写错 FAIL），汇总行 `- gap: N` 必须等于实际 gap 行数，同一路由不许写两行。`tests/test_check_api_route_inventory.py` 11 passed。

**这 62 条为什么不直接补齐**：里面混着三类——面向用户的业务接口（命盘、档案、事件、导出）、诊断/管理接口（`/api/metrics`、`/api/requests`、`/api/admin/*`）、早期兼容入口（`/api/analyze`、`/card`）。哪类该写进用户文档、哪类该扩进快速启动流真调用、哪类可以正式承认为内部接口，是交付范围裁定，执行方不单方面定；清单的职责是把规模与逐条名单摆出来（请求文件新增 G 项）。

**边界**：`exercised` 只证明「真的调过并断言状态码」，不证明字段语义正确；`documented` 只证明文档写了这条路径，不证明文档与实现一致；静态挂载与 MCP 工具面不在此表。

## 85. 交付源码身份锚（e463，2026-11-19）

**问题**：goal §11 判据 4 要求「证据绑定同一最终交付版本」，但源码侧此前**没有任何锚点**——`release-manifest.json` 的 `source_identity` 只有 HEAD、分支、dirty、被改文件名单与计数；工作树 dirty、`docs/acceptance/...` 整目录未跟踪，HEAD 与交付内容没有关系。更糟的是台账实测：`claude_api.py`、`bazi_calculator.py`、`data_store.py`、`archive_contract.py`、`report_to_pdf.py`、`analysis_conditions.py` 在 457 条条目里**从未登记过任何字节身份**（`api_server.py` 有 9 条、`desktop_app.py` 1 条、`mcp_server.py` 1 条、`analysis_validator.py` 3 条）。也就是说，排盘、PDF、档案契约、条件因子这些被判「已有/部分」的功能，其证据对应哪份源码，无法回答。

**产物**：`source-identity.json` —— 46 个产品面文件（git 跟踪的根目录 `*.py` 21 个、`static/**/*.js` 与 `templates/*.html` 21 个、`app.spec`、`requirements.txt`、`requirements-dev.txt`、`ruff.toml`）的 sha256 与字节数，外加按 `path\0sha` 排序合并的 `identity_sha256`（当前 `04ddfec97dc257ed…`）。生成用 `scripts/record_source_identity.py`（默认 dry-run，`--apply` 写入）。**不**包含 `scripts/`、`tests/`、`docs/`、`benchmark/`、`knowledge-base/`——测试与脚本不是交付软件本体，知识库另有冻结清单口径。

**门** `scripts/check_source_identity.py`（第 35 道）：记录文件集必须等于当前跟踪的产品面（新增未录 / 已删仍在 → FAIL）、每个文件 sha256 与字节数必须等于磁盘（改一个字节就 FAIL）、`identity_sha256` 必须等于按记录重算值（防手改单条）、`file_count` 必须与实际条目数一致。`tests/test_source_identity.py` 9 passed（含「任一文件改动都改变合并身份」）。

**为什么故意做得这么烦**：产品源码一动电池就红，直到有人显式重录身份**并在台账留下这一轮的条目**。这正是判据 4「新变更影响到已验收面时做对应复验」要求的行为——以前没有这道门时，改 357 行 `bazi_calculator.py` 也不会让任何门变红。

**边界**：本锚只证明「这几份字节就是当前交付源码」，不证明它们被测试过、也不证明测试通过；测试证据仍然要靠各门与被引用的测试文件。且它绑的是**工作树磁盘字节**，不是可复现构建——提交/推送未授权前，`identity_sha256` 只能作为时点身份。

## 86. 交付载荷与 release-manifest 的身份核对纳入电池（e464，2026-11-19）

**怎么发现的**：`scripts/verify_release_manifest.py` 是 P11 打包清单要求用户「构建后必须跑」的核对脚本，但它从创建起**没有被任何一轮电池执行**——`scripts/run_gate_battery.py` 的 `GATES` 里根本没有它。于是交付载荷可以任意漂移，而「电池全绿」照旧成立。

**现场 10 failure**（`evidence/e464-raw/release-manifest-verify.txt`）：

- 载荷早于运行时源码：`dist/XuanJiZi/XuanJiZi.exe` 构建于 2026-11-17 17:53:49，而 `api_server.py` 在 2026-11-19 15:58 被 e459（R-31 归属校验）改动——当前载荷不可能包含该修复；
- 身份不符：`release-manifest` 声明 payload 62,011,457 B / 658 文件 / `491734fa99c3d8…`（r126），磁盘实测 263,230,562 B / 5,677 文件 / `387544ca16e9…`（r128 候选构建产物）；
- payload 目录有清单外文件 5 个（`MSVCP140_1.dll`、`MSVCP140_ATOMIC_WAIT.dll`、`VCOMP140.DLL`、`aiohttp/_http_parser.cp314-win_amd64.pyd`、`aiohttp/_http_writer.cp314-win_amd64.pyd`），清单声明的 `VCRUNTIME140.dll`、`VCRUNTIME140_1.dll` 反而缺失。

**处置**：登记残留 **R-36**（open / high / P11 / `blocks_delivery: true`），把 `verify_release_manifest.py` 纳入电池并标 `known-fail:R-36`，同时给它声明症状 `("载荷早于运行时源码", "bundle.exe_sha256 与实测载荷不符")`——症状一变电池就 FAIL，逼重新裁定，而不是继续「按设计失败」。电池因此变成 **36 门 33 pass / 3 known-fail**。

**为什么不直接重建**：重建载荷、清理 `dist`、覆盖安装器都是发布动作；e443 §3 与 r135 裁定把「重建/覆盖」限定在具名授权的一次范围内（`-y` 也只是那一次的清理例外）。在拿到 F 项授权前，正确做法是把不一致摆到台面上，而不是悄悄重建出一份「看起来一致」的产物。

**边界**：`R-16` 是同一形态的旧实例（r66 构建早于 2026-10-31 的 flash-max 改动，已 resolved）；本例是 r128 候选构建覆盖 `dist/XuanJiZi` 之后的新实例，不能沿用旧结论。另外这一项也解释了为什么 §85 的源码身份锚必须存在——没有它，「载荷是否包含当前源码」连判断依据都没有。

## 87. 当前源码的全量套件（e464，2026-11-19 17:30 起，761.71 s）

**命令**：`.venv\Scripts\python.exe -m pytest tests/ -q -p no:randomly`（**没有**排除 `e2e`，因此 E2E 也真跑了尝试）。日志 `evidence/e464-raw/fullsuite.txt`。

**结果**：**4 failed / 4,024 passed / 13 skipped / 1 xfailed / 7 errors，761.71 s**。

- **4 failed 全部是 `tests/test_phase8_marriage_capability.py`**（`TestKbEquivalence::test_regeneration_deterministic`、`TestComputabilityProbe::test_double_run_byte_identical`、`TestReconcileSubtype::test_reconcile_subtype_passes`、`::test_reconcile_full_sections`）——即 R-04/R-05 那组，因为要修就得重建被跟踪数据，属 C 项待裁定；
- **7 errors 全部是 `tests/test_e2e.py`**，错误原文 `playwright._impl._errors.Error: BrowserType.launch: EPERM: operation not permitted, mkdtemp 'C:\Users\Administrator\AppData\Local\Temp\playwright-artifacts-XXXXXX'`——是本机临时目录权限导致的浏览器启动失败，不是产品缺陷，也不是用例断言失败；
- `R-33` 那两条 sanming `os.replace` WinError 5 **本轮没有复现**。这与 e460 的有界重试方向一致，但一次运行不构成 `clear_when` 要求的「连续 3 次全量 0 失败」，R-33 保持 open。

**与 pinned 基线的关系**：`fullsuite-baseline.json` 仍钉 e323（3216 passed / 4 failed，2026-11-04），本轮**没有**改钉——改钉属裁定口径。本节只是「当前源码跑出来的数字」，两者不可混用：pinned 是判据用的历史基线，本节是今天的一次现场快照。

## 88. E2E 那 7 个 error 是临时目录权限，不是产品失败（e465，2026-11-19）

**现象**：e464 的全量套件（`evidence/e464-raw/fullsuite.txt`）里 `tests/test_e2e.py` 整批 7 个 error，原文
`playwright._impl._errors.Error: BrowserType.launch: EPERM: operation not permitted, mkdtemp 'C:\Users\Administrator\AppData\Local\Temp\playwright-artifacts-XXXXXX'`。

**验证**：把 `TEMP` / `TMP` 指向仓库内可写目录（`.tmp/pwtemp`）后单跑 `pytest tests/test_e2e.py -q -p no:randomly` → **7 passed，23.72 s**（`evidence/e465-raw/e2e-with-temp.txt`）。（e466 勘误：本节原写 26.18 s，与归档日志的 23.72 s 不符，按裁定 §1 改正。）

**全量套件第二次**（同一环境变量，`evidence/e465-raw/fullsuite-with-temp.txt`）：**4 failed / 4,031 passed / 13 skipped / 1 xfailed / 0 errors，801.73 s**。4 failed 仍是 phase8 那组（R-04/R-05，等 C 项裁定），**errors 归零**——说明 E2E 本身是通的，之前那 7 个 error 完全是本机 `%TEMP%` 权限问题。

**结论与边界**：这条不是产品修复，是**测量前提**。执行全量套件（尤其含 e2e）前必须先把 `TEMP`/`TMP` 指到可写目录，否则会把环境问题记成产品缺陷。已写入 `AGENTS.md` §14 Project Learnings。另：`tests/test_fetch_sanming_chapters.py` 两条 WinError 5 连续第二次全量复跑未复现（R-33 记 2/3）。

## 89. `verify_*.py` 清单门 + 把 hiddenimports 闭包纳入电池（e465，2026-11-19）

**问题**：`scripts/` 下有 17 个 `verify_*.py`，而门禁电池此前只跑其中一个（`verify_release_manifest.py`，e464 才纳入）。其中 5 个脚本（`verify_spec_closure`、`verify_solar_terms_independent`、`verify_report_quality_gate`、`verify_final_anchor`、`verify_baziqa_stage1_gate`）在 `AGENTS.md` 与 runbook 里**一次都没被提到**——存在但没人跑、也没人知道该不该跑。这正是 `verify_release_manifest` 那种「脚本存在 ≠ 有人在跑它」的同一类漏洞。

**产物** `verify-scripts-inventory.md`：17 个脚本逐个归类——`battery` 2（`verify_release_manifest`、`verify_spec_closure`）/ `manual` 6（`verify_smoke`、`verify_ci`、`verify_runtime`、`verify_quickstart_flow`、`verify_sse_stream`、`verify_skill_sync`，都必须在 `AGENTS.md` §9 或 runbook 里被点名）/ `on-demand` 9（需候选载荷、安装器、节气内核、基准数据等输入，逐条写明要准备什么）。

**门** `scripts/check_verify_script_inventory.py`（第 36 道）：清单必须覆盖每一个 `verify_*.py`（双向一致）、归类只能是三词之一、`battery` 行必须真在 `GATES` 里、`manual` 行必须在文档里被点名、`on-demand` 行必须有实质说明、同一脚本不许写两行。`tests/test_check_verify_script_inventory.py` 10 passed。

**顺带纳入电池**：`verify_spec_closure.py`（PyInstaller `hiddenimports` 闭包：动态导入模块是否被 `app.spec` 声明、PDF 依赖是否被误排除）。它此前从未被自动化跑过，现场 `RESULT: PASS (0 problem(s))`、29 个 hiddenimports 与 PDF 依赖齐备；因缺 `RESULT:` 行先补上（电池只认 `RESULT:`，否则判「无法判断」）。

**边界**：清单只管「谁在跑、为什么不跑」，不管「跑过没有」；`on-demand` 不是「不重要」，是「需要外部输入才谈得上跑」。

## 90. e466 裁定的三项定向修正 + G(d) 首批三条读回路由（e466，2026-11-20）

**依据**：`2026-11-20-codex-e465-adjudication.md`（e466）§1–§4。整体仍 NOT_ACCEPTED。

### 90.1 §88 时长勘误

裁定 §1 指出 runbook 对同一份 `evidence/e465-raw/e2e-with-temp.txt` 引用的 **26.18 s** 与归档日志的 **23.72 s** 不符。已在本文件 §88 与 status 第 102 批改正为 **23.72 s**，并就地注明勘误依据；`AGENTS.md` 未写时长，无需同步。7 passed 的口径未变。

### 90.2 清单门改成静态读实际 `GATES`（`scripts/check_verify_script_inventory.py`）

原实现 `battery_gates()` 用正则扫 `run_gate_battery.py` **整个源码**里的双引号路径，于是一个脚本只要在注释或 `SLOW_GATES` 里出现过就被算作「每轮跑」。裁定给了四组隔离反例，四组全不报错。改法：

- `battery_gates()` 改成 AST 解析**模块级 `GATES`**（`AnnAssign`/`Assign`，tuple 或 list 元素的第一项），注释与 `SLOW_GATES` 不再计入；
- `parse_inventory()` 改成**先按脚本行认行、再解析类别**：类别拼写不合词表（如 `Battery`）或行缺列都会报出来，不再当成「没这行」静默丢弃；重复行照旧报；
- 增加**反向一致**：凡是已进默认 `GATES` 的 `verify_*.py`，清单归类必须是 `battery`，归成 `on-demand`/`manual` 也 FAIL。

四组反例已写成测试（`tests/test_check_verify_script_inventory.py`，10 → **14 passed**）：仅注释声明、仅在 `SLOW_GATES`、已在 `GATES` 却标 `on-demand`、重复行且类别拼错。现场 `verify_scripts=17 battery=2 manual=6 on-demand=9 RESULT: PASS`。

### 90.3 闭包门绑定 `knowledge-base/` 本地模块（`scripts/verify_spec_closure.py`）

裁定 §3 的隔离副本反例：删掉 `zeri`、`liunian_calendar`、`name_analysis`、`name_wuxing_data`、`case_retrieval`、`bazi_kb`、`hehun` 七项声明后，旧检查器仍报 **22 个 hiddenimports PASS**——因为它只在仓库根找 `<name>.py`，把 `knowledge-base/` 里的本地模块当第三方跳过。改法：

- `_local_module_path(name, root)` 在**仓库根与 `knowledge-base/`** 两处找来源，找不到才算第三方；
- 新增 `REQUIRED_LOCAL` 七项（r127 构建失败裁定要求保留），逐项核「来源存在 + 已在 hiddenimports」，来源缺失单独报「找不到 .py」；
- `main()` 拆出 `evaluate(spec, root)`，便于对隔离副本复验；`LOCAL_DIRS` 死常量删除。

复验：现行 `app.spec` → `RESULT: PASS (0 problem(s))`、hiddenimports=29；裁定留存的 `codex-review-20261120-e465/without-kb-lazy-modules.spec` → **`RESULT: FAIL (13 problem(s))`**，逐条点名七个模块。新增 `tests/test_verify_spec_closure.py` **6 passed**（完整 spec 通过、删七项失败、只在 `knowledge-base/` 的动态模块被绑、来源缺失、PDF 依赖被 exclude、spec 文件缺失）。边界：静态 PASS 只核 spec 声明，最终收集与运行仍依候选载荷。

### 90.4 G(d) 首批三条读回路由（`scripts/verify_quickstart_flow.py` + `docs/user/data-and-privacy.md`）

裁定 §4 选 (d)：首批只纳入三条读回路由，且「证明响应正确后再更新归类」。做法：

- `EXERCISED` 增四条：`POST /api/charts/save`、`GET /api/charts/{chart_id}/versions`、`GET /api/charts/{chart_id}/versions/{version}`、`GET /api/archives/{archive_id}`；
- 流程新增一步 `G(d): chart versions identity / immutable old version / archive ownership`：先读 v1 → 列表只有 v1 且 `is_current` 为真、`content_hash` 12 位 → 用 `POST /api/charts/save` 改 `chart_data` 得 v2 → 再读 `data` 版本为 2 → 列表变 `[2,1]`、`is_current` 为 `[True,False]` → `GET .../versions/1` 的 `chart_data`/`birth_info` 必须与改前的 v1 **结构化值相等**（S7 不可变；该断言不比较 JSON 编码或 SQLite 原始字节——e467 §2 勘误）→ `versions/9` 404 → `GET /api/archives/fixture-0` 的 `id`/`chart_id`/`narrative_text` 必须对上 → 缺档 404；
- 用户文档 `docs/user/data-and-privacy.md` 新增「读回历史与版本（只读）」三条，写明旧版不被改写、档案归属可核对；
- 路由清单 `api-route-inventory.md` 按当场重算更新这四行，`- gap: 62` → **`- gap: 58`**（documented 9→12、exercised 10→11）。

验证：`scripts/verify_quickstart_flow.py` 真起服务跑通 `RESULT: PASS`（`evidence/e466-raw/quickstart-flow.txt`，新增步骤 `[PASS] G(d): chart versions identity / immutable old version / archive ownership`）；`tests/test_verify_quickstart_flow.py` 在 stub 侧补齐四个端点后 **25 passed**，并新增 `archive_cross_chart` 故障反例（把档案归属改成别人的命盘，流程必须失败）。

**边界**：三条路由此前 `gap` 表示「两处登记面都未覆盖」，不等于「没有任何证据证明路由可用」；其余 58 条 gap 原样保留，不把 62 条全归内部、也不全纳入首版承诺；管理与兼容入口的用途另列，本批不移除任何路由。
### 90.5 自查漏口：本轮新建的阶段矩阵门没接进电池（2026-11-20）

e466 登记后第一次跑电池，第 39 门之前的覆盖检查就报：

```
[FAIL] scripts/check_phase_matrix.py: 存在但既未接入 GATES 也未在 SLOW_GATES 声明——电池 PASS 不代表它跑过
```

`scripts/check_phase_matrix.py` 与 `p01-p12-completion-matrix.md` 是 2026-11-19 本轮起步时写的（处理「goal 第 292 行要求 P01–P12 矩阵」），写完手工跑过一次 PASS 就放着，既没进 `GATES` 也没登记，`grep -c check_phase_matrix evidence-index.json` = 0。这正是本轮一直在堵的同一类漏洞，出现在自己身上。

处置：`GATES` 加该门（第 39 门，落位在 `check_sse_evidence_binding` 之后）；新写 `tests/test_check_phase_matrix.py`（7 条夹具：一致通过、状态与 task-matrix 不符、缺阶段行、证据锚不在台账、漏写本阶段 open 残留、未归小节原因过短、重复阶段行），连同 `p01-p12-completion-matrix.md` 一并追加进 e466 的 artifacts（17 → 25）。

教训：门写完当场接线，别留到下一轮——手工跑过一次的 PASS 会让人以为它一直在跑。
补充教训（同日）：把电池日志本身登记成某个条目的 artifact 会造成自我指涉——每重跑一次电池，这份日志的字节就变一次，台账门随即报「artifact 哈希不符」，而电池的输出正包含着那条门的结论。正确顺序是：先跑电池到临时文件，确认 PASS 后再覆盖正式日志路径、重新登记哈希；不要在登记之后又重跑电池并原地覆盖。

## 91. e467 三项定向修正：闭包绑定、阶段门反例、路由清单同源（e467，2026-11-20）

依据 `2026-11-20-codex-e466-adjudication.md` §2/§3（隔离反例见 `codex-review-20261120-e466/`）。

**A. 闭包绑定（§3）**。`_spec_lists()` 原用 `ast.walk()` 收集任何同名 `hiddenimports`/`excludes` 关键字，别处一个无关调用带上 `hiddenimports=['zeri']` 就能替搜不到声明的 `Analysis(...)` 蒙混。现只认**顶层唯一的** `Analysis(...)` 调用：找不到、多于一个、或参数不是字面量列表，一律报「未核」并 FAIL——静态判不了就不许当通过。现场：现行 `app.spec` PASS（29 个 hiddenimports）；裁定留存的 `codex-review-20261120-e466/shadow-keyword.spec` 由「仍 PASS」变为 **FAIL 2 项**（`dynamic module 'zeri' missing` + `required local module 'zeri' (knowledge-base/zeri.py) missing`）。`tests/test_verify_spec_closure.py` 6 → **10 passed**（新增：无关调用不能代替声明、无 `Analysis` 调用、多个 `Analysis`、`hiddenimports` 非字面量）。

**B. 阶段门三个反例（§3）**。`scripts/check_phase_matrix.py` 原实现只遍历预期的 13 行、证据只查台账存在性、并把「没有 phase 字段」与「写了非法 phase 值」放同一个桶。现收紧：
1. 行号集合必须恰为 P00–P12，额外阶段行（如 P13）报错，且阶段行数必须等于 13；
2. 证据锚必须同时满足「在台账里」与「是 `task-matrix.json` 里本阶段已有证据的子集」——台账里存在但未绑定该阶段的条目会被点名；
3. `phase` 字段缺省/空 → 进「未归」桶；`phase` 有值但不在 P00–P12 → 单独报来源错误，不许借「暂未归类」说明遮蔽配置错误。
现场 `phases=13 issues=0 RESULT: PASS`；`tests/test_check_phase_matrix.py` 7 → **10 passed**（三个反例各一条）。实现状态仍从 `task-matrix.json` 派生，门不据此把阶段升为已验收。

**C. 路由清单同源（§2）**。`api-route-inventory.md` 原来「主表状态改了、依据列与底部明细没改」照样通过。现从同一分类结果同步三处并由门核验：
- 「依据」列必须与状态同源（`documented` → 含 `docs/user`；`exercised` → 含 `EXERCISED`；`gap` → 含「两处都没有」）；
- 底部「未覆盖端点（gap）清单」与 gap 集合逐一相等，漏写/多写/重复都 FAIL；
- `**规模**：N 条路由 → documented N / exercised N / gap N` 与 `- documented:` / `- exercised:` / `- gap:` 三条汇总行都等于当场重算值。
重算现场：**81 条路由 → documented 12 / exercised 11 / gap 58**；`tests/test_check_api_route_inventory.py` 11 → **14 passed**（新增：依据与状态不符、汇总对但明细过期、明细漏写）。

**D. 勘误（§2）**。G(d) 的旧版断言原文写「逐字节相同」，实际比较的是解析后的 `chart_data`/`birth_info`——不比较 JSON 编码或 SQLite 原始字节。runbook 已改正为「结构化值相等」，status 第 103 批同步。§4 的 `POST /api/charts/save` 是测试准备动作带来的覆盖变化，如实记 `exercised`，不构成对外发布承诺。

**边界**：本段没有新增或删除任何路由，58 条 gap 的逐条用途仍待 G 类裁定；闭包门的「未核」分支只说明静态不可判定，不等于运行时一定缺模块；阶段门只保证矩阵与任务来源、台账、残留集合对得上，不判断阶段归属本身是否正确。
## 92. MCP 工具清单门：REST 有清单，MCP 一直空着（e468，2026-11-20）

### 怎么发现的

上一轮（e467）改完路由清单门，回头核「产品还有没有第二个对外入口」：`mcp_server.py` 用
`@mcp.tool()` 注册了 10 个工具（`bazi_paipan` / `bazi_true_solar_time` / `bazi_zeri` /
`bazi_liunian` / `bazi_name_eval` / `bazi_name_gen` / `bazi_case_search` / `bazi_kb_search` /
`bazi_kb_stats` / `bazi_compare`）。REST 面有 `api-route-inventory.md` 与两个门（路由清单、
快速启动流），MCP 面没有任何清单、也没有任何门比较「代码注册了什么」与「测试/文档覆盖了什么」。
结论：新增一个 MCP 工具可以没有测试、没有文档，而「电池全绿」照旧成立。这与 e462 的
「代码有但没人看」是同一类漏口，只是从 HTTP 换成了 MCP。

### 现场事实

- 10 个工具全部被 `tests/test_mcp.py` 调用并解析返回 JSON（AST 取调用名，注释与字符串不算）；
- `docs/user/` 四篇（quickstart / data-and-privacy / known-limitations / p11-packaging-checklist）
  **没有任何一篇**写出工具名或连接方式；`docs/SYSTEM_ARCHITECTURE.md` 提到 MCP 但不列工具；
- 因此按门的口径：`documented 0 / tested 10 / gap 0`。用户文档为 0 是事实记录，
  是否把 MCP 使用说明纳入首版，并入 G 类待裁定（与 58 条 gap 路由同批）。

### 新产物与判据

- `mcp-tool-inventory.md`：表 `| 工具 | 状态 | 依据 |` 10 行 + 规模行 + 三条汇总行 + gap 明细小节。
- `scripts/check_mcp_tool_inventory.py`（第 40 门）：
  1. 清单与 `mcp_server.py` 的 `@mcp.tool()` **双向**一致；
  2. 状态当场重算（documented > tested > gap），写错即 FAIL；
  3. 「依据」列必须与状态同源（documented→`docs/user`、tested→`tests/`、gap→「两处都没有」）；
  4. 三条汇总行与「规模」行必须等于重算值；
  5. gap 明细必须与 gap 集合逐一相等；同一工具不许写两行。
- `tests/test_check_mcp_tool_inventory.py` 15 passed：一致通过、缺清单、代码有表无、表有代码无、
  状态未重算、**只在注释/字符串里提到不算覆盖**、文档点名后升为 documented、依据列不同源、
  非法状态词、汇总数字不符、规模行不符、gap 明细过期、重复行、`main` 两种退出码、真实仓库一致性。

### 边界

`tested` 只证明「有测试调用它并把 JSON 解析成功」，不证明参数 schema、描述文本、错误分支或
检索质量被覆盖；本门只保证「注册集合」与「清单」不许悄悄漂移，不判断工具是否该出现在首版承诺里。

## 93. 阶段矩阵加「交付阻断残留」列：M2 到底能不能交，一眼要看得出（e469，2026-11-20）

### 问题

goal §11 要求提交「F1–F11 与 P01–P12 完成矩阵」。P01–P12 那张表（`p01-p12-completion-matrix.md`）
此前每行只有「关联未验收残留」一列，把两类完全不同的东西混在一起：

- P03 的 R-P03-1 是「2077–2101 节气 ΔT 模型分歧（未来预测不确定性）」——不妨碍交付；
- P11 的 R-36 是「磁盘载荷与 release-manifest 不符，且载荷早于当前运行时源码」、
  R-P11-6 是「默认安装目录装不上（error 5）」——两个都是 `blocks_delivery: true`。

结果：矩阵第 11 行看起来和 P03 一样「implemented + 几条残留」，读者无法从矩阵本身判断
**M2（干净 Windows 安装升级）现在能不能交**。这正是审核方最会问的一句话，而答案藏在残留台账的
`blocks_delivery` 字段里，没人在表上读得到。

### 改法

1. 矩阵新增第 6 列「交付阻断残留」。取值只认 `residue-registry.json` 里
   `status != resolved` 且 `blocks_delivery: true` 的条目；当前只有 P11 命中（R-36、R-P11-6）。
2. `scripts/check_phase_matrix.py` 独立重算这一列：漏写阻断项 FAIL、把非阻断项写进来 FAIL、
   已结案的阻断项仍列着也 FAIL（后期 R-36 关闭时必须同批删掉，否则门会红）；
   列数不足（旧 5 列格式）直接 FAIL，避免把第 5 列误读成阻断列。
3. 边界段补一句：P11 挂 R-36/R-P11-6 表示 M2 **不能**交付——不是「工程实现没做」，
   而是「交付物件与安装现场不成立」。

### 验证

- `scripts/check_phase_matrix.py` 现场 `phases=13 issues=0 RESULT: PASS`；
- `tests/test_check_phase_matrix.py` 10 → **14 passed**，新增四条：阻断项漏写、非阻断项混入、
  已结案阻断项仍列出、旧 5 列格式被拒；
- ruff 全绿；矩阵文件与门、测试已用 `revise_artifact_hashes.py` 按 e469/round 175 具名修订。

### 边界

本列只反映 `blocks_delivery` 字段，不判断「阻断是否成立」——R-36 的成立依据在 e464 §86；
把某条残留改成不阻断需要具名理由，不在本门范围内。


## 94. 桌面入口零测试：`desktop_app.py` 从没被任何测试或门碰过（e470，2026-11-20）

### 94.1 现场

`git grep -l "desktop_app" tests/ scripts/` 输出为空——准确说是 **tests/ 与 scripts/ 里没有引用**；`app.spec:9` 早已把 `desktop_app.py` 列为打包入口，`docs/user/quickstart.md` 也一直写启动命令，所以此前缺的是**行为覆盖**而不是「仓库里没人提过它」（e472 按 e470 裁定收窄这处表述）。到 e470 为止：

- `desktop_app.py` 是 goal 要求的主要交付形态（双击即用、pywebview + 本地 FastAPI），
  但它不在 `verify_quickstart_flow.py` 里（那是 REST 的流程），也不在任何 `check_*.py` 里；
- 把健康检查从 30 次改成 1 次、把窗口尺寸改掉、把 `--server-only` 分支删掉、把端口写死 8000，
  全量套件与 40 道门全部保持绿色（e472 补了端口来源的可复现反例）；
- 它自身的逻辑一共三块：`_get_base_path()`（打包后定位资源）、`start_server()`（`uvicorn.run(app, host=HOST, port=PORT, log_level="warning")`）、
  `main()`（`--server-only` 只起服务；否则起 daemon 线程 + 30 次 × 0.3 s 打 `http://HOST:PORT/api/health`，
  失败只 `logger.error` 后仍建 1400×900 窗口、`min_size=(960, 640)`、`text_select=True`、`confirm_close=True`，
  最后 `webview.start(debug=False)`）。

### 94.2 处置

1. 新增 `tests/test_desktop_app.py`，6 passed：基础路径指向模块目录；`start_server()` 把 host/port/log_level
   原样交给 `uvicorn.run`；`--server-only` 不建窗口；健康检查 30 次全失败仍建窗口且
   `attempts == [url+"/api/health"]*30`、`sleeps == [0.3]*30`、窗口参数与 `webview.start({"debug": False})` 正确；
   健康检查一次成功即停；`desktop.PORT == config.API_PORT`。module 级 fixture 负责恢复导入期 `os.chdir` 的副作用。
2. 新增第 41 道门 `scripts/check_entry_point_coverage.py` 与清单 `entry-point-coverage.md`：
   三个交付入口（`api_server.py` / `mcp_server.py` / `desktop_app.py`）每个都必须有
   ①`tests/` 里至少一处引用（AST 取 import 与以文件名结尾的字面量，注释不算）
   ②`docs/user/*.md` 或 `README.md` 里的文档入口；清单与当场重算不一致也 FAIL。
   现场：`api_server.py` tests=69 docs=1、`mcp_server.py` tests=4 docs=2、`desktop_app.py` tests=4 docs=3，
   `RESULT: PASS (0 issue(s))`。`tests/test_check_entry_point_coverage.py` 13 passed
   （含「只在注释里提到不算引用」「清单状态与重算不符」「多一行」「重复行」「状态词非法」）。

### 94.3 边界

- 本门只证「有人引用」，**不证**引用它的测试真的在断言行为；断言质量仍靠测试自身与
  `check_quality_gate_citations.py` 的引用核验。
- 门里的 `ENTRY_POINTS` 是硬编码三元组。新增交付入口必须同时补测试与文档入口，并显式把它加进本门——
  这一步若被跳过，第 41 道门会报「不在 ENTRY_POINTS 里」，不会静默放过。
- 本轮没有真开窗口（无 GUI 会话），也没有打包；`webview.start()` 只被替换成记录调用。

## 95. 界面与后端的调用契约从没对过表（e471，2026-11-20）

### 95.1 现场

`static/` 是桌面端（pywebview 加载 `static/index.html`）与浏览器端的实际界面，它调用 17 处
`/api/...`。但**没有任何测试或门**比较「界面调用了哪些接口」与「`api_server.py` 注册了 81 条路由」：

- 后端改一个路径（`/api/clients/{id}/charts` → 别的形状）或换一个方法（GET→POST），
  界面会静默 404/405；
- 全量套件不会红——没有测试跑过界面；既有门也不看 `static/`；
- `static/*.html` 引用的本地资产（css/js）同理：删掉一个文件只会在用户面前白屏。

所以这是一处「今天恰好一致，但没有任何东西会在不一致时失败」的缺口。

### 95.2 处置

新增第 42 道门 `scripts/check_ui_contract.py`：

1. 从 `static/**/*.js` 的**能力调用点**（`fetch(` / `request(` / `apiFetch(` / `EventSource(` 等）
   抽第一个参数里的 `/api/...` 字面量与同一次调用里的 `{ method: 'POST' }`（缺省 GET），
   把 `${...}` 模板片段归一（`${id}` → `{}`；紧贴段尾的 `${suffix}` 视为查询串拼接而非路径段），
   再与 `api_server.py` 的（方法, 路径段形状）表比对，对不上即 FAIL。
2. 从 `static/*.html` 抽 `src=`/`href=` 的本地资产，按 Web 根解析后必须存在（`http(s)`、`#`、
   `data:`、`mailto:` 跳过）。

现场：`ui_calls=17 server_routes=81 html_pages=3 missing_assets=0`、`RESULT: PASS (0 issue(s))`。
`tests/test_check_ui_contract.py` **11 passed**。

### 95.3 首版自己的假阳性（记下来）

第一版用「字面量之后 240 字符窗口」找 `method`，结果 `listClientAnalyses`（GET）把下一个函数
`submitFeedback` 的 `{ method: 'POST' }` 抢了过来，报出一条「POST /api/clients/{}/analyses 没有对应路由」——
而服务端只有 GET，前端那条确实是 GET。改成按配对括号截取**本次调用**的参数
（`_call_arguments()`，跳过字符串/模板里的括号）后归零。测试里专门留了
`test_method_does_not_leak_from_next_call` 钉住这条。

教训：门自己也要被测试打脸。任何「字符窗口」式的启发式匹配，在相邻同名片段上都会串味。

### 95.4 边界

- 本门只核路径与方法的形状，不核参数、不核响应体、不核鉴权是否通过。
- 界面行为仍靠 `verify_quickstart_flow.py`（REST 形状）与将来的人工验收；
  本门不改变「桌面端在启用鉴权后全部 401」这条已知限制（`docs/user/known-limitations.md:58`）。
- 今天 0 违规是事实，不是本门无效——它证明的是「现在一致，且以后不一致会红」。

## 96. e470 裁定的两项修正（e472，2026-11-20）

裁定认定 e470「部分通过」：产物与门都在，但**两项可复现的问题**成立。§96 记录修正。

### 96.1 写死端口也能过六项桌面测试（已修）

原 `tests/test_desktop_app.py` 里对端口的断言是 `desktop.PORT == config.API_PORT`——
而 `config.API_PORT` 的默认值正是 `8000`，两边一起看等于自证。于是把
`PORT = API_PORT` 改成 `PORT = 8000`（裁定给的反例）之后，六项测试仍然全绿。

新增 `tests/test_desktop_app_port_injection.py`：在**导入之前**用 `BAZI_API_PORT=18123`
注入非默认端口，子进程里真实导入 `desktop_app`（连带 `config`/`api_server`），
只把 `uvicorn.run`、`threading.Thread`、`urllib.request.urlopen`、`webview.create_window/start`
换成记录器，然后核对四件事都用了注入值：

| 核对项 | 断言 |
| --- | --- |
| 服务监听 | `uvicorn.run(port=18123, host='127.0.0.1', log_level='warning')` |
| 健康探测 | 首个探测 URL 是 `http://127.0.0.1:18123/api/health`，且第一次成功即停（只探测 1 次） |
| 窗口 URL | `create_window(url='http://127.0.0.1:18123')`，1400×900 |
| 线程 | `start_server` 确实被 daemon 线程跑过 |

**判据按裁定原文实施**：同一份 `_assert_port_flows()` 既断言原实现通过，也断言
「把 `PORT = API_PORT` 换成 `PORT = 8000` 的副本」失败（`pytest.raises(AssertionError)`）。

踩到的坑：副本一开始放在 `tmp_path` 里跑，`desktop_app` 的 `os.chdir(BASE_PATH)` 把工作目录
换到副本目录，`api_server` 随即以相对路径挂载 `static`，导入期就崩
（`RuntimeError: Directory 'static' does not exist`）——那是假失败，失败原因不是端口。
改为把副本写到仓库根（`desktop_app_mutant_<pid>_<case>.py`）并在 `finally` 删除，
`BASE_PATH` 于是仍是仓库根。测试 3 passed，真跑 4.30 s。

### 96.2 入口覆盖门误计引用（已修）

裁定给的两个反例都成立：

- 只在**文档字符串**里写 `desktop_app.py`（例如「跑 python desktop_app.py …」这样的说明文字）被算作测试引用；
- 近名文件 `mydesktop_app.py` 也因 `str.endswith("desktop_app.py")` 被判为引用。

`scripts/check_entry_point_coverage.py` 的 `referenced_by_tests()` 改为：

1. 先收集模块/类/函数体首条字符串表达式（文档字符串）的节点 id，跳过它们；
2. 其余字符串按 token 拆分后取**基名**，只有基名**完全等于**入口文件名才算引用
   （`"python desktop_app.py --server-only"` 算，`"/build/mydesktop_app.py"` 不算）；
3. `SELF_FILES = {"tests/test_check_entry_point_coverage.py"}`——门自己的夹具不计入，
   否则它写到入口文件名就能把三个入口刷成 covered。

新增四条测试：文档字符串不算、近名文件不算、命令行字面量算、门自身夹具不算
（`tests/test_check_entry_point_coverage.py` **17 passed**）。现场
`entry_points=3`、`desktop_app.py: covered tests=5 docs=3`、`RESULT: PASS (0 issue(s))`。

### 96.3 收回一处过度表述（§94 与第 107 批）

§94 / status 第 107 批写的是「桌面入口零测试引用」。准确的说法应分两层：

- `git grep -l "desktop_app" tests/ scripts/` 当时确实为空——**tests/ 与 scripts/ 里没有引用**；
- 但 `app.spec:9` 早就写着 `['desktop_app.py']`（打包入口），文档也一直在写启动命令。
  所以「此前零引用」应理解为「**没有测试覆盖它的行为**」，而不是「仓库里没人提过它」。

本轮补的是**行为断言**（`--server-only` 分支、30 次健康探测、窗口参数、端口来源），
打包侧的引用并不是本轮新增。措辞已按此收窄。

## 97. 界面登录路径从没被行为验证过（R-27 前端部分，e473，2026-11-20）

### 97.1 缺口

`static/js/auth.js` 是「401 → 弹登录框 → 换 HttpOnly 会话 → 重放原请求」的实现，`static/app.js:15` 引入、
`:18` 调用 `initAuth()`。但这条路径**没有任何测试**：API 侧有 `verify_sse_stream.py` 与 quickstart 流，
界面侧为零。它坏掉的表现是用户面对空白页或反复弹框，而全量套件与 42 道门不会红。

### 97.2 处置

新增 `tests/test_e2e_auth_login.py`（`-m e2e`）：真实 uvicorn（`BAZI_API_KEY=e2e-secret-key`、独立 `BAZI_DB_PATH`）
+ 真实 Chromium（`TEMP`/`TMP` 指向 `.tmp/pwtemp`，见 AGENTS.md §14），四条：

1. 未登录打开页面 → `.auth-overlay` 出现（不是白屏、不是 401 错误页）；
2. 错 key → `.auth-error` 含「无效」，覆盖层不关；
3. 正确 key → 覆盖层关闭、`#add-mingzhu-btn` 可见，且 key **不落** `localStorage`/`sessionStorage`；
4. 刷新后会话 cookie 仍在 → 不再要求登录。

现场：`4 passed in 8.32s`（`evidence/e473-raw/e2e-auth-login.txt`）。

### 97.3 变异检查（证明测试有牙）

- 把拦截器的 `credentials: 'same-origin'` 改成 `'omit'`（cookie 不随请求走）→ **1 failed**
  （`test_session_cookie_survives_reload`），`evidence/e473-raw/mutation-credentials-omitted.txt`。
- 把 `initAuth()` 的主动检查关掉 → **4 passed**：因为 `installAuthFetch` 的 401 拦截仍会弹框，
  两层是冗余设计。这条也如实记录（`mutation-proactive-check-disabled.txt`）——
  说明本套测试证明的是**用户可见行为**，不是某一层的实现细节。
- 两次变异都按字节还原（脚本 `finally` 里断言 `read_bytes() == ORIG`）。

### 97.4 边界

- 只证明**源码**的界面登录可用；已发布的 r126 载荷仍不含该修复，R-27 保持 open（关闭条件是发布件带该修复并做桌面主流程验证）。
- 不证明 pywebview 内嵌浏览器（WebView2）与 Chromium 行为完全一致；桌面端仍需人工 M3 试用。


## 98. 启动依赖进程工作目录：静态目录与页面模板用的是相对路径（e474，2026-11-20）

### 98.1 怎么发现的

查「运行期读取的仓库内资源是否都进了 `app.spec` 的 `datas`」时，发现 `api_server.py` 有几处按
**相对路径**读文件：

- `api_server.py:397` `app.mount("/static", StaticFiles(directory="static"), name="static")`
- `api_server.py:518/528/534/540` `open("templates/index.html")` / `test_minimal.html` / `tools.html` / `card.html`
- `api_server.py:523` `FileResponse(os.path.join('static', 'benchmark.html'))`

### 98.2 实测

`evidence/e474-raw/cwd-probe.txt`，同一份代码、同一台机器，只改工作目录：

- 工作目录 = 仓库根：`/`、`/tools`、`/card`、`/test`、`/benchmark` 全部 200（14026 / 3515 / 5064 / 3923 / 4300 B）；
- 工作目录 = 任意临时目录：**服务根本没起来**，完整栈为
  `File "api_server.py", line 397, in <module>` → `RuntimeError: Directory 'static' does not exist`。

### 98.3 影响面（要说准）

- **打包桌面端目前不受影响**：`desktop_app.py:44` 在 import 期 `os.chdir(BASE_PATH)`，
  而 `BASE_PATH`（frozen 时）= `user_data.bundle_resource_dir(sys._MEIPASS)`，
  该目录由 `RESOURCE_SUBDIRS = ('templates','static','knowledge-base','prompts')` 释放，
  正好覆盖上面那些相对路径。
- **受影响的是非桌面的启动方式**：`python api_server.py`、`python -m uvicorn api_server:app` 从别的目录启动即崩；
  且报错只说 `Directory 'static' does not exist`，用户很难联想到工作目录。
- M2 干净机若用快捷方式/计划任务以别的工作目录启动 exe，需要实测确认落到哪条路径——本轮没有干净机，只能登记。

### 98.4 处置与边界

登记残留 **R-37**（open / medium / P10 / 不阻断交付），`clear_when` = 路径改为基于 `__file__` 解析
（或启动时显式 chdir 并说明），并有测试断言「工作目录不在仓库根时仍能 import 应用并返回 200」。

**没有改产品源码**：这属于 E 类最小源码修改，需裁定授权。本轮只把缺陷、复现方式、影响面与改动点写清楚。


## 99. 环境变量契约：代码读的键与 `.env.example` 记的键（e475，2026-11-20）

### 99.1 怎么发现的

查「运行期资源是否都进打包声明」时顺带比了一次环境变量面：产品模块读 49 个键，`.env.example` 只写 40 个。
差的 9 个里 2 个是操作系统自带（`LOCALAPPDATA`、`XDG_DATA_HOME`），另外 7 个是**用户可调的配置**：

| 键 | 出处 | 默认 |
|---|---|---|
| `BAZI_API_HOST` | `config.py:43` | `127.0.0.1` |
| `BAZI_RAG_SEMANTIC` | `case_index.py:594` | `true` |
| `BAZI_RAG_SEMANTIC_WEIGHT` | `case_index.py:595` | `1.0` |
| `BAZI_RAG_STRUCTURED_WEIGHT` | `case_index.py:593` | `1.0` |
| `BAZI_RAG_VECTOR_WEIGHT` | `case_index.py:600` | `1.5` |
| `BAZI_RERANKER_MODEL` | `case_reranker.py:57` | 空（用内置默认） |
| `DEEPSEEK_REASONING_EFFORT` | `claude_api.py:465` | `high` |

`.env.example` 是用户发现「哪些东西可配」的唯一入口；这 7 个键只能读源码发现，与本项目
「用户配置模型服务」的交付要求相悖。反向错误同样致命：文档写了但代码不读的键，用户改完以为生效。

### 99.2 门判据（`scripts/check_env_contract.py`，第 43 道）

1. 产品模块（仓库根 `*.py`，跳过 `.tmp*`/`tmp*` 与 `scripts/`、`tests/`）里读取的键必须出现在 `.env.example`，
   仅操作系统自带键（`OS_KEYS` 九个）豁免；
2. `.env.example` 里的键必须至少被一个产品模块读取（否则是死配置）；
3. `.env.example` 必须存在。

读取形式同时认 `os.environ.get`/`os.getenv` 与仓库自己的 `_env_enabled/_env_float/_env_int/_env_str/_env_bool`
包装——`case_index.py` 的 `BAZI_RAG_VECTOR` 就是走包装读的，只扫 `environ.get` 会漏。
注释行 `# KEY=…` 算「记录」，与 `.env.example` 现有风格一致。

### 99.3 处置与验证

`.env.example` 补 7 个键（默认值按源码实测填写，每组带一行说明与「默认即安全」提示，例如 `BAZI_API_HOST`
注明改成 `0.0.0.0` 会对外暴露）。门现场 `code_keys=49 documented_keys=47 os_keys=2 RESULT: PASS`。
`tests/test_check_env_contract.py` 9 passed（一致通过、代码有文档无、OS 键豁免、文档有代码无的死配置、
包装形式识别、缺 `.env.example`、临时脚本与 `scripts/` 不算产品模块、小写键不算、`main` 两种退出码）。

### 99.4 边界

- 本门只保证「键被记录」，**不证明**每个键的语义、默认值与文档描述一致——那要逐键读实现（本轮填默认值时读过，
  但没做成自动断言）。
- `BAZI_API_HOST` 改成 `0.0.0.0` 会改变暴露面，本门不会拦；安全边界仍靠 `BAZI_API_KEY` + 文档。
- 值里的示例（如 `BAZI_RERANKER_MODEL=` 留空）不代表推荐配置，只表示「可设」。

## 100. P10 备份 / 恢复 / 导出的行为验证（e476，2026-11-20）

### 100.1 缺口

P10 的验收义务是「资料可迁移、可恢复」。代码侧确实实现了：

- `data_store.backup_to(target)`（sqlite `backup` API，WAL 下拿一致快照，返回 `path/bytes/sha256` 并写 `backup_created` 审计）
- `data_store.restore_from(source)`（先 `PRAGMA integrity_check` + 必含 `charts/chat_history/reports` 三表，再备份当前库到 `<DB>.pre-restore-<ts>`，最后覆盖写入）
- `data_store.export_chart_bundle(chart_id)`（命盘 + 档案 + 会话 + 报告）
- 四个 HTTP 入口：`POST /api/admin/backup`、`POST /api/admin/restore`、`POST /api/admin/backup/download`、`POST /api/admin/restore/upload`，另有 `GET /api/charts/{chart_id}/export`

但**没有一条行为断言**：`git grep backup tests/` 只命中 `test_frontend_assets.py:29` 的字符串存在性检查（确认前端 HTML 里写了这几个 URL）。也就是说备份可用、恢复会替换数据、坏备份不动当前库——三件事全靠读代码相信。

### 100.2 新增测试（`tests/test_backup_restore.py`，14 passed）

备份：
- 备份文件是完整可查的库（能查出源库的命盘）、返回的 `bytes`/`sha256` 与磁盘一致；
- 备份后源库仍可读、数据在；审计落 `backup_created` 且**不含出生资料**（`detail` 里没有 `1990`）。

恢复：
- 恢复到备份点：`c-b` 消失、`c-a` 回来，且 `pre_restore_backup` 里保留着恢复前的 `{c-a, c-b}`；
- 缺文件 → `FileNotFoundError`；非 SQLite 文件 → `ValueError("not a readable sqlite database")`；
  ​只有一张无关表的库 → `ValueError("missing required tables")`；截断文件 → `ValueError`；
- **四种坏输入之后当前库都还读得到 `c-a`**（「失败时原库保持原样」不是空话）。

导出：
- `export_chart_bundle` 返回 `export_version=1`、`chart`、`archives`、`chat_history`、`reports`，可 `json.dumps`；
- 不存在的命盘 → `KeyError`。

HTTP：
- `POST /api/admin/backup` → 200 且 sha256 与磁盘一致；`POST /api/admin/restore` → `status: ok` 且数据回到备份点；
- 缺文件 → 404、坏文件 → 400（错误码映射与实现一致）；
- `POST /api/admin/backup/download` → `octet-stream` + `attachment` + 正文以 `SQLite format 3` 开头 + `X-Backup-Sha256` 等于正文 sha256；
- `POST /api/admin/restore/upload` 用下载得到的字节还原成功；坏文件 400；
- `GET /api/charts/{id}/export` 200 返回 bundle、不存在 404。

### 100.3 我第一版写错的四处（都按实现改了测试，不是改产品）

1. 「备份后源库字节不变」——错：`backup_to` 打开源连接会触发 WAL checkpoint，文件字节会变。真实性质是**数据不变且可读**，改成断言 `charts` 与 `get_chart`。
2. 恢复返回键写成 `pre_restore`，实现是 `pre_restore_backup`。
3. 以为 bundle 里有 `versions` 键，实际是 `archives`/`chat_history`/`reports`（`reports` 是 `{tab_id: content}` 映射，不是列表）。
4. 用「字节 200 处清零」造损坏库，`integrity_check` 仍返回 `ok`（SQLite 页面结构没坏）；改用**截断到 1200 字节**才稳定触发 `DatabaseError` → 被包成 `ValueError`。

### 100.4 边界

- 只测本地路径与进程内 ASGI；没有 Windows 安装器/卸载后的恢复、也没有「备份盘断开」「并发备份」这类现场条件（那属 M2 干净机与 A 轨人工步骤）。
- `restore_from` 的 `pre-restore` 文件命名用秒级时间戳，同一秒两次恢复会覆盖同一个文件名——本轮没测，属已知形态，未列为缺陷。
- 上传接口的**体积上限**未测（无要求，`UploadFile` 分块 1 MiB 落盘）。
- 这些测试不改产品代码，P10 的实现仍按既有形态；成品验收仍需干净机 + 真人流程。

## 101. 同一秒两次恢复会覆盖回退副本（R-38，e477，2026-11-21）

### 101.1 缺陷与复现

`data_store.restore_from` 把恢复前的当前库备份成 `f"{DB_PATH}.pre-restore-{int(time.time())}"`。
秒级时间戳在「同一秒内连续两次恢复」时不唯一，`backup_to` 会直接写进同一文件：

```
第一次恢复 pre_restore_backup = …\bazi.db.pre-restore-1795220843   该副本内容 = ['c-a', 'c-b']
第二次恢复 pre_restore_backup = …\bazi.db.pre-restore-1795220843   该副本内容 = ['c-a', 'c-c']
两次路径相同: True
第一次副本现在的读数 = ['c-a', 'c-c']
RESULT: COLLISION
```

即：第二次恢复把第一次恢复的「回退副本」覆盖掉了，第一次的回退数据不可再取回。
复现脚本与输出见 `evidence/e477-raw/repro-before-fix.txt`（顺序调用即可触发，不需要并发）。

### 101.2 修法（按 e476 裁定定向修复，未扩大到别处）

新增 `_reserve_pre_restore_path()`：`os.open(candidate, O_CREAT | O_EXCL | O_WRONLY, 0o600)`
原子占位，占不到（`FileExistsError`）就换 `-1`、`-2`… 直到拿到当前不存在的路径；1000 次仍冲突才抛错。
`restore_from` 改为先占位再 `backup_to`；占位后若备份失败且文件仍为 0 字节，删掉占位再抛出
（不留「看起来像备份、其实是空文件」的假副本）。`<DB>.pre-restore-<epoch>` 这一原有形态不变，
只是冲突时加后缀——旧副本、A 轨人工步骤里的路径通配都不受影响。

### 101.3 验证

- 复现脚本同一路径再跑：两个路径分别为 `…pre-restore-1795220960` 与 `…pre-restore-1795220960-1`，
  第一次副本仍读到 `['c-a', 'c-b']`，输出 `RESULT: distinct`（`evidence/e477-raw/repro-after-fix.txt`）。
- `tests/test_backup_restore.py` 由 14 → **16 passed**：新增「同秒两次恢复各自独立且第一份仍可读回」
  与「已存在的同名副本不会被覆盖」两条（用 `monkeypatch.setattr(data_store.time, "time", …)` 固定秒值，
  不靠 sleep 抢时序）。
- `tests/test_backup_restore.py` + `tests/test_audit_log.py` 合并 **22 passed**；
  `scripts/verify_quickstart_flow.py` 真实服务跑备份/恢复 **RESULT: PASS**（`evidence/e477-raw/quickstart-flow.txt`）；
  `ruff check data_store.py tests/test_backup_restore.py` 全部通过。

### 101.4 边界与对 §100.1 的勘误

- 本修复只解决**命名冲突**；「恢复写入中途失败（进程被杀）后当前库的最终状态」仍未验证——e476 裁定也点出这一项，
  属下一轮待办，不在本轮声称已覆盖。
- **§100.1 的表述有误，此处更正**：原文写「`git grep backup tests/` 只命中前端字符串存在性检查」，
  事实上 `tests/test_audit_log.py:116-120` 早就实际调用过 `backup_to` 与 `restore_from`（断言的是审计记录），
  e320 时期的快速启动流也通过真实服务执行过备份与恢复。准确的表述是：**已有调用与审计断言，
  但缺少「恢复替换数据 / 坏输入不动原库 / 下载上传往返」这类行为断言**——§100 补的正是这些。

## 102. 恢复动作的中途失败：覆盖写入不是原子的（e478，2026-11-21）

### 102.1 上一轮留的尾巴

`§101.4` 写明「恢复写入中途被进程杀掉的最终状态尚未验证」。这条不能一直挂着——它决定
「恢复失败时用户库还在不在」。

### 102.2 复现（注入式，不杀进程、不碰真实库）

`restore_from` 的回退副本阶段已经安全（e477：同秒不覆盖、占位失败清理干净），问题在覆盖阶段：

```
src = sqlite3.connect(source, timeout=30.0)
dst = sqlite3.connect(DB_PATH, timeout=30.0)
src.backup(dst)          # ← 直接写 DB_PATH，没有临时文件、没有 os.replace
```

`.tmp/e478_partial.py` 用一个替身源连接把 `backup()` 变成「先清空目标库 charts，再抛 OSError」，
模拟中途失败（磁盘满 / 进程被杀 / 句柄失效）：

```
恢复前当前库 charts=['c-a']
注入的写入失败如期抛出：simulated mid-write failure (disk full / process killed)
失败后当前库 charts=[]
pre-restore 副本：['bazi.db.pre-restore-1795222144']
RESULT: NON_ATOMIC（当前库被部分覆盖，docstring 的「失败时保持原样」不成立）
```

证据：`evidence/e478-raw/partial-write-probe.txt`。

### 102.3 判定

- 回退副本**确实还在**，数据不是彻底丢了；但用户看到的是「恢复失败」，实际状态是
  「当前库被部分覆盖 + 一个需要手动找的副本」。docstring「失败时当前库保持原样」只在
  **回退副本阶段**成立，写入阶段不成立——这是文档与实现不一致，不只是缺功能。
- 记录为 **R-39**（open / defect / medium / P10 / 不阻断交付），`clear_when` = 覆盖写入改为
  先写临时文件再 `os.replace` 原子换入（或等价方案），且
  `test_mid_write_failure_leaves_db_unchanged` 的 strict xfail 摘除转正例。
  修法需要 E 类授权（改 `data_store.restore_from` 写入路径 + docstring）。

### 102.4 本轮新增的两条测试

- `test_pre_restore_backup_failure_leaves_db_and_no_empty_copy`：让 `backup_to` 直接抛
  `OSError`，断言当前库不变、目录里没有 0 字节的假副本——覆盖 e477 的清理分支（**通过**）。
- `test_mid_write_failure_leaves_db_unchanged`：注入「目标库已被改动后失败」，断言当前库不变——
  **现在不成立**，用 `@pytest.mark.xfail(strict=True)` 钉住（R-39）。修好后 strict 会变红，
  强制回来摘 xfail，不会悄悄放行。

结果：`tests/test_backup_restore.py` **17 passed, 1 xfailed**。

### 102.5 边界

- 注入的是 `backup()` 抛错这一形态；真实进程被杀可能停在 sqlite 更内部的位置，症状未必相同，
  但结论方向一致（目标库可能半写）。
- 没有测「回退副本也损坏」的叠加场景；也没有做跨盘/磁盘满真实现场。
- 本条不阻断交付，但 A 轨「备份恢复」步骤执行时若中途失败，操作者必须知道去看
  `<DB>.pre-restore-<ts>`——这一点建议写进用户说明（属 E 类或文档授权范围）。

## 103. 依赖清单与产品导入的一致性（e479，2026-11-21）

### 103.1 缺口

M2 的干净 Windows 安装只做一件事：`pip install -r requirements.txt`。此前**没有任何门**比对
「产品代码导入了什么」与「清单里写了什么」：

- 少了 → 装完 import 就炸，而且只有在用户机器上才炸；
- 多了 → 用户被塞进用不到的依赖（体积、失败面、审计面都变大）。

两条都不在既有 43 道门的覆盖里（`check_payload_modules.py` 查的是打包载荷里的模块，
`verify_spec_closure.py` 查的是 PyInstaller hiddenimports，都不看 requirements.txt）。

### 103.2 新门 `scripts/check_requirements_contract.py`（第 44 道）

1. 产品模块 = 仓库根 `*.py`（跳过 `.tmp*`/`tmp*`）+ `knowledge-base/*.py`，AST 取顶层导入，
   剔除标准库与本地模块/包（`benchmark/` 这类本地包也算本地）；
2. 导入名按别名表映射到发行包（`fpdf→fpdf2`、`sklearn→scikit-learn`、`yaml→pyyaml`、
   `webview→pywebview`、`sentence_transformers→sentence-transformers`、`PIL→pillow`…），
   再按 PEP 503 规则规范化（`-`/`_`/`.` 视同）；
3. `requirements.txt` 每条依赖都必须真被产品导入，否则 FAIL——**除非**登记在 `TOOLING_ALLOWED`
   并写明理由（只被 scripts/tests 使用）；
4. 生产依赖不得 `-r requirements-dev.txt`（反向包含）；
5. 解析不了的产品模块要报出来，不能因为解析失败就当覆盖完整。

现场：`imports=13 deps=14 tooling=1 dev_deps=8 RESULT: PASS`。

### 103.3 现场唯一命中：playwright

`requirements.txt` 写着：

```
# Browser automation (used by chart_to_image / e2e tests)
playwright>=1.40.0
```

实测 `chart_to_image.py` 只导入 `matplotlib` 与 `numpy`；`git grep -l "playwright" -- '*.py'`
命中的只有 `scripts/` 与 `tests/`。也就是说注释里「used by chart_to_image」不成立，
这条依赖只服务测试/脚本，却写在生产清单里。

登记 **R-40**（open / low / P11 / 不阻断）：把 playwright 移入 `requirements-dev.txt`（或指出
真正的运行时调用点）并更正注释，然后从 `TOOLING_ALLOWED` 里删掉。是否移动属依赖清单变更，
影响 M2 安装内容，需要授权，本轮**没有改 requirements.txt**。

### 103.4 边界

- 只覆盖「顶层导入 → 发行包名」这一层：`importlib.import_module("...")`、`__import__` 这类动态
  导入看不到（chromadb 在 `knowledge-base/case_retrieval.py` 里是函数内 `import chromadb`，
  AST 能看到；但字符串形态的模块名看不到）。
- 版本约束不校验（只校验「有没有」）；`pip` 实际能否解析这个依赖集要真装一次才知道，
  干净机安装仍属 M2 与 A 轨。
- 别名表是手写的，遇到新别名需要补；缺别名会表现为「未声明」误报，而不是漏报。
## 104. PDF 正文抽取回退：四个「跳过」改成正跑（e480，2026-11-21）

### 104.1 缺口

`tests/` 里有四处 PDF 断言，条件都是「本机有 poppler 的 `pdftotext` 才跑」：

| 文件 | 断言内容 |
|---|---|
| `tests/test_f1_f11_f7.py:125` | PDF 封面含档案元数据（档案后缀、「命盘 v1」） |
| `tests/test_m1_delivery_flow.py:163` | M1 交付流里 PDF 正文与已发布档案一致（日主等） |
| `tests/test_p05_theme_conflicts.py:131` | 报告正文渲染流派冲突备注（「流派冲突」「并列保留」） |
| `tests/test_p08_archive_viewer.py:135` | 档案查看器导出 PDF 的正文与结构化结论一致 |

本机没有 `pdftotext`，这四条因此**整段 skip**。「PDF 正文与档案一致」是 P05/P07/P08 的义务，
但在仓库自己的验证里它从未被执行过一次，而套件始终是绿的——跳过不报错。

### 104.2 处置（测试侧，不改产品）

新增 `tests/_pdf_text.py`：`available()` 与 `extract_text(path) -> str | None`。优先 `pdftotext -enc UTF-8`，
没有就退回 `pypdf.PdfReader` 逐页抽取；两条路径统一做空白折叠（`" ".join(text.split())`），与原先
pdftotext 路径的归一化口径一致。`pypdf 6.21.2` 已在 `.venv` 里（`requirements.txt` 的 `pypdf`），实测能从
fpdf2 生成的报告抽出中文（`命主甲` / `四柱排盘` / `庚午` / `丁亥` / `日主` / `大运` 全部命中）。
四处调用点改成 `_pdf_text.extract_text(...)`，skip 条件改成 `not _pdf_text.available()`——
只有两种后端都不可用时才跳过，而不是「没有 poppler 就跳过」。

### 104.3 验证

- 四个文件 + 新守门测试：**20 passed**（`evidence/e480-raw/pdf-text-fallback.txt`）。
- 改动前这四个文件里有 4 条被跳过；改动后同一命令 0 skipped，断言真实比较了正文。
- 新 `tests/test_pdf_text_helper.py`（4 passed）守三件事：①本机 `available()` 必须为真（否则四个断言会重新变回静默跳过）；
  ②强制走 pypdf 分支也能抽出正文；③两种后端都不可用时返回 `None` 而不是空串冒充成功。
- `grep -rn pdftotext tests/` 现在只剩四处 skip 文案与本 helper 自身，没有别的文件直接依赖 goppler。

### 104.5 附带发现：24 个章节的二级标题从未被章号连续性检查看见

把本节写成 `## 104.` 之后，`scripts/check_doc_citations.py` 立刻报「章节编号不连续（实得 [0..80, 104]）」。
原因是 §81–§103 的二级标题全部写成 `## §81 …` 这种带 `§` 的形式，而该门的正则是 `^##\s+(\d+)\.(?!\d)`
——`§` 挡在数字前，整段章节编号对它不可见；同时 `## 90.5 …` 是误放在二级的三级编号，同样不匹配。
也就是说：**这 24 节的存在从未被章号门核对过**，加一节新的才会暴露。

处置：按门的口径归一（`## §NN …` → `## NN. …`、`### §NN.M` → `### NN.M`、`## 90.5 …` → `### 90.5 …`），
不改任何正文语句；归一后 0–104 连续、`check_doc_citations.py` PASS。教训与 §104.1 同源：**检查器看不见的东西，
等于没检查**——这次是文档自己的编号格式在躲检查。

### 104.4 边界

证明的是「正文抽取与断言在本机真的跑了」，不证明：①PDF 版面/渲染是否正确（这里只比文本内容，不看字体、分页、图片）；
②`pdftotext` 路径的行为（本机走的是 pypdf 分支）；③其他 27 处 `skip` 站点是否也在掩盖未执行义务——那是一类更大的问题，
本门只管 PDF 正文这一族。

## 105. 跳过点清单门：静默少测的地方必须有账（e481，2026-11-21）

### 105.1 缺口

e480 清掉四条 PDF 跳过之后，`tests/` 里仍有 **25 处** `pytest.skip` / `pytest.importorskip`，没有任何门看着它们。
`pytest.skip` 的性质是**跳过不报错**：测试从「没通过」变成「没测」，报告里只有 skips 数字，而 skips 从来不被当门禁。
于是「某条义务是否被执行过」这件事，只能靠人记得。

### 105.2 处置

新清单 `tests-skip-inventory.md`（25 行）对每个跳过点记五列：**位置**（`文件::函数`，同函数多点用 `#2`）、
**跳过条件**（AST 取实参原文）、**被跳过的义务**、**替代覆盖**、**残留**。

新门 `scripts/check_skip_inventory.py`（第 46 道）结构判据：
1. 跳过点与清单**双向一致**（新增跳过点不同步清单 → FAIL；清单行找不到对应点 → 陈旧行 FAIL）；
2. 「跳过条件」「被跳过的义务」必须写实（≥4 字符，写「无」「待补」不算）；
3. 「替代覆盖」只能是四种：`无`、存在的 `tests/…` / `evidence/…` 路径、台账里的 `eNNN`、或 `N/A：<理由>`；
4. 写 `无` 的行**必须在「残留」列点名一个存在且仍 open 的残留**——「没有替代覆盖」本身就是待办，
   已结案的残留不能继续背这条；
5. `N/A` 行不需要残留号，但理由必须写清哪个前提在本机恒不成立；重复行、坏列数各报。

### 105.3 现场

`sites=25 rows=25 no_alternative=14 not_applicable=5` → PASS。其中 14 行「没有替代覆盖」，按族归到三条新残留：

| 残留 | 覆盖的跳过点 | 性质 |
|---|---|---|
| R-41 | `test_chat_stream_appends_bazi_validation_warning`、`test_chat_stream_uses_rag_when_flag_enabled` | 两条 chat 流接线义务只存在于被跳过的测试里 |
| R-42 | `test_prepare_base_rejects_junction`、`test_resolve_out_rejects_junction_escape`、`test_resolved_outside_tests_rejected` | e495 实测：两条 junction 用例通过，仅 symlink 那条因特权缺失跳过（详见 §119；旧说法「需管理员权限」已订正） |
| R-43 | phase6.6d 的 5 条路由提示词断言 | 冻结数据集里没有 `ROUTED_WITHOUT_TARGETS` / 带 `target_years` 的 `ROUTED_WITH_TARGETS` 案例 |

另有 5 行 `N/A`（`mcp` 已装、`fpdf` 已装、本机是 Windows 的两处、`_make_pdf` 的 fpdf 依赖），写明理由后不改残留计数。

### 105.4 边界

本门只保证「每个跳过点都被交代过」，**不判断跳过是否正当**：环境无权限、数据未生成、功能未接线都可能是合理理由，
那是裁定方的事。它也不核实「替代覆盖」的说法是否属实（例如某行写着「另有测试覆盖」而那测试其实不测同一件事）——
那要独立审核抽查。它真正的用途是把**静默少测**变成**显式记账**：`grep '| 无 |'` 就是当前所有「没人替你测」的地方。

## 106. 质量门清单里的「结论宣称」与电池现状对不上（e482，2026-11-21）

### 106.1 缺口

`quality-gates.md` 的 Q/S 行会直接写某个门禁脚本的结论，例如 Q8 行原文：

> `verify_release_manifest.py` **ALL PASS 0 warning**（**R-16 由 e330 再次关闭**）

但从 e464 起，同一个脚本在 `scripts/run_gate_battery.py` 里是 `known-fail:R-36`（磁盘载荷与
`release-manifest.json` 不符、且载荷早于当前运行时源码）。也就是说：**文档说它全过，电池说它按设计失败**，
两边各有一道自己的门，却没有一道门把它们对起来——这个矛盾从 e464 一直静默存在到本轮。

### 106.2 处置

新增第 47 道门 `scripts/check_gate_claim_consistency.py`：

1. Q/S 行点名的 `scripts/*.py` 必须存在；
2. 门禁类脚本（`scripts/check_*.py`、`scripts/verify_*.py`）必须有一条被登记的运行方式——在电池的
   `GATES` / `SLOW_GATES` 里，或在 `verify-scripts-inventory.md` 里被归为 `manual`；两边都没有即 FAIL；
3. 行内出现结论宣称（`ALL PASS` / `全部通过` / `0 warning` / `0 failure`）时，该脚本的电池预期必须是 `pass`；
   预期是 `known-fail` 就 FAIL。**除非**行内写明了这条失败：出现「按设计 FAIL」，或出现该门绑定的那个
   残留号（`known-fail:R-36` → 行内须有 `R-36`）。顺带提到别的、早已结案的残留号（例如已关闭的 R-16）
   不算交代当前失败——这正是 Q8 原来那种写法。

现场（改文档前）：`rows=18 script_refs=20 gate_refs=11 claims=1` → 1 条 FAIL，正是 Q8。

### 106.3 文档修正（往「不绿」的方向改）

Q8 行改成：`verify_release_manifest.py` **在 r126 时 ALL PASS 0 warning**（R-16 由 e330 再次关闭），
**但 e464 起按设计 FAIL（R-36：磁盘载荷与 `release-manifest.json` 不符、且载荷早于当前运行时源码）**。
这次修的是**高估**，不是补数字——把「现在全过」降级为「当时全过、现在是已登记的失败」。

### 106.4 边界

只核「宣称 vs 电池预期」，不核数字本身（那是 `check_quality_gates_numbers.py` 与
`check_doc_state_claims.py` 的事），也不判断 known-fail 该不该被接受——R-36 要不要修、修到什么程度，
是 F 类裁定的范围。门能保证的只有一件事：**没有任何一行可以在电池判红的时候，继续宣称门禁全过**。

## 107. 受保护数据产物被改动，此前没有任何门看着（e483，2026-11-21）

### 107.1 现场

`AGENTS.md` §4 明令不要修改被跟踪的数据产物。实测工作树里 **11 个受保护/金标准路径**与 `HEAD` 字节不同，
用 `git show HEAD:<path>` 逐文件比对、`\r\n` 归一后仍不相等（属内容变化，不是换行符假脏）：

| 路径 | HEAD → 工作树 |
|---|---|
| `knowledge-base/solar_terms.json` | 136,751 → 181,064 B |
| `tests/test_charts.json` | 36,583 → 40,676 B |
| `tests/fixtures/bazi_calculator_snapshots/` 下 9 份快照 | 各 +70 ~ +953 B |

同批还改了两个代码文件：`knowledge-base/bazi_kb.py`（14,504 → 16,331 B）与
`tests/fixtures/bazi_calculator_snapshots/regenerate.py`（1,341 → 1,694 B）。

### 107.2 为什么这是假绿

所有对表门都只看「登记过的路径 + 文档引用 + 清单一致」，**没有一道门看受保护数据本身**。
因此这 11 个路径可以任意改动而门禁全绿。更麻烦的是 `regenerate.py` 与 10 份快照**同时变化**：
金标准可能是跟着产品输出重新生成的，那样「快照比对通过」就不再独立证明任何东西。

### 107.3 处置：把「改了但没人知道」变成账目

- 新增第 48 道门 `scripts/check_protected_data.py`：受保护路径（`knowledge-base/*.json`、
  `tests/fixtures/**/*.json`、`tests/test_charts.json`、`tests/case_db.json`、`data/*.json`、
  `benchmark/datasets/*.jsonl`）凡与 `HEAD` 不同，必须在 `protected-data-declarations.md` 里具名；
  声明须写清变化类型（`content`/`eol`）、依据（≥8 字符）与**一条仍 open 的残留**；
  陈旧声明、类型不符、残留已结案、被删除、重复行各自报错。
- 新增 11 行声明表（全部 `content`，统一挂 **R-44**），文档里明确「本表不构成批准」。
- 新增残留 **R-44**（open / defect / high / 不阻断，无 `phase` 字段 → 进阶段矩阵「未归阶段的未验收残留」）。
- 门测试 `tests/test_check_protected_data.py` 18 passed（未声明、陈旧、类型不符、残留已结案、
  被删除、依据过短、非法类型、重复行、缺表头、缺声明文件、EOL-only 可声明为 `eol`、非 git 目录退出码）。

现场：`protected=11 declared=11 content=11 eol=0` → `RESULT: PASS`。电池升到 **47 门，44 pass / 3 known-fail**。

### 107.4 边界

本门只判「有没有账」，**不判这些改动是否正当**——恢复原字节还是按裁定重生成，属 C 类待裁定项。
它也不证明快照是否仍独立于被测实现；那需要裁定方要求出具「快照来源与生成时点」的材料。
## 108. 交付阻断残留是否真的告诉了用户（e484，2026-11-21）

### 108.1 缺口

`residue-registry.json` 里 `blocks_delivery: true` 的 open 残留有两项：
**R-P11-6**（默认目录 `%LOCALAPPDATA%\Programs\XuanJiZi` 在本机受管环境下装不上，error 5）与
**R-36**（磁盘载荷与 `release-manifest.json` 不符、且载荷早于当前运行时源码）。

用户能读到的只有 `docs/user/known-limitations.md`，而它是手写散文：`grep R-P11-6` 与 `grep R-36` **各 0 命中**；
§3 用一句话描述了「安装即回滚（错误代码 5）」这一现象，但没有编号、没写「仍在开放」；
R-36 那件事（当前磁盘安装包**根本不能当发布件**）在用户文档里**完全没有出现**。

也就是说：内部台账知道两件阻断交付的事，用户文档只提到其中一件的半个说法，**没有任何门把两者对起来**。

### 108.2 处置

- 新增第 49 道门 `scripts/check_limitation_disclosure.py`：`blocks_delivery` 的 open 残留必须在
  `limitation-disclosure-map.md` 里各有一行，绑定「已知限制文档里的具体章节锚点」与「该节正文必须出现的一句话」；
  锚点须存在且唯一、必现文字须落在**那一节**里；映射到不存在或已结案的残留算陈旧声明；同一残留只能声明一处。
- 新增映射表（2 行：`R-P11-6 → ## 3. → R-P11-6`、`R-36 → ### 3.1 → 不能作为发布件`）。
- 用户文档改了两处（**往说清方向**，不是往好看方向）：
  §3 原文末补「默认目录 `%LOCALAPPDATA%\Programs\XuanJiZi` 在本机受管环境下装不上（error 5），登记为 R-P11-6，仍未关闭」；
  新增 **§3.1**「当前磁盘上的交付载荷与 `release-manifest.json` 不一致（R-36）」，写明 5,677 文件 / 263,230,562 B
  与被声明 658 文件 / 62,011,457 B 的差别、载荷早于源码因此不含 11-19 起的修复、校验器按设计失败、以及「需要具名授权重建」。

### 108.3 验证

- 门现场：`doc=docs/user/known-limitations.md blocking_open=2 declared=2` → `RESULT: PASS`。
- 门测试 `tests/test_check_limitation_disclosure.py` **16 passed**（未声明、锚点不存在、必现文字只出现在别节、映射到未知残留、
  映射到已结案残留、重复行、必现文字过短、锚点重复、缺文件、真实仓库通过、参数缺失）。
- 电池升到 **48 门，45 pass / 3 known-fail**，`check_*` 覆盖 49 门已声明 / 0 未声明。

### 108.4 边界

本门只保证「用户能在对的那一节里看到一句明确的话」，**不判这句话是否充分**——例如 R-36 是否该连带说明
「已归档 r126 与你手上这个安装包不是同一件东西」，属人审。它也不检查 README、安装引导等其它用户可见面。

### 108.5 连带修复：插入章节打断了作业书的行级锚点

新增 §3.1 后 `docs/user/known-limitations.md` 的 `修复状态（2026-11-09，e378）…` 段从第 62 行移到第 72 行，
而 `r27-rebuild-playbook.md` 的 `<!-- machine-anchors: … known-limitations.md:62 -->` 仍指旧行
→ 电池里 `check_rebuild_readiness.py` 立刻报「锚点不可核」。已把 `machine-anchors` 与锚点表两处改成 `:72`，门转绿。

教训：**行号锚点是脆的**——任何在锚点上方插入内容的文档编辑都会打断它，而这类断裂只在跑对应门时才暴露。
本次因为电池每轮全跑而被当场抓住；若哪天它被移出电池，这类断裂会静默存在。

## 109. 用户文档里的仓库路径引用（e485，2026-11-21）

### 109.1 缺口

台账门只核本目录 11 份滚动文档，`check_doc_citations.py` 只核其中 7 份现行文档。
`docs/user/*.md` 与 `README.md` 是用户和运维照着做事的地方，里面的 `evidence/...json`、
`scripts/...py`、`installer/...py` 等引用**没有任何门看着**。

现场抓到一处：`docs/user/p11-packaging-checklist.md` 第 7 行把 e336 的证据写成
`evidence/e336-r126-install-execution-crossref.json`——该文件从未存在。e336 的真实产物是
`r126-install-execution-errata-20261105.md`（勘误正文）与 `evidence/e336-raw/r336-log-facts.json`
（逐次调用事实）。按清单找凭据的人会找不到那一份。

### 109.2 判据（只认带仓库前缀的显式路径）

- `evidence/` 开头 → 相对验收目录解析，必须存在；
- `scripts/`、`tests/`、`installer/`、`docs/`、`static/`、`knowledge-base/` 开头 → 相对仓库根解析，必须存在；
- 含 `...`、`*`、`{`、以 `/` 或 `http` 开头的 token 不检（它们不是具体文件）；
- `x.py::symbol`、`x.py --flag` 只核文件本身；
- 裸文件名（`app.js`、`release-manifest.json`）不检——裸名跨目录重名，判不准会制造假报。

输出 `docs= tokens= evidence= repo= unresolved=` 与 `RESULT:`。

### 109.3 处置与验证

- 修文档：把 e336 那处改成 `r126-install-execution-errata-20261105.md`（正文）+
  `evidence/e336-raw/r336-log-facts.json`（事实），两个路径都真实存在。
- 修完后 `docs=5 tokens=42 evidence=12 repo=30 unresolved=0` → `RESULT: PASS`。
- 门测试 `tests/test_check_user_doc_citations.py` 10 passed（缺失证据带行号、缺脚本、`::symbol`
  与 `--flag` 只核文件、省略号/通配/模板跳过、裸名与 URL 不检、`evidence/` 相对验收目录而不是仓库根、
  文档缺失、`main` 两种退出码、多文档计数）。
- 首版假报 2 条：`knowledge-base/bazi_kb.py::search_gejue` 与 `knowledge-base/case_retrieval.py --chart`
  被当成路径——加 `path_part()` 先切 `::` 与空白后消失。

### 109.4 边界

只证明「引用的文件存在」，不证明该文件内容支撑文档里那句结论；也不检查裸文件名与外部 URL。
用户文档里对**产物名**（安装器 exe、运行期生成的 jsonl）的引用因此仍在门视野外。

## 110. 环境变量的「默认值」也漂了（e486，2026-11-21）

### 110.1 缺口

第 43 道门 `check_env_contract.py` 只核对「代码读的键」与「`.env.example` 记录的键」集合一致，
**不核对默认值**。两者不同时，用户看示例是一个值、程序跑起来是另一个值，而且差异只在
「把示例复制成 `.env`」之后才生效——这比键缺失更隐蔽。

### 110.2 现场：三处真漂移

| 键 | 代码默认 | `.env.example` 原值 | 后果 |
|---|---|---|---|
| `BAZI_RATE_LIMITS` | `… /api/auth/login:10,60` | 少了 `/api/auth/login:10,60` | 照示例配置，登录端点失去单独的紧限流（回落到 `default:120,60`） |
| `BAZI_RATE_LIMIT_EXEMPT` | `…,/card,/api/card,/favicon.ico` | 少了 `/card,/api/card` | 照示例配置，命盘卡片页会被限流挡住 |
| `BAZI_RAG_VECTOR_MODE` | `auto` | `chroma` | 检索模式与代码默认不同 |

第一条是安全相关的：`config.py` 的默认值里专门给 `/api/auth/login` 留了紧预算并写了注释说明原因，
而示例文件漏了这一项。

### 110.3 处置

- 新增第 51 道门 `scripts/check_env_defaults.py`：解析代码里 `os.environ.get(key, <字面量>)` 与
  `_env_enabled/_env_float/_env_int/_env_str/_env_bool(key, <字面量>)` 的默认值，与 `.env.example` 比对；
  代码默认空串而示例给占位（`sk-your-…`）视为占位；默认值不是字面量（拼接、函数调用）计入 `unchecked` 不下结论；
  键在代码里有默认值但示例未记录也计入 `unchecked`（键覆盖由第 43 道门管）。
- 把 `.env.example` 三处补齐/改正为代码默认值（4,907 → 4,943 B），现场 `keys=49 compared=43 unchecked=14` → PASS。
- 测试 `tests/test_check_env_defaults.py` 13 passed（一致、漂移含键名与来源、包装函数、占位豁免、
  非字面默认计 unchecked、示例未记录计 unchecked、布尔归一、引号空白归一、缺文件、小写键忽略、
  注释行算记录、`main` 两种退出码）。

### 110.4 边界

只比字面量；`<key>` 形态、多值拼接、从别的环境变量派生的默认值都不判（计入 `unchecked`）。
也不判断示例值在生产上是否合适——只保证「示例说的」和「代码做的」是同一件事。

## 111. lint 到底是红的还是绿的：把噪声与真错误分开（e487，2026-11-21）

### 111.1 现场

`ruff check .`（仓库自己的 `ruff.toml`，E9/F821 基线）在完整工作树上报 **62 条错误**。
逐条看，它们全在两类东西里：`docs/acceptance/**/codex-review-*/pytest*/...` 里被刻意保留的坏代码副本
（评审证据），以及误落在仓库根的临时脚本 `.tmp_e338_docs2.py`。**项目源码本身是 0 条。**

但「全树红、源码绿」这个印象掩盖了一个真缺陷：`tests/test_sanming_publish_retry.py` 里
`real_replace` 未定义（F821，第 76 行）。原因是——该文件**从未被 git 跟踪**（`??`），
pre-commit 只看暂存区，而我只对当轮改动的文件跑过 ruff。三处都不覆盖它，于是它一路活到今天。

### 111.2 处置

- 修缺陷：在打桩前定义 `real_replace = mod.os.replace`（替身若不走 raise 分支必须落回真实行为）。
  原先那条路径只在「替身未被命中」时才会求值，所以测试一直是绿的——绿得没有意义。
- 清噪声：把根目录的 `.tmp_e338_docs2.py` 移进 `.tmp/`（它不是产品，也不该在根上被当成源码）。
- 新增第 52 道门 `scripts/check_python_lint.py`：项目源码 = `git ls-files '*.py'` ∪ 未跟踪但落在
  根级/`scripts/`/`tests/` 的 `.py`，再按 `is_project_source()` 剔除评审副本（`codex-review-*`）、
  `.tmp*` 一次性脚本与 ruff 的 `extend-exclude` 目录；对这些文件跑仓库 ruff 配置，要求 0 条错误。
- 现场：`files=687 errors=0` → `RESULT: PASS`。测试 11 passed。

### 111.3 两个实现坑（都真实撞到过）

1. 把 300+ 个文件路径一次塞进命令行 → `FileNotFoundError: [WinError 206] 文件名或扩展名太长`。
   改为按 40 个一批调用并聚合结果（测试用 95 个假文件断言 3 次调用）。
2. 一开始用 `rglob("*.py")` 收集，把 `.venv/`、根目录 `evidence/`（42,797 个 py 留档）全扫进来
   （43,849 个文件，且命中 venv 里第三方库的 F821）。改用 git 清单 + 源码根白名单后是 687 个。

### 111.4 边界

只证明这些文件在 E9/F821 基线上干净；不管代码风格，不替代 CI 的 `ruff check .`（CI 面对已提交的树），
也不覆盖 `docs/` 下的证据副本——它们是证据，被刻意保留原样。

## 112. 受影响测试映射把「报告脚本」当成了测试（e488，2026-11-21）

### 112.1 缺口

`scripts/affected_tests.py` 是 CI 的 `affected-tests` 阻塞式快速门禁：把 `git diff` 的路径映射成
最小 pytest 文件列表。这张映射表是手写的，此前**没有任何门**检查它指向的东西是不是真的测试。

它的目录映射写着：`knowledge-base/` 改动 → `tests/test_bazi_kb.py`、`tests/test_gejue_search.py`、
`tests/test_bingyao.py`。但后两个**不是 pytest 测试**：打开看只有 `run()`——计算病药自洽率
（≥95%）与歌诀检索准确率（≥80%），打印结论并写 `*_report.json`，没有任何 `def test_*`。
`pytest --collect-only` 对它们收集到 **0 个节点**。

后果：改 `knowledge-base/` 时快速门禁选中三个文件，真正断言的只有 `test_bazi_kb.py` 一个；
pytest 因为其余文件仍有节点而退出 0，**CI 显示通过**。「病药自洽率 ≥95%」「歌诀检索准确率 ≥80%」
这两条结论从未进入任何门禁，只在有人手工跑脚本时才算过。

### 112.2 处置

- 新增第 53 道门 `scripts/check_affected_tests_map.py`：映射结构非空；每条映射的测试文件、模块源文件、
  目录前缀、触发文件都存在；目录映射里除 `FULL_SUITE` 不得出现未知标记；**每条映射的测试文件用
  `pytest --collect-only` 至少收集到 1 个节点**（`--no-collect` 可只做静态检查）。
- 在 `affected_tests.py` 里把两个报告脚本移入新表 `NON_PYTEST_SCRIPTS`（附注释说明它们不是测试），
  目录映射只留 `tests/test_bazi_kb.py`；门会核 `NON_PYTEST_SCRIPTS` 的文件存在、不与测试映射重叠、
  且**收集数必须为 0**（真收集到节点就该挪回测试映射）。
- 登记残留 **R-45**：这两项准确率断言仍未被任何自动化执行，改成 pytest 断言还是降级为人工报告脚本，
  需要裁定（涉及阈值与判定语义）。
- 现场：`modules=5 dirs=3 tests=14 triggers=3 nodes=286` → `RESULT: PASS`；门测试 18 passed。

### 112.3 边界

只证明「映射指向的文件存在且能收集到测试」，不证明这些测试能发现对应模块的缺陷，也不运行测试本体
（只跑 `--collect-only`）。`NON_PYTEST_SCRIPTS` 里的脚本仍然没有门禁覆盖——它们的存在只是被如实记录，
不是被验证。

## 113. CI 里有三条步骤，本地 53 道门都不跑（e489，2026-11-21）

### 113.1 缺口

`.github/workflows/ci.yml` 的 `test` 作业跑：`ruff check .`、**`mypy`**（增量白名单 `mypy.ini`，8 个文件）、
`python knowledge-base/bazi_kb.py --build`、`pytest tests/ --ignore=tests/test_e2e.py`、
`python quality/llm_quality_test.py`，以及 Docker 构建。

本地 53 道门里：ruff 基线有门（第 52 道）、pytest 有门、`affected_tests.py` 的映射有门（第 53 道）；
但 **`mypy` 没有任何门跑**，`bazi_kb.py --build` 与 `quality/llm_quality_test.py` 也没人核它们还在不在。
白名单里 8 个文件一旦出现类型错误，CI 会红，而本地「电池全绿」——这正是 e450 那类「门存在但没跑」的反向版本。

### 113.2 处置：第 54 道门 `scripts/check_ci_steps.py`

1. 静态：解析 `ci.yml` 每个 `run:` 块（含 `- run: |` 与内联两种写法），抽出 `python <path>.py`
   与 `--ignore=<path>` 的路径，逐个核存在；`ruff check .` 与 `mypy` 这两个兜底步骤被删掉也算失败。
2. 动态：本机装了 mypy 就按仓库 `mypy.ini` 真跑一遍，要求 0 issues；没装就报 `unchecked`
   （不假装通过），并说明 CI 上仍然会跑。

现场：`scripts=4 mypy=pass` → `RESULT: PASS`；门测试 11 passed。
实测 mypy 在当前工作树 **2.47 秒、0 issues**，所以这条检查的代价可以忽略。

### 113.3 边界

不执行 Docker 构建（需要网络与特权），也不重跑 CI 的 pytest 步骤（套件与 affected-tests 门已覆盖）。
它证明的是「CI 引用的路径都在、CI 的类型检查在本机也能过」，不证明 CI 云端真的绿——
云端状态只能由 CI 平台自己给。

## 114. e488 裁定的三项落地：歌诀真断言、病药措辞、映射门返回码（e490，2026-11-21）

### 114.1 歌诀检索：从「打印百分比」变成阻塞式回归门

- 把 `tests/test_gejue_search.py` 重构为「可复用计分函数 + 手动报告入口」：查询集提升为模块级
  `QUERIES`（50 条，冻结不动），阈值 `THRESHOLD = 80`，新增 `score(queries, searcher)` 与
  `meets_threshold(hits, total)`。`score()` 不写任何文件；`run()` 仍保留并继续输出
  `tests/gejue_search_report.json`。
- 口径按裁定：每题 **Top-1 类别相符**，或 **Top-3 结果里含任一期望标签**，计为命中；
  空题集抛 `ValueError`；检索返回空结果计为未命中；比较用整数（`hits * 100 >= 80 * total`）。
- 新增 `tests/test_gejue_retrieval_gate.py`（8 passed）：真实检索的阈值断言（并钉住题量 50，
  防静默删题）+ 低于阈值、80% 边界、空结果、空题集、类别与标签同时命中只算一次、整数比较边界。
- **实测（50 条）**：Top-1 类别命中 48/50 = 96.0%，Top-3 标签命中 22/50 = 44.0%，
  实用准确率（类别 OR 标签）**50/50 = 100.0%**，门为绿。该结论只适用这 50 条查询。
- 该测试已接入 `scripts/affected_tests.py` 的 `knowledge-base/` 目录映射：改知识库时它会被选中并真断言。

### 114.2 病药：保留为人工标注汇总，措辞更正

- 事实：`tests/test_bingyao.py` 把案例数据里预填的 `self_consistent` 直接赋给判定结果，
  所以它统计的是**样本标签比例**，不是系统答案质量——系统输出变了这个数也不会变。
- 按裁定保留为人工汇总，并更正措辞：模块 docstring 说明「不是产品质量门」，
  输出改为「样本标签汇总（人工标注，不是系统输出评测）」「样本标注自洽比例」。
- **实测**：`93.8%`（30 条里 28 条标注自洽，B016/B017 标注为不自洽）。也就是说，
  原先那句「自洽率 ≥ 95%」在样本标签层面**也没有达到**，它从来不是通过标准，只是打印了一行 BELOW。
- 升级为产品门需要分别取得系统实际输出与独立参考、并能在扰动系统输出时观察到分数变化——未获批。

### 114.3 映射门：补 pytest 返回码判据

- `collect_counts()` 现在返回 `(counts, problems)`：返回码 `0`（正常）与 `5`（一个测试都没收集到）算正常；
  `2/3/4`（收集/导入/内部错误）判失败，输出 `pytest 收集失败（rc=…）` 与 stderr 末几行，并点名在
  stderr 里出现的映射文件——这正是裁定指出的漏口：正向文件有节点、被排除的报告模块导入失败时，
  旧逻辑会把该错误读成「预期零节点」。
- `evaluate()` 先把收集问题并入结果，再跑静态与节点检查。
- `check_static()` 现在显式拒绝**目录映射的空列表**（`是空列表：该目录下的改动将静默落到兜底子集`）。
- `--no-collect` 仍只做静态检查（不调用 pytest）。
- 测试从 18 条增至 **22 passed**：新增「混合批次收集失败必须 FAIL 并带 rc 与诊断」「evaluate 合并收集问题」
  「目录映射空列表被拒」「零节点报告脚本仍通过静态检查」。

### 114.4 边界

- 歌诀门只证明这 50 条查询在冻结口径下达标；不证明检索对任意提问有效，阈值不外推。
- 病药仍不是门；它现在只是**措辞正确**的人工汇总，且实测低于它自己宣称的 95%。
- 映射门只证明「映射文件能收集且能报错」，不证明这些测试能发现缺陷。

## 115. CI 的 lint 步骤在这棵树上会红（e491，2026-11-21）

### 115.1 缺口

第 52 道门只核「项目源码」的 E9/F821 基线，`scripts/check_ci_steps.py` 只核 CI 步骤存在且 mypy 能跑。
没人验证过 **CI 实际执行的那条命令**——`ruff check .`——在**整棵树**上是否通过。
`ruff.toml` 的 `extend-exclude` 只排除 `.tmp`、`.cache`、`benchmark/outputs` 等运行产物，
没有排除 `docs/acceptance/**/codex-review-*/…` 这些**评审副本**。

### 115.2 现场

`ruff check .` 报 **51 条**错误，产品源码 **0** 条，其余全部落在评审副本里：
`codex-review-20261029-*`/`-20261030-*`/`-20261120-e466` 等目录下的 `p8_reconcile.py`（`invalid-syntax`）
与 `api_server.py`（`F821 _import_tool`）。这些目录是评审留下的**证据**，被刻意保留原样。

也就是说：提交推送（A 项）一旦获批，`.github/workflows/ci.yml` 的 `Lint (ruff)` 步骤会在这份树上失败，
M2 需要的「CI 通过」证据不成立。这与产品代码质量无关，但它确实是交付面上的一个坎。

### 115.3 处置

- 新增第 55 道门 `scripts/check_ci_lint_scope.py`：真跑一次 `ruff check .`，按路径把错误分成
  「评审副本 / 证据目录」与「产品源码」两类；产品源码有错 → 逐条点名（真缺陷）；
  只有评审副本出错 → 同样 FAIL，但信息直接指向 **R-46**（提交前须裁定排除还是清理）。
- 解析器要同时吃两种行形（普通错误 `F821 …` 与语法错误 `invalid-syntax: …`）——首版只认前一种，
  33 条 vs ruff 自报 51 条，被「解析数与自报数不一致」这条自检抓住。
- 新增残留 **R-46**（open / defect / high / P12 / 不阻断，`evidence_ids:["e491"]`）。
- 该门在电池里登记为 `known-fail:R-46`，症状写死为「CI 的 ruff check . 会红」——
  这不是「按设计失败」，是**已知且待裁定的红**；R-46 关闭后本门应转 PASS，届时电池条目要改回 `pass`。
- 测试 `tests/test_check_ci_lint_scope.py` 13 passed（干净通过、只有评审副本错、产品错点名、
  语法行解析、自报数不符、`--no-run` 空输出、两类混报、路径归类参数化、真实树跑通）。

### 115.4 边界

只跑 lint 这一步，不代表 CI 其它步骤；不修改 `ruff.toml`——排除证据目录属配置变更，需具名授权。
门也不会替裁定选边：排除、清理、或把证据目录移出仓库，三条路都能让它转绿。

## 116. 「名字叫 test_」不等于「被当成测试执行」（e492，2026-11-21）

### 116.1 缺口

一个文件算不算测试，只取决于两件事：名字匹配 pytest 的 `python_files`，且里面有能收集到的 `test_*` 节点。
只满足第一条的文件会静默消失——它在目录里、名字以 `test_` 开头、CI 从不报错，而它声称的门槛
（「一致性 ≥90%」这类里程碑）从来没在任何一次运行里被执行过。

既有两道门都盖不住这一类：`scripts/check_skip_inventory.py` 只查文件里的 skip 站点；
`scripts/check_affected_tests_map.py` 只查映射点到名的文件（e488 正是这样漏掉两项）。

### 116.2 现场

全量 `pytest tests --collect-only -q` 收集 **4333** 个节点；`tests/` 下 `test_*.py` 共 **316** 个，
其中 **3** 个一节点都收集不到：`tests/test_bingyao.py`、`tests/test_gejue_search.py`（已有 R-45，e488 登记），
以及此前**不在任何清单/残留/门禁**里的 `tests/test_consistency.py`。

后者 142 行，只有 `validate_consistency(patterns_data)` 与 `run()`：读 `tests/test_patterns.json`（52963 B），
按 `consistency >= 90` 打印 PASS/BELOW（实测 97.3%），并**顺带写回被 git 跟踪的
`tests/consistency_report.json`**。跑完之后 blob 与 HEAD 相同，所以 git 不报改动——
「跑一下自检」= 一次不留痕迹的数据改写，而它自身从未被当作测试执行。

### 116.3 处置

- 新增第 56 道门 `scripts/check_test_file_collection.py`：全量文件名 ↔ 一次 `--collect-only` 的实际收集数 ↔
  `ZERO_NODE_DECLARED` 声明表（写明为什么不能是 pytest 测试 + 指向一条 open 残留）↔
  `affected_tests.py` 的 `NON_PYTEST_SCRIPTS`，五方对齐；`--no-collect` 仍只做静态检查。
- 声明过期（文件现在能收集到节点）、残留已关闭、残留不存在、缺 reason/residue、两处口径不一致 —— 全部 FAIL。
- 新增残留 **R-47**（open / declared_gap / medium / 不阻断，不写 `phase` 字段，
  进「未归阶段的未验收残留」小节）。
- 门测试 `tests/test_check_test_file_collection.py` **20 passed**。首跑 8 failed 两个根因：
  ①夹具改成把声明表落盘、求值读同一份（此前用例改的是 `_repo(declared=…)`、求值却回落到另一份默认表）；
  ②pytest 节点 id 相对 **rootdir** 打印，而 `tmp_path` 落在仓库内会把 rootdir 拉回上层 `pytest.ini`，
  节点变成 `repo/tests/…` → 命令行加 `--rootdir <root>` 且匹配改为「以相对路径结尾」。

### 116.4 边界

只证明「文件是否被收集到」，不证明收集到的测试是否有效，也不替 R-47 裁定「改成 pytest 断言
还是与 R-45 一起降级为人工报告脚本」。门不跑全量测试，只跑一次 `--collect-only`（本机约 10 s）。
## 117. 待裁清单比残留登记表旧（e493，2026-11-21）

### 117.1 缺口

残留登记表每轮都在长（现在 73 条 / open 34），但 `adjudication-request-*.md` 的 §2 是按 2026-11-19 那批
写死的。e474–e492 新发现的 R-37、R-39、R-40、R-41、R-42、R-46、R-47 因此**既没被关闭、也没被问**，
执行方只能把它们挂在 `known-fail` 与声明表里。

### 117.2 现场

本轮把 34 条 open 残留逐条过了一遍（字段 `phase`/`severity`/`blocks_delivery`/`owner`/`clear_when`/`next_action`）：

- C 类（要改被跟踪数据）：R-04、R-05、R-18、R-26、R-43、R-44；
- E 类（要改产品源码）：R-27、R-28、R-37、R-39、R-40、R-41、R-42；
- B 类（要花钱外呼）：R-P06-7、R-P08-1、R-P09-1；
- 外部资源：R-P11-1、R-P11-4、R-P11-6、R-30、R-35、R-P10-2、R-P03-1；
- 等独立复核/口径裁定：R-15、R-17、R-20、R-21、R-32、R-45、R-46、R-47、R-P07-2。

结论：**没有一条能在现有授权下关闭**。顺带发现矩阵未归小节收尾句写「17 条」（第 129 批改成「18 条」），
而实际 bullet 与 registry 里无 `phase` 的 open 残留都是 20 条——`check_phase_matrix.py` 只重算阶段行集合，
不数这条小结，所以一直 PASS。

### 117.3 处置

在 `adjudication-request-20261119-r156.md` 的 §3 之前插入 **§2B**（11417 → 15347 B），表格 8 行：
7 项缺口 + 无 `phase` 残留归属，每行「现状（可复算）/ 需要什么裁定 / 批准后执行方会做什么」，并在表后注明
这 7 项不改变 §1 的机械数字、`ruff.toml` 与 `tests/test_consistency.py` 至今未被改动、可按行逐项批准。
矩阵计数校正为 20 并写明「gate 不数这条小结」。两份文档走 `revise_artifact_hashes.py --registered-by e493`。

### 117.4 边界

只把缺口**列出来交给裁定**，不代表任何一项被批准；§2B 的措辞不预设结论，也不给建议优先级——
优先级属于用户判断。本条不产生新的门，因为「待裁清单是否覆盖全部缺口」目前没有机械判据。


## 118. 授权批次的执行顺序与凭证链（e494，2026-11-22）

118.1 触发：用户对 `adjudication-request-20261119-r156.md` §2B 的四项给出具名选择。裁定落文件
（`2026-11-22-user-r199-four-approvals-adjudication.md`）后才动手；「推荐」两字不等于授权。

118.2 顺序（本轮实际走的，可复用）：①按项改代码与测试，逐项跑出可复算输出 → ②`evidence/e494-raw/`
原样落盘（子进程 `PYTHONIOENCODING=utf-8`，**不要**按 cp936 解码电池输出）→ ③改 registry（翻 resolved 必须
带 `resolved_by`，且指向的证据 id 稍后必须在台账存在）+ 补 phase → ④重算阶段矩阵并跑 `check_phase_matrix.py`
→ ⑤写实施记录与四份台账 → ⑥立 eNNN 条目（含 raw 与文档）并升水位线 → ⑦`revise_artifact_hashes.py`
修脚本/JSON/矩阵/身份记录/skip 清单/SSE 收据，`refresh_rolling_hashes.py` 刷滚动文档 → ⑧`check_doc_state_claims.py
--write` 后再 refresh 一次 → ⑨重录 `source-identity.json`（源码真变了就必须重录，不许手改单条）→
⑩电池终跑至 `RESULT: PASS`。

118.3 20 条无 `phase` 残留的归属（按 `next_action` 实际相位，不按字面关联）：

| phase | 残留 |
|---|---|
| P03 | R-44 |
| P05 | R-04、R-05、R-15、R-18、R-20、R-21、R-26 |
| P06 | R-P06-7 |
| P07 | R-17 |
| P08 | R-P08-1 |
| P09 | R-P09-1、R-45、R-47 |
| P10 | R-27、R-28、R-42、R-P10-2 |
| P11 | R-P11-1、R-P11-4 |
| P12 | R-30 |

118.4 边界：本轮是「按裁定改代码」，不是「交付验收」。改完源码后 `source-identity.json`、SSE 收据与
release-manifest 的关系必须重新自洽，否则账面上的旧通过结论会替新代码背书——这正是 e463 立
`check_source_identity.py`、e461 立 SSE 绑定的原因。

## 119. 重解析点守卫到底卡在哪（e495，2026-11-22）

119.1 现场（命令与原始输出见 `evidence/e495-raw/r42-junction-probe.txt`）：

```
.venv/Scripts/python.exe -m pytest tests/test_a_track_safety.py::test_prepare_base_rejects_junction \
    tests/test_a_track_safety.py::test_resolve_out_rejects_junction_escape \
    tests/test_f_completion_matrix.py::test_resolved_outside_tests_rejected -q -rs
→ ..s  2 passed, 1 skipped in 0.55s
```

119.2 判定链：

| 事实 | 证据 |
|---|---|
| junction 用例可跑 | 两条均 PASS（`mklink /J`，毫秒级） |
| symlink 用例跳过 | `tests/test_f_completion_matrix.py:179` → `本机不允许创建符号链接` |
| 不是权限不足（管理员） | `IsUserAnAdmin()=1`，仍 `WinError 1314` |
| 是令牌缺特权 | `whoami /priv` → `SeCreateSymbolicLinkPrivilege  Disabled`；`AdjustTokenPrivileges` → `ERROR_NOT_ALL_ASSIGNED=1300` |
| 开发者模式未开 | `reg query …\AppModelUnlock /v AllowDevelopmentWithoutDevLicense` → rc=1 找不到 |

119.3 结论：R-42 的旧表述「建链接需管理员权限或开发者模式，本机不能执行」只对了一半，且原因写错了。
正确表述是「只差 `os.symlink` 一条；卡点是符号链接特权或开发者模式，与管理员身份无关」。

119.4 三个可裁定选项（执行方不自选）：(a) 开启开发者模式后重跑；(b) 用可授予该特权的令牌重跑；
(c) 批准把该用例的链接方式改为 junction 的等价写法（改测试代码）。任一选项完成后，R-42 按
`resolved_by` 关闭并把做法写回本节。

## 120. 把「本机不支持」换成不依赖特权的等价构造（e496，2026-11-23）

### 120.1 缺口

`tests/test_f_completion_matrix.py::test_resolved_outside_tests_rejected` 原本靠 `os.symlink` 把夹具里的测试文件指向仓外文件，从而验证 `scripts/check_f_completion_matrix.py:113` 的 realpath 拒绝分支。本机令牌不持有 `SeCreateSymbolicLinkPrivilege`（e495 实测 `WinError 1314`、`AdjustTokenPrivileges` 返回 1300），用例长期 `pytest.skip`——守卫逻辑存在，但每轮都没被执行。

### 120.2 现场（可复算）

- 有特权环境：`os.symlink` 成功，夹具里的 `test_link.py` 指向仓外文件。
- 本机：`os.symlink` 抛 `OSError`；改为在夹具 `tests/` 下建目录 junction（`escape`）指向仓外目录（`elsewhere_pkg`），证据引用改成该 junction 内的同名文件。
- 两条路径都满足 `target.is_file()` 为真、`target.resolve()` 落在 `tests/` 之外，因此命中的是同一行判断，不是另写一套断言。

### 120.3 处置

`_make_junction()` 用 `cmd /c mklink /J`（不需要符号链接特权，e495 实测两条 junction 用例本机通过）。用例在 `except (OSError, NotImplementedError)` 里重建仓库夹具并建 junction；`mklink` 也失败时才 `pytest.skip`（此时是「两种构造都不可用」，属于真实环境限制）。用户裁定 (c) 见 `2026-11-23-user-r202-r42-junction-approval.md`。

### 120.4 边界

守卫逻辑、断言、系统配置一律未改；只换制造逃逸路径的手段。R-42 的 `clear_when` 要求「真实跑通并留证」，本批用 `3 passed / 0 skipped` 满足。整体仍 NOT_ACCEPTED。
## 121. 磁盘载荷比源码旧：缺的是哪 4 个文件（e497，2026-11-23）

### 121.1 现场

`scripts/verify_release_manifest.py` 现在报 **11 条 failure**（e464 时 10 条）。多出来的一条是
「运行时可达但未列入清单: `bazi_report_validator.py`」：e494 把 `bazi_report_validator` 接线进
`api_server.py` 的聊天流（模块级 `import`，见 `api_server.py:57`），它因此成为运行时可达模块，而载荷清单
是 r126 时点生成的，里面没有它。这不是新缺陷，是同一处失配（R-36）多出一行。

### 121.2 漂移表（只列比载荷新的运行时文件）

载荷 `dist/XuanJiZi/XuanJiZi.exe` 构建于 **2026-11-17 17:53:49**。其后被改的运行时文件共 4 个：

| 文件 | 修改时间 | 对应残留/修复 |
|---|---|---|
| `api_server.py` | 2026-11-22 09:45:12 | R-31 归属校验、R-37 绝对路径、R-41 校验提示与 RAG 注入 |
| `data_store.py` | 2026-11-22 09:29:43 | R-39 `restore_from` 原子换入 |
| `static/js/auth.js` | 2026-11-20 17:14:56 | 前端会话鉴权 |
| `static/js/api.js` | 2026-11-18 17:37:15 | 前端 API 层 |

清单侧对照：声明 `491734fa99c3…` / 62,011,457 B / 658 文件；实测 `387544ca16e9…` / 263,230,562 B / 5,677 文件；
摘要 `597e3070…` vs `bb133887…`。

### 121.3 代价

要让 `verify_release_manifest.py` 现场 0 failure，只有一条路：在授权下重建载荷并重算清单（F 项）。
重建会把上表 4 个文件与 `bazi_report_validator.py` 一并带进去；`app.spec` 的 `hiddenimports` **不用动**，
因为该模块是静态 import，PyInstaller 自己会跟。

### 121.4 边界

本轮只跑只读校验、只记证据：没有构建、没有改载荷、没有改 `app.spec`、没有提交。R-36 保持 open，
`blocks_delivery` 仍为 true。
## 122. r128 候选为什么是 372 MB：训练栈进了包（e498，2026-11-23）

### 122.1 现场

`dist/XuanJiZi` 树 5,677 文件 / 874,495,340 B，其中 `_internal` 下：

| 目录 | 字节 | 文件 |
|---|---|---|
| `torch` | 378,445,842 | 2,317 |
| `transformers` | 46,151,934 | 1,982 |
| `onnxruntime` | 35,319,800 | 3 |
| `numpy.libs` | 20,980,816 | 2 |
| `matplotlib` | 14,368,754 | 211 |
| `sklearn` | 12,612,071 | 391 |
| `grpc` | 11,387,751 | 5 |
| `tokenizers` | 7,395,328 | 1 |

ML/训练栈合计 505,681,480 B，占整棵树 **57.8%**。`build/r128/app/Analysis-00.toc` 有 **9,570 行**含 `torch`，
不是统计口径问题，是真的被 PyInstaller 收进来了。

### 122.2 与 r126 同口径对照

| 面 | r126 | r128 候选 |
|---|---|---|
| 载荷树 | 172,019,020 B / 658 文件 | 874,495,340 B / 5,677 文件 |
| 载荷 exe | 62,011,457 B | 263,230,562 B（`387544ca16e9…`） |
| 安装包 | 89,642,996 B | 372,717,150 B（default）/ 372,717,159 B（noreg） |

安装包 4.16×、载荷树 5.08×。r128 的身份在 `dist/installer/manifest-20261117r128{,-noreg}.json` 里是自洽的
（`payload_mtime` 2026-11-17 17:53:49、`freshness_ok` true、`app_exe_sha256` 与磁盘一致），坏的不是身份，是体积。

### 122.3 根因为什么没定

源码对 ML 栈的引用**都是函数级**（`case_dense_index.py:62`、`case_index.py:229`/`498`、`case_reranker.py:17`、
`knowledge-base/case_retrieval.py:427`/`498`），按静态可达性不该被收进来。缺的是 r128 构建时的 spec 快照与构建日志
（`build/r128/app/` 只有 `.toc` 与 `warn-app.txt`，没有 spec 副本），不排除当时用带 `--collect-*` 或额外
`hiddenimports` 的命令构建。在没有快照的情况下把它写成结论就是编造，故只登记事实与两种收口方式。

### 122.4 收口

随 F 项一并裁定：(a) 接受 372 MB，把体积写进交付说明与 M2 流程；(b) 让构建排除训练栈后重建，载荷树回到 r126 量级并留证。
两种都需授权，执行方不自改、不构建。已登记 **R-48**（open / release / medium / P11 / 不阻断功能正确性）。
## 123. 372 MB 的根因在打包清单，不在源码（e499，2026-11-23）

### 123.1 因果链

`build/r128/app/xref-app.html` 是 PyInstaller 自己写的 import 图，只读解析即可看到：

```
case_retrieval  →  chromadb  →  chromadb.utils.embedding_functions.*  →  sentence_transformers  →  transformers  →  torch
                                     onnxruntime  ←  chromadb / transformers.onnx
```

起点是 `app.spec` 的 `hiddenimports`：工作树版本为了让 `api_server._import_tool` 能加载
`knowledge-base/case_retrieval.py`，把 `case_retrieval` 加进了 hiddenimports。
**PyInstaller 会分析模块内的函数体 import**，所以 `case_retrieval.py` 里写在函数内的
`import chromadb` 照样被收集，进而被 chromadb 的 embedding_functions 拉进 sentence_transformers → transformers → torch。

这不是「源码多了模块级 import」——e499 复查过，根目录与 `knowledge-base/` 下所有对训练栈的 import
都写在函数里（`case_dense_index.py:42/62`、`case_index.py:229/498/818`、`case_reranker.py:17`、
`knowledge-base/case_retrieval.py:427/498/644/662`）。

### 123.2 与 r126 的差别就在 spec

`git diff app.spec`（未提交）显示：`pathex` 加了 `knowledge-base`；`hiddenimports` 加了
`case_retrieval`/`bazi_kb`/`zeri`/`liunian_calendar`/`name_analysis`/`name_wuxing_data`/`hehun`/`chart_to_image`/`report_to_pdf`，
并把 `matplotlib`/`numpy` 从 `excludes` 移到 `hiddenimports`。r126 用的是 HEAD 版 spec（没有 `case_retrieval`），
所以 172,019,020 B / 658 文件的载荷里没有训练栈。

包体量对照（MB，`evidence/e499-raw/r126-vs-r128-packages.txt`）：

| 包 | r126 | r128 |
|---|---|---|
| torch | absent | 360.9 |
| transformers | absent | 44.0 |
| onnxruntime | absent | 33.7 |
| sklearn | absent | 12.0 |
| matplotlib | 13.7 | 13.7 |
| numpy | 6.0 | 6.0 |

450.6 MB 的差额全部来自训练栈。

### 123.3 「排除训练栈」在运行时站得住

`evidence/e499-raw/no-ml-runtime-probe.txt`：在 `sys.meta_path` 装拦截器，让 torch/transformers/
sentence_transformers/chromadb/onnxruntime/sklearn/scipy/pandas 一律 ImportError，然后按产品入口走：

- `import api_server` 通过，`GET /api/health` → 200 `{'status': 'ok'}`；
- `case_retrieval.CaseRetriever().chroma_available == False`（降级不崩），`build_index()` → None；
- `case_dense_index`、`case_reranker`、`chart_to_image`、`auto_analyzer` 均可导入。

原因在产品设计本身就允许：向量/稠密分支由 `BAZI_RAG_VECTOR`（默认关闭）等开关控制，且每处 `import chromadb`
/ `from sentence_transformers import ...` 都有 `except ImportError` 兜底。所以 (b) 不是「砍功能」，是把
默认关闭的可选分支从载荷里拿掉。

### 123.4 收口

(a) 接受 372 MB：写进交付说明与 M2 流程，改的是文档与承诺；
(b) 排除训练栈重建：`app.spec` 的 `excludes` 加 `torch`/`transformers`/`sentence_transformers`/`onnxruntime`
（`sklearn` 可留可不留，只 12 MB），保留 `case_retrieval` 声明，重建后体积应回到 r126 量级。
两种都要 F 项授权；执行方本轮只取证据，不改 spec、不构建。已登记 **R-48** 并补入根因。
## 124. 体积不是一个问题，是两个机制叠加（e500，2026-11-23）

### 124.1 机制一 · 训练栈进包

按包级字节差分（`evidence/e500-raw/package-size-delta.txt`），`_internal` 里训练栈相关目录合计 **494,916,753 B（472.0 MB）**：
torch 360.9 MB、transformers 44.0 MB、onnxruntime 33.7 MB、sklearn 12.0 MB、grpc 10.9 MB、tokenizers 7.1 MB，
外加 torch/safetensors/regex/scikit_learn/huggingface_hub/onnxruntime 的 dist-info 与 dependent 包。

`build/r128/app/PYZ-00.toc` 里训练栈的**纯 Python 模块**（torch/transformers/sympy/sklearn/networkx/huggingface_hub/
tokenizers/safetensors/onnxruntime）合计 117,409,493 B（112.0 MB），PYZ 整体 162.0 MB。
链条见 §123：`case_retrieval` → `chromadb` → `sentence_transformers` → `transformers` → `torch`。

### 124.2 机制二 · 同一批二进制被打包两遍

| 证据 | 值 |
|---|---|
| `EXE-00.toc` 含 `torch` 的行数 | 4,874 |
| `COLLECT-00.toc` 含 `torch` 的行数 | 4,874 |
| 载荷 exe | 59.1 MB → 251.0 MB（+201,219,105 B） |

`app.spec` 里的实参是 `EXE(pyz, a.scripts, a.binaries, a.datas, [], …)`，没有 `exclude_binaries=True`，
所以 `a.binaries`/`a.datas` 既进 exe 的 PKG、又经 `COLLECT` 进 `_internal`。PyInstaller 的 onedir 标准写法是
`EXE(pyz, a.scripts, [], exclude_binaries=True, …)`，`a.binaries`/`a.datas` 只交给 `COLLECT`。

这也解释了为什么 r126 的 exe 只有 59.1 MB：不是它做对了，是它的载荷里没有 472 MB 的训练栈可供重复。

### 124.3 修好两处的估算

```
874,495,340  −  494,916,753（训练栈）  −  201,219,105（exe 内重复二进制） ≈  178,359,482 B（178 MB）
```

r126 是 172,019,020 B。即两点都修好即可回到 r126 量级，安装包大概回到 90–110 MB 区间（具体取决于压缩率，需构建实测）。

### 124.4 边界

执行方本轮只读统计，未改 `app.spec`、未构建、未删载荷。修法已写成两条可执行改动（`excludes` 加四个训练栈包；
`EXE(...)` 加 `exclude_binaries=True` 并把 binaries/datas 只留 `COLLECT`），但都要 F 项的构建授权，且修完必须重建并重新留证，
不能拿现在的 r128 载荷当交付物。

## 125. 载荷能跑，但它每次启动要解包 611 MB（e501，2026-11-23）

**125.1 现场。** 绕过清单，直接启动 `dist/XuanJiZi/XuanJiZi.exe`，把 `BAZI_DB_PATH` 与 `TEMP`/`TMP`
都指到仓库内 `.tmp` 下（不动用户数据目录），轮询 `http://127.0.0.1:8123/api/health`：

| 次 | 首次 200 耗时 | 退出码 | 结果 |
|---|---|---|---|
| 1 | 20.8 s | 被 `taskkill /T /F` 终止 | 200 `{"status":"ok","version":"1.0.0"}` |
| 2 | 16.1 s | 同上 | 200 |
| 3 | 15.1 s | 同上 | 200 |

失败项一个都没有出现——清单里「缺失 `VCRUNTIME140.dll` / `VCRUNTIME140_1.dll`」并没有让载荷起不来。

**125.2 代价在别处。** 每次启动后 `.tmp/payload-temp` 里出现 `_MEI…` 目录，实测
**5,676 个文件 / 611,264,778 B**；`.tmp/payload-run/bazi.db` 266,240 B 正常落库。原因是
`app.spec` 的 `EXE(pyz, a.scripts, a.binaries, a.datas, …)` 缺 `exclude_binaries=True`：
exe 内嵌了二进制与数据，于是它既是 onedir 的启动器、又是自解包归档，同一批文件在 `_internal`
与 exe 里各存一份（见 §124 机制 ②）。

**125.3 处置。** 归入 R-48 的 (b)：`excludes` 排掉训练栈 + `EXE(..., exclude_binaries=True, …)`。
验收口径因此多两条：构建产物启动后 TEMP 不再出现 611 MB 级解包；首响应时间明显低于本节的
15.1–20.8 s 基线。

**125.4 边界。** 本节只证明「载荷能起、能答健康检查」，不证明业务链路可用（未登录、未排盘、
未生成报告，也没有触达任何外部 API）；三次都在同一台机器、磁盘已有缓存，冷机数字只会更差而不是更好。

## 126. 载荷算的盘和源码一样吗（e502，2026-11-23）

**126.1 方法。** 同时起两个服务：`dist/XuanJiZi/XuanJiZi.exe`（r128 载荷，端口 8123）与
`.venv/Scripts/python.exe -B api_server.py`（当前源码，端口 8124）。两者各自使用隔离的
`BAZI_DB_PATH`、`TEMP`、`TMP`，`DEEPSEEK_API_KEY`/`ANTHROPIC_API_KEY` 置空，保证不外呼。
同一 `BirthInfo` 分别 `POST /api/chart`，把返回 JSON 里 `chart_id`、`created_at`、
`generated_at`、`timestamp`、`elapsed_ms`、`duration_ms` 去掉后逐字段比较。

**126.2 样本与结果。** 三个边界样本：1984-02-15 08:30 男 北京、1999-12-31 23:45 女 上海
（年界临界时辰）、2020-02-29 00:05 男 广州（闰日）。三次都是两侧 200，且**去掉易变键后完全一致**
（差异列表为空）。两次独立运行结论相同；载荷侧 `/api/health` 就绪耗时 16.7 / 17.6 / 18.6 s，
源码侧 0.0 s 级（本就常驻）。

**126.3 这说明什么。** r128 载荷的排盘引擎与当前源码等价，不是「打不开」或「算错」；R-36 的 11 条
failure 属于清单账与体积/启动开销，优先级应据此调整。**但不能反过来说载荷等于当前交付**：它构建于
2026-11-17，不含 R-31（`api_server.py` 相对路径崩溃）、R-37（`BASE_DIR` 静态目录）、R-39
（`restore_from` 原子换入）、R-41（聊天流校验/RAG 接线）之后的修改——排盘等价，链路不等于等价。

**126.4 边界。** 只覆盖 `/api/chart` 一个端点；没有覆盖登录鉴权、图表保存/导出、PDF、
聊天流、MCP 与安装器；三个样本都是合法输入，没有测非法/极值输入。

## 127. 桌面端窗口在本机起不来，而台账里一次都没记过（e503，2026-11-23）

**127.1 怎么发现的。** 复用 `scripts/verify_quickstart_flow.py`（文档端点清单与断言一行不改），
只把「被起的是谁」换成 r128 载荷 `dist/XuanJiZi/XuanJiZi.exe`。前 11 步全过——首页、鉴权
（错误 key 401 / 会话签发·使用·吊销）、排盘、完整导出（205 条档案 / 501 条消息 / 报告）、
时辰未知候选、手工备份与下载备份的字节与 SQLite 内容、备份后变更与恢复、客户关联与解绑——
第 12 步请求超时。

**127.2 为什么超时。** `server.log` 显示进程在 `webview.start()` 处抛 `RuntimeError:
Failed to resolve Python.Runtime.Loader.Initialize from …_MEI…/pythonnet/runtime/Python.Runtime.dll`，
整个进程退出，REST 随之消失。随后用源码验证：`python desktop_app.py` **同样**失败；
再退一步 `python -c "import clr"` **也**失败。即与载荷无关。

**127.3 本机现场。** pythonnet 3.1.0、clr-loader 0.3.1、.NET Framework Release `0x80ff4`（4.8）、
无 `dotnet` CLI（`PYTHONNET_RUNTIME=coreclr` 时报无法创建 coreclr 运行时）；站点包与载荷中的
`Python.Runtime.dll` 同为 445,952 B、无 Zone.Identifier 标记。

**127.4 这意味着什么。** 桌面端是「双击即用」的交付形态，窗口起不来，M1 桌面入口与 M2
「安装后能用」都无法演示。更关键的是：本轮之前 grep 整个验收目录，`pythonnet`/`webview`
**零命中**——P11 记的是「implemented」，但从没有人真的打开过那个窗口。已登记 R-49
（open/high/P11/blocks_delivery），处置三选一（诊断修复 / 换后端 / 明确桌面不作入口）。

**127.5 边界。** 本轮只证明本机起不来，没有证明别的机器也起不来（可能缺 .NET 或 WebView2 依赖）；
也没有定位到具体哪一层 CLR 解析失败——那需要真机调试，属于待裁定后的工作。
## 128. 载荷跨重启读同一份盘：除了导出时刻戳，逐字段一致（e504，2026-11-23）

### 128.1 这次测的是什么

M1 的核心不是「能不能算」，而是「**同一份出生资料，跨进程重启，读到的还是同一份东西**」。
源码层有 `tests/test_stability_s3_process.py` 等三条守卫；但**已发布载荷**（`dist/XuanJiZi/XuanJiZi.exe`，
2026-11-17 构建，263,230,562 B）从没有过这一层的记录。本轮补的就是这一层。

做法（`evidence/e504-raw/payload-restart-probe.py`，只读产品、只写隔离库）：

1. 起载荷，`BAZI_DB_PATH`/`TEMP` 全指到 `.tmp/restart-probe/`，端口 8125，带 `BAZI_API_KEY`；
2. 建两份出生资料（1987-03-21 06:00 女、2020-02-29 23:00 男，后一个是闰日边界）；
3. 抓 `GET /api/charts`、`GET /api/charts/{id}/data`、`GET /api/charts/{id}/export`（原始字节 + 解析后逐字段）、
   `GET /api/charts/{id}/versions`，再做一个 SQLite 只读行快照（`charts`/`chart_versions` 全行 + 五张表计数 + `integrity_check`）；
4. `taskkill /T /F` 真杀进程，**同一个 DB** 再起一次，重抓同样四项；
5. 比较时剔除易变键（`chart_id`/`created_at`/`updated_at`/`generated_at`/`timestamp`/`elapsed_ms`…），导出件单独做逐字段 diff。

### 128.2 结果

| 观察点 | 跨重启结果 |
|---|---|
| `/api/charts` 列表 | 一致（剔除 `chart_id`/`created_at` 后逐字段相同） |
| `/api/charts/{id}/data` | 一致 |
| `/api/charts/{id}/versions` | 一致 |
| `/api/charts/{id}/export` 原始字节 | 不同 |
| `…/export` 逐字段 diff | **仅 `exported_at`**（导出时刻，如 `14:57:53` → `14:58:10`） |
| SQLite `integrity_check` | `ok`（两次都是） |
| 五张表计数 | `charts=2 chart_versions=2 chat_history=0 reports=0 analysis_archives=0`（两次相同） |
| `charts`/`chart_versions` 行 | 一致 |
| 启动耗时 | 11.3 s / 12.8 s（另两次 14.3 / 15.3、10.8 / 12.8） |

判定：`identical=True`、`blocking_diffs=[]`、`expected_diffs` 只有两条 `export.exported_at`。

### 128.3 这说明什么、不说明什么

- 说明：**载荷层**上「`/data`、`/versions`、导出内容主体、磁盘行」跨真进程重启没有漂移；
  导出件的唯一差异是它自己记录的导出时刻，不是数据被重算。
- 不说明：`analysis_archives`（已发布分析档案）本次是 0 条——发档案要模型产出，无凭据跑不出来，
  所以 M1 里「同一份经过校验的正式结构化结论」这条**仍未在载荷上验证**；桌面窗口入口未测（R-49）；
  安装器未测（R-P11-6）。

### 128.4 边界

只读 + 隔离库；不改产品源码、不重建、不外呼；`exported_at` 属设计内的导出时刻，不计为漂移。
## 129. 唯一一个「已声明但每轮不跑」的门，一跑就抓到泄漏（e505，2026-11-23）

### 129.1 为什么要跑它

`scripts/run_gate_battery.py` 每轮跑 55 门，第 56 门 `scripts/check_secret_leaks.py` 只在 `--include-slow` 下跑，
理由是整树扫描约 170 s（4,787→5,059 个文件）。「已声明但从未在验收轮里执行」本身就是一个洞：
门写得再好，没跑过等于没有。

### 129.2 一跑就红

`RESULT: FAIL (1 处疑似泄漏；扫描 5059 文件)`：

```
[LEAK] docs/acceptance/software-delivery/r13-2026-10-22/evidence/e461-raw/sse-stream.json:35:
       疑似 session_cookie 泄漏（已脱敏，值长度 43，起始字符 'E'）
```

来源是 `scripts/verify_sse_stream.py` 的 check detail：

```python
f"status={ok.status_code} cookie={ok.headers.get('set-cookie', '')[:60]}"
```

它把 `set-cookie` 头的前 60 字符写进**收据**——而收据是会被提交、被扫描、被引用的证物。
也就是说：一个用来证明「会话是 HttpOnly」的检查，顺手把会话值存进了证据链。

### 129.3 处置

- 改为只记形状：`cookie_attrs=bazi_session,HttpOnly,Max-Age,Path,SameSite len=103`，值一个字符都不落。
- 断言不变（仍要求 `httponly` 出现在原始头里），只是不再持久化。
- 新增回归测试 `tests/test_verify_sse_stream.py::test_receipt_never_records_a_session_cookie_value`：
  收据全文不得出现 `bazi_session=`，且 detail 必须是 `cookie_attrs=…HttpOnly…` 形态。
- 重新生成 `evidence/e461-raw/sse-stream.json`（候选绑定 sha 不变：`6caa034abdb2…`，24 项仍全 ok）。
- 复跑：`check_secret_leaks.py` → `RESULT: PASS (扫描 5059 个文件，0 处泄漏)`；
  `check_sse_evidence_binding.py` → `RESULT: PASS`。

### 129.4 边界与后续

本门仍不进每轮电池（170 s 的代价没变），但「跑过一次且通过」现在有证据可查；
`evidence/e505-raw/` 同时保留修复前的失败输出与修复后的通过输出，避免「修好了就看不见问题」。
## 130. 载荷能起、能降级，但降级文案里的结论是错的（e506，2026-11-23）

### 130.1 这轮测了两条用户真会走的路径

1. `XuanJiZi.exe --server-only`：`docs/user/known-limitations.md` §4.3 写的规避动作，也是 R-49 的候选方案之一 ——
   它到底能不能只起服务、不开窗口？
2. 没有模型凭据时的 `/api/chat/stream`：用户第一次装完、还没配 key 时会看到什么？

两条都不需要新授权、不需要构建、不需要外呼，所以可以直接测。

### 130.2 现场

- `--server-only` 可用：`/api/health` 在 17.5 s 内返回 `{'status': 'ok', 'version': '1.0.0'}`；
  但每次启动仍向 `TEMP` 解包 **5,676 文件 / 611,264,778 B**（与双击启动同样的双打包代价，见 §125）。
- 无 key 的聊天流不挂：建盘 200 → `GET /api/chat/stream` **200，0.5 s**，事件序列
  `['tool','reply','reply','reply','done']`，`done` 里 `degraded="知识检索失败"`、`archive_id=null`。
- 用户看到的文案：`⚠️ 未配置 AI API Key…` → `⚠️ AI 服务暂不可用…**本地分析**: 日主壬水，身弱（日主占比0%）。`

### 130.3 那句「身弱（日主占比0%）」是错的

`api_server.py:3268` 的 `_generate_fallback` 用**中文键**（`金/木/水/火/土`）读 `wuxing_stats`，
而 `bazi_calculator.calculate_wuxing_stats` 产出的是 **pinyin 键**（`jin/mu/shui/huo/tu`）：
五项全落 0，`total` 被 `or 1` 兜成 1，`dm_pct=0`，于是**任何命盘**都印「身弱（日主占比0%）」。

同一份数据在仓库里有两处正确读法：`auto_analyzer.py:51`（按 pinyin 键）、
`api_server.py:979`（`wuxing_raw.get('金', wuxing_raw.get('jin', 0))`，两种键都认）。
所以这是这一处的键名笔误，不是排盘或统计出错。实测 `compute_chart(1990,5,17,9,0,'male')`：
日主壬水，`shui=1`、五行合计 8，正确占比 12.5%。

已登记 **R-50**（open/medium/P08，`blocks_delivery=false`），修法是改 1–2 行键名或两键兼容，属 E 类最小源码修改，等具名授权。

### 130.4 边界

- 这轮**没有**改产品源码：R-50 只是被定位并登记，`_generate_fallback` 保持原样。
- 「降级不崩」只覆盖了一个命盘、一次请求；`degraded` 字段说的「知识检索失败」是知识库状态，不是模型状态，
  两者在无 key 场景下同时为真，本轮没有区分它们的优先级。
- `--server-only` 能起服务，但 R-49 仍然开着：窗口入口从未在交互式桌面会话里验证过。

## 131. 那段错误结论不只出现在「没配 key」时（e507，2026-11-23）

### 131.1 为什么还要再测一次

e506 是在**没有模型凭据**的载荷上看到「身弱（日主占比0%）」的。很容易得出一个偏窄的结论：
「这是新用户没配 key 时的文案问题」。但读代码就能看出 `_generate_fallback` 挂在
`event.get('type') == 'error'` 这个分支上（`api_server.py:3061`）——上游 5xx、网络失败、额度耗尽、
key 失效，全都会走到同一行。所以这轮把它离线复现，而不是只靠读代码断言。

### 131.2 方法（全程不出网）

`.tmp/e507_probe.py`（本次入证为 `evidence/e507-raw/fallback-trigger-probe.py`）：

1. 隔离 `BAZI_DB_PATH`，清空 `DEEPSEEK_API_KEY`/`ANTHROPIC_API_KEY`；
2. `import api_server` 后把 `api_server._stream_claude` 替换成只 `yield {"type": "error", "text": "模拟上游 503…"}`；
3. `TestClient` 建盘 → `GET /api/chat/stream?chart_id=…&message=…`，把 SSE 里所有 `text` 字段按序收集；
4. 用 `bazi_calculator.compute_chart` 独立算出同一命盘的正确占比做对照。

### 131.3 结果

- `POST /api/chart` → 200；`GET /api/chat/stream` → **200**（降级不抛错、不挂连接）。
- 用户可见文本按序为：`正在调用玄机子 AI 分析…` → `⚠️ 模拟上游 503：upstream unavailable` →
  `⚠️ AI 服务暂不可用…**本地分析**: 日主壬水，身弱（日主占比0%）。…以获取四合出深度报告。`
- 判定：含「身弱（日主占比0%）」= **True**；含「未配置 AI API Key」= False（这轮根本没走那个分支）；
  正确占比 = 水 1/8 = **12.500%**。
- 两次独立运行，去掉带时间戳的日志行后逐字节一致。

### 131.4 顺带查到的两件事

- **键名契约是混的**：`bazi_calculator.calculate_wuxing_stats` 产 pinyin 键（`jin/mu/shui/huo/tu`），
  而 `knowledge-base/case_retrieval.py:365` 的 `wu_counts` 是中文键（`金/木/水/火/土`）。
  仓库里因此有两处「两种键都认」的写法（`api_server.py:981`、`prompt_engine.py:140`），
  只有 `_generate_fallback` 是中文单读 —— 它是唯一读错的。
- **同一字符串还有错句**：「以获取四合出深度报告」语义不通，已并入 R-50 的 `clear_when`，一起改。

### 131.5 边界

- 这轮**没有**改产品源码；R-50 仍 open，等 E 类最小修改的具名授权。
- 模拟的是 error 事件这一层的形状，没有验证真实上游各种错误（401/429/5xx/超时）的文案是否都一致；
  也不声称「真实云端故障一定走这条分支」——只证明这条分支本身会把错的结论给用户。

## 132. 按 e506 裁定修完两处代码：一句错话、一个没关的门（e508，2026-11-23）

### 132.1 授权与改动边界
依据 `2026-11-23-codex-e506-adjudication.md` 第 1、4 条：R-50 选 (b)（局部源码 + 定向测试）、R-28 选 (a)（只接受回环）。
改动只有 `api_server.py`（降级文案）、`mcp_server.py`（SSE 绑定校验）、两个新测试文件，以及 `.env.example` / `README.md` / `docs/user/known-limitations.md` 的口径同步。
没有改排盘、存储、导出、PDF 路径，也没有动 `release-manifest.json` 与任何既有产物。

### 132.2 R-50：从「身弱（日主占比0%）」到「计数占比 12.5%」
- `api_server.py` 新增 `_WUXING_ALIASES`、`_wuxing_counts()`（中文键优先、拼音键兜底，**每项只计一次**，跳过 bool 与非数值）、`_format_share()`（一位小数、整数不带 `.0`）。
- `_generate_fallback()` 现在只陈述「日主所属五行的计数占比」，例如「日主壬水，日主所属五行的计数占比 12.5%（水 1 / 五行计数合计 8）」；分母缺失或为零时整句改为「资料不足」，**不再用比例另判身旺/身弱**（裁定要求：旺衰只能引用同档案版本已校验的结论，否则省略）。
- 顺带修掉同一字符串里的「以获取四合出深度报告」错句，改为「更深入的报告」。
- `tests/test_chat_fallback.py` 六条：记录用例 12.5%、拼音键可读、混合别名只计一次、缺统计报资料不足、零分母报资料不足、无凭据 SSE 走到 `done` 且 `archive_id is None` 且没有正式档案。

### 132.3 R-28：非回环地址在监听前就被拒绝
- `mcp_server.py` 新增 `resolve_sse_host()`：空值、非法字符、非回环地址（含 `0.0.0.0`、`::`、`192.168.1.10`、`10.0.0.1`、`example.com`、`bazi.local`）一律 `SystemExit`，
`localhost` / `ip6-localhost` 归一为 `127.0.0.1`，`::1` 原样放行；`mcp.settings.host/port` 之前完成判定，stdio 分支不变。
- `tests/test_mcp_host.py` 11 条：别名归一、八种非回环配置在启动前被拒、回环配置真的能连上、非回环配置进程非零退出且端口不可连（实际监听检查，不只看退出码）。

### 132.4 边界
`tests/test_chat_fallback.py + tests/test_mcp_host.py` = **17 passed**；`check_env_docs`（40/40）、`check_env_contract`（50 键、48 文档键、2 OS 键）、`check_requirements_contract` 均 PASS。
MCP 远程访问仍是另行设计与授权的事；桌面端窗口能否起来（R-49）与本次改动无关。

## 133. 一次新候选：874 MB → 128 MB，冷启不再解包（e509，2026-11-23）

### 133.1 授权边界
裁定第 3 条：允许在 R-50、R-28 修复通过后做**一次**候选 `20261123r129`，用全新的 `dist/r129` / `build/r129` / 安装器输出；
构建链若要求覆盖既有目录即停。实际执行时 `installer/build_installer.py` 新增了 `--dist-app` 参数，故能指向 `dist/r129/XuanJiZi` 而不碰 `dist/XuanJiZi`。

### 133.2 两处打包改动（`app.spec`）
- `excludes` 追加 `torch`、`transformers`、`sentence_transformers`、`chromadb`、`onnxruntime`、`sklearn`——它们在 `case_retrieval` / `case_dense_index` / `case_reranker` 里都是函数体内延迟导入且各有 ImportError 兜底，r126 首版同样不含。
- `EXE(pyz, a.scripts, a.binaries, a.datas, [], …)` 改为 `EXE(pyz, a.scripts, [], [], exclude_binaries=True, …)`，消除 exe 与 `COLLECT` 的重复收录。

### 133.3 实测对照
| 面 | r126（保全） | r128（旧载荷） | r129（候选） |
|---|---|---|---|
| onedir 文件数 | 658 | 5,677 | **659** |
| onedir 字节 | 172,019,020 | 874,495,340 | **128,499,481** |
| exe 字节 | 62,011,457 | 263,230,562 | **18,484,968** |
| 安装器字节（默认） | 89,642,996 | 372,717,150 | **46,730,417** |
| 冷启 TEMP 解包 | — | 5,676 文件 / 611,264,778 B | **0 文件 / 0 B** |
| `--server-only` 就绪 | — | 15.1–20.8 s | **1.1 s** |

r126 保全件与 r128 载荷的 exe sha256 未变（`491734fa…` / `387544ca…`），r129 为 `97a6641f3c577f2af554467487be5ca8831c86f236d86c30d79c62c3183b3f9c`；
两份 r129 安装器（默认 / noreg）与 `manifest-20261123r129*.json` 均已写出，`signed: false`、`freshness_ok: true`。

### 133.4 载荷冒烟（`evidence/e509-raw/payload-r129-verify.txt`）
health 200 → chart 200 → export 200（含 archives/chart/chat_history/reports）→ 离线 SSE 200（5 个事件、`archive_id=None`、`degraded=知识检索失败`，正文已是新的「计数占比 12.5%」）→ PDF 任务 `status=done` 并下到 227,160 B 的 `%PDF-` 文件。
**顺带抓到 R-51**：`/api/kb/search` 在两个版本上都 500，机制是冻结版把 `KB_DIR` 解析成 `_internal`、数据却在 `_internal/knowledge-base/`，于是打开新建空库。该缺陷与本次裁剪无关，已登记并要求「修完再复跑载荷探针」。

### 133.5 边界
候选不等于发布件：未签名、未切 `release-manifest.json`、未发布；F 项（发布身份 r126→r128/r129）与 R-48 的最终口径仍待裁。
R-49（实机交互桌面）本会话没有条件验证。

## 134. 打包版检索为什么 500，以及修完之后的样子（e510，2026-11-24）

### 134.1 缺陷
`knowledge-base/bazi_kb.py` 用 `KB_DIR = dirname(abspath(__file__))` 定位数据文件。源码树里这就是 `knowledge-base/`，
但 PyInstaller onedir 版把该目录放进 `<安装目录>/_internal/knowledge-base/`，而 `__file__` 指向 `_internal`，
于是 `sqlite3.connect('_internal/bazi_kb.db')` **新建空库**，`fulltext_search` 报 `no such table` → `/api/kb/search` 500。
r128 与 r129 候选都复现（`evidence/e509-raw/payload-r129-verify.txt`），与「裁剪训练栈」无关。

### 134.2 修法（用户 2026-11-24 批准「修 bazi_kb 的路径解析」）
`bazi_kb.py` 新增 `_resolve_kb_dir()`：`getattr(sys, 'frozen', False)` 时按 `sys._MEIPASS`（缺失则回退 `dirname(sys.executable)`）
拼 `knowledge-base`，源码树仍返回本文件所在目录。`KB_DIR` 与 `BaziKnowledgeBase()` 的默认 `db_path` 都随之走这里。
`tests/test_bazi_kb_paths.py` 四条：源码树目录、冻结 `_MEIPASS`、无 `_MEIPASS` 回退、源码树「正官」检索仍可用（4 passed）。

### 134.3 重建候选 r130 与实测
`20261124r130`：onedir **659 文件 / 128,501,723 B**、exe **18,485,546 B**（sha `ff4d73b1…`）、安装器 **46,730,298 B**（noreg 46,730,297 B）。
载荷探针（`evidence/e510-raw/payload-r130-verify.txt`）：`/api/kb/search?q=正官` **200 且 count=5**，聊天流 `degraded` 由「知识检索失败」变为**空**；
health 2.5 s、冷启 TEMP 解包 0 文件 0 B、chart/export/PDF 全部 200（PDF 227,160 B 的 `%PDF-`）。
r128 载荷与 r129 候选的 exe 哈希未变（旧件未被覆盖）。

### 134.4 边界
候选未签名、未切 `release-manifest.json`、未发布；`docs/user/known-limitations.md` §4.4 已改写为「r126/r128 载荷仍有此问题，r130 候选已修复」。
R-51 翻 resolved 指的是「候选里已修」，用户侧消失仍需 F 项发布身份切换。
## 135. 安装到不了「快捷方式」那一步，但载荷本身写得出来（e511，2026-11-24）

### 135.1 现场

用 r130 候选做了一次静默安装，目标目录放在仓库内可写位置：

```
dist\installer\XuanJiZi-Setup-0.1.0-20261124r130.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART
  /DIR=G:\project\agent\.tmp\install-r130 /LOG=...\inno-r130.log /NOICONS
```

退出码 **4**，安装器回滚并把目标目录清空。

### 135.2 成功与失败分界

- 成功：日志中 `Successfully installed the file.` 出现 **660** 次，最后一个成功项是 `_internal/yaml/_yaml.cp314-win_amd64.pyd`。载荷落盘链路没问题。
- 失败一：创建 `C:\Users\...\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\玄机子` → `错误 5: 拒绝访问`。
- 失败二：创建 `HKEY_CURRENT_USER\...\Uninstall\{8F3D2A1B-...}_is1` → `RegCreateKeyEx 失败；错误代码 5`。
- 之后 `Rolling back changes.`，反安装日志 `Uninstallation process succeeded.`。

### 135.3 说明什么

R-P11-6 原来只记「默认目录安装 error 5」。这次把失败点往前推了一层：**不是程序目录不可写，而是每用户的开始菜单与 HKCU 卸载键不可写**。本会话的写入面被策略限制在仓库内，AppData 与 HKCU 都在外面，所以这台机器上给不出「安装→快捷方式→启动」的闭环。

### 135.4 边界

- 这不证明安装器在正常用户会话里可用，也不证明它不可用；只证明「载荷落盘」与「外壳集成」是两件事，前者在本机是通过的。
- 完整闭环仍需要普通用户交互式桌面会话（与 R-49 同源），或干净 Windows 主机。

## 136. 「装不进去」和「装进去后打不开」是两件事（e512，2026-11-24）

### 136.1 现场

| 变体 | 命令 | 退出码 | 安装结果 |
| --- | --- | --- | --- |
| default（e511 记录） | `XuanJiZi-Setup-0.1.0-20261124r130.exe /VERYSILENT /DIR=<仓库内可写目录>` | 4 | 660 条成功写出，卡在开始菜单目录与 `HKCU\...\Uninstall\{...}_is1`，回滚清空 |
| noreg（e512 记录） | `XuanJiZi-Setup-0.1.0-20261124r130-noreg.exe` 同参数 | 0 | 661 文件 / 133,132,476 B；安装后 exe sha256 `ff4d73b1…` 与 manifest 一致 |

### 136.2 装进去之后

- 直接启动安装目录里的 exe：`RuntimeError: Failed to resolve Python.Runtime.Loader.Initialize from …\_internal\pythonnet\runtime\Python.Runtime.dll`。REST 只在 GUI 初始化窗口内短暂可用（四次观测：健康出现于 1.0 s / 3.0 s / 5.6 s，另有一次 180 s 内从未就绪），9.6 s 起不可达，进程 33.6 s 以退出码 1 结束。
- 加 `--server-only`：health 1.0 s、`/api/kb/search?q=正官` 200（7 条）、`/api/chart` 200（壬/水），冷启动 TEMP 0 文件 0 B。

### 136.3 说明什么

安装器能把载荷完整写进目标目录并且字节一致；失败分成两类——外壳集成（开始菜单、卸载键，属安装器与系统策略）与窗口依赖（pythonnet/clr，属本机环境或打包）。一个「安装退出码」概括不了这两类。

### 136.4 边界

noreg 变体不是发布默认路径；默认变体在默认目录与可写目录两种工况的记录都保留。窗口验收仍需普通账号的交互式桌面会话（见 §127、R-49）；本次未新增构建、签名、发布或提交。

## 137. 装进去的那个程序，自己能不能出一份报告（e513，2026-11-24）

前一批只证明「安装器能把载荷写进去、写进去的字节没变」。这一批换问法：**安装目录里的产物自己跑起来，能不能像用户那样生成报告**。

### 137.1 做法

- 直接用上一批的安装结果 `.tmp/m2-noreg/installdir`（不是 `dist/r130`，避免再次证明「构建目录能跑」）。
- 以 `--server-only` 起服务（本机无交互桌面，GUI 路径已由 R-49 记录），隔离 `BAZI_DB_PATH` 与 `TEMP`，清空五个模型 key。
- 依次打 `/api/chart` → `/api/charts/{id}/visualization` → `POST /api/analyze/pdf` → 轮询 `/api/jobs/{id}` → 下载；另起一次 `/api/chat/stream` 抓原始 SSE 字节。

### 137.2 现场

- PDF：`status=done`，**223,302 B / 8 页 / 4 张图 / 2 个内嵌字体**，耗时 **2.0 s** 与 **4.0 s**（两次）；`/Type /Page` 计数 8、`/Subtype /Image` 计数 4、`/FontFile2|3` 计数 2。
- 冷启动 TEMP：**0 文件 / 0 B**（r128 是 611,264,778 B）。
- 离线聊天流：`http_status 200`、`text/event-stream`、**967 B**、事件 `tool/reply/done`、无 `error` 事件；降级正文含「日主所属五行的计数占比 **12.5%**（水 1 / 五行计数合计 8）」，无旺衰断语、无「四合出深度报告」。
- 两次 PDF 的 sha256 不同（`cd32cf40…` / `f6488f6f…`）而同为 223,302 B、同结构——PDF 内含生成时间，不能拿哈希当一致性判据。

### 137.3 说明什么

- 「安装器写出正确字节」升级为「安装出来的程序能完成一次真实用户动作」：排盘、可视化取数、报告构建、PDF 渲染（含图表图像与内嵌字体）在这台机器上全部成立。
- R-50 的修复确实进到了冻结产物：降级文案是 12.5% 而不是 0%，且不再判旺衰。只读源码树看不出这一点。
- 仍不能替代 R-49：这里用的是 `--server-only`，窗口没开过；也不能替代 M2：安装是 noreg 变体、且目标目录在仓库内。

### 137.4 边界

- 只测一个命盘（1990-05-17 09:00 男 北京）与一个模板（`dark`）；未测四套模板、未测报告页签切换。
- 探针自身有过一次误读：`event: done` 出现在 `data:` 之前，第一版按行读取时先 `break` 再读 `data:`，于是「看不到 done」——重抓原始字节后确认 done 一直在。
- 本批不改产品源码、不重建、不外呼、不提交。

## 138. 安装包能不能被「卸载干净」，以及卸载会不会碰用户资料（e514，2026-11-24）

### 138.1 做法

对 `20261124r130` 的 **noreg 变体**做一次完整回路：静默安装到仓库内临时目录 → 检查卸载器与文件数 →
记录 `%LOCALAPPDATA%\XuanJiZi` 的哈希 → 静默卸载 → 再记录一次。全程不写 `dist/`、不碰发布清单。

### 138.2 现场

| 项 | 实测 |
|---|---|
| 安装退出码 / 耗时 | 0 / 4.6 s |
| 安装文件 | 661 文件 / 133,134,034 B（内含 `unins000.exe` + `unins000.dat`） |
| 安装日志 | 3,455 行，660 条 `Successfully installed the file.`，2 条「错误 5：拒绝访问」（开始菜单目录），末行 `Installation process succeeded` |
| 安装后用户资料 | 815 文件 / 73,415,926 B，`bazi_data.db` sha256 `edde5ef606d8d0b2…` —— **未变** |
| 卸载退出码 / 耗时 | 0 / 0.5 s |
| 卸载后安装目录 | **不存在**（整体删除，含 `_internal`） |
| 卸载后用户资料 | 815 文件 / 73,415,926 B，`bazi_data.db` 同一 sha256 —— **逐字节不变** |

### 138.3 说明什么

「卸载不删资料」这句话在 `installer/xuanjizi.iss` 里是一行注释（`[UninstallDelete]` 只清 `{app}\_internal`），
现在它有了可复算的回执：装、卸各一次，资料的文件数、总字节与库哈希三次采样完全相同。
同时确认 noreg 变体**确实**生成 `unins000.exe`，可被静默调用并返回 0。

### 138.4 边界

- 这是仓库内 `/DIR` 覆盖安装，不是默认目录、也不是普通账号——M2 仍需要那台机器。
- noreg 变体不写 HKCU 卸载键，所以「应用和功能」列表里看不到它；「从应用和功能卸载」这条只能在
  default 变体上验，而 default 变体在本会话因 AppData 下的开始菜单目录被拒（错误 5）而回滚（e511）。
- **另记一处未解释的观察**：e512 那次安装同一构建时目录里是 661 文件，今天复查只剩 659 个——
  `unins000.exe` 与 `unins000.dat` 不见了。本机 `Get-MpThreatDetection` 不可用，无法证明是安全软件隔离，
  也没有找到执行过删除的命令；已登记为 R-52（open/low），不据此认定产品缺陷。

## 139. 卸载器消失是不是「跑程序」干的：一次假设检验（e515，2026-11-24）

### 139.1 为什么要测

e514 记录到 e512 那次安装目录里 661 文件变成了 659 个，缺少的正是 `unins000.exe` 与 `unins000.dat`。
在登记 R-52 时列了三个可能：外部清理、安全软件隔离、程序自己删。最后一个如果成立就是产品缺陷，必须先排除。

### 139.2 做法

全新静默安装 → 记两个卸载器文件的字节与 sha256 → `--server-only` 跑第一次（含一次 `POST /api/chart`）
→ `taskkill /T /F` → 等 2 s → 再记 → 再跑第二次 → 再记。

### 139.3 现场

| 阶段 | 文件数 / 字节 | unins000.exe | unins000.dat |
|---|---|---|---|
| 安装后 | 661 / 133,132,476 | 4,465,142 B `b69494f6…` | 165,611 B `c60389b9…` |
| 运行中 | — | 在 | 在 |
| 第一次运行后（2.8 s） | 661 / 133,132,476 | 同字节同哈希 | 同字节同哈希 |
| 第二次运行后（ready 1.0 s） | 661 / 133,132,476 | 同字节同哈希 | 同字节同哈希 |

同批次还顺带确认：安装后的 `--server-only` 首次就绪 2.6 s，`POST /api/chart` 返回 200（chart `3db6298a23db`，日主壬/水），库文件 282,624 B。

### 139.4 结论与边界

**假设被证伪**：程序运行（真实请求 + 两次启动）既不删除也不改写卸载器文件。所以 R-52 的原因在产品进程之外，
只剩「外部清理 / 安全软件隔离 / 人工删除」三种，而本机 `Get-MpThreatDetection` 不可用，仍取不到证。
R-52 保持 open/low，`next_action` 改为「在干净测试机上装一次、放置一夜再看」，不再往产品代码里找。
## 140. 默认变体为什么装不上：把「策略拒绝」拆成可复算的三步（e516，2026-11-24）

### 140.1 为什么要测

e511 记下默认变体 `XuanJiZi-Setup-0.1.0-20261124r130.exe` 静默安装 rc=4（回滚），只写了一句「本会话对工作区外写入被策略拒绝」。
这句话太粗：它没说清是 ACL、是安装脚本逻辑、还是调用方令牌。默认目录安装是 M2 的验收项，必须有一个能复算的解释。

### 140.2 做法

1. 用与 e511 完全相同的命令复跑默认变体（`/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP- /DIR=<工作区内的目录> /LOG=…`），确认 rc 与日志。
2. 不经过安装器，用最小探针在**同一会话**里试三件安装器要做的事：在开始菜单 Programs 下建目录、在 `HKCU\…\Uninstall` 下建键、对已存在的键开 `KEY_WRITE`。
3. 用 `reg.exe` 写同一个键并读回，作为「目标键本身可写」的对照。
4. 查调用方令牌的完整性级别（`whoami /groups` 由 Python 子进程调用）。
5. 再用 `reg.exe` 预建该键后重跑安装器，看是否只是「键不存在」。

### 140.3 现场

| 检查 | 结果 |
|---|---|
| 默认变体复跑 | rc=4 / 5.0 s，660 个载荷文件写出后被回滚，installdir 不存在 |
| 日志致命点 | `Saving uninstall information` → `Deleting uninstall key left over…` → `Creating new uninstall key` → **RegCreateKeyEx 失败；错误代码 5** → `Rolling back changes` |
| 日志非致命点 | 开始菜单 `Programs\玄机子` 建目录 2 次「错误 5」（noreg 变体同样这 2 条却安装成功） |
| Python `Path.mkdir`（开始菜单） | `PermissionError: [WinError 5] 拒绝访问` |
| Python `winreg.CreateKeyEx`（HKCU Uninstall） | `PermissionError: [WinError 5]` |
| Python `OpenKey(KEY_WRITE)`（已存在的键） | `[WinError 5] 拒绝访问` |
| `reg.exe add` 同一个键 | 成功，写 `ProbeReal=yes` 后 Python 能读回 |
| Python 子进程令牌 | `Mandatory Label\Low Mandatory Level  S-1-16-4096` |
| 用 reg.exe 预建该键后再装 | 仍 rc=4（日志：先删遗留键、再建 → 错误 5） |

### 140.4 结论与边界

- 成因是**调用方完整性级别为 Low**：`PrivilegesRequired=lowest` 的安装器没有提权清单，继承 Low 令牌，
  于是 per-user 的两点写入被系统判死；其中只有卸载键是致命的，开始菜单那两条只是非致命错误。
  这就解释了「同一构建的 noreg 变体（跳过卸载键）能装能跑能卸」。
- 不是目录 ACL（`reg.exe` 能写同一个键）、不是安装脚本写错、也不是「这台机器不让装」。
- 因此 M2 的「默认目录安装 → 快捷方式 → 重启读回 → 应用和功能卸载」闭环**不能在本会话产出回执**，
  它需要中等完整性的普通桌面会话（与 R-49 同源）。R-P11-6 的 `next_action` 已改成这条，并注明不得再用「换安装参数」重试。
- 证据：`evidence/e516-raw/diagnosis-low-integrity.txt` 及同目录 6 份原始 JSON / 令牌输出。


## 141. 桌面窗口起不来，是「装坏了」还是「所在卷被当成网络位置」（e517，2026-11-25）

141.1 为什么测
R-49 从 e503 起一直只有现象（`webview.start()` 抛 `Failed to resolve Python.Runtime.Loader.Initialize`），
e512 又证明装在安装目录的载荷同样失败。eq 219–222 的结论都停在「环境级」，但「环境级」不是可交付的结论：
要么它是执行环境的位置属性（真实用户机器上不会发生），要么它是产品/打包缺陷（必须修）。这一批把两者分开。

141.2 做法
1) 复现源码树的 `import clr`，取完整栈；
2) 用反射读程序集身份（`AssemblyName`、`ImageRuntimeVersion`、`TargetFrameworkAttribute`），
   并检查文件是否存在 Zone.Identifier 备用流；
3) 用 `csc.exe` 编译一个只做 `Assembly.LoadFrom(path)` 的最小探针，**同一份字节**分别从 G: 与 C: 加载；
4) 排除卷类型（`fsutil fsinfo drivetype`）、映射（`net use`、`subst`）、Framework 版本（注册表 Release）、
   运行时备选（`dotnet --list-runtimes`）、位数。

141.3 现场

| 观测 | 结果 |
| --- | --- |
| `import clr` | `RuntimeError: Failed to resolve Python.Runtime.Loader.Initialize`（栈底在 `clr_loader/netfx.py:47`） |
| 程序集身份 | `Python.Runtime 3.1.0.0`，ImageRuntime `v4.0.30319`，TFM `.NETStandard,Version=v2.0`，445,952 B |
| 文件备用流 | 只有 `:$DATA`，没有 Zone.Identifier |
| `Assembly.Load(bytes)` | 成功，能取到 `Python.Runtime.Loader`，静态方法 `Initialize(IntPtr,Int32)`、`Shutdown(IntPtr,Int32)` |
| `LoadFrom`（G:） | `FileLoadException 0x80131515`，inner `NotSupportedException：尝试从一个网络位置加载程序集…启用 loadFromRemoteSources 开关` |
| `LoadFrom`（C:，同一 sha256） | `LOADFROM_OK`，并取到 `Python.Runtime.Loader` |
| 卷 / 映射 | G:、C: 均 Fixed Drive；`net use`、`subst` 均无条目 |
| Framework / 运行时 | Release `0x80ff4`（4.8.04084）；无 `dotnet` CLI |

141.4 结论与边界
`.NET Framework` 在默认（CAS 关闭）策略下拒绝从「被判为远程位置」的卷 `LoadFrom` 程序集。G: 这个项目卷在
该判定里属于远程位置，于是 pythonnet 的加载器拿不到入口函数，报「解析不到 Initialize」。同一份字节放到 C:
就正常——所以这是**执行环境的位置属性**，不是 pythonnet 版本问题、不是 DLL 损坏、不是产品代码缺陷，
也解释了为什么源码树 `desktop_app.py`、装在 G: 的载荷、`import clr` 会全部同源失败。
边界：这只证明「clr 在本地卷能加载」，不证明窗口能显示。要出 R-49 的回执，仍然必须在默认目录（C:）
完成一次中等完整性安装（与 e516/M2 同一件事）。
## 142. 交付包清单里的现状数字由门禁核对（第 155 批，e518）

### 142.1 为什么测
`delivery-package-checklist.md` 是给评审看的那张表：11 项提交物 + 5 条完成判据逐条对到产物。
它自称「最近对表 2026-11-18（Round 144，e435）」，而台账已经走到 e517、残留从 56/open 20 涨到 78/open 28。
旧版 `check_delivery_checklist.py` 只核结构（行数、状态词、路径存在、证据 id 在台账），**不核这些手写数字**，
所以文件可以长期停在旧轮次而门照样 PASS——这正是评审最容易踩的坑：读到的是三周前的现状。

### 142.2 做法
在同一个门里补「现状数字」一节，三条正则分别取：
- `evidence-index.json`（N 条，eX）→ 条目总数与最近条目；
- `residue-registry.json`（N 条 / open M）→ 残留总数与 open 数；
- `最近对表 YYYY-MM-DD（Round N，eX）`→ 最近条目。
三者与 `evidence-index.json` / `residue-registry.json` 的实况逐项比对，不一致即 FAIL；缺任一句也 FAIL。
配套 4 条新单测（条目数、open 数、对表轮次、缺失声明），并把 fixture 补上这两句。

### 142.3 现场
- 加核对后立刻报 5 处漂移：台账 436→512 条、最近条目 e441→e517、残留 56→78 条、open 20→28、对表停在 e435。
- 改数后 `RESULT: PASS`，`tests/test_delivery_checklist.py` 16 passed。

### 142.4 边界
这条门只是「清单不许说旧话」，不判断内容对不对、也不判断某项该不该标「已有」。
r130 构建已在清单里记明「未发布、未验收」，不代表它已通过 M2/R-49。
## 143. 干净 Windows 操作包换到当前候选，并把传输物核对做成门（第 156 批，e519）

### 143.1 为什么测
`r-p11-clean-windows-operation-pack-20261027.md` 是唯一一份「人拿着就能在干净机上跑 M2/R-49」的说明书。
它的传输物表钉在 2026-10-27 的 r66 安装器上，安装后 exe 对照值 `20296b29…` / 61,992,888 B 也是 r66 载荷；
而 M2 与 R-49 要验的候选是 r130（`ff4d73b1…` / 18,485,546 B）。旧包还写「以 release-manifest.json 当前
installer 区块为准」，那一块是已发布身份 r126。

先说清楚不是什么：**那两个 r66 安装器仍然在磁盘上，声明的 SHA-256 与磁盘逐字节一致**——照旧包能装成功。
所以这不是「文件丢了、第一步就停」，也不是安装器缺陷；问题是**回执会绑在过期载荷上**。验了别的东西，
等于没验。

### 143.2 做法
1. 操作包追加 `## 9. 修订 v4`，声明替代范围（§2 传输物表、§3 第 1–2 步、§6.1、§7.1 的安装器身份部分），
   旧节保留为历史；给出一张**唯一有效**的传输物表：r130 标准/免注册安装器 + 字节数 + SHA-256 +
   随附 `manifest-20261124r130{,-noreg}.json`。
2. 写清执行前提：普通交互账号 + 正常桌面会话（Low 完整性令牌下 `RegCreateKeyEx` 写 HKCU 卸载键被判错误 5，
   安装器回滚 exit 4，见 e516）；不要在高位卷（G:）评估窗口（.NET 判为远程位置，见 e517）；
   不得改默认目录（`%LOCALAPPDATA%\Programs\XuanJiZi`）。
3. 六步 A 轨：默认目录安装 → 安装后 exe 身份 → 窗口 + `/api/health` → 排盘与 PDF → 重启读回 →
   「应用和功能」卸载并核对 `bazi_data.db` 前后同哈希；附回执模板与边界（一次安装同时服务 R-49 与 M2）。
4. 门禁侧：`check_delivery_checklist.py` 增 `_pack_problems()`，只解析 `## 9. 修订 v4` 之后的表，
   逐项核「文件存在 → SHA-256 与磁盘一致 → 随附 manifest 的 `setup_sha256`/`setup_bytes` 一致」；
   行数少于 2、缺 §9 小节、找不到对应 manifest 都 FAIL。

### 143.3 现场
- r130 两安装器：`8464d725…` / 46,730,298 B 与 `b7cb5cc8…` / 46,730,297 B，与磁盘、与随附 manifest 三方一致；
  两份 manifest 的 `app_exe_sha256` 都是 `ff4d73b1…` / 18,485,546 B。
- 门禁：`pack_installers=2`、`RESULT: PASS`；单测 21 passed（新增 4 条：哈希不符、文件缺失、
  sidecar 不一致、缺 §9 小节）；`ruff` / `mypy` 干净。

### 143.4 边界
门只保证「操作包声明的安装器就是磁盘上那两个，且与 manifest 自洽」；**不判断选得对不对**——
「v4 表该不该换成更新的候选」仍是人的决定，写在 §9.1（r126 已发布、r130 候选、切换属 F 项）。
门也不证明安装能成功：那要干净机上的真实回执。

## 144. 裁定请求漏了 5 条，水位线声明停在 55 条证据之前（e520，Round 226）

### 144.1 为什么测

`adjudication-request-*.md` 是裁定方**唯一**会读的那份文件：他照它批、照它拒。此前门禁只核它的 §1 表格数字
（台账/残留/电池/最近轮），从不核「该露面的项有没有露面」。于是同一份文件里可以同时出现两种问题：
28 条 open 残留有 5 条从未被写上，以及 §4 那句「未下调水位线（现 459/e464）」停在 55 条证据之前。

### 144.2 做法

`scripts/check_adjudication_request_facts.py` 新增两项机械核对（不是新门，仍在第 30 道门里）：

- `residue_coverage(text)`：`residue-registry.json` 里每条 `status=open` 的 id 必须在请求文件正文出现，
  漏一条即 FAIL 并列出 id；
- `watermark_problems(text)`：请求里「水位线（现 N/eNNN）」必须等于 `evidence-index-watermark.json`
  的 `entries` / `max_id`，句子缺失也 FAIL（删句子比写错更隐蔽）。

请求文件补 `§2D`（5 条逐项：现状 / 需要什么裁定 / 批准后做什么），§4 改为「现 514/e519」。
`tests/test_check_adjudication_request_facts.py` 新增 6 条（覆盖漏项/全覆盖/忽略已关闭/水位线不符/一致/缺句）。

### 144.3 现场

| 检查 | 修复前 | 修复后 |
|---|---|---|
| open 残留覆盖 | 5 条未出现：R-P07-2、R-32、R-33、R-35、R-43 | 0 条未覆盖 |
| 水位线声明 | 459/e464（实为 514/e519） | 514/e519 |
| 门 | 只核 §1 表格数字 | §1 表格 + 覆盖 + 水位线 |

### 144.4 边界

这两项只保证「每条 open 残留都在文件里露面」「水位线声明与文件一致」，**不保证**那 5 条写的内容对不对、
也不构成任何批准；裁定仍由用户/独立方给出。§2D 里 5 条各自的处置路径已写清，但执行方不代填结论。

## 145. open 残留没有结案条件，就是一个永久标签（第 158 批，e521）

### 145.1 为什么测

`residue-registry.json` 里有 28 条 open。此前 `scripts/check_residues.py` 核 status、`resolved_by`、
引用有效性，但不核「这条 open 什么条件下算关闭」。审计结果：2 条完全没有结案条件——
`R-21`（检索质量）与 `R-P07-2`（校验词表未校准）都只写了「下一步做什么」。

差别在于：写了下一步，只能说明有人在推进；写了结案条件，才说明这条残留**可以消失**。
没有结案条件的 open 会一直躺在总数里，裁定方数着 28 条，实际其中 2 条谁都不知道何时能关。

### 145.2 做法

历史条目 schema 不统一（新条目用 `clear_when`，旧条目用 `eliminate`），所以规则认两者之一：

- `scripts/check_residues.py` 新增 `_closure(item)` 与一条 FAIL：
  `status=open` 且 `clear_when`/`eliminate` 皆空 → 「open 但没有结案条件（clear_when 或 eliminate）」；
- 两条残留补写**可判定的**结案条件，且不自己发明数值门槛：
  R-21 = 「先由 D 项（Q2 范围）裁定给出目标指标与目标值，再在未见年份上实测达标；目标值被裁定前不设数值门槛，不得自签关闭」；
  R-P07-2 = 「待 M3 真实试用采样并标注出误拒/漏拒曲线后，由裁定方设定可接受阈值；标注完成前不设数值门槛」；
- `tests/test_residue_registry_check.py` 新增 2 条（缺条件 FAIL / `eliminate` 等效），
  并给原有干净用例补上 `clear_when`（否则它自己就违规）。

### 145.3 现场

| 检查 | 结果 |
|---|---|
| 修复前审计（clear_when 或 eliminate 任一非空） | 80 条 / open 28 / **无结案条件 2 条** |
| 修复后复算 | 81 条 / open 28 / 无结案条件 **0 条** |
| 门禁自检（补条件前） | `[FAIL] R-21`、`[FAIL] R-P07-2` |
| 门禁自检（补条件后） | `RESULT: PASS` |
| `tests/test_residue_registry_check.py` | 15 passed |

### 145.4 边界

这条门只保证「每条 open 都写了结案条件」，不判断条件写得对不对、能不能达成——那是裁定方的事。
R-21 与 R-P07-2 的结案条件本身指向**未决的 D 项（Q2 范围）与 M3 标注**，
所以这两条仍然是 open，只是从此它们「缺什么才能关」是写在纸上的，而不是靠人记得。


## 146. 第 159 批（e522）：M1 的机制层能读回，命盘保存的部分载荷会清空内容

### 146.1 为什么测这一轮
M1 的要求是「同一份出生资料、固定条件，跨进程重启、跨会话、跨聊天/页面/PDF 读到同一份经过校验的结论」。
这句话里有一半不需要模型凭据：**同一输入是否产出同一标识、跨进程是否读回同一份、版本是否可原样取回**。
如果这层不成立，后面谈内容一致性没有意义；先把它测掉，能把 M1 的剩余缺口缩到「内容层需要凭据」。

### 146.2 做法
对 `dist/r130/XuanJiZi/XuanJiZi.exe` 用 `--server-only` 起服务（隔离 `BAZI_DB_PATH`、`TEMP`，清空三个模型 key），
探针：同一出生资料两次 `POST /api/chart` 比对 chart_id；`/api/charts/save` 保存；取 `/versions`、`/history`、
`/analyses`、`/data`、`/export`；终止进程后重启，再取 `/data`、`/versions`、`/export` 比对。
脚本与原始输出：`evidence/e522-raw/probe-m1-consistency.py`、`m1-consistency-probe.json`。

### 146.3 现场
| 检查 | 结果 |
|---|---|
| 同输入两次 chart_id | 都是 `3db6298a23db`（确定性，不是随机 id） |
| 重启后 `/data`、`/versions`、`/export` | 200，内容与重启前一致 |
| 版本列表 | v1（name 北京）、v2（name ""），带 `content_hash` 与 `is_current`；`/versions/1` 可取回整份旧内容 |
| `POST /api/charts/save {"chart_id": …}` | 200，但 name 变 ""、`birth_info`/`chart_data` 变空对象，版本推进到 v2；重启读回仍是空 |
| 归档层「原因 + 差异」 | 源码核对：`POST /api/archives/{id}/revisions` 记 reason/facts/diff，仅 published 档案可提；命盘版本层没有原因字段 |

### 146.4 结论与边界
- M1 的**机制层**成立：同输入同标识、跨进程读回、旧版本可原样取回。
- 顺带撞出 **R-56**：`SaveChartRequest` 把三个字段都默认成空值，只发 `chart_id` 时服务端静默把命盘写成空并推进版本。
  GUI 一直发全量所以主路径没暴露，但这是「不报错地破坏数据」，不是使用姿势问题，故登记而不是忽略。
- 边界：本轮**没有**模型凭据，未验证结构化结论本身、也未验证跨聊天/页面/PDF 的内容一致性（M1 内容层）；
  命盘版本层没有「为什么改」字段是事实，归档层有，两者对象不同，不能互相替代。
- 按 2026-11-25 裁定，本轮同步了 R-21 与 R-P07-2 的结案条件，并把电池口径改成「56 项已声明 / 每轮实跑 55 项（52 pass、3 known-fail）/ 1 项慢扫描已声明未运行」。

## 147. 第 160 批（e523）：终评文档正文里的手写数字，也得和机器状态同一份

147.1 为什么测
`final-acceptance-readiness.md` 第 77 行长期写着「evidence-index.json 68 条」，实况已是 517。这句话位于机器状态块之外，而 `check_doc_state_claims.py` 只校验状态块里的八个字段——于是同一份文档里有两份真相：一份自动维护，一份靠手写，差 449 条也没人发现。终评就绪文档是裁定方判断「能否进入最终验收」的直接输入，这种漂移会让人按错误规模理解证据量。

147.2 做法
在既有门里加一条正文核对，不新增门：`_DOC_CLAIM_PATTERNS` 定义「`evidence-index.json` 后跟 N 条」这类声明，`check_doc_claims(text, state, doc)` 逐条比对 `state["entries"]`，不等即 FAIL 并同时报出「手写值」与「机器值」。测试补三条（一致/漂移/无声明）→ 64 passed。

147.3 现场
- 规则上线后第一次运行即报：`evidence-index.json 条目数手写为 68，机器状态为 517`。
- 改法：第 77 行写 517 条，并把括注里的 e63/e64-e66 换成已登记的 e323/e506/e513/e519；第 90 行 M1 判定改引 e22/e23 并补 e522 的 r130 机制层复测。
- 未入索引的 e63/e64-e66 本身不是缺陷：`decisions.md` 第 971 行已裁定「早期会话编号一律改指正式产物并登记说明，不改写历史编号本身」，磁盘上四个日志文件都在。

147.4 边界
门只保证「文档里这一种声明与机器状态一致」，不判断证据内容是否支持文档的结论，也不覆盖其它自由表述；`e63` 这类历史编号仍可由人写出，门不会拦。

## 148. 冻结载荷的 REST 面与 R-51 的可复现性（e524，2026-11-25）

### 148.1 为什么测

R-51 曾被记为「载荷 `/api/kb/search` 返回 500，r128 与 r129 都复现」。同一周里我又看到过 200，
两种结果都出自「真启一次载荷」，如果不把测量口径收紧，这条残留就变成谁也说不清的状态。
另外，载可能用面此前只有零散探针记录（健康检查、排盘、PDF、聊天流），没有一张「哪些端点能用」的表。

### 148.2 做法

1. 从载荷自带的 `/openapi.json` 取全部路由（72 个路径 / 76 个操作）。
2. 逐个探测「无参数 GET」与几处关键带参路由，记录状态码与响应字节。
3. R-51 单独做受控实验：每个载荷独立进程 + 独立端口（不共用端口，避免旧进程把结果串起来）、
   跑完 `kill()` 并 `wait()`、服务端 stderr 落盘、隔离 `TEMP`/`BAZI_DB_PATH`、清除全部模型 key，每个载荷连跑 3 次。
4. 把判据固化成探针 `scripts/probe_frozen_kb_search.py`（`--payload <目录>`），并配 6 条不启动载荷的单元测试。

### 148.3 现场

- 无参数 GET：15 个路由全部 200（`/`、`/test`、`/tools`、`/card`、`/benchmark`、`/api/health`、`/api/charts`、
  `/api/clients`、`/api/kb/stats`、`/api/metrics`、`/api/requests`、`/api/admin/audit`、`/api/auth/status`、
  `/api/benchmark/runs`、`/api/feedback/stats`），冷启 1.0–1.1 s。
- R-51（`/api/kb/search?q=正官`）：

| 载荷 | 3 次结果 | 说明 |
|---|---|---|
| r128（现行发布血统） | 500 / 500 / 500（21 B） | 服务端 stderr：`sqlite3.OperationalError: no such table: gejue` |
| r129（首版裁剪候选） | 500 / 500 / 500（21 B） | 同上 |
| r130（实机候选） | 200 / 200 / 200（2764 B，7 条） | 无异常行 |

- `/api/kb/stats` 在三个载荷上都 200（136 B）——只测 stats 是看不见这条缺陷的。
- 三个载荷的 `_internal/knowledge-base/bazi_kb.db` 完全一致（757,760 B、同样 15 张表、`gejue` 976 行），
  所以差异在路径解析不在数据：`knowledge-base/bazi_kb.py:20-33` `_resolve_kb_dir()` 在冻结模式下用
  `sys._MEIPASS` 拼 `knowledge-base`，注释里就写着 R-51 的成因。r128/r129 是这条修复之前的构建，r130 是之后。

### 148.4 边界

- 这张表说明的是「本机、无模型凭据、单次冷启」条件下端点能否给出 200，不判断返回内容对不对。
- 500 说明「打包后的路径解析错了」，不说明知识库内容有误；内容层的问题要靠检索质量评测（R-21）回答。
- 探针固定的是 R-51 这一条回归；新增端点不会自动纳入，需要再补断言。
## 149. 载荷 PDF 报告的内容比对（2026-11-25，e525）

149.1 为什么测：e513 验的是「PDF 生成了、223,302 B、8 页、4 图、2 个内嵌字体」。那是文件结构，
不是报告写了什么。一个把日主写错、或者把降级文案印成「身弱（日主占比 0%）」的报告，
字节数和页数一样会看起来正常。要证明的是**报告正文与同一次排盘对得上**。

149.2 做法：`scripts/probe_frozen_pdf_content.py --payload <载荷目录>`。它启一次冻结载荷
（`--server-only`、隔离 TEMP 与临时 `BAZI_DB_PATH`、清空模型 key）→ `POST /api/chart` 拿排盘 →
`POST /api/analyze/pdf` 取任务 → 下载 PDF → 用 pypdf 抽出全文 → 逐项比对。判据三条：
文本非空；排盘的日主天干/五行与四柱干支都出现在正文里；不出现 `身弱（日主占比0%）`、
`四合出深度报告`、堆栈行。

149.3 现场：

| 载荷 | 就绪 | PDF | 抽文 | 期望字 | 缺失 | 命中禁忌 | 判定 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `dist/r130/XuanJiZi` | 1.11 s | 223,302 B | 2,661 字 | 8 | 0 | 0 | PASS |
| `dist/XuanJiZi`（r128，现行发布血统） | 12.6 s | 223,302 B | 2,661 字 | 8 | 0 | 0 | PASS |

两版都通过，且 PDF 字节数与抽文字数完全相同 —— 说明 **R-50 那句错文案落在聊天降级路径**
（`api_server.py` 的 `_generate_fallback`），不在 PDF 路径。这一点必须写清楚：探针能证明
「报告正文与排盘一致」，证明不了聊天文案。

149.4 边界：只比对「排盘字出现在文本里」与「已知错句不出现」，不判断结论对错、不判断排版、
不判断 PDF 是否能被某款阅读器正常打开（那是 A 轨人工步骤）。r128 通过也说明它区分不了本次
那条缺陷——判据的区分力靠单元测试里喂 R-50 原句来保证（`tests/test_probe_frozen_pdf_content.py`
第 4 条断言 forbidden_hit 命中）。操作包 §9.4 第 4 步已指向该探针，回执模板加了「内容比对」一栏。

## 150. 载荷 PDF 内容比对的三个命盘（e526）

150.1 为什么测
上一节（149）只跑了一个命盘 1990-05-17 09:00 男。一个命盘通过，只能说明「这一张盘的报告没写错」；如果判据本身依赖那张盘的某个巧合（比如日主恰好是水、恰好出现在标题里），换一张盘就可能漏判。所以要么多跑几张，要么承认判据只对一张盘成立。

150.2 做法
`scripts/probe_frozen_pdf_content.py` 增 `--birth y,m,d,h,mi,gender[,city]` 与 `--matrix`（跑 `MATRIX` 三个命盘）：基准 1990-05-17 09:00 男 北京、立夏前后 1990-05-06 02:00 男 北京、女命跨年 1985-12-31 23:30 女 上海。判据不变（`verdict()`：文本非空、日主与四柱共 8 字齐全、无禁忌文案），`parse_birth()` 是纯函数，格式错抛 `ValueError` 而不是静默兜底。

150.3 现场（2026-11-25）

| 载荷 | 命盘 | PDF 字节 | 抽文字数 | missing | forbidden_hit | 判定 |
|---|---|---|---|---|---|---|
| r130 | 基准 | 223,302 | 2,661 | 0 | 0 | PASS |
| r130 | 立夏前后 | 227,277 | 2,671 | 0 | 0 | PASS |
| r130 | 女命跨年 | 228,760 | 2,660 | 0 | 0 | PASS |
| r128（发布血统） | 同上三张 | 同上 | 同上 | 0 | 0 | PASS（3/3） |

三者字节与字数互不相同 —— 说明不是在同一条输出上重复三次，而是三份不同的排盘各自生成了报告且都通过。

150.4 边界
`--matrix` 仍是三个命盘，不是全量回归；它证明「换盘后判据依然有区分力」，不证明所有日期都对。真要覆盖节气边界与闰月，需要按年份抽样并另有对照数据，那属于数据侧工作，本轮没做。

## 151. 载荷路径变体：空格、中文、&、#（e527）

151.1 为什么测
用户不一定装在 `C:\Users\<名>\AppData\Local\Programs\XuanJiZi`。常见情况是 `C:\Program Files\...`（带空格）或 `D:\软件\...`（中文）。这些字符过去没有单独验过；而 e517 已证明「在 G: 上开窗」会失败，那是卷位置问题，容易被误当成「路径里有特殊字符就坏」。

151.2 做法
把 `dist/r130/XuanJiZi` 原样复制到两个变体目录，用两个既有探针当判据（排盘 + PDF 内容比对；知识库检索），不改产品、不改安装、不传任何安装参数。

151.3 现场（2026-11-25）

| 变体 | PDF 矩阵 | 三份 PDF 字节 / 抽文字数 | KB 检索 |
|---|---|---|---|
| `中文 目录 名/Program Files/...` | PASS 3/3 | 223,302 / 227,277 / 228,760；2,661 / 2,671 / 2,660 | PASS（200、7 条、2764 B） |
| `a&b #1 dir/Program Files/...` | PASS 3/3 | 同上逐字相同 | PASS（同上） |

与默认路径上的结果完全一致，说明载荷对这两类字符没有额外分支。

151.4 边界
只覆盖两个探针触及的面（排盘、PDF 内容、KB 检索）；不覆盖 GUI 开窗（那是 e517 的卷位置问题）、不覆盖安装器写注册表、不覆盖超长路径。结论只能说到「这两类路径字符下，这几个面正常」。

## 152. `tests/case_db.json` 与当前引擎的漂移（第 165 批，e528）

152.1 为什么测
`tests/case_db.json` 里 3828/4128 条的质量字段写着 `calculator_verified`，它同时是 Q2 准入清单与标注工作清单的来源。若这批「核定值」与今天的引擎算出来的不一致，以它为基准的准入、标注、抽样都会被引到旧结果上。

152.2 做法
按 `tests/build_case_db.py:18-36` 的同一条生成路径复算（`calculate_four_pillars` + `calculate_dayun` + `GAN_WUXING`/`GAN_YINYANG`），只读，不写该文件；字段缺失单独统计，不计作漂移。

152.3 现场（`evidence/e528-raw/case-db-drift.txt`）

| 字段 | 不一致 | 例子（库里 → 引擎） |
|---|---|---|
| 起运年龄 | 3610 / 3879 有该字段的行 | SYS0000：5.0 → 7.8 |
| 日柱（连带日主、阴阳、五行） | 70 | RND608：乙未 → 丙申 |
| 月柱 | 31 | EDGE546：戊寅 → 丁丑 |
| 年柱 | 8 | EDGE546：庚寅 → 己丑 |
| 大运方向 | 8 | EDGE546：顺排 → 逆排 |

缺失字段：`day_master_wuxing`/`day_master_yinyang`/`dayun_start_age` 各 249 行、`dayun_direction` 215 行。

152.4 我自己的两次测量错误
先用 `compute_chart()` 比对得到 3898 条不一致——那是拿交付路径比建库路径（`compute_chart` 走真太阳时与边界处理），入口不同不可比，已改为同路径复算。又把「字段缺失」当成「值不同」（279/305）——剔除缺失后收敛为 39/70。两条都写进 `case-notes.md`，不修饰。

152.5 这说明什么
数据是快照、引擎后改：起运年龄几乎整体变了，子时换日与节气交界的柱也变了。抽查 SYS0000（1920-01-01 男，年干己阴、男命逆排，从出生倒退到上一节气大雪约 24 天，按三日折一年约 8 岁）与引擎一致，更像库里存的是旧结果。

152.6 边界
只说明「快照与当前引擎不一致」，不能逐行断定谁对；没有重建数据文件（受 AGENTS.md §4 与 `scripts/check_protected_data.py:30` 保护，需用户明示）。登记 R-58（open / data-drift / medium / P12 / blocks_delivery=false）。

## 153. 载荷与引擎对同一批边界命盘是否算出同一个盘（第 166 批，e529）

### 153.1 为什么测
`check_source_identity` 能证明载荷里的源码与仓库源码字节一致，但证明不了**跑出来的盘一样**。e526 已经证明 PDF 内容包含正确日主，但那只覆盖一张盘。边界时刻（23:00 子时、节气交界）才是裁剪与冻结最容易改变行为的地方。

### 153.2 做法
新探针 `scripts/probe_frozen_chart_parity.py --payload <目录>`：用 `BAZI_API_PORT` 起载荷（`--server-only`、隔离 TEMP 与 `BAZI_DB_PATH`、清 key），对 `tests/case_db.json` 里指定的 id 逐个 `POST /api/chart`，把四柱、日主、大运方向与起运年龄与**本进程内** `compute_chart(..., location="北京")` 比对。纯函数 `compare()` 有 6 条单测（含日柱不符、起运年龄不符、方向不符、提取器一致、未知 id 报错）。

### 153.3 现场
| 载荷 | 结果 | 备注 |
|---|---|---|
| `dist/r130/XuanJiZi` | **PASS 5/5** | SYS0000 / EDGE546 / RND608 / RND609 / EDGE545 与引擎逐柱一致 |
| `dist/XuanJiZi`（r128，已发布血统） | **PASS 5/5** | 同上 |

顺手发现的问题（登记 R-59）：同一命盘把地点写成 `北京` 与 `Beijing`，得到不同的盘。
| 写法 | 解析 | 四月校正 | 1951-04-05 23:00 男 |
|---|---|---|---|
| `北京` | (116.4, chinese_city, +8) | −12 分 | 辛卯 壬辰 乙亥 丁亥 |
| `Beijing` / `beiJing` | (None, country_fallback, +8) | +2 分 | 辛卯 壬辰 丙子 戊子 |
| `Shanghai` | (None, None, None) | 0 分 | 走 no_correction |

机制：`bazi_calculator.py:1814` 只用中文名子串匹配 `PROVINCE_LONGITUDES`；英文写法未命中 → `country_fallback`，经度为 None → `bazi_calculator.py:1908` 之后的「120°E + 均时差」分支；`compute_chart` 的 `location_matched` 仍报 True。

### 153.4 边界
- 只判「载荷 vs 引擎」，**不判盘对不对**；两边同错也会 PASS。
- 只覆盖 5 张盘，不是全量。
- R-59 的修法（补别名表、修正 `location_matched` 语义）是 E 类最小源码修改，本轮不动，等授权。

## 154. e530：R-59 的影响面（默认值本身就是降级写法）

### 154.1 为什么测

e529 发现 `北京` 与 `Beijing` 算出不同的柱。但「有差异」和「用户会撞上」是两件事：
如果产品到处都传中文城市名，这只是一个 API 边角；如果默认值就是英文，那省略参数的每一次调用都走在降级分支上。

### 154.2 做法

1. 全库扫描：`tests/case_db.json` 4128 行，每行用 `compute_chart(..., location='北京')` 与 `location='Beijing'` 各算一次，逐柱比对；同时统计 `true_solar_info.location_matched`。
2. 读默认值来源：`api_server.py`、`mcp_server.py` 的字段声明；`templates/test_minimal.html` 的实际请求。
3. 命令与原始输出见 `evidence/e530-raw/blast-sweep-raw.txt`。

### 154.3 现场

| 项 | 结果 |
|---|---|
| 柱差（4128 行） | 日柱 18、时柱 93、日主 18；月柱/年柱 0 |
| `location_matched`（Beijing） | 4128/4128 全为 `True` |
| REST 默认值 | `api_server.py:417` `location: str = Field("Beijing")`；`:675` `birth_location: str | None = "Beijing"` |
| MCP 默认值 | `mcp_server.py:97` `location="Beijing"`；`:157`/`:178` `location: str = "Beijing"` |
| 桌面页 | `templates/test_minimal.html:28` 固定发 `北京` |

### 154.4 这说明什么

省略 `location` 的 REST/MCP 调用走的是 `country_fallback`（120°E 子午线 + 均时差），而不是中文城市名的经度校正；
两者相差 14–16 分钟，落在 23:00 与节气交界上的出生会翻柱。桌面页不受影响，因为它固定发 `北京`。
`location_matched` 在这条分支上仍然报 `True`，所以调用方从回执里看不出地点没被识别。

### 154.5 边界

本批只做测量，未改源码、未碰默认值。数字只说明「多少行在这些写法之间会变」，
不说明「哪一种写法才是正确答案」——那属于 R-59 待裁的 E 类修改范围（补别名、修正 `location_matched` 语义、默认值怎么定）。

## 155. 省略地名时，载荷走的是哪条分支（e531，第 168 批）

### 155.1 为什么测
R-59 的成因是在源码里读出来的（`bazi_calculator.py:1814` 只认中文名），但「源码里会走兜底」和「发出去的载荷确实走兜底」是两件事。
上一批还发现 REST/MCP 的默认值就是 `Beijing`——若默认值真被用上，那么**不写地名的大多数调用**都落在兜底分支。

### 155.2 做法
起 `dist/r130/XuanJiZi`（`--server-only`、隔离 `TEMP`/`BAZI_DB_PATH`、清 key），对 4 张盘各发三次 `POST /api/chart`：省略 `location`、`北京`、`Beijing`。

### 155.3 现场
| 用例 | 省略 | 北京 | Beijing | 省略==Beijing | 省略==北京 |
|---|---|---|---|---|---|
| 1951-04-05 23:00 男 | 辛卯 壬辰 丙子 戊子 | 辛卯 壬辰 乙亥 丁亥 | 辛卯 壬辰 丙子 戊子 | True | False |
| 2001-02-01 23:00 女 | 庚辰 己丑 乙未 丁亥 | 同左 | 同左 | True | True |
| 1920-01-01 00:00 男 | 己未 丙子 戊午 壬子 | 同左 | 同左 | True | True |
| 1990-05-17 09:00 男 | 庚午 辛巳 壬午 乙巳 | 庚午 辛巳 壬午 甲辰 | 庚午 辛巳 壬午 乙巳 | True | False |

回执：省略时 `adjustment_minutes: 2`、`method: "longitude_correction"`、`location_matched: true`、`birth_info.location: "Beijing"`；
传 `北京` 时 `adjustment_minutes: -12`，其余字段相同。**响应没有经度字段。**

### 155.4 边界
只测 r130 一个载荷、4 张盘；不给出「多少比例的盘会翻柱」的估计（那是 e530 的全库扫描）。本批不改源码。

## 156. 记录一件事：我把六份文档的换行写坏了（e530 内自查自修）

写 e530 的文档时，我把已经是 CRLF 的正文又做了一次 `\n → \r\n`，六份文档（runbook / status / decisions /
裁定索引 / 清单 / 请求表）全变成 `\r\r\n`。症状不是「格式难看」，而是解析直接崩：`check_goal11_requirements`
报「找不到交付主表」、`check_goal11_status_consistency` 报「解析到 0 项」。

修法是一次到位：`replace('\r\n','\n') → replace('\r','') → replace('\n','\r\n')`，
再把受影响文档的 587 处哈希引用与 readiness 重新登记。规矩：**读进来是 CRLF 的文本，绝不再做一次行尾转换。**

## 157. 覆盖安装、卸载残留、卸载后重装（e532）

**157.1 为什么测**：M2 的验收动作里包含「应用和功能里卸载」，但没人测过「同一台机器上装第二次」「卸载之后再装一次」。这两件事用户一定会碰，而且它们失败的方式通常不报错。

**157.2 做法**：`.tmp/e532_reinstall.py`（副本 `evidence/e532-raw/probe-reinstall.py`）用 r130 noreg 安装器，`/DIR=.tmp/e532/app`，依次：装 → 逐文件快照 → 再装一次 → 起载荷验健康 → 卸载 → 两次运行卸载器 → 再装。用户资料 `%LOCALAPPDATA%\XuanJiZi` 只读哈希。

**157.3 现场**

| 步骤 | 结果 |
|---|---|
| 第一次安装 | rc=0，4.6 s，661 文件，exe `ff4d73b1…`，卸载器在位 |
| 第二次安装（同目录） | rc=0，4.7 s，661 文件，exe 同一哈希；**逐文件比对只有 `unins000.dat` 变化**（156,227 → 293,300 B） |
| 重装后起载荷 | healthy，2.29 s |
| 卸载 | rc=0，0.6 s，**目录未消失**，剩 `unins000.exe`（4,465,142 B） |
| 再跑一次卸载 | **rc=1**，`unins000.exe` 仍在 |
| 卸载后重装 | rc=0，4.5 s，661 文件，exe 哈希与首次一致 |

**157.4 说明什么**：覆盖安装不破坏可用性（exe 不变、服务能起），代价是卸载日志按安装次数累加。卸载不是「整目录清空」——卸载器删不掉正在运行的自己，于是留下 4.4 MB 的孤儿；再跑一次它以 rc=1 结束，看起来像失败，其实只是「没东西可删」。

**157.5 边界（含对我早先结论的更正）**：①e514 当时写「安装目录整体删除」，这次实测是**剩一个文件**，以本次为准；②安装后总字节在不同次运行间不可比（133,121,534 / 133,123,092 / 133,132,476 / 133,134,034，差异全在 `unins000.dat`），只有「文件数 + exe 哈希」可复现；③用户资料采样 914 文件 / 82,809,308 B，比 e514 的 815 / 73,415,926 B 多——那是**我们自己跑载荷写进去的缓存**，不是安装器写的，安装器与卸载器三次采样不变；④本批未在中等完整性会话下重复（默认目录、开始菜单、注册表卸载项仍属 M2/R-49）。

## 158. 两实例同库、硬杀、同端口再启：谁的盘还在（e533）

158.1 为什么测
桌面端用户会双击两次、会在任务管理器里结束进程、会忘了上一次还开着。这三种情况下「盘还在不在」比任何功能都重要。

158.2 做法
`.tmp/e533_robustness.py`（副本 `evidence/e533-raw/probe-robustness.py`）：r130 载荷，`--server-only`，`BAZI_API_PORT` 隔离、`BAZI_DB_PATH` 指向 `.tmp/e533/data7878/bazi.db`、TEMP 重定向、五个 key 清空；每一步后跑 `PRAGMA integrity_check`。

158.3 现场
| 场景 | 结果 |
|---|---|
| 两实例、不同端口、同一库 | 各自 `POST /api/chart` 都是 200（`3db6298a23db`、`c15d450ede66`）；inst2 的 `/api/charts` 能看到两张盘；运行中 integrity_check = ok |
| `taskkill /F` 杀掉其中一个 | 被杀进程退出码 1；库里 integrity_check 仍 = ok；存活实例继续列出两张盘 |
| 重启后读回 | healthy=true，`/api/charts` 200 两条；`/data`、`/export`、`/versions` 均 200，`content_hash 16e41d4ba8f4` |
| 同一端口再起一个 | 8 s 内退出，退出码 1，日志 `ERROR: [Errno 10048] error while attempting to bind on address ('127.0.0.1', …)` 后 `Shutting down…/Shutdown complete.` |

158.4 边界
只测 r130 一个载荷、只测 REST（`--server-only`），不涉及桌面窗口与打包外的更新流程；「四实例以上争抢」「网络盘上的库」未测。本轮三处失败全是我自己的探针错误（端点用错、`BAZI_DB_PATH` 用相对路径、库目录未先建），已记在 `evidence/e533-raw/my-probe-errors.md`，不算产品缺陷。

158.5 结论
重复启动不会毁库；硬杀不会毁库；端口被占用时是**明确报错退出**，不是静默挂起。这三条以前只有代码推理，没有回执。

## 159. 写到一半被杀：WAL 下的事务是整体的（e534）

159.1 为什么测
e533 只杀过闲置实例。真正危险的是「正在存盘时被任务管理器结束」——这决定用户会不会看到半张盘或坏库。

159.2 做法
`.tmp/e534_crash_during_write.py`（副本 `evidence/e534-raw/probe-crash-during-write.py`）：r130 载荷、`--server-only`、`BAZI_DB_PATH` 指向 `.tmp/e534/data/bazi.db`（绝对路径）、TEMP 重定向、五个 key 清空；POST 后等 N 毫秒 `taskkill /F`，离线跑 `PRAGMA integrity_check` 与表行数；最后重启载荷读 `/api/charts`。
A 段：单请求 + 40/80/120/200/320 ms。B 段：8 个并发请求 + 5/10/15 ms（把杀点挤进事务窗口）。

159.3 现场
| 段 | 杀点 | 结果 |
|---|---|---|
| A | 40 / 80 / 120 / 200 / 320 ms | 每次都只多 1 条新盘，`charts` 与 `chart_versions` 行数相等，integrity 全 ok |
| B | 5 ms | 8 个并发一个都没提交：`charts=0`、`chart_versions=0` |
| B | 10 ms / 15 ms | 各提交 1 条，行数仍相等，integrity ok |
| 重启 | — | healthy，`/api/charts` 列出已提交的盘，integrity ok |

库为 `journal_mode=wal`。**没有任何一次出现 `charts` 有行而 `chart_versions` 缺行的半写状态。**

159.4 边界
A 段其实没抓在事务里——40 ms 已经晚于提交（写盘比杀点快），这点必须照实说；B 段用并发把窗口挤开，才真正落在写入过程上。仍然只测 r130、只测 `/api/chart` 这一条写路径，PDF 生成与归档修订的写路径未测；网盘/断电等断电级场景不在范围内。

159.5 结论
WAL 下杀进程不会留下半条记录：要么整条提交，要么整条没有。

## 160. PDF 生成到一半被杀：没有脏数据，但也没留下痕迹（e535）

160.1 为什么测
PDF 是唯一要等几秒的用户动作，也是最容易在「正在生成」时被关掉的动作。三种坏结果要分别排除：半份文件、指向消失文件的报告行、永远停在 processing 的任务。

160.2 做法
`.tmp/e535_pdf_crash.py`（副本 `evidence/e535-raw/probe-pdf-crash.py`）：r130 载荷、`--server-only`、隔离 TEMP 与 `BAZI_DB_PATH`、五个 key 清空；建盘 → `POST /api/analyze/pdf` → 0.6 s 后 `taskkill`（生成约 2 s）→ 重启查任务/下载/导出/盘列表 → 重启后再生成一次。

160.3 现场
| 检查 | 结果 |
|---|---|
| 杀进程 | 退出码 1；TEMP 剩 1 个 **0 字节**文件 |
| 重启后被中断的任务 | `/api/jobs/{id}` **404**，`/download` 404 |
| 盘与列表 | `/api/charts` 200、`/data` 200；`/export` 200 且 `reports` 为空——**没有指向消失文件的脏行** |
| 重启后重跑 | `done`，下载 200，**223,302 B**（与 e525 基线一致） |
| 重跑后 TEMP | 0 字节孤儿仍在，另加本次生成的文件 |

160.4 边界
只测 r130、只测单任务的崩溃；没有测「生成中磁盘满」「多个 PDF 任务同时崩」等组合。第一次读下载时我用错路由（`/pdf` 而真实是 `/download`），已记在 `evidence/e535-raw/my-probe-errors.md`。

160.5 结论
没有脏数据、能自愈：崩掉的任务不会留下坏报告行，重启后重跑成功。留下的是**可观测性**问题——用户看不到「中断」，只看到 404；另外 0 字节临时文件会一直躺着。已登记 R-61（low，等裁定是否做启动清扫与中断态标记）。

## 161. 中文用户名下的用户数据目录（e536）

161.1 为什么测
`user_data.py:22-33` 把用户数据放在 `%LOCALAPPDATA%\XuanJiZi`。中文 Windows 的账户名常见且带空格（`C:\Users\张三`），库、临时目录、matplotlib 字体缓存、释放的打包资源都会落进这个路径。以前只验过安装目录（e527），没验过**用户目录**。

161.2 做法
`.tmp/e536_cjk_profile.py`（副本 `evidence/e536-raw/probe-cjk-profile.py`）：把 `LOCALAPPDATA`/`TEMP`/`TMP` 指向 `.tmp/e536/用户 张三/AppData/Local`，**不设** `BAZI_DB_PATH`，五个 key 清空，起 r130 载荷 `--server-only`。

161.3 现场
| 检查 | 结果 |
|---|---|
| 就绪与建盘 | 就绪 1.1 s；`/api/chart` 200（`3db6298a23db`） |
| 读盘与导出 | `/data` 200、`/export` 200、`/api/kb/search?q=正官` 200 |
| PDF | 任务 200、下载 200、**223,302 B**（与 e525 基线一致） |
| 库 | 落在中文目录内，282,624 B，integrity=ok，journal_mode=wal，charts=1 |
| 释放资源 | `resources/18485546-1795485230`，`.complete` 标记 1 个 |
| 临时目录 | `…\XuanJiZi\tmp` 与 `mpl-cache` 均在中文目录内创建 |

161.4 边界
用环境变量模拟中文用户目录，不是在真实 `C:\Users\张三` 上装一遍；不含「用户名带 emoji」「路径超 260 字符」这类更极端的情况，也不含权限受限（只读用户目录）。

161.5 结论
中文+空格的用户目录不影响排盘、导出、知识库检索、PDF 生成与资源释放。这类路径问题以前只有代码推论，现在有回执。

## 162. 超 260 字符的用户目录：开了长路径就能用（e537）

162.1 为什么测
e536 的边界里写了「不含超 260 字符路径」。中文 Windows + OneDrive 同步的用户目录正好会长成这样，而 Windows 默认的 MAX_PATH 是 260——库路径（`%LOCALAPPDATA%\XuanJiZi\bazi_data.db`）一旦超过就会在 OS 层失败。

162.2 做法
`.tmp/e537_long_path.py`（副本 `evidence/e537-raw/probe-long-path.py`）：把 `LOCALAPPDATA`/`TEMP`/`TMP` 指向 256 字符的中文目录（库路径 278 字符、释放资源后最深文件 355 字符），不设 `BAZI_DB_PATH`，起 r130 载荷。先查本机 `LongPathsEnabled`。

162.3 现场（本机 `LongPathsEnabled = 1`）
| 检查 | 结果 |
|---|---|
| 启动 | ready 1.06 s，healthy=true |
| 排盘 / 读盘 / 导出 | `/api/chart` 200（`3db6298a23db`）、`/data` 200、`/export` 200 |
| PDF | 任务 200 → `done`，下载 200，**223,302 B**（与 e525 基线一致） |
| 库 | 该用户目录下只有 1 个 `bazi_data.db`，282,624 B，路径 278 字符 |
| 释放资源 | `resources/18485546-1795485230` 下 79 个文件、`.complete` 存在，最深文件路径 **355** 字符 |

162.4 边界（重要）
本机开了长路径支持，所以 260 字符以上的路径被系统放行。**这证明「开了能用」，不证明「没开也能用」**——`LongPathsEnabled=0` 时需要管理员改注册表且影响全系统，本次没做。因此这条回执不是「长路径永远没问题」，而是「依赖系统长路径开关」。

162.5 结论
开着长路径时，278 字符的库路径与 355 字符的资源释放路径都不影响排盘、导出、PDF。

## 163. 用户数据目录不可写：程序死得没有声音（e538）

163.1 为什么测
e536/e537 只测了「路径长成这样还能不能用」，没测「这个目录根本不能写」。企业锁定机、磁盘满、用户目录被策略设成只读时，用户看到的是双击没反应——这类问题最容易在支持环节被说成「软件坏了」。

163.2 做法
`.tmp/e538_readonly_profile.py`（副本 `evidence/e538-raw/probe-readonly-profile.py`）：`LOCALAPPDATA` 指向 `.tmp/e538/ro/AppData/Local`，TEMP/TMP 指向同树内可写目录；用 `icacls <LOCALAPPDATA>\XuanJiZi /deny <user>:(W)` 拒绝当前用户写权限；起 r130 载荷 `--server-only`，探测 `/api/health` 60 s；结束后 `icacls /remove:d` 还原。

163.3 现场
| 检查 | 结果 |
|---|---|
| ACL 施加 / 还原 | `deny_rc=0`、`restore_rc=0` |
| 健康检查 | 60 s 内从未 200（`URLError: timed out`），进程**退出码 1** |
| 用户数据目录 | 没有任何库文件生成 |
| 载荷日志（346 B，全文见 `payload.log`） | `Traceback … File "desktop_app.py", line 34, in <module> … File "user_data.py", line 65, in bundle_resource_dir … PermissionError: [WinError 5] 拒绝访问` |

163.4 为什么「没有声音」
`desktop_app.py:34` 是冻结分支里的**模块级语句**（`BASE_PATH = user_data.bundle_resource_dir(sys._MEIPASS)`），在任何窗口、任何 HTTP 服务起来之前执行；`user_data.py:60-70` 在这个分支里 `os.makedirs(<LOCALAPPDATA>\XuanJiZi\resources)` 释放打包资源。于是失败发生在「还没开始」的阶段：窗口不会出现，窗口版 exe 没有控制台，traceback 写进被丢弃的流，用户与支持人员都拿不到原因。

163.5 登记与边界
登记 **R-62**（open/defect/medium/P11/blocks_delivery=false）：等 E 类授权，把该失败转成用户可见提示（含目录路径与建议）。边界：用 ACL 模拟「不可写」，不是真磁盘满；只测 r130 与冻结入口。

## 164. 安装目录只读：程序不靠写自己那一格活着（e539）

164.1 为什么测
`Program Files` 对标准用户是只读的。如果程序要往 exe 旁边写东西（缓存、配置、卸载信息），装到 `Program Files` 就会出问题；反之则说明「用户数据与程序分离」这条设计真的成立。

164.2 做法
`.tmp/e539_readonly_install.py`（副本 `evidence/e539-raw/probe-readonly-install.py`）：把 `dist/r130/XuanJiZi` 复制到 `.tmp/e539/Program Files/XuanJiZi`，`icacls /deny <user>:(W)` 设不可写；`LOCALAPPDATA` 指向同树可写位置；起 `--server-only`；结束时 `icacls /remove:d` 还原。安装目录在运行前后各做一次 sha256 manifest，**还原 ACL 后**再比对。

164.3 现场
| 检查 | 结果 |
|---|---|
| ACL | `deny_rc=0`、`restore_rc=0` |
| 启动 | healthy=true |
| 排盘 / 读盘 / 导出 | `/api/chart` 200（8,542 B，`3db6298a23db`）、`/data` 200、`/export` 200（8,918 B） |
| 知识库检索 | `/api/kb/search?q=正官` 200（2,764 B） |
| PDF | 提交 200 → 下载 200，**223,302 B** |
| 安装目录 | 659 个文件，**changed=0 / added=0 / removed=0** |
| 用户数据 | `bazi_data.db` 282,624 B、`bazi_kb.db` 757,760 B，都在 `%LOCALAPPDATA%\XuanJiZi` |

164.4 一个测量假象（保留）
第一版在持 deny ACE 时原地 `rglob` 安装目录，得到 0 个文件，于是我一度把「安装目录被清空」写进结论。改成「运行前后各做一次 sha256 manifest，还原 ACL 后再比」才得到真实结果：659 个文件一个都没变。**带 deny 的目录上原地枚举不可信**，这条留给后来者。

164.5 结论
安装目录只读时，排盘、导出、知识库检索、PDF 全部正常，且没有任何文件写进安装目录——用户数据与程序是分离的。

## 165. 模型服务不可达：用户看得到，回执看不到（e540）

165.1 为什么测
M1 要证「已发布的结构化结论」，但这需要真凭据。不需要凭据也能测的一件事是：**当模型调不通时，用户会看到什么**。断网、公司代理、额度耗尽在真实用户那里很常见。

165.2 做法
`.tmp/e540_provider_down.py`（副本 `evidence/e540-raw/probe-provider-down.py`）：起 r130 载荷 `--server-only`，把 `DEEPSEEK_BASE_URL`/`ANTHROPIC_BASE_URL`/`KIMI`/`GLM`/`QWEN` 全指向 `127.0.0.1:9`（本机关闭端口），API key 用占位值，TEMP 与 `BAZI_DB_PATH` 隔离。**本机没有产生任何外呼**。

165.3 现场
| 检查 | 结果 |
|---|---|
| 启动 | healthy 1.06 s |
| 排盘 | `/api/chart` 200，8,542 B |
| 聊天流 | 200，**5.25 s**，562 B，事件 `tool → reply×3 → done` |
| 正文 | `⚠️ 连接错误: <urlopen error [WinError 10061] …无法连接。>` → `⚠️ AI 服务暂不可用。请检查 … API_KEY …` → `**本地分析**: 日主壬水…12.5%（水 1 / 五行计数合计 8）` |
| `done` 事件 | `degraded: ""`（空）、`analysis_id` 有值、`archive_id: null` |
| `/api/analyze` | 200，6,430 B，确定性模板报告（不需要模型） |

165.4 结论与缺口
**用户侧是好的**：5 秒内拿到明确文案「连接错误 / AI 服务暂不可用 / 检查 Key 与网络」，并带一份本地兜底分析，不是干等也不是白屏。

**回执侧有缺口**：同一场景下 `done.degraded` 是空字符串，而知识库失败路径会写「知识检索失败」（`api_server.py:3241-3253`）。也就是说：正文告诉用户「降级了」，机器可读字段却说「没有降级」。依赖该字段显示徽标/统计的前端会把这次降级算成正常回答。登记 **R-63**（low，E 类候选）。

165.5 边界
只测 r130、只测「服务完全不可达」；没测「返回 401/429/超时中途断开」等具体错误码，也未测桌面端对 `degraded` 字段的实际消费方式。

## 166. 非法输入：11 个用例全部 422，但两个「合法的沉默」（e541）

166.1 为什么测
用户会填 2 月 30 日、会写 25 点、会漏字段。这类输入如果落到 500，就是崩溃；如果落成 200，就是「算了一张错的盘」。两种情况都不是「报错」，所以必须逐个看。

166.2 做法
`.tmp/e541_invalid_input.py`（副本 `evidence/e541-raw/probe-invalid-input.py`）：起 r130 载荷，对 `/api/chart` 发 11 个非法/边界请求，记录状态码与返回消息。

166.3 现场
| 用例 | HTTP | 返回 |
|---|---|---|
| month=13 | 422 | Input should be less than or equal to 12 |
| day=32 | 422 | Input should be less than or equal to 31 |
| 1990-02-30 | 422 | Value error, 1990年2月最多28天，不能是30日 |
| year=1800 | 422 | Input should be greater than or equal to 1900 |
| year=2200 | 422 | Input should be less than or equal to 2100 |
| hour=25 | 422 | Input should be less than or equal to 23 |
| minute=60 | 422 | Input should be less than or equal to 59 |
| gender="x" | 422 | String should match pattern '^(male\|female)$' |
| location="" | **200** | 出盘（空串当作未提供，走 120°E 兜底，同 R-59） |
| 缺 gender | **200** | 出盘，`chart_id` 与显式 male **完全相同** |
| 空 body | 422 | Field required |

**没有任何 5xx。** 校验层是可靠的，中文日历消息也写得对（闰年 2 月会到 29 天，1990 年 28 天这条属实）。

166.4 两个「合法的沉默」
- `location=""` 被当成「没给」，于是走 120°E 兜底分支（R-59 同一成因）。
- **缺 `gender` 字段时按 male 出盘**：同一出生，缺 gender 与显式 male 得到同一 `chart_id`（`2213ef7ee2e9`，大运**顺排**），而 female 是 `f8663fa73af2`（**逆排**）。大运方向在男女之间相反——少传一个字段，拿到的是另一张盘。登记 **R-64**。

166.5 边界
只测 `/api/chart` 一个端点与 r130 一个载荷；不含日期格式错误（字符串）、时区字段、`hour_unknown` 等专门分支。

## 167. 三个 PDF 同时生成：各写各的，没有串台（e542）

167.1 为什么测
PDF 生成是最慢的一步，用户等不及会连点。如果任务之间共享临时文件名或全局状态，就会出现「A 的报告里写着 B 的生辰」——这种错用户很难发现，但性质很严重。

167.2 做法
`.tmp/e542_concurrent_pdf.py`（副本 `evidence/e542-raw/probe-concurrent-pdf.py`）：起 r130 载荷（TEMP/DB/端口隔离、清 key），建三张不同的盘（A：1990-05-17 09:00 男、B：1985-11-03 14:30 女、C：1972-03-21 23:10 男），几乎同时提交 3 个 `/api/analyze/pdf`，轮询到结束，各自下载并抽全文。

167.3 现场
| 用例 | chart_id | 任务 | 下载 | 字节 | 抽文字数 |
|---|---|---|---|---|---|
| A | `3db6298a23db` | done | 200 | 223,302 | 2,654 |
| B | `1bbc4f59ceab` | done | 200 | 216,691 | 2,671 |
| C | `df7bacacdcb4` | done | 200 | 215,841 | 2,664 |

三任务提交耗时 0.01 s；载荷就绪 1.11 s。

167.4 归属检查（这轮的重点）
每份 PDF 必须含**自己的**出生日期与性别，且不含其他用例的日期：

| 用例 | 含自己日期 | 含自己性别 | 含其他用例日期 |
|---|---|---|---|
| A | True | True | 无 |
| B | True | True | 无 |
| C | True | True | 无 |

167.5 边界与结论
只测 3 个并发、只测 r130。结论：并发下各任务按各自 chart 生成，没有串台。结束时 TEMP 里仍剩一个空目录，与 R-61 同一成因（生成成功也不清扫），已并入该条 progress。


## 168. 缺 gender 与部分保存：把两个「沉默」改成会说话的错（e543）

### 168.1 为什么测
R-64 与 R-56 都是「不该沉默的地方沉默了」：缺 `gender` 时服务端按 male 出盘，用户不会知道；只发 `chart_id` 调保存时服务端 200 并把命盘内容清空。两者都不报错，只在事后被发现。2026-11-26 Codex 裁定授权把这两处改成显式契约。

### 168.2 做法
- R-64：新增 `ChartBirthInfo(BirthInfo)`，`gender: str = Field(..., pattern="^(male|female)$")`；`/api/chart`、`/api/chart/candidates` 用它；`/api/solar-time` 保持可省略。
- R-56：`SaveChartRequest` 三字段改为 `Optional`（默认 `None`）；`api_save_chart` 对「盘不存在且没有 birth_info/chart_data」返回 422 `incomplete_chart`，其余走新增的 `data_store.save_chart_partial()`：只覆盖显式提供且非空的字段。
- 新测试 `tests/test_chart_input_contract.py` 14 条；兼容性修改 `tests/test_api.py`、`tests/test_rate_limit.py` 里 8 处 `/api/chart` 请求补上 `gender`。

### 168.3 现场（源码实测，不是 r130 载荷）
| 场景 | 结果 |
|---|---|
| 缺 / 空 / `Male` / `x` 的 gender | 全 **422**（`/api/chart`、`/api/chart/candidates`） |
| 显式 male / female | 200，`3db6298a23db` / `cc297ca0d60f`，方向一顺一逆 |
| 只传 `{"chart_id": id}` | 200 `{"status":"ok","version":1}`，`/data` 前后 **8,803 B 逐字节相同** |
| 传空 `birth_info: {}`、`chart_data: null` | 200，内容不变 |
| 改名 | 200，`current_version` 仍 1，`birth_info` 保留 |
| 局部 `chart_data` 更新 | 200，版本升到 2，`name` 保留（`name_kept True`） |
| 新建但无数据 | **422** `{"code":"incomplete_chart"}` |

回归：`test_chart_input_contract + test_api + test_rate_limit + test_q1_input_domain_guards + test_bazi_calculator_time_basis` = 90 passed；版本/存储/稳定性九文件 = 84 passed；`ruff` All checks passed；`mypy data_store.py`（白名单内）Success。

### 168.4 边界
- 本批**只改源码，不构建**：`dist/r130/XuanJiZi` 仍是修复前产物，安装版行为仍是旧契约（缺 gender 出盘、部分保存清空）。安装版复验必须等新构建，属后续批次。
- 断言覆盖的是「请求契约」，不是「排盘结论正确」——四柱与真太阳时的正确性仍由 P05/P08 其它证据承担。
- 全量套件本批两次。第一次 18 failed / 4406 passed（970 s 级），逐组归因见 `evidence/e543-raw/fullsuite-triage.md`：**12** 个是我自己写的 `test_check_skip_inventory.py` 的子进程编码缺陷（已修，模块 15 passed）、2 个是本批尚未登记哈希所致（revise 后消失）、4 个是 R-04/R-05 冻结链的既有失败（IDs 与 pinned baseline 逐字相同）。第二次（修复后，`evidence/e543-raw/fullsuite-second.txt`）：**4 failed / 4422 passed**，只剩那 4 条既有失败。
- 数字更正（具名）：上句初版写「13 个编码缺陷」，按 `grep -c "^FAILED …"` 实数为 12（18 = 12 + 2 + 4）。凭印象写数与数出来的数，我这次搞混了一次。
## 169. R-59 实施：地名写法归一 + 回执自证（第 181 批，e544）

### 169.1 为什么测
e529/e530 已证「Beijing」与「北京」不是同一个地点：前者落 country_fallback（120°E + 均时差），后者按 116.4°E 校正，差 14–16 分钟，1951-04-05 23:00 男的日柱与时柱都会翻。更糟的是回执里 `location_matched` 对未命中的写法仍报 `True`，调用方看不出地点没生效。2026-11-26 Codex 裁定要求：统一已知别名、回执显示经度/时区/来源/精度限制、`location_matched` 仅真命中为真、保留「未提供」与「指定城市」的区别。

### 169.2 做法（只改源码，未构建）
- `bazi_calculator.py`：新增 48 条英文/拼音 → 中文城市别名表与 `normalize_location_name()`（按 ASCII 词边界匹配，避免 `xian` 命中 `Malaysian` 这类子串）；新增 `LOCATION_NOT_PROVIDED` 哨兵，`_find_location_info()` 见到哨兵直接返回「未提供」并在 `_solar_time_last_info` 里记 `source=not_provided`；`compute_chart(location=None)` 用哨兵走原来的 120°E 兜底（数值不变），回执新增 `location_input / location_status / location_source / location_canonical / longitude / tz_offset / precision_note`，`location_matched` 改为「拿到了城市经度且不是 no_correction / user_adjusted」；新增 `location_precision_note()` 统一文案。
- `api_server.py`：`BirthInfo.location` 默认从 `"Beijing"` 改为 `None`（不传即未提供，不再冒充北京）；`ClientCreate.birth_location` 同步改 `None`；`/api/solar-time` 回执补齐同一组字段。
- `mcp_server.py`：10 处 `location="Beijing"` 默认值改 `None`，太阳能校正调用同样走哨兵。
- 新增 `tests/test_location_aliases.py`（18 条）：别名归一、`Beijing`/`北京` 四柱相同、边界盘钉住 `乙亥/丁亥`、`Atlantis` 与空串未匹配、未提供状态与经度、回执字段完整、`/api/chart` 与 `/api/solar-time` 三种地点状态的契约。

### 169.3 现场（源码 venv；载荷 r130 仍是旧契约）
| 地点写法 | 经度 | 来源 | 状态 | matched | 边界盘（1951-04-05 23:00 男） |
|---|---|---|---|---|---|
| `北京` | 116.4 | chinese_city | matched | True | 辛卯 壬辰 **乙亥 丁亥** |
| `Beijing` / `beijing` / `BEIJING` / `Beijing, China` | 116.4 | chinese_city | matched | True | 同上（修前是丙子 戊子） |
| 未提供（`None`） | — | not_provided | not_provided | False | 辛卯 壬辰 丙子 戊子、adj +2 |
| `Atlantis` | — | none | unrecognized | False | adj 0、method no_correction |
| `Malaysia`（只到国家） | 101.687 | international_city | matched | True | — |

回归：`tests/test_location_aliases.py` + 9 个相关模块 **154 passed**；`ruff` 4 文件 All checks passed；`mypy bazi_calculator.py` 仍报 1 条 `_solar_time_last_info` 缺注解——已用 `git show HEAD:bazi_calculator.py` 复跑确认为**修前既有**（HEAD 第 1773 行同样报），本批未引入。

### 169.4 边界
只证明「源码层的写法归一与回执自证成立」。**载荷 r130 不认别名、回执没有这些字段**，安装版复验要等新构建；别名表只覆盖 48 个常见城市，未覆盖的写法仍按 unrecognized 如实报错，不做模糊猜测。精度说明是「城市代表值 ±0.5°」的量级提示，不是逐点天文计算。
## 170. R-63：模型不可达时，机器可读回执也要说「降级了」

**170.1 为什么测**

e540 把 r130 载荷的 provider 全指向 `127.0.0.1:9` 后，聊天流 200、正文三段（连接错误 / AI 服务暂不可用 / 本地分析），
但 `done.degraded` 是空字符串。正文说降级、机器字段说正常，任何依赖该字段做徽标或重试判断的前端都会算错。
这不是功能坏了，是两套叙述打架——比单个 bug 更容易漏，因为界面看起来一切正常。

**170.2 做法**

`api_server.py` 三条会发 `done` 的流各自记录降级原因：

| 流 | 做法 |
|---|---|
| `/api/chat/stream` | 新增 `model_degrade`，模型异常分支写「模型调用失败」；`done.degraded` 汇总「模型失败 + 知识检索失败/为空」，用「；」拼接 |
| 档案追问 | 硬编码 `'degraded': ''` 改为 `followup_degrade`，上游报错写「模型调用失败」 |
| 档案修订 | done 里原本没有该字段，新增 `'degraded': revision_degrade` |

回归用 `tests/test_r63_degraded_model_failure.py`（3 条）：模型失败、模型+检索双失败、正常流仍为空。

**170.3 现场**

| 检查 | 修前（e540，r130 载荷） | 修后（e545，源码） |
|---|---|---|
| chat 流状态 / 耗时 | 200 / 5.25 s / 562 B | 200 / 5.26 s / 958 B |
| `done.degraded` | `""` | `模型调用失败` |
| 正文 | 连接错误 → AI 暂不可用 → 本地分析 12.5% | 同（文案未改） |

证据：`evidence/e545-raw/live-degrade.txt`（同场景实跑）、`before-after.md`（改了什么 + 边界）、`tests.txt`（36 passed）。

**170.4 边界**

只改「失败怎么被描述」，没改失败判定、重试策略与提示文案；装出来的 r130 载荷仍是旧行为，
要等新构建才谈安装版回执。正常流仍写空字符串，没有把正常当降级。
## 171. R-62：启动失败时，程序要能说清「哪一步、哪个目录、怎么办」

**171.1 为什么测**

e538 已经证明：`%LOCALAPPDATA%\XuanJiZi` 不可写时，`desktop_app.py` 模块级 `bundle_resource_dir` 抛
`PermissionError: [WinError 5]`，窗口版 exe 没有控制台，traceback 进了被丢弃的流——用户看到的是「双击没反应」。

**171.2 做法**

- `user_data.report_startup_failure(context, exc, detail=None, show_dialog=True)`：
  生成含「阶段 / 原因 / 位置 / 建议」的一段话；按 `LOCALAPPDATA → APPDATA → USERPROFILE → temp → cwd` 依次尝试写
  `startup-error.log`；写不进去也不抛，返回 `None`；同时打印到 stderr，并在 Windows 上弹 `MessageBoxW`（弹窗自身失败静默）。
- `desktop_app.py` 冻结分支把 `bundle_resource_dir` 包进 `try/except OSError`，失败时调用上述函数并 `SystemExit(1)`。

**171.3 现场**（`.tmp/e546_live_startup.py`，`icacls /deny (W)` 真实拒绝 + `sys.frozen=True` 模拟冻结分支）

| 项 | 结果 |
|---|---|
| 退出码 | **1** |
| stderr | 阶段「释放运行资源到用户目录」+ `PermissionError: [WinError 5] 拒绝访问` + 目录 + 建议 + 日志路径 |
| 对话框 | 已捕获全文（`evidence/e546-raw/dialog.txt`，本会话无交互桌面，用记录代替真弹） |
| 日志 | `evidence/e546-raw/startup-error.log`（两次失败各一段） |

**171.4 边界**

只覆盖「启动阶段资源释放失败」这一处；其它启动失败（模板缺失、端口占用）仍走原路径。
装出来的 r130 载荷还是旧行为，等新构建再验窗口版。
## 172. R-61：任务被打断时，要能被认出来，而不是「查无此任务」

**172.1 为什么测**

e535/e542 实测：PDF 生成中途被 `taskkill`，重启后 `/api/jobs/{id}` 与 `/download` 都是 404，TEMP 还留 0 字节孤儿。
用户无法区分「没生成」和「生成到一半崩了」，也没有任何东西告诉运维「这个任务被打断了」。

**172.2 做法**

- `data_store` 新增 `pdf_jobs` 表（`job_id / chart_id / status / error / filename / created_at / finished_at`）与
  `start_pdf_job` / `finish_pdf_job` / `get_pdf_job` / `interrupt_active_pdf_jobs`，状态集 `PDF_JOB_STATUSES`。
- `api_server`：提交时落库；`done`/`error` 回写；**启动**时把残留 `processing` 标 `interrupted`（`recovered_after_restart`）；
  **确认退出**时标 `interrupted_by_shutdown`；`/api/jobs/{id}` 内存没有就查库，返回 `status/error`；
  退出清理只删本进程记录过的临时文件（`tmp_paths`）。

**172.3 现场**（源码进程，隔离 `BAZI_DB_PATH`/TEMP，端口 8147，`.tmp/e547_live.py`）

| 步骤 | 结果 |
|---|---|
| 提交 PDF | 200，`job_id=4e73f2ca3370` |
| `taskkill /F` 后重启 | healthy |
| 再查同一 job | **200** `{"status":"interrupted","error":"recovered_after_restart","download_url":null}` |
| 再跑一次完整链路 | `done`，下载 **223,302 B** |
| 库内 | `('4e73f2ca3370','interrupted','recovered_after_restart',None)`、`('21ae09d59570','done',None,'report_…pdf')` |

**172.4 边界**

「确认退出」这条路径（`interrupted_by_shutdown`）在 Windows 上无法用 `TerminateProcess`/`taskkill /F` 触发，
由单测覆盖代码路径；现场只证了硬杀后的重启恢复。安装产物的同一场景要等新构建。
## 173. R-58：数据集不是文档，它得说清自己是哪一天的

**172.1 为什么测**

`tests/case_db.json`（4128 行）是 `tests/build_case_db.py` 用 `calculate_four_pillars` 生成的，
那条路径不做真太阳时校正、`location` 参数根本没被使用；交付入口 `compute_chart` 会做。
按「北京」口径复算，柱差 **year 8 / month 31 / day 17 / hour 181**。
数据本身是受保护产物（AGENTS §4 禁改），所以能做的不是「重生成成当前行为」——
那会把回归基准变成自证——而是**把它标注成快照**。

**172.2 做法**

- `tests/case_db.snapshot.json`：`sha256` / `bytes` / `snapshot_of` / `generated_by`（点名走的是
  `calculate_four_pillars`）/ `reference_for_drift`（`compute_chart(..., location='北京')`）/ `drift`
  （四个柱差 + 「换 `Beijing` 写法数字会变」的限定）/ `applicability`（只作回归快照，不作当前口径基准）。
- `scripts/check_protected_data.py` 增加 `snapshot_problems()`：缺标注、缺字段、`sha256` 或 `bytes`
  与当前字节不符、`snapshot_of` 指错文件，都判 FAIL。

**172.3 现场**

| 项 | 结果 |
|---|---|
| 复算 4128 行 | year 8 / month 31 / day 17 / hour 181（8.2 s，`location='北京'`） |
| 标注 | 1194 B，`sha256` 与数据集当前字节一致 |
| 门 | `RESULT: PASS`（`protected=11 declared=11 content=11`） |
| 测试 | `tests/test_check_protected_data.py` **23 passed** |

**172.4 边界**

门只判「标注与文件是否对得上」，不判断漂移数字准不准（那是测量的事），也不阻止有人重写数据集——
重写后标注失配会立刻失败，逼着重新测量并留档。
## 174. 七项修复之后跑一遍全量：9 failed 里只有 5 条是我造成的

**174.1 为什么跑**

R-64/R-56/R-59/R-63/R-62/R-61/R-58 依次落地，中间只跑过相关子集；`bazi_calculator.py`、`api_server.py`、
`data_store.py` 都动过，需要一次全量确认「没把别处弄坏」。

**174.2 现场**

| 项 | 结果 |
|---|---|
| 命令 | `.venv\Scripts\python.exe -m pytest tests -q` |
| 结果 | **9 failed / 4452 passed / 6 skipped / 1 xfailed / 11 errors**（959.51 s） |
| 分类 | 5 = `test_bazi_calculator_e2e::test_e2e_snapshot[*]`（新，R-65）<br>4 = `test_phase8_marriage_capability`（既有 R-04/R-05）<br>11 = `test_e2e*.py` 的 error（playwright 环境，见 174.3） |
| 对照 | e543 全量同一基线时为 4 failed / 4422 passed；本批多出的 5 条全部指向快照形状 |

**174.3 环境类 error 的实情**

11 条 error 全部是 playwright 启动失败：`mkdtemp '<路径>/playwright-artifacts-XXXXXX'` 的
`ENOENT`/`WinError 5`。本会话试过把 `TEMP`/`TMP` 指到仓库内（MSYS 路径与 Windows 路径两种写法），
pytest 建 `pytest-of-Administrator` 仍被拒；而同一进程里 Python 直接写该目录是成功的。
所以这条**在本会话没有复现出「改 TEMP 即通过」**，按环境问题记，不当产品缺陷，也不当已解决。

**174.4 边界与结论**

全量只能说明「除下述三类外全部通过」：①5 条快照与新回执形状冲突（需裁定）；②4 条 phase8 既有失败；
③11 条 e2e 环境 error。**不**等于交付可接受，也不改 pinned 基线（`fullsuite-baseline.json` 仍是 e323）。
## 175. e2e 的 11 条 error：环境，不是产品

**175.1 起因**

e549 跑全量时 `tests/test_e2e*.py` 有 11 条 error，当时只写「未复现改 TEMP 即通过」。本批把它拆到底。

**175.2 环境事实**

| 项 | 值 |
|---|---|
| `TEMP` / `TMP` | `C:\Users\Administrator\AppData\Local\Temp` |
| `tempfile.gettempdir()` | `G:\project\agent`（**不是** `%TEMP%`） |
| 该 `%TEMP%` 下 mkdir / 写文件 / mkdtemp | 全部 `PermissionError: [WinError 5]` |
| 仓库内 `.tmp\pwtemp` 下同三项 | 全部 ok |

即：本机令牌写不了 `%TEMP%`，`tempfile` 静默回退到 cwd；pytest 与 Playwright 仍各按 mkdtemp 找目录，
于是落在仓库根或撞上残留的 `pytest-of-Administrator`。

**175.3 两个必须同时做到的细节**

1. `TEMP`/`TMP` 用 **Windows 路径形式**（`G:\project\agent\.tmp\e2e-temp`）；写成 MSYS 形式 `/g/...`
   子进程收到 `\g\project\...` → `ENOENT`，容易被误读成「目录不存在」。
2. 用一个**新建**目录；旧 `.tmp/pwtemp/pytest-of-Administrator` 会让 pytest 重建失败（`WinError 5`）。

**175.4 定论**

| 命令 | 结果 |
|---|---|
| `pytest tests -q`（未修 TEMP） | 9 failed / 4452 passed / 6 skipped / 1 xfailed / 11 errors |
| `TEMP,TMP=仓库内新目录 pytest tests/test_e2e.py -q` | 7 passed / 24.19 s |
| `TEMP,TMP=仓库内新目录 pytest -m e2e -q` | 11 passed / 4468 deselected / 40.83 s |

11 与 11 一一对应 → 那批 error 全是环境。`test_bazi_calculator_e2e.py` 的 5 条快照失败仍在（R-65，与本条无关）。

**175.5 已同步**

`AGENTS.md` 的 Project Learnings 那一行按本节收紧（Windows 路径形式、静默回退、残留目录），
下次不必再踩。本批没有新开残留：这是环境事实，不是产品缺陷。
## 176. 干净 TEMP 下的全量复核：把「环境噪音」从数字里挤出去

**176.1 为什么测**

e549 的全量数字（9 failed / 4452 passed / 11 errors）混着 11 条环境 error，任何人拿它当基线都会被误导。
e550 已证明这 11 条是 `%TEMP%` 不可写 + `tempfile` 静默回退 cwd 造成的，本批在同一机器、同一源码上重跑一次干净的。

**176.2 做法**

`TEMP`/`TMP` 指向仓库内新建目录（Windows 路径形式），`pytest tests -q` 一次：
`9 failed / 4463 passed / 6 skipped / 1 xfailed / 0 errors`（`2867.45` 秒）。

**176.3 现场**

| 失败 | 数量 | 归属 |
|---|---|---|
| `test_bazi_calculator_e2e.py::test_e2e_snapshot`（male_1993 / female_1988 / solar_my / zi_hour / female_2000） | 5 | R-65（等裁：重生成 or 双写） |
| `test_phase8_marriage_capability.py`（4 条） | 4 | R-04/R-05 既有 pinned 基线 |

与 e549 对比：error 11 → 0，passed 4452 → 4463，失败集合**完全相同**。

**176.4 边界**

这一次仍是单轮数字，不改 pinned 基线（`latest_fullsuite_evidence` 仍 e323）。
R-33 要求的「连续 3 次全量 0 失败」在 R-65 裁定前无法满足——那 5 条属于结论未定，不是修得动的。
## 177. R-65：先修源码里的「上一次的地点」，再迁移快照

**177.1 裁定的两个不同意**

裁定指出：四个北京样例是**期望值该更新**（`Beijing` 现按 116.4° 校正，比旧快照早约 14–15 分钟），
而 `solar_my` 是**源码缺陷**——输入马来西亚、时间已由用户校正，程序仍输出「北京 116.4°」。

**177.2 缺陷机制**

`compute_chart` 在 `time_basis=true_solar` 分支不调用 `calculate_true_solar_time`，随后仍从模块级
`_solar_time_last_info` 读经度/城市/时区。同进程里前一次若查过北京，本次回执就写成北京。
修法：true_solar 分支不读该全局（`loc_info = {}`），其余分支不变。

**177.3 先红后绿**

`tests/test_solar_time_receipt_stale_state.py` 三条：用户校正时无地点字段；先查北京再算 solar_my 不得泄漏；
civil 盘仍报 `matched/116.4/北京`。修复前第 2 条失败（`1 failed, 2 passed`），修复后 21 passed。

**177.4 快照定向迁移**

只改 `data.solar_time` 与 `data.true_solar_info`：五例各一段 diff；四柱、大运、十神等全部逐字比对通过
（脚本内断言，不通过就拒绝迁移）。diff 全文见 `evidence/e552-raw/snapshot-migration.txt`。
`solar_my` 迁移后 `longitude=null`、`location_status=not_applicable`、`precision_note` 改为「未取得该地点的城市经度」。
迁移后 `tests/test_bazi_calculator_e2e.py` **9 passed**。

**177.5 边界**

只动这两段，未重生成整份快照；本轮未重跑全量（裁定明确无须）。安装产物仍是旧契约，需新构建后复验。

## 178. phase8 那 4 条常红测试：不是基线没更新，是输入源库被钉了字节

178.1 为什么测：e551 全量把 4 条 phase8 失败写成「R-04/R-05 pinned baseline」，那只是一句推断。要能判「是不是我的改动弄坏了」，必须指出失败的那一个文件、以及它为什么不可能一致。

178.2 做法：单跑 `tests/test_phase8_marriage_capability.py`，读子进程里的 FAIL 行；再把 `docs/phase8/marriage-capability/phase8_freeze_manifest.json` 与 `provenance.json` 里该文件的声明哈希与磁盘哈希对齐；最后逐表比对磁盘源库与冻结快照 `kb_snapshot.db` 的表/行数。

178.3 现场：

- 唯一 FAIL 行：`FAIL  knowledge-base/bazi_kb.db SHA 一致  (raw_bytes)`；同一次输出里其余 27 条全部 ok。
- 冻结记录（manifest entries[] 与 provenance raw_bytes[]）：`115bace4efa66fd82455dc4e8c79610d7f6c751585e47769583caaf1ab7fb83e`，冻结提交 `0f74de27`（2026-08-13 11:24:54 +0800）。
- 磁盘：`3bed354c0bf9b67c9ddf7a1d8b0a1d8037a6cb2a97f10f3a4f8b3feb24d968d6`，757,760 B，mtime `2026-10-21T18:13:40`。
- 磁盘源库 15 表 / 4,719 行；冻结快照 12 表 / 4,624 行；多出 `wuyun_liuqi`(22) / `yangzhai`(10) / `ziwei_patterns`(60)，`sqlite_sequence` 8 vs 5。
- 只读证据：pytest 对源库一律 `mode=ro`，会话内两次全量与本次单跑之后 mtime 仍是 2026-10-21，说明没有被写。

178.4 结论：冻结清单把「输入源库」按 raw_bytes 钉死，而该库在冻结后两个月被扩充过 3 张表；源库是输入不是产物，钉字节必然崩，与 R-04/R-05 的 pinned 指标无关。登记 **R-66**，收口方式三选一（内容哈希 / 源库移出清单只钉快照 / 重新冻结并登记扩充说明），均需裁定。

178.5 边界：本条只证明「这 4 条失败出自同一个文件、且该文件字节不可能等于冻结值」；不证明那 3 张新表的内容正确，也不等于 phase8 的其余 27 条产物有问题。

## 180. 知识库源库被原始字节钉死：换口径也救不回来（e555，Round 259）

**180.1 为什么测**：R-66 的三选一里，(a)「改成内容哈希」听起来最省事；但在给出建议前必须先算一遍「换成内容哈希会不会真的变绿」。

**180.2 做法**：只读打开两个文件，各算两组哈希——文件原始字节 SHA-256；内容哈希（表名 + 列名 + 行数 + 排序后每行 repr，逐表拼接再哈希）。不改数据、不改清单。

**180.3 现场**

| 文件 | 字节 | 表 | 行 | 原始哈希 | 内容哈希 |
|---|---|---|---|---|---|
| `knowledge-base/bazi_kb.db` | 757,760 | 15 | 4,719 | `3bed354c…` | `9e107181…` |
| `docs/phase8/marriage-capability/kb_snapshot.db` | 757,760 | 12 | 4,624 | `071504d2…` | `0141c307…` |

**180.4 结论**：清单钉的是「冻结那天源库的字节」。换成内容哈希比，**9e107181… ≠ 0141c307…** 仍然不等——选项 (a) 单独用不能恢复绿灯，除非把期望值重钉到今天的内容（那就等于选项 (c) 重新冻结）。能不动期望值就变绿的只有选项 (b)：源库移出冻结清单，只钉不可变的产物 `kb_snapshot.db`。

**180.5 边界**：这里只回答「换成内容哈希会不会变绿」，不回答「源库该不该进清单」——那是裁定方的问题，登记在 R-66。另记一次我自己的假警报：先用「一律按原始字节」的临时脚本扫 28 条清单，报 21 条不符，那是忽略了每条自己声明的 strategy（`json_canonical`/`jsonl_canonical`/`git_canonical_lf`/`raw_bytes`）。

## 179. R-33 的机器证据：junitxml → 逐文件收集/执行/通过（e554）

### 179.1 为什么测

R-33 的收口条件是「连续三次全量 0 失败」，裁定还点名要能证明 `tests/test_fetch_sanming_chapters.py` **自身**被收集、被执行、且全通过。翻遍历史证据：e66 只有 traceback 与 FAILED 行号、e451 只列行号，都证明不了这件事。日志能说明「有人跑过」，说明不了「这个文件跑了且全绿」。

### 179.2 做法

新增 `scripts/verify_suite_coverage.py`：读 pytest 的 `--junitxml` 输出（机器可读、逐 nodeid），按测试文件汇总收集 / 执行 / 通过 / 失败 / 错误 / 跳过；任一 `--require` 文件未收集、全被跳过、或有失败/错误即 FAIL。配 `tests/test_verify_suite_coverage.py` 12 条单测。

### 179.3 现场

对目标文件实测（`tests/test_fetch_sanming_chapters.py`）：

| 项 | 值 |
|---|---|
| 收集 | 14 |
| 执行 | 14 |
| 通过 | 14 |
| 失败/错误/跳过 | 0 |

工具判定 `RESULT: PASS（1 个测试文件均已收集、执行且全绿）`；单测 12 passed；ruff All checks passed。

### 179.4 边界

它只证明「这一次运行里这个文件跑过且全绿」，不判用例写得对不对，也不代表全量通过。R-33 仍未结案：三次干净全量受 R-66（`knowledge-base/bazi_kb.db` 被按 raw_bytes 钉死导致 4 条 phase8 失败）阻塞。

## 181. 知识库里有三张表，用户问不到它们（e556，Round 260）

**181.1 为什么测**：`/api/kb/stats` 会报 15 张表的行数，其中 `wuyun_liuqi` 22 / `yangzhai` 10 / `ziwei_patterns` 60。计数正常不等于用户能用——要确认这些数据有没有「入口」。

**181.2 做法**：只在 r130 载荷上测（`--server-only`、隔离 TEMP/`LOCALAPPDATA`/`BAZI_DB_PATH`、清 key）。取出载荷释放到用户目录的 `knowledge-base/bazi_kb.db`，与仓库源库逐表比行数；再对 `/api/kb/search` 发四个查询：五运六气 / 阳宅 / 紫微斗数 / 正官。

**181.3 现场**

| 项 | 结果 |
|---|---|
| 释放的 KB 与源库 | 表数 15 = 15，逐表行数**完全一致** |
| `五运六气` | 200，47 B，**0 条** |
| `阳宅` | 200，41 B，**0 条** |
| `紫微斗数` | 200，47 B，**0 条** |
| `正官`（对照） | 200，2,764 B，7 条 |

机制：`api_server.py:3440` 只调 `kb.fulltext_search()`；`knowledge-base/bazi_kb.py:364` 的 `fulltext_search` 只查 `gejue` + `bingyao`；`search_shensha` / `search_nayin` / `search_shishen_combo` / `search_xiangyi` 都没有调用方。

**181.4 边界**：只证「这三张表在已发布载荷里存在、且当前没有检索/读取入口」，不判断那 22/10/60 行内容对不对；也不主张必须加检索入口——收口可以是「加入口」，也可以是「明确声明仅占位、不可检索」（R-67 的 `clear_when` 两种都接受）。

## 182. 把「只在库里」的三张表接进检索与聊天（e557，Round 261）

**182.1 为什么测**：R-67 的裁定选 (a)——三张表要接入现有检索，而不是在文档里写「暂不可用」。判据同时覆盖搜索与聊天两条路：只把 `fulltext_search` 改了，聊天照样问不到，等于没修。

**182.2 做法**：改 `knowledge-base/bazi_kb.py`（`_TABLE_TOPIC_ALIASES`、`_like_rows`、`search_wuyun_liuqi` / `search_yangzhai` / `search_ziwei_patterns`、`fulltext_search` 依次补齐并为主题词预留 2 个位置）与 `api_server.py`（新增 `_kb_query_for()`，消息里点名的主题并入检索词）。全部在源码 venv 上验，未重新打包。

**182.3 现场**

| 查询 | 命中 | 来源 |
| --- | --- | --- |
| 五运六气 | 5 | 全 `wuyun_liuqi` |
| 阳宅 | 5 | 全 `yangzhai` |
| 紫微斗数 | 5 | 全 `ziwei_patterns` |
| 土运 / 紫府同宫 / 八字缺火 | 2 / 2 / 1 | 对应表 |
| 正官 | 5 | 全 `gejue`（既有排序不变） |
| 健康 疾病 寿元 身体 五运六气 | 5 | 3 条 `gejue` + 2 条 `wuyun_liuqi` |
| 完全无关的词 | 0 | — |

聊天侧：`_kb_query_for('health', '我这几年五运六气如何', …)` → `健康 疾病 寿元 身体 五运六气`；按 `api_server.py:2917` 的取值写法，三主题各得 5 条非空 `text`。测试 `tests/test_kb_topic_sources.py` 12 条；kb 相关回归 102 passed（678 s）；ruff / mypy 干净。

**182.4 边界**：①主题词未必出现在行内容里（`wuyun_liuqi.category` 只有「五运」「六气」），所以按主题名命中时返回该表前几行，这是**入口式兜底**，不是内容匹配；②预留 2 个位置是我定的策略（否则歌诀填满 5 条、这些表在聊天里永远看不到），排序仍是歌诀优先；③SSE 端到端「回复里引用到这些内容」需要模型凭据，本轮只证命中内容进入 `kb_gejue` 变量；④r130 载荷未重建，安装版仍是旧行为。


## 183. 一个被 Low 完整性标记的解包目录，能让 lint 门假红（e557）

**183.1 为什么记这条**：本批最后跑电池时 `check_ci_lint_scope.py` 突然报 **4277** 条错误，其中 4274 条落在 `.tmp_rt/temp/_MEI00007da02/`——那是早前用「TEMP 指进仓库」的方式跑载荷时，PyInstaller 自解包留下的 596 MB 运行时目录。`icacls` 显示它带 `Mandatory Label\Low Mandatory Level:(I)(OI)(CI)(NW)`，`ruff` 打开这些文件报 `E902 拒绝访问 (os error 5)`。

**183.2 处置**：只删这一个解包目录（`.tmp_rt/temp/_MEI00007da02`，`rm -rf` 成功，`.tmp_rt` 从 601 MB 降到 5.1 MB；`out.log` 与 `runtime-r128.json` 保留）。删后同一门 `ruff_rc=0 errors=0 review=0 product=0 → RESULT: PASS`，证明那 4277 条**全部来自该目录**，交付树本身 0 错误。

**183.3 同时收紧门**：`classify_path()` 增加运行产物根（`.tmp_rt/`、`build/`、`dist/`）与任何路径段以 `_MEI` 开头的判定为 `review`，避免下次同样的解包目录被当成「产品源码缺陷」；`tests/test_check_ci_lint_scope.py` 补 3 个用例（`.tmp_rt/...`、`build/...`、`dist/...`）→ 16 passed。

**183.4 边界**：这不是「CI 会绿」的证明——它只证明**当前工作树**上 `ruff check .` 为 0 错误；提交后 CI 仍要按平台独立确认。


## 184. R-66 选项 (c)：准备「再冻结」候选，并当场发现它不是换哈希

181.1 为什么测。裁定选 (c)「版本化再冻结」，要求独立目录准备/验证候选、源库与裁剪快照各记身份、正式采用待 C 类授权。我上一批 (e555) 只算了两个哈希口径，没有准备产物；而且 e553 只报过「3 张新表」，容易被读成「老内容没变，只是多了表」——那会让人以为再冻结是无害的换哈希动作。

181.2 做法。只读比对 `knowledge-base/bazi_kb.db` 与 `docs/phase8/marriage-capability/kb_snapshot.db`：表集合、逐表行数、以及以「排序后行内容」为口径的逐表内容哈希（排除自增 id 列）。然后复制源库到 `docs/phase8/marriage-capability/candidates/kb-20261127-r67/`，`DROP TABLE` 掉三张新表并 `VACUUM`，写出 `candidate-manifest.json`（源库/候选/冻结三方 sha256 与 bytes、逐表行数、`adoption_status=prepared_not_adopted`）。

181.3 现场。

| 检查项 | 结果 |
|---|---|
| 源库 / 冻结快照表数 | 15 / 12 |
| 仅源库有的表 | `wuyun_liuqi` 22 行、`yangzhai` 10 行、`ziwei_patterns` 60 行 |
| 12 张同名表行数 | 全部相同（唯一差异是 `sqlite_sequence` 内部计数） |
| `gejue` 内容 | 976 行对 976 行，但 **37 行不同**（`category` / `tags` / `keywords`） |
| 候选产物 | 12 表、737,280 B、sha256 `7b45ab86d7ef3587…`；冻结快照 757,760 B、`071504d297610b0c…`；源库 `3bed354c0bf9b67c…` |
| 候选是否被采用 | 否。`pytest tests/test_phase8_marriage_capability.py -q` 仍 `4 failed / 80 passed` |

181.4 边界。①行数相同不等于内容相同——这正是本批的发现，如果只看 `count(*)` 会得出「老内容没动」的错误结论；②候选只做了结构验证（表集合、行数、integrity），没有验证「检索结果在候选上的表现」，因为正式采用要 C 类授权；③内容哈希口径排除自增 id，若换口径（含 id）结论可能不同，本条只声明本口径下的差异；④未改源库、未改冻结快照、未改清单、未改受保护数据声明。

## 185. 37 行歌诀差异的内容清册：漂移主体是分类更名

185.1 为什么做。e558 只有一句「`gejue` 有 37 行内容不同」，这不足以让人判断要不要授权 C 类。要知道的是**差在哪**：是换了断语内容，还是只把分类名改了。前者会改变产品输出，后者主要是口径统一。

185.2 做法。只读打开源库与冻结快照，按 `id` 逐行比对 `gejue` 的 `category`/`tags`/`keywords`/`text`，输出 UTF-8 清册 `evidence/e559-raw/gejue-37-row-diff.txt`（11,932 B，含分类迁移统计与逐行「冻结→源库」对照，正文只取前 60 字用于辨认）。

185.3 现场。

| 分类迁移（冻结 → 源库） | 行数 |
|---|---|
| 大运流年诀 → 流年 | 11 |
| 婚姻断诀 → 婚姻 | 10 |
| 寿元疾厄诀 → 疾病 | 8 |
| 分类不变、仅 `tags`/`keywords` 改写 | 5 |
| 同分类微调 | 3 |

共 37/976 行；`text` 正文未被改写（差异字段只出现在分类/标签/关键词）。

185.4 边界。①只比了这四个字段，其它列未动不代表不存在；②「分类更名」是否等于口径改进，属内容判断，执行方不代言；③清册是只读产物，未采用、未改源库与冻结快照；④本清册不能替代 C 类授权，它只是让授权有据可依。

## 186. 采用候选会改变什么：自由文本没变，分类过滤断了

186.1 为什么做。e559 说清了「差在哪」，但没说「采用后谁的输出会变」。R-66 的三个选项本质是口径变更，必须给出可观测后果，否则授权仍等于盲签。

186.2 做法。用 `knowledge-base/bazi_kb.py` 的 `BaziKnowledgeBase(db_path=…)` 分别打开冻结快照、源库、候选三份库：①8 个自由文本查询走 `search_gejue(query)`；②7 个分类名走 `search_gejue('', category=…)`。全部只读，结果落 `evidence/e560-raw/search-by-variant.json`、`search-by-category.json`、`retrieval-impact.txt`。

186.3 现场。

| 视角 | 冻结快照 | 源库 | 候选 |
|---|---|---|---|
| 8 个自由文本查询（婚姻/疾病/流年/大运流年/寿元/正官/缺火/子平） | 结果一致 | 一致 | 一致 |
| 分类 `流年` / `婚姻` / `疾病` | 10 / 10 / 10 | 10 / 10 / 10 | 10 / 10 / 10 |
| 分类 `大运流年诀` / `婚姻断诀` / `寿元疾厄诀` | 10 / 10 / 8 | **0 / 0 / 0** | **0 / 0 / 0** |

186.4 说明什么。改名不影响自由文本检索，但**按旧分类名过滤的调用方会突然拿不到结果**。这是采用候选的真实代价，必须写进 C 类授权，而不是事后当 bug 处理。

186.5 边界。①只测了 `search_gejue` 一个入口，未测三张新表的专用检索；②分类名清单不是全量（只取了三组被改名的 + 一个新表分类）；③结果依赖当前 `search_gejue` 实现，若日后改成对 `category` 做模糊匹配，结论会变。

## 187. 我把冻结快照写坏了：一次读写的 BaziKnowledgeBase 打开，改掉了被跟踪的 kb_snapshot.db

187.1 发生了什么。做 e560 的三库检索比对时，我为了省事直接把三份库的**真实路径**传给 `BaziKnowledgeBase(db_path=…)`。它内部是读写连接，于是 `docs/phase8/marriage-capability/kb_snapshot.db` 被写了一次：文件大小仍是 757,760 B，但 sha256 从登记值 `071504d297610b0c…` 变成 `d2ac903783f33e87…`。这个文件是 e104/e358 等多个条目的 artifact，也是 phase8 冻结产物——本该只读。

187.2 怎么发现的。继续跑台账收尾时 `revise_artifact_hashes` 报 `e358: artifact 哈希不符 docs/phase8/marriage-capability/kb_snapshot.db`。不是新条目出错，是我把历史证据改坏了。

187.3 怎么修的。①`.git/index.lock` 存在（0 字节，mtime 2026-10-22，无 git 进程）→ 删除这个陈旧锁；②`git restore --source=HEAD -- docs/phase8/marriage-capability/kb_snapshot.db` 还原；③核对 sha256 回到 `071504d297610b0c…`；④三库比对全部改为**先复制到 `.tmp/e560-clean/` 再打开副本**，跑前跑后核对三份原库哈希不变（本次 `sources unchanged: True`），重取全部数字。

187.4 规则（写进 AGENTS.md 学习项）。任何「只读分析」都不许把被跟踪/受保护的文件路径直接交给会写连接的库函数（sqlite 读写连接、`VACUUM`、FTS 优化都会改文件）。做法固定两条：①拷到 `.tmp/` 再打开；②跑前跑后各记一次原文件 sha256，不一致就立刻停手。

187.5 边界。①还原只针对这一个文件，其它产物未受影响（`git status` 该目录只剩未跟踪的 `candidates/`）；②删除 `.git/index.lock` 属于修复陈旧锁，未触碰任何提交或历史；③本事故不改变 e560 的检索结论——修正口径后重取的数字与第一版一致。

## 188. 只读查询凭什么能改文件：把 e560 的事故扩成一次静态审计

188.1 为什么做。e560 我写坏了 `kb_snapshot.db`，当时只当是一次操作失误。但机制上看，问题不在「我传错路径」，而在 `BaziKnowledgeBase._connect()` 一律用 `sqlite3.connect(self.db_path)`——读写连接。只要调用方拿着被跟踪文件的路径，它就有写权限。这是设计层面的口子，不是个人手滑。

188.2 做法。静态扫描 `scripts/`、`tests/`、`knowledge-base/`、根目录模块里的 49 处 `sqlite3.connect(...)`，按参数分类「`mode=ro` / 读写 / 未能判定」；再单独列出以默认库 `BaziKnowledgeBase()` 实例化的位置。全程只读文本，不打开任何被跟踪库。

188.3 现场。

| 项 | 数量/位置 |
|---|---|
| `sqlite3.connect` 调用总数 | 49（41 处默认读写、7 处 `mode=ro`、1 处 uri 判定） |
| 以默认库实例化 `BaziKnowledgeBase()` | 7 处：`api_server.py:543`、`mcp_server.py:144`、`knowledge-base/search.py:206`、`scripts/p081_exec_runner.py:78`、`tests/test_bazi_kb_paths.py:44/63`、`tests/test_kb_query_semantics.py:33` |
| 正确用只读的地方 | `tests/test_phase8_marriage_capability.py:489/506/507/518`（`?mode=ro&uri=True`） |
| 默认库路径 | `knowledge-base/bazi_kb.py:57-59` → `knowledge-base/bazi_kb.db`（被 git 跟踪） |

188.4 风险。源码树内跑 API/MCP/脚本时，产品路径以读写方式打开被跟踪的知识库；某次查询触发 SQLite 写（页整理、FTS 优化）就会改写产物，且**字节数可能不变**——与 e560 现象一致。冻结载荷不受影响（它开的是用户目录下的释放副本）。

188.5 结论与边界。登记 **R-68**（medium，P08），建议 E 类最小修改：仅查询且文件已存在时走 `file:...?mode=ro&uri=True`，`build()` 保留写连接。未改任何源码；本审计不覆盖第三方库内部用法与 `data_store`（那是用户数据，不在「被跟踪产物」范围内）。

## 189. 第 198 批（e562）：交付清单里那些「现状」类表述

189.1 为什么测

`delivery-package-checklist.md` 是交付时照着打包的清单。它的 11 行里，第 11 行写着「`adjudication-index.md` 记录截至 e435 的全部裁定」——而索引实际已到 Round 265 / e561。数字本身不算错得离谱，但它决定了评审对「裁定覆盖面」的判断：看到 e435，会以为后面 60 多轮没进索引。

189.2 做法

只读扫描 acceptance 目录 7 份文档中带「截至 / 最近 / 现」的进度性表述，逐条判定属于「现状声明」还是「历史记录」。判定原则：写当前台账状态的，必须与现状一致；写在 runbook 旧节、decisions 旧条目里的，是历史，不得改写（改写历史等于伪造）。

189.3 现场

改动前扫描命中 16 处：其中 15 处是历史记录（e403 裁定里的「截至 e402 的 397 条快照」、runbook 里「停在 entries 442 / e447」的旧现场、decisions 里复述 e296/e424 的段落等），1 处是现状声明——即清单第 11 行。

改动后重扫同一组文档命中 25 处——多出的 9 处全部来自本批新写的 runbook/decisions/status 段落本身，不是新发现的漂移。证据文件 `evidence/e562-raw/stale-scope-audit.txt` 分 A/B 两段记录：A 段是改动前输出的转写，B 段是改动后重扫的结果。

改法两处：把该行改为「记录截至 Round 265/e561 的全部裁定（段数以该文件为准，不在此手写）」；在清单用途行后加一句口径说明「现状类表述随台账更新；历史批次记录不改写」。

189.4 我自己差点又犯一次

第一版我写成「共 120 段」，`grep -c '^### '` 实测 144。这正是 e523 那条教训（手写的数字会漂），当场改成不写段数、以文件为准。

189.5 边界

本批只改这一处现状声明与一句口径说明；未改任何历史记录、未改行 11 的「缺失」判定（独立审核与用户最终验收确实还没有，属外部依赖）。
## 190. R-68 选项 (a) 可行性实验（2026-11-27，e563）

190.1 为什么测
e560 把 `docs/phase8/marriage-capability/kb_snapshot.db` 写坏之后，我登记 R-68 说的是「`_connect()` 一律开读写连接」。但「改成只读会拦住」这句话在此之前只是推断。先在小副本上验证，再谈改源码。

190.2 做法
复制 `knowledge-base/bazi_kb.db` 到 `.tmp/e563/kb_copy.db`（原件不参与），同一副本上分别用读写连接与 `file:...?mode=ro&uri=True` 各做一次写入尝试，连接前后比对 sha256。

190.3 现场

| 检查 | 结果 |
|---|---|
| 读写连接 INSERT | 成功，哈希改变（危险基线成立） |
| 只读连接读 `gejue` | 976 行 |
| 只读连接建表 | `sqlite3.OperationalError: attempt to write a readonly database` |
| 只读连接前后哈希 | 不变 |

190.4 拟改方案
写在 `proposals/r68-readonly-connect.md`（未应用）：`_connect()` 增加只读分支，`build()` 保留写连接；应用后需补「只读查询不改被跟踪库哈希」的断言，并复跑 7 个以默认库实例化的调用点。

190.5 边界
本实验只证明连接形态有效，不证明 7 个调用点在改成只读后仍全部正常；也不等于授权已到——应用仍需 E 类授权。


## 191. R-33 的三次连续全量：把「跑过」变成逐例可核

191.1 为什么测。R-33 的结案条件不是「修好了」，而是「连续 3 次全量里那个文件 0 失败并留证」。此前只有单文件 JUnit（e554），证明不了它在全量并发压力下也不失败——而这条残留的原始症状恰恰是 `os.replace` 在全量运行时的偶发 `WinError 5`。

191.2 做法。`TEMP`/`TMP` 指向仓库内**新建**目录（`G:\project\agent\.tmp\e564-temp{,2,3}`，不复用旧目录，避开 pytest 重建 `pytest-of-*` 的 `WinError 5`），三次 `pytest tests -q --junitxml=...`，每次跑完用 `scripts/verify_suite_coverage.py --junit <xml> --require tests/test_fetch_sanming_chapters.py` 出单文件收据。

191.3 现场。

| 次 | 耗时 | 结果 | sanming 文件 |
|---|---|---|---|
| 1 | 17:04 | 4 failed / 4498 passed / 6 skipped / 1 xfailed | 14 收集 / 14 执行 / 14 通过 |
| 2 | 17:40 | 同上 | 同上 |
| 3 | 17:14 | 同上 | 同上 |

三次 `testcase` id 集合两两完全相同（4509 条），失败集合三次完全相同，且全部集中在 `tests/test_phase8_marriage_capability.py`（R-66 的 `knowledge-base/bazi_kb.db` raw_bytes 不符），与本残留的对象文件无关。

191.4 结论与边界。R-33 的收据已齐；但**不据此自行结案**——其 `next_action` 明写「三份收据齐备后再请裁定」。也不据此宣称「全量全绿」：仍有 R-66 的 4 条失败。`latest_fullsuite_*` 字段仍钉在 e323（pinned baseline 未移动），本批三次运行只作为 R-33 的收据，不改发布口径。

191.5 口径。三次运行都在**未提交的工作树**上（HEAD `3226bc8b`，源码含本会话修改）。若后续以新提交/新构建复跑，需要重新出这三份收据。

## 192. R-68 选项 (a) 实施：查询走只读连接（2026-11-27，e565）

192.1 为什么做。R-68 的实质不是「偶尔写坏」，而是**查询路径持有写权限**：`_connect()` 用普通连接 + `PRAGMA journal_mode=WAL` 打开被跟踪的 `knowledge-base/bazi_kb.db`，任何一次 `search_*` 都可能改动文件（e560 的 `kb_snapshot.db` 就是这样被写坏的，字节数不变、sha256 变了）。2026-11-27 裁定批准选项 (a)，并改掉拟案里 `if os.path.exists(...)` 的写法——缺库时退回普通连接会静默建空库，正是 e533/e535 踩过的坑。

192.2 做法。`knowledge-base/bazi_kb.py`：新增 `KnowledgeBaseUnavailableError`（类属性 `knowledge_base_unavailable=True`）与 `_read_only_uri()`（`Path(os.path.abspath(p)).as_uri() + "?mode=ro"`）；`_connect()` 缺库即抛异常，否则只读 URI + `PRAGMA query_only=1`；`build()` 走 `_write_connect()` 专用写连接、`try/finally` 释放，并在构建前关闭只读连接。`api_server.py`：`/api/kb/search`、`/api/kb/stats` 仅对该异常返回 503 `{'error': 'knowledge_base_unavailable'}`，其余异常照旧上抛。

192.3 现场。

| 检查 | 结果 |
|---|---|
| 只读 URI | `file:///G:/project/agent/.tmp/e565/kb.db?mode=ro` |
| 查询 | `正官` 5 行（与修前一致） |
| 写入尝试 | `OperationalError: attempt to write a readonly database` |
| 缺库 | `KnowledgeBaseUnavailableError`，标记 `True`，未创建目录/文件 |
| `build()` | 757,760 B，写连接已释放，构建后查询 5 行且仍只读 |
| 受保护原件 | 前后 sha256 均 `3bed354c0bf9b67c9ddf7a1d8b0a1d8037a6cb2a97f10f3a4f8b3feb24d968d6` |
| 定向回归 | `tests/` 八个相关文件 **134 passed**；ruff 干净；`mypy` 白名单 8 文件 Success |
| 离线入口 | `knowledge-base/search.py "正官"` 正常返回 5 条 |

192.4 边界。`api_server.py` 不在 `mypy.ini` 白名单（HEAD 12 条、当前 14 条，两条差异均在 e565 未触碰的代码区）；MCP 工具未改，缺库时以异常上抛给客户端（与「零命中」仍可区分）；**安装版 r130 载荷仍是旧行为**，需新构建后复验。

192.5 口径。本轮所有验证都在副本上完成（`.tmp/e565/kb.db`），受保护原件只在只读连接下被读。

## 193. 改动面判定为全量套件，不是偷懒（2026-11-27，e566）

### 193.1 为什么测这个
本会话改过 `tests/` 下多个文件。如果 `scripts/affected_tests.py` 能给出一个更小的回归集，就不用跑全量；
如果它按规则要求全量，那么「跑了几百个测试」就不是可选项，而是项目自己的规则，需要在台账里说清楚。

### 193.2 做法
在干净 `TEMP`（`G:\project\agent\.tmp\e566-temp`，新建目录）下运行 `scripts/affected_tests.py`（不带 `--run`），
只看它如何判定改动面；同时读 `scripts/affected_tests.py:130` 的判定分支确认这不是脚本的异常。

### 193.3 现场
- 脚本输出：`FULL_SUITE`（完整输出见 `evidence/e566-raw/affected-tests.txt`）。
- 判定分支：`scripts/affected_tests.py:130` —— `posix in FULL_SUITE_TRIGGERS or posix.startswith("tests/")` → `["FULL_SUITE"]`。
- 本会话改动面含 `tests/` 下多个文件，故命中该分支。

### 193.4 说明什么、不说明什么
说明：本会话不存在「更小的、同样有权威性的回归集」；回归证据只能是全量套件。
说明：全量套件的既有证据是 e564 的三次连续运行（4 failed / 4498 passed，失败集合三次相同，全为 R-66 的 phase8 四条）。
不说明：不说明全量套件已全绿（仍有 R-66 的四条失败），也不说明 R-33 可以结案（R-33 的结案口径仍在待裁 §2P）。

## 194. 裁定请求文档的章节顺序（2026-11-27，e567）

### 194.1 为什么查这个
`adjudication-request-20261119-r156.md` 是裁定方的唯一输入。它每次追加新待裁项都往文件末尾写，长期下来
「第 2 节的待裁项」被追加到了 `## 3.`–`## 5.` 之后；自上而下读，2L–2O 看起来像是第 3/4/5 节的内容。

### 194.2 做法
按标题切块重排，不改任何小节正文：`### 2L`–`### 2O` 移到 `### 2P` 之前、`## 3.` 之前；`### 2P` 保持在 2O 之后；
`## 2B.` 由二级降为三级（与其余 2x 一致）；`**2N.**`/`**2O.**` 两处粗体段落改成三级标题。

### 194.3 现场
整理前后标题序列见 `evidence/e567-raw/section-order-before-after.txt`；整篇字节差 +5 B（只有标题标记与空行变化）。
`scripts/check_adjudication_request_facts.py` 重跑 PASS（表格 37 行、entries 561、残留 94 / open 31、水位线 561/e566）。

### 194.4 说明什么、不说明什么
说明：这份输入的章节顺序与编号现在一致，待裁项不会再被读成外部资源条目。
不说明：不改变任何一条待裁项的结论、也不改变四份待裁事项本身；不说明门禁能发现顺序问题（它只核数字与覆盖面，
顺序是我读文件时发现的）。

## 195. 重构建前置条件实核（2026-11-27，e568）

### 195.1 为什么查
P11 的重建步骤写在 `p11-rebuild-runbook.md`，但「这些前置文件还在不在」没人核过。等到真要重建时才缺东西，代价最大。

### 195.2 做法
只读脚本 `evidence/e568-raw/prereq-check.py`：按仓库根解析 7 个具名文件/脚本，再从 `release-manifest.json` 取 `installer.iscc`
核其存在，最后核 `PyInstaller` 模块可用性。不执行构建。

### 195.3 现场
`evidence/e568-raw/rebuild-prereqs.txt`：`app.spec`、`installer/xuanjizi.iss`、`installer/install_driver.py`、
`installer/frozen_battery.py`、`scripts/verify_release_manifest.py`、`release-manifest.json`、`evidence-index.json`、
`C:\Users\Administrator\scoop\shims\iscc.EXE` 全部在位；`python -m PyInstaller` 可用，`PATH` 上没有 `pyinstaller` 命令（不影响该步骤）。

### 195.4 边界
不执行构建、不验证产物一致性、不验证 Inno 编译；「在位」不等于「能重建出同一份产物」。第一版正则解析产生 8 个假 MISS、
第二版仍把 `installer/install_driver.py` 判成缺失，两次都是解析规则错，见 `evidence/e568-raw/notes.md`。

## 196. 再冻结候选的确定性验证（2026-11-27，e569）

### 196.1 为什么做
R-66 选了 (c) 版本化再冻结，但「再冻结会改变什么」没人量过。若差异只是哈希，采用代价很小；
若差异含 19 项起运天数，采用就等于把一组数字固化，必须先让裁定方看到数字。

### 196.2 做法
只读重生成（`.tmp/e569_determinism.py`）：`p8_probe.run_probe` 与 `p8_kb_snapshot.run_equivalence` 各跑两次写入 `.tmp`，
比较两次是否逐字节一致，再与冻结产物做字段级比对；不写冻结产物、不跑 `p8_freeze.py`、不动 `knowledge-base/`。

### 196.3 现场
`evidence/e569-raw/`：`determinism.txt`（两行 `两次重生成一致=True`）、`probe-item-diff.json`（19/58 项，含每项 days_to_junction /
starting_age / 方向 / pillars 是否变）、`query-equivalence-diff.json`（6 条失败查询明细）、`refreeze-impact.md`、`notes.md`。

### 196.4 说明什么、不说明什么
说明：重生成本身确定（两次逐字节一致），差异是可复现的具体字段，不是随机噪声；差异规模已量化。
不说明：不判断 19 项起运天数谁对谁错（无第三方权威基线），不说明别的机器上重生成也一致。

## 197. 起运差异到底是「行为变了」还是「路径变了」（2026-11-27，e570）

### 197.1 为什么查
e569 报出冻结探针 19 项起运天数与冻结不同。若不拆清来源，最容易被误读成「App 的起运变了」。

### 197.2 做法
三段只读测量：①把 `git show HEAD:bazi_calculator.py` 载入为独立模块，用冻结探针同样的入参调 `calculate_dayun`；
②同一入参调当前工作树版本；③用交付入口 `compute_chart` 算同一命盘，并与 r126/r130 载荷的 `POST /api/chart` 结果对照。

### 197.3 现场
`evidence/e570-raw/path-split.json`、`payload-dayun.json`：HEAD 版给出 10.33/3.4、12.28/4.1、28.61/9.5（与冻结逐值相同）；
工作树版 8.23/2.7、11.12/3.7、29.72/9.9；交付路径与两个载荷都是 `starting_age = 2.5`。

### 197.4 说明什么、不说明什么
说明：19 项差异来自探针调用路径被未提交改动重构（工作树 `bazi_calculator.py` +412/−98），交付侧数字未变、载荷与源码一致。
不说明：不说明那批未提交改动是否正确、是否该进交付——登记 R-70 等裁定；也不说明探针该跟旧语义还是新语义。

## 198. 交付载荷里的引擎是不是 HEAD（2026-11-27，e571）

### 198.1 为什么查
R-70 已证工作树相对 HEAD 有 +412/−98 未提交改动。若载荷用的就是这批改动，「从干净 checkout 重建」就会得到不同数字——
这直接影响重建、审查与 R-49/M2 的回执含义。

### 198.2 做法
同一命盘三处对照，取三个可区分标记（`calc_version`、`dayun_summary.starting_age`、首运 `start_age`）：
HEAD 版模块、当前工作树模块、r126 与 r130 载荷的 `POST /api/chart`。只读。

### 198.3 现场
`evidence/e571-raw/head-vs-tree-vs-payload.json`：HEAD = 无 `calc_version` / 3.4 / 3；工作树 = `chart-core-2026.10` / 2.5 / 2；
r126 与 r130 载荷都 = `chart-core-2026.10` / 2.5 / 2。

### 198.4 说明什么、不说明什么
说明：两个载荷（含现行发布血统 r126）都包含工作树那批未提交改动；`calc_version` 是工作树独有字段，HEAD 没有。
不说明：不说明那批改动对错；不说明除 `bazi_calculator.py` 外还有哪些文件同样未提交进 HEAD（`git status` 的 69 个 M 里含本会话改动，
需 A 项授权后才能逐文件归因）。

## 199. 未提交的引擎改动修的是什么（2026-11-27，e572）

### 199.1 为什么查
R-70 说「交付含未提交引擎改动」、R-69 说「19 项探针输出不同」。但两者都缺一个判断：这批改动是修正，还是风险？

### 199.2 做法
存 `git diff HEAD -- bazi_calculator.py` 原样补丁（21 hunk，7 个落在节时刻/起运路径），再用三个命盘比
「HEAD 近似公式」与「工作树表优先」的节时刻与天数。只读。

### 199.3 现场
`evidence/e572-raw/junction-formula-vs-table.json`：1974 立夏 9.634→7.537 天（表 `05-06 05:33`）、1983 寒露 27.602→28.858 天（表 `10-09 04:51`）、
1995-12-30 在 HEAD 下**无候选 → 硬编码 15 天**，表给 6.417 天（`1996-01-06 09:31`）。表内钟点均在。

### 199.4 说明什么、不说明什么
说明：这批改动修的是「近似公式偏 1.3–2.1 天」与「大雪—小寒边界掉 15 天兜底」两个真缺陷（注释里对应 C3/C16/D09）。
不说明：其余 hunk 也正确；也不改变「这批改动未提交、未评审」这一事实。

## 200. 起运语义改动的影响面（2026-11-27，e573）

### 200.1 为什么查
e572 证了「改的是真缺陷」，但没回答「影响多大」。A 项要的是影响面。

### 200.2 做法
`git show HEAD:bazi_calculator.py` 单独载入为 `bc_head`，与工作树 `bc_tree` 对 `tests/case_db.json` 4128 例逐例比
`calculate_dayun(...).starting_age`，两侧四柱同源。只读，1.7 s。

### 200.3 现场
3781/4128 = **91.6%** 变化；中位 0.4 年、p90 0.7、p99 3.2、最大 10.2；≤0.3 年 1659、>0.3–1 年 1877、(1,2] 66、**>2 年 179**；
增 1917 / 减 1864。见 `evidence/e573-raw/delta-distribution.json`、`corpus-scan.json`。

### 200.4 说明什么、不说明什么
说明：这不是微调；以 HEAD 语义生成的期望值（`case_db.dayun_start_age`、冻结探针产物）在新语义下系统性失配。
不说明：只比了 `starting_age`，未比大运干支序列与流年；也未判断新语义是否逐例更准（那需要外部权威节气表）。

## 201. 架构文档的 `file:line` 索引可信吗（2026-11-27，e574）

### 201.1 为什么查
代码动过 +412/−98 后，`docs/SYSTEM_ARCHITECTURE.md` 的 26 处「符号 + 行号」可能已经指错地方。审查者依赖它定位实现。

### 201.2 做法
正则抽 26 处引用，在仓库根与 `knowledge-base/` 的真实模块里按 `def 符号(` 定位；行号差 >3 判 stale，找不到判 missing。只读。

### 201.3 现场
ok 6 / **stale 19** / **missing 1**；stale 中位偏移 55 行、最大 1653 行（`compute_chart` 2090→2354）；
missing 是 `run_model_benchmark()`，全仓已无此函数。数据 `evidence/e574-raw/line-refs.json`。

### 201.4 说明什么、不说明什么
说明：该文档的实现索引 73% 不可信，照它读代码会落错位置。不说明：散文描述本身是否仍准确（未逐句核）。
处置未做——删行号与脚本生成是两条路，等裁定。

## 202. A 项的提交面有多大（2026-11-27，e575）

### 202.1 为什么查
e573 说「提交这批引擎改动」，但要提交的是整个工作树。授权前必须知道范围。

### 202.2 做法
`git status --porcelain` 分类，按 mtime 分「本会话内 / 本会话前」，逐文件 `git diff --numstat`；节气表两版键级比对。只读。

### 202.3 现场
M 共 69（会话内 25 / 会话前 44）；`??` 1559。早前 44 个含 `lunar_calendar.py`（+59/−232）、`claude_api.py`、`hybrid_retrieval.py`、
`case_index.py`、`benchmark/` 全套、`static/js/*`、`templates/index.html`，以及 `knowledge-base/solar_terms.json`（4835 键改写）与
`tests/test_charts.json`（+115/−25）。节气表带核验钟点的条目由 HEAD 的 8 条升至 4835 键中的绝大多数。

### 202.4 说明什么、不说明什么
说明：引擎的「表优先」逻辑只有配上改写后的节气表才有意义——代码修正与数据修正是一件事的两半。
不说明：44 个早前改动各自的意图（只能从 diff 推断）；未暂存、未提交任何内容。

## 203. 重建前置的静态自洽性（2026-11-27，e576）

### 203.1 为什么查
重建是 R-49/M2 与 A 项之后的必经步骤。spec 若引用不存在的目录或模块，失败会发生在最贵的时刻。e568 只核了文件存在，这批核引用是否自洽。

### 203.2 做法
AST 解析 `app.spec` 的 `datas` / `hiddenimports` / `excludes`；`datas` 查磁盘，`hiddenimports` 用 `find_spec`，不可导入的再查 `knowledge-base/`（spec 的 `pathex` 含该目录）。只读，未构建。

### 203.3 现场
`datas` 6 条缺失 0；`hiddenimports` 29 条中 22 条可导入、7 条仅在 `knowledge-base/`（文件齐全）；入口 `desktop_app.py` 在；`excludes` 18 项。
数据 `evidence/e576-raw/rebuild-prereqs.json`。

### 203.4 说明什么、不说明什么
说明：静态层面没有悬空引用。不说明：能构建成功（未跑 PyInstaller、未跑 iscc）、不说明打包后不缺依赖。

## 204. 载荷上的工具端点：五个能用，一个恒空（e577，Round 281）

### 204.1 为什么测
`app.spec` 的 `hiddenimports` 里有 7 个模块只存在于 `knowledge-base/`，靠 `pathex` 解析（e576）。静态能解析
不等于冻结包里能用——那正是「静默少模块」最典型的坏法：不报错，只是功能变空。

### 204.2 做法
起 `dist/r130/XuanJiZi/XuanJiZi.exe --server-only`（端口/库/TEMP/LOCALAPPDATA 全隔离、provider key 清空），
从 `/openapi.json` 取 72 条路径筛出 6 个工具端点，逐个人造合法入参。

### 204.3 现场
| 端点 | 状态 | 字节 |
| --- | --- | --- |
| zeri | 200 | 1091 |
| liunian | 200 | 7579 |
| name/gen | 200 | 9901 |
| name/eval | 200 | 1955 |
| hehun | 200 | 686 |
| case/search | 200 | **2（`[]`）** |

源码侧同一张盘：`retrieve(auto)`=3、`simple_match`=3，屏蔽 `chromadb` 后仍 3。于是「源码 3 条 / 载荷 0 条约」
落在打包产物侧，而不是数据或依赖缺失。

### 204.4 边界
只测 r130、只测这 6 个端点、只测「有没有结果」不测内容对不对；根因未定，先二分再谈修法。

## 205. R-72 根因定位：冻结版会 chdir，回退路径却按 CWD 找基准盘（e578，Round 282）

205.1 为什么测：e577 只证「载荷恒空、源码能出结果」，两侧输入还不是同一张盘，根因未定。
这一批把闭环补上：先让两侧输入一致，再逐层换变量。

205.2 做法：同一出生（1990-05-17 09:00 男 北京），在四种组合下各调一次
`/api/tools/case/search`——r130 载荷 × CWD=仓库根 / × CWD=临时目录；源码 `api_server.py`（venv）
× 仓库根 / × 临时目录。找到差异后再做一次定向实验：把 `tests/benchmark_charts/`（52 个基准盘）
复制进载荷实际的工作目录，重跑同一调用。

205.3 现场：

| 运行 | CWD | 结果 |
|---|---|---|
| r130 载荷 | 仓库根 | 200 + `[]` |
| r130 载荷 | 临时目录 | 200 + `[]` |
| 源码 API | 仓库根 | 200 + 4071 B（3 条） |
| 源码 API | 临时目录 | 200 + `[]` |
| r130 载荷（基准盘复制进 `%LOCALAPPDATA%\XuanJiZi\resources\<id>\tests\benchmark_charts`） | 默认 | **200 + 2420 B（3 条）** |

205.4 机制（三句话）：`desktop_app.py:49` 在冻结分支执行 `os.chdir(BASE_PATH)`，BASE_PATH 是用户目录下
释放后的资源目录；`case_retrieval.simple_match()` 用相对路径
`tests/benchmark_charts/{id}_{name}.json`，文件不在就 `continue`；载荷既没有 chromadb 也没有
`tests/`，于是 39 个基准盘一个都扫不到，返回空数组——而空数组在接口上和「没有相似案例」无法区分。

205.5 边界：只证明「把基准盘放进实际工作目录即恢复」，未改源码、未重建；修法（按模块位置解析、
随包带基准盘、或随包带 chroma 索引）属 E 类，等裁定。venv 侧另有 52 个基准盘与 `.chromadb_case_index`
索引，故源码在仓库根走的是 chroma 而非回退路径。

## 206. 同一文件里两种路径写法：一处分位置解析，一处按 CWD（e579，Round 283）

206.1 为什么查：R-72 已定位到 `simple_match()` 的相对路径。但「一处写错」和「一类写法都写错」是两种结论，
前者改一行，后者要改设计——必须先量出这一类的边界。

206.2 做法：只读扫描 8 个会随包交付的模块（`desktop_app.py`、`api_server.py`、`config.py`、
`report_builder.py`、`report_to_pdf.py`、`mcp_server.py`、`data_store.py`、`user_data.py` 与
`knowledge-base/*.py`），抽出所有形如 `'<目录>/…'` 的相对路径字面量，按顶层目录归类；
再单列 `os.getcwd()` / `os.chdir()` / `__file__` / `sys._MEIPASS` 的用法。

206.3 现场：

| 检查 | 结果 |
|---|---|
| 相对路径字面量 | 12 处：`knowledge-base/` 11、`tests/` **1** |
| 指向非释放目录的字面量 | 仅 `knowledge-base/case_retrieval.py:424` 的默认参数 `benchmark_dir='tests/benchmark_charts'`（且该参数在函数体内并未使用） |
| `__file__` 解析 | 23 处，覆盖 `config.py:19`、`api_server.py:51`、`bazi_kb.py:31`、`search_gejue.py:26`、`star_brightness.py:30` 等 |
| 真正的 CWD 依赖 | `case_retrieval.py:558`：`chart_path = f'tests/benchmark_charts/{bm["id"]}_{bm["name"]}.json'` |

对照同一文件的另一条路径：`CaseRetriever.build_index()` 里写的是
`os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests', 'benchmark_charts', f'{id}_{name}.json')`
——**同一个文件，一处按模块位置、一处按 CWD**。

206.4 说明什么：R-72 不是「一类系统性错误」，而是同一文件里两套写法并存时，回退路径用了错的那一套。
修法因此可以是一行：把 558 行改成与 `build_index()` 相同的模块相对基准。代价与收益都小，
但必须由裁定决定（E 类），因为改的是产品源码。

206.5 边界：这是静态扫描，只覆盖字面量；动态拼接的路径（如 `os.path.join(base, name)` 里 base 来自参数）
不在统计内。`knowledge-base/` 11 处之所以没有问题，是因为冻结版把该目录释放到 BASE_PATH 并 chdir 进去。

## 207. R-72 的修法代价（e580，Round 284）

207.1 为什么量：§2S 让裁定方在 (b) 随包带基准盘 与 (c) 随包带 chroma 索引之间选。没有字节数，
「小改动」和「大改动」只是形容词。

207.2 做法：只读统计两个候选数据目录的文件数与字节数，并核对 `app.spec` 现有 `datas`/`excludes`。

207.3 现场：

| 候选 | 文件 | 原始字节 | 新增依赖 |
|---|---|---|---|
| `tests/benchmark_charts/`（选项 b） | 52 | 585,000（0.56 MB，最大 `REAL0047_Nikola_Tesla.json` 14,629） | 无 |
| `.chromadb_case_index/`（选项 c） | 1 | 188,416（0.18 MB，`chroma.sqlite3`） | chromadb + sentence-transformers + onnxruntime（均在 `excludes`） |

207.4 说明什么：索引文件本身比基准盘还小，但选项 c 会把三个重依赖拉回包里，与现有 `excludes` 直接冲突；
选项 b 只加 585,000 B 原始数据、零新依赖、`datas` 加一行。**最小可用方案是 (b)**。

207.5 边界：这是原始字节，不等于安装包体积增量（压缩后更小，未测）；也不含「随包后功能是否真的可用」——
那要等新构建实测。

## 208. 一页版待裁定索引（e581，Round 285）

208.1 为什么做：裁定请求已 300 余行、19 个二级小节，其中「已完成并留证」与「等你一句话」混在一起。
裁定方每次都要重新定位，容易漏项或重复问同一件事。

208.2 做法：新建 `pending-decisions-20261127.md`，把待办拆成四类——卡交付的 4 项（A 项、R-72、R-33 口径、R-66 采用）、
需要定性的 4 项（R-70/R-69/R-71/R-60）、环境与资源 6 项（ACL 清理、实机、凭据、M3、签名、新构建）、
已完成 8 项（R-56/59/61/62/63/64/65/68）。每项只写：权威小节、不做的后果、选项与代价、我的建议。

208.3 现场：3633 B；四类共 22 行；所有数字均指向 `adjudication-request-20261119-r156.md` §1，不在本页重复计数。

208.4 说明什么：这不是新增要求，而是把已有要求归位。权威内容一字未改，本页只做导航与建议。

208.5 边界：索引会过期——每次新增待裁项都必须同步本页，否则它会变成第二份真假难辨的清单。

## 209. R-72 的拟改方案与影响面（e582，Round 286）

209.1 为什么写：R-72 待裁的选项里，(b) 是「打包 585,000 B + 改一行路径」。裁定方要判断的是「改这一行会不会牵连别处」，
所以先把改动、打包、影响面、验证顺序写成可审的文件（`proposals/r72-benchmark-path.md`），不应用。

209.2 改动面：`knowledge-base/case_retrieval.py` 两处（新增模块级 `BENCHMARK_DIR`、`simple_match` 用它），
`app.spec` 一处（`datas` 加 `('tests/benchmark_charts', 'tests/benchmark_charts')`）。`build_index()` 已有等价写法
（`case_retrieval.py:668-671`），本方案只是把它提成常量共用，不是新发明。

209.3 影响面（只读核查）：

| 入口 | 是否受影响 | 依据 |
|---|---|---|
| REST `/api/tools/case/search` | 是 | `api_server.py:1561-1566` → `CaseRetriever.retrieve` → 回退 `simple_match` |
| MCP | 否 | `mcp_server.py` 无 case 检索工具，grep `case|案例|相似` 零命中 |
| CLI `knowledge-base/case_retrieval.py` | 否（在仓库根跑） | CWD 相对路径在仓库根本就成立 |

209.4 说明什么：冻结版里这个缺陷的影响面是**一个端点**，不是一组功能。这也说明修法不必动 `retrieve()` 的 `mode` 语义。

209.5 边界：方案未应用、未跑测试；第 4 节的验证步骤是计划不是结果。另外「案例检索」在缺 chroma 时是加权简单匹配
（日主五行 / 月支 / 强弱），不是语义检索——这一点无论修不修都得写进用户文档。

## 210. 安装器链：自洽，但第一步就过不去（e583，Round 287）

210.1 为什么查：重建是 R-49/M2 的前置，而「能不能重建」不该靠读文档判断。

210.2 静态核查：`installer/xuanjizi.iss` 的 `AppVersion`/`BuildId` 都是 `#ifndef` 兜底（`0.1.0` / `20261023`），
真实入口 `installer/build_installer.py:132` 用 `/DAppVersion`、`/DBuildId`、`/DStageDir` 传参；命名规则
`XuanJiZi-Setup-<version>-<build-id>{-noreg}{-nocomp}.exe` 与磁盘上 r130 两件实物一致；
暂存目录按 build-id 派生（`build/installer-stage-<build_id>[-variant]/XuanJiZi`），现存旧名目录不会触发拒绝。

210.3 真实闸门：执行 `build_installer.py --version 0.1.0 --build-id 20261127r131 --variant default`，得到

```
[FAIL] 载荷早于运行时源码（R-16）：dist/XuanJiZi/XuanJiZi.exe 构建于 2026-11-17T17:53:49，
       但 api_server.py 修改于 2026-11-27T17:45:10；请先重建载荷
```

210.4 说明什么：链是通的，但**顺序不能跳**。要出 r131，必须先 PyInstaller 重出载荷（用哪份源码 = A 项裁定），
再出安装器。跳过第一步只会得到「新版本号 + 旧载荷」，那正是 R-16 设立这道闸门要防的事。

210.5 边界：这是静态核查 + 一次被拒的闸门尝试，没有真正构建；PyInstaller 能否成功（依赖、hiddenimports、体积）仍未验证。

## 211. 重建前置：工具在，但 spec 本身也没提交（e584，Round 288）

211.1 为什么查：e583 证明安装器链被 R-16 挡住，下一步是 PyInstaller。做之前先确认「能不能做」与「拿什么做」。

211.2 环境：`python -m PyInstaller --version` = **6.22.3**（venv 内可用）；`app.spec` 是
Analysis + EXE + COLLECT（onedir），`datas` 6 / `hiddenimports` 29 / `excludes` 18；
G: 可用 **11.4 GiB**，现有 `build/` 已占 2.9 GiB，`dist/r130/XuanJiZi` 122.5 MiB / 775 项。

211.3 关键发现：`app.spec` 与 HEAD 不同（`M app.spec`，**+30 / −5**）。diff 要点：
`pathex` 加了 `knowledge-base/`、`hiddenimports` 加了 `zeri`/`liunian_calendar`/`name_analysis`/
`name_wuxing_data`/`case_retrieval`/`bazi_kb`/`hehun`/`chart_to_image` 及 matplotlib、numpy。也就是说
**r130 是用未提交的 spec 构建的**；用 HEAD 的 spec 重建，那 7 个模块会解析不到（正是 e428 的失败模式）。

211.4 说明什么：重建链上出现第二个「HEAD ≠ 交付物」的面——除引擎代码（R-70）之外还有**构建定义**。
A 项的提交清单必须含 `app.spec`，否则干净 checkout 重建不出等价载荷。

211.5 边界：未构建、未改 spec；`dist/XuanJiZi` 里 263 MB 的 exe 与 `_internal/` 并存，是 onefile/onedir
两个时代的混合残留，不代表一次成功构建的产物。

## 212. spec 自洽：29 项 hiddenimports 全部可解析，但「试用构建」仍要授权（e585，Round 289）

212.1 为什么查：e584 发现 spec 未提交。若 spec 本身还有错（导入名拼错、datas 缺路径、excludes 与 hiddenimports 打架），
那么「提交 spec 就能重建」也是假的。先静态核一遍。

212.2 结果：

| 检查 | 结果 |
|---|---|
| `hiddenimports`（29） | 加上 `knowledge-base/` 到 `sys.path` 后**全部可解析**（0 缺失） |
| `excludes`（18）与 `hiddenimports` 交集 | **空**（matplotlib/numpy 属随包，torch/chromadb/sentence_transformers 等按 R-48 排除） |
| `datas`（6） | 全部存在 |

212.3 一个看着矛盾、其实不矛盾的点：`excludes` 里有 `tests`，而 R-72 的拟改方案要加
`('tests/benchmark_charts', 'tests/benchmark_charts')` 到 `datas`。前者是**模块分析**排除，后者是**数据**拷贝，
互不影响。

212.4 仍未验证的一环：PyInstaller 真正跑起来会不会成功。这不是静态能替代的，而它属于待裁的「新构建」，
所以本轮没有执行。试用构建的隔离方案已写进证据：`--distpath .tmp/… --workpath .tmp/…`，不碰 `dist/`、不覆盖 r128 载荷。

212.5 边界：静态自洽 ≠ 构建成功；构建耗时没有历史留档，无法给出可靠估计。

## 213. R-72 按裁定落地：基准盘随包、缺资源可诊断（e586，Round 290）

213.1 为什么改：e578 已闭合根因（`desktop_app.py:49` chdir + `simple_match` 的 CWD 相对路径），e579 证明只此一处
CWD 依赖，e580 量出代价（585,000 B、零新依赖），e582 备好可审方案。r289 裁定选 (b)，并额外要求冻结态以
`sys._MEIPASS` 为资源根——因为顶层冻结模块的 `__file__` 已落在 `_internal` 内，再取两级 dirname 会越出到 exe 目录。

213.2 改法：`knowledge-base/case_retrieval.py` 新增 `CaseBenchmarkResourcesMissing`、`benchmark_dir()`、
`benchmark_resources()`、`require_benchmark_dir()`；`simple_match()` 与 `build_index()` 共用同一解析；
`api_server.py` 仅在资源缺失时回 503 `case_resources_missing`（带路径），其它异常照常上抛；
`app.spec` 的 `datas` 增 `('tests/benchmark_charts', 'tests/benchmark_charts')`。

213.3 现场：

| 检查 | 结果 |
|---|---|
| 新增测试 `tests/test_r72_benchmark_resources.py` | 9 条通过 |
| 与 `tests/test_bazi_kb_paths.py` 联跑 | 13 passed |
| kb 相关一轮 | 36 passed |
| `ruff`（三文件） | All checks passed |
| `verify_spec_closure.py` | ALL PASS（hiddenimports=29） |
| 真实 REST，两个不同 cwd | 两侧 `count=3`，有序 ID 完全相同 `REAL0006/REAL0013/REAL0018`，首条 `similarity 0.55` |
| 缺资源 | 抛 `CaseBenchmarkResourcesMissing`（带路径）；REST → 503 `case_resources_missing` |
| 目录存在但空 | `[]`，即合法零命中 |
| 用户文档 | `known-limitations.md` 写明加权简单匹配与同分含义；`check_user_docs_contract` PASS（40 声明） |

213.4 说明什么：同一输入在不同工作目录下现在给出**相同的有序案例 ID**，且「资源缺失」与「确实没有相似案例」
在接口上不再同形。这把上一轮那个「200 + `[]`」的哑端点变成了可诊断的端点。

213.5 边界：仍未在 r130 载荷上验证——载荷未重建，仍是旧契约；冻结目录布局是用 `tmp_path` 模拟 `sys._MEIPASS`，
真实 onedir 布局要等候选构建后核 `_internal/tests/benchmark_charts` 是否为 52 文件。

## 214. A 项提交清单：先分「运行产物 / 真实新增」，再谈分组（e587，Round 291）

214.1 为什么做
r289 裁定要求按四组逐路径列出提交面。这一步的难点不在分组，而在先把 1562 条未跟踪路径里那 1195 条运行产物剔掉——不剔，清单就是噪声。

214.2 做法
`git status --porcelain` 取 M 与 ??；对 ?? 做二分：仓库根只保留白名单（`installer/`、`static/`、`templates/`、`knowledge-base/`、`scripts/`、`tests/`、`docs/`、`benchmark/`、`data/`、`prompts/`、`experiments/`、`proposals/` 与少量根文件），其余根目录条目、`build/`、`dist/`、`.tmp*`、`report_*.pdf`、`pytest-of-Administrator/`、`knowledge-base/_test_*.db*` 判为运行产物；再用四条路径规则分到四组。

214.3 现场
- M 71（本会话 25 / 会话前 46）
- ?? 1562 = 运行产物 1195 + 真实新增 367
- ①34 ②66 ③18 ④151 未归类 169
- 文档 `submission-plan-20261128.md` 10,996 B

214.4 我的两次失败
1. 第一版直接按「未跟踪」列出，400+ 个 `report_*.pdf` 与 `tmp*` 混进代码组 → 文档 55 KB、未归类 945 条。
2. 第二版把仓库根的一次性脚本与 `test_*.json` 算成「真实新增」。
两次都不是分组规则错，而是**入口没做二分**。

214.5 边界
只读生成；未 `git add`、未改 `.gitignore`、未构建。未归类 169 条是裁定的空白，不是我的判断。

## 215. R-66 采用前的兼容处置：旧分类名不是变差，是归零（e588，Round 292）

215.1 为什么做
r289 裁定「R-66 暂缓，需旧类别兼容处置」。要判断代价，先得知道旧名现在还能查到什么——这决定兼容层是「优化」还是「必需」。

215.2 做法
两张库各复制一份到 `.tmp/e588/`，只读打开，按 `category=?` 统计新旧六个分类名；另查 `tags`/`keywords` 的字符串命中；前后核对两张原件的 sha256。

215.3 现场
| 分类名 | 冻结快照 | 当前源库 |
|---|---|---|
| `婚姻断诀`（旧） | 10 | **0** |
| `大运流年诀`（旧） | 11 | **0** |
| `寿元疾厄诀`（旧） | 8 | **0** |
| `婚姻`（新） | 26 | 36 |
| `流年`（新） | 32 | 43 |
| `疾病`（新） | 34 | 42 |

`tags`/`keywords` 里旧名 0 命中。原件 sha256 前后不变。

215.4 含义
旧名查询**返回空且不报错**。所以采用候选（37 行更名）不是「结果略差」，而是旧调用方集体拿到空数组——与 R-72 那次「200 但 `[]`」是同一类失败形态，只是原因不同。

6 条等价性失败里 4 条正是旧名 `婚姻断诀`（category 查 0 行），2 条是新名 `婚姻` 但因类别从 26 行扩到 36 行而取到不同集合。

215.5 边界
只测 `category` 等值命中与 `tags`/`keywords` 的字符串包含，未测 FTS 排序变化；方案 `proposals/r66-category-aliases.md` 未应用。

## 216. 具名构建输入清单：136 文件 / 5.3 MiB，29 个 hiddenimports 全部可解析（e589，Round 293）

216.1 为什么做
r289 把「具名构建输入清单」列为新候选构建的前置条件。没有这份清单，构建裁定时说不清「用哪些字节建出来的」。

216.2 做法
AST 解析 `app.spec` 的 `Analysis(...)` 关键字参数（不是模块级赋值——第一版按 `Assign` 抓，结果 datas/hiddenimports 都取到 0 个），对 7 个 datas 源逐个算「路径排序 + 路径/字节拼接」的目录哈希，对 29 个 hiddenimports 用 `importlib.util.find_spec` 解析实际位置；同时记录 Python / PyInstaller 版本与 HEAD。

216.3 现场
- Python 3.14.6、PyInstaller 6.22.3、win-amd64
- HEAD `3226bc8b`，已跟踪修改 71 / 未跟踪 1562
- `app.spec` sha256 `d1d08c7fe567647b…`（未提交）
- datas：7 项 / 136 文件 / 5,513,506 B（约 5.3 MiB），最大 `knowledge-base` 44 文件 3,614,186 B
- hiddenimports：29 项全部可解析，其中 7 项落在 `knowledge-base/`（靠 `pathex`）

216.4 我第一次取错了
按 `ast.Assign` 找 `datas`/`hiddenimports` 得到 0 项——它们在 `Analysis(...)` 的关键字参数里。第一版清单因此输出空表却仍「生成成功」，这类静默空结果比报错更危险。

216.5 边界
只读采集：未运行 PyInstaller、未改 spec、未提交；不含签名与产物哈希；不含「用哪份源码」的结论（那是 A 项）。

## 217. R-71 剩余两处锚点：`compute_chart` 2090 → 2354，以及 21 条行数声明仍然不符（e590，Round 294）

217.1 为什么做
r289 准许「修两处文档锚点并核实所指符号」。e586 修了 `claude_api.py:253 → 495`；这一批处理 `compute_chart`。

217.2 做法
`grep -n '^def compute_chart' bazi_calculator.py` 定位实际行号；把文档里两处 `` `:2090` ``（第 103、111 行）替换为 `` `:2354` ``；另对文档里全部「N 行」声明做逐条 `splitlines()` 比对。

217.3 现场
- 锚点：2 处 `:2090` → `:2354`（替换 2 次），其余文本未动
- 行数声明：24 条中 **21 条不符**，偏差从 +1 到 +3,144（`api_server.py` 文档 350/1,655 与实测 3,494；`data_store.py` 1,102→2,249；`lunar_calendar.py` 264→91，唯一负偏差）

217.4 为什么行数没一起改
r289 只授权两处锚点。行数是另一类声明，改它等于选口径：(a) 继续手写（必然再漂）、(b) 只写量级、(c) 脚本生成 + 门禁核对——而 (c) 触及「不再新增文本语义检查器」的既有约束。所以留作裁定项，证据在 `evidence/e590-raw/anchor-audit.txt`。

217.5 边界
只改 `docs/SYSTEM_ARCHITECTURE.md`，未触碰任何 `.py`；未提交、未构建。

## 218. R-66 从「暂缓」走到「可申请采用」：具名处置就是一张别名表（e591，Round 295）

218.1 为什么做
r289 的措辞是「旧类别查询兼容与查询结果变化需具名处置，**再申请采用**」。e588 只量化了问题，这一批补上「处置」本身，否则采用申请不成立。

218.2 做法
在 `knowledge-base/bazi_kb.py:339 search_gejue` 的 `category` 入参加别名归一（`婚姻断诀→婚姻`、`大运流年诀→流年`、`寿元疾厄诀→疾病`），只替换 category、不动 query 文本；再在库副本上核对三个旧名与三个归一目标的行数。

218.3 现场
| 旧名 | 冻结 | 现源库 | 归一目标 | 冻结 | 现源库 |
|---|---|---|---|---|---|
| `婚姻断诀` | 10 | **0** | `婚姻` | 26 | 36 |
| `大运流年诀` | 11 | **0** | `流年` | 32 | 43 |
| `寿元疾厄诀` | 8 | **0** | `疾病` | 34 | 42 |

两库副本只读，原件 sha256 前后未变。

218.4 采用后的变化必须写进回执
`kb_equivalence.json` 的 6 条不会恢复等价（4 条走归一目标、2 条因类别扩容），`tests/test_phase8_marriage_capability.py` 的源库哈希失败也不因别名消失。回滚 = 删掉那个字典常量，不涉及数据迁移。

218.5 边界
方案未应用；别名只解决「旧名查空」，不改变「哪一行属于哪一类」——那是数据决定。

## 219. 把「构建被 6 项拦住」清到「只剩一句授权」（e592，Round 296）

219.1 为什么做
构建是 R-49/M2 的前置，而 `check_build_preflight.py` 一次报了 6 项失败。逐项都能查到具体原因，没有一项需要猜。

219.2 六项与处置
| 项 | 事实 | 处置 | 结果 |
|---|---|---|---|
| 载荷被占用 | `XuanJiZi.exe` 无法以读写打开；9 个 2026-11-25 探针遗留实例全指向 `dist/XuanJiZi/XuanJiZi.exe` | 逐一 `Stop-Process` | 可写 |
| 无合格保全副本 | r126 保的是另一版 `491734fa…`；r127 是失败构建（`verification.ok=false`） | 按既有清单格式整树保全到 `dist/preserved/r128-current-20261128/` | 5679 文件 / 874,528,108 B，missing/extra/mismatch 全 0，`ok=true` |
| workpath 已存在 | `build/r128` | 改用 `build/r131` | 不存在 |
| 安装器身份已存在 ×2 | r128 两个 setup | 换 build-id `20261128r131` | `absent` |

219.3 现场
复跑：`preserved_matching=1 unusable=2`、`workpath=build/r131 exists=False`、`RESULT: FAIL (1 issue(s))`——只剩「需 `--authorization-ref` 指定写明 `20261128r131` 的授权文件」。

219.4 边界的边界
保全副本是**原样照抄**：`dist/XuanJiZi` 本身是 onefile 顶层 exe（263,230,562 B）与 onedir `_internal` 并存的混合目录，副本不修复不裁剪，因此它不是「干净构建产物」，不得当候选载荷用。`dist/installer/*.exe` 未复制，理由是构建只新增身份文件名。

219.5 这条门证明了什么、没证明什么
证明了「覆盖前可复原」这一条成立；没证明「构建会成功」——PyInstaller 仍未跑过。

## 220. 保全副本要能跑起来，而不只是哈希对得上（e593，Round 297）

220.1 为什么做
`check_build_preflight.py` 的保全闸门只核「文件数 / 字节 / exe 与清单哈希」——它证明副本与原件一致，不证明副本**可用**。构建要覆盖原目录，副本就是唯一的退路，那就得知道它能启动。

220.2 做法
把 `dist/preserved/r128-current-20261128/payload` 整树复制到 `.tmp/e593/restored`，以隔离端口（8193）/ 隔离 `BAZI_DB_PATH` / 隔离 TEMP / 清空 provider key 起 `--server-only`，跑 health → `POST /api/chart` → `/api/charts` → `/api/kb/search` → `/api/kb/stats`；原件 `dist/XuanJiZi` 用同一口径（端口 8194）做 A/B。

220.3 现场
| 项 | 副本 | 原件 |
|---|---|---|
| health | 200 | 200 |
| 首字节耗时 | 17.93 s / 0.03 s（第二次进程） | 16.79 s |
| `POST /api/chart` | 200 / 8,542 B / `3db6298a23db` | 200 / 8,542 B |
| `/api/charts` | 200 / 1 条 | — |
| `/api/kb/search?q=正官` | **500** / 21 B | **500** / 21 B |
| `/api/kb/stats` | 200 / 124 B | — |

220.4 边界
两侧 500 相同 ⇒ 副本忠实；这处 500 属已登记的 R-51 类（e524 矩阵：r128 3/3 500、r130 3/3 200），不是「副本保真」问题。混合目录冷启 16.79–17.93 s vs 干净 r130 的 1.1 s，是 onefile 顶层 exe（263,230,562 B）的解包代价——也说明这个目录本就不该当候选载荷。

220.5 结论
「可复原」现在有两层证据：清单自洽（e592）＋ 副本可启动并复现原件行为（e593）。它仍然只是**回退用的**，不是交付物。

## 221. 授权模板、被拒绝的假授权、以及我自己又留下的两个进程（e594，Round 298）

221.1 为什么做
构建闸门要求「写明 build-id 的授权文件」。我能做的是把申请写成模板，让它**刚好不能**被当成授权——如果一份模板能骗过闸门，这道门就是摆设。

221.2 现场
| 动作 | 结果 |
|---|---|
| `--authorization-ref proposals/build-authorization-request-template.md`（模板里写 `<BUILD_ID>` 占位） | `[FAIL] 授权文件没有写明本次 build-id（20261128r131）…不能当成本次构建的授权` |
| 同一命令还报 | `[FAIL] 载荷文件被占用：XuanJiZi.exe … Permission denied` |
| 查进程 | `16924 .tmp/e593/restored/XuanJiZi.exe`、`5044 dist/XuanJiZi/XuanJiZi.exe` —— **e593 的 A/B 两次启动留下的** |
| 清理 | `Stop-Process -Force` 两个 PID → 同名进程 0 → `rm -rf .tmp/e593 .tmp/e593b` 成功（回收 1.5G + 596M） |
| 复跑 | `RESULT: FAIL (1 issue(s))`，只剩授权文件 |

221.3 教训
`subprocess.terminate()` 结束的是探针父进程，冻结 exe 的进程树没跟着退。「我 terminate 过」不等于「进程没了」——上一批我以为收干净了，这一批它把 `dist/` 又锁住一次，`rm` 也因 busy 失败。以后启动载荷的探针必须在退出后核对同名进程数为 0。

221.4 边界
模板不是授权；它故意不含任何真实 build-id，因此永远不会被闸门接受。授权只能由有权人填写并签署。

## 222. 打包方式换成数字：onedir 杀进程后 TEMP 留 0，onefile 留 611 MB（e595，Round 299）

222.1 为什么做
`app.spec` 这几年从 onefile 换到 onedir（COLLECT），但仓库里 `dist/XuanJiZi` 还躺着 onefile 时代的 263 MB 顶层 exe。差异不该只是「体积不同」，得能量出行为差异——尤其是用户强杀程序之后盘上留下什么。

222.2 做法
各自全新空 TEMP、隔离端口（r130=8195 / mixed=8196）、隔离 `BAZI_DB_PATH`、清空 provider key；health 200 → `POST /api/chart` → `POST /api/analyze/pdf` → 等 3 s → `taskkill /F /T` → 统计 TEMP 树。

222.3 现场
| 载荷 | 启动后 TEMP | 杀进程后 TEMP | 残留构成 |
|---|---|---|---|
| `dist/r130/XuanJiZi`（onedir，候选） | 0 文件 / 0 B | **0 文件 / 0 B** | 仅 1 个空目录 `tmp5pjekg3l` |
| `dist/XuanJiZi`（混合，顶层 onefile） | 5676 文件 / 611,264,778 B | **5676 文件 / 611,264,778 B** | `_MEI00004fcc2` 原样留存 + 空目录 `tmpnre0gpyt` |

222.4 解读与边界
onefile 每次启动把 `_internal` 解包到 TEMP，强杀后清理钩子来不及跑，611 MB 留在盘上；onedir 不解包，杀掉后不留字节。两者都留一个**空**的 per-job 目录，属已登记 R-61（成功也不清扫）。这批只测「强杀」一种退出方式，不含正常退出与断电。

222.5 结论
打包方式的差别有数字：**onsdir 的失败代价是 0 B，onefile 的失败代价是每次 611 MB**。候选与发布都用 onedir，方向是对的；`dist/XuanJiZi` 那个 onefile 残骸应当只作保全副本存在，不能再当可运行对象。

## 223. 用户的库是旧版本建的：新载荷读得动、续写得上吗（e596，Round 300）

223.1 为什么做
升级路径从没被单独验过：我们所有实测都是「全新空库 + 当前载荷」。真实用户是反过来的——盘和报告早就在库里，换版本后才启动。库结构只要有一处不兼容，用户看到的是「记录全没了」。

223.2 做法
同一个全新空库目录，按 r126（发布血缘）→ r130（候选）→ r128 顺序起载荷；每次隔离端口/TEMP/LOCALAPPDATA、清空 key；每步只做 `GET /api/charts`、`POST /api/chart` 建一例、停止并核对同名进程数为 0；最后用只读 SQLite 核对库内实况。

223.3 现场
| 步骤 | 启动时已有盘 | POST | 之后盘数 | 表数 | user_version |
|---|---|---|---|---|---|
| r126 | 0 | 200 | 1 | 19 | 0 |
| r130 | 1 | 200 | 2 | 19 | 0 |
| r128 | 2 | 200 | 2 | 19 | 0 |

库内两行 chart 数据完整：`3db6298a23db`（1990-05-17 男 北京，四柱 庚午 辛巳 壬午 甲辰）、`1bbc4f59ceab`（1985-11-03 女 北京，四柱 乙丑 丙戌 丙午 乙未），`chart_data` 各 25 键。

223.4 结论与边界
旧库→新载荷可用并能续写；新库→旧载荷也能读。兼容依赖「只增表/只加列 + CREATE TABLE IF NOT EXISTS」，`user_version` 始终 0——没有版本号，意味着将来若做改列/删列/改语义的迁移，这套机制不会给任何提示。本批未测并发升级、降级后写回、`pdf_jobs` 与档案修订表的历史兼容。

223.5 我这次的两处测量错误
①先把 `birth_info` 包在 `birth_info` 字段里发 → 三次全 422，看 detail 才知道 `/api/chart` 要扁平字段；②用 `POST /api/charts/{id}/data` 读盘得 405，改成只读 SQLite 直接核对库行——反而更硬。另发现响应里的 `name` 被写成「北京」（我传的 `name` 未生效），这是接口行为，不是本批结论。

## 224. 同一张盘连点两次「生成 PDF」：不串写，也不去重（e597，Round 301）

224.1 为什么做
上一批验的是三张不同盘的并发生成。真实场景里更常见的是「同一张盘，用户点了两次」——两次任务写同一个命盘的产物，最容易暴露共享临时文件或交错写入。

224.2 做法
r130 载荷（隔离端口/TEMP/LOCALAPPDATA/库、清 key），同一命盘几乎同时提交两次 `/api/analyze/pdf`，各自轮询到终态，再各自下载；最后只读库看 `reports`/`pdf_jobs` 实况。

224.3 现场
| 项 | 值 |
|---|---|
| 就绪 | 1.05 s |
| 提交 | 均 200，job 3c3460ac0a9d / f24aef3e0032 |
| 终态 | 均 done |
| 下载 | 均 200、223,302 B、8 页 |
| sha256 前 16 位 | 79587adb234483ff（相同） |
| export.reports | 0 |

224.4 结论与边界
两份产物都完整、内容逐字节相同，说明并发生成不串写、输出不含时间戳类非确定性内容。系统**不去重**：同一请求两次就是两个 job、两次生成，用户连点两次会拿到两份等价文件，界面无从得知「已有结果」。PDF 也不落 `reports` 表（该表是页签报告），不能靠 export 判断生成过没有，只能看 job 状态。

边界：只测同一张盘两次、单构建；未测 3+ 并发、混发 detail_level、磁盘写失败。`pdf_jobs` 表在该构建中不存在（R-61 是源码修复，未进 r130）。


## 225. 混合版本并发：旧版进程没退，新版又起来了（e598，Round 302）

225.1 为什么做
e596 验顺序升级、e533 验同版本双实例。第三种现场是升级时旧进程没退干净、新版本已经在写同一个库。

225.2 做法
r126 与 r130 两个载荷同时起（端口 8401/8402、各自 TEMP/LOCALAPPDATA、同一个空库、清 key），各写一张盘，再让 r126 补一张；两边各列一次盘，停止后只读核库。

225.3 现场
| 步骤 | 结果 |
|---|---|
| 就绪 | r126 3.06 s / r130 1.52 s |
| 三次 POST | 均 200 |
| 双方列盘 | 2 → 3 条，两边一致 |
| 残留进程 | 0 |
| integrity / 行数 | ok / charts 3、chart_versions 3 |
| 表数 / user_version | 19 / 0 |

225.4 结论与边界
不同版本并发写同一库不串写、不丢行、完整性 ok。兼容仍靠「建表 IF NOT EXISTS + 只加列」，
`user_version` 恒 0，改列类迁移依旧没有提示。边界：2 个构建、3 次写入、单机；未测高频冲突与一方崩溃。

## 226. r131 候选构建与载荷验收（e599，Round 303）

226.1 为什么做
Codex 授权（`authorizations/20261128r131.md`）用**具名未提交工作树**构建一次候选载荷与 default/noreg 各一个安装器，并要求「先用其实际载荷验证案例检索命中和排序，再复核已合入的修复」。

226.2 做法
预检（workpath `build/20261128r131`，PASS 0 issue）→ `python -m PyInstaller app.spec --noconfirm --workpath build/20261128r131 --distpath dist`（exit 0，66.6 s）→ 记录产物身份 → 起载荷探 REST（案例检索两次、知识库检索、工具端点、契约项）→ `installer/frozen_battery.py` → 用授权额度构建 default 与 noreg 两个安装器 → 静默装 noreg 到临时目录、起服务复跑案例检索、卸载。

226.3 现场
| 项 | 值 |
|---|---|
| 载荷 | 716 文件 / 129,138,287 B；exe 18,501,705 B sha256 c24cfdc5… |
| 构建前 dist | 5,679 文件 / 874,528,108 B（onefile 顶层 exe 263,230,562 B 与 onedir 混合残留，本次被 -y 替换） |
| 案例检索（两次） | 200 / 2,420 B；REAL0006、REAL0013、REAL0018；0.55 / 0.4 / 0.4，两次一致 |
| 随包基准盘 | `_internal/tests/benchmark_charts` 52 文件 |
| 知识库检索「五运六气」 | 200，10 条 |
| 缺 / 非法性别 | 422 |
| 部分保存（仅 chart_id） | 200，`/data` 9,307 B 前后逐字节相同 |
| 未知 job | 404 |
| 冻结电池 | 11/11 PASS（chart 癸酉、analyze 3,579 字、PDF 222,119 B、backup 4,235,264 B） |
| default 安装器 | 46,769,057 B sha256 7a0764ce…，freshness_ok=true |
| noreg 安装器 | 46,769,068 B sha256 e8ef106c…，freshness_ok=true |
| noreg 静默安装 | rc 0，718 文件 / 133,778,658 B，就绪 1.54 s，案例检索同上，卸载 rc 0 |

226.4 结论与边界
R-72 在**实际载荷**上闭环：命中非空、顺序稳定、相似度可重复；R-67 的检索侧在载荷上同样非空（聊天引用仍需模型凭据）。
R-64 / R-56 / R-59 的契约行为在载荷上复核通过。default 安装器在本会话令牌下**安装失败并回滚**（开始菜单目录与 HKCU 卸载键均错误 5），属环境；noreg 变体正为此存在，实机标准变体仍需 M2 回执。
边界：单机、单次构建；未签名；未在普通账号实机安装。

## 227. r131 带来的四处门禁口径变更（e599，Round 303）

### 227.1 为什么要改门禁，而不是改载荷

新载荷 `c24cfdc5…`（18,501,705 B / 129,138,287 B 整树）是按 `app.spec` 的 `excludes`（R-48）构建的**第一份干净 onedir**。
旧 `dist/XuanJiZi` 是 5,679 文件 / 874,528,108 B 的 onefile 与 onedir 混合残留树，里面有 `torch`/`transformers`/`sklearn`。
四处门禁因此红灯，逐项判断如下；每一处都写了「为什么这不是为了让门变绿」。

### 227.2 逐项处置

| 门 | 红灯原文 | 处置 | 依据 |
| --- | --- | --- | --- |
| `check_payload_modules.py` | 载荷缺少模块：torch, transformers, sklearn | `EXPECTED_DEPENDENCIES` 清空；新增 `EXCLUDED_BY_DESIGN`，只作信息输出 | 这三项只被 `case_dense_index.py:42` 与 `case_index.py:818` **函数内延迟导入**，两个模块既不被 `api_server`/`mcp_server` 引用、也不在载荷 PYZ 中；七项功能模块 7/7 present；新载荷冻结电池 11/11、案例检索 3 条有序一致 |
| `check_identity_manifest.py` | 载荷 candidate 身份变化 | 现行记录改为 `evidence/e599-raw/identity-manifest-v3.json`（`build_identity_manifest.py` 生成，12,858 B），v2 冻结留档 | 载荷重建必然换身份；门的意义是「记录与磁盘一致」，不是「身份永不变」 |
| `check_delivery_checklist.py` | 清单没有写出当前候选载荷的完整 SHA-256 | 身份行与第 1 行改写为 r131 三件（载荷 + 两个安装器），r128 标为已保全的旧候选 | 已发布身份仍是 r126，指针未动 |
| `check_phase_matrix.py` | P08 证据锚 e599 不在 task-matrix 本阶段证据里 | `task-matrix.json` 的 P08 `evidence` 追加 `e599` | 本批证据确实属于 P08 |

### 227.3 验证

`tests/test_payload_modules.py` 9 passed（新增「按设计排除的栈缺失不算失败」）、`tests/test_identity_manifest.py` + 载荷模块测试合跑 33 passed、`check_doc_identity` PASS（7 行产物身份与磁盘一致 / 3 项必备产物 / 历史节选 skipped=1）、`check_adjudication_request_facts` PASS、电池 `rc=0` 两跑逐字节一致。

### 227.4 边界

发布身份仍是 r126（`release-manifest.json` 未动）；r130 仍是既定实机候选；r131 只在源码机器上验过，`default` 变体安装因本会话令牌受限失败（e599 证据 `default-install-failure.txt`），实机结论仍待 M2 回执。

## 228. r131 载荷上的已合入修复复核（e600，Round 304）

228.1 为什么测：e599 只证了「载荷能起、案例检索通了、契约三条成立」。R-61/R-63/R-56 这些修复此前只在源码 venv 上验过，装出来的东西上没人看过。

228.2 做法：r131 载荷（18,501,705 B，c24cfdc538720da6…）以 `--server-only` 起三次独立实例（端口 8511/8512/8513），每次独立 `BAZI_DB_PATH`/TEMP/LOCALAPPDATA、清空 5 个 provider key；结束 `taskkill /T /F` 并核对同名进程为 0。

228.3 现场（两轮；首轮三项判据用错端点，作废重跑，证据里保留两轮原文）

| 修复 | 判据 | r131 结果 |
|---|---|---|
| R-64 | 缺/空/非法 gender | 422 / 422 / 422；male `3db6298a23db`、female `cc297ca0d60f` |
| R-56 | 只传 chart_id 保存 | 数据 9,381 B 前后同字节；`{"status":"ok","version":1}`；versions 仍 current_version=1 |
| R-59 | 北京 / Beijing / Atlantis | 116.4 chinese_city true / 同 / none false |
| R-63 | 无 key 时 SSE | tool → reply×3 → done，`done.degraded="模型调用失败"` |
| R-61 | 提交 0.2 s 后杀进程再重启 | 200 `state=interrupted` `error=recovered_after_restart` `download_url=null` |
| R-67 | /api/kb/search 三问 | 五运六气 10、阳宅 10、正官 7 |

228.4 我首轮错在哪（保留）：①R-56 打了 `GET /data?id=`（22 B 错误体），不是 `/api/charts/{id}/data`；②R-63 打了 `POST /api/chat`（404），真实入口是 `GET /api/chat/stream`；③R-61 提交后等 3 s 才杀，PDF 已 `done`，「中断」没被验证到，改成 0.2 s。三处都属「端点/时序猜错」，不是产品问题。

228.5 边界：只验可观测行为；R-62 启动失败提示未在载荷上触发（需制造只读资源目录）；安装/卸载四步（M2、R-49）仍需实机。

## 229. M2 / R-49 的传输物换成 r131（e601，Round 305）

229.1 为什么换：r130 是旧行为候选——不含 R-72/R-67/R-63/R-61/R-56/R-64 的修复。M2 与 R-49 若仍拿 r130 做具名产物，
回执就绑在了「还没修的东西」上，等于验了另一个产品。

229.2 换的是什么：操作包新增 `## 10. 修订 v5`，替代 §9 的传输物表与候选身份——
default `7a0764ce…` 46,769,057 B、noreg `e8ef106c…` 46,769,068 B；安装后 exe 必须是
`c24cfdc538720da6…`（18,501,705 B）；`_internal/tests/benchmark_charts` 应有 52 个 `.json`（R-72 资源，不是测试残留）。

229.3 门禁：`check_delivery_checklist.py` 的 pack 段现在解析到 **4 行**（r130 两件 + r131 两件），
逐行核文件存在、SHA-256 与磁盘一致、与 `manifest-*.json` 的 `setup_sha256`/`setup_bytes` 相符 → PASS（pack_installers=4）。

229.4 边界：r131 仍**未发布**（`release-manifest.json` 指 r126），F 项不受影响；标准变体的安装回执只能在普通交互账号下取得
（e599 在本会话令牌下 default 回滚 exit 4，noreg rc=0）。

## 230. R-66 查询入口别名归一（e602，Round 306）

230.1 为什么做：分类体系更名后，旧名（婚姻断诀 / 大运流年诀 / 寿元疾厄诀）在现行库里一行不剩，
按旧名查询**静默返回空**——调用方分不清「没有这类内容」和「这类内容改名了」。裁定要求旧名归一到新名后返回同组同序结果。

230.2 改法（`knowledge-base/bazi_kb.py`）：`_GEJUE_CATEGORY_ALIASES` 三个映射 + `_gejue_category_candidates()`；
`search_gejue(category=...)` 先查本名，空则退到别名，首个非空即止。**是「查不到才退」，不是「两分类合并」**。

230.3 实测：现行库副本里 婚姻断诀/婚姻 各 5 条且逐条同序（hy_001 起）、流年（ln_001）、疾病（jb_001）；未知分类 0 条。
冻结快照副本里两组各自有行（hydj_* vs hy_*）且不相交——别名不把两个分类混成一堆。

230.4 控制实验（避免把既有失败算到自己头上）：带别名 `tests/test_phase8_marriage_capability.py` = 4 failed / 80 passed；
用 pytest 插件把别名表清空后重跑，**同样 4 failed / 80 passed、失败名一致** → 那 4 条是冻结清单/再冻结（R-66 本体）问题，不是别名引入。

230.5 边界：修复只在源码；r131 载荷建于本改动之前，安装版仍按旧名返回空，需下一次候选构建复验。

## 231. 架构文档去行号（e603，Round 307）

231.1 为什么：`docs/SYSTEM_ARCHITECTURE.md` 里有 39 处 `:NNNN` 代码锚点、9 处 `文件.py:NNN`、31 行「N行」计数，
全部随代码演进失真（e590 审计过 24 条「N 行」声明，21 条已不符）。文档读起来精确，实际是错的。

231.2 改法（按裁定「稳定符号 + 职责定位，行数确有用途时只写量级」）：文件树/标题去计数只留职责；
函数表只留函数名+职责，并注明「行号随重构漂移，不在此维护」；三张「行数」列删除；库行数删数字保留表结构说明；
顶部总代码只保留量级（约 5 万行）；「文件:行」引用改为文件名/符号。

231.3 自检：表格列数一致性（改前不齐 3 行 → 改后 0）、括号与加粗成对（0 可疑行）、残留 `:NNNN` 5 处全是端口。
改完另修两处断句（`共**，WAL 模式`、`（Python，行数为实测）`）——只删数字会把句子删断，这是这类批量改写的真实风险。

231.4 边界：只改文档，不改代码；也不宣称文档与 HEAD 逐条比对过。

## 232. A 项执行方案的实测口径（e604，Round 308）

232.1 为什么要重测：`submission-plan-20261128.md` 写「④ 151 条」，但那 151 是归类后的口径，不是 `git add` 会碰到的文件数。方案不能建在没量过的数字上。

232.2 做法：把四组的显式路径物化成四份 path 文件，逐组 `git add --dry-run --pathspec-from-file`（只演练、不暂存），再对 `docs/acceptance/` 全树统计文件数与字节，并记录不可读路径。

232.3 结果：① 34→34、② 66→72、③ 18→25、**④ 28→5915**。`docs/acceptance/` 全树 **5914 文件 / 545.4 MiB**，其中 `*.before` 备份 130 文件 / 352.8 MiB、`evidence/` 2577 文件 / 99.4 MiB、`evidence-index.json` 51 个 / 39.4 MiB、r13 头部 `*.md` 338 文件 / 5.6 MiB；**81 个路径不可读**（`icacls /deny` 遗留）。

232.4 结论：`git add docs/acceptance/` 会因不可读路径中止；照现状展开会带进 352.8 MiB 备份。④ 必须先定范围（A 45 MiB / B 145 MiB / C 545 MiB），这是交付决定，我不代选。

232.5 边界：只演练与统计，未 `add`、未 `commit`、未 `push`；169 条未归类变更不在方案内。

## 233. 第 4 组提交口径 A/B/C 的可执行性实测（e605，Round 309）

233.1 为什么再测一次：上一批只给了体积区间（≈45 / ≈145 / 545 MiB），但「能不能暂存」是另一回事。体积小但被 .gitignore 拒绝，等于不能执行。

233.2 做法：枚举 `docs/acceptance/` 全部文件 → 按三个口径生成 pathspec 文件 → `git add --dry-run --pathspec-from-file`；对被 .gitignore 命中的路径逐轮剔除重试（最多 6 轮）。

233.3 结果：A **168 文件 / 42.8 MiB / rc=0**；B **2,747 文件 / 141.9 MiB / rc=0**（剔除 7 条被忽略路径，清单随 pathspec 文件保存）；C **5,926 文件 / 545.6 MiB / rc=1**，原因是树内 `__pycache__`、`mypy-cache`、`crash.lock` 等被忽略路径，必须改 `.gitignore` 或 `git add -f`。

233.4 结论：A 与 B 可直接执行；C 在暂存阶段就会被拒，且两种绕过方式都会污染仓库规则或历史——不建议为提交范围去改 `.gitignore`。

233.5 边界：仅演练；未暂存、未提交、未推送。

## 234. 装机产物字节身份门（e611，Round 315）

234.1 为什么加它：goal §11 第 1 项「安装产物及其 SHA-256」是审核方最先核对的一格，但此前只能人读 `release-manifest.json` 与 `dist/installer/manifest-*.json`。文件被后续构建覆盖、被保全拷贝出差错时，清单里的数字依然「看起来对」。

234.2 做法：`scripts/check_installer_identity.py`（只读）核三件事——① `release-manifest.json` 登记的已发布集（default 安装器、noreg/test 变体、载荷 exe）在磁盘上必须有逐字节相同的候选：先看登记路径，再看 `dist/preserved/*/` 下的保全拷贝（构建目录里的工作副本会被下一次构建覆盖，所以登记路径只是首选候选）；② `dist/installer/manifest-*.json` 每份自带的 `setup_sha256` / `setup_bytes` 与在场安装器一致；不在场只记 `[skip]`（构建目录会被清理，缺席不等于漂移）；③ 最新一份 default manifest 的 `app_exe_sha256` / `app_exe_bytes` 与 `dist/XuanJiZi/XuanJiZi.exe` 一致。

234.3 自检与结果：负向自检把一份 manifest 的 `setup_sha256` 与 `release-manifest.json` 的 `installer.sha256` 各翻一位，门必须打红——实得 `RESULT: FAIL (5 artifact identity mismatch(es))`；正向实跑 `RESULT: PASS (14 artifact(s) match their recorded sha256/bytes; released=4 installer_manifests=9 current_payload=yes)`，其中已发布载荷 exe 是通过 `dist/preserved/r126-20261117/payload/XuanJiZi.exe` 命中的（`dist/XuanJiZi/XuanJiZi.exe` 现在是 r131 候选，18,501,705 B，哈希核对一致，不是 r126 那一份）。单次约 3.9 s。

234.4 已进电池：`GATES` 56 → **57 门**（54 pass / 3 known-fail），`SLOW_GATES` 仍 2 门，`check_*` 覆盖 **59 门已声明 / 未声明 0**。往 `GATES` 加一门会让登记过 `scripts/run_gate_battery.py` 的历史条目（这次 43 条）哈希同时失效，必须用 `scripts/revise_artifact_hashes.py --registered-by e611 --round 315 --path scripts/run_gate_battery.py` 逐条追加修订，否则 `check_ledger_consistency` 与 `check_doc_state_claims` 一起红。

234.5 边界：只证明「磁盘上的装机产物就是登记的那一份」，不证明它能装、能跑、能卸载（那是 M1/M2 实机回执的职责），也不把 r126 已发布状态推成 r131（发布身份仍待裁定）。
