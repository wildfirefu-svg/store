# 2026-11-21 · W-18 机主账号创建申请 r4 差异稿

本稿只回应 ADJ-20261121-009 的两处阻断。子端正文一字不动（仍是 r3 交付的 954 行 / 51,107 B / `15584e39b37115d8da843c67c6e6e105670dbf416e7121abe78d3cd5e508c07a`）；父端只改两处，落成 4 个补丁块：替换 1 行（等长）、插入 9 行，其余 513 行与 r3 父端逐字节相同。

本稿没有运行账号创建，没有加载任何候选类型，没有编译，没有暂存任何 PS1，没有创建目录；文中一切判定都是对文本的静态推演，凡未真正取得的数据一律记未证。

两处阻断（行号指 r3 稿）：

1. r3 第 182 行父端自钉的仍是 r2 子端 `b52b0d038c447b3970238d912fb86acb83dfc5a3afbf70f9d333fb4f11883b0d`，而 r3 交付的子端是 `15584e39…`。机主按票面暂存正确字节，gate 3 必在第 361 行（新父端第 202 行）以 5 退出，且不得改放旧文件过门。
2. r3 第 615 行只要求 `$outState` 属于 {`empty`, `obtained`}，没有把「stdout 必须零字节」写成门，于是「完整取得的非空 stdout + 子端正常终态 + rc 0」仍可走到第 669 行 `READBACK=pass` 与 `exit 0`。

| 件 | 位置 | 字节 | 行 | SHA-256 |
| --- | --- | --- | --- | --- |
| 本稿 | v7/2026-11-21-w18-owner-account-review-r4.md | 见交付消息 | 见交付消息 | 见交付消息 |
| 父端正文 v4（围栏 1，本稿唯一正文） | 本稿 §5 | 29,816 | 523 | `f44b8bfb5f294b804561aaf1ddbac1fd94df3402c0da0cdd3c8ab526af2dd8fd` |
| 子端后像正文（未动，重建复核） | §3.1 | 51,107 | 954 | `15584e39b37115d8da843c67c6e6e105670dbf416e7121abe78d3cd5e508c07a` |
| r3 父端 v3（被替换，原件未动） | r3 稿第 160–673 行 | 29,394 | 514 | `a859c10b8ab4d49a0d657752a130fec02ce70cc86ec7d06e19f7b71a75da148a` |
| r2 子端摘要（应被拒） | §3.2 | 51,047 | 954 | `b52b0d038c447b3970238d912fb86acb83dfc5a3afbf70f9d333fb4f11883b0d` |
| r3 稿（未动） | v7/2026-11-21-w18-owner-account-review-r3.md | 50,201 | 823 | `9db71abbf1816cc851df75f69d17e37faf4e851741bc631876090459920b0e46` |
| r2 稿（未动） | v7/2026-11-21-w18-owner-account-review-r2.md | 51,300 | 706 | `ccc4f56ac60608403f5b85d2ce978d58aa4b855f393b589189afdf19ed09de88` |
| v3 载件（未动） | v7/2026-11-21-w18-readback-v3-review.md | 64,223 | 1,044 | `fc419bdaa25f07e6046ba4adf962f962a998808362d4fe2528cef9c83b55bec6` |
| ticket v2（未动） | v7/2026-11-21-w18-runner-account-ticket-v2.md | 15,582 | 250 | `de5ff84918064f0ffa69272aab780d261e595baba69372394fac725818b2fd8f` |
| v7 清单（未动） | v7/MANIFEST.txt | 2,056 | 26 | `17e807595f458e5f1c2260ab7fc66f8245b8b16b44654cdfb70dafc3fccc4ee4` |

## §0 边界

- 只做 ADJ-20261121-009 授权的一件事：父端两处修正、同步父端身份与票面引用、子端不动、给出静态对照。
- 不重抄子端正文，不重抄 r2/r3 已被认可的部分（不加组、`created_once` 单一判据、区分大小写的十键、`Directory.Move` 认领、`CreateNew` 排他）。
- 不运行、不试跑、不加载类型、不编译、不暂存、不建目录、不建账号、不改 ACL/策略；ADJ-009 未签发创建票，本稿也不申请。
- 历史原件全部保留，本稿只新增一个文件。

## §1 变更一：父端自钉改为 r3 子端（P1）

r3 第 182 行（父端第 23 行）改为：

`$ExpectedBodySha256  = '15584e39b37115d8da843c67c6e6e105670dbf416e7121abe78d3cd5e508c07a'`

- 等长替换：两串都是 64 个十六进制字符，行宽与缩进不变，P1 不产生任何行数偏移。
- 门序不变：新父端第 188 行打印 `SELF_SHA256`；第 198 行读入子端正文；第 202 行比较并以 5 退出；第 273 行才是唯一的账号写操作 `New-LocalUser`。所以 SHA 不符时账号尚未创建，且不能靠门后补救。
- 自钉：父端第 188 行打印自身 `SELF_SHA256`，本节 pin 见上表；本稿 §5 围栏内容就是唯一正文字节，机主读回后应与之逐字符相等。
- 归一性：父端第 192 行的子端文件名仍为 `w18-readback-v3.ps1`，因为子端字节就是 r3 交付那一份，改名只会增加一个不一致面；本稿不动它，票面也沿用该名。

## §2 变更二：非空 stdout 不得通过（P2–P4）

**根因**：r3 把「流已取完」当成「流符合合同」。`obtained` 只说明字节非空且已读尽，它与「stdout 必须零字节」是两件事。原判定只拦 `completed` 之外的残余状态，`obtained` 一律放行，于是 stdout 有字节时仍能继续走 rc 与报告判定。

**补丁**（父端行号为本稿 v4 的行号）：

- P2（第 400–402 行，插在原第 399 行之后、`$childExitCode` 之前）：派生一个三值标记

`$stdoutContract = 'unread'`
`if ($outState -ceq 'empty') { $stdoutContract = 'empty' }`
`elseif ($outState -ceq 'obtained') { $stdoutContract = 'nonempty' }`

- P3（第 467 行，插在 `STDOUT_READBACK` 之后）：把标记写进报告，`Write-Line ('STDOUT_CONTRACT=' + $stdoutContract)`。读回时报告自证合同判定，不必从 `STDOUT_STATE` 反推。
- P4（第 490–494 行，插在捕获回读块 `}` 之后、`$rcState` 判定之前）：违约即停

`if ($stdoutContract -cne 'empty') {`
`    Write-Line 'READBACK=unproven'`
`    Write-Line ('FAIL=stdout_not_empty contract=' + $stdoutContract + ' bytes=' + [string]$outBytes.Length + ' sha256=' + $outMemSha)`
`    exit 12`
`}`

