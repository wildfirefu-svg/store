# 2026-11-21 · W-18 机主账号创建申请 r2

**对 ADJ-20261121-007 的窄修。** 本文只修正该裁定点出的三项签票阻断、删除加组动作、补父子合同逐字段对照，并重算全部正文身份。不改 v3 的 P 门构造，不新增写面。

| 件 | 位置 | 字节 | 行 | SHA-256 |
|---|---|---|---|---|
| 本文 | `docs/superpowers/specs/2026-11-20-w18-probe-request/v7/2026-11-21-w18-owner-account-review-r2.md` | 见交付消息 | 见交付消息 | 见交付消息（自指不写入正文） |
| v1 申请稿（保留，不再作为正文） | 同目录 `2026-11-21-w18-owner-account-review.md` | 38,135 | 511 | `e87fdbadf4480866a803d704fae2b40e75f007ec50ef4cefc41823ccadd4a30b` |
| v3 载件（保留，父端钉定对象） | 同目录 `2026-11-21-w18-readback-v3-review.md` | 64,223 | 1,044 | `fc419bdaa25f07e6046ba4adf962f962a998808362d4fe2528cef9c83b55bec6` |
| 子端回执解析补丁 A' | 本文 §2.2 围栏 | 4,068 | 58 | `502f46b806e7aef5997d01b3879ce3d87f9e0a9a2219632a488f3491c559349b` |
| 子端后像正文（父端 `-ExpectedBodySha256` 的对象） | 本文 §2.3 算式 | 51,047 | 954 | `b52b0d038c447b3970238d912fb86acb83dfc5a3afbf70f9d333fb4f11883b0d` |
| 父端 v2 正文 | 本文 §3.2 围栏 | 22,697 | 354 | `944ee35ed1ee7c461d7c171a78769c9d969c5f1e0e3695c795c3c80fdf115e9f` |

副件（保留不动）：`2026-11-21-w18-runner-account-ticket-v2.md` 15,582 B / `de5ff84918064f0ffa69272aab780d261e595baba69372394fac725818b2fd8f`；`MANIFEST.txt` 2,056 B / `17e807595f458e5f1c2260ab7fc66f8245b8b16b44654cdfb70dafc3fccc4ee4`（本文不更新）。

---

## §0 边界

1. **本文未运行任何东西。** 未加载类型、未建账号、未建目录、未改 ACL 或执行策略、未暂存、未编译、未部署、未跑探针、未运行 W、未恢复 goal。文中一切"预期""应"都是静态推演，不得登记为实测。
2. 只允许的下一步动作见 §6；在裁定签发之前，机主无需操作、无需提供口令。
3. 保留全部原件：v1 申请稿、v3 载件、ticket v2、MANIFEST 均未改变；本文不覆盖、不改名、不删除。
4. 账号名固定为 `w18runner`；本文不引入任何组写入（`Add-LocalGroupMember` 已从全部正文删除）。
5. 目标机器固定为本机；`MACHINE` 取 `[Environment]::MachineName`，不截短、不改写。

---

## §1 对 ADJ-20261121-007 三项阻断的修正

### 1.1 阻断 1：父子回执字段契约不一致

**缺陷**：v1 父端写 `CREATE_RESULT='created'`（v1:337），v3 子端要求 `created_once`（v3:519–520，`-cne` 大小写敏感）。创建成功、回执字节一致，P13 仍判未证。

**修正**：
- 唯一合法值 `created_once`。父端在 `New-LocalUser` 返回、且 `Get-LocalUser` 与 `Win32_UserAccount` 两来源 SID 一致之后才写该值（本文 §3.2 第 280 行）。
- 子端判据不动（保留 `-cne 'created_once'`），父端向子端对齐，而不是放宽子端。
- 键名比较全部改为**区分大小写**：子端 schema 门用 `-cnotcontains` / `-cne`（§2.2），父端序列化用固定十键 `[ordered]@{}`。v1:80 的 `-notcontains`（不区分大小写）已废弃。
- 键清单不再靠"重编码收到的对象"来间接检查，而是独立构造：`$allowed` 十键常量 + 逐位名称/顺序/类型断言（`receipt_key_count`、`receipt_unexpected_key`、`receipt_missing_key`、`receipt_key_order`、`receipt_type:*`），与 §2.2 的规范形逐字节门互为独立两道。
- 静态对照（合法/错拼写/错序/错类型）见 §5，全部标注为推演。

### 1.2 阻断 2：类型错误、失败时点与权限模型

**缺陷**：v1:350 引用 `System.IO.FileSystemRights`（不存在）；错误发生在 `New-LocalUser` **之后**，可能留下"账号已建、回执未成"现场；v1:359 在只授 Read 的最终 DACL 下又请求写属性（`IsReadOnly=$true`），与最终只读权限自相矛盾。

**修正**：
- 全文只允许 `System.Security.AccessControl.FileSystemRights`（枚举）、`.FileSecurity`、`.DirectorySecurity`、`.FileSystemAccessRule`、`.AccessControlType`、`.InheritanceFlags`、`.PropagationFlags`。父端 gate 1（第 109–140 行）在**任何写操作之前**逐个 `'X' -as [type]` 解析、`[Enum]::IsDefined` 检查成员、反射检查 `FileStream(String,FileMode,FileSystemRights,FileShare,Int32,FileOptions,FileSecurity)` 七参构造与 `Directory.CreateDirectory(String,DirectorySecurity)` 二参重载；任一缺失 `exit 19`，此时尚未建目录、尚未建账号。
- 删除 `IsReadOnly` / `Set-ItemProperty` 全部写法。不可写证据改为**同一权限模型下的负测试**：回执以最终 DACL 排他创建、句柄关闭后，用父端自己的令牌 `[System.IO.File]::Open($ReceiptPath, Open, Write, None)`，必须抛 `UnauthorizedAccessException`，否则 `FAIL=receipt_still_writable` 且 `STATE=account_created_receipt_unverified`（第 291–298 行）。
- 顺序固定为：类型门(1) → 宿主解释器(2) → 字面形状与正文身份(3) → 容器 ACL(4) → 目标不存在/账号双源缺席(5) → 口令(6) → 目录排他声明(7) → 建账号(8) → 回执(9) → 启动子端(10)。"账号已建、回执未成"因此**只可能**落在 8 与 9 之间；该路径不重试、不清理，父端打印 `STATE=account_created_no_receipt` 并返回 8/9，交由裁定处置。
- 回执创建前不再有任何账号写入；口令在 gate 6 读取，空口令 `exit 13`，发生在 gate 7 之前。

### 1.3 阻断 3：排他创建与捕获覆盖

**缺陷**：v1:306 先 `Test-Path` 再 `Directory.CreateDirectory`（后者对已存在目录返回成功），不能证明本次独占；v1:393–395 三份捕获写入可覆盖已存在文件。

