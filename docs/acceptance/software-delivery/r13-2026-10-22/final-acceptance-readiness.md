# 最终验收就绪矩阵（final-acceptance-readiness）

- 生成：2026-10-26（Round 53，goal R19）
- **修订：2026-11-02（Round 193，e248）—— 新增 §0「现行口径」，取代 Round 53 的 A/B/C 现状表述；旧文保留供追溯。**
- 依据：goal §11 最终交付包与完成判据（1-5 条）+ 交付物清单段落
- 性质：完整待审材料索引。本矩阵不宣告完成；未满足项如实标注 pending（外部条件）。

## 0. 现行口径（2026-11-02，Round 193，e248）—— 取代下文 Round 53 表述

- 修订：2026-11-02（Round 193）。下文自「## A.」起为 **2026-10-26 Round 53 的历史原文**（r66 时代、entries 68、residue open 11），保留供追溯，**不再作为现状依据**。
- 现行数字：**证据条数与末条编号以 `evidence-index.json` 的 `entries` 为准，本文件不再维护硬编码计数**（e250 教训：每加一条证据就过期一次）；residue **51 条 / open 17**（R-24 于 e279、R-25 于 e302 关闭；R-26 新增 open）；`check_ledger_consistency.py` **PASS**（links_checked 238）。
- **验证怎么跑**：`acceptance-verification-runbook.md`（e272）给出可照跑的命令清单、当前预期值与环境前置（git-first PATH、可写 TMPDIR），独立审核按它复现即可，不必逐条读证据。
- （历史，**已被 §0.1 取代**）交付身份：**r125 候选**（e304，2026-11-03）：载荷 `1dd9cdd2…`（62,013,149 B）、标准安装器 `686577c9…`（89,652,374 B）、noreg `0bfede46…`（89,652,376 B）；`verify_release_manifest.py` **ALL PASS（0 warning）**，R-16 新鲜度已满足；noreg 真实安装→卸载→回滚干净通过，标准变体仍 exit 4（R-P11-4 复现，自动回滚）。历史 r124 身份见 e167。
- （历史，**已被 §0.1 取代**）全量套件基线（**e306 run_q，2026-11-03，r125 重建 + installer 工具修复后**）：**3150 passed / 4 failed / 8 skipped / 7 deselected / 1 xfailed / 0 error（1024.00s）**；4 failed 恰为 `tests/test_phase8_marriage_capability.py` 的 4 个 P8 冻结链失败（T7/R-04/R-05）；须 git-first PATH 与可写 TMPDIR（否则 11 errors / 端口竞态）。历史：e303 run_p 3148/4/0（1131.72s）；e293 run_n 3135/4/0；e288 run_m 3127/5。
- 已完成实施（e275/e279/e280/e278/e281/e282/e283/e284/e285/e286）：T9（MCP 同年份域）、T1/T2（结构化 claim 支撑门，含 T11 一并解决）、T5（I3/I6 + I1/I4 残余 + I7/I9 + I5 回执 + I8 综合分）、T3（跨面一致性测试 + 补充记录）、T6（定位层五级，未改章名）、T4（身份清单/污染核查，仅准备）、T7（v2 候选清单提案，未冻结）、T10（归档范围盘点，未提交）。
- 待裁定：**T12（复用路径聊天面结构化 claim；新）及 T1–T10 中仍需裁决的执行项（T8 重建、T4 采集、T6 改章、T7 再冻结、T10 提交）**（`2026-11-02-r193-stability-adjudication-request.md` §2–§12，均未批准；决策简报 `2026-11-02-r193-decision-brief.md` 给建议与依赖顺序，建议非批准）。

## 0.1 现行口径更新（2026-11-05，Round 44，e337）—— 取代 §0 的身份/基线/阻断表述

