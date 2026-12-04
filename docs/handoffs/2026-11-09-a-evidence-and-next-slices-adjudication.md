# ADJ-20261109-001 — A归档限定技术PASS；B56/B72、滴天髓清单与W接口分项裁定

日期：2026-11-09（Asia/Shanghai）。裁定方：Codex。受理第121轮、§330–369相关材料及RQ-C-09/10/11/12、RQ-W-08。承接ADJ-20261107-001/002，不改旧裁定原件，不把本条工程结论当最终人工验收。

## 1. 裁定一览

| 项 | 本次明确结论 | 立即可做／仍禁止 |
|---|---|---|
| A批 | **现存归档正常路径的限定技术PASS**；001的一次A许可按已执行消费收口 | 保留证据，不重跑、不清理；不认定完整异常捕获协议或全过程合规 |
| RQ-C-09 | **B56/B72分别立批，先B56，后B72；同条只授离线候选文本准备** | 可在现有partial准备候选，不得调用模型、联网、写真实语料或合并两批验收 |
| RQ-C-10 | **规则候选ID从000起，三位十进制，连续至999为本次命名边界** | 不是数量目标或正式占号；写入前重查冲突，超过边界另裁；MCQ另批 |
| RQ-C-11 | **沿用设计已列的12个B72阅读主题，由执行方映射原文后送审** | 不要求Codex再凭空指定，不凑12条产物、不虚构原文小标题 |
| RQ-C-12 | **准内存／现有partial中的滴天髓只读诊断清单** | 不落书目录chapter_list，不改G7/progress/报告；独立期望全集未证 |
| RQ-W-08 | **新harness唯一新库契约定稿，准受影响全文的窄文本准备** | 不再等待接口方向；不授W脚本落盘、建根或七步执行 |
| stage_w12／run_w12 | **当前执行不批** | owner、类型化环境、真实.env读取、两流捕获及旧消费者仍有确定阻断，见§5 |

本轮审核只读原件、解析JSON、独立原字节哈希及静态调用追踪，没有运行Git、pytest/Ruff、业务模块、候选函数、模型或网络请求。使用systematic-debugging沿数据库绑定及配置导入链定位；未以“静态看似成立”替代运行验证。

## 2. 时点与A批独立技术验收

### 2.1 固定审核快照与回执

本轮读到的partial仍止于§369：2250374 B / `DE7DB48FFF3D92CEE51164A5D8419C3EB104D6A1BB1289B428DBC04BDA06ACDA`。epoch2为143576 B / `5F38FC68D09360550FA10AC05B65613C10668A4102591B0A35A0F29F618E2077`。

epoch实有95条，序号0–95仅缺35；95条均含末尾LF，94个相邻previous_record_sha256按前条完整行含LF独立复算，94/94一致。末条95的ledger_after匹配上述partial。§369“94条”是写入本条回执前的读数，接受其时点说明；不补35、不重写回执。链相邻性成立不等于各条所述事实已全部独立验收。

### 2.2 A根摘要接受，但“从未被动过”表述不接受

根：`G:\project\agent-a5-lowil-zone-001\s1a-root-20261106a`。

独立复算：146文件、59子目录、446156 B，根及后代无reparse。摘要精确定义为：文件相对路径用`/`、保留大小写，按字符串字典序排序（本根路径均ASCII，即ordinal）；每行`relative_path:decimal_bytes:lowercase_sha256`，UTF-8、LF、最后一行一个LF。

结果：`1516cb168444aca1db3c4571b2846c584956b0568a100484f2639acfdfedc176`，与§369一致。

**收窄用途**：这证明本次采样的文件路径、长度、主数据流内容与该基线一致，不证明两次采样之间从未改后恢复，也不涵盖空目录变化、ACL、ADS、时间戳或运行期行为。59个目录是另行计数，不在该文件清单摘要内。摘要不同先分类新增/缺失/内容变动，不得先清理或重算基线掩盖差异；摘要相同也不代替内容正确性审核。

### 2.3 实物、原流与身份核对

