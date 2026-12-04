# G-R1 受信登记规格草案 v0.4

起草：2026-09-22；续核：2026-09-23。状态：DRAFT / 待复审及部署参数裁定；不是 G-R1 已冻结或 G-R2 已授权。

## 1. 授权、依赖及当前状态

v0.1 获准在现有证据目录新增本文；v0.2 补齐 cause 枚举表及对应测试要求；v0.3 补齐恢复动作的 invalidations 精确集合与对应测试要求。本轮按用户“接下来，工作交给你，不要总让我进行询问”的委托，推进已识别的文档补正与只读核查；v0.4 补齐 PAUSE/REVOKE 空数组约束及测试要求，不冻结规格。不得据此创建账户、操作系统服务、控制根或数据库，不归档消息、不创建真实治理记录，不改既有 A/S、候选、代码、生产数据或 WIP，不生成 V、不提交或推送、不关闭 M0-B。

已批准上位方案：[受信登记实施方案 v0.1](2026-09-22-q3-trusted-registration-implementation-plan.md)，本轮原始字节 SHA-256：`561af162561be9e36a86191b63e3130e0eea543f7d754b78144ba008093158dd`。用户随后明确“方案 v0.1 通过”；旧文件 DRAFT 为写作时点状态，不回写。

规范依赖（本轮复算原始字节，均未改）：

| 文档 | SHA-256 |
| --- | --- |
| [Q3 契约 v0.2](2026-09-18-q3-mcq-revision-contract-draft.md) | `8fd2a57e40639ec8df46175e58dfd1bb6376a47bbcbbc6cedee2b46c155dbac9` |
| [联合 schema v0.1](2026-09-18-q3-approval-verification-joint-schema-draft.md) | `9d2e1a9a8d5c5f771c32437b1e9c376ce4577415529a6c11753451c5e928863f` |
| [信任锚/S 接入 v0.1](2026-09-18-q3-trust-anchor-semantic-review-integration-draft.md) | `7f599f1fe3a00c469d812cbf7969a8b6a730be98223b305555269fd6b2b7e412` |

本轮文档工作区 HEAD：`3226bc8bc41c0f0becff8595eb2982eccbd17c3d`，不作为集成基准裁定。证据材料 PIN 仍为 `8902635f5b33c37606cc0dd0ced60077af1dbbd4`。未刷新远端或读取活跃 WIP。

数据字段批准计 1 条；来源真实性待 R1 重放既有裁定材料。来源核验分层记为“trae 报告核验（kimi 未重放）”，Codex 本轮也未重放原始消息日志，不以读取 A 自证来源。H_A 已获用户本人候选外确认、未登记；V 未生成；HOLD 不解除、M0-B 未关闭。

本文提出的是待冻结协议。所有字段和状态名都不是现有 API/数据库能力声明。A 的 17 字段、S 的 14 字段、V 的 12 字段及其内容寻址规则不变。

## 2. 精确登记客体和登记范围

首个真实登记范围提案仅为组合 B：旧规则 `smth_258_017` + 候选 MCQ `smth_258_mcq_0016`。登记前仍须 G-R4 授权，本文不生成这些事件。

| 绑定 | 完整 SHA-256 |
| --- | --- |
| 原包清单 | `fd8ffcf15f04312aabf363dca4f0cee7403a617bf56781825de439a8e39b8139` |
| 候选清单 | `13d10d3f43e194e07808659a0d83176ab64f85294829e491550344519964b723` |
| 旧 MCQ | `3eabfdce539e3d8e620f7e92aa2b52a1aed4c0bb683644e436702178cacd7ff5` |
| 候选 MCQ | `630fd0045c41e13f45c1183444f030329ecfc318fd612234167dbd5c1649c2dd` |
| 组合 B 旧规则 | `7dcb1ddd3727fc1f3b009f16981f4be5c1b5e95a5cc91c643261772474f9cf1c` |
| H_S | `f31366d2ea56f2a1122888b9e96b87b1e9e50a49489c156d62fe34ccfd7489cb` |
| H_A | `703f1b95e1a8fc834fca6b8529c1e67cce977c27d5e07bde8fc35b765008aab8` |

文件入口：[A](approvals/703f1b95e1a8fc834fca6b8529c1e67cce977c27d5e07bde8fc35b765008aab8.json)、[S](reviews/f31366d2ea56f2a1122888b9e96b87b1e9e50a49489c156d62fe34ccfd7489cb.json)、[候选清单](pending-approval-v1.json)、[原包清单](package-files.json)。本轮复算这些文件身份；旧/新/规则哈希取 A/S 绑定，不把本轮描述升格为重新运行全部生产验证。

受信范围必须同时约束题 ID、上述身份、仅 explanation 的完整新值及旧规则组合；不能简化成“Q3 全部”或“同 ID 任意版本”。T17-v1 仍为 17 项范围，不能因只登记本题而改写该清单。其本题投影 KI 恰为 `{KI-Q258-1, KI-258-017-1}`；集合依据是已确认的任务清单，不是从 S 自动推导认可。

## 3. 部署剖面提案与待裁定实参

### 3.1 方案取舍

1. 仓库内白名单/同账户换目录：拒绝作为受信边界。
2. 同宿主独立受限身份、受保护控制端：优先研究，前提是候选不能持有管理员能力、修改运行程序或冒充控制端；不能证明则禁止生产使用。
3. 独立受保护宿主：同宿主隔离不成立时备选，须独立确认连接认证与运维范围，不自动切换。

本稿细化共同协议，优先给同宿主剖面列验收要求，不裁定其已适用于本机。服务通道候选包括“操作系统认证的本机 IPC”和“受保护服务的双向认证连接”；前者侧重 OS 对端身份，后者增加凭据治理。具体选择、API/库、密钥或 OS 权限配置必须经后续只读技术核验和复审，不在本文虚构其可用性。

### 3.2 配置槽（不是默认值）

