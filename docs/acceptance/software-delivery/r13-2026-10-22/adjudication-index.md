# 审核与裁定交接入口

> 一页版待裁定索引：[pending-decisions-20261127.md](G:/project/agent/docs/acceptance/software-delivery/r13-2026-10-22/pending-decisions-20261127.md)（Round 285 起；权威仍在 `adjudication-request-20261119-r156.md`）

维护日期：2026-11-04（Asia/Shanghai）。来源：用户明确要求“所有审核或裁定后的结果写入裁定文件，以便 DeepSeek Harness 读取和交接”。本文件是入口与摘要，执行前必须阅读对应裁定全文；不是新增验收通过证明。


## 用户最终验收签收（2026-12-14，e713，先读）

- [玄机子 v1.0（20261212r141）按路线 A 已知限制正式签收](2026-12-14-user-v1-acceptance-signoff.md)：用户 2026-12-14 明示批准按路线 A 已知限制正式签收 `v1.0`（构建身份 `20261212r141`，载荷 `a26d5942…`），同步批准提交并推送 `e713` 签收批至 `origin/lead-w18-20261208`。结论：`ACCEPTED_ROUTE_A`（个人/受控交付周期完成；仍保留 24 条非阻断已知限制、未签名、未做干净 Windows 商业分发验证）。
- [玄机子 v1.1（20261215r142）具名构建授权](2026-12-15-build-authorization-20261215r142.md)（2026-12-15，e716）：用户确认提交 `static/js/api.js` 异步取消修复后启动 v1.1 打包重建 `20261215r142`、暂不放 OFL 字体按系统字体兜底（`R-77` open），并推送 `origin/feat/v1.1-enhancements`；`r141` 已整套保全在 `dist/preserved/r141-20261212/`。

## 用户最新调度裁定（2026-11-05，先读）

- [暂停后续全量重跑，当前自然结束](2026-11-05-user-test-freeze-adjudication.md)：用户已明示；禁止自动启动新一轮。当前已启动运行结束后，先完成具名有界修正与验证，不扩张权限。
- 本次只登记调度通知，不修改源码/测试/用户文档，不刷新有来源错误的readiness，不宣称验收通过。


## 第四组归档复核（2026-11-30，e605）

第四组选择 B，补齐关键引用并形成修订清单。执行方为 Harness，实际暂存提交须用户具名授权；81 个不可读路径保留。入口为 2026-11-30-codex-e605-adjudication.md。

## r131 构建授权（2026-11-28）

r131 工作树候选一次授权已生效，具名文件 authorizations/20261128r131.md，preflight PASS。R-66 采兼容旧名，R-71 用符号及量级。入口为 2026-11-28-codex-r131-build-adjudication.md。

## Round 289 阻塞事项裁定（2026-11-28）

A 按主题拆分准备，Git 执行须用户明示；R-72 选 b 并立即准许定向修复；R-33 三份 JUnit 达标可关。其余决定见 2026-11-28-codex-r289-adjudication.md。

## R-68 查询连接裁定（2026-11-27，e563）

R-68 批准选项 (a) 的修订实现。缺文件时仍须用只读 URI，构建独占写连接，覆盖缓存与构建失败回归。入口为 2026-11-27-codex-e563-adjudication.md。

## 知识库检索复核（2026-11-27，e556）

R-67 选 a，批准三主题接现有检索与离线聊天验证；R-66 选 c 的独立候选方向；R-33 实证不足保留 open，R-60 归实机。入口为 2026-11-27-codex-e556-adjudication.md。

## R-65 快照复核（2026-11-27，e551）

R-65 批准先修 solar_my 来源再定向迁移五例两个太阳时段；北京四例含实值变化。R-33 按目标文件判定，先复核既有运行。入口为 2026-11-27-codex-e551-adjudication.md。

## e541 出生资料裁定（2026-11-26）

R-64 批准创建时必填性别；R-56 部分保存、R-59 地点来源、R-63 降级回执及 R-61/R-62 有界修复获准。R-58 走快照标注，R-60 走普通账号实测。入口为 2026-11-26-codex-e541-adjudication.md。

## 残留结案条件复核（2026-11-25，e521）

e521 字段完整性认可；R-21 与 R-P07-2 维持 open。按独立留出集验证冻结目标，校验器须同时计误拒与漏拒。电池实际 55 项。入口为 2026-11-25-codex-e521-adjudication.md。

## r130 实机验收裁定（2026-11-24，e510/e511）

R-51 候选修复认可；F 暂缓，r130 指定用于普通用户 R-49/M2 实测。两次 error 5 分工况保留。整体 NOT_ACCEPTED。入口为 2026-11-24-codex-e510-e511-adjudication.md。

## e506 修复与候选裁定（2026-11-23）

R-50 选 b，R-49 选 a，R-28 选 a，R-48 选 b。批准具名隔离候选 r129 一次，前提与失败即停见 2026-11-23-codex-e506-adjudication.md。正式发布暂缓，整体 NOT_ACCEPTED。

## 快速门禁与 R-45（2026-11-21，e488）

e488 映射修正认可；R-45 歌诀 80% 作固定查询回归，病药 95% 作标签统计。补收集异常拒绝。整体 NOT_ACCEPTED。入口为 2026-11-21-codex-e488-adjudication.md。

## P10 备份恢复复核（2026-11-21，e476）

e476 部分认可。独立 14 passed，12 份产物身份吻合。同秒两次恢复覆盖首份回退库已复现。准许定向修复与验证。整体 NOT_ACCEPTED。入口为 2026-11-21-codex-e476-adjudication.md。

## 桌面入口复核（2026-11-20，e470）

e470 定向复核：18 份身份吻合，隔离服务后 19 passed。写死默认端口的副本仍 6 passed；引用门把文档字符串与近名文件算入。授权定向修正与反例复验。整体 NOT_ACCEPTED。入口为 2026-11-20-codex-e470-adjudication.md。

## 最新验证与阶段矩阵复核（2026-11-20，e466）

- 裁定入口为 `2026-11-20-codex-e466-adjudication.md`（本目录）。认可 23.72 s 勘误、清单四项修正及删七模块拒绝。独立 52 passed、27 份证据一致。闭包仍受无关关键字放行，阶段门仍放行 P13、未绑阶段证据、非法 phase；准许定向修补。G(d) 三条读回及测试准备用 charts/save 有实际 trace；主表 gap 58 正确，明细与依据仍要同步。剩余授权、基线与发布沿既有裁定。整体 NOT_ACCEPTED。

## 最新验证脚本清单与闭包复核（2026-11-20，e465）

- 裁定入口为 `2026-11-20-codex-e465-adjudication.md`（本目录）。原始 E2E 7 errors 为 Windows 临时目录权限，改目录后归档 7 passed / 23.72 s。承认现场 17 脚本与 10 项聚焦测试，22 份引用一致。清单门四个放行反例，闭包门删七个 KB 模块仍报 PASS，批准定向加固。G 选 d，只纳入档案详情与两个命盘版本读回接口。R-36 区分发布/候选清单错配与源码新鲜度，不授权重建或切换。全量暂停及 e323 保持，整体 NOT_ACCEPTED。

## 最新状态收据与待裁事项复核（2026-11-19，e456）

- 裁定入口为 `2026-11-19-codex-e456-adjudication.md`（本目录）。156 份现场收据、12 passed、15 份引用一致。现门接受错误历史例外、配对快照漂移、原像不符和无效后继，且隔离 root 串用台账，批准定向加固。R-34 第1项已有、第10项部分。批准 R-31 最小修复、R-33 隔离验证及 F 的离线流式核验。提交推送、付费、跟踪数据正式变更、签名与发布继续按原边界，R-32 待断言复核，e323 仍为冻结基线。整体 NOT_ACCEPTED。

## 最新交付要求对表复核（2026-11-19，e443）

- 裁定入口为 `2026-11-19-codex-e443-adjudication.md`（本目录）。认可现场 11 项逐条一致，独立 12 passed、十份引用身份一致。复现跨章节取值、双方 12 项、重复声明、错误表头、空段五组误绿，批准最小离线修正。第 5/6 项改部分，第 11 项维持缺失，派生预期为 4/6/1。历史账本为 112 次 / 6.4916082 USD，当前质量和产品路径仍需验收。签名、干净机、发布范围沿用既有裁定，整体 NOT_ACCEPTED。

## 最新完成矩阵复核（2026-11-18，e438）

- 裁定入口为 `2026-11-18-codex-e438-adjudication.md`（本目录）。认可 F1–F11 矩阵已交付，功能状态仍按断言。独立 19 passed、十五份引用身份一致。结构门有目录、路径越界、裸未知编号、状态前缀四组放行反例。F5 锚定缺口保留并批准定向离线修复，F7 已有 PDF 正文比对，F4/F11 暂列部分。发布、签名及干净机沿用 e434，整体 NOT_ACCEPTED。

## 最新候选安装复核（2026-11-18，e434）

- 裁定入口为 `2026-11-18-codex-e434-adjudication.md`（本目录）。认可 noreg 显式目录安装及已装主程序身份。日志两次尝试创建开始菜单条目，均因错误 5 被拒。运行脚本进程树清理、已过期 cookie 的重启判据、同源成功状态和会话值输出需定向修正。签名等待发布主体指定证书。批准可还原干净 Windows 内一次标准版实测。现行发布身份切换暂缓，整体 NOT_ACCEPTED。

## 最新打包准备复核（2026-11-18，e429；全量暂停仍有效）

- 裁定入口：`2026-11-18-codex-e429-adjudication.md`（本目录）。独立28 passed；认可加knowledge-base路径、移除重试/宽清理及变体隔离。剩两组：静态门eval会执行写入且忽略spec真实root；第二变体manifest已存在仍先调用第一变体mock编译器。允许最小离线修正，不新增构建许可。现场build/r128已存在、两exe均263230562B/387544ca…，与未提交汇报不同；先查执行记录与额度，未知则EXECUTION_STATE_UNVERIFIED，不重试不删除workpath。来源门13项FAIL，不补签新产物或两个脚本；NOT_ACCEPTED。完整边界以裁定全文为准。

## 最新构建失败裁定（2026-11-17，Round 135；全量暂停仍有效）

- 裁定入口：`2026-11-17-codex-r135-build-failure-adjudication.md`（本目录）。r127已消费，COLLECT失败；选择B另给一次20261117r128，保持现有输出形态，限具名路径使用-y，不选C。开工前须补失败台账、核清七项hiddenimports、修正安装器三次重试及全目录tmp清理，完整保全顶层失败exe与旧件，来源登记恢复一致。仅候选载荷及双安装器，失败即停；无正式发布/真实用户安装/全量/付费/Git权限。审核未重构建或清理；来源门曾55项FAIL，不能代签。具体边界与命令以裁定全文为准，NOT_ACCEPTED。

## 最新覆盖门与执行边界裁定（2026-11-17，e423；全量暂停仍有效）

- 裁定入口：`2026-11-17-codex-e423-adjudication.md`（本目录）。e423 十份引用身份一致、独立测试11 passed；现场标题误匹配把18条历史缺口算入正文，另有非法缺口、坏索引行、重复章节放行，覆盖门待最小修正。R-30 选 DECLARED_GAP，保留历史 FAIL，不批准迁移/切换；R-28 选 BAZI_MCP_HOST 默认127.0.0.1，允许最小源码/文档/定向测试；有前提批准一次 `20261117r127` 候选载荷及双安装器构建，完整旧件保全、首构建消费、失败即停，不准正式发布/真实用户安装/全量/付费/Git。源检查存在并发登记状态漂移，本轮不替他人改签。详见裁定全文，不得只据摘要执行。NOT_ACCEPTED。

## 最新重建准备度复核（2026-11-17，e418；全量暂停仍有效）

- [现场准备事实认可，拒绝门与开工边界待修](2026-11-17-codex-e418-adjudication.md)：七份引用一致、原门PASS、单文件9 passed、四门PASS；缺桌面入口、help非零仍有关键词、锚点读错root均不报错，line0与全短引文也被放行。允许最小输入/退出码/root/锚点义务修复及定向测试；作业书须区分构建/候选/发布，C8需最终载荷对应运行验证，循环FAIL即停须检查每项退出码。迁移/切换/构建安装均未执行授权，R-30与NOT_ACCEPTED保持。

## 最新文档产物身份复核（2026-11-17，e414；全量暂停仍有效）

- [五行一致认可，覆盖与路径拒绝门待修](2026-11-17-codex-e414-adjudication.md)：五份引用匹配，现场5行及单文件9 passed、四门PASS；畸形哈希/当前行节选仍被历史好行掩盖，显式缺失路径可被其他目录同名文件替代后PASS。仅补候选行失败传播、manifest推导的当前必需覆盖、历史节选分列、显式路径不兜底及裸名歧义拒绝。不迁移/切换或重建，e415待自身复核，r126/e323与NOT_ACCEPTED保持。

## Round 124 实施进展：修订链连续性检查与历史态可恢复性（2026-11-17，e417）

- 新增只读门 `scripts/check_revision_chains.py`（+ `--report-only` / `--json-out`）与 10 条反例测试。
- 现场：10 条链 / 41 条边，**2 条不连续** —— `README.md`（链头 `53ee763a`、`f8ece235`，重复边 5）、
  `docs/user/known-limitations.md`（链头 `53ee763a`、`f50761bd`）；6 条记录缺 `prev`/`cur`，1 条无 `path`。
- 历史态字节核查：README 仅 1 个提交、known-limitations 0 个提交；9,521 个归档文件中 1 个命中 →
  **20 / 22 个记录状态不可恢复**，断链无法用现有字节补齐。
- 新增残留 **R-30**（open，owner P12）。不改历史记录、不迁移、不切换门；r126 与 e323 未动。

## Round 125 实施进展：R-27 重建准备度检查与作业书锚点机械化（2026-11-17，e418）

- 新增只读 `scripts/check_rebuild_readiness.py` + 9 条测试；现场 PASS（pyinstaller 6.22.3、iscc 在 PATH、
  锚点 3/3、产物 3 件）。
- 修正作业书一处不可核的锚点：`status.md`「约 3265 行」→ `docs/acceptance/software-delivery/r13-2026-10-22/status.md:3265`。
- 自查纠正：`app.spec` 入口是 `desktop_app.py`（`desktop_app.py:50` 静态导入 api_server），不是 `api_server.py`。
- 未执行重建、未触发安装、未改产品代码；r126 与 e323 未动。

## Round 126 实施进展：按 e418 裁定收紧准备度拒绝门（2026-11-17，e419）

- 五个放行缺口逐条堵上：`desktop_app.py` 列为必需输入；`--help` 必须 exit 0 且 `--variant` 具名 choices 齐全；
  `--root` 贯穿源码/产物/作业书/锚点（绝对路径与 `..` 拒绝）；行号必须 `1..len(lines)`；短引文判「证据不足」。
- 义务可见化：作业书 `<!-- machine-anchors: … -->` 声明 ↔ 表格双向一致；无行号人工项列 `manual_items`，不计已核。
- 作业书：完整 onedir 备份 + 新身份须具名授权；新增「构建 / 候选验证 / 正式发布」三段分离；§8 门禁循环
  逐项查退出码、失败即停并留现场；新增 §10 C8 运行时义务（六个静态标记不够）。
- 验证：单文件 **21 passed**、`ruff` 过、真仓库 `RESULT: PASS (0 issue(s))`；未构建、未运行门禁循环、未改产品。
- r126 / e323 / R-27 / C8 / R-28 / R-30 不变；整体仍 **NOT_ACCEPTED**。

## Round 127 实施进展：运行台账当前口径改为机器派生指针（2026-11-17，e420）

- 缺陷：`status.md` 的「当前口径」块停在 e403 时的数值（397 / 55·19 / 397·e402 / 十门 / claims 38 / 引用 100），
  十三轮无人发现，因为没有任何门读这一段。
- 处置：该段改为指针——现状数字只存在于 `final-acceptance-readiness.md` 的机器状态块，由
  `check_doc_state_claims.py` 重算；同时补第 62–64 批（e405–e419 共 15 条未落账）。
- 机械化：新 `check_status_block()` 要求该小节唯一存在且不含手写现状数字（粗体数字/水位线/门禁通过数/claims），
  默认路径改为调用时解析（同 e418 的 root 缺陷教训）。
- 验证：`tests/test_doc_state_claims.py` 61 passed；真仓库现场 PASS，写回 `**397**` 即 FAIL。
- 不改变 r126/e323、C8、R-27、R-30 与整体 NOT_ACCEPTED。

## 最新证据合同裁定（2026-11-16，e405；全量暂停仍有效）

- [采用不可变快照与当前清单双层模型](2026-11-16-codex-e405-adjudication.md)：七份引用一致，env 38/38与单文件10 passed，四门PASS；空根目录env 0/0仍PASS的来源缺口需修。批准v2合同、检查器/归档器候选、离线测试及具名400条输入dry-run，不在本轮迁移或切换默认门。旧快照校验实际归档字节，当前清单继续拒绝未知变化；缺旧字节标未恢复，脚本更新不能自动继承旧PASS。r126/e323/水位线不动，NOT_ACCEPTED。

## 最新补记复核（2026-11-16，e403；全量暂停仍有效）

- 裁定文件：`2026-11-16-codex-e403-adjudication.md`。覆盖第51–60批及e369–e402全部34个编号认可；截至e402的397条历史快照保留。本轮仅加历史自测来源限定、更正e376用时/e396计数，e391原报11项与5+4+3合计12项标自洽待核，不改原结果。当前README五条SHA引用不符致ledger/state FAIL，用户文档与QG数字门PASS；不代签README，不刷新readiness，不将补记当产品或扫描通过，NOT_ACCEPTED。

## 最新历史扫描复核（2026-11-09，e397；全量暂停仍有效）

- [限定范围未检出认可，扫描门仍需修复](2026-11-09-codex-e397-adjudication.md)：7份引用取样一致；只读复算7207候选/7057文本/0当前模式命中。全部可达blob实际7243（36超限），HEAD590与all932不同，当前refs/stash被all覆盖。合成反例确认两条scanner回显凭据、JSON形式漏检、history批量缺项仍exit0。仅授权最小报告脱敏/同名规则覆盖/完整性门及定向测试，不扩为熵检测或项目Git写入；C6不能因0命中自动认定完整通过，C8另项，NOT_ACCEPTED。

## 最新鉴权交接复核（2026-11-09，e375；全量暂停仍有效）

- [REST措辞认可，R-27代码候选不受旧打包额度阻塞](2026-11-09-codex-e375-adjudication.md)：四份引用一致、四门PASS；未重跑63项。沿e371已定的同源登录/服务端会话方案，不是注入长期key，不重新等待鉴权三选。直接同步R-27残留与备忘录§5.5，保持open和其他条目不变；R-28/保存期一致性仍分项待审。代码候选/定向零费用测试已允许，构建/安装另行安排，r126/e323保持，NOT_ACCEPTED。

## 最新鉴权裁定（2026-11-09，e371 / R-27；全量暂停仍有效）

- [支持桌面鉴权，以服务端会话替代长期密钥注入](2026-11-09-codex-e371-adjudication.md)：八份引用取样一致，隔离鉴权分支11项符合预期；未做真实桌面重验。R-27成立并保持open；选择支持桌面/同源网页认证，允许最小登录换HttpOnly会话的本地修复候选及定向零费用测试，REST Bearer兼容。禁长期key进静态产物、URL、命令行或localStorage，禁loopback免鉴权；不缩减API-only。MCP另项，不从REST推定受保护；原归档探针不可直接复跑。无自动重建/安装/全量/付费许可，r126仍旧载荷，NOT_ACCEPTED。

## 最新勘误复核（2026-11-07，e360；调度冻结继续有效）

- [三链勘误认可，现行语义尚未闭环](2026-11-07-codex-e360-adjudication.md)：7份引用与22条活文档修订当前身份一致，三门PASS；未重跑68项/P8/全量。Q7与Round65仍含未经认可的历史方向，e359节及补充件仍称冻结后人工增补；T7既有v2准备路径也不能重新写成全部待选。只追加这三组口径更正，不改数据或测试；e358待审，r126/e323保持，NOT_ACCEPTED。

## 最新归因复核（2026-11-07，e357；调度冻结继续有效）

- [四败复现认可，撤回 KB 单一根因](2026-11-07-codex-e357-adjudication.md)：4份引用身份一致、归档四失败与e323一致；独立函数复算为6条KB查询变化、19项dayun变化，分别双跑字节一致。probe禁止SQLite仍相同；reconciler仅生产库raw_bytes失败，subtype_split为ok。三哈希不能单独证明冻结后改库，e99/e109/e110与r193已有分项归因。仅追加勘误并同步既有T7候选说明；不改KB/冻结件/测试期望，不新增全量或再冻结许可。e358未自动获审，NOT_ACCEPTED。

## 最新清单定向复核（2026-11-07，e349；调度冻结继续有效）

- [逐行清单快照一致，上游失败须阻断结论](2026-11-07-codex-e349-adjudication.md)：7份引用身份一致；真实200行逐行复算与归档一致，独立32项通过。合成underfilled包上游已报problems，清单仍PREPARED/exit0；非法四柱也通过局部检查。仅补消费者全局失败传播、最小盘面格式及状态分列，不返工已认可地点/计数规则，不重出200盘。标注进度、资格待核、不可正式分发不是晋级阶梯。CONSUMER_GATE_NOT_READY / HOLDOUT_ELIGIBILITY_PENDING / NOT_ACCEPTED。

## 最新台账定向复核（2026-11-06，e341；调度冻结继续有效）

- [结构守卫认可，水位线写路径待修](2026-11-06-codex-e341-adjudication.md)：8份引用身份一致，独立14项通过。普通只读的回退检测及合法后缀/编号缺口认可；--set-watermark可在同条目数时降低max_id后PASS，坏台账返回FAIL前亦可能已推进水位线。坏水位线有误绿/崩溃反例。WATERMARK_WRITE_NOT_READY，暂停现场写选项，仅修双维单调/严格解析/先验后写与具名收据。现场337/e342未改，先前三门PASS不是写路径通过；最终登记又发现Q2脚本未登记漂移，当前来源门FAIL见裁定§4。Q2最新技术裁定仍另看e339，e340材料不因本轮自动获审。NOT_ACCEPTED。

## 最新定向复核（2026-11-06，e339；调度冻结继续有效）

- [地点/计数通过，审计拒绝门待收口](2026-11-06-codex-e339-adjudication.md)：19份引用身份一致；当前200盘/旧包保全/7例四柱及1例日主差异核对通过。§3A/§3B在本批范围REVIEW_PASSED，不返工。§3C复现空manifest、坏出生、错误冻结SHA、重复非法key误绿和错误JSON行结构崩溃；仅补审计输入绑定、具名对照义务集及统计标签。独立48项通过；原scorer/pytest元数据错引须追加勘误。不重出当前包、不重建或安装、不自动全量。HOLDOUT_ELIGIBILITY_PENDING / NOT_ACCEPTED。

## 最新定向复核（2026-11-06，e337/e338；调度冻结继续有效）

- [认可局部去重修复，正式盲标仍待准入](2026-11-06-codex-e337-e338-adjudication.md)：当前200行、200不同四柱、盲态列/文件绑定核对通过；9附件一致；独立6项测试通过。对17个datasets文件直接复算两种身份口径均零重叠，但原提交审计缺源输出null，不能称原审计测得0。跨地点ID冲突、失败项仍入charts_unique两组反例已复现；只允许既有范围的离线合同修正。候选数不等于合格holdout，包不能直接作为正式盲标分发。e337现行run_aa快照措辞仍须更正；T8额度已消费，不自动全量/构建/安装。HOLDOUT_ELIGIBILITY_PENDING / NOT_ACCEPTED。

## 最新定向复核（2026-11-05，e330/e331；调度冻结继续有效）

- [r126 身份/新鲜度通过，安装执行链待核](2026-11-05-codex-e330-e331-adjudication.md)：三份产物及14份引用身份匹配，发布门独立 ALL PASS，R-16 在当前快照关闭。11/11 与8/8为具名历史运行记录。原始日志显示默认路径失败后有后续目录/变体调用，不能认可整体“未重试”声明；仅补已有材料的离线逐次执行表，不重跑安装或构建。R-P11-6 根因未定；本次T8额度已消费，整体NOT_ACCEPTED。T4/T7/T10按全文边界处理。

## 最新定向复核（2026-11-05，e328；调度冻结继续有效）

- [e328 有界交接复核与 T8/Q2 口径澄清](2026-11-05-codex-e328-adjudication.md)：六附件及四源码身份相符；run_aa 仅历史结果，不证明当前全量；不得以日志清单单独证明没有新运行。T8 按 e320 已具名统一更新范围核对前提，不推定无限重建；Q2 统计阈值不替代准入/盲标/覆盖率。无新代码待办，不自动启动全量；发布新鲜度缺口保留，NOT_ACCEPTED。

## Round 42 实施进展：T8 统一更新（2026-11-05，e330）

- 依据 e328 裁定 §4 的具名范围（e320 §3 允许 + 调度裁定 §4 保留），**不重复申请同范围批准**，执行一次候选构建。
- 结果：载荷 `491734fa…`（62,011,457 B）、default `47b9dd0f…`、noreg `e8097716…`；`verify_release_manifest.py` **ALL PASS 0 warning**；冻结电池 **11/11**；noreg 显式目录安装→校验→卸载 PASS。
- 未通过：默认目录安装两变体均 `错误 5` → exit 4 回滚 → 新残留 **R-P11-6**（env）；根因未定，仅有本会话 Low 完整性级别线索。
- 全部原始日志在 [evidence/e330-raw/](evidence/e330-raw/)，条目 [e330](evidence/e330-t8-r126-candidate-rebuild.json)；整体仍 NOT_ACCEPTED（未跑全量、未做真人试用、未清理、未提交）。
- **e331**：r126 载荷的打包 exe 浏览器级冒烟 **8/8 PASS**（真实 Chromium，exe SHA 与载荷逐字相同，零控制台错误/零失败请求）→ e330 里「r126 未复跑浏览器冒烟」的 not_proved 关闭；仍未覆盖默认目录安装（R-P11-6）、签名、命盘准确率与真人试用。

## Round 67 实施进展：e357 勘误（三条失败链）与 T7 引用同步（2026-11-07，e360）

- 新增 `2026-11-07-e357-errata-three-failure-chains.md`：撤回单一根因、`subtype_split.json` 误报、「从未核证」与「三哈希⇒冻结后改库」四点；保留四败复现与字节身份不符。
- `proposals/t7-v2-decision-packet.json` 追加 `corrections`、`.md` 加勘误注：不称「一概作废 F 矩阵与全部 P8 证据」；引擎侧单独更新不会使四败全绿。
- `proposals/t7-v2-kb-tag-drift-addendum.md` 加 §0 勘误并标注被撤回的原句。
- e357/e359 条目挂 `errata` 指针（原 summary 保全不覆写）；未重跑 P8/全量、未改 KB 与测试期望。

## Round 83 实施进展：MCP 默认监听 0.0.0.0（2026-11-09，e377）

- `mcp_server.py:409` 固定 `0.0.0.0`；`netstat` 与局域网地址建连均实证成功 → R-28 从「若暴露则无鉴权」升级为「默认即暴露且无鉴权」。
- 更正 `known-limitations.md` §4.2 规避段；未改产品代码。

## Round 82 实施进展：e373–e375 后聚焦回归（2026-11-09，e376）

- 10 个测试文件 **153 passed / 5.81s**；6 个改动脚本 ruff 全过；不含全量（冻结裁定）。

## Round 81 实施进展：README/.env.example 鉴权口径（2026-11-09，e375）

- README 与 `.env.example` 把 `BAZI_API_KEY` 描述成「服务鉴权」，是 R-27/R-28 误解的来源；改为「REST API 专用 + 不保护 MCP + 设置后桌面端 401」。

## Round 80 实施进展：待裁备忘录补鉴权节（2026-11-09，e374）

- 待裁备忘录补 **§5.5**（R-27/R-28 + `/api/charts/save` 一致性观察），§0 加指针；原因：备忘录写于 e365，早于两条鉴权证据，缺节会让读者以为鉴权无问题。

## Round 92 实施进展：现行文档路径引用门（2026-11-09，e386）

- 新增 `scripts/check_doc_citations.py`：4 份现行文档里点名的代码/文档路径必须存在（缩写/通配跳过）。
- 现场 **81 个引用 0 缺失**，`7 passed`；防的是「文件改名、文档继续指旧路径」这类漂移。

## Round 91 实施进展：S 映射引用门 + 失效测试名更正（2026-11-09，e385）

- 新增 `scripts/check_stability_map.py`：C 行引用必须真实（文件/行号/节点）、S 汇总与明细计数一致、P/G 必须写缺口。
- 首跑抓到 **5 个不存在的测试名**（e279 改名前的旧名仍在映射里），已更正并加勘误；`11 passed`，门禁 PASS。

## Round 90 实施进展：文档重复段修复 + 契约扩到 38 条（2026-11-09，e384）

- `known-limitations.md` 的 R-27 修复状态段被写了两次且都错放在 §4.2；已删重复并移入 §4.1，规避段限定为「已发布的 r126 载荷」。
- 契约门 34→**38** 条（会话修复状态、MCP 默认监听、README 登录限流、装卸驱动开关），现场 `claims_checked=38` PASS；runbook §9 同步。

## Round 89 实施进展：分母完整性审计（2026-11-09，e383）

- 只读 git 核对：tests/ 零删除、13 个测试文件有改动；P8 测试改为按冻结 commit 绑定（+11/−3，收紧而非放宽）。
- skip/deselect/xfail 全部可归因（4 处条件 skip、e2e 恰 7 个、xfail 2 个含 1 strict），两文件单跑 90 passed / 1 xfailed。

## Round 88 实施进展：鉴权复验入口与 API 回归（2026-11-09，e382）

- runbook §13 固化五步复验（探针脚本归档在 evidence 的 raw 目录），评审可照单复跑。
- 有界回归 5 个测试文件 **87 passed / 2 skipped**。

## Round 87 实施进展：会话不跨重启、桌面页同源（2026-11-09，e381）

- 两进程实测：A 发的会话 cookie 在 B 上必须 401，B 内重新登录 200 → 「重启不续」成立（会话表为进程内存）。
- `desktop_app.py` 打开的页面 URL 与请求 Host 同源（`http://127.0.0.1:<port>`），无需改桌面端。

## Round 86 实施进展：登录接口暴力猜解预算（2026-11-09，e380）

- `/api/auth/login` 从 `default:120,60` 收窄到 **10 次/60 秒**；限流先于鉴权，窗口内正确 key 也 429。
- 真实进程实测：第 11 次错误登录 429；`tests/test_auth_session_flow.py` 25 passed。

## Round 85 实施进展：流式/下载入口鉴权覆盖（2026-11-09，e379）

- 6 个端点（chat/stream、analyze/pdf、admin/backup/download、charts export、jobs download、admin/restore）：无凭据 401，会话 + 同源 Origin 进入业务层。
- `tests/test_auth_session_flow.py` 11 → **23 passed**（新增参数化覆盖）。未发布，R-27 仍 open。

## Round 84 实施进展：R-27 会话鉴权代码候选（2026-11-09，e378）

- 按 e371 裁定实现：`/api/auth/login`（key → 8h HttpOnly 会话）、`/api/auth/logout`、`/api/auth/status`；中间件 Bearer 之外接受会话 cookie，cookie 认证的写操作强制同源（Origin netloc == Host）。
- 前端 `static/js/auth.js`：401 弹登录框并重放一次；不落 localStorage、不进 URL/命令行。
- 证据：单测 11 passed、真实 HTTP 12 项 OK、真实 Chromium 主流程 OK、鉴权关闭流程 OK。**r126 未包含该修复**，R-27 仍 open（待具名发布更新）。

## Round 109 实施进展：逐轮台账补记第 51–60 批（2026-11-09，e403）

- `status.md` 追加第 51–60 批十节，覆盖 e369–e402 的 34 个条目；末尾「当前口径」刷新到 entries 397 / residues 55·19 / 水位线 397/e402 / 十门。

## Round 108 实施进展：供应商前缀密钥模式（2026-11-09，e402）

- 两扫描器补 AWS/GitHub/Slack/Google 四类前缀模式（历史面用 bytes 模式）；三面复扫 0 命中。
- `tests/test_secret_leaks.py` 9 passed、`tests/test_secret_history.py` 12 passed（合计 21）。

## Round 107 实施进展：泄漏扫描覆盖打包载荷（2026-11-09，e401）

- `check_secret_leaks.py --payload` 按字节扫 `dist/XuanJiZi`：658 文件 / 172,019,020 B / 0 命中。
- 命中报告改为脱敏（不回声原文）；`BAZI_API_KEY` 模式补 JSON 形态；`tests/test_secret_leaks.py` 8 passed。

## Round 106 实施进展：历史扫描覆盖未可达对象（2026-11-09，e400）

- `check_secret_history.py --unreachable`：只读 `git fsck --unreachable --no-reflogs` 枚举未可达 blob 并扫描；现场 9,169 个未可达 blob、合并 16,323 候选 / 15,915 文本 / 0 泄漏。
- 9 处首跑命中全是测试占位符 → 白名单化并写明取舍；`tests/test_secret_history.py` 11 passed。

## Round 111 实施进展：README 修订补登与 e391 计数审计（2026-11-16，e404）

- README 五条陈旧 SHA 引用按「具名修订」补登（4,045 B / `eae79d79…` → 4,098 B / `efe13fe0…`），旧哈希保留在 previous 字段；五个持有者是 e78/e150/e375/e378/e380。
- e391 计数待核闭合：清单表 11 行 = 已有 4 / 部分 4 / 缺失 3 自洽，矛盾仅在 e391 `status_counts.present=5`；按裁定不改 e391 与清单产物。
- `BAZI_SESSION_TTL` 补进 `.env.example`，契约门 38→39 claims；ledger/user_docs/doc_state 三门 PASS。
- 未改任何原证据结论；C8 未满足、R-27/R-28 open、整体 NOT_ACCEPTED 不变。

## Round 106–110 实施进展（补记）：扫描器扩面与台账补记（2026-11-09，e400–e403）

- **e400**：历史扫描覆盖未可达对象（`git fsck --unreachable --no-reflogs`，只读）→ 9,169 个 dangling blob、合并 16,323 候选 / 15,915 文本 / 0 泄漏；9 处首轮命中均为测试占位符，白名单化并写明取舍。
- **e401**：泄漏扫描覆盖打包载荷（`dist/XuanJiZi` 658 文件 / 172,019,020 B 按字节），0 命中；顺带修「报告回声原文」「JSON 形态漏检」两处同类缺陷。
- **e402**：两扫描器补 AWS/GitHub/Slack/Google 四类供应商前缀；三面复扫全 0；历史面必须用 bytes 模式。
- **e403**：补记 `status.md` 第 51–60 批（e369–e402 共 34 条此前未落账），并重写「当前口径」块；2026-11-16 裁定认可覆盖与可追溯性，同时更正 e376 用时（6.38s）、e396 扫描数（4,761），并将 e391 计数矛盾标为待核（本轮 e404 闭合）。
- 上述各条均为实施方记录与自测，不因收录进索引而成为独立审核结论。

## Round 105 实施进展：历史扫描勘误与三处修复（2026-11-09，e399）

- 按 e397 裁定：命中报告脱敏、JSON 形态可命中、批读取完整性校验（缺对象/计数不符/候选为 0 → FAIL）。
- 计数口径更正：13,229 对象 / 7,243 blob / 36 超限 / 7,207 候选 / 7,057 文本扫描；590 为 HEAD 提交数。
- 测试 5→9 passed；C8 不变，R-27 仍 open。

## Round 104 实施进展：TLS 下的 Secure cookie（2026-11-09，e398）

- 缺陷：cookie 无 `Secure`，HTTPS 部署下明文请求仍会携带会话。
- 修法：按 `scheme` / `X-Forwarded-Proto` 判定，`set_cookie(secure=…)`；HTTP 不加（本地桌面端要能用）。
- 验证：TestClient 三情形 + 真实 TLS 服务实测；auth 29 passed。矩阵 #9 转「源码级满足」，C8 未变。

## Round 103 实施进展：历史 blob 秘密扫描（2026-11-09，e397）

- `scripts/check_secret_history.py`：`rev-list --objects --all` + `cat-file --batch`，每个唯一 blob 读一次，>2 MiB / 二进制跳过。
- 现场：历史 7,207 blob / 扫描 7,057 文本 blob / 0 泄漏 / 6.5 s；测试 5 passed。补上 e396 的「历史未扫」。

## Round 102 实施进展：仓库范围秘密泄漏扫描（2026-11-09，e396）

- 新增 `scripts/check_secret_leaks.py`：受跟踪文件 + `.tmp/*.log` + `evidence/**/*.{log,json}`，五类模式，白名单只含占位符。
- 现场 4,761 文件 / 0 泄漏 / 6 占位符排除；测试 5 passed。R-27 C6 的仓库范围部分补齐，C8 仍未满足。

## Round 101 实施进展：R-27 逐条合规对表（2026-11-09，e395）

- `r27-auth-compliance-matrix.md`：e371 裁定 13 条方向要求 + 8 条覆盖清单 + 3 条文档要求逐条对表 → 10 满足 / 3 部分 / **C8 未满足（r126 不含修复）**。
- 补 `.bazi_api_key` 来源测试（`_load_auth_key` 加可选路径参数）：auth 测试 27→28 passed，与 `test_api.py` 合并 70 passed。
- 矩阵纳入 citation 门（6 份文档 / 96 引用 / 0 缺失）。

## Round 100 实施进展：会话表上限与清理测试（2026-11-09，e394）

- `_SESSIONS_MAX=512` 驱逐与 `_prune_sessions()` 此前无测试；补两条（上限压到 3 验证驱逐最早到期者、过期 token 被清理）。
- `tests/test_auth_session_flow.py` 25→27 passed；未改产品代码。

## Round 99 实施进展：关闭指针覆盖审计（2026-11-09，e393）

- 10 个已关闭条目 10/10 指针可解析；`e38b` 确认在台账；`R-02` 的三条路径引用均存在（附早期编号说明）。
- `check_residues.py` 新增「路径型 resolved_by 必须存在」，14 条路径引用 0 缺失；测试 11→13 passed。

## Round 98 实施进展：R-29 撤回（2026-11-09，e392）

- 上一轮 10 条「关闭无据」是**检查器只认 evidence 字段**导致的误判：这 10 条都带 `resolved_by`（e30/e31/e32/e38/e39/e52/e54/e55/e90/e218）。
- 修正 `check_residues.py`（三处任一非空即为有指针），新增 2 条反例测试 → 11 passed；R-29 标 resolved；现场 0 warning。
- 对 8 条追加现行树复核 progress（五文件 32 passed），不替代原始证据。

## Round 97 实施进展：goal §11 交付包清单（2026-11-09，e391）

- 新增 `delivery-package-checklist.md`：11 项提交物 + 5 条判据逐条对到产物，「缺失」三项（专业评审材料、真实模型调用与费用、独立审核与用户接受）明确标出。
- 清单纳入 `check_doc_citations.py`（文档 4→5 份，93 引用 0 缺失）；`tests/test_doc_citations.py` 7 passed。

## Round 96 实施进展：QG Q2–Q5 数字绑定（2026-11-09，e390）

- `check_quality_gates_numbers.py` 新增 `check_q_rows()`：Q2←e310 盘点、Q3←`e354.result.levels`、Q4←`e355.result.reproduced_values`、Q5←映射表明细行数；现场 PASS，注入漂移逐项被抓。
- `tests/test_quality_gates_numbers.py` 5→12 passed。

## Round 95 实施进展：残留登记表机械门（2026-11-09，e389）

- `scripts/check_residues.py` 首跑抓出：6 个字母后缀伪证据 id（已归并 e85/e83）、2 处 progress 字符串（已规范为数组）、10 个已关闭条目无任何证据指针（登记 **R-29**，open）。
- 计数 55 条 / open 20；测试 10 条。

## Round 94 实施进展：P00–P12 完成矩阵机械门（2026-11-09，e388）

- `scripts/check_task_matrix.py`：13 行齐备、状态词表、非 implemented 必须写 notes、implemented 必须有 `eNNN`、219 项证据引用全部可解析。
- 现场 PASS；测试 8 条。

## Round 93 实施进展：工作树身份快照（2026-11-09，e387）

- `scripts/snapshot_identity.py`：5822 文件逐文件 sha256，`tree_sha256=3e76a3fc14495f98…`，`--check` 逐文件比对；补 goal §11「源码/工作树/依赖/知识身份清单」缺口。
- 覆盖：被跟踪 5,118 + 源码类未跟踪 704；`docs/` 证据与运行产物按顶层目录计数排除。

## Round 79 实施进展：载荷目录逐文件清单门（2026-11-09，e373）

- `verify_release_manifest.py` 新增 payload 清单：`bundle.inventory` 必须存在，`dist/XuanJiZi`（658 文件）与 `dist/payload-inventory.json` 逐文件绑定（数量 + 规范化摘要），差异输出清单外/缺失文件名。
- 现场 ALL PASS；`tests/test_payload_inventory.py` 8 条。

## Round 78 实施进展：服务鉴权不覆盖 MCP（2026-11-09，e372，新残留 R-28）

- 裸 socket 实测：设 `BAZI_API_KEY` 后 `GET /sse` 仍 200 + `text/event-stream` 并下发 session 端点，无 token 校验。
- `known-limitations.md` §4.2 补边界与规避，§4.1 注明 key 只覆盖 REST；residue 新增 R-28（defect，open）。

## Round 77 实施进展：启用鉴权后桌面端不可用（2026-11-07，e371，新残留 R-27）

- 真实服务实测：设 `BAZI_API_KEY` 后 `/api/*` 无 Bearer 全 401，公开路径仍 200；`static/app.js` 与 `desktop_app.py` 均无 Authorization 代码。
- `known-limitations.md` 新增 §4.1 边界与规避；residue 新增 R-27（open，待裁：补 UI 注入 还是 定为 API-only）。

## Round 76 实施进展：README 纳入文档契约门（2026-11-07，e370）

- 核对 README 的端口表、MCP 启动命令、Docker 命令、`BAZI_API_KEY` 与代码一致（无需改 README）。
- 新增 3 条 claim（api 端口 / MCP transport / compose 文件存在），claims 31→34，把门面文档也纳入机械门禁。

## Round 75 实施进展：P11 安装记录改为 r126 口径并纳入契约门（2026-11-07，e369）

- `docs/user/p11-packaging-checklist.md` 从 2026-10-27 的产物表与命令更新到 r126（含 e332/e335/e336 的事实），旧产物标「仅存档，不得分发」。
- 新增文档契约 claim `p11_checklist.r126_payload_identity`（前缀 ↔ `release-manifest.json` 完整 SHA），claims 30→31。

## Round 74 实施进展：status.md 台账补记第 39–50 批（2026-11-07，e368）

- `status.md` 逐轮台账原停在 e324（第 38 批）；本轮补记 e325–e367 的 12 个批次，末尾给出当前口径（entries/residues/水位线/三门、r126 身份、pinned e323、整体 NOT_ACCEPTED）。
- 只陈述已登记证据与既有裁定，不新增结论。

## Round 73 实施进展：readiness 现行表的两处过期（2026-11-07，e367）

- §A′ 第 3 行「P01–P10 implemented、P11 prepared」改为「P00–P11 implemented、P12 prepared」（P11 自 e304 起 implemented，e366 已刷新 notes）。
- §0.1 台账行 links 261 / 水位线 336/e341 改为「以脚本输出为准（本行刷新时 links 266、361/e366）」。
- 第 68–84 行「历史原文（Round 53）」段保留不动。

## Round 72 实施进展：task-matrix P11/P12 说明刷新（2026-11-07，e366）

- `task-matrix.json` 的 P11 notes 从 r125 改为 r126 现行身份（e330 三件 SHA、ALL PASS、电池 11/11、冒烟 8/8 e331、覆盖升级 16/16 e335、e336 勘误、R-P11-6 收窄）；P12 notes 的「载荷新鲜度 FAIL 须先重建」前置改记「已由 e330 满足」。
- 状态不变（P11 implemented、P12 prepared），原文保留在 notes 末尾。

## 待裁定事项汇总（2026-11-07，e365）

[2026-11-07-pending-decisions-memo.md](2026-11-07-pending-decisions-memo.md)：把 T4 / T6 / T7(+a/b) / T10 / Q3-Q4 人工 / Q6 / P12 与干净 Windows / 独立审核与最终验收收敛到一页，逐项给「现状 / 需你决定 / 代价 / 未决前不得做」。只收敛，不作批准；旧备忘录（2026-10-31、2026-11-02）已被 r126 之后的进展超越。

## Round 70 实施进展：Q1 测试文件 docstring 与实现相反（2026-11-07，e364）

- `tests/test_q1_input_domain_guards.py` 头部原称「MCP 无同等守卫、strict xfail 钉住」，与 e275 后的实现相反；已更正为「MCP 与 API 统一 1900–2100 硬拒绝，越界不进入计算器」。
- 当前树复跑该文件 **6 passed**，ruff 0；只改说明文字，不改断言与产品代码。

## Round 69 实施进展：goal-11 矩阵现行口径块（2026-11-07，e363）

- `goal-11-deliverable-matrix.md` 顶部新增 §0 现行口径块（entries / residues / pinned 全量 / 构建号 / 载荷前缀），历史行保留并声明「不得作为当前依据」。
- `check_quality_gates_numbers.py` 增加 `check_matrix()`：矩阵 §0 的数字与 `evidence-index.json`、`residue-registry.json`、`fullsuite-baseline.json`、`release-manifest.json` 逐项绑定；测试 8 passed。

## Round 68 实施进展：QG Q7/Q8 数字绑定机读来源（2026-11-07，e361）

- 新增 `scripts/check_quality_gates_numbers.py`（6 条测试）：Q7 的 pinned 证据 id 与计数、Q8 的载荷/安装器 SHA 前缀、字节数、build id 全部对机读来源断言；已撤回的两条结论不得回到 Q7 行。
- 现场 PASS，ruff 0；**未接入 CI**，不改既有门禁。

## Round 66 实施进展：T7 v2 增量补充 —— KB 标签漂移（2026-11-07，e359）

- `proposals/t7-v2-kb-tag-drift-addendum.md`：补充 e321 未涵盖的 8 行 `tags`/`keywords` 增补（心脏 5 / 发病 3）与「P8 四失败同源」两项事实，并逐条给出 A1/A2/B 影响面。
- **勘误（e360）**：其中「P8 四失败同源」已撤回；分类差异部分仍以 e321 为准，8 行标签增补按待审材料对待。
- 新增待裁：T7-a（8 行标签是否保留）、T7-b（若保留由谁以哪份 KB 重算 P8 期望值）。
- 边界：不改 KB、不重算 59 条查询、不重跑 F 矩阵、不改 P8 期望值、未跑全量、零模型调用。

## Round 65 实施进展：KB 漂移的逐行定性（2026-11-07，e358）

- **（e360 §2A 更正）本节原有表述「12 张表 11 张逐行相同 / 29 行分类改名 / 冻结后补过标签 / 三哈希互证」均属执行方待审记录（e358），未经裁定认可；其中历史方向（冻结件为新名、live 为旧名）已被否定。**
- 现行可引用的仅两条：①当前库不满足 `phase8_freeze_manifest.json` 记录的 `bazi_kb.db` 字节身份；②P8 四失败的依赖链为 KB 查询 / 引擎 probe / reconciler 三条（e357 裁定）。
- 边界：不裁决以哪侧为准（T7/T6）、未重算等价查询、未改数据、零模型调用、无 Git 写入。

## Round 64 实施进展：pinned baseline 四个 P8 失败的复现与单一根因（2026-11-07，e357）

- `pytest tests/test_phase8_marriage_capability.py -q` → 4 failed / 80 passed / 3.14s，失败 id 与 e323 baseline 相同。
- 单一根因：冻结清单记 KB `115bace4…`、冻结快照 `071504d2…`、当前磁盘 `3bed354c…` → KB 冻结后被改；四个失败是同一漂移的四个症状。
- **勘误（e360）**：「单一根因」与「四个失败是同一漂移的四个症状」已撤回，改为三条失败链（KB 查询 6/59、引擎 probe 19/58 dayun、reconciler raw_bytes 身份），见 `2026-11-07-e357-errata-three-failure-chains.md`。
- 影响：T7 再冻结评估须覆盖 KB 数据漂移，不只是引擎差异。
- 边界：未定位 KB 改动时刻/来源、未判 T7 选项、未跑全量、零模型调用、无 Git 写入。

## Round 63 实施进展：发布门在当前树重跑并界定范围（2026-11-07，e356）

- `scripts/verify_release_manifest.py` 当前树重跑：exit 0 / ALL PASS（41 文件 + 3 目录 / 闭包 26 模块 / 三位一体身份一致），三工件哈希与 e330 逐字相同。
- 范围：该门只证包含关系与工件身份；无逐源文件字节哈希，新鲜度为 mtime 比较，不能证明载荷由当前树源字节构建。
- 边界：未重建、未安装、未重跑电池、未跑全量、零模型调用、无 Git 写入。

## Round 62 实施进展：Q4 代理误拒率的已提交脚本复算（2026-11-07，e355）

- `scripts/eval_validator_heuristics.py` 重跑：111 次输出 / 34 空 / 77 非空 / 阻断 90（非空 56，全为截断）/ 代理误拒率 0.7273，两次 summary 逐键相同。
- 边界：重放不含 conclusions/evidence，旺衰/用神/引用检查 skipped → 该值只度量截断类阻断，不替代 Q4 人工判定。
- 边界：未跑全量、零模型调用、无 Git 写入。

## Round 61 实施进展：Q3 引文三档的已提交脚本复算（2026-11-07，e354）

- `scripts/check_citation_integrity.py` 重跑：rules 11310 / book_ok 11310 / literal_missing 0 / chapter_ok 10855 / chapter_mismatch 13 / unresolved 322，退出 PASS，与 e265/e281/e290 分量一致。
- 引用风险：「99.88%」不是脚本输出（脚本给 0.9715 与 0.97），三个比率分母不同；已写进 QG Q3 行与 decisions。
- 边界：未应用 T6 补丁、未做语义人工判定、未跑全量、零模型调用、无 Git 写入。

## Round 60 实施进展：Q2 离线翻盘数字的证据内复现（2026-11-07，e353）

- e261 的 56→60/200 原依赖 `.tmp` 语料与仓库根旧 `CaseIndex`（均不在证据内），且其记录的 `holdout200.js` 实为 `.jsonl`；本轮已把两份输入复制入 `evidence/e353-raw/` 并重跑。
- 复现结果：before 56(0.28)/103、after 60(0.30)/105、逐案翻转 fixed=18/broke=14（与 e261 McNemar 口径一致）；派生计数 `per_case_changed` 87→92，属 e300/e301 之后排序周边改动的敏感性，聚合指标不变。
- 边界：未逐版本回放（不精确归因）、未改冻结批次、未跑全量、无 Git 写入；诊断集仍是 41 位命主。

## Round 59 实施进展：Q2 出生地口径披露（2026-11-07，e352）

- 池 4,215 条无 `place` 字段；`resolve_place(None)` 回落引擎默认 北京，包内 200 行 `place=北京` 属默认值，冻结清单 `selection_rule` 的「无法解析即显式拒绝」与实际 `pool_rejected=0` 不符。
- 修法：记录级 `place_source`（declared / default_beijing，仅 manifest）+ `selection_rule`/`not_proved` 显式声明；重放后 `sheet`/`key` 仍逐字节相同；worklist 测试 11 passed、ruff 0。
- 未做：未改写冻结清单文本、未改池、未重出 200 盘、未量化默认地对时柱的影响。

## Round 58 实施进展：Q2 盲标包可重放性验证（2026-11-07，e351）

- 只读重放 `q2_core_judgment_worklist.py --n 200 --seed 20261104`：`sheet` / `key` 与冻结件逐字节相同（`4af04913…` / `6e0b12e4…`），200 条 identity 顺序与集合相同，records 六字段零差异；清单字节因内嵌路径不同（已注明）。
- 重放包上审计 `clean` / 零重叠，准入 `mechanical=CLEAN` / 200 行 / 200 盘 / 0 行受阻，三状态与冻结批一致。
- 未证：标注质量、跨机器可重放性、清单路径无关性；未改冻结批次、未跑全量、无 Git 写入。

## Round 57 实施进展：Q2 准入清单消费者合同（2026-11-07，e350）

- 按 `2026-11-07-codex-e349-adjudication.md` §2A/§2B/§3 修 `scripts/q2_admission_list.py`（`q2-admission-list@2`）：上游 problems 与空批次阻断结论、四柱最小格式、标注/资格/分发三状态分列。
- 反例：合成 underfilled=true（shortfall=199）→ `mechanical=BLOCKED` + 全局问题 + CLI exit 1；`X/Y/庚junk/Z` + `庚金` → 四柱格式受阻；缺段/多段/错支/错长/日主天干不符各自受阻；空批次 BLOCKED。
- 真实批次仍 `mechanical=CLEAN`、200 行 / 200 命盘 / 0 行受阻 / `labels_filled=0`，`eligibility=HOLDOUT_ELIGIBILITY_PENDING`、`distribution=NOT_READY_FOR_FORMAL_DISTRIBUTION`。
- 证据：`evidence/e350-*.json` + `e350-raw/`（38 passed、反例 6 passed、ruff 0、真实批 exit 0）；产物 `proposals/q2-admission-list.json|csv`。

## Round 56 实施进展：Q2 holdout 逐身份准入清单（2026-11-07，e349）

- 新增 `scripts/q2_admission_list.py`：复用审计门函数，逐行核对经度解析、开发语料重叠（含性别感知）、批次内命盘唯一、四柱/日主自洽、冻结盘面结论与来源，产出 `proposals/q2-admission-list.json|csv`。
- 状态按 e339 §4 三态推出；真实批次 200 行 / 200 唯一命盘 / 0 受阻 / 0 标注 → **PREPARED_NOT_LABELED**。
- 验证：`tests/test_q2_admission_list.py` **10 passed**，ruff 0。专业标注、仲裁、盲态分发仍未发生。

## Round 55 实施进展：Q2 审计门补出生地经度校正校验（2026-11-07，e348）

- 准入清单 §2.5 的「出生地必须解析到经度、否则显式拒绝」此前只在生成侧生效；实测把批次首行 place 改为 `Unknownville` 并同步 sheet/key/manifest 与冻结 SHA，审计仍 `clean`。
- 修法：新增 `_place_problems`，逐行要求 `resolve_place` 成功且 `longitude` 非空，manifest 解析标签与 sheet 一致，否则 `problems`/exit 1。
- 验证：差分同一批次「无校验 clean / 有校验 problems」；真实 200 行批次仍 clean 零重叠；新增 Unknownville 拒绝、Tokyo 放行两条用例，**22 passed**，ruff 0。

## Round 54 实施进展：install_facts 校验显式目标目录（2026-11-07，e347）

- 自评审 e346 发现缺陷：`--install-dir` 是 `main` 局部变量，而 `install_facts()` 读模块级 `INSTALL_DIR` → 显式目录安装成功后校验默认目录，默认目录缺失即误报并 exit 1。
- 修法：`install_facts`/`verify_uninstalled` 接受显式 `install_dir`（`None` 哨兵），`main` 传入局部值；新增回归用例（模块级 `INSTALL_DIR` 指向诱饵目录仍 exit 0）+ 差分证明（同一对目录下「显式参数」通过、「模块全局」复现误报）。
- 验证：`tests/test_install_driver_receipt.py` + `tests/test_installer_t8_prerequisites.py` = **16 passed**，ruff exit 0。未执行真实安装/卸载。

## Round 53 实施进展：安装驱动补机器可读回执（2026-11-06，e346）

- `installer/install_driver.py` 新增 `--install-dir`/`--log-dir`；每次调用（dry-run/keep/失败）写 `install-driver-<stamp>.json` 回执：目标目录来源、`install_exit_source`、`post_install_exe_sha256`、`install_file_count`、Inno `/LOG` 路径；安装与卸载均传 `/LOG`（路径含空格时跳过并说明）。
- 验证：`tests/test_install_driver_receipt.py` 5 条 + 既有 10 条 = **15 passed**，ruff 0；真实 r126 noreg 安装包 dry-run 回执（setup sha `e8097716…`，`installed=false`）。
- 未执行真实安装/卸载；Inno `/LOG` 端到端未验证；回执不防篡改。

## Round 52 实施进展：水位线接入 readiness 状态来源（2026-11-06，e345）

- 按 `2026-11-06-codex-e341-adjudication.md` §3：`actual_state()` 追加 `check_watermark`（同一严格解析），退步/损坏即失败、不进入写入路径；`SOURCE_NAMES` 增加 `evidence-index-watermark.json`，准备/提交快照覆盖水位线并发变化。
- 验证：`tests/test_doc_state_claims.py` 52→**55 passed**（新增退步阻断、损坏阻断、并发漂移中止三条隔离反例），与水位线/台账测试合并 **77 passed / 1.58s**，ruff exit 0；真实台账三门禁仍 PASS（entries=340）。
- 边界：零模型调用、水位线仍 339/e344、未跑全量、无 Git 写入；水位线不防篡改、非独立验收证明。

## Round 51 实施进展：水位线写入纪律收口（2026-11-06，e344）

- 按 `2026-11-06-codex-e341-adjudication.md` §2 修 A/B/C 三个缺口：条目数与最大编号**分别**单调（等值不重写）、读写共用 `parse_watermark` 严格解析（未知旧基准不再当 0）、台账结构预检失败时不写并保留原像与候选、提交前核对台账身份后原子替换；写入成功输出 `WATERMARK_WRITTEN_PENDING_REGISTRATION`。
- 验证：`tests/test_watermark_write_discipline.py` 8 条具名反例 + 既有 14 条 = **22 passed / 0.75s**，ruff exit 0；真实台账只读 PASS、登记后水位线 **338/e343 → 339/e344**，随后复跑 `unchanged`。
- 边界：零模型调用、未下调水位线、未跑全量、无 Git 写入；水位线仍不防篡改，且未接入 readiness 派生来源（§3 条件未触发）。

## Round 50 实施进展：Q2 审计门输入绑定加固（2026-11-06，e343）

- `scripts/q2_packet_audit.py` 补两处静默路径：语料侧出生字段改与 sheet 共享 `_minute_or_none` 日历范围校验（越界 → `unverified`/exit 2）；`manifest.records` 改 `_manifest_record_index`（重复 `identity_id`、条数不符 → `problems`/exit 1；非对象、缺 `identity_id` → `unverified`）。
- 验证：`tests/test_q2_packet_audit.py` 16→20 passed（新增 4 条反例），与 scorer 合并 50 passed / 1.42s，ruff exit 0，真实批 `clean` 零重叠（`evidence/e343-raw/audit-real-batch.json`、`pytest-q2-audit.log`、`ruff.log`）。
- 边界：零模型调用、未改数据契约内容、未跑全量（用户冻结裁定）、无 Git 写入；批次状态仍是 **PREPARED_NOT_LABELED / 资格待核**。

## Round 49 实施进展：run_aa 与 S 映射措辞更正（2026-11-06，e342）

- 按 `2026-11-06-codex-e337-e338-adjudication.md` §4 更正 4 份现行文档：run_aa 统一表述为**历史运行记录，不证明输入冻结、也不代表当前源码全量**；
  S 67 子句映射标注为**执行方自测覆盖，不等于质量门通过**；顺带修正 readiness 的安装口径（e336 勘误）、residue 数、裁定指针与新鲜度口径。
- 只改措辞，不改门禁状态；未跑全量、未改产品运行时、无 Git 写入；整体仍 NOT_ACCEPTED。

## Round 48 实施进展：台账结构性守卫与水位线（2026-11-06，e341）

- 针对 Round 47 索引覆盖事故（`entries` 被写成整数）加两道机械守卫：非数组/非对象/非法 id 明确 FAIL；`evidence-index-watermark.json` 水位线阻止条目数与最大编号回退。
- 测试 14 passed / 0.52s、ruff 通过；水位线当前 `entries=335`、`max_id=e340`，`--set-watermark` 只允许上调。**水位线不防篡改，只防覆盖/截断**。
- 未跑全量、未改产品运行时、无 Git 写入；整体仍 NOT_ACCEPTED。

## Round 47 实施进展：Q2 holdout 规范化条件重出 + 包审计（2026-11-06，e339）

依据 `2026-11-06-codex-e337-e338-adjudication.md` §2/§3A/§3B/§3C，在其允许的有界准备范围内完成三项本地修正（未申请新授权）：

1. **地点条件唯一化**：`scripts/q2_core_judgment_worklist.py` 加 `PLACE_ALIASES` 与 `resolve_place`，`country_fallback`（仅时区）与 `no_correction` 显式拒绝；`identity_key` 含规范地点（跨地点不再撞 id），`chart_key` = 出生时刻 + 规范地点 + 条件指纹。实测 `'Beijing'→country_fallback`（无经度）而 `'北京'→chinese_city 116.4°`，旧包 200 条因此是粗条件。
2. **失败不计成功**：分列 `sampled/computed_ok/computed_failed/charts_unique_*/underfilled/shortfall/skipped`；本批 `computed_ok=200、computed_failed=0、charts_unique_computed=200、underfilled=false`。
3. **审计有来源**：新建 `scripts/q2_packet_audit.py`，17 个 datasets 文件逐份 path/bytes/sha256；缺来源/坏行 → `unverified` + exit 2、`overlap=None`；实测 `status=clean、overlap 0`（性别盲与性别感知两口径）。

批次：sheet `4af04913…`、key `6e0b12e4…`、manifest `bb10503a…`；旧 e338 包保全于 `proposals/preserved/q2-packet-e338/`；新旧同 200 出生时刻但 **7/200 四柱不同、1 例日主不同**（2005-05-01 23:00，旧包无经度校正导致子时换日不同）。准入清单 `q2-holdout-admission-checklist.md`。测试 48 passed、ruff 通过；批次仍 **PREPARED_NOT_LABELED / 资格待核**，未跑全量、零模型调用、未提交 Git。


## Round 47 实施进展：Q2 审计拒绝门收口（2026-11-06，e340）

- 依据 e339 裁定 §2/§3（§3A 地点条件、§3B 失败计数已通过复核，本轮不动）。
- `scripts/q2_packet_audit.py` 升 `q2-packet-audit@2`：输入/冻结绑定统一校验（复用 scorer、sheet/key SHA、`chart_key` 与出生地、计算设置八键 + fingerprint）、具名对照义务集（`proposals/q2-dataset-obligations.json`，17 份文件 / 5,196 例）、性别感知真实求交、unverified 与异常都带收据。
- 七项反例全部非 clean：空 manifest / 坏出生字段 / 错误冻结 SHA / JSON 数组行 / 缺一份义务集 → `unverified` + exit 2；重复 key + 非法 grade、性别感知口径 → `problems` + exit 1。
- 真实批 `clean`、零重叠（`evidence/e340-packet-audit.json`）；Q2 回归 56 passed；ruff 通过。
- e339 元数据勘误已落 `e339-metadata-errata-20261106.md`，并在 e339 条目记 `errata` 指针。
- 未重出 200 盘、未重建、未跑全量；批次状态仍 PREPARED_NOT_LABELED / 资格待核。

## Round 46 实施进展：Q2 盲标包按独立命盘去重（2026-11-05，e338）

- 发现 blind sheet 200 行只有 **199 个唯一出生时刻**（1989-12-25 08:00 男女两行同盘），不满足「≥200 独立命盘」。
- `scripts/q2_core_judgment_worklist.py` 改用 `chart_key`（出生时刻 + 出生地，性别不入键）去重；补测试后重出：`selected=200 / charts_unique=200 / pool_in_domain=2609`，与 datasets 111 位零重叠。
- 供给口径更正：候选池 4,191 身份 = **2,609 个命盘**；e310 的 4,326 是身份数。Q2 仍未达标（无人标注），T4 与资格/盲态审查不变。

## Round 45 实施进展：交接措辞更正到 r126 现行口径（2026-11-05，e337）

- 按 e328 裁定 §4 与 e330-e331 裁定 §2/§4，更正仍写 **r125 为现行身份**、以 e306 run_q 为基线、把安装循环写成「装/卸全 PASS」的表述。
- `final-acceptance-readiness.md` §0.1：r126（e330）身份与 SHA、e336 勘误收窄、T8 额度已消费、pinned baseline e323、S 67 子句全 C、Q 面现状。
- `goal-11-deliverable-matrix.md` 四处、`acceptance-verification-runbook.md` 5.4 行同步；门槛状态未因此改变。

## Round 44 实施进展：r126 安装执行链离线对照（2026-11-05，e336）

- 受理 `2026-11-05-codex-e330-e331-adjudication.md` §2：只读 e330-raw 六份 Inno 日志，产出安装执行链离线对照表，不重跑安装/卸载、不改旧日志、不清现场。
- 四处更正：文件数 660→**659 条日志文件安装记录**；显式目录安装＝**载荷成功 + 开始菜单快捷方式未创建（错误 5 静默放行）**；`.tmp/install_test` 卸载**缺配对安装日志**；三份日志 **mtime 被 14:34:15 复制改写**，时间以日志首行为准。
- 纪律缺口如实登记：首次失败后同轮继续换盘符/目录/变体，无事前矩阵，不符合「失败即停」。
- 工程裁定请求：e336 为执行方勘误，不构成审核通过；R-P11-1/R-P11-4/R-P11-6 仍 open。

## Round 43 实施进展：r126 载荷验证与 harness 入口复跑（2026-11-05，e331–e334）

- **e331**：r126 载荷的打包 exe 浏览器级冒烟 **8/8 PASS**（真实 Chromium，exe SHA 与载荷逐字相同，零控制台错误/零失败请求）→ 关闭 e330 的 not_proved。
- **e332**：把 R-P11-6「默认目录装不上」查到底——High 完整性 cmd 启安装器同样 exit 4；`%LOCALAPPDATA%\Programs`、`%LOCALAPPDATA%` 其他子目录、`C:\Windows\Temp` 全失败，只有工作区内目录成功；同 shell `cmd mkdir` 成功而 python 子进程 `WinError 5`（Low IL）。结论：**本会话对子进程实施工作区外写入限制**，不是安装器缺陷/ACL/r126 回归；未直读安装器令牌，写进 not_proved。R-P11-6 仍 open，影响面已缩窄，由 R-P11-1（干净 Windows）承接。
- **e333**：当前源码复跑 17 步用户文档流程 **13 阶段全 PASS**（205 档案/501 消息完整导出、两备份 SHA/SQLite/内容、删盘+哨兵后恢复、命主删除仅解除关联、真实 `restore_done` 审计），`source_before==source_after`、零模型调用。
- **e334**：`AGENTS.md §9` 三条入口（`verify_smoke.py` / `verify_ci.py` / `verify_runtime.py`）**3/3 verified**，`run_verified_evidence_pack.py` 合成包 `Verification failures: 0`；包内仍未验证 `tests passed`（全量受冻结裁定未跑）与 `CI status`（无远程 CI 证据）。
- **e335**：r125→r126 覆盖升级实测（显式目录）**16/16 PASS**——升级后 exe 换成 r126 载荷、旧命盘与数据仍可读、卸载后用户库 282,624 B 逐字节保留。首跑 13/16 因测试脚本只杀 PyInstaller 启动器、子进程锁住 exe 导致 exit 5，改按路径 Kill 后通过（测试脚本缺陷，非安装器缺陷）。
- 三门现场：entries=**329** / residues 52 / open 17 / links 259 / claims 30。整体仍 **NOT_ACCEPTED**：全量未重跑（冻结裁定）、T7/T4/T6/T10 待裁、Q3/Q4 人工判定未做、P12 真人试用与独立审核/最终验收未完成。

## e313–e324 实施进展（2026-11-05，工程侧，无新裁定）

本节只记录**裁定到达后我按授权范围做了什么**，不是验收通过证明；上方裁定全文仍为准。

- **T6（R-26 切分面）**：e313 全库只读审计 619 个章文件，仅 5 个有切分问题（装两章 4：qtbj 
aw_113/
aw_132、zpzq 
aw_28/
aw_36；名实错位 1：
aw_138）。同轮自查更正：此前「紫平真诠 13 个文件章名不可解析」不成立——
aw_NN 是原书章序、chapter_list.txt 是另一套顺序且缺条；按正文首标题解析后未解析数为 0。**数据补丁仍未应用**（待 T6 授权）。
- **T7（再冻结）**：e321 决策包（decision_support_not_frozen）是 v2 候选的**准备路径材料、已获认可**；**正式冻结与生产替换均未授权**。其 A1/A2/B 与 T7-a/T7-b 是历史/待审记录，不是当前待选方向，也不构成任何准备工作的前置门。未冻结任何东西。
- **T4（Q2）**：e310 把缺口从「缺 130 命盘」更正为「缺 200 份专业参考标注」（本地身份供给 4,326、未重叠候选 4,215）；e311 出 200 行盲标表、e312 出判定器与标注手册（Wilson 门槛：200 行需 ≥190 命中）。**仍等 2 名专业标注人 + 1 名仲裁人**。
- **Q3/Q4**：e324 新增两条只读计分命令（q3_semantic_support_score.py / q4_validator_review_score.py），口径照抄包内预注册规则；Q4 的「误拒≤0.20、漏拒=0」明确标注为执行方判据、非 goal 原文，需裁定确认。**仍等人工填表**。
- **交付面机制**：e318 用户文档↔代码契约门禁（27 条 claim，已修 docs/user/data-and-privacy.md 两处过期表述）；e320 照用户文档真跑 17 步流程（发现并修正两处 API 形状假设错误）；e316/e323 状态块门禁（无条件键）。
- **回归基线**：run_s 3193 / run_t 3198 / run_u 3206 / run_v2 3216 / run_w 3216 passed，失败恒为同一 4 个 P8 冻结链用例（T7）；run_x 因会话重启中断（62%），改以 run_y（e325）/ run_z（e326）/ run_aa（e327）重跑并登记——其中 **run_aa 3281 passed / 4 failed / 0 error 是历史运行记录（09:29 启动），不证明输入冻结、也不代表当前源码的全量结果**：09:51:35 起有 4 个状态门文件变化（e328），按用户冻结裁定不得自动重跑，pinned baseline 仍为 e323。
- **台账**：entries=319（e313–e324）、residues 51 / open 17；三条门禁（ledger / doc_state / user_docs）均 PASS。T10 锁保留、无 Git 写、无付费调用、未改知识库与产品运行时代码（除住处：installer/ 与测试工具）。
## 最新实施交接：e316/e320 定向修复（2026-11-05）

- [实施记录与边界](codex-fix-20261105-state/2026-11-05-codex-state-flow-implementation.md)：状态门传播来源错误、显式绑定收据、固定六类计数、歧义拒绝与安全写入；用户流程实测数据效果，导出不再受50档案/500聊天上限截断。命主删除语义不扩大。
- [本轮文件身份](codex-fix-20261105-state/final-file-identities.json)；[当前基线指针](fullsuite-baseline.json)固定为已核原日志的e323，历史命令/退出码仅声明，不称独立捕获。较新未复核记录不按摘要自动取代。
- 实施状态以记录末尾实际验证为准；存在其他来源错误时readiness不刷新，状态门保持失败。9:08:54启动的并发全量期间有测试文件变化，不能称输入冻结的权威基线；无新增付费、数据替换、冻结、清锁、Git或真人验收权限，NOT_ACCEPTED。

## 最新定向裁定：e320 用户文档流程（2026-11-04）

- **先读 [e320裁定](codex-review-20261104-e320/2026-11-04-codex-e320-adjudication.md)**：保留17步真实HTTP冒烟，退回恢复/删除/导出/备份断言及真实请求覆盖门；五类故障仍17步PASS，不能据此验收业务效果。
- [离线反例与内存SQL证据](codex-review-20261104-e320/flow-review-probes.json)：删除命主当前仅解除关联、相关命盘资料保留，不能擅自扩大破坏性删除；导出还有默认50档案边界。允许具名本地验证/文档及只读完整导出修复。
- e323只补了固定键占位，e316实质缺口仍未闭合，现场不安全--write继续暂停；T4的check-only不评分。源/测试/文档须在全量运行结束后修改；运行中或未留完整收据不更新基线。无新增费用、数据替换、正式冻结、Git/清锁或goal权限，NOT_ACCEPTED。

## 最新定向裁定：e316 状态门 / e317 run_t（2026-11-04）

- **先读 [2026-11-04-codex-e316-e317-adjudication.md](2026-11-04-codex-e316-e317-adjudication.md)**：e316 保留方向、退回四组本地修正；当前现场 `--write` 暂停使用，先解决源失败吞掉、基线与计数错选、状态块歧义及编码失败截断。允许直接实施有界本地修复与隔离验证，不新增外部权限。
- run_t 原始日志确认3198 passed / 4 failed，四个失败与声明P8集合一致；接受为本机回归记录，不是全量通过。采集节点及运行前后源身份未获独立证明；嵌套自哈希和测试身份需补正。
- [12个隔离探针](codex-review-20261104-e316/state-gate-probes.json)及[复跑脚本](codex-review-20261104-e316/reproduce_state_gate.py)：仅损坏专用夹具，未对现场调用不安全写入。[同族代理核证](codex-review-20261104-e316/local-secondary-review.json)不是外部/真人验收。
- T4仍含候选资格、量表/覆盖率与盲标前提；190/200只是统计门槛。T6/T7/T10及其他外部边界不变，锁保留，整体NOT_ACCEPTED。登记时仅以安全助手同步已有七项元数据及已知SHA修订，不表示e316已修复。

## e312 后续实施状态（2026-11-04，用户“继续”）

- [本地修复实施记录](2026-11-04-codex-e312-implementation-record.md)：schema@2 分离统计/机械就绪/人工待审，CSV 身份与批次绑定、缺标/非法值/覆盖率及 CLI 回执已修；手册统一冻结后揭盲，原始候选/数据未重生成。
- 仓库 `.venv` 定向 **36 passed**；[原11探针重放](codex-review-20261104-e312-fix/fixed-case-receipt.json)符合预期，ruff/mypy通过。[同族代理窄审](codex-review-20261104-e312-fix/local-secondary-review.json)未发现新增可复现问题；均不代替外部/真人验收。
- 当前为 `LOCAL_MECHANICAL_FIX_VERIFIED / HOLDOUT_ELIGIBILITY_PENDING / HUMAN_LABELS_PENDING / NOT_ACCEPTED`。`READY_FOR_REVIEW` 只表示机械就绪，`final_acceptance=false`；没有把候选核为 eligible，没有真人结果。
- 原裁定规则仍有效。quality-gates.md 既有 SHA 漂移待对应变更者核证登记，未替其改签；不宣称本轮全量台账 PASS。锁保留、无 Git/付费/正式冻结/生产替换或 goal 操作。

## 最新定向裁定：e310–e312 Q2 准入门（2026-11-04）

- **先读 [2026-11-04-codex-e312-adjudication.md](2026-11-04-codex-e312-adjudication.md)**：准备件保留；判定门 `SCORING_GATE_NOT_READY`，候选 `HOLDOUT_ELIGIBILITY_PENDING`。允许有界本地整改与离线验证；不是 Q2 已通过，不得归纳成“只差真人”。
- 9 个原测试通过，但合成探针复现 35/35 越过 Wilson、缺标/非法值/重复身份判绿、key 冲突覆盖等。须分开统计达标与正式准入；≥200 合格独立案例、完整性/绑定、覆盖率评审均不得省略；不擅自改成每维必须 200 个可判的新目标。
- 盲态统一为 A/B 与仲裁结果冻结前不见 key 或含系统 core 的 worklist；候选来源/历史隔离/设置仍需核清。原 T12/T8 范围保持，不重开已闭合的 T11。锁保留；无新增付费、采购、正式冻结/替换、Git 或 goal 权限；整体 NOT_ACCEPTED。
- 本地证据：[11 个定向探针](codex-review-20261104-e312/score-gate-review.json)、[原测试日志](codex-review-20261104-e312/existing-score-tests.log)、[候选元数据复核](codex-review-20261104-e312/candidate-metadata-review.json)。不构成跨模型/真人独立验收，未重跑全量套件。

## 历史补充裁定：Round 193 T12 与 T10 锁（2026-11-03）

- **先读 [2026-11-03-codex-r193-t12-lock-adjudication.md](2026-11-03-codex-r193-t12-lock-adjudication.md)**：T12 选 A，允许从已发布档案回填冻结核心及真实 analysis_id；仅实施授权，尚无修复通过证明。T11/R-24 原快照继承缺口维持关闭。**实施状态（2026-11-03）**：T12 已按选项 A 由 e302 实现——`_frozen_core_projection` 从已发布档案投影 `{local_analysis,claims,validation}`，复用 `done`/`structured_summary`/复用审计三处同时回填，`analysis_id` 取 `save_analysis` 真实返回值，分析写失败与输出审计失败分别上报；`tests/test_q5_t12_reuse_core.py` 5 passed、受影响集 43 passed；R-25 关闭。仍属实施证据，不等于验收通过。
- T10 锁本次保留，不授权删除或 Git 写操作；`git add -n` 也会尝试取得索引锁。T8 沿原有条件的一次候选重建范围推进，不重复申请同范围时点裁定。
- 定向诊断：[独立收据](codex-review-20261103-r193-t12/t12-review.json)、[审核方复跑](codex-review-20261103-r193-t12/t12-review.root-replay.json)、[只读锁采样](codex-review-20261103-r193-t12/lock-readonly-snapshot.json)。仅抽取复用分支/内存 SQL 与纯 helper；不是全量 HTTP/E2E、e291–e297 全面验收或最终接受。
- 下方旧请求的“待批”、旧 T1–T12 汇总指针均不得覆盖本补充。原完整裁定实际覆盖 T1–T10；T11/T12 当前结论以本补充为准。整体 NOT_ACCEPTED；无新增付费、正式冻结/替换、清残、提交/推送或 goal 权限。

**Prior full engineering adjudication: [Round193 T1–T10](2026-11-03-codex-r193-adjudication.md); prior: [Round181](2026-11-02-codex-r181-adjudication.md).** T1/T2 structured claim-support contract; T3 frozen structured PDF scope confirmed; T4 exploratory pool only; T5 complete contracts without changing defaults/gold; T6 original data patch rejected; T7 historical chain preserved; T8 one candidate build after bounded prerequisites; T9 API/MCP 1900-2100 fail-closed; T10 exact archival scope before user Git authority. Offline 44 passed/1 xfailed. NOT_ACCEPTED; no model spend, data replacement, formal freeze, cleanup, Git write or goal operation.

## R193 historical requests (now adjudicated by the current ruling)

> The following bullets preserve the implementation-side request at its original snapshot. Their old "unapproved" labels, candidate correctness claims and recommendations are NOT current decisions. Read [T1–T10 adjudication](2026-11-03-codex-r193-adjudication.md) and the latest T12 supplement for approved local scope, rejected proposals and remaining separate authority.

- [R193 original request](2026-11-02-r193-stability-adjudication-request.md): ten historical requests, now decided individually in the current ruling; original option text below is retained as request history only.
  - **T1/T2/T3（稳定性 S9/S10）**：T1 retrieval.state 未进校验、T2 无 claim↔evidence 语义支撑、T3 PDF 正文口径（PDF 取自档案 `structured_json['local_analysis']`，不含聊天 narrative）。未获裁定前 S9 不得登记「已验证」、Q5 不得判通过，不得据此改产品行为或既有 `s9_states` 断言。
  - **T4（Q2 语料规模）**：Q2 需 ≥200 独立命盘，e239 实测仓库全部题库并集仅 111 位命主（剔除开发集剩 70），需裁定新语料路径/预算/合规；未授权前零采集零付费。
  - **T5（Q2 实现缺口）**〔2026-11-03 更新：I1/I2/I4/I8 已按 r181 §2.3 零外呼修完并同输入重算（e261），本项收窄为 I3/I5/I6/I7/I9〕：评测合同已交付（e240，`q2-eval-contract.md` + 7 用例），确认排序依据是 `源分+option_score` 而非 RRF、A95/B24/C36/D45 非位置偏置实验；是否授权修复 I1–I9（A 修 I1–I4 并同批重算 / B 只修 I1/I3/I4 / C 全不修）；修实现会改变证据分配与指标数值。
  - **T6（R-18 数据补丁）**：只读核证（e241）13 条修正全部成立、4 条映射实测覆盖 116 条、e201 少覆 14 条戊土规则，补后投影章级有效率 99.83%；**可直接应用的补丁已备并逐条独立复核（e265）**：`proposals/r18-chapter-mapping-patch.json`（A 段 13/13、B 段 5 条别名覆盖 130 条、逐字命中 130/130），当前 `all_rules.json` 未改（sha256 `894901a1…`）；**另有扩展候选（e266）**：紫平真诠 156 条章名可反推（20 章名唯一=155 条、1 条歧义），应用后章名未解析 442→287，另需授权；是否授权改被跟踪 `all_rules.json` 并重生成 rules（A 全量 / B 仅 13 条 / C 延后）。
  - **T7（P8 再冻结）**：全量 run_f 仍剩 4 个 P8 冻结链失败（e242：4 failed/3033 passed/11 errors），只读核证两处漂移——起运改用精确节气（`computability_probe.json` days_to_junction 10.33→8.23）、KB 重生成（`kb_equivalence.json` source_hits 1→2，`kb_snapshot.db` 与实时库同 id 不同 category）；是否授权再冻结 tracked 冻结件（A 再冻结 / B 仅登记已知漂移不宣称通过 / C 先补等价性对照再定）；未获授权前不得改冻结件、不得重跑 P8 生成链。**选项 C 已完成（e267）**：引擎侧差异面确认仅限 dayun 时序字段（19/19 都是 dayun，大运干支 0 处变化，其余 39 项逐字节一致）；KB 侧不是正文漂移而是 **29 行分类标签代际差**（流年→大运流年诀 11、婚姻→婚姻断诀 10、疾病→寿元疾厄诀 8；live 产品库仍旧标签），故建议 T7 拆两步：引擎侧先再冻结、KB 侧先定分类代际（重生成 `bazi_kb.db` 需单独授权）。 **决策包已备（e321）**：`proposals/t7-v2-decision-packet.json` / `.md`（schema `t7-v2-decision-packet@1`、status `decision_support_not_frozen`）把 19 项差异逐条给出 frozen/current 对照（显式确认干支 0 处变化）、KB 侧 29 行分类差与 6 条不等价查询、再冻结会作废的 F 矩阵/P8 证据，并列出 T7-A1（仅引擎侧）/ T7-A2（两侧同时）/ T7-B（不回写）三选；**只汇总、不含任何冻结动作**。
  - **T8（载荷新鲜度 / R-16 复发）**：`verify_release_manifest.py` 实测 FAIL——载荷 `dist/XuanJiZi/XuanJiZi.exe` 构建于 2026-10-31 16:51:08，早于 `analysis_validator.py` 的 e238 修复（2026-11-02 11:51:22），交付身份 r124 已与工作树不一致（e246）。是否现在重建（A 立即重建并重跑冻结电池/安装循环 / B 等 T1/T2/T5 裁定后一次重建 / C 暂不重建且不宣称通过）；未获授权前不重建、不改 `dist/`、不宣称交付新鲜。**实施状态（2026-11-03，e304）**：已按 t12-lock 裁定 §T8 完成**一次**有界候选重建 r125（载荷 `1dd9cdd2…`/62,013,149 B、default `686577c9…`、noreg `0bfede46…`），`verify_release_manifest.py` ALL PASS（R-16 关闭），冻结电池 11/11、命盘验收 ALL PASS、e2e 7/7；noreg 真实安装→卸载→回滚干净通过，标准变体仍 exit 4（R-P11-4 复现，自动回滚）。干净 Windows 与签名仍未验证。
  - 同批实施侧证据 e238（映射 66 行 64C/1P/1G、72 passed、身强词表修复）**不构成批准**。
  - **T9（交付面输入域不一致）**：API 对超界年份/非法日期/越界时分/`hour_unknown` 一律 422 且不落库、候选接口 13 窗口不落库；但 MCP `bazi_paipan(1800,6,15)` 静默返回完整命盘、无降级字段（e255，strict xfail `tests/test_q1_input_domain_guards.py:107` 钉住）。是否与 API 同域拒绝（A 拒绝 / B 显式降级字段 / C 只登记差异）需裁定——库层可算 1900 年前（准确性套件含 1866–1898 历史人物），改口径会改变 MCP 产品能力边界。
  - **T10（验收台账未入版本控制）**：`git ls-files docs/acceptance` = **0**（未被 `.gitignore` 忽略，只是从未提交），而 `docs/acceptance/**` 承载全部 evidence-index（259 条）、status、裁定与门禁记录；`git status` 另有 704 个未跟踪文件、57 个已修改文件。独立审核与用户验收都需要这些材料可追溯，但提交/推送须由用户明示授权（AGENTS.md §11）。是否授权分阶段提交（A 现在就把台账+测试+文档单独提交 / B 等 T1–T9 定案后连同产品修复一次提交 / C 不提交、仅保留工作树）。
  - **T10 机械前置（2026-11-03，e294）**：`git add -n` 因陈旧 `.git/index.lock`（0 字节 / 2026-10-22 12:00 / 无 git 进程）失败；锁未删除（需用户明示）。只读复核：git 可见未跟踪 **2,979 文件 / 68.0 MB**（A 92 / B 54 / C-1 746 / C-2 2,087）。详见 `t10-commit-scope-plan.md` §6。
- [Historical decision brief](2026-11-02-r193-decision-brief.md): implementation-side suggestions only. Its ordering and options are superseded where specified by the current T1–T12 ruling; it does not authorize execution by itself.

## 读取与归档规则

历史交接确认：[Round 89 收尾记录](2026-10-30-codex-r89-handoff-review.md)。该次e135候选技术结论不变；无新输入停止轮询。其“不新增本地待办”限于当次交接，不覆盖后续e136、Round120及Round181基于新证据明确的定向本地项。e72 C路径已选定，最终接受与Git提交/推送分别授权；归档本身不恢复goal。

1. 续接先读 [decisions.md](decisions.md)、本索引，再读涉及事项的裁定全文及证据；未解决事项按裁定继续，不重复要求已有的同范围授权。
2. 每次审核/裁定先落盘，记录日期、来源与角色、事项、明确结论、依据、允许/禁止范围、未决项、下一步；随后更新本索引和 decisions.md，最终回复给出文件路径。
3. 新裁定明确其修订/替代的条款，历史裁定和证据原件保留；不能仅按文件时间推定全部旧裁定失效。实施方的状态汇报、请求和解释不自动覆盖审核结论。
4. 待审请求不等于已批准，允许实施不等于验收通过，工程裁定不等于用户逐条第一人称批准或最终产品接受。归档不自动恢复 Harness goal，也不授权付费调用、生产数据写入或提交推送。

## 已落盘的审核与裁定

| 文件 | 事项与结论 | 修订关系/执行边界 |
| --- | --- | --- |
| [2026-11-03 Round193 T1–T12](2026-11-03-codex-r193-adjudication.md) | Structured support and correct source binding; retain PDF snapshot scope; finish eval/parser contracts; reject wrong chapter patch; canonical KB categories preserved; MCP hard domain guard | Bounded local implementation and conditional candidate rebuild only; no purchased data, professional proxy signoff, tracked rules replacement, formal freeze, cleanup or Git authority; NOT_ACCEPTED |
| [2026-11-02 Round168–181审核](2026-11-02-codex-r181-adjudication.md) | Q2因果结论退回、200题仅41命主；R17选前向快照去重/全审计，R19原型有新误拒；诊断认可部分但剩两组缺口；清残路径逃逸，R18/R20候选仍限核证；29 passed/1 xfailed | 局部更新R120后续实施及e219/e220/e224声明；先做同范围本地修复/离线协议；不授权消费、删除、生产数据修改、冻结或Git，NOT_ACCEPTED，不操作goal |
| [2026-10-31 Round120审核](2026-10-31-codex-r120-adjudication.md) | r92三件身份及发布清单通过；118 passed/1 skipped；R14采用C限定合同；校验器原型与诊断准备仍有可复现本地缺口，指标勘误 | 局部更新Flash载荷现状及e136后续整改；允许同范围定向本地修复/离线准备，不授权USD8消费、生产替换、冻结或Git，NOT_ACCEPTED，不操作goal |
| [2026-10-31 Flash最大配置实施](2026-10-31-codex-flash-max-adjudication.md) | 用户明确选择最新Flash+思考+最大上下文/输出；源码与离线请求捕获86 passed | 局部替代e136§5第4项配置方向；保留其质量与跨入口缺口。未新外呼/重建载荷/修改goal/提交推送 |
| [2026-10-22 首版13项及R1/R2裁定](../../../superpowers/specs/2026-10-22-mvp-decisions.md) | D01–D13 产品/排盘口径与补充 R1/R2 | 基础方向；不代表工程完成或完整排盘验收已通过 |
| [2026-10-23 R1与时基裁定](2026-10-23-codex-r1-time-basis-adjudication.md) | R1按修正范围允许实施；R2旧e49的PASS不能关闭验收 | R1批次与禁止清理范围仍按全文；R2后续修正见下两份 |
| [2026-10-26 收尾复核与门语义裁定](2026-10-26-codex-closeout-adjudication.md) | 允许真实量化区间比较，民用±120秒门保留；拒绝e62归因；要求本地修复 | 只修正对应比较方法和归因，不授权生产换表或最终交付 |
| [2026-10-27 e72终核与v3复核](2026-10-27-codex-e72-adjudication.md) | e72选C补核权威资料；六冲突/R2仍OPEN；v3民用指标换口径、时间链与证据漂移仍待修复 | e72阶段执行裁定，后续落实与缺口见Round 55–67审核。纠正“323已消除/仅剩外部”等结论；保留TT量化区间兼容性检查 |
| [2026-10-27 Round 55–67审核](2026-10-27-codex-r67-adjudication.md) | 认可v4恢复全表323项FAIL及本机限定证据；历史分期/逐行缺测门仍须修；DB候选双构建一致且与当前库逻辑相同，不能靠重建/改SHA解决五失败 | 续接e72裁定，纠正e75/e79/e81/readiness过度声明；允许最小本地修正与新路径候选验证，不授权付费、生产替换或最终验收 |
| [2026-10-27 Round 71审核](2026-10-27-codex-r71-adjudication.md) | 认可v4.1实际修复，75项聚焦复验通过；六冲突维持待核；否决e99“再冻结是唯一修复”的归因，Windows/P12包退回修正 | 按全文局部替代r67相关现状判断；允许新路径候选准备，不批准正式再冻结、历史覆写、生产替换、付费调用或提交推送 |
| [2026-10-27 Round 71预算审核](2026-10-27-codex-r71-budget-review.md) | 选定20组fixture、两provider各5次；建议固定USD 50，最多212个真实HTTP模型请求；不足时停止未完成，禁止缩样本凑通过 | 技术方案已明确；用户实际费用与本地凭据使用授权仍未取得，发送前费用预留等离线门须先完成 |
| [2026-10-28 Round 77审核](2026-10-28-codex-r77-adjudication.md) | 认可v4.2/绑定测试/候选准备/观测声明撤回；Phase8六查询与19项独立依据、费用发送门及外部操作包步骤仍待本地完成 | 局部更新r71完成状态；拒绝正式再冻结，不授权消费、生产替换、提交推送或最终验收；不操作goal状态 |
| [2026-10-28 Round 81审核](2026-10-28-codex-r81-adjudication.md) | 认可六查询分类来源及19项起运限定核证、89项聚焦复验；预算超时预留、发送适配器和干净机操作包仍待完成 | 局部更新r77完成状态，不授权费用、正式冻结、生产替换、提交推送或最终验收；不操作goal状态 |
| [2026-10-28 Round 85审核](2026-10-28-codex-r85-adjudication.md) | 认可e114身份补充、e115超时修复和e116部分安全措施；105项聚焦复验通过；真实发送及Windows主入口安全/操作包仍有本地缺口 | 仅局部更新r81现状，不授权费用、正式冻结、生产替换、提交推送或最终验收；不操作goal状态 |
| [2026-10-28 Round 96审核](2026-10-28-codex-r96-adjudication.md) | 认可正常ID及顶层身份修复、Windows主入口和进程范围修复；121项复验通过；实际发送/恢复、人工操作包及再冻结方案仍待本地修正 | 局部更新r85完成范围，拒绝“纯外部”；e121未获执行认可，不授权费用、冻结、生产替换、提交推送或最终接受；不操作goal |
| [2026-10-28 e124周期审核](2026-10-28-codex-e124-adjudication.md) | 认可空ID/payload/恢复机械修复及手册部分修正；128项复验；实际发送、输入计数/异常停止和人工步骤仍有缺口；v2范围设计认可、执行器预检未就绪 | 局部更新r96；允许既有范围本地准备与离线预检，不授权费用、正式冻结、生产替换、Git或最终接受；不操作goal |
| [2026-10-29 Round48审核](2026-10-29-codex-r48-adjudication.md) | 认可具体HTTP/基本映射/同对象停止、Windows v5主要判据及合成预检演示；138项复验；实际发送保证、两处手册命令、实际批次预检仍未闭环 | 局部更新e124；不再称无HTTP实现，不重开已认可项；本地准备可继续，不授权费用、正式冻结、生产替换、Git或最终接受；不操作goal |
| [2026-10-29 Round54审核](2026-10-29-codex-r54-adjudication.md) | 54项定向pytest通过；Windows主要材料通过；关闭重定向等及历史清单，费用和候选预检仍有本地项；拒绝PRECHECK_READY | 局部更新r48；停止维持轮询正确，已关闭项不返工；不授权费用、正式冻结、生产替换、Git或最终接受；不操作goal |
| [2026-10-29 e130/e131审核](2026-10-29-codex-e131-adjudication.md) | 58项定向测试通过；关闭usage留证/HTTPS主机/计划API路径/古籍方向；字节上界与默认manifest/语义/大运贯通仍有反例 | 局部更新r54，不把已实施说成未实施；仍PAID_SEND_NOT_READY / PRECHECK_NOT_READY，正式执行未授权，不操作goal |
| [2026-10-29 e132审核](2026-10-29-codex-e132-adjudication.md) | 64项定向测试通过；关闭默认manifest/原失败摘要/有效大运及计划一致性；剩余输入预留来源绑定和源义务/缺链/聚合入口 | 局部更新e131，选定完整窗口预留替代继续猜局部模板；不授权消费、冻结、生产替换、Git或最终验收，不操作goal |
| [2026-10-29 e133审核](2026-10-29-codex-e133-adjudication.md) | 67项定向测试通过；费用工程PASS，预算旧上界直接勘误；聚合与缺失源等关闭，候选仅余唯一性/有效绑定比较源两组 | 局部更新e132；不再列费用代码待办，支出与正式冻结仍未授权，外部及Git门保留，不操作goal |
| [2026-10-30 e134审核](2026-10-30-codex-e134-adjudication.md) | 查询唯一性、路径/SHA绑定通过，候选仅余比较角色完整probe校验；7引用匹配；18项通过/1环境失败如实分列 | 局部更新e133；预算v4认可、费用PASS延续；归因勘误，不将执行桩冒充可用；不授权费用/冻结/Git，不操作goal |
| [2026-10-30 e135审核](2026-10-30-codex-e135-adjudication.md) | 统一probe内容门通过，默认聚合正例及12个负例核证，PRECHECK_READY（仅预检）；23项通过/1环境失败分列 | 关闭e134最后缺口，保留环境与正式入口边界；费用工程PASS延续，不授权消费/冻结/生产替换/Git/最终验收，不操作goal |
| [2026-10-30 Round89交接确认](2026-10-30-codex-r89-handoff-review.md) | e135交接登记一致，停止无新信息轮询；仅文档核对，未复跑测试/全量哈希 | 不替代e135；C路径无需重复同范围批准，最终接受与Git权限分列，不新增执行授权或代码待办 |
| [2026-10-31 e136审核](2026-10-31-codex-e136-adjudication.md) | 112次调用与账本核对通过；54项费用测试通过；质量统计勘误、默认产品请求与旁路差异、真实复用未覆盖 | R-P08-1部分完成，允许定向离线准备；不改全局MAX_TOKENS、不授权新批消费/冻结/生产替换/Git，整体NOT_ACCEPTED |
| [2026-10-27 归档与交接约定](decisions.md) | 本次用户要求落实为仓库规范、goal续接规则和本索引 | 仅改变记录/读取流程，不改变技术验收、权限或目标状态 |

配套复核证据：[v4.1门禁输入契约复核](2026-10-27-codex-v41-gate-review.md)、[Phase8归因复核](2026-10-27-codex-r71-phase8-review.md)、[75项聚焦验证](codex-review-20261027-r71/focused.meta.json)、[哈希引用复核](codex-review-20261027-r71/index-hashes.json)、[20组样本清单](codex-review-20261027-r71/q6-20-groups.json)。配套材料不独立扩大主裁定的权限。

Round 77配套：[Phase8复核](2026-10-28-codex-r77-phase8-review.md)、[预算/Windows/P12执行材料复核](2026-10-28-codex-r77-execution-review.md)、[80项复验](codex-review-20261028-r77/focused.meta.json)、[v4.2行数据对比](codex-review-20261028-r77/v42-comparison.json)、[本轮SHA复核](codex-review-20261028-r77/index-hashes.json)。配套复核不代替主裁定或真实外部验收。

Round 81配套：[Phase8复核](2026-10-28-codex-r81-phase8-review.md)、[预算门复核](2026-10-28-codex-r81-budget-review.md)、[89项复验](codex-review-20261028-r81/focused.meta.json)。配套复核不扩大主裁定或代替外部验收。

Round 85配套：[预算门复核](2026-10-28-codex-r85-budget-review.md)、[Windows复核](2026-10-28-codex-r85-windows-review.md)、[105项复验](codex-review-20261028-r85/focused.meta.json)、[e114–e117哈希核对](codex-review-20261028-r85/e114-e117-hashes.json)。配套复核不代替主裁定或实际外部验收。

Round 96配套：[费用发送路径复核](2026-10-28-codex-r96-budget-review.md)、[Windows分项复核](2026-10-28-codex-r96-windows-review.md)、[121项复验](codex-review-20261028-r96/focused.meta.json)、[19个哈希引用核对](codex-review-20261028-r96/e118-e122-hashes.json)、[再冻结输入路径核对](codex-review-20261028-r96/plan-input-paths.json)。配套材料不扩大主裁定权限。

e124周期配套：[费用发送路径复核](2026-10-28-codex-e124-budget-review.md)、[Windows操作包v4复核](2026-10-28-codex-e124-windows-review.md)、[128项复验](codex-review-20261028-e124/focused.meta.json)、[10个哈希引用核对](codex-review-20261028-e124/artifact-hashes.json)、[对账接口审查](codex-review-20261028-e124/reconcile-interface.json)。范围设计认可不等于执行授权或最终验收。

Round48配套：[费用发送复核](2026-10-29-codex-r48-budget-review.md)、[Windows v5复核](2026-10-29-codex-r48-windows-review.md)、[Phase8执行器复核](2026-10-29-codex-r48-phase8-review.md)、[138项复验](codex-review-20261029-r48/focused.meta.json)、[7个哈希引用核对](codex-review-20261029-r48/artifact-hashes.json)。范围和探针首次失败记录见主裁定；分项材料不扩大权限或代替真实外部验收。

Round54配套：[费用复核](2026-10-29-codex-r54-budget-review.md)、[Windows v6复核](2026-10-29-codex-r54-windows-review.md)、[候选工具复核](2026-10-29-codex-r54-phase8-review.md)、[47项命令记录](codex-review-20261029-r54-budget/run-meta.json)、[7项与合成反例](codex-review-20261029-r54-phase8/review-results.json)、[6个哈希引用](codex-review-20261029-r54/artifact-hashes.json)。只做定向复核，不代替实机/真实provider或正式冻结授权。

e130/e131配套：[费用复核](2026-10-29-codex-e130-budget-review.md)、[候选工具复核](2026-10-29-codex-e131-phase8-review.md)、[50项命令记录](codex-review-20261029-e131-budget/run-meta.json)、[8项及合成反例](codex-review-20261029-e131-phase8/review-results.json)、[官方计数依据核对](codex-review-20261029-e131/official-token-basis.json)、[6个哈希引用](codex-review-20261029-e131/artifact-hashes.json)。不扩大权限，不代替真实费用、正式冻结或最终接受。

e132配套：[费用复核](2026-10-29-codex-e132-budget-review.md)、[候选复核](2026-10-29-codex-e132-phase8-review.md)、[50项及无网探针](codex-review-20261029-e132-budget/review-results.json)、[14项及默认格式反例](codex-review-20261029-e132-phase8/review-results.json)、[窗口依据](codex-review-20261029-e132/official-input-basis.json)、[8个哈希引用](codex-review-20261029-e132/artifact-hashes.json)。工程方案明确不构成USD50、凭据或正式冻结授权。

e133配套：[费用工程PASS复核](2026-10-29-codex-e133-budget-review.md)、[候选复核](2026-10-29-codex-e133-phase8-review.md)、[50项及16探针](codex-review-20261029-e133-budget/review-results.json)、[17项及默认v2反例](codex-review-20261029-e133-phase8/review-results.json)、[比较引用探针](codex-review-20261029-e133-phase8/reference-probes.json)、[8个哈希引用](codex-review-20261029-e133/artifact-hashes.json)。费用申请以主裁定§3勘误为现行附件，工程PASS不代替费用授权。

e134配套：[候选分项](2026-10-30-codex-e134-phase8-review.md)、[聚合正负例](codex-review-20261030-e134-phase8/review-results.json)、[测试与环境](codex-review-20261030-e134-phase8/pytest-meta.json)、[6个e134及预算v4引用](codex-review-20261030-e134/artifact-hashes.json)。只审核现有前置契约，不以已绑定SHA替代内容有效性，不代签外部验收。

e135配套：[统一内容门分项](2026-10-30-codex-e135-phase8-review.md)、[默认聚合正负例](codex-review-20261030-e135-gate/review-results.json)、[测试与环境](codex-review-20261030-e135-gate/pytest-meta.json)、[7个限定引用及源码绑定](codex-review-20261030-e135/artifact-hashes.json)。关闭原预检缺口，不把PRECHECK_READY外推为所有解释器就绪、正式入口可用或执行授权。

## e72当次续接摘要（历史，后续见最新裁定）

以下保留e72裁定当次的交接摘要，不是当前完成状态；已实施部分和新增缺口按上方Round 55–67裁定全文续接。本索引不重新宣告验收通过：

- **本地工作**：保留生产模型钟面一致性指标，同时恢复真实UTC指标；分别验证UTC/UT1/TT链；严格固定正式容差与必需来源；恢复相应测试意图；修正相关台账结论与历史README追加后的证据身份。
- **六官方冲突**：选C继续查权威原始资料及口径，维持PENDING_SOURCE_REVIEW；不按多实现同侧、午夜接近或签字直接改绿，不修改生产表/官方参考。
- **验证边界**：本轮裁定实测50项聚焦测试通过；未重算全4872天文根，未认定全量回归或完整软件通过。115个哈希引用中114匹配，e64隔离README追加导致1项漂移，详见裁定原件。
- **外部工作**：真实provider预算、干净Windows主流程与四边缘场景、P12真人试用和独立审核仍待验收；不以归档代签。

## 待审材料与证据（不构成批准）

- [e72六条冲突终核请求](r-p03-1-conflict-final-review-request.md)：已由2026-10-27裁定选择C，不能继续当作A/B/C尚未裁定。
- [原门语义请求](r-p03-1-gate-semantics-adjudication-request.md)：按2026-10-26裁定的区间比较及2026-10-27的UTC修正边界续接。
- [2026-10-27时钟探针](2026-10-27-codex-v3-clock-probe.json)、[聚焦验证命令与退出码](codex-review-20261027/focused.meta.json)、[哈希复核](codex-review-20261027/index-hashes.json)。
- [最终验收就绪矩阵](final-acceptance-readiness.md)是实施方材料，其中“仅剩外部”等归类受2026-10-27裁定纠正，不是最终交付接受记录。该文件已追加「勘误（2026-10-27，e75）」节。
- [v4 真实 UTC 勘误 e75](r-p03-1-v4-errata-20261027.md)：2026-10-27 裁定 §4 五项本地修正的实施结果与结论更正（e74 复算：测定期 0/3072 超差，预测期 323/1800 超差；分解残差 4.3e-5s；双链闭合 3.9e-5s；容差只收有限 120s；证据链逐行留证）。属实施方工程勘误，不是新的裁定，也不能据此关闭六条官方冲突或宣告验收。
- [R-P03-1 C 路径来源检索 e79](r-p03-1-c-path-source-search-20261027.md)：2026-10-27 裁定选 C 后的权威资料补核日志。FOUND：HKO 页面明示节气数据来自 HMNAO/USNO、时间为 UTC+8；HKO 时标 1904 起 GMT+8、1972 起 UTC。PARTIAL：HKO 网站 XML 仅当年+2 年（六年份 404）；NAOJ 暦要项机读仅 1946+。NOT_FOUND：HKO 历史节气勘误通告。结论：六条仍 PENDING_SOURCE_REVIEW，未改判、未关闭；日志末尾给出交给裁定人的最小请求。属实施方材料，不是新裁定。
- [HKO 在线历书日期级全量核对 e80](evidence/e80-hko-online-calendar-crosscheck.json)：1901–2100 共 4800 行日期核对，4794 一致、6 行不一致即六冲突、72 行（1899/1900/2101）无在线 PDF，解析错误 0。只覆盖日期一致性；六冲突维持 PENDING_SOURCE_REVIEW，属实施方材料，不是新裁定。
- [统一待裁定清单（Round 64 更新）](final-acceptance-readiness.md)：五项外部授权/验收要件的当前事实与本机证据链摘要（现行口径见该文件 §C 与文末「修订（2026-10-31，e148）」节）（六冲突补核 e79/e80/e81、模型预算 R-P08-1 系、干净 Windows R-P11-1/4、R-04/R-05 重建授权、P12/M3 验收）。属实施方汇总，不是新裁定。
- [C 路径量化汇总 e81](r-p03-1-c-path-consolidated-20261027.md)：六条冲突采官方日期所需偏移+712.6/+438.1/−59.5/−325.6/−382.1/+5.6 秒（max 11m52.6s），实算与表差 ≤59.5s、距午夜 ≤12min；结论为历史历表/取整口径差异形态，官方基线不可得故归因不下钻；六冲突维持 PENDING_SOURCE_REVIEW。属实施方材料，不是新裁定。

### Round 68 待审材料补充（2026-10-27）

- **e97**（`evidence/e97-solar-terms-v41-official-utc.json` + `e97-run.log`）：v4.1 全量验收——
  落实 r67 §2①–④；结果 declared_coverage_pass=True、323 覆盖外超差、六冲突 PENDING。
- **e98**（`r-p03-2-v41-errata-20261027.md`）：实施方工程勘误——撤回无页码 USNO 附注、
  修正 e94 元数据 U+0007、勘误 e74/e75 v4 声明。非新裁定，不能据此关闭六冲突或宣告验收。

### 2026-10-27（Round 70）待审材料追加（实施方产出，非裁定）

- `r-p08-1-budget-proposal-20261027.md`：R-P08-1 预算单草案（Q6 规模 212 次调用估算、费用公式、硬上限三选项、单一账本与完成判据）。性质=方案申请，未获授权不发生付费调用；需裁定硬上限/20 组清单/双路径/授权方式四项。
- `r-p11-clean-windows-operation-pack-20261027.md`：R-P11-1/R-P11-4 干净 Windows 操作包（r66 双安装器哈希、标准变体 Add/Remove 验证、三工具复跑判据、缺陷 vs 环境限制判读）。性质=外部执行手册；结论以干净机实测回传为准。
- 同轮 e100（v4.1 后工作树复验 75p/manifest ALL PASS/smoke verified）；e101 登记两文档与 `installer/frozen_battery.py`（由 .tmp/frozen_verify_e87.py 晋升，ruff 过）。

### 2026-10-27（Round 71）待审材料追加（实施方产出，非裁定）

- `r-p12-trial-review-pack-20261027.md`：P12/M3 真人评审材料包（三路参与者材料、主流程记录表、专业评审指引含六冲突引介、问题分级与冻结处理口径、独立审核包索引）。性质=待执行材料，需真实参与者回传记录；六冲突评审意见仅为用户裁定输入。e102 登记。

- **e106（Round 75）**：HKO 1912/1913/1979 PDF 原件核证——观测标注不存在，r67 §2⑤/r71 §4 要求的撤回已执行；六冲突维持 PENDING_SOURCE_REVIEW。

### Round 73–77 待审材料追加（实施方产出，非裁定）

- **e104（Round 73）**：`r71-phase8-candidate/` 候选链（candidate_kb_snapshot.db 12 表、live 自洽 59/59、冻结 vs 候选 53/59 恰 6 条语义差异、probe 双跑字节一致、19 项大运逐字段差异、candidate_manifest.json prepared/awaiting_review）。禁默认 main、未触碰冻结历史与生产 DB。
- **e105（Round 74）**：预算单修订 v2 收口 + 费用门离线 stub 三场景 PASS（上界 $37.50710784、超限拒启动、漂移硬停 $49.992）；**非执行授权**（paid_execution_authorized=false）。
- **e106（Round 75）**：HKO 1912/1913/1979 PDF 原件核证——观测标注不存在，r67 §2⑤/r71 §4 撤回已执行；六冲突维持 PENDING_SOURCE_REVIEW。
- **e107（Round 76）**：产品范围变更清单（46 modified + 409 untracked 分类；knowledge-base/solar_terms.json 单列 tracked_data_candidate_update，head 3624 键→work 4872 键）。提交授权的输入材料，不构成提交动作。
- **e108（Round 77）**：Round 75/76 文档变更后最终工作树适用回归——80 passed / manifest ALL PASS / smoke verified，全 exit 0。

### Round 78–81 待审材料追加（实施方产出，非裁定）

- **e109（Round 78）**：六查询语义核证——根因反转：类别「婚姻断诀→婚姻」迁移 commit `c6f3c570`（2026-05-28）早于冻结 commit `a06a3373`（2026-08-11），冻结时点 kb_snapshot.db 本身陈旧；六差异由单一类别改名机械解释；e99 归因②据此再勘误。
- **e110（Round 78）**：19 项起运差异独立节气依据逐项核证 19/19 与独立轨一致。
- **e111（Round 79）**：发送前门 `scripts/p081_budget_gate.py`（已付+未结算预留+下次最坏≤硬上限；80% PAUSE 需 confirm 留痕；缺 usage 顶格 estimated；孤儿保守；排他锁）+ 9 单元测试 + 端到端电池 4/4 PASS；预算单 v3（r77 §6.5 三处修正）。**非执行授权**（paid_execution_authorized=false）。
- **e112（Round 80）**：Windows A 轨补齐 14/14 PASS（安装后 exe 绑定/重启读取复用/备份恢复/真实两版升级 20261023→r66/卸载用户数据保留）；本机 -noreg，R-P11-1/4 仍外部。
- **e113（Round 81）**：收口电池 focused 89 passed + manifest ALL PASS + smoke exit 0；readiness 阻断集收缩为纯外部六项。
- 以上均为实施方产出，待下一轮独立审核复核；不构成验收通过证明，六冲突维持 PENDING_SOURCE_REVIEW。

### Round 82 待审材料追加（实施方产出，非裁定）

- **e114（Round 82）**：r81 §5① 候选输入身份补充表——三级区分（生成时登记/HEAD blob 可归属强推断/生成时未知如实标注）；manifest 缺失产物补列；不覆盖旧 manifest、不重建候选。执行缺口如实登记：source_db sha 首写尾段有误已按 manifest 原文逐字修正。
- 以上为实施方产出，待下一轮独立审核复核；不构成验收通过证明，六冲突维持 PENDING_SOURCE_REVIEW。

### Round 83 待审材料追加（实施方产出，非裁定）

- **e115（Round 83）**：r81 §5② 费用门修正——cancel(sent) 未知费用不释放、try_reserve 原子、nan/inf 拒绝、settle usage 字段完整才降预留、recover_stale_lock 显式确认恢复、BatchSendAdapter（transport 注入/串行排他/身份核对）；TDD 20 passed + 电池 7/7 PASS（S6 为真实 os._exit 崩溃子进程）；e111 四点勘误登记（tests 9/三份账本+事前拒绝/C 负例标注/归档脚本 ROOT），原件不改。非执行授权（paid_execution_authorized=false）。
- 以上为实施方产出，待下一轮独立审核复核；不构成验收通过证明，六冲突维持 PENDING_SOURCE_REVIEW。

### Round 84–85 待审材料追加（实施方产出，非裁定）

- **e116（Round 84）**：r81 §5③——a_track_verification.py 交付安全化（专用新 base 拒绝既有路径/输出限 base 内/越界清理拒绝；TDD 5 测试+CLI 负探针 exit 2）；A 轨人工操作包 §6 修订 v2（exe 身份/重启/备份恢复/两版升级，UAC/杀软先留证）。
- **e117（Round 85）**：收口电池 105 passed + manifest ALL PASS + smoke verified（PYTHONIOENCODING 假失败留痕更正）。
- 以上为实施方产出待独立审核复核；不构成验收通过证明，六冲突维持 PENDING_SOURCE_REVIEW。

- [e118](evidence/e118-r85-s3-send-path-battery.json)（Round 86，2026-10-28）r85 §3 发送路径边界电池 7/7（零 HTTP）+ 28 项单测——待审材料；不构成真实 provider 验收，不解除六冲突/预算授权等待。

- [e119](evidence/e119-a-track-main-entry-r85s4.log)（Round 87，2026-10-28）r85 §4 主入口安全化（13 单测+3 CLI 负探针+操作包 v3）——待审材料；A 轨验收判定仍待干净 Windows 实测。

- [e120](evidence/e120-post-r85-worktree-battery.log)（Round 88，2026-10-28）Round 86–87 变更后收口电池（121 passed/manifest/smoke 全 exit 0）——待审材料；不构成验收证明，六冲突维持 PENDING_SOURCE_REVIEW。

- [e121](r85-s2-refreeze-candidate-plan-20261028.md)（Round 89，2026-10-28）r85 §2 候选新版本具体方案（prepared/awaiting_authorization，只备不做）——待审材料；执行须用户明示授权，不构成验收证明。

- [e122](evidence/e122-full-suite-post-r91.log)（Round 92，2026-10-28）Round 68–91 变更后全量非 E2E 基线（2826 passed/4 failed/11 errors，failed=phase8 冻结链既有簇、errors=msys git 环境限定，新增产品回归=0）——待审材料；不构成验收证明，六冲突维持 PENDING_SOURCE_REVIEW。

- [e123](evidence/e123-r96-s2-send-path-battery.json)（Round 39，2026-10-28）r96 §2 费用门最小整改闭环（35 passed + e123 7/7 离线电池）——待审材料；不构成预算授权或验收证明。

- [操作包 v4](r-p11-clean-windows-operation-pack-20261027.md)（Round 40，2026-10-28）r96 §3 六项路径/判读修正（§8.1–8.6）——待审材料。

- [再冻结方案修订 v2](r85-s2-refreeze-candidate-plan-20261028.md)（Round 41，2026-10-28）r96 §4 四点修订（路径/范围/执行器/两权分取）——待审材料。

- [e124 收口电池](evidence/e124-post-r96-worktree-battery.log)（Round 42，2026-10-28）r96 周期最终工作树验证（focused 128+manifest+smoke）——待审材料。

- [操作包修订 v5](r-p11-clean-windows-operation-pack-20261027.md)（Round 43，2026-10-28）e124 §3 四处手册修正（§9.1–9.5）——待审材料。

- [e125 电池](evidence/e125-r124-s2-sender-battery.json)（Round 44，2026-10-28）e124 §2 三项（真实单次 HTTP/全字段上界/批停止）5/5 PASS——待审材料。

- [e126 预检报告](evidence/e126-refreeze-executor-precheck.json)（Round 45，2026-10-28）e124 §4 执行器离线预检 PASS（含 reconcile_interface_gap 登记）——待审材料。

- [e127 收口电池](evidence/e127-post-e124-cycle-battery.log)（Round 46，2026-10-28）e124 周期后最终工作树验证（focused 138 passed+manifest+smoke）——待审材料。

- [e128 电池](evidence/e128-r48-s2-gate-fixes-battery.json)（Round 52，2026-10-29）r48 §2 五项修复 5/5 PASS——待审材料。
- [操作包修订 v6](r-p11-clean-windows-operation-pack-20261027.md)（Round 52，2026-10-29）r48 §3 两处命令修正（§10.1–10.2）——待审材料。

- [e129 执行器 dry-run+预检](evidence/e129-refreeze-dry-run-real-inputs.json)（Round 53，2026-10-29）r48 §4 三缺口修复证据（含 e129-precheck-r48s4.json）——待审材料。

- [e130 电池](evidence/e130-r54-s2-battery.json)（Round 56，2026-10-29）r54 §2 三处收口（字节上界/usage 审计/endpoint 配对）5/5 PASS——待审材料。

- [e131 执行器语义预检+dry-run](evidence/e131-refreeze-dry-run-r54s4.json)（Round 57，2026-10-29）r54 §4 三组修复证据（含 e131-refreeze-semantic-precheck-r54s4.json）——待审材料。


- [e132 双证据](evidence/e132-refreeze-semantic-precheck-e131s4-full.json)（Round 58，2026-10-29）e131 周期四组缺口整改：计费输入界/manifest 集合拆分/语义复算/合成大运贯通+一致性，precheck+dry-run PASS——待审材料。


- [e133 三证据](evidence/e133-refreeze-precheck-e132s4-full.json)（Round 59，2026-10-29）e132 周期两组定向整改：完整窗口预留来源绑定（费用电池 9/9）+ 源义务绑定/dayun 缺链拒绝/_full_v2_checks 聚合入口——待审材料。


- [e134 三证据](evidence/e134-refreeze-precheck-e133s4-full.json)（Round 62，2026-10-29）e133 周期 §4.1/§4.2 定向修复：行/源 ID 唯一性 + 比较源绑定（7/7 反例矩阵含同目录与兄弟目录未绑定）——待审材料。费用输入界按 e133 §3 改列本地工程 PASS（付费未授权）。


- [e135 三证据](evidence/e135-refreeze-precheck-e134s3-full.json)（Round 71，2026-10-30）e134 §3 统一 probe 有效性门（`_probe_content_errors` 四处复用；电池 7/7 含三反例×两角色）——**已裁定（2026-10-30 [e135 裁定](2026-10-30-codex-e135-adjudication.md)）：REVIEW_PASSED / PRECHECK_READY（仅预检）**；登记见 status.md Round 74。

- [P081 P0 校准与三项待裁定](2026-10-30-p081-p0-usage-dimensions-request.md)（2026-10-30）1 次真实 DeepSeek 请求已发生（顶格计 1.39996032 USD、批停止）；待裁：A usage 维度扩展、B 输出上限 4000 截断、C 仅 DeepSeek 单路——执行请求，非裁定、不构成批准。

### P081 P0 待裁定项的处理（2026-10-30）

[e136 真实执行](evidence/p081-summary-final.json) 对应的 [P0 申请](2026-10-30-p081-p0-usage-dimensions-request.md) 已由用户当轮直接决定并执行，未走工程裁定通道：

- **A** usage 维度扩展：批准为派生不计费字段（计费仍取 prompt/completion tokens），加一致性断言，不符仍顶格停批；已补 4 项反例测试（54 passed）。
- **B** 输出上限：提高到 8000（实测仍 32/100 正文为空，已登记 known-limitations §6）。
- **C** Anthropic 分支：无凭据，记录为未执行而非通过。

工程侧不作为审核结论；本项不需重复裁定。

- [e136 裁定](2026-10-31-codex-e136-adjudication.md)（2026-10-31）DeepSeek 真实调用记账**核对通过**；产品质量与 M1 跨入口未通过；整体 NOT_ACCEPTED——已裁定（e137 为本轮勘误落地）。
- [flash-max 裁定](2026-10-31-codex-flash-max-adjudication.md)（2026-10-31）Flash + thinking enabled + 模型最大上下文/输出已实施并离线验证（86 passed）；新真实诊断批次须具名授权——已裁定（e137 计划待授权）。

- [e138 身份绑定证据](evidence/e138-r79-identity-binding.json)（Round 79，2026-10-31）e136 §5.2 本地项：product_binding 显式登记 + 响应漂移即停（exit 5），零外呼、87 passed——待审材料。

- [e139 M1 跨入口复用证据](evidence/e139-m1-cross-entry-reuse.json)（Round 80，2026-10-31）e136 §5.5 离线机制验证：同一 archive_id + 发布状态 + 聊天/页面/PDF 同源 + 无新增 provider 发送（18 passed）——待审材料。

- [e140 歌诀检索恒为空复现](evidence/e140-chat-kb-query-zero-hits.json)（Round 80b，2026-10-31）多词 FTS AND 语义致八主题零命中；R-14 登记，修复待授权——待审材料。

- [e141 形状门扩展](evidence/e141-gate-product-shape-extension.json)（Round 81，2026-10-31）验收请求键集=产品键集，仅 stream 差异显式登记；90 passed——待审材料。

- [e142 R-14 现状固化](evidence/e142-kb-query-semantics-pinning.json)（Round 82，2026-10-31）单词可检索/主题多词恒零/零命中不回落；xfail(strict) 修复门；未改产品——待审材料。

- [e143 R-14 三修法召回量化](evidence/e143-r14-fix-recall-matrix.json)（Round 83，2026-10-31）current 全 0；A/C 均 5/5；B 全 0；name 主题为 R-15 供给缺口；建议 C——待审材料。

- [e144 R-14 修法 C 执行前置分析](evidence/e144-r14-fix-plan-prepared.json)（Round 84，2026-10-31）prepared：改动面/代价/档案键影响/回归清单/回滚，待授权执行——待审材料。

- [e145 R-14 补丁预验证](evidence/e145-r14-patch-prevrified.json)（Round 85，2026-10-31）.tmp 副本上 7 主题 0→5、name 仍 0、单词路径不变；产品零改动——待审材料。

- [e146 诊断批离线彩排](evidence/e146-p081-diag-rehearsal.json)（Round 86，2026-10-31）runner 全流程零外呼 10 次 rc=0，分类/身份/额度实测——待审材料。

- [e147 已知限制校正](evidence/e147-known-limitations-refresh.json)（Round 87，2026-10-31）使用说明/已知限制四处更正（R-15、R-14 预验证、基线 2769、编号范围）——待审材料。

- [e149 聚焦回归](evidence/e149-post-r88-focused-regression.json)（Round 89，2026-10-31）248 passed / 1 xfailed / exit 0；零外呼——待审材料。

- [e150 使用说明](evidence/e150-quickstart-guide.json)（Round 90，2026-10-31）`docs/user/quickstart.md` 8 节 + README 入口；含 6 条事实核验与 1 处更正——待审材料。

- [e151 §11 矩阵与迁移记录](evidence/e151-goal11-matrix-and-migration-record.json)（Round 91，2026-10-31）11 项交付物对照（缺 1 项）+ 迁移/升级/备份恢复实测与未验分节——待审材料。

- [e152 载荷重建 r92](evidence/e152-r92-rebuild-and-verify.json)（Round 92，2026-10-31）R-16：清单补 deepseek_profile.py、载荷+双变体安装器重建、电池 11/11、安装循环 4/4——待审材料。

- [e153 产物新鲜度门禁](evidence/e153-release-freshness-guard.json)（Round 93，2026-10-31）verify_release_manifest 新增第 6 项：载荷不得早于运行时源码、清单声明 SHA 须等于实测；负例 exit 1 已验证。

- [e154 全量非 E2E 基线](evidence/e154-full-suite-baseline-r94.json)（Round 94，2026-10-31）2899 passed / 5 failed / 11 errors / 1 xfailed；失败全部归因已知残留（R-04/R-05、R-07、R-08）；Q7 已更新。

- [e155 R-08 根因定位](evidence/e155-r08-hf-hub-hang-diagnosis.json)（Round 95，2026-10-31）HF Hub 在线探测挂起 656.9s vs 离线 7.8s（81×）；test 层声明离线，单测 17.16s passed；全量复验待下次电池。

- [e156 全量复验](evidence/e156-full-suite-r96-r08-verified.json)（Round 96，2026-10-31）2900 passed / 4 failed / 11 errors；test_case_retrieval 不再失败；R-08 关闭；套件时长 -243.9s。

- [e157 校验器启发式定量](evidence/e157-validator-heuristics-report.json)（Round 97，2026-10-31）111 份真实输出：空正文 34 全阻断（正确）、非空 77 中 70 阻断（0.9091），其中 internal_contradiction 27 为旺衰词子串误报；修法待授权。

- [e158 校验器修法原型](evidence/e158-validator-fix-prototype.json)（Round 98，2026-10-31）.tmp 预验证：IC 27→6（-78%），blocked 70→64（主因为截断）；落地需授权+2 反例测试。

- [e159 台账自洽检查](evidence/e159-ledger-consistency-report.json)（Round 99，2026-10-31）`scripts/check_ledger_consistency.py` 74→0 issue；修引用与路径，不修结论。

- [e160 E2E 全绿](evidence/e160-e2e-playwright-report.json)（Round 100，2026-10-31）`-m e2e` 7 passed（真实 Chromium + 真服务）。

- [e161 台账检查器负例](evidence/e161-ledger-checker-negative-tests.json)（Round 101，2026-10-31）7 passed：缺 artifact/哈希不符/id 重复/悬空引用/非法阶段/坏链接均能报错。

- [e162 使用说明修正](evidence/e162-quickstart-max-tokens-precision.json)（Round 102，2026-10-31）BAZI_MAX_TOKENS 对 Flash 通道不生效，已注明覆盖关系。

- [e163 四门禁快照](evidence/e163-delivery-gates-snapshot.json)（Round 120，2026-10-31）smoke/manifest/台账/哈希审计全绿；附待授权与外部项清单。

- [e164 R-14 修法 C 落地](evidence/e164-r14-method-c-landed.json)（Round 121，2026-10-31）按 r120 §3 合同：逐词候选/稳定去重/(rank,rowid) 排序；10 fixture 测试 + 51 passed；真实库只读 7 主题 0→5；R-14 resolved、R-15 保留。

- [e165 校验器 r120 §4 修复](evidence/e165-validator-r120s4-fix.json)（Round 122，2026-10-31）111 份重放：矛盾 27→0、注入 1→0、截断 64→64（20 触顶/44 低于上限，finish_reason UNKNOWN）；解除 6、新增 0；回归 48 passed。

- [e166 诊断批执行准备离线闭环](evidence/e166-r120s5-diagnostic-offline.json)（Round 123，2026-10-31）双限额/80% 暂停/缺 usage 持久停批+授权续发/两轴记录/旁路等价登记；电池 8/8 PASS（零付费）；USD 8 仍未授权。

- [e167 r124 有界重建](evidence/e167-r124-rebuild-binding.json)（Round 124，2026-10-31）载荷 6f893bba…/安装器 std 27464036…、noreg 546b42ea…；manifest 绑定 r124 ALL PASS；冻结电池 11/11、安装循环 4/4；未签名、干净 Windows 未验。

- [e168 具名提交候选清单](evidence/e168-git-commit-candidates-report.json)（Round 125，2026-10-31）6050 条目分 7 组；排除审核输入 2014/运行残留 3275；tracked 数据 1 项待确认；未 add/commit/push。

- [e169 载荷内 R-14 运行时验证](evidence/e169-r124-bundle-kb-retrieval.json)（Round 126，2026-10-31）r124 载荷 `/api/kb/search` 多词=5（修复前 0）、单词=5 不变、取名=0（R-15）；零模型调用。

- [e170 r124 四边缘回退复跑](evidence/e170-r124-edge-and-rollback.json)（Round 127，2026-10-31）edge 16/16、rollback 16/16 均 PASS，绑定 r124 载荷 6f893bba…与 noreg 安装器 546b42ea…；干净 Windows/签名/HKCU 仍未验证。

- [e171 R-14 对 phase8 基线影响](evidence/e171-r14-impact-report.json)（Round 128，2026-10-31）59 条重放 mismatches=0、该集无空格多词查询→再冻结对照集仍有效；受影响面为 api_server 主题检索（7 主题 0→5、取名仍 0）；附 len(dict) 测量口径教训。

- [e172 阻断集校准与提交清单 v2](evidence/e172-git-commit-candidates-v2.json)（Round 129，2026-10-31）待授权收窄为诊断批/提交范围/残留清理；清单在清理 R126 残留后重算——待审材料。

- [e173 §11 交付物矩阵刷新](evidence/e173-goal11-matrix-refresh.json)（Round 130，2026-10-31）矩阵数字与版本对齐 r124；第 11 项仍缺——待审材料。

- [e174 载荷浏览器冒烟](evidence/e174-r124-packaged-browser-smoke.json)（Round 131，2026-10-31）r124 打包版 8/8（含弹窗真实打开）、零控制台错误、零模型调用——待审材料。

- [e175 产品变更后全量基线](evidence/e175-full-suite-post-product-changes.json)（Round 132，2026-10-31）2931 passed/4 failed/11 errors；失败与错误组成与 e156 一致，产品变更无新增回归——待审材料。

- [e176 质量门矩阵校准](evidence/e176-quality-gates-calibration.json)（Round 133，2026-10-31）Q1–Q8 与 S1–S10 按 §8 判据重写；更正 R2 已退役与 323 结论撤回——待审材料。

- [e177 S2/S4 稳定性用例](evidence/e177-s2-s4-stability-tests.json)（Round 134，2026-10-31）同义/反问/否定/换主题不复用+同文严格复用；10 并发 1 次生成、两进程 init_db 不崩——待审材料。

- [e178 S5 中断/崩溃/取消用例](evidence/e178-s5-interrupt-cancel-tests.json)（Round 135，2026-10-31）失败不发布+in-flight 释放可重试+过期接管+断开释放，4 passed——待审材料。

- [e179 S6 事实新增/撤回用例](evidence/e179-s6-fact-retraction-tests.json)（Round 136，2026-10-31）条件身份变化→另建档案、撤回→复原并复用、旧档案逐字段不变、撤回留痕与 404，2 passed——待审材料。

- [e180 S10 旁路隔离用例](evidence/e180-s10-bypass-isolation-tests.json)（Round 137，2026-10-31）只写自身目录、用户目录快照不变、产品库字节不变、账本仅本次，2 passed——待审材料。

- [e181 S9 证据三元用例](evidence/e181-s9-evidence-triple-tests.json)（Round 138，2026-10-31）判断↔证据一一对应、检索/规则集冻结、A–H 八组身份、chart_version 可回查，4 passed——待审材料。

- [e182 S8 维度影响面用例](evidence/e182-s8-dimension-scope-tests.json)（Round 139，2026-10-31）逐组 diff 断言五类变更的影响范围，5 passed——待审材料。

- [e183 S7 组合交错用例](evidence/e183-s7-interleaving-tests.json)（Round 140，2026-10-31）工具/导出零调用零档案、交错=顺序、跨命主不串档；3 passed——待审材料。

- [e184 S1 首发布校验用例](evidence/e184-s1-first-publish-validation-tests.json)（Round 141，2026-10-31）无正式版时先校验再发布；3 passed——待审材料。

- [e185 S9 证据状态三元用例](evidence/e185-s9-evidence-state-tests.json)（Round 142，2026-10-31）ok/empty/failed/conflict 四态冻结与提示；4 passed——待审材料。

- [e186 S3 多日复用用例](evidence/e186-s3-multiday-reuse-tests.json)（Round 143，2026-10-31）5 天前档案 + 新进程仍复用、时间戳不刷写、工具与档案可用；2 passed——待审材料。

- [e187 S7 报告渲染交错](evidence/e187-s7-analyze-interleave-tests.json)（Round 144，2026-10-31）渲染不改编档案/不新增版本/零调用、渲染后仍复用；2 passed——待审材料。

- [e188 S8 修订影响面](evidence/e188-s8-revision-scope-tests.json)（Round 145，2026-10-31）发布仅改 H_facts、chart_version 与 C_chart_content 不变；非法候选零副作用；2 passed——待审材料。

- [e189 S8 修订连载](evidence/e189-s8-revision-chain-tests.json)（Round 146，2026-10-31）v1→v2→v3 只累积 H_facts、旧版 superseded 正文不改、非 published 起点 409；2 passed——待审材料。

- [e190 S1 失败候选留存](evidence/e190-s1-failed-candidate-retention.json)（Round 147，2026-10-31）线性累加实测 3 次=3 行、正文保留；清理策略未定 → 新登记 R-17——待审材料。

- [e191 R-17 影响量化](evidence/e191-r17-growth-impact.json)（Round 148，2026-10-31）单行≈43 KB、1 万行≈410 MB、第 31 次起 429 拦截；清理策略待授权——待审材料。

- [e192 S8 真实年份段](evidence/e192-s8-year-segment-tests.json)（Round 149，2026-10-31）1900/1950/2000/2024：A/C 变、D/E/F/G/H 恒定；S8 改判已验证——待审材料。

- [e193 质量门交叉检查](evidence/e193-gates-crosscheck.json)（Round 150，2026-10-31）Q*/S* 引用存在性 + 已验证须有证据；负例 2 例、真实台账 PASS——待审材料。

- [e194 S10 补正 + 判据对照表](evidence/e194-s10-fix-and-stability-map.json)（Round 151，2026-10-31）S10 改判已验证(e180)、新增 stability-evidence-map（41 用例）、提交清单 v3——待审材料。

- [e195 全量基线](evidence/e195-full-suite-post-stability-tests.json)（Round 152，2026-10-31）2975 passed / 4 failed / 11 errors，新增 44 用例全过、失败组成不变——待审材料。

- [e196 引文字面完整性](evidence/e196-citation-integrity.json)（Round 153，2026-10-31）11310 条规则引文全部字面可查（missing=0）、章级 83.5%、133 条章名归属不准（R-18）——待审材料。

- [e197 校验器合成负例检出率](evidence/e197-validator-synthetic-defects.json)（Round 154，2026-10-31）注入/空/错日主 100%、截断 92.2%、自相矛盾仅 23.4% → 定位 R-19 主语归因缺口并加修复门——待审材料。

- [e198 待裁定事项备忘](2026-10-31-open-decisions-memo.md)（Round 155，2026-10-31）6 项待批 + 外部 5 项，一页决策材料（非授权）——待审材料。

- [e199 R-19 修复原型](evidence/e199-r19-fix-prototype.json)（Round 156，2026-10-31）合成矛盾 0/77→77/77、真实输出决策 0 变化；未应用到产品——待审材料。

- [e200 R-18 重新分类](evidence/e200-r18-reclassification.json)（Round 157，2026-10-31）133 条拆为 114 总论命名粒度 / 14 真错标 / 3 多章 / 2 待查——待审材料。

- [e201 R-18 修复提案](evidence/e201-r18-fix-proposal.json)（Round 158，2026-10-31）映射 114 + 章名修正 13 + 多章 6，章级 83.5%→≈99%，未应用——待审材料。

- [e202 检查器口径修复](evidence/e202-citation-checker-fixes.json)（Round 159，2026-10-31）raw_full 与 U+00B7 两处缺陷修复后重测：章级 83.5%→97.15%、真错标 13、literal_missing 0；新登记 R-20——待审材料。

- [e203 R-20 映射实测](evidence/e203-r20-ziping-mapping.json)（Round 160，2026-10-31）子平真诠 156 条逐章主导文件实测命中；raw 两套编次 + 3 处异常 → **未应用**，待人工确认——待审材料。

- [e204 决策备忘修订](evidence/e204-open-decisions-memo-r161.json)（Round 161，2026-10-31）六项待批 + R-20 专业确认项；R-18 数字更正为 97.15%/13 条——待审材料。

- [e205 五道门禁快照](evidence/e205-delivery-gates-r162.json)（Round 162，2026-10-31）smoke/manifest/台账自洽/审计 418/E2E 7 passed；首跑 GBK 假失败已复跑更正——待审材料。

- [e206 门禁环境防护](evidence/e206-smoke-env-guard.json)（Round 163，2026-10-31）verify_smoke 剔除 PYTHONIOENCODING/PYTHONUTF8，污染环境下仍 verified——待审材料。

- [e207 验证入口补跑](evidence/e207-verification-entrypoints.json)（Round 164，2026-10-31）verify_ci/skill_sync/runtime 全通过 + 刷新过期 claims 聚合（0 失败）——待审材料。

- [e208 已知限制补全](evidence/e208-known-limitations-defects.json)（Round 165，2026-10-31）known-limitations §7 基线 e195 + 新增 §8 四类缺陷——待审材料。

- [e209 Q2 holdout 盘点](evidence/e209-q2-holdout-inventory.json)（Round 166，2026-10-31）200 唯一 holdout、离线检索 top1 30.5%/top2 56.5%、无 LLM——待审材料。

- [e210 混合检索对照](evidence/e210-q2-hybrid-retrieval-comparison.json)（Round 167，2026-10-31）200 holdout 上 hybrid top1 39.5%/top2 68.5%，优于单路 30.5%/56.5%；零 LLM——待审材料。

- [e211 稠密分支未生效](evidence/e211-hybrid-dense-influence.json)（Round 168，2026-10-31）tfidf 与 MiniLM 在 200 holdout 上逐例一致 → R-21 + e210 归因更正——待审材料。

- [e212 R-21 加权原型](evidence/e212-r21-dense-weight-prototype.json)（Round 169，2026-10-31）稠密加权 dev 升/test 降，W 越大越差 → 简单加权不可行——待审材料。

- [e213 答案级下限](evidence/e213-q2-answer-level-lower-bound.json)（Round 170，2026-10-31）200 holdout 证据投票命中 39.5%，分领域 study 66.7%/unknown 32.9%；零 LLM——待审材料。

- [e214 Q2 泄漏审计](evidence/e214-q2-leakage-audit-and-clean-metrics.json)（Round 171，2026-10-31）200/200 holdout 在语料内；剔除后 top1 39.5%→28.5%；R-22 登记——待审材料。

- [e215 R-22 语料守卫](evidence/e215-r22-corpus-leakage-guard.json)（Round 172，2026-10-31）含 holdout 语料被拒（41/241）、干净语料指标与 e214 一致、3 单测——待审材料。

- [e216 干净口径答案级下限](evidence/e216-q2-answer-lower-bound-clean.json)（Round 173，2026-10-31）28.5%（57/200），较污染口径降 11pp；瓶颈在检索——待审材料。

- [e217 投票层信号检验](evidence/e217-q2-vote-signal-vs-chance.json)（Round 174，2026-10-31）选项排序与随机不可区分（p=0.25/0.83、χ²=2.96）——待审材料。

- [e218 R-23 投票缺陷修正](evidence/e218-r23-vote-fix.json)（Round 175，2026-10-31）186/200 首选恒 B → 修正后分布平衡、指标仍随机——待审材料。

- [e219 Q2 备选投票规则](evidence/e219-q2-alt-vote-rules.json)（Round 176，2026-10-31）四规则均随机（21.5%–25.5%）——待审材料。

- [e220 语料-答案覆盖对照](evidence/e220-q2-corpus-answer-coverage.json)（Round 177，2026-10-31）正确/错误选项覆盖度无差别（0.2238 vs 0.2208）——待审材料。

- [e221 决策备忘修订](evidence/e221-open-decisions-memo-r178.json)（Round 178，2026-10-31）7 项待批 + Q2 六步论证链——决策材料，非授权。

- [e222 清残 dry-run](evidence/e222-residue-cleanup-dryrun.json)（Round 179，2026-10-31）实测 3.6 GB、零删除、列出 .cache 禁区——待审材料。

- [e223 清残脚本](evidence/e223-cleanup-script-guarded.json)（Round 180，2026-10-31）默认 dry-run/禁区硬编码/5 项守卫测试；零删除——待审材料。

- [e225 清残脚本逃逸修复](evidence/e225-cleanup-escape-fix.json)（Round 182，2026-11-02）r181 §6.2 五类逃逸反例全部拒绝、6 passed、零删除——待审材料。

- [e226 Q2 分数量级合同](evidence/e226-q2-score-contract.json)（Round 183，2026-11-02）融合分/源分分字段、手算示例、撤回 e219/e220——待审材料。

- [e227 覆盖率合同重算](evidence/e227-q2-coverage-contract-recompute.json)（Round 184，2026-11-02）正确合同下指标饱和（194/200 相等）→ 旧结论不可复现；给出下一版设计——待审材料。

- [e228 判别性实验守门](evidence/e228-q2-evidence-discrimination-guard.json)（Round 185，2026-11-02）20 例守门不通过（n_ev 恒 3、cov 0.0125、exp_hit 0），不上全量——待审材料。

- [e229 词级召回实验（未完成）](evidence/e229-q2-recall-join-bug.json)（Round 186，2026-11-02）self-join bug + guard TypeError，无有效指标——待审材料。

- [e230 干净语料与 join 双根因](evidence/e230-q2-clean-corpus-and-join-diagnosis.json)（Round 187，2026-11-02）语料误筛 50 条 + 内部记录不能作原始 join；未产出指标——待审材料。

- [e231 Q2 分词缺陷根因](evidence/e231-q2-tokenizer-defect.json)（Round 188，2026-11-02）最长汉字串当 token → 覆盖率恒 0；e220/e227/e228/e229 数值全部失效——待审材料。

- [e232 Q2 bigram 首份测量](evidence/e232-q2-bigram-measurement.json)（Round 189，2026-11-02）opt_recall gold 0.2333/差 +0.0113/z=-1.571 不显著；exp_recall 退化——待审材料。

- [e233 Q2 语义层测量](evidence/e233-q2-semantic-measurement.json)（Round 190，2026-11-02）200 例 gold 0.2756/差 +0.0079/99正101负/z=-0.141 无信号；守门小样本为波动——待审材料。

- [e234 R-19 归因与截断修复](evidence/e234-r19-attribution-and-truncation-fix.json)（Round 191，2026-11-02）r181 §5 四点落地、strict xfail 转正、36 passed——待审材料。

- [e235 诊断批两项负例](evidence/e235-diag-preflight-two-negatives.json)（Round 192，2026-11-02）协议不完整停批 + 父账本 strict；7 passed——待审材料。

### Round 193 实施侧证据（2026-11-02 至 11-03，待审材料，非裁定）
> 本段由实施方维护，仅登记产出与自测事实；裁定以 [Round193 T1–T12](2026-11-03-codex-r193-adjudication.md) 与 [Round181](2026-11-02-codex-r181-adjudication.md) 为准。T11 为 e274 实测后新增的待裁定项。
- **T12（复用路径聊天面无结构化 claim，新）**：复用 done 无 `analysis_id`、`structured_summary` 仅 `{archive_reuse, archive_id, condition_key}`（e278 / R-25）。选项 A 复用 done 携带继承的冻结 claim / B 文档改判据（以 archive_id 为唯一权威）/ C 仅登记；建议 A。
- **T11（修订版档案缺检索快照，新）**：修订版 `evidence_json` 只有 `rule_set`、无 `knowledge_retrieval`（baseline 有 `state=ok`），`_archive_degraded` 对修订版恒为空（`_publish_revision_archive` api_server.py:2079 → `_publish_archive` api_server.py:1877 未传 retrieval），S9-1 对修订版不成立（e274）。选项 A 继承 baseline 快照 + `inherited_from` / B `state=reused_from` + `source_archive_id` / C 只写文档。 **实施状态（2026-11-03）**：T1/T2 落地时已按选项 A 实现——`_publish_revision_archive` 继承基版 `evidence_snapshot` 与 `knowledge_retrieval` 并用同一 claim 支撑门（api_server.py:2193-2199，e279）；R-24 已关闭（resolved_by=e279）；由 `tests/test_s9_claim_support.py:400`、`tests/test_q5_core_content_consistency.py:152` 覆盖。
- e236（Round 193，Q5 稳定与复用）按 r181 §3 重做 S1–S10 义务→精确断言映射（41 子句：27 C / 9 P / 5 G），补 S3 真进程复用（2 passed）与跨年不（无单文件条目，见 evidence-index）
- e237（Round 193，S1 失败候选留存（R-17））R-17 方案 B 增量去重：新增 payload_hash 快照表 + 逐次 attempt 表 + 读取兼容视图；隔离库原型 8 项全过（同载荷去重/读（无单文件条目，见 evidence-index）
- e238（Round 193，Q5 稳定与复用）S1–S10 稳定性义务补测 5 批 + 真进程/跨年 2 批全部落地：映射表 66 行 64C/1P/1G，P/G 从 14 降至 2（S9-2 语义支撑（无单文件条目，见 evidence-index）
- e239（Round 193，Q2 规则与证据）Q2 冻结 200 题为诊断/开发集并出 holdout 协议草案；实测仓库全部 benchmark/datasets/*.jsonl 合并去重后仅 111（无单文件条目，见 evidence-index）
- e240（Round 193，Q2 规则与依据）按 r181 §2.3 第 2–3 项交付 Q2 评测合同与手算 fixture：C1–C6 输入/评分合同逐条以代码行与 7 用例核实，手算两组候选排序证（无单文件条目，见 evidence-index）
- e241（Round 193，Q3 引文与章名）R-18 只读核证（r181 §7）：修好检查器两侧章名归一与 mismatch_but_in_book 双计后，13 条章名修正候选全部成立（目标章文件存（无单文件条目，见 evidence-index）
- e242（Round 193，Q7 工程可靠性 / P08 冻结链复核）Round 193 全量套件三次复跑（3029/8/11 → 3032/5/11 → 3033 passed/4 failed/11 errors）；新增 （无单文件条目，见 evidence-index）
- e243（Round 193，§11 交付包索引刷新）Round 193 收口：把 §11 交付物对照矩阵从 Round 130 刷新到当前口径（evidence-index 170→238、residues （无单文件条目，见 evidence-index）
- e244（Round 193，Q7 工程可靠性）Round 193 变更后的本地机械门禁复验：R193 新增/改动文件 ruff 0 错、全部被跟踪 *.py ruff 0 错、mypy 8 文件 0 错（无单文件条目，见 evidence-index）
- e245（Round 193，Q8 交付与试用）goal §9 的 e2e 入口复跑：`pytest tests/ -m e2e` → 7 passed / 3058 deselected / 32.30（无单文件条目，见 evidence-index）
- e246（Round 193，P01 排盘与验证入口 / Q1 / Q8）goal §9 其余验证入口复跑：release manifest 新鲜度门禁 FAIL（R-16 复发：载荷 2026-10-31 16:51:08 早于（无单文件条目，见 evidence-index）
- e247（Round 193，P12 真实试用 / Q8）新建 M3 真实试用执行方案 `m3-trial-plan.md`：2 名专业评审 + 3 名普通试用（不可 AI 补位）、知情同意与隐私最小化、会话脚本、（无单文件条目，见 evidence-index）
- e248（Round 193，P12 交付交接 / §11）刷新最终验收就绪矩阵：新增 §0 现行口径（243 证、48/17 残留、r124 新鲜度 FAIL、run_f 3033/4/11、T1–T8），重写交付（无单文件条目，见 evidence-index）
- e249（Round 193，P12 使用说明 / 交付物 8）使用说明补「升级与回滚（安装版）」一节：升级=新安装包覆盖安装、数据在 %LOCALAPPDATA%\XuanJiZi 不删；回滚=旧安装包覆盖、必要时用升（无单文件条目，见 evidence-index）
- e250（Round 193，P11 交付身份绑定）release-manifest 四个重复字段（payload_exe_sha256/bytes、test_variant_sha256/bytes）与磁盘（无单文件条目，见 evidence-index）
- e251（Round 193，P11 交付身份绑定）release-manifest 四个重复字段（payload_exe_sha256/bytes、test_variant_sha256/bytes）与磁盘（无单文件条目，见 evidence-index）
- e252（Round 193，P11 / 门禁硬化）release-manifest 身份门禁补查重复字段（payload_exe_*、test_variant_*）与实测一致，7 项回归测试钉住 e250 （无单文件条目，见 evidence-index）
- e253（Round 193，P00 交接 / 待裁定）R193 待裁定项决策简报：T1–T8 逐项建议选项、最小改动面、风险与依赖顺序（先 T3/T4/T5/T6 → 再 T1/T2 → 最后 T7/T8）；明（无单文件条目，见 evidence-index）
- e254（Round 193，P02 全量回归）门禁硬化（e252）后的全量非 E2E 回归 run_g：3040 passed / 4 failed / 11 errors（622.09s），失败与错误（无单文件条目，见 evidence-index）
- e255（Round 193，P02 交付面输入域）Q1 输入域实测：API 对超界年份/非法日期/越界时分/hour_unknown 全 422 且不落库，候选 13 窗口不落库；MCP bazi_paip（无单文件条目，见 evidence-index）
- e256（Round 193，P05 分析校验 / R-19）R-19 残余误拒修复：定语/引用预分析结论/讨论判定本身不再算日主旺衰断言；111 份真实输出重放 internal_contradiction 12→0（无单文件条目，见 evidence-index）
- e257（Round 193，Q7 全量回归 / 交付面稳定性）全量 run_j：3061 passed / 4 failed（恰为 4 个已知 P8）/ 0 error / 1055.09s；修掉我新增进程测试的端口 （无单文件条目，见 evidence-index）
- e258（Round 193，Q5/Q7 回归复验 + 交接材料刷新）e256 校验器改动后稳定性/Q1 回归复验 85 passed + 1 xfailed（两次一致）；就绪矩阵与交付物矩阵刷新（entries 253、T1（无单文件条目，见 evidence-index）
- e259（Round 193，台账自洽 / 交接可核）check_ledger_consistency.py 新增第 5 项不变量：acceptance 目录 Markdown 的 eNNN 引用不得悬空；负例（无单文件条目，见 evidence-index）
- e260（Round 193，Q4/Q8 口径核对）口径核对：Q8「8/8」是打包版 8 项检查、e245「7/7」是 7 条 pytest e2e（实测 collect 7 条，无缺失）；Q4 行数值刷新为（无单文件条目，见 evidence-index）
- e261（Round 193，Q2 离线评测合同（r181 §2.3 零外呼整改））按 r181 §2.3 第 2/3 条修 Q2 评测合同实现缺口 I1/I2/I4/I8（空选项不计覆盖与不占去重名额、跨选项去重改为与排列无关固定序、sh（无单文件条目，见 evidence-index）
- e262（Round 193，P00 门禁复验 / Q7）e261 改动后门禁复验：affected_tests 判定 FULL_SUITE；verify_smoke/verify_runtime 均 verifi（无单文件条目，见 evidence-index）
- e263（Round 193，Q2 语料独立性（T4 事实））按 q2-holdout-protocol 口径只读实测 17 个数据集：并集 5,196 例 / 111 位命主；3-gram Jaccard≥0.8 内（无单文件条目，见 evidence-index）
- e264（Round 193，P00 交接 / 待裁定）裁定台账更新：新增 T10（验收台账 `docs/acceptance/**` 全部未入版本控制，`git ls-files` = 0、未被 ignore；（无单文件条目，见 evidence-index）
- e265（Round 193，Q3 引用与事实 / T6 决策支持（只读 + 提案，未应用））Q3 复跑切成三段口径：逐字/书级 11310/11310=100%（literal_missing=0）；章级在 10,868 条有章可归中 10,855（无单文件条目，见 evidence-index）
- e266（Round 193，Q3 引用与事实 / R-18 只读候选（提案，未应用））紫平真诠 156 条规则章级归属只读反推：章文件 raw_01..raw_58 不含章名，检查器按名解析必然失败；按原文逐字命中反推得 20 个章名唯一确定（无单文件条目，见 evidence-index）
- e267（Round 193，T7 决策支持（r181 §10 选项 C 只读等价性验证））按当前引擎/KB 重生成 P8 两个冻结件并做字段级 diff：computability 58 项中 19 项不同、**全部是 dayun**，差异只在起（无单文件条目，见 evidence-index）
- e268（Round 193，P04 知识库/引文溯源（Q3））穷通宝鉴 115 个章文件里 4 个为 0 字节；这 4 章声明的 116 条规则原文 100% 命中对应总论文件（27/27、32/32、32/32、25（无单文件条目，见 evidence-index）
- e269（Round 193，P04 知识库/引文溯源（Q3 人工语义抽检））Q3 人工语义抽检包已备但未判定：可复现分层抽出 53 条（随机可定位 30、T6 别名依赖 10、T6 修正 13），原文逐字命中 53/53，verdi（无单文件条目，见 evidence-index）
- e270（Round 193，P07 校验器（Q4 人工真值））Q4/R-P07-2 人工判定抽检包已备但未判定：39 条（非空被拦 12 抽样测误拒、非空通过 21 全取测漏拒、空正文 6），verdict 留空；0.（无单文件条目，见 evidence-index）
- e271（Round 193，P00 交接 / 台账自洽）task-matrix.json 阶段 evidence 锚点与 evidence-index 按 phase 机械对齐：13 行共 219 条引用（去重 （无单文件条目，见 evidence-index）
- e272（Round 193，P00 交接 / 独立审核入口）新增 acceptance-verification-runbook.md：按「环境前置 → 台账自洽 → 命盘正确性 → 服务烟测 → 测试套件 → 交付（无单文件条目，见 evidence-index）
- e273（Round 193，P12 M3 试用材料）附录 C 合成样例实测可排盘（S1–S4）；修正 S2 口径（true_solar 分支不做经度校正、只演示子时换日），新增 S4 覆盖跨午夜回退（day_（无单文件条目，见 evidence-index）
- e274（Round 193，P09 质量与稳定性评测）Q5 第二子句新增可执行断言（核心==按绑定命盘重算、修订换措辞后核心不变、核心翻转被拒）；3 passed，合并 10 passed；同时登记新缺口 R-（无单文件条目，见 evidence-index）
- e275（Round 193，P02 交付面输入域）T9 裁定 A 落地：MCP 共用入口 fail-closed 1900–2100（含无效日期/时分），越界不计算不落库；原 xfail 转正式断言，31 （无单文件条目，见 evidence-index）
- e276（Round 193，P01/T10 归档准备）T10 只读盘点 2604 文件/54.0MB 四类划分、密钥 2 命中均误报、3 个大对象外置建议、三批次候选与提交前置；未做任何 Git 写操作。（无单文件条目，见 evidence-index）

## Round 112 实施进展：环境变量文档门（2026-11-16，e405）

- 新增 `scripts/check_env_docs.py` + `tests/test_env_docs_check.py`（10 passed）：六个对外模块用到的
  38 个环境变量必须在 README/`.env.example`/`docs/user` 中出现。
- 首跑抓出三个从未写入用户文档的变量：`BAZI_API_HOST`、`BAZI_RERANKER_MODEL`、
  `DEEPSEEK_REASONING_EFFORT`；已在 README 环境变量表补齐。
- 契约门新增 `readme.api_host`，claims 39 → 40；runbook 增 §21。
- README 与契约脚本改动导致的台账哈希过期，按具名修订补录 10 处
  （e78/e150/e369/e370/e375/e378/e380/e384/e404）。
- 本段为执行方记录与自测，未经独立复核；C8 未满足、R-27/R-28 仍 open、整体 NOT_ACCEPTED 不变。

## Round 113 实施进展：载荷会话鉴权修复的机械化核验（2026-11-16，e406）

- 新增 `scripts/verify_payload_auth_fix.py`：解 PyInstaller 归档、读 `api_server` 代码对象的常量与符号，
  检查前端 `auth.js`、`/api/auth/login|logout|status`、`_same_origin`、`BAZI_SESSION_TTL`；带扫描器自检。
- 对已发布 r126 实测：exe sha256 `491734fa…`（与交付身份一致），**6 项全缺**，`RESULT: FAIL (6 issue(s))`。
  C8「最终载荷包含修复后的验证」仍未满足，但判据从叙述变成可重跑命令。
- 测试 `tests/test_verify_payload_auth_fix.py` 5 passed；runbook 增 §22；矩阵 C8 行已更新为该判据。
- 本段为执行方记录与自测，未经独立复核；R-27 仍 open、R-28 仍 open、整体 NOT_ACCEPTED 不变。

## Round 114 实施进展：发布候选载荷一键核验链（2026-11-16，e407）

- 新增 `scripts/verify_release_candidate.py`：一次跑「清单时效 → C8 鉴权修复 → 载荷秘密扫描」，
  再输出载荷身份（658 文件 / 172,019,020 B / exe `491734fa…`），任一步失败即整体 FAIL。
- 对 r126 实测：`release_manifest` FAIL（R-16 载荷早于源码）、`payload_auth_fix` FAIL（6 项缺失）、
  `payload_secret_scan` PASS；报告 `evidence/e407-raw/release-candidate-r126.json`。
- 测试 7 passed；runbook 增 §23。重建后这一条命令即 C8 与发布前复核的统一入口。
- 本段为执行方记录与自测，未经独立复核；R-27/R-28 仍 open、整体 NOT_ACCEPTED 不变。

## Round 115 实施进展：环境门输入完整性 + 双层证据合同 v2 候选（2026-11-16，e408）

- 按 e405 裁定第 1 节补齐 env 门：六模块为必需输入，缺失/不可读/空/语法错误一律非零；
  报告区分 `modules_expected` 与 `modules_read`；测试 10→15 passed。
- 按裁定第 2/3/5 节新增 `scripts/evidence_snapshot.py`（v2 合同候选）：内容寻址快照、原子写入、
  当前清单校验、收据带 `checker_sha256`、并发发布会拒绝；离线测试 12 passed。
- 只读 dry-run 绑定 402 条台账 / 1,300 artifact：CURRENT_BYTES 1,298、DRIFTED 2（本轮改动的两个
  env 门文件）、UNRECOVERED 0；未创建快照库或当前清单，未迁移、未切换默认门禁。
- 本段为执行方记录与自测，未经独立复核；r126/C8、R-27/R-28 与全量暂停不变，整体 NOT_ACCEPTED。

## Round 116 实施进展：runbook 章节编号修复（2026-11-16，e409）

- 缺陷：`### 19.`/`### 20.` 掉成三级标题，导致 `## 21.` 出现两次（秘密泄漏扫描、环境变量文档门）。
- 修复：19/20 恢复二级，原 21–24 顺延为 22–25；内容未改。
- 门禁：`scripts/check_doc_citations.py` 新增编号唯一性/连续性检查（小数点小节豁免），测试 7→11 passed，
  现场 6 文档 / 105 引用 / 0 缺失 PASS。
- 本段为执行方记录与自测，未经独立复核；R-27/R-28 仍 open、整体 NOT_ACCEPTED 不变。

## Round 117 实施进展：证据快照迁移计划（2026-11-16，e410）

- 新增只读 `scripts/evidence_migration_plan.py`：404 条 / 1,315 artifact 分档为
  `PRISTINE 944 / REVISED 371 / MISSING 0`，`REVISED` 含 118 个路径（滚动文档与门禁脚本）。
- 计划 JSON 落 `evidence/e410-raw/migration-plan.json`；测试 8 passed（含 dict/list 修订形态）。
- 迁移与切换仍未执行，等具名授权；本段为执行方记录与自测，未经独立复核，NOT_ACCEPTED 不变。

## Round 118 实施进展：旧门与新合同并行对账（2026-11-16，e411）

- 新增只读 `scripts/evidence_reconcile.py`：405 条 / 1,321 artifact 逐条对账，
  `LEGACY_OK+PRISTINE` 945、`LEGACY_OK+REVISED` 376、`LEGACY_BROKEN` 0、`snapshot_missing` 0，
  旧门汇总同为 PASS。
- 报告 `evidence/e411-raw/reconcile.json`；测试 7 passed；runbook 增 §27。
- 未执行迁移与切换；本段为执行方记录与自测，未经独立复核，NOT_ACCEPTED 不变。

## Round 119 实施进展：待裁定事项汇总 v2（2026-11-17，e412）

- 新增 `2026-11-17-pending-decisions-memo.md`：在 v1（2026-11-07）基础上补两项新授权动作
  （台账迁移/切换、具名重建）与 R-28 方向、R-P03-1 时基，更新 R-27 现状，并列出其余数据/缺陷残差。
- 每条给「现状 / 需要决定 / 代价 / 未决前不得做」，全部指回证据 id；引用路径 15 个已确认存在。
- 本文件不作批准、不改验收状态；本段为执行方记录与自测，未经独立复核，NOT_ACCEPTED 不变。

## Round 120 实施进展：门禁自身的有界回归（2026-11-17，e413）

- 15 个与门禁/鉴权直接相关的测试文件 → **166 passed / 14.72 s**，无 failed/error；原始输出 `evidence/e413-raw/harness-regression.txt`。
- 目的：确认六轮新增的四个门禁脚本与 runbook 重编号没有破坏既有行为；全量套件仍按 2026-11-05 裁定冻结（基线 e323）。
- 本段是执行方自测记录，非独立复核，不改变 NOT_ACCEPTED。

## Round 121 实施进展：文档产物身份门（2026-11-17，e414）

- 新增 `scripts/check_doc_identity.py`：文档表格里的产物字节/SHA 与磁盘实际文件逐行比对，核不到任何行即 FAIL。
- 现场 PASS：4 份文档 / 5 行产物（r126 载荷、两个 r126 安装器、两个历史安装器）；节选哈希跳过。
- `tests/test_doc_identity_check.py` 9 passed；本段为执行方自测，不改变 NOT_ACCEPTED。

## Round 122 实施进展：R-27 重建作业书（2026-11-17，e415）

- 新增 `r27-rebuild-playbook.md`：从构建到台账登记的十步，含判据门槛、发布链、六处文案修改点与三处不得改的历史记录。
- 纳入 citation 门（现行文档 6→7 份，130 个引用 0 缺失）；`tests/test_doc_citations.py` 11 passed。
- 未执行任何构建；C8 与 R-27 状态不变，本段为执行方计划与自测，不改变 NOT_ACCEPTED。

## Round 123 实施进展：文档身份门按 e414 裁定修复（2026-11-17，e416）

- 三条误绿（畸形哈希被丢弃、当前节选被历史行掩盖、声明路径被同名文件顶替）已修；现行义务改由 `release-manifest.json` 具名产物驱动。
- 现场 PASS：5 行核验、1 个现行小节覆盖 3 项必备产物、历史节选 skipped=1；11 条测试全绿（含三条反例的端到端退出码断言）。
- 历史节选与当前覆盖分列统计，不再互相替代；本段为执行方自测，不改变 NOT_ACCEPTED。

## Round 128 实施进展

- **e421**：§28 有界回归清单与门禁测试集合对表（`scripts/check_runbook_regression_list.py`，`--check-count` 现场核对 303 passed）；清单补 7 个文件，16→22。

## Round 129 实施进展

- **e422**：一键门禁电池 `scripts/run_gate_battery.py`（13 门，12 pass + R-30 已知 FAIL，非 venv 拒绝运行）；§28 回归清单 22→23 文件、303→316 passed。

## Round 133 实施进展

- **e423**：台账覆盖门 `scripts/check_round_ledger_coverage.py`（417 条：正文点名 399 + 区间 1 + 缺口登记 18、missing 0）。
- 补第 65 批（e420–e422）与 `## 台账覆盖缺口（历史）` 小节（不补写过程叙述）；门禁电池 14 门；§28 回归 24 文件 / 327 passed。

## Round 134 实施进展

- **e424**：goal §11 矩阵门 `scripts/check_goal11_matrix.py`（11 行、状态词、缺口/实体义务、点名文件存在、
  `evidence/eNNN` 必须是台账 id）；抓出并修正两处真缺陷：第 1 行少一列、第 3 行「F1–F11 见 `evidence/e72`」不成立
  （e72 实为冲突终审请求，task-matrix 只有 P00–P12）→ 该行 `已具备`→`部分`，缺口记「F1–F11 完成矩阵缺失」。
- 电池 14→15 门；§28 回归 24→25 文件；矩阵现状 `已具备 5 / 部分 5 / 缺 1`。

### Round 135 实施进展

- 依据：`2026-11-17-codex-e423-adjudication.md`（§1 e423 勘误、§2 R-30 选项 A、§3 R-28 选项 B、§4 C8 候选构建许可）。
- e425：覆盖门解析/分母修正 + 9 条负例；现场 `exact=401 range_only=1 gap=18 overlap=1 missing=0`。
- e426：`BAZI_MCP_HOST` 默认 loopback，空值/非法拒绝，真实绑定核验；契约锚点同步。
- e427：R-30 DECLARED_GAP 声明；不断言恢复历史字节，不关闭 R-30。
- 未做：载荷重建（下一轮按 §4 前提执行）、正式发布、Git 写入。

### Round 136 实施进展

- 依据：`2026-11-17-codex-r135-build-failure-adjudication.md`（§3.1 失败必登记、§3.6 独立保全失败现场、§4 副作用前核验）。
- e428：r127 失败登记（`BUILD_FAILED_AT_COLLECT`，日志 `a744133f…`、顶层 exe `5c73f6bd…` 且覆盖前身份未知不加补造）；
  失败现场保全 `dist/preserved/r127-failed-20261117/`（8 件、逐文件核验一致、r126 保全目录未动）。
- e428：开工前置门 `scripts/check_build_preflight.py`（授权文件须含 build-id、保全自查、安装器身份空闲、
  build-id ≠ 现行身份、绝对路径/reparse/占用/workpath）；18 passed；以新裁定为授权时 PASS。
- 未做：r128 构建未提交、输出目录未清理、产品源码未改（`app.spec`/安装器修正属下一轮）、无全量、无 Git 写入。

### Round 137 实施进展（e429）

- 按裁定 §3.2 修 `app.spec` 搜索路径（不删 hiddenimports），新增 `check_packaging_inputs.py` + 10 条测试。
- 按裁定 §3.3/§3.4 改 `installer/build_installer.py` 与 `xuanjizi.iss`：每变体至多一次 iscc、失败不重试不清理、
  暂存与候选 manifest 批次专属且已存在即拒绝；新增 8 条测试并同步 `test_installer_t8_prerequisites.py`。
- 门禁电池 17 门、§28 29 文件 / 395 passed；r128 未提交，整体仍 NOT_ACCEPTED。

### Round 138 实施进展

- **r128 一次性候选构建成功**：授权 = `2026-11-17-codex-r135-build-failure-adjudication.md`；前置门 PASS(0)；
  `python -m PyInstaller -y --workpath build/r128 app.spec` 327 秒 exit 0；载荷 `263,230,562 B` / `387544ca…`，
  整目录 847 MB / 5,676 文件。
- **体积变化有据**：r126 PYZ 2,087 模块、七项 hiddenimports 全缺（torch/transformers/sklearn 亦缺）；
  r128 PYZ 8,836 模块、七项齐全。r126 交付载荷本来就缺这些功能模块。
- **新增 `check_payload_modules` 门**（r126 FAIL / r128 PASS，哨兵自检失败即退出码 2，9 passed）；
  **新增 `verify_candidate_runtime`**（C8 运行侧 10 项，6 passed）。
- **C8 运行侧 = `NOT_VERIFIED`**：三份独立载荷（r128 / 保全 r126 / 更早 r125）在本机均于 1.5–2 秒内以
  退出码 4294967295 退出且未创建 appdata，源码同法 2 秒内健康；2026-11-03 的 e305/e331 同法曾成功 →
  机器环境变化，非本次构建缺陷。
- 未构建安装器；未改产品代码；r126 保全目录、`e323` 基线、现行交付身份未动；整体仍 **NOT_ACCEPTED**。

### Round 140 实施进展（e431）

- 受理 `2026-11-18-codex-e429-adjudication.md`（6,835 B，审核材料 `codex-review-20261118-e429/`）。
- `scripts/check_packaging_inputs.py`：移除 `eval`，受限 AST 求值 + 绑定 spec 真实 `root`；测试 10→13。
- `installer/build_installer.py`：`main()` 全计划预检（setup/stage/**全部 manifest**），manifest 冲突退出码 6、零次 iscc；测试 8→10。
- r128 执行实况交接：`evidence/e431-raw/build-execution-record.json`（命令、exit 0、327 s、输入/输出身份、顶层 exe 同身份改写、额度 CONSUMED_ON_FIRST_CALL）。
- runbook §47/§48/§49；§28 预期用例数 410→415（`--check-count` 核对）。
- 状态：C8 运行侧 `NOT_VERIFIED`；R-27/R-28/R-30 未变；整体 **NOT_ACCEPTED**。

### Round 141 实施进展（e432）

- 环境阻塞根因：本机 `%TEMP%` 对当前令牌不可写 → PyInstaller 冻结程序 `Could not create temporary directory!`、退出码 -1。
- 修正：`scripts/verify_candidate_runtime.py` 重定向 `TEMP`/`TMP`/`LOCALAPPDATA`；`tests/test_verify_candidate_runtime.py` 7 passed。
- 现场：候选 r128 运行义务 11/11 通过；静态 C8 判据 6/6（e430）。
- 未变：安装器未构建、R-28/R-30 待裁、整体 NOT_ACCEPTED。

### Round 142 实施进展（e433）

- r128 两个新身份安装器各一次 iscc：default 372,717,150 B / `80a3c2c4…`、noreg 372,717,159 B / `8d4e0c13…`，未签名。
- 候选链：auth PASS、secret scan PASS（0 泄漏）、release_manifest FAIL（清单仍指向 r126，属发布动作未授权）。
- 待办：签名与分发、`release-manifest.json` 与打包清单的发布身份更新、C8 随发布复验。

### Round 143 实施进展（e434）

- r128 `noreg` 安装器隔离目录静默安装 rc=0，安装后 exe 与候选载荷同身份，运行义务 11/11 PASS。
- 副作用：HKCU 卸载键 0 匹配、无快捷方式；安装目录已清理，`default` 变体未安装验证。
- 修 `Candidate.stop()` 未清进程树导致的残留实例问题，测试 7→8 passed。
- 未变：未签名、未分发、release-manifest 仍指向 r126，整体 NOT_ACCEPTED。


### Round 144 实施进展

- e435：`delivery-package-checklist.md` 对到 r126 已发布 + r128 候选双身份；新增 `scripts/check_delivery_checklist.py`（结构 + 路径 + 证据 id + 双 SHA），
  `tests/test_delivery_checklist.py` 12 passed，runbook §52，电池 19 门（15 pass / 2 known-fail），§28 32 文件 / 429 passed。
- 期间收到 `2026-11-18-codex-e434-adjudication.md`：§1 要求 runbook §51 与 e434 结论追加「开始菜单条目被环境拒绝、不能归因 /NOICONS」等具名勘误；
  §2 要求运行脚本定向修正（进程所有权绑定、重启用仍有效 cookie、同源写绑定成功状态、补 Bearer/流式/PDF、明细不写 cookie 值）；§3 签名待证书、标准版干净机实测已批准待环境、发布身份切换暂缓。

### Round 145 实施进展

- e436：按 `2026-11-18-codex-e434-adjudication.md` 完成 §1 具名勘误（runbook §51、decisions Round 143）与 §2 运行验证脚本修正——
  进程按 Job Object 实例所有权清理、重启判据改用重登后的有效 cookie、同源写绑 200、补 Bearer/SSE/PDF、明细不含会话值、`NOT_VERIFIED` 不算通过；
  `tests/test_verify_candidate_runtime.py` 23 passed；r128 实测 16 PASS / 0 FAIL / 1 NOT_VERIFIED；runbook §53，§28 429→444 passed。
- 仍待：签名（等发布主体指定证书）、标准版干净机实测（已批准待环境）、发布身份切换（暂缓）。

### Round 146 实施进展

按 goal §11「Q1–Q8 与 S1–S10 原始证据索引」补一道可追性门：`scripts/check_qs_evidence_index.py` 要求两组判据各恰好一行、
每行引用台账内证据 id、被引用证据的产物在盘、行内证据路径存在；现场 `q_rows=8 s_rows=10 ids_checked=99 ids_unknown=0` PASS。
只核可追性，不判判据是否达标；整体仍 NOT_ACCEPTED。证据 `e437`。

### Round 147 实施进展

按 goal §11 补 **F1–F11 完成矩阵**（`f1-f11-completion-matrix.md`，11 行，`已有 4 / 部分 6 / 缺失 1`）与结构门
`scripts/check_f_completion_matrix.py`（行数/编号/状态词/分类合计/`已有`必引存在的测试/`部分`·`缺失`必写缺口/证据 id 在台账），
现场 `rows=11 tests_missing=0 ids_unknown=0` PASS；测试 15 passed，runbook §55，电池 21 门，§28 471 passed。
只核结构，不判判据达标；整体仍 NOT_ACCEPTED。证据 `e438`。

### Round 148 实施进展

- **e439**：goal §11 第 2 项身份清单落地——`scripts/build_identity_manifest.py` 合成 schema `xuanjizi.identity` v1 清单（5,981 文件 / `tree_sha256 b9b0ea00…`、依赖 155、提示词 7、安装器 4、r126 与 r128 双载荷身份、`credentials` 明写无批准凭据/无计费），`scripts/check_identity_manifest.py` 复算比对 PASS；测试 19 passed；runbook §56；电池 22 门。该项仍为「部分」（无锁文件/无凭据/工作树未提交）。
- **e440**：按 e438 裁定 §2 收窄 F 门放行面（严格状态词、真 `.py` 且在 `tests/` 内、两种证据写法、未知 id 明报），测试 15→21 passed/1 skipped；按 §3 勘误矩阵（F4/F11 降部分、F5 维持缺失并列相邻 S2、F7 删除已被 S10 证明的缺口、F10 细化），派生 **已有 2 / 部分 8 / 缺失 1**，交付包清单与 goal §11 矩阵同步。runbook §55/§57；§28 35 文件 497 passed。
- **未做**：F5 离线回归（§4 已批范围）尚未写；签名/干净机/发布身份切换按 e434 暂缓；整体仍 NOT_ACCEPTED。

### Round 149 实施进展

按 e438 裁定 §4 完成 F5 追问锚定：`/api/chat/stream` 可选 `archive_id`，命中后以档案绑定 `chart_version` 与冻结
旺衰/格局为准、不发布新档案、矛盾判断显式 `frozen_core_conflict`；`tests/test_f5_archive_followup.py` 11 passed。
矩阵 F5 由 `缺失` 升 `部分`（前端缺选择档案锚的交互、真实模型冲突未真调用），runbook §58，§28 36 文件 / 508 收集。
证据 `e441`。签名、干净机实测、发布身份切换仍按 e434 裁定暂缓；整体 NOT_ACCEPTED。

### Round 150 实施进展

按交付包清单第 7 行缺口补做 r126→r128 覆盖升级实测：隔离目录装 r126（660 文件、`491734fa…`）→ 建命盘 →
覆盖装 r128（5,679 文件、`387544ca…`、torch/transformers/knowledge-base 齐备）→ 旧命盘可见可读、`bazi_data.db`
仍一份，`RESULT: PASS`；记录入 `migration-upgrade-recovery-record-20261031.md` §3.1。runbook §59（含 Inno 需要
可写 TEMP、冻结程序需 `cwd`、端口走 `BAZI_API_PORT`、`__enter__` 失败自清进程树四个坑）；清单第 3 行 F5 升
`部分`、第 4 行证据 436 条。证据 `e442`。`default` 变体 / 干净机 / 升级回退未测；整体 NOT_ACCEPTED。

### Round 151 实施进展

新增 `scripts/check_goal11_requirements.py`：把 goal §11「至少提交」的 11 项要求与交付包清单第 2 列逐项对表
（规范化 `和/与`、`–/-`、空白、反引号、加粗），补上清单门「不读 goal 文件」的盲区。现场 11 对 11 PASS；
`tests/test_check_goal11_requirements.py` 12 passed。runbook §60；电池 23 门；§28 38 文件 / 525（实测
524 passed + 1 skipped）。证据 `e443`。清单 已有 4 / 部分 4 / 缺失 3 不变；整体仍 NOT_ACCEPTED。

### Round 152 实施进展（e444，2026-11-19）

- 依赖锁文件 `requirements-lock.txt`（154 条 pin）纳入身份清单 v2；`check_identity_manifest.py` 新增三条硬失败。
- 现场：锁 2,994 B / `56f8bda1…`；v2 清单 files=5982 / deps=155；比对 PASS；`tests/test_identity_manifest.py` 24 passed。
- 交付包清单第 2 行缺口改为「已锁但非可重建锁（无 `--require-hashes`）、无真实调用凭据与计费」。
- 未改产品代码、未构建、未外呼；C8、发布身份 r126、全量冻结基线 e323 不变。

### Round 153 实施进展（e445，2026-11-19）

- 新增 `tests/test_f4_condition_factors.py`（36 passed）：A–H 八组逐字段换 key、结构不变式、常量与验证策略参与、归一化等价。
- F1–F11 矩阵 F4 `部分`→`已有`；现存 `已有 3 / 部分 8 / 缺失 0`。
- §28 有界回归 39 文件 / 预期 566 passed；电池 23 门不变。
- 未改产品代码、未构建、未外呼；C8、发布身份 r126、全量冻结基线 e323 不变。

### Round 154 实施进展（e446，2026-11-19）

- 发现并登记 F11 缺口：反馈 `archive_id` 未校验命盘归属；新增 strict xfail 回归与残留 **R-31**（open，owner P12）。
- 矩阵 F11 缺口改写为指名 R-31；runbook §63；§28 40 文件 / 预期 569 passed。
- 未改产品代码、未构建、未外呼；C8、发布身份 r126、全量冻结基线 e323 不变。

### Round 155 实施进展（e447，2026-11-19）

- 按 e443 裁定 §1 加固 `check_goal11_requirements.py`（章节绑定 / 正好 11 项 / 唯一声明 / 表头白名单 / 空项），17 passed。
- 上一轮只改文档未登记：`e447` 在 runbook、F/goal 矩阵与 e136 `bytes_fixed_by` 里都是悬空引用；同批发现 runbook 追加后
  62 条历史条目哈希失效（64 FAIL）→ 新增 `scripts/refresh_rolling_hashes.py`，白名单内刷新、白名单外拒绝，出 JSON 收据。
- entries 442、水位线 442/e447；未改产品代码、未构建、未外呼；整体仍 NOT_ACCEPTED。
### Round 156 实施进展（e448，2026-11-19）

- 新增 `adjudication-request-20261119-r156.md`：现行待裁定口径全量版，取代 readiness 里 e148/e172 两节的待授权清单。
  六类裁定（A 提交推送 / B 诊断批 USD 8 / C 被跟踪数据修改与再冻结 / D Q2 范围 / E 最小源码修改 R-31·R-28·R-27 /
  F 发布身份与 stream=true）+ 六项外部资源（节气冲突源、干净 Windows、签名证书、Anthropic 凭据、真人试用、独立审核）。
- 每项写明「批准即做 / 拒绝即记」；执行方不自签，整体仍 NOT_ACCEPTED。证据 `e448`。

### Round 157 实施进展（e449，2026-11-19）

- 新增残留可问责门 `check_residue_accountability.py`（并集词表认异构字段 + `evidence_ids` 核对），17 passed，电池增为 24 门。
- 补齐 8 条 open 残留的 owner / 出口 / 证据锚（open 仍 21 条，未标已解决）；R-P11-4 引出台账缺失的 `e84`，记为勘误。
- 新增 `scripts/revise_artifact_hashes.py` 处理脚本 / JSON 的 26 处登记哈希失效；entries 444、水位线 444/e449。
- 未改产品代码、未构建、未外呼；整体仍 NOT_ACCEPTED。

### Round 158 实施进展（e450，2026-11-19）

- 发现电池覆盖漏口：`scripts/check_*.py` 27 个，`GATES` 只 24 个，citation_integrity / secret_leaks /
  secret_history 从未被任何一轮电池覆盖。
- 接入 citation（0.97 s）与 secret_history（19.89 s）；`SLOW_GATES` 声明 secret_leaks（170.53 s）+ `--include-slow`；
  新增 `undeclared_gates()` 覆盖守卫（磁盘有、两边都没声明 → FAIL）。
- `check_citation_integrity.py` 补 `RESULT:` 行；电池 **24 pass / 2 known-fail / 26 total**、覆盖 27 声明 / 0 未声明。
- 未改产品代码、未构建、未外呼、未提交；entries 445、水位线 445/e450；整体仍 NOT_ACCEPTED。
### Round 159 实施进展（e451，2026-11-19）

- Q/S 场景表完整性门 `scripts/check_qs_scenarios.py`（Q1–Q8、S1–S10、每 S 至少一条明细）→ 电池 27 门。
- `check_ledger_consistency.py` 的 Q 行漏检修复（18 行全查、0 条真违规）+ 用例。
- 第 5 个失败（文档写了 auth 三端点、flow 未跑）处置：flow 真跑 status/login/logout，
  撤销后旧 cookie 必须 401；stub 加 `logout_noop`。
- 全量套件：6 failed, 3897 passed, 13 skipped, 7 deselected, 2 xfailed, 2 warnings in 802.78s (0:13:22)（4 条 phase8 属 C 类；2 条 sanming 偶发，登记 R-33）。
- **自伤事故**：重建被误删的 8 个用例（非原字节），登记 R-32 待独立复核（runbook §70）。
- 仍需裁定：A 提交/推送、B 付费诊断批、C 被跟踪数据修改（含 phase8 4 条失败）、D Q2 范围、
  E 最小源码修改、F 发布身份与 `stream=true`。

### Round 160 实施进展（e452，2026-11-19）

- 新门 `scripts/check_quality_gate_citations.py`：Q/S 行点名的 `tests/…py`、`:LINE`、`::node`
  必须可解析（行号须落在测试函数体内，node 须可 collect）；接入电池 → 28 门。
- 现场 PASS（`citations=24 files=22 lines=4 nodes=1`），11 条隔离反例；runbook §73、status 第 90 批。
- 未改产品代码；整体 NOT_ACCEPTED，A–F 类待裁定项与外部 6 项缺口不变。

### Round 161 实施进展（e453，2026-11-19）

- 收紧门禁电池的 known-fail：必须声明并命中失败症状，残留号必须在 `residue-registry.json` 仍 open，
  否则按 FAIL 处理（不许「怎么坏都算合格」）。现场 26 pass / 2 known-fail / 28 total。
- runbook §74、status 第 91 批、`tests/test_gate_battery.py` 20 passed。
- 未改产品代码；整体 NOT_ACCEPTED，A–F 类待裁定项与外部 6 项缺口不变。

### Round 162 实施进展（e454，2026-11-19）

- 新门 `scripts/check_goal11_status_consistency.py`：§11 两项文档（matrix / checklist）逐项状态
  必须一致；分歧须在 `goal11-status-divergences.md` 具名并绑定仍 open 的残留。
- 现场发现 **R-34**：第 1 项（matrix 部分 vs checklist 已有）、第 10 项（matrix 已有 vs checklist 部分），
  两份合计均 4/6/1 却逐项不同；口径待裁定，未擅自改任一份。
- 22 passed；电池 29 门；runbook §75、status 第 92 批；未改产品代码；整体 NOT_ACCEPTED。

### Round 163 实施进展（e455，2026-11-19）

- 新门 `scripts/check_adjudication_request_facts.py`：核对 `adjudication-request-20261119-r156.md`
  第 1 节现状表与机读来源一致；首跑抓到 6 处过期数字（entries 442、残留 57/open 21、
  电池 23 门、最近工程轮 e447），已刷新为 449 / 60 / 24 / 29 门 27 pass / e454。
- 21 passed；电池 30 门；runbook §76、status 第 93 批；未改产品代码；整体 NOT_ACCEPTED。

### Round 164 实施进展（e456，2026-11-19）

- 新门 `scripts/check_state_write_receipts.py`：`state-write-receipts/` 154 份收据此前无人核读；
  现核结构、`final_acceptance=false`、`after_sha256` 必须落地（当前文件/台账/后续收据 before）、
  最后一份必须等于磁盘当前哈希、第 26 份起输入快照不得缺项。
- 现场 `noop=30 legacy_without_watermark=25 orphan_after=0` PASS；12 passed；电池 31 门；
  未改产品代码；整体 NOT_ACCEPTED。

### Round 165 实施进展（e457，2026-11-19）

- 新门 `scripts/check_evidence_citations.py`：13 份滚动文档里带扩展名的 `evidence/...` 引用，
  若文件存在必须在台账登记哈希（否则可被无声改写）；不存在的引用只计数不判失败。
- 现场 `citations=295 unregistered=30 unresolved=27`；**28 个文件**补登记；边界写进 e457 与 R-35
  （补登记只锚「从此不再漂移」，不证明当时内容）。
- 10 passed；电池 32 门；未改产品代码；整体 NOT_ACCEPTED。

### Round 166 实施进展（e458，2026-11-19）

- **裁定入口**：`2026-11-19-codex-e456-adjudication.md`（e458）。认可收据身份一致与 156 份 before 字节；
  指出收据门证明不了闭环，批准五处定向加固；R-34 按第 1 项「已有」/第 10 项「部分」结案；
  批准 R-31 最小修与 R-33 离线复现+定向修；F 的 `stream=true` 须离线隔离验证；R-32 维持 open 待复核表。
- **落地**：收据门重写（$`scripts/check_state_write_receipts.py`）+ 测试 20 passed；分桶报告
  registered=146 / successor=10 / disk=0 / unlanded=0 / interrupted=0。
- **R-34 结案**：矩阵第 1 项「已具备」、第 10 项「部分」，两份分歧撤销（原快照
  `evidence/e458-raw/goal11-status-divergences-before.md`），逐项一致性门 PASS。
- **执行偏离披露**：e451 的两次全量运行列为历史执行记录，基线继续 e323（runbook §79）。
- **仍未授权**：提交/推送、付费诊断批（USD 8）、被跟踪数据再冻结、Q2 阈值、r126→r128；
  签名与干净 Windows 外部待补。整体 **NOT_ACCEPTED**。

### Round 166 实施进展（e459，2026-11-19）

- 按 e458 §3-E 完成 **R-31** 最小修复：`api_save_feedback` 跨命盘档案 409 且不落库，档案缺 `chart_id` 亦 409。
- 验证：`tests/test_f11_feedback_archive_scope.py` strict xfail 转正例（4 passed）；三文件合并 11 passed / 1 skipped；
  隔离库 + 真实 HTTP 复核 `evidence/e459-raw/r31-flow.txt`（`RESULT: PASS`，feedback 仅 1 行且同盘）。
- R-31 结案（open 24→23）；F11 仍「部分」（回读定位未证明）。runbook §80、status 第 96 批。
- 未提交/推送/外呼/构建；整体 NOT_ACCEPTED。

### Round 167 实施进展（e460，2026-11-19）

- R-33 定向修：`_publish_dir()` 有界重试（6 次、递增退避、耗尽保留 staging 并抛原始 `PermissionError`，不用 `shutil.move` 回退）；`tests/test_sanming_publish_retry.py` 3 passed，相关 40 passed，原失败用例连跑 3 次 2 passed。
- R-32 复核表：`r32-reconstructed-tests-review.md`（8 项：原节点名 / 现节点及参数化 / 真实义务 / 正例 / 负例），明写不可证明「与原断言逐字等价」。
- 残留计数不变（61 / open 23）；R-32 收窄、R-33 仍 open（等连续 3 次全量 0 失败）；整体 NOT_ACCEPTED。

### Round 168 实施进展（e461，2026-11-19）

- 离线 SSE 核验脚本 `scripts/verify_sse_stream.py`：认证（401/登录/只带 cookie/登出）、事件形状（首 `tool`、末唯一 `done`、每帧可解析）、发布（analysis+archive）、复用（`reused=true` 且零模型调用）、终止错误（流内报告、不发布、账本 `failed`、可恢复）共 24 项全成立。
- 第 33 道门 `scripts/check_sse_evidence_binding.py`：收据 `candidate_sha256`（`api_server.py` + `claude_api.py`）必须等于当前字节，缺收据/收据 FAIL/声明出站网络都 FAIL。
- 电池 → 33 门 31 pass / 2 known-fail；r126→r128 仍暂缓；整体 NOT_ACCEPTED。

### Round 169 实施进展（e462，2026-11-19）

- `api-route-inventory.md`：81 条路由 → documented 9 / exercised 10 / gap 62。
- 第 34 道门 `scripts/check_api_route_inventory.py`：代码与清单双向一致、状态当场重算、gap 计数一致、重复行拒绝；测试 11 passed。
- 请求新增 **G 项**：62 条 gap 路由是否补文档 / 扩快速启动流 / 正式承认为内部接口。
- 整体 NOT_ACCEPTED。

### Round 170 实施进展（e463，2026-11-19）

- 新产物 `source-identity.json`：46 个产品面文件 sha256 + 合并身份 `04ddfec97dc257ed…`；生成器 `scripts/record_source_identity.py`。
- 第 35 道门 `scripts/check_source_identity.py`：文件集双向一致、逐字节比对、合并身份自洽、计数一致；`tests/test_source_identity.py` 9 passed；电池 35 门 33 pass / 2 known-fail。
- 实测：6 个功能模块（claude_api/bazi_calculator/data_store/archive_contract/report_to_pdf/analysis_conditions）在 457 条台账里从未登记字节身份。
- 整体 NOT_ACCEPTED。

### Round 171 实施进展（e464，2026-11-19）

- `verify_release_manifest.py` 纳入电池：现场 10 failure（载荷 263,230,562 B/5677 文件 vs 清单 62,011,457 B/658 文件；载荷早于 2026-11-19 源码改动）。
- 新增残留 **R-36**（open / high / P11 / blocks_delivery），症状绑定 `("载荷早于运行时源码", "bundle.exe_sha256 与实测载荷不符")`；电池 36 门 33 pass / 3 known-fail。
- 不重建（发布动作待 F 项授权）；整体 NOT_ACCEPTED。

### Round 172 实施进展（e465，2026-11-19）

- E2E 环境前提：`TEMP`/`TMP` 指向仓库内可写目录后 `tests/test_e2e.py` 7 passed（26.18 s）；全量套件 4,031 passed / 4 failed（phase8）/ 0 errors。
- `verify-scripts-inventory.md` + 第 36 道门 `check_verify_script_inventory.py`（17 个 verify 脚本归类，测试 10 passed）。
- `verify_spec_closure.py`（PyInstaller hiddenimports 闭包）补 `RESULT:` 行并进电池；电池 38 门 35 pass / 3 known-fail。
- R-33 记 2/3（sanming 两条连续两次未复现），仍 open。
- 整体 NOT_ACCEPTED。

### Round 173 实施进展（e466，2026-11-20）

按 `2026-11-20-codex-e465-adjudication.md` 落实三项定向修正：§88 时长勘误（23.72 s）、`check_verify_script_inventory.py` 改静态读 `GATES` 并补行级解析与双向一致（四组反例入测，10→14 passed）、`verify_spec_closure.py` 绑定 `knowledge-base/` 本地模块与七项必需声明（现行 spec PASS、删除副本 FAIL 13 项、新增 6 passed）。G(d) 首批三条读回路由接入真实业务流程（v1→v2、旧版逐字节不变、档案归属、缺档 404），补用户文档，`gap 62→58`，`tests/test_verify_quickstart_flow.py` 25 passed。未授权项未动，整体 NOT_ACCEPTED。

### Round 174 实施进展（e467，2026-11-20）

- 闭包门绑定唯一 `Analysis(...)`：无关调用携带 `hiddenimports` 不能再替身（`codex-review-20261120-e466/shadow-keyword.spec` 由 PASS 变 FAIL 2 项）；无/多 `Analysis`、非字面量一律「未核」FAIL。测试 10 passed。
- 阶段门补三个反例：额外阶段行（P13）、台账存在但未绑定该阶段的证据、非法 `phase` 值，均单独报错。测试 10 passed。
- 路由清单同源：依据列、底部 gap 明细、规模与汇总行全部机器绑定；现场 81 条 → documented 12 / exercised 11 / gap 58。测试 14 passed。
- 「逐字节相同」勘误为「结构化值相等」。未授权项未动，整体 NOT_ACCEPTED。
### Round 174 实施进展（e468，2026-11-20）

- 新增 `mcp-tool-inventory.md` 与 `scripts/check_mcp_tool_inventory.py`（电池第 40 门）；
  现场 `tools=10 documented=0 tested=10 gap=0`，测试 15 passed。
- 「用户文档对 MCP 面覆盖为 0」只登记为事实，是否纳入首版并入 G 类待裁定。
- 电池 40 门 / 37 pass / 3 known-fail；整体仍 NOT_ACCEPTED。

### Round 175 实施进展（e469，2026-11-20）

- `p01-p12-completion-matrix.md` 新增「交付阻断残留」列（P11：R-36、R-P11-6）；
  `scripts/check_phase_matrix.py` 独立重算该列，测试 14 passed。
- 未改 `task-matrix.json` 状态词、未关闭残留；整体仍 NOT_ACCEPTED。


### Round 176 实施进展（e470，2026-11-20）

- 发现：`desktop_app.py` 在 `tests/` 与 `scripts/` 里零引用——桌面交付形态的三块逻辑（基础路径、`start_server()`、健康检查与窗口参数）无人证明。
- 处置：`tests/test_desktop_app.py`（6 passed）+ 第 41 道门 `check_entry_point_coverage.py`（三个入口各需测试引用与文档入口）+ `entry-point-coverage.md` + 门测试 13 passed。
- 状态：电池 41 门；台账/文档状态/可问责/事实核对/§11/引用/路由/MCP/阶段矩阵/入口点等对表门 PASS。整体仍 NOT_ACCEPTED，未提交、未构建、未外呼。

### Round 177 实施进展（e471，2026-11-20）

- 发现：`static/`（桌面端与浏览器端实际界面）调用 17 处 `/api/...`，后端 81 条路由，两者从未被任何测试或门比对；改路径/换方法会静默 404/405。
- 处置：第 42 道门 `check_ui_contract.py`（调用点路径+方法 vs 路由表；HTML 本地资产存在性）+ 测试 11 passed；首版「字符窗口找 method」的假阳性已修为按配对括号取本次调用参数。
- 状态：电池 42 门；台账/文档状态/可问责/事实核对/§11/引用/路由/MCP/阶段矩阵/入口点等对表门 PASS。整体仍 NOT_ACCEPTED，未提交、未构建、未外呼。

### Round 178 实施进展（e472，2026-11-20）

- 按 e470 裁定修两项：端口必须来自配置的**可复现反例**（导入前注入 `BAZI_API_PORT=18123`，同一套断言对写死 `8000` 的副本必须失败；3 passed）；入口覆盖门**只认完整文件名**、跳过文档字符串与门自身夹具（17 passed；三文件合并 26 passed）。
- 措辞收窄：§94「桌面入口零引用」→「tests/ 与 scripts/ 无引用；`app.spec:9` 早有打包引用；本轮补行为断言」。
- 状态：对表门全 PASS、电池 42 门（39 pass / 3 known-fail）。未提交、未构建、未外呼；整体 NOT_ACCEPTED。

### Round 179 实施进展（e473，2026-11-20；2026-10-31 另有同名 Round 179）

- 缺口：界面登录路径（`static/js/auth.js`，R-27 修复主体）无任何测试，坏掉只表现为空白页。
- 处置：`tests/test_e2e_auth_login.py` 真机 4 条 **4 passed / 8.32 s**（覆盖层/错 key/正确 key 后可用且 key 不落浏览器存储/刷新免登录）。
- 变异：`credentials: 'omit'` → 1 failed；关 `initAuth` 主动检查 → 仍 4 passed（401 拦截兜底，两层冗余）。证据 `evidence/e473-raw/mutation-*.txt`，均字节还原。
- 状态：R-27 仍 open（等发布件带修复）；整体 NOT_ACCEPTED，未提交、未构建、未外呼。


### Round 180 实施进展（e474，2026-11-20）

- 发现真缺陷：`api_server.py` 静态挂载（:397）与页面模板（:515-541）用进程工作目录相对路径，非仓库根启动直接 `RuntimeError: Directory 'static' does not exist`。
- 影响面：打包桌面端 chdir 到 `bundle_resource_dir` 释放目录（含 templates/static/knowledge-base/prompts），不受影响；受影响的是 CLI/`uvicorn api_server:app` 启动。
- 处置：登记 R-37（open / medium / P10 / 不阻断）；未改产品源码（E 类需授权）。证据 `evidence/e474-raw/cwd-probe.txt`。
- 状态：残留 63 / open 25；整体 NOT_ACCEPTED，未提交、未构建、未外呼。


### Round 181 实施进展（e475，2026-11-20）

环境变量契约：7 个用户可调键未在 `.env.example` 记录（`BAZI_API_HOST`、`BAZI_RAG_SEMANTIC`、
`BAZI_RAG_SEMANTIC_WEIGHT`、`BAZI_RAG_STRUCTURED_WEIGHT`、`BAZI_RAG_VECTOR_WEIGHT`、`BAZI_RERANKER_MODEL`、
`DEEPSEEK_REASONING_EFFORT`）。已补记录并新增第 43 道门 `scripts/check_env_contract.py`（双向一致 + 包装形式识别），
测试 9 passed；详见 runbook §99。未授权项未动，整体 NOT_ACCEPTED。

### Round 182 实施进展（e476，2026-11-20）

P10 备份/恢复/导出补行为测试：`tests/test_backup_restore.py` 14 passed（一致性快照、恢复前自动备份、
四种坏输入不动当前库、下载/上传往返、导出 404）。电池仍 43 门。详见 runbook §100。整体 NOT_ACCEPTED。

### Round 183 实施进展（e477，2026-11-21）

修 P10 恢复缺陷：同秒两次 `restore_from` 复用回退副本文件名，第二次覆盖第一次（复现 COLLISION）→ 原子占位 + `-<n>` 后缀，
复现转 distinct；测试 14 → 16 passed，quickstart 流 PASS。登记 R-38（resolved）。并勘误 §100.1 关于既有覆盖的说法。见 runbook §101。

### Round 184 实施进展（e478，2026-11-21）

恢复动作原子性：`restore_from` 覆盖阶段直接写 DB_PATH，注入式中途失败后当前库被部分覆盖（登记 R-39，
open/medium/P10/不阻断）；`tests/test_backup_restore.py` 17 passed + 1 xfailed（strict）。详见 runbook §102。
整体 NOT_ACCEPTED。

### Round 185 实施进展（e479，2026-11-21）

依赖清单契约：新增第 44 道门 `scripts/check_requirements_contract.py`（产品导入 ↔ requirements.txt 双向一致，
13 条测试）；现场 `imports=13 deps=14 tooling=1`。生产清单里的 playwright 只被 scripts/tests 使用且注释不实，
登记 R-40（open/low/P11/不阻断，待授权移入 dev 清单）。详见 runbook §103。整体 NOT_ACCEPTED。
### Round 186 实施进展（e480，2026-11-21）

- PDF 正文抽取回退落地：四处因缺 `pdftotext` 而整段跳过的断言改用 `tests/_pdf_text.py`（pypdf 回退），
  四个文件 + 守门测试 **20 passed / 0 skipped**；runbook §104、status 第 117 批。

### Round 187 实施进展（e481，2026-11-21）

- 新增 `tests-skip-inventory.md` 与第 46 道门 `scripts/check_skip_inventory.py`：25 个跳过点逐条交代跳过条件与被跳过的义务；
  `no_alternative=14` 归到 R-41/R-42/R-43 三条新残留，`not_applicable=5` 写明前提。runbook §105、status 第 118 批。

### Round 188 实施进展（e482，2026-11-21）

- 新增第 47 道门 `scripts/check_gate_claim_consistency.py`：质量门清单里「某门禁脚本全过」的宣称必须与电池预期一致；
  据此把 Q8 的 `verify_release_manifest.py` **ALL PASS** 降级为「r126 时全过，e464 起按设计 FAIL（R-36）」。runbook §106、status 第 119 批。

### Round 189 实施进展（e483，2026-11-21）

- 新增第 48 道门 `scripts/check_protected_data.py`：受保护数据/金标准路径凡与 `HEAD` 不同必须在
  `protected-data-declarations.md` 具名，并绑定一条仍 open 的残留；陈旧声明/类型不符/残留已结案/被删除均 FAIL。
- 新增 `protected-data-declarations.md`（11 行，全部 `content`，统一挂 R-44）与残留 **R-44**。
- 现场 `protected=11 declared=11 content=11 eol=0` PASS；门测试 18 passed；电池 47 门 44 pass / 3 known-fail。
- 未改受保护数据与产品源码；C 类处置（恢复或重生成）待裁定。
### Round 190 实施进展（e484，2026-11-21）

- 新增第 49 道门 `scripts/check_limitation_disclosure.py`：`blocks_delivery` 的 open 残留必须在
  `limitation-disclosure-map.md` 各占一行，绑定 `docs/user/known-limitations.md` 的章节锚点与必现文字；
  锚点须存在且唯一、文字须在该节正文、映射未知或已结案残留算陈旧、重复行报错。
- 新增映射表 2 行；用户文档 §3 点名 R-P11-6，新增 §3.1 写清 R-36（载荷与清单不符、载荷早于源码、需具名授权重建）。
- 现场 `blocking_open=2 declared=2` PASS；门测试 16 passed；电池 48 门 45 pass / 3 known-fail。
- 未改产品源码；R-36 的重建与 r126→r128 切换仍等 F 类裁定。

### Round 191 实施进展（e485，2026-11-21）

- 新增第 50 道门 `scripts/check_user_doc_citations.py`：`docs/user/*.md` + `README.md` 的显式仓库路径引用
  必须存在（`evidence/` 相对验收目录，其余相对仓库根；`::symbol`、`--flag` 只核文件；省略号/通配/裸名/URL 不检）。
- 修 `docs/user/p11-packaging-checklist.md` 第 7 行的死引用（e336 证据文件名不存在）。
- 现场 `docs=5 tokens=42 evidence=12 repo=30 unresolved=0` PASS；门测试 10 passed；电池 49 门 46 pass / 3 known-fail。

### Round 192 实施进展（e486，2026-11-21）

- 新增第 51 道门 `scripts/check_env_defaults.py`：解析 `os.environ.get(key, <字面量>)` 与 `_env_*` 包装的默认值，
  与 `.env.example` 比对；占位豁免、非字面默认计入 `unchecked`。
- 修三处漂移：`BAZI_RATE_LIMITS`（补 `/api/auth/login:10,60`）、`BAZI_RATE_LIMIT_EXEMPT`（补 `/card,/api/card`）、
  `BAZI_RAG_VECTOR_MODE`（`chroma` → `auto`）。
- 现场 `keys=49 compared=43 unchecked=14` PASS；门测试 13 passed；电池 50 门 47 pass / 3 known-fail。

### Round 193 实施进展（e487，2026-11-21）

- 新增第 52 道门 `scripts/check_python_lint.py`：项目源码（git 清单 ∪ 根/`scripts/`/`tests/` 下的未跟踪 .py，
  剔除 `codex-review-*` 评审副本、`.tmp*` 与 ruff `extend-exclude`）跑仓库 ruff 基线，要求 0 错误；
  分批调用避免 Windows 命令行过长；现场 `files=687 errors=0`。
- 修 `tests/test_sanming_publish_retry.py` 的 F821（`real_replace` 未定义，未被 git 跟踪故 pre-commit 漏检）。
- 根目录临时脚本 `.tmp_e338_docs2.py` 移入 `.tmp/`；门测试 11 passed；电池 51 门 48 pass / 3 known-fail。

### Round 194 实施进展（e488，2026-11-21）

- 新增第 53 道门 `scripts/check_affected_tests_map.py`：`affected_tests.py` 映射的测试文件必须存在且每个
  至少收集到 1 个 pytest 节点（`--collect-only`），`FULL_SUITE` 外不得有未知标记，`NON_PYTEST_SCRIPTS`
  须存在、不与测试映射重叠、收集数为 0。
- 把 `tests/test_bingyao.py`、`tests/test_gejue_search.py` 从测试映射移入 `NON_PYTEST_SCRIPTS`
  （它们只有 `run()`，打印准确率并写报告，收集 0 节点）；登记残留 **R-45**。
- 现场 `tests=14 nodes=286` PASS；门测试 18 passed；电池 52 门 49 pass / 3 known-fail；残留 71 / open 32。

### Round 195 实施进展（e489，2026-11-21）

- 新增第 54 道门 `scripts/check_ci_steps.py`：解析 CI `run:` 块、核 `python <path>`/`--ignore=<path>` 存在、
  `ruff check .` 与 `mypy` 步骤存在、按 `mypy.ini` 真跑 mypy（未装报 unchecked）。
- 现场 `scripts=4 mypy=pass` PASS；门测试 11 passed；电池 53 门 50 pass / 3 known-fail。

### Round 196 实施进展（e490，2026-11-21）

- 歌诀检索：`tests/test_gejue_search.py` 拆出 `QUERIES`/`THRESHOLD`/`score()`/`meets_threshold()`，
  保留手动 JSON 报告；新增 `tests/test_gejue_retrieval_gate.py`（8 passed，实测 50/50 = 100%），
  并接入 `scripts/affected_tests.py` 的 `knowledge-base/` 映射。
- 病药：确认统计对象是案例预填 `self_consistent`（实测 93.8% < 95%），措辞更正为「样本标签汇总」，
  保持人工汇总、不升级为产品门。
- 映射门：`collect_counts` 补 pytest 返回码判据（rc 2/3/4 → FAIL 带诊断）、`check_static` 拒绝目录映射空列表；
  测试 18 → 22 passed。

### Round 197 实施进展（e491，2026-11-21）

- 新增第 55 道门 `scripts/check_ci_lint_scope.py`：真跑 `ruff check .`，按路径区分「评审副本」与「产品源码」；
  产品错逐条点名，仅有副本错时 FAIL 并指向 R-46。
- 现场：`errors=51 review=51 product=0`；新增残留 **R-46**（提交后 CI lint 会红）；电池条目为 `known-fail:R-46`
  并钉住症状「CI 的 ruff check . 会红」。
- 门测试 13 passed；未改 `ruff.toml` 与产品源码。

### Round 198 实施进展（e492，2026-11-21）

- 新增第 56 道门 `scripts/check_test_file_collection.py`：`tests/**/test_*.py` 全量与一次 `--collect-only`
  的实际收集数对照；零节点文件必须进 `ZERO_NODE_DECLARED`（带 reason + 挂 open 残留），
  并与 `affected_tests.py` 的 `NON_PYTEST_SCRIPTS` 双向对齐。
- 现场：`files=317 nodes=4353 zero_node=3 declared=3 non_pytest=2 residues=73` PASS；门测试 20 passed。
- 首跑抓到第三个零节点文件 `tests/test_consistency.py`（格局一致性 ≥90% 只有 `run()`，且运行会改写
  被跟踪的报告）→ 新增残留 **R-47**；电池 55 门 51 pass / 4 known-fail。
### Round 199 实施进展（e493，2026-11-21）

- 逐条核对 34 条 open 残留：**没有一条能在现有授权下关闭**（C 类改被跟踪数据、E 类改源码、B 类外呼、其余等外部资源）。
- 补 `adjudication-request-20261119-r156.md` **§2B**：r156 之后新出现的 7 项授权缺口
  （R-37、R-39、R-40、R-41、R-42、R-46、R-47）+ 20 条无 `phase` 残留的归属，逐行写「现状/需要什么裁定/批准后做什么」。
- 校正 `p01-p12-completion-matrix.md` 未归小节计数 17/18 → **20**（与 registry 无 `phase` open 残留一致）；
  `check_phase_matrix.py` 复跑 `phases=13 issues=0 PASS`。


### Round 200 实施进展（e494，2026-11-22）

- 用户对 §2B 四个问题全选「推荐」：包批准 E 类 4 项、`ruff.toml` 排除证据目录、R-45/R-47 转 pytest 断言、
  20 条无 `phase` 残留补字段（裁定文件 `2026-11-22-user-r199-four-approvals-adjudication.md`）。
- 落地：R-37（`BASE_DIR` 绝对路径）、R-39（staging + `os.replace`）、R-40（playwright 移 dev）、
  R-41（校验提示 + `BAZI_RAG` 注入）、R-46（`extend-exclude`）全部改完并各自有测试/门证据；
  7 条残留翻 resolved（`resolved_by=["e494"]`），20 条补 `phase`，未归小节删除。
- 现场：`check_phase_matrix.py phases=13 issues=0`、`check_test_file_collection.py files=318 nodes=4361
  zero_node=0`、`check_ci_lint_scope.py` 全树 0 error、SSE 24 项重采 PASS、合并 pytest 110 passed。
  registry `items=73 open=27 resolved=46`；`evidence/e494-raw/` 9 份原始输出。
- 仍未裁：R-42、R-27、R-28、A（提交推送）、B（USD 8 付费批）、C（再冻结+R-18）、D（Q2 范围）、
  F（r126→r128 发布身份）+ 外部六项。

### Round 201 实施进展（e495，2026-11-22）

- 复查 27 条 open 残留，只有 R-42 能在无新授权下用「取证据」推进：三条重解析点守卫实测 `..s`，
  **2 passed / 1 skipped**（junction 两条通过；`os.symlink` 那条因令牌不持有 `SeCreateSymbolicLinkPrivilege`、
  开发者模式未开启而跳过）。
- 订正旧前提「需管理员权限」：当前会话 `IsUserAnAdmin=1` 仍不能建符号链接，真实门槛是特权/开发者模式；
  R-42 条目四段文字、runbook §115 表格、§2B 待裁清单同步改正，并把下一步写成三选一裁定项。
- 本轮未改产品源码与测试代码。整体仍 **NOT_ACCEPTED**。

### Round 202 实施进展（e496，2026-11-23）

- 用户裁定 R-42 采用 (c)「junction 等价写法」；`tests/test_f_completion_matrix.py::test_resolved_outside_tests_rejected` 无符号链接特权时退化为目录 junction，守卫逻辑未改。
- 三条重解析点守卫现在全部真实执行：`3 passed`（无 skip）；R-42 以 `resolved_by=["e496"]` 关闭，残留 **open 26 / resolved 47**，阶段矩阵 P10 行同步。
- 电池仍为 55 门 **52 pass / 3 known-fail**、`RESULT: PASS`；未改产品源码、未提交未推送；整体 **NOT_ACCEPTED**。
### Round 203 实施进展（e497，2026-11-23）

- 复核 R-36：`scripts/verify_release_manifest.py` 现场 **11 failure**（e464 时 10）；新增一条为 R-41 接线引入的
  「运行时可达但未列入清单: `bazi_report_validator.py`」（`api_server.py:57` 模块级 import，`app.spec` 无需改）。
- 量化漂移：载荷构建于 2026-11-17 17:53:49，其后被改的运行时文件 4 个——`api_server.py`、`data_store.py`、
  `static/js/auth.js`、`static/js/api.js`；载荷 `387544ca16e9…`/263,230,562 B/5,677 文件 vs 清单
  `491734fa99c3…`/62,011,457 B/658 文件。
- 证据：[e497 载荷漂移与清单复核](evidence/e497-raw/release-manifest-verify.txt)、
  [载荷漂移表](evidence/e497-raw/payload-drift.txt)；处置见 runbook §121，结论已同步进待裁请求 §2 F 项。R-36 仍 open，
  重建需 F 项授权。
### Round 204 实施进展（e498，2026-11-23）

- 接 e497，量化 r128 候选体积构成：树 874,495,340 B / 5,677 文件，`_internal/torch` 378,445,842 B（2,317 文件）、
  `transformers` 46 MB、`onnxruntime` 35 MB、`sklearn` 13 MB、`matplotlib` 14 MB；ML 栈合计 505,681,480 B（57.8%）；
  `build/r128/app/Analysis-00.toc` 含 9,570 行 `torch`。
- 对照 r126（树 172,019,020 B / 658 文件、安装包 89,642,996 B）：r128 安装包 372,717,150 B，4.16×。根因未定位
  （源码引用均为函数级，缺 r128 spec 快照）。登记 **R-48**（open / release / medium / P11，不阻断功能正确性），
  体积口径并入 F 项二选一。
- 证据：[r128 载荷体积分解](evidence/e498-raw/payload-size-breakdown.txt)；处置见 runbook §122。
### Round 205 实施进展（e499，2026-11-23）

- 定位 R-48 根因：`app.spec` 的 `hiddenimports` 新增 `case_retrieval` → PyInstaller 分析函数体 `import chromadb` →
  `sentence_transformers` → `transformers` → `torch`；包体量 torch 0→360.9 MB、transformers 0→44.0 MB、
  onnxruntime 0→33.7 MB、sklearn 0→12.0 MB，合计 450.6 MB 差额全部来自训练栈。
- 运行时证明（`sys.meta_path` 拦截 5 个 ML 包）：`import api_server` 通过、`/api/health` 200、
  `CaseRetriever().chroma_available=False`（降级不崩）、`build_index()` → None、图表/分析模块可用，
  故 (b)「排除训练栈重建」在运行时可行。
- 证据：[xref 链](evidence/e499-raw/xref-chain.txt)、[app.spec diff](evidence/e499-raw/app-spec-diff.txt)、
  [包体量对照](evidence/e499-raw/r126-vs-r128-packages.txt)、[无训练栈运行时探针](evidence/e499-raw/no-ml-runtime-probe.txt)；
  处置见 runbook §123。
### Round 206 实施进展（e500，2026-11-23）

- 把 R-48 的体积问题拆成两个机制：①训练栈进 `_internal` 472.0 MB（PYZ 内另有训练栈纯 Python 模块 112.0 MB）；
  ②`EXE-00.toc` 与 `COLLECT-00.toc` 各含 4,874 行 `torch` —— `app.spec` 的 `EXE(...)` 缺 `exclude_binaries=True`，
  同一批二进制既进 exe 又进 `_internal`，exe 59.1 → 251.0 MB。
- 修好两处估算 874,495,340 − 494,916,753 − 201,219,105 ≈ 178,359,482 B（178 MB），与 r126 的 172 MB 同量级。
- 证据：[包级体量差分](evidence/e500-raw/package-size-delta.txt)、[PYZ 体积构成](evidence/e500-raw/pyz-composition.txt)、
  [重复打包计数](evidence/e500-raw/double-bundle.txt)；处置见 runbook §124。

### Round 207 实施进展（e501，2026-11-23）

- 对 r128 载荷做受控冒烟（`BAZI_DB_PATH`/`TEMP`/`TMP` 指到 `.tmp`，成功即 `taskkill /T /F`）：
  三次均返回 `/api/health` 200，耗时 15.1 / 16.1 / 20.8 s，清单缺失的 `VCRUNTIME140*.dll` 未致启动失败。
- 每次启动向 TEMP 解包 5,676 文件 / 611,264,778 B，已并入 R-48 的处置与验收口径（见 runbook §125）。
- 证据：`evidence/e501-raw/payload-smoke.txt`、`evidence/e501-raw/payload-smoke-probe.py`。

### Round 208 实施进展（e502，2026-11-23）

- 载荷 vs 源码排盘对照：三边界样本（1984-02-15、1999-12-31 23:45、2020-02-29 闰日）两侧 200 且去易变键后逐字段一致，两次运行同结论（runbook §126）。
- 载荷就绪耗时 16.7 / 17.6 / 18.6 s；载荷不含 11-17 之后的 R-31/R-37/R-39/R-41 修改，等价性只覆盖排盘。

### Round 209 实施进展（e503，2026-11-23）

- 复用 `verify_quickstart_flow.py` 打 r128 载荷：11/12 步通过（含鉴权、备份恢复、客户端解绑），第 12 步因进程退出超时。
- 根因：pywebview → pythonnet 无法解析 `Python.Runtime.Loader.Initialize`；源码与 `import clr` 同样失败，与载荷无关。
- 新登记 **R-49**（open/high/P11/blocks_delivery）；待裁请求新增 §2C 三选一；runbook §127。
### Round 210 实施进展（e504，2026-11-23）

- 载荷层跨重启一致性实测：`dist/XuanJiZi/XuanJiZi.exe`（2026-11-17 构建、263,230,562 B）隔离库建两份盘 →
  真杀进程 → 同库重启，`/api/charts`、`/data`、`/versions`、SQLite 行与五表计数**逐字段一致**，
  导出件唯一差异为 `exported_at`；`identical=True`、`blocking_diffs=[]`。
- 缺口如实标注：`analysis_archives=0`（需模型产出，未授权凭据），M1「同一份已发布结构化结论」仍未验证；
  桌面窗口（R-49）与安装器（R-P11-6）未测。
- 证据 `evidence/e504-raw/payload-restart-determinism.json` + 探针脚本；runbook §128；未改产品源码、未重建、未提交。
### Round 211 实施进展（e505，2026-11-23）

- 慢门 `check_secret_leaks.py`（`--include-slow`，5,059 文件）首次真跑：**FAIL**，抓到
  `evidence/e461-raw/sse-stream.json` 中的 `bazi_session=` 会话值（长度 43）。
- 修 `scripts/verify_sse_stream.py` 收据写法（`cookie_attrs=…HttpOnly… len=103`，不落值）+ 回归测试；
  重出收据 `candidate_sha256=6caa034abdb2…` 24 项全 ok；慢门复跑 **PASS（0 处泄漏）**，`check_sse_evidence_binding` PASS。
- 证据 `evidence/e505-raw/{secret-leaks-slow.txt, secret-leaks-after-fix.txt}`；runbook §129；未改产品源码、未重建、未提交。

### Round 212 实施进展（e506，2026-11-23）

- 载荷两条路径实测：`--server-only` 可用（`/api/health` 17.5 s ok，但每次启动仍解包 611,264,778 B）；
  无模型 key 时 `/api/chat/stream` 200 / 0.5 s 正常降级（`degraded="知识检索失败"`、`archive_id=null`）。
- 发现并登记 **R-50**（open/medium/P08/blocks_delivery=false）：降级文案的「身弱（日主占比0%）」是恒定值，
  `_generate_fallback` 用中文键读 pinyin 键的 `wuxing_stats`；待裁请求 §2B 已列该 E 类最小源码修改。
- 证据 `evidence/e506-raw/{payload-server-only-and-no-key-chat.json, wuxing-key-mismatch.txt}`；runbook §130；未改产品源码、未重建、未提交。

### Round 213 实施进展（e507，2026-11-23）

- R-50 触发面纠正：`_generate_fallback` 挂在 `api_server.py:3061` 的通用 `error` 分支上，不止「没配 key」；
  离线探针（替换 `_stream_claude` 为模拟 503 的 error 事件）复现出「身弱（日主占比0%）」，正确值 12.500%。
- 键名契约审计：`wuxing_stats`（pinyin）与 `knowledge-base/case_retrieval.py` 的 `wu_counts`（中文）两套键并存，
  `api_server.py:981`／`prompt_engine.py:140` 均两键兼容，只有 `_generate_fallback` 中文单读；
  同一字符串的「以获取四合出深度报告」错句已并入 R-50 `clear_when`。
- 证据 `evidence/e507-raw/{fallback-trigger.txt, fallback-trigger-probe.py}`；runbook §131；未改产品源码、未重建、未外呼、未提交。

### Round 214 实施进展（e508，2026-11-23）

- 按 Codex e506 裁定完成 R-50(b)、R-28(a)：`api_server.py` 降级文案改为「日主所属五行的计数占比」并按中文/拼音键只计一次、分母不明报「资料不足」；
  `mcp_server.py` 新增 `resolve_sse_host()`，非回环在监听前拒绝。
- 新测试 `tests/test_chat_fallback.py`（6）+ `tests/test_mcp_host.py`（11）= 17 passed；`check_env_docs`/`check_env_contract`/`check_requirements_contract` PASS。
- registry：R-50、R-28 resolved（`e508`）→ items 77 / open 28；矩阵 P08、P10 同步；证据 `evidence/e508-raw/`。

### Round 215 实施进展（e509，2026-11-23）

- 按裁定完成一次候选 `20261123r129`：`app.spec` 排除训练栈并修 onedir 重复收录，onedir 874,495,340 → 128,499,481 B、exe 263,230,562 → 18,484,968 B、安装器 372,717,150 → 46,730,417 B、冷启解包 611,264,778 → 0 B、就绪 15–21 s → 1.1 s。
- 载荷冒烟：health/chart/export/离线 SSE/PDF 全通过；发现 **R-51**（打包版 `/api/kb/search` 500，r128 亦复现），已登记为阻断交付并在 `docs/user/known-limitations.md` §4.4 披露。
- 证据 `evidence/e509-raw/{payload-r129-verify.txt, artifact-identities.txt, payload-r129-verify.py}`；未签名、未切 release-manifest、未发布、未提交。

### Round 216 实施进展（e510，2026-11-24）

- 用户批准「修 bazi_kb 的路径解析」后修 R-51：`knowledge-base/bazi_kb.py` 加 `_resolve_kb_dir()`，冻结版按 `sys._MEIPASS` 定位 `knowledge-base/`；
  `tests/test_bazi_kb_paths.py` 4 passed。
- 重建候选 `20261124r130` 并实测：`/api/kb/search` 200 / count=5、聊天流 `degraded` 为空、健康 2.5 s、冷启 TEMP 解包 0 B、PDF 227,160 B。
- registry：R-51 resolved（`e510`）→ items 77 / open 27；矩阵 P11 同步；`known-limitations.md` §4.4 改写；证据 `evidence/e510-raw/`。
### Round 217 实施进展（e511，2026-11-24）

- r130 候选静默安装实测（`/VERYSILENT` + `/DIR` 仓库内可写目录 + `/LOG`）：退出码 **4**，安装器回滚清空目录。
- 分界证据：`Successfully installed the file.` **660** 次，随后 Start Menu 目录与 `HKCU\...\Uninstall\{8F3D2A1B-...}_is1` 两处 `错误 5`（本会话写入面限制）。
- R-P11-6 更新（impact/progress/next_action + evidence_ids 加 e511）；M2 结论不变：需普通用户桌面会话或干净 Windows 主机（与 R-49 同源）。

### Round 218 实施进展（e512，2026-11-24）

- r130 的 noreg 变体静默安装 rc=0、661 文件 / 133,132,476 B，安装后 exe sha256 与 manifest 一致；默认变体仍为 rc=4（e511 记录），失败点定位到开始菜单目录与 HKCU 卸载键。
- 安装目录内的 exe 直接启动仍因 pythonnet/clr 失败，REST 只短暂可用后随进程退出；`--server-only` 下 health 1.0 s、检索 200（7 条）、排盘 200，冷启动 TEMP 0 B。
- R-49、R-P11-6 各追加 round 218 事实并保持 open；本次无新增构建、发布、预算或 Git 授权，整体仍 NOT_ACCEPTED。

### Round 219 实施进展（e513，2026-11-24）

- 对**已安装**的 r130（`.tmp/m2-noreg/installdir`）执行 `--server-only` 探针：PDF **223,302 B / 8 页 / 4 图 / 2 内嵌字体**（2.0 s、4.0 s），冷启 TEMP **0 B**。
- 离线聊天流 **967 B**、事件 `tool → reply×3 → done`、无 error；降级正文「日主所属五行的计数占比 **12.5%**（水 1 / 合计 8）」，无旺衰断语——R-50 的修复已在冻结产物内。
- 待裁请求 F 项补齐 e511（标准安装器 rc=4、660 条文件写出成功、卡在开始菜单与 HKCU 卸载键）、e512（noreg rc=0、661 文件、安装后 exe 哈希与 manifest 一致、双击仍 pythonnet 失败）、e513（安装后产物自证）三段。
- 证据 `evidence/e513-raw/`；runbook §137。未改产品源码、未重建、未外呼、未提交；整体仍 NOT_ACCEPTED。

### Round 220 实施进展（e514，2026-11-24）

- 对 r130 noreg 变体实测「安装→卸载」回路：安装 rc=0 / 4.6 s / 661 文件 / 133,134,034 B（含卸载器两件），
  卸载 rc=0 / 0.5 s、安装目录整体删除；真实用户资料 `%LOCALAPPDATA%\XuanJiZi` 815 文件 / 73,415,926 B 与
  `bazi_data.db` sha256 `edde5ef606d8d0b2…` 在安装前后、卸载前后**三次采样完全一致**。
- 新登记 R-52（open/low/P11）：e512 那次安装目录里的 `unins000.exe`/`.dat` 后来不见了，原因未定位；
  同一构建全新安装会生成，故登记为观察而非缺陷。残留 78 条 / open 28。
- 边界：`/DIR` 覆盖安装 + 当前账号；default 变体（唯一有「应用和功能」入口的）在本会话装不上，留待 M2 机器。

### Round 221 实施进展（e515，2026-11-24）

- 对 R-52 做假设检验：全新安装后记录两个卸载器文件的字节与 sha256，`--server-only` 连跑两次（含 `POST /api/chart` 200），
  每次结束 `taskkill /T /F` 并等待 2 s 采样，两个文件的字节与 sha256 **完全不变**（661 文件 / 133,132,476 B）。
- 结论：程序运行不删除卸载器，R-52 的原因在产品进程之外；保持 open/low，`next_action` 改为在干净测试机上放置观察。
- 顺带记录：安装后 `--server-only` 首次就绪 2.6 s、第二次 1.0 s，库 282,624 B。残留仍 78 条 / open 28。
### Round 222 实施进展（e516，2026-11-24）

- 复跑默认变体 r130 安装：rc=4（可复现），唯一致命点是写 `HKCU\…\Uninstall\{8F3D2A1B-…}_is1` 时的 `RegCreateKeyEx 错误代码 5`；开始菜单建目录的两条错误 5 非致命。
- 同一会话最小探针：Python 建目录 / 建键 / 开 `KEY_WRITE` 全为 `WinError 5`；`reg.exe` 写同一键成功且值可被 Python 读回；Python 子进程令牌为 `Low Mandatory Level S-1-16-4096`。
- 结论：成因是调用方完整性级别（安装器 `PrivilegesRequired=lowest` 无提权清单，继承 Low），非 ACL / 非脚本 / 非构建产物。
- 影响：**M2「默认目录安装 + 快捷方式 + 重启读回 + 应用和功能卸载」仍无法在本会话产出回执**，需中等完整性桌面会话（与 R-49 同源）。
- 证据：`evidence/e516-raw/diagnosis-low-integrity.txt` + 6 份原始探针输出；runbook §140；R-P11-6 progress(round 222)。


### Round 223 实施进展（e517，2026-11-25）

第 154 批（e517）：定位 R-49 的 .NET 侧成因——`Assembly.LoadFrom` 同一字节在 G: 被判为远程位置而拒绝
（`0x80131515`，提示启用 `loadFromRemoteSources`），复制到 C: 本地卷后 `LOADFROM_OK` 并取到
`Python.Runtime.Loader`；排除卷类型/映射/Framework/位数/DLL 完整性。R-49 保持 open，`next_action` 收敛为
「干净机默认目录中等完整性安装一次，同时出 GUI 与 M2 回执」。证据 `evidence/e517-raw/`（4 份），
runbook §141、status 第 154 批、decisions Round 223 已写；台账 entries 512。
### Round 224 实施进展（e518）

- 门禁补强：`check_delivery_checklist.py` 现在核清单里的现状数字（条目数 / 最近条目 / 残留总数 / open 数 / 对表轮次）。
- 当场纠出 5 处漂移并改正；清单补记 r130 构建（未发布、未验收）。
- 台账 entries 513、残留 78 / open 28；电池与各门复核见证据 `evidence/e518-raw/`。
### Round 225 实施进展（e519）

- 干净 Windows 操作包 §9（v4）：传输物换成 r130 两安装器 + 随附 manifest；执行前提（普通交互账号/中等完整性、
  不在高位卷评估窗口、不改默认目录）、六步 A 轨、回执模板写清。
- `check_delivery_checklist.py` 增 `_pack_problems()`：只认 §9 表，核文件存在 + SHA-256 + manifest 一致；21 条单测。
- R-53 登记为 resolved（resolved_by=e519）；残留 79 / open 28。

### Round 226 实施进展（e520）

- **请求完整性成了机械件**：`check_adjudication_request_facts.py` 现在核三件事——§1 表格数字、每条 open 残留
  是否在请求中出现、水位线声明是否等于 `evidence-index-watermark.json`。
- **补上 5 条此前漏列的待裁项**：R-P07-2（词表未校准，需样本/标注人）、R-32（重建断言待独立复核）、
  R-33（需解冻全量套件，e465「全量暂停」未撤）、R-35（补登记证据待审核接受）、R-43（需 C 类授权补冻结数据）。
  每条都写了「批准后执行方会做什么」，但结论仍由裁定方给。
- **R-54 登记并关闭**（该轮修复），残留 80 / open 28；未关闭任何原有残留。

### Round 227 实施进展（e521）

- **每条 open 残留从此必须写清结案条件**：`check_residues.py` 加规则——`status=open` 时 `clear_when` 或
  `eliminate` 必须非空，否则 FAIL。审计时 28 条 open 里 2 条无任何结案条件（R-21、R-P07-2）。
- **两条补写的方式**：不替裁定方定阈值——R-21 写「先由 D 项（Q2 范围）裁定目标指标与目标值，再在未见年份实测达标」，
  R-P07-2 写「待 M3 抽样标注出误拒/漏拒曲线后由裁定方设阈值」。两条仍 open，只是「缺什么才能关」已上纸。
- **R-55 登记并关闭**（该轮修复），残留 81 / open 28；未关闭任何原有残留。

## Round 228 实施进展（e522）

M1 机制层实测：同输入同标识（`3db6298a23db`）、重启后 `/data`/`/versions`/`/export` 一致、`/versions/1` 可取回旧内容。
顺带复现并登记 R-56（`POST /api/charts/save` 部分载荷静默清空命盘并推进版本，E 类待授权修复）。
按 2026-11-25 裁定把 R-21 与 R-P07-2 的结案条件写进条目，并把电池口径统一为「56 项已声明 / 实跑 55 项（52 pass、3 known-fail）/ 1 项慢扫描未运行」。
整体仍 NOT_ACCEPTED。

### Round 228 实施进展（e523）

- 终评就绪文档正文手写「evidence-index.json 68 条」与实况 517 条相差 449，已改正为 517 条并改引已登记证据；M1 判定行改引 e22/e23 + e522 复测。
- `scripts/check_doc_state_claims.py` 增正文核对（正文声明必须等于机器状态），测试 64 passed，电池与 12 门全 PASS。
- R-57 登记为 resolved（e523）；entries 518、残留 83 / open 29、ledger 链接 282。

### Round 229 实施进展（e524）

- r130 `/openapi.json`：72 路径 / 76 操作；无参数 GET 15 个全 200（1.0–1.1 s 冷启）。
- R-51 受控复现：r128 / r129 各 3 次全 500（`no such table: gejue`），r130 各 3 次全 200（2764 B / 7 条）；
  库文件三者一致（757,760 B、15 表、`gejue` 976 行）→ 差异在冻结路径解析（`knowledge-base/bazi_kb.py:20-33`）。
- 新探针 `scripts/probe_frozen_kb_search.py` + 6 条单元测试（对 r129 判 FAIL，证明判据有区分力）。
- 证据 `evidence/e524-raw/`；台账条目 e524；残留总数不变（R-51 保持 resolved，`blocks_delivery` 仍 true）。
### Round 230 实施进展（e525）

- 新增载荷 PDF 内容比对探针 `scripts/probe_frozen_pdf_content.py`（判据：文本非空、排盘字齐、无反例文案）。
- r130 与 r128 均 PASS（223,302 B / 2,661 字 / 8 期望字）；同时纠正 R-50 的定位为聊天降级路径。
- 操作包 §9.4 第 4 步、§9.5 回执模板已加「内容比对」一栏。
- 证据：`evidence/e525-raw/`（probe-r130.txt、probe-r128.txt、content-compare.md、tests.txt、ruff-mypy.txt、gate-battery.txt 与收据）。

### Round 231 实施进展（e526）

- 范围：`scripts/probe_frozen_pdf_content.py` 增 `--birth` / `--matrix`；`tests/test_probe_frozen_pdf_content.py` 增 `parse_birth` 的 5 条用例。
- 结果：r130 与 r128 各 3/3 命盘 PASS（missing 0、forbidden_hit 0），三份 PDF 字节 223,302 / 227,277 / 228,760 互不相同；单测 13 passed，连清单门 34 passed；`ruff` / `mypy` 干净。
- 未决：仍需干净 Windows 实机（M2 + R-49）、模型凭据（M1 内容层）、M3 真人标注、证书签名、F 项发布身份与 A/B/C/D 授权。

### Round 232 实施进展（e527）

- 范围：仅测量，不改产品源码/探针/安装器。r130 载荷复制到两个路径变体，用 `scripts/probe_frozen_pdf_content.py --matrix` 与 `scripts/probe_frozen_kb_search.py` 作判据。
- 结果：`中文 目录 名/Program Files/...` 与 `a&b #1 dir/Program Files/...` 均 PASS（PDF 3/3，三份字节 223,302 / 227,277 / 228,760、字数 2,661 / 2,671 / 2,660；KB 检索 200、7 条、2764 B），与默认路径逐字相同。未发现新缺陷，残留仍 83 / open 29。
- 未决：仍需干净 Windows 实机（M2 + R-49）、模型凭据（M1 内容层）、M3 真人标注、证书签名、F 项发布身份与 A/B/C/D 授权。

### Round 232 实施进展（e527）

- 范围：载荷路径变体实测，不改产品、不重打包。
- 结果：变体 A（中文+空格）与 B（`&` + `#`）均 PASS，PDF 3/3 与 KB 检索均通过，字节/字数与默认路径逐字相同；未发现新缺陷。
- 未决：仍需实机 Windows（M2 + R-49）、模型凭据（M1 内容层）、M3 真人标注、证书签名、F 项与 A/B/C/D 授权。

### Round 233 实施进展（e528）

- 只读复算 4128 条 `tests/case_db.json`（按 `tests/build_case_db.py:18-36` 同路径），得到漂移矩阵：起运年龄 3610/3879、日柱 70、月柱 31、年柱 8、大运方向 8；缺字段 249/215 行。
- 登记 R-58（open、data-drift、medium、P12、blocks_delivery=false）：`clear_when` = 重建并证明与引擎一致，或在该文件内标注快照日期与可能过期字段；`next_action` = 重建受跟踪数据需用户明示。
- 我的两次测量错误（入口不同 3898 条、缺字段当漂移）已写进 `evidence/e528-raw/case-notes.md` 与 runbook 152.4。
- 证据：`evidence/e528-raw/case-db-drift.txt`、`case-notes.md`、`gate-battery.txt` 及本轮收据。

### Round 234 实施进展（e529）

- 新增 `scripts/probe_frozen_chart_parity.py`（`--payload`、`--ids`）与 `tests/test_probe_frozen_chart_parity.py`（6 条），比对载荷 `/api/chart` 与本进程 `compute_chart` 的四柱/日主/大运方向/起运年龄。
- r130 `PASS 5/5`、r128 `PASS 5/5`（SYS0000 / EDGE546 / RND608 / RND609 / EDGE545）。
- 新登记 **R-59**（中文地名的英文拼写静默降级）；R-58 `progress` 补第二因（生成路径 `calculate_four_pillars` 与交付入口不同）。
- 待裁：R-59 是否按 E 类最小源码修改（补英文别名 + 修正 `location_matched`）；R-58 仍待「重建 or 只标注」。

### Round 235 实施进展（e530）

- 全库扫描 `tests/case_db.json` 4128 行：`北京` 与 `Beijing` 差 18 日柱 / 18 日主 / 93 时柱。
- 默认值定位：REST `api_server.py:417`、`:675` 与 MCP `mcp_server.py:97`、`:157`、`:178` 全为 `"Beijing"`；桌面页固定 `北京`。
- `location_matched` 对 `Beijing` 4128/4128 报 `True` → 回执无法暴露未命中。
- R-59 的 `progress`/`next_action` 已按此更新；请求 §2F 补默认值事实；仍未改源码。

### Round 236 实施进展（e531）

- 载荷实测：省略 `location` == `Beijing`（4/4），与 `北京` 在 2/4 张盘上不同；证据 `evidence/e531-raw/`（5 份）。
- R-59 `progress` +1（round 236），状态仍 open，`next_action` 不变（等 E 类授权）；请求 §2F 未改（结论一致，只是从源码推断变成载荷实测）。
- 台账 entries 526、残留 85 / open 31。

### Round 237 实施进展（e532）

覆盖安装/卸载残留/卸载后重装三点受控实测（r130 noreg、`/DIR=.tmp/e532/app`）：覆盖安装 rc=0，逐文件比对只有 `unins000.dat` 变化；卸载 rc=0 但残留 `unins000.exe` 4,465,142 B，再卸载 rc=1；卸载后重装 rc=0。登记 **R-60**（open/low/P11/blocks_delivery=false），更正 e514「整目录删除」的表述，并把「安装后总字节跨次不可比」「用户资料 815→914 是载荷缓存」写进 runbook §157.5。证据 `evidence/e532-raw/`。

### Round 238 实施进展（e533）

- 复跑场景：r130 载荷两实例同库 / 硬杀 / 同端口再起。结论：库不坏、盘可读回、端口冲突明确退出。
- 未新开残留（本次未发现产品缺陷；三处失败是我的探针错误，已留档）。
- 台账：entries 528、残留 86 / open 32；证据 `evidence/e533-raw/`；runbook §158。

### Round 239 实施进展（e534）

- 写盘中杀进程：A 段单请求 40–320 ms（已晚于提交）、B 段 8 并发 5/10/15 ms（真正落在事务内）。库 integrity 全 ok、无半写行、重启后已提交的盘都在。
- 未新开残留；台账 entries 529、残留 86 / open 32；证据 `evidence/e534-raw/`；runbook §159。

### Round 240 实施进展（e535）

- PDF 生成中途被杀：无脏数据、可自愈（重跑 223,302 B）；被中断任务只回 404、TEMP 留 0 字节孤儿 → 登记 R-61（low）。
- 台账：entries 530、残留 87 / open 33；证据 `evidence/e535-raw/`；runbook §160。

### Round 241 实施进展（e536）

- 中文用户名/带空格用户目录：库、tmp、mpl-cache、释放资源均落在该目录内，排盘/导出/KB/PDF 全正常，integrity=ok。
- 未新开残留；台账 entries 531、残留 87 / open 33；证据 `evidence/e536-raw/`；runbook §161。

### Round 242 实施进展（e537）

- 超 260 字符用户目录（库 278 字符、资源释放最深 355 字符）：`LongPathsEnabled=1` 下排盘/导出/PDF 全正常，库只落一份。
- 未新开残留；回执明确标注「依赖系统长路径开关」，未在 `LongPathsEnabled=0` 环境实测。
- 台账 entries 532、残留 87 / open 33；证据 `evidence/e537-raw/`；runbook §162。

### Round 243 实施进展（e538）

- 用户数据目录不可写（`icacls /deny (W)`）：健康检查 60 s 未就绪、退出码 1、无对话框无日志，栈在 `desktop_app.py:34` → 登记 R-62（medium，待 E 类授权）。
- 台账：entries 533、残留 88 / open 34；证据 `evidence/e538-raw/`；runbook §163。

### Round 244 实施进展（e539）

- 安装目录只读（`icacls /deny (W)`）：healthy、排盘/导出/KB/PDF 全正常，安装目录 659 文件零变化，用户库落在 `%LOCALAPPDATA%`。
- 保留一次测量假象说明（deny ACE 下原地枚举不可信）；未新开残留。
- 台账 entries 534、残留 88 / open 34；证据 `evidence/e539-raw/`；runbook §164。

### Round 245 实施进展（e540）

- 模型服务不可达（base URL 指向本机关闭端口）：用户侧文案明确且 5.25 s 返回本地兜底；`done.degraded` 为空 → 登记 R-63（low，E 类候选）。
- 台账：entries 535、残留 89 / open 35；证据 `evidence/e540-raw/`；runbook §165。

### Round 246 实施进展（e541）

- 非法输入矩阵 11 例：9 例 422（消息可读）、无 5xx；`location=""` → 200（并入 R-59）、缺 gender → 200 且与 male 同盘 → 登记 R-64（low）。
- 台账：entries 536、残留 90 / open 36；证据 `evidence/e541-raw/`；runbook §166。

### Round 247 实施进展（e542）

- 三个并发 PDF：全部 done、下载 200，各自字节不同、内容归属正确（无串台）；TEMP 剩空目录并入 R-61。
- 未新开残留；台账 entries 537、残留 90 / open 36；证据 `evidence/e542-raw/`（含三份 PDF）；runbook §167。


### Round 248 实施进展（e543）

按 2026-11-26 Codex 裁定实施 R-64 与 R-56：

- `api_server.py`：新增 `ChartBirthInfo`（gender 必填、`^(male|female)$`），`/api/chart` 与 `/api/chart/candidates` 采用；`SaveChartRequest` 三字段改 Optional；`api_save_chart` 对无盘无数据返回 422 `incomplete_chart`，其余走部分更新。
- `data_store.py`：新增 `save_chart_partial()`（只覆盖显式提供的非空字段）。
- 测试：`tests/test_chart_input_contract.py` 14 条；`tests/test_api.py`、`tests/test_rate_limit.py` 8 处请求补 gender；顺带修掉 `tests/test_check_skip_inventory.py` 的子进程编码缺陷（15 passed）。
- 源码实测对照见 runbook §168.3；全量套件归因见 `evidence/e543-raw/fullsuite-triage.md`。
- R-64、R-56 状态 → resolved（`resolved_by ["e543"]`），残留 open 36 → 34。
- 未做：构建、签名、提交、安装版复验（r130 仍是旧契约）。
### Round 249 实施进展（e544）

- R-59 实施（源码）：48 条别名归一、`LOCATION_NOT_PROVIDED` 哨兵、回执新增 7 个字段、`location_matched` 仅真命中为真；API/MCP 的 `location` 默认值 `"Beijing"` → `None`。
- 实测：`Beijing`/`北京` 四柱相同（边界盘 乙亥 丁亥）；未提供 → `not_provided` 且 adj 仍 +2；`Atlantis` → `unrecognized`、0 分钟。
- 新增 `tests/test_location_aliases.py` 18 条；相关回归 154 passed；ruff 干净；mypy 唯一报错为修前既有（`git show HEAD` 复跑确认）。
- R-59 → resolved（`resolved_by ["e544"]`），残留 open 34 → 33；证据 `evidence/e544-raw/`。
- 未做：构建、签名、提交、安装版复验。
### Round 250 实施进展（e545）

- 裁定依据：`2026-11-26-codex-e541-adjudication.md` 中 R-63 段（模型失败写 `done.degraded` 并保留检索失败原因）。
- 实施：`api_server.py` 聊天流 / 档案追问 / 档案修订三条流的降级原因落进 `done.degraded`；新增 3 条测试。
- 回执：`evidence/e545-raw/`（`live-degrade.txt`、`before-after.md`、`tests.txt`、`ruff.txt`、`sse-stream.json`、`sse-verify.txt`、`gate-battery.txt`）。
- 残留：R-63 → resolved；residues 90 / open 32；entries 540。
- 未做（等新构建）：对安装后的产物复验同一场景。
### Round 251 实施进展（e546）

- 裁定依据：`2026-11-26-codex-e541-adjudication.md` 中 R-62 段（冻结版启动错误提示含路径与建议）。
- 实施：`user_data.report_startup_failure()`（日志兜底 + stderr + MessageBoxW）、`desktop_app.py` 冻结分支 `try/except OSError` → `SystemExit(1)`；新增 3 条测试。
- 回执：`evidence/e546-raw/`（`live-startup.txt`、`startup-error.log`、`dialog.txt`、`tests.txt`、`ruff.txt`、`gate-battery.txt`）。
- 残留：R-62 → resolved；residues 90 / open 31；entries 541。
- 未做（等新构建）：窗口版安装产物在同一 ACL 场景复验。
### Round 252 实施进展（e547）

- 裁定依据：`2026-11-26-codex-e541-adjudication.md` 中 R-61 段（持久任务身份、确认退出标 interrupted、只清自己临时文件）。
- 实施：`data_store` 新增 `pdf_jobs` 表 + `start_pdf_job`/`finish_pdf_job`/`get_pdf_job`/`interrupt_active_pdf_jobs`；`api_server` 三处落库、启动/退出标记、`/api/jobs/{id}` 回退查库、退出只清自身临时文件；新增 6 条测试。
- 回执：`evidence/e547-raw/`（`live.txt`、`job-rows.txt`、`server.log`、`tests.txt`、`ruff.txt`、`gate-battery.txt`）。
- 残留：R-61 → resolved；residues 90 / open 30；entries 542。
- 未做（等新构建）：安装产物同场景复验；`interrupted_by_shutdown` 仅单测覆盖（Windows 无优雅退出信号）。
### Round 253 实施进展（e548）

- 裁定依据：`2026-11-26-codex-e541-adjudication.md` 中 R-58 段（选快照标注）。
- 实施：`tests/case_db.snapshot.json`（sha256 绑定、漂移 year 8 / month 31 / day 17 / hour 181、适用范围）；`check_protected_data.py` 增 `snapshot_problems()`。
- 回执：`evidence/e548-raw/`（`drift-recompute.txt`、`manifest.json`、`gate-protected-data.txt`、`tests.txt`、`ruff.txt`、`gate-battery.txt`）。
- 残留：R-58 → resolved；residues 90 / open 29；entries 543。
### Round 254 实施进展（e549）

- 动作：七项修复后全量复核（`pytest tests -q`），并分类失败。
- 结果：9 failed / 4452 passed / 11 errors；5 条快照失败为本轮改动引入 → 新登记 **R-65**（open/decision）。
- 请求：新增 §2L（快照重生成 or 源码双写旧字段）。
- 台账：residues 91 / open 30；entries 544；pinned 基线仍 e323 未动。
### Round 255 实施进展（e550）

- 内容：e549 遗留的「e2e 11 条 error」定论为环境——`%TEMP%` 不可写导致 `tempfile` 回退 cwd；按 Windows 路径形式 + 新目录设置 `TEMP`/`TMP` 后 `test_e2e.py` 7 passed、`-m e2e` 11 passed。
- 回执：`evidence/e550-raw/`（`temp-probe.json`、`environment-verdict.md`、`e2e-run.txt`、`e2e-marked.txt`）。
- 台账：entries 545，残留不变（91 / open 30）；`AGENTS.md` 学习行已收紧。
- 未做：R-65 仍等裁定（5 条金标准快照形状）；r130 载荷仍是旧契约。
### Round 256 实施进展（e551）

- 干净 TEMP 全量：9 failed / 4463 passed / 6 skipped / 1 xfailed / 0 errors（2867 s）。
- 失败归属：5 条 R-65（待裁）+ 4 条 phase8（R-04/R-05）。
- 证据：`evidence/e551-raw/full-suite.txt`；pinned 基线仍 e323。
### Round 257 实施进展（e552）

- R-65 两段：solar_my 源码修复（true_solar 分支不读 `_solar_time_last_info`）+ 5 份快照定向迁移（仅 `data.solar_time`/`data.true_solar_info`）。
- 证据：`evidence/e552-raw/`（`snapshot-migration.{txt,json}`、`tests-ruff.txt`、`r33-sanming-file.txt`、`gate-battery.txt`）。
- 台账：R-65 resolved；残留 91 / open 29；entries 547。
- R-33：已有记录不能证明该文件被收集执行并全通过 → 证据不足，保持 open。

### Round 257 实施进展（e553）
- 定位 phase8 4 条失败的唯一文件 `knowledge-base/bazi_kb.db`（raw_bytes 冻结值 ≠ 磁盘）。
- 证据：`evidence/e553-raw/kb-db-freeze-drift.txt`、`evidence/e553-raw/phase8-run.txt`。
- 登记 R-66（open/decision/medium/P08/blocks_delivery=false），收口三选一等裁定；未改冻结清单与受保护数据。
- 台账：entries 548、残留 92 / open 30、水位线 548/e553。

### Round 258 实施进展（e554）

- 新增 `scripts/verify_suite_coverage.py`：读 pytest `--junitxml`，按测试文件汇总收集/执行/通过/失败/跳过；未收集、全跳过、有失败即 FAIL。配 12 条单测。
- 实测 `tests/test_fetch_sanming_chapters.py`：14 收集 / 14 执行 / 14 通过；ruff 干净。
- R-33 状态保持 open：三次干净全量仍受 R-66 阻塞；本轮只交付机器证据工具与首次收据（`evidence/e554-raw/coverage-r33.txt`、`junit-target.xml`）。
- 台账 entries 549、残留 92 / open 30、水位线 549/e554。

### Round 259 实施进展（e555）

R-66 选项 (a) 预演：内容哈希同样不等（`9e107181…` vs `0141c307…`）→ (a) 单独不能恢复绿灯。未改受保护数据与冻结清单。证据 `evidence/e555-raw/digests.json`、`digests-notes.txt`。


### Round 260 实施进展（e556）

- 事实：r130 载荷释放的 `bazi_kb.db` 与源库逐表一致（15 表；`wuyun_liuqi` 22 / `yangzhai` 10 / `ziwei_patterns` 60）；`/api/kb/search` 对三表关键词均 0 条，`正官` 7 条。
- 机制：`api_server.py:3440` → `bazi_kb.py:364 fulltext_search`（只 gejue + bingyao）；`search_shensha/nayin/shishen_combo/xiangyi` 无调用方。
- 登记 **R-67**（open，defect，low，P08，blocks_delivery=false），两种收口：加检索入口，或明确声明仅占位不可检索。
- 台账：entries 551、残留 93 / open 31；证据 `evidence/e556-raw/{kb-parity.json,table-sample.txt,search-mismatch.txt}`。

### Round 261 实施进展（e557）

按 2026-11-27 裁定实施 R-67 选项 (a)，只改源码（`knowledge-base/bazi_kb.py`、`api_server.py`）并加测试 `tests/test_kb_topic_sources.py`（12 条）。搜索侧：三主题与表内具体词均返回可定位真实记录，无关查询仍 0 条，歌诀排序与我定的 `top` 上限保持；聊天侧：`_kb_query_for` 把消息里的主题词并入检索，主题词命中时预留 2 个结果位，按 `api_server.py:2917` 的取值写法三主题各得 5 条非空 `text`。口径更正按裁定记录：SQLite 15 张表 vs `/api/kb/stats` 9 项（含这三张表）。R-67 保持 open，安装版复验需新构建；未改数据、未重打包、未提交。


### Round 262 实施进展（e558）

- R-66 (c) 候选已准备：`docs/phase8/marriage-capability/candidates/kb-20261127-r67/kb_snapshot_candidate.db`（12 表、737,280 B、`7b45ab86d7ef3587…`）+ `candidate-manifest.json`（源库 `3bed354c…`、冻结 `071504d2…`、逐表行数、`prepared_not_adopted`）。
- 新事实：12 张同名表行数全同，但 `gejue` 有 **37/976 行**内容不同（`category`/`tags`/`keywords`）→ 再冻结会改变检索内容，须 C 类授权，不能靠改哈希收口。
- 候选未采用的可验证痕迹：`tests/test_phase8_marriage_capability.py` 仍 `4 failed / 80 passed`。
- 证据：`evidence/e558-raw/kbid-diff.txt`（1757 B）、`phase8-after-candidate.txt`。

### Round 263 实施进展（e559）

- R-66 内容清册：`evidence/e559-raw/gejue-37-row-diff.txt`（11,932 B，37/976 行，UTF-8）。分类迁移 3 组共 29 行（大运流年诀→流年 11、婚姻断诀→婚姻 10、寿元疾厄诀→疾病 8），5 行分类不变但 `tags`/`keywords` 改写，3 行同分类微调；`text` 正文未改。
- 结论：漂移主体是分类体系更名，不是新增/替换断语内容；采用候选仍待 C 类授权。
- 候选与清册均为只读产物，未改源库、冻结快照与清单。

### Round 264 实施进展（e560）

- R-66 采用后果：`evidence/e560-raw/retrieval-impact.txt`（1764 B）+ `search-by-variant.json` + `search-by-category.json`。
- 自由文本检索 8 个查询三库一致；分类过滤：旧名（大运流年诀/婚姻断诀/寿元疾厄诀）冻结 10/10/8、源库与候选 **0/0/0**；新名（流年/婚姻/疾病）三库均 10。
- 结论：采用候选＝旧分类名停止服务，属接口变更，须在 C 类授权中写明；未采用、未改库。

### Round 265 实施进展（e561）

- 静态审计（只读文本扫描）：49 处 `sqlite3.connect`，41 处默认读写；7 处以默认库实例化 `BaziKnowledgeBase()`，产品路径 3 处（`api_server.py:543`、`mcp_server.py:144`、`knowledge-base/search.py:206`）；`tests/test_phase8_marriage_capability.py` 已用 `?mode=ro&uri=True`。
- 登记 **R-68**（open / defect / medium / P08 / blocks_delivery=false）：`_connect()` 一律读写连接，仅查询也可能改写被跟踪的 `knowledge-base/bazi_kb.db`（e560 已在 `kb_snapshot.db` 上实证）。建议 E 类最小修改，待授权。
- 证据：`evidence/e561-raw/readonly-risk-audit.txt`（2270 B）。

### Round 266 实施进展（e562）

- 交付清单第 11 行的裁定覆盖范围从「截至 e435」更新为「截至 Round 265/e561」，并注明段数以索引文件为准、不手写。
- 清单增加口径说明：现状类表述随台账更新，历史批次记录不改写。
- 证据：`evidence/e562-raw/stale-scope-audit.txt`、`evidence/e562-raw/before-after.txt`。
### Round 267 实施进展（e563）

- R-68 选项 (a) 可行性实验：副本上只读 URI 可读（976 行）、写入被拒、哈希不变。
- 方案 `proposals/r68-readonly-connect.md`（未应用）。
- 台账：entries 558、残留 94 / open 32。
### Round 268 实施进展（e564）

R-33 的三次连续全量逐例回执已产出：`evidence/e564-raw/junit-run{1,2,3}.xml`（各 575 KB）、`coverage-run{1,2,3}.txt`、`suite-run{1,2,3}.log`、`three-runs.md`。三次均 4 failed / 4498 passed / 6 skipped / 1 xfailed，id 集合与失败集合三次相同，失败全为 R-66。**请裁定 R-33 是否可关**；关闭前不得据此宣称全量全绿。runbook §191。

### Round 269 实施进展（e565）

- 裁定依据：`2026-11-27-codex-e563-adjudication.md`（R-68 选项 (a)，含「缺库不得退回普通连接」的修正）。
- 实施：`knowledge-base/bazi_kb.py`（只读 URI、`KnowledgeBaseUnavailableError`、`build()` 专用写连接）、`api_server.py`（KB 端点 503）、`tests/test_r68_readonly_connections.py`（9 条）。
- 回执：`evidence/e565-raw/{ro-impl.txt,tests.txt,ruff-mypy.txt,offline-entry.txt}`；runbook §192。
- 状态：R-68 源码侧结案；安装版（r130）待新构建复验。

### Round 270 实施进展（e566）

- 事实：本会话改动面含 `tests/` 下多个文件，`scripts/affected_tests.py` 按 `scripts/affected_tests.py:130` 判定 `FULL_SUITE`。
- 后果：不存在更小的权威回归集；回归证据只能是全量套件（e564 三次连续运行，失败集合三次相同）。
- 未改变：R-66 四条 phase8 失败仍在；R-33 结案口径仍待裁（§2P）。

### Round 271 实施进展（e567）

- 事实：`adjudication-request-20261119-r156.md` 的 2L–2O 位于 `## 3.`–`## 5.` 之后，2N/2O 是粗体段落而非标题，2P 插在 2K 与 §3 之间。
- 处置：按标题切块重排为 1 → 2/2B–2P → 3 → 4 → 5；正文未改，字节差 +5 B。
- 未改变：四条待裁项（C 类 KB 候选、R-33 结案口径、R-67 安装版结案、R-60 并入实机）原文与结论未动。

### Round 272 实施进展（e568）

- 事实：重构建所需 9 项前置（spec / Inno 脚本 / 安装驱动 / 冻结电池 / 清单校验 / 发布清单 / 证据台账 / iscc / PyInstaller 模块）全部在位。
- 未做：未执行构建（重建属 C 类授权范围），未验证产物与 r130 一致性。
- 自我更正：两版解析规则错，先后产生 8 个与 1 个假 MISS。

### Round 273 实施进展（e569）

- 事实：`computability_probe.json` 重生成 58 项中 19 项起运天数与冻结不同（0.01–2.12 天，方向 19/19 相同）；`kb_equivalence.json` 59 条中 6 条不再等价（全为 `婚姻`/`婚姻断诀`）；两次重生成逐字节一致。
- 结论：采用 (c) 会固化上述数字，性质（修正/回归）需裁定 → 登记 R-69。
- 未做：未重生成、未覆盖任何冻结产物、未跑 `p8_freeze.py`。

### Round 274 实施进展（e570）

- 事实：HEAD 版 `calculate_dayun` 复现冻结探针三例（10.33/3.4、12.28/4.1、28.61/9.5）；工作树版 8.23/2.7 等；交付 `compute_chart` 与 r126/r130 载荷均为 2.5。
- 结论：e569 的 19 项差异源于探针路径被未提交改动重构，不是交付行为变化；R-69 progress 已更正，登记 R-70（未提交引擎改动处置）。
- 未做：未改工作树、未重生成冻结产物。

### Round 275 实施进展（e571）

- 事实：同一命盘三处对照——HEAD `calc_version=None / starting_age 3.4 / 首运 3`；工作树与 r126、r130 载荷均 `chart-core-2026.10 / 2.5 / 2`。
- 结论：交付载荷包含工作树未提交的引擎改动；`git HEAD` 不等于交付物，干净 checkout 重建会得到不同数字。
- 台账：R-70 严重度 medium→high、标题改写；未新开残留。

### Round 276 实施进展（e572）

- 事实：`git diff HEAD -- bazi_calculator.py` = 21 hunk，7 个在节时刻/起运路径；三命盘实测节时刻，HEAD 偏差 1.3–2.1 天，
  跨年边界落硬编码 15 天（实际 6.417 天）；工作树表优先 = 7.537 / 28.858 / 6.417 天，表内钟点齐全。
- 结论：未提交改动是**修正**（C3/C16/D09），但仍未提交、未评审；`git HEAD` 不携带该修正。

### Round 277 实施进展（e573）

- 事实：4128 例逐例比 `starting_age`，3781 例（91.6%）改变；中位 0.4 年、p90 0.7、p99 3.2、最大 10.2；>2 年 179 例；增 1917 / 减 1864。
- 结论：改动是修正且影响面很大；HEAD 语义下的期望值（`case_db.dayun_start_age`、冻结产物）系统性失配，基线须随语义重建。

### Round 278 实施进展（e574）

- 事实：`docs/SYSTEM_ARCHITECTURE.md` 26 处 `符号():行号` 中 ok 6 / stale 19 / missing 1；stale 中位偏移 55 行、最大 1653 行；`run_model_benchmark()` 全仓已无。
- 处置：未改文档；登记 R-71（open/low/P12），两条可选修法写入结案条件。

### Round 279 实施进展（e575）

- 事实：工作树 M 共 69（本会话 25 / 会话前 44）；`solar_terms.json` 4835 键改写（HEAD 带核验钟点条目极少）、`test_charts.json` +115/−25；
  引擎「表优先」与节气表改写互为依赖。
- 处置：A 项三选一写入请求 §2T；未暂存、未提交。

### Round 280 实施进展（e576）

- 事实：`app.spec` 静态核对——`datas` 6 条缺失 0；`hiddenimports` 29 条中 22 条可导入、7 条（`zeri` 等）仅存于 `knowledge-base/` 且文件齐全；入口 `desktop_app.py` 在；`excludes` 18。
- 结论：重建前置静态自洽；未构建，不等于可构建成功。
### Round 282 实施进展（e578）

- 待裁 **R-72**（§2S）：根因已定位——`desktop_app.py:49` `os.chdir(BASE_PATH)` + `simple_match()`
  相对路径 `tests/benchmark_charts/`；载荷无 chromadb、无 `tests/` → 恒 `[]`，实测把基准盘放进
  实际工作目录即恢复 3 条。修法三选一（按模块位置解析 / 随包带基准盘 / 随包带 chroma 索引）。
- 未改源码、未重建；证据 `evidence/e578-raw/`（8 份）。


### Round 281 实施进展（e577）

- 载荷 r130 的 6 个工具端点：5 个 200 且有正文；`/api/tools/case/search` 三种入参全 200、正文 2 字节 `[]`。
- 源码侧同输入 3 条（含屏蔽 `chromadb` 后），差异在打包产物侧，根因未定 → 新登记 **R-72**（medium/P08）。
- 证据：`evidence/e577-raw/` 下 notes.md、payload-tools.json、case-search-payload.json、case-search-source.txt。
### Round 282 实施进展（e578）

R-72 根因定位：冻结版 `os.chdir(BASE_PATH)` + `simple_match()` 相对路径 → 载荷恒 `[]`；基准盘复制进实际工作目录后恢复 3 条。
R-72 升 high；请求 §2S 改为三选一修法 + 用户文档选项；未改源码、未重建。
### Round 283 实施进展（e579）

只读扫描 8 个随包模块：相对路径字面量 12 处（`knowledge-base/` 11、`tests/` 1）、`__file__` 23 处、真正 CWD 依赖仅
`knowledge-base/case_retrieval.py:558`；同文件 `build_index()` 用的却是模块相对路径。R-72 修法可缩到一行，仍等 E 类裁定。
### Round 284 实施进展（e580）

只读量测 R-72 两个修法选项：基准盘 52 文件 / 585,000 B / 零新依赖；chroma 索引 188,416 B 但需三个被 excludes 的重依赖。
结论：最小可用方案为 (b)，`app.spec` 只需加一行 `('tests/benchmark_charts', 'tests/benchmark_charts')`。
### Round 285 实施进展（e581）

新增 `pending-decisions-20261127.md` 一页版索引（卡交付 4 / 需定性 4 / 环境资源 6 / 已完成 8），并在本文件顶部加链接；
权威描述仍在 `adjudication-request-20261119-r156.md`。
### Round 286 实施进展（e582）

新增 `proposals/r72-benchmark-path.md`（未应用）与影响面核查：REST `/api/tools/case/search` 受影响，MCP 无此工具，CLI 在仓库根不受影响。
### Round 287 实施进展（e583）

安装器链静态核查 + 一次被拒的闸门尝试：`.iss` 兜底值不参与真实命名、驱动传 `/DBuildId`、命名与 r130 实物一致；
`build_installer.py` 因「载荷早于运行时源码（R-16）」拒绝构建。结论：重建顺序为 PyInstaller → 安装器 → 实机。
### Round 288 实施进展（e584）

重建前置只读核查：PyInstaller 6.22.3 可用、spec 为 onedir、G: 余量 11.4 GiB；
关键发现 `app.spec` 相对 HEAD 为 +30/−5（pathex/hiddenimports），r130 由未提交 spec 构建 → 重建链的第二个「HEAD ≠ 交付物」面。
### Round 289 实施进展（e585）

`app.spec` 静态自洽核查：29 项 hiddenimports 全部可解析、excludes∩hiddenimports 为空、datas 6 项齐全；
澄清 `excludes['tests']`（模块层级）与 R-72 拟加的 `tests/benchmark_charts`（datas）不冲突。试用构建未执行，等授权。
### Round 290 实施进展（e586）

按 2026-11-28 r289 裁定实施 R-72 (b)：`case_retrieval.py` 增冻结态 `sys._MEIPASS` 解析与 `CaseBenchmarkResourcesMissing`，
`simple_match`/`build_index` 共用 `require_benchmark_dir()`；`api_server.py` 缺资源回 503 `case_resources_missing`；
`app.spec` 打包 `tests/benchmark_charts`。实测两 cwd 有序 ID 相同、缺资源与零命中可区分。R-33 关闭、R-69 关闭、R-71 修一处锚点。

### Round 291 实施进展（e587）

A 项提交清单按 r289 四组生成：`submission-plan-20261128.md`（10,996 B；①34 ②66 ③18 ④151；未归类 169）。现场 M 71 / ?? 1562 = 运行产物 1195 + 真实新增 367。两次迭代失败原因（未先二分噪声）写入 runbook §214.4。**未提交、未改 .gitignore、未构建**；实际 `git add`/`commit`/`push` 仍需用户就该次动作明示。

### Round 292 实施进展（e588）

R-66 采用前兼容处置量化：旧分类名 `婚姻断诀`/`大运流年诀`/`寿元疾厄诀` 在当前源库 0 行（冻结 10/11/8），新名 `婚姻`/`流年`/`疾病` 36/43/42（冻结 26/32/43）；`tags`/`keywords` 旧名 0 命中；两张原件 sha256 前后不变。拟改方案 `proposals/r66-category-aliases.md`（未应用，含验证顺序）。请求 §2M 追加量化段。

### Round 293 实施进展（e589）

具名构建输入清单 `build-input-manifest-20261128.md`（2201 B）+ JSON 证据：Python 3.14.6 / PyInstaller 6.22.3 / win-amd64；datas 7 项（136 文件 / 5,513,506 B，含 R-72 的 `tests/benchmark_charts` 52 文件 585,000 B）；hiddenimports 29 项全部可解析（7 项靠 `pathex` 落在 `knowledge-base/`）；`app.spec` sha256 `d1d08c7f…`（未提交）。首版按 `ast.Assign` 取参数得空表，已更正并记入 runbook §216.4。未构建、未提交。

### Round 294 实施进展（e590）

R-71 两处剩余锚点修复：`docs/SYSTEM_ARCHITECTURE.md` 第 103、111 行 `` `:2090` `` → `` `:2354` ``（`bazi_calculator.py` 的 `def compute_chart` 实际行）。同批审计该文档 24 条「N 行」声明，**21 条不符**（最大 `api_server.py` 350/1,655 → 实测 3,494）。行数声明未改，作为 R-71 `clear_when` 的口径选择（手写/量级/脚本生成）待裁。证据 `evidence/e590-raw/anchor-audit.txt`。

### Round 295 实施进展（e591）

R-66 补齐「具名处置」并申请采用：`knowledge-base/bazi_kb.py:339` 的 `category` 别名归一（`婚姻断诀→婚姻`、`大运流年诀→流年`、`寿元疾厄诀→疾病`），只替换 category、不改 query。旧名现源库各 0 行；归一目标 36/43/42（冻结 26/32/43）。采用后 6 条等价性差异须逐条登记，`test_phase8_marriage_capability.py` 的源库哈希失败不因别名消失；回滚=删字典常量。方案未应用，两库副本只读、原件 sha256 未变。请求 §2M 与一页版待裁页同步。

### Round 296 实施进展（e592）

构建前置 6 → 1：清掉 9 个 11-25 探针遗留 `XuanJiZi.exe`（占文件）；按既有清单格式整树保全当前载荷到 `dist/preserved/r128-current-20261128/`（5679 文件 / 874,528,108 B，`verification.ok=true`，`preserved_matching=1`）；改用 `build/r131` + build-id `20261128r131`。剩余唯一 FAIL = 缺写明该 build-id 的授权文件（执行方不得自签）。

### Round 297 实施进展（e593）

保全副本可运行性实测：`dist/preserved/r128-current-20261128/payload` → `.tmp/e593/restored` 后 health 200、`POST /api/chart` 200/8,542 B/`3db6298a23db`、`/api/charts` 200/1 条、`/api/kb/stats` 200/124 B；`/api/kb/search` 副本与原件**同为 500**（R-51 类，e524 矩阵已记），据此判副本忠实。混合目录冷启 16.79–17.93 s vs 干净 r130 1.1 s。

### Round 298 实施进展（e594）

构建授权申请书模板落到 `proposals/build-authorization-request-template.md`（占位 `<BUILD_ID>`，故意不能当授权）；实测 `check_build_preflight --authorization-ref <模板>` 被拒（「授权文件没有写明本次 build-id」）。同次命令暴露 e593 A/B 遗留两进程（16924 `.tmp/e593/restored`、5044 `dist/XuanJiZi`），已 Stop-Process 清到 0 并回收 1.5G+596M；复跑 preflight `FAIL (1 issue(s))`（只剩授权文件）。

### Round 299 实施进展（e595）

TEMP 残留实测（隔离 TEMP/库/端口，health→chart→PDF→`taskkill /F /T`）：`dist/r130/XuanJiZi`（onedir）杀后 TEMP **0 文件 / 0 B**（仅空目录 `tmp5pjekg3l`）；`dist/XuanJiZi`（onefile 混合）杀后 **5676 文件 / 611,264,778 B**（`_MEI00004fcc2` 原样留存）。两者都留一个空 per-job 目录（R-61 已知）。结论：onedir 失败代价 0 B，onefile 每次 611 MB；`dist/XuanJiZi` 的 onefile 残骸不应再当可运行对象。

### Round 300 实施进展（e596）

数据库前后兼容实测（同一空库，r126→r130→r128 依次起载荷，隔离端口/TEMP/库、清 key）：r126 建 1 盘（19 表、`user_version` 0）；r130 列出该盘并再建 1 盘（共 2）；r128 列出 2 盘。只读 SQLite 核对两行 `chart_data` 各 25 键、四柱与 `birth_info` 完整。结论：旧库→新载荷可用；兼容依赖「只增表/只加列 + IF NOT EXISTS」，无 schema 版本号，改列类迁移不会有提示。边界：3 构建、单库单线程。

### Round 301 实施进展（e597）

同一张盘并发提交两次 `/api/analyze/pdf`（r130 载荷、隔离环境）：两个不同 job_id、均 done、各 200/223,302 B/8 页，两份 PDF sha256 完全相同；系统不做任务去重；PDF 不落 `reports` 表（export.reports=0），判断生成只能看 job。边界：同盘两次、单构建，未测 3+ 并发与混发 detail_level。


### Round 302 实施进展（e598）

混合版本并发：r126 与 r130 同时连同一空库，各写一张、r126 再补一张，三次 POST 均 200，双方 `/api/charts` 均为 3 条，进程清零后 integrity ok、charts/chart_versions 各 3 行、19 表、user_version 0、库 331,776 B。结论：不同版本并发写不串写、不丢行；兼容仍依赖「建表 IF NOT EXISTS + 只加列」，改列类迁移无版本守卫。边界：2 构建、3 次写入、未测高频冲突与崩溃。

### Round 303 实施进展（e599）

按 `authorizations/20261128r131.md` 消费构建额度：PyInstaller 候选载荷（exit 0、66.6 s、716 文件、exe c24cfdc5…）+ default/noreg 安装器各一次（7a0764ce… / e8ef106c…，均 freshness_ok）。载荷侧：案例检索 200/2,420 B、3 条有序命中（REAL0006/REAL0013/REAL0018，0.55/0.4/0.4）且两次一致，随包 52 个基准盘；知识库「五运六气」10 条；缺/非法性别 422；部分保存 `/data` 逐字节不变；未知 job 404；冻结电池 11/11。noreg 静默安装 rc 0（718 文件）、就绪 1.54 s、复跑命中一致、卸载 rc 0；default 安装在本会话令牌下回滚（HKCU 与开始菜单错误 5，环境）。R-72 结案；R-67 检索侧载荷通过、聊天侧待凭据；R-70 仍 open（A 项未提交）。

### Round 304 实施进展（e600）

- r131 载荷上复核已合入修复：R-64 / R-56 / R-59 / R-63 / R-61 / R-67（检索侧）全部成立；证据 `evidence/e600-raw/{fix-verify.txt,fix-verify-run1.json,fix-verify-run2.json,degraded-sse.txt}`，runbook §228。
- 首轮三项判据用错端点/时序（`/data?id=`、`POST /api/chat`、等 3 s 才杀），已作废重跑并在证据中保留两轮原文。
- 下一步：M2/R-49 操作包更新到 r131（实机执行仍待环境）；R-66 别名归一另批；R-71 口径按裁定改为稳定符号。

### Round 305 实施进展（e601）

- 操作包新增 `## 10. 修订 v5（2026-11-28，Round 305，e601）`：传输物换成 r131（default `7a0764ce…`、noreg `e8ef106c…`、安装后 exe `c24cfdc5…`、`_internal/tests/benchmark_charts` 52 文件），并写明「r130 不含 R-72/R-67/R-63/R-61/R-56/R-64，回执绑 r130 等于验另一个产品」。
- `check_delivery_checklist.py` pack 段解析到 4 行（r130 两件 + r131 两件），逐行与磁盘及 `manifest-*.json` 相符 → PASS（pack_installers=4）。
- 边界：r131 未发布（`release-manifest.json` 仍 r126）；标准变体安装回执仍需普通交互账号。

### Round 306 实施进展（e602）

- `knowledge-base/bazi_kb.py`：新增 `_GEJUE_CATEGORY_ALIASES`（婚姻断诀→婚姻、大运流年诀→流年、寿元疾厄诀→疾病）与 `_gejue_category_candidates()`；`search_gejue(category=…)` 本名查空后退到别名（不是合并）。
- 实测：现行库副本三组旧名/新名各 5 条逐条同序；未知分类 0 条；冻结快照副本 hydj_* 与 hy_* 不相交（原件 sha 前后不变）。
- 控制实验：清空别名表重跑 `tests/test_phase8_marriage_capability.py` 仍 4 failed / 80 passed、失败名一致 → 未引入新失败；`tests/test_r66_category_alias.py` 11 passed、ruff 干净。
- 边界：修复仅在源码；r131 载荷需下次构建复验。R-66 本体（采用候选 + 再冻结）仍待 C 类授权。

### Round 307 实施进展（e603）

- 按裁定「稳定符号 + 职责定位，行数确有用途时只写量级」重写 `docs/SYSTEM_ARCHITECTURE.md`：`:NNNN` 锚点 39→0、`文件.py:NNN` 9→0、含「N行」的行 31→0；顶部总代码保留量级「约 5 万行」。
- 自检：表格列数不齐 3 行→0、括号/加粗 0 可疑行、残留 `:NNNN` 5 处全为端口；另修两处被删断的句子。
- R-71 → resolved（`resolved_by ["e590","e603"]`）。

### Round 308 实施进展（e604）

- 新增 `submission-execution-20261130.md`：四组顺序与跨组依赖、逐组 `--pathspec-from-file` 命令、提交信息要点、每步验证与回滚点、推送为独立授权。
- 实测（只演练、未暂存）：④ 的 28 条显式路径展开 **5915 条**；`docs/acceptance/` 全树 **5914 文件 / 545.4 MiB**（`*.before` 130 文件 352.8 MiB、`evidence/` 2577 文件 99.4 MiB、`evidence-index.json` 51 个 39.4 MiB、r13 `*.md` 338 文件 5.6 MiB）；**81 个不可读路径**会让 `git add` 中止。
- ④ 的范围口径 A（≈45 MiB）/ B（≈145 MiB）/ C（545 MiB）待用户选；未选前不执行任何 `git add`。

### Round 309 实施进展（e605）

- 生成三份可直接使用的 pathspec 文件（`evidence/e605-raw/paths-g4{A,B,C}.txt`）并逐轮 `git add --dry-run`。
- A：168 文件 / 42.8 MiB / **rc=0**；B：2,747 文件 / 141.9 MiB / **rc=0**（剔除 7 条 .gitignore 命中路径）；C：5,926 文件 / 545.6 MiB / **rc=1**（忽略路径须改 `.gitignore` 或 `-f`）。
- 未暂存、未提交、未推送；`.gitignore` 未改。

### Round 310 实施进展（e606）

- 按 `2026-11-30-codex-e605-adjudication.md` 的 B 口径产出修订清单 `evidence/e605-raw/paths-g4B-rev1.txt`：**2,812 条 / 250,140 B / sha256 `a70e6f65d1f41ea0796c03183e4d440fb5299e29cf98b6d90b2c0b8eb4dd63b5`**。
- 差异：+57（登记表与正式清单 7、裁定引用的授权与裁定原文、e605 复核目录登记脚本与收据 6、本轮 e606 证据 8+清单自身）、−4（被 `.gitignore:28 *.png` 忽略的截图，未获 `-f` 授权）。
- `git add --dry-run --pathspec-from-file=` → rc=0，2,812 行全 `add`，0 行被忽略/未匹配（`evidence/e606-raw/dryrun.txt`）。
- 排除项：3,139 条 / 440.86 MiB，七类（`before-backup` 133/393.64 MiB、`codex-review-artifacts` 1,635/25.61、`state-write-receipts` 1,206/15.34、`codex-fix-flow` 135/5.77、`screenshot-png` 4/0.34、`other` 22/0.13、`cache-lock` 4/0.03），逐条 path/category/bytes/reason 见 `evidence/e606-raw/omissions.json`，汇总见 `omissions-summary.md`。实测 3,139/3,139 被已列入文件引用 → “被引用”不作判据。
- 内容审查：`model-run-check.md`——密钥 22 处全为占位/环境读取/省略（`sk-ant-*`、`AKIA*`、`PRIVATE KEY` 0 命中）；模型运行明细 8 组全为离线桩，无付费调用；PII 三类全为误报（十六进制中文、毫秒时间戳、`@app.*` 装饰器）。结论：可进仓库历史，无需脱敏；残余风险为未做二进制字段级扫描。
- 覆盖：`coverage-check.json`——entries 600、artifact 引用 3,780、去重 2,570、清单内 2,179（含 33 条反斜杠归一）、清单外 391 全部在盘（已跟踪 36），断链 0。
- 门禁（登记前）五门全 PASS：ledger / round-coverage / doc-state / evidence-citations / delivery-checklist（`evidence/e606-raw/gate-runs.txt`）。
- 绑定与授权状态：`main` / `3226bc8b…`（`rev1-binding.json`）；**未暂存、未提交、未推送**，`.gitignore` 未改，未删/移任何未列入文件，81 个不可读路径未动。
- 需用户裁定：①是否具名授权暂存并提交 rev1 清单（2,812 条）；②4 张截图维持不入库 / 具名 `git add -f` / 放宽忽略规则；③推送为独立授权动作。
- 登记后处理（同一轮）：台账新增 e606 后，按既有口径把滚动文档（`status.md`、`adjudication-index.md`、`delivery-package-checklist.md` 等）在台账里的登记哈希刷到现行字节（`scripts/refresh_rolling_hashes.py --apply`），并把 `delivery-package-checklist.md` 的对表从「600 条、e605」更新为「601 条、e606」。刷新收据落在本轮临时工作目录、不入 r13，以免与已冻结的 2,812 条清单冲突。
- 口径声明：`gates-runs` 记录的是**登记前**的五门结果；登记后的复核结果记入本轮临时目录，并在向用户的交接里报出——不在 r13 里伪造「登记前即已包含 e606」的自相矛盾时间线。
- 登记后复核（同一轮，续）：`check_doc_state_claims.py --write` 把机器可读状态块从 `entries: 600` 重生成到 `601`（该写操作改了 `final-acceptance-readiness.md` 字节，随即由第二次 `refresh_rolling_hashes.py --apply` 把那 14 条登记哈希刷到现行值），随后五门全部 PASS：ledger（entries=601、residues 98/open 31、links 283）、round-coverage（601/601 unique、583 exact、missing 0）、doc-state（状态块与台账一致）、evidence-citations（442 citations、unregistered 0、unresolved 33）、delivery-checklist（pack_installers 4、paths_missing 0）。收据 `.tmp/e606/refresh-rolling{,-2}.json` 与 `.tmp/e606/gate-runs-post-registration.txt` 不入 r13。
- 同轮修订（e606 收尾）：`evidence/e606-raw/omissions.json` 按 `snapshot_at_utc=2026-11-30T08:15:00+00:00` 重生成（快照后新出现 3 个 `state-write-receipts/1130aa22…/{before.bin,prepared.json,written.json}`，且台账类文件因本轮登记增长），现记 tree 5,954 文件 / 617,753,895 B、included 2,812 / 155,441,208 B、excluded **3,142** / 462,312,687 B；`omissions-summary.md` 累计数与引用口径同步到新账目，并写明「`excluded_*` 为权威账目，`tree_*`/`included_*` 为快照实测，其后已列入文件仍会长字节」；`rev1-binding.json` 增 `amendment_note` 并刷新补充文件哈希；`evidence-index.json` 的 e606 三条 artifact（omissions.json / omissions-summary.md / rev1-binding.json）按既有 `revisions` 机制改写 sha/bytes。清单 `paths-g4B-rev1.txt` 未改动（仍 2,812 条 / 250,140 B / `a70e6f65…`）。
- 水位线连带修订（同轮收尾）：`--set-watermark` 把 `evidence-index-watermark.json` 从 entries 600/e605 上调到 601/e606（107 → 158 B），使登记过该文件的 13 条 artifact（e341/e419/e492/e493/e494/e495/e496/e504/e505/e512/e514/e515/e543）哈希失效；按既有机制用 `scripts/revise_artifact_hashes.py --registered-by e606 --round 310 --path … --apply` 逐条追加具名修订（`5c8387fe… → 3547e479…`），收据 `.tmp/e606/revise-watermark.json` 不入 r13。随后五门全 PASS（UTC 08:29Z：ledger entries=601、round-coverage 601/601 missing 0、doc-state 状态块一致、citations 442/unregistered 0/unresolved 33、delivery-checklist pack_installers 4/paths_missing 0）；`check_revision_chains.py` 仍报 2 条历史链不连续（`README.md`、`docs/user/known-limitations.md`，悬空边与链头数在本次改动前即如此，与本轮无关），如实记录不掩盖。

### Round 310 收尾状态（e606，2026-11-30）

- 交付物：`evidence/e605-raw/paths-g4B-rev1.txt` **2,812 条 / 250,140 B / sha256 `a70e6f65d1f41ea0796c03183e4d440fb5299e29cf98b6d90b2c0b8eb4dd63b5`**（未再改动）。
- 账目：`evidence/e606-raw/omissions.json`（`snapshot_at_utc=2026-11-30T08:15:00+00:00`）记 tree 5,954 / 617,753,895 B、included 2,812 / 155,441,208 B、excluded **3,142** / 462,312,687 B（七类）。
- 绑定：`evidence/e606-raw/rev1-binding.json`（main + HEAD `3226bc8b…`；清单与 6 个证据的逐份 sha/bytes；`amendment_note` 记本轮重算原因）。
- 门：五门全 PASS（ledger entries=601、round-coverage 601/601、doc-state 状态块一致、citations 442/unregistered 0、delivery-checklist pack_installers 4）；`git add --dry-run` rc=0 / 2,812 行 / 非 `add` 0；`git diff --cached` 为空。
- 待授权的具名动作（本条未执行，需用户消息明示）：① 暂存与提交 rev1 清单 2,812 条；② 是否对 4 张被 `*.png` 忽略的截图执行 `git add -f`（或维持不入库）；③ 推送另需单独授权。

### Round 311 实施进展（e607）

- 现行工作树 Q7 复算：全量非 E2E **4529 passed / 5 failed / 6 skipped / 11 deselected / 1 xfailed（841.36 s，rc=1）**；其中 4 条为冻结链已知缺陷（R-04/R-05/R-66），1 条为本轮修掉的文档水位事实过期。
- E2E **11 passed**（37.17 s，rc=0）；`ruff` / `mypy` 双绿；`verify_smoke` / `verify_ci` / `verify_runtime` 三件 `verified`。证据 `evidence/e607-raw/`（5 份日志 + summary.json）。
- 修复：`adjudication-request-20261119-r156.md` 的台账行、最近工程轮、§4 水位线句从 600/e605 同步为 602/e607；未改动 e323 全量基线指针（`fullsuite-baseline.json` 冻结，HISTORICAL_DECLARATION_ONLY）。
- 边界：未改产品代码、未构建、未外呼、未暂存/提交/推送，`.gitignore` 未改。整体仍 NOT_ACCEPTED。

#### Round 311 收尾（e607，2026-11-30）

- 登记：`evidence-index.json` 追加 e607（round 311、kind verification、phase P09、6 个 artifact：5 份日志 + `summary.json`）→ **entries 602**；水位线 `evidence-index-watermark.json` 由 601/e606 上调到 **602/e607**（登记过该文件的 13 条隐患条目按 `scripts/revise_artifact_hashes.py --registered-by e607 --round 311` 逐条追加具名修订，`3547e479… → 63e89d24…`，收据 `.tmp/e607/revise-watermark.json`）。
- 修复连带：`adjudication-request-20261119-r156.md`（不属于滚动白名单）同样按具名修订把 60 条旧登记刷到现行字节 `150557ad…`（收据 `.tmp/e607/revise-request.json`）；修完后 `tests/test_check_adjudication_request_facts.py` 单文件复跑 **27 passed**（10.41 s），即修复前那条 FAIL 已消除。
- 状态块：`check_doc_state_claims.py --write` 把 `final-acceptance-readiness.md` 的机器可读块从 `entries: 601` 重生成到 **602**（latest_fullsuite 仍指冻结基线 e323，未改指），随后 `refresh_rolling_hashes.py --apply` 把该文件 14 条登记刷到 `6ec75450…`；`check_state_write_receipts.py` 仍 PASS（registered 336 / successor 68 / unlanded 0）。
- 对表：`delivery-package-checklist.md` 的对表从「Round 310，e606 / 601 条」更新为「Round 311，e607 / 602 条」，两次刷新收据 `.tmp/e607/refresh-rolling{,-2,-3}.json` 均不入 r13。
- 登记后门禁：`scripts/run_gate_battery.py` **52 pass / 3 known-fail（含 `check_revision_chains.py` 的已知 R-30 缺口）/ 55 门 → RESULT: PASS**；日志 `.tmp/e607/gate-battery-e607.txt`。整体仍 NOT_ACCEPTED，未暂存/提交/推送。

### Round 312 实施进展（e608）

- 对象：R-32 的 8 条重建用例（`tests/test_verify_quickstart_flow.py`，未跟踪，收集 25 个节点）与 `scripts/verify_quickstart_flow.py`（378 行）。
- 方法：`evidence/e608-raw/mutation_probe.py` 把仓库顶层 `*.py`、`docs/user/`、测试文件复制到 `.tmp/e608/cases/<case>/`，**只**变异副本里的被测脚本（锚点须恰好命中 1 次否则退出），整份跑测试并记录失败节点；9 案（8 个定向缺陷 + 1 个空集变异）。
- 结论（`mutation-probe.json`）：m1 `_as_list` 返回副本 → 1 红；m2 删 `_as_list` 校验 → 6 个参数全红；m3 正则字符类去 `{}` → 1 红；m4 `doc_script_gaps` 恒空 → 1 红 + `missing_restore_trace` 场景义务连带；m5 文档多出 `POST /api/nonexistent` → 2 红 + honest flow 连带（`exercise_flow` 运行期核同一契约）；m6 `EXERCISED` 删 `POST /api/auth/logout` → 3 红 + 轨迹义务连带；m7 `_record` 直接 return → 1 红。**8 条断言均非空转**。
- 新缺陷 1（真空洞）：v1 令 `documented_endpoints()` 返回空集 → 两条文档契约全绿、整份仍 1 failed/24 passed，与基线同 ⇒ 缺「端点集合不得为空」的下界断言。
- 新缺陷 2（恢复路径）：单文件冷启动 rc=1，`PermissionError: [WinError 32]` 于 `data_store.py:2221`。最小复现（`wal_lock_repro.py`）：`with sqlite3.connect(p) as conn:` 退出后 `-wal` 仍在、立删抛 32；`gc.collect()` 后 `FileNotFoundError`；外部引用保活时 gc 也不释放；显式 `close()` 才释放；进程内另有连接时 restore 风格 unlink 必抛。落点 `scripts/verify_quickstart_flow.py:102`/`:115`（`_db_snapshot`/`_seed_fixture`，只提交不关闭）+ `data_store.py:2216-2223`（`os.replace` 前 unlink 只吞 `FileNotFoundError`）。对照 `fix_leak_check.py`：仅两处连接改显式 close（+`_seed_fixture` 补 commit）→ 同冷启动 **25 passed**。
- 已落：`evidence/e608-raw/` 9 文件（审计报告、探针 json/log、探针源码、WAL 复现 txt/源码、修复对照 txt/源码、仓库单文件复跑记录）+ `proposals/r73-restore-wal-and-flow-conn-leak.md`（未应用的 E 类补丁草案：A 两处连接、B `restore_from` 有界重试且超时 `raise`、C 可选下界断言）。新增 **R-73**（open/defect/medium/P10/blocks=false）；R-32 追加第 3 条 progress，并记「文件现 25 节点，全绿应为 25 passed，台账旧写的 24 passed 需澄清」。
- 边界：未改 `data_store.py`、未改 `scripts/verify_quickstart_flow.py`、未改测试文件；未暂存/提交/推送；E 类源码修改按 `decisions.md` 先例须具名授权。

#### Round 312 收尾（e608，2026-12-01）

- 登记：`evidence-index.json` 追加 e608（round 312、kind verification、phase P11、10 个 artifact、tags `P11/R-32/R-73/mutation/verification`）→ **entries 603**；水位线 `evidence-index-watermark.json` 由 602/e607 上调到 **603/e608**（`note` 保留）。
- 注册表：`residue-registry.json` items 98 → **99**（open 31 → **32**），`check_residues.py` 与 `check_residue_accountability.py` 在登记后均 PASS（0 warning / flagged 0）。
- 待授权的具名动作（未执行）：①应用 R-73 的 E 类补丁 A+B（改 `scripts/verify_quickstart_flow.py` 与 `data_store.py`）并复跑；②是否顺手补 C（`test_documented_endpoint_set_is_not_empty`）。此外前一轮四项仍待裁：提交 rev1 清单 2,812 条、4 张 png 处置、推送、R-70 引擎口径。
- 整体仍 NOT_ACCEPTED；第 11 项（独立审核 + 用户最终验收）与 Q2/Q3/Q4、六条官方日期、r131 default 变体与干净 Windows 实机验收仍是外部阻断。

### Round 313 实施进展（e609）

- 动机：`dist/preserved/` 的 r126/r128 是唯一可追溯发布血统（R-48 体积治理、R-36 载荷-清单漂移的参照物），此前无门复算保全副本；`preservation-inventory.json` 逐文件记 bytes 与 sha256，可现场核。
- 结果（`scripts/check_preserved_payloads.py`，`RESULT: PASS (3 preserved payload(s) match their inventories)`）：r128 **5,679 文件 / 874,528,108 B**、r126 **658 文件 / 172,019,020 B**，missing / mismatch / extra 均 **0**，两份 `RELEASE_MANIFEST.txt` copy_sha256 与现盘一致；`r127-failed-20261117`（kind=failed-build-preservation，无 payload 表）跳过。
- 固化：脚本入 `scripts/`，缺省自动发现保全清单；接入 `run_gate_battery.py` 的 `SLOW_GATES` + `SLOW_REASONS`（约 10 s / 875 MB），`check_* 覆盖：57 门已声明 / 未声明 0`。
- 慢门首跑：`--include-slow` → **53 pass / 3 known-fail / 56 门 PASS**；`check_secret_leaks.py` PASS（整树 0 泄漏）。该门此前是唯一不在每轮电池里的门，长期只靠人工想起。
- 接入新门后的完整慢门复跑：**54 pass / 3 known-fail / 57 门 → RESULT: PASS**（日志 `.tmp/e609/battery-final.txt`）。

#### Round 313 收尾（e609，2026-12-01）

- 登记：`evidence-index.json` 追加 e609（round 313、kind verification、phase P11、6 个 artifact：慢门电池日志、保全复核 log/json、`summary.json`、`scripts/check_preserved_payloads.py`、`scripts/run_gate_battery.py`，tags `P11/release-lineage/preserved-payloads/slow-gate/verification`）→ **entries 604**；水位线 `evidence-index-watermark.json` 由 603/e608 上调到 **604/e609**（`note` 保留）。
- 哈希连带：`scripts/run_gate_battery.py` 修改后被 41 条历史条目登记为 artifact，按 `scripts/revise_artifact_hashes.py --registered-by e609 --round 313` 逐条追加修订（`fcdb978c… → 7d24900e…`，13,173 B），收据 `.tmp/e609/revise-battery.json`。
- 边界：未改产品源码、未构建、未暂存/提交/推送；`dist/preserved/` 仅读，未动任何保全文件。
- 整体仍 NOT_ACCEPTED。待裁项不变（R-73 E 类补丁、R-70 引擎口径、rev1 清单提交、4 张 png、推送、R-60 口径）。

### Round 314 实施进展（e610）

- 对象：goal §11 第 6 项（真实模型调用与费用汇总）。三份冻结证据逐笔对账：`evidence/p081-ledger.jsonl`、`evidence/p081-ledger.usage_audit.jsonl`、`evidence/p081-summary-final.json`。
- 复算结论（`scripts/check_p081_cost_ledger.py` → `RESULT: PASS`）：224 行 = 112 reserve + 112 settle；settle 与审计的 `call_id` 集合一致；逐笔合计 **6.4916082 USD** 与小结相等；P0 2 次 1.4460679、P1 100 次 4.5995255、P2 10 次 0.4460148；唯一 `estimated` 行（P0 首调）记 1.39996032，按 usage 实算 0.03025968 ⇒ 多计 1.36970064；其余 111 条按 1.32 / 3.96 每百万复算误差 < 1e-6；合计 6.4916082 < 硬上限 50；provider 只有 deepseek。
- 固化：该门接入 `run_gate_battery.py` 的 `GATES`，电池 **55 → 56 门**（53 pass / 3 known-fail）；`check_adjudication_request_facts` 的电池计数断言随之上调，裁定请求文档同步写 56 门 / 53 pass。
- 边界：不证明模型输出质量，Q6 的跨 provider 覆盖仍缺（anthropic 无 key，用户裁定 DeepSeek-only）。

#### Round 314 收尾（e610，2026-12-01）

- 登记：`evidence-index.json` 追加 e610（round 314、kind verification、phase P09、4 个 artifact：复算日志、`summary.json`、`scripts/check_p081_cost_ledger.py`、`scripts/run_gate_battery.py`，tags `P09/Q6/cost-ledger/recomputable/verification`）→ **entries 605**；水位线 `evidence-index-watermark.json` 由 604/e609 上调到 **605/e610**。
- 哈希连带：`scripts/run_gate_battery.py` 与请求文档被多批历史条目登记，按 `--registered-by e610 --round 314` 逐条追加具名修订（收据 `.tmp/e610/revise-battery.json`、`.tmp/e610/revise-request.json`）。
- 边界：未改产品源码、未外呼、未暂存/提交/推送；`dist/preserved/` 与 p081 证据仅读。
- 整体仍 NOT_ACCEPTED。待裁项不变（R-73 补丁、R-70 引擎口径、rev1 清单提交、4 张 png、推送、R-60 口径）。

### Round 315 实施进展（e611）

- 对象：goal §11 第 1 项「安装产物及其 SHA-256」。此前只有人读清单，磁盘上的安装器/载荷 exe 被覆盖或保全拷贝出错时无人发现。
- 新门 `scripts/check_installer_identity.py`（只读）：① `release-manifest.json` 的已发布集（`installer`＝r126 default、`test_variant`＝r126 noreg、`bundle.exe`）必须能在磁盘上找到逐字节相同的候选（登记路径优先，其次 `dist/preserved/*/` 保全拷贝，命中路径打印）；② 9 份 `dist/installer/manifest-*.json` 自带 `setup_sha256`/`setup_bytes` 与在场安装器一致，缺席仅 `[skip]`；③ 最新 default manifest 的 `app_exe_sha256`/`app_exe_bytes` 与 `dist/XuanJiZi/XuanJiZi.exe` 一致。
- 结果：`RESULT: PASS (14 artifact(s) match their recorded sha256/bytes; released=4 installer_manifests=9 current_payload=yes)`，3.9 s。负向自检（`evidence/e611-raw/negative_control.py`，两处登记哈希各翻一位）→ `RESULT: FAIL (5 artifact identity mismatch(es))`，点名 installer / test_variant / noreg_variant / bundle.exe / manifest-20261128r131.json。
- 事实修正留痕：`dist/XuanJiZi/XuanJiZi.exe` 已不是 r126 载荷（现为 r131 候选 `c24cfdc5…` / 18,501,705 B），已发布载荷 exe `491734fa…` 只在 `dist/preserved/r126-20261117/payload/` 命中；门据此把「登记路径」降为首选候选而非唯一候选。
- 接入：`GATES` 56 → **57 门**（54 pass / 3 known-fail），`check_*` 覆盖 **59 门 / 未声明 0**；runbook 新增 §234。

#### Round 315 收尾（e611，2026-12-01）

- 登记：`evidence-index.json` 追加 e611（round 315、kind verification、phase P11、**7 个 artifact**：`installer-identity.log`、`installer-identity.json`、`negative-control.log`、`negative_control.py`、`summary.json`、`scripts/check_installer_identity.py`、`scripts/run_gate_battery.py`）→ **entries 606**；水位线 605/e610 → **606/e611**。
- 哈希连带：`scripts/run_gate_battery.py` 43 条、请求文档 60 条、runbook 若干、水位线 13 条，均按 `--registered-by e611 --round 315` 追加具名修订（收据 `.tmp/e611/revise-*.json`）。
- 边界：只证明「磁盘上的装机产物就是登记的那一份」，不证明能装/能跑/能卸载（M1/M2 实机回执职责），不把 r126 已发布状态推成 r131。未改产品源码、未构建、未暂存/提交/推送。
- 整体仍 NOT_ACCEPTED。待裁项不变（R-73 补丁、R-70 引擎口径、rev1 清单提交、4 张 png、推送、R-60 口径）。

### Round 316 实施进展（e612）

- 对象：e611 的装机身份门缺 pytest 行为回归（只有证据目录里的负向自检），且 runbook §28 的清单/用例数还停在 40 文件 / 574 收集。
- 新增 `tests/test_installer_identity.py` 6 例：一致树（4 件）PASS；`setup_sha256` 漂移 → FAIL 点名 manifest；`app_exe` 与载荷 exe 不符 → FAIL 点名 `current_payload`；旧构建目录被清理 → `[skip]` 但整体 PASS；工作副本被换、已发布那份在 `dist/preserved/` → 命中保全拷贝并打印路径；`--json-out` 明细结构。结果 **6 passed / 0.41 s**。
- §28 同步：`scripts/check_runbook_regression_list.py` 的 `CANONICAL` 40 → 41，§28 命令增 `tests/test_installer_identity.py`，预期收集数 574 → 604，并更正「本机实测」句为 **604 passed / 0 skipped / 0 xfail（52.03 s）**；`--check-count` → PASS（files=41 canonical=41 claimed=604 collected=604）。

#### Round 316 收尾（e612，2026-12-01）

- 登记：`evidence-index.json` 追加 e612（round 316、kind verification、phase P11、6 个 artifact：§28 全跑日志、新用例日志、清单核对日志、`summary.json`、`tests/test_installer_identity.py`、`scripts/check_runbook_regression_list.py`）→ **entries 607**；水位线 606/e611 → **607/e612**。
- 哈希连带：请求文档（台账/最近工程轮/水位线句）、水位线、`check_runbook_regression_list.py` 逐条追加具名修订（收据 `.tmp/e612/revise-*.json`）；runbook 走滚动 refresh。
- 边界：未改产品源码、未重建安装器、未暂存/提交/推送。整体仍 NOT_ACCEPTED，待裁项不变。

### Round 317 实施进展（e613）

- 对象：R-73 的两处连接泄漏。A 侧在验证脚本 `scripts/verify_quickstart_flow.py`（`_db_snapshot`、`_seed_fixture` 用 `with sqlite3.connect` 退出不关闭），B 侧在产品 `data_store.py:2216-2223`（`os.replace` 前删 `-wal/-shm` 只吞 `FileNotFoundError`）。
- 只做 A（验证工具，e505 先例）：两处改显式 `close()`，`_seed_fixture` 补 `commit()`；`data_store.py` 未改。同树 A/B：改前冷启动 1 failed / 24 passed（`PermissionError` at `data_store.py:2221`），改后 25 passed / 3.99 s；flow 脚本自身 RESULT: PASS。
- 意义：单文件冷启动的常红不再由脚本自伤引起，R-73 的 B 侧（产品健壮性）判定不被掩盖，继续保持 open 等授权。

#### Round 317 收尾（e613，2026-12-01）

- 登记：`evidence-index.json` 追加 e613（round 317、kind engineering_round、phase P10、8 个 artifact：改前/改后冷启动日志、flow 全流程日志、unified diff、改前/改后脚本副本、`summary.json`、现行 `scripts/verify_quickstart_flow.py`）→ **entries 608**；水位线 607/e612 → **608/e613**。
- 注册表：R-73 追加 progress（A 已落、B 待授权、保持 open）；R-32 追加 progress（澄清「24 vs 25」，第 25 节点未丢，冷启动常红的根因是这条泄漏）。
- 哈希连带：`scripts/verify_quickstart_flow.py`、`residue-registry.json`、请求文档逐条 revise（收据 `.tmp/e613/revise-*.json`）。
- 边界：未改产品源码、未改测试断言、未暂存/提交/推送。

### Round 318 实施进展（e614）

- 对象：现行工作树（含 e613 的验证脚本改动）上的全量非 E2E 套件。
- 结果：4 failed / 4536 passed / 6 skipped / 11 deselected / 1 xfailed / 876.62 s；4 条红全为冻结链（R-04、R-05、R-66×2）。
- 与 e607 对照：第 5 条红（adjudication-request 水位过期）已在 e607 修复；新增 passed 来自 e612 的 6 个身份门用例与 e613 的冷启动第 25 例。

#### Round 318 收尾（e614，2026-12-01）

- 登记：`evidence-index.json` 追加 e614（round 318、kind verification、phase P09、artifacts `fullsuite-non-e2e.log` 24,570 B + `summary.json` 1,848 B）→ **entries 609**；水位线 **609/e614**；请求文档三处同步且 R-73 行注明 A 已落、B 待授权。
- 边界：不含 E2E；不改变 e323 作为对外冻结基线的口径；未改产品源码、未暂存/提交/推送。

### Round 319 实施进展（e615）

- 对象：runbook §28 有界回归清单。`tests/test_verify_quickstart_flow.py` 承载「文档端点必须被真调用」硬契约，此前因自身连接泄漏常红而未列入。
- 改动：`CANONICAL` 41 → 42；§28 命令加该文件；预期 604 → 629 passed；实测行改 629 passed / 60.18 s。
- 结果：结构门 PASS、`--check-count` PASS（collected 629）、实跑 629 passed / 0 skipped / 0 xfail。

#### Round 319 收尾（e615，2026-12-01）

- 登记：`evidence-index.json` 追加 e615（round 319、kind engineering_round、phase P11、5 artifact：三份日志、`summary.json`、`scripts/check_runbook_regression_list.py`）→ **entries 610**；水位线 **610/e615**；请求文档三处同步。
- 边界：未改产品源码、未改测试断言；该测试文件仍未跟踪，提交待 R-70 授权。

### Round 320 实施进展（e616）

- 意图：堵住 e608 记录的真空洞——契约测试是「文档 ⊆ 已演练」的全称命题，文档解析变空集时真空通过。
- 做法：新增 `tests/test_quickstart_contract_floor.py`，12 个契约骨架端点（auth login/logout/status、admin backup/restore/audit、chart delete/export/versions/versions/{version}、client delete、archive get）作为常量，断言「必须在文档解析结果里」且「必须在 EXERCISED 里」。
- 负向自检：隔离树 baseline 2 passed；m1 `documented_endpoints()` 恒空集 → 红；m2 EXERCISED 去掉 `('POST','/api/admin/restore')` → 红。
- 连带：`CANONICAL` 42 → 43；§28 预期 629 → 631；实跑 631 passed / 56.15 s。

#### Round 320 收尾（e616，2026-12-01）

- 登记：`evidence-index.json` 追加 e616（round 320、kind engineering_round、phase P11、9 artifact：六份日志/脚本、`summary.json`、新测试文件、`scripts/check_runbook_regression_list.py`）→ **entries 611**；水位线 **611/e616**；请求文档三处同步。
- 边界：未改产品源码、未改既有测试断言；新测试文件在 git 里是 `??`，与 R-70 一并待授权。

### Round 321 实施进展（e617）

- 动因：E2E 独立日志停留在 e607，其后 e613（验证脚本连接泄漏）、e615（§28 清单 +25 条）、e616（+2 条契约下界）都改动了 `scripts/`、`tests/`；端到端证据需要重新绑定现行树。
- 结果：`pytest -m e2e` → **11 passed / 4573 deselected / 40.93 s / rc=0**；deselect 增加 32 条来自上述三批新增用例。

#### Round 321 收尾（e617，2026-12-01）

- 登记：`evidence-index.json` 追加 e617（round 321、kind verification、phase P09、2 artifact：`e2e.log`、`summary.json`）→ **entries 612**；水位线 **612/e617**；请求文档三处同步。
- 边界：不替代全量非 E2E（现行树见 e614），不改变 e323 对外基线口径；未改产品源码、未暂存/提交/推送。

### Round 322 实施进展（e618）

- 意图：R-49 的 clear_when 含一条文档义务（安装说明写明网络位置/受限令牌会话下 GUI 可能失败、REST 仍可用），属可自主完成的交付内容。
- 现场：`docs/user/known-limitations.md` §4.3 仍写「本机 `import clr` 也失败，不能区分会话隔离/CLR 绑定/打包缺件」——e517 已实测推翻该未知状态。
- 改写：§4.3 给出根因（G: 卷 `Assembly.LoadFrom` → `NotSupportedException 0x80131515`；复制到 C: 卷 `LOADFROM_OK`；3.1.0.0 / 445,952 B / .NET Framework 4.8.04084 / 无 CoreCLR）与规避（本地固定卷；受限令牌/网络位置会话用 `--server-only` + 浏览器），并把「仍未完成」收窄为干净 Windows 中等完整性桌面的窗口回执；`quickstart.md` 安装一节加同一条警告。
- 门禁：`check_user_docs_contract` PASS（claims 40）、`check_doc_citations` PASS（304 路径）、`check_doc_identity` PASS。

#### Round 322 收尾（e618，2026-12-01）

- 登记：`evidence-index.json` 追加 e618（round 322、kind engineering_round、phase P11、2 artifact：两份用户文档）→ **entries 613**；水位线 **613/e618**；请求文档三处同步，并给 §2C 那句「还不能区分」补上 e517 的后续结论。
- 注册表：R-49 追加 progress（round 322，文档侧已落，GUI 回执仍缺，保持 open）。
- 边界：未改产品源码；R-49 的 clear_when 未满足（缺实机回执），不得据此关闭。

### Round 323 实施进展（e619）

- 冲突：用户文档两处写「卸载后安装目录清空」（`known-limitations.md` §3、`p11-packaging-checklist.md` §2.4），与 e532（2026-11-25 受控实测，r130-noreg、显式目录）不符：卸载 rc=0 后仍留 `unins000.exe` 4,465,142 B，再卸载 rc=1，再装 rc=0，用户库哈希不变。
- 处置：只改文档、不改安装器。`known-limitations.md` §3 增加实测段并注明与 2026-10-27 旧观测冲突；`p11-packaging-checklist.md` §2.4 追加勘误块。R-60 保持 open。
- 门禁：`check_user_docs_contract` PASS（40）、`check_doc_citations` PASS（304）、`check_doc_identity` PASS。

#### Round 323 收尾（e619，2026-12-01）

- 登记：`evidence-index.json` 追加 e619（round 323、kind engineering_round、phase P11、4 artifact：两份用户文档、`doc-diff-quotes.json`、`summary.json`）→ **entries 614**；水位线 **614/e619**；R-60 追加 progress；请求文档三处同步。
- 边界：不判定残留可否接受；未改安装器、未改产品源码。

### Round 324 实施进展（e620）

- 缺口：`verify_chart_acceptance.py`（D0–D4）与 `generate_solar_terms.py --check` 没有 `RESULT:` 行，因此从未进过每轮电池；引擎/节气表回归时其余门可以全绿。
- 做法：新增 `scripts/check_chart_correctness.py`（只读，跑这两条并按 rc + 通过标记给 RESULT），接入 `GATES` 57 → 58 门。
- 实测：PASS / 11.4 s。D2 2315 案例 4630 检查 0 fail；D3 日期 1080、时刻 1080、切换 2160 全 0 错（表 4872 条）；D4 4319 案例 0 fail；节气表校验 PASS；负向自检 标记缺失/rc 非零 打红、全绿通过。
- 连带：请求文档电池行改「58 门：55 pass / 3 known-fail」；`run_gate_battery.py` 43 条历史登记 revise。

#### Round 324 收尾（e620，2026-12-01）

- 登记：`evidence-index.json` 追加 e620（round 324、kind engineering_round、phase P09、5 artifact）→ **entries 615**；水位线 **615/e620**；请求文档三处同步。
- 边界：只证明两条检查当前通过；不重算锚点、不替代排盘用例、不改 R-36 判据。

### Round 325 实施进展（e621）

- 缺口：S4 要求真实多进程竞争测试；既有用例是同进程线程 + 桩模型，只覆盖 `_ARCHIVE_INFLIGHT` 的等待-复用。
- 做法：`tests/test_stability_s4_multiprocess.py` —— 10 个独立 OS 进程对同一 SQLite 库、同一 `condition_key` 各自 candidate → validated → published；断言 1 份 published、9 份 `ArchiveConflictError`、无半成品、published 事件仅 1 条。
- 实测：2.06 s，连跑三次稳定（1.76/1.82/1.84 s）；与单进程 S4 合计 3 passed / 4.01 s。
- 负向自检：把唯一部分索引换成同名非唯一索引后 10 进程全部发布成功（PASS）；直接 DROP INDEX 无效，因为 `data_store` import 时执行 `init_db()` 会重建索引。
- 连带：`CANONICAL` 43 → 44；§28 预期 631 → 632；实跑 632 passed / 60.94 s。

#### Round 325 收尾（e621，2026-12-01）

- 登记：`evidence-index.json` 追加 e621（round 325、kind engineering_round、phase P09、8 artifact）→ **entries 616**；水位线 **616/e621**；请求文档三处同步。
- 边界：只覆盖同条件发布这一条跨进程路径；模型调用面仍是离线桩，不改变 S4 的 provider 侧结论。

### Round 326 实施进展（e622）

- 动因：全量非 E2E 上次是 e614；e615–e621 五轮都在改 `scripts/`、`tests/`、runbook §28 与电池清单，需要确认没有连带红。
- 结果：**4 failed / 4571 passed / 6 skipped / 11 deselected / 1 xfailed / 836.12 s / rc=1**。4 条红与 e614 相同，全是 e323 冻结链（R-04、R-05、R-66×2）。
- 收集数：4558 → 4593（+35）；其中 3 条为 e616/e621 新增用例函数，其余为同期参数化增长，未逐项归因。

#### Round 326 收尾（e622，2026-12-01）

- 登记：`evidence-index.json` 追加 e622（round 326、kind verification、phase P09、2 artifact：`fullsuite-non-e2e.log`、`summary.json`）→ **entries 617**；水位线 **617/e622**；请求文档三处同步。
- 边界：不含 E2E；不改变 e323 冻结基线地位；未改产品源码、未暂存/提交/推送。

### Round 327 实施进展（e623）

- 动因：F 项需要一个确定事实——候选 r131 与运行时源码的先后关系。R-36 只笼统写「载荷早于源码」。
- 方法：76 个跟踪运行时模块逐个与 `dist/XuanJiZi/_internal/` 同名文件比 sha256，并在 r131/r126 两个 exe 中搜 R-66 别名常量与别名键。
- 结果：15 same / 1 different / 60 仅以 PYZ 形式存在。唯一不同的 `knowledge-base/bazi_kb.py`：工作树 23,888 B `cbab5517…`（含 `_GEJUE_CATEGORY_ALIASES` ×4），r131 载荷 22,945 B `a025903a…`（0 处）；载荷 mtime 15:06:12，工作树 16:52:54（即 e602 的别名归一）。
- 结论：直接发布 r131 会复现 R-66 症状（旧分类名查询静默返回空）；采用别名方案必须先重建载荷。

#### Round 327 收尾（e623，2026-12-01）

- 登记：`evidence-index.json` 追加 e623（round 327、kind verification、phase P11、4 artifact）→ **entries 618**；水位线 **618/e623**；R-36、R-66 各追加 progress；请求文档三处同步。
- 边界：只钉住该文件与两个 exe 的常量缺口；60 个 PYZ 内模块未逐字节比对；R-36 clear_when 不变。

### Round 328 实施进展（e624）

- 动因：R-70 需要事实支撑，而引擎只以 PYZ 形式在 exe 内，静态比对无法判断 r131 装的是哪份引擎。
- 方法：`--server-only` 启动候选载荷（8125 端口），`POST /api/chart` 读 `calc_version` 与 `dayun_summary.starting_age`；同一输入分别跑工作树引擎与 `git show HEAD:bazi_calculator.py` 副本。
- 结果：载荷 `calc_version=chart-core-2026.10`、起运 8.3；工作树 8.3；HEAD `None` / 8.7（差 0.4 年）。
- 结论：r131 载荷已包含 R-70 的未提交引擎改动 —— 发布 r131 = 发布未提交代码；按 HEAD 交付必须重建。

#### Round 328 收尾（e624，2026-12-01）

- 登记：`evidence-index.json` 追加 e624（round 328、kind verification、phase P11、5 artifact）→ **entries 619**；水位线 **619/e624**；R-70 追加 progress；请求文档三处同步。
- 边界：单样本确认身份与起运年龄，不做全量四柱对比，不判断哪份更正确（属 R-70 裁定）。

### Round 329 实施进展（e625）

- 动因：核工作树与 HEAD 的差距时，先要回答「验证体系在提交树里存不存在」。
- 普查：1575 个未跟踪条目 / 71 个已跟踪修改；根目录 1114（648 .py、278 .pdf、87 .log、71 .json，探针与产物）、`tests/` 210、`scripts/` 108、`docs/` 48、`knowledge-base/` 6。
- 关键比例：runbook §28 的 **44/44** 用例未跟踪；电池 **60/60** 门未跟踪；`tests/*.py` 已跟踪 146 / 未跟踪 208；`scripts/*.py` 已跟踪 75 / 未跟踪 108。
- 结论：HEAD 克隆里没有任何门禁，全部证据只能由这份工作树复现；登记新残留 **R-74**（open / process / high / blocks_delivery=true）。

#### Round 329 收尾（e625，2026-12-01）

- 登记：`evidence-index.json` 追加 e625（round 329、kind verification、phase P12、2 artifact）→ **entries 620**；水位线 **620/e625**；注册表 items 100 / open 33。
- 边界：只统计跟踪状态，不判断入库范围，不执行 git 写操作；不改变 R-70、R-32 的既有结论。

### Round 330 实施进展（e626）

- 问题：R-74 只说了「未跟踪」，没说「缺多少、缺什么」。本轮算跑通 §28 + 电池的文件闭包。
- 方法：入口 = §28 的 44 个用例 + 电池 60 个门；ast 解析一级 import 递归展开 + 配置文件，得 129 个文件；逐项查跟踪状态。
- 结果：tracked 15 / **untracked 114**（`scripts/` 63、`tests/` 45、根目录 6）。
- 产品层事实：工作树 `api_server.py:53-56,60` import 的 6 个根模块（analysis_conditions、analysis_validator、rule_registry、archive_contract、deepseek_profile、user_data）在 HEAD 中不存在，HEAD 的 api_server.py 也无这些 import → HEAD 是更旧代码库，非本版交付物。

#### Round 330 收尾（e626，2026-12-01）

- 登记：`evidence-index.json` 追加 e626（round 330、kind verification、phase P12、4 artifact）→ **entries 621**；水位线 **621/e626**；R-74 追加 progress。
- 边界：闭包不含运行时字符串加载的文件；不做 git 写操作；不判断入库范围（待裁定）。

### Round 331 实施进展（e627）

- 缺陷：源码身份门声称绑定交付版本，但文件集只取 `git ls-files`（46 个），漏掉被 `api_server.py:53-56,60` 与 `claude_api.py` import、却仍未被跟踪的 6 个根模块。
- 修法：`scripts/record_source_identity.py` 的 `product_files()` 改为「跟踪的产品面 ∪ 被跟踪模块 import 的未跟踪根模块」，`source-identity.json` 重录为 **52 条**（`identity_sha256` `02abab26…` → `b134465f…`）。
- 负向自检：改动 `analysis_conditions.py` 一个字节 → `RESULT: FAIL (2 issue(s))`；还原 → `RESULT: PASS (0 issue(s))`，sha256 回到 `f544997b3ff512ab…`。

#### Round 331 收尾（e627，2026-12-01）

- 登记：`evidence-index.json` 追加 e627（round 331、kind engineering_round、phase P12、5 artifact）→ **entries 622**；水位线 **622/e627**；R-74 追加 progress。
- 边界：只让身份集覆盖到位；是否入库仍待 R-74 裁定；未做任何 git 写操作。

### Round 332 实施进展（e628）

- 意图：R-70 需要「交付哪份引擎」的裁定，此前只有单例证据（e624：起运 8.3 vs 8.7）。
- 做法：300 个随机命盘，两个引擎同进程对比 `calculate_dayun` 的 starting_age；再对 1984/1990/2000/2010 的 12 个「节」比表值与 HEAD 近似公式。
- 结果：**266/300 不同**，15 个 |Δ|≥9.5 年；HEAD 公式对 48 个节平均错 **22.1 h**、最坏 **51.2 h**（1990 清明）。
- 机制：工作树 `_find_jie_junction` 用 `solar_terms.json` 表 + 跨年检索；HEAD 用 `_solar_term_jd()` 近似公式且只在出生年内找候选（找不到回落 15 天）。
- 含义：按 HEAD 交付等于退回节气精度修复；r131 载荷已含该修复。

#### Round 332 收尾（e628，2026-12-01）

- 登记：`evidence-index.json` 追加 e628（round 332、kind verification、phase P11、4 artifact）→ **entries 623**；水位线 **623/e628**；R-70 追加 progress。
- 边界：只比起运/首运年龄；不判定命理口径正误；未改产品源码、未做 git 写操作。

### Round 333 实施进展（e629）

- 问题：待裁定项分散在 A–G 与 2B–2I 十余个小节，回答成本高，而卡点已连续多轮只剩裁定。
- 做法：请求文档新增 §0「一页裁定清单」，八行（A/B/C/D/E/F/2G/2I），每行给出「只需决定什么 / 执行方建议与理由 / 不裁的后果」。
- 修编号冲突：新增的 R-74 小节原写作 `### 2H.`，与既有 2H（R-61，Round 240）重复，改为 `### 2I.`。
- 建议要点：F 按工作树引擎交付（e628 量化：HEAD 节气公式平均错 22.1 h、最坏 51.2 h）；2I 分批入库（否则 §28 与电池不在提交历史）。

#### Round 333 收尾（e629，2026-12-01）

- 登记：`evidence-index.json` 追加 e629（round 333、kind engineering_round、phase P12、2 artifact）→ **entries 624**；水位线 **624/e629**。
- 边界：清单只是索引与建议，不改变任何裁定状态；执行方不自签。

### Round 334 实施进展（e630）

- 问题：R-73 B 侧补丁只有未验证的草案；让用户为「没跑过的补丁」签字不合理。
- 做法：隔离副本（`.tmp/e630/iso` 补丁版 / `iso_unpatched` 对照版）真打补丁（`_unlink_with_retry`，20×50 ms + `gc.collect()`，超时先删 staging 再抛），用两个驱动分别造「真活动连接」与「引用环未回收」。
- 结果：真活动连接两版都失败，但打补丁后 1.01 s 抛且残骸 0（对照版 0.02 s 抛且残骸 1）；引用环场景对照版失败、补丁版 0.1 s 恢复成功且 integrity ok；两份既有测试均 51 passed。
- 仓库状态：`data_store.py` 未改；补丁 `evidence/e630-raw/r73-b.patch`。

#### Round 334 收尾（e630，2026-12-01）

- 登记：`evidence-index.json` 追加 e630（round 334、kind verification、phase P10、8 artifact）→ **entries 625**；水位线 **625/e630**；R-73 追加 progress。
- 边界：未覆盖并发/多进程恢复；引用环只是 GC 延迟的一种模型；补丁等待 E 项裁定后才应用。

### Round 335 实施进展（e631）

- 背景：R-27 的残留描述已过期（`static/js/auth.js` + `app.js` 的 `initAuth()` 已实现），但残留仍 open，需要独立复核而不是读代码判断。
- HTTP 链路（BAZI_API_KEY 已设）：未认证 401 → 错 key 401 → 正确 key 200（下发 `bazi_session`）→ 带 cookie 200 → 登出 200 → 登出后 401。
- 浏览器链路（真实 Chromium）：覆盖层出现（标题「需要登录」）→ 错 key 提示「Key 无效」→ 正确 key 后覆盖层消失、页内 `/api/charts` 200 → 刷新免登录。
- 既有测试 `tests/test_e2e_auth_login.py`：4 passed。
- 载荷：r131 候选含 `static/js/auth.js` 与 `initAuth`；r126 已发布载荷两者皆无 → R-27 保持 open，卡点为「发布哪份载荷」（F 项）。

#### Round 335 收尾（e631，2026-12-01）

- 登记：`evidence-index.json` 追加 e631（round 335、kind verification、phase P10、5 artifact）→ **entries 626**；水位线 **626/e631**；R-27 追加 progress。
- 边界：未在 r131 安装后的干净实机复核；未验证会话 cookie 被窃重放等安全属性（e398 有阶段结论）。

### Round 336 实施进展（e632）

- 问题：C 项要裁「采用 kb-20261127-r67 候选并重新冻结」，但没人算过重冻结要改什么。
- 做法：只读副本重算（`p8_kb_snapshot.run_equivalence`、`p8_probe.run_probe`），与冻结产物逐字段比对。
- 结果：`kb_snapshot.db` 与磁盘一致（`071504d2…`）；source `bazi_kb.db` 已由 `115bace4…` 变 `3bed354c…`；候选 `7b45ab86…` / 737,280 B。采用候选后等价性摘要 59/59 不变但 6/59 命中数变；`computability_probe` 重生成 19/58 项 `days_to_junction` 变（R-70 节气口径）。
- 结论：重冻结需 4 处改动，且与 F 项（引擎口径）绑定 → C 与 F 必须同批或 F 先。

#### Round 336 收尾（e632，2026-12-01）

- 登记：`evidence-index.json` 追加 e632（round 336、kind verification、phase P08、4 artifact）→ **entries 627**；水位线 **627/e632**；R-66 追加 progress。
- 边界：只做副本重算，未修改任何冻结产物；未评估候选数据质量；命中数差异未逐条追因。

### Round 337 实施进展（e633）

- 问题：D 项要等 200 份人工标注；但在标签回来前没人验证过「判据拿到数据后是否可用」，这是最贵的那类返工。
- 做法：跑 `scripts/q2_core_judgment_score.py` 三组彩排（空表、合成满分、合成 90%）+ 边界（190/200 与 189/200）。
- 结果：空表 rc=1 / complete=false / missing 200×3；合成满分 metric 通过但 `PENDING_REVIEW` 且 `mechanical_checks_pass=false`（manifest 未绑定 + 4 项外部复核）；90% → `METRIC_NOT_MET`；0.95（Wilson 0.9104）通过、0.945（0.9042）被拦。
- 含义：判据不会假绿也不会自签；缺的是真标签与评审方。

#### Round 337 收尾（e633，2026-12-01）

- 登记：`evidence-index.json` 追加 e633（round 337、kind verification、phase P09、6 artifact）→ **entries 628**；水位线 **628/e633**；请求文档 §0 第 4 行补「判据已彩排可用（e633）」。
- 边界：合成标签由 key 生成，不作为 Q2 证据，不产生真实一致率。

### Round 338 实施进展（e634）

- 问题：跨版本数据兼容（goal §11 第 7 项 / P10 跨环境恢复）此前没有实测证据。
- 做法：当前源码建 18 表新库 → r126 已发布载荷 `--server-only` 读；旧载荷写新库 → 当前源码读。
- 结果：双向通过（health 200 / charts 1 / data 200；旧写后 charts 2、chart_versions 2，新源码可读）。
- 契约漂移：r126 `gender` 只接受 `male|female`，当前源码接受中文；其余入参未变。
- 附带：同一 exe 在 G: 盘不监听端口、C: 盘正常 → 复现 R-49 的卷位置根因。

#### Round 338 收尾（e634，2026-12-01）

- 登记：`evidence-index.json` 追加 e634（round 338、kind verification、phase P10、5 artifact）→ **entries 629**；水位线 **629/e634**；R-49 追加 progress。
- 边界：只验证读与旧写新读；未覆盖新表在旧载荷下的行为、真实安装包升级路径。

### Round 339 实施进展（e635）

- 缺口：`requirements-lock.txt`（154 条 pin）在全仓 0 处引用，锁不约束任何东西，环境漂移无从发现。
- 做法：新增 `scripts/check_dependency_lock.py`（锁 ≥50 条 / 锁内每条同版本存在 / 环境无锁外包），接入 `GATES`（58 → 59 门）。
- 实测：`RESULT: PASS (锁 154 条 pin 与当前环境逐条一致：missing=0 / extra=0 / drift=0)`。
- 负向自检：版本翻转 → 打红；删一 pin → 打红。
- 连带：改 `run_gate_battery.py` 使 45 条历史登记失效，已整批 revise；请求文档门数行 58 → 59 同步。

#### Round 339 收尾（e635，2026-12-01）

- 登记：`evidence-index.json` 追加 e635（round 339、kind engineering_round、phase P12、7 artifact）→ **entries 630**；水位线 **630/e635**。
- runbook 新增 §28.9 说明该门与两条负向自检。
- 边界：只绑定当前解释器；不证明锁在他机可安装，也不证明载荷与锁同源。

### Round 340 实施进展（e636）

- 缺口：REST 与 MCP 两个入口从未被同一份数据对照过。
- 做法：新增 `tests/test_entry_consistency.py`，三组样本 × 三类断言（四柱/日主、历法身份、起运口径）+ 反向校验（性别必须改变结果），10 passed。
- 发现：MCP `bazi_paipan` 对性别无校验，非 `'male'` 的取值（含中文「男」、`M`、`x`）一律按女命处理（逆排），与 REST 的 422 不一致 → 登记 **R-75**。
- 更正：e634 中「当前源码接受中文性别」的说法不成立，已在 e634 的 summary.json 改正。

#### Round 340 收尾（e636，2026-12-02）

- 登记：`evidence-index.json` 追加 e636（round 340、kind engineering_round、phase P05、4 artifact）→ **entries 631**；水位线 **631/e636**；`p01-p12-completion-matrix.md` 的 P05 行补 `e636` 与 `R-75`；请求文档 E 项补第三处候选。
- 边界：未覆盖 SSE 流式端点与 MCP 其余工具；未验证性别取值对十神/神煞等下游字段的影响。

### Round 341 实施进展（e637）

- 动机：R-75 说明「两个入口是否同源」从未被验证；本轮把 MCP 工具与 REST `/api/tools/*`、`/api/kb/*`、`/api/solar-time` 逐对照。
- 结果：8 对全部逐字段相等，新增 `tests/test_entry_tools_parity.py`（8 passed）并入 §28（45 文件 / 640 passed / 57.5 s）。
- 发现：**R-76** 案例检索 dense 分支在模型未就绪时联网拉权重，单次请求阻塞 90 s 以上（整文件跑测挂起 >600 s），无离线降级 → 该工具未纳入对照。

#### Round 341 收尾（e637，2026-12-02）

- 登记：台账追加 e637（round 341、kind engineering_round、phase P05、8 artifact）→ entries 632；水位线 632/e637；请求文档三处同步；R-76 登记（残留 102 / open 35）。
- 边界：逐字段相等不等于语义等价；未覆盖 case search（原因见测试文件）。

### Round 342 实施进展（e638）

- 缺口：R-49 缺「GUI 能否起来」的实机回执。
- 做法：r131 候选载荷（`c24cfdc5…`）静默装到 `C:\dsh_tmp\m2gui\app`，不带 `--server-only` 启动；观察进程、窗口句柄/标题、PrintWindow 截图、REST 健康与命盘列表，再卸载核残留。
- 结果：窗口句柄 5771452、标题「玄机子 · 八字命理分析」、1400×900，截图可见完整命盘；`/api/health` 200、`/api/charts` 114 条；卸载 rc=0、目录清空。
- 意义：G: 卷失败（e517）与 C: 卷成功用同一份载荷，卷位置根因坐实；e618 的文档规避说法获得正向证据。

#### Round 342 收尾（e638，2026-12-02）

- 登记：台账追加 e638（round 342、kind verification、phase P11、8 artifact）→ entries 633；水位线 633/e638；R-49 追加 progress。
- 边界：同机同会话，非干净 Windows、非默认目录安装；只验证起窗与只读页面，未点击交互、未跑 M2 四步全流程。

### Round 343 实施进展（e639）

- 缺口：P11 要求核对「PDF 在 frozen 模式的执行」与「字体许可与呈现」，此前只在源码态验证过 PDF。
- 做法：r131 载荷装机后 `--server-only` 起服务，离线排盘 + `/api/analyze/pdf`（自带结论、不触模型）→ 下载 PDF → pypdf 抽取文本与字体资源。
- 结果：7 页 / 173,860 B / 1415 字符可抽取 / 中文可检出 / 字体子集 KaiTi+SimHei；卸载干净。
- 连带发现：带 MOTW 的安装器从 G: 盘静默安装失败（rc=1，实为安全警告对话框），本地卷 `Unblock-File` 后正常 → 已写进 quickstart；字体许可未确认 → **R-77**。

#### Round 343 收尾（e639，2026-12-02）

- 登记：台账追加 e639（round 343、kind verification、phase P11、6 artifact）→ entries 634；水位线 634/e639；R-77 登记（103 条 / open 36）；请求文档 §0 第 10 行 + §2K。
- 边界：未接真实模型分析；未在干净 Windows 下复跑；无 pdftoppm/pymupdf，未做像素级渲染核对。

### Round 344 实施进展（e640）

- 缺口：覆盖升级只测过 r126→r128（e442，noreg、隔离目录）；候选 r131 覆盖已发布 r126 的 default 路径未测。
- 做法：r126 default 装机建盘 → r131 候选 default 覆盖同目录 → 读旧盘、建新盘、查库结构 → 卸载。
- 结果：升级 rc=0；旧盘可读；库迁移到 20 表且 integrity ok；新盘 `calc_version=chart-core-2026.10`；卸载清空安装目录、保留用户库。
- 文档：`migration-upgrade-recovery-record-20261031.md` 新增 §3.2。

#### Round 344 收尾（e640，2026-12-02）

- 登记：台账追加 e640（round 344、kind verification、phase P11、10 artifact）→ entries 635；水位线 635/e640。
- 边界：同机 C: 卷自定义目录；未测干净 Windows、升级失败回退、默认目录 default 变体。

### Round 345 实施进展（e641）

- 缺口：备份/恢复只在源码态与快速启动流验证过，安装后的载荷没跑过。
- 做法：r131 候选装机 → 建 2 条命盘 → `/api/admin/backup` → 建第 3 条 → `/api/admin/restore` → 再 restore 自动生成的 pre-restore 快照 → 纯文本文件做负向。
- 结果：备份 311,296 B 一致快照；restore 回到 2 条且 `/data` 可读；再 restore 回到 3 条（恢复可撤销）；负向 400 且库健康；卸载清空安装目录、保留用户库与快照。

#### Round 345 收尾（e641，2026-12-02）

- 登记：台账追加 e641（round 345、kind verification、phase P10、12 artifact）→ entries 636；水位线 636/e641。
- 边界：同机同盘；未覆盖跨机搬运、磁盘损坏、恢复中断电。

### Round 346 实施进展（e642）

- 缺口：故障矩阵缺「用户库损坏」这一格。
- 做法：A 组把 bazi.db 换成 4096 字节非 sqlite 内容后启动；B 组库不存在启动；对比健康检查与退出行为。
- 结果：A 组启动即抛 `sqlite3.DatabaseError: file is not a database`（data_store.py:2249 模块级 init_db）并退出，health 000；B 组自动建库、health 200。
- 登记 **R-78**：损坏库没有可读提示、没有指向 pre-restore 快照/备份恢复的指引；请求文档 §0 第 11 行 + §2L。
- 说明：本轮 C: 卷不可写，故为源码态；载荷走同一段代码。

#### Round 346 收尾（e642，2026-12-02）

- 登记：台账追加 e642（round 346、kind verification、phase P10、4 artifact）→ entries 637；水位线 637/e642；残留 104 / open 37。
- 边界：未测「库被独占锁」「目录不可写」两种相邻故障。

### Round 347 实施进展（e643）

- 缺口：e642 只测库损坏；相邻状态（库路径非法、零字节库、外部写锁）未测。
- 结果：库是目录 → 启动 rc=1（`unable to open database file`，无提示）；零字节文件 → 正常初始化（health 200、278,528 B）；外部写锁 → 读 0.0 s 不受影响、写静默阻塞 24.1 s 后才 200。
- 含义：R-78 的修法需覆盖「启动期不可读」与「运行期写阻塞无反馈」两类表现，已写入 R-78 progress。

#### Round 347 收尾（e643，2026-12-02）

- 登记：台账追加 e643（round 347、kind verification、phase P10、10 artifact）→ entries 638；水位线 638/e643。
- 边界：源码态；未测多写者排队、WAL 检查点异常、只读文件系统。

### Round 348 实施进展（e644）

- 缺口：全量非 E2E 独立日志停在 e622；e636/e637 新增 18 条用例后未复算。
- 结果：4 failed / 4589 passed / 6 skipped / 11 deselected / 1 xfailed / 825.07 s；失败集合与 e622 完全一致（R-04、R-05、R-66×2），passed +18 正好对应两批新增用例。
- 环境：第 36 轮的 C: 写拒绝为瞬时状态，本轮 C: 卷/用户目录/Windows\Temp 均可写。

#### Round 348 收尾（e644，2026-12-02）

- 登记：台账追加 e644（round 348、kind verification、phase P09、2 artifact）→ entries 639；水位线 639/e644。
- 边界：不含 E2E（e617 独立 11 passed）；不改变 e323 对外基线口径。

### Round 349 实施进展（e645）

- 动机：R-P11-6（默认目录安装报 error 5 回滚）与 R-60（卸载残留 + 重复卸载 rc=1）都基于低完整性会话的观察；确认 C: 可写后重跑。
- 结果：默认目录安装 rc=0、HKCU 项与开始菜单快捷方式写入、GUI 从默认目录起窗（句柄 14026138、1400x900、截图）、health ok / 118 条命盘、卸载 rc=0 零残留、用户库哈希不变、重复卸载报「路径不存在」。
- 处置：**关闭 R-P11-6、R-60**（clear_when 均满足）；R-49 追加 progress（GUI 半侧已覆盖默认目录），仍缺 M2 四步与干净主机。

#### Round 349 收尾（e645，2026-12-02）

- 登记：台账追加 e645（round 349、kind verification、phase P11、9 artifact）→ entries 640；水位线 640/e645；残留 104 / open 35。
- 边界：同机同账号交互式会话；未在普通（非管理员）账号复跑。

### Round 350 实施进展（e646）

- 缺口：R-49 要求同一次默认目录安装既出 GUI 回执又出 M2 四步回执；四步此前未在同一台机上连续完成。
- 结果：安装 rc=0（HKCU 项与开始菜单快捷方式齐备）→ GUI 起窗 + health → REST 建盘 `f39bbcd38268` → 重启后仍读到（119 条）→ 按 UninstallString 卸载 rc=0、目录/注册表/快捷方式清空、用户库哈希不变。
- 附带：限流 429 带 `Retry-After`（设计行为）；一次 rc=1 系本人 cmd 引号错误，已在证据中说明。
- 处置：**关闭 R-49**（clear_when 三项满足）；open 35 → 34。

#### Round 350 收尾（e646，2026-12-02）

- 登记：台账追加 e646（round 350、kind verification、phase P11、8 artifact）→ entries 641；水位线 641/e646；残留 104 / open 34。
- 边界：同机同账号交互式会话；未在干净 Windows 主机复跑（R-P11-1/R-P11-4 仍 open）。

### Round 351 实施进展（e647）

- 动机：R-52 的 next_action 指向安全软件隔离取证；先核实本机是否存在此类软件。
- 结果：无 AV（Defender 模块缺失、SecurityCenter2 无 provider、无服务）；noreg 安装后 `unins000.exe` 4,465,142 B（`3ce7d049…`）与 `unins000.dat` 147,785 B 在位，运行应用后哈希不变，卸载成功后随目录消失。
- 处置：R-52 保持 open（同机不可复现，仍需干净主机隔夜放置）。

#### Round 351 收尾（e647，2026-12-02）

- 登记：台账追加 e647（round 351、kind verification、phase P11、6 artifact）→ entries 642；水位线 642/e647。
- 边界：同机观测；未覆盖企业安全软件/第三方清理工具环境。

### Round 352 实施进展（e648）

- 问题：装到自定义目录后卸载是否会连带删除用户库？
- 实测：noreg 装到 `C:\dsh_tmp\p648\app`，库仍在 `%LOCALAPPDATA%\XuanJiZi\bazi_data.db`；卸载 rc=0、目录消失、库哈希不变。
- 文档修正：`known-limitations.md`、`p11-packaging-checklist.md` 里“默认目录装不上/exit 4”的过期表述按 e645/e646 更新（`check_user_docs_contract` PASS）。

#### Round 352 收尾（e648，2026-12-02）

- 登记：台账追加 e648（round 352、kind verification、phase P11、8 artifact）→ entries 643；水位线 643/e648。
- 边界：未测用户显式把 `BAZI_DB_PATH` 指进安装目录的情形（该情形卸载会连带删除）。

### Round 353 实施进展（e649）

- 目的：为 R-74 的提交范围做准备，先量化工作树里不该入库的产物。
- 结果：未跟踪 66,689 文件 / 7.11 GB；`evidence/` 6.12 GB（`candidate-runtime` 5.9 GB、10 份 305 MB `torch_cpu.dll`）；`.gitignore` 仅忽略 `.tmp/`。
- 处置：登记 **R-79**（open/process/medium/P12），在裁定请求新增 §0 第 9 行与 §2N（A 忽略+清理 / B 保留但排除 / C 迁出），建议 A；本轮不清理任何目录。

#### Round 353 收尾（e649，2026-12-02）

- 登记：台账追加 e649（round 353、kind verification、phase P12、2 artifact）→ entries 644；水位线 644/e649；残留 105 / open 35。
- 边界：只审计未跟踪文件的体量与去处，未判断哪些 scratch 属于必要证据。

### Round 354 实施进展（e650）

- 动机：并发只在源码态测过，交付件无证据。
- 结果：20 并发写全 200（1.49 s）；10 并发读全 200（≤0.03 s）；60 突发全 200；150 突发 59×200 + 91×429；库 139 条一致、integrity ok、20 表；重启读回 139 条；卸载 rc=0。
- 含义：负载下表现为限流拒绝而非崩溃；Q5/P10 的交付件侧证据补齐一格。

#### Round 354 收尾（e650，2026-12-02）

- 登记：台账追加 e650（round 354、kind verification、phase P10、6 artifact）→ entries 645；水位线 645/e650。
- 边界：同机单进程；未覆盖多进程共享库、soak、跨机网络。

### Round 355 实施进展（e651）

- 缺口：Docker 部署路径（Dockerfile + docker-compose.yml）从未在交付流程验证；本机无 docker。
- 静态核查：构建上下文约 23 GB（.venv 1.39 / evidence 6.14 / .tmp 14.82 / docs 0.68 / .tmp-inst 0.17 GB 未排除）；compose 卷 /app/data/charts 与应用库路径 /app/bazi_data.db 不一致，重建容器即丢库。
- 处置：登记 **R-80**（open/release/medium/P10），裁定请求新增 §0 第 10 行与 §2O（A 补忽略 + 卷路径 / B 删 docker / C 标注未验证），建议 A。

#### Round 355 收尾（e651，2026-12-02）

- 登记：台账追加 e651（round 355、kind verification、phase P10、5 artifact）→ entries 646；水位线 646/e651；残留 106 / open 36。
- 边界：本机无 docker，未构建未运行；只报告静态不一致。

### Round 356 实施进展（e652）

- 问题：README 列 MCP 为能力，安装包是否包含它？
- 核实：app.spec 入口仅 desktop_app.py；_internal（112 项）无 mcp/sse_starlette；exe 内 mcp_server / transport sse / bazi_paipan 三探针均 -1。
- 处置：known-limitations §3 与 quickstart 增加「安装包不含 MCP，需源码运行」；顺带修掉 R-60 的过期表述；playbook 行锚点 :74 → :75。

#### Round 356 收尾（e652，2026-12-02）

- 登记：台账追加 e652（round 356、kind verification、phase P11、5 artifact）→ entries 647；水位线 647/e652。
- 边界：只核对 Windows 安装载荷；Docker 与源码运行方式不在本轮（Docker 见 e651）。

### Round 357 实施进展（e653）

- 缺口：MCP 只有进程内模块测试，无跨进程协议面证据。
- 做法：启动 `mcp_server.py --transport sse --port 8001`，用 `mcp.client.sse` + `ClientSession` 调 initialize/list_tools/call_tool。
- 结果：server `bazi-server` 1.28.1；10 个工具；`bazi_paipan`（calc_version=chart-core-2026.10、年柱癸酉）、`bazi_true_solar_time`（+5 分钟）、`bazi_kb_stats`（976/81/60/1425…）均返回结构化结果。
- 边界：同机无鉴权；未测 stdio；`bazi_case_search` 未测（R-76）。

#### Round 357 收尾（e653，2026-12-02）

- 登记：台账追加 e653（round 357、kind verification、phase P05、6 artifact）→ entries 648；水位线 648/e653。

### Round 358 实施进展（e654）

- 动机：端口占用是最常见启动失败；文档只提 10013，实际常见是 10048。
- 实测：占用 8000 → api_server 退出码 1 + `[Errno 10048]`；保持占用改 `BAZI_API_PORT=8139` → health ok。
- 观察：错误前已打印 `Application startup complete.`，易误判。
- 文档：quickstart 改为同时列 10048/10013 并附实测结论。

#### Round 358 收尾（e654，2026-12-02）

- 登记：台账追加 e654（round 358、kind verification、phase P10、6 artifact）→ entries 649；水位线 649/e654。
- 边界：源码态复现（安装版共用同一启动代码）；未测保留段 10013 形态。

### Round 359 实施进展（e655）

- 目的：复核「BAZI_API_KEY 只覆盖 REST / MCP 免 token」与 R-28（仅本机监听）是否仍成立。
- 结果：MCP 监听 127.0.0.1:8002，无 token 可 initialize 并调用 bazi_kb_stats；REST 监听 127.0.0.1:8140，无 token 访问 /api/charts 401、/api/health 200。
- 判断：两条结论均未过期，暴露面为「同机本地进程」，不新增残留。

#### Round 359 收尾（e655，2026-12-02）

- 登记：台账追加 e655（round 359、kind verification、phase P10、6 artifact）→ entries 650；水位线 650/e655。
- 边界：同机复核；未评估是否应给 MCP 增加鉴权（产品决策）。

### Round 360 实施进展（e656）

- 问题：r131 的 manifest 写 `freshness_ok: true`，但 e623 证明它缺 R-66 别名归一——矛盾必有盲区。
- 定位：`installer/build_installer.py:34` 的 `RUNTIME_SOURCES` 是 12 个硬编码顶层文件；`knowledge-base/*.py` 不在其中。r131 构建于 2026-11-28T15:06:12，`knowledge-base/bazi_kb.py` 当日 16:52:54 才更新（e602 别名归一）→ 检查报绿的假象成立。
- 量化：当前树晚于载荷的文件 4 个（analysis_conditions.py 12-01 21:26；knowledge-base/classic_rule_supply.py 12-01 17:44；knowledge-base/classic_supply_identity.py 12-01 17:28；knowledge-base/bazi_kb.py 11-28 16:52）；对当前树现场重算已报 R-16 不新鲜。
- 处置：登记 **R-81**（新鲜度门盲区，P11，blocks=false），R-36 追加 progress；修法建议改用 source-identity/import 闭包派生集合 + 交付时现场重算。

#### Round 360 收尾（e656，2026-12-02）

- 登记：台账追加 e656（round 360、kind verification、phase P11、3 artifact）→ entries 651；水位线 651/e656；残留 107 / open 37。
- 边界：只评估该函数与 manifest 字段；未评估其他构建身份字段是否同类问题。

### Round 362 实施进展（e658）

- 动机：e657 的门只验证过 FAIL 方向。
- 正向对照：复制 r131 exe 并 touch 到当前时间 → PASS（82 个派生源码）。
- 负向对照：复制并设 mtime 2026-11-28T15:00（早于 bazi_kb.py 16:52:54）→ FAIL，点名 analysis_conditions.py 与 knowledge-base/bazi_kb.py（R-66 盲区文件）。
- 边界：只比 mtime，不证明载荷内容版本。

#### Round 362 收尾（e658，2026-12-02）

- 登记：台账追加 e658（round 362、kind verification、phase P11、5 artifact）→ entries 653；水位线 653/e658。

### Round 363 实施进展（e659）

- 动机：Q7 证据停在 e617/e644，其间新增测试与脚本。
- 结果：E2E 11 passed（39.35 s）；全量非 E2E 4 failed / 4589 passed（915.15 s），失败集合与 e644 完全一致（R-04、R-05、R-66×2）。
- 含义：e645–e658 的改动未引入测试面回归；基线口径仍为 e323。

#### Round 363 收尾（e659，2026-12-02）

- 登记：台账追加 e659（round 363、kind verification、phase P09、3 artifact）→ entries 654；水位线 654/e659。

### Round 364 实施进展（e660，2026-12-02）

跨版本恢复（r126 备份 → r131 载荷）：r126 建盘并备份 282,624 B；r131 全新库 restore 200；数据可读、可写、PDF 作业 done、integrity ok；缺的 `pdf_jobs` 表按需惰性创建（19 → 20）。

- 证据：`evidence/e660-raw/`（说明、备份、四份日志、summary）。
- 台账：e660 / round 364；水位线 655/e660。

#### Round 364 收尾（e660，2026-12-02）

快电池 56/3/59 PASS；台账 655/107/37/283。未改产品源码、未暂存/提交/推送。

### Round 365 实施进展（e661，2026-12-02）

R-75 草案补丁隔离验证：`mcp_server._calc_chart` 增加 `_norm_gender`（male/m/男/男性 → male；female/f/女/女性 → female；其余 ValueError），补丁 1,685 B（`evidence/e661-raw/r75.patch`）。补丁版 `男`/`M` 顺排 8.3、`x` 明确报错；草案测试 12 例补丁版全过、未补丁版 10 failed / 2 passed；既有 `test_entry_consistency.py` 两版都通过（只用合法性别）。

- 提案：`proposals/r75-mcp-gender-contract.md`（未应用，待 E 类裁定）。
- 台账：e661 / round 365；水位线 656/e661。

#### Round 365 收尾（e661，2026-12-02）

快电池 56/3/59 PASS；台账 656/107/37/283。仓库未改。

### Round 366 实施进展（e662，2026-12-02）

R-78 草案补丁隔离验证：`data_store._init_db_guarded()` 捕获 `sqlite3.DatabaseError`，原库文件保留为 `<db>.corrupt-<时间戳>`（句柄占用时退回「拷字节 + 清空原文件」），打印恢复提示后重建空库继续启动；补丁 2,177 B（`evidence/e662-raw/r78.patch`）。补丁版损坏库启动成功、health 200、原文件保留；未补丁版硬崩；`tests/test_data_store.py` 33 passed。

- 提案：`proposals/r78-corrupt-db-startup-guard.md`（未应用，待 E 类裁定）。
- 台账：e662 / round 366；水位线 657/e662。

#### Round 366 收尾（e662，2026-12-02）

快电池 56/3/59 PASS；台账 657/107/37/283。仓库未改。

### Round 388 实施进展（e686）

- `dist/` 丢失事故后的产物恢复：三件原字节回归并校验（r126 载荷、r131 noreg 安装器、r131 onedir 主程序），`bundle.exe` 身份恢复。
- 8 个受保护数据集从 HEAD 还原，`check_protected_data` FAIL(7) → PASS。
- 仍缺安装器与清单类产物，R-86 保持 open（blocks_delivery），关闭只能靠 F 项重建 + 重算清单。

#### Round 388 收尾（e686，2026-12-03）

- 证据：`evidence/e686-raw/`（`recovery.json`、`recovery.md`）。
- entries 681、水位线 681/e686。

### Round 387 实施进展（e683）

- 备份/恢复并发实测：稳态 3/3 备份 200（0.04–0.06 s）、integrity ok、恢复 200 并留 pre-restore 快照；同参数建盘幂等。
- 新残留 **R-85**：管理端点与业务端点共用限流桶，突发负载下备份 3/3 被 429。

#### Round 387 收尾（e683，2026-12-02）

- 证据：`evidence/e683-raw/`（`backup-under-load.json`、`summary.json`）。
- 残留 111 / open 41、entries 678、水位线 678/e683。

### Round 386 实施进展（e682）

- PDF 四模板端到端：7 页 / ~173.8 KB / sha256 互异，关键文本命中，非法 template 与 mode 0/8 均 422。
- 新残留 **R-84**：PDF 产物写进程 CWD、无清理（仓库根 288 份/63 MiB），请求文档增 §0 第 15 行。

#### Round 386 收尾（e682，2026-12-02）

- 证据：`evidence/e682-raw/`（`templates.json`、`summary.json`、`dark.pdf` 样例）。
- 残留 110 / open 40、entries 677、水位线 677/e682。

### Round 385 实施进展（e681）

- Q8 行两处过期表述（R-P11-6 已结案、HKCU/Add-Remove 已实测）与 R-P11-1/R-P11-4 的 impact 一并校正；
  两条残留按 clear_when 保持 open（缺干净 Windows）。
- `quality-gates.md` 表后新增「Q8 现行补记（e681）」，行内历史原文保留。

#### Round 385 收尾（e681，2026-12-02）

- 证据：`evidence/e681-raw/`（`q8-and-p11-freshness.md`、`summary.json`）。
- entries 676、水位线 676/e681、`check_quality_gates_numbers` / `check_residues` PASS。

### Round 389 实施进展（e685）

- 发现 `dist/`、`build/`、`.venv` 丢失；三项产物门由 PASS 转 FAIL；证据与台账完好。
- 登记 R-86（blocks_delivery=true），请求文档 §0 第 17 行 + §2V（备份恢复 / 外部保管 / 授权重建三选一）。
- 连带修掉 R-06 的悬空证据路径（`.tmp/` 已清）。
- 依赖环境按 lock 重建中（aiohttp 3.14.1 在 3.14 无分发，临时改 3.14.5）。

#### Round 389 收尾（e685，2026-12-03）

- 证据：`evidence/e685-raw/`（`env-regression.txt`、`summary.json`）。
- 残留 112 / open 42、entries 680、水位线 680/e685。

### Round 384 实施进展（e680）

- Q7 行的「最新自测」停在 e327，已补「现行复算」小节：e622 / e644 / e665 三次非 E2E 与 e617 / e659 两次 E2E。
- pinned baseline 仍为 e323，Q7 状态词不动；`check_quality_gates_numbers` PASS。

#### Round 384 收尾（e680，2026-12-02）

- 证据：`evidence/e680-raw/`（`q7-freshness-note.md`、`summary.json`）。
- entries 675、水位线 675/e680。

### Round 383 实施进展（e679）

- 交付包清单四处过期表述：default 变体未验（实为 e645/e646 已验）、F 表计数 2/9（实为 3/8）、
  第 9 项漏 r131 的 R-27 修复（e631）、第 10 项仍列已结案的 R-P11-6。
- 已逐条修正，状态词口径不动。

#### Round 383 收尾（e679，2026-12-02）

- 证据：`evidence/e679-raw/`（`checklist-freshness-audit.md`、`summary.json`）。
- entries 674、水位线 674/e679、`check_delivery_checklist` PASS。

### Round 382 实施进展（e678）

- 裁定请求「门禁电池」行的慢门数量与名单由手写改为机器核对（`SLOW_GATES` 数量 + 逐个点名）。
- 负向自检 2 条 FAIL；`tests/test_check_adjudication_request_facts.py` 27 passed。

#### Round 382 收尾（e678，2026-12-02）

- 证据：`evidence/e678-raw/`（`positive.log`、`negative-control.log`、`unit-tests.log`、`summary.json`）。
- entries 673、水位线 673/e678、电池 61 门 / 58 pass / 3 known-fail。

### Round 381 实施进展（e677）

- 新增 F 表「已有」行现场重跑门 `scripts/check_f_matrix_evidence.py`，接入 GATES（60 → 61 门）。
- 正跑 73 passed；负向（把 F2 证据换成已知失败的 phase8 用例）FAIL 4 failed。

#### Round 381 收尾（e677，2026-12-02）

- 证据：`evidence/e677-raw/`（`gate-pass.log`、`negative-control.log`、`summary.json`）。
- entries 672、水位线 672/e677、电池 61 门 / 58 pass / 3 known-fail。

### Round 380 实施进展（e676）

- F1–F11 矩阵「已有」三行（F2/F4/F6）指向的 8 个用例文件现场重跑：73 passed / 9.91 s，仍成立。
- 8 行「部分」的缺口均为人工判定类，自动化已到边界。

#### Round 380 收尾（e676，2026-12-02）

- 证据：`evidence/e676-raw/`（`f-matrix-audit.md`、`f-matrix-anchors.log`、`summary.json`）。
- entries 671、水位线 671/e676。

### Round 379 实施进展（e675）

- P01–P12 矩阵两处表述与台账不一致：P06 残留列多顿号；边界段仍把已结案的 R-P11-6 当交付阻断。
- 已修，并把当前阻断项写明为 R-36（P11）与 R-74（P12）。

#### Round 379 收尾（e675，2026-12-02）

- 证据：`evidence/e675-raw/`（`matrix-quality-audit.md`、`summary.json`）。
- entries 670、水位线 670/e675。

### Round 378 实施进展（e674）

- 复核「8/8 接口」声明：7 项实测 200，`index` 既无路由也不存在 → 过度声明。
- 已改写为逐项列出，保留 `versions、audit` 锚点。

#### Round 378 收尾（e674，2026-12-02）

- 证据：`evidence/e674-raw/`（`endpoint-claim-audit.md`、`summary.json`）+ 改动后的 `docs/user/known-limitations.md`。
- entries 669、水位线 669/e674。

### Round 377 实施进展（e673）

- 首次运行：空用户目录下自动建库与资源目录、health 200、可建盘（`chart-core-2026.10`）。
- C: 卷同法被本会话目录创建限制挡住（环境），产品给出五行可读提示 + `startup-error.log`，无 traceback。

#### Round 377 收尾（e673，2026-12-02）

- 证据：`evidence/e673-raw/`（`first-run-report.json`、`first-run-gdrive.log`、`first-run-cdrive-fail.log`、`startup-error-cdrive.log`）。
- entries 668、水位线 668/e673。

### Round 376 实施进展（e672）

- 慢电池在新门接入后全量复核：63 门 → 59 pass / 4 known-fail（R-30、R-81），rc=0。
- 非验收文档引用扫描：3 份用户文档 / 50 个引用 / 悬空 0。

#### Round 376 收尾（e672，2026-12-02）

- 证据：`evidence/e672-raw/`（`battery-slow.txt`、`docs-citation-scan.txt`、`summary.json`）。
- entries 667、水位线 667/e672。

### Round 375 实施进展（e671）

- 新增门 `scripts/check_user_doc_references.py`：用户文档引用的证据 id、残留 id、仓库路径必须存在（此前无校验）。
- GATES 59 → 60 门；负向自检 21 条 FAIL；首跑抓到省略写法误判并加跳过规则。

#### Round 375 收尾（e671，2026-12-02）

- 证据：`evidence/e671-raw/new-gate.log`；artifact 含脚本与 `run_gate_battery.py`。
- entries 666、水位线 666/e671、快电池 57/3/60 PASS。

### Round 374 实施进展（e670）

- 载荷目录污染：`_internal/knowledge-base/` 内 4 个测试库 shm/wal + 正式库 `bazi_kb.db-shm`（mtime 16:25 晚于构建 15:06），
  `__pycache__` 是 `cpython-314` 而清单引用 `cpython-310`。
- 新残留 **R-83**（release/medium/P11），请求文档增 §0 第 14 行与 §2S。
- 同轮核对：packaging 清单里的 5 个命令文件均存在且可执行。

#### Round 374 收尾（e670，2026-12-02）

- 证据：`evidence/e670-raw/`（`payload-pollution-audit.md`、`payload-pollution-listing.txt`、`verify-release-manifest.log`、`summary.json`）。
- 残留 109 / open 39、entries 665、水位线 665/e670、快电池 56/3/59 PASS。

### Round 373 实施进展（e669）

- quickstart 两处过度声明：R-P11-4「卸载入口未验证」被 e646 部分推翻；「升级中断已实测」无证据。
- 五处主张追到代码核对为真。已按证据改写，三处文档门 PASS。

#### Round 373 收尾（e669，2026-12-02）

- 证据：`evidence/e669-raw/`（`quickstart-procedure-audit.md`、`summary.json`）。
- entries 664、水位线 664/e669、快电池 56/3/59 PASS。

### Round 372 实施进展（e668）

- README 四处过期/缺失声明：安装包不含 MCP 未写、Docker 段零警示（e651：上下文约 23 GB、库不在卷上）、
  MCP 启动行未标仅源码、全量测试无耗时提示。
- 已逐条修正；三处文档门 PASS。

#### Round 372 收尾（e668，2026-12-02）

- 证据：`evidence/e668-raw/`（`readme-freshness-audit.md` 对照表、`summary.json`）。
- entries 663、水位线 663/e668、快电池 56/3/59 PASS。

### Round 371 实施进展（e667）

- 用户文档「已知限制」五处表述与台账不一致：§4.3（R-49 已结案却写 open 且称无窗口回执）、§4.4（未提 r131 已含 R-51 修复）、
  §7（全量数字停在 e195；失败项只写 R-04/R-05）。
- 逐条改到与 e638/e645/e646/e599/e665 一致；未动仍成立的各节。三处文档门全 PASS。

#### Round 371 收尾（e667，2026-12-02）

- 证据：`evidence/e667-raw/`（`doc-freshness-audit.md` 逐条对照表、`summary.json`）。
- entries 662、水位线 662/e667、快电池 56/3/59 PASS。

### Round 370 实施进展（e666）

- 发现 `proposals/` 的历史 diff 对 `.tmp/…/iso` 路径生成，`git apply` 报 corrupt patch——「草案可应用」此前未兑现。
- 在 `proposals/patches/` 重新生成 5 份对仓库路径的统一 diff，`git apply --check` **5/5 OK**；目标文件与草案基线逐字节相同。
- `r73-b` + `r78` 组合应用无冲突（重复 `import gc` 已记录）；补 `README.md` 说明语义、实测出处与应用后必跑。

#### Round 370 收尾（e666，2026-12-02）

- 证据：`evidence/e666-raw/`（`patches.txt`、`git-apply-check.log`、`combo-check.log`、`summary.json`）+ `proposals/patches/README.md`。
- entries 661、水位线 661/e666、快电池 56/3/59 PASS。

### Round 369 实施进展（e665）

- 漂移后的树全量 6 failed / 4601 passed：4 条冻结链 + 2 条 `tests/test_classic_supply_wiring.py`。
- 归因为新增测试的子进程编码契约（父 utf-8 / 子 cp936），设 `PYTHONIOENCODING=utf-8` 后 23 passed；产品行为未回归。
- 登记 **R-82**（§2Q），§28 640 passed，快电池 56/3/59。

#### Round 369 收尾（e665，2026-12-02）

- 证据：`evidence/e665-raw/`（`fullsuite-non-e2e.log`、`section28.log`、`codec-pairing.txt`、`summary.json`）。
- entries 660、残留 108 / open 38、水位线 660/e665。

### Round 368 实施进展（e664）

- 发现 `api_server.py`（4,847 行，`f544…` 之外的既有扩展）与 `analysis_conditions.py`（6,342 B）在本轮开始时已被改动；
  三处门连带变红：源码身份、SSE 收据绑定、状态块条数。
- 处置：重跑 SSE 核验（24 项成立 / 网络 0 / `candidate_sha256=2f69111adf0a…`）、重录源码身份（52 条 / `2081cc000d56b8ab…`）、
  五处 artifact 走 revise、状态块推到 entries 659；快电池回到 56/3/59。
- 结论：漂移可被现有门链发现，但代价是「一次改动牵连数十条登记」——R-74 的裁定因此更紧迫。

#### Round 368 收尾（e664，2026-12-02）

- 证据：`evidence/e664-raw/`（`drift.txt` 含追加段、`sse-stream.json` 新收据、`summary.json`）。
- 门禁：快电池 56/3/59 PASS、`check_ledger_consistency` PASS、`check_state_write_receipts` 0 issue、`check_adjudication_request_facts` PASS。

### Round 367 实施进展（e663，2026-12-02）

R-76 草案补丁隔离验证：`case_retrieval._dense_embedding_fn()` 先探本地 HF 缓存，未命中立即 RuntimeError（调用方退回简单匹配），命中则设 `HF_HUB_OFFLINE`/`TRANSFORMERS_OFFLINE` 后构造；补丁 3,659 B（`evidence/e663-raw/r76.patch`）。冷缓存：未补丁 >60 s 仍在重试、补丁 0.84 s；热缓存 7.63 s；冷缓存端到端检索 0.93 s 返回 3 条。

- 提案：`proposals/r76-offline-dense-embedding.md`（未应用，待 C 类裁定）。
- 台账：e663 / round 367；水位线 658/e663。

#### Round 367 收尾（e663，2026-12-02）

快电池 56/3/59 PASS；台账 658/107/37/283。仓库未改。

### Round 368 实施进展（e664，2026-12-02）

会话进行中工作树 `api_server.py` 被改写（149,773 → 150,169 B，mtime 10:34:42）：新增 `_classic_supply_decision` 四书供给接线与 `BAZI_CLASSIC_SUPPLY` 开关（默认关）。17 条台账哈希失效、`check_env_docs` 报新变量未文档化。

处理：`.env.example` 补一节（默认关、取值、降级语义）→ `env_vars=41 documented=41`；`api_server.py` 走 revise 对齐 17 条历史登记。内容自洽（import 成功、helper 六键齐全）。来源未查明。

- 证据：`evidence/e664-raw/`（drift 说明、summary、env 片段）。
- 台账：e664 / round 368；水位线 659/e664。

#### Round 368 收尾（e664，2026-12-02）

快电池 PASS；台账 659/107/37/283。

### Round 399 裁定入口（e697，2026-12-08）

R-88（批次号口径：编号不要求唯一，唯一键为 e-id）与 R-70（节气语义按「并入交付」结案）已落地；R-87 与 R-86 的缺件挂靠二选一**待用户裁定**：A 另开一条常驻 open 的历史产物缺件登记簿，B 接受两条残留长期 open 并改称缺件挂靠点。先读 `2026-12-08-r88-r70-r87-closure.md` 全文再动手，C2 的 R-86 结案不先解这条就会撞同一条门禁约束。

- 台账：e697 / round 399；水位线 692/e697；残留 120 / open 46。

### Round 404 裁定与收尾（e702，2026-12-08）

用户选定 R-74 分支 B：源码与验证体系以 Git 提交 + `source-identity.json` 锚定；验证状态（`evidence-index.json`、`evidence/`）与构建产物（`dist/`）按既有 `.gitignore` 外置保管。裁定文件 `2026-12-08-r74-clone-scope-adjudication.md`，位置清单 `delivery-package-locations.md`。

- 逐门分类固化 `gate-state-requirements.json`：63 门 / clone_ready 33 / needs_local_state 30；新门 `scripts/check_gate_state_requirements.py` 核门集、计数、`reason_kind`，`--clone-report` 与实测逐门比对。
- 克隆复验（同步 7 文件后）：33 pass / 0 known-fail / 30 fail / 63 门；`check_* 覆盖 66 门已声明 / 未声明 0 个`；证据 `evidence/e702-raw/battery-clone2.{log,json}`。
- 行尾归一修复：`record_source_identity.digest()` 与 `check_protected_data` 快照改 CRLF→LF 归一取哈希；身份重录 `a5d6cfa2…`，`tests/case_db.snapshot.json` 记 `b54c72c7…` / 1,920,605 B；三条回归用例。
- R-74 置 resolved（`resolved_by=["e701","e702"]`）；残留 120 / open 33→32，交付阻断只剩 R-90。
- 台账：e702 / round 404；水位线 697/e702。

### Round 407 非阻断尾巴清扫（e705，2026-12-09）

不触碰 `20261208r136` 产品源码，结案 R-04、R-05、R-66、R-48、R-79、R-96 共 6 条非阻断残留，R-80 追加静态修复进展保持 open。文件入口：`2026-12-09-nonblocking-tail-closure.md`。

- 台账：e705 / round 407；水位线 700/e705；残留 122 / open 24（交付阻断 0）。

## r137 本机实机验证与 R-95 结案（2026-12-10，e708）

r137 双变体完成安装→起窗→空四柱复现→PDF 原生另存为→卸载零残留；R-95 结案，`clear_when` 的行为级回归用例缺口另开 R-97（非阻断）。入口为 2026-12-10-r137-real-machine-verification.md。

## Q2 对照义务集口径收窄（2026-12-15，e715）

- [2026-12-15-q2-dataset-obligations-scope-adjudication.md](2026-12-15-q2-dataset-obligations-scope-adjudication.md)：`q2-dataset-obligations.json` 的 `files` 收窄到仓库实际跟踪的 3 份语料（100 例），14 份未入库路径移入 `external_files`；不重造数据、不改审计判据；q2 四红清零，审计覆盖 17→3 份作为已披露限制保留。台账 e715 / round 417。

## r142 本机实机验证与外备收口（2026-12-15，e717）

- [2026-12-15-r142-real-machine-verification.md](2026-12-15-r142-real-machine-verification.md)：r142 双变体完成静默安装→隔离起窗→九项 v1.1 冒烟（9/9）→卸载零残留；用户库全程逐字节不变；`D:\XuanJiZi-Releases\20261215r142\` 外备 8 件复制收口；`R-P11-1` 保持 open 仅追加 progress（干净 Windows 未验）。台账 e717 / round 419。

## R-97 结案与 R-77 随包 OFL 字体（2026-12-15，e718）

- [2026-12-15-r77-fonts-and-r97-regression.md](2026-12-15-r77-fonts-and-r97-regression.md)：R-97 行为级回归 `tests/test_r97_empty_four_pillars_e2e.py` 2 passed 并置 resolved；R-77 在 `assets/fonts/` 置入 XuanJiZi Sans（Noto Sans SC 实例化、OFL 1.1）与回归 18 passed，r142 载荷未含待下次具名重建。台账 e718 / round 420。

## r143 具名重建与 R-77 结案（2026-12-16，e719）

- [2026-12-16-r143-rebuild-fonts.md](2026-12-16-r143-rebuild-fonts.md)：r143 具名重建纳入两份 OFL 随包字体（XuanJiZi Sans）与许可，载荷 `30697e5e…` / 710 文件 / 149,043,995 B，双安装器 `c2c60332…` / `6271dd50…`；R-77 置 resolved；外备 `20261216r143` 7 件逐件复算一致。台账 e719 / round 421。

## r143 本机实机安装验证（2026-12-16，e720）

- [2026-12-16-r143-real-machine-verification.md](2026-12-16-r143-real-machine-verification.md)：r143 双变体完成静默安装→隔离起窗→九项 v1.1 冒烟（9/9）→随包字体真实 PDF 嵌入（仅 XuanJiZiSans / XuanJiZiSansBold）→卸载零残留；用户库 5,009,408 B / `758BAB6A…` 全程不变；R-P11-1 保持 open 仅追加 progress。台账 e720 / round 422。

## r144 具名重建（2026-12-16，e721）

- [2026-12-16-r144-rebuild-icons.md](2026-12-16-r144-rebuild-icons.md)：r144 具名重建纳入应用图标（`static/icons/xuanjizi.ico`、`static/icons/icon-192.png`），载荷 `32310571…` / 712 文件 / 149,221,542 B，双安装器 `59f051a7…` / `1e7c1ddd…`；身份清单 v15（8,025 文件 / `1181df04…`）；外备 `20261216r144` 7 件逐件复算一致。台账 e721 / round 423。
