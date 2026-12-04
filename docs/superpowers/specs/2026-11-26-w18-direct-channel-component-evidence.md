# W-18 直接暂存候选：Windows .NET Framework x64 BCL 组件身份证据

2026-11-26。供 ADJ-20261125-008 的取消 P1 路线审阅；是组件证据，不是整条交付渠道已合格的证明，不是新票。

**本轮实测。** 用本机 System32 下的 Windows PowerShell 只读反射，System.IO.FileStream 的 Assembly.Location 为 C:\Windows\Microsoft.NET\Framework64\v4.0.30319\mscorlib.dll。对该磁盘文件独立读取：

- 5,439,464 B；文件版本 4.8.4084.0 built by: NET48REL1；SHA-256 DFEEF20A1F2A689EE2274D9565BB0CDC737FB37182CC2D283D0319AD6C83E966。
- Windows Authenticode 状态 Valid；签名者 CN=Microsoft Windows, O=Microsoft Corporation, L=Redmond, S=Washington, C=US；证书指纹 B2732A60F9D0E554F756D87E7446A20F216B4F73。
- 反射可见 FileStream(String, FileMode, FileSystemRights, FileShare, Int32, FileOptions, FileSecurity) 及 Directory.CreateDirectory(String, DirectorySecurity)。只枚举签名，没有调用创建接口。前者能表达 CreateNew 与创建权限参数；后者的存在不证明目录名排他。程序集位置和磁盘签名不是实际提升会话或其调用者的身份见证。

**交付对象对照。** 本轮用 Get-FileHash 独立读私有目录 C:\Users\Administrator\XJZ-Staging：owner-parent-v3.ps1 为 29816 B / F44B8BFB5F294B804561AAF1DDBAC1FD94DF3402C0DA0CDD3C8AB526AF2DD8FD；w18-readback-v3.ps1 为 51107 B / 15584E39B37115D8DA843C67C6E6E105670DBF416E7121ABE78D3CD5E508C07A。历史[联合送审稿](2026-11-25-w18-m2-joint-review.md)登记机主签署的私有暂存器 v1.1 为 9194 B / D41BB039AE602E8899AEA91ADE90050A511D0571A803F45BF96F8EABBAB9D50D；本轮未重验该暂存器签名，未把私有目录当作提升输入。

**缺的具体证据。** 011 的拟写入者是机主提升会话；目标是 C:\ProgramData\W18-Owner-20261121 下上述两件，不是私有输出目录。BCL 是库，不是自行选择两个批准输入并执行既定门序的发布工具。尚无受审的直接调用者及其提升前防替换证据，亦无该渠道对目录抢占的排他拒绝、根与两件创建时最终 SD、独立对象读回及至加载时防替换的证明。私有目录两个哈希相符不能补足这些缺口。不得以复制、粘贴执行或试跑补证。

仅记录文档；不触发样件制作、证书信任、载荷执行或 P1 落位，不消费 011。
