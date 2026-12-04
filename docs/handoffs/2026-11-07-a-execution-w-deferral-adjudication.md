# ADJ-20261107-001 — A批准一次限定实测；W现版不批；清单根与失败纪律明确

日期：2026-11-07（Asia/Shanghai）。裁定方：Codex。前条：[ADJ-20261106-003](2026-11-06-aw-terminal-selection-adjudication.md)。受理RQ-A-03、RQ-W-05/06/07及§328请求。审核固定到§328；已出现的§329仅为背景，不独立接受其全部历史统计或总体验收对照。

## 1. 裁定与证据基准

**A批准一次合成准入限定实测，必须使用§3唯一外层包装，run_a3原字节不改；W现版七步执行不批准。** 本条不预判测试PASS、不登记全捕获协议已通过，不授真实语料/生产/软件接入许可。

本轮重读AGENTS、前条完整裁定、选定正文与调用方，使用systematic-debugging的静态根因追踪及两个独立只读复审；没有运行候选、Git、pytest、Ruff或业务入口。A三源/runner与W七源/stage/run均独立核原字节/AST。PowerShell外层仅作Parser与文本提取核验，未执行其写入/启动分支。

写前基准：

| 对象 | 字节 | SHA-256 |
|---|---:|---|
| partial，含§329 | 2042085 | 0D141F7AD5E2448EA65D37D8B8C30A75AADAECBDBC47ED89DE4EF6E9F48CE2BD |
| epoch2 | 105585 | EFEDE6BA099AE490ADA9D73DC50AA1C24B5AC31828908325C186BE56B42E02AA |
| 主裁定台账 | 349145 | BBBE934952F6C6C6063D768BA14495FFFAD58142FD03562675BB1A22EADC35B9 |
| 索引 | 16944 | 2C15A3E0E8A7EB1F9E802B23F3AB1C350DDE588D5DDFC53C80EB0727BC6BBEE0 |

epoch实有55条，编号0–34、36–55：**缺序号35**，不是“0–55连续56条”。实际相邻原始行含LF的SHA链全匹配，末条绑定当前partial。编号缺位不补造、不重排；本条不由此断言丢了一份未知内容，也不把它升级为本次A的执行前置阻断。下次回执从实际序55链头续记56，诚实保留编号缺口与本条新增身份。

G按ADJ-002限定技术PASS及授权消费收口维持；本轮不新增G查询，不重判实际pwsh正文/全程合规缺口。“本轮Git为0”不改写G此前已实际执行的历史。

## 2. A为何本轮可以有限推进

### 2.1 已核选定身份与已关闭接缝

| 块/物化名 | 字节 | SHA-256 |
|---|---:|---|
| §309.2 → candidate/classic_recall_provider.py | 28863 | 2E555E61162581B48C1EE683F39F61C7BB6D1DC6A54889BD0A313EB72154A3C9 |
| §309.3 → candidate/build_s1a_fixture.py | 19728 | A7C28889B6BE83B702BEFB9732BE51F82A410376646F2BC3139D85D8E1222B1E |
| §309.4 → candidate/test_s1a_admission.py | 7553 | 8733AF65CA9CD8D1B027A5DB1A5D2A867E46BEC4689A0DF9FE0F732DA6049174 |
| §310.2 → run_a3.py | 7232 | 90B46CB4202E278F0387BA7016C805E256E529AB2992BAFEB67F070E976CFA17 |

三条BLOCKS与全文逐值相符；测试已用本批inventory根；模块物化名对应导入；owner建neg父；未拥有根不写旧根失败件；timeout已移除；不再拼历史补丁。N16/N28、N26新T旧许可、test11参数化及受信四元组/ready保持，未发现当前正常主路径上的确定必停/必红。A不导入聊天/config/数据存储，不应再等待W或真实生产签署。

### 2.2 本条明确处理剩余协议限界，而不是默称已修

