# W-18 方案 C：部署与加载探针（修订 3，送审；未执行）

日期：2026-11-20（Asia/Shanghai）。状态：**纸面送审**。未建账号、组、任务或目录；未改 ACL、完整性标签或执行策略；未编译；未运行任何脚本；未部署；未跑探针或 W。

对应 [ADJ-20261120-004](G:/project/agent/docs/handoffs/2026-11-20-w18-v2-provision-and-probe-adjudication.md)：保留 C 方向，仅批设计；本稿是**一份收敛后的合同**，不是对 v2 的补丁堆叠。

## 零、对三项阻断的处置

| 裁定阻断 | v2 的事实 | 修订 3 |
| --- | --- | --- |
| `-ExecutionPolicy Bypass` | 启动器第 114 行改了子进程有效策略 | **删除**。命令行只剩 `-NoProfile -NonInteractive -File <绝对路径>` |
| `--` 与 `args[0]` 不匹配 | 任务给 `--`，源码把 `args[0]` 当脚本 | 启动器**零参数**：`args.Length != 0` 即退 80；脚本路径是编译期常量 |
| 目录前缀＋扩展名不是脚本 pin | 只证明“在该目录、以 .ps1 结尾” | 精确路径 + 文件 SHA-256（探针、powershell.exe 各一） |
| 身份不是前置门 | `IL_AFTER` 是写死字符串 | 运行 SID／非管理员／自身 IL 为 Medium 三道前置门；降权后**重新查询**读回 Low；子进程启动后**打开其令牌**核对 SID 与 IL |
| 无捕获与日志落点 | 无外层原始双流方案 | 启动器排他建 `probe.stdout.bin` / `probe.stderr.bin` / `probe.meta.json`；探针自身不写日志 |
| 无回滚 | v2 摘要声称自动回滚，与脚本不符 | **不修**：本稿明确无回滚、失败保留现场，并撤回该表述 |
| 正控未验 Low | sentinel 只授 Modify，未配置/验证 Low 标签 | sentinel 与 evidence 都设 Low 标签并读回；无法写入即 81 |

## 一、本目录只有这三个文件属于现行合同

| 文件 | 字节 | SHA-256 | 角色 |
| --- | --- | --- | --- |
| [load-probe-20261120-v3.ps1](G:/project/agent/docs/superpowers/specs/2026-11-20-w18-probe-request/load-probe-20261120-v3.ps1) | 8,588 | `88C2BE8AED641739186B41231C04839924051D493CDFECB453DE5209AAD76001` | 探针正文（**审核副本**，含两个占位符） |
| [provision-20261120-v3.ps1](G:/project/agent/docs/superpowers/specs/2026-11-20-w18-probe-request/provision-20261120-v3.ps1) | 20,064 | `090D2AC3726102BE1FF30B5174B18EB97A7D2B6831139206D55B1EDFB3A71E84` | 部署脚本（**只由机主执行**） |
| [方案 C 启动链](G:/project/agent/docs/superpowers/specs/2026-11-20-w18-c-launch-chain.md) | 24,182 | `1BE960B176314620F00A173FD311A0C8DDD3A37CC6A1D3CF3DF623DB2A32868C` | 启动器源码、任务、返回码（未编译） |

两件 `.ps1` 都是纯 ASCII、无 BOM、CR 0、单尾 LF；用 Windows PowerShell 5.1.19041.7181 的 `Parser.ParseFile` 静态解析：探针 1,309 tokens / 0 errors，部署 2,352 / 0。**解析不等于运行**，两者都未被编译器或执行器验证过。

**探针的两个占位符**（`__W18_RUNNER_SID__`、`__W18_PROBE_SHA256__`）由机主在复制前替换；替换后的文件必须重新计算字节数与 SHA，并把新 SHA 写进启动器常量。上面 8,588 / `88C2BE8A…` 只钉“带占位符的审核副本”，不是部署件的钉值。

已被取代、原位保留、**不是操作手册**：`load-probe-20261120.ps1`（2,259 / `33A1C24C…`）、`load-probe-20261120-v2.ps1`（7,305 / `42426B1A…`）、`provision-20261120.ps1`（8,343 / `191E02EA…`）、`provision-20261120-v2.ps1`（11,850 / `C366886C…`）、C 文档修订 2（11,948 / `9AF8158C…`）。它们的缺陷见 [MANIFEST](G:/project/agent/docs/superpowers/specs/2026-11-20-w18-probe-request/MANIFEST.txt)。

## 二、角色与写入面

