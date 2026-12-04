# W-18 launcher area provisioning -- OWNER-RUN ONLY (the Harness must not execute this).
# Purpose: create C:\ProgramData\XuanJiZi and ...\W18-Launcher with the security descriptor
#          applied AT CREATION (CreateDirectoryW + SECURITY_ATTRIBUTES, no post-create window),
#          before any executable content is placed there.
# Requested by ADJ-20261120-002 section 3.2 ("cannot treat a create-then-repair window as
# atomic protection"). Text only; not approved, not executed.
#
# Usage (OWNER, elevated shell of the owner's own account):
#   powershell.exe -NoProfile -NonInteractive -File <this file> -RunnerAccount 'MACHINE\w18runner' [-EvidencePath <dir>]
#
# Exit codes: 70 not elevated ; 71 target already exists ; 72 runner account unresolvable ;
#             73 runner is Administrators/SYSTEM or a member of Administrators ;
#             74 CreateDirectoryW failed (Win32 code in message) ; 75 read-back mismatch ;
#             76 directory not empty ; 77 owner read-back mismatch ; 78 evidence write failed.

param(
  [Parameter(Mandatory=$true)][string]$RunnerAccount,
  [string]$EvidencePath = ''
)

$ErrorActionPreference = 'Stop'
$parent = 'C:\ProgramData\XuanJiZi'
$launch = 'C:\ProgramData\XuanJiZi\W18-Launcher'
$adminSid = 'S-1-5-32-544'
$systemSid = 'S-1-5-18'

function Fail([int]$code, [string]$why) {
  Write-Output ('PROVISION_FAIL=' + $why)
  exit $code
}

Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;

public static class W18Dir {
    [StructLayout(LayoutKind.Sequential)]
    public struct SECURITY_ATTRIBUTES {
        public int nLength;
        public IntPtr lpSecurityDescriptor;
        public bool bInheritHandle;
    }

