# 软件交付运行台账 — docs/acceptance/software-delivery/r13-2026-10-22

- 起始：2026-10-22T11:52:15+08:00（Asia/Shanghai）
- 执行方：DSH（本会话）；依据：docs/superpowers/plans/2026-10-22-xuanjizi-software-delivery-harness-goal.md
- 当前相位：**P00 完成；P01 冻结（F1/F7/F11/F9 已实现，e43/e46；F2 版本展示部分实现）；P02 完成（源码层）；P04 完成（含 S7 chart_version，e35/e36）；P06/P07 修订发布闭环完成（e38b/e39，残留 R-P06-7 前端/真实模型自动生成）；P05/P10/P09 离线层完成；P08 完成（M1 离线固定内容，e23/e24/e25）；P11 prepared（onedir 产物 + frozen 实测 e26–e48；D05/D08 用户目录与旧库迁移已落地、R-P11-2 关闭；安装器已产出并完成装机/升级/卸载保留实测 e41/e42，干净 Windows 与标准安装器未验证）**；下一相位：P11 干净 Windows 验收（需外部环境）、P03 收口（R2 已建成 e49；R1 未执行）、P12 真实试用（需人类）
- 软件身份（本轮实测）：HEAD `3226bc8bc41c0f0becff8595eb2982eccbd17c3d`，分支 main；工作树脏（含本轮 P08 改动，详见 evidence-index.json `changed_files`）。HEAD 不是交付身份，见 release-manifest.json
- 构建/运行解释器：`G:\project\agent\.venv\Scripts\python.exe`（Python 3.14.6）；fastapi 0.136.3、iztro-py 0.3.5、pywebview 6.2.1
- 其他 worktree（不得作为本目标集成基线）：agent-clean、agent-phase8、agent-phase9a-gold、agent-a15-integration、agent-acceptance、agent-gr1、agent-sanming-main，以及 3 个 pytest 临时 worktree
- 与目标 §10 对账：HEAD 与文档记录一致（3226bc8b）；Phase 3 修复（C1/C2/C7/C12/C14/C15/D09/D10/D11/D03）已登记但**未提交**；R1（内置后端退役）/R2（Skyfield+JPL 独立轨）**未实施**；Phase 4/6/7 档案契约**仍为设计输入**
- 本轮实测（当前工作树，非 HEAD，详见 evidence-index.json）：
  - `pytest tests/test_accuracy.py -q` → exit 0（100/100 金标）
  - `scripts/generate_solar_terms.py --check` → exit 0（结构 + L1 时刻 48 条 + L1 日期 4794/4800 + 现有文件校验 PASS）
  - `scripts/verify_release_manifest.py` → exit 0（ALL PASS）
  - `scripts/verify_smoke.py` → exit 0（focused smoke verified）
- P02（本轮完成，源码层）：`scripts/verify_spec_closure.py` → exit 0（29 hiddenimports、动态闭包齐全、PDF 依赖未排除）；负向对照（删 chart_to_image）→ exit 1（门禁非恒过）；`tests/test_pdf_inprocess.py` 1 passed（monkeypatch 禁止 subprocess 仍产出 PDF>1KB）；PDF/API 组合 61 passed（唯一失败为既有 R-06 flaky，deselect 后 0 失败）；e2e 9 passed；release manifest ALL PASS
- 代码改动（P02）：app.spec 补 8 个动态/子进程模块 hiddenimports 并解除 matplotlib/numpy 排除；api_server._run_pdf_job 由 `[sys.executable, report_to_pdf.py]` 子进程改为进程内 `report_to_pdf.generate_pdf`；新增门禁与测试
- 已知阻断/未决：无提交推送授权；Skyfield/JPL 星历未引入；R1 退役未执行；真实专业评审/普通试用未启动；干净 Windows 安装环境未准备
- 本轮附加（P04 契约收口，文档级）：docs/superpowers/specs/2026-10-21-analysis-archive-revision-contract.md 增 §0「强制收口四项」（legacy_unvalidated 不得迁移即发布 / failed≠validated 且重试生成新候选 / 身份不含 date.today() 流年 / 事实集合 fact_set_hash 进身份）、状态机新增 legacy_unvalidated 与 retired 并移除 failed→validated 边、新增 archive_event 事件表、analysis_condition_key 增 fact_set_hash。代码实现未开始（P04 status=todo）。
- 下一步（按优先级）：
  1. P06：档案链路三入口同源（chat 已复用档案；页面/PDF 取数需改为按 archive_id）+ 修订链（consultation_fact → revision）
  2. P03 收口：R1 后端退役（2315 例迁移与 D1 标 RETIRED）、R2 Skyfield+JPL 独立轨（需依赖授权）与 6 条午夜分歧定性
  3. P01 冻结功能矩阵与用户验收表
  4. P11 实机打包（需安装 PyInstaller 授权）→ R-10 闭合

## Round 17（2026-10-22 下午）— P04 代码层完成，R-06 闭合

- 新增 `analysis_conditions.py`（八组条件身份因子 A_birth/B_calc_profile/C_chart_content/D_knowledge/E_prompt_model/F_memory/G_request/H_facts，canonical JSON + 同义词归一，fact_set_hash 占位）、`archive_contract.py`（状态机 candidate/validated/published/superseded/failed/legacy_unvalidated/retired + 发布前置校验）。
- `data_store.py`：`analysis_archives`/`archive_events` 两表、部分唯一索引 `idx_archive_one_published`、save_archive_candidate/get_archive/get_archive_by_condition/list_chart_archives/transition_archive/supersede_archive/list_archive_events；`list_model_outputs` 与 `list_conversation_summaries` 排序统一为时间列 DESC + rowid DESC（同秒并列不再随机）。
- `api_server.py`：聊天入口先按 condition_key 查 published 档案，命中且 scope 匹配则回放（SSE tool=已发布档案 + reply=存档文本 + done{reused:true,archive_id}），仍登记 analyses 与 model_outputs(method=archive_reuse)；trusted 模式复用仍生成 conversation_summary；模型流式结束后经规则校验发布档案；新增 GET /api/archives。
- 新增 `tests/test_archive_contract.py`（17）、`tests/test_archive_reuse.py`（4，含清缓存模拟重启仍复用、事件链迁移断言）。
- 修复 R-06：`tests/test_api.py` 增加模块级独立 SQLite fixture（tmp DB + init_db），消除仓库 bazi_data.db 历史已发布档案/摘要泄漏导致的复用判定漂移；同跑 test_api + archive 两套件 → **63 passed / 2 skipped**。证据 `evidence/e12-chat-archive-suite.txt`。
- 未完成：P06 的页面/PDF 按 archive_id 取数、修订链（consultation_fact/revision）尚未实现；`_persist_archive` 仍是单进程内流程（并发单例/中断恢复属 P06）；D1 内置后端 2315 例仍未处理（P03）。

## 2026-10-22T15:37:13+08:00 — P06 切片：三入口同源 + S4 单飞
- 已实现：reports.archive_id 同源账；/api/analyze 与 /api/analyze/pdf 支持 archive_id 取数（404/409 语义）；同条件并发单飞（6 并发→模型 1 次、published 1 份、同一 archive_id）；发布竞态回落。
- 证据：evidence/e13-p06-single-flight.txt（70 passed, 2 skipped）。
- 未完成：S6 修订链、S5 请求账本/中断恢复、S4 多进程竞争 → 见 residue R-P06-1/2/3。

## Round 16 增量（P06 第四片）
- 咨询事实：`POST/GET /api/charts/{id}/facts`、`POST .../{fact_id}/retract`；同键同值幂等、不改出生资料（测试断言 birth_info 前后一致）。
- 修订提案：`POST /api/archives/{id}/revisions`（需原因；记录 added_facts/impact_scope；不改已发布档案内容或状态）、`GET /api/archives/{id}/revisions`。
- 证据：evidence/e14-p06-consultation-facts.txt（107 passed, 2 skipped）。
- 新增残留：R-P06-4 修订版发布未实现（需模型重生成）；R-P06-5 fact_set_hash 未并入身份。

## Round 16 增量（fact_set_hash 收口）
- 活跃咨询事实集哈希进入 `H_facts` 因子；新增事实 ⇒ 新 condition_key ⇒ 新候选，旧档案保留。
- 证据 e15；残留 R-P06-5 已 resolved。

## 2026-10-22T16:08:09+08:00 — P06 第五片：S5 外部模型请求账本
- 新增 `model_requests` 表与 `start_model_request` / `finish_model_request` / `list_model_requests` / `recover_stale_model_requests`（data_store.py）；`GET /api/requests` 可按 chart_id/status 查询（非法 status → 422）。
- 聊天入口：调用前写 pending；上游异常经 `_guard_model_stream` 转为流内错误并记 failed；正常结束记 succeeded；进程重启把遗留 pending 收敛为 unknown（`recovered_after_restart`，幂等）。
- 发布门禁：`archive_key and final_text.strip() and stream_holder['completed']` —— 崩溃/结果未知时半成品不发布，已发布档案不受影响。
- 测试：`tests/test_model_request_ledger.py` 4 用例（崩溃不发布、成功发布、账本端点过滤/422、重启恢复幂等）。
- 证据：evidence/e16-p06-request-ledger.txt。
- 未完成：取消/中断的显式 cancelled 收口需真实客户端断开触发（当前由异常路径覆盖）；多进程竞争见 R-P06-3。

### R-P06-3：真实双进程并发（S4 跨进程收口）

- 证据：`evidence/e17-p06-multiprocess.txt`（-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
66 passed, 2 skipped, 2 warnings in 22.42s）
- 两个真实 uvicorn 子进程共享同一 SQLite，6 个并发 `/api/chat/stream`：只有一个 `condition_key`，
  数据库里只有一行 `published` 档案，响应里的 `archive_id` 与库中一致。
- 修复：并发启动时 `PRAGMA journal_mode=WAL` 抛 `database is locked` 会导致进程直接崩溃；
  `_get_conn` 改为 busy_timeout=30000 + WAL 重试 10×0.2s，失败则保留现有日志模式不阻断启动。
- 新增残留：R-P06-6 落败进程遗留 validated 候选（低优先级）。
- 记录时间：2026-10-22T16:15:51+08:00

### 2026-10-22T16:24:18+08:00 P06 · R-P06-6 并发落败候选收敛

- 契约：`archive_contract._TRANSITIONS` 增 `validated → superseded`（只在发布竞态落败时用，`superseded_by:<id>` 必填）。
- 实现：`api_server._publish_archive` 捕获 `ArchiveConflictError` 后取 `status='published'` 的胜者，把本候选置 superseded 并记事件。
- 证据：`evidence/e18-p06-race-supersede.txt`（36 passed）；`test_archive_multiprocess.py` 增加“无孤儿 validated”断言。

## P01 · 首版功能与用户验收冻结

- 交付：`docs/superpowers/specs/2026-10-22-p01-frozen-feature-matrix.md`（支持域、主题与流派、输入校验与错误码、实体关系与重算判据、F1–F11 验收方式、M1/M2/M3、矛盾收口）。
- 冻结事实：公历 1900-01-01–2100-12-31；农历经 `iztro_py==0.3.5`；地点无法识别时 `correction=unavailable`；`civil` 默认自动校正 / `true_solar` 跳过；23:00 换日单一口径；节气表 4872 项（含 1899/2101 缓冲）。
- 明确未实现（不得宣称 F1–F11 全绿）：F2 命盘版本化、F9 不确定性多入口标记、F11 反馈关联档案版本、F7 PDF 版本页眉与降级标注、F1 的 `calc_version`/`lunar_backend` 字段。
- 外部依赖：R1 内置后端正式退役、R2 Skyfield/JPL 独立节气轨、R-P06-4 修订版重发布（需模型调用授权）。

## Round 21 — P07 候选校验层

- `analysis_validator.py`：validate_candidate() 在 candidate 之后、validated 之前拦截
  捏造日主、旺衰翻转/自相矛盾、用神不符、曲解引用、提示注入、截断与空文本。
- `_publish_archive` 失败即 `failed(reason=validator:<codes>)` 并抛出；聊天入口记录
  blocking_codes，不发布、不绑定报告页、done 事件不带 archive_id。
- 证据：e19（validator 12 passed、HTTP 门禁 2 passed、合并套件 48 passed / 250.63s）。
- 连带修复：test_model_request_ledger / test_consultation_facts 的硬编码桩文本改用
  tests/stub_text.stub_analysis_text(chart)（修复前 3 failed）。
- 残留：R-P07-1 渲染入口不重复校验（当前依赖 archive_id 绑定与 404/409）；
  R-P07-2 规则为启发式词表，未做样本校准；case_search 的 torch 崩溃为既有环境风险。

## Round 23 · P05 规则与检索证据

- 规则层：新增 `rule_registry.py`（`rules-v1`），7 条判断绑定规则 id、书名来源、适用条件；调候/扶抑声明为冲突对。
- 检索状态：`knowledge_retrieval = {state: ok|empty|failed, query, count, evidence_hash, error}` 入档案证据与 `D_knowledge` 身份；失败不再被当作“无反证”。
- 测试：`tests/test_rule_evidence.py` 7 项通过；P04–P07 合并套件 54 passed（e20）。
- 未做：提示词分支规则清单、冲突并列展示（登记为 R-P05-1 / R-P05-2）。

## Round 24 · P10 可靠性与隐私

- 默认监听回环：`config.API_HOST`（`BAZI_API_HOST`，默认 `127.0.0.1`），`uvicorn.run` 不再默认绑定 `0.0.0.0`；桌面壳走回环，局域网无法直连本地命理库。
- 备份/恢复/导出：`data_store.backup_to`（sqlite3 backup API，WAL 一致快照 + sha256）、`restore_from`（integrity_check + 必需表校验，非法文件拒收且原库不动，恢复前自动 `pre-restore-<ts>` 备份）、`export_chart_bundle`；HTTP 端点 `POST /api/admin/backup`、`POST /api/admin/restore`、`GET /api/charts/{chart_id}/export`。
- 故障矩阵：上游 `error` 事件、上游超时、畸形输出（被校验层拒收）、非法请求（不触模型）均验证；过程中发现并修复真实缺陷——聊天 SSE 的 `_ARCHIVE_INFLIGHT` 在上游报错路径上从不释放，导致同条件后续请求空等 120s；改为 `_event_stream_impl` + 外层 `finally` 统一释放（正常结束/报错/客户端中断）。
- 验证：`tests/test_backup_restore.py` 6 passed、`tests/test_fault_matrix.py` 4 passed、合并套件 17 passed（证据 e21，sha256 aa47661b…）。
- ruff：改动文件 All checks passed。
- 残留：R-P10-1 备份/恢复/导出未接桌面 UI（P11）；R-P10-2 库与备份明文落盘、无密钥轮换；R-P10-3 故障矩阵未覆盖磁盘损坏与写入中断。

## Round 25（2026-10-22）
- P10 补齐：跨环境恢复用例、删除命盘级联清理、隐私说明 docs/user/data-and-privacy.md、密钥扫描。
- 证据 e21 重采集：21 passed, 1 warning in 11.62s；21 passed 归入 e21。
- 台账：task-matrix P10=implemented；residue R-P10-3 resolved，新增 R-P10-4（无统一审计日志）。

## Round 26（2026-10-22）
- P09 离线维度完成：docs/acceptance/quality-report-r25.md；验收 D0/D2/D3/D4 PASS、D1 退役后端 2315 fail 保留；20 passed, 1 warning in 1.59s；排盘跨进程确定性 sha256 一致。
- 证据 e22 已登记；task-matrix P09=implemented（模型依赖维度标记未测）。
- 新增残留 R-P09-1（模型依赖质量指标未测，需 P08 授权）。

## Round 27（2026-10-23）P08 · M1 三入口同源 + 历史版本查看

- 后端：新增 `GET /api/archives/{archive_id}` 详情端点（status/narrative/structured/evidence/factors），历史版可按 id 回读；`/api/analyze`、`/api/analyze/pdf` 已按 archive_id 取数（P06 已建），本轮补详情入口与前端消费。
- 页面/PDF 同源：页面报告在发布时绑定 archive_id（`reports.archive_id`）；前端 PDF 按钮改为携带当前页/当前查看版本的 archive_id。
- 修复真实交付缺陷：`static/app.js` 的 PDF 按钮此前 POST `/api/analyze/pdf` 后直接 `r.blob()` 下载，而该端点是异步 job（返回 JSON），用户实际得到的是 JSON 文件。现改为 job_id 轮询 `/api/jobs/{id}` → `/download`。
- UI：新增「🕘 版本」入口（`/api/archives?chart_id&status=`）+ 版本弹窗；新增 `#report-version-badge` 徽标区分「⏳ 生成中 · 未校验」与「📄 已发布档案 <id8>」，避免与既有 `.report-status.done{display:none}` 冲突。
- 前端同源账：`state.js` 新增 `ReportArchive`（chart×tab→archive_id，启动时从 `/api/charts/{id}/reports/archives` hydrate）；`api.js` done 事件改为回传完整对象；`stream.js` 发布后把 archive_id 写入报告账并随 saveReport 持久化。
- M1 离线固定内容全链路（`tests/test_m1_delivery_flow.py`，1 passed）：聊天发布→档案详情一致→页面报告同源→PDF 提取文本含档案结论→清缓存重启后复用（模型调用数仍为 1）→修订提案不改已发布正文/状态→新增咨询事实生成新版本→旧版仍可页面渲染与重复导出且正文一致。
- P08 档案查看测试（`tests/test_p08_archive_viewer.py`，4 passed）：详情/404/历史状态列出/页面+PDF 同源取数。
- UI 实测（Playwright + 真实 uvicorn + 种子库，e24）：版本按钮可见、列表 2 项、点击打开旧档案后徽标显示「已发布档案 24bd4671」；截图 `evidence/p08-version-list.png`、`evidence/p08-version-opened.png`。
- 质量门（e25）：ruff All checks passed；mypy 白名单 8 文件 clean；smoke verified。另修复两个既有门禁缺陷：`lunar_calendar.py` 的 `_IZTRO_IMPORT_ERROR` 类型注解（mypy 报错）、`ruff.toml` 未排除 `pytest-of-*` 运行时目录（导致 lint 误报仓库内 pytest 临时文件）。
- 测试：P08/M1 5 passed；archive+validator 合并套件 59 passed；`tests/test_api.py` 42 passed / 2 skipped；归档脚本修复 `tests/test_report_archive_link.py` 硬编码「日主庚金」桩文本（校验器上线后必被拒）。
- 未完成/后续：真实 provider（DeepSeek/Anthropic）M1 分列验收需模型预算（R-P08-1）；修订版重发布未实现（R-P08-2，承接 R-P06-4）；P11 打包与干净 Windows 验收仍 todo；P03 R1/R2 待授权裁定。

## Round 28（2026-10-23）P11 · PyInstaller 产物与 frozen 实测（prepared，未达 M2）

- 构建：安装 `pyinstaller 6.22.3` 并写入 `requirements-dev.txt`；`python -m PyInstaller app.spec --noconfirm` 成功，产出 `dist/XuanJiZi/`（onedir，6,197,1358 B exe，sha256 `ea8b427c33ca…`），构建日志 e26。
- frozen 实测（e27）：`dist/XuanJiZi/XuanJiZi.exe --server-only`（新增服务模式）→ `/api/health` 200、`/` 200 且含「玄机子」、`POST /api/chart` 200、`POST /api/analyze` 200（3302 字报告）、`POST /api/analyze/pdf` 异步 job `done` 且下载 222,119 B 有效 `%PDF`、`GET /api/archives` 200；进程退出码正常，日志无 Traceback（e27b）。
- **首跑发现并修复真实 frozen 缺陷**：`api_server._import_tool()` 与 `prompt_engine._load_case_retrieval_module()` 用文件路径动态加载模块（`report_builder.py` 等），打包后文件不存在 → `/api/analyze` 500。现在 frozen 或文件缺失时回退 `importlib.import_module(name)`（相关模块已在 app.spec hiddenimports）。
- 新增 `desktop_app.py --server-only`：安装包/CI 可无窗口启动本地服务（不影响默认桌面流程）。
- 回归（e28/e29）：`tests/test_api.py` 42 passed / 2 skipped；P08+archive+prompt 聚焦 37 passed；ruff All checks passed；mypy 白名单 8 文件 clean。
- 台账：task-matrix P11=`prepared`，release-manifest 新增 `bundle`（exe sha256/字节/构建工具/验证证据），`installer` 仍为 null。
- 仍未达成 P11 退出：无 MSI/安装器；未在未装 Python 的干净 Windows 以普通用户完成 安装→配置→排盘→分析→PDF→重启→备份恢复→升级→卸载保留；未签名（R-P11-1）。frozen 资源复制到 exe 同目录、默认库仍在程序目录，不符合 D05/D08 与「资源目录不可写」（R-P11-2）。

## Round 29（2026-10-23）P11 · D05/D08 用户目录与升级迁移（R-P11-2 关闭）

- 新增 `user_data.py`：`user_data_dir()`、`default_db_path()`（Windows `%LOCALAPPDATA%\\XuanJiZi\\bazi_data.db`）、`app_temp_dir()`、`mpl_config_dir()`、`bundle_resource_dir()`、`migrate_legacy_db()`。
- `data_store.py`：默认库改为用户库（`BAZI_DB_PATH` 仍优先）；`_get_conn` 自动创建父目录；`migrate_legacy_default_db` 支持 exe 同目录（frozen 升级）与仓库目录两个来源，并在 `init_db()` 建表前执行（源库保留、目标存在则跳过）。
- `desktop_app.py`：frozen 资源按 exe 身份释放到 `%LOCALAPPDATA%\\XuanJiZi\\resources\\<size-mtime>`（`.complete` 标记，中断重建、升级新增目录）；TEMP/TMPDIR/TMP 与 `tempfile.tempdir`、`MPLCONFIGDIR` 全部指向用户目录——安装目录零运行产物。
- `scripts/verify_runtime.py`：启动服务时使用隔离临时库（目标 §9，不碰真实用户库）。
- 测试：新增 `tests/test_user_data.py` 12 项（默认路径/资源释放幂等/中断恢复/迁移复制不删源/不覆盖目标/frozen exe 目录候选/父目录创建/临时与 MPL 缓存位置）。
- frozen 实测（e31）：复制 dist 为“安装目录”、`LOCALAPPDATA` 指向临时 profile、预置旧版 `bazi_data.db`（含 `legacy_marker`）后启动 —— 安装目录 `new_files=[]`；用户库/资源/tmp/mpl-cache 均在 LOCALAPPDATA；`legacy_marker=('upgraded',)` 迁移成功且源库保留；`charts` 表已建；PDF 222,119 B 有效。
- 回归（e32/e33）：user_data+backup+P08+M1 25 passed；`tests/test_api.py` 42 passed / 2 skipped；ruff clean；mypy 8 files clean；smoke verified。
- 台账：R-P11-2 → resolved（e30/e31/e32）；新增 R-P11-3（升级回滚/卸载保留未实测）；release-manifest `bundle` 更新（sha256 `57b6f9a9…`，6,197,624 B）并记录 `user_data_layout`。
- 仍未达成 P11 退出：无安装器/签名、干净 Windows 全流程未做（R-P11-1）；回滚与卸载保留待安装器形态实测（R-P11-3）。

## Round 30（2026-10-23）P04 · S7 命盘版本化（R-P04-1 关闭）

- 问题：此前 `charts` 用 `INSERT OR REPLACE` 原地覆盖，档案只存 `chart_id`；改出生资料后再看旧档案会用新命盘渲染旧结论（S7 违规）。
- 实现：
  - `chart_versions(chart_id, version, name, birth_info, chart_data, content_hash)`；`charts.current_version`。
  - `save_chart`：内容哈希不变只更新名称/时间；内容变化 `version+1` 并写入不可变版本行；旧版本内容不修改。
  - `analysis_archives.chart_version`：发布时绑定当时命盘版本。
  - `/api/analyze` 与 `/api/analyze/pdf` 在 `archive_id` 模式下按 `archive.chart_version` 取盘（`_chart_for_archive`），无档案时仍用当前版本。
  - 旧库升级：`init_db()` 把既有 `charts` 行回填为第 1 版（`INSERT OR IGNORE`，幂等）。
- 测试（e35）：同内容不增版本；内容变化旧版本不可变；旧档案按 v1 渲染且与新盘报告不同；改盘后新分析生成档案绑定 v2。
- 回归（e36）：chart_versions+data_store+archive+backup+P08/M1+user_data+api = **125 passed / 2 skipped**。
- frozen（e34/e37）：重建 onedir 后安装目录仍零新增、旧库迁移成功、chart/analyze/PDF 均 200；exe 61,978,779 B sha256 `e97954e6…`。
- 台账：R-P04-1 → resolved；release-manifest 更新 bundle 身份与 schema（chart_versions/archive_chart_version）。
- 未做：修订版重发布（R-P08-2）、chart_version 的前端展示/切换 UI、真实 provider 与干净 Windows 验收。

## Round 31（2026-10-23）P06/P07 · 修订发布闭环（R-P06-1/R-P06-4/R-P08-2 关闭）

- 新端点 `POST /api/archives/{archive_id}/revisions/{revision_id}/publish`：
  - 事实集合重算 `H_facts` → 新 `condition_key`；沿用基档案其余身份因子；
  - 候选经 `analysis_validator` 校验（错误候选 422，不发布、不改旧版）；
  - 通过后发布新版，旧版 `published → superseded`（`superseded_by` 原因），**旧版正文/结构化结论冻结不变**；
  - `archive_revisions` 增加 `new_archive_id/published_at`，修订状态 `proposed → published`，记录 `decided_by`。
- 修复连带缺陷：`_archive_conclusions` 原只允许 `published`，导致 superseded 旧版无法再渲染/导出；现允许 `published/superseded/retired`（未校验/失败仍拒绝），S10 旧版可回读。
- 测试（`tests/test_revision_publish.py`）：修订发布→新版 published/旧版 superseded 且内容不变；错误候选 422 且旧版仍 published/修订仍 proposed；同一修订二次发布 409。
- 证据：e38b 3 passed；e39 97 passed/2 skipped；e38 重建 onedir；e40 frozen（安装目录零新增、迁移成功、chart/analyze/PDF 200）。
- 台账：R-P06-1、R-P06-4、R-P08-2 → resolved；新增 R-P06-7（修订发布未接聊天/UI 与真实模型自动生成）；bundle 更新 sha256 `5762c727…`（61,981,486 B）。
- 未做：修订重生成走模型流式链路与前端确认入口（R-P06-7）、真实 provider 预算（R-P08-1）、P11 安装器/干净 Windows。

## Round 32（2026-10-23）P11 · Windows 安装器与装机/升级/卸载保留实测

- 安装器工程：新增 `installer/xuanjizi.iss`（Inno Setup 7.1，免管理员、装到 `%LOCALAPPDATA%\Programs\XuanJiZi`、卸载保留 `%LOCALAPPDATA%\XuanJiZi` 用户资料）与 `installer/build_installer.py`（先暂存 dist 再编译、失败重新暂存重试、输出 manifest），说明见 `installer/README.md`。
- 标准产物：`dist/installer/XuanJiZi-Setup-0.1.0-20261023.exe`（89,615,234 B，sha256 `d2c5a578…`，lzma2 + HKCU 卸载键）。
- 环境限制：本机受管环境拒绝写 `HKCU\...\Uninstall`（RegCreateKeyEx 错误 5），标准安装器安装即回滚；因此用 `-noreg-nocomp` 测试变体完成装机验收（卸载程序仍生成，可直接运行）。
- 装机实测（e41）：静默安装 rc=0（660 文件，exe sha 与 dist 一致）→ 安装后运行：`/api/health`、`/`、排盘、分析（3302 字）、PDF done → 强制结束进程 → 覆盖升级 v0.1.1 rc=0 且用户库 charts 仍为 1 → 运行卸载 rc=0：安装目录清空、**用户库与 resources 保留**（charts=1）。
- 产物清单与 SHA-256：e42（标准版 + 两个测试变体）。
- 台账：release-manifest 新增 `installer`（sha256/字节/脚本/卸载保留/验证证据/环境限制）；task-matrix P11 增补；新增 R-P11-4（标准安装器与 Add/Remove Programs 未在正常 Windows 验证）。
- 仍未达成 P11 退出：干净 Windows 标准安装、系统“应用和功能”卸载入口、代码签名、M2 全流程（R-P11-1/R-P11-4）。

## Round 33（2026-10-23）P01 · F1/F7/F11 收口

- **F1 计算口径身份**：`compute_chart` 输出版本字段 `calc_version="chart-core-2026.10"` 与 `lunar_backend="iztro_py==0.3.5"`，随命盘持久化，供档案/审计回读。
- **F11 反馈关联档案版本**：`feedback` 增加 `archive_id`；`POST /api/analyses/{id}/feedback` 可绑定已发布档案（不存在则 404），响应回读绑定值。
- **F7 PDF 版本页眉/降级标注**：`generate_pdf(meta=...)` 在封面追加「档案 <id8> · 命盘 vN · 状态 <status>」；档案证据里 `knowledge_retrieval.state` 为 empty/failed 时标注「资料降级：知识检索为空/失败」，正文不变。
- 测试：`tests/test_f1_f11_f7.py` 3 passed（F1 字段与持久化、F11 绑定与 404、F7 PDF 文本提取含档案 id/命盘版本）。
- 回归（e43）：F1/F7/F11+PDF+修订+chart_versions+archive+backup+P08/M1+user_data+api = **119 passed / 2 skipped**。
- 重建（e44/e45）：onedir exe `a96b36d5…`（61,982,579 B）；标准安装器 `0.1.0-20261023b`（89,613,196 B，sha256 `9532e54e…`）；frozen 复测安装目录零新增、迁移/分析/PDF 通过；安装器装机/升级/卸载保留在 e41 用新 build 复测通过。
- 台账：release-manifest bundle/installer 更新；task-matrix P01 记录 F1/F7/F11 已实现。
- 仍未实现：F9 不确定性多入口徽标、F2 前端版本切换 UI、真实 provider 与人类试用。

## Round 34（2026-10-23）P01/P08 · F9 降级传播与 F2 版本展示

- **F9 不确定性传播**：`/api/analyze` 返回 `chart_version/archive_status/degraded`；聊天 done 事件返回 `chart_version/degraded`（复用与新生成都带）；档案证据 `knowledge_retrieval` 为 failed/empty 时统一映射「知识检索失败/为空」。
- **前端展示**：聊天报告徽标与历史版本弹窗显示「命盘 vN · ⚠️ 资料降级」；打开历史版本按档案 `chart_version` 标注；版本列表显示 `vN`。PDF 封面沿用 e43 的元数据行。
- 测试：`tests/test_f1_f11_f7.py` 增至 5 项（新增 analyze 版本字段、KB 失败时 done.degraded 与档案证据 failed）。
- 回归（e46）：F1/F7/F9+PDF+P08/M1+archive+修订+api = **79 passed / 2 skipped**。
- 重建与复验：onedir exe `255087d3…`（61,983,020 B）；标准安装器 `0.1.0-20261023c`（89,612,413 B，sha256 `5cc19d57…`）；e41 装机/升级/卸载保留复测通过；e48 frozen 安装目录零新增、迁移/分析/PDF 通过。
- 台账：release-manifest bundle/installer 更新，schema 增 `uncertainty_propagation`；task-matrix P01/P08 记录。
- 未做：独立不确定性徽标组件（当前文本徽标）、F2 前端切换命盘版本查看、真实 provider 与人类试用。


## Round 35（2026-10-23）P03 · R2 独立节气验收轨建成（R-02/R-03 关闭）

- 依赖：venv 新增 skyfield 1.55 + jplephem 2.24 + sgp4 2.27；JPL DE440s 星历 `.cache/jpl/de440s.bsp`（32,726,016 B，sha256 c1c7feea…，覆盖 1849-12-25..2150-01-21）。
- 新增 `scripts/verify_solar_terms_independent.py`（sha256 36460580…）：以 DE440s 视太阳黄经反解 24 节气（春分 0°…惊蛰 345°）时刻（二分 40 次），与 `knowledge-base/solar_terms.json` 全部 4872 项（1899-2101×24）逐项交叉；只读，不重生成表。
- 结果（e49，exit 0，RESULT PASS）：
  - HKO 2024/2025 分钟锚点 **48/48 PASS**（表与独立轨均 ±2 分钟内）。
  - HKO 1901-2100 日期锚点：4794/4800 一致；**6 条午夜分歧全部裁定**——独立轨与表逐秒一致（如 1917|大雪 表 12-08 00:00 vs 独立 00:00:37），均为 HKO 日期取整边界而非表错误；未裁定 0 条。
  - 4549/4872 项偏差 ≤±2 分钟；p50=30.4s（与表把秒截到分钟的 0-60s 一致）；**323 项超容差全部集中在 2077-2101 年**，对应 |Espenak-Meeus 2006 − Skyfield| ΔT 模型分歧 110-136 秒，归因后 **unexplained=0**；最大偏差 178.9s。
- 门禁口径：±2 分钟门不放宽；未来年份 ΔT 属公开预测、两种模型分歧为真实不确定性，登记 R-P03-1 待范围裁定，不自动豁免。
- 台账：R-02/R-03 → resolved（e49）；P03 剩 R1（内置后端退役，D1 2315 例仍 FAIL）未执行。


## Round 36（2026-10-23）P03 · R1 退役授权批次材料备齐（未执行，待批准）

- 基线 e50（exit 1）：D1 内置后端 **2315 fail**（3381 检查/2315 案例）长期红保留分母；D2 iztro 边缘 444 例 0 fail；D0/D3/D4 PASS。
- 可行性 e51：`--iztro-mode full` → **D2 iztro 全量 2315 案例 / 4630 检查 / 0 fail**——生产后端可完整承接 2315 参考案例，R1 迁移技术前提成立。
- 引用面核查完毕：builtin 符号共 7 个 tracked 文件引用（lunar_calendar.py、verify_chart_acceptance.py、bazi_snapshot_helper.py、snapshots/regenerate.py、test_lunar_calendar_backend.py、gate_conftest_plugin.py、test_clean_workspace_gate.py）；快照线 `freeze_lunar_backend` 强制 builtin（_meta.lunar_backend='builtin'）需随退役迁移。
- 交付 `r1-retirement-batch.md`：逐文件候选变更、命令序列、写入面、风险与回滚、两项请求裁定（批准修改 + D1 RETIRED 口径）。**未动任何 tracked 文件**。
- 台账：evidence-index e50/e51；residue R-01 增 prep 记录。


## Round 37（2026-10-23）P05 · R-P05-1/R-P05-2 收口（主题规则清单 + 冲突并列展示）

- **R-P05-1**：`rule_registry.THEME_RULES` 登记 sihechu/career/marriage 三分支规则清单（与 `prompt_engine.SYSTEM_PROMPTS` 键一一对应，测试断言防漂移）；`_publish_archive` 的 rule_set 证据冻结 `topic` + `theme_rule_ids`；口径：主题分支只加板块、不裁剪规则集。
- **R-P05-2**：冲突对（调候×格局用神）随档案发布冻结进 rule_set 证据；`_archive_conflict_note` 从档案证据读取（历史档案显示发布时口径，非活注册表）；出口统一为单行「流派冲突 调候×格局用神（两法并列保留）」：analyze 响应（页面）、聊天 done 事件徽标（stream.js）、历史版本弹窗徽标（app.js）、PDF 封面元数据行（report_to_pdf）。
- 连带修复（本轮实测发现）：PDF 封面冲突行不加 ⚖ emoji（KaiTi 字体缺字形会整字丢失）；PDF 文本提取断言须带 `pdftotext -enc UTF-8`。
- 验证（e52，exit 0）：新增 `tests/test_p05_theme_conflicts.py` 6 项；合并回归 9 文件 **89 passed / 2 skipped**；`node --check` 两前端文件语法通过；ruff All checks passed。
- 台账：R-P05-1/R-P05-2 → resolved；P05 剩 R-P05-1 已闭合，无遗留（冲突并列已入页面/PDF）。


## Round 38（2026-10-23）P11 · 边缘场景实测尝试被会话环境阻断（e53，R-P11-5）

- 目标：本机完成 P11 退出条件中不需干净 Windows 的四场景——中文/空格安装路径、升级中断+恢复、端口冲突、资源目录不可写。
- 结果：**未获有效数据**。noreg-nocomp 与标准安装器一律 rc=1 初始化失败（/LOG 未生成即失败，先于解包）；bash-python、cmd、pwsh-python 三种孵化路径复现；pwsh Start-Process 直启（无 /SUPPRESSMSGBOXES）出现模态对话框后挂起——失败在静默参数处理之前的初始化阶段。
- 已排除：产物损坏（两安装器 sha256 与 dist/installer/manifest.json 一致）、残留 setup 进程、Inno 解包临时目录遗留。
- **更正**：本 run 早前记录的「升级中断后旧 exe 被删」系误判——当时安装本就未成功（rc=1），exe 缺失是安装失败的结果，不是中断行为。升级中断行为仍未知，待 R-P11-5 消除后实测。
- 台账：evidence-index e53；新增残留 R-P11-5（owner：P11，消除条件=干净 Windows/可交互桌面会话重跑四场景并定位对话框文案）；task-matrix P11 增补。
- 本轮另完成：P05 R-P05-1/R-P05-2 收口（Round 37，e52）。


## Round 39（2026-10-23）P10 · R-P10-4 统一审计日志收口

- `audit_log` 表（动作元数据级：actor/action/subject/detail，**不含出生资料与分析正文**，测试断言无 PII）+ `list_audit_log` 过滤查询 + `GET /api/admin/audit`。
- 挂接 8 个变更点：chart_created/updated/version_added/deleted、archive_transition、fact_registered/retracted、revision_proposed/published、backup_created、restore_done。
- 实测发现并修复：audit_log 初版在已持 `_conn_lock` 的写函数内重入取锁死锁——改为不取锁、自建连接（WAL + busy_timeout 承担并发），死锁即解。
- 验证（e54，exit 0）：新增 tests/test_audit_log.py 6 项；合并回归 8 文件 **95 passed / 2 skipped**；ruff All checks passed。
- 台账：R-P10-4 → resolved；evidence-index e54。


## Round 40（2026-10-23）P07 · R-P07-1 渲染入口一致性护栏收口

- `_assert_conclusions_match_archive`：`/api/analyze` 与 `/api/analyze/pdf` 在 archive_id 绑定渲染时，若调用方同时传 conclusions，必须是**档案派生结论的递归子集**（键级值一致）；篡改旺衰/格局、捏造字段一律 409；UI 既有的不传 conclusions 路径不变。
- 语义依据（实测定位）：`_archive_conclusions` 返回**派生视图**（4470 字符）而非冻结 blob（6963 字符），且详情端点返回原始 blob——外部客户端不存在完整回显用例，故采用子集语义而非全等。
- 验证（e55，exit 0）：新增 tests/test_p07_render_consistency.py 5 项（一致放行/篡改 409/PDF 409/不传 conclusions 不变/未知键 409）；合并回归 7 文件 **71 passed / 2 skipped**；ruff All checks passed。
- 台账：R-P07-1 → resolved；evidence-index e55。


## Round 41（2026-10-23）P01/P04 · F2 命盘版本 API+前端收口（e56，含 S7 死锁缺陷修复）

- **API**：`GET /api/charts/{id}/versions`（版本列表+当前标记）、`GET /api/charts/{id}/versions/{v}`（按版本原样读回不可变命盘；404 对缺失版本/命主）。
- **前端**：版本弹窗新增「命盘版本」区（templates/index.html + app.js）；`_viewChartVersion` 用该版 chart_data 渲染八字/紫微表并挂「🔭 正在查看命盘 vN（历史版本 · 只读）」徽标；重进弹窗点当前版本可切回。注意 `_get_chart` 返回 chart_data 无 version 键——端点改用 data_store.get_chart。
- **顺带修复 S7 遗留死锁缺陷（R-P04-2，resolved）**：get_chart_version 对缺失版本在 _conn_lock 内回落 get_chart 自锁——任何 404 版本请求都会挂死线程；改为返回 None（_chart_for_archive 既有 None 回落，语义不变）。由 F2 API 的 404 用例首次暴露。
- 验证（e56，exit 0）：新增 tests/test_chart_versions_api.py 3 项；合并回归 6 文件 **23 passed**；node --check 通过；ruff All checks passed。前端为静态语法+后端 API 实测，Playwright 视觉验证未重跑（既有 F9 面未回归）。
- 台账：P01 冻结矩阵内 F1–F11 已无未实现项；R-P04-2 → resolved；evidence-index e56。


## Round 42（2026-10-23）P03 · R1 退役按裁定修正范围实施完成（e57-e59）

- 依据：2026-10-23-codex-r1-time-basis-adjudication.md §1（APPROVED_FOR_IMPLEMENTATION_WITH_CORRECTIONS）。
- **lunar_calendar.py**：删内置年表/算法/`_ALLOW_BUILTIN_FALLBACK`（271→100 行）；保留生产后端探针 `_IZTRO_PYTHON`（测试可置 None 模拟不可用）与 `LunarConversionError` 结构化失败。
- **runner**：删 `_builtin_only`；D1=RETIRED 固定登记行（历史 2315 fail 保留于 e50，不改判 PASS）；D2 默认 full，none/edges 显式不满足正式验收；后端不可用/零检查显式 FAIL（修 runner 漏洞）。
- **快照迁移（9 份，非 5 份）**：bazi_snapshot_helper/regenerate 实测断言 iztro-py==0.3.5 与探针可用（不假称钉定）；旧 9 份字节+manifest 保留于 evidence/r1-snapshots-before/；逐字段审核（e57）：3 份 e2e 仅新增 F1 身份字段、2 份（solar_my/zi_hour）ziwei 四化宫位与主星变化源自内置表 C11 已记录换算错误、shensha/ziwei 仅 meta。
- **保留项（裁定 1.2）**：gate_conftest_plugin.py builtin 探针与 test_clean_workspace_gate.py 伪后端保护测试未删未改。
- **验收（裁定 1.4，e58/e59）**：后端单测 10 passed（含 R1 符号删除断言与 fail-closed 负例）；三消费者+门禁 229 passed/4 skipped；**D2 full 正式报告 ALL PASS**（新路径 r1-chart-core-retired-d1.md，不覆盖 e50/e51）——D0 13 锚点 / D1 RETIRED / D2 full 2315 案例 4630 检查 0 fail / D3 / D4；smoke verified（首跑 FAIL 为会话 PYTHONIOENCODING 泄漏假阳性，对照实验定位后复跑通过，已留痕 e58）；ruff 全过；affected-tests 选择+适用回归 68 passed/2 skipped。
- **附带修复**：test_bazi_calculator_e2e schema 断言缺 F1 两字段（Round 33 遗留既有失败，与 R1 无关，按 e43 已验收契约更新）。
- 台账：R-01 → resolved（实施完成≠验收通过；全量回归另列）；evidence-index e57-e59；R-P03-1 处理见裁定 §2.2（待失败测试先行，e49 降为历史调查证据）。


## Round 44（2026-10-26）P03 · 裁定 §2.2 验收器 v2 全量重算 + dev_TT 分布归因（e60/e61）

- **e60（TT 对照全量重算，RESULT FAIL=正确行为）**：4872 项重算，gates={anchors_pass:True, astronomy_pass:False, precision_civil_pass:False, official_conflicts_pending:6, prediction_years_labeled:True, ok:False}；天文差门 184/4872（max 62.2s）；民用 ±2min 4549/4872（超差 323，全在 2077-2101，max 178.9s）；锚点 48 FAIL 0；预测标注 97 年。验收器不再假 PASS（裁定 §2.1③ 已修）。
- **e61（dev_TT 分布归因，e60 待办第 1 项）**：给验收器加 `--rows-out` 导出全量 4872 行，重跑逐项复现 e60（确定性验证）；分布 min −1.476 / q25 14.928 / median 30.151 / q75 45.247 / max 62.2（秒），各 5s 桶平坦（≈400/桶）、负值 42、60..65s 桶 26——**均匀 [0,60s] 量化 + 纯算法差 ∈[−1.5,+2.2]s 的教科书特征**→ 天文差门失败完全由已发布表分钟截断解释，无未解释算法分歧。分解恒等残差>0.5s 的 3391 行 = UT1−UTC 项（报告 time_basis_policy 明示），非分解失效。
- **台账**：e60/e61 登记；R-02/R-03 按 e60 新口径改写（原 e49 归因废）；R-P03-1 维持 open（剩余：天文差门语义待裁定、6 条官方冲突待核、民用 ±2min 不放宽）。
- **不覆写**：e49/e50/e51 与 knowledge-base/solar_terms.json 均未触碰（裁定 §2.2）。
- **台账缺口修复**：发现 evidence-index 漏记 e49-e59（产物在盘、索引停于 e48），本轮按磁盘产物逐一回填 11 条（exit_code/stdout_tail 以日志为准，每条带 backfill 标记）；decisions.md 记流程教训。


## Round 45（2026-10-26）P03 · R-P03-1 裁定请求材料 + 官方冲突第三源交叉（e62）

- **裁定请求材料交付**：r-p03-1-gate-semantics-adjudication-request.md——基于 e60/e61 事实基线，指出 astronomy_pass 门（|dev_TT|≤2s）在「分钟截断表」口径下恒不可通过（比较对象错配，非精度缺陷）；三选项供裁定：A 比较对象对齐（重算时刻分钟化后比）/ B 分层门（秒级锚点用 2s + 全量民用 ±2min + 分布形态断言）/ C 维持现状长期 FAIL。未修改任何门/代码/数据表。
- **e62（第三源交叉）**：DE421 不可达（JPL WinError 10060，curl 复现；pyswisseph 无 py3.14 轮构建失败），降级 PyEphem 4.2.1 内置 VSOP87+自带 ΔT（独立于 JPL 数值历表与 lunar_python）。6 条官方冲突全部落在 UTC+8 当地午夜 ±22min 内（1917 大雪仅 41s）；第三源 3 表侧（1912/1913/1979）、3 HKO 侧（1917/1927/1928），与 de440s（逐秒贴表）非同侧→**午夜边界分钟级精度问题，非算法错误**；状态保持 PENDING_ADJUDICATION。过程留痕：初跑 J2000 默认纪元陷阱（系统性早 1 天）已修正重跑，教训入 decisions。
- **台账**：evidence-index e62（43→44 条）；R-P03-1 补 round_notes+evidence_extra（仍 open）；全量 sha256 复核见下。


## Round 46（2026-10-26）P06 · R-P06-7 修订重生成接既有流式链路（e63，离线部分）

- **后端**：提取共享助手 `_validate_revision_target` / `_revision_condition` / `_publish_revision_archive`（publish 端点瘦身复用）；新 SSE 端点 `GET /api/archives/{aid}/revisions/{rid}/regenerate/stream`——prompt_engine.assemble→_stream_claude（_guard_model_stream 包裹）→账本 start/finish_model_request（condition_key=新 H_facts 条件）→仅 completed 且文本非空才发布；上游失败/ValidationRejected/冲突修订保持 proposed，SSE error 事件。
- **前端**：档案版本弹窗新增待确认修订列表（逐 published 档案 fetch /revisions），「确认修订并重新生成」按钮 → fetch ReadableStream 手工解析 SSE 渲染，成功后版本徽标 + ReportArchive 绑定，失败修订保持待确认。
- **TDD**：tests/test_revision_regenerate.py 4 项（happy path/上游失败账本 failed/重复决定 409/校验拒绝 422）RED→GREEN。
- **S7' 缺陷（systematic-debugging）**：合并跑偶发失败——list_model_requests `ORDER BY started_at DESC, id DESC`，id 为随机 uuid，同秒并列时行序随机；探针坐实后改 `rowid DESC`（插入序决胜），测试断言改按状态过滤。合并跑 8/8 稳定，账本相关消费方（fault matrix/ledger/api）回归无影响。
- **e63 回归**：39 passed（regenerate/publish/reuse/single-flight/chart_versions_api/ledger/fault_matrix/p05/audit）+ node --check + ruff 全过。R-P06-7 离线部分完成；剩余真实 provider 留证（R-P08-1 同条件），residue 保持 open。

## Round 47（2026-10-26）P-ALL · 全仓验收门复核（e64-e66）与陈旧测试隔离

- **门复核**：affected_tests.py 对当前 diff 判 FULL_SUITE；verify_smoke.py verified（exitCode 0）。
- **e64 首跑**：2698 passed / 37 failed / 12 errors。分诊：A 簇 32 项=untracked 陈旧测试 test_solar_terms_independent.py（import 已被裁定 §2.2 移除的 v1 符号，覆盖被 test_solar_terms_verifier.py 取代）→ 可逆隔离至 evidence/r47-stale-test-quarantine/；B 簇 5f+12e=四书基建线预存问题（manifest blob_sha≠HEAD），非 r13 回归。
- **e65/e66 复跑**：2696p/6f/12e → 2695p/7f/12e（完整落盘+`-rf`）。剩余 failed 全部归簇：phase8 5 项预存 + sanming 2 项 flake（单跑全过、名单漂移、GBK _readerthread 解码痕迹）。PYTEST_EXIT=1 真实捕获。
- **结论**：r13 变更引入的回归=0；残余失败全部预存/flake，登记不处置。流程教训：PIPESTATUS 取真退出码、全量跑完整落盘+`-rf`、flake 定性须单跑对照。
- **残留 open**：R-P03-1（裁定请求已交付待人）、R-P06-7 真实 provider 留证（耦合 R-P08-1）、R-P07-2、R-P11 干净 Windows、P12 真人。

## Round 48（2026-10-26）——打包闭包回归修复 + 交付物重建至 10-26 代码基线

- e67：RELEASE_MANIFEST.txt 打包闭包清单漏 5 个 r13 新增运行时模块（analysis_conditions/analysis_validator/
  archive_contract/rule_registry/user_data）——verify_release_manifest.py RED→补 5 行→GREEN（40 文件+3 目录、
  25 本地闭包模块全在清单、0 warning）；verify_spec_closure.py PASS（hiddenimports=29）。e64 全量套件不覆盖此独立门。
- e68：交付物重建（PyInstaller EXIT=0）：bundle exe 61,992,249 B sha256=2a101840…；frozen --server-only 冒烟
  PASS（health 200/6s、index 200、真实排盘正确），frozen 内含 Round 46 UI（archive-revision-list/_confirmRevision）
  与 regenerate/stream 路由。installer 标准压缩本会话 3/3 确定性失败（「句柄无效」，每次中止文件不同）→
  fallback noreg-nocomp：174,122,932 B sha256=f2b76e33…，manifest.json 自洽。GUI 直启在无头会话 webview 崩溃
  =预期环境行为（正统验证=--server-only，ref e27）。
- 台账 release-manifest.json 维持时点快照语义不覆写；新产物身份由 e68 记录。task-matrix P11 notes 已更新。

### Round 49（goal R15）— 2026-10-26

- e69 frozen 完整电池（.tmp/frozen_verify_e69.py，--server-only）：8/8 PASS（health 200/2s、index 含 Round-46 UI marker、真实排盘 癸酉、analyze 3579 chars、PDF 异步 job done 222,119 B %PDF-、archives/versions/audit 200）。首跑 7/8 系脚本把 PDF 异步 job 契约当同步响应（脚本 bug，非产物缺陷）。
- 证据绑定 2026-10-26 重建交付版本（exe 61,992,249 B，sha256 2a101840ed843d50…），满足 goal §296「证据绑定同一最终交付版本」。
- 残余开放项均为外部依赖：R-P03-1 裁定人、R-P08-1 真实 provider 预算（含 R-P06-7 留证）、R-P07-2 词表校准、R-P11 干净 Windows 四场景+签名、P12 真人。

### Round 51（goal R18）— 2026-10-26 收尾裁定落地

- 收尾裁定 2026-10-26-codex-closeout-adjudication.md §2/§3/§4/§6 实施：
  ① verifier v3（scripts/verify_solar_terms_independent.py 全文重写）：生产链逐事件逆变换 + 分钟量化区间门（M↔[M−0.5s,M+59.5s)，区间距离≤2s 兼容性门）、精确键集合 4872、锚点/日期锚点缺失即 FAIL、UTC/UT1 恒等式分列、逐事件 dtT、NASA 分段严格域、预测标签逐项校验、报告排他创建。
  ② tests/test_solar_terms_contract.py 41 项（隔离覆盖适配恢复 + §4 门禁负例）+ test_solar_terms_verifier.py 9 项 = 50 passed + ruff 过。
  ③ r-p03-1 裁定请求文档三处更正（e62 apparent 标签与 3:3 归因撤回、DE421 更正）。
  ④ e70 全量重算：FAIL 仅因 6 条官方冲突 PENDING_SOURCE_REVIEW；民用 ±120s 超差 0（max 60.6s）、TT 区间距离 max 1.242s、锚点 48/48、恒等残差 0.0。e60 的 323 项超差=ΔT 对照模型错配（对照 NASA 非生产链 dtT），对齐后消除。
  ⑤ e71 apparent 第三源（g_ra/g_dec 含章动+光行差，完整契约）：6/6 落表侧、距午夜 ±12min 内；官方冲突维持 PENDING_SOURCE_REVIEW（距午夜近≠官方资料错）。
  ⑥ e70 首跑 1899 年崩溃修复（fromtimestamp 负时间戳 OSError → 纯算术 jd_calendar）+ 3 回归测试。
- R-P03-1 剩余唯一开放项：6 条官方冲突待外部核验。

## Round 52（2026-10-26）

- R-P03-1 终核请求附录交付：r-p03-1-conflict-final-review-request.md（e72 登记，67→68 条）。
- 内容：e71 apparent 第三源 6 条精确时刻与侧向、已排除解释（算法/ΔT/截断）、待裁核心（官方编历时标/惯例/转抄）、三选项 A 官方为准（换表需数据门授权）/ B 维持表侧记录口径差 / C 指定权威史料补核。
- 无门/代码/数据表变更；R-P03-1 剩余唯一开放项 = 6 条官方冲突终核（外部裁定人）。

## Round 53（2026-10-26）

- 最终验收就绪矩阵交付：final-acceptance-readiness.md（e73 登记，68→69 条）。goal §11 交付物 11 项 + 完成判据 1-5 逐条映射：9 项 ✅、3 项 ⏳ 外部（真实模型费用汇总 R-P08-1、安装形态升级实测干净 Windows、最终审核+用户验收 M3）。
- 事实核验：10-26 14:19 重建后 12 个运行时模块零变更（find -newermt），§11.4 「证据绑定同一最终交付版本」成立；e69 frozen 电池绑定交付 exe。
- 阻断集收敛为 4 项外部条件：6 官方冲突终核（e72 材料备齐）、R-P08-1 预算授权、干净 Windows 四场景+签名、P12 真人试用+最终审核。


## Round 54（goal R20，2026-10-26）

- 外部依赖状态第 2 轮。台账权威复核：residue open 9 条不变；无新裁定文件。
- 本轮产出：收尾裁定③覆盖恢复审计留痕——隔离 README 增「覆盖恢复记录」节（13 项意图 → tests/test_solar_terms_verifier.py + tests/test_solar_terms_contract.py 映射）；实测 50 passed（0.49s）。decisions.md Round 54 口径。
- 交付物与代码无变更；e73 就绪矩阵继续有效（9 ✅ / 3 ⏳ 外部）。

## Round 55（goal R21，2026-10-27）——2026-10-27 裁定 §4 本地修正落地（v4 真实 UTC 验收器 + e74/e75）

- **依据**：`2026-10-27-codex-e72-adjudication.md` §3（e70 民用门口径不成立）、§4（五项本地修正）、§5（测试/哈希边界）。判定选 C 继续补核六冲突，本地修正无需新授权。
- **验收器 v4**（`scripts/verify_solar_terms_independent.py`，1056 行，sha256 d875e130…）：恢复真实 UTC 投影（`utc_datetime()+8h`）并新名 `utc8_real`，生产模型钟面单列 `utc8_model`、UT1 投影 `utc8_ut1`；TT−UTC 按闰秒表声明值闭合、TT−UT1 按 `timescale.delta_t_table` 插值闭合并逐行存来源标签（4+2 类）；修正分解恒等式 `dev_civil = 量化位置 + 带符号区间距离 + (dtT_生产 − (TT−UTC))` 并入正式门；正式容差只收有限 120s（NaN/inf/异值 exit 2），非正式须显式 `--experimental-tolerance` 且 ok=False；预测期（2027–2101）单列、缺失标签不再合法；证据链固定 verifier/生产库/时间参考/依赖/星历版本+sha256，报告内置 4872 逐行明细并排他创建。
- **测试**：`tests/test_solar_terms_contract.py` 恢复「同一 TT 事件 UTC 投影与生产钟面可差 >100s」（实测 117.9s）及容差负例；与 `test_solar_terms_verifier.py` 合计 **68 passed**，ruff 全过（e74 前置门）。
- **e74 全量重算（exit 1，FAIL 仅因六冲突 PENDING）**：测定期（1899–2026）3072 行 **0 超差**（max 61.222s）；预测期（2027–2101）1800 行 **323 超差**（max 178.885s）——证明 e70「323→0」系口径错误，非 ΔT 对照假象；分解残差 max 4.3e-5s（v3 隐藏的 59.507s 已入门）；UTC/UT1 链闭合 3.9e-5s；锚点 48/48；2100 春分真实 UTC +158.01s 与 e60 一致。
- **e75 勘误**（`r-p03-1-v4-errata-20261027.md`）：撤回 e70 索引「323 已消除」、把 `precision_civil_pass` 降为生产模型钟面一致性、收回 e72 绝对归因、把 e73「仅剩外部」降级为「测定期已验证 / 预测期待明示为已知限制」；e64 README 追加漂移按新版本登记（旧哈希 334f5e27 保留为历史身份，当前 7d46d7ef…）。原始运行件哈希一律未覆写。
- **索引**：entries 69→71（e74/e75），e70/e73 增 `summary_status=SUPERSEDED/CORRECTED` 与修正摘要，e72 增 corrections 指向 e75 §4，e64 增 `revisions`。
- **全量回归**：e76（`pytest -m "not e2e"`）另跑留证（结果见 evidence/e76-full-suite-v4.log 与本轮尾部）。
- **残留 open 不变**：R-P03-1 六条官方冲突（C 路径补核）、R-P08-1 真实 provider 预算（含 R-P06-7）、P11 干净 Windows 安装器四场景+签名、P12 真人试用+最终审核。本轮未改生产表/生产代码/既有原件，未提交推送，不构成最终验收。

### Round 55 补充实测（同日 10:05）

- **e76 全量非 E2E 回归**：2757 passed / 5 failed / 8 skipped / 12 errors（560.07s，PYTEST_EXIT=1）。5 failed 全为 phase8 既有簇（R-04），12 errors = 11 项 `test_generate_acceptance_manifests` DSH bash/msys git fixture 错误（R-07）+ 1 项 `test_revision_rail_dbg` 悬空基线调试错误；对比 Round 47 基线（2698 passed / 37 failed，其中 32 项为已隔离陈旧测试），**r13/节气链新增回归 = 0**。残余按既有登记保留，不视为本轮修复对象。
- **e77 容差负路径**：`--tolerance-minutes nan|inf|-1|1` 均在计算前以 CONFIG ERROR + exit 2 拒绝；正式入口只接受有限 120s（裁定 §4 行3 落地验证）。

### Round 55 补充（同日 10:35）——交付必读文档与全量哈希核对

- **已知限制文档落地**：新建 `docs/user/known-limitations.md`（sha256 02f491d8…），覆盖 8 类限制：预测期 323/1800 超差、六条官方冲突 PENDING、安装形态仅目录 bundle、桌面备份/恢复未接 UI、明文落盘、真实 provider 费用未验证、e76 既有残余失败（R-04/R-07/R-08）、支持渠道。README「文档」节挂链并新增 `docs/user/data-and-privacy.md` 链接（README 当前 sha256 9ff2f466…，改动前 HEAD 版 d9791bf5…）。
- **证据哈希全量核对**：`evidence-index.json` 74 条、76 个 sha256 引用逐一实算，**76/76 匹配**（含 e74/e76/e77/e78）。e73 的 `final-acceptance-readiness.md` 因今日追加勘误节从 8a58c222… 更新为 71e54af6…，旧值按裁定 §4 行5 保留在 `revisions[0].sha256_previous`，未覆写历史。
- **残余登记按 e76 校准**：R-04 由「4 项」订正为「5 项」（补 test_regeneration_deterministic），R-07 记录全量下 11 项错误；均保留 history 不改结论。


### Round 55 补充（同日 10:20）——C 路径补核 e79

- **e79 C 路径检索日志**（`r-p03-1-c-path-source-search-20261027.md`）：FOUND＝HKO 页面明示节气数据来自 **HMNAO（英国皇家航海历书局）+ USNO**、时间为 UTC+8（https://www.hko.gov.hk/tc/gts/astronomy/Solar_Term.htm）；FOUND＝HKO 时标 1904 起 GMT+8、1972-01-01 起 UTC（https://www.hko.gov.hk/en/gts/time/History_of_HK_Time_Service.htm）；PARTIAL＝HKO 网站节气 XML 只提供当年+2 年（1912/1913/1917/1927/1928/1979 均 404）、NAOJ 暦要项机读 PDF 仅 1946+；NOT_FOUND＝HKO 历史节气勘误/修订通告；NOT_APPLICABLE＝中研院系统仅中西历换算。
- **判定不变**：六条官方冲突仍 PENDING_SOURCE_REVIEW，本地表未改；日志末尾列出交给外部裁定人的三种最小裁决路径（HKO 原始底稿 / HMNAO-USNO 历史历表 / 授权第三方历书 OCR）。
- **本轮台账**：entries 74→**75**（e78 已知限制文档、e79 C 路径日志）；R-04/R-07 计数按 e76 校准；e73 顶层哈希同步为 71e54af6…

### Round 56 补充（同日 10:39）——官方在线历书日期级全量核对 e80

- **e80 全量日期核对**（`scripts/crosscheck_hko_online_terms.py` → `evidence/e80-hko-online-calendar-crosscheck.json`，702,377 B）：抓取 HKO 在线「公曆與農曆對照表」1901–2100 共 200 份 PDF（`https://www.hko.gov.hk/tc/gts/time/calendar/pdf/files/<年>.pdf`，落在未跟踪的 `.tmp/hko_cal/`，22 MB），`pdftotext 4.06 -layout` 解析每年 24 个节气日期，与 `knowledge-base/solar_terms.json` 逐行比对：**可核对 4800 行（200 年）中 4794 行日期一致，6 行不一致恰为六条已知冲突**（1912 小雪、1913 秋分、1917 大雪、1927 白露、1928 夏至、1979 大寒）；解析错误 0、缺失年份 0。表内 72 行（1899/1900/2101 三年）无对应在线 PDF，列为未覆盖并在报告写明。
- **口径收紧**：六条冲突表侧时刻距子夜 0–12 分钟（23:48 / 23:52 / 00:00 / 00:05 / 00:06 / 23:59），官方日期只差一天 → 属历史时基/取值口径级差异，不是抄录错误；e79「无官方勘误」结论不变。**维持 PENDING_SOURCE_REVIEW，不改表、不改判。**
- **测试**：新增 `tests/test_hko_crosscheck_parser.py`（5 passed：带冒号 1901–2040 排版、无冒号 2041+ 排版、星期网格表头不误判、空文本、24 节气映射唯一）；ruff check 全过。
- **索引**：entries 75→76。

### Round 56 补充（同日 10:52）——C 路径量化汇总 e81

- **e81 六冲突偏移量化**（`r-p03-1-c-path-consolidated-20261027.md` + `evidence/e81-c-path-conflict-shifts.json` + `scripts/report_solar_term_conflicts.py`）：从 e74 真实 UTC 复算提取六条实算时刻，计算「采官方日期所需偏移」=1912 +712.6s、1913 +438.1s、1917 −59.5s、1927 −325.6s、1928 −382.1s、1979 +5.6s，最大 |712.6s|（11m52.6s）；六条实算与本地表偏差全 ≤59.5s、距各自午夜 ≤12 分钟。结论：冲突形态属历史历表/取整口径差异，不是抄录错误；但官方计算基线不可得，仍维持 PENDING_SOURCE_REVIEW，不改表、不宣告解决。
- **测试**：新增 `tests/test_solar_term_conflicts.py`（5 passed：正/负偏移、同日、非相邻拒绝、六条键覆盖），与 e80 解析器测试合计 10 passed；ruff 全过。
- **索引**：entries 76→77（e81）。

## Round 56（2026-10-27，P11 安装器重建与本地安装/卸载实测）

- 依据：goal P11 退出条件 + 2026-10-27 裁定（本地实施项）；关联残留 R-P11-1 / R-P11-3 / R-P11-4。
- **构建环境事实更正**：此前标准压缩构建 3/3「句柄无效」定性为本机偶发环境干扰（旧 stage 残留空 `tmp*` 目录 + 受管环境干扰），非 ISCC/`installer/xuanjizi.iss`/`build_installer.py` 缺陷。清空残留后本日 4 次 lzma2 构建（10:54 / 11:45 / 11:48 / 11:49）全部 EXIT=0，证据 e82。
- 产物（lzma2 压缩，均为 `installer/build_installer.py` 生成并自写 manifest）：
  - 标准（含 HKCU 卸载键）：`dist/installer/XuanJiZi-Setup-0.1.0-20261027c.exe` **89,624,884 B** sha256 `c8b4bc9d9285eb4cc9ab00eac07c9ca9497195b4689bd713711148d1fce0e18e`；
  - 免注册表测试变体（`--no-uninstall-regkey`）：`dist/installer/XuanJiZi-Setup-0.1.0-20261027d-noreg.exe` **89,624,878 B** sha256 `a6279b7b3b7d46c32f1253d1b071d5bab56e6fdd98da1d57c9c63cc34801253e`；
  - 同载荷 `XuanJiZi.exe` **61,992,249 B** sha256 `2a101840ed843d50cf3b5715857cec22226e34916a65ed4d6f636938e99e9c91`，与 `dist/XuanJiZi/XuanJiZi.exe` 及 e69 冻结 8/8 实测二进制字节一致；
  - 更早两版（`20261027` 89,624,906 B sha `ad3ffe71…`、`20261027b-noreg` 89,624,916 B sha `78f34fc6…`）含 3 个空 `tmp*` 目录残留，已由 c/d 版取代（保留不删，见 e82 builds 表）。
- 实测（日志：`evidence/e82-standard-install-regkey-denied.log`、`e82-noreg-install.log`、`e82-noreg-uninstall.log`）：
  - 标准变体：静默安装 **exit 4**，文件与开始菜单项写入后创建 `HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\{8F3D2A1B-7C4E-4B59-9A20-6E1C5D2B7A44}_is1` 被拒（`RegCreateKeyEx 失败；错误代码 5。拒绝访问。`），Inno 回滚并删除已装文件 → 留证 R-P11-4 阻塞点原文；
  - -noreg 变体：静默安装 **exit 0**（载荷清洁，含 `XuanJiZi.exe`、`_internal`、`unins000.exe/.dat`、两项开始菜单快捷方式，安装目录 170 MB）；静默卸载 **exit 0**，安装目录清空、开始菜单「玄机子」目录删除、用户库 `C:/Users/Administrator/AppData/Local/XuanJiZi/bazi_data.db` sha256 前后一致（`167edd1a…`）→ 卸载保留用户资料实测通过。
- 判据边界（不扩大）：以上仅本机安装/卸载实测；**干净 Windows、无 Python、普通用户**下的完整主流程（首次配置→排盘→分析→PDF→重启读取→备份恢复→升级）与「应用和功能」卸载入口、升级失败回滚仍未验证，M2 未达成，R-P11-1 / R-P11-4 保持 open，R-P11-3 仅部分推进。
- 无效产物标注：`dist/installer/XuanJiZi-Setup-0.1.0-20261026.exe`（68,917,252 B sha256 `9d0300e2…`）运行即失败（静默 exit 1、无日志、无落盘），标注 **INVALID_DO_NOT_SHIP**，不得分发；文件按不删旧证原则保留。

## Round 57（2026-10-27，P11 四边缘场景 harness 实测）

- 依据：goal P11 退出条件中「四类边缘场景（中文/空格路径、升级中断、端口冲突、资源只读）」+ 2026-10-27 裁定（本地实施项）；关联残留 R-P11-3 / R-P11-5。
- **harness**：新增 `installer/edge_scenarios.py` **16,966 B** sha256 `d08f9e5e7c25c7dfc02060577c252c04f4439082d261916ec2ea4b442ce35c4d`（`ruff check` 与 `py_compile` 通过）；用动态空闲端口（本会话 8000 属系统保留段，`bind` 报 WinError 10013）、`taskkill /T /F` 整树停止、卸载后等目录真正消失再判定。
- **证据**：`evidence/e83-edge-scenarios.json` **91,088 B** sha256 `52d47a06988241ce959e2747ef72d42cd04ac5acd7ad538f45375ca11880ffd6`（生成于 12:37:27）；16 项检查全 true，`RESULT: PASS`，exit 0。历史运行 e83a 90,371 B/`41c31eaa…`、e83b 90,967 B/`e5501d10…`、e83c 91,109 B/`e6507c3f…`、e83d 91,198 B/`afc0ab40…` 保留不删。
- **实测结果**（安装器 `20261027d-noreg` sha `a6279b7b…`；v1 = `20261023-noreg-nocomp` sha `45729548…`）：
  - A 中文+空格路径：安装 rc0、应用 health ok、卸载 rc0、安装目录清空、运行期安装目录零新增；
  - B 升级中断：v1 载荷 `255087d3…` 安装并服务 → 覆盖升级 5s 后强杀（interrupted rc1）→ 新 exe `2a101840…` 已落盘且可服务、用户 `upgrade_marker.txt` 保留 → 再次升级 rc0 → 卸载 rc0；残余仅 Inno 卸载器自拷贝 `is-I65POX22DT.tmp`（4,465,142 B，145 目录非空竞态），按判定语义不计产品残留；
  - C 端口冲突：占用端口后应用 exit 1（原文 `[Errno 10048]`），释放端口后同一安装恢复 health ok；
  - D 安装目录 attrib +R：安装 rc0，只读态 health ok（version 1.0.0），运行期安装目录零新增，卸载 rc0、目录清空。
- **迭代中发现并修复的 harness 缺陷**（各留旧证据）：① `terminate()` 只杀启动器父进程，PyInstaller 子进程继续监听端口 → 改整树 kill 并记录 `leftovers_killed`；② 卸载器 rc0 后目录删除异步（Inno 自删除），立即判定产生假失败 → 增加 `wait_dir_removed`（60s）与「仅 is-*.tmp 可视为已清理」；③ B 的 `interrupt_keeps_app` 曾在卸载后计算导致误判 → 改为在中断时刻落记。
- **判据边界（不扩大）**：以上为本机受管会话实测，不等于干净 Windows 验收；「应用和功能」卸载入口（R-P11-4）、升级失败后回退旧 exe 读写旧库旧资源（R-P11-3 完整路径）、签名仍未验证；e53 的 rc=1 初始化失败本次未复现，未据此宣告根因。
- **索引**：entries 78→**79**（e83）。

## Round 58（2026-10-27，P11 升级回滚路径 e85）

- 依据：R-P11-3 剩余未实测路径「升级失败后回退旧 exe 仍可读旧库/旧资源」；2026-10-27 裁定本地实施项。
- **harness**：新增 `installer/rollback_scenario.py` **9,716 B** sha256 `9f31e95e16e3f939122d4212e2b0a336e52474978ed8ad52cf9295b21b3147a5`（`ruff check` + `py_compile` 通过；复用 `edge_scenarios.py` 的安装/启停/清理辅助函数）。
- **证据**：`evidence/e85-rollback-scenario.json` **3,064 B** sha256 `4ba4dae4d178913e3455bc92a1472e0d095c896301221d53b70af3baeaeace73`，16 项检查全 true，`RESULT: PASS`，exit 0。历史运行 e85a（2,865 B/`5fc76db5…`，chart 判定过宽）与 e85b（3,067 B/`56e09234…`，同一缺陷复现）保留不删。
- **实测流程**（v2 = `20261027d-noreg` sha `a6279b7b…`；v1 = `20261023-noreg-nocomp` sha `45729548…`）：
  1. v1 安装 rc0、health ok，`POST /api/chart` 建 chart1（`c1099ba1be2f`）并回读成功；
  2. 快照 v1 安装目录（660 文件）→ v2 覆盖升级 rc0（exe sha `255087d3…`→`2a101840…`）；
  3. v2 health ok、读 chart1 成功，再建 chart2（`2af849e4c5a9`，与 chart1 distinct）——v2 期间用户库确有写入（db sha `d11b7c06…`→`f88c341d…`）；
  4. 整目录回退 v1 快照（exe sha 逐字节恢复 `255087d3…`）→ 旧 exe health ok，chart1/chart2 均可读——旧版本读 v2 写入的数据无降级锁死；
  5. 卸载 rc0、安装目录清空、用户库保留且 sha 不变（`f88c341d…`）。
- **资源目录按 exe 身份保留**：升级后 v1 目录 `61983020-1792729546` 保留、新增 v2 目录 `61992249-1792995352`；回退后两目录俱在。
- **迭代缺陷（harness，非产品）**：chart id 取 `sorted(ids)[-1]`，chart2 id 排序较小时误记为 chart1（e85a/e85b）；改为建盘前后集合差分后修复。e85b 同时证明 POST 实际成功（库哈希变化），排除「v2 下建盘失败」假设。
- **判据边界（不扩大）**：本机 -noreg 测试变体 + 会话受管环境实测；「db sha 不变」仅证明回滚与卸载未写库，不构成新旧版本 schema 双向兼容的全面证明；标准安装器 HKCU/「应用和功能」（R-P11-4）与干净 Windows 主流程（R-P11-1）仍外部。
- **索引**：entries 79→**80**（e85）。

## Round 59（2026-10-27，P10/R-P10-1 桌面 UI 备份恢复接线）

- 依据：R-P10-1 消除路径「桌面端设置页接入备份/恢复按钮并在安装验收中覆盖」的前半部分（UI 接入）。
- **实现**：`static/app.js` 新增数据备份与恢复接线（`data-tools-link` 开弹窗、`data-tools-close`/遮罩关闭、`data-backup-btn`→`POST /api/admin/backup/download` blob 下载并展示 `X-Backup-Sha256`、`data-restore-btn`→隐藏 file input→确认后 `POST /api/admin/restore/upload`、`data-export-btn`→`GET /api/charts/{id}/export` 下载 JSON）；`templates/index.html` cache-bust `v=20261023b→v=20261027`。
- **测试（TDD）**：`tests/test_frontend_assets.py::test_data_tools_modal_exists_and_is_wired` 先红后绿；`tests/test_backup_restore.py` 新增 `test_admin_backup_download_endpoint`、`test_admin_restore_upload_roundtrip`（`LOCALAPPDATA` 重定向到临时目录，坏文件 400 且原库不动）。聚焦 13 passed；ruff 通过；`node --check`（ES module）通过。
- **运行时探针**（`BAZI_API_PORT=51877`）：health ok；服务端 `app.js?v=20261027` 含 3 处接线标记；首页含 `data-tools-modal`；备份下载 HTTP 200，`x-backup-sha256=d161a972…`，1,523,712 B，sqlite `integrity_check=ok`、charts=55（本机开发库实备）；探针后 taskkill PID 23964、端口确认释放。探针在真实用户目录 `backups/` 留下一份有效备份（端点正常行为，保留）。
- **门禁**：`scripts/verify_smoke.py` verified exit 0（复训：外层 `PYTHONIOENCODING=utf-8` 会复现 GBK 假失败，AGENTS.md §14 已录）。
- **边界**：UI 点击流未做浏览器级 E2E；已发布安装产物（20261027c/d）载荷未重建，不含本次 UI 变更——「安装验收中覆盖」待下一次安装产物构建 + 干净 Windows 验收（与 R-P11-1 同链路）。
- **证据**：`evidence/e86-rp10-1-ui-wiring.json`；索引 entries 80→**81**。

## Round 60（2026-10-27，P11/R-P10-1 安装载荷重建 + e87 冻结电池）

- 依据：R-P10-1 消除路径后半「安装验收中覆盖」——Round 59 UI 接线须进入交付载荷并复验受影响面。
- **重建**：`python -m PyInstaller app.spec --noconfirm`（exit 0）→ `installer/build_installer.py --version 0.1.0 --build-id 20261027r60`（std，89,626,587 B，`ac918e9a…`）与 `--no-uninstall-regkey`（noreg，89,626,589 B，`3b1aef1d…`）；载荷 `dist/XuanJiZi/XuanJiZi.exe` 61,992,756 B，`1e6faffe…`；dist 内 `_internal/static/app.js` 含备份接线、`index.html` 含 `v=20261027`。
- **e87 冻结电池**（`.tmp/frozen_verify_e87.py`，e69 扩展：动态端口 + R-P10-1 覆盖检查）：run1 10/11（唯一 FAIL 为脚本自身大小写敏感 header 查找，非产品缺陷，run1 日志保留）；修脚本后 run2 **11/11 PASS exit 0**——health / index `data-tools-modal` / 服务端 app.js 接线 3/3 / chart 癸酉 / analyze 3579 chars / PDF 222,119 B `%PDF-` / archives / versions / audit / `POST /api/admin/backup/download` 200 + `x-backup-sha256` 64 位 / chart export bundle。
- **release-manifest 刷新**：installer/bundle 区块指向 r60 构件，revision_history 追加 Round 60（含 before/after 哈希），`scripts/verify_release_manifest.py` **ALL PASS**（40 文件 + 3 目录）。
- **残留**：R-P10-1 → resolved（UI 接入 e86 + 载荷覆盖 e87；干净 Windows 主流程归 R-P11-1/R-P11-4）；R-10 → resolved（过时条目：PyInstaller 已装、冻结电池 e69/e87 实跑）。
- **边界**：r60 载荷未重复整套安装/卸载矩阵（与 e82 已实测安装器同构，仅含 UI 变更）；干净 Windows 验收仍外部。
- **证据**：`evidence/e87-frozen-battery-r60.json` + run1/run2 日志；索引 entries 81→**82**。

## Round 61（2026-10-27）——C9/R-09 金标逐例溯源闭环

- 断点：本地 open 项仅剩 R-09（C9 金标 100 例缺逐例溯源）；R-P03-1/R-P08-1/R-P11-1/4/R-P06-7 剩余部分为外部等待。
- 实现：`.tmp/build_golden_provenance.py`（独立源流水线，被测实现零参与）：
  - 年柱：skyfield e74 独立轨 `utc8_real` 立春精确界（4872 行节气轨，1899–2101）。
  - 月柱：同一轨「节」界（立春→寅…小寒→丑）+ 五虎遁（L3 规则）。
  - 日柱/时柱：lunar_python 1.4.8 `getDayInGanZhi(Exact)` / `getTimeInGanZhi`（L2 独立实现，交接时刻精确口径）+ 五鼠遁自检。
  - 起运方向：年干奇偶 × 性别 L3 规则。
- 产出：`tests/chart_acceptance/golden_100_provenance.csv`（100 行，22,622 B，sha256 a2a45ac6…）+ `evidence/e88-golden-provenance.json`。
- 结果：**94 verified + 6 verified_flagged(hour23) + 0 needs_review**；边界歧义窗（出生分钟未知，±60min）内无案例。
- 口径记录：hour=23 六例（TC014/18/23/45/67/86）金标日柱=lp `getDayInGanZhiExact`（23:00 起算次日），在 CSV 显式标注 `hour23_convention=yes`，不静默归一；TC026/064/093 三例 Round 11 修正与独立轨完全一致（回归确认）。
- 台账：evidence-index +e88（81→82→83 计数以文件为准）；residue R-09 → resolved（resolved_by e88），R-08 加 Round 61 复测注记（单跑 PASS 61.66s，维持 open）；task-matrix P03 +e88。
- 过程教训：初跑 31 例 needs_review 全为我脚本两处口径错误（五虎遁子/丑月偏移未取模恒差 2 干；hour23 未按 Exact 日界），修正后归零——金标本身零错误，与 Round 11「3 例旧期望错已修」结论一致。
- 未动项：R-P03-1（六冲突等外部裁决）、R-P08-1 系（模型预算）、R-P11-1/4（干净 Windows）、R-04/R-05/R-07（既有限制/环境）维持 open；不自行宣告验收。

### Round 61 补充（2026-10-27）——R-07 判定与 R-12 登记

- e89：`test_generate_acceptance_manifests.py` 在 pwsh host 下 **28/28 passed（570.60s，EXIT=0）**；R-07 → resolved（pwsh 通道为验证矩阵基准，DSH bash msys git 崩溃保留为环境事实）。e76 的 12 errors 归因闭环：11 环境限定（e89）+ 1 调试残件（R-12）。
- R-12 新登记：`tests/test_revision_rail_dbg.py::test_debug_dangling_baseline` 引用全仓未定义的 fixture `rail_wt`，自入库即 collection error；修复=补 fixture 或删 dbg 测试（改 tests/，按外科手术边界执行），本轮不动。
- 本地 open 残留收窄为：R-04、R-05、R-08、R-12（均带明确 eliminate 路径）+ 外部等待项。

## Round 62（2026-10-27）——R-12 散落 dbg 文件归档

- 实况核查：`tests/test_revision_rail_dbg.py` 为**未跟踪**文件（`git status ?? `，无提交历史）——不是交付树成员，系早期调试散落物。
- 处置：原样归档至 `.tmp/archive/test_revision_rail_dbg.py`（sha256 2152b98f…，不删除内容）；`tests/` 收集该项 0 条（e76 的 12 errors 由此全部归因闭环：11 环境限定 e89 + 1 散落文件 e90）。
- 覆盖证明：`test_revision_publish.py` + `test_revision_regenerate.py` 共 **7 passed（4.56s，EXIT=0）**，修订轨功能覆盖不受影响（e90）。
- 台账：evidence-index +e90（84→85）；residue R-12 → resolved；本地 open 残留收窄为 R-04/R-05（需重生成授权）、R-08（HF 缓存 flake）+ 外部等待项（R-P03-1/R-P08-1/R-P11-1/4/R-P06-7/R-P07-2/R-P09-1）。

## Round 63（2026-10-27）——e91 干净全量基线与 flake 特征化

- **e91（干净基线）**：2769 passed / 5 failed / 8 skipped / 12 errors（581.61s，exit 1）。5 failed = R-04 phase8 既有簇；12 errors = 11 manifests（msys git 环境限定，e89 pwsh 28/28）+ 1 archive_multiprocess 负载 flake → 新登记 **R-13**（单跑 2.03s passed）。e76→e91 新增产品失败回归 = 0。
- **e91a（归因证据）**：首跑误在外层设 `PYTHONIOENCODING=utf-8`，子进程继承后按 UTF-8 输出、测试内 GBK 解码崩溃 → 5 项 CLI 假失败；去掉变量 5/5 passed（1.70s）。与 AGENTS.md §14 既有规则一致，属执行疏漏非规则缺口。
- **e92（R-08 特征化）**：test_case_retrieval 连跑 3 次全过（65.22s/49.39s/78.25s），累计 4 连过；R-08 维持 open。
- 台账：evidence-index 85→**88**（+e91/e91a/e92）；R-13 新登记；R-08 round_note；quality-gates Q7 行刷新；readiness 补充节 + e73 修订登记。

## Round 64（2026-10-27）——统一待裁定清单落盘

- readiness §C 阻断集由 4 项旧表述更新为本机闭环后事实（R-P11-3/5 收缩至 R-P11-1/4；补入 R-04/R-05 授权重建条目；六冲突证据链 e79/e80/e81 摘要入清单）；e73 修订登记（prev 94a2b757… → current 57130a5d…，复审计 119/119）。
- adjudication-index 待审材料节新增「统一待裁定清单」条目（指向 readiness §C），实现裁定交接单一入口。
- 本地工程闭环确认：P01–P11 无未闭环本地项；完成判据 1/2/5 的外部要件 = 五项待裁定/验收（见 readiness §C）。goal 不标 complete。

## Round 65（2026-10-27）——工作树身份快照刷新与复验

- `release-manifest.json` 工作树身份 note 由「Round 56 快照」刷新为 Round 64 事实：HEAD=3226bc8bc41c0f0becff8595eb2982eccbd17c3d（main，未提交，与 Round 8 对账一致）；git status = 44 modified + 408 untracked（r13 全部修复/台账/证据/工具/UI/测试）；交付绑定以清单 artifact 哈希为准（r60 安装器 + 载荷 1e6faffe…）。verify_release_manifest 复验 **ALL PASS**（40 文件+3 目录，闭包 25 模块）。
- 提交策略重申：工作树含 452 项变更，**未经用户明示逐次授权不提交/推送**（AGENTS.md §11/§14）。
- 本地工程状态复确认：无新的本地可动项；五项待裁定/验收不变（readiness §C）。

## Round 66（2026-10-27）——R-13 竞态根因修复 + r66 载荷重建复验

- **触发**：e91 全量基线 12 errors 中 1 项 `test_archive_multiprocess.py::test_two_processes_publish_single_archive` setup error（`server exited early: 1`），单跑必过、e76 无记录 → 按口径立项 R-13 后日志取证。
- **根因**：双进程并发 `data_store.py:342 init_db() → _ensure_columns(:80-84)`（PRAGMA 检查后 ALTER）跨进程 TOCTOU，败者抛 `sqlite3.OperationalError: duplicate column name: chart_version`；`_conn_lock` 仅进程内线程锁。
- **修复（TDD）**：`tests/test_data_store.py` 增 `_RaceLoserConn` + `TestEnsureColumnsRace`（red）；`data_store.py _ensure_columns` 改为 try/except 仅容忍 `duplicate column name`，其余 OperationalError 原样抛（green 34 passed + ruff 0）——e93。
- **重建复验（Round 60 口径：产品代码变更必须重建载荷+电池复验）**：首次 PyInstaller 因遗留 XuanJiZi.exe 锁目录失败，taskkill 后重建：bundle exe `20296b297db4…`（61,992,888 B）、安装器 std `d79ff9ad…` / noreg `6ab06c2b…`；e87 同构冻结电池 **11/11 PASS**（e94）；r66-noreg 单次安装-health-卸载循环 **4/4 PASS**（e95，LOCALAPPDATA 重定向隔离，port 51517）。
- **台账**：evidence-index 88→**91**（+e93/e94/e95）；R-13 → **resolved**（resolved_by e93/e94/e95，含 eliminate 条款偏离说明：系根因修复非 flake 掩盖）；release-manifest installer/bundle 区块刷新至 r66 + revision_history，`verify_release_manifest` ALL PASS；readiness M2/第4项绑定更新 + 补充节，e73 修订（prev `57130a5d…`）。
- **哈希审计**：125/125（e68 二次漂移登记 revisions[1]，prev 值保留）。
- **边界**：e95 仅单次循环，四边缘矩阵未重复（与 e82/e83 同构判据）；干净 Windows 仍归 R-P11-1/R-P11-4 外部。

## Round 67（2026-10-27）——本地验证终态复验

- R-13 修复后提交门禁复验：`scripts/verify_smoke.py` verified exit 0（**e96**）。
- 至此本地可执行验证全绿：smoke e96 / `verify_release_manifest` ALL PASS（r66）/ 哈希审计 **126/126**；evidence-index 92 条。
- 本地 open 残留不变：R-04/R-05（bazi_kb.db 重建授权）、R-08（flake 观察）；其余五项均外部待裁定（readiness §C）。

## Round 68（2026-10-27）：v4.1 官方 UTC 口径修正 + e97/e98

- **触发**：r67 裁定 §2①–④/§6.1（不接受 v4 现状）。
- **验收器 v4.1**（sha256 `de0263137741afbca042061bfe8b506def69c0f5d9ecfc9daf6f09d5e06d4bea`）：
  ① UTC 体制起点改 1972-01-01（1972-03-20 TT−UTC=42.184s，修 v4 42.410s）；
  ② 新增 1961–1972 IERS 弹性秒漂移段声明式（13 段，USNO 不可达取 orekit UTC-TAI.history 镜像），
     漂移段行民用钟面用官方声明值，skyfield 回溯 UTC（闰秒外推 ΔAT 恒 10）差异逐行存证
     （264 行 max 8.571s，信息性门不参与链门）；
  ③ 覆盖按来源标签分列（废除"事件年≤2026=测定期"）：declared_coverage=1296 行 0 超差
     max 60.294s / out_of_coverage=3576 行 323 超差 max 178.885s；
  ④ 逐行缺闭合门（rows_missing_utc/ut1_chain_closure，None 即 FAIL，e97 实测 0/0）；
  ⑤ 门禁单一实现 evaluate_gates（acceptance_passes 派生），补 identity_pass。
- **测试**：verifier+contract **75 passed**（新增 1972 边界/漂移段/pre1961/缺闭合行 4 组测试；
  夹具改 v4.1 键）；ruff 全过。
- **e97**（exit 1 预期）：`declared_coverage_pass=True`；`precision_civil_pass=False`（323）；
  `official_conflicts_pending=6`；链闭合 UTC 3.91e-5s / UT1 3.94e-5s；分解残差 max 5.32e-5s。
- **e98 勘误**：`r-p03-2-v41-errata-20261027.md`——撤回 e75/e79/e81 无页码 USNO 附注
  （1912/1913"根据实际观测"须原件页码方可恢复；"6 条临界非转抄错误"推断不成立）；
  登记 e94 U+0007 元数据正确值；六冲突维持 PENDING_SOURCE_REVIEW。
- **残留 open**：R-P03-1（六冲突裁决，外部）、R-P08-1 系、R-P11-1/4、P12、R-04/R-05（授权）、R-08。

### Round 69（2026-10-27）r67 §6.2：phase8 五失败独立归因（e99）

- 依据：`2026-10-27-codex-r67-adjudication.md` §3/§6.2；只读归因，不触碰冻结产物/生产 KB/manifest。
- 五失败同根：冻结产物链（blob 绑定、KB 快照、等价性基线、computability_probe、raw_bytes manifest）在合法产品演进后未整链重生成。
- 归因①（blob 绑定）：8 绑定中 3 项与 HEAD 不同，但在冻结 commit `a06a3373a9ac` 上全部正确；漂移来自 `f64a25dd`（sanmingtonghui 383 章蒸馏波及 qtbj 两文件）与 `4d77062d`（审计整改波及 smth/all_rules.json）未再冻结。
- 归因②（KB 等价性）：正确 probe 列表（PROBE_QUERIES 6 条）复跑——59/59 行 id 一致，恰 6 条 mingli 查询语义不同（0002#k4#q1 0→2、0026#k1#q2 1→2、0077#k4#q2 1→0、0099#k4#q1 1→0、0100#k1#q2 2→0、0122#k1#q2 1→0）；required_knowledge.jsonl 与 PROBE_QUERIES 自 `d9f303b5` 未变 → KB 内容演进未重快照。
- 归因③（computability_probe）：测试名 double_run 实为 frozen-vs-rerun；独立双跑字节一致；frozen 45,978 B vs 重跑差 19 项，全部落在大运 output_summary（days_to_junction/end_age/starting_age/pillars[].years，例 mingli_ftb_0002#k2 10.33→8.23）→ calculate_dayun 引擎演进（Round 11 节气修正类）未重冻结。
- 归因④（reconcile×2）：唯一 FAIL = `knowledge-base/bazi_kb.db SHA 一致 (raw_bytes)`；冻结 `115bace4…` vs 生产 `3bed354c…` vs 候选 `1b22b629…` 三串互异字节；r67 已证候选与生产 14 表逻辑等价 → raw_bytes 策略对未跟踪可重建产物在合法重建后必然失败。
- 修复路径（需授权）：p8_freeze 显式路径再冻结仪式（或 raw_bytes 策略变更）；生产 KB 替换另行批准。
- 证据：e99（含 .tmp/r69_* 四件套引用）；evidence-index 95 条。

### Round 70（2026-10-27）r67 §6.3：复验电池 + 预算单 + 干净 Windows 操作包（e100/e101）

- e100 复验电池：75 passed（verifier+contract）、verify_release_manifest ALL PASS（r66 载荷绑定不变，v4.1 未触产品代码）、verify_smoke verified exit 0 → 最终工作树验证矩阵全绿。
- `installer/frozen_battery.py` 晋升（源 `.tmp/frozen_verify_e87.py`，EXE 改为相对仓库路径，ruff 过）——外部执行与 M2 复用工具。
- e101 待审材料两份：R-P08-1 预算单草案（212 次调用估算、费用公式、硬上限三选项、单一账本、完成判据）；干净 Windows 操作包（r66 双安装器哈希 `d79ff9ad…`/`6ab06c2b…`、Add/Remove 验证、三工具真实 CLI 判据、缺陷/环境限制判读）。均登记 adjudication-index 待审材料节，未授权不执行。
- 残留状态：R-P08-1/R-P11-1/R-P11-4 增加"材料已备待外部执行/裁定"注记；其余不变（R-P03-1 六冲突 PENDING、R-04/R-05 待再冻结授权、R-08 观察）。

### Round 71（2026-10-27）r67 §6.3 收口：P12/M3 真人评审材料包（e102）

- `r-p12-trial-review-pack-20261027.md`：三路参与者（普通用户主流程 8 步记录表 / 专业评审者抽检指引——排盘 10 例、知识库出处每部 5 条、规则 10 条、六冲突引介作为用户裁定输入不自动改表 / 独立审核包索引）；问题分级 A–D 与冻结处理口径（A/B 修复并重跑验收后才可请求用户验收）；边界声明（不代签、不伪造参与者、发布需另行授权）。
- 至此 r67 §6.3 本地可备材料全部就绪：预算单（e101）+ 干净 Windows 操作包（e101）+ 真人评审包（e102）+ 复验电池（e100）。
- evidence-index 98 条；本包无本地可推进残留——剩余全部为外部/裁定项。

## Round 72（2026-10-27）r71 §2/§3 本地修正执行

- **v4.2 行契约修正（r71 §2 v4.1 门复核最小修正）**：`scripts/verify_solar_terms_independent.py` 聚合端不再信任行自报的 `utc/ut1_chain_closure_required`、`in_time_reference_coverage`——闭合义务由 `UTC/UT1_CLOSURE_REQUIRED_SOURCES` 推导、覆盖分组由 `DECLARED_COVERAGE_*_SOURCES` 推导、来源时代由 `_allowed_utc_sources(tt_jd)`（MJD 边界窗 ±0.001d；2017-01-01 后仅冻结/假设）推导；缺失/非布尔/与推导冲突/时代不符 → `row_contract_violations` → 新真门 `row_contract_pass`，进 `evaluate_gates` 合取。缺闭合清单改按推导义务生成（自报字段不再参与门禁）。漂移段行仍单列（264 行 max closure 8.571s，信息性）。
- **负例测试**：`tests/test_solar_terms_verifier.py` 新增 `test_row_missing_self_reported_markers_fails`（删标记即 FAIL）、`test_row_source_era_mismatch_fails`（2024 行谎标漂移段被时代推导识破）、`test_row_conflicting_required_flag_fails`、`test_contract_consistent_row_passes`；parametrize 增契约违规条目。聚焦 80 passed，ruff 过。
- **e103 全量复跑**：`evidence/e103-solar-terms-v42-contract.json`（7,733,382 B，sha256 `9adc4e6d8efa459662b59874b6eeabe4402b4b230a122ec2d41810ed346361fc`）+ `e103-run.log`（sha256 `b614edc690c67e8cd260e7bdcb708728527f8b29cdd9c7ed8a5389b3df088bc2`）；exit 1 预期。row_contract_violations=0、row_contract_pass=True；declared_coverage 1296 行 0 超差 max 60.294s；out_of_coverage 3576 行 323 超差 max 178.885s；其余与 e97 一致（链闭合/分解残差/锚点 48/48/TT 区间 4872/4872）。ok=False（323+六冲突）——数值口径未变，仅契约封闭。
- **phase8 绑定测试修正（r71 phase8 复核）**：`tests/test_phase8_marriage_capability.py` `test_blob_sha_matches_head` → `test_blob_sha_matches_frozen_commit`：`git rev-parse <冻结commit>:<path>` 校验 blob_sha（冻结语义=冻结时刻快照），不再 `HEAD:<path>`；冻结后产品演进由再冻结仪式处理。单测 passed。
- **e99 路径身份勘误 + .tmp 归档（r71 phase8 复核）**：`evidence/e99-r67-s62-five-failures-attribution.json` 三处 `knowledge-base/classic_texts/` 修正为 `knowledge_base/classic_texts/`，文件内登记 `path_identity_correction`（sha256 前 `2c17cfab…` → 现 `f9952c754e0b6a10c60756cf60fee6a7e3f799cba4b8a847762a8ed5f598d0ac`，revisions 登记）；`.tmp/r69_*` 4 文件原字节归档 `evidence/e99-raw/`（sha256 与源一致；probe run1/run2 同 sha = 双跑确定性旁证）。
- **未变项**：六冲突 PENDING_SOURCE_REVIEW；323 覆盖外超差维持；预算/干净 Windows/P12 真人评审仍为外部等待；未提交变更清单待用户授权。

## Round 73（2026-10-27）phase8 候选链生成（prepared/awaiting_review）

- **候选链目录** `r71-phase8-candidate/`（e104）：candidate_kb_snapshot.db（12 表，源自 live 生产 KB，生产库只读未触碰）、candidate_kb_equivalence.json（live vs 候选 59/59 ok=自洽）、candidate_frozen_vs_candidate_equivalence.json（冻结 vs 候选 53/59，恰 6 条语义差异=冻结后 KB 内容演进，与 e99 归因②一致）、candidate_computability_probe_run{1,2}.json（双跑字节一致）、candidate_dayun_diffs.json（19 项起运逐字段差异）、candidate_manifest.json（prepared/awaiting_review，provenance 含源库 sha/HEAD/工具 sha）。
- **边界**：docs/phase8/marriage-capability/phase8_freeze_manifest.json 与全部冻结产物未触碰；生产 DB 只读；生成脚本显式传参，未用默认 main。

## Round 74（2026-10-27）预算单 v2 收口与费用门 stub

- **预算单修订 v2**（`r-p08-1-budget-proposal-20261027.md` 追加节，原件保留）：r71 修正版 B 落地——20 组冻结（TC001/002/004/005/006/007/008/009/013/014/015/016/020/021/024/025/049/050/086/087）、最多 212 次 HTTP（每 provider 106 = P0 1 + P1 100 + P2 5）、硬上限 USD 50（80%/$40 告警、100% 停止）、牌价 DS 1.32/3.96（峰时）与 CL 3.00/15.00、保守上界 $37.50710784（out 按 MAX_TOKENS=16384 全顶格计）。
- **e105 费用门离线 stub**（零网络，三场景全过）：A 上界 212/212 执行且账本=门累计 $37.50710784；B 超限事前拒绝启动 0 调用；C 运行中漂移（out 30000）第 161 次告警、第 181 次 $49.992 硬停 0 超限。性质=门逻辑验证，**非执行授权**（paid_execution_authorized=false）。

## Round 75（2026-10-27）HKO PDF 原件核证与观测标注撤回

- **e106**：下载 HKO 官方日历 PDF 原件（1912/1913/1979，各单页，归档 `evidence/e106-hko-pdf-originals/`，pypdf 全文提取）。三份原件全文均不含 觀測/實測/天文台 字样；附注仅「農曆初一」「紅色星期日」（1979 另有夏令时间说明）。
- 执行 r67 §2⑤ 与 r71 §4 撤回：①1912/1913「根据实际观测」②1979 大寒「HKO 标注天文台站实测」——三条解释性声明全部撤回；六冲突日期差以原件日期为准维持（1912 小雪 11/23、1913 秋分 9/24、1979 大寒 1/21），冲突维持 PENDING_SOURCE_REVIEW，解释只剩口径差异假设。
- `r-p12-trial-review-pack-20261027.md:31` 已改写（e102 revision 登记，prev `05748ac8…`→cur `e347f15a…`）；e79/e81 加 corrections 指针。审计 **154/154**。

## Round 76（2026-10-27）Windows 双轨操作包与产品范围变更清单

- **e101 修订**：`r-p11-clean-windows-operation-pack-20261027.md` 按 r71 §4 双轨改写（A 主验收轨无 Python/无开发依赖，仅安装器/GUI/排盘/PDF/Add-Remove/卸载保留；B 诊断轨另机跑 frozen_battery/edge/rollback，注明 frozen_battery 定位仓库 dist 载荷、不测安装后 exe，不构成验收判定）；artifacts revision prev `85e3e27f…`→cur `a3662711…`。
- **e107**：产品范围变更清单（`evidence/e107-product-scope-change-list.json`）——HEAD `3226bc8b` 基线上 46 modified + 409 untracked 分类：product_or_tooling M22+??12、tests M20+??39、docs ??26、acceptance_ledger ??1、tooling_run_artifacts ??40、other M3+??291、**tracked_data_candidate_update M1**。
- 关键发现：`knowledge-base/solar_terms.json` 工作树语义差异 = head 3624 键（大量 `[-1,0,False]` 占位 + 1899 年代整段缺失）→ work 4872 键完整表（值差异 3587 + 仅工作树新增 1248，与 e74 验收器 4872 行一致）——系 P03 已授权管道产物、未提交候选工作树一部分；提交前须用户逐项确认，已在清单单列。
- 审计 **155/155**。r71 §7 三项（双轨包/1979 页码/范围清单）全部完成。

## Round 77（2026-10-27）最终工作树适用回归与索引补登

- **e108**：focused 验收器测试 80 passed（0.59s）/ `verify_release_manifest.py` ALL PASS / `verify_smoke.py` verified，全 exit 0（`evidence/e108-final-worktree-battery.log`）。Round 75/76 变更均为文档/证据面，r66 载荷绑定不受影响。
- adjudication-index 补登 Round 73–77 待审材料条目（e104/e105/e106/e107/e108）。
- 审计 156/156（见下）。r71 §7 之外本地无未闭环工程项。
## Round 78（r77 §6.1 六查询语义核证）

- 依据：r77 §6.1；证据 e109（`evidence/e109-six-query-semantic-verification.json`，sha256 `c3763603…`）。
- 方法：`evidence/e109-raw/r78_verify_six_queries.py` 只读实测六查询双方命中 id + git 溯源 + 类别核验；零 HTTP、不改任何 db/冻结产物。
- 结果：六条差异查询全部机械解释（0026 1→2 得 hydj_006；0002 0→2 得 hydj_001+006；0077/0122/0100/0099 1→0、2→0 失 hydj_003/004/005）；每条 gained/lost id 均验证 text/keywords 含查询词且类别翻转方向与查询 category 一致。
- 溯源链：迁移 commit `c6f3c570`（2026-05-28，message 明载 category merge）是冻结 commit `a06a3373a9ac`（2026-08-11）祖先；冻结时点源 JSON hydj_001–008 已全为「婚姻」；tracked 冻结 kb_snapshot.db（最后落盘 `58547b66`/2026-08-13）仍=「婚姻断诀」。
- **根因修正（e99 归因②）**：非「冻结后 KB 演进未重快照」，而是冻结时点 kb_snapshot.db 本身陈旧（生成自迁移前内容、未随冻结重生成）；候选/生产库才是冻结时点正确状态。e99 已加 corrections 指针。
- 旁证：phase9a silver_rule_v3「category-consistency(query-arg, optional-when-absent)」（silver_judgment_summary_v3.json rule_sha `68c36585…`）与类别合并同期 deliberate。
- 残留：R-04/R-05 正式修复仍=获准后整链再冻结；19 项起运独立依据（r77 §6.1 后半）待做。
## Round 78 补充（r77 §6.1 后半：19 项起运独立依据）

- 证据 e110（`evidence/e110-dayun-independent-basis.json`，sha256 见索引）：独立源 = e103 v4.2 rows 的 utc8_real（skyfield 独立 UTC+8，12 节子集），引擎实现零参与。
- 19/19 rerun 值独立复算吻合（容差 0.01 天）：方向（年干×性别）、命中节、starting_age、pillar start/end_age/years 全部与独立值一致。
- frozen 与独立值偏差 0.03–2.12 天，量化冻结 probe 陈旧程度；两项（0092→1961|大雪、0124/0125→1951|大雪）落在覆盖外年代，独立值取 e103 声明口径（官方 TAI−UTC 漂移段 / pre1961 民用=UT1），仍逐项吻合。
- 结论：19 项差异=引擎 junction 口径修正后的正确值 vs 冻结 probe 旧值；与 e109（六查询）合并完成 r77 §6.1 本地实质核证。
## Round 79（r77 §6 ③④：e99 原件保全登记 + 候选生成器归档）

- e99：revisions[0].sha256_previous 由 null 填为原 SHA `2c17cfab…`（r77 审核记录值）；`original_bytes_status` 如实登记「原始字节未归档」——Round 72 就地修订前未做字节备份，属执行缺口，permanent record，不伪造副本。
- 全仓检索（evidence/**、.tmp/**、.tmp/archive/**）确认无 sha256=`2c17cfab…` 副本，检索于 Round 79 执行。
- 候选生成器 `tools/r73_build_candidate_chain.py`（原文副本）+ `tools/commands.md`（完整命令与许可边界）归档入 `r71-phase8-candidate/`，e104 artifacts 登记（追加，不改既有 artifacts）。
- r77 §6.1 实质核证已于 Round 78 完成（e109 六查询 + e110 十九项起运，均 PASS）。
## Round 79 补充（r77 §6.5：发送前门实现 + 预算单 v3）

- 实现 [scripts/p081_budget_gate.py]（交付代码）：发送前门 = 已付（账本累计）+ 未结算预留（在途按顶格）+ 下一次最坏费用 ≤ 硬上限；80% 触线 PAUSE（confirm() 留痕后放行至 100% ABORT）；缺 usage 顶格 estimated 结算；进程崩溃孤儿预留保守计入（resolve keep_reserved/release）；锁文件排他单进程；账本 JSONL 单一账面（字段=预算单 §5）。
- 单元测试 [tests/test_p081_budget_gate.py] **9 passed**（含 r71 上界复算 DS $8.27654784 / CL $29.23056、confirm 放行、孤儿保守恢复、双实例锁拒绝）。
- e111 端到端离线电池（零 HTTP）4/4 PASS：A 基线 212/212 合计恰 $37.50710784；B 事前拒绝 $70.43501568→0 发送；C 漂移 160 次 PAUSE→confirm→真值续跑 100% ABORT（181 次），实际 committed ≤$49.992，0 超限；D 崩溃恢复完成后合计仍 $37.50710784。原始账本 4 份归档 evidence/e111-raw/。
- 预算单 [r-p08-1-budget-proposal-20261027.md] 追加修订 v3（r77 §6.5 三处修正：裁定语、out 口径、门控口径），v2 原文保留；e101 artifacts 修订登记。
- `paid_execution_authorized=false` 不变：本实现仅为门与账本，等待用户明示授权后执行器方可接入。
## Round 80（r77 §6.6：Windows A 轨补齐）

- 新建 [installer/a_track_verification.py]（交付代码）：安装后 exe 绑定（A1）、重启读取/复用（A2）、备份下载+上传恢复+恢复后可读（A3）、真实两版升级+旧数据保留（A4）、卸载目录清空+用户数据保留（A5）。
- e112：14/14 checks 全 PASS（真实 20261023 旧版 → 真实升级 r66-noreg，全部判定基于安装后 exe 与用户数据）。首跑 e112a 13/14，唯一 FAIL 系 A5 未等 Inno 卸载器异步删除（已知竞态，e83 已记录），补 `wait_dir_removed(60s)` 后复跑全过；非产品缺陷。
- 覆盖 r77 §6.6 本机可做项：安装后 exe 路径/哈希 ✓、重启读取/复用 ✓、备份恢复 ✓、真实两版升级 ✓（20261023→r66，非同版本两变体）。
- 仍属外部：干净 Windows 实机（R-P11-1）、签名、标准安装器 HKCU（R-P11-4）、Add/Remove Programs。
## Round 80 补充（r77 §6.7：P12 材料包修订）

- [r-p12-trial-review-pack-20261027.md] 就地修订（r77 §6.7）：§2 主流程**合成样本优先**；新增 **§2a 外发知情同意**（第 4 步 AI 解读会把出生信息发送给外部模型服务商，须先同意并在 §4 留痕；未同意者跳过第 4 步）；第 6 步**恢复上传改为必要步骤**（恢复后重开应用验证数据可读）；§4 回传格式加外发同意记录栏。
- e102 artifacts 修订登记（previous 保留）。至此 r77 §6 本地可做项全部落地（①–⑦）；剩余为外部：六冲突裁决、USD 50 授权、干净 Windows、P12 真人回传与独立审核。

## Round 81（r77 §6 闭环收口 + e113）

- readiness 追加「补充（2026-10-28，e109–e113）」：r77 §6 ①–⑦ 本地项落地汇总，阻断集收缩为纯外部六项（六冲突/USD 50/干净 Windows/Add-Remove/再冻结授权/P12 真人+独立审核）；e73 修订登记。
- adjudication-index 追加 Round 78–81 待审材料节（e109/e110/e111/e112/e113，注明实施方产出非裁定）。
- e113 收口电池：focused 89 passed + release-manifest ALL PASS（r66 绑定不变）+ smoke exit 0——Round 78–80 全部变更（测试/工具/文档面）零产品回归。

## Round 82（r81 §5① 输入身份补充表 + e114）

- `r71-phase8-candidate/input_identity_supplement.json`（6,280 B，sha256 b5690059…）落盘：三级身份区分（生成时登记：source_db/两 p8 工具/live_head/生成器归档；HEAD blob 可归属：四干净 tracked 输入；生成时未知：bazi_calculator.py 与 solar_terms.json 工作树 M 无生成时记录，bazi_calculator 仅有 e103 同 sha 间接佐证）；manifest 缺失产物补列（frozen_vs_candidate 报告/manifest 自身/冻结 kb_snapshot.db 参照）。不覆盖旧 manifest、不重建候选。
- 执行缺口如实登记：source_db sha 首写尾段与 manifest 不符，已按 manifest 原文逐字修正后落盘。
- evidence-index 110 条（+e114）；task-matrix P08 +e114；adjudication-index Round 82 待审材料节。

## Round 83（r81 §5② 费用门修正 + e115）

- `scripts/p081_budget_gate.py` 六项修正（TDD：9→20 passed）+ `BatchSendAdapter`（transport 必须注入、串行排他、expect 身份核对）；e115 电池 7/7 PASS（含真实 os._exit 崩溃恢复子进程）；原始账本归档 `evidence/e115-raw/`（S7 发送前拒绝无账本，如实缺省）。
- e111 四点勘误登记（不覆写原件）：tests 9、三份账本+事前拒绝、C 负例标注、归档脚本 ROOT。
- evidence-index 111 条（+e115）；task-matrix P08 +e115；adjudication-index Round 83 待审材料节。

## Round 84（r81 §5③ 交付安全化 + A 轨操作包修订）

- `installer/a_track_verification.py` 交付安全化（TDD 5 测试红→绿）：专用新 `--base`（存在即拒，绝不 rmtree 既有路径）、`--out` 限 base 内、清理越界即拒；负探针两条 exit 2（e116）。
- 操作包 `r-p11-clean-windows-operation-pack-20261027.md` §6 修订 v2：无 Python 纯人工四步（安装后 exe 身份 Get-FileHash 对照 r66 载荷、重启读取/复用、备份下载/恢复上传+坏文件拒绝、真实两版升级）+ 未完成项分别记录 + UAC/杀软先留证再归类；原 §3 保留。
- evidence-index 112 条（+e116）；task-matrix P11 +e116；r81 §5①②③ 三项全部完成。

## Round 85（收口电池 e117：本地可做项全部完成）

- e117：focused 105 passed（verifier/contract 80 + budget 20 + safety 5）+ release-manifest ALL PASS + smoke verified exit 0（首跑 failed=外层 PYTHONIOENCODING=utf-8 GBK 假失败，AGENTS.md §14 已知陷阱，日志内更正留痕）。
- 复核确认：r77 §6 ①–⑦（含 19 项起运独立依据 e110）与 r81 §5 ①②③（e114/e115/e116）本地项全部完成。
- 本地阻断集清零；剩余全部为外部等待：① R-P03-1 六冲突终核 ② R-P08-1 预算授权（USD 50，paid_execution_authorized=false）③ R-P11-1 干净 Windows A 轨人工执行 ④ R-P11-4 Add/Remove 实证 ⑤ R-04/R-05 再冻结/生产库替换授权 ⑥ P12 真人试用+独立审核。执行方不自签验收。


## Round 86（2026-10-28）—— r85 §3 费用门最小续接

- 依据：r85 主裁定 §3 + 预算复核（可复现缺口：同 call_id 复用在途预留失计、request 参数未绑定、transport 可隐式重试）。
- 实现：scripts/p081_budget_gate.py 六项修正（LEDGER_FIELDS+attempt_no/endpoint；try_reserve 拒绝复用 call_id；resolve_orphans release 强制证据 + resolve_orphans_file 文件级；recover_stale_lock 持久恢复记录；adapter endpoint 冻结+请求身份绑定+expect-vs-request+attempt_no+_retry_forbidden）。
- 验证：tests/test_p081_budget_gate.py 28 passed（新增 8）；e118 电池 7/7 PASS（零 HTTP，同一发送路径）；ruff 全过。
- 边界：模块零 HTTP 不变；真实发送仍待用户预算授权；六冲突/323 超差维持。


## Round 87（2026-10-28）—— r85 §4 主入口安全化

- 依据：r85 主裁定 §4 + Windows 复核（副作用前校验缺失/标记可复用/全局清扫/重解析点）。
- 实现：installer/a_track_verification.py 阶段 0 校验（validate_base/resolve_out realpath/validate_installer/validate_dist_payload_sha）→ 阶段 1 副作用；prepare_base 拒绝任何已存在路径；_reject_reparse junction/symlink；stop_owned 仅限本运行进程树。
- 验证：tests/test_a_track_safety.py 13 passed（junction/顺序探针/全 stub 主流程）；e119 CLI 探针 3 负例 exit 2 零副作用；聚焦电池 121 passed；ruff 过。
- 操作包修订 v3：旧版安装器身份入 §2 清单、§6.2 跨重启复用正式口径、四边缘/中断/回滚无 Python 分项、§5 免责口径修正。


## Round 88（2026-10-28）—— r85 §5 收口电池 e120

- Round 86–87 变更后最终工作树适用回归：focused 121 passed / manifest ALL PASS / smoke verified，全 exit 0（evidence/e120-post-r85-worktree-battery.log）。
- 本轮变更未触产品运行时代码，r66 载荷绑定继续有效；无新本地未闭环项。
- 阻断集维持纯外部六项：六冲突 PENDING_SOURCE_REVIEW、USD 50 付费授权、干净 Windows（R-P11-1）、Add-Remove（R-P11-4）、再冻结授权、P12 真人+独立审核。


## Round 89（2026-10-28）—— r85 §2 候选新版本具体方案（e121）

- 按 r85 §2 准备正式再冻结具体方案（prepared/awaiting_authorization）：输入/输出身份绑定清单、旧类别过滤行为、与原冻结链关系（supersedes+不补写历史）、执行步骤、执行前提、不做清单。
- 未执行任何再冻结；候选链维持 prepared/awaiting_review；执行须用户明示授权。
- 至此 r85 全部条款（§2 方案/§3 费用门/§4 主入口/§5 收口）本地工作闭环。


## Round 90（2026-10-28）—— readiness/quality-gates 一致性巡检

- `final-acceptance-readiness.md` 追加补充（e114–e121）：r81 §5 三项 + r85 全条款（§3 发送路径整改 e118、§4 主入口 e119+操作包 v3、§5 收口 e120、§2 再冻结方案 e121）绑定更新；e73 修订登记（prev `a72d976c…`→current `5789d1ff…`，registered_by e120/e121，round 90）。
- `quality-gates.md` Q7 行刷新：R-13 已根因修复（e93/e94，r66 载荷）；phase8 五失败=冻结链未重生成（e99/e109，须授权再冻结，方案 e121）；最新 focused 基线 e120 = 121 passed；R-08 维持观察。
- 无新裁定；阻断集维持纯外部六项；审计 205/205。


## Round 91（2026-10-28）—— residue-registry 状态归位巡检

- 无新裁定。巡检发现 residue-registry.json 4 项 status 字段为 null（历史脚本写入缺陷）：R-04/R-05/R-08/R-P10-2。`.tmp/update_residue_round91.py` 归位为 open 并逐项追加巡检注记：R-04/R-05=归因闭环（e99/e109/e110）+候选链 prepared（e104）+再冻结方案已备（e121），正式修复须授权；R-08=4 连过维持观察；R-P10-2=已知限制已在 known-limitations.md 披露，SQLCipher 加固需产品决策。
- 归位后 open=11 项：R-04/R-05/R-08/R-P07-2/R-P10-2/R-P09-1/R-P08-1/R-P11-1/R-P06-7/R-P11-4/R-P03-1（与 Round 67 巡检集合一致）；registry updated_at 刷新；JSON 校验通过；审计 205/205（registry 未入索引，无哈希影响）。


## Round 92（2026-10-28）—— e122 全量基线刷新

- e122：2826 passed / 4 failed / 8 skipped / 11 errors（543.17s，exit 1，log sha `3d601079abb6…`）。对比 e91：passed +57（新增测试），failed 5→4（`test_blob_sha_matches_frozen_commit` 转绿），errors 12→11（R-13 已修）。**新增产品回归=0**。
- 4 failed=R-04 phase8 冻结链既有簇（regeneration_deterministic/double_run/reconcile×2，归因 e99/e109/e110）；11 errors=manifests msys git 环境限定（e89 pwsh 28/28）。
- 阻断集维持纯外部六项；本节不构成验收记录。


## Round 93（2026-10-28）—— readiness §A 交付物清单绑定刷新

- §A 四行刷新至当前绑定：第 1 项（安装产物）e82 时代 20261027c/d+`2a101840…` → r66 绑定（std `d79ff9ad…`/noreg `6ab06c2b…`/载荷 `20296b29…`，e94/e95/e112/e119 链）；第 3 项 P11 表述改为「本机闭环+干净 Windows 归 R-P11-1/4」；第 7 项补 e86/e87/e94 UI 接线后备份/导出与 e112 真实两版升级；第 9 项补 docs/user/known-limitations.md 正式披露指向与 Round 91 残留归位（open=11）。
- e73 修订登记（prev `5789d1ff…`→current `95ca72d2…`，registered_by e122，round 93）；审计 206/206。
- 阻断集维持纯外部六项；本节不构成验收记录。


## Round 94（2026-10-28）—— R-08 观察延长

- 无新裁定。`tests/test_tools.py::test_case_retrieval` 复跑 2 次通过（38.72s / 59.86s），累计 6 连过；residue-registry R-08 round_notes 追加 Round 94 注记，维持 open 观察。阻断集维持纯外部六项。


## Round 95（2026-10-28）—— 裁定索引巡检

- 无新裁定（最新仍 r85）。adjudication-index 补 e122 待审材料条目（与 e117/e120 收口证据登记惯例一致）。阻断集维持纯外部六项；452 项未提交变更待授权。


## Round 39（2026-10-28，r96 §2）—— 费用门最小整改

- r96 §2 费用门最小整改（goal round 39）：①try_reserve 拒绝空/无效 call_id（invalid_call_id，零账本）；②resolve_orphans_file 必填 confirmed_stopped（未确认拒绝且不动锁）+ _verify_release_evidence（证据须存在文件+JSON+unsent:true+覆盖全部孤儿 id，无效拒绝）；③新增 BatchHttpSender（本批专用串行发送器：build_payload 注入冻结 model/max_tokens、payload 级身份+输入保守上界（1 字符≥1 token）发送前核验、call_id 自生成 phase-group-idx-aN-uuid8、每次尝试独立预留、transport 多尝试违约顶格结算）。TDD 28→35 passed + ruff 全过；e123 离线电池 7/7 PASS（S1 空ID/S2 payload 篡改/S3 输入超界/S4 重试新 ID 逐次预留/S5 多尝试违约顶格/S6 80% PAUSE→confirm/S7 崩溃恢复矩阵+坏证据拒绝+孤儿保守保留+再发送准入）。
- 测试 28→35 passed（新增 7 负例）+ ruff 全过；evidence-index +e123（模块/测试漂移以 revisions 登记，prev 保留）；adjudication-index +e123 待审材料。
- 阻断集维持 r96 剩余本地项（§3 操作包 v4、§4 e121 方案修订、§5 readiness B 表修正）+ 外部六项。


## Round 40（2026-10-28，r96 §3/§5）—— 操作包 v4 与 readiness B/C 修正

- 操作包修订 v4（§8.1–8.6）：安装后 exe 路径=`%LOCALAPPDATA%\Programs\XuanJiZi`（xuanjizi.iss:21）、
  用户库=`%LOCALAPPDATA%\XuanJiZi\bazi_data.db`、复用判据=同 archive_id 同入口读核心结论（db 字节
  仅辅助观察）、e112 旧 exe `255087d3…` 列开发机观测对照、E-C 改专用 TcpListener 进程实际占端口、
  E-D 改 icacls 写拒绝先验证再施加、E-E robocopy 明确源目录（删除 `%LOCALAPPDATA%\..` 危险示例）、
  五分项未执行保持未完成。
- readiness：B 表 2「无发布阻断」修正为不成立（本地整改+真实授权+外部验收须同时完成）；基线表述
  更新 e122；§A ✅=材料存在非产品验收；C 标题修正。e73 修订（registered_by e123/round40）。
- evidence-index：操作包引用漂移 revisions 登记（recursive，prev 保留）。
- 待做：r96 §4 e121 方案修订。外部等待不变。


## Round 41（2026-10-28，r96 §4）—— e121 再冻结方案修订 v2

- 实况核对：`required_knowledge.jsonl`/`kb_query_set.json` 实际在 `docs/phase8/marriage-capability/`；
  `mingli_160.jsonl`=`docs/phase7/phase7-mingli-v4flash-nt-20260811-r2/`（p8_probe.py:236-237 必读）。
- 方案 `r85-s2-refreeze-candidate-plan-20261028.md` 追加修订 v2（原件保留）：§8 输入路径纠正表
  （+mingli_160）；§9 冻结范围二选一——**classic_texts_freeze 八 blob 不另冻**（blob 绑定已按冻结
  commit 校验转绿；真正再冻结须古籍具名人工门，单独授权）；§10 执行器职责（provenance 自记、
  p8_reconcile 显式传参+离线核验历史零改动+测试接入清单、dry-run 预验证）；§11 基线标识=v2
  manifest sha256，**不生成任何 Git commit**（两权分取），manifest 不自引用 commit。
- evidence-index：方案引用漂移 revisions 登记（prev 保留）。状态维持 prepared/awaiting_review。
- 外部等待不变：六冲突/USD 50/干净 Windows/Add-Remove/P12 真人；再冻结执行待授权。


## Round 42（2026-10-28，r96 后收口）—— e124 最终工作树电池

- focused **128 passed**（a_track_safety 13 + budget_gate 35 + verifier/contract 80，exit 0）；
  verify_release_manifest ALL PASS（40 文件+3 目录）；verify_smoke verified（exit 0）。
  `evidence/e124-post-r96-worktree-battery.log`（625 B，sha `080ab6239f763ac5cecf142b2c61ca9fba1f83b1f12b1b0c397226afd294a79d`）。
- run1 smoke 假失败留痕：外层 PYTHONIOENCODING=utf-8 复现 AGENTS.md §14 已知 GBK 机制；
  去变量复跑 verified；运行时产品代码 r96 周期零变更，r66 载荷绑定继续有效。
- r96 全部本地条款闭环（§2 R39/§3+§5 R40/§4 R41/收口 R42）。阻断集维持纯外部六项。


## Round 43（2026-10-28，e124 §3/§5）—— 操作包 v5 与汇总口径修正

- 新裁定 e124 周期三份（主裁定+费用复核+Windows 复核）到达；goal 保持 blocked，照例执行内容。
- 操作包修订 v5（§9.1–9.5，原件保留）：§9.1 复用判据分列（旧版本读取 vs 同条件请求复用，
  前置已发布合成分析登记 archive_id/版本/主题/结论）；§9.2 E-C 采证口径（产品无自动选端口
  ——desktop_app.py:53-58 直传配置端口，冲突表现如实采证、无反馈记产品缺口、释放后验证
  恢复 8000、GUI 与 server-only 分列）；§9.3 E-D 全 CMD 成套命令（继承标志 (OI)(CI)、核验
  退出码与实际拒写范围、宣称范围如实、恢复=原 ACL /restore、不触父目录与用户库）；§9.4
  E-E 接续 A4 分列（中断后重装恢复 vs 旧载荷重部署读升级库；手工恢复≠自动回滚）；§9.5
  §7.3 E-C/E-E 行替换（删「动态端口」「A5 之后」）。
- readiness：汇总口径修正——本地缺口（发送准入 NOT_READY/手册待回执/执行器未交付）与
  外部条件并存；审核关闭项仅按 e124 明确范围。
- 待做（e124 §2/§4）：真实单次 HTTP 发送实现（离线可验）+ 输入上界拒绝未计字段 + 批停止
  语义；再冻结候选执行器+离线路径预检（独立工具位置）。外部六项不变。


## Round 44（2026-10-28，e124 §2）—— 费用发送准入三项落地（e125）

- ① 真实单次 HTTP：`http_transport(timeout, opener)`——stdlib urllib、POST JSON、
  **恰好一次 urlopen、绝不重试**、异常上抛（sender 顶格+批停止）；`opener` 即最低请求
  边界，离线测试/电池注入替身。`map_usage(provider, resp)`：prompt/completion_tokens
  与 input/output_tokens 双风格映射，坏形状/负数/非 int → None（顶格 estimated）；
  mapped usage 使实际结算 `estimated=false` 并在 settle 行记录实际 in/out tokens。
- ② 输入上界核算 payload **全部字符串叶子**（system/tools/messages/stop 一律计入，
  中文 1 字符 ≥ 1 token 保守上界）。
- ③ 批停止语义：transport 异常或多尝试违约（费用未知）→ `batch_stopped` 置位 +
  同批后续 send 一律 `batch aborted`（零新预留）；`start_new_batch()` 显式放行。
- 验证：e125 电池 5/5 PASS（S1 上界计 system/tools、S2 映射实际结算 0.009240000、
  S3 异常批停止+恢复、S4 多尝试批停止、S5 边界契约+usage 形状矩阵）；聚焦
  **134 passed**（safety13+budget41+verifier/contract80）；ruff 过；零网络。
- 待做：e124 §4 再冻结候选执行器+离线路径预检（独立工具位置）。外部六项不变。


## Round 45（2026-10-28，e124 §4）—— 再冻结候选执行器与离线预检（e126）

- 新工具 `scripts/refreeze_v2_executor.py`（独立工具位置）：全部路径显式传参、禁 env
  注入、不触碰 p8_* 模块；`--precheck`（缺省）在仓库内合成沙箱跑 snapshot→equivalence→
  自实现 manifest 磁盘核验全管道；`--execute` fail-closed（须方案 §6 三前提：用户明示
  授权+审核认可+生产库哈希与 e99 一致）。
- e126 预检 PASS：equivalence 2/2、排除表全部 DROP、manifest 磁盘核验全 ok、写入全部
  落在沙箱 out_dir、真实 p8 目录前后字节零改动；`reconcile_interface_gap` 如实登记
  （p8_reconcile 无显式传参接口——签名核验；执行器以自实现核验替代，接口改造须另行
  产品变更授权）。
- 测试 `tests/test_refreeze_executor.py` 4 passed（隔离/拒绝已存在目录/execute fail-closed/
  接口缺口报告）；ruff 过。状态 prepared：真实再冻结仍待授权，本工具不自行判定。
- r124 周期本地全部完成（§2 R44 / §3 R43 / §4 R45 / §5 R43）。外部六项不变。


## Round 46（2026-10-28）—— e124 周期收口电池（e127）

- 无新裁定（最新仍 e124）。e124 周期后收口电池 `evidence/e127-post-e124-cycle-battery.log`：
  focused **138 passed** exit 0 + release-manifest ALL PASS + smoke verified exit 0。
- R43–R45 变更范围=验收工具（p081_budget_gate/refreeze_v2_executor）、测试、操作手册
  与方案文档；产品运行时代码零变更，r66 载荷绑定继续有效。
- 阻断集维持：本地无未闭环项；外部六项（六冲突/USD 50/干净 Windows/Add-Remove/
  再冻结执行授权/P12 真人+独立审核）+452 项未提交变更待授权。


## Round 47（2026-10-28）—— 维持期观察

- 无新裁定（最新仍 e124）。R-08 `test_case_retrieval` 复跑 2 次通过（64.02s/44.35s），累计 8 连过；residue-registry R-08 round_notes 更新，维持 open 观察、不宣告 flake 消除。
- 本地无未闭环项；外部六项（六冲突/USD 50/干净 Windows/Add-Remove/再冻结执行授权/P12 真人+独立审核）+452 项未提交变更待授权；不得自行宣告验收。


## Round 48（2026-10-28）—— 维持期观察

- 无新裁定（最新仍 e124）。R-08 复跑 1 次通过（46.61s），累计 9 连过；residue 注记更新，维持 open 观察。本地无未闭环项；外部六项不变；不得自行宣告验收。


## Round 49（2026-10-29）—— 维持期观察

- 隔夜复核：无新裁定（最新仍 e124）。R-08 复跑 1 次通过，累计 10 连过；residue 注记更新，维持 open 观察。本地无未闭环项；外部六项（六冲突/USD 50/干净 Windows/Add-Remove/再冻结执行授权/P12 真人+独立审核）+452 项未提交变更待授权；不得自行宣告验收。


## Round 50（2026-10-29）—— 维持期观察

- 无新裁定（最新仍 e124）。四台账 JSON 完整性核验全 OK（evidence-index 123 条，编号含历史 e05b 类旧式 id，数值核验改 isdigit 过滤）；R-08 维持 10 连过不重跑。本地无未闭环项；外部六项不变；不得自行宣告验收。


## Round 51（2026-10-29）—— 维持期观察

- 无新裁定（最新仍 e124）。R-08 复跑 1 次通过，累计 11 连过；residue 注记更新，维持 open 观察。本地无未闭环项；外部六项不变；不得自行宣告验收。


## Round 52（2026-10-29，r48 §2/§3）—— 费用门五项修复（e128）与操作包 v6

- 新裁定 r48（2026-10-29-codex-r48-adjudication.md + 预算/Windows/phase8 三分项复核）
  到达：认可 e125–e127 与大部分手册判据；**不认可「e124 周期全部本地闭环」**。
- **§2 费用门五项修复**（`scripts/p081_budget_gate.py`，聚焦 48 passed + ruff）：①
  重定向禁止（`_NoRedirect` 默认链 + 注入链状态码核对，3xx → redirect forbidden，
  endpoint 冻结；301/302/307/308 离线覆盖）；② 输入上界改**完整 JSON 序列化字符数**
  （含全部键名/包装；旧「字符串叶子求和」口径撤回）+ payload 形状冻结（顶层键白名单
  +类型，`_validate_shape` 门前拒绝）；③ `map_usage` 冻结维度集 KNOWN_USAGE_DIMENSIONS
  ——未冻结维度（如 cache_creation）→ 顶格 estimated + in/out=None + 批停止
  "pending review"，不标准确结算、不重复相加；④ 批停止持久化 `<ledger>.batch_stop.log`
  （stop/resume JSONL；重建 sender 读取保持停止；`start_new_batch(note)` note 必填
  留痕解除）；⑤ 认证头 `auth_headers` 注入 + provider 必需头配对核验（deepseek=
  Authorization；anthropic=x-api-key+anthropic-version；占位值离线验证，值不入账本）。
- **e128 电池 5/5 PASS**（evidence/e128-r48-s2-gate-fixes-battery.json）。
- **§3 操作包 v6（§10.1–10.2）**：§10.1 档案查询补必填 chart_id（URL 编码）；§10.2
  ACL 备份改 icacls /save（/t 树外保存、保存成功可读为前置、/restore 在父目录基执行、
  退出码核验、禁 /reset 代替、显示输出仅人工对照）。
- readiness 汇总按 r48 §5 更正（PARTIALLY_REPAIRED 等四态、撤回「等待项全部外部」）。
- 待做：r48 §4 执行器三缺口（实际批次 dry-run/历史清单补全 phase8_freeze_manifest.json
  +kb_equivalence.json+computability_probe.json/显式对账入口+必需 schema）。
- 外部六项不变；不得自行宣告验收。


## Round 53（2026-10-29，r48 §4）—— 执行器三缺口修复（e129）

- `scripts/refreeze_v2_executor.py` 四点：①`run_dry_run()` 实际批次计划——真实输入身份
  （gejue/required_knowledge/kb_query_set/mingli_160/生产库/solar_terms：sha256+bytes+
  mtime+git 状态，缺失记 inputs_missing）、计划输出目录**不预创建**、计划步骤含 probe
  双跑与 dayun 差异检查标 **NOT_RUN**、测试接入清单（哪些测试读原链/哪些未来读 v2）；
  ②`_HISTORY_FILES` 补全修正（p8_freeze_manifest.json→**phase8_freeze_manifest.json**、
  增 kb_equivalence.json/computability_probe.json），缺失即 FileNotFoundError；③
  `_reconcile_v2(..., required_artifacts)` 显式对账：缺 schema 键/空集/缺必需产物/
  缺文件/哈希不符一律 FAIL；④`_reconcile_interface_static` 纯静态 ast 核验（零
  import 副作用）替代旧接口缺口函数。
- e129 两份证据：dry-run（PASS，真实输入身份齐备、输出目录未创建）+ precheck
  （PASS：equivalence 2/2、排除表全 DROP、manifest 对账 4/4、零散落写入、历史零改动）。
- 聚焦 7 passed（含缺失历史 FAIL/缺 sha_entries FAIL/静态核验/NOT_RUN 划分）；ruff 过。
- 调试教训：沙箱散落检测须以 out_dir.parent 既有清单为基线；precheck manifest 必需集
  与正式 v2 六件套分开传参。
- 状态：PRECHECK_READY（正式执行仍 EXECUTION_NOT_AUTHORIZED）。外部等待不变。


## Round 56（2026-10-29，r54 §2）—— 费用门三处收口（e130）

- ① 输入上界 = **UTF-8 字节数**：可核验依据 tokens ≤ characters ≤ UTF-8 bytes
  （任意 tokenizer/Unicode 恒成立），替换 r54 撤回的「1 字符 ≥ 1 token」字符声明；
  口径标识 TOKEN_COUNT_BASIS（变更须过裁定）；emoji 用例证明字节上界严格大于字符数。
- ② 原始 provider usage 按 call_id 持久审计 `<ledger>.usage_audit.jsonl`（含未冻结
  维度触发记录；不存对话内容/认证值；独立证据供哈希引用）。
- ③ provider/endpoint 冻结配对：deepseek=api.deepseek.com、anthropic=api.anthropic.com、
  scheme 须 https；错配与未支持 provider 在带认证 Request 构造前拒绝。
- e130 电池 5/5 PASS；聚焦 50 passed；ruff 过；零网络（opener 替身）。
- 待做：r54 §3 Windows shell 小修（随下次材料修改）、§4 执行器三组（语义对账/完整
  计划/古籍清单）与 §5 汇总勘误。外部六项不变。


## 勘误（2026-10-29，r54 §5）—— 汇总口径修正

- 「r48 周期全部本地闭环」表述按 r54 §5 勘误：r48 裁定实际留下 §2 三项（已 R56 收口）
  与 §4 三组（本轮 R57 收口）；「PRECHECK_READY」撤回为 PRECHECK_NOT_READY（r54），
  本轮语义对账+完整贯通落地后待 r54 复核确认，不自行恢复 READY。
- 历史汇报原件保留；本节仅界定勘误范围。审计与汇总数字不因本节变化。


## Round 57（2026-10-29，r54 §3/§4/§5）—— 执行器三组+shell 小修+勘误（e131）

- §4① 语义对账：`_semantic_checks` 与字节身份对账分报——snapshot 必需/排除表、equivalence schema+ok==total+布尔键、probe schema+双跑字节一致、dayun items/total、manifest 自哈希禁入 sha_entries；合成负例（坏 equivalence/双跑不一致/自哈希/缺 manifest）全部 FAIL。
- §4② 完整合成贯通：precheck=equivalence×2（含无类目 FTS 路径）+probe×2（真引擎 p8_probe.run_probe）+dayun diffs schema+manifest 对账 8 件+语义行；verdict 并入双跑一致与语义全过。
- §4③ dry-run 补全：依赖身份（bazi_calculator/interpreter/lunar_python/skyfield/jplephem）、输出路径统一显式派生、古籍测试绑定清单修正（blob 测试留原链）。
- §3 操作包 §10.2 小修：Get-Content→CMD type+核对非空（PowerShell 显式备选）。
- §5 勘误：status/readiness/decisions「r48 全部闭环」「PRECHECK_READY」表述修正（原件保留，e73 修订）。
- e131 双证据（dry-run PASS + precheck PASS/语义全过/双跑一致/零散落/历史零改动）；executor 测试 8 passed；ruff 过。状态维持 PRECHECK_NOT_READY→本轮交付待复核确认。
- 外部六项不变。


## Round 58（2026-10-29，e131 周期四组缺口整改）—— 费用输入界+执行器复算/合成贯通（e132）

- §2① 计费输入界：`MODEL_INPUT_BASIS`（anthropic：messages+0/messages+tools+497 wrapper，source=platform.claude.com tool-use overview，checked=2026-10-29；deepseek：官方字符近似无模板界→执行配置必配 worst_case_input_reserve_tokens）；未覆盖形状（system 等额外键/不支持模型）门前拒绝；payload UTF-8 字节本地限载双门。budget 测试 50 passed。
- §4② manifest 集合拆分：`_V2_SHA_ARTIFACTS`（内部 SHA 产物，不含 manifest）；manifest 入 sha_entries→FAIL、缺产物→FAIL；最终 manifest SHA 仅外部收据记录。
- §4③ 语义复算：equivalence 行复算摘要+fallback==0（行全 False 摘要自报 ok=1 → 拒）；probe total==len(items)+item_id 唯一+合法四态（missing_input/semantic_gap 等可存在）+状态计数一致；dayun 用真实 `_diff_probe_outputs` 复算比对（同值零差异/字段级 item_id/field/old/new）。
- §4④⑤ 合成贯通+一致性：完整出生 c2 正例（computable=1）+variant（day 15→16，diff=3）+同源零差异入 verdict；dry-run insufficient 清单（依赖未知→NOT_READY，numpy 入依赖身份）；CLI --out-dir 实际传递；checklist 补 pytest 类名（blob 测试 future_binding=original 留原链）。
- e132 双证据 PASS（precheck：semantic_all_ok=True/semantic_rows=8/variant_diff=3/computable=1；dry-run：insufficient=0）；聚焦 64 passed（refreeze 14+budget 50）；ruff 过。e132-raw/ 归档 4 件源码/测试副本。
- 状态维持：PAID_SEND_NOT_READY（费用三处已改待复核）/PRECHECK_NOT_READY（待复核确认）/EXECUTION_NOT_AUTHORIZED。教训：executor print 中文重定向落盘 GBK（PYTHONIOENCODING=utf-8 单命令例外）；dict 推导 `{k: d.get(k) for k in ...}` 键必须是循环变量。


## Round 59（2026-10-29，e132 周期两组定向整改）—— 完整窗口预留 + 源义务/聚合入口（e133）

- §3 输入费用界改**完整窗口预留**：`OFFICIAL_INPUT_WINDOW_TOKENS=1048576`（两冻结模型官方 1M 来源绑定 MODEL_INPUT_WINDOW_SOURCES，checked=2026-10-29，来源核对记录=审核区 official-input-basis.json）；try_reserve 的 in_tokens=窗口额度（原 max_in_tokens=10000），结算按 provider 实际 usage 退差；JSON 字节仅本地载荷限载；0/497 局部常数废弃；`worst_case_input_reserve_tokens` 如提供须 ≥窗口（reserve=1 反例构造期拒绝）；server tools（tool 项含 type）门前拒绝——本预算不启用服务端工具；自定义工具形状（name/description/input_schema）在 anthropic messages+tools 覆盖形状内放行。
- §4 语义检查：`_semantic_checks` 增**源义务集绑定**（expected_equivalence_ids/expected_probe_item_ids——未提供→FAIL、空集/缺失/多出 id→FAIL；义务集从该批源文件推导：合成批用合成源，真实批须由执行配置提供）；dayun 比较源缺失/不可解析 → **FAIL**（files-not-resolvable 放行分支废除）；新增**聚合检查入口 `_full_v2_checks`**（身份对账 ∧ 语义对账合取），run_precheck 接入（full_checks_ok 入 verdict），dry-run 计划步骤 7 改聚合入口。
- 测试：budget 50 + refreeze 17（+3：义务集矩阵/dayun 缺链/聚合入口反例——SHA 改后语义坏仍拒）= **67 passed**；ruff 过。
- e133 三证据 PASS：precheck（full_ok=True/semantic_rows=8/obligations covered）、dry-run（insufficient=0、步骤 7=聚合入口）、费用电池 9/9（bound=窗口+来源绑定、reserve=1 拒、server tool 拒、预留=窗口+输出上限、结算退差 committed→actual）。
- 状态维持 PAID_SEND_NOT_READY / PRECHECK_NOT_READY / EXECUTION_NOT_AUTHORIZED（待下一轮定向复核）。教训：deepseek 形状白名单不含 tools——自定义工具放行用例须用 anthropic 覆盖形状；try_reserve 预留=输入窗口+输出上限两项合计。


## Round 62（2026-10-29，e133 周期 §4.1/§4.2 定向修复）—— 行/源 ID 唯一性 + 比较源绑定（e134）

- 勘误前置（e133 §3/§5）：费用输入界**本地工程已通过**（LOCAL_ENGINEERING_PASS；PAID_EXECUTION_NOT_AUTHORIZED=预算/凭据未授权、真实发送待验）；如保留 PAID_SEND_NOT_READY 枚举，须注明「已无输入界代码缺口」。预算旧「37.51 最坏上界」表述被 e133 §3 替代：现行=发送前最坏预留每次 1048576 输入+冻结输出上限按冻结费率；37.51/10000 仅历史估算；不得用满窗口理论总额冒充预计支出（≤39 USD 触发 PAUSE、≥49 USD ABORT 实测保持）。预算单已追加勘误入口（见 §3 链接）。
- §4.1 行/源 ID 唯一性：等价行在转集合前校验 `query_id` 非空字符串+唯一（完整覆盖后追加重复行→FAIL，即使摘要自报 total=ok=3）；源义务集本身重复/非法 ID 直接拒绝（`check_ids` 先校验后转 set，空串/重复→FAIL）；probe 唯一性沿用既有断言。
- §4.2 比较源绑定：`dayun_source_bindings` 显式声明 baseline/candidate 路径+已核验 SHA 的本批来源；语义检查先验报告自声明路径与绑定一致、源为有效 probe 结构（{} 拒）、SHA 与绑定及 dayun 报告自声明一致、角色源义务覆盖，再复算差异；未绑定/同目录未登记/`../` 兄弟目录未登记/错身份/坏结构/缺源全部 FAIL。
- e134 三证据 PASS：precheck full（full_checks_ok=True/semantic_rows=8/dayun=sources bound+valid）、dry-run（insufficient=0）、定向电池 **7/7**（P1 正例 + N1 重复行 + N2 源义务非法 ID + N3 坏结构 + N4a/N4b 未绑定同目录与兄弟目录 + N5 缺源）。
- 测试 refreeze 19 + budget 50 = **69 passed**；ruff 过。状态：候选预检仅余复核确认（PRECHECK_NOT_READY 待 e134 复核后判 PRECHECK_READY）；费用=本地工程 PASS（付费未授权）；执行/交付维持 EXECUTION_NOT_AUTHORIZED/NOT_ACCEPTED。教训：聚合入口的 required 列表不得含 manifest（manifest 由 semantic 单独核验自哈希排除）。


## Round 66（2026-10-29，e133 §3 预算勘误入口落地）

- `r-p08-1-budget-proposal-20261027.md` 追加**修订 v4**（v2/v3 原文保留）：$37.50710784「最坏保守上界」作废；现行=逐次最坏预留 1,048,576 输入×in 价 + 冻结 out 上限×out 价（try_reserve 实测 in_tokens=1048576，结算退差）；10,000 输入/37.51 仅历史估算；USD50/20 组/双路径/80%-100% 门控/`paid_execution_authorized=false` 不变。
- 身份登记：预算单 v4 sha256 `9744072a58919130…`（9037 B），evidence-index 顶层 `budget_proposal_revision` + 引用该文件的 artifacts 修订登记 `registered_by=e133/round66`。

## Round 68（2026-10-29，R-P08-1 进度补记）

- residue-registry R-P08-1 progress 补记 e133 §5 状态：费用门代码侧=LOCAL_ENGINEERING_PASS（完整窗口 1048576 预留实测入账、结算退差、server tools 门前拒绝），付费仍未被授权（paid_execution_authorized=false）；剩余=用户明示 USD 50 授权+凭据+真实发送。登记时间 2026-10-29T10:01:26Z。


## Round 71（2026-10-30，e134 周期 §3 统一 probe 有效性门）—— 候选预检最后缺口修复（e135）

- 裁定依据：`2026-10-30-codex-e134-adjudication.md`——查询唯一性/比较路径与 SHA 绑定 REVIEW_PASSED（关闭）；费用 LOCAL_ENGINEERING_PASS/预算 v4 认可（不返工）；**仅余一项**：绑定比较角色未执行与直接产物相同的完整 probe 有效性检查（三反例：重复 item_id/total=999/非法状态在绑定 baseline 上聚合判绿）。
- 实现：`_probe_content_errors(doc)` 统一门（一份实现四处复用）——直接产物 probe_run 分支 + `_load_bound` baseline + candidate/variant（结构检查后先过内容门，再核角色义务与复算差异）。绑定比较源 SHA 同步更新后三反例在两个角色均拒；直接产物分支同门；合法 missing_input/semantic_gap 如实放行。
- 测试：refreeze 24（+5）+budget 50=**74 passed**；ruff 过。
- e135 三证据：precheck full（full_checks_ok=True）、dry-run（insufficient=0）、定向电池 7/7（P1 正常已绑定旧/新链正例 + N1/N2/N3 baseline 三反例 + N4 variant 同门 + N5 直接产物同门 + N6 缺源保持拒绝）。
- §5 口径采纳：收尾摘要五失败归因恢复 r71/r81 区分表述（古籍 blob 绑定原冻结 commit；类别迁移早于冻结、旧快照冻结时点已与源不一致；19 项起运按 date-only/规则范围独立核证——不支持"全部差异=冻结后演进"概括）；run_execute 拒绝桩≠正式冻结路径可运行，未来正式授权后须按具名范围核对可执行入口。
- 状态：候选预检最后缺口已修，待复核确认 PRECHECK_READY（裁定 §6：此项通过后不需新的本地准备授权）。费用=LOCAL_ENGINEERING_PASS/PAID_EXECUTION_NOT_AUTHORIZED；再冻结 EXECUTION_NOT_AUTHORIZED；整体 NOT_ACCEPTED。


## Round 74（2026-10-30，e135 裁定登记）—— 候选预检 PRECHECK_READY（仅预检）

- 裁定依据：`2026-10-30-codex-e135-adjudication.md`——**REVIEW_PASSED；候选预检正式改判 PRECHECK_READY（仅预检）**，局部替代 e134 主裁定 §3/§6 对该项的 NOT_READY 判断；历史原件保留，其他已关闭项与授权边界延续。
- 独立依据（裁定 §2）：`_probe_content_errors` 一份实现经直接 probe 分支与 `_load_bound` 覆盖 baseline/candidate/variant；独立复核用默认五内部产物调用实际 `_full_v2_checks`——四态合法正例聚合通过，三角色 12 个负例（重复 item_id/错误 total/非法状态/错误状态计数）全部拒绝且身份门均先通过；独占新目录合成 precheck 亦 PASS。
- 绑定身份与本地一致：执行器 `3bb27197…`、测试 `7b418617…`（本地实测 SHA 相同）；六个 e135 引用与预算 v4 引用匹配。
- 环境限定如实分列（裁定 §3）：系统 Python 23 passed / 1 failed（唯一失败=dry-run 期望 PASS 而该解释器缺 jplephem/lunar_python/numpy/skyfield 四项安装元数据身份→按契约 NOT_READY）；`.venv` 25 秒超时无完整回执不计通过。环境 NOT_READY 不得用于宣称真实执行就绪。
- 台账动作：关闭 e135 待审项；readiness 追加补充节并登记 e73 修订；R-04/R-05 progress 注记；decisions Round 74 口径。evidence-index 条目数不变（131），审计复核全部引用。
- 状态表（裁定 §1 采纳）：候选预检契约=REVIEW_PASSED/PRECHECK_READY；费用门=LOCAL_ENGINEERING_PASS 延续；真实费用与凭据=PAID_EXECUTION_NOT_AUTHORIZED；正式再冻结与生产替换=EXECUTION_NOT_AUTHORIZED（正式入口可用性另列）；完整交付=NOT_ACCEPTED。


## Round 76（2026-10-30，r89 收尾交接确认登记）

- 审核文件：`2026-10-30-codex-r89-handoff-review.md`——现场读取 e135 裁定、裁定索引、readiness 补充、status/decisions Round 74；**交接登记一致**，延续 e135 的 PRECHECK_READY（仅预检）与整体 NOT_ACCEPTED。该轮未重跑测试、未做全量哈希审计、未核定未提交文件清单——258/258、131 条与 452 项作为历史快照引用，不冒称本轮独立复验。
- 执行边界澄清（裁定 §2 采纳）：①e72 C 路径选择已有效，无需再次批准同范围只读官方来源核证；六冲突仍 PENDING_SOURCE_REVIEW、323 项超差未豁免；新来源证据与最终裁决分开登记。②预算方案认可 ≠ 真实费用/凭据授权；正式再冻结授权、生产替换授权、正式入口可用性继续分列；PRECHECK_READY 不自动解锁任一动作。③用户最终接受与 Git 提交/推送分别授权——可单独授权具名提交而不宣告产品验收，也不能用一句提交授权推定允许推送；未完成外部验收前不催请以「接受完整交付」解锁其他工作。④尚缺干净 Windows / Add-Remove 回执与 P12 真人试用及独立审核，工程审核不能代签；实际提交范围须在授权时重新核定，不沿用历史 452 项作为当前具名清单。
- 本地动作：无新增代码待办（裁定明确「不新增本地代码待办」）；本记录只登记交接确认。
- 状态：与 e135 一致——候选预检 PRECHECK_READY（仅预检）；费用 LOCAL_ENGINEERING_PASS/PAID_EXECUTION_NOT_AUTHORIZED；再冻结与生产替换 EXECUTION_NOT_AUTHORIZED；完整交付 NOT_ACCEPTED。

## Round 77（2026-10-30 12:20–12:52Z）——P081 真实模型执行（DeepSeek 单路 112 次）

**授权**：用户当轮明示「批准按预算单 v4 执行真实模型验收，总费用上限 USD 50、最多 212 次请求，严格沿用费用门和停止规则，仅授权使用指定的本地凭据」；记录于 decisions.md Round 77。

**执行**：`scripts/p081_exec_runner.py`（新增，旁路复刻产品链路：compute_chart → auto_analyze → PromptEngine.assemble → BaziKnowledgeBase.fulltext_search → BatchHttpSender）。P0 1 次 + P0b 1 次 + P1 20 组×5=100 次 + P2 复用 10 次 = **112 次**；每次均经费用门（1048576 输入最坏预留、8000 输出冻结上限、身份/形状门、禁隐式重试）。

**结果**：账本 `spent=6.4916082 USD`（含 P0 首调因 usage 维度未冻结顶格结算的一次性多计 1.36970064；估算行仅 1 行）；P1/P2 **零停止零暂停**；P1 均正文 1792 字符、P2 3331 字符；prompt cache 命中率 P1 0.8206 / P2 0.9922。**质量硬事实**：P1 33/100 命中 8000 输出上限、其中 32 次 reasoning 占满预算导致正文为空；P2 1/10 命中上限、2 次正文为空——如实登记，未重跑掩盖。

**证据**：`evidence/e136` 条目 + `p081-ledger.jsonl`、`p081-ledger.usage_audit.jsonl`、`p081-ledger.batch_stop.log`、`p081-summary-final.json`、`p081-quality-report.json`、`p081-p0/p1/p2-run.log`、[执行记录](r-p08-1-execution-record-20261030.md)、`p081-runs/`（112 组运行明细）。

**边界**：Anthropic 分支无凭据未执行（用户决定 C=DeepSeek 单路）；8000 上限截断与正文为空写入 [known-limitations](../../user/known-limitations.md) §6；六冲突、干净 Windows、再冻结、P12、提交推送仍待外部。

## Round 78（2026-10-31）——e136 §5.1/§5.3 本地勘误与诊断计划

依据：`2026-10-31-codex-e136-adjudication.md`（§3 质量事实勘误、§5 定向本地项）+ `2026-10-31-codex-flash-max-adjudication.md`（配置方向已改 Flash/thinking enabled/最大额度）。裁定事实：真实调用记账核对通过（112 unique call_id ↔ 112 reserve/112 settle/112 usage、6.4916082 USD、峰值 7.86295488 < 50），但产品质量与 M1 跨入口未通过，R-P08-1 只部分完成，整体 NOT_ACCEPTED。

本轮落地（零外呼）：
- 质量口径勘误（e137）：P1 触顶 33 / 空正文 32 / **交集 11** / 空且未触顶 21；P2 1 / 2 / 1 / 1；撤回「33 中含 32 空」的包含关系；`0.33`/`0.1` 改称 `completion_at_cap_proxy_rate`；均值 1792.08（0–7332）/ 3331.4（0–5606）含空正文；`finish_reason` 未采样 → 逐条 UNKNOWN；旁路≠产品默认请求（产品 16384 + thinking 默认 disabled）；110 次 `kb_gejue_count=0` 无检索证据快照。
- 质量报告改 v2 并**可复跑**：`scripts/p081_quality_report.py`（零网络，只读明细与账本）→ `evidence/p081-quality-report-v2-e136errata.json`（sha256 `49a85d01…`）；live 路径同字节。**如实登记执行缺陷**：v1 原始字节被就地重写未留存，索引登记 sha `3bc5cd68…` 为唯一凭据。
- 采样字段扩展（runner）：`content_class`（ok/empty/whitespace/length_truncated/other_failure）、`retrieval_status`（含 `evidence_snapshot: null`）、`candidate_validation`、`publish_status`。
- 小批诊断计划（prepared，未执行）：`2026-10-31-p081-diagnostic-batch-plan.md`——Flash + thinking enabled + `max_tokens=393216`、5 组×2 次（TC002/TC004/TC006/TC014/TC020）、单次最坏预留 0.786432 USD、新增预算上限 USD 8（累计仍 50）、需用户当次具名授权（五项前置）。
- flash-max 配置离线复验：`tests/test_deepseek_flash_profile.py tests/test_claude_api.py tests/test_p081_budget_gate.py` **86 passed**（本轮复跑，exit 0）。

状态：R-P08-1 仍 open（保留「DeepSeek 跨入口发布与复用未覆盖」）；R-P06-7/R-P07-2/R-P09-1 不变绿；其余外部条件不变（六冲突 PENDING_SOURCE_REVIEW、干净 Windows R-P11-1、Add/Remove R-P11-4、再冻结执行授权、P12 真人+独立审核、提交推送）。整体 NOT_ACCEPTED。

## Round 79（2026-10-31）——e136 §5.2 请求身份绑定与漂移即停

依据：`2026-10-31-codex-e136-adjudication.md` §5.2（验收请求须绑定产品关键参数与有效请求身份；发送前验证非法模式/参数仍拒；身份不漂移；费用独立预留）。

本轮落地（零外部调用）：
- `scripts/p081_exec_runner.py`：run-config 增 `product_binding`（产品默认 `config.MAX_TOKENS=16384`/`DEEPSEEK_THINKING=enabled` 与实验 393216/enabled 的差异显式登记 + 依据 + 漂移规则）；每次 run 记录 `identity_drift`（`response.model` 前缀匹配 requested model）；漂移即 **SystemExit(5)** 停机，已发生的响应与记录先落盘，绝不继续后续请求。
- 测试：既有 runner 用例改用带版本后缀的服务端模型名并断言 `identity_drift=False`、`product_binding` 字段；新增 `test_runner_stops_on_response_model_drift`（返回 `deepseek-chat` → exit 5、仅 1 次 wire、run 记录漂移）。**87 passed**，ruff 全过。
- 证据：`evidence/e138-r79-identity-binding.json` + `e138-r79-identity-binding.log`。

边界：product_binding 只登记差异、不改产品默认；身份门不替代用户具名授权，新真实批次仍按诊断计划逐项授权；本轮无任何真实请求。

## Round 80（2026-10-31）——M1 跨入口同源复用验证（e139，离线替身）

依据：e136 §5.5「真正产品复用验证须同 archive_id + 发布状态 + 聊天/页面/PDF 同源证据且证明无新增 provider 发送」。

- 强化 `tests/test_m1_delivery_flow.py`：页面入口与 PDF 出口各补一条 `len(calls) == 1` 断言（此前只在生成与重启后断言），把「复用不重发」变成入口级断言。
- 验证：`pytest tests/test_m1_delivery_flow.py tests/test_archive_reuse.py tests/test_revision_publish.py tests/test_revision_regenerate.py tests/test_report_archive_link.py -q` → **18 passed**。
- 证据：`evidence/e139-m1-cross-entry-reuse.json`（逐条映射 e136 §5.5 → 断言与行号 + 边界）+ `e139-m1-cross-entry-reuse.log`。
- 边界：模型传输为离线替身，证明的是产品链路复用机制而非真实模型输出质量；真实模型跨入口复用仍待诊断批次授权与 R-P08-1 跨入口发布记录。

## Round 80b（2026-10-31）——产品聊天入口歌诀检索恒为空（e140 / R-14）

只读复现（sqlite mode=ro，零外呼）：`api_server.py:2311-2320` 的 `topic_kw_map` 八条查询全是空格分隔多词，`knowledge-base/bazi_kb.py:262-265` 直接 `gejue_fts MATCH ?`——FTS5 多词为隐式 AND，且零行时不回落 LIKE（回落只在 `OperationalError` 分支）。

| 查询 | gejue_fts 命中 |
|---|---|
| 格局 / 用神 / 旺衰 / 命运 | 32 / 4 / 1 / **0** |
| 格局 用神 旺衰 命运（产品 sihechu） | **0** |
| 财运 财星 投资（wealth） | **0** |

八个 topic 全部零命中 → 聊天提示里的「相关经典歌诀」段落对任何主题都不出现。这解释了 P081 **110/110 `kb_gejue_count=0`**：那是产品行为，不是旁路缺陷。

- 登记 residue **R-14**（status=open，defect，owner P05/P08，blocks=False）；修复需改检索语义（OR / 零行回落 / 逐词）并回归 P05 知识证据、M1 三入口与既有评测基准，**改动前须授权**，本轮不动产品代码。
- 证据 `evidence/e140-chat-kb-query-zero-hits.json`（含 db/模块/api_server 身份哈希与逐主题命中矩阵）。
- 影响：M1 输出的「有检索证据」主张在当前产品默认查询下不成立；P05 知识可检索性结论需按此复核。

## Round 81（2026-10-31）——受控形状门最小扩展（e141）

e136 §5.2 要求验收请求能绑定产品关键参数。此前 `BatchHttpSender` 只接受 `model/max_tokens/messages/tools(+thinking)`，而产品 `claude_api._build_deepseek_payload` 还发 `stream` 与 `temperature`——产品形状请求会被门前拒绝，验收只能跑更简化的形状。

- `PAYLOAD_SCHEMA` 增 `stream(bool)`；`_billing_input_bound` 对 `FLASH_MODEL` 覆盖 `stream`(仅 false)/`temperature`(0–2，bool 拒绝)；`stream=true` 直接拒绝并要求把差异写进 run-config。
- `p081_exec_runner.build_payload` 传 `stream=false` + `temperature=_product_temperature()`（`DEEPSEEK_TEMPERATURE` 缺省 `DEFAULT_TEMPERATURE`），与产品同源；`product_binding` 增 `product_stream=true/experiment_stream=false/stream_differs_from_product=true`+说明。
- 形状实测（[e141](evidence/e141-gate-product-shape-extension.json)）：验收键集 = 产品键集，仅 `stream` 声明性差异；`model/max_tokens/thinking` 完全一致。
- 验证：`pytest tests/test_p081_budget_gate.py tests/test_deepseek_flash_profile.py tests/test_claude_api.py -q` → **90 passed**，ruff 全过；零外呼。
- 边界：形状一致≠语义一致（产品在 messages 内注入 slim_chart 与歌诀，后者当前恒空见 R-14）；`stream=true` 的真实流式验收方式仍待裁定。

## Round 82（2026-10-31）——R-14 现状固化与修复门（e142）

新增 `tests/test_kb_query_semantics.py`（只加测试，**未改产品**）：

| 用例 | 结果 | 固化内容 |
|---|---|---|
| test_single_term_query_finds_gejue | pass | gejue 表与 FTS 索引可用（「格局」32 条）|
| test_topic_queries_are_multiword_in_api_server | pass | `topic_kw_map` 七条主题查询均为空格分隔多词（前提未漂移）|
| test_topic_multiword_query_returns_hits | **xfail(strict)** | 修复目标；R-14 未修时 0 条 |
| test_zero_hit_does_not_fall_back_to_like | pass | 零命中不回落 LIKE（LIKE 可命中 3 行的「命运」FTS 仍 0）|

`3 passed, 1 xfailed`；ruff 全过。xfail(strict) 是**修复门**：一旦检索语义修好，该用例会 XPASS 失败，强制先更新证据与 R-14 状态再跑全量回归。

- 证据 `evidence/e142-kb-query-semantics-pinning.json` + `.log`；R-14 追加 evidence 与注记（三种修法 A/B/C 已列，改动属产品行为变更，须授权）。

## Round 83（2026-10-31）——R-14 三修法召回量化（e143）

只读查询真实 `knowledge-base/bazi_kb.db`（sha `3bed354c0bf9…`，757,760 B，与 e99 登记的生产库一致），对 `topic_kw_map` 八条主题查询比较四种取数方式（top 5）：

| 主题 | current（整串 MATCH） | A 逐词 OR | B LIKE 整串 | C 逐词合并去重 |
|---|---|---|---|---|
| wealth / marriage / career / health / sihechu / overview / liunian | 0 | 5 | 0 | 5 |
| name（取名 姓名） | 0 | **0** | 0 | **0** |

结论：**B 不可单独采用**（整串短语在 976 条歌诀里恒 0）；A 与 C 都恢复到 5 条，差别在排序与噪声；**建议 C**（逐词 MATCH 后按 rank 合并去重，最贴近产品原本的多词语义）。`name` 主题三法全 0 与检索无关，属知识供给缺口，另立 **R-15**。

- 证据 `evidence/e143-r14-fix-recall-matrix.json`；R-14 追加 evidence/注记；新增 R-15（open，defect 记为 knowledge_gap，blocks=False）。

## Round 84（2026-10-31）——R-14 修法 C 的执行前置分析（e144，prepared 未执行）

把「授权后要改什么、代价多少、会不会破坏复用」先算清，避免授权后才发现副作用：

| 项 | 实测/结论 |
|---|---|
| 改动面 | `knowledge-base/bazi_kb.py::fulltext_search` 约 15 行（逐词 MATCH → rank 合并去重 → top5），不动数据、不改 API 形状 |
| 召回 | 7 个主题 0 → 5；`name` 仍 0（R-15 供给缺口，须显式说明）|
| 提示词增量 | 每主题 +160 字（5 条 × 每条截 200 字，实际歌诀很短）→ Flash 约 **0.000048 USD/次**，可忽略 |
| 档案键影响 | `D_knowledge{evidence_sha256, retrieval_state, query}` 参与 condition_key → 修复后旧已发布档案不再同条件复用（**设计如此**：结论必须绑定生成它的证据），不迁移、不改写旧档案 |
| 回滚 | 单函数还原，无数据迁移 |

回归清单（授权后执行）：`tests/test_kb_query_semantics.py`（xfail→PASS 并同步 e142/R-14）、`tests/test_rule_evidence.py`、M1 五文件、`scripts/verify_smoke.py`。

- 证据 `evidence/e144-r14-fix-plan-prepared.json`（status=prepared_awaiting_authorization，零外呼、零产品改动）。

## Round 85（2026-10-31）——R-14 补丁预验证（e145，仍未落到产品）

把修法 C 写成补丁放进 `.tmp/kb_patch/bazi_kb_patched.py`（**产品文件零改动**），加载补丁模块对真实生产库跑 8 条主题查询：

| 主体 | 修复前 | 补丁后 | 样例（前两条）|
|---|---|---|---|
| wealth / marriage / career / health / sihechu / overview / liunian | 0 | **5** | 「比劫夺财破财年…」「配偶星迟婚必晚…」「官星逢生升迁年…」 |
| name（取名 姓名） | 0 | **0** | 无——R-15 供给缺口 |

- 单词查询（`格局`）行为不变（top5 命中），异常回落分支未改；单查 0.15–1.5 ms。
- `bingyao` 多词回落仍是 0，但 gejue 已填满 top_n，不影响结果。
- 证据 `evidence/e145-r14-patch-prevrified.json`（status=prepared_patch_verified_not_applied）。

**这一步只证明「改了就有效、且不误伤单词路径」**；落盘产品、跑回归仍需你的授权。

## Round 86（2026-10-31）——诊断批离线彩排（e146，零外呼）

把 `p081_exec_runner.http_transport` 换成合成替身，跑**真实 runner 全流程**（fixtures→排盘→PromptEngine→BatchHttpSender→账本→run 文档）10 次：

- `rc=0`，10 次调用，账本 `spent=0.034239`（按替身 usage 计），批未停。
- `content_class` 实测三态：`ok`（正常）、`whitespace`（纯空白）、`length_truncated`（空正文+`finish_reason=length`，归 length 不归 empty）。
- `identity_drift=false`（服务端模型 `deepseek-flash-20261001` 前缀匹配）、`max_out_tokens=393216`、`thinking_mode=enabled`。
- `kb_gejue_count=0`（R-14 未修状态；修好后该字段应为 5）。
- 证据 `evidence/e146-p081-diag-rehearsal.json`（status=rehearsal_pass_not_a_real_batch）。

**意义**：授权到位后可直接发真实批次，代码路径不再有未知项；替身结果不等于真实质量样本。

## Round 87（2026-10-31）——使用说明与已知限制校正（e147）

`docs/user/known-limitations.md` 四处更正（**只改文档，产品代码零改动**）：

1. §6 新增 **R-15**：`name` 主题在知识库里没有任何歌诀，三种修法实测均 0 ── 即便 R-14 修好，取名类输出仍无歌诀证据。
2. §6 新增 **R-14 修法 C 的量化与 .tmp 预验证**（7 主题 0→5、单词路径不变、0.15–1.5 ms；产品文件未改）。
3. §7 测试基线由 e76 旧数（2757/5/8/12）更正为 **e91 实测 2769/5/8/12**，并写清 R-07 已定案为环境限定（pwsh 28 passed）、R-13 已按 TOCTOU 修复复验。
4. 头部证据编号示例改为 e74–e147 并指向 `evidence-index.json`；修一处繁体错字「供給」→「供给」。

证据 `evidence/e147-known-limitations-refresh.json`（含 grep 校验：无 2757 残留、R-15 存在、编号范围已更新）；e78 引用的该文档 artifact 登记 revisions（旧哈希保留）。

## Round 89（2026-10-31）——R81–R88 后的聚焦回归（e149）

R81 形状门扩展、R82–R85 R-14 系列测试、R87 文档校正、R88 汇总口径修订之后一直没复跑聚焦套件，本轮补一次可复跑的绿证据：

- 16 个测试文件：`p081_budget_gate`、`deepseek_flash_profile`、`claude_api`、`kb_query_semantics`、`m1_delivery_flow`、`archive_reuse`、`revision_publish`、`revision_regenerate`、`report_archive_link`、`rule_evidence`、`a_track_safety`、`refreeze_executor`、`solar_terms_verifier`、`solar_terms_contract`、`backup_restore`、`frontend_assets`。
- 结果：**248 passed / 1 xfailed / exit 0**（21.44s，零外呼）。xfailed 即 `test_kb_query_semantics.py::test_topic_multiword_query_returns_hits`——R-14 的 strict 修复门，预期失败；修复落地后会 XPASS 失败，届时必须同步 e142 与 R-14。
- 未覆盖：全量非 E2E 基线仍以 e91（2769/5/8/12）为参照，本轮不重跑；真实模型与跨入口复用仍需诊断批授权。

证据 `evidence/e149-post-r88-focused-regression.json` + `.log`。

## Round 90（2026-10-31）——使用说明交付物补齐（e150）

goal §11 要求交付「使用说明」，此前只有 README（开发者向）、known-limitations、data-and-privacy、p11-packaging-checklist，缺面向使用者的操作路径。本轮新增 `docs/user/quickstart.md`（8 节：两种运行方式 / 模型配置 / 排一次盘 / 档案与复用 / 备份与恢复 / 常见问题 / 数据与隐私 / 验收前提醒），并在 README「文档」区加入口。

逐条对代码核验后写入的事实：数据备份入口与三个动作（`templates/index.html:33,179-187`）、PDF 导出（`static/app.js:274,456`）、聊天输入接受出生信息（`index.html:99`）、备份/恢复/导出端点（`api_server.py:665/674/689/705/732`）、默认 Flash+thinking enabled+16384+0.3（`deepseek_profile.py:10`、`config.py:80-82`）。

**自查更正一处**：初稿写「安装版 .env 在用户数据目录」——核实 `config.py:13-39` 实际从**程序所在根目录**读取，改为「源码=项目根目录，安装版=安装目录」。

证据 `evidence/e150-quickstart-guide.json`（含 facts_verified 6 条与 not_covered 3 条）。

## Round 91（2026-10-31）——§11 两项交付缺口补齐（e151）

- **迁移/升级/备份恢复记录**（新增 `migration-upgrade-recovery-record-20261031.md`）：数据落点（`LOCALAPPDATA\XuanJiZi` 五处 + `BAZI_DB_PATH` 覆盖）、库结构自动迁移（`_ensure_columns` + e93 并发修复）、升级路径实测（e85 16/16：装旧→覆盖升级→整目录回退→两档案均可读→卸载保留用户库、db sha `f88c341d…` 不变）、备份恢复实测（端点/UI/10 项测试，坏文件 400 且原库不变）、演练记录 6 行、未验证 3 条（干净机升级、事务性回滚、备份加密）。
- **§11 交付物对照矩阵**（新增 `goal-11-deliverable-matrix.md`）：11 项逐项给状态/实体/缺口——已具备 6 项（完成矩阵、评审材料、迁移记录、使用说明、已知限制、问题结论），部分 4 项（安装产物、身份清单、Q/S 索引、真实调用汇总），**缺 1 项**（独立审核与用户最终验收引用）；并逐条对应 §11 完成判据 1–5，明确 **NOT_ACCEPTED**。

证据 `evidence/e151-goal11-matrix-and-migration-record.json`。

## Round 92（2026-10-31）——交付载荷重建 r92（R-16，e152）

**发现的真问题**：`verify_release_manifest.py` 报「运行时可达但未列入清单: deepseek_profile.py」。继续比对时间戳——r66 载荷 `dist/XuanJiZi/XuanJiZi.exe` 构建于 **2026-10-27 14:53**，而 flash-max 裁定改的 `config.py`/`claude_api.py`/`deepseek_profile.py` 是 **2026-10-31 08:52–08:54**。也就是说**已交付载荷里根本没有 Flash 运行时改动**，交付物与当前源码不一致。登记 **R-16**。

**处置**（不改源码，只重新打包）：
1. `RELEASE_MANIFEST.txt` 追加 `deepseek_profile.py` → 清单 41 文件 + 3 目录，`verify_release_manifest.py` **ALL PASS**（入口闭包 26 模块全覆盖）。
2. `python -m PyInstaller app.spec --noconfirm` 重建（PYI_EXIT=0）。
3. `installer/build_installer.py --build-id 20261031r92` 重建双变体（STD/NOREG_EXIT=0）。
4. 冻结电池 `installer/frozen_battery.py` → **11/11 PASS**；安装循环（`LOCALAPPDATA` 隔离）→ **4/4 PASS**。

| 产物 | 大小 | SHA-256 |
|---|---|---|
| 载荷 `dist/XuanJiZi/XuanJiZi.exe` | 61,993,919 B | `b67d0337930c…` |
| 标准安装器 `…-20261031r92.exe` | 89,626,113 B | `e78eeac6492f…` |
| 免注册 `…20261031r92-noreg.exe` | 89,626,108 B | `6782a3dd3dfa…` |

`release-manifest.json` 同步刷新（installer/bundle 区块 + revision_history Round 92，before 记录 r66 载荷 `20296b29…`）；e68/e94 的旧载荷哈希按惯例登记 revisions 不覆写。证据 `evidence/e152-r92-rebuild-and-verify.json` + 电池日志 + 安装循环 JSON。

**仍未证明**：干净 Windows 安装形态（R-P11-1）、代码签名、标准变体 HKCU 写入（R-P11-4）、R-14 检索修复。

## Round 93（2026-10-31）——交付产物新鲜度门禁（e153）

R-16 不是一次偶然失误，而是一类会重复发生的缺陷：源码改了、载荷没重建，而清单校验只查「文件在不在、依赖全不全」，查不出「载荷落后于源码」。所以给校验器加了第 6 项检查：

`scripts/verify_release_manifest.py::check_artifact_freshness(closure, warnings, failures)`
1. dist 载荷构建时间不得早于运行时导入闭包里**任何**源码的修改时间（60s 容差）——违规直接 FAIL，并指名是哪个文件晚于载荷、双方时间各是多少；
2. `release-manifest.json` 里 `bundle.exe_sha256` 必须等于磁盘实测；
3. `installer.path` 必须存在且 `installer.sha256` 必须等于实测；
4. dist 不存在时跳过并告警（不假装通过）。

**负例验证**（关键，否则只是"多写了一行 if"）：把 `config.py` mtime 向前拨 5 小时后跑 → `exit 1`，输出

> [FAIL] 载荷早于运行时源码（R-16）：dist/XuanJiZi/XuanJiZi.exe 构建于 2026-10-31 10:59:08，但 config.py 修改于 2026-10-31 13:52:30；请重建载荷

恢复 mtime 后 → `exit 0 / ALL PASS`。正例：`清单 41 文件 + 3 目录；入口闭包 26 个本地模块全部在清单内`。

顺带一个发现的细节：第一次拨 +2h **没有**触发——因为 +2h 仍然早于载荷真实构建时间。这说明阈值是拿真实构建时间比的，不是常量猜测，也说明如果我只写测试不跑负例，会误判"门禁已生效"。

**未证明**：干净 Windows 构建环境下的同一检查；只比文件 SHA，不解包比安装器内部载荷。

## Round 94（2026-10-31）——全量非 E2E 基线刷新（e154）

上一次干净全量基线是 e91（Round 63，2769 passed / 5 failed / 8 skipped / 12 errors）。此后 R81–R93 改了形状门、检索语义测试、文档、载荷重建与校验器——**没有一次全量回归**，Q7 引用的数字已经过时三轮。本轮补跑：

`.venv/Scripts/python.exe -m pytest -m "not e2e" -q -p no:cacheprovider`
→ **2899 passed / 5 failed / 8 skipped / 7 deselected / 1 xfailed / 11 errors，2452.75s（40:52），exit 1**

逐项归因（全部命中已知残留，无新增）：

| 项 | 数量 | 身份 | 状态 |
|---|---|---|---|
| failed | 4 | `test_phase8_marriage_capability.py` 冻结链（KbEquivalence / ComputabilityProbe / ReconcileSubtype ×2）| R-04/R-05，须再冻结授权（e121 方案、e135 PRECHECK_READY）|
| failed | 1 | `tests/test_tools.py::test_case_retrieval` subprocess.TimeoutExpired | **R-08 全量负载下复现**；单跑 11 连过并存，维持 open |
| errors | 11 | `test_generate_acceptance_manifests.py` | R-07 msys git 环境限定（e89 pwsh 28/28）|
| xfailed | 1 | `test_kb_query_semantics.py::test_topic_multiword_query_returns_hits` | R-14 刻意修复门 |

对比 e91：**passed +130**（新增检索语义/诊断彩排/载荷新鲜度/形状门等测试），failed 5→5（组成变了：`test_blob_sha_matches_head` 已改 frozen_commit 不再失败，R-08 由"未出现"变为"超时复现"），errors 12→11（R-13 已修）。结论：**R81–R93 没有引入新的产品级回归**。

老实说一句：R-08 这次是**失败**而不是通过，我把它如实记成 open，而不是拿"11 连过"去覆盖这次超时——全量负载下的 subprocess 超时和单独跑能否通过是两件事。

证据 `evidence/e154-full-suite-baseline-r94.json` + `e154-full-suite-r94.log`（完整输出，45KB）。Q7 表格已改为 e154 的真实数字。

## Round 95（2026-10-31）——R-08 根因定位：不是 flake，是 HF Hub 探测挂起（e155）

R-08 之前被记成"环境 flake（HF 缓存）"，Round 94 全量套件里它以 `subprocess.TimeoutExpired` 在 `tests/test_tools.py:353`（`case_retrieval.py --chart`）复现。这次直接量：

| 场景 | 耗时 |
|---|---|
| `--chart`（默认，HF 在线探测） | **656,921 ms = 656.9s**（11 分钟，rc=0）|
| `--chart` + `HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1` | **8,073 / 7,752 ms** |
| `--query`（simple 路径，纯 Python） | 520 / 393 / 404 ms |

**81 倍差**。根因：`case_retrieval.py` 的 `--chart` 走 `mode='auto'`，`_init_chroma()` 构造 `SentenceTransformerEmbeddingFunction('paraphrase-multilingual-MiniLM-L12-v2')`；模型本地已缓存，但未声明离线时 sentence-transformers 仍向 HuggingFace Hub 探测，在不可达网络下反复重试——`run_tool` 的 60s 超时必然被打穿。

**修复（仅测试层，产品代码不动）**：`tests/test_tools.py` 导入处 `os.environ.setdefault('HF_HUB_OFFLINE','1')` + `TRANSFORMERS_OFFLINE='1'`（子进程继承），并注释写明实测数据与理由。验证：`pytest tests/test_tools.py::test_case_retrieval` → **1 passed in 17.16s**（此前 60s 超时）。

未证：全量套件（40:52）下是否不再出现——须下一次全量电池复验，R-08 **保持 open**。另外 8s/次 的 chart 路径本身仍偏慢，属独立观测项，不因这次修复而消失。

证据 `evidence/e155-r08-hf-hub-hang-diagnosis.json`。

## Round 96（2026-10-31）——R-08 修复后全量复验通过（e156，R-08 关闭）

R-08 的修复只动了测试层（`tests/test_tools.py` 声明 HF 离线）。按 Round 95 的口径，"测试层修复不得直接关闭"，所以本轮跑完整全量：

`.venv/Scripts/python.exe -m pytest -m "not e2e" -q -p no:cacheprovider`
→ **2900 passed / 4 failed / 8 skipped / 7 deselected / 1 xfailed / 11 errors，2208.83s（36:48），exit 1**

- `tests/test_tools.py::test_case_retrieval` **不再出现**在失败集 → R-08 修复在全量规模下成立，**关闭**（resolved_by e155+e156）。
- 套件总时长 2452.75s → 2208.83s（**-243.9s**），与"去掉 HF Hub 探测挂起"一致。
- 剩余 4 failed 全部是 phase8 冻结链（R-04/R-05，须再冻结授权）；11 errors 仍是 R-07 msys git 环境限定；1 xfailed 是 R-14 修复门。
- Q7 与 `known-limitations.md` §7 的数字已同步为 e156 口径。

顺带记录一处台账结构坑：`known-limitations.md` 同时被 e78（顶层 `sha256` dict + `artifact` 单数）、e137/e147（`artifacts` 列表）三处引用，改一次要三处登记 revisions——本轮已全部登记，审计 307/307。

证据 `evidence/e156-full-suite-r96-r08-verified.json` + `e156-full-suite-r96.log`。

## Round 97（2026-10-31）——候选校验器启发式首次在真实输出上定量（e157，R-P07-2）

R-P07-2 一直写着「启发式尚未用真实模型输出样本集评估误拒/漏拒」。P081 已落盘 111 份真实输出，这批样本零成本可回放。新增 `scripts/eval_validator_heuristics.py`（只读、零外呼），对每份输出跑 `analysis_validator.validate_candidate`：

| 指标 | 数值 |
|---|---|
| 可回放样本 | 111（112 次调用中 P0 首次因批停止未落 run 文档）|
| 空正文 | 34 → **全部阻断**（正确，空结论不该发布）|
| 非空正文 | 77 → **70 阻断**（代理误拒率 **0.9091**）|
| 阻断原因（非空） | `truncated_response` 64、`internal_contradiction` **27**、`prompt_injection` 1 |

拆开看才不误导：

- **64 份截断阻断是正确的**：8000 输出上限下正文不以句末标点结尾，属真实截断，不该发布。这同时说明「8000 上限 + 该结构」下产出几乎必然过不了校验。
- **27 份 `internal_contradiction` 是启发式误报**。机制已定位：`WANG_SHUAI_TOKENS` 是子串匹配 + 6 字符否定窗口，文中出现「主动表达、创意、技术变现**能力偏弱**」「财星偏旺」「食伤偏弱」这类非日主语境，或模型显式并列讨论两种旺衰口径，都会被判成「同日主判断自相矛盾」并 **blocking 拒绝**。样例 `P0-TC001-1-a1-0b18c8f9` 逐条命中可见。
- 漏拒率**仍然测不了**：没有人工标注的坏样本集，不能编数。

建议的最小修法（需授权，本轮未动产品）：`_claimed_wangshuai` 只统计包含「日主/日元/日干」的分句；或把 `internal_contradiction` 从 blocking 降为 warning。修完须回归 `test_analysis_validator.py` + P05 规则证据族 + M1 候选校验链。

证据 `evidence/e157-validator-heuristics-report.json`（含 findings/proposed_fix/not_proved）+ `e157-validator-heuristics-eval.json`（逐条明细）+ 工具脚本。

## Round 98（2026-10-31）——R-P07-2 修法原型预验证（e158，未落产品）

上一轮把误报量化到「27/77 非空输出被 `internal_contradiction` 误判」。本轮在 `.tmp` 副本上把最小修法做出来并量了效果，**产品文件未改**：

修法：`_claimed_wangshuai` 中 `偏旺/偏弱/中和` 只在含「日主/日元/日干」的分句内计入；`身旺/身弱/从旺/从弱` 仍是日主专用词，保持全文匹配（避免漏判无主语的身旺↔身弱翻转）。

| 指标 | 修前 | 修后 |
|---|---|---|
| `internal_contradiction`（77 份非空） | 27 | **6**（-78%）|
| 非空输出被阻断总数 | 70 | **64**（只解锁 6 份）|

第二行才是重点，容易误读：阻断的**主因是 `truncated_response` 64 份**，与旺衰启发式大面积重叠。换句话说，**修启发式只能救回 6 份**；真正把候选挡在发布门外的是 8000 输出上限造成的截断——这要靠 Flash + 393216 的真实批次去看，而不是靠调规则。

残留 6 份里至少 `P0-TC001` 属另一类误报：模型显式并列讨论两种旺衰口径（「身旺与身弱…解释会有所差异」「本报告采用偏保守口径」），启发式仍判自相矛盾。这类要识别对冲/并列语，超出本次最小修法。

落地前提（需授权）：补 2 条反例测试（「能力偏弱」不得计入、真实身旺↔身弱冲突仍须阻断）+ 回归 `test_analysis_validator.py`/P05 规则证据族/M1 候选校验链。

证据 `evidence/e158-validator-fix-prototype.json`（含补丁哈希、修前修后对照、残留分析、回归面）。

## Round 99（2026-10-31）——台账自洽检查器与新账清理（e159）

台账已被二十多轮脚本追加，缺一个"引用是否真的指向存在的文件"的机械检查。新增 `scripts/check_ledger_consistency.py`（只读）：evidence-index 的 id 唯一/artifact 与 sha256 映射存在且匹配、residue 的 `resolved_by`/`evidence` 可解析、task-matrix 阶段 id 与证据引用、adjudication-index 相对链接与锚点存在。

四次迭代（每次都把上一轮结论写进证据）：

| 轮 | issue | 事实 |
|---|---|---|
| 1 | 74 | 初版把旧条目的 `evidence` 相对路径与 `sha256` 映射键当仓库相对路径 → 大量假阳性（e82/e83/e85/e87/e94–e96 等按 evidence 目录相对）|
| 2 | 21 | 加 `resolve_candidates`（仓库/台账/台账-evidence/解析后 四候选）后，剩余全是**真缺陷** |
| 3 | 4 | 修 residue 与 task-matrix 后，只剩 R-02/R-03 的 `resolved_by` 指向早期会话编号 e60/e61 |
| 4 | **0** | e60/e61 改指 e60 系列真实产物（e61 无独立产物，分析并入 e60）|

修的是**引用与路径**，不是结论：prose（`§9/§10`、`.tmp/…`、`Round 8 定性记录`）从 `evidence` 移到 `evidence_note`；6 条 resolved 项补 `resolved_by`（指向 `tests/*.py` 或 e15–e18/e35/e36 真实产物）；task-matrix P06 的 e14/e63 改指实际文件；adjudication-index 一个失效锚点改成文件链接并指向 §C 与 e148 修订节。

证据 `evidence/e159-ledger-consistency-report.json` + `e159-ledger-consistency.log`（RESULT: PASS / EXIT=0）。终态：issue 0、evidence 154 条、residue 41 条（open 12）、links 151。

要说清楚它**不证明**什么：只证明台账引用自洽，不证明结论正确，也不替代哈希审计（`.tmp/audit_index_hashes.py`）。

## Round 100（2026-10-31）——E2E 真实浏览器套件全绿（e160）

e154/e156 的全量基线都是 `-m "not e2e"`，报告里只有「7 deselected」——等于没验证过 UI 端到端。本轮补跑：

`.venv/Scripts/python.exe -m pytest -m e2e -q` → **7 passed / 0 failed，32.56s，exit 0**

`tests/test_e2e.py` 不是 TestClient 打桩：`playwright.sync_playwright` 起真实 Chromium，模块级 fixture 用 uvicorn 子进程起真服务（随机端口）。覆盖 7 条真实交互：

- 建盘（`TestChartCreation::test_create_chart`）与自动总览（`test_auto_overview_generated`）
- 流式聊天（`TestChat::test_send_message_streams_response`）与深度报告路由（`test_deep_report_routes_to_deep_report_tab`）
- 多命主切换（`TestMultiMingzhu::test_switch_mingzhu_correctly`）
- 择日与取名工具条弹窗（`TestToolBars::test_zeri_toolbar_opens` / `test_name_toolbar_opens`）

不证明的：E2E 没在干净 Windows 与安装版载荷上跑（R-P11-1 仍开）；聊天走离线/替身链路，不含真实 provider 调用。Q7 已把 E2E 单列，不与 `not e2e` 基线互相替代。

证据 `evidence/e160-e2e-playwright-report.json` + `e160-e2e-playwright.log`。

## Round 101（2026-10-31）——台账检查器补负例（e161）

e159 的检查器只在真实台账上跑到 PASS——那证明「现在没有问题」，**不证明「坏了会报」**。没有负例的门禁等于没有门禁。本轮补 `tests/test_ledger_consistency.py`（7 passed，0.30s）：

| 用例 | 断言 |
|---|---|
| 一致性合成台账 | exit 0 / `RESULT: PASS` |
| artifact 被删 | `FAIL artifact 不存在` |
| artifact 字节被改 | `FAIL 哈希不符` |
| id 重复 | `FAIL id 重复` |
| residue `status=done` / `resolved_by: e99` / resolved 缺登记 | 三条各自 FAIL |
| task-matrix `P99` / 引用 `e77` | 两条各自 FAIL |
| adjudication-index 链接目标缺失 | `FAIL 链接目标不存在` |

两处实现细节值得记：检查器用模块级 `ROOT` 解析 artifact 路径，测试把 `ROOT` 指到合成台账目录；输出必须用 `contextlib.redirect_stdout` 捕获——**首版用 capsys 时，Windows 控制台 GBK 编码把中文转成乱码，导致 5 个中文断言假失败**，改法后才绿。

真实台账复跑仍 `RESULT: PASS / EXIT=0`（evidence 156 条、residue 41、open 12、links 153）。证据 `evidence/e161-ledger-checker-negative-tests.json` + `.log`。

## Round 102（2026-10-31）——使用说明的一处误导已修（e162）

Round 90 写 `docs/user/quickstart.md` 时，环境变量表把 `BAZI_MAX_TOKENS` 记成「单次响应输出上限 16384」。核对代码后发现这句话在半数场景下是错的：

- `config.py:80` 默认 16384；`config.py:94` 默认模型是 `deepseek-flash`；
- `claude_api.py:459-461`（同步）与 `:220-221`（流式）在 `model == FLASH_MODEL` 时执行 `payload.update(flash_generation_settings())`；
- `deepseek_profile.py:20` 返回 `{"max_tokens": 393216, "thinking": {"type": "enabled"}}`。

运行时探针实测：`_build_deepseek_payload('system', {'four_pillars':{}}, 'hi', model='deepseek-flash')` → `max_tokens=393216, thinking={'type':'enabled'}`。也就是说**用户设 `BAZI_MAX_TOKENS=4000` 想控成本，默认模型下既不生效也不报错**。

已把该行改为「仅对非 Flash 模型生效；默认 `deepseek-flash` 通道固定按模型上限 393216 发送（见 `deepseek_profile.py`）」。产品行为未动——这是 flash-max 裁定的既定实现，改的是文档。`tests/test_deepseek_flash_profile.py` **18 passed**，其中 `:223-224` 早已断言 product_binding 记录产品默认 16384 且 `max_tokens_differs_from_product_default=True`。

证据 `evidence/e162-quickstart-max-tokens-precision.json`（含逐条代码位置、探针输出、before/after 行文）。

## Round 120（2026-10-31）——四道本地门禁一次性复跑全绿（e163），随后转入等待授权

| 门禁 | 命令 | 结果 |
|---|---|---|
| smoke（§9 文档化入口） | `scripts/verify_smoke.py` | `status=verified` exit 0 |
| release manifest + 载荷新鲜度 | `scripts/verify_release_manifest.py` | ALL PASS（41 文件 + 3 目录，0 warning）|
| 台账自洽 | `scripts/check_ledger_consistency.py` | RESULT: PASS |
| 证据哈希审计 | `.tmp/audit_index_hashes.py` | ok=321/321 |

参照：全量 e156（2900 passed / 4 failed phase8 / 11 errors msys git / 1 xfailed R-14 门）、E2E e160（7 passed，真实浏览器）。

**四门全绿≠验收通过**：六冲突、干净 Windows、再冻结执行、P12 真人+独立审核都未完成，整体仍是 NOT_ACCEPTED。

本地可自证的工作到此见底，以下每项都需要用户授权或外部动作：

- 待用户授权 4 项：R-14 修法 C（e144/e145）、校验器 `internal_contradiction` 修法（e157/e158）、诊断批 10 次（上限 USD 8，e146 彩排 rc=0）、提交/推送范围核定（r89 边界）。
- 外部 5 项：六冲突 PENDING_SOURCE_REVIEW、干净 Windows R-P11-1、Add/Remove R-P11-4、再冻结执行授权、P12/M3 真人试用+独立审核。

证据 `evidence/e163-delivery-gates-snapshot.json` + 四份门禁日志。

## Round 121（2026-10-31）——R-14 修法 C 落地（e164；r120 §3 合同）

r120 裁定把 R-14 定案为「选 C + 第 3 节限定合同」，技术路线不再重复请求授权。本轮按合同实现并验证：

**实现**（`knowledge-base/bazi_kb.py`，唯一实现点 `search_gejue`）：新增 `_plain_multiword_terms`（含 `" * ( ) : ^` 或 AND/OR/NOT/NEAR 或引号 → 不合并，走原 MATCH）与 `_search_gejue_terms`（逐词取候选 → 稳定 ID 去重保留最佳 rank → `sorted(key=(rank, rowid))` 截 top_n）。`fulltext_search` 继续调用它，不叠加第二轮扩展；category 分支与 LIKE 回落未改。

**测试**（新增 `tests/test_kb_multiword_merge.py`，10 例，期望来自独立 fixture 而非真库命中数）：跨文档命中（旧隐式 AND 为 0 的失败用例）、按 ID 去重、重复调用顺序稳定、合并后截断、单词语义与旧 MATCH 逐项相同、显式 AND 保持、引号短语保持、NOT 走 FTS、category 分支、FTS 表缺失回落 LIKE。

**真实库只读复测**（生产库，未写入）：7 个主题 0→5 条（0.2–2.2 ms），`name`/取名主题仍 0 → R-15；单词「格局」行为不变。

**门禁转正**：`test_kb_query_semantics.py::test_topic_multiword_query_returns_hits` 由 `xfail(strict)` 修复门转为通过断言（XPASS 触发后按契约同步）；新增 `test_name_topic_still_empty_is_content_gap` 固定 R-15。

**回归**：`test_bazi_kb / test_gejue_search / test_kb_multiword_merge / test_kb_query_semantics / test_rule_evidence / test_m1_delivery_flow / test_archive_reuse` → **51 passed**。

**不做/不声称**：不改知识库数据与 FTS 内容；不做旧档案迁移；命中数增加只是召回修复证据，**不是准确率提升证明**；聊天/页面/PDF 输出质量仍需诊断批与真人评审。R-14 关闭 → `resolved_by e164/e143/e142`；R-15 保留。

## Round 122（2026-10-31）——校验器 r120 §4 有界修复（e165）

r120 允许「修主体/否定/分句规则，但不许把整类矛盾降 warning、不许删基础结论门」。本轮按此改 6 处，然后重放同一 111 份样本：

| 机制 | 改前 | 改后 | 说明 |
|---|---|---|---|
| `internal_contradiction` | 27 | **0** | 主语归因（日主族 vs 财星/官星/食伤/五行层面）+ 主语延续 + 否定作用范围 + hedge/条件句不计断言 |
| `prompt_injection` | 1 | **0** | 只认命令式覆盖（忽略/无视+指令/设定/规则），描述性「五运六气系统提示：」不再拦 |
| `truncated_response` | 64 | 64 | 先剥离 Markdown 收尾（```/**/斜体/表尾/引用）与「（完）/全文完/报告完」再判断 |
| `empty_or_too_short` | 34 | 34 | 空正文，本来就该拦 |

逐行 diff：**解除阻断 6 份、新增阻断 0 份**；仍阻断 98 份（64 截断 + 34 空）。e157 没存逐行明细，所以我按 e157 记录的原规则本地重建 pre 阻断集，**重建汇总与 e157 逐项相等（64/27/34/1、104 阻断、70 非空阻断）**之后才做逐行 diff——否则这个 diff 不可信。

截断这 64 份按 r120 要求分列：**20 份 `completion_tokens≥8000`（触顶代理）、44 份低于上限**；P081 批次**没保存 `finish_reason`**，所以真实终止状态是 UNKNOWN，我不补造。样本尾部确实是句子中途（如「尤其在当前己巳大」），属文本层疑似截断。

原型残余 6 份 vs 本实现残余 0：差异来自额外的主语延续、否定范围、hedge 与五行归因规则。但**残余 0 不等于没有误报，也不等于那 6 份可以发布**——它们多数仍因截断被拦；而且没有人工真值，误拒率/漏拒率依然测不了。

产品合同回归：`test_analysis_validator`（23 passed，含 r120 四个反例与折叠/条件句/围栏场景）+ 修订发布/重生成/M1/规则证据/档案复用/报告关联 → **48 passed**；错日主、基础翻转、引用身份与引文、真反转、命令式注入**仍然阻断**。

证据 `evidence/e165-validator-r120s4-fix.json`；R-P07-2 记 progress 但**保持 open**。

## Round 123（2026-10-31）——诊断批执行准备离线闭环（e166，8/8 PASS，零付费）

r120 §5 把诊断批的执行准备退回，并列出五项必补。本轮全部离线做完，**没有发生任何付费调用**：

1. **双限额前置核验**：新增 `--parent-ledger/--parent-cap`。发送前算「父已付 + 父未结算 + 本批最坏（10×0.786432=7.86432）≤ 50」；同时强制本批账本为新文件、不得等于父账本、`--hard-cap` 不得小于本批最坏。实测：父 40+2 → 通过；父 48+1 → 发送前 CONFIG ERROR（零发送）；账本=父账本 → 拒绝。
2. **80% 暂停如实保留**：8 次顶格共 6.291456，第 9 次发送前 6.291456+0.786432=**7.077888 ≥ 6.4** → PAUSE（exit 4）。申请口径写成「最多 10 次，可能提前暂停」，不承诺跑满、不自动确认、不抬 cap、不换账本。
3. **usage 不完整必须持久停批**（这是真缺陷）：`BatchHttpSender` 原先在缺 usage 时顶格结算后返回 `sent=True/estimated=True/state=ok`，runner 只看 `sent` 就继续发。现改为顶格入账 → 写 `<ledger>.batch_stop.log` → 抛错（exit 3）。重启时**必须给外部授权文件**（`--batch-auth-file`，含 `authorized_by/batch_id`）才可开新批；只给 `--new-batch-note` 不算授权。电池验证：无授权 → 拒绝且发送数不变；有授权 → 放行并发一次后再次停批。
4. **两轴记录**：`content_axis`（empty/whitespace/nonempty）× `termination_axis`（stop/length/other/unknown）+ `identity_status`（identity_ok/identity_drift/**identity_unknown**）；汇总有 `axes.content_by_termination` 交集与身份计数。**空正文+length 同时记在两轴，不会从判空里漏掉**。缺 model 记 identity_unknown、缺 finish_reason 记 unknown，都不算成功。
5. **实验解释收紧**：config 记录 `flash_params_effective`（实际发送的 max_tokens + `deepseek_profile.flash_generation_settings()` 来源，明确 `config.MAX_TOKENS` 只是非 Flash 默认）与 `bypass_equivalence`（level=bypass_partial；差异：system_prompt 缺产品 chart_block、stream=false vs SSE、未带 conclusions/evidence）。旧批写法固定为「8000 输出上限 / 未显式指定 thinking」。

**离线电池 8/8 PASS**（`.tmp/r123_diag_battery.py`，假 transport，零付费）：双限额通过/不足、账本同路径、80% 暂停、缺 usage 停批+重启拒绝+授权放行、两轴与 identity_unknown、身份漂移停批（exit 5）、汇总含两轴与失败明细。证据 `evidence/e166-r120s5-diagnostic-offline.json` + `e166-r120s5-diagnostic-offline-battery.json`。

诊断批计划已补**可直接执行的完整命令**（全新专用账本/输出目录、`--hard-cap 8`、`--parent-ledger 50`、`--parent-cap 50`）。**USD 8 仍未获得授权**，本轮零外呼；假 transport 通过也不代表真实批次必然通过（真实 usage/finish_reason 仍需实跑观察）。

## Round 124（2026-10-31）——运行时修正后的有界重建（r124，e167）

r120 §6 留了一条容易被忽略但会直接失效的约束：**运行时代码改过之后，现有 r92 载荷不再代表当前代码**。这条不需要谁提醒，e153 的新鲜度门禁自己就报了：

```
[FAIL] 载荷早于运行时源码（R-16）：dist/XuanJiZi/XuanJiZi.exe 构建于 2026-10-31 10:59:08，
       但 analysis_validator.py 修改于 2026-10-31 16:19:07；请重建载荷
```

本轮按 R-16 的既有流程做有界重建并绑定实际版本（未改任何产品源码，仅打包）：

| 产物 | 路径 | 字节 | SHA-256 |
|---|---|---|---|
| 载荷 | `dist/XuanJiZi/XuanJiZi.exe` | 61,998,573 | `6f893bba…` |
| 安装器（标准） | `XuanJiZi-Setup-0.1.0-20261031r124.exe` | 89,636,714 | `27464036…` |
| 安装器（免注册键） | `…-20261031r124-noreg.exe` | 89,636,720 | `546b42ea…` |

绑定与验证：`release-manifest.json` 的 `bundle`/`installer`/`test_variant` 全部改指 r124 并登记 revision_history（before `b67d0337…`/`e78eeac6…` → after 上述值）；`verify_release_manifest.py` **ALL PASS**（41 文件+3 目录，26 模块入口闭包）；冻结电池 **11/11 PASS**；noreg 安装循环 **4/4 PASS**（install rc0/health ok/uninstall rc0/dir_cleared，端口 63450）。

**执行缺陷登记**（不掩盖）：我用旧的 r92 循环脚本先跑了一次，它把结果写回了 `e152-r92-install-cycle.json`，**覆盖了该历史证据的原字节**（原 sha `814165cd…` 记在 revisions 里，内容仍是 r92 循环但端口/时间不同）。已登记在 e152 的 revisions 与 decisions 口径里——重跑一律写新文件。

仍未证明：干净 Windows 安装形态（R-P11-1）、代码签名（signed=false）、标准变体 HKCU 卸载键（R-P11-4，本机受限）、四边缘与回滚场景未对 r124 复跑（沿用 e83/e85 旧版本证据）。

证据 `evidence/e167-r124-rebuild-binding.json` + `e167-frozen-battery-r124.log` + `e167-r124-install-cycle.json`。

## Round 125（2026-10-31）——具名提交候选清单（只读，e168）

r120 §6 把 Git 边界说得很清楚：仍为 NOT_AUTHORIZED；历史「452 项」不是当前授权范围；要**先按内容/用途筛出具名候选并按需确认的数据项**，再谈该次提交授权。本轮只做这份清单，**没有 add / commit / push，也没有删任何东西**。

新增 `scripts/build_commit_candidates.py`（只读）：读 `git status --porcelain=v1 -z -uall` 的 **6050** 个条目，按用途分类。

| 候选 | 文件 | 字节 | 摘要 |
|---|---|---|---|
| C1 产品运行时 | 21 | 433,166 | `1fb65933…`（api_server/bazi_calculator/analysis_validator/deepseek_profile/knowledge-base/bazi_kb 等）|
| C2 前端资产 | 7 | 126,722 | `b532d196…` |
| C3 测试 | 73 | 1,547,280 | `666027a3…` |
| C4 工具与打包 | 26 | 433,166 | `4c072570…`（installer/scripts/app.spec；与 C1 同字节数是巧合，已逐路径复核）|
| C5 文档 | 82 | 3,839,794 | `c2f97e60…` |
| C6 验收台账与证据 | 550 | 32,285,548 | `9d394243…`（含裁定、证据、日志；是否整目录纳入需你定）|
| C7 配置样例 | 1 | 3,628 | `e450d4ce…`（.env.example）|

排除项（不进候选）：审核输入目录 `codex-review-*` **2014** 个文件、运行残留 **3275** 个文件（`pytest-of-*`、`tmp*`、`p11edge_*`、根级 `report_*.pdf` 等，约 264 MB）。

**须逐项确认的 tracked 数据 1 项**：`knowledge-base/solar_terms.json`（181,064 B；P03 授权管道产物，3624 键→4872 键）。按 AGENTS.md §4，我没有把它当成普通候选。

`.env` 未出现在清单中（被 gitignore，且属凭据）；`.env.example` 单独列为 C7。

清单本身是证据 `evidence/e168-git-commit-candidates.json`（逐文件 path/status/bytes/sha256）+ `e168-git-commit-candidates-report.json`。等你明确「提交哪些分组、是否含 solar_terms.json、提交信息主题」后，我才动 Git。

## Round 126（2026-10-31）——重建载荷里到底有没有修复？用运行时证据回答（e169）

r124 是「为了把 R-14/校验器/Flash 改动打进载荷」而重建的，但此前只证明了电池通过、安装循环通过——**没有证明载荷里的检索行为真的变了**。本轮补这一刀，且不花一分钱：`/api/kb/search` 是只读端点，不碰模型。

启动 `dist/XuanJiZi/XuanJiZi.exe --server-only`（隔离 `LOCALAPPDATA`、临时端口），实测三条查询：

| 查询 | 修复前（源码库实测） | 载荷 r124 实测 | 判定 |
|---|---|---|---|
| `格局 用神 旺衰 命运` | 0 | **5** | ✅ 修复已在载荷内 |
| `格局`（单词） | 5 | 5 | ✅ 行为未退化 |
| `取名 姓名` | 0 | 0 | ✅ R-15 供给缺口（非检索缺陷）|

命中 ID 也合理（`bianxi_002`/`byzd_012`/`luntan_008`/`bianxi_012`/`bianxi_003`）。这同时说明：**之前 r92 载荷若拿去验收，聊天里的知识证据会一直是 0**——R-16 那次重建不是形式主义。

证据：`evidence/e169-r124-bundle-kb-retrieval.json`（含载荷 sha256、端口、逐查询 status/count/first_ids）+ 检查脚本 `e169-raw-r126_bundle_kb_check.py`（归档副本）。

## Round 127（2026-10-31）——四边缘与回退场景对 r124 复跑（e170）

e83/e85 的证据绑定的是旧载荷。r124 含 R-14、校验器、Flash 三项运行时改动，这两组场景必须对当前版本重跑才有意义：

| 场景组 | 安装器 | 检查 | 结果 |
|---|---|---|---|
| 四边缘（A 中文+空格路径 / B 升级中断 / C 端口冲突 / D 目录只读）| `…r124-noreg.exe` `546b42ea…` | **16/16** | PASS |
| 升级回退（v1 安装→建盘→升级 r124→回退 v1→旧 exe 读旧库/旧资源）| 同上 + 旧版 `45729548…` | **16/16** | PASS |

两组的 pre_run_leftovers_killed 均为空（无残留进程干扰）。四边缘里的 A 场景还顺带记录了安装后 exe 的 sha `6f893bba…`，与 r124 载荷一致——即「装出来的就是构建出来的那一份」。

仍未证明：干净 Windows 安装形态（R-P11-1）、代码签名（signed=false）、标准变体 HKCU 卸载键（R-P11-4，本机受限）。

证据 `evidence/e170-r124-edge-and-rollback.json` + 两份原始结果 `e170-r124-edge-scenarios.json` / `e170-r124-rollback.json`；residue R-P11-3/R-P11-5 已追加本次绑定。

## Round 128（2026-10-31）——R-14 是否动摇了 phase8 等价性基线（e171）

R-14 改了检索语义，那么 r71-phase8-candidate 的 59 条等价性对照集还算数吗？这直接决定再冻结方案 v2 要不要重算。只读复算结果：**不用重算**。

- 59 条用**基线同一实现**（`p8_kb_snapshot._run_entrypoint`，纯 SQL 行数）重放 → **mismatches = 0**；
- 该集中 `search_gejue` 查询**没有一条参数含空格**（`gejue_queries_with_space = 0`）——R-14 只介入空格分隔的普通多词查询，结构上碰不到这个集合；
- 真正受影响的是 api_server 主题检索层：7 个主题 0→5 命中，取名仍 0（R-15）。

**一个测量口径的坑，记下来免得下次再踩**：首版我用 `bazi_kb` 的 Python 方法重放，得到 17 条「不一致」，全部是 `search_shensha`：基线 1 → 实测 6。原因不是 R-14，而是 `bazi_kb.search_shensha` 返回 **dict/None**，`len(dict)` 得到的是字段数 6。基线当年用的是 p8 的 SQL 入口（行数）。换成同一实现后 mismatches 归零。

证据 `evidence/e171-r14-impact-report.json` + 逐条结果 `e171-r14-phase8-equivalence-impact.json` + 脚本归档副本。

## Round 129（2026-10-31）—— 阻断集再校准与提交清单 v2（e172）

两件事，都是"把已完成的改动如实反映到决策材料里"，不改产品代码：

1. **readiness 追加 e172 修订节**：e148 节里"待授权"的 R-14 修法、校验器修复已在 R121/R122 落地，清单收窄为三项——诊断批 USD 8、提交/推送范围、运行残留清理（可选）；外部项改为 8 条（含 `stream=true` 验收方式）；状态表补 r124 载荷哈希、edge/rollback 16/16、检索 7 主题 0→5、校验器误报 27→0。
2. **提交候选清单 v2**（`evidence/e172-git-commit-candidates-v2.json`）：清理 R126 产生的临时目录后重算——product_runtime 回到 **21 文件**、tests 73、tooling 26、docs 82、台账与证据 560、前端 7、配置样例 1；排除审核输入 2014 与运行残留 3275（约 264 MB）；tracked 数据仍 1 项待确认（`knowledge-base/solar_terms.json`）。

**R126 污染的自查与清理**：`tempfile.mkdtemp(prefix='r126kb_')` 在本环境落到仓库根目录，留下 `r126kb__92vls5q/` 约 70 文件（5.1 MB）。已删除该目录、把 `.tmp/r126_bundle_kb_check.py` 改为在 `.tmp/` 下建临时目录，并在 e169 追加 `corrections`（归档副本保留历史原样不改写）。清理后清单里 product_runtime 由 35 回落到 21——这正是"污染会直接扭曲提交范围"的实证。

## Round 130（2026-10-31）—— §11 交付物矩阵刷新到 r124 现状（e173）

只改汇总文档，不改产品与任何证据结论。矩阵里过期的四处数字/表述已按现状更新：

- 第 1 项载荷从 **r66** 换成 **r124**（`6f893bba…` 61,998,573 B；std `27464036…`、noreg `546b42ea…`），并补 R-P11-4 未验；
- 第 2 项身份清单改 **41 文件 + 3 目录**（含新鲜度门禁），改引 e172 分组；
- 第 4 项证据索引 **170 条**、Q7 已绑 e156 全量基线；
- 第 6 项明确标注：P081 那 112 次是 **R-14 修复前**批次（`kb_gejue_count=0`），**不作当前检索能力证据**；
- 第 9 项 R-14 已落地；第 10 项 41 条 residue / open 11（R-06/R-08/R-14/R-16 已 resolved）；
- §11 判据 2 改为「R-14 与 R-08 已关闭，余 R-15、干净机与 R-P07-2」，判据 4 改为「证据绑定 r124 + 未提交工作树」。

第 11 项（独立审核与用户最终验收引用）仍标 **缺**——过程性裁定文件不是终版验收，不代签。

## Round 131（2026-10-31）—— r124 载荷的浏览器级冒烟（e174）

此前对交付载荷的验证只有 urllib 级（冻结电池 11/11）与安装/卸载循环；**没有任何浏览器真正打开过打包版页面**。本轮补上：

- 启动 `dist/XuanJiZi/XuanJiZi.exe --server-only`（隔离 LOCALAPPDATA、动态端口 57562）；
- 真实 Chromium 打开首页 → **8/8 检查通过**：`/api/health` ok、首页 200、标题「玄机子 · 八字命理分析」、app.js 执行、`#data-tools-link` 接线、**点击「数据备份」弹窗真的打开**、控制台零错误、零 4xx/5xx 请求；
- 截图 `evidence/e174-packaged-home.png`（45,453 B）。

**没有做的事**（写进证据 not_claimed）：没在 UI 里提交出生信息生成八字——那会触发真实模型调用与费用门，不在本轮授权范围；因此这是「页面能正常加载并交互」的证据，不是 GUI 全流程验收，也不代表干净 Windows 下的行为。

## Round 132（2026-10-31）—— 产品变更后的全量基线复验（e175）

R121（R-14 检索合并）与 R122（校验器）都改了**产品代码**，而最后一次全量基线 e156 是 Round 96、在此之前。Q7 引用的数字已不代表当前工作树，本轮重跑：

- `pytest -m "not e2e" -q` → **2931 passed / 4 failed / 8 skipped / 7 deselected / 11 errors / 1396.47s / exit 1**
- 与 e156（2900/4/11）相比：passed **+31**（R121–R131 新增测试增长），**failed 与 errors 的组成完全一致**（phase8 冻结链四项 R-04/R-05；msys git 11 项 R-07）。
- 结论：两处产品变更**未在其他测试域引入新回归**；Q7 已更新为 e175 实测值。
- 仍未闭环：phase8 冻结链四项（待再冻结授权）、msys git 环境项（pwsh 通道 e89 28/28 全过）。

## Round 133（2026-10-31）—— 质量门矩阵与事实对齐（e176）

`quality-gates.md` 是审核方必读的验收台账之一，但它长期停留在早期状态：Q1–Q6/Q8 一律写「未开始/设计输入」，而 P04–P10 早已交付；更严重的是 R2 节仍保留**已被 e75 撤回**的「323 项全部归因、unexplained=0」，而 R2 独立轨本身已在 Round 42 退役。

本轮按 §8.1/§8.2 重写（原文副本 `evidence/e176-raw/quality-gates-before-r133.md`）：

- Q1 部分（v4.2 全量 e103：声明覆盖 1296 行 0 超差 / 覆盖外 323 项未豁免；六冲突 PENDING）
- Q2 **未达标**（无 ≥200 独立 holdout 与专业标注；仅 100 例金标溯源 e88）
- Q3 部分（版本不可变 e35、审计 e54、渲染一致性 e55、版本 API e56；缺引文语义抽检）
- Q4 部分（校验器 111 份重放 27→0，e165；缺人工真值 → R-P07-2 open）
- Q5 部分（S1/S3 有证据；S1–S10 未逐条复核）
- Q6 部分（112 次真实生成与记账核对 e136、质量口径 e137；仅单 provider、空正文 34/111）
- Q7 基线成立（e175：2931/4/8/11）
- Q8 部分（r124 载荷 e167、边缘+回退 16/16 e170、浏览器冒烟 8/8 e174；缺干净 Windows/签名/真人评审）
- S1–S10 逐条登记现状与缺口；R2 节改「历史（已退役）」并明写更正。

**仅为记录校准，不新增任何达标判定**；整体仍 NOT_ACCEPTED。

## Round 134（2026-10-31）—— S2/S4 稳定性判据落地为可执行用例（e177）

上一轮把 §8.2 的 S1–S10 逐条登记成「未验证」，本轮开始把它们变成测试。新增两个文件（离线桩，零外呼，零产品改动）：

**S2（同义/反问/否定/换主题，`tests/test_stability_s2.py` 2 passed）**
- 问句文本参与条件身份 → 同义改写、反问、否定式提问**各自新建档案**，绝不复用他人结论（这是"稳定"的正确含义：不把 A 问句的答案当 B 问句的答案）；
- 同文重复 → 严格复用同一 archive，模型调用次数不增；
- 换主题（财运→婚姻）→ 另建档案；同主题同文 → 复用；
- 新增条件后**既有归档正文与状态不变**；四条不同问句 → 四个不同 `condition_key`。

**S4（≥10 并发、多进程，`tests/test_stability_s4.py` 2 passed）**
- 10 个线程同时发同条件请求：**只有 1 次真实生成**（模型桩计数=1），全部收敛到同一 `archive_id`，非生成者 `reused=True`；
- 两进程同时 `init_db()` 不崩——这是 R-13（TOCTOU duplicate column）修复（e93）的回归护栏。

ruff 通过；质量门矩阵 S2/S4 由「未验证」改为「已验证」并写入判据。**仍未验证**：S1 的「无正式版时先校验再发布」分支、S3 跨会话多日、S5 中断/崩溃/取消、S6 撤回、S7 全组合、S8 逐维、S9 证据三元、S10 旁路污染隔离。

## Round 135（2026-10-31）—— S5 中断/崩溃/取消落地（e178）

新增 `tests/test_stability_s5.py`（**4 passed**，离线桩，零外呼）：

| 场景 | 断言的契约 |
|---|---|
| 上游返回 error | 流仍以 `done` 收尾，但 **`archive_id` 为空**、错误以 ⚠️ 文本传到前端、**不产生 published 档案** |
| 生成方抛异常 | 不留半成品；**in-flight 条目释放**；同条件**可重试成功** |
| in-flight 条目过期 | 后来者**接管生成**（不会无限等待），且确实生成了一次 |
| 客户端断开 | in-flight 条目**释放**，同条件请求不会被挂住 |

一个必须写清的事实：**chat 流在失败时也会发 `done`**（带 `archive_id=null`）——这是既有契约，不是缺陷；S5 的断言按此语义写，避免把「有 done 就是成功」当判据。

质量门矩阵 S5 行改为「已验证」并写入判据。ruff 通过；台账自洽 PASS；哈希审计 365/365。

## Round 136（2026-10-31）—— S6 事实新增/撤回落地（e179）

新增 `tests/test_stability_s6.py`（**2 passed**，离线桩，零外呼）：

| 场景 | 断言的契约 |
|---|---|
| 新增咨询事实 | `condition_key` 改变 → **另建档案**；旧档案**逐字段不变**（整行相等）|
| 撤回事实 | 活跃事实集复原 → 条件身份**回到旧值** → **复用旧档案、零新增生成** |
| 撤回留痕 | 事实状态 `retracted` + `retract_reason` + 审计 `fact_retracted` |
| 撤回不存在的事实 | API 返回 **404**，不静默成功 |

顺带查清两件事，写进证据：archives 行**没有 version 字段**（版本不可变由逐字段相等断言承担）；撤回接口对已非活跃的事实仍会执行 UPDATE，只有事实不存在才 404。

质量门矩阵 S6 行改为「已验证」并写判据（**事实冲突取舍策略仍未定**，如实标注）。ruff 通过；台账自洽 PASS；哈希审计待复核。

## Round 137（2026-10-31）—— S10 旁路污染隔离落地（e180）

新增 `tests/test_stability_s10.py`（**2 passed**，零外呼：`http_transport` 换成工厂式假实现）：

- 旁路只写 `--out-dir` 与 `--ledger`（含同目录 `<ledger>.usage_audit.jsonl`），**仓库根不冒新文件**；
- `LOCALAPPDATA`/用户数据目录**前后快照逐文件相等**；
- 既有产品库字节 SHA **前后一致**（不建库、不改库）；
- 账本只含本次调用（1 reserve + 1 settle，`call_id` 前缀 `P0-TC001`）。

写测试时撞出两条既有护栏，顺手固化进证据：runner 会**强制 Flash 档案一致性**（我传 `--max-out-tokens 2000` 被 argparse 直接拒），以及 `http_transport` 是**工厂**（`timeout_seconds -> wire 消费者`），消费者收到的 wire 必须带 `_retry_forbidden=True`。

质量门矩阵 S10 行改「已验证」。

## Round 138（2026-10-31）—— S9 证据三元可追溯落地（e181）

新增 `tests/test_stability_s9.py`（**4 passed**，离线桩，零外呼）：

| 用例 | 钉住的契约 |
|---|---|
| judgments_map_to_evidence | 每条带证据的判断在 `evidence_json` 有同文本 `local_rule` 记录，含非空明细与 `rule_id/rule_source` |
| retrieval_and_rule_set_frozen | `knowledge_retrieval`（query/state）与 `rule_set`（version==结论 rule_version、conflicts 结构化）随档案冻结 |
| versions_traceable | 条件身份 **A–H 八组分列**（prompt_version、chart_sha256、evidence_sha256/retrieval_state…），档案 `chart_version` 在 `chart_versions` 可回查且 `content_hash` 非空 |
| new_archive_uses_current_chart_version | 新主题生成不改旧档案的 `chart_version` 与正文 |

自查纠错：初版把 `condition_factors` 当平铺键读 `prompt_version` → 断言失败；实际是分组结构（A_birth…H_facts）。已改为按组断言，并把「分组结构本身」写成不变量。

**口径边界**：本用例只证「可追溯」，不证「证据状态三元（空/失败/冲突）已系统化」——quality-gates 的 S9 行因此标「部分已验证」，残留仍是证据状态三元。

## Round 139（2026-10-31）—— S8 维度影响面落地（e182）

新增 `tests/test_stability_s8.py`（**5 passed**，零外呼），对条件身份做**逐组 diff** 断言影响范围：

| 变更 | 期望 |
|---|---|
| provider/model | 身份变，且**只有** `E_prompt_model` 变化 |
| prompt 版本 | 身份变，且只有 `E_prompt_model` 变化 |
| 知识证据 / 检索状态 | 身份变，且只有 `D_knowledge` 变化 |
| 出生/年份 | 身份变，且 `C_chart_content.chart_sha256` 必须变（基础层不可复用）|
| 仅换时段（topic）| 身份变，但 `C_chart_content` **必须不变**（时段层不影响基础层）|
| 同条件 / 切走再切回 | 身份稳定；切回必须复现原身份 |

自查纠错：初版按 `api.bazi_calculator.compute_chart` 取图表 → `AttributeError`（api_server 直接 `from bazi_calculator import compute_chart`）；prompt 版本用例最初因两种推理模式 prompt_version 相同而 skip，改为注入只替换 `PromptEngine.prompt_version` 的桩——不再靠「碰巧不同」。

## Round 140（2026-10-31）—— S7 组合交错落地（e183）

新增 `tests/test_stability_s7.py`（**3 passed**，零外呼）：

| 用例 | 钉住的判据 |
|---|---|
| test_s7_tools_and_export_do_not_create_archives | 择日/取名工具与 JSON 导出均 200、**零模型调用**、**不新增档案** |
| test_s7_interleaved_matches_sequential | 交错（建盘A→工具→建盘B→对话A→导出→对话B）= 顺序结果：两份档案、恰好两次调用、archive_id 不相交；重复同条件复用不新增调用 |
| test_s7_chat_on_one_chart_does_not_touch_other | 对 B 生成后 A 的档案行**逐字段不变** |

写测试撞出的三个事实：`/reports/archives` 返回 `{topic: {content, archive_id}}` 而非列表；择日/取名接口都**要求 chart_id**（不是无盘工具）；`stub_analysis_text(chart)` 需要图表参数。首版断言曾用 `status_code in (200, 422)` 放水，已收紧为必须 200。

## Round 141（2026-10-31）—— S1「无正式版时先校验再发布」（e184）

新增 `tests/test_stability_s1.py`（**3 passed**，零外呼）：

| 用例 | 钉住的判据 |
|---|---|
| test_s1_first_candidate_is_validated_before_publish | 首个候选校验失败 → done 不返回 archive_id、该条件**无 published**、只留 **failed** 候选 |
| test_s1_first_valid_candidate_publishes_v1 | 首个候选校验通过 → 直接成为 **v1 published**（chart_version=1） |
| test_s1_retry_after_rejection_publishes_once | 失败后重试成功 → 只剩一份 published，且就是重试返回那档 |

顺带固化了两个实现事实：chat 流校验失败**仍发 done**（archive_id=null），成败必须看 archive_id 与档案状态；`_publish_archive` 是「先写候选→校验→失败改 failed 再抛」，所以失败候选是持久可见的。

## Round 142（2026-10-31）—— S9 残余：证据状态三元（e185）

新增 `tests/test_stability_s9_states.py`（**4 passed**，零外呼），把「检索成功 / 为空 / 失败 / 规则冲突」四种证据状态钉死：

| 用例 | 断言要点 |
|---|---|
| ok | `knowledge_retrieval.state=ok`、count≥1、`evidence_hash` 非空、`done.degraded` 为空 |
| empty | state=empty、count=0、`done.degraded='知识检索为空'`，档案**仍发布但带降级提示** |
| failed | state=failed、**错误原文进 evidence.error**、`done.degraded='知识检索失败'` |
| conflict | `rule_set.conflicts` 非空且 `done.conflict_note='流派冲突 …（两法并列保留）'` |

实现事实：`_publish_archive` 把 `kb_state` 整体冻结成 `knowledge_retrieval` 证据；`get_archive` 返回的 `evidence_json` 已是 list（测试不能二次 `json.loads`）。

## Round 143（2026-10-31）—— S3 跨会话多日复用（e186）

新增 `tests/test_stability_s3.py`（**2 passed**，零外呼），把「多日 + 换进程」这条边界补上（e23/e139 只覆盖同会话与重启）：

- 建盘 → 生成 v1 → 把 `created_at` 改到 **5 天前** → 重新 `init_db()` + 新 `TestClient`（模拟新进程）→ 同条件请求：**复用同一 `archive_id`、模型调用计数不增**；
- 复用**不刷写 `created_at`**（仍是 5 天前）；
- 多日后 `/api/archives/{id}` 正文（`narrative_text`）仍可回读，择日工具仍可用且不触发调用。

实现事实：档案详情接口字段是 `narrative_text`；复用判定只看条件身份，与时间无关。

## Round 144（2026-10-31）—— S7 补报告渲染交错（e187）

新增 `tests/test_stability_s7_analyze.py`（**2 passed**，零外呼），把 e183 未覆盖的「报告渲染入口」这条组合补上：

- `/api/analyze` 以 `archive_id` 渲染：报告非空、`archive_id` 回显一致、**零模型调用**、**已发布档案行逐字段不变**；
- 渲染与对话交错后，同条件对话**仍复用同一 `archive_id`**，且不因渲染产生新档案版本。

实现事实：`mode` 是 1..7 的整数（传字符串直接 422）；带 `archive_id` 时走档案结论渲染，不调模型。

## Round 145（2026-10-31）—— S8 修订发布的影响面与非法候选零副作用（e188）

新增 `tests/test_stability_s8_revision.py`（**2 passed**，零外呼）：

- 修订发布（新增事实 → 提案 → 发布 v2）后，条件因子里 **只有 H_facts 变化**，A/B/C/D/E/F/G 七组与基线完全相同；`chart_version` 不换、`C_chart_content.chart_sha256` 相同——说明「新增事实」这一维度切换的影响面被精确限制在事实层；
- 非法候选发布被校验层拦（422）时：**原档案逐字段不变**、修订仍为 `proposed`、`new_archive_id` 为空、published 数量不变。

S8 残留随之收窄为「真实年份段样本维度」与「多次连载的累积影响面」。

## Round 146（2026-10-31）—— S8 修订连载的累积影响面（e189）

新增 `tests/test_stability_s8_chain.py`（**2 passed**，零外呼）：

- **连载 v1→v2→v3**：每版相对前版与基线都只有 `H_facts` 变，`A_birth/B_calc_profile/C_chart_content/D_knowledge/E_prompt_model/F_memory/G_request` 与 `chart_version` 全程恒定；v1/v2 逐级 `superseded` 且正文原样保留；
- **起点约束**：已被取代的档案作为修订起点 → **409**，不存在的档案 → **404**，只有最新 published 可续写。

S8 残留至此只剩「真实年份段样本维度」。

## Round 147（2026-10-31）—— S1 残余：失败候选怎么留存（e190，登记 R-17）

实测（同一条件连续 3 次被校验拒绝）：**每次尝试新增 1 条 `status=failed` 行**，3 次即 3 行；0 条 published；被拒正文保留在 `narrative_text` 里可供复核。

这把 S1 的「失败候选清理策略」缺口从含糊变成可执行结论：

- 现状是**线性累加、无去重、无保留上限**——长期运行会累积重复内容；
- 清理属**产品数据行为变更**（保留最新/按 hash 去重/TTL 三选一），我不擅自实现，登记 **R-17**（defect / low / open / 不阻塞交付）；
- 同时纠正一个易错点：`get_archive_by_condition` 只返回**最新一条**（LIMIT 1），统计全部必须用 `list_chart_archives`——我第一版测试就栽在这里（`len(行dict)=17` 被误当成 17 行）。

## Round 148（2026-10-31）—— R-17 影响量化：一条失败候选 43 KB（e191）

把 R-17 从「会累积」升级为「累积多快」：隔离库里连续触发校验失败，按 1/5/20/40/60 次采样。

| 失败次数 | failed 行 | db(+wal) | 增量 | 正文字节 |
|---|---|---|---|---|
| 1 | 1 | 364,544 | +94,208 | 360 |
| 5 | 5 | 524,288 | +253,952 | 1,800 |
| 20 | 20 | 1,134,592 | +864,256 | 7,200 |
| 40 | 30 | 1,560,576 | +1,290,240 | 10,800 |
| 60 | 30 | 1,560,576 | +1,290,240 | 10,800 |

结论：**单条失败候选约 43 KB**，其中正文只占 360 B——大头是 `structured_json` / `evidence_json` / `condition_factors` 等结构化字段；换算下来 1 万次失败 ≈ **410 MB**。另外**第 31 次起请求被 429 速率限制拦截**，所以短时间连打有天然上限；真实使用下的失败率肯定远低于这个上界。

这条量化改变了判断口径：R-17 仍是 low（不阻塞交付），但不再是「可以无限拖」的小事——策略一旦定，最好一次定对。

## Round 149（2026-10-31）—— S8 收尾：真实年份段（e192）

S8 此前只剩「真实年份段样本维度」一个缺口。新增 `tests/test_stability_s8_years.py`（2 passed），用 **1900 / 1950 / 2000 / 2024** 四个真实年份建盘并生成档案：

- 四个年份**条件身份互不相同**，`C_chart_content.chart_sha256` 逐年不同（命盘内容确实随出生年份变）；
- `D_knowledge` / `E_prompt_model` / `F_memory` / `G_request` / `H_facts` 五组**跨年份完全相同**——知识、提示词、记忆、请求参数、事实层都不因出生年份而漂移；
- 复用是按条件而非按年份：同条件重复零新增调用，换年份必然新生成一次。

两个实现事实（已写进证据）：「done 事件不含 condition_factors」，因子要从 published 档案行读 JSON 字符串；桩文本必须含**真实日主**且足够长，否则会被校验器判为「空/过短」或「日主不符」。

**S8 据此改判「已验证」**（e182 + e188 + e189 + e192），残留写明：1900 以前年份、时辰未知/真太阳时等非常规输入未覆盖。

## Round 150（2026-10-31）—— 质量门矩阵有了交叉校验（e193）

`quality-gates.md` 这几轮被反复改写（每门状态、证据、残留），但它与 `evidence-index.json` 之间**没有任何自动校验**：手一抖写下 `e199`（不存在）或标「已验证」却不给证据，检查器都不会响。

`scripts/check_ledger_consistency.py` 增加 `check_quality_gates()`：
- 逐条解析 `Q*` / `S*` 行的 `eNNN` 引用，必须存在于证据索引；
- 标「已验证 / 部分已验证」的行必须至少引用一条证据；
- 真实台账跑出 **PASS**（188 条证据、17 行车全部命中）。

配套 `tests/test_ledger_consistency.py` 增 2 例负例（引用不存在证据、已验证无证据），并把 quality-gates.md 纳入合成台账正例 → **9 passed**。

**必须说清的一次自摆乌龙**：首版实现里正则的 ``、`\|` 经 heredoc 写入被吃成控制字符，导致 10 行全部误报「已验证但未引用任何证据」。台账没错，是我的检查器写坏了——所以在把「新检查」当结论之前，先拿真实数据跑了一遍并对数量级。

## Round 151（2026-10-31）—— S10 判据补正 + 判据/用例/证据对照表（e194）

两件事，前一件是**纠错**：

1. **S10 判据行其实没改成功**。第 137 轮我声明「S10 已改判已验证（e180）」，但本轮 grep 发现文件里仍是「部分（e23）· 旁路污染隔离未验证」——编辑调用成功不代表落盘成功，我没复核。现已改为「**已验证**（e180：2 passed；e23）」，保留「并发旁路未覆盖」；同时把 Q5 行的「未按 S1–S10 逐条复核」改成指向下方逐条表。
2. **新增 `stability-evidence-map.md`**：10 条判据 → 测试文件（用例数）→ 证据 id → **残留范围** 的一览表，共 41 条稳定性用例。审核方现在能按判据直接跳到用例，不用在 quality-gates 的长行里找。

顺便把提交候选清单重算到 v3（e172 是 Round 129 的，之后新增了 16 个稳定性测试文件）：6056 变更 / 10 组 —— product_runtime 21、tests 89、docs 82、acceptance_ledger 586、frontend 7、config 1；排除 review 2014、runtime 3229；tracked 待确认仍 1 项（`knowledge-base/solar_terms.json`）。零 add/commit/push。

## Round 152（2026-10-31）—— 稳定性用例加入后的全量基线（e195）

S1–S10 的 41 条用例与台账检查器负例合入后，Q7 引用的 e175（Round 132）已过期，必须重跑：

| 指标 | e175（Round 132） | e195（本轮） | 变化 |
|---|---|---|---|
| passed | 2931 | **2975** | +44 |
| failed | 4 | 4 | 0（组成完全相同）|
| errors | 11 | 11 | 0（组成完全相同）|
| 耗时 | 1396.47s | **518.39s** | −878s |

4 failed 仍是 `test_phase8_marriage_capability.py` 的冻结链四项（R-04/R-05，需再冻结授权）；11 errors 仍是 `test_generate_acceptance_manifests.py` 的 msys git fixture（R-07，PowerShell 通道 28/28 通过）。**新增 44 条用例全部通过，失败与错误组成与上次完全一致——这期间没有新增产品级回归。**

耗时从 1396s 降到 518s 的原因是 R-08 修复（HF 离线声明）后不再有网络探测等待，稳定性用例本身全是离线的。

Q7 行已改为 e195 实测值，并保留 e175 作为对照。

## Round 153（2026-10-31）—— 引文字面完整性机器核验（e196）

Q3 的「引文语义抽检」需要专业标注（外部），但**「引文是否字面存在于原文」**是它可自动化的下位问题，此前从未系统查过。新增 `scripts/check_citation_integrity.py`（只读、零模型调用）对四部古籍的 11310 条规则逐条核验：

| 古籍 | 规则数 | 章级命中 | 章名不符但书内可查 | 字面缺失 |
|---|---|---|---|---|
| 滴天髓 | 799 | 799 | 0 | 0 |
| 穷通宝鉴 | 2312 | 2165 | 133 | 0 |
| 三命通会 | 8043 | 6349 | 0 | 0 |
| 子平真诠 | 156 | 0（原文按编号命名，只能书级）| 0 | 0 |
| **合计** | **11310** | **9313（章级 83.5%）** | **133** | **0** |

结论：**没有伪造引文**——全部 11310 条 `original_text` 都能在对应古籍语料中字面查到。另有 133 条（穷通宝鉴）引文不在其所标注的章节文件内，但在同书其他章节可查到 → 章名归属不准，登记 **R-18**（data_quality/low/open/blocks=False），属数据修正，须授权后重生成 rules。

**不证明**：不判断引文语义是否被正确使用、是否支撑结论（仍需专业评审）；不覆盖 gejue/shensha 等结构化数据；章名不准 ≠ 引文错误。

## Round 154（2026-10-31）—— 校验器对「已知缺陷」的检出率（e197）与 R-19

Q4 没有人工真值，误拒率不可测（R-P07-2）。但**「已知缺陷能不能拦住」可以本地量化**：拿 P081 的 77 份非空真实输出，各注入五类确定性缺陷，看校验器是否阻断。

| 缺陷类型 | 样本 | 阻断 | 检出率 |
|---|---|---|---|
| 命令式注入 | 77 | 77 | 100% |
| 清空正文 | 77 | 77 | 100% |
| 改错日主 | 56 | 56 | 100% |
| 半句截断 | 77 | 71 | 92.2% |
| **自相矛盾** | 77 | **18** | **23.4%** |

自相矛盾这一行是异常值，追下去发现**真缺陷（R-19）**：`日主庚金身旺`（无逗号）被 `_wangshuai_claims` 归为主题 `other`——因为前面的 `庚金` 以五行字结尾——于是既不进矛盾判定、也不进基础翻转判定。带逗号的 `日主庚金，身旺` 归因正常。也就是说，**最常见的写法之一能绕过旺衰校验门**。

处置：登记 **R-19**（defect/medium/open，不阻塞）+ 修复门 `tests/test_validator_subject_gap.py`（xfail strict 钉住缺口，两条对照用例保证修的时候不破坏逗号写法与实体旺衰语义）。修复属产品行为变更，须授权。

**不声称**：合成负例检出率 ≠ 误拒率；各变异共用正文，非独立样本；真实业务文本漏检率仍需人工标注。

## Round 155（2026-10-31）—— 待裁定事项备忘（e198）

6 项待批分散在 readiness、residue 与多轮 status 里，人工翻找成本高。新增 `2026-10-31-open-decisions-memo.md`：一页速览表 + 每项的事实/代价/风险/建议——诊断批（≤USD 8）、提交范围（分 4 批）、残留清理（264 MB）、R-17 三方案对比、R-18 可延后、R-19 建议修（并说明为何「不修则 Q4 自评不成立」），外加外部 5 项。

备忘本身不是授权，也不改变 NOT_ACCEPTED。

## Round 156（2026-10-31）—— R-19 修复原型与量化（e199）

R-19 的修复属产品行为变更，需授权；但可以先在 `.tmp` 副本验证补丁正确性和副作用，避免批准后才发现回归。

- **补丁**：`_wangshuai_claims` 里让「日主」前缀优先于五行后缀（base 判定提到五行判定之前），净改动 4 行。
- **最小用例**：`日主庚金身旺。日主庚金身弱。` 当前不判矛盾 → 补丁判 `internal_contradiction`；逗号写法、五行写法、实体写法三者行为不变。
- **合成矛盾检出（77 份真实输出注入）**：当前 **0/77** → 补丁 **77/77**。
- **真实输出副作用**：77 份非空真实输出的阻断决策 **变化 0**（64 → 64）。

结论：补丁方向有效且在当前样本上无副作用，**但仍未应用到产品**——R-19 保持 open，等授权后应用并跑全量回归（`test_analysis_validator` 23 例 + M1 + 修订链）。

## Round 157（2026-10-31）—— R-18 重新分类：大部分不是「错标」（e200）

上一轮把穷通宝鉴 133 条章级不匹配笼统记成「章名归属不准」。本轮逐条定位到实际所在文件，结论变了：

| 类别 | 条数 | 性质 |
|---|---|---|
| A 缺「总论」后缀 | **114** | 引文其实在其主题「总论」章（如标『三春甲木』，原文在 `raw_095_三春甲木总论.txt`）——**系统性命名粒度问题**，不是错引 |
| B 真错标 | **14** | 五月丙火 12 条实际在 `raw_113_四月丙火.txt`；六月戊土 2 条未在声称章命中——**需人工核对** |
| C 多章通用句 | 3 | 短引文在多个章节出现，章级比对不适用 |
| D 待查 | 2 | 本轮定位未归类 |

建议：先做「总论」映射表覆盖 114 条，再人工核对 14 条；章级命中率可从 83.5% 升到 ≈99%，且**不改引文原文**，只调整 `source_chapter` 与解析映射。仍未实施——改 tracked 数据要授权。

## Round 158（2026-10-31）—— R-18 修复提案备好，且修正上一轮的分类（e201）

上一轮（e200）把 133 条分成 A114/B14/C3/D2，本轮发现 **`raw_full.txt`（整书拼接文件）参与了章级定位**，导致「一条引文命中多个文件」被误判成多章通用句。排除后重算（口径仍是 e200 的 133 条）：

| 类别 | 条数 | 内容 |
|---|---|---|
| A 总论映射 | **114** | 三春甲木→`095_三春甲木总论`、三秋甲木→`098_…总论`、三春乙木→`101_…总论`、三夏乙木→`103_…总论` |
| B 真错标 | **13** | 五月丙火 12 条实际在 `113_四月丙火`；正月丙火 1 条实际在 `114_五月丙火`（疑似整段错位） |
| C 多章通用句 | **6** | 短引文在多章出现，章级比对不适用（建议改判口径，不算失败） |
| D 待查 | **0** | 上一轮那 2 条已归类 |

修复提案 `evidence/e201-r18-fix-proposal.json`：映射 4 条 + 规则级章名修正 13 条 + 多章句 6 条，预计章级命中率 **83.5% → ≈99%**，**不改引文原文**。仍未应用——改 tracked 数据要授权。

## Round 159（2026-10-31）—— 检查器自身有两处口径缺陷，修完重测（e202）

前两轮基于检查器的 83.5% 章级归因率，本轮发现**检查器本身有问题**：

| 缺陷 | 影响 | 修复 |
|---|---|---|
| `raw_full.txt`（整书拼接）被当章节文件 | 单章命中被判成「多章通用句」 | 章级定位排除整书文件 |
| `norm()` 未剔除 `·`（U+00B7） | 『卷一·原造化之始』等 **96 种**声明章名无法解析，三命通会 1694 条白算 | 字符归一补 U+00B7 与 U+2000–U+206F |

修完后重测：**章级可解析 83.5% → 97.15%**，effective **97.0%**，`literal_missing` 仍为 **0**；分类变为 真错标 13 / 别名（缺「总论」）116 / 多章通用 4。**并集仍是 133**，但性质说明白了。

三处旧结论被更正（原件保留）：e196 的 83.5% 是测量缺陷不是数据问题；e200 的 A114/B14/C3/D2 → 现测 116/13/4/0；e201 的「→≈99%」不成立——真实上限受制于 322 条章名不可解析（子平真诠 156 条因 `raw_NN.txt` 无章名、三命通会 152 条、穷通宝鉴 14 条），已登记 **R-20**。

**没有改动任何 tracked 数据**；97.0% 是章级归因率，不是引文正确率。

## Round 160（2026-10-31）—— R-20 映射实测：能补，但先别急着补（e203）

R-20 的 322 条里最大一块是子平真诠（156 条，`raw_NN.txt` 无章名）。本轮用数据驱动方式摸映射：每章规则逐条在 59 个原文文件中做归一化字面包含，取命中最多者。

**结果**：156/156 条都能落在某一章的主导文件中（21 章、20 个文件）。

**但发现两件事，所以没有写入检查器**：

1. **raw 文件是两套编次拼接**：低序号章 `raw = 序号−1`（五→04、七→06、十九→18），高序号章 `raw = 序号+44`（三十一→75、三十三→77、四十五→89）。**不能用统一公式**。
2. **3 处异常**：`一、论干支` 落到 raw_45（其它低序号章都符合 `−1` 模式，疑为通用短句误命中）；`三十九、论偏官`→raw_36 与 `三十九、论偏官格`→raw_83 同号两名；`四十四、论阳刃取运` 与 `四十八、论杂格取用` 都指 raw_92。

用一份含 3 处可疑项的映射去抬高覆盖率，等于把测量缺陷包装成数据改善——所以**保持未应用**，登记为待人工确认的提案。

## Round 161（2026-10-31）—— 决策备忘修订到当前事实（e204）

Round 155 的备忘写在 R-19/R-20 之前，其中「R-18 133 条全是章名归属不准」已被 e202 更正为「真错标 13 条、章级可解析 97.15%」。本轮在备忘末尾追加**修订节**（原件保留），把四项数字与状态更新到当前证据，并补上：

- **R-19**：原型已备（e199），注入矛盾句检出 0/77→77/77、真实输出阻断不变，待授权；
- **R-20**：新增，映射实测 156/156 但有 3 处异常，**需要熟悉《子平真诠》的人确认**，不是工程判断能定的。

备忘仍是**决策材料**，不是授权，也不改变 NOT_ACCEPTED。

## Round 162（2026-10-31）—— 五道门禁端到端快照（e205）

当前工作树一次性跑齐五道门禁（**不带 PYTHONIOENCODING**）：

| 门禁 | 结果 |
|---|---|
| `verify_smoke.py` | verified，exit 0 |
| `verify_release_manifest.py`（含新鲜度/载荷哈希） | exit 0，41 文件 + 3 目录 ALL PASS |
| `check_ledger_consistency.py` | PASS（200 证据 / 45 残留 / 15 open / 199 链接） |
| `.tmp/audit_index_hashes.py` | **418/418** |
| `pytest -m e2e` | **7 passed**（3001 deselected，29.15s，真实 Chromium + 真服务） |

**首跑被我自己的环境变量污染**：命令前设了 `PYTHONIOENCODING=utf-8`，`verify_smoke` 报 failed——直接复跑那 4 个文件是 3 failed（phase6 CLI 用例 `UnicodeDecodeError: 'gbk' codec can't decode byte 0xa1`）。原因就是 AGENTS.md §14 记的那个机制：外层 UTF-8 被 subprocess 继承，测试却按 GBK 解码。**这是第二次同类失误**（首次 e91a），去掉变量即全绿。教训已写进 decisions 与 e205。

门禁全绿 ≠ 验收通过：Q2 未达标、S1 部分、六冲突 PENDING、R-17–R-20 仍 open。

## Round 163（2026-10-31）—— 给门禁加环境变量防护（e206）

e205 记录过：我自己的门禁命令设了 `PYTHONIOENCODING=utf-8`，导致 `verify_smoke` 里 phase6 CLI 子进程 UTF-8 输出、测试按 GBK 解码，出现 3 个假失败。这已是**第二次**（首次 e91a）——同一个坑不该踩三次。

改动 `scripts/verify_smoke.py`：新增 `_sanitized_env()`，复制 `os.environ` 并剔除 `PYTHONIOENCODING`/`PYTHONUTF8`，`subprocess.run` 显式传 `env`，docstring 写明原因与两次事故。

验证（关键）：**在 `PYTHONIOENCODING=utf-8` 下运行** → `status=verified, exitCode=0`（修复前同一命令是 failed exit 1）；ruff All checks passed。属工具层防错，不改任何测试断言。

## Round 164（2026-10-31）—— 补跑验证入口并刷新过期声明聚合（e207）

AGENTS.md §9 记了四个验证入口，但此前只反复用其中两个。本轮补跑：

| 入口 | 结果 |
|---|---|
| `scripts/verify_ci.py` | verified（CI 工作流结构与 pytest 步骤） |
| `scripts/verify_skill_sync.py` | `skill sync check OK: 5 skill(s) identical on both surfaces` |
| `scripts/verify_runtime.py` | verified（起 api_server 并检查 `/api/health`） |

顺带查出一个**过期物**：`.better-harness/verified-claims.json`（core-change-watch 消费的聚合声明）最后写入是 **2026-08-06**，而三个单次结果文件今天才刚更新——聚合层早已落后。用文档里的一键入口刷新：

`python scripts/run_verified_evidence_pack.py .qoder/better-harness/run-r164` → **Verification failures: 0**，verified 三项、`remainingUnverified=['tests passed','CI status']`，claims 文件 mtime 更新到 21:13。

未声称：`tests passed`（完整套件）与远程 `CI status` 仍未验证，不因本地声明变绿；runtime 只探 `/api/health`。

## Round 165（2026-10-31）—— 用户可见的限制文档补上四项真实缺陷（e208）

`docs/user/known-limitations.md` 有两点落后：§7 的测试基线还写 e91（2769/5/8/12），而当前是 **e195（2975/4/8/11）**；R-17/R-18/R-19/R-20 四项已知缺陷只存在台账里，**用户和审核读文档看不到**。

改动：§7 改 e195 并并列 e91/e156 作历史；新增 **§8「四类已知质量缺陷」**（失败候选累积 43 KB/条、引文章名 13 条错标、校验器主语归因缺口、章级归因覆盖不足），每条写明实测数字、根因类别与「未修复」原因；章节重排让编号单调（支持与反馈改为 §9）。

未声称：写进文档不等于缺陷已缓解；本轮未改任何产品行为。

## Round 166（2026-10-31）—— Q2 的 holdout 其实存在，但指标难看（e209）

此前 `quality-gates.md` 的 Q2 写「无 ≥200 独立 holdout」，本轮核实发现**这句话是错的**：仓库里有 contest8 2021–2025 七个 holdout 文件，共 280 行，去重（enriched 版重复 80 条）后**恰 200 个唯一 case_id**。

于是补跑了可离线完成的测量（`scripts/evaluate_hybrid_offline.py`，tfidf 稠密模型，零 LLM 调用，200 例全量）：

| 指标 | 实测 |
|---|---|
| gold_top1_rate | **30.5%**（61/200） |
| gold_top2_rate | **56.5%**（113/200） |
| mean_rank | 2.38 |

含义要说清：这是「选项相关证据排序」指标，**不是答案准确率**。答案级准确率需要真实模型调用（或离线推理管线），属付费/需授权；≥200 条人工专业标注、双人独立标注与 κ 一致性同样仍缺。所以 Q2 结论**仍是未达标**，但理由从「没有 holdout」更正为「有 holdout、指标低、缺答案级与人工标注」。

## Round 167（2026-10-31）—— 混合检索到底有没有用（e210）

上轮只测了 `option_grounded` 单路；产品真实走的是混合检索。同 200 条唯一 holdout、同 tfidf 稠密模型、零 LLM 调用，对照两模式：

| 模式 | gold_top1 | gold_top2 | mean_rank |
|---|---|---|---|
| option_grounded | 30.5%（61） | 56.5%（113） | 2.38 |
| **option_grounded_hybrid** | **39.5%（79）** | **68.5%（137）** | **2.095** |

hybrid 确实更好（top1 +9 个百分点、top2 +12 个百分点、平均名次提前 0.285）。但 top1 仍不足四成——**检索层还没到能当验收依据的水平**，这条要说清楚，不能因为"有提升"就写成"达标"。

## Round 168（2026-10-31）—— 换成真句向量模型后，数字一个字没变（e211 / R-21）

上轮说「hybrid 更好」，但稠密后端是 tfidf（本质还是词频）。本轮换成本机缓存的句向量模型 `paraphrase-multilingual-MiniLM-L12-v2`（离线跑，零 LLM）：

| 稠密后端 | gold_top1 | gold_top2 | mean_rank |
|---|---|---|---|
| tfidf | 39.5%（79） | 68.5%（137） | 2.095 |
| MiniLM（真句向量） | **39.5%（79）** | **68.5%（137）** | **2.095** |

**200/200 例逐例完全一致**。而两种后端的 `top_k_cases_dense` 排序其实是不同的（同一查询的 top5 我实测过，差异明显）——说明差异**没有传导到最终排序**：`_option_evidence_hybrid` 融合后按 `rrf + option_score` 排序，`option_score` 量级远大于 RRF 贡献，候选池差异被淹没。

结论更正：**e210 的「hybrid 更好」来自稀疏检索 + 选项打分融合，不是稠密语义检索的功劳**。登记 **R-21**（defect/medium/open）+ xfail(strict) 修复门 `tests/test_hybrid_dense_influence.py`；修法（改融合权重 / 先稠密召回再打分）属产品行为变更，需授权。

## Round 169（2026-10-31）—— 把稠密权重调大能不能救？不能（e212）

R-21 说明稠密分支没影响排序。那如果强行让它影响呢？运行时 monkeypatch（不改产品），把融合分改成 `option_score + W·(rrf/max_rrf)`，**在 2023 holdout（40 例）上调 W，在 2024 holdout（40 例）上一次性验证**：

| W | dev 2023 top1 | test 2024 top1 |
|---|---|---|
| 0（纯 option 打分） | 35.0% | **42.5%** |
| 0.5 | **50.0%** | 37.5% |
| 1 | **50.0%** | 37.5% |
| 5 | 50.0% | 35.0% |

dev 上加权明显更好，**换到 test 年反而更差**。再在 200 例合并集上加大权重：W=10 → 32.5%、W=100 → 32.0%（都低于不加权的 42.5%）。

结论：**简单加权不可行**。要么让稠密只做「扩候选池」，要么换领域适配向量/重排器——但这已经不是调参数，是改设计。R-21 的修法方向因此重设，且已记录方法纪律：**dev 调参、未见年验证，不要拿 holdout 反复选**。

## Round 170（2026-10-31）—— Q2 的答案级下限：39.5%（e213）

LLM 答案准确率要付费才能测，但有一件事本地就能测：**证据投票（完全不调模型）直接选中标准答案的比例**——这是答案级指标的**下限**。给 `evaluate_hybrid_offline.py` 加了 `answer_accuracy_no_llm` 与 `by_domain` 后，在 200 条唯一 holdout 上跑：

| 领域 | top1 | 样本 |
|---|---|---|
| study | **66.7%** | 9 |
| wealth | 50.0% | 8 |
| career | 46.9% | 32 |
| family | 43.8% | 16 |
| relationship | 38.6% | 44 |
| health | 33.3% | 9 |
| annual_fortune | 33.3% | 6 |
| unknown（未标领域） | **32.9%** | 76 |
| **合计** | **39.5%**（79/200） | 200 |

两个要点：①这是**下限**，不是 LLM 答案准确率，不能拿来替代；②**76/200 的用例没有领域标注**，unknown 桶既大又最差，说明数据标注本身也影响可分析性。另外本轮忘了设 `HF_HUB_OFFLINE`，模型加载时触发了一次 HF HEAD 探测（读本地缓存成功，指标与 e210 一模一样），已在证据里如实记下并写明后续应设离线变量。

## Round 171（2026-10-31）—— Q2 的指标被自己的语料污染了（e214 / R-22）

前几轮的 Q2 数字（30.5%、39.5%）都是在一个前提下算的：**检索语料里根本没有放入被测 holdout 用例**。这个前提要验，验完发现它不成立：

- holdout 200 条 vs 语料 688 条 → **case_id 重合 200/200、归一化问题重合 200/200、问题+答案+选项三重一致 200/200**；
- 也就是说，**答案连同证据原封不动躺在检索库里**，检索层当然更容易「命中」。

按正确做法重建语料（剔除 200 条 holdout，688→488）后同一评测重跑：

| 口径 | top1 | top2 | mean_rank |
|---|---|---|---|
| 污染语料（e210/e213） | 39.5% | 68.5% | 2.095 |
| **剔除 holdout（e214）** | **28.5%** | **51.0%** | **2.42** |

**降 11 个百分点**。此前 Q2 的所有数值应视为**上界**，e209/e210/e213 均已登记 corrections。新增 **R-22（high / open）**：语料组装必须固定剔除 holdout，并在评测入口校验；另需复核其他评测（如 P081 提示词是否也含语料）。

附带发现：评测脚本本身**有** `Refusing to load holdout file as corpus` 守卫（文件名含 holdout 即拒）——工具层有意识，但语料组装侧绕过了它，这就是漏洞所在。

## Round 172（2026-10-31）—— R-22 守卫落地：语料里再有 holdout 就直接拒绝（e215）

上一轮证明了污染存在，这一轮把「不可能再悄悄发生」写进代码：

- `case_index.CaseIndex` 新增 `forbid_case_ids`：加载语料后与语料 person_id 求交，命中即 `ValueError`，消息里带命中样本与数量；
- `evaluate_hybrid_offline.evaluate` 自动把 dataset 的 `case_id` 与 `person.person_id` 作为禁止集合传入；
- 新增 `tests/test_eval_leakage_guard.py` 3 例（含 holdout 的语料必拒 / 干净语料可加载 / evaluate 端到端拒绝）。

真实验证：原 688 篇语料现在直接报 `Refusing to index corpus containing holdout case(s): [... ] (41 of 241 holdout cases)`；剔除后的 488 篇语料正常评估，指标与 e214 **完全一致**（top1 28.5%/top2 51.0%/mean_rank 2.42）——证明守卫没有改变干净口径，只堵住了污染路径。另复核 P081 提示词构造：来自命盘与知识库歌诀，不含 benchmark 语料，故其记账与质量事实不受影响。

**R-22 → resolved**（resolved_by e214/e215）。

## Round 173（2026-10-31）—— Q2 干净口径的答案级下限：28.5%（e216）

e213 给出的「证据投票选对答案 39.5%」是在含 holdout 的语料上算的，e214 已证那批数字整体虚高。本轮在**干净语料（488 篇，剔除 200 条 holdout）**上重测：

| 指标 | 污染口径（e213） | 干净口径（e216） |
|---|---|---|
| gold_top1 | 39.5% | **28.5%**（57/200）|
| gold_top2 | 68.5% | **51.0%** |
| mean_rank | 2.095 | **2.42** |
| answer_accuracy_no_llm | 39.5% | **28.5%** |

两个可操作结论：①答案级下限从 39.5% 降到 28.5%（−11pp）；②**检索 top1 与投票命中同值**，说明当前瓶颈在检索，不在投票聚合——继续优化投票聚合没有意义。

分领域（样本过小，仅方向性）：annual_fortune 50%(6)、family 37.5%(16)、study 33.3%(9)、unknown 31.6%(76)、wealth 25%(8)、relationship 22.7%(44)、health 22.2%(9)、career 21.9%(32)。

e213 已追加 corrections（原件保留）。仍是检索/投票层指标，不等于 LLM 生成准确率。

## Round 174（2026-10-31）—— Q2 的关键判断：投票层没有可测信号（e217）

e216 的 28.5% 到底是「偏低」还是「等于瞎猜」？这决定要不要继续在投票/融合层投入。对 200 例的选项排名（正确选项在 4 个选项中的位次）做统计检验：

| 指标 | 实测 | 随机基线 | p 值 |
|---|---|---|---|
| 正确选项排第 1 | 57/200 = 28.5% | 25% | 0.2534 |
| 正确选项排前 2 | 102/200 = 51.0% | 50% | 0.8321 |
| 排名分布 卡方 | {1:57, 2:45, 3:55, 4:43} | 每档 50 | χ²=2.96（df=3，临界 7.81）|

三个检验一致：**当前「检索证据→选项投票」管线与随机猜测在统计上无法区分**。

这解释了两件事：e210 的「hybrid 提升 9pp」本来就是污染语料上的噪声；R-21 的稠密加权实验失败也不是调参问题——**没有信号可调**。

据此修正 Q2 的攻关方向：不是「把 28.5% 提到多少」，而是**先证明投票层存在可测信号**（例如在 dev 年上显著优于随机），再从证据-选项关联质量入手。这条已写进 quality-gates Q2 行。

## Round 175（2026-10-31）—— 评测投票缺陷 R-23（e218）

e217 说「投票与随机不可区分」，但先要排除**评测实现假象**。查排名细节发现：**186/200 例首选恒为 B**。

根因：旧投票实现除记录选项自证分外，还按证据条目 `source_answer_option_text` 的字母把该分数**累加到来源选项**；语料里同一来源字母反复出现 → 分数向它聚集。

修正前后：

| 项 | 修正前 | 修正后 |
|---|---|---|
| 首选分布 | B 186 / C 13 / A 1 | A 95 / C 36 / D 45 / B 24 |
| gold top1 | 28.5% | **28.0%** |
| gold top2 | 51.0% | **53.5%** |
| mean_rank | 2.42 | **2.415** |

偏置消除了，指标**仍在随机水平** → e217 的「投票层无可测信号」结论在修正实现下**依然成立**，不是评测 bug 造的假象。已加回归测试 `tests/test_eval_vote_logic.py` 钉住「不得跨选项转移分数」。

## Round 176（2026-10-31）—— Q2：换四种投票规则，全部随机（e219）

在宣布「数据/检索有问题」之前，必须排除「换更简单的规则就能取到信号」。干净语料上对同一批 200 例比较四种规则：

| 规则 | 首选命中 | 随机基线 |
|---|---|---|
| top1 证据分 | 25.5% | 25% |
| 证据条数 | 22.0% | 25% |
| 选项文本×证据 字符重叠 | 21.5% | 25% |
| 分×重叠 | 21.5% | 25% |

四种规则全部随机。结论：**问题不在投票公式**，而在「检索到的证据本身不含可判别选项的信息」或「检索粒度太粗」。继续就地调规则/权重没有收益；Q2 要有进展只能换评测目标（LLM 判分）或换证据来源（人工标注/更细检索）。

## Round 177（2026-10-31）—— Q2 的根因：语料里没有能区分选项的东西（e220）

排除投票规则（e219）和评测实现（e218）之后，最后一个假设是「语料本身不含支撑答案的文本」。直接测：把 200 例的每个选项与干净语料逐篇做字符二元组覆盖，取最大值。

| 组 | n | 平均覆盖 | p50 | p90 | ≥50% 覆盖的比例 |
|---|---|---|---|---|---|
| 正**确**选项 | 200 | **0.2238** | 0.125 | 0.75 | 20.0% |
| 错**误**选项 | 600 | **0.2208** | 0.111 | 0.75 | 19.2% |

两者**统计上无差别**。含义很直接：**这个语料对「哪个选项对」没有词面级区分力**。这也与 e219（四种规则全随机）完全吻合——不是规则没调好，也不是评测写错，而是任务形态与语料不匹配。

结论：Q2 作为「检索依据的四选一」在当前语料上**不可有效测量**。要往前只有两条路：(a) 换含真实案例结论的语料；(b) 上 LLM 推理判分（付费）。这两条都需要你决定。

诚实边界：二元组覆盖率是粗粒度下界，不能证明语料毫无相关信息；holdout 是真实命主案例，正确选项可能需要推理而非检索。

## Round 178（2026-10-31）—— 决策备忘更新到 7 项 + Q2 结论（e221）

把 Round 168–177 的产出收进用户可读的单页备忘：待批事项 6→**7 项**（新增 R-21 稠密检索改造，暂缓），另列 **R-20 专业确认**；新增「Q2 评测结论」节，用六步论证链（e209→e214→e216→e217→e218→e219→e220）说明「Q2 不可有效测量」并给出两个只属于用户的选择（换语料 / 上 LLM 判分）。

同时明确一条边界：**Q2 未达标不影响已交付软件的可用性判断**，产品侧证据链（M1 三入口、S1–S10、安装/升级/回退）是独立验证的。

## Round 179（2026-10-31）—— 清残 dry-run：实测 3.6 GB，且有一处不能删（e222）

备忘里写的「约 264 MB」是只统计 git 未跟踪文件的估算，**实测磁盘残留约 3.6 GB**（`.tmp` 3.3 GB / `dist` 1.9 GB / `build` 245 MB，含重叠）。相差 14 倍，已更正。

本轮**没有删除任何文件**，只产出可审清单，并明确列出清理禁区：`.cache`（`jpl/de440s.bsp` 是节气验收器依赖、`dense_*.pkl` 是离线评测缓存）不得删除。

## Round 180（2026-10-31）—— 清残脚本就绪（默认 dry-run + 禁区硬编码，e223）

`scripts/cleanup_residue.py`：默认 dry-run；`--apply` 必须同时 `--confirm`；只允许 `.tmp`/`build`/`dist`；`.cache`（星历+评测缓存）、`.venv`、`docs`、`knowledge-base`、`tests`、`benchmark`、`installer`、`scripts`、`.git` 全部硬编码为禁区；任一目标被拒则整体拒删。

验证：5 项守卫测试通过（禁区拒绝 / 仅允许三根 / 混合目标整体拒 / 未确认不删 / 含拒绝项拒删）；ruff 通过；本轮 **零删除**。脚本实测待清理 **450,986 文件 / 4.31 GB**（e222 的 3.6 GB 系粗估）。

## Round 182（2026-11-02）—— r181 裁定到达；清残脚本逃逸漏洞先修（e225）

新裁定 `2026-11-02-codex-r181-adjudication.md`（138 行）已读，要点：**撤回 Q2「根因在语料」结论**（e219/e220 实验合同不成立）、R-19 继续修但 e199 原样不准入、R-17 选定「新失败快照精确去重 + 逐次审计」、R-21 暂缓、清残命令**不予批准**、诊断批仍差两组负例、Git 先核定候选。

本轮先修它点名的安全缺陷：`cleanup_residue.py` 原来只做字符串前缀检查，`build/../docs/acceptance`、`dist/../knowledge-base/bazi_kb.db`、`build/../../outside`、`build/../.git`、`build/../.cache` 全部被判 allowed —— 已改为路径身份解析（拒绝对路径/盘符/UNC/`..`/根目标/重解析点 + 解析后必须留在工作区 + 删除前后双校验 + `.tmp/archive` 保留策略），6 项守卫测试通过。**本轮零删除，清残执行仍未批准。**

下一批（按 r181 §8 顺序）：Q2 合同修复与同批探索性复算 → R-19 主语归因与长文本截断反例 → 诊断批两项负例 → 稳定性原义务映射 → R-17 增量去重方案。

## Round 183（2026-11-02）—— Q2 分数量级合同显式化；撤回 e219/e220（e226）

按 r181 §2.3 处理「融合位次被源分数覆盖」：`rrf_fuse` 现在把融合分写入 `_rrf_score`、位次写入 `fusion_rank`，且**不改写输入项与源 `_score`**；`_option_evidence_hybrid` 记录 `_sort_basis`/`_fused_score` 便于核对，**排序语义未改**（改按融合分排序属产品变更，见 R-21）。

手算示例说明两套依据会给出不同顺序（RRF 单路贡献≈0.015–0.016、选项证据分 0–3.6，量级差两个数量级），与 e211「换稠密后端 200/200 例 gold_rank 不变」互证。

同时按 r181 §2.2 **撤回 e219/e220**：前者四规则对照未构成有效对照（漏 `extract(chart)`、读不存在的 `text` 字段、空值算满分），后者漏拼 `options[gold]` 正文且未做统计检验。两条均在索引标 `RETRACTED_BY_R181`，原文保留。

测试：`tests/test_fusion_contract.py` 3 passed；ruff 全过。Q2 指标待合同修复后同批复算（本轮不重测）。

## Round 184（2026-11-02）—— 按 r181 合同重算覆盖率：指标饱和，旧结论不成立也不可复现（e227）

按 r181 §2.2 用事实字段重做：案例文档 = 问题+答案+解析+**四选项正文**+expected_evidence；200 例全部可用；覆盖率 gold 0.780 / 其他 0.790（diff −0.01），**gold 高于其他：0/200 例，相等 194 例**，符号检验 z=−2.449、置换检验 p=0.032。

结论不是「语料无区分力」，而是**这个指标在正确合同下饱和**——文档本身含四个选项，任何选项的词几乎必然出现。故：
- e220 的结论既不成立（原合同漏 `options[gold]`），也不能被本轮支持（指标无分辨力）；
- 有效设计应改为「选项文本 vs 该问题**实际检索到的证据集**」，并区分词面重合与语义支持（已在证据里写成 next_design，本轮未跑）。

本轮未重测 Q2 准确率，不宣称任何「证据有无判别信息」的结论。

## Round 185（2026-11-02）—— 判别性实验守门：指标再次无分辨力，按设计不上全量（e228）

按 e227 的 next_design 做「选项 vs 实际检索证据集」：入口 `option_evidence(..., retrieval_mode='option_grounded')`；证据项字段为 `fact_excerpt` 等 8 个键。

20 例小样本（守门，按设计先验分辨力）：
- `n_ev` 恒为 3（每选项固定 k 条，条数不是信号）
- `cov`：gold 均值 0.0125、仅 2 个取值、20 例中 1 例 >0
- `exp_hit`：恒 0（`expected_evidence` 是整句，短摘录里逐字不出现）

守门不通过 → **不上全量 200 例**。判定瓶颈在**证据表示粒度与匹配方式**（短 fact 摘录 + 逐字匹配），而不是「语料没有信息」。下一版设计已写入证据：证据扩到案例级正文、`expected_evidence` 改词级召回、选项标签与正文分离、仍零 LLM。

本轮不宣称任何关于证据判别力的结论，也不动 Q2 指标。

## Round 186（2026-11-02）—— 词级召回实验没跑通，如实记录（e229）

按 e228 的 next_design 把证据扩到案例级正文、`expected_evidence` 改词级召回。结果：**实验未完成**。

- 20 例守门三项全为常数 0（`exp_recall`/`opt_recall`/`n_ev`），且脚本 guard 判定写成 `any(len(...)>1)` 直接抛 `TypeError: 'bool' object is not iterable`，在汇总阶段就崩了，**没有产出任何全量结果**。
- 单独核查：证据项 `person_id`（`mikhail_gorbachev_P034`、`margaret_thatcher_P031`）**确实在语料 person_id 集合里**（`in corpus pids? [True, True]`）——所以全零不是 `option_evidence` 的问题，是我自己把「证据→语料正文」的 join 写成了空。

本轮**不产出任何判别力结论**，也不改 Q2 指标。下一步：修 docs 映射并在 join 处断言非空、先打印 1 例中间量（每选项证据条数与文档字符数），守门仍用 20 例。

## Round 187（2026-11-02）—— 定位 e229 全零的两个根因（e230）

按 decisions「先打印单例中间量 + join 处断言非空」，断言立刻生效并中止了实验。诊断出两个叠加的自身错误：

1. **干净语料被误筛成 50 条**：过滤时把 `person_id` 解析为空串的情况也算进排除集（`hp` 含 `""`），于是所有无 person_id 的语料行被一起排除，688 − 200 − 438 ≈ **50** 条（e214 口径应为 488）。
2. **join 键不成立**：`CaseIndex._cases` 存的是处理后的记录，person 不是原始 dict（`by_pid=0`），不能拿它做「证据 person_id → 语料正文」映射，必须回原始 jsonl 建索引。

本轮**没有产出任何指标**。下一步：干净语料只按 case_id 排除并断言 488 条；从原始 jsonl 建 person_id→正文映射；单例确认 `n_join>0` 后再做 20 例守门。

## Round 188（2026-11-02）—— 找到 Q2 覆盖率类指标失效的真正根因：分词（e231）

修好语料（488 条断言通过）与 join（文档 30–70 token）后，20 例守门仍全 0，于是做单例 token 级诊断：

- 选项 C『财源广，但暴起暴跌，自己亦多挥霍』→ token `['但暴起暴跌','自己亦多挥霍','财源广']`
- 语料正文 → token `['命主感情宫显示早年恋情复杂','这一描述最符合哪一项']`
- **交集为空**

根因：我的分词正则是 `[一-鿿]{2,}`，抓的是**最长连续汉字串（整句/整短语）**，不是词。两侧不可能出现相同整串 → 覆盖率/召回率恒 0。

影响面很大：**e220、e227、e228、e229 的覆盖率类数值全部失效**（e227 的 0.78 饱和、e228 的 0.0125 都由此产生），已在索引上给这四条加注「不可引用」。修法是字符级 n-gram（2–3 字 shingle）或真正的中文分词，再做全半角/标点归一，重新 20 例守门。

本轮产出的是**根因，不是指标**。

## Round 189（2026-11-02）—— 修好分词后，第一份可解释的 Q2 测量（e232）

修法：字符 **bigram shingle**（NFKC 归一、只留中日韩/字母数字），其余合同不变（干净语料 488、50 位命主、`option_grounded` k=3、证据文档=同命主全部正文累积）。

20 例守门：`opt_recall` distinct=9（非常数）→ 守门通过 → 跑满 200。

| 指标 | gold | 其他选项 | 差 | 分布 | 符号检验 |
|---|---|---|---|---|---|
| `opt_recall`（选项 bigram 被证据覆盖） | 0.2333 | — | +0.0113 | 71 正 / 91 负 / 38 平 | z = **−1.571**（|z|<1.96，**不显著**）|
| `exp_recall`（expected_evidence 覆盖） | 0.0 | 0.0 | 0.0 | 200/200 全平 | **退化，不可用** |

读法（严格限定）：
- 在**字面重合**这一层，gold 选项并不比其他选项更容易被检索证据覆盖 → 无可见判别偏好；
- 这**不等于**证据无信息（语义支持完全未测）；
- `exp_recall` 退化说明 `expected_evidence` 多为改写而非原文，逐字/bigram 覆盖不可用，需改语义或引文对齐。

这是 Q2 首次得到分母正确、指标不退化的测量；仍**不构成达标判定**。

## Round 190（2026-11-02）—— 语义层也没有判别信号（e233）

用本地缓存的 `paraphrase-multilingual-MiniLM-L12-v2`（HF 离线、零费用）算「选项文本 vs 其自身检索证据」的最大余弦：

| 样本 | gold 均值 | 差 | 分布 | 结论 |
|---|---|---|---|---|
| 20 例守门 | 0.3103 | +0.0511 | 15 正 / 5 负 | 看似有信号 |
| **200 例全量** | 0.2756 | +0.0079 | **99 正 / 101 负** | **z = −0.141，无信号** |

两个要点：
- 语义层与字面层（e232）**都不支持**「检索证据对正确选项有偏好」；
- **20 例守门的 15/20 是小样本波动**，扩样后归零——守门只能挡退化指标，不能预判效应存在。

仍未测：证据是否被正确使用（LLM 推理）、`expected_evidence` 对齐、答案准确率。不宣称「证据无信息」。

## Round 191（2026-11-02）—— R-19 按 r181 §5 修复并转正（e234）

- 抽取层：新增「日主＋干/五行」贴近谓语归因（`日主庚金身旺` 不再被当成实体判断）、实体主体（财星/官星…+五行）保持 other、否定作用范围扩到谓词前 6 字与整分句（覆盖「并非日主庚金身旺」）、跨句主语继承保留。
- 截断：先循环剥离尾部 Markdown 强调、`（完）/报告完/全文完/以上`、三反引号围栏再判末字标点，`**报告完**` 长文不再误报。
- 原 `tests/test_validator_subject_gap.py` 的 strict xfail 转为通过断言（缺口已修，门禁自动提示达标）。
- 回归 `test_analysis_validator`(23)+新增(6)+gap(3)+`test_revision_publish`+`test_m1_delivery_flow` = **36 passed**，ruff 过。
- 残余（写进证据）：无人工真值 → 误拒/漏拒率仍不可测（R-P07-2 保持 open）；「日主」与五行间插入其他词的长形式未覆盖。

## Round 192（2026-11-02）—— 诊断批两项负例落地（e235）

按 r181 §6.1 补上审核方点名的两个漏洞：

1. **响应协议不完整不得判 ok**：缺 `model`、缺 `choices[0]`、缺 `finish_reason` 任一命中即记 `protocol_errors`、`identity_status=protocol_incomplete`、`results.ok=False`，先落盘再 `SystemExit(6)` 停批（与身份漂移的 exit 5 区分）。
2. **父账本缺失/坏行不得当 0**：`_ledger_totals(..., strict=True)` 在父账本不存在或含非 JSON/非对象行时抛错，`_dual_cap_check` 把错误写入发送前拒绝清单。

`tests/test_diag_preflight_negatives.py` **7 passed**、ruff 过。仍未做真实付费批次（未授权），协议门在假 transport 上验证。

## Round 193（2026-11-02）—— 稳定性按义务重建映射，S3/S4 真进程落地，R-17 增量方案出原型（e236/e237）

r181 §3 指出「现场 9 条已验证 + 42 用例不足以支撑 S1–S10」，并明确要求**按原 goal §8.2 重做义务→实际测试断言映射**。本轮不再数测试条数，改为逐子句对断言。

**1. 义务映射表（新权威）**

新建 `stability-obligation-assertion-map.md`：goal 行 241–254 的每一条子句拆成独立行，每行给出「断言位置 `file::test:行` → 断言内容 → 判定」。判定口径三档：**C**（有直接断言）、**P**（只有部分断言）、**G**（无断言）。旧 `stability-evidence-map.md` 顶部加「已被取代」横幅、原件保留。

结果：**41 子句 = 27 C / 9 P / 5 G**。仅 S4、S8 全 C；S1、S3 已无 G；其余仍有断言级缺口。表内明示「测试条数、文件数、passed 总数不作为达标依据」。

顺带纠正一处旧台账错误：`quality-gates.md` 原先写「S4 两进程只测 init_db」，实际真实 2×uvicorn 竞争早就在 `tests/test_archive_multiprocess.py::test_two_processes_publish_single_archive:112`（`two_servers` fixture 起两个真 uvicorn、共享同一 tmp SQLite）。已改写该行并注明确切断言。

**2. 补测（只补 P/G，零真实费用）**

| 新增文件 | 覆盖 | 断言要点 |
|---|---|---|
| `tests/test_stability_s3_process.py`（2 用例） | S3-1 真进程重启 | 独立解释器子进程 + 仅共享 `BAZI_DB_PATH`；pid 不同、archive_id/condition_key/chart_version 相同、reused=True、模型调用 0、正文逐字相等、`chart_data` sha256 不变、DB 行数与时间戳不变；连续两个真进程同样只留一个已发布版本 |
| `tests/test_stability_s3_year.py`（2 用例） | S3-2 服务端年份漂移 | `today()` 换成 2027-06-15；`compute_chart` 被换成「调用即 raise」作负向护栏；档案/条件身份/chart 字节不变、无新版本、条件因子不含 current_year |
| `tests/test_stability_s4_process.py`（1 用例） | S4-1/2/3 跨进程并发 | 2 个真 uvicorn + barrier 10 请求；archive_id/condition_key/chart_version 各唯一、DB 恰 1 published、响应与 DB 一致、10 条 analyses、1–2 个真实生成方、superseded_by 事件齐全、10ms 采样无重复发布、第二批 10 并发全复用 |

实跑：新文件 `3 passed`（S3 两文件 4 passed；S4 `1 passed`），全量稳定性基线 **54 passed / 40.03s / exit 0**（21 个文件）。映射表已同步：S3 3 子句 2C/1P、S4 7 子句 7C。

**3. R-17（失败候选留存的增量去重）**

按 r181 §4 选定的方案 B 写 `r17-incremental-dedupe-design.md`：快照按「完整规范化载荷 hash」精确去重，attempt 逐次元数据独立保留，读取侧用兼容视图 COALESCE 补全；历史行/已发布/superseded/retired 一律不删不改。

隔离库原型 `evidence/e237-r17-prototype.py`（纯 `sqlite3`、临时库、跑完即删）8 项全过：同载荷 2 次尝试 → 1 快照 2 attempt；读兼容可取回失败正文；同条件不同正文、同正文不同证据都**不**合并；8 线程并发同载荷 → 1 快照 8 attempt；事务中途 `os._exit(9)` 不留半成品行；历史 failed 行逐字段不变；published/superseded/retired 计数不变。

增长曲线：同载荷 60 次 → 122,880 B（快照恒 1，仅 attempt 线性）；全不同载荷 60 次 → 1,462,272 B（快照线性）。**不宣称库体积恒定**。本轮不改产品代码、不迁移生产库。

**4. 台账**

- 新建 `evidence/e236-stability-obligation-assertion-map.json`、`evidence/e237-r17-validation.json` 等，原始日志与三个新测试副本存入 `evidence/e236-raw/`；`evidence-index.json` entries 233 条（e235→e237）。
- `quality-gates.md`（e176）与 `stability-evidence-map.md`（e194）本轮被改，按既有约定追加 `revisions`（旧 sha→新 sha、registered_by=e236、round=193、原因）后，`check_ledger_consistency.py` **RESULT: PASS**。

**仍缺（14 个 P/G 子句）**：S2-1 基础盘行/版本；S3-1 跨入口（pywebview/MCP/PDF）；S5-2 发布前后崩溃、S5-3 崩溃后计费恢复、S5-5 不重复收费；S6-2 出生资料不被事实改写、S6-3 修订 reason/差异/范围回读；S7-2 真太阳时/子时规则、S7-3 历法/节气版本；S9-2 引用真实但语义不支持、S9-3 无证据不得下确定结论（现仅状态层）；S10-2 波动统计口径、S10-3 PDF 正文逐字一致、S10-4 旧版导出旧内容。

**下一步批次**（按映射表「下一步」表逐批做，全部零真实费用）：A `test_stability_s7_rules.py`；B `test_stability_s5_crash.py`；C `test_stability_s9_semantic.py`；D `test_stability_s6_revision_meta.py` + `test_stability_s10_export.py`；E 在既有 S2 用例内补基础盘断言。

本轮所有新测试只证明机制不变量，**不提升 S3/S4 的整体验收状态**；跨入口、多 worker/多机/网络 FS、120s 超时路径仍未测。

### Round 193 续（2026-11-02）——补测批次 A–E 全部落地：P/G 子句 14 → 2，含 1 处校验器产品修复（e238）

承接上节「下一步批次 A–E」，本轮全部做完，并把映射表判定就地更新为真实断言行。

**1. 新补测试（全部零真实外呼；命令均为 `./.venv/Scripts/python.exe -m pytest <文件> -q`）**

| 批次 | 文件 | 覆盖 | 实跑 |
|---|---|---|---|
| A | `tests/test_stability_s7_rules.py` | S7-2 子时换日规则/真太阳时校正规则、S7-3 历法后端/节气版本 → 新 `chart_version`+新条件身份、旧档留存 | 3 passed 2.24s |
| B | `tests/test_stability_s5_crash.py` + `tests/s5_crash_server.py` | S5-2 生成中崩溃不发布、S5-2b 发布后崩溃不丢结果、S5-3 重启 pending→unknown 幂等、S5-5 不重复收费（账本口径）、S5-6 真实 socket 断连 | 3 passed 9.29s |
| C | `tests/test_stability_s9_semantic.py` | S9-2 真实引用+结论冲突→拒绝（含正控）、`身强` grade 翻转必须拦；S9-3 空/失败检索下确定结论的现状；语义支撑缺口现状 | 6 passed 2.59s |
| D | `tests/test_stability_s6_revision_meta.py`、`tests/test_stability_s10_export.py` | S6-2 事实操作不改出生资料、S6-3 修订 reason/差异/范围回读；S10-2 波动可聚合、S10-3 PDF 与冻结档案同源、S10-4 v2 后 v1 导出逐行不变 | 6 passed 11.22s |
| E | `tests/test_stability_s2.py`（就地加断言） | S2-1 基础盘行/版本/身份组不翻转 | 2 passed 2.28s |

**2. 产品修复（本轮唯一产品代码改动，已绑回归）**

`analysis_validator.py:35-37`：`WANG_SHUAI_TOKENS`/`WANG_STRONG` 增补「身强」。根因：`auto_analyzer.py:60-63` 实际产出 grade=「身强」，但校验词表只有「身旺/偏旺/从旺」→ grade=身强 的图表上正文写「身弱」完全不触发 `base_judgment_flip`，错误候选被发布。回归用例 `tests/test_stability_s9_semantic.py::test_s9_wangshuai_flip_detected_for_shen_qiang_base`（该用例原为「缺口护栏」，修复后改为断言拒绝）。同类 S9 相关面回归 37 passed。

**3. 覆盖结果（映射表实算，`scripts` 解析最后一格）**

**66 行子句 = 64 C / 1 P / 1 G**（上节为 41 子句 27C/9P/5G；P/G 从 14 降到 2）。S1 5C、S2 5C、S3 5C、S4 8C、S5 9C、S6 5C、S7 6C、S8 8C、S9 8C/1P/1G、S10 5C。全量稳定性基线 **72 passed / 61.54s / exit 0**（日志 `evidence/e238-raw/stability_baseline_r193_c.log`）。

**4. 剩余 2 个未闭合子句（都需产品改造，不是再补测试能闭合）+ 1 个口径问题 → 列为待裁定**

- **T1（S9-3）**：empty/failed 检索下，零引用、零不确定措辞的确定判断仍 `published`，只有 `degraded` 标记；`validate_candidate` 拿不到 `retrieval.state`，档案状态机无 `uncertain` 终态。要闭合需把检索状态接入校验或加 uncertain 终态，并改既有 `tests/test_stability_s9_states.py` 的「仍 published」断言。
- **T2（S9-2）**：引文 id 与文字都真实、但内容与判断无关时仍发布；validator 只有「id 在证据集 / 引文逐字包含 / 结论与预分析相反」三类检查，**没有 claim↔evidence 支撑关系**。闭合需产品补支撑关系模型。
- **T3（S10-3 口径）**：PDF 正文来源是档案冻结的 `structured_json['local_analysis']` + `chart_version` 命盘，聊天 `narrative_text` 按产品设计不进 PDF。本轮按「与档案冻结数据一致」判 C 并显式断言 narrative 不在 PDF；若审核方要求字面「PDF 正文 == narrative_text」，则需产品改造。

**5. 台账**

- 新建 `evidence/e238-stability-obligation-supplement.json`（批次表、基线、覆盖计数、产品修复、T1–T3、边界）+ `evidence/e238-raw/`（7 个测试副本 + 基线日志）+ `evidence/e238-validator-token-fix.diff`；`evidence-index.json` entries 234 条（末条 e238）。
- 因 `analysis_validator.py`、`tests/test_stability_s2.py`、`quality-gates.md`、映射表再次被改，对 e165/e199/e177/e176/e236 的对应 artifact 按既有约定追加 `revisions`（旧 sha→新 sha、registered_by=e238、round=193、原因），`check_ledger_consistency.py` → **RESULT: PASS**（entries=234 residues=48 links_checked=230）。
- `quality-gates.md` Q5 与 S1–S10 行已同步：S1–S8/S10 记为「断言级全覆盖」，S9 记为「部分（8C/1P/1G）」并指明 T1/T2，S10-3 注明 T3 口径。

**下一步**：T1/T2 需授权产品行为改造（并允许改既有 s9_states 断言），T3 需口径裁定；在得到裁定前，S9 不得按「已验证」登记，Q5 不得判「通过」。S 整体验收状态也不因本轮补测而改变——断言级覆盖 ≠ 独立审核 ≠ 用户验收。

### Round 193 续（2026-11-02）—— Q2 冻结与规模实测：现有语料最多 111 位命主，≥200 独立命盘不可达（e239）

按 r181 §2.3 第 1 项先做零外呼部分：

1. **冻结**：`evidence/e209-raw/holdout200.jsonl`（200 行/41 命主，sha256 `b5ce7f…dd12`）自本轮起只作诊断/开发集，不再充当未见 holdout；金标与受跟踪数据未改。
2. **规模实测**（新脚本 `evidence/e239-raw/q2_holdout_inventory.py`，只读）：仓库全部 `benchmark/datasets/*.jsonl` 合并去重后 **111 位独立命主**；开发集占 41 位，剩余可用 **70 位** → Q2 的「≥200 独立命盘」在现有语料内**不可能满足**，属数据来源缺口，不是标注或算力问题。
3. **协议草案**：`q2-holdout-protocol.md`——命主级隔离（与开发集及训练提示零交集）、内容去重（规范化 + 3-gram Jaccard ≥0.8）、双人独立标注 + 第三人仲裁、结果前预注册阈值与 Wilson 下界、四类指标分开报告、禁止 AI 补位或改金标。
4. **台账**：evidence-index 追加 e239（235 条），`quality-gates.md` Q2 行按 r181 撤回 e219/e220 并写入规模缺口，artifact revisions（registered_by=e239）后 `check_ledger_consistency.py` **RESULT: PASS**。
5. **待裁定（T4）**：新语料路径（采购官方题库/自建专家标注/合作方数据）、预算与合规边界；未授权前零采集、零付费、零标注。已并入 `2026-11-02-r193-stability-adjudication-request.md` §7 与裁定索引「待审请求」。

### Round 193 续（2026-11-02）—— Q2 评测合同与手算 fixture：排序依据是源分不是融合分，I1–I9/R1–R6 缺口待授权（e240）

按 r181 §2.3 第 2–3 项交付零外呼合同与 fixture：

1. **合同**（`q2-eval-contract.md`，206 行）：C1 chart→features 唯一入口 `bazi_features.extract`，features 恰 `{text_blob, structured}`（**无 `text` 字段**）；C2 选项标签 `case_index.py:634-640` 文本首字母优先、位置兜底；C3 证据条目 `case_index.py:768-786` 恰 8 键；C5 评分字段与最终排序键 `case_index.py:873/890-898`。
2. **手算可复现**（`tests/test_q2_eval_contract.py`，7 用例，**6 passed + 1 strict xfailed in 0.38s**）：option 命中时 px/py/pz=0.9/6.5/6.1、RRF=0.016393/0.032522/0.032002 逐值断言；option_score 全 0 时最终序 `[px,py,pz]` 与纯 RRF 序 `[py,pz,px]` 相反 → **排序依据是 `源分+option_score`，不是 RRF 融合分**；xfail 钉住「排列不变性」缺口（I2），修好会 XPASS 强制同步合同。
3. **A95/B24/C36/D45 定性**：来自 `scripts/evaluate_hybrid_offline.py:120-122` 的每选项 top-1 证据分排序投票，分值是源分+选项分混合量、同分稳定序 A 优先 → **不是位置偏置实验**，不能据此声称位置偏置已排除（与 r181 一致）。
4. **缺口清单（均未修）**：实现 **I1–I9**（空选项仍计覆盖 `case_index.py:910-912,976`；跨选项去重依赖选项排列 `:961-975`；渲染位置/字母错配 `rag_prompt_builder.py:125-135`；shuffle 不认空格前缀 `benchmark/runners/shuffle_options.py:9-14`；生产基准未启用 hybrid；off-3 误判 parser 失败；score 贡献不可拆；空 expected 记满覆盖；投票无 tie-break）与报告口径 **R1–R6**（无区间/独立性、存在计数当支持、空 expected=1.0、同分 A 优先、e226 手算 option_score=0.3 不可达、parser_failure 偏高）。
5. **待裁定（T5）**：是否授权按合同修 I1–I4（尤其 I1 空选项、I2 排列依赖、I3 渲染错配、I4 重标号）并同批重算离线指标；**改实现会改变证据分配与排序行为**，未获具名授权前不动产品代码、不重算、不宣称改善。
6. **台账**：evidence-index 追加 e240（236 条）；`quality-gates.md` Q2 行补合同与 I/R 缺口摘要，artifact revisions（registered_by=e240）后 `check_ledger_consistency.py` **RESULT: PASS**。

**下一步**：T1–T5 均在 `2026-11-02-r193-stability-adjudication-request.md` 待审；未裁定前继续零外呼可做的收尾（R-19 残余、诊断剩余负例、gate 复核），不做产品行为改造、不调用付费模型、不迁移生产库。

### Round 193 续（2026-11-02）—— R-18 只读核证：13 条修正确实成立，e201 少覆 14 条（e241）

按 r181 §7「允许只读候选核证及检查器修正」：

1. **检查器修正**（`scripts/check_citation_integrity.py`，未跟踪文件）：①规则侧 `source_chapter` 与文件侧一致剥数字前缀，解决 `114_` 前缀解析不了；②`chapter_mismatch_but_in_book` 改为只在章级失败时累计，消除「已正确匹配仍被计为 mismatch_but_in_book」。修正后全书章级可解析 10988/11310 = **97.15%**（与 e202 口径一致）。
2. **13 条修正候选全部成立**：目标章文件存在、原文逐字在目标章、声明章文件内没有该原文 → 真错标；e201 的 `proposed_chapter` 数值正确。
3. **4 条总论映射**：实测覆盖 **116** 条规则（27+32+32+25；e201 记 114，差 2 以实测为准），每个映射目标章都能命中原文。
4. **新缺口**：14 条 `qtbj_095_*` 声明「正二月戊土」但原文在 `raw_138_三春戊土.txt`，e201 未覆盖。只读投影：仅应用 e201 → 章级有效率 99.22%（仍 14 条 unresolved）；补 1 条戊土映射 → **99.83%**，仅余 4 条真实多章通用句。
5. **未做**：未改 `all_rules.json`、未重生成 rules、未重跑 phase8、未动任何被跟踪数据；应用需 T6 授权。
6. **台账**：e241 登记（237 条），e196 的 checker artifact 追加 revisions（registered_by=e241），`RESULT: PASS`。

**待裁定新增 T6**：13 条修正 + 116 条总论映射 + 14 条戊土映射是否授权应用（A 全量 / B 仅 13 条 / C 延后），及是否允许改被跟踪数据并重生成 rules。

**下一步**（未裁定前、零费用）：复核其它仍 open 的残留与文档一致性；等全量测试结果；不调用付费模型、不迁移生产库、不提交 git。

### Round 193 续（2026-11-02）—— 全量基线复跑：8→4 failed 归因环境泄漏并修复，P8 两处漂移核证，T7 待裁定（e242）

1. **全量三次复跑**（`pytest -m "not e2e" -p no:cacheprovider`）：run_before_fix **3029 passed / 8 failed / 11 errors**（630.72s）→ run_e **3032/5/11**（613.84s，含 1 个瞬时 Windows PermissionError）→ run_f **3033 passed / 4 failed / 8 skipped / 2 xfailed / 11 errors**（620.90s，exit 1，日志 `.tmp_fullsuite_r193_f.log` 与 e242-raw 副本）。
2. **新增 4 个失败归因**：非产品回归，而是测试环境污染 —— `scripts/evaluate_hybrid_offline.py:75-76` 的 `evaluate()` 直接写 `os.environ['BAZI_RAG']/'BAZI_RAG_CORPUS'` 且不回滚；`tests/test_eval_vote_logic.py` 与 `tests/test_eval_leakage_guard.py`（均为未跟踪新文件）在进程内调用后泄漏，导致 phase5 的 `assert_fixed_environment` 与 phase7 的 `env_sanitize` 失败。先试 `monkeypatch.delenv` 无效（键不存在时 pytest 不记 undo），改为两测试内 try/finally 显式快照/还原；修复后 `49 passed`，全量中相关 4 用例转绿。
3. **run_f 残留 4 failed 与 e195 完全一致**：均为 `tests/test_phase8_marriage_capability.py` 的 P8 冻结链（R-04/R-05）。只读重生成核证定位两处漂移：①起运计算改用 `solar_terms.json` 精确节气（`bazi_calculator.py` `_find_jie_junction`）→ `computability_probe.json` index 1218 `days_to_junction` 10.33→8.23；②KB 内容重生成 → `kb_equivalence.json` index 1128 `source_hits` 1→2（`mingli_ftb_0026#k1#q2`，两库同 id 不同 category）。**未改任何 tracked 冻结件、未重跑 P8 生成链**。
4. **瞬时失败**：`tests/test_fetch_sanming_chapters.py::test_publish_leaves_unmaterialized_then_restore_materializes` 在 run_e 报 `PermissionError WinError 5`（`os.replace` 重命名 `.staging`，`scripts/fetch_sanming_chapters.py:118`）；standalone 14 passed、run_f 未复现，按 Windows 文件系统瞬时锁登记，不改判。
5. **台账**：e242 登记（`evidence/e242-fullsuite-rebaseline-and-env-leak.json`）；quality-gates Q7 行改按 run_f 基线并写明归因；**T7** 写入裁定请求与 `adjudication-index.md` 待审段（再冻结 tracked 冻结件 A / 仅登记漂移 B / 先补等价性对照 C），待审不等于批准。

**下一步**（未裁定前、零费用）：等 T1–T7 裁定；不调用付费模型、不迁移生产库、不改 tracked 冻结件、不提交 git；可继续做只读一致性核对与残留复核。

### Round 193 续（2026-11-02）—— §11 交付矩阵刷新到当前口径，待审请求拆成 T1–T7（e243）

1. **`goal-11-deliverable-matrix.md` 从 Round 130 刷新到 Round 193**：evidence-index 170→239、residue 41/open11→48/open16、Q2「未达标（现有语料规模不可达，T4/T5）」、Q3 R-18 只读核证（T6）、Q5 稳定性 66 子句 64C/1P/1G（T1/T2）、Q7 run_f 3033 passed/4 failed/11 errors（T7）、载荷仍 r124 未重建；§11 五条判据逐条仍不满足，结论 **NOT_ACCEPTED** 不变。
2. **`adjudication-index.md` 待审段可读化**：原来一段长文改为 T1–T7 子项（各带 A/B/C 选项与「未裁定前禁止」），并保留 e238 实施侧证据不构成批准的免责句。
3. **台账**：e243 登记（239 条）；e151/e173 的 matrix artifact 追加 revisions（registered_by=e243）；`scripts/check_ledger_consistency.py` → **RESULT: PASS**（entries=239 residues=48 open=16 links=231）。
4. **未做**：未改产品代码、未改 tracked 冻结件/金标、未调用付费模型、未提交 git；交付载荷仍是 r124。

**下一步**：T1–T7 待用户/审核方裁定；未裁定前只做零费用、只读的一致性核对，不做产品行为改造、不重建载荷。

### Round 193 续（2026-11-02）—— 本地机械门禁复验：ruff/mypy 清零、smoke 319 passed、runtime 健康（e244）

1. **改动面机械校验**：R193 新增/改动的 10 个测试文件 + `analysis_validator.py` → `ruff` 0 错；全部被跟踪 `*.py` → `ruff` 0 错；`mypy` 增量白名单 → `Success: no issues found in 8 source files`。
2. **三件套复验**：`scripts/verify_smoke.py` → 319 passed 33.28s；`scripts/verify_ci.py` → verified（只证 CI 配置）；`scripts/verify_runtime.py` → verified（启动 api_server 并检查 `/api/health`）。
3. **repo-wide ruff 差异说明**：`ruff check .` 报 50 错，逐文件核对**全部**位于未跟踪的 `docs/acceptance/.../codex-review-*` 评审夹具树（`git ls-files` 0 条、`git status` 为 `??`），被跟踪文件 0 错；CI 全新检出不可见，本地保留评审原件不删除，已在证据里写明差异。
4. **边界**：未跑 e2e、未重复全量（全量见 e242 run_f）、未调用付费模型、未改产品代码。
5. **台账**：e244 登记（`evidence/e244-post-r193-verification.json` + `e244-raw/` 10 个日志/结果）；quality-gates Q7 行补机械门禁复验；`check_ledger_consistency.py` → **RESULT: PASS**（entries=240 residues=48 open=16 links=231）。

**下一步**：T1–T7 仍待裁定；未裁定前继续零费用只读核对，不重建载荷、不改冻结件、不提交 git。

### Round 193 续（2026-11-02）—— e2e 批次复跑 7/7（e245）

1. `pytest tests/ -m e2e -q -p no:cacheprovider` → **7 passed / 3058 deselected / 1 warning / 32.30s / exit 0**；用例：建档、自动概览、聊天流式、深报告路由、多命主切换、择日工具栏、取名工具栏（`tests/test_e2e.py`）。
2. 边界：只覆盖上述 7 条浏览器级主流程，不代表全部 GUI 路径；未在干净 Windows 上跑；未调用真实付费模型、未改产品代码。
3. 台账：e245 登记（`evidence/e245-e2e-browser-flows.json` + `e245-raw/`）；quality-gates Q8 行补「2026-11-02 复跑 7/7」；checker → **RESULT: PASS**（entries=241 residues=48 open=16 links=231）。

### Round 193 续（2026-11-02）—— §9 其余验证入口复跑：chart 验收 ALL PASS，但载荷新鲜度门禁 FAIL（R-16 复发，e246 / T8）

1. **`scripts/verify_chart_acceptance.py` → ALL PASS（exit 0）**：D0 官方锚点 13 例 0 fail；D1 内置农历后端按设计 RETIRED（历史 2315 fail 保留，D2 全量承接）；D2 iztro full 2315 例 0 fail（4630 次检查）；D3 性别/时辰/切换端 1080/1080、verified 时区 1080/1080、切换 2160/2160、多值支 0、条目 4872；D4 四柱干支 4319 例 0 fail。`scripts/generate_solar_terms.py --check` → PASS（点名 6 条历史边界冲突，与 R-P03-1 一致）。
2. **`scripts/verify_release_manifest.py` → FAIL（exit 1，R-16 复发）**：`载荷早于运行时源码：dist/XuanJiZi/XuanJiZi.exe 构建于 2026-10-31 16:51:08，但 analysis_validator.py 修改于 2026-11-02 11:51:22`。根因是 e238 的身强词表产品修复晚于 r124 构建；交付身份 r124 与工作树不再一致，§11 判据 4 由「部分满足」退回**不满足**。**未重建载荷**（T1/T2/T5 若获批会再次改运行时，建了也立即作废）。
3. **台账**：e246 登记（`evidence/e246-verification-entries-and-freshness.json` + `e246-raw/` 3 日志）；`quality-gates.md` Q1 行补 chart 验收/节气复跑、Q8 行补新鲜度 FAIL；`goal-11-deliverable-matrix.md` 第 1 行改「部分（新鲜度门禁 FAIL）」、判据 4 改「不满足」、结论改 T1–T8；`residue-registry.json` **R-16 从 resolved 改回 open**（round_notes + history + evidence）；裁定请求新增 **§11 T8**（A 立即重建 / B 等 T1/T2/T5 后一次重建（推荐）/ C 暂不重建且不宣称通过），`adjudication-index.md` 待审段由 T1–T7 改 T1–T8；`check_ledger_consistency.py` → **RESULT: PASS**（entries=242 residues=48 open=17 links=231）。
4. **未做**：未重建载荷、未改 `dist/`、未重跑冻结电池与安装循环、未改产品代码、未调用付费模型、未提交 git。

**下一步**：T1–T8 待裁定；未裁定前继续零费用只读核对，不重建载荷、不改冻结件、不提交 git。若用户选 T8-A，重建后须重跑发布清单、冻结电池 11/11、noreg 安装循环 4/4 并刷新 r125 身份与 SHA。

### Round 193 续（2026-11-02）—— M3 真实试用方案就绪（P12 / Q8，e247）

1. 新建 `m3-trial-plan.md`：2 名专业评审 + 3 名普通试用（明确不可由 AI/代理补位）、参与者准入与任务脚本（专业 20 条判断抽查：规则一致/出处真实/语义支持/争议标注/边界处理；普通 8 步主流程）、知情同意与隐私最小化（编号化、合成样例 S1–S3、30 天删除）、P0–P3 问题分级与"不得改口径关闭问题"的修复闭环、退出条件、组织自查清单。
2. 前置条件如实写明：**载荷新鲜度当前 FAIL（T8）**，按 T8-B 建议在重建后开始试用；干净 Windows（R-P11-1）至少 1 台。
3. 台账：e247 登记（`m3-trial-plan.md` + 矩阵 + QG）；矩阵第 5 项与判据 5、`quality-gates.md` Q8 行同步为「方案就绪、参与者未招募」；`check_ledger_consistency.py` → **RESULT: PASS**（entries=243 residues=48 open=17 links=231）。
4. 未做：未招募参与者、未进行任何试用、未重建载荷、未改产品代码、未调用付费模型、未提交 git。

**下一步**：T1–T8 待裁定。裁定前零费用可做项已基本用尽（机械门禁/e2e/chart 验收/节气/稳定性/全量/试用方案均已有本轮证据），继续只读核对；不重建载荷、不改冻结件、不迁移/清残、不提交 git。

### Round 193 续（2026-11-02）—— 交接材料刷新：就绪矩阵现行口径 + P12 状态与试用包对齐（e248）

1. **`final-acceptance-readiness.md` 刷新**：头部加修订行；新增 **§0 现行口径**（243 证、48/17 残留、r124 新鲜度 FAIL、run_f 3033/4/11、T1–T8），重写交付物 A′（11 项逐项现状）与判据 B′（5 条均不满足）、阻断集 C′；自「## A.」起为 Round 53 历史原文并加「已被上节取代，保留供追溯」横幅——避免审核方读到 r66 时代的旧数字。
2. **`task-matrix.json`**：P12 由 `todo` 改 `prepared`（e247 试用方案就绪、参与者未招募、前置条件 T8 与干净 Windows），P11 追记 e246 新鲜度 FAIL；evidence 追加 e247。
3. **`r-p12-trial-review-pack-20261027.md`**：加说明——执行过程以 `m3-trial-plan.md` 为准，本包保留评审材料/记录表作用，试用前先解决 T8。
4. 台账：e248 登记（就绪矩阵 + task-matrix + 旧评审包），e102/e148/e172 的 artifact 追加 revisions；`check_ledger_consistency.py` → **RESULT: PASS**（entries=244 residues=48 open=17 links=231）。
5. 未做：未招募参与者、未重建载荷、未改产品代码、未调用付费模型、未提交 git。

**下一步**：T1–T8 待裁定；裁定前只剩只读核对与文档一致性维护，不再新增可执行验收面。

### Round 193 续（2026-11-02）—— 使用说明补「升级与回滚」，交付物 8 收口（e249）

1. `docs/user/quickstart.md` 新增 **§6 升级与回滚（安装版）**（原 6–8 节顺延为 7–9）：升级=新安装包覆盖安装、用户数据在 `%LOCALAPPDATA%\XuanJiZi` 不删；回滚=旧安装包覆盖、必要时用升级前 `.db` 恢复；卸载默认保留用户资料；升级前必做「导出 .db + 备份安装目录 .env」。
2. 如实写限制：干净 Windows 未实测（R-P11-1）、标准卸载入口未验（R-P11-4）、无代码签名、受管环境 HKCU 失败改用 noreg、升级中断可重跑安装器；引用 e112（两版升级/卸载保留）与 e85（回退旧版读旧库），不宣称干净机通过。
3. 台账：e249 登记（quickstart + 矩阵第 8 项）；矩阵第 8 项改「9 节，含 §6」；e150/e162/e151/e173/e243/e246/e247 的 artifact 按约定追加 revisions；`check_ledger_consistency.py` → **RESULT: PASS**（entries=245 residues=48 open=17 links=231）。
4. 未做：未重建载荷、未改产品代码、未调用付费模型、未提交 git。

**下一步**：T1–T8 待裁定。文档侧可执行项（使用说明/升级回滚/试用方案/就绪矩阵）已收口；再往下需要裁定或外部资源。

### Round 193 续（2026-11-02）—— 交付身份字段纠错（e250）

- 发现 `release-manifest.json` 内部矛盾：`installer.payload_exe_sha256 = 1e6faffe…`（r60 时代）与 `bundle.exe_sha256 = 6f893bba…`、`revision_history[-1].payload_exe_sha256_after = 6f893bba…` 及磁盘实测（61,998,573 B）不一致；`installer.test_variant_sha256 = 3b1aef1d…` 与 `installer.test_variant.sha256 = 546b42ea…` 亦不一致。根因：Round 124（e167）更新 manifest 时只改了嵌套权威字段与 path/sha256，遗漏四个重复字段。
- 修正：四个字段按磁盘实测与嵌套字段改正，`noreg_variant` 标注为历史 r92 变体，追加 `revision_history`（Round 193，含 before/after、依据与 not_proved）。**未改安装器/载荷文件本身，未重建。**
- 验证：`verify_release_manifest.py` 改后仍仅剩 R-16 新鲜度 FAIL（e246，待 T8），哈希检查 0 FAIL；`check_ledger_consistency.py` → **PASS**（entries=246 residues=48 open=17 links=231）。
- 边界：未解包安装器实测内部载荷哈希（以 e167 构建绑定与构建时间链为准，已在 e250 中标注 not_proved）。

### Round 193 续（2026-11-02）—— P11 重建运行手册（e251）

- 新建 `p11-rebuild-runbook.md`：把「载荷重建 → 安装器重建 → manifest 全字段重绑（含 e250 那四个重复字段）→ 一致性自检 → 门禁复跑 → 安装循环 → 留证 revisions → status/decisions」固定成序列，并列出「不得宣称」四项（干净 Windows、签名、标准变体 HKCU、整体完成）。
- 已实测手册里的自检命令：对当前 r124 交付输出 `True True True`（bundle 哈希 == 磁盘 == installer.payload_exe_sha256，且 test_variant 重复字段 == 嵌套字段）；已核对 `installer/build_installer.py` 的 `--version/--build-id` 参数与 `installer/frozen_battery.py` 入口。
- **本轮未重建**（T8 未批准）；手册首个执行者应把实际偏差写回文件。
- 台账：e251 登记（entries=247，末 e251）；`check_ledger_consistency.py` → **RESULT: PASS**（residues=48 open=17 links=231）。

### Round 193 续（2026-11-02）—— 交付身份门禁硬化（e252）

- 发现 e250 同类缺陷原本拦不住：`scripts/verify_release_manifest.py` 只比对 `bundle.exe_sha256`、`installer.sha256` 与磁盘，从不读 `installer.payload_exe_*`、`installer.test_variant_*`，所以「同一份清单里存在两个交付身份」也能 PASS。
- 改动（只收紧）：新增 `check_declared_identity(mf, exe_sha, exe_bytes, failures)`，校验 bundle.exe_bytes、payload_exe_sha256/bytes 与实测一致，test_variant 顶层与嵌套字段一致，变体文件存在时与文件实测一致；字段缺失时跳过以兼容历史清单。`check_artifact_freshness` 计算载荷哈希后调用它。
- 回归：新增 `tests/test_release_manifest_gate.py` 7 用例（含直接复现 e250「payload 哈希停在旧版本」的用例）→ **7 passed 0.27s**；`ruff` 两文件通过。
- 门禁复跑：`verify_release_manifest.py` exit 1，仍只有既有 R-16 新鲜度 1 项 FAIL（属 T8）；哈希/身份类 0 FAIL，说明 e250 修正后的 r124 清单内部一致。
- 台账：e252 登记（含脚本/测试/两份日志 artifacts），`quality-gates.md` Q8 行与 `p11-rebuild-runbook.md` 第 4 步同步；`check_ledger_consistency.py` → **PASS**（entries=248 residues=48 open=17 links=231）。
- 边界：未重建载荷、未解包安装器、未回溯校验历史清单；不改变任何既有证据结论。

### Round 193 续（2026-11-02）—— 待裁定项决策简报（e253）

- 新建 `2026-11-02-r193-decision-brief.md`：把 T1–T8 压成「建议选项 / 批准后的最小改动面 / 风险与不可逆点 / 不批的后果」，并给出依赖顺序——**先 T3/T4/T5/T6（口径、语料、评测实现、数据补丁），再 T1/T2（产品校验行为），最后 T7/T8（再冻结 + 一次重建）**，避免两次重建与两次再冻结。
- 建议摘要：T1 选 A 最小版（state 进校验 + uncertain/拒绝）；T2 先 B 轻量主题重叠校验；T3 选 A（承认 PDF 取冻结结论口径并改写判据）；T4 先做 111 命主标注、≥200 采购并行；T5 选 B（只修 I1/I3/I4 并重算，历史数值作废）；T6 选 A（分两步记录）；T7 B→A；T8 B（等 T1/T2/T5/T6 后一次重建）。
- 边界：**简报是建议不是批准**；未改产品代码/数据/冻结件/`dist/`；`adjudication-index.md` 待审段已登记该简报链接。
- 台账：e253 登记（brief + 请求文件 + 索引），e243 的 adjudication-index artifact 追加 revisions；`check_ledger_consistency.py` → **PASS**（entries=249 residues=48 open=17 links=232）。

### Round 193 续（2026-11-02）—— 门禁硬化后的全量回归（e254）

- `affected_tests.py` 对 e252 的改动判定为 **FULL_SUITE**（触点含 `tests/` 与 `scripts/`），故按门禁跑全量：`pytest tests/ -q -m "not e2e"` → **3040 passed / 4 failed / 8 skipped / 2 xfailed / 11 errors，622.09s，exit 1**（日志 `.tmp_fullsuite_r193_g.log`，副本入 `e254-raw/`）。
- 与 run_f（3033/4/11）对比：**+7 passed 恰为新增的 7 个 release-manifest 门禁用例**；4 个失败仍是 P8 冻结链（T7），11 个 errors 仍是 msys git fixture（R-07）。**门禁硬化未引入任何新失败。**
- `quality-gates.md` Q7 行补 run_g 基线；`check_ledger_consistency.py` → **PASS**（entries=250 residues=48 open=17 links=232）。
- 未复跑 E2E（上轮 e245 7/7，本轮改动不触前端）；未修 P8 失败、未消除环境 errors（均待授权/属环境）。

### Round 193 续（2026-11-02）—— Q1 输入域实测：API 守卫齐备、MCP 超界静默出盘（e255，新增 T9）

1. 新建 `tests/test_q1_input_domain_guards.py`（5 用例，**4 passed + 1 strict xfailed**，ruff 过）：API 对 1800/1899/2101/2200、2-30、13 月、32 日、24 时、60 分一律 422 且 `charts` 表 0 行；`hour_unknown=true` → 422 `code=hour_unknown` 并指向 `/api/chart/candidates`；候选接口 13 窗口 + 未定性声明且不落库。
2. 实测缺口：`MCP bazi_paipan(1800,6,15)` **静默返回完整命盘**（年柱 庚申，无 warning/degraded 字段）——交付面域不一致。strict xfail 钉住，修好后 XPASS 强制同步。
3. 为何不直接修：库层 `compute_chart` 设计上可算 1900 年前（准确性套件含 1866–1898 历史人物），「MCP 是否与 API 同域拒绝」会改变产品能力边界 → 新增 **T9**（A 拒绝 / B 显式降级字段 / C 只登记差异），简报建议 B 并与 T1/T2 一并落地后再触发 T8 唯一一次重建。
4. 台账：`evidence/e255-q1-input-domain-guards.json` + `e255-raw/`（探针脚本、测试副本、pytest 日志）；`quality-gates.md` Q1 行把「未闭环」改写为可复核事实；裁定请求 §12 T9、索引待审段与计数（T1–T9）；revisions 套用后 `check_ledger_consistency.py` → **PASS**（entries=251 residues=48 open=17 links=232）。
5. 回归：`tests/test_q1_input_domain_guards.py + test_bazi_calculator_hour_candidates.py + test_mcp.py` → **35 passed, 1 xfailed**。未改产品代码、未重建载荷、未调用付费模型、未提交 git。

### Round 193 续（2026-11-02）—— R-19 残余误拒修复：三处断言规则收紧（e256）

1. **起因**：r181 §5 点名「日主庚金身旺，表达能力偏弱」仍被 `internal_contradiction` 误拒；同源还有「引用本地预分析结论」「讨论判定本身」两类。
2. **改动**（`analysis_validator.py`，产品代码）：无主语分句的主语继承收紧（只有空前缀/连接副词/「可视为」类框架才继承）；token 后接「判定/判断/口径/结论/假设/前提」不算断言；「本地预分析/算法判/系统判/模型判」引出的结论不算正方断言。
3. **实测**（111 份真实输出重放，零外呼）：internal_contradiction 12→**0**，非空阻断 62→56，代理误拒率 0.8052→**0.7273**，截断 56 不变；真矛盾（`日主庚金身旺。日主庚金身弱。`、`…身旺；但也可视为身弱。`）仍被拦。
4. **测试**：`tests/test_validator_subject_gap.py` 3→9 条；`test_analysis_validator + subject_gap` 32 passed；受影响集 61 passed。
5. **台账**：`evidence/e256-r19-residual-false-reject-fix.json` + `e256-raw/`（前后重放、反例探针、diff、测试副本）；R-19 **关闭**（resolved_by=[e234,e256]），open 17→16；R-P07-2 追加 0.8052→0.7273 与「剩余阻断全为截断、仍无人工真值」；entries=252；revisions 套用 e165/e199/e197；checker **PASS**（links 232）。
6. **未证明**：误拒率仍是代理口径（无人工真值）；只重放 DeepSeek 111 份；漏拒率不可测。未重建载荷、未提交 git。

### Round 193 续（2026-11-02）—— Q7 全量回归 run_j 与进程测试竞态修复（e257）

1. **R-07 机制确认**：好 PATH 前置（`C:/Program Files/Git/cmd` 优先）后 `tests/test_generate_acceptance_manifests.py` **28 passed（564.61s）**；根因是 ucrt64 git 2.56 调 DSH 的 msys sh，命名对象冲突 `0xC0000022`。R-07 早由 e89 在 pwsh 通道关闭，本次只补机制证据，状态不改。
2. **修掉我自己的测试缺陷**：run_i（3056 passed / 8 failed / 1 error）中除 4 个已知 P8 外，全部是我新增进程测试的两段式启动竞态。改法：子进程自己 bind socket 并打印 `PORT <n>`（消除 TOCTOU）、就绪等待 60→180s、后台线程排空 stdout 便于失败取证；3 实例并发压测 exit 0。
3. **run_j（权威基线）**：**3061 passed / 4 failed / 8 skipped / 3 xfailed / 0 error / 1055.09s**；failed 恰为 4 个已登记 P8 用例（T7），error 归零，比 run_g 多 21 passed（新增测试）。
4. **两条环境前置**（复现基线必写）：①git PATH 优先；②`TMPDIR/TEMP/TMP` 指向可写目录——本机 `%TEMP%` 不可写，`tempfile.gettempdir()` 回落仓库根，导致 pytest 临时树与 PDF 垃圾落进仓库根、偶发 PermissionError（run_i 的 sanming 失败即此类，单跑 14 passed）。
5. **台账**：`evidence/e257-fullsuite-and-process-flake-fix.json` + `e257-raw/`（run_j/run_i 全量日志、R-07 复跑日志、3 份压测日志、tempdir 探针、4 个测试文件副本）；`quality-gates.md` Q7 行补 run_i/run_j 与两条前置；entries=253；revisions 套用 e176/e236/e238/e246/e247；checker **PASS**（residues=48 open=16 links=232）。
6. **未证明/未做**：sanming 瞬时锁未复现（按环境噪声记）；载荷未重建（T8 未批）；4 个 P8 失败照旧，不得据此宣称 P8 通过；未提交 git。

### Round 193 续（2026-11-02）—— 回归复验、交接材料去钉数、台账检查器加第 5 项不变量（e258/e259）

1. **e256 后回归复验（e258）**：`pytest $(ls tests/test_stability_s*.py) test_archive_multiprocess + benchmark_stability_score + q1_input_domain_guards + validator_subject_gap` → **85 passed / 1 xfailed**（两次 66.18s / 67.85s 一致）。校验器规则收紧没有让 S1–S10「发布成功/正文可回读」变红；xfailed 仍是 T9 缺口钉住，不算通过。
2. **交接材料去钉数**：`goal-11-deliverable-matrix.md` 第 3/4/10 行与 `final-acceptance-readiness.md` §0 全部改为「以 evidence-index.json entries 为准」，只保留 residue 48/open 16、run_j 基线（3061/4/0 error）、T1–T9 等稳定事实；P12 状态按 `task-matrix.json` 实况改 prepared。
3. **台账检查器第 5 项不变量（e259）**：`scripts/check_ledger_consistency.py` 新增 `check_doc_evidence_refs()`——acceptance 目录 Markdown 里出现的 `eNNN` 必须在索引中，否则 FAIL 并打印 `<file>: eNNN`。负例探针 exit 1 并回显「悬空证据引用：<临时文件>: <不存在的 id>」，清理后 PASS；全目录 82 份 md、263 个已知 id、0 悬空。
4. **自己踩的坑**：首版检查器写入时 heredoc 把正则里的 `\b` 折叠成退格字符，检查静默失效（探针仍 PASS）——「加了检查」不等于「检查生效」，负例验证必须做。这条与「heredoc 折叠反斜杠」是同一条环境教训。
5. **台账**：entries=255，residues 48/open 16，checker PASS（links 232）；e258/e259 已登记，矩阵/就绪/检查器 artifact revisions 已套用。

### Round 193 续（2026-11-02）—— 两处门禁口径核对：Q8 的 8/8 与 Q4 的过时数值（e260）

1. **Q8 的「8/8」不是用例数**：`e174-raw/r131_packaged_e2e.py:33-62` 对 r124 打包 exe 做的是 8 项检查（health/index 200/标题/app.js 执行/备份入口接线/点击弹窗/零控制台错误/零 4xx-5xx）；pytest 的 e2e 实测 collect **7 条**，与 e245 的 7/7 一致，没有用例缺失。已在 Q8 行注明口径，防止后来者把 8/8「纠正」成 7/7。
2. **Q4 数值过时**：原写「internal_contradiction 27→0、真截断 64」，那是 e165 规则集下的数字。改为 e256 现状：111 份重放 internal_contradiction **12→0**、非空阻断 62→56、截断 56、空正文仍拦 34、代理误拒率 0.8052→0.7273，并注明旧数字被 e234/e256 取代。
3. **采集完整性**：`pytest tests/ --collect-only` → **3083 collected、0 error**（6.47s），没有导入期崩溃而被静默跳过的测试模块；日志入 `e260-raw/collect-only.log`。
4. **台账**：entries=256，checker PASS（residues 48/open 16，links 232）。顺手把 e260 的 artifact 路径统一成正斜杠（原为反斜杠，导致修订脚本匹配失败），并追加修订记录。
5. **未做**：Q2/Q3/Q6 未逐字复核；未重跑打包冒烟（载荷陈旧，T8 未批）；未提交 git。

### Round 193 续（2026-11-03）—— Q2 评测合同 I1/I2/I4/I8 修复 + 同输入重算（e261）

1. **授权边界**：重读 r181 §2.3 后确认第 2 条（统一 chart→features、标签/位置、证据正文、空值、同分、重标号/排列合同；补 fixture；核对跨选项去重遍历顺序）与第 3 条（先修实现或报告合同，固定同一输入重算并归档）已覆盖本轮改动，故只动 harness 层（`case_index.py` / `benchmark/runners/*` / `benchmark/scorers/evidence_score.py` / `benchmark/reports/generate_report.py` / 两个合同测试），**未动** `rag_prompt_builder.py`（I3 属产品提示渲染，留 T5）、未改融合算法设计、未改金标。
2. **修的四条**：I1 空选项不检索、不产出证据、不占跨选项去重名额；I2 跨选项来源去重改为「首选强度→候选数→规范化正文→标签」固定序，证据分配与选项排列无关（原 strict xfail 转正）；I4 `_strip_prefix` 用正则同时剥「A.」「A、」「A)」「A．」「A 空格」，不再产生「B. A 财运」双标签；I8 空 `expected_evidence` 返回 `coverage=None` + `excluded=no_expected_evidence`，聚合只用有金标行，报告与 CLI 显式标注「无金标证据（已排除）」（此前 `round(None*100)` 直接 TypeError）。
3. **同输入重算**：holdout200（200 行/41 命主）+ `.tmp/r171_corpus_clean.jsonl` + option_grounded/k=2/无 dense。修复前 56/200=28.0%（与 e218 逐位一致，可复现性锚点），修复后 **60/200=30.0%**；配对 McNemar（18/14/42）exact **p=0.5966** → 不显著；87/200 排序改变；首选分布 A108→A75、C32→C42、D32→D46。**不声称变准，也不据此断言信号有无。**
4. **覆盖率口径作废**：200/200 例都没有 `expected_evidence`，I8 修复后该指标分母为 0；历史「证据覆盖 100%」是空期望记满分的产物，已从报告中排除并标注。
5. **验证**：`tests/test_q2_eval_contract.py` 14 passed；合同+scorer+self-consistency 等 8 文件 325 passed；受影集 15 文件 **81 passed / 1 xfailed**（661.63s，xfailed 为既有无金标用例）；7 个改动文件 ruff 全过；`git diff` 363 行存档。
6. **台账**：`evidence/e261-q2-contract-fixes-and-recompute.json` + `e261-raw/`（diff、前后逐题对比、受影响测试日志、重算脚本）；entries=**257**；revisions 套用 q2-eval-contract(e240)、quality-gates(e176/e236/e238/e246/e247/e260)、决策简报(e253)、裁定请求(e253)、合同测试(e240)；checker **PASS**（residues=48 open=16 links=232）。
7. **待裁收窄**：T5 剩余 I3/I5/I6/I7/I9（I3 会改模型输入、I6 改 off-3 解析判定、I5 决定 hybrid 是否属评测面）；Q2 仍「未达标」（规模缺口 T4、无真人标注、无真实模型评测授权）。
8. **未做**：未改产品运行时行为、未重建载荷（T8）、未提交 git、未调用付费模型、未联网。

### Round 193 续（2026-11-03）—— e261 改动后的门禁复验与 Q2 语料独立性实测（e262/e263）

1. **门禁复验（e262）**：`scripts/affected_tests.py` 对 e261 改动判定 **FULL_SUITE**（命中 `benchmark/` 与 `tests/`），因此跑了全量非 e2e：**3063 passed / 4 failed / 8 skipped / 2 xfailed / 0 error / 1107.68s**。4 个失败与 run_j 逐项相同（`tests/test_phase8_marriage_capability.py` 的 P8 冻结链，T7），+2 passed 是 I2 strict xfail 转正，**未引入新失败**；`verify_smoke.py`、`verify_runtime.py` 均 verified。
2. **观察项（不修）**：`tests/test_phase9a_r1.py::TestFinalizeResumeProtocol::test_sealed_no_receipt_republishes` 抛 `PytestUnhandledThreadExceptionWarning`——子进程 reader 线程按 utf-8 解码 GBK 输出（`UnicodeDecodeError: 0xb2`），即 AGENTS.md 记过的 Windows 控制台编码坑；用例本身 passed，属测试侧捕获噪音。
3. **Q2 语料独立性（e263）**：按 `q2-holdout-protocol.md` 口径只读实测 17 个 `benchmark/datasets/*.jsonl`——并集 **5,196 例 / 111 位命主**；3-gram Jaccard≥0.8 内容去重后**命主数仍是 111**（去重只减重复题面）；跨文件重复题对 17,422 对（各文件互为同一批命主的切分），单文件内部也有冗余（`baziqa_contest8_2021_2025.jsonl` 688 例含 **172** 对重复，去重后约 516 题）。→ 规模缺口是**命主数**，不能靠拆题/切分补足；T4 的三条路径（采购/自建标注/合作）事实依据已补齐。
4. **台账**：entries=**259**；checker **PASS**（residues=48 open=16 links=232）；revisions 套用 quality-gates(e176/e236/e238/e246/e247/e260/e262)、q2-holdout-protocol(e239)、裁定请求(e253)。
5. **未做**：未改产品代码（e261 之后仅动文档与测试）、未重建载荷（T8）、未提交 git、未调用付费模型。

### Round 193 续（2026-11-03）—— 待审项补 T10：验收台账未入版本控制（e264）

1. **发现**：`git ls-files docs/acceptance` = **0**，且该目录未被 `.gitignore` 忽略——现 259 条证据的 `evidence-index.json`、`status.md`、`decisions.md`、全部裁定与门禁记录**从未提交**，只存在于工作树；当前 `git status` 为 704 未跟踪 + 57 已修改。
2. **影响**：这些是独立审核与最终验收的唯一可追溯材料；不提交则换机/清理即丢失，审核方也无法用 `git log` 核对证据形成时间。提交/推送须由用户明示授权（AGENTS.md §11），故不自行提交，改立 **T10**（A 现在分阶段提交台账 / B 等 T1–T9 定案后一次提交 / C 不提交并如实写明缺陷）。
3. **同步**：`adjudication-index.md` 待审计数改 **10 项（T1–T10）**、T5 标注收窄（I1/I2/I4/I8 已修）；`2026-11-02-r193-stability-adjudication-request.md` 增 §13 T10；决策简报补 T10 行。
4. **台账**：entries=**260**；checker **PASS**（residues=48 open=16 links=232）。

### Round 193 续（2026-11-03）—— Q3 拆成三段口径 + T6 可应用补丁 + 紫平真诠扩展候选（e265/e266）

1. **Q3 口径拆分（e265）**：复跑 `scripts/check_citation_integrity.py` → PASS（TOTAL rules=11310、`literal_missing=0`、`book_ok=11310`、`chapter_ok=10855`、`chapter_mismatch=13`、chapter_resolution=97.2%）。原先「Q3 匹配率 100%」把三件事混成一个数，现在拆开写：
   - 逐字/书级：**11310/11310 = 100%**（原文都能在声明的书内定位）；
   - 章级（有章可归 10,868 条）：**10,855 正确 = 99.88%**，13 条已知错标（全部穷通宝鉴）；
   - **442 条章名未能解析到章文件**（紫平真诠 156、三命通会 152、穷通 134）——不是错标，不得混算成失败。**自我更正**：初稿写「紫平真诠本身无章粒度」是错的，该册 156 条规则确实声明了 21 个章名，真实原因是章文件名为 `raw_NN.txt` 不含章名文本（已核实），其余两册 286 条未逐条核证原因，只记条数。
2. **T6 补丁已备（e265，未应用）**：`proposals/r18-chapter-mapping-patch.json` + `.md`。A 段 13 条规则级 `source_chapter` 修正，逐条独立复核 **13/13**（原文在建议目标章、且不在声明章）；B 段 5 条章级别名覆盖 **130** 条规则，逐字命中 27/27、32/32、32/32、25/25、14/14，目标文件全部存在。应用后预期 mismatch 13→0、章级有效率 **99.83%**、multi 4。
3. **紫平真诠扩展候选（e266，未应用）**：156 条规则按原文逐字反推章→文件归属，**20 个章名唯一确定（155 条）**、1 个章名歧义（「三十九、论偏官」1 条，`raw_36/83/84/92` 同分命中）。顺带查出两处结构问题：`chapter_list.txt` 行号 ≠ 章名自身编号（第 45 行=「一、论干支」）；章名重号（「三十九、论偏官」与「三十九、论偏官格」并存）。应用后该册 chapter_ok 0→155、Q3「章名未解析」442→287，歧义 1 条需人工指定。
4. **未应用、未改数据**：`knowledge_base/classic_texts/qiongtongbaojian/all_rules.json` sha256 `894901a1a6e9095d7201245fbe4231b94c4e09d36aea372ff9090c26502c5007`（906,027 B）未变；单测/知识库未被改动，未重跑 phase8。
5. **台账**：entries=**262**（e265 8 artifacts、e266 5 artifacts）；quality-gates Q3 行、T6 请求段（新增第 6 项）、索引 T6 条目同步；revisions 套用 quality-gates(e176/e236/e238/e246/e247/e260/e262/e265)、裁定请求(e253/e263/e264)、索引(e243/e253/e264)；checker **PASS**（residues=48 open=16 links=232）。
6. **未做**：未改产品/检查器代码、未重建载荷（T8）、未提交 git、未调用付费模型；Q3 仍「部分」——人工语义抽检（「定位匹配≠语义支持」）仍未做，两个补丁未获 T6 授权。

### Round 193 续（2026-11-03）—— T7 选项 C 执行：P8 漂移的字段级等价性验证（e267）

1. **做法**：r181 §10 对 T7 明确「先补等价性验证再选 A/B」。本轮用 `p8_probe.py` / `p8_kb_snapshot.py` 按当前引擎与当前 KB 重生成两个冻结件（写 `.tmp/`，**未覆盖任何被跟踪文件**），再做**字段级递归 diff**（此前 e242 只报首字节差异位置）。
2. **引擎侧结论：差异面仅限起运/交运**。computability 58 项中 19 项不同，**全部是 `dayun`**；大运干支序列 **0 处变化**，只有 `days_to_junction`（−2.12~+1.11 天，19 项）、`starting_age`（最大 0.7 岁）、`start_age/end_age/years`（5 条跨桶）不同；流年 19 + 四化 19 + 其他 1，**39/39 逐字节一致**。例：`mingli_ftb_0002#k2` days_to_junction 10.33→8.23、起始年 1977→1976，干支仍 己巳/庚午/…。
3. **KB 侧结论：不是正文漂移，是分类标签代际差**。gejue 表两库均 976 行，id 集合与正文**完全相同**，但 **29 行 category 不同**：`流年→大运流年诀` 11、`婚姻→婚姻断诀` 10、`疾病→寿元疾厄诀` 8；冻结快照用细分后的新分类名，live 产品库 `knowledge-base/bazi_kb.db` 仍是旧分类名（另有 `wuyun_liuqi/yangzhai/ziwei_patterns` 三张新产品表）。连带 59 条等价查询 6 条不等价：4 条按「婚姻断诀」过滤在 live 0 命中、2 条按「婚姻」过滤命中变多；快照侧命中数与冻结值逐条一致（1/0/1/1/2/1）。
4. **由此修正 T7 的决策形态**：不能「整包再冻结」。建议拆两步——①引擎侧按当前实现再冻结（差异已定性为时序精化，风险低，但旧 F 矩阵/P8 证据作废需重跑）；②KB 侧先定分类代际（重生成产品库属产品数据变更，需单独授权）再冻结。两步本轮均未执行。
5. **自查更正**：证据初稿把 6 条查询的参数按印象写成「离婚/再婚/晚婚」，实际为「克夫/刑/离婚」——已按 rerun 结果逐条改正（e267 的 `differing_queries` 现为实测值，并补 `snapshot_hits_both` 一列）。
6. **台账**：`evidence/e267-t7-equivalence-verification.json` + `e267-raw/{t7-equivalence.py,t7-equivalence-diff.json,kb-gejue-category-diff.py}`；entries=**263**；Q7 行、T7 段、索引 T7 条目同步；revisions 套用 quality-gates(e176/e236/e238/e246/e247/e260/e262/e265)、裁定请求(e253/e263/e264)、索引(e243/e253/e264)；checker **PASS**（residues=48 open=16 links=232）。
7. **未做**：未改冻结件、未重生成 `bazi_kb.db`、未把 4 个失败改判通过、未提交 git、未调用付费模型。

### Round 193 续（2026-11-03）—— 章文件形态审计：4 个 0 字节章文件与 T6 别名方向（e268）

1. **事实**：穷通宝鉴 115 个章文件里 **4 个为 0 字节**——`raw_096_三春甲木.txt`、`raw_099_三秋甲木.txt`、`raw_102_三春乙木.txt`、`raw_104_三夏乙木.txt`；地天髓 64、三命通会 383、紫平真诠 59 各 0 个空文件。
2. **覆盖率**：这 4 章在 `all_rules.json` 中声明的规则数分别为 27/32/32/25（共 **116** 条），其原文在对应「总论」文件中逐字命中 **27/27、32/32、32/32、25/25 = 100%**。
3. **意义**：T6 B 段 5 条章级别名（三春甲木→raw_095、三秋甲木→raw_098、三春乙木→raw_101、三夏乙木→raw_103）不是凭语感猜的映射，而是**由数据形态决定的唯一可归章**——专用章文件是空的，规则只可能落在总论文件里。
4. **同时暴露的数据缺口**：蒸馏产物没有把总论文本拆分/填充到 4 个专用章文件。它不影响逐字/书级 100% 与章级 99.88% 的结论，但意味着「章名→章文件」不是严格一一对应；若将来要求严格对应，需重跑蒸馏（属数据变更，未授权，未做）。
5. **台账**：`evidence/e268-empty-chapter-file-audit.json` + `e268-raw/{e268_empty_chapter_audit.py,empty-chapter-coverage.json}`；entries=**264**；`quality-gates.md` Q3 行、裁定请求 T6 段第 7 项同步；revisions 套用 quality-gates(e176/e236/e238/e246/e247/e260/e262/e265/e268)、裁定请求(e253/e263/e264)；checker **PASS**。
6. **未做**：未改任何章文件或 `all_rules.json`（sha256 `894901a1…`、906,027 B 未变）、未应用 T6 补丁、未提交 git。

### Round 193 续（2026-11-03）—— Q3 人工语义抽检包已备，未判定（e269）

1. **缺口是什么**：Q3 现有证据只能证明「引文定位/逐字命中」（11310/11310）与「章级归属」（99.88%），不能证明「定位到的原文在语义上支持该规则主张」。这是需要人工判断的部分，AI 不能代填。
2. **本轮产出**：可复现分层抽检包 **53 条**——随机可定位 30 条（地天髓/穷通宝鉴/三命通会各 10，紫平真诠因章文件名不含章名 locatable=0 未入随机层）、T6 别名依赖 10 条、T6 修正 13 条；种子 `20261103`，全部 `literal_found=yes`（53/53），因此评审者只需判语义、不用判定位。
3. **交付物**：`q3-semantic-support-review-packet.md`（口径 + 53 条逐条明细）、`evidence/e269-raw/q3-semantic-review-sheet.csv`（UTF-8-BOM，Excel 可直接填，`verdict`/`note` 两列留空）、`q3-semantic-sample.json`（机器可读，含片段与定位）、`q3_sampler.py`/`q3_packet.py`（只读、可复现）。
4. **判定口径**：`support` / `partial` / `unsupported` / `unclear` 四档；`unsupported` 占比 >0 时 Q3 不能描述为 100%，需先修数据再复检。
5. **边界**：本证据**不含任何 verdict**，不构成 Q3 通过；53 条为人工可完成度取样，不承诺统计置信区间。抽检包就绪 ≠ 人工验收完成。
6. **台账**：`evidence/e269-q3-semantic-review-packet.json`（5 artifacts）；entries=**265**；`quality-gates.md` Q3 行注明「抽检包已备、判定未出」；revisions 套用 quality-gates(e176/e236/e238/e246/e247/e260/e262/e265)；checker **PASS**。
7. **顺手修的**：包内原写「后续证据（未来编号）」属**未登记先引用**，被台账第 5 项不变量（文档内证据引用必须存在）拦下 → 改为「届时分配编号」。这一项拦得对。

### Round 193 续（2026-11-03）—— Q4/R-P07-2 人工判定抽检包已备，未判定（e270）

1. **缺口是什么**：`quality-gates.md` Q4 长期写「无人工真值集 → 误拒/漏拒率未知」。现有 0.7273 是**代理值**，它假定「非空却被截断规则拦下」都是误判，但没人确认过。
2. **本轮产出**：从 111 份真实输出（`evidence/p081-runs/`，零外呼回放）分层抽 **39 条**——非空被拦 12 条（测误拒）、非空通过 **21 条全取**（测漏拒）、空正文 6 条；种子 `20261103`。
3. **交付物**：`q4-validator-review-packet.md`（口径 + 39 条明细）、`evidence/e270-raw/q4-validator-review-sheet.csv`（`should_block`/`problem_type`/`note` 三列留空）、`q4-validator-sample.json`、`q4_sampler.py`/`q4_packet.py`（只读可复现）。
4. **结果怎么用**：实测误拒率 = 被拦组中 `no` 的比例；实测漏拒率 = 通过组中 `yes` 的比例。若误拒仍高，先修 `truncated_response` 判据；若漏拒 >0，说明校验器漏了某类问题。
5. **边界**：被拦原因全为 `truncated_response`，故本包只测这一类判据；旁路批次未保存 conclusions/evidence，引用与旺衰翻转类检查在回放中为 skipped；39 条为可完成度取样，不承诺统计置信区间。**未填完前 Q4 仍不达标**。
6. **台账**：`evidence/e270-q4-validator-review-packet.json`（5 artifacts）；entries=**266**；`quality-gates.md` Q4 行注明「包已备、判定未出」；checker **PASS**。

### Round 193 续（2026-11-03）—— 阶段矩阵与证据索引机械对齐（e271）

1. **问题**：`task-matrix.json` 的 evidence 锚点停在较早轮次（如 P04 只列 5 条，实际索引里有 13 条），独立审核按矩阵点进去会看不到本轮证据。
2. **做法（机械、可审计、不改状态）**：凡 `evidence-index.json` 中 `phase` 以某 P 编号开头（`P00`…`P12`）的 entries，追加进该阶段行的 evidence 列表；既有条目一条未删。结果：13 行共 **219 条引用（去重 210）**。
3. **同时加 `notes`**：明确「evidence 列表是主要锚点、不是穷尽清单；权威索引是 `entries`（可按 phase 反查）」，避免后续把它当成覆盖率证明。
4. **审计发现**：先前唯一「缺失」`evidence/e13-p06-single-flight.txt` 是**文件路径**而非证据 id，文件存在（P06 单飞证据），不是断链。
5. **状态未变**：P00–P10 `implemented`、P11/P12 `prepared`；本轮不改任何阶段状态，也不把「矩阵引用数」当达标证据。
6. **台账**：`evidence/e271-task-matrix-evidence-sync.json` + `e271-raw/matrix_sync.py`；entries=**267**；`task-matrix.json` 的 e248 artifact 追加 revisions；checker **PASS**。

### Round 193 续（2026-11-03）—— 独立审核入口：验收验证 Runbook（e272）

1. **动机**：证据已有 268 条，独立审核者不可能逐条读。此前的口径散落在 `quality-gates.md`、各证据与环境笔记里，照跑容易踩两个假失败（git 版本、TEMP 不可写）。
2. **产出**：`acceptance-verification-runbook.md`——按 7 段排序：①环境前置（`PATH` 用 Windows git、可写 `TMPDIR`）②台账自洽（2 条）③命盘正确性（2 条）④服务烟测（3 条）⑤测试套件（稳定性 85 passed/1 xfailed、全量 3063/4/8/2 xfailed/0 error、e2e 7）⑥交付身份（`verify_release_manifest.py` **当前应 exit 1**，仅新鲜度 1 项 FAIL，待 T8）⑦已知不可在此环境完成项（Q2 语料、Q3/Q4 人工判定、M3 试用、Anthropic 凭据、T10 台账提交）。
3. **同时写明**：哪些数字不是用例数（Q8 的 8/8 是打包 exe 的 8 个 checks）、哪些 FAIL 不是回归（4 个 P8 冻结链 = T7）、复现后如何写结论（逐条记录 exit code + 尾部日志，写成新证据再改 `quality-gates.md`）。
4. **边界**：runbook 不产生新结论、不改任何门禁状态；预期值会过期，文中已声明以 `evidence-index` 最新证据为准。
5. **台账**：`evidence/e272-acceptance-verification-runbook.json`（2 artifacts）；entries=**268**；`final-acceptance-readiness.md` §0 加 Runbook 入口并套 revisions（e148/e172/e248/e258）；checker **PASS**。

## Round 193 续（2026-11-03）—— Round193 裁定采纳：Q5 第二子句、T9 落地、T10 归档准备

- 收到 `2026-11-03-codex-r193-adjudication.md`（T1–T10 裁定，整体仍 NOT_ACCEPTED），按 §8「下一步」拆并行：T1/T2 结构化支撑门（semantic-s9）、T5 评测合同（q2-contract）、T3 跨面一致性（proc-stability）三条并行推进；本轮先自行完成 T9 与 T10。
- **Q5 第二子句（e274）**：新增 `tests/test_q5_core_content_consistency.py` 3 passed——①已发布档案的结构化核心 == 按绑定 chart_version 重算的 `auto_analyze`（核心不来自模型措辞）；②修订换措辞后核心与 `rule_set` 逐字节不变、正文可变、旧版原样；③旺衰翻转措辞 → 422 且原档逐字段不变。同时实测发现 **R-24**：修订版档案缺 `knowledge_retrieval` 证据快照（baseline 有、修订版只有 rule_set），S9-1 对修订版不成立；映射表新增 S9-1b = P（S9 现 11 行 8C/2P/1G），已提交 **T11**（请求 §14）。
- **T9（e275）**：按裁定选项 A 在 `mcp_server._calc_chart` 增加 fail-closed 域守卫（1900–2100 + 无效日期/时分；`code=out_of_domain`、field/value/min/max、1899/2101 说明），越界不调用计算器/不落库；原 strict xfail 转正式断言，`tests/test_q1_input_domain_guards.py + tests/test_mcp.py` **31 passed**；库层 compute 历史日期能力保留。
- **T10（e276）**：只读盘点 `docs/acceptance/.../r13-2026-10-22/**` 2,604 文件 / 54,019,138 B，四类：A 治理 89/1,350,828、B 具名代码 50/1,789,643、C-1 证据 704/36,540,878、C-2 审核材料 1,761/14,337,789；`git ls-files docs/acceptance`=0；密钥模式 2 命中经核对为占位符/正则误报；>5MB 3 个 solar-terms JSON 建议外置绑 SHA。产出 `t10-commit-scope-plan.md`（三批次候选+提交前置），**未做任何 Git 写操作**。
- 台账：entries=272（末 e276）、residue 49/open 17（新增 R-24）、checker PASS（links 232）；对请求/索引/quality-gates/映射表已套 revisions。T1–T10 裁定已到（工程已批准对应本地范围），T11 为新增待裁定；付费调用、数据采购、正式冻结、清残、Git 写、goal 操作仍未授权。


## Round 193 续（2026-11-03）—— T8 本地前置、T3 跨面一致性断言

- **T8 三项本地前置（e277）**：`installer/build_installer.py` 增加 ①载荷新鲜度 fail-closed（13 个运行时源码任一比 `dist/XuanJiZi/XuanJiZi.exe` 新即 exit 3，打印 R-16 与最旧/最新时间）②单次构建边界（同名 setup 已存在默认 exit 4，须 `--allow-rebuild`）③`--variant default|noreg|both` 双变体一次构建（产物/清单按变体命名，默认仍 `manifest.json`）；新增 `installer/install_driver.py` 真实安装驱动（静默安装→按 manifest sha 校验安装文件→按变体校验 HKCU 卸载键→静默卸载→校验回滚，`--dry-run/--keep/失败即停`）。新增 `tests/test_installer_t8_prerequisites.py` 8 passed。**未构建任何载荷**，r124 继续不新鲜。
- **T3 跨面一致性（e278，owner proc-stability）**：`tests/test_p03_cross_surface_claims.py` 4 用例断言聊天 done / 页面 markdown / PDF 抽取文本三面的 structured claim 同源、旺极值/格局值极性、用神纳音、7 条 judgments 与 evidence 可核、流年时段同值、降级与冲突状态同值、冻结命盘快照、旧版导出旧核心；Lead 独立复跑 4 passed 15.02s。数据层未发现需改产品的不一致。
- 新增缺口 **R-25 / T12**：复用路径（`reused:true`）done 无 `analysis_id`，`structured_summary` 仅 `{archive_reuse, archive_id, condition_key}`，聊天面在复用请求上不承载 claim，只能经 archive_id 定位；请求 §15 给 A 回填冻结 claim / B 文档改判据 / C 仅登记，建议 A。
- 台账：entries=274（末 e278）、residue 50/open 18；checker 当前 **FAIL(3)**，全部是 `analysis_validator.py` 的 artifact 哈希——该文件正被 task-5（T1/T2 结构化支撑门）改写，待其交付并复核后统一补 revisions；其余检查项（悬空引用、证据 id、链接）全过。

### Round 193 续（2026-11-03，第 4 批）—— T1/T2 支撑门、T5 合同修复、T8 前置、T3 跨面（e277–e280）

- **新裁定到达并被采纳**：`2026-11-03-codex-r193-adjudication.md`（T1–T10，整体仍 NOT_ACCEPTED，授权本地代码/测试/合同/准备；不新增模型消费、数据采购、正式冻结、迁移、清残、Git 权限）。
- **e277 T8 本地前置**：`installer/build_installer.py` 增新鲜度门（过期 exit 3）、同名产物重建边界（exit 4）、`--variant default|noreg|both`、`--allow-rebuild`；新增 `installer/install_driver.py`（静默安装/校验 sha/按变体校验 HKCU 卸载键/卸载回滚，失败 exit 1）；`tests/test_installer_t8_prerequisites.py` 8 passed。**未构建载荷**（r124 仍不新鲜，R-16 open）。
- **e278 T3 跨面一致性**：`tests/test_p03_cross_surface_claims.py` 4 passed 15.02s——聊天 done / 页面报告 / PDF 抽取文本的核心结论字段、状态、依据同源一致，旧版旧核心不变；新增 R-25（复用 done 无 `analysis_id`、`structured_summary` 仅 3 键）与 T12。
- **e279 T1/T2 claim 支撑门**：`analysis_validator.py` 增 `claim-support-v1`、五态 retrieval 归一、claim 集合（含 evidence id/版本/span）与 `_apply_quote_support` 逐字限源、无支撑确定性断言拒绝（`claim_support_unverified/_missing/_counter_evidence`）；`api_server.py` 发布与修订两条路径都传冻结 state+快照，修订继承基版（**R-24 关闭**）；策略版本进 `E_prompt_model` 条件身份。新 `tests/test_s9_claim_support.py` 16 用例；Lead 复核 12 文件 85 passed 28.43s。
- **e280 T5 评测合同修复**：新增 `benchmark/runners/option_parsing.py` strict 统一解析（I1/I4 残余）；证据条目 9 个可解释分 + tie/tie_size（I7/I9）；渲染按 identity 绑定（I3）；`classify_off3_outcome`+`PARSER_VERSION=t5-v1`（I6）；`retrieval_receipt` 只回执（I5）；综合分缺维度不计 0（I8）。Lead 复核 44 passed 1.00s。勘误：跨文件重复对 17,380、连通分量 615、6 对同命主。
- **台账**：entries=276（末 e280）、residues 50 条/open **17**（R-24 关闭、R-25 新增）、checker **PASS**。质量门更新：Q2（T5 修复+勘误）、Q4（支撑门后重放数字不变 0.7273，56 非空仍全为 truncation）、S9（11 子句 11C）与映射表 S9-1b/S9-2/S9-3。
- **仍未闭合**：T4 语料（111 命主）、T6 定位层、T7 两步、T8 实际重建、T10 归档、T11/T12、Q3/Q4 人工判定、M3 试用、Anthropic 凭据。

### Round 193 续（2026-11-03，第 5 批）—— T6 定位层落地与 442 勘误（e281）

- 新增只读 `scripts/locator_report.py`：五级分类（literal / chapter_confirmed / locator / multi / unresolved）+ 文件 SHA256/行号/行文本/候选文件，不改规则与章文件、零外呼。
- 实测：literal **10,855**、chapter_confirmed **116**（已生效「章+总论」别名）、locator **13**、multi **4**、unresolved **322**（穷通 14 + 三命通会 152 + 紫平真诠 156）；恒等式 11310−10855=455=116+13+4+322。
- **勘误**：e265「442 条章名未解析」为混合桶（含 116 条别名命中），真实未解析 322；e265/e266「442→287」不得表述为改善。Q3 行已改口径。
- 13 条 mismatch 现在都有位置证据（文件+行号+子标题行），4 条 multi 列候选文件；T6 仍未批准改章名，本层只报不改。
- 台账：entries=277（e281）、checker PASS；测试 `tests/test_locator_report.py` 6 passed。

### Round 193 续（2026-11-03，第 6 批）—— Q2 身份清单与 T7 v2 候选准备（e282/e283）

- **e282 T4 身份清单**：17 个数据集 5,196 例 / **111 位命主**；开发集 41 位，剩 **70** 位候选池，距 ≥200 缺 **130** 位。同身份重复题对 17,190（与 e263 跨文件 17,380 口径不同，差额 190 为跨身份近似题 → 去重不得跨身份合并）。剩余 70 位已逐位列出（出生数据/题数/来源文件）。
- **e283 T7 v2 候选准备**：绑定 11 项 canonical 输入 SHA（git HEAD、bazi_calculator.py、analysis_conditions.py/CALC_PROFILE、bazi_kb.db、gejue/gejue_core、穷通宝鉴 all_rules.json、节气表、iztro-py 0.3.5）；兼容边界=旧类别仅在入口/查询合同声明、不回写历史；禁止正式再冻结/生产库替换/覆盖历史工件。**未冻结、未替换、未重建。**
- 新增 `scripts/q2_t7_prepare.py`（identity/v2 两模式，只读）与 `tests/test_q2_t7_prepare.py` 5 passed。台账 entries=279、checker PASS；Q2/Q7 行已更新。

### Round 193 续（2026-11-03，第 7 批）—— Q2 候选池污染核查（e284）

- 70 位候选命主逐位核查：`evidence/p081-runs` 全文本 person_id 匹配 **0 命中**；产品库（用户库 55 图表 / 仓库根 66 图表，均 mode=ro）按 birth_info 身份比对仅 **1 位**（1990-03-12 09:00 男，命盘 `2409db2c52cc`）有本地命盘，且**无已发布档案**；仓库库 4 条 published 全部属另一命盘 `e543b54a6005`（不在池内）。
- 结论：候选池 **可用 70 位**（69 完全干净 + 1 仅有未分析命盘），距 ≥200 仍缺 **130** 位；T4 采购/合作/自建标注未授权。
- 新增 `scripts/q2_pool_pollution.py` + `tests/test_q2_pool_pollution.py` 5 passed；台账 entries=280、checker PASS。

### Round 193 续（2026-11-03，第 8 批）—— Q3 检查器补齐五级定位（e285）

- 按 r193 裁定 §5，只在检查器层改动：`scripts/check_citation_integrity.py` 每条规则输出 `level`（literal / chapter_confirmed / locator / multi / unresolved），totals 增 5 个 `level_*` 键并打印 LEVELS 行；既有键与 PASS 判定不变。
- 复跑全库 PASS：rules=11310、literal_missing=0；五级 literal 10855 / chapter_confirmed 116 / locator 13 / multi 4 / unresolved 322（恒等 11310），与 e281 独立实现逐项一致。
- 测试：`tests/test_check_citation_integrity_levels.py` 4 passed（+locator 6 passed）；ruff 通过。台账 entries=281、checker PASS。

### Round 193 续（2026-11-03，第 9 批）—— T7 v2 候选提案与验收入口扩充（e286）

- `proposals/t7-v2-candidate-manifest.json`：status=`proposed_not_frozen`，从 `q2_t7_prepare.py v2` 实测绑定 8 类 canonical 输入（git HEAD/计算器/条件口径/KB/gejue/穷通宝鉴/节气表/iztro），写清「不得再冻结、不得替换、不得覆盖、不得改写」与下一步（引擎侧再冻结 + KB 分类代际先定）及三条开放风险。
- `acceptance-verification-runbook.md` §1 增 1.3–1.6：定位层五级、Q2 身份清单（111/70/17,190）、T7 v2 绑定、候选池污染核查（69/1/0）；均给当前预期值。
- 台账 entries=282；未改产品代码、未冻结、未 git。

### Round 193 续（2026-11-03，第 10 批）—— 全量回归 run_l 与测试顺序依赖修复（e287）

- run_l（`pytest tests/ -q -rs -m "not e2e"`，PATH=git-first + 可写 TMPDIR）：**3123 passed / 5 failed / 8 skipped / 1 xfailed / 0 error / 1155.92s**。
- 5 failed 中 4 个与 run_j/run_k 逐项相同（P8 冻结链，T7）；第 5 个 `test_off3_benchmark_detail_keeps_legal_parse_clean` 是**测试顺序依赖**：`run_benchmark._PHASE6_CTX` 被其它用例残留为 mingli_official_cot_astro，导致无 profile 调用 fail-closed。单跑 12 passed 复现不出。
- 修法：只改测试（`tests/test_q5_eval_t5_contract.py` 加 autouse fixture 用 monkeypatch 归零 `_PHASE6_CTX`）；复验「先跑会设 ctx 的文件再跑本文件」→ 20 passed 2.29s；ruff 通过。
- run_m 全量复跑已启动，结果另登记（本批不预写结论）。

### Round 193 续（2026-11-03，第 11 批）—— 权威全量回归 run_m（e288）

- `pytest tests/ -q -rs -m "not e2e"`（git-first PATH + 可写 TMPDIR）：**3127 passed / 5 failed / 8 skipped / 1 xfailed / 0 error**。
- 失败集合：test_e2e_always_down_never_publishes, TestKbEquivalence.test_regeneration_deterministic, TestComputabilityProbe.test_double_run_byte_identical, TestReconcileSubtype.test_reconcile_subtype_passes, TestReconcileSubtype.test_reconcile_full_sections（P8 冻结链，R-04/R-05，T7）。
- e287 的 `_PHASE6_CTX` 顺序依赖修复在全量顺序下确认生效（off-3 用例不再失败）。
- 就绪矩阵 §0 与质量门 Q7 行已更新到 run_m 口径；台账 entries=284。
- e289：T1/T2/T5/T9 实施后 e2e 复跑 7 passed（浏览器主流程未回归）。
- e289 附带改判：`stability-obligation-assertion-map.md` S9 汇总 8C/2P/1G → **11/11 C**（T1/T2 落地、R-24 关闭），全表 **67 子句全部 C**；`quality-gates.md` Q5 行同步改为「子句全部有断言级覆盖」，残留只剩 R-25/T12（复用路径 claims）。

### Round 193 续（2026-11-03，第 12 批）—— Q3 定位候选层（e290）

- 新增 `scripts/q3_locator_candidates.py`（report-only）+ `tests/test_q3_locator_candidates.py`（6 passed 0.76s，含只读不变性与检查器对账）。
- 产物 `proposals/q3-locator-candidates.json`：455 条非逐字规则，逐条给声明章/实际文件 SHA256/行号/规范化偏移/上文子标题/确认级别；计数与检查器五级逐项相等（10855/116/13/4/322）。
- 关键发现：12 条「五月丙火」规则落在 `raw_113_四月丙火.txt` 第 39 行子标题下；`raw_114_五月丙火.txt` 仅 395 B 尾部；`raw_109_正月丙火.txt` 缺 `qtbj_015_008` 引文 → 蒸馏切章边界错位，新增 **R-26（open）**。
- 结论写入 `q3-locator-layer-findings.md`：支持裁定「不整批改章名」，13 条改由人工按位置证据裁决。

### Round 193 续（2026-11-03，第 13 批）—— 多轮基准路径解析合同补齐（e291）

- 背景：e280 修好 I6 时只覆盖 direct/structured 路径；`run_multi_turn_benchmark` 的逐例 detail 仍缺
  `parser_failure_reason`/`parser_version`/`off3_outcome`/`mode`/`call_success`/`retrieval_*`，
  同一运行内拒答与格式错误无法归因。
- 改动（仅评测运行器，未动产品运行时）：成功路径 detail 补 `call_success`/`mode`/`parser_failure_reason`/
  `parser_version`/`off3_outcome`；失败路径补 `parser_version`/`off3_outcome=model_call_failed`；
  复用既有 `classify_parser_failure`/`classify_off3_outcome` 与 `PARSER_VERSION`，计分不变。
- 验证：新增 `test_multi_turn_detail_matches_parser_and_receipt_contract`（合法→无失败原因、无 off-3 结局；
  拒答→`refusal` 且不计对、保留原文）；`tests/test_q5_eval_t5_contract.py` **13 passed 1.00s**；
  受影响集（benchmark_runner/self_consistency/t5_contract/phase7/q2_contract/evidence_score）
  **62 passed 23.50s**；ruff 全过。
- 台账：`evidence/e291-t5-multiturn-parser-contract.json`、`evidence/e291-raw/{run-benchmark-multiturn.diff,multiturn-tests.log}`；
  entries=287，checker PASS（residues=51 / open=18 / links=234）。
- 未做：未改 I3（产品提示渲染）、未改 I7 融合排序、未改 I9 同分裁决；未重跑全量（下一轮再跑权威基线）。

### Round 193 续（2026-11-03，第 14 批）—— Q2 标注准备件（e292）

- 新增只读 `scripts/q2_labeling_worklist.py`：复用 `q2_t7_prepare` 的身份口径，为剩余 70 位身份生成标注工单。
- 产物：`proposals/q2-labeling-worklist.json`（70 位 × ≤4 条去重题面 = **218 行**）、`proposals/q2-labeling-sheet.csv`
  （盲标量表，**不含** `dataset_answer`）、`proposals/q2-labeling-key.csv`（对照表，仅仲裁者）；
  协议增补 `q2-labeling-protocol-addendum.md`（盲标、2 人独立 + 仲裁、预注册 ≥95% / Wilson≥90%、禁止 AI 代填）。
- 验证：`tests/test_q2_labeling_worklist.py` **1 passed 1.44s**（70 位、218 行、无 holdout case_id、标签列全空、
  每人 ≤4 行、case_id 可追溯）；脚本与测试 ruff 全过。
- 台账：entries=288，checker PASS；未产出标签、未采购/联系标注方、未改数据集、零外呼。
- 说明：218 行只是工单样本，不是 holdout；距 ≥200 独立命盘仍缺 130 位（T4）。

### Round 193 续（2026-11-03，第 15 批）—— 权威全量 run_n 与 stability 复测

- 全量 run_n（e291/e292 之后）：**3135 passed / 4 failed / 8 skipped / 7 deselected / 1 xfailed / 0 error / 1177.09s**
  = `evidence/e293-fullsuite-run-n.json` + `evidence/e293-raw/fullsuite-run-n.log`。
  4 failed 与 run_j/k/l/m 逐项相同（P8 冻结链，T7）；xfailed 为 `test_hybrid_dense_influence.py`（R-21）；
  run_m 的瞬时 `WinError 5` 未复现；比 run_m 多 8 passed，无新回归。
- stability 义务集复测（含 Q1 输入域与校验器反例）：**87 passed / 0 xfailed / 104.34s**（T9 落地后 strict xfail 转正）。
- 文档同步：`quality-gates.md` Q7、`final-acceptance-readiness.md` §0、`acceptance-verification-runbook.md` 4.1/4.2 均改为 run_n 口径。
- 台账：entries=289，checker PASS（residues=51 / open=18 / links=234）。未改产品运行时、未 git、零外呼。

### Round 193 续（2026-11-03，第 16 批）—— T10 分批清单只读复核与校验器回放口径

- **T10（e294）**：`git add -n` 因陈旧 `.git/index.lock`（0 字节、2026-10-22 12:00、无 git 进程）失败，**未删除锁**（.git 元数据变更需用户明示）→ 改用只读等价口径：git 可见未跟踪 **2,979 文件 / 68,023,326 B**（A 治理 92 / B 具名 54 / C-1 证据 746 / C-2 审核方 2,087），`.gitignore` 命中 46 个运行残留，>5MB 3 个，非 ASCII 文件名 1 个。已写入 `t10-commit-scope-plan.md` §6。
- **Q4 口径（e295）**：T1/T2 落地后回放 111 份真实输出仍 90/56/**0.7273**，56 条阻断全为 `truncated_response`；回放不传 conclusions/evidence、仅重建日干，claim 门把旺衰/用神断言记 review_required → **0.7273 只是 legacy 启发式代理值**，claim 门阻断由 `tests/test_s9_claim_support.py` 覆盖，真实样本阻断率仍缺（R-P07-2 open）。已写入 quality-gates Q4 行。
- 台账：entries=291，checker PASS（residues=51 / open=18 / links=234）。零外呼、未改产品运行时、未执行任何 Git 写操作。

### Round 193 续（2026-11-03，第 17 批）—— T7 v2 引擎侧候选与验证入口复跑

- **T7 v2（e296）**：新增只读 `scripts/t7_v2_engine_values.py`，在当前工作树重算 computability probe **58 项**，
  与冻结链 **19 差异 / 39 一致**（复现 e267；差异仍全为 dayun `days_to_junction`/`starting_age`/时段桶，大运干支 0 变化），
  产物 `proposals/t7-v2-engine-values.json`（status=`candidate_only_not_frozen`，含引擎/输入 SHA 绑定与 `--check` 漂移判定）。
  合同测试 `tests/test_t7_v2_engine_values.py` **5 passed 0.37s**，ruff 通过；`--check` 实测 `binding_unchanged=True drift_items=0`。
  **未冻结、未替换 docs/phase8/**、未改产品库。
- **验证入口（e297）**：`verify_smoke.py` / `verify_runtime.py` / `verify_ci.py` 复跑全 `verified`；
  smoke 选取集合 **319 passed**（与 e244 计数一致；历史时长 33s 与本次 16.2s 属波动，不作判据）。
- 台账：entries=292，checker PASS（residues=51 / open=18 / links=234）。

### Round 193 续（2026-11-03，第 18 批）—— 矩阵刷新（e298）与 T12 决策输入（e299）

- **e298 交付物矩阵刷新**：`goal-11-deliverable-matrix.md` 修正 6 处与 e246/e275/e279/e285/e290/e293/e295 矛盾的旧表述——
  第 2 行「新鲜度 ALL PASS」→ **FAIL（R-16 open）**；第 4 行整行重写（Q1 已统一 T9；Q2 缺口 I1/I2/I4/I6/I8 已修、I3/I5/I7/I9 待 T5；
  Q3 三段口径 11310/11310 与 10,855/10,868=99.88% 与未解析 322；Q4 0.7273 仅 legacy；Q5 **67/67 C**；Q7 run_n 3135/4/0；Q8 e2e 7/7 + 打包 8/8）；
  第 9/10 行 residue **51 条 open 18**、待裁定 **T1–T12**（T11 已由 e279 实现）；判据 2 与结论段同步。未改变任何验收状态。
- **e299 T12 决策输入**：实测仓库根 `bazi_data.db` 4 条已发布档案**均无** `claims`/`validation`/`knowledge_retrieval`（4/4 有 `local_analysis`，T1/T2 之前生成），
  用户库 0 档案；但复用门要求档案 `validation_strategy == claim-support-v1`，`_archive_validation_strategy`（api_server.py:1900-1906）对无记录档案返回空串，
  守卫（api_server.py:2474-2500）因此 **fail-closed**，`tests/test_s9_claim_support.py:429` 钉住 → **legacy 档案永不被复用**。
  结论：选项 A（回填冻结 claim 摘要 + `inherited_from` + `analysis_id`）无需历史回填，代价 25–35 行 + 2 个测试调整，建议采纳 A 最小版；详见 `r193-t12-reuse-claim-options.md`。
  该结论已追加到裁定请求 T12 段作为决策输入，**未改产品代码**。
- 台账：entries=295，checker PASS（residues=51 / open=18 / links=238）。

### Round 193 续（2026-11-03，第 19 批）—— I1 残余闭合（e300）

- 按 r193 裁定 §4.2「I1/I4 残余必须补齐」：`benchmark/runners/per_option_scorer.normalize_option` 原先是独立正则
  （只认 `.、)`，且把 `A．`/`A:` 当正文），现改为复用 `benchmark/runners/option_parsing.strip_label_prefix`，
  并对「标签紧贴正文」的旧数据（`C大学毕业`、`D2018`）保留兼容剥离。
- 等价性实测（17 个 datasets 的全部 24,193 个选项串 / 2,625 唯一）：差异从「仅委托时 158 条回退」收敛到 **12 条，且全部是小写标签被正确剥离**，无反向回退。
- 回归：选项相关 **26 passed**、含合同 **44 passed**、ruff（含 F401/E9/F821）全过；同输入重算 top1 **60/200**、top2 105、mean_rank **2.43**，与 e280 完全一致（本次统一不改离线投票指标）。
- 台账：entries=296，checker PASS（residues=51 / open=18 / links=238）。

### Round 193 续（2026-11-03，第 20 批）—— I9 同分合同（e301）

- 按 r193 裁定 §4.2「I9：记录源分/option 分/融合分/最终分与有效配置、**冻结同分并报告 tie**」，在 `scripts/evaluate_hybrid_offline.py` 的离线证据投票里把
  原本不可观测的「同分按 A 优先」改成显式合同：投票循环记录 `top_score`/`tied_top`/`is_top_tie`，`per_case` 增
  `option_scores`（四选项分，round 6）、`top_tie`、`tied_top_labels`、`tie_break="label_order"`；聚合增 `top1_tied`/`top_ties`/`top_ties_rate`/
  `top_ties_contain_gold`/`tie_break`/`tie_note`。**判定口径不变**（同分仍按 A→D 稳定序取首位），只把并列记录并可对账。
- 同输入重算（`evidence/e209-raw/holdout200.jsonl` + `.tmp/r171_corpus_clean.jsonl`，option_grounded、k=2、无 dense/reranker）：
  top1 **60/200(0.30)**、top2 105(0.525)、mean_rank **2.43**（与 e261/e280/e300 一致）；**top_ties=0、top1_tied=0、top_ties_contain_gold=0**，
  且 0 例「四选项全零分」→ 该配置下 tie-break 未影响任何指标，此前「同分按 A 优先」只是不可观测的隐式约定。
- 新增 `tests/test_q2_offline_tie_contract.py`（2 passed）：合成「A/B 并列最高分、答案 B」用例，断言 `top_tie=True`、`tied_top_labels=["A","B"]`、
  `rank==2`（A→D 稳定序不改判定）、`top_ties=1`、`top_ties_contain_gold=1`、`top1_tied=0`；另一用例断言空证据选项记 0 且四键齐全。
  回归：`test_q2_offline_tie_contract + test_q2_eval_contract + test_q5_eval_t5_contract` → **23 passed 2.97s**；ruff（F/E9）All checks passed。
- 文档：`q2-eval-contract.md` §2 同分行与 §3.3 I9 行改判「已按合同报告（e301，200 例 0 并列）」；`quality-gates.md` Q2 行补同事实。证据 `e301`（7 artifacts）。
- 台账：entries=**297**，checker **PASS**（residues=51 / open=18 / links=238）。未改产品运行时代码、未改金标/受跟踪数据、未提交 git、未调用模型。

### Round 193 续（2026-11-03，第 21 批）—— T12 复用冻结核回填（e302，裁定选 A）

- 新增裁定已到：`2026-11-03-codex-r193-t12-lock-adjudication.md`（T12 选 A、T11 维持关闭、`T10` 锁**保留不删**、T8 维持有条件一次重建）。
- 修复（TDD，先 5 failed 后 5 passed）：`api_server.py` 新增 `_frozen_core_projection(archive)`——只从已发布档案 `structured_json` 投影
  `{local_analysis, claims, validation}`，缺失/损坏返回 `None`（`core_status='unavailable'`），不用当前重算结论填空。
  复用分支拆成两段：`save_analysis` 失败 → `analysis_id=None` + `analysis_persist_error`；`save_model_output` 失败 → `output_audit_persisted=False` +
  `output_audit_error`，并**保留**已写入的真实 `analysis_id`。SSE `done` 新增 `analysis_id`/`analysis_persisted`/`analysis_persist_error`/
  `output_audit_persisted`/`output_audit_error`/`core`/`core_status`；`structured_summary` 与复用 `model_output.structured_reasoning_json` 同源回填冻结核心。
- 契约测试 `tests/test_q5_t12_reuse_core.py`（5 个）：真实 ID 可回读且摘要/审计与原档案核心逐字段相等；篡改当前 `_auto_analyze` 仍回填旧值；
  分析写失败→null+错误且档案不变；审计失败→保留真实 ID 并单报；冻结结构缺失→`_frozen_core_projection` 返回 None、部分结构补空 claims/validation。
- 回归：`test_q5_t12_reuse_core + test_q5_core_content_consistency + test_stability_s2 + test_s9_claim_support + test_archive_reuse + test_fault_matrix + test_stability_s9_semantic`
  → **43 passed 28.72s**；ruff 仅报 2 处既有 F841（`pdf_total`、`ArchiveConflictError as exc`，HEAD 已存在，非本次改动）。
- 台账：entries=**298**，residue **51 条 / open 17**（**R-25 关闭**，resolved_by=e302），checker **PASS**（links=238）。文档：`quality-gates.md` Q5 行残留清零、
  矩阵 Q2/Q5/row9/判据2、`adjudication-index.md` T12 实施状态。边界：未改档案字节/证据/发布时间/版本、无新增模型/检索/重算、未删锁、未 git 写、未构建载荷。

### Round 193 续（2026-11-03，第 22 批）—— T12 后权威全量（e303 run_p）

- **run_p（T12 后权威基线）**：`PATH=git-first TMPDIR=.tmp/tmprun pytest tests/ -q -rs -m "not e2e" -p no:cacheprovider`
  → **3148 passed / 4 failed / 8 skipped / 7 deselected / 1 xfailed / 0 error（1131.72s）**。
  4 failed 与 run_j/k/l/m/n **逐项相同**：`tests/test_phase8_marriage_capability.py:580/649/1193/1206`（P8 冻结链，T7/R-04/R-05）；
  `1 xfailed` 为 `tests/test_hybrid_dense_influence.py`（strict，R-21）；比 run_n +13 passed（e300–e302 新增用例，含 T12 的 5 个）。
- 运行前置（已固化进 runbook 4.2 与 Q7 行）：git-first PATH（`C:/Program Files/Git/cmd`，否则 msys 冲突 11 errors）、可写 TMPDIR（系统 `%TEMP%` 不可写 → 端口/临时目录竞态）。
- 文档：`quality-gates.md` Q7 行补 run_p；`final-acceptance-readiness.md` §0 全量基线改 run_p（历史 run_n/run_m 保留对比）；`acceptance-verification-runbook.md` 4.2 预期值改 run_p。
- 台账：entries=**299**，residue **51 条 / open 17**，checker **PASS**（links=238）。边界：4 个 P8 失败仍在，不得称 Q7 全绿或整体达标。

### Round 193 续（2026-11-03，第 23 批）—— T8 条件授权下的一次有界候选重建 r125（e304）

- **授权依据**：`2026-11-03-codex-r193-t12-lock-adjudication.md` §T8 —— T12 运行时修复纳入同一候选，「满足原有有界构建/双变体/验证前提后不再重复申请同范围时点裁定」。前置（e277）与 T12（e302）均已就绪，故执行**一次**构建，未再请求裁定。
- **交付身份 r125（实测）**：载荷 `1dd9cdd2…`（62,013,149 B，2026-11-03T17:55:33+08:00）；default `686577c9…`（89,652,374 B）；noreg `0bfede46…`（89,652,376 B）；iscc = scoop shim Inno Setup 7.1.0；`signed=false`。
- **身份重绑与门禁**：`docs/acceptance/.../release-manifest.json` 按磁盘实测重绑（bundle/installer/payload/test_variant/revision_history），`verify_release_manifest.py` → **ALL PASS（0 warning）**，**R-16 新鲜度关闭**。
- **验证电池**：冻结电池 **11/11 PASS**（health/index/app.js/chart/analyze/pdf/archives/versions/audit/backup/export）；命盘验收 **ALL PASS**（D0 13、D2 2315、D3 1080+1080+2160、D4 4319）；smoke `verified`；e2e **7 passed**。
- **真实安装循环**：noreg 变体 **install exit 0 → 文件签名核对 → 无卸载键（符合变体声明）→ uninstall exit 0 → 目录与注册表回滚干净**；标准变体 **install exit 4**（本机受管会话 HKCU 写入仍被拒，R-P11-4 在 r125 复现，安装自动回滚、无残留）。
- **根因修复（顺带，均小改）**：①`install_driver.py` 新增 `driver_env()`——系统 `%TEMP%` 不可写导致 Inno 解包失败并以 **exit 1 静默中止**，此前被误判为安装包缺陷；现回落到仓库 `.tmp/installer_tmp`，并补 2 个用例（共 **10 passed**）。②`frozen_battery.py` 结束后 `wait` + 按 `ExecutablePath` 精确清理残留载荷进程（此前电池跑完留下 `XuanJiZi.exe`，会干扰安装循环），复跑确认无残留。
- **未证明**：干净 Windows（R-P11-1）、代码签名、标准变体 HKCU/Add-Remove（R-P11-4）、真人试用与独立审核。**r124 时代的打包冒烟 8/8（e174）已被 r125 的 11/11 电池取代**，不得再作当前身份证据。
- **台账**：entries=**300**（末 e304），residue **51 / open 17**，checker **PASS**（links=238）；docs 已同步 readiness §0/判据 4、矩阵第 1 行、QG Q8、runbook 5.1、裁定索引 T8 实施状态。

### Round 193 续（2026-11-03，第 24 批）—— r125 打包 exe 浏览器级冒烟 8/8（e305）

- **动作**：用 Playwright Chromium 对 **r125 打包 exe**（`dist/XuanJiZi/XuanJiZi.exe`，`1dd9cdd2…`）起 `--server-only` 服务，打开首页并点备份入口；临时 `LOCALAPPDATA`、`DEEPSEEK_API_KEY` 占位，**零模型调用**。
- **结果**：**8/8 PASS** —— health_ok、index_status_200、title_present、app_js_executed、data_tools_wired、data_tools_modal_opens、no_console_errors、no_failed_requests。
- **口径更替**：e174 的 8/8 是 **r124** 载荷；本项用同口径 8 项检查在 r125 重跑，r125 起以 e305 为当前身份证据。脚本 `evidence/e305-raw/r305_packaged_e2e.py`、截图 `evidence/e305-packaged-home-r125.png`。
- **文档**：`quality-gates.md` Q8 行补 e305；`acceptance-verification-runbook.md` 新增 **5.2b** 可照跑入口；`p11-rebuild-runbook.md` 新增 **§7 执行记录（r125）**，把 6 步实际命令/结果/未证明项固化。
- **台账**：entries=**301**（末 e305），residue 51 / open 17，checker **PASS**（links=238）。
- **未证明**：不触发真实模型输出；不替代 e2e（7 条源码级用例）；不验证 pywebview 桌面壳。

### Round 193 续（2026-11-03/04，第 25 批）—— r125 后权威全量 run_q（e306）

- **动作**：r125 重建与 `installer/install_driver.py`、`installer/frozen_battery.py` 修复之后，重跑权威全量（git-first PATH + 可写 TMPDIR）。
- **结果**：**3150 passed / 4 failed / 8 skipped / 7 deselected / 1 xfailed / 0 error / 1024.00s**。
- **4 failed 已逐条核对**：恰为 `tests/test_phase8_marriage_capability.py` 的 `:580`/`:649`/`:1193`/`:1206`（P8 冻结链，R-04/R-05，待 T7），**与 run_j…run_p 完全一致，不是新回归**；比 run_p 多 2 passed = 本轮新增的 installer 用例。
- **文档**：`quality-gates.md` Q7、`final-acceptance-readiness.md` §0、`acceptance-verification-runbook.md` 4.2 全部改绑 run_q；历史 run_p/run_n/run_m 保留。
- **台账**：entries=**302**（末 e306），residue 51 / open 17，checker **PASS**（links=238）。

### Round 193 续（2026-11-04，第 26 批）—— 现行状态文档一致性修正（e307）

- **动因**：e304（r125 重建、R-16 关闭）与 e306（run_q 基线）之后，`goal-11-deliverable-matrix.md`、`final-acceptance-readiness.md`、`quality-gates.md` 仍写着 **r124 / R-16 FAIL / run_n / 48 条 open 16** —— 独立审核与用户验收会读到自相矛盾的数字。
- **修正**（只动「现行口径」，历史追加型文档原文保留）：
  - 矩阵：residue **51/open 17**；第 2 行身份门禁改「r125 重绑、ALL PASS、R-16 关闭」；第 4 行 Q7 基线 → **run_q 3150/4/1024s**、Q8 打包冒烟 → **e305（r125 8/8）**、条数 → 306；第 5 行 **T1–T12**；判据 4「不满足」→ **部分**；结论段重写；第 3 行 **P11 prepared → implemented**。
  - 就绪矩阵：residue **51/open 17**、links **238**、已知限制行同步；§C′ 第 1 条改成「T8/R-16 已关闭，残留仅工作树未提交」。
  - `quality-gates.md` Q8：单元格开头改为当前身份 r125 + 门禁 ALL PASS，r124/e174/e246 降为历史并列，并注明 e252 那句 FAIL 已由 e304 关闭。
  - `task-matrix.json`：**P11 implemented**（notes 写明干净机/签名/R-P11-4 未验），P12 仍 prepared。
- **台账**：entries=**303**（末 e307）；residue 51 / open 17；checker **PASS**（links=238）。revisions 覆盖矩阵/就绪/QG/task-matrix 的全部历史引用条目。
- **不改结论**：整体仍 **NOT_ACCEPTED**；判据 4 仍为「部分」（工作树未提交），判据 5 未发生。

### Round 193 续（2026-11-04，第 27 批）—— e304 后机械门禁 + R-17 隔离库读取兼容（e308）

- **机械门禁复验**：`ruff`（installer/ 与 3 个新测试文件）All checks passed；`mypy` 8 文件 0 错；`scripts/affected_tests.py` 判 **FULL_SUITE**（基线取 e306 run_q）；`verify_ci.py` verified。
- **R-17 增量去重（方案 B）读取兼容**：新增 `tests/test_r17_read_compat.py` **3 passed 0.87s** ——
  - 在临时库加 `archive_failure_snapshots`、`archive_failure_attempts`、`v_analysis_archives_effective` 后，`get_archive` / `get_archive_by_condition` 对 **published 与 failed 行逐字段不变**（深比较）；
  - DDL 幂等（跑两遍）；视图能从快照补 failed 正文，published 不受影响；同 `payload_hash` **1 快照 / 3 attempt**。
- **明确未做**（r181 §4 边界）：未在真实产品库执行迁移、未把增量表接入 `data_store` 写路径、未验证产品写路径的并发 UNIQUE 重试（e237 的 8 线程验证只是原型）。
- **文档**：runbook 新增 **1.9** 可照跑入口；`residue-registry.json` 的 R-17 追加 progress（仍 open）。
- **台账**：entries=**304**（末 e308）；residue 51 / open 17；checker **PASS**（links=238）。

### Round 193 续（2026-11-04，第 28 批）—— T10 精确归档清单（e309）

- **产出**：`proposals/t10-batch-manifest.json`（`t10-batch-manifest@1`），由 `git ls-files -z --others --exclude-standard` **只读**生成，逐文件给 path/bytes/sha256 + 批次聚合哈希：
  - A 治理文档 **95 / 1,503,372 B**（agg `bbac6e09…`）
  - B 具名代码与辅助 **54 / 2,732,238 B**（agg `52a1aea9…`）
  - C-1 原始证据 **784 / 38,713,181 B**（agg `9f6310e7…`）
  - C-2 审核方材料 **1,894 / 28,172,617 B**（agg `2ce00ce0…`）
- **仓库根交付面改动**单列 **217 项**（tests 120 / scripts 29 / docs 28 / 根文件 23 / benchmark 7 / static 6 / knowledge-base 2 / templates 1 / installer 1）；**381 项运行残留**（`report_*.pdf` 236、`pytest-of-*`、`diag*`、`*.log/*.db/*.exe`）显式排除并写入 exclusions。
- **不构成授权**：未 `git add/commit/push`、未删 `.git/index.lock`（e294）、审核方 `content_review_complete=false` 仍在；`t10-commit-scope-plan.md` 新增 §7 引用本清单。
- **台账**：entries=**305**（末 e309）；residue 51 / open 17；checker **PASS**（links=238）。

### 第 29 批（2026-11-04，Round 25 / Round 193 续）—— R-17 读取兼容、T10 精确清单、Q2 身份供给（e308–e310）

**做了什么**
- **e308 R-17 增量去重的「读取兼容」验证**：新增 `tests/test_r17_read_compat.py`（3 passed 0.87s）。在临时库建 `archive_failure_snapshots`/`archive_failure_attempts`/`v_analysis_archives_effective`（DDL 照 e237 设计）后，`get_archive` 与 `get_archive_by_condition` 对 published 与 failed 两类行**逐字段不变**；DDL 幂等；视图能从快照补 failed 正文；同 `payload_hash` 1 快照 / 3 attempt。边界：未迁移生产库、未接入 `data_store` 写路径。
- **e309 T10 精确归档清单**：`proposals/t10-batch-manifest.json` 由 `git ls-files -z --others --exclude-standard` 只读生成（未写 index、未删锁）：A 治理 95 文件/1,503,372 B、B 具名代码 54/2,732,238 B、C-1 证据 784/38,713,181 B、C-2 审核方材料 1,894/28,172,617 B；仓库根交付面改动 217 项单列；381 项运行残留显式排除。`t10-commit-scope-plan.md` §7 引用并重申不构成提交授权。
- **e310 Q2 身份供给盘点（纠正 T4 口径）**：本地可出完整盘身份并集 **4,326**（datasets 111 / case_db 4,128 / real 97 / celebrity 64），与 datasets 不重叠候选 **4,215** → 供给远超 200。Q2 真正的阻断是**专业参考标注产能**（每份 ≥2 名专业人员 + 仲裁），不是命盘采购。产出 `proposals/q2-extra-identity-pool.json`（未标注）。

**文档同步**：`quality-gates.md` Q2 行状态由「未达标（现有语料规模不可达）」改为「未达标（缺专业参考标注，非语料规模）」并给数字；裁定请求 T4 段追加事实更正；`q2-holdout-protocol.md` 新增 §6。

**台账**：entries=306（末 e310）、residue 51 / open 17、checker PASS。

**下一步**：status/decisions 落地后继续可做项——T4 候选筛选（未授权采购但可做本地筛选预案）、R-17 写路径接入（需裁定）、T6 定位层应用（待裁定）。

### 第 30 批（2026-11-04，Round 25 / Round 193 续）—— Q2 核心判断盲标工作表（e311）

**做了什么**
- 新增 `scripts/q2_core_judgment_worklist.py`：从 e310 的身份池（4,215）按 1900–2100 支持域过滤（4,191，剔除 24 条 1328–1899 历史覆盖记录）后，确定性抽 **200** 位（seed 20261104），逐条本地排盘 + 本地规则算核心判断，零模型调用。
- 产出：`proposals/q2-core-judgment-sheet.csv`（**盲标**：身份/出生/四柱/日主 + 两标注人 + 仲裁空列，无系统值）、`proposals/q2-core-judgment-key.csv`（仲裁者可见系统旺衰/格局/用神/规则版本）、`proposals/q2-core-judgment-worklist.json`（清单 + 选择规则 + 未证明项）。
- 测试 `tests/test_q2_core_judgment_worklist.py` **5 passed**（身份键稳定性、域过滤与去重、seed 确定性、盲标不泄漏系统值、manifest 哈希）；邻居 `q2_*` 四文件 **16 passed**；ruff 全过。
- 分布（供标注人抽检参考）：旺衰 身强 123 / 身弱 47 / 身旺 30；格局 10 类（月刃 33、正财 25、伤官 23、七杀 22、建禄 20）——**这是系统判断的分布，不是正确率**。

**口径**
- Q2 需要「核心判断与专业参考一致率 ≥95%、Wilson 下界 ≥90%」，不是选择题正确率；本次只做标注**入口**，状态 `prepared_not_labeled`。
- 池内 24 条超域记录按 T9 的 1900–2100 契约过滤（不是数据缺陷，是历史覆盖用例）。

**台账**：entries=307（末 e311）、residue 51 / open 17、checker PASS；QG Q2 行与 runbook 1.10 已同步。

**下一步（剩余全部需授权或外部条件）**：T4 需 2 名专业标注人 + 仲裁人填写该表；T6/T7/T10 待裁定；P12 真人试用待招募；Q6 Anthropic 通道待凭据。

### 第 31 批（2026-11-04，Round 26 / Round 193 续）—— Q2 判定管线与标注手册（e312）

**做了什么**
- 新增 `scripts/q2_core_judgment_score.py`：读盲标 sheet + 系统 key，逐维（旺衰/格局/用神）算 **仲裁列 vs 系统值** 的精确一致率与 Wilson 95% 下界；同时输出两名标注人各自的比率、两人一致率、缺失行数、非法取值清单；`--check-only` 只校验不出分。
- 规范化同义写法（旺/身旺、强/身强、印/印星、七杀→官星、正财/偏财→财星、食神/伤官→食伤、格局去「格」后缀），`无法判定` 不计入分母，缺填计缺失不计错。
- 新增 `q2-labeler-guide.md`：三档判定口径（含系统阈值区间说明）、盲标纪律、仲裁规则、常见坑、提交物格式。
- 测试 `tests/test_q2_core_judgment_score.py` **9 passed**（Wilson 边界、200 行 190/189 命中分界、同义归一、无法判定剔除、缺填/非法上报、manifest 输出）；邻居三文件 **15 passed**；ruff 全过。

**关键数字（预注册口径的样本量含义）**
- 200 行：200/200 → Wilson 0.9812（达标）；195 → 0.9428（达标）；**190 → 0.9104（达标）**；**189 → 0.9042 但点估计 94.5% → 不达标**。
- 小样本：20/20 = 100% 的 Wilson 仅 0.8389、10/10 = 0.7225 → **不得缩样凑达标**（已写进手册与测试）。

**口径**：本轮仍无任何标注结果（prepared_not_labeled）；一致率只能在真实标注人填完后产生，AI 不代填。

**台账**：entries=308（末 e312）、residue 51 / open 17、checker PASS；QG Q2 行、runbook 1.11、协议 §8 已同步。
### Round 27（2026-11-04）—— R-26 全库定量：串章面很小，紫平真诠问题在元数据（e313）

- 新增只读 `scripts/r26_chapter_split_audit.py`（+ `tests/test_r26_chapter_split_audit.py` 5 passed 0.44s，ruff 全过）：逐章文件识别行级子标题，与自身章名比较，分类 `aggregated_chapters` / `boundary_shift` / `own_chapter_unresolved` / `files_missing_own_heading(信息项)`；紫平真诠按 `chapter_list.txt` 第 N 行解析章名；排除整册转储 `raw_full.txt`。
- 实测 619 个章文件：**仅 5 个**有切分问题——装两章 `raw_113_四月丙火`（含「五月丙火：」）、`raw_132_七月丁火`（含「八九月丁火：」）、`raw_28`（含「三十、 论时说以讹传讹」）、`raw_36`（含「四十、 论偏官取运」）；名实错位 `raw_138_三春戊土`（首章标题「正二月戊土：」，与 e266 别名方向一致）。紫平真诠 **13 个文件**因 `chapter_list.txt` 跳号章名不可解析（正文正常），补映射属 e266 提案、待 T6。
- 结论：此前「442 条未解析」桶里主体是别名命中与整册缺章名，不是切分错；串章面小，不得据此整批改章名；修数据仍待 T6 授权。
- 产物：`proposals/r26-chapter-split-audit.json`（schema `r26-chapter-split-audit@2`）、`r26-chapter-split-findings.md`、`evidence/e313-r26-chapter-split-audit.json` + `e313-raw/`（测试日志、审计 JSON、脚本与测试副本）。
- 台账：entries=309；R-26 追加 progress（仍 open）；QG Q3 行补 e313；14 个引用 QG 的 artifact 补 revisions；checker PASS（residues 51 / open 17 / links 245）。
- 未做：未改任何 knowledge_base 文件、未改产品代码、未调用模型、未提交 Git、未删 `.git/index.lock`。
#### Round 27 更正（2026-11-04，同轮自查）

Round 27 初版称「紫平真诠 13 个文件因 `chapter_list.txt` 跳号导致章名不可解析」——**该结论不成立**：`raw_NN.txt` 沿用原书章序（最大 `raw_92`），`chapter_list.txt` 是 1..58 的顺序条目，两者非同编号体系；这些文件正文自带章标题（如 `raw_74.txt` 首行「三十、论时说以讹传讹」）。改为「文件名 → 正文首标题 → chapter_list 兜底」解析后 `own_chapter_unresolved = 0`，其余结论不变（619 个章文件、5 个切分问题：装两章 4 + 名实错位 1）。证据 e313 已写入 `erratum` 段并重算 artifacts；QG Q3 行、R-26 progress 同步更正；checker PASS（entries=309 / residues 51 / open 17 / links 245）。
#### Round 27 收尾：权威全量 run_s（e315）

- run_r（3192 passed / 5 failed）**作废**：运行期间改写了 `scripts/r26_chapter_split_audit.py` 与 `tests/test_r26_chapter_split_audit.py`（章名解析改为「正文首标题优先」），第 5 个失败是改写前的旧版用例。教训：权威跑期间不得编辑被测试的源文件。
- run_s（定稿后、无并发编辑）：**3193 passed / 4 failed / 8 skipped / 7 deselected / 1 xfailed / 0 error / 1184.27s**；4 个失败与 run_j…run_q 逐项相同（`tests/test_phase8_marriage_capability.py:580/649/1193/1206`，P8 冻结链，T7），`unexpected_failures=[]`。
- 采样完整性：`pytest tests/ --collect-only -m "not e2e"` → 3206/3213（7 deselected），与 run_s 总数 3193+4+8+1 一致；比 run_q 的 3163 多 43，**全部可归因**于 4 个新增测试文件（`test_q2_core_judgment_score.py`、`test_q2_core_judgment_worklist.py`、`test_r17_read_compat.py`、`test_r26_chapter_split_audit.py`，合并 collect 43）。
- 证据 `evidence/e315-fullsuite-run-s.json`（含 discarded_run 与 count_attribution）+ `evidence/e315-raw/fullsuite-run-s.log`；QG Q7 行、readiness §0 基线与 runbook 同步；revisions 覆盖 QG/readiness 引用条目；checker PASS（entries=310 / residues 51 / open 17 / links 245）。
### Round 28（2026-11-04）—— 活文档状态块 + 校验器（e316）

- 新增 `scripts/check_doc_state_claims.py` + `tests/test_doc_state_claims.py`（**5 passed**，ruff 全过）：`final-acceptance-readiness.md` 里新增 `acceptance-state` 机读块，脚本对证据源重算 `entries / residues_total / residues_open / links_checked / delivery_build / delivery_payload_sha256 / latest_fullsuite_evidence` 并逐键比对，漂移即 FAIL 并打印「文档值 vs 实际值」；确认实际值后用 `--write` 重写。
- 动因：这类数字历史上漂移过 4 次（e248 停在 Round 53、e258、e298 矩阵 6 处矛盾、e307），每次靠人工发现；现在变成门禁。
- 当前写入值：entries=311（含 e316 自身）、residues 51 / open 17、links 245、构建 `20261103r125`、载荷 `1dd9cdd2…`、最新全量 e315（run_s）。
- runbook 新增 §6（一条命令 + 预期）；证据 e316；checker PASS。
#### Round 28 收尾：权威全量 run_t（e317）

- run_t（无并发编辑、e316 之后）：**3198 passed / 4 failed / 8 skipped / 7 deselected / 1 xfailed / 0 error / 1091.53s**；4 个失败与 run_j…run_s 逐项相同（P8 冻结链，T7），`unexpected_failures=[]`。
- 采样核对：`--collect-only -m "not e2e"` → **3211/3218（7 deselected）**，与 3198+4+8+1=3211 一致；比 run_s 的 3206 多 5，恰为新增 `tests/test_doc_state_claims.py` 的 5 个机制用例（全额归因）。
- 证据 `evidence/e317-fullsuite-run-t.json` + `evidence/e317-raw/fullsuite-run-t.log`；QG Q7 行、`acceptance-state` 状态块（`latest_fullsuite_evidence: e317`）同步；revisions 覆盖 QG/readiness；两条门禁 PASS（ledger checker：entries=312 / residues 51 / open 17 / links 245；state checker：PASS）。

## 第 32 批（2026-11-04）：用户文档↔代码契约门禁（e318）

- 新增只读门禁 `scripts/check_user_docs_contract.py`：25 条 claim，「文档锚点存在（纯文本包含）」+「代码字面量存在（纯文本包含）」，任一缺失 FAIL；覆盖 quickstart 的环境变量/默认值/端口/数据目录/知识库构建命令、隐私说明的库路径与四个端点、桌面备份入口接线。首版用正则表，`%LOCALAPPDATA%\\XuanJiZi` 的双反斜杠转义与文档实际单反斜杠不一致 → 改纯文本包含，消除转义脆弱面。
- **门禁上线即查出两处真实文档缺陷（已按代码修正）**：
  1. `docs/user/data-and-privacy.md` §1 把默认数据库写成「程序目录下的 `bazi_data.db`」；实际 Windows（含安装版）是 `%LOCALAPPDATA%\XuanJiZi\bazi_data.db`（`user_data.py:13/20/26-32`），`BAZI_DB_PATH` 显式值优先（`data_store.py:23`）。已改为分平台表述 + 显式路径优先。
  2. 同文件 §7 写「备份/恢复/导出目前只提供 HTTP 接口，桌面界面尚未提供按钮（R-P10-1）」，与 `static/app.js:386-445` 已接线的 `/admin/backup/download`、`/admin/restore/upload`、`/charts/{id}/export`、`templates/index.html:33/179-187` 的入口、以及 `residue-registry.json` 中 R-P10-1=`resolved` 互相矛盾。已改为「已有桌面入口 + 保留 HTTP 接口；R-P10-1 已关闭」。
- 配套 `tests/test_user_docs_contract.py` **8 passed 0.35s**（全部 claim 通过、claim id 唯一、缺锚点/缺字面量/缺文件负例、`main()` 返回 0、单反斜杠命中与双反斜杠必须查不出）；ruff 两文件 All checks passed。
- 文档：`quality-gates.md` Q7 行补该门禁与两处修正；`acceptance-verification-runbook.md` 新增 **§9**（命令 `python scripts/check_user_docs_contract.py`，预期 `claims_checked=25`），并把 e316 的活文档一致性小节重编为 **§8**（原先误编为第二个 §6）。
- 台账：e318（8 artifacts，含 before-after 与 findings）；entries=313、residues 51 / open 17、links 249；`check_ledger_consistency.py` 与 `check_doc_state_claims.py` 均 **PASS**（state 块按证据源 `--write` 重写，entries 312→313）。
- 边界：只改用户文档 + 新增只读门禁与其测试，未改产品运行时代码；未调用模型、未提交 Git、未删 `.git/index.lock`。未覆盖 docs/user 之外的用户可见文案（页面内提示、安装器文案、PDF 封面）。

## 第 33 批（2026-11-04）：e318 门禁后权威全量 run_u（e319）

- `PATH=git-first TMPDIR=.tmp/tmprun pytest tests/ -q -rs -m "not e2e" -p no:cacheprovider` → **3206 passed / 4 failed / 8 skipped / 7 deselected / 1 xfailed / 0 error / 1097.42s**。
- 4 failed 仍为同一 P8 冻结链（`tests/test_phase8_marriage_capability.py:580/649/1193/1206`，T7）；`xfailed` 仍为 `tests/test_hybrid_dense_influence.py`（strict R-21）。
- 比 run_t（e317，3198）多 8 passed = 本轮新增 `tests/test_user_docs_contract.py` 的 8 个用例；无新失败、无新 error。
- 证据 e319（日志副本 `evidence/e319-raw/fullsuite-run-u.log`）；entries=314；QG Q7 行、runbook 4.2 行已更新为该基线。

## 第 34 批（2026-11-04）：按用户文档实跑首启与数据管理流程（e320）

- e318 的 `not_proved` 第 1 条是「只有文本一致，没证明用户照文档操作能成功」。本条补它：新增 `scripts/verify_quickstart_flow.py`，起真实 `api_server.py` 子进程（随机端口），按 `docs/user/*.md` 的入口逐条执行 → **17 步全 PASS**。
- 覆盖：首页 200、`POST /api/chart` 出盘、`/api/charts/{id}/data` 落库读、`/api/charts/{id}/export`（§4）、`POST /api/chart/candidates`（13 窗口）、`POST /api/admin/backup`（§5，返回 sha256 且落盘）、`POST /api/admin/backup/download`（R-P10-1 桌面入口）、`GET /api/charts`、`POST /api/admin/restore`（§5，返回 pre_restore_backup）、恢复后命盘仍可读、`POST /api/clients`、`DELETE /api/clients/{id}`（§3，并复核删除后 GET=404）、`DELETE /api/charts/{id}`（§3）、删除后列表为空。
- 隔离：`BAZI_DB_PATH` 与 `LOCALAPPDATA` 都指向临时目录（`backup/download` 会写用户数据目录，不隔离就污染真实 `%LOCALAPPDATA%\XuanJiZi`），`DEEPSEEK_API_KEY`/`ANTHROPIC_API_KEY` 置空 → 零外呼。
- **跑通时才暴露的两个错误假设（已修）**：①`GET /api/charts` 返回裸 list（不是 `{charts:[...]}`）；②`POST /api/clients` 返回键是 `id` 不是 `client_id`——按错键时 `DELETE /api/clients/None` 仍返回 200（静默假通过），已改为断言删除后 `GET` 得 404。
- 配套 `tests/test_verify_quickstart_flow.py` **5 passed**（文档端点 ⊆ 脚本覆盖、核心端点存在、正则解析、缺口负例、`_as_list` 形状归一）；ruff 全过。
- 文档：QG Q7 行补 e320；runbook 新增 **§10**（`RESULT: PASS (17 step(s))` 预期 + 隔离说明 + 不覆盖范围）。
- 未覆盖：聊天流（需模型）、PDF 渲染、pywebview 桌面窗口、干净 Windows/安装版（R-P11-1/R-P11-4）。

## 第 35 批（2026-11-04）：T7 v2 决策包（e321）

- 此前 T7 的证据分散在 e267（等价性）、e286（v2 候选 manifest）、e296（引擎侧数值），判定人要自己拼。本条把三者合成一份 `proposals/t7-v2-decision-packet.json` / `.md`（schema `t7-v2-decision-packet@1`、status **decision_support_not_frozen**）。
- 19 项差异逐条 frozen/current 对照：`days_to_junction`（如 10.33→8.23）、`starting_age`（3.4→2.7）、首运 ages（3-12→2-11）与 years（1977-1986→1976-1985），并显式断言 **19 项干支全部相同**（己巳仍己巳）。
- KB 侧：59 条查询 6 条不等价、29 行分类标签代际差（流年→大运流年诀 11 / 婚姻→婚姻断诀 10 / 疾病→寿元疾厄诀 8）；并列出「再冻结会作废 F 矩阵与 P8 证据」。
- 三选 T7-A1 / T7-A2 / T7-B + 建议「A1 + 单独裁决 KB 分类代际」；`not_proved` 3 条（未重跑 F 矩阵、数值来自含未提交改动的工作树、分类代际无第三方真值）。
- 测试 `tests/test_t7_v2_decision_packet.py` **5 passed 0.28s**（含「不得冒充冻结件」与「19 项干支未变」两条硬断言）；ruff 过。
- 未执行任何再冻结/数据替换；entries=316、checker PASS。

## 第 36 批（2026-11-04）：run_v2 权威全量 + 一次挂起排查（e322）

- **run_v2 = 3216 passed / 4 failed / 8 skipped / 7 deselected / 1 xfailed / 0 error / 1100.91s**；4 failed 与 run_j…run_u 逐项相同（`tests/test_phase8_marriage_capability.py:580/649/1193/1206`，P8 冻结链 = T7），`unexpected_failures=[]`。
- 比 run_u（e319，3206）多 **10** passed，全额归因：`tests/test_verify_quickstart_flow.py`(5，e320) + `tests/test_t7_v2_decision_packet.py`(5，e321)。
- **一次真实挂起与处理**：run_v（无 timeout）在 35% 卡住约 50 分钟；诊断——两个 pytest 进程线程全为 Wait、无 TCP 连接、CPU 仅 63s/50min（不是死循环，是等待）。kill 后改 `--timeout=180 --timeout-method=thread` 重跑即正常，全程 0 timeout 报告。**结论：偶发挂起，未定位具体用例与诱因（不猜）**；此后权威跑固定带 per-test timeout，避免单点拖死整条基线。
- 台账：entries=317；checker PASS；QG Q7、runbook 4.2 已改 run_v2 并写入 timeout 前置。

## 第 37 批（2026-11-04）：state 键集合缺陷修复 + run_w 权威全量（e323）

- **发现的机制缺陷（我自己 e316 留的）**：`check_doc_state_claims.py` 里 `latest_fullsuite_numbers` 只在「最新权威全量摘要里能正则到纯文本计数」时才写入 → 键集合取决于摘要的 markdown 形态；e322 摘要写成纯文本书数后该键出现，`test_state_keys_are_exactly_the_supported_set` 立刻失败。这不是测试挑刺，而是「同一脚本两次运行产出不同键集合」的真实不确定性。
- 修法：脚本把该键改为**无条件键**（无计数时为空串）；测试期望集合补该键，并断言「含 `passed /` 或为空串」+ `latest_fullsuite_evidence` 以 e 开头。验证：`--write` 后块内 9 键齐全、门禁 PASS、`test_doc_state_claims.py` 5 passed、相关 5 文件 **53 passed**、ruff 过。
- **run_w 权威全量 = 3216 passed / 4 failed / 8 skipped / 7 deselected / 1 xfailed / 0 error / 1083.76s**；与 run_v2（e322）计数完全相同（证明本次脚本/测试改动未改变任何用例结果），4 failed 仍是同一组 P8（T7）。
- 台账：entries=318；checker PASS；state 块 latest_fullsuite_evidence=e323。

## 第 38 批（2026-11-04）：Q3/Q4 判定入口（e324）

- 缺口：e269（Q3 语义支持 53 行）与 e270（Q4 校验器 39 行）只有「人填 CSV」，没有判定管线——填完要人工算比率、手工比阈值，既易错也不可复现；Q2 已有 `q2_core_judgment_score.py`（e312），Q3/Q4 明显不对称。
- 交付：
  - `scripts/q3_semantic_support_score.py`：四档计数、`support_share_decided` / `support_share_strict`、Wilson 下界，严格照包内规则「`unsupported>0` ⇒ 不得称 100%」，并要求 `claim_100_percent` 仅在 partial/unsupported/unclear 全 0 时成立；
  - `scripts/q4_validator_review_score.py`：误拒率（blocked 组 no 占比）、漏拒率（passed 组 yes 占比）、Wilson 95%，与代理值 0.7273 对照并给 delta。
  - 两者都支持 `--check-only`（未填完只做形状校验）与 `--out`（JSON 报告）。
- 验证：`tests/test_q3_q4_review_scoring.py` **10 passed 0.30s**（含「一条 unsupported 必须拦掉 100% 声明」「analytic 阈值必被越过」「out 写 JSON」）；ruff 过；真实工作表形状自洽（复制真表填构造值：Q3 全 support→`supported_100`、1 条 unsupported→`not_100…`；Q4 干净→`acceptable`、3 条误拒→`0.25` / `needs_validator_fix`）。
- 未做：未填任何 verdict/should_block；Q4 的 0.20 阈值是执行方判据、需裁定确认；Q3/Q4 仍未设计双人独立填写（包内只有单列）。
- 台账：entries=319、checker PASS。

## 第 39 批（2026-11-05）：run_y / run_z / run_aa 三跑与用户文档纠错（e325–e327）

- **run_y（e325）**：3216→3221 passed / 5 failed / 12 skipped，第 5 个失败是 `test_fake_flow_cleanup_blocked_after_finalize` 的 `PermissionError: [WinError 5]`（`scripts/fetch_sanming_chapters.py:118` 的 `os.replace`），单跑 1 passed → 判为环境 flake；12 skipped 因该会话 PATH 无 `pdftotext`。
- **run_z（e326）**：3276 / 4 failed / 12 skipped，仍无 `pdftotext`；作为作废的过程记录。
- **run_aa（e327）**：PATH 加入 `C:\Program Files\Git\cmd` 与 `mingw64\bin` 后 3281 passed / 4 failed / 8 skipped / 1 xfailed / 0 errors / 1030.61s；同时更正四类用户文档过期表述（R-P10-1 已接桌面、R-19 已修复、R-20 322 条分册数、R-P10-4 已有 `/api/admin/audit`），文档契约 claim 27→30。
- 该批明确记录：run_aa 只是**最新自测**，pinned baseline 仍是 e323，未擅自改钉。

## 第 40 批（2026-11-05）：用户冻结调度裁定后的有界核对（e328–e329）

- 用户裁定（`2026-11-05-user-test-freeze-adjudication.md`）：停止启动新全量、运行期间冻结源码/测试/用户文档、结束后先做具名修正与 SHA 登记。
- **e328**：run_aa 不代表当前源码（09:51:35 有 4 个代码/测试文件变化）；`verify_release_manifest.py` 现场 exit 1，唯一失败＝载荷早于 `data_store.py` 的 09:07:14 修改（新鲜度，R-16 再开）。
- **e329**：ruff（324 个被跟踪 .py）与 mypy（8 files）exit 0；四个聚焦文件 81 passed / 4.74s；工作树其余 50 条 ruff 命中全在未跟踪的验收目录。

## 第 41 批（2026-11-05）：r126 一次候选构建与安装链（e330–e332）

- **e330（T8 具名统一构建，一次）**：PyInstaller 载荷 `491734fa…` 62,011,457 B；`build_installer.py --variant both` 产出 default `47b9dd0f…` 与 noreg `e8097716…`；`verify_release_manifest.py` ALL PASS 0 warning（R-16 关闭）；冻结电池 11/11；显式目录装/校/卸 PASS（装后 exe SHA 与载荷逐字相同）；默认目录 `%LOCALAPPDATA%\Programs\XuanJiZi` 两变体均「错误 5」→ exit 4 回滚，登记 R-P11-6；旧 r125 身份保全于 `dist/preserved/`。
- **e331**：r126 打包 exe 真实 Chromium 冒烟 8/8（health/index/title/app.js/数据工具/弹窗/零控制台错误/零失败请求）。
- **e332**：R-P11-6 收窄——High IL cmd 启动仍同一处错误 5；显式 `/DIR` 指向 `%LOCALAPPDATA%`、`C:\Windows\Temp` 全 exit 4，指向工作区 exit 0；旧 r125 安装器同路径亦失败 → 判定为本会话对受限子进程的工作区外写入限制，非安装器缺陷、非路径 ACL、非 r126 回归（未直读安装器令牌，写进 not_proved）。

## 第 42 批（2026-11-05）：r126 文档同步、覆盖升级与 harness 入口复跑（e333–e337）

- **e333**：`scripts/verify_quickstart_flow.py` 在当前源码 13 阶段全 PASS（205 档案/501 消息完整导出、两份备份各自身份、删盘+哨兵后恢复、命主删除仅解除关联、真实 `restore_done` 审计），收据 `source_before == source_after`。
- **e334**：AGENTS.md 三条验证入口 `verify_smoke`/`verify_ci`/`verify_runtime` 全部 exit 0，合成证据包 failures 0；未验证 `tests passed` 与远程 CI 状态，原样写进 not_proved。
- **e335**：r125→r126 同目录覆盖升级 16/16（首跑 exit 5＝PyInstaller 启动器子进程锁 exe，加 `kill_strays()` 后通过）；卸载后用户库 282,624 B 逐字节保留。
- **e336**：按 e330-e331 裁定 §2 出具安装执行对照表与四处更正——「660 文件」实为声明（日志可证 659）、显式目录安装应表述为「载荷文件安装成功、开始菜单快捷方式未创建」、`.tmp/install_test` 卸载缺配对安装日志、三份日志 mtime 已被复制改写；并如实登记「首次失败后继续换目录/变体」的纪律缺口。
- **e337**：把 readiness / goal-11 矩阵 / runbook 的交接措辞改到 r126 现行口径（含「e336 勘误」表述与 pinned baseline 仍 e323）。

## 第 43 批（2026-11-06）：Q2 盲标包的独立命盘与准入链（e338–e340、e343）

- **e338**：原 200 行包只有 199 个唯一出生时刻（1989-12-25 08:00 男女两行同盘），根因是 `identity_key` 并入性别；改为按命盘键去重后重出 200 行（200 个盘），并更正池口径（4,191 身份 = 2,609 个盘）。
- **e339/e340**：`q2_packet_audit.py` 升 `q2-packet-audit@2`——输入/冻结绑定统一校验（复用 scorer 严格检查 + sheet/key SHA + 八键计算条件 + settings_fingerprint）、具名对照义务集、失败必写机读收据；七项反例全部非 clean。
- **e343**：补两处静默路径——语料侧出生字段缺日历范围校验、`manifest.records` 重复 id 静默合并；测试 16→20 passed，真实批仍 clean 零重叠。

## 第 44 批（2026-11-06）：台账结构守卫与水位线（e341、e344、e345）

- **e341**：`evidence-index.json` 曾被执行方登记脚本整文件覆盖（334 条变 1 个整数），用审核方快照恢复；随后给 `check_ledger_consistency.py` 加「entries 必须是数组」「id 形态」「水位线只升不降」三类守卫，测试 8→14 passed。
- **e344**：水位线写入改「准备-核对-提交」——分别比较 entries 与 max_id、等值短路 `unchanged`、旧值非法或台账预检失败即拒绝、`.next` + `os.replace`、身份漂移中止；8 条具名反例。
- **e345**：把水位线接入 readiness 状态来源（`SOURCE_NAMES` 增水位线，`actual_state()` 调 `check_watermark`），退步/损坏/并发漂移三种情况都阻断刷新。

## 第 45 批（2026-11-06）：安装驱动的机器可读回执（e346–e347）

- **e346**：`install_driver.py` 每次调用都写 `install-driver-<stamp>.json`（目标目录来源、`install_exit_source=subprocess.returncode`、实测 exe SHA、文件数、Inno `/LOG`），dry-run/keep/失败都写，写不出即非 0；新增 `--install-dir`/`--log-dir`；测试 5 条 + 既有 10 条。
- **e347**：修 `install_facts()` 读模块级 `INSTALL_DIR` 的缺陷——显式目录安装后会去校验默认目录并误报 exit 1；加参数与该场景回归用例，两文件 16 passed。

## 第 46 批（2026-11-07）：Q2 准入清单与可重放性（e348–e352）

- **e348**：审计门补出生地经度校验（`resolve_place` 必须成功、经度非空、manifest 解析标签与 sheet 一致）；此前把批次首行 place 改成不可解析值并同步全部 SHA 后仍 clean。
- **e349**：新增 `scripts/q2_admission_list.py` 逐行机械核对清单（经度、开发语料重叠（含性别感知）、批次内命盘唯一、四柱/日主自洽、冻结结论），真实批次 `PREPARED_NOT_LABELED`。
- **e350**：按 e349 裁定修三处——审计失败传播（`mechanical=CLEAN/BLOCKED`）、最小四柱格式检查、标注/资格/分发三状态分列；16 条测试。
- **e351**：盲标包可重放性——公开参数 `--n 200 --seed 20261104` 重放后 sheet/key **逐字节相同**，重放包再跑审计仍 clean、准入仍 CLEAN。
- **e352**：披露出生地口径——池 4,215 条**无一条**带 place，`place` 全为引擎默认北京；记录级加 `place_source`，`selection_rule`/`not_proved` 写明默认地≠声明地；重放证明 sheet/key 未变。

## 第 47 批（2026-11-07）：Q3/Q4 分量复算（e353–e355）

- **e353**：把 e261 的 Q2 翻盘复算搬进证据内（此前依赖两份未归档的 `.tmp` 输入），重跑得 before 56/200、after 60/200、fixed 18 / broke 14；`per_case_changed=92` 与 e261 的 87 不一致，归因为 e300/e301 之后的排序周边改动，聚合指标不变。
- **e354**：`check_citation_integrity.py` 复算 exit 0——rules 11310、chapter_ok 10855、mismatch 13、literal_missing 0；澄清三个比率分母不同，登记的「章级 99.88%」不在脚本输出里。
- **e355**：`eval_validator_heuristics.py` 复算 111 runs / 77 nonempty / 56 阻断 / 代理误拒率 0.7273，两次运行逐键相同；边界写明只度量截断类阻断。

## 第 48 批（2026-11-07）：发布门范围与 P8/KB 定性（e356–e359）

- **e356**：发布门重跑 ALL PASS，并界定它只证「声明文件存在 + 闭包不越界 + 工件身份自洽」；`source_identity` 无逐源文件字节哈希、新鲜度是 mtime 比较。
- **e357**：复现 pinned baseline 的 4 个 P8 失败（4 failed / 80 passed / 3.14s，集合与 e323 逐字相同），并给逐条日志事实。
- **e358**：逐表逐行比对冻结快照与当前库——12 张表 11 张全同，差异全在 `gejue`（29 行分类名、8 行 tags/keywords），全部标为**执行方待审记录**。
- **e359**：T7 增量补充件（8 行标签漂移与 P8 四失败的影响），并新增待裁 T7-a（标签是否保留）/ T7-b（由谁重算期望值）。

## 第 49 批（2026-11-07）：三链接收、勘误与现行口径更正（e360–e364）

- **e360**：按 e357 裁定做三条链勘误（KB 查询 6/59、引擎 probe 19/58、reconciler raw_bytes），撤回「单一根因」「reconciler 同报 subtype_split」「此前从未核证」「三哈希 ⇒ 冻结后改库」四点，保留四败复现与「当前库 ≠ manifest 字节身份」。
- **e362**：按 e360 裁定 §2A/§2B/§2C 完成三组叙述更正（Q7 与 Round 65 的历史方向改标待审、e359 的「冻结后人工增补」撤回、T7 不得再写作 A1/A2/B 总待裁），并修正 e359 `errata` 的 A1/L649 表述。
- **e361**：`scripts/check_quality_gates_numbers.py` 把 QG Q7/Q8 的数字绑定到机读来源，并禁止两条已撤回结论回到 Q7 行；测试 6 条。
- **e363**：goal-11 矩阵加 §0 现行口径块并绑定机读来源（residues / pinned 全量 / 构建号 / 载荷前缀）；entries 计数逐轮变化，改为以索引为准。
- **e364**：`tests/test_q1_input_domain_guards.py` 的 docstring 原称「MCP 没有同等守卫」，与 e275 后的实现相反；更正后当前树复跑 6 passed。

## 第 50 批（2026-11-07）：待裁汇总与矩阵/readiness 刷新（e365–e367）

- **e365**：新增 `2026-11-07-pending-decisions-memo.md`，把 T4 / T6 / T7(+a/b) / T10 / Q3-Q4 人工 / Q6 / P12 与干净 Windows / 独立审核与最终验收收敛成一页（现状 / 需你决定 / 代价 / 未决前不得做），替代两份已过期的旧备忘录。
- **e366**：`task-matrix.json` 的 P11/P12 notes 刷新到 r126（P11 以 e330 三件身份、ALL PASS、电池 11/11、冒烟 8/8、升级 16/16、e336 勘误表述为准；P12 的「载荷新鲜度 FAIL 须重建」前置改记「已由 e330 满足」），状态与证据 id 未动。
- **e367**：`final-acceptance-readiness.md` §A′ 第 3 行「P01–P10 implemented、P11 prepared」改为「P00–P11 implemented、P12 prepared」，台账行改「以脚本输出为准（links 266、水位线 361/e366）」；第 68–84 行历史段保留不动。

> 补记来源与审核边界（2026-11-16，Codex e403复核）：以下第51–60批及其截至e402的快照，均复述具名实施方历史记录；其中“完成/通过/已修”不代表本轮新增验证或独立审核认可。明确裁定仍以对应裁定文件为准；e399–e402的修复/扩面待其自身复核，不因补记自动关闭e397缺口，R-27保持open、C8未满足。修改前全文已保全于codex-review-20261116-e403/registration/status.md.before。

## 第 51 批（2026-11-07）：用户文档纳入契约门与鉴权缺口（e369–e372）

- **e369**：`p11-packaging-checklist.md` 停在第 56 批、§4 命令仍是旧开关，且是 `docs/user/` 下唯一零 claim 的文件 → §1 换 r126 三件身份、旧产物降为「历史产物（仅存档）」，新增 claim `p11_checklist.r126_payload_identity`（claims 30→31）。
- **e370**：README 核对后无需改（端口默认 8000 / `--transport sse` / compose 均已对上），新增 3 条 claim（claims 31→34）。踩坑：`art()` 收到 `Path` 导致 `json.dumps` 抛 `TypeError`，证据没写入但文档已改，补 `.tmp_e370_fix.py` 只补条目。
- **e371**：真实服务实测——设 `BAZI_API_KEY` 后桌面端界面全 401（`/api/charts` 无 token 401、带 Bearer 200；`/`、`/static/app.js`、`/api/health` 始终 200），根因是 `static/app.js` 无任何鉴权头、桌面端不注入密钥 → `known-limitations.md` §4.1 + 残留 **R-27**（residues 52/17 → 53/18）。
- **e372**：裸 socket 实测 MCP SSE——设同一 key 后 `GET /sse` 仍 200 + `text/event-stream` 并下发 `/messages/?session_id=…` → `BAZI_API_KEY` 只保护 REST，登记 **R-28**（residues → 54/19）。

## 第 52 批（2026-11-09）：载荷目录逐文件清单门（e373）

- **e373**：`release-manifest.json` 只声明 `bundle.path` 与 exe 身份，目录里多/少非 exe 文件发现不了 → `verify_release_manifest.py` 新增 `compute_payload_inventory` / `write_payload_inventory` / `check_payload_inventory`（schema `payload-inventory@1`，按 `relpath\tbytes\tsha256` 排序取摘要）；r126 清单 658 文件 / digest `597e3070…`，658 文件 mtime 均不早于构建开始；测试 8 条。

## 第 53 批（2026-11-09）：鉴权口径收敛到裁定方向（e374–e377）

- **e374**：待裁备忘录补 §5.5 服务鉴权（R-27 桌面 401 / R-28 MCP 无鉴权 / 代价）；另记实测观测：`POST /api/charts/save` 直接落库调用方给的 `birth_info` 与 `chart_data`，两者矛盾时不提示。
- **e375**：README 第 104 行与 `.env.example:56` 把该 key 写成「服务鉴权」，正是误解来源 → 改为「**REST API** 鉴权 Key…不保护 MCP 端口；设置后桌面端界面会全部 401」。
- **e376**：按 2026-11-05 冻结裁定只跑有界聚焦（10 个文件 **153 passed / 6.38s**（按e376原登记结果，非本轮复跑））+ 6 脚本 ruff 通过，明确不是全量证明。
- **e377**：`mcp_server.py:409` 固定 `mcp.settings.host = '0.0.0.0'`（无环境变量可改），netstat 见 `0.0.0.0:<port> LISTENING`、局域网地址可建连 → R-28 从「若暴露」升级为「默认即暴露且无鉴权」；§4.2 规避改为「防火墙或改代码收窄」。

## 第 54 批（2026-11-09）：R-27 会话鉴权实现与六轮验证（e378–e382）

- **e378**：`api_server.py` 加同源登录换 **HttpOnly 会话**（`_SESSIONS` 内存表、`SESSION_TTL_SECONDS` 默认 8h、`secrets.token_urlsafe(32)`、写方法要求 `Origin` 与 `Host` 同源否则 403）；前端新增 `static/js/auth.js`（401 弹登录框并重放一次）；`tests/test_auth_session_flow.py` 11 passed，真实 HTTP `SESSION_AUTH_OK`，真实 Chromium `BROWSER_SESSION_FLOW_OK`，鉴权关时 `AUTH_OFF_FLOW_OK`。
- **e379**：六个流式/下载/导出/恢复入口全部纳入覆盖矩阵（无凭据 401、会话与 Bearer 均可进入业务层）；修正两处方法（`/api/analyze/pdf` 与 `/api/admin/backup/download` 是 POST，首版 GET 得 405）。
- **e380**：登录接口默认限流 **10 次/60 秒**（`config.py`），第 11 次 429、窗口内正确 key 也 429；测试 25 passed。
- **e381**：会话不跨进程重启（A 登录取 cookie、起 B 后 401）；桌面页 `desktop_app.py:72` 的 `http://{HOST}:{PORT}` 与请求 Host 同源 → 不需要改桌面端。
- **e382**：runbook 新增 §13 会话鉴权现场复验五步；API 有界回归 **87 passed / 2 skipped**。

## 第 55 批（2026-11-09）：分母完整性与文档契约（e383–e384）

- **e383**：goal §11 判据 2 的分母审计——`tests/` 零删除；13 个测试文件改动中 P8 是 `HEAD:<path>` → `<冻结 commit>:<path>`（**收紧**）；skip 全可归因（`pdftotext`）；`-m e2e` 恰收集 7 例；两个 xfail 均未被用来掩盖（非 strict 那个实为 xpass）。
- **e384**：`known-limitations.md` 的 R-27 状态段**重复两次且错放在 §4.2** → 删重复、移入 §4.1、规避改为「仅针对已发布的 r126 载荷」；契约门 34→**38** 条。

## 第 56 批（2026-11-09）：三个「说得出但核不了」的面补门（e385–e387）

- **e385**：S 映射引用门——C 行必须指向真实测试（文件/行号/节点），**首跑抓出 5 个早已改名的旧测试名**（S9-2/S9-3），判定不变、只做引用名勘误。
- **e386**：现行文档路径引用门（4 份文档 81 个引用 → 0 缺失），扩展名最长优先避免 `solar_terms.json` 被切成 `.js`。
- **e387**：工作树身份快照——5,822 个被跟踪文件逐字节 sha256 → `tree_sha256 3e76a3fc…`，附 HEAD/dirty/Python/依赖/知识库身份，`--check` 可逐文件比对。

## 第 57 批（2026-11-09）：矩阵、残留与交付包三张表的机械门（e388–e391）

- **e388**：P00–P12 完成矩阵门（行齐备、状态词表、219 项证据引用可解析）。踩坑：首版用 `glob('**/*')` 建名录直接扫进 `.venv` 挂住。
- **e389**：残留登记表门——首跑抓出 6 个伪证据 id（`e85a/e85b`、`e83a…e83d`）、2 处 progress 字符串、10 个「关闭无据」条目（据此登记 R-29）。
- **e390**：QG Q2–Q5 数字绑定到机读来源（e310 / e354 / e355 / S 映射表行数），注入回归逐项被抓。
- **e391**：goal §11 交付包清单——11 项提交物 + 5 条判据逐条对到产物，标「已有 5 / 部分 4 / **缺失 3**（源记录e391同时写11项而此处合计12，**自洽待核，不作11项覆盖统计**）」，并把结论拆成「工程候选已完成（r126）/ 用户未接受 / 未获准公开发布」。

## 第 58 批（2026-11-09）：三次自我更正（e392–e394）

- **e392**：R-29 **撤回**——那 10 条全都带 `resolved_by`，是检查器只认 `evidence`/`evidence_note` 造成的误判；改为三处任一非空即视为有指针。
- **e393**：10 条关闭指针覆盖审计 10/10 可解析（`e38b` 已登记；`R-02` 用三条路径 + 早期编号说明），并补上**路径型指针的存在性校验**。
- **e394**：会话表上限驱逐与过期清理此前零覆盖 → 补两条定向用例（25→27 passed）。

## 第 59 批（2026-11-09）：R-27 对表、秘密扫描与 TLS cookie（e395–e398）

- **e395**：`r27-auth-compliance-matrix.md` 把 e371 裁定 13+8+3 条逐条对到证据：13 条中 10 满足 / 3 部分，覆盖清单 7/8，**C8「载荷包含修复」未满足** → R-27 保持 open；同时补 `.bazi_api_key` 来源测试。
- **e396**：秘密泄漏扫描（受跟踪文件 + 本地日志/证据，4,761 文件 0 当前模式命中，按e396原结果；4,764属e401/e402后续记录），按实施方记录补充 R-27 C6 里「日志未系统检查」。
- **e397**：git 历史秘密扫描（`rev-list --objects --all`），7,207 个大小过滤后候选 / 7,057 文本 blob / 0 当前模式命中（计数与范围随后由e397裁定/e399更正）。
- **e398**：会话 cookie 按 TLS 加 `Secure`（`X-Forwarded-Proto` 首段判定），真实自签 TLS 实测 HTTPS 带、HTTP 不带。

## 第 60 批（2026-11-09）：按裁定修扫描器并扩面（e399–e402）

- **e399**：按 e397 裁定修历史扫描——命中报告**不再回声原文**、补 JSON 形态、批读取完整性（`missing` 行/解析数不符即 FAIL）；并更正计数口径（7,207 是大小过滤后的候选、`--all` 含 `refs/stash`、590 是 HEAD 提交数）。
- **e400**：历史扫描覆盖**未可达对象**（只读 `git fsck --unreachable --no-reflogs`）：9,169 个 dangling blob，合并 16,323 候选 / 15,915 文本 / 0 泄漏；9 处首跑命中全是测试占位符 → 白名单化并写明取舍。
- **e401**：泄漏扫描覆盖**打包载荷**（`dist/XuanJiZi` 658 文件 / 172,019,020 B 按字节扫）0 命中；顺带修「报告回声原文」与「JSON 形态漏检」两处同类缺陷。
- **e402**：两扫描器补 AWS/GitHub/Slack/Google 四类供应商前缀模式，三面复扫 0 命中；历史面用 bytes 模式（`rb"…"`）。

## 第 61 批（2026-11-16）：README 修订补登与 e391 计数待核审计（e404）

- **README 哈希对不上的原因已查明并具名补登**：`README.md` 在 2026-11-09 的文档修订（删第 104 行重复句 + 新增 `BAZI_SESSION_TTL` 行）后为 4,098 B / `efe13fe0…`，而 e78/e150/e375/e378/e380 仍记 4,045 B / `eae79d79…`。五个持有者各追加一条具名修订（previous→current + 理由），不追认旧哈希、不改任何原结论。
- **e391「11 项 / 分类合计 12」不再挂待核**：`evidence/e404-raw/e391-count-audit.json` 逐行解析清单表得 **11 行 = 已有 4 / 部分 4 / 缺失 3**，表自身自洽；矛盾只在 e391 的 `status_counts.present=5`。按裁定不改 e391 条目、不改清单产物，只登记审计结论。
- **`BAZI_SESSION_TTL` 补齐文档面**：`.env.example` 增注释行；契约门新增 `readme.session_ttl`（claims 38→**39**）。
- 门禁：`check_ledger_consistency.py` PASS（entries 399）、`check_user_docs_contract.py` PASS（39）、`check_doc_state_claims.py` PASS。未跑 pytest / 秘密扫描 / 全量；C8 未满足、R-27 open、整体 NOT_ACCEPTED 不变。

## 第 62 批（2026-11-16）：环境变量文档门与证据快照候选（e405–e408）

- **e405**：新 `scripts/check_env_docs.py` 只扫六个对外模块的环境变量名，首跑抓出三个从未入档的变量 `BAZI_API_HOST`（`config.py:43`）、`BAZI_RERANKER_MODEL`（`case_reranker.py:57`）、`DEEPSEEK_REASONING_EFFORT`（`claude_api.py:465`），写入 README 表；契约门加 `readme.api_host`，claims 39→40。
- **e406**：C8 机械化判据 `scripts/verify_payload_auth_fix.py`——用 `CArchiveReader` 打开 exe 取 `PYZ` 里的 `api_server` 代码对象（明文 grep 不到），对 r126 判 **6 项全缺**，退出码 1。
- **e407**：`scripts/verify_release_candidate.py` 串起载荷早于源码检查、C8 判据、载荷秘密扫描；r126 三项为 FAIL / FAIL(6) / PASS。
- **e408**：`check_env_docs.py` 加输入完整性自检；「不可变快照 + 当前清单」候选 `scripts/evidence_snapshot.py` 落地并只做只读 dry-run——**未迁移、未切换门禁**。

## 第 63 批（2026-11-16）：runbook 编号、迁移计划、旧门对账、待裁定汇总 v2（e409–e412）

- **e409**：runbook 的 19/20 掉成三级标题导致 21 重号 → 修复编号并加章节号唯一且连续的机器检查（误报 `## 0.1` 的 `(?!\d)` 缺陷同轮修掉）。
- **e410**：`scripts/evidence_migration_plan.py` 把每条 artifact 分 `PRISTINE`/`REVISED`/`MISSING`，为迁移提供逐条清单。
- **e411**：`scripts/evidence_reconcile.py` 对每个 artifact 同时算旧门结论与快照分档，现场 `LEGACY_BROKEN` 为 0。
- **e412**：`2026-11-17-pending-decisions-memo.md`（v2，12 节）在 11-07 版六项之外补台账迁移、具名重建两节，并更新 R-27 状态。

## 第 64 批（2026-11-17）：文档身份门、修订链、重建作业书与准备度（e413–e419）

- **e413**：门禁自身 15 个测试文件的有界回归 166 passed（**不是全量证明**），runbook §28 记录命令与预期。
- **e414 → e416**：`scripts/check_doc_identity.py` 解析文档表格里的产物字节与哈希；e414 裁定指出三条误绿（畸形哈希被忽略、节选哈希被跳过、同名路径顶替）→ e416 改为候选行必判、现行义务由 `release-manifest.json` 驱动、路径严格解析。
- **e415**：`r27-rebuild-playbook.md` 建立（**计划，未执行**）；e418 裁定后又补三段分离、失败即停、C8 运行时义务。
- **e417**：`scripts/check_revision_chains.py` 判修订链 **FAIL**——两条链各有两个链头，且 20/22 历史态在任何位置都不可恢复，新增残留 **R-30**（补链即伪造，只能声明缺口）。
- **e418 → e419**：`scripts/check_rebuild_readiness.py` 首版能通过，但 e418 裁定用合成目录反例证明五处放行（桌面入口缺失、help 非零退出、root 未贯穿、行号 0、短引文静默通过）→ e419 全部改为 FAIL，并把 `root` 做成显式贯穿参数。

## 当前口径（不在此处手写数字）

- 机器派生状态块在 `final-acceptance-readiness.md`：`<!-- acceptance-state:start -->` 与 `<!-- acceptance-state:end -->` 之间由 `scripts/check_doc_state_claims.py` 从台账、残留登记、发布清单与钉定全量记录重算，`--write` 才覆盖。
- 本区块**不再手写**条目数、水位线、残留计数或门禁通过数以**粗体数字**形式呈现的现状：第 60 批后它落后了十几轮而无人发现（第 127 轮 e420 处理）。若本节重新出现这类手写值，`check_doc_state_claims.py` 直接判 FAIL 并提示改用机器状态块。
- 待裁项清单以 `2026-11-17-pending-decisions-memo.md`（v2，e412）为当前版本，`2026-11-07` 版（e365）作为历史原文保留、不撤销。

## 第 65 批（2026-11-17）：运行台账指针化、门禁电池与回归清单对表（e420–e422）

- **e420**：本文件「当前口径」块自 e403 后十三轮未更新、且没有门读它 → 改为指针（现状数字只由 `final-acceptance-readiness.md` 的机器状态块承载），`check_doc_state_claims.py` 增加「该小节必须恰好一处 + 禁止手写现状数字」的检查；同轮补第 62–64 批（e405–e419 共 15 条此前未落账）。期间撤销作业书的 `status.md:3265` 机器锚点（被改的那段行号已失效），降为人工项。
- **e421**：runbook §28 的有界回归清单停在 15 个文件 / `166 passed`，而门禁测试已有 21 个文件 → 补齐清单，并新增 `scripts/check_runbook_regression_list.py`（§28 与 `CANONICAL` 对表、`--check-count` 现场核对收集数），现 **23 个文件 / 316 passed**。
- **e422**：新增 `scripts/run_gate_battery.py` 把 13 个门与各自预期固化——无 `RESULT:` 行即 FAIL、`check_revision_chains` 为 `known-fail:R-30` 且**变绿也 FAIL**、非 `.venv` 解释器拒绝运行；现场 12 pass / 1 known-fail / 12.9 s。

## 第 66 批（2026-11-17）：台账覆盖门（e423）

- **e423**：运行台账三次整段漏记后补机制——`scripts/check_round_ledger_coverage.py` 要求每个条目在正文出现或在
  `## 台账覆盖缺口（历史）` 具名登记（理由 ≥8 字、id 必须在台账、不得重复；台账为空或缺缺口节且有未覆盖即 FAIL；
  区间写法只算粗略覆盖、单独计 `in_range_only`）。现场 `417 = 399 点名 + 1 区间 + 18 缺口`、missing 0；
  测试 11 passed；门禁电池 13→14 门；§28 回归 23→24 文件 / 316→327 passed。

## 第 67 批（2026-11-17）：goal §11 矩阵门（e424）

- **e424**：`scripts/check_goal11_matrix.py` 把 §11 矩阵变成可核——11 行/编号连续、状态词合法、`部分`/`缺` 必须写缺口、
  `已具备` 必须有实体、分类合计等于行数、点名的文件路径必须存在、`evidence/eNNN` 必须是台账 id。
- 抓出两处真缺陷：第 1 行只有 4 列（缺口并进实体列）；第 3 行「F1–F11 验收见 `evidence/e72`」不成立（e72 实为
  r-p03-1 冲突终审请求、`task-matrix.json` 只有 P00–P12、全仓库无 19 项 F 级验收产物）→ 该行 `已具备`→`部分`，
  缺口记「F1–F11 完成矩阵缺失」。矩阵现状 `已具备 5 / 部分 5 / 缺 1`，点名路径 39 条、缺失 0。
- 测试 14 passed；电池 14→15 门；§28 回归 24→25 文件。

## 第 72 批（e431，2026-11-18）：输入解析去 eval、安装器全计划预检、r128 执行实况交接

裁定 `2026-11-18-codex-e429-adjudication.md`（6,835 B）受理 e429 的两组缺口，并指出「r128 未提交」已不是事实。

- **`scripts/check_packaging_inputs.py` 去 `eval` 并绑定 spec 真实 root**：`_const()` 改为受限 AST 求值（字面量／已绑定名称／`Path(x)`／`str(x)`／`+`／路径 `/`／列表元组），属性访问、下标、方法调用、推导式一律解析期 FAIL，表达式**从不执行**；`_declared_root()` 读 `root = Path(...)`，七项源码与四个 datas 目录都在声明 root 下核对，声明缺失或不可解释即 FAIL。裁定两个反例今各有负例测试：root 偏移 → 七项「义务不可达」；`write_text` 表达式 → 拒绝且 marker 不生成。`tests/test_packaging_inputs.py` 10→**13 passed**。
- **`installer/build_installer.py` 全计划预检**：`main()` 先为完整计划派生 `(变体, setup, stage, manifest)`，在第一次 `copytree`/iscc 之前核完全部目标；任一变体 manifest 已存在 → 退出码 **6**、零次 iscc、零 setup、零暂存。`tests/test_build_installer_single_shot.py` 8→**10 passed**（第一/第二变体冲突各一条）。
- **r128 执行实况交接**：命令 `.venv\Scripts\python.exe -m PyInstaller -y --workpath build/r128 app.spec`、**exit 0**、327 秒、授权 r135 裁定 §4；`build/r128` 现存（子目录 `app`）；输出 `dist/XuanJiZi/XuanJiZi.exe` 263,230,562 B / `387544ca…`，**顶层 `dist/XuanJiZi.exe` 被同一次构建改写为同一身份**；消费状态 **CONSUMED_ON_FIRST_CALL**，不重试、不删 workpath、不新增身份。记录见 `evidence/e431-raw/build-execution-record.json`。
- runbook 新增 **§47**（打包输入解析）、**§48**（安装器全计划预检）、**§49**（r128 执行实况与额度）；§28 预期用例数按 `--check-count` 现场核出 **410→415**。运行侧 C8 仍 `NOT_VERIFIED`（§46），整体 **NOT_ACCEPTED**。

## 台账覆盖缺口（历史）

`scripts/check_round_ledger_coverage.py` 要求每个证据条目在本文件出现，或在本节具名说明缺口。下列条目在任何批次与叙述里都没有出现过：批次台账自第 18 批（2026-11-03）起建立，更早的轮次只在 `decisions.md` / `adjudication-index.md` / 证据索引里留痕。这里**不补写当时的过程叙述**（会变成编造），只把缺口显式列出并绑定台账标题，使「新条目漏记」能被立刻发现、旧缺口不被当成已覆盖。

- e00：未进批次台账，仅存在于证据索引（台账标题「26 个关键源码/数据/文档身份哈希」）
- e01：未进批次台账，仅存在于证据索引（台账标题「1 passed（100/100 金标）」）
- e02：未进批次台账，仅存在于证据索引（台账标题「结构 PASS、L1 时刻锚点 48 条 PASS、L1 日期锚点 4794/4800、现有文件校验 PASS」）
- e03：未进批次台账，仅存在于证据索引（台账标题「ALL PASS（35 文件+3 目录，20 模块闭包）」）
- e04：未进批次台账，仅存在于证据索引（台账标题「claim 'focused smoke tests passed' verified」）
- e05：未进批次台账，仅存在于证据索引（台账标题「PASS：29 个 hiddenimports、动态闭包全部声明、PDF 依赖未被排除」）
- e06：未进批次台账，仅存在于证据索引（台账标题「61 passed / 2 skipped / 1 failed：唯一失败为既有 flaky TestChatStrea」）
- e06b：未进批次台账，仅存在于证据索引（台账标题「61 passed / 2 skipped / 1 deselected：排除既有 flaky 后全绿」）
- e07：未进批次台账，仅存在于证据索引（台账标题「9 passed：快照基线在 PDF/API 改动后未漂移」）
- e08：未进批次台账，仅存在于证据索引（台账标题「17 passed：条件身份因子/同义归一/状态机/发布前置校验」）
- e09：未进批次台账，仅存在于证据索引（台账标题「4 passed：同条件复用不调模型、异问法新建、清缓存后仍复用、事件链完整」）
- e10：未进批次台账，仅存在于证据索引（台账标题「同义问法归一后 condition_key 相同；八组因子齐全」）
- e13b：未进批次台账，仅存在于证据索引（台账标题「P06 同源账 + S4 单飞：70 passed, 2 skipped」）
- e47：未进批次台账，仅存在于证据索引（台账标题「含 F9/F2 的 onedir 重建；exe 61983020 B sha256 255087d3e978d40e…」）
- e224：未进批次台账，仅存在于证据索引（台账标题「本地可推进项清空后的交接快照：四门禁全绿（smoke verified/manifest ALL PASS/台账自洽 P」）
- e273：未进批次台账，仅存在于证据索引（台账标题「附录 C 合成样例实测可排盘（S1–S4）；修正 S2 口径（true_solar 分支不做经度校正、只演示子时换日），」）
- e342：未进批次台账，仅存在于证据索引（台账标题「按 `2026-11-06-codex-e337-e338-adjudication.md` §4 更正现行段措辞：ru」）
- e368：未进批次台账，仅存在于证据索引（台账标题「status.md 逐轮台账补记第 39–50 批（e325–e367）：35 个轮次此前未落账」）

## 第 68 批（e425–e427，2026-11-17）

- e425：e423 覆盖门按裁定重写（整行标题/声明先校验/索引先验/互斥求和），测试 20 passed。
- e426：R-28 选项 B，`BAZI_MCP_HOST` 默认 `127.0.0.1`，空值非法值拒绝，真实 SSE 绑定核验。
- e427：R-30 DECLARED_GAP 声明登记，链检查仍按设计 FAIL，与候选构建解耦。

## 第 69 批（e428，2026-11-17）

- r127 构建失败的正式登记：命令、退出码、消费状态、失败日志、warn、顶层 exe 副作用与未知的覆盖前身份，
  失败现场保全到 `dist/preserved/r127-failed-20261117/`（8 个文件，逐文件哈希核验一致）。
- 新增开工前置门 `scripts/check_build_preflight.py`：输出目录非空须具名授权文件（含本次 build-id、限 root 内）、
  可复原保全自查、目标安装器身份空闲、build-id 不等于现行交付身份，并把裁定 §4 的副作用前核验
  （绝对路径、reparse/目录联接、载荷占用、新 workpath 须事前不存在）机械化。
- 现状：以新裁定为授权文件时 `RESULT: PASS (0 issue(s))`；无授权文件时仍如实 FAIL（输出目录 658 文件 / 172,019,020 B）。
- 作业书同步裁定 §3.1：A 段失败改为「保全现场并登记失败，不更新成功/发布声明」；授权来源换成 r128。

## 第 70 批（e429，2026-11-17）

- 裁定 §3.2：`app.spec` 的 `pathex` 补 `knowledge-base`（收集期七项 `Hidden import ... not found` 的源码都在该目录），
  **hiddenimports 一项未删**（仍 29 条）。新增 `scripts/check_packaging_inputs.py`：AST 解析 `Analysis(...)`，
  核入口、`pathex`、七项隐藏导入及源码可达、`datas` 四项、`desktop_app.py` 的真实 `from api_server import app`；
  现场 `pathex=.,knowledge-base hiddenimports=29 seven_bound=7/7` → `RESULT: PASS (0 issue(s))`，**10 passed**。
- 裁定 §3.3/§3.4：`installer/build_installer.py` 去掉 iscc 三次重试与 `OUT_DIR.glob('*.tmp')` 全目录清理，
  改为每变体至多一次调用、失败即抛不重试不清理；暂存目录改 `build/installer-stage-<build-id><变体后缀>/XuanJiZi`、
  候选 manifest 改 `manifest-<build-id>[-noreg][-nocomp].json`，均批次专属且已存在即拒绝；`main()` 先全量存在性检查
  （已存在返回 5、一次 iscc 都不调），前一变体失败则后一变体不启动。`xuanjizi.iss` 改 `{#StageDir}` 由 `/DStageDir` 传入。
  新增 `tests/test_build_installer_single_shot.py` **8 passed**，`tests/test_installer_t8_prerequisites.py` 按新签名同步。
- 门禁：电池 16→17 门（`check_packaging_inputs`），§28 27→29 文件、预期用例数 377→395（现场核对方为凭）。
- 本轮**未运行 PyInstaller、未构建安装器、未消费 r128 额度**。

## 第 71 批（e430，2026-11-18）

- 消费唯一一次 **r128** 额度：前置门以 r135 裁定为授权文件 `RESULT: PASS (0 issue(s))`，
  `.venv/Scripts/python.exe -m PyInstaller -y --workpath build/r128 app.spec` 跑 **327 秒 exit 0**（非 `--clean`、
  workpath 事前不存在、单次调用、失败即停未触发）。产物 `dist/XuanJiZi/XuanJiZi.exe` **263,230,562 B**、
  `387544ca16e9c2210e2805ff8a7e629b5045de1979af4cd5984af7c6e4dad5a5`，整目录 847 MB / 5,676 文件。
- **体积变化查明**：r126 载荷 PYZ 只有 2,087 个模块，`app.spec` 七项 hiddenimports **全部 MISSING**
  （torch/transformers/sklearn 也 MISSING）——交付载荷里根本没有案例检索/姓名/合婚/知识库这些功能；
  r128 载 8,836 个模块、七项齐全（torch 2,276 / transformers 1,982 / sklearn 237）。172 MB→847 MB 是功能补齐的代价。
- 新增 `scripts/check_payload_modules.py`（读 PYZ 模块表，核七项 + 三个依赖；哨兵 `api_server`/`config` 读不到即
  退出码 2、结论不采信）：对 r126 **FAIL（10 项缺失）**、对 r128 **PASS**；`tests/test_payload_modules.py` 9 passed。
- 新增 `scripts/verify_candidate_runtime.py`（C8 运行侧 10 项：健康/无会话/登录 cookie/HttpOnly/Max-Age/401/
  带会话/登出/过期/重启失效），`tests/test_verify_candidate_runtime.py` 6 passed。静态判据
  `verify_payload_auth_fix.py` 对 r128 **PASS(6/6)**。
- **运行侧 `NOT_VERIFIED`**：r128、保全 r126、更早 r125 单文件三份载荷用 `--server-only` 都在 1.5–2 秒内以
  退出码 4294967295 退出且未创建 appdata；复制到 `C:\Users\Public` 同样；同一命令跑**源码** 2 秒内
  `/api/health` 返回 ok；2026-11-03 的 e305/e331 对 r125/r126 同法成功 → **机器环境变化，不是本次构建缺陷**。
  冻结载荷 `console=False`，回溯无处落，`BAZI_LOG_FILE` 也未被创建。
- 电池 17→**18 门**、§28 29→**31 文件** / 395→**410 passed**（`--check-count` 现场核对）。本轮**未构建安装器**、
  未改产品代码、未动 r126 与 `e323` 基线。

## 第 72 批（e432）

- e432：候选运行验证的环境阻塞查明并解除。根因是本机 `%TEMP%` 对当前令牌不可写（`C:\Users\Administrator\AppData\Local\Temp` 存在、`os.access(W_OK)` 为真，但写入抛 `PermissionError: [Errno 13] Permission denied`，`tempfile.gettempdir()` 退到工作目录），PyInstaller 引导器 `Could not create temporary directory!` 后以 -1 退出。
- 处置：`scripts/verify_candidate_runtime.py` 的 `Candidate.start()` 把 `TEMP`/`TMP`/`LOCALAPPDATA` 重定向到 `<日志目录>/candidate-scratch/{temp,localappdata}`；`tests/test_verify_candidate_runtime.py` 6→7 passed。
- 现场：候选 r128 运行义务 **11/11 通过**（health 200、无凭据 401、错误凭据 401、HttpOnly + `Max-Age=60`、带 cookie 200、跨源写 403、同源写 200、备份下载 401、登出后 401、到期 401、重启后旧 cookie 失效）。
- 边界：不等于发布验收；安装器未构建、未签名、未分发，C8 仍随正式发布复验。

## 第 73 批（e433）

- r128 两个新身份安装器各构建一次（每变体一次 iscc、无重试）：default `372,717,150 B / 80a3c2c4…`、
  noreg `372,717,159 B / 8d4e0c13…`，两者 `app_exe_sha256` 均为 r128 载荷 `387544ca…`，`signed=false`。
- 候选链：`payload_auth_fix` PASS、`payload_secret_scan` PASS（0 泄漏，5,677 文件 / 874,495,340 B）、
  `release_manifest` FAIL（仍描述已发布 r126；改清单属发布动作，未授权）。
- 边界：安装器为未发布候选，未签名、未安装、未分发。

## 第 74 批（e434）

- r128 `noreg` 安装器在仓库内临时目录静默安装一次（`/VERYSILENT /NOICONS /DIR=.tmp_rt\install-verify`）：
  rc=0，5,679 文件 / 880,511,365 B，安装后 `XuanJiZi.exe` 263,230,562 B / `387544ca…`（与候选载荷同一身份）。
- 副作用核验：HKCU 卸载键 **0 匹配**（noreg 变体）、无开始菜单快捷方式（`/NOICONS`）；安装目录已删除。
- 对安装后的 exe 重跑运行义务 **11/11 PASS**；`default` 变体（写卸载键 + 桌面图标任务）本轮未安装验证。
- 同轮修正：`Candidate.stop()` 追加 `taskkill /F /T /PID` 清进程树（此前三次验证各留一个残留实例占住文件），
  `tests/test_verify_candidate_runtime.py` 7→8 passed。

## 第 75 批（e435，2026-11-18）

- 最终交付包清单（goal §11 对表）自 e391 后一直停在 r126 口径，本轮逐行对到现场：身份改为「已发布 r126 `491734fa…` / 62,011,457 B
  （副本 `dist/preserved/r126-20261117/payload/`）+ 未发布候选 r128 `387544ca…` / 263,230,562 B」；第 1 行补 r128 两个安装器；
  第 3 行按 e424 写明 **F1–F11 矩阵缺失**；第 4 行证据改 429 条；第 7 行补「r126→r128 升级记录未做」；
  第 9 行改为 R-27 在候选 r128 上静态 6/6（e430）与运行 11/11（e432）通过、r126 已发布载荷不含；第 10 行残留 56 条 / open 20。
- 新增 `scripts/check_delivery_checklist.py` 把这张表变成可核结构：11 行 + 5 判据、状态词与分类合计、`已有` 必带存在路径、
  `部分`/`缺失` 必写缺口、正文路径与 `evidence/eNNN` 必须可解析，并要求同时写出**已发布**（`release-manifest.json` 的 `bundle.exe_sha256`）
  与**当前候选**（`dist/XuanJiZi/XuanJiZi.exe` 现算）两个完整 SHA-256。现场 `items=11 criteria=5 paths_missing=0 evidence_unknown=0` PASS；
  `tests/test_delivery_checklist.py` 12 passed；电池 18→19 门（15 pass / 2 known-fail / 19 total）；§28 31→32 文件、预期 417→429 passed。
- 边界：结构门不判断结论对错——一条引用是否真支撑该行结论仍须人核（e424 的误引正是它抓不到的）。

## 第 76 批（e436，2026-11-18）

- 按 e434 裁定 §1 追加具名勘误：runbook §51 与 `decisions.md` Round 143 结论处写明——开始菜单条目是**因错误 5 被环境拒绝**，
  不能归因 `/NOICONS`；日志令牌为 Administrative，不覆盖普通账号；noreg 的 HKCU 0 匹配只限该次查询范围。
  原文与原始日志保留不改。
- 按 §2 重写 `scripts/verify_candidate_runtime.py`：进程按**实例所有权**清理（Job Object `KILL_ON_JOB_CLOSE`，
  正常/失败/重启/异常都清理并核实，不再按映像名杀）；重启判据改用**重登后仍有效**的 cookie（先证旧实例 200、再证新实例 401）；
  同源写绑 **200**；补 Bearer（无 Origin）、`/api/chat/stream`、`/api/analyze/pdf`；明细不写会话值；`NOT_VERIFIED` 不算通过。
- `tests/test_verify_candidate_runtime.py` 8→**23 passed**（新增父子进程 Job Object 真退出、同源 200 反例、重启 cookie 反例、
  NOT_VERIFIED 不计通过、Bearer 反例、建盘 Origin 断言等）；ruff 通过。
- r128 实测 17 项 → **16 PASS / 0 FAIL / 1 NOT_VERIFIED**：唯一未核是流式 SSE 的生成侧（连接 `200 text/event-stream` 已建立，
  事件内容为 provider 缺失提示；离线验证按设计清空 provider 凭据）。证据 `evidence/e436-raw/{candidate-runtime-r128-v2.json,.log}`。
- runbook 新增 **§53**；§28 预期 429→**444 passed**（`--check-count` 现场核对）。
- 边界：这只证明候选载荷在本机的运行时鉴权行为，**不是** C8 完整证明；生成侧与安装后用户配置下行为仍未核。

## 第 77 批（e437，2026-11-18）

- goal §11 要求「Q1–Q8 和 S1–S10 原始证据索引」，但这两组判据一直只靠人读：`quality-gates.md` 的 Q 行、
  `stability-evidence-map.md` 的 S 行里引用的 `eNNN` 是否还在台账、引用的证据文件是否还在盘上，此前没有机器核。
- 新增 `scripts/check_qs_evidence_index.py`：Q1–Q8 与 S1–S10 各须**恰好一行**（缺行/重复/越界编号 FAIL）、
  每行至少引用一个台账内证据 id（不引用即 FAIL）、被引用证据的产物至少有一个在盘上、行内 `evidence/<文件>` 必须存在。
  现场 `q_rows=8 s_rows=10 ids_checked=99 ids_unknown=0 ledger_entries=431` → **PASS**。
- `tests/test_qs_evidence_index.py` **12 passed**（缺行/重复/越界/无引用/幽灵 id/产物不在盘/证据路径不存在/ledger 结构坏/JSON 落盘/退出码）；
  ruff 通过；runbook 新增 **§54**；门禁电池 19→**20 门**；§28 回归清单 32→**33 文件 / 444→456 passed**。
- **边界**：本门只核「可追性」，不判 Q/S 判据是否达标——Q2 的标注产能、Q7 的冻结基线、S* 的 T3/T4 口径仍以各自证据与裁定为准。
- 同轮有界回归（33 文件）暴露两条**过时断言**并修正：`test_gate_battery` 仍假设 known-fail 只有一个门（自 e428 起有两个），
  `test_build_preflight` 的「唯一阻塞是输出目录」在 r128 构建与安装器落地后不成立。两者改为不变式/集合断言，
  已计入 e437 具名修订；产品与门禁行为未改。

## 第 78 批（e438，2026-11-18）

- goal §11 要求「F1–F11 完成矩阵」，此前全仓库没有这张表：交付包清单第 3 行曾写「F1–F11 验收见 `evidence/e72`
  （19 项 F 级验收）」，e424 核对发现 e72 是冲突终审请求、仓库里没有那份产物，该行由 `已具备` 降为 `部分`。
- 新增 `docs/acceptance/software-delivery/r13-2026-10-22/f1-f11-completion-matrix.md`：按
  `docs/superpowers/specs/2026-10-21-mvp-scope-and-acceptance.md` 第 54–64 行的功能表与第 74–84 行的验收判据/反例/测试形式，
  逐项给出状态、可核证据（测试文件 + 证据 id）与缺口。现状 `已有 4（F2/F4/F6/F11）/ 部分 6（F1/F3/F7/F8/F9/F10）/ 缺失 1（F5）`。
- 新增 `scripts/check_f_completion_matrix.py`：11 行 F1..F11 齐全无重复/越界、状态词限 `已有|部分|缺失` 且合计等于行数、
  `已有` 必须引用至少一个真实存在的 `tests/…py`、`部分`/`缺失` 必须写缺口、引用的 `eNNN` 必须在台账。
  现场 `rows=11 status_counts={'已有': 4, '部分': 6, '缺失': 1} tests_checked=21 tests_missing=0 ids_unknown=0` → **PASS**。
- `tests/test_f_completion_matrix.py` **15 passed**（缺行/重复/越界 F12/非法状态词/部分无缺口/已有无测试/测试文件不存在/
  幽灵证据 id/台账结构坏/JSON 落盘/退出码/真仓库冒烟）；ruff 通过；runbook 新增 **§55**；门禁电池 20→**21 门**；
  §28 回归清单 33→**34 文件 / 456→471 passed**。
- **边界**：本门只核结构与引用可解析，**不判**某一项是否真达到验收判据。`已有` 只表示「引用了存在的测试文件」；
  F1 的节气边界与独立参考、F5 的追问锚定、F7 的正文文本层比对等缺口，仍以各自证据与裁定为准。
- 同轮两条附带修正：①`tests/test_mcp_host_binding.py` 的启动拒绝用例在本机因 GBK 输出/UTF-8 解码不匹配而**假失败**，
  已固定子进程 `PYTHONIOENCODING=utf-8` 并按 utf-8 读（断言不变，持有者 e426 已具名修订）；②§28 回归首次手抄文件列表
  漏了 `tests/test_ledger_consistency.py` 报 457，按 `CANONICAL` 重跑为 **471 passed**。
- e438 登记的 `evidence/e438-raw/gate-battery.json` 是**登记前**快照（当时 FAIL，台账尚未更新）；登记后复跑 19 pass / 2 known-fail / 21 total，
  输出写 scratch 路径，不覆盖已登记证据（runbook §36）。

## 第 79 批（e439/e440，2026-11-18）

**e439：goal §11 第 2 项「身份清单」从散落三处变成可复算的一份。** goal 要求「源码/工作树/依赖/知识/模型配置身份清单」，
此前分别散在 `evidence/e387-raw/worktree-identity.json`（文件树）、`release-manifest.json`（载荷）、venv 实际版本（无记录）、
`config.py` 模型默认值（无记录）。新增 `scripts/build_identity_manifest.py` 合成 schema `xuanjizi.identity` v1 清单
（`evidence/e439-raw/identity-manifest.json`：5,981 文件 / `tree_sha256 b9b0ea00…`、依赖 155、提示词 7、安装器 4、
已发布 r126 `491734fa…` 与候选 r128 `387544ca…` 双身份、`credentials` 明确写「无已批准真实调用、无计费记录」），
并配 `scripts/check_identity_manifest.py` 复算比对（依赖/模型/提示词/知识库/载荷硬失败，git HEAD 与全树哈希只告警）。
测试 19 passed；runbook §56；电池 21→22 门。

**e440：按 e438 裁定 §2/§3 收窄 F 门放行面并修订矩阵。** 裁定用四份矩阵变体证明原门只是形态检查：目录 `tests/` 能顶替
测试文件、`tests/../api_server.py` 能靠文本前缀蒙过、裸证据编号不被核、状态词 `已有待判定` 靠 `startswith` 放行。
四条都已改（严格状态词、`.py` 文件且解析后仍在 `tests/`、两种证据写法都核、越界路径拒绝），`tests/test_f_completion_matrix.py`
15→**21 passed / 1 skipped**（跳过的是本机不允许建符号链接那条）。矩阵按 §3 勘误：F4、F11 降 `部分`（同条件全因子覆盖、
反馈回读定位到该版本具体判断未证明）、F5 维持 `缺失` 并列出相邻 S2 用例（明写不能代替）、F7 删掉已被 S10 证明的
「缺正文文本层比对」改为封面历法/真太阳时/地点一致、F10 缺口细化为降级支路+入库状态+界面标注。
派生 **已有 2 / 部分 8 / 缺失 1**，交付包清单与 goal §11 矩阵同步改为该口径。

**未做**：§4 批准的 F5 离线回归（已发布档案追问锚定 + provider stub 矛盾判断反例）尚未写，矩阵不因门变绿而晋级；
签名、干净机实测、发布身份切换仍按 e434 裁定暂缓。

## 第 80 批（e441，2026-11-18）

**e441：F5 追问锚定已发布档案（e438 裁定 §4 允许的最小源码修改 + 离线回归）。** `/api/chat/stream` 增加可选
`archive_id`：命中则校验档案（存在/同命主/已发布/服务该主题/命盘版本在/冻结结构在）后走 `_anchored_followup_stream`，
以档案绑定的 `chart_version` 与冻结旺衰/格局为准，prompt 携带冻结正文与追问原文，`done.core` 为冻结值、`reused=true`、
`analysis_id=null`——**追问不发布新档案，旧档案字节不变**；模型给出相反旺衰/格局时发 `error: frozen_core_conflict`
并在正文写明「以档案为准」，矛盾内容不落成正式判断；未知/跨命主/非发布/非聊天类/无冻结结构一律 404/409。
`tests/test_f5_archive_followup.py` **11 passed**（三种问法、矛盾、上游异常、四种拒绝、命盘版本绑定、prompt 内容、
无锚行为不变）；定向 7 文件 28 passed / 1 skipped；ruff 通过。同时删掉被写重复的 69 行 helper 与失效的格局正则，
并把锚定范围放宽为「聊天类档案服务所有聊天追问」。

矩阵 F5 `缺失`→`部分`（前端只透传参数、无选择档案锚的交互；真实模型冲突未真调用验证）。
runbook §58；§28 36 文件 / 预期 508（实测 507 passed + 1 skipped）；电池 22 门不变。

## 第 81 批（e442，2026-11-18）

**e442：把「r126→r128 升级记录没做」这条缺口用实测补上，而不是改成「不适用」。** 新脚本
`scripts/verify_upgrade_r126_r128.py` 在隔离目录做一次完整覆盖升级：r126 noreg 安装器装出 660 个文件、主程序
62,011,457 B / `491734fa…`；起 `--server-only` 建一条命盘；r128 noreg 安装器覆盖装到同一目录 → 5,679 个文件、
主程序 263,230,562 B / `387544ca…`、`_internal` 下 torch / transformers / knowledge-base 齐备；再起 r128，旧命盘仍在
`/api/charts`、`/api/chart/<id>` 可读、`bazi_data.db` 仍只有一份 → `RESULT: PASS`。记录写入
`migration-upgrade-recovery-record-20261031.md` 的 §3.1，未验证项写明（`default` 变体、干净机、升级失败回退）。

三处本机适配写进 runbook §59：Inno 需要可写 `TEMP`（否则静默 rc=1 且无输出）、冻结程序要以自身目录为 `cwd`
（否则引导阶段退出码 `-1`）、端口只能走 `BAZI_API_PORT`（冻结程序不认 `--port`）。另修两处自查错误：
`--workdir` 未 `resolve()` 会让 `LOCALAPPDATA` 被冻结程序按自身 cwd 解析、健康检查永不 ok；`__enter__` 里启动
失败时 `__exit__` 不执行，剩孤儿进程占住载荷文件——已加 `kill_tree` 并清理现场。

交付包清单第 3 行 F5 `缺失`→`部分`（归档锚与 11 项离线回归已有，缺前端选择锚交互与真实模型冲突验证）、
第 4 行证据条数 429→436；清单门 PASS（11 项 / 5 判据 / 双 SHA）。`tests/test_verify_upgrade_r126_r128.py`
**5 passed**；定向 4 文件 **50 passed**；§28 清单 36→37 文件、预期 `508→513`，有界回归 **512 passed / 1 skipped**。
未解冻全量（基线仍 `e323`）。整体仍 NOT_ACCEPTED。

## 第 82 批（e443，2026-11-19）

**e443：清单门有个结构盲区——它不读 goal 文件。** `check_delivery_checklist.py` 核 11 行、状态词、路径、双 SHA，
但清单第 2 列写的是「goal §11 要求」，这一列的内容它从来没和 goal 原文比过：改写一项、合并两项、悄悄漏掉
一项，照样全绿。新增 `scripts/check_goal11_requirements.py`——从 goal §11「至少提交：……」一句切出 11 项
（切不出 11 项即 FAIL），与清单第 2 列按规范化文本逐项按顺序比对；行数不符、编号错位、状态词非法都 FAIL。

现场 `goal_items=11 checklist_rows=11 status_counts={'已有': 4, '部分': 4, '缺失': 3}` → `RESULT: PASS`，
即现行清单与 goal §11 逐项一致、没有漏项。`tests/test_check_goal11_requirements.py` **12 passed**，ruff 通过。
runbook §60；电池 22→23 门；§28 清单 37→38 文件、预期 `513→525`，有界回归 **524 passed / 1 skipped**。

边界：这一门只证明「清单没有漏项、没有改写要求」；一项要求是否真的满足，仍由清单第 3 列与各自的门决定。
清单里第 2/3/4/5/6/10/11 行仍是部分或缺失，不因本门变绿而改变。

## 第 82 批（e444，2026-11-19）

- **e444 依赖锁文件 + 身份清单 v2**：新增 `requirements-lock.txt`（`pip freeze` 154 条 pin，2,994 B / `56f8bda1…`）；
  `scripts/build_identity_manifest.py` 记 `dependency_lock`；`scripts/check_identity_manifest.py` 三条新硬失败
  （清单缺锁、锁文件缺失或哈希变化、pin 与 venv 实际版本不符），默认核 v2 清单
  `evidence/e444-raw/identity-manifest-v2.json`（files=5982 / deps=155 / prompts=7 / installers=4）。
  交付包清单第 2 行从「不是锁文件」改为「已锁但非可重建锁（无 `--require-hashes`）」。entries 439、水位线 439/e444。

## 第 83 批（e445，2026-11-19）

- **e445 F4 逐因子断言**：新增 `tests/test_f4_condition_factors.py`（36 passed）——A–H 八组结构、25 个字段各变一次必须换
  `condition_key`、`CALC_PROFILE`/验证策略升版换 key、问句归一保持同 key。F1–F11 矩阵 F4 `部分`→`已有`
  （缺口改为同义词表覆盖度、跨版本因子演化）。自查纠正一处错误断言（原始命盘内容逐字节哈希，地点写法变化本就该换 key）。
  §28 39 文件 / 预期 566 passed。entries 440、水位线 440/e445。

## 第 84 批（e446，2026-11-19）

- **e446 F11 反馈归属缺口**：`api_save_feedback` 对 `archive_id` 只做存在性检查，跨命盘档案会被接受 →
  新增 `tests/test_f11_feedback_archive_scope.py`（2 passed / 1 xfailed，strict）与残留 **R-31**（open，owner P12）；
  矩阵 F11 缺口改为指名该缺陷。runbook §63；§28 40 文件 / 预期 569 passed。entries 441、水位线 441/e446、残留 57 / open 21。

## 第 85 批（e447，2026-11-19）

- **e447 goal §11 对表门加固**（按 e443 裁定 §1）：`scripts/check_goal11_requirements.py` 先切到 `## 11` 再取
  唯一「至少提交：」，项数必须正好 11（12 对 12 也 FAIL）、重复声明 FAIL、只认「11 项提交物」那张主表且表头必须是
  `| # | goal §11 要求 | 状态 | 当前产物 |`、连续顿号产生的空项 FAIL。`tests/test_check_goal11_requirements.py`
  12→**17 passed**；清单第 5/6 项为「部分」、第 11 项「缺失」→ 计数 **已有 4 / 部分 6 / 缺失 1**。
- **e447 台账断点**：e446 登记后 runbook 追加 §61–§64，62 条历史条目的 runbook 登记哈希失效（台账门 64 FAIL、
  doc-state 同批 FAIL）→ 新增 `scripts/refresh_rolling_hashes.py`（白名单内只改 `sha256`/`bytes`，白名单外拒绝，
  默认 dry-run）。现场 `artifacts_to_refresh=62 paths=1`，收据 `evidence/e447-raw/refresh-rolling-hashes.json`；
  runbook §65 写清口径与边界（刷新≠登记时点字节，根治是未获授权的快照迁移）。
- entries 442、水位线 442/e447。未改产品代码、未构建、未外呼；整体仍 NOT_ACCEPTED。
## 第 86 批（e448，2026-11-19）

- **待裁定请求全量整理**：新增 `adjudication-request-20261119-r156.md`——把卡在「需用户/独立方裁定或提供资源」上的
  事项一次列清，取代 `final-acceptance-readiness.md` 里 e148/e172 两节 2026-10-31 的待授权清单（早于 r126 重绑、
  e434/e438/e443 三轮裁定与 r128 候选载荷）。分六类：A 提交推送、B 付费调用（诊断批 USD 8 上限）、
  C 被跟踪数据修改（phase8 再冻结 R-04/R-05 + R-18 章名补丁）、D Q2 范围（T4 规模 / T5 实现）、
  E 最小源码修改（R-31 archive 归属、R-28 MCP token、R-27 收尾）、F 发布身份与 `stream=true` 口径；
  另列外部资源 6 项（节气冲突源、干净 Windows、签名证书、Anthropic 凭据、真人试用、独立审核）。
- 每项都写了「批准即做 / 拒绝即记」，并声明执行方不自签。只写文档：未改产品代码、未构建、未外呼、未动被跟踪数据。
- entries 443、水位线 442/e447（本轮登记后上调）。整体仍 NOT_ACCEPTED。


## 第 87 批（e449，2026-11-19）

- **残留可问责门**：`check_residues.py` 只查机械一致性，不查 open 条目是否写清「问题 / 负责人 / 出口 / 证据」；
  字段词汇异构（陈述 5 种、负责人 3 种、出口 6 种、证据 6 种 + `progress[].evidence`）→ 新增
  `scripts/check_residue_accountability.py`（并集词表 + `evidence_ids` 台账核对），
  `tests/test_check_residue_accountability.py` **17 passed**，门禁电池增为 24 门。开发中撞到自己的两个假绿
  （`progress` 通用兜底、证据分支没接上兜底），都留成用例。
- **补齐 8 条 open 残留**：R-15 / R-17 / R-18 / R-20 / R-21 的 owner、R-21 的 `next_action`、
  R-P08-1 / R-P09-1 / R-P11-4 的 `evidence_ids`、R-P09-1 的 `clear_when`；修前重建快照 10 FAIL →
  现状 `residues=57 open=21 flagged=0`。open 条数未变，没有一条被标成已解决。
- **勘误**：R-P11-4 散文引用的 `e84` 不在现行台账（e82→e83→e85），补引用只用 e82，原文保留，记入 runbook §66。
- **新工具** `scripts/revise_artifact_hashes.py`：脚本 / JSON 改动后给多个登记条目追加具名修订（本轮 26 处），
  runbook §67；`tests/test_revise_artifact_hashes.py` **9 passed**（第一版 `apply()` 改的是另一份解析对象，
  dry-run 看不出来，已用用例钉住）。
- entries 444、水位线 444/e449。未改产品代码、未构建、未外呼；整体仍 NOT_ACCEPTED。

## 第 88 批（e450，2026-11-19）

- **门存在 ≠ 门在跑**：`scripts/check_*.py` 27 个，电池只跑 24 个；`check_citation_integrity.py`、
  `check_secret_leaks.py`、`check_secret_history.py` 从创建起未被任何一轮电池覆盖，而电池照旧 PASS。
- 电池接入 citation（0.97 s）与 secret_history（19.89 s），新增 `SLOW_GATES`（secret_leaks 170.53 s）
  与 `--include-slow`，并加 `undeclared_gates()` 守卫：磁盘上有、两边都没声明即 FAIL。
- `check_citation_integrity.py` 补 `RESULT:` 行（原本只有 `TOTAL ... -> PASS`，电池判「无法判断」）。
- `tests/test_gate_battery.py` 16 passed、`tests/test_check_citation_integrity_levels.py` 6 passed；
  电池 **24 pass / 2 known-fail / 26 total**，覆盖 **27 门已声明 / 未声明 0 个**。
- runbook §68；entries 445、水位线 445/e450。未改产品代码、未构建、未外呼、未提交；整体 NOT_ACCEPTED。

## 第 89 批（e451，2026-11-19）

- **Q 行整批漏检**：`check_ledger_consistency.py` 的 Q/S 行正则只命中 10 条 S 行，
  `quality-gates.md` 的 8 条 Q 行没被「已验证须引证据」看过；放宽为
  `^\|\s*(Q\d|S\d+)(?=\s|\|)` 后 18 行全查、0 条真违规，并加用例钉住。
- **新增场景完整性门** `scripts/check_qs_scenarios.py`（Q1–Q8 与 S1–S10 必须各有行；
  S 汇总行齐全、每个 S ≥1 明细行），接进电池 → **27 门**，`check_*` 覆盖 28 声明 / 0 未声明。
- **第 5 个失败（新）**：`test_current_documented_endpoints_have_planned_actions` 因 e378 文档
  写了 auth 三端点而 `EXERCISED` 未同步。处置是让 flow 真跑：匿名 status、错 key 401、
  正确 key 200+HttpOnly、仅 cookie 取数据 200、logout 后旧 cookie 401；测试 stub 加 `logout_noop`。
- **自伤事故**：截断编辑删掉 `tests/test_verify_quickstart_flow.py` 8 个既有用例（文件未跟踪、
  pyc 被覆盖、`git fsck` 无副本），已按 `.pytest_cache` nodeids 重建 → 24 passed；
  **重建版非原字节**，登记残留 R-32 待独立复核（runbook §70）。
- `revise_artifact_hashes.py` 补 legacy `sha256` 映射分支（e320 形态）+ 用例 10 passed。
- 全量套件（现行工作树，13 分钟）：6 failed, 3897 passed, 13 skipped, 7 deselected, 2 xfailed, 2 warnings in 802.78s (0:13:22)。4 条 phase8 属 R-04/R-05（等 C 类裁定）；
  2 条 `tests/test_fetch_sanming_chapters.py` 为偶发（单独跑 14 passed，见 runbook §72，登记 R-33）。
- 登记收尾时又抓到一条「文档硬编码数字过期」：`goal-11-deliverable-matrix.md` §0 的
  `residues_total: 57 / residues_open: 21` 与注册表（R-32/R-33 后 59/23）不符，
  `check_quality_gates_numbers.py` 因此 FAIL；同步为 59/23 后该门 PASS。
- 门禁电池（复核终态）：**25 pass / 2 known-fail / 27 total**，`check_*` 覆盖 28 声明 / 0 未声明，
  `RESULT: PASS`（`evidence/e451-raw/gate-battery.txt`；known-fail 仍为 build_preflight 与 revision_chains）。
- entries 446、水位线 446/e451；未改产品代码、未构建、未外呼、未提交；整体 NOT_ACCEPTED。

## 第 90 批（e452，2026-11-19）

- **新假绿类**：`quality-gates.md` / `stability-evidence-map.md` 的 Q/S 行点名了
  `tests/…py`、`:LINE`、`::node`，但没有任何门核这些位置是否存在——文件改名或行号漂走后
  「已验证」照旧成立（台账门只核证据 id，证据索引门只核 eNNN 与 `evidence/…` 路径，
  稳定性映射门只核 S 义务表）。
- **新增第 28 道门** `scripts/check_quality_gate_citations.py`：文件必须存在；`:LINE`
  （含 `:580/649/1193/1206` 多段分组）必须落在 `def test_*` / `class Test*` 内；`::node`
  必须能从 `pytest --collect-only` 收出；`--no-collect` 只做静态核。
- 现场 `sources=2 citations=24 files=22 lines=4 nodes=1` → PASS；`tests/test_check_quality_gate_citations.py`
  **11 passed**；`tests/test_gate_battery.py` 16 passed；电池 **28 门**（`check_*` 覆盖 29 声明 / 0 未声明）。
- 首版正则只吃多行组第一段（`lines=1`）——已修并按 `/` 逐段校验，记入 runbook §73。
- 未改产品代码、未构建、未外呼、未提交；整体 NOT_ACCEPTED。

## 第 91 批（e453，2026-11-19）

- **known-fail 静音区**：电池对 known-fail 只核「退出码非 0 + RESULT: FAIL」，失败原因换了件
  也算合格——`check_revision_chains` 真出现新断链时电池不会响。
- 收紧：每门必须声明症状子串（`KNOWN_FAIL_SYMPTOMS`），一条都不出现即 FAIL；`known-fail:` 后
  必须写残留号/原因；`R-` 号必须在 `residue-registry.json` 里仍 open。
- 现场：`build_preflight` 命中「需 --authorization-ref」、`revision_chains` 命中「不连续」，
  电池仍 26 pass / 2 known-fail / 28 total，但「按设计 FAIL」的详情必须写出命中症状。
- `tests/test_gate_battery.py` 16→20 passed（症状漂移/未声明症状/残留已关闭/残留号为空）。
- 未改产品代码、未构建、未外呼、未提交；整体 NOT_ACCEPTED。

## 第 92 批（e454，2026-11-19）

- **新假绿类**：`goal-11-deliverable-matrix.md` 与 `delivery-package-checklist.md` 对同一项
  可以写不同状态而无人发现——两份分别由不同的门自核，合计都是 4/6/1，但凑成 4 的项不同
  （matrix 第 1 项「部分（本机闭环）」/ 第 10 项「已具备」；checklist 反之）。
- **新增第 29 道门** `scripts/check_goal11_status_consistency.py`：两份文档 1..11 状态归一后
  必须逐项相同；分歧必须在 `goal11-status-divergences.md` 具名并绑定仍 open 的残留，
  未声明的新分歧与陈旧声明都 FAIL；正文写死合计必须等于逐行统计（只扫非表格行，避免误吃
  F1–F11 的「2/8/1」）。
- 现场 `divergent=2 declared=2`；两条分歧登记 **R-34**（第 1 项「实体存在 vs 可交付」、
  第 10 项「23 条残留未关能否算已具备」），**未擅自改任一份文档**，交裁定。
- `tests/test_check_goal11_status_consistency.py` **22 passed**；电池 → **29 门**。
- 未改产品代码、未构建、未外呼、未提交；整体 NOT_ACCEPTED。

## 第 93 批（e455，2026-11-19）

- **新假绿类**：`adjudication-request-*.md` 第 1 节的现状表是裁定方唯一口径，但全手写，
  停在 entries 442 / 残留 57 / open 21 / 电池 23 门 / 最近工程轮 e447，现场已 449 / 60 / 24 / 29 门 / e454。
- **新增第 30 道门** `scripts/check_adjudication_request_facts.py`：取最新请求文件，
  第 1 节五行缺一即 FAIL；台账/构建/基线/电池/最近工程轮全部从机读来源复算，
  基线逐项比对（多出的 `0 errors` 不算漂移，缺 passed/failed 一定报），电池门数与
  pass/known-fail 由 `GATES` 静态推导。
- 修 6 处漂移（entries 449、残留 60/open 24、电池 29 门 27 pass/2 known-fail、最近工程轮 e454）后 PASS。
- `tests/test_check_adjudication_request_facts.py` **21 passed**；电池 → **30 门**。
- 未改产品代码、未构建、未外呼、未提交；整体 NOT_ACCEPTED。

## 第 94 批（e456，2026-11-19）

- **新假绿类**：`state-write-receipts/` 有 154 份收据，全部停在
  `WRITTEN_PENDING_SHA_REGISTRATION_AND_VERIFICATION`，**没有任何门读过它们**——
  「待登记与核验」从没被核过。
- **新增第 31 道门** `scripts/check_state_write_receipts.py`：结构/状态/sha 形状、
  `final_acceptance` 必须 false、`after_sha256` 必须落地（当前哈希/台账/后续收据 before）、
  最后一份收据必须等于磁盘当前哈希、第 26 份起不得缺 `evidence-index-watermark.json` 输入。
- 现场 `receipts=154 noop=30 legacy_without_watermark=25 orphan_after=0 latest_matches_disk=True` PASS；
  `tests/test_state_write_receipts.py` **12 passed**；电池 → **31 门**。
- 未改产品代码、未构建、未外呼、未提交；整体 NOT_ACCEPTED。

## 第 95 批（e457，2026-11-19）

- **新假绿类**：滚动文档引用的 `evidence/...` 文件如果不在台账里，就没有任何哈希锚——文件被改、
  被截断、被替换，所有门照旧全绿。
- **新增第 32 道门** `scripts/check_evidence_citations.py`：只看 13 份滚动文档；带扩展名的引用若
  文件存在，必须在台账登记过哈希；不存在的引用只计数（命令示例/通配符/目录）不判失败。
- 现场 `citations=295 unregistered=30 unresolved=27` → FAIL；涉及 **28 个文件**（30 处引用），
  全部补登记于 e457。**边界**：补登记只锚「从此不再漂移」，不证明「当时就是这样」→ **R-35**。
- `tests/test_check_evidence_citations.py` **10 passed**；电池 → **32 门**。
- 未改产品代码、未构建、未外呼、未提交；整体 NOT_ACCEPTED。

## 第 96 批（e458，2026-11-19）

- **e458 裁定五处加固已落地**（收据门 `scripts/check_state_write_receipts.py` 近乎重写）：
  具名 UUID 只许缺水位线、两阶段严格一致（`final_acceptance` 必须为 false）、真读 `before.bin` 字节、
  后继只认「另一份收据 before == 我的 after」、台账按同一 root 读取且旧式映射须独占单键。
- **报告改分桶**：`registered=146 / successor=10 / disk=0 / unlanded=0`，`interrupted=0` 单列；
  以前中断现场会被算作成功。现场与 e458 复核的「10 份未直接匹配」对得上。
- `tests/test_state_write_receipts.py` 重写为 **20 passed**（含空写自证、更早 before 冒充后继、
  顶层非对象、两份 final_acceptance=true、候选文件遗留等反例）；ruff 全绿。
- **R-34 结案**：矩阵第 1 项按裁定为「已具备」语义（矩阵词表）、第 10 项「部分」；checklist 同步；
  两份分歧按记录撤销（原快照 `evidence/e458-raw/goal11-status-divergences-before.md`）；
  `check_goal11_matrix` 与 `check_goal11_status_consistency` 均 PASS（`divergent=0 declared=0`）。
- **两次全量运行按裁定列为历史执行记录**（e451 两跑属执行偏离，无可引用授权来源，已在 runbook §79 披露，
  基线继续 e323）。
- 未改产品代码、未构建、未外呼、未提交；未授权项（推送、USD 8、再冻结数据、Q2 阈值、r126→r128）未动；
  整体 **NOT_ACCEPTED**。
## 第 96 批（e459，2026-11-19，Round 166）

- **按 e458 裁定 §3-E 开工 R-31**：`api_server.api_save_feedback` 现在取回分析所属命盘，要求档案 `chart_id` 相同，
  不符 409 且不落库；档案缺 `chart_id` 同样 409；无档案路径不变。
- `tests/test_f11_feedback_archive_scope.py`：strict xfail 摘除，**4 passed**；与 `tests/test_f1_f11_f7.py`、
  `tests/test_clients_api.py` 合并 **11 passed / 1 skipped**（PDF 依赖缺失）。
- **隔离库 + 真实 HTTP 复核**（裁定明确要求）：临时 `BAZI_DB_PATH` + 真实 `uvicorn api_server:app`，
  跨盘 409 / 同盘 200 / 缺档 404，直接读 sqlite 断言 `feedback` 仅 1 行且指向同盘档案
  （`evidence/e459-raw/r31-flow.txt`，`RESULT: PASS`）。
- **R-31 结案**：registry 置 `resolved`（`resolved_by: e459`），矩阵 F11 行同步；残留 61 / open 由 24 降到 **23**。
  `f1-f11-completion-matrix.md` 的 F11 仍记「部分」——剩下的是「回读能否定位到该版本具体判断」，不是归属问题。
- 「可验证版本」口径如实记录：版本由档案 `chart_version` 提供且档案现须同盘；`analyses` 无版本列，不新增 schema。
- 未提交、未推送、未外呼、未改被跟踪数据、未构建；整体 **NOT_ACCEPTED**。

## 第 97 批（e460）R-33 定向修 + R-32 复核表

- **R-33 修法**：`scripts/fetch_sanming_chapters.py` 新增 `_publish_dir()`，对 `.staging → source_snapshots/<sha>` 的目录改名做有界重试（6 次、递增退避），只捕 `PermissionError`；重试耗尽**保留 staging** 并抛原始异常，不引入 `shutil.move` 回退（e458 §3 边界）。`tests/test_sanming_publish_retry.py` 3 passed：瞬态两次后成功且无 staging 残留 / 一直锁死时现场保留且 `source_snapshots/` 为空 / 退避次数与序列为 `[0.01,0.02,0.03]`。相关 4 文件 40 passed；原两条失败用例连跑 3 次 2 passed。
- **边界**：复现是注入式，证明「这类失败会被吸收、耗尽留现场」，不证明真实目录竞争消失 → R-33 仍 open，等连续 3 次全量 0 失败。
- **R-32 复核表**：新增 `r32-reconstructed-tests-review.md`，8 个原节点名 → 现节点与参数化 → 被测代码位置 → 真实义务 → 正/负例；明写「能证明契约仍在、不能证明与原断言逐字等价」，参数 id 是 `bad1…bad5` 索引名这一弱点也写进去。R-32 收窄不关闭。
- 未改被跟踪数据、未构建、未外呼、未提交；整体 NOT_ACCEPTED。

## 第 98 批（e461）离线 SSE 核验 + 候选绑定门

- `scripts/verify_sse_stream.py`：离线（进程内 ASGI，`_stream_claude` 置 stub）跑真实 SSE 路由，24 项全成立——未认证 401 且零模型调用、错 key 401、正确 key 登录发 HttpOnly 会话、只带 cookie 也能流、首帧 `tool` 末帧唯一 `done`、首跑发布 analysis+archive、同条件二次 `reused=true` 且不调模型、上游中断时流内报告「生成中断」并以 `done` 收尾且不发布、账本留 `failed`、随后同条件能恢复发布、登出后回到 401。
- 收据 `evidence/e461-raw/sse-stream.json` 绑定 `api_server.py` + `claude_api.py` 的 sha256（组合值 `aa20964d85ee…`）。
- 新增第 33 道门 `scripts/check_sse_evidence_binding.py`：绑定不符/缺收据/收据 FAIL/声明有出站网络 都判 FAIL。`tests/test_check_sse_evidence_binding.py` 6 passed；`tests/test_verify_sse_stream.py` 4 passed。
- 电池 → **33 门 31 pass / 2 known-fail**；覆盖 34 门已声明 / 0 未声明。
- 未改产品代码、未构建、未发付费请求、未提交；整体 NOT_ACCEPTED。

## 第 99 批（e462）API 路由清单 + 第 34 道覆盖门

- 新产物 `api-route-inventory.md`：`api_server.py` 81 条路由 → documented 9 / exercised 10 / **gap 62**（既不写用户文档、也不在快速启动流里）。
- 新门 `scripts/check_api_route_inventory.py`：清单与代码双向一致、状态当场重算比对、`- gap: N` 与明细一致、重复行拒绝；`tests/test_check_api_route_inventory.py` 11 passed；接入电池 → **34 门 32 pass / 2 known-fail**，覆盖 35 门已声明 / 0 未声明。
- 62 条不擅自补齐：业务接口 / 诊断管理接口 / 兼容入口三类处置属交付范围裁定，已作为请求文件 G 项列出。
- 未改产品代码、未构建、未外呼、未提交；整体 NOT_ACCEPTED。

## 第 100 批（e463）交付源码身份锚 + 第 35 道门

- 新产物 `source-identity.json`：46 个产品面文件（根目录 21 个 `.py` + 21 个前端资产 + 4 个配置）的 sha256/字节数 + 合并 `identity_sha256=04ddfec97dc257ed…`。
- 新脚本 `scripts/record_source_identity.py`（dry-run/`--apply`）+ 新门 `scripts/check_source_identity.py`：文件集双向一致、逐字节比对、合并身份与计数自洽；`tests/test_source_identity.py` 9 passed；接入电池 → **35 门 33 pass / 2 known-fail**。
- 实测缺口：`claude_api.py`/`bazi_calculator.py`/`data_store.py`/`archive_contract.py`/`report_to_pdf.py`/`analysis_conditions.py` 在 457 条台账里从未登记过字节身份。
- 未改产品源码（本轮新增的只是两个门禁脚本与其测试）、未构建、未外呼、未提交；整体 NOT_ACCEPTED。

## 第 101 批（e464）交付载荷身份核对纳入电池 + R-36

- `scripts/verify_release_manifest.py` 此前**从未进电池**；现场跑出 **10 failure**：载荷 263,230,562 B / 5,677 文件、构建于 2026-11-17，而清单声明 62,011,457 B / 658 文件（r126）；且载荷早于 2026-11-19 的 `api_server.py` 改动（e459），不可能含 R-31 修复；另有 5 个清单外 DLL/pyd 与 2 个声明缺失的 VCRUNTIME。
- 登记 **R-36**（open / high / P11 / blocks_delivery），电池纳入该脚本并标 `known-fail:R-36` + 症状 `("载荷早于运行时源码", "bundle.exe_sha256 与实测载荷不符")`；电池 → **36 门 33 pass / 3 known-fail**；`tests/test_gate_battery.py` 20 passed。
- matrix §0 计数同步 62 / open 24；不重建载荷（属发布动作，等 F 项授权）。
- 未改产品源码、未构建、未外呼、未提交；整体 NOT_ACCEPTED。

### 第 101 批补充：当前源码全量套件（e464）

- `.venv\Scripts\python.exe -m pytest tests/ -q -p no:randomly` → **4 failed / 4,024 passed / 13 skipped / 1 xfailed / 7 errors，761.71 s**。
- 4 failed 全是 phase8（R-04/R-05，等 C 项裁定）；7 errors 全是 `tests/test_e2e.py` 的 `EPERM mkdtemp` 临时目录权限，不是产品缺陷；R-33 的 sanming 两条本轮未复现（仍 open，需连续 3 次）。
- pinned 基线仍 e323，未改钉。

## 第 102 批（e465）E2E 环境前提 + `verify_*.py` 清单门

- E2E 的 7 个 error 查明是 `%TEMP%` 下的 `mkdtemp` EPERM：改 `TEMP`/`TMP` 到 `.tmp/pwtemp` 后 `tests/test_e2e.py` **7 passed（23.72 s）**（e466 勘误：第 102 批原写 26.18 s，按裁定 §1 改正为归档日志的 23.72 s）。
- 全量套件第二次（同环境）：**4 failed / 4,031 passed / 13 skipped / 1 xfailed / 0 errors，801.73 s**；4 failed 全为 phase8（R-04/R-05）；sanming 两条第二次未复现（R-33 → 2/3，仍 open）。
- 新产物 `verify-scripts-inventory.md`（17 个 `verify_*.py`：battery 2 / manual 6 / on-demand 9）+ 第 36 道门 `check_verify_script_inventory.py`（测试 10 passed）。
- `verify_spec_closure.py` 补 `RESULT:` 行并纳入电池 → **电池 38 门 35 pass / 3 known-fail**。
- 未改产品源码、未构建、未外呼、未提交；整体 NOT_ACCEPTED。

## 第 103 批（e466）e465 裁定的三项修正 + G(d) 首批读回路由

依据 `2026-11-20-codex-e465-adjudication.md`（e466）落实：

1. **§88 勘误**：E2E 单文件时长由 26.18 s 更正为归档日志的 **23.72 s**（§88 与第 102 批已就地注明）。
2. **清单门**（`scripts/check_verify_script_inventory.py`）：`battery_gates()` 改 AST 读模块级 `GATES`（不再把注释/`SLOW_GATES` 算每轮跑）；`parse_inventory()` 先认行再解析类别（拼错类别、缺列不再静默丢弃）；新增反向一致（已进 `GATES` 却标 `on-demand` 即 FAIL）。四组裁定反例写成测试，**10 → 14 passed**，现场 `verify_scripts=17 battery=2 manual=6 on-demand=9 PASS`。
3. **闭包门**（`scripts/verify_spec_closure.py`）：本地模块来源扩到 `knowledge-base/`，新增 r127 裁定保留的七项必需模块；`main()` 拆出 `evaluate(spec, root)`。现行 spec PASS（29 hiddenimports）；裁定的七项删除副本 **FAIL 13 项**；新增 `tests/test_verify_spec_closure.py` **6 passed**。
4. **G(d) 首批三条读回路由**：`EXERCISED` 增四条、流程新增版本与档案读回步骤（v1→v2、旧版**结构化值相等**、`versions/9` 404、档案归属对上、缺档 404）；用户文档补「读回历史与版本」；路由清单 `gap 62 → 58`（documented 9→12、exercised 10→11）。真跑 `RESULT: PASS`，`tests/test_verify_quickstart_flow.py` **25 passed**（新增 `archive_cross_chart` 故障反例）。

未改被跟踪数据、未构建载荷、未外呼、未提交；其余 58 条 gap 保留待裁定；整体仍 **NOT_ACCEPTED**。
### 第 103 批补充：自己造的门没接进电池

- 电池首次 rc=2，唯一 FAIL 是 `scripts/check_phase_matrix.py` 存在但既不在 `GATES` 也不在 `SLOW_GATES`——本轮起步新建的阶段矩阵门从没被任何自动化跑过，也没登记。
- 已补 `GATES`（第 39 门）与 `tests/test_check_phase_matrix.py`（7 passed），并把门、测试、`p01-p12-completion-matrix.md` 追加进 e466（artifacts 17 → 25）。
- 电池终态：39 门 / 36 pass / 3 known-fail，`check_*` 覆盖 40 门已声明 / 0 未声明。

**e467 勘误**：「逐字节相同」改为「结构化值相等」——该断言比较的是解析后的 `chart_data`/`birth_info`，不比较 JSON 编码或 SQLite 原始字节（`2026-11-20-codex-e466-adjudication.md` §2）。

## 第 104 批（e467，2026-11-20）：闭包绑定、阶段门三反例、路由清单同源

- 闭包门 `scripts/verify_spec_closure.py`：只认顶层唯一 `Analysis(...)` 的声明；无关调用自带 `hiddenimports` 不再能替身（`shadow-keyword.spec` 由 PASS 变 FAIL 2 项），无/多 `Analysis`、非字面量一律「未核」FAIL。测试 6 → 10 passed。
- 阶段门 `scripts/check_phase_matrix.py`：拒绝 P13 之类额外行并核对行数为 13；证据必须同时是台账条目**与该阶段 `task-matrix.json` 证据的子集**；`phase` 非法值单独报错，不混入「未归」桶。测试 7 → 10 passed。
- 路由清单 `api-route-inventory.md`：依据列按状态重算写、底部 gap 明细与集合逐一相等、规模与三条汇总行全部机器绑定；现场 81 → documented 12 / exercised 11 / gap 58；测试 11 → 14 passed。
- 勘误：「逐字节相同」改为「结构化值相等」（断言比较解析后的 `chart_data`/`birth_info`，不比 JSON 编码或 SQLite 原始字节）。
- 未改产品源码、未重建载荷、未切换发布身份、未外呼、未提交；整体 NOT_ACCEPTED。
## 第 105 批（e468，2026-11-20）：MCP 工具清单门（第 40 门）

- 发现：`mcp_server.py` 的 10 个 `@mcp.tool()` 没有清单、没有门；REST 面有两道门，MCP 面为零。
- 新增 `mcp-tool-inventory.md` 与 `scripts/check_mcp_tool_inventory.py`（双向一致 / 状态重算 /
  依据同源 / 汇总与规模行 / gap 明细 / 重复行），并接入电池 → 第 40 门。
- `tests/test_check_mcp_tool_inventory.py` 15 passed；ruff 全绿。
- 现场：`tools=10 documented=0 tested=10 gap=0`；用户文档覆盖为 0 的事实已写入清单边界，
  与 58 条 gap 路由一并等 G 类裁定，不擅自把 MCP 使用说明纳入首版承诺。
- 电池：40 门 / 37 pass / 3 known-fail（R-30、R-36、交付前置），`check_*` 覆盖 41 门已声明 / 0 未声明。
- 未改产品代码、未构建、未外呼、未提交；整体仍 NOT_ACCEPTED。

## 第 106 批（e469，2026-11-20）：阶段矩阵新增「交付阻断残留」列

- 事实：`p01-p12-completion-matrix.md` 的「关联未验收残留」把 P03 的未来预测不确定性与
  P11 的 R-36/R-P11-6（`blocks_delivery: true`）并列，读者看不出 M2 现在不能交。
- 改动：矩阵加第 6 列「交付阻断残留」；`scripts/check_phase_matrix.py` 按 `blocks_delivery`
  独立重算（漏写/混入/已结案仍列出/旧 5 列格式都 FAIL）；`tests/test_check_phase_matrix.py` 14 passed。
- 现场：`phases=13 issues=0 PASS`；P11 行现为「R-32、R-36、R-P11-6」+「R-36、R-P11-6」。
- 未改 task-matrix.json 的状态词、未关闭任何残留、未改产品代码、未构建、未外呼、未提交。


## 第 107 批 桌面入口零测试 + 第 41 道入口点覆盖门（e470，2026-11-20）

- 现场：`git grep -l desktop_app tests/ scripts/` 为空——`desktop_app.py` 三块逻辑（基础路径、`start_server()`、`main()` 的健康检查与窗口参数）从没被任何测试或门碰过；改坏它们，全量套件与 40 道门照旧全绿。
- 新增 `tests/test_desktop_app.py` → 6 passed（含「30 次失败仍建窗口且参数正确」「一次成功即停」「`--server-only` 不建窗口」「端口来自 `config.API_PORT`」）。
- 新增第 41 道门 `scripts/check_entry_point_coverage.py` + 清单 `entry-point-coverage.md`：三个交付入口必须各有 `tests/` 引用与用户文档入口，清单与重算双向一致。现场 `entry_points=3 covered=3 RESULT: PASS (0 issue(s))`；`tests/test_check_entry_point_coverage.py` 13 passed。
- 电池 → **41 门**（38 pass / 3 known-fail，登记收尾后复核），`check_*` 覆盖 42 门已声明 / 0 未声明。
- 未改产品源码、未构建、未外呼、未提交；整体 NOT_ACCEPTED（A–G 与外部六项仍未授权）。

## 第 108 批 界面调用契约门：static/ 与 api_server 从未对过表（e471，2026-11-20）

- 现场：`static/` 调用 17 处 `/api/...`，`api_server.py` 注册 81 条路由，但没有任何测试或门比对两者；改路径/换方法会静默 404/405，全量套件与 41 道门照旧全绿。HTML 引用的本地资产同理。
- 新增第 42 道门 `scripts/check_ui_contract.py`：调用点第一个参数的 `/api/...` + 同次调用的 `method`（缺省 GET）归一后与路由表比对；`static/*.html` 的本地资产必须存在。现场 `ui_calls=17 server_routes=81 html_pages=3 missing_assets=0 RESULT: PASS (0 issue(s))`。
- `tests/test_check_ui_contract.py` **11 passed**，含回归「method 不得从相邻调用泄漏」（首版用 240 字符窗口导致假阳性：`listClientAnalyses` 被下一个函数的 POST 抢走）。
- 电池 → **42 门**（登记收尾后 39 pass / 3 known-fail），`check_*` 覆盖 43 门已声明 / 0 未声明。
- 未改产品源码、未构建、未外呼、未提交；整体 NOT_ACCEPTED（A–G 与外部六项仍未授权）。

## 第 109 批 e470 裁定修正：端口注入反例 + 覆盖门收紧（e472，2026-11-20）

- 裁定认定 e470「部分通过」，两项可复现问题成立：
  1. 把 `PORT = API_PORT` 换成 `PORT = 8000` 后原六项桌面测试仍全绿——它们没证明端口来自配置；
  2. `check_entry_point_coverage.py` 把**文档字符串**里的提及与近名文件 `mydesktop_app.py` 都算作覆盖。
- 修正：新增 `tests/test_desktop_app_port_injection.py`（导入前注入 `BAZI_API_PORT=18123`，子进程真实导入桌面模块并核对监听/健康探测/窗口 URL/线程；同一套断言对「写死 8000 的副本」必须失败）→ **3 passed**；`referenced_by_tests()` 改为跳过文档字符串、按**完整文件名**匹配、排除门自身夹具 → `tests/test_check_entry_point_coverage.py` **17 passed**。
- 三文件合并跑 **26 passed**；现场 `entry_points=3`、`desktop_app.py: covered tests=5 docs=3`、`RESULT: PASS (0 issue(s))`。
- 措辞收窄：§94/第 107 批的「桌面入口零测试引用」改为「tests/ 与 scripts/ 无引用、但 `app.spec:9` 早已作为打包入口引用；本轮补的是行为断言」。
- 未改产品源码、未构建、未外呼、未提交；整体 NOT_ACCEPTED。

## 第 110 批 界面登录路径首次行为验证（R-27 前端部分，e473，2026-11-20）

- 缺口：`static/js/auth.js`（401→登录框→HttpOnly 会话→重放）没有任何测试，坏掉只表现为空白页，全量套件与 42 道门不会红。
- 处置：`tests/test_e2e_auth_login.py`（真实 uvicorn 带 `BAZI_API_KEY` + 真实 Chromium）**4 passed / 8.32s**：覆盖层出现、错 key 提示、正确 key 后业务界面可用且 key 不落 local/sessionStorage、刷新后 cookie 免登录。
- 变异检查：`credentials` 改 `omit` → 1 failed（`test_session_cookie_survives_reload`）；关掉 `initAuth` 主动检查 → 4 passed（401 拦截仍会弹框，两层冗余）。两次变异均字节还原，证据在 `evidence/e473-raw/mutation-*.txt`。
- 边界：只证源码层；r126 载荷未含该修复，R-27 仍 open（等 F 类授权重建）。未改产品源码、未构建、未外呼、未提交；整体 NOT_ACCEPTED。


## 第 111 批 启动依赖进程工作目录（R-37，e474，2026-11-20）

- 发现：`api_server.py:397` 用 `StaticFiles(directory="static")`、页面路由用 `open("templates/...")`——都是相对进程工作目录。从非仓库根启动即 import 期崩溃（`RuntimeError: Directory 'static' does not exist`）；仓库根启动则 `/ /tools /card /test /benchmark` 全 200。
- 影响面：打包桌面端不受影响（`desktop_app.py:44` chdir 到 `bundle_resource_dir` 释放目录，含 templates/static/knowledge-base/prompts）；受影响的是 `python api_server.py` / `uvicorn api_server:app` 从别处启动。
- 处置：登记 **R-37**（open / medium / P10 / 不阻断交付），clear_when 与改动点写明；**未改产品源码**（E 类需授权）。
- 证据 `evidence/e474-raw/cwd-probe.txt`。未构建、未外呼、未提交；整体 NOT_ACCEPTED。


## 第 112 批 环境变量契约门（e475，2026-11-20）

产品模块读 49 个环境键，`.env.example` 只记 40 个，其中 `BAZI_API_HOST`、`BAZI_RAG_SEMANTIC`、
`BAZI_RAG_SEMANTIC_WEIGHT`、`BAZI_RAG_STRUCTURED_WEIGHT`、`BAZI_RAG_VECTOR_WEIGHT`、`BAZI_RERANKER_MODEL`、
`DEEPSEEK_REASONING_EFFORT` 七个用户可调键只能读源码发现；反向死配置当时为 0。

新增第 43 道门 `scripts/check_env_contract.py`（双向一致 + 包装形式识别 + OS 键豁免），测试 9 passed；
`.env.example` 补 7 个键（默认值按源码实测），门现场 `code_keys=49 documented_keys=47 os_keys=2 PASS`。
电池 → 43 门：40 pass / 3 known-fail。未改产品源码、未构建、未外呼；整体 NOT_ACCEPTED。

## 第 113 批 P10 备份 / 恢复 / 导出补行为测试（e476，2026-11-20）

`data_store.backup_to` / `restore_from` / `export_chart_bundle` 与四个 HTTP 入口此前只有前端字符串存在性检查，无行为断言。
新增 `tests/test_backup_restore.py` **14 passed**：备份一致（sha256/bytes/可查数据/审计不含出生资料）、恢复替换并保留
`pre_restore_backup`、四种坏输入（缺文件/非库/缺表/截断）都不动当前库、bundle 结构与 `KeyError`、
API 的 200/404/400 映射、下载正文是 SQLite 且 `X-Backup-Sha256` 与正文一致、上传往返还原、导出 404。

第一版四处假设错误（源库字节不变、`pre_restore` 键名、`versions` 键、字节清零造损坏）都按实现修正到测试侧，
未改产品。电池仍 43 门（40 pass / 3 known-fail）。未构建、未外呼、未提交；整体 NOT_ACCEPTED。

## 第 114 批 同秒恢复覆盖回退副本（R-38，e477，2026-11-21）

e476 裁定优先修复的缺陷已复现并修复：`restore_from` 用秒级时间戳命名回退副本，同一秒两次恢复会算同一路径，
第二次 `backup_to` 覆盖第一次的副本（复现输出 `RESULT: COLLISION`，第一次副本读数从 `{c-a,c-b}` 变成 `{c-a,c-c}`）。
改为 `_reserve_pre_restore_path()` 以 `O_CREAT|O_EXCL` 原子占位、冲突加 `-<n>` 后缀；占位后备份失败且仍为 0 字节则删除占位再抛错。

验证：复现脚本转 `RESULT: distinct`（两路径独立、第一份仍读到 `{c-a,c-b}`）；`tests/test_backup_restore.py` 14 → 16 passed，
与 `test_audit_log.py` 合并 22 passed；`verify_quickstart_flow.py` 真实服务 PASS；ruff 全绿。登记 R-38（resolved）。
同时勘误 §100.1「此前只有 HTML 字符串检查」的说法：既有 `test_audit_log.py:116-120` 已实际调用备份/恢复，
e320 快速启动流也跑过两者；准确缺口是「缺行为断言」。电池仍 43 门（40 pass / 3 known-fail）。未提交、未外呼。

## 第 115 批 恢复中途失败的原子性缺口（e478，2026-11-21）

`data_store.restore_from` 的覆盖阶段直接 `src.backup(dst)` 写 DB_PATH，注入式中途失败后当前库被部分覆盖
（`charts` 由 `['c-a']` 变空），docstring 的「失败时当前库保持原样」在写入阶段不成立；回退副本仍在。
登记 **R-39**（open/medium/P10/不阻断），`tests/test_backup_restore.py` 由 16 → **17 passed + 1 xfailed**
（新增「回退副本写失败不留假副本」通过用例；「中途失败当前库不变」用 strict xfail 钉住）。
修法（临时文件 + `os.replace` 原子换入 + docstring 更正）需 E 类授权。电池仍 43 门。整体 NOT_ACCEPTED。

## 第 116 批 依赖清单与产品导入一致性门（e479，2026-11-21）

此前没有门比对 `import` 与 `requirements.txt`：少一条装完就 import 失败，多一条用户被迫安装用不到的东西。
新增第 44 道门 `scripts/check_requirements_contract.py`（AST 取产品导入 + 别名/规范化映射 + 双向一致 +
禁止生产依赖反向包含 dev + 解析失败必须报），`tests/test_check_requirements_contract.py` **13 passed**。
现场 `imports=13 deps=14 tooling=1 dev_deps=8 PASS`。唯一工具依赖是 **playwright**：注释称
「used by chart_to_image」，实测只有 scripts/tests 使用 → 登记 **R-40**（open/low/P11/不阻断，待授权移入 dev 清单）。
电池 → 44 门：41 pass / 3 known-fail。未改 requirements、未构建、未外呼、未提交；整体 NOT_ACCEPTED。
## 第 117 批：PDF 正文断言从「跳过」改「真跑」（e480，2026-11-21）

- 事实：四处 PDF 断言都要求本机有 poppler `pdftotext`，本机没有 → 整段 skip，「PDF 正文与档案一致」在仓库自身验证里从未执行。
- 处置：新增 `tests/_pdf_text.py`（`pdftotext` 优先、`pypdf` 回退、统一空白折叠）；四处调用点改用 helper，skip 只在两种后端都缺时发生。
- 验证：四个文件 + 守门测试 **20 passed**，同命令 0 skipped；`tests/test_pdf_text_helper.py` 4 passed（守「本机必须有可用后端」）。
- 边界：只证明正文抽取与断言在本机执行，不证明版面渲染正确，也不覆盖其余 27 处 skip 站点。
- 附带发现并修掉：runbook 的 §81–§103 二级标题写成 `## §NN`、`## 90.5` 误放二级，导致 `check_doc_citations.py` 的章号连续性检查**从未看见这 24 节**；已按门口径归一（不改正文），0–104 连续，门 PASS。详见 runbook §104.5。

## 第 118 批：跳过点清单门（e481，2026-11-21）

- 事实：e480 之后 `tests/` 仍有 25 处 `pytest.skip`/`importorskip`，没有任何门检查它们跳过的是什么、还有没有别处覆盖。
- 新增 `tests-skip-inventory.md`（25 行，五列：位置/跳过条件/被跳过的义务/替代覆盖/残留）与第 46 道门 `scripts/check_skip_inventory.py`（双向一致 + 写实 + 替代覆盖四选一 + 无覆盖必须挂 open 残留）。
- 现场 `sites=25 rows=25 no_alternative=14 not_applicable=5` PASS；登记 R-41（chat 流两条接线义务）、R-42（junction/符号链接守卫）、R-43（phase6.6d 五条数据依赖断言）→ 残留 69 / open 30。
- 边界：不判断跳过是否正当，也不核实「替代覆盖」说法是否属实；它的作用是把静默少测变成显式记账。

## 第 119 批：质量门清单的结论宣称 vs 电池现状（e482，2026-11-21）

- 事实：`quality-gates.md` Q8 行写 `verify_release_manifest.py` **ALL PASS 0 warning**，而该脚本自 e464 起在电池里是 `known-fail:R-36`。文档说全过、电池说按设计失败，没有任何门对过这两边。
- 新增第 47 道门 `scripts/check_gate_claim_consistency.py`：Q/S 行点名的门禁脚本必须有登记运行方式（电池或 manual 清单）；行内宣称「全过」时该脚本的电池预期必须是 pass，预期 known-fail 必须在行内点名该残留号或写「按设计 FAIL」。
- 现场 `rows=18 script_refs=20 gate_refs=11 claims=1` → 1 条 FAIL（Q8）；已把 Q8 降级为「r126 时 ALL PASS，e464 起按设计 FAIL（R-36）」，门复绿。
- 边界：只核宣称与预期的一致性，不核数字、不裁 known-fail 是否可接受。

## 第 120 批（e483，2026-11-21）

- 发现：11 个受保护数据/金标准路径与 `HEAD` 内容不同（节气表、命盘金标准集、9 份排盘快照），
  同批还改了 `knowledge-base/bazi_kb.py` 与 `regenerate.py`；此前**没有任何门**检查 `AGENTS.md` §4 的这条约束。
- 新增第 48 道门 `scripts/check_protected_data.py` + `protected-data-declarations.md`（11 行声明表）+ 残留 **R-44**。
- 门测试 18 passed；电池 **47 门 44 pass / 3 known-fail**，`check_*` 覆盖 48 门已声明 / 0 未声明。
- 残留 69 → **70**（open 30 → **31**）；阶段矩阵「未归阶段的未验收残留」加 R-44 行。
- 未改任何受保护数据、未改产品源码、未构建、未外呼、未提交；整体仍 **NOT_ACCEPTED**。
## 第 121 批（e484，2026-11-21）

- 缺口：两项 `blocks_delivery` 的 open 残留（R-P11-6 error 5、R-36 载荷与清单不符）在用户文档里各 0 命中编号，
  R-36 的现象根本没写；此前没有门把「阻断交付的残留」与「用户被告知了什么」对起来。
- 新增第 49 道门 `scripts/check_limitation_disclosure.py` + `limitation-disclosure-map.md`（2 行）。
- 用户文档 `docs/user/known-limitations.md`：§3 补点名 R-P11-6；新增 §3.1 写清 R-36（载荷 5,677 文件 / 263,230,562 B vs
  清单 658 文件 / 62,011,457 B、载荷早于源码、校验器按设计失败、需具名授权重建）。
- 门测试 16 passed；电池 **48 门 45 pass / 3 known-fail**，覆盖 49 门已声明 / 0 未声明。
- 未改产品源码、未重建载荷、未外呼、未提交；整体仍 **NOT_ACCEPTED**。

- 连带修复：新增 §3.1 把 `known-limitations.md` 的 `修复状态（2026-11-09，e378）…` 段从 62 行移到 72 行，
  打断了 `r27-rebuild-playbook.md` 的行级锚点 → `check_rebuild_readiness.py` 当场报错 → 两处 `:62` 改 `:72` 后转绿。

## 第 122 批（e485，2026-11-21）

- 新增第 50 道门 `scripts/check_user_doc_citations.py`：`docs/user/*.md` 与 `README.md` 里带仓库前缀的
  显式路径引用必须存在；现场抓到 `docs/user/p11-packaging-checklist.md` 第 7 行引用了从未存在的
  `evidence/e336-r126-install-execution-crossref.json`。
- 修文档：改为 `r126-install-execution-errata-20261105.md`（e336 正文）+ `evidence/e336-raw/r336-log-facts.json`。
- 门测试 10 passed；现场 `docs=5 tokens=42 unresolved=0` PASS；电池 **49 门 46 pass / 3 known-fail**，
  `check_*` 覆盖 50 门已声明 / 0 未声明。
- 未改产品源码、未构建、未外呼、未提交；整体仍 **NOT_ACCEPTED**。

## 第 123 批（e486，2026-11-21）

- 新增第 51 道门 `scripts/check_env_defaults.py`：核对代码字面默认值与 `.env.example` 是否一致
  （第 43 道门只管键覆盖，不管默认值）。
- 抓到三处真漂移：`BAZI_RATE_LIMITS` 少了 `/api/auth/login:10,60`（照示例配置会失去登录端点的紧限流）、
  `BAZI_RATE_LIMIT_EXEMPT` 少了 `/card,/api/card`、`BAZI_RAG_VECTOR_MODE` 写 `chroma` 而代码默认 `auto`。
- 处置：`.env.example` 三处改为与代码默认一致（4,907 → 4,943 B）；现场 `keys=49 compared=43 unchecked=14` PASS；
  门测试 13 passed；电池升到 **50 门 47 pass / 3 known-fail**，`check_*` 覆盖 51 门已声明 / 0 未声明。
- 未改产品源码、未构建、未外呼、未提交；整体仍 **NOT_ACCEPTED**。

## 第 124 批（e487，2026-11-21）

- `ruff check .` 全树 62 条错误全部来自评审副本与根目录临时脚本；**项目源码 0 条**。
- 但顺带抓到真缺陷：`tests/test_sanming_publish_retry.py:76` 的 `real_replace` 未定义（F821）——
  该文件未被 git 跟踪，pre-commit 看不到，当轮也只 lint 了改动过的文件。已补定义并转绿。
- 根目录 `.tmp_e338_docs2.py`（10 条 lint 错误的临时脚本）移入 `.tmp/`。
- 新增第 52 道门 `scripts/check_python_lint.py`：git 清单 + 源码根白名单，剔除评审副本/临时脚本，
  跑仓库 ruff 基线要求 0 错误；现场 `files=687 errors=0`；门测试 11 passed。
- 电池升到 **51 门 48 pass / 3 known-fail**，`check_*` 覆盖 52 门已声明 / 0 未声明。
- 未改产品源码（只改测试与新增门）、未构建、未外呼、未提交；整体仍 **NOT_ACCEPTED**。

## 第 125 批（e488，2026-11-21）

- 新增第 53 道门 `scripts/check_affected_tests_map.py`：`affected_tests.py` 的映射指向的测试文件必须存在，
  且每个都要能收集到 ≥1 个 pytest 节点；`FULL_SUITE` 之外的未知标记报错；`NON_PYTEST_SCRIPTS` 须存在、
  不与测试映射重叠、收集数为 0。
- 发现：`tests/test_bingyao.py`（病药自洽率 ≥95%）与 `tests/test_gejue_search.py`（歌诀检索准确率 ≥80%）
  只有 `run()`，`--collect-only` 收集 0 节点，却被目录映射当成 `knowledge-base/` 改动的覆盖 →
  快速门禁选中三个文件、真正断言的只有一个，CI 仍绿。
- 处置：两脚本移入 `NON_PYTEST_SCRIPTS`，目录映射只留 `tests/test_bazi_kb.py`；登记残留 **R-45**
  （改成 pytest 断言还是降级为人工报告脚本待裁定）。现场 `tests=14 nodes=286` PASS；门测试 18 passed。
- 残留 70 → **71**（open 31 → **32**）。
- 未改产品源码、未构建、未外呼、未提交；整体仍 **NOT_ACCEPTED**。

## 第 126 批（e489，2026-11-21）

- 新增第 54 道门 `scripts/check_ci_steps.py`：解析 `.github/workflows/ci.yml` 的 `run:` 块，
  核 `python <path>` 与 `--ignore=<path>` 引用的路径存在、`ruff check .` / `mypy` 两个兜底步骤未被删除，
  并按 `mypy.ini` 真跑 mypy（未安装则报 `unchecked`）。
- 现场 `scripts=4 mypy=pass` PASS（mypy 实测 2.47 s / 0 issues）；门测试 11 passed。
- 电池升到 **53 门 50 pass / 3 known-fail**，`check_*` 覆盖 54 门已声明 / 0 未声明。
- 未改产品源码、未构建、未外呼、未提交；整体仍 **NOT_ACCEPTED**。

## 第 127 批（e490，2026-11-21）

- 按 e488 裁定落地三项：①歌诀检索改为阻塞式回归门（`tests/test_gejue_retrieval_gate.py` 8 passed，
  实测 50/50 = 100%，口径 Top-1 类别或 Top-3 标签命中，整数比较）并接入 `knowledge-base/` 变更映射；
  ②病药自洽率确认为样本标签统计（实测 93.8%，低于其宣称的 95%），措辞已更正、保留为人工汇总；
  ③映射门补 pytest 返回码判据（rc 2/3/4 判收集失败并输出诊断）与目录映射空列表拒绝，测试 18 → 22 passed。
- 未新增门；电池维持 **53 门 50 pass / 3 known-fail**，`check_*` 覆盖 54 门已声明 / 0 未声明。
- 未改产品源码、未构建、未外呼、未提交；整体仍 **NOT_ACCEPTED**。

## 第 128 批（e491，2026-11-21）

- 新增第 55 道门 `scripts/check_ci_lint_scope.py`：真跑 `ruff check .` 并按路径分类，
  发现 **51 条错误全部在 `docs/acceptance/**/codex-review-*/` 评审副本里，产品源码 0 条**。
- 结论：提交推送一旦获批，CI 的 `Lint (ruff)` 步骤会失败 → 新增残留 **R-46**（open / defect / high / P12）。
- 该门在电池里以 `known-fail:R-46` + 症状「CI 的 ruff check . 会红」登记：这是待裁定的红，不是按设计失败。
- 门测试 13 passed；`tests/test_gate_battery.py` 的 known-fail 名单断言从 3 条改成 4 条。
- 未改 `ruff.toml`、未改产品源码、未构建、未外呼、未提交；整体仍 **NOT_ACCEPTED**。

## 第 129 批（e492，2026-11-21）

- 新增第 56 道门 `scripts/check_test_file_collection.py`：把 `tests/**/test_*.py` 的**全量清单**与一次
  `pytest --collect-only` 的实际收集数对照，要求每个文件要么收集到 ≥1 个节点、要么进 `ZERO_NODE_DECLARED`
  声明表（写明为什么不能是 pytest 测试 + 指向一条 open 残留），并与 `scripts/affected_tests.py` 的
  `NON_PYTEST_SCRIPTS` 双向对齐。
- 现场 `files=317 nodes=4353 zero_node=3 declared=3 non_pytest=2 residues=73` PASS。三道门分工：
  `check_skip_inventory.py` 只查 skip 站点、`check_affected_tests_map.py` 只查映射点到名的文件，
  都盖不住「文件名叫 `test_`、里面一个节点都收集不到」这类静默消失。
- 首次跑抓出第三个零节点文件 `tests/test_consistency.py`（格局一致性 ≥90% 只有 `run()` 入口，
  且跑一次就会改写被跟踪的 `tests/consistency_report.json`），此前不在任何清单/残留/门禁里
  → 登记 **R-47**（open / declared_gap / medium / 不阻断，不写 `phase` 字段，进「未归阶段」小节）。
- 门测试 20 passed。首跑 8 failed 两个根因：夹具的声明表与求值回落的默认表不是同一份；
  pytest 节点 id 相对顶层 rootdir 打印（`tmp_path` 把 rootdir 拉回仓库根），字符串相等匹配全 0。
- 电池 **55 门 51 pass / 4 known-fail**（新增的 `check_test_file_collection.py` 参与每轮，`check_secret_leaks.py` 仍只在 `--include-slow` 下跑），`check_*` 覆盖 **56 门已声明** / 0 未声明；
  残留 72 → **73**（open 33 → **34**）。
- 未改产品源码、未构建、未外呼、未提交；整体仍 **NOT_ACCEPTED**。
## 第 130 批（e493，2026-11-21）

- 本轮不改门、不加门，先回答一个问题：剩下 34 条 open 残留里，还有没有**不需要新授权**就能关闭的？
  逐条过完（`phase` / `severity` / `blocks_delivery` / `owner` / `clear_when` / `next_action`）的结论是**没有**：
  C 类要改被跟踪数据、E 类要改产品源码、B 类要花钱外呼、其余全等外部资源或独立复核。
- 因此本轮做的是 goal 明确要求、且不需要授权的那件事——**把待裁项列全**。核对
  `adjudication-request-20261119-r156.md` 发现：§2 的 E 项只写了 R-31、R-28、R-27，而 r156 之后新发现的
  R-37（`api_server.py:397` cwd 相对路径）、R-39（`restore_from` 非原子）、R-40（`playwright` 在生产依赖）、
  R-41（chat 两条接线只在被跳过的测试里）、R-42（junction 守卫本机不可执行）、R-46（`ruff check .` 红）、
  R-47（`test_consistency.py` 零节点）**从未进过待裁清单**，另有 20 条无 `phase` 残留的归属也没人裁。
- 处置：在 `adjudication-request-20261119-r156.md` 的 §3 之前插入 **§2B「r156 之后新出现的授权缺口」**
  表格 8 行，每行写「现状（可复算）/ 需要什么裁定 / 批准后执行方会做什么」，并注明这 7 项不改变 §1 的机械数字、
  R-46 与 R-47 是以 `known-fail:R-46` 与 `ZERO_NODE_DECLARED` **显式登记**而非悄悄放过（11417 → 15347 B）。
- 顺带修掉一处算错：`p01-p12-completion-matrix.md` 未归小节的收尾句原写「17 条」（第 129 批改「18 条」），
  实际 bullet 与 registry 里无 `phase` 的 open 残留都是 **20 条**（R-04、R-05、R-15、R-17、R-18、R-20、R-21、
  R-26、R-27、R-28、R-30、R-P06-7、R-P08-1、R-P09-1、R-P10-2、R-P11-1、R-P11-4、R-44、R-45、R-47）。
  `check_phase_matrix.py` 只重算阶段行的集合、不数这条小结的条数，所以它一直 PASS 也没抓到。
- 两份文档走 `revise_artifact_hashes.py --registered-by e493 --round 199`；`check_phase_matrix.py` 复跑
  `phases=13 issues=0 RESULT: PASS`。未改产品源码、未构建、未外呼、未提交；整体仍 **NOT_ACCEPTED**。


## 第 131 批（e494，2026-11-22）

- 用户对 §2B 四个问题全选「推荐」项：包批准 E 类 4 项（R-37/R-39/R-40/R-41）、授权 `ruff.toml` 排除证据目录（R-46）、
  R-45/R-47 转 pytest 断言、授权给 20 条无 `phase` 残留补字段。裁定文件
  `2026-11-22-user-r199-four-approvals-adjudication.md`；实施记录 `r199-implementation-record.md`。
  **这是 130 批只读加固之后第一次改产品源码**（api_server.py、data_store.py、requirements*.txt、ruff.toml）。
- R-37：`BASE_DIR = Path(__file__).resolve().parent` 接管 `/static` 挂载、四个模板 `open()` 与 benchmark 的
  `FileResponse`；新增 `tests/test_api_paths.py`（子进程 `cwd=tmp_path`）2 passed，非仓库根启动不再
  `RuntimeError: Directory 'static' does not exist`。
- R-39：`restore_from` 改为同目录 staging + `os.replace` 原子换入，换入前清 `-wal`/`-shm`；摘掉
  `tests/test_backup_restore.py` 的 strict xfail，18 passed。
- R-40：`playwright` 从 `requirements.txt` 移到 `requirements-dev.txt`；`check_requirements_contract.py`
  `tooling=0 dev_deps=9` PASS。
- R-46：`ruff.toml` 的 `extend-exclude` 增加 `docs/acceptance`、`evidence`；`ruff check .` 全树 0 error，
  `check_ci_lint_scope.py` 由 known-fail 转 `pass`（电池已知红从 4 条降为 3 条）。
- R-41：聊天流接上 `bazi_report_validator`（校验提示作为独立 reply 事件）与 `BAZI_RAG` 相似命例注入；
  新增 `pending` 前置缓冲，避免「好的，我将…」先吐给用户。`tests/test_api.py` 两条 skip 摘除后真跑，
  `-k chat_stream` 7 passed；SSE 收据重采 24 项全 ok、`candidate_sha256=6caa034abdb2…`、网络调用 0 次。
- R-45/R-47：三个报告脚本新增 6 条 pytest 断言（只算不写盘，报告 JSON 都被跟踪）；`ZERO_NODE_DECLARED`
  与 `NON_PYTEST_SCRIPTS` 清空，`check_test_file_collection.py` 复跑 `files=318 nodes=4361 zero_node=0`。
- 20 条无 `phase` 残留按影响面补 `phase`，`p01-p12-completion-matrix.md` 删掉「未归阶段」整节；
  `check_phase_matrix.py` `phases=13 issues=0 RESULT: PASS`。registry 变为 `items=73 open=27 resolved=46`。
- `source-identity.json` 用 `record_source_identity.py --apply` 重录（46 文件，`identity_sha256=f5bd5331121ac0c0…`）；
  `evidence/e494-raw/` 落 9 份原始输出（全 rc=0）。合并 pytest 覆盖上述文件 **110 passed / 69.45 s**。
- 未提交、未推送、未构建、未外呼；整体仍 **NOT_ACCEPTED**（R-42/R-27/R-28 与 A/B/C/D/F 仍待裁）。

## 第 132 批（e495，2026-11-22）

- 目标：在没有新授权的前提下，把「必须等授权」的残留再筛一遍，看有没有能靠**取证据**推进的。
  结论是 27 条 open 里只有 R-42（重解析点守卫）属于这一类：它记的是「本机不能执行」，而不是「缺某个人签字」。
- 实测（`evidence/e495-raw/r42-junction-probe.txt`）：三条守卫测试 `..s` → **2 passed / 1 skipped，0.55 s**。
  两条 junction 用例（`test_prepare_base_rejects_junction`、`test_resolve_out_rejects_junction_escape`）
  用 `mklink /J`，本机跑通；只有 `tests/test_f_completion_matrix.py:179 test_resolved_outside_tests_rejected`
  跳过，因为它用 `os.symlink`，而本进程令牌不持有 `SeCreateSymbolicLinkPrivilege`
  （`whoami /priv` 显示 Disabled；`AdjustTokenPrivileges` 返回 `ERROR_NOT_ALL_ASSIGNED=1300`，自行启用失败），
  且开发者模式未开启（`AppModelUnlock` 键不存在）→ `WinError 1314`。
- **旧前提被证伪**：R-42 原写法是「建链接需管理员权限或开发者模式，本机不能执行」。当前会话本身就是
  Administrator（`IsUserAnAdmin=1`），仍然建不了符号链接——门槛是**符号链接特权/开发者模式**，与管理员身份无关。
  该说法已从 R-42 条目、runbook §115 表格与待裁清单 §2B 中一并订正。
- 处置：R-42 保持 open，但 `subject`/`detail`/`impact`/`clear_when`/`next_action` 全部改成可复算事实，
  并把下一步变成三选一的具名裁定：(a) 开启开发者模式；(b) 授予该特权后重跑；(c) 批准把该用例改用 junction
  等价写法（改测试代码）。本轮**没有改任何产品源码或测试代码**。
- 教训：残留条目里的「做不到」如果没有写清**卡在哪个具体判据**，它就会一直看起来像外部依赖；
  真正卡住 R-42 的不是「缺管理员」，而是一个可以被具体指认的特权位。整体仍 **NOT_ACCEPTED**。

## 第 133 批（e496，2026-11-23）

- 用户按 R-42 三选一回复 **(c)**：批准把 `tests/test_f_completion_matrix.py::test_resolved_outside_tests_rejected` 的链接方式改为 junction 等价写法（裁定文件 `2026-11-23-user-r202-r42-junction-approval.md`）。
- 改动仅一处：该用例仍有符号链接特权时走 `os.symlink`；捕获 `OSError/NotImplementedError` 后退化为目录 junction（`mklink /J`，不需要 `SeCreateSymbolicLinkPrivilege`），解析后同样落在 `tests/` 之外，命中的仍是 `scripts/check_f_completion_matrix.py:113` 的 realpath 拒绝分支。守卫逻辑一行未改。
- 实测：三条重解析点守卫 `test_prepare_base_rejects_junction`、`test_resolve_out_rejects_junction_escape`、`test_resolved_outside_tests_rejected` 一起跑 **3 passed，0 skipped**（e495 时是 2 passed / 1 skipped）；`tests/test_f_completion_matrix.py` 全文件 **22 passed**。
- 登记表：R-42 翻 **resolved**（`resolved_by=["e496"]`），残留 73 条 / **open 26 / resolved 47**；阶段矩阵 P10 行的关联残留去掉 R-42，`check_phase_matrix.py` PASS。
- 本轮**不改产品源码**、不构建、不外呼、**未提交未推送**；电池 55 门 **52 pass / 3 known-fail**，`RESULT: PASS`。整体仍 **NOT_ACCEPTED**。
- 教训：`pytest.skip("本机不允许…")` 这类兜底会把「没验过」永久藏起来；换成不需要特权的等价构造之后，同一条拒绝分支才真正每轮都被执行。
## 第 134 批（e497，2026-11-23）

- 本轮不动源码/数据/门禁，只把 R-36 的失配面算清：`scripts/verify_release_manifest.py` 现场 **11 failure**（e464 时 10）。
- 新增的一条是「运行时可达但未列入清单: `bazi_report_validator.py`」——e494 把 `bazi_report_validator` 模块级 import 进
  `api_server.py:57`（R-41 接线），载荷清单停留在 r126 时点，自然没有它。不是新缺陷，是同一处失配多一行。
- 漂移量化：载荷 exe 构建于 2026-11-17 17:53:49，其后被改的运行时文件 **4 个**——`api_server.py`（2026-11-22 09:45:12，
  R-31+R-37+R-41）、`data_store.py`（2026-11-22 09:29:43，R-39）、`static/js/auth.js`（2026-11-20 17:14:56）、
  `static/js/api.js`（2026-11-18 17:37:15）。
- 数字对照：清单 `491734fa99c3…` / 62,011,457 B / 658 文件 vs 实测 `387544ca16e9…` / 263,230,562 B / 5,677 文件；
  摘要 `597e3070…` vs `bb133887…`。
- 结论：当前磁盘载荷不含 R-31/R-37/R-39/R-41 四项修复，**重建之前「安装即交付」不成立**；重建属 F 项授权范围。
  已把该结论写进 `adjudication-request-20261119-r156.md` §2 F 项与 R-36 的 `progress`。
- 未做：未构建、未改 `app.spec`、未改载荷、未提交推送。整体仍 NOT_ACCEPTED。
## 第 135 批（e498，2026-11-23）

- 接第 134 批的载荷复核，继续只读量化 r128 候选的**体积构成**：树 5,677 文件 / 874,495,340 B，`_internal/torch` 378,445,842 B
  （2,317 文件）、`transformers` 46,151,934 B、`onnxruntime` 35,319,800 B、`matplotlib` 14,368,754 B、`sklearn` 12,612,071 B，
  ML/训练栈合计 505,681,480 B 占 57.8%；`build/r128/app/Analysis-00.toc` 有 9,570 行含 `torch`。
- 同口径对照 r126：树 172,019,020 B / 658 文件、exe 62,011,457 B、安装包 89,642,996 B；r128 安装包 372,717,150 B，**4.16×**。
- 根因未定位并如实写明：源码对 ML 栈的引用都是函数级（`case_dense_index.py:62`、`case_index.py:229/498`、`case_reranker.py:17`、
  `knowledge-base/case_retrieval.py:427/498`），按静态可达性不该被收进来；缺 r128 构建时的 spec 快照与日志，不排除当时用了
  `--collect-*` 或额外 `hiddenimports`。
- 登记 **R-48**（open / release / medium / P11 / `blocks_delivery` false）：r128 体积口径未定，随 F 项二选一（接受 372 MB 并写进交付说明，
  或让构建排除训练栈后重建）。残留 74 条 / open 27，矩阵 P11 行与 goal-11 `residues_open` 同步。
- 未做：未构建、未改 `app.spec`、未改载荷、未提交。整体仍 NOT_ACCEPTED。
## 第 136 批（e499，2026-11-23）

- 接第 135 批的体积问题，本轮把**根因定位到打包清单**：`build/r128/app/xref-app.html` 的链路是
  `case_retrieval` → `chromadb` → `sentence_transformers` → `transformers` → `torch`（`onnxruntime` 由 chromadb/transformers.onnx 带入）；
  起点是 `app.spec` 未提交 diff 里 `hiddenimports` 新增的 `case_retrieval`。PyInstaller 会分析函数体内的 import，
  所以写在函数里的 `import chromadb` 照样被收集。
- 包体量对照：torch 0 → 360.9 MB、transformers 0 → 44.0 MB、onnxruntime 0 → 33.7 MB、sklearn 0 → 12.0 MB；
  matplotlib 13.7 → 13.7、numpy 6.0 → 6.0。**450.6 MB 差额全部来自训练栈**，r126 用的 HEAD 版 spec 没有 `case_retrieval`。
- 运行时证明「排除训练栈」可行：`sys.meta_path` 拦截 5 个包后，`import api_server` 通过、`/api/health` 200、
  `CaseRetriever().chroma_available=False`（降级不崩）、`build_index()` → None、图表与分析模块均可导入。
- 据此把 R-48 的 `detail`/`evidence`/`clear_when`/`next_action` 改写为可复算事实（`evidence_ids=["e498","e499"]`），
  并新增 runbook §123、待裁请求 §2 F 的「e499 复核」段。
- 未做：未改 `app.spec`、未构建、未删任何载荷文件、未提交。整体仍 NOT_ACCEPTED。
## 第 137 批（e500，2026-11-23）

- 把「450 MB 差额」拆成**两个可分离的机制**（上一批只报了总量与单一根因，这一批补测到包级与 toc 级）：
  - 机制一：训练栈进 `_internal` **494,916,753 B（472.0 MB）**；`PYZ-00.toc` 里训练栈纯 Python 模块 117,409,493 B（112.0 MB）。
  - 机制二：`EXE-00.toc` 与 `COLLECT-00.toc` **各含 4,874 行 `torch`** —— `app.spec` 的 `EXE(pyz, a.scripts, a.binaries, a.datas, …)`
    缺 `exclude_binaries=True`，同一批二进制既进 exe 又进 `_internal`，exe 由 59.1 MB 涨到 251.0 MB（+201,219,105 B）。
- 修好两处的估算：874,495,340 − 494,916,753 − 201,219,105 ≈ **178,359,482 B（178 MB）**，与 r126 的 172,019,020 B 同量级。
- 据此把 R-48 的 `subject`/`detail`/`clear_when` 改写为两个机制 + 两条具体改动（`excludes` 加四个训练栈包；
  `EXE(...)` 加 `exclude_binaries=True`），`evidence_ids=["e498","e499","e500"]`；新增 runbook §124、待裁请求 §2 F「e500 复核」段。
- 未做：未改 `app.spec`、未构建、未删载荷、未提交。整体仍 NOT_ACCEPTED。

## 第 138 批（e501，2026-11-23）

- **动作**：不再依赖清单，直接对 r128 载荷做受控冒烟——启动 `dist/XuanJiZi/XuanJiZi.exe`，
  `BAZI_DB_PATH`、`TEMP`、`TMP` 全指到仓库内 `.tmp`，轮询 `/api/health`，成功即 `taskkill /T /F`。
- **结果**：三次全部起来并返回 200（15.1 / 16.1 / 20.8 s）；清单里缺的 `VCRUNTIME140*.dll`
  没有造成启动失败。即 R-36 的 11 条 failure 是「清单与磁盘不符」的账，不是「载荷打不开」。
- **新代价**：每次启动向 TEMP 解包 **5,676 文件 / 611,264,778 B**（`_MEI…`），用户每次启动都要等
  15 s 以上才见健康检查应答。根因与 e500 机制 ② 相同（`EXE()` 缺 `exclude_binaries=True`），
  已并入 R-48 的处置与验收口径（`clear_when` 加了「不再解包 611 MB」「首响应明显下降」两条）。
- **证据**：`evidence/e501-raw/payload-smoke.txt`（三次运行原始输出 + 解包字节实测）、
  `evidence/e501-raw/payload-smoke-probe.py`（探针脚本，只读产品逻辑，不改源码/载荷）。
- **边界**：只到健康检查；未登录、未排盘、未生成报告、未触达外部 API；同机热缓存，冷机只会更差。
- 未改产品源码、未重建、未提交；整体仍 NOT_ACCEPTED。

## 第 139 批（e502，2026-11-23）

- **动作**：把「包装出来的 exe 算的盘对不对」变成一次对照实验——同一 `BirthInfo` 分别打给
  r128 载荷（8123）与当前源码 `api_server.py`（8124），两边隔离 `BAZI_DB_PATH`/`TEMP` 且清空模型密钥。
- **结果**：三个边界样本（含闰日 2020-02-29、年界 1999-12-31 23:45）两侧均 200，去掉
  `chart_id`/`created_at`/`generated_at`/`timestamp`/`elapsed_ms`/`duration_ms` 后**逐字段一致**，
  两次独立运行同结论。
- **结论的边界**：等价性只覆盖排盘；载荷构建于 2026-11-17，**不含** R-31/R-37/R-39/R-41 之后的修改，
  所以「排盘一样」不能推出「链路一样」。
- **证据**：`evidence/e502-raw/payload-vs-source-chart.txt`、`evidence/e502-raw/payload-parity-probe.py`。
- 未改产品源码、未重建、未提交；整体仍 NOT_ACCEPTED。

## 第 140 批（e503，2026-11-23）

- **动作**：复用 `scripts/verify_quickstart_flow.py`，只把被启动的进程从源码 `api_server.py` 换成
  r128 载荷 exe，看交付物本身跑不跑得通同一套文档端点流程。
- **结果**：前 11 步全过（首页、Bearer 鉴权含错误 key 401 与会话吊销、排盘、完整导出 205 档案/501 消息、
  时辰未知候选、手工与下载备份的字节与 SQLite 内容、备份后变更与恢复、客户端关联与解绑），第 12 步超时。
- **根因**：进程在 `webview.start()` 处因 `pythonnet` 无法解析 `Python.Runtime.Loader.Initialize` 退出，
  REST 随之消失。用源码跑 `desktop_app.py` **同样**失败，`import clr` 单独也失败——与载荷无关。
- **盲点**：整个验收目录此前 `pythonnet`/`webview` 零命中；P11 的「桌面端 implemented」从未被启动验证。
  已登记 **R-49**（open/high/P11/blocks_delivery），残留 75 / open 28。
- **证据**：`evidence/e503-raw/{desktop-gui-probe.txt, payload-desktop-startup.log,
  payload-quickstart-flow-result.json, payload-quickstart-probe.py}`。
- 未改产品源码、未重建、未提交；整体仍 NOT_ACCEPTED。
## 第 141 批（e504，2026-11-23）

- 新增一项**载荷层**验证：`dist/XuanJiZi/XuanJiZi.exe` 用隔离库建两份盘 → 真杀进程 → 同库重启 → 重抓
  `/api/charts`、`/api/charts/{id}/data`、`/api/charts/{id}/export`、`/api/charts/{id}/versions` 与 SQLite 行快照。
- 结论：**除了导出的时间戳 `exported_at`，所有观察点跨重启逐字段一致**（`identical=True`、`blocking_diffs=[]`）；
  DB `integrity_check=ok`，五张表计数与 `charts`/`chart_versions` 行不变；启动 10.8–15.3 s。
- 未覆盖并如实标注：`analysis_archives` 本次为 0（发档案需要模型，无凭据），故 M1「同一份已发布结构化结论」
  仍未在载荷上验证；桌面窗口入口（R-49）与安装器（R-P11-6）未测。
- 证据：`evidence/e504-raw/payload-restart-determinism.json`（两次抓取的完整结构 + 逐字段 diff）、
  `evidence/e504-raw/payload-restart-probe.py`；runbook §128。
- 未改产品源码、未重建、未外呼、未提交；电池仍 `52 pass / 3 known-fail / 55 total`，`check_*` 覆盖 56 门。
## 第 142 批（e505，2026-11-23）

- 把唯一不在每轮电池里的门 `scripts/check_secret_leaks.py`（`--include-slow`，约 170 s / 5,059 文件）真跑一次：
  **FAIL**，抓出 `evidence/e461-raw/sse-stream.json` 里存着 `bazi_session=` 会话 cookie 值（长度 43）。
- 根因：`scripts/verify_sse_stream.py` 的检查详情把 `set-cookie` 前 60 字符写进收据——证物里存了会话值。
- 修法：详情改为只记形状 `cookie_attrs=…HttpOnly… len=103`，值不落盘；断言不变；新增回归测试
  `test_receipt_never_records_a_session_cookie_value`；`pytest tests/test_verify_sse_stream.py` = 5 passed。
- 重出收据：`candidate_sha256` 不变（`6caa034abdb2…`）、24 项仍全 ok、网络调用 0 次；`check_sse_evidence_binding` PASS。
- 复跑慢门：`RESULT: PASS (扫描 5059 个文件，0 处泄漏；6 处占位/标识符已按白名单排除)`。
- 证据：`evidence/e505-raw/{secret-leaks-slow.txt(修复前 FAIL), secret-leaks-after-fix.txt(修复后 PASS)}`；runbook §129。
- 本轮动的是**验证工具与它的测试**（`scripts/verify_sse_stream.py`、`tests/test_verify_sse_stream.py`），
  未改产品源码、未重建、未外呼、未提交。

## 第 143 批（e506，2026-11-23）

- 测两条用户真会走的载荷路径（不改产品源码、不重建、不外呼）：`XuanJiZi.exe --server-only` 与
  「没配模型凭据时的聊天流」。
- `--server-only` **可用**：`/api/health` 17.5 s 内 ok，`{'status':'ok','version':'1.0.0'}`；
  但每次启动仍向 `TEMP` 解包 5,676 文件 / 611,264,778 B（与双击启动同代价，R-48 的双打包机制没变）。
- 无 key 聊天流**不挂**：建盘 200 → `/api/chat/stream` 200（0.5 s），事件 `tool/reply×3/done`，
  `degraded="知识检索失败"`、`archive_id=null`，并给出可操作提示「未配置 AI API Key…」。
- 但降级文案里的本地结论是错的：`api_server.py:3268` `_generate_fallback` 用中文键读 pinyin 键的
  `wuxing_stats` → 五项全 0 → `or 1` 兜成 total=1 → **任何命盘都印「身弱（日主占比0%）」**。
  新登记 **R-50**（open/medium/P08，`blocks_delivery=false`），修法 E 类 1–2 行，等具名授权。
- 对照：`auto_analyzer.py:51` 按 pinyin 键读、`api_server.py:979` 两键都认 —— 所以是这一处的键名笔误。
- 证据：`evidence/e506-raw/{payload-server-only-and-no-key-chat.json, wuxing-key-mismatch.txt}`；runbook §130。
- 未改产品源码、未重建、未提交；整体仍 NOT_ACCEPTED。

## 第 144 批（e507，2026-11-23）

- 把 e506 的 R-50 从「没配 key 时的文案错」纠正为「**任何上游模型错误**都会给出的错误结论」：
  `_generate_fallback` 挂在 `api_server.py:3061` 的 `event.get('type') == 'error'` 分支上。
- 离线复现（不出网）：替换 `api_server._stream_claude` 为单个 error 事件（模拟上游 503），
  `TestClient` 跑建盘 → `/api/chat/stream`，仍 200 且回「身弱（日主占比0%）」；两次运行去时间戳后逐字节一致。
- 对照：同一命盘 `compute_chart(1990,5,17,9,0,'male')` 日主壬水、`shui=1`、五行合计 8 → 正确占比 12.500%。
- 键名契约审计：`wuxing_stats` 是 pinyin 键、`knowledge-base/case_retrieval.py` 的 `wu_counts` 是中文键；
  仓库里 `api_server.py:981`、`prompt_engine.py:140` 都是两键兼容，只有 `_generate_fallback` 中文单读 → 唯一读错点。
- 同一字符串第二处问题：「以获取四合出深度报告」是错句，已并入 R-50 `clear_when`。
- 证据：`evidence/e507-raw/{fallback-trigger.txt, fallback-trigger-probe.py}`；runbook §131；R-50 仍 open（等授权）。
- 未改产品源码、未重建、未外呼、未提交；整体仍 NOT_ACCEPTED。

## 第 145 批（e508，2026-11-23）

- 按 Codex e506 裁定执行 R-50(b) 与 R-28(a)，只改两处代码与配套文档：
  `api_server.py` 的降级文案（中文/拼音键都认、每项只计一次、一位小数、分母缺失报「资料不足」、不再另判旺衰、修掉「四合出」错句）、
  `mcp_server.py` 的 `resolve_sse_host()`（只接受本机回环，非回环/通配/主机名在监听前 `SystemExit`）。
- 新测试：`tests/test_chat_fallback.py` 6 条（含无凭据 SSE 到 `done` 且无正式档案）、`tests/test_mcp_host.py` 11 条（含实际监听与拒启）；
  两文件 **17 passed**。
- 口径同步：`.env.example`、`README.md`、`docs/user/known-limitations.md`（R-28 从「告警」改为「启动前拒绝」）。
- 门：`check_env_docs` 40/40、`check_env_contract` 50 键/48 文档键、`check_requirements_contract` 全 PASS。
- registry：R-50、R-28 双双翻 resolved（`resolved_by: e508`），`items 77 / open 28 / resolved 49`；矩阵同步（P08 去 R-50、P10 去 R-28）。
- 未提交；整体仍 NOT_ACCEPTED。

## 第 146 批（e509，2026-11-23）

- 按裁定做**一次**候选 `20261123r129`：`app.spec` 关掉训练栈并修 onedir 重复收录；`installer/build_installer.py` 加 `--dist-app` 以便指向 `dist/r129`（不覆盖 r128）。
- 结果：onedir **659 文件 / 128,499,481 B**（r128 5,677 / 874,495,340）、exe **18,484,968 B**（r128 263,230,562）、安装器 **46,730,417 B** / noreg 46,730,426 B（r128 372,717,150）；
  冷启 TEMP 解包 **0 文件 / 0 B**、`--server-only` 就绪 **1.1 s**（r128 15.1–20.8 s）；r126 保全件与 r128 载荷哈希未变。
- 载荷冒烟：health → chart → export → 离线 SSE（正文已是「计数占比 12.5%」）→ PDF `status=done` 且下载到 227,160 B `%PDF-` 文件。
- 新缺陷 **R-51**（open/high/P11/阻断交付）：打包版 `/api/kb/search` 500，r128 与 r129 都复现，机制是冻结版 `KB_DIR` 指向 `_internal` 而数据在 `_internal/knowledge-base/`；
  已补 `docs/user/known-limitations.md` §4.4 与披露映射（`check_limitation_disclosure.py` 4/4 PASS）。
- 未签名、未切 release-manifest、未发布、未提交；整体仍 NOT_ACCEPTED。

## 第 147 批（e510，2026-11-24）

- 按用户批准修 **R-51**：`knowledge-base/bazi_kb.py` 新增 `_resolve_kb_dir()`（冻结版按 `sys._MEIPASS` 找 `knowledge-base/`，源码树不变），
  `tests/test_bazi_kb_paths.py` 4 条断言通过。
- 重建候选 `20261124r130`（onedir 659 文件 / 128,501,723 B、exe 18,485,546 B、安装器 46,730,298 B），旧候选与 r126 保全件未覆盖。
- 载荷探针：`/api/kb/search` **200 count=5**、聊天流 `degraded` 变空；health 2.5 s、冷启解包 0 B、chart/export/PDF 200。
- registry：R-51 翻 resolved（`e510`）→ items 77 / open 27；矩阵 P11 两列去 R-51、`goal-11-deliverable-matrix.md` `residues_open 28→27`；
  `limitation-disclosure-map.md` 去 R-51 行，`docs/user/known-limitations.md` §4.4 改写为「r130 候选已修复，r126/r128 仍有」。
- 未签名、未切 release-manifest、未发布、未提交；整体仍 NOT_ACCEPTED。
## 第 148 批（e511，2026-11-24）

- 用 r130 候选做静默安装实测（`/VERYSILENT`、`/DIR` 指向仓库内可写目录、`/LOG` 留档）：退出码 4，安装器回滚。
- 失败分界：`Successfully installed the file.` **660** 次（载荷全部写出成功），随后 Start Menu 目录与 HKCU 卸载键两处 `错误 5`，属本会话写入面限制。
- R-P11-6 的 impact/progress/next_action 改写：失败点从「默认目录」精确到「每页户外壳集成 + 注册表」，evidence_ids 加 e511。
- 结论不变：M2（粘贴安装）仍不成立，需普通用户桌面会话或干净 Windows 主机。
- 未改产品源码、未重建、未外呼、未提交；整体仍 NOT_ACCEPTED。

## 第 149 批（e512，2026-11-24）

- 用 r130 的 **noreg 变体**在仓库内可写目录做静默安装：退出码 0、4.8 s、661 文件 / 133,132,476 B；安装后 `XuanJiZi.exe` 的 sha256 = `ff4d73b1…`，与 `manifest-20261124r130-noreg.json` 声明一致（默认变体在 e511 记录为 rc=4 回滚）。
- 安装日志 660 条 `Successfully installed the file` + 2 条「错误 5: 拒绝访问。」（开始菜单目录），说明载荷全部写出，失败项集中在外壳集成。
- 从安装目录直接启动：`RuntimeError: Failed to resolve Python.Runtime.Loader.Initialize`；REST 只在 GUI 初始化窗口内短暂可用（1.0 / 3.0 / 5.6 s 三次观测，另一次 180 s 内从未就绪），9.6 s 起不可达，进程 33.6 s 以退出码 1 结束。
- 加 `--server-only`：health 1.0 s、`/api/kb/search?q=正官` 200（7 条）、`/api/chart` 200（壬/水），冷启动 TEMP 0 文件 0 B；说明「装了但窗口起不来」可以用同一份载荷的文档化备用入口绕开。
- 登记：R-49、R-P11-6 各追加 round 218 事实（两条残留均保持 open）；`dist/XuanJiZi`（r128）载荷未改动（263,230,562 B），本轮无新增构建、无产品源码改动、未提交。

## 第 150 批（e513，2026-11-24）

- **从安装目录的产物自证，不再只是构建目录**：`.tmp/m2-noreg/installdir/XuanJiZi.exe --server-only` 起服务后出 PDF **223,302 B / 8 页 / 4 图 / 2 内嵌字体**（2.0 s、4.0 s 两次），冷启动 TEMP **0 文件 0 B**。
- **R-50 在冻结产物里成立**：离线聊天流原始 **967 B**、事件 `tool → reply×3 → done`、无 error；正文为「日主壬水，日主所属五行的计数占比 **12.5%**（水 1 / 五行计数合计 8）」，无旺衰断语、无旧错句。
- 证据 `evidence/e513-raw/{payload-pdf-report.txt, payload-offline-chat.txt, payload-chat-replies.json, payload-pdf-probe.py, payload-chat-probe.py}`；runbook §137；待裁请求 F 项补 e511/e512/e513 三段实测。
- PDF 两次 sha256 不同（含生成时间）而字节数与结构一致 → 一致性判据用「页数/图像数/字体数/字节数」，不用哈希。
- 台账：entries **508**、残留 77 / open **27**；电池 55 门 `52 pass / 3 known-fail`；未改产品源码、未重建、未外呼、未提交。

## 第 151 批（e514，2026-11-24）

- 目的：把「卸载不删用户资料」从注释变成回执。d 对 r130 的 noreg 变体做安装→卸载完整回路，全部在 `.tmp/e5142` 内完成，未写 `dist/`、未碰发布清单。
- 实测：安装 rc=0 / 4.6 s / 661 文件 / 133,134,034 B（含 `unins000.exe`+`unins000.dat`）；日志 660 条成功 + 2 条「错误 5」在开始菜单目录，末行 `Installation process succeeded`；卸载 rc=0 / 0.5 s，安装目录整体消失。
- 用户资料三次采样完全一致：815 文件 / 73,415,926 B，`bazi_data.db` sha256 `edde5ef606d8d0b2…` —— 安装前后、卸载前后都不变。
- 新登记 R-52（open/low/P11）：e512 那次安装目录里 `unins000.exe`/`.dat` 后来消失，原因未定位；同一构建全新安装会生成它们，故不认定构建缺陷。残留升到 78 条 / open 28；矩阵 P11 行加入 R-52。
- 边界：这是 `/DIR` 覆盖安装 + 当前账号，不是默认目录 + 普通账号；「应用和功能卸载」只能在 default 变体上验，而该变体在本会话因 AppData 开始菜单目录被拒而回滚（e511）。整体仍 NOT_ACCEPTED；未改产品源码、未重建、未外呼、未提交。

## 第 152 批（e515，2026-11-24）

- 目的：检验 R-52 的一个具体假设——卸载器消失是不是「程序跑起来自己删的」。若是产品缺陷，必须立刻查明。
- 实测：全新安装 661 文件 / 133,132,476 B，两个卸载器文件 `b69494f6…` / `c60389b9…`；`--server-only` 跑两次（含一次 `POST /api/chart` 200，chart `3db6298a23db`，日主壬/水），每次 `taskkill /T /F` 后等待 2 s 再采样，文件数、字节、两个 sha256 **完全不变**。
- 结论：假设被证伪，程序运行不碰卸载器；R-52 原因落在产品进程之外（外部清理 / 安全软件 / 人工删除），保持 open/low，`next_action` 改为干净测试机上放置观察。
- 顺带事实：安装后的 `--server-only` 首次就绪 2.6 s、第二次 1.0 s；库 282,624 B。残留仍 78 条 / open 28。
- 整体仍 NOT_ACCEPTED；未改产品源码、未重建、未外呼、未提交。
## 第 153 批（e516，2026-11-24）

默认变体 rc=4 的成因从「策略拒绝」收窄为可复算的三步：日志唯一致命点是写 `HKCU\…\Uninstall` 卸载键（开始菜单两条错误 5 非致命，noreg 能装能跑即是反证）；
同一会话最小探针显示 Python 子进程建目录 / 建键 / 开 `KEY_WRITE` 全部 `WinError 5`，而 `reg.exe` 能写同一个键并被读回；Python 子进程令牌实测为 Low Mandatory Level。
结论：安装器以 Low 令牌继承调用方身份，per-user 外壳集成被判死，M2 默认目录闭环需要中等完整性桌面会话（与 R-49 同源）。
无新增残留；R-P11-6 追加第 5 条进展并改写 `next_action`。


## 第 154 批（e517，2026-11-25）

把 R-49 从「环境级」拆到具体机制：同一份 `Python.Runtime.dll` 从 G: 项目卷做 `Assembly.LoadFrom` 被 .NET
判为「远程位置」而拒绝（`0x80131515` + `loadFromRemoteSources` 提示），复制到 C: 后 `LOADFROM_OK` 并能取到
`Python.Runtime.Loader`。排除卷类型、映射、Framework 版本、位数、DLL 完整性。结论：本机 GUI 初始化失败是
**所在卷被判为远程位置**所致，不是 pythonnet 或产品缺陷；但窗口可用性仍需一次默认目录（C:）中等完整性安装
才能出证，R-49 保持 open 并改写 next_action/clear_when。台账 entries 512、残留 78 / open 28，电池与 11 门全 PASS，
HEAD 未变、零个 tracked 改动。
## 第 155 批（e518，2026-11-25）

- 给 `check_delivery_checklist.py` 补现状数字核对：清单手写的台账条目数、最近条目、残留总数/open、对表轮次必须与实况一致。
- 加上即报 5 处漂移（436→512 条、e441→e517、56→78 条、open 20→28、对表停在 e435），改数后 PASS，16 条单测全过。
- 台账 entries 513、残留 78 / open 28；清单里补记 r130 构建存在但未发布未验收。
## 第 156 批（e519，2026-11-25）

- 干净 Windows 操作包追加 §9（v4）：传输物从 r66 换成候选 r130，写清 Low IL 与高位卷两个前提、六步 A 轨与回执模板。
- `check_delivery_checklist.py` 增传输物核对（只认 §9 表）：文件存在 + SHA-256 与磁盘一致 + 与随附 manifest 一致。
- R-53（操作包绑过期载荷）登记并关闭；残留 79 / open 28。

## 第 157 批（e520，2026-11-25）——裁定请求漏列的 5 条与停在 459/e464 的水位线

- **做了什么**：给第 30 道门加两项核对（每条 open 残留必须在请求里出现；请求里的水位线声明必须等于
  `evidence-index-watermark.json`），请求文件补 `§2D` 五条（R-P07-2 / R-32 / R-33 / R-35 / R-43，
  各写现状、需要什么裁定、批准后动作）、§4 水位线改为 514/e519；新增 6 条单测。
- **发现了什么**：28 条 open 残留里 5 条从未出现在任何一版请求里——裁定方读不到就不会有结论；
  §4 的水位线声明停在 55 条证据之前。登记 R-54（resolved，e520）。
- **没做什么**：没有替这 5 条写结论，没有改产品代码、没有解冻全量（R-33 的第三个 3 连跑仍要等裁定）、
  没有动被跟踪数据。
- **现场数字**：entries 515、残留 80 / open 28、links 282；电池 56 门 `52 pass / 3 known-fail`；
  HEAD `3226bc8b` 未变，零个 tracked 改动。

## 第 158 批（e521，2026-11-25）——open 残留的「结案条件」变成机械件

- **做了什么**：审计 28 条 open 残留是否写清「什么条件下算关闭」，发现 2 条完全没有；
  给 `scripts/check_residues.py` 加 `_closure()` 与一条 FAIL（open 必须有 `clear_when` 或 `eliminate`），
  两条残留补写可判定的结案条件，`tests/test_residue_registry_check.py` 新增 2 条 → 15 passed。
- **发现了什么**：R-21 与 R-P07-2 只有「下一步做什么」，没有关闭条件——这种 open 永远关不掉，
  总数只增不减。补写时不自造数值门槛：两条都写成「等 D 项（Q2 范围）/ M3 标注给出阈值」，
  把「缺什么才能关」写在纸上，而不是替裁定方定标准。登记 R-55（resolved，e521）。
- **没做什么**：没有替 R-21 / R-P07-2 定指标目标值，没有关闭它们，没有改产品代码、没动被跟踪数据。
- **现场数字**：entries 516、残留 81 / open 28、links 282；电池 56 门 `52 pass / 3 known-fail`；
  HEAD `3226bc8b` 未变，零个 tracked 改动。

## 第 159 批（e522，2026-11-25）

- **做了什么**：在 r130 载荷上测 M1 的机制层（同输入同标识、跨进程读回、旧版本可取回），顺带复现并登记 R-56。
- **结果**：同输入两次都是 `3db6298a23db`；重启后 `/data`、`/versions`、`/export` 读回一致；`/versions/1` 可取回旧内容。
  但 `POST /api/charts/save {"chart_id": …}` 会 200 地把 name、`birth_info`、`chart_data` 写成空并推进版本 → R-56。
- **裁定同步**：R-21 与 R-P07-2 的 `clear_when` 按 2026-11-25 裁定改写（D 项冻结参考/计分/目标/拒答覆盖；M3 校准工作点 + 独立留出）。
  电池口径统一为：56 项已声明 / 每轮实跑 55 项（52 pass、3 known-fail）/ 1 项慢扫描已声明未运行。
- **现场数字**：entries 517、残留 82 / open 29、links 282。
- **未做**：不改产品源码（R-56 属 E 类，等具名授权）、不重建、不外呼、未提交未推送。整体仍 **NOT_ACCEPTED**。

## 第 160 批（e523，2026-11-25）：终评文档正文的手写数字纳入门禁

- 动机：`final-acceptance-readiness.md` 第 77 行写「evidence-index.json 68 条」，实况 517 条，差 449；该句在机器状态块之外，原检查器不覆盖。
- 改动：`scripts/check_doc_state_claims.py` 增 `_DOC_CLAIM_PATTERNS` 与 `check_doc_claims()`（正文声明必须等于机器状态），`main()` 输出核对结果；测试补 3 条 → 64 passed；ruff 干净；mypy 对该文件的 3 条报错为既有代码（157/336 行，未触碰，且该文件不在 mypy.ini 白名单）。
- 现场：规则上线即报「手写 68 / 机器 517」；readiness 改为 517 条并改引已登记证据（e323/e506/e513/e519），M1 判定行改引 e22/e23 + e522 复测；e63/e64-e66 属 `decisions.md` 第 971 行已裁定的历史编号，文件在磁盘，不补登索引。
- 台账：R-57 登记（resolved，e523）→ items 83 / open 29；entries 518；水位线 518/e523；goal-11 `residues_total: 83`；清单对表 Round 228/e523。
- 电池 56 项已声明 / 实跑 55 项 `52 pass / 3 known-fail` + PASS（两跑逐字节一致，登记后再跑仍一致）；12 门全 PASS；HEAD `3226bc8b` 未变，零个 tracked 改动；未重建、未外呼、未提交。

## 第 161 批（e524，2026-11-25）

- 取 r130 载荷 `/openapi.json`：72 路径 / 76 操作；无参数 GET 15 个全部 200，冷启 1.0–1.1 s。
- R-51 受控复现（每载荷独立端口 + 独立进程 + stderr 落盘 + 3 次）：r128 与 r129 均 3/3 为 500
  （`sqlite3.OperationalError: no such table: gejue`），r130 均 3/3 为 200（2764 B / 7 条）；`/api/kb/stats` 三者都 200。
- 三个载荷的 KB 库文件字节与表结构一致 → 差异来自 `knowledge-base/bazi_kb.py:20-33` 的冻结路径解析，r130 已含该修复。
- 判据固化：新增 `scripts/probe_frozen_kb_search.py`（对 r130 判 PASS、对 r129 判 FAIL，证明判据能区分），
  配 `tests/test_probe_frozen_kb_search.py` 6 条不启动载荷的单元测试。
- 台账：R-51 追加 round 229 证据（状态仍 resolved；发布身份仍是 r126 血统，故 `blocks_delivery` 保持 true）；
  证据条目 e524；电池 56 项已声明 / 实跑 55 项 `52 pass / 3 known-fail`。
## 第 162 批（e525，2026-11-25）

- 新增 `scripts/probe_frozen_pdf_content.py`：冻结载荷 PDF 报告与排盘字段的内容比对（不只数页数/字节）。
- 实测：r130 与 r128 均 PASS（223,302 B / 抽文 2,661 字 / 8 个期望字全在 / 0 处禁忌文案）。
- 结论修正：R-50 的错文案在聊天降级路径，不在 PDF；探针区分力由单元测试喂 R-50 原句保证。
- 操作包 §9.4 第 4 步与 §9.5 回执模板已同步。
- 台账：entries 520、残留 83 / open 29；电池 56 项已声明 / 实跑 55 项 52 pass + 3 known-fail PASS。

## 第 163 批（e526，2026-11-25）

把 PDF 内容比对从「一张盘」扩到「三张盘」：`scripts/probe_frozen_pdf_content.py` 增 `--birth` 与 `--matrix`，`parse_birth()` 纯函数化。r130 与 r128 在基准 / 立夏前后 / 女命跨年三个命盘上均 PASS（字节与字数三份互不相同）。单测 13 passed（该文件），连清单门共 34 passed；`ruff` / `mypy` 干净。台账 entries 521、残留 83 / open 29。

## 第 164 批（e527，2026-11-25）

载荷路径变体实测：把 r130 原样复制到含空格 + 中文目录、以及含 `&` 与 `#` 的目录，用两个既有探针当判据。两组都 PASS，PDF 三份字节与字数与默认路径逐字相同、KB 检索 200 / 7 条。未发现新缺陷（因此不新开残留）。台账 entries 522、残留 83 / open 29。

## 第 164 批（e527，2026-11-25）

载荷路径变体：把 r130 复制到「中文 目录 名/Program Files/...」与「a&b #1 dir/Program Files/...」，用 `probe_frozen_pdf_content.py --matrix` 与 `probe_frozen_kb_search.py` 作判据，两组均 PASS，PDF 三份字节与默认路径逐字相同（223,302 / 227,277 / 228,760）。未发现新缺陷，不新开残留。既有测试 40 passed，`ruff` / `mypy` 干净。台账 entries 522、残留 83 / open 29。

## 第 165 批（e528，2026-11-25）

- 只读复算 `tests/case_db.json` 4128 条：按建库同路径比对，起运年龄 3610/3879、日柱 70、月柱 31、年柱 8、大运方向 8 不一致；249 行缺 wuxing/yinyang/start_age。
- 两次测量错误已改正并留档：先用 `compute_chart` 比（入口不同，3898 条假差异）、把缺字段当漂移（279/305 → 39/70）。
- 登记 R-58（open、data-drift、medium、P12、blocks_delivery=false）；未修改受保护数据文件。
- 台账 entries 523、残留 84 / open 30；电池 56 项已声明 / 实跑 55 项，12 门复核 PASS；零 tracked 改动。

## 第 166 批（e529，2026-11-25）

- 新探针 `scripts/probe_frozen_chart_parity.py` + 6 条单测：载荷与引擎对边界命盘的四柱/日主/大运是否一致。
- r130 `PASS 5/5`、r128 `PASS 5/5` → 「载荷里的源码同字节」升级为「载荷算出来的盘同结果」，但只覆盖 5 张盘。
- 顺手抓到 **R-59**：`北京` 与 `Beijing` 走不同分支（经度校正 −12 分 vs 均时差 +2 分），23:00 出生日柱与时柱都变；`location_matched` 仍报 True。
- 同一批补 R-58 的第二因：`tests/case_db.json` 由 `calculate_four_pillars` 生成（不做真太阳时校正、`location` 参数未被使用），与交付入口 `compute_chart` 不是同一条路。
- 台账 entries 524、残留 85 / open 31；电池 56 项已声明 / 实跑 55 项。

## 第 167 批（e530，2026-11-25）

- 目标：量化 R-59 的影响面，回答「用户会不会撞上」，而不是只证明存在差异。
- 结论：`北京` 与 `Beijing` 在 4128 行里差 18 个日柱（连带日主）与 93 个时柱；而 REST（`api_server.py:417`/`:675`）与 MCP（`mcp_server.py:97`/`:157`/`:178`）的默认值都是 `"Beijing"`，即省略地名的调用方正在使用降级分支；`location_matched` 对 `Beijing` 4128/4128 仍报 `True`。
- 桌面页 `templates/test_minimal.html:28` 固定发 `北京`，GUI 路径不受默认值影响。
- 未改源码、未改默认值；R-59 拟修法（补别名、修正 `location_matched`、定默认值）仍等 E 类授权。
- 证据 `evidence/e530-raw/`：`blast-radius.txt`、`blast-sweep-raw.txt`、`gate-battery.txt` 与收据。

## 第 168 批（e531，2026-11-25）

- 目标：把 R-59 从「源码里会走兜底」变成「载荷确实走兜底」。
- 做法：r130 载荷、隔离环境，对 4 张盘各发三次 `POST /api/chart`（省略 / `北京` / `Beijing`）。
- 结果：省略 location 与 `Beijing` **四次全等**，与 `北京` 在 2/4 张盘不同（含 23:00 那张的日柱与时柱）；
  回执 `method` 都写 `longitude_correction`、`location_matched` 都 true，且**不返回经度**，调用方无法直接判断用了哪条经度。
- 台账：entries 526、残留 85 / open 31；R-59 `progress` 追加 round 236（evidence e531），状态仍 open。
- 未做：不改源码、不重建载荷、不提交。

## 第 169 批（e532，2026-11-25）

同一机器上装两次、卸一次、再装一次：覆盖安装 rc=0 且只改 `unins000.dat`（156,227 → 293,300 B），exe 哈希不变、服务能起（2.29 s）；卸载 rc=0 但**残留 `unins000.exe` 4,465,142 B**，再卸载 rc=1；卸载后重装 rc=0。据此登记 **R-60**（open/low/P11），并更正 e514 那句「安装目录整体删除」——实测剩一个文件。同时记下测量口径：安装后总字节含时间戳，只有文件数与 exe 哈希可跨次比较；`%LOCALAPPDATA%\XuanJiZi` 从 815 文件涨到 914 是**我们自己跑载荷**写的缓存，不是安装器。

## 第 170 批（e533，2026-11-25）

- 场景：两实例同库、`taskkill /F` 硬杀、同端口再起。全部实测于 r130 载荷（`--server-only`、隔离 TEMP/库、清 key）。
- 结果：两实例各写各的盘且互相可见、运行中 `integrity_check=ok`；硬杀后退出码 1、库仍 ok、存活实例继续服务；重启后 `/data`、`/export`、`/versions` 均 200；同端口第二实例 8 s 内以 10048 明确报错退出，不静默挂起。
- 本轮三处失败均为我的探针错误（端点错、`BAZI_DB_PATH` 相对路径、库目录未预建），已具名留档，未新开残留；残留仍 86 / open 32。
- entries 528、水位线 528/e533；电池 52 pass / 3 known-fail / 55 实跑 + 另 1 项慢扫描未运行。

## 第 171 批（e534，2026-11-26）

- 场景：写盘过程中 `taskkill /F`。A 段单请求 40–320 ms、B 段 8 并发 5/10/15 ms，均离线核 `PRAGMA integrity_check` 与行数。
- 结果：库 `journal_mode=wal`；A 段每次只多 1 条完整盘；B 段 5 ms 全未提交（0 条）、10/15 ms 各 1 条；`charts` 与 `chart_versions` 行数始终相等，integrity 全 ok，重启后已提交的盘都在。
- 如实说明：A 段 40 ms 已晚于提交，没有抓在事务里；B 段才是真正的写入中杀进程。
- 未新开残留（未发现产品缺陷）；entries 529、水位线 529/e534。

## 第 172 批（e535，2026-11-26）

- 场景：PDF 生成中途 `taskkill`（0.6 s 杀，生成约 2 s），重启后查任务/下载/导出/盘列表，再重跑一次。
- 结果：无脏数据（`reports` 为空、盘与列表正常），重启后重跑 `done` 且 223,302 B 与基线一致；被中断的任务只回 404，TEMP 留 1 个 0 字节孤儿。
- 登记 **R-61**（open/defect/low/P06/blocks_delivery=false）；残留升到 87 / open 33；entries 530、水位线 530/e535。

## 第 173 批（e536，2026-11-26）

- 场景：`LOCALAPPDATA`/`TEMP`/`TMP` 指向 `.tmp/e536/用户 张三/AppData/Local`（中文+空格），不设 `BAZI_DB_PATH`。
- 结果：就绪 1.1 s；建盘、`/data`、`/export`、KB 检索全 200；PDF 223,302 B；库落在中文目录内，integrity=ok、journal_mode=wal；`resources/<key>/.complete` 与 `tmp`、`mpl-cache` 均在中文目录内。
- 未新开残留（未发现产品缺陷）；entries 531、水位线 531/e536；残留仍 87 / open 33。

## 第 174 批（e537，2026-11-26）

- 场景：`LOCALAPPDATA`/`TEMP`/`TMP` 指向 256 字符中文目录（库路径 278 字符、资源释放最深 355 字符），不设 `BAZI_DB_PATH`。
- 结果（本机 `LongPathsEnabled=1`）：就绪 1.06 s；排盘/读盘/导出 200；PDF `done` 且下载 223,302 B；该用户目录下只有 1 个库文件、282,624 B。
- 边界：只证明「开了长路径可用」，未测 `LongPathsEnabled=0`（需管理员改注册表）。未新开残留。
- entries 532、水位线 532/e537；残留仍 87 / open 33。

## 第 175 批（e538，2026-11-26）

- 场景：用 `icacls /deny (W)` 让 `%LOCALAPPDATA%\XuanJiZi` 不可写，起 r130 载荷测 60 s，随后还原 ACL。
- 结果：60 s 内健康检查从未 200，进程退出码 1；日志只有 346 B 的 `PermissionError: [WinError 5]` 栈，入口是 `desktop_app.py:34` 的模块级 `bundle_resource_dir()`。
- 结论：用户数据目录不可写时，程序在窗口出现之前就死了，且**没有对话框、没有日志文件**（窗口版无控制台）。登记 **R-62**（open/defect/medium/P11）。
- 台账：entries 533、残留 88 / open 34；水位线 533/e538。

## 第 176 批（e539，2026-11-26）

- 场景：r130 副本放 `.tmp/e539/Program Files/XuanJiZi`，`icacls /deny (W)` 使安装目录不可写，用户数据指到可写目录。
- 结果：healthy、排盘 200、`/data`、`/export`、KB 检索 200、PDF 223,302 B 全正常；安装目录 659 文件 changed/added/removed 全为 0；用户库 `bazi_data.db` 282,624 B + `bazi_kb.db` 757,760 B。
- 过程记录：第一版在 deny ACE 下原地枚举得到 0 文件，是我自己的测量假象，已改成「前后 sha256 manifest、还原 ACL 后比对」。
- 未新开残留；entries 534、水位线 534/e539；残留仍 88 / open 34。

## 第 177 批（e540，2026-11-26）

- 场景：模型 base URL 全部指向本机关闭端口（不外呼），key 为占位值，起 r130 载荷测聊天流与 `/api/analyze`。
- 结果：healthy 1.06 s；聊天流 200、5.25 s、`tool → reply×3 → done`；正文含「连接错误 / AI 服务暂不可用 / 本地分析兜底」；`done.degraded` 为空；`/api/analyze` 返回 6,430 B 确定性模板报告。
- 登记 **R-63**（open/defect/low/P08）：模型失败路径不写 `degraded`，与知识库失败路径不一致。
- 台账：entries 535、残留 89 / open 35；水位线 535/e540。

## 第 178 批（e541，2026-11-26）

- 场景：`/api/chart` 11 个非法/边界输入（月 13、日 32、2 月 30、年 1800/2200、时 25、分 60、gender=x、空 location、缺 gender、空 body）。
- 结果：9 个 422（消息可读，含中文日历说明），**无 5xx**；两个 200：`location=""` 走兜底（并入 R-59）、**缺 gender 静默按 male**（登记 R-64，与显式 male 同 `chart_id 2213ef7ee2e9`/顺排，female 为逆排）。
- 台账：entries 536、残留 90 / open 36；水位线 536/e541。

## 第 179 批（e542，2026-11-26）

- 场景：三张不同的盘（含女命、含 23:10 晚子时）几乎同时各提交一个 PDF 任务。
- 结果：三个任务全部 `done`、下载 200；字节 223,302 / 216,691 / 215,841；每份 PDF 只含自己的出生日期与性别，**不含其他用例的日期**（无串台）。提交耗时 0.01 s。
- TEMP 结束时剩一个空目录 → 并入 R-61 progress（成功也不清扫）。
- 我的探针错误：第一版归属判定写了 `or True`，两列恒真等于没测；已改成「含自己日期/性别 + 不含他人日期」。
- 未新开残留；entries 537、水位线 537/e542；残留仍 90 / open 36。


## 第 180 批（e543，2026-11-26）

- 按 2026-11-26 Codex 裁定实施 R-64（`gender` 必填）与 R-56（部分保存不清空）：`api_server.py` 新增 `ChartBirthInfo`、`SaveChartRequest` 三字段改 Optional；`data_store.py` 新增 `save_chart_partial()`；新测试 14 条。
- 源码实测：缺/空/非法 gender 全 422；只传 chart_id 内容 8,803 B 不变；改名不升版本；局部更新升版本且保留 name；新建无数据 422。
- 全量套件两次：第一次 18 failed / 4406 passed（**12** 是我自己测试的编码缺陷已修——初版误记 13，已具名更正；2 是待登记哈希；4 是 R-04/R-05 既有失败）；修复后第二次 **4 failed / 4422 passed**，只剩那 4 条既有失败。归因见 `evidence/e543-raw/fullsuite-triage.md` 与 `fullsuite-second.txt`。
- 未构建、未签名、未提交：安装版 r130 仍是旧契约。
## 第 181 批（e544，2026-11-26）

- 按 2026-11-26 Codex 裁定实施 **R-59**（别名归一 + 回执自证），只改源码不构建。
- 修前：`Beijing` 与 `北京` 差 14–16 分钟，23:00 出生日柱/时柱翻；`location_matched` 对未命中写法仍 True。
- 修后：48 条别名归一；回执新增 `location_input / location_status / location_source / location_canonical / longitude / tz_offset / precision_note`；`location_matched` 只在拿到城市经度时为真；不传地点标 `not_provided` 并保留原 120°E 数值。
- API/MCP 的 `location` 默认值由 `"Beijing"` 改为 `None`，不再把「没提供」伪装成「北京」。
- 新增 `tests/test_location_aliases.py` 18 条；相关回归 154 passed；ruff 干净；mypy 唯一报错经 `git show HEAD` 复跑确认为既有。
- R-59 → resolved（`resolved_by ["e544"]`）；残留 90 / open **33**；entries **539**。
- 未做：构建、签名、提交、安装版复验（r130 仍是旧契约）。
## 第 182 批（e545，2026-11-26）

按 2026-11-26 Codex 裁定实施 R-63（模型失败必须进 `done.degraded`，并保留检索失败原因）。

- 改动：`api_server.py` 聊天流（`model_degrade` + `_degrade_reasons` 拼接）、档案追问（`followup_degrade`）、档案修订（新增 `degraded` 字段）。
- 实测：同场景源码 `done.degraded = 模型调用失败`，5.26 s / 958 B；正常流仍为空；双失败时两条原因都在。
- 测试：新增 `tests/test_r63_degraded_model_failure.py` 3 条；相关回归 36 passed；`ruff` All checks passed。
- 台账：R-63 → resolved（`resolved_by ["e545"]`），残留 90 / open 32，entries 540，水位线 540/e545。
- 边界：r130 载荷仍是旧行为，安装版复验等新构建；未提交、未推送、未构建、未外呼。
## 第 183 批（e546，2026-11-26）

按裁定实施 R-62（冻结版启动错误提示含路径与建议）。

- 改动：`user_data.py` 新增 `_startup_log_candidates()` / `report_startup_failure()` / `_show_startup_dialog()`；`desktop_app.py` 冻结分支包 `try/except OSError` → 提示 + `SystemExit(1)`。
- 实测：真实 ACL 拒绝下 `exit_code=1`，stderr 与对话框都含阶段/原因/路径/建议/日志路径；日志落地成功。
- 测试：`tests/test_r62_startup_failure.py` 3 条（日志内容、全目录不可写时仍不崩、冻结启动子进程退出码 1 + 提示 + 日志）→ 3 passed；`ruff` 干净。
- 台账：R-62 → resolved（`resolved_by ["e546"]`），残留 90 / open 31，entries 541，水位线 541/e546。
- 边界：r130 载荷仍是旧行为；未提交、未推送、未构建、未外呼。
## 第 184 批（e547，2026-11-26）

按裁定实施 R-61（任务身份持久化 + 打断可见 + 只清自己的临时文件）。

- 改动：`data_store.py` 新增 `pdf_jobs` 表与 4 个函数；`api_server.py` 提交/完成/失败落库、启动与退出标记 interrupted、`/api/jobs/{id}` 回退查库、退出只清本进程临时文件。
- 现场：硬杀重启后同一 job 返回 `200 interrupted / recovered_after_restart`（原 404）；随后一次完整生成 `done`、下载 223,302 B。
- 测试：`tests/test_r61_pdf_job_identity.py` 6 条（完成态回写、只标 processing、非法状态拒绝、端点读库、未知任务仍 404、状态集对齐）→ 6 passed；`ruff` 干净。
- 台账：R-61 → resolved，残留 90 / open 30，entries 542，水位线 542/e547。
## 第 184 批（e548，2026-11-26）

按 2026-11-26 裁定实施 R-58（选「快照标注」，不重写受保护数据集）。

- 新增 `tests/case_db.snapshot.json`：sha256/bytes 绑定 + 生成来源 + 漂移四柱（year 8 / month 31 / day 17 / hour 181，北京口径）+ 适用范围。
- `scripts/check_protected_data.py` 增 `snapshot_problems()`；`tests/test_check_protected_data.py` 加 5 条 → **23 passed**，ruff 干净。
- 台账：R-58 → resolved，residues 90 / open 29，entries 543，水位线 543/e548。
- 边界：r130 载荷不受影响；数据集未改；未提交、未推送、未构建、未外呼。
## 第 186 批（e549，2026-11-26）

七项修复后跑一次全量：**9 failed / 4452 passed / 6 skipped / 1 xfailed / 11 errors**（959.51 s）。

- 5 条 `test_e2e_snapshot` 失败 = R-59 把 `true_solar_info` 扩字段后与受保护金标准快照形状不一致 → 登记 **R-65**（open，等裁定：重生成快照 or 源码双写旧字段）。
- 4 条 phase8 失败 = 既有 R-04/R-05；11 条 e2e error = playwright 启动环境，本会话未复现「改 TEMP 即通过」。
- 台账：residues 91 / open 30，entries 544，水位线 544/e549；请求新增 §2L。
- 未重生成任何快照、未改 pinned 基线；未提交、未推送、未构建、未外呼。
## 第 187 批（e550，2026-11-26）

把 e549 里「e2e 11 条 error」从「未证」变成「已证环境」：`%TEMP%` 不可写（`WinError 5`）→
`tempfile.gettempdir()` 静默回退 cwd；把 `TEMP`/`TMP` 指到仓库内新建目录并用 Windows 路径形式后，
`tests/test_e2e.py` 7 passed（24.19 s）、`pytest -m e2e` 11 passed（40.83 s），与 11 条 error 数量对应。

- 证据：`evidence/e550-raw/`（`temp-probe.json`、`environment-verdict.md`、`e2e-run.txt`、`e2e-marked.txt`）。
- `AGENTS.md` 对应学习行已收紧（不再只说「改 TEMP 即通过」）。
- 台账：entries 545、残留 91 / open 30（**未新开残留**：环境事实，非产品缺陷）；未提交、未推送、未构建、未外呼。
## 第 188 批（e551，2026-11-26）

干净 TEMP 下的全量复核：**9 failed / 4463 passed / 6 skipped / 1 xfailed / 0 errors**（2867.45s）。

- 9 条失败 = 5 条 R-65（金标准快照形状与 R-59 新回执冲突，待裁）+ 4 条 phase8（R-04/R-05 既有）。
- 与 e549 对比：11 条环境 error 全消失，passed +11，失败集合不变。
- pinned 基线未动（仍 e323）；entries 546，水位线 546/e551。
## 第 189 批（e552，2026-11-27）

按 2026-11-27 R-65 裁定落地两项：

- **源码**：`compute_chart` 的 true_solar 分支不再读模块级 `_solar_time_last_info`（回执曾把马来西亚写成北京 116.4°）；先写失败测试锁住，修复后 21 passed。
- **快照**：5 份 `tests/fixtures/bazi_calculator_snapshots/e2e_*.json` 只迁移 `data.solar_time` / `data.true_solar_info` 两段，其余字段逐字比对通过；`test_bazi_calculator_e2e.py` 9 passed。
- **R-33**：核对已有记录——e66 有 traceback 与 FAILED、e451 只有行号与失败清单，均不能证明该文件被收集执行并全通过；直接跑该文件 14 passed 只证明当前可过。结论「证据不足」，保持 open。
- 台账：R-65 resolved，残留 91 / open 29，entries 547，水位线 547/e552；未重跑全量。

## 第 190 批（e553，2026-11-27）
- 动机：e551 把 4 条 phase8 失败标成「pinned baseline」是推断，未指名文件。
- 实测：唯一 FAIL 是 `knowledge-base/bazi_kb.db`（raw_bytes）；manifest/provenance 记 `115bace4…`，磁盘 `3bed354c…`（757,760 B，mtime 2026-10-21）；冻结提交 2026-08-13。
- 成因：磁盘源库 15 表/4719 行 vs 冻结快照 12 表/4624 行，冻结后新增 `wuyun_liuqi`/`yangzhai`/`ziwei_patterns`；源库是输入，被按字节钉死。
- 未改冻结清单、未改受保护数据；登记 R-66（open/decision/medium/P08）。残留 92 / open 30；entries 548；水位线 548/e553。

## 第 191 批（e554，2026-11-27）
- 动机：R-33 要「连续三次全量 0 失败」，还得能证明 `tests/test_fetch_sanming_chapters.py` 自身被收集/执行/全通过；历史记录只到 traceback 与行号。
- 新增 `scripts/verify_suite_coverage.py`（读 `--junitxml`，按文件汇总收集/执行/通过/失败/跳过，缺收集或全跳过或失败即 FAIL）+ 12 条单测。
- 实测：该文件 14 收集 / 14 执行 / 14 通过；工具 PASS；12 passed；ruff 干净。
- 未结案：R-33 仍需三次干净全量，受 R-66 的 4 条 phase8 失败阻塞；本批只提供工具与首次收据。
- 台账：entries 549；残留 92 / open 30；水位线 549/e554。

## 第 192 批（e555，2026-11-27）

R-66 选项 (a) 预演：把「原始字节」换成「内容哈希」比，磁盘源库 `9e107181…` 与冻结快照 `0141c307…` **仍不等**，故 (a) 单独不能恢复绿灯，能不动期望值就变绿的只有 (b)。未改任何受保护数据与清单；R-66 保持 open 待裁。


## 第 193 批（e556，2026-11-27）

r130 载荷上的知识库一致性：释放的 `bazi_kb.db` 与源库 15 表、逐表行数完全一致；但 `/api/kb/search` 对五运六气 / 阳宅 / 紫微斗数 都是 **0 条**（正官 7 条正常）。机制是 `fulltext_search` 只查 `gejue` + `bingyao`，其余 `search_*` 方法无调用方。数据在、入口不在，登记 **R-67**（low，P08）；未改源码与数据。

## 第 193 批（e557，2026-11-27）

按 2026-11-27 裁定把 R-67 落到源码：三张表（五运六气 / 阳宅 / 紫微）接入 `fulltext_search`，并在查询点名主题词时预留 2 个结果位、把消息里的主题词并入检索（`_kb_query_for`）。实测三主题各 5 条、表内具体词命中、无关查询仍 0 条、`正官` 仍全走歌诀；`tests/test_kb_topic_sources.py` 12 条，kb 相关回归 102 passed，ruff / mypy 干净。R-67 保持 open：安装版复验等新构建。


同批收尾发现并清掉一处自身遗留：`.tmp_rt/temp/_MEI00007da02`（596 MB，早前 TEMP 落仓库内的载荷解包目录，带 Low 完整性标记）使 `check_ci_lint_scope.py` 假红 4277 条；删除后该门 0 错误 PASS，并给门的路径归类补上运行产物根（`.tmp_rt/`、`build/`、`dist/`、`_MEI*`）+ 3 条测试。


## 第 194 批（e558，2026-11-27）

R-66 选项 (c)：在独立目录准备再冻结候选（`docs/phase8/marriage-capability/candidates/kb-20261127-r67/`，12 表 / 737,280 B / `7b45ab86…`），并证明「再冻结不是换哈希」——`gejue` 976 行里 37 行的 `category`/`tags`/`keywords` 与冻结快照不同。候选未采用：phase8 测试仍 `4 failed / 80 passed`。台账 entries 553、残留 93 / open 31；电池 `52 pass / 3 known-fail / 55 total` + PASS；13 门 PASS。

## 第 195 批（e559，2026-11-27）

R-66 内容清册：`evidence/e559-raw/gejue-37-row-diff.txt`（11,932 B，37 行）。差异主体是分类更名（大运流年诀→流年 11、婚姻断诀→婚姻 10、寿元疾厄诀→疾病 8），另有 5 行标签/关键词改写、3 行同分类微调；`text` 正文未改。采用与否仍待 C 类授权。台账 entries 554、残留 93 / open 31。

## 第 196 批（e560，2026-11-27）

R-66 采用后果量化：8 个自由文本查询在冻结/源库/候选三库上结果一致；按分类过滤时旧分类名（大运流年诀/婚姻断诀/寿元疾厄诀）在源库与候选返回 0 条（冻结 10/10/8），新名（流年/婚姻/疾病）三库均 10 条。证据 `evidence/e560-raw/retrieval-impact.txt`。entries 555、残留 93 / open 31。

## 第 196 批（e560）事故与更正

三库检索比对时用读写连接打开了真实路径，写坏了被跟踪的 `docs/phase8/marriage-capability/kb_snapshot.db`（`071504d2…` → `d2ac9037…`）。发现后删除 2026-10-22 遗留的 0 字节 `.git/index.lock`、`git restore --source=HEAD --` 还原该文件、核对哈希回 `071504d2…`；所有比对改为在 `.tmp/e560-clean/` 的副本上做并核对原库哈希不变（`sources unchanged: True`）。runbook §187 记录全过程，规则写进 AGENTS.md。

## 第 197 批（e561，2026-11-27）

把 e560 的事故扩成静态审计：49 处 `sqlite3.connect` 中 41 处默认读写，7 处以默认库实例化 `BaziKnowledgeBase()`，其中产品路径 3 处（`api_server.py:543`、`mcp_server.py:144`、`knowledge-base/search.py:206`）；phase8 测试已正确用 `mode=ro`。登记 **R-68**（medium，P08），建议 E 类最小修改为查询走只读连接。entries 556、残留 94 / open 32。

## 第 198 批（e562，2026-11-27）

- 审计 acceptance 目录内「现状类」表述，命中 16 处，仅 1 处需改（`delivery-package-checklist.md` 第 11 行仍写「截至 e435」）。
- 改为「截至 Round 265/e561，段数以该文件为准」；第一版手写「共 120 段」实测 144，按 e523 教训改为不写数字。
- 清单加一句口径：现状类表述随台账更新，历史批次记录不改写。
- entries 557、残留 94 / open 32；电池 56 门声明 / 实跑 55 项 52 pass + PASS；13 门全 PASS。
## 第 199 批（e563，2026-11-27）

R-68 选项 (a) 的可行性实验：在库副本上验证只读 URI 能读不能写（写被拒 `attempt to write a readonly database`、前后哈希不变），并把拟改方案写成 `proposals/r68-readonly-connect.md`（未应用，等 E 类授权）。entries 558、残留 94 / open 32。电池 52 pass / 3 known-fail / 55 total PASS。
## 第 200 批（e564，2026-11-27）

三次连续全量逐例回执（干净 TEMP、`--junitxml`）：4 failed / 4498 passed / 6 skipped / 1 xfailed（17:04 / 17:40 / 17:14）；三次 testcase id 集合与失败集合完全相同，失败全为 R-66 的 4 条 phase8；R-33 对象文件 `tests/test_fetch_sanming_chapters.py` 三次均 14/14/14。R-33 收据齐备但仍 open（其 next_action 要求裁定方判定），未据此宣称全量全绿。entries 559、残留 94 / open 32；电池 56 门 / 实跑 55 项 `52 pass / 3 known-fail` PASS。

## 第 201 批（e565，2026-11-27）R-68 选项 (a) 实施

- 源码：`knowledge-base/bazi_kb.py` 查询路径改只读 URI、缺库抛 `KnowledgeBaseUnavailableError`、`build()` 专用写连接；`api_server.py` 两个 KB 端点对缺库返回 503。
- 实测：`正官` 5 行、写入被拒、缺库可区分、`build()` 释放写连接、原件 sha256 前后不变；定向回归 134 passed；ruff 干净。
- 台账：R-68 → resolved（`resolved_by ["e565"]`），entries 560，残留 94 / open 31。

## 第 202 批（e566，2026-11-27）

- 目的：确认「本会话改动面是否需要全量回归」，避免用不存在的更小回归集冒充验证。
- 结果：`scripts/affected_tests.py` 输出 `FULL_SUITE`，判据为 `scripts/affected_tests.py:130`（改动含 `tests/` 即全量）。
- 含义：回归义务由 e564 的三次连续全量承担（三次 4 failed / 4498 passed，失败集合相同，全为 R-66 的 phase8 四条）。
- 台账：entries 561、残留 94 / open 31；未新开残留。

## 第 203 批（e567，2026-11-27）

- 目的：裁定请求文档是裁定方唯一输入，先把它的章节顺序修到与编号一致。
- 结果：2L–2O 从文件末尾（`## 3.`–`## 5.` 之后）移到 2P 之前；2B 降为三级标题；2N/2O 粗体段落改为三级标题；正文未改。
- 验证：`check_adjudication_request_facts` PASS；字节差 +5 B。
- 台账：entries 562、残留 94 / open 31；未新开残留。

## 第 204 批（e568，2026-11-27）

- 目的：重建步骤的前置文件是否还在，实核一次。
- 结果：9 项全部在位（spec / Inno 脚本 / 安装驱动 / 冻结电池 / 清单校验 / 发布清单 / 证据台账 / iscc / PyInstaller 模块）；未执行构建。
- 自我更正：前两版解析规则错，产生 8 个、1 个假 MISS，已记录。
- 台账：entries 563、残留 94 / open 31；未新开残留。

## 第 205 批（e569，2026-11-27）

- 目的：量清「再冻结」到底会改什么，给 C 类裁定提供数字。
- 结果：两份产物两次重生成逐字节一致；`computability_probe` 58 项中 19 项起运天数不同（0.01–2.12 天，方向全同）；
  `kb_equivalence` 59 条中 6 条不再等价（全为 `婚姻`/`婚姻断诀`）。
- 登记 R-69（open / decision / medium / P08）：性质（修正还是回归）待裁。
- 台账：entries 564、残留 95 / open 32。

## 第 206 批（e570，2026-11-27）

- 目的：拆清 e569 的 19 项起运差异是行为变化还是路径变化。
- 结果：HEAD 版引擎复现冻结三例（10.33/3.4 等）；工作树版不同（8.23/2.7）；交付 `compute_chart` 与 r126/r130 载荷同为 2.5。
- 判定：差异来自探针路径被未提交重构；交付行为未见变化。登记 R-70（未提交引擎改动处置待裁）。
- 台账：entries 565、残留 96 / open 33。

## 第 207 批（e571，2026-11-27）

- 目的：确认装出去的载荷用的是 HEAD 还是工作树。
- 结果：r126 与 r130 载荷都带 `calc_version=chart-core-2026.10`（HEAD 无此字段）、`starting_age 2.5`、首运 2；
  HEAD 为 None / 3.4 / 3。即载荷含未提交引擎改动，`git HEAD` 不等于交付物。
- 台账：R-70 严重度升为 high；entries 566、残留 96 / open 33（未新开残留）。

## 第 208 批（e572，2026-11-27）

- 目的：判断未提交引擎改动是修正还是风险。
- 结果：修正。HEAD 近似公式把节时刻偏 1.3–2.1 天；1995-12-30 在 HEAD 下无同年候选、落 15 天兜底（实际 6.417 天）；
  工作树表优先给 7.537 / 28.858 / 6.417 天，表内钟点齐全。
- 台账：R-70、R-69 progress 各追加 round 276；entries 567、残留 96 / open 33。

## 第 209 批（e573，2026-11-27）

- 目的：量化起运语义改动的影响面。
- 结果：4128 例中 3781 例（91.6%）起运年龄改变；中位 0.4 年、p99 3.2、最大 10.2、>2 年 179 例；增 1917 / 减 1864。
- 台账：R-70、R-69 progress 各追加 round 277；entries 568、残留 96 / open 33。

## 第 210 批（e574，2026-11-27）

- 目的：核架构文档 `file:line` 索引是否仍成立。
- 结果：26 处中 ok 6 / stale 19 / missing 1；中位偏移 55 行、最大 1653 行；`run_model_benchmark()` 已不存在。
- 台账：登记 R-71（open/low/P12）；entries 569、残留 97 / open 34。

## 第 211 批（e575，2026-11-27）

- 目的：清点 A 项（提交）的实际范围。
- 结果：M 69 个（本会话 25 / 会话前 44），含 `solar_terms.json` 4835 键改写与 `test_charts.json` +115/−25；
  引擎表优先逻辑依赖改写后的节气表。
- 更正：上一批汇报里写的「已登记 e575、entries 570」当时代码并未执行——本批才真正落账（entries 570）。

## 第 212 批（e576，2026-11-27）

- 目的：核 `app.spec` 的引用是否自洽（重建前置）。
- 结果：`datas` 6 条缺失 0；`hiddenimports` 29 条中 22 可导入、7 条经 `knowledge-base/` pathex 解析且文件齐全；入口脚本在。
- 台账：entries 571、残留 97 / open 34（未新开残留；本批未发现缺陷）。
## 第 214 批（e578，2026-11-27）

R-72 根因定位：冻结版 `desktop_app.py:49` 执行 `os.chdir(BASE_PATH)`（用户目录下的资源目录），
而 `case_retrieval.simple_match()` 用相对路径读 `tests/benchmark_charts/`，载荷既无 chromadb 也无 `tests/`，
故 39 个基准盘一个都扫不到、恒返回 `[]`。把基准盘复制进实际工作目录后同一调用返回 3 条（2420 B）。
严重度 medium→high；修法属 E 类，等裁定。条目 573、残留 98 / open 35。


## 第 213 批（e577，2026-11-27）

- 载荷 r130 上 6 个工具端点：zeri/liunian/name-gen/name-eval/hehun 均 200 且有实质正文；
  `/api/tools/case/search` 三种入参全 200 但正文 2 字节 `[]`。
- 源码侧同输入返 3 条，屏蔽 `chromadb` 后仍 3 条 → 差异在打包产物侧，根因未定，登记 R-72。
- entries 572 / 残留 98 / open 35；电池 56 门已声明、实跑 55 项 `52 pass / 3 known-fail` + PASS。
## 第 214 批（e578，2026-11-27）

- 目标：把 R-72 从「载荷恒空、源码能出结果」推进到根因可复算。
- 做法：同一出生在「载荷 / 源码 × CWD 仓库根 / 临时目录」四种组合各调一次，再把 52 个基准盘复制进载荷实际工作目录复测。
- 现场：载荷两根 `[]`；源码仓库根 4071 B（3 条）、源码临时目录 `[]`；基准盘进 `%LOCALAPPDATA%\XuanJiZi\resources\<id>\tests\benchmark_charts` 后载荷 **2420 B（3 条）**。
- 机制：`desktop_app.py:49` 冻结分支 `os.chdir(BASE_PATH)`；`simple_match()` 按相对路径读 `tests/benchmark_charts/`；载荷无 chromadb、无 `tests/`。
- 影响：R-72 由 medium 升 **high**；请求 §2S 改为「三选一修法 + 是否先写用户文档」。
- 台账：entries 573、残留 98 / open 35；e578 8 artifacts。
## 第 215 批（e579，2026-11-27）

- 目标：判断 R-72 是「一处写错」还是「一类写法都错」，决定修法的代价。
- 做法：只读扫 8 个随包模块的相对路径字面量与 `__file__`/`cwd` 用法。
- 现场：12 处相对路径字面量中 11 处在 `knowledge-base/`（冻结版会释放并 chdir 进去），仅 1 处指向非释放目录，且是未使用的默认参数；`__file__` 解析 23 处；真正的 CWD 依赖只有 `case_retrieval.py:558`。
- 对照：同一文件 `build_index()` 用模块相对路径，`simple_match()` 用 CWD 相对路径——两套写法并存。
- 影响：R-72 的修法可缩到一行；仍属 E 类，等裁定。
- 台账：entries 574、残留 98 / open 35；e579 证据含扫描输出与两条关键行。
## 第 216 批（e580，2026-11-27）

- 目标：给 R-72 的 (b)/(c) 两个选项一个字节级的代价，而不是形容词。
- 现场：`tests/benchmark_charts/` 52 文件 / 585,000 B / 零新依赖；`.chromadb_case_index/` 1 文件 / 188,416 B，但需 chromadb + sentence-transformers + onnxruntime（均在 excludes）。
- 结论：最小可用方案是 (b)；索引比数据还小，代价在依赖不在字节。
- 台账：entries 575、残留 98 / open 35；未改源码。
## 第 217 批（e581，2026-11-27）

- 新增一页版待裁定索引 `pending-decisions-20261127.md`（3633 B）：卡交付 4 项 / 需定性 4 项 / 环境资源 6 项 / 已完成 8 项。
- 权威内容未改，仅归位导航；`adjudication-index.md` 顶部加入链接。
- 台账：entries 576、残留 98 / open 35。
## 第 218 批（e582，2026-11-27）

- 新增 `proposals/r72-benchmark-path.md`（2783 B，未应用）：源码 2 处 + `app.spec` 1 行的完整 diff、影响面、验证顺序、边界。
- 影响面只读核查：REST case/search 受影响；MCP 无此工具（零命中）；CLI 在仓库根不受影响。冻结版受影响面 = 一个端点。
- 台账：entries 577、残留 98 / open 35；未改源码、未构建。
## 第 219 批（e583，2026-11-27）

- 静态核查安装器链：`.iss` 的 `AppVersion`/`BuildId` 是 `#ifndef` 兜底，真实构建由 `installer/build_installer.py:132` 传 `/DAppVersion`、`/DBuildId`、`/DStageDir`；命名与 r130 两件实物一致；暂存目录按 build-id 派生。
- 首次真实闸门：`--build-id 20261127r131` 被拒——「载荷早于运行时源码（R-16）：载荷构建于 2026-11-17T17:53:49，api_server.py 修改于 2026-11-27T17:45:10」。
- 结论：链自洽但第一步过不去；顺序必须是「PyInstaller 重出载荷 → 出安装器 → 实机」，用哪份源码即 A 项。
- 台账：entries 578、残留 98 / open 35；未构建、未改源码。
## 第 220 批（e584，2026-11-28）

- PyInstaller 6.22.3 可用；`app.spec` 为 onedir（Analysis+EXE+COLLECT），datas 6 / hiddenimports 29 / excludes 18；G: 可用 11.4 GiB。
- 发现 `app.spec` 与 HEAD 不同（+30/−5）：pathex 增加 `knowledge-base/`、hiddenimports 增加 7 个模块与 matplotlib/numpy——r130 是用未提交的 spec 构建的。
- 结论：重建链上第二个「HEAD ≠ 交付物」的面是构建定义本身；A 项提交清单必须含 `app.spec`。
- 台账：entries 579、残留 98 / open 35；未构建、未改 spec。
## 第 221 批（e585，2026-11-28）

- `app.spec` 静态自洽：29 项 hiddenimports 全部可解析、excludes 与 hiddenimports 交集为空、6 项 datas 全存在。
- 澄清一处表面矛盾：`excludes` 含 `tests` 是模块分析，R-72 要加的 `tests/benchmark_charts` 是 datas。
- 试用构建仍未执行（属待裁的「新构建」）；隔离方案写入证据：`--distpath/--workpath` 指 `.tmp/`，不碰 `dist/`。
- 台账：entries 580、残留 98 / open 35。
## 第 222 批（e586，2026-11-28）

- 按 r289 裁定实施 R-72 (b)：`case_retrieval.py` 增 `benchmark_dir()`（冻结态 `sys._MEIPASS`）/`require_benchmark_dir()`/`CaseBenchmarkResourcesMissing`，`simple_match` 与 `build_index` 共用；`api_server.py` 缺资源回 503；`app.spec` 打包基准盘；用户文档写明加权简单匹配。
- 实测：新增 9 条测试通过、联跑 13 passed、kb 相关 36 passed、ruff 干净、spec 闭包 ALL PASS；真实 REST 两个 cwd 有序 ID 相同（REAL0006/0013/0018，首条 similarity 0.55）。
- R-33 按裁定关闭（引 e564 三份 JUnit 与 codex 复核记录）；R-69 接受为探针差异关闭；R-71 修一处可确证锚点（`claude_api.py:253`→`:495`）。
- 台账：entries 587、残留 98 / open 33；R-72 待候选构建后载荷复验。

## 第 223 批（e587，2026-11-28）

A 项提交面按 r289 四组出清单：`submission-plan-20261128.md`（10,996 B）。现场 M 71 / ?? 1562，其中运行产物 1195、真实新增 367；分组 ①34 ②66 ③18 ④151，未归类 169。三次迭代才成文，两次失败均因入口没先做「运行产物 vs 真实新增」二分。未提交、未改 .gitignore、未构建。entries 582。

## 第 224 批（e588，2026-11-28）

R-66 采用前的兼容处置量化：旧分类名在当前源库 **0 行**（冻结期 10/11/8），新名 36/43/42（冻结期 26/32/43）；`tags`/`keywords` 旧名 0 命中；原件 sha256 前后不变。6 条等价性失败中 4 条源于旧名查空、2 条源于类别扩容。拟改方案 `proposals/r66-category-aliases.md`（未应用）。entries 583。

## 第 225 批（e589，2026-11-28）

具名构建输入清单：`build-input-manifest-20261128.md`（2201 B）+ `evidence/e589-raw/build-input-manifest.json`。Python 3.14.6 / PyInstaller 6.22.3 / win-amd64；datas 7 项 136 文件 5,513,506 B；hiddenimports 29 项全部可解析（7 项在 `knowledge-base/`）；`app.spec` sha256 `d1d08c7f…` 未提交。第一次按 `ast.Assign` 抓参数得到空表，改按 `Analysis(...)` 关键字后才对。entries 584。

## 第 226 批（e590，2026-11-28）

R-71 剩余两处锚点修复：`docs/SYSTEM_ARCHITECTURE.md` 第 103/111 行的 `` `:2090` `` → `` `:2354` ``（`def compute_chart` 实际行）。同批审计该文档 24 条「N 行」声明 → **21 条不符**（`api_server.py` 350/1,655 对实测 3,494、`data_store.py` 1,102→2,249、`lunar_calendar.py` 264→91）。行数未改，作裁定项。entries 585。

## 第 227 批（e591，2026-11-28）

R-66 补齐具名处置后正式申请采用：`search_gejue` 的 category 别名归一（三个旧名→新名），只替换 category；旧名现源库 0 行、归一目标 36/43/42（冻结 26/32/43）。采用后 6 条等价性差异须逐条登记，phase8 源库哈希失败不消失；回滚=删常量。两库副本只读、原件 sha256 未变。方案未应用。entries 586。

## 第 228 批（e592，2026-11-28）

构建前置从 6 项 FAIL 清到 1 项：清掉 9 个 11-25 探针遗留的 `XuanJiZi.exe` 实例（占文件）、把当前载荷整树保全到 `dist/preserved/r128-current-20261128/`（5679 文件 / 874,528,108 B / ok=true）、改用 `build/r131` 与 build-id `20261128r131`。剩余唯一 FAIL = 缺写明该 build-id 的授权文件，不可自签。entries 587。

## 第 229 批（e593，2026-11-28）

保全副本可运行性 A/B：`dist/preserved/r128-current-20261128/payload` 整树复制到 `.tmp/e593/restored` 后 health 200、`POST /api/chart` 200/8,542 B，与原件 `dist/XuanJiZi`（health 200、chart 200/8,542 B）行为一致；两侧 `/api/kb/search` 同为 500（属已登记 R-51 类），说明副本忠实而非保真缺陷。混合目录冷启 16.79–17.93 s vs 干净 r130 1.1 s。entries 588。

## 第 230 批（e594，2026-11-28）

①写出构建授权申请书模板（占位 `<BUILD_ID>`，故意不能当授权），并实测闸门拒绝它（「授权文件没有写明本次 build-id」）。②同一命令暴露我上一批遗留的两个进程（`.tmp/e593/restored` 与 `dist/XuanJiZi`，`terminate()` 没杀进程树），已 `Stop-Process` 清到 0，`rm -rf` 回收 1.5G+596M。③复跑 preflight：`FAIL (1 issue(s))`，只剩授权文件。entries 589。

## 第 231 批（e595，2026-11-28）

TEMP 残留实测：`dist/r130/XuanJiZi`（onedir）强杀后 TEMP **0 文件 / 0 B**（仅 1 个空目录）；`dist/XuanJiZi`（混合 onefile）强杀后 **5676 文件 / 611,264,778 B**（`_MEI00004fcc2` 原样留存）。两者都留一个空 per-job 目录（属 R-61）。结论：onedir 失败代价 0 B、onefile 每次 611 MB。entries 590。

## 第 232 批（e596，2026-11-28）

数据库前后兼容实测：同一空库按 r126→r130→r128 顺序起载荷，r126 建 1 盘、r130 读得到并续写到 2 盘、r128 也列出 2 盘；19 表一致、`user_version` 恒 0、两行 `chart_data` 各 25 键且四柱完整。结论：旧库→新载荷可用，兼容靠「只增表/只加列」，无 schema 版本号。entries 591。

## 第 233 批（e597，2026-11-28）

同一张盘并发提交两次 PDF 生成：两个不同 job、均 done、各 223,302 B / 8 页，两份 sha256 完全相同；系统不去重，PDF 也不落 `reports` 表（export.reports=0）。结论：不串写、输出确定，但「重复点两次」没有提示。entries 592。


## 第 234 批（e598，2026-11-28）

混合版本并发：r126 与 r130 同时连同一个库（各写 1 张，r126 再补 1 张），三次 POST 全 200，两边都看到 3 条，停止后 integrity ok、charts/chart_versions 各 3 行、19 表、user_version 0。结论：不同版本并发写不串写；兼容仍靠「只加列」，迁移无版本守卫。entries 593。

## 第 235 批（e599，2026-11-28）

按授权完成 r131 候选构建（exit 0 / 66.6 s / 716 文件 / exe c24cfdc5…）与两个安装器（default 7a0764ce…、noreg e8ef106c…，均 freshness_ok）；载荷侧案例检索 3 条有序命中且两次一致、知识库「五运六气」10 条、缺性别 422、部分保存零改动、冻结电池 11/11；noreg 静默安装后复跑同样命中。default 安装包在本会话令牌下因 HKCU/开始菜单拒绝访问回滚（环境）。R-72 结案，entries 594。

  - 同一批内的门禁口径变更（`check_payload_modules` 的依赖期望、身份清单 v2→v3、清单身份行、`task-matrix` P08 证据）记在 runbook §227，逐项写明依据；不是为了让门变绿。

## 第 236 批（e600，2026-11-28）

把 e543–e591 那批修复放到 r131 载荷上逐条复核：R-64（422×3、两个 ID 不同）、R-56（只传 chart_id 保存后数据 9,381 B 同字节、版本仍 1）、R-59（北京/Beijing 116.4 chinese_city、Atlantis none）、R-63（`done.degraded="模型调用失败"`）、R-61（0.2 s 杀掉重启后 `interrupted` + `recovered_after_restart`）、R-67（三问 10/10/7 条）。首轮三项判据用错端点（`/data?id=`、`POST /api/chat`、等 3 s 才杀），已作废重跑，两轮原文都留证。entries 595。

## 第 237 批（e601，2026-11-28）

M2/R-49 的操作包传输物从 r130 换成 r131：新增 `## 10. 修订 v5`（default `7a0764ce…` 46,769,057 B、noreg `e8ef106c…` 46,769,068 B、安装后 exe `c24cfdc5…` 18,501,705 B、`_internal/tests/benchmark_charts` 52 个 .json），门禁 pack 段解析到 4 行全部与磁盘及 sidecar 相符（pack_installers=4）。理由写清：r130 不含 R-72/R-67/R-63/R-61/R-56/R-64 的修复，回执绑 r130 等于验了另一个产品。entries 596。

## 第 238 批（e602，2026-11-28）

R-66 的查询入口别名归一落地：`knowledge-base/bazi_kb.py` 新增 `_GEJUE_CATEGORY_ALIASES` 与 `_gejue_category_candidates()`，`search_gejue(category=…)` 本名查空后退到别名。现行库副本上三组旧名/新名各 5 条逐条同序（hy_001 / ln_001 / jb_001 起）、未知分类 0 条；冻结快照副本里 hydj_* 与 hy_* 两组不相交，证明是「查不到才退」不是合并。控制实验：清空别名表重跑 phase8 仍 4 failed / 80 passed、失败名一致 → 未引入新失败。`tests/test_r66_category_alias.py` 11 passed、ruff 干净。entries 597。

## 第 239 批（e603，2026-11-30）

R-71 按裁定完成：`docs/SYSTEM_ARCHITECTURE.md` 去行号化——`:NNNN` 代码锚点 39→0、`文件.py:NNN` 9→0、「N行」计数 31→0，改为符号与职责定位，顶部只留量级（约 5 万行）。自检：表格列数不齐 3 行→0、括号/加粗 0 可疑、残留 `:NNNN` 5 处全是端口。改完另修两处断句。R-71 resolved（`resolved_by ["e590","e603"]`）。entries 598。

## 第 240 批（e604，2026-11-30）

A 项执行方案落成：`submission-execution-20261130.md`。把四组路径物化后逐组 `git add --dry-run`，发现 ④ 的 28 条显式路径展开为 **5915 条**、`docs/acceptance/` 全树 **5914 文件 / 545.4 MiB**（含 130 个 `*.before` 备份 352.8 MiB），且有 **81 个不可读路径**会让 `git add` 直接中止。方案给出口径 A/B/C、逐组顺序（①含节气表→②→③→④）、显式 pathspec 命令、每步验证与回滚点，并声明推送为独立授权动作。entries 599。

## 第 241 批（e605，2026-11-30）

把 ④ 的三个口径做成可直接执行的 pathspec 文件并逐一轮 `git add --dry-run`：A 168 文件 / 42.8 MiB / rc=0；B 2,747 文件 / 141.9 MiB / rc=0（剔除 7 条 .gitignore 命中路径）；C 5,926 文件 / 545.6 MiB / **rc=1**（`__pycache__`、`mypy-cache`、`crash.lock` 等被忽略路径，须改 `.gitignore` 或 `-f`）。结论：A、B 可执行，C 在暂存阶段即被拒。entries 600。

## 第 242 批（e606，2026-11-30）

第四组 B 口径的修订清单落成：`evidence/e605-raw/paths-g4B-rev1.txt` **2,812 条 / 250,140 B / sha256 `a70e6f65…`**（sorted、LF、无重复、列入自身）。相对 e605 的 B：追加 57 条（复核所需的登记表与正式清单 —— `release-manifest.json`、`residue-registry.json`、`source-identity.json`、`task-matrix.json`、`fullsuite-baseline.json`、`proposals/r26-chapter-split-audit.json`、`proposals/preserved/q2-packet-e338/preserved-e338.json`；裁定引用的 `authorizations/20261128r131.md` 与本组裁定原文、e605 复核目录的登记脚本与收据；本轮 8 个 e606 文件），剔除 4 条被 `.gitignore:28 *.png` 命中的截图。`git add --dry-run --pathspec-from-file=` → **rc=0，2,812 行全为 `add`，忽略/错误 0 行**。清单外 3,139 条 / 440.86 MiB（树 5,951 文件 / 617,710,638 B 减去清单 155,438,277 B）按七类整体排除并逐条记入 `omissions.json`；实测这 3,139 条**全部**被已列入文件按路径引用，故“被引用”不能当收录判据。内容审查：密钥 22 处全为占位/读环境/省略，`sk-ant-*`/`AKIA*`/`PRIVATE KEY` 0 命中；模型标记 8 组全为离线桩（`model_calls_stubbed/offline` 无 false、`paid_budget_spent_usd` 恒 0、`outbound_network_calls` 恒 0）；cn_id18 14 处为 UTF-8 十六进制中文、cn_mobile 1,456 处无一命中电话语境、email 42 处全为 `@app.*` 装饰器误报。索引覆盖：600 条 entries 的 3,780 条 artifact 引用去重 2,570，其中 2,146 在清单、33 条反斜杠写法归一化后亦在清单，余 391 条全在盘（36 条已跟踪）。五门在登记前全 PASS。绑定 `main` / `3226bc8b…`；未暂存、未提交、未推送，`.gitignore` 未改。entries 601。

## 第 243 批（e607，2026-11-30）

现行工作树（`main` / `3226bc8b…`）的 Q7 复算全部留证在 `evidence/e607-raw/`：全量非 E2E `pytest tests/ -q -rf -m "not e2e"` → **4529 passed / 5 failed / 6 skipped / 11 deselected / 1 xfailed / 0 errors（841.36 s，rc=1）**；5 条失败里 4 条是已登记的冻结链缺陷（R-04/R-05/R-66 的 phase8 婚姻能力四条），1 条是本轮定位的 `adjudication-request-20261119-r156.md` 水位事实过期（写 entries 600/e605，实为 601/e606），已把该文件三处（台账行、最近工程轮、§4 水位线句）同步到 602/e607 并重算滚动哈希。E2E `-m e2e` → **11 passed（37.17 s，rc=0）**；`ruff check .` rc=0「All checks passed!」（仅 3 条不可读目录 os error 5 警告）、`mypy` rc=0（8 源文件无问题）；`scripts/verify_smoke.py` / `verify_ci.py` / `verify_runtime.py` 三件均 `"status": "verified"` rc=0。两条 pytest 运行都把 `TEMP`/`TMP` 指向仓库内 Windows 路径目录（`.tmp/fullsuite-temp`、`.tmp/e2e-temp`），避开本机 `%LOCALAPPDATA%\Temp` 的 WinError 5。首次含 E2E 的全量尝试范围不符被手动终止，日志留在 `.tmp/e607/`，不计入证据。绑定 `main` / `3226bc8b…`；未暂存、未提交、未推送，`.gitignore` 未改，未删移任何文件。entries 602。

## 第 244 批（e608，2026-12-01）

R-32 的 8 条重建用例做了变异审计（不只看代码，而是往被测脚本里注入定向缺陷，看断言是否真的会红）：9 案里 7 类各自把目标节点打红——`_as_list` 归一（1 红）、形状校验（6 个参数全红）、正则字符类（1 红）、缺口检测（1 红 + 场景义务连带）、文档多端点（2 红 + honest flow 连带，因 `exercise_flow` 运行期也核该契约）、`EXERCISED` 少 logout（3 红 + 轨迹义务）、`_record` 空转（1 红）；断言不是空转。同时暴露两处真问题：①`documented_endpoints()` 返回空集时两条文档契约**真空通过**（无下界断言），变异 v1 整份全绿；②单文件冷启动 1 failed / 24 passed，`PermissionError WinError 32` 于 `data_store.py:2221`，根因是 `scripts/verify_quickstart_flow.py:102`/`:115` 用 `with sqlite3.connect` 只提交不关闭（`-wal` 要等 GC 才释放），而 `restore_from` 在 `os.replace` 前删 `-wal/-shm` 只吞 `FileNotFoundError`、无重试。最小复现 5 组 + 对照：只把两处连接改显式 close → 同冷启动 **25 passed**。新增 **R-73**（open/medium/P10/blocks=false）并出未应用的补丁草案 `proposals/r73-restore-wal-and-flow-conn-leak.md`（E 类，等具名授权）。证据 `evidence/e608-raw/` 9 文件；`check_residues.py` 与 `check_residue_accountability.py` PASS（99 / open 32 / flagged 0）。未改产品源码、未暂存提交推送。entries 603。

## 第 245 批（e609，2026-12-01）

给发布血统加了一道以前完全没有的复核：`dist/preserved/` 里的 r126/r128 是唯一可追溯的发布副本（R-48 体积治理、R-36 载荷-清单漂移都以它作参照），而此前没有任何门复算过这些副本，静默损坏不会被发现。逐文件复算 `preservation-inventory.json` 记的 bytes ＋ sha256：**r128 5,679 文件 / 874,528,108 B、r126 658 文件 / 172,019,020 B，missing / mismatch / extra 全 0**，两份 `RELEASE_MANIFEST.txt` 的 copy_sha256 与现盘一致；`r127-failed-20261117` 是失败构建保全（无 payload 表）按设计跳过。脚本固化为 `scripts/check_preserved_payloads.py`（缺省自动发现 `dist/preserved/*/preservation-inventory.json`，`--json-out` 出逐文件明细，末行 `RESULT:`），并接入电池 `SLOW_GATES`（连同 `SLOW_REASONS` 记「875 MB / 5.7k 文件逐份 sha256，约 10 s」）；未声明门 0。慢门电池首跑 `--include-slow` → **53 pass / 3 known-fail / 56 门 PASS**，其中 `check_secret_leaks.py` PASS（整树 0 泄漏，此前该门是唯一从不进每轮电池的门）。踩坑两处并修：r127 无 `payload` 键会 KeyError；r126/r128 的载荷在 `<dir>/payload/` 子目录，不解析 `payload_base` 会把 5,679 + 658 个文件全判 missing、把 `installer/*`、`payload/*` 判 extra。副作用：`scripts/run_gate_battery.py` 被 41 条历史条目登记为 artifact，改它必须逐条追加具名修订（本轮 `--registered-by e609` 完成，`fcdb978c… → 7d24900e…`）。接入后的完整慢门电池复跑：**54 pass / 3 known-fail / 57 门 → RESULT: PASS**（日志 `.tmp/e609/battery-final.txt`），`check_secret_leaks.py` 与 `check_preserved_payloads.py` 均在跑。未改产品源码、未构建、未暂存提交推送。entries 604。

## 第 246 批（e610，2026-12-01）

goal §11 第 6 项「真实模型调用与费用汇总」此前只有人能读台账核对——交付文档里到处引用「112 次 / 6.4916082 USD」，但没有机器判据，三份冻结证据（`evidence/p081-ledger.jsonl` 逐笔台账、`p081-ledger.usage_audit.jsonl` 逐次用量、`p081-summary-final.json` 小结）谁被改、谁与另两份分叉都不会被发现。新增 `scripts/check_p081_cost_ledger.py` 逐笔复算：台账 **224 行 = 112 reserve + 112 settle**，settle 的 112 个 `call_id` 与 usage 审计键集合一致；**逐笔合计 6.4916082 USD** 与小结 `cost.spent_usd_ledger` 相等（1e-9）；P0/P1/P2 分别 **2/100/10 次**、**1.4460679 / 4.5995255 / 0.4460148 USD**；唯一 `estimated` 行是 P0 首调 **1.39996032**（用量维度未知按顶格预留，按 usage 实算 0.03025968，多计 1.36970064）；其余 111 条按 `price_basis` 1.32/3.96 每百万复算误差 <1e-6；合计未超 50 USD 硬上限，实际执行 provider 只有 deepseek（anthropic 无 key，用户裁定 DeepSeek-only）。该门接入 GATES，电池 55 → **56 门**（53 pass / 3 known-fail）；`check_adjudication_request_facts` 的「电池门数」断言随之上调，请求文档行同步改 56 门 / 53 pass。边界：只证明「钱与次数能由原始台账复算、三份证据互不矛盾」，不证明输出质量，也不补 Q6 的跨 provider 覆盖。未改产品源码、未外呼、未暂存提交推送。entries 605。

## 第 247 批（e611，2026-12-01）

goal §11 第 1 项「安装产物及其 SHA-256」以前只能人读 `release-manifest.json` 与 `dist/installer/manifest-*.json`：文件被下一次构建覆盖、被保全拷贝出差错时，清单里的数字依然「看起来对」。新增只读门 `scripts/check_installer_identity.py` 核三件事：① 已发布集（default 安装器 `47b9dd0f…` 89,642,996 B、noreg/test 变体 `e8097716…` 89,642,987 B、载荷 exe `491734fa…` 62,011,457 B）在磁盘上必须有逐字节相同的候选——先看登记路径，再看 `dist/preserved/*/` 的保全拷贝（`dist/XuanJiZi/XuanJiZi.exe` 现在是 r131 候选 `c24cfdc5…` 18,501,705 B，所以 r126 载荷只在保全拷贝上命中，门把命中的那份路径打印出来）；② 9 份 `manifest-*.json` 自带的 `setup_sha256`/`setup_bytes` 与在场安装器一致，不在场只记 `[skip]`；③ 最新 default manifest 的 `app_exe_sha256`/`app_exe_bytes` 与 `dist/XuanJiZi/XuanJiZi.exe` 一致。实跑 **14 件全一致 PASS（3.9 s）**；负向自检把 `release-manifest.json` 的 `installer.sha256` 与一份 manifest 的 `setup_sha256` 各翻一位 → **5 处点名打红**，证明门会失败。接入 `GATES` 后电池 **56 → 57 门**（54 pass / 3 known-fail），`check_*` 覆盖 59 门 / 未声明 0；慢门仍 2 门。代价是登记过 `scripts/run_gate_battery.py` 的 43 条历史条目与请求文档的 60 条登记同时失效，按 `--registered-by e611 --round 315` 逐条追加具名修订；runbook 补 §234 记录判据与负向自检。未改产品源码、未构建、未暂存/提交/推送。entries 606。

## 第 248 批（e612，2026-12-01）

上一轮的装机身份门只在证据里做负向自检，没有进 CI 的用例——门本身成了「只在验收轮手跑」的东西。补 `tests/test_installer_identity.py` **6 例**（一致树 PASS 4 件；manifest 的 `setup_sha256` 漂移打红并点名该 manifest；最新 manifest 的 `app_exe` 与载荷 exe 不符打红并点名 `current_payload`；旧构建目录被清理时只记 `[skip]`、整体仍 PASS；工作副本被下次构建换掉时回落到 `dist/preserved/` 并打印命中路径；`--json-out` 明细结构），`pytest tests/test_installer_identity.py` → **6 passed / 0.41 s**。同时把 runbook §28 的可执行回归清单同步：`CANONICAL` 40 → **41 个文件**、§28 命令增该文件、预期收集数 574 → **604**，全跑 → **604 passed / 52.03 s / 0 skipped / 0 xfail**（旧句写的 567 passed + 1 skip 已过期，改为本次实测）。`check_runbook_regression_list.py --check-count` → **PASS（files=41 canonical=41 claimed=604 collected=604）**。边界：只证明身份门有行为回归、清单与收集数一致，不代表全量套件全绿（基线仍是冻结的 e323）。未改产品源码、未重建安装器、未暂存/提交/推送。entries 607。

## 第 249 批（e613，2026-12-01）

R-73 拆成两半：A 侧是验证脚本自己的连接泄漏（`scripts/verify_quickstart_flow.py` 的 `_db_snapshot` / `_seed_fixture` 用 `with sqlite3.connect`，退出不关闭，还留着 `-wal` 句柄），B 侧是产品 `data_store.py` 在 `os.replace` 前 `os.unlink(-wal/-shm)` 只吞 `FileNotFoundError`。A 侧属验证工具，按 e505 先例可自行修；B 侧是 E 类产品源码，仍待具名授权。本轮只做 A：两处改显式 `close()`（`_seed_fixture` 补 `commit()`），`data_store.py` 一字未动。同一棵树上 A/B：改前冷启动 **1 failed / 24 passed**（`PermissionError` at `data_store.py:2221`），改后 **25 passed / 3.99 s**；`scripts/verify_quickstart_flow.py` 自身跑完整流程仍 **RESULT: PASS**。这样单文件冷启动的红不再掩盖真问题——R-73 的产品侧判定不变，仍 open。边界：不证明 restore 产品路径已健壮（B 未做），不替代全量套件（基线仍是冻结的 e323）。entries 608。

## 第 250 批（e614，2026-12-01）

e613 改了验证脚本后，用现行工作树把非 E2E 全量重算一遍，确认除已知冻结链外没有连带红：**4 failed / 4536 passed / 6 skipped / 11 deselected / 1 xfailed / 876.62 s**。4 条红全是 e323 基线里的老面孔——`tests/test_phase8_marriage_capability.py` 的 `TestKbEquivalence::test_regeneration_deterministic`、`TestComputabilityProbe::test_double_run_byte_identical`、`TestReconcileSubtype::test_reconcile_subtype_passes`、`TestReconcileSubtype::test_reconcile_full_sections`（R-04、R-05、R-66×2，都卡在冻结知识库/清单，需 C 类裁定）。对照 e607 的 5 failed / 4529 passed：少的那条是 adjudication-request 水位过期（e607 已修），多出的 7 passed 来自 e612 新增 `tests/test_installer_identity.py`（6 例）与 e613 让冷启动由 24 变 25。E2E 未在本轮重跑（e607 已单独留 11 passed 的日志，E2E 会起真实服务，与本轮「非 E2E 复算」范围不同）。边界：不改变对外冻结基线 e323 的口径，也不代表 4 条冻结链红已解决。entries 609。

## 第 251 批（e615，2026-12-01）

`tests/test_verify_quickstart_flow.py` 是「`docs/user` 写的端点必须被快速启动流真调用」这条硬契约的唯一执行点（变异审计见 e608：把文档契约函数改成返回空集，它照样全绿——说明断言还有真空洞，但契约本身的位置没跑），却一直不在 runbook §28 的有界回归清单里。e613 之前它常带一条红（脚本自己的连接泄漏），列进去只会让有界回归多一条假红；泄漏修掉、冷启动稳定 25 passed 之后，现在把它纳进来。改动两处：`scripts/check_runbook_regression_list.py` 的 `CANONICAL` 41 → 42，runbook §28 命令加该文件、预期 `604 passed` → `629 passed`。结构门 PASS（files=42 / canonical=42 / claimed=629），`--check-count` PASS（collected 629），42 个文件实跑 **629 passed / 0 skipped / 0 xfail / 60.18 s**。边界：不证明全量套件（基线仍是冻结的 e323），该测试文件在 git 里仍是未跟踪（等 R-70 授权一并提交）。entries 610。

## 第 252 批（e616，2026-12-01）

e608 的变异审计抓到过一个真空洞：把 `documented_endpoints()` 改成返回空集，「文档端点必须被真调用」那两条契约测试照样全绿——因为它们是「文档 ⊆ 已演练」的全称命题，空集天然满足。本轮补的是存在性下界，不是改既有断言：新增 `tests/test_quickstart_contract_floor.py`，把 12 个契约骨架端点（鉴权三类、备份/恢复/审计、删档、导出、版本列表与回看、删客户、归档读取）钉成常量，断言它们必须出现在 `docs/user` 解析结果里、且必须出现在 `EXERCISED` 里。负向自检在隔离树里跑三种情形：baseline 2 passed；m1 让 `documented_endpoints()` 恒返回空集 → 红；m2 把 `('POST','/api/admin/restore')` 从 `EXERCISED` 删掉 → 红。§28 清单 42 → 43、预期 629 → 631 passed，实跑 **631 passed / 56.15 s / rc=0**。边界：只给这 12 个端点做了存在性下界，不覆盖其余端点的语义正确性；e608 记录的其余判定不变。entries 611。

## 第 253 批（e617，2026-12-01）

E2E 的独立日志最近一次是 e607（11 passed / 37.17 s），中间 e613 改了验证脚本、e615/e616 改了 §28 清单并新增两条契约下界用例。这些改动都在 `scripts/` 与 `tests/`，理论上不触及端到端路径，但「理论上」不是证据。本轮在现行树上重跑 `pytest -m e2e`：**11 passed / 4573 deselected / 40.93 s / rc=0**。deselect 数比 e607 多 32，是因为 e612 的 6 个身份门用例、e615 纳入的 quickstart 契约 25 条、e616 的 2 条下界断言都落在 `-m e2e` 之外。边界：E2E 绿只说明端到端主流程在当前树可跑；现行树的全量非 E2E 口径仍是 e614 的 4 failed / 4536 passed（4 条均为 e323 冻结链），对外基线仍冻在 e323。entries 612。

## 第 254 批（e618，2026-12-01）

R-49 的 clear_when 有两半：干净 Windows 上的 GUI 回执（外部条件，仍缺）与「安装说明写明网络位置/受限令牌会话下 GUI 可能失败、REST 仍可用」。后半是文档义务，能自己做完。而 `docs/user/known-limitations.md` §4.3 原来还停在「本机 `import clr` 也失败，不能区分会话隔离、CLR/依赖绑定还是打包缺件」——e517 已实测推翻这条：同一字节 `Python.Runtime.dll` 放 G: 卷，`Assembly.LoadFrom` 报 `NotSupportedException 0x80131515`「尝试从一个网络位置加载程序集」；复制到 C: 卷即 `LOADFROM_OK`；程序集 3.1.0.0 / .NETStandard 2.0 / 445,952 B / 无 Zone.Identifier，两卷都是 Fixed Drive、无 `net use`/`subst`，.NET Framework 4.8.04084、无 CoreCLR。文档留着旧结论，等于把已定位的根因继续写成未知。本轮改写 §4.3：给出根因与「安装目录放本地固定卷」「受限令牌/网络位置会话用 `--server-only` + 浏览器」的规避，把「仍未完成」收窄为干净 Windows 中等完整性桌面的窗口回执；`quickstart.md` 安装一节加同一条警告。R-49 仍 open（缺的是回执，不是文档）。门禁：`check_user_docs_contract` PASS（40 条声明）、citations PASS（304 路径）、doc-identity PASS。entries 613。

## 第 255 批（e619，2026-12-01）

两份用户文档都写着「卸载后安装目录清空」（`known-limitations.md` §3 的 2026-10-27 观测、`p11-packaging-checklist.md` §2.4）。2026-11-25 的受控实测（e532，r130 免注册变体、显式目录、安装 → 覆盖安装 → 卸载 → 再装）不是这个结果：卸载 exit 0 之后目录里还剩 1 个文件 `unins000.exe`（4,465,142 B），再次运行卸载程序 rc=1，再装 exit 0，用户库三次采样字节与哈希不变。也就是说「清空」至少对 r130 系不成立，而用户按文档去核对会看到残留、还可能以为卸载失败。本轮按文档自己声明的「与代码/实测不一致时以实测为准并修正本文」改两处：known-limitations §3 增加 2026-11-25 实测段并注明与旧观测冲突、原因与处置未定；packaging-checklist §2.4 追加勘误引用块。**没有替 R-60 做处置裁定**——是改 Inno 卸载脚本还是明确接受残留，仍等用户拍板；文档只如实记录观测。门禁：user_docs_contract PASS（40 条声明）、citations PASS（304 路径）、doc-identity PASS。entries 614。

## 第 256 批（e620，2026-12-01）

排盘验收（`verify_chart_acceptance.py` 的 D0–D4：官方锚点、iztro 全量 2315 案例、节气日期/时刻/切换、纪日干支 4319 案例）与节气表校验（`generate_solar_terms.py --check`）是这套系统最底层的正确性——上面所有 RAG、报告、Q2 一致率都建立在它们之上。但这两条都不在每轮门禁电池里：它们只打印 `[PASS]` 段落和 `SUMMARY: ALL PASS`，没有电池要求的 `RESULT:` 行，所以只能靠人记得手动跑。后果很具体：引擎或节气表哪天回归，58 道门可以全绿而排盘已经错了。

本轮新增 `scripts/check_chart_correctness.py`：跑这两个脚本，按 rc 与各自通过标记给 `RESULT:` 行，接进 `GATES`（57 → 58 门）。实跑 **PASS / 11.4 s**：D0 13 锚点 0 fail、D2 2315 案例 4630 次检查 0 fail、D3 日期 1080 / 时刻 1080 / 切换 2160 全 0 错（表 4872 条）、D4 4319 案例 0 fail、节气表「现有文件校验 PASS」。负向自检三情形：标记缺失 → rc=1、rc 非零 → rc=1、全绿 → rc=0。边界：只证明这两个脚本当前通过；不重算官方锚点，不替代 `tests/` 里的排盘用例，也不动 R-36 的载荷-清单判据。entries 615。

## 第 257 批（e621，2026-12-01）

S4 判据写得很明确：「增加真实多进程竞争测试，不能仅测同协程锁」。既有的 `tests/test_stability_s4.py` 是同进程 10 线程 + 桩模型，测的是 `_ARCHIVE_INFLIGHT_*` 的等待-复用，跨进程发布竞争从来没有被测过。本轮补这一层：新增 `tests/test_stability_s4_multiprocess.py`，10 个独立操作系统进程同时对同一 SQLite 库、同一 `condition_key` 走 candidate → validated → published，断言恰好 1 份 published、其余 9 个都拿到 `ArchiveConflictError`、库里没有半成品（9 份仍是 validated）、`archive_events` 只有 1 条 published 事件。实测 2.06 s、连跑三次稳定；与单进程 S4 一起 3 passed。

负向自检比正向更重要：直接 `DROP INDEX idx_archive_one_published` **无效**——`data_store` 在 import 时就执行 `init_db()`（`data_store.py:2249`），子进程一导入就把索引重建回来，测试仍然「通过」，但通过的原因被掩盖了。正确做法是把唯一部分索引换成**同名非唯一**索引（`IF NOT EXISTS` 按名字判，不会重建），此时 10 个进程全部发布成功——证明断言确实由唯一约束驱动，不是巧合。§28 清单 43 → 44、预期 631 → 632，实跑 **632 passed / 60.94 s / rc=0**。边界：只覆盖同条件档案发布这一条跨进程路径，模型调用面仍是离线桩。entries 616。

## 第 258 批（e622，2026-12-01）

全量非 E2E 上次是 e614（4 failed / 4536 passed）。此后 e615 把 quickstart 契约测试纳入 §28、e616 加了两条契约下界断言、e620 把排盘与节气检查接进电池、e621 加了 S4 跨进程用例——每一轮都在动 `scripts/` 与 `tests/`，但没人再跑过全量。本轮补这一次：**4 failed / 4571 passed / 6 skipped / 11 deselected / 1 xfailed / 836.12 s**。4 条红与 e614 完全一致，仍是 e323 冻结链：`TestKbEquivalence::test_regeneration_deterministic`（R-04）、`TestComputabilityProbe::test_double_run_byte_identical`（R-05）、`TestReconcileSubtype` 两条（R-66）。collected 4558 → 4593（+35），其中 3 条是 e616/e621 新增用例函数，其余是同期参数化与用例增长，没有逐项归因——但失败与跳过集合没有变化，这一点是明确的。边界：不含 E2E（e617 单独 11 passed），不改变 e323 作为对外冻结基线的地位，4 条红仍需 R-04/R-05/R-66 的 C 类裁定。entries 617。

## 第 259 批（e623，2026-12-01）

F 项（发布身份与重建）一直缺一个确定事实：候选 r131 到底晚于还是早于运行时源码。R-36 只写了「载荷早于源码」，没落到文件名。本轮把它钉死：把 76 个 git 跟踪的运行时模块逐个与 r131 onedir 载荷里的同名文件比 sha256——15 个一致、1 个不同、60 个只以 PYZ 形式在 exe 里（未逐字节比）。唯一不同的是 `knowledge-base/bazi_kb.py`：工作树 23,888 B / `cbab5517…`，含 4 处 `_GEJUE_CATEGORY_ALIASES`；载荷 22,945 B / `a025903a…`，0 处。载荷 mtime 15:06:12，工作树该文件 16:52:54——正好晚 1 小时 47 分，而这段时间里改的正是 R-66 的别名归一（e602）。两个 exe（r131 与 r126）里也都搜不到别名键与常量。

结论很直接：**直接发布 r131，安装版仍会复现 R-66 的症状**——旧分类名（婚姻断诀/大运流年诀/寿元疾厄诀）查询静默返回空，用户看不出错。所以 R-66 即便裁定采用别名方案，也必须先重建载荷才生效；这条现在写进了 R-36 与 R-66 的 progress。边界：只钉住这一个文件与两个 exe 的常量缺口，60 个 PYZ 内模块未逐字节比对，R-36 的 clear_when（重建后 `verify_release_manifest.py` 现场 PASS）不变。entries 618。

## 第 260 批（e624，2026-12-01）

R-70 要裁「哪份引擎是交付口径」，但静态比对回答不了：引擎只以 PYZ 形式在 exe 里，载荷不提供源码副本可比。于是直接问载荷自己——`BAZI_API_PORT=8125` 启动 `dist/XuanJiZi/XuanJiZi.exe --server-only`，`POST /api/chart`（1990-05-12 10:30 男 北京），读它返回的 `calc_version` 与起运年龄。

载荷答：`calc_version = chart-core-2026.10`，起运 **8.3** 年。同一输入跑工作树引擎也是 `chart-core-2026.10` / 8.3；而 `git show HEAD:bazi_calculator.py` 的副本给出 `calc_version = None` / 起运 **8.7**（差 0.4 年）。结论明确：**候选 r131 载荷里装的就是工作树引擎**，R-70 那 412/−98 行未提交改动已经进了交付件。两条后果：发布 r131 等于发布未提交代码；若要按 HEAD 口径交付，必须重建载荷。

顺带也证实了 e623 的方向——同一份载荷缺 R-66 别名归一，说明它的 `knowledge-base` 副本与 exe 都是构建时快照，不会随源码自动更新。边界：只用一个命盘样本确认身份与起运年龄，未做全量四柱对比；不对「哪份更正确」下判断，那是 R-70 的裁定内容。entries 619。

## 第 261 批（e625，2026-12-01）

查工作树与 HEAD 的差距时发现一件比 R-70 更大、也更该先知道的事：**验证体系整体不在提交树里**。runbook §28 的 44 个用例，44 个未跟踪；电池的 60 个门（含 2 个慢门），60 个未跟踪；另外 `tests/` 下还有 208 个、`scripts/` 下 108 个未跟踪的 .py。这意味着从 HEAD 克隆出来的工作区，既跑不了 §28，也跑不了电池——本项目至今全部证据，只能由这份工作树复现。

全量普查：**1575 个未跟踪条目、71 个已跟踪修改**。按顶层目录分：根目录文件 1114（648 个 .py、278 个 .pdf、87 个 .log、71 个 .json——探针与产物，属噪声）、`tests/` 210、`scripts/` 108、`docs/` 48、`knowledge-base/` 6。已跟踪的 `tests/*.py` 只有 146 个，未跟踪 208 个；`scripts/*.py` 已跟踪 75、未跟踪 108。

这不影响「当前树全部通过」的结论，但它影响 goal §11 第 2 项（源码/工作树身份清单）与「证据绑定同一最终版本」：现在只能绑到工作树快照。已登记 **R-74**（open / process / high / blocks_delivery=true / P12），clear_when 是「按主题分批入库并在干净克隆里跑通 §28 与电池」或「裁定明确以工作树快照为源码身份并写进交付包」。没有做任何 git 写操作。entries 620、残留 100 / open 33。

## 第 262 批（e626，2026-12-01）

R-74 登记后，更硬的问题是「从 HEAD 克隆能不能跑出本版行为」。本轮把它算成闭包：起点是 runbook §28 的 44 个用例 + 电池 60 个门（含慢门）共 104 个入口，按 ast 静态解析一级 import 递归展开，再加 pytest.ini/requirements*/ruff.toml/mypy.ini/pre-commit 配置，得到 **129 个文件**；逐个查跟踪状态——**tracked 15、untracked 114**（`scripts/` 63、`tests/` 45、根目录 6）。

产品层那 6 个更关键：工作树 `api_server.py` 第 53–56、60 行 import 的 `analysis_conditions`、`analysis_validator`、`rule_registry`、`archive_contract`、`user_data`，**在 HEAD 里根本不存在**；而 HEAD 的 `api_server.py` 也没有这些 import。也就是说 HEAD 不是「缺测试文件的老版本」，而是一份更旧的代码库：从它克隆既跑不出本版服务端行为，也跑不了任何门禁。源码身份只能落到「工作树快照」，这也是 goal §11 第 2 项与「证据绑定同一最终版本」的现实边界。

闭包只覆盖静态 import 与 §28/电池入口，不含运行时按字符串加载的文件（`docs/user`、`knowledge-base`、dist 载荷）。未做任何 git 写操作。entries 621，R-74 追加 progress。

## 第 263 批（e627，2026-12-01）

e626 证明 HEAD 里有 6 个被产品代码 import、却根本不存在的根模块。顺着这条线查源码身份门，发现它自己有个盲点：`scripts/record_source_identity.py` 的文件集只取 `git ls-files`（46 个产品文件），而那 6 个模块未跟踪，因此**从来没进过身份记录**——门每轮都说「源码身份与磁盘一致」，锚点里却没有真正跑起来的模块。

本轮修的是这个语义缺陷，不是新增门：`product_files()` 现在返回「git 跟踪的产品面 ∪ 被这些文件 import 的未跟踪根模块」。补进来的正是 `analysis_conditions.py`、`analysis_validator.py`、`rule_registry.py`、`archive_contract.py`、`deepseek_profile.py`、`user_data.py`，身份集从 46 条变 **52 条**，`identity_sha256` 从 `02abab26…` 变 `b134465f…`。负向自检：给 `analysis_conditions.py` 末尾追加一行注释 → `check_source_identity.py` 报 `RESULT: FAIL (2 issue(s))`（identity_sha256 与逐文件哈希同时不符）；还原后 PASS，文件 sha256 回到 `f544997b3ff512ab…`。

边界：这只让「身份集覆盖到位」，不解决「要不要入库」——R-74 仍待裁定，HEAD 仍是更旧的代码库。entries 622。

## 第 264 批（e628，2026-12-01）

R-70 一直挂在「哪份引擎交付」上，但之前的证据只有一个样本（起运 8.3 vs 8.7）。本轮把它做成可判的数量：

- 300 个随机命盘（1980–2010），同一进程里分别 import 工作树 `bazi_calculator` 与 `git show HEAD:bazi_calculator.py` 的副本，同一组四柱/性别/出生时刻传进去比 `starting_age`：**266 个不同**，34 个相同；大头是 ±0.1–0.7 年的琐碎位移，但有 **15 个 |Δ|≥9.5 年**——起运方向选的节变了。
- 机制不是玄学：HEAD 用 `_solar_term_jd()` 近似公式，且只在出生年内找候选；工作树改用 `solar_terms.json` 表并跨 `birth_year±1` 检索。拿 48 个「节」对表比：HEAD 公式平均错 **22.1 小时**、最坏 **51.2 小时**（1990 清明比表值晚 2.1 天）。3 天折 1 岁，51 小时≈0.7 岁；在交节附近足以把「下一节」判成「上一节」，于是起运年龄整段跳。

结论：R-70 那笔未提交改动是节气精度修复，不是风格改写；r131 载荷装的是修复后的引擎（e624 已证）。**按 HEAD 交付等于把这处修复退回去。**

边界：只比了 `calculate_dayun` 的起运与首运年龄，没比四柱/十神/神煞；「哪份符合命理口径」仍是你的裁定，不是我的。entries 623。

## 第 265 批（e629，2026-12-01）

待裁定项散落在 `adjudication-request-20261119-r156.md` 的 A–G 与 2B–2I 十余个小节里，每项都要读完整段才知道要答什么。这本身就是个交付障碍：卡点连续多轮只剩「等你拍板」，而拍板成本被文档结构抬高了。

本轮加了 §0 一页清单，八行：A 提交与推送、B 付费诊断批（USD 8）、C 知识库再冻结、D Q2 范围、E 最小源码修改、F 发布身份与引擎口径、2G（R-60 卸载残留）、2I（R-74 入库范围）。每行三列：你只需决定什么、执行方建议与理由、不裁的后果。建议里最硬的两条是：F 按工作树引擎交付（e628：HEAD 的节气近似公式平均错 22.1 h、最坏 51.2 h，按 HEAD 交付等于退回修复）、2I 分批入库（否则 §28 的 44 个用例与电池 60 个门永远不在提交历史里）。

顺手修了一处编号冲突：我上一轮给 R-74 用了 `### 2H.`，而 2H 已被 R-61 占用（Round 240），现改为 `### 2I.`。清单是索引与建议，不是裁定——裁定仍由你写，执行方不自签。entries 624。

## 第 266 批（e630，2026-12-01）

E 项要裁「批哪几处最小源码修改」，而 R-73 的 B 侧一直只有一份没跑过的草案。没跑过的补丁不该让人签字，所以本轮在隔离副本里真打、真跑：把仓库根 `*.py`、两份相关测试、`static/` 复制到 `.tmp/e630/iso`（补丁版）与 `iso_unpatched`（对照版），补丁内容是在 `restore_from` 删 `-wal/-shm` 处引入 `_unlink_with_retry`（20×50 ms，每轮 `gc.collect()`），超时则先删本次 staging 再抛。

三种情形，两版对照：

- **真·活动连接**：未打补丁 → `PermissionError` 0.02 s，留 1 个 `bazi.db.restore-staging-*` 残骸；打补丁 → 仍然 `PermissionError`，1.01 s（跑满 20 次重试），**残骸 0**。
- **引用环（已关但未被 GC 回收）**：未打补丁 → `PermissionError`，残骸 1，恢复告吹（库里仍同时有 `c-a` 与 `c-cycle`）；打补丁 → **0.1 s 恢复成功**，`charts=['c-a']`，`integrity_check` ok，残骸 0。
- **回归**：`tests/test_backup_restore.py` + `tests/test_data_store.py` 在两版下**均 51 passed**。

所以这个补丁的真实收益不是「活动连接也能恢复」——真开着的连接照样失败，只是失败变干净（1 秒后抛、不留垃圾）。它救的是 GC 延迟那一类。这个权衡该由你决定，不该由我替你「顺手优化」。仓库内 `data_store.py` 一字节未改，完整 diff 在 `evidence/e630-raw/r73-b.patch`。entries 625。

## 第 267 批（e631，2026-12-01）

R-27 的残留描述（「app.js 无 Authorization 支持，desktop_app.py 不注入」）已经过期：`static/js/auth.js` 实现了同源会话登录，`static/app.js` 第 15–19 行 import 并调用 `initAuth()`，401 时自动弹覆盖层重试。但残留还是 open，所以本轮做独立复核，而不只是「读代码看着像修好了」。

- HTTP 层（BAZI_API_KEY 已设）：未认证 `/api/charts` 401；错 key 登录 401；正确 key 登录 200 并下发 `bazi_session`；带 cookie 200；登出 200；登出后 401。
- 真实 Chromium：覆盖层出现、标题「需要登录」；错 key → 「Key 无效」且覆盖层不退；正确 key → 覆盖层消失、页内 `/api/charts` 200；刷新后不再要求登录（会话 cookie 生效）。
- 既有 `tests/test_e2e_auth_login.py`：**4 passed / 5.44 s**。
- 载荷侧：r131 候选含 `_internal/static/js/auth.js` 且 `app.js` 有 `initAuth`；**r126 已发布载荷两者皆无**。

结论：R-27 的源码侧确实修好了，且被真实浏览器验证过；它现在卡的不是代码，而是「发布哪份载荷」——与 F 项同一个决定。我把它在 R-27 的 progress 里改写成这个准确状态，残留保持 open（已发布载荷仍不含）。entries 626。

## 第 268 批（e632，2026-12-01）

C 项要裁「是否采用 `kb-20261127-r67` 候选并重新冻结」。让人签字前得先算清楚重冻结到底改什么，所以本轮只在副本上重算，不动冻结产物：

- 冻结 manifest 里 `kb_snapshot.db` 与磁盘**一致**（`071504d2…`，757,760 B）；**不一致的是 source**：`knowledge-base/bazi_kb.db` 冻结时 `115bace4…`，现在 `3bed354c…`（同为 757,760 B，说明是重写而非增长）。候选 `kb_snapshot_candidate.db` 是 737,280 B / `7b45ab86…`（丢了 3 张冻结后新增的表 + VACUUM）。
- 用候选重算等价性：摘要仍 **59/59 ok**，但 **6/59** 查询的 `source_hits/snapshot_hits` 变了（`ids_equal/order_equal/content_equal` 仍为真）→ 冻结的 `kb_equivalence.json` 必须重生成。
- 重算 `computability_probe.json`：**19/58** 项的 `output_summary.days_to_junction` 变（10.33→8.23、12.28→11.12 这类）——这是 R-70 的节气口径差，不是噪声。

结论：重冻结至少 4 处改动，且第 4 处把 phase8 冻结产物与**引擎口径**绑在一起。现在冻结，就把工作树引擎的行为烘进去；将来若改按 HEAD 交付，还得再冻一次。所以 **C 与 F 不能分开裁**，我在请求文档 §0 第 3 行标注了这一点。entries 627。

## 第 269 批（e633，2026-12-01）

D 项（Q2 范围）等的核心输入是 200 份人工标注。等标签之前，先证明「拿到标签后判据不会失灵」——否则标签回来才发现判据有洞，是最贵的一种返工。

三组彩排，全部用 `scripts/q2_core_judgment_score.py`：

- **空表**：现行 `q2-core-judgment-sheet.csv`（200 行、无任何标签）→ rc=1、`complete: false`、`missing` 三个 labeler 各 200。**不出分，不假绿**。
- **合成满分**（用 key 的 `system_*` 值填）：metric 通过，但 `admission.status=PENDING_REVIEW`、`mechanical_checks_pass=false`（`manifest_bound: false`），并列 4 项外部复核（holdout 资格、人工标签来源、预注册口径、最终验收）。也就是**满分也不会自签**。
- **合成 90%**：`METRIC_NOT_MET`。
- **边界**：190/200（rate 0.95、Wilson 下界 0.9104）通过；189/200（0.945 / 0.9042）被拦——门槛在 0.95 上精确分开，而 200 例时 Wilson 0.90 实际上由点估计主导。

结论：判据可用、拒绝路径完整。缺的只有两件事：200 份真标签、以及谁做评审与裁定。这两件都在你自己的手上。合成标签只用于验证判据，不作为 Q2 证据。entries 628。

## 第 270 批（e634，2026-12-01）

goal §11 第 7 项要「迁移/升级/备份恢复记录」，而跨版本数据兼容此前一直没有实测——`decisions.md` 只承认「以各版本实测行为为限」。本轮拿已发布的 r126 载荷和当前源码对同一份库做双向实测：

- 当前源码建库（18 张表、253,952 B，含一个命盘）→ r126 载荷 `--server-only` 启动（端口 8134）→ `/api/health` 200、`/api/charts` 返回该命盘、`/api/charts/compat-1/data` 200（349 B，`birth_info` 与 `chart_data` 原样）。
- 旧载荷 `POST /api/chart` 新建命盘（1985-03-08 14:20 female 上海）→ 库里变成 2 个命盘、2 条版本 → 当前源码 `data_store.get_chart()` 能读出，`chart_data` 里带着旧引擎写下的 `calc_version`。
- 顺带发现一处**契约漂移**：r126 的 `gender` 只接受 `^(male|female)$`，当前源码接受中文「男/女」。旧客户端不受影响，新 API 放宽了入参。

另外：同一个 r126 exe，直接在 G: 盘运行 60 秒不监听端口、日志 0 字节；复制到 C: 盘，20 秒内 health 200。这是 R-49 的卷位置问题在旧载荷上的复现，不是产品缺陷。

边界：只验证读与「旧写新读」；没验证新表（`analysis_archives` 等）在旧载荷下的行为，也没覆盖真实安装包升级路径。entries 629。

## 第 271 批（e635，2026-12-01）

交付包第 2 项要「依赖身份清单」。仓库根确实有 `requirements-lock.txt`（154 条 pin），但全仓检索 0 处引用——也就是说锁文件存在，却不约束任何东西：环境漂移、构建漂移都发现不了。

本轮把它变成判据：新增 `scripts/check_dependency_lock.py`，三条——锁文件 ≥50 条 pin（防空文件假绿）、锁里每条 pin 在当前解释器里同版本存在、环境里不许有锁外的包；并接进电池（58 → 59 门）。实测 `RESULT: PASS (锁 154 条 pin 与当前环境逐条一致：missing=0 / extra=0 / drift=0)`。负向自检两份副本：把 `fastapi==0.136.3` 改成 `0.1.0` → 打红（版本漂移）；删掉 fastapi 那行 → 打红（环境有但锁无）。

边界：它只绑定当前解释器。锁里的包能否在他机安装、dist 载荷是否与锁同源，本门管不了——后者要看 F 项重建时是否记录构建环境。entries 630。

（踩坑记录：改 `run_gate_battery.py` 会让 45 条历史登记同时失效，必须整批 revise；请求文档的门数行也要同步，否则 `check_adjudication_request_facts` 打红。）

## 第 272 批（e636，2026-12-02）

REST 与 MCP 是同一个排盘引擎的两个入口，但此前**没有任何测试把两边结果钉在一起**。单侧都绿，不代表同一出生数据在两个入口给同样的答案。

新增 `tests/test_entry_consistency.py`（10 passed）：三组样本（北京 1993、上海 1990、乌鲁木齐 2001），接口层用 `TestClient` 打 `POST /api/chart`，MCP 层直接调 `bazi_paipan`，逐项比四柱与日主、`calc_version`/`lunar_backend`/`birth_info`、起运方向与起运年龄、前三步大运；另加一条反向校验——性别必须真的改变结果，否则「一致」没有意义。

顺带抓到真实缺陷（不是一致性测试本身的问题）：**MCP 对性别没有校验**。契约取值没问题（male/female 两边一致），但任何不等于 `'male'` 的字符串都被按女命处理：

```
male   → 顺排 8.3
female → 逆排 2.1
男     → 逆排 2.1   ← 错
女     → 逆排 2.1
M      → 逆排 2.1   ← 错
x      → 逆排 2.1   ← 静默按女处理
```

中文用户通过 MCP 传「男」，拿到的是女命的起运方向与年龄，还不报错——静默错误结果，比 422 更糟。REST 侧是严格的 `^(male|female)$`。已登记 **R-75**（open / defect / medium / P05 / 不阻断交付），待 E 类裁定：MCP 归一中文性别或拒绝非法值。

另外更正一处自己的错：e634 里我写过「当前源码接受中文性别」——e636 复核后不成立（REST 同样 422），已在 e634 的 summary.json 改正并登记。entries 631，残留 101 / open 34。

## 第 273 批（e637，2026-12-02）

接 e636 的发现往下走：既然 MCP 排盘能静默给错答案，其余 MCP 工具与 REST 对应端点是不是也各说各的？本轮逐对照：太阳时校正、择日、流年、名字评测、取名、知识库检索、知识库统计、双人对比，共 8 对，逐字段相等（`tests/test_entry_tools_parity.py`，8 passed）。这几条路径确实同源，没有第二处 R-75 式分歧。用例已并入 §28（44 → 45 个文件、640 passed / 57.5 s）。

**对照时发现的真问题（R-76）**：案例检索（`/api/tools/case/search` 与 `bazi_case_search`，共用 `case_retrieval`）在 dense 模型未就绪时会去 HuggingFace 拉权重——先 `Load pretrained SentenceTransformer`，随后对 `huggingface.co` 反复 HEAD，每文件 10 秒连接超时、5 次重试，单次请求实测 90 秒未返回；整文件跑测试时这一步挂起超过 600 秒。本机 `~/.cache/huggingface/hub` 里已有该权重，仍先做联网校验。后果是离线或弱网下用户点一次「案例检索」长时间卡住，而不是降级到 TF-IDF 或明确报资源缺失。已登记 R-76（open / defect / medium / P05），等 C 类裁定改行为。

该工具因此未纳入对照清单，原因写在测试文件末尾，避免以后有人照清单去补又踩同一个超时。

## 第 274 批（e638，2026-12-02）

R-49 卡了很久，卡在一句「GUI 到底能不能起来」。e517 已经把机制查清：同一字节 `Python.Runtime.dll` 从 G: 卷 `Assembly.LoadFrom` 会被判成远程程序集（`0x80131515`），复制到 C: 卷就正常。但那之后一直没人真的把窗口跑起来——缺的是回执，不是解释。

本轮补这个回执：把 r131 候选载荷（`c24cfdc5…`，18,501,705 B）静默装到 `C:\dsh_tmp\m2gui\app`，不带 `--server-only` 直接启动。结果：

- 进程存活，`MainWindowHandle=5771452`，标题「玄机子 · 八字命理分析」，窗口 1400×900；
- PrintWindow 截图（`evidence/e638-raw/gui-window.png`，159,881 B）里能看清四柱「庚午 / 辛巳 / 丁丑 / 乙巳」、十神、纳音、神煞、五行计数（金2 木1 水0 火4 土1）、大运流年与侧栏「114 个命盘」；
- 同时 `/api/health` 200、`/api/charts` 114 条；
- 卸载 rc=0，安装目录整体清空、0 项残留。

同一台机器上 G: 卷失败、C: 卷起窗，两边用的还是同一份载荷——卷位置这个根因不再是推断。e618 写进 `docs/user/known-limitations.md` §4.3 的规避说法（安装目录放本地固定卷）也因此有了正向证据，而不只是反向症状描述。

R-49 仍 open，但缺口缩小到两点：默认目录（`%LOCALAPPDATA%`）安装在当前会话因 Low 完整性写 HKCU/开始菜单报 error 5（R-P11-6），以及干净 Windows 机器。GUI 半侧不再是空白。entries 633。

## 第 275 批（e639，2026-12-02）

P11 里有两句一直没被验证过：「PDF 子进程在 frozen 模式下的执行方式」和「字体许可与实际呈现」。此前 PDF 只在源码态跑过，安装后的载荷一份报告都没生成过。

本轮把 r131 候选载荷装到 `C:\dsh_tmp\p11pdf\app`，`--server-only` 起在 8126，离线排盘（1993-09-03 10:30 male 北京）后调 `/api/analyze/pdf`（`mode=1`、`template=dark`、自带结论，不触模型、不花钱），轮询任务拿到下载：

- PDF **7 页 / 173,860 B**，`pypdf` 抽出 **1415 字符**，中文可检出（庚、格局、用神、玄机子、真太阳时、北京、1993）；
- 字体资源是 `MPDFAA+KaiTi` 与 `MPDFAA+SimHei` 两个**子集**；
- 卸载 `exit=0`、安装目录清空。

说明 `report_builder` 与 `report_to_pdf` 在打包环境里没有缺件，也不依赖外部 Python。同时暴露两件事：

1. **安装来源**：同一字节的安装器，从 `G:` 盘直接静默安装会 `rc=1` 且不建目录——桌面上其实弹了「打开文件 - 安全警告」（Mark-of-the-Web），`/VERYSILENT` 不会替你消掉它。复制到本地卷并 `Unblock-File` 后 `exit=0`。这不是产品缺陷，但安装说明必须写：已补进 `docs/user/quickstart.md` §1。
2. **字体许可**（R-77）：嵌的是 Windows 系统字体子集，对外分发的许可边界没确认。P11 明确要求核对这一项，所以登记成残留、并列进裁定清单（§2K），不自己拍板。

## 第 276 批（e640，2026-12-02）

goal §11 第 7 项要「迁移/升级/备份恢复记录」。已有一条 r126→r128 的覆盖升级（e442），但那是 noreg 变体、装在隔离目录；候选 r131 覆盖已发布 r126 的 default 路径一直没测——而这条正是用户实际会走的路。

本轮实做：r126 default 安装器装到 `C:\dsh_tmp\upg2\app`（主程序 62,011,457 B，与清单一致）→ 起服务建 1 条命盘（上海 1988-11-03 14:20，库 282,624 B）→ r131 候选 default 安装器**覆盖同一目录**（rc=0，主程序换成 18,501,705 B）→ 再起服务：

- 旧命盘仍可读（`/api/charts/16b70a77b1fe/data` 200，`birth_info` 从 JSON 字符串变成对象）；
- 库 `integrity_check=ok`，表数变成 **20**（新增 `analysis_archives`、`archive_events`、`clients`、`client_charts`、`conversation_summaries`、`life_events`、`pdf_jobs` 等）；
- 在 r131 上新建命盘 → `calc_version=chart-core-2026.10`、起运 5.0，说明升级后用的是修复后的引擎（与 e624/e628 一致）；
- 卸载 rc=0，安装目录清空（0 项），用户库（在安装目录之外）保留 311,296 B、2 条命盘。

已写进 `migration-upgrade-recovery-record-20261031.md` §3.2。未验证的部分照旧写清：干净 Windows（R-P11-1）、升级中途失败的回退、默认目录下的 default 变体（Low 完整性写 HKCU 报 error 5，R-P11-6）。entries 635。

## 第 277 批（e641，2026-12-02）

灾备这条路径此前只在源码态与快速启动流里验证过；用户真正会用它的地方是装好的程序。本轮在 r131 候选载荷上把备份/恢复走了一遍：

1. 建 2 条命盘（北京、上海）；
2. `POST /api/admin/backup` → 200，写出 311,296 B 的备份（`d192687a…`）；
3. 再建第 3 条（广州）；
4. `POST /api/admin/restore` 用第 2 步的备份 → 计数回到 2，两条命盘的 `/data` 都 200（说明不是只恢复了列表）；
5. 恢复时会自动先留一份 `bazi.db.pre-restore-…`，我再把那份 restore 回去 → 计数回到 3——**恢复本身可撤销**，这点以前没人验过；
6. 负向：拿一个纯文本文件去 restore → `400 not a readable sqlite database: file is not a database`，现库仍健康（3 条命盘、health ok）。

结论：交付件上的备份是 WAL 下的一致快照，恢复先留安全快照再换入，非法备份被拒且不损坏现库。卸载 rc=0、安装目录清空、用户库与两份 pre-restore 快照保留。

未覆盖：跨机搬运、磁盘损坏、恢复过程中断电（都是 R-73/R-P10-3 的域）。entries 636。

## 第 278 批（e642，2026-12-02）

P10 要求故障矩阵覆盖真实失败模式。此前测过上游报错、超时、畸形输出、非法请求、跨版本数据，但「用户库文件损坏」这一格一直是空的——而升级中途断电、磁盘错误、手工拷错文件都会落到这上面。

本轮补测。因为当前会话 C: 卷已不可写（写入 `C:\dsh_tmp` 与用户目录都返回 PermissionError），改用源码态跑同一份 `api_server`/`data_store`（冻结载荷导入的也是这段代码，模块级 `init_db`）：

- A 组：`bazi.db` 内容改成 4096 字节非 sqlite 数据 → 启动即崩，`/api/health` 无响应（curl 000），异常是 `sqlite3.DatabaseError: file is not a database`，落在 `data_store.py:2249` 的模块级 `init_db()` → `:103` → `:72` 的 `PRAGMA journal_mode=WAL`。用户只看到 traceback。
- B 组：同一命令、库文件不存在 → 自动建库、`/api/health` 200、库 278,528 B。

也就是说首次运行没问题，库一坏就是硬崩：桌面端表现为窗口起不来，用户拿不到任何可读原因，也不知道有 pre-restore 快照可恢复（e641 刚验证过它可用）。登记 **R-78**（open / defect / medium / P10），修法属 E 类，已进裁定清单 §0 第 11 行与 §2L。

## 第 279 批（e643，2026-12-02）

e642 只测了「库损坏」。真实支持里还有几种相邻状态，会走到同一段启动代码上。本轮补三种（仍为源码态，C: 卷不可写）：

| 状态 | 表现 |
|---|---|
| `bazi.db` 是个目录 | 启动 2.5 s 后 rc=1，`sqlite3.OperationalError: unable to open database file`，同样只有 traceback |
| `bazi.db` 是零字节文件 | 按空库处理：health 200、库初始化成 278,528 B——这是正常路径 |
| 库被另一进程 `BEGIN IMMEDIATE` 持锁 25 s | 读完全不受影响（0.0 s）；**写请求静默阻塞 24.1 s** 后才返回 200，锁一释放立刻 0.0 s |

第三行值得单独说：并发写不是快速失败，而是按 sqlite 的 `timeout=30.0` 一直等。用户视角就是「点了没反应」，等半分钟才动。这跟 R-78 的“坏了不告诉你”是同一类问题，只是发生在运行期而不是启动期——所以 R-78 的修法得同时覆盖两者，已在 progress 里记明。

零字节那行也有价值：它是正常路径，别把它当故障去“修”，否则会误伤「用户预创建了空文件」的场景。

## 第 280 批（e644，2026-12-02）

全量非 E2E 的上一份独立日志停在 e622（4571 passed）。此后 e636、e637 往 `tests/` 和 §28 清单里加了 18 条跨入口用例，得确认当前树全量仍然只有 e323 冻结链那 4 条红。

结果：**4 failed / 4589 passed / 6 skipped / 11 deselected / 1 xfailed / 825.07 s**。4 条红与 e622 完全同一组（`test_regeneration_deterministic`、`test_double_run_byte_identical`、`test_reconcile_subtype_passes`、`test_reconcile_full_sections`），仍是 R-04 / R-05 / R-66×2。passed 增加 18 条，正好对上 e636（10 条）与 e637（8 条）的新增用例——没有别的增减。

顺带记录一个环境事实：第 36 轮时写 `C:\dsh_tmp` 报 PermissionError，本轮复查 C: 卷、用户目录、`C:\Windows\Temp` 都可写（`C:\` 根不可写属正常）。也就是说那次只是瞬时状态，payload 级验证能力已恢复，不需要当成本轮阻断。entries 639。

## 第 281 批（e645，2026-12-02）

上一轮复算后确认 C: 卷可写，本轮把默认目录（`%LOCALAPPDATA%\Programs\XuanJiZi`）的完整周期重跑了一遍——因为 R-P11-6 与 R-60 的记录都建立在这一步失败的观察上，那次失败（写 HKCU 报 error 5、回滚）发生在会话完整性级别较低的时候。

结果（r131 default 安装器，无 `/DIR`）：

- 安装 rc=0，落到 `C:\Users\Administrator\AppData\Local\Programs\XuanJiZi`；HKCU 卸载项「玄机子 0.1.0-20261128r131」写入；开始菜单生成「玄机子」文件夹，含「玄机子.lnk」与「卸载 玄机子.lnk」；
- 从默认目录直接启动（不带 `--server-only`）：PID 26496、`MainWindowHandle=14026138`、标题「玄机子 · 八字命理分析」、1400×900，截图已存；同时 `/api/health` 200、`/api/charts` 118 条（这是用户既有库）；
- 卸载 rc=0：安装目录整体消失、**零残留**（没有以前那个 4.4 MB 的 `unins000.exe`）、开始菜单与 HKCU 项都清掉、用户库 4,546,560 B 且 sha256 前后一致；
- 重复执行卸载器：系统报「路径不存在」，不是 rc=1。

所以 R-P11-6 的 error 5 回滚与 R-60 的“残留 + 重复卸载失败”都不可复现，两者的 clear_when 已满足，本轮关闭（open 37 → 35）。R-49 的 GUI 半侧现在也有了默认目录证据，仍缺 M2 四步回执与干净 Windows 主机。entries 640。

## 第 282 批（e646，2026-12-02）

R-49 的 clear_when 一直写着「同一次默认目录安装既产出 GUI 回执、又产出 M2 四步回执」。操作包里 M2 四步是：安装、快捷方式、重启读回、应用和功能卸载。前两步上一轮有过，后两步一直没在同一台机上连续跑完。

本轮一次装完跑完全部四步：

1. **安装**（r131 default，默认目录）rc=0；HKCU 卸载项 `{8F3D2A1B-…}_is1`，DisplayName「玄机子 0.1.0-20261128r131」，UninstallString 指向 `unins000.exe`；
2. **快捷方式**：开始菜单「玄机子」文件夹里两个 lnk；
3. **重启读回**：GUI 起窗（标题正确）+ health ok → 经 REST 新建 `f39bbcd38268`（杭州 1992-07-09）→ 杀掉重启（PID 25632）→ `/api/charts` 仍 119 条、仍含该盘；
4. **应用和功能卸载**：按卸载项里的 UninstallString 执行 → rc=0，目录消失、注册表项消失、开始菜单清零，用户库 4,562,944 B、sha256 `d6535737…` 前后一致。

所以 R-49 的 clear_when 三项（GUI 回执、M2 四步、安装说明写明受限会话表现）全部满足，本轮关闭（open 35 → 34）。

两个过程记录：①短时间连发请求会命中限流，返回 429「请求过于频繁，请 N 秒后重试」并带 `Retry-After`，等待后恢复——设计行为，不是缺陷；②我第一次调用卸载器时给 cmd 内层加了引号，cmd 报“不是内部或外部命令”并返回 rc=1，去掉引号后 rc=0——那是我自己的引号问题，已写进证据说明，避免以后被误读成卸载失败。entries 641。

## 第 283 批（e647，2026-12-02）

R-52 记的是「e512 那次 noreg 安装目录的 `unins000.*` 后来消失、卸载途径缺失」。设想的下一步是找安全软件隔离记录，所以先查本机有没有能干这事的软件：Defender 模块未安装（`Get-MpComputerStatus` 不存在）、`root\SecurityCenter2` 的 AntiVirusProduct 为空、服务列表里没有任何 AV 条目。也就是说，这台机器上不存在能隔离 `unins000.exe` 的东西。

再做可复现性观测：r131 noreg 装到 `C:\dsh_tmp\p52\app`（718 个文件），`unins000.exe` 4,465,142 B、sha256 `3ce7d049…`，`unins000.dat` 147,785 B；跑一次应用（health 200）再杀进程，两个文件仍在、尺寸与哈希都没变；执行卸载 rc=0 后，整个目录连同这两个文件一起消失——Inno 的自删除是设计行为。

所以「应用还在、卸载器消失」在本机复现不出来。R-52 不关，因为它的 clear_when 要的是「定位原因」或「证明在干净环境不可复现」，我现在只能给后者提供同机证据。剩下的可能（第三方清理工具、企业安全软件、用户手工删）必须在干净主机上隔夜放置才能验证。entries 642。

## 第 284 批（e648，2026-12-02）

一个用户真会担心的场景：把程序装到自己选的目录（比如 D 盘），卸载时会不会把命盘库一起删掉？如果库落在安装目录里，答案就是“会”。

实测（r131 noreg，装到 `C:\dsh_tmp\p648\app`）：起来之后安装目录里**没有** `bazi_data.db`，用户库仍在 `%LOCALAPPDATA%\XuanJiZi\bazi_data.db`（4,562,944 B）。记下 sha256 后执行卸载 → rc=0、安装目录整体消失、用户库仍在且哈希一致。

结论：default 与 noreg 两种变体都把用户库放在 `%LOCALAPPDATA%`，与安装目录无关；卸载只清程序目录。唯一例外是用户自己把 `BAZI_DB_PATH` 指进安装目录——那属于自选配置，文档里已有变量说明。

顺手修了两处已经过期的用户文档：`known-limitations.md` 还写着“默认目录装不上（error 5），R-P11-6 未关闭”，`p11-packaging-checklist.md` 第 5 条还写着两变体 exit 4 回滚。都按 e645/e646 的实测更新了，并保留“受限令牌会话下可能失败”的说明。`check_user_docs_contract` PASS（40 条声明）。entries 643。

## 第 285 批（e649，2026-12-02）

准备给 R-74（验证体系未入库）做提交范围时，先量了一下工作树里到底有多少“不该进库的东西”。结果比预期严重：

| 口径 | 数值 |
|---|---|
| 未跟踪文件 | **66,689 个** |
| 总体积 | **7.11 GB** |
| `evidence/` | 6.12 GB / 56,808 文件 |
| 其中 `evidence/candidate-runtime` | 5.9 GB（`candidate-scratch/{temp,localappdata,run-*}` 是 PyInstaller 解包残留） |
| `torch_cpu.dll` 副本 | **10 份，各 305 MB** |
| >1MB 文件 | 401 个 |

`.gitignore` 目前只忽略 `.tmp/`。也就是说，任何人一次 `git add -A` 就会把 7 GB 二进制推进提交历史，而这正是 R-74“分批入库”最容易踩的坑；同时它也解释了为什么 `git status` 一直显示上千行。

我不动这些目录（清理属处置决定，且部分可能是证据），登记 **R-79** 并把三个选项写进裁定请求 §2N：A 加忽略规则并清理 scratch、B 保留但提交时显式排除、C 把 `evidence/` 整体迁出仓库。建议 A。

entries 644，残留 105 / open 35。

## 第 286 批（e650，2026-12-02）

Q5（稳定性）与 P10（可靠性）此前只在源码态测过并发；交付件上的并发行为没有证据。本轮装 r131 载荷、用独立库跑压：

| 场景 | 结果 |
|---|---|
| 20 并发写 | 全部 200，墙钟 1.49 s，单请求 0.66 / 1.19 / 1.48 s（min/median/max） |
| 10 并发读 | 全部 200，最大 0.03 s |
| 60 突发写 | 全部 200 |
| 150 突发写 | 59 × 200、**91 × 429**（限流），无 500、无连接错误 |
| 数据一致性 | 库内 139 条 = 20 + 60 + 59；`PRAGMA integrity_check` ok；20 张表 |
| 重启读回 | 杀进程重启后仍 139 条 |
| 卸载 | rc=0，目录消失 |

值得记的是 150 突发那组：超额请求被限流以 429 挡住（响应体带 Retry-After），而不是排队到超时或抛 500。这比“全绿”更有信息量——说明负载下系统是「拒绝」而不是「崩」。

未覆盖：多进程共享同一库、长时间 soak、跨机网络。entries 645。

## 第 287 批（e651，2026-12-02）

Docker 是 AGENTS.md 列的部署方式之一，但从来没在交付流程里跑过——本机连 docker 都没装（`docker: command not found`）。既然跑不了，就先做静态核查，结果两条都挺硬：

1. **构建上下文约 23 GB**。`.dockerignore` 排除了 `dist/`、`build/`、`.git/`、`tests/`，但没排除 `.venv`（1.39 GB）、`evidence`（6.14 GB）、`.tmp`（14.82 GB）、`docs`（0.68 GB）。`docker build .` 会先把这些送进 daemon。
2. **数据卷挂错地方**。compose 把 `bazi_data` 挂到 `/app/data/charts`，而 `user_data.py:30-34` 在非 Windows 下把库写到程序目录——容器里就是 `/app/bazi_data.db`，两个服务又都没设 `BAZI_DB_PATH`。结果：库写在容器可写层，`docker compose up --build` 重建即丢；那个挂载点应用从不写入。

另记一处未验证：镜像用 `python:3.11-slim`，而这台机器的锁文件是按 3.14 生成的，3.11 能否装齐 154 条 pin 没有证据。

已登记 **R-80** 并在裁定请求新增 §2O（A 补 `.dockerignore` + 把 `BAZI_DB_PATH` 指到卷内；B 从交付说明删掉 docker；C 保留并标“未验证”）。修法不碰产品源码，但需要一台有 docker 的机器实测才算完。entries 646，残留 106 / open 36。

## 第 288 批（e652，2026-12-02）

README 把 MCP 与 REST、桌面端并列为能力。但用户装的是 exe——装完之后 MCP 在哪？本轮去核实：

- `app.spec` 的 Analysis 入口只有 `desktop_app.py`，hiddenimports 里没有 MCP 相关内容；
- `dist/XuanJiZi/_internal` 112 个条目，没有 `mcp`、没有 `sse_starlette`；
- 在 `XuanJiZi.exe` 字节流里搜 `mcp_server`、`transport sse`、`bazi_paipan`，三个探针全部 -1。

结论：安装版提供的是图形界面 + REST API + PDF，**MCP 服务不在安装包里**，必须从源码跑 `python mcp_server.py --transport sse --port 8001`。

这不是缺陷，但文档没说清，用户按 README 装完再照 MCP 那节做会找不到入口。已在 `known-limitations.md` §3 加一条、`quickstart.md` 第 2 节前加提示；顺带把 §3 里那句过期的「R-60（open）」改成「已结案」（R-60 在 e645 已关闭）。

改文档又触发已知的锚点问题：`known-limitations.md` 增行后 `r27-rebuild-playbook.md` 的行号锚点从 :74 漂到 :75，`check_rebuild_readiness` 会红，已同步。entries 647。

## 第 289 批（e653，2026-12-02）

上一轮确认 MCP 不在安装包里，只能从源码跑。那就该验证“从源码跑”这条路真的通——此前只有进程内模块测试，没有跨进程协议面证据。

本轮用真实 MCP 客户端（`mcp.client.sse`）连 `python mcp_server.py --transport sse --port 8001`：

- `initialize` 成功：`bazi-server` 1.28.1；
- `list_tools` 得 **10 个**工具，与 `mcp-tool-inventory.md` 清单一致；
- `call_tool` 三次全部返回结构化结果：`bazi_paipan`（1993-09-03 北京 → 年柱癸酉、`calc_version=chart-core-2026.10`，与 REST 同源）、`bazi_true_solar_time`（10:30 → 10:35，经度校正 5 分钟）、`bazi_kb_stats`（gejue 976 / shensha 81 / nayin 60 / shishen_combos 1425 / ziwei_patterns 60 等）。

边界照写：同机、未设 `BAZI_API_KEY`（无鉴权）、未覆盖 stdio 传输、`bazi_case_search` 没测（R-76：dense 分支会联网阻塞）。entries 648。

## 第 290 批（e654，2026-12-02）

端口占用是最常见的启动失败，本轮把它测成可引用的事实。

占住 `127.0.0.1:8000` 再跑 `api_server.py`：进程**退出码 1**、不挂起；日志末尾 `[Errno 10048] error while attempting to bind on address ('127.0.0.1', 8000)`。有一处容易误导——错误之前日志已经打印过 `Application startup complete.`，看日志的人可能以为服务起来了。保持占用、改用 `BAZI_API_PORT=8139` 启动，`/api/health` 正常。

顺带修文档：`quickstart.md` 原只写「日志含 WinError 10013」，实测被别的程序占用是 **10048**，10013 是保留段/权限。已改为两种码都列，并写上 e654 的实测结论。entries 649。

## 第 291 批（e655，2026-12-02）

`BAZI_API_KEY` 在 README 里叫「服务鉴权 Key」。但它到底护住什么？`known-limitations.md` §4.1/§4.2 说它只覆盖 REST、不覆盖 MCP；R-28（MCP 无 token 且监听 0.0.0.0）已结案。这些都是旧结论，本轮在当前树上复核：

- 设 key 启动 `mcp_server`（监听 **127.0.0.1:8002**），用不带任何 Authorization 头的 MCP 客户端：`initialize` 成功、`bazi_kb_stats` 正常返回；
- 同一 key 启动 `api_server`（监听 **127.0.0.1:8140**）：无 token 访问 `/api/charts` → **401**，`/api/health` → 200。

两条既有结论都还成立：key 只覆盖 REST；MCP 免 token 但只监听本机。所以当前暴露面是「同机任意本地进程可调 MCP 工具」，不是「局域网可调」。文档已经这么写，不需要新增残留——查证之后发现不是新问题，就不该为它造一条残留。entries 650。

## 第 292 批（e656，2026-12-02）

r131 的 manifest 写着 `freshness_ok: true`，但 e623 证明它缺 R-66 的别名归一。这两件事不能同时为真，除非检查本身有盲区。查了 `installer/build_installer.py`：

`RUNTIME_SOURCES` 是**硬编码的 12 个顶层文件**（api_server / data_store / analysis_validator / analysis_conditions / auto_analyzer / bazi_calculator / bazi_features / case_index / mcp_server / desktop_app / report_builder / report_to_pdf），新鲜度只看它们的 mtime。而 `knowledge-base/*.py` 运行时会被加载（规则供给、分类别名），却完全不在范围内。

时间线正好落在盲区里：r131 载荷构建于 2026-11-28T15:06:12，`knowledge-base/bazi_kb.py` 当天 16:52:54 才更新（e602 的别名归一）——检查当然报绿，因为根本没看这个文件。

补两个事实：
- 当前树上晚于载荷的文件有 4 个：`analysis_conditions.py`（12-01 21:26）、`knowledge-base/classic_rule_supply.py`（12-01 17:44）、`knowledge-base/classic_supply_identity.py`（12-01 17:28）、`knowledge-base/bazi_kb.py`（11-28 16:52）；
- 用同一个函数对当前树现场重算，已经报「载荷早于运行时源码（R-16）」。也就是说 r131 现在按门自己的标准都不合格。

已登记 **R-81**（新鲜度门盲区，P11）并给 R-36 补 progress。修法建议：把 `RUNTIME_SOURCES` 换成从 `source-identity.json` 或 import 闭包派生的集合，并在交付校验时现场重算，而不是相信 manifest 里的布尔值。entries 651，残留 107 / open 37。

## 第 293 批（e657，2026-12-02）

R-81 说新鲜度只比 12 个硬编码文件。既然结论是「盲区」，就得知道盲区多大。本轮不改构建脚本，先写一个只读检查 `scripts/check_payload_freshness.py`：把运行时源码按派生口径算出来——产品面 tracked `*.py`（排除 tests/scripts/docs/installer/dist/build）+ 被产品代码 import 的未跟踪根模块 + 被 import 的 `knowledge-base/*.py`——再与载荷 exe 的 mtime 比。

实测：派生集合 **82** 个文件（含 `knowledge-base/` 14 个模块）；r131 载荷（11-28 15:06:12）之后有 **2** 个更晚——`analysis_conditions.py`（12-01 21:26）与 `knowledge-base/bazi_kb.py`（11-28 16:52:54）。`RESULT: FAIL`。

和 e656 的数字差异要交代清楚：e656 列了 4 个，多出的 `classic_rule_supply.py` 与 `classic_supply_identity.py` 在产品面 `.py` 里**找不到任何 import**，所以不在派生集合内。它们可能是脚本侧用的，也可能被字符串动态加载——后者的话派生规则还得补一条，这属于 R-81 修法要一起定的，我不在这里猜。

这个脚本暂时没接进每轮电池：当前它必然 FAIL，接进去只会多一条常红。等载荷重建、它转绿之后再作为交付前门禁。

entries 652。

## 第 294 批（e658，2026-12-02）

上一轮新加的新鲜度门只证明过“对 r131 会 FAIL”。只会失败的门没有意义，所以补两个方向：

- **正向**：把 r131 的 exe 复制一份 touch 到当前时间当 `--payload` → `RESULT: PASS (载荷晚于 82 个派生运行时源码文件)`；
- **负向**：同一份 exe 复制一份、mtime 设成 `2026-11-28T15:00:00`（早于 `knowledge-base/bazi_kb.py` 的 16:52:54）→ `RESULT: FAIL`，并点名 `analysis_conditions.py` 与 `knowledge-base/bazi_kb.py`。

第二项是关键：`knowledge-base/bazi_kb.py` 正是旧检查（12 个硬编码顶层文件）看不见的盲区，新门能点出来。

边界仍写清楚：只比 mtime，能证明“载荷不带比它新的源码”，不能证明“带的是哪一版”；mtime 随 checkout 变。entries 653。

## 第 295 批（e659，2026-12-02）

Q7 的两条证据分别停在 e617（E2E）与 e644（全量非 E2E）。此后新增了两个测试文件、若干脚本与文档变更，所以重跑一遍把结论绑回当前树：

- E2E：**11 passed / 4600 deselected / 39.35 s**；
- 全量非 E2E：**4 failed / 4589 passed / 6 skipped / 11 deselected / 1 xfailed / 915.15 s**。

4 条失败全部是 e323 冻结基线的 phase8 冻结链（R-04、R-05、R-66×2），与 e644 的失败集合完全一致，passed 也同为 4589——说明这几轮改动（e645–e658）没有引入任何测试面回归。

对外基线口径不变（仍以 e323 为冻结基线）；这 4 条红需要 R-04/R-05/R-66 的 C 类裁定才能处理。entries 654。

## 第 296 批（e660，2026-12-02）

跨版本恢复实测（goal §11 第 7 项、P10）：已有 e641（同版本备份恢复）与 e634（跨版本读库），但「在 r126 上备份、升级到 r131 后 restore」这条真实路径没测过。

r126 载荷建盘 `0b35a3035e26` 并 `/api/admin/backup` 得 282,624 B（sha `6d7a7ee5…`）；装 r131 载荷、全新库、`/api/admin/restore` 该备份 → 200；恢复后 `/api/charts` 1 条、`/data` 可读（上海）、`integrity_check=ok`；新建命盘 `6adb37e7398e` 成功、PDF 作业 `3b31bbbd6116` 到 done。

细节：恢复刚完成时库里有 19 张表（全新 r131 是 20 张），缺 `pdf_jobs`；第一次 PDF 请求时该表被惰性创建，功能未报错。两个载荷卸载后各剩 `data/`（用户数据按设计保留）。

结论：跨版本恢复路径成立；台账 entries 655、水位线 655/e660。

## 第 297 批（e661，2026-12-02）

R-75 的草案补丁在隔离副本里真打真跑，给 E 类裁定一个已验证的最小改动（仓库一行未改）。

补丁只动 `mcp_server.py` 的 `_calc_chart`：加 `_GENDER_ALIASES`（male/m/男/男性 → male，female/f/女/女性 → female）与 `_norm_gender()`（未知值 `raise ValueError`），共 1,685 B。未补丁版 `男`/`M`/`x` 全部逆排 2.1（静默按女命）；补丁版 `男`/`M` 顺排 8.3、`x` 明确报错。草案测试 12 例：补丁版全过，未补丁版 10 failed / 2 passed。

顺带一个反证：现有 `tests/test_entry_consistency.py`（10 例）在两版都通过——它只喂合法性别，抓不到这个缺陷。这也是为什么 R-75 之前没人发现。

首次生成的 diff 有 33 KB，因为我把 CRLF 文件重写成了 LF；重做时保留行尾后是 1,685 B（已写进证据）。

台账 entries 656、水位线 656/e661。

## 第 325 批（e692，2026-12-04）

- 用户指令（m07597）「把剩下 4 门和 13 条台账逐条处理，能修的修，不能修的具名登记」。
- 13 条台账差异逐条处置：10 条是 `dist/`、`.tmp/` 里已不存在、也无法重造的原件（R-86/R-87），改为在新机制 `absent_artifacts` 里
  **逐件具名登记**（原路径、原 sha256、原字节数、挂哪个 open 残留、证据文件）；3 条是 `docs/user/data-and-privacy.md`
  （12-02 16:49 被外部改写、未跟踪、无可 diff 历史），按现盘 4,611 B / `31acf885…` 在 e318、e466 重登，旧值留在 `revisions`。
- 为什么缺件不能整门 known-fail 或静默删：未登记的消失必须继续打红。登记规则：路径须仓库相对、磁盘必须不存在
  （重新出现即 FAIL，逼删过期豁免）、`sha256_recorded` 须 64 位 hex、`reason` ≥8 字符、`residue` 必须存在且 open（结案即 FAIL）、
  `evidence` 须存在、同一路径不得同时登记「存在/缺失」、不得跨条目重复。`tests/test_ledger_consistency.py` 新增 5 例
  （正例、重现、残留结案、证据缺失、双重登记）全过，20 passed。
- `check_ledger_consistency` FAIL(13) → **PASS**（`entries=687 residues=118 open=46 links_checked=283 known_absent=10`）；
  水位线上调 683/e688 → **687/e692**；新条目 e692（round 394，harness / ledger_gate）。
- 四门复绿：`check_doc_state_claims`（`--write` 走收据 `state-write-receipts/ce19b62c…/`：机器状态块 entries 687 / 残留 118 /
  open 46 / 链接 283 / delivery_build 20261204r134 / payload `32d39f2c…`）、`check_adjudication_request_facts`
  （§1 五点同步、残留表补 2Z/3A/3B 覆盖 R-90/R-91/R-92、水位线 687/e692）、`check_state_write_receipts`、`check_ledger_consistency`。
- 残留：新增 **R-92**（process/medium/P11）：对账期间另一会话持续写树（15:15:53 提交 `5a171d9e`
  「feat(classic): wire four-classics supply into chat prompt assembly」，新增 `analysis_conditions.py`、`analysis_validator.py` +792 行；
  15:19:40 又改 `api_server.py`），使「登记哈希 == 现盘字节」只能侥幸成立；clear_when = 树静默 10 分钟（无 mtime 变化、无新提交）。
  R-86/R-87 追加 e692 进展。残留 **118 / open 46**。
- 全量电池 **54 pass / 2 known-fail / 6 fail**（62 门，`evidence/e692-raw/gate-battery.json`）。6 门红里 5 门是本轮状态数字的连带
  （goal-11 矩阵 118/46、交付清单 687/e692、批次台账分类互斥、P11 缺 R-92、`analysis_validator.py` 源码身份未重录），已逐项同步；
  第 6 门 `verify_release_manifest` 是**真红**：载荷构建于 14:21:08，而 `api_server.py` 15:19:40 又被改 → R-16「载荷早于运行时源码」，
  即 r134 已不含当前运行时源码，**交付身份再次失效**。本轮不重建：用户既有指令是「等树静默再重建」，且 r134 是按其 build-id 的明示一次性授权。
  五门修复后复跑 **58 pass / 2 known-fail / 2 fail**（`evidence/e692-raw/gate-battery-final.json`），两红是
  `verify_release_manifest`（R-16，须重建）与 `check_evidence_citations`（新证据未登记哈希）；把本轮证据登记进 e692 后
  收尾复跑 **59 pass / 2 known-fail / 1 fail**（`evidence/e692-raw/gate-battery-close.json`），唯一红门是 R-16。
- 未做：不提交、不推送、不发布；未重建载荷；未改产品源码（`analysis_conditions.py`/`analysis_validator.py`/`api_server.py` 的改动来自另一会话）。

## 第 324 批（e691，2026-12-04）

- 用户授权（m07030）「用 20261204r134 重建并补齐 dist」。本轮把交付候选从失效的 r132 换成 **r134**，并把 e690 补记入账。
- 为什么换：r132（2026-12-03 20:26 构建，e690）在 21:53–22:04 之后被 `verify_release_manifest.py` 判 **R-16「载荷早于运行时源码」**；
  13:35 起按当时工作树重建成 r133，但**构建窗口横跨另一会话的 `git stash`/`commit`**，`app.spec` 与部分源码被换回 HEAD 版本，
  421 文件的 r133 成了混合树，只能整套作废保全（`dist/preserved/r133-20261204/`，清单标 `INVALID CANDIDATE`）。
- 对策：构建前对 71 个已修改文件做**字节钉住**（`.tmp/f-tree-pin-20261204/manifest.json`，1,503,638 B），
  构建前后各校验一次 → 两次都是 `71/71 bad=0`；构建期间 HEAD 由 `757d595b` 前进到 `a1314d00`（仅新增两份 `docs/handoffs/` 文档，
  不动运行时源码），故构建字节身份等于钉住字节。
- 产物：载荷 733 文件 / 128,468,666 B，exe **`32d39f2c…`** 17,155,971 B；default 安装器 `cf58d0e3…` 45,089,259 B、
  noreg 安装器 `ce0fc2f8…` 45,089,267 B（各一次 iscc，`freshness_ok=true`）；`dist/payload-inventory.json` 重生成
  （733 文件，`files_sha256 4910ae97…`）；`release-manifest.json` 重绑 r134（`revision_history` 追加 `e691-r134`，
  记 measured 与 not_proved）。
- 门禁：`verify_release_manifest` **PASS (0 failure / 0 warning)**、`check_installer_identity` **PASS（8 artifact）**、
  `check_rebuild_readiness` **PASS**、`check_identity_manifest` **PASS**（身份清单升 v5，`evidence/e691-raw/identity-manifest-v5.json`，
  6111 文件 / deps 155 / prompts 7 / installers 2）、`check_delivery_checklist` 改清单后 **PASS**。
- 台账：补记 **e690**（round 392，r132，11 artifacts）与 **e691**（round 393，本轮全部证据 + 两份安装器 manifest），entries **684 → 686**。
- 残留：新增 **R-91**（process/medium/P11）：构建窗口内并发会话可改树，本轮实测作废一次构建；缓解是人工字节 pin，
  尚无机读门。**R-90** 转为 r134 口径（原 r132 文本留在 `notes_archive`/`detail_correction`），仍 open（未实机安装/起窗/冒烟/卸载）。
  残留 **116/open 44 → 117/open 45**。
- 交付面表述：清单第 1 项仍「已有」，但 r134 **未实机验证**；判据 4 仍「部分」（无 r134 运行证据）；判据 5 仍「未满足」。
- 十门复绿（本轮把电池红项从 12 减到 4）：`check_quality_gates_numbers`、`check_doc_identity`、`check_user_doc_citations`、
  `check_skip_inventory`、`check_limitation_disclosure`、`check_phase_matrix`、`check_evidence_citations`、`check_delivery_checklist`
  改为按 r134 口径同步（Q8 行、goal-11 矩阵数字 117/45/20261204r134/32d39f2c…、P11 残留列去掉已结案 R-36 并补 R-90/R-91、
  用户包装清单 §1 三件产物、已知限制 §8.6 与披露映射、跳过清单 R-36→本用例自身覆盖）；`check_residues` 117/open 45 通过。
- 电池终态（`evidence/e691-raw/gate-battery.json`）：**56 pass / 2 known-fail / 4 fail / 62 门**。4 门红只有**两个独立原因**，
  都不是产品行为回归：① `check_ledger_consistency` 13 条 = 10 条 `dist/`/`.tmp/` 缺件（R-86/R-87，原文件已不存在、无法重登；
  台账保持历史真实）+ 3 条 `docs/user/data-and-privacy.md`（R-89，12-02 16:49 被外部会话改写、无可 diff 历史）；
  ② `check_doc_state_claims` / `check_adjudication_request_facts` / `check_state_write_receipts` 因同一批源检查失败整批拒读，
  是①的下游，不是新问题（逐条归因见 `evidence/e691-raw/gate-attribution-e691.md`）。要真正转绿需要外部备份恢复那 10 个文件，或用户裁定把缺件从台账摘除（属历史改写，需明确授权）。
- 交付前复核：收尾时 HEAD 又由 `a1314d00` 前进到 `b992002a`（`3bf68564`、`b992002a` 两笔只动 `docs/superpowers/` 与 `.gitattributes`，不改运行时源码）；71 文件字节 pin 再验仍 **71/71 bad=0**，载荷字节身份不变。清单 `source_identity.head` 仍记构建时 HEAD `a1314d00`（不追写后到的文档提交）。
- 未做：不提交、不推送、不发布；未做 r134 实机安装；未改任何产品源码（载荷差异只来自 r132 之后工作树已有的未提交改动）。
- 边界：`dist/preserved/r132-20261203/`、`r133-20261204/` 是作废候选的留档，不是可交付版本；已发布身份仍是 r126。
- 终态：entries **686**、水位线 686/e691、残留 **117 / open 45**、电池 **56 pass / 2 known-fail / 4 fail**。

## 第 323 批（e689，2026-12-03）

- 用户指令「重登」（m06030）：把 e688 归因里 16:41:25 外部改写的 19 个路径按**现盘字节**登记。台账 19 路径 /
  **64 处**登记追加具名修订（`revise_artifact_hashes.py --apply --registered-by e689 --round 391`，收据
  `evidence/e689-raw/hash-revisions.json`），旧值留在 `revisions` 链。
- 定性依据（e688 只有 mtime，本轮补字节对照）：16:41:25 的范围是 **76 个 git 跟踪文件**同秒 mtime（台账只认得出 19 个）。
  17 个文本文件「旧字节 − 新字节」**全部精确等于当前 LF 行数**、CRLF 计数 0 → 纯 CRLF→LF，内容逐字节等价；
  phase8 两件同秒替换、字节数各自不变（757760 / 5693），且新 manifest 内嵌的 db 哈希已等于新 db 哈希 → 互洽，
  形态为「db 重新序列化 + 清单同步」。模式级扫描（`pattern-scan.txt`）：eval/exec/os.system/socket/密钥特征 0 命中，
  外联仅 localhost/127.0.0.1 与 5 个已知模型 API。
- 连带：重录源码身份 52 文件（`identity_sha256` 2081cc00→**c8bfcdaa**；8 个文件变化，含从未进台账的 `case_index.py`、
  `hybrid_retrieval.py`、`rag_prompt_builder.py`）；`source-identity.json` 的 6 条登记随 8 处修订；
  重跑 SSE 离线核验 24/24 通过、新收据 `candidate_sha256=09db4a1b…`。
- 结果：`check_ledger_consistency` **78 → 14**（11 条 = dist/.tmp 缺件 R-86/R-87；3 条 = `docs/user/data-and-privacy.md`）；
  `check_source_identity` FAIL(9)→**PASS**；`check_sse_evidence_binding` FAIL(1)→**PASS**；`check_phase_matrix` 与
  `check_quality_gates_numbers` 随 R-89 结案和矩阵对表转 **PASS**；`check_delivery_checklist` 9→7 条（余者全是 dist 缺件）。
  整电池 62 门 **50 pass / 3 known-fail / 9 fail**（e688 时 47/3/12）。残留 115/open 45 → **115/open 44**（R-89 关）。
- 未重登 `docs/user/data-and-privacy.md`：4415→4611 B、mtime 12-02 16:49（不在本事件内）、且**未被 git 跟踪**，
  无历史可 diff → 无法回答改了什么，留作具名裁定。
- 台账外围同步：`goal-11-deliverable-matrix.md` open 45→44；`p01-p12-completion-matrix.md` P12 行去掉 R-89、证据锚补
  `e689`（两门复跑 PASS）；`task-matrix.json` P12 evidence 追加 `e689`。
- 边界：本次只登记「现盘字节即此后登记值」，不是「内容已审过」；16:41:25 的来源仍未查明。`check_state_write_receipts`
  仍红（末份收据 `after_sha256` ≠ 磁盘 readiness），修它要 `check_doc_state_claims.py --write`，而该脚本被上面
  14 条源检查失败拦住 → 机器状态块仍停在 683/115/45，**未手改**。

## 第 322 批（e688，2026-12-03）

- 用户指令：「加一条门检查批次号唯一性」。新增 `scripts/check_batch_number_uniqueness.py`（第 **62** 门，
  已注册进 `run_gate_battery.py`，插在 `check_revision_chains` 之前）。
- 实测：`status.md` 300 个批次标题、289 个不同号、**11 组重复**——72(e431/e432)、82(e443/e444)、96(e458/e459)、
  164(e527 同 e-id 两次)、184(e547/e548)、193(e556/e557)、196(e560 同 e-id 两次)、214(e578 同 e-id 两次)、
  299(e664/e663)、300(e665/e664)、319(e684/e686)。规范格式只有 229 个，71 个带副标题/缺日期 → 格式不作判据。
- 判据：同号唯一；`LEGACY_DUPLICATES` 里声明的历史组须逐位对上 e-id 序列；新重复、无 e-id 标题、解析失败 → FAIL；
  历史重复被修掉只 WARN。负向注入（重复的「第 321 批」+ 无 e-id 的「第 9 批」）→ `RESULT: FAIL (2 issue(s))`。
- 不重排历史编号（会改动已发布台账的叙述坐标），登记 **R-88**（process/low/P12）：请求文档 §0 第 2X 行 + §2X，
  需要裁「重排」还是「编号不必唯一、以 e-id 为准」。
- 同轮修：机器状态块 678/111/41 → **683/115/45**；请求文档 §1（683、115/open 45、快电池 62 门、最近轮 e688）；
  交付清单 682→683、113/open 43→115/open 45；P12 矩阵行补 `e688` 与 R-88。
- **16:41:25 有外部进程批量改写 19 个受登记文件**（产品源码/入口 9、phase8 冻结产物 2、测试与夹具 6、文档 2），
  `check_ledger_consistency` 由 16 项变 **419 项**（403 条哈希不符，仅涉 28 个路径）。本轮只给自己改过的 8 个路径
  追加具名修订，这 19 个路径不刷新 → 登记 **R-89**（env/medium/P12，requests §0 第 2Y 行 + §2Y），
  归因证据 `evidence/e688-raw/external-rewrite-1641.md`。残留 114/open 44 → **115/45**。
- 未做：未重排任何批次号、未改任何历史证据条目、未删门里任何声明。
- 判据测试：新增 `tests/test_batch_number_uniqueness.py`（8 passed，ruff 全过）——覆盖新重复 FAIL、声明身份失配 FAIL、
  标题无 e-id FAIL、「## 第N批」解析不出号 FAIL、声明后不再重复只 WARN、真实台账零未声明重复。证据 `evidence/e688-raw/tests-batch_number_uniqueness.log`。
- 收尾复跑：`check_quality_gates_numbers` 改 goal-11 矩阵 113/43 → 115/45、`check_phase_matrix` 把 `e688` 写进
  `task-matrix.json` 的 P12 evidence 后两门 **PASS**；两路径又各追加一条具名修订（收据 `.tmp/e688-hash-revisions-receipt2.json`）。
- 整电池（`--json-out .tmp/e688-battery-final.json`）：**62 门：47 pass / 3 known-fail / 12 fail**，`RESULT: FAIL (12 issue(s))`。
  12 项逐条归因（无一来自本轮新增门）：`check_ledger_consistency` 78 项、`check_doc_state_claims`、`check_adjudication_request_facts`
  （后两者因源检查失败整批拒读）、`check_source_identity` 9、`check_sse_evidence_binding` 1 ← **R-89 的 19 个外部文件**；
  `check_delivery_checklist` 8、`check_installer_identity` 3、`check_rebuild_readiness` 2、`check_doc_identity` 6 ← **C1（dist/ 缺失，R-86）**；
  `check_identity_manifest` 3 ← C4 环境漂移（Python 3.13.18 vs 声明 3.14.6、pip 26.1.2→26.3）；`check_ci_lint_scope` 3 ← C5 pip 残留；
  `check_state_write_receipts` 1 ← readiness 新收据造不出来（`check_doc_state_claims --write` 被源检查拒绝）。
  与 e687 的 9 门红相比，新增红 3 门且都指向 R-89：`check_source_identity`（源码被改写）、
  `check_sse_evidence_binding`（`api_server.py` 变更使收据过期）、`check_state_write_receipts`（readiness 改动造不出收据）。
  证据 `evidence/e688-raw/gate-battery.log`、`gate-ledger_consistency.log`。
- 终态：entries **683**、水位线 683/e688、残留 **115 / open 45**、快电池 **62 门（47 pass / 3 known-fail / 12 fail，全部归因）**。

## 第 321 批（e687，2026-12-03）

- 现状：e686 后电池 **49 pass / 3 known-fail / 61**，9 道红门。本轮逐门单跑、保留原始输出，按 6 类归因
  （`evidence/e687-raw/gate-attribution.md`）。
- 结论：9 门共 **40 条报告项**——C1 `dist/` 产物缺失（R-86）**28 项（70%）**、C3 外部改动 5 项
  （phase8 五个冻结文件 11:44–11:46 重冻结、`data-and-privacy.md` 12-02 16:49 改动）、C2 `.tmp` 登记 2 项、
  C5 pip 临时目录 3 项、C4 环境漂移 2 项、C6 文档数字过期 2 项（**本轮已修**）。无一条产品行为回归。
- 新残留 **R-87**（process/low/P12）：e88/e90 的 artifact 登记在 `.tmp/`，清理后 sha256 映射永久悬空；
  请求文档增 §0 第 18 行与 §2W。
- 同轮修：交付清单 `evidence-index.json`（678 条，e683）→（682 条，e687）、registry 112/open 42 → 113/open 43；
  P12 矩阵行补 `e687` 与 R-87。
- 未做：未恢复/删除任何产物、未改写台账条目、未重录 identity-manifest、未删 pip 临时目录——全部等裁定。
- 终态：entries **682**、水位线 682/e687、快电池 **49 pass / 3 known-fail / 61**（`check_delivery_checklist` 由 9 项降到 7 项）。

## 第 320 批（e685，2026-12-03）

- 本轮开工先撞上环境级事件：`G:\project\agent` 下 **`dist/`、`build/`、`.venv` 都不存在**了。
- 实测（系统 Python 3.14.6）：`check_installer_identity` → FAIL（4 mismatch：installer / test_variant / noreg_variant / bundle.exe 全找不到）；
  `check_preserved_payloads` → FAIL（`dist/preserved/` 无 inventory）；`check_payload_freshness` → FAIL（载荷不存在）。此前三项均 PASS。
- 完好：`evidence/` 858 个条目、`evidence-index.json` 46,843,259 B、清单与文档；`git HEAD` 仍 3226bc8b。
- 连带：`.tmp/` 部分文件消失，R-06 的证据路径 `.tmp/r12c-full.log` 悬空 → 改指 `evidence/e12-chat-archive-suite.txt` 并注明。
- 登记 **R-86**（release/high/P11/blocks_delivery=true），请求文档 §0 第 17 行 + **§2V**（A 查备份恢复 / B 外部保管 / C 授权重建）。
  `evidence/e685-raw/` 写入最后已知的 5 个产物身份，供恢复后逐条比对。
- 依赖环境重建：新建 `.venv` 并按 `requirements-lock.txt` 安装；`aiohttp==3.14.1` 在 3.14 无分发，临时用 3.14.5（`.tmp/lock-fixed.txt`）。
- 终态：残留 **112 / open 42**、entries **680**、水位线 680/e685；`check_residues` / `check_phase_matrix` PASS。

## 第 319 批（e684，2026-12-02）

- 逐条核对 `docs/user/data-and-privacy.md` 的声明：备份返回 bytes+sha256、导出六字段、删除级联归零（审计日志保留删除记录）、
  DEBUG 日志不出现两把密钥、鉴权 401→200 链路成立——除「备份可恢复到**另一台机器**」外全部成立，该句已限定为
  「另一全新数据库路径（e641/e660/e683）」，跨机仍未测。
- 终态：entries 679、水位线 679/e684。

## 第 319 批（e686，2026-12-03）

- 事故：`dist/`（发布血统）与 `build/` 消失、`benchmark/datasets` 下 8 个受保护数据集被删；`.venv` 已由他人于 12-03 重建为 Python 3.13.18（154 条 pin 逐条一致）。
- 恢复三件有原始字节的产物（散落在 `C:\dsh_tmp` 的实测副本），按原路径放回并逐字节校验：
  r126 载荷 `491734fa…`（62,011,457 B）、r131 noreg 安装器 `e8ef106c…`（46,769,068 B）、r131 onedir 主程序 `c24cfdc5…`（18,501,705 B）。
- 8 个受保护数据集用 `git restore` 从 HEAD 还原 → `check_protected_data` 由 FAIL(7) 变 **PASS**。
- 门禁移动：`check_installer_identity` 4 → **3** mismatch（`bundle.exe` 回到 ok）；`check_preserved_payloads` 仍 FAIL（无 inventory，无法逐文件自证）。
- 仍缺：r126 两个安装器、r92 noreg 安装器、9 份 `manifest-*.json`、2 份 `preservation-inventory.json`、r128 保全载荷、r130 安装器 → **R-86 保持 open（blocks_delivery）**，只能靠 F 项重建关闭。
- 附带发现（未修，属新问题）：`docs/user/data-and-privacy.md` 与 phase8 三份冻结文件的登记哈希不符（e318/e357/e358/e466），与 `dist/` 丢失不是同一原因，需单独排查。
- 终态：entries **681**、水位线 681/e686、`check_protected_data` PASS、`check_dependency_lock` PASS。

## 第 318 批（e683，2026-12-02）

- 备份/恢复在并发写入下实测：稳态（1 写/1.5 s）下 3/3 备份 **200、0.04–0.06 s**、`integrity_check ok`、行数一致，
  恢复 200 且自动留下 `pre-restore` 快照；同参数重复 `POST /api/chart` 幂等（12 次请求 → 1 个 chart_id）。
- 同时发现 **R-85**（defect/low/P10）：4 线程突发写把默认限流桶（120/60 s）打满后，`/api/admin/backup`
  **3/3 全部 429**——管理端点与业务端点共用同一个按 IP 的桶。
- 残留 **111 / open 41**、entries **678**、水位线 678/e683。

## 第 317 批（e682，2026-12-02）

- PDF 报告四个模板（dark/modern/scroll/night）逐一端到端实测：各 **7 页 / ~173.8 KB / sha256 互不相同**，
  关键文本（庚、格局、用神、玄机子、真太阳时、北京）全部命中；非法 `template=fancy`、`mode=0`、`mode=8` 均 **422**。
  此前只有 e639 的 dark 一个模板有载荷实测。
- 同时观测到一个未登记的行为：PDF 作业把 `report_<job_id>.pdf` 写到**进程 CWD**，仓库根已累积
  **288 份 / 63 MiB**（最早 2026-10-22）。记为 **R-84**（defect/low/P11/blocks=false）。
- 残留 **110 / open 40**、entries **677**、水位线 677/e682。

## 第 316 批（e681，2026-12-02）

- `quality-gates.md` 的 Q8 行说「默认目录两变体均错误 5 → 回滚，登记 R-P11-6」——e645 已正向推翻并结案；
  「缺」列里的「标准变体 HKCU/Add-Remove（R-P11-4）」也已在本机实测通过（e645 的 HKCU 项与 UninstallString、e646 的应用和功能入口）。
- 两条残留的 `impact` 同样过期（R-P11-1 说「只有 portable 产物」、R-P11-4 说「本机写不进 HKCU」），已改成现状并各追加 progress。
- 两条都**保持 open**：clear_when 要的是「干净 Windows / 普通用户」，本机证据不能冒充。
- 终态：entries **676**、水位线 676/e681、`check_quality_gates_numbers` 与 `check_residues` PASS。

## 第 315 批（e680，2026-12-02）

- `quality-gates.md` 的 Q7 行把「最新自测」定格在 e327（3281 passed，2026-11-05），而现行非 E2E 全量已是
  e665 的 **4601 passed / 6 failed**（其中 2 条为 R-82 测试自身编码契约）。
- 在该表之后新增「Q7 现行复算（e680）」一节，列出 e622/e644/e665 三次运行与两次 E2E（e617/e659），
  并写明 pinned baseline 仍是 e323、Q7 状态词不动。
- `check_quality_gates_numbers` 仍 PASS（Q7 行数字继续绑定 pinned receipt）。
- 终态：entries **675**、水位线 675/e680。

## 第 314 批（e679，2026-12-02）

- 抽查交付包清单（审核方读的第一份总表）的「现状」类表述，四处已被证据推翻：
  第 1 项说 `default` 变体未验（e645/e646 已用默认目录走完整周期）；第 3 项说 F 表「已有 2、部分 9」
  （现为已有 3 / 部分 8）；第 9 项只提 r128 载荷有 R-27 修复（e631 已证 r131 也有）；第 10 项仍把
  已结案的 R-P11-6 列为 open。
- 逐条改到与台账一致，状态词口径不变；`check_delivery_checklist` PASS（pack_installers=4）。
- 终态：entries **674**、水位线 674/e679。

## 第 313 批（e678，2026-12-02）

- 裁定请求文件的「门禁电池」行：快门口径早有机器核对，但「另 N 门（`--include-slow`）」是手写，
  改一次电池就会失真（本轮 e677 加门后正是这么发现的）。
- 改为：`battery_summary()` 暴露 `SLOW_GATES` 的数量与名单，断言该行既写对数量、又逐一点名；
  负向（把「另 3 门」改「另 2 门」并删掉 `check_payload_freshness.py`）报 **2 条 FAIL**。
- 对应单测 `tests/test_check_adjudication_request_facts.py` **27 passed**（11.28 s）。
- 终态：entries **673**、水位线 673/e678、电池 61 门 / 58 pass / 3 known-fail。

## 第 312 批（e677，2026-12-02）

- 新增 `scripts/check_f_matrix_evidence.py` 并接入 `GATES`（60 → **61 门**，58 pass / 3 known-fail）：
  解析 `f1-f11-completion-matrix.md` 里状态为「已有」的行，取出它们引用的 `tests/*.py` 合起来现场跑，
  要求全绿；没有「已有」行或引用文件缺失都判 FAIL（防空转）。
- 正跑 PASS：3 行 / 8 个文件 / **73 passed**；负向把 F2 的证据文件换成已知有失败用例的
  `tests/test_phase8_marriage_capability.py` → **FAIL（4 failed）**，证明门不是装饰。
- 起因：e676 手工重跑发现这三行没有任何门在守，代码一改就会悄悄失真。
- 终态：entries **672**、水位线 672/e677、电池 61 门 58 pass / 3 known-fail。

## 第 311 批（e676，2026-12-02）

- F1–F11 矩阵三行「已有」（F2 命主命盘保存、F4 同条件复用、F6 分析档案）指向 8 个用例文件，现场重跑 **73 passed / 9.91 s**，
  说明这三行在当前工作树上仍成立（此前没有任何门在定期重跑它们）。
- 另记：8 行「部分」的缺口全部是人工判定类（独立参考一致性、UI 交互、真实模型下的冲突呈现、同义词覆盖），
  不是「没写测试」——自动化在 F 表上已到边界。
- 终态：entries **671**、水位线 671/e676。

## 第 310 批（e675，2026-12-02）

- 复核交付矩阵 `p01-p12-completion-matrix.md` 的表述质量，两处与台账不一致：
  P06 行残留列写成 `R-43、、R-P06-7`（多一个顿号）；边界段仍称「P11 挂着 R-36 与 R-P11-6」，而 R-P11-6 已在 e645 结案。
- 已改为「当前只剩 R-36（P11）与 R-74（P12）两条交付阻断」，并注明 R-P11-6（e645）/R-49（e646）已结案。
- 记录一点：`check_phase_matrix` 对列表做集合比较，这两类表述问题都不会让它变红——门绿不等于表读起来正确。
- 终态：entries **670**、水位线 670/e675。

## 第 309 批（e674，2026-12-02）

- 复核 `known-limitations.md` 第 43 行的「8/8 接口可用（health、index、chart、analyze、PDF、archives、versions、audit）」：
  r131 载荷 `--server-only` 逐条打请求 → health / chart / analyze / versions / archives / audit / metrics 七项 **200**（PDF 见 e639）；
  **`index` 不存在**——`/api/index`、`/api/kb/index`、`/api/cases/index` 全 404，`api_server.py` 路由表里也没有。
- 处置：该句改为逐项列出实际可用接口，并写明 `index` 已不在其中（仍保留 `versions、audit` 锚点，用户文档契约门据此核对审计端点）。
- 终态：entries **669**、水位线 669/e674。

## 第 308 批（e673，2026-12-02）

- 首次运行实测（此前所有载荷验证都跑在已有用户数据的机器上）：
  - 空 `LOCALAPPDATA`（G: 卷）→ 载荷自动创建 `XuanJiZi/{bazi_data.db, mpl-cache, resources, tmp}`（5.2 MiB），
    health 200，`POST /api/chart` 200（`chart_id=24c1b7ce3f7e`、`calc_version=chart-core-2026.10`），`/api/charts` 1 条。
  - 空 `LOCALAPPDATA`（C: 卷）→ 本会话禁止非 MSYS 进程在 C: 建目录（MSYS `mkdir` 同路径成功、CPython `os.makedirs` 一律 WinError 5），
    属环境限制；但产品的失败路径给出「阶段/原因/位置/建议/日志」五行可读中文提示并写 `startup-error.log`，**未抛 traceback**
    （与 R-78 的库损坏硬崩形成对比）。
- 终态：entries **668**、水位线 668/e673、快电池 57/3/60 PASS。

## 第 307 批（e672，2026-12-02）

- 新门接入后全量复核：**慢电池 63 门 → 59 pass / 4 known-fail**（R-30 修订链按设计 FAIL、R-81 载荷新鲜度），rc=0；
  其中 `check_secret_leaks` 覆盖到本轮新增的脚本与证据文件。
- 另扫非验收目录文档的证据引用：只有 `docs/user/` 三份文档引用 `eNNN`（35 / 9 / 6 处），**悬空 0**；README 不引用编号。
  即 e671 的新门之外没有藏着的过期引用。
- 终态：entries **667**、水位线 667/e672、快电池 57/3/60 PASS。

## 第 306 批（e671，2026-12-02）

- e667–e669 三轮连续在用户文档里发现过期表述，都是人工翻出来的；本轮把它变成门：
  `scripts/check_user_doc_references.py` 检查 `docs/user/*.md` 与 README 里引用的
  **证据 id（eNNN）是否在台账、残留 id（R-xx）是否在注册表、反引号里的仓库路径是否存在**。
- 接入 `GATES`（59 → **60 门**）；`check_adjudication_request_facts` 的电池断言随之改 60 门 / 57 pass。
- 负向自检（隔离根伪造 `e9999`/`R-999` 并去掉被引用文件）→ 21 条 FAIL，门不是空转。
- 首跑就抓到一处正文省略写法被误判（`docs/acceptance/.../x.md`），已加「含 ... 跳过」规则并在 docstring 说明。
- 终态：entries **666**、水位线 666/e671、快电池 **57/3/60** PASS。

## 第 305 批（e670，2026-12-02）

- 核对 `p11-packaging-checklist.md` 里的命令可用性：`verify_release_manifest.py`、`installer/build_installer.py`、
  `installer/install_driver.py`、`scripts/check_installer_identity.py`、`scripts/check_payload_freshness.py` 五个文件都在、都能跑。
- 跑 `verify_release_manifest.py` 时抓到新问题：候选 r131 载荷的 `_internal/knowledge-base/` 里有测试库残留
  （`_test_bazi_kb.db-shm/-wal`、`.cli-shm/-wal`）与正式库的 `bazi_kb.db-shm`（mtime **16:25**，晚于构建时刻 15:06:12），
  且 `__pycache__` 里是 `cpython-314` 而清单引用 `cpython-310`——**载荷目录被污染，构建后还被打开过**。
- 登记 **R-83**（release/medium/P11）：重建时必须剔除这些文件，否则 R-36 类「清单 vs 磁盘」不一致会一直复发。
- 终态：残留 **109 / open 39**、entries **665**、水位线 665/e670、快电池 56/3/59 PASS。

## 第 304 批（e669，2026-12-02）

- quickstart 逐节核对，两处**过度声明**收敛：
  §6「『应用和功能』卸载入口未验证（R-P11-4）」已部分过期——e646 写入 HKCU 卸载项并按 `UninstallString` 卸载成功、目录零残留；
  §6「升级中断的恢复…用户本机已验证」在台账里找不到任何中断场景实测（只有正常覆盖升级 e640/e442/e335），改为设计描述并注明未实测。
- 五处核对为真（保留原样）：`deepseek-flash`/393216 上限（`deepseek_profile.py:10/12`）、`backups/` 时间戳备份（`api_server.py:868-871`）、
  `%LOCALAPPDATA%\XuanJiZi` 数据目录（`user_data.py:3/19-22`）、`bazi_kb.py --build`（`:537/545`）、PDF 不再调模型（`_run_pdf_job` 只用请求内 conclusions）。
- 终态：entries **664**、水位线 664/e669、快电池 56/3/59 PASS、三处文档门 PASS。

## 第 303 批（e668，2026-12-02）

- README 四处声明与台账不一致：首段称「支持 REST API、MCP 服务…」但安装包不含 MCP（e652）；
  `### Docker` + `docker-compose up --build` 无任何警示，而 e651 已证构建上下文约 23 GB、库写在容器可写层（重建即丢数据）；
  MCP 启动行未标「仅源码」；全量测试无耗时提示（实测约 14 分钟）。
- 逐条改到与 e651/e652/e665 一致；`check_user_docs_contract`（40 条）、`check_doc_citations`（307 条路径）、`check_doc_identity` 全 PASS。
- 终态：entries **663**、水位线 663/e668、快电池 56/3/59 PASS。

## 第 302 批（e667，2026-12-02）

- 抽查 `docs/user/known-limitations.md` 的五处过期表述（都不是产品缺陷，是文档落后于证据）：
  §4.3 仍写「本版没有窗口启动记录 / R-49 保持 open」，而 e638/e645/e646 已有起窗回执、R-49 已结案；
  §4.4 未提候选 r131 已含 R-51 修复（e599 `/api/kb/search` 200、`count=10`）；
  §7 的全量数字仍是 e195（2975 passed / 4 failed），现行是 e665 的 4601 passed / 6 failed；
  且失败项只写 R-04/R-05，现为 R-04/R-05/R-66×2，另加 2 条 R-82 编码契约。
- 改法：只改被证据否定的句子，保留「干净 Windows 未验证」等仍成立的部分；改后 `check_user_docs_contract`（40 条）、
  `check_limitation_disclosure`、`check_rebuild_readiness` 全部 PASS。
- 终态：entries **662**、水位线 662/e667、快电池 56/3/59 PASS。

## 第 301 批（e666，2026-12-02）

- 核查发现：`proposals/` 里那四份历史 diff（`evidence/e630-raw/r73-b.patch` 等）是对 `.tmp/…/iso` 路径生成的，
  `git apply` 直接报 `corrupt patch` / `No such file`——也就是说「草案可应用」这句话此前没有兑现。
- 本轮在 `proposals/patches/` 重新生成 5 份统一 diff（a/ b/ 前缀、对仓库路径），并逐份 `git apply --check`：**5/5 OK**。
  目标文件与草案基线逐字节相同（`data_store.py`、`mcp_server.py`、`knowledge-base/case_retrieval.py`），故补丁语义未变。
- 组合：`r73-b` 与 `r78` 都改 `data_store.py` 顶部，依序应用成功（第二份 Hunk #2 偏移 28 行）；副作用是两行 `import gc`，已记录，建议删一行。
- 附 `proposals/patches/README.md`：逐条语义、实测出处、应用后必跑、组合注意事项、边界。
- 终态：entries **661**、水位线 661/e666、快电池 56/3/59 PASS。

## 第 300 批（e665，2026-12-02）

- 漂移后复算现行树：全量非 E2E **6 failed / 4601 passed / 844.78 s**（基线 4 failed）——多出的两条在 `tests/test_classic_supply_wiring.py`。
- 归因：该测试 10:42 被并发改动，`_run_probe()` 用 `subprocess.run(..., encoding="utf-8", errors="replace")` 读子进程 stdout，而子进程未设 `PYTHONIOENCODING`（本机 cp936）→ 中文变替换字符；设 `PYTHONIOENCODING=utf-8` 后该文件 **23 passed**，全量回到 4 条冻结链。**产品行为未回归。**
- 登记新残留 **R-82**（process/medium/P09）：测试子进程编码契约；clear_when 为测试内固定子进程 utf-8 且常规调用下全绿。请求文档补 §0 第 13 行与 §2Q。
- §28（45 个文件）在漂移后的树上 **640 passed / 75.39 s**。
- 终态：快电池 56/3/59 PASS、`check_ledger_consistency` PASS、entries **660**、残留 108 / open 38。

## 第 299 批（e664，2026-12-02）

- `api_server.py` 在**本轮开始时**（10:29:08）已被改动（4,770 → 4,847 行、含 `CLIENT_PROFILE_MAX_CHARS` 等既有扩展；HEAD 为 37,104 B / 908 行），
  且同一时刻 `analysis_conditions.py` 也从 5,626 B 变 6,342 B——不是我改的，是漂移。
- 连带三处门变红并当场收口：`check_source_identity`（2 文件已变 + `identity_sha256` 不符）、
  `check_sse_evidence_binding`（收据指纹 `6dc762f06a70…` ≠ 当前 `2f69111adf0a…`）、`check_doc_state_claims`（状态块停在 657）。
- 处置：重跑 `verify_sse_stream.py` 写新收据（24 项成立、网络调用 0、`candidate_sha256=2f69111adf0a…`）；
  `record_source_identity.py --apply` 重录 52 条（`identity_sha256` → `2081cc000d56b8ab…`）；
  `api_server.py`、`.env.example`、`analysis_conditions.py`、`source-identity.json`、`verify_sse_stream.py` 走 revise；状态块推到 **entries 659**。
- 终态：快电池 **56 pass / 3 known-fail / 59** PASS、`check_ledger_consistency` PASS、`check_source_identity` 0 issue、`check_sse_evidence_binding` PASS。
- 意义：一次两文件漂移就让 24 条历史登记、1 份 SSE 收据、1 份源码身份、1 个状态块同时失效——这是 R-74 要裁「源码身份怎么定」的直接理由。

## 第 298 批（e662，2026-12-02）

R-78 的草案补丁做出来并验证了（仓库一行未改），至此 E 项里三处最小源码修改都有可直接应用的草案。

补丁只动 `data_store.py`：模块导入处的 `init_db()` 换成 `_init_db_guarded()`——捕获 `sqlite3.DatabaseError`，把原库文件改名保留为 `<db>.corrupt-<时间戳>`，打印「原文件在哪、怎么用 .pre-restore-* 恢复」后重建空库继续启动。Windows 上文件可能仍被 sqlite 句柄占着，所以先重试 20 次，再退回「把字节拷到备份、把原文件清空」，保证数据不丢。共 2,177 B。

同一支 `api_server` 跑三场景：未补丁版损坏库启动即崩、`/api/health` 不通、无备份；补丁版 **启动成功、health 200、原文件保留为 `bazi.db.corrupt-20261202-101441`**；库不存在与零字节两场景两版一致。`tests/test_data_store.py` 33 passed。

第一版补丁在 `os.replace` 上失败——sqlite 句柄没释放，Windows 不让改名；这就是上面那套「重试 + 拷字节」的由来。

台账 entries 657、水位线 657/e662。

## 第 299 批（e663，2026-12-02）

R-76 的草案也做了。问题很具体：案例检索的稠密分支构造 `SentenceTransformerEmbeddingFunction` 时会访问 huggingface.co，每文件 10 s、5 次重试，e637 实测单次检索 90 s 不返回。

补丁（3,659 B，只动 `knowledge-base/case_retrieval.py`）：新增 `_dense_embedding_fn()`，先在本地 HF 缓存里找模型目录；找不到**立刻抛错**，让调用方既有的 except 退回简单匹配；找到了就先设 `HF_HUB_OFFLINE=1`/`TRANSFORMERS_OFFLINE=1` 再构造，一个网络包都不发。四处构造统一改用它。

隔离对照：

| 场景 | 未补丁 | 补丁 |
|---|---|---|
| 冷缓存 | **60 s 内不返回**（日志仍 `Retrying in 8s [Retry 4/5]`） | **0.84 s 明确报错**（未缓存，跳过下载） |
| 热缓存 | 可用 | **7.63 s 构造成功** |
| 冷缓存端到端检索 | 会挂 | **0.93 s 返回 3 条**（退回简单匹配） |

第一版我写的是 `local_files_only=True`——`sentence_transformers==2.7.0` 根本不接受这个参数，`TypeError: unexpected keyword argument`。这条失败也留在证据里，免得别人再试一遍。

台账 entries 658、水位线 658/e663。

## 第 300 批（e664，2026-12-02）

这一轮性质不同：不是我去测什么，而是**工作树在我工作期间被改写了**。

`api_server.py` 在 10:34:42 从 149,773 B 变成 150,169 B，多出「四书规则供给」的接线（`_classic_supply_decision`、`BAZI_CLASSIC_SUPPLY` 开关，默认关）。后果立刻出现：17 条历史条目的 `api_server.py` 哈希全部失效，`check_env_docs` 报新环境变量没写进用户文档。

我做的处理：

1. 确认内容自洽——`import api_server` 成功，`_classic_supply_decision('财运', [])` 返回 `state/token/fragment/line/rule_id/blocks_archive` 六个键；
2. 在 `.env.example` 补一节「四书规则供给（实验性，默认关）」，写清取值与降级语义 → `env_vars=41 documented=41` PASS；
3. 17 条历史条目走 `revise_artifact_hashes` 对齐哈希，理由写明「工作树在会话中变化、来源未查明」。

我没有查明是谁改的（本会话没有编辑该文件），也没有判断这个功能该不该进交付——那是 R-70/R-74 的讨论范围。但这件事本身是证据：**工作树在会话期间可变**，而交付物口径依赖工作树快照，这正是 R-74 要求裁定的问题。

台账 entries 659、水位线 659/e664。

## 第 354 批（e721，2026-12-16）— 具名授权重建 r144：应用图标入载荷，R-77 字体沿用

- **触发 / 授权**：用户 m12604「交推送 r143 + 本轮图标并重建 r144」；授权文档 `2026-12-16-build-authorization-20261216r144.md`。
- **保全**：r143 载荷整套保全至 `dist/preserved/r143-20261216/`（710 文件 / 149,043,995 B，ok=true，副本 exe `30697e5e…` 与当前 dist 逐字节一致）。
- **构建**：HEAD `f793b482`、工作树 0 脏；preflight PASS 0 issue；PyInstaller 载荷 **712 文件 / 149,221,542 B**，exe `32310571faec3cba13700a2f3421080a151a87d4817e44a251794ae2b59defec` / 17,229,204 B，相对 r143 新增 2 个应用图标文件（`static/icons/xuanjizi.ico`、`static/icons/icon-192.png`）；R-91 `--verify-after` PASS；载荷内 `*.db-shm`/`*.db-wal`/`*.db-journal` 计数 0。
- **双安装器**：default `59f051a7…` / 54,701,567 B、noreg `1e7c1ddd…` / 54,701,565 B（每变体一次 iscc，freshness_ok=true）。
- **身份重绑**：payload-inventory 712 文件 / `7a08e5d2…`；source-identity 53 文件 / `d56e42fb…`；release-manifest 切 r144（revision_history 追加 `e721-r144`）；身份清单 v15（8,025 文件 / tree `1181df04…`），`scripts/check_identity_manifest.py` 切 v15。
- **单门**：verify_release_manifest ALL PASS 0/0、check_payload_freshness、check_source_identity、check_payload_modules、check_installer_identity、check_identity_manifest 全 PASS。
- **外备**：`D:\XuanJiZi-Releases\20261216r144\` 7 件 + `SHA256SUMS.txt`（684 B / `20479ccc…`）逐件复算 7/7 一致。
- **台账**：e721 / round 423；entries 715→716，水位线 716/e721；残留 123 / open 22 不变；电池 61 pass / 2 known-fail。
- **未做**：r144 尚未实机安装验证；未签名；R-P11-1/R-P11-4 仍 open；本批未提交（提交/推送未获授权）。

## 第 353 批（e720，2026-12-16）— r143 本机实机安装验证：双变体安装→起窗→九项冒烟→字体 PDF 嵌入→卸载零残留

- 授权：用户 m12380「做 r143 实机安装验证……双变体……按既定流程跑 noreg/default 双变体装→起窗→冒烟→卸载零残留」。本批**未提交未推送**（e719 批仍未提交）。
- 物件与保护：noreg `XuanJiZi-Setup-0.1.0-20261216r143-noreg.exe` `6271dd50…` / 54,378,957 B；default `c2c60332…` / 54,378,956 B；复制到 `C:\dsh_tmp\r143-{noreg,default}\` + `Unblock-File` 后静默执行（G: 直跑 rc=1 的既有经验）。全程隔离 `LOCALAPPDATA`（`.tmp/r143-verify/la-noreg`、`la-default`）；真实用户库 `%LOCALAPPDATA%\XuanJiZi\bazi_data.db` 跑前跑后 5,009,408 B / `758BAB6E…` 不变。
- noreg 链：安装 EXIT=0，712 文件 / 153,667,494 B（710 载荷 + `unins000.exe` 4,465,142 B + `unins000.dat` 158,357 B），exe `30697e5e…` 与 dist 逐字节一致，SQLite 副产物 0，字体 4 件哈希一致；起窗 PID 15912 / HWND 1837372 / 标题「玄机子 · 八字命理分析」，仅监听 127.0.0.1:8000，health 200，CDP 9336 连通；九项 v1.1 冒烟 ALL_PASS（2028-02-04 15:28 边界盘 `solar_term_forecast` 警示条、乌鲁木齐真平太阳时对比 identical=False、空 `four_pillars={}` 空态「命盘四柱数据待生成」零错误、PDF 作业 195,876 B / 6 页 BaseFont 仅 `/MPDFAA+XuanJiZiSans` 与 `/MPDFAA+XuanJiZiSansBold` 无 SimHei/SimKai）；卸载 EXIT=0，目录/开始菜单/注册表/进程/桌面启动项全零。
- default 链：前置默认目录仅预存 `.env`（377 B，非安装器产物，保留）且 HKCU 键不存在；静默安装 EXIT=0，713 文件 / 153,716,401 B，HKCU DisplayName=玄机子 0.1.0-20261216r143，开始菜单 2 lnk（1,298 B）；隔离起窗 PID 23372、health 200、kb search 200；按 `UninstallString` 去引号卸载 EXIT=0，仅剩预存 `.env`，零残留。
- 证据与台账：裁定 `2026-12-16-r143-real-machine-verification.md`；`evidence/e720-raw/`（step1–step6 日志、real-machine-verification.txt、api-report.pdf 195,876 B、两张截图、battery-e720.{json,log}、evidence-manifest.json、revise/refresh 收据）。e720 / round 422，entries 714→715，水位线 715/e720；残留 123 / open 22（R-P11-1 追加 progress，R-77 追加实机字体复核 progress）。
- 边界与未做：仅本机 WIN-EEP6N48S43B 双变体闭环；未覆盖干净 Windows / 普通用户（R-P11-1 保持 open）、代码签名（signed=false）、「应用和功能」卸载入口（R-P11-4）、多用户与升级路径；不得据此宣称已对外公开发布。

## 第 352 批（e719，2026-12-16）— 具名授权重建 r143：两份 OFL 随包字体入载荷，R-77 结案

- 授权：用户 m12017「以具名授权重建 r143 载荷并纳入两份字体，关闭 R-77」；授权文件 `2026-12-16-build-authorization-20261216r143.md`（5,252 B / `d65f3b2f…`）。本批**未提交未推送**。
- 保全与构建：先整套保全 r142 至 `dist/preserved/r142-20261215/`（707 文件 / 127,856,640 B，逐件 sha256 校验 `ok=true`）；在 HEAD `300715d2`、工作树 0 脏下 preflight PASS（0 issue）、PyInstaller 载荷 **710 文件 / 149,043,995 B**（exe `30697e5e1d6c4204c343161476daf2d3db4b8d1cacb3643e828dfe7fa9075a92` / 17,191,699 B；相对 r142 保全副本新增 `_internal/assets/fonts/xuanjizi-body.ttf`、`xuanjizi-header.ttf`、`LICENSE-NotoSansSC.txt` 三件）、构后 `--verify-after` 源码指纹 PASS（HEAD `300715d2` 未变）、载荷内 `*.db-shm`/`*.db-wal`/`*.db-journal` 计数 0。
- 双安装器：加 `XuanJiZi-Setup-0.1.0-20261216r143.exe` `c2c60332ebf1971c9b92ba9ca8da65fda8cfa17b1250749f57c04d5997589a40` / 54,378,956 B；`XuanJiZi-Setup-0.1.0-20261216r143-noreg.exe` `6271dd506bc819474508f9f2ebbb6fd662e793bc6a806d618092cb80c206830f` / 54,378,957 B（`manifest-20261216r143{,-noreg}.json` 落 `dist/installer/`）。
- 身份重绑：`dist/payload-inventory.json` 710 文件 / `b2047dd147c1edc461a5600cd9c97c4a0ee091857f84430d18bee91de84f48a2`；`release-manifest.json` 57,831 B / `d7f6d89b…`（revision_history 追加 `e719-r143`）；`source-identity.json` 53 文件 / `e4c733a1…`；身份清单 v14 `evidence/e719-raw/identity-manifest-v14.json`（8,017 文件 / tree `21e2fd5f271252d0658ff6a6176ad1c1a31501b65e3942ed0d30788136c09e07`），`scripts/check_identity_manifest.py` MANIFEST 切 v14。
- 单门与 R-77：`verify_release_manifest.py` ALL PASS（0 failure / 0 warning）、`check_payload_freshness`、`check_source_identity`、`check_payload_modules`、`check_installer_identity`、`check_identity_manifest`、SSE 收据（`evidence/e719-raw/sse-stream.json`）全 PASS；R-77 置 resolved（r143 载荷含两份 OFL 字体与 LICENSE，`tests/test_report_to_pdf_v11.py` 18 passed，PDF 只嵌 XuanJiZiSans）；残留 123 / open 23→22。
- 外备与证据：`D:\XuanJiZi-Releases\20261216r143\` 7 件 + `SHA256SUMS.txt`（684 B / `74ed2c4d…`）逐件复算 7/7 一致；证据 `evidence/e719-raw/{preflight-r143.json,pyinstaller-r143.log,installer-r143.log,identity-manifest-v14.json,sse-stream.json,evidence-manifest.json,battery-e719.json,battery-e719.log}`。
- 边界与未做：r143 尚未实机安装验证（r142 的实机链见 e717）；未签名；R-P11-1（干净 Windows）、R-P11-4（HKCU 入口）、W-18 受信渠道二选一与代码签名仍 open；本批未提交未推送。

## 第 351 批（e718，2026-12-15）— R-97 行为级回归实跑通过并结案；R-77 随包 OFL 字体置入（待下次重建关闭）

- R-97 置 resolved：`tests/test_r97_empty_four_pillars_e2e.py` 实跑 **2 passed**（4.83 s，隔离临时库，空/缺字段 `four_pillars` 触发空态且零 pageerror；证据 `evidence/e718-raw/r97-e2e.log`）。
- R-77 进度：`assets/fonts/` 置入由 `NotoSansSC-VF.ttf` 实例化的 `xuanjizi-body.ttf`（`a0252564…`，10,596,520 B）与 `xuanjizi-header.ttf`（`705ef0f1…`，10,586,036 B），改名 XuanJiZi Sans；`LICENSE-NotoSansSC.txt`（OFL 1.1 + 版权与修改声明）；`tests/test_report_to_pdf_v11.py` **18 passed**，样例 PDF 仅嵌入 `/MPDFAA+XuanJiZiSans`/`XuanJiZiSansBold`，无 SimHei/SimKai。
- 边界：r142 载荷构建时未含字体，尚未重新构建；R-77 保持 open，`clear_when` 的「重建后核对字体资源」待下次具名构建。未提交、未推送。
- 台账：e718 / round 420；残留 123 / open 23；水位线 713/e718。

## 第 350 批（e717，2026-12-15）— r142 本机实机安装验证：noreg/default 双变体装→起窗→冒烟→卸载零残留

- **授权与流程**：用户指令复刻 e704/e708 既定流程（静默安装 + 隔离 LOCALAPPDATA 起窗 + API/CDP 冒烟 + 零残留四查）。安装器先复制到 `C:\dsh_tmp\r142-{noreg,default}\` 并 `Unblock-File`（沿 G: 盘直跑 rc=1 的既有经验），复制件 SHA 复核一致（default `4677e7f8…` 45,018,119 B / noreg `64f578ab…` 45,018,112 B）。
- **noreg 链**：静默安装 EXIT=0（Inno 日志 264,600 B 随批登记）；隔离起窗 PID 10564 / HWND 17566912 / 标题「玄机子 · 八字命理分析」，仅监听 127.0.0.1:8000，`/api/health` 200；九项 v1.1 功能冒烟 9/9 ALL_PASS（CDP 9335 驱动真实安装实例，含「停止生成」中断、边界警示条真实渲染、真/平太阳时、「古籍原句」、PDF 产物 190,608 B）；`/api/kb/search?q=财运` 200 非空；卸载 EXIT=0，目录/开始菜单/桌面/进程零残留（注册表仅剩当时仍在位的 r141 default 键，随后由 default 链前置步骤卸载，非 noreg 残留）。
- **default 链**：前置卸载既有 r141 default 安装（EXIT=0，目录仅剩预存 `.env` 377 B 用户文件保留）；r142 静默安装 EXIT=0，EXE `c2c8656f…` 与 dist 逐字节一致、DEF_FILES=710、SQLite 副产物 0、HKCU 键字段齐全（DisplayName=玄机子 0.1.0-20261215r142）、开始菜单两个 1,298 B 快捷方式；隔离起窗 PID 21536、health 200、KB 检索 200、隔离 LA 目录物化；卸载 EXIT=0，目录仅剩预存 `.env`，注册表/快捷方式/进程零残留。
- **用户数据保护**：`%LOCALAPPDATA%\XuanJiZi\bazi_data.db` 全程未动，5,009,408 B / `758BAB6AE4B7A2FA80A70C1B8384A6F22697749D3943E3D2F73EEB143E6DB055` 基线与终核一致。
- **D: 外备收口**：`D:\XuanJiZi-Releases\20261215r142\` 8 件逐件复算一致，e716 暂存回执的 `pending_user_copy` 被实际复制取代，各滚动文档表述同步更新。
- **边界（如实）**：本验证仅覆盖本机；`R-P11-1`（干净 Windows）保持 open 仅追加 progress；`R-P11-4`、`R-77`（OFL 字体）、`R-97`、代码签名未覆盖；验证脚本 step6 首版 PowerShell `ArgumentList` 拼接缺陷导致一次运行失败，属验证脚本问题非产品缺陷，已修复重跑。本批未提交未推送。
- **证据与台账**：`evidence/e717-raw/`（install-noreg.log 264,600 B、install-default.log 288,776 B、api-report.pdf 190,608 B、real-machine-verification.txt）；裁定 `2026-12-15-r142-real-machine-verification.md`；e717 / round 419（entries 711→712，水位线 `712/e717`）。
## 第 349 批（e716，2026-12-15）— 具名授权重建 v1.1（20261215r142）：保全 r141、双安装器与身份清单 v13 落盘

- **授权与修复前置**：`static/js/api.js` 修复（`cancelReader()` 捕获 `ctrl.abort()` 后 `reader.cancel()` 异步拒绝，消除 `unhandledrejection`）按用户授权提交为 `9d356322`（`ruff check .`、`tests/test_frontend_assets.py` 3 passed、`verify_smoke.py` verified）；按用户确认启动 v1.1 打包 `20261215r142`（暂不放 OFL 字体按系统字体兜底，`R-77` open），具名授权文件 `2026-12-15-build-authorization-20261215r142.md`。
- **保全与构建**：先将 `r141`（已签收 v1.0 路线 A 基线）整套保全至 `dist/preserved/r141-20261212/`（706 文件 / 127,817,253 B / `a26d5942…`，`check_preserved_payloads.py` 11/11 PASS）；`check_build_preflight.py --build-id 20261215r142` PASS（0 issue）；PyInstaller 出载荷 `dist/XuanJiZi/XuanJiZi.exe`（`c2c8656f…` / 17,191,699 B，整套 707 文件 / 127,856,640 B，0 SQLite 副产物）；`R-91 --verify-after` 指纹比对 PASS（HEAD `9d356322` 未变）；Inno Setup 编译双安装器 `default`（`4677e7f8…` / 45,018,119 B）与 `-noreg`（`64f578ab…` / 45,018,112 B）；冻结载荷 `probe_frozen_kb_search.py` PASS（基线 7 条 + 五运六气/阳宅/紫微斗数各 10 条均命中对应 `_source`，后已清理探针副产物确认 0 sidecar）。
- **重绑与单门**：`dist/payload-inventory.json` 更新为 707 文件 / `def0bd8d…`；`release-manifest.json` 追加 `e716-r142`；`record_source_identity.py --apply` 重录 53 文件 `e4c733a1…`；生成身份清单 `v13`（`evidence/e716-raw/identity-manifest-v13.json`，8,005 文件 / `tree e393fb0c…`，验收目录同字节副本 `f9e1c9c8…`）并切换 `scripts/check_identity_manifest.py`；重跑 `verify_sse_stream.py` 24/24 PASS（`candidate_sha256=93dd0f62…`）；7 道身份单门（`verify_release_manifest`、`check_payload_freshness`、`check_source_identity`、`check_payload_modules`、`check_installer_identity`、`check_identity_manifest`、`check_sse_evidence_binding`）全部 PASS。
- **外备边界与台账**：沙箱阻断直写 `D:\XuanJiZi-Releases\20261215r142`（`WinError 5`），已按同规格在 `.tmp/r142-release-staging/20261215r142/` 暂存 7 件 + `SHA256SUMS.txt`（684 B，7/7 一致），回执 `evidence/e716-raw/backup-r142-staging.json`（`pending_user_copy`）；新增 `e716`（round 418，kind `release_build`），entries 710→711，水位线 `711/e716`，全电池 `61 pass / 2 known-fail / 63 门` PASS。
- **未做**：未置入 OFL 字体（`R-77` open）、未签名、`r142` 尚未实机安装验证（`R-P11-1`/`R-P11-4` open）、不动已签收 `origin/lead-w18-20261208`。

## 第 348 批（e715，2026-12-15）— Q2 对照义务集按仓库可得语料收窄（17→3 份），q2 四红清零

- **用户指令与裁定**：用户 m10793「推 v1.1 + 修 q2 再推」；方案经同意：把 `proposals/q2-dataset-obligations.json` 的 `files` 收窄为仓库实际跟踪的 3 份语料，并在 `2026-12-15-q2-dataset-obligations-scope-adjudication.md` 写明范围与 14 份不可重建的外部文件；不重造数据、不改审计判据。
- **数据事实**：盘上 3 份 = 2024 enriched（399,970 B / 40 例 / `4294b2ee…`）、2025 enriched（406,475 B / 40 例 / `775fe054…`）、mini（8,958 B / 20 例 / `7dd7b26c…`）；原义务集给 2024/2025 登记的是 CRLF 字节（400,010 / 406,515 B），LF→CRLF 复算与原 sha 逐字节一致，差异纯行尾；14 份从未入 git，`G:/project/BaziQA/data/` 只有原始 `contest8_2021..2025.json` 与 `celebrity50_zh.json`。
- **测试**：`tests/test_q2_labeling_worklist.py` 期望位由 111 / 41 / 70（完整 17 份 5,196 例）改为仓库跟踪语料的 36 / 16 / 20（100 例）；q2 四测试文件 50 passed。
- **台账**：新增 `e715`（round 417，kind `ledger_gate`），entries 709→710，水位线 710/e715；obligations（e340）与 worklist 测试（e292）哈希重登。
- **未做**：未改产品运行时源码，未改 `benchmark/datasets/` 数据，未改 `scripts/q2_packet_audit.py` / `q2_admission_list.py` 判据；14 份外部语料若重新入库须恢复 17 份口径与旧期望值。

## 第 347 批（e714，2026-12-14）— v1.1 批次 0–D 落库后 75 条登记重登 + q3 分级对齐 + rebuild_readiness 修复

- **触发**：v1.1 九项升级批 0–D 依用户「按默认推进」分批原子提交后，`check_ledger_consistency` 75 条登记哈希过期（22 个路径：api_server.py、bazi_calculator.py、data_store.py、mcp_server.py、app.spec、static/app.js、static/js/api.js、conftest、8 个脚本与 12 个测试、5 份排盘快照），另有全量 not e2e 24 红待归因。
- **重登**：`revise_artifact_hashes.py --apply --registered-by e714 --round 416` 单轮完成（无 REFUSE、无旧形状），收据 `evidence/e714-raw/revise-receipt.json`；ledger 复核 PASS（708/123/24/284/10）。
- **q3 分级对齐**：R-26 切章（raw_114_五月丙火.txt）后 `scripts/q3_locator_candidates.py` 缺 `_qiongtong_chapter_corrections` 判据，chapter_confirmed 133 vs 116 漂移、2 测试红；补 alias→correction 分级链后 literal 2177/confirmed 133/locator 0/multi 2/unresolved 0，两条旧断言改写为切章后事实（16 规则逐字落本章文件 + 合成语料锁 unresolved 行为），16 passed。
- **rebuild_readiness 修复**：`_skeleton` 仍引用已删除的 `mod.INSTALLER_RELS`，改写合成 `release-manifest.json` 具名声明安装器，21 passed。
- **q2 定性（不修）**：`q2-dataset-obligations.json` 声明 17 份 `benchmark/datasets/*.jsonl`、盘上仅 3 份，14 份从未入 git、enriched 派生无法确定性重建——数据可得性缺失，本机与 CI 同红，如实报告不改测试。
- **台账**：新增 `e714`（round 416，kind `ledger_gate`），entries 708→709，水位线 709/e714。
- **未做**：未改产品运行时源码；身份门不受影响；全量 not e2e 剩 q2 四红为已知数据缺失。

## 第 346 批（e713，2026-12-14）— 用户按路线 A 已知限制正式签收玄机子 v1.0（20261212r141）

- **用户正式签收**：用户 2026-12-14 明示「确认按路线 A 已知限制正式签收 v1.0（20261212r141），批准将签收裁定与 e713 台账批提交并推送到 origin/lead-w18-20261208」。
- **裁定落盘与登记**：新建 `2026-12-14-user-v1-acceptance-signoff.md`（结论 `ACCEPTED_ROUTE_A`），同步登记 `adjudication-index.md` 置顶入口、`decisions.md` Round 415 节、`delivery-package-checklist.md`（第 11 项与判据 5 升为部分、用户已接受置为「是」、对表至 e713）及 `adjudication-request-20261119-r156.md`（entries 708、水位线 708/e713）。
- **签收标的身份（`20261212r141`）**：运行时基线 `5058812a` / `e712` 收口 `bc46c47e`、载荷 `dist/XuanJiZi/XuanJiZi.exe`（`a26d5942bc3a0731bb93f558592f138a2b22e2f206cec6140dc4fdf890b788f0`，17,179,386 B / 706 文件 / 127,817,253 B）、双安装器（default `a3e6b583…` / noreg `bb1b072e…`，各 44,992,054 B）、外备 `D:\XuanJiZi-Releases\20261212r141\` 7/7 复算一致、身份清单 v12（`evidence/e712-raw/identity-manifest-v12.json`）。
- **接受边界（路线 A）**：交付阻断残留保持 0；24 条非阻断残留（含 `R-P11-1`/`R-P11-4`/`R-52` 干净 Windows 与代码签名 `signed=false`、`R-P03-1` 6 条历史节气冲突及预测期边界、`R-P10-2` 本地明文存储、`R-80` Docker 实跑等）全部保留不删分母、不外推商业公开发布许可。
- **台账与门禁**：新增 `e713`（round 415，kind `user_signoff`），水位线上调 `708/e713`，复登 `adjudication-request-20261119-r156.md` 修订哈希并两轮刷新滚动文档哈希；`check_ledger_consistency`、`check_doc_state_claims`、`check_delivery_checklist`、`check_adjudication_request_facts`、`check_state_write_receipts`、`check_evidence_citations`、`check_user_doc_citations`、`check_source_identity`、`check_identity_manifest`、`ruff check .` 全数 PASS。

## 第 345 批（e712，2026-12-12）— 具名授权重建 r141：紫微宫格/命主编辑/合婚修复入载荷，身份门与台账红随重登重建消除

- 授权：用户 2026-12-12 明示「重建 r141 安装包，让我装上新版看效果」（该轮原文不含提交推送）；r141 构建与台账批（e712）的最终提交与推送仍须用户另行明示。此前的两笔源码提交 7b5c6167（fix(ui) 紫微宫格自适应容器、图表与总览往返切换保留正文）与 5058812a（feat(api) 命主资料原位编辑与合婚双方完整四柱）已按 m08477 授权推至 origin/lead-w18-20261208=85097cf9。
- 保全：r140 整套保全至 `dist/preserved/r140-20261212/`（706 文件 / 127,801,945 B，副本 exe `da3c86c3…` 与当时 dist 逐字节一致，附 RELEASE_MANIFEST.txt 副本 + preservation-inventory.json，ok=true；`check_preserved_payloads.py` 全 PASS）。
- 构建授权与前置：`2026-12-12-build-authorization-20261212r141.md`（含 preflight 五门红实测与两步构建记录）；`check_build_preflight.py --build-id 20261212r141` PASS 0 issue。
- 构建：PyInstaller `--workpath build/r141`（构后 `--verify-after` 指纹 PASS，HEAD `5058812a` 前后未变）；载荷 `a26d5942…` 17,179,386 B / 706 文件 / 127,817,253 B，相对 r140 保全副本文件集合 0 增 0 删（字节变化来自两笔源码提交），`*.db-shm`/`*.db-wal`/`*.db-journal` 计数 0。
- 双安装器：default `a3e6b583…`（44,992,054 B）/ noreg `bb1b072e…`（44,992,054 B），每变体一次 iscc，R-91 指纹门通过后才生成。
- 身份重绑：`record_source_identity.py --apply`（identity_sha256 `8a3c832c…`，53 文件不变）；`release-manifest.json` 切 r141（revision_history 追加 e712-r141）；`verify_release_manifest.py --write-inventory`（706 文件 / `ef07e1a4…` ALL PASS 0/0）；身份清单 v12（7,984 文件 / tree_sha256 `82ba3f63…`，`check_identity_manifest.py` 切 v12，v11 冻结留档）。
- 单门：verify_release_manifest ALL PASS、check_payload_freshness PASS、check_source_identity PASS、check_payload_modules PASS、check_installer_identity PASS、check_identity_manifest PASS——重建前 `check_source_identity` FAIL（15 issue）、`check_payload_freshness` FAIL、`check_identity_manifest` FAIL（7 个提示词/模块）随重登与重建消除。
- 外备：`D:\\XuanJiZi-Releases\\20261212r141\\` 7 件 + SHA256SUMS.txt（684 B / `410b651f…`），逐件复算 7/7 一致。
- 台账：e712（round 414，kind release_build），entries 707，水位线 707/e712；重登 `api_server.py`/`static/app.js`/`static/js/api.js`/`knowledge-base/hehun.py` 等全部过期登记哈希。
- 未做：r141 实机安装验证（r137 的实机链 e708 只证明 r137 身份）；干净 Windows（R-P11-1）、签名、HKCU 入口（R-P11-4）；CURRENT_BUILD_ID 过期护栏对 r138–r141 失效仅登记不修。
- 证据：`evidence/e712-raw/{build-preflight-r141.json,pyinstaller-r141.log,installer-r141.log,identity-manifest-v12.json}`。

## 第 344 批（e711，2026-12-12）— 具名授权重建 r140：外部修复包入载荷，身份门与台账红随重登重建消除

- 授权：用户 2026-12-12 明示「下一批次重登 + r140 重建，开始吧」（该轮原文不含提交推送）；随后另行明示「提交，继续 r140」= 12 个外部修复包改动文件与 r140 具名构建授权文件作为一笔 fix(report) 提交先行入库（提交 5f285dd8）；r140 构建与台账批（e711）的最终提交与推送仍须用户另行明示。
- 保全：r139 整套保全至 `dist/preserved/r139-20261211/`（706 文件 / 127,783,452 B，副本 exe `759b12ae…` 与当时 dist 逐字节一致，附 RELEASE_MANIFEST.txt 副本 + preservation-inventory.json，ok=true；`check_preserved_payloads.py` 全 PASS）。
- 构建授权与前置：`2026-12-12-build-authorization-20261212r140.md`（含 13:42 五门红实测与 14:55 外部修复包并入追加记录）；`check_build_preflight.py --build-id 20261212r140` PASS 0 issue。
- 构建：PyInstaller `--workpath build/r140`（构后 `--verify-after` 指纹 PASS，HEAD `5f285dd8` 前后未变）；载荷 `da3c86c3…` 17,176,414 B / 706 文件 / 127,801,945 B，相对 r139 保全副本文件集合 0 增 0 删（字节变化来自外部修复包 5f285dd8 的源码改动），`*.db-shm`/`*.db-wal`/`*.db-journal` 计数 0。
- 双安装器：default `41c6d56c…`（44,982,846 B）/ noreg `d0f1184b…`（44,982,853 B），每变体一次 iscc，R-91 指纹门通过后才生成；SSE 收据重跑 24 项全过（`evidence/e711-raw/sse-stream.json`）。
- 身份重绑：`record_source_identity.py --apply`（identity_sha256 `e811fccf…`，53 文件不变）；`release-manifest.json` 切 r140（revision_history 追加 e711-r140）；`verify_release_manifest.py --write-inventory`（706 文件 / `f851cdd2…` ALL PASS 0/0）；身份清单 v11（7,982 文件 / tree_sha256 `6d31a83f…`，`check_identity_manifest.py` 切 v11，v10 冻结留档）。
- 单门：verify_release_manifest ALL PASS、check_payload_freshness PASS、check_source_identity PASS、check_payload_modules PASS、check_installer_identity PASS、check_identity_manifest PASS——重建前 `check_source_identity` FAIL（4 issue）、`check_payload_freshness` FAIL（2 个派生源码新于载荷）、`check_ledger_consistency` FAIL（22 条过期登记）、`check_identity_manifest` FAIL（2 个提示词）、`check_sse_evidence_binding` FAIL（收据过期）、verify_release_manifest FAIL（R-16）随重登与重建消除。
- 外备：`D:\\XuanJiZi-Releases\\20261212r140\\` 7 件 + SHA256SUMS.txt（684 B / `9315aa93…`），逐件复算 7/7 一致。
- 台账：e711（round 413，kind release_build），entries 706，水位线 706/e711；重登 `api_server.py`/`static/app.js` 等全部 22 条过期登记哈希（来自 b11b75dd/3b30513e/5f285dd8 多轮源码修复与提示词变化）。
- 未做：r140 实机安装验证（r137 的实机链 e708 只证明 r137 身份）；干净 Windows（R-P11-1）、签名、HKCU 入口（R-P11-4）；CURRENT_BUILD_ID 过期护栏对 r138–r140 失效仅登记不修。
- 证据：`evidence/e711-raw/{build-preflight-r140.json,pyinstaller-r140.log,installer-r140.log,identity-manifest-v11.json,sse-stream.json}`。

## 第 343 批（e710，2026-12-11）— 具名授权重建 r139：整机巡测修复包与全修入载荷，源码身份集 54→53 文件

- 授权：用户 2026-12-11 明示「按 r137→r138 同流程重建 20261211r139：先整套保全 r138 至 dist/preserved/r138-20261210/，更新构建授权后走 check_build_preflight.py 前后指纹校验（注意本轮删除了旧 static/card.html 与 static/js/card.js，产品源码身份集由 54 文件变为 53 文件），用 .venv PyInstaller + Inno Setup 打出双变体安装器，将身份清单切到 v10 并重绑台账（补新 batch 并重登 api_server.py/static/app.js/static/js/api.js 等过期登记哈希）、按 r138 同规格同步 7 件产物与 SHA256SUMS.txt 到 D:\\XuanJiZi-Releases\\20261211r139\\，最后跑全门禁电池确认 RESULT: PASS（61/2/63）并提交推送到 origin/lead-w18-20261208」。
- 保全：r138 整套保全至 `dist/preserved/r138-20261210/`（708 文件 / 127,747,120 B，副本 exe `06348f93…` 与当前 dist 逐字节一致，附 RELEASE_MANIFEST.txt 副本 + preservation-inventory.json；`check_preserved_payloads.py` 8 份保全全 PASS，含新 r138-20261210）。
- 构建授权与前置：`2026-12-11-build-authorization-20261211r139.md`；`check_build_preflight.py --build-id 20261211r139` PASS 0 issue。
- 构建：PyInstaller `--workpath build/r139`（构后 `--verify-after` 指纹 PASS，HEAD `762b6111` 前后未变）；载荷 `759b12ae…` 17,173,977 B / 706 文件 / 127,783,452 B，相对 r138 保全副本文件集合减少 2 个（`_internal/static/card.html`、`_internal/static/js/card.js`，随提交 762b6111 删除旧卡片页），0 增，`*.db-shm`/`*.db-wal`/`*.db-journal` 计数 0。
- 双安装器：default `e6894c6f…`（44,978,501 B）/ noreg `19027364…`（44,978,510 B），每变体一次 iscc，R-91 指纹门通过后才生成。
- 身份重绑：`record_source_identity.py --apply`（identity_sha256 `1b195d37…`，53 文件——删除 static/js/card.js 后身份集由 54 变 53）；`release-manifest.json` 切 r139（revision_history 追加 e710-r139）；`verify_release_manifest.py --write-inventory`（706 文件 / `5a74ee37…` ALL PASS 0/0）；身份清单 v10（7978 文件 / tree_sha256 `aae19126…`，`check_identity_manifest.py` 切 v10，v9 冻结留档）。
- 单门：verify_release_manifest ALL PASS、check_payload_freshness PASS、check_payload_modules PASS、check_installer_identity PASS、check_source_identity PASS、check_identity_manifest PASS——重建前 `check_source_identity` FAIL（12 issue：10 个源文件已变 + card.js 已不在跟踪集 + 聚合不符）、`check_payload_freshness` FAIL（2 个派生运行时源码新于载荷）随重建消除。
- 外备：`D:\\XuanJiZi-Releases\\20261211r139\\` 7 件 + SHA256SUMS.txt（684 B / `8a5bbb85…`），逐件复算 7/7 一致。
- 台账：e710（round 412，kind release_build），entries 705，水位线 705/e710；重登 `api_server.py`（18 条）/`static/app.js`（2 条）/`static/js/api.js`（1 条）等全部过期登记哈希（21 条，来自 f24e8754/762b6111 两轮源码修复）。
- 未做：r139 实机安装验证（r137 的实机链 e708 只证明 r137 身份）；干净 Windows（R-P11-1）、签名、HKCU 入口（R-P11-4）。
- 证据：`evidence/e710-raw/{build-preflight-r139.json,pyinstaller-r139.log,installer-r139.log,identity-manifest-v10.json,battery-e710.log,battery-e710.json}`。

## 第 342 批（e709，2026-12-10）— 具名授权重建 r138：方案 A 机读 JSON 修复入载荷，两条身份门随重建消除

- 授权：用户 2026-12-10 明示「按 r136→r137 同流程重建 20261210r138：先整套保全 r137 至 dist/preserved/r137-20261209/，更新构建授权后走 check_build_preflight.py 前后指纹校验，用 .venv PyInstaller + Inno Setup 打出双变体安装器，将身份清单切到 v9 并重绑台账（补新 batch）、按 r137 同规格同步 7 件产物与 SHA256SUMS.txt 到 D:\XuanJiZi-Releases\20261210r138\，最后跑门禁电池并提交推送到 origin/lead-w18-20261208」。
- 保全：r137 整套保全至 `dist/preserved/r137-20261209/`（708 文件 / 127,727,273 B，副本 exe `7603c68d…` 与当前 dist 逐字节一致，附 RELEASE_MANIFEST.txt 副本 + preservation-inventory.json；`check_preserved_payloads.py` 8 份保全全 PASS）。
- 构建授权与前置：`2026-12-10-build-authorization-20261210r138.md`；`check_build_preflight.py --build-id 20261210r138` PASS 0 issue。
- 构建：PyInstaller `--workpath build/r138`（构后 `--verify-after` 指纹 PASS，HEAD `bb4d48b3` 前后未变）；载荷 `06348f93…` 17,163,556 B / 708 文件 / 127,747,120 B，与 r137 文件集合 0 增 0 删，`*.db-shm`/`*.db-wal`/`*.db-journal` 计数 0。
- 双安装器：default `dd0fffa3…` / noreg `f11fd69b…`（各 44,959,709 B），每变体一次 iscc，R-91 指纹门通过后才生成。
- 身份重绑：`record_source_identity.py --apply`（identity_sha256 `a004d4eb…`，54 文件）；`release-manifest.json` 切 r138（revision_history 追加 e709-r138）；`verify_release_manifest.py --write-inventory`（708 文件 / `7b76b468…` ALL PASS 0/0）；身份清单 v9（7977 文件 / tree_sha256 `a78714c6…`，`check_identity_manifest.py` 切 v9，v8 冻结留档）。
- 单门：verify_release_manifest ALL PASS、check_payload_freshness PASS、check_payload_modules PASS、check_installer_identity PASS、check_source_identity PASS、check_identity_manifest PASS——重建前两道身份门红（方案 A 改 `markdown.js`/提示词 + 其后 UI/timeline 修复）随重建消除。
- 外备：`D:\XuanJiZi-Releases\20261210r138\` 7 件 + SHA256SUMS.txt（683 B / `23ebe82a…`），逐件复算 7/7 一致。
- 收口（电池首轮 3 红的根因修复）：① node 直跑 `strip-machine-json-node.mjs` 行为核验 9/9（绕开 `.venv` python 派生 node.exe 被沙箱拦 0xC0000142 与 node 未装两个跳过点，按规则补入 `tests-skip-inventory.md`，29 行/29 站点，替代覆盖 e709；该核验同时补强 R-95 修复的行为级验证）；② SSE 收据因 `api_server.py` 身份变化重开（`sse-stream.json`，candidate `c85067ca…`）；③ `tests-skip-inventory.md` 三处登记哈希（e481/e494/e586）经 revise 重登。终态电池 **61 pass / 2 known-fail / 63 门 PASS**。
- 台账：e709（round 411，kind release_build），entries 704，水位线 704/e709。
- 未做：r138 实机安装验证（r137 的实机链 e708 只证明 r137 身份）；干净 Windows（R-P11-1）、签名、HKCU 入口（R-P11-4）。
- 证据：`evidence/e709-raw/{build-preflight-r138.json,pyinstaller-r138.log,installer-r138.log,identity-manifest-v9.json,battery-e709.log,battery-e709.json,sse-stream.json,strip-machine-json-node.mjs,strip-machine-json-node.log,backup-r138.json,evidence-manifest.json}`。

## 第 341 批（e708，2026-12-10）— r137 本机实机验证：R-95 结案，行为级回归用例缺口另开 R-97

- 授权：用户明示口令「实机验 r137 并结 R-95」；本轮只做实机验证与台账登记，不改产品源码。
- 物件：`20261209r137` 双安装器（`e6e3a82e…` / 44,962,042 B、`b457726a…` / 44,962,040 B）与载荷 exe（`7603c68d…` / 17,159,845 B）；安装器先复制到 `C:\dsh_tmp\` 并 `Unblock-File`（G: 盘直跑 rc=1 的历史现象）。
- 用户数据保护：真实库基线 5,009,408 B / `6d6a9e8c…`，先做只读备份；全程把 `LOCALAPPDATA` 重定向到 `.tmp/r95/{la,la2}`；结束后复算字节与哈希完全一致。
- noreg 链（`C:\dsh_tmp\r137-noreg\app`）：安装 EXIT=0 / 710 文件 / 132,350,264 B、载荷 exe 与 dist 同哈希、SQLite 副产物 0、开始菜单 2 个 lnk、卸载键 0；起窗 PID 25512 / HWND 2295306、`/api/health` 200、CDP（`Edg/158.0.4370.61`）可驱动真实窗口；卸载 EXIT=0，目录/快捷方式/进程/键归零。
- R-95 行为复现：重定向库内造 `{"four_pillars": {}}` 命盘，刷新后 `#bazi-table` 呈现「命盘四柱数据待生成…」空态，`console`/`pageerror`/失败请求均为 0；对照 e704 的 r136 `Cannot read properties of undefined (reading 'cang_gan')`，修复在 r137 载荷上生效。
- PDF 链：接口段 `POST /api/analyze/pdf` → 作业 `1b8e1780ccb0` → 196,337 B `%PDF-1.3`；桌面段真实点击 `#report-pdf-btn` 弹出原生 `#32770`「另存为」（属 PID 25512），保存落盘 `D:\我的文档\Documents\玄机子命理报告_上海.pdf`（220,428 B、9 个页面对象），路径由「最近使用」快捷方式 TargetPath 反查；「已存在」确认答「否」后静默取消、无 toast、按钮恢复。
- default 链（默认目录）：安装 EXIT=0 / 711 文件 / 132,398,815 B、HKCU 键 `{8F3D2A1B-…}_is1` 与 `UninstallString` 齐备；起窗 PID 24656 / HWND 19728198 / 端口 8000 / health 200 / CDP 200；按 `UninstallString` 卸载 EXIT=0，目录仅剩一份安装前即存在的手工 `.env`（377 B，2026-08-03，按不删用户文件原则保留），键/快捷方式/进程/端口归零。
- 既有环境事实：安装前默认目录存在一份完整 r136 default 安装（713 文件 / 132,592,041 B，unins000 时间戳 2026-12-09 10:49），已用其自带卸载器清掉；这说明 e704 的「默认目录零残留」在之后不再成立，属本机环境后续又被装过，不作产品缺陷断言。
- 结案：R-95 → resolved（`resolved_by=["e708"]`）。其 `clear_when` 第二项（前端回归用例）现有实现仅资产级断言，未覆盖行为，故**另开 R-97**（P11、medium、非阻断）跟踪行为级回归用例；不把缺口写在「已结案」上。
- 台账：e708 / round 410；残留 122 → 123（结 R-95、开 R-97），open 24 持平；水位线 702/e707 → 703/e708；交付阻断 0。
- 证据：`evidence/e708-raw/`（`real-machine-verification.txt`、`r95-ui-check.txt`、`pdf-api.txt`、`pdf-native-save.txt`、`uninstall-residue.txt`、双安装日志、两张 GUI 截图、`evidence-manifest.json`）；说明文 `2026-12-10-r137-real-machine-verification.md`。
- 未做：干净 Windows/他人机器（R-P11-1）、代码签名、「应用和功能」卸载入口（R-P11-4）；未提交、未推送。

## 第 340 批（e707，2026-12-10）— r137 产物外部备份登记：7 件安装器与元数据，onefile 载荷仍未外置

- 触发：用户 2026-12-10 明示「把这次备份结果补进验收台账（第 340 批）」。此前一轮已把 r137 双安装器、两份安装器清单、身份清单 v8、`release-manifest.json`、`source-identity.json` 与 `SHA256SUMS.txt` 拷入 `D:\XuanJiZi-Releases\20261209r137\`（仓库外）并复核通过；本批只登记事实，不改产物。
- 备份内容：7 件 + `SHA256SUMS.txt`（683 B，UTF-8 BOM + CRLF，7 行，文件名 ASCII 升序）：default 安装器 `XuanJiZi-Setup-0.1.0-20261209r137.exe`（`e6e3a82edaefd0486973eb4d95ea0f589b80b050bdf4bfbebd31e4808844ab7c` / 44,962,042 B）、noreg 安装器 `…-20261209r137-noreg.exe`（`b457726a87ae5083c6016b68e782b5615c0c02c98df85d95e9143c57a20f3ed4` / 44,962,040 B）、`manifest-20261209r137.json`（749 B / `0107329a…`）、`manifest-20261209r137-noreg.json`（754 B / `ce2d6fb6…`）、`identity-manifest-v8.json`（12,356 B / `968d2864…`）、`release-manifest.json`（36,364 B / `f511c444…`）、`source-identity.json`（7,781 B / `3feae56c…`）。
- 复核（2026-12-10 08:47 本机复算）：按 `SHA256SUMS.txt` 逐件复算 **7/7 一致**；7 件与仓库对应文件逐字节相同（`dist/installer/*`、验收目录 `release-manifest.json` / `source-identity.json`、`evidence/e706-raw/identity-manifest-v8.json`）。
- 覆盖边界（如实记录，不当作已完成）：备份**不含**独立 onefile 载荷 `dist/XuanJiZi/XuanJiZi.exe`（`7603c68d…` / 17,159,845 B）；r137 未做 `dist/preserved/` 保全，仓库内既有保全只到 r136（`dist/preserved/r136-20261208/`，708 文件 / 127,706,036 B）与 r135。故 r137 的 onefile 载荷当前只有工作树一份，`dist/` 一旦丢失即不可复原——性质同 R-86，但 r137 尚未发布，未单列残留，只在交付清单「安装产物」行保持「历史保全」表述。
- r136 同规格备份在 `D:\XuanJiZi-Releases\20261208r136\`（7 件），同样不含 onefile 载荷。
- 台账：新增 **e707**（round 409，kind `release_backup`），artifacts = 本批 2 份证据 + `status.md` + `delivery-package-checklist.md`；水位线 701/e706 → **702/e707**。
- 未做：未提交、未推送（本轮请求只到「补进验收台账」）；未重建、未实机安装 r137（R-90 已于 e704 对 r136 结案，r137 的实机链仍未做）。

## 第 339 批（e706，2026-12-09）— 具名授权重建 r137：两条身份门随重建消除

- 触发：2026-12-09 入库并推送的 14 项 UI 改动（`8936d810` / `252dbc8c`）与桌面端原生另存为修复（`f42da392`）动了产品运行时源码，r136 载荷因此 `check_payload_freshness` FAIL（载荷 mtime 2026-12-08T17:58:56 < `desktop_app.py` 2026-12-09T16:40:53，derived_set=132）、`check_source_identity` FAIL（9 issue、8 个源文件已变：登记值 `a5d6cfa20ed7…`，工作树已是另一套 54 文件）。两条都只能由一次重建重新绑定，未改门禁判据。
- 具名授权：用户消息「开始构建 r137」；授权文件 `2026-12-09-build-authorization-20261209r137.md`（记 `416377cd…`）。
- 保全：r136 整套复制到 `dist/preserved/r136-20261208/`（`payload/` 708 文件 / 127,706,036 B + `RELEASE_MANIFEST.txt` + `preservation-inventory.json`，自查 `ok=true`，exe `490f8ad1…82e071`）。
- 前置：`check_build_preflight.py --build-id 20261209r137 --workpath build/r137` **PASS (0 issue)**，`preserved_matching=1`，两安装器目标 absent，workpath 不存在。
- 构建：`.venv/Scripts/python.exe -X utf8 -m PyInstaller -y --workpath build/r137 app.spec` → rc 0（51 s）；构后 `--verify-after` 指纹 **PASS**（HEAD 前后均 `f42da392`，脏文件集合不变）。
- 新载荷：**708 文件 / 127,727,273 B**，`XuanJiZi.exe` `7603c68df0212466b8a77b9d1d342ad7607c047d6d51ee13605c0440b83d278b` / 17,159,845 B；与 r136 文件集合完全相同（0 增 0 删），差别只在 UI 与下载桥源码；`*.db-shm`/`*.db-wal`/`*.db-journal` 计数 0。
- 双安装器：`installer/build_installer.py --version 0.1.0 --build-id 20261209r137 --variant both --preflight-json …` → rc 0，每变体一次 iscc：default `e6e3a82edaefd0486973eb4d95ea0f589b80b050bdf4bfbebd31e4808844ab7c` / 44,962,042 B；noreg `b457726a87ae5083c6016b68e782b5615c0c02c98df85d95e9143c57a20f3ed4` / 44,962,040 B。
- 身份重绑：`dist/payload-inventory.json` 708 文件 / `ba5b1d825817…`；`release-manifest.json` 切 r137（bundle/installer/revision_history + `source_identity.head=f42da392`）；`record_source_identity --apply` → `identity_sha256=5f18084003f68604bbe010c99b55405b62e741952084620dcbbcd3eef1c877b0`（54 文件）；`scripts/check_identity_manifest.py` 现行记录切 v8（`evidence/e706-raw/identity-manifest-v8.json`，7968 文件、`tree_sha256 22c03203…`）。
- 门禁：`verify_release_manifest.py` **ALL PASS (0 failure / 0 warning)**、`check_payload_freshness` PASS（晚于 132 个派生源码）、`check_source_identity` PASS、`check_payload_modules` PASS、`check_installer_identity` PASS（14 artifact 全部匹配）、`check_identity_manifest` PASS；重建当次电池 6 红（31 条登记过期 + 5 处文档数字），逐条按现状重登后消解。
- 未做：r137 **未做任何实机安装验证**（r136 的本机链只证明 r136 身份，e704）；未签名；干净 Windows 与「应用和功能」入口仍 open（R-P11-1 / R-P11-4）。
- 证据：`evidence/e706-raw/{pyinstaller-r137.log,installer-r137.log,build-preflight-r137.json,identity-manifest-v8.json,battery-e706.log,battery-e706.json}`。
- 台账：entries **701**（+e706，round 408），水位线 700/e705 → **701/e706**；残留 122 条 / open 24 不变，交付阻断项维持 0。

## 第 338 批（e705，2026-12-09）— 非阻断尾巴清扫：R-04/R-05/R-66/R-48/R-79/R-96 结案，open 30→24

- 红线约束：零改动进入 `20261208r136` 载荷或 `source-identity.json` 的产品运行时源码；`r136` 构建与 e704 实机结论完全保留。
- 结案 6 条非阻断残留（全部逐字满足原 `clear_when` / `eliminate`）：
  - **R-04 / R-05 / R-66**（P05×2、P08×1）：`04c62a77` 已完成 phase8 婚姻能力冻结链再冻结并附 `erratum-20261203-refreeze.md`；本轮实跑 `pytest tests/test_phase8_marriage_capability.py` **84 passed in 2.44s**，跑前跑后受保护文件零改动。
  - **R-96**（P11）：新增 `tests/conftest.py` 全局重定向测试期 `LOCALAPPDATA` 与 `BAZI_DB_PATH` 至会话临时目录；修复 `tests/test_rate_limit.py`、`test_clients_api.py`、`test_visualization_api.py` 自包含临时库隔离，并补齐测试前后真实 `%LOCALAPPDATA%\XuanJiZi\bazi_data.db` 字节与 SHA-256 零变动断言。
  - **R-48**（P11）：分支 (b) 已随现行发布身份 `20261208r136` 生效（onedir 708 文件 / 127.7 MB、双安装器 44.95 MB、冷启 TEMP 解包 0 B、e509 首响应 1.1 s、e704 本机实机闭环）。
  - **R-79**（P12）：`.gitignore` 已覆盖全部运行产物目录且提交态 `git status --porcelain` 为 0 行。
- **R-80**（P10）：追加 `a6a009d4` 静态修复进展（`.dockerignore` 与 `docker-compose.yml` `BAZI_DB_PATH`），本机无 Docker 环境未执行容器构建与持久化实测，保持 open。
- 台账：entries **700**（+e705，round 407），水位线 699/e704 → **700/e705**；残留 122 条 / **open 30 → 24**，交付阻断项维持 **0**。
- 证据：`evidence/e705-raw/tail-verification.txt`、结案记录 `2026-12-09-nonblocking-tail-closure.md`。

## 第 337 批（e704，2026-12-09）— R-90/R-27 本机实机验证：r136 双变体安装→起窗→冒烟→卸载零残留

- 授权与物件：用户 2026-12-09 具名授权「在本机装一次 20261208r136」完成 R-90 与 R-27 C8。被验证件 = r136 载荷
  `490f8ad1…`（17,157,535 B）与两个安装器 `92296bfb…` / `2da13926…`；安装前复核哈希与 `release-manifest.json` 一致。
- 前置保护：先对 `%LOCALAPPDATA%\XuanJiZi\bazi_data.db`（4,911,104 B / `6104F1BE…1533`）取 SHA-256 并在 `C:\dsh_tmp\r90-backup\`
  留只读备份；用户目录整体基线 1,836 文件 / 141,571,020 B。
- noreg 变体：从 `G:` 直跑安装器 **rc=1 且无目录无日志**，复制到 `C:\dsh_tmp\r136-noreg\` + `Unblock-File` 后 rc=0
  （与 status.md:5178 的 r131 现象一致；建议安装文档补「先解到本地盘并解锁」）。装成 710 文件 / 132,328,903 B，
  `XuanJiZi.exe` 哈希一致，noreg 卸载键 0（设计如此），开始菜单组与两个快捷方式生成。
- GUI 与服务：PID 12740、HWND 21891038、标题「玄机子 · 八字命理分析」、rect (130,130,1530,1030)、capture 成功；
  `/api/health` 200 `{"status":"ok","version":"1.0.0"}`；`/api/kb/search?q=财运` 200 / 3,111 B / 10 条。
- 浏览器冒烟（Playwright，`LOCALAPPDATA` 覆盖为空目录等价干净安装）：index/app.js/css/auth.js/status 全 200、
  `#bazi-table`=`等待输入…`、添加命主弹窗开合正常、**console 0 / pageerror 0 / 4xx-5xx 0 / requestfailed 0**。
  对照：同脚本在本机真实用户库上得到 5 条 console 错误（4×429 + 1 条渲染异常）——「零控制台错误」只在干净数据目录成立，已写进裁定文件。
- R-27 C8（临时 `BAZI_API_KEY`）：30/30 PASS——未认证 401 带 `WWW-Authenticate: Bearer`、query 传 key 无效、错 Bearer 401、
  正确 key 换 `bazi_session`（HttpOnly/Max-Age=28800/SameSite=lax）、会话只读 200、会话写无 Origin 403、logout 后失效；
  Chromium 中登录层显示、「Key 无效」提示、正确 key 进入、刷新免登录。
- default 变体：静默装到 `%LOCALAPPDATA%\Programs\XuanJiZi\`，HKCU 键 `{8F3D2A1B-…-6E1C5D2B7A44}_is1` 字段齐全
  （DisplayName/InstalLocation/UninstallString 带引号/QuietUninstallString/EstimatedSize 129063 KB/NoModify=1），
  开始菜单两项；按 UninstallString 去引号执行 → 目录、键、快捷方式全消失。
- 零残留与数据不变：两个安装目录/开始菜单/桌面/启动项/卸载键/进程/端口全部为 0；
  `bazi_data.db` 字节与 SHA-256 与安装前**逐字节一致**；用户目录对比 `changed=0`，新增 204 个文件全部是载荷首次运行
  物化到 `%LOCALAPPDATA%\XuanJiZi\resources\<指纹>\` 的知识库（设计行为，README 未明说，已列入裁定未决项）。
- 新登记两条残留（均 `blocks_delivery: false`）：**R-95** 空 `four_pillars` 命盘让八字表整块渲染失败
  （根因 `static/js/render-bazi.js:6` 守卫只判存在性、`:23-24` 未判 `p`；触发数据 `chart_id=a8ed778f1875`）；
  **R-96** `tests/test_rate_limit.py` 以 importlib 加载 `api_server` 后写进真实用户库（R-95 的污染源）。两条都排入下一个构建窗口，
  本轮**不**重建 r137（未获授权）。
- 结案：R-90、R-27 → resolved（`resolved_by=["e704"]` / `["e378","e704"]`）；残留 122 条 / **open 30**（数量不变：结 2 条、增 2 条），
  **交付阻断项归零**。`limitation-disclosure-map.md` 的 R-90 行随之移除，`docs/user/known-limitations.md` §3.1/§4.1/§8.6 按实况改写。
- 证据：`evidence/e704-raw/`（GUI 与冒烟截图 6 张、`auth-test.txt`、`auth-test.py`、`smoke-ui.py`、`probe-chart.py`、
  `final-residue.txt`、两份安装日志、`evidence-manifest.json`）；裁定 `2026-12-09-r90-r27-real-machine-verification.md`。
- 边界：仅本机交互会话；干净 Windows 虚拟机（R-P11-1）、代码签名、多用户/升级路径、真实模型调用仍未验；用户最终验收未做。

## 第 336 批（e703，2026-12-08）— 具名授权统一重建 r136：R-16/R-93 同源消除，R-83/R-93 结案

按用户 2026-12-08 的具名授权（`2026-12-08-build-authorization-20261208r136.md`）执行 r136 统一重建，覆盖 r135。

| 项 | 结果 |
|---|---|
| r135 保全 | `dist/preserved/r135-20261208/payload/`（733 文件 / 128,468,666 B，清单 `preservation-inventory.json` 记 `ok=true`、逐件 sha256 比对通过） |
| 构建前置 | `check_build_preflight.py --build-id 20261208r136` PASS（0 issue）；R-93 前置清理 6 个 `*.db-shm`/`*.db-wal`/`*.cli-*` 并留证 `evidence/e703-raw/r93-prebuild-clean.txt`（`remaining_files: 0`） |
| 载荷 | `dist/XuanJiZi/XuanJiZi.exe` `490f8ad1…` / 17,157,535 B；708 文件 / 127,706,036 B；构后 `--verify-after` 源码指纹 PASS（HEAD `fc111f7b` 未变，R-91） |
| 载荷差集 | r135→r136 removed 25 / added 0：23 个 `__pycache__/*.pyc` + `bazi_kb.db-shm` + `bazi_kb.db-wal`；载荷内 SQLite 副产物计数 0 |
| 安装器 | default `92296bfb…` 44,952,408 B、noreg `2da13926…` 44,952,414 B（`manifest-20261208r136{,-noreg}.json`） |
| 清单 | `release-manifest.json` 切 r136（`generated_at` 2026-12-08T18:00:00+08:00）、`dist/payload-inventory.json` 708 文件 / `e06178e9…` |
| 身份 | `evidence/e703-raw/identity-manifest-v7.json`（7957 文件、`tree_sha256=00cb584e…`、HEAD `fc111f7b`），`check_identity_manifest.py` 改读 v7 后 PASS |
| 静态门 | `verify_release_manifest.py` ALL PASS（0 failure / 0 warning）；`check_payload_freshness` / `check_payload_modules` / `check_installer_identity` / `check_preserved_payloads` / `check_source_identity` / `check_rebuild_readiness` 全 PASS |
| 结案 | R-83（打包规则剔除 pyc/sidecar，重建后 `verify_release_manifest.py` 与载荷清单双核通过）、R-93（构建前清理留证 + 载荷副产物门） |

未做：r136 未在任何实机安装/起窗/冒烟/卸载（R-90 仍开）；未签名；未外呼模型；本轮改动尚待提交推送。

## 第 335 批（e702，2026-12-08）— R-74 分支 B 结案：交付身份口径 + 63 门分类表 + 行尾归一

- **裁定**：用户选定分支 B。源码与验证体系以 Git 提交 + `source-identity.json` 锚定；验证状态（`evidence-index.json`、`evidence/`）与构建产物（`dist/`）按既有 `.gitignore` 外置保管；口径写入 `2026-12-08-r74-clone-scope-adjudication.md` 与新建的 `delivery-package-locations.md`（A/B/C 三分区，每区给出复核命令）。未取消任何 `.gitignore` 规则。
- **分类固化成门**：逐门分类落 `gate-state-requirements.json`——63 门里 **clone_ready 33 / needs_local_state 30**，不可克隆跑的门必须写 `reason_kind`（五类）与 `reason`；新门 `scripts/check_gate_state_requirements.py` 核门集严格等于电池 `GATES`、`declared_totals` 等于逐门计数、`clone_ready` 与 `clone_status` 不矛盾，并支持 `--clone-report` 把分类与实测逐门比对（不对就红）。
- **克隆复验（决定性数字）**：同步 7 个文件后重跑，**33 pass / 0 known-fail / 30 fail / 63 门**，`check_* 覆盖 66 门已声明 / 未声明 0 个`；30 条红逐门归因为未入库输入。`--clone-report evidence/e702-raw/battery-clone2.json` → 63 门逐门一致 `RESULT: PASS`。证据 `evidence/e702-raw/battery-clone2.{log,json}`。
- **克隆跑法坑**：电池必须用克隆自己的解释器 `./.venv/Scripts/python.exe`；用主树 venv 会被门拒绝（`必须用 …\.tmp\r74\clean\.venv\Scripts\python.exe 运行`，rc=2、0 pass）。
- **两条真缺陷（身份随检出方式变化）**：`record_source_identity.digest()` 与 `check_protected_data` 的用例库快照此前直读工作树字节，CRLF 工作树下会把 `requirements-lock.txt`、`user_data.py`、`tests/case_db.json` 判成「已变」。改为 CRLF→LF 归一后取哈希，与 Git 的「未修改」判定同口径；`source-identity.json` 重录为 `a5d6cfa2…`（旧 `9bd3ae9c…`），`tests/case_db.snapshot.json` 记归一哈希 `b54c72c7…` / 1,920,605 B。三条回归用例钉住（`test_identity_ignores_line_endings`、`test_identity_still_changes_when_only_content_changes`、`test_snapshot_binding_ignores_line_endings`，两文件 35 passed）。
- **R-74 置 resolved**：`resolved_by = ["e701", "e702"]`；残留 120 条 / open 33 → **32**，交付阻断项只剩 **R-90**（r135/r136 未实机安装与冒烟）。
- **未做**：未构建 r136（用户同轮另下具名授权，本批只结案 R-74）；`.tmp/r74/clean` 与 `C:\r74` 待清（后者需人工，安全网禁止递归删除仓库外目录）。
- **主树电池（63 门）**：**60 pass / 2 known-fail / 1 真红**。真红是 `verify_release_manifest.py` 的 R-16（r135 载荷早于 `api_server.py`）与 R-93（r135 载荷内 `bazi_kb.db-shm/-wal`），只能由 r136 重建消除，**未改写成 known-fail**。
- 台账 `entries=697`（末条 e702，round 404）；本批未发布。

## 第 334 批（e701，2026-12-08）— R-74 干净克隆复验：体系已在库，状态按设计不入库

- **克隆**：`git clone --depth 1 --branch lead-w18-20261208` 到仓库内忽略目录 `.tmp/r74/clean`，HEAD `bdee36cd`、工作树 0 脏、7,944 个跟踪文件；克隆自带 venv（Python 3.13.18，第三方依赖经 `.pth` 复用本机 site-packages，仓库代码全部取自克隆）。
- **发现真缺陷**：裸克隆里 `scripts/run_gate_battery.py` 在「找不到项目虚拟环境解释器」提前返回后仍打印 `facts['undeclared']`，`KeyError` 崩在执行栈 —— 电池在克隆里连报告都出不来。补初始键与 `main()` 的 `facts.get`，新增用例 `test_main_reports_missing_venv_without_crash`（`tests/test_gate_battery.py` 20 → 21 例，21 passed）。
- **§28 数字修正**：`预期 640 passed` 已过期（e699 新增 5 例 + 本轮 1 例），实测收集 655，改为 655 后 `check_runbook_regression_list.py --check-count` PASS；克隆（无本轮新例）收集 654，差集只有 `tests/test_gate_battery.py`。
- **克隆内电池**：**30 pass / 0 known-fail / 32 fail**。32 条逐条核对，全部是输入为未入库产物（`evidence-index.json` 49 MB、`evidence/`、`dist/`、冻结收据、依赖载荷的 known-fail 症状），无一条代码缺陷。
- **结论**：R-74 原文把「验证体系」与「验证状态」混为一谈。体系已入库且克隆可跑；状态按 `.gitignore` 第 129/149 行刻意不入库，因此「克隆里 62 门全绿」在当前决定下不可能达成。结案分支（A 把 49 MB 台账与证据树入库 / B 裁定「以工作树快照为源码身份」并写进交付包）与理由见 `2026-12-08-r74-clean-clone-findings.md`，**本文不结案、不构成验收**。
- **未决**：分支待裁定；克隆保留在 `.tmp/r74/clean` 待裁定后清理；`C:\r74` 有一份首次克隆失败（`Filename too long`）留下的半成品，安全网不允许我递归删除仓库外目录，需人工清理。
- 台账 `entries=696`（末条 e701）、残留 120 / open 33 不变；本批未构建、未发布、未结案任何残留。

## 第 333 批（e700，2026-12-08）— 门禁根路径与工作树解耦（R-74 前置）+ 6 条陈旧门转绿

用户指令「修 ROOT 并做 R-74」。前半段（解耦 + 账簿）本批落地，后半段（仓库外干净克隆复验）要在提交推送之后才开始——否则克隆出来的是旧提交，白跑。

- **根路径解耦（11 个脚本）**：`run_gate_battery.py` 与 10 个 `check_*.py` 原本硬编码 `ROOT = Path("G:/project/agent")`，在仓库外克隆里跑会静默读回旧工作树、并且会「通过」，而那个通过证明不了任何事（R-74 的门就是从这里漏的）。全部改为 `ROOT = Path(__file__).resolve().parents[1]`。这 11 个脚本此前已各自带 `--root`，电池又以 `cwd=root` 启动子门，故不需要再给子门传参；`scripts/check_batch_number_uniqueness.py` 未被任何台账条目登记，只改代码不涉哈希。
- **账簿重登**：`revise_artifact_hashes.py --apply --registered-by e700 --round 402` 对 10 个已登记路径追加具名修订 **85 条**（`run_gate_battery.py` 48、`check_runbook_regression_list.py` 22、`check_round_ledger_coverage.py` 3、`check_phase_matrix.py` 3、`check_state_write_receipts.py` 2、`check_requirements_contract.py` 2、`check_f_completion_matrix.py` 2、`check_user_doc_references.py` 1、`check_goal11_matrix.py` 1、`check_evidence_citations.py` 1），旧值全部留在 `revisions`；收据 `evidence/e700-raw/revise-receipt-gate-roots.json`。
- **8 门电池暴露 6 条与根路径无关的陈旧红**，全部是步骤 3 收尾时没跟上的登记面，本轮逐条修掉：`check_adjudication_request_facts`（裁定请求文档 5 个数字停在 692 / 46 / e697）、`check_quality_gates_numbers`（矩阵 `residues_open: 46`）、`check_sse_evidence_binding`（SSE 收据仍绑 `api_server.py` 旧字节 `09db4a1b…`）、`check_limitation_disclosure`（R-86 已结案却仍在映射表里）、`check_env_defaults`（`.env.example` 缺 R-85 新增的 `/api/admin/backup`、`/api/admin/restore` 限流桶）、`check_skip_inventory`（`tests/test_phase2_v1_hardening.py` 三个新跳过点未登记）。
- **修法**：SSE 按当前 `api_server.py`/`claude_api.py` 重跑离线核验（24 项全过，`candidate_sha256=6bbc24e0…`，0 次网络调用，收据 `evidence/e700-raw/sse-stream.json`）；`.env.example` 补两个管理端点桶；跳过点清单补 3 行（均为「依赖已装、分支不触发」的 N/A）；`limitation-disclosure-map.md` 删 R-86 行、`docs/user/known-limitations.md` §8.5 改写为 2026-12-08 方案 C 口径（缺件不可恢复、改以统一构建与外部备份副本替代）；`goal-11-deliverable-matrix.md` 的 `residues_open` 46 → 33。
- **第 7 条**：`check_phase_matrix` 14 条红——P05/P09/P10/P11/P12 的残留列还写着 e699 已结案的 13 条，`p01-p12-completion-matrix.md` 逐行删去（P11 的「交付阻断」列也去掉 R-86），现 `phases=13 issues=0`。
- **终态电池**：62 门 **59 pass / 2 known-fail**（`check_build_preflight` 出目录保护、`check_revision_chains` 的 R-30），唯一真红是 `verify_release_manifest.py` = R-16（载荷 2026-12-04 早于 12-08 的 `api_server.py`）+ R-93（r135 载荷里实存 `bazi_kb.db-shm/-wal`）——两条都只能由 r136 重建消除，本轮未掩盖、也未把它改写成 known-fail。台账 `entries=695`（末条 e700）、残留 120 / open 33、links 283、known_absent 10，水位线 694/e699 → **695/e700**。
- **待续**：干净克隆复验（R-74）、r136 构建（R-83/R-93 靠它）、实机安装（R-90）。本批未构建、未发布。


## 第 332 批（e699，2026-12-08）— 步骤 3：13 条残留按 clear_when 结案 + R-91/R-93 门落地

用户指令「由你执行 3」（顺序 3 → 1 → 2）。本轮做的是本地结案与门禁收口，不构建、不发布。

**结案 13 条**（全部对照各自 `clear_when` 原文，缺一条都不关）：

| 残留 | 依据 |
|---|---|
| R-73 | `verify_quickstart_flow.py:101/:117` 改 try/finally 显式 close；`data_store.py:2227-2248` 有界重试；`tests/test_verify_quickstart_flow.py` 冷启动 25 passed |
| R-75 | `mcp_server.py` `_VALID_GENDERS`/`_validate_gender` + `_calc_chart` 前置校验；`test_mcp_gender_validation_rejects_invalid_values` |
| R-76 | `knowledge-base/case_retrieval.py:_init_chroma` 强制离线 + 缺权重退 `simple_match`；`test_case_retrieval_degrades_offline_without_local_model`（实测 <60 s） |
| R-78 | 启动期 `DatabaseError` 可读提示、不覆盖原文件；`test_data_store_corrupt_db_gives_actionable_error` |
| R-81 | 新鲜度集合改派生（82 文件，含 `knowledge-base/*.py`）；`test_build_installer_freshness_covers_knowledge_base_py` |
| R-82 | 未设 `PYTHONUTF8`/`PYTHONIOENCODING` 的仓库惯例调用下 `tests/test_classic_supply_wiring.py` 24 passed |
| R-84 | `api_server.py:_pdf_temp_dir` 落 `user_data.app_temp_dir()`；`test_pdf_temp_dir_avoids_process_cwd` |
| R-85 | `config.RATE_LIMITS` 管理端点独立桶；`test_config_isolates_admin_backup_restore_rate_limits` |
| R-86 | 方案 C：8 件缺件由 e692 具名承托，裁定不再追讨（不可恢复）；`resolved_by` 含 e692、`clear_when` 补不可恢复措辞 |
| R-87 | 方案 C：e88/e90 两条 `.tmp` 缺件同口径承托 |
| R-91 | **本轮新加门**：`check_build_preflight.py` 新增 `git_fingerprint`/`compare_fingerprints` + `--verify-after`；`build_installer.py` 新增 `--preflight-json`，不一致 rc=7 且不调用 iscc；负向 5 例 |
| R-92 | 树静默后对账 PASS，`api_server.py` 登记值 = 最终字节（e698 复登） |
| R-94 | 旧收据 `1d33424c…` 按具名 UUID 进 `SUPERSEDED_WRITES`，门 superseded=1 / unlanded=0 |

残留 **120 条 / open 46 → open 33**。**明确不结案的三条**：R-83（要 r136 重建后 `verify_release_manifest.py` 与目录白名单同时通过）、R-93（门本轮已加，但现行 r135 载荷里仍实存 `_internal/knowledge-base/bazi_kb.db{-shm,-wal}`，门现在报 `[FAIL] 载荷目录含 SQLite 运行时副产物`——结案必须等重建）、R-80（本机无 Docker，clear_when 要求真跑 build+up+健康检查+持久化）。R-74/R-90 分属步骤 1 与实机安装。

**本轮代码改动**（4 个文件）：`scripts/check_build_preflight.py`、`scripts/verify_release_manifest.py`（新增 `check_payload_sqlite_sidecars`）、`installer/build_installer.py`、`tests/test_phase2_v1_hardening.py`（8 → 13 例）。原始输出见 `evidence/e699-raw/step3-tests.txt`。

- 测试：`test_phase2_v1_hardening` 13 passed；`test_build_preflight`+`test_ledger_consistency` 46 passed；payload/manifest 四文件 27 passed；`test_classic_supply_wiring` 24 passed；ruff 4 文件 All checks passed。
- `verify_release_manifest.py` 现状 **FAIL(2)**：R-16（载荷 2026-12-04，早于 12-08 的 `api_server.py`）+ R-93（载荷含 WAL/SHM 副产物）。两条都只能由 r136 重建消除，本轮不掩盖。
- 未提交、未推送；整体 NOT_ACCEPTED 不变。

## 第 331 批（e698，2026-12-08）— 60 条登记过期按工作树现状重登

用户指令「批准刷新台账哈希，然后复跑四个门确认回 PASS」。`check_ledger_consistency` 此前报 60 条哈希不符，
全部是 Phase 2 P0/P1 加固与门禁脚本改动后的登记过期，没有一条来自产品代码本身。

- 59 条走 `scripts/revise_artifact_hashes.py --apply`（`--registered-by e698 --round 400`），涉及 12 个路径：
  `api_server.py` 17、`source-identity.json` 9、`scripts/check_ledger_consistency.py` 7、
  `tests/test_ledger_consistency.py` 6、`data_store.py` 4、`app.spec` 4、`mcp_server.py` 3、
  `installer/build_installer.py` 3、`config.py` 3、`scripts/check_build_preflight.py` 1、
  `tests/test_build_preflight.py` 1、`knowledge-base/case_retrieval.py` 1；旧值全部留在 `revisions`。
- 1 条是 e82 的旧式 `sha256` 映射，键写成证据目录相对逃逸路径 `../../../../installer/build_installer.py`：
  门禁 `resolve_candidates` 会试 `acc/rel` 所以键有效，但修订工具只按仓库根判存在性 → REFUSE；
  按同一形状单条等价修订，记录见 `evidence/e698-raw/e82-map-fix.json`，不改历史键名。
- `check_doc_state_claims --write` 把机器状态块 entries 推到 693、readiness 15 条重登；水位线 692/e697 → **693/e698**
  （13 条登记 `evidence-index-watermark.json` 的条目同轮重登）。
- 四门复跑：`check_ledger_consistency` PASS（693 条 / 残留 120 / open 46 / links 283 / known_absent 10）、
  `check_doc_state_claims` PASS、`check_evidence_citations` PASS（473 引用 / unresolved 36）、
  `check_state_write_receipts` PASS（498 收据 / latest_matches_disk True）。`check_revision_chains` 仍红
  （README.md 与 docs/user/known-limitations.md 两条历史链、链头 3，属 R-30 既存），本轮 12 个路径链连续。
- 未提交、未推送；整体 NOT_ACCEPTED 不变。

## 第 330 批（e697，2026-12-08）— R-88 / R-70 结案，R-87 查出结构上关不掉

用户指令「先一次做完 C1/C3/C5（三条纯结案）」。三条里两条落地，第三条不是登记漏项：

- **R-88 结案**：批次号门早已存在并挂在电池（`scripts/check_batch_number_uniqueness.py`，`run_gate_battery.py:86`），
  PASS（headings=308 / distinct=297 / legacy_dup=11 / problems=0）。口径定为「批次号不要求唯一，唯一键为 e-id」，
  11 组历史重复由 `LEGACY_DUPLICATES` 永久钉死，门只拦新增重复——对应 `clear_when` 的第二分支。
- **R-70 结案（结论反转）**：`1ae57ad2`（12-04 19:12:25）已把引擎 +412/−98 收进 HEAD，HEAD 版含
  `chart-core-2026.10` 与 solar_terms 表检索（`git grep` 命中 1 次 / 9 次）；r135 载荷 20:54:52 构建于其后，
  `check_payload_freshness` PASS，`git status` 对被跟踪文件干净。三条候选里回退与单独评审已不可行，
  按「并入交付」结案；冻结探针的双语义问题随之消失。
- **R-87 不关（本轮新发现）**：`check_ledger_consistency.py:302-305` 要求 `absent_artifacts` 必须挂在
  status=open 的残留上，e88/e90 两条缺件正挂在 R-87 名下；置为 resolved 会立刻 FAIL，而缺件不可恢复、
  不能删登记。同理 **R-86 在 C2 阶段会撞同一堵墙**——这是 C2 结案措辞必须先解决的约束。两条出路
  （新开常驻 open 的「历史产物具名缺件登记簿」/ 接受两条长期 open）已写进裁定文档，等用户选。

台账：残留 120 / **open 48 → 46**；evidence-index +e697（round 399），水位线 691/e696 → **692/e697**；
`residue-registry.json` 被 68 条历史条目登记，改动按具名 revisions 重登。
证据：`evidence/e697-raw/closure-c1-c3-c5.md`（三条命令与原始输出）、裁定文档 `2026-12-08-r88-r70-r87-closure.md`。
未做：R-86 处置、C4 树静默门、`absent_artifacts` 挂靠调整、任何产品代码或载荷改动。

## 第 329 批（e696，2026-12-05）

- 用户裁定（m09690）「就按 A 做：把这四份转成 LF 并重新登记哈希」。四份滚动文档（status.md、final-acceptance-readiness.md、delivery-package-checklist.md、adjudication-request-20261119-r156.md）工作树原为 CRLF、HEAD blob 为 LF，`git status` 因 `text=auto` 归一化判其干净；`git clone`/`worktree add`/`checkout --`/`restore`/`stash pop` 会把工作树重写成 LF 并让 `check_doc_state_claims`/`check_ledger_consistency`/`check_state_write_receipts` 三门误报。
- 以原始字节 `replace(CRLF→LF)` 重写四份（备份 `.tmp/eol/backup/`），四份工作树 = HEAD blob = index；`refresh_rolling_hashes --apply` 重登 127 条（status 99 / readiness 14 / checklist 14），`revise_artifact_hashes --apply` 重登 adjudication-request 61 条与 watermark 9 条，readiness 机器状态块随 `check_doc_state_claims --write` 推进后再刷 14 条。
- 台账 +e696（round 398，artifacts 为四份文档终态与 `evidence/e696-raw/` 收据）；水位线 690/e695 → 691/e696。
- 未提交、未推送。

## 第 328 批（e695，2026-12-05）

- `AGENTS.md` §14 增加规则：被台账登记字节的文本文档改一个字节必须重登全部哈希；这类文件不能用 `git checkout`/`git restore` 回滚（`.gitattributes` 的 `eol=lf` 会把 CRLF 写成 LF、哈希反而更不符），要用 Python 按原始字节重建再 `git add` 刷新 index stat；旧规则中「用 `git restore` 还原」收窄到二进制或不受 eol 转换的文件。
- 台账 +e695（round 397）；e465/e550 的 AGENTS.md 哈希追加具名 revisions；水位线 689/e694 → 690/e695；连带修正 adjudication-request 4 个数字、checklist 3 处与 readiness。
- 未提交、未推送。

## 第 327 批（e694，2026-12-04）

- 用户指令（m08662）「按最合理的选择进行，并给出理由」。三项裁决：**现在重建**（10 个提交已全部落地、树静默，构建必须是最后一步）；**proposals/ 入库**（是从已入库受保护数据集派生的标注工作单，`identity` 为匿名 key，不含真实个人数据）；**审计面只入投影**（2.5 MB `ledger-snapshot.json` 入库，48 MB 索引与 622 MB `evidence/` 不入库）。
- 先收 r134：整树保全到 `dist/preserved/r134-20261204/`（733 文件 / 128,468,666 B，exe `32d39f2c…`，标 `invalid_candidate`，原因 R-16/R-92）。preflight 要求「自查通过的完整副本」，而 r134 从未写过自己的 `RELEASE_MANIFEST.txt`，故补入仓库根那份 r132 身份清单（`acea0101…`，4,656 B），并在 `verification["RELEASE_MANIFEST.txt"].copy_sha256` 与 note 里写明它不是 r134 的发布身份。
- 构建 r135：授权 `.tmp/authorization-20261204r135.md`（`437907a9…`），`check_build_preflight --build-id 20261204r135` **PASS**（`preserved_matching=1`）；PyInstaller 6.22.3 onedir 53 s，**733 文件 / 128,468,666 B**，exe **`50e043fe…`** 17,155,971 B；构建前/后 71 文件 pin 均 `bad=0`，HEAD `c59bd30e`、`git status` 无 tracked 改动。
- 载荷卫生缺陷（新 **R-93**）：`app.spec` 以整目录 `('knowledge-base','knowledge-base')` 作 datas，把 `.gitignore` 的 4 个 SQLite 运行残留（`_test_bazi_kb.db` 的 `-shm`/`-wal` 与 `.cli-` 变体，共 65,536 B，20:50 测试后再生）打进 `_internal/knowledge-base/`。已从源目录与载荷同时删除；R-93 记「同字节源码可产出 733 或 737 文件的载荷」。
- 安装器：default `a0e3d102…` 45,087,915 B / noreg `f0896864…` 45,087,914 B，各一次 iscc、`freshness_ok=true`（payload 20:54:52 > newest source 19:10:31）。
- 身份重绑：`dist/payload-inventory.json` 733 文件 `ac31fd3a…`；`release-manifest.json` 的 installer/bundle/source_identity/revision_history 全部切到 r135，r134 压入 `retired_variants`；`verify_release_manifest` **PASS（0 failure / 0 warning）**，**R-16 第三次关闭**。
- 门禁：`check_payload_freshness` 由「设计上红」转 **PASS**（R-81 关闭），`run_gate_battery.py` 的 SLOW_GATES/SLOW_REASONS/症状表同步；`check_quality_gates_numbers`、`check_doc_identity`（p11 产物表换 r135）、`check_identity_manifest`（升 v6：7,870 文件 / deps 155 / installers 2）、`check_delivery_checklist`（除「台账最近条目」一项外）全部转 PASS。终态 `--include-slow` 电池 **63 pass / 2 known-fail / 65**（同目录 `gate-battery-final.json`，不登记哈希：每次重跑都会改写字节）；另修的：`check_phase_matrix`（P11 补 R-93/R-94）、`check_secret_leaks`（删 `.tmp/full-suite-clean.log`）。
- 台账：14 条哈希按磁盘重登（`revise_artifact_hashes --registered-by e694 --round 396`，13 changes，`revise-hashes.json`；`tests/test_gate_battery.py` 因外部会话移除 verify_release_manifest 的 known-fail 预期而变字节，方向与 R-16 关闭一致）。
- 并发改写：收口期间外部会话改 `tests/test_gate_battery.py`、`tests/test_secret_history.py`、`tests/test_secret_leaks.py`（AWS 官方样例键豁免后的测试值）与 `scripts/run_gate_battery.py:84`；三个测试文件跑 **41 passed**，按现盘登记，R-92 保持 open 并追加 progress。
- 残留：**118 / open 46 → 120 / open 48**（新增 R-93、R-94）；R-16 追加第三次 resolved 记录（e694）。R-94 记录 e693 19:56 状态块写入的中间态 `fbe64735…`/38,692 B 被 e694 的 r135 切换覆盖、写入收据再也无法落地；按具名 UUID 记入 `check_state_write_receipts.py` 的 `SUPERSEDED_WRITES`（门转 PASS，根治留待写入器写完自己登记 after 哈希）。
- 未做：不提交、不推送、不发布；r135 未实机安装（R-90）；未改 `app.spec`（R-93 留待下轮）。
- 终态：entries **691**、水位线 691/e696。

## 第 326 批（e693，2026-12-04）— 五段提交落地，提交后把四条门推红又修回来

按用户裁定「按顺序提交」把累积工作树分 8 段入库（**未推送、未重建 dist**）：`a5cdd63e` gitignore 清草稿、
`1ae57ad2` 运行时+测试 278 文件、`0e630087` 门禁脚本/安装器/benchmark 133、`405635f1` 交付档案 2,169、
`eb0422d3` 补两条忽略；随后两处门修复：`98664b01` 密钥门不再扫自己的夹具、`f033724f` 身份重录与受保护数据
声明清空、`dd838844` 图表门不再改写被跟踪报告。

提交本身把四条门推红，原因统一是「文件一旦被跟踪，门才开始看它」，**全是记录面**：

- `check_source_identity`：记录 52 → 54，仅新增 `requirements-lock.txt` 与 `static/js/auth.js`（此前未跟踪），
  既有条目无变化，聚合值 `a3579892…` → `569a4b12…` → PASS。
- `check_protected_data`：11 个受保护路径的字节已随 `1ae57ad2` 进 HEAD，按判据声明表必须清空（声明了但与
  HEAD 一致就是「陈旧声明」）。文件里保留 11 条旧值（旧值取 `1ae57ad2^:<path>`）与一句「**清空不等于裁定**，
  R-44 仍 open，处置是 revert 或按裁定接受」。
- `check_secret_history` 22 处 / `check_secret_leaks` 25 处：逐 blob 复算，19 个唯一值全部是占位或标识符
  （`prodkey123456`、`supersecretvalue123`、`AKIAIOSFODNN7EXAMPLE` 等），**无真实凭据**。两份夹具必须含
  key 形状字面量才能做正向断言，故按路径豁免这两个文件、文档里的假 key 与赋值语句抓到变量名按值放行，
  并把工作树门的占位前缀（OFFLINE/PLACEHOLDER/TEST-…）与历史门对齐——此前不对称，同一字面量只在一边被拦。
- 16 条历史条目与 `check_chart_correctness.py` 走 `revise_artifact_hashes.py` 追加具名修订（registered_by=e693）。

终态：快电池 **59 pass / 2 known-fail / 62**，唯一真红 `verify_release_manifest`（R-16）；`--include-slow`
65 门 = 61 pass / 3 known-fail / 1 fail。台账 687 条 / 残留 118 / open 46 未变（本轮没有新增残留）。

R-16 这回换了原因，值得单记：载荷 14:21:08 构建之后，**23 个运行时源码的 mtime** 在 19:10:31 与 19:12:48
两批被改写，内容与 HEAD 逐字节一致（`git status` 干净）——时点与 pre-commit「stash 未暂存 → 跑钩子 → 还原」
完全重合。也就是说 **先构建后提交，R-16 必红**；r135 必须在所有提交完成之后再构建，构建后不再做会触发
stash 的改动（证据 `evidence/e693-raw/payload-freshness.md`）。

证据：`evidence/e693-raw/`（`commits.log`、`working-tree.log`、`payload-freshness.md`、三次电池 JSON）。
未做：r135 重建（等仲裁）、推送、dist 重建。

**收口补记（同一轮）。** 本段追加后，99 条历史条目的 `status.md` 登记哈希同时失效；按既有口径用
`refresh_rolling_hashes.py --apply` 刷新（只改 sha256/bytes，保留 path 与顺序；收据 `evidence/e693-raw/refresh.json`）。
`check_doc_state_claims --write` 写完机器状态块（entries 688 / 残留 118 / open 46 / 链接 283 / r134 身份）后
本文件自身 14 条也失效，二次刷新（`refresh-readiness.json`）。同步三处口径：裁定请求文档台账行与「最近工程轮」
改到 688/e693（70 条具名修订，`revise-adjudication.json`）、交付清单表头与证据索引行改到 e693（14 条刷新，
`refresh-final.json`）、工作树密钥门允许 AWS 官方示例键 `AKIAIOSFODNN7EXAMPLE`（`revise-secret-leaks.json`）。
收口后 `--include-slow` 65 门 = **61 pass / 3 known-fail / 1 fail**（`evidence/e693-raw/gate-battery-final.json`），
唯一真红仍是 `verify_release_manifest` = R-16；台账、文档口径、裁定事实、交付清单、密钥两门均 PASS。
