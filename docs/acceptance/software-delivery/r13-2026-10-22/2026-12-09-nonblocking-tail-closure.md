# 2026-12-09 非阻断残留清扫结案记录（R-04 / R-05 / R-66 / R-48 / R-79 / R-96；R-80 静态进展）

- **日期**：2026-12-09（Asia/Shanghai）
- **轮次 / 证据**：Round 407 / `e705`（原始验证输出：`docs/acceptance/software-delivery/r13-2026-10-22/evidence/e705-raw/tail-verification.txt`）
- **红线约束**：零触碰任何进入 `20261208r136` 载荷或 `source-identity.json` 的产品运行时源码；`check_source_identity.py`、`check_payload_freshness.py`、`verify_release_manifest.py` 与 `check_installer_identity.py` 全程保持 PASS，`20261208r136` 构建与实机验收结论继续有效。

## 一、逐条核验与处置结论

| 残留 | 阶段 | 处置 | 核验依据（逐字对照原 `clear_when` / `eliminate`） |
|---|---|---|---|
| **R-04** | P05 | **resolved** | 历史提交 `04c62a77`（`docs/phase8/marriage-capability/erratum-20261203-refreeze.md`）已完成 phase8 婚姻能力冻结清单、快照与探针再冻结；本轮实跑 `pytest tests/test_phase8_marriage_capability.py` 得 **84 passed in 2.44s**（`TestKbEquivalence::test_regeneration_deterministic` 等原失败项全部通过），跑前跑后受保护文件零改动。 |
| **R-05** | P05 | **resolved** | `docs/phase8/marriage-capability/computability_probe.json` 已于 `04c62a77` 按现行引擎重生成并记录 19 项 `days_to_junction` 差异说明；`TestComputabilityProbe::test_double_run_byte_identical` 等 9 项探针用例全部 PASS（84/84）。 |
| **R-66** | P08 | **resolved** | 对应 `clear_when` 分支 (c)：`04c62a77` 已重新冻结并登记勘误说明，本轮实跑 `tests/test_phase8_marriage_capability.py` **84 passed**（`TestReconcileSubtype::test_reconcile_subtype_passes` 与 `test_reconcile_full_sections` 均 PASS），精确满足 `落地后 tests/test_phase8_marriage_capability.py 应 84 passed`。 |
| **R-96** | P11 | **resolved** | 新增 `tests/conftest.py` 在收集期全局将 `LOCALAPPDATA` 与 `BAZI_DB_PATH` 重定向到会话专属临时目录；修复 `tests/test_rate_limit.py`、`tests/test_clients_api.py`、`tests/test_visualization_api.py` 顶层 `importlib` 加载 `api_server.py` 时的自包含临时库隔离，并在 `test_rate_limit.py` 与 `tests/test_phase2_v1_hardening.py::test_r96_conftest_isolates_user_data_dir_and_preserves_real_db` 中显式断言测试前后真实 `%LOCALAPPDATA%\XuanJiZi\bazi_data.db` 字节与 SHA-256 零变动。 |
| **R-48** | P11 | **resolved** | 对应 `clear_when` 分支 (b)：`app.spec` 已排除 `torch`/`transformers`/`sentence_transformers`/`chromadb`/`onnxruntime`/`sklearn` 且 `EXE(..., exclude_binaries=True)`；现行交付构建 `20261208r136`（`e703`/`e704`）载荷为 **708 文件 / 127,706,036 B（121.8 MB，低于 178 MB 目标）**、双安装器 **44.95 MB**（较 r128 的 372 MB 下降 87.9%），onedir 启动向 `TEMP` 解包 **0 B**、`e509` 首响应 **1.1 s**（对比 e501 基线 15.1–20.8 s），且发布身份已正式切至 `r136` 并完成实机闭环（代码签名单独保留于 `R-P11-1`）。 |
| **R-79** | P12 | **resolved** | `.gitignore` 已完整覆盖 `evidence/`、`.tmp*`、`/_tmp_*`、`/report_*.pdf`、`/pytest-of-*/`、`/e[0-9]*_*/` 等运行产物目录；提交态 `git status --porcelain` 输出为空（0 行未跟踪残留），误用 `git add` 不会将数 GB 运行产物带入历史。 |
| **R-80** | P10 | **保持 open（追加静态修复进展）** | `.dockerignore`（排除 `.venv/`、`evidence/`、`docs/`、`.tmp*/` 等）与 `docker-compose.yml`（`api`/`mcp` 注入 `BAZI_DB_PATH=/app/data/charts/bazi_data.db`）已于 `a6a009d4` 修复并由 `test_docker_ignore_and_compose_db_path` 覆盖；但本机无 Docker 环境，未执行 `clear_when` 要求的 `docker build + compose up + 健康检查 + 数据持久化` 实测，按诚实原则不予关账，仅登记进展。 |

## 二、结果与边界

- 残留台账：总计 **122 条**，未结案 `open` 由 **30 降至 24 条**，交付阻断项（`blocks_delivery: true`）维持 **0 条**。
- 产品运行时文件与 `dist/` 载荷：**0 字节改动**，`20261208r136` 安装器及 `D:\XuanJiZi-Releases\20261208r136` 外部备份无需重建。
- 未决事项：剩余 24 条非阻断 `open` 残留（含 `R-80` 容器实测、`R-95` 空四柱前端守卫、`R-P11-1/4` 干净无 Python Windows 机与代码签名、`R-P08-1/R-P09-1` 真实模型线上验收及 M3 用户最终签收）维持原状。

## 三、入库前复核：R-96 断言的一处顺序依赖缺陷（同轮补正）

结案当时只分文件跑过，入库前按四个文件同跑复核，暴露 `tests/test_rate_limit.py::TestCacheInvalidation::test_save_then_read_returns_updated` 失败；单跑该文件则 32 passed。失败来自断言自身，不是产品缺陷。

- **实测根因**：`data_store` 是进程级单例，四个测试模块在**收集期**各自创建临时目录并改写同一个 `data_store.DB_PATH`，最终生效的是最后导入的那个模块（本次为 `test_visualization_api`）。原断言写成 "`api.data_store.DB_PATH` 必须等于**本模块**创建的目录"，在合跑时必然不成立——它把"共享单例"错当成了"每模块独占"。
- **实测证据**（离开 pytest 按收集顺序逐个导入并打印）：`test_clients_api` / `test_rate_limit` / `test_visualization_api` 三个模块各自 `own=<各模块目录>`，而 `shared=` 始终跟随最近一次导入；四个模块的 `own` 从未落到真实用户库。
- **补正**：断言语义改为"当前 `DB_PATH` 指向某个隔离临时库（路径含 `xjz_` 前缀目录）"，并原样保留两条级联断言——不等于真实用户库、真实库字节与 SHA-256 前后一致。隔离目标本身未变，变的只是那条断言的可满足前提。
- **复核结果**：四文件**正序** 32 passed、**逆序** 32 passed；`test_phase2_v1_hardening.py` 13 passed（含 `test_r96_conftest_isolates_user_data_dir_and_preserves_real_db`）；真实用户库 `4,911,104 B / 6104F1BE…F11533` 与 `R-90` 实测当日同值，未被创建或改动。
- **台账**：`tests/test_rate_limit.py` 字节 8,949 → 9,347，`e543` 与 `e705` 两处登记的 sha256 均按现状追加具名修订，收据 `evidence/e705-raw/revise-receipt-orderfix.json`。
