# W-18 v5 窄修稿（对应 ADJ-20261120-006）

本稿只改 ADJ-006 点名的四处代码缺陷，并重写编译申请为两阶段。v4 六件原件保留在原目录，未改一字节。
本轮未编译、未替换占位符、未建目录、未注册任务、未运行探针或 W。

## 0. 交付面

新目录 `docs/superpowers/specs/2026-11-20-w18-probe-request/v5/`：

| 文件 | 性质 |
| --- | --- |
| `2026-11-20-w18-v5-narrow-revision.md` | 本文件 |
| `w18-low-launcher.cs` | 由 v4 复制后改 1 行代码 + 头部注释 |
| `w18-observer.cs` | 由 v4 复制后改 3 处代码 + 1 处 FileShare + 2 个辅助函数 |
| `README.md` | 单套执行合同（只描述 v5 这一套） |
| `MANIFEST.txt` | 本目录钉值 |

沿用件（未改，pin 见 §5）：`../v4/load-probe-20261120-v4.ps1`、`../v4/provision-20261120-v4.ps1`。

## 1. 四处代码缺陷的修法

### 1.1 launcher 的扩展启动结构大小（v4 `w18-low-launcher.cs:343`）

```csharp
// v4
siex.si.cb = Marshal.SizeOf(typeof(STARTUPINFO));
// v5
siex.si.cb = Marshal.SizeOf(typeof(STARTUPINFOEX));
```

`CreateProcessW` 收到的指针是 `STARTUPINFOEX`，且 flags 带 `EXTENDED_STARTUPINFO_PRESENT`。`cb` 是 Windows 判断结构种类与 `lpAttributeList` 是否可信的依据；填普通结构的大小时，属性表可能被静默忽略而不是报错，结果是三条句柄白名单失效、子进程拿到继承的整份句柄表。改后 `cb` 与实际结构一致。

### 1.2 observer 调用 `RegisteredTask.Run` 的参数个数（v4 `w18-observer.cs:352`）

```csharp
// v4
Com(task, "Run", "", 0, false, null);
// v5
Com(task, "Run", "");
```

`ITaskService`/`IRegisteredTask.Run` 只有一个入参 `parameters`（BSTR）。多传的四个实参在 `InvokeMember` 下不构成重载解析，只会得到参数个数不符的调用失败。改后与签名一致；`Com()` 的 `params object[]` 仍按单实参分派。

### 1.3 observer 少比 stderr 的进程身份（v4 `w18-observer.cs:364-366`）

```csharp
// v5，三条流全部互比
if (cpidOut != cpidErr || cpidErr != cpidCtl) Fail(69, "client_pid_inconsistent");
if (csidOut != csidErr || csidErr != csidCtl) Fail(69, "client_sid_inconsistent");
if (cilOut != cilErr || cilErr != cilCtl) Fail(69, "client_il_inconsistent");
```

v4 只比 stdout 与 ctl 的 pid，stderr 的 `VerifyClient` 结果被算出后丢弃。改后 pid、SID、完整性级别三项都由三条流共同成立才算通过；任一不符即停在 69，不继续读流、不写 meta。

### 1.4 observer 在探针未通过时仍返回 0（v4 `w18-observer.cs:427`）

v4 在写完 `run.meta.json` 后无条件 `return 0`。v5 把判定移到 meta 之后、返回之前：

```csharp
string ctlText   = ReadCtl(fCtl);
string resumed   = CtlField(ctlText, "probe_resumed");
string obtained  = CtlField(ctlText, "probe_exit_obtained");
string probeExitText = CtlField(ctlText, "probe_exit");
...
if (ctlVerdict != "consistent") return 72;   // 拉不起、没跑起来、或控制行不全/重复
if (probeExit != 0)            return 73;   // 探针跑了但失败
if (lastResult != "0")         return 74;   // 任务结果与自己的控制行不一致
return 0;                                   // 只有探针退出 0 且任务结果 0
```

配套三点：

- `CtlField()` 要求该键**恰好出现一次**，零次或多次都返回 null，避免重复行被当成有效证据；`probe_exit_obtained=yes` 不会被误配成 `probe_exit=`。
- `run.meta.json` 增加 `"ctl"` 块（`verdict`、`probe_exit`、`resumed`、`launcher_exit`），meta 仍先落盘再判定——证据保留，但**写盘不等于通过**。
- `launcher.ctl.txt` 的写句柄由 `FileShare.None` 改为 `FileShare.Read`（仅此一个文件；stdout/stderr/meta 仍是 `None`），因为判定要在本进程内把该文件读回来。排他创建（`CreateNew`）性质不变，仍是已存在即退 66。

`launcher_exit` 只作为录下的现场值，不参与判定：launcher 的收尾 `FlushCtl(0)` 在早退路径上也会写 0，权威进程状态是任务调度器的 `LastTaskResult`。

### 1.5 退出码（v5）

| 码 | 含义 |
| --- | --- |
| 60 | observer 自身不是 SYSTEM |
| 61 | 带了参数 |
| 62 / 63 | launcher 不存在 / 字节或 SHA 不符 |
| 64 / 65 | 证据目录缺失 / DACL、所有者或继承符不合规 |
| 66 | 证据文件已存在（不覆盖） |
| 67 / 68 | 管道创建失败 / 连接失败 |
| 69 | 客户端身份不一致或捕获失败 |
| **72** | 控制通道不能证明探针跑过并返回了码 |
| **73** | 探针已运行且退出非 0（原码值与 `probe_exit=` 同值记录在 meta） |
| **74** | 任务结果与其控制行不一致 |
| 70 | 未预期异常 |
| 0 | 探针退出 0 且任务结果 0 |

