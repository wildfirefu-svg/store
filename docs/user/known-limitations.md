# 玄机子已知限制

版本：2026-10-27（P11/P12 交付材料）
证据台账：`docs/acceptance/software-delivery/r13-2026-10-22/`（证据编号 e74–e147（编号连续，`evidence-index.json` 为权威索引））
本文只登记"当前版本确实做不到或未验证"的事项，每一项都给出影响范围与证据；未在此列出的能力仍以对应阶段证据为准。

---

## 1. 远期节气时刻（2027–2101）是预测值，不是实测值

`knowledge-base/solar_terms.json` 覆盖 1899–2101 共 4872 个节气时刻（精确到分钟）。本版独立验收器按真实 UTC 口径复算：

| 区间 | 行数 | 超出 ±120s | 最大偏差 | p95 |
| --- | --- | --- | --- | --- |
| 测定期 1899–2026 | 3072 | **0** | 61.222s | 56.071s |
| 预测期 2027–2101 | 1800 | **323** | 178.885s | 149.304s |

- 2027 年起的偏差来自两个不可消除的预测成分：未来闰秒尚未公布、ΔT 只能外推。生产链用"距事件时刻的 ΔT"投影到静止 UTC 钟面，与真实 UTC 的差达 90–180s。
- 影响范围：出生在 2027 年以后、且生日紧邻节气边界（约 ±3 分钟）的排盘，其月柱/节气归属可能落在相邻节气。测定期（1899–2026）分钟级可靠，不承诺预测期的分钟级准确性。
- 报告与 API 不区分"实测/预测"，使用者需自行按出生年份判断。
- 证据：e74（`evidence/e74-solar-terms-v4-real-utc.json`）、e75 勘误（`r-p03-1-v4-errata-20261027.md`）。

## 2. 六条历史官方日期冲突仍为 PENDING_SOURCE_REVIEW

以下六条与香港天文台官方资料差一天（本地表未改，独立天文计算落在本地表一侧、距午夜 ≤12 分钟）：

| 年份 | 节气 | 本地表 | 官方资料 |
| --- | --- | --- | --- |
| 1912 | 小雪 | 11-22 | 11-23 |
| 1913 | 秋分 | 9-23 | 9-24 |
| 1917 | 大雪 | 12-08 | 12-07 |
| 1927 | 白露 | 9-09 | 9-08 |
| 1928 | 夏至 | 6-22 | 6-21 |
| 1979 | 大寒 | 1-20 | 1-21 |

- 影响范围：仅上述年份前后出生者的节气边界判定；其余年份不受影响。
- 状态：等待权威原始资料（HKO 勘误/历史历书/时标说明）才能关闭；在关闭前这些行的官方符合性**未验证**。
- 证据：e63/e70（六冲突清单）、e71/e72（官方来源核查）、e75（撤回此前"完成归因"的表述）、e80（官方在线历书 4800 行日期级核对，仅这六条不一致）、e81（六条所需时间偏移量化：≤712.6s）。
- 日期级核对（e80，2026-10-27）：HKO 在线历书 1901–2100 共 4800 行中 4794 行日期与本地表一致，只有上表六条各差一天；1899/1900/2101 共 72 行无在线 PDF。因此除这六日外，本服务的节气日期与官方在线历书一致；时刻精度另见第 1 节。

## 3. 安装形态只验证了 PyInstaller 目录 bundle

