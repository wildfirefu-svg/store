# Review candidate. Payloads are data; never invoke either output.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$ownerSid = 'S-1-5-21-3332233635-447149748-3300521886-500'
$root = 'C:\Users\Administrator\XJZ-Staging'
$source = 'G:\project\agent\docs\superpowers\specs\2026-11-20-w18-probe-request\v7'
$utf8 = [Text.UTF8Encoding]::new($false, $true)
$files = @(
    [ordered]@{ path="$root\owner-parent-v3.ps1"; state='not_created'; bytes=$null; sha256=$null }
    [ordered]@{ path="$root\w18-readback-v3.ps1"; state='not_created'; bytes=$null; sha256=$null }
)
$pins = @(
    @(29816,'F44B8BFB5F294B804561AAF1DDBAC1FD94DF3402C0DA0CDD3C8AB526AF2DD8FD'),
    @(51107,'15584E39B37115D8DA843C67C6E6E105670DBF416E7121ABE78D3CD5E508C07A')
)

function Get-Digest([byte[]]$data) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try { return [BitConverter]::ToString($sha.ComputeHash($data)).Replace('-','') }
    finally { $sha.Dispose() }
}
function Read-SourceLines([string]$leaf,[string]$pin) {
    $raw = [IO.File]::ReadAllBytes([IO.Path]::Combine($source,$leaf))
    if ((Get-Digest $raw) -cne $pin) { throw "source identity: $leaf" }
    $s = $utf8.GetString($raw)
    if (($raw.Length -ge 3 -and $raw[0] -eq 0xEF -and $raw[1] -eq 0xBB -and $raw[2] -eq 0xBF) -or $s.Contains([string][char]13)) { throw "encoding: $leaf" }
    return ,($s.Split([char]10))
}
function Assert-Directory([string]$path,[string]$expected) {
    $attr = [IO.File]::GetAttributes($path)
    if (!($attr -band [IO.FileAttributes]::Directory) -or ($attr -band [IO.FileAttributes]::ReparsePoint)) {
        throw "directory type: $path"
    }
    $parts = [Security.AccessControl.AccessControlSections]'Owner,Group,Access'
    $acl = [IO.Directory]::GetAccessControl($path,$parts)
    $ref = [Security.AccessControl.RawSecurityDescriptor]::new($expected)
    if ($acl.GetSecurityDescriptorSddlForm($parts) -cne $ref.GetSddlForm($parts)) { throw "ACL: $path" }
}

