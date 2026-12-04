# owner-bootstrap-bcl-review.md — 无编译暂存候选（M1 一次文本送审）

2026-11-22。承接 ADJ-20261222 之前系列（011 未消费、012 拒绝暂存器执行、ADJ-20261122-001 三条裁定）。本稿只提交**一份完整 BCL 候选围栏及其外部长度/SHA**；不生成 `.ps1`、不调用候选、不建目录或账号、不向 Program Files 写入、不执行 W、不改任何 pin。

**本稿能证明什么、不能证明什么**（先声明，避免读者高估）：

- 能证明：候选显式行为里没有编译器、没有 `Add-Type`、没有子进程、没有临时文件、没有复制回退；暂存父目录与祖先、卷、ACL 性质均已只读实测；正文切片可从已裁定前像按字节复算。
- 不能证明：宿主零活动（Windows 自身仍可能有 Defender/索引/审计活动）；加载与交付渠道合规（M2 未签发）；"事后 SDDL 相等 = 本次创建"（ADJ-001 明确否掉）；发布后普通主体确实不能删除/替换最终根（只有 ACL 推断，无运行证据，见 §1.4）。

---

## §1 只读实测：暂存父目录

### §1.1 判定条件（ADJ-20261122-001 M3 的可测化）

M3 要求暂存只发生在一个"已有、同卷、普通主体无建子项/删除子项/替换权限"的父目录下，并逐项明确父目录与祖先、无 reparse、暂存名原先不存在、源目录为空且身份/SD 可绑定、目标存在即失败、绝无复制回退、发布后复核成员与 SD。本稿把这些转成可测条件：

| # | 条件 | 本稿的测法 |
|---|---|---|
| C1 | 父目录已存在（不新建兜底） | `Test-Path -PathType Container`，且不在本轮创建 |
| C2 | 与固定根同卷 | 路径根相等作前检；最终由 `Directory.Move` 语义强制（跨卷直接失败），Move 成功即证明同卷 |
| C3 | 普通主体无建子项/删除子项/替换 | 枚举父目录所有 `Allow` ACE：非受信主体的掩码与 {`0x2` WD, `0x4` AD, `0x10` WRITE_EA, `0x40` DC, `0x100` WRITE_ATTRIBUTES, `0x10000` DELETE, `0x40000` WRITE_DAC, `0x80000` WRITE_OWNER, `0x40000000` GENERIC_WRITE, `0x10000000` GENERIC_ALL} 交集必须为空。**仅继承 ACE（IO）也计入，不因"对父目录不生效"而豁免**——它意味着在此建出的、允许继承的子目录会把写权限带给普通主体；本稿的子目录都关继承，但父目录这一关保持 fail-closed |
| C4 | 父目录与祖先无 reparse | 三处 `Attributes -band ReparsePoint` 均为 0、`LinkType` 为空 |
| C5 | 暂存名原先不存在 | `Test-Path` 为假（GUID 名，另加建后空目录核验） |
| C6 | 源目录为空、身份/SD 可绑定 | 建后 `Get-ChildItem -Force` 计数 0；ACL 逐条等值比对（集合比较，非条数） |
| C7 | 目标存在即失败 | 建前与 Move 前各查一次；Move 冲突即非零退出 |
| C8 | 绝无复制回退 | 正文只走一次 `CreateNew` 写入 + 一次 `Directory.Move`；无 Copy、无临时文件中转 |
| C9 | 发布后复核成员与 SD | 成员恰两件、逐件长度/SHA/ACL、根目录 ACL 与 reparse 复核 |

受信主体集合（按 SID，不依赖本地化名）：`S-1-5-18`（SYSTEM）、`S-1-5-32-544`（Administrators）、`S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464`（TrustedInstaller）。

> **不把 SDDL 相等当创建证明**：C3/C5/C6 只能说明"普通主体无法在该父目录里制造或替换暂存项"，不能说明被 Move 的源目录是本次新建。来源证明落在五条合取上：C1+C3（父目录非管理员不可写）+ GUID 名不可预测 + 建前存在性为假 + C7（目标存在即失败）+ C8（无复制路径）；再加上 M3 的显式前提"机主单次操作、无其他受信写入者并发"。该前提是前提，不是运行证据。

### §1.2 实测（本机 2026-11-22，只读）

| 目录 | 所有者 | DACL 受保护 | 非管理员 `Allow` ACE（`icacls` 位） | 判定 |
|---|---|---|---|---|
| `C:\ProgramData\Microsoft` | `NT AUTHORITY\SYSTEM`（S-1-5-18） | 是 | `WD` 0x1200a9 (OI,CI)；`BU` 0x1200a9 (OI,CI) | **合格**（仅读+执行，无 AD/WD/DC/DELETE/DAC/OWNER） |
| `C:\Program Files` | TrustedInstaller | 是 | `BU` 0x1200a9（有效）+ 0xA0000000（仅继承）；`BA` 0x1301bf（有效）；`CO`/`SY`/`BA` 另有仅继承 GA | 合格（普通主体无写位），但 M2 明确本轮不批写入 → 不选 |
| `C:\Windows`、`C:\Windows\System32`、`…\WindowsPowerShell\v1.0` | TrustedInstaller | 是 | 与 Program Files 同形：`BU` 0x1200a9（有效）+ 0xA0000000（仅继承） | 合格，但系统目录，不选 |
| `C:\Windows\System32\config` | `NT AUTHORITY\SYSTEM` | 是 | `CO` 0x1F01FF（仅继承）；`SY`/`BA` 0x1F01FF（有效）；`TI` 0x1F01FF（仅继承） | **不合格**（fail-closed：`CO` 仅继承 FA = 创建者在子对象上拿完全控制），且不选 |
| `C:\ProgramData` | `NT AUTHORITY\SYSTEM` | 是 | `BU` 0x1200a9（有效）；`BU` **0x116（仅继承，SDDL 写作 `DCLCRPCR`）**；`CO` 0x10000000（仅继承） | **不合格**（fail-closed：两条仅继承 ACE 会把"建文件/建子目录/写属性"与"创建者完全控制"带给子对象） |
| `C:\Windows\Temp` | `NT AUTHORITY\SYSTEM` | 是 | `BU` 0x100026（**仅继承**；= SYNCHRONIZE 0x100000 + EXECUTE 0x20 + AD 0x4 + WD 0x2） | **不合格**：含 AD/WD 写位，且按 fail-closed 计入仅继承 ACE |
| `C:\Program Files\WindowsApps` | TrustedInstaller | 是 | `BA` 0x1200a9（**仅继承**）；`BU` 为条件 ACE（`Exists WIN://SYSAPPID`，`Get-Acl` 未作为普通 ACE 列出） | **不合格**：管理员在该目录无 AD，无法建子项 |