**修正**：每个承诺排他的对象，其**创建操作自身**必须拒绝已存在。
- 目录：`CreateDirectory($StageDir + '\.claim-' + GUID, $dirSec)`（唯一名，存在即 `exit 7`）→ 校验 owner/受保护 DACL/逐条 ACE → 空目录校验 → 写 `run-claim.json`（`CreateNew`）→ `[System.IO.Directory]::Move($stagingDir, $RunDir)`；目标已存在时 `Move` 抛 `IOException` → `exit 21`，此时**未建账号**。Move 成功后再校验 `run` 的 owner/DACL 与"内容恰为 claim 一项"（第 217–254 行）。
- 回执与三份捕获：全部 `FileMode::CreateNew` + `FileShare::None` + 最终 `FileSecurity`（第 84–93 行 `Write-ExclusiveFile`）；已存在即对应失败码，不会覆盖、不会追加。
- 捕获失败：保留已取得的流，不在旧文件上补证、不删除；父端分别打印 `STDOUT_BYTES/STDOUT_SHA256/STDERR_BYTES/STDERR_SHA256`、`STDOUT=obtained|empty`、`STDERR=obtained|empty`，`CAPTURE=not_obtained` 只在流读取失败或子进程未启动时出现（`exit 20/30`）；捕获文件写入失败 `exit 22`。
- **区分加载器失败与读回体真实报告**：父端看得到子进程退出码与两条原始流；子进程若因策略/加载失败而根本没跑起来，stdout/stderr 为空、`CHILD_EXIT_CODE` 是加载器码，父端 `CAPTURE=not_obtained` 或按码映射返回 12，绝不把"空报告"当成"子端通过"。
- 所有者与 ACE 逐条校验：`Test-AclExact` 检查 `AreAccessRulesProtected`、owner 译为 SID、ACE 总数、逐条 SID/AccessControlType/Rights/InheritanceFlags/PropagationFlags/非继承；不以 ACE 条数代替逐条比对（第 46–71 行）。
- 回执 ACL：`S-1-5-18` FullControl、`S-1-5-32-544` **仅 Read**，无继承，owner 544；目录 ACL：SYSTEM/544 FullControl、545 ReadAndExecute（ContainerInherit+ObjectInherit）；证据文件：SYSTEM/544 FullControl、545 Read。三套常量见 §3.2 第 146–159 行。

### 1.4 删除加组与 P9 判定

`Add-LocalGroupMember` 从全部正文删除；父端不设置、不修改任何组。

P9 判定按裁定执行：
- 新 SID 的**直接组集合**由两来源独立获取（`Get-LocalGroupMember`（以组对象为参）与 `Win32_GroupUser`）。两来源都完整且一致 → 按**实际集合**判定（含 `S-1-5-32-545` 且不含 `S-1-5-32-544` 才 pass；缺 Users 或含 Administrators 即 fail，并打印实际 SID 集合）。
- 任一来源失败、成员无 SID、或计数不一致 → `GROUPS_ENUM_COMPLETE=False`，P9 记 `unproven`。**不预填 unproven**：证据完整时不借此回避结论；证据不足时才记未证。
- 父端不因 P9 可能失败而补组。若业务确需强制设组，须另提有明确目标 SID 与前后状态的授权。

---

## §2 子端补丁 A'（替换 v3 448–471 行）

### 2.1 为什么区间止于 471

v3 原文 448–471 的结构是：`try` 替换解码（448–451）→ `if IsNullOrWhiteSpace`（452）→ `else {`（453）→ `ConvertFrom-Json`（455）→ 根类型检查（459）→ `}` 闭合 432 行的 `if ($null -ne $receiptBytes)`（461）→ `$allowed` 十键（463）→ `if ($null -ne $receiptObj ...) {`（464）→ 未知键检查（466）→ `foreach ($a in $allowed)`（467）→ 正则计数（469–470）→ `}`（471，**只闭合 467 的 foreach**）。

464 的 `if` 直到 **533 行** 才闭合，473–532 的十键取值链全在其内。因此：补丁必须以 `}` 结束 432 行的外层 `if`（原文 461），必须**不**闭合 464 的 `if`，否则后像多一个 `}`。本补丁净花括号为 0（相对被替换区间），并由 §2.3 的后像整体解析验证。

### 2.2 补丁正文（PS 1，58 行 / 4,068 B）

