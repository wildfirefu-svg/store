# e130 / r54 §2 费用三项定向复核

日期：2026-10-29（Asia/Shanghai）。角色：独立工程分项审核。本文件供主裁定引用，不是 USD50、凭据使用或真实发送授权；不改共享索引与 decisions。仅复核 r54 留下的输入计数依据、原始 usage 留证、provider/endpoint 配对三项，已认可发送机制不重开。

## 1. 结论

**原始 usage 留证通过；HTTPS provider 主机配对通过原错域反例；UTF-8 字节计数已实现，但计费 token 上界的适用依据仍未补齐。** e130 的5/5证明这些代码路径的正例，不单独证明两家服务端的输入计费上界。建议保留 `PAID_SEND_NOT_READY`，将本地剩余工作限于 r54 §2①的模型/输入/包装计数依据；是否另有主裁定事项，以主裁定为准。

独立运行当前费用测试 **50 passed / exit 0**，命令与解释器见 [run-meta.json](codex-review-20261029-e131-budget/run-meta.json)，完整输出见 [pytest.stdout.log](codex-review-20261029-e131-budget/pytest.stdout.log)。没有执行真实 provider 请求、DNS、socket、密钥读取或旧数据写入。网络 guard 在导入费用模块、构造 opener 之前安装，探针 `network_attempts=[]`；pytest 子进程也独立安装 guard。

## 2. 已关闭：usage 按 call_id 持久留证

`_persist_usage` 在映射后、结算/未知维度停止前，写入 `<ledger stem>.usage_audit.jsonl`。最低 HTTP opener 替身返回已知 token 数、`cache_creation_input_tokens=9999` 和嵌套未知维度 `future_dimension.amount=17`，审计行完整保留值，call_id 与结算一致；结算仍 estimated 顶格并持久停止。没有将对话或占位认证值写入该审计行。原 r54 §2②“只有字段名、数量丢失”的缺口关闭。

证据：[probe-result.json](codex-review-20261029-e131-budget/probe-result.json) 的 `usage_audit`、[探针源码](codex-review-20261029-e131-budget/review_probe.py)。此结论不扩展为任意崩溃时点的 fsync/原子性或任意不可信响应的秘密扫描保证；本轮没有这些新增要求。

## 3. 已关闭原反例：HTTPS provider 主机配对

构造时拒绝 HTTP、DeepSeek+Anthropic主机错配、未支持 provider；认证 Request 只在通过检查后构造。r54 §2③的 `http://wrong-provider.invalid/collect` 原反例关闭。不再要求通用代理、OAuth 或证书体系。

目前配对表冻结的是协议与 hostname，未限定 path/port。专用构造探针显示 `https://api.deepseek.com:4443/unfrozen/path` 和同主机任意路径可构造；没有发送。此项不据此反推已修的错域检查失败，真实预算授权/执行配置仍须明确最终完整 API URL（含路径、端口）；以该已审配置固定本批，不应把“主机白名单”写成“所有完整 endpoint 均已逐项批准”。凭据只看必要头名、不校验实际值是离线占位设计，真实凭据有效性继续外部待验。

## 4. 剩余原要求：字节长度不等于已经验证计费上界

`_input_upper_bound_tokens` 现在确实返回实际发送 JSON 的 UTF-8 字节数，键名、值、JSON标点都在其中；Unicode 探针的函数值与 wire body 都是119字节。长键漏计已修，不应退回旧字符计数。顶层形状白名单和消息字符串限制也已经存在。

但当前依据仍只是函数 docstring 声称“任何 tokenizer 的 token 必须覆盖至少一个字符，所以 tokens≤characters≤bytes，对任意 tokenizer 成立”。这一通用推理不能作为证明：字节级分词不要求每个 token 对应完整 Unicode 字符，模型也可能在服务端添加消息/工具模板与特殊 token。即使某个 byte-level tokenizer 对其**实际输入字节串**具有 token≤bytes 的性质，也未证明 provider 实际计费输入就是这个 REST JSON 字节串。

当前函数不使用 provider/model，未指定两家冻结模型的 tokenizer/模板或包装余量。`TOKEN_COUNT_BASIS` 只出现在 docstring；测试检查该字符串存在并自比较字节长度，e130 S1同样没有调用实际 tokenizer 或验证服务端模板。因而本轮能确认“按字节计数”，不能确认“计费 token 不超过该值”。**本审核没有实际 provider token 数，未观测到超支，不把证据缺口伪装成已发生费用损失。**

主审核另行核对官方工具包装材料后，本分项补了纯离线最小工具形状：`claude-sonnet-4-6`、一条 user=x、一个 name=x/description=x 的 object-schema 工具，当前形状检查通过，函数输入界只有 **199**，见 [tool-bound-result.json](codex-review-20261029-e131-budget/tool-bound-result.json) 及 [源码](codex-review-20261029-e131-budget/tool_bound_probe.py)。此处只独立证明199字节及形状通过，不把官方文档值伪装成实际API测量；主裁定负责记录其独立读取的官方包装值/链接并完成对照。本轮并未向该模型发请求。

最小后续：只针对本预算实际选定的两家模型及输入形状，给出可核验计数或有依据的保守界与服务端包装覆盖；未覆盖的模型/形状门前拒绝。可继续使用 UTF-8 字节作为已证明适用部分的界，但须补适用条件与包装依据，不能仅改单位后继续声称适用于任意 tokenizer。无需建设通用 tokenizer 平台、扩大调用样本或重跑已关闭项；官方资料/离线 tokenizer 与固定模板材料可先做，真实请求与凭据仍不得在授权前使用。

## 5. 身份与验证边界

核对 e130 当前原件 SHA256 为 `3361e8ab719733de5a32d40416a8c7f5966f6864738cac25065e5fc298dc6005`，与用户摘要一致。费用源码 SHA256 `2b40ce22d8784ab53555523218040e6d824b087b342a4a78b511628d61a94961`，测试 SHA256 `753ff042d83aa7a13b279db2e4087f14e45966aea47b0a870d2e775a531a70c9`，三文件在探针及测试前后相同；只证明列明三个文件，不证明整个工作区不变。本分项没有复核全部230个引用。

探针与测试仅写入独占目录 [codex-review-20261029-e131-budget](codex-review-20261029-e131-budget/)。pytest 使用 `-B`、禁 cacheprovider、清空 addopts、专用 basetemp、禁自动插件，移除 `PYTHONIOENCODING`。本轮没有重跑 e130 原生产者脚本（其原脚本使用系统临时目录并独占创建已存在证据），通过当前测试与本轮自建受 guard 探针独立复核。
