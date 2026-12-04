# W-18 暂存引导链方案（owner-stager-bootstrap-plan）

2026-11-21。**供裁定，未执行。** 关系：ADJ-20261121-012 唯一下一步；011 单次账号票仍有效、未消费。本件不含可执行件，不含新增暂存器版本；未建账号、未建目录或文件、未编译、未部署、未启动父端。

## §0 本件回答的问题

在现行执行策略与本机现有条件下，是否存在一条满足下列全部条件的引导链，可以在不依赖暂存器草案 `Add-Type` 的前提下完成首次暂存，并让机主在首次提交前独立核验将加载的对象与受保护的路径：

1. 创建即施加审定最终 SD，不用已存在目录，不先建后补权限；
2. 目标存在即失败（排他），两正文不覆盖；
3. 正文来源是受审 Markdown 的固定行区间（父端单围栏；子端需由 v3 文档与 r3 补丁重建），不是内存求值、不是改策略、不是解除区域标记；
4. 机主可在加载前以长度与完整 SHA 核验对象，且加载方式是正常的 `-File`，不是把围栏粘贴进控制台；
5. 全程不使用编译器与用户可写临时目录作为信任边界。

## §1 结论（先给）

1.1 **本机没有任何“事先可用的受信工具”能独立完成首次暂存。** 逐项排除见 §2.2。既有工具最多覆盖其中一两个条件，没有任何一个能同时满足 §0 的 1–4。

1.2 **`Add-Type` 可以去掉**：本机 PowerShell 5.1 的 BCL 已具备“同一调用施加 DirectorySecurity”与“rename 到固定名即排他”的能力，反射结果见 §2.3。走这条路线不需要编译器、不需要 csc、不写 TEMP/TMP，ADJ-012 的两条阻断（编译早于建根、编译临时位置未证）在技术上不再成立。

1.3 因此缺的不是能力，而是三项授权（§6）：第四件固定正文的载体与字节 pin；机主“复制落位 + 双条件核验 + `-File` 一次”的许可（含 16:13 拒绝原因的复验）；对“排他由 rename 提供”这一语义的裁定。三项未获裁定前，按 011 与 012 的现行授权，结论是**缺失项如下、不可执行**，不迭代暂存器草案。

## §2 只读事实（本机，2026-11-21，六次只读 PowerShell 探测）

### 2.1 宿主与策略

- 宿主：`C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe`，5.1.19041.7181 x64，455,680 B，SHA-256 `9785001B0DCF755EDDB8AF294A373C0B87B2498660F724E76C4D53F9C217C7A3`，Authenticode Valid（Microsoft Windows）。
- 策略：MachinePolicy/UserPolicy/Process/LocalMachine = Undefined，CurrentUser = RemoteSigned，有效值 RemoteSigned。
- 本轮探测进程本身是提升的（ELEV=True，Session 1，用户 `WIN-EEP6N48S43B\Administrator`），仅用于只读读取；011 禁止 Harness 代跑暂存，本轮没有借提升做任何写操作。

### 2.2 既有工具与排除理由

均位于 System32，均 Authenticode Valid：

| 工具 | 长度 | SHA-256（前缀） | 为什么不能单独完成首次暂存 |
| --- | --- | --- | --- |
| icacls.exe | 39,424 | 222EA0E9… | 只能对已存在对象设置/编辑 ACL；不能在同一创建调用中施加 SD，也不能提供“存在即失败” |
| takeown.exe | 66,560 | 57B3CFA9… | 只改所有者；不创建对象，不施加 SD |
| robocopy.exe | 172,544 | 42B03B12… | 可 `/SEC` 复制 SD，但目标是先创建再复制 ACL，且无 CREATE_NEW 等价语义；不能从 Markdown 行区间重建子端正文 |
| certutil.exe | 1,679,872 | FD1670B4… | 哈希/编码工具；不创建受保护对象 |
| notepad.exe | 200,704 | DA5807BB… | 可写文本；不施加 SD、不排他、不核验、不重建行区间 |
| powershell.exe | 455,680 | 9785001B… | 是加载宿主，不是暂存实现；它仍需要一个已核验的固定正文才能运行 |

