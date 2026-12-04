# Q3 五文件合成包 TDD 计划 v0.1

2026-10-03；批次41。可交执行范围复审；本轮只编写计划，未落实现或运行测试。
目标是将批次40的最小包变成明确的输入、接口、RED/GREEN及未覆盖清单。
根/基准及创建范围尚待确认，不从“继续下一步”推导系统变更或正式G-R2完成。

## 1. 依据与执行入口条件

| 依据 | 本轮原始字节SHA-256 |
| --- | --- |
| [冻结候选对账 v0.1](../specs/2026-10-03-q3-freeze-candidate-reconciliation.md) | `e85817ee9f70d7642223cb2eff1dd1f655e11f095738379d400bd721daf780f6` |
| [存储/保持载体 v0.1](../specs/2026-10-03-q3-storage-keeper-schema-design.md) | `c6ea3a113739e3292914648102278027055b25bacbae429ced15045a7b1b4e66` |
| [联合载体 v0.1](../specs/2026-10-03-q3-joint-carrier-schema-design.md) | `e0fa2b646025c1dc58aa5302df764399891fc8ce8377e424cb2273eb2002fef5` |
| [G-R1 v0.4](notes/classic-distillation-m0/2026-09-17-01/2026-09-22-q3-gr1-registration-spec-draft.md) | `36a49473951d7215e20016a37eca7a1d84d0727a7a5b7a0c260e2dafe5ffa485` |

本轮HEAD=`3226bc8bc41c0f0becff8595eb2982eccbd17c3d`，不是实施基准。
建议沿同宿主设计使用完整基准`8902635f5b33c37606cc0dd0ced60077af1dbbd4`、
分支`codex/q3-trust-registration`及根`G:/project/agent-gr1`。本轮只读确认
该commit存在、分支与根尚不存在；不刷新远端，不改当前main或搬活跃WIP。
执行前一次性确认这组实参及下列五文件/合成运行范围；确认不包括冻结、
账户/ACL/服务、真实材料、消息归档、A登记、V、提交推送或M0-B关闭。

前置复核若发现根/分支被占用、基准对象缺失或上位SHA变化，报告具体差异，
不覆盖/删目录、不自动换基准。worktree清理不在范围内，既有临时工作树不碰。
准备后读取目标树AGENTS及相关配置；新增约束与本包不相容时先报差异。
计划不要求先关闭全部真实资源门才做合成测试，也不以合成通过关闭这些门。

## 2. 五文件、接口及返回值边界

以下均拟议新增；公共函数名是实施目标，不是当前已存在API。

| 绝对路径 | 职责及调用方 |
| --- | --- |
| `G:/project/agent-gr1/q3_trusted_registration/__init__.py` | 空包入口；测试导入，不初始化状态或I/O |
| `G:/project/agent-gr1/q3_trusted_registration/carriers.py` | 严格JSON/17种新载体及Ref纯校验；供测试和storage调用 |
| `G:/project/agent-gr1/q3_trusted_registration/storage.py` | 精确七表、内存载荷/指定闭包片段检查；仅测试调用 |
| `G:/project/agent-gr1/tests/test_q3_trusted_carriers.py` | 解析、跨对象绑定及内存突变；fixture在本文件 |
| `G:/project/agent-gr1/tests/test_q3_trusted_storage.py` | DDL/事务/片段字段边/无副作用；fixture在本文件 |

建议函数契约（允许实现内部私有函数，不新增wire字段或模块）：

- `parse_carrier(raw, expected_type)`：只收immutable bytes，严格解析并核对原
  canonical字节；返回脱离输入的解析值。联合11类型＋操作6类型，字段/union
  原样来自上位表；Ref解析只证明类型和绑定，不提供资格/身份有效布尔值。
- `check_reply(operation_raw, reply_raw, referenced_bytes)`：内存字节映射按
  `(record_type,sha256)`取唯一值，验证完整请求绑定、期待类型和批次40§4。
  不调用网络/保持者、不声称通过对端认证或最新性；返回已验字节身份。
- `create_schema(connection)`、`check_schema(connection)`：只收测试创建的
  `sqlite3.Connection`，无路径参数/隐式打开文件。七表DDL沿存储§3；前者
  要求空库及无活跃事务，后者只核结构/连接设置，不自动修库或开READY。
- `check_payload_rows(rows)`：输入序列每行(domain,digest,byte_length,raw)，
  在转dict之前拒绝重复键、错误域/长度/hash；返回不可变bytes索引。
- `fragment_edges(domain, raw, request_raw=None)`、
  `check_fragment(roots, rows, request_raw=None)`：仅§4列出的片段，返回
  所需地址集合并对输入集合双向比较；无完整生产闭包/准入/历史重放含义。
  roots为不重复的受支持源(domain,digest)地址序列，须存在于已验rows；
  必要集合包含根本身及沿支持字段递归可达的全部地址。fragment_edges
  只提取直接边，check_fragment负责遍历至message/evidence_blob终点并
  比较集合。request_raw只是state_change的格式/目标绑定旁证，不作为根
  或自动加入载荷集合；不得由调用方直接提供“已算好”的必要集合。

