# ADJ-20261106-001 — G准予一次执行；A/W复审未闭合

日期：2026-11-06（Asia/Shanghai）。裁定方：Codex。审核对象：partial §276–§286，快照 **1607127 B / 7B8E0898C770D9DDF0F47C735591364C984EBD65DB567D19FF7B0EB880614B43**。用户所报§285之后，§286已在本轮首次读取时存在，故一并审阅。不是四书、生产或D1–D7最终验收。

生效条件：本条由Codex在主裁定台账和adjudication-index中登记后生效；未登记前不得将正在落档的文件当执行许可。本条不自动arm/resume外部goal。

## 1. 结论与替代范围

1. **G：选择§276原v4.2两完整代码块，批准DSH按§2唯一包装执行一次。** 包括两个源文件排他落盘、外部身份核对、一次launcher、至多16次具名只读Git查询及具名证据写入。**不采用§278 v4.2r1。** 这仅替代ADJ-20261105-003对G的未来执行限制；其余历史结论保留。
2. **A：provider的完整授权身份等实修接受，但fixture/断言仍有确定错误，不批准物化/生成/pytest。** 修正清单见§3，不要求重写已正确的授权模型。
3. **W：“文本闭合”不成立，§285/286仍非可执行合并包，不批准A1/W1现场执行。** 认可API四处编辑、导入方向和补收尾的方向，剩余阻断见§4；不是以“尚未执行”本身为拒绝理由。
4. **G不与A/W、R25/T/PROD、预算或M维护人捆绑。** G可以先取得限定图与内容事实；其成功仍不解除NON_COMPLIANT或生产限制。本次仅由Codex落档，不替DSH消费G许可、不运行Git或测试。

## 2. G：选定原v4.2，精确一次许可

### 2.1 为什么不采用§278

§276原版先 `RECORDS.append(rec)`，再执行 `rec["gate_artifact"] = write_json_exclusive(..., rec)`。写JSON的右侧表达式先完成，之后才新增gate_artifact，因此本来就满足：

`工件JSON == C17记录去掉gate_artifact键`

工件不包含自身的工件描述不是证据不一致，也不需要自引用哈希。§278的调序虽然字节重建/AST成立，却把入列移到证据写入之后，写失败反而丢失已完成的C17门记录。**明确拒采该调序，恢复选择§276原完整块，不再要求编造v4.3。** §278原稿和历史回执不改。

§276已落实上条G1–G4：锚点在首次Git之前，Git计数筛选C01–C16；外层无runner强杀；不可得流的长度/SHA为null；当前查询事实先入列再写流工件。tag→FREEZE、完整收据/锚点/三路径身份门及失败停止未回退。

### 2.2 身份、路径与写面

原文来自 `G:\project\agent-a5-lowil-zone-001\four-classics-goal-run\decisions.partial-20261102.md`；字节域为代码围栏内UTF-8/LF、保留末尾一个LF，不含围栏。本轮独立复算：

| 源节／文件 | B | SHA-256 |
|---|---:|---|
| §276.4 → G:\project\agent-a5-lowil-zone-001\git-freeze-only-v42.py | 23313 | B57385824E393A54B1CD3F7D299BA8ABF14421AC031A30BC944046BB60A9307F |
| §276.5 → G:\project\agent-a5-lowil-zone-001\git-freeze-v42-launcher.py | 7611 | F496292E475017048A1E0685A0B17A5FC1EB3268060E488BF5449CE7768A69ED |
| 固定启动器 G:\project\agent\.venv\Scripts\python.exe | 255200 | 199CE15A9F0D4F9522EDBA59338E4879D28CF61F88E377B8164BCB716275ED22 |
| 固定Git C:\Program Files\Git\mingw64\bin\git.exe | 4189568 | FE0E064C8283DC50B1CE11A8B90D2EC1B68B5DC714FF0B8A8534BB9C43D1D02E |

