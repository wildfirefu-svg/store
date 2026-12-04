# 产品基线清点（Phase 2 交付·上）：代码 / 数据 / 依赖 / 可复现性 / 开放缺口

- 日期：2026-10-21（Asia/Shanghai）
- 状态：清点完成，只读产出；缺口的修复属后续轮次，本文件未改任何代码
- 方法：全仓只读清点（子代理执行）+ 主线程复核；所有论断带 file:line 证据
- 上游：`2026-10-21-mvp-scope-and-acceptance.md`（F1-F11）、`2026-10-21-analysis-archive-revision-contract.md`（漂移机制 G1-G9）
- 编号约定：本文缺口用 **B1-B10**，与契约文档的漂移差距 G1-G9 互不重叠。

---

## 1. 首版运行面（MVP runtime surface）

| 模块 | 行数 | 职责 | 关键运行时面 |
|---|---|---|---|
| api_server.py | 1677 | FastAPI 入口 | sys.path 注入 knowledge-base(:41)；`_import_tool`(:303-317) 按文件路径惰性加载 zeri/liunian_calendar/name_analysis/case_retrieval/bazi_kb/hehun；报告端点(:1189/:1240) **子进程**跑 report_to_pdf.py(:1243) |
| bazi_calculator.py | 2314 | 排盘核心 | 读 knowledge-base/solar_terms.json(:147，带 cwd fallback) |
| lunar_calendar.py | 264 | 农历转换 | **iztro_py 子进程桥** `_IZTRO_BRIDGE`(:50-72) + `_find_python`(:13-44) 探测多个系统解释器；内置查表 fallback(:116+) |
| auto_analyzer.py | 282 | 本地预分析（确定性） | — |
| prompt_engine.py | 141 | 提示词组装 | 读 prompts/structured_reasoning_v1.md(:94)；相似案例 mode="simple"(:87)，失败静默(:89) |
| claude_api.py | 554 | LLM 调用 | **纯 urllib(:15-16) 直连** deepseek/anthropic/kimi/glm/qwen 五 provider，无 SDK 依赖 |
| data_store.py | 1102 | SQLite 持久化 | BAZI_DB_PATH，默认仓库根 bazi_data.db(:17-20)；`init_db()` 模块导入即执行(:1102) |
| report_builder.py | 893 | 报告数据组装 | — |
| report_to_pdf.py | 492 | PDF 生成 | fpdf2(:13)；字体候选 simhei/NotoCJK(:16-24)；图表惰性 import chart_to_image，失败静默降级(:444) |
| chart_to_image.py | 133 | 图表 PNG | matplotlib+numpy(:11-15)（**不**用 playwright） |
| desktop_app.py | 90 | pywebview 壳 | chdir BASE_PATH(:32)；内嵌 uvicorn |
| mcp_server.py | 328 | MCP 服务 | fastmcp |
| config.py | 115 | 集中配置 | 自带 .env 加载(:11-37) |
| knowledge-base/ 9 个工具 py | — | 检索/择日/合婚/姓名 | bazi_kb 363、case_retrieval 781、search 301、search_vector 197、search_gejue 298、zeri 506、liunian_calendar 674、name_analysis 602、hehun 373 |
| static/ + templates/ | — | 前端 | app.js 28KB、css×6、js×13、vendor/echarts.min.js、3+4 html |

**不归入首版运行面**（保留于仓库，不进发布）：
- 评测/实验轨：benchmark/、顶层散件（case_index.py 956、case_dense_index.py 198、case_reranker.py 66、hybrid_retrieval.py 48、bazi_features.py 118、rag_prompt_builder.py 310、bazi_report_validator.py 273、chart_domain_summary.py 169）、tests/（150+ 文件）、scripts/（84 个）、quality/、tools/。
- 古籍蒸馏轨：knowledge_base/classic_texts/（1766 个 tracked 文件）——与 MVP 运行时**无静态依赖边**，属 Phase 5 上游资产。

## 2. 数据与资源分类