**门序**（自上而下，先命中先退出）：31 子端未退出 → 20 流状态不完整 → 22 捕获写后回读未验 → 12 stdout 合同违约 → 12 rc 未取得 → 12 报告不完整 / 终态非法 / 报告与 rc 不符 → 10 / 11 / 0。

**为什么用 12 而不是 20 或 22**：20 已专指「流没取全」，22 已专指「写出去但回读没验成」；stdout 非空是第三种事实——捕获全部成功、字节可信，但违反了父子合同。把它归入「读回未证」（12）可以保持三个码各自单义，并且必然不输出 `READBACK=pass`。本稿把 12 的语义明确扩展为「读回未证或读回合同不成立」，票面退出码表随之加一句（见 §7）。

**作用域**：P4 引用的 `$outBytes`（第 396 行）与 `$outMemSha`（第 408 行）都在此前定义，P4 位置不会取到未定义变量。

**关键性质**：即使子端报告 `pass`/1、子 rc=0、stderr 完整、三件捕获全部回读一致，只要 stdout ≠ 0 B，就在第 493 行以 12 退出，永不走到第 519 行 `READBACK=pass` 与第 520 行 `exit 0`。反向，stdout = 0 B 时 `STDOUT_CONTRACT=empty`，P4 不触发，行为与 r3 完全一致——本次修改没有顺带改变正常路径。

## §3 独立复算证据

方法：以字节读入原件，断言无 CR、无 BOM，按 LF 切行并去掉尾部空串，全部拼接在内存中完成；SHA-256 由同一进程计算；PowerShell 语法由 `[System.Management.Automation.Language.Parser]::ParseInput` 对内存文本计数。全程没有写盘、没有执行任何候选代码。

### §3.1 子端 r3 重建（命中值）

v3 文档第 1–447 行 + r3 补丁 A'' 围栏内容（r3 第 73–130 行，58 行）+ v3 文档第 472 行至末尾 = 后像 1,078 行；取第 36–989 行 = 954 行 / 51,107 B / `15584e39b37115d8da843c67c6e6e105670dbf416e7121abe78d3cd5e508c07a`。与 r3 申报值、与 ADJ-009 的独立重建值三者一致。

### §3.2 子端 r2 重建（应被拒值）

同式换用 r2 补丁 A' 围栏内容（r2 第 87–144 行，58 行）= 954 行 / 51,047 B / `b52b0d038c447b3970238d912fb86acb83dfc5a3afbf70f9d333fb4f11883b0d`。独立复现了 r2 的旧 pin，说明两份子端摘要都是可复算的真实值，不是转录。

### §3.3 常量抽取与比较

从重建后的父端第 23 行抽出字符串字面量，与 §3.1 的 64 位摘要逐字符比较：64/64 相等（程序里是字符串等值判断，不是前缀比较）。与 §3.2 的摘要比较：第 1 个字符即不同（`1` 对 `b`），所以两个值在任何前缀长度上都不相等，不存在「碰巧同前缀」这一漏洞。父端第 202 行用的是 `-ne`（不区分大小写）比较十六进制串，字典序无关，等长且逐字符比较，语义足够。

### §3.4 语法与规模

- 新父端：523 行 / 29,816 B / `f44b8bfb5f294b804561aaf1ddbac1fd94df3402c0da0cdd3c8ab526af2dd8fd`；Parser 4,987 tokens / 0 错误；顶层 `exit` 语句 11 处（r3 为 10 处，新增的正是 P4）。
- 子端（未动）：954 行 / 51,107 B；Parser 9,385 tokens / 0 错误。
- 两者 Parser 只在内存文本上计数，不代表运行行为。

## §4 静态对照（推演，非实测）

| # | 场景 | r3 父端 | v4 父端 | v4 退出码 |
| --- | --- | --- | --- | --- |
| 1 | stdout 0 B、stderr 完整、子报告 `pass`/1、rc 0、捕获回读一致 | `STDOUT_STATE=empty`，`READBACK=pass` | `STDOUT_CONTRACT=empty`，`READBACK=pass` | 0 |
| 2 | stdout 1 B（其余同上：正常终态、rc 0、stderr 完整、回读一致） | 通过，`READBACK=pass`，0（**违反合同仍报成功**） | `STDOUT_CONTRACT=nonempty`，`READBACK=unproven` + `FAIL=stdout_not_empty …` | 12 |
| 3 | stdout 非空且子报告 `not_pass`/1 | 10（把违约记成真实失败） | 12（先拦违约，不冒充运行结论） | 12 |
| 4 | stdout 正常退出但读线程 `Wait` 超时 | 20 | 20 | 20 |
| 5 | stdout 读线程异常 | 20 | 20 | 20 |
| 6 | 捕获写入后回读 SHA 与内存不符 | 22 | 22（22 优先于 P4） | 22 |
| 7 | 子端 600 秒未退出 | 31 | 31 | 31 |
| 8 | `rcState` 未知 | 12 | 12（P4 在前，若同时违约仍 12） | 12 |
| 9 | 子端 `pass`/1 且报告完整、rc 0，但子端 SHA 为 r2 值 | gate 3 命中，`FAIL=body_sha_mismatch` | 同左，且发生在 `New-LocalUser` 之前 | 5 |
| 10 | 子端 SHA 为 r3 值 | gate 3 命中（改前必失败） | 通过 gate 3 | 继续后续门 |

第 2 行是本轮要证明的核心：非空 stdout 即使搭上「正常终态 + rc 0」，在 v4 也只得到 12 与 `READBACK=unproven`，报告里出现且只出现一次 `STDOUT_CONTRACT=nonempty`。

## §5 父端正文 v4（围栏 1）

以下围栏内容即唯一正文字节（523 行 / 29,816 B / `f44b8bfb5f294b804561aaf1ddbac1fd94df3402c0da0cdd3c8ab526af2dd8fd`）；LF 连接、末行不加 LF、无 BOM、无 CR。

