# 干净 Windows 操作包（R-P11-1 / R-P11-4，M2 场景）

- 日期：2026-10-27（Round 70 初版；**Round 76 双轨改写**，r71 §4：主验收轨无 Python、无开发依赖；frozen_battery 定位仓库 dist 载荷、不测安装后 exe，移入诊断轨并限另机）
- 依据：r67 裁定 §4（干净 Windows 不外推本机结论）；r71 主裁定 §4（双轨退回）；residue `R-P11-1`（干净 Windows/M2）、`R-P11-4`（HKCU/Add-Remove 正常用户环境）。
- 性质：**外部执行操作手册**。执行人为具备一台干净 Windows 机器的用户或受托人；本会话（开发机）不得代替其结论。

## 轨道划分（r71 §4）

| 轨道 | 机器要求 | 覆盖内容 | 产出 |
| --- | --- | --- | --- |
| **A 主验收轨** | 干净 Windows，**无 Python/无 git/无开发工具链** | 安装器双变体、GUI 启动、排盘主流程、PDF、Add/Remove、卸载保留用户数据 | 验收判定（R-P11-1/R-P11-4 关闭证据） |
| **B 诊断轨（可选）** | 另一台机器（或同机事后），需 Python 3.11+ 与仓库工作树 | frozen_battery（对**仓库 dist 载荷**）、edge_scenarios、rollback_scenario | 诊断数据；**不构成主验收判定** |

B 轨结论只描述"交付载荷在受控复现下的行为"，不外推到 A 轨安装环境。

## 1. 环境要求（A 轨）

- Windows 10 21H2+ 或 Windows 11，x64，**全新或仅装日常软件**；装了 Python/开发工具即转 B 轨机器处理，A 轨需另找干净机。
- 普通用户账户（允许 UAC），不是服务/自动化会话令牌——e84 已证自动化会话 HKCU 写入被拒属环境限制，本包正是为在正常用户环境复核 R-P11-4。
- 磁盘可用 ≥2 GB；无 8000/8001 端口占用计划（安装器与应用均用动态端口，此条仅记录基线）。

## 2. 传输物与完整性核验（A 轨执行前冻结）

| 文件 | 用途 | SHA-256 |
| --- | --- | --- |
| `dist/installer/XuanJiZi-Setup-0.1.0-20261027r66.exe` | 标准安装器 | `d79ff9ad729c417b1908db21b1381ca6bdb1a2aee8f2f3bb68238e1fee79b6d0`（release-manifest.json 当前 `installer` 区块） |
| `dist/installer/XuanJiZi-Setup-0.1.0-20261027r66-noreg.exe` | 免注册变体 | `6ab06c2bbc450bfd73c3eb2bb16763be0b4ed043d38f9dce42ef96b09a64b27a`（release-manifest.json 当前 `installer` 区块） |

以上哈希与 Round 76 改写日 release-manifest.json 一致；若交付前载荷再重建，以届时 manifest 为准并替换本表。

核验命令（PowerShell，无需 Python）：

```powershell
Get-FileHash .\XuanJiZi-Setup-0.1.0-20261027r66.exe -Algorithm SHA256
Get-FileHash .\XuanJiZi-Setup-0.1.0-20261027r66-noreg.exe -Algorithm SHA256
```

任一不匹配 → 停止，不得继续（传输损坏或版本不符）。

## 3. A 轨执行步骤（每步记录：命令/点击路径、退出码或现象、截图）

1. **标准安装器**：双击 `XuanJiZi-Setup-0.1.0-20261027r66.exe`，默认目录安装。
   - 预期：安装完成无错误；桌面/开始菜单出现入口；**"设置 → 应用 → 已安装应用"出现 XuanJiZi 条目**（R-P11-4 核心项，本机无法验证，须截图）。
   - 启动应用 → 桌面窗口出现；浏览器打开 `http://127.0.0.1:<端口>/api/health`（端口见应用日志或任务管理器命令行）返回 200。
   - 主流程：录入出生资料 → 排盘 → 生成分析 → 导出/下载 PDF 报告并确认可打开。
   - 关闭应用 → "设置 → 应用"卸载 → 记录卸载向导全程；重装后确认**用户数据保留行为**并记录（卸载保留用户档案为既定设计，重装核对即验证保留）。
2. **免注册变体**：安装 `…r66-noreg.exe` → 同样安装/启动/排盘/卸载循环。
   - 预期：功能同上；差异仅在无 Add/Remove 注册（设计内，须在"已安装应用"确认**无**条目并记录）。

A 轨判定即 R-P11-1/R-P11-4 验收判定；任何一步失败按 §5 判读。

## 4. B 轨执行步骤（可选，另机；需 Python 与仓库工作树）

```powershell
py -3.11 -m venv .venv; .\.venv\Scripts\pip install -r requirements-dev.txt
# 冻结电池：定位仓库 dist\XuanJiZi\XuanJiZi.exe（交付载荷），非安装后 exe
.\.venv\Scripts\python.exe installer\frozen_battery.py
# 四边缘场景（r66 载荷复跑）
.\.venv\Scripts\python.exe installer\edge_scenarios.py --installer .\XuanJiZi-Setup-0.1.0-20261027r66-noreg.exe --out e83r66-diag.json
# 回滚场景（需 v1、v2 两个安装器同目录；单版升级链可 SKIPPED 并说明）
.\.venv\Scripts\python.exe installer\rollback_scenario.py --installer .\XuanJiZi-Setup-0.1.0-20261027r66-noreg.exe --old-installer .\<v1 旧版 noreg 安装器> --out e85r66-diag.json
```

