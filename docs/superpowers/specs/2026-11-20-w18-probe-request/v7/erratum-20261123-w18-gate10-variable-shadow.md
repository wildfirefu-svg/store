# 勘误 · W-18 无编译引导正文：gate 10 变量遮蔽（文本勘误，不请求执行）

- 依据：[ADJ-20261123-001](G:/project/agent/docs/handoffs/2026-11-23-w18-bcl-review-adjudication.md)
- 对象：[v7/owner-bootstrap-bcl-review.md](G:/project/agent/docs/superpowers/specs/2026-11-20-w18-probe-request/v7/owner-bootstrap-bcl-review.md)，38,941 B / 533 行 / `1b8cb81acd2d24ca2a09993ff69285c81928ca58175447aaec0ca9b39e786862`。**本勘误不修改该文件**，其 pin 与 L107–459 围栏身份保持不变。
- 性质：文本勘误。不含执行请求，不含复制落位、加载试验、运行、暂存父目录创建请求；011 未消费；未建账号、未建目录、未编译、未跑探针。
- 结论三条：①裁定所指缺陷成立，同一机制在围栏内共 5 处、21 行；②修正后同作用域大小写折叠分组由 5 降为 0，整段可替换（351 行 / 20,659 B / `6284dc2ebf19ae5fa290ac66ed9d980baf4d794e76c41062b2a05ccfe3ee8b0b`）；③"长度相同、摘要错误会被拒绝"给出期望值与实测值分离的用例矩阵，其中 child/control 的 3 个用例在修正前为假通过、修正后被拒。

## 1. 缺陷确认：同作用域内 5 处覆盖（确定性，非观测）

PowerShell 变量名不区分大小写，`$ParentBytes` 与 `$parentBytes` 在同一作用域是**同一个变量**。gate 10 用大写名承载期望常量（pin 块 L160–165），又在同一作用域用小写名接收实测值，于是实测赋值覆盖期望常量，随后的比较退化为"自己与自己比"。

| # | 期望常量（pin 块） | 实测赋值 | 被废掉的检查 | 退化结果 |
|---|---|---|---|---|
| 1 | `$ParentBytes` = 29816（L160） | `$parentBytes` = L321 | L322 `parent_length` | 恒真（长度门失效） |
| 2 | `$ChildBytes` = 51107（L162） | `$childBytes` = L332 | L336 `child_length` | 恒真（长度门失效） |
| 3 | `$ChildSha` = `15584e39…`（L163） | `$childSha` = L334 | L337 `child_sha256` | 恒真（摘要门失效） |
| 4 | `$CtrlBytes` = 51047（L164） | `$ctrlBytes` = L333 | L338 `control_length` | 恒真（长度门失效） |
| 5 | `$CtrlSha` = `b52b0d03…`（L165） | `$ctrlSha` = L335 | L339 `control_sha256` | 恒真（摘要门失效） |

仍然有效的检查（未被覆盖，或比较的是两个不同的实测值）：

- L323 `parent_sha256`：`$ParentSha` 在本围栏内没有同名实测变量，比较为真检查。
- L340 `control_not_distinct`：比较 `$childSha` 与 `$ctrlSha`，两者都是实测值且来源不同，仍能识别"负控等于正例"。
- L193–194 文档级 pin、L326/329/330 行数门：使用形参或无同名实测变量，不受影响。

因此 gate 10 的六项内容钉（parent 长度/摘要、child 长度/摘要、control 长度/摘要）中，修正前只有 parent 摘要一项真正生效；裁定所述"`$parentBytes` 覆盖长度钉、`$childSha` 与 `$ChildSha` 同一变量"两点成立，同一机制在本围栏内共 5 处。

需要注意这是**校验条件退化**，不是"实测值算错"：独立复算得到的摘要正确，但那份正确性不进入正文自身的判定，故不能替代正文自校验——与裁定意见一致。

## 2. 全围栏扫描（L108–458，351 行，123 个不同标识符）

方法：按正文自身范围提取围栏内容（不含 L107/L459 两行围栏标记），以 `\$[A-Za-z_][A-Za-z0-9_]*` 抽取全部变量引用，按 `lower()` 分组，组内多于一个写法即为折叠。

