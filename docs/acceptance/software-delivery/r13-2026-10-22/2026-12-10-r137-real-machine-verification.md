# r137 本机实机验证与 R-95 结案（2026-12-10，e708 / Round 410）

- 日期：2026-12-10（Asia/Shanghai）
- 事项：对 `20261209r137` 双变体做「安装 → 起窗 → 空四柱复现 → PDF 导出 → 卸载」本机实机链，并据此结案 R-95
- 执行方：DSH（本会话）
- 授权：用户明示口令「实机验 r137 并结 R-95」
- 证据目录：`evidence/e708-raw/`

## 1. 验证物件（构建身份）

| 产物 | SHA-256 | 字节 |
|---|---|---|
| `dist/XuanJiZi/XuanJiZi.exe` | `7603c68df0212466b8a77b9d1d342ad7607c047d6d51ee13605c0440b83d278b` | 17,159,845 |
| `XuanJiZi-Setup-0.1.0-20261209r137.exe` | `e6e3a82edaefd0486973eb4d95ea0f589b80b050bdf4bfbebd31e4808844ab7c` | 44,962,042 |
| `…-20261209r137-noreg.exe` | `b457726a87ae5083c6016b68e782b5615c0c02c98df85d95e9143c57a20f3ed4` | 44,962,040 |

安装前把安装器复制到 `C:\dsh_tmp\r137-{noreg,default}\` 并 `Unblock-File`（G: 盘直接 `Start-Process` 静默安装历史上 `rc=1`，e704 已记）。

## 2. 用户数据保护

- 基线：`%LOCALAPPDATA%\XuanJiZi\bazi_data.db` = 5,009,408 B / `6d6a9e8c0751895ea68d38103b85d3474db34727a82ead6382f2b579fd43a88a`，先做只读备份（同哈希、chmod 444）。
- 验证全程把 `LOCALAPPDATA` 重定向到仓库内 `.tmp/r95/{la,la2}`，真实库不参与。
- 结束后复算：字节与哈希与基线完全一致。

## 3. noreg 变体链

| 环节 | 结果 |
|---|---|
| 静默安装（`/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP- /DIR=C:\dsh_tmp\r137-noreg\app /LOG`） | EXIT=0；**710 文件 / 132,350,264 B** |
| 载荷 exe 身份 | `7603c68d…` / 17,159,845 B（与 dist 一致） |
| SQLite 运行时副产物 | 载荷内 `*.db-shm|*.db-wal|*.db-journal` = 0 |
| 开始菜单 | `…\Programs\玄机子\` 两个 lnk（各 915 B） |
| 卸载注册表键 | 0（`NoUninstallRegKey` 设计） |
| 起窗 | PID 25512 / HWND 2295306 / 标题 `玄机子 · 八字命理分析`；`/api/health` 200 `{"status":"ok","version":"1.0.0"}` |
| 远程调试 | `CDP /json/version` 200（`Edg/158.0.4370.61`），Playwright `connect_over_cdp` 可驱动真实窗口 |
| 静默卸载 | EXIT=0；安装目录、开始菜单组、进程、卸载键均归零 |

## 4. R-95 复现（行为级）

用重定向库造一条 `chart_data = {"four_pillars": {}}` 的命盘（`POST /api/chart` + `POST /api/charts/save`），刷新后读 DOM：

- `#bazi-table` 呈现空态「命盘四柱数据待生成 / 该档案缺少完整四柱排盘，可在左侧切换其他命主或重新添加排盘」；
- `console` 消息、`pageerror`、失败请求均为 0；
- `window.pywebview.api.save_file_base64` 与 `open_saved_file` 存在。

对照 e704（r136 载荷同数据）：报 `Cannot read properties of undefined (reading 'cang_gan')`。**修复在 r137 载荷上生效。**

## 5. PDF 导出链

- 接口段：`POST /api/analyze/pdf`（有效盘 5a3951107e9f）→ 作业 `1b8e1780ccb0` → `done`；下载 196,337 B、`%PDF-1.3`（`e3fd6d1a…`）。
- 桌面段：真实点击 `#report-pdf-btn` 弹出原生 `#32770`「另存为」（属 PID 25512）；保存后落盘 `D:\我的文档\Documents\玄机子命理报告_上海.pdf` = 220,428 B、`%PDF-1.3`、9 个页面对象（`f5c24f2c…`）；另存为路径由「最近使用」快捷方式 TargetPath 反查确认。
- 取消/不覆盖分支：已存在确认框答「否」后对话框关闭，JS 侧无 toast、按钮恢复 enabled、无 `pageerror`。

## 6. default 变体链

| 环节 | 结果 |
|---|---|
| 静默安装到默认目录 | EXIT=0；`%LOCALAPPDATA%\Programs\XuanJiZi` **711 文件 / 132,398,815 B**；exe `7603c68d…` |
| HKCU 卸载键 | `{8F3D2A1B-…}_is1`，`DisplayName=玄机子 0.1.0-20261209r137`、`InstallLocation`、`UninstallString` 齐备 |
| 起窗 | PID 24656 / HWND 19728198；监听 8000；`/api/health` 200；CDP 200 |
| 静默卸载（按 `UninstallString`） | EXIT=0；目录仅剩一个**安装前即存在**的 `.env`（377 B，2026-08-03，非安装器产物，按不删用户文件原则保留）；卸载键/快捷方式/进程/端口均归零 |

## 7. 开工时的既有环境状态（如实记录，非本轮产物）

安装前 `%LOCALAPPDATA%\Programs\XuanJiZi` 已存在一份完整 r136 default 安装（713 文件 / 132,592,041 B，`unins000` 时间戳 2026-12-09 10:49）。为让零残留判定有意义，用其自带卸载器静默卸载（EXIT=0，键与快捷方式消失，仅余上述 `.env`）。这说明 e704 当时的「默认目录零残留」在 2026-12-09 10:49 之后不再成立，但属本机环境后续又被安装过，不作为产品缺陷断言。

## 8. 结论与边界

- r137 双变体在本机完成安装→起窗→复现→PDF→卸载全链，**R-95 结案**（`resolved_by=["e708"]`）。
- R-95 的 `clear_when` 第二项（前端回归用例）现有实现仅为资产级断言（`tests/test_desktop_pdf_and_ui_workbench.py:136` 检查 `hasValidFourPillars` 与守卫表达式存在），未覆盖行为。为不把缺口写在「已结案」上，**另开 R-97**（非阻断，P11）跟踪行为级回归用例。
- 未验证：干净 Windows 虚拟机/他人机器（R-P11-1）、代码签名、多用户与升级路径、「应用和功能」卸载入口（R-P11-4）。
- 零残留结论仅覆盖安装器自身文件；用户目录中首次运行物化的 `resources/<hash>` 与 `bazi_data.db` 属运行时数据，不属卸载残留。

## 9. 执行与禁止范围

- 允许：静默安装/卸载 r137 双变体、重定向数据目录、真实点击 UI、Win32 消息驱动原生对话框、读写 `.tmp/` 下隔离目录。
- 禁止：分发该构建、宣称干净 Windows 已验证、以本机结论替代外部实机验收、修改产品源码。

## 10. 未决项与下一步

- R-97：补行为级前端回归用例（建议走既有 `tests/test_e2e.py` 的 `live_server` + Playwright 夹具）。
- 外部分发前仍需：外部安装包备份（`D:\XuanJiZi-Releases\20261209r137\` 已备 7 件，不含 onefile 载荷）与干净 Windows 实机（R-P11-1）。
