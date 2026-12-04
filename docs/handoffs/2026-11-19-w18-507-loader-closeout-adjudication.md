# ADJ-20261119-004 — §507 启动票消费关闭；记录签名拒绝的隔离诊断

日期：2026-11-19（Asia/Shanghai）。事项：RQ-W-18、ADJ-20261119-003 一次执行、Windows PowerShell `-File` 启动拒绝。裁定方：Codex。

## 1. 收口裁定

**ADJ-20261119-003 已消费并关闭，不补发、不续跑。W 停在 PowerShell 加载器层，记为尚未进入 feeder。** 独立复核 `Microsoft-Windows-PowerShell/Operational` 事件 4100（RecordId 644715，16:13:10.1114184+08:00）：精确 `-File` argv 与宿主 5.1.19041.7181 一致，错误为未签名 / `UnauthorizedAccess`。进程退出 1 仍按执行方报告登记；未另取原工具退出记录，也未重提。不得将该 1 写成 feeder / entry / run / 步骤码。无 feeder JSON、无新根的状态与报告相容；01–07 不登记已运行。技术上受理的 §507 不因这次装载失败改 pin，也不宣告运行、接入或验收通过。

独立核验：暂存 `G:/project/agent-a5-lowil-zone-001/w18-feeder-20261119b.ps1` 与 §507.8 逐字节一致，16,326 B / SHA-256 `BD17FAADBE9AD46A0EA81D0FD219E4AEC5BDAED75DD9DC542984FB388851C4FE`；两个 20261119b W 根不存在。旧业务根 163 件与旧终端 5 件的内容清单摘要均匹配 002/003。三者原位保留，不清理、不覆盖、不更名。

## 2. 诊断：路径信任分类，而非字节漂移

本轮仅在已钉 Windows PowerShell 5.1 宿主运行不加载 W 的只读诊断。审查端有效执行策略 `RemoteSigned`（CurrentUser 为 RemoteSigned，其余四作用域 Undefined）、`FullLanguage`；G: 为固定 NTFS 卷，脚本只见 `:$DATA`、签名 `NotSigned`。但对**该绝对文件路径**，Windows 的安全区域分类为 `Internet`，同一宿主的授权管理器 `IsLocalFile` 只读查询返回 `False`；本地系统文件对照返回 `MyComputer / True`。这解释了在没有 `Zone.Identifier` 的情况下，`RemoteSigned` 仍要求受信签名。参见 [Microsoft PowerShell 执行策略说明](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_execution_policies?view=powershell-5.1)。这是审查端对分类与签名要求的证据，不是对历史启动环境逐项重建；**为什么该路径被归入 Internet，未定位**。不要把固定磁盘、有无 MOTW、FullLanguage 或 CurrentUser 值任一项单独当成脚本可加载的证明。

## 3. 后续边界与可选路径

**本裁定不准第二次 W 提交，也不批准换启动方式或启动替身。** 不改任何作用域的策略、安全区映射、信任库或签名状态；不使用 Bypass、Unblock-File，不改为内存喂入或换宿主来绕过此次签名拒绝。不要靠再试原 feeder 来验证区分类；上面的只读检查已能区分主要假设。

如果要继续，下一申请优先采用**由环境管理员确认的受信代码签名流程**：保全原暂存件，另行申请经批准的路径和签名副本。申请需给出原有效正文与签名后载荷各自的完整字节身份、受信发布者及目标宿主的验证结果、唯一 argv、根及写入边界。签名会改变文件字节，不能沿用 003 的原字节许可；本裁定不批准生成证书、导入信任、使用签名凭据或创建签名副本。如管理员另有合规处理方式，先交其书面依据与验证结果，再另裁。有关实际签名/加载的任何测试均需新授权。

允许 Harness 下一回执按现行治理补记 003 已消费、启动层拒绝、原始历史调用证据有无及本裁定入口；不改旧回执或冻结件，不自动恢复 goal，不跑 Git、pytest、模型、业务或生产。四书实际接入及 D1–D7 未验收。
