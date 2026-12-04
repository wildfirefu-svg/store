# 2026-11-21 · W-18 机主账号创建申请 r3

本稿只回应 ADJ-20261121-008 的四项阻断与身份重算。r2 中已被认可的部分不重做：不再申请 `Add-LocalGroupMember`；父子两侧的 `CREATE_RESULT` 判据都按 `created_once`；键名比较区分大小写；GUID 目录用 `Directory.Move` 认领；回执与三份捕获都用 `CreateNew` 排他。

本稿没有运行账号创建，没有加载候选类型，没有编译，没有暂存任何 PS1，没有创建目录；文中一切判定均为对文本的静态推演，凡未实际取得的数据一律记未证。

| 件 | 位置 | 字节 | 行 | SHA-256 |
| --- | --- | --- | --- | --- |
| 本稿 | v7/2026-11-21-w18-owner-account-review-r3.md | 见交付消息 | — | 见交付消息 |
| 补丁 A''（围栏 1） | 本稿 §2.2 | 4,128 | 58 | f5bca65cba65d2ba59d68a7c788ae51311062ade9750120f94bff9cfd6adb6e0 |
| 父端正文 v3（围栏 2） | 本稿 §3.2 | 29,394 | 514 | a859c10b8ab4d49a0d657752a130fec02ce70cc86ec7d06e19f7b71a75da148a |
| 子端后像正文（重建） | §3.3 | 51,107 | 954 | 15584e39b37115d8da843c67c6e6e105670dbf416e7121abe78d3cd5e508c07a |
| v3 载件（未动） | v7/2026-11-21-w18-readback-v3-review.md | 64,223 | 1,044 | fc419bdaa25f07e6046ba4adf962f962a998808362d4fe2528cef9c83b55bec6 |
| r2 申请稿（未动） | v7/2026-11-21-w18-owner-account-review-r2.md | 51,300 | 706 | ccc4f56ac60608403f5b85d2ce978d58aa4b855f393b589189afdf19ed09de88 |
| ticket v2（未动） | v7/2026-11-21-w18-runner-account-ticket-v2.md | 15,582 | 250 | de5ff84918064f0ffa69272aab780d261e595baba69372394fac725818b2fd8f |
| v7 清单（未动） | v7/MANIFEST.txt | 2,056 | 26 | 17e807595f458e5f1c2260ab7fc66f8245b8b16b44654cdfb70dafc3fccc4ee4 |

## §0 边界

- 未执行：没有建账号或组、没有建目录、没有写回执、没有加载 v3 类型、没有编译、没有暂存 PS1、没有跑探针或 W、没有改权限/策略/日志。
- 本稿只在 v7 目录新增这一份 Markdown；上表其余四件未动。
- 账号名固定 `w18runner`；机器名取本机 `MachineName` 全名，不截短。
- 父端只在 `C:\ProgramData\W18-Owner-20261121` 下工作；本稿不主张该目录已存在。
- 任一门失败即停并报告；不修复、不重试、不换账号、不手工补回执。

## §1 对 ADJ-20261121-008 四项的修正

### §1.1 枚举成员预检

r2:309–310 把 `ReadWrite` 列入 `FileSystemRights` 必需成员；目标宿主上 `IsDefined` 实测为 False，因此只要走到 gate 1 就会在创建账号之前退出 19。本稿保留预检（仍在任何写入之前、仍以 exit 19 结束），但只检查补丁后正文实际使用的四个成员：`Read`、`Write`、`FullControl`、`ReadAndExecute`，不再引用 `ReadWrite`；通过时父端第 148 行打印 `TYPE_PREFLIGHT=ok`。

### §1.2 精确最终掩码

宿主把符号值 `Read` / `ReadAndExecute` 构造成 Allow ACE 时会并入 `Synchronize`（0x100000），实际掩码与枚举初值不同：

| 语义 | 枚举初值 | 宿主最终掩码 |
| --- | --- | --- |
| `Read` | 131209（0x20089） | 1179785（0x120089） |
| `ReadAndExecute` | 131241（0x200A9） | 1179817（0x1200A9） |
| `FullControl` | 2032127（0x1F01FF） | 2032127（已含 0x100000） |