错误使用既有类别，错误消息不包含正文；可在carriers内定义携带code的
ValueError子类。协议UInt超过SQLite容量在存储边界报RECOVERY_REQUIRED，
bool不当整数。不导入实验模块，不接SyntheticDecision/Witness/oracle。
测试可以直接操纵自己的内存数据库以构造坏库存；实现不开放业务apply。

## 3. 合成输入和测试独立性

所有身份采用合成repo/database/actor，规则/题/消息正文人为构造；不读取
真实A/S、805字节原消息、封装包、固定生产blob或WIP作为fixture。
可构造恰805字节的合成JSONL记录验证终止符纪律，但不能声称重放原批准。

17种正例及其字段集预期写在测试中，按上位逐一审阅，不从实现字段表反向
生成全部测试。测试自行用标准json/hashlib构造规范字节及独立SHA期望。
非canonical/重复JSON键用原字节字面量；不让dict先吞掉待测重复键。
每个负例从对应合法正例复制，只改变被测维度；必要的外层摘要同步重算，
保证真的到达被测语义门。纯hash错配例则保留外部pin用于测试hash门。

SQL正例由测试独立列预期列/PK/FK/索引/STRICT清单，不能只断言DDL字符串
等于实现自己导出的字符串。DDL约束层测试与解析层测试分开；前者直接
执行内存SQL到COMMIT，让SQLite实际触发约束，不允许先由解析器拒绝假绿。
所有DB使用`:memory:`；不读取或创建持久库，不测试备份/重开/断电实效。

## 4. SK04字段片段：覆盖与未覆盖精确表

此包检查结构边和同字节身份；以下三类源加两类终点构成有限片段。
SourceCheck/TaskScope/RoleGrant须先完整校验各自既有字段schema；不得因
只测边而允许源对象未知键。完整A/S/Event/Context根不在片段范围。
这些既有类型及MutationRequest的纯格式校验由carriers内部函数承接，
不计入“17种新载体”，也不把格式通过当作资格或授权有效。

| 片段源字段 | 本包实际检查 | 独立正反例 |
| --- | --- | --- |
| SourceCheck.messages[] | MessageRef表示/长度/hash、消息ID/角色结构、同一immutable字节；message是终点 | 合成JSONL终止符被换/长度错；固定记录被重复ref引用须按上位数组唯一规则拒绝 |
| SourceCheck.target_sha256：task_scope/role_appointment | 分别指task_scope/role_grant原字节；用途与目标域一致 | 同hash错误域不能借字节相同放行 |
| SourceCheck.target_sha256：state_change | 请求target仅task_scope或role_grant；target_sha等于请求目标SHA；完整请求格式也须先合法 | 错绑另一个合法对象；完整请求hash误作target只在目标比较单元层测，不伪造完整摘要互含图 |
| TaskScope.contract_sha256/candidate_list_sha256 | evidence_blob原字节hash | 将文件重编码后内容等价也拒绝原字节pin错配 |
| TaskScope.items[].object_sha256及related_objects[].sha256 | evidence_blob为完整canonical合成记录，kind/id与相应字段全等；不strip/裁字段 | 增加无关字段使完整记录hash变化；同类同ID多值不得dict吞掉 |
| TaskScope.confirmation_messages[] | MessageRef→message | 少一条/多一条输入分别拒绝 |
| RoleGrant.scope_sha256及appointment_messages[] | 指唯一scope及消息终点，完整item/purpose结构约束 | 错scope、缺任命消息、遗漏/额外关联分别拒绝 |
| SourceCheck verifier/result/limitations、Scope KI与标量、Role标量 | 只按各自schema验值，不形成载荷边 | 合法理由/标量中含64hex不得展开；不从字符串授资格 |

支持的SourceCheck purpose只含上表三项；semantic_confirmation、field_approval、
approval_confirmation、bootstrap及state_change指向A/S，在此有限片段明确
SCOPE_MISMATCH。不是改上位purpose枚举或宣布这些业务用途无效。
终点evidence_blob/message不自动扫描正文；一个未支持domain即拒绝，不当
“不透明已验对象”放行。20域的字节行校验与有限片段支持集合是两个边界。

未覆盖：A/S全部字段边、包11成员/inputs两个固定键/历史Git及freeze归属；
联合载体/Event/Acceptance的完整历史闭包、GenerationRef前态资格、当前
窗口完整性、管理员/核验者归属、正常撤销与历史伪造的完整生产重放。
TaskScope引用候选文件在本包只验原字节，不证明其真实成员与治理授权。
SQL测试可保存合成Event/Acceptance/Context以验证配对，但不调用片段校验
冒充该事件完整验真。SK04总体仍为部分覆盖；SK05不由本包完成。

