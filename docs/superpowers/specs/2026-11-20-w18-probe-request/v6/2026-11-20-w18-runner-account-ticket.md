# W-18 独立账号票申请：本机专用非管理员账号

日期：2026-11-20（Asia/Shanghai）。对应 ADJ-20261120-008 第 1 条（账号时序选第二条）。
性质：**申请票**，不是执行授权；本文不构成对 Harness 的任何执行许可。

申请对象：机主或机主指定的独立管理员（以下称“机主”）。执行者是机主本人，不是 DeepSeek Harness 会话。

---

## §1 为什么必须先有账号，且只做这一件事

- `w18-low-launcher.cs` 的 `ExpectedRunnerSid` 与 `w18-observer.cs` 的 `RunnerSid` 都是**编译期常量**，零参数。若运行期由 Harness 传入账号/SID，被测方就能自选身份，隔离证明失效。
- 账号创建是 SAM 写入，必须由具备相应权限的机主执行；Harness 不代建、不代设口令。
- 本票**只**授权创建这一个本地账号与其口令设置，不捆绑编译、不建目录、不注册任务、不改本地安全策略、不部署、不运行探针或 W。账号建好后，阶段 0 仍需另一张票。

## §2 账号规格

| 项 | 要求 |
| --- | --- |
| 名称 | `w18runner`（建议值；若与现有账号冲突，机主可改名，**SID 才是钉值**，名字只影响回执） |
| 类型 | 本地账号（非域账号） |
| 权限 | 仅默认 `Users`（`S-1-5-32-545`）；**不得**在 `Administrators`（`S-1-5-32-544`）或任何其它组 |
| 状态 | 启用 |
| 口令 | 由机主设置；**不经过聊天、日志、文件或任何 Harness 可读通道**；密码永不过期 |
| 下次登录必须更改口令 | 关闭（否则 S4U 登录会失败） |
| 其它 | 不授予“作为服务登录/作为批处理作业登录”等任何用户权限；本票不修改本地安全策略 |

已知未测风险（不在本票内解决）：S4U 计划任务若因缺少 `SeBatchLogonRight` 而以 `0x41303` 一类错误失败，属另票范围；本票不预先授权修改任何 LSA 权限。

## §3 机主执行步骤（二选一）

### 3.1 命令行（Windows PowerShell 5.1，管理员）

```powershell
$name = 'w18runner'
if (Get-LocalUser -Name $name -ErrorAction SilentlyContinue) {
    throw "account '$name' already exists; stop and report, do not reuse"
}
$pwd = Read-Host -AsSecureString "Password for $name"
New-LocalUser -Name $name -Password $pwd -Description 'W-18 dedicated non-admin runner'
Set-LocalUser -Name $name -PasswordNeverExpires $true
$admins = Get-LocalGroup -SID 'S-1-5-32-544'
Remove-LocalGroupMember -Group $admins -Member $name -ErrorAction SilentlyContinue
# 若 CIM 显示 PasswordExpired=True，清除“下次登录必须更改口令”：
$u = Get-LocalUser -Name $name
$cimNow = Get-CimInstance Win32_UserAccount -Filter "LocalAccount=True AND Name='$name'"
if ($cimNow.PasswordExpired) { net user $name /logonpasswordchg:no }
Remove-Variable pwd
```

口令只进入 `Read-Host -AsSecureString`，不落到命令行历史、不回显、不写入任何文件。`Remove-LocalGroupMember` 在不是成员时会报“找不到”，`-ErrorAction SilentlyContinue` 即忽略。

### 3.2 图形界面

`lusrmgr.msc` → 用户 → 新建用户 `w18runner` → 勾掉“用户下次登录时须更改密码”、勾选“密码永不过期” → 创建；确认“隶属于”只有 `Users`。之后仍须执行 §4 的只读读回。

## §4 只读读回（必做，不改任何状态）