| A根相对路径 | 字节 | SHA-256 |
|---|---:|---|
| 00-owner.json | 397 | 0564A53E91463F6EF17861A590817E73EDA08327BB2B6DC2F127148026B2BF90 |
| 71-materialise.json | 495 | 7CBC776DE76B3F47E28CFC2DDC198B4946A509824E7BF9189D008C17D16E27CE |
| 90-steps.json | 1511 | F5A50A69C5F812DC6CE6D65ECAE48A051051966805CD9C12BD08AA4D9A112EDF |
| 91-change-set.json | 122 | F7E881DDD2FE5ECCE72964F4F336F32B936A6291E0EF2871FB3C5FB41B041152 |
| logs/03_fixture.stdout.bin | 98 | 46FC64593A194BB88DC813C9A8D1767BF7E6869BA1486453870E033F3961C8E0 |
| logs/03_fixture.stderr.bin | 0 | E3B0C44298FC1C149AFBF4C8996FB92427AE41E4649B934CA495991B7852B855 |
| logs/04_pytest.stdout.bin | 101 | 5C86A50BBA8D85C5E64AE84931D96FFBD310AB5DE6FCB9C9B791ACEDC56F71A0 |
| logs/04_pytest.stderr.bin | 0 | E3B0C44298FC1C149AFBF4C8996FB92427AE41E4649B934CA495991B7852B855 |

90的03_fixture/04_pytest均rc=0、write_state=written，四条原流长度/SHA与记录一致。pytest原文为`39 passed in 0.28s`；未重跑测试。90只有两个独立子进程rc，不冒充五阶段分别采样。

26个案例目录精确为N01–N13、N15–N21、N23–N28；三个正控N13/N18/N19与23个拒例分开，缺N14/N22是既定集合，不是漏件。99失败件不存在。91记录clone_changed/clone_databases均空，negatives=26；当前C四件后读仍匹配001钉值，具名列举C内bazi_data.db*为空。

三candidate与当前partial 309.2/309.3/309.4、71逐字节相同：provider28863 B / `2E555E61162581B48C1EE683F39F61C7BB6D1DC6A54889BD0A313EB72154A3C9`；generator19728 B / `A7C28889B6BE83B702BEFB9732BE51F82A410376646F2BC3139D85D8E1222B1E`；test7553 B / `8733AF65CA9CD8D1B027A5DB1A5D2A867E46BEC4689A0DF9FE0F732DA6049174`。runner7232 B / `90B46CB4202E278F0387BA7016C805E256E529AB2992BAFEB67F070E976CFA17`及启动器255200 B / `199CE15A9F0D4F9522EDBA59338E4879D28CF61F88E377B8164BCB716275ED22`也匹配001。

00-owner绑定2047061 B / `70915BEEC131F8E232BE2CE04C003A405E322154D605174CF7884208C3FD702B`。当前partial已在marker前插入新节，故不是前缀比较。内存移除330–369插入段及后来Codex002附页，精确还原该身份，同时等于epoch56的ledger_before；不因前缀不等误判漂移。

### 2.4 通过范围与缺口

据现存归档，**接受A合成准入正常路径限定技术PASS**，不再把“A证据尚未被Codex独立判读”列为全局阻塞。原一次A许可按已执行消费关闭，不能凭PASS重跑。

本轮未取得原始5170 B pwsh提交及作业原件，不补造seq/callId、包装逐字保真或pwsh元数据退出码；A_PY_EXIT=0只按执行方回执引用。provider运行期映像没有独立采样；异常捕获失败分支没被本次触发；不授全协议、全程无污染、生产或真实四书消费PASS。归档技术接受与这些缺口并存，不为追补而再执行。

## 3. RQ-C-09/10/11：分批离线候选，不再等待命名与阅读范围

依据具名C规格`docs/superpowers/specs/2026-09-02-classic-texts-historical-provenance-exemption-design.md`，134089 B / `FE6B1629967F3F26F7AC20D294DFFE1A39D2FFA13400A2264CA4AAD51BC55829`，§5-R.13、530–535行。

### 3.1 批次与限定输入

**分别立B56和B72，先交B56候选，再交B72；不合成一次内容验收。** 现在批准的只是现有partial内的离线阅读、连续引文定位、人工规则候选及不产出理由文本；无需为这一步再申请“能否准备”。不准API/模型调用、联网、预算消费、实际数据文件、run manifest、Git修订轨或进度登记。

