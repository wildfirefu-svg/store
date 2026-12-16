# r143 本机实机安装验证（noreg + default 双变体）

- **日期 / 执行机**：2026-12-16，WIN-EEP6N48S43B（本机）。
- **事项**：按用户指令（m12380）对 v1.1 候选 `20261216r143` 双变体安装器做真实安装 → 起窗 → 冒烟（含随包字体真实 PDF 导出核验）→ 静默卸载的完整闭环，并核对用户数据目录零污染。
- **结论**：r143 双变体本机实机链通过；随包字体 `XuanJiZi Sans` 在安装载荷的真实 PDF 中嵌入（无 SimHei/SimKai）；用户库全程逐字节不变；`R-P11-1`（干净 Windows）保持 open，仅追加 progress；R-77 已随 e719 结案，本批补实机 PDF 字体嵌入复核。

## 1. 验证物件（哈希复核）

| 件 | sha256 | bytes |
|---|---|---|
| `dist/installer/XuanJiZi-Setup-0.1.0-20261216r143.exe`（default） | `c2c60332ebf1971c9b92ba9ca8da65fda8cfa17b1250749f57c04d5997589a40` | 54,378,956 |
| `dist/installer/XuanJiZi-Setup-0.1.0-20261216r143-noreg.exe`（noreg） | `6271dd506bc819474508f9f2ebbb6fd662e793bc6a806d618092cb80c206830f` | 54,378,957 |

