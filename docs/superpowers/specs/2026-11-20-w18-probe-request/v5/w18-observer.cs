// W-18 observer, revision 5. Runs as SYSTEM from Task Scheduler (task W18-Observer),
// creates the three named-pipe servers, triggers task W18-Low-Launcher, and writes
// the probe's raw stdout/stderr plus the launcher control channel into W18-Evidence.
//
// OWNER-COMPILED, OWNER-DEPLOYED. Nothing here has been compiled or executed.
//
// Revision 4 answers ADJ-20261120-005 section 2 item 2: the authoritative capture is
// written by this SYSTEM process only. The runner-side launcher never receives write
// access to W18-Evidence; it receives three pipe handles that are write-only for it.
// The launcher's live identity is taken from the pipe client process, not from task XML.
//
// Revision 5 answers ADJ-20261120-006: RegisteredTask.Run takes one parameter, so the
// call passes one; all three pipe clients are compared (stdout, stderr, ctl), not only
// stdout against ctl; and the process exit code follows the probe result instead of
// being 0 because the meta file was written.
//
// Placeholders replaced by the owner before compiling:
//   __W18_RUNNER_SID__          the w18runner account SID
//   __W18_LAUNCHER_SHA256__     SHA-256 of the deployed launcher exe, uppercase
//   __W18_LAUNCHER_BYTES__      length of the deployed launcher exe in bytes

using System;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Security.AccessControl;
using System.Security.Cryptography;
using System.Security.Principal;
using System.Text;
using System.Threading;

public static class W18Observer
{
    const string RunnerSid     = "__W18_RUNNER_SID__";
    const string EvidenceDir   = @"C:\ProgramData\XuanJiZi\W18-Evidence";
    const string LauncherPath  = @"C:\ProgramData\XuanJiZi\W18-Launcher\w18-low-launcher.exe";
    const string LauncherSha   = "__W18_LAUNCHER_SHA256__";
    const int    LauncherBytes = __W18_LAUNCHER_BYTES__;
    const string TaskLauncher  = "W18-Low-Launcher";

    const string PipeStdout = @"\\.\pipe\w18-probe-stdout-20261120";
    const string PipeStderr = @"\\.\pipe\w18-probe-stderr-20261120";
    const string PipeCtl    = @"\\.\pipe\w18-probe-ctl-20261120";

    const uint PIPE_ACCESS_INBOUND = 0x00000001;   // client writes, server reads
    const uint PIPE_TYPE_BYTE = 0x00000000;
    const uint PIPE_WAIT = 0x00000000;
    const uint PIPE_UNLIMITED_INSTANCES = 255;
    const uint PIPE_REJECT_REMOTE_CLIENTS = 0x00000008;
    const uint PROCESS_QUERY_LIMITED_INFORMATION = 0x1000;
    const uint TOKEN_QUERY = 0x0008;
    const int  TokenUser = 1, TokenIntegrityLevel = 25;
    const int  ConnectTimeoutMs = 120000;
    const int  RunTimeoutMs = 900000;

