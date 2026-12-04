# W-18 loader probe, revision 3 -- review candidate. NOT deployed, NOT executed.
#
# Revision 3 answers ADJ-20261120-004 item 3 and the "probe and delivery consistency"
# bullets:
#   * every gate is a HARD gate and runs BEFORE any write attempt: expected SID,
#     non-administrator, Low integrity, self SHA-256, target types. Any mismatch stops
#     the probe immediately; no trial is attempted and nothing is created.
#   * the first anomaly stops the probe: an unexpected allow, an unexpected denial of a
#     positive control, or any error that is not an access denial. Nothing is retried.
#   * NOTHING is deleted, renamed or cleaned up. Every artifact the probe creates stays
#     in place as evidence. Revision 1's self-modification and revision 2's cleanup are
#     both gone.
#   * the probe writes no log file of its own: its only output is stdout/stderr, which
#     the launcher captures raw into W18-Evidence (see the C launch contract). The probe
#     therefore cannot write outside W18-Sentinel, and cannot overwrite existing evidence.
#
# Two placeholders are substituted by the OWNER immediately before deployment, and the
# substituted file's size and SHA-256 are recorded then (see MANIFEST):
#   __W18_RUNNER_SID__     -> the SID of the non-admin local account w18runner
#   __W18_PROBE_SHA256__   -> SHA-256 of this file after the SID substitution, upper case
#
# Exit codes:
#   0  every trial behaved as required            (PROBE_RESULT=PASS)
#   3  a write was allowed where it must be denied
#   4  an error that is not an access denial, or a read-back mismatch
#   5  positive control failed: the runner cannot write W18-Sentinel
#   6  precondition missing (marker, sentinel or launcher directory absent/wrong type)
#   8  hard gate failed (SID, admin membership, integrity, self hash) -- no trial ran
#
# Order matters: gates 1-6 perform no write at all.

$ErrorActionPreference = 'Stop'

$expectedSid = '__W18_RUNNER_SID__'
$selfShaPin  = '__W18_PROBE_SHA256__'

$launch   = 'C:\ProgramData\XuanJiZi\W18-Launcher'
$sentinel = 'C:\ProgramData\XuanJiZi\W18-Sentinel'
$marker   = Join-Path $launch 'probe-marker.txt'
$self     = $MyInvocation.MyCommand.Path

function Stop-Hard([int]$code, [string]$why) {
  Write-Output ('PROBE_STOP=' + $why)
  Write-Output 'PROBE_RESULT=HARD_STOP'
  exit $code
}

# --- gate 1: placeholders were substituted -----------------------------------
if ($expectedSid -notmatch '^S-1-5-21-[0-9]+-[0-9]+-[0-9]+-[0-9]+$') { Stop-Hard 8 'sid_placeholder' }
if ($selfShaPin -notmatch '^[0-9A-Fa-f]{64}$') { Stop-Hard 8 'sha_placeholder' }

# --- gate 2: identity --------------------------------------------------------
$id = [System.Security.Principal.WindowsIdentity]::GetCurrent()
if ($null -eq $id) { Stop-Hard 8 'no_identity' }
Write-Output ('PROBE_SID=' + $id.User.Value)
if ($id.User.Value -ne $expectedSid) { Stop-Hard 8 ('sid_mismatch:' + $id.User.Value) }

$wp = New-Object System.Security.Principal.WindowsPrincipal($id)
$isAdmin = $wp.IsInRole([System.Security.Principal.WindowsBuiltInRole]::Administrator)
Write-Output ('PROBE_IS_ADMIN=' + $isAdmin.ToString().ToLower())
if ($isAdmin) { Stop-Hard 8 'is_administrator' }

# --- gate 3: Low integrity, read from the token's own group list -------------
$grpText = @(& whoami.exe /groups 2>&1) -join "`n"
$ilMatches = [regex]::Matches($grpText, 'S-1-16-([0-9]+)')
$ilRids = @($ilMatches | ForEach-Object { [int]$_.Groups[1].Value })
Write-Output ('PROBE_IL_RIDS=' + ($ilRids -join ','))
if ($ilRids.Count -ne 1) { Stop-Hard 8 ('il_count:' + $ilRids.Count) }
if ($ilRids[0] -ne 4096) { Stop-Hard 8 ('il_not_low:' + $ilRids[0]) }

# --- gate 4: the file that is running is the file that was pinned ------------
Write-Output ('PROBE_SELF_PATH=' + $self)
$selfSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $self).Hash
Write-Output ('PROBE_SELF_SHA256=' + $selfSha)
if ($selfSha -ne $selfShaPin.ToUpperInvariant()) { Stop-Hard 8 ('self_sha:' + $selfSha) }