- 已实测：目录形态 bundle 以 `--server-only` 启动后，接口 health、chart、analyze、PDF、archives、versions、audit、metrics 均可用（e674 逐条复测：除原文所列 index 外全部返回 200；index 在当前载荷与 `api_server.py` 路由表中都不存在，已从清单删除），安装/升级/卸载脚本可用。
- 已实测（2026-10-27）：lzma2 安装器两变体重建成功（标准 `20261027c`、免注册表 `20261027d-noreg`）；本机对 `-noreg` 变体静默安装 exit 0、静默卸载 exit 0，卸载后安装目录清空、开始菜单清理、用户库哈希不变；安装器载荷 `XuanJiZi.exe` 与 e69 冻结 8/8 实测二进制同哈希。
- 已实测（2026-11-25，受控，e532）：用 r130 免注册变体在显式目录做「安装 → 覆盖安装 → 卸载 → 再装」，安装与覆盖安装各 exit 0、再装 exit 0，但**卸载 exit 0 后安装目录仍留 1 个文件**（`unins000.exe`，4,465,142 B），再次运行卸载程序返回 rc=1；用户库三次采样字节与哈希不变。这与 2026-10-27 那次「卸载后目录清空」的观测不一致（R-60，后经 e645 复测不可复现，已结案，见下条）。
- 已实测（2026-12-02，e645/e646）：默认目录 `%LOCALAPPDATA%\Programs\XuanJiZi` 安装 exit 0，写入 HKCU 卸载项与开始菜单快捷方式，图形窗口可启动，按"应用和功能"入口卸载 exit 0、安装目录零残留、用户库哈希不变——此前记录的 error 5 回滚来自受限令牌会话，已结案（R-P11-6、R-60 关闭）。
- 安装包不含 MCP 服务（2026-12-02 复核，e652）：`app.spec` 的入口只有 `desktop_app.py`，`_internal` 内没有 `mcp`/`sse_starlette` 模块，`XuanJiZi.exe` 里也搜不到 `mcp_server` 或任一 MCP 工具名的字符串。安装版提供的是图形界面 + REST API + PDF；**MCP 服务需按 README 从源码运行**（`python mcp_server.py --transport sse --port 8001`）。
- 未完成：未装 Python 的干净 Windows 主机上"安装 → 升级 → 卸载"四场景实测（R-P11-1/R-P11-4 仍 open）；升级失败回滚未实测；可执行文件代码签名（`signed=false`）。
- 影响范围：首次安装体验与杀软误报；功能本身不受影响。
- 证据：e40/e41/e42（打包与历史安装器）、e82（2026-10-27 lzma2 构建与本机安装/卸载实测）、`docs/user/p11-packaging-checklist.md`。

### 3.1 交付载荷与 `release-manifest.json` 的一致性（R-36 已由 r136 消除）

- 历史（2026-11-21，e464，r126 时期）：`dist/XuanJiZi/` 目录形态载荷为 5,677 个文件 / 263,230,562 B、构建于 2026-11-17 17:53:49，
  而 `release-manifest.json` 声明的是 658 个文件 / 62,011,457 B、载荷 `491734fa99c3d8…`（r126），且载荷构建时间早于运行时源码。
  那个状态下的安装包不能作为发布件：`verify_release_manifest.py` 会按设计失败（电池里记为 `known-fail:R-36`）。
- 现状（2026-12-08 具名构建 r136）：载荷 708 文件 / 127,706,036 B，`XuanJiZi.exe` `490f8ad1…`（17,157,535 B）；
  `release-manifest.json` 的 `bundle` / `installer` / `revision_history` 已切到同一身份，`dist/payload-inventory.json`（708 文件）
  逐文件核对通过，`verify_release_manifest.py` ALL PASS（0 failure / 0 warning）。R-36 由 e690 结案，e703 复核仍 PASS。
- 约束仍然有效：清单只描述**盘上现有**的那一件；`dist/` 不在仓库里（见 §7.1），丢失后不能从 Git 复原，必须外部备份。


## 4. 桌面端与 API 的功能边界

- 备份/恢复/导出三条路径**桌面端已接入**（右上角「数据备份」弹窗，走 `/api/admin/backup/download`、`/api/admin/restore/upload`、`/api/charts/{chart_id}/export`），同时保留 REST/CLI 入口；R-P10-1 已关闭（e86/e87）。
- 无头/远程会话中 pywebview GUI 直启会崩溃，属环境行为；同机 `--server-only` + 浏览器可用。
- 影响范围：桌面端与 API 的功能集合一致，差异只在交互方式。

### 4.1 启用服务鉴权（`BAZI_API_KEY`）后，桌面端需在登录层输入 key（R-27 已结案）