唯一cwd：**G:\project\agent**。唯一新证据根：**G:\project\agent-a5-lowil-zone-001\git-freeze-capture-v42**。本轮只读检查两个源文件及证据根均由明确ItemNotFoundException返回absent；这是时点事实，DSH执行时仍重新检查，不据此保证未来无冲突。

只准两个上述源文件，以及该根下§276.6列出的00-launch、01-runner、10-runner-startup、05-anchor-gate、C01–C16两路bin、97/98/99结果/异常工件和tmp目录。根只有launcher成功排他mkdir后取得所有权。任何既有根不接管、不补写失败记录；写前门失败只交会话原异常。

### 2.3 唯一获准pwsh正文

**单次pwsh工具调用**，cwd固定如上。以下正文先在内存提取并核两块，再以CreateNew排他写两个源文件，读回通过后启动一次launcher。不新增第三helper，不先用其它调用“试启动”。源码不可手工改注释、换换行或套用§278。

```powershell
$ErrorActionPreference = 'Stop'
$ledger = 'G:\project\agent-a5-lowil-zone-001\four-classics-goal-run\decisions.partial-20261102.md'
$py = 'G:\project\agent\.venv\Scripts\python.exe'
$git = 'C:\Program Files\Git\mingw64\bin\git.exe'
$zone = 'G:\project\agent-a5-lowil-zone-001'
$evid = Join-Path $zone 'git-freeze-capture-v42'
$utf8 = [System.Text.UTF8Encoding]::new($false, $true)
$hash = [System.Security.Cryptography.SHA256]::Create()
$specs = @(
  @{ section = '276.4'; path = (Join-Path $zone 'git-freeze-only-v42.py'); bytes = 23313; sha = 'B57385824E393A54B1CD3F7D299BA8ABF14421AC031A30BC944046BB60A9307F' },
  @{ section = '276.5'; path = (Join-Path $zone 'git-freeze-v42-launcher.py'); bytes = 7611; sha = 'F496292E475017048A1E0685A0B17A5FC1EB3268060E488BF5449CE7768A69ED' }
)
if ([IO.Path]::GetFullPath((Get-Location).Path).TrimEnd('\') -ne 'G:\project\agent') {
  throw 'G_CWD_MISMATCH'
}
foreach ($path in @($specs[0].path, $specs[1].path, $evid)) {
  $absent = $false
  try { $null = Get-Item -LiteralPath $path -Force -ErrorAction Stop }
  catch [System.Management.Automation.ItemNotFoundException] { $absent = $true }
  if (-not $absent) { throw ('G_TARGET_EXISTS: ' + $path) }
}
foreach ($tool in @(
  @{ path = $py; bytes = 255200; sha = '199CE15A9F0D4F9522EDBA59338E4879D28CF61F88E377B8164BCB716275ED22' },
  @{ path = $git; bytes = 4189568; sha = 'FE0E064C8283DC50B1CE11A8B90D2EC1B68B5DC714FF0B8A8534BB9C43D1D02E' }
)) {
  if ((Get-Item -LiteralPath $tool.path).Length -ne $tool.bytes -or
      (Get-FileHash -LiteralPath $tool.path -Algorithm SHA256).Hash -ne $tool.sha) {
    throw ('G_TOOL_IDENTITY: ' + $tool.path)
  }
}
$text = $utf8.GetString([IO.File]::ReadAllBytes($ledger))
foreach ($spec in $specs) {
  $pattern = '(?ms)^### ' + [regex]::Escape($spec.section) + ' [^\n]*\n(?<section>.*?)(?=^### |\z)'
  $sections = [regex]::Matches($text, $pattern)
  if ($sections.Count -ne 1) { throw ('G_SECTION_COUNT: ' + $spec.section) }
  $blocks = [regex]::Matches($sections[0].Groups['section'].Value, '(?ms)^```python\n(?<body>.*?)^```\n')
  if ($blocks.Count -ne 1) { throw ('G_BLOCK_COUNT: ' + $spec.section) }
  $body = $utf8.GetBytes($blocks[0].Groups['body'].Value)
  if ($body.Length -ne $spec.bytes -or
      [BitConverter]::ToString($hash.ComputeHash($body)).Replace('-', '') -ne $spec.sha) {
    throw ('G_BODY_IDENTITY: ' + $spec.section)
  }
  $spec.body = $body
}
foreach ($spec in $specs) {
  $stream = [IO.FileStream]::new($spec.path, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
  try { $stream.Write($spec.body, 0, $spec.body.Length) }
  finally { $stream.Dispose() }
  if ((Get-Item -LiteralPath $spec.path).Length -ne $spec.bytes -or
      (Get-FileHash -LiteralPath $spec.path -Algorithm SHA256).Hash -ne $spec.sha) {
    throw ('G_WRITTEN_IDENTITY: ' + $spec.path)
  }
  Write-Output ('G_SOURCE_OK=' + $spec.section)
}
& $py -B -X utf8 -W 'error::SyntaxWarning' $specs[1].path
$gExit = $LASTEXITCODE
if ($gExit -isnot [int]) { throw 'G_EXIT_NOT_INTEGER' }
Write-Output ('G_PY_EXIT=' + $gExit)
exit $gExit
```

