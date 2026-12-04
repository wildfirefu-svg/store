# Phase 3 排盘核心验收：设计书

- 日期：2026-10-21（Asia/Shanghai）
- 状态：DRAFT v1。案例集与 runner 未建；C 区偏差未修。
- 上游：十二阶段路径 Phase 3；范围冻结 `2026-10-21-mvp-scope-and-acceptance.md`；契约 `2026-10-21-analysis-archive-revision-contract.md`
- 验收目标（引自路径）：核对公农历、节气、真太阳时、跨日、子时、时区、起运等边界；统一 API/桌面/报告的计算入口；与独立参考案例逐项对照，支持范围内必需案例全部通过；无法确定出生时间时显示候选命盘。

---

## 1. 统一计算入口核对结论（已核实）

**成立**：全部运行时入口汇入 `bazi_calculator.compute_chart`(:2096)——API `api_server.py:48,283`；MCP `mcp_server.py:39,50`；桌面端内嵌 API（desktop_app.py 薄壳）；报告/PDF 消费已存 chart JSON，不重算；auto_analyzer 只消费 chart 字典（auto_analyzer.py:34）。

**一处缺口**：MCP 入口不传 `use_solar_time`（mcp_server.py:50 仅 7 参），MCP 用户排不出真太阳时盘 → 修复清单 F1。

## 2. 现状盘点（只读侦察，全部有 file:line 证据）

### 2.1 八维覆盖矩阵

| 维度 | 现有覆盖 | 参考系 | 判定 |
|---|---|---|---|
| 1 公历→四柱干支 | test_accuracy.py 100 例金标 0 容忍 + pillars 8 例 | 独立（"手工+元亨利贞网"，**但整体描述、无逐例溯源**） | ✅ 最强，需补溯源 |
| 2 农历转换（含闰月） | **零专门测试**；快照一律 monkeypatch 冻结后端（bazi_snapshot_helper.py:24-26）；/api/lunar-to-solar 端点（api_server.py:1041-1043）无测试 | 无 | ❌ 完全空白 |
| 3 节气时刻与月柱切换 | pillars :85-123 分钟级边界**仅 2 条** verified fixture；表 3624 条仅 121 条(3.3%) verified=True（bazi_calculator.py:187-194） | 半独立（证"按表切换"，不证"表对"） | 🟡 表本身未验证 |
| 4 真太阳时 | location_matching 3 例 + e2e 开关 + 快照 | **仅自洽**（特征化锁定引擎输出） | 🟡 无天文对照 |
| 5 跨日/子时 | pillars :134-151 + e2e 快照 zi_hour | 仅自洽；spec 自认锁的是"当前行为而非公认正确"（2026-07-17 spec :214） | 🟡 流派未拍板 |
| 6 时区/海外 | LA/马来西亚 3 例 | 自洽；无海外金标、无跨午夜、无 DST | 🟡 |
| 7 起运与大运 | 方向四组合（独立规则）；**起运值仅自洽**（单例 2.5±0.3，dayun :32-35） | 混合 | 🟡 起运精度无独立参考 |
| 8 流年 | time_context :74-106 含 1900 边界 + fail-closed | 定义性算术，无需外部参考 | ✅ 充分 |

### 2.2 已证实的偏差/疑点（C 区，验收前必须定性：修或声明）

| # | 问题 | 证据 | 处置建议 |
|---|---|---|---|
| C1 | 真太阳时修正跨午夜**丢日**：三分支均 `total_minutes % 1440`，日柱仍按原日期 | bazi_calculator.py:1877/1889/1896 | 真 bug → 修 + 回归测试 |
| C2 | compute_chart 起运**不带出生时分**（默认 00:00），起运天数丢时刻 | bazi_calculator.py:2138 | 真 bug → 修（传校正后时分） |
| C3 | 节气公式精度自认 ±5 分钟（:91）、"84% accuracy"（:114）；起运 junction 用公式而非 verified 表（:841,:857） | 同左 | 起运切换点改用 verified 表，公式仅兜底 |
| C4 | 公式 JD 时区疑点：_jd_to_date 按 J2000 UT 还原，与本地钟点直接比较，未见 UTC→UTC+8 | bazi_calculator.py:123-133,:846,:862 | 定性：证实或证伪，修或注释 |
| C5 | 节气表 96.7% 条目未 verified（3503/3624） | bazi_calculator.py:187-194 | 验收集对全表做 L2 交叉核对 |
| C6 | iztro 与内置农历后端一致性从未校验（spec 明示推迟） | 2026-07-17 spec :172,:197 | 升级为验收必做项（机器差异风险 G6 的直接对策） |
| C7 | 内置农历表越出 1900-2100 **静默返回输入值**，无告警 | lunar_calendar.py:204-205,:218-219 | 改为显式报错（输入已被 BirthInfo 1900-2100 拦住，但引擎层应 fail-closed） |
| C8 | 时辰未知被静默按 0:00 排 | api_server.py:251-252 | 见 §5 候选盘设计 |
| C9 | 金标 100 例无逐例溯源元数据 | test_charts.json；spec :199 自认 | 验收前补 source/verified_at |
| C10 | 地点表（385 中国/238 国际城市/331 时区条目）未抽检 | bazi_calculator.py 数据区 | 抽样对照权威时区数据库 |

### 2.3 资产结论

- **可直接复用为验收证据**：test_accuracy.py（100 例金标，补溯源后）、pillars 节气 fixture 组与口诀规则组、derived :88-96 十二长生教科书表、time_context 流年组。
- **不算验收证据**（自洽/特征化，仅防回归）：全部 9 个快照、location_matching、zi_hour 组、起运单例。
- **现成弹药**：.venv 已有 iztro_py 0.3.5 + lunar_python 1.4.8 + LunarCalendar 0.0.9，**没有任何测试用它们做交叉对照**。

## 3. 验收参考系原则（三层，自洽性测试永不算验收）

- **L1 官方历书（最高权威）**：紫金山天文台《1900—2025年日历》历表（公历/农历/纪日干支/节气逐日对照，pmo.cas.cn 公开 PDF）；香港天文台公农历对照表开放数据（含 API，data.gov.hk）。用于：农历转换、纪日干支、节气日期。
- **L2 异实现交叉**：lunar_python / sxtwl / iztro_py——与被测实现无共同代码源。用于：节气**时刻**（分钟级）、真太阳时天文量、起运天数、批量全表核对。
- **L3 教科书规则**：五虎遁/五鼠遁/十神/十二长生等口诀——规则级独立断言（已有，保留）。
- 被测实现自身输出、内置表、快照 = **自洽证据**，只允许用于回归门禁，不进验收报告。

