# W-18 launcher area provisioning, revision 2 -- OWNER-RUN ONLY.
# The Harness must not execute this file. Static text for review only.
#
# ADR-20261120-003 changes vs revision 1:
#   * revision 1 created parent and child, then required BOTH to be empty, so the
#     parent always contained the child and the script always failed with 76 after
#     creating the directories. Emptiness is now judged against the EXACT expected
#     child set: the parent must contain exactly the children this script created,
#     and the leaf directories must be empty.
#   * a dedicated sentinel directory is created, writable by the runner, so the
#     loader probe can prove the runner can write where intended (positive
#     control) instead of only observing denials.
#   * expected ACE rights are checked per directory (launcher = read+execute only,
#     sentinel = modify), not by one shared rule.
#
# Usage (OWNER, own elevated shell):
#   powershell.exe -NoProfile -NonInteractive -File <this file> \
#       -RunnerAccount '<MACHINE>\w18runner' [-EvidencePath <dir>]
#
# Exit codes:
#   70 not elevated
#   71 a target path already exists
#   72 runner account unresolvable
#   73 runner is Administrators/SYSTEM or is a member of Administrators
#   74 CreateDirectoryW or marker-file creation failed (Win32 code in the message)
#   75 read-back mismatch (owner / DACL / ACE set / reparse / child set)
#   76 leaf directory not empty
#   77 owner read-back mismatch
#   78 evidence write failed
#   79 unexpected child set in the parent directory
#
# Nothing is deleted, repaired or retried on failure. If the script stops after
# creating some directories, they stay in place exactly as created; the owner
# inspects them and decides. Deleting a directory whose DACL already denies the
# runner is a deliberate privileged act, never an automatic cleanup.

param(
  [Parameter(Mandatory=$true)][string]$RunnerAccount,
  [string]$EvidencePath = ''
)

$ErrorActionPreference = 'Stop'
$parent   = 'C:\ProgramData\XuanJiZi'
$launch   = 'C:\ProgramData\XuanJiZi\W18-Launcher'
$sentinel = 'C:\ProgramData\XuanJiZi\W18-Sentinel'
$markerText = "w18-marker-v2`n"

$adminSid  = 'S-1-5-32-544'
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

