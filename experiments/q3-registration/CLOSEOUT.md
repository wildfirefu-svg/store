# Q3 合成原型收尾对账（批次 35）

日期：2026-10-03。范围：源码核查、输入身份复算及实验文档整理。
这是技术交付清单，不是规格冻结、部署许可、受信登记记录或生产准入证明。
用户保留治理与恢复裁定权；本批不扩大隔离开发及合成测试授权。

## 1. 当前身份与证据时点

- 工作区 HEAD：`3226bc8bc41c0f0becff8595eb2982eccbd17c3d`，不是已裁定集成基准。
- [G-R1 v0.4](../../docs/superpowers/plans/notes/classic-distillation-m0/2026-09-17-01/2026-09-22-q3-gr1-registration-spec-draft.md)
  原始字节 SHA-256：`36a49473951d7215e20016a37eca7a1d84d0727a7a5b7a0c260e2dafe5ffa485`。
- 本轮复算 47 个 Python 文件及 pytest.ini，共 48 项代码/配置输入，与批次 34
  清单摘要相同：`c366befb04c39dc9bb6f58e8761e8ba774a3ed1e40cb448e9374cc9decc65048`。
  算法：相对本目录路径升序，逐项 `{path,length,sha256}`，整个数组 compact
  JSON（sort_keys、ensure_ascii=False、UTF-8）再 SHA-256。文档不属于该清单。
- **此前取证、本轮未重跑**：批次 34 单独完整回归 943 passed；统一入口完整
  基线 943 passed、139/139 指定突变全部完成/检出、阶段错误 0、入口 exit 0。
  详见 [实施计划批次 34](../../docs/superpowers/plans/2026-09-25-q3-isolated-development.md)
  与 [覆盖表](GR-COVERAGE.md)。输入身份一致不等于本轮重新执行通过。
- 本轮不读取真实 A/S、原始会话、生产数据正文或活跃 WIP，不重放授权来源。
  既有来源核验按“trae 报告核验（本轮未重放）”分层，不能由实验正例代替。

## 2. 已实现的合成层与边界

下列行号在本轮 AST/源码核对；函数名为后续稳定定位依据。

| 层 | 实际入口 | 能力与不能证明的范围 |
| --- | --- | --- |
| 协议/状态 | `q3_registry_protocol.py:121` parse_mutation、`:141` parse_query；`q3_registry_state.py:148` SyntheticRegistry.apply | 格式、恢复精确集合、世代/锁存/幂等/串行判定；仅 synthetic repo，决定来源仍为 oracle。 |
| 消息/核验材料 | `q3_registry_sources.py:24` read_message；`q3_registry_checks.py:35` read_check | 预选原字节、角色/ID/摘要、同字节消费与严格 True 确认；不证明平台真实性、当前核验者资格、消息决定语义或无后续撤销。 |
| 任务/角色投影 | `q3_registry_roles.py:83` read_scope、`:88` read_role；`q3_registry_role_context.py:38` scope_context、`:49` role_context | 字段/条目/用途/KI、声明 refs 与选定来源绑定；ProjectionContext 不授初始任命或登记权。 |
| S/A 机械组合 | `q3_registry_reviews.py:53` check_review；`q3_registry_membership.py:41` check_membership；`q3_registry_approval_context.py:32` check_approval_context | S 声明及证据切片、A 完整旧/新记录与目标 freeze/候选成员、来源/角色直接依赖；非语义复审或全库 freeze 静态验证。resolve/fetch_history 非受保护 Git/文件适配器。 |
| 登记/变更组合 | `q3_registry_composition.py:13` review_decision；`q3_registry_approval_composition.py:12` approval_decision；`q3_registry_state_change.py:17` state_change_decision | S/A REGISTER、四类状态变更接合成检查；assess 返回 SyntheticDecision，不实现管理员认证、真实新决定解释或完整生产资格/依赖推导。 |
| 存储/恢复 | `q3_registry_store.py:102` _load、`:135` recover_for_test、`:174` query、`:191` apply | synthetic-1 四表事务、重放、失败锁存及连接竞争；DELETE journal / synchronous=EXTRA 是实验设置，非已定生产方案。SyntheticWitness 非 RecoveryBasis。 |
| 响应/离线 CLI | `q3_registry_responses.py:18` parse_query_response、`:25` parse_mutation_response；`q3_registry_cli.py:64` main | 核验捕获响应及原请求、诊断 exit 映射；仅读 stdin，不调用数据库/登记服务，不认证对端，exit 0 不授权 V 或发布。 |