r2:251 按 `$rule.FileSystemRights` 的枚举值比较，会误拒按设计创建的 ACL。本稿改为每类 ACE 自带 `Mask`（父端第 162 行起，掩码常量在 160 行），`Test-AclExact`（第 46 行）按 `[int64]$exp.Mask` 精确等值比较；不放宽为子集比较，也不以 ACE 条数代替。三类对象的最终授权见 §4.4。

证据文件写后回读的 SHA 一律与同一份内存原字节的 SHA 比较：回执已有 `$receiptSha` 比对；三份捕获新增 `STDOUT_READBACK`、`STDERR_READBACK`、`RC_READBACK`，任一不等即 exit 22。

### §1.3 流采集与分型

父端 gate 10（第 324 行起）重写：

- 每条流各自记录状态：`pending` → `completed` / `empty` / `obtained` / `task_absent` / `incomplete_timeout` / `read_error`。两次 `Wait` 的布尔返回值必须参与判定；只有任务已完成且长度为 0 才记 `empty`；异常另记 `stdout_read_error` 或 `stderr_read_error` 文本。
- 退出码：`$childExitCode` 初值为 `$null`，`$rcState` 记 `unknown` / `observed` / `unavailable`；未取得时 rc 文件内容写 `unknown`，不用 -1 冒充实测值。
- 报告：从 stderr 全部分行中取末两个非空行，必须分别是 `OVERALL=(pass|not_pass|premise_failed)` 与 `DONE=([01])`，且全流各恰好出现一次，才算完整报告；父端打印 `CHILD_REPORT=<overall>/<done>`（第 471 行）。
- 分型顺序：子端未退出 → 31；流状态未完整 → 20；捕获回读未验 → 22；rc 未知 → 12；报告缺失或不完整 → 12；报告终态与 rc 不符 → 12。
- 加载器拒绝时 rc=1 且 stderr 没有 `OVERALL`/`DONE` → 12（读回未证，不由 rc 猜根因）；子端报告 `not_pass`/1 → 10；`premise_failed`/0 → 11；`pass`/1 → 0。

### §1.4 回执状态与 schema 一致

补丁 A''（§2.2）在键数不符、出现未知键、缺少必需键三个分支都置 `$schemaOk = $false`，并在结构检查之前于同一 `if` 内先置 `$schemaOk = $true`（回执为空或根类型不对时保持初始 `$false`），因此 `RECEIPT_SCHEMA` 与 P13 未证原因同源：合法十键后追加尾键时两者同时为假。A'' 第 58 行写 `Add-Line 'RECEIPT_SCHEMA'`。

父端 gate 9（第 286 行起）为回执补三态：写失败、读回 SHA 不符、ACL 不符、仍可写 → `RECEIPT_STATE=exists_unverified`（不再一律记无回执）；成功 → `RECEIPT_STATE=written_verified`（第 306 行）。父进程内的 `Get-PathState`（第 73 行）只用于报告 `absent` / `exists_unverified` / `unknown`，不代替门。

## §2 子端补丁 A''（替换 v3 文档第 448–471 行）

### §2.1 区间与净效果

v3 文档第 448–471 行是回执解码段：448 `try {`、449 `UTF8.GetString`、451 的 catch 记 `receipt_utf8`、455 `ConvertFrom-Json`、463 `$allowed` 十键、464 的外层 `$receiptObj` 判定、465 取属性名、466 未知键、467–471 逐键出现次数。第 464 行的 `if` 要到第 533 行才闭合，所以补丁必须在第 471 行处断开，把 472 行以后留在原处；补丁净花括号为 0，替换后闭合关系不变。

相对 r2，A'' 只多做一件事：把 `$schemaOk` 改为先真后逐项否决（第 36 行是十键清单），键数、未知键、缺键、错序、类型不符都会把它翻回假。补丁仍为 58 行，后像总行数仍是 1,079。

### §2.2 补丁正文（围栏 1）

