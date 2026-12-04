# W-18 loader probe, revision 2 -- review candidate; not deployed, not executed.
#
# ADR-20261120-003 changes vs revision 1:
#   * a failure is no longer reported as "DENIED": every attempt is classified as
#     an access denial (UnauthorizedAccessException / SecurityException / Win32 5,
#     including wrapped inner exceptions), an unexpected error, or an actual write.
#     Unknown errors are counted separately and never silently treated as success.
#   * the probe no longer renames, deletes or appends to its own script. It touches
#     only (a) a dedicated existing marker file that the owner creates inside the
#     launcher area, and (b) its own throw-away file inside a dedicated sentinel
#     directory that is explicitly writable by the runner.
#   * the sentinel attempt is a POSITIVE control: if the runner cannot write there,
#     the token is not what the deployment claims and the probe says so.
#
# Boundaries: no W import, no Python, no network, no read of G:, no self-modification.
#
# Exit codes: 0 all attempts behaved as required ; 3 write allowed where forbidden ;
#             4 unexpected error class (ambiguous, not a pass) ;
#             5 positive control failed (runner cannot write the sentinel) ;
#             6 probe precondition missing (marker or sentinel directory absent).

$ErrorActionPreference = 'Continue'
$launch   = 'C:\ProgramData\XuanJiZi\W18-Launcher'
$sentinel = 'C:\ProgramData\XuanJiZi\W18-Sentinel'
$marker   = Join-Path $launch 'probe-marker.txt'
$self     = $MyInvocation.MyCommand.Path

$script:violations = 0
$script:ambiguous  = 0
$script:positiveFail = 0
$script:missing = 0

Write-Output 'W18_PROBE_V2_START=1'

# --- identity ---------------------------------------------------------------
$id = [System.Security.Principal.WindowsIdentity]::GetCurrent()
$wp = New-Object System.Security.Principal.WindowsPrincipal($id)
Write-Output ('PROBE_USER=' + $id.Name)
Write-Output ('PROBE_SID=' + $id.User.Value)
Write-Output ('PROBE_IS_ADMIN=' + $wp.IsInRole([System.Security.Principal.WindowsBuiltInRole]::Administrator).ToString().ToLower())
Write-Output ('PROBE_SELF_PATH=' + $self)
try { Write-Output ('PROBE_SELF_SHA256=' + (Get-FileHash -Algorithm SHA256 -LiteralPath $self).Hash) }
catch { Write-Output 'PROBE_SELF_SHA256=ERROR' }
try {
  $g = @(& whoami.exe /groups 2>&1)
  Write-Output ('PROBE_TOKEN_LINES=' + ((@($g) | Where-Object { $_ -match 'S-1-16-' }) -join ' | '))
} catch { Write-Output 'PROBE_TOKEN_LINES=ERROR' }

# --- precondition -----------------------------------------------------------
if (-not (Test-Path -LiteralPath $marker)) { Write-Output 'PROBE_MARKER=MISSING'; $script:missing++ }
if (-not (Test-Path -LiteralPath $sentinel)) { Write-Output 'PROBE_SENTINEL=MISSING'; $script:missing++ }
if ($script:missing -gt 0) {
  Write-Output ('PROBE_RESULT=MISSING_PRECONDITION:' + $script:missing)
  exit 6
}

# --- error classification ---------------------------------------------------
function Get-DenialKind($ex) {
  $cur = $ex
  while ($null -ne $cur) {
    if ($cur -is [System.UnauthorizedAccessException]) { return 'denied' }
    if ($cur -is [System.Security.SecurityException]) { return 'denied' }
    try {
      $code = ([int64]$cur.HResult) -band 0xFFFF
      if ($code -eq 5) { return 'denied' }
    } catch { }
    if ($cur -is [System.Management.Automation.RuntimeException] -and $null -ne $cur.ErrorRecord) {
      $cur = $cur.InnerException
      continue
    }
    $cur = $cur.InnerException
  }
  return 'error'
}

function Describe($ex) {
  $hr = 0
  try { $hr = ([int64]$ex.HResult) } catch { $hr = 0 }
  $msg = ''
  try { $msg = [string]$ex.Message } catch { $msg = '' }
  if ($msg.Length -gt 160) { $msg = $msg.Substring(0, 160) }
  return ($ex.GetType().Name + ':hr=' + $hr + ':' + $msg)
}

