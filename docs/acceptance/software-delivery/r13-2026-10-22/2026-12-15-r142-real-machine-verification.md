# r142 本机实机安装验证（noreg + default 双变体）

- **日期 / 执行机**：2026-12-15，WIN-EEP6N48S43B（本机）。
- **事项**：按用户指令复刻 e704/e708 既定流程，对 v1.1 候选 `20261215r142` 双变体安装器做真实安装 → 起窗 → 冒烟 → 静默卸载的完整闭环，并核对用户数据目录零污染。
- **结论**：r142 双变体本机实机链通过；用户库全程逐字节不变；`R-P11-1`（干净 Windows）保持 open，仅追加 progress。

## 1. 验证物件（哈希复核）

| 件 | sha256 | bytes |
|---|---|---|
| `dist/installer/XuanJiZi-Setup-0.1.0-20261215r142.exe`（default） | `4677e7f877366b0fe865dceac8a59f98e01559d00bb89e6b35d97846de7f7a01` | 45,018,119 |
| `dist/installer/XuanJiZi-Setup-0.1.0-20261215r142-noreg.exe`（noreg） | `64f578ab60368915a8d246f8a960394de78fe4ab2c4b75ed037b74282b7cc061` | 45,018,112 |

安装器复制到 `C:\dsh_tmp\r142-noreg\` 与 `C:\dsh_tmp\r142-default\` 并 `Unblock-File`（沿 G: 盘直跑 rc=1 的既有经验，e704/e708 同款），复制件 SHA 复核一致。

## 2. 用户数据保护

- 全程通过隔离 `LOCALAPPDATA` 重定向（`.tmp/r142-verify/la-noreg`、`.tmp/r142-verify/la-default`）驱动安装实例，未触碰真实用户目录。
- 真实用户库 `%LOCALAPPDATA%\XuanJiZi\bazi_data.db`：验证前基线与终核一致——5,009,408 B / `758BAB6AE4B7A2FA80A70C1B8384A6F22697749D3943E3D2F73EEB143E6DB055`。

## 3. noreg 变体链

- 静默安装（`/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP- /DIR=C:\dsh_tmp\r142-noreg\app /LOG=…`）：EXIT=0；Inno 日志（264,600 B）随批登记（`evidence/e717-raw/install-noreg.log`）；`unins000.exe` 在位；noreg 设计不写卸载注册表键。
- 起窗：隔离 LOCALAPPDATA，PID 10564 / HWND 17566912，标题「玄机子 · 八字命理分析」，仅监听 127.0.0.1:8000；`/api/health` → 200 `{"status":"ok","version":"1.0.0"}`。
- 冒烟：九项 v1.1 功能 9/9 ALL_PASS（CDP 9335 驱动**真实安装实例**，隔离库 `la-noreg`）：含「停止生成」流式中断（v1.1 新链路 + `api.js` `cancelReader()` 修复的首次载荷级验证）、校验未通过原因与重试、节气/时辰边界警示（库内 2028 边界盘真实渲染「⚠ 出生时间距节气…」警示条）、真/平太阳时对比、「古籍原句」开关、PDF 排版与目录书签（PDF 产物 190,608 B，随批登记 `evidence/e717-raw/api-report.pdf`）；`/api/kb/search?q=财运` 200 非空。
- 卸载（`unins000.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART`）：EXIT=0；安装目录、开始菜单组、桌面/启动项、进程全零；`C:\dsh_tmp\r142-noreg\` 仅剩本方复制件 `setup-noreg.exe` 与 `install.log`（非应用残留）；注册表仅剩 1 个当时仍在位的 r141 default 卸载键（随后由 default 链前置步骤卸载，非 noreg 残留）。

## 4. default 变体链

- 前置：发现本机存在既有 r141 default 安装（`%LOCALAPPDATA%\Programs\XuanJiZi\`），按其 `UninstallString` 静默卸载（EXIT=0）；目录仅剩预存 `.env`（377 B，mtime 2026-08-03 16:04，用户手工文件、非安装器产物，按不删用户文件原则保留）。
- 静默安装（`/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP- /LOG=…`）：EXIT=0；`XuanJiZi.exe` SHA `c2c8656f4308e8f41739296613e8aa8635a763ba9750cc530b027de890729f1d` / 17,191,699 B 与 dist 载荷逐字节一致；DEF_FILES=710（707 载荷 + `unins000.exe/dat` + 预存 `.env`）；载荷内 SQLite 副产物（`*.db-shm/-wal/-journal`）计数 0；HKCU `{8F3D2A1B-7C4E-4B59-9A20-6E1C5D2B7A44}_is1` 字段齐全（DisplayName=玄机子 0.1.0-20261215r142、InstallLocation、`UninstallString` 带引号、`QuietUninstallString` 带 /SILENT）；开始菜单「玄机子」组两个快捷方式（各 1,298 B）。
- 起窗：隔离 LOCALAPPDATA，PID 21536；`/api/health` 200；`/api/kb/search?q=财运` 200（3,111 B）；隔离数据目录物化（`la-default` 含 XuanJiZi）。窗口标题未通过 ProcessStartInfo 句柄取到（脚本采集限制），起窗由 health 200 + 隔离数据目录物化 + KB 检索证明，如实记录。
- 卸载：杀进程（杀后 8000 端口 FREE）后按 `UninstallString` 卸载 EXIT=0；目录仅剩预存 `.env`（非安装器产物，载荷清单 707 件无 env）；开始菜单组、HKCU 键、进程、桌面快捷方式全零。

## 5. D: 外备收口复核

`D:\XuanJiZi-Releases\20261215r142\` 8 件（7 产物 + `SHA256SUMS.txt` 684 B）逐件复算一致：双安装器 `4677e7f8…` / `64f578ab…`、identity-manifest-v13.json（12,371 B）、manifest 双件、release-manifest.json（54,583 B）、source-identity.json（7,647 B）、SHA256SUMS.txt（684 B）。e716 暂存回执 `evidence/e716-raw/backup-r142-staging.json` 的 `pending_user_copy` 状态被实际复制取代，e717 批如实更新各滚动文档表述。

## 6. 过程记录（如实）

- 验证脚本 step6 首版 PowerShell `ArgumentList` 拼接缺陷（`'/LOG=' + (Join-Path …)` 数组内 `+` 被参数绑定器当位置参数，报 `A positional parameter cannot be found that accepts argument '+'`）导致一次运行失败，属**验证脚本问题非产品缺陷**，字节级修复后重跑成功；r141 的卸载在该失败运行中已先行完成。
- 三段执行脚本均以 UTF-8 BOM + CRLF 落盘后由 PowerShell 5.1 运行（无 BOM 的中文路径脚本会按 ANSI 读乱码，既有纪律）。

## 7. 结论边界

- 本验证仅覆盖本机（WIN-EEP6N48S43B）双变体静默安装/卸载闭环与 API 冒烟。
- 未覆盖：干净 Windows / 普通用户（`R-P11-1` 保持 open，仅追加 progress）、代码签名（signed=false）、「应用和功能」卸载入口（`R-P11-4`）、OFL 随包字体（`R-77`）、多用户与升级路径、`R-97` 行为级回归用例。
- 不得据此宣称 r142 已对外公开发布。

## 8. 执行与禁止范围

- 执行：双变体安装/起窗/冒烟/卸载、隔离数据目录、用户库哈希前后核对、证据落盘（`evidence/e717-raw/`）、本裁定文件与台账第 350 批（e717 / round 419）。
- 禁止：不改产品源码、不改门禁判据、不动已签收 `origin/lead-w18-20261208`、不删用户预存 `.env`。
- 本批未提交未推送（提交须用户明示）。

## 9. 未决项与下一步

- `R-P11-1`（干净 Windows）、`R-P11-4`、`R-77`、`R-97`、签名保持 open。
- 下一步：跑 63 门电池并登记 `battery-e717`；若用户明示则提交推送本批台账改动。
