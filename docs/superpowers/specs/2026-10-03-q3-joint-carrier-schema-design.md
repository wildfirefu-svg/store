# Q3 生产接入联合载体 schema 草案 v0.1

2026-10-03；批次37；DRAFT / 待设计复审，非规格冻结。本文只定义拟议格式，
不生成载体实例、不改代码或实验数据库、不部署、不登记真实A，不生成V。
治理、恢复与真实材料接入裁定仍由用户保留；技术草案不能替代任何授权门。

## 1. 依据与成功标准

| 上位文件 | 本轮原始字节 SHA-256 |
| --- | --- |
| [接入边界 v0.1](2026-10-03-q3-production-admission-design.md) | `36e45c62bc4aed86853b83eefc439efab035f200e5b08400a40f816ad21b2d7f` |
| [G-R1 v0.4](../plans/notes/classic-distillation-m0/2026-09-17-01/2026-09-22-q3-gr1-registration-spec-draft.md) | `36a49473951d7215e20016a37eca7a1d84d0727a7a5b7a0c260e2dafe5ffa485` |
| [同宿主设计](../plans/notes/classic-distillation-m0/2026-09-17-01/2026-09-25-q3-single-host-design.md) | `da818b4ebe313d36463bf3db86045831512f0895dcb3fda856087a750ef43630` |

成功标准：启动/来源/历史/恢复11种配套载体各有闭世界字段与类型、空态、引用
方向及拒绝规则；明确外部认证不能由摘要自证；未来测试能够独立触达每个门。
不将“格式可表达”误称为来源真实性、最新性保持或生产存储已经解决。

当前HEAD=`3226bc8bc41c0f0becff8595eb2982eccbd17c3d`，非集成基准裁定。
48项实验输入摘要仍为
`c366befb04c39dc9bb6f58e8761e8ba774a3ed1e40cb448e9374cc9decc65048`。
943测试/139突变是批次34证据，本轮未重跑。仅读文档与实验源码，不读真实
A/S、原始消息、生产数据或活跃WIP；来源仍记“trae报告核验（本轮未重放）”。

## 2. 取舍、兼容性与通用规则

两种方案：把这些字段加进既有Event/SourceCheck，改动少但破坏闭世界身份，
且可能让Event与接受依据互含摘要；或另设版本化配套载体，引用单向但生产
存储需单独设计。**本文推荐后者，尚未采纳为实施规格**。

源码依据：[实验存储](../../../experiments/q3-registration/q3_registry_store.py)
的_load/apply使用固定四表并重新调用模型；[模型](../../../experiments/q3-registration/q3_registry_state.py)
的apply调用同一oracle；[协议](../../../experiments/q3-registration/q3_registry_protocol.py)
明确验证现有请求字段。本轮重读其源码，不把拟议载体说成这些模块已有能力。

A/S/V、TaskScope/RoleGrant、MessageRef、SourceCheck、MutationRequest、Event、
Query/MutationResponse及错误响应字段集一律不变。实验库是synthetic-1四表，
不能直接添加表/列后称兼容；本文的同事务配套关联是未来生产存储要求，非迁移。

所有新载体顶层均另有必填 `schema_version,record_type`，前者恰字符串`1.0`，
后者恰§3所列值；未知版本/类型/键、缺键、重复JSON键、BOM、非严格UTF-8、
非法Unicode、NaN/Infinity拒绝。只允许规定的精确类型，不strip、不转型。
canonical算法与G-R1一致：sort_keys、ensure_ascii=False、紧凑分隔符、UTF-8、
无尾换行；摘要计算对象是完整载体原字节，不含自哈希字段。

- `Text`：原样非空白字符串；`UInt`：非bool的非负整数；`Pos`：严格正整数。
- `SHA`：小写64hex；`OID`：完整40位小写hex。本剖面不接受短SHA或自动解析HEAD。
- `Actor`恰`{actor_id,actor_kind}`，actor_id=Text，actor_kind仅user/ai_agent；
  字符串不是身份认证。
- `CarrierRef`恰`{record_type,sha256}`；record_type仅§3枚举，sha256=SHA，
  解析后复核具体期待类型。
