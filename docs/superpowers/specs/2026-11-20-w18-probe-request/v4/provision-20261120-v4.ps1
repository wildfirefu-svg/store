# W-18 provision, revision 4. Owner-run, elevated, one shot.
# OWNER-RUN ONLY. Nothing here has been executed. It is text for review.
#
# Revision 4 answers ADJ-20261120-005 section 2 items 2 and 4:
#   * W18-Evidence gets no ACE for the runner at all; the runner-writable area is
#     W18-Sentinel only, and the deploy receipt lives in W18-Evidence as an extra
#     file, not as a reason for the directory to be empty at run time (the four run
#     files are required to be absent, the receipt is required to be present).
#   * a label read that fails is not "no label": absent, matching and error are three
#     different outcomes, and only "absent" or "matching" may continue.
#   * the probe is placed by exclusive create plus a byte-for-byte read-back, not by
#     Copy-Item.
#   * no task is registered before the directories, the labels and the files are in
#     their final state.
#
# Sequence: gates -> directories (DACL applied inside the create call) -> Low label on
# W18-Sentinel only -> read back ACLs and labels -> marker -> probe file -> tasks ->
# receipt. Any failure stops the run and leaves the scene as it is. No rollback.
#
# Required privilege: the caller must hold SeSecurityPrivilege (an elevated
# administrator normally does) because the Low label is set through a SACL.
#
# Exit codes:
#   0  all steps done and read back
#   70 caller is not elevated
#   71 target already exists
#   72 runner account cannot be resolved
#   73 runner account is SYSTEM, an administrator, or the caller
#   74 CreateDirectoryW failed
#   75 directory read-back does not match the requested DACL
#   76 a directory that must be empty is not
#   77 owner is not Administrators
#   78 receipt cannot be written
#   80 label could not be set (privilege or API)
#   81 label read-back is neither absent nor the Low label
#   82 marker bytes do not read back
#   83 probe source or placed copy does not match its pinned bytes
#   84 a scheduled task with the target name already exists
#   85 task registration failed
#   86 task read-back does not match the requested principal
#   88 a path component is a reparse point
#   89 the caller did not pass the required pins

param(
  [Parameter(Mandatory = $true)][string]$RunnerAccount,
  [Parameter(Mandatory = $true)][string]$PackageDir,
  [Parameter(Mandatory = $true)][string]$ProbeSha256,
  [Parameter(Mandatory = $true)][int]$ProbeBytes
)

$ErrorActionPreference = 'Stop'
$Root        = 'C:\ProgramData\XuanJiZi'
$LauncherDir = Join-Path $Root 'W18-Launcher'
$SentinelDir = Join-Path $Root 'W18-Sentinel'
$EvidenceDir = Join-Path $Root 'W18-Evidence'
$ProbeName   = 'load-probe-20261120-v4.ps1'
$LauncherExe = 'w18-low-launcher.exe'
$ObserverExe = 'w18-observer.exe'
$MarkerName  = 'probe-marker.txt'
$ReceiptName = 'deploy.receipt.json'
$TaskObserver = 'W18-Observer'
$TaskLauncher = 'W18-Low-Launcher'
$LowLabelSid = 'S-1-16-4096'
$MarkerBytes = [byte[]](0x77,0x31,0x38,0x2d,0x6d,0x61,0x72,0x6b,0x65,0x72,0x2d,0x72,0x34,0x0a)

$READ_EXEC = 0x1200A9
$MODIFY    = 0x1301BF

$log = New-Object System.Collections.ArrayList

function Note([string]$line) {
  [void]$log.Add($line)
  Write-Output ('PROVISION ' + $line)
}

function Stop-Provision([int]$code, [string]$why) {
  Write-Output ('PROVISION_STOP=' + $code + ' ' + $why)
  exit $code
}

# --- gates that do not depend on any compiled helper ----------------------------

