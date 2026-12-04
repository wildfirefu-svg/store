# ADJ-20261120-004 — W-18 v2 送审未通过；不批准部署、编译或探针执行

日期：2026-11-20（Asia/Shanghai）。对象：ADJ-20261120-003 §3、[C 启动链](../superpowers/specs/2026-11-20-w18-c-launch-chain.md)、[v2 送审清单](../superpowers/specs/2026-11-20-w18-probe-request/MANIFEST.txt)。裁定方：Codex。

## 三项裁定

1. **不定稿，保留部分静态修复。** provision v2 已不再要求创建子目录后的父目录为空；probe v2 已移除改名/删除自身，且不再把所有异常都算拒绝。C 仍是选定方向，仅限设计：独立标准账号、实际 Low 令牌、不降低系统加载策略。v2 正文及申报材料仍有下列阻断。
2. **不批准机主执行现稿 provision**，也不批准建账号、目录、任务、放置 marker、编译或改 ACL。送审摘要称失败会自动回滚，与脚本第 31–34 行及实际控制流不符；脚本失败保留目录，不会自动回滚。保留现场才是批准口径，**不得为匹配摘要加自动回滚**。
3. **不批准本次探针或 W。** 预期身份仅为未来获批的独立 `w18runner` 非管理员 Low 令牌；不是当前提权 Harness。下一稿须由不修改执行策略的实际加载进程给出身份/令牌证据，并规定外层原始双流、受控日志落点和唯一调用；本裁定不批准创建日志文件或目录。日志不得写入启动器区或覆盖既有证据。只有裁定过的部署完成并读回后，才可申请一次无业务探针；W 再单列。

## 已核实的阻断

**C 启动链**

- [第 114 行](G:/project/agent/docs/superpowers/specs/2026-11-20-w18-c-launch-chain.md:114) 的实码加入 `-ExecutionPolicy Bypass`。这是变更该子进程的有效执行策略，即使没写注册表也违反 004 与后续设计；不得作为备选。下一稿只用经受理的实际路径、正常 `-File` 和现行策略。
- [第 78 行](G:/project/agent/docs/superpowers/specs/2026-11-20-w18-c-launch-chain.md:78) 把 `args[0]` 当脚本，[第 139 行](G:/project/agent/docs/superpowers/specs/2026-11-20-w18-c-launch-chain.md:139) 给的首参却是 `--`，现稿没有解析该分隔符。按所列任务命令，即使任务已启动程序，也会在脚本位置/扩展名门拒绝，不会进入降权和 PowerShell。
- 目录前缀和扩展名不是具体脚本 pin；程序未把运行 SID、非管理员/非提权状态钉为前置门，[第 111 行](G:/project/agent/docs/superpowers/specs/2026-11-20-w18-c-launch-chain.md:111) 是写死的日志，不是降级后令牌读回。下稿提交固定源/唯一绝对 argv 与工作目录、可执行代码身份、令牌前后验证和失败关闭、编译写面及带返回码的捕获方案。任务 XML 只能证明配置，不能证明实际进程身份；不能让运行方指定任意脚本或额外参数。

**部署与正控**

- [provision 第 185–195 行](G:/project/agent/docs/superpowers/specs/2026-11-20-w18-probe-request/provision-20261120-v2.ps1:185) 给正控目录配置 DACL Modify，却没有配置或读回 Low 完整性标签。在未加 Low 标记、默认 Medium 且常规 No Write Up 的目录里，真正 Low 令牌不能靠 Modify DACL 写入；正控会把隔离正常误判为失败。应另列受限可写的专用哨兵位置、完整性和 ACL，不能让启动器、marker 或其保护父链获得 Low 可写权限。[微软：Windows 强制完整性控制](https://learn.microsoft.com/en-us/windows/win32/secauthz/mandatory-integrity-control)
- [第 115 行起](G:/project/agent/docs/superpowers/specs/2026-11-20-w18-probe-request/provision-20261120-v2.ps1:115) 仅数 Allow 项，并用包含式掩码核验，未核完整 ACE 集及唯一 SID/继承标志/精确权限，不能登记为严格三条。marker 未用排他创建且报告不从原文件读回；第 56 行 `Add-Type` 仍在身份/路径门之前；第 251–258 行仍先报 OK，再允许通过 `EvidencePath` 新建任意目录并覆盖文件。下稿明确排他落盘、真实读回、先做门再触发编译，删除任意路径写面或改为单一受控排他输出，最终 OK 在全过之后。

**探针与交付一致性**

- [probe 第 33–55 行](G:/project/agent/docs/superpowers/specs/2026-11-20-w18-probe-request/load-probe-20261120-v2.ps1:33) 只打印身份/哈希/令牌文本，不阻断不符；第 111–148 行出现意外允许或歧义后仍继续做写操作，并自动清理部分产物。下稿须先硬核身份、Low、哈希、目标类型，再做权限试验；首个意外允许、其他错误或正控失败即停止并留证。正控也不自动删除产物。不得退回自改自删 v1。控制对象、允许写面和退出语义一一对应，不能将异常类型概括成完整隔离证明。
- README 现存 §四、§五仍指向 v1 2,259 B 探针/旧建目录稿与两套调用，不能用作机主操作手册。下一稿只保留一套实际执行合同，统一与 MANIFEST、C 的正文及控制数相符。
- 本轮送审文件身份匹配用户所列字节数和摘要。用已钉 Windows PowerShell **5.1.19041.7181** 的 `Parser.ParseFile` 独立只读解析，provision **1601 tokens / 0 errors**，probe **1199 / 0**；未复现 MANIFEST 的 1538、1120，暂不归因于任何具体机制。没有编译、运行或自测候选。§507 暂存仍 16,326 B / `BD17FAAD…`，`C:/ProgramData/XuanJiZi` 与两新 W 根均不存在，原回执未修改。

## 唯一下一步

仅准提交一份收敛后的送审修订：**无 Bypass 的 C 固定启动合同 + 可核的安全部署 + 与 Low 约束一致且首败停的无业务探针**，统一实际操作清单、精确正文身份及证据/日志写面。此授权仅为纸面准备/只读检查，不允许编译、自测、清理、实际建账号/任务/目录、改权限或策略、部署、探针、W、Git、真实数据或生产；不恢复 goal。未经下一裁定不要重复轮询，不要尝试旧版或另换入口。四书与 D1–D7 未验收。
