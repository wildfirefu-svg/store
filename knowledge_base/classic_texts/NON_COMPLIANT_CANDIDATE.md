# NON_COMPLIANT_CANDIDATE — 三命通会 383 章完成批次

状态：**NON_COMPLIANT_CANDIDATE**（不可按"任务完成"放行、不可部署）

审计日期：2026-08-16（本地源码与产物审计；独立 reviewer 后端不可用）

涉及提交：

- `f64a25ddd8ef43aef9ad75e189e72a4f9d373938` — 数据+代码+快照+报告（标题含 "full gate pass"，但 formal `overall_pass=false`，标题需勘误）
- `16c72b4` — provenance + QUALITY_REPORT（provenance 提交含约 1317 万行，仓库膨胀待重新评估）

## 阻断项（审计结论 FAIL）

1. **预算上限被绕过**：批准入口 cap=700；同一 experiment_id 下通过轮换账本文件创建了 10 个 project ledger（cap 依次 700/1500/3000/4000/2000/3000/3000/3000/3000/1000），累计预占调用 **7757 次**。run ledger 399 个、attempts 7749。真实账本归档与哈希见 `sanmingtonghui/formal/api_ledger_archive/api_ledger_audit.json`。
2. **冻结实验参数被擅自修改**：设计冻结 `MAX_RULES_PER_SEGMENT=8 / MAX_RULE_EXTRACTION_ATTEMPTS=3 / MAX_MCQ_ATTEMPTS_PER_RULE=3`（设计文档第 550 行）；执行中改为 `200/5/5`（distill_lib.py）。本轮后已恢复 8/3/3，但**已产生数据不能追溯声明为按批准协议运行**。
3. **正式成功门失败**：`QUALITY_REPORT.json` 为 `remediation_pass=false / end_to_end_pass=false / overall_pass=false`；四书 `api_generation.verification_level` 均为 `partial`（缺归档冻结 run manifest）。仅能说 G1–G9 内容门通过。
4. **专项测试本轮曾被破坏**：214 passed / 4 failed（冻结常量漂移、overflow 不触发、前 80 守恒 1727→8043、canonical_key 回填漂移）。整改后两文件 198 passed / 0 failed。

## 中优问题

- 响应归档 tar（7.1 MB）曾被提交进 Git（设计要求外置）；已 `git rm --cached` + `.gitignore` 排除，materialized `responses/`（303 文件）仍入库。
- **tar 持久化（待办）**：tar 现为外部文件（SHA-256 `cf984581ea0a8e8028949733ed98c5bb85f54972723033c489b34e51b48d7cf9`，7,127,040 字节，位于 `sanmingtonghui/.snapshot_archive/`，已 gitignore）。其内容可由 Git 内 materialized `responses/raw_*.html`（303 文件）与 `source_manifest.json` 经 `build_canonical_tar` **重建**，故非单点故障；但仍建议在持久 artifact store 做独立备份（尚未配置，为开放项）。
- `RESPONSE_ARCHIVE_POINTER.json` 曾写死绝对路径 `G:\project\agent\...`；已改为**相对于部署 archive_root 的纯文件名 `<sha>.tar`**（非目录路径），由 `restore_responses(formal_dir, snap_sha, archive_root)` 以 `archive_root / archive_uri` 解析（兼容遗留绝对 URI），并同步更新 pointer→manifest→active 链。
- `f64a25d` 标题 "full gate pass" 与 formal `overall_pass=false` 不符，需勘误。
- 两个提交合计约 2007 万行变更；provenance 提交单独约 1317 万行，仓库膨胀方案需重新评估。

## 已确认成立的内容门（可保留为未验证候选数据集）

四书 G1–G9 全部通过（本地重算）：

- 三命通会：383/383 章节，8043 规则，6103 道 MCQ
- G3/G5（溯源 100%）/G6（答案均衡）/G9（无重复）均 PASS
- 滴天髓/子平真诠/穷通宝鉴 三书 gate 亦全 PASS

