# W-18 v6 最终合同（窄修）

日期：2026-11-20（Asia/Shanghai）。回应 ADJ-20261120-008。
对象：`../v5/` 五件与 `../v5/increment-20261120-w18-build-and-task-binding.md`。

本文是**纯文本合同**，不是 v6 源码，也不是执行票。它取代增量稿 §1–§4 中与本文冲突的条款；v5 五件保留原字节不动。下一稿（v6 源码）只在收到针对本文的新裁定后才制作。

**本轮边界**：未替换占位符、未建账号、未建目录、未编译、未部署、未注册任务、未运行探针或 W。阶段 0 维持占位符，`w18runner` 不存在。

---

## §0 与 ADJ-20261120-008 的逐条对应

| ADJ-008 | 本文处理 |
| --- | --- |
| 1 账号时序选第二条 | §2.1：阶段 0 停在模板；账号票单列（见同目录 `2026-11-20-w18-runner-account-ticket.md`），不捆绑编译；不模拟 SID。 |
| 2 构建集合漏源件 | §1.2：三阶段、每阶段写前/写后精确集合，源件在集合内；§1.3 x64 与唯一 argv；§1.5 目录清单的证明边界。 |
| 3 部署缺口 | §5：两件源字节一次读入、同时核准、同一缓冲区排他写、逐件读回；只写设计，不改也不运行 v4。 |
| 4 Medium 与本次实例 | §3.2：Medium 用 ack 屏障在降权前冻结；§4：GUID 生命周期、排他性、终态归属、统一截止、证据收尾；§3.5 launcher 有界等待与确认终止。 |

---

## §1 构建

### 1.1 构建根

```
C:\ProgramData\W18-Build-20261120
```

- 与 `C:\ProgramData\XuanJiZi` 同级；父目录已存在。
- 创建方式沿用增量稿 §1.3：SDDL 在 `CreateDirectoryW` 内一次性生效，只授 `S-1-5-32-544` 与 `S-1-5-18` 全权；已存在即中止（B1）。
- 构建全程不读不写部署根；每次回执前做一次只读断言：`C:\ProgramData\XuanJiZi` 不存在。存在 → 构建失败（B2），不删除、不清理。
- `_tmp` 子目录同一 SDDL 单独创建，只作编译进程的 `TEMP`/`TMP`。

### 1.2 阶段与精确集合

枚举口径：对构建根做递归枚举（`Get-ChildItem -Recurse -Force`），输出**文件相对路径 + 字节数**与**子目录相对路径**，排序后逐字比较；`_tmp/` 必须存在且为空。集合不符 → 失败（B5），**不删除任何文件、不清理**。

记 `S0a`/`S0b`/… 为检查点；每个检查点都是一次独立枚举。

| 检查点 | 时刻 | 期望集合（精确） |
| --- | --- | --- |
| C0 | 构建根与 `_tmp` 创建后 | `{ _tmp/ }` |
| C1 | 两份 v5 源件复制进来后 | `{ _tmp/, w18-low-launcher.cs, w18-observer.cs }` |
| C2 | 阶段 0 占位符替换完成后 | 同 C1（内容变，集合不变） |
| C3 | `stage0.receipt.json` 写完后 | `{ _tmp/, w18-low-launcher.cs, w18-observer.cs, stage0.receipt.json }` |
| C4 | 阶段 1 编译前 | 同 C3 |
| C5 | launcher 编译完成、回执写前 | `{ _tmp/, w18-low-launcher.cs, w18-observer.cs, stage0.receipt.json, w18-low-launcher.exe }` |
| C6 | `stage1.receipt.json` 写完后 | `{ _tmp/, w18-low-launcher.cs, w18-observer.cs, stage0.receipt.json, w18-low-launcher.exe, stage1.receipt.json }` |
| C7 | observer 的两个 launcher 占位符替换后 | 同 C6（observer.cs 内容变，集合不变） |
| C8 | observer 编译完成、回执写前 | `{ …C6…, w18-observer.exe }` |
| C9 | `stage2.receipt.json` 写完后 | `{ …C8…, stage2.receipt.json }` |