原始 SDDL（`Get-Acl … .Sddl`，逐字；`TI` = `S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464`）：

- `C:\ProgramData\Microsoft` → `O:SYG:SYD:PAI(A;OICI;0x1200a9;;;WD)(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x1200a9;;;BU)`
- `C:\ProgramData` → `O:SYG:SYD:PAI(A;OICIIO;GA;;;CO)(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x1200a9;;;BU)(A;CI;DCLCRPCR;;;BU)`（末条 `DCLCRPCR` 的二进制掩码是 0x116，`inh=1` 即 CI，`prop=0`；解析以掩码为准，不以字母串为准）
- `C:\Windows\Temp` → `O:SYG:SYD:PAI(A;OICIIO;GA;;;CO)(A;OICIIO;GA;;;SY)(A;;FA;;;SY)(A;OICIIO;GA;;;BA)(A;;FA;;;BA)(A;CI;0x100026;;;BU)`
- `C:\Windows\System32\config` → `O:SYG:SYD:PAI(A;OICIIO;FA;;;CO)(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;CI;FA;;;TI)`
- `C:\Program Files` → `O:TI…D:PAI(A;OICIIO;GA;;;CO)(A;OICIIO;GA;;;SY)(A;;0x1301bf;;;SY)(A;OICIIO;GA;;;BA)(A;;0x1301bf;;;BA)(A;OICIIO;GXGR;;;BU)(A;;0x1200a9;;;BU)(A;CIIO;GA;;;TI)(A;;FA;;;TI)…`
- `C:\` → `O:TI…D:PAI(A;;LC;;;AU)(A;OICIIO;SDGXGWGR;;;AU)(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x1200a9;;;BU)`（`AU` = S-1-5-11；首条有效掩码 0x4 = AD，即认证用户可在卷根建子目录）

**结论：本机存在现成合格父目录。** 选定 `C:\ProgramData\Microsoft` 作为暂存父目录（下称 P-S）。选择理由：它在 M2 的禁止面（Program Files / P2）之外；所有者 SYSTEM、DACL 受保护、普通用户只读；不是系统可执行目录，失败残留的取证价值高于其风险。

### §1.3 P-S 的祖先、卷与现状

- `C:\`（Hidden, System）、`C:\ProgramData`（Hidden）、`C:\ProgramData\Microsoft`（System）：三者 `Attributes` 均无 `ReparsePoint`，`LinkType` 为空。
- `C:` 卷 `DriveType=3`（本地固定）、文件系统 NTFS。固定根与 P-S 的路径根均为 `C:\`。
- 卷根 `C:\` 另有一条**有效**的 `AU` 0x4（AD，认证用户可建子目录）+ 一条仅继承 0xE0010000（`SDGXGWGR`）：卷根按 C3 明确不合格，故不作为暂存父目录，也不在候选范围内。
- 固定根 `C:\ProgramData\W18-Owner-20261121` 现不存在；`C:\ProgramData\Microsoft` 下无 `W18*` 项（计数 0）。

### §1.4 与 011 的关系、残余风险（须裁）

- 固定根仍是 011 票面的 `C:\ProgramData\W18-Owner-20261121`；本稿不改票面。
- **按本机实测 ACL 推断**：`C:\ProgramData` 对 `BU` 的**有效**权限只有 0x1200a9（RX）；0x116 与 `CO` 的 GA 都是仅继承 ACE，只作用于会继承的**子对象**。而发布到该位置的根目录本身带受保护 DACL（`SY`/`BA` FA、`BU` RX、继承关闭），所以按 ACL 推断：普通用户既不能删除该根、也不能替换它，也不能在其中建项。
- **这是推断，不是运行证据**：本稿没有建根、没有发布、没有用普通主体实测删除或替换；M3 的"普通主体不可写"要求针对的是**暂存父目录**（P-S 已单独满足并由候选门 20 检查），不是最终根位置。
- **仍需裁**：若裁定方要求"最终根位置也必须是普通主体不可建子项/删除子项/替换的父目录"（即把 `C:\ProgramData` 按 C3 排除），则固定根须移到 P-S 之下（例如 `C:\ProgramData\Microsoft\W18-Owner-20261121`）；那是对 011 票面的变更，需另行裁定并重签票面输入（固定根路径同时出现在父端脚本体与子端披露里）。本稿不擅自改。

---

## §2 输入 pin 与正文配方

### §2.1 前像（全部复算相符；LF only、CR 0、无 BOM、末字节 0x0A）

| 件 | 字节 | 行 | SHA-256 |
|---|---|---|---|
| `…\v7\2026-11-21-w18-owner-account-review-r4.md` | 43,547 | 682 | `05dbe0f01252b2df15173a781ac12f0c9f760df96b50b649e07efba7b7b56b11` |
| `…\v7\2026-11-21-w18-readback-v3-review.md`（v3 文档） | 64,223 | 1,044 | `fc419bdaa25f07e6046ba4adf962f962a998808362d4fe2528cef9c83b55bec6` |
| `…\v7\2026-11-21-w18-owner-account-review-r3.md` | 50,201 | 823 | `9db71abbf1816cc851df75f69d17e37faf4e851741bc631876090459920b0e46` |
| `…\v7\2026-11-21-w18-owner-account-review-r2.md` | 51,300 | 706 | `ccc4f56ac60608403f5b85d2ce978d58aa4b855f393b589189afdf19ed09de88` |
| `…\docs\handoffs\2026-11-21-w18-owner-account-once-ticket.md`（011） | 2,856 | 11 | `a37de01b53bfc100a6e0c7f252c6340fd07498fcfb9723804af68c7b284c918c` |
| `…\docs\handoffs\2026-11-21-w18-owner-account-r4-adjudication.md`（010） | 1,679 | 10 | `1ba05f9dfcaec5cb30a83d715cd22946778e6baed1c320b08019ceedba6238a0` |

候选在门 10 用"行模型 == 原字节"做逐字节重建（`ToBase64String` 比较整文件），因此后续切片是按字节精确的，不依赖换行/编码假设。

### §2.2 正文配方（LF 连接、末行不加 LF —— 与 pin 的定义一致）

- **父端正文** = r4 文档第 116–638 行 → 523 行 / 29,816 B / `f44b8bfb5f294b804561aaf1ddbac1fd94df3402c0da0cdd3c8ab526af2dd8fd`。
- **子端正文** = v3 正文（v3 文档第 36–955 行，920 行）的第 1–412 行 + r3 补丁围栏（r3 文档第 73–130 行，58 行）+ v3 正文第 437–920 行 → 954 行 / 51,107 B / `15584e39b37115d8da843c67c6e6e105670dbf416e7121abe78d3cd5e508c07a`。
  - 等价文档行号：被替换的是 v3 文档第 448–471 行（正文第 413–436 行）；断点必须在第 471 行，因为第 464 行的 `if` 到第 533 行才闭合（补丁净花括号为 0）。
- **控制件 r2** = 同式改用 r2 补丁围栏（r2 文档第 87–144 行，58 行） → 954 行 / 51,047 B / `b52b0d038c447b3970238d912fb86acb83dfc5a3afbf70f9d333fb4f11883b0d`。

### §2.3 负控（按 ADJ-20261122-001 改正）

- 控制件由 r2 补丁**独立重建**，必须**等于** r2 的已知反例 pin `b52b0d03…`（51,047 B / 954 行），同时必须**不等于**获批 r3 pin `15584e39…`；
- 获批正文必须等于 `15584e39…`；
- 三条同时成立才继续；任一不成立即 10 退出。

这同时锁住三件事：常量没被互换、补丁没被用错（r2/r3 两份补丁等长，仅内容不同）、申报 pin 不是抄来的。注意措辞：**不是**"用负控去拒绝 r2"——r2 是旧字节，本候选从不暂存它；它是抽取器的校准件。

---

## §3 候选正文（完整围栏，全文 ASCII）

```powershell
# =============================================================================
# W18-OWNER-STAGE  (BCL only)  --  review text, not executed
# -----------------------------------------------------------------------------
# Stages two approved bodies into a protected staging directory inside an
# admin-only parent, then publishes that directory under its fixed name by
# rename.  No compiler, no Add-Type, no child process, no temp file, no
# copy-back, no launch of the parent.
# Loading/delivery channel is NOT approved (ADJ-20261122-001, M2).
#
# Exit codes
#   0  staged and post-publish verification passed
#  10  input doc identity / line model / slice / control pin
#  11  host identity (version, bitness, exe path, length, sha256)
#  19  BCL type or overload precheck
#  20  staging parent (existence, reparse, ancestors, volume, ACL, admin create)
#  21  name precheck (staging name or fixed root already exists)
#  22  create/verify staging directory
#  23  write body file bytes
#  24  read-back or file ACL mismatch
#  25  publish (rename) failed or target appeared
#  26  post-publish member / sha / ACL verification
#  91  unclassified failure
# =============================================================================

Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'