943 是合成测试数量，139 是指定突变数量，非全部错误实现或 GR 条件穷尽证明。
单进程独立 SQLite 连接竞争、子进程退出、离线 CLI 子进程须分别按实际能力记录；
不能合并外推为跨进程认证服务、真实断电或生产恢复验收。

## 3. 产品接入核查范围

只读探索代理 AST/文本检索 196 个 Python 文件，全部解析成功；主执行者另读
三个产品入口的导入及启动/动态工具加载段。本批未运行产品服务。

- 根目录仅显式取 21 个文件：api_server.py、mcp_server.py、desktop_app.py、
  auto_analyzer.py、bazi_calculator.py、bazi_features.py、bazi_report_validator.py、
  case_dense_index.py、case_index.py、case_reranker.py、chart_domain_summary.py、
  chart_to_image.py、claude_api.py、config.py、data_store.py、hybrid_retrieval.py、
  lunar_calendar.py、prompt_engine.py、rag_prompt_builder.py、report_builder.py、report_to_pdf.py。
- 对 scripts、benchmark、tools、quality、knowledge-base、experiments/q3-registration
  递归枚举 `*.py`，分别 75/30/4/5/14/47；按路径组件大小写敏感排除
  datasets、data、WIP、wip、logs、sessions、outputs、artifacts、__pycache__、.cache、.tmp。
- 检查 import/import-from 的模块前缀 `q3_registry`，以及大小写不敏感模式
  `q3_registry|q3-registration|named[_. -]?pipe|CreateNamedPipe|AF_PIPE`。
- 实验外 149 个限定文件未发现上述引用；api_server.py 导入/动态工具入口、
  mcp_server.py 的 FastMCP/知识库入口和 desktop_app.py 的 api_server.app 启动
  均未发现 Q3 接入。实验内的调用方为原型及测试。

**限定结论**：本次扫描范围内未发现 Q3 产品入口、服务端或命名管道适配器。
未检查全部前端/部署配置、非 Python 工具、外部安装环境或动态运行态，不能
声称所有环境绝对不存在。部署设计里的命名管道建议不等于其已经实现。

## 4. 尚缺的真实技术接口

| 缺口 | 当前替身或未实现处 | 应补的技术材料与验收方向 |
| --- | --- | --- |
| 治理初始化/实时资格 | scope_context/role_context 只投影；confirm 为测试注入 | 候选外 bootstrap 配置/来源、身份及 item/purpose 投影、当前角色/撤销状态同快照核验；拒绝自我任命。 |
| 真实来源与新决定语义 | 预选 fetch、confirm、state_change assess | 既有决定逐项 MessageRef/上下文重放、核验者归属、动作/对象/世代/失效集合/顺序的独立消费规格；不要求重批或信 verified 自证。 |
| 受保护对象解析 | resolve / fetch_history 回调 | Git commit/path/blob、获批原字节、根/重解析点约束与同字节快照；不能以返回期望摘要代替来源证明。 |
| 认证通道/管理查询入口 | CLI 读捕获响应，无真实传输 | 双向认证确切 API/端点/配置/身份来源、重连及长度/超时；GR12 假应答实际到达验证路径且业务消费前拒绝，独立于 GR13。 |
| 生产恢复/最新性 | recover_for_test / SyntheticWitness | 用户保留恢复裁定、候选外检查点/最新性、重启/回放/历史快照载体及提交不确定时停止恢复流程；不得同盘自造信任。 |
| 受保护构建/产品接入 | 原型在工作区，无受保护服务构建 | 明确集成基准、调用方/代码/依赖/测试及身份、完整隔离启动链验收；不给原型接真实 A 冒充完成。 |
| V/操作接受/副作用 | 无此入口，GR16 未实施 | 独立规格与授权；登记查询 effective/exit 0 不产生操作权，不启动真实写入。 |