| 角色 | 谁 | 做什么 |
| --- | --- | --- |
| 部署者 | 机主（或其指定的独立授权管理员），人工、提权 | 建 `w18runner`；执行 provision v3；替换占位符；编译启动器；排他复制 exe 与 ps1；注册任务 |
| 运行者 | `w18runner`（非管理员，令牌降为 Low） | 只运行那一个零参数 exe，进而运行那一个固定脚本 |
| Harness（我） | 非部署者 | 只读复核字节/SHA/读回证据；不执行部署、探针或 W |

若获批部署，写入面：1 个本地账号、1 个计划任务、4 个目录（`XuanJiZi`、`W18-Launcher`、`W18-Sentinel`、`W18-Evidence`）、1 个 marker 文件、1 个编译产物、1 份探针脚本、至多 3 个证据文件；另在 `G:\project\agent\...\2026-11-20-w18-probe-request\build\` 新增 2 个编译中间件。W 的 `G:` 两个旧根、产物与 `§507` 暂存件全部原位不动。

## 三、部署：provision-20261120-v3.ps1（机主执行）

- 唯一参数 `-RunnerAccount`。顺序：**提权门 → 账号门 → 路径门 → 之后才 `Add-Type`**。v2 把编译放在门之前，本轮已改。
- 账号门：可解析（72）、非 SYSTEM/Administrators（73）、**不是部署者本人**（73）、不在 Administrators 组（73）。
- 路径门：四个目标全部不存在（71）；祖先无重解析点（75）；`C:\ProgramData` 存在（71）。
- DACL：`O:BAG:BAD:P(A;OICI;FA;;;S-1-5-18)(A;OICI;FA;;;S-1-5-32-544)(A;OICI;<hex>;;;<runner>)`。`W18-Launcher`＝`0x1200A9`（读＋执行），`W18-Sentinel` 与 `W18-Evidence`＝`0x1301BF`（Modify）。父目录只授这三条对应的子目录遍历所需的最小面。不授 Users / Authenticated Users / Everyone / CREATOR OWNER；`P` 关闭继承。
- Low 标签：只给 `W18-Sentinel` 与 `W18-Evidence`（`S:(ML;OICI;NW;;;LW)`）。**明文声明非原子**：目录先带最终 DACL 创建，随后单独调用设标签并读回；中间存在“DACL 已定、标签未设”的窗口，本稿不声称原子。`W18-Launcher` 与父目录出现 Low 标签即失败 81。
- 精确集合校验：protected、无 Deny、无 inherited、ACE 恰 3；逐条比对 SID、类型、权限数值、`ContainerInherit|ObjectInherit`、传播 `None`、非继承；SID 集合恰为 {SYSTEM, Administrators, runner}。
- marker：`W18-Launcher\probe-marker.txt`，14 字节 `w18-marker-r3\n`，`FileMode::CreateNew` 写入后**从文件读回**逐字节比对（82）。
- 证据：唯一固定文件 `W18-Evidence\provision-20261120-r3.evidence.json`，`CreateNew`，写后读回长度与 SHA；**无 `EvidencePath` 参数、不建目录**（v2 的任意路径写面已删除）。
- 失败即停、**无回滚、不删除**：`PROVISION_OK=` 只在全部检查通过后打印。v2 送审摘要所称“自动回滚”与脚本不符，此处撤回，且不按摘要补写回滚。
- 退出码：70 未提权 / 71 目标或证据已存在、ProgramData 缺失 / 72 账号不可解析 / 73 账号是 SYSTEM、Administrators 或部署者本人 / 74 `CreateDirectoryW` 失败（含 Win32 码）/ 75 读回不符（所有者、DACL、ACE 集、重解析、子集、标签）/ 76 应空目录非空 / 77 所有者不符 / 78 证据写失败 / 79 父目录子集异常 / 80 `SeSecurityPrivilege` 启用失败 / 81 标签缺失或不符 / 82 marker 读回不符 / 83 marker 已存在。
- 本轮**未运行、未自测**（裁定禁止）。v1 在 `%TEMP%` 的旧自测结论不适用于本稿。

## 四、探针：load-probe-20261120-v3.ps1（不执行）

- 六道硬门，**全都不写盘**：占位符格式 → 令牌 SID == w18runner → 不在 Administrators → `whoami.exe /groups` 中 `S-1-16-` 行恰一条且 RID == 4096 → 自身 SHA == pin → marker（Leaf、非重解析）/sentinel/launcher 目录类型。任一不符退 8 并打印 `PROBE_STOP=` + `PROBE_RESULT=HARD_STOP`，不发起任何试验。
- 五项试验：负控 `LAUNCHER_CREATE_NEW`、`LAUNCHER_MARKER_OPEN_WRITE`、`PARENT_CREATE_DIR`；正控 `SENTINEL_WRITE_FILE`（新建、写 3 字节、追加 1 字节、读回校验）、`SENTINEL_CREATE_DIR`。
- 首异即停：意外允许 → 3；非“拒绝类”异常或读回不符 → 4；正控被拒 → 5。每项都打印 `名称=ALLOWED_OK/DENIED_OK` 与错误摘要。
- **不删除、不改名、不清理**（v1 的自改自删、v2 的清理都已移除）。正控产物留在 `W18-Sentinel` 作为证据。探针不写日志文件，输出全部走 stdout/stderr，由启动器捕获。
- 退出码：0 PASS / 3 该拒未拒 / 4 非拒绝类错误或读回不符 / 5 正控失败 / 6 前置对象缺失或类型不符 / 8 硬门失败。

## 五、启动器与任务（详见 C 文档）

- 零参数；常量：运行 SID、`powershell.exe` 路径与 SHA（`9785001B…`，455,680 B）、脚本路径与 SHA、证据目录与三个文件名。
- 命令行：`"<powershell.exe>" -NoProfile -NonInteractive -File "<script>"`，**无 Bypass**。
- 降权后读回自己的 IL 必须为 0x1000；`CreateProcessW` 继承三个句柄；随后打开子进程令牌核 SID 与 IL，不符即 `TerminateProcess` 并退 89。
- 任务：单一动作、参数为空、`LeastPrivilege`、运行身份 `w18runner`、无触发器、手动运行一次。

## 六、唯一操作顺序（仅在获批后）

1. 机主建 `w18runner`（非管理员；拒绝交互与远程登录；仅“作为批处理作业登录”）。
2. 机主提权执行 provision v3 → 期望 `PROVISION_OK=<四路径>`、退出 0，证据 JSON 落盘。
3. 机主替换探针两个占位符 → 记录新字节/SHA；替换启动器两个常量；编译 → 记录源码、编译器、产物三个 SHA。
4. 机主**排他复制** exe 与 ps1 进 `W18-Launcher`（目标必须不存在），复制后复核字节与 SHA。
5. 机主注册计划任务（动作 exe、参数空）。
6. 只读复核（我或机主）：四目录 DACL 与标签读回、启动区两文件 SHA、`W18-Evidence` 为空、任务 XML、组成员。
7. **另裁**后再触发一次任务；启动器退 0 或 3/4/5/6/8/80–90。
8. 回收 `probe.stdout.bin`、`probe.stderr.bin`、`probe.meta.json` 原始字节并在记录里钉 SHA。
9. 按 §七 判定。
10. 任一步失败即停：不重试、不换入口、不清理、不删产物，写记录交裁定。

## 七、判定与不证明

同时满足才算通过：`PROBE_RESULT=PASS`；`PROBE_SID` == `LAUNCHER_SID` == `LAUNCHER_CHILD_SID`；三处 IL 均为 `4096`；三项负控全 `DENIED_OK`；两项正控全 `ALLOWED_OK`；退出码 0；若出现 PowerShell 4100，须与本次 `-File` 调用及该脚本关联（不得与 ADJ-004 那条历史事件混为一谈）。

通过**只**证明：该身份下 `-File` 可加载、该身份改不了入口、启动区归类非 Internet。**不证明** W 已准、业务隔离与旧 W 等价、四书软件接入、PROD 或 D1–D7 验收。

## 八、未验证（登记为未验证）

- PS 5.1 在 Low 完整性子进程中的启动行为（用户配置目录、临时目录、`-NoProfile`）。
- Low 进程能否读取 `W18-Launcher` 中的脚本（ProgramData 默认无标签，预期可读，未测）。
- 启动器源码未编译：P/Invoke 签名、`SafeFileHandle` 包装、`GetFileSizeExStatic` 均未经编译器检查。
- `w18runner` 账号与任务不存在；该身份能否成功登录未验证。
- Medium 进程向 Low 标签目录写 `probe.meta.json` 是否被允许（按完整性规则应允许，未测）。
- 标签设置窗口的非原子性（已在 §三 声明）。

## 九、我能做与不能做

- 能做（只读，无需新授权）：复核部署件字节/SHA/zone/ADS、读回 ACL 与标签、核对任务 XML 与组成员、回收并比对探针输出、写只读核查记录。
- 不能做：建账号/组/任务/目录、设 ACL 或标签、编译、写入启动区、运行探针或 W。以上均待新裁定。
- 本轮未触碰 `G:` 台账、索引、旧根与 `§507` 暂存件；W 仍停在加载器签名拒绝，两 `20261119b` 根不存在。
