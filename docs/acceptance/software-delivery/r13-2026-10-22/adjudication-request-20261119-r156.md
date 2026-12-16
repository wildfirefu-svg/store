# 待裁定请求（全量现行版，2026-11-19，Round 156）

**本文件的性质**：执行方已把本地能做的工程项做到当日边界，剩下的每一项都卡在「需要用户/独立方裁定或提供资源」上。
本文件按 `AGENTS.md` §12 与 goal 文件「当出现需要裁定时列出」的要求，把这些项一次性列清：现状证据、请求裁定的范围、
批准后执行方会做什么、拒绝后记录什么。**本文件不是验收声明，任何一项都不由执行方自签**；整体仍 NOT_ACCEPTED。

本文件取代 `final-acceptance-readiness.md` 中 e148/e172 两节的「待用户授权」清单作为**现行**待裁定口径（那两节写于
2026-10-31，早于 r126 重绑 e330、e434/e438/e443 三轮裁定与 r128 候选载荷，现状已变）；两节保留为历史。

### 2V. R-86（交付产物与依赖环境丢失）

2026-12-03 发现工作区 `dist/`、`build/`、`.venv` 均不存在：r126 已发布安装器与载荷、r128 保全载荷、r131 候选载荷、
`dist/installer/manifest-*.json` 全部不在磁盘上；同时 `.tmp/` 部分文件消失（R-06 的证据路径因此悬空，已改指长期留存证据）。
证据目录（`evidence/` 858 个条目）、台账（`evidence-index.json` 46,843,259 B）、清单与文档都完好。

三个门当场由 PASS 变 FAIL（用系统 Python 直接跑）：

```
check_installer_identity  RESULT: FAIL (4 artifact identity mismatch(es): installer, installer.test_variant, installer.noreg_variant, bundle.exe)
check_preserved_payloads  RESULT: FAIL (no preservation-inventory.json under dist/preserved/)
check_payload_freshness   RESULT: FAIL (载荷不存在：...dist\XuanJiZi\XuanJiZi.exe)
```

需要你决定（三选一）：

- **A（建议先做）** 先确认有没有 `dist/` 的备份（本机其他路径、外部盘、云）。有备份就恢复，并按 `release-manifest.json`
  与 `preservation-inventory.json` 逐条复核哈希——e685 证据里已写入最后一次已知的 5 个产物身份，可直接比对。
- **B** 裁定「交付产物以外部保管为准」，把保管位置与访问方式写进交付包第 1 项；本机不再要求存在。
- **C** 授权重建安装器与载荷（属 F 项发布行为）：需先定 F（引擎口径），否则重建出来的仍是缺 R-66 别名的那一版。

不做任何一项的后果：第 1 项无法在磁盘上复核，R-36/R-83 的「重建后验证」也失去基线。


## 0. 一页裁定清单（2026-12-01，Round 333 汇总）

下面每一行都只需一句「批 / 不批」。第三列是**执行方建议**（不是裁定，裁定由你写）；第四列是「不裁的后果」——
这些后果现在每天都在发生，不是假设。逐项的完整证据与批准后动作见第 2 节对应小节。

| # | 项 | 你只需决定 | 执行方建议（附理由） | 不裁的后果 |
|---|---|---|---|---|
| 1 | **A** 提交与推送 | 提交分组与是否推送 | 先按「运行时 + 验证体系」两批提交（与第 8 行合并处理），png 保持不入库、清单在提交后重算；理由：HEAD 缺 6 个被 import 的运行时模块（e626/e627），任何「按提交复核」现在都无从谈起 | 身份清单继续只能按「时点快照」表述，独立审核无法按提交复核 |
| 2 | **B** 付费诊断批 | 批准 USD 8（累计仍受 50 约束） | 批；理由：离线彩排与零外呼门已实测，10 次调用都在既有预算内 | Q6 维度停在 112 次既有调用，无新增真实调用证据 |
| 3 | **C** 知识库再冻结 | 是否采用 `kb-20261127-r67` 候选并重冻结（**与 F 同批**，见 e632） | 批，但必须在 F 之后或同批；理由：e632 实测重冻结要改 4 处（候选 kb 737,280 B / 7b45ab86…、source raw_bytes、kb_equivalence 6/59 命中数、computability_probe 19/58 项 days_to_junction 随引擎变），先冻结会把当前引擎口径烘进产物 | phase8 四条链长期红，P08 无法收口；若先于 F 冻结，改口径要再冻一次 |
| 4 | **D** Q2 范围 | 200 盘从哪来、谁判 | 用现有 trace 池 + 双人标注；理由：判据已彩排可用（e633：空表拒绝、合成满分停在 PENDING_REVIEW、95%/94.5% 边界精确），缺的只有真标签与评审方 | Q2 无法启动，P09 的 Q2 门槛只能空着 |
| 5 | **E** 最小源码修改 | 批哪几处（现有三处：R-73 B 侧、R-27、R-75 性别归一） | 批 R-73 B 侧（恢复有界重试，补丁已在隔离副本验证：e630）、R-27（`BAZI_API_KEY` 下前端注入 Authorization，e631 已证源码侧可用）、R-75（MCP 性别归一，e636 已复现静默按女）；R-21 检索行为变更缓；理由：前两者关乎数据安全与可用性，改动局部可回归；R-21 改的是检索质量，需先定口径 | 恢复在连接未释放时仍会中途失败；开鉴权后桌面端全 401 |
| 6 | **F** 发布身份与引擎口径 | 交付按哪份引擎 + 是否重建载荷 | 按工作树引擎（含节气修复）交付，源码身份用工作树快照；下一次构建必须在提交之后重跑；理由：e628 实测 HEAD 的节气近似公式平均错 22.1 h、最坏 51.2 h，按 HEAD 交付等于退回该修复；且 r131 载荷缺 R-66 别名（e623），不能直接发布 | 交付物与源码身份对不上，或发布出缺别名归一/退回节气误差的载荷 |
| 7 | **2G** R-60 卸载残留 | 改安装器还是写进文档 | 先写进用户文档，随 F 的下一次构建一起改安装器；理由：改 Inno 要重建载荷，与 F 同批做更省 | 用户卸载后见残留文件、第二次卸载返回 1，无说明 |
| 10 | **2O** R-80 Docker 路径未验证 | 批修 `.dockerignore`/compose（需 docker 环境验证） | 补 `.dockerignore`（`.venv`/`evidence`/`.tmp`/`docs`）并把卷改到库实际路径或设 `BAZI_DB_PATH`；理由：构建上下文约 23 GB，容器重建丢库 | Docker 部署方式保持不可用状态（若交付说明里仍列 docker-compose 即为过度承诺） |
| 9 | **2N** R-79 运行产物 7.11 GB 未忽略 | 加忽略规则并清理，或保留但提交时排除 | 加忽略规则（`evidence/candidate-runtime/candidate-scratch/`、`*.log` 类产物）并清理 scratch；理由：误用 `git add -A` 会把 10 份 305 MB 的 `torch_cpu.dll` 推进历史 | R-74 的批次永远带着 7 GB 噪声，稍不注意就污染历史 |
| 8 | **2I** R-74 入库范围 | 分批入库 or 工作树快照 | 分批入库（`scripts/`、`tests/` 主体 + 6 个根模块，排除根目录探针与产物）；理由：不改的话 §28 的 44 个用例与电池 60 个门永远不在提交历史里，干净克隆跑不出本版行为 | 验证体系不可复现，源码身份语义永远停在「时点快照」 |
| 9 | **2J** R-76 案例检索离线行为 | 改产品检索行为 or 写进已知限制 | 批（有界超时后回落 TF-IDF，或离线直接报资源缺失）；理由：实测单次 90 s 未返回、整文件跑测挂起 >600 s，静默卡死用户无法自诊断 | 离线/弱网点「案例检索」长时间无响应，只能写进限制 |
| 10 | **2K** R-77 PDF 字体许可 | 接受并写入交付说明，或换开源中文字体后重建 | 判：KaiTi/SimHei 属 Windows 系统字体，报告里嵌入的是子集；若要对外分发，换思源黑体更稳（代价是重建载荷） | 交付说明里只能写「字体许可未确认」，属 P11 要求核对项 |
| 11 | **2L** R-78 库损坏时的启动行为 | 是否改 data_store 启动路径，让损坏库给出可读提示并指向备份恢复 | 批；理由：现在是 traceback 直接退出、窗口根本起不来，用户无法自救（e642 实测） | 故障矩阵缺这一格；真实支持场景（升级中断/磁盘错误/拷错文件）下用户只会看到闪退 |
| 12 | **2P** R-81 新鲜度门盲区 | 批改检查口径（派生集合 + 交付时现场重算） | 换成派生集合（source-identity / import 闭包，覆盖 `knowledge-base/*.py`）并在交付校验里重算；理由：12 个硬编码文件已造成一次假绿发布 | 后续构建可能重演「manifest 写新鲜、实际缺改动」 |
| 13 | **2Q** R-82 测试子进程编码契约 | 测试内固定子进程 utf-8 / 只在外层设 / 写进限制 | 建议在测试内给子进程 `PYTHONIOENCODING=utf-8`；理由：e665 实测常规调用该文件 2 failed，设环境变量后 23 passed | 常规跑全量永远多 2 条假红，冻结基线失败集被误读 |
| 14 | **2S** R-83 载荷目录污染 | 重建时剔除测试产物与 WAL/SHM，还是登记进清单 | 剔除（A）：这些是测试库残留与运行时 WAL，进安装包只会让文件数/摘要永远对不上；理由：e670 观测到 4 个 `_test_*.db-shm/-wal` 与正式库 `bazi_kb.db-shm`（mtime 16:25 晚于构建 15:06），另有 cpython-310/314 两种字节码混存 | 重建后的载荷仍带 5 个清单外文件与 2 个不存在的 pyc 引用，`verify_release_manifest` 持续红 |

> 说明：第 1 行与第 8 行是同一件事的两面（提交什么、提交到哪），可以一次答复；第 6 行与第 7 行合并成「下一次构建做什么」也可以一次答复。
| 2T R-84 | PDF 报告产物写进程 CWD、无清理（e682：仓库根 288 份/63 MiB） | A 写入用户数据目录 + 保留策略（建议）；B 仅在文档写明位置与手动清理 | 长期使用磁盘无上限增长 |
| 2U R-85 | 备份/恢复与业务端点共用限流桶，高负载下备份被 429（e683：3/3 全拒） | A 给 /api/admin 单独预算（建议）；B 仅在文档写明重试 | 用户以为备份坏了 |

| 2W **R-87 证据落 .tmp 的两条历史条目** | 历史证据落在 `.tmp/`，清理后 2 条 sha256 映射悬空（e687） | A 补 errata 说明「证据为临时脚本、已清理」（建议）；B 把可用副本迁入 evidence/ 重登记 | 台账 2 项长期红，且易被误读成产物丢失 |
| 2V **R-86 产物丢失怎么补** | 从备份恢复 `dist/`／裁定产物改由外部保管／授权重建 | 先查备份；无备份则按 F 项裁定后重建，并按证据里记的最后已知哈希复核 | 交付包第 1 项无法在磁盘上复核，三项产物门持续 FAIL |
| 2X **R-88 台账批次号 11 组重复** | 重排编号（并按批次号查轮次的人要重学新号），或裁定「编号不必唯一、以 e-id 为准」 | B 后者（建议）：11 组里有 3 组只是同一 e-id 的标题连写，重排要连带改叙述坐标，收益不抵风险；新门已把历史组钉死，新重复一律 FAIL | 不清的话按批次号查轮次会静默指错（只搜到先出现的那条），且新批次可能再踩同一个坑 |
| 2Y **R-89 外部进程改写 19 个受登记文件** | 确认这次改写是谁做的、内容是否为准（受权恢复 → 按新内容重登记；非受权 → 按原登记字节还原） | 先定性再处置：来源未明就刷新登记哈希等于把改动洗白；`check_ledger_consistency` 现为 FAIL(419)，403 条来自这批改写 | 台账哈希对照失去判定力，phase8 冻结快照的字节身份无法复核；每轮都要在 419 项噪声里找自己的改动 |
| 2Z **R-90 r134 未做实机安装与试用** | r134 载荷与双安装器已按 71 文件字节钉住重建，但没有一次安装→起窗→健康检查→冒烟→卸载；r126 时期的实机证据不能外推到它（e691） | A 在本机跑 noreg 变体的安装/健康检查/冒烟/卸载并留证（建议）；B 裁定「交付以静态身份为准，实机链由用户侧执行」 | 已由 e704 结案：r136 本机实机链通过（`2026-12-09-r90-r27-real-machine-verification.md`） |
| 3A **R-91 构建窗口内并发改写工作树** | 13:35–14:15 另一会话在同一树上 stash/commit，r133 成了混合树而整套作废；树指纹校验只存在于人工流程（e691） | A 把 `.tmp/verify_pin.py` 固化成 `scripts/` 正式入口并接进构建预检（建议）；B 仅在 runbook 写明人工步骤 | 下一个构建仍可能产出身份不可复现的产物 |
| 3B **R-92 对账期间并发写已登记源码** | 本轮 15:15 另一会话提交 5a171d9e 并继续改 `api_server.py`，登记哈希只能靠时机侥幸成立（e692） | 等树静默 10 分钟后复跑并重登（执行方已按此做，无需裁定）；需裁定的是是否把台账口径改成「按发布身份冻结」 | 台账一致性门在有写者时结果不稳定，易被误读成产品回归 |