- 预期：电池 11/11 checks true（e94 判据）；边缘 16/16（e83 判据）；回滚 16/16（e85 判据），均 exit 0。
- 判读归 B 轨诊断数据；**不得**据此替 A 轨作验收判定。

## 5. 判读与上报

- **产品缺陷**（需报告）：安装/卸载异常退出、health 不通、排盘/PDF 主流程失败、Add/Remove 无条目（标准变体）、卸载后用户数据丢失。
- **环境限制**（不判产品缺陷，报告注明）：UAC 拒绝、杀软拦截（附截图）、端口被企业策略保留（错误 10013 类）。
- 上报材料：A 轨每步退出码/截图（含 Add/Remove 截图）为主；B 轨 JSON/日志为辅。登记为 R-P11-1/R-P11-4 关闭证据时**仅引用 A 轨**。
- 本包本身不修改产品；若执行中发现缺陷，按 r67 §6 流程回本目标处理，不在干净机上现场修。

## 6. 修订 v2（2026-10-28，r81 §5③：A 轨补齐四项验证步骤；本节替代 §3 中对应简化项，原 §3 保留）

> 本节为**无 Python 的纯人工步骤**。每步仍按 §3 记录命令/点击路径/退出码/截图。
> 判读沿用 §5：产品缺陷 vs 环境限制；UAC/杀软异常**先截图留证**（含弹窗全文、事件查看器
> `Windows 日志 → 应用程序` 对应时刻记录），再按 §5 归类，不预判、不免责。

### 6.1 安装后 exe 身份核验（A1）

每版安装完成后（两变体各一次）：

```powershell
Get-Item "$env:LOCALAPPDATA\XuanJiZi\XuanJiZi.exe" | Select-Object FullName, Length, LastWriteTime
Get-FileHash "$env:LOCALAPPDATA\XuanJiZi\XuanJiZi.exe" -Algorithm SHA256
```

- 记录：完整路径、字节数、SHA-256（小写十六进制）。
- 对照值（r66 载荷）：`20296b297db45513d31958e80fa940fd82c2dd2e659cddc3b4d7b01ceb184f17`
  （61,992,888 B）。20261023 旧版以传输清单（§2）登记值对照。
- 不一致＝产品缺陷（装错载荷）；无法读取＝先记录 `icacls "$env:LOCALAPPDATA\XuanJiZi"` 输出。

### 6.2 重启读取/复用（A2）

1. 排盘并生成至少 1 份档案（记录档案标识，如出生时间）。
2. **重启 Windows**（非仅关闭应用窗口）。
3. 重新启动应用：档案列表原样可读；新建第 2 份档案成功。
4. 记录：重启前后档案数、读取结果、新建结果（截图）。
5. 失败＝产品缺陷（含"重启后档案丢失/空白"）；端口异常按 §5 环境限制归类并附日志。

### 6.3 备份与恢复（A3，纯 GUI/系统 PowerShell）

1. 应用内：数据工具 → **备份下载**，浏览器保存 `.db` 文件；记录文件大小。
2. PowerShell 核验：

```powershell
Get-FileHash .\bazi-backup-<时间戳>.db -Algorithm SHA256
```

3. 应用内：数据工具 → **恢复上传**，选择该 `.db`；确认提示成功。
4. 核对：恢复后档案列表与备份前一致；导出 PDF 仍可打开。
5. 故意选一个非数据库文件（如 `.txt`）再试恢复：**应被拒绝且原数据不受影响**（记录提示文案）。

### 6.4 真实两版升级（A4）

1. 安装 §2 清单中 **20261023 旧版**（noreg）→ 建档案 A → 记录。
2. 不卸载，直接安装 **r66 新版**（noreg）→ 启动。
3. 核对：档案 A 可读（截图）；新建档案 B 成功；§6.1 的 Get-FileHash 值切换为 r66 对照值。
4. 记录：升级安装器退出码/向导提示；两版 exe 哈希对照表。

### 6.5 未完成项分别记录

- 每一小节独立记录"完成/未完成+原因"；未完成不阻断其他小节上报。
- 本机/本包执行人**不做** B 轨；B 轨 JSON 仅作辅助参考（§4）。
- 全部记录汇总为 R-P11-1 / R-P11-4 关闭证据时**仅引用 A 轨本节**。

## 7. 修订 v3（2026-10-28，r85 §4：Windows 复核整改；本节替代 §2/§5/§6 对应缺口项，历史原文保留）

> r85 Windows 复核缺口：①§2 清单缺 20261023 旧版安装器身份（文件+SHA+安装后旧 exe SHA）；
> ②§6.2 缺正式分析跨重启复用；③四边缘与升级中断/回滚缺无 Python 分项；④§5 预设免责
> 与 §6「不预判不免责」表述冲突。

### 7.1 §2 清单补旧版身份（A4 前置）

§2 传输物表追加一行（执行前同样 Get-FileHash 核验）：

| 文件 | 用途 | SHA-256 |
| --- | --- | --- |
| `dist/installer/XuanJiZi-Setup-0.1.0-20261023-noreg-nocomp.exe` | 旧版安装器（A4 升级链起点） | `45729548a59fdd47e53884e3a28f45e45b5dea6e7138e1160d8efe8ac83de67c`（174,103,317 B） |

并补**安装后旧 exe SHA** 步骤：A4 第 1 步（旧版安装完成、启动应用前）先执行 §6.1 同款
`Get-FileHash "$env:LOCALAPPDATA\XuanJiZi\XuanJiZi.exe"`，把该哈希记为
`old_installed_exe_sha`（A4 判定素材之一；旧版载荷无单一官方对照值，以实测+e112 开发机
旁证为准，不一致时先记录再判读）。

