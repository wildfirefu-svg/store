# 勘误 1（具名）：账号状态读回、ACK 等待上限、实例终态未证

日期：2026-11-21（Asia/Shanghai）。依据 ADJ-20261121-001（`docs/handoffs/2026-11-21-w18-v6-instance-and-account.md`）。
性质：**只勘误文本，不是执行授权**。v6 原件与账号票原文一律不动，保留为被勘误对象。

被勘误对象（身份不变）：

| 文件 | 字节 | SHA-256 |
| --- | --- | --- |
| `2026-11-20-w18-v6-final-contract.md` | 23,779 | `45380CE06D66547315B43E0E5FC538A10D6DDB83B5C8A1D1B436A31918A72A72` |
| `2026-11-20-w18-runner-account-ticket.md` | 6,724 | `191FEDE52DE23F09557899C0D7C53B7138B01A756D21A4CC8A89B2B01D8D5153` |

替代范围（只此三处，其余条款继续有效）：合同 §4.3（终态归属）、合同 §4.6 码 0 的定义、合同 §3.2 第 3 步（ACK 等待上限）；账号票 §2 状态项、§3 建账号步骤、§4 读回代码、§5 判据。

---

## 勘误 A — 合同 §4.3：四门只是旁证，终态默认「未证」

### A.1 裁定结论

ADJ-20261121-001 已判定：`IgnoreNew` 只约束同时运行，不阻止前一实例结束后紧接着再运行一次。反例是——目的 GUID 完成后，另一个短实例在两次采样之间启动、退出并同样返回 0；此后即使观察到实例集为空、`LastTaskResult=0`、时间窗匹配、再静默 3 秒，也无法排除该结果属于后者。`LastTaskResult` 是任务级而非实例级。

因此 §4.3 原来那句「四道全过才认终态」**作废**，改为：

> 四门（进程时间、排他性、结果等式、时间等式+静默复查）仅作**交叉旁证**，记入 `corroboration`。任一门通过都不能把实例终态升格为 `proven`。没有可按同一实例与动作匹配的终态证据时，`instance_terminal.state = "unproven"`，整体不得报 0、不得报 PASS。

### A.2 三项分别记录（替代单一 `terminal_attribution`）

`run.meta.json` 用 `attribution` 对象替换原来的 `task.terminal_attribution`：

```json
"attribution": {
  "ctl_result":        {"executed": true, "probe_exit": 0, "source": "ctl-pipe"},
  "guid_lifecycle":    {"guid": "<guid>", "first_seen_utc": "<iso>", "disappeared_utc": "<iso>",
                        "instances_seen": ["<guid>"], "bound": true},
  "instance_terminal": {"state": "unproven", "basis": [], "reason": "no_instance_scoped_evidence",
                        "task_level_last_task_result": 0, "task_level_last_run_time": "<iso>"},
  "corroboration":     {"process_time_ok": true, "ignorenew_ok": true, "result_equality_ok": true,
                        "time_window_ok": true, "silence_recheck_ok": true},
  "overall": "unproven"
}
```

- `state` 取值只有 `proven` / `unproven` / `contradicted` 三种；`contradicted`（外来实例、进程时间早于本次、结果不等）仍是 74。
- 字段名带 `task_level_` 前缀，防止把任务级结果误读成实例级。
- `basis` 只允许填「可按同一实例与动作匹配」的条目（见 A.3）；空数组即 `unproven`。
- `overall` 取值 `pass` / `unproven` / `fail`。`overall = pass` 的必要条件：`ctl_result` 证明探针确实执行并返回 0 **且** `instance_terminal.state == "proven"`。

### A.3 目前可得证据的盘点（结论：无一条可用）

| 候选证据 | 能否按同一实例与动作匹配 | 结论 |
| --- | --- | --- |
| `RegisteredTask.LastTaskResult` / `LastRunTime` | 否，任务级，不区分实例 | 只能作旁证 |
| `GetInstances()` 生命周期 | 能绑定 GUID，但只证明**启动与消失**，不证明终态结果归属 | 记 `guid_lifecycle`，不等于终态 |
| 进程创建时间 + PID | 能绑定本次 launcher，但 launcher 结束后无终态结果可读 | 旁证 |
| `Microsoft-Windows-TaskScheduler/Operational` 事件（按 `InstanceId` 取 201 等） | 能，但该日志默认未启用，启用属系统写操作 | **本合同不请求**，需单列票 |

