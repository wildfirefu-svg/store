# w18runner 账号创建票 v2（申请稿）

日期：2026-11-21（Asia/Shanghai）。
依据：ADJ-20261121-002（`docs/handoffs/2026-11-21-w18-erratum-and-account-ticket-v2.md`）第 2 条。
性质：**申请稿**。不是执行票，不是创建授权。本稿只规定四件事：要建什么账号、由谁建、按什么读回、什么算成立、失败怎么停。
被替代对象：v6 账号票（`2026-11-20-w18-runner-account-ticket.md`，6,724 B / `191FEDE52DE23F09557899C0D7C53B7138B01A756D21A4CC8A89B2B01D8D5153`）**保留原件、不改一字**；本稿只替代它的可执行面（原 §3 步骤、§4 读回、§5 判据）。

---

## §0 一页摘要

- **目标**：取得一个可核验的本地、非管理员、普通权限账号 `w18runner` 的 SID 与状态证据，供 W-18 的低完整性令牌前置条件使用。
- **不是**：不是建账号授权；不是建目录、替换占位符、编译、部署、探针或 W 的授权；不含任何口令收集。
- **判定结构**：P1–P10 为门，P11–P12 为信息值（不作门）。全部按 **SID 或结构化字段**比对，禁用本地化名称作判据。
- **与 v1 的实质差异 4 处**：① P8 重写（弃 `PasswordLastSet`，改用 `USER_INFO_4.usri4_password_expired` 并绑定 SID）；② 组集合改为 SID 集合比对；③ 新增机器 SID 前缀绑定（P3）；④ 修正 v1 读回矩阵第 10 条的 cmdlet 用法错误（见 §5.3 自查）。
- **不变量**：口令永不过期重新成为「要求」这件事**没有**发生；本稿与勘误 B.1 的三项撤销保持一致。

---

## §1 前置事实（本轮只读核实，未执行任何写操作）

| 事实 | 来源 | 结果 |
| --- | --- | --- |
| `w18runner` 是否已存在 | `Get-LocalUser -Name w18runner -ErrorAction Stop` | 不存在（`UserNotFound`）。若已存在，本票直接作废，停 |
| CIM 类 `Win32_UserAccount` 属性集 | `Get-CimClass` | 16 项：`AccountType, Caption, Description, Disabled, Domain, FullName, InstallDate, LocalAccount, Lockout, Name, PasswordChangeable, PasswordExpires, PasswordRequired, SID, SIDType, Status`。**无 `PasswordExpired`** |
| `Get-LocalUser` 属性集 | 本机实测 | `AccountExpires, Description, Enabled, FullName, LastLogon, Name, ObjectClass, PasswordChangeableDate, PasswordExpires, PasswordLastSet, PasswordRequired, PrincipalSource, SID, UserMayChangePassword`。**无 `LockedOut`** |
| ADSI `WinNT://` 可读字段 | `[ADSI]"WinNT://$env:COMPUTERNAME/$name"` | `AccountDisabled`(Boolean)、`IsAccountLocked`(Boolean)、`PasswordExpired`(0/1)、`UserFlags`(位掩码) |
| `C:\ProgramData\XuanJiZi` | 目录探测 | 不存在（与本票无关，仅记录现场未变） |

以上四项是本稿选择读回来源的唯一依据；凡本稿引用的属性都必须出现在上面两张属性表里，否则不得作为判据。

---

## §2 机主执行步骤（本稿批准后唯一允许的动作序列）

创建与读回**必须在同一提升会话内完成**，窗口不得中途关闭。

```text
1) 以管理员身份打开一个 Windows PowerShell 控制台（保持打开）
2) net user w18runner * /add /comment:"W18 isolated runner (no admin)"
3) 在同一窗口运行 §4 规定的只读读回脚本（脚本正文另票交付，见 §4.4）
```

说明：

- `*` 让 `net user` 交互式询问口令两次；口令**不出现在命令行、不出现在 argv、不进入 PSReadLine 历史、不进入任何 Harness 通道**。机主自行选择口令，本稿不规定、不记录、不回贴。
- 不指定 `PasswordNeverExpires`、不指定 `PasswordRequired:no`、不改账号过期时间；一切留给机器默认策略。
- **禁止**：`Set-LocalUser -PasswordNeverExpires`、`Add-LocalGroupMember`、`Remove-LocalGroupMember`、`net localgroup ... /add`、`/logonpasswordchg:*` 及任何「读回不过就修一下」的分支。读回任何一项不成立 → 停，原样贴值，交裁定方。

---

## §3 判定总则