两个源文件均核验完成才启动；期间失败保留已经新建的文件，不修补、不覆盖、不回滚。原始会话stdout/stderr及作业元数据留存。上面未给外层设置PYTHONIOENCODING；固定launcher内部只在本批字节捕获子链使用其已审环境，不授权将该环境搬到pytest/W或修改宿主环境。

上述pwsh块原字节身份：**3072 B / 9ED000AD9831134779C04543769732D34627F0D9036A28CAE02EFA1DB7314677**（UTF-8/LF/末尾一个LF，不含围栏）。审核端PowerShell Parser为640 tokens、0 errors；只做解析，不是执行或现场能力证明。实际提交须与本块核对，不删注释、不现场修正文。

### 2.4 查询、消费与收尾边界

- **首次提交上述工具调用即消费本次G授权**，包括门失败、物化失败或launcher未到达的情况；不得自行判“还没发Git所以未消费”。任一失败即停，保留原始输出/已写工件，不重提、不改路径、不换API、不清理。
- 实际Git仅§276.4中C01–C16：version；三个固定commit及tag rev-parse；tag类型/正文；两次merge-base；payload→freeze收据路径diff；三个路径ls-tree；五次具名blob读取。C17是锚点文件读，不是第17次Git。失败后的未开始项NOT_CHECKED；锚点漂移应为0次Git。
- 固定三对象：TAG_OID `c3a1e37f261b086bd31cdb9deab6453587df7b3d`，FREEZE `b7c62738005ed2babd1e577ee3b9dcdee382c8f9`，PAYLOAD `5b960b6c971bfe09ea8ece3936d226c3f2514f5b`，CANDIDATE `51eb92b5e332fd425e241c940ec4c45c243db6ed`。不能用工作树或HEAD自动替换任一钉值。
- 单Git的60秒timeout及对子进程的既定终止/部分输出语义准予；**无runner/包装级强杀**。工具等待到限可转后台，仅回收同一作业，不重启、不Kill或杀后代。引导器与解释器进程数未经独立核算，不预称恰两个Python进程。
- 只读查询不等于Git/工具链全程零文件活动。禁止显式fetch/push、checkout/worktree、--check、生成器执行、配置/权限修改、网络获取与额外诊断。源码与证据按具名范围新增；不主动改M/C业务文件、语料、索引或对象库，不证明底层工具完全零写入。
- 交付：实际调用/作业索引（不可见则缺口）、两源身份、完整会话输出、G_PY_EXIT与作业退出状态分列、根内已有证据清单及每件原字节长度/SHA。**允许完成后一次定向只读枚举/哈希该新根及两个源文件作为本批交付**；不是重跑、Git补查或调查失败根因的许可。若未拥有根，只交会话及实际已有源文件，不试探/补写别人根。
- runner/launcher报告PASS只作报告级结果，须Codex独立验收。PENDING语义仍deferred；候选祖先只为图事实；不由此受信来源、正式接纳R25或准生产。

