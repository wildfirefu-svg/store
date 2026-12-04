# Round 77：Phase 8 候选链与历史证据只读复核

日期：2026-10-28（Asia/Shanghai）。范围：e99/e104、r71 对 Phase 8 的要求及当前绑定测试。角色：工程审核备忘；由同轮主裁定登记交接入口，不代替正式冻结、生产替换或人工验收授权。

## 1. 结论

**候选链生成、冻结 commit 绑定修正及四份原始差异归档已经完成；六条知识查询变化和十九项起运变化的正确性审核尚未完成。不能认定剩余问题只需外部“再冻结授权”。**

本轮承认已完成事项，不要求重复生成同一候选链。新 snapshot 的 59/59 及同版本 probe 字节一致证明复制等价和确定性；没有自动批准类别迁移或十九项新值。r71 要求的逐项独立依据，当前候选文件仍明确标为待办。

## 2. 已核实的工程进展

e104 的 [候选目录](r71-phase8-candidate/)有七个实际产物。逐一读取文件字节计算 SHA256，与索引 `artifacts[]` 的七个摘要全部匹配：

| 产物 | 可支持的结论 |
| --- | --- |
| `candidate_kb_snapshot.db` | 候选 snapshot 为 757760 字节，SHA256 `8b013245b6092261d8d9163bcbc0b9d571bdd0c6bc5d2253e6e5a3e9a9de7985` |
| `candidate_kb_equivalence.json` | 当前库与新 snapshot 的固定 59 查询全部匹配，fallback_used=0 |
| `candidate_frozen_vs_candidate_equivalence.json` | 旧 snapshot 与新 snapshot 53/59 匹配，六条差异保留 |
| `candidate_computability_probe_run1.json`、`run2.json` | 两文件字节相同，SHA256 均为 `0f7e22ac5ea81421afe8b345964ce8cfba42e49b90d744fdb6745feab1245693` |
| `candidate_dayun_diffs.json` | 58 项中十九项与历史 probe 不同，已列逐字段差异 |
| `candidate_manifest.json` | 正确保持 `prepared/awaiting_review`，未冒充正式准入 |

