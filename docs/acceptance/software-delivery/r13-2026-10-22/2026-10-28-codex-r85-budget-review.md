# Round 85 费用门独立复核

日期：2026-10-28（Asia/Shanghai）。范围：`scripts/p081_budget_gate.py`、`tests/test_p081_budget_gate.py`、e115 的适配器声明；本复核是技术意见，不授予付费、凭据、提交或验收授权。

## 结论

认可 e115 在模块范围内修复已发送后异常的未知费用释放问题：`BatchSendAdapter.send` 捕获 transport 的异常后以 `sent=True` 顶格结算；`try_reserve` 在同一 `RLock` 内计算与预留。测试文件有对应超时及双线程用例。不能据此认定真实 provider 的逐 HTTP 发送和重试边界已接入：模块明确零 HTTP，`transport` 必须注入，仓库 Python 代码搜索在生产路径未发现 `BatchSendAdapter` 调用。现有测试只传入本地 callable；未知实际 SDK 内部重试、计费字段、网络目标和调用顺序。不得把离线模拟报告作为真实调用或全产品费用封顶证据。

## 可复现的接口缺口

1. `send` 的 `expect` 可省略且只比较适配器自身 provider/model/price；它未检查传入 request 的模型、endpoint 或 max tokens，也未约束输入 token。transport 可自行选择目的地、改变参数或者内部重试，门不能逐笔捕捉其实际计费请求。真实执行必须在具体 HTTP 边界锁定配置、限制每次实际输入/输出、禁用隐式重试或将每次重试独立通过门，并验证 provider 的 usage 映射和所有计费字段。
2. `reserved_ids()` 按 call_id 全局减去历史 settle/cancel；`try_reserve` 未拒绝重复 ID。离线探针 [probe.py](codex-r85-budget-review-20261028/probe.py) 以同一 ID 顺序调用两次，transport 内观察到预留分别为 `1.0` 和 `0`，账本却有两个 reserve；同时传入 `model=different, max_tokens=999999999` 仍被 callable 接收。此反例证明当前模块允许第二次在途预留失计和请求身份未绑定；不证明任何真实请求已经发生或实际超支。运行采用全新专用目录、本地假 transport，不访问网络。
3. 单一适配器内的锁不能自动约束其他适配器或绕开接口的发送者；`resolve_orphans(policy="release")` 可释放未知孤儿，必须在真实批次执行流程中禁止无可核实未发送证据的释放。`recover_stale_lock` 只返回说明并删除锁，调用者须对确认依据及恢复事件持久留证。

## 边界与下一步

完成真实批次的专用发送路径及离线边界测试后再审核运行就绪；包括唯一 call_id、传输和重试一一对应预留、拒绝不一致模型/endpoint/价格/token 上限、缺失或异常 usage 顶格、超时后不得释放、崩溃恢复和跨发送者排他。真实发送仍须用户明确预算和密钥使用授权，及执行时核对实际模型与价格。没有调用 provider，未读取密钥、未修改生产代码或历史冻结材料。
