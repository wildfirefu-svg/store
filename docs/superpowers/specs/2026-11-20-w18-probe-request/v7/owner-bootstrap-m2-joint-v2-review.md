# W18 owner bootstrap — M2 联合送审 v2（正文，未执行）

本稿只交文本。本轮不执行候选、不发布、不签名、不复制、不设信任、不建目录、
不加载探针、不启父子、不建账号、不跑 W。范围＝ADJ-20261125-001 第②③点。

## 0. 本稿包含什么

| # | 交付项 | 位置 |
| --- | --- | --- |
| 1 | 未签引导正文，全文唯一围栏 | §6 |
| 2 | 提取规则、长度、完整 SHA256 | §6.1 |
| 3 | 相对 20,659 B 勘误前像的差异 | §3、§7 |
| 4 | 两处字节比较改为「长度 + 逐字节相等」 | §3.1、§3.2 |
| 5 | Base64 大小写负例与等长突变负例（实测） | §4 |
| 6 | 发布父目录写前门 gate 27，与暂存父门分离 | §3.4、§5 |
| 7 | Parser 结果 | §6.2 |
| 8 | 证据矩阵；首次写 P1 前必须由外部工具完成什么 | §8、§5.2 |

## 1. 输入与身份

| 件 | 长度 | SHA256 |
| --- | --- | --- |
| 勘误前像 v7/erratum-20261123-w18-gate10-variable-shadow.md | 31,200 | 7b198c69ac9a2240c20b851232fc7bebe8ee4ab311fd142ad8d859ae0e55d333 |
| r4 父端复核正文 | 43,547 | 05dbe0f01252b2df15173a781ac12f0c9f760df96b50b649e07efba7b7b56b11 |
| 011 票（未消费） | 2,856 | a37de01b53bfc100a6e0c7f252c6340fd07498fcfb9723804af68c7b284c918c |
| ADJ-20261125-001 设计 | 6,609 | 86d855754c8ef6aeb71b9d9a8cff8cc7450f2c770fe796e4c34bba2fec705afb |

四件在本轮写本稿之前均已重读并重算摘要。写前 v7 目录有 12 件，无一被改、
改名或删除；本稿是唯一新增件。

## 2. 前像的提取口径（为什么会有两个数）

勘误文件 31,200 B，LF 段 479，CR 字节 0。开围栏在 1-based 第 60 行，闭合围栏
第 412 行，其间 351 行。

| 口径 | 长度 | SHA256 |
| --- | --- | --- |
| A：351 行以 LF 连接，末行后不加 LF | 20,659 | 6284dc2ebf19ae5fa290ac66ed9d980baf4d794e76c41062b2a05ccfe3ee8b0b |
| B：同 351 行，末行后恰好一个 LF | 20,660 | e3244ea8b77a149ca026c68b237269e946c9f197d526ac76581ef6a2c00fc7b0 |

勘误自钉的 20,659 B 是口径 A。本稿 §6 用口径 B，因为写入文件后加载器读到
的就是「行以 LF 连接 + 末尾一个 LF」。两个数都给出，避免任何人猜某个数属于哪
个口径。两段文本内容完全相同，只差末尾一个 LF；下文每处比较都注明所用口径。

## 3. 改了什么（9 处，无删行）

351 行前像全部保留，只有两行被原地替换：前像 L94（行模型比较）与 L166（正文
字节比较）。其余为插入。

| 改动 | 前像锚点 | 新行号 | 规模 | 行数变化 |
| --- | --- | --- | --- | --- |
| 头部声明：gate 27 不是 P1 落位证据 | L8 之后 | L9–L9 | 1 行 | +1 |
| 退出码表新增 27 | L21 之后 | L23–L23 | 1 行 | +1 |
| 新增 $PubParent / $P1Parent / $P1Path | L32 之后 | L35–L37 | 3 行 | +3 |
| 新增 $SidCreatorOwner 与 $RootSddl/$PubSddl/$P1Sddl 三条精确 pin | L63 之后 | L69–L72 | 4 行 | +4 |
| 行模型比较：Base64 文本比较 → 长度门 + 逐字节循环 | L94 | L103–L106 | 1 行 → 4 行 | +3 |
| 新增 Get-AceSid（解析失败记 unresolved，仍参与掩码判定） | L152 之后 | L165–L169 | 5 行 | +5 |
| 正文比较：Base64 文本比较 → 逐字节循环（长度门 L165 已存在） | L166 | L183–L185 | 1 行 → 3 行 | +2 |
| 新增 gate 27（发布父 / 卷根 / P1 父，只读策略门） | L265 之后 | L285–L333 | 49 行 | +49 |
| 报告新增 5 行（含 P1_LANDING_EVIDENCE=none_in_script） | L344 之后 | L413–L417 | 5 行 | +5 |

