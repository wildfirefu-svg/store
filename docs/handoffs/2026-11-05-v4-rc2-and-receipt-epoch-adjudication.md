# ADJ-20261105-002 — Git v4 / S1-A RC2复审及回执epoch切换

日期：2026-11-05（Asia/Shanghai）。裁定方：Codex。对象：partial§272/§273的当前完整正文、执行方四处修订报告，以及recovery-manifest整体重序列化事件。本条不是30例通过、实际执行许可、生产准入或四书最终验收。

## 1. 决定

1. **Git v4和RC2均不批准现场执行。** 已完整静态复审，不再登记为“无人复审”；确定阻断见§4/5。维持错误码A、必需bundle、record_sha256排序、C只读/私有候选和原input_hash语义。
2. **四处自修方向有限接受，不等于整包正确。** 当前E0/E1/E3常量对具名C文本的命中及行首锚定各1次成立；N18补权限来源、N21先基线后重复、sorted(identities)确见正文。但N18仍未形成有效类型隔离反例，整套执行/断言还有确定缺陷。
3. **另起JSONL epoch，不再重序列化旧manifest。** 当前旧manifest按本条实测身份冻结保留。Codex本轮只为文档治理排他初始化§3指定的新文件首条anchor；DSH后续沿已获准的准备活动追加该JSONL及partial，不再修改旧manifest。新epoch不是重建旧280条，更不授Git/测试/产品写入。
4. 无须恢复旧格式才能继续候选准备/复审；也不因格式丢失推翻已有独立原件验收。**旧值保真、旧字节可复现、当前收据绑定与候选正确性分别登记。**

## 2. 重序列化：实测与证明限界

本轮主审/只读子审实测：

| 对象 | 当前身份／事实 |
|---|---|
| decisions.recovery-manifest-20261102.json | 521433 B；SHA-256 2D653A73263084E586C50BEA907848B51CAF609ED449469AED1F2051F20545A3 |
| JSON结构 | UTF-8无BOM、CR=0、无重复JSON键；dsh_executor_receipts为281个对象，末项round267有serialization_note |
| partial当前读取时快照 | 1322733 B；SHA-256 217C9C64A1E63A89C512DD38ABFE69909021B79B743223B8146477200224050C |
| 末回执ledger_after | 自报1322615 B／2E7433014EB83E1728E98A81D8A5D801F3721789F1DB91A1A794EFF9F3B811A2 |
| 当前partial前1322615字节SHA | DA27B2E66CA886509728F6C70DE2CC869D9B047C174D6A7293F4B4E17E66ABED，不等于该ledger_after |

因此，**末回执不能称当前partial的权威身份**。差额118 B也不能直接归因为“只在该postimage末尾追加”：当前前缀并不匹配它。来源本轮未定位，不补猜为DSH、Codex、工具编码或并发写入；只记录绑定缺口。

serialization_note中529121 B／6FD49AB359CB38AC08870CE2EFC8B659CED04A5712FBC38BF650D8264FBB38E2，是执行方自报的pre267旧件；未取得其原字节/事前对象快照或规范化摘要，**不能独立证明280条及所有其它顶层键按值未变**，同样也不能由此断言这些值已被篡改。当前281条可解析不等于历史保真已证。

Codex上一批独立观察的525923 B／F841BF508813A1E87DEB7D6308DC5225DC8E612689F657B835F99937078FE280，是另一个时点，不能与529121 B合并成一件旧原件。本次仅核run目录顶层，未见具名备份，不声称全机无备份，不再扫描卷/回收站/大日志以凑旧格式。

登记为**未保全旧序列化原件的记录方式偏差及可审计性缺口**，不是已证工具故障。这里不倒推“一个可变JSON在合法追加后必须全文件SHA不变”，也不把所有旧批次一并判废。旧SHA是历史身份，不应以superseded措辞抹消；新SHA是新序列化快照，不是旧原件的替身。未核历史桥接标UNVERIFIED，不能补造旧回执或更正旧数值冒连续链。

## 3. 新epoch的精确治理范围

新文件（本轮开始前不存在）：

G:\project\agent-a5-lowil-zone-001\four-classics-goal-run\decisions.recovery-receipts-epoch2-20261105.jsonl

