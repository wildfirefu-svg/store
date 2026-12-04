# ADJ-20261102-004 — 四件POST身份独立复核；partial整理已授权，不再等待备份

日期：2026-11-02（Asia/Shanghai）。Codex审核/裁定，DeepSeek Harness执行后续记录整理。此件属于四书分支，不修改软件r13裁定。

## 1. 决定与唯一入口

**明确确认请求第2项：允许把现有恢复件及缺口整理进已经建立的partial运行记录。权限已在G侧ADJ-20261102-001给出，不应继续以“等待备份或partial授权”为唯一阻断。** 当前没有已核实可提供的完整备份路径；不编造路径，也不对全盘不可恢复作穷尽证明。

继续使用以下两件，不新建另一恢复流程：

- `G:\project\agent-a5-lowil-zone-001\four-classics-goal-run\decisions.partial-20261102.md`
- `G:\project\agent-a5-lowil-zone-001\four-classics-goal-run\decisions.recovery-manifest-20261102.json`

本条仅在001有限记录写面上增加具名恢复输入和本轮四件身份回执，不恢复旧执行权限。编号004避开现存C侧001/002/003临时协调文件，以完整路径区分。C侧003已采用G侧001入口，其余旧C侧准备位置不并行执行。

## 2. 独立核对结果

实际读取目录为`C:\Users\Administrator\AppData\Local\Temp\recovered_candidates`。主审及一个独立只读子审均读取以下原始字节、计算SHA、纯内存AST，并对照正式ADJ-20261031-001 POST表。没有导入或执行候选。

| 实际文件名 | 字节 | 实测SHA-256 | 对历史POST / AST |
|---|---:|---|---|
| validator_v15.py | 15679 | `B7DFFB67889B305E54F7C6E9ADF2610D794EF23DDA9176698AF23905059D7D47` | MATCH / PASS |
| gqr_v37.py | 120593 | `825162AA64EE1B9D0E2B15771D6A70B1983254C78ED9BB5CE8B4F6F1A5587893` | MATCH / PASS |
| quality_v45.py | 81194 | `8A5A00962CD5CD427318D54CF893EF6D8C29E86E66D00DFB422CB7D346FDEDB4` | MATCH / PASS |
| remediation_v22.py | 219979 | `ACCE9557A2E3E74D00F7D24188DA5A5FEEC62270F4AEE4FD88ADEAC82562B87E` | MATCH / PASS |
| ca_v25_approx.py | 115527 | `99C39DEA52CC14094A9024F38B6599D92A45D1C4F70C45F8055FA66A368D16CB` | MISMATCH / PASS |

ca目标为115515B / SHA `FFA4E9263133F0EA6729EE42577491B7EC38D73DEC978E35FB4D22448F2566E2`。差12B不证明只须删除某12B，不能为凑SHA盲修、穷举或更改目标。保留近似原件。用户报告中的rec_validator_v15.py/rec_gqr_0.py/rec_quality_v45.py不是本目录实际文件名，后续清单按实路径登记；文件昵称不改变031-001指出的原validator围栏版本差异。

**仅验收“当前四件POST字节匹配历史POST参照且AST可解析”，登记`POST_BYTES_MATCH_4_OF_7`。** 本轮未独立重放原diff、未核608帧到正文的全链，不能宣布原2.39MB记录、七diff包或最终wrapper恢复。原diff SHA与POST SHA不可相互代替。

报告`C:\Users\Administrator\AppData\Local\Temp\decisions_recovery_report.md`实测1038B / SHA `4CF9C9CC497BA9BEB5DE83BE851B616564D0DC3D886557203E6016D4FF9F84D4`。其608帧、23651行、全卷阴性等保持执行方报告级；本轮不重新扫描、不升级穷尽证明、不追认此前相关操作的权限。

## 3. 现在可做的具体交付

执行方读本条和G侧001后，可继续在上述两件记录内整理，**不需要再等待备份或相同partial权限**：

1. 登记上表实路径/长度/SHA与裁定入口。标明四件POST已核，原diff/帧来源链待核；展示原片段时按001给输入SHA、seq/字段、范围和明确规范化，不能以“单帧完整”的叙述代替索引。
2. 逐件缺口：ca=APPROXIMATION/MISMATCH；validator test=执行方报告截断、本轮正文未核；rail=执行方报告未恢复、本轮未取得正文；wrapper=近似/未核最终原件。不得与四件POST合称“整包恢复”。
3. 区分历史裁定与当前可复核性。原2.39MB字节同一性未建立，partial不冒充原件；**现存正式裁定的历史事实不自动作废**，但新记录/近似件不自动继承整包验收或实施许可。不说“所有批准链永久失效”，也不凭旧PASS执行新件。
4. 可在partial记录末提出**新重基线准备方案文本**：基于已核026 PRE和可取得的完整契约，列拟复用四件、缺失项、独立版本/存储与复审计划。只写方案，不实际改源码、不生成新的可执行patch文件。无需找回全部旧字节才允许提出方案。
5. 交回partial增量、来源/缺口表和准备方案。业务实施仍待批，但记录整理已有明确工作可做。不要继续扫卷、VSS、Temp或其他会话寻找“必须存在”的备份，不再按未知12B差异盲修。

新增读取白名单仅为第2节五件文件及1038B报告，其余按001。Temp恢复件只读，不移动/覆盖到实际源码，不新增辅助/提取目录写面。输入身份变化或已有失败停止事件须报告，不自行改钉值/重试；新原档读取和解压须另行具名。

## 4. 安全、状态与禁止面

沿001规则：先在内存UTF-8 strict编码，追加前留长度/SHA，写后核原前缀及新增段；不读全篇后以默认encoding的write_text覆盖。JSON更新保持可解析与旧收据语义，不把bootstrap旧SHA改称当前SHA。恢复manifest原保护面只代表当时采样，不冒称本轮重查了七源码/原五件台账。

原零字节decisions、原五件台账其他四件、实际七源码不动。不建测试根/clone，不运行真实Git、apply/commit、pytest/Ruff/CLI、候选业务函数/wrapper。真实expected/raw、四书数据/预算、P4生产、组合C签署、软件实际接入、清理、提交推送及goal操作仍未授权。四书与D1–D7未完成。

## 5. 本轮留痕

主审完整读取AGENTS、systematic-debugging与现行恢复裁定；技能用于分开字节同一性和来源/执行证明，不进行现场复现。主审/子审只读具名恢复文件及纯内存AST/SHA。其后仅登记本裁定、正式台账/索引和两件partial记录，不替执行方继续提取帧或拼候选。本轮首个文档补丁因索引上下文不匹配未写入，核对实际文件后按当前上下文登记，不改旧裁定。

写前基准：正式台账332455B / SHA `BD61CECFE65ED5A96C3AADEFFB79B489B968A7B1C04B980E349701906FA0C43F`；索引8498B / SHA `85FDFA362E5FC6880883ADC1AAD457456BCDDF6FC7C41AB508D67A7B38C39F26`；partial2399B / SHA `EA2971A01EC5B0DFDD7F11C2889B11406023F078AF6FDE056E852AC3131532C9`；manifest8138B / SHA `7781197C3B3859656342326AE1A75EBF9C7F3C8430D1B2E11F59B1369C78DA5B`。写后核ledger/partial原字节前缀；索引/manifest仅维护本条入口和增量，不回改旧原件。