说明：本片段单独交给 Parser 会报"未闭合"，这是**预期**，因为它承接 464 的块；正确的静态证据是 §2.3 后像的整体解析结果。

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
    $schemaOk = $false
    if ($null -ne $receiptObj -and $receiptObj -is [System.Management.Automation.PSCustomObject]) {
        $names = @($receiptObj.PSObject.Properties | ForEach-Object { [string]$_.Name })
        if ($names.Count -ne $allowed.Count) { [void]$script:P13['unproven'].Add('receipt_key_count:' + [string]$names.Count) }
        foreach ($n in $names) { if ($allowed -cnotcontains $n) { [void]$script:P13['unproven'].Add('receipt_unexpected_key:' + $n) } }
        foreach ($a in $allowed) { if ($names -cnotcontains $a) { [void]$script:P13['unproven'].Add('receipt_missing_key:' + $a) } }
        $schemaOk = $true
        for ($ni = 0; $ni -lt $allowed.Count; $ni++) {
            if ($ni -ge $names.Count) { $schemaOk = $false; break }
            if ($names[$ni] -cne $allowed[$ni]) { $schemaOk = $false; [void]$script:P13['unproven'].Add('receipt_key_order:' + [string]$ni) }
        }
        $vVersionTyped = Get-ReceiptValue $receiptObj 'RECEIPT_VERSION'
        if (-not ($vVersionTyped -is [int] -or $vVersionTyped -is [long])) { $schemaOk = $false; [void]$script:P13['unproven'].Add('receipt_type:RECEIPT_VERSION') }
        foreach ($sk in @('MACHINE', 'ACCOUNT', 'ACCOUNT_SID', 'CREATOR_SID', 'CREATOR_PROCESS_START_UTC', 'CREATED_UTC', 'CREATE_RESULT')) {
            $sv = Get-ReceiptValue $receiptObj $sk
            if ($sv -isnot [string] -or [string]::IsNullOrEmpty([string]$sv)) { $schemaOk = $false; [void]$script:P13['unproven'].Add('receipt_type:' + $sk) }
        }
        foreach ($ik in @('CREATOR_SESSION_ID', 'CREATOR_PROCESS_ID')) {
            $iv = Get-ReceiptValue $receiptObj $ik
            if (-not ($iv -is [int] -or $iv -is [long])) { $schemaOk = $false; [void]$script:P13['unproven'].Add('receipt_type:' + $ik) }
        }
        Add-Line 'RECEIPT_SCHEMA' ([string]$schemaOk)
```

要点：
- 严格解码：`New-Object System.Text.UTF8Encoding($false, $true)`，非法字节抛异常 → `receipt_utf8_invalid`，不再用替换解码。
- 解析后根必须是 `PSCustomObject`；`null` 与数组分别记 `receipt_json_null` / `receipt_json_not_object`。
- 规范形门：`ConvertTo-Json -InputObject $receiptObj -Compress -Depth 4` 重编码，与原字节**逐字节**比较（长度不同即失败），结果 `RECEIPT_CANONICAL=true|false`；不等记 `receipt_not_canonical`。这是拒绝重复键（含 `"\u0041"` 转义同名键）的唯一可靠机制——`ConvertFrom-Json` 会静默折叠为后者，只有字节不等能暴露。
- schema 门：独立常量十键、`-cnotcontains` 区分大小写、缺键/多键/计数/逐位顺序/类型分别记名；输出 `RECEIPT_SCHEMA=true|false`。
- 不触碰口令字段、不调用原生代码、不新增写面。

### 2.3 后像身份与解析回执

拼接式：v3 文首 1–447 行 + 补丁 A' + v3 472–末尾 → 后像 1,079 行；取其中子端正文（后像第 36–989 行），以 LF 连接、末行不加 TF（即不补尾换行）→

- 954 行 / 51,047 B / `b52b0d038c447b3970238d912fb86acb83dfc5a3afbf70f9d333fb4f11883b0d`
- Windows PowerShell 5.1 Parser：**9,373 tokens / 0 errors**
- CR 0、非 ASCII 0、无 BOM；围栏内 `exit` 仍只有末行一处（`exit $rcInt`）

（补丁本身 58 行 / 4,068 B / `502f46b806e7aef5997d01b3879ce3d87f9e0a9a2219632a488f3491c559349b`。片段单独交给 Parser 必然报未闭合——它从块中间开始、又在块中间结束——故片段解析不作证据；证据是上段后像的 9,373 / 0。）

---

## §3 父端正文 v2

### 3.1 门序与职责

| 门 | 行 | 作用 | 失败码 |
|---|---|---|---|
| 0 | 95–105 | 提升检查、宿主事实（MACHINE/SID/PID/SESSION/START_UTC） | 2 |
| 1 | 107–140 | 类型/枚举成员/构造与重载/命令预检，零写入 | 19 |
| 2 | 161–167 | `powershell.exe` 455,680 B 与钉定 SHA | 5 |
| 3 | 169–192 | 字面路径形状、正文 SHA、自身/正文 `Zone.Identifier` | 5/6 |
| 4 | 194–197 | 容器目录存在且 owner/DACL 逐条相符 | 7 |
| 5 | 199–210 | 六目标不存在；账号双源缺席（查询失败≠不存在） | 6/3/4 |
| 6 | 212–215 | 交互口令（SecureString，不入日志/回执），空则停 | 13 |
| 7 | 217–254 | 目录原子排他声明（GUID 暂存 → claim → Move） | 7/21 |
| 8 | 256–267 | `New-LocalUser` 一次 + 双源 SID 一致 | 8 |
| 9 | 269–299 | 规范形回执 CreateNew + 最终 DACL + 读回 + 写拒绝负测试 | 9 |
| 10 | 301–352 | 启动钉定子端，原始双流 + 独立退出码，CreateNew 落盘 | 20/22/30/31/12 |

父端只打印事实行；不写 transcript、不重试、不清理、不改策略、不改组、不改文件属性。

### 3.2 正文（PS 1，354 行 / 22,697 B）

```powershell
# W-18 owner-parent v2. Windows PowerShell 5.1 x64, elevated interactive session.
# Read-only preflight, one atomic claim of the run directory, one creation of
# w18runner, one canonical receipt written with its final DACL at creation, one
# launch of the pinned readback body with raw stream capture.
# No group membership change, no file-attribute write, no transcript, no retry.
[CmdletBinding()]
param()

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version 2

$PinnedAccount = 'w18runner'
$StageDir      = 'C:\ProgramData\W18-Owner-20261121'
$BodyPath      = 'C:\ProgramData\W18-Owner-20261121\w18-readback-v3.ps1'
$RunDir        = 'C:\ProgramData\W18-Owner-20261121\run'
$ClaimPath     = 'C:\ProgramData\W18-Owner-20261121\run\run-claim.json'
$ReceiptPath   = 'C:\ProgramData\W18-Owner-20261121\run\creation-receipt.json'
$OutPath       = 'C:\ProgramData\W18-Owner-20261121\run\readback-stdout.bin'
$ErrPath       = 'C:\ProgramData\W18-Owner-20261121\run\readback-stderr.bin'
$RcPath        = 'C:\ProgramData\W18-Owner-20261121\run\readback-exitcode.txt'
$PsExe         = 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'

$ExpectedBodySha256  = 'b52b0d038c447b3970238d912fb86acb83dfc5a3afbf70f9d333fb4f11883b0d'
$ExpectedPsExeBytes  = 455680
$ExpectedPsExeSha256 = '9785001b0dcf755eddb8af294a373c0b87b2498660f724e76c4d53f9c217c7a3'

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
    $sidText = $null
    try { $sidText = $Rule.IdentityReference.Translate([System.Security.Principal.SecurityIdentifier]).Value } catch { $sidText = $null }
    return $sidText
}

function Test-AclExact {
    param([string]$Path, [string]$ExpectedOwner, [object[]]$ExpectedAces)
    $acl = $null
    try { $acl = Get-Acl -LiteralPath $Path -ErrorAction Stop } catch { return 'acl_unreadable' }
    if (-not $acl.AreAccessRulesProtected) { return 'not_protected' }
    $ownerSid = $null
    try { $ownerSid = (New-Object System.Security.Principal.NTAccount($acl.Owner)).Translate([System.Security.Principal.SecurityIdentifier]).Value } catch { $ownerSid = $null }
    if ($null -eq $ownerSid) { return 'owner_unreadable' }
    if ($ownerSid -cne $ExpectedOwner) { return ('owner:' + $ownerSid) }
    $rules = @($acl.Access)
    if ($rules.Count -ne $ExpectedAces.Count) { return ('ace_count:' + [string]$rules.Count) }
    foreach ($exp in $ExpectedAces) {
        $hit = $false
        foreach ($rule in $rules) {
            if ($rule.IsInherited) { continue }
            if ((Get-AceSid $rule) -cne $exp.Sid) { continue }
            if ([string]$rule.AccessControlType -ne 'Allow') { continue }
            if ([int64]$rule.FileSystemRights -ne [int64]$exp.Rights) { continue }
            if ([int64]$rule.InheritanceFlags -ne [int64]$exp.Inheritance) { continue }
            if ([int64]$rule.PropagationFlags -ne [int64]$exp.Propagation) { continue }
            $hit = $true
        }
        if (-not $hit) { return ('ace_missing:' + $exp.Sid) }
    }
    return 'ok'
}

function New-FileSec {
    param([object[]]$Aces)
    $sec = New-Object System.Security.AccessControl.FileSecurity
    $sec.SetAccessRuleProtection($true, $false)
    $sec.SetOwner((New-Object System.Security.Principal.SecurityIdentifier('S-1-5-32-544')))
    foreach ($a in $Aces) {
        $sec.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier($a.Sid)), $a.Rights, $a.Inheritance, $a.Propagation, [System.Security.AccessControl.AccessControlType]::Allow)))
    }
    return $sec
}

function Write-ExclusiveFile {
    param([string]$Path, [byte[]]$Bytes, [object]$FileSec)
    $stream = $null
    try {
        $stream = New-Object System.IO.FileStream($Path, [System.IO.FileMode]::CreateNew, [System.Security.AccessControl.FileSystemRights]::Write, [System.IO.FileShare]::None, 4096, [System.IO.FileOptions]::None, $FileSec)
        if ($Bytes.Length -gt 0) { $stream.Write($Bytes, 0, $Bytes.Length) }
        $stream.Flush($true)
    } finally { if ($null -ne $stream) { $stream.Dispose() } }
    return (Get-BytesSha256 ([System.IO.File]::ReadAllBytes($Path)))
}

# gate 0: elevation and host facts (read-only)
$identity = [System.Security.Principal.WindowsIdentity]::GetCurrent()
$principal = New-Object System.Security.Principal.WindowsPrincipal($identity)
if (-not $principal.IsInRole([System.Security.Principal.WindowsBuiltInRole]::Administrator)) { Write-Line 'FAIL=not_elevated'; exit 2 }
$selfProcess = Get-Process -Id $PID
$hostMachine = [Environment]::MachineName
Write-Line ('HOST_MACHINE=' + $hostMachine)
Write-Line ('HOST_SID=' + $identity.User.Value)
Write-Line ('HOST_PID=' + [string]$PID)
Write-Line ('HOST_SESSION=' + [string]$selfProcess.SessionId)
Write-Line ('HOST_START_UTC=' + $selfProcess.StartTime.ToUniversalTime().ToString('o'))

