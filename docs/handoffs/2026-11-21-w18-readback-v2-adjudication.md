# ADJ-20261121-005 — W-18 读回 v2 静态复审：不签创建票
日期：2026-11-21（Asia/Shanghai）。本条只更新 004 的文本准备范围，所有历史票与现场边界不变。
对象：v7/2026-11-21-w18-readback-v2-review.md。整件 SHA-256 B9EDAB94AF91960B8A8BECC77370A969DBF048BE0E73BDE3951A99050F876AAA。唯一 PS 围栏第 17–654 行按 LF 连接、末行不另加 LF：32,420 B，Parser 5,733 tokens / 0 errors；若多计一个尾 LF 则为 32,421 B，不混用。认可实际 Add-Type 调用、ABI 检查前置及报告与退出码分流的静态改动；未编译或调用正文，不能据此认定正常路径可用。

**裁定：拒绝执行本版；不先建账号，不发阶段 0/1。** 以下行号均指上述 Markdown：
1. **P8 释放后仍读取指针。** 第 498 行后 PtrToStructure 只复制了 IntPtr 数值；第 508–514 行 finally 释放返回缓冲，第 530–540 行才从 usri4_user_sid 构造 SecurityIdentifier。不能依赖已释放内存恰好没变，外层 catch 也不是生命周期保证。须在缓冲有效且 ABI 已核对时将白名单标量与 SID 转成独立托管值，再由 finally 唯一释放；释放后不得解引用任何原指针。不解引用口令字段。
2. **正常账号的类型判据取错对象。** 第 394 行用 LocalUser.SIDType；本机只读属性枚举无此属性，有 SID/ObjectClass。取已唯一绑定的 CIM 行的 SIDType、LocalAccount 和 Domain，和 LocalUser.SID、九键回执 ACCOUNT_SID 逐项比；缺失为 unproven，已知不等才是 mismatch。第 462–468 行把 ADSI 布尔状态送入 Get-StrictInt，后者不能解析布尔 True/False 为整数；按提供方实际类型分别严格处理布尔与 0/1，不让 null 变为零。
3. **P13 仍不能证明是本次创建。** 回执 ACCOUNT_SID 只验格式和回显；CREATOR_PROCESS_ID 只验正数，Windows SessionId 相等不是同一个 PowerShell 进程。限制目标为固定本机 w18runner；绑定真实提升身份、当前宿主 PID 与创建进程身份/开始时间、创建时刻及成功结果，将回执账号 SID 与实测 SID 比对后再定 P13。读到 JSON null 必须未证：当前第 283、288、329 行对 null 可能跳过整个键检查。传入的文件和摘要不能互相自证：未来机主执行票须明确回执排他落点、产生/传递方式和保护边界。
4. **逐门不能借整体结果掩盖漏证。** P7 不能只看一个 flags 位而略去申请中 LocalUser/CIM 的 PasswordRequired；P10 不能在本地组枚举失败或成员无 SID 时仍因“集合没看到管理员”报 pass。P11 的 uint32 永不过期哨兵是 4294967295，不是转为 Int64 后的 -1；P11/12 缺失须报告 null，信息值不作门。

**唯一下一步：** 在已有 v7 目录仅新增一份 `2026-11-21-w18-readback-v3-review.md`（唯一 PS 围栏，旧稿不动，不新建目录、不改清单）。随稿给出缓冲生命周期及固定主体/同一进程的行号，并列出正常、回执 SID 不同、同桌面不同进程、JSON null、组枚举失败的预期报告和退出码，标为静态推演。不得实跑、加载类型或用另一个账号试验。复审通过前机主无需操作。部署四参数与 74 的范围继续按 004，不启日志，不签编译、部署、探针或 W，不恢复 goal，不代表四书验收。