    [DllImport("advapi32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern bool ConvertStringSecurityDescriptorToSecurityDescriptorW(
        string sddl, uint revision, out IntPtr sd, out uint size);

    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern bool CreateDirectoryW(string path, ref SECURITY_ATTRIBUTES sa);

    [DllImport("kernel32.dll")]
    private static extern IntPtr LocalFree(IntPtr h);

    public static int Create(string path, string sddl) {
        IntPtr sd;
        uint size;
        if (!ConvertStringSecurityDescriptorToSecurityDescriptorW(sddl, 1, out sd, out size)) {
            return Marshal.GetLastWin32Error();
        }
        try {
            SECURITY_ATTRIBUTES sa = new SECURITY_ATTRIBUTES();
            sa.nLength = Marshal.SizeOf(typeof(SECURITY_ATTRIBUTES));
            sa.lpSecurityDescriptor = sd;
            sa.bInheritHandle = false;
            if (!CreateDirectoryW(path, ref sa)) { return Marshal.GetLastWin32Error(); }
            return 0;
        } finally {
            LocalFree(sd);
        }
    }
}
'@

function New-ClosedDirectory([string]$path, [string]$sddl) {
  $rc = [W18Dir]::Create($path, $sddl)
  if ($rc -ne 0) { Fail 74 ('create_failed:' + $path + ':win32=' + $rc) }
}

function Get-OwnerSid([string]$path) {
  try {
    $acl = Get-Acl -LiteralPath $path
    return $acl.GetOwner([System.Security.Principal.SecurityIdentifier]).Value
  } catch { return $null }
}

function Test-NoReparse([string]$path) {
  $item = Get-Item -LiteralPath $path -Force
  return ((($item.Attributes -band [System.IO.FileAttributes]::ReparsePoint)) -eq 0)
}

function Test-ClosedAcl([string]$path, [string]$runnerSid) {
  $acl = Get-Acl -LiteralPath $path
  if (-not $acl.AreAccessRulesProtected) { return 'inheritance_not_disabled' }
  $badIdentities = @('S-1-1-0','S-1-5-11','S-1-3-0','S-1-5-32-545','S-1-5-32-546')
  $writeMask = [System.Security.AccessControl.FileSystemRights]0x0D0056
  $runnerOk = $false
  foreach ($ace in $acl.Access) {
    if ($ace.AccessControlType -ne 'Allow') { continue }
    $sid = $null
    try { $sid = $ace.IdentityReference.Translate([System.Security.Principal.SecurityIdentifier]).Value }
    catch { $sid = $ace.IdentityReference.Value }
    if ($badIdentities -contains $sid) { return ('broad_allow:' + $sid) }
    if ($sid -eq $runnerSid) {
      if (($ace.FileSystemRights -band $writeMask) -ne 0) { return 'runner_has_write' }
      if (($ace.FileSystemRights -band [System.Security.AccessControl.FileSystemRights]::ReadAndExecute) -ne [System.Security.AccessControl.FileSystemRights]::ReadAndExecute) {
        return 'runner_lacks_read_execute'
      }
      $runnerOk = $true
    }
  }
  if (-not $runnerOk) { return 'runner_ace_missing' }
  return 'ok'
}

# --- 0. context -------------------------------------------------------------
$id = [System.Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object System.Security.Principal.WindowsPrincipal($id)
if (-not $principal.IsInRole([System.Security.Principal.WindowsBuiltInRole]::Administrator)) { Fail 70 'not_elevated' }
Write-Output ('PROVISION_CTX=' + $id.Name + '|' + $id.User.Value)

# --- 1. runner must exist and must not be an administrator ------------------
$sid = $null
try { $sid = (New-Object System.Security.Principal.NTAccount($RunnerAccount)).Translate([System.Security.Principal.SecurityIdentifier]).Value }
catch { Fail 72 ('runner_unresolvable:' + $RunnerAccount) }
if ($sid -eq $adminSid -or $sid -eq $systemSid) { Fail 73 'runner_is_builtin_admin_or_system' }
$adminGroup = Get-LocalGroup -SID $adminSid
foreach ($m in @(Get-LocalGroupMember -Group $adminGroup -ErrorAction Stop)) {
  if ($m.SID.Value -eq $sid) { Fail 73 ('runner_in_administrators:' + $RunnerAccount) }
}
Write-Output ('PROVISION_RUNNER=' + $RunnerAccount + '|' + $sid)

# --- 2. targets must be absent (no pre-created or hijacked path) -----------
foreach ($p in @($parent, $launch)) {
  if (Test-Path -LiteralPath $p) { Fail 71 ('target_exists:' + $p) }
}

# --- 3. atomic creation with the final DACL already in place ---------------
# O:BA owner, G:BA group, P = DACL protected (inheritance disabled), no inherited ACEs.
# FA = full control ; 0x1200A9 = read+execute+read-permissions+synchronize.
$sddlOf = {
  param($runner)
  'O:BAG:BAD:P(A;OICI;FA;;;' + $adminSid + ')(A;OICI;FA;;;' + $systemSid + ')(A;OICI;0x1200A9;;;' + $runner + ')'
}
$sddlParent = & $sddlOf $sid
$sddlLaunch = & $sddlOf $sid
New-ClosedDirectory $parent $sddlParent
New-ClosedDirectory $launch $sddlLaunch

# --- 4. read-back: owner, closed DACL, runner RX only, empty, no reparse ----
$evidence = [ordered]@{
  runner = $RunnerAccount
  runner_sid = $sid
  created_sddl = $sddlParent
  paths = @()
}
foreach ($p in @($parent, $launch)) {
  $owner = Get-OwnerSid $p
  if ($owner -ne $adminSid) { Fail 77 ('owner_unexpected:' + $p + ':' + $owner) }
  $verdict = Test-ClosedAcl $p $sid
  if ($verdict -ne 'ok') { Fail 75 ('acl_mismatch:' + $p + ':' + $verdict) }
  if (-not (Test-NoReparse $p)) { Fail 75 ('reparse_point:' + $p) }
  $children = @(Get-ChildItem -LiteralPath $p -Force -ErrorAction Stop)
  if ($children.Count -ne 0) { Fail 76 ('not_empty:' + $p + ':' + $children.Count) }
  $acl = Get-Acl -LiteralPath $p
  $evidence.paths += [ordered]@{
    path = $p
    owner = $owner
    sddl = $acl.Sddl
    inheritance_protected = $acl.AreAccessRulesProtected
    aces = @($acl.Access | ForEach-Object {
      $s = $null
      try { $s = $_.IdentityReference.Translate([System.Security.Principal.SecurityIdentifier]).Value } catch { $s = $_.IdentityReference.Value }
      $s + ':' + $_.AccessControlType + ':' + $_.FileSystemRights + ':' + $_.InheritanceFlags + ':' + $_.PropagationFlags
    })
    empty = $true
  }
}

# --- 5. parent chain must not be a reparse point ---------------------------
if (-not (Test-NoReparse 'C:\ProgramData')) { Fail 75 'parent_reparse:ProgramData' }

$json = $evidence | ConvertTo-Json -Depth 6
Write-Output ('PROVISION_OK=' + $parent + ';' + $launch)
Write-Output ('PROVISION_EVIDENCE=' + $json)
if ($EvidencePath -ne '') {
  try {
    if (-not (Test-Path -LiteralPath $EvidencePath)) { [void](New-Item -ItemType Directory -Path $EvidencePath -ErrorAction Stop) }
    $target = Join-Path $EvidencePath 'provision-20261120.evidence.json'
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($target, $json, $utf8)
    Write-Output ('PROVISION_EVIDENCE_PATH=' + $target)
  } catch { Fail 78 ('evidence_write_failed:' + $_.Exception.Message) }
}
exit 0
