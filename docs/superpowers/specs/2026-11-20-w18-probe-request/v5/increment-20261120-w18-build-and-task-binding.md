# W-18 增量稿：构建区分离 / SID 来源 / 任务实例绑定

回应 ADJ-20261120-007。本文只是文本增量，**未替换、未编译、未部署、未创建任何目录**；v5 五件未改动一字节。

三个新增面：§1 构建根与临时写面（与部署区分离）、§2 真实 runner SID 的来源与时序、§3 observer 的本次实例绑定、令牌级别核对与有界等待。§4 是写 §2 时查出的部署脚本缺口，**不在原申请里**，必须一并知情。§5 列出仍未实测项。

---

## §1 构建根：与部署区物理分离

### 1.1 部署根不能再被当作构建根的父级

`provision-20261120-v4.ps1:52` 把 `$Root` 写死为 `C:\ProgramData\XuanJiZi`，`:141-142` 对 `$Root` 与三个子目录逐个执行"存在即退 71"。因此任何写在 `C:\ProgramData\XuanJiZi\...` 下的构建产物，都会让保留的部署脚本在第一步就退出 71——这正是 ADJ-007 第一条阻断。

### 1.2 新构建根（绝对、唯一）

```
C:\ProgramData\W18-Build-20261120
```

- 与 `C:\ProgramData\XuanJiZi` 是**同级**，父目录 `C:\ProgramData` 已存在，不需要创建任何父级。
- 构建全程不读不写 `C:\ProgramData\XuanJiZi`；构建结束后由只读断言确认该路径**仍不存在**（否则判构建失败，因为说明编译过程越界了）。
- 不预创建、不复用、不事后删除：目录**已存在即中止**（构建码 B1），原样保留现场交裁定。

### 1.3 创建方式：DACL 在创建调用内生效

与 provision 的 `New-ClosedDirectory` 同一手法（SDDL 传入 `CreateDirectoryW`），不采用"先建后 icacls"：

```
O:BAG:BAD:P(A;OICI;FA;;;S-1-5-32-544)(A;OICI;FA;;;S-1-5-18)
```

三条属性：所有者 Administrators、只授 Administrators 与 SYSTEM 全权、**不含 runner 与 `BUILTIN\Users`**。这样即使 `C:\ProgramData` 允许 Users 建目录，也不能在构建根内留下可被子进程替换的文件。

`_tmp` 子目录用同一 SDDL 单独创建，只作编译进程的 `TEMP`/`TMP`。

### 1.4 临时写面（回答 ADJ-006 的"两处互相矛盾"）

- 只设一处：编译进程的 `$env:TEMP`/`$env:TMP` 指向 `C:\ProgramData\W18-Build-20261120\_tmp`。
- 不声明"留在系统 TEMP"：v4 里那句话作废。
- 编译命令显式 `/debug-`，不产生 `.pdb`；`/nologo /target:exe /platform:x64 /out:<构建根>\w18-low-launcher.exe`，输出只有一个文件。
- 编译后对构建根做递归枚举（`Get-ChildItem -Recurse -Force`），期望集合**恰好**为 `{ w18-low-launcher.exe, _tmp }`（`_tmp` 必须为空）。多出任何文件、任何子目录 → 判构建失败（B5），不清理、不删除、原样报告。
- 构建回执固定写入构建根 `build.receipt.json`（后写），内容是：`csc.exe` 路径/字节/SHA、源码路径/字节/SHA、完整 argv、`Marshal.SizeOf` 运行值（见 §3.5）、产物字节/SHA、枚举清单、四个目录的 DACL 读回与所有者。

---

## §2 真实 runner SID 的来源与时序

### 2.1 结论先行：账号必须先于编译存在

launcher 的 `ExpectedRunnerSid`（`w18-low-launcher.cs:32`）、observer 的 `RunnerSid`（`w18-observer.cs:35`）都是**编译期常量**，launcher 又按设计只接受零参数。所以 SID 不可能在运行期注入——若允许注入，被测方就能自己指定"我该是什么身份"，令牌门立刻失效。

由此得到一条硬时序（与 ADJ-006 的"外部钉定"次序一致，只是把账号创建摆到最前）：

```
账号创建（机主单次票） → SID 回执 → 阶段 0 占位符替换 → 探针最终字节
→ 阶段 1 编译 launcher → 阶段 2 编译 observer → 部署票
```