改后正文：**424 行 / 25728 B**（口径 A），口径 B 为 25729 B。

### 3.1 行模型比较（新 L103–L106）

前像 L94 用 `-ne` 比较两段 `ToBase64String` 结果。PowerShell 的 `-ne` 对字符串
不区分大小写，因此这不是字节相等。§4 在真实父端正文字节上实测了三种突变，旧
写法全部返回 False（即放行）。

新写法先比长度，再逐字节比较，并在不等时报出第一个偏移。长度相等 + 全部字节
相等就是字节相等；不再经过任何编码，大小写折叠无从掩盖差异。

### 3.2 正文比较（新 L184–L186）

前像 L165 已有长度门，因此这里只替换比较本身，改为同样的字节循环，退出码由
调用方传入。

### 3.3 Get-AceSid（新 L165–L169）

前像 gate 20 用裸 `Translate` 解析 ACE 身份（L254）。本机实测：该调用对 `AC`
（S-1-15-2-1）与 `S-1-15-2-2` 抛 IdentityNotMappedException，而这两条 ACE 就
在 C:\Program Files 的 DACL 里。若 gate 27 照抄裸调用，一个只读策略检查会变
成退出 91 的未分类异常，与真正的未分类失败不可区分。改为回退 `unresolved:<原
值>`，这类 ACE 仍参与掩码判定，不被跳过。

### 3.4 gate 27（新 L285–L333）

位置在 gate 20 之后、gate 21 之前，即任何写入之前；本身不写。一次循环检查三个
路径：卷根 C:\、发布父 C:\ProgramData、P1 父 C:\Program Files。每个路径判：

1. 存在且是目录；
2. 不是重解析点；
3. 所有者是 SYSTEM / Administrators / TrustedInstaller；
4. DACL 受保护（无继承 ACE）；
5. `$acl.Sddl` 与 pin 逐字符相等；
6. 再逐 ACE 语义判：受信 SID 跳过，CreatorOwner 按 §5.3 处理，其余 SID 不得带
   危险位（DELETE、DELETE_CHILD、WRITE_DAC、WRITE_OWNER）；发布父上不得带
   抢占位以外的任何权限；P1 父上不得带任何写位。

三条 SDDL pin 是新常量，长度分别 223 / 105 / 501 字符（C:\、C:\ProgramData、
C:\Program Files）。

### 3.5 其余改动

- 头部加一行声明：gate 27 不是 P1 的落位证据；
- 头部退出码表加 27；
- 加三个路径常量（$PubParent、$P1Parent、$P1Path）与一个 SID 常量；
- 报告加 5 行，含 STAGE_P1_LANDING_EVIDENCE=none_in_script。

## 4. 负例（实测，不是推演）

在 Windows PowerShell 5.1（5.1.19041.7181，x64）上，对真实父端正文（29,816 B，
Base64 形态 39,756 字符）逐例只改一个字节：

| 例 | 偏移 | 字节 | 三元组前后 | 旧 `-ne` | `-cne` | 长度不变 |
| --- | --- | --- | --- | --- | --- | --- |
| K1 | 0 | 0x23 → 0x8B | IyBX / iyBX | False | True | 是 |
| K2 | 27 | 0x64 → 0xCC | ZG93 / zG93 | False | True | 是 |
| K4 | 81（第 1 行末 LF） | 0x0A → 0x72 | CiMg / ciMg | False | True | 是 |
| N0 | 极小向量 | 0x00 → 0x68 | AA== / aA== | False | True | 是 |
| C+ | 不改 | — | 完全相同 | False | False | 是 |