以上同时包含**实现尚缺**与**规格/授权尚缺**，不能统称“代码已就绪、只待部署”。

## 5. 七项前置门：均未整体关闭

按规格 §12 对账；既有方向/确认保留，部分材料不冒称关闭整门。

| 门 | 可用准备材料 | 仍须关闭的材料/实效验证 |
| --- | --- | --- |
| F-R1-DEPLOY | 无独立宿主后形成同宿主设计；用户保留治理/恢复权 | 实际 repo_id、各根/父路径、管理/运行/查询/候选身份及 SID/权限、启动/外部工具桥隔离；账户/ACL/服务另获授权。 |
| F-R1-CHANNEL | 纯字节响应验证与离线原型 | 真实认证适配器/API/版本/端点/受保护配置；G-R1 定义审定与 G-R3 正牌/伪造/重连实测分开。 |
| F-R1-SOURCE | 既有字节/来源裁定及 trae 报告核验（本轮未重放）；合成关联门 | 完整既有来源投影、受任核验重放及当前资格/相反决定接入；归档另获批准，不复制会话或重批数据。 |
| F-R1-ROLE | T17-v1 范围/KI 已确认；合成 item/purpose/声明来源组合 | 实际 TaskScope/RoleGrant 投影、独立核验范围与启动依据、不可表达限制的处理；格式/关联非任命证明。 |
| F-R1-STATE | cause/锁存/精确恢复集合的设计及合成测试 | 生产载体未冻结；bootstrap、恢复检查点/历史快照、真实决定顺序/依赖推导联合收口；测试 oracle 不代恢复权。 |
| F-R1-STORAGE | SQLite 四表及受控故障/竞争证据 | 生产组件/版本/同步/备份、恢复基础及提交不确定处理；实验通过不证明 OS/介质/最新性。 |
| F-R1-FILES | 本轮 48 项原型输入身份与有限调用方核查 | 集成基准/固定 WIP 参考边界、逐文件生产调用/测试清单、受保护构建/依赖；HEAD/原型清单非自动批准。 |

定义材料可供 G-R1 复审，不代 G-R3 实效验收。实验开发单独授权有效，但不
追认为 G-R1 冻结或整个 G-R2 关闭；GR12–14/16 的独立门保留。

## 6. 后续顺序与交付边界

1. 本批完成合成层对账。后续不以持续增加同层测试代替上述真实接口。
2. 下一技术项转为**生产接入规格补齐及逐文件实施/测试清单草案**：bootstrap、
   真实来源/当前资格、恢复基础先定义承载与调用关系；通道须有可实测身份机制。
   配置缺失保留槽位，不代用户填写 SID/根/集成基准或任命自身为管理员。
3. 配置/联合规格复审裁定后才能冻结相应门；实现、系统变更、G-R3 实测、
   G-R4 真实登记分别按范围授权。这个后续顺序不构成本批执行许可。
4. 真实登记后的 V、生产消费与 M0-B 关闭仍独立裁定；不重复已有字段批准。

本轮仅新增本文、链接并追加实验文档记录。未改业务代码/测试、生产文件、
证据包/A/S/WIP；未创建账户、调 ACL、部署、登记、生成 V、提交或推送。
本清单不确认新的审核结论、来源真实性或登记有效性，不解除任何 HOLD。