- B56输入：`G:\project\agent-a5-lowil-zone-001\a15-integration-clone\knowledge_base\classic_texts\sanmingtonghui\raw_056_卷三_论学堂词馆.txt`，2012 B / `86785D46E35FD5D59EC3B9B3EA07B0185F3513E67C9DBE00969F1D9D93F68EDC`。
- B72输入：同目录`raw_072_卷五_论正官.txt`，6591 B / `B3DE09EC2846465DA894BB26A6FBBCAB65F42A11093B1EC3A2B27BBFE9E03DBE`。

引用必须是该输入的精确连续子串，记录完整raw SHA、原文起止位置及位置单位、命题解释与原文区别。不能修字后冒充引文；不能把现代解释写入original_text。发现输入漂移仅报告，不换版本继续。两章来源仍受D55(b)限制，候选内容审核不能补出HTTP响应/历史模型调用证据。

### 3.2 编号

规则候选分别使用`smth_078_000`、`smth_079_000`起，连续三位十进制；本次命名边界000–999，超过另裁，不设产量配额。`distill_lib.py:1498–1500`的enumerate与`:03d`支持000起点，旧稿“R25仅体现两位”撤回。078/079是追加序命名空间，不是规范章号；source_chapter仍分别为第56/72章精确标题。

本轮具名M/C Sanming规则、MCQ与C revision_manifest未见078/079前缀占用；这不是全库未来保留证明。候选编号只在文本中暂定，正式写入前须在获批库存/隔离资产/manifest范围重新排冲突，不覆盖既有ID、不自动补题。MCQ编号与题目生成不在本条。

### 3.3 阅读清单与验收边界

B56沿设计六主题：学堂/词馆定义、学堂会禄、学堂会食、生处见克、学堂会贵、总忌；这是阅读清单，非六条配额。

B72的12主题已经在原规格534行列明：**正官定义、月令为正、支藏干透、破格诸忌、时为归息、明干取官、贪合忘官、逢官看印、三等官、诸乡、真五行克纳音、古歌集萃**。执行方按这些主题映射既有raw，可一主题多片段、多主题同片段或无足够依据；逐项说明，不凭空补原文小标题，也不为凑数写12条规则。Codex后审具体命题语义与组合，不需要先替执行方挑好12条产物。

本批historical_basis具体OID、正式写入路径与最新V基线**待钉**。不因R25用过2ec...就照抄，也不无条件沿用首批03c02bb。§366拟写`data/classic_texts/...`不是本批实际`knowledge_base/classic_texts/...`，不得作为精确写授权。候选可将待钉项显式记null/UNVERIFIED，不能虚构OID满足格式。

设计列有未来人工批次，说明该方向是设计内范围，**不能证明历史零规则就是“尚未产出而非失败”**。不认可§363从计划推历史原因、从M无manifest推时间先后的结论；001/002旧边界继续。两章历史原因保留未知，但不再要求为写候选而证明未知历史。

## 4. RQ-C-12：准滴天髓诊断清单，独立全集仍未验证

当前C legacy validator12016 B / `5DD6F52B87858424095E2C323DFF63D46F81D93CEAF83FD00A8FC479EC904632`：80–82行查两个清单，217行无清单返回pass=true/reason=no chapter_list。C B2版gqr109414 B / `3B59D199F6595E146D48B3F103E6212CBA456AD874E9C0518015EF2E0A916821`，1515–1526接受该简化形态。C旧报告17037 B / `0ABFEABCBB6DA54E9E5A7106F8671A1F5BA4C546543B092613E2708410B5D8CD`确为该状态，日期2026-09-14，不冒充本轮重跑。

据此：**当前legacy滴天髓G7没有独立完整性实证**，不能说“三书G7全部实证”。另外现代T1候选/裁定要求scope_unverified、fail-closed，是另一版本/目标契约；§367不能把现代裁定与旧validator方向不同概括成同一版本的源码错误。两书有集合对账也只证明对具名清单的登记一致，不证明语义或受信来源。

**批准现在做的**：只读C滴天髓现有raw、all_rules、progress及必要已有来源清单，内存/现有partial列`raw观察集合 / 规则标签集合 / done登记集合 / 独立期望全集来源`。后三者分别记身份，保留未映射和同名歧义，缺独立来源记UNVERIFIED；不猜序号、不把规则集合反过来当验收真值。

