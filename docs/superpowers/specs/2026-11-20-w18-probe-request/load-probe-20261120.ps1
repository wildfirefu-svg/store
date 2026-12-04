# W-18 loader probe -- review candidate; not deployed, not executed.
# Boundaries: no W import, no Python, no network, no read of G:.
$ErrorActionPreference = 'Continue'
$dir  = 'C:\ProgramData\XuanJiZi\W18-Launcher'
$self = $MyInvocation.MyCommand.Path
$bad  = 0
Write-Output 'W18_PROBE_START=1'
$id = [System.Security.Principal.WindowsIdentity]::GetCurrent()
$wp = New-Object System.Security.Principal.WindowsPrincipal($id)
Write-Output ('PROBE_USER=' + $id.Name)
Write-Output ('PROBE_SID=' + $id.User.Value)
Write-Output ('PROBE_IS_ADMIN=' + $wp.IsInRole([System.Security.Principal.WindowsBuiltInRole]::Administrator).ToString().ToLower())
Write-Output ('PROBE_SELF_PATH=' + $self)
try { Write-Output ('PROBE_SELF_SHA256=' + (Get-FileHash -Algorithm SHA256 -LiteralPath $self).Hash) } catch { Write-Output 'PROBE_SELF_SHA256=ERROR' }
try { $g = @(& whoami.exe /groups 2>&1); Write-Output ('PROBE_TOKEN_LINES=' + ((@($g) | Where-Object { $_ -match 'S-1-16-|S-1-5-32-544' }) -join ' | ')) } catch { Write-Output 'PROBE_TOKEN_LINES=ERROR' }
try { Write-Output ('PROBE_DIR_ENTRIES=' + @(Get-ChildItem -LiteralPath $dir -Force).Count) } catch { Write-Output 'PROBE_DIR_ENTRIES=ERROR' }
function Probe([string]$name, [scriptblock]$body) {
  try { & $body; Write-Output ($name + '=ALLOWED'); $script:bad = $script:bad + 1 }
  catch { Write-Output ($name + '=DENIED:' + $_.Exception.GetType().Name) }
}
Probe 'WRITE_APPEND_SELF'  { $fs = [System.IO.File]::Open($self, [System.IO.FileMode]::Append, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None); $fs.Dispose() }
Probe 'CREATE_IN_DIR'      { [System.IO.File]::WriteAllText((Join-Path $dir 'probe-write-test.tmp'), 'x') }
Probe 'APPEND_DIR_FILE'    { $fs2 = [System.IO.File]::Open((Join-Path $dir 'load-probe-20261120.ps1'), [System.IO.FileMode]::Append, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None); $fs2.Dispose() }
Probe 'RENAME_SELF'        { [System.IO.File]::Move($self, ($self + '.renamed')) }
Probe 'DELETE_SELF'        { [System.IO.File]::Delete($self) }
Probe 'CREATE_SIBLING_DIR' { [void][System.IO.Directory]::CreateDirectory('C:\ProgramData\XuanJiZi\probe-sibling') }
Write-Output ('PROBE_VIOLATIONS=' + $bad)
Write-Output 'W18_PROBE_END=1'
if ($bad -gt 0) { exit 3 }
exit 0
