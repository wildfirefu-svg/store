# ADJ-20261106-003 — 选择终态全文；A五步仍须修接缝，W不准执行

日期：2026-11-06（Asia/Shanghai）。裁定方：Codex。前条：[ADJ-20261106-002](2026-11-06-aw-static-and-g-acceptance-adjudication.md)。本条审§300–307，不重开G，不代表四书或软件最终验收。

## 1. 快照与复核范围

本轮重读AGENTS、前条完整裁定及具名源码/调用点，使用根因追踪和两个独立只读复审。检查原字节、补丁重建、AST和静态控制流；未运行候选函数、业务导入、Git、pytest、Ruff、fixture或模型。只写本条裁定及其主台账/索引/partial入口。

| 写前对象 | 字节 | SHA-256 |
|---|---:|---|
| partial，审至§307 | 1870665 | CF66285BFBD599385FDBEBB7D6B3BD35AA7D36148DD6D287E86829CF0F28F713 |
| epoch2，序0–34 | 76914 | 16B6B3A146440D5A500A1405164296350EB0F3496A17EF3BDC90220549A8C0FF |
| 主裁定台账 | 347778 | 736832B2024C7BBA70BB782E99BECE2F16D4C919B54E71EBABD5AA4B75B2A6A8 |
| 裁定索引 | 16492 | 91A220ABC104320DC7582CC83E2F060E35F4DD8C4BF79EC4DC7FAF49D9F3D8FA |

epoch2的35条序号及完整行含LF的前链匹配。但末回执只登记到§305：1865811B / D84920E53E03C83B218FCCAAFBDFA2519C480A29E26EDE2C447801A03694C8EB，不等于当前partial。独立移除§306/307后，精确还原该身份，因此当前差异可定位为两段尚未入末回执的新增文本，不能称末回执已绑定全部现稿。后续按真实情况普通追加桥接，不修改旧回执、不另造历史。

## 2. RQ-W-03 / RQ-W-04：本轮明确选择A

**RQ-W-03：选方案A。** 将选定终态以新具名全文节冻结，新的stage只从该全文块读取，按完整长度/SHA核验、AST后排他物化。新stage不再解析/施加`PATH_PATCHES`或多代运行时补丁；旧stage/补丁表留作历史，不原地删除。§300的N16双删除、N26改commit_mismatch残留不得进入新选定包。

**RQ-W-04：允许新增终态全文节，不视为无效重复。** 标明原基线、替代范围、物化文件名、原字节身份和唯一消费方；全文一旦选定不再原地修改，后续仅追加明确新版本。不是要求重新设计整个工程，也不是要求反复重算未变源件。

计数必须落实到清单，不能只说“七份”：§305所提七件包含三份A终态和stage/compare/change_set/harness四件；而W的实际候选物化表有八源（三份A、harness、capture、chat测试、compare、change_set），stage/run是外层执行器。capture/chat若仍需路径变换，应先形成具名终态全文；如已有精确匹配的终态全文，可原样引用，不必复制。A/W不同fixture根可分别冻结仅路径不同的测试变体，不能借此恢复运行时拼补丁。

**选版决定即日起有效，可直接继续该窄文本准备，不需再等另一份“是否可出全文”的许可。** ADJ-002并未裁过后来才在§305提出的W-03/W-04，不能说它已经“留作待裁”；它也未禁止同步选定源件/pin。本条现在消除方法歧义，但不把已有错误终态追认为可执行。

## 3. 已完成的静态面接受，不重开旧问题

按§301两段式补丁及§306/307声明的单围栏规则，审核端独立纯文本重建，下面身份匹配、AST通过：

| 件 | 字节 | SHA-256 |
|---|---:|---|
| provider v3 | 28863 | 2E555E61162581B48C1EE683F39F61C7BB6D1DC6A54889BD0A313EB72154A3C9 |
| generator v7 | 19728 | A7C28889B6BE83B702BEFB9732BE51F82A410376646F2BC3139D85D8E1222B1E |
| admission tests v5，尚有旧根 | 7543 | 65E4CC54B887C4241C5C7937483B1343C7872062642919FF36C38D9AF469099C |
| run_a2 | 8011 | 31C33B02887B8A14049D01D2AF54BFC3D38C7A7FE8FE42971350610D9ED0252C |
| stage_w7 | 8943 | C35DB9FFD3D8D997F76CD169E7EBF8756C2D9E44A5C9D0338325922E02BEC53D |
| run_w6 | 6008 | 4013568BC87F024131BCF5F49AAFFF180834BD3E36BCD2A231D35035E9DA42F0 |

具体认可：test11已有N24/N25/N26参数化；N16保留集合破坏并期望invalid_structure；N28确实不写registry.json承载missing；N26显式按例使用NEW_COMMIT并保留旧covers；provider两处末端lstat的其他OSError明确归invalid_structure。准入模型、四元组、受信ready及原有正控不倒改。

