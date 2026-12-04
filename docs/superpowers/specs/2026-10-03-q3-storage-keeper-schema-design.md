# Q3 生产存储布局与保持者操作载体规格草案 v0.1

2026-10-03；批次39；DRAFT / 待设计复审，不冻结规格或授权实现。
仅定义拟议布局/序列化及未来验收；不执行DDL、生成实例、复制真实材料、
改实验库/源码/测试、部署、登记A或生成V。用户仍保留治理/恢复裁定权。

## 1. 依据与本轮身份

| 上位文件 | 本轮原始字节 SHA-256 |
| --- | --- |
| [提交协议 v0.1](2026-10-03-q3-latestness-commit-protocol-design.md) | `06327c425b54da929e232fe1d1feaabee809e814cc31a6a1868eff89a1a28cfc` |
| [联合载体 v0.1](2026-10-03-q3-joint-carrier-schema-design.md) | `e0fa2b646025c1dc58aa5302df764399891fc8ce8377e424cb2273eb2002fef5` |
| [G-R1 v0.4](../plans/notes/classic-distillation-m0/2026-09-17-01/2026-09-22-q3-gr1-registration-spec-draft.md) | `36a49473951d7215e20016a37eca7a1d84d0727a7a5b7a0c260e2dafe5ffa485` |
| [同宿主设计](../plans/notes/classic-distillation-m0/2026-09-17-01/2026-09-25-q3-single-host-design.md) | `da818b4ebe313d36463bf3db86045831512f0895dcb3fda856087a750ef43630` |

HEAD=`3226bc8bc41c0f0becff8595eb2982eccbd17c3d`，非集成基准裁定；48项实验
输入按[CLOSEOUT §1](../../../experiments/q3-registration/CLOSEOUT.md)复算仍为
`c366befb04c39dc9bb6f58e8761e8ba774a3ed1e40cb448e9374cc9decc65048`。
943 passed/139突变仅批次34证据，本轮未重跑。不读取真实A/S/原日志/生产
数据正文/WIP；来源核验仍记“trae报告核验（本轮未重放）”。

成功标准：表/列/约束和载荷域闭世界，闭包/缓存双向复算，操作/ACK/写者/
技术证明字段精确且无循环；身份认证、结果证明与格式自述明确分开。
不能由本文宣布七门关闭。以下技术选型均是提案，不代配置/资源裁定。

## 2. 布局选择、类型及连接纪律

两种SQL布局：Event与Acceptance合一表较短；分表便于分别按已有原字节解析，
但必须有双向配对约束。本文推荐后者，**独立版本q3-production-1、七表**。
不是在实验synthetic-1四表暗增字段/表，也不从实验库自动迁移或接入真实A。

