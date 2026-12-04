# P1 外部交付渠道候选：Windows Installer（MSI）纸面审查

2026-11-25。响应机主提名（本轮 m03790）与 [ADJ-20261125-004](../../handoffs/2026-11-25-w18-p1-channel-paper-adjudication.md) D1 的重启条件（出现可核验的新交付渠道）。

**性质**：只读纸面审查。不是批准，不是执行票，不改变任何既有授权。未制作、未签名、未提取、未安装任何 MSI；未启动安装服务；未落位；未加载父子脚本；未消费 011；未改动任何策略或 ACL。

## 0. 审查口径

- 唯一问题：MSI 作为 P1 的外部落位渠道，能否满足 ADJ-004 D1 所要求的「获审的完整构建与交付链」——构建输入、产物、签名身份、受保护位置、加载时身份，全链可核验。
- 只做静态推演；凡须实际安装才能观测的，记「未测」，不以推断充证据。
- 不评价 MSI 工程实现细节的优劣。链路不成立时，不进入实现讨论。

## 1. 现场只读事实（均可复算）

| 项 | 值 |
| --- | --- |
| 操作系统 | Windows 10 专业版，10.0.19045 |
| `msiserver` | 存在；Stopped / Manual（同轮 `Appinfo` = Running / Manual） |
| `C:\Windows\System32\msiexec.exe` | 69,632 B / `D53E90AF814F61E09BFF87A883A3B0DCB7DCF883F17A2425A62A2D4B5A9407FB`；5.0.19041.4651；Authenticode Valid，`CN=Microsoft Windows` |
| `C:\Windows\System32\msi.dll` | 3,363,840 B / `4C181F8EFC26565DCC7ABAE73FAB76F22FD3C7637C23C890E5A05B87D4D4DF5F`；5.0.19041.7181；Valid |
| WindowsInstaller COM | 已注册，CLSID `{000C1090-0000-0000-C000-000000000046}` |
| 外部打包工具链 | `candle.exe` / `light.exe` / `wix.exe` 均缺席；`C:\Program Files (x86)\Windows Kits` 缺席 |
| UAC 策略 | EnableLUA=1；ConsentPromptBehaviorAdmin=**0**（不提示即提升）；ConsentPromptBehaviorUser=3；PromptOnSecureDesktop=0；FilterAdministratorToken=**1** |
| 当前令牌 | `WIN-EEP6N48S43B\Administrator`（RID 500）；`BUILTIN\Administrators` 为 deny-only；Medium 完整性 |
| MSI 策略 | `HKLM\...\Policies\Microsoft\Windows\Installer` 与 HKCU 同名键均缺席；DisableMSI 未设 |
| 安装缓存 | `C:\Windows\Installer` 存在；O=BA、G=SY、D:PAI，WD 仅 `0x1200a9`，SY/BA FullControl |
| P1 目标 | `C:\Program Files\w18-owner-bootstrap-20261121.ps1` 不存在 |
| 011 票 | [2026-11-21-w18-owner-account-once-ticket.md](../../handoffs/2026-11-21-w18-owner-account-once-ticket.md)，2,856 B / `a37de01b53bfc100a6e0c7f252c6340fd07498fcfb9723804af68c7b284c918c`，mtime 2026-11-21 16:46:00，未消费 |

## 2. M2 五腿逐项对照

| 腿 | 能否满足 | 依据 | 判定 |
| --- | --- | --- | --- |
| 1 构建输入 | 条件性可以 | MSI 是表数据库，不是编译产物；本机无 WiX/SDK，但 in-box 的 WindowsInstaller COM 可脚本化建包，「构建」退化为声明式表写入，不存在编译器信任根 | 优于自建 .exe；前提是逐表人工审阅 |
| 2 产物 | 可以 | 全表可导出、可钉 64-hex、可按表逐项比对；审阅面是数据而非不透明二进制 | 可核验 |
| 3 签名身份 | 不满足 | 无代码签名证书；`msiexec` 安装时**不校验**包签名；未签名包在提权环节显示未知发布者 | 与 .exe 路线同一缺口 |
| 4 受保护位置 | 名义可以，本机实质削弱 | Program Files 继承 ACL 已使 BU 仅 RX，且由 SYSTEM 落位，落位后 Medium 不可写；但 BA=`0x1301bf`（Modify），且本机可静默提升（见 H1），ACL 不是独立屏障 | 不足以单独成立 |
| 5 加载时身份 | 不满足 | MSI 不能给载荷文件签名；落位的 `.ps1` 仍未签名，RemoteSigned 下加载仍被拒（D2 未变）；「实际加载字节＝批准字节」仍无加载点强制 | 未解 |

