# Q3 最新性保持与提交确认协议设计草案 v0.1

2026-10-03；批次38；DRAFT / 待设计复审，非规格冻结或实现许可。
仅设计及文档指针；不生成载体实例、实现协议、部署、登记真实A或生成V。
用户保留治理与恢复裁定权。本文不扩大消息归档、系统变更或生产消费授权。

## 1. 依据、证据时点与成功标准

| 上位文件 | 本轮原始字节 SHA-256 |
| --- | --- |
| [联合载体 v0.1](2026-10-03-q3-joint-carrier-schema-design.md) | `e0fa2b646025c1dc58aa5302df764399891fc8ce8377e424cb2273eb2002fef5` |
| [接入边界 v0.1](2026-10-03-q3-production-admission-design.md) | `36e45c62bc4aed86853b83eefc439efab035f200e5b08400a40f816ad21b2d7f` |
| [G-R1 v0.4](../plans/notes/classic-distillation-m0/2026-09-17-01/2026-09-22-q3-gr1-registration-spec-draft.md) | `36a49473951d7215e20016a37eca7a1d84d0727a7a5b7a0c260e2dafe5ffa485` |
| [同宿主设计](../plans/notes/classic-distillation-m0/2026-09-17-01/2026-09-25-q3-single-host-design.md) | `da818b4ebe313d36463bf3db86045831512f0895dcb3fda856087a750ef43630` |

工作区HEAD=`3226bc8bc41c0f0becff8595eb2982eccbd17c3d`，非集成基准裁定。
48项实验输入（47个.py＋pytest.ini）按[CLOSEOUT §1](../../../experiments/q3-registration/CLOSEOUT.md)
算法复算仍为`c366befb04c39dc9bb6f58e8761e8ba774a3ed1e40cb448e9374cc9decc65048`。
943 passed/139突变是批次34证据，本轮未重跑。不读真实A/S、原始消息、生产
数据正文或活跃WIP；来源保持“trae报告核验（本轮未重放）”分层。

成功标准：明确pending、提交、保持确认及响应的先后；对每个结果不确定窗口
给出阻断/核清规则；明确SourceCheck等历史原字节实际持久化路线；未来测试
能触达旧写者、整库回滚、来源撤销及假确认窗口。不声称已解决部署或实效。

## 2. 路线比较与不可降低的前提

| 路线 | 能力与不足 | 本文建议 |
| --- | --- | --- |
| A：同DB或同盘兄弟文件保存checkpoint | 可作一致性检测，整体恢复可一起回退；不能提供独立最新性 | 排除作为独立保持依据 |
| B：同宿主受保护保持者＋独立最新性保管 | 可与候选写权隔离；仍须证明保管不随被恢复DB回退、来源/查询认证和持久性 | 无独立宿主现状下的条件性技术推荐，非配置裁定 |
| C：独立宿主或候选外受控保管 | 故障域更易分开，但名称、网络或人工抄hash均不自证最新 | 资源/流程另裁；本轮不假定存在 |

B仅另建账户/进程/分区不够：候选权限隔离与抗回滚保管是两条证据链。
“同宿主”不允许使用待恢复库/同盘自造文件自证；若没有可验证的独立最新性
保管，保持RECOVERY_REQUIRED，不以工程便利降低联合载体§7的要求。
实际保持者身份、根、启动/认证通道、故障域、介质与备份尚未选定。
同OS高权限身份或宿主失陷不在可自证抵抗范围，不能以本方案掩盖该风险。