## 1. 现状基线（可机械复算，勿引用叙述）

| 面 | 现在 | 来源 |
|---|---|---|
| 台账 | entries 716、残留 123 / open 22、链接 291 | `evidence-index.json` + `residue-registry.json`；`check_ledger_consistency.py` 现为 **PASS**（e692：10 件历史缺件用 `absent_artifacts` 逐件具名承托；e705 起 open 由 30 降到 24；e719 起 22） |
| 交付构建 | `20261216r144`，载荷 `32310571faec3cba…` | `release-manifest.json`，`check_doc_state_claims.py` PASS（r144 于 e721 在 HEAD `f793b482`、工作树 0 脏下具名重建，先整套保全 r143，两条身份门随之消除；r144 尚未本机实机验证，r143 已于 2026-12-16 完成本机实机链（e720），r142 已于 2026-12-15 完成本机实机链（e717），r137 的实机链见 e708，r141 为 v1.0 路线 A 签收基线；r144 纳入应用图标，r143 纳入两份 OFL 随包字体，R-77 结案） |
| 全量基线 | e323：3216 passed / 4 failed / 8 skipped / 7 deselected / 1 xfailed | 现行冻结基线；4 failed 即 R-04 的 phase8 链 |
| 门禁电池 | 63 门：**61 pass / 2 known-fail**（按 `GATES` 期望值静态推导；**实跑 61 pass**（e721 重建 r144 后 `verify_release_manifest.py`、`check_payload_freshness.py`、`check_source_identity.py` 全部 PASS（重建当次电池曾红，均由本次台账重登与 r143 身份切换消除））；e702 新增 `check_gate_state_requirements.py`；另 3 门慢门只在 `--include-slow` 下跑：`check_secret_leaks.py`、`check_preserved_payloads.py`、`check_payload_freshness.py`；e694 全量一轮 65 项里 63 项通过、2 项为已声明 known-fail：`check_build_preflight` 的出目录保护与 `check_revision_chains` 的 R-30；实跑日志见同目录 `gate-battery-final.json`，不登记哈希——每次重跑都会改写字节） | `scripts/run_gate_battery.py`；本轮转绿：`check_ledger_consistency`、`check_doc_state_claims`、`check_adjudication_request_facts`、`check_state_write_receipts`（R-94 具名例外）、`check_quality_gates_numbers`、`check_phase_matrix`、`check_payload_freshness`（R-81 关闭）、`check_secret_leaks`（删掉自留全量日志） |
| 最近工程轮 | e721（r144 具名授权重建：按用户 m12604 先整套保全 r143 至 `dist/preserved/r143-20261216/`（710 文件 / 149,043,995 B），在 HEAD `f793b482`、工作树 0 脏下重建（载荷 `32310571…` / 17,229,204 B / 712 文件 / 149,221,542 B，纳入应用图标；双安装器 `59f051a7…` / `1e7c1ddd…` 各 54,701,567 / 54,701,565 B；身份清单 v15 8,025 文件 / `1181df04…`；外备 7 件与 SHA256SUMS.txt（684 B）复制至 `D:\XuanJiZi-Releases\20261216r144\` 并 7/7 复算一致），第 354 批；上一条 e720（r143 本机实机安装验证通过：noreg/default 双变体静默安装→隔离起窗→九项 v1.1 冒烟→随包字体真实 PDF 嵌入（`XuanJiZiSans`，无 SimHei/SimKai）→卸载零残留，用户库 5,009,408 B / `758BAB6A…` 全程不变，R-P11-1 保持 open 仅追加 progress），第 353 批；上一条 e719（r143 具名授权重建：按用户 m12017 先整套保全 r142 至 `dist/preserved/r142-20261215/`（707 文件 / 127,856,640 B），在 HEAD `300715d2`、工作树 0 脏下重建（载荷 `30697e5e…` / 17,191,699 B / 710 文件 / 149,043,995 B，纳入两份 OFL 字体与许可，R-77 结案；双安装器 `c2c60332…` / `6271dd50…` 各 54,378,956 / 54,378,957 B；身份清单 v14 8,017 文件 / `21e2fd5f…`；外备 7 件与 SHA256SUMS.txt（684 B）复制至 `D:\XuanJiZi-Releases\20261216r143\` 并 7/7 复算一致），第 352 批；上一条 e718（R-97 行为级回归实跑通过并结案（`tests/test_r97_empty_four_pillars_e2e.py` 2 passed）；R-77 随包 OFL 字体置入 `assets/fonts/`（Noto Sans SC 实例化改名 XuanJiZi Sans + LICENSE，18 passed、样例 PDF 仅嵌 XuanJiZiSans），r142 载荷未含待下次具名重建，第 351 批；上一条 e717（r142 本机实机安装验证通过：noreg/default 双变体静默安装→隔离起窗→九项 v1.1 冒烟 9/9→卸载零残留，用户库 5,009,408 B / `758BAB6A…` 全程不变，R-P11-1 保持 open 仅追加 progress，D: 外备 8 件复制收口逐件复算一致，第 350 批；上一条 e716（r142 具名授权重建：v1.1 九项升级、R-26/R-20/R-18、Q2 范围收窄与 `api.js` 取消拒绝修复在 HEAD `9d356322` 重建，先整套保全 r141 至 `dist/preserved/r141-20261212/`，载荷 `c2c8656f…` / 707 文件 / 127,856,640 B、双安装器 `4677e7f8…`/`64f578ab…`、身份清单 v13 8,005 文件 / `e393fb0c…`，外备暂存待复制至 `D:\XuanJiZi-Releases\20261215r142\`，第 349 批；上一条 e715（Q2 对照义务集按仓库可得语料收窄（17→3 份 / 100 例，4 条 q2 失败清零，e715/round 417，第 348 批）；上一条 e714（v1.1 批次 0–D 落库后 75 条登记哈希按现状重登；q3_locator_candidates 分级链对齐 check_citation_integrity 的章名勘误判据（133/0/0），两条旧断言随 R-26 切章改写；rebuild_readiness _skeleton 改合成 manifest；q2 四红定性为数据可得性缺失（17 份义务 jsonl 盘上仅 3 份）如实报告，第 347 批；上一条 e713（用户 2026-12-14 明示按路线 A 已知限制正式签收玄机子 v1.0 / `20261212r141`，落盘 `2026-12-14-user-v1-acceptance-signoff.md`（`ACCEPTED_ROUTE_A`）并同步裁定索引、台账与交付清单，批准提交并推送 `e713` 批至 `origin/lead-w18-20261208`，第 346 批；上一条 e712（r141 具名授权重建：紫微宫格自适应与图表↔总览往返保留正文（7b5c6167）、命主原位编辑与合婚双方完整四柱（5058812a）入库后五道身份门红 + 74 条台账登记过期，先整套保全 r140 再重建 r141（载荷 `a26d5942…`、双安装器 `a3e6b583…`/`bb1b072e…`）并外备至 `D:\XuanJiZi-Releases\20261212r141\`，第 345 批；上一条 e711（r140 具名授权重建：指正链修复 b11b75dd、白话人生重点总结 3b30513e 与外部修复包 5f285dd8（分句级纠错语境、白话总结入全链路、报告目录与行内渲染）入库后五道身份/台账门红 + 22 条台账登记过期，先整套保全 r139 再重建 r140（载荷 `da3c86c3…`、双安装器 `41c6d56c…`/`d0f1184b…`）并外备至 `D:\XuanJiZi-Releases\20261212r140\`，第 344 批；上一条 e710（r139 具名授权重建：整机巡测修复包 f24e8754 与全修 762b6111（删除旧卡片两文件，源码身份集 54→53 文件）入库后两道身份门红 + 21 条台账登记过期，先整套保全 r138 再重建 r139（载荷 `759b12ae…`、双安装器 `e6894c6f…`/`19027364…`）并外备至 `D:\XuanJiZi-Releases\20261211r139\`，第 343 批；上一条 e709（r138 具名授权重建：方案 A 机读 JSON 泄露修复与其后的 UI/timeline 修复入库后两道身份门红，先整套保全 r137 再重建 r138（载荷 `06348f93…`、双安装器 `dd0fffa3…`/`f11fd69b…`）并外备至 `D:\XuanJiZi-Releases\20261210r138\`，第 342 批；上一条 e708：r137 本机实机验证：双变体安装→起窗→空四柱复现→PDF 原生另存为→卸载零残留，R-95 结案、另开 R-97，第 341 批；上一条 e707：r137 产物外部备份登记：`D:\XuanJiZi-Releases\20261209r137\` 7 件 + `SHA256SUMS.txt` 7/7 复核一致，**不含 onefile 载荷**，第 340 批；上一条 e706：r137 重建：14 项 UI 改动与桌面端原生另存为修复入库推送后，载荷新鲜度/源码身份双 FAIL，先保全 r136 再重建 r137；上一条 e705：非阻断尾巴清扫 R-04/R-05/R-66/R-48/R-79/R-96 结案、open 30→24；再上一条 e704：R-90/R-27 本机实机验证） |

## 2. 需要用户裁定的项（A–G 七项，均只需一句批准/拒绝；2B/2C/2D 为后续追加的缺口）

### A. 提交与推送授权

- **现状**：工作树 dirty（产品源码、测试、脚本、文档多处于已修改状态），`docs/acceptance/.../r13-2026-10-22/`
  整目录**未跟踪**；本轮所有证据因此只存在于工作树，Git 侧没有可追溯历史。`AGENTS.md` §Project Learnings
  明确要求提交/推送须由用户消息明示该次提交与推送。
- **请求**：指定①提交分组（e168 备好的 C1 产品运行时 / C2 前端 / C3 测试 / C4 工具 / C5 文档 / C6 台账与证据 /
  C7 配置样例，规模需按现状重算）、②提交信息主题、③是否推送；另需逐项确认被跟踪数据 `knowledge-base/solar_terms.json`
  是否随提交。
- **批准后**：按分组逐批提交，每批提交前跑 `scripts/affected_tests.py` 影响面测试；提交后重算 `release-manifest.json`
  身份并复跑电池（提交会改变身份，T10 残留即此项）。
- **拒绝/暂缓**：维持工作树 dirty，身份清单与载荷绑定继续按「时点快照」语义表述，不宣称可复现。

### B. 付费模型调用的具名授权（R-P08-1 诊断批）

- **现状**：已用 DeepSeek 112 次 / 6.4916082 USD（e136）；诊断批计划已备（10 次：TC002/TC004/TC006/TC014/TC020 ×2，
  Flash + thinking、`max_tokens=393216`，单次最坏预留 0.786432 USD，本批上限 USD 8，累计仍受 USD 50 约束），
  离线彩排与零外呼门均已实测；执行状态仍是**未授权**。
- **请求**：批准或否决本批上限 USD 8。
- **批准后**：按计划执行、逐次记账并落 usage；80% 暂停、双限额、身份漂移即停均已在彩排里验证。
- **拒绝**：R-P08-1 与交付包清单第 6 行的「跨入口发布与复用」保持部分，不补造证据。

### C. 被跟踪数据/知识产物的修改授权（phase8 再冻结 + R-18 章名补丁）

- **现状**：`R-04`（phase8 链 5 项既有失败：`test_blob_sha_matches_head`、`test_regeneration_deterministic`、
  `test_double_run_byte_identical`、`test_reconcile_subtype_passes`、`test_reconcile_full_sections`）与
  `R-05`（`computability_probe.json` 为旧值）都卡在同一件事：要修就得重建/改写被跟踪数据；再冻结候选链状态为
  **PRECHECK_READY（仅预检）/ EXECUTION_NOT_AUTHORIZED**。`R-18`（穷通宝鉴 133/2312 条引文不在所标注章节文件内）
  的章名补丁同理，且 `R-26` 的切章边界偏移与它同源。
- **请求**：①批准再冻结执行（范围：phase8 冻结链重建 + 5 项失败复验）；②批准 R-18 章名补丁改写被跟踪知识数据。
- **批准后**：重建 → 复跑冻结链 → 用 `check_quality_gates_numbers.py` 等门重新核出数字，失败即回滚并如实记录。
- **拒绝**：§11 判据 2/3 维持不满足，R-04/R-05/R-18/R-26 继续 open，交付包清单第 3/5 行维持「部分」。

### D. Q2 的范围裁定（T5 实现缺口 + T4 语料规模）

- **现状**：Q2 合同缺口已修（`q2-eval-contract.md`），但 top1 60/200 不显著；仓库并集 111 位命主 < 200（T4），
  实现侧 I1–I9 缺口是否修并重算未定（T5）。
- **请求**：①Q2 是否接受「规模不可达」为如实缺口（那么 Q2 记为未达标、不再投入）；②若要求达标，是否授权新增语料
  （需预算与合规口径）。
- **批准后**：按选择执行；若选 ①，把 Q2 结论写死在 `quality-gates.md` 与清单第 4 行，不重复消耗。

### E. 最小源码修改授权（三个已知产品缺陷）

> **新增第 4 条（e474，2026-11-20）：R-37 相对路径启动崩溃** —— `api_server.py:397` 的 `StaticFiles(directory="static")` 与 :515-541 页面路由、:523 FileResponse 都按进程工作目录解析；工作目录不在仓库根时 import 期直接崩溃（`RuntimeError: Directory 'static' does not exist`，证据 `evidence/e474-raw/cwd-probe.txt`）。打包桌面端因 `desktop_app.py:44` chdir 到释放目录不受影响，但 CLI/`uvicorn api_server:app` 启动会崩。需授权的最小修改：改基于 `__file__` 解析并补「工作目录不在仓库根仍 200」的断言；执行方未改源码。

三项都已用测试/残留钉住，**改的是产品源码**，按 e438/e443 的先例须先裁定再动：

1. ~~**R-31（P12）**~~ **已按 e458 批准并完成（e459）**：`api_save_feedback` 现按分析所属命盘拒绝跨盘档案
   （409 且不落库、缺 `chart_id` 亦 409、同盘与缺档原行为不变），单元 4 passed + 隔离库真实 HTTP 复核见
   `evidence/e459-raw/r31-flow.txt`；残留 R-31 已结案，F11 仍「部分」只因「回读定位」未证明。
2. ~~**R-28（P03）**~~ **已按 e506 裁定 (a) 完成（e508）**：MCP SSE 只接受明确的本机回环地址（默认 `127.0.0.1`，`localhost` 归一），非回环/通配/任意主机名在监听前 `SystemExit` 拒绝；`tests/test_mcp_host.py` 11 条（含实际监听与拒启）通过，残留已结案。
3. **R-27（P03）**：会话鉴权已在源码与 r128 候选实现（静态 6/6、运行 11/11），仍缺安装器构建/签名/分发，
   属发布动作，需与 F 项（发布身份）一并对齐。
- **请求**：逐项批准/否决；批准哪项就只做哪项的最小改动。
- **拒绝**：对应残留保持 open，F11 继续记「部分」。

### F. 发布身份与 `stream=true` 验收口径

- **现状**：e434 §3 已定「签名待证书、标准版干净机实测已批准待环境、发布身份切换暂缓」，e443 §3 保留该口径。
  另 `stream=true` 的形状门只接受 `stream=False`（e141），真实流式验收方式未定。
- **e497 复核（2026-11-23）**：`scripts/verify_release_manifest.py` 现场 11 failure。磁盘载荷 `dist/XuanJiZi` 构建于 2026-11-17 17:53:49（exe `387544ca16e9…`、263,230,562 B、5,677 文件），清单仍写 r126（`491734fa99c3…`、62,011,457 B、658 文件）。载荷之后被改的运行时文件共 4 个：`api_server.py`（R-31+R-37+R-41）、`data_store.py`（R-39）、`static/js/auth.js`、`static/js/api.js`；另有 R-41 新接线的 `bazi_report_validator.py` 未进清单（模块级 import，PyInstaller 会自动收集，`app.spec` 无需改）。**即当前磁盘载荷不含上述四项修复，重建之前谈发布身份没有意义。**
- **e498 复核（2026-11-23）**：r128 候选把 RAG 训练栈打进了包——`_internal/torch` 378 MB（2,317 文件）、`transformers` 46 MB、`onnxruntime` 35 MB、`sklearn` 13 MB、`matplotlib` 14 MB，ML 栈合计 505,681,480 B 占整棵树 57.8%；`build/r128/app/Analysis-00.toc` 有 9,570 行含 torch。同口径对照 r126：树 172,019,020 B / 658 文件、安装包 89,642,996 B；r128 树 874,495,340 B / 5,677 文件、安装包 372,717,150 B（4.16×）。源码对 ML 栈的引用都是函数级，按静态分析不该被收进来，根因未定位（缺构建 spec 快照）。故 F 项除「切不切身份」外，还要顺带裁定体积口径：接受 372 MB，还是让构建排除训练栈后重建。已登记为 R-48。
- **e499 复核（2026-11-23）**：体积根因已定位，不是源码问题，是**打包清单**问题。`build/r128/app/xref-app.html` 显示链路 `case_retrieval` → `chromadb` → `sentence_transformers` → `transformers` → `torch`；而 `app.spec` 的未提交 diff 里 `hiddenimports` 新增了 `case_retrieval`（为了让 `api_server._import_tool` 能加载它），PyInstaller 会分析模块内**函数体**里的 `import chromadb`，于是把整条 ML 链收进来。包体量对照：torch 0 → 360.9 MB、transformers 0 → 44.0 MB、onnxruntime 0 → 33.7 MB、sklearn 0 → 12.0 MB，合计 450.6 MB 差额全部来自训练栈。另用 `sys.meta_path` 拦截这 5 个包做了运行时证明：`import api_server` 通过、`/api/health` 200、`CaseRetriever().chroma_available=False`（降级不崩）、图表与分析模块均可用 —— 即 (b)「排除训练栈重建」在运行时层面可行。
- **e500 复核（2026-11-23）**：体积不是一个问题，是**两个机制叠加**。①训练栈：`_internal` 里训练栈相关目录合计 472.0 MB，PYZ 里训练栈纯 Python 模块另有 112.0 MB。②重复打包：`EXE-00.toc` 与 `COLLECT-00.toc` 各含 4,874 行 `torch`，因为 `app.spec` 的 `EXE(pyz, a.scripts, a.binaries, a.datas, …)` 缺 `exclude_binaries=True`，同一批二进制既进 exe 又进 `_internal`，exe 从 59.1 MB 涨到 251.0 MB。两处都修好后估算 874,495,340 − 494,916,753 − 201,219,105 ≈ **178 MB**，与 r126 的 172 MB 同量级。所以 (b) 不再意味着「牺牲功能换体积」，而是「把清单改对」。
- **e501 实测（2026-11-23）**：不看清单、直接启动 `dist/XuanJiZi/XuanJiZi.exe`（用户数据与 TEMP 都指到 `.tmp` 下）三次，均起来并返回 `/api/health` 200，耗时 15.1 / 16.1 / 20.8 s；清单里缺的 `VCRUNTIME140*.dll` 没有导致启动失败。代价是每次启动要把 611,264,778 B / 5,676 个文件解包到 TEMP（`_MEI…`）——这与机制 ② 同源：exe 内嵌 `a.binaries`/`a.datas` 就成了自解包归档。所以 r128 载荷是「能跑，但装得大、起得慢、清单还对不上」，三项都指向同一次构建修正。
- **e502 对照（2026-11-23）**：把同一排盘请求分别打给 r128 载荷 exe 与当前源码 `api_server.py`（各自隔离 `BAZI_DB_PATH`/`TEMP`），三个边界样本（含 2020-02-29 闰日、1999-12-31 23:45 临界时辰）返回 JSON 去掉易变键后**逐字段相同**，两次运行一致。结论：载荷的**排盘计算**与源码等价，R-36 的问题集中在清单与启动开销，不在算盘。
- **e509 实测（2026-11-23，按 e506 裁定第 3 条执行一次候选）**：`20261123r129` 已构建（专属 `dist/r129`、`build/r129`，旧件未覆盖）：onedir **659 文件 / 128,499,481 B**（r128 5,677 / 874,495,340）、exe **18,484,968 B**（sha `97a6641f…`，r128 `387544ca…` / 263,230,562）、安装器 **46,730,417 B**（noreg 46,730,426 B；r128 372,717,150）；冷启 TEMP 解包 **0 文件 / 0 B**（r128 611,264,778 B）、`--server-only` 就绪 **1.1 s**（r128 15.1–20.8 s）。载荷冒烟 health/chart/export/离线 SSE/PDF 全通过，SSE 正文已是新的「计数占比 12.5%」。**同时发现 R-51**：打包版 `/api/kb/search` 500，r128 亦复现，已登记为交付阻断并在 `docs/user/known-limitations.md` §4.4 披露。候选未签名、未切 `release-manifest.json`、未发布。
- **e510 实测（2026-11-24，R-51 修复后重建候选）**：`20261124r130`：onedir **659 文件 / 128,501,723 B**、exe **18,485,546 B**（sha `ff4d73b1…`）、安装器 **46,730,298 B**（noreg 46,730,297 B），r128 载荷与 r129 候选每字节未动。载荷探针：`/api/kb/search?q=正官` **200 count=5**、离线 SSE 的 `degraded` 由「知识检索失败」变为**空**、health 2.5 s、冷启 TEMP 解包 0 文件 0 B、chart/export/PDF 全 200（PDF 227,160 B）。
- **e511 实测（2026-11-24，标准安装器）**：`XuanJiZi-Setup-0.1.0-20261124r130.exe` 静默安装（`/VERYSILENT /DIR=<仓库内可写目录>`）退出码 **4**，日志里 `Successfully installed the file.` 出现 **660** 次（载荷全部写出成功），失败集中在两处每用户集成：开始菜单目录 `AppData\Roaming\Microsoft\Windows\Start Menu\Programs\玄机子` 与 `HKCU\…\Uninstall\{8F3D2A1B-…}_is1`，均为「错误 5：拒绝访问」；安装器按回滚清空了目标目录。故 R-P11-6 的失败点不是载荷写入，而是外壳集成与注册表。
- **e512 实测（2026-11-24，noreg 变体）**：同一候选的 `-noreg` 变体装到仓库内目录 → 退出码 **0**、**661 文件 / 133,132,476 B**、用时 4.8 s；安装后 `XuanJiZi.exe` 的 sha256 `ff4d73b1…` 与 `manifest-20261124r130-noreg.json` 一致（证明安装器里的载荷身份可核对）。日志里仍出现 2 条「错误 5」（仅开始菜单目录），未阻断安装。
- **e512 实测（安装后启动）**：从安装目录双击启动仍失败在 `RuntimeError: Failed to resolve Python.Runtime.Loader.Initialize …pythonnet\runtime\Python.Runtime.dll`；REST 只在 GUI 初始化窗口内短暂可用（1.0 / 3.0 / 5.6 s 出现健康，另一次 180 s 内未就绪），9.6 s 起不可达，进程 33.6 s 以退出码 1 结束。加 `--server-only` 则 health 1.0 s、`/api/kb/search?q=正官` 200（7 条）、`/api/chart` 200。
- **e513 实测（2026-11-24，安装后产物自证）**：同一个已安装目录（`.tmp/m2-noreg/installdir`）以 `--server-only` 起服务后，`POST /api/analyze/pdf` 在 **2.0 / 4.0 s** 内出报告：**223,302 B、8 页、4 张图、2 个内嵌字体**，冷启动 TEMP 解包 **0 文件 / 0 B**；离线聊天流原始字节 **967 B**、事件 `tool → reply×3 → done`（无 error 事件），降级正文为「日主壬水，日主所属五行的计数占比 **12.5%**（水 1 / 五行计数合计 8）」，**不含**旺衰断语、不含旧错句「四合出深度报告」——即 R-50 的修复已进入冻结产物，而不只是在源码树里。
- **e514 实测（2026-11-24，安装器卸载回路）**：对 noreg 变体做「静默安装 → 静默卸载」完整回路：安装 rc=0 / 4.6 s /
  661 文件 / 133,134,034 B（含 `unins000.exe`+`unins000.dat`），卸载 rc=0 / 0.5 s、安装目录整体删除；
  `%LOCALAPPDATA%\XuanJiZi` 的 815 文件 / 73,415,926 B 与 `bazi_data.db` sha256 `edde5ef606d8d0b2…`
  在安装前后、卸载前后三次采样完全一致——「卸载不删用户资料」第一次有了可复算回执。
  另发现 e512 那次安装目录里的两个卸载器文件后来消失（同一构建全新安装会生成），原因未定位，已登记 R-52。
- **请求**：①正式发布身份是否从 r126 切到 r128（r128 候选已通过静态/运行核对）；②签名证书与发布主体何时给；
  ③`stream=true` 采用哪种验收形状（或明确暂不验收）。


### G. 62 条「既不文档化、也不在快速启动流」的路由如何处置 —— **已裁 (d)，首批 3 条已落地（e466）**

- **现状**：`api-route-inventory.md`（e462，门每次重算）显示 `api_server.py` 81 条路由中
  `documented 9 / exercised 10 / gap 62`。`gap` 指既没写进 `docs/user/*.md`、也不在
  `verify_quickstart_flow.EXERCISED` 里——**当前没有任何一层证明这些路由可用**。它们混着三类：
  ①面向用户的业务接口（`/api/charts/*` 的档案/事件/报告/可视化、`/api/archives/*`、`/api/clients/*`）；
  ②诊断与管理接口（`/api/metrics`、`/api/requests`、`/api/jobs/*`、`/api/admin/*`、`/api/kb/*`）；
  ③早期兼容入口（`/api/analyze`、`/api/analyze/pdf`、`/card`、`/test`、`/tools`）。
- **请求**：选一种口径——(a) 只把①类补进用户文档并扩进快速启动流（估算 40 条左右，工作量最大）；
  (b) 只把①类补进文档，不进流（文档覆盖优先）；(c) 全部 62 条正式承认为「内部/兼容接口」，
  在 `known-limitations.md` 写明不承诺文档与验收——此时清单 `gap` 桶改名 `internal`，门同步；
  (d) 指定一个具体子集，逐条给结论。
- **批准后**：按选择改清单状态语义、补文档/扩 `EXERCISED`、重跑门与电池；清单数字随之变化，不预设目标值。
- **拒绝/暂缓**：清单维持现状（62 条 gap），请求文件与清单继续如实登记；不因此把任何一项写成已验收。
- **裁定与执行（e466 §4，2026-11-20）**：裁定选 **(d)**，并指定首批仅三条读回路由——`GET /api/archives/{archive_id}`、`GET /api/charts/{chart_id}/versions`、`GET /api/charts/{chart_id}/versions/{version}`。三条已用隔离库 + 真实用户路径验证（v1→v2 版本身份、旧版逐字节不变、档案归属与缺档 404），补进 `docs/user/data-and-privacy.md` 与路由清单；清单现为 `documented 12 / exercised 11 / gap 58`。**其余 58 条 gap 保持原状**，不得整批归为内部接口或整批纳入首版承诺；管理与兼容入口（②③类）待单独给用途，本批不移除任何路由。

### 2B. r156 之后新出现的授权缺口（2026-11-21 追加，Round 199）

§2 的 A–G 七项写于 2026-11-19。此后 e474–e492 又发现 7 项、e506 再补 1 项，都是同样「执行方不得自签」的缺口，它们**没有**进过 §2 的清单，
现补在这里；判定仍由用户/独立方给出，执行方不代填。

| 项 | 现状（可复算） | 需要什么裁定 | 批准后执行方会做什么 |
|---|---|---|---|
| **R-37** | `api_server.py:397` 的 `StaticFiles(directory=...)` 与页面模板用进程工作目录相对路径；非仓库根启动时 import 期即抛 `RuntimeError: Directory 'static' does not exist`（证据 `evidence/e474-raw/cwd-probe.txt`） | E 类最小源码修改 | 改为 `Path(__file__).resolve().parent` 派生路径，并加一条「工作目录不在仓库根时仍能 import 并返回 200」的测试 |
| **R-39** | `data_store.restore_from` 覆盖写入不是原子的：中途失败后当前库停在部分覆盖状态（`tests/test_backup_restore.py` 里是 strict xfail） | E 类最小源码修改 | 改为先写临时文件再 `os.replace` 原子换入，摘掉 strict xfail 转正例 |
| **R-40** | `playwright` 写在生产依赖 `requirements.txt` 里，且注释对用途描述不实 | 依赖清单裁定（影响 M2 安装内容） | 移入 `requirements-dev.txt`（或写明运行时调用点），更正注释，`check_requirements_contract.py` 的 `TOOLING_ALLOWED` 同步 |
| **R-41** | chat 流的两条接线义务（八字校验警告、RAG 相似案例注入）只存在于被 `pytest.skip` 的测试里 | E 类：二选一 | ①接线并摘掉 skip；或②具名裁定「不在首版范围」，从测试里删并记录裁定 |
| **R-42** | 重解析点守卫三条：e495 实测 junction 两条已通过，仅 `test_resolved_outside_tests_rejected`（`os.symlink`）因令牌不持有 `SeCreateSymbolicLinkPrivilege` 且开发者模式未开启而跳过；「需管理员」系旧说法，已订正 | 三选一：(a) 开启开发者模式；(b) 授予该特权后重跑；(c) 批准把该用例改用 junction 等价写法 | 在选定环境或改写方式后重跑并留证，然后翻 resolved |
| **R-46** | `ruff check .` 在当前交付树上红：51 条错误**全部**落在 `docs/acceptance/**/codex-review-*/` 评审副本，产品源码 0 条（`check_ci_lint_scope.py` 现场 `errors=51 review=51 product=0`） | lint 扫描面裁定 | 在 `ruff.toml` 的 `extend-exclude` 排除证据目录（或把那些副本移出扫描面），使提交后 CI 的 Lint 步骤不再红 |
| **R-47** | `tests/test_consistency.py` 的「格局一致性 ≥90%」只有 `run()` 入口、pytest 收集 0 节点，且每次运行改写被跟踪的 `tests/consistency_report.json` | 「报告脚本口径」二选一（与 R-45 同一层问题） | ①新增 pytest 断言（跑 `validate_consistency` 断言 ≥90，报告改写改显式参数或写未跟踪路径）；或②按具名裁定降级为人工报告脚本，并从 `ZERO_NODE_DECLARED` 声明表移除 |
| **R-51** | 打包版 `/api/kb/search` 一律 500，r128 与 r129 候选都复现：冻结版把 `bazi_kb` 模块的 `KB_DIR` 解析成 `_internal`，而数据文件在 `_internal/knowledge-base/bazi_kb.db`，于是打开新建空库、查询报 `no such table`（证据 `evidence/e509-raw/payload-r129-verify.txt`） | E 类最小源码修改（1 行路径解析，或 `app.spec` 把 db 也放到 `_internal` 根） | 修完重建候选并复跑载荷探针，确认 `/api/kb/search` 返回 200 与非空结果后翻 resolved |
| **18 条无 `phase` 残留** | `p01-p12-completion-matrix.md` 未归小节实际 20 条 open 残留没有 `phase` 字段：R-04、R-05、R-15、R-17、R-18、R-20、R-21、R-26、R-27、R-28、R-30、R-P06-7、R-P08-1、R-P09-1、R-P10-2、R-P11-1、R-P11-4、R-44、R-45、R-47 | 授权补 `phase` 字段 | 按裁定逐条补 `phase`，重算阶段矩阵的「关联未验收残留」列；这会改变判据 2/3 的说法，故不自改 |
| **R-56** | `POST /api/charts/save` 的部分载荷会静默清空命盘：`SaveChartRequest` 把 `name`/`birth_info`/`chart_data` 默认成 `""`/`{}`/`{}`，只发 `chart_id` 时服务端 200 并把内容写成空、版本推进到新版（重启读回仍是空；旧版只能从 `/versions/{n}` 手工取回）。e522 实测见 `evidence/e522-raw/m1-and-save-findings.txt` | E 类最小源码修改（三选一） | ①未提供字段保留既有值；②缺关键字段返回 422 且不推进版本；③请求模型上强制整份替换。落地后补断言「只发 chart_id 不改变既有内容且不推进版本」 | **（2026-11-26 已授权，e543 已按①实施：部分更新语义 + 新建无数据 422；见 runbook §168）**
| **R-50** | `api_server.py:3268` 的 `_generate_fallback` 用中文键（`金/木/水/火/土`）读 `wuxing_stats`，而 `bazi_calculator.calculate_wuxing_stats` 产的是 pinyin 键（`jin/mu/shui/huo/tu`）→ 五项全 0、`or 1` 把 total 兜成 1 → 任何命盘都印「身弱（日主占比0%）」；e507 复现后确认它出现在**任何**上游模型错误事件里（模拟 503 同样触发，不限「没配 key」），同一字符串末尾还有「以获取四合出深度报告」错句（证据 `evidence/e506-raw/wuxing-key-mismatch.txt`） | E 类最小源码修改（改 1–2 行键名，或两种键都认） | 让 `_generate_fallback` 与 `auto_analyzer.py:51`／`api_server.py:979` 的口径一致，并加一条断言「降级文案里的占比等于 日主五行计数 / 五行合计」 | 已按 e506 裁定 (b) 执行，见 e508。
| **R-95** | 空 `four_pillars`（`chart_data` 只有 `{"four_pillars": {}, "test_field": …}`）的命盘会让前端渲染崩溃：`static/js/render-bazi.js:6` 的守卫只判 `!chart || !chart.four_pillars`，空对象通过后 `:23-24` 读 `p.cang_gan` 抛 `TypeError: Cannot read properties of undefined (reading 'cang_gan')`；`static/app.js:814-830` 的 `initApp` 同样只判存在性并自动选中首张命盘。e704 在 r136 载荷上实测命中（证据 `evidence/e704-raw/pw-index-polluted.png`），触发数据来自 R-96 写进真实用户库的空记录 | 前端渲染口径裁定：①给空/缺字段命盘渲染「数据不完整，请重新排盘」占位（推荐）；或②判定为脏数据、只在保存入口校验，不动渲染层 | 按裁定改渲染守卫，并补一条「空 `four_pillars` 不抛错」的前端回归用例 |

补充说明：

- 这 8 项＋相位归属都**不影响** §1 的机械现状数字，也不改变整体 `NOT_ACCEPTED`；它们只决定「哪些残留能被合法关闭」。
- R-46 与 R-47 都是**新增的待裁口径**，不是已批准项：截至本轮，`ruff.toml` 未改、`tests/test_consistency.py` 未改、
  其在电池里分别以 `known-fail:R-46` 与 `ZERO_NODE_DECLARED` 声明的方式被显式登记，而不是被悄悄放过。
- 若用户希望一次只批一部分，可按上表逐行回答「批准/拒绝」；每项批准后先写裁定文件再动手，并在 `decisions.md` 与
  `status.md` 登记轮次编号。

### 2C. 桌面端窗口在本机起不来（2026-11-23 追加，Round 209）

| 项 | 现状（可复算） | 需要什么裁定 | 批准后执行方会做什么 |
|---|---|---|---|
| 桌面端启动 | `python desktop_app.py` 与 `dist/XuanJiZi/XuanJiZi.exe` 都在 `webview.start()` 处失败：`RuntimeError: Failed to resolve Python.Runtime.Loader.Initialize from …pythonnet/runtime/Python.Runtime.dll`；直接 `python -c "import clr"` 也失败；pythonnet 3.1.0 / clr-loader 0.3.1 / .NET Framework Release 0x80ff4（4.8）/ 无 `dotnet` CLI；站点包与载荷里的 `Python.Runtime.dll` 同为 445,952 B | 三选一：(a) 授权做 pythonnet↔.NET 绑定诊断与依赖修复后重测；(b) 授权更换桌面后端并重测；(c) 明确桌面端不作为本次交付入口 | (a) 逐层缩小到 CLR 加载/依赖解析并留 `import clr` 通过证据；(b) 换后端后重跑桌面冒烟；(c) 改范围文件与 M1/M2 验收口径 |
| 连锁事实 | 用载荷跑同一套 documented quickstart 流程时前 11 步全过（含 Bearer 鉴权、手工/下载备份、恢复、客户端关联与解绑），第 12 步超时——因为窗口初始化失败让整个进程退出，REST 也随之消失 | 无需裁定 | 已作为「GUI 失败会带走 REST」的现状写进 R-49 |

补充两点：①这条从未出现在任何清单里——本轮之前 grep 整个验收目录，`pythonnet`/`webview` 零命中，P11 的「桌面端 implemented」从未被启动验证过；②它不是载荷特有的，源码同样失败，所以修 R-36/R-48 的打包问题不会让它好。

但要说得更准：本执行环境的 shell 没有交互式桌面会话，而 `python -c "import clr"` 也失败，因此现在还**不能**区分「只是会话/前置条件问题」与「依赖或打包真的坏了」——后续 e517 已定位为 G: 卷被判远程程序集（同一字节复制到 C: 卷 `LOADFROM_OK`），e618 已把该结论与规避写进 §4.3；已登记为 R-49，并在 `docs/user/known-limitations.md` §4.3 告知用户「本版没有窗口启动记录」。

### 2D. 此前漏列、实际也需要裁定的 5 条 open 残留（2026-11-25 追加，Round 226）

「每条 open 残留都得在这里露面」现在由 `scripts/check_adjudication_request_facts.py` 机械核：漏一条即 FAIL。
本轮补上这 5 条——它们一直 open，但从未出现在任何一版请求里，裁定方读不到就不会有结论。

| 项 | 现状（可复算） | 需要什么裁定 | 批准后执行方会做什么 |
|---|---|---|---|
| **R-P07-2** 校验词表未经样本校准 | 111 份真实输出重放的硬矛盾已降到 0（e256），但「哪些是误拒」没有人工真值，阈值仍是无标注拍的 | 资源/流程：允许在 M3 真实试用里收集模型输出并标注误拒/漏拒，或指定标注人 | 在 M3 里取样标注、按统计结果调阈值，出误拒/漏拒曲线后翻 resolved |
| **R-32** 重建的 8 个用例待独立复核 | `tests/test_verify_quickstart_flow.py` 8 个既有用例被误删后按 `nodeids` 重建，复核表 `r32-reconstructed-tests-review.md` 已就位，当前 24 passed | 独立审核逐条确认重建版断言强度（与 §3 最后一行同源） | 审核给逐条结论后据实修订或关闭；此后改该文件一律先 `git add -N` |
| **R-73** 恢复换入前的 `-wal` 删除会抛 `PermissionError` | `restore_from` 在 `os.replace` 前删 `-wal/-shm` 只吞 `FileNotFoundError`；进程内仍有活动库连接时（现场由 `scripts/verify_quickstart_flow.py:102`/`:115` 的 `with sqlite3.connect` 只提交不关闭触发）抛 `WinError 32`，恢复在换入前中断、staging 残留（证据 `evidence/e608-raw/wal-lock-repro.txt`） | E 类最小源码修改：两处连接改显式 `close`，`restore_from` 加有界重试（超时清理 staging 后 `raise`）；或裁定为已知限制并写进用户文档 | A 侧已落（e613：验证脚本两处连接改显式 `close`，单文件冷启动 25 passed）；剩 B 侧 `data_store.py` 有界重试待授权，改完复跑单文件冷启动稳定 25 passed 再翻 resolved；草案见 `proposals/r73-restore-wal-and-flow-conn-leak.md` |
| **R-33** 快照发布竞争 | 修法已在 e460 落地（有界重试、耗尽保留现场）；`clear_when` 要「连续 3 次全量 0 失败」，现有 2 次记录 | 解冻全量套件（e465 裁定「全量暂停及 e323 保持」未撤） | 解冻后连跑 3 次全量，`tests/test_fetch_sanming_chapters.py` 0 失败即翻 resolved，同时更新全量基线 |
| **R-35** 28 份补登记证据 | 这些证据是事后补登记，内容未复核 | 独立审核接受「以补登记为锚、不回溯复核历史内容」 | 接受后翻 resolved，并在 `limitation-disclosure.md` 写明该边界 |
| **R-43** 五条路由断言的冻结数据 | 断言需要 `ROUTED_WITHOUT_TARGETS` 与带 `target_years` 的 `ROUTED_WITH_TARGETS` 两类案例，现有冻结数据只覆盖一类 | C 类授权（改被跟踪数据）补冻结数据；或批准改断言口径使其不依赖该状态 | 补数据后重跑留证；或按新口径改断言并留证，两条路都不自签 |

### 2E. R-58：`tests/case_db.json` 与当前引擎的漂移（2026-11-25 追加，Round 233）

| 项 | 现状（可复算） | 需要什么裁定 | 批准后执行方会做什么 |
|---|---|---|---|
| **R-58** 受跟踪用例库与引擎不一致 | 按 `tests/build_case_db.py:18-36` 同路径只读复算 4128 条：起运年龄 3610/3879 行不符（SYS0000：库 5.0 → 引擎 7.8），子时换日 70 行、月柱 31 行、年柱 8 行、大运方向 8 行；另 249 行缺 `day_master_wuxing`/`day_master_yinyang`/`dayun_start_age`。证据 `evidence/e528-raw/` | 是否授权重建该数据文件（受 AGENTS.md §4 与 `scripts/check_protected_data.py:30` 保护），或只在文件内标注快照日期与「不保证与当前引擎一致」 | 授权重建：按现行引擎重生成并重跑 `check_protected_data`、Q2 清单相关测试；只授权标注：加快照说明并说明哪些字段可能过期；两者都不做则维持现状并继续禁止把它当现行结果引用 |

### 2F. R-59：中文地名的英文拼写会静默降级（2026-11-25 追加，Round 234）

| 项 | 现状（可复算） | 需要什么裁定 | 批准后执行方会做什么 |
|---|---|---|---|
| **R-59** 同一城市不同写法算出不同的盘 | `bazi_calculator.py:1814` 只用中文名子串匹配 `PROVINCE_LONGITUDES`；`Beijing`/`beiJing` 未收录 → `(None, country_fallback, +8)` → 走 120°E 子午线只加均时差。实测同一出生（1951-04-05 23:00 男）：`北京` → 辛卯壬辰乙亥丁亥（−12 分），`Beijing` → 辛卯壬辰丙子戊子（+2 分）；`Shanghai` 解析不到 → 0 分。`true_solar_info.location_matched` 对 `Beijing` 仍报 True。证据 `evidence/e529-raw/location-spelling-divergence.txt` | 是否按 **E 类最小源码修改**处理：①补常用英文/拼音别名指向同一经度；②`location_matched` 只在地点名真正命中时为 True（未命中时报 False 并沿用兜底） | 授权后改 `_find_location_info`/`calculate_true_solar_time` 两处并补测试：三个写法对同一出生出同一张盘、未命中时 `location_matched=False`；不授权则维持现状并在用户文档标注「地名请用中文，英文会按 120°E 兜底」 |

**默认值事实（Round 235 / e530 补充）**：`api_server.py:417` 与 `:675`、`mcp_server.py:97`/`:157`/`:178` 的默认地点都是 `"Beijing"`，即省略地名的 REST/MCP 调用走的是 `country_fallback`（120°E + 均时差）而不是中文城市名的经度校正；全库扫描 4128 行，两种写法差 18 个日柱（连带日主）与 93 个时柱，`location_matched` 对 `Beijing` 4128/4128 仍报 `True`。桌面页 `templates/test_minimal.html:28` 固定发 `北京`，故 GUI 不受影响——受影响的正是直接调 REST/MCP 的调用方。

**e544 实施回执（2026-11-26，Round 249；已按裁定实施）**：`bazi_calculator.py` 新增 48 条英文/拼音 → 中文城市别名（按 ASCII 词边界匹配）与 `LOCATION_NOT_PROVIDED` 哨兵；回执新增 `location_input / location_status / location_source / location_canonical / longitude / tz_offset / precision_note`，`location_matched` 改为只在拿到城市经度时为真；`api_server.py` 与 `mcp_server.py` 的 `location` 默认值由 `"Beijing"` 改为 `None`（不传 = 未提供，不再冒充北京）。源码实测：`北京` 与 `Beijing` 四柱相同（1951-04-05 23:00 男 = 辛卯 壬辰 乙亥 丁亥）；未提供 → `not_provided`、adj 仍 +2；`Atlantis` → `unrecognized`、0 分钟。新增 `tests/test_location_aliases.py` 18 条、相关回归 154 passed。安装版 r130 仍是旧契约，等新构建后复验。

**载荷事实（Round 236 / e531 补充）**：同一张盘省略 location 与传 `Beijing` 的结果四次全等，与传 `北京` 在两盘上翻柱；两次回执的 `method` 都是 `longitude_correction`、`location_matched` 都是 `true`，且响应**没有经度字段**——调用方无法从回执判断走了哪条经度。证据 `evidence/e531-raw/`。

### 2P. R-81：载荷新鲜度门只看 12 个硬编码文件（2026-12-02 追加，Round 360）

`installer/build_installer.py:34` 的 `RUNTIME_SOURCES` 是 12 个顶层文件，`knowledge-base/*.py`（规则供给、分类别名归一）不在其中。r131 构建于 2026-11-28T15:06:12，`knowledge-base/bazi_kb.py` 当日 16:52:54 才更新，检查仍报 `freshness_ok: true`——于是带着旧分类表发布（e623 的症状由此而来）。另：`freshness_ok` 是写死在 manifest 里的布尔值，源码一变就过期；当前树按同一函数现场重算已报「载荷早于运行时源码」。

选项：

- **A（建议）**：文件集合改为派生（source-identity / import 闭包，覆盖 `knowledge-base/*.py`），并在交付校验里现场重算；
- B：手动把 `knowledge-base/*.py` 加进 `RUNTIME_SOURCES`（成本低，但下次加目录仍会漏）；
- C：不改检查，改在交付说明里声明「新鲜度以重建时 manifest 为准」（保留假绿风险）。

### 2I. R-74：验证体系与部分运行时模块未入库（2026-12-01 追加，Round 329/330）

| 事项 | 现场 | 需要你裁定 | 两个方向的后果 |
|---|---|---|---|
| **R-74** 提交树里没有验证体系，也没有本版的 6 个运行时根模块 | 未跟踪 1575 条 / 已跟踪修改 71 条；跑通 §28 + 电池需 129 个文件，其中 114 个未跟踪（`scripts/` 63、`tests/` 45、根目录 6）；`api_server.py:53-56,60` import 的 `analysis_conditions`、`analysis_validator`、`rule_registry`、`archive_contract`、`user_data` 在 HEAD 中不存在，HEAD 的 `api_server.py` 也没有这些 import（证据 `evidence/e625-raw/`、`evidence/e626-raw/closure.json`） | **A. 入库范围与分批**：把验证体系与运行时模块按主题分批提交（需明确哪些根目录探针/产物排除），并在干净克隆里复跑 §28 与电池；**B. 或裁定「本交付的源码身份 = 工作树快照」**，随交付包给出工作树打包件与哈希清单，不再要求从提交复现 | A 的代价：一次大批量提交（`scripts/`、`tests/` 主体 + 6 个根模块），提交信息需按主题拆分；收益：独立审核方可按提交复核，CI 才有意义。B 的代价：goal §11 第 2 项只能交工作树快照，独立审核若坚持按 HEAD 复核会打回；收益：不动提交历史，交付即可推进 |

### 2G. R-60：卸载残留与重复卸载的退出码（2026-11-25 追加，Round 237）

| 项 | 现状（可复算） | 需要什么裁定 | 批准后执行方会做什么 |
|---|---|---|---|
| **R-60** 卸载不清空目录、重复卸载 rc=1 | 安装器 rc=0；卸载 rc=0 但目录剩 `unins000.exe` 4,465,142 B；再跑一次卸载 rc=1 且文件仍在；卸载后重装 rc=0。证据 `evidence/e532-raw/reinstall-diff.txt` | 是否按 **E 类最小源码修改**处理（安装器侧延迟删除残留 / 把该残留写进用户文档并接受），或判为环境噪声不修 | 修：改 `installer/xuanjizi.iss` 的卸载收尾并补一条「卸载后目录无残留」的检查；不修：在用户文档写明残留文件与「第二次卸载返回 1 属正常」 |

### 2N. R-79：未跟踪工作树 7.11 GB 运行产物（2026-12-02 追加，Round 353）

`git ls-files --others --exclude-standard` 当前列出 **66,689 个文件 / 7.11 GB**：`evidence/` 6.12 GB（其中 `evidence/candidate-runtime` 5.9 GB，`candidate-scratch/{temp,localappdata,run-*}` 是 PyInstaller 解包残留，含 10 份各 305 MB 的 `torch_cpu.dll`）、`docs/` 0.63 GB、`.tmp-inst/` 0.17 GB；>1MB 文件 401 个。`.gitignore` 目前只忽略 `.tmp/`。

三个选项：

- **A（建议）**：为运行产物补忽略规则（`evidence/candidate-runtime/candidate-scratch/`、临时 run 目录、`*.log` 类产物）并清理 scratch 副本，只保留 `summary.json`/`manifest` 级证据；
- B：保留现状，但把「提交时必须排除的路径」写进入库流程，并在 R-74 的提交清单里显式列出；
- C：把 `evidence/` 整体迁出仓库（改放外部存档），仓库只留索引与哈希。

选 A 的代价是一次性目录清理与一条 `.gitignore` 变更；选 B 的风险是任何人（或任何工具）一次 `git add -A` 就会把 7 GB 二进制推进历史。

### 2Q. R-82：验证测试的子进程编码契约（2026-12-02 追加，Round 369）

- 现状：`tests/test_classic_supply_wiring.py` 用 `subprocess.run(..., text=True, encoding="utf-8", errors="replace")` 读子进程 stdout，但子进程未设 `PYTHONIOENCODING`，在本机（cp936）写出 cp936 字节；按 utf-8 解即得替换字符，两条断言必红。
- 实测（e665）：仓库惯例（不设 PYTHONIOENCODING）下该文件 2 failed / 21 passed；设 `PYTHONIOENCODING=utf-8` 后 23 passed；全量由 4 failed 变 6 failed，差别全在这两条。
- A（建议）：测试内给子进程 `env["PYTHONIOENCODING"]="utf-8"`（或 `PYTHONUTF8=1`）；B：只在外层统一设（与 AGENTS §14 的既有教训相反，会掩盖差异）；C：不动测试，写进已知限制。

### 2O. R-80：Docker 部署路径未验证且静态不一致（2026-12-02 追加，Round 355）

本机没有 docker，Docker 路径（`Dockerfile` + `docker-compose.yml`，AGENTS.md 列为部署方式之一）从未在交付流程里跑过。静态核查发现两处：

1. **构建上下文约 23 GB**：`.dockerignore` 排除了 `dist/`、`build/`、`.git/`、`tests/`，但没有排除 `.venv`（1.39 GB）、`evidence`（6.14 GB）、`.tmp`（14.82 GB）、`docs`（0.68 GB）、`.tmp-inst`（0.17 GB）。
2. **数据卷路径与实际库路径不一致**：compose 把 `bazi_data` 挂到 `/app/data/charts`，而 `user_data.py:30-34` 在非 Windows 下把库写到程序目录（容器里即 `/app/bazi_data.db`），`data_store.py:23` 又没设 `BAZI_DB_PATH` → 重建容器即丢库。

选项：

- **A（建议）**：补 `.dockerignore`（加 `.venv`、`evidence`、`.tmp`、`.tmp-inst`、`docs`），并把 compose 的 `BAZI_DB_PATH` 指到卷内（`/app/data/charts/bazi_data.db`）或在 Dockerfile 里设置；
- B：从交付说明里删掉 docker 部署方式，只保留 Windows 安装包；
- C：保持现状并标注「未验证」。

选 A 的代价是一台装了 docker 的环境做一次构建与持久化验证；选 B 会缩小交付形态；选 C 等于把一条没验证过的路径写进文档。

### 2H. R-61：PDF 任务被中断后无痕迹（2026-11-26 追加，Round 240）

| 项 | 现状（可复算） | 需要什么裁定 | 批准后执行方会做什么 |
|---|---|---|---|
| **R-61** 中断的 PDF 任务只回 404，TEMP 留 0 字节孤儿 | 生成中 `taskkill`：重启后 `/api/jobs/{id}` 与 `/download` 均 404；`/export` 的 `reports` 为空（无脏行）；重跑 `done`、223,302 B；TEMP 留 1 个 0 字节文件。证据 `evidence/e535-raw/pdf-crash.txt` | 是否按 **E 类最小源码修改**做「启动清扫遗留临时文件 + 中断任务显式标记 interrupted」，或明确接受现状并写入用户文档已知限制 | 修：启动时清理 `report_*`/临时残留、把崩溃前的任务记为 interrupted；不修：在用户文档写明「重启后中断任务显示不存在，需重新生成」 |

### 2I. R-62：用户数据目录不可写时静默退出（2026-11-26 追加，Round 243）

| 项 | 现状（可复算） | 需要什么裁定 | 批准后执行方会做什么 |
|---|---|---|---|
| **R-62** 目录不可写 → 窗口不出现、无提示 | `icacls <LOCALAPPDATA>\XuanJiZi /deny <user>:(W)` 后起 r130：60 s 内 `/api/health` 从未 200、退出码 1、用户目录零文件；日志只有 5 行栈（`desktop_app.py:34` → `user_data.py:65` → `PermissionError: [WinError 5]`）。窗口版 exe 无控制台，traceback 流入被丢弃的流。证据 `evidence/e538-raw/` | 是否按 **E 类最小源码修改**处理：在冻结入口捕获资源释放/建库失败，弹出可操作提示（含不可写目录路径）或在可写位置落错误日志 | 授权后改 `desktop_app.py` 冻结分支与 `user_data.py` 的失败路径，只影响失败路径行为；补一条单测覆盖「目录不可写时给出提示」 |

### 2J. R-63：模型失败时机器可读回执不标降级（2026-11-26 追加，Round 245）

| 项 | 现状（可复算） | 需要什么裁定 | 批准后执行方会做什么 |
|---|---|---|---|
| **R-63** 模型不可达时 `done.degraded` 为空 | base URL 指向 `127.0.0.1:9` 后：聊天流 200、5.25 s，正文有「连接错误 / AI 服务暂不可用 / 本地分析」；`done` 里 `degraded: ""`，而知识库失败路径写「知识检索失败」（`api_server.py:3241-3253`）。证据 `evidence/e540-raw/chat-transcript.txt` | 是否按 **E 类最小源码修改**：在模型异常分支把原因写进 `_degraded` | 授权后补写 `_degraded`（如「模型服务不可达」），加断言「不可达时 degraded 非空」，只影响该失败路径 |

### 2K. R-64：缺少 gender 时静默按 male 出盘（2026-11-26 追加，Round 246；已授权，e543 已实施，见 runbook §168）

| 项 | 现状（可复算） | 需要什么裁定 | 批准后执行方会做什么 |
|---|---|---|---|
| **R-64** 缺 `gender` 字段 → 200 且按 male 计算 | 同一出生 1990-05-17 09:00：显式 male 与缺 gender 都得 `chart_id 2213ef7ee2e9`（大运**顺排**），female 为 `f8663fa73af2`（**逆排**）。证据 `evidence/e541-raw/gender-default.txt` | 是否按 **E 类最小源码修改**：把 `BirthInfo.gender` 改为必填（缺则 422），或在响应中回显最终采用的 gender 并标注「未提供、按 male」 | 授权后改模型字段与回显，补一条「缺 gender 不应默默与 male 同盘」的测试；不授权则在用户文档写明「必须显式传 gender」 |


**e543 实施回执（2026-11-26，Round 248）**：`ChartBirthInfo.gender` 改为必填（`^(male|female)$`），缺/空/`Male`/`x` 在 `/api/chart` 与 `/api/chart/candidates` 均 422；`/api/solar-time` 仍可省略。源码实测显式 male = `3db6298a23db`（顺排）、female = `cc297ca0d60f`（逆排）。同类修复：R-56 改为部分更新语义，只传 `chart_id` 时内容 8,803 B 逐字节不变、版本不推进。安装版 r130 仍是旧契约，等新构建后在实机回执复验。

### 2L. R-65（已按 2026-11-27 裁定落地，见 e552）

R-59 按裁定量把 `true_solar_info` 从 2 个字段扩到 9 个（新增 `original_time`、`method`、`longitude`、
`timezone`、`location_source`、`location_matched`、`location_precision` 等），
`tests/fixtures/e2e_snapshots/*.json` 仍是旧形状，`tests/test_bazi_calculator_e2e.py::test_e2e_snapshot`
5 条全部失败（e549 全量：male_1993 / female_1988 / solar_my / zi_hour / female_2000）。
这些是受保护金标准快照（AGENTS §4），执行方没有自行重生成，也没有为了过测而回退字段。

需要裁定（二选一）：

- **(a) 允许重生成这 5 份快照**：须同时说明「改的是回执形状、不是期望的排盘结果」，并在
  `protected-data-declarations.md` 登记一条指向 R-65 的声明（该门要求声明指向仍 open 的残留）。
- **(b) 要求源码双写旧字段**：`correction` 与 `method` 并存、新字段只增不改，执行方再改一次，
  快照不动。
### 2M. R-66：phase8 冻结清单把输入源库按 raw_bytes 钉死

- 现状：`docs/phase8/marriage-capability/phase8_freeze_manifest.json` 与 `provenance.json` 记 `knowledge-base/bazi_kb.db` = `115bace4efa66fd82455dc4e8c79610d7f6c751585e47769583caaf1ab7fb83e`（冻结提交 `0f74de27`，2026-08-13）；磁盘为 `3bed354c0bf9b67c9ddf7a1d8b0a1d8037a6cb2a97f10f3a4f8b3feb24d968d6`（757,760 B，mtime 2026-10-21T18:13）。磁盘源库 15 表 / 4,719 行，冻结快照 12 表 / 4,624 行，冻结后新增 `wuyun_liuqi`(22) / `yangzhai`(10) / `ziwei_patterns`(60)。
- 需要什么裁定：三选一——(a) 该条改内容哈希（表名+行内容 canonical 的 sha256）；(b) 源库移出冻结清单，只钉 `kb_snapshot.db`；(c) 按现状重新冻结并登记「源库 2026-10 扩充 3 表」。
- 批准后做什么：按选项改清单与 `provenance.json`，跑 `tests/test_phase8_marriage_capability.py` 期望 84 passed，并把该次运行记入证据；不改动 `tests/case_db.json` 等受保护数据。
**e555 预演（Round 259）**：把该条比对从原始字节换成内容哈希（表名+列名+行数+排序行 repr），磁盘源库 `9e107181f338ac0e…` 与冻结快照 `0141c307dac555a1…` **仍不等**。所以选项 (a) 单独用不能恢复绿灯，除非同时把期望值重钉到今天的内容（= 选项 (c)）。只剩两个真正能收口的选择：**(b)** 源库移出冻结清单、只钉 `kb_snapshot.db`；**(c)** 重新冻结并在清单/provenance 里登记「源库 2026-10 扩充 3 表共 92 行」。

**e558 候选准备（Round 262）**：按 (c) 在独立目录 `docs/phase8/marriage-capability/candidates/kb-20261127-r67/` 准备候选（12 表 / 737,280 B / `7b45ab86d7ef3587…`，含 `candidate-manifest.json`：源库 `3bed354c…`、冻结 `071504d2…`、逐表行数与 `prepared_not_adopted`）。准备过程中发现一件比「多 3 张表」更要紧的事：12 张同名表**行数全同**，但 `gejue` 976 行中 **37 行**的 `category`/`tags`/`keywords` 与冻结快照不同。所以 (c) 不是改哈希，而是把这 37 条歌诀的新分类与关键词正式纳入交付口径——需要 C 类授权，执行方不自签。候选未采用的可验证痕迹：`tests/test_phase8_marriage_capability.py` 仍 `4 failed / 80 passed`。

**e559 内容清册（Round 263）**：37 行差异逐行摊开在 `evidence/e559-raw/gejue-37-row-diff.txt`（11,932 B）。其中 29 行是分类更名（大运流年诀→流年 11、婚姻断诀→婚姻 10、寿元疾厄诀→疾病 8），5 行分类不变但 `tags`/`keywords` 改写，3 行同分类微调；`text` 正文一句未被改写。也就是说 (c) 的主要后果是**分类体系更名**，而非替换断语内容；是否接受仍由 C 类授权决定。

**e560 采用后果（Round 264）**：自由文本 8 个查询在冻结/源库/候选完全一致；但按分类过滤时，旧名 `大运流年诀`/`婚姻断诀`/`寿元疾厄诀` 在源库与候选返回 **0/0/0**（冻结快照 10/10/8），新名 `流年`/`婚姻`/`疾病` 三库均 10。也就是：采用候选会让「按旧分类名过滤」的调用方静默拿不到结果——这是接口变更，请在 C 类授权里写明；证据 `evidence/e560-raw/retrieval-impact.txt`。

### 2N. R-67 三张知识库表没有检索入口

现状：`/api/kb/stats` 显示 `wuyun_liuqi` 22 / `yangzhai` 10 / `ziwei_patterns` 60 行，r130 载荷里也确实有这些数据（与源库逐表一致）；但 `/api/kb/search` 对「五运六气 / 阳宅 / 紫微斗数」均返回 0 条，因为 `fulltext_search` 只查 `gejue` + `bingyao`。

需要裁定：**(a)** 授权 E 类最小源码修改，把三表纳入检索（或提供专用读取端点）；**(b)** 认定「仅占位、不可检索」，要求同时在 `/api/kb/stats` 回执与用户文档中写明，并加断言防止被误读为可用。

**e557 实施回执（2026-11-27，按裁定选 (a)，源码侧）**：`knowledge-base/bazi_kb.py` 增 `_TABLE_TOPIC_ALIASES` / `_like_rows` / `search_wuyun_liuqi` / `search_yangzhai` / `search_ziwei_patterns`，`fulltext_search` 改为歌诀 → 病药 → 三表依次补齐，且查询点名主题词时给该表预留 2 个结果位；`api_server.py` 增 `_kb_query_for()`，把消息里点名的主题并入检索词。

- 搜索侧：五运六气 / 阳宅 / 紫微斗数 各 5 条（全部来自对应表）、`土运` 2、`紫府同宫` 2、`八字缺火` 1、`正官` 仍 5 条全歌诀（既有排序未变）、`完全无关的词` 0 条。
- 聊天侧：`健康 疾病 寿元 身体 五运六气` → 3 条歌诀 + 2 条五运六气；按 `api_server.py:2917` 的取值写法，三主题各得 5 条非空 `text`。
- 测试：`tests/test_kb_topic_sources.py` 12 条；kb/API 相关回归 **102 passed**（678 s）；`ruff check` / `mypy` 干净。
- 边界：SSE 回合里这些内容只拼进 prompt，要端到端看到「回复引用」仍需模型凭据；r130 载荷未重建，**安装版仍是旧行为**，故 R-67 保持 open。


### 2O. R-68 查询路径用读写连接打开被跟踪的知识库

现状：`knowledge-base/bazi_kb.py:57-59` 默认库 = 被 git 跟踪的 `knowledge-base/bazi_kb.db`；`_connect()`（`:63`）一律 `sqlite3.connect(self.db_path)`，即读写。以默认库实例化的位置 7 处，产品路径占 3 处：`api_server.py:543`、`mcp_server.py:144`、`knowledge-base/search.py:206`。
e560 已实证后果：仅做检索比对、以 `BaziKnowledgeBase(db_path=冻结快照路径)` 打开，就改写了该冻结产物的 sha256（字节数 757,760 B 不变，`071504d2…` → `d2ac9037…`），已 `git restore --source=HEAD --` 还原。`tests/test_phase8_marriage_capability.py` 已有正确写法（`?mode=ro&uri=True`）。

需要裁定：**(a)** 授权 E 类最小源码修改——仅查询且文件已存在时用 `file:...?mode=ro&uri=True`，`build()` 保留写连接；**(b)** 不改源码，改为在文档与门禁中声明「源码树内跑服务前先复制库」。

批准后做什么：改 `_connect()`（不动 `build()` 写入路径），加断言「只查询不改变被跟踪库 sha256」，跑 kb 相关回归并登记；安装版行为不变（它打开的是用户目录副本）。

**e563 补充（R-68 选项 (a) 的可行性）**：在库副本上验证 `file:...?mode=ro&uri=True` 可读（`gejue` 976 行）、写入被拒（`attempt to write a readonly database`）、前后哈希不变；拟改方案见 `proposals/r68-readonly-connect.md`，含 diff、需复跑的 7 个调用点、以及「只读 URI 顺带堵死静默建空库」的附带收益。**未应用**，等授权。

**e565 已实施（源码侧结案，Round 269）**：裁定 2026-11-27 批准选项 (a)，并修正拟案中 `if os.path.exists(...)` 的写法——缺库时不得退回普通连接（会静默建空库）。实施后：`_connect()` 缺库抛 `KnowledgeBaseUnavailableError`、存在则 `mode=ro` + `PRAGMA query_only=1`；`build()` 走 `_write_connect()` 专用写连接并在 `finally` 释放；`/api/kb/search`、`/api/kb/stats` 对缺库返回 503。副本实测：`正官` 5 行、写入 `attempt to write a readonly database`、缺库可区分且不建目录、build 后查询仍只读；受保护原件 sha256 前后均 `3bed354c…`；定向回归 134 passed。**安装版 r130 仍是旧行为**，需新构建后复验（不在本项范围内自行宣称已修）。
### 2P. R-33 是否可关（新增，2026-11-27）

工程侧已按 R-33 的 `next_action` 备齐三份逐例回执（`evidence/e564-raw/junit-run{1,2,3}.xml`、`coverage-run{1,2,3}.txt`、`three-runs.md`）：三次全量均 4 failed / 4498 passed / 6 skipped / 1 xfailed，三次 testcase id 集合与失败集合完全相同，对象文件 `tests/test_fetch_sanming_chapters.py` 三次均 14 收集 / 14 执行 / 14 通过。

需要裁定：

- **关**：按 `clear_when` 的字面口径（「该文件 0 失败并留证」）已满足，可置 `resolved`。
- **不关**：若要求「全量 0 失败」才算，则受 R-66 的 4 条失败阻塞，R-33 应保持 open 并注明依赖。

工程侧不自行判定，也不据此宣称全量全绿。

### 2S. R-72 —— 载荷的案例检索端点恒返回空数组

**现状**：r130 载荷 `/api/tools/case/search` 对有效 `chart_id` 返回 **200 + `[]`**（三种入参均如此，2 字节）；
venv 源码同输入 `retrieve(auto)`=3、`simple_match`=3，屏蔽 `chromadb` 后仍 3。

**需要什么裁定**：这是打包缺陷（功能在交付物里是哑的），但根因未定——候选 (a) 冻结环境里
`_get_case_retrieval()` 导入失败被吞、(b) `BENCHMARK_CASES` 未随模块打包。请裁定：
1. 是否允许我在**冻结包里二分**（读 `_internal` 内容、用同一 exe 的 `-c` 探针路径）以定位根因，不重建；
2. 定位后按 E 类最小修改修源码，还是先按「功能未交付」写进用户文档并等新构建一起修。

**批准后做什么**：二分 → 给出根因与最小 diff → 复验（载荷或源码侧）→ 登账；不重建、不提交。

**e579 补充（类边界）**：整个交付面只有 `case_retrieval.py:558` 依赖 CWD，同文件 `build_index()` 用的是
模块相对路径。最小修法就是让它与 `build_index()` 一致：

```
-        chart_path = f'tests/benchmark_charts/{bm["id"]}_{bm["name"]}.json'
+        chart_path = os.path.join(
+            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
+            'tests', 'benchmark_charts', f'{bm["id"]}_{bm["name"]}.json')
```

但即使按模块位置解析，安装包里**仍然没有** `tests/benchmark_charts/`（`app.spec` 的 `datas` 不含它），
所以只改路径仍会返回空——除非同时把基准盘打进包（即上文选项 (b)），或改用 chroma 索引（选项 (c)）。
这一点是 e579 扫描时才看清的：路径与数据是两个问题。

**代价（e580 实测字节）**：基准盘 52 文件 / **585,000 B**、零新依赖、`datas` 加一行；
chroma 索引本身只要 188,416 B，但会把 chromadb + sentence-transformers + onnxruntime 拉回包里
（三者都在当前 `excludes`）。所以 (b) 是字节与依赖上都更小的那条路。

**拟改方案（e582，未应用）**：`proposals/r72-benchmark-path.md` —— 源码 2 处 + `app.spec` 1 行，含完整 diff、验证顺序与边界；
影响面只读核查为「REST 一个端点受影响，MCP 无此工具，CLI 在仓库根不受影响」。

**R-66 量化（e588）**：旧分类名 `婚姻断诀`/`大运流年诀`/`寿元疾厄诀` 在当前源库各 **0 行**（冻结期 10/11/8），新名 `婚姻`/`流年`/`疾病` 36/43/42（冻结期 26/32/43），`tags`/`keywords` 旧名 0 命中；两张原件 sha256 前后不变。即：采用候选而不做别名归一，等于把三个分类查询入口静默关掉（返回空、不报错）。拟改方案 `proposals/r66-category-aliases.md`（未应用）。

**R-66 现在可申请采用（e591）**：具名处置 = `knowledge-base/bazi_kb.py:339` 的 `category` 别名归一（`婚姻断诀→婚姻`、`大运流年诀→流年`、`寿元疾厄诀→疾病`），只替换 category、不改 query。清理后的账：三个旧名当前各 0 行、归一目标分别 36/43/42 行；采用后 `kb_equivalence.json` 的 6 条差异必须逐条登记（4 条走归一目标、2 条因类别扩容），`test_phase8_marriage_capability.py` 的源库哈希失败不因别名消失。回滚=删字典常量。证据 `evidence/e591-raw/r66-adoption-request.txt`。

## 3. 需要外部资源/第三方（实施方不可代办，仅登记）

| 项 | 状态 | 需要谁 |
|---|---|---|
| R-P03-1 六条官方节气冲突 | `PENDING_SOURCE_REVIEW` | 裁定源（历书权威口径），实施方不得关闭 |
| R-P11-1 / R-P11-4 干净 Windows（无 Python、普通用户、Add/Remove） | 未测 | 一台干净 Windows 或等价环境 |
| 签名与发布主体证书 | 未签（`signed=false` 如实记录） | 证书持有方 |
| Anthropic 凭据（R-P06-7） | 未执行 | 凭据 + 预算 |
| M3 真人试用（2 专业 + 3 普通） | 方案就绪，参与者未招募 | 真人参与者 |
| 独立审核与用户最终接受（清单第 11 行） | 未发生 | 指定独立审核方 + 用户本人 |

## 4. 执行方的行为边界（本轮已遵守，下一轮同样）

- 未自签任何验收项：`rg` 可复算本目录没有把「本地已修」写成「已验收」的新增表述；
- 未改产品代码、未构建、未外呼、未动被跟踪数据（本轮唯一改动是台账/文档/一个只读脚本）；
- 未下调水位线（现 716/e721，只允许上调；本文件起草时为 682/e687，e692 已上调）、未删除历史证据；
- 任何一项被批准后，先写裁定文件再动手，并在 `decisions.md` 与 `status.md` 登记本轮编号。

## 5. 与既有裁定的关系

- 沿用：e434 §3（签名/干净机/发布身份）、e438 §4（已批的最小源码修改范围，仅 F5）、e443 §3（边界与 NOT_ACCEPTED 口径）。
- 取代：`final-acceptance-readiness.md` e148/e172 两节的待授权清单（现状已过时，见本文件 §1）。
- 未处理：本文件不改变 §11 任何一项的状态；清单第 5/6 项维持「部分」、第 11 项「缺失」，计数 已有 4 / 部分 6 / 缺失 1。


### 2Q. R-69：再冻结固化 19 组起运数字与 6 条查询等价性，性质待裁

现状：R-66 选 (c) 后，只读重生成显示 `computability_probe.json` 58 项中 19 项的 `days_to_junction` 与冻结不同
（差 0.01–2.12 天，均值 1.19，方向 19/19 一致），`kb_equivalence.json` 59 条查询中 6 条不再等价（`ok` 59→53，
全部 `search_gejue` + `婚姻`/`婚姻断诀`）。两次重生成逐字节一致，属「当前引擎+源库」相对 2026-08-13 冻结的真实差异。

需要裁定：这些差异属引擎修正（采用即可）还是回归（先查再采用）；若采用，是否需要在 re-freeze 候选说明里逐项列出
19 项起运变化与 6 条等价性变化。

批准后做什么：按裁定更新 `candidates/kb-20261127-r67/` 的说明并提交 C 类采用申请；不再自行判断数字对错。

证据：`evidence/e569-raw/{determinism.txt,probe-item-diff.json,query-equivalence-diff.json,refreeze-impact.md}`（e569）。

### 2R. R-70：工作树 bazi_calculator.py 有未提交的 +412/−98 改动，冻结探针口径依赖其中被重构的 calculate_dayun

现状：`bazi_calculator.py` 相对 HEAD 有未提交改动（+412/−98），包含 `calculate_dayun` 的 `days_to_junction` 分支重构；
HEAD 版复现冻结探针三例数字（10.33/3.4、12.28/4.1、28.61/9.5），工作树版给出 8.23/2.7 等；交付入口 `compute_chart`
与 r126/r130 载荷均为 `starting_age = 2.5`。

需要裁定：这批未提交引擎改动如何处置（并入提交 / 回退 / 单独评审），以及冻结探针今后跟随哪条语义。

批准后做什么：按裁定处理工作树；在此之前不把探针数字变化当作产品行为变化，也不重生成冻结产物。

证据：`evidence/e570-raw/{path-split.json,payload-dayun.json,notes.md}`（e570）。

**2R 补充（e571）**：两个载荷实测均带 `calc_version=chart-core-2026.10`（HEAD 无此字段）、`starting_age 2.5`、首运 `start_age 2`；
HEAD 版为 `None / 3.4 / 3`。即**交付物含未提交引擎改动**：干净 checkout 重建会得到不同数字，交付引擎的审查对象只能是工作树。
若要让 HEAD 与交付一致，需提交这批改动（A 项授权）；在此之前不自行提交、不重建。
证据：`evidence/e571-raw/{head-vs-tree-vs-payload.json,notes.md}`。

**2Q/2R 补充（e572）**：这批未提交改动的性质已实测——HEAD 的节时刻取近似公式，偏差 1.3–2.1 天；大雪—小寒之间出生在 HEAD 下
无同年候选、落硬编码 15 天（实际 6.417 天，差 8.6 天≈起运 2.9 年）；工作树改表优先后三条样本 7.537 / 28.858 / 6.417 天，
表内钟点齐全（非 noon 兜底）。即：**A 项提交不只是让 HEAD 与交付一致，而是让 HEAD 不再携带已被修复的缺陷**。
R-69 的探针语义选择依附于 A 项。证据：`evidence/e572-raw/{bazi_calculator-HEAD-vs-tree.patch,junction-formula-vs-table.json,notes.md}`。

**2Q/2R 补充（e573）**：影响面已量化——`tests/case_db.json` 4128 例中 **3781 例（91.6%）** 起运年龄在 HEAD 语义与工作树语义下不同；
中位 0.4 年、p99 3.2、最大 10.2，>2 年 179 例，增 1917 / 减 1864（对半）。即：A 项提交的同时必须决定
「`case_db` 与冻结探针产物按哪条语义重建」。证据：`evidence/e573-raw/{delta-distribution.json,corpus-scan.json,notes.md}`。

**2S（R-71，e574）**：`docs/SYSTEM_ARCHITECTURE.md` 的实现索引 26 处中 **19 处行号已失效**（中位偏 55 行、最大 1653 行），
**1 处指向已不存在的 `run_model_benchmark()`**。需要裁定：(a) 删除行号只保留符号；(b) 改为脚本生成并在门禁核对。
未授权前不改这份用户可见文档。证据：`evidence/e574-raw/{line-refs.json,notes.md}`。

**2T（A 项的范围，e575）**：`git status` 的 `M` 共 **69** 个——本会话内 25 个、**本会话之前 44 个**（2026-10-22 ~ 11-19），
含 `lunar_calendar.py`（+59/−232）、`claude_api.py`、`hybrid_retrieval.py`、`case_index.py`、`benchmark/` 全套、`static/js/*`、
`templates/index.html`，以及 **`knowledge-base/solar_terms.json`（4835 键改写：`-1` 无钟点 → 时/分 + verified）** 与
`tests/test_charts.json`（+115/−25）。三个选项：
(a) 全部提交；(b) 分主题拆分提交（引擎+节气表 / 前端 / benchmark / 测试）；(c) 只提交引擎与节气表，其余保持未提交。
注：交付载荷的「表优先」起运逻辑依赖改写后的节气表，因此 (c) 的「引擎」必须包含节气表，否则行为会退化为 noon/近似公式。
证据：`evidence/e575-raw/{modified-files.json,solar-terms-summary.json,solar-terms-diff.patch,notes.md}`。

### 2J. R-76：案例检索的离线行为（C 类）

**事实（e637）**：`/api/tools/case/search` 与 MCP `bazi_case_search` 共用 `knowledge-base/case_retrieval.py`，dense 分支构造 `SentenceTransformerEmbeddingFunction(model_name='paraphrase-multilingual-MiniLM-L12-v2')` 时先联网校验权重——实测单次请求 90 秒未返回（`rc=124`），整文件跑测试时挂起超过 600 秒；本机 `~/.cache/huggingface/hub` 已有该权重仍先走网络。

**要裁的**：是否批这处产品行为修改。

**选项**：
- A. 有界超时 + 降级：给 dense 路径设预算（例如 3 秒）后回落 TF-IDF，并在响应里标明检索模式；
- B. 离线快速失败：构造前检查本地权重，缺失时直接报 resource-missing（与 R-68 同口径）；
- C. 不改，写进已知限制（用户点检索可能长时间无响应）。

**执行方建议**：A 或 B。理由：静默卡死是用户无法自行诊断的失败；A 保留能力、B 语义最干净，二者都优于 C。

**不裁的后果**：R-76 保持 open，案例检索的离线行为只能写成「可能长时间无响应」。

### 2K. R-77：PDF 报告的字体许可（交付/法务）

**事实（e639）**：安装后的载荷生成 7 页 PDF，字体资源为 `MPDFAA+KaiTi` 与 `MPDFAA+SimHei` 两个子集（`report_to_pdf.py` 使用系统字体渲染中文）。

**要裁的**：交付的 PDF 里嵌入 Windows 系统字体子集，许可边界是否可接受。

**选项**：
- A. 接受现状，在交付说明写明「报告使用系统字体渲染」；
- B. 换成有明确再分发许可的中文字体（如思源黑体），重建载荷并重跑 PDF 用例。

**执行方建议**：若只面向内部分发，A 可接受；若对外公开发布安装包，B 更稳妥。代价是 B 需要重建载荷（与 F 项同一批）。

**不裁的后果**：P11 的「字体许可」一项只能标未确认，交付说明必须如实写。

### 2L. R-78：用户库损坏时的启动行为（E 类）

**事实（e642）**：把 `bazi.db` 换成 4096 字节非 sqlite 内容后启动，进程在 `data_store.py:2249` 的模块级 `init_db()` 处抛 `sqlite3.DatabaseError: file is not a database`（`:103 init_db` → `:72 _get_conn` → `PRAGMA journal_mode=WAL`）直接退出，`/api/health` 无响应；对照组「库不存在」则自动建库、health 200。桌面端此时窗口起不来，用户只看到闪退。

**要裁的**：是否批这处产品代码修改。

**选项**：
- A. 捕获 `DatabaseError`/`OperationalError`：把坏库重命名为 `bazi.db.corrupt-<时间戳>` 保留证据，提示「库损坏，请从备份或 pre-restore 快照恢复」，并以只读/空库模式启动；
- B. 只加一条可读错误与退出码（不做自动改名）；
- C. 不改，写进已知限制。

**执行方建议**：A。理由：坏库是真实支持场景（升级中断、磁盘错误、手工拷错文件），自动保留原文件 + 指向 e641 已验证的 pre-restore 快照，用户能自救；B 次之；C 会让用户遇到闪退后无从下手。

**不裁的后果**：R-78 保持 open，已知限制里只能写「库损坏时程序无法启动，需人工处理」。

### 2S. 交付载荷目录清洁（R-83，2026-12-02 追加，Round 374）

观测（e670）：`dist/XuanJiZi/_internal/knowledge-base/` 里有 `_test_bazi_kb.db-shm`、`_test_bazi_kb.db-wal`、`_test_bazi_kb.db.cli-shm`、`_test_bazi_kb.db.cli-wal`、`bazi_kb.db-shm`（最后一个 mtime 2026-11-28 16:25，晚于构建时刻 15:06:12），`__pycache__` 里是 `cpython-314` 而 manifest 引用的是 `cpython-310`。

- **A. 重建时剔除**（建议）：打包阶段排除 `__pycache__`、`*.db-wal`、`*.db-shm`、`_test_*`；重建后重算文件数与摘要。
- **B. 登记进清单**：把这些文件写进 manifest，等于把测试残留变成发布契约。
- 不裁的后果：每次重建都带同一批垃圾，「清单外文件」失败不会消失，且 R-36 的核对永远有多余噪声。

### 2W. R-87（历史证据登记在 `.tmp/`）

e88 的 `build_golden_provenance.py`、e90 的 `test_revision_rail_dbg.py` 都登记在 `.tmp/`。该目录 gitignored、清理即消失，
于是 `check_ledger_consistency` 的 sha256 映射永远悬空。与 R-86 的区别：这里丢的不是交付产物，而是**当时的临时脚本**——
本该随手放进 `evidence/`。处置选项：补 errata 说明（不再找回文件），或把仍有副本的迁入 `evidence/` 重登记哈希。

### 2X. R-88（台账批次号 11 组重复，e688 新增门）

**事实**：`status.md` 300 个批次标题里，11 个号各被用了两次（72/82/96/164/184/193/196/214/299/300/319）。
其中 164、196、214 是**同一 e-id 的标题连写两次**（196 是「事故与更正」小节另起了同名标题），
其余是忘了递增、两条不同证据共用一号。300 与 299 是文件末尾补记段，编号复用。
`e664` 在 299/300 各出现一次，跨组。

**影响**：按批次号查轮次会静默指错——只搜到先出现的那条，另一条永远搜不到。不影响交付物，
也不影响任何既有门（此前没有门校验编号唯一性）。

**已做**（e688）：新增 `scripts/check_batch_number_uniqueness.py` 并注册为第 62 门。判据：
同一 N 只能出现一次；`LEGACY_DUPLICATES` 里声明的 11 组必须逐位对上 e-id 序列；声明外的新重复、
`## 第` 却解析不出批次号、标题无 e-id → FAIL；历史重复被修掉只报 WARN。负向注入两条缺陷已确认门会红。
**未做**：没有重排任何已发布编号（会改动叙述坐标）。

**需要裁定**：A 重排这 11 组（按批次号引用的地方要一起改）；B 裁定「编号不必唯一，以 e-id 为准」，
R-88 转为「已接受的台账口径」并关闭。
**执行方建议**：B。理由：11 组里 3 组只是同一 e-id 的标题连写，其余是历史事故；重排的收益是「编号好看」，
代价是所有引用旧号的叙述要逐个核对。若选 A，清空门里的 `LEGACY_DUPLICATES` 后门会一直红到重排完成，
这反而是好用的进度条。


### 2Y. R-89（16:41:25 外部进程改写 19 个受登记文件）

**事实**：e687 的台账门当时只有 16 项。本轮自身写入时刻是 16:32:42（注册第 62 门）、16:39:46（三份 JSON）、16:50:07（五份文档）。
**16:41:25 同一秒内 19 个受登记文件被改写**：产品源码/入口 9（`api_server.py`、`bazi_calculator.py`、`mcp_server.py`、`config.py`、
`knowledge-base/bazi_kb.py`、`knowledge-base/case_retrieval.py`、`app.spec`、`.env.example`、`README.md`）、phase8 冻结产物 2
（`kb_snapshot.db`、`phase8_freeze_manifest.json`）、测试与夹具 6、文档 2（`AGENTS.md`、`docs/SYSTEM_ARCHITECTURE.md`）。

**影响**：`check_ledger_consistency` 由 16 项变 **419 项**，其中 403 条哈希不符只涉 28 个路径（台账按「同一路径 1 个 distinct 登记值」整体重刷。
一条路径被多条目引用就报多条）。`api_server.py` 现状与 HEAD 差 +2094 行未提交改动，说明这次写回把「含 F 项未提交改动的工作树」
恢复了；phase8 冻结快照与 manifest 同时被替换，冻结证据的字节身份需重新确认。

**已做**（e688）：只给本轮自己改过的 8 个路径追加具名修订；这 19 个路径不刷新。归因证据 `evidence/e688-raw/external-rewrite-1641.md`。
**未做**：没有触碰这 19 个文件的登记哈希，也没有还原它们的字节。

**需要裁定**：确认这次改写的来源——A 受权恢复（则按恢复后内容逐个条目追加修订，`phase8` 冻结证据按新字节重录）；
B 非受权/未知（则按恢复前的登记字节还原，16:41 这批内容作废）；C 先冻结工作树，等交付口径定了再处理。
**执行方建议**：A 或 B 都行，但要**先定性**；在定性前刷新登记哈希等于把来源未明的改动洗白，台账哈希对照也就没有判定力了。

**裁定与结果**（2026-12-03 18:16，用户「重登」→ A 侧处置，e689）：19 路径 / 64 处登记追加具名修订，旧值留 `revisions` 链；
`check_source_identity` 与 `check_sse_evidence_binding` 随之转绿，台账 **419 → 14**（余 11 条 dist/.tmp 缺件 + 3 条
`docs/user/data-and-privacy.md`）。补的字节对照：17 个文本文件「旧字节 − 新字节」全等于 LF 行数（纯 CRLF→LF），
phase8 两件新 manifest 内嵌哈希与新 db 一致。**来源仍未查明**——本裁定只把结果登记为现状，不构成对来源的背书。
证据 `evidence/e689-raw/hash-reregistration.md`。