    [StructLayout(LayoutKind.Sequential)]
    struct SECURITY_ATTRIBUTES { public int nLength; public IntPtr lpSecurityDescriptor; public bool bInheritHandle; }
    [StructLayout(LayoutKind.Sequential)] struct SID_AND_ATTRIBUTES { public IntPtr Sid; public uint Attributes; }
    [StructLayout(LayoutKind.Sequential)] struct TOKEN_USER { public SID_AND_ATTRIBUTES User; }
    [StructLayout(LayoutKind.Sequential)] struct TOKEN_MANDATORY_LABEL { public SID_AND_ATTRIBUTES Label; }

    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern IntPtr CreateNamedPipeW(string name, uint openMode, uint pipeMode, uint maxInst,
        uint outBuf, uint inBuf, uint timeout, ref SECURITY_ATTRIBUTES sa);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool ConnectNamedPipe(IntPtr pipe, IntPtr ov);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool ReadFile(IntPtr h, byte[] buf, int toRead, out int read, IntPtr ov);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern bool GetNamedPipeClientProcessId(IntPtr pipe, out int pid);
    [DllImport("kernel32.dll", SetLastError = true)]
    static extern IntPtr OpenProcess(uint access, bool inherit, int pid);
    [DllImport("kernel32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern bool QueryFullProcessImageNameW(IntPtr proc, uint flags, StringBuilder name, ref int size);
    [DllImport("advapi32.dll", SetLastError = true)] static extern bool OpenProcessToken(IntPtr p, uint acc, out IntPtr tok);
    [DllImport("advapi32.dll", SetLastError = true)]
    static extern bool GetTokenInformation(IntPtr tok, int cls, IntPtr info, int len, out int ret);
    [DllImport("advapi32.dll")] static extern IntPtr GetSidSubAuthority(IntPtr sid, uint idx);
    [DllImport("advapi32.dll")] static extern IntPtr GetSidSubAuthorityCount(IntPtr sid);
    [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern bool ConvertSidToStringSidW(IntPtr sid, out IntPtr str);
    [DllImport("advapi32.dll", SetLastError = true, CharSet = CharSet.Unicode)]
    static extern bool ConvertStringSecurityDescriptorToSecurityDescriptorW(string sddl, uint rev, out IntPtr sd, IntPtr size);
    [DllImport("kernel32.dll")] static extern IntPtr LocalFree(IntPtr h);
    [DllImport("kernel32.dll")] static extern IntPtr GetCurrentProcess();

    static string SidToString(IntPtr sid)
    {
        IntPtr s;
        if (!ConvertSidToStringSidW(sid, out s)) return "ERR";
        try { return Marshal.PtrToStringUni(s); } finally { LocalFree(s); }
    }

    static string TokenUserSid(IntPtr tok)
    {
        int need;
        GetTokenInformation(tok, TokenUser, IntPtr.Zero, 0, out need);
        if (need <= 0) return "ERR";
        IntPtr buf = Marshal.AllocHGlobal(need);
        try
        {
            if (!GetTokenInformation(tok, TokenUser, buf, need, out need)) return "ERR";
            TOKEN_USER u = (TOKEN_USER)Marshal.PtrToStructure(buf, typeof(TOKEN_USER));
            return SidToString(u.User.Sid);
        }
        finally { Marshal.FreeHGlobal(buf); }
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

    static string FileSha(string path)
    {
        using (var sha = SHA256.Create())
        using (var fs = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
            return Hex(sha.ComputeHash(fs));
    }

    static string Hex(byte[] h)
    {
        var sb = new StringBuilder(h.Length * 2);
        foreach (byte b in h) sb.Append(b.ToString("X2"));
        return sb.ToString();
    }

    static string Json(string s)
    {
        var sb = new StringBuilder();
        foreach (char c in s)
        {
            if (c == '"' || c == '\\') sb.Append('\\').Append(c);
            else if (c == '\n') sb.Append("\\n");
            else if (c == '\r') sb.Append("\\r");
            else if (c == '\t') sb.Append("\\t");
            else if (c < 0x20) sb.Append("\\u").Append(((int)c).ToString("x4"));
            else sb.Append(c);
        }
        return sb.ToString();
    }

    static void Fail(int code, string why)
    {
        Console.Error.WriteLine("OBSERVER_FAIL=" + why);
        Environment.Exit(code);
    }

    // No allow for the runner, and no inherited allow for broad groups. Anything
    // unexpected stops the run instead of being reported as acceptable.
    static void CheckEvidenceDacl()
    {
        var di = new DirectoryInfo(EvidenceDir);
        if (!di.Exists) Fail(64, "evidence_dir_missing");
        DirectorySecurity ds = di.GetAccessControl();
        if (!ds.AreAccessRulesProtected) Fail(65, "inheritance_not_removed");
        string owner = ds.GetOwner(typeof(SecurityIdentifier)).ToString();
        if (owner != "S-1-5-32-544") Fail(65, "owner=" + owner);
        foreach (FileSystemAccessRule r in ds.GetAccessRules(true, true, typeof(SecurityIdentifier)))
        {
            string rsid = r.IdentityReference.ToString();
            bool write = (r.FileSystemRights & FileSystemRights.WriteData) != 0
                      || (r.FileSystemRights & FileSystemRights.CreateFiles) != 0
                      || (r.FileSystemRights & FileSystemRights.Delete) != 0;
            if (r.AccessControlType != AccessControlType.Allow || !write) continue;
            if (rsid == RunnerSid) Fail(65, "runner_has_write");
            if (rsid == "S-1-5-32-545" || rsid == "S-1-5-11" || rsid == "S-1-1-0")
                Fail(65, "broad_allow:" + rsid);
        }
    }

    static IntPtr CreatePipe(string name)
    {
        IntPtr sd;
        if (!ConvertStringSecurityDescriptorToSecurityDescriptorW(
                "D:(A;;GW;;;BA)(A;;GW;;;SY)(A;;GW;;;" + RunnerSid + ")", 1, out sd, IntPtr.Zero))
            Fail(67, "pipe_sddl");
        var sa = new SECURITY_ATTRIBUTES();
        sa.nLength = Marshal.SizeOf(typeof(SECURITY_ATTRIBUTES));
        sa.lpSecurityDescriptor = sd;
        sa.bInheritHandle = false;
        IntPtr h = CreateNamedPipeW(name, PIPE_ACCESS_INBOUND,
            PIPE_TYPE_BYTE | PIPE_WAIT | PIPE_REJECT_REMOTE_CLIENTS,
            PIPE_UNLIMITED_INSTANCES, 65536, 65536, 0, ref sa);
        LocalFree(sd);
        if (h == new IntPtr(-1)) Fail(67, "pipe_create:" + name + ":win32=" + Marshal.GetLastWin32Error());
        return h;
    }

    // Live identity of the process that connected: image path must be the deployed
    // launcher and its token must belong to w18runner.
    static void VerifyClient(IntPtr pipe, string what, out int pid, out string sid, out int il)
    {
        if (!GetNamedPipeClientProcessId(pipe, out pid) || pid <= 0) { pid = 0; sid = "ERR"; il = -1; Fail(69, "client_pid:" + what); }
        IntPtr hp = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, false, pid);
        if (hp == IntPtr.Zero) { sid = "ERR"; il = -1; Fail(69, "client_open:" + what); }
        try
        {
            var sb = new StringBuilder(1024);
            int len = sb.Capacity;
            if (!QueryFullProcessImageNameW(hp, 0, sb, ref len)) { sid = "ERR"; il = -1; Fail(69, "client_image:" + what); }
            string image = sb.ToString(0, len);
            if (!string.Equals(image, LauncherPath, StringComparison.OrdinalIgnoreCase))
            { sid = "ERR"; il = -1; Fail(69, "client_image_mismatch:" + what + ":" + image); }
            IntPtr tok;
            if (!OpenProcessToken(hp, TOKEN_QUERY, out tok)) { sid = "ERR"; il = -1; Fail(69, "client_token:" + what); }
            try
            {
                sid = TokenUserSid(tok);
                il = IntegrityRid(tok);
            }
            finally { CloseHandle(tok); }
            if (sid != RunnerSid) Fail(69, "client_sid:" + what + ":" + sid);
        }
        finally { CloseHandle(hp); }
    }

    sealed class Capture
    {
        public string Name;
        public IntPtr Pipe;
        public FileStream File;
        public long Bytes;
        public string Sha;
        public string Error;
    }

    static void CaptureTo(object state)
    {
        var c = (Capture)state;
        using (var sha = SHA256.Create())
        {
            var buf = new byte[65536];
            try
            {
                while (true)
                {
                    int read;
                    if (!ReadFile(c.Pipe, buf, buf.Length, out read, IntPtr.Zero))
                    {
                        // 109 is ERROR_BROKEN_PIPE: the writer closed, which is the normal end.
                        int err = Marshal.GetLastWin32Error();
                        if (err != 109) c.Error = "read:win32=" + err;
                        break;
                    }
                    if (read <= 0) break;
                    c.File.Write(buf, 0, read);
                    sha.TransformBlock(buf, 0, read, null, 0);
                    c.Bytes += read;
                }
                c.File.Flush();
                sha.TransformFinalBlock(new byte[0], 0, 0);
                c.Sha = Hex(sha.Hash);
            }
            catch (Exception ex) { c.Error = ex.GetType().Name + ":" + ex.Message; }
        }
    }

    static object Com(object target, string name, params object[] args)
    {
        return target.GetType().InvokeMember(name, BindingFlags.InvokeMethod | BindingFlags.GetProperty,
            null, target, args);
    }

    static object ComGet(object target, string name)
    {
        return target.GetType().InvokeMember(name, BindingFlags.GetProperty, null, target, new object[0]);
    }

    // The ctl file is still open for writing in this process, so share it for read.
    static string ReadCtl(string path)
    {
        try
        {
            using (var fs = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite))
            using (var sr = new StreamReader(fs, Encoding.ASCII))
                return sr.ReadToEnd();
        }
        catch { return null; }
    }

    // Exactly one key=value line; zero or several means "not established".
    static string CtlField(string text, string key)
    {
        if (text == null) return null;
        string found = null;
        int count = 0;
        foreach (string raw in text.Split('\n'))
        {
            string line = raw.TrimEnd('\r');
            if (!line.StartsWith(key + "=", StringComparison.Ordinal)) continue;
            count++;
            if (count == 1) found = line.Substring(key.Length + 1);
        }
        return count == 1 ? found : null;
    }

    public static int Main(string[] args)
    {
        if (args.Length != 0) return 61;

        IntPtr tok;
        if (!OpenProcessToken(GetCurrentProcess(), TOKEN_QUERY, out tok)) return 60;
        string selfSid = TokenUserSid(tok);
        int selfIl = IntegrityRid(tok);
        CloseHandle(tok);
        if (selfSid != "S-1-5-18") return 60;

        var lf = new FileInfo(LauncherPath);
        if (!lf.Exists) return 62;
        if (lf.Length != LauncherBytes) return 63;
        string launcherSha = FileSha(LauncherPath);
        if (launcherSha != LauncherSha) return 63;

        CheckEvidenceDacl();

        string fOut = Path.Combine(EvidenceDir, "probe.stdout.bin");
        string fErr = Path.Combine(EvidenceDir, "probe.stderr.bin");
        string fCtl = Path.Combine(EvidenceDir, "launcher.ctl.txt");
        string fMeta = Path.Combine(EvidenceDir, "run.meta.json");

        FileStream sOut = null, sErr = null, sCtl = null;
        IntPtr pOut = new IntPtr(-1), pErr = new IntPtr(-1), pCtl = new IntPtr(-1);
        try
        {
            // Exclusive creation first: a pre-existing file means earlier evidence is
            // present and this run must not overwrite it. The ctl file alone is shared
            // for read, because the verdict is parsed back from it in this process.
            try
            {
                sOut = new FileStream(fOut, FileMode.CreateNew, FileAccess.Write, FileShare.None);
                sErr = new FileStream(fErr, FileMode.CreateNew, FileAccess.Write, FileShare.None);
                sCtl = new FileStream(fCtl, FileMode.CreateNew, FileAccess.Write, FileShare.Read);
            }
            catch (IOException) { return 66; }

            pOut = CreatePipe(PipeStdout);
            pErr = CreatePipe(PipeStderr);
            pCtl = CreatePipe(PipeCtl);

            var caps = new Capture[]
            {
                new Capture { Name = "stdout", Pipe = pOut, File = sOut },
                new Capture { Name = "stderr", Pipe = pErr, File = sErr },
                new Capture { Name = "ctl",    Pipe = pCtl, File = sCtl }
            };

            var connectFails = new string[3];
            var conns = new Thread[3];
            for (int i = 0; i < 3; i++)
            {
                Capture cap = caps[i];
                int idx = i;
                conns[i] = new Thread(delegate()
                {
                    if (!ConnectNamedPipe(cap.Pipe, IntPtr.Zero))
                    {
                        int err = Marshal.GetLastWin32Error();
                        if (err != 535) connectFails[idx] = "win32=" + err;
                    }
                });
                conns[i].IsBackground = true;
                conns[i].Start();
            }

            // Trigger the launcher only after all three servers exist.
            object svc = Activator.CreateInstance(Type.GetTypeFromProgID("Schedule.Service"));
            Com(svc, "Connect", null, null, null, null);
            object folder = Com(svc, "GetFolder", "\\");
            object task = Com(folder, "GetTask", TaskLauncher);
            string taskXml = ComGet(task, "Xml").ToString();
            DateTime started = DateTime.UtcNow;
            Com(task, "Run", "");

            foreach (Thread t in conns) t.Join(ConnectTimeoutMs);
            for (int i = 0; i < 3; i++)
            {
                if (conns[i].IsAlive) Fail(69, "pipe_connect_timeout:" + caps[i].Name);
                if (connectFails[i] != null) Fail(68, "pipe_connect:" + caps[i].Name + ":" + connectFails[i]);
            }

            int cpidOut, cpidErr, cpidCtl, cilOut, cilErr, cilCtl;
            string csidOut, csidErr, csidCtl;
            VerifyClient(pOut, "stdout", out cpidOut, out csidOut, out cilOut);
            VerifyClient(pErr, "stderr", out cpidErr, out csidErr, out cilErr);
            VerifyClient(pCtl, "ctl", out cpidCtl, out csidCtl, out cilCtl);
            if (cpidOut != cpidErr || cpidErr != cpidCtl) Fail(69, "client_pid_inconsistent");
            if (csidOut != csidErr || csidErr != csidCtl) Fail(69, "client_sid_inconsistent");
            if (cilOut != cilErr || cilErr != cilCtl) Fail(69, "client_il_inconsistent");

            var readers = new Thread[3];
            for (int i = 0; i < 3; i++)
            {
                readers[i] = new Thread(CaptureTo);
                readers[i].IsBackground = true;
                readers[i].Start(caps[i]);
            }
            DateTime deadline = started.AddMilliseconds(RunTimeoutMs);
            foreach (Thread t in readers)
            {
                int left = (int)Math.Max(0, (deadline - DateTime.UtcNow).TotalMilliseconds);
                t.Join(left);
                if (t.IsAlive) Fail(69, "capture_timeout");
            }
            foreach (Capture c in caps)
                if (c.Error != null) Fail(69, "capture_error:" + c.Name + ":" + c.Error);

            string stateText = "";
            for (int i = 0; i < (RunTimeoutMs / 500); i++)
            {
                stateText = ComGet(task, "State").ToString();
                if (stateText != "4") break;
                Thread.Sleep(500);
            }
            string lastResult = ComGet(task, "LastTaskResult").ToString();
            string lastRun = ComGet(task, "LastRunTime").ToString();
            long elapsed = (long)(DateTime.UtcNow - started).TotalMilliseconds;

            // The probe's exit code and the launcher's own end marker decide the result.
            // Writing run.meta.json is evidence of what happened, never a pass.
            string ctlText = ReadCtl(fCtl);
            string resumed = CtlField(ctlText, "probe_resumed");
            string obtained = CtlField(ctlText, "probe_exit_obtained");
            string probeExitText = CtlField(ctlText, "probe_exit");
            string launcherExit = CtlField(ctlText, "launcher_exit");
            string ctlVerdict = "incomplete";
            int probeExit = -1;
            if (resumed == "yes" && obtained == "yes" && probeExitText != null
                && int.TryParse(probeExitText, out probeExit) && probeExit >= 0 && probeExit <= 255)
                ctlVerdict = "consistent";

            var meta = new StringBuilder();
            meta.Append("{\n");
            meta.Append("  \"observer\": {\"sid\": \"").Append(Json(selfSid)).Append("\", \"il\": ").Append(selfIl).Append("},\n");
            meta.Append("  \"launcher\": {\"path\": \"").Append(Json(LauncherPath))
                .Append("\", \"bytes\": ").Append(lf.Length)
                .Append(", \"sha256\": \"").Append(launcherSha).Append("\"},\n");
            meta.Append("  \"task\": {\"name\": \"").Append(TaskLauncher)
                .Append("\", \"state_after\": \"").Append(Json(stateText))
                .Append("\", \"last_task_result\": \"").Append(Json(lastResult))
                .Append("\", \"last_run_time\": \"").Append(Json(lastRun)).Append("\"},\n");
            meta.Append("  \"client\": {\"pid\": ").Append(cpidOut)
                .Append(", \"sid\": \"").Append(Json(csidOut))
                .Append("\", \"il\": ").Append(cilOut).Append("},\n");
            meta.Append("  \"streams\": {\n");
            for (int i = 0; i < caps.Length; i++)
            {
                meta.Append("    \"").Append(caps[i].Name).Append("\": {\"bytes\": ").Append(caps[i].Bytes)
                    .Append(", \"sha256\": \"").Append(caps[i].Sha).Append("\"}");
                meta.Append(i == caps.Length - 1 ? "\n" : ",\n");
            }
            meta.Append("  },\n");
            meta.Append("  \"ctl\": {\"verdict\": \"").Append(Json(ctlVerdict))
                .Append("\", \"probe_exit\": ").Append(probeExit)
                .Append(", \"resumed\": \"").Append(Json(resumed ?? ""))
                .Append("\", \"launcher_exit\": \"").Append(Json(launcherExit ?? ""))
                .Append("\"},\n");
            meta.Append("  \"elapsed_ms\": ").Append(elapsed).Append(",\n");
            meta.Append("  \"task_xml\": \"").Append(Json(taskXml)).Append("\"\n");
            meta.Append("}\n");

            using (var metaFs = new FileStream(fMeta, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            {
                byte[] b = Encoding.ASCII.GetBytes(meta.ToString());
                metaFs.Write(b, 0, b.Length);
                metaFs.Flush();
            }

            // 72: the launcher's control channel does not establish that the probe ran
            //     and returned a code. 73: the probe ran and failed. 74: the task result
            //     disagrees with its own control channel. Only 0 means a probe pass.
            if (ctlVerdict != "consistent") return 72;
            if (probeExit != 0) return 73;
            if (lastResult != "0") return 74;
            return 0;
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine("OBSERVER_EXCEPTION=" + ex.GetType().Name + ":" + ex.Message);
            return 70;
        }
        finally
        {
            if (sOut != null) sOut.Dispose();
            if (sErr != null) sErr.Dispose();
            if (sCtl != null) sCtl.Dispose();
            if (pOut != new IntPtr(-1)) CloseHandle(pOut);
            if (pErr != new IntPtr(-1)) CloseHandle(pErr);
            if (pCtl != new IntPtr(-1)) CloseHandle(pCtl);
        }
    }
}