**推论**：编译票无法先于账号创建票执行。若裁定希望先审编译、后建账号，那么阶段 0 无合法 SID 可替换，只能停在占位符阶段——这一点请裁定方明确取舍，我不自行选。

### 2.2 SID 回执（机主执行，单次）

回执至少包含四条互相独立的读法，必须全部相等：

1. `(New-Object System.Security.Principal.NTAccount('w18runner')).Translate([System.Security.Principal.SecurityIdentifier]).Value`
2. 反向 `(New-Object System.Security.Principal.SecurityIdentifier($sid)).Translate([System.Security.Principal.NTAccount]).Value` 必须回到 `w18runner`
3. `Get-CimInstance Win32_Account -Filter "Name='w18runner'"` 的 `SID`（不同 API 路径）
4. `Get-LocalGroupMember -SID S-1-5-32-544` 中**不出现**该 SID（非管理员）

并记录账号创建时刻、创建者 SID、`net user w18runner` 原文。任一不符 → 停，不进入阶段 0。

### 2.3 阶段 0 替换的核对

- SID 必须匹配 `^S-1-5-21-\d+-\d+-\d+-\d+$`，否则停（占位符替换错一位就等于把门给了错误主体）。
- 替换前记录每个文件里 `__W18_` 出现次数；替换后**全目录**再扫一次，剩余 `__W18_` 必须只剩 observer 的 `__W18_LAUNCHER_SHA256__` / `__W18_LAUNCHER_BYTES__`（这两个留到阶段 2，因为它们的值来自阶段 1 产物）。
- 逐文件 diff 必须**只落在占位符那几行**；任何其它行变化 → 停。

### 2.4 部署时的一致性交叉核对

provision 运行期会自行把 `-RunnerAccount` 解析成 SID（`:72` 解析失败、`:73` 是管理员/SYSTEM 即停）并据此写 DACL。部署票必须要求：**provision 解析出的 SID == 阶段 0 写进二进制的 SID**，否则停——否则 DACL 授予的主体与二进制内常量不是同一个账号，"启动器以 runner 身份运行"这句话就不成立。

---

## §3 observer：本次实例绑定、令牌级别、有界等待

### 3.1 当前缺陷（v5 行号）

- `:384` 取了 `task.Xml` 之后**只存进 meta**（`:472`），从未核对动作与身份。
- `:386` `Com(task, "Run", "")` **丢弃返回值**，没有拿到本次实例。
- `:430-434` 轮询的是 `task.State`，不是本次实例；`:428` 在等待可能已耗尽的情况下仍读 `LastTaskResult`。于是上一次的 `0` 可以冒充本次成功。

### 3.2 启动前核对任务定义（新退出码 67）

顺序改为：证据文件排他创建（66）→ 连服务、取任务 → **核对 XML（67）** → 建三管道 → `Run`。核对项（`XDocument.Parse`，不用字符串包含）：

- `<Actions>` 恰好一个 `<Exec>`；`<Command>` 全等 `LauncherPath`；`<Arguments>` 缺失或为空串。
- `<UserId>` 经 `NTAccount.Translate(SecurityIdentifier)` 后全等 `RunnerSid`（不比对字符串形态，避免"SID 写成账号名"这种等价写法误判）。
- `<LogonType>` == `S4U`；`<RunLevel>` == `LeastPrivilege`；`<Triggers>` 缺失或空；`<Enabled>` == `true`；`<Hidden>` == `false`。

任何一项不符 → 67，**不调用 `Run`**，不产生本次证据文件之外的东西。

### 3.3 绑定本次实例（新退出码 75 / 76）

```
object running = Com(task, "Run", "");
string guid = ComGet(running, "InstanceGuid").ToString();
```

- `guid` 必须能 `Guid.TryParse`（长度 36 形状）→ 否则 76。
- **出现**：轮询 `task.GetInstances(0)`，在 10,000 ms 内找到 `InstanceGuid == guid` 的实例（100 ms 间隔）；从未出现 → 76，判失败，**不看 `LastTaskResult`**。
- **结束**：继续轮询，直到该 guid 从 `GetInstances(0)` 中消失**且** `task.State != "4"`；上限仍为 `RunTimeoutMs`（900,000）。超时 → 75，判失败，**即使 `LastTaskResult == "0"` 也不放行**——这就是 ADJ-007 说的"旧成功冒充本次成功"的堵口。
- 仅在上述"结束"成立后才读 `LastTaskResult` / `LastRunTime`；并要求 `LastRunTime >= started - 1s`（任务计划程序时间精度为秒），否则 74。

