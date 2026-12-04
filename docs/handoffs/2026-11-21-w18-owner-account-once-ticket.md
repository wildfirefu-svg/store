# ADJ-20261121-011 — W-18 机主单次账号票（已签发，未执行）

2026-11-21。机主已将是否推进交由裁定方决定。决定推进：仅授权机主本人在本机交互式提升的 Windows PowerShell 5.1 x64 会话，排他暂存两份固定正文，由父端创建本机 w18runner 最多一次，并立即在同一登录会话由该父进程启动固定子端读回一次。不得先手工建账号；不得委托提权 Harness 执行。签票不消耗票、不是验收。

**固定输入。** [r4](../superpowers/specs/2026-11-20-w18-probe-request/v7/2026-11-21-w18-owner-account-review-r4.md) 整件 05dbe0f01252b2df15173a781ac12f0c9f760df96b50b649e07efba7b7b56b11；[010 静态裁定](2026-11-21-w18-owner-account-r4-adjudication.md) 整件 1ba05f9dfcaec5cb30a83d715cd22946778e6baed1c320b08019ceedba6238a0。父端取 r4 §9 所指围栏，29,816 B / f44b8bfb5f294b804561aaf1ddbac1fd94df3402c0da0cdd3c8ab526af2dd8fd；子端按 010 从 v3 与 r3 重建，51,107 B / 15584e39b37115d8da843c67c6e6e105670dbf416e7121abe78d3cd5e508c07a。LF 分隔，不另加 BOM 或末行 LF。

**范围及门序。** 首次提交本票下的暂存或执行操作即消费整票（包括其前置门失败）；不为后续步骤另计一次。先在内存核对输入与目标机宿主身份，确认账号不存在、固定根不存在、祖先非 reparse；无法确认即停。只可在 C:\ProgramData 下排他创建 W18-Owner-20261121，创建时即施加审定最终 SD、核所有者与 ACL，不用存在目录、不先建后补权限。两 PS1 均以最终 SD 排他创建，读回长度、字节和 SHA 与内存相等才启动。父端名 owner-parent-v3.ps1；子端名 **w18-readback-v3.ps1**（以 r4 父端 BodyPath 为准，不采用 r3 §6.1 漏写 w18- 的说明，不另设别名）。任一原件、权限、加载位置或门不符均不变通。

**唯一调用（本票明确替代 r3 §6.3 的外层 argv，不改正文）。** 从机主交互控制台调用 C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe，参数仅 -NoProfile -File C:\ProgramData\W18-Owner-20261121\owner-parent-v3.ps1。仅外层不用 -NonInteractive，否则 gate 6 无法用 Read-Host -AsSecureString 取得口令。子端必须维持正文的 -NonInteractive。不得通过聊天、传参、管道、转录或环境变量传递口令。

未来写面仅包括固定根、两正文、父端的 .claim-<GUID> 到 run 的一次认领、run-claim.json、creation-receipt.json、readback-stdout.bin、readback-stderr.bin、readback-exitcode.txt，以及读回体披露的 Add-Type 临时活动。不改组、不修补、不回滚、不重试、不清理；账号已产生而读回失败也保留现场。不得改系统策略、编译 W 启动器、部署、探针、运行 W 或恢复 goal。口令不入聊天、命令、日志或回执。