- 机制：设 `BAZI_API_KEY` 后，除公开路径（`/api/health`、`/api/auth/*`、`/`、`/static/*`、`/docs`）外的 `/api/*` 无凭证一律 401，
  并带 `WWW-Authenticate: Bearer`；桌面端页面在 401 时弹登录层，把 key 提交到 `POST /api/auth/login` 换取 HttpOnly `bazi_session` 会话（默认 8 h），随后自动重放原请求；外部客户端仍用 Bearer。
- 实机验证（2026-12-09，e704，r136 载荷，证据 `evidence/e704-raw/auth-test.txt`）：30/30 通过——未认证 401、错 key 401、
  正确 key 换会话、会话只读接口 200、会话写操作无 Origin 被 403、登出后失效；Chromium 中登录层显示、「Key 无效」提示、正确 key 进入并刷新免登录。
- 修复状态（2026-11-09，e378）：源码已实现同源登录换短期 HttpOnly 会话（`POST /api/auth/login`、`POST /api/auth/logout`、`GET /api/auth/status`）；2026-12-09 在 r136 载荷上复验通过（旧载荷 r126 为「（修复前）」状态：桌面端全部 401）。
- 仍属边界：会话只覆盖 REST 与页面；MCP 端点不受该 key 约束（§4.2）。**r126 及更早载荷不含登录层**，不要用旧件验证本条。
- 规避（仅针对旧载荷）：使用旧件时不要设置 `BAZI_API_KEY`；需要鉴权时只用 REST 客户端并带 Bearer。

### 4.2 服务鉴权不覆盖 MCP（SSE 端点无需 token 即可连接；监听地址自 2026-11-17 起默认仅本机）

- 实测（e372，真实 `mcp_server.py --transport sse` 进程，`BAZI_API_KEY` 已设）：裸 socket 发 `GET /sse` **无任何 Authorization 头**即得 `HTTP/1.1 200 OK`、`content-type: text/event-stream`，并直接下发会话端点 `/messages/?session_id=<id>`；对 `/messages/` 不带正确 Content-Type 时返回 400（端点存在且可达）。
- 含义：`BAZI_API_KEY` 是 **REST API 专用**；MCP 端点不需要 token，任何人连上即可调用工具，与「服务鉴权」的字面含义不符。
- 历史实测（e377，2026-11-09，同一子进程）：当时 `mcp_server.py --transport sse` 把 `mcp.settings.host` 硬设为 `0.0.0.0`，`netstat` 显示 `TCP 0.0.0.0:<port> LISTENING`，用本机局域网地址（192.168.31.194）可成功建立 TCP 连接 —— **默认全网卡监听**。该行为已在 2026-11-17 按 R-28 裁定的选项 B 修正，2026-11-23 的 e506 工程裁定进一步收紧为选项 A：SSE **只接受本机回环**（默认 `127.0.0.1`，`localhost` 归一为 `127.0.0.1`），空值、通配地址（`0.0.0.0`、`::`）、局域网地址与任意主机名都在**开始监听之前**直接拒绝。**但这只是暴露面收窄，不是鉴权**：MCP 端点依然不需要 token。
- 规避：默认已只监听本机，且非回环配置会拒绝启动；跨机使用属新需求，需要另行设计与授权，不能靠改 `BAZI_MCP_HOST` 绕开。源码级修正不等于安装版已包含（r126 载荷仍是旧行为，需具名重建才生效）。
- 若要统一鉴权，需要给 MCP 传输层加 token 校验（产品改动 + 重新打包），残留 R-28 的**鉴权部分**仍未关闭；本机默认绑定只是其中一条。



### 4.3 桌面端只在交互式桌面会话下可用；窗口启动已有本机回执，干净 Windows 未验证（R-49 已结案）

- 现象：在自动化/无桌面会话的环境里启动桌面端（源码 `desktop_app.py` 或安装版 exe），窗口初始化会失败：
  pywebview 调用 pythonnet 时报 `Failed to resolve Python.Runtime.Loader.Initialize`，进程随即退出，
  同进程里的 REST 服务也一起消失。