- `Head`恰`{revision,event_sha256,acceptance_sha256}`：revision=UInt；0时两摘要
  必须null，正数时两者必须SHA。双摘要分别是最后Event/配套接受链头，不互相替代。
- `Principal`恰`{purpose,sid}`；purpose仅governance_admin/service/query/candidate，
  sid为Text，必须再由受保护身份适配器核对实际SID，不以格式证明权限。
- `Root`恰`{purpose,path}`；purpose仅program/config/control/evidence/diagnostic，
  path为原样绝对Windows路径字符串；路径含糊、重解析点策略无法表达则阻断。
- `BuildFile`恰`{path,byte_length,bytes_sha256}`：唯一规范相对路径、UInt、SHA；
  不允许绝对路径、反斜杠、空段、`.`/`..`，依赖全枚举还须独立构建审计。
- `Assignment`恰`{actor,task_scope_sha256,item_numbers,purposes,appointment_messages}`。
  actor=Actor，task_scope_sha256=SHA；
  item_numbers为非空升序唯一Pos数组且均1–17；purposes为非空字典序唯一数组，
  仅verify_authorization；appointment_messages是非空MessageRef数组。
  仅初始核验任命使用。
- `RecoveryVerifier`恰`{actor,appointment_messages}`，actor=Actor且kind=ai_agent，
  appointment_messages为非空MessageRef数组；仅核对固定RecoveryPlan的来源/
  用户恢复决定，不授作出恢复决定的权限。
- `Qualification`是精确union：bootstrap分支恰
  `{kind,bootstrap_mandate,assignment_index}`（kind=bootstrap、指定类型CarrierRef、
  Pos的1起始索引）；recovery_bootstrap分支恰
  `{kind,bootstrap_mandate,verifier_index}`（kind=recovery_bootstrap、指定类型
  CarrierRef、Pos的1起始索引）；registered分支恰`{kind,role}`（kind=registered、GenerationRef）。
  registered.role.object.kind必须role_grant；禁止三分支混键。bootstrap仅用于
  初始TaskScope/RoleGrant核验，不授普通A/S/状态恢复/数据库恢复权限。
  recovery_bootstrap索引config.recovery_verifiers，仅database_recovery归属核验
  可用。此任命独立来自用户，不用T17业务RoleGrant暗中扩数据库恢复权限。

MessageRef/ObjectRef/GenerationRef沿用G-R1原字段。数组除消息时间线外均按
本文指定键排序并拒绝重复；所有MessageRef数组默认按(conversation_id,message_id)
字典序唯一，window消息按position排序。解析器不得替请求排序/去重。所有字段必填，仅
明确可null的头摘要、前驱引用和可选条目号可null；空数组不等于未知或缺失。

## 3. 闭世界顶层字段表（全部为新提案）

下表“其余精确字段”与公共两字段相并即完整顶层集合；不是实例、数据库表
或已存在API。不存在`approved`、`PASS`、签名占位或默认管理员字段。

| 载体 / record_type | 其余精确字段 |
| --- | --- |
| BootstrapConfig / q3_bootstrap_config | repo_id, database_id, integration_base, build_files, roots, principals, governance_actor, recovery_actor, source_profile_sha256, channel_profile_sha256, storage_profile_sha256, initial_verifiers, recovery_verifiers |
| BootstrapMandate / q3_bootstrap_mandate | repo_id, config, configuration_messages, administrator_messages, recovery_authority_messages, verifier_messages, risk_messages |
| SourceWindow / q3_source_window | repo_id, provider_id, sequence, previous_window_sha256, messages |
| DecisionProjection / q3_decision_projection | repo_id, purpose, subject, decision_actor, decision_messages, context_messages, restrictions |
| SourceEndorsement / q3_source_endorsement | repo_id, projection, verifier_actor, qualification, confirmation_messages |
| AdmissionContext / q3_admission_context | repo_id, database_id, bootstrap_mandate, prefix, source_windows, request_sha256, decisions, qualifications |
| HistoricalAcceptance / q3_historical_acceptance | repo_id, database_id, revision, event_sha256, admission_context, previous_acceptance_sha256 |
| ReplayInventory / q3_replay_inventory | repo_id, database_id, head, entries |
| LatestnessCheckpoint / q3_latestness_checkpoint | repo_id, database_id, provider_id, sequence, previous_checkpoint_sha256, head, pending |
| RecoveryPlan / q3_recovery_plan | repo_id, database_id, bootstrap_mandate, inventory, checkpoint, expected_head, pending_resolution |
| RecoveryBasis / q3_recovery_basis | repo_id, database_id, recovery_plan, decisions, source_windows |

