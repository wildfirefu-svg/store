# 2026-11-21 W-18 读回正文 v2（审查稿）

适用范围：ADJ-20261121-004 授权范围内唯一一份修订正文，取代 `v8/w18-readback-20261121.ps1` 的正文送审。本文件**不运行**、不建目录、不交独立 `.ps1`、不更新 manifests、不创建账号、不编译、不部署。文中行号一律按本文件 Markdown 全文行序标注；围栏正文位于第 17–654 行（围栏标记在第 16、655 行），整份文件 730 行。

## 1 四条阻断的落点

| ADJ-004 阻断 | 新正文处置 | 锚点 |
| --- | --- | --- |
| C# 类型只是字符串，`Add-Type` 只在注释里；新会话无类型可用 | 围栏内**真实**调用 `Add-Type`（正文执行路径，不是注释）；加载失败即前提失败并给 rc 2；已存在同名类型时**拒绝**而不复用（无法核实其来源），强制一次运行一个新鲜宿主进程；先报 PS 版本、进程位数、指针宽度；明确披露 csc 编译期的临时写面属宿主行为、未表征 | L111–L137（宿主与参数前提）、L139（预载类型拒绝）、L142–L193（C# 源）、L195（唯一 `Add-Type` 调用）、L199–L208（加载失败即 rc 2、类型存在性复核） |
| 报告字符串与返回整数共用成功流，调用者收到对象序列 | 报告行只走 `[Console]::Error.WriteLine`（stderr 字节流），成功流零输出；整份正文只有一个 `exit`，其值即唯一整数退出码；另加 `RC_CONTRACT` 守卫：若函数仍泄漏多个对象，直接判 2 并登记违例 | L634–L654（报告通道与单一退出）、L645（rc 形状守卫）、L653（唯一 stderr 写入循环）、L654（唯一 `exit`） |
| 会话标记只打印、缺失不阻断；可选环境变量名与标记值回显 | 删除 `-CreateMarkerVariable` 与任何环境变量名/值回显；改固定九键创建回执绑定：机器名、账号、账号 SID、创建者 SID、创建者会话号、创建者进程号、创建时刻（round-trip 解析）、`CREATE_RESULT=created_once`、回执版本；回执整件 SHA-256 必须等于外部钉定值；读回侧同时取本进程身份 SID 与 SessionId 与之比较；缺字段=未证、确定性不等=不符，二者都不可 PASS；新增门 `P13` | L245–L327（回执读取、九键白名单、逐字段核验与 P13 定门）、L287–L292（白名单与增删键检查）、L327（P13 定门） |
| 先解封送再打印布局，未对钉定 ABI 作等值门；null 被转成 false/0 | 解析缓冲与读取任何指针之前，先对独立钉定的 x64 ABI 作**等值门**：`SizeOf==192` 且十个字段偏移逐一相等，任一不符即 rc 2 且**不发起任何原生调用**（`NetUserGetInfo` 在正文只有一个调用点，位于该门之后）；所有取值经严格存在性/类型检查后才转换；P2 比较 CIM.SID 与 LocalUser.SID；P4 比较完整本机限定名并做 SID→名→SID 往返；P1 区分"查询失败"与"确实不存在" | L210–L243（ABI 等值门：L214–L215 尺寸、L216–L232 十字段偏移、L237–L241 不符即停）、L498（唯一 `NetUserGetInfo` 调用点，位于该门之后）、L57–L107（严格取值/输出辅助）、L331–L386（P1 查询失败与确实不存在分型）、L388–L401（P2 双源 SID 比较与定门）、L426–L455（P4 完整限定名往返与定门） |

## 2 唯一 PS 源码围栏