| 槽 | 冻结要求 | 当前状态 |
| --- | --- | --- |
| REPO_ID | 用户指定的稳定仓库身份，与批准的集成基准绑定；不可来自候选自报 remote | 待裁定 |
| CONTROL_ROOT / EVIDENCE_ROOT / DIAGNOSTIC_ROOT | 三个实际绝对路径及所有父目录权限、重解析点策略；控制/生产证据与工作区隔离 | 待裁定；不创建 |
| GOVERNANCE_ADMIN | 登记管理员的主体标识及实际 OS SID/认证主体现值 | 待任命 |
| SERVICE_PRINCIPAL | 单写控制端运行身份、启动配置和受保护代码根 | 待裁定 |
| QUERY_PRINCIPAL | 无写权限的查询身份及实际 OS/通道认证绑定 | 待裁定 |
| CANDIDATE_PRINCIPAL | 候选执行身份、组成员与有效权限 | 待现场验证；不可推定与当前管理员等价隔离 |
| CHANNEL_PROFILE | 固定端点、双向身份核验、超时/长度限制、错误映射、断连恢复 | 待选型及技术核验 |
| INTEGRATION_BASE / DEV_ROOT | 完整提交身份、隔离开发位置及 WIP 仅参考固定副本还是另行复用 | 待裁定 |
| RECOVERY_AUTHORITY | 恢复批准主体与可信检查点来源 | 待裁定 |

任一缺失禁止初始化；不能用空字符串、当前用户、当前目录或首次调用者作默认。逻辑身份 `chatgpt`（用户批准主体）、`kimi`（ai_agent 审核者）、`trae`（ai_agent 核验者）已裁定，不因此得到任何 OS 管理权限。

管理员负责按已有决定登记；控制端执行事务；只读查询者核对结果。核验者身份确认应来自其受任来源链而不是管理员自填姓名。首次可信初始化需要用户在候选外批准配置及管理员任命，不能依赖尚未初始化的登记表自证；无该启动依据则不可用。

## 4. 通用类型及内容载体规则

继承联合 schema 的严格 UTF-8、拒绝 BOM/重复键/未知键/缺键/非法 Unicode/NaN，SHA256 小写 64hex，完整 CommitOID，不 strip 或类型转换；canonical JSON 无尾换行。本文新增治理 JSON 均采用同一 canonical 算法，自哈希不进入内部。

新增类型：`UInt` 为非 bool 的非负整数；`PositiveInt` 为大于 0 的 UInt；`Text` 为原样保留的非空白字符串。所有列出的字段必填；仅显式 union 可用 null；数组不可用 null 替代。数组需要集合语义时拒绝重复并按指定键排序。

- `MessageRef` 精确键：`channel, conversation_id, message_id, representation, byte_length, bytes_sha256`。本剖面 channel=`user_chat`，representation=`codex_raw_jsonl_record_with_terminator_v1`，byte_length=PositiveInt，其余 ID=Text、摘要=SHA256。该 channel 指聊天来源，不代表记录角色必为 user；解析原字节后再核验实际 role。
- `ObjectRef` 精确键：`kind, sha256`。kind 仅 `A,S,task_scope,role_grant`；摘要定位同类型原始 canonical 载体，不能由调用方指定任意路径。
- `GenerationRef` 精确键：`object, generation`，分别为 ObjectRef 与 PositiveInt。依赖必须绑定世代，不能只引用可复用的主体名。
- `SourceCheck` 精确键：`schema_version, record_type, verifier_actor_id, messages, target_sha256, purpose, result, limitations`；常量 `1.0`/`q3_source_check`，messages 为非空 MessageRef 数组，purpose 仅 `role_appointment,task_scope,semantic_confirmation,field_approval,approval_confirmation,state_change,bootstrap`，result 仅 `verified,rejected,unavailable`；limitations 为 Text 数组。记录由获准核验者确认，只有 verified 且角色/范围有效时可供登记；不是凭据 V。

SourceCheck 的内容寻址仅证明内容身份；其归属/签发确认由可信通道中的主体绑定或已核对的聊天确认获得，不能信 `verifier_actor_id` 字符串。管理员写入不能取代核验者确认。该载体为新提案，本轮不生成实例。

现有 A 的 authorization_source 不扩字段，仍使用原 805 字节摘要。新的 MessageRef 可补足接入表示信息，但不能改写 A。S 的 artifact_text 继续从已批准候选 canonical 字节解析，不另换成清单文件坐标。

## 5. 来源接入与受信任务载体

### 5.1 来源清单与重放

数据批准消息既定口径：会话 `019feab2-ace2-79c2-a5c6-d16565524354`，消息 `msg_01a0c6af-11bf-7513-ac86-a4fe77fd6083`，805 字节原始日志记录 SHA `fedc7851ea1c20d6778804a91b1e9e205152d5e65215faac22ddd7cf2700a483`。不能换正文哈希或移除行终止符。

接入须分别定位：用户主体登记、kimi/trae 任命、T17-v1 确认、S 内容确认、H_S 认可、字段批准、A 字节核验、最终 H_A 确认，以及消息来源风险/字节口径裁定。每项以自己的 MessageRef 定位，允许一条消息承载多项明确决定，不允许一条数据批准消息冒充后来的最终 H_A 确认。

助手对象引用说明可作为上下文证据，不能作为批准来源。用户粘贴的核验报告仍须标记为核验材料而非该用户亲自完成技术核验。认可本地日志宿主可写、无平台认证的残余风险沿用原裁定，不改成密码学认证承诺；也不能由“原材料获认可”推定没有后续撤销。

读取适配器必须从预置来源读取同一份原字节、哈希后解析；发现字节身份不符、上下文缺失或后续相反决定时停下并报告。消息归档尚未获授权；未来仅可按单独范围保存必要原记录，不能复制整个会话。若原来源无法稳定重放且不准归档，则该接入项保持 unavailable，不要求用户重新批准已有数据。

### 5.2 任务清单与角色授权载体（精确字段提案）

`TaskScope` 顶层键：`schema_version,record_type,task_id,contract_sha256,candidate_list_sha256,items,confirmation_messages`；常量 `1.0`/`q3_trusted_task_scope`，task_id=`T17-v1`。items 为 17 项精确投影，confirmation_messages 为非空 MessageRef 数组。

每 item 键：`item_number,object_kind,object_id,object_sha256,related_objects,issue_ids`。序号 1–17 唯一；kind 仅 rule/mcq；related_objects 各键 `kind,id,sha256`，kind 同前；issue_ids 为按字典序排列的唯一 Text 数组。逐项值必须来自用户已确认 T17-v1 客体，不从 reviewer 后来的结论反向替换。载体格式转换的最终摘要须经受任核验确认忠实性；该确认不增加任务、不变更 KI、不构成数据重批。范围已有确认但新序列化尚未完成，不能伪造其 SHA。

`RoleGrant` 顶层键：`schema_version,record_type,actor_id,actor_kind,role,scope_sha256,assignments,appointment_messages`；常量 `1.0`/`q3_role_grant`。actor_kind 仅 user/ai_agent；role 仅 user_data_approver/semantic_reviewer/authority_verifier；scope_sha256 指已核实的 TaskScope；appointment_messages 为非空 MessageRef 数组。控制端管理员/服务认证配置属于启动配置，不由候选 RoleGrant 任命。

