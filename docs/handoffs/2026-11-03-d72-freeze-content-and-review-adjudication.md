# ADJ-20261103-001 — D-72冻结内容核对、计划复审与D-23权限拆分

日期：2026-11-03（Asia/Shanghai）。裁定方：Codex。对象：既有D-72及其关联D-23，重点审核运行partial的§172–176；不是新增D编号，也不审结后续§177–180或其他待裁事项。

## 1. 结论与替代范围

三对象收据模型、payload内PENDING占位的设计说明，以及不运行Git的blob摘要复算方法，在下述限定面接受。不因缺少Git调用而要求重做数据；但撤回“验收链内容侧全部通过、只剩图论/程序手续”的概括。NON_COMPLIANT、正式门禁和生产封锁维持，D-55来源补证裁定不变。

Codex明确受理本地人工验收工具链计划的工程复审；不是等待未指定人员批准。当前计划仍为DRAFT / NOT AN IMPLEMENTATION BASIS，本次没有完成全文复审，也没有批准实施、真实人工审核或数据接受。工程裁定不替代独立人审与最终人工接受。

本条补充D-72内容/程序边界；不撤销ADJ-20261102-001/004的恢复与禁止执行条款，不恢复损坏decisions.md，不将恢复片段当原始执行包。

## 2. 本轮独立核对到的事实

读取根为`G:\project\agent`，均直接读文件原始字节；未调用Git、未导入或执行生成器。

| 对象 | 原始长度 | 独立复算与范围 |
|---|---:|---|
| `scripts/generate_acceptance_manifests.py` | 21876 B | CR=0；raw SHA与LF SHA均为`6e18b39afc9ffcba0cb794cab314b0687f1a3090ab7ae6eac05fb0b9e8018d52`；纯内存blob SHA-1为`4012500ab0754f3a93608461e2913ab05869dc8b`，均匹配本地收据声明 |
| `2026-08-20-classic-texts-acceptance-freeze.json` | 1774 B | raw SHA `35f611a1f19cf037081083194dda229ce18cf77f4764df551af44ba30ffaf750`；schema 2.0与三角色声明存在 |
| `2026-08-20-classic-texts-candidate-identity-manifest.json` | 275858 B | CRLF→LF后SHA `7366d6a9d6cc07a641d876e25ccaff0cfdff52c19a62d475dad95a52f27a4cca`，匹配收据 |
| `2026-08-20-classic-texts-chapter-identity-manifest.json` | 554847 B | 同口径SHA `8687f681537204b18b7743913225c408e4957699b5a036846f90eaba8aeffe4e`，匹配收据 |
| identity的output/phase8两组 | 8+3条目 | 各8/8、3/3的LF字节长度/SHA/blob摘要匹配；两组有重复路径，非11个独立文件 |
| identity的snapshot_identity组 | 3条目 | 3/3 LF摘要匹配 |
| identity的extracted组 | 383条目 | 383/383 **raw**长度、SHA和blob摘要匹配；强制CRLF→LF后仅327/383 SHA匹配，不能统一称LF相等 |
| identity的derived_root_raw组 | 303条目 | 303/303 LF SHA匹配 |
| `2026-08-20-classic-texts-freeze-anchor-record.json` | 5939 B | 四字段及顶层键检查相容；仍为LOCAL_ONLY、FORMAL_GATE_BLOCKED、`provenance.independent_approval="none"`，不升级为独立批准 |

