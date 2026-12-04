# 2026-11-21 W-18 机主账号一次性创建：v3 窄补丁与执行申请（申请稿）

状态：**申请稿，未执行。** 本稿不建账号、不建目录、不写任何 PS1、不调用编译器、不加载类型、不运行读回、不改执行策略、不碰 ZoneMap。文中所有"预期"均为静态推演，不是实测。

对象：`docs/superpowers/specs/2026-11-20-w18-probe-request/v7/2026-11-21-w18-readback-v3-review.md`（下称 v3），64,223 B / `fc419bdaa25f07e6046ba4adf962f962a998808362d4fe2528cef9c83b55bec6`，1,044 行，CR 0，无 BOM；唯一 PS 围栏第 36–955 行，正文 920 行 / 48,765 B，Parser 8,980 tokens / 0 errors。按 ADJ-20261121-006，本稿不重抄整份合同，只交：三项裁定的精确窄补丁、被裁对象的后像 pin、以及一份区分为"暂存步骤 / 机主父端 / 回执 / 捕获"的单次执行申请。

## 0 本稿的边界

- 只改 v3 的一处 PS 正文（补丁 A）与五处文档文字（补丁 B–H）。所有 `old` 行号都是 **v3 原稿的全文行号**；补丁 A 之后正文行数变化，下游行号引用不重编，统一以 §3 的后像 pin 为准（见补丁 H）。
- 不新建目录、不写 PS1、不更新 `v7/MANIFEST.txt`、不动 v3 与 ticket v2 原件。
- 走正常 `-File` 加载，不使用 `-ExecutionPolicy`、`Bypass`、`Unblock-File`、内存代载或换址；若现行策略拒绝，即停（§5）。
- 不把任何负例写成"已运行"；PS 5.1 的 cmdlet 行为核验（§1.1、§3.3）是只读内存试验，不涉及账号、文件或编译。

## 1 三项裁定的回应

| 裁定 | 最小改法 | 静态可检点 |
| --- | --- | --- |
| 006.1 回执解析不严 | 采用裁定给的第一种确定性合同：父端唯一序列化 + 子端对解析对象重编码、与原字节逐字节相等；严格 UTF-8 解码；删除对未解码文本的正则计数 | 补丁 A；§3 的后像 pin；§6 负例行 |
| 006.2 §8 只有规则没有票据 | §8 改为具名绝对路径、创建瞬间施加最终安全描述符（非"先写再补"）、SHA 由父端直接传子端、暂存体 pin 与 `Zone.Identifier` 检查 | 补丁 C；§4.1 落点表；§4.3 父端正文 |
| 006.3 `2>` 不是原始字节证据 | 父端改用 `System.Diagnostics.Process` + 两条 `BaseStream` 原始读入，口令交互与子进程流分离，空流/未取得流分列 | 补丁 B（§4 末段）；§4.3；§4.6 |

### 1.1 回执为什么只能靠"规范形逐字节相等"

本轮只读内存核验（未写文件、未编译、未建账号）：

| 观察 | 结果 |
| --- | --- |
| PS 5.1 对 `{"A":1,"A":2}` 的 `ConvertFrom-Json` | **不报错**，静默保留后者，重编码为 `{"A":2}` |
| 同上，重复键用转义拼写 `"\u0041"` | 同样静默折叠为 `{"A":2}` |
| 规范序列化往返（`ConvertTo-Json -Compress -Depth 4`） | 原文本等于重编码文本 |
| 单元素对象数组 `[{"A":1}]` | 解析为 `System.Object[]`，非 `PSCustomObject` |
| 严格 UTF-8（`UTF8Encoding($false,$true)`）解码 `7B FF 7D` | 抛异常（替换解码不会） |

结论：v3 第 469–470 行"对未解码原文数 `"KEY":` 出现次数"既挡不住转义重复键，也不能作为格式合同；解析器本身也不报错。唯一确定性判据是：**文件字节 == 子端对该文件解析结果做同一 cmdlet、同一参数、同一属性顺序的规范序列化字节**。重复键（任意拼写）、BOM、空白、尾随换行、转义键名都会让两侧字节不等，从而被拒；正常父端产物天然相等。

## 2 相对 v3 的窄补丁

补丁一律按"v3 全文行号 + 整行替换/插入"表述；插入文本的行分隔为 LF，末尾不带 LF。围栏定界符本身不属于被插入文本。

### 2.1 补丁 A（PS 正文；替换 v3 第 448–471 行）

替换后正文行为 §3 给出的后像。被替换区间含：v3 的替换型 UTF-8 解码（448–452）、`ConvertFrom-Json` 与三型判定（453–460）、关闭 `if ($null -ne $receiptBytes)` 的 `}`（461）、`$allowed` 列表（463）、键集合两循环（464–471，其中 469–470 为正则计数）。`$allowed` 数组文本与后续 `$vVersion` 取值链保持一致，不改。

