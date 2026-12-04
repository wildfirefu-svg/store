# Round 54 / e128 费用发送定向复核

日期：2026-10-29（Asia/Shanghai）。范围：续接 [r48 §2](2026-10-29-codex-r48-adjudication.md)，对照 e128、当前 `scripts/p081_budget_gate.py` 和其直接测试。此文件是工程审核，不是 USD 50、凭据使用或真实发送授权。

## 结论

**PARTIALLY_REPAIRED / PAID_SEND_NOT_READY。** e128 的五项正例有相应实现，不能据此认定五项准入要求全部闭环。独立定向测试 **47 passed / exit 0**，见 [输出](codex-review-20261029-r54-budget/pytest-venv.stdout.log)及[命令记录](codex-review-20261029-r54-budget/run-meta.json)。本轮没有重复全量收口、R-08 观察或先前已关闭的 ID/锁/孤儿释放测试设计。

## 本次关闭及保留认可

- **默认重定向修复通过。** 独立使用实际 urllib 默认重定向/错误处理链，只替换 HTTPS I/O；301、302、307、308 均仅到达一次 POST 处理后拒绝，没有第二次请求处理。并非再次用上层 opener 的调用次数代替底层证据。当前 `_NoRedirect` 实现可以关闭 r48 的默认重定向问题。
- **原先长字典键漏计已修。** 100000 字符键使完整 JSON 计数超限，零预留、零 transport 调用。完整 JSON 已包含键和包装，不再沿用“仅字符串叶子求和”的旧缺陷。
- **未知 usage 不再标准确结算。** `cache_creation_input_tokens=10000` 返回顶格 `estimated=true`，持久记录停止原因；这部分处理认可，不再说 cache 维度被当成准确的 1/1 结算。
- **跨正常重启的停止和有记录恢复通过。** 关闭 BudgetGate 后在同一账本重开，sender 仍拒绝；空 note 拒绝；显式非空 note 追加 resume 记录后恢复，旧保守费用仍在账本。本轮不将该正常恢复证据扩成任意崩溃时间点的持久性证明。
- **认证头注入已实现。** 必需头名缺失拒绝；占位认证头能到达 Request 层，正常路径不写入账本。旧“没有认证注入接口”关闭。

上述结果见[探针源码](codex-review-20261029-r54-budget/probe.py)和[结果](codex-review-20261029-r54-budget/probe-results.json)。

## 尚未闭环的原要求

1. **字符总数仍不是已经证明的 token 上界。** `_input_upper_bound_tokens()` 改为 `len(json.dumps(..., ensure_ascii=False))`，但 docstring 继续断言“中文场景1字符≥1token、可证明保守上界”。r48 已明确撤回这个通用推断。独立 Unicode 示例为178个序列化字符、478个 UTF-8 字节；这不是实际 provider token 数，也不据此编造超支。当前仍没有冻结 provider/model 的 tokenizer、经核验的计数协议或覆盖消息/工具包装的安全上界依据。修复键名漏计值得认可，尚不足以宣称 token 上界成立。最小续接是为本批实际形状给出可核验的保守计数依据、处理服务端包装并对未支持形状拒绝；无需建设通用 tokenizer 平台。

2. **原生 usage 原值仍未保留。** `map_usage` 暂存 `provider_usage`，但 `BudgetGate.settle()` 不传入该值，`LEDGER_FIELDS` 也无对应字段。合成 cache 数量10000只在本探针的测试输入中存在，实际 sender 的结算账本及 batch_stop 日志只能看到未知字段名，不能恢复数量10000。当前顶格+停止是安全处理的进展，仍未完成 r48 要求的原生 usage 留证。最低要求是在本批账本关联的审计记录中保留原始 usage/未解释维度及 call_id，或者写入专用响应证据并保留哈希引用；认证秘密不进入该记录。不需要存放完整带敏感对话的 HTTP 响应。

3. **provider/endpoint 配对未实现，当前仅核头名。** `BatchHttpSender.__init__` 对 endpoint 只查非空，未检查 provider 对应的协议/主机/路径。独立反例使用 `provider="deepseek"`、`endpoint="http://wrong-provider.invalid/collect"` 和占位 Authorization；通过构造、预留及发送，真正 `urllib.request.Request` 边界包含该错误 HTTP URL 和认证头。最低 I/O 被替换，没有请求该域名。该结果否定了 e128 的“provider/endpoint/所需头配对核验”口径。应冻结本批已选择的 HTTPS endpoint 配置并在带认证头的 Request 构造前核对 provider/endpoint；不要求通用代理、OAuth 或任意自定义服务商支持。

这些是 r48 明列要求的剩余部分，不是新增完整计费框架。后续只需补这三处的定向反例与正例，无需重做默认重定向、长键拒绝、正常重启停止和认证头注入。

## 验证与操作边界

全部探针在导入 transport 和构造 opener 前安装禁止真实 DNS/socket 的 guard。默认链的最低 HTTPS handler 被替换；结果中 `network_guard_blocks=0`，没有触发真实 DNS/socket 调用。没有真实 key、provider 请求、费用、生产数据修改或 goal 操作。证据只写入本审核独占目录及此报告。

环境限制已留原始失败：`.venv` 解释器下 `urllib.request` 没有 `HTTPSHandler`，默认 HTTPS 链探针退出1，见[stderr](codex-review-20261029-r54-budget/probe-venv.stderr.log)。随后以现有系统 Python 完成同一受 guard 保护的默认 HTTPS 链探针，退出0；未修环境。47项现有聚焦测试仍使用 `.venv` 并通过，它们多用注入 opener，不能据此认定该 `.venv` 的真实 HTTPS 能力通过。不得把本轮的环境失败隐去，也不得据系统解释器的离线结果宣告安装载荷已可真实调用。

本次续接不授予预算、凭据、正式批运行、冻结/生产替换、提交推送或最终人工验收权限。真实发送授权前仍需由拟执行环境证明 HTTPS 支持，并核对届时实际计费口径；当前没有发起此类外部核验。