| 类别 | 内容 | 生成/消费入口 |
|---|---|---|
| 发布必需 | knowledge-base/ 数据 JSON（gejue 377KB、shishen-combos 400KB、solar_terms 137KB、shensha/nayin/bingyao/xiangyi/yangzhai/wuyun-liuqi/ziwei-patterns/hehun/star_brightness/baziqa_rules.yaml）+ **tracked 预建缓存** .gejue_tfidf.json(1MB)、.query_classifier.json(14KB，search.py:72 消费) | 随仓发布 |
| 发布必需 | prompts/ 7 个 md（运行时仅 structured_reasoning_v1.md 被消费，prompt_engine.py:94） | 随仓发布 |
| 发布必需 | static/、templates/ | app.spec:12-19 datas 已含 |
| 开发资产 | tests/case_db.json（build_case_db.py:215 生成）、data/cases_real_db.json 821KB、celebrity_cases.json 48KB、data/charts/ 6 样本、benchmark/datasets/ ~25MB jsonl | 不进发布 |
| 运行时产物 | bazi_data.db（data_store.py:1102 导入即建，自动） | 首启自动生成 ✓ |
| 运行时产物 | knowledge-base/bazi_kb.db（bazi_kb.py:44，**显式 build 才生成**；仅 Dockerfile:40-45 在镜像期建） | **本地路径无建库步骤 → B1** |
| 运行时产物 | .chromadb_case_index/（case_retrieval.py:465/503/633，仅 chroma/auto 模式触发；prompt_engine mode="simple" 不触发） | 按需生成 ✓ |
| 运行时产物 | .cache/（case_dense_index.py:167）、logs/、reports/（PDF 实际用 tempfile，api_server.py:1321） | 自动 ✓ |

## 3. 依赖审计

**requirements.txt（14 项）在 MVP 运行路径的真实触发情况：**

| 依赖 | MVP 路径触发？ | 证据 |
|---|---|---|
| fastapi / uvicorn / pydantic / fpdf2 / mcp / pyyaml / numpy / iztro_py | ✓ | 直接 import |
| pywebview | 仅桌面 | desktop_app.py:46 |
| matplotlib | 仅 PDF 图表 | chart_to_image.py:11-15 |
| playwright | **否** | 仅 tests/test_e2e.py:12、scripts/smoke_debug.py:24 等；requirements.txt:24 注释"used by chart_to_image"**不属实**（chart_to_image 只 import matplotlib/numpy） |
| chromadb | **否**（mode="simple" 不触发） | search_vector.py:8、case_retrieval.py:427+ |
| sentence-transformers / scikit-learn | **否**（BAZI_RAG_VECTOR 默认 False，case_index.py:472） | case_dense_index.py:42/62、case_reranker.py:17 |

→ 结论：playwright/chromadb/sentence-transformers/scikit-learn 四重依赖应移出 MVP 必需集（optional/extra），显著缩小桌面安装包；属 B5。

**隐藏依赖**：requests（仅 scripts/batch_distill_*.py:33/55，蒸馏轨）、pyinstaller（app.spec 存在）。运行时**无** anthropic/openai SDK 依赖（urllib 直连，claude_api.py:15-16）——纠正早先"可能有 anthropic 隐藏依赖"的疑点。

**版本钉定风险**：iztro_py>=0.1.0 无上限无钉死（B8）；且 lunar_calendar 是**子进程桥 + _find_python 跨解释器探测**(:13-44)——目标机上装没装、装哪个 Python、该 Python 里 iztro_py 什么版本，都会改变排盘结果。这比一般"依赖未钉"更严重，直接支撑 MVP §7-1 裁定：首版应钉死 iztro_py 版本并废除静默回退（见 B8）。

## 4. 干净环境可复现性核查

README(20-51) 声称：venv → pip install -r requirements-dev.txt → playwright install → cp .env.example .env → python api_server.py。

实际核查：
- 首启联网下载：pip；playwright install（MVP 运行不需要，B5）；sentence-transformers 模型（BAAI/bge-small-zh-v1.5 等三个）**仅向量/hybrid 模式触发**，默认不下载 ✓。
- **手工步骤缺口**：knowledge-base/bazi_kb.db 不入仓、README 无建库步骤、`_get_kb()`(api_server.py:332) 直接实例化不自动 build → 干净 clone 命中 KB 端点即空库/报错（**B1，阻断**）。
- .env.example（91 行）缺代码实际读取的：BAZI_DB_PATH(data_store.py:18)、BAZI_ENV(config.py:108)、BAZI_RAG_VECTOR/VECTOR_MODE/VECTOR_MODEL(case_index.py:472/475/479)、五 provider BASE_URL(config.py:98-102)（**B4**）。
- claude_api.py:487 报错文案承诺 `.deepseek_key`/`.anthropic_key` 文件 fallback，但 `_load_api_key`(:76-85) 只读 env——功能未实现，文案撒谎（**B4**）。
- 必需环境变量：任一 provider API key 即可启动分析；其余均可选。

## 5. 工作区卫生（只盘点，未清理）