上述specs文件均位于`G:\project\agent\docs\superpowers\specs\`。章节manifest身份本轮已核；§175逐章规则/题目归属与383章计数没有在本轮另行全量重放，不把执行方报告冒充本轮独立核验。

**字节域勘误**：生成器:122–130的`blob_info`对`git show`返回字节直接求SHA，字段名虽叫`sha256_lf`，此函数并不执行换行归一化。extracted的56个文件若归一化就不匹配，不是本轮发现数据漂移；例如raw_001原12913 B完全匹配声明，含75处CRLF、其中25处CRCRLF，归一化后变12838 B。不得为了字段名去修改这些冻结声明或原文。主审最初统一套用LF转换出现不匹配，随后按raw重新核对383/383，并保留此方法修正。

内容匹配只证明所比较字节与本地声明的关系。不证明声明可信、来源已核、所属提交、冻结tag、历史持续不变、采样审核通过或准入。§174既有provenance摘要疑点不因本表消失；D-55前80章/1542条来源补证仍开放。

## 3. 三对象与纯blob哈希的准确解释

收据声明：candidate=`51eb92b5e332fd425e241c940ec4c45c243db6ed`；tooling payload=`5b960b6c971bfe09ea8ece3936d226c3f2514f5b`；freeze tag=`CLASSIC_ACCEPTANCE_FREEZE_V1`。锚点另声明freeze commit=`b7c62738005ed2babd1e577ee3b9dcdee382c8f9`，tag object=`c3a1e37f261b086bd31cdb9deab6453587df7b3d`。本轮没有读取Git对象去证明这些归属。

payload收据PENDING、仅冻结提交定稿，是note及设计所述协议，不是缺陷；“历史payload实际就是PENDING”仍待对象原件核对。

对SHA-1对象格式，纯内存计算`SHA1(b"blob " + ASCII十进制字节长度 + b"\0" + 原始字节)`可得该字节串的blob OID，不调用Git、也不写对象库。在现有纯文本/哈希准备范围内允许，不构成D-23实际Git权限。长度必须是字节数；若主动LF归一化，只能称“LF派生字节的OID”。

`.gitattributes`的`text=auto eol=lf`或文件LF-only，均不能单独证明工作树等于指定提交：尚有未提交修改、属性/过滤与提交归属等独立问题。双摘要是两种算法与同一声明匹配，不是两份独立信任来源；也不证明“自某提交以来从未变过”。不得借此离线遍历/重建Git对象来绕过现有查询禁令。

## 4. `--check`与图核验必须分批

生成器:309–399的`verify_freeze`除tag类型/OID、提交祖先关系、差异路径外，还读取payload manifest/generator，**从candidate内容重新生成manifest**并核对当前运行生成器身份。其实际退出码是代码执行事实，不是仅凭图关系或静态哈希可推出的事实。

该函数没有读取payload中的receipt内容，因此即使未来`--check`为0，也不能单独作为payload receipt确为PENDING的直接证据；该字段须另取指定提交的receipt原字节。默认模式:421–423会写两个manifest，严禁误用；`--check`控制流没有相同显式写入，不等于整个Python/Git工具链零落盘已证。

设计要求在freeze commit的干净detached上下文运行冻结工具。不能将“允许一次只读Git”扩成创建worktree/检出、直接在脏主树运行`--check`或生成manifest。本次二者**均未授权执行**。

## 5. 计划复审的实质问题与责任

已定位确定的汇总口径错误：设计:32、计划F1/:70把MCQ随机合计写128并声称128+194=382；详细设计§4.2/§4.4实际是三命128，其他三书42、13、5，四书随机合计188，188+194=382。规则342+267=609，两类合计991。**采用详细分项解释此算术歧义；不是把总量改成322，也不是重新批准抽样算法或已运行样本。** 计划示例本身已有188，须逐消费点对账，而非只改摘要。

原冻结设计/生成器/manifest/receipt本次不修改。以独立勘误/差异说明记录128的作用域与188的四书汇总，作为Codex计划复审输入；需要修改冻结对象时须另裁，不能偷偷刷新原件或SHA。

复审输入应绑定以下当前原字节：

- 计划v2：254937 B / `ed22bea3ae3833afcc93006871af002edd590d212faa69119ccec37d043ed5ff`。
- 设计v4.6.1：44010 B / `2c7c772a1738bd1e1b45024f8ded66f19e12993f0a619c6f00b020c5039b7518`。
- NON_COMPLIANT说明：6837 B / `e25fdfa467ab3d63b0de4e0830ae9b672bcab5224f155b2306bbadeb8c8c4013`。

计划复审由Codex承担工程裁定；DSH提交变更/断言对应表和既有复审原文入口，找不到的原文明确缺失，不伪造历史。设计批准只授权修订计划、不批准计划，见设计:18及计划横幅。缺授权不能反向证明历史工具“必未运行”；本轮没有核验其全部历史执行记录。

解除NON_COMPLIANT还涉及独立人工内容审核及其回执、明确接受、Phase8重冻结审批、外部归档和干净正式门禁等分立条件（设计§8/§10和现存说明）。本轮不判它们已经履行；不因机械内容匹配而取消来源门，也不预定只能整体重生成。

## 6. DSH下一批允许与禁止的动作

**现在允许的最小准备批**，仅在既有partial/recovery-manifest追加文本，保留原件和历史回执：

1. 绑定上述计划/设计身份，提交“既有复审问题→计划对应段→拟处置→验证断言”的精确对账，先纳入128/188与raw/LF域勘误。可定向读取具名计划、设计、生成器、收据/manifest及现有NON_COMPLIANT说明；只做文本/stdlib纯内存哈希、JSON/语法处理，不导入或运行业务函数，不生成候选实现或测试产物。完整计划尚需Codex单独复审，不以本条代替。
2. 另交**一次小范围只读Git核验的完整请求正文**：固定仓库绝对路径、实际Git路径/版本或可核身份、上述完整三提交/tag钉值、限定查询与调用数、环境隔离（含replacement影响处置）、二进制输出/rc留存、失败即停。范围只覆盖三提交存在/类型、tag对象与peel、payload→freeze祖先/receipt-only差异、指定receipt/manifest/generator的提交内原字节。不得夹带全工作区普查、fetch、worktree创建或状态修复。当前未提交完整正文，所以**不产生实际Git执行许可**；D-23其余工作区普查请求也未一并放行。
3. 把`--check`作为后续独立执行批列明冻结运行上下文、完整命令、解释器/生成器身份、临时/缓存写面、捕获和停止纪律；先等待图核验与上下文裁定，不与第2项合并消费。

**未授权**：任何真实Git或`--check`/默认生成器运行、worktree/clone/检出、工具实现与测试、修改冻结原件/数据/provenance、联网补档、模型调用/预算、真实人工审核启动、生产/软件接入、清理、项目提交/推送。准备完成交回，不重复轮询制造进展。

## 7. 入账与留存

本轮读取了当前材料及两份只读子审，主审再核关键控制流与字节。只更新本裁定、主裁定台账、索引及partial的Codex入口；不写原零字节`decisions.md`，不改恢复manifest及源码/语料。历史partial新增的§177以后内容未在本条审结。

追加前：主台账334570 B / `7A65D9CE8654E4A48E2E22268C0F6300B2BBB864C3B2E356D94C1276331A1BEA`；索引9152 B / `4EC54450E5B311D091E4B57D72F9ECACE8878A8F897195C05FCAFF1FA61F7206`；partial736947 B / `290801D5EF9B923E23D586657303B3536F85D00D081F2355DC5E21C963B4F285`。partial正在被执行方追加，不能把用户报出的§176大小当当前冻结身份；本次Codex只追加自己的入口，DSH可在下一份正常回执记录，不覆盖其历史清单。

另登记主审辅助读取的一次文件名缺`-manifest`导致路径不存在，未据此下结论；随后按receipt明确文件名读到原件。最初摘要枚举输出过长已改为分组计数，未以截断输出充当完整逐件报告。

写后复核：主台账和partial的上述旧字节前缀完整保留；恢复manifest372202 B / `2E6420CF5D7E0071D235DB5576EE0200905191C59C668104F2F5F978CE56A877`未变；原decisions.md仍为零字节。索引仅维护日期、裁定行和有效运行入口按本条更新。

四书蒸馏、完整S4/T1、受信准入、真实软件接入及D1–D7仍未完成。