```powershell
$name = 'w18runner'
$u   = Get-LocalUser -Name $name
$sid = $u.SID.Value
$acct = New-Object System.Security.Principal.NTAccount("$env:COMPUTERNAME\$name")
$sidFromName = $acct.Translate([System.Security.Principal.SecurityIdentifier]).Value
$nameFromSid = (New-Object System.Security.Principal.SecurityIdentifier($sid)).Translate(
                   [System.Security.Principal.NTAccount]).Value
$cim = @(Get-CimInstance Win32_UserAccount -Filter "LocalAccount=True AND Name='$name'")
$adminCount = @(Get-LocalGroupMember -SID 'S-1-5-32-544' |
                Where-Object { $_.SID -eq $sid }).Count
$groups = @(Get-LocalGroup | ForEach-Object {
    $g = $_
    Get-LocalGroupMember -Group $g -ErrorAction SilentlyContinue |
        Where-Object { $_.SID -eq $sid } |
        ForEach-Object { "$($g.Name)|$($g.SID.Value)" }
})

"MACHINE=$env:COMPUTERNAME"
"OS=$([Environment]::OSVersion.VersionString)"
"PS=$($PSVersionTable.PSVersion)"
"CREATED_BY=$([System.Security.Principal.WindowsIdentity]::GetCurrent().Name)"
"ACCOUNT=$name"
"SID=$sid"
"NAME_TO_SID=$sidFromName"
"SID_TO_NAME=$nameFromSid"
"LOCALUSER_ENABLED=$($u.Enabled)"
"LOCALUSER_PASSWORDEXPIRES=$($u.PasswordExpires)"
"CIM_ROWS=$($cim.Count)"
"CIM_SID=$(($cim | ForEach-Object SID) -join ',')"
"CIM_DOMAIN=$(($cim | ForEach-Object Domain) -join ',')"
"CIM_SIDTYPE=$(($cim | ForEach-Object SIDType) -join ',')"
"CIM_PASSWORDEXPIRED=$(($cim | ForEach-Object PasswordExpired) -join ',')"
"ADMIN_MEMBER_COUNT=$adminCount"
"GROUPS=$($groups -join ',')"
```

把上面这段输出**原样**贴回（它是回执）。不要贴口令、不要贴任何凭据。

## §5 判据（裁定方据此核）

必须全部成立：

1. `SID` 匹配 `^S-1-5-21-\d+-\d+-\d+-\d+$`。
2. `NAME_TO_SID == SID`，且 `SID_TO_NAME` 的短名部分（`\` 之后）与 `ACCOUNT` 大小写不敏感相等——本机限定名双向解析一致。
3. `CIM_ROWS == 1`，且 `CIM_SID == SID`、`CIM_DOMAIN == MACHINE`、`CIM_SIDTYPE == 1`。
4. `LOCALUSER_ENABLED == True`；`LOCALUSER_PASSWORDEXPIRES` 为空；`CIM_PASSWORDEXPIRED == False`。
5. `ADMIN_MEMBER_COUNT == 0`（独立的布尔判据，**不**与 SID 数值混在一起称“全等”）。
6. `GROUPS` 只含 `Users|S-1-5-32-545`；出现任何其它组即停。

明确**不**采信：

- 上述 1–6 是本地配置与 SAM 读回，**不是**运行期令牌证明。实际令牌非管理员由 launcher 的 `IsInRole(Administrator)==false`（`w18-low-launcher.cs:285`）与 observer 的 `TokenGroups` 检查在运行时证明。
- “SID 前缀相同”“名字看起来对”“管理员组直接成员为空”都不能单独替代第 2、3、5 条。
- 回执里任何口令、哈希、凭据都不得出现；出现即作废。

## §6 冲突与失败处理

- `w18runner` 已存在：停，原样报告；不复用、不改名到另一个已有账号、不删除。
- 任一条判据不成立：停，报告实际值；不进入阶段 0。
- 机主决定不建账号：直接停等即可，不需要轮询；阶段 0 及之后全部保持未启动。

## §7 之后（各自另票，本票不预批）

```
本票回执 → 阶段 0 票（替换占位符）
         → 阶段 1 票（编译 launcher）
         → 阶段 2 票（写 launcher 钉值再编 observer）
         → 部署票 → 探针票 → W 票
```
