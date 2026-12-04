# 同宿主受信登记设计与处理顺序 v0.1

2026-09-25；设计提案，不是 G-R1 冻结或部署许可。

## 1. 范围、依据和结论

用户明确没有独立宿主，随后委托“你开始接手，完成设计和处理”。本轮完成同宿主具体设计及只读核查，不将委托扩大为创建账户、修改权限、登记或代码实施授权。沿用 brainstorming 的先设计后实现纪律；本文件位于已有包外证据目录。

- [规格 v0.4](2026-09-22-q3-gr1-registration-spec-draft.md)：`36a49473951d7215e20016a37eca7a1d84d0727a7a5b7a0c260e2dafe5ffa485`。
- [配置裁定包 v0.1](2026-09-23-q3-gr1-configuration-decision-pack.md)：`747e1bf13a7987f0da4c62a77d56b34573fdb647afbcaac8ed4149b3b0621212`。

只收敛同宿主路线；旧裁定包保留历史字节，不回写其曾建议独立宿主的记录。同账户换目录路线不采用。身份改造无法成立时停止真实登记，不降低标准。

必须先分离候选执行环境与治理环境，再谈控制服务。保护对象包括控制程序、解释器及依赖、启动配置、受信配置、存储、查询者和消息核验入口；不只是数据库文件。威胁模型不声称抵抗受信系统管理员或宿主完全失陷，但不能把仍在管理员身份下执行候选指令的代理改名为“受信管理员”规避模型。

## 2. 本轮只读事实

| 项目 | 结果和范围 |
| --- | --- |
| Codex 命令 token | whoami /user 为 WIN-EEP6N48S43B\\CodexSandboxOffline，SID S-1-5-21-3332233635-447149748-3300521886-1001；打印组含 Users、CodexSandboxUsers、Medium Mandatory Level，不含 Administrators。仅证明本次命令 token |
| 本地 Administrators | Get-LocalGroupMember 按 S-1-5-32-544 查询，返回 WIN-EEP6N48S43B\\Administrator，SID 尾号 500。确认该本地账户组隶属；未读取 kimi 进程 token，其使用该账户仍为 reviewer 自报 |
| 本地账户 | 查询返回 Administrator、CodexSandboxOffline、CodexSandboxOnline 以及三个禁用系统账户；未见下文建议的新账户名，不创建 |
| 仓库 | HEAD/main 为 3226bc8bc41c0f0becff8595eb2982eccbd17c3d；本地 origin/main 为 8902635f5b33c37606cc0dd0ced60077af1dbbd4；main...origin/main 左右计数 86/133；4d61ec218ae0c83019f2458d6f71871e4b5f5d98 是该本地跟踪提交的祖先（exit 0） |
| 基准候选文件 | 上述 8902635f 提交内 generate_quality_report.py、classic_artifacts.py、test_revision_rail.py 三个路径存在；存在不等于实现适用性完整审计 |
| 运行库 | 当前 Python 3.14.6、SQLite 3.50.4；仅当前核查环境，不是受保护部署构建身份 |
| 建议根目录 | C:/ProgramData/XuanJiZiTrust、C:/Program Files/XuanJiZiTrust、G:/project/agent-gr1 均不存在；父目录 ProgramData owner=SYSTEM、Program Files owner=TrustedInstaller，AreAccessRulesProtected=true。未据此推导子目录有效权限 |

本轮未 fetch、未查询远端、未创建 worktree、未读取活跃 WIP、未读取密码或归档会话。以上 Git 信息是本地已有对象，不是最新远端声明。trae 实际 OS 身份仍待核。

## 3. 身份与迁移方案

以下名称是建议的新配置值，不是已存在账户或任命；SID 必须在获批创建后实测绑定，禁止临时用当前 SID 顶替。

