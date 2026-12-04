# ADJ-20261119-005 — W-18 受信签名交接；保留阻塞，不发新执行票

日期：2026-11-19（Asia/Shanghai）。事项：§507、ADJ-20261119-004、回执 219。裁定方：Codex。环境管理员确认：**未取得**。本文件是送审方案，不是管理员批准。

## 1. 当前收口

回执 219 已独立读回：epoch 285,606 B / SHA-256 `4670268EA38601BC42BC732E93FB9EE13DC42411AE3F0CF5DBA980B76346A3F3`，从 218 完整行含 LF 的链接匹配，`ledger_before=ledger_after` 为 3,351,803 B / `E94C5897AFD97D4CF6E43F616F3FA7B71D7D37EFE54B53EE51C6D7153B9F6D4E`。218→219 的台账内容增加 1,359 B，核为 Codex 003、004 两个裁定入口，并非执行方在回执 219 中写入；历史不补签。本轮仅追加裁定文档与入口，不写 epoch。

003 已消费关闭，004 的加载拒绝结论维持。暂存原件 `G:/project/agent-a5-lowil-zone-001/w18-feeder-20261119b.ps1` 复算 **16,326 B / `BD17FAADBE9AD46A0EA81D0FD219E4AEC5BDAED75DD9DC542984FB388851C4FE`**；它是未签名证据，不是可再次提交的执行件。两旧根保留；两个 20261119b 根当前不存在。本轮不重新定位安全区映射的成因；未成功的 MapUrlToZone 试验不作数值证据，也不追认。

## 2. 送环境管理员确认的最小方案

**管理员应明确回复，而不能由 Codex 代签或推定：**

- 管理员姓名/责任账号、审批或变更单号；代码签名发布者的 Subject、Issuer、证书指纹（并注明算法；建议另给 DER SHA-256）、序列号、有效期、Code Signing EKU `1.3.6.1.5.5.7.3.3`。说明授权签名人/服务和密钥保管方式；**不提供私钥、PFX、口令或令牌**。管理员须确认目标 Harness 执行账号在既有策略下信任该证书链及发布者，非交互运行不需要临时点选信任。不安装临时根、不导入信任以凑过。
- **建议签名工具与参数（仅方案，不可现在运行）：** 使用管理员批准的 Windows PowerShell Authenticode 工具；如采用内置工具，固定 `Microsoft.PowerShell.Security` 模块及宿主身份，对单一新副本走 `Set-AuthenticodeSignature -LiteralPath <审批后的副本绝对路径> -Certificate <管理员选定的证书对象> -HashAlgorithm SHA256 -IncludeChain NotRoot`。不使用 `-Force`；不把证书对象或凭据交给 Harness。默认不加时间戳；如组织要求时间戳或在线验链/吊销检查，报批准的服务及网络边界并单独裁定，不擅自降级检查。微软文档确认该 cmdlet 给脚本增加 Authenticode 签名块，且 `NotRoot` 不随签名包含根证书。[微软签名命令说明](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.security/set-authenticodesignature?view=powershell-5.1)
- **建议副本与写面（待审批，不创建）：** 新文件 `G:/project/agent-a5-lowil-zone-001/w18-feeder-20261119b-signed.ps1`，只在明确获批后，由授权签名人排他写入 §507.8 原 byte[] 并核对，再只对副本签名；原暂存、旧根、台账历史不变。若签名工具还需要别的临时/网络写面，事前列明，不默许。

## 3. “签名载荷 ↔ 原正文”的验收门（签后只读，尚未实测）

1. **独立绑定两份物证。** 从台账 §507.8 回抽原始围栏，与现存暂存件逐字节比对并复算上述 `16,326 / BD17FAAD…`；用原始字节另算签名副本最终**字节数 + 完整 SHA-256**，与原件身份分列。不得把签名后的 SHA 填入原正文项。
2. **验证签名未夹带正文变更。** 原始 16,326 字节必须是签名文件的**精确字节前缀**；其后只允许 signing 工具生成的一个终端 Authenticode 注释块及明确登记的分隔换行，记录块起点、分隔字节和块长。不许任意 trim、换行统一、转码、加 BOM、比文本“看起来一样”或接受额外脚本/注释。用拟运行的固定 5.1 Parser 对原字节及签名文件只读解析，核错误为 0、非签名的可执行语句/标记保持，每项随审计。若工具重写原前缀或输出非预期，该副本不放行；保留，报告差异，重新申请，不手工修剪签名。
3. **在实际提交环境核验证书，不把有效签名当作已运行。** 用固定目标宿主对最终文件做 `Get-AuthenticodeSignature -LiteralPath <签名副本>` 只读核验，要求签名类型为脚本嵌入签名、`Status=Valid`、SignerCertificate 与获批指纹一致；由管理员确认该目标账号下的链和发布者信任与策略，报告时间戳（或无）、校验时间、宿主及文件全量 SHA。不做试跑，不接受仅报告 “Valid” 或忽略未知发布者。[微软签名核验命令说明](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.security/get-authenticodesignature?view=powershell-5.1)

## 4. 两次授权分开，按新副本身份交审

先拿到管理员书面确认，**另申请签名副本制作**；签后交 §3 证据，再**单独申请一次 W 执行**。执行申请应重新固定签名文件路径/全 SHA、Windows PowerShell 绝对宿主及参数、cwd、两个实际根和合成七步写入面。建议继承 §507.8 原正文固定的 `s1a-root-20261119b`、`w-terminal-20261119b`（前置须仍不存在），运行参数拟为已钉宿主 `-NoProfile -NonInteractive -File <获批签名副本绝对路径>`；这些只是待裁候选，不能拿 003 的旧票使用。签名和执行均尚未获准。

保持 blocked；Harness 只可登记本交接或汇总管理员公开答复供复审，不轮询、不修改信任、签名、暂存、试跑或重提，不自动恢复 goal。四书蒸馏、真实接入与 D1–D7 不在本次裁定的验收范围。