### 7.2 §6.2 补：跨重启复用的正式分析口径

A2 重启后除档案读取外，追加两项记录（均为无 Python 的系统命令/资源管理器）：

1. `dir "%LOCALAPPDATA%\XuanJiZi"`（重启前、重启后各一次）：记录文件清单差异；
   正式判据＝重启后用户数据库（`data\bazi.db` 同目录族）存在且字节数不减，档案列表
   可读。
2. 记录复用载体结论一行：数据复用来源是 `%LOCALAPPDATA%` 下的用户库文件（而非安装
   目录或注册表）；若档案丢失，报 `dir` 两份清单＋截图＝产品缺陷，不得以"缓存未写盘"
   类猜测结案。

### 7.3 四边缘与升级中断/回滚的无 Python A 轨分项（补充 §6；均为可选分项，逐项独立记录）

| 分项 | 无 Python 步骤 | 通过判据 |
| --- | --- | --- |
| E-A 中文+空格路径 | 安装器自定义目录填 `D:\测试 玄机子\` → 启动 → 排盘 → 卸载 | 安装/启动/排盘/卸载全程无错误；卸载后该目录删除或仅剩卸载器临时项 |
| E-B 升级中断 | A4 第 2 步安装 r66 向导进行中任务栏强制结束安装进程 → 重新完整安装 | 重装后应用可用、档案 A 保留；记录中断时刻提示 |
| E-C 端口占用 | `netsh interface ipv4 show excludedportrange protocol=tcp` 记录保留段（如 8000）→ 启动应用 | 应用改用动态端口正常启动（health 200）；启动失败日志原文留存 |
| E-D 只读目录 | 对安装目录父级 `attrib +R` → 启动排盘 → 记录 → 恢复 `attrib -R` | 应用不向安装目录写运行数据（运行期 dir 清单零新增）；用户数据仍写 `%LOCALAPPDATA%` |
| E-E 回滚旧版 | A5 之后不装新版、手工把安装目录还原为旧版（需备份旧版安装目录副本，见下） | 旧 exe 可启动且档案 A/B 可读（用户库在 LOCALAPPDATA，不受影响） |

E-E 前置：A4 第 1 步完成后、升级前，将安装目录整体复制到 U 盘/第二目录（`robocopy
"%LOCALAPPDATA%\.." "<备份盘>\v1_app" /E`——按实际安装路径调整；标准变体默认装在
`%LOCALAPPDATA%\Programs\XuanJiZi`，以实际为准记录路径）。

### 7.4 §5 免责口径修正（与 §6 冲突消除）

- §5"环境限制（不判产品缺陷）"**不是免责通道**：每一项环境限制归类都必须同时附
  （a）现象截图/错误原文（b）事件查看器对应时刻记录（c）同类操作在无该环境因素的
  场景下成功的对照记录；三者缺一＝按"未定性"上报，不得自归类为环境限制。
- 环境限制归类仅对**当次具体失败**生效，不得外推为"整轮免验"；B 轨发现的疑似产品
  缺陷一律照常上报（§5 第 1 条优先）。

### 7.5 工具侧同步变更（B 轨诊断轨备注）

`installer/a_track_verification.py` 已按 r85 §4 安全化（e119）：主入口在任何副作用前
完成 base/out/安装器身份/载荷 SHA 全部校验；拒绝任何已存在 base（marker 不再放行，
**每次运行必须给全新 --base**）；拒绝 junction/symlink 重解析点；进程管理仅限本次运行
启动的进程树（不再做镜像名全局清扫）。B 轨复跑时旧 base 需换新目录名。



> r96 Windows 复核缺口：①§6.1/§7.1 安装后 exe 路径错误；②§7.2 用户库路径与复用判据错误；
> ③e112 旧 exe 观测对照未列明来源；④E-C 未用专用测试进程实际占用端口；⑤E-D attrib +R
> 不构成写拒绝（审核探针复现）；⑥E-E robocopy 示例危险（`%LOCALAPPDATA%\..`）。

### 8.1 安装后 exe 与用户库路径（修正 §6.1/§7.1）

- **安装后 exe 路径**＝`%LOCALAPPDATA%\Programs\XuanJiZi\XuanJiZi.exe`
  （installer/xuanjizi.iss:21 `DefaultDirName={localappdata}\Programs\XuanJiZi`；标准变体
  默认值，自定义安装以实际目录为准并记录）。§6.1 的 Get-Item/Get-FileHash/icacls 一律
  使用该路径；`%LOCALAPPDATA%\XuanJiZi` 是**用户数据目录**（无 exe）。
- **用户库**＝`%LOCALAPPDATA%\XuanJiZi\bazi_data.db`（user_data.default_db_path）；
  备份在 `%LOCALAPPDATA%\XuanJiZi\backups\`；打包资源释放到
  `%LOCALAPPDATA%\XuanJiZi\resources\<exe身份目录>\`（`.complete` 标记）。不存在
  `data\bazi.db` 路径。
- **旧 exe 观测对照**：`255087d3e978d40ec09e1f0d764d5552b438bce1d626de4d5b4d3c68f6fc501d`
  为 e112 在**开发机**实测的 20261023 旧版安装后 exe SHA（观测旁证，非官方对照值）。
  干净机上以 `old_installed_exe_sha` 实测为准；与该值不一致时记录差异并按传输清单
  （§2）核验安装器身份后再判读，不得直接判缺陷。

### 8.2 跨重启复用判据（修正 §7.2）

正式判据＝**同一档案标识（archive_id）**：重启前记录档案列表中的档案标识（应用内可见
的 ID/出生时间+性别+历法），重启后经**同一入口**（应用 GUI 档案列表→详情）读取，核心
结论（四柱/大运起运）一致。`bazi_data.db` 字节数不减仅作辅助观察，**不构成复用判据**
（应用正常运行也会写库导致字节变化；字节减少才需另查）。

### 8.3 E-C 端口占用（修正 §7.3）：专用测试进程实际占用

1. 开一个 PowerShell 窗口（专用测试进程）执行：
   `$l=[System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback,8000); $l.Start(); Start-Sleep 600`
2. 验证占用生效：`Get-NetTCPConnection -LocalPort 8000 -State Listen`（记录 PID，截图）。
3. 启动应用：记录健康端口（日志/任务管理器命令行）；预期改用动态端口正常启动。
4. 释放：关闭该监听窗口（或 `Stop-Process -Id <PID>`），再启动应用应回到默认端口。
5. 启动失败时保留日志原文（§5 环境限制三证）。

### 8.4 E-D 只读目录（修正 §7.3）：先验证写拒绝真实生效

`attrib +R` 不构成对目录的写拒绝（审核探针复现：+R 目录内仍可创建新文件）。改为：

1. 先在可恢复专用目录验证拒绝手段生效：`mkdir %TEMP%\xjz-deny-probe` →
   `icacls %TEMP%\xjz-deny-probe /deny "%USERNAME%:(W)"` → `echo probe > %TEMP%\xjz-deny-probe\f.txt`
   **必须失败**（截图；不失败则 E-D 记「本机环境无法构造写拒绝，未执行」并停止该分项）。
2. 对安装目录 `%LOCALAPPDATA%\Programs\XuanJiZi` 施加同款 `icacls /deny`
   （施加前先 `icacls` 输出备份原 ACL）。
3. 启动应用 → 排盘 → 记录（预期：应用不向安装目录写运行数据，用户数据仍写
   `%LOCALAPPDATA%\XuanJiZi`，运行期安装目录 dir 清单零新增）。
4. 恢复：`icacls "%LOCALAPPDATA%\Programs\XuanJiZi" /remove:d "%USERNAME%"` →
   用 `echo probe` 验证写已恢复 → 删除 %TEMP% 探针目录。

### 8.5 E-E 回滚备份命令（修正 §7.3 robocopy 危险示例）

`robocopy "%LOCALAPPDATA%\.." "<备份盘>\v1_app" /E` 会复制**整个 LOCALAPPDATA 父目录**，
禁止使用。正确命令（源=实际安装目录，逐字确认后再执行）：

```bat
robocopy "%LOCALAPPDATA%\Programs\XuanJiZi" "<备份盘>\v1_app" /E
```

执行前 `dir /b "%LOCALAPPDATA%\Programs\XuanJiZi"` 确认源目录内容为应用文件
（XuanJiZi.exe、_internal 等）方可运行。

### 8.6 登记口径

E-A/E-B/E-C/E-D/E-E 与 A4 升级中断：**逐项独立记录；未执行保持未完成**，不得以
「本机已过」外推。干净机回执中未出现的分项一律按未执行对待（R-P11-1 关闭只认 A 轨
实际回执）。


## 修订 v5（2026-10-28，e124 §3）—— 复用判据分列/E-C 采证/E-D 单 shell/E-E 接续分列

状态：prepared（操作材料修订；干净机回执仍未发生，未执行项不因材料改绿）。

### 9.1 跨重启复用判据 v2（替代 §8.2：分列「旧版本读取」与「同条件请求复用」）

前置：先在 A 轨产出**一份已发布合成资料分析**并登记：完整 archive_id（PowerShell
`Invoke-RestMethod http://127.0.0.1:<port>/api/archives` 取完整值，或明确 UI 后缀核对范围）、
分析版本、主题/年份、实际分析结论摘要。出生资料/四柱仅辅助核对，**不构成复用判据**。

