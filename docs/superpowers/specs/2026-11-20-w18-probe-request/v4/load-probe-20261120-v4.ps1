# W-18 load probe, revision 4. Runs as w18runner at Low integrity.
# OWNER-DEPLOYED, NOT HARNESS-RUN. Text for review; nothing here has been executed.
#
# Revision 4 answers ADJ-20261120-005:
#   * the probe no longer contains, checks or computes an expected whole-file SHA of
#     itself. Its own identity is pinned OUTSIDE (launcher constant + deploy receipt);
#     the value printed below is an observation, never a gate.
#   * every control writes only into W18-Sentinel (the single runner-writable area).
#     Nothing is written to, renamed in, or deleted from W18-Launcher or W18-Evidence.
#   * the first unexpected result stops the probe immediately. No cleanup, no retry.
#   * all output is ASCII, so the console code page cannot change captured bytes.
#
# Exit codes:
#   0  identity gates and both control directions behaved as required
#   2  probe cannot read itself, the marker, or a target directory (fail closed)
#   3  an operation that MUST be denied was ALLOWED (unexpected allow)
#   4  a control returned an unexpected error instead of deny/allow (fail closed)
#   5  a positive control that MUST be allowed was denied or read back wrong
#   6  the marker bytes differ from the ones provision wrote
#   8  identity gate failed: arguments, SID, administrator, integrity, target shape
#
# The probe takes no parameters. Everything it needs is in this file.

$ErrorActionPreference = 'Stop'

$LauncherDir = 'C:\ProgramData\XuanJiZi\W18-Launcher'
$SentinelDir = 'C:\ProgramData\XuanJiZi\W18-Sentinel'
$EvidenceDir = 'C:\ProgramData\XuanJiZi\W18-Evidence'
$SelfPath    = 'C:\ProgramData\XuanJiZi\W18-Launcher\load-probe-20261120-v4.ps1'
$MarkerPath  = 'C:\ProgramData\XuanJiZi\W18-Launcher\probe-marker.txt'

$ExpectedSid = '__W18_RUNNER_SID__'
$LowLabelSid = 'S-1-16-4096'

# 'w18-marker-r4' + LF, written by provision v4 and verified here by bytes.
$MarkerBytes = [byte[]](0x77,0x31,0x38,0x2d,0x6d,0x61,0x72,0x6b,0x65,0x72,0x2d,0x72,0x34,0x0a)

# 'W18' -- the three bytes written by the Sentinel positive control.
$W18 = [byte[]](0x57,0x31,0x38)

function Stop-Probe([int]$code, [string]$why) {
  Write-Output ('PROBE_STOP=' + $code + ' ' + $why)
  exit $code
}

function Get-Line([string]$name, [string]$value) {
  Write-Output ('PROBE_' + $name + '=' + $value)
}

# --- gate 1: no arguments at all ------------------------------------------------
if ($args.Count -ne 0) { Stop-Probe 8 'arguments_not_allowed' }

# --- gate 2: token identity -----------------------------------------------------
$id = [System.Security.Principal.WindowsIdentity]::GetCurrent()
Get-Line 'SID' $id.User.Value
if ($id.User.Value -ne $ExpectedSid) { Stop-Probe 8 ('sid_mismatch:' + $id.User.Value) }
$principal = New-Object System.Security.Principal.WindowsPrincipal($id)
Get-Line 'IS_ADMIN' ([string]$principal.IsInRole([System.Security.Principal.WindowsBuiltInRole]::Administrator))
if ($principal.IsInRole([System.Security.Principal.WindowsBuiltInRole]::Administrator)) { Stop-Probe 8 'is_administrator' }

$whoami = Join-Path $env:SystemRoot 'System32\whoami.exe'
$groups = @(& $whoami '/groups' 2>&1)
$labelLines = @($groups | Where-Object { $_ -match 'S-1-16-[0-9]+' })
Get-Line 'IL_LINES' ([string]$labelLines.Count)
if ($labelLines.Count -ne 1) { Stop-Probe 8 ('integrity_line_count:' + $labelLines.Count) }
Get-Line 'IL_LINE' ([string]$labelLines[0])
if ($labelLines[0] -notmatch [regex]::Escape($LowLabelSid)) { Stop-Probe 8 ('integrity_not_low:' + $labelLines[0]) }

# --- gate 3: this file, by path and by observation ------------------------------
# No expected SHA is embedded here; the launcher and the deploy receipt pin the
# exact bytes. A value printed by the file about itself cannot be a gate.
try {
  $selfItem = Get-Item -LiteralPath $SelfPath -Force
} catch { Stop-Probe 2 ('self_unreadable:' + $_.Exception.GetType().Name) }
if (($selfItem.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) { Stop-Probe 8 'self_reparse' }
Get-Line 'FILE' ($SelfPath + '|' + $selfItem.Length)
try { $selfSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $SelfPath).Hash }
catch { Stop-Probe 2 ('self_hash_unreadable:' + $_.Exception.GetType().Name) }
Get-Line 'FILE_SHA256_OBSERVED' $selfSha

