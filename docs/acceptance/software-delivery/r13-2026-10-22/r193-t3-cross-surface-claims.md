# T3 跨面一致性证据：聊天 / 页面 / PDF（2026-11-03）

执行方：DeepSeek Harness 子代理 `proc-stability`。任务板：`task-7`。
依据：[2026-11-03-codex-r193-adjudication.md](2026-11-03-codex-r193-adjudication.md) §3。
新增测试：[tests/test_p03_cross_surface_claims.py](../../../../tests/test_p03_cross_surface_claims.py)（400 行，4 个用例）。

## 1. 口径与边界

- 裁定 §3 口径：PDF 以**冻结结构化结论** `archive.structured_json.local_analysis` 与**冻结命盘快照**
  `chart_versions[archive.chart_version]` 为准；不要求 PDF 字面等于聊天 narrative；但「仅标题、archive_id、几个词出现」
  不足以证明核心结论一致，须断言代表性 claim 的**值、极性、时段、支持/不确定状态、引用**在三面一致。
- 范围：单进程 TestClient + 本地 SQLite（`tmp_path` 隔离 `data_store.DB_PATH`）、stub 模型文本、本地 fpdf2 渲染。
- 零外呼、零付费；未改产品代码、未改既有测试、未触碰被跟踪数据；未做 git 操作。
- 本文件是**证据记录**，不构成 S/T 判据的正式验收，不自行把 T3 改「已验证」。

## 2. 方法

| 面 | 取数入口 |
| --- | --- |
| 聊天 | `GET /api/chat/stream`（SSE `done`）+ `data_store.get_analysis(analysis_id)` 回读 |
| 页面 | `POST /api/analyze`（页面报告 tab 用的同一 markdown 链）+ `GET /api/archives/{id}` 档案回读 + `GET /api/charts/{id}/reports(/archives)` 绑定 |
| PDF | `POST /api/analyze/pdf` → `GET /api/jobs/{id}` 轮询 → `GET /api/jobs/{id}/download` → pypdf 抽文本 |

比对规则：先做 `_squash()` 归一（去全部空白 + 抹平地缺字形 `→`），再按「行内取值 + 极性」断言；
PDF 的档号/状态经封面 meta 行（`档案 <末8位> · 命盘 v<ver> · 状态 <status> · …`）核对。

## 3. 断言清单（file:line 均为 tests/test_p03_cross_surface_claims.py）

### 3.1 `test_chat_page_pdf_share_core_claims`（:173）——同一档案的 claim/引用/时段三面一致

| 断言行 | 内容 |
| --- | --- |
| :185 | 聊天回读 `analysis.structured_summary.local_analysis` **逐字段等于**档案冻结结论 |
| :186 | 聊天 `analysis.ai_text` == 档案 `narrative_text`（同一正文，未被重算） |
| :189-191 | `archive_id` / `condition_key` / `chart_version` 在 done、`/api/analyze`、档案三处同值 |
| :198-202 | 旺衰：`total`+`grade` 同值出现在页面与 PDF 同行；**极性**（身强/身弱）无反向串行 |
| :207-213 | 格局：`pattern.name`/`verdict` 在页面与 PDF 同在；成格时同行不得出现「破格」 |
| :217-221 | 用神 `yongshen.用神.ganzhi`、年柱纳音在页面与 PDF 同值 |
| :228-230 | 7 条 judgments 的 `name`+`conclusion` 全部在页面与 PDF（归一后）逐字可核 |
| :239-242 | 每条非空 evidence 均在页面与 PDF 可核（引用不丢失） |
| :245 | 证据空槽 ≤1（见 §5.4） |
| :252-255 | 流年 3 组的 `year`+`ganzhi` 在页面与 PDF 同值 |
| :259 | 主题：三面同一 `condition_key`，档案 `G_request.topic` 非空（见 §5.3 字面缺口） |

### 3.2 `test_degradation_state_consistent_across_surfaces`（:262）——支持/不确定状态三面一致

| 断言行 | 内容 |
| --- | --- |
| :267-269 | 无降级场景：done.degraded == 页面 degraded == 空，PDF 封面无「资料降级」段 |
| :276 | 检索失败场景：档案 evidence `knowledge_retrieval.state == 'failed'` |
| :279-281 | done.degraded == '知识检索失败'，页面 degraded/conflict_note 与 done 同值 |
| :285-289 | PDF 封面同时携带「资料降级：知识检索失败」与（有冲突时）同一 conflict_note |

### 3.3 `test_page_and_pdf_use_frozen_chart_snapshot`（:292）——命盘快照冻结

| 断言行 | 内容 |
| --- | --- |
| :313-315 | 同一 `chart_id` 经 `POST /api/charts/save` 更新后 live version == 2，`chart_versions` 含 1、2 |
| :321、:323 | 旧档案页面与 PDF 的天干行**仍等价于 v1 命盘行** |
| :324 | 旧档案 PDF 不含 v2 命盘行（整行比对，避免字形重叠假阳性） |