```powershell
[CmdletBinding()]
param(
    [string]$Account = '',
    [string]$CreationReceipt = '',
    [string]$ExpectedMachine = '',
    [string]$ExpectedReceiptSha256 = ''
)

# W-18 readback v2 (review copy). Windows PowerShell 5.1, x64 only.
# Read-only: LocalAccounts, CIM, ADSI (WinNT provider), netapi32, one receipt file.
# No writes, no child process, no network, no password material.
# Contract: report lines -> stderr only; stdout stays empty; one integer exit 0|1|2.

$ErrorActionPreference = 'Stop'
$WarningPreference = 'SilentlyContinue'
$VerbosePreference = 'SilentlyContinue'
$DebugPreference = 'SilentlyContinue'
$InformationPreference = 'SilentlyContinue'
$ProgressPreference = 'SilentlyContinue'

$script:Lines = New-Object 'System.Collections.Generic.List[string]'
$script:Gates = @{}
$script:SidPattern = '^S-1-5-21-\d{1,10}-\d{1,10}-\d{1,10}-\d{1,10}$'

function Add-Line {
    param([string]$Key, [object]$Value)
    $text = '<null>'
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
    if ($Value -is [uint64]) {
        $u = [uint64]$Value
        if ($u -gt [uint64]9223372036854775807) { return $null }
        return [int64]$u
    }
    $parsed = [int64]0
    if ([int64]::TryParse([string]$Value, [ref]$parsed)) { return $parsed }
    return $null
}

function Get-StrictEnumInt {
    param([object]$Value)
    if ($null -eq $Value) { return $null }
    if ($Value -is [System.Enum]) { return [int64]$Value }
    return (Get-StrictInt $Value)
}

function Get-PtrString {
    param([IntPtr]$Pointer)
    if ($Pointer -eq [IntPtr]::Zero) { return $null }
    $text = $null
    try { $text = [System.Runtime.InteropServices.Marshal]::PtrToStringUni($Pointer) } catch { return $null }
    if ([string]::IsNullOrEmpty($text)) { return $null }
    return $text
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

function Invoke-Readback {

    # ---------- premise: host shape and parameters ----------
    Add-Line 'SCRIPT' 'w18-readback-v2'
    Add-Line 'PS_VERSION' ([string]$PSVersionTable.PSVersion)
    Add-Line 'PS_EDITION' ([string]$PSVersionTable.PSEdition)
    Add-Line 'PTR_SIZE' ([string][IntPtr]::Size)
    Add-Line 'IS64BIT_PROCESS' ([string][Environment]::Is64BitProcess)
    Add-Line 'MACHINE' ([Environment]::MachineName)

    $premise = New-Object 'System.Collections.Generic.List[string]'
    if ([string]::IsNullOrEmpty($Account)) { [void]$premise.Add('account_empty') }
    elseif ($Account -notmatch '^[A-Za-z][A-Za-z0-9._-]{0,19}$') { [void]$premise.Add('account_shape') }
    if ([string]::IsNullOrEmpty($CreationReceipt)) { [void]$premise.Add('receipt_path_empty') }
    if ([string]::IsNullOrEmpty($ExpectedMachine)) { [void]$premise.Add('expected_machine_empty') }
    elseif ($ExpectedMachine -notmatch '^[A-Za-z0-9._-]{1,64}$') { [void]$premise.Add('expected_machine_shape') }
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
    $existing = ('W18Readback.Native' -as [type])
    if ($null -ne $existing) { return (Stop-Premise 'type_already_loaded_unverifiable') }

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

    # ---------- P13: creation receipt and session binding ----------
    $p13Unproven = New-Object 'System.Collections.Generic.List[string]'
    $p13Contra = New-Object 'System.Collections.Generic.List[string]'
    $readbackSid = $null
    $readbackSession = $null
    try {
        $ident = [System.Security.Principal.WindowsIdentity]::GetCurrent()
        if ($null -ne $ident -and $null -ne $ident.User) { $readbackSid = [string]$ident.User.Value }
    } catch { [void]$p13Unproven.Add('identity_unreadable') }
    try { $readbackSession = Get-StrictInt ([System.Diagnostics.Process]::GetCurrentProcess().SessionId) } catch { [void]$p13Unproven.Add('session_unreadable') }
    if ([string]::IsNullOrEmpty($readbackSid)) { [void]$p13Unproven.Add('readback_sid_missing') }
    if ($null -eq $readbackSession) { [void]$p13Unproven.Add('readback_session_missing') }
    Add-Line 'READBACK_SID' $readbackSid
    Add-Line 'READBACK_SESSION_ID' ([string]$readbackSession)

    $receiptBytes = $null
    $receiptSha = $null
    $receiptObj = $null
    if (-not (Test-Path -LiteralPath $CreationReceipt -PathType Leaf)) {
        [void]$p13Unproven.Add('receipt_missing')
    } else {
        try { $receiptBytes = [System.IO.File]::ReadAllBytes($CreationReceipt) } catch { [void]$p13Unproven.Add('receipt_unreadable') }
    }
    if ($null -ne $receiptBytes) {
        $sha = $null
        try {
            $sha = [System.Security.Cryptography.SHA256]::Create()
            $hash = $sha.ComputeHash($receiptBytes)
            $receiptSha = ([System.BitConverter]::ToString($hash)).Replace('-', '').ToLowerInvariant()
        } catch { [void]$p13Unproven.Add('receipt_sha_failed') }
        finally { if ($null -ne $sha) { [void]$sha.Dispose() } }
        if ([string]::IsNullOrEmpty($receiptSha)) { [void]$p13Unproven.Add('receipt_sha_missing') }
        else {
            Add-Line 'RECEIPT_SHA256' $receiptSha
            if ($receiptSha -ne $expSha) { [void]$p13Contra.Add('receipt_sha_mismatch') }
        }
        try {
            $json = [System.Text.Encoding]::UTF8.GetString($receiptBytes)
            $receiptObj = $json | ConvertFrom-Json
        } catch { [void]$p13Unproven.Add('receipt_json_invalid') }
    }

    $allowed = @('RECEIPT_VERSION', 'MACHINE', 'ACCOUNT', 'ACCOUNT_SID', 'CREATOR_SID', 'CREATOR_SESSION_ID', 'CREATOR_PROCESS_ID', 'CREATED_UTC', 'CREATE_RESULT')
    if ($null -ne $receiptObj) {
        $names = @($receiptObj.PSObject.Properties | ForEach-Object { [string]$_.Name })
        foreach ($n in $names) { if ($allowed -notcontains $n) { [void]$p13Unproven.Add('receipt_unexpected_key') } }
        foreach ($a in $allowed) { if ($names -notcontains $a) { [void]$p13Unproven.Add('receipt_missing_key') } }

        $rv = Get-StrictInt $receiptObj.RECEIPT_VERSION
        if ($null -eq $rv -or $rv -ne 1) { [void]$p13Unproven.Add('receipt_version') }
        $rm = [string]$receiptObj.MACHINE
        if ([string]::IsNullOrEmpty($rm)) { [void]$p13Unproven.Add('receipt_machine_missing') }
        elseif ($rm -ine [Environment]::MachineName) { [void]$p13Contra.Add('receipt_machine_mismatch') }
        elseif ($rm -ine $ExpectedMachine) { [void]$p13Contra.Add('receipt_expected_machine_mismatch') }
        $ra = [string]$receiptObj.ACCOUNT
        if ([string]::IsNullOrEmpty($ra)) { [void]$p13Unproven.Add('receipt_account_missing') }
        elseif ($ra -ine $Account) { [void]$p13Contra.Add('receipt_account_mismatch') }
        $rs = [string]$receiptObj.ACCOUNT_SID
        if ([string]::IsNullOrEmpty($rs)) { [void]$p13Unproven.Add('receipt_account_sid_missing') }
        elseif ($rs -notmatch $script:SidPattern) { [void]$p13Unproven.Add('receipt_account_sid_shape') }
        $rc2 = [string]$receiptObj.CREATOR_SID
        if ([string]::IsNullOrEmpty($rc2)) { [void]$p13Unproven.Add('receipt_creator_sid_missing') }
        elseif ($rc2 -notmatch '^S-1-[\d-]{1,60}$') { [void]$p13Unproven.Add('receipt_creator_sid_shape') }
        elseif (-not [string]::IsNullOrEmpty($readbackSid) -and $rc2 -ine $readbackSid) { [void]$p13Contra.Add('creator_sid_not_readback_sid') }
        $reset = Get-StrictInt $receiptObj.CREATOR_SESSION_ID
        if ($null -eq $reset -or $reset -lt 0) { [void]$p13Unproven.Add('receipt_session_id') }
        elseif ($null -ne $readbackSession -and [int64]$reset -ne [int64]$readbackSession) { [void]$p13Contra.Add('session_id_mismatch') }
        $rproc = Get-StrictInt $receiptObj.CREATOR_PROCESS_ID
        if ($null -eq $rproc -or $rproc -le 0) { [void]$p13Unproven.Add('receipt_process_id') }
        $created = [datetime]::MinValue
        $createdText = [string]$receiptObj.CREATED_UTC
        if ([string]::IsNullOrEmpty($createdText)) { [void]$p13Unproven.Add('receipt_created_missing') }
        elseif (-not [datetime]::TryParse($createdText, [System.Globalization.CultureInfo]::InvariantCulture, [System.Globalization.DateTimeStyles]::RoundtripKind, [ref]$created)) { [void]$p13Unproven.Add('receipt_created_shape') }
        elseif ($created -gt [datetime]::UtcNow.AddMinutes(5)) { [void]$p13Unproven.Add('receipt_created_future') }
        $cres = [string]$receiptObj.CREATE_RESULT
        if ($cres -ne 'created_once') { [void]$p13Unproven.Add('receipt_create_result') }
        Add-Line 'RECEIPT_CREATED_UTC' $createdText
        Add-Line 'RECEIPT_CREATE_RESULT' $cres
        Add-Line 'RECEIPT_ACCOUNT_SID' $rs
        Add-Line 'RECEIPT_CREATOR_SID' $rc2
        Add-Line 'RECEIPT_CREATOR_SESSION_ID' ([string]$reset)
    }
    if ($p13Contra.Count -gt 0) { Set-Gate 'P13' 'mismatch' ($p13Contra -join ',') }
    elseif ($p13Unproven.Count -gt 0) { Set-Gate 'P13' 'unproven' ($p13Unproven -join ',') }
    else { Set-Gate 'P13' 'pass' 'receipt_sha_and_session_bound' }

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
    if (-not [string]::IsNullOrEmpty($luSidText)) { Add-Line 'LOCALUSER_SID' $luSidText }
    if (-not [string]::IsNullOrEmpty($cimSidText)) { Add-Line 'CIM_SID' $cimSidText }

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
        Add-Line 'P11_ACCOUNT_EXPIRES' 'not_evaluated'
        Add-Line 'P12_POLICY_INFO' 'not_evaluated'
        return (Complete-Run)
    }

    # ---------- P2: SID identity across LocalUser and CIM ----------
    $p2Problems = New-Object 'System.Collections.Generic.List[string]'
    if ([string]::IsNullOrEmpty($luSidText)) { [void]$p2Problems.Add('localuser_sid_missing') }
    if ([string]::IsNullOrEmpty($cimSidText)) { [void]$p2Problems.Add('cim_sid_missing') }
    if (-not [string]::IsNullOrEmpty($luSidText) -and $luSidText -notmatch $script:SidPattern) { [void]$p2Problems.Add('localuser_sid_shape') }
    $sidTypeValue = $null
    if ($null -ne $lu) { $sidTypeValue = Get-StrictEnumInt $lu.SIDType }
    if ($null -eq $sidTypeValue) { [void]$p2Problems.Add('sid_type_unreadable') }
    elseif ($sidTypeValue -ne 1) { [void]$p2Problems.Add('sid_type_not_user') }
    Add-Line 'SID_TYPE' ([string]$sidTypeValue)
    if (-not [string]::IsNullOrEmpty($luSidText) -and -not [string]::IsNullOrEmpty($cimSidText)) {
        if ($luSidText -ine $cimSidText) { [void]$p2Problems.Add('localuser_cim_sid_differ') }
    }
    if ($p2Problems.Count -gt 0) { Set-Gate 'P2' 'mismatch' ($p2Problems -join ',') } else { Set-Gate 'P2' 'pass' 'localuser_sid_equals_cim_sid' }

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
            $sidObj = New-Object System.Security.Principal.SecurityIdentifier($luSidText)
            $acctObj = $sidObj.Translate([System.Security.Principal.NTAccount])
            if ($null -eq $acctObj) { [void]$p4Problems.Add('translate_returned_null') }
            else {
                $translated = [string]$acctObj.Value
                if ([string]::IsNullOrEmpty($translated)) { [void]$p4Problems.Add('translated_name_empty') }
                else {
                    $backObj = (New-Object System.Security.Principal.NTAccount($translated)).Translate([System.Security.Principal.SecurityIdentifier])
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

    # ---------- P5 enabled / P6 not locked: LocalUser + ADSI + CIM ----------
    $adsiProblems = New-Object 'System.Collections.Generic.List[string]'
    $adsi = $null
    try { $adsi = [ADSI]('WinNT://' + [Environment]::MachineName + '/' + $Account + ',user') } catch { [void]$adsiProblems.Add('bind_construct') }
    $adsiDisabled = $null
    $adsiLocked = $null
    $adsiPwdExpired = $null
    if ($null -ne $adsi) {
        try { $adsiDisabled = Get-StrictInt $adsi.AccountDisabled } catch { [void]$adsiProblems.Add('AccountDisabled') }
        try { $adsiLocked = Get-StrictInt $adsi.IsAccountLocked } catch { [void]$adsiProblems.Add('IsAccountLocked') }
        try { $adsiPwdExpired = Get-StrictInt $adsi.PasswordExpired } catch { [void]$adsiProblems.Add('PasswordExpired') }
    } else { [void]$adsiProblems.Add('bind_null') }

    $luEnabled = $null
    if ($null -ne $lu -and $lu.Enabled -is [bool]) { $luEnabled = [bool]$lu.Enabled }
    $cimLockout = $null
    if ($null -ne $cim -and $cim.Lockout -is [bool]) { $cimLockout = [bool]$cim.Lockout }
    Add-Line 'LOCALUSER_ENABLED' ([string]$luEnabled)
    Add-Line 'ADSI_ACCOUNT_DISABLED' ([string]$adsiDisabled)
    Add-Line 'ADSI_LOCKED' ([string]$adsiLocked)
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

    # ---------- P7 / P8: native USER_INFO_4 (single call site, after ABI gate) ----------
    $netRc = $null
    $freeRc = $null
    $buf = [IntPtr]::Zero
    $ui = $null
    try {
        $netRc = [W18Readback.Native]::NetUserGetInfo($null, $Account, 4, [ref]$buf)
        Add-Line 'NETAPI_RC' ([string]$netRc)
        if ($netRc -eq 0 -and $buf -ne [IntPtr]::Zero) {
            $ui = [System.Runtime.InteropServices.Marshal]::PtrToStructure($buf, $tUi)
        } elseif ($netRc -eq 0) {
            Add-Line 'NETAPI_BUFFER' 'null'
        }
    } catch {
        Add-Line 'NETAPI_EXCEPTION' ([string]$_.Exception.GetType().FullName)
        $ui = $null
    } finally {
        if ($buf -ne [IntPtr]::Zero) {
            try { $freeRc = [W18Readback.Native]::NetApiBufferFree($buf) } catch { $freeRc = -1 }
            Add-Line 'NETAPI_FREE_RC' ([string]$freeRc)
        }
    }

    if ($null -eq $ui) {
        Set-Gate 'P7' 'unproven' 'user_info_4_unavailable'
        Set-Gate 'P8' 'unproven' 'user_info_4_unavailable'
        Add-Line 'P8_DETAIL' 'usri4_password_expired=<null> adsi_PasswordExpired=<null> password_ptr_zero=<null> user_sid_matches=<null>'
    } else {
        $flags = Get-StrictInt $ui.usri4_flags
        $flagsHex = '<null>'
        if ($null -ne $flags) { $flagsHex = '0x' + ([int64]$flags).ToString('X8') }
        Add-Line 'USRI4_FLAGS' $flagsHex
        if ($null -eq $flags) { Set-Gate 'P7' 'unproven' 'flags_unreadable' }
        elseif (($flags -band 0x20) -ne 0) { Set-Gate 'P7' 'mismatch' 'UF_PASSWD_NOTREQD_set' }
        else { Set-Gate 'P7' 'pass' 'password_required' }

        $pwdExpired = Get-StrictInt $ui.usri4_password_expired
        $pwdPointerZero = $null
        if ($ui.usri4_password -eq [IntPtr]::Zero) { $pwdPointerZero = $true } else { $pwdPointerZero = $false }
        $nativeSidText = $null
        $nativeSidOk = $false
        if ($ui.usri4_user_sid -ne [IntPtr]::Zero) {
            try {
                $nativeSid = New-Object System.Security.Principal.SecurityIdentifier($ui.usri4_user_sid)
                if ($null -ne $nativeSid) { $nativeSidText = [string]$nativeSid.Value }
            } catch { $nativeSidText = $null }
        }
        if (-not [string]::IsNullOrEmpty($nativeSidText) -and -not [string]::IsNullOrEmpty($luSidText)) {
            if ($nativeSidText -ieq $luSidText) { $nativeSidOk = $true }
        }
        Add-Line 'USRI4_USER_SID' $nativeSidText
        Add-Line 'P8_DETAIL' ('usri4_password_expired=' + [string]$pwdExpired + ' adsi_PasswordExpired=' + [string]$adsiPwdExpired + ' password_ptr_zero=' + [string]$pwdPointerZero + ' user_sid_matches=' + [string]$nativeSidOk)

        if ($null -eq $pwdExpired) { Set-Gate 'P8' 'unproven' 'password_expired_unreadable' }
        elseif ($null -eq $adsiPwdExpired) { Set-Gate 'P8' 'unproven' 'adsi_password_expired_unreadable' }
        elseif ($pwdPointerZero -ne $true) { Set-Gate 'P8' 'unproven' 'password_pointer_non_zero_never_dereferenced' }
        elseif ($nativeSidOk -ne $true) { Set-Gate 'P8' 'unproven' 'user_sid_not_matching_P2' }
        elseif ($pwdExpired -ne 0) { Set-Gate 'P8' 'mismatch' 'usri4_password_expired' }
        elseif ($adsiPwdExpired -ne 0) { Set-Gate 'P8' 'mismatch' 'adsi_password_expired' }
        else { Set-Gate 'P8' 'pass' 'password_not_expired_two_sources' }

        $acctExpires = Get-StrictInt $ui.usri4_acct_expires
        $acctExpiresText = '<null>'
        if ($null -ne $acctExpires) {
            if ($acctExpires -eq -1) { $acctExpiresText = 'never' } else { $acctExpiresText = ([int64]$acctExpires).ToString() }
        }
        Add-Line 'P11_ACCOUNT_EXPIRES' $acctExpiresText

        $dontExpireBit = '<null>'
        if ($null -ne $flags) { if (($flags -band 0x10000) -ne 0) { $dontExpireBit = '1' } else { $dontExpireBit = '0' } }
        $cimPasswordExpires = '<null>'
        if ($null -ne $cim -and $cim.PasswordExpires -is [bool]) { $cimPasswordExpires = [string]$cim.PasswordExpires }
        Add-Line 'P12_POLICY_INFO' ('CIM_PasswordExpires=' + $cimPasswordExpires + ' UF_DONT_EXPIRE_PASSWD=' + $dontExpireBit)
    }

    # ---------- P9 / P10: group sets by SID ----------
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
                if ([string]$m.SID.Value -ieq $luSidText) { $memberOf[$gSidText] = [string]$g.Name }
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

    $p10Problems = New-Object 'System.Collections.Generic.List[string]'
    if ($memberOf.ContainsKey($adminsSid)) { [void]$p10Problems.Add('member_of_administrators') }
    if ($cimGroupsOk -ne $true) { [void]$p10Problems.Add('cim_group_query_failed') }
    elseif (@($cimGroupSids | Where-Object { $_ -ieq $adminsSid }).Count -gt 0) { [void]$p10Problems.Add('cim_member_of_administrators') }
    if ($p10Problems.Count -gt 0) { Set-Gate 'P10' 'mismatch' ($p10Problems -join ',') } else { Set-Gate 'P10' 'pass' 'not_member_of_administrators' }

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

## 3 输出通道与退出码契约（静态预期，非实测）

| 路径 | stdout | stderr | 进程退出码 |
| --- | --- | --- | --- |
| 正常（全部 P 门 `pass`） | 0 字节 | 报告行，末两行 `OVERALL=pass`、`DONE=1` | 0 |
| 门失败（任一 `unproven`/`mismatch`） | 0 字节 | 报告行，含该门与其 `_DETAIL`，`OVERALL=not_pass`、`DONE=1` | 1 |
| 前提失败（宿主/参数/类型/ABI） | 0 字节 | 报告行，`PRECONDITION=FAIL:<原因>`、`OVERALL=premise_failed`、`DONE=0` | 2 |
| 未捕获异常（被顶层接住） | 0 字节 | 报告行，`EXCEPTION_TYPE=` 等三行 | 2 |

调用方式：本正文不再提供"函数返回值"型入口。整份正文只保留一个 `exit`，且该值只用于进程退出码；报告与码不共用任何流。执行票需以子进程方式启动（`powershell.exe -NoProfile -NonInteractive -File <绝对路径> ...`），由 `$LASTEXITCODE` 取得唯一整数，由 `2>` 重定向取得报告字节；不要在已加载 `W18Readback` 类型的宿主里再跑一次（会被 `type_already_loaded_unverifiable` 拒绝，返回 2）。

## 4 关键负例的静态预期

| 负例 | 触发方式 | 预期门/行 | 预期 rc |
| --- | --- | --- | --- |
| 回执缺失 | `-CreationReceipt` 指向不存在路径 | `P13=unproven receipt_missing` | 1 |
| 回执被替换 | 回执 SHA 与 `-ExpectedReceiptSha256` 不等 | `P13=mismatch receipt_sha_mismatch` | 1 |
| 回执字段增删 | JSON 多一个键或少一个键 | `P13=unproven receipt_unexpected_key` / `receipt_missing_key` | 1 |
| 回执来自别的机器 | `MACHINE` 与本机不等 | `P13=mismatch receipt_machine_mismatch` | 1 |
| 读回换了会话 | SessionId 与回执不等 | `P13=mismatch session_id_mismatch` | 1 |
| 读回换了身份 | 当前 SID 与回执 `CREATOR_SID` 不等 | `P13=mismatch creator_sid_not_readback_sid` | 1 |
| 账号不存在 | 未创建即读回 | `P1=mismatch account_absent`，P2–P10 `not_evaluated` | 1 |
| 账号查询报错 | LocalUser 抛非 UserNotFound | `P1=unproven`，P2–P10 `not_evaluated` | 1 |
| 两源 SID 不一致 | LocalUser 与 CIM 的 SID 不同 | `P2=mismatch localuser_cim_sid_differ` | 1 |
| 组不符 | 账号同时属于 `S-1-5-32-544` | `P9=unproven member_of_count_2`、`P10=mismatch` | 1 |
| 成员无 SID | 组内有无法解析 SID 的成员 | `P9=unproven member_without_sid`、`GROUPS_ENUM_COMPLETE=False` | 1 |
| ABI 不符 | 非 x64 或结构布局漂移 | `ABI=fail`、`PRECONDITION=FAIL:abi`，且**未发起** `NetUserGetInfo` | 2 |
| 类型加载失败 | csc 不可用或源码被改 | `LOAD_ERROR_TYPE=`、`PRECONDITION=FAIL:type_load` | 2 |
| 宿主非 5.1/x64 | `PS_MAJOR` 或位数不符 | `PRECONDITION=FAIL:ps_major_not_5` 等 | 2 |
| 返回值形态被破坏 | 函数泄漏多个对象 | `RC_CONTRACT=violation_non_single_int` | 2 |

以上均为按正文控制流推导的静态预期，未执行、未实测。

## 5 读取面 / 写入面 / 不触碰面

- 读取：`Get-LocalUser`（含按名与全量枚举）、`Get-LocalGroup`、`Get-LocalGroupMember -SID`（参数是**组** SID）、`Get-CimInstance Win32_UserAccount`、`Get-CimAssociatedInstance Win32_GroupUser→Win32_Group`、ADSI `WinNT:` 只读属性（`AccountDisabled`、`IsAccountLocked`、`PasswordExpired`）、`netapi32!NetUserGetInfo(level 4)` 与 `NetApiBufferFree`、以及一份由执行票指定的创建回执文件。
- 写入：正文**零写入**。唯一可能的文件活动是 `Add-Type` 的编译过程，属宿主工具链行为，未表征、不得当作"零落盘"保证。
- 不触碰：口令与 SAM、`usri4_password` 指针内容（只比较是否为零，**绝不**解引用）、网络、子进程、服务、注册表写、计划任务、事件日志设置、W 任何根目录。
- 明文约束：`$Account` 先经 `^[A-Za-z][A-Za-z0-9._-]{0,19}$` 校验，随后才进入 CIM 过滤器字符串，故不接受引号与通配符注入。

## 6 账号状态来源与判定口径

| 门 | 判据 | 来源 |
| --- | --- | --- |
| P1 | 存在且两源一致；查询失败与不存在分开 | LocalUser + CIM `Win32_UserAccount`（`LocalAccount=True`） |
| P2 | SID 字符串全等、形态合法、`SIDType=User` | LocalUser.SID、CIM.SID |
| P3 | 账号 SID 前缀等于本机 `-500`/`-501` 前缀；来源必须唯一 | 全量 LocalUser 枚举（不读 SAM） |
| P4 | `MACHINE\name` 全等、SID→名→SID 往返一致 | `SecurityIdentifier.Translate`、`NTAccount` |
| P5 | 启用 | LocalUser.Enabled + ADSI `AccountDisabled==0` |
| P6 | 未锁 | ADSI `IsAccountLocked==0` + CIM `Lockout==False` |
| P7 | 未设"不需口令" | `usri4_flags & 0x20 == 0`（原生，ABI 门之后） |
| P8 | 口令未过期且布局可信 | `usri4_password_expired==0` + ADSI `PasswordExpired==0` + 口令指针为零 + 原生 SID 等于 P2 |
| P9 | 组集合恰为 `{S-1-5-32-545}`，枚举完整且无无 SID 成员 | LocalGroup 逐组按组 SID 列成员 + CIM 关联两组交叉 |
| P10 | 非 `S-1-5-32-544` 成员 | 同上两源 |
| P11 | 仅信息：账号过期时间（`-1` 记为 `never`） | `usri4_acct_expires` |
| P12 | 仅信息：`CIM_PasswordExpires` 与 `UF_DONT_EXPIRE_PASSWD` | CIM + `usri4_flags` |
| P13 | 回执 SHA、机器、账号、创建者 SID、会话号、创建结果全部相符 | 回执 JSON + 当前进程身份/SessionId |

`P9` 与 `P10` 的"不符"口径分开：组集合超出 `Users` 记 `P9=unproven`（集合不等，不能断言是错是缺），落入 `Administrators` 记 `P10=mismatch`（确定性否定）。任一 `unproven`/`mismatch` 都不允许整体 PASS，也不会被自动"修好"。

## 7 静态解析结果

本围栏已用 Windows PowerShell 5.1（`5.1.19041`，`C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe`）的 `[System.Management.Automation.Language.Parser]::ParseInput` 做过一次纯文本解析：只读本 Markdown、在内存中切出围栏正文后解析，**不执行、不加载类型、不写任何文件、不发起原生调用**。结果：**5,733 tokens / 0 errors**。围栏正文 638 行、32,420 B、纯 ASCII（无一个非 ASCII 字节）；整份文件 CR 0、无 BOM、单个围栏块。

该数值只证明语法可解析。它不证明 `Add-Type` 在本机能编译、不证明 ABI 常量与目标机相符、不证明任一门可达，更不证明三路径输出或 rc 契约——那些都仍未实测。

## 8 未证与未授权

- 未执行任何一行；三路径输出、各门取值、rc 0/1/2 全部是静态预期。
- ABI 常量（`192`、十个偏移）按 `lmaccess.h` 的字段序在 x64 自然对齐下推导，须由独立复核在目标机确认；正文以等值门强制，不符即停在 2，不降级继续。
- `Add-Type` 的工具链文件活动、csc 临时目录、编译失败的具体异常类型在不同补丁级别上可能不同，均未表征。
- ADSI 三个属性在个别补丁级别的返回类型（`int` / `bool` / `VARIANT`）未实测；正文以"先存在性、再严格整数解析"兜底，读不出即 `unproven`。
- `Get-LocalGroupMember -SID` 对"成员无 SID"的行为依文档假定为返回成员对象且 `SID` 为空；若实际是抛错，则落入 `ENUM_ERRORS` 并使 `GROUPS_ENUM_COMPLETE=False`，仍然不可 PASS，但登记原因会不同。
- 本文件不创建账号、不替换任何原件、不编译、不部署、不启用日志、不运行探针、不跑 W。是否签发"创建一次、同会话立即读回"执行票，仍待裁定。