重启后两步分列记录：

1. **旧版本读取**：档案列表→详情打开上述 archive_id，可读且内容与登记一致
   （`static/app.js` _openArchiveVersion 路径；仅证明旧档案可读）。
2. **同条件请求复用**：从**原分析入口**以完全相同条件（同出生资料/同主题/同年份）再次
   请求分析，核对：`reused=True`（`api_server.py` 同条件查找路径）、界面「复用已发布档案」
   标记与 ID 后缀（`static/js/stream.js:106`）、archive_id 与重启前相同、版本与结论一致。
   新建分析即判不复用。

缺已发布合成档案、费用或配置时该子项保持**未完成**，不降级为仅命盘/四柱一致。

### 9.2 E-C 端口占用采证口径（替代 §7.3 E-C 行与 §8.3 步骤 3）

事实基线：`config.py:40` 默认 API_PORT=8000；`desktop_app.py:53-58` 将该端口直接传给
uvicorn，**产品无自动选端口机制**。手册不得预期「自动动态端口」。

1. 占用前提（专用 TcpListener 进程 + `Get-NetTCPConnection` 记录 PID）维持 §8.3 步骤 1–2。
2. 启动应用（GUI）：**如实采证冲突时的实际表现**——错误弹窗/日志原文/窗口退出行为，
   截图+原文留证。若无可辨识失败反馈，登记**产品缺口**（不得靠删除预期算通过）。