跨载体repo_id/database_id均为Text且与启动固定值全等，不允许候选任意换库。
此处不填实际根/SID/部署组件/来源文件路径；未裁定实参时不得生成有效配置。

## 4. 启动绑定及来源目录

### 4.1 BootstrapConfig / BootstrapMandate

Config的integration_base=OID；build_files非空按path排序且唯一；roots恰5个
purpose、principals恰4个purpose，均按purpose排序，四SID必须两两不同。
governance_actor/recovery_actor为Actor且kind=user；initial_verifiers为非空
Assignment数组，按(actor_id,task_scope_sha256)排序且键唯一，actor.kind=ai_agent。
recovery_verifiers为非空RecoveryVerifier数组，按actor_id升序唯一，实际主体
任命仍待用户裁定，不能由Codex填自己。两个核验数组的索引只适用各自Mandate。
profile三个摘要为SHA，分别指必须另外冻结的完整来源/通道/存储剖面原字节，
不把名称或不完整程序路径表当作剖面。无法表达额外限制时拒绝，不放入自由文本。

Mandate.config只指BootstrapConfig；五个messages字段各为非空MessageRef数组。
逐项核对配置、管理员任命、恢复裁定权、初始核验者范围和已接受残余风险；
允许同一消息明确覆盖多个用途，不允许助手说明代用户任命。其repo与config同值。
配置摘要确认在候选外留存/认证，不反写config或mandate，也不由它们自证。
读取启动材料资格来自用户任命及受保护启动入口，不要求待登记RoleGrant证明
自身。Mandate只固定来源绑定，不自动证明当前任命有效或启动/登记已获许可。

### 4.2 SourceWindow：材料覆盖与当前性

provider_id=Text，sequence=Pos；sequence=1时previous_window_sha256=null，其后
为SHA并对应同provider完整前序，禁止回退或跳序。messages非空，各元素恰
`{position,ref}`，position是本provider线性化序列的Pos，ref=MessageRef；按position
升序唯一，(conversation_id,message_id)也唯一。跨会话顺序由provider协议认证，
不是日志行号或时间戳。新window须保留旧ref与position原值并只追加，不能删改。

该目录必须覆盖已裁定治理来源范围内截至取得时点的全部相关决定（包含任命、
确认、失效与相反决定），不能由候选先选“有利片段”再签发。配套来源剖面
必须定义哪些会话/入口属于完整范围、如何持续保持/认证当前window及跨进程
锁定本次裁决期间的序列；这些机制**尚未选择**。目录自哈希、长数组、sequence
变大或本机时间戳均不证明完整/最新；提供者无法认证、范围不全或相反决定
不可解析时AUTHORITY_UNAVAILABLE。当前性不可证禁止新请求，历史仍可按原
已验window重放；合法较晚撤销不抹旧window，旧bytes被改则历史仍拒绝。

MessageRef摘要只核对所采用表示。原805字节批准口径（含终止符）保持，
新载体canonical口径不能替代它。读取原日志/归档仍须另有范围授权。

## 5. 决定投影、归属确认与同快照准入

### 5.1 DecisionProjection / SourceEndorsement

purpose仅`role_appointment,task_scope,semantic_confirmation,field_approval,
approval_confirmation,state_change,database_recovery`。新增用途仅属于本文
DecisionProjection，不扩既有SourceCheck枚举；database_recovery不生成它。
subject为以下精确union，decision_actor=Actor：