机制：Base64 每 3 字节一组编成 4 个字符，首字符只由第 1 字节高 6 位决定。给一
个 ≤103 的字节加 104（=4×26），首字符往后移 26 位，A..Z 正好落到 a..z，其余
字符不变；两个串只差大小写，大小写不敏感的 `-ne` 判相等，字节循环在该偏移停。
C+ 是对照：未突变的正文必须仍然通过，实测通过。

五种情形长度都不变，所以只加长度门并不能拦住它们；两处比较因此都必须逐字节。

## 5. gate 27 证明什么、不证明什么

### 5.1 它证明

在引导器运行的那一刻，卷根、发布父、P1 父就是本稿 pin 的那三个对象，且不存在
能删除、改 ACL、夺所有者，或在发布父上从非特权主体抢走固定名的非受信 ACE。
配合 gate 21（固定根不存在）与 gate 25（`Directory.Move` 之前目标不存在、Move
失败即报发布冲突），非特权主体抢占固定名应表现为失败而非静默成功。

### 5.2 它不证明什么，以及首次写 P1 前必须已由外部工具完成什么

gate 27 是策略门。它运行时，P1 文件要么已在、要么未在，无论哪种，引导器都没
观察过那次写入。所以它不能提供落位证据，正文自己也在报告里写明：
STAGE_P1_LANDING_EVIDENCE=none_in_script。

**首次写 P1 之前，下列检查必须已经由引导器之外的具名工具完成：** 下表第 4 项
（执行写入的工具之身份与来源）、第 5 项（排他创建与安全流）、第 6 项（从验证
到加载期间不可替换）、第 1–3 项（哪个主体、哪个宿主、何种有效策略）。引导器
无法代做：它启动时写入已发生，而尚未落位的工具也无法验证自己的落位。

### 5.3 为什么单列 CreatorOwner

C:\ProgramData 与 C:\Program Files 都有一条给 S-1-3-0（CREATOR OWNER）的
可继承 GA。该 SID 静态无法解析为具体主体，含义是「谁创建子项谁得到」。静默
排除会藏掉一条真实授权；一律拒绝又会把真实现状判为不合规。正文因此只在它可
继承时接受，计入报告 STAGE_PLACEHOLDER_ACES，若以非继承形式直接出现则停。
这也是「精确 SDDL pin 必须与语义判定并存」的原因：占位符只有 pin 处能固定。

### 5.4 为什么发布父必须另设门

ADJ-20261123-002 已否掉用暂存父检查替代发布父检查。两个父目录恰恰在关键属性
上相反：C:\ProgramData\Microsoft 对普通用户没有写位（WD 只读），而
C:\ProgramData 给 BU 写/追加/建文件/建子目录（0x116，可继承）。暂存父门检查
前者，对后者一字未提，而抢占问题正出在后者的写位上。gate 27 两类分别判。

## 6. 引导正文（未签，全文唯一围栏）

下一行开围栏，正文结束后一行闭合，全文不存在第二处三反引号。