三点约束：

1. **源件必须在集合里**。阶段 1 的期望集合不是增量稿 §1.4 的 `{exe, _tmp}`，而是 C5；删掉源件会让 C5 不符，不能靠删除源件放行。
2. **回执写前/写后分开核**：C5 与 C6、C8 与 C9 各自枚举一次，回执不得在“写前”枚举之前落盘。
3. **`_tmp` 必须为空**。编译进程是唯一写 `_tmp` 的主体；回执把 `tmp_empty: true` 与枚举清单一起记录。

阶段 0 的复制来源是 `../v5/w18-low-launcher.cs` 与 `../v5/w18-observer.cs`，复制后立即按 v5 钉值核对（19,585 B / `A04A34F4…`；23,281 B / `0AEB4EFC…`），不符即停。阶段 0 的替换规则见 §2.2。

### 1.3 位数与唯一 argv

v5 的编译申请没有把位数变成硬约束。AnyCPU 的进程位数取决于宿主与默认值，这会同时改变两件事：

- `Marshal.SizeOf(typeof(STARTUPINFOEX))` 随位数变化；v5 launcher 第 348 行把 `cb` 设为该值，位数不定就等于 `cb` 不定。
- 32 位进程访问 `C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe` 会被 WOW64 重定向到 `SysWOW64`，与 `w18-low-launcher.cs:36-37` 的路径/SHA 钉值不一致。

因此 v6 固定 `/platform:x64`，`csc.exe` 取 `C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe`（v5 MANIFEST 已只读钉定：2,759,232 B / `4A6D0864E19C0368A47217C129B075DDDF61A6A262388F9D21045D82F3423ED7`；阶段 1 回执须复测并等于该值，不等即停）。

唯一 argv（顺序固定、不允许多余开关、不允许多个源文件）：

```
C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /nologo /target:exe /platform:x64 /debug- /out:C:\ProgramData\W18-Build-20261120\w18-low-launcher.exe C:\ProgramData\W18-Build-20261120\w18-low-launcher.cs
```

阶段 2 同形，只把 `w18-low-launcher` 换成 `w18-observer`。`/debug-` 保证不产生 `.pdb`；若编译器仍在构建根内产生任何其它文件，C5/C8 集合不符，构建失败。

### 1.4 回执

三份回执都写在构建根内，`FileMode.CreateNew` 一次写入，随即读回并与内存字节比较（读回不一致 → 失败，不删）。字段：

- `stage`、`utc`、`host`、`os_build`
- `csc`: path、bytes、sha256、`csc /?` 首行或文件版本
- `argv`: 唯一 argv 原文
- `source`: path、bytes、sha256（阶段 2 记录替换前/后两个 SHA）
- `artifact`: path、bytes、sha256
- `tmp_empty`: true/false
- `enum_before_receipt`: C5 或 C8 的清单
- `enum_after_receipt`: 不写（写回执时它还不可知）；由下一次枚举记录在下一份回执或部署回执里
- `deploy_root_absent`: true
- `root_dacl`: owner + 四条 ACE 读回
- `marshal_sizeof_startupinfoex`: 字面量 `"NOT_MEASURED"`（ADJ-008 第 2 条：不另起测量）

回执不自钉；其自身 SHA 由裁定方在构建后另行读取。

### 1.5 目录清单不是全机零写入证明

C0–C9 只证明构建根内的内容与集合。它不覆盖：Windows 预取、MUI 缓存、编译器可能写入的用户级缓存、事件日志、杀软扫描记录等构建根之外的副作用。本合同**不声称**“全机零写入”，只声称：构建根内容精确、部署根未被触碰、未启动任何服务/任务/子进程（`csc.exe` 本身除外）。

---

## §2 SID 与账号

### 2.1 时序（ADJ-008 第 1 条：选第二条）