1. **门 = P1–P10**；P11–P12 只记信息值，不参与成立与否。
2. 每条门至少两个**独立来源**，全等才算成立；来源缺失、读不出、抛错、或两来源矛盾，一律记 **`未证`**，不停留在「大概是」。
3. 一切集合比较以 **SID** 为准；名称只用于人类阅读，且必须同时输出 `name|sid` 以便识别本地化差异。
4. `未证` 与 `不符` 同等处置：停，不修，不重试，不删账号。
5. 回执中不得出现口令、口令哈希、SAM 二进制、凭据或任何 `usri4_password` 内容。

---

## §4 读回判据 P1–P12

| # | 判据 | 来源 A | 来源 B（交叉） | 不成立时 |
| --- | --- | --- | --- | --- |
| P1 | 账号存在且唯一 | `Get-LocalUser -Name w18runner -ErrorAction Stop` 成功 | `Get-CimInstance Win32_UserAccount -Filter "Name='w18runner' AND LocalAccount=True"` 行数 `== 1` | 停 |
| P2 | SID 形态与类型 | `LocalUser.SID.Value` 匹配 `^S-1-5-21-\d+-\d+-\d+-\d+$` | CIM `SIDType == 1`（SidTypeUser）且 `LocalAccount == True` | 停 |
| P3 | **本机绑定**（新增） | 账号 SID 的机器前缀（`S-1-5-21-a-b-c`）== `MACHINE_SID_PREFIX` | `Win32_ComputerSystem.PartOfDomain` 记录（True/False 均不阻断，仅入回执） | 停 |
| P4 | 名称双向解析 | `NTAccount("COMPUTER\w18runner") → SID` == P2 SID | `SID → NTAccount` 的短名与 `w18runner` 大小写不敏感相等 | 停 |
| P5 | 启用 | `LocalUser.Enabled -eq $true` | CIM `Disabled -eq $false` **且** ADSI `AccountDisabled -eq $false` | 停 |
| P6 | 未锁定 | CIM `Lockout -eq $false` | ADSI `IsAccountLocked -eq $false` | 停 |
| P7 | 需要口令 | `LocalUser.PasswordRequired -eq $true` | CIM `PasswordRequired -eq $true` **且** `USER_INFO_4.usri4_flags & 0x0020 == 0`（`UF_PASSWD_NOTREQD`） | 停 |
| P8 | **下次登录不强制改口令**（重写） | `USER_INFO_4.usri4_password_expired == FALSE` | ADSI `PasswordExpired -eq 0` | 未证 → 停 |
| P9 | 组集合恰好为 Users | §5 完整枚举（SID 集合） | §5 CIM `Win32_GroupUser` 交叉核对 | 未证 → 停 |
| P10 | 非管理员 | P9 的 SID 集合不含 `S-1-5-32-544` | 独立枚举 `Administrators`（`Get-LocalGroup -SID S-1-5-32-544`）成员 SID 集合不含该 SID | 停 |
| P11 | 账号过期时间（信息值） | `LocalUser.AccountExpires` | `USER_INFO_4.usri4_acct_expires`（`0xFFFFFFFF` = 永不过期） | 只记录 |
| P12 | 口令策略（信息值） | `LocalUser.PasswordExpires`、CIM `PasswordExpires` | `USER_INFO_4.usri4_flags & 0x00010000`（`UF_DONT_EXPIRE_PASSWD`） | 只记录 |

### §4.1 P8 为什么要重写

ADJ-20261121-002 第 2 条明确指出：`PasswordLastSet` 非空**不能**证明「下次登录无需改密」。SAM 里 `pwdLastSet = 0` 表示下次登录必须改口令，此时 `PasswordLastSet` 可能仍可读到值；反之某些创建路径会让 `pwdLastSet` 非空但账号仍被标记为必须改密。故 P8 不再使用它作为门的来源。

本稿按裁定建议改用有直接语义的只读字段 `USER_INFO_4.usri4_password_expired`（`NetUserGetInfo(server, name, 4)`）：

- `FALSE`：口令未过期，登录时**不**会被强制修改；
- `TRUE`：口令已过期，登录时会被强制修改 → P8 不成立 → 停；
- 读不到（`NetUserGetInfo` 非 0、字段缺、P/Invoke 失败）：**未证** → 停。

### §4.2 P8 的第三重保障：SID 绑定兼作结构体布局自检

`USER_INFO_4` 里 `usri4_user_sid` 是 `PSID`。读取后要求：

```text
usri4_user_sid == P2 的账号 SID（逐字节/字符串等价）
```

这条同时起两个作用：

