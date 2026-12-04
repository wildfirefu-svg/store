# W-18 方案 C 的实际启动链（修订 3，纸面设计；未编译、未部署、未执行）

日期：2026-11-20。依据 [ADJ-20261120-004](G:/project/agent/docs/handoffs/2026-11-20-w18-v2-provision-and-probe-adjudication.md)：保留 C 方向，仅限设计；本稿只交一份收敛后的启动合同。本文与 [provision v3](G:/project/agent/docs/superpowers/specs/2026-11-20-w18-probe-request/provision-20261120-v3.ps1)、[probe v3](G:/project/agent/docs/superpowers/specs/2026-11-20-w18-probe-request/load-probe-20261120-v3.ps1)、[MANIFEST](G:/project/agent/docs/superpowers/specs/2026-11-20-w18-probe-request/MANIFEST.txt) 是同一套合同。

## 〇、相对修订 2 的变更（逐条对应裁定）

| 裁定点 | 修订 2 的问题 | 修订 3 的做法 |
| --- | --- | --- |
| 第 114 行 `-ExecutionPolicy Bypass` | 改变子进程有效执行策略 | **删除**。子进程命令行只有 `-NoProfile -NonInteractive -File <绝对路径>`，策略仍为机器现行 RemoteSigned，启动区在本地机区（zone 0，已由 ADJ-001 前实测） |
| 第 78/139 行 `--` 与 `args[0]` 不一致 | 任务给的 `--` 未被解析，脚本位会被判成 `--` | **启动器不接受任何参数**。`args.Length` 必须为 0；脚本路径、解释器路径、证据目录全部是编译期常量。任务动作里不再出现脚本名 |
| 目录前缀＋扩展名不是脚本钉 | 只证明“在目录内、以 .ps1 结尾” | 改为**精确字节钉**：脚本绝对路径 + 文件 SHA-256；解释器绝对路径 + 文件 SHA-256（`9785001B…`，455,680 B） |
| 身份不是前置门 | 只把 `IL_AFTER` 写成固定字符串 | 前置硬门：运行 SID == w18runner SID、非管理员、自身 IL == Medium(0x2000)；不符即退出，不降权、不启动子进程 |
| 日志是写死文本 | `LAUNCHER_IL_AFTER=S-1-16-4096` 是常量输出 | 降权后**重新查询自己的令牌**得 IL；子进程启动后**打开子进程令牌**核对 SID 与 IL，不符则终止子进程并退出 89 |
| 任务 XML 不能证明进程身份 | 修 2 把任务 XML 当身份证据 | 任务 XML 只作配置证明；实际身份由启动器与探针各自从**当前令牌**读出，再由启动器捕获的双流与 meta 落盘 |
| 外层双流与日志落点未定 | 无捕获方案 | 启动器以排他方式打开 `W18-Evidence\probe.stdout.bin`、`probe.stderr.bin`，继承句柄重定向子进程输出，结束后排他写 `probe.meta.json`；探针自身不写任何日志文件 |

## 一、链的形状

```
计划任务 "W18-Low-Launcher"
  动作：C:\ProgramData\XuanJiZi\W18-Launcher\w18-low-launcher.exe      ← 无参数
    └─ 硬门 1：args.Length == 0
       硬门 2：令牌 SID == w18runner SID；非 Administrators；自身 IL == Medium(0x2000)
       硬门 3：powershell.exe 字节 == 9785001B…；探针脚本字节 == 制版时钉定的 SHA
       硬门 4：三个捕获文件不存在（CreateNew，存在即退 87）
       动作：把自己的主令牌完整性降到 Low(0x1000)，重新查询读回核对
       动作：CreateProcessW(powershell.exe -NoProfile -NonInteractive -File <固定脚本>)
              stdout/stderr 用继承句柄写入两个证据文件
       动作：打开子进程令牌，核对 SID 与 IL == 0x1000；不符 → TerminateProcess 并退 89
       动作：等待、取退出码、排他写 probe.meta.json，以子进程退出码返回
```