## 3. A：实修接受，但生成器与断言必须窄修

组合§279/280与§281两处文本补丁的独立静态身份：provider **26428 B / 6D7F45332E6466068FB820353635D06FA900FE76A10C7739494D191221B5F78D**；generator **14191 B / CEBE7CD3BA115DD7DC086470E6027D95CAFAD3FBB8623C75EE7C4DCC830B3280**；tests **4573 B / B0E2DD0844C1DA6DBBCFF4F14925758440B4C4EE4675C5D72A410D40E6D866FE**。重建与AST不等于运行通过。

**关闭旧静态缺陷**：provider覆盖真正四元组；ready投影进入digest并对照受信完整声明；使用中的受信授权状态必须active；无依据零态拒绝；全记录非空str校验；真实source_path输出；恢复七杀/两正文域；registry ref一致性补丁方向正确。MCQ新正文含甲、可匹配，不再重复旧“题得0分”问题。

只收以下七组修正与既定重放探针，不倒改正确provider来迁就错误fixture：

| # | 实际阻断（partial行号） | 有限处置 |
|---|---|---|
| A1 | :20173对covers dict使用list(cover)/tuple(item)，得到键名；provider :19528–39取四个值，基例digest必不一致 | 统一固定四值投影和排序；provider的完整身份语义不改 |
| A2 | :20309–16 find只读ref，N01/N03/N04/N23却传approved（无ref），首次N01即KeyError | 分开按ref和record_id定位；每个目标须唯一，不用get跳过缺失 |
| A3 | :20274 baseline仅四个derived，approvals另含perm-mcq/acc-other；:20530–31遍历全部取baseline必KeyError | 明确受信完整集合及digest覆盖；允许receipt只引用子集，但测试核实际定义的集合，不能借跳过来掩盖缺失 |
| A4 | N18 :20349–56仅加approved，没有将perm-mcq加入derived，必not_permitted，未到MCQ过滤 | 补合法permission链及实际摘要，V覆盖同时合法；断言题实际正文与identity不入块，保留可匹配正控 |
| A5 | :20498所有拒例统一rejected，而N16 reason为missing且provider映state=missing | 明确资产缺失与授权缺失状态协议后分项断言，不以改期望迁就不清晰语义 |
| A6 | §281 emit补丁遇既有dest直接write_bytes覆盖；parents=True也不取得根所有权 | 单一根拥有者、允许容器只建一次，所有文件排他创建/读回；不以exists检查替代原子排他，不复用旧bundle |
| A7 | :19565先resolve仍失原根/祖先链接；:19566–89继续把不可读与不存在合流 | resolve前核原路径链和所有输入；缺失、不可读、结构非法分开。可在现码集将不可读作为rejected/invalid_structure并留detail，不必为此无界新增错误码 |

补已要求的四个独立反例：同ID换内容／换路径／换T并同步重绑自述清单时旧许可仍拒；库存与自述ready投影一起重算时旧受信ready仍拒。当前N23只改单个approved SHA，先撞语料不一致，不是上述完整重放。

本条只准在partial/epoch追加A修订全文及纯内存文本重建/AST，不物化/导入/生成fixture或pytest。A可先独立交回，不要求重做W，真实生产签署不是修A的前提。

## 4. W：D1–D4方向部分接受，组合仍未闭合

四处API编辑已由只读子审独立文本重建：四锚各1次，postimage **61574 B / 1583568AA44C04992DE2CEF360D3A0E612801E7371B3447B4CF75BE36C1D35CA**，AST通过。E1闭括号后插入及E3取state字段已修，模型第二参记录正确，不再重复旧语法/OFF错误。§285改导入优先、补第八步，§286补全SHA和机械补丁表达，均有实修方向；**但还不能执行**：

