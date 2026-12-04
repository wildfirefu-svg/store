# Round 48 / e125 费用发送分项复核

日期：2026-10-29（Asia/Shanghai）。范围：续接 [e124 §2](2026-10-28-codex-e124-adjudication.md)，核对当前 `scripts/p081_budget_gate.py`、`tests/test_p081_budget_gate.py`、e125 电池及其归档 producer。此文件是工程审核，不是预算或凭据使用授权。

## 结论

**PARTIALLY_REPAIRED / PAID_SEND_NOT_READY。** 认可已新增真正的 urllib 请求构造、UTF-8 JSON 序列化和响应 JSON 读取；普通 DeepSeek/Anthropic 两字段 usage 映射已实现；system/tools 的字符串值已计入；transport 异常及多尝试违约后，同一个 sender 对象拒绝继续发送。旧结论“完全没有具体 HTTP 函数”已被这些源码替代，不再沿用。

独立聚焦 [41 passed / exit 0](codex-review-20261029-r48-budget/pytest.stdout.log)，[命令记录](codex-review-20261029-r48-budget/pytest.meta.json)。这些正例不能推出实际最低层仅发一次、完整输入费用上界或跨恢复停止保证。

## 已复现的剩余问题

1. **一次 urlopen 不等于一次 HTTP 尝试。** `http_transport` 第105–115行使用默认 `urllib.request.urlopen`，保留默认重定向处理器。使用实际 urllib 请求/重定向/错误处理链，仅替换最低 HTTPS I/O，构造 302 后 200：一次 transport 产生 **POST + GET 两次请求处理**，仍正常返回 usage，没有第二次预留。此处没有证明第二个 GET 会产生模型费用；已经足以否定“所有实际请求含重定向都受一次门控”的声明。应在本批传输实现禁止重定向并返回明确异常，保留冻结 endpoint；不需要增加新重试框架。

2. **完整输入上界仍不成立。** 第614–631行只数字符串值，跳过字典键、数字及包装；`build_payload(**extra)`仍开放 tools 等形状。离线构造正常 tools/function/parameters/properties 结构，属性名含100000个 `x`：发送体100219字节，算法只算 **27**，在冻结输入上限100时仍到达 transport。这个反例没有真实 tokenizer 测量或账单，不把字节数直接当精确 token 数；但被接受的工具定义存在任意长未计输入，字符值求和不能称完整保守上界。system/tools字符串值漏计修复保留认可。应按本批实际形状限制可接受字段和内容，采用经校验的 provider 计数/安全上界，包含 schema 键及消息包装；未支持形状在门前拒绝。单个 Unicode 字符等于或大于一个 token 的通用保证也没有由当前测试建立。

3. **原生 usage 的新增计费维度被静默抹掉。** `map_usage` 第75行直接丢弃 provider，只取两字段；额外 `cache_creation_input_tokens` / `cache_read_input_tokens` 虽暂存于返回字典，却未参与结算，也未保留到最终账本。探针返回 Anthropic 形状 input=1/output=1/cache_creation=10000：账本仅记录1/1及 `estimated=false`。此探针是合成响应，不是实际账单或当前费率认定。它证明当前映射会将包含未解释计费维度的响应标成准确结算。若本批明确禁止缓存/扩展计费，应在 payload 与 usage 两端拒绝或暂停；若允许，就按获准时核验的 provider 计费口径处理并留原始 usage。DeepSeek completion 中已经包含的 reasoning 不应再凭字段重复相加；选择的模式和字段语义须明确。

4. **停止只存在于 Python 对象内。** 第590行每次构造都恢复为 None；`start_new_batch(note)`不记录 note。一次 transport 报 attempts=3 时，当前对象确实停止，账本只计单次未知顶格；关闭 gate、在同一账本新建相同 phase sender后，不做显式新批确认即可再次发送。探针保存了前后账本。未知多尝试责任因此未跨重启延续。最小修复是在该批账本持久记录停止/待核原因并在恢复时重建；明确新批确认留痕后才能解除。无需通用分布式恢复系统，未知额外费用不能仅因重建对象而消失。

## 具体 HTTP 的实用边界

目前请求只带 Content-Type；没有读取或注入本批 provider 身份所需的 Authorization、x-api-key / anthropic-version 接口。项目现有 `claude_api.py:181–225` 明确使用相应头。无需在获准前读取任何真实 key，但实际发送函数至少应支持离线注入占位认证头并校验 provider/endpoint 配对，且不得将其写进账本。当前 fake-opener 测试只验证 Content-Type；尚不能称为可直接用于两家实际执行的完整路径。

当前明确新增的是单次发送函数，外部逐次调用可产生独立预留；未见本批实际网络重试执行流程。真实调用前应让将采用的重试流程使用同一个最低层替身验证每次预留/唯一ID/暂停，不能仅依赖 transport 返回 attempts。上述要求局限本批，已认可的 ID、恢复证据核验、同对象串行和 system 字符串值计入无需重做。

## 复现与操作边界

[探针源码](codex-review-20261029-r48-budget/probe.py)、[结果](codex-review-20261029-r48-budget/probe-results.json)、三个专用 JSONL 账本记录上述反例；源码SHA256 `491b899c8827e4b0f2147e81fd1a2ca68e71fe3b955ba25ce92f026f9fefde1c`。

首次重定向探针配置有误：BaseHandler 未替代默认 HTTPSHandler，导致对保留域名 `offline.invalid` 的 DNS 解析尝试失败。已如实保留 [失败记录](codex-review-20261029-r48-budget/first-probe-failure.md)。纠正后的探针在构造 opener 前安装 deny-DNS guard，并用 HTTPSHandler 子类替代实际 I/O；全部复现成功，无 provider HTTP、真实凭据或费用。不能把这一范围表述成“本轮零网络尝试”。未触碰产品源码、生产库、冻结历史或共享裁定索引；未操作 goal。

USD 50与212次上限仍是待用户批准的计划。此分项审核没有批准费用、凭据、生产执行、提交推送或最终验收；上述本地准备完成前，不认可“费用门已就绪”。