- **交付身份改为 r126 候选（e330，2026-11-05）**：载荷 `dist/XuanJiZi/XuanJiZi.exe`=`491734fa99c3d858423f1712b1da914141eb851aea2f6b497512c0af5ef9febe`（62,011,457 B）；default `47b9dd0f…71f6`（89,642,996 B）；noreg `e8097716…5b30`（89,642,987 B）；`verify_release_manifest.py` **ALL PASS（0 warning）**（R-16 再次关闭）；冻结电池 **11/11**（e330）；r126 打包浏览器冒烟 **8/8**（e331）；r125→r126 覆盖升级 **16/16**（e335）；旧 r125 身份保全在 `dist/preserved/`。
- **安装执行链按 e336 勘误收窄**：显式目录安装＝**载荷文件安装成功**（日志可证 **659** 条文件安装记录，「660」是执行方声明）**但 2 个开始菜单快捷方式项失败且被静默放行**；默认目录两变体仍「错误 5」→ exit 4（R-P11-6）；`.tmp/install_test` 卸载缺配对安装日志（缺证）。故 §0 中「noreg 真实安装→卸载→回滚干净通过」**不得再作「装/卸全 PASS」引用**。
- **T8 构建额度已消费**：`2026-11-05-codex-e330-e331-adjudication.md` §4 明确本次具名统一构建已用尽，后续不自动重建。
- **全量基线口径**：pinned baseline 仍是 **e323**（3216 passed / 4 failed / 8 skipped / 7 deselected / 1 xfailed / 0 errors）；**e327 run_aa**（3281/4/8/0）是**历史运行记录**（09:29 启动，其后 09:51:35 有 4 个代码/测试文件变化）：**不证明输入冻结，也不代表当前源码的全量结果**（e328/e337 裁定口径）；用户 2026-11-05 冻结裁定仍有效，新全量须单独协调。§0 的 e306 run_q（3150/4）已成历史。
- **S 映射**：**67 子句全 C**（`stability-obligation-assertion-map.md`），不是 A′ 第 4 行写的 64C/1P/1G。该映射是**执行方自测覆盖**，按 e337/e338 §4 **不因文档修订自动成为任何质量门或最终验收的通过证明**。
- **Q 面现状**：Q2 top1 **60/200（30.0%）**、McNemar exact **p=0.596615**（不显著）、200 例无 `expected_evidence`；盲标包已按「独立命盘 + 规范化计算条件」重出（e338：200 行 = 200 个盘，原 e311 表只有 199 个盘；**e339**：地点别名归并到同一条件、`charts_unique_computed=200/200`、审计读 17 个具名 datasets 文件且逐份 sha256、overlap 0（性别盲与性别感知两口径）、旧包 7/200 四柱与新包不同因旧包实为无经度校正的 `country_fallback`；准入清单 `q2-holdout-admission-checklist.md`，批次仍 PREPARED_NOT_LABELED / 资格待核；**e350** 消费者合同：逐身份清单 `mechanical=CLEAN`（200 行 / 200 盘 / 0 行受阻）但 `labeling=PREPARED_NOT_LABELED`（0 处标注）、`eligibility=HOLDOUT_ELIGIBILITY_PENDING`、`distribution=NOT_READY_FOR_FORMAL_DISTRIBUTION` 三者并列，上游 problems 与空批次阻断结论，四柱做最小格式校验）；Q3 逐字/书级 **100%**、章级 **99.88%**、未解析 **322**；Q5 覆盖映射 67 子句全 C（自测覆盖，不等于质量门通过）；Q7 仍 4 个 P8 失败（T7）；Q8 见上。
- 现行台账：residues **52 / open 17**、links **266**、三条门禁 PASS（以脚本输出为准；本行刷新时索引水位线 **361/e366**、`check_quality_gates_numbers.py` PASS）。

### A′. 交付物清单现状（§11 第一段）

| # | 交付物 | 现状 | 依据/缺口 |
|---|---|---|---|
| 1 | 安装产物及 SHA-256 | **部分（本机闭环，已改为 r126）** | **现行 r126（e330，见 §0.1）**；历史 r125 三件身份与实测一致（e304）；`verify_release_manifest.py` ALL PASS；冻结电池 11/11、命盘验收 ALL PASS、e2e 7/7；noreg 显式目录载荷安装成功、开始菜单快捷方式未创建（e336 勘误）；**仍未验**：干净 Windows（R-P11-1）、签名、标准变体 HKCU/Add-Remove（R-P11-4） |
| 2 | 源码/工作树/依赖/知识/模型配置身份 | 部分 | `release-manifest.json`（时点快照语义）+ evidence-index `changed_files`；工作树 dirty 未提交（Git 未授权） |
| 3 | F1–F11 与 P01–P12 矩阵 | 部分 | `task-matrix.json`：**P00–P11 implemented、P12 prepared**（e247 试用方案就绪，参与者未招募；**e366 已把 P11/P12 notes 刷新到 r126**，P12 的「载荷新鲜度 FAIL 须重建」前置已由 e330 满足）；F1–F11 无未实现项（e56），但门禁未达标 |
| 4 | Q1–Q8 与 S1–S10 原始证据索引 | 索引齐、门槛未达 | **S 映射 67 子句全 C（见 §0.1；自测覆盖，非门禁通过证明）**；`quality-gates.md` + `evidence-index.json`（条数以索引为准）；历史口径「66 子句 64C/1P/1G」已被 e236 取代；Q2/Q3/Q7 未达标，Q5 待独立复核 |
| 5 | 独立参考与专业评审材料 | 部分 | R-18 只读核证 e241、Q2 合同 e240、M3 试用方案 e247、phase8 独立归因 e99/e104/e109；六条官方节气冲突仍 PENDING_SOURCE_REVIEW；评审与试用本身未发生 |
| 6 | 真实模型调用与费用汇总 | 部分 | DeepSeek 112 次 / 6.4916082 USD（e136）；诊断批已备未执行；Anthropic 无凭据未执行（R-P06-7） |
| 7 | 迁移/升级/备份恢复记录 | 本机闭环 | **r125→r126 覆盖升级 16/16（e335，见 §0.1）**；e85 回退、e112 两版升级/重启/备份恢复、e82/e83/e95 安装-卸载-保留；干净 Windows 未验 |
| 8 | 使用说明 | 已具备 | `docs/user/quickstart.md`（e150）+ README 入口 |
| 9 | 已知限制 | 已具备 | `docs/user/known-limitations.md` + residue-registry（52/open 17） |
| 10 | 全部问题处理结论 | 已具备 | `decisions.md` + residue resolution/round_notes；checker PASS（以 `evidence-index.json` 为准） |
| 11 | 独立审核与用户最终验收 | **缺（外部）** | 过程性工程裁定最新为 e339（2026-11-06），前序至 r181；M3 真实试用、独立审核、用户接受均未发生，执行方不自签 |

### B′. 完成判据现状（§11 条 1–5）