```powershell
        $strictUtf8 = New-Object System.Text.UTF8Encoding($false, $true)
        $utf8Ok = $true
        try { $receiptText = $strictUtf8.GetString($receiptBytes) }
        catch { $utf8Ok = $false; [void]$script:P13['unproven'].Add('receipt_utf8_invalid') }
        Add-Line 'RECEIPT_UTF8_STRICT' ([string]$utf8Ok)
        if ($utf8Ok) {
            if ([string]::IsNullOrEmpty($receiptText)) { [void]$script:P13['unproven'].Add('receipt_empty') }
            else {
                $parseError = $null
                try { $receiptObj = ConvertFrom-Json -InputObject $receiptText -ErrorAction Stop }
                catch { $parseError = $_ }
                if ($null -ne $parseError) { [void]$script:P13['unproven'].Add('receipt_json_invalid') }
                elseif ($null -eq $receiptObj) { [void]$script:P13['unproven'].Add('receipt_json_null') }
                elseif ($receiptObj -isnot [System.Management.Automation.PSCustomObject]) { [void]$script:P13['unproven'].Add('receipt_json_not_object') }
                else {
                    $canonText = $null
                    try { $canonText = ConvertTo-Json -InputObject $receiptObj -Compress -Depth 4 }
                    catch { [void]$script:P13['unproven'].Add('receipt_reencode_failed') }
                    $canonOk = $false
                    if ($null -ne $canonText) {
                        $canonBytes = [System.Text.Encoding]::UTF8.GetBytes($canonText)
                        if ($canonBytes.Length -eq $receiptBytes.Length) {
                            $canonOk = $true
                            for ($bi = 0; $bi -lt $canonBytes.Length; $bi++) {
                                if ($canonBytes[$bi] -ne $receiptBytes[$bi]) { $canonOk = $false; break }
                            }
                        }
                    }
                    Add-Line 'RECEIPT_CANONICAL' ([string]$canonOk)
                    if (-not $canonOk) { [void]$script:P13['unproven'].Add('receipt_not_canonical') }
                }
            }
        }
    }

    $allowed = @('RECEIPT_VERSION', 'MACHINE', 'ACCOUNT', 'ACCOUNT_SID', 'CREATOR_SID', 'CREATOR_SESSION_ID', 'CREATOR_PROCESS_ID', 'CREATOR_PROCESS_START_UTC', 'CREATED_UTC', 'CREATE_RESULT')
    $schemaOk = $false
    if ($null -ne $receiptObj -and $receiptObj -is [System.Management.Automation.PSCustomObject]) {
        $names = @($receiptObj.PSObject.Properties | ForEach-Object { [string]$_.Name })
        $schemaOk = $true
        if ($names.Count -ne $allowed.Count) { $schemaOk = $false; [void]$script:P13['unproven'].Add('receipt_key_count:' + [string]$names.Count) }
        foreach ($n in $names) { if ($allowed -cnotcontains $n) { $schemaOk = $false; [void]$script:P13['unproven'].Add('receipt_unexpected_key:' + $n) } }
        foreach ($a in $allowed) { if ($names -cnotcontains $a) { $schemaOk = $false; [void]$script:P13['unproven'].Add('receipt_missing_key:' + $a) } }
        for ($ni = 0; $ni -lt $allowed.Count; $ni++) {
            if ($ni -ge $names.Count) { $schemaOk = $false; break }
            if ($names[$ni] -cne $allowed[$ni]) { $schemaOk = $false; [void]$script:P13['unproven'].Add('receipt_key_order:' + [string]$ni) }
        }
        $vVersionTyped = Get-ReceiptValue $receiptObj 'RECEIPT_VERSION'
        if (-not ($vVersionTyped -is [int] -or $vVersionTyped -is [long])) { $schemaOk = $false; [void]$script:P13['unproven'].Add('receipt_type:RECEIPT_VERSION') }
        foreach ($sk in @('MACHINE', 'ACCOUNT', 'ACCOUNT_SID', 'CREATOR_SID', 'CREATOR_PROCESS_START_UTC', 'CREATED_UTC', 'CREATE_RESULT')) {
            $sv = Get-ReceiptValue $receiptObj $sk
            if ($sv -isnot [string] -or [string]::IsNullOrEmpty([string]$sv)) { $schemaOk = $false; [void]$script:P13['unproven'].Add('receipt_type:' + $sk) }
        }
        foreach ($ik in @('CREATOR_SESSION_ID', 'CREATOR_PROCESS_ID')) {
            $iv = Get-ReceiptValue $receiptObj $ik
            if (-not ($iv -is [int] -or $iv -is [long])) { $schemaOk = $false; [void]$script:P13['unproven'].Add('receipt_type:' + $ik) }
        }
        Add-Line 'RECEIPT_SCHEMA' ([string]$schemaOk)
```