本轮独立观察799规则、61个source_chapter、64个raw和64项done；61标签有同名raw，仅raw无规则标签为“奋郁、官杀、序”。这些是观察，不认定三章必缺规则。raw与规则同源、共同漏章时会一起漏，故派生诊断表不能自己证明完整全集。**现在不写chapter_list/section_list、不运行或改G7、不刷新QUALITY_REPORT/进度**。若将来要让门禁消费独立清单，须另交来源、版本和精确实施/测试请求；不把本次诊断许可称为G7已经由空过变实证。

## 5. RQ-W-08定稿；W执行不批，准有界终态准备

### 5.1 选择唯一数据库契约

批准在现有partial的新全文中将harness升v3，保留旧全文作历史。接口采用：

1. `drive_once(api_server, db_path, kb_results=None)`的db_path为显式、新的测量库。内部绑定到`api_server.data_store`真实同一模块；新增binder须显式取得该模块，不依赖未定义data_store。先核私有拥有根内的目标及DB/WAL/SHM都不存在，再绑定DB_PATH、init一次、seed一次、请求一次。拒绝后不删除、不改写已有库。
2. **不采用create=False复用模式**。现选capture313.2只需两个新库，无该模式需要。新harness删除fresh_database符号及删DB/WAL/SHM语义，迁移chat全部实际调用；不改生产data_store/API来迁就测试。
3. 返回保留raw/database/analysis_ids/counts，并交付真实recorder、独立legacy_kb_calls及modules。旧kb_calls=list(recorder.calls)是模型记录，不能伪称旧KB调用；旧字段若保留只保留其既有明确语义，新断言使用真实legacy_kb_calls。模块身份从真实已加载对象取__file__，缺失或来源错误明确拒绝，不能把None伪造成路径。
4. 独立bootstrap库承担import期init。**import后可以存在的是bootstrap；尚未存在的是每次测量目标**。替代§341.4.1“BAZI_DB_PATH所指库import后仍不存在”的错误断言。每请求一新路径，不删库复用；同路径第二次调用拒绝且原字节保留。
5. chat的test05从本次result.database精确查本次analysis_id，不读全局DB；compare显式取得真实prompt_engine模块，不访问不存在的api_server.prompt_engine，也不以sys.modules.get(None)绕过身份门。

现有capture的bootstrap/capture-1/capture-2分离方向保留，不重写已正确链。新harness只在上述契约范围改，raw SSE/模型第二实参、分析行定位及OFF基线方法保持。

### 5.2 不是“只剩接口”——确定性阻断与修法

| 当前断点（行号属本次partial） | 必须窄修 |
|---|---|
| stage_w12仍OWNER=stage_w8（31689），run_w12为stage_w11（31396），且仍选旧stage pin | 新stage/run用同一owner字面量和同一具名文件及全SHA；owner门不相符必须停止，不能仅有LOGS目录就继续 |
| §343围栏8404B，§344去恰一尾LF才是8403B/3067DF7B...；旧stage仍指旧harness/chat/compare | 原稿保留；新终态全文直接与声明身份一致，不靠现场逐次修补换行，七源pin和新受控配置一起重钉 |
| run SEALED将数字环境设空串（31415等），C config40/41等直接int/float转换，必ValueError | 采用源码缺省的确定、类型合法合成值；端口8000/8001、清理间隔300、缓存128、tokens16384、temperature0.3、retries2、iztro10、body1048576、日志INFO。密钥/凭据为空，不等于所有配置都可空 |
| config11–37仍先open/read真实.env；封环境键只防覆盖，不阻读取 | 采用下述受控配置方案，不能继续宣称SEALED即避免读取 |
| run call内建record，main待call返回才append；stdout写失败会丢当前阶段及stderr（31490、31507–08、31539–40） | 启动前把record加入阶段列表；取得进程结果后先保存两流长度/SHA和rc，再分别记录每条流落盘/读回失败；已有结果不可被异常抹掉。无owner只交会话原始信息，不根内补写 |
| pytest未禁cacheprovider/ambient插件（31463等） | 沿A的环境隔离：清PYTEST_ADDOPTS/PLUGINS，禁autoload，-p no:cacheprovider，-B和禁字节码，固定TEMP/TMP/basetemp及具名JUnit；不偷偷扩大测试集合 |
| 旧chat还调删库helper，compare导入先建测量库 | 按§5.1迁真实消费者，不能仅修改接口声明/spy后继续旧调用 |

