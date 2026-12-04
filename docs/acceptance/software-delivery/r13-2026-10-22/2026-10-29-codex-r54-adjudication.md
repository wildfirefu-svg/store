# Round 54 / e128–e129 定向复核裁定

日期：2026-10-29（Asia/Shanghai）。角色：受托工程审核。依据：用户 Round54 汇报、e128/e129 永久证据、当前费用门/候选工具/操作包 v6 及直接入口。续接 [r48 主裁定](2026-10-29-codex-r48-adjudication.md)，仅更新以下明确事项，历史原件和其他权限边界保留。本文件是审核，不是费用、正式冻结或最终人工验收批准。

## 1. 总裁定

**已有实质进展；Windows 两处主要命令缺口关闭，费用与候选工具仍未全部闭环。** 认可停止无新信息的维持轮询、不重跑 R-08 和全量收口；本轮只做定向验证。

| 事项 | 本次状态 | 明确边界 |
|---|---|---|
| 费用发送准入 | PARTIALLY_REPAIRED / PAID_SEND_NOT_READY | 重定向、长键漏计、正常重启停止与认证头注入关闭；token 上界依据、原始 usage 留证、provider/endpoint 配对仍缺 |
| Windows 操作包 | MATERIAL_REVIEW_ACCEPTED_WITH_NIT / EXTERNAL_NOT_VERIFIED | chart_id 查询与 ACL 保存恢复主要命令通过；CMD 中 Get-Content 为非阻断材料小修，不重开原判据/驱动 |
| 再冻结 v2 | DESIGN_ACCEPTED / PARTIAL_PRECHECK_PASSED / PRECHECK_NOT_READY / EXECUTION_NOT_AUTHORIZED | 历史保护、静态核验和9项输入登记通过；语义对账、自哈希、完整计划及古籍测试绑定仍缺 |
| 最终交付 | NOT_ACCEPTED | 六冲突、323项超差与各项真实外部验收继续保留 |

独立定向 pytest 为 **47+7=54 passed**，分别见 [费用命令记录](codex-review-20261029-r54-budget/run-meta.json)、[候选工具命令与结果](codex-review-20261029-r54-phase8/review-results.json)。Windows 另有 [13项离线检查](codex-review-20261029-r54-windows/probe-result.json)，不是13项实机产品测试。e128/e129 的 **6个显式哈希引用全部匹配**、执行器及测试两组当前源码与归档绑定匹配，见 [哈希记录](codex-review-20261029-r54/artifact-hashes.json)。索引125条，未独立审计全部224个引用；未重跑全仓、smoke、manifest电池或天文全表。

## 2. e128：五项正例成立，不等于五项准入要求闭环

[费用分项复核](2026-10-29-codex-r54-budget-review.md)确认以下关闭：

- 默认 urllib 处理链在最低 HTTPS I/O 替身下，301/302/307/308 都只发生一次 POST 后拒绝，没有第二次请求处理。r48 默认重定向缺陷关闭。
- 100000字符字典键已计入完整 JSON，超限在预留前拒绝；旧长键漏计缺陷关闭。
- 未知 cache usage 改为顶格 estimated 并停止，不再将1/1标准确结算；此项安全处理认可。
- 正常关闭 gate 后重开同一账本仍停止；空 note 拒绝，非空 note 持久留痕后恢复。旧“新建对象即可绕过停止”缺陷关闭，不能将本次正常恢复证据扩成任意崩溃时点的持久性保证。
- 必需认证头名校验与占位头注入已实现，正常路径不写入账本。旧“没有认证注入接口”关闭。

保留三项原要求，下一轮只补这三项，不重复以上修复：

1. **token 上界缺依据。** 当前把完整 JSON 的字符数直接当 token 上界，源码仍称“中文1字符≥1token、可证明”。包含键名/标点是修复，但没有建立冻结 provider/model 的计数依据及服务端包装余量。Unicode 探针178字符/478字节仅说明字符与字节不同，本审核没有实际 tokenizer 数值，不据此编造超支。为本批实际形状选择可核验的计数或保守上界，说明支持的模型/输入及包装覆盖，未支持形状门前拒绝；不能换一种字符串长度后继续声称通用 token 保证。无需建设通用 tokenizer 平台。
2. **原始 usage 未持久留证。** `provider_usage` 只在映射结果内暂存，结算账本与停止日志只保留未知字段名，不能恢复合成响应中的数量10000。当前顶格+停止认可；按 r48 要求补与 call_id 关联的原始 usage 审计记录，或独立 usage 证据及哈希引用。只保存费用核验所需 usage，不要求完整对话/响应，更不得保存认证秘密。
3. **provider/endpoint 尚未配对。** 当前仅检查 endpoint 非空和认证头名。离线反例 provider=deepseek、`http://wrong-provider.invalid/collect` 仍携带占位 Authorization 到达实际 Request 构造边界。该地址没有被请求，但已否定“provider/endpoint配对核验完成”的声明。冻结本批已选 HTTPS endpoint 并在带认证的 Request 构造前核对协议/目标与 provider 配置；拒绝错配和未支持 provider，不扩成通用代理/OAuth系统。

反例见 [探针结果](codex-review-20261029-r54-budget/probe-results.json)。全部探针在构造 opener 前阻断真实 DNS/socket；无 provider 请求、真实密钥或费用。`.venv` 默认 HTTPS 链探针因没有 HTTPSHandler 失败，原始 stderr 已保留；系统 Python 上同一受 guard 保护的最低层探针通过。47项 pytest 使用 `.venv` 通过，不能据注入 opener 测试认定该解释器真实 HTTPS 能力通过。正式发送前须由拟执行环境核实 HTTPS 支持，当前未修环境或切换真实执行路径。