```powershell
# =============================================================================
# W18-OWNER-STAGE  (BCL only)  --  review text, not executed
# -----------------------------------------------------------------------------
# Stages two approved bodies into a protected staging directory inside an
# admin-only parent, then publishes that directory under its fixed name by
# rename.  No compiler, no Add-Type, no child process, no temp file, no
# copy-back, no launch of the parent.
# Loading/delivery channel is NOT approved (ADJ-20261122-001, M2).
# Gate 27 is read-only policy; it is not landing evidence for the P1 file.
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
#  27  publish parent / volume root / P1 parent policy (read-only, no writes)
#  91  unclassified failure
# =============================================================================

Set-StrictMode -Version 2
$ErrorActionPreference = 'Stop'

$HostPath    = 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
$HostBytes   = 455680
$HostSha     = '9785001b0dcf755eddb8af294a373c0b87b2498660f724e76c4d53f9c217c7a3'
$StageParent = 'C:\ProgramData\Microsoft'
$RootPath    = 'C:\ProgramData\W18-Owner-20261121'
$PubParent   = 'C:\ProgramData'
$P1Parent    = 'C:\Program Files'
$P1Path      = 'C:\Program Files\w18-owner-bootstrap-20261121.ps1'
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
$SidCreatorOwner = 'S-1-3-0'
$RootSddl    = 'O:S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464G:S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464D:PAI(A;;LC;;;AU)(A;OICIIO;SDGXGWGR;;;AU)(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x1200a9;;;BU)'
$PubSddl     = 'O:SYG:SYD:PAI(A;OICIIO;GA;;;CO)(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x1200a9;;;BU)(A;CI;DCLCRPCR;;;BU)'
$P1Sddl      = 'O:S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464G:S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464D:PAI(A;OICIIO;GA;;;CO)(A;OICIIO;GA;;;SY)(A;;0x1301bf;;;SY)(A;OICIIO;GA;;;BA)(A;;0x1301bf;;;BA)(A;OICIIO;GXGR;;;BU)(A;;0x1200a9;;;BU)(A;CIIO;GA;;;S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464)(A;;FA;;;S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464)(A;;0x1200a9;;;AC)(A;OICIIO;GXGR;;;AC)(A;;0x1200a9;;;S-1-15-2-2)(A;OICIIO;GXGR;;;S-1-15-2-2)'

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
  if ($rebuilt.Length -ne $raw.Length) { Stop-Gate 10 ($Tag + '_line_model_len') ("{0} != {1}" -f $rebuilt.Length, $raw.Length) }
  for ($bi = 0; $bi -lt $raw.Length; $bi++) {
    if ($rebuilt[$bi] -ne $raw[$bi]) { Stop-Gate 10 ($Tag + '_line_model') ("offset {0}" -f $bi) }
  }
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

function Get-AceSid([System.Security.AccessControl.FileSystemAccessRule]$Rule) {
  try { return $Rule.IdentityReference.Translate([System.Security.Principal.SecurityIdentifier]).Value }
  catch { return ('unresolved:' + $Rule.IdentityReference.Value) }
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
  for ($bi = 0; $bi -lt $Bytes.Length; $bi++) {
    if ($rb[$bi] -ne $Bytes[$bi]) { Stop-Gate $Code ($Tag + '_bytes') ("offset {0}" -f $bi) }
  }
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

  $parentActBytes = Join-Lf (Get-Slice $r4 116 638)
  if ($parentActBytes.Length -ne $ParentBytes) { Stop-Gate 10 'parent_length' ("{0}" -f $parentActBytes.Length) }
  if ((Get-Sha256Hex $parentActBytes) -ne $ParentSha) { Stop-Gate 10 'parent_sha256' '' }

  $v3Body = Get-Slice $v3 36 955
  if ($v3Body.Count -ne 920) { Stop-Gate 10 'v3_body_count' ("{0}" -f $v3Body.Count) }
  $patchR3 = Get-Slice $r3 73 130
  $patchR2 = Get-Slice $r2 87 144
  if ($patchR3.Count -ne 58) { Stop-Gate 10 'patch_r3_count' ("{0}" -f $patchR3.Count) }
  if ($patchR2.Count -ne 58) { Stop-Gate 10 'patch_r2_count' ("{0}" -f $patchR2.Count) }

  $childActBytes = Join-Lf (@($v3Body[0..411]) + $patchR3 + @($v3Body[436..919]))
  $ctrlActBytes  = Join-Lf (@($v3Body[0..411]) + $patchR2 + @($v3Body[436..919]))
  $childActSha = Get-Sha256Hex $childActBytes
  $ctrlActSha  = Get-Sha256Hex $ctrlActBytes
  if ($childActBytes.Length -ne $ChildBytes) { Stop-Gate 10 'child_length' ("{0}" -f $childActBytes.Length) }
  if ($childActSha -ne $ChildSha) { Stop-Gate 10 'child_sha256' $childActSha }
  if ($ctrlActBytes.Length -ne $CtrlBytes) { Stop-Gate 10 'control_length' ("{0}" -f $ctrlActBytes.Length) }
  if ($ctrlActSha -ne $CtrlSha) { Stop-Gate 10 'control_sha256' $ctrlActSha }
  if ($childActSha -eq $ctrlActSha) { Stop-Gate 10 'control_not_distinct' '' }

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

  # ---- gate 27: publish parent, volume root, P1 parent (read-only) ----------
  # Policy gate only.  It cannot be landing evidence for the P1 file: when this
  # gate runs, that file is already present and this script never saw the write.
  if ([System.IO.Path]::GetDirectoryName($RootPath) -ne $PubParent) { Stop-Gate 27 'publish_parent_path' $RootPath }
  if ([System.IO.Path]::GetDirectoryName($P1Path) -ne $P1Parent) { Stop-Gate 27 'p1_parent_path' $P1Path }
  if (Test-Path -LiteralPath $RootPath) { Stop-Gate 27 'publish_target_present' $RootPath }
  if (Test-Path -LiteralPath $P1Path) { Stop-Gate 27 'p1_already_present' $P1Path }
  $preemptMask = 0x2 -bor 0x4 -bor 0x10 -bor 0x100
  $dangerMask  = 0x40 -bor 0x10000 -bor 0x40000 -bor 0x80000
  $preemptAccepted = $false
  $placeholderAces = 0
  foreach ($pp in @(
    @{ Path = 'C:\'; Sddl = $RootSddl; Class = 'root' },
    @{ Path = $PubParent; Sddl = $PubSddl; Class = 'publish' },
    @{ Path = $P1Parent; Sddl = $P1Sddl; Class = 'p1' }
  )) {
    if (-not (Test-Path -LiteralPath $pp.Path -PathType Container)) { Stop-Gate 27 ($pp.Class + '_missing') $pp.Path }
    $pi = Get-Item -LiteralPath $pp.Path -Force
    if (($pi.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) { Stop-Gate 27 ($pp.Class + '_reparse') $pp.Path }
    $pa = Get-Acl -LiteralPath $pp.Path
    $po = $pa.GetOwner([System.Security.Principal.SecurityIdentifier]).Value
    if (-not ($trusted -contains $po)) { Stop-Gate 27 ($pp.Class + '_owner') $po }
    if (-not $pa.AreAccessRulesProtected) { Stop-Gate 27 ($pp.Class + '_dacl_unprotected') $pp.Path }
    if ($pa.Sddl -ne $pp.Sddl) { Stop-Gate 27 ($pp.Class + '_sddl_drift') ($pp.Path + ' :: ' + $pa.Sddl) }
    foreach ($ace in $pa.Access) {
      if ($ace.AccessControlType -ne [System.Security.AccessControl.AccessControlType]::Allow) { continue }
      $sid = Get-AceSid $ace
      if ($trusted -contains $sid) { continue }
      $mask = [int]$ace.FileSystemRights
      $inhOnly = (($ace.PropagationFlags -band [System.Security.AccessControl.PropagationFlags]::InheritOnly) -ne 0)
      if ($sid -eq $SidCreatorOwner) {
        # statically unresolvable placeholder: accepted only as an inheritable
        # grant to the creator of a child, and only because the whole SDDL above
        # is pinned character for character; a direct grant stops here.
        if (-not $inhOnly) { Stop-Gate 27 ($pp.Class + '_creator_owner_direct') ("{0}" -f $mask) }
        $placeholderAces++
        continue
      }
      if (($mask -band $dangerMask) -ne 0) { Stop-Gate 27 ($pp.Class + '_untrusted_danger') ("{0};{1}" -f $sid, $mask) }
      if ($pp.Class -eq 'publish') {
        if (($mask -band (-bnot $preemptMask)) -ne 0) { Stop-Gate 27 'publish_untrusted_rights' ("{0};{1}" -f $sid, $mask) }
        if ($inhOnly) { Stop-Gate 27 'publish_preempt_inherit_only' $sid }
        $preemptAccepted = $true
      } elseif ($pp.Class -eq 'p1') {
        if (($mask -band $writeMask) -ne 0) { Stop-Gate 27 'p1_untrusted_write' ("{0};{1}" -f $sid, $mask) }
      }
    }
  }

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
  try { Write-BodyFile $parentPath $parentActBytes }
  catch { Stop-Gate 23 'write_parent' ($_.Exception.GetType().FullName) }
  try { Write-BodyFile $childPath $childActBytes }
  catch { Stop-Gate 23 'write_child' ($_.Exception.GetType().FullName) }

  # ---- gate 24: read-back and per-file ACL ----------------------------------
  Test-BodyFile $parentPath $parentActBytes $ParentSha $fileParts 24 'parent'
  Test-BodyFile $childPath $childActBytes $ChildSha $fileParts 24 'child'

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
  Test-BodyFile (Join-Path $RootPath $ParentName) $parentActBytes $ParentSha $fileParts 26 'post_parent'
  Test-BodyFile (Join-Path $RootPath $ChildName) $childActBytes $ChildSha $fileParts 26 'post_child'

  # ---- report ---------------------------------------------------------------
  Write-Output 'STAGE_RESULT=OK'
  Write-Output ("STAGE_ROOT={0}" -f $RootPath)
  Write-Output ("STAGE_PARENT={0}" -f $StageParent)
  Write-Output ("STAGE_PARENT_NAME={0}" -f $ParentName)
  Write-Output ("STAGE_PARENT_BYTES={0}" -f $parentActBytes.Length)
  Write-Output ("STAGE_PARENT_SHA256={0}" -f $ParentSha)
  Write-Output ("STAGE_CHILD_NAME={0}" -f $ChildName)
  Write-Output ("STAGE_CHILD_BYTES={0}" -f $childActBytes.Length)
  Write-Output ("STAGE_CHILD_SHA256={0}" -f $ChildSha)
  Write-Output ("STAGE_CONTROL_R2_BYTES={0}" -f $ctrlActBytes.Length)
  Write-Output ("STAGE_CONTROL_R2_SHA256={0}" -f $CtrlSha)
  Write-Output 'STAGE_CONTROL_R2_EQUALS_KNOWN=True'
  Write-Output 'STAGE_CONTROL_R2_EQUALS_APPROVED=False'
  Write-Output 'STAGE_GATE27=ok'
  Write-Output ("STAGE_PUBLISH_PREEMPT_ACCEPTED={0}" -f $preemptAccepted)
  Write-Output ("STAGE_PLACEHOLDER_ACES={0}" -f $placeholderAces)
  Write-Output 'STAGE_PUBLISH_PREEMPT_ENFORCED_BY=gate21_target_exists,gate25_target_exists_before_publish,gate25_publish_conflict'
  Write-Output 'STAGE_P1_LANDING_EVIDENCE=none_in_script'
  Write-Output 'STAGE_COMPILER=none'
  Write-Output 'STAGE_TEMP_FILES=none'
  exit 0
}
catch {
  Stop-Gate 91 'unclassified' ($_.Exception.GetType().FullName + ': ' + $_.Exception.Message)
}
```