结论：不存在“事先可用”的工具能同时满足创建时 SD、排他、正文重建、逐字节核验四项。组合使用（例如 robocopy 复制 + icacls 补权限）恰好违反 011 的“创建时即施加、不先建后补”。

### 2.3 BCL 能力（无 `Add-Type`，反射所得）

- `[System.IO.Directory]::CreateDirectory(string, [System.Security.AccessControl.DirectorySecurity])` 存在，返回 `DirectoryInfo`。**注意**：目标已存在时它复用并返回，不抛错——BCL 没有“目录 CREATE_NEW”原语。
- `[System.IO.Directory]::Move(string, string)` 存在；目标存在即抛，同卷 rename 保留对象 SD 与所有者。
- `[System.IO.Directory]::GetAccessControl/SetAccessControl`、`[System.IO.File]::GetAccessControl` 存在。
- `[System.IO.FileStream]` 构造器 `(string, FileMode, FileSystemRights, FileShare, int, FileOptions, FileSecurity)` 存在——可 `CreateNew` + 创建时 FileSecurity。
- `[System.Security.AccessControl.DirectorySecurity]::SetSecurityDescriptorSddlForm(string)` 存在。
- 类型 `System.IO.FileSystemAclExtensions` **不存在**（不要按 .NET Core 的扩展方法写法设计）。

### 2.4 目标路径、祖先与 ACL