| 判据 | 现状 | 说明 |
|---|---|---|
| 1. P01–P12 全完成 + M1/M2/M3 实测 | **不满足** | M1 有实测；M2 缺干净 Windows 实测（载荷新鲜度已由 e330 关闭）；P03 六冲突未决；P12 仅方案就绪 |
| 2. Q1–Q8/S1–S10 达标、无发布阻断 | **不满足** | **已被 §0.1 更新**：Q2 规模不可达（111<200｜T4，合同缺口已修、top1 60/200 不显著）；Q3 补丁未应用（T6）；Q5 覆盖映射 67 子句全 C（自测覆盖，不等于质量门通过）；Q7 余 4 个 P8 失败（T7）；Q8 新鲜度已 PASS（e330）但默认目录/签名未验 |
| 3. 四书知识供给与人工门 | **不满足** | phase8 候选链 PRECHECK_READY；再冻结 EXECUTION_NOT_AUTHORIZED；R-18 补丁未应用 |
| 4. 证据绑定同一最终版本 | **部分** | **现行 r126（e330）**（见 §0.1）；历史 r125（R-16 关闭，e304），但 Q3/Q4 人工判定、M3 真人试用与独立审核仍缺 |
| 5. 独立审核 + 真实试用 + 用户接受 | **不满足** | 均未发生；试用方案已备（e247），参与者未招募 |

### C′. 现行阻断集

1. **T8 / R-16（已关闭；额度已消费）**：**r126 已由 e330 一次统一更新重绑（§0.1）**；历史 r125 按 t12-lock 裁定一次有界重建并重绑，`verify_release_manifest.py` ALL PASS（e304）；残留仅「工作树未提交 → 提交后需重新确认身份」（T10）。
2. **T1/T2（S9）**：无证据仍发布确定结论、引用真实但语义不支持无检查 → Q5 不能判通过。
3. **T7（P8）**：冻结件与当前引擎/KB 漂移 → 4 个 P8 用例未过。
4. **T4（Q2 规模）**：仓库并集 111 位命主 < 200，需新语料路径/预算/合规裁定。
5. **T6（R-18）**：章名补丁需授权改被跟踪数据。
6. **T5（Q2 实现）**：I1–I9 缺口是否修并重算。
7. **外部**：干净 Windows（R-P11-1/R-P11-4）、Anthropic 凭据（R-P06-7）、2 专业 + 3 普通真人试用、独立审核与用户最终接受。

**结论：整体 NOT_ACCEPTED。** 本文件只是现状索引，不是验收声明；未满足项不得用「本地已修」替代「已验收」。

---

## 历史原文（Round 53，2026-10-26）—— 已被上节取代，保留供追溯

## A. 交付物清单对照（§11 第一段）

| # | 要求交付物 | 状态 | 证据/位置 |
|---|---|---|---|
| 1 | 安装产物及 SHA-256 | ✅（本机安装/卸载/升级/回滚已实测；干净 Windows 未验） | r66 绑定：bundle 载荷 dist/XuanJiZi/XuanJiZi.exe 61,992,888 B sha256 20296b29…（e94）；安装器标准 XuanJiZi-Setup-0.1.0-20261027r66.exe 89,629,707 B sha256 d79ff9ad… / 免注册变体 …r66-noreg.exe 89,629,706 B sha256 6ab06c2b…；e94 冻结电池 11/11（含备份/导出/chart/PDF）、e95 r66-noreg 单次安装-健康-卸载 4/4（LOCALAPPDATA 隔离）；e112 A 轨 14/14（真实 20261023→r66 升级/重启/备份恢复/卸载保留）；e119 主入口安全化（副作用前全校验/owned_tree_only）；干净 Windows（R-P11-1）与 Add/Remove（R-P11-4）未验证，签名 false |
| 2 | 源码/工作树/依赖/知识/模型配置身份清单 | ✅（时点快照） | 台账 release-manifest.json（10-23 快照语义）+ evidence-index changed_files；工作树 dirty 不提交/推送（授权边界） |
| 3 | F1–F11 与 P01–P12 完成矩阵 | ✅ | task-matrix.json（P01–P10 implemented、P11 prepared（本机闭环：r66 载荷+安装循环+四边缘+回滚+A 轨升级链，干净 Windows 归 R-P11-1/4）、P12 todo 等真人）；P01 冻结矩阵 F1-F11 无未实现项（e56） |
| 4 | Q1–Q8 和 S1–S10 原始证据索引 | ✅ | quality-gates.md + evidence-index.json（条数以本页机器状态块为准，不再手写；锚点见 e323 全量套件、e506/e513 frozen 载荷电池、e519 交付包核对等；e63/e64-e66 等为未入索引的早期会话编号，按 decisions.md Round 116 指向其正式产物） |
| 5 | 独立参考与专业评审材料 | ✅（部分终核 pending） | 2026-10-23 时基裁定、2026-10-26 收尾裁定、r-p03-1 裁定请求 + 终核附录（e72）；6 条官方冲突终核待裁定人 |
| 6 | 真实模型调用与费用汇总 | ⏳ pending | R-P08-1（需用户授权预算）；R-P06-7 真实 provider 留证同条件 |
| 7 | 迁移/升级/备份恢复记录 | ✅（本机实测含升级中断/回滚/卸载保留；干净 Windows 未验） | P10 备份/恢复/审计（e54）；UI 接线后备份/恢复/导出端到端（e86/e87/e94）；升级中断+回退读旧库/旧资源（e85，旧载荷时代）+e112 真实 20261023→r66 两版升级/重启读取/备份恢复；卸载保留（e82/e83/e85/e95）；干净 Windows 主流程（R-P11-1/4） |
| 8 | 使用说明 | ✅ | README.md、docs/user/data-and-privacy.md、docs/user/p11-packaging-checklist.md |
| 9 | 已知限制 | ✅ | docs/user/known-limitations.md（产品已知限制正式披露）+ residue-registry.json（Round 91 归位后 open=11 项，均附归因与授权路径）+ decisions.md |
| 10 | 全部问题处理结论 | ✅ | decisions.md（逐轮口径）+ residue resolution/round_notes |
| 11 | 独立审核和用户最终验收引用 | ⏳ pending | 两份裁定为阶段性审核；M3 独立审核+用户最终验收未发生（外部） |

