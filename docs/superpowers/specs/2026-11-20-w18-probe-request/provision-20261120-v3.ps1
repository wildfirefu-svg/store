# W-18 launcher-area provisioning, revision 3 -- OWNER-RUN ONLY.
# The Harness must not execute this file. Static text for review only.
#
# Revision 3 answers ADJ-20261120-004 (deployment and positive-control bullets):
#   * Add-Type now runs AFTER the elevation, account and path gates, not before them.
#   * W18-Sentinel and W18-Evidence get an explicit Low integrity label that is read
#     back; the launcher area, the marker and the parent keep no Low-writable surface.
#   * the DACL is verified as an EXACT three-ACE set: identity, type, rights mask,
#     inheritance flags, propagation flags and "not inherited", compared numerically.
#     Counting allow ACEs and testing masks by containment is gone.
#   * the marker is created exclusively (CreateNew, no overwrite) and its bytes are
#     read back from the file itself.
#   * a single fixed exclusive evidence file; no caller-supplied path, no directory
#     creation for evidence, no overwrite of an existing evidence file.
#   * PROVISION_OK is printed only after every check passed.
#
# Failure leaves everything exactly as it is. This script has NO rollback and never
# deletes anything it created; revision 2's summary claim of automatic rollback was
# wrong and is withdrawn. On failure the owner inspects the partial state and decides.
#
# Integrity label sequencing, stated plainly and not as atomicity: each directory is
# created with its final DACL inside the create call; the Low label is then applied to
# the two scratch directories by a separate call and read back. There is therefore a
# short window in which the directory exists with the correct DACL but without the
# label. It is not claimed to be atomic. A read-back mismatch stops the script (81).
#
# Usage (OWNER, own elevated shell):
#   powershell.exe -NoProfile -NonInteractive -File <this file> -RunnerAccount '<MACHINE>\w18runner'
#
# Exit codes:
#   70 not elevated / not an administrator token
#   71 a target path already exists, or C:\ProgramData missing
#   72 runner account unresolvable
#   73 runner is SYSTEM, is Administrators, or is a member of Administrators
#   74 CreateDirectoryW failed (Win32 code in the message)
#   75 read-back mismatch: owner, DACL, ACE set, reparse, child set, integrity label
#   76 a directory that must be empty is not empty
#   77 owner read-back mismatch (kept distinct for diagnosis)
#   78 evidence file could not be written exclusively
#   79 unexpected child set in the parent directory
#   80 SeSecurityPrivilege could not be enabled for this process
#   81 integrity label missing or not Low on a scratch directory
#   82 marker bytes read back do not match what was written
#   83 marker creation failed because the file already exists

param(
  [Parameter(Mandatory=$true)][string]$RunnerAccount
)

$ErrorActionPreference = 'Stop'

$parent   = 'C:\ProgramData\XuanJiZi'
$launch   = 'C:\ProgramData\XuanJiZi\W18-Launcher'
$sentinel = 'C:\ProgramData\XuanJiZi\W18-Sentinel'
$evidenceDir = 'C:\ProgramData\XuanJiZi\W18-Evidence'
$evidenceFile = 'C:\ProgramData\XuanJiZi\W18-Evidence\provision-20261120-r3.evidence.json'
$markerPath = 'C:\ProgramData\XuanJiZi\W18-Launcher\probe-marker.txt'

$markerBytes = [byte[]](0x77,0x31,0x38,0x2D,0x6D,0x61,0x72,0x6B,0x65,0x72,0x2D,0x72,0x33,0x0A)

$adminSid  = 'S-1-5-32-544'
$systemSid = 'S-1-5-18'
$lowLabel  = 'S-1-16-4096'

$READ_EXEC = 0x1200A9   # ReadAndExecute | ReadAttributes | Synchronize
$MODIFY    = 0x1301BF   # Modify | Synchronize
$FULL      = 0x1F01FF   # FullControl

