# P11 安装包与升级（执行记录）

- 建档：2026-10-22（原始内容为「准备清单，待执行」：当时 PyInstaller 未安装、未获打包授权）。
- 重写：2026-10-27（Round 56）——打包能力已具备，本机产出 lzma2 安装器并完成安装/卸载实测，本文档改为执行记录。
- **更新：2026-12-04（第 327 批，e694）——现行候选改为 r135**：r134 在 e692 因 R-16 作废（构建后另一会话于 15:19:40 改 `api_server.py`，载荷早于运行时源码；新增 R-92）；r135 在 71 个受控文件的字节 pin 下重建（构建前后 `bad=0`），只换 build-id、源码字节不变；R-16 于 e694 重绑身份后关闭。此前：
- **更新：2026-12-04（第 324 批，e691，m07030）——现行候选改为 r134**：r132（2026-12-03）在构建后被改写运行时源码、触发 R-16 作废；r133 因构建窗口内并发会话改写工作树而作废（R-91）；r134 按 71 个受控文件的字节 pin 重建（构建前后各校验一次、`bad=0`），只换 build-id、源码字节不变；2026-11-05 的 r126 与其实测记录降为历史/保全（见 §1 历史表）。
- 当前状态：**r135 已构建、`verify_release_manifest.py` ALL PASS（e694 重绑后 0 failure / 0 warning）；尚未在任何实机安装验证、未签名、未做安装→起窗→卸载循环**。r126 时代的实测（冻结电池 11/11、打包 exe 浏览器冒烟 8/8、r125→r126 覆盖升级 16/16）是该版产物的证据，不代表 r135；干净 Windows / 普通用户完整主流程、「应用和功能」卸载入口、代码签名仍未完成（残留 R-P11-1 / R-P11-4 / R-P11-6），r135 的实机复验仍未做（R-90）。
- 证据：r126 构建与安装链 `evidence/e330-t8-r126-candidate-rebuild.json`；冒烟 `evidence/e331-r126-packaged-browser-smoke.json`；覆盖升级 `evidence/e335-r125-to-r126-upgrade.json`；安装执行勘误 `r126-install-execution-errata-20261105.md`（e336）；默认目录失败的性质 `evidence/e332-r-p11-6-root-cause-narrowing.json`；r135 的构建与身份清单见 `evidence/e694-raw/build-r135.log`、`evidence/e694-raw/identity-manifest-v6.json`（r134 的 v5 清单留在 `evidence/e691-raw/identity-manifest-v5.json`）。

## 1. 现行产物（2026-12-04，build-id `20261204r135`）

| 产物 | 大小 (B) | sha256 | 说明 |
|---|---|---|---|
| 载荷 `dist/XuanJiZi/XuanJiZi.exe` | 17155971 | `50e043fec08c8fc7e3730157593f973ce81f3c82ad0834f82b26b9f35de50ade` | 当前候选载荷（PyInstaller 6.22.3 onedir，733 文件 / 128,468,666 B）；`dist/installer/manifest-20261204r135.json` 的 `app_exe_sha256` 与之相同 |
| `dist/installer/XuanJiZi-Setup-0.1.0-20261204r135.exe` | 45087915 | `a0e3d102dcf000491491312dc3d258457c408c33da1e94ecdfb9275d4b42e4e7` | 标准变体（写 HKCU 卸载键）；未在实机安装验证 |
| `dist/installer/XuanJiZi-Setup-0.1.0-20261204r135-noreg.exe` | 45087914 | `f0896864d03f5d7b57631d98d551cba4df757ac107f7bfc50d68283b9889d6d5` | 不写 HKCU 卸载键的测试变体；未在实机安装验证 |

> **工作区现状（2026-12-04，e694）**：`dist/XuanJiZi/` 是按字节 pin 的源码重建的 **r135 候选**（733 文件 / 128,468,666 B；构建窗口 HEAD `c59bd30e`、工作树无未提交源码）。
> 旧版身份均已降为保全：r126 完整 onedir 副本在 `dist/preserved/r126-20261117/payload/`（62,011,457 B / `491734fa…`），
> r131 只剩单件 exe 在 `dist/preserved/r131-20261203/payload/`（`_internal/` 已丢，不可运行）；r132 完整副本在 `dist/preserved/r132-20261203/payload/`（733 文件 / 128,468,665 B / `6bba3c0f…`），r133 完整副本在 `dist/preserved/r133-20261204/payload/`（421 文件 / 106,471,663 B / `7aa3dd70…`，混合树无效候选）。
> **r135 尚未在任何实机上安装复验，不得分发、不得据此宣称已验收。**

`python scripts/verify_release_manifest.py` 对上述三件与清单一致时输出 `ALL PASS (0 warning(s))`（2026-12-04 实测）。

历史与保全（仅存档，不得分发；盘上已无的文件只写节选哈希）：

| 产物 | 大小 (B) | sha256 | 状态 |
|---|---|---|---|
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