## 7. 本批验证记录

本轮静态/文档核对通过：9 个本地链接、15 个显式源码行锚及 12 个含简写
定位的函数/行号对、66 个唯一测试引用、24 项 GR 主表和 7 个展开子项；
139 项突变名称唯一、替换锚各恰一处、替换后 AST 可解析、目标测试存在。
这不是再次执行139项突变。48项输入摘要与§1一致；业务代码/测试未改。
首轮核对发现 review_decision 行号为13而非12，修正后重新完整核对通过。
探索代理只读复核本文未发现范围或证据时点外推；未运行测试，也非治理签署。

## 8. 后续设计指针

批次36已提出 [生产接入边界设计 v0.1](../../docs/superpowers/specs/2026-10-03-q3-production-admission-design.md)：
bootstrap、真实来源/当前资格、历史验真及恢复基础的概念接口、文件候选和未来
验收。仅设计草案；精确载体schema/真实通道/配置仍待联合收口，七门未关闭。
本清单的批次35证据时点不因此升级为新测试或真实授权核验结果。

批次37新增 [联合载体 schema 草案 v0.1](../../docs/superpowers/specs/2026-10-03-q3-joint-carrier-schema-design.md)：
启动/来源/历史/恢复11种配套格式，恢复核验任命独立于T17业务RoleGrant；
事件外关联不改Event/SourceCheck，最新性pending不冒称外部保持协议已完成。
JC01–12为未来测试要求，未实现/执行；下一有限项是最新性保持/提交确认协议
设计。七门仍未关闭；本清单原证据时点不变，不升级历史测试或治理裁定。

批次38新增 [最新性保持与提交确认协议草案 v0.1](../../docs/superpowers/specs/2026-10-03-q3-latestness-commit-protocol-design.md)：
写前pending→DB提交→独立保持确认→诊断返回；SourceCheck/历史原字节建议
与接受对同事务BLOB持久化，消息归档仍另授权。明确缺DB行不证明未提交、
旧连接fencing必须在实际提交入口执行；保持独立性与存储剖面仍未具备。
PC01–16为未来要求，未实现/执行。下一有限项为生产存储布局/保持者操作
载体精确规格草案；七门及本清单原证据时点不变，不登记、不生成V。

批次39新增 [生产存储布局与保持者操作载体草案 v0.1](../../docs/superpowers/specs/2026-10-03-q3-storage-keeper-schema-design.md)：
七表生产布局、20载荷域、必要闭包/缓存双向复算；六类操作载体独立于
业务字段，prepare消费内存候选、不提前落库。库内驻留消息读取与备份边界
进入未来归档裁定，未授权。SK01–14为未来要求，不执行DDL/测试/部署。
下一有限项转冻结候选对账，资源/fencing/来源/通道门仍开放，不用格式自证。

批次40新增 [冻结候选对账 v0.1](../../docs/superpowers/specs/2026-10-03-q3-freeze-candidate-reconciliation.md)：
按六份固定设计逐门列已具备定义、缺参数/机制/裁定和实效要求；补Reply逐
动作可空性表，五文件最小合成包为待许可提案，不以其关闭完整FILES门。
十项退出清单尚未达到；不继续自动新增载体，不改本清单原证据时点或旧
943/139记录。未冻结、实施、部署、归档、登记或生成V，HOLD/M0-B边界不变。

批次41新增 [五文件合成包TDD计划 v0.1](../../docs/superpowers/plans/2026-10-03-q3-minimal-synthetic-tdd.md)：
17种载体纯解析、内存七表与指定字段片段分层；18测试族逐列RED/GREEN与
删除门要求。逐revision闭包/全库并集及A/S完整来源链保持未覆盖；抽象DFS
测试不伪装成真实SHA循环。五文件/根/基准为具体待许可包，未开始实施。
本清单原证据时点与七门、真实登记、HOLD/M0-B边界不变。