$HostPath    = 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
$HostBytes   = 455680
$HostSha     = '9785001b0dcf755eddb8af294a373c0b87b2498660f724e76c4d53f9c217c7a3'
$StageParent = 'C:\ProgramData\Microsoft'
$RootPath    = 'C:\ProgramData\W18-Owner-20261121'
$ParentName  = 'owner-parent-v3.ps1'
$ChildName   = 'w18-readback-v3.ps1'
$R4Doc       = 'G:\project\agent\docs\superpowers\specs\2026-11-20-w18-probe-request\v7\2026-11-21-w18-owner-account-review-r4.md'
$V3Doc       = 'G:\project\agent\docs\superpowers\specs\2026-11-20-w18-probe-request\v7\2026-11-21-w18-readback-v3-review.md'
$R3Doc       = 'G:\project\agent\docs\superpowers\specs\2026-11-20-w18-probe-request\v7\2026-11-21-w18-owner-account-review-r3.md'
$R2Doc       = 'G:\project\agent\docs\superpowers\specs\2026-11-20-w18-probe-request\v7\2026-11-21-w18-owner-account-review-r2.md'
$TicketOnce  = 'G:\project\agent\docs\handoffs\2026-11-21-w18-owner-account-once-ticket.md'
$Adj010      = 'G:\project\agent\docs\handoffs\2026-11-21-w18-owner-account-r4-adjudication.md'
$R4Bytes     = 43547
$R4Sha       = '05dbe0f01252b2df15173a781ac12f0c9f760df96b50b649e07efba7b7b56b11'
$V3Bytes     = 64223
$V3Sha       = 'fc419bdaa25f07e6046ba4adf962f962a998808362d4fe2528cef9c83b55bec6'
$R3Bytes     = 50201
$R3Sha       = '9db71abbf1816cc851df75f69d17e37faf4e851741bc631876090459920b0e46'
$R2Bytes     = 51300
$R2Sha       = 'ccc4f56ac60608403f5b85d2ce978d58aa4b855f393b589189afdf19ed09de88'
$TicketBytes = 2856
$TicketSha   = 'a37de01b53bfc100a6e0c7f252c6340fd07498fcfb9723804af68c7b284c918c'
$Adj010Bytes = 1679
$Adj010Sha   = '1ba05f9dfcaec5cb30a83d715cd22946778e6baed1c320b08019ceedba6238a0'
$ParentBytes = 29816
$ParentSha   = 'f44b8bfb5f294b804561aaf1ddbac1fd94df3402c0da0cdd3c8ab526af2dd8fd'
$ChildBytes  = 51107
$ChildSha    = '15584e39b37115d8da843c67c6e6e105670dbf416e7121abe78d3cd5e508c07a'
$CtrlBytes   = 51047
$CtrlSha     = 'b52b0d038c447b3970238d912fb86acb83dfc5a3afbf70f9d333fb4f11883b0d'