### 6.1 提取规则与身份

取两条围栏行之间的全部行，按序以单个 LF 连接，末行之后恰好补一个 LF，即口径
B。

| 形态 | 行数 | 长度 | SHA256 |
| --- | --- | --- | --- |
| A（无末 LF） | 424 | 25728 | 1220efd75e94cfaadf65dfd686463ef11d341e3d949979adff2d513d89a6315c |
| B（含末 LF） | 25729 | 25729 | 227a57033a4384a66041eba3f1824314ff7858ffa2a17a98e9026af73eed4f41 |

写盘后复核的性质：正文纯 ASCII、CR 字节 0、无 BOM、全文只此一处围栏、围栏内容
与上表哈希逐字节一致。

### 6.2 Parser

在同一 Windows PowerShell 5.1 宿主上，用
System.Management.Automation.Language.Parser::ParseInput 对上面的正文做内存
解析，未落任何 .ps1 文件。

Parser::ParseInput 在内存中解析本节上方正文（口径 A，无末 LF，未落任何 .ps1）：**3,998 个词元 / 0 个错误**；宿主 Windows PowerShell 5.1.19041.7181 x64 的 Language.Parser。

## 7. 与前像的差异摘要

- 7 处插入、2 处原地替换、无删除；净 +73 行。
- 口径 A 净 +5069 B（20659 → 25728 B）。
- 未改：头部文字、Set-StrictMode、九项输入 pin、宿主门、BCL 重载门、gate 10
  切片与三件对照逻辑、gate 20–26、报告顺序、退出码 0/10/11/19/20–26/91。
