# 最终交付包清单（goal §11 对表）

> 用途：把 goal 文件 §11 的「至少提交」11 项与 5 条完成判据逐条对到**当前真实产物**，标出「已有 / 部分 / 缺失」，避免交付时靠记忆拼包。
> 口径：本清单里「现状」类表述（条数、最近轮次、裁定覆盖范围）随台账更新；历史批次记录（runbook 旧节、decisions 旧条目）是历史，不在此改写。
> 本文件是**执行方自查表**，不是验收结论；任何一项的「已有」都不等于该项已通过审核。
> 生成时间：2026-11-09（Round 229，e524）；最近对表 2026-12-16（Round 422，e720）。
> **身份**：曾交付验收的仍是 **r126**（`491734fa99c3d858423f1712b1da914141eb851aea2f6b497512c0af5ef9febe`，62,011,457 B，
> 副本 `dist/preserved/r126-20261117/payload/`），用户按路线 A 正式签收的 v1.0 基线为 **r141**（`a26d5942…`，e713）；`dist/XuanJiZi` 现状是**未发布 v1.1 候选 r143**
> （`30697e5e…`，17,191,699 B；整套 710 文件 / 149,043,995 B；
> 2026-12-16 09:17 在 HEAD `300715d2`、工作树 0 脏（`dirty_tracked_count=0`）下重建，构建前后
> `check_build_preflight.py --verify-after` 源码指纹比对 PASS，载荷内 `*.db-shm`/`*.db-wal`/`*.db-journal` 计数均为 0；
> 相对 r142 保全副本新增 3 个随包字体文件 `assets/fonts/xuanjizi-body.ttf`、`assets/fonts/xuanjizi-header.ttf`、`assets/fonts/LICENSE-NotoSansSC.txt`（XuanJiZi Sans，OFL 1.1 + 修改声明；`report_to_pdf.py` 只嵌 XuanJiZiSans），
> 双安装器 `c2c60332…` /
> `6271dd50…`（54,378,956 / 54,378,957 B）。
> r143 已过静态门、身份清单 v14 与冻结 KB/R-67 探针，**已于 2026-12-16 完成本机实机安装验证**（e720：noreg/default 双变体安装→起窗→九项 v1.1 冒烟→随包字体真实 PDF 嵌入→卸载零残留，见 `2026-12-16-r143-real-machine-verification.md`，只证明 r143 身份；r142 的同类实机链见 e717；r137 的同类实机链见 e708）；
> r142（`c2c8656f…`）整套保全在 `dist/preserved/r142-20261215/`；r141（`a26d5942…`）整套保全在 `dist/preserved/r141-20261212/`；r140（`da3c86c3…`）整套保全在 `dist/preserved/r140-20261212/`；
> r136（`490f8ad1…`）整套保全在 `dist/preserved/r136-20261208/`；r135（`50e043fe…`）整套保全在 `dist/preserved/r135-20261208/`；
> r134（`32d39f2c…`）因 R-16 在 e692 作废（新增 R-92）、r132（`6bba3c0f…`）因 R-16 作废、r133（`7aa3dd70…`）因构建窗口横跨并发会话的 git stash 作废（R-91），
> 均已整套保全到 `dist/preserved/` 并在清单内标注无效，不作交付身份。

## 1. 11 项提交物

