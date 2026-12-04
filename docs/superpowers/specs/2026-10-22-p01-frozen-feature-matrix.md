# P01 首版功能与用户验收冻结（2026-10-22）

> 本文件是软件交付 goal 阶段 P01 的交付物：把 F1–F11 与 D01–D13/R1/R2 收口成一份可冻结的首版契约。
> 冻结含义：后续阶段不得在实现中擅自改变本文件的支持域、口径与验收方式；需要变更必须写下变更原因、影响范围与证据，并经用户裁定。
> 依据：`docs/superpowers/plans/2026-10-22-xuanjizi-software-delivery-harness-goal.md` §7 P01、`docs/superpowers/specs/2026-10-22-mvp-decisions.md` D01–D13、`docs/superpowers/specs/2026-10-21-mvp-scope-and-acceptance.md` F1–F11、`docs/superpowers/specs/2026-10-21-analysis-archive-revision-contract.md` §3–§6。

## 1. 支持域（冻结）

| 维度 | 冻结值 | 依据 | 越界行为 |
|---|---|---|---|
| 公历出生日期 | 1900-01-01 – 2100-12-31 | `api_server.py` BirthInfo 校验（monthrange 校验日） | 422 |
| 农历输入 | 1900–2100 农历年（含闰月），经 `iztro_py==0.3.5` 转换 | D01 | 转换失败 → 422 `lunar_conversion_failed` |
| 性别 | `male` / `female` | BirthInfo 字面量 | 422 |
| 出生时刻 | `hour` 0–23、`minute` 0–59；未声明 `hour_unknown` 时缺省 0 分、0 时按子时处理 | BirthInfo | 越界 422 |
| 时辰未知 | `hour_unknown=true` → 只返回候选盘，不生成正式分析 | D03 | 分析入口 422 `hour_unknown` |
| 地点 | 内置地点库字符串（中文城市名/国际城市名），解析经 `_find_location_info`；≤3 字符别名要求整体相等 | D11 | 无法识别 → `correction="unavailable"`，不静默按北京 |
| 时间口径 | `civil`（默认，服务端自动真太阳时校正）/ `true_solar`（用户已自行校正，跳过） | D11 | `use_solar_time=true` 与 `time_basis="civil"` 冲突 → 422 |
| 子时规则 | 23:00 换日：日柱与子时时干同按次日日干；不提供流派切换 UI | D10 | 无（单一口径） |
| 历法后端 | `iztro_py==0.3.5`，仅应用自身解释器；缺失即显式失败 | D01 | 不返回成功命盘 |
| 内置农历表 | 仅 `_ALLOW_BUILTIN_FALLBACK=True`（测试/验收）可用，生产默认关闭 | D01 / C7 | 越界抛 `LunarConversionError` |
| 节气表 | `knowledge-base/solar_terms.json`：1900–2100 主表 + 1899/2101 缓冲年，共 4872 项，全部含时刻 | D09 | 缺失条目 → 表优先失败后公式兜底，或起运 15.0 天兜底并留痕 |
| 网络 | 联网=显式配置的 DeepSeek（默认）/Anthropic，两者不自动互备 | D02 | 不跨商回退 |
| 离线/降级 | 本地预分析（`auto_analyze`）可用；产物标注「本地预分析（未经 AI 校验）」，入库状态不是正式分析 | F10 / D13 | 不得冒充正式档案 |

## 2. 主题与流派（冻结）

- 分析主题：`sihechu`（四柱总论）、`career`（事业）、`marriage`（婚恋），来自 `prompt_engine.py:6-10` `SYSTEM_PROMPTS`；未知主题回落 `sihechu`。
- 提示词版本 `srp_v1`，推理协议 `xuanjizi_srp_v1`（`prompt_engine.py:14`），二者进入分析条件身份（`analysis_conditions.py` E 组）。
- 流派：本版只发布一套口径——子平（十神/五行/旺衰/格局/用神）+ 真太阳时 + 23:00 换日；不提供紫微流年流派切换、不提供早/晚子时切换。
- 紫微斗数盘（`calculate_ziwei`）作为命盘组成输出，但不参与 F4 正式结论的判定权重，仅作展示依据。

