# ADJ-20261105-003 — Git v4.1 / RC2.1复审、快照边界与分段收口

日期：2026-11-05（Asia/Shanghai）。裁定方：Codex。对象：partial §274、§275及审核期间新增的§275.15；本条不裁四书真实内容准入、生产许可或最终D1–D7。

## 1. 决定与适用快照

1. **Git v4.1不按现文批准执行；旧六项中的实修予以确认，剩余修正限定为§3四项。** Git与S1-A独立，不等待R25、真实数据T、PROD或M维护人；无需再添加第三个helper或扩展查询范围。
2. **RC2.1不批准建根、物化源码、导入业务或pytest。** “五链全部闭合”不成立。模型实参位置、根/neg父目录顺序等已修；E1插入、OFF状态、重复种子、授权完整身份和捕获隔离等仍有确定问题。不是因为未执行便否决，而是代码仍不能实现已定契约。
3. **停止十文件整包的无界迭代，改为三个有明确依赖的文本审查单元：G（Git窄修）／A（provider+fixture+准入断言）／W（聊天驱动+构建捕获）。** A先固定完整授权投影，W不得再重写A契约；G可先交。仅允许原有partial＋epoch2内的纯文本准备及标准库纯内存语法/原字节机械核验，不授权这些单元的候选函数执行。
4. epoch2最初三条及随后新增sequence=3的链接、最初交付快照的纯插入证明**有限接受**，不补认旧manifest历史，不追认本轮临时文件创建/删除或全文件重写。详见§2/7。

本轮先读到的partial为 **1443259 B / 7F34090F547F09398773ADE9409F224A2C6EF0D56EC64AAC131E52378B0978BC**；十份源件初始身份均与sequence=2所列相符。审核期间文件变成 **1444856 B / B6B009193355A54C3BB7F1A6E0144961A2FD8CE20EF2AA7B9141CD28960CC241**，加入§275.15并就地改了四块。主审补读这些修改，**不继续以旧“90-steps未写”或tmp_path参数为现存缺陷**。下文行号以后一快照为基准，未受插入影响的前部行号相同；本条之后的新修改不自动纳入。

这不是对DSH整个会话或全过程文件活动的审计。当前无执行许可，不存在本条已消费的Git/测试授权。

## 2. 原字节、回执与版本保全

### 2.1 独立复算成立的部分

- 在最初1443259 B快照，删除§275插入段81122 B，可精确还原 **1362137 B / 34801FDF16566EE3FEB7329FE1FDEDC45FC28061AD73A865E552234A20901E02**；再删除§274段37136 B，可还原 **1325001 B / 60C17764D6F3F80624082A36223A8BF80F99DAE8C6E429894EB7CBAC6D50CA91**。这是最终字节的插入相容性，不是所有中间操作都只追加的证明。
- epoch2为 **10289 B / B8D15AADA284DBA2B475D8EF4219B2CE09516369FA79E04BCF7658A3EBC02037**，3条、末尾LF完整。sequence为0/1/2，逐条previous_record_sha256匹配上一条**包含LF的完整原字节行**。
- 三条原字节行SHA分别为 `08B4B233BF33A310B9EF9758433432F1E9D28FCC02119CDEAF358434ADBB49FB`、`3B67AF0A724F0A6D5A96BB5B09C74C688181E6FFB4577CC35AC8288216EBFDBD`、`FBED46DED273CCF91090E3986CF4A410CCA3A744CD6C6661EAB9436E06B9C3C3`。首条2306 B仍与Codex初始化原件相同。
- 审核中又追加sequence=3：现epoch为 **14640 B / EF099FB4E5CF0B89C14B577EB32FF8075D3F3DA878C885082D73EA63AA672A0A**，原10289 B前缀SHA未变；新增4351 B完整行SHA为 `ADDD07A9BCFE9829BE24179713C55A3C01A31BA16830D837495FA1BE39C715BC`，previous正确指向sequence=2，并将partial的1443259/7F34…到1444856/B6B0…修订据实桥接。该新回执的“20参数目录”“每个标题已刷新”仍有内容勘误，链正确不等于所有自报正确。
- 冻结旧manifest仍为 **521433 B / 2D653A73263084E586C50BEA907848B51CAF609ED449469AED1F2051F20545A3**；原五件及C四个具名文件与上条观察身份一致。不扩大为全树零变化。

