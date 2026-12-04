# R-P03-1 裁定请求：天文差门语义（e60 FAIL 归因与处置选项）

- 日期：2026-10-23（**2026-10-26 更正**：按收尾裁定 §3 更正 e62 坐标口径与归因撤回，见 1.3 末「2026-10-26 更正」块）
- 请求人：软件交付 harness 代理（lead）
- 关联裁定：2026-10-23-codex-r1-time-basis-adjudication.md §2（R-P03-1）
- 关联证据：e60（TT 对照全量重算 FAIL）、e61（dev_TT 分布归因）、e62（VSOP87 第三源交叉——**坐标口径已裁定为 astrometric/apparent 错配，其归因撤回**，见 evidence/e62-conflict-vsop87-crosscheck.json 与 2026-10-26-codex-e62-coordinate-probe.json）
- 性质：**仅请求裁定，未修改任何门、任何代码、任何数据表。**

## 1. 事实基线（已留证）

### 1.1 e60（验收器 v2 全量重算，2026-10-23）
- 4872 项（1899-2101×24）；gates：anchors_pass=True，astronomy_pass=**False**，precision_civil_pass=False（超差 323），official_conflicts_pending=6，ok=False；RESULT FAIL EXIT=1。
- 天文差门（|dev_TT|≤2.0s）：184/4872 通过，4688 项超差，max dev_TT=62.2s。
- 产物：evidence/e60-run.log、e60-solar-terms-tt-comparison.json。

### 1.2 e61（dev_TT 分布归因）
- 全量 4872 行导出（--rows-out，不改验收语义），分布：min −1.476 / q25 14.928 / median 30.151 / q75 45.247 / max 62.2（秒）；5s 桶各≈400 项平坦；60–65s 桶 26 项；负值 42 项；全部 ≤62.5s。
- 结论：**均匀 [0,60s] 量化 + 纯算法差 ∈[−1.5,+2.2]s 的教科书特征**——超差完全由已发布表的分钟截断解释；Skyfield+DE440s 与 lunar_python 两套计算的纯天文差 ≤2.2s，无未解释分歧。
- 分解恒等残差 >0.5s 的 3391 行 = UT1−UTC 项（time_basis_policy 已明示），非分解失效。
- 产物：evidence/e60-devtt-rows.json（1,435,577 B）、e60-devtt-distribution.json。

### 1.3 e62（第三源交叉，PyEphem 4.2.1 / VSOP87 解析理论）
- 原计划 DE421 第三星历：ssd.jpl.nasa.gov 不可达（WinError 10060，curl 复现），pyswisseph 无 py3.14 轮且源码构建失败——**未声称任何 de421 证据**。
- 降级第三源：PyEphem 4.2.1 内置 VSOP87 太阳理论 + 自带 delta T（独立于 JPL 数值历表与 lunar_python 寿星算法）。~~地心视黄经（光行差+章动，of-date 纪元）~~〔撤回：见下方更正块——实际实现为 astrometric 黄经，非 apparent〕初跑曾踩 J2000 默认纪元陷阱致系统性早 1 天，已修正重跑。
- 结果：6 条冲突**全部落在 UTC+8 当地午夜 ±22 分钟内**（1917 大雪仅 41s）；~~第三源 3 条落表侧（1912/1913/1979）、3 条落 HKO 侧（1917/1927/1928）~~〔该 3:3 侧别归属基于错误坐标口径，撤回〕。
- ~~结论：6 条冲突为**午夜边界的分钟级精度问题**，非算法错误……~~〔**此结论撤回**〕
- 产物：evidence/e62-conflict-vsop87-crosscheck.json、e62-run.log。状态保持 PENDING_ADJUDICATION。
- **2026-10-26 更正（依收尾裁定 §3）**：e62 六个存储时刻与 `ephem.Ecliptic(ephem.Sun(d), epoch=d)` 的 **astrometric** 黄经根吻合（±0.04″）——PyEphem Body→Coordinate 构造使用 `a_ra/a_dec`，改 epoch 不会自动变为 apparent；改用 `g_ra/g_dec` apparent 方向的小规模诊断中 1917/1927/1928 三项全部跨回表/JPL 所在日期。故 e62 的「3:3 分歧→午夜分钟精度、非算法错误」归因**作废**，六条官方冲突继续 PENDING_SOURCE_REVIEW / PENDING_ADJUDICATION；距午夜近只说明日期敏感，不构成对官方资料的否定或解释。诊断原件见 2026-10-26-codex-e62-coordinate-probe.json。正式第三源验收还需完整契约（时标、平均/真黄道、章动与光行差定义、源码/argv/依赖/输入摘要存档）。

## 2. 问题陈述

当前 astronomy_pass 门定义为 |dev_TT|≤2.0s（TT 尺度上连续重算时刻 vs 表内民用时刻的差）。裁定 §2.1⑤ 已确认产品口径：**保留 1900-2100 支持、±2min 不放宽、不覆写节气 JSON（换表需独立候选+数据门授权）**。

在该口径下，被对照对象是**分钟截断的已发布表**：截断本身引入 [0,60s) 均匀误差（e61 已证），因此 |dev_TT|≤2s 对全量表**恒不可通过**，与算法无关。这不是精度缺陷，而是门的比较对象错配：门在检验「连续天文时刻 vs 截断表时刻」，而截断误差被计入被检方。

本轮**未放宽、未修改任何门**；e60 的 FAIL 是如实留证。

## 3. 请求裁定的选项（互斥，请裁定人选择或另授）

- **选项 A（比较对象对齐）**：astronomy_pass 改为比较「重算时刻分钟化（截断同侧）后的民用日期时间」与表值，即检验算法差剥离截断量化后的残差（e61 实测 ∈[−1.5,+2.2]s，门可设 ≤3s 或维持 ≤2s 由裁定定）；全量民用 ±2min 门不动。
- **选项 B（分层门）**：|dev_TT|≤2s 仅适用于秒级已知锚点子集（现有 48 条 HKO 分钟锚点 + 可扩展的秒级权威样本）；全量沿用民用 ±2min 门 + dev_TT 分布形态断言（均匀 [0,60s] 量化特征）作为回归护栏。
- **选项 C（维持现状）**：astronomy_pass 维持 |dev_TT|≤2s，台账长期 FAIL 直至数据门授权重生成表；每轮验收以「FAIL 但归因已证」口径推进。

各选项影响：A/B 均不触碰 knowledge-base/solar_terms.json、不放宽民用门、不改变 e60 历史报告；仅改变未来重跑的判定语义。C 保留最严格字面门但使「RESULT FAIL」失去区分度（无法区分新回归与已知截断）。

## 4. 附带请求

1. ~~e62 的 DE421 交叉结果是否纳入 R-P03-1 官方冲突项的裁定材料~~（**2026-10-26 更正**：e62 为 VSOP87 astrometric 交叉，其 apparent 标签与 3:3 归因已按收尾裁定 §3 撤回，不作为官方冲突裁定材料；6 条冲突的最终裁决权在裁定人）。
2. 若裁定选项 A 或 B，验收器 v2 的 evaluate_gates 相应修改将以失败测试先行（同 §2.2 流程）提交。

——本文件只读留证，等待裁定。