## 3. 输入校验与错误码（冻结）

| 场景 | 端点 | 结果 |
|---|---|---|
| 日期越界/非法月日 | `POST /api/chart` | 422（pydantic） |
| `time_basis` 与 `use_solar_time` 冲突 | `/api/chart`、`/api/chart/candidates` | 422（pydantic `model_validator` 抛 ValueError；无自定义错误码） |
| 农历转换失败/后端缺失/越界 | `/api/chart` | 422 `lunar_conversion_failed`（`LunarConversionError.to_dict()`） |
| `hour_unknown=true` 调分析入口 | `/api/analyze`、`/api/chat/stream` | 422 `hour_unknown` |
| 未知地点 | `/api/chart` | 200，`true_solar_info.correction="unavailable"` |
| 档案不存在 / 不属该盘 / 未发布 | `/api/analyze`、`/api/reports` | 404 / 409 / 409 |
| 请求账本非法状态过滤 | `GET /api/requests?status=` | 422 |

## 4. 实体关系与「什么不算重新排盘」（冻结）

```
person(命主) ──1:n── chart_version(命盘版本, chart_content_hash)
                          ├── base_analysis(基础分析, 结构化结论, 证据/反证据)
                          ├── period_analysis(时段分析, 按年/大运切片)
                          ├── analysis_archive(档案, condition_key, 状态机)
                          │        └── archive_revisions / consultation_fact
                          └── report(页面/PDF 视图, 绑定 archive_id)
```

- **不触发重新排盘**：姓名不同、问法不同（同义词组归一）、主题 tab 不同、历史浏览、页面刷新、换浏览器。
- **触发新命盘版本**：出生资料任一字段变化、时间口径变化（civil↔true_solar）、真太阳时校正结果变化、历法后端或计算版本变化。
- **触发新分析身份（同盘）**：主题、知识库版本、提示词/协议版本、模型 provider/model、记忆开关、追问请求文本、咨询事实集合（`fact_set_hash`）。
- 基础判断（旺衰/格局/用神）只由 `auto_analyze` 的确定性规则产生；AI 只解释与展开，不得翻转基础判断（违反即校验层拒绝发布）。

## 5. F1–F11 冻结表（状态 = 截至 2026-10-22 实测）

| 功能 | 冻结行为 | 验收方式（可执行） | 当前状态与证据 |
|---|---|---|---|
| F1 排盘 | 同一出生资料排出逐字节相同命盘；含 `time_basis`、`correction`、`day_offset`；节气交界/子时跨日/闰月与独立参考一致 | `python -m pytest tests/test_bazi_calculator_pillars.py tests/test_bazi_calculator_zi_hour_rule.py tests/test_lunar_calendar_backend.py tests/test_bazi_calculator_time_basis.py -q`；`python scripts/verify_chart_acceptance.py` | 已落地；D0/D2/D3/D4 PASS，D1（内置后端 2315）为历史退役记录；**缺** `calc_version` 与 `lunar_backend` 字段（P03/P04） |
| F2 命主与命盘保存 | 改出生资料生成新命盘版本，旧版本及其分析可原样读回 | 测试：改资料→断言旧 chart 与旧档案字节不变 | **未实现**（`charts` 表无版本列；属 P04/P07 剩余） |
| F3 本地预分析 | 同命盘内容输出恒定；每条核心判断带证据与反证据 | `pytest tests/test_bazi_calculator_e2e.py -q`（快照间接覆盖 pre_analysis）；**待补**：独立预分析确定性测试 | 已落地（`auto_analyzer.py:34`；`judgments[].evidence/counter_evidence`），缺独立回归测试 |
| F4 AI 综合分析 | 同条件二次请求调用模型 0 次，直接读已发布档案；报告含依据与版本号 | `pytest tests/test_archive_reuse.py -q`（模型调用计数） | 已落地（P04/P06，evidence e11/e17） |
| F5 追问对话 | 追问锚定同一档案版本；同义问法不翻转核心判断 | `pytest tests/test_consultation_facts.py tests/test_archive_reuse.py -q` | 部分：档案复用与同义归一已证；核心判断翻转守卫依赖校验层（P07） |
| F6 分析档案 | 每次修订新版本身份不可变，带原因/差异/影响范围 | `pytest tests/test_archive_contract.py tests/test_consultation_facts.py -q` | 部分：事实修订已落地；**修订版重新发布未实现**（R-P06-4，需模型调用授权） |
| F7 PDF 导出 | 同档案版本重复导出文本一致；首页写版本/口径/依据/降级状态 | `pytest tests/test_api.py -k "pdf or analyze" -q` | 部分：archive_id 取数已落地；**版本页眉与降级标注未实现**（D04） |
| F8 历史记录 | 列表区分 正式/候选/已废止；打开历史看到当时内容 | `pytest tests/test_archive_contract.py tests/test_api.py -q` | 部分：档案列表接口存在；前端历史 UI 未实现 |
| F9 不确定性呈现 | 证据冲突的判断在所有入口持续显示「存在分歧」及双方证据 | 构造临界盘测试 + 多入口断言 | **未实现**（仅预分析层有 counter_evidence 字段） |
| F10 故障降级 | 断网/超时明确标注，降级产物不入正式档案 | `pytest tests/test_model_request_ledger.py -q`（流内错误→failed，不发布） | 部分：发布门禁已落地；界面标注与 fallback 状态字段未实现 |
| F11 反馈 | 反馈关联到具体判断与档案版本 | 测试：反馈记录含 `analysis_version_id` | **未实现**（`feedback` 表仅 chart_id） |