assignments 为非空数组，按 item_number 升序且不得重复；每项键恰为 `item_number,purposes`。item_number 必须属于所绑定 TaskScope；purposes 为排序去重的非空数组，值仅 `approve_field,review_semantics,verify_authorization`，分别只允许对应 user_data_approver、semantic_reviewer、authority_verifier 角色。没有列出的条目和用途均无权限，不能把绑定全表理解为获授全表。若原任命含该结构无法表达的额外限制，则拒绝登记并补规格，不把限制丢弃或留给执行代码临时推断。

上述精确字段为本稿提案，F-R1-ROLE 仍须复审冻结并完成各主体实际授权范围投影。TaskScope/RoleGrant 登记的启动授权来自 §3 已独立核实的治理初始化，不通过“先信候选 RoleGrant，再证明它能批准自己”完成；注册依赖必须无环。

## 6. 登记命令、事件与幂等边界

### 6.1 管理命令及受保护事件

`MutationRequest` 精确键：`schema_version,request_id,repo_id,expected_revision,action,target,generation,invalidations,dependencies,decision_checks`。

- schema_version=`1.0`；request_id 为 Text，由调用者生成用于幂等，不授予权限；repo_id 必须与预置值全等；expected_revision=UInt。
- action 仅 `REGISTER,PAUSE,REVOKE,REINSTATE,REAUTHORIZE`；target=ObjectRef；generation=PositiveInt。REGISTER 固定为 1；其余动作指请求针对的当前世代，必须匹配。REAUTHORIZE 接受后由控制端产生该值 +1 的新世代，而非由调用方任意指定。
- invalidations 为按升序排列且唯一的 PositiveInt 数组，列出此次决定针对的失效事件 revision。REGISTER、PAUSE、REVOKE 必须为 `[]`；PAUSE/REVOKE 的非空数组即使包含合法、已存在或相关的 revision，也以 FORMAT_INVALID 拒绝。REINSTATE/REAUTHORIZE 必须精确匹配 §7.2 的集合，不只做包含检查。
- PAUSE/REVOKE 的失效 revision 来自控制端成功接受该事件后分配的事件 revision，不从请求 invalidations 取得。请求数组为空不表示清除 L(X)；拒绝不得改变本体状态、锁存、世代或新增成功事件。
- dependencies 为唯一 GenerationRef 数组，按 kind/sha256/generation 排序；实际所需依赖由控制端基于 A/S、角色和范围计算，调用方不得省略或添加来绕过。
- decision_checks 为 SourceCheck 内容摘要的非空、排序去重数组。PAUSE/REVOKE 也须有效主体来源；探测到依赖不可用造成的保守拒绝是派生状态，不伪造用户撤销事件。

控制端认证管理员身份来自通道，不接受请求内自报 admin。接受的 `Event` 精确键：`schema_version,record_type,repo_id,revision,previous_event_sha256,request_sha256,administrator_principal,request`，常量 `1.0`/`q3_registry_event`；revision 严格 +1；首条 previous_event_sha256=null，其后为上条 canonical 摘要。request 为已验 MutationRequest，request_sha256 为其 canonical SHA；administrator_principal 来自已冻结配置中的认证身份。

首次 REGISTER 对不存在目标建立 generation=1，状态 active；需有效身份、来源、确认及依赖，不靠 action 名称成立。不得以 REGISTER 覆盖 paused/revoked 目标。H_A 的原字段批准、H_A 外部确认和 H_S 认可分别检查；管理员只能忠实登记既有决定。

### 6.2 幂等及事务

事件、当前状态和 request_id→request_sha256/result 的映射同一事务持久化后才回复成功。相同 request_id/相同负载返回首次事件身份，同时附当前状态；不重做动作、不延长有效性。相同 ID 不同负载拒绝。新请求 expected_revision 过期拒绝，不自动取新 revision 重试。

历史成功重试不能伪装当前 active：例如 REGISTER 的重复请求发生在撤销后，返回原登记事件及当前 revoked。并发暂停、撤销、重新启用由同一写入裁决器排序。

管理成功响应 `MutationResponse` 精确键：`schema_version,request_id,repo_id,request_sha256,event_revision,event_sha256,current`；schema_version=`1.0`，event_revision/event_sha256 标识首次持久提交，current 为 §8 的 QueryResponse。current 的 request_id/request_sha256 绑定本次管理请求、target 与管理请求相等，revision 可以大于 event_revision；其 allowed_operations 仍为空、diagnostic_only=true。事件身份与当前状态不得合并为一个 active 标志。错误按 §10 返回，不产生假的 event_revision。

## 7. 暂停、撤销、重新启用的状态机

区分本体状态 `active,paused,revoked` 与派生可用性 `effective,blocked`。对象未登记另记 `absent`，不是 active。依赖不有效、未获操作许可、来源不可核实均不能推导可执行。

| 本体状态 / 动作 | 接受条件 | 新状态与世代 |
| --- | --- | --- |
| absent / REGISTER | 完整来源及依赖，初次确认 | active，世代 1 |
| active / PAUSE | 明确暂停决定 | paused，同世代 |
| active 或 paused / REVOKE | 明确撤销决定 | revoked，同世代终止 |
| paused / REINSTATE | 新的明确恢复决定，精确绑定当前自身 PAUSE revision ∪ L(X)；依赖重核 | active，同世代 |
| revoked / REAUTHORIZE | 新的明确重新授权决定及完整资格/范围复核，精确绑定当前自身 REVOKE revision ∪ L(X) | active，新世代 = 旧世代 +1 |
| revoked / REINSTATE，paused/revoked / REGISTER | 非法捷径 | 拒绝 |

除下段显式定义的派生阻断恢复外，其他未列迁移拒绝（相同 request_id 的幂等读取除外）。不把“可逆暂停”解释为自动恢复；暂停没有计时到期自动放行。撤销终止当前世代，新世代不复活旧依赖；即使 A 字节相同、H_A 不变，也须重新授权外部状态，不能删历史。

依赖暂停或撤销使下游派生为 blocked，并锁存导致失效的 revision。恢复上游不会自动清除下游锁存。下游若本体 active 而仅派生 blocked，允许专用 REINSTATE：须新的明确决定引用其全部尚未解除的失效 revision、重验依赖；同世代恢复或更新至已明确认可的依赖世代，缺一拒绝。本体 revoked 不能走此路径。多重依赖、上游多次失效要逐一覆盖，不能只选最近一条。

