# 候选新版本（正式再冻结）具体方案 — 2026-10-28

状态：**prepared / awaiting_authorization**（按 r85 §2 准备的具体方案；本文件只是方案，**不执行**任何再冻结、不生成任何新候选产物、不替换生产库。执行前提见 §6。）

裁定依据：[2026-10-28-codex-r85-adjudication.md §2/§5](2026-10-28-codex-r85-adjudication.md)。历史脉络：e99（五失败归因）→ e109（根因反转：冻结快照 db 相对冻结时点源本身陈旧，类别「婚姻断诀→婚姻」迁移 commit `c6f3c570` 早于冻结 commit `a06a3373`）→ e104（r71 候选链）→ e114（输入身份补充表）。

## 1. 目标

生成一个新的、**与原冻结链显式关联**的 phase8 冻结产物链 v2，使 `test_phase8_marriage_capability.py` 五失败（e99 四项归因）在授权后的新冻结基线下如实消失，且不掩盖任何历史事实。

## 2. 新执行时须绑定的完整输入身份（r85 §2 要求一）

执行瞬间逐一登记 sha256 + 字节 + mtime + git 状态（clean/dirty + HEAD + diff 摘要）：

| 输入 | 路径 | 说明 |
|---|---|---|
| 规则知识源 | `knowledge-base/gejue_core.json` | hydj_001–008 类别=婚姻（现源） |
| 知识需求清单 | `knowledge-base/required_knowledge.jsonl` | 35 行 |
| 查询集 | `knowledge-base/kb_query_set.json` | 含 PROBE_QUERIES 6 条 |
| 生产 KB | `knowledge-base/bazi_kb.db` | raw_bytes sha；执行前不得重建 |
| 生成器 | `docs/phase8/marriage-capability/p8_kb_snapshot.py` | snapshot_db/run_equivalence/build_classic_texts_freeze |
| 探针器 | `docs/phase8/marriage-capability/p8_probe.py` | run_probe（显式输出） |
| 清单器 | `docs/phase8/marriage-capability/p8_freeze.py` | 执行前补 CLI 或经显式传参调用（r71 phase8 复核：仅 atomic_add） |
| 计算引擎 | `bazi_calculator.py` + `lunar_python` 版本 | 大运探针输入身份 |
| 节气表 | `knowledge-base/solar_terms.json` | 当前 4872 键版本；身份按执行时登记 |
| Python/依赖 | `.venv` 解释器版本、skyfield/jplephem/numpy | 同 e97 evidence_chain 口径 |

输出身份：全部产物（v2 snapshot db / equivalence×2 / probe run1+run2 / dayun diffs / manifest）落盘即登记 sha256+bytes，与输入同批写入 manifest `provenance`，manifest 状态 `prepared/awaiting_review`。

## 3. 旧类别精确过滤行为说明（r85 §2 要求二）

- 旧冻结 `docs/phase8/marriage-capability/kb_snapshot.db`（最后落盘 `58547b66`，2026-08-13）中 hydj_001–008 的 category=**婚姻断诀**；等价性 59 查询中 4 条按 `category='婚姻断诀'` 精确匹配命中（0077/0099/0100/0122 → hydj_003/004/005 等）。
- 现源（自 `c6f3c570`，2026-05-28）该 8 条 category=**婚姻**；`category='婚姻断诀'` 查询返回 0 行、`category='婚姻'` 查询新增 hydj 命中（e109 六查询机械解释）。
- v2 链的 equivalence 基线将是「v2 快照 vs 执行时 live 生产库」（预期 59/59 自洽）；旧冻结快照对比仅作历史存证，不再是新基线。
- phase9a silver v3 的 `category-consistency(query-arg)`→`optional-when-absent` 规则与此迁移一致，v2 不改评测规则。

## 4. 与原冻结链的关系（r85 §2 要求三）

- 原 `classic_texts_freeze.json`、原 manifest、原 kb_snapshot.db、原 equivalence/probe 产物**原样保留**，不改写、不删除；新链全部落 `docs/phase8/marriage-capability/refreeze-v2/` 新目录。
- v2 manifest `provenance` 增加字段：`supersedes`（指向原 manifest sha 与原冻结 commit `a06a3373`）、`supersede_scope`（仅 equivalence 基线与 manifest 期望值；测试绑定改读 v2 需另行测试文件修改清单，随 v2 一并提交待审）。
- 历史未知不补写：原链中「生成时未登记」的输入身份（e114 已如实标注 unknown 的项）在 v2 链中不得改写为已知；v2 只登记 v2 自己的执行时身份。
- 五失败测试在新基线下的预期行为逐条写入 v2 报告（blob 绑定改按 v2 冻结 commit、KB 等价性 59/59、probe 双跑字节一致、reconcile raw_bytes 与 v2 manifest 一致），**不调整断言语义本身**。

## 5. 执行步骤（授权后一次性完成）

1. 预检：git 状态快照 + 生产库 sha（与 e99 记录 `3bed354c…` 一致性核对，不一致即停）。
2. 新目录 `refreeze-v2/`（拒绝已存在）；按 §2 顺序生成 snapshot → equivalence(live vs v2) → probe×2 → dayun diffs → manifest。
3. 等价性/探针/一致性断言全过后，生成 v2 冻结 commit（含全部输入+产物），在 manifest 记录 commit sha。
4. 五失败测试按 v2 基线的最小修改清单（仅路径/冻结 commit 常量，不改断言语义）以未提交补丁形式给出，待审。
5. 全部产物 + 原链哈希不变性核对入 evidence-index 新条目；报告排他创建。