3. 释放监听进程（`Stop-Process -Id <PID>`）→ 再次启动 → 验证应用监听**恢复到配置端口
   8000**（`Get-NetTCPConnection -LocalPort 8000`）且主流程可用。
4. `installer/edge_scenarios.py` 的 server-only 诊断结果与 GUI 表现**分列记录**，不互推。

### 9.3 E-D 单 shell 成套命令（替代 §8.4：全 CMD 版本，须在 cmd.exe 执行）

本节命令**全部在 cmd.exe 中执行**（非 PowerShell；%TEMP%/%USERNAME% 为 CMD 语法）。

1. **本次新建专用探针目录**并核验拒绝手段生效：
   ```bat
   mkdir "%TEMP%\xjz-deny-%RANDOM%"
   icacls "<探针目录>" /deny "%USERNAME%:(OI)(CI)(W)"
   echo probe > "<探针目录>\f.txt"        :: 必须失败（截图）
   icacls "<探针目录>"                    :: 记录退出码与 ACE 输出
   ```
   不失败（echo 成功或 icacls 返回码非 0 未生效）→ E-D 记「本机环境无法构造写拒绝，
   未执行」并停止该分项。
2. **对实际安装目录施加**（执行前 `icacls "<安装目录>" > <备份盘>\acl_before.txt` 保存
   原 ACL；安装目录须为本次新建安装、未做过写测试）：对根及需覆盖的子目录/既有文件
   逐项施加同款 `/deny "%USERNAME%:(OI)(CI)(W)"`。**宣称范围如实**：只验证根目录新建
   拒绝就只报根目录；要宣称整个安装树只读必须覆盖并核验对应范围（既有子目录/文件
   抽查写测试均须失败）。
3. 启动应用 → 排盘 → 记录（预期：应用不向安装目录写运行数据，用户数据仍写
   `%LOCALAPPDATA%\XuanJiZi`，运行期安装目录 dir 清单零新增）。
4. **恢复=按保存的原 ACL 重建**：`icacls "<安装目录>" /restore <备份盘>\acl_before.txt`
   或按 acl_before.txt 原输出逐条重建 ACE 后 `/remove:d`；**不得把 `/remove:d` 单独当作
   原 ACL 还原**。恢复后用 `echo probe` 验证写已恢复，并与 acl_before.txt 对照。
5. 全程不触碰父目录与用户库 `%LOCALAPPDATA%\XuanJiZi` 权限；探针目录用后删除。
   无法建立或恢复前提 → 停止该分项留证。

### 9.4 E-E 接续与分列（替代 §7.3 E-E 行与 §8.5 首句）

E-E 明确**接续 A4**（升级中断场景）执行，两个子项分列记录：

- **E-E-1 中断后重装恢复**：A4 中断后重新运行新版安装器至 rc0 → health → 档案/数据
  核验（对应 §7.3 E-B 的收尾核验）。
- **E-E-2 旧载荷重部署兼容性**：在升级后状态卸载新版 → 部署 v1 旧安装器（§2 清单
  `20261023-noreg-nocomp`，SHA `45729548…`）→ rc0 → 旧 exe 启动并**读取升级期产生的
  用户库**（记录核验对象：升级前后档案均可读/版本字段表现）。备份命令沿用 §8.5
  （源=实际安装目录，逐字确认后执行）。
- 手工旧目录恢复只称「**手工恢复**」，不得称「安装事务自动回滚」；自动回滚未实现、
  未验证，保持未完成，不为此新增产品功能。

### 9.5 §7.3 表格行替换

- E-C 行步骤改：占用 8000（专用 TcpListener）→ 启动 GUI → **如实记录冲突表现**（无
  反馈即记产品缺口）→ 释放后验证恢复 8000（删「应用改用动态端口」预期）。
- E-E 行步骤改：接续 A4，按 §9.4 两个子项分列执行与登记（删「A5 之后」表述）。


## 修订 v6（2026-10-29，r48 §3）—— 档案查询与 ACL /save·/restore 命令修正

状态：prepared（材料修正；干净机回执仍未发生）。

### 10.1 档案查询须带必填 chart_id（修正 §9.1）

`GET /api/archives` 当前 API 必填 `chart_id`，无参查询会 422。步骤改为：

1. 取目标合成命主的 chart_id（POST `/api/chart` 后的列表行，或
   `Invoke-RestMethod "http://127.0.0.1:<port>/api/charts"` 行内 `chart_id`）。
2. URL 编码后查询：
   ```powershell
   $cid = [uri]::EscapeDataString("<chart_id>")
   Invoke-RestMethod "http://127.0.0.1:<port>/api/archives?chart_id=$cid"
   ```
3. 在返回 `archives` 数组读取目标**已发布档案**的完整 id（此前「无参
   /api/archives」示例作废）；服务启用鉴权时沿用相应配置。UI 后缀替代观察的
   限定保留。

### 10.2 ACL 备份须用 /save（修正 §9.3 恢复链）

`icacls "<安装目录>"` 是**显示输出**，`/restore` 需要 **/save 格式**——两者不通用。
成套命令替换：

1. **保存原 ACL（/save，树外位置）**，并确认保存文件成功且可读（本节全 CMD：退出码 0 + `type "<备份盘>cl_backup.txt"` 抽查非空输出，如用 PowerShell 则显式 `Get-Content ... | Measure-Object -Line` 核对行数），不成功即停止该分项：
   ```bat
   icacls "<安装目录>" /save "<备份盘>\acl_backup.txt" /t
   ```
   `/t` 递归覆盖整树；保存文件必须位于安装目录**之外**（树外备份盘/第二目录）。