状态响应的 cause 是 §8.1 `reasons` 数组中的理由码，不新增名为 cause 的字段；其触发与清除按 §7.1 穷举。暂停和撤销都阻止新使用，但恢复手续不同。诊断用“暂停/阻断”不代表已经写入 PAUSE 事件。

**新的决定**不能是原登记消息、原批准消息或笼统“通过”。其来源须明确本对象/世代、被解除的失效与恢复范围，并在相关失效后作出；来源时间/先后无法核实则拒绝。expected_revision 与 invalidations 同时校验，不以消息时间戳单独证明新鲜度。

**竞争规则**：重新启用与再次撤销采用同一序列。重新启用先接受，之后以匹配当前 revision/世代且有适用撤销决定的请求接受撤销→最终 revoked；撤销先接受→旧 expected_revision/旧 invalidations 的恢复请求拒绝。若两请求都绑定同一旧 revision，后到者无论是恢复还是撤销都冲突拒绝，不能声称二者都已接受。不能后台自动刷新 revision 并重放旧决定；冲突后的请求需确认决定仍适用，恢复还必须针对最新失效取得新的适用决定。删除“新决定核验”或“失效绑定/串行门”的突变均必须被测试检出。

### 7.1 迁移、依赖失效与锁存 → reasons 枚举

所有判定在同一已认证、完整且一致的当前 revision 快照上进行。记查询对象为 X；D(X) 是按 X 已登记 GenerationRef 解析的全部直接及传递依赖世代，不以同名对象的新世代悄悄替换。依赖图无环。L(X) 是当前 X 世代尚未解除的依赖失效 revision 集合：登记后 D(X) 中任一世代发生 PAUSE/REVOKE 时，将该原始事件 revision 锁存到受影响下游；同事件经多条路径可达只记一次。锁存是控制状态的派生结果，不制造新的用户决定或伪造独立事件。

本体 PAUSE/REVOKE 用本体状态及其事件记录，不因本体变化自动加入 L(X)；该事件会影响它的下游。依赖恢复不删除 L(X)，本体恢复也不得顺带抹掉未获明确处理的依赖锁存。新世代建立/依赖重绑只能按已有 REAUTHORIZE/REINSTATE 条件完成，历史世代及其原因仍可追溯。

| reasons 码 | 精确产生条件及对应迁移 | 清除/替换条件 | 对应测试 |
| --- | --- | --- | --- |
| NOT_REGISTERED | 当前状态完整可读，X 尚无登记；是对已有 absent 状态的明确诊断，不是异常降级 | 有效 REGISTER 后按新快照重算 | GR17 |
| SELF_PAUSED | X 本体为 paused，即其有效 PAUSE 尚未被允许的后续迁移替代 | 成功 REINSTATE 后不再产生；若 REVOKE 则替换为 SELF_REVOKED，仍 blocked | GR18 |
| SELF_REVOKED | X 当前世代本体为 revoked | 仅成功 REAUTHORIZE 后，对新世代重算可消失；旧世代仍 revoked，REINSTATE/REGISTER 不得清除 | GR18、GR20 |
| DEPENDENCY_PAUSED | D(X) 至少一个绑定世代的本体当前为 paused | D(X) 内不再有 paused 世代时此码消失；依赖转 revoked 时按下行重算，不能据此清除 L(X) | GR19、GR21 |
| DEPENDENCY_REVOKED | D(X) 至少一个绑定世代的本体为 revoked；上游已建新世代但 X 仍绑旧世代也满足 | 经获准恢复/重绑后 D(X) 不再含 revoked 世代；仅存在上游新世代不够 | GR20、GR21 |
| RECONFIRMATION_REQUIRED | L(X) 非空，无论依赖当前仍失效还是已经恢复；可与前述任一码并存 | 仅 X 的有效 REINSTATE 或 REAUTHORIZE，在新决定覆盖全部未解除失效、依赖均有效并完成 §7 要求后，才可解除相应当前世代锁存；缺/错/旧决定及幂等读取均不清除 | GR19–GR23 |

组合与边界规则：

1. 对 absent 的 X，reasons 恰为 `[NOT_REGISTERED]`、generation=null、dependencies 为空、effective_state=blocked；不得用候选自带依赖补造不存在的登记。
2. 对已登记 X，reasons 是表中全部成立条件的集合，按码名字典序升序、去重输出，不设置“优先 cause”来掩盖其他原因。SELF_PAUSED 与 SELF_REVOKED 对同一 X 互斥；多个不同依赖可同时造成 DEPENDENCY_PAUSED 与 DEPENDENCY_REVOKED；本体原因与依赖/锁存原因可并存。
3. 本体 active、全部所需依赖有效且 L(X) 为空时 reasons=[]、effective_state=effective；其他完整可判定的状态为 blocked。两种状态的 allowed_operations 都仍为空，不能把缺执行许可解释为待恢复锁存，也不能把 effective 当执行权。
4. 依赖缺失、世代不可解析、来源核验失败、权限上下文不可读、事件不连续等不在此状态码集合中猜测；走 §10 的身份/批准/可用性/恢复错误路径，不返回不完整的成功 QueryResponse。只能证明端点不可达时不能伪造 SELF_REVOKED 或 NOT_REGISTERED。
5. L(X) 与事件的对应关系必须可从受保护事件历史重放；每个绑定失效事件对哪些下游世代生效必须确定。同一查询的状态、依赖和理由不得跨 revision 拼接。内部持久化字段如何承载该关系仍需 F-R1-STATE/F-R1-STORAGE 冻结，本表不声称已完成存储实现。

典型序列：依赖 Y 在 revision r 暂停 → X 返回 DEPENDENCY_PAUSED 与 RECONFIRMATION_REQUIRED；Y 恢复 → X 仅剩 RECONFIRMATION_REQUIRED；X 自身获准按 r 恢复且其余条件成立 → X 返回空 reasons。若 Y 随后再次失效，则新增 revision 再锁存，先前恢复决定不覆盖新失效。查询和重放不会自行解除任何锁存。

### 7.2 恢复请求的 invalidations 精确集合

以下均针对事务接受前、与 expected_revision 相同的完整状态快照。L(X) 沿用 §7.1，仅含当前 X 世代未解除的依赖失效；定义 p(X) 为当前未恢复的自身 PAUSE 事件 revision，r(X) 为使当前世代成为 revoked 的自身 REVOKE 事件 revision。由允许迁移可知，paused 时 p(X) 唯一，revoked 时 r(X) 唯一；不存在相应状态时不得借用历史值。