$SidSystem   = 'S-1-5-18'
$SidAdmins   = 'S-1-5-32-544'
$SidUsers    = 'S-1-5-32-545'
$SidTi       = 'S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464'

$RightsFull  = 2032127
$RightsReadEx= 1179817
$StageDir    = ''

function Get-Sha256Hex([byte[]]$Bytes) {
  $sha = [System.Security.Cryptography.SHA256]::Create()
  try { return ([BitConverter]::ToString($sha.ComputeHash($Bytes))).Replace('-', '').ToLowerInvariant() }
  finally { $sha.Dispose() }
}

function Stop-Gate([int]$Code, [string]$Label, [string]$Detail) {
  Write-Output 'STAGE_RESULT=FAIL'
  Write-Output ("STAGE_CODE={0}" -f $Code)
  Write-Output ("STAGE_LABEL={0}" -f $Label)
  Write-Output ("STAGE_DETAIL={0}" -f $Detail)
  Write-Output ("STAGE_DIR={0}" -f $StageDir)
  exit $Code
}

function Get-DocLines([string]$Path, [long]$Bytes, [string]$Sha, [string]$Tag) {
  $raw = [System.IO.File]::ReadAllBytes($Path)
  if ($raw.Length -ne $Bytes) { Stop-Gate 10 ($Tag + '_bytes') ("{0} != {1}" -f $raw.Length, $Bytes) }
  if ((Get-Sha256Hex $raw) -ne $Sha) { Stop-Gate 10 ($Tag + '_sha256') $Path }
  if ($raw.Length -ge 3 -and $raw[0] -eq 0xEF -and $raw[1] -eq 0xBB -and $raw[2] -eq 0xBF) { Stop-Gate 10 ($Tag + '_bom') $Path }
  $cr = 0
  foreach ($b in $raw) { if ($b -eq 13) { $cr++ } }
  if ($cr -ne 0) { Stop-Gate 10 ($Tag + '_cr') ("{0} CR bytes" -f $cr) }
  $lines = [System.IO.File]::ReadAllLines($Path, [System.Text.Encoding]::UTF8)
  $rebuilt = [System.Text.Encoding]::UTF8.GetBytes((($lines -join "`n") + "`n"))
  if ([Convert]::ToBase64String($rebuilt) -ne [Convert]::ToBase64String($raw)) { Stop-Gate 10 ($Tag + '_line_model') $Path }
  return ,$lines
}

function Get-Slice([string[]]$Lines, [int]$From, [int]$To) {
  return ,@($Lines[($From - 1)..($To - 1)])
}

function Join-Lf([string[]]$Lines) {
  return ,([System.Text.Encoding]::UTF8.GetBytes(($Lines -join "`n")))
}

function New-StageDirSecurity {
  $sd = New-Object System.Security.AccessControl.DirectorySecurity
  $sd.SetAccessRuleProtection($true, $false)
  $sd.SetOwner((New-Object System.Security.Principal.SecurityIdentifier($SidAdmins)))
  $inherit = [System.Security.AccessControl.InheritanceFlags]'ContainerInherit,ObjectInherit'
  $none = [System.Security.AccessControl.PropagationFlags]::None
  $allow = [System.Security.AccessControl.AccessControlType]::Allow
  $sd.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier($SidSystem)), [System.Security.AccessControl.FileSystemRights]::FullControl, $inherit, $none, $allow)))
  $sd.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier($SidAdmins)), [System.Security.AccessControl.FileSystemRights]::FullControl, $inherit, $none, $allow)))
  $sd.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier($SidUsers)), [System.Security.AccessControl.FileSystemRights]::ReadAndExecute, $inherit, $none, $allow)))
  return $sd
}

function New-StageFileSecurity {
  $sd = New-Object System.Security.AccessControl.FileSecurity
  $sd.SetAccessRuleProtection($true, $false)
  $sd.SetOwner((New-Object System.Security.Principal.SecurityIdentifier($SidAdmins)))
  $none = [System.Security.AccessControl.PropagationFlags]::None
  $flat = [System.Security.AccessControl.InheritanceFlags]::None
  $allow = [System.Security.AccessControl.AccessControlType]::Allow
  $sd.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier($SidSystem)), [System.Security.AccessControl.FileSystemRights]::FullControl, $flat, $none, $allow)))
  $sd.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier($SidAdmins)), [System.Security.AccessControl.FileSystemRights]::FullControl, $flat, $none, $allow)))
  $sd.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier($SidUsers)), [System.Security.AccessControl.FileSystemRights]::ReadAndExecute, $flat, $none, $allow)))
  return $sd
}