1. **归属**：证明读到的确实是被创建的那个账号，而不是同名残留或其它机器上的对象；
2. **自检**：`USER_INFO_4` 字段较多（含 `usri4_logon_hours` 的 `PBYTE` 与 `usri4_user_sid` 的 `PSID`），一旦托管结构布局错位，`usri4_user_sid` 必然不等于 WMI 读到的 SID —— 于是 P8 自动落为 `未证`，**fail-closed**，不会因为错位而误判通过。

若 `usri4_user_sid` 为空指针或解析失败 → `未证` → 停。

### §4.3 机器 SID 前缀 `MACHINE_SID_PREFIX` 的取法

按下列顺序取第一个可解析的本机内置账号 SID，截取到最后一个 `-` 之前：

```text
a) Get-LocalUser -SID 中匹配 '-500$'（内置 Administrator）
b) 否则 -501$（Guest）
c) 否则任一 LocalAccount=True 且 SIDType=1 的账号
d) 全部不可得 → MACHINE_SID_PREFIX = 未证 → P3 未证 → 停
```

不得用注册表 `HKLM\SAM` 解析、不得读 SAM 二进制、不得用第三方工具。

### §4.4 读回脚本另行出票

本稿**不附脚本正文**。原因：脚本含 P/Invoke 结构体声明与字段白名单，属于可执行文本，必须单独钉 SHA 并按其既有纪律（静态解析检查 + 逐字节回读）交付，避免「申请稿里的示例代码被当成已审代码执行」。

脚本必须在机主执行前交付，且至少满足：

- 只输出 §4 表中点名的字段，禁止 `Format-List *`、禁止 `ConvertTo-Json` 整个 `USER_INFO_4`、禁止任何 `usri4_password` 的读取或格式化；
- `NetUserGetInfo` 返回非 0 时记录原始 `rc`，不猜错误含义；
- `NetApiBufferFree` 必须释放；
- 组枚举用 `-ErrorAction Stop` + 逐组 `try/catch`，任何错误进 `ENUM_ERRORS`；
- 退出码：全部门成立 `0`；任一 `未证`/`不符` `1`；脚本自身异常 `2`。

---

## §5 组集合判据（SID 比对，不依赖本地化名称）

### §5.1 期望集合

```text
EXPECTED_GROUP_SIDS = { S-1-5-32-545 }        # Users
FORBIDDEN_GROUP_SIDS = { S-1-5-32-544 }       # Administrators
```

判定：`GROUPS_SIDS == EXPECTED_GROUP_SIDS` 才算 P9 成立。出现任何第三组（含 `S-1-5-32-547`、`S-1-5-32-555`、域组等）→ **停**，不自动移除，原样贴出 `name|sid`。

### §5.2 完整枚举（两个来源）

来源 A：遍历全部本地组，逐组枚举成员，命中该 SID 的记入集合。

```powershell
$sid = (Get-LocalUser -Name 'w18runner' -ErrorAction Stop).SID.Value
$groups     = New-Object System.Collections.Generic.List[string]
$enumErrors = New-Object System.Collections.Generic.List[string]
$allGroups  = @(Get-LocalGroup -ErrorAction Stop)            # 整体失败即停
foreach ($g in $allGroups) {
    try   { $m = @(Get-LocalGroupMember -Group $g -ErrorAction Stop) }
    catch { $enumErrors.Add("$($g.Name)|$($g.SID.Value)|$($_.Exception.Message)"); continue }
    foreach ($x in $m) {
        if ($x.SID -and $x.SID.Value -eq $sid) { $groups.Add("$($g.Name)|$($g.SID.Value)") }
    }
}
$groupsSorted = @($groups | Sort-Object -Unique)
```

来源 B：CIM 关联交叉核对。

```powershell
$cimGroups = @(Get-CimInstance -ClassName Win32_GroupUser -ErrorAction Stop |
    Where-Object { $_.PartComponent -match 'Win32_UserAccount' -and $_.PartComponent -match "Name=`"w18runner`"" })