```powershell
# W-18 owner-parent v3. Windows PowerShell 5.1 x64, elevated interactive session.
# Read-only preflight, one atomic claim of the run directory, one creation of
# w18runner, one canonical receipt written with its final DACL at creation, one
# launch of the pinned readback body with raw stream capture.
# No group membership change, no file-attribute write, no transcript, no retry.
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2

$PinnedAccount = 'w18runner'
$StageDir      = 'C:\ProgramData\W18-Owner-20261121'
$BodyPath      = 'C:\ProgramData\W18-Owner-20261121\w18-readback-v3.ps1'
$RunDir        = 'C:\ProgramData\W18-Owner-20261121\run'
$ClaimPath     = 'C:\ProgramData\W18-Owner-20261121\run\run-claim.json'
$ReceiptPath   = 'C:\ProgramData\W18-Owner-20261121\run\creation-receipt.json'
$OutPath       = 'C:\ProgramData\W18-Owner-20261121\run\readback-stdout.bin'
$ErrPath       = 'C:\ProgramData\W18-Owner-20261121\run\readback-stderr.bin'
$RcPath        = 'C:\ProgramData\W18-Owner-20261121\run\readback-exitcode.txt'
$PsExe         = 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'

$ExpectedBodySha256  = '15584e39b37115d8da843c67c6e6e105670dbf416e7121abe78d3cd5e508c07a'
$ExpectedPsExeBytes  = 455680
$ExpectedPsExeSha256 = '9785001b0dcf755eddb8af294a373c0b87b2498660f724e76c4d53f9c217c7a3'

function Write-Line {
    param([string]$Text)
    Write-Output $Text
}

function Get-BytesSha256 {
    param([byte[]]$Bytes)
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try { $hash = $sha.ComputeHash($Bytes) } finally { $sha.Dispose() }
    return ([System.BitConverter]::ToString($hash)).Replace('-', '').ToLowerInvariant()
}

function Get-AceSid {
    param([object]$Rule)
    $sidText = $null
    try { $sidText = $Rule.IdentityReference.Translate([System.Security.Principal.SecurityIdentifier]).Value } catch { $sidText = $null }
    return $sidText
}

function Test-AclExact {
    param([string]$Path, [string]$ExpectedOwner, [object[]]$ExpectedAces)
    $acl = $null
    try { $acl = Get-Acl -LiteralPath $Path -ErrorAction Stop } catch { return 'acl_unreadable' }
    if (-not $acl.AreAccessRulesProtected) { return 'not_protected' }
    $ownerSid = $null
    try { $ownerSid = (New-Object System.Security.Principal.NTAccount($acl.Owner)).Translate([System.Security.Principal.SecurityIdentifier]).Value } catch { $ownerSid = $null }
    if ($null -eq $ownerSid) { return 'owner_unreadable' }
    if ($ownerSid -cne $ExpectedOwner) { return ('owner:' + $ownerSid) }
    $rules = @($acl.Access)
    if ($rules.Count -ne $ExpectedAces.Count) { return ('ace_count:' + [string]$rules.Count) }
    foreach ($exp in $ExpectedAces) {
        $hit = $false
        foreach ($rule in $rules) {
            if ($rule.IsInherited) { continue }
            if ((Get-AceSid $rule) -cne $exp.Sid) { continue }
            if ([string]$rule.AccessControlType -ne 'Allow') { continue }
            if ([int64]$rule.FileSystemRights -ne [int64]$exp.Mask) { continue }
            if ([int64]$rule.InheritanceFlags -ne [int64]$exp.Inheritance) { continue }
            if ([int64]$rule.PropagationFlags -ne [int64]$exp.Propagation) { continue }
            $hit = $true
        }
        if (-not $hit) { return ('ace_missing:' + $exp.Sid) }
    }
    return 'ok'
}

function Get-PathState {
    param([string]$Path)
    $present = $false
    try { $present = [System.IO.File]::Exists($Path) } catch { return 'unknown' }
    if ($present) { return 'exists_unverified' }
    return 'absent'
}

function New-FileSec {
    param([object[]]$Aces)
    $sec = New-Object System.Security.AccessControl.FileSecurity
    $sec.SetAccessRuleProtection($true, $false)
    $sec.SetOwner((New-Object System.Security.Principal.SecurityIdentifier('S-1-5-32-544')))
    foreach ($a in $Aces) {
        $sec.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier($a.Sid)), $a.Rights, $a.Inheritance, $a.Propagation, [System.Security.AccessControl.AccessControlType]::Allow)))
    }
    return $sec
}

function Write-ExclusiveFile {
    param([string]$Path, [byte[]]$Bytes, [object]$FileSec)
    $stream = $null
    try {
        $stream = New-Object System.IO.FileStream($Path, [System.IO.FileMode]::CreateNew, [System.Security.AccessControl.FileSystemRights]::Write, [System.IO.FileShare]::None, 4096, [System.IO.FileOptions]::None, $FileSec)
        if ($Bytes.Length -gt 0) { $stream.Write($Bytes, 0, $Bytes.Length) }
        $stream.Flush($true)
    } finally { if ($null -ne $stream) { $stream.Dispose() } }
    return (Get-BytesSha256 ([System.IO.File]::ReadAllBytes($Path)))
}

# gate 0: elevation and host facts (read-only)
$identity = [System.Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object System.Security.Principal.WindowsPrincipal($identity)
if (-not $principal.IsInRole([System.Security.Principal.WindowsBuiltInRole]::Administrator)) { Write-Line 'FAIL=not_elevated'; exit 2 }
$selfProcess = Get-Process -Id $PID
$hostMachine = [Environment]::MachineName
Write-Line ('HOST_MACHINE=' + $hostMachine)
Write-Line ('HOST_SID=' + $identity.User.Value)
Write-Line ('HOST_PID=' + [string]$PID)
Write-Line ('HOST_SESSION=' + [string]$selfProcess.SessionId)
Write-Line ('HOST_START_UTC=' + $selfProcess.StartTime.ToUniversalTime().ToString('o'))

# gate 1: type, enum member, overload and command preflight (no writes)
$preflightOk = $true
foreach ($tn in @('System.IO.FileStream', 'System.IO.FileMode', 'System.IO.FileShare', 'System.IO.FileOptions', 'System.IO.File', 'System.IO.Directory', 'System.IO.MemoryStream', 'System.IO.Path', 'System.Security.AccessControl.FileSystemRights', 'System.Security.AccessControl.FileSecurity', 'System.Security.AccessControl.DirectorySecurity', 'System.Security.AccessControl.FileSystemAccessRule', 'System.Security.AccessControl.AccessControlType', 'System.Security.AccessControl.InheritanceFlags', 'System.Security.AccessControl.PropagationFlags', 'System.Security.Principal.SecurityIdentifier', 'System.Security.Principal.NTAccount', 'System.Security.Principal.WindowsIdentity', 'System.Security.Principal.WindowsPrincipal', 'System.Security.Principal.WindowsBuiltInRole', 'System.Security.Cryptography.SHA256', 'System.Text.Encoding', 'System.Text.UTF8Encoding', 'System.Diagnostics.Process', 'System.Diagnostics.ProcessStartInfo', 'System.BitConverter', 'System.Enum', 'System.Guid')) {
    $resolved = $null
    try { $resolved = $tn -as [type] } catch { $resolved = $null }
    if ($null -eq $resolved) { Write-Line ('FAIL=type_missing:' + $tn); $preflightOk = $false }
}
foreach ($cn in @('Get-LocalUser', 'New-LocalUser', 'Get-CimInstance', 'Get-Acl', 'Read-Host')) {
    $cmd = $null
    try { $cmd = Get-Command -Name $cn -ErrorAction Stop } catch { $cmd = $null }
    if ($null -eq $cmd) { Write-Line ('FAIL=command_missing:' + $cn); $preflightOk = $false }
}
if (-not $preflightOk) { exit 19 }
$fsrType = 'System.Security.AccessControl.FileSystemRights' -as [type]
foreach ($mn in @('Read', 'Write', 'FullControl', 'ReadAndExecute')) {
    if (-not [System.Enum]::IsDefined($fsrType, $mn)) { Write-Line ('FAIL=enum_member_missing:' + $mn); $preflightOk = $false }
}
$fileSecType = 'System.Security.AccessControl.FileSecurity' -as [type]
$dirSecType = 'System.Security.AccessControl.DirectorySecurity' -as [type]
$fileCtorOk = $false
foreach ($ctor in [System.IO.FileStream].GetConstructors()) {
    $cp = $ctor.GetParameters()
    if ($cp.Length -eq 7 -and $cp[1].ParameterType -eq [System.IO.FileMode] -and $cp[2].ParameterType -eq $fsrType -and $cp[3].ParameterType -eq [System.IO.FileShare] -and $cp[5].ParameterType -eq [System.IO.FileOptions] -and $cp[6].ParameterType -eq $fileSecType) { $fileCtorOk = $true }
}
if (-not $fileCtorOk) { Write-Line 'FAIL=file_stream_ctor_missing'; $preflightOk = $false }
$dirOverloadOk = $false
foreach ($m in [System.IO.Directory].GetMethods()) {
    if ($m.Name -cne 'CreateDirectory') { continue }
    $mp = $m.GetParameters()
    if ($mp.Length -eq 2 -and $mp[1].ParameterType -eq $dirSecType) { $dirOverloadOk = $true }
}
if (-not $dirOverloadOk) { Write-Line 'FAIL=create_directory_overload_missing'; $preflightOk = $false }
if (-not $preflightOk) { exit 19 }
Write-Line 'TYPE_PREFLIGHT=ok'

$noneInherit = [System.Security.AccessControl.InheritanceFlags]::None
$noneProp = [System.Security.AccessControl.PropagationFlags]::None
$dirInherit = [System.Security.AccessControl.InheritanceFlags]'ContainerInherit, ObjectInherit'
$allowType = [System.Security.AccessControl.AccessControlType]::Allow
# Final ACE masks on the pinned host include Synchronize (0x100000) even when
# the ACE is built from the symbolic Read / ReadAndExecute value:
#   FullControl 2032127 (0x1F01FF, already contains 0x100000)
#   Read 1179785 (0x120089)   ReadAndExecute 1179817 (0x1200A9)
# Every ACE is compared against these exact masks; no subset comparison.
$MaskFullControl = [int64]2032127
$MaskRead        = [int64]1179785
$MaskReadExec    = [int64]1179817
$DirAces = @(
    @{ Sid = 'S-1-5-18'; Rights = [System.Security.AccessControl.FileSystemRights]::FullControl; Mask = $MaskFullControl; Inheritance = $dirInherit; Propagation = $noneProp },
    @{ Sid = 'S-1-5-32-544'; Rights = [System.Security.AccessControl.FileSystemRights]::FullControl; Mask = $MaskFullControl; Inheritance = $dirInherit; Propagation = $noneProp },
    @{ Sid = 'S-1-5-32-545'; Rights = [System.Security.AccessControl.FileSystemRights]::ReadAndExecute; Mask = $MaskReadExec; Inheritance = $dirInherit; Propagation = $noneProp }
)
$ReceiptAces = @(
    @{ Sid = 'S-1-5-18'; Rights = [System.Security.AccessControl.FileSystemRights]::FullControl; Mask = $MaskFullControl; Inheritance = $noneInherit; Propagation = $noneProp },
    @{ Sid = 'S-1-5-32-544'; Rights = [System.Security.AccessControl.FileSystemRights]::Read; Mask = $MaskRead; Inheritance = $noneInherit; Propagation = $noneProp }
)
$EvidenceAces = @(
    @{ Sid = 'S-1-5-18'; Rights = [System.Security.AccessControl.FileSystemRights]::FullControl; Mask = $MaskFullControl; Inheritance = $noneInherit; Propagation = $noneProp },
    @{ Sid = 'S-1-5-32-544'; Rights = [System.Security.AccessControl.FileSystemRights]::FullControl; Mask = $MaskFullControl; Inheritance = $noneInherit; Propagation = $noneProp },
    @{ Sid = 'S-1-5-32-545'; Rights = [System.Security.AccessControl.FileSystemRights]::Read; Mask = $MaskRead; Inheritance = $noneInherit; Propagation = $noneProp }
)

# gate 2: host interpreter identity (read-only)
if (-not (Test-Path -LiteralPath $PsExe -PathType Leaf)) { Write-Line 'FAIL=ps_exe_missing'; exit 5 }
$psBytes = [System.IO.File]::ReadAllBytes($PsExe)
if ($psBytes.Length -ne $ExpectedPsExeBytes) { Write-Line 'FAIL=ps_exe_bytes'; exit 5 }
$psSha = Get-BytesSha256 $psBytes
if ($psSha -ne $ExpectedPsExeSha256) { Write-Line 'FAIL=ps_exe_sha'; exit 5 }
Write-Line ('PS_EXE_SHA256=' + $psSha)

# gate 3: literal shapes, staged body identity, zone streams
$selfPath = $MyInvocation.MyCommand.Path
if ([string]::IsNullOrEmpty($selfPath)) { Write-Line 'FAIL=self_path_unknown'; exit 5 }
Write-Line ('SELF_SHA256=' + (Get-BytesSha256 ([System.IO.File]::ReadAllBytes($selfPath))))
$shapeOk = $true
if ([System.IO.Path]::GetDirectoryName($BodyPath) -cne $StageDir) { $shapeOk = $false }
if ([System.IO.Path]::GetDirectoryName($RunDir) -cne $StageDir) { $shapeOk = $false }
if ([System.IO.Path]::GetFileName($BodyPath) -cne 'w18-readback-v3.ps1') { $shapeOk = $false }
foreach ($cp in @($ClaimPath, $ReceiptPath, $OutPath, $ErrPath, $RcPath)) {
    if ([System.IO.Path]::GetDirectoryName($cp) -cne $RunDir) { $shapeOk = $false }
}
if (-not $shapeOk) { Write-Line 'FAIL=literal_shape'; exit 6 }
if (-not (Test-Path -LiteralPath $BodyPath -PathType Leaf)) { Write-Line 'FAIL=body_missing'; exit 5 }
$bodyBytes = [System.IO.File]::ReadAllBytes($BodyPath)
Write-Line ('BODY_BYTES=' + [string]$bodyBytes.Length)
$bodySha = Get-BytesSha256 $bodyBytes
Write-Line ('BODY_SHA256=' + $bodySha)
if ($bodySha -ne $ExpectedBodySha256) { Write-Line 'FAIL=body_sha_mismatch'; exit 5 }
$zoneHit = $null
try { $zoneHit = Get-Item -LiteralPath $BodyPath -Stream Zone.Identifier -ErrorAction Stop } catch { $zoneHit = $null }
if ($null -ne $zoneHit) { Write-Line 'FAIL=body_zone_identifier'; exit 5 }
$selfZone = $null
try { $selfZone = Get-Item -LiteralPath $selfPath -Stream Zone.Identifier -ErrorAction Stop } catch { $selfZone = $null }
if ($null -ne $selfZone) { Write-Line 'FAIL=self_zone_identifier'; exit 5 }

# gate 4: staging container exists with exactly the reviewed DACL and owner
if (-not (Test-Path -LiteralPath $StageDir -PathType Container)) { Write-Line 'FAIL=stage_dir_missing'; exit 7 }
$stageAcl = Test-AclExact -Path $StageDir -ExpectedOwner 'S-1-5-32-544' -ExpectedAces $DirAces
if ($stageAcl -ne 'ok') { Write-Line ('FAIL=stage_acl:' + $stageAcl); exit 7 }

# gate 5: targets absent, account absent by two independent sources
foreach ($tp in @($RunDir, $ClaimPath, $ReceiptPath, $OutPath, $ErrPath, $RcPath)) {
    if (Test-Path -LiteralPath $tp) { Write-Line ('FAIL=target_exists:' + $tp); exit 6 }
}
$luList = $null
try { $luList = @(Get-LocalUser -ErrorAction Stop) } catch { Write-Line ('FAIL=account_enum_error:' + $_.Exception.GetType().Name); exit 3 }
foreach ($u in $luList) { if ([string]$u.Name -ieq $PinnedAccount) { Write-Line 'FAIL=account_exists_localuser'; exit 4 } }
$cimFilter = "LocalAccount=True AND Name='" + $PinnedAccount + "'"
$cimList = $null
try { $cimList = @(Get-CimInstance -ClassName Win32_UserAccount -Filter $cimFilter -ErrorAction Stop) } catch { Write-Line ('FAIL=account_cim_error:' + $_.Exception.GetType().Name); exit 3 }
if ($cimList.Count -ne 0) { Write-Line 'FAIL=account_exists_cim'; exit 4 }
Write-Line 'ACCOUNT_CHECK=absent_by_two_sources'

# gate 6: interactive password (never captured, never logged, not in receipt)
$secure = Read-Host -AsSecureString ('Password for ' + $PinnedAccount)
if ($secure.Length -eq 0) { Write-Line 'FAIL=password_empty'; exit 13 }
Write-Line 'PASSWORD_INPUT=secure_string'

# gate 7: atomic exclusive claim of the run directory (rename of a fresh nonce dir)
$claimToken = [Guid]::NewGuid().ToString('N')
$stagingDir = $StageDir + '\.claim-' + $claimToken
if ([System.IO.Path]::GetDirectoryName($stagingDir) -cne $StageDir) { Write-Line 'FAIL=claim_path_shape'; exit 7 }
$dirSec = New-Object System.Security.AccessControl.DirectorySecurity
$dirSec.SetAccessRuleProtection($true, $false)
$dirSec.SetOwner((New-Object System.Security.Principal.SecurityIdentifier('S-1-5-32-544')))
foreach ($a in $DirAces) {
    $dirSec.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier($a.Sid)), $a.Rights, $a.Inheritance, $a.Propagation, $allowType)))
}
try { $null = [System.IO.Directory]::CreateDirectory($stagingDir, $dirSec) } catch { Write-Line ('FAIL=claim_dir_create:' + $_.Exception.GetType().Name); exit 7 }
$claimDirAcl = Test-AclExact -Path $stagingDir -ExpectedOwner 'S-1-5-32-544' -ExpectedAces $DirAces
if ($claimDirAcl -ne 'ok') { Write-Line ('FAIL=claim_dir_acl:' + $claimDirAcl); exit 7 }
if (@([System.IO.Directory]::GetFileSystemEntries($stagingDir)).Count -ne 0) { Write-Line 'FAIL=claim_dir_not_empty'; exit 7 }
$claimObj = [ordered]@{
    CLAIM_VERSION    = 1
    RUN_ID           = $claimToken
    MACHINE          = $hostMachine
    PARENT_SID       = $identity.User.Value
    PARENT_PID       = [int]$PID
    PARENT_START_UTC = $selfProcess.StartTime.ToUniversalTime().ToString('o')
    CLAIMED_UTC      = [DateTime]::UtcNow.ToString('o')
}
$claimBytes = [System.Text.Encoding]::UTF8.GetBytes((ConvertTo-Json -InputObject $claimObj -Compress -Depth 4))
$claimSha = $null
$stagingClaimPath = $stagingDir + '\run-claim.json'
try { $claimSha = Write-ExclusiveFile -Path $stagingClaimPath -Bytes $claimBytes -FileSec (New-FileSec -Aces $EvidenceAces) } catch { Write-Line ('FAIL=claim_write:' + $_.Exception.GetType().Name); exit 7 }
if ($claimSha -ne (Get-BytesSha256 $claimBytes)) { Write-Line 'FAIL=claim_readback_sha'; exit 7 }
$claimAcl = Test-AclExact -Path $stagingClaimPath -ExpectedOwner 'S-1-5-32-544' -ExpectedAces $EvidenceAces
if ($claimAcl -ne 'ok') { Write-Line ('FAIL=claim_acl:' + $claimAcl); exit 7 }
try { [System.IO.Directory]::Move($stagingDir, $RunDir) } catch { Write-Line ('FAIL=run_dir_claim:' + $_.Exception.GetType().Name); exit 21 }
$runAcl = Test-AclExact -Path $RunDir -ExpectedOwner 'S-1-5-32-544' -ExpectedAces $DirAces
if ($runAcl -ne 'ok') { Write-Line ('FAIL=run_acl:' + $runAcl); exit 7 }
$runEntries = @([System.IO.Directory]::GetFileSystemEntries($RunDir))
if ($runEntries.Count -ne 1 -or [string]$runEntries[0] -cne $ClaimPath) { Write-Line 'FAIL=run_dir_contents'; exit 7 }
Write-Line 'RUN_DIR=claimed_exclusive'
Write-Line ('RUN_ID=' + $claimToken)
Write-Line ('CLAIM_SHA256=' + $claimSha)

# gate 8: create the account once, then bind its SID from two sources
try { New-LocalUser -Name $PinnedAccount -Password $secure -ErrorAction Stop | Out-Null } catch { Write-Line ('FAIL=account_create:' + $_.Exception.GetType().Name); Write-Line 'STATE=create_result_unknown'; exit 8 }
Write-Line 'STATE=account_created'
$createdUtc = [DateTime]::UtcNow.ToString('o')
$luOne = $null
try { $luOne = Get-LocalUser -Name $PinnedAccount -ErrorAction Stop } catch { Write-Line ('FAIL=account_readback:' + $_.Exception.GetType().Name); Write-Line 'STATE=account_created_no_receipt'; exit 8 }
$accountSid = [string]$luOne.SID.Value
$cimOne = $null
try { $cimOne = @(Get-CimInstance -ClassName Win32_UserAccount -Filter $cimFilter -ErrorAction Stop) } catch { Write-Line ('FAIL=account_cim_readback:' + $_.Exception.GetType().Name); Write-Line 'STATE=account_created_no_receipt'; exit 8 }
if ($cimOne.Count -ne 1) { Write-Line 'FAIL=account_cim_count'; Write-Line 'STATE=account_created_no_receipt'; exit 8 }
if ([string]$cimOne[0].SID -cne $accountSid) { Write-Line 'FAIL=account_sid_mismatch'; Write-Line 'STATE=account_created_no_receipt'; exit 8 }
Write-Line ('ACCOUNT_SID=' + $accountSid)
Write-Line ('ACCOUNT_CREATED_UTC=' + $createdUtc)

# gate 9: canonical receipt, exclusive creation with final DACL, readback, write-denied probe
$receiptObj = [ordered]@{
    RECEIPT_VERSION           = 1
    MACHINE                   = $hostMachine
    ACCOUNT                   = $PinnedAccount
    ACCOUNT_SID               = $accountSid
    CREATOR_SID               = $identity.User.Value
    CREATOR_SESSION_ID        = [int]$selfProcess.SessionId
    CREATOR_PROCESS_ID        = [int]$PID
    CREATOR_PROCESS_START_UTC = $selfProcess.StartTime.ToUniversalTime().ToString('o')
    CREATED_UTC               = $createdUtc
    CREATE_RESULT             = 'created_once'
}
$receiptBytes = [System.Text.Encoding]::UTF8.GetBytes((ConvertTo-Json -InputObject $receiptObj -Compress -Depth 4))
$receiptSha = Get-BytesSha256 $receiptBytes
Write-Line ('RECEIPT_BYTES=' + [string]$receiptBytes.Length)
Write-Line ('RECEIPT_SHA256=' + $receiptSha)
$receiptBackSha = $null
try { $receiptBackSha = Write-ExclusiveFile -Path $ReceiptPath -Bytes $receiptBytes -FileSec (New-FileSec -Aces $ReceiptAces) } catch {
    Write-Line ('FAIL=receipt_write:' + $_.Exception.GetType().Name)
    Write-Line ('RECEIPT_STATE=' + (Get-PathState $ReceiptPath))
    Write-Line 'STATE=account_created_receipt_unverified'
    exit 9
}
if ($receiptBackSha -ne $receiptSha) { Write-Line 'FAIL=receipt_readback_sha'; Write-Line 'RECEIPT_STATE=exists_unverified'; Write-Line 'STATE=account_created_receipt_unverified'; exit 9 }
$receiptAcl = Test-AclExact -Path $ReceiptPath -ExpectedOwner 'S-1-5-32-544' -ExpectedAces $ReceiptAces
if ($receiptAcl -ne 'ok') { Write-Line ('FAIL=receipt_acl:' + $receiptAcl); Write-Line 'RECEIPT_STATE=exists_unverified'; Write-Line 'STATE=account_created_receipt_unverified'; exit 9 }
$writeDenied = $false
$probe = $null
try {
    $probe = [System.IO.File]::Open($ReceiptPath, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
} catch [System.UnauthorizedAccessException] { $writeDenied = $true } catch { $writeDenied = $false }
finally { if ($null -ne $probe) { $probe.Dispose() } }
if (-not $writeDenied) { Write-Line 'FAIL=receipt_still_writable'; Write-Line 'RECEIPT_STATE=exists_unverified'; Write-Line 'STATE=account_created_receipt_unverified'; exit 9 }
Write-Line 'RECEIPT_WRITE_DENIED=1'
Write-Line 'RECEIPT_STATE=written_verified'
Write-Line 'RECEIPT=written'

# gate 10: launch pinned body, capture both streams separately, classify by report
$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = $PsExe
$psi.Arguments = '-NoProfile -NonInteractive -File "' + $BodyPath + '" -Account ' + $PinnedAccount + ' -CreationReceipt "' + $ReceiptPath + '" -ExpectedMachine "' + $hostMachine + '" -ExpectedReceiptSha256 ' + $receiptSha
$psi.UseShellExecute = $false
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
$psi.CreateNoWindow = $true
$proc = New-Object System.Diagnostics.Process
$proc.StartInfo = $psi
$outStream = New-Object System.IO.MemoryStream
$errStream = New-Object System.IO.MemoryStream
$outTask = $null
$errTask = $null
$started = $false
try { $started = $proc.Start() } catch { $started = $false }
if (-not $started) {
    Write-Line 'STDOUT_STATE=not_started'
    Write-Line 'STDERR_STATE=not_started'
    Write-Line 'RC_STATE=unknown'
    Write-Line 'CHILD_EXIT_CODE=unknown'
    Write-Line 'CAPTURE=not_obtained'
    Write-Line 'FAIL=child_start'
    exit 30
}
$outState = 'pending'
$errState = 'pending'
$outReadError = ''
$errReadError = ''
$exited = $false
try {
    $outTask = $proc.StandardOutput.BaseStream.CopyToAsync($outStream)
    $errTask = $proc.StandardError.BaseStream.CopyToAsync($errStream)
    $exited = $proc.WaitForExit(600000)
    if (-not $exited) { try { $proc.Kill() } catch { }; $null = $proc.WaitForExit(5000) }
    if ($null -eq $outTask) { $outState = 'task_absent' }
    else {
        $outWaited = $false
        try { $outWaited = $outTask.Wait(5000) } catch { $outState = 'read_error'; $outReadError = 'stdout_wait_faulted' }
        if ($outState -eq 'pending') {
            if (-not $outWaited) { $outState = 'incomplete_timeout' }
            elseif ($outTask.IsFaulted -or $outTask.IsCanceled) {
                $outState = 'read_error'
                try {
                    if ($outTask.IsFaulted -and $null -ne $outTask.Exception) { $outReadError = 'stdout_task_faulted:' + $outTask.Exception.GetType().Name }
                    else { $outReadError = 'stdout_task_canceled' }
                } catch { $outReadError = 'stdout_task_state_unknown' }
            }
            else { $outState = 'completed' }
        }
    }
    if ($null -eq $errTask) { $errState = 'task_absent' }
    else {
        $errWaited = $false
        try { $errWaited = $errTask.Wait(5000) } catch { $errState = 'read_error'; $errReadError = 'stderr_wait_faulted' }
        if ($errState -eq 'pending') {
            if (-not $errWaited) { $errState = 'incomplete_timeout' }
            elseif ($errTask.IsFaulted -or $errTask.IsCanceled) {
                $errState = 'read_error'
                try {
                    if ($errTask.IsFaulted -and $null -ne $errTask.Exception) { $errReadError = 'stderr_task_faulted:' + $errTask.Exception.GetType().Name }
                    else { $errReadError = 'stderr_task_canceled' }
                } catch { $errReadError = 'stderr_task_state_unknown' }
            }
            else { $errState = 'completed' }
        }
    }
} catch {
    if ($outState -eq 'pending') { $outState = 'read_error'; $outReadError = 'stdout_capture_error' }
    if ($errState -eq 'pending') { $errState = 'read_error'; $errReadError = 'stderr_capture_error' }
    try { if (-not $proc.HasExited) { $proc.Kill() } } catch { }
}
$outBytes = $outStream.ToArray()
$errBytes = $errStream.ToArray()
if ($outState -eq 'completed') { if ($outBytes.Length -eq 0) { $outState = 'empty' } else { $outState = 'obtained' } }
if ($errState -eq 'completed') { if ($errBytes.Length -eq 0) { $errState = 'empty' } else { $errState = 'obtained' } }
$stdoutContract = 'unread'
if ($outState -ceq 'empty') { $stdoutContract = 'empty' }
elseif ($outState -ceq 'obtained') { $stdoutContract = 'nonempty' }
$childExitCode = $null
$rcState = 'unknown'
if ($exited) {
    try { $childExitCode = [int]$proc.ExitCode; $rcState = 'observed' } catch { $childExitCode = $null; $rcState = 'unavailable' }
}
$outMemSha = Get-BytesSha256 $outBytes
$errMemSha = Get-BytesSha256 $errBytes
$rcText = 'unknown'
if ($rcState -eq 'observed') { $rcText = [string]$childExitCode }
$rcBytes = [System.Text.Encoding]::UTF8.GetBytes($rcText + "`n")
$rcMemSha = Get-BytesSha256 $rcBytes
$captureOk = $true
$outBack = $null
$errBack = $null
$rcBack = $null
try { $outBack = Write-ExclusiveFile -Path $OutPath -Bytes $outBytes -FileSec (New-FileSec -Aces $EvidenceAces) } catch { $captureOk = $false; Write-Line ('FAIL=stdout_capture:' + $_.Exception.GetType().Name) }
try { $errBack = Write-ExclusiveFile -Path $ErrPath -Bytes $errBytes -FileSec (New-FileSec -Aces $EvidenceAces) } catch { $captureOk = $false; Write-Line ('FAIL=stderr_capture:' + $_.Exception.GetType().Name) }
try { $rcBack = Write-ExclusiveFile -Path $RcPath -Bytes $rcBytes -FileSec (New-FileSec -Aces $EvidenceAces) } catch { $captureOk = $false; Write-Line ('FAIL=rc_capture:' + $_.Exception.GetType().Name) }
$outBackState = 'unknown'
if ($null -ne $outBack) { if ($outBack -ceq $outMemSha) { $outBackState = 'ok' } else { $outBackState = 'mismatch'; $captureOk = $false } }
$errBackState = 'unknown'
if ($null -ne $errBack) { if ($errBack -ceq $errMemSha) { $errBackState = 'ok' } else { $errBackState = 'mismatch'; $captureOk = $false } }
$rcBackState = 'unknown'
if ($null -ne $rcBack) { if ($rcBack -ceq $rcMemSha) { $rcBackState = 'ok' } else { $rcBackState = 'mismatch'; $captureOk = $false } }
$reportText = $null
if ($errState -eq 'obtained' -or $errState -eq 'empty') {
    try { $reportText = [System.Text.Encoding]::UTF8.GetString($errBytes) } catch { $reportText = $null }
}
$reportOverall = ''
$reportDone = ''
$reportComplete = $false
if ($null -ne $reportText) {
    $reportLines = @()
    foreach ($rl in ($reportText -split "\r?\n")) { if ($rl.Length -gt 0) { $reportLines += $rl } }
    if ($reportLines.Count -ge 2) {
        $last = $reportLines[$reportLines.Count - 1]
        $prev = $reportLines[$reportLines.Count - 2]
        if ($last -cmatch '^DONE=([01])$' -and $prev -cmatch '^OVERALL=(pass|not_pass|premise_failed)$') {
            $doneCount = 0
            $overallCount = 0
            foreach ($rl in $reportLines) {
                if ($rl -cmatch '^DONE=([01])$') { $doneCount++ }
                if ($rl -cmatch '^OVERALL=(pass|not_pass|premise_failed)$') { $overallCount++ }
            }
            if ($doneCount -eq 1 -and $overallCount -eq 1) {
                $reportComplete = $true
                $reportOverall = $prev.Substring(8)
                $reportDone = $last.Substring(5)
            }
        }
    }
}
try { $proc.Dispose() } catch { }
$reportState = 'absent_or_incomplete'
if ($reportComplete) { $reportState = $reportOverall + '/' + $reportDone }
$streamIssue = $false
if ($outState -ne 'empty' -and $outState -ne 'obtained') { $streamIssue = $true }
if ($errState -ne 'empty' -and $errState -ne 'obtained') { $streamIssue = $true }
if ($outReadError -ne '') { $streamIssue = $true }
if ($errReadError -ne '') { $streamIssue = $true }
Write-Line ('STDOUT_STATE=' + $outState)
Write-Line ('STDOUT_BYTES=' + [string]$outBytes.Length)
Write-Line ('STDOUT_SHA256=' + $outMemSha)
Write-Line ('STDOUT_READBACK=' + $outBackState)
Write-Line ('STDOUT_CONTRACT=' + $stdoutContract)
Write-Line ('STDERR_STATE=' + $errState)
Write-Line ('STDERR_BYTES=' + [string]$errBytes.Length)
Write-Line ('STDERR_SHA256=' + $errMemSha)
Write-Line ('STDERR_READBACK=' + $errBackState)
Write-Line ('RC_STATE=' + $rcState)
Write-Line ('CHILD_EXIT_CODE=' + $rcText)
Write-Line ('RC_READBACK=' + $rcBackState)
Write-Line ('CHILD_REPORT=' + $reportState)
if (-not $exited) {
    Write-Line 'CAPTURE=not_obtained'
    Write-Line 'FAIL=child_timeout'
    exit 31
}
if ($streamIssue) {
    Write-Line 'CAPTURE=not_obtained'
    Write-Line ('FAIL=stream_state stdout=' + $outState + ' stderr=' + $errState)
    exit 20
}
if (-not $captureOk) {
    Write-Line 'CAPTURE=written_unverified'
    exit 22
}
if ($stdoutContract -cne 'empty') {
    Write-Line 'READBACK=unproven'
    Write-Line ('FAIL=stdout_not_empty contract=' + $stdoutContract + ' bytes=' + [string]$outBytes.Length + ' sha256=' + $outMemSha)
    exit 12
}
if ($rcState -ne 'observed') {
    Write-Line 'READBACK=unproven'
    Write-Line 'FAIL=child_exit_unknown'
    exit 12
}
if (-not $reportComplete) {
    Write-Line 'READBACK=unproven'
    Write-Line 'FAIL=child_report_incomplete'
    exit 12
}
$expectedRc = -1
if ($reportOverall -ceq 'pass' -and $reportDone -ceq '1') { $expectedRc = 0 }
elseif ($reportOverall -ceq 'not_pass' -and $reportDone -ceq '1') { $expectedRc = 1 }
elseif ($reportOverall -ceq 'premise_failed' -and $reportDone -ceq '0') { $expectedRc = 2 }
if ($expectedRc -lt 0) {
    Write-Line 'READBACK=unproven'
    Write-Line 'FAIL=child_report_terminal_invalid'
    exit 12
}
if ($childExitCode -ne $expectedRc) {
    Write-Line 'READBACK=unproven'
    Write-Line ('FAIL=child_report_rc_mismatch report_rc=' + [string]$expectedRc + ' child_rc=' + [string]$childExitCode)
    exit 12
}
Write-Line ('READBACK=' + $reportOverall)
if ($childExitCode -eq 0) { exit 0 }
if ($childExitCode -eq 1) { exit 10 }
if ($childExitCode -eq 2) { exit 11 }
exit 12
```

## §6 逐字节重建配方

1. 读 r3 稿件原始字节，断言 CR 计数为 0、无 BOM；按 LF 切行、去掉末尾空串 → 823 行。
2. 取第 160–673 行（514 行）以 LF 连接、末行不加 LF → 29,394 B / `a859c10b…`（与 r3 §3.3 一致）。
3. 施加四个补丁。行号都是「施加前的父端行号」，可边扫边施加（本稿即一次扫描构建）：
   - P1：第 23 行整行替换为 §1 给出的常量行。
   - P2：第 399 行之后插入 §2 的 3 行。
   - P3：第 463 行之后插入 §2 的 1 行。
   - P4：第 485 行之后插入 §2 的 5 行。
4. 断言结果：523 行 / 29,816 B / `f44b8bfb5f294b804561aaf1ddbac1fd94df3402c0da0cdd3c8ab526af2dd8fd`；Parser 4,987 tokens / 0 错误；`exit` 语句 11 处。
5. 子端配方不变（§3.1），其 pin 与 954 行仍成立，本轮未改一个字节。

## §7 票面引用同步（r3 行号 → 新值）

下一次票面引用父端时，下列位置必须同步；子端相关行不动。

| r3 行号 | 现在写的 | 应改为 |
| --- | --- | --- |
| 11 | 父端正文 v3，29,394 B / 514 行 / `a859c10b…` | 父端正文 v4，29,816 B / 523 行 / `f44b8bfb…` |
| 135 | 后像「共 1,079 行」 | 「共 1,078 行」（勘误，见 §8） |
| 182 | 常量 `b52b0d03…` | 常量 `15584e39…` |
| 678 | 父端 514 行 / 29,394 B / `a859c10b…`；Parser 4,916 | 523 行 / 29,816 B / `f44b8bfb…`；Parser 4,987 |
| 766 | 子端 954 行 / 51,107 B / `15584e39…` | 不变 |
| 767 | 父端 514 行 / 29,394 B / `a859c10b…` | 523 行 / 29,816 B / `f44b8bfb…` |
| 820 | 围栏 2 父端 514 行 / 29,394 B / `a859c10b…` | 围栏 1 父端 523 行 / 29,816 B / `f44b8bfb…`，起始行见本稿 §9 |
| 823 | 后像「共 1,079 行」 | 「共 1,078 行」 |
| 794（§6.4 第 12 行说明） | 「读回未证（报告缺失或不完整、rc 未知、报告与 rc 不一致）」 | 追加「或 stdout 非零字节（`STDOUT_CONTRACT=nonempty`）」 |
| §5 报告行清单 | 无 `STDOUT_CONTRACT` | 新增 `STDOUT_CONTRACT=` 行（值 empty / nonempty / unread） |
| 351 / 384（子端文件名） | `w18-readback-v3.ps1` | 不变（子端字节未变，见 §1 末条） |

## §8 未证与未授权

- 未证：PS 5.1 的实际运行行为（含 ACL 最终掩码、`ConvertFrom-Json` 对重复键的处理）；本稿只引用 r2/r3 已记录的探针事实与枚举定义，没有重跑。Parser 计数只说明语法，不是运行证据。第 2 行静态对照是推演，不是实测。
- **勘误**：r3 §2.3（第 135 行）与 §8（第 823 行）写「共 1,079 行」。按 §6 配方实际为 1,078 行：v3 第 1–447 行 447 行 + 补丁 58 行 + v3 第 472–1044 行 573 行 = 1,078。取第 36–989 行仍是 954 行，pin 仍复现，故 pin 与「954 行」结论不受影响，只改正合计行数。本稿不回头改 r3 原件。
- 未授权：建账号或组、暂存任何 PS1、改 ACL/策略、加载候选类型、编译、部署、探针、W 运行；ADJ-20261121-009 未签发创建票，本稿也不构成签发申请。
- 四书验收状态不变。

## §9 围栏定位

| 围栏 | 起始行 | 结束行 | 内容行 | 字节 | SHA-256 |
| --- | --- | --- | --- | --- | --- |
| 1 父端正文 v4 | 115 | 639 | 523 | 29,816 | `f44b8bfb5f294b804561aaf1ddbac1fd94df3402c0da0cdd3c8ab526af2dd8fd` |