function Test-AclExact([string]$Path, [string[]]$ExpectedParts, [bool]$ExpectProtected, [string]$ExpectedOwner) {
  $acl = Get-Acl -LiteralPath $Path
  $ownerReal = $acl.GetOwner([System.Security.Principal.SecurityIdentifier]).Value
  if ($ownerReal -ne $ExpectedOwner) { return ('owner=' + $ownerReal) }
  if ($acl.AreAccessRulesProtected -ne $ExpectProtected) { return 'protection' }
  $actual = @()
  foreach ($ace in $acl.Access) {
    if ($ace.IsInherited) { return 'inherited_ace' }
    $sid = $ace.IdentityReference.Translate([System.Security.Principal.SecurityIdentifier]).Value
    $typeVal = [int]$ace.AccessControlType
    $maskVal = [int]$ace.FileSystemRights
    $flagsVal = [int]$ace.InheritanceFlags
    $propVal = [int]$ace.PropagationFlags
    $actual += ('{0};{1};{2};{3};{4}' -f $typeVal, $sid, $maskVal, $flagsVal, $propVal)
  }
  if ($actual.Count -ne $ExpectedParts.Count) { return ('count=' + $actual.Count) }
  foreach ($p in $ExpectedParts) { if (-not ($actual -ccontains $p)) { return ('missing=' + $p) } }
  foreach ($p in $actual) { if (-not ($ExpectedParts -ccontains $p)) { return ('extra=' + $p) } }
  return 'ok'
}

function Write-BodyFile([string]$Path, [byte[]]$Bytes) {
  $fs = New-Object System.IO.FileStream($Path, [System.IO.FileMode]::CreateNew, [System.Security.AccessControl.FileSystemRights]::WriteData, [System.IO.FileShare]::None, 4096, [System.IO.FileOptions]::None, (New-StageFileSecurity))
  try {
    $fs.Write($Bytes, 0, $Bytes.Length)
    $fs.Flush($true)
  }
  finally { $fs.Dispose() }
}

function Test-BodyFile([string]$Path, [byte[]]$Bytes, [string]$Sha, [string[]]$ExpectedParts, [int]$Code, [string]$Tag) {
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { Stop-Gate $Code ($Tag + '_missing') $Path }
  $rb = [System.IO.File]::ReadAllBytes($Path)
  if ($rb.Length -ne $Bytes.Length) { Stop-Gate $Code ($Tag + '_length') ("{0} != {1}" -f $rb.Length, $Bytes.Length) }
  if ([Convert]::ToBase64String($rb) -ne [Convert]::ToBase64String($Bytes)) { Stop-Gate $Code ($Tag + '_bytes') $Path }
  if ((Get-Sha256Hex $rb) -ne $Sha) { Stop-Gate $Code ($Tag + '_sha256') $Path }
  $r = Test-AclExact $Path $ExpectedParts $true $SidAdmins
  if ($r -ne 'ok') { Stop-Gate $Code ($Tag + '_acl') $r }
}

