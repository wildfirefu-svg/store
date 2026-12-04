# e123 / Round 39–42 费用发送路径独立复核

日期：2026-10-28（Asia/Shanghai）。受托工程审核；续接 [r96 §2](2026-10-28-codex-r96-adjudication.md)。本文件只判断该项整改与准入，不构成 USD 50 费用、凭据使用或 goal 恢复授权。

## 结论

**部分修复认可，实际付费发送路径尚未准入。** 独立运行当前 `tests/test_p081_budget_gate.py` 得到 **35 passed，exit 0**。认可空/无效 call_id 拒绝、sender 自生成非空唯一 ID、payload 内 model/max_tokens 冲突预留前拒绝、恢复入口必须确认停止以及释放证据存在/JSON/孤儿 ID 覆盖核验。这些反例已经修复，不要求重复返工。

但新增 `BatchHttpSender` 仍只向任意 callable 传递字典；它没有构成 r96 要求的一次真实 HTTP 尝试边界。输入计费上界还遗漏实际可接受字段；多尝试异常只计一笔顶格且不持久阻断后续发送。这些是本地准备缺口，不能以费用未授权解释为只能等待外部。

## 已验证依据

- [独立探针源码](codex-review-20261028-e124-budget/probe.py)；[结果及命令](codex-review-20261028-e124-budget/results.json)；[35项输出](codex-review-20261028-e124-budget/focused.stdout.log)。全部假 transport、零网络、未读取密钥。源文件运行前后 SHA-256 相同：`7a3ec4d22088c8d3f75d4815eda0635848b4ff6cd3f872c168d4885e35979e86`。
- 已读 [e123 摘要](evidence/e123-r96-s2-send-path-battery.json) 和 [归档场景源码](evidence/e123-raw/r96_gate_scenarios.py)。S4 是调用方手工两次 `send_payload`，S5 是假 transport 返回 `attempts: 3`；没有 provider 发送实现。归档源码保留原运行位置的 ROOT/.tmp 约定，本次没有运行它或访问其 `.tmp`。
- 搜索 `scripts/`、`tests/`、`claude_api.py`、`api_server.py` 及本台账 Python 材料中 `BatchHttpSender|BatchSendAdapter|resolve_orphans_file`：当前 sender 使用点为定义、单测和离线场景，未找到实际 HTTP 传输实现/入口接入。这是该已检索范围的结论。

## 剩余问题

### 1. 一次 HTTP 与重试约束仍是 callable 契约，尚非可核验发送实现

`scripts/p081_budget_gate.py:601–625` 要求注入 transport，传入 `_retry_forbidden=True` 后调用它，再从返回字典读取 `attempts`（缺失默认 1）。现实现不能限制 callable 内部的 SDK 重试、重定向或额外发送，也没有读取两 provider 原生响应并映射完整 usage 的具体代码。e123 用已经规范化的 `has_usage/in_tokens/out_tokens` 替身，不能证明真实响应的计费映射。

最小修订继续限定本批串行执行器：实现并指定实际将使用的单次 HTTP 路径，明确关闭其隐式重试，每次重试都由外层产生新 ID 并重新预留；把可替换的无网边界放在该实现的最低请求层。离线运行同一个 sender、请求构造、响应解析及重试路径，核对实际 endpoint/model、输出限制和 provider usage 字段。授权之前无需发出任何联网请求，也无需接入全部产品入口或建立通用计费平台。

### 2. 输入上界遗漏 system / tools，字符计数尚不能作为完整计费保证

`scripts/p081_budget_gate.py:532–557` 允许 `build_payload(..., **extra)` 传递任意额外字段，`_input_upper_bound_tokens` 只数 `messages[*].content` 的 Python 字符长度（或无 messages 时的 prompt）。top-level system、工具定义等可计费输入完全不在计数内。

离线探针为相同两字符消息分别追加约 10 万字符的 system 与 tools，冻结 `max_in_tokens=100`。两次返回的所谓上界均为 **2**，都到达 transport（各1次）。这里只证明实际接受的输入被完全遗漏，没有调用 tokenizer，也没有声称发生真实计费或精确 token 数。

最小修订：本批若只支持文本消息，就拒绝所有未纳入核算的字段和内容类型；两 provider 必需的 system/角色包装也必须纳入。对支持的请求形状使用可论证的保守计数或对应 tokenizer 加明确包装余量。当前注释“中文 1 字符 ≥ 1 token”没有成为提供者/模型可核验的上界证据；不要继续把同样的字符长度测试当完整计费保障。

### 3. 发现三次尝试仅登记一次顶格，异常后仍可继续

`scripts/p081_budget_gate.py:620–625` 看到 `attempts > 1` 后通过 `cancel(sent=True)` 结算单次预留并抛错。独立假 transport 返回3次尝试；单次最坏 USD 0.2，账本只登记 **0.2**；随后调用同一 sender 仍获准发送。

这不是3次真实 HTTP 或真实超支证据。它说明 e123 S5 的“违约顶格”只有**单笔**意义，无法代表所报告3次未知费用，也没有形成批次停止状态。单纯事后读取次数不能证明每次已发送请求此前都受门控。

最小修订优先由具体一次请求实现消除隐式重试。若确实发现额外尝试/无法解释的 usage，须令本批停止并保留待核费用，不得把一笔最坏当成全部未知责任，或经异常捕获继续发送。随后由真实调用账单/可核验尝试记录决定恢复，而非用假的自报次数作为安全证明。

## 恢复项与权限边界

当前 `resolve_orphans_file(..., confirmed_stopped=False)` 会在修改前拒绝；release 证据不存在、不可解析、不声明 unsent 或未覆盖孤儿 ID 都会拒绝。认可此机械核验层。未发送声明的真实性与原执行者停止仍须恢复操作方提供，不能把一个布尔值/自填 JSON 宣称为自动证明现场。未知孤儿按顶格保守处理仍是可用默认路径；本轮不新增自动探测进程或通用恢复系统要求。

上述本地问题闭环后再登记发送准入；USD 50 和最多212次请求仍需用户明确授权，212是上限。没有真实 provider 执行或费用结果，本轮不推断实际超支，也不重新确认历史价格估算为当前价格。