### 3.4 `test_old_version_surfaces_keep_old_core_after_revision`（:327）——旧版导出旧核心

| 断言行 | 内容 |
| --- | --- |
| :364-367 | v1 档案回读 status=superseded，冻结结论与 narrative 原样，详情接口 200 |
| :371-374 | v1 页面核心 claim 仍是旧口径（不含修订标记），且页面 markdown **逐字与修订前相同** |
| :379-381 | v1 PDF 正文（剔封面 meta 行）与修订前逐行相同；封面「状态 superseded」、绑 v1 末 8 位 |
| :382-383 | v1 PDF 不含 v2 档号、不含修订标记 |
| :387-391 | v2 页面/PDF 承载新核心（修订标记），封面 published、绑 v2 档号，正文与 v1 不同 |

## 4. 实跑结果（真实退出码）

命令（仓库根，PowerShell/ops_bash）：

```
./.venv/Scripts/python.exe -m pytest tests/test_p03_cross_surface_claims.py -q -p no:cacheprovider
```

输出：

```
....                                                                     [100%]
=============================== warnings summary ===============================
.venv\Lib\site-packages\fastapi\testclient.py:1
  ... StarletteDeprecationWarning: Using `httpx` with `starlette.testclient` is deprecated ...
-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
4 passed, 1 warning in 17.50s
```

- 退出码：**0**；复跑一次（`4 passed, 1 warning in 15.56s`）亦通过，用例非抖动。
- `./.venv/Scripts/python.exe -m ruff check tests/test_p03_cross_surface_claims.py` → `All checks passed!`（退出码 0）。
- 产物污染：测试内每个 PDF job 结束即删除自己产生的 `report_<job_id>.pdf`；跑前/跑后仓库根 `report_*.pdf` 数量一致（227 → 227）。

## 5. 发现（按性质分级）

### 5.1 结论：三面在数据层面同源一致

同一 `local_analysis` 一份数据同时驱动：聊天记录（`structured_summary.local_analysis`）、页面报告
（`/api/analyze` 的 markdown）、PDF（`/api/analyze/pdf` → `report_builder.build_mode1_report`）。
代表性 claim（旺衰综合、格局名/成否、用神、纳音、7 条判断及全部非空证据、3 组流年）在三面取值一致、
极性无反向；降级/冲突状态三面一致；命盘快照与旧版导出均冻结。**本轮未发现需改产品代码的跨面不一致缺陷。**

### 5.2 已识别契约缺口（非阻断，需产品决定是否补）

1. **复用路径的聊天面无结构化 claim**：第二次同消息请求 `reused:true` 的 done **不含 `analysis_id`**，
   其写入的 `analyses.structured_summary` 只有 `{'archive_reuse': True, 'archive_id', 'condition_key'}`
   （无 `local_analysis`），model_output 的 `structured_reasoning_json.local_analysis` 为 `None`。
   ⇒ 复用场景的「聊天面」只能经 `archive_id` 定位结论，无法经 analysis 记录自证。测试因此只用首发生成做
   claim 断言；该缺口如实登记，未用断言硬凑。
2. **PDF 缺 `→` 字形**：字体子集无该字形，PDF 文本把 `日主身强→格局用财星` 渲染成 `日主身强格局用财星`。
   文字不要求逐字相同（裁定允许），测试用归一化比对；但意味着「PDF 与原文字面一致」不可作为判据。
3. **主题（topic）无字面出处**：`G_request.topic='wealth'` 不在页面 markdown 与 PDF 文本中出现，主题一致性
   只能靠 `condition_key` 同一性与档案冻结 factors 覆盖（:259）；未臆造不存在的字段。
4. **数据质量观察**：`格局用神` judgment 的 `evidence` 含 1 个空字符串槽（4 条中 1 空），三面渲染同一份数据，
   不构成跨面不一致（:245 上限 1）。

### 5.3 未验证范围

- 真实模型输出（全部用 stub 文本替代）：真实 narrative 的措辞差异、模型侧改写未覆盖。
- 仅验证 `dark` 模板；`modern/scroll/night` 模板未验证。
- 桌面端（pywebview）与 MCP 入口未验证（本环境无法离线驱动）。
- 并发/多进程下的跨面一致性（本任务只做单进程顺序链路）。
- 评审侧「引用 ID 集合」：judgments 只带 evidence 文本，`rule_id` 不进 PDF 渲染，故按「证据文本」而非 ID 集合核对。

## 6. 下一步

1. 交独立审核：核对 §3 断言与 §5 缺口是否覆盖裁定 §3 的全部义务。
2. 由裁决方决定是否把 5.2.1（复用面 structured_summary 缺 `local_analysis`）列为产品缺口任务。
3. T3 判定不得由本文件直接升级；需审核裁定后更新 `stability-obligation-assertion-map.md`。