逐revision关联及全库并集校验也未由check_fragment实现：后续应构造两个
revision共享M，仅删第二个关联，M仍被第一条引用，确保缺项不会先被FK/
全库孤儿门拦截；多项对照把仅第一条必需的M_extra追加到第二条关联，全库
集合不变。全库孤儿门另用新增合法payload而不增关联的用例。不能以本包
内存片段少/多一叶，声称这三个持久库存门已测或突变已检出。

引用环必须分两层测：完整字节路径按摘要和目标校验拒绝错误绑定；DFS
算法另用非wire的抽象邻接表构造回边，证明访问栈门。不能为了造SHA固定点
假正例而关闭hash检查，再声称端到端已到环门。共享叶节点/DAG复用应通过，
只在当前访问栈判环；全局visited误判复用也须有反例。

## 5. 用例清单与删除门要求（均未执行）

C类函数在test_q3_trusted_carriers.py，S类在test_q3_trusted_storage.py。
每行可含参数化多个用例，编号数不等于最终pytest数量。

| 编号 / 拟议测试函数 | 断言和对应删除门 |
| --- | --- |
| C01 test_import_has_no_side_effects | 核对候选包导入路径；包代码不得主动打开文件/网络/DB；解释器加载模块的只读行为不计作包业务I/O，禁写pyc；不声称OS隔离 |
| C02 test_all_carrier_schemas | 11+6每类型正例；每顶层键逐一少/多、错误version/type，全部拒绝；删exact-key/type门被检出 |
| C03 test_strict_bytes_and_scalars | 重复键/BOM/非法UTF8/Unicode/NaN/bool整数/空白规范化/尾换行拒绝；删各原字节门被检出 |
| C04 test_ref_and_union_bindings | CarrierRef/OpRef不能互扩，Qualification/subject/Head/pending分支错配，排序/重复拒绝；删union/type门被检出 |
| C05 test_reply_action_fields | 四动作×两checkpoint null及observation null/错类型/错phase/错消费引用；read_current全等，变更不新增恒等假设；删对应门被检出 |
| C06 test_reply_request_binding | 操作ID/hash/challenge/repo/database/provider错配；新ID挑战配旧Reply拒绝；只证明字段绑定，不称真实挑战/对端认证 |
| C07 test_sourcecheck_target_edges | §4三用途域、state_change目标hash；负例同步其他SHA并证明到目标门；删目标门被检出 |
| C08 test_graph_stack_and_shared_leaf | 直接测试抽象DFS回边拒绝/共享叶通过；删栈检查失败；与完整字节路径测试结果分报 |
| S01 test_exact_schema | 七表精确结构、额外表/view/trigger/显式索引、缺FK/unique/STRICT拒绝；删结构门被检出 |
| S02 test_connection_and_capacity | 事务外启用并读回FK，关闭FK即拒绝；整数边界/超界不截断；删设置/容量门被检出 |
| S03 test_deferred_pair_commit | 只插Event或只插Acceptance，所有其他FK合法，到COMMIT失败；完整配对同事务通过；分别移除两条配对FK须检出 |
| S04 test_payload_identity | 20域合法字节行、错误domain/hash/length/重复地址；转dict前拒绝多值；删重复/身份门须检出 |
| S05 test_fragment_exact_membership | §4每条边正例；少一叶、多一合法孤儿、理由hash误展开、共享叶复用；删集合双向任一方向须检出 |
| S06 test_fragment_record_identity | 完整记录hash/kind/id与TaskScope一致；同ID多值、字段裁剪/strip、文件hash冒记录hash分别拒绝 |
| S07 test_fragment_scope_refusal | 不支持A/S/Event完整根及未列用途/domain显式拒绝，不返回部分“成功闭包”；删范围门被检出 |
| S08 test_atomic_failure_window | 合成payload/Event/Acceptance/关联分步SQL后抛错并回滚；七表逐行等于测试前快照；完整事务后增量精确；不称业务接受验证 |
| S09 test_error_redaction | 合成消息放唯一正文标记，格式/hash/约束失败异常中不得出现；不外推备份/journal/转储泄漏边界 |
| S10 test_existing_schema_unchanged | create_schema对非空库/活跃事务拒绝；check_schema发现错误不修表；七表/未知表原字节值不变 |

到达性用测试侧调用记录/语句trace或对明确私有校验函数的窄spy，不在产品
接口增加任意验证回调。每个删门突变须有合法正例通过且对应负例失败；
collection/import错误、无测试选中、超时及无关失败均不算检出。内存源码
变异只在测试进程构造临时模块命名空间，退出恢复，不生成磁盘mutant文件。
新增私有函数若被直接测试，应标明层级，不冒称完整业务入口已验证。