- `C:\`：owner `NT SERVICE\TrustedInstaller`，非 reparse。
- `C:\ProgramData`：owner `NT AUTHORITY\SYSTEM`，非 reparse；SDDL `O:SYG:SYD:PAI(A;OICIIO;GA;;;CO)(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x1200a9;;;BU)(A;CI;DCLCRPCR;;;BU)`。BCL 可读（owner S-1-5-18 可解析）。
- `C:\Program Files`：owner `NT SERVICE\TrustedInstaller`，非 reparse；SDDL `O:S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464G:S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464D:PAI(A;OICIIO;GA;;;CO)(A;OICIIO;GA;;;SY)(A;;0x1301bf;;;SY)(A;OICIIO;GA;;;BA)(A;;0x1301bf;;;BA)(A;OICIIO;GXGR;;;BU)(A;;0x1200a9;;;BU)(A;CIIO;GA;;;S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464)(A;;FA;;;S-1-5-80-956008885-3418522649-1831038044-1853292631-2271478464)(A;;0x1200a9;;;AC)(A;OICIIO;GXGR;;;AC)(A;;0x1200a9;;;S-1-15-2-2)(A;OICIIO;GXGR;;;S-1-15-2-2)`。对 BU 只有只读执行（0x1200a9），对 BA 有 Modify（0x1301bf）——即**非管理员不能在该目录创建、替换或删除文件**。
- `C:\Windows`：同上结构，非 reparse。
- 目标缺席：`C:\ProgramData\W18-Owner-20261121` 不存在；暂存名 `C:\ProgramData\W18-Owner-20261121.stage-20261121` 不存在；三个候选载体路径（Program Files 根、ProgramData 根、Windows 根下的同名 .ps1）均不存在。

### 2.5 账号

`w18runner` 不存在：`net user` 退出码 2（“The user name could not be found.”）；`Get-LocalUser` 抛“User w18runner was not found.”；`NTAccount.Translate` 失败；`Win32_UserAccount` 查询为空。另记：`[ADSI]"WinNT://./w18runner,user"` 是惰性绑定，会给出 Name 为空的伪“存在”，不可作证据。

### 2.6 流与区域

r4 文档、v3 文档、暂存器草案、`G:/project/agent-a5-lowil-zone-001/w18-feeder-20261119b.ps1`（16,326 B / `bd17faad…`）均只有 `:$DATA` 一个流，无 `Zone.Identifier`。G: 为 Fixed 卷、NTFS、卷名“娱乐”、108.91 GB 已用 / 13.22 GB 可用，非网络盘，因此不存在“从网络位置复制带入 MOTW”的路径。

### 2.7 无法解释的 16:13 拒绝

2026-11-19 16:13 用 `-NoProfile -NonInteractive -File G:\...\w18-feeder-20261119b.ps1` 启动时，返回“cannot be loaded … is not digitally signed … FullyQualifiedErrorId : UnauthorizedAccess”。本轮可核实的只有现在：有效策略 RemoteSigned、该文件无 MOTW、仅 `:$DATA`；16:13 当时的策略与流状态没有留下证据，不能用现在的事实推翻当时的报错。本轮无法复现，也不推断机主控制台的行为。该次调用已消费一次许可，本轮不重试。**这一项必须在机主首次提交前以其实际使用的提升控制台只读复验**（§3.2、§6 的 M2），复验不通过即停，不绕过。

### 2.8 固定输入身份（与 011 票一致，复算相符）

| 对象 | 长度 | SHA-256 |
| --- | --- | --- |
| r4 文档 `v7/2026-11-21-w18-owner-account-review-r4.md` 整件 | 43,547 | `05dbe0f01252b2df15173a781ac12f0c9f760df96b50b649e07efba7b7b56b11` |
| 父端正文 r4 围栏 115–639 内容（523 行） | 29,816 | `f44b8bfb5f294b804561aaf1ddbac1fd94df3402c0da0cdd3c8ab526af2dd8fd` |
| v3 文档 `v7/2026-11-21-w18-readback-v3-review.md` 整件 | 64,223 | `fc419bdaa25f07e6046ba4adf962f962a998808362d4fe2528cef9c83b55bec6` |
| r3 文档 `v7/2026-11-21-w18-owner-account-review-r3.md` 整件 | 50,201 | `9db71abbf1816cc851df75f69d17e37faf4e851741bc631876090459920b0e46` |
| 补丁 A''（r3 行 73–130，58 行） | 4,128 | `f5bca65cba65d2ba59d68a7c788ae51311062ade9750120f94bff9cfd6adb6e0` |
| 子端正文（重建，954 行） | 51,107 | `15584e39b37115d8da843c67c6e6e105670dbf416e7121abe78d3cd5e508c07a` |
| 子端反例（r2 补丁重建，954 行） | 51,047 | `b52b0d038c447b3970238d912fb86acb83dfc5a3afbf70f9d333fb4f11883b0d` |
| 010 裁定整件 | 1,679 | `1ba05f9dfcaec5cb30a83d715cd22946778e6baed1c320b08019ceedba6238a0` |

重建配方（已逐字节复现）：postimage = v3 行 1–447 + 补丁 A'' + v3 行 472–1044 = 1,078 行；child = postimage 行 36–989 = 954 行。若误用 r2 补丁（r2 行 87–144），得到 51,047 B 的反例，必须被拒绝。

## §3 拟议链 R1（描述，不含代码）

### 3.1 载体与落位（需裁定）

第四件固定正文 `.ps1` 必须以**文件**形式存在，不能从 Markdown 围栏粘贴执行。落位候选：

- **P1（推荐）** `C:\Program Files\w18-owner-bootstrap-20261121.ps1`。父目录属 TrustedInstaller，BA 有 Modify、BU 只读执行；非管理员不能创建、替换或删除。机主以复制方式落位（不是把仓库正文粘进控制台），落位前核目标不存在，落位后核长度 + 完整 SHA + 仅 `:$DATA` + 无 MOTW + 所有者/ACL，再以 `-File` 一次运行。
- **P2** 机主自身配置目录下的固定路径（例如 `C:\Users\Administrator\W18-Stage-20261121\`）。仅该用户与管理员可写；需要多一步目录创建，且不如 P1 的“既有受信父目录”直观。

两处都在 011 已列写面之外，因此都需要 §6 的 M2 授权。本方案不预设机主用哪种方式复制（资源管理器或一条 `copy` 命令均可，都是文件操作，不是执行仓库正文）。

### 3.2 加载方式

`C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe -NoProfile -NonInteractive -File <载体绝对路径>`，单次调用。此处外层可以用 `-NonInteractive`（引导正文不需要 `Read-Host`）；父端调用仍按 011 票面，外层不带 `-NonInteractive`。

### 3.3 引导正文的算法契约（仅契约，本轮不交正文）

- 阶段 0（自身与宿主，失败 80）：进程 EXE 路径与 SHA、`$PSVersionTable.PSVersion`、`Is64BitProcess`、载体文件长度 + 自身 SHA 是否等于嵌入式 pin、载体仅 `:$DATA`、无 MOTW。
- 阶段 1（输入，失败 81）：§2.8 六件按“长度 + 完整 SHA”双条件核验；再按配方重建子端，与 51,107/`15584e39…` 比对；同时构造 r2 反例，确认不等于 51,047/`b52b0d03…`。
- 阶段 2（目标前置，失败 82）：固定根与暂存名均不存在；`C:\ProgramData` 非 reparse、owner 为 S-1-5-18；当前主体为提升的 Administrators。
- 阶段 3（建根，失败 83/84）：以暂存名用 `CreateDirectory(path, DirectorySecurity)` 创建，SD 为 `O:BAD:P(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;0x1200a9;;;BU)`；随后以 BCL 复核最终 SDDL、owner、非 reparse；再 `Directory.Move` 到固定根（目标存在即抛，排他由此提供），复核移动后 SD 与 owner 未变。
- 阶段 4（两正文，失败 85/86）：`FileStream(CreateNew)` + 创建时 `FileSecurity` 写入父端与子端，SD 为 `O:BAD:P(A;;FA;;;SY)(A;;FA;;;BA)(A;;0x1200a9;;;BU)`；逐字节读回，长度与 SHA 相等才继续；不覆盖、不改名。
- 阶段 5（收尾，成功 0）：输出固定行（每个对象的路径/长度/SHA/SDDL）；不建账号、不改组、不改策略、不启动父端、不清理、不重试。
- 任一阶段失败：立即停，保留现场，输出失败阶段编号与最后一项已核对象；不进入下一阶段。

### 3.4 与票面的一致性

R1 只做 011 票面的“暂存”部分：固定根 + 两正文；父端仍由机主按 011 的唯一调用启动，本方案不替代、不改写父端。若 R1 失败，011 票按票面“首次提交即消费”处理，不重试、不清理。

### 3.5 预计写面（R1 若获批）

1. 载体 `C:\Program Files\w18-owner-bootstrap-20261121.ps1`：由机主复制落位，不是正文创建；落位前目标必须不存在。
2. `C:\ProgramData\W18-Owner-20261121.stage-20261121`：暂存目录，成功后消失；失败时保留。
3. `C:\ProgramData\W18-Owner-20261121\`：固定根，经 rename 出现。
4. `C:\ProgramData\W18-Owner-20261121\owner-parent-v3.ps1`（29,816 B / `f44b8bfb…`）与 `w18-readback-v3.ps1`（51,107 B / `15584e39…`）。

除此之外不写注册表、不改策略、不改组、不建账号、不启动父端、不清理。未证活动只在 §5 与 §7 列出（PS 引擎/CLR 内部缓存、ETW、预读）。

## §4 语义差异（需裁定）

单次 `CreateDirectoryW`（草案所用）可以做到“目标存在即失败 + 同一调用施加 SD”。BCL 路线没有目录 CREATE_NEW：排他点发生在 `Directory.Move`，SD 施加于暂存对象、rename 不改变对象 SD。两者对最终对象的可见结果相同（固定名不存在才出现、创建时即有最终 SD、所有者不变），但“创建调用本身即排他”的字面要求只有编译路线能满足。

因此请裁定：是否接受以 rename 提供排他（§3.3 阶段 3）。若不接受，则本机不存在“无编译 + 创建时排他”的合规路径，结论回到 §6 的缺失项，不提出编译路线。

## §5 编译与临时目录

- R1 不编译：不调用 csc，不调用 `Add-Type`，不落程序集。csc 仅为被排除项记录：`C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe` 存在，2,759,232 B，SHA-256 `4A6D0864E19C0368A47217C129B075DDDF61A6A262388F9D21045D82F3423ED7`（与 ADJ-012 记录一致）。
- 若走编译路线，`Add-Type` 会用管理员常规 TEMP：`C:\Users\Administrator\AppData\Local\Temp`，owner `BUILTIN\Administrators`，DACL 含该用户与 LA 的可写 ACE——这正是 ADJ-012 拒绝的理由，本方案不采用，也不把它当作信任边界。
- R1 预期临时写入为零（只用 BCL 与 `System.DirectoryServices`，后者为 GAC 程序集，不落盘；不使用 cmdlet 模块以避免 autoload）。**未证**：PowerShell 引擎/CLR 自身可能写 `%LOCALAPPDATA%\Microsoft\Windows\PowerShell\ModuleAnalysisCache`、ETW 或预读；本方案不声称“零写入已被证明”，只声称“不使用 TEMP 作为编译/落位位置”。

## §6 缺失项（按现行授权，M1–M3）

- **M1 第四件正文的载体与 pin。** 011 只钉父子两正文；012 未授权新增可加载正文。缺一份固定 `.ps1` 正文及其长度 + 完整 SHA，且其字节需先经评审。
- **M2 落位与加载许可。** 缺“机主把该正文复制到 §3.1 的受保护路径、核长度/SHA/流/所有者、再以 `-File` 一次运行”的明确许可；缺 16:13 签名拒绝原因在机主实际控制台的只读复验；缺对落位点（P1/P2，均在 011 写面之外）的裁定。
- **M3 Move 语义裁定。** 见 §4。

三项任一未获裁定，本方案即“找不到不依赖该 `Add-Type` 的合规引导方式”：缺失项如上，不继续迭代暂存器草案。若裁定接受 R1，下一次交付是 M1 的固定正文（附 pin），交付后仍须再次裁定才可执行；本轮不预生成该正文。

## §7 未证与残余风险

1. 16:13 拒绝原因未定；在机主控制台复验前，R1 的可加载性只是设计推断。
2. 排他由 rename 提供，与“创建调用即排他”不完全等价（§4）。
3. P1 位于系统目录根，属不寻常落位；虽为仅管理员可写，仍可能被裁定为不可接受。
4. 另一管理员可预建暂存名或抢先 Move（拒绝服务，不产生错误内容）；非管理员不能在 P1 替换载体。
5. 最终 SDDL 字符串未在本机以实际创建验证（本轮禁止创建），仅由 BCL 能力与 r4 既有 Move 模式推导。
6. 机主复制与 `-File` 之间存在 TOCTOU 窗；缓解是落点仅管理员可写 + 核验后立即运行 + 失败保留。
7. PowerShell 自身缓存/ETW 写入未证为零（§5）。

## §8 未执行声明

本轮只读：六次 `-NoProfile -NonInteractive` 的 PowerShell 只读探测（宿主/策略/BCL 反射/ACL/账号/流/工具身份/驱动/OS/子端配方复算）与文件读取；未创建账号、未创建目录或文件、未编译、未部署、未运行探针、未启动父端、未消费 011 票。