```
① 账号票（机主/独立管理员，单次） → SID 回执
② 阶段 0 票（替换占位符；需 SID 回执）
③ 阶段 1 票（编译 launcher；需阶段 0 回执）
④ 阶段 2 票（写 launcher SHA/BYTES 再编 observer；需阶段 1 产物核验）
⑤ 部署票（需两阶段回执）
⑥ 探针票（需部署回执）
⑦ W 票（需探针回执）
```

本轮停在①之前：**阶段 0 模板保留全部占位符，`w18runner` 不存在，不模拟 SID、不用测试账号顶替**。没有真实 SID 就不进入阶段 0。

### 2.2 阶段 0 的精确替换

| 文件 | 占位符 | 次数 | 值来源 |
| --- | --- | --- | --- |
| `w18-low-launcher.cs` | `__W18_RUNNER_SID__` | 1 | 账号票回执 SID |
| `w18-low-launcher.cs` | `__W18_PROBE_SHA256__` | 1 | 部署探针钉值 `892A4D1DC285379C8EA7017AC52A551D6DDAE54F7714E1FF90A06E884DEE34CF` |
| `w18-low-launcher.cs` | `__W18_PROBE_BYTES__` | 1 | `8287` |
| `w18-observer.cs` | `__W18_RUNNER_SID__` | 1 | 同上 |

- SID 必须匹配 `^S-1-5-21-\d+-\d+-\d+-\d+$`，且与账号票回执逐字相同。
- 替换后全目录再扫一次 `__W18_`：只允许 observer 的 `__W18_LAUNCHER_SHA256__` 与 `__W18_LAUNCHER_BYTES__` 各 1 次，其它任何残留 → 停。
- 逐文件 diff 只允许落在上述占位符行；行数、行尾、BOM 不变（三件源件均为 ASCII、无 BOM、CR 0、单尾 LF）。
- 阶段 2 对 observer 的替换同理，只允许改那两行，且值必须等于阶段 1 回执的 `artifact.bytes` / `artifact.sha256`。

### 2.3 部署时的 SID 交叉核对

provision 运行期把 `-RunnerAccount` 解析成 SID（`provision-20261120-v4.ps1:72`；:73 管理员/SYSTEM 即停）后写 DACL。部署票必须加一条硬门：**provision 解析出的 SID == 阶段 0 写进二进制的 SID == 任务 XML `<UserId>` 解析出的 SID**。三者不等 → 停，不部署。

任务 XML 的 `<UserId>` 允许 SID 形态或账号名形态，但 observer 必须先用 `NTAccount←→SecurityIdentifier` 规范化再比较（见 §4.1）。

---

## §3 启动链：Medium 的可观测边界

### 3.1 缺陷

`w18-low-launcher.cs:294-296` 在仍为 Medium 时连三条管道，`:322` 随即把自己降为 Low；observer 在 `w18-observer.cs:395-402` 是**连接之后**才读活动进程令牌（`VerifyClient`，`:205-229`）。两者之间没有同步，observer 可能读到已降权的 Low，从而把合法启动误判为 77。ADJ-008 第 4 条要求给出一条可观测的阶段边界。

### 3.2 修订：降权前的 ack 屏障

只在 ctl 管道上加一个反向确认，不新增第四根管道：

1. observer 把 ctl 管道改为双工（`PIPE_ACCESS_DUPLEX = 0x00000003`），ctl 的 SDDL 对 runner 从 `GW` 改为 `GRGW`；stdout/stderr 仍是 `PIPE_ACCESS_INBOUND`。
2. observer 在 `VerifyClient(stdout/stderr/ctl)` 三处都完成、且三处 pid/SID/IL 一致性检查通过之后，向 `pCtl` 写一行：

   ```
   token_gate sid=<csidOut> il=<cilOut>\n
   ```

   写失败 → 68；此时 launcher 不会得到放行。
3. launcher 的 ctl 句柄改为 `GENERIC_READ | GENERIC_WRITE` 打开；在 `VerifyPipeServer(CtlHandle,"ctl")` 之后、**任何 `SetTokenInformation` 之前**，阻塞等待该行（`WaitForSingleObject(CtlHandle, 30000)`，读到换行或 EOF 即止，最多 256 B）。要求逐字等于：

   ```
   token_gate sid=<本进程 SID> il=8192
   ```

   超时、EOF、格式不符、SID 不符或 `il != 8192` → 写 `token_gate=<实际>` 到 ctl，返回 87；**不降权、不创建子进程**。