## 6. RED→GREEN执行步骤

每项按一个2–5分钟动作推进，复杂参数集拆多次迭代，逐次记录实际输出。

1. 范围实参确认后建立隔离树，核准五路径及基准；记录Python/SQLite/pytest
   实际版本，仅查询不安装。保存现有树状态，基准文件不修改。
2. 写C01/C02合法例与缺模块RED，建立空包和最小解析入口使合法例通过；
   每次只补一组类型，重复键/非法字节RED应是断言失败而非导入失败。
3. 按C03/C04补精确嵌套字段与union；所有11+6类型均有独立正例后补C05/C06。
   Reply检查只依内存对象，记录认证/新鲜度仍未实现。
4. 写S01/S02 RED，加入精确DDL与结构检查；先在内存实际执行一次完整建库，
   再分别构造缺约束/extra对象。测试发现规格矛盾时报告，不放宽断言迁就DDL。
5. 写S03到COMMIT的RED/正向对照；实现中不通过手工提前抛异常替代延迟FK。
   该SQL层用例保持meta在合法空头，隔离延迟配对FK，不执行应用层头一致
   校验；删除其中一条配对FK的变体必须令对应单边COMMIT成功、使测试失败。
   这只证明SQL配对约束，不能把该故意不完整的业务库存称为合法接受前态。
   S08插入中间点中断逐个跑；失败后先显式ROLLBACK，再与测试前全表快照比较。
6. 写S04/C07及§4逐字段片段：每条边独立正例、少/多/换字节负例，再实现
   extract/解析与集合；加C08、S05–S07。不借运行真实包补fixture。
7. 写S09/S10，检查错误正文和错误库只读拒绝；实现最小修复，再跑两文件。
8. 测试文件中逐一执行§5删门变异，记录突变名、选中测试、返回/失败原因；
   通过后恢复正常模块再跑两文件与ruff。提交仅在另获明确提交授权后进行。

## 7. 运行命令与产物范围

以下是获准实施后的命令模板，本轮未运行。CWD必须为G:/project/agent-gr1。
沿用既有根pytest配置仅读入口[pytest.ini](../../../pytest.ini)，本轮原字节SHA
`15420b930ed1ef38caf7b9e42f6d5dc1623fb8504f04246f6583a7c6c3714200`。
执行前复核该SHA；不使用实验pytest.ini的pythonpath配置，以免注入实验模块。
通过CLI禁用conftest/插件/缓存，不增加第六个配置文件。

```powershell
$env:PYTEST_DISABLE_PLUGIN_AUTOLOAD='1'
$env:PYTHONDONTWRITEBYTECODE='1'
python -B -m pytest -c G:/project/agent/pytest.ini --rootdir=G:/project/agent-gr1 --confcutdir=G:/project/agent-gr1 --noconftest -o addopts= -o pythonpath= -p no:cacheprovider tests/test_q3_trusted_carriers.py tests/test_q3_trusted_storage.py -q
python -B -m ruff check --no-cache q3_trusted_registration/__init__.py q3_trusted_registration/carriers.py q3_trusted_registration/storage.py tests/test_q3_trusted_carriers.py tests/test_q3_trusted_storage.py
```

聚焦时在同一命令附`-k`选择§5函数；记录collected/selected及真实失败原因。
环境变量限测试子进程/执行会话，保存并恢复原值，不修改系统环境。若工具
缺失或命令配置不适用先报告，不自动安装/改配置/扩大文件范围。不能因根
未批准而转写现有实验目录。测试只用内存DB，无tmp_path、原消息或真实网络。
控制台输出作为交付证据，测试前后五文件外变化须对账；未授权写新报告文件。

## 8. 退出与下一裁定

完成标准：五文件内对应18个测试族的实际RED/GREEN/删门证据、精确函数与
规格映射、代码与执行输入身份、零意外文件变更、未覆盖清单均可复核。
18是计划族数，不能预写测试通过数或突变数。SK01–04/06/11及PC11/12
只取得明确子集证据；SK05、SK07–10/12–14、真实资格/通道/保持/恢复仍未完成。

待批准的执行包已具体到：上述根与完整基准、分支、五文件新增、两文件聚焦
TDD及内存SQLite/变异、只读使用钉定pytest配置、控制台交付。批准该有限包
不冻结G-R1、不授权真实主体/资源部署或登记。治理及恢复仍由用户裁定。

本轮只新增本文及README/CLOSEOUT/隔离计划指针；未创建候选根/分支/代码，
未运行DDL/pytest/ruff/突变或证据目录核验器。48实验输入及上位文档不改；
旧943/139未重跑，A未登记、V未生成、HOLD维持，M0-B未关闭，未提交推送。
