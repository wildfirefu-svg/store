# Q3 受信登记技术设计收口候选 v0.1

日期：2026-09-25。状态：待复审、待治理实参；不是规格冻结，不是系统变更授权。

## 1. 本轮交付与版本关系

用户要求“请自主完成”。本轮自主完成技术选型与交付范围收敛，只新增本文，不实施代码、部署或真实登记。按 brainstorming 先设计后实现；不因反复委托消除原有独立授权门。

固定依据：

| 文件 | 本轮复算 SHA-256 |
| --- | --- |
| [G-R1 规格 v0.4](2026-09-22-q3-gr1-registration-spec-draft.md) | `36a49473951d7215e20016a37eca7a1d84d0727a7a5b7a0c260e2dafe5ffa485` |
| [同宿主设计](2026-09-25-q3-single-host-design.md) | `da818b4ebe313d36463bf3db86045831512f0895dcb3fda856087a750ef43630` |
| [认证/恢复/范围补充](2026-09-25-q3-channel-recovery-scope-addendum.md) | `16247fa0a129ee64a4e9afd78c6541e961d5310737ee872e07eec8408e42c301` |

**显式设计变更提案**：将前稿优先研究的“命名管道 + PID/token 关联”换成本机回环双向 TLS 候选。不是旧方案实现成功或失败的结论，也不是静默切换已部署通道；原文保留历史身份，须复审采纳后才合入冻结规格。上位实施方案允许另行设计密钥体系，本稿提出其生命周期要求，但尚未批准发放证书或保存私钥。A/S/V 不增加签名字段。

本轮仅导入标准库读取运行版本：Python 3.14.6、OpenSSL 3.5.7、SQLite 3.50.4；MemoryBIO、wrap_bio 和 TLS 1.3 能力标志存在。没有建立连接、生成证书、创建数据库或验证握手。在线 Python 3.14 文档当前标为 3.14.7，不混同为本机 3.14.6 的运行证据。

## 2. 明确的技术选择

| 项目 | 本稿候选选择 | 取舍 |
| --- | --- | --- |
| 宿主 | 现有 Windows，同宿主受限身份改造 | 无独立宿主；真实候选运行链不得保留管理员旁路 |
| 通道 | 127.0.0.1 回环 TCP + 双向 TLS 1.3 | 以持有受保护私钥证明通道身份，不把端口/PID 当身份；增加证书治理成本 |
| 身份映射 | 证书 DER 摘要→固定认证主体→受控 OS 身份绑定 | 认证主体不等同业务 actor_id；证书证明密钥持有，不自证进程或构建身份，后者由部署隔离验收保证 |
| 存储 | Python sqlite3，单写者，一个数据库事务；DELETE journal、synchronous=EXTRA | 不自造双文件提交协议；仍须故障测试，不用设置名证明持久性 |
| 恢复 | 默认 RECOVERY_REQUIRED，无自动恢复 | 没有独立最新性依据时宁可不可用，不允许重新初始化绕过历史 |
| 业务 | 仅管理登记和 current_registration 诊断 | allowed_operations 恒空；不含 V 或生产数据入口 |

## 3. 通道规格候选

### 3.1 端点与帧

- 管理端建议 `127.0.0.1:47631`，查询端建议 `127.0.0.1:47632`；端口未经占用核查，部署前预检，冲突时停下，不随机换端口。禁止绑定 0.0.0.0 或自动扩大到外网/IPv6。
- 仅 TLS 1.3，双方强制证书验证。客户端启用 hostname 验证，固定 server_hostname=`q3-authority.local`，证书必须含对应 SAN；禁用 CN 回退，不以 localhost 或端口名代替身份。
- 只加载专用信任根，不加载系统公共 CA；握手完成后，取得对端 DER 证书原始字节 SHA-256，与受保护配置中当前角色允许值精确匹配，再解析业务负载。无证书、错误根、过期、名称不符、已移除指纹或未知主体一律拒绝。
- 同一次完整 TLS 握手对应一个请求。四字节大端长度前缀＋canonical UTF-8 JSON，业务体最大 1 MiB；握手前传输总预算建议 256 KiB，超过或格式不完整即断开。5 秒整体交互预算，以 monotonic 截止点约束握手/读/写/完成时刻，不每步重置。
- 不使用会话恢复、早期数据、连接池或 TLS key logging；服务端不发会话票据，客户端不复用会话对象。不得把环境变量 SSLKEYLOGFILE 或候选 CA 路径带入受保护运行环境。
- 同一加密连接内核验 request_id、repo_id、请求摘要、revision；不接受文件响应或其他连接转来的响应。失败映射上位 AUTHORITY_UNAVAILABLE，绝不明文回退。