降权不需要特权：`SetTokenInformation(TokenIntegrityLevel)` 对自己令牌降级是允许的；子进程继承 Low。父进程是 Medium 但非管理员，所以既不出现 `CreateProcessAsUser` 的 `SeAssignPrimaryToken` 面，也不出现提权。

## 二、组件与部署者

| 组件 | 由谁放置 | 位置 | 身份钉 |
| --- | --- | --- | --- |
| `w18runner` 账号 | 机主 | 本地、非管理员、非部署者本人、拒绝交互登录 | 账号 SID（部署后记录） |
| 计划任务 | 机主 | `RunLevel=LeastPrivilege`，运行身份 w18runner | 任务 XML 全文（仅作配置证据） |
| 四个目录 | 机主执行 provision v3 | `C:\ProgramData\XuanJiZi\{,W18-Launcher,W18-Sentinel,W18-Evidence}` | DACL 精确三条 + 两个 Low 标签，读回写入证据 JSON |
| `w18-low-launcher.cs` / `.exe` | 编译输出留在 G: 的 build 目录；exe 由机主排他复制 | `W18-Launcher\`（runner 只读） | 源码 SHA、编译器 SHA、产物 SHA |
| `load-probe-20261120-v3.ps1`（已替换两个占位符） | 机主排他复制 | `W18-Launcher\`（runner 只读） | 字节数 + SHA-256 |
| 捕获三件 | 启动器运行时排他创建 | `W18-Evidence\`（runner Modify、Low 标签；Medium 才写 two-file） | 由元数据记录字节数与 SHA-256 |
| W 本体 | 不部署 | 仍在 `G:\project\agent-a5-lowil-zone-001` | 既有 §507 钉值 |

## 三、启动器源码（C#，机主编译；本稿未编译）

两处占位符由机主在编译前一次性替换：`__W18_RUNNER_SID__`（账号 SID）、`__W18_PROBE_SHA256__`（替换机主复制进启动区后的探针文件 SHA，大写）。替换后的源码另算 SHA 并登记。

```csharp
using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Security.Principal;
using System.Text;

public static class W18Low
{
    const string ExpectedRunnerSid = "__W18_RUNNER_SID__";
    const string ScriptPath   = @"C:\ProgramData\XuanJiZi\W18-Launcher\load-probe-20261120-v3.ps1";
    const string ScriptSha    = "__W18_PROBE_SHA256__";
    const string PowerShellExe = @"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe";
    const string PowerShellSha = "9785001B0DCF755EDDB8AF294A373C0B87B2498660F724E76C4D53F9C217C7A3";
    const string EvidenceDir  = @"C:\ProgramData\XuanJiZi\W18-Evidence";
    const string StdoutPath   = EvidenceDir + @"\probe.stdout.bin";
    const string StderrPath   = EvidenceDir + @"\probe.stderr.bin";
    const string MetaPath     = EvidenceDir + @"\probe.meta.json";

    const int TokenUser = 1, TokenIntegrityLevel = 25;
    const uint TOKEN_QUERY = 0x0008;
    const uint PROCESS_QUERY_LIMITED_INFORMATION = 0x1000;
    const uint STARTF_USESTDHANDLES = 0x100;
    const uint CREATE_UNICODE_ENVIRONMENT = 0x400;
    const uint GENERIC_READ = 0x80000000, GENERIC_WRITE = 0x40000000;
    const uint CREATE_NEW = 1, OPEN_EXISTING = 3;
    const uint FILE_ATTRIBUTE_NORMAL = 0x80;