USD50及凭据使用仍未授权；212是最多请求数。计数/usage/endpoint 修复和离线验证可继续，不必等待费用授权；届时真实费率及实际执行环境另核，不以本轮静态审核代替。

## 3. Windows v6：两项主要材料整改通过

[Windows 分项复核](2026-10-29-codex-r54-windows-review.md)确认：§10.1 从当前 charts 列表的 chart_id 查询、URL编码、默认已发布 archives 数组读取 id，与源码一致；无参旧示例已作废，鉴权前提保留。§10.2 已使用树外 `/save /t` 保存 DACL，保存失败即停，在安装目录父目录 `/restore`，核验退出码和恢复结果；旧显示输出不再充当恢复文件。材料范围通过，不重开 r48 的主要命令缺口或已认可驱动。

仅一处非阻断小修：§10.2继承 CMD 流程，却写 `Get-Content` 抽查；改成 CMD 的 `type "<备份盘>\acl_backup.txt"` 并核对非空，或明确调用 PowerShell。可随下一次材料修改一起修，不因这一措辞要求再跑安装循环或单独开启维持轮。

本轮只核源码、离线命令形态及 `icacls /?`；没有执行 save/deny/restore、安装器或产品。实际干净 Windows、应用和功能、签名和用户流程仍按 A 轨回执验收。DACL 材料通过不扩成 owner/SACL/完整性标签备份保证。

## 4. e129：部分预检通过，不能提升为 PRECHECK_READY

[候选工具分项复核](2026-10-29-codex-r54-phase8-review.md)认可：正确旧 manifest、equivalence、probe 已纳入11项历史清单，专用假目录三次修改均被识别、三次缺失均拒绝；静态核验按显式目录读取、不再导入旧 reconcile；新增9项真实输入 SHA/bytes/mtime/Git身份、probe/dayun标 NOT_RUN、拒绝已存在输出目录。当前源码/测试匹配e129归档，核对的14个真实文件前后SHA一致。以上旧缺陷关闭，不再称“完全没有真实输入 dry-run”。

剩余三组仍属 r48 §4 已明确要求：

1. **必要语义对账未实现，manifest 自哈希要求错误。** `_reconcile_v2` 已修空字典/缺名称，但仍只验字节SHA。专用假目录把6个必需产物全部写成非 DB/非 JSON 文本，由另一份控制清单登记正确SHA，仍返回6/6全绿。存在且哈希匹配不等于必要产物有效。实现本批最小 schema/数据库结构及等价性、fallback、probe双跑、dayun等必要断言，分别报告身份与语义；用合成坏产物/失败报告复现拒绝，无需迁移旧工具全部七节。默认必需集合又要求 `v2_manifest.json` 出现在自身 sha_entries；本文件不含自身条目即判缺项，写入最终自身 raw SHA 则循环。保持既定设计：输出集合可包含 manifest，但它的字节SHA在外部收据记录，内部产物SHA集合排除自身。
2. **实际计划仍不完整且显式路径不一致。** 方案已要求的 `bazi_calculator.py`、解释器及 `lunar_python` 等依赖身份未登记；action中承诺以后记不能代替当前预检。补已约定身份，缺失/未知如实标记，不能仅凭其余9项存在宣布整批准入。传入 `out_dir_planned` 后报告头采用该目录，planned_outputs却仍指全局固定目录；应统一从一个显式计划目标派生，CLI使用或明确拒绝不支持参数。方案原有 equivalence×2/probe×2/dayun 流程也未完成合成贯通，目前仍两查询/四文件回读。真实批次保持 NOT_RUN 正确，完整合成路径及检查入口仍可在已有本地准备范围完成，不需要正式冻结授权。
3. **古籍测试绑定清单违背已定范围。** 清单将 `test_blob_sha_matches_frozen_commit` 标为迁入v2；r48明确八份古籍不另冻，此测试已按原冻结commit校验，应继续留原链。修正清单实际类名/node id与读取目标，仅本批KB/probe/manifest变化节读v2，其余检查留原链。不能以新的哈希布尔值替换原七节语义或借机放宽断言。本次不授权修改正式测试基线。

范围设计继续接受：八份古籍不另冻、历史unknown不补写、生产KB不替换、新基线用外部manifest内容SHA而非新Git commit。旧reconcile接口不再作为阻断理由。未授权 execute 拒绝保留，但永久拒绝桩本身不证明执行器就绪；上述补齐后再判预检状态，不提前批准正式产物生成。

## 5. 交接与边界

Round54停止维持轮询正确；“已落地待审”应保留为实施方申请。审核结果是 **Windows主要材料通过，费用和候选工具部分通过、仍有明确本地项**，不是六项外部依赖成为唯一阻断集。后续修正 status/readiness/decisions 中“r48全部闭环”“PRECHECK_READY”等汇总，原始e128/e129及汇报不覆盖，用勘误关联本裁定；本地工作按§2/§4缩小范围推进。

下一轮交付三项：费用三处剩余反例/正例，候选语义检查及完整路径计划/合成验证，修正古籍测试接入清单。Windows shell小修随附；已通过的重定向、长键、正常恢复、认证注入、历史清单、静态核验及Windows主要命令不再返工。不重复R-08、全量收口或裁定目录维持轮询。

六官方冲突保持 PENDING_SOURCE_REVIEW、323超差保留；真实预算及凭据、干净Windows/应用列表、正式再冻结、P12真人回传/独立审核及用户最终接受仍按原权限边界待完成。本轮只新增审核证据和交接登记；不操作goal，不发付费请求，不读取真实密钥，不安装或改ACL，不改产品、生产库或旧冻结物，不提交/推送。14项前后身份相同只证明列明范围，不证明整个工作区/文件系统未变；历史未提交变更数不作为本轮逐项Git范围确认。
