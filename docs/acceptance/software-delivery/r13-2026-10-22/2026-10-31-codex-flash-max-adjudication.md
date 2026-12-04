# DeepSeek 最新 Flash、思考模式与模型最大限额实施裁定

日期：2026-10-31（Asia/Shanghai）。角色：Codex 工程实施与定向验证；不是最终人工验收。

## 1. 来源、结论与替代范围

用户本轮明确要求：“推理使用DeepSeek最新的Flash模型，开启思考模式，不管是上下文还是输出，都要按模型最大”。按此要求直接实施源码配置与离线验证。

**采用官方 canonical ID `deepseek-flash`，显式开启 thinking，采用官方最大上下文与输出上限。** 本文件替代 [e136 裁定](2026-10-31-codex-e136-adjudication.md) §5 第4项“优先非推理/16384”的后续配置方向，以及对应默认配置的现状描述；不撤回 e136 真实调用事实、质量缺口、交集勘误、档案复用与跨入口未覆盖结论。旧裁定和原证据保留。

## 2. 官方依据与准确含义

| 项目 | 本次绑定 |
| --- | --- |
| 请求模型 | `deepseek-flash`；核对日当前版本 DeepSeek-V4.1-Flash-1017 |
| 思考模式 | `thinking={"type":"enabled"}`，不依赖省略参数后的默认行为 |
| 上下文容量 | 1,048,576 tokens，输入与生成输出共享 |
| 输出上限 | `max_tokens=393216`（384K），包括推理与可见正文的生成预算 |
| 推理强度 | 未另加 `reasoning_effort`，使用官方默认 high；“最大上下文/输出”不改写为另行要求最大推理强度 |
| 费用门冻结单价 | 输入0.3／输出1.2 USD每百万tokens，按峰时cache miss保守计算 |
| 单次保守预留 | `(1048576×0.3 + 393216×1.2)/1000000 = 0.786432 USD` |

来源：[官方模型与价格](https://api-docs.deepseek.com/quick_start/pricing/)、[Chat Completions字段与上限](https://api-docs.deepseek.com/api/create-chat-completion/)、[官方上下文整数元数据](https://api-docs.deepseek.com/quick_start/agent_integrations/codex/)，核对日期2026-10-31，摘要见 [official-model-basis.json](codex-review-20261031-flash-max/official-model-basis.json)。没有执行官方网页中的安装脚本或配置指令。

API没有需要另发的 `max_context_tokens` 字段；使用模型完整上下文能力，不补造参数或填充输入。不能先塞满1M输入再额外生成384K；实际生成还受剩余上下文、服务端终止和网络状态约束。上限不保证每次生成满额，也不是质量或准确率证明。

## 3. 已实施的具体范围

1. `deepseek_profile.py` 为产品与验收路径提供共用的模型、上下文、输出及费用常数；`config.py` 默认改为 Flash/enabled，`.env.example` 同步说明。其他provider的通用 `MAX_TOKENS=16384` 未提高；显式选择其他模型的旧实验不追写为Flash。
2. `claude_api.py`：Flash同步与流式请求统一显式enabled/393216。同步None/enabled/auto均保留Flash，不再由auto切换旧Reasoner；显式disabled在同步入口发送前拒绝。Flash流式配置覆盖旧通用8000/16384输出值及disabled环境值。本机有效默认捕获见 [effective-defaults.json](codex-review-20261031-flash-max/effective-defaults.json)。
3. 实际流式入口的默认DeepSeek URL原来缺少 `/chat/completions`；针对Flash补全，已有完整路径不重复追加。离线测试同时捕获真实Request路径和请求体，不只测常数。
4. `BatchHttpSender` 增加Flash来源/形状覆盖，构造及发送前绑定模型最大额度、保守费率与enabled思考，模式缺失/禁用/额外字段及额度/费率漂移拒绝；仍先逐次预留再发送，预算不足拒绝，不放开隐式重试或服务端工具。Flash不再沿用“1M tokens数字等于1MiB JSON”限载；token总窗口由provider校验，费用仍预留完整窗口。其他旧模型的本地字节限制不改。该变更不是声称已本地精确计算输入token数。
5. `p081_exec_runner.py` 默认改用同一Flash模型/最大输出/费率，默认使用独立的 `p081-flash-max-*` 路径；非法Flash组合在读取凭据前拒绝。每次正常明细新增requested/response model、thinking、输出上限及真实finish_reason，缺失仍留空，不臆造stop。旧112次调用及费率、账本、质量记录不重算或覆盖。新采样字段不等于完成e136全部质量整改。

本次未修改 `.env`、生产KB、节气表、冻结历史、原验收账本、安装包或Harness模型自身配置；没有启动/恢复goal、真实付费调用、Git提交或推送。源码修改需重启源码服务后加载；旧r66安装包未重建，不能继续称其已包含这些运行时代码。

## 4. 验证与范围

- 最初13个配置/发送反例均失败；另分别复现流式错误路径、Flash输入被1MiB JSON限制拒绝。日志保留在 [本轮验证目录](codex-review-20261031-flash-max/)。
- 最终聚焦：`tests/test_deepseek_flash_profile.py`、`tests/test_claude_api.py`、`tests/test_p081_budget_gate.py`，**86 passed，exit 0**。覆盖实际同步/流式请求捕获、长消息保留、超过1MiB的Flash载荷、真实费用预留与结算的离线替身、非法模式/限额/费率、预算拒绝，以及runner明细采样。
- 改动Python文件ruff检查通过；runner帮助入口与费用门直接脚本导入检查exit 0。详见 [verification-complete.json](codex-review-20261031-flash-max/verification-complete.json) 及日志。
- 对本轮前后保存身份的节气表、生产KB及原P081账本三文件核验一致，见 [protected-check.json](codex-review-20261031-flash-max/protected-check.json)。这是三文件限定检查，不是全工作区/全部证据审计。
- 本轮只做离线替身请求；未证明provider实际接受满1M上下文或完成384K输出，未证明空正文消失，未运行全量套件或Windows安装验收。

## 5. 状态、权限和交接下一步

**本项源码配置与定向离线验证：IMPLEMENTED / OFFLINE_VERIFIED。整体交付仍NOT_ACCEPTED。** e135的PRECHECK_READY仅预检维持。

用户本轮授权覆盖Flash配置实施；不把配置指令或旧批次剩余预算自动扩为新参数批次付费授权。新的真实诊断批次须具名绑定请求身份、样本/次数、输出上限、累计费用与本地凭据使用范围；本轮没有外呼。旧e136暴露的质量报告勘误、证据/引用、候选校验发布、真正archive_id复用及聊天/页面/PDF同源验收继续按其原裁定处理，不能因换模型变绿。

六官方日期冲突/323项超差、干净Windows与Add/Remove回执、正式再冻结及生产替换、P12真人与独立审核、最终接受及具名Git权限仍分别处理。后续打包必须绑定包含本次源码的全新载荷及回归证据，不能沿用旧r66载荷通过证明新配置已交付。