安装器复制到 `C:\dsh_tmp\r143-noreg\` 与 `C:\dsh_tmp\r143-default\` 并 `Unblock-File`（沿 G: 盘直跑 rc=1 的既有经验，e704/e708/e717 同款），复制件 SHA 复核一致。

## 2. 用户数据保护

- 全程通过隔离 `LOCALAPPDATA` 重定向（`.tmp/r143-verify/la-noreg`、`.tmp/r143-verify/la-default`）驱动安装实例，未触碰真实用户目录。
- 真实用户库 `%LOCALAPPDATA%\XuanJiZi\bazi_data.db`：验证前基线与终核一致——5,009,408 B / `758BAB6AE4B7A2FA80A70C1B8384A6F22697749D3943E3D2F73EEB143E6DB055`。

## 3. noreg 变体链

- 静默安装（`/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP- /DIR=C:\dsh_tmp\r143-noreg\app /LOG=…`）：EXIT=0；安装目录 712 文件 / 153,667,494 B（710 载荷 + `unins000.exe` 4,465,142 B + `unins000.dat` 158,357 B）；`XuanJiZi.exe` 17,191,699 B / `30697e5e…` 与 dist 一致；SQLite 副产物（`*.db-shm/-wal/-journal`）0；`unins000.exe` 在位；noreg 设计不写卸载注册表键；开始菜单「玄机子」组两个快捷方式（各 915 B）。
- 随包字体 4 件（`_internal\assets\fonts\`）哈希与 dist 一致：`xuanjizi-body.ttf` `a0252564…`、`xuanjizi-header.ttf` `705ef0f1…`、`LICENSE-NotoSansSC.txt` `7960e59e…`、`README.md` `908a1182…`。
- 起窗：隔离 LOCALAPPDATA，PID 15912 / HWND 1837372，标题「玄机子 · 八字命理分析」，仅监听 127.0.0.1:8000；`/api/health` → 200 `{"status":"ok","version":"1.0.0"}`；CDP 9336 连通（Edg/158.0.4370.61）。
- 冒烟：九项全部通过（CDP 9336 驱动真实安装实例，隔离库）：health 200；`/api/kb/search?q=财运` 200 results=10；干净页零 console/pageerror/requestfailed 且无 auth overlay；2028-02-04 15:28 边界盘 `solar_term_forecast` 警示；2000 正常盘无警示；乌鲁木齐真平太阳时对比 `identical=False`（时柱 辛卯 vs 壬辰）；R-95 空 `four_pillars` 空态「命盘四柱数据待生成」且零错误；PDF 作业 done，下载 195,876 B `%PDF-1.3` 6 页，BaseFont 仅 `/MPDFAA+XuanJiZiSans` 与 `/MPDFAA+XuanJiZiSansBold`，无 SimHei/SimKai，页 1 中文可提取。
- 卸载（`unins000.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART`）：EXIT=0；安装目录、开始菜单组、注册表卸载键、进程、桌面/启动项全零；`C:\dsh_tmp\r143-noreg\` 仅剩本方复制件与 `install.log`（非应用残留）。

## 4. default 变体链

- 前置：`%LOCALAPPDATA%\Programs\XuanJiZi\` 仅存预存 `.env`（377 B，mtime 2026-08-03 16:04，用户手工文件、非安装器产物，按不删用户文件原则保留）；HKCU 卸载键不存在。
- 静默安装：EXIT=0；目录 713 文件 / 153,716,401 B（710 载荷 + `unins000.exe/dat` + 预存 `.env`）；`XuanJiZi.exe` `30697e5e…` / 17,191,699 B 与 dist 逐字节一致；SQLite 副产物 0；字体 4 件哈希一致；HKCU `{8F3D2A1B-7C4E-4B59-9A20-6E1C5D2B7A44}_is1` 字段齐全（DisplayName=玄机子 0.1.0-20261216r143、InstallLocation、`UninstallString` 带引号、`QuietUninstallString` 带 /SILENT）；开始菜单组两个快捷方式（各 1,298 B）。
- 起窗：隔离 LOCALAPPDATA，PID 23372；`/api/health` 200；`/api/kb/search?q=财运` 200（3,111 B）；隔离数据目录物化（`la-default` 含 XuanJiZi）。窗口标题未通过 ProcessStartInfo 句柄取到（脚本采集限制），起窗由 health 200 + 隔离目录物化 + KB 检索证明，如实记录。
- 卸载：按 `UninstallString` 去引号静默卸载 EXIT=0；目录仅剩预存 `.env`（非安装器产物）；开始菜单组、HKCU 键、进程、桌面快捷方式全零。

## 5. 过程记录（如实）

- step2 载荷对比脚本 `Measure-Object { $_.len }` 写法报 PSArgumentException（仅总数输出缺字节数），不影响逐文件比对：安装目录与 dist 0 缺失、0 大小差异，差异仅 `unins000.exe/dat`。
- 为运行 WebView2 CDP，按 r137/r142 先例在起窗时外部注入 `WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS=--remote-debugging-port=9336`；载荷本体 `desktop_app.py` 的 `webview.start(debug=False)` 未改。
- 验证脚本均以 UTF-8 BOM + CRLF 落盘后由 PowerShell 5.1 运行（含中文路径的脚本无 BOM 会按 ANSI 读乱码，既有纪律）。

## 6. 结论边界

- 本验证仅覆盖本机（WIN-EEP6N48S43B）双变体静默安装/卸载闭环与 v1.1 功能冒烟 + 随包字体 PDF 嵌入。
- 未覆盖：干净 Windows / 普通用户（`R-P11-1` 保持 open，仅追加 progress）、代码签名（signed=false）、「应用和功能」卸载入口（`R-P11-4`）、多用户与升级路径。
- 不得据此宣称 r143 已对外公开发布。

## 7. 执行与禁止范围

- 执行：双变体安装/起窗/冒烟/卸载、隔离数据目录、用户库哈希前后核对、证据落盘（`evidence/e720-raw/`）、本裁定文件与台账第 353 批（e720 / round 422）。
- 禁止：不改产品源码、不改门禁判据、不动已签收 `origin/lead-w18-20261208`、不删用户预存 `.env`。
- 本批未提交未推送（提交须用户明示）。

## 8. 未决项与下一步

- `R-P11-1`（干净 Windows）、`R-P11-4`、代码签名、W-18 受信渠道二选一保持 open。
- 下一步：跑 63 门电池并登记 `battery-e720`；若用户明示则提交推送本批台账改动。