- artifact分支恰`{kind,object,item_number}`，kind=artifact，object=ObjectRef，
  item_number为null或1–17的Pos。task_scope用途仅task_scope对象/null；
  role_appointment仅role_grant对象/null；semantic_confirmation仅S；
  field_approval/approval_confirmation仅A；后三项必须精确条目号。
- mutation分支恰`{kind,request_sha256}`，kind=mutation、SHA，仅state_change。
  摘要绑定完整MutationRequest的action/目标/世代/失效全集/依赖，不用目标SHA代替。
- recovery分支恰`{kind,plan}`，kind=recovery、RecoveryPlan的CarrierRef，
  仅database_recovery；决定须由config.recovery_actor作出。

bootstrap用途不生成此投影，专用Mandate核验避免初始化循环；未知purpose
按FORMAT_INVALID拒绝，合法purpose配错subject按SCOPE_MISMATCH拒绝。
artifact的data字段批准及最终确认只能是所裁定user；S内容确认可来自被任命
reviewer，H_S认可必须用户决定，分别投影，不把AI内容确认当用户认可。
semantic_confirmation下需两份投影分别核对这两种主体和消息，不合并来源。

decision_messages为非空MessageRef数组；context_messages为可空MessageRef数组。
各数组内ref按(conversation_id,message_id)字典序唯一；同一ref不同时出现在
两数组。来源顺序另从SourceWindow.position核对，不能把字典序当时间顺序。
restrictions必须恰为按字典序排序的以下六值集合：
`diagnostic_only,no_V,no_data_write,no_commit_push,no_M0B_close,no_production_consume`。
决定需具有这些限制且完整绑定用途/对象；更窄的额外条件本格式无法表达则
拒绝并补规格，不能删限制。数据字段批准仍承认既有一条，不把不写入解释为
未批准，也不从此投影获得实际写入权。

Endorsement.projection指DecisionProjection；qualification按§2；verifier_actor
必须与该资格主体全等；confirmation_messages非空按ref字典序唯一，逐条归属
受任核验者并明确确认projection完整摘要/用途。这不是让管理员填写核验者名字。
每条消息需在本次window中且按其position核验确认先后；消息完整表示及来源
归属认证不得来自载体自述。投影自己不包含此确认/Endorsement/window摘要，
避免“消息说投影hash，而投影又含该消息hash”的循环。不得用verified字段
或confirm=True替代真实归属；正常后来撤销与历史归属造假分别处理。

### 5.2 AdmissionContext

bootstrap_mandate必须指定类型CarrierRef；prefix=Head，request_sha256=SHA。
source_windows非空SourceWindow引用，按(provider_id,sequence)唯一排序，同一
provider本次只用一份当前完整window。decisions非空数组，每项恰
`{projection,endorsement}`，引用对应类型，按projection.sha256升序唯一且
Endorsement.projection与之全等。qualifications为非空Qualification数组，
按完整canonical字节排序唯一，恰覆盖全部需要角色/初始核验任命的资格，
不可额外塞权限。初始TaskScope/RoleGrant决定主体按Mandate及config.governance_actor
独立核对，不要求尚未登记的user_data_approver RoleGrant证明自己；不为其
伪造bootstrap核验者资格。普通A/S决定/核验所需业务角色按registered分支核对。
全部Projection决定/上下文消息、Endorsement确认及任命消息必须在适用window
中逐ref全等定位，不只检查存在相同message_id。各外部固定载体与SourceCheck
均按其完整原字节核验；未使用的决定/重复归属或不完整用途覆盖拒绝。

该上下文在接受Event前形成；prefix等于请求expected_revision处完整双链头，
全部资格在该前态验证、请求依赖由协调器重算。bootstrap资格仅准初始两种
投影，普通A/S及状态变更核验使用registered角色世代；管理员身份独立按通道
及Mandate核验，不由这些业务角色授OS权限。
请求decision_checks指已有SourceCheck，与decisions逐用途/来源对应；不得将
DecisionProjection摘要偷塞到既有SourceCheck数组。初始投影使用候选外任命
核验对应SourceCheck归属，实验read_check的RoleGrant回调不是生产实现。
所有bootstrap/recovery_bootstrap资格必须指向Context所用Mandate，或Basis
所引Plan的Mandate，不得跨配置借用任命索引。