## 6. 执行前提（缺一即不执行）

- 用户**明示授权**正式再冻结（对应 decisions.md 未授权清单：生产库替换、冻结仪式）。
- 独立审核对方案的认可或无异议（本文件先交审核）。
- 生产库 `knowledge-base/bazi_kb.db` 与 e99 登记哈希一致（防执行间隙被改动）。

## 7. 不做什么

- 不改写任何历史冻结物/manifest 期望值让失败消失（r85 §2 明令）。
- 不在生产库上直接操作；生产替换是另一个独立授权门。
- 不把 v2 当作验收通过证明；六冲突/323 超差/外部项不受影响。

---

# 修订 v2（2026-10-28，r96 §4）—— 输入路径纠正与四点明确

状态：**prepared / awaiting_authorization**（本修订替代上文 §2 表格路径、§5 步骤 3 的 Git commit 表述、并新增 §8–§10；其余条款维持）。

## 8. §2 输入表格路径纠正（r96 §4①：以实际代码读取路径为准）

| 输入 | 实际路径（勘误） | 读取方 |
|---|---|---|
| 知识需求清单 | `docs/phase8/marriage-capability/required_knowledge.jsonl`（**非** `knowledge-base/`） | p8_probe.py:236 |
| 查询集 | `docs/phase8/marriage-capability/kb_query_set.json`（**非** `knowledge-base/`） | run_equivalence(qset_path,…) |
| phase7 案例源（新增） | `docs/phase7/phase7-mingli-v4flash-nt-20260811-r2/mingli_160.jsonl` | p8_probe.py:237（run_probe 必读输入，原文缺列） |
| 规则知识源 | `knowledge-base/gejue_core.json`（不变） | snapshot 源 |
| 生产 KB | `knowledge-base/bazi_kb.db`（不变） | snapshot_db src |
| 其余工具/引擎行 | 与上文 §2 相同（p8_kb_snapshot.py / p8_probe.py / p8_freeze.py / bazi_calculator+lunar_python / solar_terms.json / 解释器依赖） | — |

执行器须以上表实际路径逐一登记 sha256+bytes+mtime+git 状态；任何路径在执行瞬间不存在即停。

## 9. 冻结范围二选一——明确选择（r96 §4②：不可含混）

**选择：classic_texts_freeze 八 blob 不纳入 v2 再冻结范围。**

- 理由：①五失败中的 blob 绑定测试已改按冻结 commit `a06a3373` 校验（Round 72，测试转绿，e122 4 failed 中不含它），classic_texts 三文件漂移（qtbj/all_rules、qtbj/quarantine_rules、smth/all_rules）由「按冻结 commit 绑定」语义如实吸收，不阻塞交付；②真正再冻结这三份古籍蒸馏产物必须经过 r67 §3 古籍具名人工门（不得绕开），属独立授权事项。
- v2 范围=KB 数据链（gejue 源 → v2 snapshot db → equivalence×2 → probe×2 → dayun diffs → v2 manifest）。classic_texts_freeze.json 原样保留、原 manifest 期望值不改写。
- 若未来对 classic_texts 再冻结，走单独方案+单独授权，不搭车本方案。

## 10. 执行器职责（r96 §4③：工具限制显式补齐）

- **provenance 自记**：`p8_freeze.atomic_add` 只做 manifest 原子追加、不保留 provenance——v2 执行器（新脚本，落 `refreeze-v2/`）必须自行生成 §2/§8 全部输入身份与产物 sha 并写入 v2 manifest `provenance`，不依赖 p8_freeze 记录。
- **p8_reconcile 显式传参**：其 P8_DIR 为模块常量（固定旧目录）——执行器不得改该模块常量，须以显式传参方式调用（或经 subprocess 注入环境后核对读取目录），并满足：a) 历史目录/manifest 离线核验零改动（前后哈希对照）；b) v2 对账读 v2 目录；c) 测试接入清单逐项列出（哪些测试改读 v2、哪些保持原链），随 v2 一并交付待审。
- **离线预验证**：授权执行前，执行器先以 dry-run 输出全部预期产物路径+预期断言结果，供审核比对；实际执行后再出 run 报告。

## 11. 基线标识=manifest 内容哈希，不生成 Git commit（r96 §4④：两权分取）

- 上文 §5 步骤 3「生成 v2 冻结 commit」**作废**：Git 提交/推送须用户当次消息明确授权（AGENTS.md/decisions.md），「生成冻结产物链」不构成 Git 授权。
- v2 冻结基线标识=**v2 manifest 文件 sha256**（manifest 内含全部输入/产物哈希与 provenance）；manifest 不得自引用任何 commit sha，`supersedes` 字段指向原 manifest sha 与原冻结 commit `a06a3373`（历史事实引用，非新基线声明）。
- 五失败测试最小修改清单中的「冻结 commit 常量」相应改为「v2 manifest sha 常量」（或 v2 manifest 内显式基线字段），以未提交补丁形式待审——何时落 Git 提交由用户单独授权。
- 状态保持 `prepared / awaiting_review`；本修订不执行任何步骤。
