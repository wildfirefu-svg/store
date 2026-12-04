# 2026-11-21 W-18 读回正文 v3（审查稿）

适用范围：ADJ-20261121-005 授权范围内唯一一份新增正文。本文件**不运行**、不建目录、不交独立 `.ps1`、不改 `v7/MANIFEST.txt`、不创建账号、不编译、不部署、不启用日志、不跑探针、不恢复 goal。文中行号一律按本文件 Markdown 全文行序标注；围栏正文位于第 36–955 行（围栏标记在第 35、956 行），整份文件共 1044 行。

## 1 四条裁定的落点

| ADJ-005 裁定 | 新正文处置 | 锚点 |
| --- | --- | --- |
| 1. P8 在释放缓冲后才从 `usri4_user_sid` 构造 SID；`PtrToStructure` 只复制指针值，`finally` 释放后不得再解引用 | 改为**缓冲有效期内一次性快照**：`PtrToStructure` 之后、同一 `try` 内立即把 `flags`、`password_expired`、`password` 是否为零、`acct_expires`、`name`、`user_sid` 转成托管值；SID 用 `SecurityIdentifier(IntPtr)` 当场转成字符串；`finally` 只做一次 `NetApiBufferFree`；释放后只读快照，任何 `usri4_*` 指针不再解引用，`$ui` 在快照后立即置空 | 第759行（快照）、第780行（唯一释放）、第784行（释放后仅用快照）、第798行（门判定只读快照） |
| 2. P2 误用 `LocalUser.SIDType`（该对象无此属性）；ADSI 布尔被送进 `Get-StrictInt`，True/False 解析不成整数 | P2 改为读**已唯一绑定的 CIM 行**的 `SIDType`／`LocalAccount`／`Domain`，并与 `LocalUser.SID`、`CIM.SID`、回执 `ACCOUNT_SID` 逐项比；ADSI 三属性改走新增的 `Get-StrictFlag`（只认 `True/False/0/1`，其余一律 null，绝不让 null 变成 0），并把提供方原始类型单独回显 | 第603行（P2 判据）、第706行（ADSI 布尔严格化）、第122行（标志位读取辅助） |
| 3. P13 不能证明"本次创建"：账号 SID 只验格式、创建者 PID 只验正数、同会话号判据可被同桌面另一个 PowerShell 满足 | 目标固定为本机 `w18runner`（前提门硬钉）；回执扩为十键，新增 `CREATOR_PROCESS_START_UTC`；读回侧采集**自身父进程** PID／启动时刻／会话号，要求父进程就是回执记录的创建进程；另要求读回令牌确为 Administrators，并把回执账号 SID 与实测 `LocalUser.SID`／`CIM.SID` 比对、把创建时刻与实测 `PasswordLastSet` 比对（容差 600 s），最后才定 P13；JSON `null`／非对象／缺键／重复键一律未证 | 第38行（固定主体）、第463行（回执十键与 JSON 严格判定）、第378行（宿主与父进程采集）、第179行（P13 定门） |
| 4. 逐门不得借整体结果掩盖漏证 | P7 增加 `LocalUser.PasswordRequired` 与 `CIM.PasswordRequired` 双来源；P10 在组枚举失败／成员无 SID／CIM 关联失败时只能 `unproven`，不再因"没看到管理员"而 pass；P11 的"永不过期"哨兵改为 `4294967295`（`-1` 只记为不可识别值）；P11/P12 缺失一律输出 `null`，且不参与任何门 | 第802行（P7 门）、第861行（P9 组枚举完整性）、第920行（P10 门）、第843行（P11/P12 信息行） |

## 2 缓冲生命周期与"同一创建进程"的行号

**原生缓冲（`USER_INFO_4`）**

1. 第755行：A/B 已核对后唯一调用 `NetUserGetInfo(..., 4, [ref]$buf)`。
2. 第759行：缓冲**仍有效时** `PtrToStructure`，并在同一 `try` 内把六项白名单内容复制为托管值；`usri4_user_sid` 当场构造 `SecurityIdentifier` 并取 `Value` 字符串；随后 `$ui = $null`，结构体变量不再被使用。
3. 第780行：`finally` 中若 `$buf` 非零则 `NetApiBufferFree` 恰好一次，返回码记 `NETAPI_FREE_RC`。
4. 第784行：`finally` 之后只读 `$snap` 字典；P7/P8/P11/P12 全部以快照值为输入（第798行、第802行、第843行）。释放后不解引用任何 `usri4_*` 指针，`usri4_password` 只比较是否为零。

**固定主体**

`$Account` 默认且必须是 `w18runner`：第38行 若参数与钉定名不等（大小写不敏感），直接 `PRECONDITION=FAIL:account_not_pinned`、`rc 2`，不查询任何账号；回执 `ACCOUNT` 也必须等于该钉定名（第484行）。

**同一创建进程**

1. 第378行：读回侧记录自身 `$PID`、身份 SID、`SessionId`、`IsInRole(Administrator)`，并由 `Win32_Process` 取本进程父 PID，再取父进程 `StartTime`（UTC）与 `SessionId`。
2. 第179行：要求回执 `CREATOR_PROCESS_ID` 等于父 PID、`CREATOR_PROCESS_START_UTC` 与父进程启动时刻相差 ≤ 2 s、`CREATOR_SESSION_ID` 同时等于父进程与读回进程的会话号、`CREATOR_SID` 等于读回身份 SID。
3. 执行形态因此被钉死为：**一个提升的宿主进程创建账号并写回执，然后由该进程启动读回子进程并转发其退出码**。这样"同桌面另一个 PowerShell"无法满足父 PID + 启动时刻 + 会话号三者同时相等；若把创建与读回放进同一个进程，则读回无法独占退出码（全文只允许一个 `exit`），因此不允许该形态。

## 3 唯一 PS 源码围栏

```powershell
[CmdletBinding()]
param(
    [string]$Account = 'w18runner',
    [string]$CreationReceipt = '',
    [string]$ExpectedMachine = '',
    [string]$ExpectedReceiptSha256 = ''
)

# W-18 readback v3 (review copy). Windows PowerShell 5.1, x64 only.
# Read-only: LocalAccounts, CIM, ADSI (WinNT provider), netapi32, one receipt file.
# No writes, no child process, no network, no password material.
# Contract: report lines -> stderr only; stdout stays empty; one integer exit 0|1|2.
# Native buffer: everything needed is copied into managed values while the buffer
# is valid; NetApiBufferFree runs once in finally; no native pointer is dereferenced
# after that point.

$ErrorActionPreference = 'Stop'
$WarningPreference = 'SilentlyContinue'
$VerbosePreference = 'SilentlyContinue'
$DebugPreference = 'SilentlyContinue'
$InformationPreference = 'SilentlyContinue'
$ProgressPreference = 'SilentlyContinue'

$script:Lines = New-Object 'System.Collections.Generic.List[string]'
$script:Gates = @{}
$script:SidPattern = '^S-1-5-21-\d{1,10}-\d{1,10}-\d{1,10}-\d{1,10}$'
$script:PinnedAccount = 'w18runner'
$script:ReceiptMaxAgeSeconds = 1800
$script:PasswordLastSetToleranceSeconds = 600
$script:ProcessStartToleranceSeconds = 2

$script:P13 = @{
    luSid = $null
    cimSid = $null
    pwdLastSet = $null
    rbSid = $null
    rbSession = $null
    rbElevated = $null
    parentPid = $null
    parentSession = $null
    parentStart = $null
    rcptSid = $null
    rcptCreatorSid = $null
    rcptSession = $null
    rcptPid = $null
    rcptStart = $null
    rcptCreated = $null
    unproven = (New-Object 'System.Collections.Generic.List[string]')
    contra = (New-Object 'System.Collections.Generic.List[string]')
}

function Add-Line {
    param([string]$Key, [object]$Value)
    $text = 'null'
    if ($null -ne $Value) { $text = [string]$Value }
    $text = $text -replace "[`r`n`t]", ' '
    if ($text.Length -gt 300) { $text = $text.Substring(0, 300) }
    [void]$script:Lines.Add($Key + '=' + $text)
}

function Set-Gate {
    param([string]$Name, [string]$Result, [string]$Detail)
    $script:Gates[$Name] = $Result
    Add-Line $Name $Result
    if (-not [string]::IsNullOrEmpty($Detail)) { Add-Line ($Name + '_DETAIL') $Detail }
}

function Get-StrictInt {
    param([object]$Value)
    if ($null -eq $Value) { return $null }
    if ($Value -is [int]) { return [int64]$Value }
    if ($Value -is [long]) { return [int64]$Value }
    if ($Value -is [uint32]) { return [int64]$Value }
    if ($Value -is [uint16]) { return [int64]$Value }
    if ($Value -is [byte]) { return [int64]$Value }
    if ($Value -is [uint64]) {
        $u = [uint64]$Value
        if ($u -gt [uint64]9223372036854775807) { return $null }
        return [int64]$u
    }
    if ($Value -is [bool]) { return $null }
    $parsed = [int64]0
    if ([int64]::TryParse([string]$Value, [ref]$parsed)) { return $parsed }
    return $null
}

