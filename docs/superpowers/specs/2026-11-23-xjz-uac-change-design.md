# 本机同一用户的非提升会话：UAC 变更方案（仅设计）

2026-11-23。机主选择 A 是准备方案，不是执行授权。目标是让原用户从开始菜单普通打开 PowerShell 后得到 Medium 令牌，不更换账号，不通过提权暂存器解决。与 [目录 ACL 设计](2026-11-23-xjz-staging-acl-design.md) 分开审批。

## 当前值与拟定值

位置：HKLM 下 SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System。本轮只读区分值存在与缺失；不从注册表推定策略来源。

|设置|实测基线|拟定与影响|
|---|---|---|
|EnableLUA|0|1：开启整机管理员批准模式，影响不局限于暂存器。|
|FilterAdministratorToken|值不存在|1：让内置 Administrator（本机目标用户，SID 尾号 500）也使用批准模式。|
|ConsentPromptBehaviorAdmin|0|机主于 2026-11-23 选定保留现状：只读核对，不写此项。管理员提升可能不提示；逐版签名批准是另一件事。|

未来拟变更的只有前两项；安全桌面设置也不改。若届时提示策略不再是 0，停止复审，不将它强行改回 0。

## 未来实施顺序与停止条件

1. 提示方式已定，变更与重启仍待机主独立授权和安排。确认可以本机交互重新登录、能恢复管理权限，未保存的工作已处理；不能确认则不改。实施前记录值是否存在、值类型、数据及有效策略来源。若归域策略或设备管理维护，不在本机注册表覆盖。若与上表基线不同，停止复审。
2. 获独立授权后，机主仅在核明的策略来源配置选定项（本地安全策略路径：本地策略 → 安全选项），读回后由机主在约定时刻重启。普通工具不应再假设自己能写系统目录；依赖管理员权限的日常脚本可能失败或需要显式提升。不要从旧的提权终端启动验证窗口。
3. 重启后以原账号重新登录，从开始菜单普通打开 PowerShell。只读核对 UserSID 与原值完全相同、WindowsPrincipal.IsInRole(Administrator) 为 False、whoami /groups 的完整性 SID 为 S-1-16-8192。另复读策略值。三项令牌判据任一不符即停止，不改 ACL、不试写。通过也只证明该窗口的令牌，不证明暂存或软件接入成功。
4. 若管理工具不可用、策略被覆盖或需要恢复旧行为，先保留读回结果，由机主独立决定是否恢复。恢复只在原策略来源撤回本次差异：EnableLUA 回到 0；FilterAdministratorToken 恢复原先缺失状态（不是写 0）；提示策略不在恢复写入范围。重启并复核。恢复 EnableLUA=0 会重新关闭 UAC，不作自动回滚；若不能保证恢复途径，不开始变更。

本方案不含写策略命令、重启指令或口令。不改 E:\XJZ、不签名、不创建账户、不消费 011 票。

## 2026-11-24 执行与读回记录

经机主另行授权，两项 DWORD 已写入并由独立进程读回：EnableLUA=1、FilterAdministratorToken=1；ConsentPromptBehaviorAdmin=0 保留。首次窗口仍为 High；当时查询的上次开机时间早于变更，故不作通过证据。随后机主从自己的 PowerShell 贴回 SID S-1-5-21-3332233635-447149748-3300521886-500、AdminEnabled=False、Medium（S-1-16-8192）。该窗口满足三项非提升令牌判据；不是 Codex 对该进程令牌的独立采集。目录权限、文件暂存与载荷执行均不在此次验证范围内。

参考：[微软 UAC 配置与取值](https://learn.microsoft.com/en-us/windows/security/application-security/application-control/user-account-control/settings-and-configuration/)、[整机开关重启要求](https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-10/security/threat-protection/security-policy-settings/user-account-control-run-all-administrators-in-admin-approval-mode)。