sequence=2绑定的是最初交付快照，**不是审核中修订后的partial**；sequence=3才绑定后者。不把历史回执判为篡改，也不把旧ledger_after冒充当前身份。未来正常回执据实记录后续变更与Codex外源追加，不改旧条。

### 2.2 被审正文身份

代码块身份域为UTF-8、LF、保留块内文本和一个末尾LF；只证明被审文本，不是落盘/运行证明。

| 块 | B | SHA-256 |
|---|---:|---|
| Git runner | 21751 | F39C6AA1EB169CB784FDF2BD23056529A7C713D08DA87A1E9517877339949F27 |
| Git launcher | 8045 | D3EFE01BC22DEFA259B7D47F8E410E755D501B4A322303A3F0634358767C0B2B |
| provider | 23951 | 3E04E27226CB962976D392BFE7B0A6CA0376E034FCF1912BAE135FAA8940FDE3 |
| fixture generator | 16801 | 104FB7ED78A952DE3A5900E9867B5CF74EECA82C720A80B3E0B596FF2D05A1B3 |
| shared harness | 4124 | 1ABBA974EAAF77B22570510BB8617386A8513F94957464C52A9E44FA375AC626 |
| create_root | 1567 | 970101CFBB35768C452486F78F79153D1A17914283D3BB42DAF706E5BD54F677 |
| check_preimage | 2270 | 853A2F16D84E0FC605C396F3381F8404E80016084CA9EE1279CAEDA5DE13F50D |
| check_change_set | 1203 | 90A61F1188ED68325BCB2AC63033213AB5C475E777240DE652B17DC28E47B99B |

审核中变动的四块，旧身份仍保留在初次工具读取和sequence=2，不以新值抹消：

| 块 | 初次B/SHA | §275.15后实际B/SHA |
|---|---|---|
| tests | 7348 / F24212F2FA7EDB822A1DEAAA058BE26B12F0D9196486336315A622BAC1DF28D8 | **7340 / A322260C9D0601A731439AF471727FBF4C441C4D45E808BF4C9E12DA79A19DD7** |
| capture | 2065 / 2FBCE0AC6713D6A9D9FEB2999437458C669F856B814B80A0C2091AC865829D27 | 2102 / A409364633CCC362DF58726AB16EB368FB8A9DD08DC31D8D8C79FDBB225BBADE |
| apply | 3905 / 2DD1097621199E11DE748FA99902EAF1CCBEE120BC25F9095A1FCB0E8D08018A | 3905 / 772C8B5E5E1BC427D9FE00A612D3C06A8F253CBAD7BF7B252F50AE76B13EC0BD |
| wrapper | 3776 / 07880C2470DBAE0C456719E9070D3D95BB40C5D9984C60BFBB7D554F152FA722 | 3980 / 2647748686F405E9BAF88169B35832A019581C10DEA1127DE66CDDE2F310EA11 |

**tests标题仍写7348/F242…，未随实际7340/A322…更新**；“各标题均已刷新”不成立。请以后用一个具名选定包的完整表，不混序号2旧回执和新正文。

## 3. G单元：Git v4.1实修认可，剩余四项一次收口

已确认：tag头object恢复FREEZE；launcher排他建根失败不写；runner验证所有权后才设置ROOT；成功/失败保留完整RECORDS；定稿收据长度/完整SHA恢复；三路径唯一性/40hex及生成器blob校验恢复；完整外层与原始流捕获已提供。PENDING只作待审语义、candidate祖先只作图事实，分型保留。

仅收下列窄修，不再重开其余正确部分：