依据：[Python ssl 官方文档](https://docs.python.org/3.14/library/ssl.html) 提供 PROTOCOL_TLS_CLIENT、CERT_REQUIRED、hostname 验证和对端证书接口；服务端须显式要求客户端证书。上述帧、指纹与预算是本设计要求，不是文档声称已替本系统实现的功能。

### 3.2 凭据生命周期与权限

1. 发放由获任命的治理管理员在不运行候选代理的维护环境完成；服务、管理、查询各用不同私钥和证书，不共用。CA 私钥不进入服务根或候选环境；保存位置和管理员尚未裁定，不生成材料。
2. 服务私钥仅服务身份及受信维护主体可读，管理私钥仅维护主体可读，查询私钥仅受保护查询身份及维护主体可读。候选可写开发目录不含任何真实私钥。
3. 指纹配置、信任根、程序和启动链皆受保护。候选能读取管理/服务私钥、修改查询者配置或在对应受信账号下执行任意代码即部署失败；“TLS 握手成功”不抵消此失败。
4. 吊销采用维护方明确撤下精确指纹的配置变更，不假设默认启用 CRL/OCSP。配置变更先停止接受新请求、排空或中止尚未接受的请求；已正式接受的事务保持既有先后记录。更新配置后销毁旧上下文，重启进入恢复门，再验证配置生效；不得留旧连接继续使用撤下身份。
5. 轮换是单独明确决定：新旧证书指纹、主体、允许端点和切换条件都必须列明；默认不重叠放行。新证书生效不复活已撤销业务角色或 A/S 世代。
6. 证书有效期不是业务授权 TTL；证书失效只导致连接失败。时钟可信度不能确认时不跳过期限验证；保持不可用。真实发放模板、有效期实值、CA/密钥保管主体是部署配置硬前置，不在实现时自填。

TLS 中转者即便透明转发，也不得获得解密/修改业务的能力；但可用性攻击仍在残余风险内。权限模型不声称抵御受信管理员或整个宿主失陷。

### 3.3 认证验收要求

GR11–14 增补：正牌双向握手；缺客户端证书；同 CA 错指纹；查询证书连管理端；错误 SAN；过期证书；正确 JSON 的假服务；证书轮换后旧指纹；配置更新与在途请求；截断帧、超长帧、预算耗尽及完成时刻越界。删除证书、指纹、端点角色、请求绑定或最终预算门分别须被检出。

真实 GR12 中，恶意 TLS 端点须实际接收连接并进入验证路径；只有端口冲突/连接失败不算认证证明。必须同时有正牌成功对照。GR13 独立检验私钥/父目录/构建/配置/提升入口，不能拿网络测试替代。全部尚未执行。

## 4. 存储与恢复的确定行为

### 4.1 数据布局与事务

建议数据库内部四张逻辑表：meta（schema、repo、当前 revision）、events（revision 主键、canonical 事件及摘要）、current（对象/世代状态与依赖锁存派生缓存）、requests（request_id 唯一、请求摘要及首次事件身份）。SQL 精确列与约束由获准实现按已冻结类型定义；不得新增业务许可字段。

写事务使用显式事务边界；在同一事务内读取 expected_revision、核验幂等、计算迁移、写 events/current/requests/meta，提交后才可能返回成功。相同请求身份的历史成功仍附当前状态，不重新执行。查询只读一致快照，不给客户端数据库路径。

运行时必须回读 journal_mode=DELETE、synchronous=EXTRA，设置不符即拒绝启动。EXTRA 在 DELETE 模式增加目录同步，其持久性仍依赖操作系统与存储行为；不是防回滚机制。[SQLite PRAGMA 官方说明](https://www.sqlite.org/pragma.html#pragma_synchronous)

### 4.2 最新性不足时不能恢复

沿用前稿 RecoveryBasis 字段，不新增可以“强制通过”的布尔值。核验责任：核对整个事件前缀、current 重放一致性、所有可能已接受请求（含提交后丢响应）、配置/构建和消息来源；任何未定请求均阻断。

恢复判据必须同时成立：快照身份正确、事件无缺失、来源有效、存在独立于该待恢复集合的最新性依据、明确恢复决定适用于该材料、期间无并发接受、最后消费同一已核验快照。任何一项缺失均 RECOVERY_REQUIRED，不能用“管理员认为可以”替代最新性事实。

本机同一整盘备份中的数据库、检查点和核验材料一起回滚时，哈希一致仍不能证明最新。当前未指定可满足这一条件的外部/独立保管材料，因此**真实恢复可用性仍阻断**。这是必要资源条件，不由自动生成 JSON 解决。首次初始化也必须有独立启动批准及空状态证据，禁止把恢复失败当首次初始化。

无外部最新性依据时，允许的工具行为只有离线诊断、给出差异和拒绝；不接受管理事务，不返回有效登记业务响应。启动恢复门与 A/S 的 active/paused/revoked 是不同层，不能为技术故障伪造撤销事件。

## 5. 完整交付范围候选与执行顺序

基准候选仍为 `8902635f5b33c37606cc0dd0ced60077af1dbbd4`，开发根建议 `G:/project/agent-gr1`，分支建议 `codex/q3-trust-registration`；均未创建或核准为最终集成配置。当前 main 不切换、不合并，活跃 WIP 不搬运。

前稿的 q3_registry_windows.py/test_q3_registry_windows.py 是未实施提案，本稿改为 transport 命名并列全新增范围，避免实施时临时扩目录：

| 拟新增绝对路径 | 职责 |
| --- | --- |
| G:/project/agent-gr1/scripts/q3_registry_protocol.py | 严格格式与哈希域 |
| G:/project/agent-gr1/scripts/q3_registry_state.py | 纯迁移、依赖和锁存 |
| G:/project/agent-gr1/scripts/q3_registry_sources.py | 同字节来源、任务/角色投影，不归档 |
| G:/project/agent-gr1/scripts/q3_registry_store.py | 单写事务、幂等和恢复门 |
| G:/project/agent-gr1/scripts/q3_registry_transport.py | 本机双向 TLS、帧、证书角色和预算 |
| G:/project/agent-gr1/scripts/q3_registry_cli.py | current_registration 和管理客户端，无 V/生产模式 |
| G:/project/agent-gr1/scripts/q3_registry_server.py | 前台受保护服务器入口、关闭与恢复门；不自行安装系统服务 |
| G:/project/agent-gr1/scripts/q3_registry_build.py | 构建清单生成/核验，只对显式获准输出根写入 |
| G:/project/agent-gr1/scripts/q3_registry_deployment_audit.py | 合成身份隔离验收，默认只预检，写探针须显式测试根和授权 |
| G:/project/agent-gr1/tests/test_q3_registry_protocol.py | 格式/哈希域矩阵 |
| G:/project/agent-gr1/tests/test_q3_registry_state.py | 状态、精确集合、竞争和突变 |
| G:/project/agent-gr1/tests/test_q3_registry_sources.py | 合成来源、角色与 TOCTOU |
| G:/project/agent-gr1/tests/test_q3_registry_store.py | 崩溃/幂等/回滚/恢复 |
| G:/project/agent-gr1/tests/test_q3_registry_transport.py | 合成证书握手、帧、角色与负例 |
| G:/project/agent-gr1/tests/test_q3_registry_cli.py | 退出码、拒绝未知模式 |
| G:/project/agent-gr1/tests/test_q3_registry_server.py | 启停、配置切换与恢复门 |
| G:/project/agent-gr1/tests/test_q3_registry_build.py | 运行库/代码清单与换字节拒绝 |
| G:/project/agent-gr1/tests/test_q3_registry_deployment_audit.py | 测试根约束、越界路径拒绝、独立 OS 实测入口 |
| G:/project/agent-gr1/docs/superpowers/plans/q3-registry-deployment-runbook.md | 受限身份、证书、前台启动及恢复步骤；不嵌密码 |

不增加常驻系统服务安装器：第一阶段采用受保护、受限身份下的前台服务进程；会话结束即停止，不能后台自动重启绕过恢复。若以后需要 Windows Service，新增范围必须单独设计，不暗含于 server.py。

部署构建使用独立受保护 Python 运行时和上述模块，不从工作区 import。构建清单包括解释器、标准库、扩展模块、OpenSSL/SQLite DLL、项目模块的相对路径/字节长度/SHA256及入口清单；精确实际依赖闭包须从最终安装包枚举并复审，不能仅列版本号。运行使用隔离导入配置，禁用用户 site 与候选环境变量影响，不扫描全用户环境或读取密钥。

G-R2 顺序：协议→状态→来源→存储→传输→入口→构建/验收工具，逐步 RED→GREEN、故障注入与突变。测试只用合成身份、证书及临时测试根；不登记真实 A。G-R3 才进行受限 Windows 身份与真实 ACL 验收。GR16 合成副作用仍独立授权。证书测试 fixture 的生成工具和固定模板须在 G-R2 计划中明确，若引入新依赖先复审，不调用不明安装程序。

## 6. 已自主完成与不可代决的事项

本轮完成：统一技术候选、显式通道变更与生命周期、存储参数、恢复拒绝条件、19 项新增范围及实施顺序。不把“写完文档”计为 G-R1 或部署完成。

仍须集中关闭的实际项：

1. 用户指定治理管理员与恢复批准主体，并绑定实际 OS/认证身份；Codex 不能以自身替代。
2. 确认受限代理迁移、目录/基准及新证书体系的配置选择；这仍不等于执行账户/ACL/发证操作。
3. 给出独立最新性依据的保管与获取方式；没有则真实恢复一直不可用，不以风险接受句代替事实。
4. R1 重放既有完整来源清单并核验 TaskScope/RoleGrant 实际投影；已有数据批准、H_S/H_A 认可不重批。未生成或归档这些记录。
5. 复审本稿的显式变更后才可讨论 G-R1 冻结；G-R2/G-R3/G-R4 仍各自明示授权，测试运行身份和输出范围不得隐含扩张。

数据字段批准 1 条，H_A 候选外已确认但未登记；A/S、候选及原包不变。V 未生成，HOLD 不解除，M0-B 不关闭；无提交或推送。