$streams = @($null,$null)
$created = [Collections.Generic.List[string]]::new()
$phase = 'identity'
$failure = $null
try {
    if ($args.Count -ne 0 -or $PSVersionTable.PSEdition -ne 'Desktop' -or ![Environment]::Is64BitProcess) {
        throw 'requires zero arguments and 64-bit Windows PowerShell Desktop'
    }
    $id = [Security.Principal.WindowsIdentity]::GetCurrent()
    if ($id.User.Value -cne $ownerSid -or [Security.Principal.WindowsPrincipal]::new($id).IsInRole(
        [Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'operator' }
    $rows = @(& 'C:\Windows\System32\whoami.exe' /groups /fo csv /nh)
    if ($LASTEXITCODE -ne 0) { throw 'token query' }
    $groups = @($rows | ConvertFrom-Csv -Header GroupName,GroupType,Sid,Attributes)
    $labels = @($groups | Where-Object { $_.Sid -like 'S-1-16-*' })
    if ($labels.Count -ne 1 -or $labels[0].Sid -cne 'S-1-16-8192') { throw 'not Medium' }

    $phase = 'sources'
    $r4 = Read-SourceLines '2026-11-21-w18-owner-account-review-r4.md' '05DBE0F01252B2DF15173A781AC12F0C9F760DF96B50B649E07EFBA7B7B56B11'
    $v3 = Read-SourceLines '2026-11-21-w18-readback-v3-review.md' 'FC419BDAA25F07E6046BA4ADF962F962A998808362D4FE2528CEF9C83B55BEC6'
    $r3 = Read-SourceLines '2026-11-21-w18-owner-account-review-r3.md' '9DB71ABBF1816CC851DF75F69D17E37FAF4E851741BC631876090459920B0E46'
    $payload = @(
        $utf8.GetBytes(($r4[115..637] -join [char]10)),
        $utf8.GetBytes((($v3[35..446] + $r3[72..129] + $v3[471..954]) -join [char]10))
    )
    for ($i=0; $i -lt 2; $i++) {
        if ($payload[$i].Length -ne $pins[$i][0] -or (Get-Digest $payload[$i]) -cne $pins[$i][1]) {
            throw "output identity: $i"
        }
    }
    $phase = 'destination'
    $drive = [IO.DriveInfo]::new('C')
    if ($drive.DriveType -ne 'Fixed' -or $drive.DriveFormat -cne 'NTFS') { throw 'volume' }
    $ti = 'S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464'
    Assert-Directory 'C:\' "O:${ti}G:${ti}D:PAI(A;;LC;;;AU)(A;OICIIO;SDGXGWGR;;;AU)(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x1200a9;;;BU)"
    Assert-Directory 'C:\Users' 'O:SYG:SYD:PAI(A;OICIIO;GXGR;;;WD)(A;;0x1200a9;;;WD)(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;;0x1200a9;;;BU)(A;OICIIO;GXGR;;;BU)'
    $domain = $ownerSid.Substring(0,$ownerSid.LastIndexOf('-'))
    Assert-Directory 'C:\Users\Administrator' "O:SYG:SYD:PAI(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;FA;;;$ownerSid)(A;;LO;;;$domain-1000)"
    Assert-Directory $root "O:${ownerSid}G:$domain-513D:P(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;;0x1200ab;;;$ownerSid)(A;OIIO;0x12019f;;;$ownerSid)"
    if ([IO.Directory]::GetFileSystemEntries($root).Length -ne 0) { throw 'destination not empty' }

    for ($i=0; $i -lt 2; $i++) {
        $phase = "create:$i"
        $files[$i].state = 'creation_unknown'
        $streams[$i] = [IO.FileStream]::new($files[$i].path,[IO.FileMode]::CreateNew,
            [IO.FileAccess]::ReadWrite,[IO.FileShare]::None)
        $created.Add($files[$i].path)
        $files[$i].state = 'created_unverified'
        $phase = "write:$i"
        $streams[$i].Write($payload[$i],0,$payload[$i].Length)
        $streams[$i].Flush($true)
    }
    for ($i=0; $i -lt 2; $i++) {
        $phase = "readback:$i"
        $f = $streams[$i]
        $files[$i].bytes = $f.Length
        if ($f.Length -ne $pins[$i][0]) { throw 'readback length' }
        $actual = [byte[]]::new($payload[$i].Length)
        $f.Position = 0
        $off = 0
        while ($off -lt $actual.Length) {
            $n = $f.Read($actual,$off,$actual.Length-$off)
            if ($n -eq 0) { throw 'unexpected EOF' }
            $off += $n
        }
        $files[$i].sha256 = Get-Digest $actual
        if ($files[$i].sha256 -cne $pins[$i][1]) { throw 'readback digest' }
        for ($j=0; $j -lt $actual.Length; $j++) {
            if ($actual[$j] -ne $payload[$i][$j]) { throw 'readback bytes' }
        }
        $files[$i].state = 'verified'
    }
} catch { $failure = $_.Exception.Message }
finally {
    for ($i=1; $i -ge 0; $i--) {
        if ($null -ne $streams[$i]) {
            try { $streams[$i].Dispose() }
            catch { if ($null -eq $failure) { $phase = "close:$i"; $failure = $_.Exception.Message } }
        }
    }
}
if ($null -eq $failure) { $phase = 'complete' }
[ordered]@{ ok=($null -eq $failure); phase=$phase; error=$failure; files=$files; created=$created.ToArray() } |
    ConvertTo-Json -Compress -Depth 5
if ($null -ne $failure) { exit 1 }
exit 0

# SIG # Begin signature block
# MIIHawYJKoZIhvcNAQcCoIIHXDCCB1gCAQExDzANBglghkgBZQMEAgEFADB5Bgor
# BgEEAYI3AgEEoGswaTA0BgorBgEEAYI3AgEeMCYCAwEAAAQQH8w7YFlLCE63JNLG
# KX7zUQIBAAIBAAIBAAIBAAIBADAxMA0GCWCGSAFlAwQCAQUABCAdhk0Ka/P97sUs
# m9xz7pdfG+fMvrAS30lYyNTj/DmTqqCCBEgwggREMIICrKADAgECAhAlWDvLc+JA
# lEwMwrxUGBTgMA0GCSqGSIb3DQEBCwUAMDMxMTAvBgNVBAMMKFh1YW5KaVppIFBl
# cnNvbmFsIFNpZ25pbmcgUGlsb3QgMjAyNjExMjMwHhcNMjYxMTIzMDgxMDM5WhcN
# MjYxMjIzMDgyMDM4WjAzMTEwLwYDVQQDDChYdWFuSmlaaSBQZXJzb25hbCBTaWdu
# aW5nIFBpbG90IDIwMjYxMTIzMIIBojANBgkqhkiG9w0BAQEFAAOCAY8AMIIBigKC
# AYEA4C/oXmXEMUGGtgO0/uiEXNbdJxukalo25GlzvUukkkrcoPQ+cbgyvh72QpvW
# zabQA2XQdqQ3NsP8lTHTFpvM/P31WfoMRD0zsx/yMkZuA8uQruYfwpnpaMuNC8p1
# 29CxGbmlwy+cVfFG50BVz5UFv1eff5OYBjY4UqK9RfaexkJIoIShMAiHP5yl3OPi
# ifh5GOjRun8f+zqXU0ajo9e17unPvJ748gxRwqSuINBEMZ1+ZezigzztUdpx7lXW
# XGg+cmttDwZrQVzUpS5Sxzht/2uU3DHIkPHeoOEAFD/VrFJyJedHFjeFjOY6vKTw
# oQIDZS86ervZ14YKySyjZU+S6n55Zt1P/DaBplVv+/CqhTwPPpqxzhOxkPlpJ111
# qKAT3zXo9hCnBGgQySWPBKJYPS4BZ2aUhXQ1nZEFSgdMjrfjkjYwXXQY5l+qudJx
# /o3n1Lo1frKjbh20j7O/0IO61LpMBspE5S9ANLJcUXxVrxjNRHcUdhliDxW728fb
# ZA+NAgMBAAGjVDBSMA4GA1UdDwEB/wQEAwIHgDAMBgNVHRMBAf8EAjAAMBMGA1Ud
# JQQMMAoGCCsGAQUFBwMDMB0GA1UdDgQWBBTwJdMsbi16ozwjOtHjgNJaISIFJjAN
# BgkqhkiG9w0BAQsFAAOCAYEA1ONKCV9I3FG1GJ6Bwmnm8XAZ/w/OMc+h4hFtX5CG
# YOxNMuPTWYs41fZYm0YJ6bZYT3TA+qNKoHI02AmF+Wl6M85yCU2PNPbbwW1dQFpd
# txGeIW4/5+E1IR0zBGgarrzWNC+0xxgpLQ6N+LH7u1hG021s5FgqBAgBY9+HU7NQ
# Y928Y+EWfjhN04/Skea8chymY6w5y23jl1Vflw8vwNsMiGLsyOvXJDJfE+EE+wfJ
# /fLAwfAdc/hQ0bp0ZODmqyD2ysHWMTJTCdDECa3I5bgMXED6SgA7yhwpJ5PIPpRg
# yR6g9u9dc/513FcNv6x+H69iiqrm+SdmDonMFW69Dg5Rv86DMjjMP/1t5fUToqPR
# xjqVneq6jYi3/zFw6WxJgeBUs8xNlzJXJVIYzfQmBCqM2eGLp0hYJXf0xBoX3aMb
# E965bQS19jQhH4JeFw/nkxJla1ByK2WrvV6cHBoSOboiTcQYxaywoBft8BDK3ANe
# 50XDBg1tdIGSjjwkb/s1xrsJMYICeTCCAnUCAQEwRzAzMTEwLwYDVQQDDChYdWFu
# SmlaaSBQZXJzb25hbCBTaWduaW5nIFBpbG90IDIwMjYxMTIzAhAlWDvLc+JAlEwM
# wrxUGBTgMA0GCWCGSAFlAwQCAQUAoIGEMBgGCisGAQQBgjcCAQwxCjAIoAKAAKEC
# gAAwGQYJKoZIhvcNAQkDMQwGCisGAQQBgjcCAQQwHAYKKwYBBAGCNwIBCzEOMAwG
# CisGAQQBgjcCARUwLwYJKoZIhvcNAQkEMSIEIL41itywD52sYljosGcr5SLth4Co
# FkhXLOfQs06IMy4lMA0GCSqGSIb3DQEBAQUABIIBgFvISIoaSznUaPZYUkx+n5W8
# 4TH8IlOxm4llj3eTp4jlh2D3H5wZcFoEpR97rwQ66vPQz0muMXX/2fUmg5OZ0ugm
# qceXbJ+0zTjrA9oRBPVXz+DH20Oz9+aM0sCAZqxwP6ktUeA1PtZHgOGYsvjBPn2r
# puVccqwBxOEm8zAhpMABjWbbl7JdR2S4gTTBGsB+0Q1Eo+J0wTEVc0zSaq6ubVab
# 4HG2VKDD7utHMFwXPsc7/M5W8LwtnyuNTobF5uarLMyyVslsS1TrOnO6MOhVTUNX
# /c12u3x7SmBZgMp4/XNN/ongv9he3bEzDOHmU4qGJWtmnYh5V6c705ZwoWfe3KXr
# zPvOjVmwOH3a7xLiwQTJpXWrjlkpgrY9KgFSlrZTScuBmDiU3OEDqmWEAlBiwCrK
# f9KD5cS3ehsy8/LuRmTE1CF4v8bsbtwjrd52tOTJG1oObamgLtfVjTmCw6KjaDpx
# r34kxikB4fryutPEyN5jc46f6M8IwCFoDQr7nLnX5w==
# SIG # End signature block