- 本轮由Codex通过排他新增初始化**一条epoch_start**，绑定本条最终裁定文件完整身份、当前冻结旧manifest、Codex落档后的partial实测身份、历史两种快照的证据等级和未闭合ledger_after。旧文件不移动、不删除、不覆盖，不复制重造280条。
- 首条sequence=0、previous_record_sha256=null。DSH以后每条顺序号加1，并绑定**上一条完整UTF-8行（含LF）的SHA-256**；round只作业务轮次，不作为唯一键。旧round有历史重复，不因重复号本身判坏。
- 先在内存严格编码UTF-8、构成一条完整JSON和末尾LF；追加前核现有新epoch完整长度/SHA及最后记录，单写者追加一条；写后确认旧前缀完整保留、新段可解析、完整长度/SHA及partial_before/after真实匹配。禁止把整个JSONL解析再重序列化覆盖。
- 记录使用raw文件字节域；回执失败不得伪称已登记。若任何门不符，保留现场交回；不自动修历史、不转写旧manifest。现有partial的纯文本候选修订/只读检查许可不因此变成执行批；其语法修正仍可在准备范围内进行。
- 自本条起，执行方运行登记面为**partial＋新epoch**；旧recovery-manifest及原五件冻结。Codex外源裁定追加以具名ADJ/真实读回作桥接，不补造执行方此前的回执。
- 这是新治理起点，**不是旧字节/旧280值已恢复、当前候选PASS或生产授权**。本轮不让旧记录缺口拖成另一个无限恢复任务。

## 4. Git v4：窄修完成部分接受，仍有六项阻断

当前正文归一化（UTF-8/LF/末尾一个LF）：**16561 B／429行／SHA 8559C7341ADBB3327F3CA428128BF25C85908199D92D130519AA9E53EEABD552**。仅为被审身份，不是执行钉值。

已补：逐调用判门；两路原字节文件独占写/读回；timeout可得性标志；candidate仅作图事实；PENDING语义deferred。下面的问题仍阻止执行：

| 位置（partial） | 确定问题 | 最小修正 |
|---|---|---|
| :14083，judge_tag_body | 把tag头object要求为PAYLOAD；既定三对象模型是tag指向FREEZE。合法冻结tag将被C07误拒 | 恢复object==FREEZE，正文表与函数同步；不改冻结对象来迁就测试 |
| :13981–13982 / :14288–14298 | preflight发现既有EVID抛Stop后，except仍向它写99-failure；并发mkdir失败后也可能写99-crash到非本批根 | 只有成功排他创建并取得所有权后才可向根写任何收尾；未拥有根/已存在/创建失败只留会话原异常，不触既有目录 |
| :14252–14255 | 成功closeout仅留call/rc/verdict，丢完整RECORDS中的argv/cwd/时间/流元数据/candidate祖先事实；失败才留全记录 | 成功与失败均保留完整逐调用记录、原字节工件身份及实际查询事实，不把限界说明当图事实值 |
| v4 preflight / Q16 | 原锚点完整身份和四OID绑定门、定稿收据1774 B/完整SHA门整段消失 | **选择恢复而非降级**：原锚点5939 B／556B53AACBF02242EE369DF657BDC968BA40B768E4802A921EC6CC8039C6B1E0；定稿收据1774 B／35F611A1F19CF037081083194DDA229CE18CF77F4764DF551AF44BA30FFAF750；原四OID/六项绑定不改 |
| :13880及整节 | 仅docstring缩写启动；runner排他落盘、完整字节pin、启动前固定launcher门和外层退出捕获仍无完整正文 | 一份实际外层准备/启动/异常捕获正文；runner本体自报不代替启动前身份门，完整写面含runner自身 |
| judge_version / judge_ls_tree | 版本退回子串；三行未逐一核固定路径/唯一性/完整OID格式 | 恢复原整行版本和精确三路径/40hex/唯一性门，不以“生成器项对了”代替两manifest项 |

timeout流不可得标false可以接受；对应0B占位文件不能再被解释成“实际输出为空”。PENDING继续只留原件待审，不复活子串判据；payload祖先必要门和candidate额外事实继续分型。

下一份只收**Git v4的窄修提交（新身份，旧v4保留）＋完整外层**，无需再为整个S1-A/生产线等待。当前无Git、--version、证据根或runner写入许可。

## 5. RC2：四处修正不构成30例可执行证明

被审完整代码块归一化身份：

| 块 | 字节／行 | SHA-256 |
|---|---|---|
| provider | 19584／411 | D5AE58FF2D43F213C2722F8A58FBB3176EEDC6EC225E420C9131049A63FDF6FC |
| fixture生成器 | 15941／340 | 7D6669F6CC6DE8AFEE39E60197913EA15FC410B169613E76DE1888EEF86CE68A |
| tests | 10271／313 | 8193CDCD554AEF203DAE370B3209C4E8E718120853EFC6BB9480CA6498517760 |

