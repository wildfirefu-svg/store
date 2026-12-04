// W-18 low launcher, revision 5. Runs as w18runner (Medium) from Task Scheduler,
// lowers its own token to Low, starts the probe SUSPENDED, verifies the actual
// child token, and only then resumes it. It writes nothing to W18-Evidence: its
// three stream handles are named pipes whose other end is the SYSTEM observer.
//
// OWNER-COMPILED, OWNER-DEPLOYED. Nothing here has been compiled or executed.
//
// Revision 4 answers ADJ-20261120-005 section 2 item 3: the identity check happens
// before the first probe instruction can run. A rejected child is terminated while
// still suspended, so no probe code executes and no second start is attempted.
//
// Revision 5 answers ADJ-20261120-006: when EXTENDED_STARTUPINFO_PRESENT is used the
// structure passed to CreateProcessW is STARTUPINFOEX, so cb must be its size. With
// the plain STARTUPINFO size Windows may ignore lpAttributeList instead of failing,
// which would silently drop the three-handle whitelist.
//
// Two placeholders are replaced by the owner before compiling:
//   __W18_RUNNER_SID__      the w18runner account SID
//   __W18_PROBE_SHA256__    SHA-256 of the deployed probe file, uppercase
//   __W18_PROBE_BYTES__     length of the deployed probe file in bytes

using System;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.Cryptography;
using System.Security.Principal;
using System.Text;
using System.Threading;

public static class W18LowLauncher
{
    const string ExpectedRunnerSid = "__W18_RUNNER_SID__";
    const string ScriptPath   = @"C:\ProgramData\XuanJiZi\W18-Launcher\load-probe-20261120-v4.ps1";
    const string ScriptSha    = "__W18_PROBE_SHA256__";
    const int    ScriptBytes  = __W18_PROBE_BYTES__;
    const string PowerShellExe = @"C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe";
    const string PowerShellSha = "9785001B0DCF755EDDB8AF294A373C0B87B2498660F724E76C4D53F9C217C7A3";
    const string LauncherDir  = @"C:\ProgramData\XuanJiZi\W18-Launcher";
    const string ObserverExe  = @"C:\ProgramData\XuanJiZi\W18-Launcher\w18-observer.exe";
    const string PipeStdout   = @"\\.\pipe\w18-probe-stdout-20261120";
    const string PipeStderr   = @"\\.\pipe\w18-probe-stderr-20261120";
    const string PipeCtl      = @"\\.\pipe\w18-probe-ctl-20261120";

    const int  TokenUser = 1, TokenIntegrityLevel = 25;
    const uint TOKEN_QUERY = 0x0008;
    const uint TOKEN_ADJUST_DEFAULT = 0x0080;
    const uint PROCESS_QUERY_LIMITED_INFORMATION = 0x1000;
    const uint STARTF_USESTDHANDLES = 0x00000100;
    const uint CREATE_SUSPENDED = 0x00000004;
    const uint CREATE_UNICODE_ENVIRONMENT = 0x00000400;
    const uint EXTENDED_STARTUPINFO_PRESENT = 0x00080000;
    const uint GENERIC_READ = 0x80000000, GENERIC_WRITE = 0x40000000;
    const uint OPEN_EXISTING = 3;
    const uint FILE_ATTRIBUTE_NORMAL = 0x80;
    const uint PIPE_WAIT_BUSY = 231;

    [StructLayout(LayoutKind.Sequential)]
    struct SECURITY_ATTRIBUTES { public int nLength; public IntPtr lpSecurityDescriptor; public bool bInheritHandle; }

    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct STARTUPINFO
    {
        public int cb; public string lpReserved, lpDesktop, lpTitle;
        public int dwX, dwY, dwXSize, dwYSize, dwXCountChars, dwYCountChars, dwFillAttribute, dwFlags;
        public short wShowWindow, cbReserved2;
        public IntPtr lpReserved2, hStdInput, hStdOutput, hStdError;
    }

    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    struct STARTUPINFOEX { public STARTUPINFO si; public IntPtr lpAttributeList; }

    [StructLayout(LayoutKind.Sequential)]
    struct PROCESS_INFORMATION { public IntPtr hProcess, hThread; public int dwProcessId, dwThreadId; }