2. 施加 deny 前置核验=第 1 步成功；单独保留显示输出（`icacls "<安装目录>" >
   <备份盘>\acl_display.txt`）仅作人工对照，**不能充当恢复文件**。
3. **恢复（/restore）**：/save 文件内是相对安装目录名的路径——必须在**安装目录
   的父目录**上执行 restore：
   ```bat
   icacls "<安装目录的父目录>" /restore "<备份盘>\acl_backup.txt"
   ```
   核对退出码 0，并用 `echo probe` 验证写已恢复、与 acl_display.txt 对照。
4. 只针对本次安装树；**禁止父目录重置、禁止用 `/reset` 代替 /restore**；
   不触碰用户库 `%LOCALAPPDATA%\XuanJiZi` 权限。

## 9. 修订 v4（2026-11-25，Round 225，e519）：传输物换成当前候选 r130（**已被 §11 取代**；r130 产物已丢失，R-86）

**替代范围**：§2 传输物表、§3 A 轨第 1–2 步、§6.1、§7.1 中关于「安装器身份与安装后 exe 对照值」的部分。
§6.2–§6.5、§7.3–§7.4、§8 的步骤与判读口径继续有效。以上旧节保留为历史，**唯一有效的传输物表是本节下表**。
`scripts/check_delivery_checklist.py` 现在机械核对本表：文件必须存在、SHA-256 必须与磁盘一致、并与随附
`manifest-*.json` 的 `setup_sha256` / `setup_bytes` 相符。

为什么换：旧节把传输物钉在 2026-10-27 的 r66——那两个安装器**仍在磁盘上、哈希也对**，照旧包能装成功，
但产出的回执会绑在过期载荷上（旧对照值 `20296b29…` / 61,992,888 B 是 r66 载荷），而 M2 与 R-49 要验的是
r130（`ff4d73b1…` / 18,485,546 B）；旧节还让执行人「以 release-manifest.json 当前 installer 区块为准」，
那一块是已发布身份 r126。**回执绑错版本＝验了别的东西**，所以本轮改写传输物并把这层核对做成门。

### 9.1 先分清「已发布身份」与「验收候选」

- **已发布身份**仍是 r126（`20261105r126`，载荷 `491734fa…`）——这是台账口径，未经裁定不改。
- **本包要验的候选**是 r130（`20261124r130`）：`dist/r130/XuanJiZi/` 659 文件 / 128,501,723 B，
  载荷 `ff4d73b19f86282e29f372d6273b14491ebd9c5f8d60c147ebc970033c7f36d4`（18,485,546 B）。
- r130 **未发布、未验收**；它在这里的作用是 M2（安装/快捷方式/重启读回/应用和功能卸载）与
  R-49（桌面窗口）的具名验收候选。发布身份从 r126 切到 r130 属待裁 F 项，本包不作此裁定。

### 9.2 传输物（执行前逐个 `Get-FileHash` 核验）

| 文件 | 字节 | 用途 | SHA-256 |
| --- | --- | --- | --- |
| dist/installer/XuanJiZi-Setup-0.1.0-20261124r130.exe | 46,730,298 B | 标准变体（写 HKCU 卸载键，出现在「应用和功能」） | `8464d7251b0610ca8704e51080d7bc7fe954348ad8cc666be30b2e8d273fb239` |
| dist/installer/XuanJiZi-Setup-0.1.0-20261124r130-noreg.exe | 46,730,297 B | 免注册变体（不写卸载键，用于对照「应用和功能无条目」） | `b7cb5cc862d2e0df6b6a87a92a51dcf2a27fe04a3ef0d65a5d758a53fab9d814` |

随附身份文件：`dist/installer/manifest-20261124r130.json`、`dist/installer/manifest-20261124r130-noreg.json`
（含 `setup_sha256` / `setup_bytes` / `app_exe_sha256` / `app_exe_bytes`）。
安装后 `%LOCALAPPDATA%\Programs\XuanJiZi\XuanJiZi.exe` 的 SHA-256 必须等于
`ff4d73b19f86282e29f372d6273b14491ebd9c5f8d60c147ebc970033c7f36d4`（18,485,546 B）。

### 9.3 执行前提（不满足就别开始，否则结论无效）

1. **普通交互账号**，正常登录的桌面会话（`PrivilegesRequired=lowest` 的安装器要写 HKCU）。
   已证：Low 完整性令牌的自动化会话里，`RegCreateKeyEx` 写 `HKCU\…\Uninstall\{8F3D2A1B-…}_is1`
   被判「错误 5」，安装器 `Saving uninstall information` 失败后整体回滚、exit 4（e516）。
   那是**执行会话的令牌**问题，不是安装器缺陷，也不是目录 ACL——同会话 `reg.exe` 写同一键是成功的。
2. **不要在高位卷（如 G:）上评估桌面窗口**：.NET Framework 会把该卷判为「远程位置」，
   `Assembly.LoadFrom` 抛 `FileLoadException 0x80131515`，同一字节复制到 C: 后加载成功（e517）。
   安装目录默认就在 C:（`%LOCALAPPDATA%\Programs\XuanJiZi`），正常安装不受影响。
3. **不要传 `/DIR` 指向工作区之外自选路径**来「绕过」问题——那会把安装成功与默认目录行为混为一谈。
   本包要求的就是**默认目录**安装。

### 9.4 A 轨步骤（每步记：命令/点击、退出码或现象、截图）

