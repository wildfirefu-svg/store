# W-18 w18runner readback body (read-only).
# Delivered under ADJ-20261121-003 as a standalone, SHA-pinned executable text.
# Scope: emit only the fields named in v7 ticket v2 sections 4 and 6.
#   - no account creation, no property write, no password set, no group change
#   - no password value, no hash, no SAM bytes, no usri4_password dereference
#     (that pointer is only compared to zero)
#   - Add-Type compiles the USER_INFO_4 declaration in memory; the C# compiler may
#     leave transient files under %TEMP% (not under any W-18 root)
# Exit codes: 0 = gates P1-P10 all pass; 1 = any gate unproven|mismatch; 2 = script error.

param(
    [string]$CreateMarkerVariable = 'W18_CREATE_SESSION'
)

Set-StrictMode -Version 2.0
$ErrorActionPreference = 'Stop'

$script:ACCOUNT = 'w18runner'
$script:EXPECTED_GROUP_SIDS = @('S-1-5-32-545')
$script:FORBIDDEN_GROUP_SIDS = @('S-1-5-32-544')
$script:UF_PASSWD_NOTREQD = 0x0020
$script:UF_DONT_EXPIRE_PASSWD = 0x00010000
$script:gates = [ordered]@{}
for ($i = 1; $i -le 10; $i++) { $script:gates['P' + $i] = 'unproven' }

function Say([string]$s) { Write-Output $s }

function Set-Gate([string]$id, [string]$verdict, [string]$detail) {
    $script:gates[$id] = $verdict
    Say ('GATE_' + $id + '=' + $verdict)
    if (-not [string]::IsNullOrEmpty($detail)) {
        Say ('GATE_' + $id + '_DETAIL=' + $detail)
    }
}

function AdsiGet([object]$obj, [string]$prop) {
    if ($null -eq $obj) { return [pscustomobject]@{ ok = $false; value = $null } }
    try {
        $v = $obj.psbase.InvokeGet($prop)
        return [pscustomobject]@{ ok = $true; value = $v }
    } catch {
        return [pscustomobject]@{ ok = $false; value = $null }
    }
}

function PtrText([IntPtr]$p) {
    if ($p -eq [IntPtr]::Zero) { return 'null' }
    try { return [System.Runtime.InteropServices.Marshal]::PtrToStringUni($p) }
    catch { return '<unreadable>' }
}

$csharp = @'
using System;
using System.Runtime.InteropServices;

public static class W18Net {
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    public struct USER_INFO_4 {
        public IntPtr usri4_name;
        public IntPtr usri4_password;
        public uint   usri4_password_age;
        public uint   usri4_priv;
        public IntPtr usri4_home_dir;
        public IntPtr usri4_comment;
        public uint   usri4_flags;
        public IntPtr usri4_script_path;
        public uint   usri4_auth_flags;
        public IntPtr usri4_full_name;
        public IntPtr usri4_usr_comment;
        public IntPtr usri4_parms;
        public IntPtr usri4_workstations;
        public uint   usri4_last_logon;
        public uint   usri4_last_logoff;
        public uint   usri4_acct_expires;
        public uint   usri4_max_storage;
        public uint   usri4_units_per_week;
        public IntPtr usri4_logon_hours;
        public uint   usri4_bad_pw_count;
        public uint   usri4_num_logons;
        public IntPtr usri4_logon_server;
        public uint   usri4_country_code;
        public uint   usri4_code_page;
        public IntPtr usri4_user_sid;
        public uint   usri4_primary_group_id;
        public IntPtr usri4_profile;
        public IntPtr usri4_home_dir_drive;
        public uint   usri4_password_expired;
    }

    [DllImport("netapi32.dll", CharSet = CharSet.Unicode)]
    public static extern int NetUserGetInfo(string servername, string username, int level, out IntPtr buf);

    [DllImport("netapi32.dll")]
    public static extern int NetApiBufferFree(IntPtr buf);
}
'@

