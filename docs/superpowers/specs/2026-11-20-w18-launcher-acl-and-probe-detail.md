# W-18 独立启动区：建目录 / ACL / 加载探针执行细则（待裁草案）

日期：2026-11-20（Asia/Shanghai）。状态：**待裁草案，不含任何授权**。本文件只把 ADJ-20261120-001 与 [分离设计](2026-11-20-w18-separated-launch-design.md) 的“验证顺序 1–2”写成可直接批准的命令级文本；未创建目录、未改 ACL、未运行任何脚本。批准前不得执行本文任何命令。

## 一、本轮只读实测（供裁定引用的既有事实）

| 项目 | 实测值 |
| --- | --- |
| `C:/ProgramData/XuanJiZi/W18-Launcher/w18-feeder.ps1`（路径不存在，按前缀查询） | URLMON zone **0** |
| `C:/ProgramData`、`C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe` | zone **0** |
| `G:/project/agent-a5-lowil-zone-001/w18-feeder-20261119b.ps1` | zone **3** |
| `C:/ProgramData` ACL 中 Users | `BUILTIN\Users:(CI)(WD,AD,WEA,WA)`；根上另有 `CREATOR OWNER:(OI)(CI)(F)` |
| 目标目录 | 均不存在 |
| 宿主链 | explorer(3752) → DeepSeek Harness.exe(23492/16060/25224) → niu.exe(17636) → powershell.exe(5648) |
| shell 层令牌 | Administrator + High（S-1-16-12288），Administrators Enabled，已提权；无受限令牌/AppContainer |
| 有效执行策略 | 仅 `CurrentUser=RemoteSigned`，MachinePolicy/UserPolicy/LocalMachine=Undefined |
| 镜像标签与子进程 IL | `.venv/Scripts/python.exe`（255,200 B / `199CE15A…`，标签 Low）任何父进程/路径拼写 → Low（S-1-16-4096）；C: 无标签 scoop python、cmd.exe、node.exe → High |

结论两条：(1) 地址的区域归类已满足 A 方案前提（仍需落盘后对真实文件复测）；(2) **低区镜像不可迁移**——把 `.venv` python 复制进 ProgramData 会丢标签并大概率以 High 运行，属扩大权限，禁止。

## 二、建目录与 ACL（命令级，待裁）

由机主以管理员执行；`/inheritance:r` 先切断 `BUILTIN\Users:(CI)(WD,AD…)` 与 `CREATOR OWNER` 继承，再用 SID 授权（避免本地化名称差异），最后固定所有者为 Administrators，使任何后续创建者都无法凭 CREATOR OWNER 取得所有权。

```powershell
New-Item -ItemType Directory -Path 'C:\ProgramData\XuanJiZi' -ErrorAction Stop
icacls 'C:\ProgramData\XuanJiZi' /inheritance:r `
  /grant:r '*S-1-5-32-544:(OI)(CI)(F)' '*S-1-5-18:(OI)(CI)(F)' '*S-1-5-32-545:(OI)(CI)(RX)'
icacls 'C:\ProgramData\XuanJiZi' /setowner '*S-1-5-32-544'

New-Item -ItemType Directory -Path 'C:\ProgramData\XuanJiZi\W18-Launcher' -ErrorAction Stop
icacls 'C:\ProgramData\XuanJiZi\W18-Launcher' /inheritance:r `
  /grant:r '*S-1-5-32-544:(OI)(CI)(F)' '*S-1-5-18:(OI)(CI)(F)' '*S-1-5-32-545:(OI)(CI)(RX)'
icacls 'C:\ProgramData\XuanJiZi\W18-Launcher' /setowner '*S-1-5-32-544'
```

交付证据（创建后只读采集）：两目录 `icacls` 全文、`(Get-Acl).Sddl`、所有者名、`Sddl` 与上表预期逐项比对、父链重解析状态、以及“标准用户对目录只剩 RX”的实际读数。批准后若 `C:\ProgramData\XuanJiZi` 已存在且所有者不是 Administrators，停止，不接管、不删除，原样报告。

## 三、加载探针（待裁）

- **文件**：`C:\ProgramData\XuanJiZi\W18-Launcher\load-probe-20261120.ps1`，纯 ASCII、单行尾 LF、无 BOM、≤ 30 行；只写一个固定标记并 `exit 0`；不导入 W、不启 Python、不读 G: 台账、不建 W 根、不联网、不写 C:/M:。
- **宿主**：固定绝对路径 `C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe`（455,680 B / `9785001B0DCF755EDDB8AF294A373C0B87B2498660F724E76C4D53F9C217C7A3`，5.1.19041.7181），argv `-NoProfile -NonInteractive -File <绝对路径>`，由当前 Harness shell 上下文启动一次。
- **采集**：部署文件 SHA-256/字节长；`:…:$DATA` 流清单与 Zone.Identifier 有无；真实文件 zone（`MapUrlToZone`）；标记原文；原始退出码；`Microsoft-Windows-PowerShell/Operational` 在本次时间窗内 4100 计数；子进程令牌。
- **反替换（关键）**：用 `.venv/Scripts/python.exe`（同一 Low 标签镜像，S-1-16-4096）做三次**只写文件**的尝试并记录异常：向探针文件追加、在目录内新建文件、改名/删除。三次均须 `PermissionError`（拒绝访问）。此步不运行 W，只验证“低区运行方不可替换入口”。
- **失败即停**：加载仍被拒、出现 4100、zone≠0、或任一反替换尝试成功，即保留现场，不换路径、不降策略、不重试；不自动恢复 goal。

## 四、判定门槛

探针通过需同时满足：真实文件 zone=0 且无 MOTW；`-File` 加载打印标记并返回 0；无 4100；三次 Low 侧写操作全部被拒；部署 SHA 与采集一致。探针通过只证明加载链与目录不可替换性，**不等于** W 获批、不等于隔离等价、不等于四书软件接入或 D1–D7 验收。

## 五、仍未解决（须另裁，不并入本次）

“Harness 只能读取和运行”在本机不是 OS 强制边界：同一 Harness 账号持有提权管理员令牌，可改 ACL、可重写启动器。若要强制，需独立低权账号或受限令牌宿主，另立设计项。另：镜像标签→进程 IL 的因果仅有三个样本的一致相关性，未做受控隔离实验；本草案因此只采用禁止性结论（不迁移 Low 镜像），不据此宣称机制已证。