- 影响：桌面端与 REST 的功能集合一致（备份/恢复/导出/排盘走同一套接口）。窗口能否打开取决于会话类型与安装卷位置。
- 已有回执（2026-12-02）：同一份 r131 候选载荷装在 `C:` 卷后窗口成功打开并渲染（标题、四柱、十神、纳音、神煞、五行、大运，侧栏 114 个命盘，e638 截图）；
  随后在**默认目录** `%LOCALAPPDATA%\Programs\XuanJiZi` 安装并起窗、重启读回、按「应用和功能」卸载，e645/e646 亦成功。因此「双击图标就能用」在本机已验证。
- 现状与规避：需要**交互式桌面会话**（远程/无头/服务会话下不可用，属环境行为）。若窗口起不来又需要功能，
  可用 `--server-only` 启动后在同机浏览器访问；REST 与 MCP 不受此条影响。
- 根因已定位（e517，2026-11-28）：同一字节的 `Python.Runtime.dll` 放在 G: 卷上时，pythonnet 的
  `Assembly.LoadFrom` 报 `NotSupportedException 0x80131515`「尝试从一个网络位置加载程序集…启用 loadFromRemoteSources 开关」；
  把同一文件复制到 C: 本地卷后 `LOADFROM_OK`。该程序集为 3.1.0.0 / .NETStandard 2.0 / 445,952 B / 无 Zone.Identifier；
  G: 与 C: 都是 Fixed Drive、无 `net use`/`subst` 映射；.NET Framework 4.8.04084、无 CoreCLR。
  因此这不是 pythonnet 缺陷或打包缺件，而是**运行时按卷位置把程序集判为远程来源**。本机 `import clr` 失败同因。
- 规避（安装说明中的一条）：安装目录放在**本地固定卷**（如 `C:`）；从网络位置或受限令牌启动的会话里，
  窗口初始化可能失败，此时 REST 与浏览器入口仍可用（`--server-only`）。功能集合不受影响。
- 仍未完成：**未装 Python 的干净 Windows 主机 + 普通（非管理员）交互账号**上的同一回执（R-P11-1/R-P11-4）。
  R-49 已按 clear_when 结案（e638/e645/e646 + e618 的安装说明），本条只保留「干净环境未验证」这一句。

### 4.4 打包版的知识库检索：r126/r128 载荷会返回 500，已在 r130 候选中修复（R-51）

- **现象**：安装后的桌面端/浏览器里访问 `GET /api/kb/search?q=…` 一律 500；聊天流因此始终带 `degraded=知识检索失败`。
- **影响**：打包版的知识库检索会返回 500，用户拿不到检索结果；排盘、导出、PDF 等其它路径不受影响。
- **原因**：冻结版里模块把 `KB_DIR` 解析成 `_internal`，而数据文件放在 `_internal/knowledge-base/bazi_kb.db`，于是打开的是新建的空库，查询报 `no such table`。源码树正常。
- **修复状态**：`knowledge-base/bazi_kb.py` 已改为在冻结版按 `sys._MEIPASS` 解析 `knowledge-base/` 子目录（源码树行为不变），候选 `20261124r130` 的载荷探针返回 `/api/kb/search` 200 且 `count=5`，聊天流不再带 `degraded`。**已发布的 r126 载荷与 r128/r129 候选仍是旧行为**；候选 **r131**（`XuanJiZi.exe` `c24cfdc5…`）已含该修复，实测 `/api/kb/search` 返回 200 且 `count=10`（e599）。
已发布给用户的仍是 r126，因此现象要等发布身份切换（F 项）后才对用户消失。

## 5. 本地数据明文落盘

- SQLite 主库与备份文件为明文，无静态加密、无密钥轮换（R-P10-2）。隐私边界与数据留存策略见 `docs/user/data-and-privacy.md`。
- 影响范围：能读到磁盘的人即可读到命盘数据；共享机器上需自行加密卷。

## 6. 真实模型调用与费用（2026-10-30 起部分已执行，且有边界）