| # | 组合后仍在的确定问题 | 解决要求 |
|---|---|---|
| W1 物化先后与路径 | §285的STEPS先02_fixture/03_capture调用HERE源，materialise却在05_apply才写candidate；08收尾仍指HERE | 在任何消费前完成受核物化；明确HERE与candidate各负责什么、每一命令实际绝对路径。不能等调用失败才补文件 |
| W2 补丁控制流 | materialise :21639–45仍在返回前把原生成器14149与终态14191比，必先拒绝；§286后续apply_patches没有实际cmd调用；cmd_apply :21126又以终态pin核§279原块 | 一次内存完成原文提取→raw核→两补丁→终态核/AST，再按排他写一次；提供合并stage全文，删除这些互相矛盾的前置终态门。不是让执行者现场拼散片 |
| W3 剩余导入/计数 | §285要求删shutil，cmd_apply :21133仍copyfile；所谓pytest三文件实际只列A和chat两个 | 保留仍用的导入或明确替换该复制；两文件是可接受选择，改计数文字，不为凑三个增文件 |
| W4 数据库/确定性 | FrozenUUID :20745–46令所有uuid4相同；capture :20917–18同库连续保存，第二次analysis主键冲突被C吞成analysis_id=None，基线比较失败；INSERT OR IGNORE还掩盖种子复用 | 每次A1运行用独立新合成DB和同起点、确定且唯一的ID序列，或等价明确设计；单一seed拥有者，后续核身份，不以OR IGNORE/REPLACE隐藏复用。保留真实save与本次ID定位 |
| W5 根拥有权 | wrapper :21396–97在stage create前可能向旧根建tmp；create拒绝后 :21422–23/:21443仍写旧根logs/99 | 取得本批排他所有权并核owner后才开写；未拥有只交会话。成功建根后再建tmp，不在旧根预热 |
| W6 捕获与临时隔离 | 两流写后才append阶段记录；write_bytes覆盖/无读回；timeout混两流且不分可得性；ambient env、.env/日志与业务来源仍未隔离；无固定basetemp；900秒杀子进程未另裁 | 已发生阶段先登记，原流分件排他/读回，异常已有字节如实留；固定私有TMP/TEMP/basetemp与导入配置/来源。外层强杀不由工具等待推导，当前不批准；不暗中删除旧数据 |
| W7 收尾白名单 | TOP_LEVEL/TOP_DIRS :21499–500不含fixture已写的manifest/receipt/registry/provenance/records/neg，会拒合法根 | 从实际获批写面生成一致白名单；核具名C四文件和候选身份，结论不扩大到整个clone/.git零写入 |
| W8 覆盖缺口 | KB桩固定非空；ON仅测非空KB，OFF只核调用。A3“旧KB空仍注入”无承载 | 增显式空/非空KB变体与ON空KB模型第二参断言，不改真实E2同层结构；仅短消息的存储断言不冒充长提示词/完整缓存档案验收 |

§286以新节补齐短摘要、机械表达两补丁，接受其文本层改进；不再将“短摘要未补”作为当前阻断。但**单段字符串重放得到两个正确postimage，不证明materialise→apply→preimage→各子进程可按当前顺序运行**。完整postimage包必须包含stage/run/所有消费路径的同一选定组合身份；修正后先交文本，当前仍不授权物化W。

“seed_database/drive签名不匹配”本轮不成立，其默认实参允许单参调用；不列作缺陷。当前A1/W1未发生，任何pytest收集数为NOT_MEASURED，不称PASS。

## 5. 回执、纯插入与三次自伤