**受控配置方案现在定方向，不再留二选一**：未来私有W包可准备一份来自固定C config原字节的具名测试副本，只禁用副本的模块级`_load_dotenv()`调用，其他源码保持；在baseline和candidate导入业务前，用相同的该受控模块绑定`sys.modules['config']`并记录来源/全文SHA。不得改C config/.env，不读取、复制、打印真实.env或密钥。新副本及其导入接线全文、pre/post身份必须列入候选物化白名单；仍只准台账文本，不实际创建。确定合成环境表同时用于baseline/candidate，不能一侧读ambient、一侧用桩。若存在不经config直接读.env的具名消费者，要在同一边界表明确阻断，不能声称单模块屏障覆盖未知全机行为。

这不是生产配置改造，不造第二套产品框架；只是限定合成实验的输入。既有C四API编辑正确部分、provider/生成器和fixture内容不因本条重做。

### 5.3 本次准许的完整准备交付

在现有partial追加**一个选定终态包**：新harness v3、迁移后的chat/compare、必要capture适配、新受控config及导入接线、唯一新stage/run、对应gate白名单小增量；旧稿不改。给每块字节/SHA、实际调用点和根/配置/库/流写面的单表，完整AST/纯内存机械提取和pin核验。run与stage filename/owner/BLOCKS/门引用一一相符，遇确定性错误直接改新候选，不再以“被冻结接口未获批”为由停在已解决方向上。

七步仍为owner→materialise→fixture→capture→pytest→compare→change_set；不能漏A1或把自己与自己比较，不增真实语料消费者。预备正文完成后交Codex静态审核和单独执行许可；**本条不准落盘W脚本、不建W根、不执行七步或试跑一段**。保持不Kill、不重试、不换路径、不清理的执行纪律，实际执行仍须新的完整授权。

## 6. 旁证勘误与下一步顺序

- §365“两树缺日志所以从来没有过”“当前搜不到引用所以一定仓外旧管线”“相同mtime证明随批拷贝”均不成立。只接受具名现存扫描未定位写入者；历史创建/丢失/入口仍未知。缺日志不自动证明失败，亦不能证明合法零产物。
- 设计中计划B56/B72不等于已执行批准，更不是历史零产物原因证明。R25仍按002分层；本条不重审或代签其正式准入。
- 正式run manifest不是事后补三个字段即可把历史生成变VALID；不得凭本次候选文本制造缺失运行事实。

下一步可并行推进**已有明确准备权限**的三件：①先B56候选文本、后B72原文映射；②滴天髓三轴诊断清单及独立全集缺口；③W按已定接口和阻断表交一次自洽终态。A不再重跑或重复清点同一根求授权；新事实才补报。停止对未变裁定的无效轮询，不用凑足轮次；无授权内新增事项时保留blocked即可，不等于总目标完成。

本条Codex只新增裁定、追加主台账、更新索引、在partial末追加入口；原五件、旧manifest、epoch和A/G现场、C/M源码语料不改。DSH下次从实际epoch链头正常桥接Codex追加（本次审时末序95），保留缺35，不重写旧行；以最新实际链头为准，不把此处序号当可复用编号。

真实数据写入、模型/API及用户数值预算、受信来源、T/V/R25签署、PROD、真实软件接入、清理、提交/推送和D1–D7最终验收均未获本条授权。**A限定PASS与三类准备许可，不等于四书蒸馏或软件总目标完成，也不自动恢复外部goal。**

## 7. 落盘复核

裁定入口已登记主台账2017行、索引44行、partial33810行。主台账原352507 B前缀SHA及partial原2250374 B前缀SHA与写前一致；索引只切换最新入口并保留前条内容。epoch、旧manifest、原五件和C四业务文件共11项长度/SHA保持写前值。A根在落盘后主审再次遍历复算仍为146文件/59目录/446156 B及§2.2同一摘要，未发现reparse。

Codex追加后的partial为2254345 B / `35EFD5E9D851A5B5C918BBE8BC8A976E759D6AF524A8DADD94AFF5FB4763864F`，供下一条正常DSH回执桥接，不要求为桥接另开执行或重写epoch。正文长十六进制身份机械扫描均为64位；起草中runner摘要曾误多抄一字符，已在发布入口前以现存Get-FileHash改正为§2.3的真实64位值，不把错误草值当现场身份或漂移。上述是具名对象和追加保真核验，不是全工作区全过程零写入证明。