```powershell
        $strictUtf8 = New-Object System.Text.UTF8Encoding($false, $true)
        $utf8Ok = $true
        try { $receiptText = $strictUtf8.GetString($receiptBytes) }
        catch { $utf8Ok = $false; [void]$script:P13['unproven'].Add('receipt_utf8_invalid') }
        Add-Line 'RECEIPT_UTF8_STRICT' ([string]$utf8Ok)
        if ($utf8Ok) {
            if ([string]::IsNullOrEmpty($receiptText)) { [void]$script:P13['unproven'].Add('receipt_empty') }
            else {
                $parseError = $null
                try { $receiptObj = ConvertFrom-Json -InputObject $receiptText -ErrorAction Stop }
                catch { $parseError = $_ }
                if ($null -ne $parseError) { [void]$script:P13['unproven'].Add('receipt_json_invalid') }
                elseif ($null -eq $receiptObj) { [void]$script:P13['unproven'].Add('receipt_json_null') }
                elseif ($receiptObj -isnot [System.Management.Automation.PSCustomObject]) { [void]$script:P13['unproven'].Add('receipt_json_not_object') }
                else {
                    $canonText = $null
                    try { $canonText = ConvertTo-Json -InputObject $receiptObj -Compress -Depth 4 }
                    catch { [void]$script:P13['unproven'].Add('receipt_reencode_failed') }
                    $canonOk = $false
                    if ($null -ne $canonText) {
                        $canonBytes = [System.Text.Encoding]::UTF8.GetBytes($canonText)
                        if ($canonBytes.Length -eq $receiptBytes.Length) {
                            $canonOk = $true
                            for ($bi = 0; $bi -lt $canonBytes.Length; $bi++) {
                                if ($canonBytes[$bi] -ne $receiptBytes[$bi]) { $canonOk = $false; break }
                            }
                        }
                    }
                    Add-Line 'RECEIPT_CANONICAL' ([string]$canonOk)
                    if (-not $canonOk) { [void]$script:P13['unproven'].Add('receipt_not_canonical') }
                }
            }
        }
    }

    $allowed = @('RECEIPT_VERSION', 'MACHINE', 'ACCOUNT', 'ACCOUNT_SID', 'CREATOR_SID', 'CREATOR_SESSION_ID', 'CREATOR_PROCESS_ID', 'CREATOR_PROCESS_START_UTC', 'CREATED_UTC', 'CREATE_RESULT')
    if ($null -ne $receiptObj -and $receiptObj -is [System.Management.Automation.PSCustomObject]) {
        $names = @($receiptObj.PSObject.Properties | ForEach-Object { [string]$_.Name })
        foreach ($n in $names) { if ($allowed -notcontains $n) { [void]$script:P13['unproven'].Add('receipt_unexpected_key:' + $n) } }
        foreach ($a in $allowed) {
            if ($names -notcontains $a) { [void]$script:P13['unproven'].Add('receipt_missing_key:' + $a) }
        }
```

### 2.2 补丁 B（文档 §4 末段；替换 v3 第 967 行整行）

```text
调用方式（**整段替换 v3 §4 末段**）：读回体以子进程方式启动固定 `C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe`（5.1.19041.7181，455,680 B / `9785001B0DCF755EDDB8AF294A373C0B87B2498660F724E76C4D53F9C217C7A3`），参数为 `-NoProfile -NonInteractive -File <暂存体绝对路径>` 加四个具名参数；**不得**附 `-ExecutionPolicy`、`-Command`、`-EncodedCommand`、`-NoExit`，也不得在已加载 `W18Readback` 类型的宿主内运行（v3 第 273 行拒绝并返 2）。
父端**不得**用 `2>`、`*>`、管道或 `Start-Transcript` 采集报告：PowerShell 5.1 的 `2>` 经过宿主格式化与编码层，不能作为原始字节证据。父端改用 `System.Diagnostics.Process`（`UseShellExecute=$false`、`RedirectStandardOutput/Error=$true`、`CreateNoWindow=$true`），对两条流分别经 `StandardOutput.BaseStream` / `StandardError.BaseStream` 读入独立 `MemoryStream`（不经 `StreamReader` 文本解码），取得原始字节、字节数与 SHA-256；退出码只取 `$proc.ExitCode`。
空流记 `empty`（0 B / SHA-256 `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855`），未取得记 `not_obtained`（bytes 与 sha 均 `null`），两者分列。命令行的四个参数由父端在同一内存中拼装，不落地中间文本。
`-File` 的加载判定只服从当前生效策略（实测 `CurrentUser=RemoteSigned`，`MachinePolicy`/`UserPolicy`/`Process`/`LocalMachine` 均 `Undefined`）。读回体必须放在正常 `-File` 判定可通过的本地路径，且不得带 `Zone.Identifier`；不得以改策略、`Unblock-File`、内存代载或原失败文件换址规避（§5）。
```

### 2.3 补丁 C（文档 §8 第 1–5 项；替换 v3 第 1024–1028 行）