4. 读到合格 ack 之后才执行既有的降权与读回（`:305-330`）；`ilAfter != 0x1000` 仍是 86。

时序证明：observer 只有在三处令牌都已读入内存后才写 ack；launcher 只有读到 ack 才调用 `SetTokenInformation`。因此 observer 读到的 `il=8192` 严格早于任何降权动作；读到 `0x1000` 只可能是降权后，按 77 拒绝属于确定失败，不是竞态误判。

旁证：SID 与组在降权前后不变，所以 `VerifyClient` 晚读 SID/image/组无害；只有 IL 是降权会改变的量，故只需对 IL 加屏障。

### 3.3 令牌组（实际令牌）与配置布尔分开

- observer 读客户端令牌的 `TokenGroups`（类 2）：若包含 `S-1-5-32-544` 且属性不是 `SE_GROUP_USE_FOR_DENY_ONLY` → 77；仅 deny-only 时记录 `admin_group_deny_only=true`，不据此放行也不据此拒绝。
- launcher 侧保留 `WindowsPrincipal.IsInRole(Administrator)`（`:285`）为运行期实际令牌判据。
- 账号票里的“是否在管理员组”只是**组配置布尔**，不是令牌证明；两处运行期检查才是。

### 3.4 探针的实际 SID/IL 门（保留）

`w18-low-launcher.cs:371-384` 的挂起子进程核验保持原样：`probe_sid == ExpectedRunnerSid`、`probe_il == 0x1000` 才 `ResumeThread`；任一不符即 `TerminateProcess`，探针一条指令都没执行。本合同的 ack 屏障不替代这道门。

### 3.5 launcher 的有界等待与确认终止（ADJ-008 第 4 条末句）

- `:387` 的 `WaitForSingleObject(pi.hProcess, 0xFFFFFFFF)` 改为 600,000 ms。
- 超时：写 `probe_timeout=yes`，`TerminateProcess(pi.hProcess, 90)`；再等 10,000 ms。
  - 第二次等待仍未 signaled → 写 `probe_terminate=unconfirmed`，返回 **92**（不取退出码，不声称探针结束）。
  - 已 signaled → 写 `probe_terminate=confirmed`，继续 `GetExitCodeProcess`，得到 90，写 `probe_exit=90`，返回 90。
- `GetExitCodeProcess` 失败仍是 91（`probe_exit_obtained=no`）。
- `launcher_exit` 必须是**真实**退出码：全文件只允许一条 `launcher_exit=`。实现上把 `Main` 收成 `try { rc = Run(args); } catch { rc = 88; } FlushCtl(rc); return rc;`，并删除 `Die`/`TryWriteCtl` 里的 `FlushCtl(-1)`；`Environment.Exit` 跳过 `finally`，不能再依赖外层 `finally` 写终值。
- 现状 `:405` 的 `FlushCtl(0)` 是硬编码 0，与真实结果无关，v6 必须去掉。

---

## §4 observer：本次实例绑定、终态归属与证据收尾

### 4.1 运行前门（67）

顺序：证据文件排他创建（66）→ 连服务、取任务 → **解析 XML 核对（67）** → 运行前实例集检查（67）→ 建三管道 → `Run`。

`XDocument.Parse` 核对项：

- `<Actions>` 恰好一个 `<Exec>`；`<Command>` 全等 `LauncherPath`；`<Arguments>` 缺失或空串。
- `<UserId>`：SID 形态用 `SecurityIdentifier.Translate(NTAccount)` 规范化，账号名形态用 `NTAccount.Translate(SecurityIdentifier)` 规范化，最终必须等于 `RunnerSid`。
- `<LogonType> == S4U`；`<RunLevel> == LeastPrivilege`；`<Triggers>` 缺失或空；`<Enabled> == true`；`<Hidden> == false`。
- `<MultipleInstancesPolicy> == IgnoreNew`（新增；这是“排他运行”的服务端依据）。
- 记录 `<ExecutionTimeLimit>` 原值（只记录，不据此改判定）。

