# goal §11 交付物对照矩阵（2026-11-02 Round 193 刷新）

## 0. 现行口径（机读绑定，e363）

下表与下方各行保留历史快照，**当前数值以下列绑定行为准**；`scripts/check_quality_gates_numbers.py` 会用
`evidence-index.json` / `residue-registry.json` / `fullsuite-baseline.json` / `release-manifest.json` 重新核对，
任一不符即 FAIL。

- entries: 以 evidence-index.json 为准（逐轮登记会增加，不在本块固定）
- residues_total: 123
- residues_open: 22
- latest_fullsuite: e323 = 3216 passed / 4 failed
- delivery_build: 20261216r143
- delivery_payload: 30697e5e…

历史行中的条目数、残余条数、Q7 基线运行名（如 run_q 3150）与 Q2「111 位命主 < 200」等表述，均为当时快照，
不得作为当前依据；Q2 的现行口径见 `quality-gates.md` Q2 行与 e349/e350/e352 系列证据。


计划正文（`docs/superpowers/plans/2026-10-22-xuanjizi-software-delivery-harness-goal.md:292`）要求「至少提交」下列 11 项。本文逐项给出**当前状态、实体路径、缺口**，替换 readiness §A 与 2026-10-31 Round 130 版中已过期的计数（历史版本保留于证据索引 revisions）。

状态口径：`已具备` = 有可核验实体且与当前工作树一致；`部分` = 有实体但覆盖不全或绑定旧版本；`缺` = 尚无实体。

本轮（Round 193）新增证据：e236（稳定性义务映射+基线）、e237（R-17 增量去重原型）、e238（稳定性补测 A–E + 身强词表修复）、e239（Q2 holdout 冻结与规模实测）、e240（Q2 评测合同）、e241（R-18 只读核证）、e242（全量套件复跑与环境泄漏修复 + P8 漂移核证）、e243（裁定索引与台账收口）、e244（机械门禁复验）、e245（浏览器级 e2e 7/7）、e246（交付身份/新鲜度复核 + 节气与排盘验收复跑）、e247（M3 试用方案）、e248（就绪矩阵与 P12 状态对齐）、e249（使用说明升级回滚）、e250（交付身份字段纠错）、e251（重建手册）、e252（发布门禁硬化）、e253（决策简报）、e254（run_g）、e255（Q1 输入域实测 + T9）、e256（R-19 残余误拒修复，R-19 关闭）、e257（run_j 基线 + 进程测试竞态修复 + 两条环境前置）。`evidence-index.json` 本轮新增 **e236–e306**（条数以索引 `entries` 为准，本文不再钉具体数字）；`residue-registry.json` **51 条（open 17：R-16/R-19/R-24/R-25 均已关闭，新增 R-26 蒸馏切章边界）**。