1. run_a3本体仍继承PYTEST_ADDOPTS/PYTEST_PLUGINS，未禁自动插件。ADDOPTS可静态造成collect-only假绿或外部输出写面。**§3外层实际清除这些键，固定PYTEST_DISABLE_PLUGIN_AUTOLOAD=1，并关闭用户site/字节码；缺此外层不获批。**
2. 当前call在第一流写失败时可能未把已可得的另一流身份挂到record，读回不符的SystemExit也可能不生成99总结。**该异常处理不记完整协议PASS。** 本次只许可在独立新根取得正常路径证据；任何捕获/读回/写盘异常都按捕获失败交回，即使pytest rc=0也不得技术PASS。保留现有原始输出及缺口，不修补、不重跑。不能声称所有异常证据均已完整保全。
3. 90-steps.json实际只有03_fixture、04_pytest两个子进程记录。**明确替代§328“90里五步rc=0”的错误口径**：同步owner/materialise/change_set由已核控制流走到最终总结及71/91工件支持；两子进程有实际rc及原流；不冒充五份独立阶段退出码。无需为此改runner或再造包。
4. runner收尾只比26目录的数量。§4允许的同批一次定向只读交付须核精确目录集合、原流与身份，补足本次验收需要，而不是把len==26当集合相等。
5. provider实际__file__未在运行时独立采样。当前只能登记固定模块文件名、candidate导入路径与源身份的构造性约束；后读SHA不升级为实际映像来源采样证明。

这是对本次低写面、无外部服务的**限定测试证据口径**作明确选择，不放宽准入断言、真实生产门或文件保留纪律。异常仍失败；正常完成仍须Codex独立读证据后另判，不因本条授权自动PASS。

## 3. 唯一A执行许可与完整外层包装

执行方：DeepSeek Harness。**本轮Codex只落裁定，不代执行。**