# gate 1: type, enum member, overload and command preflight (no writes)
$preflightOk = $true
foreach ($tn in @('System.IO.FileStream', 'System.IO.FileMode', 'System.IO.FileShare', 'System.IO.FileOptions', 'System.IO.File', 'System.IO.Directory', 'System.IO.MemoryStream', 'System.IO.Path', 'System.Security.AccessControl.FileSystemRights', 'System.Security.AccessControl.FileSecurity', 'System.Security.AccessControl.DirectorySecurity', 'System.Security.AccessControl.FileSystemAccessRule', 'System.Security.AccessControl.AccessControlType', 'System.Security.AccessControl.InheritanceFlags', 'System.Security.AccessControl.PropagationFlags', 'System.Security.Principal.SecurityIdentifier', 'System.Security.Principal.NTAccount', 'System.Security.Principal.WindowsIdentity', 'System.Security.Principal.WindowsPrincipal', 'System.Security.Principal.WindowsBuiltInRole', 'System.Security.Cryptography.SHA256', 'System.Text.Encoding', 'System.Text.UTF8Encoding', 'System.Diagnostics.Process', 'System.Diagnostics.ProcessStartInfo', 'System.BitConverter', 'System.Enum', 'System.Guid')) {
    $resolved = $null
    try { $resolved = $tn -as [type] } catch { $resolved = $null }
    if ($null -eq $resolved) { Write-Line ('FAIL=type_missing:' + $tn); $preflightOk = $false }
}
foreach ($cn in @('Get-LocalUser', 'New-LocalUser', 'Get-CimInstance', 'Get-Acl', 'Read-Host')) {
    $cmd = $null
    try { $cmd = Get-Command -Name $cn -ErrorAction Stop } catch { $cmd = $null }
    if ($null -eq $cmd) { Write-Line ('FAIL=command_missing:' + $cn); $preflightOk = $false }
}
if (-not $preflightOk) { exit 19 }
$fsrType = 'System.Security.AccessControl.FileSystemRights' -as [type]
foreach ($mn in @('Read', 'Write', 'ReadWrite', 'FullControl', 'ReadAndExecute', 'Delete', 'ChangePermissions', 'TakeOwnership')) {
    if (-not [System.Enum]::IsDefined($fsrType, $mn)) { Write-Line ('FAIL=enum_member_missing:' + $mn); $preflightOk = $false }
}
$fileSecType = 'System.Security.AccessControl.FileSecurity' -as [type]
$dirSecType = 'System.Security.AccessControl.DirectorySecurity' -as [type]
$fileCtorOk = $false
foreach ($ctor in [System.IO.FileStream].GetConstructors()) {
    $cp = $ctor.GetParameters()
    if ($cp.Length -eq 7 -and $cp[1].ParameterType -eq [System.IO.FileMode] -and $cp[2].ParameterType -eq $fsrType -and $cp[3].ParameterType -eq [System.IO.FileShare] -and $cp[5].ParameterType -eq [System.IO.FileOptions] -and $cp[6].ParameterType -eq $fileSecType) { $fileCtorOk = $true }
}
if (-not $fileCtorOk) { Write-Line 'FAIL=file_stream_ctor_missing'; $preflightOk = $false }
$dirOverloadOk = $false
foreach ($m in [System.IO.Directory].GetMethods()) {
    if ($m.Name -cne 'CreateDirectory') { continue }
    $mp = $m.GetParameters()
    if ($mp.Length -eq 2 -and $mp[1].ParameterType -eq $dirSecType) { $dirOverloadOk = $true }
}
if (-not $dirOverloadOk) { Write-Line 'FAIL=create_directory_overload_missing'; $preflightOk = $false }
if (-not $preflightOk) { exit 19 }
Write-Line 'TYPE_PREFLIGHT=ok'

$noneInherit = [System.Security.AccessControl.InheritanceFlags]::None
$noneProp = [System.Security.AccessControl.PropagationFlags]::None
$dirInherit = [System.Security.AccessControl.InheritanceFlags]'ContainerInherit, ObjectInherit'
$allowType = [System.Security.AccessControl.AccessControlType]::Allow
$DirAces = @(
    @{ Sid = 'S-1-5-18'; Rights = [System.Security.AccessControl.FileSystemRights]::FullControl; Inheritance = $dirInherit; Propagation = $noneProp },
    @{ Sid = 'S-1-5-32-544'; Rights = [System.Security.AccessControl.FileSystemRights]::FullControl; Inheritance = $dirInherit; Propagation = $noneProp },
    @{ Sid = 'S-1-5-32-545'; Rights = [System.Security.AccessControl.FileSystemRights]::ReadAndExecute; Inheritance = $dirInherit; Propagation = $noneProp }
)
$ReceiptAces = @(
    @{ Sid = 'S-1-5-18'; Rights = [System.Security.AccessControl.FileSystemRights]::FullControl; Inheritance = $noneInherit; Propagation = $noneProp },
    @{ Sid = 'S-1-5-32-544'; Rights = [System.Security.AccessControl.FileSystemRights]::Read; Inheritance = $noneInherit; Propagation = $noneProp }
)
$EvidenceAces = @(
    @{ Sid = 'S-1-5-18'; Rights = [System.Security.AccessControl.FileSystemRights]::FullControl; Inheritance = $noneInherit; Propagation = $noneProp },
    @{ Sid = 'S-1-5-32-544'; Rights = [System.Security.AccessControl.FileSystemRights]::FullControl; Inheritance = $noneInherit; Propagation = $noneProp },
    @{ Sid = 'S-1-5-32-545'; Rights = [System.Security.AccessControl.FileSystemRights]::Read; Inheritance = $noneInherit; Propagation = $noneProp }
)

# gate 2: host interpreter identity (read-only)
if (-not (Test-Path -LiteralPath $PsExe -PathType Leaf)) { Write-Line 'FAIL=ps_exe_missing'; exit 5 }
$psBytes = [System.IO.File]::ReadAllBytes($PsExe)
if ($psBytes.Length -ne $ExpectedPsExeBytes) { Write-Line 'FAIL=ps_exe_bytes'; exit 5 }
$psSha = Get-BytesSha256 $psBytes
if ($psSha -ne $ExpectedPsExeSha256) { Write-Line 'FAIL=ps_exe_sha'; exit 5 }
Write-Line ('PS_EXE_SHA256=' + $psSha)