来源window、资格、请求及prefix须在同一串行裁决快照固定；取window之后的
撤销不能遗漏或与旧prefix拼接。协调器必须通过剖面提供的完整性/串行机制
证明确实达到该点；做不到不准入。恢复动作的决定position必须晚于全部所需
失效Event接受时所绑定来源window的完整边界，而非仅晚于旧暂停/撤销消息。
该边界须由来源剖面的串行协议保持至相应Event提交，不能用后读window倒造。
跨provider无经认证的可比较先后时拒绝；决定还须明确引用对象/世代/revision全集。改expected_revision
或observed_revision整数不构成新决定。幂等读取不新建Context或重新恢复。

## 6. 历史接受依据与完整历史库存

HistoricalAcceptance.revision=Pos；event_sha256=SHA；admission_context指定类型
引用；revision=1时previous_acceptance_sha256=null，其后为上项SHA。Context
prefix.revision恰revision-1，prefix双摘要恰对应Event/Acceptance前驱。
Event的repo/revision/request_sha256必须分别等于本项/Context；request原字节
仍按既有算法，Event字段不新增acceptance引用，request也不反向引用它。

Event、唯一配套Acceptance、current投影、幂等索引必须同一生产事务提交；
每个revision恰一对，无孤儿、多值、缺项或错库，摘要/字节分别复核。新的
关联存储布局须另冻，不能直接改实验精确四表。缺接受依据不得靠新oracle
现场补造；也不能把“曾PASS”当原字节/任命前态的替代证明。

ReplayInventory.head=Head；entries数组每项恰
`{revision,event_sha256,acceptance_sha256}`，revision=Pos、两SHA；严格从1
连续到head.revision，0时entries=[]且两head摘要null，正数时末项等head。
库存只列引用，不声称已经验证；消费方必须从受保护解析器取得同一已验
Event/Acceptance/Context/来源字节，验证完整链与逐事件prefix，再独立重算
current/幂等索引等生产缓存。缓存格式/SQL布局另冻，不把摘要匹配当缓存正确。

历史在事件i的prefix i-1验证当时资格；之后正常PAUSE/REVOKE不判旧事件伪造。
当前资格则按最终完整历史和当前SourceWindow验证；可明确判断的暂停/撤销
返回现有blocked诊断，不把它变为历史损坏。旧来源换字节、旧归属伪造或
历史当时就不具资格仍拒绝，不因后来正常撤销获得豁免。

## 7. 独立最新性检查点、恢复计划与恢复依据

### 7.1 LatestnessCheckpoint

provider_id=Text，sequence=Pos；首项previous_checkpoint_sha256=null，其后
为SHA且同provider连续。head=Head；pending是可空数组，非空时每项恰
`{request_id,request_sha256,parent,event_sha256,acceptance_sha256}`：Text、SHA、
Head、SHA、SHA；按request_id升序唯一。只允许紧接head的**一个**尚未定案
提交（pending长度最多1）；接受端单写且未决时停止新写/有效查询。

head是提供者已独立确认的提交对，不是最后送达成功响应的数字；pending
固定该下一提交完整身份，可能尚未提交，也可能DB已提交而保持更新未确认。
parent必须全等head。它不以字段名裁定DB是否提交，更不允许调用者填写未知
摘要或把空pending当“我不知道”；身份未固定/结果不可证保持RECOVERY_REQUIRED。
真正保持组件、权限、首次已知空头来源、读新鲜度与commit/确认先后协议
仍未选择；提供者不能是待恢复数据库/同盘自造文件/候选或自报管理员。
这些字段不证明提供者独立性或不能回滚。查不到受信最新checkpoint则阻断。

### 7.2 RecoveryPlan / RecoveryBasis

Plan.bootstrap_mandate、inventory、checkpoint必须对应指定类型CarrierRef；
expected_head=Head；pending_resolution仅`none,not_committed,committed`。
Plan不含恢复决定或Basis摘要，因此用户可先针对固定Plan作决定而不形成循环。
比对与允许范围精确如下，不接受区间、自动跳头或“采用最新”自由文本：