function Invoke-Readback {
    $acct = $script:ACCOUNT

    Say ('SCRIPT=' + 'w18-readback-20261121.ps1')
    Say ('MODE=read-only')
    Say ('TIME=' + [DateTime]::Now.ToString('yyyy-MM-ddTHH:mm:sszzz'))
    Say ('MACHINE=' + $env:COMPUTERNAME)
    Say ('USER=' + $env:USERNAME)

    $id = [System.Security.Principal.WindowsIdentity]::GetCurrent()
    Say ('READBACK_BY=' + $id.Name)
    $isElevated = (New-Object System.Security.Principal.WindowsPrincipal($id)).IsInRole(
        [System.Security.Principal.WindowsBuiltInRole]::Administrator)
    Say ('ELEVATED=' + [string]$isElevated)

    $marker = [Environment]::GetEnvironmentVariable($CreateMarkerVariable)
    if ([string]::IsNullOrEmpty($marker)) {
        Say 'SAME_SESSION=False'
        Say ('SAME_SESSION_REASON=marker_' + $CreateMarkerVariable + '_absent')
    } else {
        Say 'SAME_SESSION=True'
        Say ('SESSION_MARKER=' + $marker)
    }

    $partOfDomain = $null
    try {
        $cs = Get-CimInstance -ClassName Win32_ComputerSystem -ErrorAction Stop
        $partOfDomain = [bool]$cs.PartOfDomain
    } catch { }
    if ($null -eq $partOfDomain) { Say 'PART_OF_DOMAIN=unknown' } else { Say ('PART_OF_DOMAIN=' + [string]$partOfDomain) }
    Say ('ACCOUNT=' + $acct)

    # ---- P1: account exists and is unique -------------------------------------
    $script:lu = $null
    $script:cimUser = @()
    $luErr = ''
    $cimErr = ''
    try { $script:lu = Get-LocalUser -Name $acct -ErrorAction Stop }
    catch { $luErr = $_.Exception.Message }
    try { $script:cimUser = @(Get-CimInstance -ClassName Win32_UserAccount -Filter ("Name='" + $acct + "' AND LocalAccount=True") -ErrorAction Stop) }
    catch { $cimErr = $_.Exception.Message }

    if ($null -eq $script:lu) {
        Set-Gate 'P1' 'mismatch' ('account_absent lu=' + $luErr + ' cim=' + $cimErr)
        for ($i = 2; $i -le 10; $i++) { Set-Gate ('P' + $i) 'unproven' 'not_evaluated_p1' }
        Say 'GROUPS_ENUM_COMPLETE=False'
        Say 'STOP=account_absent'
        return 1
    }
    if ($script:cimUser.Count -ne 1 -or -not [string]::IsNullOrEmpty($cimErr)) {
        Set-Gate 'P1' 'unproven' ('lu_ok cim_count=' + [string]$script:cimUser.Count + ' cim_err=' + $cimErr)
        for ($i = 2; $i -le 10; $i++) { Set-Gate ('P' + $i) 'unproven' 'not_evaluated_p1' }
        Say 'GROUPS_ENUM_COMPLETE=False'
        Say 'STOP=p1_cim_mismatch'
        return 1
    }
    Set-Gate 'P1' 'pass' ('lu_ok cim_count=' + [string]$script:cimUser.Count)

    $cu = $script:cimUser[0]
    $sid = ''
    if ($null -ne $script:lu.SID) { $sid = $script:lu.SID.Value }
    Say ('SID=' + $sid)

    # ---- P2: SID shape and type ----------------------------------------------
    $sidShape = ($sid -match '^S-1-5-21-\d+-\d+-\d+-\d+$')
    $cimSidType = ($cu.SIDType -eq 1 -and $cu.LocalAccount -eq $true)
    $p2 = 'unproven'
    if ($sidShape -and $cimSidType) { $p2 = 'pass' } elseif ($sid -ne '') { $p2 = 'mismatch' }
    Set-Gate 'P2' $p2 ('shape=' + [string]$sidShape + ' cim_sidtype=' + [string]$cu.SIDType + ' local=' + [string]$cu.LocalAccount)

    # ---- P3: machine binding -------------------------------------------------
    $machinePrefix = ''
    $builtin = @(Get-LocalUser -ErrorAction SilentlyContinue)
    foreach ($suffix in @('-500', '-501')) {
        if ($machinePrefix -ne '') { break }
        foreach ($u in $builtin) {
            if ($null -ne $u.SID -and $u.SID.Value -match ($suffix + '$')) {
                $machinePrefix = $u.SID.Value
                break
            }
        }
    }
    if ($machinePrefix -ne '') {
        $machinePrefix = $machinePrefix.Substring(0, $machinePrefix.LastIndexOf('-'))
    }
    Say ('MACHINE_SID_PREFIX=' + $machinePrefix)
    $acctPrefix = ''
    if ($sid -ne '') { $acctPrefix = $sid.Substring(0, $sid.LastIndexOf('-')) }
    $p3 = 'unproven'
    if ($machinePrefix -eq '' -or $acctPrefix -eq '') { $p3 = 'unproven' }
    elseif ($machinePrefix -eq $acctPrefix) { $p3 = 'pass' }
    else { $p3 = 'mismatch' }
    Set-Gate 'P3' $p3 ('machine=' + $machinePrefix + ' account=' + $acctPrefix)

    # ---- P4: name resolves both ways ----------------------------------------
    $ntA = $false
    $ntB = $false
    try {
        $nt = New-Object System.Security.Principal.NTAccount($env:COMPUTERNAME, $acct)
        $tr = $nt.Translate([System.Security.Principal.SecurityIdentifier])
        if ($tr.Value -eq $sid) { $ntA = $true }
    } catch { }
    try {
        $sidObj = New-Object System.Security.Principal.SecurityIdentifier($sid)
        $ntr = $sidObj.Translate([System.Security.Principal.NTAccount])
        $short = $ntr.Value
        if ($short -match '\\') { $short = $short.Substring($short.LastIndexOf('\') + 1) }
        if ($short -ieq $acct) { $ntB = $true }
    } catch { }
    $p4 = 'unproven'
    if ($ntA -and $ntB) { $p4 = 'pass' } elseif ($ntA -or $ntB) { $p4 = 'mismatch' }
    Set-Gate 'P4' $p4 ('name_to_sid=' + [string]$ntA + ' sid_to_name=' + [string]$ntB)

    # ---- ADSI object (read-only) --------------------------------------------
    $adsi = $null
    try { $adsi = [ADSI]('WinNT://' + $env:COMPUTERNAME + '/' + $acct + ',user') }
    catch { $adsi = $null }
    $adEnabled = AdsiGet $adsi 'AccountDisabled'
    $adLocked = AdsiGet $adsi 'IsAccountLocked'
    $adPwdExpired = AdsiGet $adsi 'PasswordExpired'

    # ---- P5: enabled ---------------------------------------------------------
    $uEnabled = $false
    if ($null -ne $script:lu.Enabled) { $uEnabled = [bool]$script:lu.Enabled }
    $cimDisabledOk = ($cu.Disabled -eq $false)
    $adEnabledOk = ($adEnabled.ok -and ([bool]$adEnabled.value -eq $false))
    $p5 = 'unproven'
    if ($uEnabled -and $cimDisabledOk -and $adEnabledOk) { $p5 = 'pass' }
    elseif ((-not $uEnabled) -or ($cu.Disabled -eq $true)) { $p5 = 'mismatch' }
    Set-Gate 'P5' $p5 ('lu_enabled=' + [string]$uEnabled + ' cim_disabled=' + [string]$cu.Disabled + ' adsi_ok=' + [string]$adEnabled.ok + ' adsi=' + [string]$adEnabled.value)

    # ---- P6: not locked ------------------------------------------------------
    $cimLockedOk = ($cu.Lockout -eq $false)
    $adLockedOk = ($adLocked.ok -and ([bool]$adLocked.value -eq $false))
    $p6 = 'unproven'
    if ($cimLockedOk -and $adLockedOk) { $p6 = 'pass' }
    elseif (($cu.Lockout -eq $true) -or ($adLocked.ok -and [bool]$adLocked.value)) { $p6 = 'mismatch' }
    Set-Gate 'P6' $p6 ('cim_lockout=' + [string]$cu.Lockout + ' adsi_ok=' + [string]$adLocked.ok + ' adsi=' + [string]$adLocked.value)

    # ---- USER_INFO_4 read (level 4) -----------------------------------------
    $ui = $null
    $netRc = $null
    $layoutOk = $false
    $layoutWhy = 'not_evaluated'
    $buf = [IntPtr]::Zero
    try {
        $netRc = [W18Net]::NetUserGetInfo($null, $acct, 4, [ref]$buf)
    } catch {
        $netRc = -1
        $layoutWhy = 'pinvoke_exception'
    }
    Say ('NETUSERGETINFO_RC=' + [string]$netRc)
    if ($null -ne $netRc -and $netRc -eq 0 -and $buf -ne [IntPtr]::Zero) {
        try {
            $ui = [System.Runtime.InteropServices.Marshal]::PtrToStructure($buf, [type][W18Net.USER_INFO_4])
            $type = [type][W18Net.USER_INFO_4]
            Say ('USER_INFO_4_SIZE=' + [string][System.Runtime.InteropServices.Marshal]::SizeOf($type))
            foreach ($f in @('usri4_name', 'usri4_password', 'usri4_user_sid', 'usri4_primary_group_id', 'usri4_profile', 'usri4_home_dir_drive', 'usri4_password_expired')) {
                Say ('USER_INFO_4_OFFSET_' + $f + '=' + [string][System.Runtime.InteropServices.Marshal]::OffsetOf($type, $f))
            }
            $layoutNotes = New-Object System.Collections.Generic.List[string]
            $nameText = PtrText $ui.usri4_name
            if ($nameText -ine $acct) { $layoutNotes.Add('name_slot=' + $nameText) }
            if ($ui.usri4_password -ne [IntPtr]::Zero) { $layoutNotes.Add('password_ptr_not_null') }
            $sidFromStruct = ''
            if ($ui.usri4_user_sid -eq [IntPtr]::Zero) {
                $layoutNotes.Add('user_sid_null')
            } else {
                try { $sidFromStruct = (New-Object System.Security.Principal.SecurityIdentifier($ui.usri4_user_sid)).Value }
                catch { $layoutNotes.Add('user_sid_unparsable') }
                if ($sidFromStruct -ne '' -and $sidFromStruct -ne $sid) { $layoutNotes.Add('user_sid_differs') }
            }
            foreach ($pf in @('usri4_profile', 'usri4_home_dir_drive')) {
                $pv = $ui.$pf
                if ($pv -ne [IntPtr]::Zero) {
                    $pt = PtrText $pv
                    if ($pt -eq '<unreadable>' -or $pt.Length -gt 1024 -or $pt -match '[\x00-\x08\x0B\x0C\x0E-\x1F]') {
                        $layoutNotes.Add($pf + '_unreadable')
                    }
                }
            }
            if ($ui.usri4_priv -ne 1) { $layoutNotes.Add('priv=' + [string]$ui.usri4_priv) }
            if ($ui.usri4_units_per_week -ne 168) { $layoutNotes.Add('units_per_week=' + [string]$ui.usri4_units_per_week) }
            if ($layoutNotes.Count -eq 0) {
                $layoutOk = $true
                $layoutWhy = 'ok'
            } else {
                $layoutOk = $false
                $layoutWhy = ($layoutNotes -join ',')
            }
        } catch {
            $ui = $null
            $layoutOk = $false
            $layoutWhy = 'structure_read_exception'
        } finally {
            [void][W18Net]::NetApiBufferFree($buf)
        }
    } elseif ($netRc -ne 0) {
        $layoutWhy = 'netusergetinfo_rc_' + [string]$netRc
    }
    Say ('PWD_LAYOUT_VERIFIED=' + [string]$layoutOk)
    Say ('PWD_LAYOUT_DETAIL=' + $layoutWhy)

    # ---- P7: password required ----------------------------------------------
    $luPwdReq = ($null -ne $script:lu.PasswordRequired -and [bool]$script:lu.PasswordRequired)
    $cimPwdReq = ($cu.PasswordRequired -eq $true)
    $flagsNotReq = $null
    if ($null -ne $ui) { $flagsNotReq = (([uint32]$ui.usri4_flags -band [uint32]$script:UF_PASSWD_NOTREQD) -eq 0) }
    $p7 = 'unproven'
    if ($luPwdReq -and $cimPwdReq -and $flagsNotReq -eq $true) { $p7 = 'pass' }
    elseif ((-not $luPwdReq) -or ($cu.PasswordRequired -eq $false) -or $flagsNotReq -eq $false) { $p7 = 'mismatch' }
    Set-Gate 'P7' $p7 ('lu_pwd_required=' + [string]$luPwdReq + ' cim_pwd_required=' + [string]$cu.PasswordRequired + ' uf_passwd_notreqd_clear=' + [string]$flagsNotReq)

    # ---- P8: no forced password change at next logon ------------------------
    $u4Expired = $null
    if ($null -ne $ui) { $u4Expired = [uint32]$ui.usri4_password_expired }
    $adExpiredInt = $null
    if ($adPwdExpired.ok) { $adExpiredInt = [int]$adPwdExpired.value }
    $u4Text = 'null'
    if ($null -ne $u4Expired) { $u4Text = [string]$u4Expired }
    $adText = 'null'
    if ($null -ne $adExpiredInt) { $adText = [string]$adExpiredInt }
    Say ('P8_DETAIL=usri4_password_expired=' + $u4Text + ' adsi_PasswordExpired=' + $adText)
    $p8 = 'unproven'
    if ($null -ne $u4Expired -and $null -ne $adExpiredInt -and $layoutOk) {
        if (($u4Expired -eq 0) -and ($adExpiredInt -eq 0)) { $p8 = 'pass' }
        else { $p8 = 'mismatch' }
    }
    Set-Gate 'P8' $p8 ('usri4=' + $u4Text + ' adsi=' + $adText + ' layout=' + [string]$layoutOk)

    # ---- P9: group set is exactly Users (SID based, both sources) -----------
    $enumErrors = New-Object System.Collections.Generic.List[string]
    $noSid = New-Object System.Collections.Generic.List[string]
    $groups = New-Object System.Collections.Generic.List[string]
    $groupNames = New-Object System.Collections.Generic.List[string]
    $allGroups = @()
    try { $allGroups = @(Get-LocalGroup -ErrorAction Stop) }
    catch { $enumErrors.Add('Get-LocalGroup|' + $_.Exception.Message) }

    foreach ($g in $allGroups) {
        $gsid = ''
        if ($null -ne $g.SID) { $gsid = $g.SID.Value }
        if ($gsid -eq '') { $enumErrors.Add($g.Name + '|<group_without_sid>'); continue }
        $members = @()
        try { $members = @(Get-LocalGroupMember -SID $g.SID -ErrorAction Stop) }
        catch {
            $enumErrors.Add($g.Name + '|' + $gsid + '|' + $_.Exception.Message)
            continue
        }
        foreach ($m in $members) {
            $msid = ''
            if ($null -ne $m.SID) { $msid = $m.SID.Value }
            if ($msid -eq '') {
                $noSid.Add($g.Name + '|' + $gsid + '|<member_without_sid>')
                continue
            }
            if ($msid -eq $sid) {
                if (-not $groups.Contains($gsid)) { $groups.Add($gsid) }
                $groupNames.Add($g.Name + '|' + $gsid)
            }
        }
    }

    $cimGroups = @()
    $cimEnumErr = ''
    try {
        $cimGroups = @(Get-CimAssociatedInstance -InputObject $cu -Association Win32_GroupUser -ResultClassName Win32_Group -ErrorAction Stop)
    } catch { $cimEnumErr = $_.Exception.Message }

    $cimSids = New-Object System.Collections.Generic.List[string]
    foreach ($cg in $cimGroups) {
        if ($null -ne $cg.SID -and -not [string]::IsNullOrEmpty($cg.SID)) {
            if (-not $cimSids.Contains($cg.SID)) { $cimSids.Add($cg.SID) }
        } else {
            $noSid.Add('cim_group_without_sid|' + [string]$cg.Name)
        }
    }

    $groupsSorted = @($groups | Sort-Object -Unique)
    $cimSidsSorted = @($cimSids | Sort-Object -Unique)
    $enumComplete = ($enumErrors.Count -eq 0) -and ($noSid.Count -eq 0) -and ([string]::IsNullOrEmpty($cimEnumErr))
    Say ('GROUPS_ENUM_COMPLETE=' + [string]$enumComplete)
    Say ('GROUPS_SIDS=' + ($groupsSorted -join ','))
    Say ('GROUPS_NAMES=' + (@($groupNames | Sort-Object -Unique) -join ','))
    Say ('CIM_GROUPS_SIDS=' + ($cimSidsSorted -join ','))
    if ($enumErrors.Count -gt 0) { Say ('ENUM_ERRORS=' + ($enumErrors -join ';')) } else { Say 'ENUM_ERRORS=' }
    if ($noSid.Count -gt 0) { Say ('MEMBER_NO_SID=' + ($noSid -join ';')) }

    $sameSet = ((($groupsSorted -join ',') -eq ($cimSidsSorted -join ',')))
    $p9 = 'unproven'
    if (-not $enumComplete) {
        $p9 = 'unproven'
    } elseif (-not $sameSet) {
        $p9 = 'unproven'
    } elseif ((($groupsSorted -join ',') -eq ($script:EXPECTED_GROUP_SIDS -join ','))) {
        $p9 = 'pass'
    } else {
        $p9 = 'mismatch'
    }
    Set-Gate 'P9' $p9 ('complete=' + [string]$enumComplete + ' same_set=' + [string]$sameSet + ' groups=' + ($groupsSorted -join ','))
    if ($cimEnumErr -ne '') { Say ('CIM_ENUM_ERROR=' + $cimEnumErr) }

    # ---- P10: not an administrator ------------------------------------------
    $adminSids = New-Object System.Collections.Generic.List[string]
    $adminNoSid = 0
    $adminErr = ''
    try {
        $adminObj = Get-LocalGroup -SID (New-Object System.Security.Principal.SecurityIdentifier('S-1-5-32-544')) -ErrorAction Stop
        $adminMembers = @(Get-LocalGroupMember -SID $adminObj.SID -ErrorAction Stop)
        foreach ($am in $adminMembers) {
            if ($null -eq $am.SID -or [string]::IsNullOrEmpty($am.SID.Value)) { $adminNoSid++ ; continue }
            if (-not $adminSids.Contains($am.SID.Value)) { $adminSids.Add($am.SID.Value) }
        }
    } catch { $adminErr = $_.Exception.Message }
    $p10 = 'unproven'
    if ($adminErr -ne '' -or $adminNoSid -gt 0) { $p10 = 'unproven' }
    elseif ($adminSids.Contains($sid)) { $p10 = 'mismatch' }
    else { $p10 = 'pass' }
    Set-Gate 'P10' $p10 ('admin_members=' + [string]$adminSids.Count + ' no_sid=' + [string]$adminNoSid + ' err=' + $adminErr)

    # ---- P11 / P12: informational only -------------------------------------
    $acctExpires = 'null'
    if ($null -ne $script:lu.AccountExpires) { $acctExpires = [string]$script:lu.AccountExpires }
    Say ('P11_ACCOUNT_EXPIRES=' + $acctExpires)

    $pwExpires = 'null'
    if ($null -ne $script:lu.PasswordExpires) { $pwExpires = [string]$script:lu.PasswordExpires }
    $cimPwExpires = 'null'
    if ($null -ne $cu.PasswordExpires) { $cimPwExpires = [string]$cu.PasswordExpires }
    $dontExpire = 'null'
    if ($null -ne $ui) { $dontExpire = [string]((([uint32]$ui.usri4_flags -band [uint32]$script:UF_DONT_EXPIRE_PASSWD) -ne 0)) }
    Say ('P12_POLICY_INFO=PasswordExpires=' + $pwExpires + ' CIM_PasswordExpires=' + $cimPwExpires + ' UF_DONT_EXPIRE_PASSWD=' + $dontExpire)

    # ---- verdict ------------------------------------------------------------
    $bad = @()
    foreach ($k in $script:gates.Keys) {
        if ($script:gates[$k] -ne 'pass') { $bad += ($k + '=' + $script:gates[$k]) }
    }
    Say ('GATES_SUMMARY=' + (($script:gates.Keys | ForEach-Object { $_ + '=' + $script:gates[$_] }) -join ' '))
    if ($bad.Count -eq 0) {
        Say 'RESULT=pass'
        return 0
    }
    Say ('RESULT=stop ' + ($bad -join ' '))
    return 1
}

$code = 2
try {
    $code = Invoke-Readback
} catch {
    Say ('SCRIPT_ERROR=' + $_.Exception.Message)
    Say ('SCRIPT_ERROR_TYPE=' + $_.Exception.GetType().FullName)
    $code = 2
}
exit $code