# gate 3: literal shapes, staged body identity, zone streams
$selfPath = $MyInvocation.MyCommand.Path
if ([string]::IsNullOrEmpty($selfPath)) { Write-Line 'FAIL=self_path_unknown'; exit 5 }
Write-Line ('SELF_SHA256=' + (Get-BytesSha256 ([System.IO.File]::ReadAllBytes($selfPath))))
$shapeOk = $true
if ([System.IO.Path]::GetDirectoryName($BodyPath) -cne $StageDir) { $shapeOk = $false }
if ([System.IO.Path]::GetDirectoryName($RunDir) -cne $StageDir) { $shapeOk = $false }
if ([System.IO.Path]::GetFileName($BodyPath) -cne 'w18-readback-v3.ps1') { $shapeOk = $false }
foreach ($cp in @($ClaimPath, $ReceiptPath, $OutPath, $ErrPath, $RcPath)) {
    if ([System.IO.Path]::GetDirectoryName($cp) -cne $RunDir) { $shapeOk = $false }
}
if (-not $shapeOk) { Write-Line 'FAIL=literal_shape'; exit 6 }
if (-not (Test-Path -LiteralPath $BodyPath -PathType Leaf)) { Write-Line 'FAIL=body_missing'; exit 5 }
$bodyBytes = [System.IO.File]::ReadAllBytes($BodyPath)
Write-Line ('BODY_BYTES=' + [string]$bodyBytes.Length)
$bodySha = Get-BytesSha256 $bodyBytes
Write-Line ('BODY_SHA256=' + $bodySha)
if ($bodySha -ne $ExpectedBodySha256) { Write-Line 'FAIL=body_sha_mismatch'; exit 5 }
$zoneHit = $null
try { $zoneHit = Get-Item -LiteralPath $BodyPath -Stream Zone.Identifier -ErrorAction Stop } catch { $zoneHit = $null }
if ($null -ne $zoneHit) { Write-Line 'FAIL=body_zone_identifier'; exit 5 }
$selfZone = $null
try { $selfZone = Get-Item -LiteralPath $selfPath -Stream Zone.Identifier -ErrorAction Stop } catch { $selfZone = $null }
if ($null -ne $selfZone) { Write-Line 'FAIL=self_zone_identifier'; exit 5 }

# gate 4: staging container exists with exactly the reviewed DACL and owner
if (-not (Test-Path -LiteralPath $StageDir -PathType Container)) { Write-Line 'FAIL=stage_dir_missing'; exit 7 }
$stageAcl = Test-AclExact -Path $StageDir -ExpectedOwner 'S-1-5-32-544' -ExpectedAces $DirAces
if ($stageAcl -ne 'ok') { Write-Line ('FAIL=stage_acl:' + $stageAcl); exit 7 }

# gate 5: targets absent, account absent by two independent sources
foreach ($tp in @($RunDir, $ClaimPath, $ReceiptPath, $OutPath, $ErrPath, $RcPath)) {
    if (Test-Path -LiteralPath $tp) { Write-Line ('FAIL=target_exists:' + $tp); exit 6 }
}
$luList = $null
try { $luList = @(Get-LocalUser -ErrorAction Stop) } catch { Write-Line ('FAIL=account_enum_error:' + $_.Exception.GetType().Name); exit 3 }
foreach ($u in $luList) { if ([string]$u.Name -ieq $PinnedAccount) { Write-Line 'FAIL=account_exists_localuser'; exit 4 } }
$cimFilter = "LocalAccount=True AND Name='" + $PinnedAccount + "'"
$cimList = $null
try { $cimList = @(Get-CimInstance -ClassName Win32_UserAccount -Filter $cimFilter -ErrorAction Stop) } catch { Write-Line ('FAIL=account_cim_error:' + $_.Exception.GetType().Name); exit 3 }
if ($cimList.Count -ne 0) { Write-Line 'FAIL=account_exists_cim'; exit 4 }
Write-Line 'ACCOUNT_CHECK=absent_by_two_sources'

# gate 6: interactive password (never captured, never logged, not in receipt)
$secure = Read-Host -AsSecureString ('Password for ' + $PinnedAccount)
if ($secure.Length -eq 0) { Write-Line 'FAIL=password_empty'; exit 13 }
Write-Line 'PASSWORD_INPUT=secure_string'

# gate 7: atomic exclusive claim of the run directory (rename of a fresh nonce dir)
$claimToken = [Guid]::NewGuid().ToString('N')
$stagingDir = $StageDir + '\.claim-' + $claimToken
if ([System.IO.Path]::GetDirectoryName($stagingDir) -cne $StageDir) { Write-Line 'FAIL=claim_path_shape'; exit 7 }
$dirSec = New-Object System.Security.AccessControl.DirectorySecurity
$dirSec.SetAccessRuleProtection($true, $false)
$dirSec.SetOwner((New-Object System.Security.Principal.SecurityIdentifier('S-1-5-32-544')))
foreach ($a in $DirAces) {
    $dirSec.AddAccessRule((New-Object System.Security.AccessControl.FileSystemAccessRule((New-Object System.Security.Principal.SecurityIdentifier($a.Sid)), $a.Rights, $a.Inheritance, $a.Propagation, $allowType)))
}
try { $null = [System.IO.Directory]::CreateDirectory($stagingDir, $dirSec) } catch { Write-Line ('FAIL=claim_dir_create:' + $_.Exception.GetType().Name); exit 7 }
$claimDirAcl = Test-AclExact -Path $stagingDir -ExpectedOwner 'S-1-5-32-544' -ExpectedAces $DirAces
if ($claimDirAcl -ne 'ok') { Write-Line ('FAIL=claim_dir_acl:' + $claimDirAcl); exit 7 }
if (@([System.IO.Directory]::GetFileSystemEntries($stagingDir)).Count -ne 0) { Write-Line 'FAIL=claim_dir_not_empty'; exit 7 }
$claimObj = [ordered]@{
    CLAIM_VERSION    = 1
    RUN_ID           = $claimToken
    MACHINE          = $hostMachine
    PARENT_SID       = $identity.User.Value
    PARENT_PID       = [int]$PID
    PARENT_START_UTC = $selfProcess.StartTime.ToUniversalTime().ToString('o')
    CLAIMED_UTC      = [DateTime]::UtcNow.ToString('o')
}
$claimBytes = [System.Text.Encoding]::UTF8.GetBytes((ConvertTo-Json -InputObject $claimObj -Compress -Depth 4))
$claimSha = $null
$stagingClaimPath = $stagingDir + '\run-claim.json'
try { $claimSha = Write-ExclusiveFile -Path $stagingClaimPath -Bytes $claimBytes -FileSec (New-FileSec -Aces $EvidenceAces) } catch { Write-Line ('FAIL=claim_write:' + $_.Exception.GetType().Name); exit 7 }
if ($claimSha -ne (Get-BytesSha256 $claimBytes)) { Write-Line 'FAIL=claim_readback_sha'; exit 7 }
$claimAcl = Test-AclExact -Path $stagingClaimPath -ExpectedOwner 'S-1-5-32-544' -ExpectedAces $EvidenceAces
if ($claimAcl -ne 'ok') { Write-Line ('FAIL=claim_acl:' + $claimAcl); exit 7 }
try { [System.IO.Directory]::Move($stagingDir, $RunDir) } catch { Write-Line ('FAIL=run_dir_claim:' + $_.Exception.GetType().Name); exit 21 }
$runAcl = Test-AclExact -Path $RunDir -ExpectedOwner 'S-1-5-32-544' -ExpectedAces $DirAces
if ($runAcl -ne 'ok') { Write-Line ('FAIL=run_acl:' + $runAcl); exit 7 }
$runEntries = @([System.IO.Directory]::GetFileSystemEntries($RunDir))
if ($runEntries.Count -ne 1 -or [string]$runEntries[0] -cne $ClaimPath) { Write-Line 'FAIL=run_dir_contents'; exit 7 }
Write-Line 'RUN_DIR=claimed_exclusive'
Write-Line ('RUN_ID=' + $claimToken)
Write-Line ('CLAIM_SHA256=' + $claimSha)