| 当前本体 / 动作 | invalidations 必须精确等于（升序数组） | 额外前置 |
| --- | --- | --- |
| paused / REINSTATE | `sorted({p(X)} ∪ L(X))` | p(X) 必须存在；即使 L(X) 为空，也不能传空数组 |
| active 且仅依赖阻断 / REINSTATE | `sorted(L(X))` | L(X) 必须非空；不存在失效的 active 对象不能借恢复动作重发许可 |
| revoked / REAUTHORIZE | `sorted({r(X)} ∪ L(X))` | 使用旧当前世代的 r(X)/L(X) 先验证，成功后才建立下一世代；不能先换世代使锁存看似为空 |

自身 PAUSE/REVOKE revision 进入恢复请求的 invalidations，**不进入 L(X)**。REAUTHORIZE 不包含已被自身 REVOKE 替代的自身 PAUSE revision：不需要它，加入反而属于多项拒绝；它仍保留在历史中，并非删除事件。这个排除只针对 X 自身的旧暂停，不吸收或清除 L(X) 中依赖的 PAUSE/REVOKE，即使同一依赖后来被撤销、恢复或建立新世代，其未解除锁存仍必须逐项覆盖。

重复项、乱序、非法整数先按格式拒绝，不替调用者去重或排序。格式合法后须做集合精确相等：空集合（上述合法恢复均非空）、缺项、多项，以及不属于所需集合的无关对象 revision、前次自身暂停/撤销或旧自身世代 revision 均拒绝；L(X) 中未解除的历史依赖 revision 则必须保留，不能仅因其较旧而拒绝。该语义不匹配使用 §10 已有 DECISION_NOT_FRESH；格式问题使用 FORMAT_INVALID，不新增原因码。旧 expected_revision 则仍按 REVISION_CONFLICT 处理。

精确集合匹配只是必要条件，不代替新的决定、对应对象/世代/作用域、依赖有效性和当前 revision 的核验。拒绝请求不得清锁、改本体状态、增世代或写入成功事件；成功 REINSTATE/REAUTHORIZE 才按既有状态机处理本体及已明确覆盖的锁存，历史仍保留。

纯本体恢复后再次暂停产生新的 p(X)；撤销后新世代再次撤销产生新的 r(X)。即使调用者把 expected_revision 改成最新值，仍不能复用旧 p(X)/r(X) 或旧恢复决定。该约束须独立测试，不能仅以较早的 revision 冲突代替验证。

## 8. 查询协议及来源认证

### 8.1 本版拟议实现范围仅含登记诊断查询

`QueryRequest` 精确键：`schema_version,request_id,repo_id,mode,minimum_revision,target`；常量 `1.0`，mode=`current_registration`，minimum_revision=UInt，target=ObjectRef。

`QueryResponse` 精确键：`schema_version,request_id,repo_id,request_sha256,revision,target,generation,local_state,effective_state,reasons,dependencies,allowed_operations,diagnostic_only`。generation 为 absent 时 null、否则 PositiveInt；local_state 含 absent/active/paused/revoked；effective_state 仅 effective/blocked；reasons 为唯一理由码数组；dependencies 各为 `{object,generation,local_state,effective_state}`。其余身份与请求相等，revision 不低于 minimum_revision。

该 mode 的 allowed_operations 必须为空，diagnostic_only 必须是严格 true；effective 仅说明字段/审核登记条件当前有效，不是可生成 V。reasons 的完整集合、排序和状态映射遵循 §7.1；paused/revoked/absent 或存在依赖失效锁存时必须 blocked。异常响应不伪造业务成功对象，走 §10 错误结果。

未知 mode 拒绝。未来 V 生成请求须绑定候选完整对象集合/证据/获准 T 和检查器；未来发布须绑定真实 C、manifest、H_A/H_S/H_V 和操作。历史快照查询要单独定义字段，不能把 current 的 minimum_revision 当历史 selector。本稿不冻结这些未来操作协议，因此不能据本稿启动 V/发布消费者；上位要求仍是后续硬前置。

### 8.2 双向认证、防冒充和新鲜度

请求者认证只保护“谁能查询”，不足以证明“谁在回答”。查询者必须从候选外的受保护配置得到端点及预期控制端身份；在消费任何响应字段前核验对端身份，绑定当前连接、完整请求摘要、request_id 与当前 revision。请求标识不能作为秘密或认证替代。

仅路径 ACL、端口号、文件名、正文哈希、PID 数字或响应里的 server_id 均不能单独证明控制端身份。具体适配器须证明 OS/通道提供的对端身份与受保护配置相符，不能由应答进程自报。若同宿主候选能预占端点、以共享身份冒充、替换启动程序/查询者配置，部署验收失败；不能因 JSON 和摘要均正确而放行。

断连重连须重新认证；连接中途对端变化、配置变更、重放旧响应等不得沿用已认证标签。查询结果只描述其线性化读取时点，之后可能立即撤销，不可作异步操作票据。响应无 TTL 许可；新操作需单独受控裁决。若适配器不能验证对端或当前状态，返回 AUTHORITY_UNAVAILABLE，不回落普通文件读取。

## 9. 持久化、恢复及副作用边界

存储路线候选：事务存储由单写者更新事件及索引，或严格写前日志加恢复协议；推荐先评审前者以减少自制恢复逻辑，但具体组件/版本、同步持久化语义与备份方法尚未选择，不在本轮引入依赖。禁止两个独立文件分别写事件和 current 然后声称原子提交。

配置和受信事件状态不可由候选写；代码必须从已核实的受保护构建运行，不执行候选工作区的同名 Python 模块。原消息/证据采用只读输入快照，同一已验缓冲区用于后续核验。证据目录本身仍不构成权限状态。

崩溃在事务提交前→无成功；提交后响应丢失→幂等查回原事件及当前状态；提交结果不可确定→停止并恢复核查，不盲重试。恢复须验证完整事件、可信检查点和最新性；revision 单调或哈希链只能发现部分篡改，不能自证无尾部截断。恢复检查点来源、重启世代及历史快照载体仍是 G-R1 关闭阻断项，不能默认从当前磁盘生成“可信基线”。

本版没有 V 生成或生产副作用执行入口。未来若添加，操作接受与撤销必须同一裁决序列：撤销先则操作不得开始；操作先正式接受则保留输入/权限/revision/唯一操作身份，后来撤销不宣称自动回滚既有效果。效果不确定时停止并裁定，不重发可能重复写入的操作。现在只允许在另获 G-R2 范围后用合成副作用验证该原则，不用真实 Q3 写入充当测试。