| # | 确定问题（partial行号） | 本条选择的处置 |
|---|---|---|
| G1 | :16329在16次Git后才judge_anchor，未恢复原前置门 | 将锚点完整5939 B/SHA/四OID等绑定移到**首次Git前**；可以在已拥有的证据根留门结果，但漂移时Git计数必须0。C17是文件读，不是第17次Git；同步把最终计数改为筛选C01–C16恰16，不能因C17已入列而必败 |
| G2 | :16458/:16584新增600秒runner级subprocess超时，会杀runner；原单Git60秒不授这种处置 | **删除runner级强制超时**，保留单条Git60秒的既定失败停止语义及部分输出。工具等待可转后台，不Kill/重启、不授权杀后代；不能用600秒小于16×60秒的外层另截断收尾 |
| G3 | :16033把非空stdout标real_empty，空字节反标not_output_empty | 删除这项冗余错误字段，或严格分unavailable/empty/nonempty；availability与长度/SHA仍保留。占位0 B不能冒充实际空输出 |
| G4 | :16048–50先写两流工件再入RECORDS；第二件写失败会丢当前已发生查询记录 | 先登记当前调用的argv/rc/阶段/流长度SHA，再写工件并补实际工件身份；写失败要留该调用及失败文件，停止后续查询。未开始的调用才可NOT_CHECKED |

下一稿只在partial追加“v4.2完整runner＋launcher与相对v4.1四项差异/完整SHA”。**不必发明第三helper。** 源码两个固定路径、缺失门、排他物化/外部SHA/固定launcher启动与会话退出码，可在将来的执行批文中直接指定；本条尚未授权物化或启动。launcher内部自报自身SHA不是外部门。

preflight、建根后的文件写入或启动OSError，若无专门结果文档，只能交回原始异常/会话输出，不能承诺97结果每次都存在。不得在不属于本批的根补写失败证据。环境的Git替换/协议/惰性取回屏蔽保留；--check、生成器执行和任何额外Git命令不在G范围。

## 4. W单元：七步存在，不等于运行链闭合

以下是静态源码推导，**没有执行apply或pytest来制造结果**。

| # | 证据与后果 | 最小解决要求 |
|---|---|---|
| W1 构建/状态 | E1_OLD :18215只含assemble开括号行，:18261把赋值插在其参数列表内；C :1516–1521证明后面还有四个参数及闭括号。helper自身AST过，不代表其生成结果可解析。E3 :18226又将dict与字符串off比较，OFF也加classic_state | E1改为完整assemble语句之后的精确边界，纯内存重建**最终handler**并parse；E3取state字典的state字段比较。保留原OFF无新增done键，不改生产函数签名 |
| W2 数据库拥有者 | capture :18109和session fixture :17830向同一个DB各seed；harness :17728–34普通INSERT固定两个主键，第二次必冲突 | seed只有一个拥有者，后续核对已建行，不用INSERT OR REPLACE掩盖复用。A1可用分开的、明确允许的新合成DB；存储测试仍经真实保存 |
| W3 A1确定性 | C data_store :418–419/:605–606用uuid4生成analysis_id；capture及test01独立调用，却比较包含done.analysis_id的完整SSE原字节 | 明确A1受控ID提供器/确定性合成输入与独立DB，仍走真实save；不删ID/改帧归一化冒充原字节相等。正常done、非空固定回复、模型实际调用均须断言；不能退回查无命盘早退 |
| W4 证据与异常 | §275.15确已补90-steps.json，移除unused tmp_path，认可。但_run仍只存替换解码后的尾4000字，Timeout/OSError无捕获，无JUnit；首次create_root失败后仍无条件向ROOT写90文件，可能写入未拥有的旧根 | 所有步骤原始stdout/stderr、实际长度/SHA、rc/异常/可得性与JUnit排他捕获；失败后不再运行测试，但已拥有根内允许证据收尾。未拥有根一律只交会话异常。不能只补一个最终JSON便称完整捕获 |
| W5 身份/隔离 | create_root先写根后现采C四文件作owner；check_preimage只要求三源存在、记录SHA而不比钉值；业务import发生在门之前。TEMP/TMP仍外部默认，未basetemp，设置了AGENTS禁止的外层PYTHONIOENCODING；C config导入会读.env，api配置LOG_FILE | **首写及业务导入前**比较固定C四文件、launcher与选定源码全身份；动态before只作漂移快照。临时/basetemp/日志全部具名私有域，去外层PYTHONIOENCODING；预设/隔离导入配置，核实际业务模块来源而非把stdlib/site-packages统统拒绝 |
| W6 测试证明力 | N18题在正财/甲/子下仍0分；:17908仍查original_text而非实际输出rule。旧KB桩无调用日志，S1A05只有块存在；本次存储虽改正确ID，但只用短输入及hash长度断言 | MCQ须真实可匹配且有score>0正控，许可齐全，断言其实际rule和identity不入块；记录旧KB调用及参数，不仅看空结果。按本次analysis_id精确取行的方向认可，存储继续核本次sihechu及原表达式；短fixture仍只作有限证据，不强行扩大成真实长提示词截断验收，也不恢复全套固定ID或读末行 |