## B. 完成判据对照（§11 条 1-5）

| 判据 | 状态 | 说明 |
|---|---|---|
| 1. P01-P12 全部完成 + M1/M2/M3 实测验收 | ⏳ | M1 ✅（e22/e23 工程+用户可见行为实测；r130 载荷上的机制层复测见 e522）；M2 ⏳（安装产物已产出+frozen 电池 e69/e87/e94，干净 Windows 实测=R-P11-1/4 外部（R-P11-3 已本机闭环）；四边缘场景已在本机会话 PASS（e83）；升级中断与回退旧 exe 读旧库/旧资源已在本机闭环（e85），R-P11-3 关闭仅指本机）；M3 ⏳（P12 真人外部） |
| 2. Q1-Q8/S1-S10 达标，无发布阻断；未决问题不掩盖 | ⏳（r96 §5 修正） | 「无发布阻断」**不成立**：发布前提=本地整改+真实授权+外部验收**同时完成**，当前本地整改完成但真实授权/外部验收未完成（再冻结执行授权、USD 50 预算、干净 Windows、P12 真人均未发生）。全量基线 e122（2826 passed/4 failed/11 errors）：4 failed=phase8 冻结链既有簇（e99/e109，须授权再冻结，方案 e121）；11 errors=manifests msys git 环境限定（e89 pwsh 28/28）；R-13 已修（e93/e94）；节气验收器诚实 FAIL（六冲突 PENDING+323 预测期超差）未掩埋 |
| 3. 四书知识供给与准入满足专门目标+人工门 | ⏳ | 四书基建线预存失败属另一 goal 范围（B 簇登记不处置）；无相互宣称循环 |
| 4. 证据绑定同一最终交付版本；新变更复验受影响面 | ✅ | 交付载荷绑定 r66（exe 20296b29…，e94 电池 11/11 + e95 安装循环）；Round 59/60/66 每次运行时变更均经重建+冻结电池复验受影响面（e87/e94） |
| 5. 独立审核方接受 + 真实试用完成 + 用户明确接受 | ⏳ | 阶段性裁定已获（两份）；最终独立审核+M3 试用+用户接受均未发生（执行方不自签） |

## C. 当前阻断集（Round 40 修正，r96 §5：本地整改完成≠可发布；真实授权与外部验收同时未完成）

> **最新口径见文末「修订（2026-10-31，e148）——阻断集与待授权清单现行口径」；本节保留 Round 40 时的历史表述。**

1. **R-P03-1** 六条官方节气日期冲突终核（裁定人；选 C 后补核已完成：e79 检索日志、e80 HKO 4800 行日期级核对 4794 一致/6 冲突/72 无 PDF、e81 量化汇总——六条采官方日期所需偏移 +712.6/+438.1/−59.5/−325.6/−382.1/+5.6 秒，实算与表差 ≤59.5s、距午夜 ≤12min，属历史历表/取整口径形态；维持 PENDING_SOURCE_REVIEW，待裁定人改判或维持）。
2. **R-P08-1** 真实 provider 预算授权（连带 R-P06-7 真实留证、R-P07-2 校验词表样本校准、R-P09-1 模型依赖质量指标、M3 前置）。
3. **R-P11-1/R-P11-4** 干净 Windows（无 Python/普通用户）安装主流程 + Add/Remove Programs 入口实测（本机已闭环：安装/卸载 e82、四边缘场景 e83 16/16、升级中断 e83、回退旧 exe e85 16/16；HKCU 写入被会话环境拒绝见 e84 探针）；签名状态如实记录（当前 false）。
4. **R-04/R-05** phase8 5 项既有失败：需授权按新引擎重建 `bazi_kb.db` 或更新基线 SHA 并记录差异（e91 确认仍为此 5 项，无新增）。
5. **P12/M3** 真人试用、独立审核方接受工程与证据、用户最终验收（goal 完成判据 5）。

> 依 goal 末段：以上缺口如实保持未完成，本矩阵与全部待审材料已备齐；不以改名/轮数用尽/仅登记残余而标 complete。


## 勘误（2026-10-27，e75）

按 `2026-10-27-codex-e72-adjudication.md` §3/§4/§5 与 v4 真实 UTC 复算（e74），本矩阵下列结论修正：

- 精度项降级：测定期（1899–2026）真实 UTC ±120s 门已验证（0/3072 超差，max 61.222s）；预测期（2027–2101）**未验证**（323/1800 超差，max 178.885s），须在交付物已知限制中明示，不得以生产模型钟面口径替代。
- 「9 ✅ / 3 ⏳ 外部」「仅剩六冲突/仅外部」归类不成立；R-P03-1（六条官方冲突，C 路径补核）保持 OPEN。
- 其余外部项不变：真实 provider 预算（R-P08-1，含 R-P06-7 留证）、干净 Windows 安装器四场景+签名、P12 真人试用+独立审核（M3）。
- 全文见 `r-p03-1-v4-errata-20261027.md`（e75）与 e74 报告。本矩阵不构成最终验收记录。

## 补充（2026-10-27，e80）——官方在线历书日期级全量核对