### §2.3 后像身份与静态解析

后像 = v3 文档第 1–447 行 + 补丁 A'' + v3 文档第 472 行至末尾，共 1,079 行。子端正文取后像第 36–989 行：954 行 / 51,107 B / `15584e39b37115d8da843c67c6e6e105670dbf416e7121abe78d3cd5e508c07a`（LF 连接、末行不加 LF）。

静态解析（Windows PowerShell 5.1，`System.Management.Automation.Language.Parser` 的 `ParseFile`）：上述 954 行 9,385 tokens、0 错误。补丁围栏本身 757 tokens、2 处错误——与 r2 相同，它是从第 448 行切开的片段，首行不在构造起点、末行 `if` 未闭合，不能独立解析；错误位置（第 34、38 行）只反映切口处的括号不平衡，不作为正文缺陷。

## §3 父端正文 v3

### §3.1 门序（行号为 §3.2 围栏内行序）

| 门 | 行 | 内容 | 退出码 |
| --- | --- | --- | --- |
| gate 0 | 103 起 | 提升状态与宿主事实 | 2 |
| gate 1 | 115 – 175 | `FileSystemRights` 成员预检（Read/Write/FullControl/ReadAndExecute）；其中第 162 行起是三类最终 ACE 与精确掩码 | 19 |
| gate 2 | 177 – 183 | 宿主 powershell.exe 的 SHA 与版本 | 5 |
| gate 3 | 185 – 208 | 正文 SHA 与 Zone.Identifier | 5 / 6 |
| gate 4 | 210 – 213 | 容器目录 ACL 精确核验 | 7 |
| gate 5 | 215 – 226 | 目标缺席、账号双源 | 6 / 3 / 4 |
| gate 6 | 228 – 231 | 口令输入（不记录、不回显） | 13 |
| gate 7 | 233 – 270 | GUID 目录与 `Move` 认领 | 7 / 21 |
| gate 8 | 272 – 284 | `New-LocalUser` 一次调用与双源 SID | 8 |
| gate 9 | 286 – 322 | 回执 `CreateNew` + 最终 SD + 读回 + 写拒绝 | 9 |
| gate 10 | 324 – 514 | 启动子端、分流捕获、按报告分型 | 20 / 22 / 30 / 31 / 12 / 10 / 11 / 0 |

### §3.2 父端正文（围栏 2）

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

$ExpectedBodySha256  = 'b52b0d038c447b3970238d912fb86acb83dfc5a3afbf70f9d333fb4f11883b0d'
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

### §3.3 身份与自钉

514 行 / 29,394 B / `a859c10b8ab4d49a0d657752a130fec02ce70cc86ec7d06e19f7b71a75da148a`；Parser 4,916 tokens / 0 错误。父端第 188 行打印自身 `SELF_SHA256`，供机主把实际加载的字节与本节 pin 对照。本稿不另交 PS1，围栏内容就是唯一正文。

## §4 父子合同

### §4.1 回执十键

父端按固定顺序写十个键（第 287–297 行）。子端在 v3 文档第 473–520 行逐键取值；补丁之后这些行整体下移 34 行，故「补丁后」一列是 v3 行号加 34。

| 键 | 父端行 | v3 文档行 | 补丁后 | 判据 |
| --- | --- | --- | --- | --- |
| `RECEIPT_VERSION` | 288 | 473–475 | 507–509 | 整数，等于 1 |
| `MACHINE` | 289 | 477–480 | 511–514 | 全名等于 `-ExpectedMachine` |
| `ACCOUNT` | 290 | 482–485 | 516–519 | 等于 `w18runner`（不区分大小写比较，但值必须一致） |
| `ACCOUNT_SID` | 291 | 487–490 | 521–524 | 形态合法且与实测账号 SID 相等 |
| `CREATOR_SID` | 292 | 492–495 | 526–529 | 等于本次提升身份 SID |
| `CREATOR_SESSION_ID` | 293 | 497–499 | 531–533 | 整数，等于子端自身会话 |
| `CREATOR_PROCESS_ID` | 294 | 501–503 | 535–537 | 正整数，等于创建进程 |
| `CREATOR_PROCESS_START_UTC` | 295 | 505–510 | 539–544 | 可解析的 UTC 时刻 |
| `CREATED_UTC` | 296 | 512–517 | 546–551 | 可解析的 UTC 时刻 |
| `CREATE_RESULT` | 297 | 519–520 | 553–554 | 等于 `created_once` |