§275.15现已在构建循环前对candidate/tests排他mkdir一次，随后只写文件，**这项修复认可，不再列为阻断**。生成器仍有parents=True/exist_ok=True，不得据此声称每个neg目录都独立取得所有权。受控根内哪些容器创建一次、哪些后续复用要写清，不增加任意父路径权限。

check_change_set仍只检查C四文件及根级bazi_data.db*，不核候选postimage，也不能证明整个clone或.git零变化。可保留检查面，**结论就限于这些字段**，另列候选保护/读回身份；不是要求全机文件审计。

## 5. A单元：完整身份与就绪投影仍未落实

认可的实修：bundle必需且None不绕门；manifest/receipt分离；全库存成员与清单对齐；acceptance开始分v/readiness，非零approved显式拒绝ready代V；digest开始重算；匹配恢复rule/original_text两正文域；SHA排序及N13/N19两种零态正控存在。

但下面不是新加生产签署前提，而是ADJ-002已定契约尚未实现：

1. **ID-only授权未消除。** :16773–85、:17104–07及registry :17388–95的covers仍只是record_id列表。保持受信registry和授权digest不变，替换同ID内容并同步manifest/receipt/approved的SHA，仍能沿用旧许可。授权/验收covers必须绑定完整四元组 **(record_id, record_sha256, source_path, snapshot_commit)**；独立负例覆盖同ID换内容、换路径、换T，旧许可均不适用。不能只在approved里补四元组、许可本身仍ID-only。
2. **readiness投影仍是自一致，不是受信绑定。** projection_sha256未纳入authz_projection，trusted approvals也不存它；:17051–56仅将自述值与当前库存重算值比较。改库存并同步改自述投影，仍可沿用原ready基准。将该投影纳入受信来源/digest绑定，并核受信anchor_type与entry一致；不是只验证二者各自在合法域。
3. **当前授权状态缺口。** trusted approvals.status不必需、不核域，:17033只拒等于revoked，缺失/frozen均可过；现N12测的是record状态，不是授权状态。分别核授权状态缺失/未知/revoked，active才准。记录状态的现负例保留。
4. **零态无依据早退及倒写负例。** :17088–90对任何approved=[]直接返回，无derived_from也zero_prod。恢复合法permission+V空批准、合法ready-only两正控，以及没有合法依据必须拒绝；N05“只剩permission”不是“仅V”。分别覆盖有V无permission、有permission仅ready无规则V，不能拿N01角色错放代替这些门或仅改码标签。
5. **输入边界/错误分型未修。** :16809–14先resolve再lstat仍丢原链接与祖先证据；manifest/receipt/registry不走该门。所有输入在读取前核原根/祖先/逻辑路径及reparse限制。JSON读取OSError和顶层OSError仍映missing，不能将不可读当不存在；选定的错误码表须给确定分型。所有record字段须类型核验，不能让非字符串越过准入后在try外抛TypeError；规则在mcq.jsonl的域不一致也必须拒绝或携带真实路径，不能:17190–92硬写rules.jsonl伪造输出identity。

词典另作明确选择：**沿ADJ-002要求恢复既定“七杀”项，不接受把“偏官”自称恢复。** 如要同义词扩展须单列理由和探针，本条不默许扩大。已恢复的两正文计分域不动，metadata不参与。

A下一稿只交provider、fixture和它们的合成准入断言全文/身份及上述反例映射；无需先搭聊天数据库/启动十份文件。仍不运行候选。A契约固定后，W复用，不再同时改变授权模型和业务装配。

## 6. 计数与自修口径