| # | 交付物 | 状态 | 实体 | 缺口 |
|---|---|---|---|---|
| 1 | 安装产物及 SHA-256 | 已具备 | **现行 r126 载荷 `491734fa…`/62,011,457 B、default `47b9dd0f…`、noreg `e8097716…`（e330）**；历史 r125 载荷 `1dd9cdd2…`/62,013,149 B、标准安装器 `686577c9…`、noreg `0bfede46…`（e304）；`verify_release_manifest.py` ALL PASS；冻结电池 11/11、e2e 7/7、noreg 显式目录载荷安装成功但开始菜单快捷方式未创建（e336 勘误） | 缺干净 Windows（R-P11-1）、签名、标准变体 HKCU（R-P11-4） |
| 2 | 身份清单（源码/工作树/依赖/知识/模型配置） | 部分 | `evidence/e439-raw/identity-manifest.json`（e439：schema `xuanjizi.identity` v1，5,981 文件 / `tree_sha256 b9b0ea00…`、依赖 155、提示词 7、安装器 4、已发布 r126 与候选 r128 双身份；`scripts/check_identity_manifest.py` 复算比对 PASS）；`release-manifest.json`（41 文件 + 3 目录 + 26 模块闭包，`verify_release_manifest.py` ALL PASS） | 工作树仍未提交（T10 未授权）；依赖是 venv 实际版本快照而非锁文件；模型配置无已批准凭据与计费记录（清单写 false）；T10 机械前置：陈旧 `.git/index.lock`（e294，保留未删） |
| 3 | F1–F11 与 P01–P12 完成矩阵 | 部分 | `task-matrix.json`（13 条 P00–P12：**12 implemented（P11 于 e304 由 prepared 晋级）/ P12 prepared**）；`f1-f11-completion-matrix.md`（e440：`已有 2 / 部分 8 / 缺失 1`，`check_f_completion_matrix.py` 机械核验，含 e438 裁定 §2 的四条拒绝判据） | P03 六冲突未决；P11 干净机未验；P12 未开始；**F5 追问锚定档案版本无入口锚与回归**，F1/F3/F4/F7/F8/F9/F10/F11 的缺口见该矩阵 |
| 4 | Q1–Q8 / S1–S10 证据索引 | 部分 | `quality-gates.md` 现口径：Q1 **交付面已统一（T9 A，e275：MCP 与 API 同域硬拒绝 1900–2100，机读 `out_of_domain`）**、Q2 **未达标（111 位命主 < 200；合同缺口 I1/I2/I3/I4/I6/I7/I8/I9 均已修，仅 I5 默认开关按裁定不改）**、Q3 三段口径（逐字/书级 **11310/11310=100%**；章级 **10,855/10,868=99.88%**；未解析 **322**=qtbj 14 + smth 152 + zpzq 156；五级定位检查器 e285 + 候选层 e290）、Q4 部分（**0.7273 仅 legacy 代理**，claim 门由 `tests/test_s9_claim_support.py` 覆盖，e295）、Q5 **子句全部断言级覆盖（67/67 C）**、Q6 部分、Q7 基线 **run_q 3150 passed / 4 failed / 0 error / 1024s**（4 个 P8 冻结链，T7；须 git-first PATH 与可写 TMPDIR）、Q8 部分（pytest e2e **7/7**，e289；**r125 打包 8 项 checks 8/8**，e305，取代 r124 时代的 e174）；稳定性映射 **67 行全 C**；`evidence-index.json` 条数以 `entries` 为准（本文件刷新时 306） | Q2 语料 111<200（缺 130）与 I3/I5/I7/I9；Q3 定位层仅候选（T6 未授权应用）；Q4 无人工真值（R-P07-2）；Q5 残留已清零（R-25 由 T12/e302 关闭）；Q6 诊断批未授权；Q7 4 个 P8 冻结失败（T7；引擎侧候选值 e296 已备）；Q8 干净机/签名/R-P11-4 |
| 5 | 独立参考与专业评审材料 | 部分 | 独立参考：`evidence/e103-solar-terms-v42-contract.json`（e103 v4.2 全量节气独立对照）；phase8 独立归因 `e99/e104/e109`；评审包 `q3-semantic-support-review-packet.md`、`q4-validator-review-packet.md`、`r-p12-trial-review-pack-20261027.md`、`r-p03-1-conflict-final-review-request.md`、`r-p11-clean-windows-operation-pack-20261027.md`；`m3-trial-plan.md`（e247） | 参考与包在、**回执缺**：六条官方日期仍 `PENDING_SOURCE_REVIEW`、323 项超差未豁免、Q2 盲标 0 行、无外部专业人员签署；试用未发生（按 e447 随 e443 裁定 §2.1 由「已具备（材料）」改「部分」） |
| 6 | 真实模型调用与费用汇总 | 部分 | `evidence/p081-ledger.jsonl`（112 reserve + 112 settle）、`p081-ledger.usage_audit.jsonl`、`p081-summary-final.json`（112 次 / 6.4916082 USD）、`p081-quality-report-v2-e136errata.json`、`r-p08-1-budget-proposal-20261027.md`（v4）；e235 已补诊断批两项负例（协议不完整 exit 6、父账本 strict） | 质量未过（空正文/触顶）；Anthropic 通道未执行；诊断批仍未具名授权执行；跨入口真实复用未验（R-P08-1）；112 次为 R-14 修复前批次，不作当前检索能力证据 |
| 7 | 迁移/升级/备份恢复记录 | 已具备 | `migration-upgrade-recovery-record-20261031.md`；`evidence/e85`、`e95`、`e93`、e149（`test_backup_restore.py`） | 干净机升级、事务性回滚、跨机恢复未验 |
| 8 | 使用说明 | 已具备 | `docs/user/quickstart.md`（9 节，含 §6 升级与回滚，e150/e249）+ `README.md` 入口 | 无 GUI 截图版 |
| 9 | 已知限制 | 已具备 | `docs/user/known-limitations.md`（R-14/R-15 已记录、质量口径 v2、旁路与产品默认差异）；`residue-registry.json` **50 条 open 17**（R-24 由 e279、R-25 由 e302 关闭；R-26 蒸馏切章错位仍 open）（R-04/R-05 已补 e242 漂移定量归因，T7） | 六冲突仍 PENDING_SOURCE_REVIEW；再冻结执行、P12 未发生 |
| 10 | 全部问题处理结论 | 部分 | `residue-registry.json` + `status.md`（Round 55–193）+ `decisions.md`；`scripts/check_ledger_consistency.py` 自洽 PASS（residues=51 open=18；条数与 links 以脚本输出为准） | **12 项待裁定（T1–T12）**，其中 T11 已按裁定 §2① 由 e279 实现（修订继承冻结快照）；再冻结执行、P12 未发生 |
| 11 | 独立审核和用户最终验收引用 | 部分 | 独立裁定文件：`2026-10-2x-codex-*.md`（r48/r54/r71/r77/r81/r85/r96/e124/e131/e132/e133/e134/e135/e136/r181/flash-max）——过程性审核记录；`2026-12-14-user-v1-acceptance-signoff.md`（用户 2026-12-14 按路线 A 已知限制正式签收 v1.0 `20261212r141`，e713） | **终版独立审核未发生**；用户最终验收为路线 A 有限接受，不外推为签名/干净 Windows 商业分发认证，不得代签或代引 |