### §4.2 不加键

父端只写这十个键，顺序固定、类型固定（`CreateNew` 后写我生成的字节）。任何追加键都会同时使 `RECEIPT_SCHEMA` 为假与 P13 记未证，两者不再出现一个真一个假的矛盾。

### §4.3 进程与会话

子端在 v3 文档第 415 行打印 `PARENT_PROCESS_ID`、第 420 行打印 `READBACK_SHAPE`，用创建进程与自身进程的标识交叉；父端只以子端自报的报告终态为读回判据，不以 SessionId 相等替代同一进程。本稿沿用 r2 的交叉字段，不新增字段、不新增写面。

### §4.4 ACL 模型与精确掩码

| 对象 | 继承 | 允许 ACE（SID → 最终掩码） |
| --- | --- | --- |
| 容器目录 `C:\ProgramData\W18-Owner-20261121` | 容器继承给子项 | S-1-5-18 → 2032127；S-1-5-32-544 → 2032127；S-1-5-32-545 → 1179817 |
| 回执 `run\creation-receipt.json` | 不继承 | S-1-5-18 → 2032127；S-1-5-32-544 → 1179785 |
| 捕获三件 `run\readback-*` | 不继承 | S-1-5-18 → 2032127；S-1-5-32-544 → 2032127；S-1-5-32-545 → 1179785 |

每个允许 ACE 的 SID、掩码、继承范围、传播范围都逐条核；DACL 受保护（不继承父容器）；不以 ACE 条数代替逐条比对。

### §4.5 排他与回执三态

| 对象 | 排他方式 | 目标已存在时 |
| --- | --- | --- |
| 容器目录 | `Directory.CreateDirectory(路径, DirectorySecurity)` 单次调用 | 抛异常，不静默返回已有目录 |
| GUID 目录 | `Directory.Move` 认领 | 抛异常 |
| 回执 | `FileStream(..., FileMode.CreateNew, ..., FileSecurity)` | 抛异常 |
| 捕获三件 | 同上 `CreateNew` | 抛异常 |

回执三态：`absent` / `exists_unverified` / `written_verified`。写入、刷新、读回任一步失败都保留已取得的流并记 `exists_unverified`，不用旧文件补证。

## §5 静态对照（推演，非实测）

| # | 输入或条件 | `RECEIPT_SCHEMA` | P13 | 父端退出码 |
| --- | --- | --- | --- | --- |
| 1 | 正常十键、精确 ACE、子端 `pass`/1 | True | pass | 0 |
| 2 | `CREATE_RESULT` 写成 `created` | True | unproven | 10 |
| 3 | 键名拼写错（`ACCOUNTSID`） | False | unproven | 10 |
| 4 | 键顺序打乱 | False | unproven | 10 |
| 5 | 类型错（`ACCOUNT_SID` 为整数） | False | unproven | 10 |
| 6 | 重复键（含 `\uXXXX` 转义同名键） | False | unproven | 10 |
| 7 | 空白或缩进不同 | False | unproven | 10 |
| 8 | 非法 UTF-8（`7B FF 7D`） | False | unproven | 10 |
| 9 | 缺键或值为 null | False | unproven | 10 |
| 10 | 根为数组 `[{"..."}]` | False | unproven | 10 |
| 11 | 合法十键后追加一个尾键 | False | unproven | 10 |
| 12 | 回执 ACL 多一个写位（Users 带 Write） | — | — | 9 |
| 13 | 任一捕获流 `Wait` 超时或任务失败 | — | — | 20 |
| 14 | 加载器拒绝（rc=1，stderr 无 `OVERALL`/`DONE`） | — | — | 12 |
| 15 | 子端 `not_pass`/1 且报告完整 | — | — | 10 |
| 16 | 报告 `OVERALL=pass` 但子 rc=1 | — | — | 12 |
| 17 | 子端 600 秒未退出 | — | — | 31 |
| 18 | 捕获写后回读 SHA 与内存 SHA 不等 | — | — | 22 |
| 19 | rc 未取得（`RC_STATE=unknown`） | — | — | 12 |