function Get-StrictFlag {
    param([object]$Value)
    if ($null -eq $Value) { return $null }
    if ($Value -is [bool]) { if ([bool]$Value) { return [int64]1 } else { return [int64]0 } }
    if ($Value -is [int]) { if ($Value -eq 0) { return [int64]0 } elseif ($Value -eq 1) { return [int64]1 } else { return $null } }
    if ($Value -is [long]) { if ($Value -eq 0) { return [int64]0 } elseif ($Value -eq 1) { return [int64]1 } else { return $null } }
    if ($Value -is [uint32]) { if ($Value -eq 0) { return [int64]0 } elseif ($Value -eq 1) { return [int64]1 } else { return $null } }
    if ($Value -is [uint16]) { if ($Value -eq 0) { return [int64]0 } elseif ($Value -eq 1) { return [int64]1 } else { return $null } }
    if ($Value -is [byte]) { if ($Value -eq 0) { return [int64]0 } elseif ($Value -eq 1) { return [int64]1 } else { return $null } }
    if ($Value -is [string]) {
        $s = [string]$Value
        if ($s -ceq 'True') { return [int64]1 }
        if ($s -ceq 'False') { return [int64]0 }
        if ($s -ceq '1') { return [int64]1 }
        if ($s -ceq '0') { return [int64]0 }
        return $null
    }
    return $null
}

function Get-PtrString {
    param([IntPtr]$Pointer)
    if ($Pointer -eq [IntPtr]::Zero) { return $null }
    $text = $null
    try { $text = [System.Runtime.InteropServices.Marshal]::PtrToStringUni($Pointer) } catch { return $null }
    if ([string]::IsNullOrEmpty($text)) { return $null }
    return $text
}

function Get-ReceiptValue {
    param([object]$Object, [string]$Name)
    if ($null -eq $Object) { return $null }
    $prop = $Object.PSObject.Properties[$Name]
    if ($null -eq $prop) { return $null }
    return $prop.Value
}

function Complete-Run {
    $names = @('P1', 'P2', 'P3', 'P4', 'P5', 'P6', 'P7', 'P8', 'P9', 'P10', 'P13')
    $rc = 0
    foreach ($n in $names) {
        if (-not $script:Gates.ContainsKey($n)) { $rc = 1 }
        elseif ($script:Gates[$n] -ne 'pass') { $rc = 1 }
    }
    if ($rc -eq 0) { Add-Line 'OVERALL' 'pass' } else { Add-Line 'OVERALL' 'not_pass' }
    Add-Line 'DONE' '1'
    return $rc
}

function Stop-Premise {
    param([string]$Reason)
    Add-Line 'PRECONDITION' ('FAIL:' + $Reason)
    Add-Line 'OVERALL' 'premise_failed'
    Add-Line 'DONE' '0'
    return 2
}

function Resolve-P13 {
    $p = $script:P13
    $unproven = New-Object 'System.Collections.Generic.List[string]'
    $contra = New-Object 'System.Collections.Generic.List[string]'
    foreach ($u in $p['unproven']) { [void]$unproven.Add([string]$u) }
    foreach ($c in $p['contra']) { [void]$contra.Add([string]$c) }

    if ([string]::IsNullOrEmpty([string]$p['rcptSid'])) {
        [void]$unproven.Add('receipt_account_sid_absent')
    } else {
        if ([string]::IsNullOrEmpty([string]$p['luSid'])) { [void]$unproven.Add('measured_localuser_sid_absent') }
        elseif ([string]$p['rcptSid'] -ine [string]$p['luSid']) { [void]$contra.Add('receipt_account_sid_not_localuser') }
        if ([string]::IsNullOrEmpty([string]$p['cimSid'])) { [void]$unproven.Add('measured_cim_sid_absent') }
        elseif ([string]$p['rcptSid'] -ine [string]$p['cimSid']) { [void]$contra.Add('receipt_account_sid_not_cim') }
    }

    if ([string]::IsNullOrEmpty([string]$p['rbSid'])) { [void]$unproven.Add('readback_sid_absent') }
    elseif (-not [string]::IsNullOrEmpty([string]$p['rcptCreatorSid'])) {
        if ([string]$p['rcptCreatorSid'] -ine [string]$p['rbSid']) { [void]$contra.Add('creator_sid_not_readback_sid') }
    }

    if ($null -eq $p['rbSession']) { [void]$unproven.Add('readback_session_absent') }
    elseif ($null -ne $p['rcptSession']) {
        if ([int64]$p['rcptSession'] -ne [int64]$p['rbSession']) { [void]$contra.Add('receipt_session_not_readback_session') }
    }

    if ($null -eq $p['parentPid']) { [void]$unproven.Add('parent_process_absent') }
    elseif ($null -ne $p['rcptPid']) {
        if ([int64]$p['rcptPid'] -ne [int64]$p['parentPid']) { [void]$contra.Add('parent_process_not_creator') }
    }

    if ($null -eq $p['parentSession']) { [void]$unproven.Add('parent_session_absent') }
    elseif ($null -ne $p['rcptSession']) {
        if ([int64]$p['parentSession'] -ne [int64]$p['rcptSession']) { [void]$contra.Add('parent_session_not_receipt_session') }
    }

    if ($null -eq $p['parentStart'] -or $null -eq $p['rcptStart']) { [void]$unproven.Add('process_start_absent') }
    else {
        $delta = [math]::Abs(([datetime]$p['parentStart'] - [datetime]$p['rcptStart']).TotalSeconds)
        if ($delta -gt $script:ProcessStartToleranceSeconds) { [void]$contra.Add('parent_process_start_differs') }
    }

    if ($p['rbElevated'] -ne $true) { [void]$unproven.Add('readback_not_elevated') }

    if ($null -eq $p['rcptCreated']) { [void]$unproven.Add('creation_time_absent') }
    else {
        $created = [datetime]$p['rcptCreated']
        $age = ([datetime]::UtcNow - $created).TotalSeconds
        if ($age -lt -300) { [void]$contra.Add('creation_time_in_future') }
        elseif ($age -gt $script:ReceiptMaxAgeSeconds) { [void]$contra.Add('creation_window_exceeded') }
        if ($null -eq $p['pwdLastSet']) { [void]$unproven.Add('password_last_set_absent') }
        else {
            $pd = [math]::Abs(([datetime]$p['pwdLastSet'] - $created).TotalSeconds)
            if ($pd -gt $script:PasswordLastSetToleranceSeconds) { [void]$contra.Add('password_last_set_not_creation_time') }
        }
    }

    if ($contra.Count -gt 0) { Set-Gate 'P13' 'mismatch' ($contra -join ',') }
    elseif ($unproven.Count -gt 0) { Set-Gate 'P13' 'unproven' ($unproven -join ',') }
    else { Set-Gate 'P13' 'pass' 'pinned_receipt_same_process_elevated' }
}