    [StructLayout(LayoutKind.Sequential)] struct SECURITY_ATTRIBUTES { public int nLength; public IntPtr lpSecurityDescriptor; public bool bInheritHandle; }
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct STARTUPINFO {
        public int cb; public string lpReserved, lpDesktop, lpTitle;
        public int dwX, dwY, dwXSize, dwYSize, dwXCountChars, dwYCountChars, dwFillAttribute, dwFlags;
        public short wShowWindow, cbReserved2;
        public IntPtr lpReserved2, hStdInput, hStdOutput, hStdError;
    }
    [StructLayout(LayoutKind.Sequential)] struct PROCESS_INFORMATION { public IntPtr hProcess, hThread; public int dwProcessId, dwThreadId; }
    [StructLayout(LayoutKind.Sequential)] struct SID_AND_ATTRIBUTES { public IntPtr Sid; public uint Attributes; }
    [StructLayout(LayoutKind.Sequential)] struct TOKEN_USER { public SID_AND_ATTRIBUTES User; }
    [StructLayout(LayoutKind.Sequential)] struct TOKEN_MANDATORY_LABEL { public SID_AND_ATTRIBUTES Label; }

    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern bool CreateProcessW(string app, string cmd, IntPtr pa, IntPtr ta, bool inherit, uint flags, IntPtr env, string cwd, ref STARTUPINFO si, out PROCESS_INFORMATION pi);
    [DllImport("kernel32.dll")] static extern uint WaitForSingleObject(IntPtr h, uint ms);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool GetExitCodeProcess(IntPtr h, out uint code);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
    [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr OpenProcess(uint acc, bool inherit, int pid);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool TerminateProcess(IntPtr h, uint code);
    [DllImport("kernel32.dll")] static extern IntPtr GetCurrentProcess();
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern IntPtr CreateFileW(string name, uint access, uint share, ref SECURITY_ATTRIBUTES sa, uint disp, uint flags, IntPtr tmpl);
    [DllImport("advapi32.dll", SetLastError = true)] static extern bool OpenProcessToken(IntPtr p, uint acc, out IntPtr tok);
    [DllImport("advapi32.dll", SetLastError = true)] static extern bool GetTokenInformation(IntPtr tok, int cls, IntPtr info, int len, out int ret);
    [DllImport("advapi32.dll", SetLastError = true)] static extern bool SetTokenInformation(IntPtr tok, int cls, IntPtr info, int len);
    [DllImport("advapi32.dll", SetLastError = true)] static extern IntPtr GetSidSubAuthority(IntPtr sid, uint idx);
    [DllImport("advapi32.dll", SetLastError = true)] static extern IntPtr GetSidSubAuthorityCount(IntPtr sid);
    [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern bool ConvertSidToStringSidW(IntPtr sid, out IntPtr str);
    [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)] static extern bool ConvertStringSidToSidW(string s, out IntPtr sid);
    [DllImport("advapi32.dll")] static extern int GetLengthSid(IntPtr sid);
    [DllImport("kernel32.dll")] static extern IntPtr LocalFree(IntPtr h);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool GetFileSizeEx(IntPtr h, out long size);

    static void Die(int code, string why) { Console.Error.WriteLine("LAUNCHER_FAIL=" + why); Environment.Exit(code); }

    static string SidToString(IntPtr sid) { IntPtr s; if (!ConvertSidToStringSidW(sid, out s)) return "ERR"; try { return Marshal.PtrToStringUni(s); } finally { LocalFree(s); } }

    static int IntegrityRid(IntPtr tok) {
        int need;
        GetTokenInformation(tok, TokenIntegrityLevel, IntPtr.Zero, 0, out need);
        if (need <= 0) return -1;
        IntPtr buf = Marshal.AllocHGlobal(need);
        try {
            if (!GetTokenInformation(tok, TokenIntegrityLevel, buf, need, out need)) return -1;
            TOKEN_MANDATORY_LABEL m = (TOKEN_MANDATORY_LABEL)Marshal.PtrToStructure(buf, typeof(TOKEN_MANDATORY_LABEL));
            byte count = Marshal.ReadByte(GetSidSubAuthorityCount(m.Label.Sid));
            return Marshal.ReadInt32(GetSidSubAuthority(m.Label.Sid, (uint)(count - 1)));
        } finally { Marshal.FreeHGlobal(buf); }
    }

    static string TokenUserSid(IntPtr tok) {
        int need;
        GetTokenInformation(tok, TokenUser, IntPtr.Zero, 0, out need);
        if (need <= 0) return "ERR";
        IntPtr buf = Marshal.AllocHGlobal(need);
        try {
            if (!GetTokenInformation(tok, TokenUser, buf, need, out need)) return "ERR";
            TOKEN_USER u = (TOKEN_USER)Marshal.PtrToStructure(buf, typeof(TOKEN_USER));
            return SidToString(u.User.Sid);
        } finally { Marshal.FreeHGlobal(buf); }
    }

    static string FileSha(string path) {
        using (var sha = SHA256.Create())
        using (var fs = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read)) {
            byte[] h = sha.ComputeHash(fs);
            var sb = new StringBuilder(h.Length * 2);
            foreach (byte b in h) sb.Append(b.ToString("X2"));
            return sb.ToString();
        }
    }