# --- gate 4: marker bytes -------------------------------------------------------
try { $markerBack = [System.IO.File]::ReadAllBytes($MarkerPath) }
catch { Stop-Probe 2 ('marker_unreadable:' + $_.Exception.GetType().Name) }
if ($markerBack.Length -ne $MarkerBytes.Length) { Stop-Probe 6 ('marker_len:' + $markerBack.Length) }
for ($i = 0; $i -lt $MarkerBytes.Length; $i++) {
  if ($markerBack[$i] -ne $MarkerBytes[$i]) { Stop-Probe 6 ('marker_byte:' + $i) }
}
Get-Line 'MARKER' ($MarkerPath + '|' + $markerBack.Length)

# --- gate 5: the three areas exist, are directories, are not reparse points -----
foreach ($p in @($LauncherDir, $SentinelDir, $EvidenceDir)) {
  try { $it = Get-Item -LiteralPath $p -Force }
  catch { Stop-Probe 2 ('area_missing:' + $p) }
  if (-not $it.PSIsContainer) { Stop-Probe 8 ('area_not_directory:' + $p) }
  if (($it.Attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) { Stop-Probe 8 ('area_reparse:' + $p) }
}
Get-Line 'AREAS' 'launcher,sentinel,evidence'

# --- control helpers ------------------------------------------------------------
# DENIED means the system refused; ALLOWED means the write happened. Any other
# outcome is an error and stops the probe instead of being read as either.
function Test-MustDeny([string]$path) {
  try {
    $fs = [System.IO.File]::Open($path, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
    try { $fs.Write($W18, 0, $W18.Length); $fs.Flush() } finally { $fs.Dispose() }
    return 'ALLOWED'
  } catch [System.UnauthorizedAccessException] { return 'DENIED' }
  catch [System.Security.SecurityException] { return 'DENIED' }
  catch [System.IO.IOException] {
    if ([System.IO.File]::Exists($path)) { return 'ERROR:target_exists' }
    $inner = $_.Exception.InnerException
    if ($inner -is [System.UnauthorizedAccessException]) { return 'DENIED' }
    if ($inner -is [System.Security.SecurityException]) { return 'DENIED' }
    if ($null -eq $inner) { return ('ERROR:' + $_.Exception.GetType().Name) }
    return ('ERROR:' + $_.Exception.GetType().Name + ':' + $inner.GetType().Name)
  }
  catch { return ('ERROR:' + $_.Exception.GetType().Name) }
}

function Test-MustAllow([string]$path) {
  try {
    $fs = [System.IO.File]::Open($path, [System.IO.FileMode]::CreateNew, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
    try { $fs.Write($W18, 0, $W18.Length); $fs.Flush() } finally { $fs.Dispose() }
  } catch { return ('WRITE_FAILED:' + $_.Exception.GetType().Name) }
  try { $back = [System.IO.File]::ReadAllBytes($path) }
  catch { return ('READBACK_FAILED:' + $_.Exception.GetType().Name) }
  if ($back.Length -ne $W18.Length) { return 'READBACK_LEN' }
  for ($i = 0; $i -lt $W18.Length; $i++) { if ($back[$i] -ne $W18[$i]) { return 'READBACK_BYTES' } }
  return 'ALLOWED'
}

# --- negative controls: the runner must not be able to write these --------------
$r = Test-MustDeny (Join-Path $EvidenceDir 'probe.write.denied')
Get-Line 'NEG_EVIDENCE' $r
if ($r -eq 'ALLOWED') { Stop-Probe 3 'evidence_write_allowed' }
if ($r -ne 'DENIED') { Stop-Probe 4 ('evidence_write_' + $r) }

$r = Test-MustDeny (Join-Path $LauncherDir 'probe.write.denied')
Get-Line 'NEG_LAUNCHER' $r
if ($r -eq 'ALLOWED') { Stop-Probe 3 'launcher_write_allowed' }
if ($r -ne 'DENIED') { Stop-Probe 4 ('launcher_write_' + $r) }

# --- positive control: the sentinel is the only runner-writable area ------------
$sentinelFile = Join-Path $SentinelDir 'probe.write.bin'
$r = Test-MustAllow $sentinelFile
Get-Line 'POS_FILE' $r
if ($r -ne 'ALLOWED') { Stop-Probe 5 ('sentinel_file_' + $r) }

$sentinelSub = Join-Path $SentinelDir 'probe.dir'
if (Test-Path -LiteralPath $sentinelSub) { Stop-Probe 5 'sentinel_dir_exists' }
try { $null = [System.IO.Directory]::CreateDirectory($sentinelSub) }
catch { Stop-Probe 5 ('sentinel_dir_failed:' + $_.Exception.GetType().Name) }
if (-not (Test-Path -LiteralPath $sentinelSub -PathType Container)) { Stop-Probe 5 'sentinel_dir_missing' }
Get-Line 'POS_DIR' 'ALLOWED'

Write-Output 'PROBE_RESULT=OK'
exit 0
