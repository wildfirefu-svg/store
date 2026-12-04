# e130/e131（Round56–57）定向复核裁定

日期：2026-10-29（Asia/Shanghai）。角色：受托工程审核。依据：用户提供的新现场、当前源码和直接 producer、e130/e131及本次独立验证，续接 [r54裁定](2026-10-29-codex-r54-adjudication.md)。本文件仅替代下述完成状态；旧裁定和证据保留。认可修复已实施，区分“未实施”与“已实施但尚未达到准入条件”，不沿用r54时点的待办清单冒充当前状态。

## 1. 总裁定

**确认新增修复，关闭原始usage留证、HTTPS主机配对、API计划路径、引擎/依赖身份新增部分和古籍绑定方向；仍不能改判全部本地通过。** 当前状态保持 **PAID_SEND_NOT_READY / PRECHECK_NOT_READY / EXECUTION_NOT_AUTHORIZED**，原因限于下述已有要求中的实证缺口，不新增全面计费平台或旧七节迁移任务。

| 事项 | 已确认更新 | 尚未通过 |
|---|---|---|
| 输入计数 | 客户端JSON确已改按UTF-8字节数，键/值/标点均包含 | 客户端JSON不是provider实际完整计费输入；工具系统提示存在文档支持的漏计反例 |
| usage留证 | 原始值及嵌套未知维度按call_id落盘，保守结算/停止保留 | r54该项关闭，不再返工 |
| provider配对 | HTTP/错主机/不支持provider门前拒绝 | 原错域缺陷关闭；实际批完整URL仍须随执行配置冻结 |
| 候选工具 | 语义与身份分报、坏DB/坏JSON部分负例、API目标统一、依赖登记、古籍留原链均已有实现 | 默认自哈希矛盾未除，失败行/摘要可绿，有效大运及真实差异生成未贯通 |
| Windows | 沿用r54主要材料审查通过 | 不重开；干净机回执仍待外部，小修按原裁定随材料更正 |

本轮独立费用测试 **50 passed（系统Python）**、候选工具 **8 passed（仓库.venv）**，合计58项；见 [费用命令记录](codex-review-20261029-e131-budget/run-meta.json)、[候选结果及命令](codex-review-20261029-e131-phase8/review-results.json)。e130/e131的 **6个显式哈希引用匹配**，执行器/测试当前源码与归档两组绑定匹配，见 [哈希记录](codex-review-20261029-e131/artifact-hashes.json)。这不是全索引230项审计或冻结载荷/真实provider测试。费用列明3文件、候选列明18文件前后身份一致，只证明各自列明范围。

## 2. e130：两个原缺口关闭，字节计数仍缺服务端包装

[费用分项复核](2026-10-29-codex-e130-budget-review.md)验证 `_persist_usage` 在结算前按call_id写入原始usage，合成cache数量9999及嵌套未知值17均保留，且不含对话或占位认证值。原 r54 §2②关闭。配对表拒绝HTTP、跨provider主机及未支持provider，原 r54 §2③错域反例关闭。无需再修已通过的重定向、长键拒绝、正常重启停止和认证注入。

**不能接受“任意tokenizer均满足tokens≤characters≤UTF-8 bytes，因此REST JSON字节数就是完整计费上界”。** 对仅做字节合并且没有额外注入的同一输入流，字节数可以作为条件性界；但REST JSON会被服务端转换成消息/工具模板，不能把两个不同输入流等同。源码的“每个token至少覆盖一个完整字符”也不是字节级分词的通用前提。