[当前绑定测试](../../../../tests/test_phase8_marriage_capability.py#L468)已由 `HEAD:<path>` 改为清单逐项的 `<commit>:<path>`，并保留 commit 对象存在检查及原 blob SHA。该修正符合历史快照身份契约。本轮另以 PowerShell 直接调用 `git rev-parse` 核对清单八个 blob，全部匹配绑定值；没有改冻结值。

当前生产 DB、旧冻结 manifest、旧 probe 的文件 SHA 分别仍为 `3bed354c…`、`fc579abe…`、`dd73b7d6…`，与上一轮记录一致。这只证明这些被检查文件目前的字节身份，不证明生成期间完全没有其他文件/WAL/SHM 写入，也不证明十九项新值正确。

## 3. 六条查询变化仍需语义审核

[旧 snapshot 对新候选的报告](r71-phase8-candidate/candidate_frozen_vs_candidate_equivalence.json)仍有以下六条差异。这里 source 指历史 snapshot，snapshot 指新候选：

| query_id 后缀 | 类别 / 查询 | 历史命中 → 新候选命中 |
| --- | --- | --- |
| 0026#k1#q2 | 婚姻 / 姻缘 | 1 → 2 |
| 0002#k4#q1 | 婚姻 / 结婚 | 0 → 2 |
| 0077#k4#q2 | 婚姻断诀 / 二婚 | 1 → 0 |
| 0122#k1#q2 | 婚姻断诀 / 克夫 | 1 → 0 |
| 0100#k1#q2 | 婚姻断诀 / 刑 | 2 → 0 |
| 0099#k4#q1 | 婚姻断诀 / 离婚 | 1 → 0 |

r71 已指出当前与旧库的 hydj 类别从“婚姻断诀”变为“婚姻”。e104 量化了同样的六条差异，但没有补充类别迁移来源、规则内容审查或入口兼容性结论。报告自身主要保存命中数、ids/order/content_equal 布尔值；它不是逐条迁移正确性的独立证据。

下一步应保留旧结果，逐项附旧新命中 ID/内容/来源、迁移依据及当前入口使用这些类别的影响。需要判断是合法版本变更、兼容性缺口还是数据错误，再决定修实现或建立另一个候选版本。**不能把新 snapshot 与当前库相等当作语义已获批准，也不能只更新旧金标消除损失到零的检索。**

## 4. 十九项起运变化只有差异明细，尚无独立正确性证据

[差异文件第 8 行](r71-phase8-candidate/candidate_dayun_diffs.json#L8)写明：“须逐项独立节气依据后经授权再冻结”。其十九条记录仅列 item_id 和旧新字段值，没有逐项独立节气来源/时标、选用交界、顺逆规则及计算复核结论。因此它实际承认 r71 此项尚未完成，与“全部本地项完成、只缺再冻结授权”的收尾冲突。

例如 `mingli_ftb_0002#k2` 仍只给出 days_to_junction 10.33→8.23、starting_age 3.4→2.7、首运 1977–1986→1976–1985 等差异。“Round 11 节气修正”是待逐项核证的共同解释，不能单凭字段都来自 calculate_dayun 就证明十九个新值正确。

下一步可利用已有独立轨材料，逐条绑定出生输入与规则设置、顺逆/所选节交界、旧新节气时刻和来源版本、独立参照、三天折一年的计算及取整规则、受影响输出。参照不能覆盖时列明未覆盖，不能用被测输出给自己背书。此类离线复核与候选材料制作已在 r71 范围内，不依赖 paid provider、真人试用或正式再冻结授权。

当前两个测试仍将“确定性”与历史结果混在一起：[test_regeneration_deterministic](../../../../tests/test_phase8_marriage_capability.py#L564)比较当前库对旧 snapshot 的重算与旧 JSON；[test_double_run_byte_identical](../../../../tests/test_phase8_marriage_capability.py#L637)将当前 probe 与旧冻结 probe 比较。e104 补足同版本双跑证据，但没有使这些历史对当前的差异自动消失。应继续按 r71 分开历史复现、同版本确定性、新值正确性，不靠覆盖旧产物让旧断言变绿。

## 5. e99 路径归档完成，历史原件保全仍有缺口

[e99 当前归因文件](evidence/e99-r67-s62-five-failures-attribution.json)的三条古籍路径已经改成实际的 `knowledge_base/classic_texts/...`。四份 `.tmp` 原始差异已归档到 [e99-raw](evidence/e99-raw/)；本轮只读取永久归档，没有访问 `.tmp`。四文件 SHA 与先前索引登记的原始 SHA 全部一致，e99 当前文件 SHA 也与新索引匹配，合计五个当前引用匹配。

但这是**就地覆盖后的修订件**，不能据此说原件已保全：

- 当前 e99 SHA 为 `f9952c754e0b6a10c60756cf60fee6a7e3f799cba4b8a847762a8ed5f598d0ac`。上一轮 [只读审核摘要](codex-review-20261027-r71/index-hashes.json)第 2430–2435 行记录原件完整 SHA 为 `2c17cfab26abf00e24417590f6e9bf65b58fd0410bd076ff8184a2f1190a77ca`。
- `evidence-index.json` 的 e99 artifact 注释称原 SHA 见 revisions，但 revisions 实际为 `sha256_previous: null`；没有登记原件可读取路径。本轮在台账已命名的 e99 文件中未见旧归因 JSON 字节副本。只保留摘要或归档四份下游原始差异，不等于保存旧归因文件本身。
- e99 的 verdict 及索引 status 仍声称“fix = re-freeze ceremony, not binding edits”“raw_bytes strategy cannot survive legitimate rebuild”“ATTRIBUTION_COMPLETE_PENDING_AUTHORIZED_REFREEZE”。这些解释已被 r71 局部否决，实际绑定测试也已经改正，不能继续把待审材料当有效裁定。`decisions.md` 已收录 r71 的纠正，但 e99 的读取者仍容易拿到过时结论。

应新增明确勘误，列替代字段与 r71 依据；登记旧 SHA 和可取得的历史原件。若确实无原件可恢复，诚实记录缺失，不拼装新字节冒称原件。不要再覆盖历史原件；不要把四份原始差异归档当作清理 `.tmp` 的授权。

## 6. 候选准入准备的可追溯性边界

候选 manifest 绑定了生产 DB、两个 p8 脚本和部分候选产物，属于可审准备。仍未完整绑定生成时的 bazi_calculator、solar_terms 数据、required_knowledge、mingli_160 等实际计算输入；manifest 自身的 artifacts 也未列旧新查询报告。e104 生成器唯一入口仍写为 `.tmp/r73_build_candidate_chain.py`，永久台账未附其源码与完整实际命令。本轮遵守禁止访问 `.tmp` 的边界，没有查看它。

因此可确认候选产物身份与记录结果，不能复核生成器是否检查目标不存在、全部显式输出参数和 WAL/SHM 写面。`decisions.md` Round 73 第 4 条又写“候选目录一次性重建（先清空）”，与 r71“任何已有目标不得悄悄覆写”的许可存在表述冲突；没有据此推断它实际删除了历史资料。继续交付应归档生成器与命令、补输入身份/写面证据、澄清只创建新目录，不重复运行或清空现有候选来补证。

## 7. 下一步及本轮操作范围

允许继续的本地事项是：六查询语义复核、十九项独立依据、候选输入与生成器溯源补齐、e99 修订历史和有效结论勘误。正式新冻结是否准入，须在这些证据足够后另作具体判断；本备忘不批准任何 blanket re-freeze、改旧 SHA、生产 DB 替换或人工代签。

本轮仅读文件、计算 SHA 和直接读取 Git 对象，未运行 p8 默认 main、pytest、snapshot/probe 生成器或任何冻结入口；未写 DB、测试、产品代码或历史证据。首次 Python 内部启动 Git 的只读核查遇到进程错误 `3221225794`，随后 PowerShell 直接调用 Git 完成八项核对；该启动环境错误不作为产品缺陷。本文是本子任务唯一新增文件。