function Test-ClosedAcl([string]$path, [string]$runnerSid, [string]$mode) {
  $acl = Get-Acl -LiteralPath $path
  if (-not $acl.AreAccessRulesProtected) { return 'inheritance_not_disabled' }
  $badIdentities = @('S-1-1-0','S-1-5-11','S-1-3-0','S-1-5-32-545','S-1-5-32-546')
  $writeMask = [System.Security.AccessControl.FileSystemRights]0x0D0056
  $allow = @($acl.Access | Where-Object { $_.AccessControlType -eq 'Allow' })
  if ($allow.Count -ne 3) { return ('ace_count:' + $allow.Count) }
  $seen = @()
  $runnerOk = $false
  foreach ($ace in $allow) {
    $sid = $null
    try { $sid = $ace.IdentityReference.Translate([System.Security.Principal.SecurityIdentifier]).Value }
    catch { $sid = $ace.IdentityReference.Value }
    $seen += $sid
    if ($badIdentities -contains $sid) { return ('broad_allow:' + $sid) }
    if ($sid -ne $runnerSid -and $sid -ne $adminSid -and $sid -ne $systemSid) { return ('unexpected_sid:' + $sid) }
    if ($sid -ne $runnerSid -and $ace.FileSystemRights -ne [System.Security.AccessControl.FileSystemRights]::FullControl) {
      return ('admin_rights_not_fa:' + $sid)
    }
    if ($sid -eq $runnerSid) {
      $hasWrite = ((($ace.FileSystemRights -band $writeMask) -ne 0))
      if ($mode -eq 'readonly') {
        if ($hasWrite) { return 'runner_has_write' }
        if (($ace.FileSystemRights -band [System.Security.AccessControl.FileSystemRights]::ReadAndExecute) -ne [System.Security.AccessControl.FileSystemRights]::ReadAndExecute) {
          return 'runner_lacks_read_execute'
        }
      } else {
        if (-not $hasWrite) { return 'runner_lacks_write' }
        if (($ace.FileSystemRights -band [System.Security.AccessControl.FileSystemRights]::Read) -ne [System.Security.AccessControl.FileSystemRights]::Read) {
          return 'runner_lacks_read'
        }
      }
      $runnerOk = $true
    }
  }
  if (-not $runnerOk) { return 'runner_ace_missing' }
  if ($seen.Count -ne 3) { return ('ace_sid_set:' + ($seen -join ',')) }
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

# --- 2. every target must be absent, and the ancestor must be sound --------
foreach ($p in @($parent, $launch, $sentinel)) {
  if (Test-Path -LiteralPath $p) { Fail 71 ('target_exists:' + $p) }
}
if (-not (Test-Path -LiteralPath 'C:\ProgramData')) { Fail 71 'programdata_missing' }
if (-not (Test-NoReparse 'C:\ProgramData')) { Fail 75 'parent_reparse:ProgramData' }

# --- 3. atomic creation, final DACL inside the create call ----------------
# O:BAG:BAD:P = owner BUILTIN\Administrators, group BUILTIN\Administrators,
# DACL protected (no inheritance), exactly three allow ACEs, no inherited ACEs.
# launcher: runner gets 0x1200A9 (read + execute + read-attributes + synchronize)
# sentinel: runner gets 0x1301BF (modify) -- a sandbox used only as a positive
#           write control, never an execution or script location.
$sddlOf = {
  param($runnerSid, $rights)
  'O:BAG:BAD:P(A;OICI;FA;;;' + $adminSid + ')(A;OICI;FA;;;' + $systemSid + ')(A;OICI;' + $rights + ';;;' + $runnerSid + ')'
}
$sddlParent   = & $sddlOf $sid '0x1200A9'
$sddlLaunch   = & $sddlOf $sid '0x1200A9'
$sddlSentinel = & $sddlOf $sid '0x1301BF'

New-ClosedDirectory $parent   $sddlParent
New-ClosedDirectory $launch   $sddlLaunch
New-ClosedDirectory $sentinel $sddlSentinel

# --- 4. marker file inside the launcher area --------------------------------
# Creates an existing file the probe may TRY to open for write (must be denied).
# It inherits the launcher DACL; the runner gets read+execute, never write.
$markerPath = Join-Path $launch 'probe-marker.txt'
try {
  $utf8 = New-Object System.Text.UTF8Encoding($false)
  [System.IO.File]::WriteAllText($markerPath, $markerText, $utf8)
} catch { Fail 74 ('marker_write_failed:' + $_.Exception.Message) }

# --- 5. read-back: owner, DACL, per-directory rights, child set, reparse ----
$evidence = [ordered]@{
  runner = $RunnerAccount
  runner_sid = $sid
  paths = @()
  marker = [ordered]@{ path = $markerPath; bytes = $markerText.Length; text = $markerText }
}
foreach ($t in @(
    @{ path = $parent;   mode = 'readonly'; expectChildren = @('W18-Launcher','W18-Sentinel'); empty = $false },
    @{ path = $launch;   mode = 'readonly'; expectChildren = @('probe-marker.txt');               empty = $false },
    @{ path = $sentinel; mode = 'writable'; expectChildren = @();                                empty = $true  }
  )) {
  $p = $t.path
  $owner = Get-OwnerSid $p
  if ($owner -ne $adminSid) { Fail 77 ('owner_unexpected:' + $p + ':' + $owner) }
  $verdict = Test-ClosedAcl $p $sid $t.mode
  if ($verdict -ne 'ok') { Fail 75 ('acl_mismatch:' + $p + ':' + $verdict) }
  if (-not (Test-NoReparse $p)) { Fail 75 ('reparse_point:' + $p) }
  $children = @(Get-ChildItem -LiteralPath $p -Force -ErrorAction Stop | ForEach-Object { $_.Name })
  if ($t.empty -and $children.Count -ne 0) { Fail 76 ('not_empty:' + $p + ':' + ($children -join ',')) }
  if (-not $t.empty) {
    $expected = @($t.expectChildren | Sort-Object)
    $actual = @($children | Sort-Object)
    if (($actual -join '|') -cne ($expected -join '|')) {
      if ($p -eq $parent) { Fail 79 ('unexpected_children:' + $p + ':' + ($actual -join ',')) }
      Fail 75 ('child_set_mismatch:' + $p + ':' + ($actual -join ','))
    }
  }
  $acl = Get-Acl -LiteralPath $p
  $evidence.paths += [ordered]@{
    path = $p
    mode = $t.mode
    owner = $owner
    sddl = $acl.Sddl
    inheritance_protected = $acl.AreAccessRulesProtected
    aces = @($acl.Access | ForEach-Object {
      $s = $null
      try { $s = $_.IdentityReference.Translate([System.Security.Principal.SecurityIdentifier]).Value } catch { $s = $_.IdentityReference.Value }
      $s + ':' + $_.AccessControlType + ':' + $_.FileSystemRights + ':' + $_.InheritanceFlags + ':' + $_.PropagationFlags
    })
    children = @($children | Sort-Object)
  }
}

$json = $evidence | ConvertTo-Json -Depth 6
Write-Output ('PROVISION_OK=' + $parent + ';' + $launch + ';' + $sentinel)
Write-Output ('PROVISION_EVIDENCE=' + $json)
if ($EvidencePath -ne '') {
  try {
    if (-not (Test-Path -LiteralPath $EvidencePath)) { [void](New-Item -ItemType Directory -Path $EvidencePath -ErrorAction Stop) }
    $target = Join-Path $EvidencePath 'provision-20261120-v2.evidence.json'
    $utf8 = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($target, $json, $utf8)
    Write-Output ('PROVISION_EVIDENCE_PATH=' + $target)
  } catch { Fail 78 ('evidence_write_failed:' + $_.Exception.Message) }
}
exit 0