## 2. 本稿没有改的东西

- 探针 `load-probe-20261120-v4.ps1`：一字未改，仍为 8,287 B / `892A4D1D…`。它的六道门、`W18-Sentinel` 唯一写面、首异即停、退出码 0/2/3/4/5/6/8 全部不变。
- 部署件 `provision-20261120-v4.ps1`：一字未改，仍为 21,919 B / `5A33BF2F…`。
- 管道 SDDL（`BA`/`SY`/runner 仅 `GW`）、三条流各自命名、句柄白名单的构成、`CREATE_SUSPENDED` → 核令牌 → `ResumeThread` 的次序、`W18-Evidence` 无 runner ACE 的设计、`W18-Sentinel` 正控：均不变。
- 没有新增目录、没有新增写面、没有新退出路径之外的自由参数。

## 3. 分阶段编译申请（替代 v4 §5）

### 3.1 固定输出目录与无 TEMP 政策

- 输出目录：`C:\ProgramData\XuanJiZi\W18-Build`（绝对路径，唯一）。由机主在编译票内排他创建；已存在即停，不复用、不改 ACL、不删除。
- 编译只写 `/out:` 指定的那一个文件；不加 `/debug`、`/doc`、`/pdb`，不设 `/define`，不引用外部程序集。
- **不使用 TEMP**：v4 中「临时文件留在系统 TEMP」的说法作废。判定改为——编译结束后，`W18-Build` 之外（含 `%TEMP%`）若出现任何本次编译产生的新文件，即视为失败，原样报告、不清理。
- 编译器身份门：`C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe`，2,759,232 B / `4A6D0864E19C0368A47217C129B075DDDF61A6A262388F9D21045D82F3423ED7`，每次调用前核对字节与 SHA。

### 3.2 三个阶段（不可合并、不可跳序）

**阶段 0：源码定稿与钉值**（机主执行，只做文本替换，不编译）

1. 探针：把 `__W18_RUNNER_SID__` 替换为实际 `w18runner` SID，落在 `W18-Build\load-probe-20261120-v4.ps1`；回报字节数与 SHA-256。该副本即「已定稿探针」，其 pin 后续写进 launcher。
2. launcher：把 `__W18_RUNNER_SID__`、`__W18_PROBE_SHA256__`、`__W18_PROBE_BYTES__` 三个占位符替换为上一步的值，落在 `W18-Build\w18-low-launcher.cs`；回报字节数与 SHA-256。
3. 我（只读）核对：定稿 launcher 源码与 v5 模板的差异**只**落在这三个占位符上（逐行比对，替换行之外必须逐字节一致）。不符即停。

**阶段 1：编译 launcher（单票）**

```
C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /nologo /target:exe /platform:anycpu /optimize+ /debug- /out:"C:\ProgramData\XuanJiZi\W18-Build\w18-low-launcher.exe" "C:\ProgramData\XuanJiZi\W18-Build\w18-low-launcher.cs"
```

一次调用、一个源文件。回报：进程退出码、编译输出原文、`w18-low-launcher.exe` 字节数与 SHA-256、`W18-Build` 目录清单（若出现预期外文件，即为失败）。不部署、不复制到 `W18-Launcher`。

**阶段 2：编译 observer（另票）**

1. 机主把 launcher 产物的 SHA/字节数替换进 observer 的 `__W18_LAUNCHER_SHA256__` / `__W18_LAUNCHER_BYTES__`（SID 同阶段 0），落在 `W18-Build\w18-observer.cs`；回报字节数与 SHA。我只读核对差异只在这三个占位符上。
2. 编译命令同上，仅替换文件名与 `/out:`；回报同阶段 1。

**为什么不一次编译两个**：observer 的源码常量必须包含 launcher 产物的 SHA，先编 launcher 才能得到该值；且 ADJ-006 已明确允许拆成两阶段。

### 3.3 本稿不申请的事

部署、复制进 `W18-Launcher`、建 `W18-Evidence`/`W18-Sentinel`/`W18-Launcher`、建 `w18runner` 账号、注册 `W18-Observer`/`W18-Low-Launcher` 任务、运行探针、执行 W——全部不在本稿申请范围内，仍需各自裁定。

## 4. 现场与边界

- 本轮：未编译、未运行 csc、未替换任何占位符、未建 `W18-Build`、未碰 `C:\ProgramData`。
- `C:\ProgramData\XuanJiZi` 仍不存在；`s1a-root-20261119b`、`w-terminal-20261119b` 不存在；§507.8 原件 16,326 B / `BD17FAAD…` 原位。
- v4 七件（含 MANIFEST）未改，pin 与 ADJ-006 的认定一致。

## 5. 未实测项（保留，不删门）

1. `S4U` 产出的令牌是否恰为 Medium（`0x2000`）：启动器硬性拒绝其它值；若实测不是 Medium，要改设计而不是放宽门。
2. Medium/Low 的 launcher 能否对 SYSTEM 的管道服务端取得 `PROCESS_QUERY_LIMITED_INFORMATION`：不通则 `VerifyClient` 停在 69，需另行设计，不得降级为「不核身份」。
3. `Marshal.SizeOf(typeof(STARTUPINFOEX))` 在 `CharSet.Unicode` + 字符串字段下的具体数值未在本机计算过（未编译）；编译票回执应附该值以便自证与 Windows 期望一致。

## 6. 需要裁定的事项

1. 是否接受本窄修稿为 v5 定稿（四处代码 + 退出码 72/73/74）。
2. 是否批准阶段 0 的文本替换（机主执行）与阶段 1 的单次 launcher 编译。
3. 阶段 1 产物核对通过后，再单独批准阶段 2。