    public static int Main(string[] args) {
        // gate 1: no run-time parameters at all
        if (args.Length != 0) Die(80, "arguments_not_allowed");

        // gate 2: identity and integrity BEFORE anything else
        IntPtr selfTok;
        if (!OpenProcessToken(GetCurrentProcess(), TOKEN_QUERY, out selfTok)) Die(81, "open_self_token:" + Marshal.GetLastWin32Error());
        string sid = TokenUserSid(selfTok);
        int il = IntegrityRid(selfTok);
        Console.WriteLine("LAUNCHER_SID=" + sid);
        Console.WriteLine("LAUNCHER_IL_BEFORE=" + il);
        if (sid != ExpectedRunnerSid) Die(81, "sid_mismatch:" + sid);
        var wi = WindowsIdentity.GetCurrent();
        if (new WindowsPrincipal(wi).IsInRole(WindowsBuiltInRole.Administrator)) Die(82, "is_administrator");
        if (il != 0x2000) Die(83, "il_before_not_medium:" + il);

        // gate 3: exact file pins
        if (FileSha(PowerShellExe) != PowerShellSha) Die(84, "powershell_sha");
        var fi = new FileInfo(ScriptPath);
        if (!fi.Exists) Die(85, "script_missing");
        if (FileSha(ScriptPath) != ScriptSha) Die(85, "script_sha:" + fi.Length);

        // gate 4: evidence files must not exist, opened exclusively
        var sa = new SECURITY_ATTRIBUTES();
        sa.nLength = Marshal.SizeOf(typeof(SECURITY_ATTRIBUTES));
        sa.bInheritHandle = true;
        IntPtr hOut = CreateFileW(StdoutPath, GENERIC_WRITE, 0, ref sa, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, IntPtr.Zero);
        if (hOut == new IntPtr(-1)) Die(87, "stdout_exists_or_denied:" + Marshal.GetLastWin32Error());
        IntPtr hErr = CreateFileW(StderrPath, GENERIC_WRITE, 0, ref sa, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, IntPtr.Zero);
        if (hErr == new IntPtr(-1)) Die(87, "stderr_exists_or_denied:" + Marshal.GetLastWin32Error());
        IntPtr hNul = CreateFileW("NUL", GENERIC_READ, 0, ref sa, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, IntPtr.Zero);

        // lower our own primary token to Low, then read it back
        IntPtr adj;
        if (!OpenProcessToken(GetCurrentProcess(), TOKEN_QUERY | 0x0080, out adj)) Die(86, "open_self_token_adjust:" + Marshal.GetLastWin32Error());
        IntPtr lowSid; if (!ConvertStringSidToSidW("S-1-16-4096", out lowSid)) Die(86, "low_sid");
        int labelSize = Marshal.SizeOf(typeof(TOKEN_MANDATORY_LABEL)) + GetLengthSid(lowSid);
        IntPtr label = Marshal.AllocHGlobal(labelSize);
        try {
            TOKEN_MANDATORY_LABEL l = new TOKEN_MANDATORY_LABEL();
            l.Label.Sid = lowSid; l.Label.Attributes = 0x20;
            Marshal.StructureToPtr(l, label, false);
            if (!SetTokenInformation(adj, TokenIntegrityLevel, label, labelSize)) Die(86, "set_il:" + Marshal.GetLastWin32Error());
        } finally { Marshal.FreeHGlobal(label); }
        int ilAfter = IntegrityRid(adj);
        Console.WriteLine("LAUNCHER_IL_AFTER=" + ilAfter);
        if (ilAfter != 0x1000) Die(86, "il_after_not_low:" + ilAfter);

        // spawn: fixed command line, inherited std handles, no execution-policy override
        var si = new STARTUPINFO();
        si.cb = Marshal.SizeOf(typeof(STARTUPINFO));
        si.dwFlags = STARTF_USESTDHANDLES;
        si.hStdInput = hNul; si.hStdOutput = hOut; si.hStdError = hErr;
        string cmd = "\"" + PowerShellExe + "\" -NoProfile -NonInteractive -File \"" + ScriptPath + "\"";
        PROCESS_INFORMATION pi;
        IntPtr env = IntPtr.Zero;
        if (!CreateProcessW(null, cmd, IntPtr.Zero, IntPtr.Zero, true, CREATE_UNICODE_ENVIRONMENT, env, null, ref si, out pi))
            Die(88, "create:" + Marshal.GetLastWin32Error());
        CloseHandle(pi.hThread);
        Console.WriteLine("LAUNCHER_CHILD_PID=" + pi.dwProcessId);

        // read the CHILD token back; kill on any mismatch
        IntPtr hp = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, false, pi.dwProcessId);
        if (hp == IntPtr.Zero) { TerminateProcess(pi.hProcess, 89); Die(89, "open_child:" + Marshal.GetLastWin32Error()); }
        IntPtr ctok;
        if (!OpenProcessToken(hp, TOKEN_QUERY, out ctok)) { TerminateProcess(pi.hProcess, 89); Die(89, "open_child_token:" + Marshal.GetLastWin32Error()); }
        string csid = TokenUserSid(ctok);
        int cil = IntegrityRid(ctok);
        Console.WriteLine("LAUNCHER_CHILD_SID=" + csid);
        Console.WriteLine("LAUNCHER_CHILD_IL=" + cil);
        CloseHandle(ctok); CloseHandle(hp);
        if (csid != ExpectedRunnerSid) { TerminateProcess(pi.hProcess, 89); Die(89, "child_sid:" + csid); }
        if (cil != 0x1000) { TerminateProcess(pi.hProcess, 89); Die(89, "child_il:" + cil); }