全表STRICT。精确表/列/主外键/唯一约束按§3，不允许额外用户表、view、
trigger或显式索引；SQLite为约束生成的内部autoindex须与该DDL对应，不能
仅按名称前缀豁免。加载逐项核对结构与连接设置，未知布局阻断而非尝试升级。
连接在事务外启用并读回foreign_keys=1，COMMIT前及恢复时检查外键；
STRICT仍允许部分无损类型转换，不代JSON边界的原始类型/非bool整数校验。
参见[STRICT规则](https://www.sqlite.org/stricttables.html)、[外键启用纪律](https://www.sqlite.org/foreignkeys.html)。
版本/构建、journal/synchronous、介质与备份完整剖面尚未冻结，不因DDL可读
宣称持久性或隔离成立。所有会话先验剖面/实际fencing，后处理业务载荷。

SQL整数容量上限为9223372036854775807；协议UInt/Pos仍无此新上限。合法
协议整数超过容量时阻断并报告RECOVERY_REQUIRED，不改判FORMAT_INVALID、
截断或换世代；达到容量前停止增长，后续迁移须另设计/授权。本版不实施。

## 3. 精确DDL提案（本轮不运行）

digest列的SHA格式/原字节身份由§4严格校验；外键只证明行存在，不证明摘要。
下面是完整建表文本，无IF NOT EXISTS、自动默认库身份或写权限触发器。

```sql
CREATE TABLE meta (
 id INT PRIMARY KEY CHECK(id=1), layout_version TEXT NOT NULL CHECK(layout_version='q3-production-1'),
 repo_id TEXT NOT NULL, database_id TEXT NOT NULL, revision INT NOT NULL CHECK(revision>=0),
 event_digest TEXT, acceptance_digest TEXT,
 CHECK((revision=0 AND event_digest IS NULL AND acceptance_digest IS NULL) OR
       (revision>0 AND event_digest IS NOT NULL AND acceptance_digest IS NOT NULL)),
 FOREIGN KEY(revision,event_digest) REFERENCES events(revision,event_digest),
 FOREIGN KEY(revision,acceptance_digest) REFERENCES acceptances(revision,acceptance_digest)
) STRICT;
CREATE TABLE payloads (
 domain TEXT NOT NULL, digest TEXT NOT NULL, byte_length INT NOT NULL CHECK(byte_length>=0),
 raw BLOB NOT NULL CHECK(length(raw)=byte_length), PRIMARY KEY(domain,digest),
 CHECK(domain IN ('A','S','task_scope','role_grant','source_check','message','evidence_blob',
 'mutation_request','q3_registry_event','q3_bootstrap_config','q3_bootstrap_mandate',
 'q3_source_window','q3_decision_projection','q3_source_endorsement','q3_admission_context',
 'q3_historical_acceptance','q3_replay_inventory','q3_latestness_checkpoint',
 'q3_recovery_plan','q3_recovery_basis'))
) STRICT;
CREATE TABLE events (
 revision INT PRIMARY KEY CHECK(revision>0), event_digest TEXT NOT NULL UNIQUE,
 event_domain TEXT NOT NULL CHECK(event_domain='q3_registry_event'),
 acceptance_digest TEXT NOT NULL, UNIQUE(revision,event_digest),
 FOREIGN KEY(event_domain,event_digest) REFERENCES payloads(domain,digest),
 FOREIGN KEY(revision,acceptance_digest) REFERENCES acceptances(revision,acceptance_digest)
 DEFERRABLE INITIALLY DEFERRED
) STRICT;
CREATE TABLE acceptances (
 revision INT PRIMARY KEY CHECK(revision>0), acceptance_digest TEXT NOT NULL UNIQUE,
 acceptance_domain TEXT NOT NULL CHECK(acceptance_domain='q3_historical_acceptance'),
 event_digest TEXT NOT NULL, context_digest TEXT NOT NULL,
 context_domain TEXT NOT NULL CHECK(context_domain='q3_admission_context'),
 UNIQUE(revision,acceptance_digest),
 FOREIGN KEY(acceptance_domain,acceptance_digest) REFERENCES payloads(domain,digest),
 FOREIGN KEY(context_domain,context_digest) REFERENCES payloads(domain,digest),
 FOREIGN KEY(revision,event_digest) REFERENCES events(revision,event_digest)
 DEFERRABLE INITIALLY DEFERRED
) STRICT;
CREATE TABLE event_payloads (
 revision INT NOT NULL, domain TEXT NOT NULL, digest TEXT NOT NULL,
 PRIMARY KEY(revision,domain,digest),
 FOREIGN KEY(revision) REFERENCES events(revision),
 FOREIGN KEY(domain,digest) REFERENCES payloads(domain,digest)
) STRICT;
CREATE TABLE current (
 id INT PRIMARY KEY CHECK(id=1), projection BLOB NOT NULL
) STRICT;
CREATE TABLE requests (
 request_id TEXT PRIMARY KEY, request_digest TEXT NOT NULL, event_revision INT NOT NULL UNIQUE,
 event_digest TEXT NOT NULL,
 FOREIGN KEY(event_revision,event_digest) REFERENCES events(revision,event_digest)
) STRICT;
```

meta/current各恰一行；events与acceptances各严格1..revision一对，双方摘要及
原字节均全等。SQL表互相引用是物理关联，不把反向摘要添加到Event JSON。
除了meta/current受控更新，历史行只追加；同(domain,digest)复用须原字节
相等，拒绝UPDATE/DELETE/REPLACE。SQL约束/禁止语句不是候选权限隔离证明。
新Event、Acceptance、新载荷及关联/current/requests均按提交协议P3同事务；
拒绝/回滚不留下半对或新孤儿。消息等字节含在备份中，权限不止针对主库文件。

## 4. 域、闭包、缓存与幂等库存

20个域：4种既有ObjectRef.kind原值；source_check；message；evidence_blob；
mutation_request；q3_registry_event；联合载体11种record_type。前11种配套
类型的CarrierRef枚举不扩，ObjectRef.kind不扩，不设V载荷域或发布入口。
JSON域按各自既有schema解析；需canonical者比对同一原字节，不统一重编码
原工件。message按MessageRef原表示，805字节终止符保持；evidence_blob用于
已获准来源/证据原blob，不把完整记录身份哈希错当聚合blob摘要。

闭包算法：从本次Event、Acceptance及完整请求为根，按以下**字段边**展开；
逐ref校验期待类型/域、完整字节摘要、repo/database及访问栈。不是扫描64hex。

| 引用来源 | 允许展开的边 |
| --- | --- |
| Event.request | 对应mutation_request原字节、decision_checks→source_check、target/dependencies→对应ObjectRef原字节；世代须在历史前态解析 |
| Acceptance | admission_context及previous_acceptance对应已提交历史对 |
| Context/Mandate/Config/Window/Projection/Endorsement | 联合载体明确的CarrierRef、Qualification/GenerationRef、ObjectRef及MessageRef字段；按用途期待类型，不能跨Mandate |
| SourceCheck/TaskScope/RoleGrant/A/S | 只展开下方§4.1逐字段映射及其固定输入选择规则；不得临时增加“验真所需”自由边 |
| prefix/历史GenerationRef | 以前的事件与接受对按1..前态库存验真；取所需对象及资格，不伪造未来世代 |

Event.request_sha256、pending候选身份、构建/剖面摘要或理由自由文本不是自动
载荷边。构建/剖面从已认证部署配置核验，不能因未在payloads就补拷整个构建。
历史前驱对的闭包由其event_payloads独立核验，本项关联不重复枚举全部祖先；
因此本项必要集合是本次根及其字段边所需字节，遇已提交前驱对停止递归并
另验前驱库存。event_payloads与此集合双向全等（缺/额外均拒绝），payloads
整体集合与全部修订关联并集全等；不允许任意无用消息进入库。

### 4.1 既有五类型的精确边

表中“原”指完整原始字节SHA256，“记”指完整记录canonical字节SHA256（不
strip/裁字段），两者虽都入evidence_blob但期待语义不同，不能跨角色替代。
数字基数指每条字段或数组元素必需的唯一解析结果；不同路径同字节复用行，
不因此吞掉历史聚合的重复目标。所有未列字段均是非边，按本类型schema
验值但不由其字符串展开载荷；下方固定输入规则亦是闭世界规则的一部分。

| 精确字段/条件 | 目标domain、摘要口径 | 基数/展开规则 |
| --- | --- | --- |
| SourceCheck.messages[] | message、ref.bytes_sha256原 | 每ref恰1，长度/表示/消息身份/角色核对 |
| SourceCheck.target_sha256，purpose=role_appointment | role_grant、原 | 恰1，与Context投影subject.object全等 |
| 同字段，purpose=task_scope | task_scope、原 | 恰1，同上 |
| 同字段，purpose=semantic_confirmation | S、原 | 恰1，同上；AI内容/用户认可分别核对 |
| 同字段，purpose=field_approval或approval_confirmation | A、原 | 恰1，同上 |
| 同字段，purpose=state_change | request.target.kind指定的A/S/task_scope/role_grant、原 | 恰1，target_sha256必须等于request.target.sha256，不指完整MutationRequest |
| SourceCheck.purpose=bootstrap | 无载荷边 | 本剖面不消费此SourceCheck；用途合法但以SCOPE_MISMATCH拒绝，初始化按Mandate，不临时推断target域 |
| SourceCheck.verifier_actor_id/result/limitations | 非边 | 主体资格由Context既定Qualification解析；字段声明不授资格 |
| TaskScope.contract_sha256/candidate_list_sha256 | evidence_blob、原 | 各恰1，契约/候选文件原字节，不重编码 |
| TaskScope.confirmation_messages[] | message、原 | 每ref恰1 |
| TaskScope.items[].object_sha256 | evidence_blob、记 | 每元素恰1，与object_kind/object_id及对应候选或旧客体全等 |
| TaskScope.items[].related_objects[].sha256 | evidence_blob、记 | 每元素恰1，按kind/id完整对象解析，不扩ObjectRef.kind |
| TaskScope.task_id/items[].issue_ids及其他非摘要标量 | 非边 | 核对范围/KI集合，不解释KI/理由字符串为对象引用 |
| RoleGrant.scope_sha256 | task_scope、原 | 恰1 |
| RoleGrant.appointment_messages[] | message、原 | 每ref恰1；role/assignments/actor仅资格约束，非载荷边 |
| A.contract_sha256/candidate_list_sha256/evidence_package_sha256 | evidence_blob、原 | 各恰1；包hash指package-files.json原字节，不是成员拼接/规范化后的hash |
| A.semantic_review_sha256 | S、原 | 恰1 |
| A.old_record_sha256/new_record_sha256/source_rule_sha256 | evidence_blob、记 | 各恰1，完整旧题/候选题/所绑定规则；分别核mcq_id/source_rule_id |
| A.old_record_ref.blob_sha256 | evidence_blob、原 | 恰1；同ref.commit/path的固定Git blob，不是record哈希 |
| A.authorization_source.message_bytes_sha256 | message、原 | 在Context适用Window中按channel/conversation_id/message_id/hash匹配唯一完整MessageRef；表示/长度来自该已裁定ref，不补默认805 |
| A.fields/approver及其他标量 | 非边 | 精确新值/主体约束；不能从批准消息字段构造新RoleGrant |
| S.contract_sha256/candidate_list_sha256/evidence_package_sha256 | evidence_blob、原 | 各恰1，与scope/输入锚全等 |
| S.mcq_sha256/source_rule_sha256 | evidence_blob、记 | 各恰1，组合绑定不借候选规则替换旧规则 |
| S.checks四项.evidence[]及known_issues[].evidence[]，kind=git_text | evidence_blob、ref.bytes_sha256原 | 每ref恰1；commit/path归属及Unicode字符[start:end]核验 |
| 同字段，kind=artifact_text | evidence_blob、ref.bytes_sha256原 | 每ref恰1；批准的候选完整记录canonical原字节，不错用清单文件字节 |
| S.reviewer/conclusion/limitations/checks结果及KI处置/理由 | 非边 | 核对受任主体及判定；角色由Context资格绑定，不从自报名称推导 |

state_change沿用[现有核验入口](../../../experiments/q3-registration/q3_registry_state_change.py)
的目标对象口径；完整请求另由DecisionProjection.subject.request_sha256及Context
绑定。请求decision_checks已经引用SourceCheck，禁止将完整请求摘要反写为
SourceCheck.target_sha256，否则形成双向摘要循环；图解析须拒绝该环，不能
以摘要格式合法或两个对象均存在豁免。

固定输入选择：TaskScope的候选文件唯一绑定封装包；A/S的包锚须与之全等。
包清单按[seal.py的成员/原字节算法](../plans/notes/classic-distillation-m0/2026-09-17-01/seal.py)
验证恰11成员，成员`path/bytes/sha256`各指1个evidence_blob原字节，全部验证
后才信inputs.json；这是明确的封装边，不扫描每个成员内容里的hash继续展开。
候选清单rules[]/mcqs[]的old_record/candidate_record及held_rules[]的旧哈希
按kind/id选择完整客体；无完整HOLD对象则从包内anomalies对应record取得。
同类对应目标计数必须恰1，独立来源的同值可复用，不能用dict覆盖多值。

历史归属额外只选择inputs.json.objects中以下固定键（每键恰1），其值
commit/path/bytes/sha256逐项核对，不从输入枚举拷贝全部392 blob：
`inputs.pin:docs/superpowers/specs/2026-09-02-classic-texts-historical-record-freeze.json`
及`inputs.pin:knowledge_base/classic_texts/sanmingtonghui/all_rules.json`。
冒号前inputs.pin替换为已验完整OID，值sha256各指evidence_blob原字节；前者
供A旧题freeze向量/旧commit归属，后者供S所绑定旧规则聚合身份/唯一完整
对象核验。A历史题blob由old_record_ref单独取，不把PIN当freeze旧题基准。
所需规则并非该PIN对象时拒绝并另设计绑定，不能自动借当前HEAD或别处命中。
S证据其他Git blob仅按其显式git_text取；Inputs其他条目、候选builder摘要/
工具摘要/元数据与正文中的hash不展开。上述范围的归档/读取授权仍另裁。

共同补充：MessageRef均依各数组实际ref，不从完整会话推导额外消息；同
消息若不同字段提供的表示/长度/hash不一致即拒绝。缺可消耗全文、范围无法
表达或出现此表外的验真依赖，阻断并修订规格，不允许解析器自选额外边。

current.projection为私有缓存canonical JSON，完整字段恰
`schema_version,record_type,repo_id,database_id,head,nodes,current`：版本1.0，
record_type=q3_state_cache，Head沿用联合载体；nodes按(kind,sha256,generation)
排序唯一，每项恰`object,generation,local_state,locks,pause,revoke,dependencies`。
ObjectRef原类型，generation=Pos；state仅active/paused/revoked；locks升序
唯一Pos；pause/revoke为null或Pos，须与重放状态/对应事件一致；dependencies
为按(kind,sha256,generation)排序唯一GenerationRef数组。current数组每项恰
`object,generation`，按(kind,sha256)排序唯一，保留各对象当前世代；已终止
世代仍保留在nodes。空态两数组空、head=0双null。不是业务Query字段扩容。
重放全部Event及接受依据重算此完整缓存，不把缓存自哈希或局部节点一致当
证明。requests与从全部Event推导的(request_id,request_digest,revision,event_digest)
集合双向全等；同ID异完整字节REQUEST_ID_CONFLICT，同字节只查回、不增事件。

## 5. 新操作载体的公共规则与完整字段

新类型不加入联合CarrierRef；另设`OpRef={record_type,sha256}`，仅指FenceSession、
FenceBarrier、CommitObservation下表类型。Checkpoint/Inventory/Basis仍使用
原CarrierRef，精确期待类型。全部新载体公共键恰schema_version/record_type，
版本恰1.0；canonical、严格JSON/Unicode/非bool整数等沿联合载体，不含自SHA。

| 类型 / record_type | 其余精确顶层字段 |
| --- | --- |
| FenceSession / q3_fence_session | repo_id, database_id, provider_id, epoch, principal_sid, build_sha256, previous_session_sha256 |
| FenceBarrier / q3_fence_barrier | repo_id, database_id, provider_id, sequence, previous_barrier_sha256, closed_session, successor_session |
| CommitObservation / q3_commit_observation | repo_id, database_id, observer_id, sequence, previous_observation_sha256, fence_session, prepared_checkpoint, pending, phase, barrier, inventory |
| KeeperOperation / q3_keeper_operation | operation_id, repo_id, database_id, provider_id, challenge, expected_checkpoint, fence_session, action, body |
| KeeperReply / q3_keeper_reply | operation_id, operation_sha256, repo_id, database_id, provider_id, challenge, result_checkpoint, current_checkpoint, observation |
| KeeperError / q3_keeper_error | operation_id, operation_sha256, repo_id, database_id, provider_id, challenge, code |

repo/database/provider/observer/SID/operation_id为Text，build及前驱摘要为SHA，
epoch/sequence为Pos。身份字段只绑定材料，不认证实际主体。首会话epoch=1/
prev=null，此后epoch恰+1、prev=旧完整Session摘要，由独立保持者产生；不能
从DB/客户端恢复epoch。Barrier/Observation各自独立连续sequence：首项prev
null，其后完整前驱SHA；保持全部历史，不从时间戳/sequence较大自证最新。
OpRef摘要及原字节在已认证保持者/观察者存储中取得，不由调用方回调伪造。

Session只是审计身份，不是可转交许可：必须绑定当前已认证连接/构建及实际
提交入口的活会话。Barrier.closed_session与successor_session必须前后相邻
Session，旧写权在所有实际提交入口已不可用才发布Barrier；仅换标记不能
产生它。更换会话/断连/构建变化即时阻断旧写；实际机制及Windows验收未落实。

Operation.operation_id独立于业务request_id；两命名空间不得混用。challenge
恰小写64hex，来自认证会话的新鲜挑战；仅用于该新操作的一次裁决，不是
把随机数当认证。同operation_id的**完整原字节**相同才查回原Reply原字节，
异字节REQUEST_ID_CONFLICT；此重试只取历史结果，不能复用挑战发起新裁决。
每次要求当前性都须新operation_id/新challenge的read_current；跨连接也同样。
旧操作查回必须经当前通道身份/范围认证，但不恢复旧Session权限、不再次
提交或消解。实时来源/身份认证先于业务字段消费。

## 6. 操作union、ACK与技术观察规则

expected_checkpoint为LatestnessCheckpoint的CarrierRef或null，fence_session
为Session的OpRef或null；允许的精确union如下。body不接受额外字段或自由脚本。

| action | body精确字段 | expected_checkpoint / fence_session |
| --- | --- | --- |
| read_current | 空对象 | 两者null；仅受保护诊断查询主体 |
| prepare | pending, payloads | 两者非null，当前会话，checkpoint空pending |
| confirm_commit | prepared_checkpoint, observation, recovery_basis | 两者非null；正常确认basis=null，故障恢复必须有效Basis |
| resolve_not_committed | prepared_checkpoint, observation, recovery_basis | 两者非null；有效Basis不可null |

pending沿联合载体单项结构；payloads为非空数组，每项恰`domain,bytes_hex`：
domain=§4枚举，bytes_hex为偶数长度小写hex（可空字节仅在该类型合法时）；
digest/length由解码后的immutable bytes计算，按(domain,计算digest)排序唯一。
prepare包必须带完整请求/Event/Acceptance/Context候选新字节及所有尚未提交
的必要闭包，其余所需历史字节从同一受保护DB前态取得；两集合无重复/替换。
这不是先在DB落候选，P2以前不做可提交变更。字节数量/包长/时间资源上限由
冻结通道剖面显式给定，未定则不能上线，不自行选默认；超过上限阻断不截断。

三种mutating动作必须CAS匹配当前Checkpoint完整ref及其sequence、repo/db/
provider、head和精确pending；prepared_checkpoint指定此前持久prepare结果。
prepare结果head不变并装入唯一pending；confirm结果head恰下一双摘要且清
pending；resolve结果head不变清pending。每次均生成下一连续checkpoint，
不把Session epoch、Observation sequence或DB revision当Checkpoint sequence。

Reply.result_checkpoint为本操作不可变结果，current_checkpoint为**首次裁决**
时保持者串行读取的最新项，两者按CarrierRef解析。read_current两者全等，
observation=null；prepare为null；confirm/resolve指所消费Observation。
同操作查回整个Reply原字节不变，其current也只是历史观察，不能当现在最新。
新鲜read_current另取两者全等的当前项；客户端必须独立验证本次新ID/挑战及
认证会话关联，旧Reply到达该路径应在业务消费前拒绝。Reply完整绑定
操作原字节SHA/ID及challenge，同一认证会话内验证对端、请求与实际checkpoint
字节/前驱/持久保管事实；ACK无permission/PASS字段，不以自哈希获得信任。
查回或确认期间保持者认证/当前性不可证，一律不可用，不接受复制的旧ACK。

Error同样绑定可解析的operation_id/challenge与完整请求原字节SHA；只在
已认证且公共头可核时输出此记录，无法安全绑定时关闭通道，不拼成功响应。
code仅G-R1既有错误枚举；格式/身份/范围/许可等exit1，来源/通道不可用
AUTHORITY_UNAVAILABLE与恢复未知RECOVERY_REQUIRED为exit3；容量为后者。
不是改动原业务ErrorResponse字段，不泄漏消息正文或DB payload作为错误详情。

Observation.phase仅prepared/commit_issued/committed/no_commit_terminal：
fence_session是此尝试原Session，prepared_checkpoint指其持久prepare项，
pending精确匹配其中唯一项；该尝试每个phase最多一次，prepared→commit_issued
→committed或prepared→no_commit_terminal，禁止后者曾经有commit_issued。
committed时inventory必为ReplayInventory引用，head匹配pending下一对；
其余inventory=null。no_commit_terminal时barrier必为FenceBarrier引用且
closed_session恰原Session，其余barrier=null。跨尝试sequence仍全链连续。

观察者须是独立于可回退DB的受保护提交观察入口；prepared只证明保留身份。
在实际调用COMMIT前持久记录commit_issued且独立保管确认，不能先调用再
补写。COMMIT返回后仍须完整库存/载荷重放及冻结持久性剖面才可记committed。
“phase=committed”字段/调用者回调/预定pending双SHA都不自证结果。
no_commit_terminal只有所有旧入口fence、真实提交入口确认从未发出COMMIT
且终止该尝试，并持久保留完整因果历史后可生成；DB缺行不作证据。若已有
commit_issued且无可靠结果，永不假造terminal，保持RECOVERY_REQUIRED。

故障恢复confirm/resolve还需固定Plan先于恢复决定/Basis；Plan.checkpoint必须
prepared_checkpoint，expected_head/resolution精确匹配Observation技术事实。
Basis绑定同Plan及用户恢复决定、适用recovery_bootstrap核验/当前来源；许可
不生成技术事实。Observer不引用Plan/Basis/后来的操作/ACK，恢复事实先于
许可，不反写Plan/Checkpoint。普通confirm不可用于重启/失联后绕过Basis。

## 7. 存储线、引用DAG与读取边界

生产七表仅接受业务历史闭包；Session/Barrier/Observation/保持操作、ACK与
checkpoint完整历史由候选外独立保管，不在七表自造最新性。检查点保存位置
与OS/介质/隔离资源未定，本文不指定同盘文件。引用方向：

```text
已认证配置/前Session → Session → Barrier（封死旧入口）
旧Checkpoint + Session + 内存候选闭包 → prepare操作 → prepared Checkpoint
prepared Checkpoint + 原Session + 实际入口因果历史 → Observation
固定Plan → 新恢复决定 → Basis
Observation + 当前Session + Plan/Basis + CAS Checkpoint → confirm/resolve操作
操作 + 已持久结果Checkpoint → 不可变Reply（查回只得历史结果）
新ID/挑战read_current + 当前Checkpoint → 新鲜诊断Reply
```

prepare操作不含其结果摘要；Checkpoint不含操作/ACK；Observation不含Plan/
Basis/消费它的操作；Barrier只引Session不引引用它的Observation。各摘要按
同字节/期待类型解析及栈环检测，无授权自证环。body不引Reply，不能反向
把ACK正文纳入请求挑战。无跨SQLite/保持者原子性，沿提交协议P0–P5核清。

未来归档范围必须明确覆盖**控制库驻留消息字节及读取边界**：原记录范围/
805表示、服务身份为何需要全文、哪些受保护验证路径可读、查询身份只能读
诊断投影而不能直接SELECT payloads、候选无DB/备份/调试桥旁路；主库及
journal/临时/备份/崩溃转储的同等边界、错误与诊断不泄漏正文。表设计不授
读取权限，SQLite不提供本方案的主体认证。不能只批准日志文件拷贝，就推导
服务账户/管理员工具可任意读库内正文；不复制整段会话或额外记录。当前
归档授权仍缺，本轮不读写任何消息、实例/备份或创建根。

## 8. 未来验收矩阵（本轮未实现/执行）

同一合法前态独立分叉，保持其余绑定合法，记录到达目标门及无副作用；
各删除守卫突变须使对应负例失败，不能因另一前置早拒绝造成假绿。

| 编号 | 对照/必须检出 |
| --- | --- |
| SK01 | 精确七表/列/键/索引清单与额外表/trigger/四表升级；删布局门须检出 |
| SK02 | STRICT/外键连接设置与原JSON类型、INT容量超界阻断；无类型转型正例 |
| SK03 | 双向延迟配对、字节摘要/domain错配/缺Context，单COMMIT无半对 |
| SK04 | 必要闭包双向全等；缺SourceCheck/多消息/理由hash误当边；state_change目标对象正例与误绑完整请求/引用环负例分别到门；删集合/目标/环门须检出 |
| SK05 | 缓存/requests完整重算、额外行/缺行/合法后撤销、当时伪造资格 |
| SK06 | 六操作载体字段/union/版本/排序/每domain原字节；删类型门须检出 |
| SK07 | prepare内存闭包到P2前无持久候选、半包/替换/同域重复拒绝 |
| SK08 | 当前Session认证与实际旧连接迟到COMMIT；Barriers自报不得通过 |
| SK09 | commit_issued前记录确认、未知窗口；已issued不得假造未提交terminal |
| SK10 | 三恢复分支/Plan/Basis/技术事实分门；许可正确而事实未知仍阻断 |
| SK11 | 同字节查回原Reply/异字节冲突；历史current不得用于当前，须新ID/挑战read_current；复制旧Reply到新鲜路径拒绝 |
| SK12 | 伪ACK/复制challenge/对端冒充实际到达验证路径，业务消费前拒绝 |
| SK13 | 库/保管共同回退、Observation/Barrier截尾；独立最新性缺失不伪READY |
| SK14 | 合成驻留消息读取/备份/错误泄漏边界；实际OS验收另授权，不用真实消息 |

PC/JC/PA/GR既有门保留；SK08/12/13/14的合成验证不代Windows身份/通道/
实际提交入口/抗回滚/归档实效，进程退出或故障注入不是断电证明。

## 9. 开放项及下一步

本文已给出布局/字段提案，不是部署机制：独立最新性保管资源、真实fencing/
提交观察入口、完整来源窗口/资格接入、认证通道和实际SID/根/构建/基准尚未
具备。三剖面及真实材料读取/归档须裁定；无这些资源不得把新记录自报当证。
消息归档读取边界按§7进入裁定清单，不用文档设计偷授服务身份权限。

下一有限项是**冻结候选对账**：汇总既有规格、逐门定义已完成/仍开放、
真实资源/用户裁定与可独立实施的合成部分，列精确文件/测试范围。不继续
把未落实的资源门改名成新技术载体，亦不自动创建账户/根、构建或接真实A。
待复审与相应范围许可后再执行；技术推荐不选用户恢复方向，不重新批准数据。

本轮仅新增本文、README/CLOSEOUT指针及计划记录；不改任何上位字节、
代码/测试/实验库、A/S/证据包/数据/WIP/Git。七门未整体关闭，G-R1未冻结，
G-R2未整体完成，A未登记、V未生成，HOLD维持、M0-B未关闭；未提交/推送。