```text
1. **具名落点（本票固定，不含变量推导）**
   - `P  = C:\ProgramData\W18-Owner-20261121`（暂存与运行容器）
   - `S  = C:\ProgramData\W18-Owner-20261121\w18-readback-v3.ps1`（暂存读回体，§3 后像）
   - `O  = C:\ProgramData\W18-Owner-20261121\owner-run.ps1`（机主父端，§3 父端 pin）
   - `R  = C:\ProgramData\W18-Owner-20261121\run`（父端运行目录）
   - `T  = C:\ProgramData\W18-Owner-20261121\run\creation-receipt.json`（回执）
   - `C1 = C:\ProgramData\W18-Owner-20261121\run\readback-stdout.bin`
   - `C2 = C:\ProgramData\W18-Owner-20261121\run\readback-stderr.bin`
   - `C3 = C:\ProgramData\W18-Owner-20261121\run\readback-exitcode.txt`
   以上八个名字逐字写死；任一已存在（含同名但 owner/SD 不符）即整票作废，不覆盖、不改写、不删除、不换址。
2. **创建瞬间即受保护，不是"先写再补"**
   - `P`、`R` 用 `[System.IO.Directory]::CreateDirectory(<绝对路径>, <DirectorySecurity>)` 一次原子创建；SD 先 `SetAccessRuleProtection($true,$false)` 切断继承，再只放 `S-1-5-18`、`S-1-5-32-544` 完全控制（容器+对象继承）与 `S-1-5-32-545` 只读+执行（容器+对象继承），无其它 ACE。创建后 `Get-Acl` 读回：`AreAccessRulesProtected=True`、ACE 数与 SID 集合相符、`Users` 无写/删/改 ACL/取所有权位；任一项不符即停（父端 rc 7）。
   - `T` 由父端以 `FileStream(path, FileMode.CreateNew, FileSystemRights.Write, FileShare.None, 4096, FileOptions.None, <FileSecurity>)` 一次创建，SD 同样保护继承，只有 `S-1-5-18`、`S-1-5-32-544` 可读；写完、关闭后置 `ReadOnly`，再按字节读回重算 SHA，与内存 SHA 不等即停（父端 rc 9）。
   - `S`、`O` 由暂存步骤（§4.2，未授权）写入：同样 `CreateNew` + 最终 SD（`Users` 可读可执行），写后读回校验 §3 的 pin，并确认无 `Zone.Identifier` 流；不符即停。
3. **生成（唯一序列化，父端）**
   - 只在 `New-LocalUser` 返回成功且账号 SID 取到之后一次生成。对象为 `[ordered]@{}`，键序固定：`RECEIPT_VERSION, MACHINE, ACCOUNT, ACCOUNT_SID, CREATOR_SID, CREATOR_SESSION_ID, CREATOR_PROCESS_ID, CREATOR_PROCESS_START_UTC, CREATED_UTC, CREATE_RESULT`；类型固定：`RECEIPT_VERSION` 为 `int` `1`，`CREATOR_SESSION_ID`/`CREATOR_PROCESS_ID` 为 `int`，其余为 `string`。
   - 规范文本 = `ConvertTo-Json -InputObject $obj -Compress -Depth 4`；落盘字节 = `[System.Text.Encoding]::UTF8.GetBytes($json)`，**无 BOM、无尾随 LF/CRLF**。`CREATED_UTC` = 创建调用返回后立刻的 `[DateTime]::UtcNow.ToString('o')`；`CREATOR_PROCESS_START_UTC` = 本进程 `StartTime.ToUniversalTime().ToString('o')`。
   - 子端的判据（补丁 A）：对解析结果用**同一 cmdlet、同一参数**重编码，必须与原字节逐字节相等；否则 `receipt_not_canonical`。这条同时覆盖重复键（含 `\uXXXX` 拼写）、`[{...}]`、BOM、空白与换行差异。
4. **传递（不经手抄）**
   - 父端在写盘前由内存字节算 64-hex，写盘后读回再算一次，两者相等才继续；该 hex 在**同一进程内**直接作为 `-ExpectedReceiptSha256` 传给子进程。父端另打印 `RECEIPT_PATH=`、`RECEIPT_BYTES=`、`RECEIPT_SHA256=` 供留证。
   - 子端只做"文件字节 SHA == 传入 hex"与"规范形逐字节相等"两项比较，不自己产生期望值；禁止读回侧从同一文件现算后再自比。
5. **保护、读回与现场**
   - 读回只以 `FileAccess.Read` 打开 `T`；不写、不重命名、不清理。父端任何一步失败都不删除现场，也不重试。
   - 边界（沿用 v3）：信任机主诚实性，只防"误用旧回执/错账号/错会话/错进程"；不防同时伪造文件与摘要的恶意行为，需要防后者必须引入本稿之外的签名权威。
```

### 2.4 补丁 D（文档 §5；替换 v3 第 982 行，并在其后插入三行）

`old`（v3 第 982 行）：

```text
| 回执缺键/多键/重复键 | 少一个键、多一个键、同一键出现两次 | `P13=unproven receipt_missing_key:*` / `receipt_unexpected_key:*` / `receipt_key_count:*` | 1 |
```

`new`（五行，依次为替换行与三行新增）：

```text
| 回执缺键/多键 | 少一个键、或多一个键 | `P13=unproven receipt_missing_key:*` / `receipt_unexpected_key:*` | 1 |
| 回执重复键 | 同一键出现两次（含 `\uXXXX` 转义拼写） | 解析器静默取后者，随后 `receipt_not_canonical`（不得依赖解析器报错） | 1 |
| 回执非规范形 | BOM、空白、尾随换行、转义键名、非 `-Compress` 序列化 | `P13=unproven receipt_not_canonical` | 1 |
| 回执非法 UTF-8 | 正文含非法字节（如 `0xFF`） | `P13=unproven receipt_utf8_invalid`（且 `RECEIPT_UTF8_STRICT=False`） | 1 |
| 回执为单元素对象数组 | 正文 `[{"RECEIPT_VERSION":1,...}]` | `P13=unproven receipt_json_not_object` | 1 |
```

### 2.5 补丁 E（文档 §7 P13 行；替换 v3 第 1016 行）

```text
| P13 | 回执为唯一序列化规范形（严格 UTF-8、重编码逐字节相等）、SHA、十键、机器、钉定账号、账号 SID（与实测两源相等）、创建者 SID、会话号、父进程 PID 与启动时刻、提升身份、创建时刻窗口、`PasswordLastSet` 一致性全部成立 | 回执 JSON + 本进程/父进程/账号实测 |
```

### 2.6 补丁 F（文档 §1；在 v3 第 5 行标题下插入一行说明）

```text
本表行号为 **v3 原稿行号**；补丁 A 替换 448–471 行后正文增加 +18 行，下游行号未重编，一律以 §3 后像 pin 为准。
```

### 2.7 补丁 G（文档 §9；替换 v3 第 1032 行的数值句）

`old` 句为"…结果见交付消息；围栏正文 48765 B、纯 ASCII、整份文件 CR 0、无 BOM、单个围栏块。"