第 6 行说明：PowerShell 5.1 的 `ConvertFrom-Json` 对重复键不报错，转义的同名键也折叠为后者，所以唯一可靠判据是「严格解码 → 重新编码 → 与原字节逐字节相等」。

## §6 机主单次执行申请

### §6.1 路径（父端固定；本稿不主张已存在）

- 父端：`C:\ProgramData\W18-Owner-20261121\owner-parent-v3.ps1`
- 子端正文：`C:\ProgramData\W18-Owner-20261121\readback-v3.ps1`
- 运行目录：`C:\ProgramData\W18-Owner-20261121\run`
- 回执：`run\creation-receipt.json`
- 捕获：`run\readback-stdout.bin`、`run\readback-stderr.bin`、`run\readback-exitcode.txt`

### §6.2 暂存（每件都是排他创建 + 最终 SD + 读回逐字节比对）

1. 子端正文：原字节 = 后像第 36–989 行，954 行 / 51,107 B / `15584e39b37115d8da843c67c6e6e105670dbf416e7121abe78d3cd5e508c07a`；写入后读回逐字节比对，SHA 不符即停。
2. 父端：原字节 = 围栏 2，514 行 / 29,394 B / `a859c10b8ab4d49a0d657752a130fec02ce70cc86ec7d06e19f7b71a75da148a`；同上。
3. 两件都确认后，父端在 gate 3 再核一次子端正文 SHA 与 Zone.Identifier。

### §6.3 启动

```powershell
$ps = 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
& $ps -NoProfile -NonInteractive -File 'C:\ProgramData\W18-Owner-20261121\owner-parent-v3.ps1'
$code = $LASTEXITCODE
Write-Output ('PARENT_EXIT_CODE=' + [string]$code)
```

### §6.4 父端退出码

| 码 | 含义 |
| --- | --- |
| 0 | 子端 `pass`/1，报告与 rc 一致 |
| 2 | 非提升或宿主事实不符 |
| 3 | 账号双源不一致 |
| 4 | 目标账号已存在 |
| 5 | 正文或宿主解释器 SHA 不符 |
| 6 | 正文带 Zone.Identifier |
| 7 | ACL 不精确 |
| 8 | `New-LocalUser` 失败或回读 SID 不符 |
| 9 | 回执写入/读回/ACL/写拒绝不符 |
| 10 | 子端报告 `not_pass`/1 |
| 11 | 子端报告 `premise_failed`/0 |
| 12 | 读回未证（报告缺失或不完整、rc 未知、报告与 rc 不一致） |
| 13 | 口令输入失败 |
| 19 | 类型预检失败 |
| 20 | 捕获流状态不完整 |
| 21 | GUID 目录认领失败 |
| 22 | 捕获回读未验 |
| 30 | 子端未能启动 |
| 31 | 子端 600 秒未退出 |

其余非零一律按失败记录并停。

### §6.5 停止条件

任一门失败即停：不清理、不重试、不替换账号、不改 ACL/策略、不手工补回执。

## §7 未证与未授权

- 未证：三个最终掩码在真实宿主上的行为（本轮只引用 ADJ-008 记录的已观察事实与枚举定义，不重跑）；报告行解析对真实 stderr 的适配；tokens 只是静态解析结果，不是运行证据。
- 未授权：建账号或组、暂存任何 PS1、加载 v3 类型、编译、部署、探针、W 运行；ADJ-20261121-008 未签发创建票。
- 四书验收状态不变。

## §8 围栏定位

| 围栏 | 起始行 | 结束行 | 内容行 | 字节 | SHA-256 |
| --- | --- | --- | --- | --- | --- |
| 1 补丁 A'' | 72 | 131 | 58 | 4,128 | `f5bca65cba65d2ba59d68a7c788ae51311062ade9750120f94bff9cfd6adb6e0` |
| 2 父端正文 v3 | 159 | 674 | 514 | 29,394 | `a859c10b8ab4d49a0d657752a130fec02ce70cc86ec7d06e19f7b71a75da148a` |
| 3 启动片段 | 772 | 777 | 4 | — | 不钉 |

后像公式：v3 文档第 1–447 行 + 补丁 A'' + v3 文档第 472 行至末尾 = 1,079 行；子端正文 = 第 36–989 行 = 954 行 / 51,107 B / `15584e39b37115d8da843c67c6e6e105670dbf416e7121abe78d3cd5e508c07a`。