1. **默认目录安装**（双击标准变体，或 `XuanJiZi-Setup-0.1.0-20261124r130.exe /VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP- /LOG=%TEMP%\xuanjizi-install.log`）。
   记录：退出码；日志末尾是否 `Installation process succeeded`；是否出现「错误 5」。
   默认目录即 `%LOCALAPPDATA%\Programs\XuanJiZi`，**不要改**。
2. **安装后身份**：`Get-FileHash` 上表路径的 exe，与 9.2 的 `ff4d73b1…` 比对；不一致＝装错载荷。
3. **窗口（R-49）**：从开始菜单/桌面快捷方式启动 → 桌面窗口出现且可交互（截图含标题栏）。
   同时记录应用实际监听端口：`netstat -ano | findstr LISTENING`，再开
   `http://127.0.0.1:<端口>/api/health` 应为 200。窗口起不来＝R-49 未通过，附报错原文。
4. **主流程**：录入出生资料 → 排盘 → 生成分析 → 导出 PDF 并打开（记录页数与能否正常显示）。
   另做一次**内容比对**（不是只看页数）：用同一次排盘的字段核对报告正文——
   `python scripts/probe_frozen_pdf_content.py --matrix --payload "%LOCALAPPDATA%\Programs\XuanJiZi"`，
   它抽 PDF 文本、要求「日主天干/五行 + 四柱干支」都在正文里、且不许出现 R-50 的
   `身弱（日主占比0%）` 与旧错句 `四合出深度报告`。本会话对 r130 与 r128 载荷实测均 PASS（e525）。
5. **重启读回**：记下档案标识（出生时间）→ **重启 Windows**（不是只关窗口）→ 重开应用 →
   档案列表仍可读、新建第 2 份成功；`%LOCALAPPDATA%\XuanJiZi` 下文件清单重启前后差异记下来。
6. **卸载与资料保留**：「设置 → 应用 → 已安装应用」找到 XuanJiZi → 卸载（记录向导全程）→
   安装目录应被删除；再核对 `%LOCALAPPDATA%\XuanJiZi\bazi_data.db` **仍在**，
   卸载前后同一条目 SHA-256 相同（本会话在可写目录实测：815 文件 / 73,415,926 B 三采样一致，e514）。
   标准变体卸载后「应用和功能」条目应消失；免注册变体本就没有条目。

### 9.5 回执模板（把空白填成值，贴回台账）

```text
安装器（标准/免注册）：<sha256> / <sha256>
安装：rc=<n>，日志 <路径>，错误 5 出现 <是/否>
安装后 exe：<sha256>（应等于 ff4d73b1…），字节 <n>
窗口：起=<是/否>，端口 <n>，health=<状态码>，截图 <文件名>
主流程：排盘 <是/否>，PDF <页数>/<能否打开>，内容比对 <PASS/FAIL + missing/forbidden>
重启读回：档案数 <前>→<后>，新建第 2 份 <是/否>
卸载：rc=<n>，安装目录 <已删/残留清单>，bazi_data.db <sha256 前>/<sha256 后>
应用和功能：<有条目/无条目>
判读：R-49 <通过/未通过/未定性>；M2 <通过/未通过/未定性>；环境限制项 <无/具名+三类证据>
```

### 9.6 边界

- 本包只产出**该台机器**的回执，不外推到别的机器；一次真实安装能同时服务 R-49 与 M2。
- 记录缺失（截图/退出码/日志原文）＝该项「未定性」，不得写成通过。
- 执行中发现产品缺陷，回本目标按 r67 §6 流程处理，不在干净机上现场改代码或改安装参数。

## 10. 修订 v5（2026-11-28，Round 305，e601）：传输物换成 r131 候选（**已被 §11 取代**；r131 标准变体安装器已丢失，R-86）

**替代范围**：§9 的传输物表、候选身份、安装后 exe 对照值；§9.2–§9.3 的执行前提与判读步骤继续有效。
旧节保留为历史，**唯一有效的传输物表是本节下表**。

为什么再换一次：r130 是「旧行为」的候选——它不含 R-72（案例检索恒空）、R-67（三张知识表不进检索）、
R-63（失败不写 `done.degraded`）、R-61（重启后任务丢失）、R-56（部分保存静默抹内容）、R-64（缺性别默默当男）。
这些修复现在只在 r131 里。**回执绑错版本＝验了别的东西**，所以 M2 与 R-49 的传输物随 e599 的构建改成 r131。

### 10.1 身份

- **已发布身份**仍是 r126（`20261105r126`，载荷 `491734fa…`）——台账口径，未经裁定不改。
- **既定实机候选**：r130（`20261124r130`，`ff4d73b1…` / 18,485,546 B），本包 §9 仍按其记账，作为历史候选保留。
- **本包要验的候选**：r131（`20261128r131`，用授权 `authorizations/20261128r131.md` 从具名未提交工作树构建）：
  `dist/XuanJiZi/` **716 文件 / 129,138,287 B**，载荷 `c24cfdc538720da666275b856eea47e0361ba74d6be5593f08e5189e9cae7b03`（**18,501,705 B**）。
- r131 **未发布、未验收**；F 项（发布身份切换）不因本节改变。

### 10.2 传输物（执行前逐个 `Get-FileHash` 核验）

| 文件 | 字节 | 用途 | SHA-256 |
| --- | --- | --- | --- |
| dist/installer/XuanJiZi-Setup-0.1.0-20261128r131.exe | 46,769,057 B | 标准变体（写 HKCU 卸载键，出现在「应用和功能」） | `7a0764cee4e46d2b34b264eb68273515cb51e104e72bbf4c680edfcac0f7173e` |
| dist/installer/XuanJiZi-Setup-0.1.0-20261128r131-noreg.exe | 46,769,068 B | 免注册变体（不写卸载键，用于对照「应用和功能无条目」） | `e8ef106c5ae401a12a9a4ad6745095ea4134d4a205ec3d077a5088ceb018337b` |