| 用途 | 建议身份 | 权限边界 |
| --- | --- | --- |
| 人工维护 | 用户指定的治理管理员，以单独维护会话操作 | 不运行候选代理，不向其暴露管理员凭据；恢复批准主体仍需明确任命，不由 Codex 自任 |
| 控制服务 | 本地非管理员 XJZTrustSvc | 仅服务登录及控制存储所需权限；不授通用管理员权限，服务程序及配置只读 |
| 受保护查询 | 本地非管理员 XJZTrustQuery | 只执行受保护查询程序，读固定身份配置，连接查询端点；不能写控制存储或服务程序 |
| 候选执行 | 本地非管理员 XJZCandidate | 运行候选处理的代理及子进程；可写获批工作区，不可写受保护根/启动项/配置，不得调用持有管理员权限的旁路工具 |

可以先设计一个候选身份，但业务 actor_id 不因此合并：kimi、trae、chatgpt 的业务任命仍按来源链分开核验，OS 登录名不能证明是谁出具意见。Codex 自带沙箱账户不擅自改造或复用为服务账户。

迁移验收覆盖完整启动链和外部工具桥，而非只检查子 shell 的 whoami。新受限会话必须验证组、有效权限、UAC/提升入口、可接触凭据、父进程和工具服务边界。旧管理员代理若仍能接收候选任务或修改受保护查询侧，本路线不能投入真实使用。不得在未获准前停掉当前会话或迁移用户配置。

## 4. 目录、ACL 与构建提案

| 绝对路径提案 | 用途 | 建议授权 |
| --- | --- | --- |
| C:/Program Files/XuanJiZiTrust | 经审核的服务/查询程序、解释器和依赖 | 治理管理员安装；服务/查询身份读取执行，候选无写权限 |
| C:/ProgramData/XuanJiZiTrust/config | 固定 SID、端点、repo_id、构建清单 | 治理管理员修改；服务/查询读取；候选无写权限 |
| C:/ProgramData/XuanJiZiTrust/control | 事务数据库及恢复工作区 | 服务身份必要读写；查询/候选不能直接读写数据库，管理员按维护边界操作 |
| C:/ProgramData/XuanJiZiTrust/evidence | 获准导入的固定 A/S 等证据 | 受控导入后服务只读；不是允许复制原消息日志，消息归档仍单独授权 |
| C:/ProgramData/XuanJiZiTrust/diagnostics | 脱敏诊断 | 服务写、受任维护方读；不输出消息正文、密钥或凭据；诊断不是信任锚 |
| G:/project/agent-gr1 | 隔离开发工作区 | 候选可开发，绝不作为控制服务直接运行位置 |

各目录需逐层核查父目录、继承、owner、删除/改名/重解析点与程序加载路径；不能只看文件的 Write 位。不用对 Everyone 一刀切 Deny 充当完整策略；最终 SID 级 ACL 需连同正向可用性与 GR13 负向测试复审。现有证据目录保持候选材料区。

建议集成起点为已存在的 8902635f5b33c37606cc0dd0ced60077af1dbbd4，因为它包含已提交修订轨祖先且与当前证据 PIN 一致；这只是候选，不是“最新 main”或已批准基准。先核准完整 OID，再允许建立 codex/q3-trust-registration 分支和隔离工作区；不合并当前分叉 main，不搬运活跃 WIP。已保全 WIP 仅作参考，采纳代码须单独列 diff 和测试。

## 5. 通道设计选择与尚待验证处

推荐本机命名管道适配器，而非共享 JSON 文件；双向认证的本机服务连接为备选，若采用则需另冻凭据生命周期，不静默切换。

拟定两个独立端点：管理与只读查询；管理端仅受任管理身份，查询端仅受保护查询身份。端点名带固定 repo_id（建议逻辑值 xuanjizi-q3-registration-v1，待裁定），测试另用 test 命名空间。严格长度上限建议 1 MiB、单次交互超时 5 秒、每连接一请求；这是待压力/故障测试的参数，不是权限 TTL。