- 交付物清单第 5 项「独立参考」补充日期级分母：HKO 在线历书 1901–2100 共 200 份 PDF、4800 行可核对，4794 行与 `knowledge-base/solar_terms.json` 一致，6 行不一致即六条已知冲突，72 行（1899/1900/2101）无在线 PDF（e80）。
- 该证据只覆盖**日期**一致性，不改变 B 表判据 2 中时刻精度与预测期的降级结论；六冲突仍 PENDING_SOURCE_REVIEW，阻断集不变。

## 补充（2026-10-27，e87）——载荷重建绑定更新

- Round 59 UI 接线（备份/恢复/导出进桌面 UI）进入交付载荷：安装器 `20261027r60`（std `ac918e9a…` / noreg `3b1aef1d…`）、bundle exe `1e6faffe…`；`release-manifest.json` 已刷新并 ALL PASS。
- 第 1 项 M2 的冻结电池引用由 e69（8/8，绑定 2a101840…）更新为 **e87（11/11，绑定 1e6faffe…，新增备份下载/导出 bundle 检查）**；第 4 项「运行时代码零变更」表述自本轮失效，改为「Round 59/60 UI 变更已经重建+冻结电池复验受影响面（e86/e87）」。
- 干净 Windows 安装验收（R-P11-1/R-P11-4）与签名仍外部，阻断集不变；本矩阵不构成最终验收记录。

## 补充（2026-10-27，e91）——e90 后干净全量基线

- 全量非 E2E（bash，无 PYTHONIOENCODING）：**2769 passed / 5 failed / 8 skipped / 12 errors（581.61s）**；5 failed 全为 R-04 phase8 既有簇，12 errors = 11 项 manifests msys git 环境限定（e89 pwsh 28/28）+ 1 项 test_archive_multiprocess 负载 flake（新登记 R-13，单跑通过）。
- e76→e91 期间新增失败回归 = 0；期间一次 PYTHONIOENCODING 假失败已归因（e91a，AGENTS.md §14 既有规则）。
- R-08 连续 4 次单跑通过（e92），偶发未根除维持 open。本矩阵不构成最终验收记录。

## 补充（2026-10-27，e94/e95）——R-13 修复绑定更新

- R-13（多进程发布竞态）根因修复进载荷：data_store.py `_ensure_columns` 容忍跨进程 duplicate column（e93 TDD）；载荷重建 r66：安装器 std `d79ff9ad…` / noreg `6ab06c2b…`、bundle exe `20296b29…`；release-manifest 已刷新并 ALL PASS。
- 第 1 项 M2 冻结电池链更新为 e69→e87→**e94（11/11，绑定 20296b29…）**，新增 e95 r66-noreg 单次安装-健康-卸载循环 PASS；第 4 项绑定表述同步。
- 阻断集仍为五项待裁定（§C），本矩阵不构成最终验收记录。


## 补充（2026-10-27，e97/e98）——v4.1 官方 UTC 口径修正

- 第 1 项（节气验收）核对器升级 v4.1：1972-01-01 整秒体制起点（42.184s）、1961–1972
  IERS 漂移段声明式、覆盖按来源标签分列（declared_coverage 1296 行 0 超差 / out_of_coverage
  3576 行含 323 超差）、逐行缺闭合门、门禁单一实现（r67 §2①–④ 落实）。
- e75/e79/e81 的 USNO"根据实际观测"附注撤回待原件页码；六冲突维持 PENDING_SOURCE_REVIEW；
  323 项与 ok=False 状态保留。
- e94 元数据 U+0007（cwd/interpreter）正确值登记于 e98，历史文件不改写。

## 补充（2026-10-28，e109–e113）——r77 §6 本地项闭环

- r77 §6 ①–⑦ 本地可做项全部落地：①六查询语义核证（e109，根因反转：冻结时点 kb_snapshot.db 本身陈旧——类别「婚姻断诀→婚姻」迁移 commit `c6f3c570`（2026-05-28）是冻结 commit `a06a3373`（2026-08-11）的祖先，六差异由单一类别改名机械解释）；②19 项起运独立依据（e110，19/19 与独立轨一致）；③e99 勘误+原件保全如实登记（原字节缺失不伪造）；④候选生成器+命令归档 `r71-phase8-candidate/tools/`；⑤发送前门 `scripts/p081_budget_gate.py` + 端到端电池 4/4（e111）+ 预算单 v3（门=已付+预留+下次最坏，80% PAUSE 需 confirm 留痕）；⑥Windows A 轨补齐（e112 14/14：安装后 exe 绑定/重启读取复用/备份恢复/真实两版升级/卸载保留，真实 20261023→r66）；⑦P12 修订（合成样本优先、§2a 外发知情同意、恢复上传改必要步骤）。
- e113 收口电池：focused 89 passed（verifier/contract 80 + budget gate 9）+ release-manifest ALL PASS（40 文件+3 目录，r66 绑定不变）+ smoke exit 0。
- **阻断集收缩为纯外部六项**：①六冲突裁决（R-P03-1，PENDING_SOURCE_REVIEW）②USD 50 预算授权（R-P08-1，paid_execution_authorized=false）③干净 Windows 实机（R-P11-1，含签名）④Add/Remove Programs（R-P11-4）⑤bazi_kb.db 再冻结授权（R-04/R-05）⑥P12 真人回传+独立审核（M3）。本地无未闭环项；本矩阵不构成最终验收记录。


## 补充（2026-10-28，e114–e121）——r81 §5 与 r85 全条款本地闭环