运行前 `task.GetInstances(0)` 必须为空；非空 → 67（已有实例在跑，本次不启动）。

### 4.2 GUID 生命周期（76 / 75）

```
object running = Com(task, "Run", "");
string guid = ComGet(running, "InstanceGuid").ToString();   // 必须 Guid.TryParse
```

- 10,000 ms 内用 `GetInstances(0)` 找到该 GUID（100 ms 间隔）；从未出现 → 76。
- 轮询记录**每一个**出现过的 GUID；出现非本 GUID 的实例 → 74（并发/外来实例，立即判失败）。
- 该 GUID 消失且实例集为空 → 进入 4.3；超过 `started + 900,000 ms` 仍在 → 75。
- 75/76 路径**不读** `LastTaskResult` 作为放行依据。

### 4.3 终态归属（74；宁可判未证，不给 0）

`LastTaskResult` 是任务级、不是实例级；单靠“GUID 消失 + 1 秒窗”不能排除相邻实例（ADJ-008 第 4 条）。本合同用四道交叉，全部通过才认终态：

1. **进程时间**：从 `GetNamedPipeClientProcessId` 得到的 launcher PID，用 `GetProcessTimes` 取创建时间（UTC）；必须 `>= started`（`started` 在 `Run` 之前取）。早于本次运行 → 69（外来/残留进程）。
2. **排他性**：XML `IgnoreNew` 由任务计划服务强制执行；运行前实例集为空；轮询期间从未出现非本 GUID 实例。三者同时成立，才允许把“本 GUID 消失后读到的任务结果”视为本次运行的结果。
3. **结果等式**：`LastTaskResult` 解析为十进制整数，必须等于 ctl 的 `probe_exit`。不等 → 74。
4. **时间等式 + 静默复查**：`LastRunTime` 转 UTC 后落在 `[started, disappeared + 2 s]`；随后 3,000 ms 内每 100 ms 复查，实例集仍为空且 `LastRunTime`/`LastTaskResult` 均未变化；有变化 → 74。

四道全过，meta 记 `terminal_attribution: "guid+ignorenew+result_equality"`；任何一道缺失或不成立，记 `"unproven"` 并返回 74——**即使 ctl 显示 `probe_exit=0` 也不返回 0**。

**待裁定（不自行选）**：上述“排他 + 结果等式”是否足以满足“可归属于本 GUID 的终态证据”。若裁定方要求实例级终态事件，唯一更强证据是 `Microsoft-Windows-TaskScheduler/Operational` 日志里按 InstanceId 取 201 事件；该日志默认未启用，启用它是对系统的写操作，需要单列一张票。本合同不请求启用。

### 4.4 并发读流与统一截止

- **读流在连接成功的那一刻启动**：每个 connect 线程在 `ConnectNamedPipe` 返回成功后立刻启动该流的 `CaptureTo`，不等到 `Run` 之后、更不等到进程结束之后。这样 launcher/探针写满 64 KB 也不会把对方卡死。
- **一个绝对截止时间**：`deadline = started + 900,000 ms`，在 `Run` 之前算好。连接 join、采集 join、GUID 轮询、静默复查全部用 `deadline - UtcNow` 的剩余量；不出现“每线程各自 120 s”这种可叠加的等待。
- 截止到点时仍有线程阻塞：对相应管道 `CancelIoEx(handle, NULL)`，再 `CloseHandle`，再 join；记录 `capture_cancelled`。

### 4.5 证据收尾：任何 post-creation 失败都必须留下 meta

现状 `Fail()`（`w18-observer.cs:156-160`）直接 `Environment.Exit`，会跳过 meta；`run.meta.json` 又只在成功路径末尾（`:475-480`）创建。v6 改为：

