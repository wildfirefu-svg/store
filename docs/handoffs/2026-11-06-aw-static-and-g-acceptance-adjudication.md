# ADJ-20261106-002 — G限定技术验收；A/W静态复审与五项请求裁定

日期：2026-11-06（Asia/Shanghai）。裁定方：Codex。对象：ADJ-20261106-001后续G交付、A/W选定文本及§297/298/299；不是四书总体验收。

## 1. 依据、快照与结论

权威前条：[ADJ-20261106-001](2026-11-06-gaw-adjudication.md)。本轮先读AGENTS及原裁定，再从实际文件提取源码、重建终态、检查控制流，并以三个独立只读子审交叉复核。未调用Git，未导入或运行候选、pytest、Ruff、模型或业务入口。标准库哈希、AST/字面量和文本重建不登记为候选执行。

审核最初读到§298，随后出现§299，本裁定明确纳入§299后固定范围，不追随未来轮次：

| 文件/时点 | 原始字节数 | SHA-256 |
|---|---:|---|
| partial，含§298 | 1800289 | 8B385E0D6EDCD77607C87269B0079240393C789E32F87AA9104ACA21F74B7036 |
| partial，含§299，Codex本条追加前 | 1808024 | 3C2BB94802F968C8ACEF9A796D9EA4BB7CFA0245A32AE8E02C7A5EFF14B4A32A |
| epoch2，序0–27 | 64216 | E8F3A71584995A12E0951CE781724815FF76F7C5BED30CC25A1556514177031A |
| 主裁定台账，本条追加前 | 346370 | 9FE3982A55254F48B86334511325061489D7F82B1B2E98B021727DB1CA2AF9AC |

epoch2的28条序号连续、前条完整UTF-8行含LF的SHA链接全部匹配，末条绑定含§299的实际partial；移除§299精确还原含§298的上述身份。此结论不恢复旧manifest历史，也不证明所有历史操作合规。旧manifest仍冻结为521433B / 2D653A73263084E586C50BEA907848B51CAF609ED449469AED1F2051F20545A3。

结论：**G现存归档证据限定技术验收PASS，原执行许可消费收口；A/W已修部分接受，但当前两批实际执行均不批准。** A可独立于W推进，不以真实R25/T/PROD或W聊天链完成作为A合成测试准备的前提。

## 2. G：归档证据限定技术PASS，禁止重跑补证