$identity = [System.Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object System.Security.Principal.WindowsPrincipal($identity)
if (-not $principal.IsInRole([System.Security.Principal.WindowsBuiltInRole]::Administrator)) {
  Stop-Provision 70 'not_elevated'
}

try {
  $runner = New-Object System.Security.Principal.NTAccount($RunnerAccount)
  $runnerSid = $runner.Translate([System.Security.Principal.SecurityIdentifier]).Value
} catch { Stop-Provision 72 ('runner_unresolved:' + $RunnerAccount) }
Note ('runner_sid=' + $runnerSid)

if ($runnerSid -eq 'S-1-5-18') { Stop-Provision 73 'runner_is_system' }
try {
  $runnerPrincipal = New-Object System.Security.Principal.WindowsPrincipal(
    (New-Object System.Security.Principal.WindowsIdentity($runnerSid)))
  if ($runnerPrincipal.IsInRole([System.Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Stop-Provision 73 'runner_is_administrator'
  }
} catch { Stop-Provision 72 'runner_identity_unreadable' }
if ($identity.User.Value -eq $runnerSid) { Stop-Provision 73 'runner_is_caller' }

if ($ProbeSha256 -notmatch '^[0-9A-Fa-f]{64}$') { Stop-Provision 89 'probe_sha_not_64_hex' }
$ProbeSha256 = $ProbeSha256.ToUpperInvariant()
if ($ProbeBytes -le 0) { Stop-Provision 89 'probe_bytes_not_positive' }

$pkg = Get-Item -LiteralPath $PackageDir -Force -ErrorAction Stop
if (-not $pkg.PSIsContainer) { Stop-Provision 87 'package_not_directory' }
foreach ($n in @($ProbeName, $LauncherExe, $ObserverExe)) {
  $f = Join-Path $PackageDir $n
  if (-not (Test-Path -LiteralPath $f -PathType Leaf)) { Stop-Provision 87 ('package_missing:' + $n) }
}
$probeSrc = Join-Path $PackageDir $ProbeName
$probeSrcItem = Get-Item -LiteralPath $probeSrc -Force
if ($probeSrcItem.Length -ne $ProbeBytes) { Stop-Provision 83 ('probe_bytes:' + $probeSrcItem.Length) }
if ((Get-FileHash -Algorithm SHA256 -LiteralPath $probeSrc).Hash -ne $ProbeSha256) {
  Stop-Provision 83 'probe_sha'
}
Note ('probe_source=' + $probeSrcItem.Length + ':' + $ProbeSha256)

# every component from C:\ProgramData down must exist, be a directory, and not be a
# reparse point; nothing is created through a link
$cursor = $Root
$pending = @()
while ($cursor -and $cursor -match '^[A-Za-z]:\\') {
  $pending = @($cursor) + $pending
  $parent = Split-Path -Path $cursor -Parent
  if ($parent -eq $cursor) { break }
  $cursor = $parent
}
foreach ($p in $pending) {
  if (-not (Test-Path -LiteralPath $p)) { continue }
  $it = Get-Item -LiteralPath $p -Force
  if (($it.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) {
    Stop-Provision 88 ('reparse:' + $p)
  }
}

foreach ($d in @($Root, $LauncherDir, $SentinelDir, $EvidenceDir)) {
  if (Test-Path -LiteralPath $d) { Stop-Provision 71 ('exists:' + $d) }
}

# --- compiled helper, loaded only after the gates above -------------------------

$interop = @'
using System;
using System.Runtime.InteropServices;
using System.Security.AccessControl;
using System.Security.Principal;

public static class W18Prov {
  [StructLayout(LayoutKind.Sequential)]
  public struct SECURITY_ATTRIBUTES { public int nLength; public IntPtr lpSecurityDescriptor; public bool bInheritHandle; }

  [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
  static extern bool ConvertStringSecurityDescriptorToSecurityDescriptorW(string s, uint rev, out IntPtr sd, IntPtr size);
  [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
  static extern bool CreateDirectoryW(string path, ref SECURITY_ATTRIBUTES sa);
  [DllImport("kernel32.dll")] static extern IntPtr LocalFree(IntPtr h);

  public static int Create(string path, string sddl) {
    IntPtr sd;
    if (!ConvertStringSecurityDescriptorToSecurityDescriptorW(sddl, 1, out sd, IntPtr.Zero)) return -1;
    try {
      var sa = new SECURITY_ATTRIBUTES();
      sa.nLength = Marshal.SizeOf(typeof(SECURITY_ATTRIBUTES));
      sa.lpSecurityDescriptor = sd;
      sa.bInheritHandle = false;
      if (!CreateDirectoryW(path, ref sa)) return -Marshal.GetLastWin32Error();
      return 0;
    } finally { LocalFree(sd); }
  }
}
'@
Add-Type -TypeDefinition $interop -Language CSharp

function New-ClosedDirectory([string]$path, [string]$sddl) {
  $rc = [W18Prov]::Create($path, $sddl)
  if ($rc -ne 0) { Stop-Provision 74 ('create:' + $path + ':' + $rc) }
}

$sdRoot     = 'O:BAG:BAD:P(A;OICI;FA;;;S-1-5-18)(A;OICI;FA;;;S-1-5-32-544)'
$sdLauncher = 'O:BAG:BAD:P(A;OICI;FA;;;S-1-5-18)(A;OICI;FA;;;S-1-5-32-544)(A;OICI;0x' +
              $READ_EXEC.ToString('X') + ';;;' + $runnerSid + ')'
$sdSentinel = 'O:BAG:BAD:P(A;OICI;FA;;;S-1-5-18)(A;OICI;FA;;;S-1-5-32-544)(A;OICI;0x' +
              $MODIFY.ToString('X') + ';;;' + $runnerSid + ')'
$sdEvidence = 'O:BAG:BAD:P(A;OICI;FA;;;S-1-5-18)(A;OICI;FA;;;S-1-5-32-544)'

New-ClosedDirectory $Root $sdRoot
New-ClosedDirectory $LauncherDir $sdLauncher
New-ClosedDirectory $SentinelDir $sdSentinel
New-ClosedDirectory $EvidenceDir $sdEvidence
Note 'directories_created=4'

# --- the Low label goes on W18-Sentinel only, before any executable is placed ---

$labelSrc = @'
using System;
using System.Runtime.InteropServices;

public static class W18Label {
  [StructLayout(LayoutKind.Sequential)] struct ACL { public byte AclRevision, Sbz1; public ushort AclSize, AceCount, Sbz2; }
  [StructLayout(LayoutKind.Sequential)] struct ACE_HEADER { public byte AceType, AceFlags; public ushort AceSize; }
  [StructLayout(LayoutKind.Sequential)] struct ACCESS_ALLOWED_ACE { public ACE_HEADER Header; public uint Mask; public uint SidStart; }

  [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
  static extern uint GetNamedSecurityInfoW(string name, int type, uint info, out IntPtr owner, out IntPtr group,
      out IntPtr dacl, out IntPtr sacl, out IntPtr sd);
  [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
  static extern uint SetNamedSecurityInfoW(string name, int type, uint info, IntPtr owner, IntPtr group,
      IntPtr dacl, IntPtr sacl);
  [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
  static extern bool ConvertStringSidToSidW(string s, out IntPtr sid);
  [DllImport("advapi32.dll")] static extern IntPtr GetSidSubAuthority(IntPtr sid, uint idx);
  [DllImport("advapi32.dll")] static extern IntPtr GetSidSubAuthorityCount(IntPtr sid);
  [DllImport("kernel32.dll")] static extern IntPtr LocalAlloc(uint flags, IntPtr bytes);
  [DllImport("kernel32.dll")] static extern IntPtr LocalFree(IntPtr h);
  [DllImport("kernel32.dll")] static extern void CopyMemory(IntPtr dst, IntPtr src, IntPtr len);
  [DllImport("advapi32.dll")] static extern int GetLengthSid(IntPtr sid);

  const int SE_FILE_OBJECT = 1;
  const uint LABEL_SECURITY_INFORMATION = 0x10;
  const uint SACL_SECURITY_INFORMATION = 0x08;
  const byte SYSTEM_MANDATORY_LABEL_ACE_TYPE = 0x11;

  // "" means no label; otherwise the label SID as a string. Exceptions are errors.
  public static string Get(string path) {
    IntPtr o, g, d, s, sd;
    uint rc = GetNamedSecurityInfoW(path, SE_FILE_OBJECT, LABEL_SECURITY_INFORMATION, out o, out g, out d, out s, out sd);
    if (rc != 0) throw new Exception("get_sd:" + rc);
    if (s == IntPtr.Zero) return "";
    try {
      ACL acl = (ACL)Marshal.PtrToStructure(s, typeof(ACL));
      IntPtr p = (IntPtr)((long)s + Marshal.SizeOf(typeof(ACL)));
      for (int i = 0; i < acl.AceCount; i++) {
        ACE_HEADER h = (ACE_HEADER)Marshal.PtrToStructure(p, typeof(ACE_HEADER));
        if (h.AceType == SYSTEM_MANDATORY_LABEL_ACE_TYPE) {
          ACCESS_ALLOWED_ACE ace = (ACCESS_ALLOWED_ACE)Marshal.PtrToStructure(p, typeof(ACCESS_ALLOWED_ACE));
          IntPtr sid = (IntPtr)((long)p + 8);
          byte count = Marshal.ReadByte(GetSidSubAuthorityCount(sid));
          int rid = Marshal.ReadInt32(GetSidSubAuthority(sid, (uint)(count - 1)));
          return "S-1-16-" + rid;
        }
        p = (IntPtr)((long)p + h.AceSize);
      }
      return "";
    } finally { LocalFree(sd); }
  }

  public static void SetLow(string path) {
    IntPtr sid;
    if (!ConvertStringSidToSidW("S-1-16-4096", out sid)) throw new Exception("sid_parse");
    int sidLen = GetLengthSid(sid);
    int aclSize = 8 + 8 + sidLen;           // ACL header + ACE header/mask + SID
    IntPtr acl = LocalAlloc(0x0040, new IntPtr(aclSize));
    IntPtr ace = (IntPtr)((long)acl + 8);
    try {
      Marshal.WriteByte(acl, 0, 2);        // ACL_REVISION
      Marshal.WriteByte(acl, 1, 0);
      Marshal.WriteInt16(acl, 2, (short)aclSize);
      Marshal.WriteInt16(acl, 4, 1);
      Marshal.WriteInt16(acl, 6, 0);
      Marshal.WriteByte(ace, 0, SYSTEM_MANDATORY_LABEL_ACE_TYPE);
      Marshal.WriteByte(ace, 1, 0);
      Marshal.WriteInt16(ace, 2, (short)(8 + sidLen));
      Marshal.WriteInt32(ace, 4, 0x1);     // SYSTEM_MANDATORY_LABEL_NO_WRITE_UP
      CopyMemory((IntPtr)((long)ace + 8), sid, new IntPtr(sidLen));
      uint rc = SetNamedSecurityInfoW(path, SE_FILE_OBJECT, SACL_SECURITY_INFORMATION,
          IntPtr.Zero, IntPtr.Zero, IntPtr.Zero, acl);
      if (rc != 0) throw new Exception("set_sacl:" + rc);
    } finally { LocalFree(acl); LocalFree(sid); }
  }
}
'@
Add-Type -TypeDefinition $labelSrc -Language CSharp

try { [W18Label]::SetLow($SentinelDir) } catch { Stop-Provision 80 ('label_set:' + $_.Exception.Message) }

# absent and matching are acceptable; an error is not, and neither is any other label
foreach ($pair in @(@($LauncherDir,'medium'), @($SentinelDir,'low'), @($EvidenceDir,'medium'), @($Root,'medium'))) {
  $path = $pair[0]
  $want = $pair[1]
  try { $label = [W18Label]::Get($path) }
  catch { Stop-Provision 81 ('label_unreadable:' + $path + ':' + $_.Exception.Message) }
  Note ('label ' + $path + '=' + $(if ($label -eq '') { 'absent' } else { $label }))
  if ($want -eq 'low') {
    if ($label -ne $LowLabelSid) { Stop-Provision 81 ('label_not_low:' + $path + ':' + $label) }
  } else {
    # medium may be implicit (no ACE) or explicit S-1-16-8192; anything else stops
    if ($label -ne '' -and $label -ne 'S-1-16-8192') { Stop-Provision 81 ('label_unexpected:' + $path + ':' + $label) }
  }
}

# --- read back every DACL before anything executable is placed ------------------
function Get-DaclSummary([string]$path) {
  $acl = Get-Acl -LiteralPath $path
  if (-not $acl.AreAccessRulesProtected) { Stop-Provision 75 ('inheritance:' + $path) }
  $owner = $acl.Owner
  $entries = @()
  foreach ($rule in $acl.Access) {
    if ($rule.AccessControlType -ne 'Allow') { continue }
    $entries += [pscustomobject]@{
      Sid    = $rule.IdentityReference.Translate([System.Security.Principal.SecurityIdentifier]).Value
      Rights = [int]$rule.FileSystemRights
      Inherit= [string]$rule.InheritanceFlags
    }
  }
  return [pscustomobject]@{ Owner = $owner; Entries = $entries }
}

$expect = @{}
$expect[$Root]        = @('S-1-5-18','S-1-5-32-544')
$expect[$LauncherDir] = @('S-1-5-18','S-1-5-32-544',$runnerSid)
$expect[$SentinelDir] = @('S-1-5-18','S-1-5-32-544',$runnerSid)
$expect[$EvidenceDir] = @('S-1-5-18','S-1-5-32-544')

foreach ($path in @($Root, $LauncherDir, $SentinelDir, $EvidenceDir)) {
  $sum = Get-DaclSummary $path
  $ownerSid = (New-Object System.Security.Principal.NTAccount($sum.Owner)).Translate(
    [System.Security.Principal.SecurityIdentifier]).Value
  if ($ownerSid -ne 'S-1-5-32-544') { Stop-Provision 77 ('owner:' + $path + ':' + $ownerSid) }
  $want = $expect[$path]
  $got = @($sum.Entries | ForEach-Object { $_.Sid } | Sort-Object)
  if (($got -join ',') -ne (($want | Sort-Object) -join ',')) {
    Stop-Provision 75 ('aces:' + $path + ':' + ($got -join ','))
  }
  if ($path -eq $EvidenceDir -and ($got -contains $runnerSid)) { Stop-Provision 75 'evidence_runner_ace' }
  if ($path -eq $LauncherDir) {
    $r = $sum.Entries | Where-Object { $_.Sid -eq $runnerSid }
    if ([int]$r.Rights -ne $READ_EXEC) { Stop-Provision 75 ('launcher_runner_rights:' + $r.Rights) }
  }
  if ($path -eq $SentinelDir) {
    $r = $sum.Entries | Where-Object { $_.Sid -eq $runnerSid }
    if ([int]$r.Rights -ne $MODIFY) { Stop-Provision 75 ('sentinel_runner_rights:' + $r.Rights) }
  }
  Note ('dacl_ok ' + $path + ' owner=' + $sum.Owner + ' aces=' + $got.Count)
}

# --- marker, placed copy, both by exclusive create plus read-back --------------
function Put-BytesExclusive([string]$path, [byte[]]$bytes) {
  $fs = [System.IO.File]::Open($path, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
  try { $fs.Write($bytes, 0, $bytes.Length); $fs.Flush($true) } finally { $fs.Dispose() }
  $back = [System.IO.File]::ReadAllBytes($path)
  if ($back.Length -ne $bytes.Length) { Stop-Provision 83 ('readback_len:' + $path + ':' + $back.Length) }
  for ($i = 0; $i -lt $bytes.Length; $i++) {
    if ($back[$i] -ne $bytes[$i]) { Stop-Provision 83 ('readback_byte:' + $path + ':' + $i) }
  }
}

Put-BytesExclusive (Join-Path $LauncherDir $MarkerName) $MarkerBytes
Note ('marker=' + $MarkerBytes.Length)

$probeDst = Join-Path $LauncherDir $ProbeName
Put-BytesExclusive $probeDst ([System.IO.File]::ReadAllBytes($probeSrc))
$placed = Get-Item -LiteralPath $probeDst -Force
$placedSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $probeDst).Hash
if ($placed.Length -ne $ProbeBytes -or $placedSha -ne $ProbeSha256) {
  Stop-Provision 83 ('placed:' + $placed.Length + ':' + $placedSha)
}
Note ('probe_placed=' + $placed.Length + ':' + $placedSha)

foreach ($n in @($LauncherExe, $ObserverExe)) {
  $src = Join-Path $PackageDir $n
  $dst = Join-Path $LauncherDir $n
  Put-BytesExclusive $dst ([System.IO.File]::ReadAllBytes($src))
  Note ('placed ' + $dst + '=' + (Get-Item -LiteralPath $dst).Length)
}

# --- scheduled tasks, only after the tree and the labels are final -------------

$svc = New-Object -ComObject 'Schedule.Service'
$svc.Connect()
$folder = $svc.GetFolder('\')

foreach ($tn in @($TaskObserver, $TaskLauncher)) {
  try { $null = $folder.GetTask($tn); Stop-Provision 84 ('task_exists:' + $tn) } catch { }
}

function New-W18Task([string]$name, [string]$exe, [string]$user, [string]$logonName, [int]$logonType, [string]$runLevel) {
  $xml = @'
<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.4" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Author>W-18 provision r4</Author></RegistrationInfo>
  <Triggers />
  <Principals>
    <Principal id="Author">
      <UserId>__USER__</UserId>
      <LogonType>__LOGON__</LogonType>
      <RunLevel>__LEVEL__</RunLevel>
    </Principal>
  </Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <AllowHardTerminate>false</AllowHardTerminate>
    <StartWhenAvailable>false</StartWhenAvailable>
    <RunOnlyIfNetworkAvailable>false</RunOnlyIfNetworkAvailable>
    <IdleSettings><StopOnIdleEnd>false</StopOnIdleEnd><RestartOnIdle>false</RestartOnIdle></IdleSettings>
    <AllowStartOnDemand>true</AllowStartOnDemand>
    <Enabled>true</Enabled>
    <Hidden>true</Hidden>
    <RunOnlyIfIdle>false</RunOnlyIfIdle>
    <WakeToRun>false</WakeToRun>
    <ExecutionTimeLimit>PT30M</ExecutionTimeLimit>
    <Priority>7</Priority>
  </Settings>
  <Actions Context="Author">
    <Exec><Command>__EXE__</Command></Exec>
  </Actions>
</Task>
'@
  $xml = $xml.Replace('__USER__', $user).Replace('__LOGON__', $logonName).Replace('__LEVEL__', $runLevel).Replace('__EXE__', $exe)
  # 2 = TASK_CREATE only: an existing task is an error, never an overwrite.
  $folder.RegisterTask($name, $xml, 2, $null, $null, $logonType, $null)
}

New-W18Task $TaskObserver (Join-Path $LauncherDir $ObserverExe) 'SYSTEM' 'ServiceAccount' 5 'HighestAvailable'
New-W18Task $TaskLauncher (Join-Path $LauncherDir $LauncherExe) $RunnerAccount 'S4U' 2 'LeastPrivilege'

foreach ($pair in @(@($TaskObserver,'S-1-5-18','HighestAvailable'), @($TaskLauncher,$runnerSid,'LeastPrivilege'))) {
  $name = $pair[0]
  $task = $folder.GetTask($name)
  $read = $task.Xml
  if ($read -notmatch [regex]::Escape($pair[1])) { Stop-Provision 86 ('task_principal:' + $name) }
  if ($read -notmatch [regex]::Escape($pair[2])) { Stop-Provision 86 ('task_runlevel:' + $name) }
  Note ('task_ok ' + $name)
}

# --- receipt: written last, exclusive, and it is allowed to stay ----------------

$receipt = [ordered]@{
  schema           = 'w18-deploy-receipt/4'
  written_utc      = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
  deployer_sid     = $identity.User.Value
  deployer_is_admin= $true
  runner_sid       = $runnerSid
  runner_account   = $RunnerAccount
  probe_path       = $probeDst
  probe_bytes      = $placed.Length
  probe_sha256     = $placedSha
  launcher_path    = (Join-Path $LauncherDir $LauncherExe)
  launcher_bytes   = (Get-Item -LiteralPath (Join-Path $LauncherDir $LauncherExe)).Length
  launcher_sha256  = (Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $LauncherDir $LauncherExe)).Hash
  observer_path    = (Join-Path $LauncherDir $ObserverExe)
  observer_bytes   = (Get-Item -LiteralPath (Join-Path $LauncherDir $ObserverExe)).Length
  observer_sha256  = (Get-FileHash -Algorithm SHA256 -LiteralPath (Join-Path $LauncherDir $ObserverExe)).Hash
  marker_bytes     = $MarkerBytes.Length
  dirs             = @($Root, $LauncherDir, $SentinelDir, $EvidenceDir)
  labels           = @{ $Root = 'absent'; $LauncherDir = 'absent'; $SentinelDir = $LowLabelSid; $EvidenceDir = 'absent' }
  runner_rights    = @{ $LauncherDir = ('0x' + $READ_EXEC.ToString('X')); $SentinelDir = ('0x' + $MODIFY.ToString('X')); $EvidenceDir = 'none' }
  tasks            = @($TaskObserver, $TaskLauncher)
  run_files_absent = @('probe.stdout.bin','probe.stderr.bin','launcher.ctl.txt','run.meta.json')
  steps            = $log
}
$json = $receipt | ConvertTo-Json -Depth 6
$receiptPath = Join-Path $EvidenceDir $ReceiptName
try {
  $fs = [System.IO.File]::Open($receiptPath, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
  try {
    $bytes = [System.Text.Encoding]::ASCII.GetBytes($json)
    $fs.Write($bytes, 0, $bytes.Length)
    $fs.Flush($true)
  } finally { $fs.Dispose() }
} catch { Stop-Provision 78 ('receipt:' + $_.Exception.GetType().Name) }

$back = [System.IO.File]::ReadAllBytes($receiptPath)
Note ('receipt=' + $back.Length + ' sha256=' + (Get-FileHash -Algorithm SHA256 -LiteralPath $receiptPath).Hash)
Write-Output 'PROVISION_RESULT=OK'
exit 0