- 同作用域折叠：5 组，即上表 5 行，全部位于 gate 10 及其下游报告的实测变量。
- 跨作用域同名形参：2 组，**不构成覆盖**，本次不改：
  - `$lines`（L199，`Get-DocLines` 内）与 `$Lines`（L205 `Get-Slice`、L209 `Join-Lf` 的形参）；
  - `$sha`（L177，`Get-Sha256Hex` 内）与 `$Sha`（L191 `Get-DocLines`、L269 `Test-BodyFile` 的形参）。
- 其余 116 个标识符无折叠。

## 3. 修正正文

### 3.1 改动语义

只把**实测局部变量**改名为带 `Act`（actual）的名字，期望常量一律不动；不改门语句结构、退出码、报告字段、行数。共 29 处词元、21 行：12 行在 L321–340，9 行在下游引用。

| 改名 | 次数 | 行号（重复次数） |
|---|---|---|
| `$parentBytes` → `$parentActBytes` | 8 | 321, 322×2, 323, 404, 410, 435, 443 |
| `$childBytes` → `$childActBytes` | 8 | 332, 334, 336×2, 406, 411, 436, 446 |
| `$ctrlBytes` → `$ctrlActBytes` | 5 | 333, 335, 338×2, 448 |
| `$childSha` → `$childActSha` | 4 | 334, 337×2, 340 |
| `$ctrlSha` → `$ctrlActSha` | 4 | 335, 339×2, 340 |

未改动：pin 块 L160–165、两个摘要门与互异门的判别逻辑、`Stop-Gate` 调用形态、报告输出文本、其余 330 行。注意成员访问必须随改名（L322/336/338/443/446/448 的 `.Length`），否则改名后会变成对 `$null` 取长度。

### 3.2 修正后整段（替换原 L108–458）