# gate 8: create the account once, then bind its SID from two sources
try { New-LocalUser -Name $PinnedAccount -Password $secure -ErrorAction Stop | Out-Null } catch { Write-Line ('FAIL=account_create:' + $_.Exception.GetType().Name); Write-Line 'STATE=create_result_unknown'; exit 8 }
Write-Line 'STATE=account_created'
$createdUtc = [DateTime]::UtcNow.ToString('o')
$luOne = $null
try { $luOne = Get-LocalUser -Name $PinnedAccount -ErrorAction Stop } catch { Write-Line ('FAIL=account_readback:' + $_.Exception.GetType().Name); Write-Line 'STATE=account_created_no_receipt'; exit 8 }
$accountSid = [string]$luOne.SID.Value
$cimOne = $null
try { $cimOne = @(Get-CimInstance -ClassName Win32_UserAccount -Filter $cimFilter -ErrorAction Stop) } catch { Write-Line ('FAIL=account_cim_readback:' + $_.Exception.GetType().Name); Write-Line 'STATE=account_created_no_receipt'; exit 8 }
if ($cimOne.Count -ne 1) { Write-Line 'FAIL=account_cim_count'; Write-Line 'STATE=account_created_no_receipt'; exit 8 }
if ([string]$cimOne[0].SID -cne $accountSid) { Write-Line 'FAIL=account_sid_mismatch'; Write-Line 'STATE=account_created_no_receipt'; exit 8 }
Write-Line ('ACCOUNT_SID=' + $accountSid)
Write-Line ('ACCOUNT_CREATED_UTC=' + $createdUtc)

# gate 9: canonical receipt, exclusive creation with final DACL, readback, write-denied probe
$receiptObj = [ordered]@{
    RECEIPT_VERSION           = 1
    MACHINE                   = $hostMachine
    ACCOUNT                   = $PinnedAccount
    ACCOUNT_SID               = $accountSid
    CREATOR_SID               = $identity.User.Value
    CREATOR_SESSION_ID        = [int]$selfProcess.SessionId
    CREATOR_PROCESS_ID        = [int]$PID
    CREATOR_PROCESS_START_UTC = $selfProcess.StartTime.ToUniversalTime().ToString('o')
    CREATED_UTC               = $createdUtc
    CREATE_RESULT             = 'created_once'
}
$receiptBytes = [System.Text.Encoding]::UTF8.GetBytes((ConvertTo-Json -InputObject $receiptObj -Compress -Depth 4))
$receiptSha = Get-BytesSha256 $receiptBytes
Write-Line ('RECEIPT_BYTES=' + [string]$receiptBytes.Length)
Write-Line ('RECEIPT_SHA256=' + $receiptSha)
$receiptBackSha = $null
try { $receiptBackSha = Write-ExclusiveFile -Path $ReceiptPath -Bytes $receiptBytes -FileSec (New-FileSec -Aces $ReceiptAces) } catch { Write-Line ('FAIL=receipt_write:' + $_.Exception.GetType().Name); Write-Line 'STATE=account_created_no_receipt'; exit 9 }
if ($receiptBackSha -ne $receiptSha) { Write-Line 'FAIL=receipt_readback_sha'; Write-Line 'STATE=account_created_receipt_unverified'; exit 9 }
$receiptAcl = Test-AclExact -Path $ReceiptPath -ExpectedOwner 'S-1-5-32-544' -ExpectedAces $ReceiptAces
if ($receiptAcl -ne 'ok') { Write-Line ('FAIL=receipt_acl:' + $receiptAcl); Write-Line 'STATE=account_created_receipt_unverified'; exit 9 }
$writeDenied = $false
$probe = $null
try {
    $probe = [System.IO.File]::Open($ReceiptPath, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Write, [System.IO.FileShare]::None)
} catch [System.UnauthorizedAccessException] { $writeDenied = $true } catch { $writeDenied = $false }
finally { if ($null -ne $probe) { $probe.Dispose() } }
if (-not $writeDenied) { Write-Line 'FAIL=receipt_still_writable'; Write-Line 'STATE=account_created_receipt_unverified'; exit 9 }
Write-Line 'RECEIPT_WRITE_DENIED=1'
Write-Line 'RECEIPT=written'