## 4. 必需案例集与 runner（Phase 3a 交付）

新建 `tests/chart_acceptance/`（全新目录，不触碰任何既有 tracked 数据产物）：
- `cases_l1_lunar.json`：公历↔农历对照案例。覆盖：每年至少 2 日（1900-2025 抽年）、全部闰月年份的闰月首末日、1900-01-31（春节）/2100 边界、年月日干支。参考值来源字段逐例填（L1 页码或 HKO API 抓取时间）。
- `cases_l2_solar_terms.json`：24 节气时刻案例。覆盖：1900-2100 间每个节气至少 4 个年份（含 1900/2100 边界年），分钟级断言（容差 ±2 分钟，超出记 fail 不静默）；月柱切换点前后各 1 分钟各取一例。参考值 = lunar_python/sxtwl 双源一致值（两源不一致的案例单列人工核）。
- `cases_true_solar.json`：真太阳时海外金标：≥6 城市（含跨午夜修正、含 DST  jurisdiction 至少 1 例、含日期变更线附近 1 例），每城 ≥2 时刻。
- `cases_zi_hour.json`：子时组——按**用户拍板的流派**（§6 裁定-1）生成；两派各留一组对照数据存证。
- `cases_dayun.json`：起运案例 ≥10，独立来源（元亨利贞/第三方排盘器截图存档 + lunar_python 复核），精确到 0.1 岁。
- `golden_100_provenance.csv`：test_charts.json 100 例逐例溯源补录（C9）。
- `tests/chart_acceptance/runner` = `scripts/verify_chart_acceptance.py`：按维度跑上述案例，输出 `docs/acceptance/chart-core-<date>.md` 报告（逐维 pass/fail、失败案例原文、参考源、引擎版本、历法后端及版本）。支持 `--backend iztro|builtin|both`（C6 一致性对照）与 `--update-suspect-list`（只记录不通过的可疑项，供人工裁定，不自动改数据）。

**通过标准**：L1 案例 100% 通过；L2 节气时刻容差内 ≥99% 且全部 24 节气的月柱切换方向 100% 正确；真太阳时金标 100%；起运案例容差 ±0.2 岁内 100%；两后端一致性案例 100% 一致；C1/C2 修复后回归通过。**任何 fail 不得以调容差消除，必须定性为数据错/引擎错/参考错三者之一并记录。**

## 5. 时辰未知候选命盘（Phase 3c 设计提案，待裁定-3 拍板后实施）

- 输入：`hour=None`（BirthInfo 改为 Optional；**未知与 0:00 严格区分**）。
- 输出：同日 12 个时辰候选盘（三柱相同，时柱 12 种），每盘标注时柱、日主强弱差异摘要；跨晚子时边界自动拆出次日三柱变化的第 13 候选（按拍板流派）。
- UI：候选列表 → 用户选定某时辰 → 该盘成为 chart_version；未选定前**不进入 AI 分析**（分析必须锚定确定盘）。
- API：`POST /api/chart/candidates` 返回候选集；选定走现有 /api/chart。
- 已存在弹药：data/cases_real_db.json 80+ 条"时辰不详"真实案例可作用户测试场景；tools/hour_inference.py 反推逻辑后续可作辅助（不在首版）。

## 6. 必须用户拍板的学派问题

1. **晚子时日柱是否换日**（23:00 后算次日的换日派 vs 现状"日柱不换+时干用次日干"混合派）。这是命理判断本身的分歧，不是代码 bug——现状已特征化锁定（pillars :134-151），改规则 = 改产品口径，必须拍板。两派案例数据都会准备（§4 cases_zi_hour）。
2. 候选盘范围：仅"展示+选定"，还是含 12 盘对比摘要（MVP §7 待裁定-3）。
3. 真太阳时是否默认开启（MVP §7 待裁定-4）。

## 7. 分期实施

| 子阶段 | 内容 | 依赖 |
|---|---|---|
| 3a | 案例集目录 + runner + L1/L2 数据抓取脚本（HKO API、lunar_python/sxtwl 批量生成参考值并留证） | 无（下一轮开工） |
| 3b | C1/C2/C3/C4 修复 + 回归测试；C7 fail-closed；F1（MCP use_solar_time） | 3a 的节气/起运案例先行（先建验收再修，TDD） |
| 3c | 候选盘 API + UI | 裁定-1/2/3 拍板 |
| 3d | 全量验收跑批 + 报告发布（docs/acceptance/） | 3a-3c |

**纪律**：3b 的每处修复必须先有 3a 的失败案例复现，再修，再同一案例通过（AGENTS.md §8 目标驱动验证）。

---

## 8. 验收首跑结果（2026-10-22，Round 6）

runner `scripts/verify_chart_acceptance.py` + 案例集 tests/chart_acceptance/（L1 锚点 13 + L2 案例 7714，参考实现 lunar_python 1.4.8，生成器 scripts/generate_chart_acceptance_refs.py 已通过 L1 锚点自检）。报告：docs/acceptance/chart-core-2026-10-22.md。**SUMMARY: 3179 FAILURES** —— 验收门禁自此真实生效。

| 维度 | 结果 | 定性 |
|---|---|---|
| D0 引擎 vs L1 官方锚点（13） | ✅ PASS | — |
| D1 内置农历后端 vs L2（双向全量 2315 案例） | ❌ 2315/2315 案例至少一项失败 | 引擎错（C11/C13） |
| D2 iztro 后端 vs L2（edges 444 案例） | ❌ 71 fail，全部 l2s 正月初一类 | 引擎错（C12） |
| D3 节气（日期 1080/时刻 32/切换 674） | ❌ 793 fail = 表日期错 555 + 公式日期错 188 + 切换 18 + 月支 18 + 时刻 14 | 数据错为主（C14/C15） |
| D4 纪日干支 vs L2（4319） | ✅ PASS | 日柱引擎正确 |

**首跑新确认的缺陷（全部有实证，非推测）：**