```text
…结果见本稿 §3；补丁 A 之后围栏正文 49,688 B、938 行、纯 ASCII、Parser 9,084 tokens / 0 errors；整份文件 CR 0、无 BOM、单个围栏块。
```

### 2.8 补丁 H（文档 §10；在 v3 第 1040 行后插入一条）

```text
- PS 5.1 `ConvertFrom-Json` 对重复键静默取后者（本轮只读核验），故重复键只能由"规范形逐字节相等"拒绝；该判据依赖父端与子端为**同一 PowerShell 5.1 构建**并调用同一 `ConvertTo-Json -Compress -Depth 4`。跨版本或参数不一致时，正常回执会被误判为 `receipt_not_canonical`（fail-closed，不放行）。
```

## 3 后像 pin 与身份

字节定义：正文 = v3 围栏内容行（36–955）以 LF 连接、**末行后不加 LF**、UTF-8 无 BOM、纯 ASCII；补丁 A 插入块与 v3 其余行同法连接。ASCII 与行数均按此定义计。

| 对象 | 字节 | 行数 | Parser（PS 5.1.19041） | SHA-256 |
| --- | --- | --- | --- | --- |
| 补丁 A 插入块（本文 §2.1 围栏内容） | 2,709 | 42 | — | `416893f5184135037294377be29a81bd7c907ce945b78e8186b1a81dd153ffa2` |
| **后像正文（暂存体 `S`）** | 49,688 | 938 | 9,084 tokens / 0 errors | `561b84549dbf3722e2d81bcdf55edc1d16c3e2fd2834a9eb70b2a424f8232b37` |
| 机主父端（§4.3 围栏内容，暂存为 `O`） | 11,409 | 200 | 1,837 tokens / 0 errors | `c4c1466504013434efcfbebef5783cfed7c8b3bd6442d7cdcbc12001296664a3` |

后像正文 = v3 第 1–447 行 + 补丁 A 块 + v3 第 472–1044 行（按全文行号），再按上述字节定义取围栏内容。后像中 `exit` 计数仍为 1（报告与退出码分流不变）。

后像正文与本稿 §2.1 围栏的关系：暂存步骤必须 **逐字节**生成本表第二行的字节串；不得由人重抄、不得经编辑器改写换行。生成后立即核 SHA，并把 `Zone.Identifier` 存在性作为阻断门。

## 4 机主单次执行申请（申请稿）

### 4.1 落点总表

| 代号 | 绝对路径 | 角色 | 由谁产生 | 本稿是否授权 |
| --- | --- | --- | --- | --- |
| `P` | `C:\ProgramData\W18-Owner-20261121` | 容器 | 暂存步骤（原子创建 + 最终 SD） | 否 |
| `S` | `P\w18-readback-v3.ps1` | 暂存读回体 | 暂存步骤，pin = §3 第二行 | 否 |
| `O` | `P\owner-run.ps1` | 机主父端 | 暂存步骤，pin = §3 第三行 | 否 |
| `R` | `P\run` | 运行目录 | 父端，原子创建 | 申请 |
| `T` | `R\creation-receipt.json` | 回执 | 父端，`CreateNew` + 最终 SD | 申请 |
| `C1` | `R\readback-stdout.bin` | 原始 stdout | 父端 | 申请 |
| `C2` | `R\readback-stderr.bin` | 原始 stderr | 父端 | 申请 |
| `C3` | `R\readback-exitcode.txt` | 子进程退出码（十进制文本 + LF） | 父端 | 申请 |

### 4.2 两步必须分开授权

1. **暂存步骤**（本稿不授权）：把后像正文写到 `S`、把 §4.3 正文写到 `O`，两者均 `CreateNew` + 最终 SD，写后核 pin、核无 `Zone.Identifier`。该步骤不需要账号、不需要提升以外的额外权限。
2. **机主父端步骤**（本申请的唯一单次执行）：机主在自己提升的交互式 PowerShell 里 `-File` 启动 `O`；`O` 做预检、建 `R`、建 `w18runner`（一次）、写 `T`、启动 `S` 并捕获、回报并转发退出码。**只允许一次**；任何失败即停，不重试、不清理、不改路径。

### 4.3 机主父端正文