本次补充了具体反例，不只再次要求抽象证明：当前白名单接受一份预算已选 `claude-sonnet-4-6` 的最小工具请求，函数返回 **199字节**，见 [离线payload及结果](codex-review-20261029-e131-budget/tool-bound-result.json)。[Anthropic官方工具说明](https://platform.claude.com/docs/en/agents-and-tools/tool-use/overview) 的工具系统提示表列出该模型auto/none额外 **497个输入token**，尚未包含用户消息和工具定义本身。因而仅该服务端包装已大于函数给出的界。此为官方文档与本地允许形状的对照，不是本轮实际API测量或已发生超支。官方来源与核对日期见 [来源记录](codex-review-20261029-e131/official-token-basis.json)。

下一步只补本预算两模型/允许形状的实际计费输入界：保留UTF-8计数作为客户端内容部件，明确模型、模板/工具额外token与已证余量；未覆盖形状/模型门前拒绝。若无法给出局部模板上界，可按冻结模型官方允许的总输入上限作最坏输入预留，字节数仅作本地载荷限制，不能拿未证的局部长度控制费用。费用门到阈值就停止，不为跑满212次缩小样本或虚报上界。不要求为了这项提前调用provider，也不要求通用tokenizer平台。

[DeepSeek官方说明](https://api-docs.deepseek.com/quick_start/token_usage/)同样将字符换算列为近似且随模型变化，提供离线tokenizer，并以响应usage为准；这些材料不能单独证明本项目JSON字节界。后续计数来源必须绑定实际模型和形状，不能只给口径字符串命名。

完整URL的path/port当前未冻结，归入真实批执行配置前置，不能把主机白名单说成所有URL均获批准；不据此重开已关闭的错域问题或新增通用网络安全工程。当前50测试与最低I/O替身都被DNS/socket guard保护，无真实provider请求/凭据/费用；公共官方文档浏览另计，不称整个审核完全无网络。

## 3. e131：新增语义代码有效，但仍有三组直接反例

[候选工具分项复核](2026-10-29-codex-e131-phase8-review.md)认可：语义行独立返回；部分坏DB/JSON/摘要不符/双跑不同可被拒绝；合成manifest排除自身SHA；API的out_dir派生修复；引擎文件/解释器及lunar_python、skyfield、jplephem身份登记；古籍blob未来绑定恢复original。历史清单及静态读取旧reconcile的已关闭状态保留。以下不要求返工这些修复。

### 3.1 默认入口仍要求自身SHA

`_V2_EXPECTED_ARTIFACTS`仍含 `v2_manifest.json`，默认 `_reconcile_v2` 要求每个名称在sha_entries。符合外部收据设计的清单排除自身，默认入口却判缺项；加回自身又被新semantic规则拒绝。预检传入另一个required_pre集合，因此绕过默认路径的矛盾。明确拆分“全部输出（含manifest）”和“内部SHA产物（不含自身）”，默认计划入口必须通过正常集合、拒绝缺产物/自身入表；最终manifest SHA只在外部记录。原自哈希要求未完全关闭。

### 3.2 语义检查仍信任伪造摘要

专用合成equivalence行把 `ok/ids_equal/order_equal/content_equal` 全设False、`fallback_used=True`，摘要却自报ok=total=1；当前semantic仍全绿。它核了布尔类型，没有核真值、从行复算摘要或保留fallback=0门。probe两份同字节但items只有1项、summary.total=999，也被接受。证据见 [反例结果](codex-review-20261029-e131-phase8/review-results.json)。

按真实producer格式重新计算摘要并核item身份/义务覆盖；等价性成功行必须真成功且无未允许fallback。probe合法的missing_input/semantic_gap状态可以如实存在，本裁定不要求一概判FAIL；必需的是拒绝伪造摘要、缺必需身份/状态和覆盖不一致，不能以“可解析且两份相同”替代必要语义。

### 3.3 合成案例没有实际贯通大运和差异函数

新预检确实调用真实 `p8_probe.run_probe` 两次，但唯一案例缺年月日，实际结果为 **missing_input=1，reason="birth_info: 'year'"**。所以双跑一致证明了错误分支稳定，未执行大运计算。dayun报告随后直接硬写空items和0，不是计算差异；表达式 `len(...) and 0 or 0` 恒为0。

缺输入负例可保留，另外补至少一个完整出生输入、得到computable稳定字段的正例；通过实际差异函数验证同值零差异、改一个已知字段准确报告item/字段/旧值/新值。真实19项继续NOT_RUN，不在审核中生成正式候选链。equivalence双跑、probe双跑和差异检查必须与将采用的默认目标检查相接，不能只按文件名把空产物接齐。

同批完成原计划的小范围一致性：CLI对 `--dry-run --out-dir` 实际使用或明确拒绝（API派生已通过，不重开）；依赖未知/缺失应列不足并影响对应准备状态，不能仅9输入存在即整批PASS。方案列出的numpy身份和测试node id实际类名随计划补齐，不因此要求全仓或全部旧七节重测。古籍绑定方向已关闭，不迁移到v2。

## 4. 交接与权限

用户保留PRECHECK_NOT_READY、未自行改绿的做法正确；本轮继续该状态，费用也同时存在计数准入缺口与外部预算/凭据条件，不能解释成“仅差费用授权”。Round56–57确已实施且多项关闭，本裁定不把原r54全部待办重新分配。下一轮仅交计费输入界、默认manifest集合与语义重算、有效合成大运/差异正负例及上述计划一致性；不跑维持轮、R-08或全量收口。

e130/e131原件保留，用本裁定更新完成清单；只有明确关闭项改状态，`semantic_all_ok=true`等实施方汇总不自动成为审核通过。Windows材料按r54延续，六官方冲突仍PENDING_SOURCE_REVIEW、323超差保留。USD50/凭据、正式冻结、生产替换、干净Windows与应用列表、P12真人/独立审核及最终用户接受仍各守原门。

本轮只新增审核材料及交接注册，不修改产品/生产库/旧冻结物，不访问.tmp，不使用真实密钥、付费调用、安装器或ACL，不提交/推送，不变更或恢复goal。本地测试/官方文档对照不是最终人工验收。
