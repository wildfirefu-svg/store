# 2026-11-23 本机个人软件代码签名试点回执

机主明确接受软件密钥保护及本机当前用户的信任/撤回试点。范围仅 Administrator，无业务样件未执行，未使用 W-18 或 011。

**限定结论：三项样件验证通过。** 在 CurrentUser/My 新建 30 天自签代码签名终端证书（非 CA，RSA 3072，SHA-256），指纹 D819104504899D10A54844DF001F711EC9AEC524。密钥提供者 Microsoft Software Key Storage Provider；运行时读回 ExportPolicy=None、IsMachineKey=False。不尝试导出，不保证可抵御本机管理员失陷。

同一公有证书曾临时加入 CurrentUser/Root 和 CurrentUser/TrustedPublisher。无时间戳的签名样件保留未签原件的 111 字节前缀；Windows PowerShell 的 Authenticode 核验为 Valid；保留签名但改一个正文字节为 HashMismatch。撤出上述两库后，不改签名样件，复核为 UnknownError；系统消息指向证书链终止于不受信任的根。不是证书已由 CA 吊销的声明。

最终按精确指纹复读：CurrentUser/My 有；CurrentUser/Root、TrustedPublisher 无；LocalMachine 的这三库均无该指纹。保留个人证书及不可导出私钥，不保持发布信任。未调整执行策略，未向其他机器分发。

样件目录：docs/superpowers/specs/signing-pilot-20261123/。SHA-256：

- unsigned.ps1：03ED9E8B3B352CC8C292084623D6B6985924777413483575B9CD5D6BA0F0EAE8
- signed.ps1：64C352D9ABDA5B4901733B41A47B1CE69F28EB16B2E62C892816BA8329AFB837
- tampered.ps1：9D7DCDB06FBC5EF1D2A0EBC492BF506CC8486A041B4BD851296F8A9B111ED98A

该结论仅覆盖当前用户的签名验证和本地撤信；不代表长期渠道已部署、脚本加载成功、其他机器已信任或 W-18 已获准。