function Fail([int]$code, [string]$why) {
  Write-Output ('PROVISION_FAIL=' + $why)
  Write-Output ('PROVISION_EXIT=' + $code)
  exit $code
}

# --- 0. gates first: elevation, account, paths. No Add-Type before this. ------
$id = [System.Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object System.Security.Principal.WindowsPrincipal($id)
if (-not $principal.IsInRole([System.Security.Principal.WindowsBuiltInRole]::Administrator)) { Fail 70 'not_elevated' }
Write-Output ('PROVISION_CTX=' + $id.Name + '|' + $id.User.Value)

$sid = $null
try { $sid = (New-Object System.Security.Principal.NTAccount($RunnerAccount)).Translate([System.Security.Principal.SecurityIdentifier]).Value }
catch { Fail 72 ('runner_unresolvable:' + $RunnerAccount) }
if ($sid -eq $adminSid -or $sid -eq $systemSid) { Fail 73 'runner_is_builtin_admin_or_system' }
if ($sid -eq $id.User.Value) { Fail 73 'runner_is_the_deployer' }
$adminGroup = Get-LocalGroup -SID $adminSid
foreach ($m in @(Get-LocalGroupMember -Group $adminGroup -ErrorAction Stop)) {
  if ($m.SID.Value -eq $sid) { Fail 73 ('runner_in_administrators:' + $RunnerAccount) }
}
Write-Output ('PROVISION_RUNNER=' + $RunnerAccount + '|' + $sid)

if (-not (Test-Path -LiteralPath 'C:\ProgramData' -PathType Container)) { Fail 71 'programdata_missing' }
foreach ($p in @($parent, $launch, $sentinel, $evidenceDir)) {
  if (Test-Path -LiteralPath $p) { Fail 71 ('target_exists:' + $p) }
}
if (Test-Path -LiteralPath $evidenceFile) { Fail 71 ('evidence_exists:' + $evidenceFile) }
foreach ($p in @('C:\ProgramData')) {
  $it = Get-Item -LiteralPath $p -Force
  if (($it.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) { Fail 75 ('reparse:' + $p) }
}

# --- 1. interop, loaded only after the gates --------------------------------
Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
using System.Text;

public static class W18Sec {
    [StructLayout(LayoutKind.Sequential)]
    public struct SECURITY_ATTRIBUTES {
        public int nLength;
        public IntPtr lpSecurityDescriptor;
        public bool bInheritHandle;
    }
    [StructLayout(LayoutKind.Sequential)]
    public struct LUID { public uint Low; public int High; }
    [StructLayout(LayoutKind.Sequential)]
    public struct LUID_AND_ATTRIBUTES { public LUID Luid; public uint Attributes; }
    [StructLayout(LayoutKind.Sequential)]
    public struct TOKEN_PRIVILEGES { public uint Count; public LUID_AND_ATTRIBUTES Privilege; }

    [DllImport("advapi32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool ConvertStringSecurityDescriptorToSecurityDescriptorW(string sddl, uint rev, out IntPtr sd, out uint size);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool CreateDirectoryW(string path, ref SECURITY_ATTRIBUTES sa);
    [DllImport("kernel32.dll")] static extern IntPtr LocalFree(IntPtr h);
    [DllImport("advapi32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern uint SetNamedSecurityInfoW(string name, int objType, uint info, IntPtr owner, IntPtr group, IntPtr dacl, IntPtr sacl);
    [DllImport("advapi32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern uint GetNamedSecurityInfoW(string name, int objType, uint info, out IntPtr owner, out IntPtr group, out IntPtr dacl, out IntPtr sacl, out IntPtr sd);
    [DllImport("advapi32.dll", SetLastError = true)]
    static extern bool GetSecurityDescriptorSacl(IntPtr sd, out bool present, out IntPtr sacl, out bool def);
    [DllImport("advapi32.dll", SetLastError = true)]
    static extern bool GetAclInformation(IntPtr acl, out ACL_SIZE_INFORMATION info, uint len, uint cls);
    [DllImport("advapi32.dll", SetLastError = true)]
    static extern bool GetAce(IntPtr acl, uint index, out IntPtr ace);
    [DllImport("advapi32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool ConvertSidToStringSidW(IntPtr sid, out IntPtr str);
    [DllImport("advapi32.dll", SetLastError = true)]
    static extern bool OpenProcessToken(IntPtr proc, uint acc, out IntPtr tok);
    [DllImport("advapi32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    static extern bool LookupPrivilegeValueW(string host, string name, out LUID luid);
    [DllImport("advapi32.dll", SetLastError = true)]
    static extern bool AdjustTokenPrivileges(IntPtr tok, bool disableAll, ref TOKEN_PRIVILEGES newState, uint bufLen, IntPtr prev, IntPtr retLen);
    [DllImport("kernel32.dll")] static extern IntPtr GetCurrentProcess();

    [StructLayout(LayoutKind.Sequential)]
    public struct ACL_SIZE_INFORMATION { public uint AceCount; public uint AclBytesInUse; public uint AclBytesFree; }

    const int SE_FILE_OBJECT = 1;
    const uint LABEL_SECURITY_INFORMATION = 0x00000010;
    const uint SACL_SECURITY_INFORMATION  = 0x00000008;
    const uint TOKEN_QUERY = 0x0008;
    const uint TOKEN_ADJUST_PRIVILEGES = 0x0020;
    const uint SE_PRIVILEGE_ENABLED = 0x00000002;
    const byte SYSTEM_MANDATORY_LABEL_ACE_TYPE = 0x11;

    public static int Enable(string privilege) {
        IntPtr tok;
        if (!OpenProcessToken(GetCurrentProcess(), TOKEN_QUERY | TOKEN_ADJUST_PRIVILEGES, out tok)) return Marshal.GetLastWin32Error();
        LUID luid;
        if (!LookupPrivilegeValueW(null, privilege, out luid)) return Marshal.GetLastWin32Error();
        TOKEN_PRIVILEGES tp = new TOKEN_PRIVILEGES();
        tp.Count = 1; tp.Privilege.Luid = luid; tp.Privilege.Attributes = SE_PRIVILEGE_ENABLED;
        if (!AdjustTokenPrivileges(tok, false, ref tp, 0, IntPtr.Zero, IntPtr.Zero)) return Marshal.GetLastWin32Error();
        int err = Marshal.GetLastWin32Error();
        return (err == 1300) ? 1300 : 0;
    }

    public static int Create(string path, string sddl) {
        IntPtr sd; uint size;
        if (!ConvertStringSecurityDescriptorToSecurityDescriptorW(sddl, 1, out sd, out size)) return Marshal.GetLastWin32Error();
        try {
            SECURITY_ATTRIBUTES sa = new SECURITY_ATTRIBUTES();
            sa.nLength = Marshal.SizeOf(typeof(SECURITY_ATTRIBUTES));
            sa.lpSecurityDescriptor = sd;
            sa.bInheritHandle = false;
            if (!CreateDirectoryW(path, ref sa)) return Marshal.GetLastWin32Error();
            return 0;
        } finally { LocalFree(sd); }
    }

    public static int SetLowLabel(string path) {
        IntPtr sd; uint size;
        if (!ConvertStringSecurityDescriptorToSecurityDescriptorW("S:(ML;OICI;NW;;;LW)", 1, out sd, out size)) return Marshal.GetLastWin32Error();
        try {
            bool present; IntPtr sacl; bool def;
            if (!GetSecurityDescriptorSacl(sd, out present, out sacl, out def)) return Marshal.GetLastWin32Error();
            if (!present) return 87;
            return (int)SetNamedSecurityInfoW(path, SE_FILE_OBJECT, LABEL_SECURITY_INFORMATION, IntPtr.Zero, IntPtr.Zero, IntPtr.Zero, sacl);
        } finally { LocalFree(sd); }
    }

    // First mandatory-label ACE SID as a string, or "" when the SACL has none,
    // or "ERR:<win32>" when the SACL cannot be read.
    public static string GetLabel(string path) {
        IntPtr owner, group, dacl, sacl, sd;
        uint rc = GetNamedSecurityInfoW(path, SE_FILE_OBJECT, SACL_SECURITY_INFORMATION, out owner, out group, out dacl, out sacl, out sd);
        if (rc != 0) return "ERR:" + rc;
        try {
            if (sacl == IntPtr.Zero) return "";
            ACL_SIZE_INFORMATION info;
            if (!GetAclInformation(sacl, out info, (uint)Marshal.SizeOf(typeof(ACL_SIZE_INFORMATION)), 2)) return "ERR:" + Marshal.GetLastWin32Error();
            for (uint i = 0; i < info.AceCount; i++) {
                IntPtr ace;
                if (!GetAce(sacl, i, out ace)) return "ERR:" + Marshal.GetLastWin32Error();
                byte type = Marshal.ReadByte(ace, 0);
                if (type != SYSTEM_MANDATORY_LABEL_ACE_TYPE) continue;
                IntPtr sidPtr = new IntPtr(ace.ToInt64() + 8);
                IntPtr str;
                if (!ConvertSidToStringSidW(sidPtr, out str)) return "ERR:" + Marshal.GetLastWin32Error();
                try { return Marshal.PtrToStringUni(str); } finally { LocalFree(str); }
            }
            return "";
        } finally { LocalFree(sd); }
    }
}
'@

$privRc = [W18Sec]::Enable('SeSecurityPrivilege')
if ($privRc -ne 0) { Fail 80 ('security_privilege:' + $privRc) }
Write-Output 'PROVISION_PRIV=SeSecurityPrivilege=ON'

# --- 2. creation with the final DACL inside the create call ------------------
# O:BAG:BAD:P = owner BUILTIN\Administrators, group BUILTIN\Administrators,
# protected DACL, exactly three allow ACEs, nothing inherited.
function New-ClosedDirectory([string]$path, [string]$runnerSid, [int]$rights) {
  $hex = ('0x{0:X}' -f $rights)
  $sddl = 'O:BAG:BAD:P(A;OICI;FA;;;' + $systemSid + ')(A;OICI;FA;;;' + $adminSid + ')(A;OICI;' + $hex + ';;;' + $runnerSid + ')'
  $rc = [W18Sec]::Create($path, $sddl)
  if ($rc -ne 0) { Fail 74 ('create_failed:' + $path + ':win32=' + $rc) }
  Write-Output ('PROVISION_CREATED=' + $path + '|' + $hex)
}

New-ClosedDirectory $parent   $sid $READ_EXEC
New-ClosedDirectory $launch   $sid $READ_EXEC
New-ClosedDirectory $sentinel $sid $MODIFY
New-ClosedDirectory $evidenceDir $sid $MODIFY

# --- 3. Low integrity labels on the two scratch directories ------------------
foreach ($p in @($sentinel, $evidenceDir)) {
  $rc = [W18Sec]::SetLowLabel($p)
  if ($rc -ne 0) { Fail 81 ('set_label_failed:' + $p + ':win32=' + $rc) }
  $label = [W18Sec]::GetLabel($p)
  if ($label -ne $lowLabel) { Fail 81 ('label_readback:' + $p + ':' + $label) }
  Write-Output ('PROVISION_LABEL=' + $p + '|' + $label)
}
foreach ($p in @($parent, $launch)) {
  $label = [W18Sec]::GetLabel($p)
  if ($label -eq $lowLabel) { Fail 81 ('unexpected_low_label:' + $p) }
  Write-Output ('PROVISION_LABEL=' + $p + '|none')
}

# --- 4. marker, exclusive create and read-back from the file ----------------
try {
  $fs = [System.IO.File]::Open($markerPath, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
  try { $fs.Write($markerBytes, 0, $markerBytes.Length); $fs.Flush() } finally { $fs.Dispose() }
} catch {
  if ($_.Exception -is [System.IO.IOException] -and (Test-Path -LiteralPath $markerPath)) { Fail 83 ('marker_exists:' + $markerPath) }
  Fail 74 ('marker_write_failed:' + $_.Exception.Message)
}
$markerBack = [System.IO.File]::ReadAllBytes($markerPath)
if ($markerBack.Length -ne $markerBytes.Length) { Fail 82 ('marker_len:' + $markerBack.Length) }
for ($i = 0; $i -lt $markerBytes.Length; $i++) {
  if ($markerBack[$i] -ne $markerBytes[$i]) { Fail 82 ('marker_byte:' + $i) }
}
$markerSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $markerPath).Hash
Write-Output ('PROVISION_MARKER=' + $markerPath + '|' + $markerBytes.Length + '|' + $markerSha)

# --- 5. exact read-back -----------------------------------------------------
function Get-ExactAces([string]$path) {
  $acl = Get-Acl -LiteralPath $path
  if (-not $acl.AreAccessRulesProtected) { return @{ error = 'inheritance_not_disabled' } }
  $rules = @($acl.Access)
  $deny = @($rules | Where-Object { $_.AccessControlType -ne 'Allow' })
  if ($deny.Count -gt 0) { return @{ error = ('deny_ace:' + $deny.Count) } }
  $inherited = @($rules | Where-Object { $_.IsInherited })
  if ($inherited.Count -gt 0) { return @{ error = ('inherited_ace:' + $inherited.Count) } }
  if ($rules.Count -ne 3) { return @{ error = ('ace_count:' + $rules.Count) } }
  $rows = @()
  foreach ($r in $rules) {
    $s = $null
    try { $s = $r.IdentityReference.Translate([System.Security.Principal.SecurityIdentifier]).Value } catch { $s = $r.IdentityReference.Value }
    $rows += [ordered]@{
      sid = $s
      type = [string]$r.AccessControlType
      rights = [int]$r.FileSystemRights
      inheritance = [string]$r.InheritanceFlags
      propagation = [string]$r.PropagationFlags
      inherited = $r.IsInherited
    }
  }
  return @{ error = $null; rows = $rows }
}

function Test-ExactSet([string]$path, [string]$runnerSid, [int]$runnerRights) {
  $got = Get-ExactAces $path
  if ($null -ne $got.error) { return $got.error }
  $expect = @(
    @{ sid = $systemSid; rights = $FULL; inh = 'ContainerInherit, ObjectInherit'; prop = 'None' },
    @{ sid = $adminSid;  rights = $FULL; inh = 'ContainerInherit, ObjectInherit'; prop = 'None' },
    @{ sid = $runnerSid; rights = $runnerRights; inh = 'ContainerInherit, ObjectInherit'; prop = 'None' }
  )
  foreach ($e in $expect) {
    $hits = @($got.rows | Where-Object {
      $_.sid -eq $e.sid -and $_.type -eq 'Allow' -and $_.rights -eq $e.rights -and
      $_.inheritance -eq $e.inh -and $_.propagation -eq $e.prop -and $_.inherited -eq $false
    })
    if ($hits.Count -ne 1) { return ('ace_not_exact:' + $e.sid + ':' + $hits.Count) }
  }
  $sids = @($got.rows | ForEach-Object { $_.sid } | Sort-Object)
  $want = @($systemSid, $adminSid, $runnerSid) | Sort-Object
  if (($sids -join '|') -cne ($want -join '|')) { return ('ace_sid_set:' + ($sids -join ',')) }
  return 'ok'
}

$dirRecords = @()
$evidence = [ordered]@{
  revision = 3
  runner = $RunnerAccount
  runner_sid = $sid
  marker = [ordered]@{ path = $markerPath; bytes = $markerBytes.Length; sha256 = $markerSha }
  dirs = @()
}

$targets = @(
  @{ path = $parent;      rights = $READ_EXEC; expect = @('W18-Launcher','W18-Sentinel','W18-Evidence'); label = 'none' },
  @{ path = $launch;      rights = $READ_EXEC; expect = @('probe-marker.txt'); label = 'none' },
  @{ path = $sentinel;    rights = $MODIFY;    expect = @(); label = $lowLabel },
  @{ path = $evidenceDir; rights = $MODIFY;    expect = @(); label = $lowLabel }
)

foreach ($t in $targets) {
  $p = $t.path
  $owner = $null
  try { $owner = (Get-Acl -LiteralPath $p).GetOwner([System.Security.Principal.SecurityIdentifier]).Value } catch { $owner = 'ERR' }
  if ($owner -ne $adminSid) { Fail 77 ('owner_unexpected:' + $p + ':' + $owner) }
  $verdict = Test-ExactSet $p $sid $t.rights
  if ($verdict -ne 'ok') { Fail 75 ('acl:' + $p + ':' + $verdict) }
  $label = [W18Sec]::GetLabel($p)
  if ($t.label -eq 'none') { if ($label -eq $lowLabel) { Fail 75 ('low_label_on:' + $p) } }
  else { if ($label -ne $t.label) { Fail 75 ('label:' + $p + ':' + $label) } }
  $it = Get-Item -LiteralPath $p -Force
  if (($it.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) { Fail 75 ('reparse:' + $p) }
  $children = @(Get-ChildItem -LiteralPath $p -Force | ForEach-Object { $_.Name } | Sort-Object)
  if ($t.expect.Count -eq 0) {
    if ($children.Count -ne 0) { Fail 76 ('not_empty:' + $p + ':' + ($children -join ',')) }
  } else {
    $want = @($t.expect | Sort-Object)
    if (($children -join '|') -cne ($want -join '|')) {
      if ($p -eq $parent) { Fail 79 ('unexpected_children:' + ($children -join ',')) }
      Fail 75 ('child_set:' + $p + ':' + ($children -join ','))
    }
  }
  $acl = Get-Acl -LiteralPath $p
  $dirRecords += [ordered]@{
    path = $p
    owner = $owner
    sddl = $acl.Sddl
    inheritance_protected = $acl.AreAccessRulesProtected
    integrity_label = $label
    aces = @($acl.Access | ForEach-Object {
      $s = $null
      try { $s = $_.IdentityReference.Translate([System.Security.Principal.SecurityIdentifier]).Value } catch { $s = $_.IdentityReference.Value }
      $s + ':' + [string]$_.AccessControlType + ':' + [int]$_.FileSystemRights + ':' + [string]$_.InheritanceFlags + ':' + [string]$_.PropagationFlags
    })
    children = @($children)
  }
  Write-Output ('PROVISION_DIR_OK=' + $p)
}
$evidence.dirs = @($dirRecords)

# --- 6. single fixed exclusive evidence file --------------------------------
$json = ($evidence | ConvertTo-Json -Depth 6)
$jsonBytes = [System.Text.Encoding]::UTF8.GetBytes($json)
try {
  $efs = [System.IO.File]::Open($evidenceFile, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
  try { $efs.Write($jsonBytes, 0, $jsonBytes.Length); $efs.Flush() } finally { $efs.Dispose() }
} catch { Fail 78 ('evidence_write_failed:' + $_.Exception.Message) }
$evBack = [System.IO.File]::ReadAllBytes($evidenceFile)
if ($evBack.Length -ne $jsonBytes.Length) { Fail 78 ('evidence_len:' + $evBack.Length) }
$evSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $evidenceFile).Hash

Write-Output ('PROVISION_EVIDENCE=' + $evidenceFile + '|' + $evBack.Length + '|' + $evSha)
Write-Output ('PROVISION_OK=' + $parent + ';' + $launch + ';' + $sentinel + ';' + $evidenceDir)
exit 0