- r81 §5 三项（e114–e116）：候选输入身份补充表 `r71-phase8-candidate/input_identity_supplement.json`；
  发送前费用门 `scripts/p081_budget_gate.py`（e115 7 场景：超时/取消/缺 usage/串行/80% PAUSE/
  os._exit 崩溃恢复/配置变化拒绝）；A 轨工具交付安全化 + 操作包 §6 修订（e116）。
- r85 §3 发送路径整改（e118 7/7）：每次实际请求及重试唯一 call_id、发送前预留、请求身份
  （endpoint/provider/model/输入输出上限）冻结校验、expect 与请求一致、重复 ID 拒绝、
  传输层禁隐式重试（逐次过门）、孤儿释放须证据、recover_stale_lock 落持久恢复记录。
- r85 §4 主入口整改（e119 13 单测 + 3 CLI 负探针零副作用）：副作用前完成全部校验
  （base 一次性新建/重解析点拒绝/out realpath 边界/安装器与载荷 sha 身份）；进程管理仅限
  本次启动进程树（owned_tree_only）；操作包 v3（§7 旧版安装器身份/跨重启正式口径/四边缘+
  中断+回滚无 Python 分项/免责三证）。
- r85 §5 收口（e120）：focused 121 passed（safety 13 + budget 28 + verifier/contract 80）
  + release-manifest ALL PASS + smoke verified；未触产品运行时代码，r66 载荷绑定继续有效。
- r85 §2 候选新版本具体方案（e121）：prepared/awaiting_authorization，只备不做；执行三前提
  （用户明示授权 + 审核认可 + 生产库哈希与 e99 登记一致）。
- 阻断集维持纯外部六项（六冲突裁决/USD 50 授权/干净 Windows/Add-Remove/再冻结授权/
  P12 真人+独立审核）；本矩阵不构成最终验收记录。


## 修订（2026-10-28，r96 §5）—— B 表与 §A 判读修正

- B 表 2 修正：「r13 范围内无发布阻断」不成立——发布前提为本地整改+真实授权+外部验收
  同时完成；当前仅本地整改完成，真实授权（再冻结执行、USD 50 预算）与外部验收（干净
  Windows、P12 真人）均未完成。基线表述更新为 e122（旧 e64-e66/B 簇描述作废：blob_sha
  已改按冻结 commit 校验转绿，R-13 已根因修复）。
- §A 各行 ✅ 表示**材料存在且绑定最新**，不构成产品验收；产品验收=第 5 判据（独立审核+
  真人+用户接受）发生时才成立。
- C 集合维持五项（六冲突/USD 50/干净 Windows+Add-Remove/再冻结执行授权/P12），标题
  修正为「本地整改完成≠可发布」。


## 修订（2026-10-28，e124 §5）—— 汇总口径再修正

- 前节「当前仅本地整改完成」表述按 e124 §5 修正：**本地发送/手册/执行器预检缺口与外部
  条件并存**——费用发送准入 NOT_READY（真实单次 HTTP 实现/输入上界核算/批停止语义，
  e124 §2）；操作包 v5 材料修订待干净机回执（e124 §3）；再冻结执行器+离线预检未交付
  （e124 §4）。外部六项（六冲突/USD 50/干净机/Add-Remove/再冻结授权/P12）维持不变。
- 审核关闭项仅按 e124 明确范围关闭；不得由收口测试总数（128 focused）推出全部条款完成。


## 修订（2026-10-29，r48）—— 状态汇总按 r48 §5 更正

- 前节「r124 周期全闭环」表述按 r48 §1 更正：费用发送准入 **PARTIALLY_REPAIRED /
  PAID_SEND_NOT_READY**（r48 §2 五反例：重定向/键名计数/未解释 usage 维度/跨恢复
  停止/认证接口——本地整改进行中，e128 落地五项修复）；Windows 工具
  DRIVER_REVIEW_PASSED + 手册两处命令修正（v6 §10.1–10.2）；再冻结 v2
  DESIGN_ACCEPTED / SYNTHETIC_DEMO_PASSED / **PRECHECK_NOT_READY**（实际批次
  dry-run、历史清单补全、显式对账入口待交付）。
- 「等待项全部外部」表述撤回：本地缺口与外部条件并存；e127 138 passed 与哈希匹配
  不构成行为验收。六官方冲突 PENDING_SOURCE_REVIEW、323 超差、真实 provider/干净
  Windows/真人审核/用户接受边界不变。


## 修订（2026-10-29，r54 §5）—— 前节汇总勘误

- 前节「r48 §2/§3/§4 全部落地」按 r54 定向复核修正：费用 §2 尚余三项（可核验上界/
  usage 留证/endpoint 配对，R56 收口待审）、执行器 §4 三组（语义对账/完整计划/古籍
  清单，R57 收口待审）；「PRECHECK_READY」撤回。状态以 r54 表格为准，本轮交付待
  下一轮定向复核确认。


## 补充（2026-10-30，e135 裁定）—— 候选预检 PRECHECK_READY