- 实质变化只有：两处比较、新增 gate 27 及其常量与报告行。

## 8. 证据矩阵

| # | 主张 | 状态 | 依据 |
| --- | --- | --- | --- |
| 1 | 执行提升发布的究竟是哪个主体，且是机主本人 | 未测 | 仅有 16:13 该控制台的签名拒绝在案；复验被 ADJ-001 的 M2 裁定拒绝 |
| 2 | 宿主 powershell.exe 的身份与签名 | 已有 | 455,680 B / 9785001B0DCF755EDDB8AF294A373C0B87B2498660F724E76C4D53F9C217C7A3，签名 Valid，引擎 5.1.19041.7181 |
| 3 | 有效执行策略，以及提升上下文中是否相同 | 未测 | 只测过非提升的四作用域列表（CurrentUser=RemoteSigned，其余 Undefined） |
| 4 | 写 P1 的工具之身份与来源 | 未测 | 无获批工具；ADJ-001 明确不把候选身份当作加载条件 |
| 5 | 该工具排他创建 P1，且流集合安全 | 未测 | 工具未定，无可测对象 |
| 6 | 从验证到加载期间字节不可替换 | 推演 | 只有「被哈希的句柄即刻被加载（共享删除位 0）」才成立；本稿未实现 |
| 7 | 暂存父 C:\ProgramData\Microsoft 的权限 | 已有 | SDDL pin，89 字符，4 ACE，owner SYSTEM，DACL 受保护 |
| 8 | 发布父 C:\ProgramData 的权限 | 已有 | SDDL pin，105 字符，5 ACE；BU 有 0x116 可继承；无 DELETE/DELETE_CHILD/WRITE_DAC/WRITE_OWNER |
| 9 | P1 父 C:\Program Files 的权限 | 已有 | SDDL pin，501 字符，13 ACE；AU/AC/S-1-15-2-2 只有读或执行 |
| 10 | 卷根非重解析、两父同卷 | 已有 | C:\ owner TrustedInstaller、DACL 受保护、无重解析属性；两父均在其下 |
| 11 | 同卷排他发布：Move 不覆盖，占名即停 | 推演 | .NET Directory.Move 语义 + gate 21 + gate 25；未执行 |
| 12 | 临时信任的起止与撤回复核 | 未测 | 整链未获批，当前无任何常驻信任 |
| 13 | 两件未签载荷在 011 固定位置按固定参数正常加载 | 未测 | 未尝试；若策略要求签名则与 011 固定字节冲突，须另裁 |