1. pending=[]：resolution=none；inventory.head=expected_head=checkpoint.head。
2. 单pending且独立核清确实未提交：resolution=not_committed；两head均仍为
   checkpoint.head，且不得发现该提交。未核清不能靠缺DB行就认定未提交。
3. 单pending且独立核清确实已提交：resolution=committed；两head均为
   `{revision:checkpoint.head.revision+1,event_sha256:pending.event_sha256,
   acceptance_sha256:pending.acceptance_sha256}`，完整请求ID/负载必须一致。

上述事实必须连同Plan摘要在恢复决定及核验材料中明确消费；落后、其他超前、
pending身份不符或未决结果未知全部阻断，不删除事件、不自动扩范围。
恢复许可本身不把checkpoint推进为新head；真实提供者先依获批协议完成
核实/更新且重新认证当前性后，才允许恢复为服务态。该协议缺失仍阻断，
不能用一份committed Plan悄悄替代独立保持更新。丢响应按原request_id查回，
不盲重发；普通故障异常不是介质断电实测。

Basis.recovery_plan指定类型引用；decisions的形态/排序同Context，恰覆盖
database_recovery用途及相应核验，不消费state_change为数据库恢复授权。
source_windows形态同Context，来自当前受信来源；DecisionProjection.subject.plan
必须等于该Plan，decision_actor须为config.recovery_actor。核验资格必须是
recovery_bootstrap分支，来自当前独立核实的恢复核验任命；registered的T17
业务RoleGrant不能表达数据库恢复职责，故在此拒绝。不能从待核库缓存或
恢复决定自报名字推导资格。
若有循环资格依赖或无法独立重放任命，保持不可用，不让恢复动作任命自己。

Basis只是证据载体，既不含ready/权限票据也不设TTL。服务内恢复结果绑定
本次认证会话、Config/Mandate、构建、SourceWindow与Checkpoint及完整head；
断连/配置构建或已知头变化/资格或来源失效时阻断重核。会话上下文不序列化
成可转交的许可。恢复不产生业务Event、不清L(X)、不重批或重发生产操作。

## 8. 单向引用与原子关联纪律

下列箭头表示后者引用前者，不表示自动授予权限：

```text
配置原字节 → BootstrapMandate（独立用户任命/确认）
原决定消息/既有客体或完整请求/RecoveryPlan → DecisionProjection
DecisionProjection → 确认消息 → SourceEndorsement
消息集合 → 当前SourceWindow
Mandate + 前缀Head + Window + Projection/Endorsement → AdmissionContext
已验请求 → Event；Event + Context + 前Acceptance → HistoricalAcceptance
Event/Acceptance对 → ReplayInventory
独立保持源 → LatestnessCheckpoint
Mandate + Inventory + Checkpoint → RecoveryPlan
RecoveryPlan + 新恢复Projection/Endorsement + 当前Window → RecoveryBasis
```

RecoveryPlan的决定链在其形成之后，Basis不反写Plan/Checkpoint；Checkpoint
不引用Plan/Basis。SourceWindow只含消息ref，不含Projection/Endorsement摘要；
Projection不含其确认消息/window，避免消息全文摘要造成隐藏环。历史Context
只引用以前的前缀，不引用接受它的新Event/Acceptance；业务请求仍只含原
SourceCheck摘要，不能反向含Context/Acceptance。所有CarrierRef按期待类型
解析并做访问栈环检测，摘要一致不豁免类型/来源/环拒绝。

同事务写入仅指Event与配套依据/current/幂等，**不假定SQLite与外部保持者
存在跨组件原子事务**。其故障窗口由pending表达和后续单独协议处理；该协议
尚缺，STATE/STORAGE实效未关闭。独立保持源或当前来源不可证就停止服务。

## 9. 拒绝映射与未来schema验收（未实施/未执行）

