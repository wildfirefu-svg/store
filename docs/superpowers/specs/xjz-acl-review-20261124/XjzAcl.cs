// Review candidate for Windows/.NET Framework. No command-line override.
using System;
using System.ComponentModel;
using System.IO;
using System.Runtime.InteropServices;
using System.Security.AccessControl;
using System.Security.Principal;
using Microsoft.Win32.SafeHandles;

internal static class XjzAcl
{
    const string Root = @"E:\", Target = @"E:\XJZ";
    const string UserSid = "S-1-5-21-3332233635-447149748-3300521886-500";
    const string RootBefore = "O:SYG:SYD:(A;OICIIO;SDGXGWGR;;;AU)(A;;0x1301bf;;;AU)(A;;FA;;;SY)(A;OICIIO;GA;;;SY)(A;OICIIO;GA;;;BA)(A;;FA;;;BA)(A;;0x1200a9;;;BU)(A;OICIIO;GXGR;;;BU)";
    const string Before = "O:BAG:S-1-5-21-3332233635-447149748-3300521886-513D:(A;ID;FA;;;BA)(A;OICIIOID;GA;;;BA)(A;ID;FA;;;SY)(A;OICIIOID;GA;;;SY)(A;ID;0x1301bf;;;AU)(A;OICIIOID;SDGXGWGR;;;AU)(A;ID;0x1200a9;;;BU)(A;OICIIOID;GXGR;;;BU)";
    const string After = "O:BAG:S-1-5-21-3332233635-447149748-3300521886-513D:P(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;;0x1200ab;;;" + UserSid + ")(A;OIIO;0x12019f;;;" + UserSid + ")";
    const AccessControlSections Parts = AccessControlSections.Owner | AccessControlSections.Group | AccessControlSections.Access;

    [StructLayout(LayoutKind.Sequential)]
    struct FileInfo {
        public uint Attributes, CreationLo, CreationHi, AccessLo, AccessHi, WriteLo, WriteHi,
            VolumeSerial, SizeHi, SizeLo, Links, IndexHi, IndexLo;
    }
    [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
    static extern SafeFileHandle CreateFileW(string name, uint access, uint share, IntPtr sd,
        uint disposition, uint flags, IntPtr template);
    [DllImport("kernel32.dll", SetLastError=true)]
    static extern bool GetFileInformationByHandle(SafeFileHandle h, out FileInfo info);
    [DllImport("advapi32.dll", SetLastError=true)]
    static extern bool GetKernelObjectSecurity(SafeFileHandle h, uint parts, [Out] byte[] sd, uint n, out uint needed);
    [DllImport("advapi32.dll", SetLastError=true)]
    static extern bool SetKernelObjectSecurity(SafeFileHandle h, uint parts, byte[] sd);

    static void Require(bool ok, string label) { if (!ok) throw new InvalidOperationException(label); }
    static SafeFileHandle Open(string name, uint access, uint share) {
        // OPEN_EXISTING; BACKUP_SEMANTICS and OPEN_REPARSE_POINT, no following final link.
        var h = CreateFileW(name, access, share, IntPtr.Zero, 3, 0x02200000, IntPtr.Zero);
        if (h.IsInvalid) throw new Win32Exception(Marshal.GetLastWin32Error(), "open " + name);
        return h;
    }
    static void Identity(SafeFileHandle h, bool target) {
        FileInfo f;
        if (!GetFileInformationByHandle(h, out f)) throw new Win32Exception();
        Require((f.Attributes & 0x410) == 0x10 && f.VolumeSerial == 0x19C20E80, "volume/directory/reparse");
        if (target) Require((((ulong)f.IndexHi << 32) | f.IndexLo) == 0x00990000000021F3UL, "file ID");
    }
    static string ReadSd(SafeFileHandle h) {
        uint n;
        bool ok = GetKernelObjectSecurity(h, 7, null, 0, out n);
        Require(!ok && Marshal.GetLastWin32Error() == 122 && n > 0 && n <= 65536, "SD size");
        byte[] bytes = new byte[n];
        if (!GetKernelObjectSecurity(h, 7, bytes, (uint)bytes.Length, out n)) throw new Win32Exception();
        return new RawSecurityDescriptor(bytes, 0).GetSddlForm(Parts);
    }
    static void CheckSd(SafeFileHandle h, string expected) {
        Require(ReadSd(h) == new RawSecurityDescriptor(expected).GetSddlForm(Parts), "owner/group/DACL mismatch");
    }
    static void Empty() {
        using (var it = Directory.EnumerateFileSystemEntries(Target).GetEnumerator())
            Require(!it.MoveNext(), "directory not empty");
    }
    static void RequireMaintenanceEvidence() {
        // A share-read open excludes conflicting data writes/deletes, NOT all
        // metadata-only handles. No approved maintenance proof exists yet.
        // Do not replace with a command-line switch or a user-supplied assertion.
        throw new InvalidOperationException("UNPROVEN: old metadata-write handles and concurrent creation");
    }
    public static int Main(string[] args) {
        bool submitted = false;
        try {
            Require(args.Length == 0, "unexpected argument");
            using (var id = WindowsIdentity.GetCurrent()) {
                Require(id.User.Value == UserSid && new WindowsPrincipal(id).IsInRole(WindowsBuiltInRole.Administrator), "operator");
            }
            var drive = new DriveInfo(Root);
            Require(drive.DriveType == DriveType.Fixed && drive.DriveFormat == "NTFS", "drive");
            using (var root = Open(Root, 0x20080, 3))
            using (var target = Open(Target, 0x60081, 1)) {
                Identity(root, false); Identity(target, true);
                CheckSd(root, RootBefore); CheckSd(target, Before); Empty();
                Console.WriteLine("PRE=" + ReadSd(target));
                RequireMaintenanceEvidence();
                var sd = new RawSecurityDescriptor(After);
                byte[] bytes = new byte[sd.BinaryLength];
                sd.GetBinaryForm(bytes, 0);
                submitted = true;
                // Protected DACL only. No owner/group/SACL write or tree walk.
                if (!SetKernelObjectSecurity(target, 0x80000004u, bytes)) throw new Win32Exception();
                CheckSd(target, After); CheckSd(root, RootBefore); Identity(target, true); Empty();
                Console.WriteLine("POST=" + ReadSd(target));
            }
            return 0;
        } catch (Exception e) {
            Console.Error.WriteLine("submitted=" + submitted + "; " + e.Message);
            return submitted ? 2 : 1;
        }
    }
}