try {

  # ---- gate 11: host identity ------------------------------------------------
  if ($PSVersionTable.PSVersion.Major -ne 5 -or $PSVersionTable.PSVersion.Minor -ne 1) {
    Stop-Gate 11 'ps_version' ($PSVersionTable.PSVersion.ToString())
  }
  if (-not [Environment]::Is64BitProcess) { Stop-Gate 11 'not_64bit' '' }
  $proc = [System.Diagnostics.Process]::GetCurrentProcess()
  $exePath = $proc.MainModule.FileName
  if ($exePath -ne $HostPath) { Stop-Gate 11 'host_path' $exePath }
  $exeBytes = [System.IO.File]::ReadAllBytes($HostPath)
  if ($exeBytes.Length -ne $HostBytes) { Stop-Gate 11 'host_bytes' ("{0}" -f $exeBytes.Length) }
  if ((Get-Sha256Hex $exeBytes) -ne $HostSha) { Stop-Gate 11 'host_sha256' '' }

  # ---- gate 19: BCL types and overloads --------------------------------------
  foreach ($tn in @('System.Security.AccessControl.DirectorySecurity',
                    'System.Security.AccessControl.FileSecurity',
                    'System.Security.AccessControl.FileSystemAccessRule',
                    'System.Security.AccessControl.FileSystemRights',
                    'System.Security.AccessControl.InheritanceFlags',
                    'System.Security.AccessControl.PropagationFlags')) {
    if ($null -eq ($tn -as [type])) { Stop-Gate 19 'type_missing' $tn }
  }
  $mCreate = [System.IO.Directory].GetMethod('CreateDirectory', [type[]]@([string], [System.Security.AccessControl.DirectorySecurity]))
  if ($null -eq $mCreate) { Stop-Gate 19 'create_directory_overload' '' }
  $mMove = [System.IO.Directory].GetMethod('Move', [type[]]@([string], [string]))
  if ($null -eq $mMove) { Stop-Gate 19 'directory_move' '' }
  $ctor = [System.IO.FileStream].GetConstructor([type[]]@([string], [System.IO.FileMode], [System.Security.AccessControl.FileSystemRights], [System.IO.FileShare], [int], [System.IO.FileOptions], [System.Security.AccessControl.FileSecurity]))
  if ($null -eq $ctor) { Stop-Gate 19 'filestream_ctor' '' }
  $rightsNames = [enum]::GetNames([System.Security.AccessControl.FileSystemRights])
  if (-not ($rightsNames -ccontains 'FullControl')) { Stop-Gate 19 'rights_fullcontrol' '' }
  if (-not ($rightsNames -ccontains 'ReadAndExecute')) { Stop-Gate 19 'rights_readexecute' '' }
  if ($rightsNames -ccontains 'ReadWrite') { Stop-Gate 19 'rights_readwrite_present' '' }

  # ---- gate 10: documents, line model, slices, control ----------------------
  $r4 = Get-DocLines $R4Doc       $R4Bytes     $R4Sha     'r4'
  $v3 = Get-DocLines $V3Doc       $V3Bytes     $V3Sha     'v3'
  $r3 = Get-DocLines $R3Doc       $R3Bytes     $R3Sha     'r3'
  $r2 = Get-DocLines $R2Doc       $R2Bytes     $R2Sha     'r2'
  $t1 = Get-DocLines $TicketOnce  $TicketBytes $TicketSha 'ticket011'
  $a1 = Get-DocLines $Adj010      $Adj010Bytes $Adj010Sha 'adj010'

  $parentBytes = Join-Lf (Get-Slice $r4 116 638)
  if ($parentBytes.Length -ne $ParentBytes) { Stop-Gate 10 'parent_length' ("{0}" -f $parentBytes.Length) }
  if ((Get-Sha256Hex $parentBytes) -ne $ParentSha) { Stop-Gate 10 'parent_sha256' '' }

  $v3Body = Get-Slice $v3 36 955
  if ($v3Body.Count -ne 920) { Stop-Gate 10 'v3_body_count' ("{0}" -f $v3Body.Count) }
  $patchR3 = Get-Slice $r3 73 130
  $patchR2 = Get-Slice $r2 87 144
  if ($patchR3.Count -ne 58) { Stop-Gate 10 'patch_r3_count' ("{0}" -f $patchR3.Count) }
  if ($patchR2.Count -ne 58) { Stop-Gate 10 'patch_r2_count' ("{0}" -f $patchR2.Count) }

  $childBytes = Join-Lf (@($v3Body[0..411]) + $patchR3 + @($v3Body[436..919]))
  $ctrlBytes  = Join-Lf (@($v3Body[0..411]) + $patchR2 + @($v3Body[436..919]))
  $childSha = Get-Sha256Hex $childBytes
  $ctrlSha  = Get-Sha256Hex $ctrlBytes
  if ($childBytes.Length -ne $ChildBytes) { Stop-Gate 10 'child_length' ("{0}" -f $childBytes.Length) }
  if ($childSha -ne $ChildSha) { Stop-Gate 10 'child_sha256' $childSha }
  if ($ctrlBytes.Length -ne $CtrlBytes) { Stop-Gate 10 'control_length' ("{0}" -f $ctrlBytes.Length) }
  if ($ctrlSha -ne $CtrlSha) { Stop-Gate 10 'control_sha256' $ctrlSha }
  if ($childSha -eq $ctrlSha) { Stop-Gate 10 'control_not_distinct' '' }

  # ---- gate 20: staging parent ---------------------------------------------
  if (-not (Test-Path -LiteralPath $StageParent -PathType Container)) { Stop-Gate 20 'stage_parent_missing' $StageParent }
  foreach ($a in @('C:\', 'C:\ProgramData', $StageParent)) {
    if (-not (Test-Path -LiteralPath $a -PathType Container)) { Stop-Gate 20 'ancestor_missing' $a }
    $it = Get-Item -LiteralPath $a -Force
    if (($it.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) { Stop-Gate 20 'ancestor_reparse' $a }
  }
  if ([System.IO.Path]::GetPathRoot($StageParent) -ne [System.IO.Path]::GetPathRoot($RootPath)) {
    Stop-Gate 20 'volume_root_mismatch' ($StageParent + ' vs ' + $RootPath)
  }
  $spAcl = Get-Acl -LiteralPath $StageParent
  $spOwner = $spAcl.GetOwner([System.Security.Principal.SecurityIdentifier]).Value
  if (-not (@($SidSystem, $SidAdmins, $SidTi) -contains $spOwner)) { Stop-Gate 20 'stage_parent_owner' $spOwner }
  $trusted = @($SidSystem, $SidAdmins, $SidTi)
  # inherit-only ACEs count too (fail-closed): they hand write access to children
  $writeMask = 0x2 -bor 0x4 -bor 0x10 -bor 0x40 -bor 0x100 -bor 0x10000 -bor 0x40000 -bor 0x80000 -bor 0x40000000 -bor 0x10000000
  $adminCanCreate = $false
  foreach ($ace in $spAcl.Access) {
    if ($ace.AccessControlType -ne [System.Security.AccessControl.AccessControlType]::Allow) { continue }
    $sid = $ace.IdentityReference.Translate([System.Security.Principal.SecurityIdentifier]).Value
    $mask = [int]$ace.FileSystemRights
    if ($trusted -contains $sid) {
      if ($sid -eq $SidAdmins -and ((($mask -band 0x4) -ne 0) -or (($mask -band 0x40000000) -ne 0) -or (($mask -band 0x10000000) -ne 0))) {
        $adminCanCreate = $true
      }
      continue
    }
    if (($mask -band $writeMask) -ne 0) { Stop-Gate 20 'stage_parent_nonadmin_write' ("{0};{1}" -f $sid, $mask) }
  }
  if (-not $adminCanCreate) { Stop-Gate 20 'stage_parent_admin_cannot_create' '' }

  # ---- gate 21: names -------------------------------------------------------
  if (Test-Path -LiteralPath $RootPath) { Stop-Gate 21 'target_exists' $RootPath }
  $StageDir = Join-Path $StageParent ('W18-Stage-' + [System.Guid]::NewGuid().ToString('N'))
  if (Test-Path -LiteralPath $StageDir) { Stop-Gate 21 'stage_name_exists' $StageDir }

  # ---- gate 22: create and verify staging directory -------------------------
  try { [void][System.IO.Directory]::CreateDirectory($StageDir, (New-StageDirSecurity)) }
  catch { Stop-Gate 22 'stage_create_failed' ($_.Exception.GetType().FullName) }
  if (-not (Test-Path -LiteralPath $StageDir -PathType Container)) { Stop-Gate 22 'stage_missing_after_create' $StageDir }
  $stItem = Get-Item -LiteralPath $StageDir -Force
  if (($stItem.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) { Stop-Gate 22 'stage_reparse' $StageDir }
  $stEntries = @(Get-ChildItem -LiteralPath $StageDir -Force)
  if ($stEntries.Count -ne 0) { Stop-Gate 22 'stage_not_empty' ("{0} entries" -f $stEntries.Count) }
  $ageSec = [Math]::Abs(([DateTime]::UtcNow - $stItem.CreationTimeUtc).TotalSeconds)
  if ($ageSec -gt 120) { Stop-Gate 22 'stage_creation_time' ('{0:N1}s' -f $ageSec) }
  $dirParts = @(
    ('0;{0};{1};3;0' -f $SidSystem, $RightsFull),
    ('0;{0};{1};3;0' -f $SidAdmins, $RightsFull),
    ('0;{0};{1};3;0' -f $SidUsers, $RightsReadEx)
  )
  $fileParts = @(
    ('0;{0};{1};0;0' -f $SidSystem, $RightsFull),
    ('0;{0};{1};0;0' -f $SidAdmins, $RightsFull),
    ('0;{0};{1};0;0' -f $SidUsers, $RightsReadEx)
  )
  $r = Test-AclExact $StageDir $dirParts $true $SidAdmins
  if ($r -ne 'ok') { Stop-Gate 22 'stage_acl' $r }

  # ---- gate 23: write both bodies (create-new only) -------------------------
  $parentPath = Join-Path $StageDir $ParentName
  $childPath = Join-Path $StageDir $ChildName
  try { Write-BodyFile $parentPath $parentBytes }
  catch { Stop-Gate 23 'write_parent' ($_.Exception.GetType().FullName) }
  try { Write-BodyFile $childPath $childBytes }
  catch { Stop-Gate 23 'write_child' ($_.Exception.GetType().FullName) }

  # ---- gate 24: read-back and per-file ACL ----------------------------------
  Test-BodyFile $parentPath $parentBytes $ParentSha $fileParts 24 'parent'
  Test-BodyFile $childPath $childBytes $ChildSha $fileParts 24 'child'

  # ---- gate 25: publish by rename -------------------------------------------
  if (Test-Path -LiteralPath $RootPath) { Stop-Gate 25 'target_exists_before_publish' $RootPath }
  try { [System.IO.Directory]::Move($StageDir, $RootPath) }
  catch {
    $msg = $_.Exception.GetType().FullName + ': ' + $_.Exception.Message
    if (Test-Path -LiteralPath $RootPath) { Stop-Gate 25 'publish_conflict' $msg }
    Stop-Gate 25 'publish_failed' $msg
  }
  $StageDir = $RootPath

  # ---- gate 26: post-publish verification -----------------------------------
  $rootItem = Get-Item -LiteralPath $RootPath -Force
  if (($rootItem.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) { Stop-Gate 26 'root_reparse' $RootPath }
  $items = @(Get-ChildItem -LiteralPath $RootPath -Force)
  if ($items.Count -ne 2) { Stop-Gate 26 'root_member_count' ("{0}" -f $items.Count) }
  $names = @($items | ForEach-Object { $_.Name })
  foreach ($n in @($ParentName, $ChildName)) {
    if (-not ($names -ccontains $n)) { Stop-Gate 26 'root_member_missing' $n }
  }
  foreach ($it in $items) { if ($it.PSIsContainer) { Stop-Gate 26 'root_member_is_directory' $it.Name } }
  $r = Test-AclExact $RootPath $dirParts $true $SidAdmins
  if ($r -ne 'ok') { Stop-Gate 26 'root_acl' $r }
  Test-BodyFile (Join-Path $RootPath $ParentName) $parentBytes $ParentSha $fileParts 26 'post_parent'
  Test-BodyFile (Join-Path $RootPath $ChildName) $childBytes $ChildSha $fileParts 26 'post_child'

  # ---- report ---------------------------------------------------------------
  Write-Output 'STAGE_RESULT=OK'
  Write-Output ("STAGE_ROOT={0}" -f $RootPath)
  Write-Output ("STAGE_PARENT={0}" -f $StageParent)
  Write-Output ("STAGE_PARENT_NAME={0}" -f $ParentName)
  Write-Output ("STAGE_PARENT_BYTES={0}" -f $parentBytes.Length)
  Write-Output ("STAGE_PARENT_SHA256={0}" -f $ParentSha)
  Write-Output ("STAGE_CHILD_NAME={0}" -f $ChildName)
  Write-Output ("STAGE_CHILD_BYTES={0}" -f $childBytes.Length)
  Write-Output ("STAGE_CHILD_SHA256={0}" -f $ChildSha)
  Write-Output ("STAGE_CONTROL_R2_BYTES={0}" -f $ctrlBytes.Length)
  Write-Output ("STAGE_CONTROL_R2_SHA256={0}" -f $CtrlSha)
  Write-Output 'STAGE_CONTROL_R2_EQUALS_KNOWN=True'
  Write-Output 'STAGE_CONTROL_R2_EQUALS_APPROVED=False'
  Write-Output 'STAGE_COMPILER=none'
  Write-Output 'STAGE_TEMP_FILES=none'
  exit 0
}
catch {
  Stop-Gate 91 'unclassified' ($_.Exception.GetType().FullName + ': ' + $_.Exception.Message)
}
```

---

## §4 外部长度/SHA（本稿围栏内容）

- 行数 / 字节：`351` 行 / `20572` B（本稿第 107 行开围栏、第 459 行闭围栏；围栏内容即第 108–458 行）
- SHA-256：`35dd32c91c2720634d339a5373da9d934985d9c2d483a3ed0ba113cb26dc3b44`
- 全文 ASCII（非 ASCII 字节 0），PS 5.1 Parser 内存解析：3,286 tokens / 0 errors；10 个函数、2 处 `exit`（`Stop-Gate` 内 1 处、末行 1 处）。
- 定义：围栏内文本按 LF 连接、**末行不加 LF**、UTF-8 编码；全文 ASCII，故 UTF-8 与 ASCII 字节一致，无 BOM、无 CR、无编码歧义。

> 按 M1：正文哈希由裁定方独立钉定，候选**不嵌入自身完整哈希**（避免循环约束）。机主在执行前用裁定方保存的外部 pin 核已落位原字节；运行时自报不能代替这一步。

---

## §5 排他落位语义（为什么不是"先检查再普通复制"）

| 门 | 动作 | 失败码 |
|---|---|---|
| 11 | 宿主：5.1、x64、exe 路径、长度、SHA | 11 |
| 19 | `CreateDirectory(String,DirectorySecurity)`、`Directory.Move`、7 参 `FileStream`、枚举成员（含"无 `ReadWrite`"） | 19 |
| 10 | 六件前像 pin + 行模型逐字节重建 + 三处切片 pin + 负控三条 | 10 |
| 20 | P-S 存在、三处无 reparse、路径根相同、所有者受信、非受信主体无写/删子项、管理员可建 | 20 |
| 21 | 固定根不存在；GUID 暂存名不存在 | 21 |
| 22 | 建目录（创建时即带最终 SD，受保护、无继承）→ 空 → 非 reparse → 创建时间窗 → ACL 集合等值 | 22 |
| 23 | 两正文各自 `CreateNew` + `FileShare::None` + 创建时即带最终文件 SD | 23 |
| 24 | 逐字节读回 + 长度 + SHA + 文件 ACL 集合等值 | 24 |
| 25 | 再查固定根不存在 → `Directory.Move`（目标存在即失败；跨卷即失败） | 25 |
| 26 | 发布后：成员恰两件、非目录、逐件长度/SHA/ACL、根 ACL/reparse | 26 |

关键点：

1. **不复制任何既有对象。** 正文来自内存中的切片，写入只有一次 `CreateNew`；发布只有一次 rename。没有"先写临时文件再复制过去"的路径，因此不存在被换入的中间对象。
2. **`CreateDirectory` 会返回既有目录**——这正是 12 号裁定指出的"可返回已有对象"问题。本稿不靠它证明来源，而是把来源证明放在 §1.1 的五条合取上；另外建后立即做空目录、ACL 集合等值、创建时间窗三项独立核验，任一不符即 22 失败（此时尚未写正文）。
3. **SD 在创建时施加，不是建后补。** 目录与两个文件都通过创建 API 的 security 参数一次落定，且 `SetAccessRuleProtection($true,$false)` 关掉继承，因此 P-S 与 ProgramData 的继承 ACE 不会叠加进来。
4. **目标存在即失败有两道**（21 与 25 各一次），且 rename 本身不会再覆盖：`Directory.Move` 目标已存在时抛异常。
5. **失败不清理**：22 之后任何失败都保留暂存目录并打印其全路径，供只读取证；不重试、不换名、不改 SD、不降级。

---

## §6 真实执行者与写面

- **执行者**：机主本人，一次提升的交互式 PowerShell 5.1 x64 控制台（与 011 同一执行者假设；Harness 不代跑、不提权）。M3 的"单次操作、无其他受信写入者并发"是这一假设的显式前提。
- **写面（仅此三处，别无其它）**：
  1. `C:\ProgramData\Microsoft\W18-Stage-<GUID>\`（目录，创建即带最终 SD）
  2. 其下 `owner-parent-v3.ps1`、`w18-readback-v3.ps1`（`CreateNew`，创建即带最终文件 SD）
  3. 发布：该目录改名为 `C:\ProgramData\W18-Owner-20261121\`（rename，不新增字节）
- **读面**：§2.1 六个文件、宿主 exe（整文件读入算哈希）、P-S 与两处祖先的属性/ACL。
- **不写**：Program Files、`C:\Windows\*`、ProgramData 根（除改名落位）、任何临时目录、注册表、事件日志（不建自定义源）、网络。
- **不产生**：`.claim-*`、`run-claim.json`、creation-receipt、readback 产物——那些是父端与子端在被授权运行后才做的事，本候选不做。

---

## §7 未证与不声称

1. **不声称宿主零活动**：本稿结论只覆盖候选的显式行为（无编译器、无 `Add-Type`、无子进程、无临时文件、无网络、无复制回退）。Windows 自身（Defender、索引器、审计、ETW）仍可能有活动，本稿不测也不排除。
2. **不声称已解决加载/签名**：M2 未签发。本稿不提交 `-File` 调用、不改执行策略、不复制到 Program Files、不以 `\\?\`、`..\` 或内存求值规避签名拒绝；16:13 的历史拒绝以已留存证据为准，不再重放。
3. **不声称"SDDL 相等 = 本次创建"**（§1.1、§5.2）。
4. **不声称最终根不可被普通用户删除/替换**：只有 ACL 推断（§1.4），未做运行验证；也不声称 `C:\ProgramData` 这个位置本身满足 C3。
5. **不声称父端可运行**：本候选只暂存，不启动父端；父端执行、子端读回、账号创建、编译、部署、W 各自另票。

---

## §8 本轮只读行为清单

- 已做（全部只读）：`Get-Acl`/`Get-Item` 属性与 SDDL、`Test-Path`、目录枚举计数、`ReadAllLines`/`ReadAllBytes` + SHA-256 复算、路径根与卷类型查询、v7 目录清单。
- 未做：未建目录/文件/账号；未编译、未调用 `Add-Type`；未暂存；未运行候选或父端；未消费 011；未改任何 pin、策略、台账、索引；旧两根（`s1a-root-20261119b`、`w-terminal-20261119b`）原地未动。

---

## §9 待裁（三件）

1. **P-S 是否成立**：接受 `C:\ProgramData\Microsoft` 作为暂存父目录（它本身满足 C3，§1.2 已实测）。附着的问题：011 的固定根落在 `C:\ProgramData` 之下，而该父目录按本稿 fail-closed 的 C3 是不合格的；若裁定方要求最终根位置也满足 C3，须把固定根移到 P-S 之下并重签 011 票面输入（§1.4）。
2. **候选正文是否受理**：以 §3 围栏 + §4 外部 pin 为下一次一次性执行的唯一对象；受理后是否签发执行票、何时执行，由裁定方定。
3. **M2 交付渠道仍未决**：候选文本如何落到可加载位置、由谁核验、以什么凭据证明"发布者与加载准入"，均未获批。在 M2 之前，本候选**不可运行**；也不存在"先把候选放到某处试一下"的过渡授权。