- 2026-10-30 经用户明示授权后，已按预算单 v4 执行 **DeepSeek 单路**真实调用（总上限 USD 50、最多 212 次；费用门逐次最坏预留 1048576 输入 token + 冻结输出上限）。明细见台账 `evidence/p081-ledger.jsonl`、原始 usage 审计 `p081-ledger.usage_audit.jsonl` 与运行明细 `p081-runs/`。
- **Anthropic 分支未执行**：本机 `.env` 只提供 `DEEPSEEK_API_KEY`，无 `ANTHROPIC_API_KEY`；双 provider 计划中的 Anthropic 一半记为「凭据缺失、未执行」，不是通过。
- **输出上限 8000 tokens 下的实测（e136 勘误后口径）**：P1 主批 100 次中 **33 次** `completion_tokens` ≥ 8000（只能称「触顶代理率 0.33」，本批未采样 `finish_reason`，故 0.33 不是经终止原因核证的截断率）；其中**正文为空 32 次**，两者**交集 11 次**、空正文但未触顶 21 次。P2 复用批 10 次：触顶 1、正文为空 2、交集 1、空且未触顶 1。可见正文平均 1792.08 字符（范围 0–7332）／3331.4 字符（0–5606），均值已含空正文。34 条空正文的 `reasoning_tokens` 等于 `completion_tokens`，支持「可见答案预算被推理耗尽」的解释，但**未保存 `finish_reason`，每条终止原因记为 UNKNOWN**，不做进一步推断。
- **本批是旁路实验，不等于产品默认请求**：P1/P2 走「排盘 → 预分析 → 提示装配 → 知识库检索 → HTTP 发送」的旁路复刻，冻结输出上限 8000 且**未显式注入 thinking 开关**；产品源码默认输出上限 16384、thinking 默认 disabled（`config.py:78`、`claude_api.py:448`）。因此上述质量数字只能表述为「8000 tokens / 未指定 thinking 的旁路结果」。2026-10-31 已按用户要求切到 **DeepSeek Flash（thinking enabled、max_tokens 393216、上下文与输出按模型最大）**并离线验证（86 passed），但**尚未用该配置发起新的真实批次**（需具名授权）。
- **无检索证据快照**：P1/P2 全部 110 次调用 `kb_gejue_count=0`，运行明细未保存知识库检索证据快照，因此「有证据支撑」只能在提示文本层面成立，不能追溯到具体歌诀/规则条目。
- **供给缺口另立一条（R-15）**：`name` 主题（`取名 姓名`）在 `bazi_kb.db` 里没有任何歌诀命中——三种修法实测均为 0（见 `evidence/e143-r14-fix-recall-matrix.json`）。这不是检索缺陷，即便 R-14 修好，取名相关输出仍无歌诀证据。
- **R-14 已按 r120 §3 合同落地（2026-10-31，e164）**：`knowledge-base/bazi_kb.py::search_gejue` 对普通空白分隔多词改为「逐词取候选 → 按稳定 ID 去重保留最佳 rank → 按 (rank, rowid) 截 top_n」；单词、显式 AND/OR/NOT、引号短语、category 分支与 LIKE 回落语义均不变。真实库只读复测：7 个主题由 0 条恢复到 5 条（0.2–2.2 ms），`name` 主题仍 0（R-15）。10 例独立 fixture 测试 + 51 passed 回归。**注意**：命中数增加只是召回修复证据，不代表分析准确率提升；检索命中变化会使 evidence 哈希改变，从而生成新的分析条件身份，旧档案仍可按 ID 查看/导出。
- **`kb_gejue_count=0` 的根因与修复（R-14，2026-10-31）**：产品 `topic_kw_map` 八条查询全是多词，旧实现直接 `gejue_fts MATCH`，FTS5 多词为隐式 AND 且零命中不回落 LIKE，故八个主题恒零命中——也就是 P081 那 110 次真实调用里聊天提示从未带歌诀。现已按 r120 §3 逐词合并修复（见上一条）；P081 那批历史输出仍是修复前状态，`kb_gejue_count=0` 属历史事实，不会被回填。
- **未进入产品档案链**：本批未创建 `archive_id`、未走候选校验与发布链、未覆盖聊天/页面/PDF 同源复用；`candidate_validation`/`publish_status` 均为 `not_applicable_bypass`/`not_published`。
- **prompt cache 复用已观测**：P1 cache hit token 占比 0.8206、P2 0.9922——只证明 provider 提示缓存命中，**不证明 `archive_id` 正式结论复用**。
- **质量报告可复跑**：`python scripts/p081_quality_report.py`（只读运行明细与账本，不发送请求）重建 `evidence/p081-quality-report.json`，分列空正文/纯空白/明确 length/其他失败，并标注 UNKNOWN 终止原因。
- 未配置对应 API Key 时服务不外呼，自动降级。
- 影响范围：真实输出质量只在「DeepSeek、20 组冻结样本、5 次重复、输出上限 8000、未指定 thinking」的旁路范围内可陈述；跨 provider 对比、产品默认参数下的质量、档案复用链的端到端口径均仍未验证。