第 1、3、12、13 项尤其不应被读成进展：它们标未测，是因为测它们就必须做本轮
不被允许做的事。

## 9. 本轮没有做的事

- 未执行候选；未落任何 .ps1；无编译器、无 Add-Type；
- 未建目录、未发布、未签名、未复制、未设信任；
- 未启父子、未做加载探针、未建账号、未跑 W；
- 未改、未改名、未删 v7 任何文件；除本件外未写任何文件；
- 011 票仍未消费，固定根仍不存在。

## 10. 待裁

1. 是否受理本稿正文作为下一步的复核文本；
2. gate 27 是否满足 ADJ-20261123-002 要求的「发布父目录写前权限检查」，还是
   要再换形态；
3. M2 渠道本身：目前无任何工具获批写 P1，因此任何依赖 P1 已存在的票都还不能
   签发；
4. 第 13 项：未签父子在 RemoteSigned 下可否加载；若不可，如何与 011 固定字节
   调和。

## 11. 残留风险

- 三条 SDDL pin 是本机此时此机的测量值。若某次系统更新改了 C:\Program Files
  的 ACL，gate 27 会停（这是设计），但也说明正文会随时间老化；这不是放宽 pin
  的许可。
- gate 27 无法证明它运行之前没有发生过写入。只有落位工具及其顺序能证明，而该
  工具尚不存在。
- CreatorOwner 占位符是按 pin 接受的，不是按解析出的主体接受的；若要解析，需
  一次带真实创建者身份的现场 ACL 读取，本稿给不出。
- 本稿不对四书、不对 W、不对任何验收作任何陈述。