## 3. 相对自建 .exe 的增益

- **G1 无编译器信任根**：打包者是 in-box 且微软签名的 `msi.dll` / `msiexec.exe`（两者本轮验签 Valid）。此前 F1 卡在「构建信任根」，MSI 把这一步变成声明式数据写入，理论上可解。
- **G2 产物可审计**：`.msi` 可全表 dump，审阅对象是表而不是机器码；哈希钉定之外还能做语义比对。
- **G3 写入者受信**：`msiserver` 以 SYSTEM 落位，安装即带最终 ACL，没有「Medium 先复制、事后 icacls」的窗口。

## 4. MSI 引入或放大的风险

- **H1 静默提升（本机既有属性，被 MSI 放大）**：ConsentPromptBehaviorAdmin=0 与 FilterAdministratorToken=1 并存，且当前账号是内置管理员。推演：以本账号运行的 Medium 进程可无弹窗取得提升上下文。后果：任何 Medium 代码都能驱动 SYSTEM 安装，「机主是唯一提交者」「人工确认门」在本机缺少强制力。**未实测**。
- **H2 包级 TOCTOU 的爆炸半径变大**：校验 `.msi` 与 `msiexec` 读取之间，Medium 进程可换包；换掉的包由 `msiexec` 以 SYSTEM 解释，`CustomAction` 可执行任意代码。对比：换掉未签 `.ps1` 在 RemoteSigned 下反而不可执行，载荷失效但无害。
- **H3 安装不是「落一个文件」**：还会写 HKLM Uninstall 项、`C:\Windows\Installer` 缓存副本、安装日志与回滚状态；超出既有「唯一写入面」纪律，且缓存副本成为第二个不受控来源（修复/重装从缓存取）。
- **H4 通用执行器**：同一 `.msi` 哈希不约束行为语义；只要表内存在 `CustomAction` / `Binary`，它就是 SYSTEM 任意代码通道。审阅必须证明二者为空，而不能只说「我们只放了一个文件」。
- **H5 MsiLockPermissionsEx 非必需**：Program Files 继承 ACL 已足够；引入该表只增加审阅面。本审查不建议使用。

## 5. 与既有裁定的关系

- **D1**：MSI 属于「可核验的新交付渠道」候选，本审查即其纸面答复；结论是链路仍不成立，故不构成重启执行的条件。
- **D2**：载荷加载仍被 RemoteSigned 拒；本轮不改策略、不补签、不换位置；两件加载结果仍记未测。
- **D3**：若将来 MSI 载荷包含 011 固定父子正文，则提交 `msiexec`（含 `/a` 提取与失败返回）即消费整张 011；若只交付 P1 引导器，则不属 011 写面，须另取 M2 票。当前两者都不做。
- **D4**：机主保管批准值；但 H1 说明本机「人工唯一提交」缺乏强制力，是否另设独立核验主体需另裁。

## 6. 结论

MSI 在构建输入、产物、写入者三条上优于自建 .exe（G1–G3）；但 M2 五腿中，签名身份与加载时身份不满足，受保护位置在本机实质削弱，并新增 H1–H4。

**判定：MSI 作为 P1 外部交付渠道，当前不满足 M2 条件。** 它不是「差一点」：与 .exe 路线缺同一块（签名身份），多一块（载荷加载），并额外引入 SYSTEM 级爆炸半径。

并列必要条件（缺一不可，且均不在本轮授权内）：

- **N1** 取得可核验的代码签名身份；提交前对 `.msi` 做签名与哈希双验。因 `msiexec` 自身不验签，验证必须由独立只读在提交前完成。
- **N2** 解决载荷加载：签名载荷，或经裁定的策略变更（D2 未解）。
- **N3** 裁定 H1（静默提升）与 H3（授权根外写入）是否可接受；若不可接受，MSI 路线关闭。
- **N4** 明确 011 分层与「提交即消费」的边界（D3）。

## 7. 未做 / 未测

- 未制作、未签名、未 `/a` 提取、未安装任何 MSI；未启动 `msiserver`；未创建目录；未落位。
- 「静默提升」「安装是否弹窗」「安装写入面清单」均为推演，未实测。
- 未读取 `C:\Windows\Installer` 内容；未改动任何策略或 ACL。

## 8. 待裁

- **Q1** MSI 路线就此关闭，还是保留为「待签名身份」的条件候选。
- **Q2** H1（本机静默提升）是否单独立项处置——它独立于 W-18，影响所有「受保护位置」论证。
- **Q3** 若保留，N1–N4 的提交顺序与票种。