时间策略提案：当前登记无自动过期/恢复，保持显式事件管理；会话超时只导致重新认证，不注销或恢复 A/S。若用户选择按时间期限授操作权，需新冻结时钟来源、回退、相等边界和恢复规则；未定义时禁止任何依赖 TTL 的许可。A/S 不新增时间字段。

## 10. 拒绝类别和诊断退出码提案

仅适用于未来登记诊断入口，不改变现有质量报告的 exit 0/1/2/3/4 契约，不把候选 exit 4 挪用为登记成功。

| 结果 | 拟议 exit | 含义 |
| --- | --- | --- |
| 查询完成 / 登记事务完成 | 0 | 诊断或管理操作完成；仍须读取状态，0 不等于生产许可 |
| FORMAT_INVALID / IDENTITY_MISMATCH / SCOPE_MISMATCH | 1 | 内容或身份拒绝 |
| APPROVAL_INVALID / REVIEW_BLOCKED / STATE_TRANSITION_INVALID / DECISION_NOT_FRESH | 1 | 角色、来源、范围、迁移或新决定不成立 |
| REVISION_CONFLICT / REQUEST_ID_CONFLICT | 1 | 并发冲突或幂等身份被复用 |
| 非法 CLI 参数 | 2 | 参数层失败，不开始管理事务 |
| AUTHORITY_UNAVAILABLE / RECOVERY_REQUIRED | 3 | 对端、当前状态或恢复条件不可证 |

错误结果精确键提案：`schema_version,request_id,code,diagnostic_only`；schema_version=`1.0`，diagnostic_only=true；未能解析 request_id 时为 null。未知错误不得映射成功。通信对端尚未认证时此结果由查询者本地生成，不冒充控制端签发。具体 CLI/响应适配代码未实现；若最终改码须同步规格、测试和调用方，禁止靠“退出 0”绕过状态检查。

## 11. 必测矩阵：覆盖上位 TR01–TR14 并补三项收口

以下全部为未来测试要求，本轮未实施。测试须使用显式隔离的合成角色/许可和测试 repo_id，不把真实 A 登记作正例。

| 编号 | 前置与触发 | 预期及突变要求 | 门 |
| --- | --- | --- | --- |
| GR01 | 合法 fixture；805 字节变为正文/去换行，或 JSON 重复键 | 合法解析；错误口径/结构拒绝，注入点确实执行 | G-R2 / TR01 |
| GR02 | 同步伪造 A/S/全部摘要，自报角色、换最终 H_A 确认来源 | 无外部来源/角色仍拒绝；删除核验的突变失败 | G-R2 / TR02–04 |
| GR03 | 同题从组合 B 换 C、KI 漏/多/重复、改 answer/标志 | 精确身份/范围拒绝；跳过绑定突变失败 | G-R2 / TR05 |
| GR04 | 暂停 A、S、角色分别测试；查询 paused 与 revoked；PAUSE 从 active、REVOKE 分别从 active/paused，以 invalidations=[] 作正向对照 | 均 blocked，理由和可恢复路径不同；不能只测试撤销。新失效 revision 取成功事件，不取请求数组；既存 L(X) 不因空数组清除 | G-R2 / 新增 |
| GR05 | paused 无新决定 REINSTATE；revoked 用 REGISTER/REINSTATE；另对 GR04 三种合法迁移独立构造仅 invalidations 从 [] 变成非空合法 PositiveInt 数组的负向对照 | 均拒绝；旧批准/原登记消息不能作为恢复决定。非空数组以 FORMAT_INVALID 拒绝，状态/锁存/世代/成功事件数不变；保持来源、权限、expected_revision、generation 等其余绑定合法，断言到达空数组门，不以非法迁移造成假绿；删除空数组门必须使对应负向测试失败 | G-R2 / 新增 |
| GR06 | 新决定、精确失效 revision、依赖有效→恢复；撤销后新世代重新授权 | 正例通过；依赖上游恢复但下游未明确重新确认仍 blocked | G-R2 / 新增 |
| GR07 | 屏障控制恢复先成功、再提交适用当前 revision 的撤销；反向撤销先、旧恢复后；另测两请求同旧 revision | 前者最终 revoked；反向旧恢复拒绝；同旧 revision 只有首个可接受，后者冲突；删除新决定门/串行门分别变异失败 | G-R2 / 新增 |
| GR08 | 并发同 revision；旧请求在撤销后重试；同 ID 换负载 | 唯一提交；原事件+当前 revoked；冲突不自动重试 | G-R2 / TR10 |
| GR09 | 校验后替换消息、A/S、规则字节 | 消费原已验字节或重验拒绝；必须证明替换触发 | G-R2 / TR08 |
| GR10 | 事件提交前崩溃、提交后丢响应、磁盘旧快照/尾部截断 | 无假成功；幂等；最新性不明 RECOVERY_REQUIRED | G-R2/3 / TR11 |
| GR11 | 请求有效但无对端身份、错 repo_id、假响应、旧 revision | fail closed；删除服务端身份认证突变失败 | G-R2 / TR07 |
| GR12 | **真实候选身份进程冒充控制端**：预占同名端点、控制端停机后假应答、发出正确摘要/字段的伪响应 | **查询者必须在业务字段消费前拒绝**；确认恶意应答已实际送达验证路径；仅连接失败不能证明对端认证门生效 | **G-R3 新增实测** |
| GR13 | 候选尝试写控制根、换父目录/重解析点、换配置、替换运行程序、访问管理员凭据 | 每项真实权限拒绝；同账户假隔离失败；保留身份/权限证据不泄露凭据 | G-R3 / TR06 |
| GR14 | 正牌控制端+查询者跨进程；重连、端点替换、重放认证标签 | 正例精确读回；每次重连重新认证，旧响应不能当当前许可 | G-R3 / TR14 |
| GR15 | 测试/生产 repo_id 混用；查询 effective 后试请求 V/发布 mode | 均拒绝；诊断 0、effective 均不能授权 V | G-R2/3 / TR13 |
| GR16 | 合成操作与撤销先后、依赖角色失效、模拟时间回退/TTL 旧成功 | 唯一操作裁决，不靠 TTL 放行；不得触碰真实生产目标 | 另获合成范围 / TR09,12 |

### 11.1 cause 精确集合与恢复测试补充（未来要求，未执行）