- 一次pwsh调用，cwd固定 `G:\project\agent-a5-lowil-zone-001\four-classics-goal-run`。
- 唯一调用正文为下方完整块，UTF-8/LF/末尾一个LF：**5170B / 2B269457E4C4F6B42B1BAA8DDFA9A93CA4273C419BD6FC485ACADA1F4D3ACEE7**。对落盘代码块的Parser静态核验为910 tokens/0 errors，仅是语法检查，不是执行结果。
- 由该调用先门控，再CreateNew落盘唯一runner `...\four-classics-goal-run\run_a3.py`，读回身份后只启动一次。不得另作“先落脚本”的工具调用，不采用无环境门的§328裸命令。
- runner与根 `G:\project\agent-a5-lowil-zone-001\s1a-root-20261106a` 均须不存在；现有父目录/leaf及C四件/固定启动器/三源身份按包装门。任何不符停，不覆盖、不改名、不换路径。
- 允许runner依原五阶段创建该根内candidate、inventory/neg及26案例、logs、user_data/tmp、basetemp和指定证据。允许venv启动链、生成器与pytest子进程。无Git/模型/网络/聊天/数据库执行许可；不复制真实用户库。
- 工具等待转后台只等作业，不Kill、不重启。Python/pytest/venv工具链所有隐含文件活动未做OS级表征；本次采用关闭缓存/字节码/用户site和私有TEMP的构造性限制，不宣称全机零写入或操作系统沙箱。
- 执行期间partial/epoch单写者停留，待作业完成后才追加回执，避免runner的owner/materialise台账身份门被并发登记打断。
- **首次提交该pwsh调用即消费**，包括解析/前置门/物化失败。任何失败即停，保留已产物和原始输出，不修补、不重提、不换API、不清理。不因“未启动pytest”自判许可未消费。

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$py = 'G:\project\agent\.venv\Scripts\python.exe'
$runDir = 'G:\project\agent-a5-lowil-zone-001\four-classics-goal-run'
$ledger = Join-Path $runDir 'decisions.partial-20261102.md'
$runner = Join-Path $runDir 'run_a3.py'
$root = 'G:\project\agent-a5-lowil-zone-001\s1a-root-20261106a'
$clone = 'G:\project\agent-a5-lowil-zone-001\a15-integration-clone'
$utf8 = [Text.UTF8Encoding]::new($false, $true)
function Get-Sha256Hex([byte[]]$Bytes) {
    $alg = [Security.Cryptography.SHA256]::Create()
    try { return ([BitConverter]::ToString($alg.ComputeHash($Bytes))).Replace('-', '').ToLowerInvariant() }
    finally { $alg.Dispose() }
}
function Assert-Absent([string]$Path) {
    try { $null = Get-Item -LiteralPath $Path -Force -ErrorAction Stop }
    catch [System.Management.Automation.ItemNotFoundException] { return }
    throw ('A_GATE_EXISTS=' + $Path)
}
function Assert-Regular([string]$Path) {
    $item = Get-Item -LiteralPath $Path -Force -ErrorAction Stop
    if ($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw ('A_GATE_FILE=' + $Path)
    }
}
function Assert-Bytes([byte[]]$Bytes, [long]$Length, [string]$Sha) {
    if ($Bytes.Length -ne $Length -or (Get-Sha256Hex $Bytes) -cne $Sha) {
        throw ('A_GATE_IDENTITY=' + $Length + ':' + $Sha)
    }
}
function Get-SourceBlock([string]$Text, [string]$Section) {
    $heading = [regex]::Matches($Text, '(?m)^### ' + [regex]::Escape($Section) + '(?:[ \t][^\n]*)?$')
    if ($heading.Count -ne 1) { throw ('A_GATE_SECTION=' + $Section) }
    $tail = $Text.Substring($heading[0].Index + $heading[0].Length)
    $lf = [string][char]10
    $fence = [string]::new([char]96, 3)
    $prefix = $lf + $lf + $fence + 'python' + $lf
    if (-not $tail.StartsWith($prefix, [StringComparison]::Ordinal)) { throw 'A_GATE_FENCE' }
    $rest = $tail.Substring($prefix.Length)
    $end = $rest.IndexOf($lf + $fence + $lf, [StringComparison]::Ordinal)
    if ($end -lt 0) { throw 'A_GATE_END_FENCE' }
    return ,([Text.UTF8Encoding]::new($false, $true).GetBytes($rest.Substring(0, $end) + $lf))
}
try {
    if ((Get-Location).Path -cne $runDir) { throw 'A_GATE_CWD' }
    foreach ($p in @('G:\', 'G:\project', 'G:\project\agent',
                     'G:\project\agent\.venv', 'G:\project\agent\.venv\Scripts',
                     'G:\project\agent-a5-lowil-zone-001', $runDir, $clone)) {
        $item = Get-Item -LiteralPath $p -Force -ErrorAction Stop
        if (-not $item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
            throw ('A_GATE_DIRECTORY=' + $p)
        }
    }
    Assert-Absent $runner
    Assert-Absent $root
    Assert-Regular $py
    Assert-Bytes ([IO.File]::ReadAllBytes($py)) 255200 '199ce15a9f0d4f9522edba59338e4879d28cf61f88e377b8164bcb716275ed22'
    $protected = @{
        'api_server.py' = '5685e53a55980f89259f154200211cb1d1189a31f0cd53570d56fccc6ab551a6'
        'data_store.py' = '7d5942a97cbc0ac451e5359ac1b6b869b20f2ad8b9166baca9172781961fa0fb'
        'claude_api.py' = 'f0ad429a9e365386f9556868a8250f3c8c2568bdcb38101ba87ce97728be561a'
        'prompt_engine.py' = 'a3e73f1c55e48ac37cf5d4ac1401a1ed4e0f003a76e1beb87ce70c3f7db1a3f6'
    }
    foreach ($name in ($protected.Keys | Sort-Object)) {
        $p = Join-Path $clone $name
        Assert-Regular $p
        if ((Get-Sha256Hex ([IO.File]::ReadAllBytes($p))) -cne $protected[$name]) { throw ('A_GATE_C=' + $name) }
    }
    Assert-Regular $ledger
    $text = $utf8.GetString([IO.File]::ReadAllBytes($ledger))
    if ($text.Contains([string][char]13)) { throw 'A_GATE_LEDGER_CR' }
    Assert-Bytes (Get-SourceBlock $text '309.2') 28863 '2e555e61162581b48c1ee683f39f61c7bb6d1dc6a54889bd0a313eb72154a3c9'
    Assert-Bytes (Get-SourceBlock $text '309.3') 19728 'a7c28889b6be83b702befb9732be51f82a410376646f2bc3139d85d8e1222b1e'
    Assert-Bytes (Get-SourceBlock $text '309.4') 7553 '8733af65ca9cd8d1b027a5db1a5d2a867e46bec4689a0df9fe0f732da6049174'
    $body = Get-SourceBlock $text '310.2'
    Assert-Bytes $body 7232 '90b46cb4202e278f0387ba7016c805e256e529ab2992bafeb67f070e976cfa17'
    foreach ($n in @('PYTHONPATH', 'PYTHONHOME', 'PYTHONSTARTUP', 'PYTHONWARNINGS',
                     'PYTHONIOENCODING', 'PYTEST_ADDOPTS', 'PYTEST_PLUGINS')) {
        [Environment]::SetEnvironmentVariable($n, $null, 'Process')
    }
    $env:PYTEST_DISABLE_PLUGIN_AUTOLOAD = '1'
    $env:PYTHONDONTWRITEBYTECODE = '1'
    $env:PYTHONNOUSERSITE = '1'
    $handle = [IO.File]::Open($runner, [IO.FileMode]::CreateNew, [IO.FileAccess]::Write, [IO.FileShare]::None)
    try { $handle.Write($body, 0, $body.Length); $handle.Flush() }
    finally { $handle.Dispose() }
    Assert-Bytes ([IO.File]::ReadAllBytes($runner)) 7232 '90b46cb4202e278f0387ba7016c805e256e529ab2992bafeb67f070e976cfa17'
    & $py -B -X utf8 -W 'error::SyntaxWarning' $runner
    $aExit = $LASTEXITCODE
    if ($aExit -isnot [int]) { throw 'A_EXIT_NOT_INTEGER' }
    Write-Host ('A_PY_EXIT=' + $aExit)
    exit $aExit
}
catch {
    Write-Output ('A_ENVELOPE_FAIL=' + $_.Exception.ToString())
    exit 70
}
```

`A_PY_EXIT`是venv启动命令的当场LASTEXITCODE回显，不冒充重执行解释器退出码的独立采样。pwsh自身退出码按作业元数据单列；若缺失不补猜。外层错误是A_ENVELOPE_FAIL/70，不掩饰成pytest结论。

## 4. A结果交付与一次定向只读核验

本条包括作业完成后的**一次**定向只读证据交付调用，限本次实际取得所有权的根及runner、选定源/C四件/启动器身份；不创建新审计文件，不扩展诊断、不补跑。前置失败且未拥有根时，不读取同名外来根；只交会话已有输出及门失败位置。

交付：

1. 原始调用/结果/后台回收定位、可见seq/callId及作业状态；不可见如实缺口。完整会话stdout/stderr与A_PY_EXIT，pwsh元数据分别登记。
2. 根内实际文件相对路径、类型、字节数和原始SHA；00-owner、71-materialise、90或99、91-change-set及两对子进程原流。JSON按原字节读取，stdout不经PowerShell原生命令管道重编码做哈希。没有的件列缺口，不追补。
3. 精确案例目录应为：N01–N13、N15–N21、N23–N28（26个，含N13/N18/N19三个正控）。同时核目录类型、缺项/额外项；不能只报count，23拒例与三个正控分开。
4. 三份candidate、run_a3、启动器及C四件后读原字节身份；71归档绑定必须相符；C根bazi_data.db*仅具名只读列举。异常现场不得清理。
5. 实际pytest原始摘要/项数/失败或跳过据输出登记，不预钉39；39仅当前15函数及参数化的静态理论数。成功须两子进程rc=0、流长度/SHA与记录一致、完整pytest实际运行证据、90终态及91结果、精确案例与保护身份核对均成立；任一捕获缺口即不登记技术PASS。
6. 这不是完整五阶段独立采样、运行期provider映像采样、全程无污染或生产许可。若进程返回0但原流/记录不完整，按捕获失败；不为完善报告再开第二次查询或重跑。

普通partial＋epoch追加结果回执仍按恢复治理允许，不属于上述第二次执行；不改原五件或旧manifest。

## 5. W：RQ-W-05现版驳回，有明确源码依据

核对 `stage_w9` 7863B / 8986FDA6D7AA9BFFE6605C127294216545343525BC060B77DC519C93191FA15D、`run_w9` 5935B / B2C234768924B67DA4B5AC7CFD024E76F5A3619E5F3EA92FF44DE70F1FC1B93E及七条BLOCKS，全长度/SHA/AST匹配。全文确已被选中，旧PATH_PATCHES/旧六pin及二次candidate.mkdir问题关闭，不以旧问题拒批新版。

当前断点（行号为本轮partial快照）：

| 项 | 事实 | 窄修方向 |
|---|---|---|
| 首步必停 | stage30349建ROOT后，30350直接mkdir TMP=ROOT/user_data/tmp，未先建user_data；30351无parents，owner尚未写即异常 | 固定顺序先排他建user_data，再tmp，保持唯一容器拥有者 |
| 无owner流写 | run30519只看LOGS.is_dir就写首步out/err；finish的owner门没有覆盖call，首步失败仍写无owner半根 | 成功核本批owner后才根内捕获，未拥有仅会话原始流/事实 |
| chat新库/删库未修 | chat30026指定a1.db后import触发data_store.init_db；test02再drive_once见exists即停。ON _run30056仍调fresh_database，其29351–53会unlink DB/WAL/SHM | 独立bootstrap和每请求新库、先绑真实DB_PATH再单seed；去掉本批实际删库调用，不只换一个函数 |
| compare两处必错 | 30156–63指定最终DB并import已建库，30165 drive_once拒绝；30180仍访问不存在的api_server.prompt_engine | 区分bootstrap/请求库；显式导入prompt_engine模块或读取已核sys.modules，不改生产API添属性 |
| 合法工件被拒 | compare30184写ROOT/91-a1-off.json，gate29029 TOP_FILES不含它，29066–69必判root_extra | 统一实际白名单及最终91-change-set发布位置；不恢复未来90总结自依赖 |
| 配置仍可重载 | run30446–48未隔离BAZI_LOG_FILE；删环境键不阻止C config._load_dotenv加载真实.env，未有受控合成配置 | 导入前配置/私有日志与业务来源闭合，不读真实密钥、不改C/.env |
| 捕获/支持身份回退 | record要到call返回才入main列表，流写异常丢当前记录；30385–86复制C三支持模块未核固定pin | 先登记阶段/两流事实、独立处理写失败；恢复三个已知支持SHA门，无需重做API四编辑 |

capture §313已正确区分bootstrap、capture-1、capture-2三个库，本轮不再用“capture仍同库”错误否定它。模型第二实参、空KB正控、无包装强杀等既有正确部分保持；但它们不能替代chat/compare仍未修的链。未授权落盘stage_w9/run_w9或建W根，不能用已知必停的一次运行消耗现场。

**准许继续的仅是上述W窄修文本及选定终态清单**，保留历史全文，不重开十脚本设计。W不依赖A现场、不复用/改写A根。修完提交唯一新stage/run及受影响源块完整身份后，再申请W执行。

## 6. RQ-W-06 / RQ-W-07及整体边界

- **W-06：确认**，本批 `BAZI_CLASSIC_MANIFEST` 应指 **`ROOT/inventory`目录**，不是ROOT，也不是manifest.json文件。该目录须同时承载manifest、receipt、registry、records；与生成器argv和provider的root语义一致。这是合成清单定位，不是实数据T/生产许可。
- **W-07：确认失败即停，不预授重跑**。可据原输出追加诚实失败登记、已允许的窄文本修订/勘误；不能物理修脚本/数据后重跑，不将意外错误码一概称工具缺陷。新的实际执行、换路径、清理或探针各需另裁。
- A与W分立。本条只窄替代ADJ-003中对应A禁止条款，启用§3一次A例外；W禁止及G消费收口不变。Codex不在本轮执行，也不代调用外部goal resume；DSH先读本条后可依许可下一轮执行A，不再等待另一个“准备是否完成”的裁定。
- 真实四书蒸馏、来源覆盖、T/R25用户签署、预算、PROD、S1-B真实软件接入、D1–D7未因本次合成许可完成；提交/推送仍未授权。§329“本轮无pytest”仅限当前A/W准备，不撤销历史已验收测试；其全局措辞不得抹掉原结果。
- 原五件、旧manifest、C/M业务原件、G证据保持；执行证据不清理。裁定/主台账/索引/partial登记本条，DSH下次从实际序55续记，保留缺号35而不补造。

## 7. 本轮落盘复核

本条入口已登记：主台账2007行、索引44行、partial30856行。主台账原349145B前缀与partial原2042085B前缀的SHA分别匹配§1写前值；索引更新当前状态和维护日期，不作追加前缀断言。epoch、旧manifest、原五件及C四个业务文件共11项长度/SHA前后均不变。

从本条落盘文件重新抽取唯一powershell块，仍为5170B / 2B269457E4C4F6B42B1BAA8DDFA9A93CA4273C419BD6FC485ACADA1F4D3ACEE7，Parser 910 tokens/0 errors；未执行其写分支或子进程。Codex追加后partial为2047061B / 70915BEEC131F8E232BE2CE04C003A405E322154D605174CF7884208C3FD702B，供DSH下一条真实回执桥接，不代写执行记录，也不升级为全工作区零变化证明。