- 当前epoch为 **38096 B / 9CB7554ACEF31F065B5997E667217DDCC374022D51B5982CCEDDD4CF29C1A7AE**，15条sequence0–14（比用户所报14条多§286回执）；全部previous_record_sha256按上一完整UTF-8行含LF校验通过。末行SHA **CA46C8CA030003E1E844F1284B481CE4B68AC29D85240E2E8FBFE0A3580D4DF8**，绑定当前1607127/7B8E…快照。
- 从当前原字节删除§286的5445 B，精确恢复 **1601682 B / 57AE7786354C83EF9B182B7902A29CAB71D4009487A6FD91C5505303635C2954**；再删§285的7698 B，恢复 **1593984 B / B223AD2183233BF205B3446778BD4AC095AD834E80F7372FF1B98606B76763A9**。接受该最终字节证明，不将其扩大为中间操作全程纯插入。
- sequence=13自报曾误改封存§283.2、后字节回退，以及手填摘要尾部。**按自报登记文本保真/身份报告偏差，不因最终恢复而追认中间改封存稿。** 当前stage7129/5C670962…已恢复；不要求重演、清理或再找大日志。不要继续手填摘要。
- §285声明“xb式创建”，实际材料里仍有write_bytes；§286又在落盘文件上write_bytes补丁。因此“全部排他、不覆盖”尚非源码事实。按§4选择**内存变换完、终态核过才CreateNew一次**，减少下一轮中间态，而不是继续堆落盘修补器。
- §277对旧before身份更正方向接受，旧sequence=4不重写；以后先读**实时文件原字节身份及最新裁定**。上次裁定落档时点的hash不是永远不变的当前baseline，合法后续追加需逐项桥接，不拿记忆数字代现场。

冻结旧manifest、原五件继续只读。Codex本轮不改epoch；本条主台账/partial外源入口由DSH下一次正常回执据实桥接，不重写0–14、不制造一个已执行G或A/W的回执。选定包封存，后续修订只在新具名节追加，单写者。

## 6. 当前授权分流与未决

| 面 | 状态 |
|---|---|
| G §276原v4.2物化＋至多16Git＋具名证据 | **按§2准一次，尚未执行/消费** |
| G §278 r1 | 不采用；原稿保留 |
| A修正、W合并包准备 | 仅partial＋epoch文本/标准库静态机械核验 |
| A/W实际根/源码/fixture/业务导入/pytest | **不批准** |
| 真实四书生成/预算、来源补证、受信T/R25/PROD、S1-B真实档案缓存、生产部署、清理、提交/推送 | 不因本条授权，各另批 |

用户非生产设计确认与真实产品维护人仍不代签；G许可不受其阻塞。四书总目标、软件实际接入及D1–D7未完成。本条的**静态认可、一次执行许可、将来执行报告、独立技术验收**四种状态不得混写。

本轮主审及三个只读子审分工复核Git/A/W；systematic-debugging用于静态数据流追踪，不现场复现。主审核G完整代码与关键A/W组合、原字节pins/回执/纯插入、现启动器/Git身份与三新路径缺失。未运行Git/pytest/Ruff/候选/业务/生成器，不建根、不清理。本轮仅新建本裁定、更新Codex索引、追加主台账与partial入口；具名保护面写前/后读回，不证明全机文件活动。

## 7. 落档读回

主台账本条入口:1995，写后 **346370 B / 9FE3982A55254F48B86334511325061489D7F82B1B2E98B021727DB1CA2AF9AC**；partial入口:21938，写后 **1610094 B / 4F213535AC097D1B02B33FC0FBE85E4D0025A7C2BFE0051A26207D9A8FB7C495**。二者分别完整保留写前344963 B/2F3E6D93…及1607127 B/7B8E0898…的原字节前缀。索引本条:42，写后 **15856 B / B6D331EEA5C32A3860F3FCECB7C182CC627C7E74A2F36A94D923F5F714F337D6**；仅日期、裁定行与G执行例外说明改变，逆转可恢复旧14945 B/BBC78045…。

epoch2、冻结旧manifest、原五件和C四具名文件均与本轮写前身份一致。Codex本轮未提交§2.3包装，未消费G授权；本条不把将来DSH的动作登记为已经发生。以上是读回时点，后续合法追加另作桥接。
