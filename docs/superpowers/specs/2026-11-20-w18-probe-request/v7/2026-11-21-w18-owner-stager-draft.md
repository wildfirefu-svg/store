# W-18 机主暂存器草案（仅送审，禁止执行）

2026-11-21。对应 ADJ-20261121-011；仅消费机主同一窗口内的两个 byte[]，不接受任意路径。不提供启动父端的命令。成功仅表示暂存完成，不代表账号创建或读回通过。本文不是新的执行许可。

**待裁边界：** 下列 Add-Type 是暂存器自己的编译/加载，并非 011 披露的读回子端 Add-Type。Windows PowerShell 5.1 编译器及 TEMP/TMP 活动、暂存器本身如何封装与加载，须由裁定方明确限定后才可提交；不要复制围栏执行或规避签名策略。沿用 011：首次提交即消费，任何失败留现场、不重试、不覆盖、不删除。目录/文件哈希、ACL 和目录成员只是检查时点的证据，不对抗另一名管理员并发替换。部署前应确认父目录不允许不受信主体删除/替换目标子项。

```powershell
& {
    $ErrorActionPreference = 'Stop'
    Set-StrictMode -Version 2
    $root = 'C:\ProgramData\W18-Owner-20261121'
    $phase = 'preflight'
    function Hash([byte[]]$bytes) {
        $h = [Security.Cryptography.SHA256]::Create()
        try { [BitConverter]::ToString($h.ComputeHash($bytes)).Replace('-','') }
        finally { $h.Dispose() }
    }
    function Verify-SD($path, $expected) {
        $parts = [Security.AccessControl.AccessControlSections]'Owner,Access'
        $actual = Get-Acl -LiteralPath $path -ErrorAction Stop
        if ($actual.GetSecurityDescriptorSddlForm($parts) -cne
            $expected.GetSecurityDescriptorSddlForm($parts)) { throw "SD mismatch: $path" }
        if (([IO.File]::GetAttributes($path) -band [IO.FileAttributes]::ReparsePoint) -ne 0) {
            throw "reparse point: $path"
        }
    }
    try {
        $exe = (Get-Process -Id $PID).Path
        if ($exe -ine 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe' -or
            -not [Environment]::Is64BitProcess -or $PSVersionTable.PSVersion.ToString() -ne '5.1.19041.7181' -or
            (Get-FileHash -LiteralPath $exe).Hash -ne '9785001B0DCF755EDDB8AF294A373C0B87B2498660F724E76C4D53F9C217C7A3') { throw 'host' }
        $me = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
        if (-not $me.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'not elevated' }
        $items = @(
            @{ Name='owner-parent-v3.ps1'; Bytes=$w18ParentBytes; Len=29816; Pin='F44B8BFB5F294B804561AAF1DDBAC1FD94DF3402C0DA0CDD3C8AB526AF2DD8FD' },
            @{ Name='w18-readback-v3.ps1'; Bytes=$w18ChildBytes; Len=51107; Pin='15584E39B37115D8DA843C67C6E6E105670DBF416E7121ABE78D3CD5E508C07A' }
        )
        foreach ($i in $items) {
            if ($i.Bytes -isnot [byte[]] -or $i.Bytes.Length -ne $i.Len -or (Hash $i.Bytes) -ne $i.Pin) { throw 'input pin' }
        }
        foreach ($p in 'C:\','C:\ProgramData') {
            if (([IO.File]::GetAttributes($p) -band [IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'ancestor' }
        }
        if (@(Get-LocalUser | Where-Object Name -ieq 'w18runner').Count -or
            @(Get-CimInstance Win32_UserAccount -Filter "LocalAccount=True AND Name='w18runner'").Count) { throw 'account exists' }
        if (@(Get-ChildItem -LiteralPath 'C:\ProgramData' -Force | Where-Object Name -ieq 'W18-Owner-20261121').Count) { throw 'root exists' }
        $ds = [Security.AccessControl.DirectorySecurity]::new()
        $ds.SetSecurityDescriptorSddlForm('O:BAD:P(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x1200a9;;;BU)')
        $fs = [Security.AccessControl.FileSecurity]::new()
        $fs.SetSecurityDescriptorSddlForm('O:BAD:P(A;;FA;;;SY)(A;;FA;;;BA)(A;;0x1200a9;;;BU)')
        $phase = 'compile-stager-only'
        if ('W18OwnerStage011' -as [type]) { throw 'type already loaded' }
        Add-Type -TypeDefinition @'
using System;
using System.ComponentModel;
using System.Runtime.InteropServices;
public static class W18OwnerStage011 {
    [StructLayout(LayoutKind.Sequential)]
    private struct SA { public int size; public IntPtr sd; public int inherit; }
    [DllImport("kernel32.dll", CharSet=CharSet.Unicode, ExactSpelling=true, SetLastError=true)]
    private static extern bool CreateDirectoryW(string path, ref SA attributes);
    public static void CreateRoot(byte[] descriptor) {
        var pin = GCHandle.Alloc(descriptor, GCHandleType.Pinned);
        try {
            var sa = new SA { size=Marshal.SizeOf(typeof(SA)), sd=pin.AddrOfPinnedObject(), inherit=0 };
            if (!CreateDirectoryW(@"C:\ProgramData\W18-Owner-20261121", ref sa))
                throw new Win32Exception(Marshal.GetLastWin32Error());
        } finally { pin.Free(); }
    }
}
'@
        $phase = 'create-root'
        [W18OwnerStage011]::CreateRoot($ds.GetSecurityDescriptorBinaryForm())
        Verify-SD $root $ds
        foreach ($i in $items) {
            $phase = $i.Name
            $p = [IO.Path]::Combine($root,$i.Name)
            $s = [IO.FileStream]::new($p,[IO.FileMode]::CreateNew,[Security.AccessControl.FileSystemRights]::Write,
                [IO.FileShare]::None,4096,[IO.FileOptions]::None,$fs)
            try { $s.Write($i.Bytes,0,$i.Bytes.Length); $s.Flush($true) } finally { $s.Dispose() }
            Verify-SD $p $fs
            $streams = @(Get-Item -LiteralPath $p -Stream '*' -ErrorAction Stop)
            if ($streams.Count -ne 1 -or $streams[0].Stream -cne ':$DATA') { throw 'unexpected stream inventory' }
            $back = [IO.File]::ReadAllBytes($p)
            if ($back.Length -ne $i.Len -or (Hash $back) -ne $i.Pin) { throw 'readback identity' }
            for ($j=0; $j -lt $back.Length; $j++) { if ($back[$j] -ne $i.Bytes[$j]) { throw 'byte mismatch' } }
            Write-Output ("STAGED={0} BYTES={1} SHA256={2}" -f $i.Name,$back.Length,$i.Pin)
        }
        $phase = 'closeout'
        $names = @([IO.Directory]::GetFileSystemEntries($root) | ForEach-Object { [IO.Path]::GetFileName($_) })
        if ($names.Count -ne 2 -or $names -cnotcontains $items[0].Name -or $names -cnotcontains $items[1].Name) { throw 'root contents' }
        'STAGE_RESULT=PASS'
    } catch {
        Write-Output ("STAGE_RESULT=FAIL PHASE={0} ERROR={1}" -f $phase,$_.Exception.Message)
        throw
    }
}
```

静态复审关注点：目标已存在时 CreateDirectoryW 返回失败且不采用原目录；CreateNew 拒绝文件覆盖；目录和文件均传入最终 SD 而非事后 Set-Acl。SD、流清单、长度、SHA 或逐字节检查失败均无清理路径。临时编译活动不能据两文件清单声称为零；真实加载、权限、读回与错误路径均 NOT_MEASURED。