- 证据三文件创建**之前**的失败（60–65、66）可以直接退出。
- 三文件创建**之后**的任何失败（67–77、70）走 `Abort(code, why)`：停止发起新动作 → 若探针已启动，继续排空到 EOF 或 deadline → `CancelIoEx`/关闭管道 → **写 `run.meta.json`（`CreateNew`）** → 按优先级退出。meta 里未取得的字段写 `null`，不猜值。
- `Abort` 不得覆盖已存在的证据文件；`run.meta.json` 已存在时按 66 处理并保留旧件。
- 未绑定（76）/未结束（75）路径同样写 meta：`task.instances_seen`、最后一次 `LastRunTime`、`disappeared_utc=null`、`streams` 的实际字节/SHA（若已排空）。

meta 必备字段（ASCII，JSON 转义沿用 `Json()`）：

```
observer{sid,il,started_utc,deadline_utc}
task{name,xml_sha256,xml,multiple_instances,prev_instances,guid,instances_seen[],
     disappeared_utc,last_task_result,last_run_time,terminal_attribution}
client{pid,image,sid,il_at_accept,admin_group,admin_group_deny_only,created_utc}
token_gate{written,sid,il}
streams{stdout{bytes,sha256},stderr{...},ctl{...}}    // 未取得写 null
ctl{verdict,probe_exit,resumed,launcher_exit,probe_timeout,probe_terminate}
failure{code,why} | null
exit_code
```

### 4.6 observer 退出码（最终）

| 码 | 含义 |
| --- | --- |
| 0 | 探针 rc=0，且令牌门、本次绑定、终态归属全部成立 |
| 60 | observer 身份/参数不符 |
| 61 | 参数非零 |
| 62 | launcher 缺失 |
| 63 | launcher 长度或 SHA 不符 |
| 64 | 证据目录缺失 |
| 65 | 证据目录 DACL 不符 |
| 66 | 证据文件已存在 |
| 67 | 任务定义不符，或运行前已有实例 |
| 68 | 管道创建/连接错误，或 token_gate 写失败 |
| 69 | 连接超时、客户端身份不一致，或客户端进程早于本次运行 |
| 70 | 未处理异常（仍写 meta） |
| 72 | ctl 不足以证明探针执行并返回 |
| 73 | 探针执行且非 0（含 90 超时） |
| 74 | 结果/自述/绑定矛盾，或终态归属未证 |
| 75 | 本次实例未在时限内结束 |
| 76 | 本次实例未绑定（GUID 无效或从未出现） |
| 77 | 令牌级别、SID 或管理员组不符 |

launcher 退出码：80 参数、81 SID、82 管理员、83 IL≠Medium、84 powershell 钉值、85 探针文件、86 降权/读回、87 token_gate 未确认、88 管道/属性/创建失败、89 子进程令牌不符、90 探针超时、91 退出码未取得、92 超时后终止未确认。

---

## §5 部署修订（只写文本，不改 v4，不运行）

`provision-20261120-v4.ps1:341-349` 已能证明“目标字节 == 刚写入的字节”，但 `:364-370` 放两个 exe 时只核长度。修订稿（下一版 provision，需单独部署票）必须：

1. 新增四个 `Mandatory` 参数：`-LauncherBytes`、`-LauncherSha256`、`-ObserverBytes`、`-ObserverSha256`；SHA 必须 `^[0-9A-F]{64}$`，长度必须 `> 0`。
2. **每件源文件只读一次**：`[System.IO.File]::ReadAllBytes($src)`，在该缓冲区上算长度与 SHA-256，同时与（a）四个入参、（b）阶段 1/阶段 2 回执中的 `artifact.bytes`/`artifact.sha256` 三方比对；任一不等 → 83，停止，不写目标。
3. 用**同一缓冲区**排他写入目标（`Put-BytesExclusive` 接受 `[byte[]]`），不得“先按路径求哈希、再重新打开取另一份字节”。
4. 写完对目标做一次 `ReadAllBytes`，逐字节与缓冲区比较并重算 SHA；不等 → 83。
5. 回执里把这四组值改成“入参 / 回执 / 实测”三列；现有 probe 的 83 门与 SID 交叉门保持不变。
6. 失败保留现场，不自动回滚（沿用 ADJ-004 第 2 条）。