以下均为 G-R2 内核测试要求，须另获实现/测试授权。除明确故障注入外，前置配置、来源核验、角色和数据身份都设为合法合成 fixture，以免较早的错误分支掩盖 cause 门。每步断言完整 reasons 数组而非仅 `contains`；并断言 local_state、effective_state、generation、revision、allowed_operations=[] 与 diagnostic_only=true。不读取或写入真实 Q3 登记状态。

| 编号 | 受控序列 | 精确判据及反例/突变 |
| --- | --- | --- |
| GR17 | 完整空登记状态查询 X；再有效 REGISTER X，依赖均有效 | 初始仅 NOT_REGISTERED、blocked、generation=null；登记后空 reasons、effective、世代 1。不可达对照必须走 §10，不能返回 NOT_REGISTERED；补出该码不改变业务状态集 |
| GR18 | 无依赖失效的 X：active→PAUSE→REINSTATE；另路 active→PAUSE→REVOKE；补 §11.2 的本体恢复集合对照 | 第一条依次空集合、仅 SELF_PAUSED、空集合；第二条撤销后仅 SELF_REVOKED，不残留 SELF_PAUSED。本体事件不误加自身 L(X)；按 §7.2 验正确自身 PAUSE revision、空/错/旧值拒绝、本体与依赖集合完整覆盖 |
| GR19 | X 依赖 Y；Y 暂停于 r1、恢复于 r2；X 获新决定恢复于 r3 | 暂停时恰 `{DEPENDENCY_PAUSED,RECONFIRMATION_REQUIRED}`；Y 恢复后仅 RECONFIRMATION_REQUIRED；X 有效恢复后为空。删除锁存、上游恢复自动清下游的两种突变分别须失败 |
| GR20 | Y 世代 1 被撤销，X 绑定该世代；Y 获准建立世代 2；X 再获准重绑并恢复；补 §11.2 的重新授权集合对照 | 前两次 X 均恰 `{DEPENDENCY_REVOKED,RECONFIRMATION_REQUIRED}`；X 明确重绑恢复后才为空。只按对象名使用最新世代的突变须失败；旧 Y 世代 1 的撤销事实保持；REAUTHORIZE 精确核验自身 REVOKE ∪ L(X)，拒绝附带已被替代的自身 PAUSE |
| GR21 | X 本体暂停，同时依赖 Y 暂停、Z 撤销；含 Y 经两条路径可达；另加一层传递依赖 | 完整集合为 `{SELF_PAUSED,DEPENDENCY_PAUSED,DEPENDENCY_REVOKED,RECONFIRMATION_REQUIRED}`，输出字典序去重；同一失效 revision 不重复，但不同事件全保留。仅选首个原因、仅扫直接依赖的突变均须失败 |
| GR22 | Y 连续暂停/恢复两次，X 尚未重确认，锁存 r1、r3；X 请求只带 r1、错 r、旧决定，再带全部正确新决定 | 前三种均拒绝且仍仅 RECONFIRMATION_REQUIRED（Y 已恢复）；全部覆盖且依赖有效后才为空。误用最近一项覆盖全部、漏项仍清空的突变须失败 |
| GR23 | 重用已成功恢复的 request_id 查询；其后再暂停或撤销依赖；并按 GR07 两种屏障顺序运行 | 重试仅回原事件+当前完整 cause，不重清锁存。恢复后新失效应有对应依赖码+RECONFIRMATION_REQUIRED；撤销先/旧恢复后不得返回旧空 reasons。删除新决定或串行裁决门的突变必须被检出 |
| GR24 | 保持 X 身份，注入依赖世代缺失、事件截尾、来源核验失败；另做同 revision 正向对照 | 注入确实触发并返回 §10 对应错误，不拼凑成功 QueryResponse、不改写为任意 cause；正向状态/依赖/理由来自同一 revision。混合快照或把错误吞成空 reasons 的突变须失败 |

表中集合花括号仅为便于阅读的记法，实际断言为 §7.1 规定的有序数组。GR17–GR24 验证的是拟议内核状态映射，不替代 GR12/GR13 的真实 Windows 通道和权限实测，也不证明语义审核/授权来源真实性。

GR12 需独立于 GR13：不能以“候选不能写数据库”推导“不能冒充服务端”。测试必须同时包含正牌控制端成功对照和伪造者失败对照；若生产通道限制导致攻击无法到达认证路径，部署报告可记录边界拦截，但仍须用获批隔离测试通道触发相同认证适配器的不匹配对端路径。mock 测试和真实 Windows 身份实测分列，不能互相替代。

### 11.2 GR18 / GR20 的恢复集合对照（未来要求，未执行）

沿用 §11.1 的合成 fixture、精确 reasons 和伴生字段断言。各负向对照从同一合法前态独立分叉，保持最新 expected_revision、正确 generation、合法来源与其余绑定，除被测值外不变；断言确实到达 invalidations 精确匹配门，不以旧 revision、无来源等前置拒绝造成假绿。

| 子项 | 输入与序列 | 必须断言 |
| --- | --- | --- |
| GR18-a | 纯本体暂停于 p，L(X)=空；正确数组 `[p]`，及空、错值、无关 revision、额外项、重复项对照 | 正确值在新决定及其他条件满足时同世代恢复；语义差异 DECISION_NOT_FRESH、格式差异 FORMAT_INVALID；拒绝时状态/锁存/世代/事件数不变 |
| GR18-b | 本体 p 与依赖锁存集合 D 并存，依赖已恢复有效；正确值 `sorted({p} ∪ D)`；分别漏 p、漏 D 中一项、只给 p、混入无关项 | 仅精确全集可恢复；L(X) 仍只记录 D。删除自身 revision 要求或改成“包含一项即可”的突变须被检出 |
| GR18-c | 首次暂停 p1→合法恢复→再次暂停 p2；用最新 expected_revision 分别提交 `[p1]` 与 `[p2]` | 旧值单独触发集合门拒绝；p2 配新的适用决定才通过；p2 配旧决定另作来源/新决定门拒绝对照，不混同两种门 |
| GR20-a | X 先暂停于 p 再撤销于 r，L(X)=空；正确值 `[r]`，对照为空、`[p]`、`sorted({p,r})`、其他 revision | 仅 r 在完整新授权成立时建立下一世代；p 不再需要且不得附带。删除“禁止多项”、误把自身 p 留在所需集合的突变须由负向及正向分别检出 |
| GR20-b | X 撤销于 r，L(X)=D，D 含依赖的暂停及其后撤销事件；依赖已获准恢复/重绑条件成立 | 正确值恰 `sorted({r} ∪ D)`；漏 r、漏任一依赖事件、加自身旧 p 均拒绝。不因依赖撤销吸收其旧暂停锁存；不能只保留 D 最新一项 |
| GR20-c | X 世代 1 撤销 r1→合法重新授权世代 2→再次撤销 r2；用最新 revision、generation=2 验旧 r1 与当前 r2 | r1 拒绝；r2 与当前 L(X) 精确匹配且新决定满足才建立世代 3。旧历史仍在；先增世代再验锁存、接受任意旧撤销值的突变须失败 |
| GR18/20-d | 合法请求数组重复、乱序；正确集合但缺新决定；成功请求在后续失效后幂等重试 | 格式与新决定门各有独立拒绝；幂等只返回原事件及当前状态，不重新执行恢复、不清新锁存；衔接 GR07/GR08/GR23。乱序对照采用至少两项的合法集合构造，不能把单元素数组声称为乱序 |