# gate 10: launch pinned body, capture raw stream bytes and the child exit code
$psi = New-Object System.Diagnostics.ProcessStartInfo
$psi.FileName = $PsExe
$psi.Arguments = '-NoProfile -NonInteractive -File "' + $BodyPath + '" -Account ' + $PinnedAccount + ' -CreationReceipt "' + $ReceiptPath + '" -ExpectedMachine "' + $hostMachine + '" -ExpectedReceiptSha256 ' + $receiptSha
$psi.UseShellExecute = $false
$psi.RedirectStandardOutput = $true
$psi.RedirectStandardError = $true
$psi.CreateNoWindow = $true
$proc = New-Object System.Diagnostics.Process
$proc.StartInfo = $psi
$outStream = New-Object System.IO.MemoryStream
$errStream = New-Object System.IO.MemoryStream
$outTask = $null
$errTask = $null
$started = $false
$exited = $false
try { $started = $proc.Start() } catch { $started = $false }
if (-not $started) { Write-Line 'CAPTURE=not_obtained'; Write-Line 'FAIL=child_start'; exit 30 }
$readError = $null
try {
    $outTask = $proc.StandardOutput.BaseStream.CopyToAsync($outStream)
    $errTask = $proc.StandardError.BaseStream.CopyToAsync($errStream)
    $exited = $proc.WaitForExit(600000)
    if (-not $exited) { try { $proc.Kill() } catch { }; $null = $proc.WaitForExit(5000) }
    if ($null -ne $outTask) { $null = $outTask.Wait(5000) }
    if ($null -ne $errTask) { $null = $errTask.Wait(5000) }
} catch { $readError = $_.Exception.GetType().Name }
$childExitCode = -1
if ($null -eq $readError) { try { $childExitCode = $proc.ExitCode } catch { $readError = 'exit_code_unavailable' } }
$outBytes = $outStream.ToArray()
$errBytes = $errStream.ToArray()
$outSha = ''
$errSha = ''
$rcSha = ''
$captureOk = $true
try { $outSha = Write-ExclusiveFile -Path $OutPath -Bytes $outBytes -FileSec (New-FileSec -Aces $EvidenceAces) } catch { $captureOk = $false; Write-Line ('FAIL=stdout_capture:' + $_.Exception.GetType().Name) }
try { $errSha = Write-ExclusiveFile -Path $ErrPath -Bytes $errBytes -FileSec (New-FileSec -Aces $EvidenceAces) } catch { $captureOk = $false; Write-Line ('FAIL=stderr_capture:' + $_.Exception.GetType().Name) }
try { $rcSha = Write-ExclusiveFile -Path $RcPath -Bytes ([System.Text.Encoding]::UTF8.GetBytes(([string]$childExitCode) + "`n")) -FileSec (New-FileSec -Aces $EvidenceAces) } catch { $captureOk = $false; Write-Line ('FAIL=rc_capture:' + $_.Exception.GetType().Name) }
Write-Line ('STDOUT_BYTES=' + [string]$outBytes.Length)
Write-Line ('STDOUT_SHA256=' + (Get-BytesSha256 $outBytes))
Write-Line ('STDERR_BYTES=' + [string]$errBytes.Length)
Write-Line ('STDERR_SHA256=' + (Get-BytesSha256 $errBytes))
if ($outBytes.Length -eq 0) { Write-Line 'STDOUT=empty' } else { Write-Line 'STDOUT=obtained' }
if ($errBytes.Length -eq 0) { Write-Line 'STDERR=empty' } else { Write-Line 'STDERR=obtained' }
Write-Line ('CHILD_EXIT_CODE=' + [string]$childExitCode)
try { $proc.Dispose() } catch { }
if ($null -ne $readError) { Write-Line 'CAPTURE=not_obtained'; Write-Line ('FAIL=stream_read:' + $readError); exit 20 }
if (-not $captureOk) { exit 22 }
if ($exited -eq $false) { Write-Line 'FAIL=child_timeout'; exit 31 }
if ($childExitCode -eq 0) { exit 0 }
if ($childExitCode -eq 1) { exit 10 }
if ($childExitCode -eq 2) { exit 11 }
exit 12
```

### 3.3 身份与自钉说明

- 354 行 / 22,697 B / `944ee35ed1ee7c461d7c171a78769c9d969c5f1e0e3695c795c3c80fdf115e9f`
- Parser：3,818 tokens / 0 errors；CR 0、纯 ASCII、无 BOM。
- 父端正文**不能自钉自身**（写入 SHA 会改变 SHA）。故它只打印 `SELF_SHA256`（第 172 行）供裁定比对，不作门；真正的门是 gate 3 对子端正文的钉定（`-ExpectedBodySha256`）、gate 2 对宿主的钉定、gate 5/7/9 对"不存在/未被占用/创建即最终 SD"的检查。

---

## §4 父子合同逐字段对照

### 4.1 十键表（父端写入 ← → 子端校验）

行号：父端指 §3.2；子端"原文"指 v3 行号，补丁后整体 **+34**。

| # | 键 | JSON 类型 | 父端来源（行） | 子端校验（v3 原文行） | 不满足时 |
|---|---|---|---|---|---|
| 1 | `RECEIPT_VERSION` | int 1 | 常量 `1`（271） | `Get-StrictInt` 后必须 `-eq 1`（473–475） | `receipt_version` → P13 unproven |
| 2 | `MACHINE` | string | `[Environment]::MachineName`（272） | 必须 string 非空；`-ine [Environment]::MachineName`；`-ine $ExpectedMachine`（477–480） | `receipt_machine_missing` / `_mismatch` |
| 3 | `ACCOUNT` | string | 常量 `'w18runner'`（273） | string 非空；`-ine $script:PinnedAccount`；`-ine $Account`（482–485） | `receipt_account_*` |
| 4 | `ACCOUNT_SID` | string `S-1-5-21-…` | `Get-LocalUser` 读回，且与 CIM 同值（261–265, 274） | string 非空；匹配 `$script:SidPattern`；存入 P13（487–490） | `receipt_account_sid_missing` / `_shape` |
| 5 | `CREATOR_SID` | string `S-1-…` | `WindowsIdentity::GetCurrent().User`（275） | string 非空；匹配 `^S-1-[\d-]{1,60}$`（492–495） | `receipt_creator_sid_*` |
| 6 | `CREATOR_SESSION_ID` | int | 父进程 `SessionId`（276） | `Get-StrictInt`，`-ge 0`（497–499） | `receipt_session_id` |
| 7 | `CREATOR_PROCESS_ID` | int | `$PID`（277） | `Get-StrictInt`，`-gt 0`（501–503） | `receipt_process_id` |
| 8 | `CREATOR_PROCESS_START_UTC` | string ISO-8601 UTC | 父进程 `StartTime.ToUniversalTime().ToString('o')`（278） | string 非空；`TryParse(RoundtripKind)`；`Kind` 不得为 Unspecified（505–510） | `receipt_process_start_*` |
| 9 | `CREATED_UTC` | string ISO-8601 UTC | 创建后即时 `UtcNow.ToString('o')`（258, 279） | 同上（512–517） | `receipt_created_*` |
| 10 | `CREATE_RESULT` | string | 常量 `'created_once'`（280） | string 且 `-cne 'created_once'` 才记未证（519–520） | `receipt_create_result` |

顺序即 `[ordered]@{}` 的书写顺序（271–280），也是 `$allowed` 常量顺序与 schema 门的逐位比对顺序。

### 4.2 为什么不加键

子端 schema 门把键集合钉死为这十个（计数、名称、顺序、类型）；任何附加键都会同时触发 `receipt_key_count` 与 `receipt_unexpected_key`，并使规范形字节不等。因此父端**不得**在回执里追加运行号、路径、时间戳等字段；这些信息放在父端 stdout 行（`RUN_ID`、`CLAIM_SHA256`、`RECEIPT_SHA256`、`STDOUT_SHA256`…）与 `run-claim.json` 中，不回执。

### 4.3 进程/会话交叉（P13 绑定本次创建）

子端在 380–420 行采集 `READBACK_PID/SID/SESSION/ELEVATED`、`PARENT_PROCESS_ID/SESSION/START_UTC`、`READBACK_SHAPE=child_of_creation_process`，与回执逐项比：父 PID == `CREATOR_PROCESS_ID`、父 SessionId == `CREATOR_SESSION_ID`、父 StartTime(UTC) == `CREATOR_PROCESS_START_UTC`、创建者 SID == `CREATOR_SID`、回执账号 SID == 实测账号 SID。Windows SessionId 相等本身**不**等价同一进程，故必须同时比 PID 与进程开始时间；父端以 `-File` 直接启动子端，子端的直接父进程就是创建进程。

### 4.4 ACL 模型与可写性负测试

- 容器 `C:\ProgramData\W18-Owner-20261121`：owner 544、受保护、SYSTEM/544 FullControl、545 ReadAndExecute（继承到子项）。
- 回执 `run\creation-receipt.json`：owner 544、受保护、SYSTEM FullControl、**544 仅 Read**、无继承、无 545。
- 证据 `run\run-claim.json`、`readback-stdout.bin`、`readback-stderr.bin`、`readback-exitcode.txt`：SYSTEM/544 FullControl、545 Read。
- 可写性证据只来自负测试（Open/Write 必须抛 `UnauthorizedAccessException`），不来自"事后置只读属性"。

### 4.5 排他对象的创建语义

| 对象 | 创建操作 | 已存在时 | 证明强度 |
|---|---|---|---|
| `run` 目录 | GUID 暂存目录 + `Directory.Move` | Move 抛 `IOException` → 21 | 同卷重命名对已存在目标失败，创建时刻即有据 |
| `run-claim.json` | `FileStream(..., CreateNew, ..., FileSecurity)` | `IOException` → 7 | 创建操作本身拒绝已存在 |
| `creation-receipt.json` | 同上 | `IOException` → 9 | 同上 |
| 三份捕获 | 同上 | `IOException` → 22 | 同上 |

残余（如实登记）：目录 ACE 给 544 FullControl，故**管理员仍可删除/改名**运行目录内文件；回执 owner 为 544，owner 隐含 WRITE_DAC，故"不可写"只覆盖数据写，不覆盖 DACL 重写。本文不声称回执不可变。

---

## §5 静态对照（全部为推演，未运行）

设子端其余 P 门都可通过，只改回执内容：

| # | 回执输入形态 | 命中 | 报告行 | rc | 结论 |
|---|---|---|---|---|---|
| 1 | 父端原样输出 | 无 | `RECEIPT_CANONICAL=true` `RECEIPT_SCHEMA=true` `OVERALL=pass` | 0 | pass（仍需 P1–P12 全 pass） |
| 2 | `CREATE_RESULT="created"` | 519–520 | `RECEIPT_CREATE_RESULT=created` + `receipt_create_result` | 1 | not_pass |
| 3 | 键拼写 `MACHINEE` | schema | `receipt_unexpected_key:MACHINEE` `receipt_missing_key:MACHINE` `RECEIPT_SCHEMA=false` | 1 | not_pass |
| 4 | 顺序互换（如 1、2 键对调） | schema | `receipt_key_order:0`（首个错位下标） | 1 | not_pass |
| 5 | `"RECEIPT_VERSION":"1"`（字符串） | schema | `receipt_type:RECEIPT_VERSION`、`RECEIPT_SCHEMA=false`；值链另记 `receipt_version` | 1 | not_pass |
| 6 | 重复键 `{"…":"x","\u0043REATE_RESULT":"created_once"}` | canonical | `RECEIPT_CANONICAL=false` + `receipt_not_canonical`（键集合与类型可能全对，只有字节不等能拒绝） | 1 | not_pass |
| 7 | 非规范空白/缩进（语义相同） | canonical | 同上 | 1 | not_pass |
| 8 | 非法 UTF-8（如 `7B FF 7D`） | 解码 | `RECEIPT_UTF8_STRICT=false` + `receipt_utf8_invalid` | 1 | not_pass，不进入解析 |
| 9 | 文件缺失/null 字节 | 读取 | `receipt_unavailable` 类未证，`RECEIPT_*` 全不打印 | 1 | not_pass |
| 10 | 合法 JSON 但根为数组或 `null` | 根类型 | `receipt_json_not_object` / `receipt_json_null` | 1 | not_pass |
| 11 | 父端未建账号（gate 5 命中） | 父端 | `FAIL=account_exists_*` | 4 | 不启动子端 |
| 12 | 子端加载被策略阻断 | 父端 | `STDOUT=empty` `STDERR=empty` `CHILD_EXIT_CODE=1`(加载器) `CAPTURE=not_obtained`?（按实际流判定） | 12 | 不得记为 pass |
| 13 | 子端超时 600 s | 父端 | `FAIL=child_timeout` | 31 | 终止，不重试 |

第 12 行的"加载器失败"与"子端真实报告 not_pass"在父端 stdout 上可区分：前者 stdout 为空且 stderr 只有加载器文本；后者 stderr 有 `OVERALL=not_pass` 与 `DONE=1`。父端不解析子端内容来判 pass，只看退出码与流是否取得。

---

## §6 机主单次执行申请（未签发，供裁定）

### 6.1 具名绝对路径

| 用途 | 路径 |
|---|---|
| 容器（须已存在且 ACL 精确） | `C:\ProgramData\W18-Owner-20261121` |
| 子端正文 | `C:\ProgramData\W18-Owner-20261121\w18-readback-v3.ps1` |
| 父端正文 | `C:\ProgramData\W18-Owner-20261121\w18-owner-run-v2.ps1` |
| 运行目录（本次创建） | `C:\ProgramData\W18-Owner-20261121\run` |
| claim | `…\run\run-claim.json` |
| 回执 | `…\run\creation-receipt.json` |
| stdout 原始字节 | `…\run\readback-stdout.bin` |
| stderr 原始字节 | `…\run\readback-stderr.bin` |
| 子进程退出码 | `…\run\readback-exitcode.txt` |
| 宿主解释器 | `C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe` |

### 6.2 机主一次性准备（本申请不执行，仅列要求）

1. 以管理员创建容器目录，owner = Administrators，DACL 受保护：SYSTEM 与 Administrators FullControl、Users ReadAndExecute，均继承到子项。
2. 把 §2.3 后像正文存为 `w18-readback-v3.ps1`，把 §3.2 父端正文存为 `w18-owner-run-v2.ps1`；两文件均须无 `Zone.Identifier` 备用流（下载标记会触发 gate 3 失败）。
3. 不放任何其他文件进容器；`run` 子目录**不要**预先创建。

### 6.3 运行

管理员身份打开 Windows PowerShell 5.1（不是 PowerShell 7），执行：

```powershell
& 'C:\ProgramData\W18-Owner-20261121\w18-owner-run-v2.ps1'
```

只运行一次。父端会提示输入 `w18runner` 的口令两次中的一次（生成 SecureString，不显示、不回显、不落盘、不入回执）；口令为空则停（13）。运行中不要手动创建/删除 `run` 下任何文件。

### 6.4 退出码与含义

| rc | 含义 |
|---|---|
| 0 | 父端全门通过且子端 rc=0（子端 P1–P13 全 pass） |
| 10 | 子端 rc=1（not_pass，见其 stderr 报告） |
| 11 | 子端 rc=2（premise_failed 或子端异常） |
| 12 | 子端其它退出码（含加载器/策略失败） |
| 2 | 未提升 |
| 3 | 账号枚举查询失败（不等于不存在） |
| 4 | 账号已存在（任一来源） |
| 5 / 6 | 宿主/正文身份不符；字面形状或目标已存在 |
| 7 | 容器 ACL 不符，或目录声明失败 |
| 8 | 创建失败，或创建后读回/双源 SID 不一致（`STATE=account_created_no_receipt`） |
| 9 | 回执写入/读回/ACL/写拒绝失败（`STATE=account_created_*`） |
| 13 | 口令为空 |
| 19 | 类型/命令预检失败（零写入） |
| 20 / 30 / 31 | 流读取失败 / 子进程未启动 / 超时 |
| 21 | 运行目录已被占用（未建账号） |
| 22 | 捕获文件已存在或写入失败 |

### 6.5 停止条件

任一非零即停：不重试、不删除、不手工补文件、不改 ACL 或策略补救；把父端 stdout 全文、四份 `run` 内文件与 `SELF_SHA256/BODY_SHA256/PS_EXE_SHA256` 交裁定。若出现 `STATE=account_created_no_receipt`，账号可能已建，必须由裁定决定后续，不得自行删除账号或补写回执。

---

## §7 未证与未授权

1. 本文所有预期均为静态推演：父端从未执行，子端从未加载，P1–P13 从未实测；`Add-Type` 的编译/临时写面、ABI 校验、`NetUserGetInfo` 缓冲生命周期等只经静态检查。
2. 未签发：账号创建、阶段 0/1 编译、部署、探针、W、清理、日志/策略变更、goal 恢复。
3. 回执"不可写"不等于不可变（owner 隐含 WRITE_DAC）；目录 544 FullControl 使管理员可删除/改名运行证据。上文已如实登记，不声称强于实际。
4. 父端不能自钉自身；其身份只能由裁定比对 `SELF_SHA256` 与本文 §3.3 的 SHA。
5. P9 可能按实际集合判 fail（若 `w18runner` 建成后未属 Users）；父端不会补组。
6. 本文不覆盖 v1 申请稿、v3 载件、ticket v2、MANIFEST；四书验收状态不变。

---

## §8 本文围栏定位

| 围栏 | 起止行（本文） | 内容行数 | 抽取规则 |
|---|---|---|---|
| §2.2 补丁 A' | 86–145 | 58 | 取 87–144 行，LF 连接，末行不加 LF → 4,068 B / `502f46b8…` |
| §3.2 父端 v2 | 188–543 | 354 | 取 189–542 行，LF 连接，末行不加 LF → 22,697 B / `944ee35e…` |

后像算式（可用于独立复算）：v3 文首 1–447 行 + 补丁（58 行）+ v3 472–末尾；取后像第 36–989 行为子端正文，LF 连接、末行不加 LF → 954 行 / 51,047 B / `b52b0d038c447b3970238d912fb86acb83dfc5a3afbf70f9d333fb4f11883b0d`。

本文自身身份（字节数、行数、SHA-256）由交付消息给出：本文不能把自身 SHA 写入自身。