    [StructLayout(LayoutKind.Sequential)] struct SID_AND_ATTRIBUTES { public IntPtr Sid; public uint Attributes; }
    [StructLayout(LayoutKind.Sequential)] struct TOKEN_USER { public SID_AND_ATTRIBUTES User; }
    [StructLayout(LayoutKind.Sequential)] struct TOKEN_MANDATORY_LABEL { public SID_AND_ATTRIBUTES Label; }

    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern bool CreateProcessW(string app, string cmd, IntPtr pa, IntPtr ta, bool inherit,
        uint flags, IntPtr env, string cwd, ref STARTUPINFOEX si, out PROCESS_INFORMATION pi);
    [DllImport("kernel32.dll")] static extern uint WaitForSingleObject(IntPtr h, uint ms);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool GetExitCodeProcess(IntPtr h, out uint code);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
    [DllImport("kernel32.dll", SetLastError = true)] static extern bool TerminateProcess(IntPtr h, uint code);
    [DllImport("kernel32.dll")] static extern uint ResumeThread(IntPtr hThread);
    [DllImport("kernel32.dll")] static extern IntPtr GetCurrentProcess();
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern IntPtr CreateFileW(string name, uint access, uint share, ref SECURITY_ATTRIBUTES sa,
        uint disp, uint flags, IntPtr tmpl);
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern bool WaitNamedPipeW(string name, uint timeout);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool GetNamedPipeServerProcessId(IntPtr pipe, out int pid);
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern bool QueryFullProcessImageNameW(IntPtr proc, uint flags, StringBuilder name, ref int size);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool InitializeProcThreadAttributeList(IntPtr list, int count, int flags, ref IntPtr size);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool UpdateProcThreadAttribute(IntPtr list, uint flags, IntPtr attribute,
        IntPtr value, IntPtr size, IntPtr prev, IntPtr ret);
    [DllImport("kernel32.dll")] static extern void DeleteProcThreadAttributeList(IntPtr list);
    [DllImport("advapi32.dll", SetLastError = true)] static extern bool OpenProcessToken(IntPtr p, uint acc, out IntPtr tok);
    [DllImport("advapi32.dll", SetLastError = true)]
    static extern bool GetTokenInformation(IntPtr tok, int cls, IntPtr info, int len, out int ret);
    [DllImport("advapi32.dll", SetLastError = true)]
    static extern bool SetTokenInformation(IntPtr tok, int cls, IntPtr info, int len);
    [DllImport("advapi32.dll")] static extern IntPtr GetSidSubAuthority(IntPtr sid, uint idx);
    [DllImport("advapi32.dll")] static extern IntPtr GetSidSubAuthorityCount(IntPtr sid);
    [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern bool ConvertSidToStringSidW(IntPtr sid, out IntPtr str);
    [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern bool ConvertStringSidToSidW(string s, out IntPtr sid);
    [DllImport("advapi32.dll")] static extern int GetLengthSid(IntPtr sid);
    [DllImport("kernel32.dll")] static extern IntPtr LocalFree(IntPtr h);

    const uint PROC_THREAD_ATTRIBUTE_HANDLE_LIST = 0x00020002;
    const uint INVALID_HANDLE = 0xFFFFFFFF;

    static readonly StringBuilder CtlLog = new StringBuilder();

    static void Die(int code, string why)
    {
        Console.Error.WriteLine("LAUNCHER_FAIL=" + why);
        TryWriteCtl(code, why);
        Environment.Exit(code);
    }

    static bool IsInvalid(IntPtr h) { return h == new IntPtr(-1) || h == new IntPtr(INVALID_HANDLE); }

    static string SidToString(IntPtr sid)
    {
        IntPtr s;
        if (!ConvertSidToStringSidW(sid, out s)) return "ERR";
        try { return Marshal.PtrToStringUni(s); } finally { LocalFree(s); }
    }

    static int IntegrityRid(IntPtr tok)
    {
        int need;
        GetTokenInformation(tok, TokenIntegrityLevel, IntPtr.Zero, 0, out need);
        if (need <= 0) return -1;
        IntPtr buf = Marshal.AllocHGlobal(need);
        try
        {
            if (!GetTokenInformation(tok, TokenIntegrityLevel, buf, need, out need)) return -1;
            TOKEN_MANDATORY_LABEL m = (TOKEN_MANDATORY_LABEL)Marshal.PtrToStructure(buf, typeof(TOKEN_MANDATORY_LABEL));
            byte count = Marshal.ReadByte(GetSidSubAuthorityCount(m.Label.Sid));
            return Marshal.ReadInt32(GetSidSubAuthority(m.Label.Sid, (uint)(count - 1)));
        }
        finally { Marshal.FreeHGlobal(buf); }
    }

    static string TokenUserSid(IntPtr tok)
    {
        int need;
        if (!GetTokenInformation(tok, TokenUser, IntPtr.Zero, 0, out need) || need <= 0)
        {
            // Getting only the length is expected to fail with ERROR_INSUFFICIENT_BUFFER;
            // what matters is that 'need' was filled in.
            if (need <= 0) return "ERR";
        }
        IntPtr buf = Marshal.AllocHGlobal(need);
        try
        {
            if (!GetTokenInformation(tok, TokenUser, buf, need, out need)) return "ERR";
            TOKEN_USER u = (TOKEN_USER)Marshal.PtrToStructure(buf, typeof(TOKEN_USER));
            return SidToString(u.User.Sid);
        }
        finally { Marshal.FreeHGlobal(buf); }
    }

    static string FileSha(string path)
    {
        using (var sha = SHA256.Create())
        using (var fs = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
        {
            byte[] h = sha.ComputeHash(fs);
            var sb = new StringBuilder(h.Length * 2);
            foreach (byte b in h) sb.Append(b.ToString("X2"));
            return sb.ToString();
        }
    }

    static IntPtr ConnectPipe(string name)
    {
        var sa = new SECURITY_ATTRIBUTES();
        sa.nLength = Marshal.SizeOf(typeof(SECURITY_ATTRIBUTES));
        sa.lpSecurityDescriptor = IntPtr.Zero;
        sa.bInheritHandle = true;
        for (int attempt = 0; attempt < 300; attempt++)
        {
            IntPtr h = CreateFileW(name, GENERIC_WRITE, 0, ref sa, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, IntPtr.Zero);
            if (!IsInvalid(h)) return h;
            int err = Marshal.GetLastWin32Error();
            if (err != (int)PIPE_WAIT_BUSY) throw new Exception("pipe_open:" + name + ":win32=" + err);
            WaitNamedPipeW(name, 1000);
        }
        throw new Exception("pipe_timeout:" + name);
    }

    // The pipe server must be the deployed observer running as SYSTEM. Otherwise the
    // stream evidence would be attributed to the wrong writer.
    static void VerifyPipeServer(IntPtr pipe, string what)
    {
        int pid;
        if (!GetNamedPipeServerProcessId(pipe, out pid) || pid <= 0)
            throw new Exception("pipe_pid:" + what + ":win32=" + Marshal.GetLastWin32Error());
        IntPtr hp = OpenProcessForQuery(pid);
        if (hp == IntPtr.Zero) throw new Exception("pipe_open_process:" + what + ":win32=" + Marshal.GetLastWin32Error());
        try
        {
            var sb = new StringBuilder(1024);
            int len = sb.Capacity;
            if (!QueryFullProcessImageNameW(hp, 0, sb, ref len))
                throw new Exception("pipe_image:" + what + ":win32=" + Marshal.GetLastWin32Error());
            string image = sb.ToString(0, len);
            if (!string.Equals(image, ObserverExe, StringComparison.OrdinalIgnoreCase))
                throw new Exception("pipe_image_mismatch:" + what + ":" + image);
            IntPtr tok;
            if (!OpenProcessToken(hp, TOKEN_QUERY, out tok))
                throw new Exception("pipe_token:" + what + ":win32=" + Marshal.GetLastWin32Error());
            try
            {
                string sid = TokenUserSid(tok);
                if (sid != "S-1-5-18") throw new Exception("pipe_server_sid:" + what + ":" + sid);
            }
            finally { CloseHandle(tok); }
        }
        finally { CloseHandle(hp); }
    }

    [DllImport("kernel32.dll", SetLastError = true)]
    static extern IntPtr OpenProcess(uint access, bool inherit, int pid);

    static IntPtr OpenProcessForQuery(int pid) { return OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, false, pid); }

    static void Ctl(string line) { CtlLog.Append(line).Append("\n"); }

    static void TryWriteCtl(int code, string why)
    {
        Ctl("launcher_stop=" + code + " " + why);
        FlushCtl(-1);
    }

    static IntPtr CtlHandle = new IntPtr(-1);

    static void FlushCtl(int exit)
    {
        if (IsInvalid(CtlHandle)) return;
        try
        {
            Ctl("launcher_exit=" + exit);
            byte[] b = Encoding.ASCII.GetBytes(CtlLog.ToString());
            using (var fs = new FileStream(new Microsoft.Win32.SafeHandles.SafeFileHandle(CtlHandle, false), FileAccess.Write))
            {
                fs.Write(b, 0, b.Length);
                fs.Flush();
            }
        }
        catch { }
    }

    public static int Main(string[] args)
    {
        try { return Run(args); }
        catch (Exception ex)
        {
            Die(88, "unhandled:" + ex.GetType().Name + ":" + ex.Message);
            return 88;
        }
    }

    static int Run(string[] args)
    {
        if (args.Length != 0) return 80;

        IntPtr selfTok;
        if (!OpenProcessToken(GetCurrentProcess(), TOKEN_QUERY, out selfTok)) return 81;
        string sid = TokenUserSid(selfTok);
        int ilBefore = IntegrityRid(selfTok);
        Console.WriteLine("LAUNCHER_SID=" + sid);
        Console.WriteLine("LAUNCHER_IL_BEFORE=" + ilBefore);
        if (sid != ExpectedRunnerSid) return 81;
        if (new WindowsPrincipal(WindowsIdentity.GetCurrent()).IsInRole(WindowsBuiltInRole.Administrator)) return 82;
        if (ilBefore != 0x2000) return 83;

        if (FileSha(PowerShellExe) != PowerShellSha) return 84;
        var fi = new FileInfo(ScriptPath);
        if (!fi.Exists) return 85;
        if (fi.Length != ScriptBytes) return 85;
        if (FileSha(ScriptPath) != ScriptSha) return 85;

        IntPtr hOut = ConnectPipe(PipeStdout);
        IntPtr hErr = ConnectPipe(PipeStderr);
        CtlHandle = ConnectPipe(PipeCtl);
        try
        {
            VerifyPipeServer(hOut, "stdout");
            VerifyPipeServer(hErr, "stderr");
            VerifyPipeServer(CtlHandle, "ctl");

            // lower our own primary token to Low, then read it back
            IntPtr adj;
            if (!OpenProcessToken(GetCurrentProcess(), TOKEN_QUERY | TOKEN_ADJUST_DEFAULT, out adj)) return 86;
            IntPtr lowSid;
            if (!ConvertStringSidToSidW("S-1-16-4096", out lowSid)) return 86;
            int structSize = Marshal.SizeOf(typeof(TOKEN_MANDATORY_LABEL));
            int sidLen = GetLengthSid(lowSid);
            int labelSize = structSize + sidLen;
            IntPtr label = Marshal.AllocHGlobal(labelSize);
            try
            {
                TOKEN_MANDATORY_LABEL l = new TOKEN_MANDATORY_LABEL();
                l.Label.Sid = lowSid;
                l.Label.Attributes = 0x20;
                Marshal.StructureToPtr(l, label, false);
                // TOKEN_MANDATORY_LABEL is followed by the SID bytes in the same buffer.
                var sidBytes = new byte[sidLen];
                Marshal.Copy(lowSid, sidBytes, 0, sidLen);
                Marshal.Copy(sidBytes, 0, (IntPtr)(label.ToInt64() + structSize), sidLen);
                if (!SetTokenInformation(adj, TokenIntegrityLevel, label, labelSize)) return 86;
            }
            finally { Marshal.FreeHGlobal(label); }
            int ilAfter = IntegrityRid(adj);
            Console.WriteLine("LAUNCHER_IL_AFTER=" + ilAfter);
            Ctl("launcher_sid=" + sid);
            Ctl("launcher_il_before=" + ilBefore);
            Ctl("launcher_il_after=" + ilAfter);
            if (ilAfter != 0x1000) return 86;

            var sa = new SECURITY_ATTRIBUTES();
            sa.nLength = Marshal.SizeOf(typeof(SECURITY_ATTRIBUTES));
            sa.bInheritHandle = true;
            IntPtr hNul = CreateFileW("NUL", GENERIC_READ, 0, ref sa, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, IntPtr.Zero);
            if (IsInvalid(hNul)) return 88;

            // STARTUPINFOEX with an explicit handle whitelist: stdout, stderr, NUL only.
            IntPtr hlist = Marshal.AllocHGlobal(IntPtr.Size * 3);
            Marshal.WriteIntPtr(hlist, 0, hOut);
            Marshal.WriteIntPtr(hlist, IntPtr.Size, hErr);
            Marshal.WriteIntPtr(hlist, IntPtr.Size * 2, hNul);

            IntPtr size = IntPtr.Zero;
            InitializeProcThreadAttributeList(IntPtr.Zero, 1, 0, ref size);
            IntPtr attrs = Marshal.AllocHGlobal(size);
            var siex = new STARTUPINFOEX();
            siex.si.cb = Marshal.SizeOf(typeof(STARTUPINFOEX));
            siex.si.dwFlags = STARTF_USESTDHANDLES;
            siex.si.hStdInput = hNul;
            siex.si.hStdOutput = hOut;
            siex.si.hStdError = hErr;
            PROCESS_INFORMATION pi;
            int rc = 0;
            try
            {
                if (!InitializeProcThreadAttributeList(attrs, 1, 0, ref size)) return 88;
                if (!UpdateProcThreadAttribute(attrs, 0, new IntPtr(unchecked((int)PROC_THREAD_ATTRIBUTE_HANDLE_LIST)),
                        hlist, new IntPtr(IntPtr.Size * 3), IntPtr.Zero, IntPtr.Zero)) return 88;
                siex.lpAttributeList = attrs;

                string cmd = "\"" + PowerShellExe + "\" -NoProfile -NonInteractive -File \"" + ScriptPath + "\"";
                uint flags = CREATE_SUSPENDED | CREATE_UNICODE_ENVIRONMENT | EXTENDED_STARTUPINFO_PRESENT;
                if (!CreateProcessW(null, cmd, IntPtr.Zero, IntPtr.Zero, true, flags, IntPtr.Zero,
                        LauncherDir, ref siex, out pi))
                    return 88;

                Ctl("probe_pid=" + pi.dwProcessId);

                // The child has executed nothing yet. Verify the token it really has.
                IntPtr hp = OpenProcessForQuery(pi.dwProcessId);
                if (hp == IntPtr.Zero) { TerminateProcess(pi.hProcess, 89); return 89; }
                IntPtr ctok;
                if (!OpenProcessToken(hp, TOKEN_QUERY, out ctok)) { TerminateProcess(pi.hProcess, 89); return 89; }
                string csid = TokenUserSid(ctok);
                int cil = IntegrityRid(ctok);
                CloseHandle(ctok);
                CloseHandle(hp);
                Ctl("probe_sid=" + csid);
                Ctl("probe_il=" + cil);
                if (csid != ExpectedRunnerSid) { Ctl("probe_rejected=sid"); TerminateProcess(pi.hProcess, 89); return 89; }
                if (cil != 0x1000) { Ctl("probe_rejected=il"); TerminateProcess(pi.hProcess, 89); return 89; }

                if (ResumeThread(pi.hThread) == 0xFFFFFFFF) { Ctl("probe_rejected=resume"); TerminateProcess(pi.hProcess, 89); return 89; }
                Ctl("probe_resumed=yes");

                WaitForSingleObject(pi.hProcess, 0xFFFFFFFF);
                uint code;
                if (!GetExitCodeProcess(pi.hProcess, out code)) { Ctl("probe_exit_obtained=no"); return 91; }
                Ctl("probe_exit=" + code);
                Ctl("probe_exit_obtained=yes");
                rc = (int)code;
            }
            finally
            {
                try { DeleteProcThreadAttributeList(attrs); } catch { }
                Marshal.FreeHGlobal(attrs);
                Marshal.FreeHGlobal(hlist);
                CloseHandle(hNul);
            }
            return rc;
        }
        finally
        {
            FlushCtl(0);
            CloseHandle(hOut);
            CloseHandle(hErr);
            CloseHandle(CtlHandle);
        }
    }
}