        WaitForSingleObject(pi.hProcess, 0xFFFFFFFF);
        uint code;
        GetExitCodeProcess(pi.hProcess, out code);
        CloseHandle(pi.hProcess);
        CloseHandle(hOut); CloseHandle(hErr); CloseHandle(hNul);

        long outLen, errLen; GetFileSizeExStatic(StdoutPath, out outLen); GetFileSizeExStatic(StderrPath, out errLen);
        string meta =
            "{\"schema\":\"w18-launcher-meta/1\"," +
            "\"launcher_sid\":\"" + sid + "\"," +
            "\"launcher_il_after\":" + ilAfter + "," +
            "\"script_path\":\"" + ScriptPath.Replace("\\", "\\\\") + "\"," +
            "\"script_sha256\":\"" + ScriptSha + "\"," +
            "\"powershell_sha256\":\"" + PowerShellSha + "\"," +
            "\"child_pid\":" + pi.dwProcessId + "," +
            "\"child_sid\":\"" + csid + "\"," +
            "\"child_il\":" + cil + "," +
            "\"child_exit\":" + code + "," +
            "\"stdout_bytes\":" + outLen + ",\"stdout_sha256\":\"" + FileSha(StdoutPath) + "\"," +
            "\"stderr_bytes\":" + errLen + ",\"stderr_sha256\":\"" + FileSha(StderrPath) + "\"}";
        byte[] mb = new UTF8Encoding(false).GetBytes(meta);
        IntPtr mh = CreateFileW(MetaPath, GENERIC_WRITE, 0, ref sa, CREATE_NEW, FILE_ATTRIBUTE_NORMAL, IntPtr.Zero);
        if (mh == new IntPtr(-1)) Die(90, "meta_exists_or_denied:" + Marshal.GetLastWin32Error());
        using (var mfs = new FileStream(new Microsoft.Win32.SafeHandles.SafeFileHandle(mh, true), FileAccess.Write)) { mfs.Write(mb, 0, mb.Length); mfs.Flush(); }
        Console.WriteLine("LAUNCHER_STDOUT_BYTES=" + outLen + " LAUNCHER_STDOUT_SHA256=" + FileSha(StdoutPath));
        Console.WriteLine("LAUNCHER_STDERR_BYTES=" + errLen + " LAUNCHER_STDERR_SHA256=" + FileSha(StderrPath));
        Console.WriteLine("LAUNCHER_CHILD_EXIT=" + code);
        return (int)code;
    }

    static void GetFileSizeExStatic(string path, out long size) { size = new FileInfo(path).Length; }
}
```

说明：

- `-File` 之后没有任何自定义参数：探针不接受参数，所有期望值都写在它自己的正文里（占位符已替换）。
- 子进程的有效执行策略就是机器现行策略（`CurrentUser=RemoteSigned`）。启动区在本地机区（zone 0，`MapUrlToZone` 实测），`-File` 的正常加载判定应当通过；这一条只在部署后由事件 4100 与探针首行共同证实，**本稿不预判**。
- `GetFileSizeExStatic` 用 `FileInfo.Length` 取大小，只是为了让说明里不出现两个 P/Invoke 版本；实现时可删掉该 P/Invoke 声明。
- 源码未编译，P/Invoke 签名未经编译器验证；任何 SHA 都尚未取得。

## 四、编译与部署写面

1. 机主把 §三 源码写成 `G:\project\agent\docs\superpowers\specs\2026-11-20-w18-probe-request\build\w18-low-launcher.cs`（ASCII、无 BOM、单尾 LF），替换两个占位符。
2. 编译命令固定：`C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /nologo /target:exe /platform:x64 /out:build\w18-low-launcher.exe build\w18-low-launcher.cs`，编译器文件 SHA 一并登记。产物不可复现构建，因此源码 SHA + 编译器 SHA + 产物 SHA 三者共同钉定。
3. 机主把 exe 与探针脚本**排他复制**（`Copy-Item` 不用 `-Force`；目标必须不存在）进 `W18-Launcher`，复制后只读核验字节数与 SHA。
4. 部署后的只读复核（机主执行，不运行任何东西）：四目录 DACL 三条 + 两个 Low 标签 + 启动区两个文件的字节/SHA + `W18-Evidence` 为空。这一步的命令与期望值写在 MANIFEST 的检查表里。

## 五、计划任务（只有一个动作、零参数）

```
Action  : C:\ProgramData\XuanJiZi\W18-Launcher\w18-low-launcher.exe
Arguments: （空）
StartIn : C:\ProgramData\XuanJiZi\W18-Launcher
Principal: w18runner, LogonType=Password（或机主选定的等价非管理员主体）, RunLevel=LeastPrivilege
Trigger : 无（手动触发一次）
```

- 任务执行方无法指定脚本或附加参数——启动器的第一道门就是“参数必须为零个”。
- 任务 XML 只证明配置；实际进程身份由启动器输出的 `LAUNCHER_SID` / `LAUNCHER_IL_AFTER` / `LAUNCHER_CHILD_SID` / `LAUNCHER_CHILD_IL` 与 `probe.meta.json` 证明。
- 唯一调用：`schtasks /run /tn "W18-Low-Launcher"` 由机主执行一次；不重试，不换入口。

## 六、外层原始双流与返回码

启动器把子进程的 stdout/stderr 以继承句柄写入：

| 文件 | 模式 | 说明 |
| --- | --- | --- |
| `W18-Evidence\probe.stdout.bin` | CreateNew，独占 | 原始字节，不做任何转码或改写 |
| `W18-Evidence\probe.stderr.bin` | CreateNew，独占 | 同上 |
| `W18-Evidence\probe.meta.json` | CreateNew，独占 | 子进程 pid/SID/IL/退出码 + 两流字节数与 SHA-256 |

探针输出按设计只用 ASCII 字符，因此 PowerShell 在重定向时使用何种控制台代码页都不改变字节内容；这一点是设计约束，不是事后解释。探针自身不写日志文件，所以 Low 进程唯一的写入面就是 `W18-Sentinel`。

启动器退出码（与探针退出码区分开）：

| 码 | 含义 |
| --- | --- |
| 80 | 收到参数（任务配置错误或调用方多传了东西） |
| 81 | 自身 SID 与 w18runner 不符 |
| 82 | 自身令牌在 Administrators 中 |
| 83 | 降权前 IL 不是 Medium(0x2000) |
| 84 | powershell.exe 字节与钉值不符 |
| 85 | 探针脚本缺失或字节与钉值不符 |
| 86 | 降权失败，或降权后读回不是 Low(0x1000) |
| 87 | 捕获文件已存在或无法独占创建 |
| 88 | CreateProcessW 失败 |
| 89 | 子进程令牌 SID 或 IL 不符（已终止子进程） |
| 90 | meta.json 写失败 |

子进程正常启动后，启动器以子进程退出码返回：0 = 全绿；3/4/5/6/8 见探针表。

## 七、这条链要证明什么

1. 实际运行身份是 w18runner 且非管理员：`LAUNCHER_SID`、`LAUNCHER_CHILD_SID`、探针 `PROBE_SID`、`PROBE_IS_ADMIN=false` 四处一致。
2. 实际完整性是 Low：`LAUNCHER_IL_AFTER=4096`、`LAUNCHER_CHILD_IL=4096`、探针 `PROBE_IL_RIDS=4096`。这三处都是运行时从令牌读出，不是常量。
3. 启动区不可写：`LAUNCHER_CREATE_NEW=DENIED_OK`、`LAUNCHER_MARKER_OPEN_WRITE=DENIED_OK`、`PARENT_CREATE_DIR=DENIED_OK`。
4. 哨兵可写：`SENTINEL_WRITE_FILE=ALLOWED_OK`（含 3 字节读回）、`SENTINEL_CREATE_DIR=ALLOWED_OK`。
5. 加载判定：PowerShell 事件 4100 与 `<W18-Launcher>\load-probe-20261120-v3.ps1` 的这次调用关联，且没有“未签名不能加载”。
6. 首败即停：任何一个意外允许/错误/正控失败都让探针以 3/4/5 退出，且**不清理**它创建的产物——产物留在 `W18-Sentinel` 作为证据。

## 八、未验证项（登记，不写 PASS）

- PS 5.1 在 Low 下启动（`-NoProfile` 的用户配置目录、临时目录行为）未实测。
- Low 进程读取 `W18-Launcher` 中的脚本是否被允许（ProgramData 默认无标签，读取应允许）未实测。
- `CreateDirectoryW` 之后 `SetNamedSecurityInfoW` 设 Low 标签的窗口未被评审为原子；provision v3 明说这一点。
- 启动器源码未编译；P/Invoke 签名、`SafeFileHandle` 包装、`GetFileSizeExStatic` 都未经编译器验证。
- w18runner 账号与计划任务尚不存在；任务能否成功以该身份登录未验证。
- `probe.meta.json` 由启动器（Medium）写入 `W18-Evidence`（Low 标签）属于“向下写”，按完整性规则应允许，但未实测。

## 九、待裁定

1. 批准 §三 启动器源码定稿与 §四 的编译方式（编译产物只在 G: 的 build 目录，exe 由机主排他复制）。
2. 批准 provision v3 建**四个**目录（新增 `W18-Evidence`，用于捕获与日志；如裁定不接受第四个目录，需要另定捕获位置）。
3. 批准部署后的只读复核清单（不运行任何东西）。
4. 部署复核通过后，另裁一次探针执行（不运行 W）。