随附身份文件：`dist/installer/manifest-20261128r131.json`、`dist/installer/manifest-20261128r131-noreg.json`
（`setup_sha256` / `setup_bytes` / `app_exe_sha256` / `app_exe_bytes` 与上表一致）。
安装后 `%LOCALAPPDATA%\Programs\XuanJiZi\XuanJiZi.exe` 的 SHA-256 必须等于
`c24cfdc538720da666275b856eea47e0361ba74d6be5593f08e5189e9cae7b03`（18,501,705 B）。

### 10.3 与 §9 相比，执行人需要额外知道的三件事

1. **r131 的载荷里多了 `tests/benchmark_charts/`（52 文件）**——这是 R-72 的修复所需资源，不是测试残留；
   安装后 `_internal/tests/benchmark_charts` 应存在 52 个 `.json`。
2. **标准变体在受限令牌下仍会回滚（exit 4）**：e599 在本仓库会话里跑 default 安装器，`Saving uninstall information`
   写 `HKCU\…\Uninstall\{8F3D2A1B-…}_is1` 与开始菜单目录均「错误 5」；noreg 变体 rc=0。这是会话令牌问题（§9.3 第 1 条），
   不是 r131 的缺陷——但**结论是：标准变体的安装回执只能在普通交互账号下取得**，别拿本会话的 exit 4 当失败证据。
3. **回执必须写清绑定的是 r131**：安装器文件名 + 两个 SHA-256 + 安装后 exe SHA-256。只写「装好了、能开」不算回执。

### 10.4 本候选上已经测过什么（避免重复劳动）

e599/e600 已在 r131 载荷上验过：案例检索两次一致（`REAL0006`/`REAL0013`/`REAL0018`）、`/api/kb/search` 三问 10/10/7 条、
缺性别 422、部分保存零改动、`solar-time` 北京/Beijing 116.4 `chinese_city`、无 key 时 `done.degraded="模型调用失败"`、
杀进程重启后任务 `interrupted`。**未测**：桌面窗口（R-49）、快捷方式、重启读回、「应用和功能」卸载（M2 四步）、干净 Windows。


## 11. 修订 v6（2026-12-03，Round 392，e690）：传输物换成当前候选 r132

**替代范围**：§2 传输物表、§3 A 轨第 1–2 步、§6.1、§7.1，以及 §9（v4，r130）与 §10（v5，r131）里关于
「安装器身份与安装后 exe 对照值」的部分。§6.2–§6.5、§7.3–§7.4、§8 的步骤与判读口径继续有效。
**唯一有效的传输物表是本节下表**；§9/§10 的旧表保留原文但已无盘上文件对应，不可执行。

为什么换：r128/r130/r131 标准变体的安装器在 2026-12-03 的 dist 事故中丢失（R-86，`check_installer_identity` 因缺件转红），
旧包照抄会在第一步 `Get-FileHash` 就失败；而 r132 是按**工作树**源码重建的候选（含 HEAD 之后未提交的节气修复——
HEAD 的节气公式平均错 22.1 h），清单身份已切到 r132（e690）。本包要验的就是这个候选。

### 11.1 先分清「清单身份」与「已验证」

- 清单身份（`release-manifest.json`）已是 r132（`20261203r132`），载荷 `6bba3c0f…`（17,155,970 B / 733 文件）。
- r126（`491734fa…`）只作历史保全（`dist/preserved/r126-20261117/payload/`），其两个安装器已丢失。
- r132 **未实机验证**（R-90：无安装/起窗/冒烟/迁移读回/卸载）；本包的用途正是补这条链。
- 发布（签名、对外分发、用户验收）**未发生**；本包不构成发布授权。

### 11.2 传输物（执行前逐个 `Get-FileHash` 核验）

| 文件 | 字节 | 用途 | SHA-256 |
| --- | --- | --- | --- |
| `dist/installer/XuanJiZi-Setup-0.1.0-20261203r132.exe` | 45,088,494 B | 标准变体（写 HKCU 卸载键，出现在「应用和功能」） | `d5beae7f643831a2bc37ce13207265a24af1bdc08c2dc631397af2cd0140cd5d` |
| `dist/installer/XuanJiZi-Setup-0.1.0-20261203r132-noreg.exe` | 45,088,494 B | 免注册变体（不写卸载键，用于对照「应用和功能」无条目） | `c76895049cc625e3247fc996ccfc36e6f7b99dfcecf49b26dbb178020c444b47` |

随附身份文件：`dist/installer/manifest-20261203r132.json`、`dist/installer/manifest-20261203r132-noreg.json`
（含 `setup_sha256` / `setup_bytes` / `app_exe_sha256` / `app_exe_bytes`）。
安装后 `%LOCALAPPDATA%\Programs\XuanJiZi\XuanJiZi.exe` 的 SHA-256 必须等于
`6bba3c0f742df69513f6ea676e8308918019a777bb2f872865fa024b8a7ff137`（17,155,970 B）。

### 11.3 本候选上已经测过什么（避免重复劳动）

静态侧已测（e690）：构建预检、清单闭包 44 文件、身份清单 v4、安装器身份 6 件、重建就绪门、文档身份门、整电池。
**未测**：安装、起窗、`/api/health`、浏览器级冒烟、迁移读回、卸载回滚、桌面窗口（R-49）、快捷方式、干净 Windows。
