# 玄机子（XuanJiZi）

基于大语言模型与传统命理知识的八字命理分析服务，支持 REST API、MCP 服务、桌面端与 PDF 报告生成。

> **安装包的范围**：Windows 安装包提供图形界面 + REST API + PDF 报告；**MCP 服务不在安装包内**，需从源码运行（2026-12-02 复核，e652：`app.spec` 入口只有 `desktop_app.py`，`_internal` 内无 `mcp`/`sse_starlette`，`XuanJiZi.exe` 字节流里搜不到 `mcp_server`）。

---

## 技术栈

- **语言**：Python 3.11+
- **Web 框架**：FastAPI + Uvicorn
- **桌面端**：pywebview
- **RAG**：SQLite + ChromaDB + sentence-transformers
- **PDF 报告**：fpdf2
- **容器化**：Docker + docker-compose

---

## 安装

```bash
# 1. 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# 2. 安装依赖
pip install -r requirements-dev.txt

# 3. 安装 Playwright 浏览器（首次需要）
playwright install

# 4. 复制环境变量配置
cp .env.example .env
# 编辑 .env，填入 DEEPSEEK_API_KEY 或 ANTHROPIC_API_KEY

# 5. 构建本地知识库（首次安装、以及 knowledge-base/*.json 更新后必须执行）
#    生成 knowledge-base/bazi_kb.db（已 gitignore）；缺失时 /api/kb/* 端点报空库错误
python knowledge-base/bazi_kb.py --build
```

---

## 运行

### 本地开发

```bash
# 启动 API 服务
python api_server.py

# 启动 MCP 服务（仅源码可用；安装包不含 MCP）
python mcp_server.py --transport sse --port 8001

# 启动桌面端
python desktop_app.py
```

### Docker（**未验证，当前不建议用于交付**）

```bash
docker-compose up --build
```

2026-12-02 静态核查（e651，本机无 docker，未构建）发现两处会直接影响使用的问题：

1. **构建上下文约 23 GB**：`.dockerignore` 排除了 `dist`/`build`/`.git`/`tests`，但没排除 `.venv`（1.39 GB）、`evidence/`（6.14 GB）、`docs/`（0.68 GB）、`.tmp/`（14.82 GB）、`.tmp-inst/`（0.17 GB）。
2. **数据库不在卷上**：compose 把卷挂在 `/app/data/charts`，而 `default_db_path()` 在非 Windows 下返回 `/app/bazi_data.db`，两个服务都没设 `BAZI_DB_PATH`——库写在容器可写层，**重建容器即丢数据**。

在补 `.dockerignore` 并把 `BAZI_DB_PATH` 指进卷之前，请用安装包或源码运行；该问题已登记为 R-80，处置待裁定。

---

## 测试

```bash
# 全部测试（约 14 分钟；E2E 需单独 -m e2e）
python -m pytest tests/ -q

# 仅运行 Phase 1 相关测试
python -m pytest tests/test_benchmark_shuffle_options.py \
                 tests/test_benchmark_self_consistency.py \
                 tests/test_mingli_bench_adapter.py -q
```

---

## 主要目录

| 目录 | 说明 |
|---|---|
| `api_server.py` | FastAPI REST 服务入口 |
| `mcp_server.py` | MCP 服务入口 |
| `bazi_calculator.py` | 八字排盘核心引擎 |
| `report_builder.py` / `report_to_pdf.py` | 报告渲染与 PDF 生成 |
| `case_index.py` | 案例检索与 evidence 评分 |
| `knowledge-base/` | SQLite 知识库与传统命理工具 |
| `benchmark/` | 评测框架（BaziQA + MingLi-Bench） |
| `tests/` | 单元测试与集成测试 |
| `scripts/` | 离线评估、数据构建等脚本 |
| `prompts/` | 各模式 prompt 模板 |

---

## 关键环境变量

| 变量 | 说明 | 默认值 |
|---|---|---|
| `DEEPSEEK_API_KEY` | DeepSeek API Key | - |
| `ANTHROPIC_API_KEY` | Anthropic API Key | - |
| `BAZI_API_PORT` | API 服务端口 | `8000` |
| `BAZI_API_HOST` | API 服务监听地址（改成 `0.0.0.0` 即对局域网开放，需自行评估风险） | `127.0.0.1` |
| `BAZI_MCP_PORT` | MCP 服务端口 | `8001` |
| `BAZI_MCP_HOST` | MCP SSE 监听地址，**只接受本机回环**（`127.0.0.1` / `127.x.x.x` / `::1`；`localhost` 归一为 `127.0.0.1`）。`0.0.0.0`、局域网地址与主机名在启动前即拒绝；MCP 端口不受 `BAZI_API_KEY` 保护，跨机使用需另行设计 | `127.0.0.1` |
| `BAZI_API_KEY` | **REST API** 鉴权 Key（留空不启用）。不保护 MCP 端口；登录接口默认限流 10 次/60 秒（`BAZI_RATE_LIMITS` 可调）；设置后桌面端界面会全部 401 —— 见 `docs/user/known-limitations.md` §4.1/§4.2（源码已提供同源登录换 HttpOnly 会话；**已发布的 r126 载荷尚未包含该修复**） | - |
| `BAZI_SESSION_TTL` | 登录会话有效期（秒），小于 60 会被抬到 60；会话存在进程内存里，重启即失效 | `28800`（8 小时） |
| `BAZI_CORS_ORIGINS` | CORS 允许来源 | `http://localhost:8000,...` |
| `BAZI_LOG_LEVEL` | 日志级别 | `INFO` |
| `BAZI_RERANKER_MODEL` | 案例重排用的 CrossEncoder 模型名（`sentence-transformers`）；留空则跳过真实打分、返回占位均分 | 空 |
| `DEEPSEEK_REASONING_EFFORT` | DeepSeek 深度思考的推理强度（随请求发送 `reasoning_effort`） | `high` |

完整变量见 `.env.example`。

---

## 基准测试

```bash
# BaziQA 40×3 flash baseline
python scripts/run_baziqa_retrieval_ablation.py \
    --config-id option_grounded_tfidf --repeats 3 --max-cases 40

# MingLi-Bench smoke
python scripts/run_mingli_bench.py \
    --data data/mingli/data.json \
    --fortune data/mingli/fortune_api_results.json \
    --astro --model deepseek-v4-flash --year 2025 \
    --max-cases 20 --output-dir .tmp/mingli_smoke
```

---

## 文档

- 系统架构：`docs/SYSTEM_ARCHITECTURE.md`
- 准确率提升设计：`docs/superpowers/specs/2026-07-01-accuracy-improvement-design.md`
- Phase 1 实施计划：`docs/superpowers/plans/2026-07-01-phase1-evaluation-infra.md`
- 使用说明（桌面端）：`docs/user/quickstart.md`
- 已知限制（交付必读）：`docs/user/known-limitations.md`
- 数据与隐私：`docs/user/data-and-privacy.md`

---

## 许可证

待定 / 私有项目
