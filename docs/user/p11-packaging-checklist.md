# P11 安装包与升级（执行记录）

- 建档：2026-10-22（原始内容为「准备清单，待执行」：当时 PyInstaller 未安装、未获打包授权）。
- 重写：2026-10-27（Round 56）——打包能力已具备，本机产出 lzma2 安装器并完成安装/卸载实测，本文档改为执行记录。
- **更新：2026-12-16（第 354 批，e721，本批）——具名授权重建 r144（纳入应用图标）**：按用户 m12604 先整套保全 r143 至 `dist/preserved/r143-20261216/`（710 文件 / 149,043,995 B，ok=true），在 HEAD `f793b482`、工作树 0 脏下重建 r144（载荷 `32310571…` / 17,229,204 B / 712 文件 / 149,221,542 B，含应用图标资源；双安装器 `59f051a7…` 54,701,567 B / `1e7c1ddd…` 54,701,565 B），R-91 构后指纹 PASS、`verify_release_manifest.py` ALL PASS；外备 7 件与 `SHA256SUMS.txt`（684 B）已复制至 `D:\XuanJiZi-Releases\20261216r144\` 并 7/7 复算一致；身份清单 v15（8,025 文件 / `1181df04…`）。r144 尚未实机验证。
- **更新：2026-12-16（第 353 批，e720，本批）——r143 本机实机安装验证通过**：按用户 m12380 对候选 `20261216r143` 双变体做真实安装→起窗→九项 v1.1 冒烟→卸载零残留闭环（隔离 `LOCALAPPDATA`，真实用户库 5,009,408 B / `758BAB6A…` 全程不变）：noreg 安装 EXIT=0、712 文件 / 153,667,494 B（710 载荷 + unins000），`XuanJiZi.exe` `30697e5e…` 与 dist 逐字节一致，随包字体 4 件哈希一致，造脏 `four_pillars={}` 复现空态「命盘四柱数据待生成」零错误，PDF 作业 195,876 B / 6 页仅嵌 `/MPDFAA+XuanJiZiSans` 与 `XuanJiZiSansBold`（无 SimHei/SimKai），卸载零残留；default 静默安装 EXIT=0、目录 713 文件 / 153,716,401 B（含预存 `.env` 377 B，非安装器产物，保留），HKCU DisplayName=玄机子 0.1.0-20261216r143，起窗 health 200，按 `UninstallString` 卸载 EXIT=0、零残留；证据 `evidence/e720-raw/`。干净 Windows（R-P11-1）、「应用和功能」入口（R-P11-4）、代码签名仍 open。
- **更新：2026-12-16（第 352 批，e719，本批）——具名授权重建 r143，两份 OFL 随包字体入载荷，R-77 结案**：按用户 m12017 具名授权先整套保全 r142 至 `dist/preserved/r142-20261215/`（707 文件 / 127,856,640 B，逐件 sha256 校验 `ok=true`），在 HEAD `300715d2`、工作树 0 脏下重建 r143（载荷 `30697e5e…` / 17,191,699 B / 710 文件 / 149,043,995 B，相对 r142 保全副本新增 `_internal/assets/fonts/xuanjizi-body.ttf`、`xuanjizi-header.ttf`、`LICENSE-NotoSansSC.txt` 三件；双安装器 `c2c60332…` / `6271dd50…` 各 54,378,956 / 54,378,957 B；身份清单 v14 8,017 文件 / `21e2fd5f…`），`verify_release_manifest.py` ALL PASS、`check_payload_sqlite_sidecars` 0 件、`tests/test_report_to_pdf_v11.py` 18 passed（PDF 只嵌 XuanJiZiSans）。外备 `D:\XuanJiZi-Releases\20261216r143\` 7 件 + `SHA256SUMS.txt`（684 B）逐件复算一致。r143 尚未实机安装验证；R-P11-1 / R-P11-4 / 签名仍 open。
- **更新：2026-12-15（第 350 批，e717，本批）——r142 本机实机安装验证通过**：noreg/default 双变体完成静默安装→隔离起窗→九项 v1.1 功能冒烟（9/9，CDP 驱动真实安装实例）→卸载零残留；用户库全程逐字节不变；`D:\XuanJiZi-Releases\20261215r142\` 外备 8 件复制收口（逐件复算一致）。R-P11-1（干净 Windows）保持 open 仅追加 progress。证据 `evidence/e717-raw/`（两份安装日志、冒烟 PDF、验证记录），裁定 `2026-12-15-r142-real-machine-verification.md`。
- **更新：2026-12-15（第 351 批，e718）——R-97 结案与 R-77 随包字体置入源码**：`tests/test_r97_empty_four_pillars_e2e.py` 实跑 2 passed，R-97 置 resolved；`assets/fonts/` 置入 Noto Sans SC 实例化并改名的 `xuanjizi-body.ttf`/`xuanjizi-header.ttf` 与 `LICENSE-NotoSansSC.txt`（OFL 1.1），`tests/test_report_to_pdf_v11.py` 18 passed；r142 载荷尚未重建、其中仍未含随包字体，R-77 保持 open 待下次具名构建核验。
- **更新：2026-12-15（第 349 批，e716）——现行候选改为 r142**：`feat/v1.1-enhancements` 分支合入 v1.1 九项升级（`R-17` 失败快照哈希去重、`R-15` 取名供证边界、`R-67`/`R-97` 探针与空四柱 E2E、`R-28` MCP SSE Bearer 鉴权、流式中断与断连止损、边界警示与真平太阳时对比、PDF 排版与书签升级）、`R-26`/`R-20`/`R-18` 切章与引文检查器升级、Q2 对照范围收窄及 `static/js/api.js` 取消拒绝修复（提交 `aeaa68ca..9d356322`）后，r141 载荷早于运行时源码；按用户 2026-12-15 确认授权先整套保全 r141 至 `dist/preserved/r141-20261212/`，再以 HEAD `9d356322`、工作树 0 脏重建 r142（载荷 `c2c8656f…` 17,191,699 B / 707 文件 / 127,856,640 B；双安装器 `4677e7f8…` / `64f578ab…` 各 45,018,119 / 45,018,112 B，暂不放 OFL 字体按系统字体兜底、`R-77` open），身份门随之消除；外备 7 件与 `SHA256SUMS.txt` 已暂存待本机复制至外部目录（`evidence/e716-raw/backup-r142-staging.json`）。
- **更新：2026-12-12（第 345 批，e712）——现行候选改为 r141**：紫微宫格自适应（7b5c6167：`static/css/panels.css`+`static/js/render-ziwei.js`+`static/js/stream.js`+`static/js/ui.js`）、命主原位编辑与合婚双方完整四柱（5058812a：`api_server.py`+`static/app.js`+`static/js/api.js`+`knowledge-base/hehun.py`）入库后，r140 载荷已早于这些运行时源码，`check_source_identity`/`check_payload_freshness`/`check_identity_manifest` 等五门红；按用户 2026-12-12 具名授权先整套保全 r140 至 `dist/preserved/r140-20261212/`，再以 HEAD `5058812a`、工作树 0 脏重建 r141（载荷 `a26d5942…` 17,179,386 B / 706 文件 / 127,817,253 B；双安装器 `a3e6b583…` / `bb1b072e…` 各 44,992,054 B），两条身份门随重建消除。
- **更新：2026-12-12（第 344 批，e711）——现行候选改为 r140**：指正链三层修复（b11b75dd）、白话人生重点总结必写节（3b30513e）与外部修复包（5f285dd8：校验器纠错语境升级分句级、SYSTEM_PROMPTS 各 topic 统一要求报告末尾「白话重点总结」、校验提示统一随 report 事件走报告区、markdown.js 行内渲染与报告目录/纯文本摘要块）入库后，r139 载荷已早于 `api_server.py` 等运行时源码，`check_source_identity`/`check_payload_freshness` 等五门红；按用户 2026-12-12 具名授权先整套保全 r139 至 `dist/preserved/r139-20261211/`，再以 HEAD `5f285dd8`、工作树 0 脏重建 r140（载荷 `da3c86c3…` 17,176,414 B / 706 文件 / 127,801,945 B；双安装器 `41c6d56c…` / `d0f1184b…` 各 44,982,846 / 44,982,853 B），两条身份门随重建消除。
- **更新：2026-12-11（第 343 批，e710）——现行候选改为 r139**：整机巡测修复包（f24e8754：聊天 topic 显式直传、流年复用路径补发 report 事件、卡片页五行键回退与 canvas PNG 导出、静态缓存头、流式回复持久化）与其后的全修（762b6111：P1×6+P2×3 前端缺陷修复，删除旧双卡片入口（card 页面与 card 脚本两件，源码身份集 54→53 文件））入库推送后，r138 载荷已早于 `api_server.py` 等运行时源码，`check_source_identity`/`check_payload_freshness` 双红；按用户 2026-12-11 具名授权先整套保全 r138 至 `dist/preserved/r138-20261210/`，再以 HEAD `762b6111`、工作树 0 脏重建 r139（载荷 `759b12ae…` 17,173,977 B / 706 文件 / 127,783,452 B；双安装器 `e6894c6f…` / `19027364…` 各 44,978,501 / 44,978,510 B），两条身份门随重建消除。
- **更新：2026-12-10（第 342 批，e709）——现行候选改为 r138**：方案 A 机读 JSON 结构化摘要泄露修复（提示词禁输出 + `markdown.js` 代码围栏渲染与历史报告折叠）与其后的 UI/timeline 修复入库推送后，r137 载荷已早于 `api_server.py` 等 8 个运行时源码，`check_source_identity`/`check_identity_manifest` 双红；按用户 2026-12-10 具名授权先整套保全 r137 至 `dist/preserved/r137-20261209/`，再以 HEAD `bb4d48b3`、工作树 0 脏重建 r138（载荷 `06348f93…` 17,163,556 B / 708 文件 / 127,747,120 B；双安装器 `dd0fffa3…` / `f11fd69b…` 各 44,959,709 B），两条身份门随重建消除。
- **更新：2026-12-09（第 338 批，e706）——现行候选改为 r137**：14 项 UI 改动（工作台四栏对齐、墨玉鎏金视觉、气泡纯文本、历史恢复崩溃与空四柱白屏）与桌面端原生另存为修复入库并推送后，r136 载荷已早于 `desktop_app.py` 等 8 个运行时源码，`check_payload_freshness` 与 `check_source_identity` 双 FAIL。按用户「开始构建 r137」的明示授权（`2026-12-09-build-authorization-20261209r137.md`），先把 r136 整套保全到 `dist/preserved/r136-20261208/`（708 文件 / 127,706,036 B，逐件 sha256 校验 `ok=true`），再在 HEAD `f42da392`、工作树 0 脏下重建 r137；构建前 `check_build_preflight.py --build-id 20261209r137` PASS、构建后 `--verify-after` 源码指纹 PASS（R-91）。两条身份门随之消失，`verify_release_manifest.py` ALL PASS。
- **更新：2026-12-09（第 337 批，e704）——r136 本机实机安装验证通过**：noreg 变体在显式目录 `C:\dsh_tmp\r136-noreg\app` 真实安装（710 文件 / 132,328,903 B）→ GUI 起窗（HWND 21891038、标题「玄机子 · 八字命理分析」、截图）→ `/api/health` 200、`/api/kb/search?q=财运` 200/10 条 → Playwright 冒烟（干净数据目录 0 控制台错误/0 页面异常/0 4xx-5xx）→ 静默卸载零残留；default 变体静默装到默认目录（HKCU 卸载键字段齐全、开始菜单两项）→ 按 `UninstallString` 卸载后目录/键/快捷方式全消失。用户库 `bazi_data.db`（4,911,104 B / `6104F1BE…`）全程逐字节不变，用户目录 `changed=0`。鉴权 C8 30/30 通过，**R-90 与 R-27 结案**；新登记 R-95（空八字盘渲染崩溃）/R-96（限流用例写真实用户库）。证据 `evidence/e704-raw/`，裁定 `2026-12-09-r90-r27-real-machine-verification.md`。
- **更新：2026-12-08（第 336 批，e703）——现行候选改为 r136**：r135 在 e703 作废（R-16 复发：2026-12-08 改过 `api_server.py`，载荷早于运行时源码；R-93：载荷内含 `_internal/knowledge-base/bazi_kb.db-shm`/`bazi_kb.db-wal` 与 23 个 `__pycache__/*.pyc`）。按用户 2026-12-08 具名授权（`2026-12-08-build-authorization-20261208r136.md`），先把 r135 整套保全到 `dist/preserved/r135-20261208/payload/`（733 文件 / 128,468,666 B，校验 `ok=true`、逐件 sha256 比对），再在 HEAD `fc111f7b`、工作树 0 脏下重建 r136；构建前 `check_build_preflight.py --build-id 20261208r136` PASS、构建后 `--verify-after` 源码指纹 PASS（R-91）。R-83/R-93 随之关闭。
- **更新：2026-12-04（第 327 批，e694）——现行候选改为 r135**：r134 在 e692 因 R-16 作废（构建后另一会话于 15:19:40 改 `api_server.py`，载荷早于运行时源码；新增 R-92）；r135 在 71 个受控文件的字节 pin 下重建（构建前后 `bad=0`），只换 build-id、源码字节不变；R-16 于 e694 重绑身份后关闭。此前：
- **更新：2026-12-04（第 324 批，e691，m07030）——现行候选改为 r134**：r132（2026-12-03）在构建后被改写运行时源码、触发 R-16 作废；r133 因构建窗口内并发会话改写工作树而作废（R-91）；r134 按 71 个受控文件的字节 pin 重建（构建前后各校验一次、`bad=0`），只换 build-id、源码字节不变；2026-11-05 的 r126 与其实测记录降为历史/保全（见 §1 历史表）。
- 当前状态：**r144 已构建（具名授权，2026-12-16，第 354 批 e721），两条身份门（载荷新鲜度、源码身份）随重建消除；`verify_release_manifest.py` ALL PASS（0 failure / 0 warning）**。**r144 尚未实机安装验证**；r143 已于 2026-12-16 完成本机实机安装验证（e720：noreg/default 双变体安装→起窗→九项 v1.1 冒烟→随包字体真实 PDF 嵌入→卸载零残留，用户库 5,009,408 B / `758BAB6A…` 全程不变）；r142 的同类链见 e717（r137 见 e708）；已签收的 v1.0 路线 A 基线仍是 r141（`2026-12-14-user-v1-acceptance-signoff.md`，e713）。已验证：构建前后源码指纹一致、载荷 712 文件 / 149,221,542 B（相对 r143 保全副本新增 2 个应用图标文件 `static/icons/xuanjizi.ico`、`static/icons/icon-192.png`，并接入 `app.spec`/`desktop_app.py`/`installer/xuanjizi.iss`/`templates/`/`static/`；构建于 HEAD `f793b482`）、载荷内无 `*.db-shm`/`*.db-wal`/`*.db-journal`、冻结载荷 KB + R-67 探针 PASS、双安装器与清单逐字节一致。未验证：r144 实机链、干净 Windows 虚拟机或他人机器（R-P11-1）、代码签名、「应用和功能」卸载入口（R-P11-4）、多用户与升级路径。OFL 随包字体（R-77）：已随 r143 载荷发布并在 18 passed 回归中验证只嵌 XuanJiZiSans，e719 结案；r144 沿用同两份字体。r126 时代的实测（冻结电池 11/11、打包 exe 浏览器冒烟 8/8、r125→r126 覆盖升级 16/16）只代表 r126。
- 证据：r126 构建与安装链 `evidence/e330-t8-r126-candidate-rebuild.json`；冒烟 `evidence/e331-r126-packaged-browser-smoke.json`；覆盖升级 `evidence/e335-r125-to-r126-upgrade.json`；安装执行勘误 `r126-install-execution-errata-20261105.md`（e336）；默认目录失败的性质 `evidence/e332-r-p11-6-root-cause-narrowing.json`；r135 的构建与身份清单见 `evidence/e694-raw/build-r135.log`、`evidence/e694-raw/identity-manifest-v6.json`（r134 的 v5 清单留在 `evidence/e691-raw/identity-manifest-v5.json`）。r143 本机实机安装验证的证据见 `evidence/e720-raw/`（step1–step6 日志、real-machine-verification.txt、api-report.pdf、两张截图、battery-e720）与 `2026-12-16-r143-real-machine-verification.md`。；r136 的构建与身份清单见 `evidence/e703-raw/pyinstaller-r136.log`、`evidence/e703-raw/installer-r136.log`、`evidence/e703-raw/identity-manifest-v7.json`、`evidence/e703-raw/r93-prebuild-clean.txt`；r136 的实机验证见 `evidence/e704-raw/`（GUI 截图、冒烟截图、鉴权 30 项、最终残留扫描、两份安装日志）。r137 的构建与身份清单见 `evidence/e706-raw/{pyinstaller-r137.log,installer-r137.log,build-preflight-r137.json,identity-manifest-v8.json}`；r137 的实机验证见 `evidence/e708-raw/`（双安装日志、空四柱 GUI、PDF 导出与原生另存为、卸载残留）；r138 的构建与身份清单见 `evidence/e709-raw/{build-preflight-r138.json,pyinstaller-r138.log,installer-r138.log,identity-manifest-v9.json}`；r139 的构建与身份清单见 `evidence/e710-raw/{build-preflight-r139.json,pyinstaller-r139.log,installer-r139.log,identity-manifest-v10.json}`；r140 的构建与身份清单见 `evidence/e711-raw/{build-preflight-r140.json,pyinstaller-r140.log,installer-r140.log,identity-manifest-v11.json}`；r141 的构建与身份清单见 `evidence/e712-raw/{build-preflight-r141.json,pyinstaller-r141.log,installer-r141.log,identity-manifest-v12.json}`；r142 的构建与身份清单见 `evidence/e716-raw/{preflight-r142.json,identity-manifest-v13.json,sse-stream.json,backup-r142-staging.json}`；r143 的构建与身份清单见 `evidence/e719-raw/{preflight-r143.json,pyinstaller-r143.log,installer-r143.log,identity-manifest-v14.json,sse-stream.json}`；r144 的构建与身份清单见 `evidence/e721-raw/{preflight-r144.json,pyinstaller-r144.log,installer-r144.log,identity-manifest-v15.json}`。

## 1. 现行产物（2026-12-16，build-id `20261216r144`）

| 产物 | 大小 (B) | sha256 | 说明 |
|---|---|---|---|
| 载荷 `dist/XuanJiZi/XuanJiZi.exe` | 17229204 | `32310571faec3cba13700a2f3421080a151a87d4817e44a251794ae2b59defec` | 当前候选载荷（PyInstaller 6.22.3 onedir，712 文件 / 149,221,542 B，含应用图标 `static/icons/xuanjizi.ico`、`static/icons/icon-192.png` 与 OFL 字体）；`dist/installer/manifest-20261216r144.json` 的 `app_exe_sha256` 与之一致；r144 尚未实机验证 |
| `dist/installer/XuanJiZi-Setup-0.1.0-20261216r144.exe` | 54701567 | `59f051a77d5de060f76e4910019bca87c515c3e9fe94d463923d187decb15d13` | 标准变体（写 HKCU 卸载键）；r144 尚未实机验证 |
| `dist/installer/XuanJiZi-Setup-0.1.0-20261216r144-noreg.exe` | 54701565 | `1e7c1dddcb3752906ddcb0edc98a0f23d1b6ea10cfc51abaa3f97a975ecd651f` | 不写 HKCU 卸载键的测试变体；r144 尚未实机验证 |

> **工作区现状（2026-12-16，e721）**：`dist/XuanJiZi/` 是按 HEAD `f793b482`、工作树 0 脏具名重建的 **r144 候选**（712 文件 / 149,221,542 B；构后源码指纹比对 PASS，载荷内 SQLite 副产物与 `__pycache__` 计数均为 0；相对 r143 保全副本新增 2 个应用图标文件）。外备 7 件与 `SHA256SUMS.txt`（684 B）已复制至 `D:\XuanJiZi-Releases\20261216r144\` 并逐件复算 7/7 一致（不含 onedir 载荷）。
> 旧版身份均已降为保全：r143（本机实机链 e720）完整副本在 `dist/preserved/r143-20261216/payload/`（710 文件 / 149,043,995 B / `30697e5e…`，e721 按用户 m12604 授权在重建 r144 前保全），r142（本机实机链 e717）完整副本在 `dist/preserved/r142-20261215/payload/`（707 文件 / 127,856,640 B / `c2c8656f…`，e719 按用户 m12017 授权在重建 r143 前保全），r141（已签收 v1.0 路线 A 基线）完整副本在 `dist/preserved/r141-20261212/payload/`（706 文件 / 127,817,253 B / `a26d5942…`，e716 按用户授权在重建 r142 前保全），r140 完整副本在 `dist/preserved/r140-20261212/payload/`（706 文件 / 127,801,945 B / `da3c86c3…`，e712 按用户具名授权在重建 r141 前保全），r139 完整副本在 `dist/preserved/r139-20261211/payload/`（706 文件 / 127,783,452 B / `759b12ae…`，e711 按用户具名授权在重建 r140 前保全），r138 完整副本在 `dist/preserved/r138-20261210/payload/`（708 文件 / 127,747,120 B / `06348f93…`，e710 按用户具名授权在重建 r139 前保全），r137 完整副本在 `dist/preserved/r137-20261209/payload/`（708 文件 / 127,727,273 B / `7603c68d…`，e709 按用户具名授权在重建 r138 前保全），r136 完整副本在 `dist/preserved/r136-20261208/payload/`（708 文件 / 127,706,036 B / `490f8ad1…`，e706 按用户 m03473 授权在重建 r137 前保全），r135 完整副本在 `dist/preserved/r135-20261208/payload/`（733 文件 / 128,468,666 B / `50e043fe…`，因 R-16 复发与 R-93 作废），r126 完整 onedir 副本在 `dist/preserved/r126-20261117/payload/`（62,011,457 B / `491734fa…`），
> r131 只剩单件 exe 在 `dist/preserved/r131-20261203/payload/`（`_internal/` 已丢，不可运行）；r132 完整副本在 `dist/preserved/r132-20261203/payload/`（733 文件 / 128,468,665 B / `6bba3c0f…`），r133 完整副本在 `dist/preserved/r133-20261204/payload/`（421 文件 / 106,471,663 B / `7aa3dd70…`，混合树无效候选）。
> **r144 尚未实机验证；r143 已于 2026-12-16 完成本机实机链（e720：noreg/default 双变体安装→起窗→九项 v1.1 冒烟→随包字体真实 PDF 嵌入→卸载零残留；r142 的同类链见 e717）；干净 Windows 未验（R-P11-1）、未签名、R-P11-4 仍 open——r144 沿用 R-77 结案（e719）的两份 OFL 字体与许可，仍不得据此宣称已对外公开发布。**

`python scripts/verify_release_manifest.py` 对上述三件与清单一致时输出 `ALL PASS (0 warning(s))`（2026-12-16 e721 实测：0 failure / 0 warning）。

历史与保全（仅存档，不得分发；盘上已无的文件只写节选哈希）：

| 产物 | 大小 (B) | sha256 | 状态 |
|---|---|---|---|
| `dist/preserved/r143-20261216/payload/XuanJiZi.exe` | 17191699 | `30697e5e1d6c4204c343161476daf2d3db4b8d1cacb3643e828dfe7fa9075a92` | r143 载荷整套保全（710 文件 / 149,043,995 B；本机实机链 e720；含两份 OFL 字体与许可），已被 r144 取代 |
| `dist/preserved/r142-20261215/payload/XuanJiZi.exe` | 17191699 | `c2c8656f4308e8f41739296613e8aa8635a763ba9750cc530b027de890729f1d` | r142 载荷整套保全（707 文件 / 127,856,640 B；本机实机链 e717），已被 r143 取代 |
| `dist/preserved/r141-20261212/payload/XuanJiZi.exe` | 17179386 | `a26d5942bc3a0731bb93f558592f138a2b22e2f206cec6140dc4fdf890b788f0` | r141 载荷整套保全（706 文件 / 127,817,253 B；v1.0 路线 A 签收基线），工程候选已被 r142 取代 |
| `dist/preserved/r140-20261212/payload/XuanJiZi.exe` | 17176414 | `da3c86c3afe84dfccdee2cc379bf7293753e29591c824558e6da87abaff69d7f` | r140 载荷整套保全（706 文件 / 127,801,945 B），已被 r141 取代 |
| `dist/preserved/r139-20261211/payload/XuanJiZi.exe` | 17173977 | `759b12aed46d766570ed3f0f2d5e217f4badc2879d8e18bfeb57e351f8c12479` | r139 载荷整套保全（706 文件 / 127,783,452 B），已被 r140 取代 |
| `dist/preserved/r138-20261210/payload/XuanJiZi.exe` | 17163556 | `06348f93641909437bb2fddb4591f9d3420a57529d8c4405f5dae6175513c235` | r138 载荷整套保全（708 文件 / 127,747,120 B），已被 r139 取代 |
| `dist/preserved/r137-20261209/payload/XuanJiZi.exe` | 17159845 | `7603c68df0212466b8a77b9d1d342ad7607c047d6d51ee13605c0440b83d278b` | r137 载荷整套保全（708 文件 / 127,727,273 B；本机实机链 e708），已被 r138 取代 |
| `dist/preserved/r136-20261208/payload/XuanJiZi.exe` | 17157535 | `490f8ad181dcebb99c3b58d81634ec708039ad4d100c2bc1af2254f66182e071` | r136 载荷整套保全（708 文件 / 127,706,036 B），已被 r137 取代 |
| `dist/preserved/r135-20261208/payload/XuanJiZi.exe` | 17155971 | `50e043fec08c8fc7e3730157593f973ce81f3c82ad0834f82b26b9f35de50ade` | r135 载荷整套保全（R-16 复发 + R-93），已被 r136 取代 |
| `dist/preserved/r126-20261117/payload/XuanJiZi.exe` | 62011457 | `491734fa99c3d858423f1712b1da914141eb851aea2f6b497512c0af5ef9febe` | r126 交付载荷，已被 r132 取代 |
| `dist/installer/XuanJiZi-Setup-0.1.0-20261128r131-noreg.exe` | 46769068 | `e8ef106c5ae401a12a9a4ad6745095ea4134d4a205ec3d077a5088ceb018337b` | r131 测试变体（盘上仍在，未实机验证） |
| `dist/preserved/r131-20261203/payload/XuanJiZi.exe` | 18501705 | `c24cfdc538720da666275b856eea47e0361ba74d6be5593f08e5189e9cae7b03` | r131 单件载荷（`_internal/` 已丢，不可运行） |
| `XuanJiZi-Setup-0.1.0-20261027c.exe` | 89624884 | `c8b4bc9d…` | 已被 r126 取代（文件不在盘上） |
| `XuanJiZi-Setup-0.1.0-20261027d-noreg.exe` | 89624878 | `a6279b7b…` | 已被 r126 取代（文件不在盘上） |
| `XuanJiZi-Setup-0.1.0-20261026.exe` | 68917252 | `9d0300e2…` | **INVALID_DO_NOT_SHIP**：构建成功但运行即失败 |


## 2. 本机实测（r126 时代记录，2026-11-05；r132 未复测）

环境：Windows Server 2022 受管会话，`.venv` Python 3.14.6，Inno Setup 编译器 `iscc`（scoop shims）。

1. **构建**：`python -m PyInstaller app.spec --noconfirm` → `python installer/build_installer.py --version 0.1.0 --build-id 20261203r132 --variant both` → `python scripts/verify_release_manifest.py` ALL PASS。
2. **冻结电池**（`installer/frozen_battery.py`，对 r126 载荷）：11/11 PASS，覆盖 health、数据工具弹窗、前端接线、排盘、分析、PDF、档案、版本、审计、备份下载、命盘导出。
3. **打包 exe 浏览器冒烟**：真实 Chromium 对 `dist/XuanJiZi/XuanJiZi.exe` 8/8 PASS（页面标题、app.js 执行、弹窗、零控制台错误、零失败请求）。
4. **显式目录安装/卸载**（`/DIR` 指向工作区内目录）：安装 exit 0，Inno 日志记录 **659 条文件写入**；**开始菜单快捷方式未创建**（两个 Icon entry 因目录权限失败被 `/SUPPRESSMSGBOXES` 静默放行）——这是 e336 的勘误点，不能写成「装卸全 PASS」；卸载 exit 0，安装目录清空。

   > **勘误（2026-11-25，e532）**：用 r130 免注册变体在显式目录重做「安装 → 覆盖安装 → 卸载 → 再装」时，卸载 exit 0 后目录**仍留 1 个文件**（`unins000.exe`，4,465,142 B），再次运行卸载程序返回 rc=1；再装 exit 0。即「卸载后安装目录清空」至少对 r130 系不成立。残留原因与处置未定，登记为 R-60（open，待裁是改 Inno 卸载脚本还是写进用户文档接受）。
5. **默认目录安装**（`%LOCALAPPDATA%\Programs\XuanJiZi`）：2026-12-02 复测（e645/e646）标准变体 **exit 0**，HKCU 卸载项「玄机子 0.1.0-20261128r131」与开始菜单快捷方式齐备，图形窗口可启动，按"应用和功能"入口卸载 exit 0、目录零残留。此前 2026-11 记录的 `错误 5: 拒绝访问` 回滚出现在受限令牌会话中，不是安装器缺陷（R-P11-6 已结案）。
6. **覆盖升级**：先装 r125 到同一目录并写入数据，再用 r126 覆盖安装 → 覆盖安装 exit 0，旧数据仍可读，卸载后用户库 `bazi_data.db` 逐字节不变（16/16 检查，e335）。
7. **升级回滚与四类边缘场景**：`installer/rollback_scenario.py`（e85）与 `installer/edge_scenarios.py`（e83）为 2026-10-27 记录，**尚未在 r126 上重跑**。

## 3. 未验证（外部依赖）

- 未装 Python 的**干净 Windows**、普通用户下完整主流程：安装 → 首次配置（API Key）→ 新建命主 → 排盘 → 聊天分析 → 保存 → 导出 PDF → 重启读取同一已发布档案 → 备份恢复 → 升级（R-P11-1）。
- 「应用和功能」中的卸载入口（需 HKCU 写权限，R-P11-4）。
- 代码签名：当前 `signed=false`，如实记录，不做未签名冒充。
- 默认目录形态（`%LOCALAPPDATA%\Programs\XuanJiZi`）：2026-12-02 已验证安装/起窗/应用和功能卸载（e645/e646）；干净 Windows 主机上的同流程仍待外部条件（R-P11-1/R-P11-4）。

## 4. 复现步骤

```powershell
# 1) 先有 dist\XuanJiZi（PyInstaller onedir 产物，见 app.spec）
python -m PyInstaller app.spec --noconfirm --distpath dist --workpath build

# 2) 构建安装器（先暂存到 build\installer-stage 再调用 iscc，并写 dist\installer 下的 manifest）
python installer\build_installer.py --version 0.1.0 --build-id 20261203r132 --variant both

# 3) 发布门（清单声明的文件/目录、运行时闭包、工件身份、载荷新鲜度）
python scripts\verify_release_manifest.py

# 4) 装/卸驱动：每次都写 install-driver-<stamp>.json 回执（目标目录来源、退出码来源、实测 exe SHA、文件数、Inno /LOG）
python installer\install_driver.py --dry-run --setup dist\installer\XuanJiZi-Setup-0.1.0-20261203r132-noreg.exe
python installer\install_driver.py --setup dist\installer\XuanJiZi-Setup-0.1.0-20261203r132-noreg.exe --install-dir G:\project\agent\.tmp\install_verify --expect-regkey no
```

构建注意：`build\installer-stage\XuanJiZi` 会整体打包；若其中残留空 `tmp*` 目录（运行期临时目录），应先清理再构建，否则会进入安装载荷。另：`build_installer.py` 对同一 build-id 的重复构建默认拒绝（需 `--allow-rebuild`），这是 T8「一次构建」边界的机械约束。

## 5. 数据与隐私约定（已实测部分）

- 安装目录只放程序文件；用户库、资源、临时目录、MPL 缓存均落 `%LOCALAPPDATA%\XuanJiZi`。
- 卸载不删除用户资料：实测卸载后 `bazi_data.db` 哈希不变。
- 免管理员安装（`PrivilegesRequired=lowest`，默认装到 `%LOCALAPPDATA%\Programs\XuanJiZi`）。