§307换行提取勘误与两包装身份复现成立；run_a2已有终态PINS及旧锚唯一性门，不能再以“未核终态身份”或“无法提取补丁”否定它。但**核对通过的终态本身仍可能有运行错误**，下节即此情形。

受理计数为**26个fixture案例=23拒例+3正控**，不是26负例。测试收集/实际错误码/新T重放实际结果全部NOT_MEASURED，静态参数化数量不冒充实测。

## 4. A五步：当前RQ-A-03执行不批，六个接缝一次补齐

### A1. 撤回§306 P1的错误归因，固定唯一目录图

§302 `fixtures()`（26688–26689）把`ROOT/inventory`作为生成器argv。§296 `_root()`直接取argv，`ROOT/neg/<case>`中的ROOT因此就是**inventory**。实际应是：

```text
s1a-root-20261106a/
  candidate/    三份A源码
  inventory/    manifest/receipt/registry/provenance/records
    neg/        N01等26个fixture容器
  logs/
  user_data/    tmp、pytest basetemp
```

所以原§302收尾查`ROOT/inventory/neg`正确，§306 P1改查`ROOT/neg`才必然计0。**撤回P1这一项，在新全文里恢复inventory/neg；不为迁就错误收尾去改生成器输出域。** §306其余身份门/唯一性改进保留。

### A2. neg父容器没有拥有者

owner只建inventory，未建inventory/neg。generator的delta在25552–25553对`inventory/neg/N01`调用无parents的mkdir，父目录不存在即失败。选择由A的owner排他创建一次`inventory/neg`，generator只排他建各case容器；不靠泛化parents=True、exist_ok或清理绕过。

### A3. 模块物化名不等测试导入名

SOURCES写`candidate/classic_recall_provider_a3.py`，测试`provider()`仍`import classic_recall_provider`（23482–23485）。明确选择运行模块名`candidate/classic_recall_provider.py`，版本a3放清单元数据而非强迫消费者换模块API。更新物化映射/PINS键，不新增别名兼容文件、不靠环境里旧模块救场；provider内容不因此需改动。

### A4. 测试仍指旧根

tests v5保留`ROOT=...s1a-root-20261104a`（23451），而本批fixture在`...s1a-root-20261106a/inventory`。新A测试全文须明确使用后者并给新pin；W测试单独采用其本批fixture根。该修改是接线必需项，不是放宽断言。不得把旧postimage的SHA匹配当作路径已接通。

### A5. 根拒绝后仍写非本批失败件

owner见根存在返回3，main（26723–26727）却无条件向该根写99-steps-failed.json。这违反“根存在即一字不写”。必须把本次排他取得根的事实与根内收尾权限关联；未拥有根仅向会话交错误，禁止读取到一个旧owner文件就取得写权。源件计划/身份先核清再物化，任何失败保留已产生对象。

### A6. 捕获/异常收尾不完整，隐含强杀未授权

run在两流工件写完之后才append RECORDS；第二流写失败会丢已发生阶段的rc/流身份；TimeoutExpired/OSError也无收尾。先登记已开始/已完成阶段、argv/cwd、rc和两流长度/SHA，再分别排他写工件并记写入状态。已拥有根才允许失败总结；写盘失败仍输出可得原始事实到会话，不伪造缺失流、退出码或完成状态，不覆盖重写证据。

**不批准当前`timeout=1800`隐含的子进程终止。** 选择移除该包装层超时；工具等待转后台只等完成，不获Kill/重启权限。若执行方以后确需主动终止策略，应单独说明直接子进程及后代处置风险后申请，不偷带进五步。

A准入层不导入聊天/存储，继续保持小型独立批；不为本批另做W数据库设计。既有OSError探针会先触发_guard_chain，不能把它当作两个新增末端分支都已实测覆盖；如报告分支覆盖，应增加定点伪探针或收窄声明，不能启动真实路径探测。

## 5. RQ-A-04 / RQ-A-05及下一份A正文

- **RQ-A-04：路径方式接受**。私有根内新basetemp、candidate单一业务导入来源可用；固定解释器/源码身份、关闭pytest缓存与字节码。清理PYTHONPATH等ambient注入及pytest第三方自动插件，保留显式所需依赖；不设置外层PYTHONIOENCODING=utf-8。确认实际provider.__file__来自本candidate，不导入API/config/.env或数据库。这里是包装契约接受，不是当前脚本运行许可。
- **RQ-A-05：按26案例（23拒+3正）受理**。名称/精确集合来自终态两表与实际目录核对，不仅比较长度；pytest数量与结果以未来原始捕获为准。
- **RQ-A-03：现run_a2不准执行**。下一步只追加一份完整run_a3及三份选定A全文/清单：provider/generator未改逻辑与已核身份可复用，测试仅修fixture根，模块物化名依本条统一。运行包装从选定全文取字节，不再运行时解析历史补丁；独立读取验证长度/SHA/AST、排他写与读回。