因此在当前许可面内，**每次运行注定 `instance_terminal.state = "unproven"`**，observer 返回 74，报告写 `UNPROVEN`。这不是本次失败，而是当前证据可得性的上限；探针自身的 rc 仍按自己的证据如实记录。

### A.4 合同 §4.6 码 0 定义加严（原第 269 行）

```diff
- | 0 | 探针 rc=0，且令牌门、本次绑定、终态归属全部成立 |
+ | 0 | 探针 rc=0、令牌门成立、本次绑定成立，且 instance_terminal.state == "proven" |
```

在本勘误生效后，`0` 在未启用 Operational 日志的前提下**不可达**；可达的诚实终点是 74 + `attribution.overall = "unproven"`。若将来另票启用日志并取得实例级事件，才可能回到 0。

### A.5 报告示例：「探针成功但实例终态未证」

控制台/回执行（人类可读）：

```text
W-18 PROBE RUN  2026-11-21T09:12:44Z
probe      : executed=true  rc=0            (source: ctl-pipe, 探针自证)
guid       : 3f2c…9a1b  first_seen=09:12:44Z  disappeared=09:12:47Z  bound=true
terminal   : state=unproven  reason=no_instance_scoped_evidence
corroboration: process_time=ok ignorenew=ok result_equality=ok time_window=ok silence_recheck=ok
overall    : UNPROVEN   observer_exit=74
claim      : 探针返回 0（已证）；调度器实例终态未证；不得记为 PASS
```

对应 meta 片段：

```json
"attribution": {
  "ctl_result": {"executed": true, "probe_exit": 0, "source": "ctl-pipe"},
  "guid_lifecycle": {"guid": "3f2c...9a1b", "first_seen_utc": "2026-11-21T09:12:44Z",
                     "disappeared_utc": "2026-11-21T09:12:47Z", "instances_seen": ["3f2c...9a1b"], "bound": true},
  "instance_terminal": {"state": "unproven", "basis": [], "reason": "no_instance_scoped_evidence",
                        "task_level_last_task_result": 0, "task_level_last_run_time": "2026-11-21T09:12:47Z"},
  "corroboration": {"process_time_ok": true, "ignorenew_ok": true, "result_equality_ok": true,
                    "time_window_ok": true, "silence_recheck_ok": true},
  "overall": "unproven"
}
```

报告文字必须把两件事分开写：**探针返回 0** 是探针自身证据；**实例终态**是未证。不得用「全部检查通过」这类合写句。

---

## 勘误 B — 账号票：按本机实际属性读回，组枚举不完整即未证

### B.1 撤销三项

1. **撤销 `PasswordExpired`**。本机只读类枚举（`Get-CimClass Win32_UserAccount`）实际属性为：`AccountType, Caption, Description, Disabled, Domain, FullName, InstallDate, LocalAccount, Lockout, Name, PasswordChangeable, PasswordExpires, PasswordRequired, SID, SIDType, Status`——**无 `PasswordExpired`**。票 §4 读它、§5 要求其为 `False`，两者都不成立；缺值不能冒充 `False`，`PasswordExpires` 也不是同义项。
2. **撤销「密码永不过期」作为建账号要求**，同时删除 §3.1 的 `Set-LocalUser -Name $name -PasswordNeverExpires $true`。永久不过期不是取得 SID 的必要条件；默认遵循机器口令政策，例外须机主明确决定（另裁）。
3. **撤销自动移组**：删除 §3.1 的 `Remove-LocalGroupMember -Group $admins -Member $name -ErrorAction SilentlyContinue`。新账号默认只在 `Users`；若读回发现其它组，是**停**，不是自动修复。

### B.2 读回矩阵（每条判据两个独立来源，全等才算成立）