当前精确空格常量命中是静态机械事实，不是apply/handler测试。substring count一般不等于行首协议；固定preimage应来自裁定钉值，而不是先用当前现场现算baseline再回比现场自证未漂移。

### 5.1 必停、必红与假绿

1. **根与顺序未闭合**。§273.13第一步check_preimage导入期读取baseline.json，而baseline到第二步prepare才写；prepare又需要ROOT已存在，序列未列生成器拥有根的步骤。生成器先建ROOT/records，随后write_tree(ROOT/neg/N01, parents=False)，但**ROOT/neg从未创建**，必在第一个负例目录停。明确唯一根拥有者、排他建neg父一次、依赖顺序；不改成无约束parents=True逃过授权父链。

2. **模型实参读错**。C调用_stream_claude(enriched_chart, enriched_msg,...)；RC2桩把首参dict存为model[-1]["enriched"]，次参提示词文本存为["message"]。tests03/04/17却在前者查HEADER，ON正控必红，OFF02反而假绿。改查实际第二参数文本，不改生产签名。

3. **test21仍取整批旧行**。全部聊天共用analysis_id=s1a-an-0001，前面多个用例已真实写model_outputs；按analysis_id取全部行又要求恰1条必失败。按本次真实save_model_output返回ID或一次新增ID差读取；继续断言sihechu及raw_prompt==本次实际模型输入[:4000]，不把存储替成no-op。

4. **test22读错baseline结构**。baseline实际是{root,c_files,candidate}，测试按{filename:digest}遍历，第一项就读candidate/root。分别核只读C保护面与获批候选postimage；check_change_set的PASS还须包含应有候选身份，不得仅因“C四文件未变、无DB”就声称所有写面/候选已验。

5. **A1比较早退帧，不证明接线OFF兼容**。capture PROBE没有同源seed/桩，仅import后chat。新库无合成chart时走“请先提供出生信息”的旧早退，根本不经过E1/E3；若意外有chart，又可能走真实KB/模型。使用同一独立合成驱动、完整外部替身和seed，断言非空固定文本、实际模型调用及正常done，再比较改前/改后两次原始SSE。禁止以“查无命盘”绿或意外外呼取得通过。capture的wb覆写分支删除，失败stdout/stderr/timeout已有字节完整留存。

6. **N18仍是假绿**。“日主偏弱”不抽出十神/五行词项，盘只带甲/子，而MCQ不含这些词，删类型过滤仍不命中；“先扶身”只在original_text，实际块仅输出rule，题即使进入块也看不到该串。构造题独有的真实可匹配词/score>0正控，断言题的**实际rule正文及identity**不入块；其它许可门同时合法，不用“未被许可”代替类型门。N18现在是类型过滤测试，不是准入层已拒绝题的证明。

7. **用例依赖前例开关**。tests23/28/29直接classic_block，没有自设ON，依赖此前_chat残留；单独跑可能off。用逐例fixture恢复环境/模块替身/关联数据，不能靠30例默认顺序掩盖失败。

8. **完整外层仍缺**。§273.13是步骤清单，不是固定启动器/SHA/阶段rc、TMP/TEMP/basetemp、stdout/stderr/JUnit、身份读回的唯一完整包装；模块来源“每个__file__在两目录”也未实现，且不能把stdlib/site-packages一并错误拒绝。明确业务模块来源白名单与运行库，避免C真实.env/日志/用户数据副作用。尚未批准任何实际创建、导入或运行。

### 5.2 准入契约不能换成“自述covers＋固定占位digest”

RC2虽补库存全量读取，但权限语义又有回退，不能仅因21张负例码表对齐就放行：