以下为完整替换件，可直接整段替换原围栏内容；即本文件随后的 `powershell` 围栏内部（不含两行围栏标记）：351 行 / 20,659 B / `6284dc2ebf19ae5fa290ac66ed9d980baf4d794e76c41062b2a05ccfe3ee8b0b`，LF only、无 CR、无 BOM、全 ASCII。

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
  Write-Output 'STAGE_COMPILER=none'
  Write-Output 'STAGE_TEMP_FILES=none'
  exit 0
}
catch {
  Stop-Gate 91 'unclassified' ($_.Exception.GetType().FullName + ': ' + $_.Exception.Message)
}
```

### 3.3 自检（只读，非候选执行）

- 折叠扫描：同作用域 5 组 → **0 组**；跨作用域 `lines/lines`、`sha/Sha` 两组保持不变。
- PS 5.1 Parser（`Parser::ParseInput`，内存字符串）：3,286 tokens / **0 errors**，与未修正版一致，说明改名未引入语法变化。
- 行数 351 不变；字节 20,572 → 20,659（+87 = 29 处 × 3 字符）。
- 与未修正版逐行比对：差异恰为上表 21 行，其余 330 行字节相同。

## 4. "长度相同但摘要错误会被拒绝"：期望值与实测值分离

### 4.1 三件正文的来源与重建（按正文自身切片规则，独立复算）

| 件 | 构造 | 实测长度 | 实测 SHA-256 | 与 pin |
|---|---|---|---|---|
| parent | r4 L116–638，`-join "\n"`，无尾 LF | 29,816 | `f44b8bfb5f294b804561aaf1ddbac1fd94df3402c0da0cdd3c8ab526af2dd8fd` | 相符 |
| child | v3 L36–955 取 920 行，[0..411] + r3 L73–130（58 行）+ [436..919] | 51,107 | `15584e39b37115d8da843c67c6e6e105670dbf416e7121abe78d3cd5e508c07a` | 相符 |
| control(r2) | 同式换 r2 L87–144（58 行） | 51,047 | `b52b0d038c447b3970238d912fb86acb83dfc5a3afbf70f9d333fb4f11883b0d` | 相符（负控独立复现） |

（r4 = `v7/2026-11-21-w18-owner-account-review-r4.md`，v3 = `v7/2026-11-21-w18-readback-v3-review.md`，r3 = `v7/2026-11-21-w18-owner-account-review-r3.md`，r2 = `v7/2026-11-21-w18-owner-account-review-r2.md`。）

### 4.2 用例矩阵

| 用例 | 输入 | 长度 | SHA-256 | 修正前 gate 10 | 修正后 gate 10 |
|---|---|---|---|---|---|
| P1 | parent 原样 | 29,816 | `f44b8bfb…` | 过 | 过 |
| P2 | parent 等长 1 字节突变（偏移 1000，`=`→`Z`） | 29,816 | `f2f029c62bf76866907ddae53bb84a14ba9cc96c27d857c7636f120daa4dad3f` | 拒（L323 有效） | 拒（L322 过、L323 拒） |
| C1 | child 原样 | 51,107 | `15584e39…` | 过 | 过 |
| C2 | child 等长 1 字节突变（偏移 2000，LF→`K`） | 51,107 | `f70a60e0d820b360dc6cefc9caa5da89847e3ea26c5cd05c882893b64ef17364` | **过（假通过）** | 拒（`child_sha256`） |
| C3 | child 删末字节 | 51,106 | `9aa28db872f91370…`（前 16 位） | **过（假通过）** | 拒（`child_length`） |
| K1 | control(r2) 原样 | 51,047 | `b52b0d03…` | 过 | 过 |
| K2 | control 末字节→`V` | 51,047 | `c6072cc38d96be31d6836a72f6c5f08074f4e613791789629ed2b4c648ae8f1f` | **过（假通过）** | 拒（`control_sha256`） |

结论：修正后，长度相同而摘要不同的 child/control 在 L337/L339 被拒；长度不足在 L322/336/338 被拒；parent 的摘要门在修正前即有效，故 P2 在任何版本下都被拒。这正是裁定要求的两项分离——期望常量（pin 值）与实测值（重建值）各自给出，拒绝来自比较而非来自任一侧的自比较。

### 4.3 判定性质

上表"修正前/修正后"是对门语句语义的**确定性推演**（自比较恒真 / 真比较按实测值判定），不是对候选物的观测执行：本勘误未运行任何门、未创建任何文件。表中长度与摘要均为独立只读复算的实测值（读取四份 Markdown 原字节 + hashlib，切片与拼接按正文规则用 Python 重建）。

### 4.4 为什么不删门

保留全部六个内容钉（长度、摘要、互异），只消除自比较：删门会缩小覆盖，改名不改变任何判定语义，也不改变退出码与报告字段。

## 5. 对原稿两处表述的勘误（回应裁定 (2)）

原稿 L42 称 `C:\ProgramData` 对 Users 的写入 ACE"仅继承"、L49 称"inh=1 即 CI"，均不准确。只读 `Get-Acl` 实测 SDDL：

```
O:SYG:SYD:PAI(A;OICIIO;GA;;;CO)(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x1200a9;;;BU)(A;CI;DCLCRPCR;;;BU)
```

- `CO`：`GA` 带 `IO`（InheritOnly），`IsInherited=False`；
- `BU` 1179817 = `0x1200a9`：`OI|CI|…`，`IsInherited=False`；
- `BU` 278 = `0x116`（`WD 0x2 | AD 0x4 | WEA 0x10 | WA 0x100`）：仅 `CI`、`Propagation=None`、`IsInherited=False`、**无** `InheritOnly` → 对 `C:\ProgramData` 本体生效，不是纯理论；
- 掩码不含 `DC`(0x40)、不含 `DELETE`(0x10000) → 可创建新子项，不可删除或替换既有子项。这与裁定"普通用户可能抢先创建目标名，此时 `Move` 必须失败、绝不接用已有目录"一致。

暂存父目录 `C:\ProgramData\Microsoft` 本体对普通主体仅 `RX`（`0x1200a9`）。011 的发布根不改，仍在 `C:\ProgramData` 下使用固定名，且不豁免防替换检查。

## 6. M2 停等

本文不含任何执行请求：不请求复制落位、不请求加载试验、不请求运行、不请求创建暂存父目录。011 票未消费（2,856 B / `a37de01b53bfc100a6e0c7f252c6340fd07498fcfb9723804af68c7b284c918c`）。待裁项只有 M2 渠道（发布者信任与加载准入）。机主无需操作或提供口令。

## 7. 未声称

- 未声称修正稿已过审、可执行或可发布；未声称任何 gate 已在真实宿主上实测通过。
- 未声称 `C:\ProgramData\Microsoft` 已被写入或已建暂存项；未创建任何 Windows 系统路径下的文件；唯一的既有暂存件仍是 ADJ-003 保留的 `w18-feeder-20261119b.ps1`（16,326 B / `bd17faad…`）。
- 未修改原稿；本文不内嵌自身哈希，身份由裁定方独立钉定。