本机 `Get-LocalUser` 实测属性：`AccountExpires, Description, Enabled, FullName, LastLogon, Name, ObjectClass, PasswordChangeableDate, PasswordExpires, PasswordLastSet, PasswordRequired, PrincipalSource, SID, UserMayChangePassword`（无 `LockedOut`，故锁定态只能取 CIM/ADSI）。
ADSI `WinNT://` 提供方实测可读：`AccountDisabled`(Boolean)、`IsAccountLocked`(Boolean)、`PasswordExpired`(0/1)、`UserFlags`(位掩码)。

| # | 判据 | 来源 A | 来源 B | 不成立时 |
| --- | --- | --- | --- | --- |
| 1 | 账号存在且唯一 | `Get-LocalUser -Name`（不存在即抛错） | `Win32_UserAccount` 行数 `== 1` | 停 |
| 2 | SID 形态 | `LocalUser.SID.Value` 匹配 `^S-1-5-21-\d+-\d+-\d+-\d+$` | CIM `SID` 同值 | 停 |
| 3 | 名称双向解析 | `NTAccount→SID` 等于 SID | `SID→NTAccount` 短名与账号名大小写不敏感相等 | 停 |
| 4 | 本机域 | CIM `Domain == $env:COMPUTERNAME` | CIM `SIDType == 1`、`LocalAccount == True` | 停 |
| 5 | 启用 | `LocalUser.Enabled -eq $true` | CIM `Disabled -eq $false` 且 ADSI `AccountDisabled -eq $false` | 停 |
| 6 | 未锁定 | CIM `Lockout -eq $false` | ADSI `IsAccountLocked -eq $false` | 停 |
| 7 | 需要口令 | `LocalUser.PasswordRequired -eq $true` | CIM `PasswordRequired -eq $true` 且 `UserFlags & 0x0020` 为 0 | 停 |
| 8 | 下次登录不强制改口令 | `LocalUser.PasswordLastSet -ne $null` | ADSI `PasswordExpired -eq 0` | 停 |
| 9 | 组集合 | 见 B.3 完整枚举 | 见 B.3 CIM 交叉核对 | 未证 → 停 |
| 10 | 非管理员 | 组集合中不含 `S-1-5-32-544` | `Get-LocalGroupMember -SID S-1-5-32-544` 成功且无该 SID | 停 |

第 8 条为**语义无关的合取**：`PasswordLastSet` 为 `$null` 恰对应 SAM 的 `pwdLastSet = 0`（下次登录必须改口令）；ADSI `PasswordExpired` 在不同文档口径下有「已过期」与「必须下次改」两种解释，因此要求两者同时成立——任一口径下不符都会被抓到。

口令过期策略**不作门**，只记录三个信息值：`LocalUser.PasswordExpires`、CIM `PasswordExpires`、`UserFlags & 0x00010000`（`UF_DONT_EXPIRE_PASSWD`），供机主判断是否需要例外。

### B.3 组枚举：不完整即未证

原票 `Get-LocalGroupMember ... -ErrorAction SilentlyContinue` 会把「枚举失败」变成「不是成员」，必须替换为失败即记录并中止：

```powershell
$sid = (Get-LocalUser -Name $name -ErrorAction Stop).SID.Value
$groups       = New-Object System.Collections.Generic.List[string]
$enumErrors   = New-Object System.Collections.Generic.List[string]
$allGroups    = @(Get-LocalGroup -ErrorAction Stop)          # 整体失败即停
foreach ($g in $allGroups) {
    try {
        $m = @(Get-LocalGroupMember -Group $g -ErrorAction Stop)   # 单个组失败不吞
    } catch {
        $enumErrors.Add("$($g.Name)|$($g.SID.Value)|$($_.Exception.Message)")
        continue
    }
    foreach ($x in $m) { if ($x.SID -and $x.SID.Value -eq $sid) { $groups.Add("$($g.Name)|$($g.SID.Value)") } }
}
# CIM 交叉核对
$errBefore = $Error.Count
$cimGroups = @(Get-CimInstance -Query "ASSOCIATORS OF {Win32_UserAccount.Domain='$env:COMPUTERNAME',Name='$name'} WHERE AssocClass=Win32_GroupUser" -ErrorAction Stop)
$cimErr = $Error.Count - $errBefore
```