```powershell
# W-18 owner-parent v1: preflight, create w18runner once, write pinned receipt,
# launch the pinned readback body, capture raw stdout/stderr and exit code.
# Windows PowerShell 5.1 x64, elevated interactive session, no transcript.
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2

$PinnedAccount      = 'w18runner'
$StageDir           = 'C:\ProgramData\W18-Owner-20261121'
$BodyPath           = 'C:\ProgramData\W18-Owner-20261121\w18-readback-v3.ps1'
$RunDir             = 'C:\ProgramData\W18-Owner-20261121\run'
$ReceiptPath        = 'C:\ProgramData\W18-Owner-20261121\run\creation-receipt.json'
$OutPath            = 'C:\ProgramData\W18-Owner-20261121\run\readback-stdout.bin'
$ErrPath            = 'C:\ProgramData\W18-Owner-20261121\run\readback-stderr.bin'
$RcPath             = 'C:\ProgramData\W18-Owner-20261121\run\readback-exitcode.txt'
$PsExe              = 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
$ExpectedBodySha256 = '561b84549dbf3722e2d81bcdf55edc1d16c3e2fd2834a9eb70b2a424f8232b37'

function Write-Line {
    param([string]$Text)
    Write-Output $Text
}

function Get-BytesSha256 {
    param([byte[]]$Bytes)
    $sha = [System.Security.Cryptography.SHA256]::Create()
    try { $hash = $sha.ComputeHash($Bytes) } finally { $sha.Dispose() }
    return ([System.BitConverter]::ToString($hash)).Replace('-', '').ToLowerInvariant()
}

function Get-AceSid {
    param([object]$Rule)
    return $Rule.IdentityReference.Translate([System.Security.Principal.SecurityIdentifier]).Value
}

function Test-ProtectedPath {
    param([string]$Path, [int]$ExpectedAceCount, [string[]]$ExpectedSids, [switch]$ForbidUsersWrite)
    $acl = Get-Acl -LiteralPath $Path
    if (-not $acl.AreAccessRulesProtected) { return 'not_protected' }
    $sids = @($acl.Access | ForEach-Object { Get-AceSid $_ })
    if ($sids.Count -ne $ExpectedAceCount) { return ('ace_count:' + [string]$sids.Count) }
    foreach ($s in $ExpectedSids) { if ($sids -notcontains $s) { return ('missing_sid:' + $s) } }
    if ($ForbidUsersWrite) {
        $writeBits = [System.Security.AccessControl.FileSystemRights]'Write, Delete, ChangePermissions, TakeOwnership'
        foreach ($rule in $acl.Access) {
            if ((Get-AceSid $rule) -ne 'S-1-5-32-545') { continue }
            if ($rule.AccessControlType -ne [System.Security.AccessControl.AccessControlType]::Allow) { return 'users_not_allow' }
            if (($rule.FileSystemRights -band $writeBits) -ne 0) { return 'users_has_write' }
        }
    }
    return 'ok'
}

# gate 0: elevation and host facts (read-only)
$identity = [System.Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object System.Security.Principal.WindowsPrincipal($identity)
if (-not $principal.IsInRole([System.Security.Principal.WindowsBuiltInRole]::Administrator)) { Write-Line 'FAIL=not_elevated'; exit 2 }
$selfProcess = Get-Process -Id $PID
Write-Line ('HOST_MACHINE=' + [Environment]::MachineName)
Write-Line ('HOST_SID=' + $identity.User.Value)
Write-Line ('HOST_PID=' + [string]$PID)
Write-Line ('HOST_SESSION=' + [string]$selfProcess.SessionId)
Write-Line ('HOST_START_UTC=' + $selfProcess.StartTime.ToUniversalTime().ToString('o'))

# gate 1: fixed paths must not exist yet
foreach ($p in @($RunDir, $ReceiptPath, $OutPath, $ErrPath, $RcPath)) {
    if (Test-Path -LiteralPath $p) { Write-Line ('FAIL=target_exists:' + $p); exit 6 }
}
if (-not (Test-Path -LiteralPath $StageDir -PathType Container)) { Write-Line 'FAIL=stage_dir_missing'; exit 7 }

# gate 2: staged body identity, zone stream, and container protection
if (-not (Test-Path -LiteralPath $BodyPath -PathType Leaf)) { Write-Line 'FAIL=body_missing'; exit 5 }
$bodyBytes = [System.IO.File]::ReadAllBytes($BodyPath)
$bodySha = Get-BytesSha256 $bodyBytes
Write-Line ('BODY_BYTES=' + [string]$bodyBytes.Length)
Write-Line ('BODY_SHA256=' + $bodySha)
if ($bodySha -ne $ExpectedBodySha256) { Write-Line 'FAIL=body_sha_mismatch'; exit 5 }
if ($null -ne (Get-Item -LiteralPath $BodyPath -Stream Zone.Identifier -ErrorAction SilentlyContinue)) { Write-Line 'FAIL=body_zone_identifier'; exit 5 }
$stageAcl = Test-ProtectedPath -Path $StageDir -ExpectedAceCount 3 -ExpectedSids @('S-1-5-18', 'S-1-5-32-544', 'S-1-5-32-545') -ForbidUsersWrite
if ($stageAcl -ne 'ok') { Write-Line ('FAIL=stage_acl:' + $stageAcl); exit 7 }

# gate 3: account absence, read-only; enumeration failure is not absence
$allUsers = $null
try { $allUsers = @(Get-LocalUser -ErrorAction Stop) }
catch { Write-Line ('FAIL=account_enum_error:' + $_.Exception.GetType().Name); exit 3 }
foreach ($u in $allUsers) {
    if ([string]$u.Name -ieq $PinnedAccount) { Write-Line 'FAIL=account_exists'; exit 4 }
}
Write-Line 'ACCOUNT_CHECK=absent_by_enumeration'

# gate 4: create run directory with final SD at creation
$dirSec = New-Object System.Security.AccessControl.DirectorySecurity
$dirSec.SetAccessRuleProtection($true, $false)
$dirSec.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier('S-1-5-18')), 'FullControl', 'ContainerInherit,ObjectInherit', 'None', 'Allow')))
$dirSec.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier('S-1-5-32-544')), 'FullControl', 'ContainerInherit,ObjectInherit', 'None', 'Allow')))
$dirSec.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier('S-1-5-32-545')), 'ReadAndExecute', 'ContainerInherit,ObjectInherit', 'None', 'Allow')))
try { $null = [System.IO.Directory]::CreateDirectory($RunDir, $dirSec) }
catch { Write-Line ('FAIL=run_dir_create:' + $_.Exception.GetType().Name); exit 7 }
$runAcl = Test-ProtectedPath -Path $RunDir -ExpectedAceCount 3 -ExpectedSids @('S-1-5-18', 'S-1-5-32-544', 'S-1-5-32-545') -ForbidUsersWrite
if ($runAcl -ne 'ok') { Write-Line ('FAIL=run_acl:' + $runAcl); exit 7 }
Write-Line 'RUN_DIR=created'

# gate 5: interactive password (never captured, never logged)
$secure = Read-Host -AsSecureString ('Password for ' + $PinnedAccount)
try { New-LocalUser -Name $PinnedAccount -Password $secure -ErrorAction Stop | Out-Null }
catch { Write-Line ('FAIL=account_create:' + $_.Exception.GetType().Name); exit 8 }
$localUser = Get-LocalUser -Name $PinnedAccount -ErrorAction Stop
$accountSid = $localUser.SID.Value
Write-Line ('ACCOUNT_SID=' + $accountSid)
Write-Line ('ACCOUNT_CREATED_UTC=' + [DateTime]::UtcNow.ToString('o'))

# gate 6: explicit Users membership (standard-user semantics; see section 4.7)
try { Add-LocalGroupMember -SID 'S-1-5-32-545' -Member $PinnedAccount -ErrorAction Stop }
catch { Write-Line ('FAIL=users_group_add:' + $_.Exception.GetType().Name); exit 8 }
Write-Line 'USERS_GROUP_ADD=ok'

# gate 7: receipt, canonical serialization, atomic create with final SD
$receipt = [ordered]@{
    RECEIPT_VERSION           = 1
    MACHINE                   = [Environment]::MachineName
    ACCOUNT                   = $PinnedAccount
    ACCOUNT_SID               = $accountSid
    CREATOR_SID               = $identity.User.Value
    CREATOR_SESSION_ID        = [int]$selfProcess.SessionId
    CREATOR_PROCESS_ID        = [int]$PID
    CREATOR_PROCESS_START_UTC = $selfProcess.StartTime.ToUniversalTime().ToString('o')
    CREATED_UTC               = [DateTime]::UtcNow.ToString('o')
    CREATE_RESULT             = 'created'
}
$receiptJson = ConvertTo-Json -InputObject $receipt -Compress -Depth 4
$receiptBytes = [System.Text.Encoding]::UTF8.GetBytes($receiptJson)
$receiptSha = Get-BytesSha256 $receiptBytes
Write-Line ('RECEIPT_BYTES=' + [string]$receiptBytes.Length)
Write-Line ('RECEIPT_SHA256=' + $receiptSha)
$fileSec = New-Object System.Security.AccessControl.FileSecurity
$fileSec.SetAccessRuleProtection($true, $false)
$fileSec.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier('S-1-5-18')), 'Read', 'Allow')))
$fileSec.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier('S-1-5-32-544')), 'Read', 'Allow')))
$fileStream = $null
try {
    $fileStream = New-Object System.IO.FileStream($ReceiptPath, [System.IO.FileMode]::CreateNew, [System.IO.FileSystemRights]::Write, [System.IO.FileShare]::None, 4096, [System.IO.FileOptions]::None, $fileSec)
    $fileStream.Write($receiptBytes, 0, $receiptBytes.Length)
    $fileStream.Flush($true)
}
catch { Write-Line ('FAIL=receipt_write:' + $_.Exception.GetType().Name); exit 9 }
finally { if ($null -ne $fileStream) { $fileStream.Dispose() } }
$receiptBack = [System.IO.File]::ReadAllBytes($ReceiptPath)
$receiptBackSha = Get-BytesSha256 $receiptBack
if ($receiptBackSha -ne $receiptSha) { Write-Line 'FAIL=receipt_readback_sha'; exit 9 }
(Get-Item -LiteralPath $ReceiptPath).IsReadOnly = $true
$receiptAcl = Test-ProtectedPath -Path $ReceiptPath -ExpectedAceCount 2 -ExpectedSids @('S-1-5-18', 'S-1-5-32-544')
if ($receiptAcl -ne 'ok') { Write-Line ('FAIL=receipt_acl:' + $receiptAcl); exit 9 }
Write-Line 'RECEIPT=written'

# gate 8: launch pinned body, capture raw streams and exit code
$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = $PsExe
$psi.Arguments = '-NoProfile -NonInteractive -File "' + $BodyPath + '" -Account ' + $PinnedAccount + ' -CreationReceipt "' + $ReceiptPath + '" -ExpectedMachine "' + [Environment]::MachineName + '" -ExpectedReceiptSha256 ' + $receiptSha
$psi.UseShellExecute = $false
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
$psi.CreateNoWindow = $true
$proc = New-Object System.Diagnostics.Process
$proc.StartInfo = $psi
$outStream = New-Object System.IO.MemoryStream
$errStream = New-Object System.IO.MemoryStream
$started = $false
try { $started = $proc.Start() } catch { $started = $false }
if (-not $started) { Write-Line 'CAPTURE=not_obtained'; Write-Line 'FAIL=child_start'; exit 30 }
$outTask = $null
$errTask = $null
try {
    $outTask = $proc.StandardOutput.BaseStream.CopyToAsync($outStream)
    $errTask = $proc.StandardError.BaseStream.CopyToAsync($errStream)
    $proc.WaitForExit()
    if ($null -ne $outTask) { $outTask.Wait() }
    if ($null -ne $errTask) { $errTask.Wait() }
    $proc.WaitForExit()
}
catch { Write-Line 'CAPTURE=not_obtained'; Write-Line ('FAIL=stream_read:' + $_.Exception.GetType().Name); exit 20 }
$childExitCode = $proc.ExitCode
$outBytes = $outStream.ToArray()
$errBytes = $errStream.ToArray()
[System.IO.File]::WriteAllBytes($OutPath, $outBytes)
[System.IO.File]::WriteAllBytes($ErrPath, $errBytes)
[System.IO.File]::WriteAllText($RcPath, ([string]$childExitCode + "`n"), (New-Object System.Text.UTF8Encoding($false)))
Write-Line ('STDOUT_BYTES=' + [string]$outBytes.Length)
Write-Line ('STDOUT_SHA256=' + (Get-BytesSha256 $outBytes))
Write-Line ('STDERR_BYTES=' + [string]$errBytes.Length)
Write-Line ('STDERR_SHA256=' + (Get-BytesSha256 $errBytes))
if ($outBytes.Length -eq 0) { Write-Line 'STDOUT=empty' } else { Write-Line 'STDOUT=obtained' }
if ($errBytes.Length -eq 0) { Write-Line 'STDERR=empty' } else { Write-Line 'STDERR=obtained' }
Write-Line ('CHILD_EXIT_CODE=' + [string]$childExitCode)
$proc.Dispose()
if ($childExitCode -eq 0) { exit 0 }
if ($childExitCode -eq 1) { exit 10 }
if ($childExitCode -eq 2) { exit 11 }
exit 12
```

### 4.4 机主操作序列

1. 以"以管理员身份运行"打开 Windows PowerShell（控制台），工作目录任意；确认 `whoami /groups` 中 `S-1-16-12288` 或等价提升标识存在（人工目视，不写盘）。
2. 只读核对 `O`、`S` 的 SHA 与本稿 §3 一致，且两文件均无 `Zone.Identifier` 备用流（`Get-Item -Stream Zone.Identifier` 返回错误即无）。
3. 执行一次：`C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe -NoProfile -File C:\ProgramData\W18-Owner-20261121\owner-run.ps1`。**不加** `-ExecutionPolicy`。
4. 在 `Password for w18runner` 提示处键入口令（不回显、不复制到任何文件）；口令只存在于该会话的安全字符串。
5. 抄录控制台上的 `BODY_SHA256`、`RECEIPT_SHA256`、`STDOUT_*`、`STDERR_*`、`CHILD_EXIT_CODE` 与父端退出码。
6. 停。不重跑、不删 `T`、不改 `R`、不手工修回执。

### 4.5 阻断门与退出码

| 父端 rc | 含义 | 现场 |
| --- | --- | --- |
| 0 | 预检、创建、回执、捕获全部完成，且子进程 rc=0 | 保留 |
| 2 | 非提升身份 | 无写入 |
| 3 | 账号枚举读失败（不是"不存在"） | 无写入 |
| 4 | `w18runner` 已存在（不改、不删） | 无写入 |
| 5 | `S` 缺失 / SHA 不符 / 带 `Zone.Identifier` | 无写入 |
| 6 | `R`/`T`/`C1`–`C3` 任一已存在 | 无写入 |
| 7 | `P` 缺失，或 `P`/`R` 的目录 ACL 校验失败 | 可能已建 `R`，保留 |
| 8 | `New-LocalUser` 失败，或 `Users` 组加入失败 | 若账号已建则保留，不删 |
| 9 | 回执写失败 / 读回 SHA 不符 / 回执 ACL 不符 | 账号已建，保留现场 |
| 10 | 子进程 rc=1（任一 P 门 unproven/mismatch） | 两份流保留 |
| 11 | 子进程 rc=2（前提失败） | 两份流保留 |
| 12 | 子进程其它 rc（崩溃/被杀） | 两份流保留 |
| 20 | 流读取异常（`CAPTURE=not_obtained`） | 可能无流文件 |
| 30 | 子进程启动异常（`CAPTURE=not_obtained`） | 无流文件 |

### 4.6 口令与捕获的分离

- 父端在 `New-LocalUser` 之前**不**设置任何重定向、`Start-Transcript`、`-Verbose`、`Set-PSDebug`；`Read-Host -AsSecureString` 的输入不进入任何流或文件。
- 只有子进程 `S` 的 stdout/stderr 被重定向；父端不把口令、凭据、账户密码写进回执（回执十键不含口令字段，也不含 `usri4_password` 内容）。
- 父端不解析、不回显子进程 stdout 内容，只报字节数、SHA、空/非空；读回报告在 `C2` 中，由后续审查读取。

### 4.7 待裁定：`Users` 组显式加入

- 事实：本机 `Users`（`S-1-5-32-545`）的直接成员只有 `NT AUTHORITY\Authenticated Users`、`NT AUTHORITY\INTERACTIVE` 与两个既有本地账号（本轮只读观测）；`New-LocalUser` 是否把新账号**直接**加入 `Users` 未经实测。
- 若不显式加入，v3 的 P9「组集合恰为 `{S-1-5-32-545}`」在直接成员为空时只能是 `unproven`，单次执行必然不通过。
- 因此 §4.3 的 gate 6 调用 `Add-LocalGroupMember -SID S-1-5-32-545 -Member w18runner`，属"创建标准用户"的最小语义动作；这是本申请中唯一的附加写操作，**需裁定明示批准**。若裁定拒绝，请直接删去该两步并把 P9 的预期改为 `unproven`，本票不应签发。

## 5 加载位置、执行策略与 `Add-Type` 活动

### 5.1 实测（本轮，只读）

| 项 | 值 |
| --- | --- |
| `Get-ExecutionPolicy -List` | `MachinePolicy=Undefined`、`UserPolicy=Undefined`、`Process=Undefined`、`CurrentUser=RemoteSigned`、`LocalMachine=Undefined` |
| `HKLM\...\ZoneMap\ProtocolDefaults` 的 `file` | `0x3` |
| `G:` | 本地固定盘，`DriveType=3`，NTFS，卷标「娱乐」（非网络盘、非 subst） |

### 5.2 为什么 `G:` 不可用、为什么选 `C:\ProgramData`

- 直接证据：2026-11-21 09:13 的一次 `-File` 尝试在 `G:\project\agent-a5-lowil-zone-001\w18-feeder-20261119b.ps1` 上被拒，错误为 `The file ... is not digitally signed. You cannot run this script on the current system.`（`UnauthorizedAccess`）。在 `RemoteSigned` 下这等价于该文件被判为 Internet 区来源；**该路径不得再被当作已验证可加载**。
- 此前只读实测（同一会话早前轮次，用 `CoInternetCreateSecurityManager`/`MapUrlToZone`，未在本轮复测，因本轮不得调用编译器）：`C:\ProgramData\...` 下的 `.ps1` 映射到 zone 0（Local Machine），`G:` 下同类路径映射到 zone 3。据此 `C:\ProgramData\W18-Owner-20261121\*.ps1` 在 `RemoteSigned` 下属于"本机未签名脚本"，可被正常 `-File` 加载。
- 该结论的证据等级是"策略语义 + 早前只读测量"，不是本机对该确切文件的加载实测。若裁定要求先把"加载本身"作为独立证据，应另签一次**只读**加载票（例如加载一个仅打印固定字符串、无参数、无写入的脚本），本稿不把未做的实测写成已做。
- 不采用：`-ExecutionPolicy Bypass`、`Set-ExecutionPolicy`、`Unblock-File`、改 `ZoneMap`、复制到别的盘、把正文塞进 `-Command`/`-EncodedCommand`。

### 5.3 `Add-Type` 的位置与临时活动

- v3 第 328 行 `Add-Type -TypeDefinition $cs -Language CSharp` 由 64 位宿主调用，编译器按 64 位宿主的默认解析预期为 `C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe`（未实测）。
- 编译过程会在**该用户**的 `%TEMP%`（通常 `C:\Users\<owner>\AppData\Local\Temp`）下产生临时 `.cs`/`.rsp`/`.dll` 等文件；具体文件名与是否清理未表征，属工具链行为，不是本稿的写入面，也不得据此声称"零落盘"。
- 类型只加载进当前进程的 AppDomain；`Add-Type` 失败时 v3 记 `LOAD_ERROR_TYPE`/`LOAD_ERROR_MSG` 并 rc 2。若 `%TEMP%` 不可写或 csc 缺失，本票预期停在 rc 2（`PRECONDITION=FAIL:type_load`）。
- 父端 `O` 自身不调用 `Add-Type`。

### 5.4 若找不到合规加载位置

若裁定认为 `C:` 的 zone 0 证据不足，或要求先证加载，则**直接报告该阻断**，不消耗一次账号创建尝试：不建账号、不建目录、不改策略、不试跑。

## 6 静态预期（父端与读回端）

父端：

| 情形 | 预期 |
| --- | --- |
| 正常 | `BODY_SHA256` 等于 §3；`RECEIPT_*` 三项存在；`STDOUT_BYTES=0`+`STDOUT=empty`；`STDERR=obtained`；`CHILD_EXIT_CODE=0`；父端 rc 0 |
| 暂存体被改一个字节 | 父端 `FAIL=body_sha_mismatch`、rc 5，未建目录、未建账号 |
| `S` 带 `Zone.Identifier` | `FAIL=body_zone_identifier`、rc 5 |
| 账号已存在 | `FAIL=account_exists`、rc 4，不改账号 |
| `Get-LocalUser` 抛错 | `FAIL=account_enum_error:*`、rc 3（不当作"不存在"） |
| 非提升 | `FAIL=not_elevated`、rc 2 |
| 回执写后被改 | 读回 SHA 不等，`FAIL=receipt_readback_sha`、rc 9 |

读回端（补丁 A 之后，仅列与回执格式相关者）：

| 情形 | 预期 |
| --- | --- |
| 父端规范回执 | `RECEIPT_CANONICAL=True`，继续后续 P13 判定 |
| 重复键（含 `\uXXXX`） | `receipt_not_canonical`；`P13=unproven`；rc 1 |
| BOM / 空白 / 尾随换行 / 转义键名 | `receipt_not_canonical`；`P13=unproven`；rc 1 |
| 非法 UTF-8 | `receipt_utf8_invalid`、`RECEIPT_UTF8_STRICT=False`；rc 1 |
| `null` / `[]` / `[{...}]` | `receipt_json_null` / `receipt_json_not_object`；rc 1 |

均为按控制流推导的静态预期，未执行。

## 7 未证与未授权

- 未创建账号、未建目录、未写 PS1、未编译、未加载类型、未运行读回、未改策略/ACL/ZoneMap。
- 后像正文与父端正文的 Parser 结果只是语法可解析；不证明 `Add-Type` 可编译、不证明 ABI 与目标机相符、不证明任一门可达、不证明 rc 0/1/2 三路径。
- `Directory.CreateDirectory(String, DirectorySecurity)`、`FileStream(..., FileSystemRights, FileShare, Int32, FileOptions, FileSecurity)` 两个重载已在本机只读反射确认存在；但"创建瞬间即带最终 SD、继承被切断"的**行为**未在本机实测，按 fail-closed 处理（`AreAccessRulesProtected` 或 ACE 集合不符即停）。
- `New-LocalUser` 是否把账号直接加入 `Users` 未实测；§4.7 已把显式加入列为待裁定动作。`PasswordLastSet` 与 `CREATED_UTC` 的秒级差、`Add-LocalGroupMember` 造成的组集合变化对 P9/P13 的影响均未实测。
- `C:` 的 zone 0 判定来自早前只读测量，本轮未复测；G: 的拒绝有直接错误证据。
- 未签发：账号创建、阶段 0/1（编译）、部署、探针、W 执行、清理、日志/策略变更、恢复 goal。四书主线验收不变。