SQLite事务只解决其自身提交边界，不跨保持者形成分布式原子提交；原子性
依赖OS/介质等假设，不能从COMMIT返回或测试注入推导真实断电验收已过。
参见[SQLite atomic commit](https://www.sqlite.org/atomiccommit.html)。生产journal、
synchronous及备份/恢复剖面另冻，实验DELETE/EXTRA不是已批准生产配置。

## 3. 参与者、既有载体与单写原则

参与者：受保护协调器（唯一实际DB提交入口）、来源提供者（当前完整窗口）、
独立保持者（checkpoint串行/持久/新鲜确认）、受保护查询者。均非候选回调；
不得把可写脚本、持有管理员旁路的代理或自报SID当受保护参与者。

沿用联合载体的Head、pending、Checkpoint、Context、Acceptance及RecoveryPlan/
Basis全部字段。head是已独立确认提交对，不是最后送达响应；pending≤1，
parent=head，候选完整请求/Event/Acceptance身份固定。checkpoint.sequence
可因prepare/消解增加而DB revision不增，不能用两数字相等作判据。
不往Event/SourceCheck/Checkpoint暗增owner、epoch、proof或响应许可字段。

保持者操作名称仅为**拟议协议步骤**：read_current、prepare、confirm_commit、
resolve_not_committed；非现有API。操作包、写者fencing载体及结果证明格式
必须下一有限项精确定义/复审，不能把本文散文直接当实现schema。
各变更均精确CAS绑定当前checkpoint完整摘要/sequence、parent及pending身份，
拒绝跳前驱、换请求、换任一摘要及旧会话；不靠调用方的“成功/失败”布尔值。
prepare、确认和消解串行持久化，ACK须同时代表受信最新性保管已确认该状态。
ACK正文自哈希、调用者自报provider或临时许可文件均不证明这一点。

启动默认阻断；只有受信当前checkpoint可取、pending为空、DB完整历史与
head全等、配置/来源/资格可核，并已满足§8适用的固定RecoveryPlan/Basis及
用户恢复决定门，才能进入诊断服务状态；前述技术条件不能代替恢复许可。
未知空库不得自动
造首项checkpoint；首个已知空头及保管初始化须有候选外依据和范围许可。
诊断服务仍allowed_operations=[]，不授权数据写入/V/生产消费。

## 4. 写者fencing与来源线性化边界

1. 每次提交先取得唯一受保护写者会话；保持者认证该会话的实际主体/构建。
   会话不可由候选选择或靠PID/时间戳自证；失联/更换后旧会话不能续写。
2. **真正DB写入/COMMIT入口**必须执行fencing。仅新协调器拒绝旧token，
   无法阻止旧进程已持有SQLite连接迟到COMMIT；不能先发异步go文件后放任写盘。
3. 恢复/消解前须使全部旧提交能力不可用，并取得受保护一致库快照；仅互斥锁
   空闲、改owner标记、连接关闭自报或SQLite锁本身，不证明旧进程不能再接入。
   实际OS/提交代理机制及验收另冻，当前实验RLock不是跨进程隔离证明。
4. 固定获取顺序：全局写者/诊断闸门→来源完整窗口串行栅栏→DB事务；保持者
   操作在该写者下串行，不能反向回调取得来源/DB锁。失败释放资源但不清未决。
   全部参与路径（含恢复和相反决定接入）须遵循此顺序，超时/断连即阻断。
5. 来源栅栏固定完整范围及跨来源先后，保持到对应Event提交线性化完成。
   较晚撤销与本次提交有明确串行顺序；若撤销先被接入则重新核准/拒绝，
   若在边界后排队则不倒改历史，提交后按当前窗口判blocked。不能提交后
   重读窗口，声称已补上提交前的撤销缺口。不可保持/排序则不开始COMMIT。
6. COMMIT之后确认期间闸门继续关闭，旧写者也不能提交第二事件。保持者
   验证DB时用同一受保护一致快照；不拿某次Event读配另一次Acceptance读。

保持者fencing状态不能从DB恢复副本重建。永久禁止旧写者的确切机制及独立
提交阶段记录均为前置，不在此临时发明系统权限或新增业务世代。

## 5. 一次接受的正常顺序

下列是顺序协议，不是宣称跨组件原子性；任意未核清阶段保持阻断。

| 阶段 | 必须完成的动作 | 进入下一阶段的证据 |
| --- | --- | --- |
| P0 固定前态 | 关闭有效诊断/新写闸门；取得§4写者与来源栅栏、DB事务；重验完整前态及请求 | checkpoint空pending、DB=head、同前态资格有效 |
| P1 固定候选 | 在内存计算完整请求/Event/Context/Acceptance及§6载荷闭包；验证全部同字节引用 | 固定下一对摘要，无自引用/缺载荷/未知来源 |
| P2 写前保持 | prepare持久化checkpoint(parent,唯一pending)，独立保管确认；此前不做可提交DB变更 | 认证且新鲜的精确prepare ACK；丢ACK须查回而非猜成功 |
| P3 DB提交 | 同一事务写Event/Acceptance/载荷/关联/current/幂等索引；保持fencing及来源边界到COMMIT | 明确提交结果或转不确定路径，不能靠异常当失败证明 |
| P4 保持确认 | 核验完整已提交对及载荷闭包；confirm_commit将head推进一并清pending | 认证最新checkpoint精确匹配下一Head且pending=[]，保管已持久 |
| P5 诊断返回 | 释放已完成事务的来源栅栏；核对当前窗口/资格，再开放诊断；返回原Event及current | 旧历史保留；当前可能blocked，allowed_operations恒空 |

P1可能发现幂等重试：只查原请求精确身份及既有Event，不构造新Context/
Acceptance、不再次prepare。pending中同ID仍属未决，不能用重试“完成”它。
request_id重复而字节不同仍REQUEST_ID_CONFLICT；相同已接受请求查回原Event
和当前状态，不假定当前仍有效。任何错误不得写成功业务Event。

P2失败即不调用COMMIT；但保持者可能已经prepare，认证查回前不能再次准入。
P3前取消也不自动删除pending，须满足§8未提交证明及消解规则。
P3成功而P4失败：Event已存在，不能回滚历史/报“未接受”后再新增；服务阻断。
P4成功而P5响应丢失：checkpoint不回退，查回不新增Event，返回原身份/current。
来源或查询认证不可用返回AUTHORITY_UNAVAILABLE；本地/提交/最新性未知返回
RECOVERY_REQUIRED。语义拒绝复用G-R1 §10 exit1；上述不可用exit3；不造新码。

## 6. 历史原字节的实际存放路线

两种选择：外部不可变对象预持久化可避免大BLOB，但需独立对象落盘/可达性/
替换与孤儿协议；或生产DB私有内容寻址BLOB区与事件原子接受。**本文推荐
后者**，减少跨文件提交断点；它是未来生产布局，不改实验synthetic-1四表。

逻辑载荷区按受控域和原始字节SHA寻址，保存精确byte_length与BLOB；重复键
只可复用逐字节相等内容，拒绝替换/多值。域/type的闭世界枚举与SQL布局
另冻，不能借ObjectRef.kind新增source_check。事件/Acceptance仍按原schema。
每revision有完整可达关联：Context、Projection、Endorsement、Window、启动/
资格依据、SourceCheck以及验真所需对象/消息原字节；历史前驱复用已提交
载荷。正反向关联/外键、字节一致性与缺项检查必须进入同事务闭包验证。

尤其SourceCheck保存**完整原字节**，不是hash/verified字段/新版oracle结论；
它引用的消息按MessageRef已裁定表示保存，原805字节记录含终止符，不重编码。
新载体canonical字节、原始产物字节、生产完整记录哈希分域验证，不能混用。
Event＋Acceptance＋新增BLOB＋可达关联＋current＋requests同一DB事务提交；
不允许COMMIT之后才复制来源，也不使用日志文本定位替代接受时固定字节。
读取/验证使用同一immutable bytes，历史重放不重新取得当前来源替换旧依据。
缺任何必要原字节即拒绝，不事后补造；合法较晚撤销不抹历史资格，旧归属
伪造/旧字节变化仍拒绝。当前资格另按当前完整窗口及历史最终态判定。

**原字节持久化涉及消息归档，当前没有该授权。** 本设计不授权复制真实消息，
也不从A生成许可推导归档许可。未获明确范围或无法稳定取得同字节材料时
真实接入阻断；本轮不创建BLOB区、不生成Archive或真实载荷实例。

## 7. 崩溃/不确定结果矩阵

| 断点/观察 | 允许的核清方向 | 禁止的捷径 |
| --- | --- | --- |
| P2前停止 | 受信保持者确认无prepare且旧提交入口已fence，再验前态 | 仅凭本地未发送标志继续 |
| prepare请求/ACK丢失 | 认证查回保持者最新序列和精确pending | 超时当prepare未发生 |
| 已prepare但DB未开始/回滚返回 | §8核清未提交后按Plan/Basis消解 | 自动清pending/接第二写 |
| COMMIT异常或进程退出 | 标为unknown，停止；取双方受信证据及完整库存 | exception/ROLLBACK调用=未提交 |
| DB已提交保持未更新 | 正确pending＋完整下一对/载荷按committed恢复 | 删Event/倒造Acceptance/盲重发 |
| 保持confirm ACK丢失 | 查回；可能已经确认新head，不回退 | 只看客户端最后成功revision |
| 已确认但客户端响应丢失 | 相同ID/字节查原Event及当前诊断 | 再执行恢复/生成新世代 |
| 旧写者在消解后迟到COMMIT | fencing失效，阻断并报验收失败 | 仅检测异头后称fencing成立 |
| DB整体回退到parent | 对独立保管与阶段证据核清，不认DB缺行 | 回滚快照当not_committed证据 |
| DB及保持文件一同回退 | 无独立最新性即阻断 | 哈希链完整/序列相等自证最新 |
| 只剩Event或缺载荷 | 历史闭包损坏，阻断 | 用新来源/缓存PASS填补 |

重启全部从阻断态开始。恢复许可与技术结果证明是两个门；用户选择恢复方向
不等于事实已证明。无法核清不能降级为NOT_REGISTERED或成功空reasons。

## 8. 未提交/已提交证明及恢复

`not_committed`必须先fence全部旧提交入口，且具备独立因果依据：例如受保护
协调提交入口在从未发出COMMIT的路径已完成终止/回滚、并由独立保管保留该
终态的不可回退证明；其精确载体/取得机制另冻。仅DB没有行、SQLite回到parent、
保持者仅有pending、口头“未写”都不够。若COMMIT可能发出且缺独立结果证据，
提交后整库回滚与从未提交不可区分，继续RECOVERY_REQUIRED；不假装协议能
消除这个信息缺口。发放一次性token也不证明实际存储入口受控。

`committed`要求完整DB一致库存核验：恰为checkpoint.head的下一revision、
Event/Acceptance摘要匹配pending，request_id/完整字节摘要同值，Context前态
及全部原载荷可验，缓存独立重算一致，并与独立保持阶段证据/存储剖面匹配。
不能仅找Event或把调用方提供的一对hash当持久提交证明。

先形成固定RecoveryPlan，再取得用户恢复决定、受任核验及RecoveryBasis；
保留既有决定只重放，不重新批准数据。许可本身不推进checkpoint。
保持者核验匹配Plan、Basis、旧写者已fence及技术结果后才串行消解：

- none：empty pending、inventory.head=expected_head=checkpoint.head；不伪造事件。
- not_committed：head保持，清唯一pending；保留prepare/终态/消解历史，sequence
  继续递增，不截尾。不删除失败的持久prepare当成从未发生。
- committed：head推进到pending双摘要下一对并清pending；不再次业务apply。

消解完成须再认证最新checkpoint并重验DB/来源/当前资格；跨会话竞争、来源
变化或新鲜度不足即重新阻断，不能复用旧恢复context开放服务。新写不会借
恢复权限自动获批；已有pending请求不能换身份。恢复命令幂等键/效果与相反
结果互斥规则需下一载体规格冻结，不增现有业务请求字段。

## 9. 未来验收矩阵（未实现/未执行）

各负向从同一合法前态独立分叉，其余认证/身份/来源保持合法，记录确实到达
目标阶段；不能以先被无关前置拒绝造成假绿。PC是本文未来要求，非测试结果。

| 编号 | 必须触达的正反对照/突变 |
| --- | --- |
| PC01 | 空头候选外初始化/伪造首项；删初始化认证门须检出 |
| PC02 | prepare前不调用可提交写；删写前保持门导致负例失败 |
| PC03 | prepare ACK丢失查回：未受理/已持久两支，禁止超时直提交 |
| PC04 | pending换请求/parent/任一摘要/旧checkpoint，CAS精确拒绝 |
| PC05 | 已prepare后取消，空DB不足判not_committed；删独立证明门须检出 |
| PC06 | COMMIT已发生但结果异常，与确未调用COMMIT分开；删unknown阻断门须检出 |
| PC07 | DB成功、保持失败：不开放查询/第二写、不删历史/盲重发 |
| PC08 | confirm ACK丢失与响应丢失分开；查回原Event/current，不能新增Event |
| PC09 | 旧写者持有连接，消解/换主后实际尝试迟到提交；必须在真实提交入口拒绝 |
| PC10 | 来源栅栏取得后到COMMIT前相反决定：两种线性顺序；删栅栏须检出 |
| PC11 | Event/Acceptance/原载荷/缓存同事务，分别在写入间中止；不得留下半闭包 |
| PC12 | SourceCheck只留hash、805字节被canonical化、旧消息换字节，各自历史拒绝 |
| PC13 | 完整DB回退/共同回退/保持历史截尾；正确最新对照与独立性失败必须分列 |
| PC14 | none/not_committed/committed三恢复分支，错误Basis/Plan/旧会话拒绝且无副作用 |
| PC15 | 历史当时有效后来撤销：历史验真成功/当前blocked；伪造当时资格仍拒绝 |
| PC16 | 保持者假ACK/旧认证响应实际到达验证路径；处理业务字段前拒绝，删对端门须检出 |

PC09/10/13/16的合成模型只是逻辑检查，不能替代G-R3的实际SID/通道/提交入口/
介质与故障域验收；受控异常/进程退出不是断电证明。与PA13–15、JC07–12、
GR12–14/24关联，不改变它们原授权门。无真实A正例、V或生产副作用测试。

## 10. 下一有限项、冻结条件与本轮范围

下一有限项是**生产存储布局与保持者操作载体的精确规格草案**：闭世界操作
包/ACK、fencing与独立结果证明载体、BLOB/可达关联/历史缓存SQL约束、同事务
及幂等恢复规则。不得把概念步骤当可直接实现接口，也不以持续加同层测试
代替独立最新性资源。设计复审后，实际资源与系统范围仍由用户裁定；若抗
回滚保管资源缺失，报告该资源门，不反复生成文档宣称已关闭。

冻结还需完整source/keeper/channel/storage剖面、主体与根/集成基准、构建/
调用方精确清单、来源材料授权及受任重放、PC/PA/JC/GR对应实施范围。本文
选择是技术推荐，七门未整体关闭，G-R1未冻结，G-R2未整体完成，G-R3未验收。

本轮只新增本文，README/CLOSEOUT加链接及计划批次记录；不改旧上位字节、
代码/测试/实验数据库、证据包/A/S/生产数据/WIP、系统账户/ACL或Git历史。
不归档消息、不登记、不生成V、不提交推送；HOLD不解除，M0-B不关闭。
文档静态核验与只读探索意见仅证明其明确检查范围，不证明生产许可或实效。