判定：

- `GROUPS_ENUM_COMPLETE = ($enumErrors.Count -eq 0 -and $cimErr -eq 0)`；为 `False` → **未证**，停，原样贴出 `GROUPS_ENUM_ERRORS`。
- `PROVABLE_GROUPS = (排序去重后的 $groups -join ',')`；`CIM_GROUPS` 同构排序后必须与之**集合相等**，不等 → 未证。
- 等号成立且集合恰为 `{Users|S-1-5-32-545}` 才算第 9 条通过；出现任何其它组 → 停（不自动移除）。
- `Get-LocalGroup` 自身抛错、`Get-CimInstance -ErrorAction Stop` 抛错、或 `$Error.Count` 有增量，三者任一出现都不得降级为「看起来只有 Users」。

### B.4 固定本机与创建者、首败即停

- 创建与读回必须在**同一会话**内完成；记录 `MACHINE`、`CREATED_BY`（创建时会话身份）、`READBACK_BY`（读回时会话身份）。二者相同性由会话标记判定：`CREATOR_SESSION == READBACK_SESSION`，不等 → 停（无法证明由谁创建）。
- 任何一条判据未证/不符 → 停，原样贴回实际值，不进入阶段 0；不删除账号、不改名、不改组、不重设口令、不自动修复。
- 不收集、不回显、不回贴任何口令、哈希、凭据或 SAM 二进制内容。
- 账号已存在 → 停；名称冲突 → 停（不改名续办）。
- §3 修订后的建账号命令**只是下一张票的候选正文**，本勘误不授权任何人执行；§3.1 的 `net user ... /logonpasswordchg:no` 自动修复分支一并删除，改为读回不通过即停。

---

## 勘误 C — 合同 §3.2 第 3 步：ACK 等待上限须覆盖整行读取

原第 160 行 `WaitForSingleObject(CtlHandle, 30000)` 只表达「句柄可等待」，不表达「整行已读完」；且首字节到达后剩余读取可能无界。改为：

- `ackDeadline = (ctl 连接成功时刻) + 30,000 ms`，**一笔绝对截止**，覆盖从首个字节到换行/EOF 的整个读取过程，不是每次等待各 30 s。
- 读取循环：每次读前检查 `remaining = ackDeadline - UtcNow`；`remaining <= 0` → 中止。
- 用一个可取消的 `ReadFile`（overlapped 或带 `CancelIoEx` 的阻塞读）：`remaining` 到点时 `CancelIoEx(pCtl, NULL)`，记 `ack_timeout_stage = mid_line`（已有部分字节）或 `no_byte`（一个字节都没到）。
- 只要没读到以 `\n` 结尾的完整一行、或超过 256 B、或 EOF、或格式/SID/IL 不符 → 返回 **87**，**不降权、不创建子进程**。
- meta/ctl 里保留：`ack_expect`、`ack_received`（原样，最多 256 B，非 ASCII 用 `\xNN` 转义）、`ack_timeout_stage`。

---

## 未变项与本轮不做

- v6 合同与账号票原件保持不动，继续作为被勘误对象；本勘误不重写它们。
- 不开启 `TaskScheduler/Operational` 日志；不预认任何单一事件为验收。
- 未建账号、未建目录、未替换占位符、未编译、未部署、未运行探针或 W、未收集凭据、未触碰策略与既有回执。
- 账号、阶段 0/1、阶段 2、部署、探针、W 仍需各自裁定，不连签。

## 待裁定

1. 是否维持「在无实例级证据时一律 `unproven`、observer 至多 74」；若要求可达 0，须另票启用 `TaskScheduler/Operational` 并规定事件与 `InstanceId` 的匹配口径。
2. 勘误 B 的读回矩阵是否作为账号票的下一版判据（尤其是第 8 条的合取写法，以及口令过期策略仅记录不作门）。
3. 勘误 C 的 30,000 ms 绝对截止与 `mid_line`/`no_byte` 分类是否足够。