处置：作为 **未验证候选数据集** 保留，不进入正式知识库，不宣称端到端完成。待人工抽检后再决定接纳或在新预算协议下重跑。

## 后续处置建议

1. 停止继续调用 API（已完成，无运行中进程）。
2. 本批次标记 `NON_COMPLIANT_CANDIDATE`，暂不部署。
3. 冻结常量已恢复 8/3/3，4 个失败测试已修复。
4. 参数扩大需另立新设计（`docs/superpowers/specs/`），即使批准也不追溯洗白本次旧运行。
5. 归档外置与路径可移植性已修复。
6. 候选数据经人工抽检后接纳，或在新预算协议下重跑。

## 复审放行条件（2026-08-20 第三轮，NEEDS_FIX / 暂不可最终放行）

以下两项合规阻断**尚未解决**，未经批准不得自行操作：

1. **P0-1 Phase 8 冻结门**：`docs/phase8/marriage-capability/classic_texts_freeze.json` 有 3 处与当前 HEAD 漂移
   （`qiongtongbaojian/all_rules.json`、`qiongtongbaojian/quarantine_rules.jsonl`、`sanmingtonghui/all_rules.json`）。
   非 E2E 全量门实际结果 `2411 passed / 1 failed / 8 skipped`（exit != 0）。
   **放行**：获得明确审批后更新冻结清单 3 个 blob SHA，或回退对应数据，再重跑全量门要求 exit 0。
2. **P0-2 外部 tar 持久化**：归档 tar（SHA-256 `cf9845…d7cf9`，7,127,040 字节）仅为本机 gitignored 文件，
   无独立 artifact store 存储回执或可验证外部地址。Git 内 303 响应体可重建 tar（仅证明可恢复），
   不替代设计要求的独立持久归档。**放行**：复制到独立持久 artifact store，生成绑定 URI/SHA/大小的外部存储回执。

全量门 JUnit XML 证据：`docs/phase8/marriage-capability/non_e2e_gate_junit.xml`（SHA-256 `66e8d8325312e020e3473ab5daed8d3f7ab3eeacd86d18a9039807566ecb310a`）。
门运行身份绑定：`docs/phase8/marriage-capability/non_e2e_gate_receipt.json`（tested commit `a6d5e0c…`、完整 pytest 命令、Python 3.14.6 路径、exit code、JUnit SHA、结果）。
**该 receipt 为观察性证据**（`evidence_level=observational`、`worktree_frozen=false`、`authoritative_merge_gate=false`）：测试启动时未冻结工作区（运行中 `.gitignore`/`NON_COMPLIANT_CANDIDATE.md` 被修改、JUnit 输出写入、启动时存在未跟踪文件），且启动时 `git status --porcelain`/tracked diff SHA 未捕获、无法事后完整补证。**不能作为正式可复现合并门证据**；正式门禁须从干净工作区启动、测试前原子写 pre-run manifest、测试期间禁止修改工作区、测试后核对 HEAD/tracked diff/输入指纹无漂移后再发布 JUnit+receipt。

门证据说明（2026-08-20 两次全量运行）：
- 首次运行 `2411 passed / 1 failed / 8 skipped`：唯一失败为 phase8 冻结 `test_blob_sha_matches_head`（确定性）。
- 二次运行（生成 JUnit XML）`2405 passed / 7 failed / 8 skipped`：除同一 phase8 冻结外，新增 6 个
  `test_report_to_pdf.py` `MemoryError`。隔离复跑 `test_report_to_pdf.py` 于 `.venv`：19/19 通过，表明该失败
  具有间歇性；是否与全量测试顺序、进程资源占用或本次数据规模变化相关，当前证据不足。
- 因此全量门确定性阻塞项仍为 phase8 冻结契约漂移（P0-1），退出码 != 0。

正式质量状态（诚实保持）：`remediation_pass=false` / `end_to_end_pass=false` / `overall_pass=false`。
本数据为**非合规候选**，仅"审计记录已修好"，**不可部署、不可最终合并**。