## 6. 里程碑定义（冻结）

- **M1 源码可达性**：同一出生资料 + 固定分析条件，跨进程重启、跨会话、跨聊天/页面/PDF，读取同一份已校验且有证据的正式结论；纠错与更新有新版本、原因与差异。验收：`pytest tests/test_archive_reuse.py tests/test_archive_multiprocess.py tests/test_archive_single_flight.py tests/test_model_request_ledger.py -q` + 证据 e11/e13/e16/e17/e18。
- **M2 安装交付**：干净 Windows 环境从安装包启动 → 建库 → 排盘 → 知识查询 → 本地分析 → 含图 PDF 全通，不依赖开发机缓存/测试目录。验收：安装包 SHA-256 + 冒烟脚本输出（P11，需打包授权）。
- **M3 试用发布**：真实模型一次完整链路（含 AI→PDF）+ 费用记录 + 独立审核 + 用户最终验收。验收：真实调用日志、费用汇总、用户签认（D13）。

三者服务同一目标，M1 通过不等于整体完成。

## 7. 旧文档矛盾收口

1. `2026-10-21-mvp-scope-and-acceptance.md` 中「F1 缺计算版本号/历法后端声明/候选盘」——候选盘（D03）与后端声明（D01）已实现；**计算版本号仍未实现**，转入 P03/P04（`calc_version` 字段）。
2. 同文档「F4 每次必重新请求模型」——已被 P04/P06 档案复用取代，旧描述作废。
3. 同文档「F6 缺状态生命周期」——`archive_contract.py` 已落地候选/已验证/已发布/被取代/失败/历史未验证六态，旧描述作废。
4. 校验层与 §4「AI 不得重定基础判断」的落点：交接契约文档 §0 规定由校验层（P07）实现，不在档案层实现；P01 只冻结规则，不宣称已实现。
5. `2026-10-21-chart-core-acceptance.md` 的 C11 内置后端 2315 失败为**退役后历史记录**，保留分母不删；R1（正式退役）需用户裁定。

## 8. 未闭合与外部依赖

- R1：内置农历后端正式退役（删除 `_builtin_*` 与 D1 断言集）——需用户裁定。
- R2：Skyfield/JPL 独立天文轨（节气时刻第二独立来源）——需依赖安装授权。
- P01 已定稿支持域，但 F2/F9/F11 与 F7 版本页眉仍需后续阶段实现，交付前不得宣称 F1–F11 全绿。