不用 `IRunningTask` 自身缓存做判定，改用 `GetInstances` 枚举按 GUID 匹配：不依赖 COM 对象是否自动刷新，能明确区分"没启动"与"已结束"。

### 3.4 令牌级别核对（新退出码 77，独立证据）

三条管道连接时已经拿到了**连接方进程的真实令牌**（`:409-415` 的 `VerifyClient`），这是本次唯一不依赖被测方自述的身份证据。新增两条断言：

- `csidOut == RunnerSid`（起进程的账号就是编译期钉定的那个）
- `cilOut == 0x2000`（连接时为 **Medium**；若 S4U 实际给出 Low，这里会是 `0x1000`）

再与 ctl 自述交叉：`launcher_sid == RunnerSid`、`launcher_il_before == 8192`、`launcher_il_after == 4096`、`probe_resumed == yes`；四者任一与其管道证据矛盾 → 74。

**判定时机**：这些检查**不在读完流之前提前 `return`**。原因：提前退出会让 launcher 的管道写端无人读，进程卡住并留下半截现场；而 observer 本来就只能在事后判定。所以顺序是"采集完整 → 写 meta → 按 75/76 > 77 > 74 > 73 > 72 的顺序判"。这与 launcher 侧"先挂起、核完令牌才 `ResumeThread`"的语义不冲突：探针的唯一放行点仍在 launcher 内。

### 3.5 退出码表（v5 基础上增补）

| 码 | 含义 |
| --- | --- |
| 66 | 证据文件已存在 |
| 67 | 任务定义与预期不符（动作/账号/S4U/LeastPrivilege/无触发器） |
| 68 | 管道连接错误 |
| 69 | 管道连接/采集超时或三方身份不一致 |
| 70 | observer 未处理异常 |
| 72 | ctl 不足以证明探针执行并返回 |
| 73 | 探针执行且非 0 |
| 74 | 任务结果/自述与独立证据矛盾 |
| 75 | 本次实例未在时限内结束（**不看旧 LastTaskResult**） |
| 76 | 本次实例未绑定（GUID 无效或从未出现） |
| 77 | 令牌级别或账号不符（SID 非 runner，或 IL 非 Medium） |

`Marshal.SizeOf(typeof(STARTUPINFOEX))` 的运行值仍属未实测项，本稿把它列为阶段 1 编译回执必须回报的字段（§1.4 回执），不在此处猜数。

---

## §4 写 §2 时查出的部署缺口（原申请未含）

`provision-20261120-v4.ps1:364-370` 放置 `w18-low-launcher.exe` 与 `w18-observer.exe` 时，只做了 `Put-BytesExclusive` 与一条长度 `Note`，**没有任何 SHA 门**；而探针在 `:357-361` 是有 `83` 的。也就是说：现在这套部署脚本会把 `$PackageDir` 里的任意同名文件搬进启动器目录，只记录长度。

最小补法（只在部署票内提出，v4 文本不动）：

- 参数增加 `-LauncherBytes/-LauncherSha256/-ObserverBytes/-ObserverSha256`，四个都 `Mandatory`，`89` 号码校验 64-hex。
- 循环内先核源文件 `Get-FileHash`，再 `Put-BytesExclusive`，再对目标重算并与入参比对，不符 `83`。
- 回执里这四个值改为"入参 vs 实测"两列，而不是只有实测。

不加这条，前面所有"编译产物 pin"到部署环节就断了链。

---

## §5 仍未实测（保留，不删门、不扩权）

1. `Marshal.SizeOf(typeof(STARTUPINFOEX))` 的实际数值（阶段 1 回执回报）。
2. S4U 产出的令牌是否恰为 Medium（§3.4 会在实测中把它变成硬失败，而不是静默降级）。
3. Medium/Low 的 launcher 能否对 SYSTEM 管道服务端取得 `PROCESS_QUERY_LIMITED_INFORMATION`（未通即 launcher 失败即停，不改设计）。
4. `GetInstances(0)` 在 SYSTEM 侧对 S4U 任务的可见性（按文档应可见，未实测；若返回 0 个实例，则 §3.3 会判 76 失败而不是假通过）。

---

## §6 本轮边界

未创建 `C:\ProgramData\W18-Build-20261120`，未创建 `C:\ProgramData\XuanJiZi`，未编译，未注册任务，未运行探针，未改 v5 五件。仅新增本文件。