| # | 问题 | 证据 | 处置 |
|---|---|---|---|
| C11 | 内置 `_builtin_lunar_to_solar` 系统性错误：total_days 从 1900-01-01 起算（默认农历年与公历年对齐，实际 1900 春节 1/31）；且 :250 死代码在 m=12 时 IndexError 崩溃 | lunar_calendar.py:216-264；D1 l2s 全灭 + ENGINE-CRASH | 3b 重写或 fail-closed |
| C12 | iztro 桥 l2s 从 `date(ly,2,1)` 起扫 400 天：春节落在 1 月的年份（约半数，如 1900/1903/2033）找不到目标 → **静默打印恒等值**，_call_iztro 当成功解析 | lunar_calendar.py:60-71 桥代码；探针 l2s(1900,1,1)→{'sy':1900,'sm':1,'sd':1} 而真值 1/31 | 3b：窗口改 1/1 起 + 无命中必须报错（exit≠0），_call_iztro 校验失败回退 |
| C13 | 内置 s2l 1900-1901 漂移 1-3 天（如 1900-06-15 期望五月十九实得五月十七）；iztro 与 lunar_python 互洽 → 错在内置表/逻辑 | D1 s2l 失败明细 | 3b：内置表与 lunar_python 全量对账修正，或弃用内置表 |
| C14 | **solar_terms.json 未 verified 条目（3503/3624=96.7%）是公式推算值，与天文实况偏差 ±1-3 天**（如 1950 清明 表4/7真4/5、2000 冬至 表12/24真12/21——冬至 12/24 天文上不可能）；月柱边界、节气切换、起运日期全被污染（起运 3 天折 1 年 → 2 天表错 ≈ 起运年龄错 0.67 年）。golden 100 之所以从不报警：49 例贴节出生中仅 3 例落入 (真,表] 区间且全部恰好避开错误日 | D3 表错 555/816 案例；probe 1950-04-06 引擎给卯月（真值辰月）；表值逐年 ±1~±3 漂移、年中过零——公式生成指纹 | **3b 头号修复**：以权威源重生成 1900-2100 全表并逐条 verified。**注意：knowledge-base/*.json 属 tracked 数据产物，重生成须用户授权** |
| C15 | 公式兜底区（1900-1949，表外）节气日期偏差 1-3 天 | D3 公式错 188/264 | 随 C14 一并解决（扩表覆盖 1900-1949 后公式仅作越界兜底） |

**首跑同时证伪的疑虑**：日柱引擎（纯公历日差法）4319 例全对——日柱可信；iztro 的 s2l 与 lunar_python 全样本互洽——iztro s2l 可信。生产月柱/起运风险集中在 C14/C12/C11。

**3b 修复顺序更新**：① C14 节气表重生成（授权后，影响面最大）→ ② C12 桥窗口+校验 → ③ C11/C13 内置后端（或裁定弃用内置后端、iztro 列为硬依赖）→ ④ C1/C2 真太阳时跨日/起运时分 → ⑤ C7 fail-closed。每步先跑本门禁看失败案例消失，再跑全量 pytest 防回归。

**新增待用户裁定**：
- （9）是否授权以 lunar_python/sxtwl 为源重生成 solar_terms.json（tracked 数据产物变更）；
- （10）内置农历后端：修，还是弃用并把 iztro_py 列为硬依赖（与待裁定-1 联动，推荐后者——两个后端=两套事实源，与"相同条件相同命盘"目标冲突）。

---

## 9. C1/C2/C16/C3 修复登记（2026-10-22，Round 8）

用户采纳 `2026-10-22-mvp-decisions.md`（D01–D13）后，先于裁定顺序完成第 ③ 组（C1/C2/C16/C3）——理由：该组与 C12/C14 无耦合，且能立刻消除"跨日/时辰被静默吞掉"的错误结果。

**RED 先证**：新建 `tests/test_bazi_calculator_true_solar_crossday.py` + `tests/test_bazi_calculator_dayun_birthtime.py`，首跑 7 failed / 1 passed；C16 顺排实得 5.0（15 天兜底）、逆排实得 1.0（当年公式节气 + max 选错候选），证实"仅扩年份不够、junction 必须表优先"。

**改动**：
- `calculate_true_solar_time` 收敛为单一跨日计算并返回 5 元组 `(h, m, minutes, method, day_offset)`；早退分支补 `day_offset=0`。
- `compute_chart`/CLI：`chart_date = 出生日 + day_offset`，`cy/cm/cd` 用于四柱/紫微/真太阳时展示与推算；**dayun 仍传民用时间**（D09 时间基准：不能与 UTC+8 节气时刻混减）。
- 新增 `_jie_moment_from_table()` / `_find_jie_junction()`：起运交界表优先（跨 ±1 年），无表年份才回退公式，删除 15.0 天硬编码兜底（仅保留"两向都无候选"的防御分支）。
- `api_server` POST /api/solar-time、`mcp_server` bazi_true_solar_time 响应新增 `day_offset`（MCP 的 use_solar_time 缺口 F1 留待第 ④ 组）。

**验证**：目标测试 20/20 PASS；5 例快照逐字段枚举后确认差异仅新增 `day_offset=0` 与起运修正（male_1993 2.3→2.4、female_1988 5.0→5.1（原值正是兜底）、solar_my 3.0→2.9 且大运年龄同步、zi_hour 9.5→9.2），无四柱变化，按 spec §5 人工复核后重生成。

**已知未授权溢出**：`docs/phase8/marriage-capability/computability_probe.json` 的 days_to_junction/starting_age 随起运修正变化（如 10.33→10.5、3.4→3.5）；该 tracked 数据产物未获重生成授权，保持旧值并在报告中标注。

---

## 10. C12/D01 修复登记（2026-10-22，Round 9）

**问题复现**：旧 l2s 桥从 `date(ly,2,1)` 起扫 400 天，春节落 1 月的年份找不到目标 → 静默打印恒等值被当成功。用例：`lunar_to_solar(1990,1,5)` 旧实现返回 `(1990,1,5)`，独立参考 lunar_python 为 `(1990,1,31)`。

**改动**：
- `lunar_calendar.py` 移除子进程桥（`_IZTRO_BRIDGE` / `_find_python` / 多解释器探测）：D01 要求只用应用自身解释器 → 改为进程内导入 iztro 0.3.5 自带的 `solar_to_lunar` / `lunar_to_solar`（无需扫描）。
- 失败显式化：新增 `LunarConversionError`（`to_dict()` = `{code:'lunar_conversion_failed', operation, arguments, reason}`）；public API 失败一律抛错，不再静默回退内置近似值。
- 内置实现保留给测试/历史对照，受 `_ALLOW_BUILTIN_FALLBACK=False` 开关控制（默认关）；snapshot helper、快照重生成脚本、验收 runner D1 各自显式开启。
- 统一口径：REST 增加 `exception_handler` → 422 + `{'error': {...}}`；MCP `_calc_chart` 捕获后以同一 `to_dict` JSON 作为 isError 文本。
- `_IZTRO_PYTHON` 保留为 gate 探针兼容字段，固定 `sys.executable`（iztro 可导入时）。
- `config.IZTRO_TIMEOUT` 现已无使用方（进程内调用无超时），变量保留，标注为 Phase 11 打包时清理项。

**验证**：
- 新增 `tests/test_lunar_calendar_backend.py` 8 项：1990/1993/2004/2012/2020/2023 春节（全部落 1 月）+ 闰月 + 往返 + 单解释器约束 + 显式失败 + 内置仅在测试开关下可用 + REST 422 结构化错误。全 PASS。
- 验收门禁 D2（iztro vs L2，444 案例/888 检查）：71 fail → **0 fail**；D0/D4 仍 PASS；D1 仍 2315 fail（内置后端历史记录，D01 后不作生产路径）；D3 仍 793 fail（C14/C15，下一步）。
- 性能：进程内转换 ~4.7ms/次（旧子进程 ~300ms+/次，旧 l2s 每次内部最多 400 次 s2l）。

---

## 11. 当前进度（截至 Round 12）

| 裁定顺序 | 内容 | 状态 |
|---|---|---|
| ① | C12 + D01（l2s 桥 / 统一 iztro 后端 / 取消静默回退） | ✅ 完成（§10） |
| ② | C14/C15 + D09（重建节气表，月柱与起运同源） | ✅ 完成（§12；D09 剩余项已于 §17 完成：1899/2101 缓冲节气 + `verified` 不再控制精度） |
| ③ | C1/C2/C7（跨日 / 出生时分 / 越界失败） | ✅ 完成（§9、§13） |
| ④ | D10 子时规则 | ✅ 完成（§14） |
| ④ | D11 真太阳时口径 | ✅ 完成（§15，含 3 项未闭环） |
| ④ | D03 时辰未知候选盘（引擎+API） | ✅ 完成（§16，UI 与档案字段待后续阶段） |
| ④ | 完整验收（全量回归 + 验收报告定稿） | 🔄 本轮收尾中 |

---

## 12. C14/C15 + D09 修复登记（2026-10-22，Round 10）

**旧表缺陷证据（复现而非推断）**：
- 旧 `knowledge-base/solar_terms.json` 3624 项（1950–2100），其中仅 121 项 `verified=True`（每年只有「立春」一项），3503 项是 `[月,日,-1,0,false]` 公式推算值。
- 121 项 `verified` 项对照 L2（lunar_python）：37 项完全一致、41 项差 1 分钟（取整差），其余为明显错项——1955|立春 旧 16:18 vs 22:17、1960 差 -180 分、1961–1963 差 -179 分、个别 +267/+449/-479 分。
- 3624 个同键项中 **2490 项日期与新值不同**（约 69%），佐证 C14「公式推算逐年 ±1~3 天」。
- 影响面：`get_solar_term_info` 对非 verified 项走 `term_minutes=-1` 日期级比较（bazi_calculator.py:187-193），月柱切换可早/晚一整天；起运 junction（C15/C16）取公式节气，跨年落空还硬编码 15.0 天兜底。

**参考系**：
- L1：香港天文台（HKO）「二十四節氣的日期及時間資料」2024、2025 两年 × 24 = 48 条，落盘 `tests/chart_acceptance/cases_l1_solar_terms.json`（含 source_url / mirror_urls / `tolerance_minutes: 2`）。HKO 页面表格由 JS 渲染不可直取，经其转载页转录（`.tmp/fetch_hko_anchors.py`，一次性抓取脚本，不进版本库）；转录值与 lunar_python 最大偏差 1 分钟（HKO 四舍五入到分 vs 寿星取整）。
- L2：lunar_python（寿星天文历）JieQi 表——与引擎实现（iztro 农历 / 自有干支）不同源，但不是独立天文实现。

**改动**：
- 新增生成器 `scripts/generate_solar_terms.py`：1900–2100 × 24 = **4824 项**，全部 `[月,日,时,分,True]`（分钟级时刻），数据取 lunar_python 逐年合并 4 个锚点的 JieQi 表并过滤 `moment.getYear()==year`；自带三重校验——结构校验（键形状 / verified / 时刻合法 / 24 条齐全 / 按时刻排序后与「小寒→冬至」标准序列一致 / 相邻间隔 10–20 天）、L1 锚点校验（±2 分钟）、旧表 diff 报告；`--check` 只校验不写。
- `knowledge-base/solar_terms.json` 按用户授权整表重生成（4824 项，全部 verified=True，UTF-8 单行 JSON）。文件中每个年份都有分钟级真值，`term_minutes=-1` 的日期级分支在生产数据上不再被触发（代码分支保留，由单测用合成条目覆盖）。
- D09 同源同基准：月柱（`get_month_pillar` → `get_solar_term_info`）、起运（`_find_jie_junction` → `_jie_moment_from_table`）、节气切换三处现在读同一张表、同一时基（UTC+8）、同一精度（分钟），消除「月柱查表、起运用公式」的混基准。

**验证（全部实跑）**：
- 生成器：结构校验 PASS、L1 锚点 48 条 PASS（容差 ±2 分钟）、diff 报告「旧表 3624 项 → 新表 4824 项；同键日期一致 1134（其中时刻修正 1097，含旧 verified 项修正 84），日期改变 2490」。
- 验收 runner `scripts/verify_chart_acceptance.py`（report: `docs/acceptance/chart-core-2026-10-22.md`）：
  - D3 节气：**793 fail → 0 fail**（日期 1080 表错 0 / 公式错 0、verified 时刻 1080 错 0、切换 2160 错 0、月支错 0，检查数 3240，表条目 4824）。
  - D0（L1 官方锚点 13 项）、D2（iztro vs L2，444 案例/888 检查）、D4（纪日干支 4319 案例）保持 PASS。
  - D1（内置农历后端 vs L2）仍 2315 fail：D01 后该后端仅测试/历史对照路径，待裁定是否删除（C11）。
- D3 检查逻辑本身修正：旧的「当日 12:00 应为本节气」在分钟级真值下是错误断言（时刻晚于 12:00 的节气当天 12:00 仍属上一节气，旧跑出的 674 切换错大半源于此）。现改为「节气时刻前 1 分钟 = 上一节气（按 L2 时刻序列，跨年取上一年末项）、节气时刻整点 = 本节气、节名对应月支正确」。
- 单测调整 `tests/test_bazi_calculator_pillars.py`：`test_jingzhe_month_boundary_date_only` 拆为 `test_jingzhe_month_boundary_minute`（真值 2024-03-05 10:22 分钟级切换）+ `test_date_only_term_switches_by_date`（monkeypatch 注入合成 `verified=False` 条目覆盖日期级分支，不再绑定「某年某节气未核验」这一易变状态）+ `test_solar_term_info_minute_switch`；该文件 24 passed。
- e2e 快照 5 份重生成并逐字段复核（`git diff` + 临时 diff 脚本）：变化只有 `dayun_summary.starting_age` 与 `da_yun` 十段 `start/end_age`——male_1993 2.4→2.7、female_1988 5.1→5.2、solar_my 2.9→3.0（十段各 +1 岁）、zi_hour 9.2→8.8、female_2000 7.6→8.1；四柱、十神、神煞、紫微、真太阳时字段零变化。手算校验一例：female_2000 出生于 2000-12-31 08:00，女命阳年逆排，前一节大雪表值 2000-12-07 03:37 → 24.18 天 ÷ 3 = 8.06 年 ≈ 8.1（旧公式表给 7.6）。快照/神煞/紫微/节气单测合计 153 passed（4 skipped）。

**顺带修复的测试基础设施缺陷（C12 溢出，非产品缺陷）**：`lunar_calendar._call_iztro` 原只检查 iztro binding 是否可导入，不检查 `_IZTRO_PYTHON` 开关 → C12 重写后 `freeze_lunar_backend`（快照测试固定内置后端）失效，快照实际跑 iztro 而 `_meta.lunar_backend` 仍写 `builtin`，表现为紫微十二宫全部漂移。现 `_call_iztro` 同时检查 binding 与 `_IZTRO_PYTHON`，开关恢复单一语义（生产 = sys.executable，快照 = None）。

**残余风险 / 待裁定**：
- 1900–2100 中只有 2024、2025 有独立 L1 锚点；其余年份表值仅 L2 单一来源（与引擎不同源，但无第二独立天文实现交叉，sxtwl 未安装）。完整验收前需决定是否引入第二参考实现（如 sxtwl）或接受 L2 单一来源并记录。
- 旧表 2490 项错误日期意味着：任何依赖旧表的既有报告 / 存档数值（月柱边界、起运年龄）都可能有误。本轮只重生成快照与验收产物，未触碰 `docs/phase8/` 等历史产物（未获授权）。
- D1 内置后端 2315 fail 保留为历史记录；是否直接删除该后端代码（C11）待用户裁定。

---

## 13. C7 越界失败 + L1 日期锚点 + 金标 3 例裁定（2026-10-22，Round 11）

### 13.1 C7：内置农历表越界改为显式失败

- 复现（旧行为）：`_builtin_solar_to_lunar` / `_builtin_lunar_to_solar` 在年份越出 1900–2100 或内部索引越界时 `return (year, month, day, ...)` —— 静默把输入当输出，调用方无法区分「转换成功」与「没算」。C12/D01 后该后端仅为测试/历史对照路径（`_ALLOW_BUILTIN_FALLBACK=True`），但静默回退仍是 fail-open。
- 修复（`lunar_calendar.py`）：四处静默返回改为 `raise LunarConversionError(operation, args, f'builtin lunar table covers 1900-2100 only, got {year}')`；`_builtin_lunar_to_solar` 转换后年份推过 2100 也抛错。
- 测试（`tests/test_lunar_calendar_backend.py`，10 passed）：`test_builtin_out_of_range_fails_closed`（1899/1800/2101/2200 双向均抛错且 operation/reason 正确）、`test_builtin_in_range_still_works`（表内年份行为不变，同时锁定 C11 已知偏差，防止误当正确性证据）。
- 产品路径不受影响：生产走 iztro（进程内），REST 侧 `LunarConversionError` → 422 结构化错误（§10），MCP 侧转 RuntimeError JSON。

### 13.2 L1 日期锚点：HKO 年曆文字档 1901–2100 全量

- 来源：HKO 开放数据「年曆文字檔」`https://www.hko.gov.hk/tc/gts/time/calendar/text/files/T{year}c.txt`（逐日「公历日期/农历日期/星期/节气」，UTF-8 BOM，繁体节气名）。1901–2100 共 200 份全部抓取解析（一次性脚本 `.tmp/fetch_hko_term_dates.py`，不进版本库），落盘 `tests/chart_acceptance/cases_l1_solar_term_dates.json`（`precision: date-only`，200 年 × 24 = 4800 条）。
- 校验结果：与重建后 `knowledge-base/solar_terms.json` 逐条比对 **4794/4800 一致**；6 条不一致全部是距午夜 ≤12 分钟的边界条目——1912 小雪（HKO 11/23 vs 表 11/22 23:48）、1913 秋分（9/24 vs 9/23 23:52）、1917 大雪（12/7 vs 12/8 00:00）、1927 白露（9/8 vs 9/9 00:05）、1928 夏至（6/21 vs 6/22 00:06）、1979 大寒（1/21 vs 1/20 23:59）。两个独立实现分钟级差异即可翻日，无法据现有来源判定谁对，登记为已知残余风险（生成器 `MIDNIGHT_BOUNDARY_MINUTES = 15` 只允许此类边界分歧，其余日期不一致一律 FAIL）。
- 生成器 `scripts/generate_solar_terms.py --check` 输出：结构 PASS、L1 时刻锚点 48 条 PASS（±2 分钟）、L1 日期锚点 PASS（4794/4800 + 6 条边界登记）、现有文件校验 PASS。
- 残余：时刻仍只有 2024/2025 有 L1 锚点；1901–2100 其余年份的时刻为 L2 单一来源（lunar_python/寿星天文历）。日期层已由 L1 覆盖到全段。

### 13.3 金标 100 例：3 例期望值错误裁定

表重建后 `tests/test_accuracy.py` 从 PASS 变 3/100 失败（仅 month 字段）。逐例用独立 L2 节气时刻 + L1 日期锚点 + 五虎遁手工推导裁定（引擎输出只作比对，不作证据）：

| 案例 | 出生 | 交界节气（lunar_python，UTC+8） | 距交界 | 正确月柱 | 旧期望 | 裁定 |
|---|---|---|---|---|---|---|
| TC026 | 1992-10-08 07:00 | 寒露 10-08 08:51 | 早 1h51m | 己酉（酉月；壬年五虎遁寅壬→酉己） | 庚戌 | 旧期望错 |
| TC064 | 1994-04-05 12:00 | 清明 04-05 08:31 | 晚 3h29m | 戊辰（辰月；甲年寅丙→辰戊） | 丁卯 | 旧期望错 |
| TC093 | 2006-06-06 06:00 | 芒种 06-06 03:36 | 晚 2h24m | 甲午（午月；丙年寅庚→午甲） | 癸巳 | 旧期望错 |

- 三例的共同成因：旧金标按「日期级节气」标注（当天一律算新节气或旧节气），而正确规则是按节气**时刻**切换；三例出生时刻与交界时刻相距 1.8–3.5 小时，远大于两套实现的最大分歧（≤2 分钟），裁定不受分钟级不确定影响。L1 日期锚点同时确认三例的交界日期（1992 寒露 10-08、1994 清明 04-05、2006 芒种 06-06）与表一致。
- 处置：修正 `tests/test_charts.json` 中 3 例 `expected.month`，并在同一案例上追加 `corrections` 审计字段（date/field/from/to/reason/evidence），明细见 `docs/acceptance/golden-adjudication-2026-10-22.md`。修正后 `tests/test_accuracy.py` **100/100 PASS**。
- 未做的部分（C9 仍未闭环）：其余 97 例没有逐例分钟级溯源元数据；本轮只修正了被重建证明错误的 3 例，没有对 100 例重算。

### 13.4 本轮回归（2026-10-22，Round 11）

`python -m pytest tests/ -q -m "not e2e" --ignore=tests/test_revision_rail_dbg.py`（886s）：
**7 failed / 2542 passed / 8 skipped / 7 deselected**。

| 失败 | 定性 | 证据 |
|---|---|---|
| `test_phase8_marriage_capability.py` 4 项（blob_sha / regeneration_deterministic / reconcile_subtype / reconcile_full_sections） | 既有失败，与本轮改动无关 | HEAD（stash 改动后）同样失败；指向 `knowledge-base/bazi_kb.db` SHA 不一致 |
| `test_phase8_marriage_capability.py::TestComputabilityProbe::test_double_run_byte_identical` | 起运修复的预期溢出 | 差异只在 `days_to_junction` / `starting_age`；`docs/phase8/marriage-capability/computability_probe.json` 为被跟踪产物、未获重生成授权，保持旧值 |
| `test_api.py::TestChatStreamModelOutputs` 2 项 | 既有测试顺序/状态依赖 | 单独跑各 1 项均 PASS；同 class 一起跑即失败（共享 sqlite 会话摘要状态），与本轮无涉 |
| （上一轮出现的）`tests/test_tools.py::test_case_retrieval` | 环境 flake | 本轮全量中已 PASS；单独复跑 4 次中 3 次通过，失败时是 case_retrieval CLI 子进程在只读 HF 缓存下偶发失败；测试自身还有 `data` 未初始化掩盖错误信息的缺陷（未修，非本任务范围） |

`tests/test_accuracy.py` 修正 3 例金标后 **100/100 PASS**；`tests/test_lunar_calendar_backend.py` 10 passed；验收 runner 4/5 段 PASS（D1 为遗留内置后端，待裁定）。

---

## 14. D10 晚子时规则（23:00 换日）修复登记（2026-10-22，Round 12）

**裁定依据**：`2026-10-22-mvp-decisions.md` D10 —— 23:00 换日：日柱与子时时干共同按次日日干计算；不提供流派切换 UI；接受 23:00–23:59 历史结果变化，必须形成新计算版本；日柱换日不等于把民用日期/农历生日/节气时刻一律加一天。

**RED（先复现失败）**：新建 `tests/test_bazi_calculator_zi_hour_rule.py`（6 项，期望值由「1949-10-01 = 甲子」官方纪日锚点 + 纯日期差独立推算，不用引擎自算），首跑 **2 failed / 4 passed** —— 23:30 日柱仍是当日（旧混合派：日柱不换、仅时干用次日干）。

**改动**（`bazi_calculator.py`）：
- 新增 `ZI_HOUR_SWITCH_HOUR = 23` 与 `resolve_day_pillar(year, month, day, hour)`：`hour == 23` 时先 `date + timedelta(days=1)` 再 `get_day_pillar`，返回 `(gan, zhi, date_used)`；只影响日柱，不动民用日期/农历/年月柱。
- `get_hour_pillar(day_gan, hour, minute=0)` 去掉内部「23 点自行 +1 天」的分支，改为**纯五鼠遁**（时支由时辰决定；23:00 与 00:00 同为子支，时干由传入日干起）。换日职责上移到 `resolve_day_pillar`，避免同一规则在两处重复实现。
- `calculate_four_pillars` 与 `calculate_ziwei` 均改用 `resolve_day_pillar` 取日干支；紫微命宫/身宫依赖的时支仍为「子」，农历月日仍取民用出生日（D10 第三句约束）。
- `tests/test_bazi_calculator_pillars.py` 三条特征化测试按新契约重写：早子时不变；晚子时改为断言 `resolve_day_pillar(2024,2,10,23) == ('乙','巳')` 且 `get_hour_pillar('乙',23,30) == ('丙','子')`；「日柱不随 23 点切换」改为「日柱随 23 点切换」。

**GREEN**：`tests/test_bazi_calculator_zi_hour_rule.py` **6 passed**；`tests/test_bazi_calculator_pillars.py` + 紫微 + 神煞 + 金标 + 真太阳时/起运/lunar backend 九套件 **172 passed / 4 skipped**。

**金标 6 例随之失效（预期）**：`tests/test_accuracy.py` 由 100/100 变 94/100，失败项 TC014/TC018/TC023/TC045/TC067/TC086 全部是「夜子时」案例，且只有 `day` 与 `day_master` 变化（时柱不变 —— 旧实现时干本就用次日干，新实现日干已换到次日，五鼠遁结果一致）。逐例用「1949-10-01 = 甲子 + 日期差」独立推算次日日柱后修正，并在每例追加 `corrections` 审计字段（date/field/from/to/reason/evidence，与 §13.3 的 3 例月柱修正同一格式）：

| 案例 | 出生（夜子时） | 旧 expected.day/master | 新 expected.day/master |
|---|---|---|---|
| TC014 | 2005-01-05 23:00 | 己丑 / 己 | 庚寅 / 庚 |
| TC018 | 1970-12-31 23:00 | 乙酉 / 乙 | 丙戌 / 丙 |
| TC023 | 1999-12-31 23:00 | 丁巳 / 丁 | 戊午 / 戊 |
| TC045 | 2022-01-31 23:00 | 甲申 / 甲 | 乙酉 / 乙 |
| TC067 | 2023-01-21 23:00 | 己卯 / 己 | 庚辰 / 庚 |
| TC086 | 2002-12-31 23:00 | 癸酉 / 癸 | 甲戌 / 甲 |

修正后 `tests/test_accuracy.py` **100/100 PASS**。注：TC023 的次日 2000-01-01 = 戊午，与 L1 日柱锚点（§13.2/`cases_l1_anchors.json`）一致，构成额外交叉验证。

**e2e 快照**：`zi_hour`（1990-05-10 23:30）日柱 乙亥 → 丙子（独立算得 1990-05-11 = 丙子），快照 diff 共 91 项，全部是日柱变化的下游字段（`four_pillars` 19、`shensha` 21、`da_yun` 20、`shishen_stats` 12、`branch_relations` 7、`wuxing_stats` 5、`changsheng` 2、`day_master` 4、`nayin_wuxing` 1）；年月柱**干支本体**不变（只有十神随之改）。其余 4 份快照 0 diff。重生成后 `tests/test_bazi_calculator_e2e.py` **9 passed**。

**验收 runner 复跑（D10 后）**：D0 PASS 13 锚点、D1 FAIL 2315（内置后端遗留）、D2 PASS 888 检查、D3 PASS（4824 条目、0 错）、D4 PASS 4319 —— 与 D10 前一致，说明 D10 未破坏既有五个验收维度（D4 日柱案例集取正午/干支日期，不含 23 点边界）。

**"新计算版本"约束（D10 末句）**：23:00–23:59 出生的历史结果必然变化，属**计算口径版本变更**，不是缺陷修复。由于版本化分析档案（Phase 4）尚未实现，本轮只做到「规则集中在一处（`resolve_day_pillar`）+ 常量 `ZI_HOUR_SWITCH_HOUR` + 测试锁死 + 本登记」；Phase 4 落地 `chart_version` / `analysis_condition_key` 时必须把该规则纳入身份因子，禁止把 D10 前后两份结果当成同一版本的不同实现。

---

## 15. D11 真太阳时口径修复登记（2026-10-22，Round 12）

**裁定依据**：`2026-10-22-mvp-decisions.md` D11 —— 默认输入=出生地民用钟表时间并自动校正；显式区分「民用时间 / 已是真太阳时」，禁止重复校正；`use_solar_time=True` 旧语义（已校正、跳过服务端校正）不得直接反转；缺地点/时区必须明确标注无法校正；海外 DST/历史时区不能靠城市固定偏移冒充。

**RED（先复现）**：新建 `tests/test_bazi_calculator_time_basis.py`（11 项），首跑 **10 failed**：无 `time_basis` 参数、`true_solar_info` 无口径/校正状态、未知地点静默按 LA 校正。

**改动**
- `bazi_calculator.py`：新增 `TIME_BASIS_CIVIL`、`TIME_BASIS_TRUE_SOLAR` 与 `_resolve_time_basis()`（None 时按旧 `use_solar_time` 推导；非法值 ValueError；`use_solar_time=True` + `civil` = 冲突 ValueError）；`compute_chart(..., use_solar_time=False, time_basis=None)`；`true_solar_info` 增 `time_basis`、`correction`（`applied` / `skipped_already_true_solar` / `unavailable`）。
- **顺带修掉的真实缺陷**：`_find_location_info` 的国际城市匹配原为纯子串匹配，3 字母以内别名（`LA`）会把任意含 "la" 的字符串（`Atlantis`）静默解析成洛杉矶并"校正成功"（`method=longitude_correction`、`location_matched=True`）。改为「≤3 字符别名必须整体相等，否则才子串」，`Atlantis` 现在返回 `(None, None, None)` → `correction=unavailable`。
- `api_server.py`：`BirthInfo` 增 `time_basis` 字段（pattern `civil|true_solar`）+ `model_validator(mode='after')` 冲突校验（422）；`ChartCache._make_key` **仅在 time_basis 非 None 时**追加后缀，既有 chart_id 不变（已落库报告不受影响）；`get_or_create` 透传。
- `mcp_server.py`：`_calc_chart(..., use_solar_time=False, time_basis=None)` 与 `bazi_paipan` 工具参数补全（此前 MCP 完全不传 `use_solar_time`，为盘点缺口 F1）；另修既有缺陷 `_import_tool` 未把模块父目录加入 `sys.path`，导致 MCP 名学工具 `ModuleNotFoundError: No module named 'name_wuxing_data'`（`knowledge-base/name_analysis.py:23`）。

**GREEN 证据**
- `tests/test_bazi_calculator_time_basis.py` **11 passed**（含 API：接受 `time_basis='true_solar'`、冲突 422、未知地点 200 且 `correction=unavailable`）。
- 图表相关套件（e2e/神煞/紫微/pillars/金标/zi-hour/lunar backend/location matching/time_basis）**184 passed / 4 skipped**。
- 快照：5 份 e2e 每份恰好 4 项 diff，全部是新增 `solar_time`/`true_solar_info` 里的 `time_basis`、`correction` 两键（无任何数值变化）；重生成后 `test_bazi_calculator_e2e.py` **9 passed**。
- `tests/test_mcp.py` **25 passed**（修 `sys.path` 前该文件 3 failed）。
- `tests/test_api.py` **41 passed / 2 skipped / 1 failed**：失败项仍是既有 flaky `TestChatStreamModelOutputs`（共享 sqlite 会话摘要状态，与本次改动无关，见 §13.4）。

**未闭环（登记为后续任务，不冒充已解决）**
1. **海外 DST / 历史时区**：当前仍只用城市固定偏移，未查历史时区库。D11 明确要求不得靠固定偏移冒充，因此该项在实现前不能宣称「海外真太阳时已正确」。影响面：仅 `use_solar_time=False` + 海外地点 + 该地用夏令时的日期。
2. **时区显式覆盖未暴露到 API**：`calculate_true_solar_time(..., input_timezone_offset=)` 已支持显式偏移，但 `BirthInfo` 未暴露该参数（海外用户无法自证时区）。
3. **小时缺省歧义**：`BirthInfo.hour` 默认 0，与"未知按 0:00"仍无法在协议层区分；D03 用显式 `hour_unknown` 标志解决"用户知道未知"的场景，未声明者仍会被当成 0:00（文档 §5 的"严格区分"只完成了一半）。

**无同源自证、无放宽容差**：三个 `correction` 状态由「是否查得地点」直接决定，不含阈值；未知地点的 `adjustment_minutes` 断言为 0（不放宽到范围）。

---

## 16. D03 时辰未知候选盘（2026-10-22，Round 12）

**裁定依据**：`2026-10-22-mvp-decisions.md` D03 —— 时辰未知仅候选展示/选定，选定前不生成正式 AI 分析；候选按实际边界拆分、去重，不能用固定张数或区间中点充数；选定后仍须记录不确定区间。

**实现**
- `bazi_calculator.enumerate_hour_candidates(year, month, day, gender, location)`：按真太阳时划分为 **13 个互不重叠窗口**（早子时 00:00–00:59、丑至亥各 120 分钟、晚子时 23:00–23:59），每窗取窗口内代表时刻，先用 `calculate_true_solar_time` 的校正量反算回**民用钟表时间**，再以 `time_basis='civil'` 生成候选盘 —— 保证用户按候选给出的民用时刻调用 `/api/chart` 得到**同一张盘**。
- 每个候选返回：`index/label/zhi/solar_window(含 start_minus_one)/civil_window(日期+起点)/representative(民用时刻)/four_pillars/day_master/correction_minutes/uncertainty/windows[]`；同一四柱签名的窗口合并到 `windows[]`（去重，不出重复盘）；地点无法识别时附 `correction_note`。
- API：`BirthInfo` 增 `hour_unknown`；`POST /api/chart` 收到 `hour_unknown=True` → **422**（`code: hour_unknown`，明确要求先选候选）；新增 `POST /api/chart/candidates` → `{count, candidates, note, uncertainty}`，**不落库、不进入分析**。

**验证（`tests/test_bazi_calculator_hour_candidates.py`，6 passed）**
- 13 窗口无缝覆盖 00:00–23:59（相邻窗口 `prev.end == next.start_minus_one`）；
- 时支序列 `子、丑…亥、子`，早子时与晚子时日柱不同（D10 生效）；
- 代表时刻落在窗口内；马来西亚（校正 -81 分钟，晚子时代表时刻回落到**次日 00:50**）候选盘与其民用日期+时刻重算结果**逐字段一致**；候选四柱签名无重复；
- 未选定走正式接口 → 422；候选接口 → 200 且 `count == 13`。

**未闭环**
1. 前端候选列表 UI 未做（本轮只完成引擎+API；UI 属 Phase 8 统一入口）。
2. 「选定后记录不确定区间」需要在 Phase 4 档案里落为字段（当前只在候选响应中带 `uncertainty` 文案）；本期未改数据库、未做迁移（无授权）。

---

## 17. D09 剩余项：缓冲节气与 `verified` 语义解耦（2026-10-22，Round 12 收尾）

**背景**：D09 要求「主表 1900–2100，另需 1899/2101 缓冲节气供起运跨年查询（不扩展出生年份支持域）」，且「`verified` 不得仅因脚本生成成功便全部置 true；引擎若借该标志决定是否比较时分，需明确调整标志语义或读取逻辑」。§12 只完成了主表重建，这两条留待本轮。

**改动 1：缓冲年份**
- `scripts/generate_solar_terms.py`：`BUFFER_YEARS = 1`，`START_YEAR = 1900 - BUFFER_YEARS`、`END_YEAR = 2100 + BUFFER_YEARS`，注释写明缓冲年份不扩展出生域（`BirthInfo` 的 1900–2100 约束仍在 API 层把关）。
- 重新生成（授权内）：**4824 → 4872 项**；与上一版逐键比对：**同键日期一致 4824、时刻修正 0、日期改变 0**（即 1900–2100 的取值与 §12 重建结果完全相同，只新增 1899/2101 两年 × 24 项）。结构校验 PASS、L1 时刻锚点 48 条 PASS、L1 日期锚点 4794/4800 PASS（6 条午夜边界分歧照旧登记）。
- 新增 `tests/test_solar_terms_buffer.py`（4 passed）：
  - 1899/1900/2100/2101 各有 24 项；
  - 2100-12-30 顺排的起运交界 = 表内 **2101 小寒**（2101-01-05 21:06），证明缓冲年份被真正消费而不是公式兜底；
  - 1900-01-03 逆排的交界 = 表内 **1899 大雪**（1899-12-07 15:04）；
  - 顺/逆排方向字符串为 `'顺排'`/`'逆排'`（不是 `'forward'`/`'backward'`——首版测试写错方向导致断言落在错误分支，已按 `_find_jie_junction` 实际契约修正）。

**改动 2：`verified` 与时刻精确度解耦**
- `bazi_calculator.get_solar_term_info`：原来「`verified=True` 才按分钟比较，否则日期级」。现改为**由条目是否含钟点决定**：`val[2] >= 0 and val[3] >= 0` → 分钟级比较；`-1`（无钟点）→ 日期级。第五位 `verified` 不再参与计算，退化为来源标记（文档中明确：它是"计算来源"标记，不是"官方核验"背书）。
- 收益：① 语义与 D09 一致（不再用一个含义含混的布尔控制精度）；② 未来若要标记"仅日期、无时刻"的条目，只需写 `-1`，不必依赖外部约定的布尔值；③ 现有全时刻表行为零变化（`tests/test_bazi_calculator_pillars.py` 24 passed、e2e 9 passed、金标 100/100）。
- `tests/test_solar_terms_buffer.py::test_verified_flag_no_longer_gates_minute_comparison` 锁定三点：第五位 `True`/`False` 不影响分钟级结果；`-1` 即使第五位为 `True` 也退化为日期级（2024-03-05 10:00 由「雨水」变「惊蛰」且月支取 `JIE_MONTH_BRANCH['惊蛰']`）。

**验收复跑（改动后）**：`scripts/verify_chart_acceptance.py` → D0 PASS 13、D1 FAIL 2315（内置后端历史遗留，D01 不改写）、D2 PASS 888、D3 PASS（**表条目 4872**，日期 1080/公式 1080/时刻 1080/切换 2160/月支 0 错）、D4 PASS 4319；SUMMARY 2315 FAILURES（与改动前一致）。

**仍未闭环（明确不属于本条）**：`verified` 只是不再决定精度，**来源分级尚未真正落到数据结构上**——表中 4872 项全为 `true`，官方核验覆盖仍只有 2024/2025 时刻（48 条）与 1901–2100 日期（4794/4800）。要真正满足"区分计算来源/跨实现核对/官方核验"，需要 6 元素条目或独立 provenance 文件，属数据结构变更，列入 Phase 4 与档案版本化一起做（需另行授权）。
