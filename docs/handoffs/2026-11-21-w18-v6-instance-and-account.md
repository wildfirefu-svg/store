# ADJ-20261121-001 — W-18 v6：实例终态未证，机主先停

日期：2026-11-21（Asia/Shanghai）。本条回应 008 的 v6 送审，仅替代其下一步要求。限定只读技术审核，无执行票，不恢复 goal。

**身份。** 独立复算 v6 合同 23,779 B / 45380CE06D66547315B43E0E5FC538A10D6DDB83B5C8A1D1B436A31918A72A72；账号申请 6,724 B / 191FEDE52DE23F09557899C0D7C53B7138B01A756D21A4CC8A89B2B01D8D5153；MANIFEST 2,119 B / F0ED1F3C9A2E6AC569218790D3B4288302B8F6712DDAAC1C0625C6D133AE8F18，当前所列 provision 文件名正确。接受当前身份，不以现件证明前一版本仅有一行差异。

**合同。** 受理分阶段文件集合、外部批准值绑定同一写入缓冲区、先由观察端核令牌再 ACK 降权的设计方向，不等于 v5 源码已实现。ACK 的等待上限须覆盖整行实际读取，不仅是首次等待；无完整确认不得降权或创建子进程。

**§4.3 的答案：否。** IgnoreNew 约束同时运行，不阻止前一实例结束后又运行一次。反例：目的 GUID 完成后，另一个短实例在两次采样之间启动、退出并同样返回 0。下一次观察到实例集为空、最近结果为 0、时间窗匹配，之后静默 3 秒，也不能排除该结果属于后者。任务级 LastTaskResult 不是 GUID 级结果；见 [Microsoft RegisteredTask.LastTaskResult](https://learn.microsoft.com/en-us/windows/win32/taskschd/registeredtask-lasttaskresult)。四门只作交叉旁证。分别记录探针控制通道结果、目标 GUID 生命周期、调度器实例终态；最后一项无实例级关联证据记 null/未证，整体不报 0。可提交只使用已有、可按同一实例与动作匹配的终态证据的合同；若不可得，保留未证。不开启日志、不预认任意单一事件即验收。

**账号票：先停。** 不授权机主、其他管理员或 Harness 执行 v6 §3 任一分支。机主不是缺席的审批人，问题在读回合同本身：本机只读查询 Win32_UserAccount 类结构得到 PasswordChangeable、PasswordExpires、PasswordRequired，未定义 PasswordExpired。票 §3/§4 读取 PasswordExpired，§5 却要求值明确为 False；缺值不能冒充 False，PasswordExpires 也不是同义项。另见[微软类定义](https://learn.microsoft.com/en-us/windows/win32/cimwin32prov/win32-useraccount)。组枚举 SilentlyContinue 可把未能枚举误作不是成员；不得在失败后自动移组。名称冲突只能停，不能改名续办。永久不过期并非取得 SID 的必要条件，不予默认批准。

**唯一下一步。** 保留 v6 原件，只准提交一份具名勘误：用可验证途径分别读回所要求的账号状态；组枚举不完整即未证；固定本机账号和创建者身份、首败即停、不改组或自动修复，不收集凭据。默认遵循机器口令政策；如确需例外另请机主决定。同步列出“探针成功但实例终态未证”的示例。无需为了写勘误而先创建账号或启用日志；如无可用证据可直接停等，无需轮询。账号、阶段 0/1、阶段 2、部署、探针及 W 均须各自另裁，不连签。未运行送审代码、未建账号、未触碰策略、运行根或既有回执；四书总目标未验收。