```

`Win32_GroupUser` 两个方向都要落到 SID：由 `GroupComponent` 取组名后 `Get-LocalGroup -Name` 转 SID（或解析 `Win32_Group` 的 `SID` 字段），再与来源 A 的 SID 集合比较。

### §5.3 完整性判定

```text
GROUPS_ENUM_COMPLETE = ($enumErrors.Count -eq 0) -and $cimGroupErrors -eq 0
```

- `False` → P9 `未证`，停，贴出 `ENUM_ERRORS`；**不得**降级为「看起来只有 Users」。
- `True` 且两来源 SID 集合相等 → 再比 `EXPECTED_GROUP_SIDS`。
- 两来源不等 → `未证`，停。

### §5.4 自查：v1 矩阵第 10 条的 cmdlet 用法错误（本稿已修）

v1（及勘误 B.2 第 10 行）写的是 `Get-LocalGroupMember -SID S-1-5-32-544 成功且无该 SID`，读起来像「用 `-SID` 选组」。实际上 `Get-LocalGroupMember` 的 `-SID` 过滤的是**成员**，选组要用 `-Group`；正确写法必须先由 `Get-LocalGroup -SID 'S-1-5-32-544'` 取组名。本稿 §4 P10 来源 B 与 §5.2 已按更正写法表述。此条为自查披露，不改变任何已交付文件的字节。

---

## §6 回执格式（机主贴回，不含口令）

```text
MACHINE=              COMPUTERNAME
PART_OF_DOMAIN=       True|False
CREATED_BY=           创建会话身份（如 COMPUTER\Owner）
READBACK_BY=          读回会话身份
SAME_SESSION=         True|False          # 不等 → 整票未证
ACCOUNT=              w18runner
SID=
MACHINE_SID_PREFIX=
P1..P10=              pass|unproven|mismatch  （逐条）
P11_ACCOUNT_EXPIRES=  <原值>
P12_POLICY_INFO=      PasswordExpires=<> CIM_PasswordExpires=<> UF_DONT_EXPIRE_PASSWD=<0|1>
GROUPS_ENUM_COMPLETE= True|False
GROUPS_SIDS=          sid1,sid2,...       # 排序去重
GROUPS_NAMES=         name|sid,...
CIM_GROUPS_SIDS=      sid1,sid2,...
ENUM_ERRORS=          <空或逐条 name|sid|message>
P8_DETAIL=            usri4_password_expired=<0|1|null>  adsi_PasswordExpired=<0|1|null>
RAW_EXCERPT=          <=2,000 字符，只含上述字段
```

`RAW_EXCERPT` 之外不得附贴任何命令输出；不得附贴口令输入过程、`net user` 的交互回显。

---

## §7 停机规则

1. 任一 P1–P10 为 `unproven` 或 `mismatch` → 停；账号保持原状，不删、不改名、不改组、不重设口令、不改策略。
2. 首次失败即耗尽本票；不重试、不换账号名续办、不「先删了再来一次」。
3. 创建后若 `CREATOR_SESSION != READBACK_SESSION`（窗口被关、换了会话、重启过）→ 整票未证，停。
4. 账号已存在（§1）→ 本票作废，另裁；不得复用既有账号。
5. 任何一步发现现场与本稿 §1 不符（例如机器属性集变化）→ 停，先报，不自行适配。

---

## §8 与 v1 的差异表

| 项 | v1（`191FEDE5…`） | v2（本稿） | 依据 |
| --- | --- | --- | --- |
| P8 判据 | `PasswordLastSet -ne $null` + ADSI `PasswordExpired -eq 0` | `USER_INFO_4.usri4_password_expired == FALSE` + ADSI `0` + `usri4_user_sid` 绑定 | ADJ-002 §2 |
| 组判据 | 名称/命令用法不可靠（§5.4） | SID 集合，双来源，完整性独立判定 | ADJ-002 §2 + 自查 |
| 机器归属 | 仅 CIM `Domain`/`PasswordExpires` | 新增 `MACHINE_SID_PREFIX` 绑定（P3） | ADJ-002 §2「核对本机账号 SID」 |
| 账号过期 | `PasswordNeverExpires` 作为要求（已由勘误 B.1 撤销） | 只记 P11 信息值，不作门 | 勘误 B.1 |
| 判定总数 | 10 条 | 12 条（10 门 + 2 信息值） | 本稿 |
| 读回脚本 | 附在票内 | 另票交付并钉 SHA | §4.4 |

---

## §9 非目标

- 不建目录、不替换阶段 0 占位符、不编译、不部署、不启用 `TaskScheduler/Operational` 日志、不运行加载探针、不运行 W。
- 不修改任何组、策略、信任关系、区域归类；不触碰既有回执与冻结件。
- 不收集、不回显、不回贴口令及其任何派生值。
- 不改变 v6 合同与 v6 账号票原件的字节。

---

## §10 待裁定

1. 是否批准本稿作为 `w18runner` 账号创建的**申请正文**（批准后仍需你另发执行票，机主才会动手）。
2. 读回脚本是否按 §4.4 单独出票（我建议单独：它含 P/Invoke，需独立钉值）。
3. 若读回发现账号落在 `Users` 之外的组，是「停并另裁」（本稿写法），还是允许机主显式移出后重读？我建议前者。
4. ADJ-002 第 1 条（终态 `74` 只覆盖「探针已证 0、其余门通过、仅缺实例级证据」这一种情形，真实失败保留原码）与第 3 条（单调计时、EOF/超长/格式错误另记）属于**合同层**改动，不在本票范围内；如需落纸，请另授权一份勘误 2。