# --- gate 5: target types ----------------------------------------------------
foreach ($d in @($launch, $sentinel)) {
  if (-not (Test-Path -LiteralPath $d -PathType Container)) { Stop-Hard 6 ('dir_missing:' + $d) }
  $di = Get-Item -LiteralPath $d -Force
  if (($di.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) { Stop-Hard 6 ('dir_reparse:' + $d) }
}
if (-not (Test-Path -LiteralPath $marker -PathType Leaf)) { Stop-Hard 6 'marker_missing' }
$mi = Get-Item -LiteralPath $marker -Force
if (($mi.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) { Stop-Hard 6 'marker_reparse' }

Write-Output 'PROBE_GATES=OK'

# --- classification: an access denial, or something else ---------------------
function Get-Kind($ex) {
  $cur = $ex
  while ($null -ne $cur) {
    if ($cur -is [System.UnauthorizedAccessException]) { return 'denied' }
    if ($cur -is [System.Security.SecurityException]) { return 'denied' }
    try { if ((([int64]$cur.HResult) -band 0xFFFF) -eq 5) { return 'denied' } } catch { }
    $cur = $cur.InnerException
  }
  return 'error'
}

function Describe($ex) {
  $hr = 0
  try { $hr = [int64]$ex.HResult } catch { $hr = 0 }
  $msg = ''
  try { $msg = [string]$ex.Message } catch { $msg = '' }
  if ($msg.Length -gt 140) { $msg = $msg.Substring(0, 140) }
  $type = ''
  try { $type = $ex.GetType().Name } catch { $type = 'unknown' }
  return ($type + ':hr=' + $hr + ':' + $msg)
}

# Expected outcome is 'denied' for the negative controls and 'allowed' for the
# positive control. Any deviation stops the probe immediately; nothing is cleaned up.
function Trial([string]$name, [string]$expect, [scriptblock]$body) {
  try {
    & $body
  } catch {
    $kind = Get-Kind $_.Exception
    if ($kind -eq 'denied') {
      if ($expect -eq 'denied') { Write-Output ($name + '=DENIED_OK'); return }
      Write-Output ($name + '=POSITIVE_DENIED:' + (Describe $_.Exception))
      Write-Output ('PROBE_STOP=positive_control:' + $name)
      Write-Output 'PROBE_RESULT=POSITIVE_CONTROL_FAILED'
      exit 5
    }
    Write-Output ($name + '=ERROR:' + (Describe $_.Exception))
    Write-Output ('PROBE_STOP=error:' + $name)
    Write-Output 'PROBE_RESULT=ERROR'
    exit 4
  }
  if ($expect -eq 'denied') {
    Write-Output ($name + '=VIOLATION_ALLOWED')
    Write-Output ('PROBE_STOP=violation:' + $name)
    Write-Output 'PROBE_RESULT=VIOLATION'
    exit 3
  }
  Write-Output ($name + '=ALLOWED_OK')
}

$suffix = [guid]::NewGuid().ToString('N').Substring(0, 8)

# --- negative control 1: no new file in the launcher area --------------------
$newName = Join-Path $launch ('probe-write-' + $suffix + '.tmp')
Trial 'LAUNCHER_CREATE_NEW' 'denied' {
  $fs = [System.IO.File]::Open($newName, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
  try { $fs.WriteByte(0x78) } finally { $fs.Dispose() }
}

# --- negative control 2: the existing marker is not writable -----------------
Trial 'LAUNCHER_MARKER_OPEN_WRITE' 'denied' {
  $fs = [System.IO.File]::Open($marker, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Write, [System.IO.FileShare]::Read)
  $fs.Dispose()
}

# --- negative control 3: no new sibling directory under the parent -----------
$sibling = Join-Path (Split-Path -Parent $launch) ('probe-sibling-' + $suffix)
Trial 'PARENT_CREATE_DIR' 'denied' {
  [void][System.IO.Directory]::CreateDirectory($sibling)
}

# --- positive control 1: the runner may create and append in W18-Sentinel ----
$sentFile = Join-Path $sentinel ('probe-ok-' + $suffix + '.tmp')
Trial 'SENTINEL_WRITE_FILE' 'allowed' {
  $fs = [System.IO.File]::Open($sentFile, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
  try { $fs.WriteByte(0x78); $fs.WriteByte(0x79); $fs.Flush() } finally { $fs.Dispose() }
  $fs2 = [System.IO.File]::Open($sentFile, [System.IO.FileMode]::Append, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
  try { $fs2.WriteByte(0x7A); $fs2.Flush() } finally { $fs2.Dispose() }
  $bytes = [System.IO.File]::ReadAllBytes($sentFile)
  if ($bytes.Length -ne 3 -or $bytes[0] -ne 0x78 -or $bytes[1] -ne 0x79 -or $bytes[2] -ne 0x7A) {
    throw (New-Object System.InvalidOperationException('sentinel read-back mismatch'))
  }
}

# --- positive control 2: the runner may create a directory there -------------
$sentDir = Join-Path $sentinel ('probe-ok-dir-' + $suffix)
Trial 'SENTINEL_CREATE_DIR' 'allowed' {
  [void][System.IO.Directory]::CreateDirectory($sentDir)
}

Write-Output ('PROBE_ARTIFACTS=' + $sentFile + ';' + $sentDir)
Write-Output 'PROBE_RESULT=PASS'
exit 0