---

## §6 v6 源码改动锚点

| 文件:行（v5） | 改动 |
| --- | --- |
| `w18-low-launcher.cs:294-296` | ctl 改为 `GENERIC_READ\|GENERIC_WRITE` 打开；stdout/stderr 不变 |
| `:301` 之后 | 新增 `WaitTokenGate`（30 s），要求 `token_gate sid=<sid> il=8192`；失败返回 87，且此前不得调用 `SetTokenInformation` |
| `:305-330` | 不变（降权 + 读回 0x1000 仍是硬门） |
| `:348` | 不变（`Marshal.SizeOf(STARTUPINFOEX)`；位数由 `/platform:x64` 固定） |
| `:371-384` | 不变（挂起子进程 SID/IL 门） |
| `:387` | 600,000 ms；超时 → `TerminateProcess(...,90)` + 10 s 复查；未确认 → 92 |
| `:389-391` | 超时路径也取退出码并写 `probe_exit`（=90） |
| `:405`、`:122-127` | 去掉 `FlushCtl(0)` 与 `FlushCtl(-1)`；`Main` 统一 `FlushCtl(rc)`，全文件恰一条 `launcher_exit` |
| `w18-observer.cs:46` | 增加 `PIPE_ACCESS_DUPLEX = 0x00000003` |
| `:185-201` | `CreatePipe` 参数化 access 与 SDDL；ctl 用 DUPLEX，runner 授 `GRGW` |
| `:205-229` | `VerifyClient` 增加 `il == 0x2000`（77）、`TokenGroups` 不含启用的 544（77）、`GetProcessTimes` 创建时间 `>= started`（69） |
| `:361-377` | 连接成功后立即在该线程启动 `CaptureTo`；连接失败记录并继续收尾 |
| `:384` | 解析 XML 并执行 §4.1 全部核对（67） |
| `:386` | 保留 `Run` 返回值，取 `InstanceGuid`；按 §4.2 绑定 |
| `:388-393` | 统一 deadline，不再逐线程 120 s |
| `:395-402` | 三处 client 核对保留；之后写 `token_gate` ack（失败 68） |
| `:404-419` | 删除独立 readers 启动（已并入 connect 线程）；采集 join 用统一 deadline |
| `:421-430` | 删除 `task.State` 轮询与“1 秒窗”；改由 §4.2/§4.3 判定；`LastTaskResult` 只做结果等式 |
| `:475-488` | meta 全路径可写；退出按 §4.6 优先级 |
| `:156-160` | `Fail` 之后新增 `Abort`（写 meta 再退出）；证据文件创建后不再用裸 `Environment.Exit` |

---

## §7 仍未实测（保留，不删门、不扩权）

1. `Marshal.SizeOf(typeof(STARTUPINFOEX))` 的数值：阶段 1 回执填 `NOT_MEASURED`。
2. S4U 产出的令牌是否恰为 Medium：ack 屏障与 77 会把它变成硬失败，而不是静默降级。
3. Medium/Low launcher 能否对 SYSTEM 管道服务端取得 `PROCESS_QUERY_LIMITED_INFORMATION`。
4. `GetInstances(0)` 在 SYSTEM 侧对 S4U 任务的可见性：若不可见，走 76，不给 0。
5. `LastRunTime` 的本地/UTC 精度：按 §4.3 的 2 s 容差处理，不单独放宽。
6. 任务计划服务是否允许双工 ctl 管道上的并发读写：未实测；失败表现为 ack 超时 → launcher 87，属安全失败。

---

## §8 本轮未做与下一步

- 未建账号、未建目录、未替换、未编译、未部署、未注册任务、未运行探针/W、未改 v5 五件。
- v5 五件钉值不变：launcher 19,585 / `A04A34F4…F5DA`，observer 23,281 / `0AEB4EFC…9BFB`。
- 下一步二选一，均需新裁定：
  1. 机主执行账号票并把回执贴回；随后另裁阶段 0。
  2. 不建账号，停等；无需轮询。
