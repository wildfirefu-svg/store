# 审核报告：2026-09-17-classic-distillation-remediation-design.md

审核方式：通读全文 + 对文档引用的提交、数据、脚本逐一对仓库实况取证（git 只读命令 + 代码核对）。
**关键前提**：整条修订轨（revision rail）基础设施**不在 main 上**。当前 main HEAD=3226bc8b（ahead origin/main 86 / behind 133）；freeze 生成脚本、rail 常量、registry/anchors 文件、revision_manifest.json 全部在未合并分支 `task/four-books-baseline` 上；manifest 1.1/rule_amendment 的 schema 校验层仅以**未提交 WIP** 存在于 worktree `G:/project/agent-sanming-main`（`M scripts/classic_artifacts.py` +59 行、`M tests/test_revision_rail.py` +285 行）。以下"分支"均指 task/four-books-baseline。

## 一、总体结论

**有条件通过（APPROVABLE with conditions）**。结构、证据纪律、授权边界写法是合格的：P01–P09 每个问题都有独立章节、里程碑映射完整（P09→M0、P02→M1、P01→M2、P03/P04→M3、P05→M4、P06/P07/P08→M5），六类验收分列、不互相替代，"不追认、不消红、不混装提交"的失败处理边界一致且可执行。但有两处实质性缺口必须在批准前补上（见 F1、F2），另有三处建议修订。

## 二、核实一致项（有仓库证据）

| 文档声明 | 取证结果 |
| --- | --- |
| 提交 b924f05/4d61ec2/62eb1d6/a06a337/4266fb65 | 五个提交均存在，日期与主题与文档语境吻合 |
| 修订后聚合 8045 规则 / 6105 MCQ | 分支 tip 实测：all_rules.json=8045、all_mcq.jsonl=6105，一致；8043/6103 历史基线未重跑，文档已自行标注此限制，恰当 |
| G7 missing_count=303 | 用分支 tip 的 chapter_list.txt(383 章） + progress.json(done=80) 按 `validate_classic_distillation.py:80-95,200-215` 的生产逻辑复算：**missing_count=303、extra_count=0，精确复现** |
| canonical_key 算法（七字段 strip、排序键、ensure_ascii=False、紧凑分隔符、UTF-8 SHA-256） | 与 `scripts/distill_lib.py:1630-1639` 逐字吻合 |
| `_record_entry`（完整记录 canonical JSON SHA-256，不裁剪不 strip） | 与分支 `scripts/generate_classic_historical_freeze.py:221` 一致 |
| toolchain_registry.jsonl / accepted_anchors.jsonl 及 TOOLCHAIN_REGISTRY_HEAD / REVISION_ANCHOR_HEAD | 文件在分支 `docs/superpowers/plans/notes/approvals/revisions/sanmingtonghui/` 下；常量在分支 `scripts/generate_quality_report.py:96-97`，值已核实 |
| PENDING_ACCEPTANCE/exit 4、REVISION_UNACCEPTED 语义 | 与分支 `generate_quality_report.py:468,546-551,1972-1974` 一致 |
| P02"修改能力未实施" | 已提交代码仅 manifest 1.0 追加；重放层（多重集重放、跨批只改一次、prev/new 哈希比对）**在任何代码中均不存在**——文档定性准确 |
| P08"Ubuntu 上 windows=True 假件 ≠ 真实 Windows" | 属实：`tests/classic_acceptance_fixtures.py:107-290` 的 windows 参数全是假件驱动，真实行为仅 `fixtures.py:290` 的 `os.name=="nt"` 分支；假件测试在 `tests/test_classic_acceptance_review.py:2153-2560` |

## 三、必须在批准前修复的缺口

**F1（重大）：系统记录分支与未提交 WIP 未在文档中显式锚定。**
文档通篇把 rail 设施当作既成事实叙述，但这些对象在 main 上不存在；更危险的是 1.1/rule_amendment 的 schema 校验层（§4 第 5 条"仅 original_text 与 canonical_key 可变""固定源提交与路径、非空精确切片"的直接对应物）是 `agent-sanming-main` worktree 里的**未提交改动**，一旦该 worktree 被清理，§4 协议的一半先行成果即丢失。§3 M0 虽写了"明确实际工作目录、分支、HEAD"，但不够——要求：
1. 文档显式声明系统记录分支 = task/four-books-baseline、并列出 worktree 清单；
2. M0 交付物增加"提交或另存 agent-sanming-main 的未提交 WIP"这一前置动作（提交本身仍需单独授权，符合文档自己的边界）；
3. M0 须裁定 main 与 origin/main 86/133 分叉下哪条线为准。

**F2（重大）：P01 的"14 条异常 9/2/3 拆分"在仓库内无任何独立证据。**
对 main 工作区及主要分支全量 grep（绑定异常/原文绑定/9 条候选/来源未定/待核句义/14 条），唯一命中就是本设计文档自身。§5 却在这一清单之上构建了完整的 `T→R→C→V` 执行管线。文档的"证据口径"声明（历史数字实施前须按固定提交重新核对）方向正确，但应更进一步：**M0 交付物必须包含钉定身份的 14 条记录清单本身**（记录 id、所在 blob、提交），否则 M2 的"逐条批准"没有可批准的客体。

## 四、建议修订（不阻塞）

- **F3**：§5 关于退出码的表述正确但不完整——默认模式 REVISION_UNACCEPTED 实际走 exit 1（overall_pass=False，`generate_quality_report.py:1653-1659`），exit 4 专属候选模式。建议补一句，避免实施者误以为默认拒绝也是 exit 4。
- **F4**：§9(P06) 推荐的"固定工件检查绑定显式输入"**已部分存在**：closure 生成器的 `--no-legacy` 模式强制外部 `--tooling-pin-commit`（40-hex）与显式 `--base-commit`，且"never bootstrapped from HEAD"（`generate_acceptance_integration_closure.py` 模块 docstring）。专项设计应在该模式上扩展而非重建；但 legacy 默认仍硬编码 OLD_CANDIDATE/MERGE_BASE/TOOLING_PIN_COMMIT 常量，漂移风险点在此。
- **F5**：§4 第 4 条"同一目标最多修改一次、多次修订链不在本轮范围"是合理的范围裁剪，但意味着若本轮批准的 k 条修订日后发现错误，该记录在现行协议下不可再修。建议显式写出逃逸口（如后续协议版本放开修订链需另行评审），而不是只写"不在本轮范围"。

## 五、本次未能核实的项（quota 限制，供 M0 补核）

- P04 三书来源链 FAIL 的当前状态与脚本位置；
- P05 a06a337 检索记录侧 vs 4266fb65 冻结输入侧的三文件差异细节（注：main 的 `scripts/build_dense_index.py` 不含任何 classic_texts 消费，检索消费路径本身需 M0 先定位）；
- P07 flaky 的历史失败事件记录；
- phase9a 对新规则 key 的消费现状。
这些不影响上述结论——文档对这些项的口径本就是"待核/未闭合"，与证据状态自洽。

## 六、处置建议

文档状态保持 DRAFT，按 F1/F2 修订、F3–F5 酌修后可转 APPROVABLE；本审核不构成任何实施、提交或推送授权。