- 1 个 M（AGENTS.md）+ **120 个未跟踪条目**：~100 个顶层 .tmp-* 实验脚本（.gitignore:61 只覆盖 `.tmp/` 目录，不覆盖顶层文件）；评测线 ~12 项（experiments/、docs/phase6/6d/*.jsonl 等）；文档计划 ~16 项（含本轮三份 specs，疑似有意未提交）；运行产物目录 pytest-of-Administrator/、review-pytest-*/ 未被 ignore。
- 发布前需定义 git clean 边界与 .gitignore 补全（**B7**），但清理动作影响主线 A5 回归的 clean-workspace gate，需与用户/主线协调后执行。

## 6. 开放缺口登记（按阻断度）

| # | 缺口 | 证据 | 归属阶段 |
|---|---|---|---|
| B1 | 干净 clone 后 bazi_kb.db 无建库路径（README 缺步骤、_get_kb 不自建、仅 Docker 路径建） | bazi_kb.py:44、api_server.py:332、README:20-34、Dockerfile:40-45 | Phase 2 |
| B2 | 桌面打包面不完整：app.spec hiddenimports(:20-38) 缺 bazi_calculator/data_store/prompt_engine/iztro_py；knowledge-base 惰性加载链与 tests/benchmark_charts 不在 datas；excludes(:48-49) 排掉 matplotlib/numpy → 打包版 PDF 图表**静默降级** | app.spec、api_server.py:303-332、case_retrieval.py:558/671、report_to_pdf.py:444 | Phase 11 |
| B3 | **生产运行时消费测试资产**：prompt_engine → case_retrieval → tests/benchmark_charts/*.json；裁剪 tests/ 则相似案例功能静默失效（except 吞没） | case_retrieval.py:558/671、prompt_engine.py:89 | Phase 2/5 |
| B4 | 配置文档失真：.env.example 缺 6+ 个实际读取的变量；claude_api.py 承诺的 key 文件 fallback 未实现 | .env.example、data_store.py:18、config.py:98-108、claude_api.py:76-85/487 | Phase 2/10 |
| B5 | 依赖声明失真：playwright 注释不属实；playwright/chromadb/sentence-transformers/scikit-learn 在 MVP 路径不触发却列生产 | requirements.txt:18/24、case_index.py:472、chart_to_image.py:11-15 | Phase 2/11 |
| B6 | iztro_py 子进程桥跨解释器探测 + 版本未钉 + 静默回退三重不确定性 | lunar_calendar.py:13-72、requirements.txt:15 | Phase 3（前置：MVP §7-1 裁定） |
| B7 | 工作区卫生：~100 顶层 .tmp-* 未被 .gitignore 覆盖；pytest 产物目录未忽略；clean 边界未定 | .gitignore:61、git status | Phase 2（需协调主线） |
| B8 | 版本钉定组合未验证：iztro_py 无上限；sentence-transformers==2.7.* × chromadb>=0.4,<2 干净环境未验 | requirements.txt:9/10/15 | Phase 2 |
| B9 | PDF 字体平台依赖：Linux 需 NotoCJK 包；Windows 用 simhei——打包字体清单未定 | report_to_pdf.py:16-24、Dockerfile fonts-noto-cjk | Phase 11 |
| B10 | Docker healthcheck 依赖 curl（已装 ✓，仅记录） | Dockerfile | — |

## 7. 新增待裁定（补充 MVP 文档 §7）

6. **B3 处置方向**：相似案例检索（F5 证据层）依赖 tests/benchmark_charts——是把该数据集升格为发布资源（迁出 tests/），还是首版声明"无案例库时降级为纯规则证据"？倾向前者但需用户确认数据发布授权。
7. **B5 瘦身**：playwright/chromadb/sentence-transformers/scikit-learn 移 optional，首版默认关闭向量检索（现状即默认关闭）——确认后安装包可去掉三个重型依赖。
8. **B1 建库时机**：bazi_kb.db 随发布预建（打进资源）vs 首启自动 build（需联网/耗时）——倾向随发布预建。

## 8. Phase 2 剩余工作（下一段）

清点已完成。Phase 2 交付的另一半"能够从干净环境重复构建和测试"尚需：修 B1/B4/B5/B8（文档与配置级，低风险）、定义发布文件清单（MANIFEST 式）、在干净 venv 实际走一遍安装→启动→排盘→分析→PDF 链路并记录结果。涉及 requirements/.env.example/README 的修改将单独列 diff 再动手。

## 9. Round 3 进展登记（2026-10-21 晚）

**已修复（文档/配置级）**：
- **B1 文档面**：README.md 安装段新增第 5 步 `python knowledge-base/bazi_kb.py --build`（生成 gitignored 的 bazi_kb.db；本地实证由下方干净 venv 任务验证）。
- **B4**：.env.example 补齐 BAZI_DB_PATH / BAZI_ENV / 五个 *_BASE_URL / BAZI_RAG_VECTOR* 共 9 个变量（各带代码行号注释），并修正 CORS 默认值注释（原称"默认 \*"，实为未设置时仅 localhost，config.py:44-47）；claude_api.py:487 报错文案改为与实际行为一致（env-only；key 文件 fallback 是未实现的历史意图——.gitignore:1-3 仍留有 .deepseek_key/.anthropic_key 约定，**是否实现该 fallback 列为新待裁定**）。
- **B8 证据**：开发机 .venv = **Python 3.14.6**（全机唯一解释器），iztro-py **0.3.5**、sentence-transformers 2.7.0、chromadb 1.5.9、fastapi 0.136.3；README 称 3.11+ 而 Dockerfile 用 3.11-slim——3.14 与 3.11 的版本跨度此前从未验证。iztro 建议钉 `iztro_py==0.3.5`。

**附带发现**：claude_api.py:88 常量名 `ANTHROPIC_API_KEY` 误导——`_load_api_key()` 返回的是"当前激活 provider 的 key"（:174 有注释自认），非 Anthropic 专属；改名属 Phase 2 之后的清理，不擅自做。

**已完成（Round 4，2026-10-21 晚）**：干净 venv 复现全链路 PASS；发布文件清单落地。PDF 全链路未纳入（需消耗 API 额度，待用户裁定）。

## 10. Round 4 交付登记（2026-10-21 晚）

**干净环境复现实证**（job pwsh-63ad87b239494b4e，产物在 %TEMP%\bazi-clean-repro\，不进工作区）：
- 全新 venv（Python 3.14.6）→ `pip install -r requirements.txt` 4m35s 装完（132 包，freeze 留证）→ 22 个模块（11 第三方 + 11 本地）全部 import 成功 → `bazi_kb.build()` 建库成功（gejue 976 / shensha 81 / nayin 60 / shishen_combos 1425 / ziwei_patterns 60 / bingyao 34 / xiangyi 22 / yangzhai 10 / wuyun_liuqi 22）→ 直算排盘成功 → 起服后 `/api/health` + `POST /api/chart`（chart_id=c1099ba1be2f）+ `/api/kb/stats` 全部通过。**SUMMARY: ALL PASS。**
- 结论：B8 的"干净环境可构建可启动"在 3.14.6 上对 MVP 路径**已实证**；残留风险是 Dockerfile 用 3.11-slim 与开发机 3.14.6 的跨度未在 3.11 上验证，及 iztro 版本未钉死（建议 `iztro_py==0.3.5`）——两者转入 Phase 11 打包阶段处理。

**发布文件清单落地**：
- 新增 `RELEASE_MANIFEST.txt`（35 文件 + 3 目录）：三个入口、静态闭包 7 模块、动态/子进程模块 10 个（report_builder / report_to_pdf 子进程 / chart_to_image / zeri / liunian_calendar / name_analysis / name_wuxing_data / case_retrieval / bazi_kb / hehun）、12 个运行时知识数据（逐个带代码行号证据）、templates/ static/ prompts/ 整目录、requirements.txt / .env.example / README.md；排除区逐项附理由（case_index 链与 rag_prompt_builder 仅 benchmark 引用、search*.py 系开发 CLI、baziqa_rules.yaml 仅质量门禁、两个被跟踪的缓存点文件建议移出 git、tests/benchmark_charts 发布与否 = 待裁定 B3、app.spec/Dockerfile 归 Phase 11）。
- 新增门禁脚本 `scripts/verify_release_manifest.py`：清单存在性 + 三入口导入闭包（AST 静态 + `_import_tool`/`sys.executable` 动态，传递）⊆ 清单 + 必需数据最小集 + 目录项 git 跟踪校验 + 腐化告警。本机运行 **ALL PASS**（闭包恰为 20 个本地模块，与清单一一对应）。

**导入闭包测绘的更正**（修正 Round 2 子代理的静态推断）：api_server 对 report_builder/hehun 等走 `_import_tool` 惰性加载（api_server.py:303-317），report_to_pdf 是**子进程**调用（api_server.py:1243）——PyInstaller 打包时这些都必须是显式 hiddenimports/伴随文件，否则打包版静默缺功能；此点已在 B6 风险中，此处补精确机制。