### 7.1 验证「体系」在仓库里，验证「状态」与构建产物按约定外置保管（R-74，2026-12-08 裁定）

这一条在 2026-12-08 之前写的是「验证体系全部未纳入 git 跟踪、只能拿到工作树快照」。那句话已经被干净克隆复验推翻了一半，现按裁定口径改写：

- **在仓库里的**：门禁与校验脚本（`scripts/`）、测试套件（`tests/`）、runbook 与台账的文档结构，全部由 git 跟踪；从远端分支克隆后这些可以直接执行，且能用 `python scripts/run_gate_battery.py` 跑出结构化结果。
- **不在仓库里的**：台账本体 `evidence-index.json`（约 49 MB）与 `evidence/` 目录、`dist/` 构建产物。它们被 `.gitignore` 刻意排除，按外部保管管理。因此**在干净克隆里跑门禁不会全绿**：63 个门中有 30 个的输入是这些未入库的状态文件（分类与逐门原因见台账目录 `gate-state-requirements.json`，可用 `python scripts/check_gate_state_requirements.py` 校验该表与电池门集一致）。
- **源码身份怎么锚定**：交付源码身份以 Git 提交 + 台账目录 `source-identity.json`（逐文件 sha256 清单，按 LF 归一字节计算）共同锚定，而不是以工作树快照锚定。要复核某次交付，检出对应提交，重算 `python scripts/record_source_identity.py --check` 即可。
- **对使用者的含义**：安装版行为不受影响（安装包是构建产物，不含这些脚本）；但「报告里写的那份通过记录」只能回到对应的台账快照复核，不能只凭 clone 复现。裁定原文见 `docs/acceptance/software-delivery/r13-2026-10-22/2026-12-08-r74-clone-scope-adjudication.md`，交付物件的位置清单见同目录 `delivery-package-locations.md`。

## 7. 测试基线仍有既有残余失败（非本版回归）

全量非 E2E 最近一次实测（**e665**，2026-12-02，现行工作树）：**4601 passed / 6 failed / 6 skipped / 11 deselected / 1 xfailed**（844.78 s）。
其中 4 条是长期存在的 phase8 冻结链（R-04/R-05/R-66×2），另 2 条是测试自身的编码契约问题（R-82，`tests/test_classic_supply_wiring.py` 的子进程解码），**不是产品回归**：设 `PYTHONIOENCODING=utf-8` 后该文件 23 passed、全量回到 4 条。
历史基线：e195（2026-10-31）2975/4/8/7/11、e91 2769/5/8/12、e156 2900/4/8/11：