| # | goal §11 要求 | 状态 | 当前产物 | 缺口 / 说明 |
| --- | --- | --- | --- | --- |
| 1 | 安装产物及 SHA-256 | **已有** | 清单身份已是 r143（本机实机链见 e720）：`dist/XuanJiZi/XuanJiZi.exe`（`30697e5e1d6c4204c343161476daf2d3db4b8d1cacb3643e828dfe7fa9075a92`，17,191,699 B；整套 710 文件 / 149,043,995 B）、`dist/installer/XuanJiZi-Setup-0.1.0-20261216r143.exe`（`c2c60332…`，54,378,956 B）、`dist/installer/XuanJiZi-Setup-0.1.0-20261216r143-noreg.exe`（`6271dd50…`，54,378,957 B），随附 `dist/installer/manifest-20261216r143.json`、`dist/installer/manifest-20261216r143-noreg.json`、`dist/payload-inventory.json`（710 文件 / `b2047dd1…`）；**外部备份（2026-12-16，e719）**：7 件与 SHA256SUMS.txt（684 B，`74ed2c4d…`，7/7 复算一致）已复制至 `D:\XuanJiZi-Releases\20261216r143\` 并逐件复算一致，**不含 onedir 载荷**；**r142 外部备份（2026-12-15，e716 暂存 → e717 复制收口）**：7 件与 SHA256SUMS.txt（684 B，7/7 复算一致）已复制至 `D:\XuanJiZi-Releases\20261215r142\` 并逐件复算一致（暂存回执 `evidence/e716-raw/backup-r142-staging.json`；复制复核 `evidence/e717-raw/real-machine-verification.txt` §5），**不含 onedir 载荷**；**r141 外部备份（2026-12-12，e712）**：`D:\XuanJiZi-Releases\20261212r141\`（7 件 + SHA256SUMS.txt）；r140 外部备份（2026-12-12，e711）在 `D:\XuanJiZi-Releases\20261212r140\`；r139 外部备份（e710）在 `D:\XuanJiZi-Releases\20261211r139\`；r138 外部备份（e709）在 `D:\XuanJiZi-Releases\20261210r138\`；r137 外部备份（e707）在 `D:\XuanJiZi-Releases\20261209r137\`；历史保全：`dist/preserved/r142-20261215/payload/XuanJiZi.exe`（`c2c8656f…`，17,191,699 B；e719 为 r143 让位而整套保全，本机实机链 e717）、`dist/preserved/r141-20261212/payload/XuanJiZi.exe`（`a26d5942…`，17,179,386 B；v1.0 路线 A 签收基线，e716 为 r142 让位而整套保全）、`dist/preserved/r140-20261212/payload/XuanJiZi.exe`（`da3c86c3…`，17,176,414 B；e712 为 r141 让位而整套保全）、`dist/preserved/r139-20261211/payload/XuanJiZi.exe`（`759b12ae…`，17,173,977 B；e711 为 r140 让位而整套保全）、`dist/preserved/r138-20261210/payload/XuanJiZi.exe`（`06348f93…`，17,163,556 B；e710 为 r139 让位而整套保全）、`dist/preserved/r137-20261209/payload/XuanJiZi.exe`（`7603c68d…`，17,159,845 B；e709 为 r138 让位而整套保全）、`dist/preserved/r136-20261208/payload/XuanJiZi.exe`（`490f8ad1…`，17,157,535 B；e706 为 r137 让位而整套保全）、`dist/preserved/r135-20261208/payload/XuanJiZi.exe`（`50e043fe…`，17,155,971 B；R-16 复发 + R-93 作废）、`dist/preserved/r126-20261117/payload/XuanJiZi.exe`（`491734fa…`，62,011,457 B）、`dist/preserved/r131-20261203/payload/XuanJiZi.exe`（`c24cfdc5…`，18,501,705 B）、`dist/installer/XuanJiZi-Setup-0.1.0-20261128r131-noreg.exe`（`e8ef106c…`，46,769,068 B；其 manifest 已丢失）、`dist/preserved/r132-20261203/`（733 文件；R-16 作废）、`dist/preserved/r133-20261204/`（421 文件；R-91 作废）、`dist/preserved/r134-20261204/`（733 文件；R-16/R-92 作废） | 全部**未签名**；r143 未对外发布（尚未实机验证）、已置入随包 OFL 字体（R-77 由 e719 结案）；r142 未对外发布（已本机实机验证，e717）；r141（已按路线 A 签收 v1.0，e713）、r140、r139、r138、r137（本机实机链见 e708）、r136（实机链见 e704）源码已变；r135（R-16 复发/R-93）、r132（R-16）、r133（R-91）、r134（R-16/R-92）为已作废候选，只整套保全不计数；r126 两个安装器、r128/r130 全部产物、r131 标准变体已随 dist 事故丢失（R-86；e699 按方案 C 结案）；干净 Windows 未验（R-P11-1）。字节身份已进每轮电池：`scripts/check_installer_identity.py` 现场复算现行三件 + `dist/installer/manifest-*.json` + 载荷 exe，负向自检会打红 |
| 2 | 源码/工作树/依赖/知识/模型配置身份清单 | **部分** | `evidence/e719-raw/identity-manifest-v14.json`（r143 身份：schema `xuanjizi.identity` v2、8017 个文件、`deps 155`、`prompts 7`、`installers 2`（r143 default+noreg）、`lock 2994`、`tree_sha256 21e2fd5f…`、HEAD `300715d2`；`scripts/check_identity_manifest.py` 复算比对 PASS；v13（r142，已作废）、v12（r141，已作废）、v11（r140，已作废）、v10（r139，已作废）、v9（r138，已作废）、v8（r137，已作废）、v7 `evidence/e703-raw/identity-manifest-v7.json`（r136，已作废）、v6（r135，已作废）、v5（r134，已作废）、v4（r132，已作废）、v3 `evidence/e599-raw/identity-manifest-v3.json`、v2 `evidence/e444-raw/identity-manifest-v2.json` 冻结留档）、`evidence/e439-raw/identity-manifest.json`（v1，冻结保留）、`evidence/e387-raw/worktree-identity.json`（逐文件明细）、`release-manifest.json` | 依赖已由 `requirements-lock.txt`（154 条）锁定并与 venv 实际版本互校（当前 venv 为 Python 3.13.18），但**不是** `requirements.txt` 的可重建锁（无哈希校验）；模型配置只到「环境变量名 + 默认值表达式 + 提示词哈希」，无已批准真实凭据与计费记录；源码已入库（HEAD `300715d2`、工作树 0 脏） |
| 3 | F1–F11 与 P01–P12 完成矩阵 | **部分** | `task-matrix.json`（P00–P12，`check_task_matrix.py` 机械核验）、`f1-f11-completion-matrix.md`（`check_f_completion_matrix.py` 机械核验，e438）、`goal-11-deliverable-matrix.md`（`check_goal11_matrix.py` 机械核验） | **F1–F11 已有矩阵但未全达标**：已有 3（F2、F4、F6）、部分 8（F1、F3、F5、F7、F8、F9、F10、F11）、缺失 0（e676/e677 复核：三行指向的 8 个用例文件 73 passed，已由 `scripts/check_f_matrix_evidence.py` 每轮重跑）（F5 已有追问接口的 archive_id 档案锚与 11 项离线回归 e441，但前端没有选择档案锚的交互、真实模型冲突呈现未验，故仍为部分；e438 裁定 §3/§4）；P12 仅 prepared（缺 2 标注人 + 1 仲裁 + 5 试用参与人） |
| 4 | Q1–Q8 与 S1–S10 原始证据索引 | **部分** | `quality-gates.md`（Q1–Q8 逐行，Q2–Q5/Q7/Q8 数字绑机读来源）、`evidence-index.json`（715 条，e720）、`stability-obligation-assertion-map.md`（67 子句全 C）、`stability-evidence-map.md` | Q2 需 200 份专业标注（T4）；Q4 需人工判定（R-P07-2）；Q3 人工判定未做；Q6 真实调用与费用证据为历史批次，当前产品路径未做真实模型调用验收（r136 仅做安装/运行验证） |
| 5 | 独立参考与专业评审材料 | **部分** | 独立参考：`evidence/e103-solar-terms-v42-contract.json`（e103，v4.2 全量节气独立对照，行契约由来源推导）；专业评审包已备：`q3-semantic-support-review-packet.md`、`q4-validator-review-packet.md`、`r-p12-trial-review-pack-20261027.md`、`r-p03-1-conflict-final-review-request.md` | 参考与包在，**回执缺**：六条官方日期仍为 `PENDING_SOURCE_REVIEW`、323 项超差未豁免、Q2 盲标表 0 行已填、无任何外部专业人员签署意见（按 2026-11-19 e443 裁定 §2.1 由「缺失」改「部分」） |
| 6 | 真实模型调用与费用汇总 | **部分** | 历史批次：`evidence/p081-summary-final.json`（`calls.total=112`、`cost.spent_usd_ledger=6.4916082`，账本/usage 审计/费用汇总/执行记录字节身份一致）、`2026-10-31-codex-e136-adjudication.md`（费用复核）、`2026-10-31-p081-quality-errata-e136.md`（质量勘误版） | 历史证据在，**当前产品路径未验收**：112 次调用属早期配置批次（质量与 M1 未过、Anthropic 未执行、首调 usage 维度未冻结导致一次保守顶格结算，供应商最终净扣款无证据）；本裁定未授权新的调用或凭据使用，Q6 仍为部分（按 2026-11-19 e443 裁定 §2.2 由「缺失」改「部分」） |
| 7 | 迁移/升级/备份恢复记录 | **已有** | `migration-upgrade-recovery-record-20261031.md`、e333（13 阶段真实 HTTP）、e335（r125→r126 覆盖升级 16/16）、**e442（r126→r128 覆盖升级：660→5,679 文件、主程序换 `387544ca…`、旧命盘仍可读、用户库仍一份）** | 未在干净 Windows 上重跑（R-P11-1）；`default` 变体覆盖升级与升级失败回退未测 |
| 8 | 使用说明 | **已有** | `docs/user/quickstart.md`、`data-and-privacy.md`、`p11-packaging-checklist.md`、`README.md`；`scripts/verify_quickstart_flow.py` 照文档真跑 13 阶段 | 文档 claim 由 `check_user_docs_contract.py` 守（40 条），只做「字面量存在」，不做语义等价 |
| 9 | 已知限制 | **已有** | `docs/user/known-limitations.md`（§4.1 鉴权＝R-27、§4.2 MCP 监听＝R-28、§8 四类质量缺陷） | R-27 修复在候选 r128 载荷上静态 6/6（e430）与运行 11/11（e432）通过；候选 r131 载荷同样含该修复（e631：`static/js/auth.js` 存在、**真实 Chromium 登录覆盖层/错键提示/正确键进入/刷新免登录全通过**），但 **r126 已发布载荷不含**；R-28 无 MCP 鉴权，仅默认收窄到 `127.0.0.1`（e426） |
| 10 | 全部问题处理结论 | **部分** | `residue-registry.json`（123 条 / open 22，`check_residues.py` 机械核验）、`decisions.md`、`adjudication-index.md`、`r30-declared-gap.md` | R-27（r131 已修、r126 未含）、R-30、R-P11-1/4、R-80（本机无 Docker，clear_when 要求真跑）仍 open；R-95 已由 e708 结案（空 `four_pillars` 渲染修复在 r137 载荷上实机复现通过：空态文案、零 console/pageerror），其行为级回归用例缺口 R-97 已由 e718 结案（`tests/test_r97_empty_four_pillars_e2e.py` 2 passed）；R-77 已由 e719 结案（r143 载荷纳入两份 OFL 字体 XuanJiZi Sans 与 OFL 1.1 许可，`tests/test_report_to_pdf_v11.py` 18 passed、`verify_release_manifest.py` 与 `check_identity_manifest.py` v14 PASS）；R-83/R-93 已由 e703 重建 r136 关闭；R-86/R-87 由 e699 按方案 C 结案（缺件不由仓库重建、确认不可恢复，改由外部保管并由 e692 具名承托）；R-91（e699 加构建后指纹门 `--verify-after`，不一致拒绝生成安装器）与 R-92（e699 树静默后对账 PASS 并复登）已结案；R-36 已由 e690 结案（重建 r132 后 `verify_release_manifest.py` PASS）；R-28、R-P11-6、R-89、R-70（e697 并入交付）、R-88（e697 编号口径）已结案；R-30 断链选 DECLARED_GAP，迁移未授权；R-74 由 e702 按分支 B 结案（交付身份口径裁定 + 63 门分类表 + 行尾归一修复），口径见 `2026-12-08-r74-clone-scope-adjudication.md` 与 `delivery-package-locations.md` |
| 11 | 独立审核和用户最终验收引用 | **部分** | `2026-12-14-user-v1-acceptance-signoff.md`（用户 2026-12-14 按路线 A 正式签收 `20261212r141` 为 v1.0，结论 `ACCEPTED_ROUTE_A`）；`adjudication-index.md` 同步登记截至 e713 的全部裁定 | 用户本人已按路线 A 已知限制完成正式签收；第三方商业独立审核与 M3 外部五人试用按路线 A 留作已知限制，未宣称商业公开发布 |

## 2. 5 条完成判据

| # | 判据 | 现状 |
| --- | --- | --- |
| 1 | P01–P12 全部完成，M1/M2/M3 有实际运行与验收 | **未满足**：P12 prepared；M3 试用未开始（`m3-trial-plan.md` 仅有计划） |
| 2 | Q1–Q8、S1–S10 达标，无发布阻断，未用删除分母/放宽容差/扩大跳过/改参考答案掩盖 | **部分**：S 映射 67/67 C 且引用可核验；分母完整性已审（e383）；Q2/Q3/Q4/Q6 仍需人工或真实调用 |
| 3 | 四书供给满足专门目标与人工门，且不循环互认 | **未满足**：四书供给与人工门未开展（T6 数据补丁待裁；Q3 人工判定未做） |
| 4 | 证据绑定同一最终交付版本 | **部分**：清单身份已统一到 r143（e719：载荷 `30697e5e…` / 17,191,699 B / 710 文件、双安装器、`dist/payload-inventory.json` 710 文件 / `b2047dd1…`、`verify_release_manifest.py` 重建后 PASS 0 failure 0 warning、`check_identity_manifest.py` v14 PASS；e720 本机实机链通过）；r142（源码已变；本机实机链见 e717）、r141（已按路线 A 签收 v1.0，源码在 v1.1 周期已变）、r140（源码已变）、r139（源码已变）、r138（源码已变）、r137（源码已变；本机实机链见 e708）、r136（源码已变）、r135（R-16 复发/R-93）、r132（R-16）、r133（R-91）与 r134（R-16/R-92）已各自保全；r131 只保载荷与免注册安装器、r128/r130 产物已丢失（R-86）；F1–F11 矩阵已交付（`f1-f11-completion-matrix.md`，部分功能判据仍未完整验收） |
| 5 | 独立审核方接受 + 专业/普通试用完成 + 用户明确接受；执行方不自签 | **部分（用户已按路线 A 签收）**：已获用户 2026-12-14 正式签收 v1.0（`2026-12-14-user-v1-acceptance-signoff.md`，结论 `ACCEPTED_ROUTE_A`）；第三方商业独立审核与 M3 外部五人试用按路线 A 留作已知限制 |

## 3. 结论（执行方口径）

- 工程候选：**r143 v1.1 载荷 + 两个安装器已在 HEAD `300715d2`、工作树 0 脏下具名重建**（载荷 `30697e5e…` 17,191,699 B / 710 文件 / 149,043,995 B，含两份随包 OFL 字体与许可；安装器 `c2c60332…` 54,378,956 B / `6271dd50…` 54,378,957 B），清单、身份清单（v14，源码身份集 53 文件不变）与载荷清单已切到 r143，静态门与冻结 KB/R-67 探针全 PASS，r142 整套保全在 `dist/preserved/r142-20261215/`；R-77 已结案，r143 **已于 2026-12-16 完成本机实机安装验证**（e720，见 `2026-12-16-r143-real-machine-verification.md`；r142 的同类实机链见 e717；r137 的同类链见 e708）；干净 Windows、签名与商业独立审核未做，仍不作公开发布版本。r141（2026-12-14 由用户按路线 A 已知限制签收为个人/受控 v1.0，见 `2026-12-14-user-v1-acceptance-signoff.md`）及更早 r140–r132 均已各自整套保全（`dist/preserved/`）。
- 用户已接受：**是（2026-12-14 按路线 A 已知限制正式签收 `20261212r141` 为 v1.0，见 `2026-12-14-user-v1-acceptance-signoff.md`）**。
- 是否已获准公开发布：**否**（未签名、无干净 Windows 安装验收、无最终验收）。
- r130（`ff4d73b1…`）与 r128 的产物已随 dist 事故丢失（R-86），其历史证据仅留在台账里，盘上不再有对应文件。

## 4. 维护约定

任何一项状态变化时，改本表并登记新证据；本表不替代 `task-matrix.json`（阶段状态）与 `quality-gates.md`（质量门），三者口径冲突时以机读文件 + 门禁输出为准。
本表的 11 行 + 5 行结构、状态词、路径与证据 id 由 `scripts/check_delivery_checklist.py` 机械核验；身份行必须同时出现已发布与候选两个完整 SHA-256。