- **nonzero的V/readiness未分型**：_check_receipt_shape强制所有acceptance为snapshot_readiness；_check_derived把它们全放acceptances；正常四条非零批准因而直接使用ready类型作规则V。N01只测“把验收引用放permitted_by”，不是原“有permission但无规则V、只有readiness仍拒”的门。沿已定契约分开规则验收与就绪锚，恢复原独立负例。 N05只保留permission却期望v_only，也把“仅V无permission”倒写了；恢复原两类缺失的独立语义，不靠更换错误码标签让测试绿。
- **covers/approver/status是被验回执自述**：registry.baseline只存ref→占位digest；代码只比较entry.digest与该字符串，却不重算digest对covers/主体/状态等授权内容的绑定。修改回执covers而保持digest不动仍能扩大权限；任意64hex主体也没有与受信主体比对。恢复受信registry中固定的完整identity许可/验收集合及当前状态/主体校验，或给实际可核的不可变来源绑定；**不得用ID-only自述covers代替逐条完整身份授权**。测试的1/2/3等重复字符可作为明确mock常量，不可冒称授权正文的已核SHA。
- **就绪锚的投影绑定仍缺**：ready摘要须按ref绑定从实际库存重算的投影；单比较两个自述占位字符串不是原P3。空approved的permission-only不能靠早退一概当合法受信零批准；保留原带permission/V及仅ready的两类正控与无合法依据负例。
- **文件与记录结构**：只测record_kind/record_id还不足以保证其余字段是可安全匹配/投影的字符串；未知derived状态不能仅因不等revoked就视active。缺失/unreadable/结构非法继续分开，不能把permission拒读当“没清单”。root/逻辑路径读前限制及reparse检查不能在resolve后丢失原路径/祖先链接证据；manifest/receipt/registry也须在同一已核根中，不只保护两条jsonl。
- **选择算法无声扩大**：原约定只匹配rule/original_text，当前score_record扫7字段；固定十神词典也从七杀改为偏官。恢复已定两正文域与词典，或单列变更理由，不把1/0/0局部结果冒充普遍等价。排序选择仍为(-score,record_sha256)，并列命中应有可观测样本。

以上按原本已批准/待验契约修，不是请求新的生产签署。B1/B2冻结实现和旧真实数据不动。当前30个函数编号与21个bundle不能代替契约覆盖或突变实测；新增测试数按实际定义/收集报告。

## 6. 当前允许面与交回

- **只准纯准备**：在partial保留已提交正文，追加一个选定修订包，列新完整身份及针对本条的实际修正；语法/纯内存机械错误可在准备范围内修，不消费一个不存在的现场执行许可。新回执按§3写epoch2，不再改旧manifest。
- Git和RC2可分别交回，先让较小Git批达到实际可批准条件，不相互捆绑，不因R25/T/PROD或M维护人缺失而停止具名准备。
- RC2先把根拥有者/基线共享合成驱动/模型参数/本次存储ID/受信授权来源五条链闭合，再提交唯一完整包装。别再把散文“逐项已修”当完整可执行证据，也不要等30例获批后才修这些静态必错点。
- 用户非生产设计确认仍另待明确；本条不代签，不arm goal。真实四书生成/预算、受信数据T、R25/PROD、S1-B与最终D1–D7等不因新epoch或静态更正获准。

**仍禁止**Git/--check、实际runner/fixture/私有测试根创建、业务/候选执行、pytest/Ruff/模型/服务、C/M业务源码/真实数据/冻结矩阵/CI修改、联网/付费生成、清理/回滚、提交/推送。唯一新增文件权限仅为本条的**文档治理epoch2**，不是候选运行根。四书蒸馏与软件实际接入未完成。

## 7. 本轮审核与落档范围

主审及三个只读子审分别复核Git、RC2/实际C消费者、manifest结构与历史证明限界。主审复读完整provider/fixture/tests/helpers和关键Git控制流，用.NET原字节提取四块身份；systematic-debugging仅用于静态追踪，不现场复现、导入业务或执行候选。JSON解析/AST/原字节哈希均不等于功能PASS。

本轮仅新增本裁定与一个epoch_start文档记录，维护裁定索引，追加主台账与partial入口；冻结旧manifest，原五件及C四文件不改。落档前主台账342243 B / 3797B3F65A099E45995B82CC52833AFE62B720BC6FA35A0F4C57EB781E507AB1；partial1322733 B / 217C9C64A1E63A89C512DD38ABFE69909021B79B743223B8146477200224050C。写后逐项身份及旧前缀核验只覆盖具名文件，不证明全工作区/全时段零变化。

写后核验：主台账343510 B / `AF6B1FF1F26EE302F52F3E56CA97EF5066B10D122B082AA3D6E62A9D4F831B74`，partial1325001 B / `60C17764D6F3F80624082A36223A8BF80F99DAE8C6E429894EB7CBAC6D50CA91`；二者实际写前原字节前缀全部保留。原五件、冻结旧manifest及C四文件身份均未变；索引第40行、主台账第1987行、partial第15913行已登记本条。新epoch首条在本裁定最终身份固定后初始化并绑定上述实际快照，不把未匹配的历史ledger_after改成当前值。新文件初始化采用缺失门、apply_patch新增及原字节读回；不据此证明编辑工具内部OS级原子排他或全机无并发写入。