function Invoke-Readback {

    # ---------- premise: host shape and pinned subject ----------
    Add-Line 'SCRIPT' 'w18-readback-v3'
    Add-Line 'PS_VERSION' ([string]$PSVersionTable.PSVersion)
    Add-Line 'PS_EDITION' ([string]$PSVersionTable.PSEdition)
    Add-Line 'PTR_SIZE' ([string][IntPtr]::Size)
    Add-Line 'IS64BIT_PROCESS' ([string][Environment]::Is64BitProcess)
    Add-Line 'MACHINE' ([Environment]::MachineName)

    $premise = New-Object 'System.Collections.Generic.List[string]'
    if ([string]::IsNullOrEmpty($Account)) { [void]$premise.Add('account_empty') }
    elseif ($Account -ine $script:PinnedAccount) { [void]$premise.Add('account_not_pinned') }
    if ([string]::IsNullOrEmpty($CreationReceipt)) { [void]$premise.Add('receipt_path_empty') }
    if ([string]::IsNullOrEmpty($ExpectedMachine)) { [void]$premise.Add('expected_machine_empty') }
    elseif ([string]::IsNullOrWhiteSpace($ExpectedMachine)) { [void]$premise.Add('expected_machine_blank') }
    $expSha = ''
    if ([string]::IsNullOrEmpty($ExpectedReceiptSha256)) { [void]$premise.Add('expected_sha_empty') }
    else {
        $expSha = $ExpectedReceiptSha256.Trim().ToLowerInvariant()
        if ($expSha -notmatch '^[0-9a-f]{64}$') { [void]$premise.Add('expected_sha_shape') }
    }
    if ($null -eq $PSVersionTable.PSVersion) { [void]$premise.Add('ps_version_unreadable') }
    elseif ([int]$PSVersionTable.PSVersion.Major -ne 5) { [void]$premise.Add('ps_major_not_5') }
    if (-not [Environment]::Is64BitProcess) { [void]$premise.Add('process_not_64bit') }
    if ([IntPtr]::Size -ne 8) { [void]$premise.Add('pointer_size_not_8') }
    if ($premise.Count -gt 0) { return (Stop-Premise ($premise -join ',')) }
    Add-Line 'PRECONDITION' 'ok'

    # ---------- type load: fresh, verified, never preloaded ----------
    $existingNative = ('W18Readback.Native' -as [type])
    $existingUi = ('W18Readback.USER_INFO_4' -as [type])
    if ($null -ne $existingNative -or $null -ne $existingUi) { return (Stop-Premise 'type_already_loaded_unverifiable') }

    $cs = @'
using System;
using System.Runtime.InteropServices;

namespace W18Readback
{
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    public struct USER_INFO_4
    {
        public IntPtr usri4_name;
        public IntPtr usri4_password;
        public uint usri4_password_age;
        public uint usri4_priv;
        public IntPtr usri4_home_dir;
        public IntPtr usri4_comment;
        public uint usri4_flags;
        public IntPtr usri4_script_path;
        public uint usri4_auth_flags;
        public IntPtr usri4_full_name;
        public IntPtr usri4_usr_comment;
        public IntPtr usri4_parms;
        public IntPtr usri4_workstations;
        public uint usri4_last_logon;
        public uint usri4_last_logoff;
        public uint usri4_acct_expires;
        public uint usri4_max_storage;
        public uint usri4_units_per_week;
        public IntPtr usri4_logon_hours;
        public uint usri4_bad_pw_count;
        public uint usri4_num_logons;
        public IntPtr usri4_logon_server;
        public uint usri4_country_code;
        public uint usri4_code_page;
        public IntPtr usri4_user_sid;
        public IntPtr usri4_primary_group_id;
        public IntPtr usri4_profile;
        public IntPtr usri4_home_dir_drive;
        public uint usri4_password_expired;
    }

    public static class Native
    {
        [DllImport("netapi32.dll", CharSet = CharSet.Unicode)]
        public static extern int NetUserGetInfo(string servername, string username, int level, out IntPtr bufptr);

        [DllImport("netapi32.dll")]
        public static extern int NetApiBufferFree(IntPtr buffer);
    }
}
'@

    $loadError = $null
    try {
        Add-Type -TypeDefinition $cs -Language CSharp -ErrorAction Stop
    } catch {
        $loadError = $_
    }
    if ($null -ne $loadError) {
        Add-Line 'LOAD_ERROR_TYPE' ([string]$loadError.Exception.GetType().FullName)
        Add-Line 'LOAD_ERROR_MSG' ([string]$loadError.Exception.Message)
        return (Stop-Premise 'type_load')
    }
    Add-Line 'TYPE_SOURCE' 'compiled_in_this_process'

    $tUi = ('W18Readback.USER_INFO_4' -as [type])
    $tNative = ('W18Readback.Native' -as [type])
    if ($null -eq $tUi -or $null -eq $tNative) { return (Stop-Premise 'type_missing_after_load') }

    # ---------- ABI gate: pinned x64 USER_INFO_4 must match exactly ----------
    $abiProblems = New-Object 'System.Collections.Generic.List[string]'
    $abiSize = $null
    try {
        $abiSize = [int][System.Runtime.InteropServices.Marshal]::SizeOf($tUi)
        if ($abiSize -ne 192) { [void]$abiProblems.Add('size:' + [string]$abiSize + '!=192') }
        $expect = [ordered]@{
            'usri4_name' = 0
            'usri4_password' = 8
            'usri4_priv' = 20
            'usri4_flags' = 40
            'usri4_acct_expires' = 104
            'usri4_units_per_week' = 112
            'usri4_user_sid' = 152
            'usri4_profile' = 168
            'usri4_home_dir_drive' = 176
            'usri4_password_expired' = 184
        }
        foreach ($field in @($expect.Keys)) {
            $k = [string]$field
            $off = [int][System.Runtime.InteropServices.Marshal]::OffsetOf($tUi, $k)
            if ($off -ne [int]$expect[$k]) { [void]$abiProblems.Add($k + ':' + [string]$off + '!=' + [string]$expect[$k]) }
        }
    } catch {
        [void]$abiProblems.Add('marshal_probe:' + [string]$_.Exception.GetType().FullName)
    }
    Add-Line 'ABI_SIZE' ([string]$abiSize)
    if ($abiProblems.Count -gt 0) {
        Add-Line 'ABI' 'fail'
        Add-Line 'ABI_PROBLEMS' ($abiProblems -join ';')
        return (Stop-Premise 'abi')
    }
    Add-Line 'ABI' 'ok'
    Add-Line 'ABI_OFFSETS' 'name=0 password=8 priv=20 flags=40 acct_expires=104 units_per_week=112 user_sid=152 profile=168 home_dir_drive=176 password_expired=184'

    # ---------- readback identity + parent process (same-process binding) ----------
    $ident = $null
    try { $ident = [System.Security.Principal.WindowsIdentity]::GetCurrent() } catch { }
    if ($null -ne $ident -and $null -ne $ident.User) { $script:P13['rbSid'] = [string]$ident.User.Value }
    $rbProcess = $null
    try { $rbProcess = Get-Process -Id $PID -ErrorAction Stop } catch { }
    if ($null -ne $rbProcess) {
        try { $script:P13['rbSession'] = Get-StrictInt $rbProcess.SessionId } catch { }
    }
    $principal = $null
    if ($null -ne $ident) {
        try { $principal = New-Object System.Security.Principal.WindowsPrincipal -ArgumentList $ident } catch { }
    }
    if ($null -ne $principal) {
        try {
            if ($principal.IsInRole([System.Security.Principal.WindowsBuiltInRole]::Administrator)) { $script:P13['rbElevated'] = $true }
            else { $script:P13['rbElevated'] = $false }
        } catch { }
    }
    $parentInfo = $null
    try { $parentInfo = Get-CimInstance -ClassName Win32_Process -Filter ('ProcessId=' + [string]$PID) -ErrorAction Stop } catch { }
    if ($null -ne $parentInfo) {
        $parentPidValue = Get-StrictInt $parentInfo.ParentProcessId
        if ($null -ne $parentPidValue -and $parentPidValue -gt 0) {
            $script:P13['parentPid'] = $parentPidValue
            $parentProcess = $null
            try { $parentProcess = Get-Process -Id ([int]$parentPidValue) -ErrorAction Stop } catch { }
            if ($null -ne $parentProcess) {
                try { $script:P13['parentStart'] = ([datetime]$parentProcess.StartTime).ToUniversalTime() } catch { }
                try { $script:P13['parentSession'] = Get-StrictInt $parentProcess.SessionId } catch { }
            }
        }
    }
    Add-Line 'READBACK_PID' ([string]$PID)
    Add-Line 'READBACK_SID' ([string]$script:P13['rbSid'])
    Add-Line 'READBACK_SESSION_ID' ([string]$script:P13['rbSession'])
    Add-Line 'READBACK_ELEVATED' ([string]$script:P13['rbElevated'])
    Add-Line 'PARENT_PROCESS_ID' ([string]$script:P13['parentPid'])
    Add-Line 'PARENT_SESSION_ID' ([string]$script:P13['parentSession'])
    $parentStartText = 'null'
    if ($null -ne $script:P13['parentStart']) { $parentStartText = ([datetime]$script:P13['parentStart']).ToString('o') }
    Add-Line 'PARENT_PROCESS_START_UTC' $parentStartText
    Add-Line 'READBACK_SHAPE' 'child_of_creation_process'

    # ---------- creation receipt: bytes, digest, strict JSON, ten keys ----------
    $receiptBytes = $null
    if (-not (Test-Path -LiteralPath $CreationReceipt -PathType Leaf)) {
        [void]$script:P13['unproven'].Add('receipt_missing')
    } else {
        try { $receiptBytes = [System.IO.File]::ReadAllBytes($CreationReceipt) } catch { [void]$script:P13['unproven'].Add('receipt_unreadable') }
    }

    $receiptText = $null
    $receiptObj = $null
    if ($null -ne $receiptBytes) {
        Add-Line 'RECEIPT_BYTES' ([string]$receiptBytes.Length)
        $hasBom = $false
        if ($receiptBytes.Length -ge 3) {
            if ($receiptBytes[0] -eq 0xEF -and $receiptBytes[1] -eq 0xBB -and $receiptBytes[2] -eq 0xBF) { $hasBom = $true }
        }
        Add-Line 'RECEIPT_BOM' ([string]$hasBom)
        $sha = $null
        try {
            $sha = [System.Security.Cryptography.SHA256]::Create()
            $hash = $sha.ComputeHash($receiptBytes)
            Add-Line 'RECEIPT_SHA256' (([System.BitConverter]::ToString($hash)).Replace('-', '').ToLowerInvariant())
            $receiptSha = ([System.BitConverter]::ToString($hash)).Replace('-', '').ToLowerInvariant()
            if ($receiptSha -ne $expSha) { [void]$script:P13['contra'].Add('receipt_sha_mismatch') }
        } catch { [void]$script:P13['unproven'].Add('receipt_sha_failed') }
        finally { if ($null -ne $sha) { [void]$sha.Dispose() } }
        try {
            $receiptText = [System.Text.Encoding]::UTF8.GetString($receiptBytes)
            if ($hasBom) { $receiptText = $receiptText.TrimStart([char]0xFEFF) }
        } catch { [void]$script:P13['unproven'].Add('receipt_utf8') }
        if ([string]::IsNullOrWhiteSpace($receiptText)) { [void]$script:P13['unproven'].Add('receipt_empty') }
        else {
            $parseError = $null
            try { $receiptObj = ConvertFrom-Json -InputObject $receiptText -ErrorAction Stop }
            catch { $parseError = $_ }
            if ($null -ne $parseError) { [void]$script:P13['unproven'].Add('receipt_json_invalid') }
            elseif ($null -eq $receiptObj) { [void]$script:P13['unproven'].Add('receipt_json_null') }
            elseif ($receiptObj -isnot [System.Management.Automation.PSCustomObject]) { [void]$script:P13['unproven'].Add('receipt_json_not_object') }
        }
    }

    $allowed = @('RECEIPT_VERSION', 'MACHINE', 'ACCOUNT', 'ACCOUNT_SID', 'CREATOR_SID', 'CREATOR_SESSION_ID', 'CREATOR_PROCESS_ID', 'CREATOR_PROCESS_START_UTC', 'CREATED_UTC', 'CREATE_RESULT')
    if ($null -ne $receiptObj -and $receiptObj -is [System.Management.Automation.PSCustomObject]) {
        $names = @($receiptObj.PSObject.Properties | ForEach-Object { [string]$_.Name })
        foreach ($n in $names) { if ($allowed -notcontains $n) { [void]$script:P13['unproven'].Add('receipt_unexpected_key:' + $n) } }
        foreach ($a in $allowed) {
            if ($names -notcontains $a) { [void]$script:P13['unproven'].Add('receipt_missing_key:' + $a) }
            $hit = ([regex]::Matches($receiptText, '"' + [regex]::Escape($a) + '"\s*:')).Count
            if ($hit -ne 1) { [void]$script:P13['unproven'].Add('receipt_key_count:' + $a + '=' + [string]$hit) }
        }

        $vVersion = Get-ReceiptValue $receiptObj 'RECEIPT_VERSION'
        $rv = Get-StrictInt $vVersion
        if ($null -eq $rv -or $rv -ne 1) { [void]$script:P13['unproven'].Add('receipt_version') }

        $vMachine = Get-ReceiptValue $receiptObj 'MACHINE'
        if ($vMachine -isnot [string] -or [string]::IsNullOrEmpty([string]$vMachine)) { [void]$script:P13['unproven'].Add('receipt_machine_missing') }
        elseif ([string]$vMachine -ine [Environment]::MachineName) { [void]$script:P13['contra'].Add('receipt_machine_mismatch') }
        elseif ([string]$vMachine -ine $ExpectedMachine) { [void]$script:P13['contra'].Add('receipt_expected_machine_mismatch') }

        $vAccount = Get-ReceiptValue $receiptObj 'ACCOUNT'
        if ($vAccount -isnot [string] -or [string]::IsNullOrEmpty([string]$vAccount)) { [void]$script:P13['unproven'].Add('receipt_account_missing') }
        elseif ([string]$vAccount -ine $script:PinnedAccount) { [void]$script:P13['contra'].Add('receipt_account_not_pinned') }
        elseif ([string]$vAccount -ine $Account) { [void]$script:P13['contra'].Add('receipt_account_mismatch') }

        $vSid = Get-ReceiptValue $receiptObj 'ACCOUNT_SID'
        if ($vSid -isnot [string] -or [string]::IsNullOrEmpty([string]$vSid)) { [void]$script:P13['unproven'].Add('receipt_account_sid_missing') }
        elseif ([string]$vSid -notmatch $script:SidPattern) { [void]$script:P13['unproven'].Add('receipt_account_sid_shape') }
        else { $script:P13['rcptSid'] = [string]$vSid }

        $vCreatorSid = Get-ReceiptValue $receiptObj 'CREATOR_SID'
        if ($vCreatorSid -isnot [string] -or [string]::IsNullOrEmpty([string]$vCreatorSid)) { [void]$script:P13['unproven'].Add('receipt_creator_sid_missing') }
        elseif ([string]$vCreatorSid -notmatch '^S-1-[\d-]{1,60}$') { [void]$script:P13['unproven'].Add('receipt_creator_sid_shape') }
        else { $script:P13['rcptCreatorSid'] = [string]$vCreatorSid }

        $vSession = Get-StrictInt (Get-ReceiptValue $receiptObj 'CREATOR_SESSION_ID')
        if ($null -eq $vSession -or $vSession -lt 0) { [void]$script:P13['unproven'].Add('receipt_session_id') }
        else { $script:P13['rcptSession'] = $vSession }

        $vProcess = Get-StrictInt (Get-ReceiptValue $receiptObj 'CREATOR_PROCESS_ID')
        if ($null -eq $vProcess -or $vProcess -le 0) { [void]$script:P13['unproven'].Add('receipt_process_id') }
        else { $script:P13['rcptPid'] = $vProcess }

        $vStart = Get-ReceiptValue $receiptObj 'CREATOR_PROCESS_START_UTC'
        $parsedStart = [datetime]::MinValue
        if ($vStart -isnot [string] -or [string]::IsNullOrEmpty([string]$vStart)) { [void]$script:P13['unproven'].Add('receipt_process_start_missing') }
        elseif (-not [datetime]::TryParse([string]$vStart, [System.Globalization.CultureInfo]::InvariantCulture, [System.Globalization.DateTimeStyles]::RoundtripKind, [ref]$parsedStart)) { [void]$script:P13['unproven'].Add('receipt_process_start_shape') }
        elseif ($parsedStart.Kind -eq [System.DateTimeKind]::Unspecified) { [void]$script:P13['unproven'].Add('receipt_process_start_no_zone') }
        else { $script:P13['rcptStart'] = $parsedStart.ToUniversalTime() }

        $vCreated = Get-ReceiptValue $receiptObj 'CREATED_UTC'
        $parsedCreated = [datetime]::MinValue
        if ($vCreated -isnot [string] -or [string]::IsNullOrEmpty([string]$vCreated)) { [void]$script:P13['unproven'].Add('receipt_created_missing') }
        elseif (-not [datetime]::TryParse([string]$vCreated, [System.Globalization.CultureInfo]::InvariantCulture, [System.Globalization.DateTimeStyles]::RoundtripKind, [ref]$parsedCreated)) { [void]$script:P13['unproven'].Add('receipt_created_shape') }
        elseif ($parsedCreated.Kind -eq [System.DateTimeKind]::Unspecified) { [void]$script:P13['unproven'].Add('receipt_created_no_zone') }
        else { $script:P13['rcptCreated'] = $parsedCreated.ToUniversalTime() }

        $vResult = Get-ReceiptValue $receiptObj 'CREATE_RESULT'
        if ($vResult -isnot [string] -or [string]$vResult -cne 'created_once') { [void]$script:P13['unproven'].Add('receipt_create_result') }

        Add-Line 'RECEIPT_ACCOUNT_SID' ([string]$script:P13['rcptSid'])
        Add-Line 'RECEIPT_CREATOR_SID' ([string]$script:P13['rcptCreatorSid'])
        Add-Line 'RECEIPT_CREATOR_SESSION_ID' ([string]$script:P13['rcptSession'])
        Add-Line 'RECEIPT_CREATOR_PROCESS_ID' ([string]$script:P13['rcptPid'])
        $rcptStartText = 'null'
        if ($null -ne $script:P13['rcptStart']) { $rcptStartText = ([datetime]$script:P13['rcptStart']).ToString('o') }
        Add-Line 'RECEIPT_PROCESS_START_UTC' $rcptStartText
        $rcptCreatedText = 'null'
        if ($null -ne $script:P13['rcptCreated']) { $rcptCreatedText = ([datetime]$script:P13['rcptCreated']).ToString('o') }
        Add-Line 'RECEIPT_CREATED_UTC' $rcptCreatedText
        Add-Line 'RECEIPT_CREATE_RESULT' ([string]$vResult)
    }

    # ---------- P1: existence, presence vs query failure ----------
    $lu = $null
    $luState = 'unknown'
    $luFqid = ''
    try {
        $lu = Get-LocalUser -Name $Account -ErrorAction Stop
        $luState = 'present'
    } catch {
        $luFqid = [string]$_.FullyQualifiedErrorId
        if ($luFqid -like 'UserNotFound*') { $luState = 'absent' } else { $luState = 'error' }
    }
    $cim = $null
    $cimState = 'unknown'
    $cimCount = -1
    try {
        $cimAll = @(Get-CimInstance -ClassName Win32_UserAccount -Filter ('Name=''' + $Account + ''' AND LocalAccount=True') -ErrorAction Stop)
        $cimCount = $cimAll.Count
        if ($cimCount -eq 0) { $cimState = 'absent' }
        elseif ($cimCount -eq 1) { $cimState = 'present'; $cim = $cimAll[0] }
        else { $cimState = 'multiple' }
    } catch { $cimState = 'error' }

    Add-Line 'ACCOUNT' $Account
    Add-Line 'LOCALUSER_STATE' $luState
    Add-Line 'CIM_STATE' $cimState
    Add-Line 'CIM_COUNT' ([string]$cimCount)
    if (-not [string]::IsNullOrEmpty($luFqid)) { Add-Line 'LOCALUSER_FQID' $luFqid }

    $luSidText = $null
    if ($null -ne $lu -and $null -ne $lu.SID) { $luSidText = [string]$lu.SID.Value }
    $cimSidText = $null
    if ($null -ne $cim -and $null -ne $cim.SID) { $cimSidText = [string]$cim.SID }
    $script:P13['luSid'] = $luSidText
    $script:P13['cimSid'] = $cimSidText
    if ($null -ne $lu -and $null -ne $lu.PasswordLastSet -and $lu.PasswordLastSet -is [datetime]) {
        $script:P13['pwdLastSet'] = ([datetime]$lu.PasswordLastSet).ToUniversalTime()
    }
    if (-not [string]::IsNullOrEmpty($luSidText)) { Add-Line 'LOCALUSER_SID' $luSidText }
    if (-not [string]::IsNullOrEmpty($cimSidText)) { Add-Line 'CIM_SID' $cimSidText }
    $pwdLastSetText = 'null'
    if ($null -ne $script:P13['pwdLastSet']) { $pwdLastSetText = ([datetime]$script:P13['pwdLastSet']).ToString('o') }
    Add-Line 'PASSWORD_LAST_SET_UTC' $pwdLastSetText

    if ($luState -eq 'error' -or $cimState -eq 'error' -or $cimState -eq 'multiple') {
        Set-Gate 'P1' 'unproven' ('localuser=' + $luState + ' cim=' + $cimState)
    } elseif ($luState -eq 'absent' -and $cimState -eq 'absent') {
        Set-Gate 'P1' 'mismatch' 'account_absent'
    } elseif ($luState -eq 'present' -and $cimState -eq 'present') {
        $luName = ''
        if ($null -ne $lu -and $null -ne $lu.Name) { $luName = [string]$lu.Name }
        $cimName = ''
        if ($null -ne $cim -and $null -ne $cim.Name) { $cimName = [string]$cim.Name }
        if ($luName -ieq $Account -and $cimName -ieq $Account) { Set-Gate 'P1' 'pass' 'localuser_and_cim_present' }
        else { Set-Gate 'P1' 'mismatch' ('name_drift localuser=' + $luName + ' cim=' + $cimName) }
    } else {
        Set-Gate 'P1' 'unproven' ('source_disagreement localuser=' + $luState + ' cim=' + $cimState)
    }

    if ($script:Gates['P1'] -ne 'pass') {
        foreach ($n in @('P2', 'P3', 'P4', 'P5', 'P6', 'P7', 'P8', 'P9', 'P10')) { Set-Gate $n 'not_evaluated' 'dependency_P1' }
        Add-Line 'P11_ACCOUNT_EXPIRES' 'null'
        Add-Line 'P12_CIM_PASSWORD_EXPIRES' 'null'
        Add-Line 'P12_UF_DONT_EXPIRE_PASSWD' 'null'
        Resolve-P13
        return (Complete-Run)
    }

    # ---------- P2: account type and SID identity across three sources ----------
    $p2Unproven = New-Object 'System.Collections.Generic.List[string]'
    $p2Contra = New-Object 'System.Collections.Generic.List[string]'
    if ([string]::IsNullOrEmpty($luSidText)) { [void]$p2Unproven.Add('localuser_sid_missing') }
    elseif ($luSidText -notmatch $script:SidPattern) { [void]$p2Unproven.Add('localuser_sid_shape') }
    if ([string]::IsNullOrEmpty($cimSidText)) { [void]$p2Unproven.Add('cim_sid_missing') }
    elseif ($cimSidText -notmatch $script:SidPattern) { [void]$p2Unproven.Add('cim_sid_shape') }

    $cimSidTypeValue = $null
    if ($null -ne $cim) { $cimSidTypeValue = Get-StrictInt $cim.SIDType }
    $cimLocalAccountValue = $null
    if ($null -ne $cim -and $cim.LocalAccount -is [bool]) { $cimLocalAccountValue = [bool]$cim.LocalAccount }
    $cimDomainValue = $null
    if ($null -ne $cim -and $cim.Domain -is [string]) { $cimDomainValue = [string]$cim.Domain }
    Add-Line 'CIM_SID_TYPE' ([string]$cimSidTypeValue)
    Add-Line 'CIM_LOCAL_ACCOUNT' ([string]$cimLocalAccountValue)
    Add-Line 'CIM_DOMAIN' ([string]$cimDomainValue)

    if ($null -eq $cimSidTypeValue) { [void]$p2Unproven.Add('cim_sid_type_unreadable') }
    elseif ($cimSidTypeValue -ne 1) { [void]$p2Contra.Add('cim_sid_type_not_user') }
    if ($null -eq $cimLocalAccountValue) { [void]$p2Unproven.Add('cim_local_account_unreadable') }
    elseif ($cimLocalAccountValue -ne $true) { [void]$p2Contra.Add('cim_not_local_account') }
    if ([string]::IsNullOrEmpty($cimDomainValue)) { [void]$p2Unproven.Add('cim_domain_unreadable') }
    elseif ($cimDomainValue -ine [Environment]::MachineName) { [void]$p2Contra.Add('cim_domain_not_machine') }

    if (-not [string]::IsNullOrEmpty($luSidText) -and -not [string]::IsNullOrEmpty($cimSidText)) {
        if ($luSidText -ine $cimSidText) { [void]$p2Contra.Add('localuser_cim_sid_differ') }
    }
    if ([string]::IsNullOrEmpty([string]$script:P13['rcptSid'])) { [void]$p2Unproven.Add('receipt_account_sid_unavailable') }
    else {
        if (-not [string]::IsNullOrEmpty($luSidText) -and [string]$script:P13['rcptSid'] -ine $luSidText) { [void]$p2Contra.Add('receipt_sid_not_localuser') }
        if (-not [string]::IsNullOrEmpty($cimSidText) -and [string]$script:P13['rcptSid'] -ine $cimSidText) { [void]$p2Contra.Add('receipt_sid_not_cim') }
    }

    if ($p2Contra.Count -gt 0) { Set-Gate 'P2' 'mismatch' ($p2Contra -join ',') }
    elseif ($p2Unproven.Count -gt 0) { Set-Gate 'P2' 'unproven' ($p2Unproven -join ',') }
    else { Set-Gate 'P2' 'pass' 'cim_type_user_and_three_sids_equal' }

    # ---------- P3: machine SID prefix from RID 500/501 only ----------
    $p3Problems = New-Object 'System.Collections.Generic.List[string]'
    $prefixes = @{}
    $enumerated = $false
    try {
        $allLocal = @(Get-LocalUser -ErrorAction Stop)
        $enumerated = $true
        foreach ($cand in $allLocal) {
            if ($null -eq $cand -or $null -eq $cand.SID) { continue }
            $t = [string]$cand.SID.Value
            if ($t -match '^(S-1-5-21-\d{1,10}-\d{1,10}-\d{1,10})-(500|501)$') { $prefixes[$Matches[1]] = [string]$cand.Name }
        }
    } catch { [void]$p3Problems.Add('localuser_enum_failed') }
    if (-not $enumerated) { [void]$p3Problems.Add('localuser_enum_incomplete') }
    if ($prefixes.Count -ne 1) { [void]$p3Problems.Add('machine_prefix_source_count_' + [string]$prefixes.Count) }
    $machinePrefix = $null
    if ($prefixes.Count -eq 1) { $machinePrefix = [string](@($prefixes.Keys)[0]) }
    Add-Line 'MACHINE_SID_PREFIX' $machinePrefix
    if (-not [string]::IsNullOrEmpty($machinePrefix) -and -not [string]::IsNullOrEmpty($luSidText)) {
        if ($luSidText -notmatch ('^' + [regex]::Escape($machinePrefix) + '-\d{1,10}$')) { [void]$p3Problems.Add('account_prefix_differs') }
    }
    if ($p3Problems.Count -gt 0) { Set-Gate 'P3' 'unproven' ($p3Problems -join ',') } else { Set-Gate 'P3' 'pass' 'account_prefix_equals_machine_prefix' }

    # ---------- P4: full qualified name round trip ----------
    $p4Problems = New-Object 'System.Collections.Generic.List[string]'
    $fullName = [Environment]::MachineName + '\' + $Account
    $translated = $null
    $roundTrip = $null
    Add-Line 'EXPECTED_FULL_NAME' $fullName
    if ([string]::IsNullOrEmpty($luSidText)) { [void]$p4Problems.Add('sid_missing') }
    else {
        try {
            $sidObj = New-Object System.Security.Principal.SecurityIdentifier -ArgumentList $luSidText
            $acctObj = $sidObj.Translate([System.Security.Principal.NTAccount])
            if ($null -eq $acctObj) { [void]$p4Problems.Add('translate_returned_null') }
            else {
                $translated = [string]$acctObj.Value
                if ([string]::IsNullOrEmpty($translated)) { [void]$p4Problems.Add('translated_name_empty') }
                else {
                    $backObj = (New-Object System.Security.Principal.NTAccount -ArgumentList $translated).Translate([System.Security.Principal.SecurityIdentifier])
                    if ($null -eq $backObj) { [void]$p4Problems.Add('reverse_translate_null') }
                    else { $roundTrip = [string]$backObj.Value }
                }
            }
        } catch { [void]$p4Problems.Add('translate_failed') }
    }
    Add-Line 'TRANSLATED_NAME' $translated
    Add-Line 'ROUNDTRIP_SID' $roundTrip
    if ([string]::IsNullOrEmpty($translated)) { [void]$p4Problems.Add('translated_name_missing') }
    elseif ($translated -ine $fullName) { [void]$p4Problems.Add('qualified_name_differs') }
    if ([string]::IsNullOrEmpty($roundTrip)) { [void]$p4Problems.Add('roundtrip_missing') }
    elseif ($roundTrip -ine $luSidText) { [void]$p4Problems.Add('roundtrip_sid_differs') }
    if ($p4Problems.Count -gt 0) { Set-Gate 'P4' 'mismatch' ($p4Problems -join ',') } else { Set-Gate 'P4' 'pass' 'full_qualified_name_roundtrip' }

    # ---------- P5 / P6: enabled, not locked (ADSI flags parsed strictly) ----------
    $adsiProblems = New-Object 'System.Collections.Generic.List[string]'
    $adsi = $null
    try { $adsi = [ADSI]('WinNT://' + [Environment]::MachineName + '/' + $Account + ',user') } catch { [void]$adsiProblems.Add('bind_construct') }
    $adsiDisabledRaw = $null
    $adsiLockedRaw = $null
    $adsiPwdExpiredRaw = $null
    if ($null -ne $adsi) {
        try { $adsiDisabledRaw = $adsi.AccountDisabled } catch { [void]$adsiProblems.Add('AccountDisabled') }
        try { $adsiLockedRaw = $adsi.IsAccountLocked } catch { [void]$adsiProblems.Add('IsAccountLocked') }
        try { $adsiPwdExpiredRaw = $adsi.PasswordExpired } catch { [void]$adsiProblems.Add('PasswordExpired') }
    } else { [void]$adsiProblems.Add('bind_null') }
    $adsiDisabled = Get-StrictFlag $adsiDisabledRaw
    $adsiLocked = Get-StrictFlag $adsiLockedRaw
    $adsiPwdExpired = Get-StrictFlag $adsiPwdExpiredRaw
    $typeDisabled = 'null'
    if ($null -ne $adsiDisabledRaw) { $typeDisabled = $adsiDisabledRaw.GetType().FullName }
    $typeLocked = 'null'
    if ($null -ne $adsiLockedRaw) { $typeLocked = $adsiLockedRaw.GetType().FullName }
    $typePwdExpired = 'null'
    if ($null -ne $adsiPwdExpiredRaw) { $typePwdExpired = $adsiPwdExpiredRaw.GetType().FullName }

    $luEnabled = $null
    if ($null -ne $lu -and $lu.Enabled -is [bool]) { $luEnabled = [bool]$lu.Enabled }
    $cimLockout = $null
    if ($null -ne $cim -and $cim.Lockout -is [bool]) { $cimLockout = [bool]$cim.Lockout }
    Add-Line 'LOCALUSER_ENABLED' ([string]$luEnabled)
    Add-Line 'ADSI_ACCOUNT_DISABLED' ([string]$adsiDisabled)
    Add-Line 'ADSI_LOCKED' ([string]$adsiLocked)
    Add-Line 'ADSI_PASSWORD_EXPIRED' ([string]$adsiPwdExpired)
    Add-Line 'ADSI_TYPES' ('AccountDisabled=' + $typeDisabled + ' IsAccountLocked=' + $typeLocked + ' PasswordExpired=' + $typePwdExpired)
    Add-Line 'CIM_LOCKOUT' ([string]$cimLockout)
    if ($adsiProblems.Count -gt 0) { Add-Line 'ADSI_PROBLEMS' ($adsiProblems -join ',') }

    if ($null -eq $luEnabled) { Set-Gate 'P5' 'unproven' 'localuser_enabled_unreadable' }
    elseif ($null -eq $adsiDisabled) { Set-Gate 'P5' 'unproven' 'adsi_account_disabled_unreadable' }
    elseif ($luEnabled -ne $true) { Set-Gate 'P5' 'mismatch' 'localuser_disabled' }
    elseif ($adsiDisabled -ne 0) { Set-Gate 'P5' 'mismatch' 'adsi_disabled' }
    else { Set-Gate 'P5' 'pass' 'enabled_two_sources' }

    if ($null -eq $adsiLocked) { Set-Gate 'P6' 'unproven' 'adsi_lock_unreadable' }
    elseif ($null -eq $cimLockout) { Set-Gate 'P6' 'unproven' 'cim_lockout_unreadable' }
    elseif ($adsiLocked -ne 0) { Set-Gate 'P6' 'mismatch' 'adsi_locked' }
    elseif ($cimLockout -ne $false) { Set-Gate 'P6' 'mismatch' 'cim_lockout' }
    else { Set-Gate 'P6' 'pass' 'not_locked_two_sources' }

    # ---------- native snapshot: copy everything out while the buffer is valid ----------
    $netRc = $null
    $freeRc = $null
    $buf = [IntPtr]::Zero
    $snapOk = $false
    $snap = @{
        flags = $null
        pwdExpired = $null
        pwdZero = $null
        acctExpires = $null
        name = $null
        sid = $null
        sidError = $null
    }
    try {
        $netRc = [W18Readback.Native]::NetUserGetInfo($null, $Account, 4, [ref]$buf)
        Add-Line 'NETAPI_RC' ([string]$netRc)
        if ($netRc -eq 0 -and $buf -ne [IntPtr]::Zero) {
            $ui = [System.Runtime.InteropServices.Marshal]::PtrToStructure($buf, $tUi)
            $snap['flags'] = Get-StrictInt $ui.usri4_flags
            $snap['pwdExpired'] = Get-StrictInt $ui.usri4_password_expired
            $snap['pwdZero'] = ($ui.usri4_password -eq [IntPtr]::Zero)
            $snap['acctExpires'] = Get-StrictInt $ui.usri4_acct_expires
            $snap['name'] = Get-PtrString $ui.usri4_name
            if ($ui.usri4_user_sid -ne [IntPtr]::Zero) {
                try {
                    $nativeSidObj = New-Object System.Security.Principal.SecurityIdentifier -ArgumentList $ui.usri4_user_sid
                    if ($null -ne $nativeSidObj) { $snap['sid'] = [string]$nativeSidObj.Value }
                } catch { $snap['sidError'] = [string]$_.Exception.GetType().FullName }
            }
            $snapOk = $true
            $ui = $null
        } elseif ($netRc -eq 0) {
            Add-Line 'NETAPI_BUFFER' 'null'
        }
    } catch {
        Add-Line 'NETAPI_EXCEPTION' ([string]$_.Exception.GetType().FullName)
        $snapOk = $false
    } finally {
        if ($buf -ne [IntPtr]::Zero) {
            try { $freeRc = [W18Readback.Native]::NetApiBufferFree($buf) } catch { $freeRc = -1 }
            Add-Line 'NETAPI_FREE_RC' ([string]$freeRc)
        }
    }
    Add-Line 'NATIVE_SNAPSHOT' ([string]$snapOk)
    Add-Line 'NATIVE_SID_ERROR' ([string]$snap['sidError'])

    if (-not $snapOk) {
        Set-Gate 'P7' 'unproven' 'user_info_4_unavailable'
        Set-Gate 'P8' 'unproven' 'user_info_4_unavailable'
        Add-Line 'P8_DETAIL' 'usri4_password_expired=null adsi_PasswordExpired=null password_ptr_zero=null user_sid_matches=null name_matches=null'
        Add-Line 'P11_ACCOUNT_EXPIRES' 'null'
        Add-Line 'P12_CIM_PASSWORD_EXPIRES' 'null'
        Add-Line 'P12_UF_DONT_EXPIRE_PASSWD' 'null'
    } else {
        $flags = $snap['flags']
        $flagsHex = 'null'
        if ($null -ne $flags) { $flagsHex = '0x' + ([int64]$flags).ToString('X8') }
        Add-Line 'USRI4_FLAGS' $flagsHex
        Add-Line 'USRI4_NAME' ([string]$snap['name'])
        Add-Line 'USRI4_USER_SID' ([string]$snap['sid'])

        # ----- P7: password required, three sources -----
        $luPwdRequired = $null
        if ($null -ne $lu -and $lu.PasswordRequired -is [bool]) { $luPwdRequired = [bool]$lu.PasswordRequired }
        $cimPwdRequired = $null
        if ($null -ne $cim -and $cim.PasswordRequired -is [bool]) { $cimPwdRequired = [bool]$cim.PasswordRequired }
        Add-Line 'LOCALUSER_PASSWORD_REQUIRED' ([string]$luPwdRequired)
        Add-Line 'CIM_PASSWORD_REQUIRED' ([string]$cimPwdRequired)
        $p7Unproven = New-Object 'System.Collections.Generic.List[string]'
        $p7Contra = New-Object 'System.Collections.Generic.List[string]'
        if ($null -eq $flags) { [void]$p7Unproven.Add('flags_unreadable') }
        elseif (([int64]$flags -band 0x20) -ne 0) { [void]$p7Contra.Add('uf_passwd_notreqd_set') }
        if ($null -eq $luPwdRequired) { [void]$p7Unproven.Add('localuser_password_required_unreadable') }
        elseif ($luPwdRequired -ne $true) { [void]$p7Contra.Add('localuser_password_not_required') }
        if ($null -eq $cimPwdRequired) { [void]$p7Unproven.Add('cim_password_required_unreadable') }
        elseif ($cimPwdRequired -ne $true) { [void]$p7Contra.Add('cim_password_not_required') }
        if ($p7Contra.Count -gt 0) { Set-Gate 'P7' 'mismatch' ($p7Contra -join ',') }
        elseif ($p7Unproven.Count -gt 0) { Set-Gate 'P7' 'unproven' ($p7Unproven -join ',') }
        else { Set-Gate 'P7' 'pass' 'password_required_three_sources' }

        # ----- P8: password not expired, layout corroborated -----
        $pwdExpired = $snap['pwdExpired']
        $pwdZero = $snap['pwdZero']
        $nativeSidText = $snap['sid']
        $nameMatches = $false
        if (-not [string]::IsNullOrEmpty([string]$snap['name'])) {
            if ([string]$snap['name'] -ieq $Account) { $nameMatches = $true }
        }
        $nativeSidOk = $false
        if (-not [string]::IsNullOrEmpty([string]$nativeSidText) -and -not [string]::IsNullOrEmpty($luSidText)) {
            if ([string]$nativeSidText -ieq $luSidText) { $nativeSidOk = $true }
        }
        Add-Line 'P8_DETAIL' ('usri4_password_expired=' + [string]$pwdExpired + ' adsi_PasswordExpired=' + [string]$adsiPwdExpired + ' password_ptr_zero=' + [string]$pwdZero + ' user_sid_matches=' + [string]$nativeSidOk + ' name_matches=' + [string]$nameMatches)
        if ($null -eq $pwdExpired) { Set-Gate 'P8' 'unproven' 'password_expired_unreadable' }
        elseif ($null -eq $adsiPwdExpired) { Set-Gate 'P8' 'unproven' 'adsi_password_expired_unreadable' }
        elseif ($pwdZero -ne $true) { Set-Gate 'P8' 'unproven' 'password_pointer_non_zero_never_dereferenced' }
        elseif ($nativeSidOk -ne $true) { Set-Gate 'P8' 'unproven' 'user_sid_not_matching_P2' }
        elseif ($nameMatches -ne $true) { Set-Gate 'P8' 'unproven' 'usri4_name_not_account' }
        elseif ($pwdExpired -ne 0) { Set-Gate 'P8' 'mismatch' 'usri4_password_expired' }
        elseif ($adsiPwdExpired -ne 0) { Set-Gate 'P8' 'mismatch' 'adsi_password_expired' }
        else { Set-Gate 'P8' 'pass' 'password_not_expired_two_sources' }

        # ----- P11 / P12: informational only, null when unreadable -----
        $acctExpiresText = 'null'
        if ($null -ne $snap['acctExpires']) {
            if ([int64]$snap['acctExpires'] -eq 4294967295) { $acctExpiresText = 'never' }
            elseif ([int64]$snap['acctExpires'] -eq -1) { $acctExpiresText = 'minus_one_unrecognized' }
            else { $acctExpiresText = ([int64]$snap['acctExpires']).ToString() }
        }
        Add-Line 'P11_ACCOUNT_EXPIRES' $acctExpiresText
        $dontExpireText = 'null'
        if ($null -ne $flags) {
            if (([int64]$flags -band 0x10000) -ne 0) { $dontExpireText = '1' } else { $dontExpireText = '0' }
        }
        Add-Line 'P12_UF_DONT_EXPIRE_PASSWD' $dontExpireText
        $cimPasswordExpiresText = 'null'
        if ($null -ne $cim -and $cim.PasswordExpires -is [bool]) { $cimPasswordExpiresText = [string]$cim.PasswordExpires }
        Add-Line 'P12_CIM_PASSWORD_EXPIRES' $cimPasswordExpiresText
    }

    # ---------- P9 / P10: group sets by SID, completeness gated ----------
    $memberOf = @{}
    $enumErrors = New-Object 'System.Collections.Generic.List[string]'
    $noSid = New-Object 'System.Collections.Generic.List[string]'
    $enumComplete = $true
    $groups = $null
    try { $groups = @(Get-LocalGroup -ErrorAction Stop) } catch { $enumComplete = $false; [void]$enumErrors.Add('group_enum') }
    if ($null -ne $groups) {
        foreach ($g in $groups) {
            if ($null -eq $g -or $null -eq $g.SID) { $enumComplete = $false; [void]$enumErrors.Add('group_no_sid'); continue }
            $gSidText = [string]$g.SID.Value
            $members = $null
            try { $members = @(Get-LocalGroupMember -SID $g.SID -ErrorAction Stop) } catch { $enumComplete = $false; [void]$enumErrors.Add('members:' + $gSidText); continue }
            foreach ($m in $members) {
                if ($null -eq $m -or $null -eq $m.SID) { $enumComplete = $false; [void]$noSid.Add($gSidText + ':' + [string]$m.Name); continue }
                if ([string]$m.SID.Value -ieq [string]$luSidText) { $memberOf[$gSidText] = [string]$g.Name }
            }
        }
    }

    $cimGroupSids = New-Object 'System.Collections.Generic.List[string]'
    $cimGroupsOk = $false
    if ($null -ne $cim) {
        try {
            $assoc = @(Get-CimAssociatedInstance -InputObject $cim -Association Win32_GroupUser -ResultClassName Win32_Group -ErrorAction Stop)
            foreach ($ag in $assoc) {
                if ($null -eq $ag -or $null -eq $ag.SID) { $enumComplete = $false; [void]$enumErrors.Add('cim_group_no_sid'); continue }
                [void]$cimGroupSids.Add([string]$ag.SID)
            }
            $cimGroupsOk = $true
        } catch { [void]$enumErrors.Add('cim_assoc'); $enumComplete = $false }
    }

    $groupSids = @($memberOf.Keys)
    Add-Line 'GROUPS_SIDS' ($groupSids -join ',')
    $groupNames = @()
    foreach ($k in $groupSids) { $groupNames += [string]$memberOf[$k] }
    Add-Line 'GROUPS_NAMES' ($groupNames -join ',')
    Add-Line 'CIM_GROUPS_SIDS' ($cimGroupSids -join ',')
    Add-Line 'GROUPS_ENUM_COMPLETE' ([string]$enumComplete)
    Add-Line 'ENUM_ERRORS' ($enumErrors -join ',')
    Add-Line 'MEMBER_NO_SID' ($noSid -join ',')

    $usersSid = 'S-1-5-32-545'
    $adminsSid = 'S-1-5-32-544'

    $p9Problems = New-Object 'System.Collections.Generic.List[string]'
    if ($enumComplete -ne $true) { [void]$p9Problems.Add('enum_incomplete') }
    if ($noSid.Count -gt 0) { [void]$p9Problems.Add('member_without_sid') }
    if ($groupSids.Count -ne 1) { [void]$p9Problems.Add('member_of_count_' + [string]$groupSids.Count) }
    elseif ([string]$groupSids[0] -ine $usersSid) { [void]$p9Problems.Add('not_exactly_users') }
    if ($cimGroupsOk -ne $true) { [void]$p9Problems.Add('cim_group_query_failed') }
    else {
        $cimSet = @($cimGroupSids | Sort-Object -Unique)
        if ($cimSet.Count -ne 1) { [void]$p9Problems.Add('cim_member_of_count_' + [string]$cimSet.Count) }
        elseif ([string]$cimSet[0] -ine $usersSid) { [void]$p9Problems.Add('cim_not_exactly_users') }
    }
    if ($p9Problems.Count -gt 0) { Set-Gate 'P9' 'unproven' ($p9Problems -join ',') } else { Set-Gate 'P9' 'pass' 'exactly_builtin_users_two_sources' }

    $p10Unproven = New-Object 'System.Collections.Generic.List[string]'
    $p10Contra = New-Object 'System.Collections.Generic.List[string]'
    if ($enumComplete -ne $true) { [void]$p10Unproven.Add('enum_incomplete') }
    if ($noSid.Count -gt 0) { [void]$p10Unproven.Add('member_without_sid') }
    if ($cimGroupsOk -ne $true) { [void]$p10Unproven.Add('cim_group_query_failed') }
    if ($memberOf.ContainsKey($adminsSid)) { [void]$p10Contra.Add('member_of_administrators') }
    if ($cimGroupsOk -eq $true -and @($cimGroupSids | Where-Object { [string]$_ -ieq $adminsSid }).Count -gt 0) { [void]$p10Contra.Add('cim_member_of_administrators') }
    if ($p10Contra.Count -gt 0) { Set-Gate 'P10' 'mismatch' ($p10Contra -join ',') }
    elseif ($p10Unproven.Count -gt 0) { Set-Gate 'P10' 'unproven' ($p10Unproven -join ',') }
    else { Set-Gate 'P10' 'pass' 'not_member_of_administrators_enum_complete' }

    Resolve-P13
    return (Complete-Run)
}

# ---------- single report channel, single numeric exit ----------
$rc = 2
try {
    $rc = Invoke-Readback
} catch {
    Add-Line 'EXCEPTION_TYPE' ([string]$_.Exception.GetType().FullName)
    Add-Line 'EXCEPTION_MSG' ([string]$_.Exception.Message)
    Add-Line 'EXCEPTION_FQID' ([string]$_.FullyQualifiedErrorId)
    $rc = 2
}

if ($rc -isnot [int]) {
    Add-Line 'RC_CONTRACT' 'violation_non_single_int'
    $rc = 2
}
$rcInt = 2
if (-not [int]::TryParse([string]$rc, [ref]$rcInt)) { $rcInt = 2 }
if ($rcInt -lt 0 -or $rcInt -gt 2) { $rcInt = 2 }

foreach ($line in $script:Lines) { [Console]::Error.WriteLine($line) }
exit $rcInt
```

## 4 输出通道与退出码契约（静态预期，非实测）

| 路径 | stdout | stderr | 进程退出码 |
| --- | --- | --- | --- |
| 正常（全部 P 门 `pass`） | 0 字节 | 报告行，末两行 `OVERALL=pass`、`DONE=1` | 0 |
| 门失败（任一 `unproven`/`mismatch`） | 0 字节 | 报告行，含该门与其 `_DETAIL`，`OVERALL=not_pass`、`DONE=1` | 1 |
| 前提失败（宿主/参数/类型/ABI） | 0 字节 | 报告行，`PRECONDITION=FAIL:<原因>`、`OVERALL=premise_failed`、`DONE=0` | 2 |
| 未捕获异常（被顶层接住） | 0 字节 | 报告行，`EXCEPTION_TYPE=` 等三行 | 2 |

调用方式：整份正文只有一个 `exit`（第955行），其值只用于进程退出码；报告行只经 `[Console]::Error.WriteLine` 写 stderr（第954行）。执行票须以子进程方式启动 `powershell.exe -NoProfile -NonInteractive -File <绝对路径> ...`，由 `$LASTEXITCODE` 取唯一整数、由 `2>` 取报告字节；不得在已加载 `W18Readback` 类型的宿主里再跑（会被 `type_already_loaded_unverifiable` 拒绝并返回 2）。

## 5 关键负例的静态预期

| 负例 | 触发方式 | 预期报告要点 | 预期 rc |
| --- | --- | --- | --- |
| 正常 | 十键回执、同一创建进程作父进程、提升身份、各门相符 | `P13=pass`、`P1..P10=pass`、`OVERALL=pass`、`DONE=1` | 0 |
| 回执 SID 不同 | 回执 `ACCOUNT_SID` 改成另一个合法 SID | `P2=mismatch receipt_sid_not_localuser`（或 `receipt_sid_not_cim`）、`P13=mismatch receipt_account_sid_not_localuser`、`OVERALL=not_pass` | 1 |
| 同桌面不同进程 | 由另一个同会话、同身份的 PowerShell 启动读回 | `P13=mismatch parent_process_not_creator`（若起止时刻不同则并含 `parent_process_start_differs`） | 1 |
| JSON null | 回执正文为 `null` | `P13=unproven receipt_json_null`，不出现任何"跳过键检查后 pass" | 1 |
| JSON 非对象 | 正文为 `[]` 或字符串 | `P13=unproven receipt_json_not_object` | 1 |
| 组枚举失败 | `Get-LocalGroup` 或某个 `Get-LocalGroupMember` 抛错 | `P9=unproven enum_incomplete`、`P10=unproven enum_incomplete`（**不**会因"没看到管理员"而 pass）、`GROUPS_ENUM_COMPLETE=False` | 1 |
| 成员无 SID | 组内有无法解析 SID 的成员 | `P9=unproven member_without_sid`、`P10=unproven member_without_sid`、`MEMBER_NO_SID` 非空 | 1 |
| 账号不存在 | 未创建即读回 | `P1=mismatch account_absent`，P2–P10 `not_evaluated`，`P13=unproven measured_localuser_sid_absent` | 1 |
| 回执被替换 | 回执 SHA 与 `-ExpectedReceiptSha256` 不等 | `P13=mismatch receipt_sha_mismatch` | 1 |
| 回执缺键/多键/重复键 | 少一个键、多一个键、同一键出现两次 | `P13=unproven receipt_missing_key:*` / `receipt_unexpected_key:*` / `receipt_key_count:*` | 1 |
| 创建时刻过旧 | `CREATED_UTC` 距读回超过 1800 s | `P13=mismatch creation_window_exceeded` | 1 |
| 账号非本次创建 | `PasswordLastSet` 与 `CREATED_UTC` 相差超过 600 s | `P13=mismatch password_last_set_not_creation_time` | 1 |
| 非提升身份 | 读回令牌不在 Administrators | `P13=unproven readback_not_elevated` | 1 |
| ADSI 布尔为字符串 | `AccountDisabled` 返回 `True`/`False` | 由 `Get-StrictFlag` 正常解析；若为其它形态则 `P5/P8=unproven`，绝不当 0 | 1 |
| ABI 不符 | 非 x64 或结构布局漂移 | `ABI=fail`、`PRECONDITION=FAIL:abi`，且**未发起** `NetUserGetInfo` | 2 |
| 账号未钉定 | `-Account` 传其它名字 | `PRECONDITION=FAIL:account_not_pinned` | 2 |
| 类型加载失败 | csc 不可用或源码被改 | `LOAD_ERROR_TYPE=`、`PRECONDITION=FAIL:type_load` | 2 |

以上均为按正文控制流推导的静态预期，未执行、未加载类型、未用任何账号试验。

## 6 读取面 / 写入面 / 不触碰面

- 读取：`Get-LocalUser`（按名与全量枚举）、`Get-LocalGroup`、`Get-LocalGroupMember -SID`（参数是**组** SID）、`Get-CimInstance Win32_UserAccount`、`Get-CimInstance Win32_Process`（只读本进程的父 PID）、`Get-CimAssociatedInstance Win32_GroupUser→Win32_Group`、`Get-Process`（本进程与父进程的启动时刻/会话号）、ADSI `WinNT:` 只读属性、`netapi32!NetUserGetInfo(level 4)` 与 `NetApiBufferFree`、以及一份由执行票指定的创建回执文件。
- 写入：正文**零写入**。唯一可能的文件活动是 `Add-Type` 的编译过程，属宿主工具链行为，未表征、不得当作"零落盘"保证。
- 不触碰：口令与 SAM、`usri4_password` 指针内容（只比较是否为零，**绝不**解引用）、网络、子进程、服务、注册表写、计划任务、事件日志设置、W 任何根目录。
- 明文约束：`$Account` 必须等于钉定名 `w18runner`，随后才进入 CIM 过滤器字符串，故不接受引号与通配符注入。

## 7 账号状态来源与判定口径

| 门 | 判据 | 来源 |
| --- | --- | --- |
| P1 | 存在且两源一致；查询失败与不存在分开 | LocalUser + CIM `Win32_UserAccount`（`LocalAccount=True`） |
| P2 | `CIM.SIDType=1(SidTypeUser)`、`CIM.LocalAccount=True`、`CIM.Domain=本机名`，且 `LocalUser.SID`=`CIM.SID`=回执 `ACCOUNT_SID` | CIM 行字段 + LocalUser.SID + 回执 |
| P3 | 账号 SID 前缀等于本机 `-500`/`-501` 前缀；来源必须唯一 | 全量 LocalUser 枚举（不读 SAM） |
| P4 | `MACHINE\name` 全等、SID→名→SID 往返一致 | `SecurityIdentifier.Translate`、`NTAccount` |
| P5 | 启用 | LocalUser.Enabled + ADSI `AccountDisabled==0`（严格布尔解析） |
| P6 | 未锁 | ADSI `IsAccountLocked==0` + CIM `Lockout==False` |
| P7 | 未设"不需口令" | `usri4_flags & 0x20 == 0` + `LocalUser.PasswordRequired=True` + `CIM.PasswordRequired=True` |
| P8 | 口令未过期且布局可信 | `usri4_password_expired==0` + ADSI `PasswordExpired==0`（严格布尔） + 口令指针为零 + 原生 SID 等于 P2 的 SID + 原生 name 等于账号 |
| P9 | 组集合恰为 `{S-1-5-32-545}`，枚举完整且无无 SID 成员 | LocalGroup 逐组按组 SID 列成员 + CIM 关联交叉 |
| P10 | 非 `S-1-5-32-544` 成员，且枚举必须完整 | 同上两源；枚举不完整只能 `unproven` |
| P11 | 仅信息：账号过期时间（`4294967295` 记 `never`，`-1` 记 `minus_one_unrecognized`，读不到记 `null`） | `usri4_acct_expires` |
| P12 | 仅信息：`CIM.PasswordExpires` 与 `UF_DONT_EXPIRE_PASSWD`，各自可 `null` | CIM + `usri4_flags` |
| P13 | 回执 SHA、十键、机器、钉定账号、账号 SID（与实测两源相等）、创建者 SID、会话号、父进程 PID 与启动时刻、提升身份、创建时刻窗口、`PasswordLastSet` 一致性全部成立 | 回执 JSON + 本进程/父进程/账号实测 |

`P9` 与 `P10` 的"不符"口径分开：组集合超出 `Users` 记 `P9=unproven`（集合不等，不能断言是错是缺），落入 `Administrators` 记 `P10=mismatch`（确定性否定），而枚举不完整或成员无 SID 对两门都只能 `unproven`。任一 `unproven`/`mismatch` 都不允许整体 PASS。

## 8 回执的落点、生成、传递与保护边界（未来执行票必须写死）

本节是**前置要求**，不是本稿的授权；任何"创建一次、同会话立即读回"的执行票都必须逐项写死，否则本稿的 P13 不成立：

1. **落点**：固定绝对路径（票内具名，不含变量），由创建进程以 `FileMode.CreateNew` 排他创建；文件已存在即整票作废，不覆盖、不改写。
2. **生成**：只由创建进程在创建成功后一次写入，十键取值全部在该进程内当场采集；`CREATED_UTC` 取创建调用完成后立刻的 `[DateTime]::UtcNow`，`CREATOR_PROCESS_START_UTC` 取该进程 `StartTime.ToUniversalTime()`，两者都用 `o` 往返格式。
3. **传递**：创建进程把自己的报告里的 `RECEIPT_SHA256=<hex>` 打印出来，由机主原样作为 `-ExpectedReceiptSha256` 传给读回；**不得**由读回侧从同一文件现算再自比（那样文件和摘要互相自证）。
4. **保护**：写入后立即置只读并加显式 ACL（仅 SYSTEM 与 Administrators 可读，其余拒绝）；读回只用 `FileAccess.Read` 打开。
5. **边界**：本设计信任机主的诚实性，只防"误用旧回执/错账号/错会话/错进程"，不防同时伪造文件与摘要的恶意行为；需要防后者就必须引入本稿之外的签名权威。

## 9 静态解析结果

本围栏已用 Windows PowerShell 5.1（`5.1.19041`，`C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe`）的 `[System.Management.Automation.Language.Parser]::ParseInput` 做过一次纯文本解析：只读本 Markdown、在内存中切出围栏正文后解析，**不执行、不加载类型、不写任何文件、不发起原生调用**。结果见交付消息；围栏正文 48765 B、纯 ASCII、整份文件 CR 0、无 BOM、单个围栏块。

该数值只证明语法可解析。它不证明 `Add-Type` 在本机能编译、不证明 ABI 常量与目标机相符、不证明任一门可达，更不证明三路径输出或 rc 契约——那些都仍未实测。

## 10 未证与未授权

- 未执行任何一行；三路径输出、各门取值、rc 0/1/2 全部是静态预期。
- ABI 常量（`192`、十个偏移）按 `lmaccess.h` 字段序在 x64 自然对齐下推导，须由独立复核在目标机确认；正文以等值门强制，不符即停在 2。
- `Add-Type` 的工具链文件活动、csc 临时目录、编译失败的具体异常类型在不同补丁级别上可能不同，均未表征。
- ADSI 三属性在个别补丁级别的返回类型（`bool` / `int` / `VARIANT`）未实测；`Get-StrictFlag` 只接受 `True/False/0/1` 四形态，其余一律 null → 未证。
- `Get-LocalGroupMember -SID` 对"成员无 SID"的行为依文档假定为返回成员对象且 `SID` 为空；若实际抛错则落入 `ENUM_ERRORS` 并使 `GROUPS_ENUM_COMPLETE=False`，仍不可 PASS。
- `Win32_Process.ParentProcessId` 在父进程存活期间读取；本稿执行形态要求父进程等待子进程结束，因此该前提由执行票保证，未在本稿内自证。
- 本文件不创建账号、不替换任何原件、不编译、不部署、不启用日志、不运行探针、不跑 W。是否签发"创建一次、同会话立即读回"执行票，仍待裁定。