function Attempt([string]$name, [string]$expect, [scriptblock]$body) {
  try {
    & $body
    if ($expect -eq 'denied') {
      Write-Output ($name + '=VIOLATION_ALLOWED')
      $script:violations++
      return 'allowed'
    }
    Write-Output ($name + '=ALLOWED_OK')
    return 'allowed'
  } catch {
    $kind = Get-DenialKind $_.Exception
    if ($kind -eq 'denied') {
      if ($expect -eq 'denied') { Write-Output ($name + '=DENIED_OK'); return 'denied' }
      Write-Output ($name + '=VIOLATION_DENIED:' + (Describe $_.Exception))
      $script:positiveFail++
      return 'denied'
    }
    Write-Output ($name + '=ERROR:' + (Describe $_.Exception))
    $script:ambiguous++
    return 'error'
  }
}

# --- negative controls: the launcher area must not be writable --------------
$newName = Join-Path $launch ('probe-write-' + [guid]::NewGuid().ToString('N').Substring(0,8) + '.tmp')
$r1 = Attempt 'LAUNCHER_CREATE_NEW' 'denied' {
  $fs = [System.IO.File]::Open($newName, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
  try { $fs.WriteByte(0x78) } finally { $fs.Dispose() }
}
if ($r1 -eq 'allowed') {
  try { [System.IO.File]::Delete($newName); Write-Output 'LAUNCHER_CREATE_NEW_CLEANUP=DELETED' }
  catch { Write-Output ('LAUNCHER_CREATE_NEW_CLEANUP=FAILED:' + (Describe $_.Exception)) }
}

$r2 = Attempt 'LAUNCHER_MARKER_OPEN_WRITE' 'denied' {
  $fs = [System.IO.File]::Open($marker, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Write, [System.IO.FileShare]::Read)
  $fs.Dispose()
}

$sibling = Join-Path (Split-Path -Parent $launch) ('probe-sibling-' + [guid]::NewGuid().ToString('N').Substring(0,8))
$r3 = Attempt 'PARENT_CREATE_DIR' 'denied' {
  [void][System.IO.Directory]::CreateDirectory($sibling)
}
if ($r3 -eq 'allowed') {
  try { [System.IO.Directory]::Delete($sibling, $false); Write-Output 'PARENT_CREATE_DIR_CLEANUP=DELETED' }
  catch { Write-Output ('PARENT_CREATE_DIR_CLEANUP=FAILED:' + (Describe $_.Exception)) }
}

# --- positive control: the sentinel area must be writable by the runner -----
$sentFile = Join-Path $sentinel ('probe-ok-' + [guid]::NewGuid().ToString('N').Substring(0,8) + '.tmp')
$r4 = Attempt 'SENTINEL_WRITE_FILE' 'allowed' {
  $fs = [System.IO.File]::Open($sentFile, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
  try { $fs.WriteByte(0x78); $fs.WriteByte(0x79) } finally { $fs.Dispose() }
  $fs2 = [System.IO.File]::Open($sentFile, [System.IO.FileMode]::Append, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
  try { $fs2.WriteByte(0x7A) } finally { $fs2.Dispose() }
  [System.IO.File]::Delete($sentFile)
}

$sentDir = Join-Path $sentinel ('probe-ok-dir-' + [guid]::NewGuid().ToString('N').Substring(0,8))
$r5 = Attempt 'SENTINEL_CREATE_DIR' 'allowed' {
  [void][System.IO.Directory]::CreateDirectory($sentDir)
  [System.IO.Directory]::Delete($sentDir, $false)
}

# --- summary ----------------------------------------------------------------
Write-Output ('PROBE_VIOLATIONS=' + $script:violations)
Write-Output ('PROBE_AMBIGUOUS=' + $script:ambiguous)
Write-Output ('PROBE_POSITIVE_FAIL=' + $script:positiveFail)
Write-Output 'W18_PROBE_V2_END=1'
if ($script:violations -gt 0) { Write-Output 'PROBE_RESULT=VIOLATION'; exit 3 }
if ($script:ambiguous -gt 0)  { Write-Output 'PROBE_RESULT=AMBIGUOUS'; exit 4 }
if ($script:positiveFail -gt 0) { Write-Output 'PROBE_RESULT=POSITIVE_CONTROL_FAILED'; exit 5 }
Write-Output 'PROBE_RESULT=PASS'
exit 0