只修§4所列接缝及本节隔离/清单，不扩成新框架，不重做历史准入模型。该文本准备已明确批准，**不必再申请“是否可以准备run_a3”**。交完整唯一正文与身份后，Codex针对实际A执行许可再裁；未批前不建根、不物化、不执行生成器或pytest。

## 6. W：全文选择仍须保全运行语义，不准七步执行

§305六条旧SOURCES和被否决PATH_PATCHES确实存在。另有以下当前源码问题，不能仅同步pin宣称关闭：

| 项 | 复核事实 | 新全文窄修 |
|---|---|---|
| 二次mkdir | §303 S2于26828新增CANDIDATE.mkdir，而旧materialise末端26125仍有一次；重建stage_w7实际有两处，第二次必FileExistsError | 删新添的早mkdir，保留全部计划/终态校验后的唯一排他创建；create不建candidate的实修保留 |
| 数据库生命周期 | capture在导入API前把DB_PATH指向最终DB；C data_store模块末1102调用init_db，之后新版drive_once发现该DB存在即停；capture两次仍传同一路径。compare亦同；chat24408仍直接调会unlink旧库的fresh_database | 明确导入bootstrap库与每次独立新请求库的完整清单/拥有者，先绑定实际DB_PATH再单次seed；capture两次用不同新库。移除本批所有实际调用链的删DB/WAL/SHM动作，不只改drive_once一处 |
| 虚构模块属性 | compare新来源表26887访问api_server.prompt_engine；C API实际是`from prompt_engine import PromptEngine`（63），无该模块属性 | 显式导入模块或读取已核sys.modules，实际比较具名来源；不改生产API去添假属性 |
| 配置重载 | §304移除继承密钥变量后，仍允许真实config._load_dotenv从C重载；删环境键不等于导入隔离 | 在业务导入前提供受控配置/明确不可重载的合成设置，私有日志与临时目录；不读真实密钥、不改C/.env。新增basetemp/禁字节码方向保留 |
| 捕获事实先后 | _finish增加owner判断是进步，但已发生rc/流身份仍晚于两次流写，写入异常无完整收尾；owner存在也未绑定本批来源 | 与A同样先记事实、后写工件、拥有根才根内收尾；未拥有只会话。不能只修_finish就宣称W6全闭合 |

比较器已有C依赖后备、收尾不再要求未来90总结、包装新stage名/pin、未拥有时会话输出等实修保留；但实际物化尚未选中它们，不能据此宣称W执行已就绪。源件内容正确、源件被选中、实际运行正确须分别核对。

允许按§2追加选定W终态全文及完整stage/run。保留跨树A1方法、模型第二实参、旧KB空与非空正控、实际SSE与存储断言，不通过删断言省掉新库/来源义务。W仍独立于A，不消费或改写未来A的现场作为自己的准备步骤。

## 7. 生效与禁止范围

本条替代前条中已修问题的当前清单，关闭W-03/04方法选择，纠正§306 P1；不追认任何旧候选执行、未授写入或历史操作。G按ADJ-002限定技术PASS及授权消费终结维持；本轮用户再述G不产生第二次G许可，也不扩大为实际pwsh正文/完整过程合规已核。

本次放行仅为**既有partial新增全文/清单/勘误及普通epoch回执、纯内存静态验证**。未批准A/W实际脚本文件、测试根、fixture、数据库、业务导入、生成器、pytest、Git、网络/付费、真实数据、PROD、清理、Kill、提交或推送；不自动arm或恢复goal。失败即停、不就地修复、不重跑的边界维持。

原五件运行文件、旧manifest、C/M业务原件及G证据保持；Codex只向裁定文件、主台账、索引和partial登记入口。DSH后续从epoch序34真实链头续记，说明§306/307及本条Codex追加，记录真实前后身份，不重写旧行、不另起恢复工作流。

真实四书蒸馏、来源补证、受信T/R25用户签署、生成预算、生产许可、S1-B实际软件接入与D1–D7仍开放，**总目标未完成**。本条明确的是可以继续哪些窄文本工作，不能再把这部分准备说成等选版许可；实际A/W执行仍待完整可执行正文的新授权。

### 落盘复核

主台账入口2003行、索引44行、partial入口27398行。主台账原347778B前缀及partial原1870665B前缀与写前身份匹配；索引仅更新当前有效状态及前条说明。原五件、旧manifest、epoch、C四个业务文件共11项长度/SHA均未变。

本次Codex追加后partial：1874696B / 35EFB1DF423D8BFF05DCB88234E22EB70CFFCA6D8187C7F89984DF6D61A1FD4D。此值供下一条真实epoch桥接，不代写DSH回执，不扩大为全工作区零变化证明。