| 触发 | 既有类别/exit |
| --- | --- |
| 未知字段/版本/union、重复键/数组、乱序、错误类型/null/非canonical | FORMAT_INVALID / 1 |
| 摘要/字节/期待类型/库或repo绑定不符 | IDENTITY_MISMATCH / 1 |
| 用途/条目/subject或额外限制不符、试图扩权 | SCOPE_MISMATCH / 1 |
| 来源归属/任命不成立、助手转述代批准、自证/循环资格 | APPROVAL_INVALID / 1 |
| 恢复决定未适用本失效全集/先后不成立 | DECISION_NOT_FRESH / 1 |
| 已知业务依赖确实blocked | REVIEW_BLOCKED / 1；查询可判定时按原诊断返回blocked |
| 来源/通道当前性不可证或资料不可取得 | AUTHORITY_UNAVAILABLE / 3 |
| 历史链/接受关联缺损、恢复basis/最新性或结果不明 | RECOVERY_REQUIRED / 3 |

未知/混合故障不返回成功或空reasons；恢复阶段遇来源不可用保持恢复闸门，
可报告其根cause但不伪造READY。退出0只表示诊断/事务完成，不授任何生产许可。

| 编号 | 同一合法前态的独立对照 / 必须检出 | 对应既有方向 |
| --- | --- | --- |
| JC01 | 11类型正例；逐键删/多、版本/union错、bool冒整数/null/短SHA | PA02 / GR01 |
| JC02 | 独立Mandate与初始任命；RoleGrant自证、默认当前SID/HEAD/空配置 | PA01–03 |
| JC03 | 原消息同缓冲区；805口径换正文/终止符、读取后替换确实触发 | PA04–05 / GR09 |
| JC04 | projection→确认→window无环；伪签发/后向hash/助手代用户 | PA05 / PA15 |
| JC05 | 完整当前window；旧window回放、漏相反决定、并发更新混合快照 | PA06–09 |
| JC06 | Event唯一关联同事务；缺/多Acceptance、错prefix/request、只落半对 | PA12 / PA15 |
| JC07 | 正常较晚撤销保留历史、当前blocked；伪造当时资格/改旧来源仍拒绝 | PA14–15 |
| JC08 | 完整库存/独立头；四表及配套链一致回滚、同盘自证/回退sequence | PA10–11 |
| JC09 | 单pending两种核实结果；DB提交/保持失败/响应丢失分别注入 | PA12–13 |
| JC10 | 固定Plan先于决定；旧决定换Plan、错恢复主体、state_change充恢复 | PA08 / PA10 |
| JC11 | 恢复后配置/构建/源/已知头失效；旧会话结果复用、恢复清L(X) | PA17 / GR19 |
| JC12 | 拒SyntheticDecision/Witness/任意callable；无通道认证先消费字段 | PA16 / PA18 |

负例保持其余来源/资格/当前revision合法，断言实际到达目标门及拒绝无成功
事件/关联/世代变化。删除同字节、独立任命、完整来源、精确请求绑定、历史
验真、配套原子性、独立最新性、恢复决定或会话失效门分别必须使对应例失败。
JC是未来合成测试要求，不冒称当前运行器新增突变，不替代GR12–14真实系统实测。

## 10. 尚未关闭的门与下一有限项

本文精确的是序列化/绑定提案，不是已冻结的真实来源、认证或事务协议。
配置剖面、完整来源提供者及原材料接入、外部最新性保持者及pending解决/
commit确认协议、生产存储布局/受保护构建、实际主体/SID/根/基准和通道机制
仍需定义与裁定。七门不整体关闭；不重复既有数据批准，不部署或归档真实消息。

下一有限技术项：**最新性保持与提交确认协议设计草案**，逐窗口定义写前
pending身份保持、DB提交、外部确认、响应、未决核实与恢复失效；比较可实现
方案及同宿主独立性前提。不选择用户恢复决定、不生成Checkpoint或Basis，
不靠当前同盘文件降低标准。本文先交复审，后续实现仍须规格/范围授权。

本批只新增本文并在README/CLOSEOUT/实施计划加指针；未改上位文档、代码、
测试、A/S/V/证据包/WIP或Git历史。本轮静态核验结果在批次37计划记录，
不把文档检查或历史测试当本轮业务测试通过；G-R1未冻结，M0-B未关闭。