- 依据：[e135 统一 probe 内容门裁定](2026-10-30-codex-e135-adjudication.md)：**REVIEW_PASSED；候选预检正式改判 PRECHECK_READY（仅预检）**。e134 §3 最后一个内容门缺口关闭——`_probe_content_errors` 一份实现由直接 probe 分支与 `_load_bound` 调用，覆盖 baseline、candidate/variant；独立复核以默认五内部产物调用实际 `_full_v2_checks`，四态合法正例聚合通过、三角色 12 个身份正确的坏内容反例全部拒绝（重复 item_id/错误 total/非法状态/错误状态计数均同步实际文件与 SHA，非借身份错误代替内容拒绝）。
- 绑定身份：执行器 `3bb271978b868832492d0d53f43147af59c5afd81bc79de4a0205c0ef33d9776`、测试 `7b418617bbe3d614ed4496bcec109383050d502f53e853626579979d73fedb60`（与本地磁盘实测一致）。
- 状态口径：候选工具预检契约=REVIEW_PASSED/PRECHECK_READY；费用门=LOCAL_ENGINEERING_PASS（PAID_EXECUTION_NOT_AUTHORIZED 延续）；正式再冻结及生产替换=EXECUTION_NOT_AUTHORIZED（`run_execute` 拒绝桩≠正式入口可用，正式授权后按该次具名范围核对入口/依赖/输入/输出路径）；完整产品交付=NOT_ACCEPTED。
- 环境限定（裁定 §3 如实采纳）：系统 Python 为 23 passed/1 failed——唯一失败是 dry-run 期望 PASS 而该解释器缺 jplephem/lunar_python/numpy/skyfield 四项安装元数据身份，按契约返回 NOT_READY（属环境 NOT_READY，不得用于宣称真实执行就绪）；仓库 `.venv` 本次 25 秒超时无完整回执不计通过。实施方 74 passed 与审核独立结果分列。
- 未决项不变：六官方日期冲突 PENDING_SOURCE_REVIEW（323 项超差未豁免）、USD 50 预算及凭据授权、干净 Windows 与 Add/Remove Programs 回执、正式再冻结及生产替换授权、P12 真人试用与独立审核、用户最终接受及具名 Git 授权；历史「452 项变更」不是本轮重新核定的提交范围。
- 本地候选准备链（R-04/R-05 相关）到此无剩余待办：预检已通过；后续动作只取决于外部授权到达。

## 修订（2026-10-31，e148）—— 阻断集与待授权清单现行口径

本节取代 §C 正文作为**现行**口径（§C 正文保留 Round 40 时的历史表述）。P081 真实执行（e136）、Flash 切换（flash-max 裁定）、候选预检（e135）、R-14/R-15 登记（e140/e143/e145）之后，阻断集已重排为「可立即推进的授权项」与「外部验收项」两类。

### 一、待用户授权的可推进项（实施方已备齐材料）

1. **R-14 修法 C 落地**（`evidence/e144-*`、`e145-*`）：改 `knowledge-base/bazi_kb.py::search_gejue` 多词分支约 15 行（逐词 MATCH → rank 合并去重 → top5）。真实库预验证：7 主题 0→5，单词查询行为不变，单查 0.15–1.5 ms。副作用如实：`evidence_hash` 变 → 档案 `condition_key` 变 → 旧已发布档案不再「同条件复用」（`api_server.py:1838-1857` + `tests/test_rule_evidence.py::test_retrieval_state_changes_condition_identity` 已固化该语义，属正确行为，不得回填旧证据）。回滚=单函数还原，无数据迁移。落地后需回归：kb_query_semantics（xfail→PASS，同步 e142/R-14）、rule_evidence、M1 五文件、verify_smoke、P05 知识族。
2. **诊断批具名授权**（计划 `2026-10-31-p081-diagnostic-batch-plan.md`，彩排 `evidence/e146-*`）：Flash + thinking enabled + `max_tokens=393216`；5 组（TC002/TC004/TC006/TC014/TC020）×2 次 = **10 次真实请求**；单次最坏预留 **0.786432 USD**，本批上限 **USD 8**，累计不超过既有 USD 50；零外呼彩排已 rc=0 通过（10 次、分类/身份/额度实测）。
3. **提交/推送授权**：工作树含数百项未提交变更（产品代码、新增脚本、台账、证据）；按 r89 交接确认，**范围须重新核定**，不沿用旧的 452 项清单。

### 二、外部验收项（实施方不可代办）

4. **R-P03-1 六条官方节气冲突**：仍 **PENDING_SOURCE_REVIEW**（e79 检索日志、e80 HKO 4800 行日期级核对 4794 一致/6 冲突、e81 偏移量化）；不得由实施方关闭。
5. **R-P11-1 / R-P11-4 干净 Windows**：无 Python/普通用户环境安装主流程 + Add/Remove Programs 入口实测；本机已闭环部分为 e82（安装/卸载）、e83（四边缘 16/16）、e85（回退 16/16）、e84（HKCU 拒绝探针）。签名当前 false，如实记录。
6. **再冻结执行授权**：候选链预检已达 **PRECHECK_READY（仅预检）**（e135）；执行状态仍 **EXECUTION_NOT_AUTHORIZED**，方案 v2 与 `scripts/refreeze_v2_executor.py` 已备；生产库替换另行批准。
7. **P12 / M3**：真人试用、独立审核方接受工程与证据、用户最终验收。
8. **`stream=true` 验收方式**：产品 `claude_api` 默认 `stream=True`；受控形状门当前只接受 `stream=False`（e141 已记录该差异并要求在 run-config 登记）。真实流式响应的验收方式需裁定。

### 三、本地未闭环（无需授权，但受上游依赖）

- **R-15**：`name` 主题在知识库无任何歌诀，属内容供给缺口（需补内容，非改代码）。
- **R-P08-1 剩余**：真实调用记账已核对通过（e136），但「DeepSeek 跨入口发布与复用」未覆盖，须待诊断批与 R-14 落地后在同一批内取证。
- **R-08**：`test_case_retrieval` 偶发超时，已 11 次单跑通过，维持 open 观察，不再轮询。
- **R-04/R-05（phase8 五项失败）**：并入第 6 项再冻结授权，不再单列。