证据入口：`G:\project\agent-a5-lowil-zone-001\git-freeze-capture-v42\`。

本轮独立核对了40件现存文件及空tmp目录；97号清单所列39件的长度/SHA全匹配，98号收尾对既有清单的绑定匹配。两源与01-runner归档符合前条指定的原§276 v4.2，不采用§278 r1：

| 对象 | 字节 | SHA-256 |
|---|---:|---|
| 原runner | 23313 | B57385824E393A54B1CD3F7D299BA8ABF14421AC031A30BC944046BB60A9307F |
| 原launcher | 7611 | F496292E475017048A1E0685A0B17A5FC1EB3268060E488BF5449CE7768A69ED |
| 97-launcher-result.json | 7043 | E776CCE6D45AD71D4A8334DD2DB8F1E2E6F4F0EB867C42B9FB682FA31D4B12B8 |
| 98-closeout.json | 28335 | 011040EE5572AF32F6A6CD17803DD397E061B565155EDAA95AB564E3C51D726C |

已独立支持的事实：

- 记录顺序C17、C01–C16；锚门1次、Git记录16次、总记录17条；16组argv/cwd符合批准表，均completed/rc=0。32份Git原始流长度/SHA与记录匹配，16份stderr为空；C17工件等于该记录去掉gate_artifact。无现存99失败件。
- 离线按Git对象格式复算C07原始857B tag正文，得到`c3a1e37f261b086bd31cdb9deab6453587df7b3d`，tag头指向FREEZE `b7c62738005ed2babd1e577ee3b9dcdee382c8f9`，不是PAYLOAD。这里未新增Git调用。
- C11三个blob OID与C12–C14原始载荷的离线复算相符，冻结长度/SHA匹配。C08/C09归档支持PAYLOAD/CANDIDATE祖先查询成功；C10恰一收据路径。
- C15/C16收据键集相同，唯一字段差异为`tooling_payload_commit`：payload版本为`PENDING`，冻结版为`5b960b6c971bfe09ea8ece3936d226c3f2514f5b`。两版note都含PENDING文字，不能声称只有payload全文有该子串。候选数据提交为`51eb92b5e332fd425e241c940ec4c45c243db6ed`。
- 现存launcher汇总支持child rc=0、PASS、problems=[]，其runner输出两流为空。现存内容与前条精确源身份、调用表、冻结图查询及捕获链相容。

限界：本轮未取得实际pwsh提交正文/原作业元数据及seq/callId，故不补造索引，不独立宣称3072B包装逐字提交或全程严格合规。`G_PY_EXIT=0`仍按§287执行方会话报告登记；97号child rc不替代pwsh自身退出码。现存记录也不是全机进程次数、额外操作不存在或Git全程零文件活动的审计证明。PASS不包含生成器`--check`执行、来源可信性、人审、NON_COMPLIANT解除、真实PROD或A/W通过。

原G许可已消费终结，不为缺口重跑、不追加Git或探针、不清理。D-23本次指定冻结图核验子项按上述限定范围收口，其余事项不自动关闭。

## 3. §297静态证据：接受实核结果，纠正适用范围

采用§289.3 provider、§296.3最终generator、§290.4准入测试及§291/293源件；按§294/296唯一声明的路径/选版变换，独立复算八份物化终态，8/8匹配。域为代码块UTF-8/LF并含块内末尾LF，不以字符数代字节数。

| 终态源件 | 字节 | SHA-256 |
|---|---:|---|
| provider | 28608 | 0F6D8D70B894C76E0E79F42C60F8EF9185EC21372515BB60B5A260E2FF8C983C |
| generator | 19579 | E6F1E8795FFC168F9D89465E971AA8DAAFC8146A54EA7C4D2402174A9A800514 |
| 准入测试，W根变换后 | 6534 | 8E7EB8DFE7C14C52B7D89BE204394EA88DD6CF2BEDE323C1DFF82A5AA5701055 |
| harness | 7472 | 4E558F5E8B7B219E56AF1A236F732347B935C06657195EEF90C5DBEF36954674 |
| capture，根argv变换后 | 2953 | E8A27356908FF617E7590BA9674E88F1BEFF8AB354DF93B4364D677050AA7A51 |
| chat测试 | 4393 | A12DDF9328775FCF6FE7DE21E044CD89827D24991FBD82FCBBCACC778FC14627 |
| compare | 1646 | D8627EB165EB6C260E5BAC309B7308A68D818FF714E8CE8F444158BAB9374555 |
| change_set | 3827 | 29CE745438CF5B2B78168599B9A3B89467EB98E1D1DACB8B16BFBAC3D1113FFA |

对应重建stage终态8525B / F39DB4D8777AEE05366DE4D39099C5329FED596F9E58677326758DD3666120BD；run终态5202B / B441EFA9A1A549E0B1CBE42EB4B86AD87D7EFD7FEAF0321795281DE9F90A17E6。后者仍调用名为stage_w3.py的选定终态，不因文件名推断选版。

§298 provider的`6d7f4533…`为旧版摘要，须在新增勘误页指向本表0F6D…；不改已封存正文，也不据此否定实际stage的正确pin。七步而非八步的计数更正接受。25个fixture目录中N13/N18/N19是正控，故应称**25例=22拒例+3正控**，不是25负例；实际pytest收集及错误码仍NOT_MEASURED。

symtable/AST/符号闭包、字节身份和常量表是有效静态证据，但不能证明pytest fixture注入、文件所有权、先后阶段产物存在或数据库生命周期。它们与下列运行级断点可以同时成立。

## 4. A独立批：三处确定问题及一次窄补正

以下行号锚定本轮含§299快照，后续仅作定位，不冒称C业务源码行号。

1. **test11缺case来源**（23586）：`test_a1_11_rebound_identity_is_not_covered_by_the_old_permission(case)`无参数化，也无本批case fixture。test04的装饰器不供给另一个测试。须显式参数化N24/N25/N26，保留每例完整digest自洽与旧permission四元组不覆盖的断言。
2. **N16分类错配**（22682–22685、25600–25601、23616–23620）：只删registry.baseline的acc-v，先破坏baseline/approvals精确键集，正确先拒`invalid_structure`，不可能按现test04/test13得到`missing`。保留provider完整集合门。原N16保留为集合破坏拒例并改相应期望；另列真正资产缺失的独立fixture/探针证明missing与rejected分型。不得以修改正确provider来迁就过时断言。
3. **N26提前被调用T门截断**（25636–25640、测试23488–23491）：fixture已改T为7c7c…，调用仍固定5a1a…，故先`commit_mismatch`，尚未验证旧许可不能覆盖新T。须为该场景显式绑定独立已知的新调用T，再保留旧许可covers，断言`not_permitted`及新四元组不在旧covers。另保留原调用T不匹配为独立门测试即可，不以它替代重放测试。

§299的自查发现N16/N26错配是有效证据；**不采§299.4为替代方案**：同时从approvals/baseline摘acc-v可以另测“受信接收缺失”，但不保留原集合破坏用例，也不等于资产文件缺失；只把N26期望改成commit_mismatch则丢掉新T许可重放覆盖。不能为了绿灯缩掉原负例义务。

另一个有界分型补点：provider `_private_path`最终lstat仅专门捕获FileNotFoundError/PermissionError，其他OSError会落总兜底为missing；不能称所有路径读取错误都已分型。补同类OSError→invalid_structure的明确分支与一条伪后端探针，勿扩展授权模型或新增真实路径探测。

认可已修且不重开：完整四元组投影、按ref/record_id分查、受信集合覆盖、N18完整permission链及可命中MCQ、全库存ready重绑、N24/N25和N27不同攻击、原路径祖先先lstat、JSON/read_bytes的现有分型、generator文件xb及读回。这些不是当前拒批理由。

**仅准下一份A修订文本**：追加新版本测试/上述分型小改与一份小型A专用包装；一次声明独立新根及neg容器拥有者、固定launcher、源块/终态完整身份、源件物化、私有临时路径与原始stdout/stderr/退出码捕获。无聊天导入、无W候选物化，不要求先解决W。不物理创建这些路径或源件；实际A执行待该完整正文另裁。

## 5. W七步：当前执行不批准，按六项收口

| # | 当前断点与依据 | 必须的窄修方向 |
|---|---|---|
| W1 | create在24813–24814建candidate；materialise在24830–24832因其存在返回3，24842又要建。§296选版没有改它，02必停 | candidate唯一由materialise排他创建；create只建自己拥有的其他容器，不用exist_ok、清理或覆盖绕过 |
| W2 | compare仅插candidate（24502），而candidate只复制三个支持模块；独立进程cwd为ROOT，缺config/auto_analyzer/bazi_calculator等C业务依赖来源 | 显式固定C依赖后备路径，候选优先；记录具名业务模块实际__file__，不依赖ambient PYTHONPATH救场，也不一概拒绝stdlib/site-packages |
| W3 | change_set REQUIRED要ROOT/90-steps.json（24553）；wrapper只在七步结束后写LOGS/90-steps.json（25161–25166） | 检查本阶段已完成工件；最终总结由外层最后发布并验证，统一实际路径，不要求未来总结自证存在 |
| W4 | fresh_database在23709–23711删除DB/WAL/SHM；capture两次drive_once和chat反复重用同名库 | 每个比较/请求使用独立且不存在的新DB路径；先绑定实际data_store.DB_PATH再init_db，保留所有旧库/流。不以synthetic取得删除许可 |
| W5 | wrapper基本继承os.environ（25088–25094）；C config仍有真实.env/日志导入面，且pytest未固定basetemp | 在业务导入前隔离配置、密钥/日志副作用及TEMP/TMP/basetemp，具名固定业务模块来源并保留记录；不改C/config或生产.env，不打印密钥 |
| W6 | owner失败先于原流存档即_finish；_finish只看LOGS存在就写，未证本批拥有；流写失败又早于rc/流元数据记全（25137–25166） | 先记录已发生阶段、rc及流身份；只有本批owner成立才根内收尾。未拥有根仅交会话原始错误；证据写入错误也留存已有事实，不向外来根补写、不二次覆盖 |

UUID更正：新序列UUID(int=1/2/3)的hex前16位仍相同，而C的ID取前16位，不能支持一般同前缀唯一性；但当前单次新库一聊天使用analysis/model_output两个不同前缀，不能仅凭此断言该次一定主键冲突。使实际被截取部分随序列变化，与独立新库一起处理，不恢复删库方案。

已关闭旧疑点：物化前于消费、变换后终态门、无用shutil导致的旧缺名、模型第二实参、空旧KB正控、无外层强杀、分件xb读回及API四编辑61574B / 1583568AA44C04992DE2CEF360D3A0E612801E7371B3447B4CF75BE36C1D35CA。此次不再用旧版本问题否定新版。

下一步仅在既有partial追加选定新版本；复用本表未改源件身份，清楚列出修改的源块/变换和终态，不要求重新设计十个脚本。六项及A依赖未闭合前，不申请靠一次运行发现已知必停点。

## 6. §298五问的明确答复

| 请求 | 裁定 |
|---|---|
| RQ-A-01 | **独立A方向接受，当前执行不批**。先按§4补正并交小型完整包装；不捆绑W或真实生产前提 |
| RQ-A-02 | **失败即停、保留输出、不修补、不重跑**。先记实际失败及原因未定，不能预先把任何错码都叫工具缺陷；根因另只读定位后另裁 |
| RQ-W-01 | **本版七步不批**，原因是§5具体断点，不是笼统“尚未测试” |
| RQ-W-02 | **跨树A1方法接受**：固定C前像与候选后像，同一驱动/配置、独立新库及确定ID，记录实际模块来源和完整SSE字节后可比较。插入sys.path顺序本身不是运行取证，也不提前判A1相等 |
| RQ-X-01 | **计入静态证据，复用未改身份**；审核方可针对剩余风险独立抽核/重算，不要求每轮重复全部检查。不得因此豁免运行控制流或实际测试验收 |

## 7. 生效范围、保留与交付

本条替代001中“G尚待执行”的未来状态及A/W已修问题清单，不抹除原批准/原稿/历史偏差。G消费收口；A/W只获上述**文本准备与纯内存静态检查**，不是根、fixture、源码物化、数据库、候选函数、pytest或新Git活动许可。不自动恢复/arm goal，不调用清理、杀进程、重试、提交或推送。

仅本轮裁定文档、主裁定台账、索引及partial中的Codex追加入口可写；原五件、旧manifest、epoch和C/M业务原件保持。DSH下次普通epoch回执从序27真实链头继续，记录本条新增后的实际partial身份；不得改写旧行或伪造Codex前的回执，不要求为此另建治理工具。

真实四书蒸馏缺口、来源补证、受信T/R25用户签署、PROD、生成预算、S1-B真实软件通路及D1–D7最终验收均不因本条获批或完成。**总目标仍未完成。**

### 本轮落盘复核回执

本条已登记到主台账1999行、索引44行及partial的Codex入口26040行。主台账原346370B前缀、partial原1808024B前缀的SHA均与§1写前值匹配；索引仅更新当前有效状态与历史G说明，不适用追加前缀断言。epoch、旧manifest、原五件与C四个业务文件共11项的长度/SHA写前后均不变。

本次Codex追加后partial为1811896B / 764A73839DB96997788FEBA694E13185068D81FE509576A4BC8DE7A1B64249AF，供下次真实epoch桥接，不代写回执。审核端有一条只读快照命令因PowerShell数组文本语法错误未运行，修正后重新读取成功；该诊断未启动候选、Git或写分支，不隐作任何执行批PASS。
