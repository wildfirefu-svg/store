# 同宿主技术补充：认证、恢复与文件范围 v0.1

2026-09-25。DRAFT / 供复审；仅设计，不冻结、不实现、不部署。

## 1. 固定依据和授权边界

本轮继续用户委托的技术设计，使用 brainstorming 的先设计后实施纪律；仅新增本包外文档，不回写既有审核意见。

- [同宿主设计 v0.1](2026-09-25-q3-single-host-design.md)：`da818b4ebe313d36463bf3db86045831512f0895dcb3fda856087a750ef43630`。
- [G-R1 规格 v0.4](2026-09-22-q3-gr1-registration-spec-draft.md)：`36a49473951d7215e20016a37eca7a1d84d0727a7a5b7a0c260e2dafe5ffa485`。

两份上位文件与 A/S 字节不变。本文不能解除来源重放、主体任命、G-R1 冻结或 G-R2/G-R3/G-R4 授权门；没有创建真实检查点、身份凭据或治理记录。未重跑 501 项核验器。

## 2. 认证 API 的事实边界

2026-09-25 只读查阅 Microsoft 官方文档：

| API | 官方支持的有限事实 | 本设计不能外推的结论 |
| --- | --- | --- |
| [GetNamedPipeServerProcessId](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-getnamedpipeserverprocessid) | 获取指定管道的服务端 PID | PID 本身不是认证；该页面对 Pipe 参数的创建方式描述也不能直接当作本方案客户端句柄实测成功，必须做客户端连接端正反例验证 |
| [OpenProcessToken](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-openprocesstoken) | 使用进程句柄打开 token；要求 PROCESS_QUERY_LIMITED_INFORMATION，token 所请求权限受 DACL 检查 | 查询身份不一定有权限；不得因失败提升到管理员或 SeDebugPrivilege |
| [ImpersonateNamedPipeClient](https://learn.microsoft.com/en-us/windows/win32/api/namedpipeapi/nf-namedpipeapi-impersonatenamedpipeclient) | 服务端模拟最后读取消息的客户端安全上下文；失败不得继续执行客户端请求 | 不证明客户端已确认服务端；不能把服务进程自己的 token 当模拟成功的替代 |
| [RevertToSelf](https://learn.microsoft.com/en-us/windows/win32/api/securitybaseapi/nf-securitybaseapi-reverttoself) | 结束模拟；失败后仍处客户端上下文，文档要求终止进程 | 不得吞掉失败并复用线程继续服务 |

仅文档核验；没有启动管道、打开其他进程 token、授予权限或运行部署测试。

## 3. 连接绑定候选算法与否决门

以下为待 G-R2/G-R3 验证的算法候选，不声称 API 组合已经提供充分认证。管理客户端同样必须验证服务端，不能只保护只读查询客户端。

### 客户端验证服务端

1. 从受保护配置读取端点、预期服务 SID、允许构建身份；不从响应或候选目录加载配置。
2. 建立一个连接并保留同一管道句柄。在消费任何业务响应前取得该连接的服务端进程身份；查询失败即拒绝，不退化为只比较路径/PID。
3. 以最小查询权限打开对应进程句柄，再打开 token 并核对实际 TokenUser 与预期 SID；保留进程句柄直到该请求完成。服务账号独占与受保护启动链是额外必要条件，不以 SID 相同覆盖任意同账号进程。
4. 检查同一连接仍有效、对端身份未变、进程未退出；响应只从该连接读取，并复验 request_id、请求摘要、repo_id、revision 等既有字段。任何断连、重启、重新连接或配置变更都丢弃本次认证结果。
5. PID 取得与进程句柄打开之间的复用、握手后退出、端点预占等竞态必须用可控屏障验证。仅“前后 PID 相同”不是充分证明；若无法证明关联的是该连接的同一进程，算法被否决，CHANNEL 保持阻断。

受保护构建/进程权限必须防止候选替换模块、注入进程或复制高权限句柄。调用成功只是必要条件；候选能操作这些对象时不能靠认证代码补救。

### 服务端验证客户端

1. 每连接先读有界认证引导数据，不执行管理命令；按该连接观察客户端安全上下文。
2. 检查模拟调用返回值，读取客户端身份并对管理/查询端点分别匹配允许主体；匿名、未知、身份不可读一律拒绝。
3. 在执行数据库操作前结束模拟并确认成功；失败则终止该服务进程，后续启动走恢复门。不得在错用的客户端上下文中继续事务。
4. 客户端模拟级别、管道 QoS、线程/异步切换规则、细粒度 ACL 及所需权限必须共同冻结；禁止无依据增加 SeImpersonatePrivilege。账号与业务 actor_id 分别核验。

追加到 GR11–14 的必要对照：合法服务/客户端成功；错误 SID 正确 JSON；假服务预占；PID 复用窗口；验后退出；重连沿用标签；token 访问拒绝；模拟失败；撤销模拟失败。负例保持其余输入合法，证明到达相应认证门；其中身份和竞态实测属于 G-R3，不由 mock 替代。

备选仍是另行设计的双向认证连接；若命名管道候选算法失败，必须报告并复审备选，不静默更换通道或引入未批准凭据。

## 4. 恢复依据的载体提案

内部启动状态仅建议 `RECOVERY_REQUIRED` 与 `SERVING`，不加入现有 QueryResponse 字段。重启默认前者；历史 absent/active/paused/revoked 不能代替启动完整性判断。

提出一个候选外核验材料格式 `RecoveryBasis`，不是用户恢复决定、不是 Event、不是 A/S/V：

- 精确键提案：`schema_version,record_type,repo_id,configuration_sha256,build_manifest_sha256,revision,event_head_sha256,database_snapshot_sha256,coverage,verification_messages`。
- schema_version=`1.0`，record_type=`q3_recovery_basis`；摘要遵循规格严格 SHA256。revision 为非 bool 的 UInt；revision=0 时 event_head_sha256=null，否则为 SHA256。
- coverage 精确键：`through_revision,unresolved_request_ids`；through_revision 必须等于 revision，后者为按字典序排列且唯一的 Text 数组。
- verification_messages 为非空 MessageRef 数组，指向受任核验方对完整性、已接受操作范围和未定请求的核验材料。字段自称完整或消息存在都不构成可信证明，归属与适用范围必须从既有受信来源验证。

普通事件哈希链、数据库摘要和该材料若都来自同一待恢复快照，无法证明没有更晚接受的操作。必须另有候选外、独立于待恢复集合的接受记录或经过受任核验的最新性依据，并覆盖最后一次可接受操作的边界；只覆盖“最后一次成功应答”不够，因为可能提交后丢响应。

恢复流程：停止新管理/查询服务 → 只读验证数据库/事件/派生状态 → 对账所有可能已接受和提交结果未知请求 → 验证 RecoveryBasis 的来源、配置与构建绑定 → 取得适用于该精确恢复身份的明确恢复决定 → 再核验被消费的同一快照字节 → 允许服务。期间不得接受并发新操作；无法覆盖或存在未解决请求时不进入 SERVING。

恢复决定引用材料摘要但不反写材料；它不修改既有角色/对象的暂停撤销状态，不补造 REGISTER，也不重批准原字段修改。重新装载后仍按原锁存和世代返回状态。

**尚未解决的实际条件**：没有独立宿主时，谁保管并如何证明候选外最新性记录完整仍待裁定；不能假设人工记忆或另一同盘文件足够。故本稿只冻结候选结构的讨论范围，不宣称 STORAGE/STATE 已关闭。即使全部材料哈希正确，只要最新性来源缺失，仍为 RECOVERY_REQUIRED。

恢复测试补到 GR10/GR24：旧快照结构完整但低于外部已接受边界；提交后丢响应；未定请求遗漏；复制数据库和材料一起回退；伪造核验身份；合法完整恢复；恢复过程中换字节；无恢复决定。删除最新性/来源/同字节门分别应使负例失败。全部只用合成材料，未执行。

## 5. G-R2 精确文件范围候选

以尚待批准的开发根 `G:/project/agent-gr1` 和基准 `8902635f5b33c37606cc0dd0ced60077af1dbbd4` 列出拟新增路径，不是已存在代码。开发根未创建；本轮用该 Git 树核查路径冲突。以下模块间接口仍须与最终通道/恢复规格联合冻结。

| 拟新增绝对路径 | 职责与测试范围 |
| --- | --- |
| G:/project/agent-gr1/scripts/q3_registry_protocol.py | 严格 schema/canonical/字段和格式拒绝；GR01/03/05/15 |
| G:/project/agent-gr1/scripts/q3_registry_state.py | 纯状态迁移、依赖世代和锁存；GR04–08、GR17–24、恢复七子项 |
| G:/project/agent-gr1/scripts/q3_registry_sources.py | 同字节来源核验和角色/任务范围投影；GR02/03/09，不归档消息 |
| G:/project/agent-gr1/scripts/q3_registry_store.py | 单写者事务、幂等、恢复门；GR08/10/23/24 |
| G:/project/agent-gr1/scripts/q3_registry_windows.py | 仅 Windows 身份/管道适配器；GR11–14，mock 与 OS 实测分开 |
| G:/project/agent-gr1/scripts/q3_registry_cli.py | 管理与 current_registration 诊断入口；未知 mode 拒绝，不含 V/生产入口 |
| G:/project/agent-gr1/tests/test_q3_registry_protocol.py | 严格解析与身份绑定测试 |
| G:/project/agent-gr1/tests/test_q3_registry_state.py | 纯内核序列及突变反例 |
| G:/project/agent-gr1/tests/test_q3_registry_sources.py | 合成主体和消息来源、TOCTOU 触发证明 |
| G:/project/agent-gr1/tests/test_q3_registry_store.py | 崩溃、竞争、幂等和恢复合成测试 |
| G:/project/agent-gr1/tests/test_q3_registry_windows.py | 适配器单测及另获授权才执行的真实隔离身份验收 |
| G:/project/agent-gr1/tests/test_q3_registry_cli.py | 入口、退出码、诊断边界与未知模式拒绝 |

调用方向提案：CLI→受保护通道→管理裁决器（来源核验、状态、存储）；protocol 为各层公共纯函数。客户端不直读数据库。既有 generate_quality_report.py、classic_artifacts.py、修订轨及 MCQ 数据均不在本阶段修改清单中，不以 imports 偷带生产写入。服务启动/安装包装、构建锁定清单和部署验收启动器的精确文件仍属于 FILES 未决项，不能据本表执行部署。

上述 12 路径只是独立登记工具的核心开发范围候选；Python、Win32 绑定方式和受保护依赖闭包尚未钉定，不能称为完整受保护构建。新增依赖或额外文件先更新范围，不在实现时临时扩张。

## 6. 收口状态

本轮把认证失败面、恢复材料和核心代码范围变成可复审的具体条目；没有把未经实测的 API 拼接声明为安全证明。CHANNEL、STATE/STORAGE、FILES 仍分别保留本稿指出的剩余条件；SOURCE/ROLE/DEPLOY 原阻断不变。

仅新增本文，既有 38 文件不应变化。数据字段批准仍为 1 条；来源真实性待 R1 重放既有裁定材料（trae 报告核验，kimi 未重放）；H_A 未登记，V 未生成，HOLD 不解除，M0-B 未关闭，无提交推送。