- 5 项 phase8 既有失败（`tests/test_phase8_marriage_capability.py` 的 blob 绑定/再生成/双跑/reconcile）：根因是冻结产物链未随产品演进重生成（e99/e109）；修复须走再冻结仪式，方案与执行器已备（`r85-s2-refreeze-candidate-plan-20261028.md`、`scripts/refreeze_v2_executor.py`），**执行未授权**。
- 现行 4 项失败全部是 phase8 冻结链：`TestKbEquivalence::test_regeneration_deterministic`（R-04）、`TestComputabilityProbe::test_double_run_byte_identical`（R-05）、`::test_reconcile_subtype_passes` 与 `::test_reconcile_full_sections`（R-66×2）。
- 11 项错误：11 项 `test_generate_acceptance_manifests` 在 DSH bash/msys git 环境下 fixture 失败——**R-07 已定案为环境限定**（同一套在 pwsh 下 28 passed，`evidence/e89-manifests-pwsh-host.log`）；1 项 `test_archive_multiprocess` 是首次观测到的启动竞态（R-13），已按 TOCTOU 根因修复并复验（e93/e94/e95）。
- **R-08 已定位并修复（2026-10-31，e155）**：`test_case_retrieval` 的超时不是 flake——`case_retrieval.py --chart` 会构造
  `SentenceTransformerEmbeddingFunction('paraphrase-multilingual-MiniLM-L12-v2')`，模型已本地缓存但未声明离线时
  sentence-transformers 仍向 HuggingFace Hub 探测，不可达网络下实测 **656.9s**（置 `HF_HUB_OFFLINE=1` 后 **7.8s**，81×）。
  已在 `tests/test_tools.py` 声明离线，单测 17.16s 通过；全量套件复验见本文件更新后的第 7 节数字。

## 7.5 离线/内网环境的两个前置动作

- **案例检索是「加权简单匹配」，不是语义检索（R-72，2026-11-28）**：`/api/tools/case/search` 在冻结版里没有
  chromadb／向量模型，实际使用的是 `simple_match()`：按日主五行（+30）、月令地支（+20）、最强五行（+10）与
  五行分布距离（+20/+10/+5）加权排序，返回前 N 条基准盘案例。返回值里的 `similarity` 就是该分数除以 100，
  不是向量相似度。修复前冻结版会因基准盘未随包而恒返回 `[]`；修复后基准盘随包，工作目录不影响结果。
  资源缺失时接口返回 503（`error=case_resources_missing` 并带路径），与「正常零命中」的空数组区分。
- **声明 HuggingFace 离线**：无外网时请设置 `HF_HUB_OFFLINE=1`、`TRANSFORMERS_OFFLINE=1`。否则案例检索
  （`knowledge-base/case_retrieval.py --chart`）会先花数分钟做 Hub 探测再回退，用户体感为"卡住"。测试已内置该声明，
  **产品代码未改**（有网环境不受影响）。
- **模型服务需要可达 endpoint**：`api.deepseek.com` 不可达时聊天/分析不会静默降级为假结果，而是报错；费用门在发送前
  预留、失败按未知费用顶格结算。

## 8. 四类已知质量缺陷（R-19 已修复，其余待授权）

以下四项在 2026-10-31 的机器核验中被查出并留证。R-19 的修复只改校验器判定、不改已发布内容，已在 2026-11-02 落地并经回归验证；其余三项的修复会改变产品行为或 tracked 数据，仍先登记、等授权：

