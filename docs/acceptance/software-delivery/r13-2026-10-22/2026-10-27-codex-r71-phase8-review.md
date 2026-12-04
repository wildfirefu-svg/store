# Round 71：Phase 8 五失败只读复核备忘

日期：2026-10-27（Asia/Shanghai）。范围：e99、r67 §3/§6.2、当前 Phase 8 代码、历史冻结契约及测试。角色：工程审核材料；最终有效执行范围以同轮主裁定及既有人工授权边界为准。

## 1. 审核结论

**不支持“五项失败只能等待再冻结授权”的归因。r67 已允许的新路径候选验证与错误 HEAD 测试修正，尚未全部完成。** 这不表示可以覆盖历史冻结文件、更新期望 SHA 凑绿，或替换生产知识库。

依据入口：[r67 裁定 §3/§6.2](2026-10-27-codex-r67-adjudication.md)、[e99 永久归因文件](evidence/e99-r67-s62-five-failures-attribution.json)。e99 六个明确输入 SHA 本轮逐一复核均匹配；这证明所引用字节身份，不证明其“共同根因=必须再冻结”的解释正确。

## 2. 历史 blob 身份与测试绑定

实际代码：[test_phase8_marriage_capability.py:468](../../../../tests/test_phase8_marriage_capability.py#L468)，第 471 行仍执行 `git rev-parse HEAD:<path>`。工作树中该测试没有修改。

本轮逐文件执行只读 `git rev-parse <清单内commit>:<path>` 及 `git rev-parse HEAD:<path>`：8 项均匹配清单绑定的冻结 commit `a06a3373a9aca926c104534dd0a441e9af0a6fea`，其中 3 项与 HEAD 不同，分别为穷通宝鉴 all_rules、quarantine_rules 与三命通会 all_rules。该结果与 e99 的底层事实一致，但不支持其“必须再冻结而非修测试”的推论。

契约依据：[Phase 8 设计第 55 行](../../../superpowers/specs/2026-08-11-phase8-marriage-capability-design.md#L55)要求 allowlist、每文件 blob SHA、可达 commit，并通过 git object 读取冻结版。**可继续按冻结 commit 检查 blob 和可达性，保留冻结 SHA；不能令历史冻结身份追随 HEAD。** 若还需要当前版本审查，应另列当前候选身份和差异，不偷换历史断言。

## 3. 候选对旧快照，不等于新版候选快照等价性

e99 引用的正确等价性结果，其 `source_db` 为此前审核生成的 `codex-review-20261027-r67/kb-candidate/candidate-1.db`，`snapshot_db` 为历史 `docs/phase8/marriage-capability/kb_snapshot.db`；结果为 53/59 通过。这是**当前候选与旧快照的版本差异检查**。本轮台账目录 DB 清单仅见先前的 candidate-1.db、candidate-2.db，没有新增候选 snapshot。

六项差异均为 `search_gejue`：

| 查询 ID 后缀 | category / query | 历史快照命中 → 当前候选命中 |
| --- | --- | --- |
| 0026#k1#q2 | 婚姻 / 姻缘 | 1 → 2 |
| 0002#k4#q1 | 婚姻 / 结婚 | 0 → 2 |
| 0077#k4#q2 | 婚姻断诀 / 二婚 | 1 → 0 |
| 0122#k1#q2 | 婚姻断诀 / 克夫 | 1 → 0 |
| 0100#k1#q2 | 婚姻断诀 / 刑 | 2 → 0 |
| 0099#k4#q1 | 婚姻断诀 / 离婚 | 1 → 0 |

本轮采用 SQLite `mode=ro&immutable=1` 直接检查上述查询：当前 candidate 的 hydj_001 至 hydj_008 类别全部为“婚姻”；旧快照中命中的 hydj_003/004/005 类别为“婚姻断诀”。例如二婚与离婚查询旧版命中 hydj_005，当前类别限制下零命中。姻缘新增 hydj_006；结婚新增 hydj_001、hydj_006。

因此可具体定位类别迁移与历史查询兼容性，不能只称“产品演进”便认定新版结果正确。继续工作应分别交付：新路径 snapshot 的复制等价性、旧版对新版逐查询/逐行内容差异、类别迁移来源及其对知识覆盖/档案版本的影响。**新 snapshot 与候选相等，只能证明复制等价；不能自行批准知识语义变化或覆盖旧基线。**

## 4. Probe 确定性与正确性必须分开

e99 引用的两份新 probe 字节一致；与旧 `computability_probe.json` 比较，确有 19 个 item 变化。该事实支持当前调用的确定性，不能单独证明所有起运修正正确。

当前 [test_double_run_byte_identical 第 629 行](../../../../tests/test_phase8_marriage_capability.py#L629)实际仅重跑一次，再与旧冻结 probe 字节比较。它不是同一代码/输入/知识条件下的双跑测试。[test_regeneration_deterministic 第 556 行](../../../../tests/test_phase8_marriage_capability.py#L556)同样把当前生产 DB 对旧快照的结果与历史 JSON 比较。

e99 的示例 `mingli_ftb_0002#k2` 为 1974-04-28 男命：days_to_junction 从 10.33 变为 8.23，starting_age 从 3.4 变为 2.7，首运年份从 1977–1986 变为 1976–1985。本轮核查原始记录与该归因一致；但现有永久报告只有字段种类与单例，没有逐项独立节气依据和计算版本对应表。下一步可在全新路径保留同版本双跑，并逐项解释 19 个变化；历史 probe 保留，不以“重生成一次”替代正确性审核。

## 5. 实际入口、写面与禁止范围

- [p8_freeze.py:58](../../../phase8/marriage-capability/p8_freeze.py#L58)只有 `atomic_add(manifest_path, sha_entries)` helper，没有 CLI 或 main，也没有独立的“显式路径再冻结仪式”入口。它按 path 去重置换 SHA 条目，原子写仅防半写，不提供审批或历史保全。
- [p8_kb_snapshot.py:49](../../../phase8/marriage-capability/p8_kb_snapshot.py#L49)的 `snapshot_db(src, dst, tables, excluded)` 在 dst 已存在时 unlink。调用者必须使用已检查不存在的新目标；不能误指历史快照。
- [p8_kb_snapshot.py:142](../../../phase8/marriage-capability/p8_kb_snapshot.py#L142)的 `run_equivalence(..., out_path)`可显式输出新报告；这已在 r67 许可内。
- [p8_kb_snapshot.py:274](../../../phase8/marriage-capability/p8_kb_snapshot.py#L274)默认 main 会重写历史 snapshot、query_set、classic_texts_freeze、equivalence；不能运行该默认入口。
- [p8_probe.py:197](../../../phase8/marriage-capability/p8_probe.py#L197)的 `run_probe(..., out_path)`可显式输出全新候选；第 234 行默认 main 使用历史输出路径，不得运行。
- [p8_reconcile.py:149](../../../phase8/marriage-capability/p8_reconcile.py#L149)从旧 manifest 逐项检查当前路径 SHA。第 1176、1188 行两项 reconcile 测试均调用其全量 main，因此同一生产 DB raw-byte 不匹配形成两个失败。不能用两个测试失败冒充两项独立产品缺陷。

[Phase 8 设计第 155 行](../../../superpowers/specs/2026-08-11-phase8-marriage-capability-design.md#L155)明确 SQLite/二进制使用 raw-byte SHA。候选与生产 DB 逻辑等价，不使历史字节身份约束自动失效。应分开旧冻结复核与新候选准入，不能单改旧 manifest 期望值。

## 6. 建议工程裁定与下一步

1. 重申 r67 许可：修正错误 HEAD 绑定；在新目录生成 snapshot、equivalence、probe 与差异证据，完成同版本双跑和具体语义审核。此类本地工作不以覆盖许可为前提。
2. 不批准泛化“再冻结整个 Phase 8”。如确需新版基线，先列全部输入/输出与脚本摘要、旧新差异、独立正确性依据、知识版本影响和审查批次；新版身份另存，历史链不覆写。
3. 禁止替换生产 DB、修改古籍规则/冻结 SHA、覆盖历史 snapshot/probe/manifest、通过忽略断言凑全绿。
4. [Phase 8 计划第 183、193 行](../../../superpowers/plans/2026-08-11-phase8-marriage-capability.md#L183)的 C1 双冻结及单次回放门、其他古籍具名人工验收门保持；本轮工程复核不构成这些轨道的新授权或人工签收。

本轮未运行任何冻结入口，未写 DB、代码、测试或历史证据；本备忘为本子任务唯一新增文件。主裁定负责登记到 decisions.md 与 adjudication-index.md，避免并发编辑交接入口。