## 与 §11「完成判据」五条的关系（Round 193 现状）

1. **P01–P12 全完成 + M1/M2/M3 实跑**：P03 未决（六冲突）、P11 干净机未验、P12 未开始 → 不满足。
2. **Q/S 达标无发布阻断**：Q2 判定「现有语料规模不可达」（111 位命主 < 200，缺 130）、Q7 余 4 个 P8 冻结失败（T7）、Q3 定位层仅为候选（T6 未授权）、Q4 无人工真值、Q2 实现缺口 I3/I5/I7/I9 待 T5 → **不满足**。Q1 已由 T9 统一（e275）、Q5 子句已全覆盖且 R-25 已由 T12（e302）关闭。
3. **四书知识供给与人工门**：phase8 候选链 PRECHECK_READY、再冻结 EXECUTION_NOT_AUTHORIZED；R-18 只读核证完成但补丁未应用 → 不满足。
4. **证据绑定同一最终版本**：**部分**。**现行 r126 载荷（`491734fa…`，e330）**与当前运行时一致；历史 r125 载荷（`1dd9cdd2…`）曾与当时运行时一致、新鲜度门禁 ALL PASS（R-16 关闭，e304），但工作树仍未提交（T10 未授权），证据绑定的是**未提交工作树 + r125 载荷**；提交后需重新确认身份。
5. **独立审核 + 真人试用 + 用户接受**：均未发生 → 不满足。本轮已补 `m3-trial-plan.md`（2 专业 + 3 普通、知情同意、问题分级 P0–P3、20 条判断抽查表、隐私最小化、退出条件），但**参与者尚未招募**，且试用前置条件「载荷新鲜度」当前 FAIL（T8）；试用不得由 AI 补位。

**结论：整体仍为 NOT_ACCEPTED；本地可实现项已基本做完，剩余全部落在授权/外部面。** 稳定性义务 **67 子句全 C（执行方自测覆盖映射，按 e337/e338 §4 不构成门禁或最终验收通过证明）**；Q1 交付面统一（T9）、Q3 定位层与候选层落地（e285/e290）、Q5 全覆盖、Q2 合同缺口已修、Q7 基线 run_q（3150/4 P8）、Q8 本机闭环（现行 r126/e330 + 覆盖升级 16/16 e335 + 打包冒烟 8/8 e331；安装执行链按 e336 勘误收窄）、R-16 已关闭。判据 4 因工作树未提交仍为**部分**；判据 5（独立审核 + 真人试用 + 用户接受）未发生。剩余阻断：T4（≥200 独立命盘，缺 130）、T6（定位层应用）、T7（正式再冻结）、T10（Git 提交，锁保留）、Q3/Q4 人工判定、P12 真人试用、Q6 Anthropic 通道、干净 Windows 与签名。本矩阵只用于让审核方一眼看到「哪一项齐了、哪一项还差什么、差的部分由谁决定」，不构成任何验收声明。