- **R-17 失败候选无限累积**（`e190`/`e191`）：同一条件每次被校验拒绝都会新增一条 `status=failed` 的归档行，无去重、无上限。单条约 43 KB（正文仅约 360 B，大头是结构化字段），1 万条失败候选约 **410 MB**。短时间连续失败会被 429 速率限制拦住（第 31 次起），但长期分散失败仍会累积。清理策略（留最新 / hash 去重 / TTL）未定。
- **R-18 引文章名部分错标**（`e196`/`e200`/`e201`/`e202`）：穷通宝鉴 13 条引文的 `source_chapter` 指向错误章节（如「五月丙火」12 条实际在「四月丙火」），另有 116 条属「缺『总论』后缀」的命名粒度问题、4 条为多章通用句。引文原文本身全部可在书内查到（`literal_missing=0`），**错的只是章节归属**，影响按章溯源。
- **R-19 校验器主语归因缺口（已修复，e234/e256）**：`日主庚金身旺`（无逗号）曾被归为「其他主体」而绕过自相矛盾检测。现已补三条规则（无主语分句只有空前缀/连接副词/「可视为、属于」框架才继承日主；token 后紧跟「判定/判断/口径/结论/假设/前提」不算断言；「本地预分析/算法判/系统判/模型判」引出的结论不算正文断言）。111 份真实输出重放：自相矛盾检出 0 处（原 12 处误判）、非空阻断 62→56、代理误拒率 0.8052→**0.7273**，真矛盾（`日主庚金身旺。日主庚金身弱。`）仍拦。残留「误拒/漏拒」需人工判定（包在 `docs/acceptance/.../q4-validator-review-packet.md`）。
- **R-20 章级归因覆盖不足**（`e202`/`e203`/`e266`/`e313`）：**322 条**引文无法做章级核验（穷通宝鉴 14 / 三命通会 152 / 子平真诠 156）。子平真诠 156 条按原文逐字反推后 **155 条章名唯一确定、1 条歧义**（「三十九、论偏官」，4 个候选文件同分），故未写入检查器。另全库 619 个章文件中有 **5 个**存在切分问题（4 个混装两章、1 个章名与首章标题不一致），见 `proposals/r26-chapter-split-audit.json`。

影响范围：R-17 只影响磁盘占用与失败记录可读性；R-18/R-20 影响「引文能否精确定位到章」，不影响引文是否存在；R-19 影响自动拦截能力（更宽松时坏输出可能被放过），不改变已发布内容本身。

## 8.5 构建产物与发布血统：r126 安装器与清单在本机丢失（R-86，已按裁定收口）

2026-12-03 本机上的 `dist/`（发布产物目录）被删除，其中包括已发布 r126 的两个安装器、候选 r131 的 default 安装器、
各次构建的 `manifest-*.json` 与保全清单。已用留存的副本找回三件（r126 载荷本体、r131 noreg 安装器、r131 onedir 主程序）
并逐字节校验，但**安装器本体与清单没有副本**；2026-12-08 裁定（方案 C）认定这批缺件不可恢复、不再追讨，
改以新一轮统一构建 + 仓库外备份副本替代。

影响：已经装在你机器上的程序不受影响；受影响的是 r126 这一版的交付包第 1 项无法再当场证明你手里的安装包
就是清单里记录的那一份。**替代办法**是从 r136 起的统一构建产出安装器、清单与外部备份副本，按新血统复核；
在此之前的候选只作为重建候选，不得拿 r126 的清单去推断它们的字节。

## 8.6 现行候选 r136 已在本机完成安装验证；干净 Windows 仍未验（R-90 已结案，R-P11-1 仍 open）

- 2026-12-09 在本机（Windows，管理员交互会话）对 r136 双变体做了完整实机链：noreg 显式目录安装 → GUI 起窗（句柄/标题/截图）→
  `/api/health` 200、`/api/kb/search` 200 → Playwright 冒烟（干净数据目录 0 控制台错误、0 页面异常、0 4xx-5xx）→ 静默卸载零残留；
  default 变体静默装到默认目录、HKCU 卸载键字段齐全、按 `UninstallString` 卸载后目录/键/快捷方式全消失。用户库 `bazi_data.db`
  （4,911,104 B / `6104F1BE…`）全程逐字节不变，用户目录 `changed=0`。
- 因此 r136 可作为**本机已验证**候选，但仍**不是**已验收交付件：未在干净 Windows 虚拟机或他人机器上验证（R-P11-1）、未签名、
  未做多用户与升级路径验收，用户最终验收也未做。
- 已知限制：①同一套冒烟在**本机真实用户库**上会出现 1 条渲染错误与 4 条 429（源见 R-95 空八字盘、R-96 测试写真实用户库，
  两者都不影响干净安装路径）；②从 `G:` 盘直接运行安装器会静默失败（rc=1），须先复制到本地盘并解除文件锁定。


## 9. 支持与反馈

私有项目，无公开支持渠道与 SLA。问题以台账 `docs/acceptance/software-delivery/r13-2026-10-22/decisions.md` 与 residue-registry 记录，由维护者处理。