- NEGATIVES与NEG_EXPECT实际均有 **21项**（N01–N13、N15–N21、N23），其中**18拒绝负例＋3正控**，不是20目录/20负例。现有18个函数中一个参数化21项，按当前定义理论为38个实例；**实际收集数未执行，仍NOT_MEASURED**，不能报18、24或38 passed。
- 模型记录器现在确按(chart, message, system_prompt=None)记录，查第二参的修复关闭原读错首参问题；本次唯一analysis_id取存储行的方向成立。但这不关闭DB种子与A1确定性问题。
- 本轮没有运行任何候选，未用运行结果证明“删门即红”；N18仍有可静态构造的假绿，不以代码块compile通过反驳。

## 7. 过程偏差、单写者与下一步

1. 执行方自报创建后删除 `_rc21/`。ADJ-002只准partial/epoch文档准备，不含其它源码/临时文件物化和清理；**按自报登记范围偏差，不追认**。绝对路径、产生/删除工具迹本轮未取得，不补造；不要为补证再重建/清理。不存在最终残留不等于全过程零写入，也不证明所有临时对象已清除。
2. sequence=1自述曾将partial整体写成CRLF再二进制重写。最终逆删除复算通过，只接受最终技术身份；不把这个结果追认为已授权的全文件改写。sequence=2“ten sources delivered as ledger text only”等说明，不能据此抹去自报临时活动。
3. 审核中§275就地修订不是同一快照的只读状态；其代码头与receipt已经出现不一致。**以后提交选定包即封存，修订在新具名节追加并引用替代范围，原稿不原地改；一次只由一个记录维护者追加。** 审核中不要并行改选定正文。无需为本次再恢复旧格式或全盘找旧件。
4. Codex本轮只落新裁定、主台账/索引及partial入口；不重写epoch2。DSH下一次正常回执按真实before/after与上一完整行SHA追加，明确Codex外源入口和当前选择的包，不改sequence0–3、不假造执行回执。**引用本条之后的当前身份，不再把旧ledger_after称当前权威身份。**

下一步顺序：**G四项窄修可先交 → A完整授权投影与反例 → W确定性共享驱动和捕获**。这些是现有范围内的准备，不必再问“能否改纯文本语法”，也不得借此建脚本/fixture/根、导入业务或跑测。完成各自正文再分别裁具体执行批，不自动串行。

真实四书生成/预算、来源补证、受信T、R25用户签署、PROD、S1-B真实档案/缓存、清理、提交/推送与D1–D7仍另批。用户非生产设计确认尚未取得，本条不代签、不arm外部goal。四书蒸馏与软件实际接入仍未完成。

## 8. 审核与文档写面

主审读完整runner/launcher、provider/generator/harness/tests/六helper及C实际调用/存储/config；三个只读子审分别复核Git、驱动链、授权投影。systematic-debugging只用于静态数据流追踪；标准库解析/原字节哈希不是候选函数或测试执行。当前源码、回执与具名快照优先于记忆摘要。

本轮不运行Git、pytest、Ruff、候选函数、业务import、服务、模型或生成器，不创建候选/fixture/test根，不清理，不改C四文件、原五件、冻结manifest或epoch2。仅新建本裁定、维护Codex索引、追加主台账及partial入口；写前/写后对这几件文档及具名保护面核验，不能推出全工作区/全时段零写入。

落档读回快照：主台账 **344963 B / 2F3E6D93C669BA7CC3BB545C28A14AF145CFB8E7B00B37AF87DB3BB368C69A18**（本条入口:1991）；partial **1448106 B / 601C4E6C8A97C396CF9D0EDB78A165A904D86408AA5364A65E16199BE5A46A77**（本条入口:18545）。分别保留写前343510 B / AF6B1FF1…与1444856 B / B6B00919…的完整原字节前缀。索引 **14945 B / BBC78045BD9C2A5BF506D856F54427C10BF54D2A84A90C4AA85713C41B1F5E40**，仅日期与新增裁定行变更；逆转这两项可精确还原写前14408 B / 23F4279BA5881DA69845B52E1FC564C7C0A2D3F9C40A55AC28D631D01C2D7DF4。原五件、旧manifest、C四文件未变；epoch2保持写前14640 B / EF099FB4…，不由Codex补写执行方回执。此处是读回时点，不将以后合法追加误记成漂移。