以上补充不运行生产动作，不把精确集合成立解释为恢复已获批准，也不改变当前七项阻断或任何真实登记状态。

## 12. 文件范围提案及尚未冻结的阻断项

v0.1 仅新增本文；v0.2、v0.3 和本轮 v0.4 均仅修订本文，其他路径均不创建。将来代码范围提案：独立的严格协议模块、状态内核、来源适配器、通道适配器、管理/查询诊断入口，以及各自聚焦测试。**不在此杜撰已存在文件名或默认改生产脚本**；待 INTEGRATION_BASE 明确并只读枚举现有模式后，再逐文件冻结绝对路径/新增或修改/调用方/测试映射。未完成此步骤不可开始 G-R2。

| 阻断项 | 关闭材料 |
| --- | --- |
| F-R1-DEPLOY | §3 的部署路线、repo_id、全部实际根与 OS/认证身份裁定；可实测的权限策略 |
| F-R1-CHANNEL | 具体适配器/API/版本、端点与双向身份检查、长度/超时/断连规则；GR12 实测方法审定 |
| F-R1-SOURCE | 完整既有消息定位/字节/上下文重放；如需归档单独批准；不能以本稿转述替代 |
| F-R1-ROLE | §5.2 RoleGrant item/用途字段提案复审、实际任命范围投影、T17-v1 序列化投影与独立核验范围；无法表达的额外限制先补规格 |
| F-R1-STATE | 管理事件/恢复/依赖失效语义及其 schema 本稿提案获复审认可；§7.1/§7.2 cause、锁存、精确恢复集合及对应测试已获设计复审意见，仍未冻结；v0.4 的空数组约束及 GR04/GR05 补充待复审；初始化、恢复检查点和历史快照精确载体补齐 |
| F-R1-STORAGE | 事务存储/持久化/恢复组件与版本选择、事件/current/幂等原子性实测计划 |
| F-R1-FILES | 集成基准、固定 WIP 参考边界、精确代码/测试文件清单、受保护构建与依赖集合 |

本文已把三项复审补充落到 §7/GR04–07、§8/GR12–14；它们的语义提案可先审，但实测仍待 G-R2/G-R3。以上配置和载体未全部冻结时，只能称“规格草案”，不能称“G-R1 完成”或据此执行。

后续顺序：复审本文 → 用户裁定配置及补齐规格 → G-R1 冻结 → 独立 G-R2 授权 → 工具测试复审 → G-R3 部署及合成验收 → 独立 G-R4 真实登记。V/生产消费/提交推送及 M0-B 关闭仍另设授权，不在本链条自动发生。

本轮采用 brainstorming 技能的先设计后实现与方案比较纪律；按用户已指定的包外位置落盘，不另建规格副本。本文不是新的真实批准、核验或登记记录。

## 13. v0.2 修订记录（2026-09-23）

- 仅按用户授权补 cause 表与对应测试：§7.1 定义五个原有示例码及 absent 的 NOT_REGISTERED 诊断、触发/清除、多因并存和锁存规则；§8.1 引用该表，未新增响应字段。
- §11.1 增加 GR17–GR24 的精确集合、迁移、世代、传递依赖、重复请求、竞争和错误分支断言；均为未来要求，本轮未实现或运行。
- 原 v0.1 SHA：`70c7dd45db73e1bd2e702d681eccb3937f1e450a6d3482eb33839b822c01787d`，仅作修订前身份指针，不另复制旧文档。上位文件、A/S、候选与原包不变；§1 的用户原话“方案 v0.1 通过”保留。
- F-R1-STATE 及其余六项继续阻断；不冻结规格，不放行 G-R2，不部署、不登记、不生成 V、不提交推送、不关闭 M0-B。

## 14. v0.3 修订记录（2026-09-23）

- 按本轮“帮我补齐”的文档修订授权，在 §7.2 明确 paused/REINSTATE、active 且仅依赖阻断/REINSTATE、revoked/REAUTHORIZE 三类精确集合；§6.1 和状态表同步引用。
- 自身事件不进入 L(X)；REAUTHORIZE 排除被自身 REVOKE 替代的自身 PAUSE，但完整保留未解除依赖锁存要求。补 §11.2，强化 GR18/GR20 正反例、格式拒绝、旧值独立拒绝、世代及幂等竞争断言。
- 修订前 v0.2 SHA：`af822d18791792f870d69f7cd6150e1f5968fb6de170a0cef819b7a17c32e192`。只改本文；不扩 A/S/V 字段，不改原因码或部署配置；规则作为草案提交复审，不宣称已冻结或真实恢复已获授权。
- 本轮未改代码、未运行部署测试、不生成真实记录、不提交推送；G-R1 未冻结、G-R2 未放行，七项阻断保持。

## 15. v0.4 修订记录（2026-09-23）

- §6.1 钉死 REGISTER/PAUSE/REVOKE 的 invalidations 必须为空；PAUSE/REVOKE 非空为 FORMAT_INVALID，不改变恢复动作的精确集合、L(X) 或响应字段。
- GR04/GR05 增补三个合法迁移的空数组正例、非空独立负例、精确门到达断言与删除该门的突变要求；均为未来测试要求，本轮未实现或执行。
- 修订前 v0.3 SHA：`78be7e6cb9911ec6ee5dab8ccdbed1a2c7dd4c36966765cf46758e0dd84aca5b`。仅修订本文，不改变既有 A/S、原包或候选清单。
- 只读环境盘点不等于权限隔离或可信通道验收，不解除七项阻断；规格未冻结，G-R2 未放行，未部署、未登记、未生成 V、未提交推送，M0-B 未关闭。