### 四、状态汇总（现行）

| 面 | 状态 |
|---|---|
| 费用门/发送路径 | **本地工程 PASS**（`LOCAL_ENGINEERING_PASS`），付费执行**未授权** |
| 节气准确性 | 测定期 0/1296 超差；覆盖外 323/3576 超差未豁免；**六冲突 PENDING** |
| phase8 候选 | **PRECHECK_READY（仅预检）**；执行 **NOT_AUTHORIZED** |
| Windows 安装 | 本机闭环，干净环境 **未验证** |
| 真实调用 | 112 次 / 6.4916082 USD 已核对；质量与跨入口 **未通过**（e136） |
| 整体 | **NOT_ACCEPTED** |


## 修订（2026-10-31，e172）—— 阻断集再校准（R-14/校验器/载荷/交付回归已落地）

本节取代 e148 修订节作为**现行**口径（e148 与 §C 正文均保留为历史）。2026-10-31 下午的四轮改动（R-14 修法 C、校验器反例修复、r124 载荷重建与绑定、四边缘/回退对 r124 复跑）已把 e148 里"待授权"的两项做完，清单随之收窄。

### 一、待用户授权的可推进项

1. **诊断批具名授权**（计划 `2026-10-31-p081-diagnostic-batch-plan.md` 修订节）：Flash + thinking enabled + `max_tokens=393216`；5 组（TC002/TC004/TC006/TC014/TC020）×2 = **10 次**；单次最坏预留 0.786432 USD，本批上限 **USD 8**（不新增总授权，累计仍受 USD 50 约束）。离线彩排 8/8（e166）、零外呼；缺 usage 停批、80% 暂停、双限额、身份漂移即停均已实测。
2. **提交/推送授权**：候选清单已按用途分组备好（e168）：C1 产品运行时 21 / C2 前端 7 / C3 测试 73 / C4 工具 26 / C5 文档 82 / C6 台账与证据 550 / C7 配置样例 1；**tracked 数据 1 项待逐项确认**= `knowledge-base/solar_terms.json`（P03 授权产物）。需你指定分组与提交信息主题；推送另行明确。
3. **运行残留清理授权**（可选）：3275 个文件约 264 MB（`pytest-of-*`、`tmp*`、`p11edge_*`、根级 `report_*.pdf`），不进提交候选；是否删除需明确授权。

### 二、外部验收项（实施方不可代办）

4. **R-P03-1 六条官方节气冲突**：仍 **PENDING_SOURCE_REVIEW**（e79/e80/e81），实施方不得关闭。
5. **R-P11-1 / R-P11-4 干净 Windows**：无 Python、普通用户环境的安装主流程与 Add/Remove 入口；本机证据 e82/e83/e84/e85，且 **e170 已对 r124 复跑 edge 16/16、rollback 16/16**。签名 `signed=false` 如实记录。
6. **再冻结执行授权**：候选链 **PRECHECK_READY（仅预检）**（e135），执行 **EXECUTION_NOT_AUTHORIZED**；e171 已证明 R-14 不改变其 59 条等价性对照集。
7. **P12 / M3**：真人试用、独立审核方接受、用户最终验收。
8. **`stream=true` 验收方式**：受控形状门当前只接受 `stream=False`（e141），真实流式验收方式需裁定。

### 三、本地未闭环（无需授权，受上游依赖）

- **R-15**：`name`/取名主题在知识库无歌诀（内容供给缺口，非代码缺陷）。
- **R-P08-1 剩余**：真实调用记账已核对（e136），但「DeepSeek 跨入口发布与复用」仍待诊断批 + 同批取证。
- **R-04/R-05（phase8 冻结链 4 项失败）**：并入第 6 项再冻结授权。

### 四、状态汇总（现行）

| 面 | 状态 |
|---|---|
| 费用门/发送路径 | 本地工程 PASS；付费执行 **未授权** |
| 检索语义（R-14） | **已落地**，真实库 7 主题 0→5、name 仍 0（R-15）；载荷内已复验（e169） |
| 候选校验器 | §4 有界修复已落地，111 份重放：误报 27→0、injection 1→0、解除 6 新增 0（e165）；漏拒率仍不可测 |
| 节气准确性 | 测定期 0/1296 超差；覆盖外 323/3576 未豁免；**六冲突 PENDING** |
| phase8 候选 | PRECHECK_READY（仅预检）；执行 NOT_AUTHORIZED |
| 交付载荷 | **r124**：载荷 `6f893bba…`、安装器 `27464036…`/`546b42ea…`；manifest ALL PASS；电池 11/11；安装循环 4/4；edge/rollback 16/16（e167/e170） |
| 干净 Windows | 未验证 |
| 真实调用 | 112 次 / 6.4916082 USD 已核对；质量与跨入口 **未通过**（e136） |
| 整体 | **NOT_ACCEPTED** |

<!-- acceptance-state:start -->
机器可读状态块（由 scripts/check_doc_state_claims.py 校验，勿手改数值）
- entries: 691
- residues_total: 120
- residues_open: 48
- links_checked: 283
- delivery_build: 20261204r135
- delivery_payload_sha256: 50e043fec08c8fc7e3730157593f973ce81f3c82ad0834f82b26b9f35de50ade
- latest_fullsuite_evidence: e323
- latest_fullsuite_numbers: 3216 passed / 4 failed / 8 skipped / 7 deselected / 1 xfailed / 0 errors
<!-- acceptance-state:end -->