必须显式管道安全描述符，不依赖默认 ACL；Microsoft 文档说明默认描述符还允许 Everyone/anonymous 读取，且 FILE_GENERIC_WRITE 可包含创建管道实例权限，应按细粒度权限处理。[Named Pipe Security and Access Rights](https://learn.microsoft.com/en-us/windows/win32/ipc/named-pipe-security-and-access-rights)

服务端身份核验和客户端身份核验分别设计。ImpersonateNamedPipeClient 提供服务端观察客户端安全上下文的机制，不是客户端验证服务端的证明。[Microsoft API 文档](https://learn.microsoft.com/en-us/windows/win32/api/namedpipeapi/nf-namedpipeapi-impersonatenamedpipeclient)

本稿不把管道名、ACL、PID 或服务自报身份当充分认证。客户端必须绑定当前连接的 OS 对端与受保护配置；确切 API 组合、句柄生命周期、PID 复用/服务重启竞态、查询身份的最小 token 读取权限尚需独立适配器设计及实测，故 CHANNEL 仍阻断。不能为完成设计而虚构该机制已验证。所有不可证路径返回 AUTHORITY_UNAVAILABLE，绝不读取普通文件作后备许可。

## 6. 存储与恢复收敛方案

建议 Python 标准库 sqlite3 单写者、一个数据库事务同时更新事件/current/幂等结果，采用 rollback journal 路线；具体同步设置、VFS、部署 Python/SQLite 版本和权限仍须冻结与故障注入。官方原子提交说明讨论了磁盘同步和硬件假设，不保证我们拟议部署已经具备该性质。[SQLite Atomic Commit](https://www.sqlite.org/atomiccommit.html)

新增管理操作以事务内 expected_revision 与 request_id 校验串行化；查询取一致事务快照，不直接开放数据库读取。成功响应只能在提交确定后发出；提交不明停止恢复，不盲重发。

恢复规则选择保守路径：启动时默认不提供有效登记查询，先验证来源、完整事件和可信最新性依据；只有通过恢复闸门才进入服务态。没有候选外最新性依据时保持 RECOVERY_REQUIRED，不从待恢复磁盘的尾部哈希自行制造检查点。检查点具体 schema、谁确认、与最新已接受 revision 的关系仍属 STATE/STORAGE 冻结前工作，不宣称同盘另一文件能防回滚。真实恢复记录不得在本轮生成。

## 7. 有界实施与测试安排（尚未实施）

1. 配置冻结阶段：确认实际治理/恢复主体，接受或修改上述名称/目录/完整基准；补 CHANNEL 适配器和恢复载体、来源 MessageRef/角色投影、精确新增文件清单。上位状态协议不重设计。
2. G-R2：获单独授权后，在隔离开发区只实现严格协议、状态内核、来源适配、事务存储及合成测试。真实 A 不充当测试登记正例，不接生产数据；运行 GR01–11、GR15、GR17–24 和既有七个恢复子项。GR16 合成副作用仍需明确范围。
3. G-R3：另获系统变更授权后才创建身份和根、安装受保护构建；逐个运行 GR12/13/14 正反例。必须证明伪造应答到达同一认证路径而被拒绝；仅连接失败不算完成。每次迁移保留可恢复的原配置，不删除旧配置，不自动回退到不安全环境。
4. G-R4：部署验收通过且另获授权后才重放既有来源裁定并真实登记；不要求用户重复数据批准。H_A 候选外确认不因目录创建即登记生效。

验收退出条件：若候选仍能提升、替换服务/查询程序、写控制父目录、冒充端点或读取管理凭据，停止并保留阻断；若来源缺失则 unavailable；若恢复最新性不明则 RECOVERY_REQUIRED。失败不关闭 M0-B，不生成 V，不提交推送。

## 8. 本次完成与剩余硬门

完成的是同宿主路线、身份职责、候选目录、基准 OID 建议、通道/存储路线和分阶段验收设计。没有把它称为完整可冻结的 G-R1：实际主体/SID、客户端对服务端认证的精确实现、恢复载体、全量来源投影及精确代码清单仍需收口。

下一次所需用户裁定集中在系统变更边界：是否接受受限代理迁移以及治理/恢复主体任命。其余技术细化由 Codex 继续准备；即使本稿通过，也不自动放行账户创建、ACL 修改、服务部署、G-R2/G-R4 或任何生产消费。

本轮仅新增本文。既有 A/S、候选、37 个证据目录文件不应变化；同目录前后哈希对账作为交付验证。未运行 501 项核验器或部署测试，不引用历史 PASS 充当本轮运行结果。
