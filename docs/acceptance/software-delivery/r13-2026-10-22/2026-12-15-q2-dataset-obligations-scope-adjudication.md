# 2026-12-15 Q2 对照义务集口径裁定：收窄到仓库可得的 3 份语料

- 日期：2026-12-15
- 事项：`proposals/q2-dataset-obligations.json` 声明 17 份 `benchmark/datasets/*.jsonl`，仓库实际只跟踪 3 份，`test_q2_admission_list` 与 `test_q2_labeling_worklist` 共 4 条失败（`not e2e` 全量套仅剩这 4 条）。
- 状态：已按用户指令执行（用户原话 m10793：「推 v1.1 + 修 q2 再推」；方案在上一轮报告中已列明并经用户同意）。
- 依据（2026-12-15 实测）：
  - `benchmark/datasets/*.jsonl` 盘上仅 3 份：`baziqa_contest8_2024_holdout_enriched.jsonl`（399,970 B，40 例，`4294b2ee6aff9144de3fa3a9c8ffe8a66745a3de7f6687baa16fff36e603107b`）、`baziqa_contest8_2025_holdout_enriched.jsonl`（406,475 B，40 例，`775fe054325d9325aa73a897f276f5558e1be21d54f0255baac017d735642213`）、`baziqa_mini_v1.jsonl`（8,958 B，20 例，`7dd7b26c197f93f994131f072e18e87b682c7dbecd095ba5d0563be9b54a2a70`）。
  - 原 17 份声明中有 14 份从未进入 git；`G:/project/BaziQA/data/` 只有原始 `contest8_2021..2025.json`（5 份）与 `celebrity50_zh.json`，14 份 enriched/派生文件既不在仓库也没有可复核的重建路径。强造派生数据只会得到无法复核的新哈希。
  - 原义务集给 2024/2025 enriched 登记的是 CRLF 字节（400,010 / 406,515 B，sha `219460fe…` / `96275b90…`）；仓库按 `.gitattributes` `eol=lf` 检出为 LF（399,970 / 406,475 B），因此即使这 3 份文件也必须按仓库检出字节重登记，否则 `q2_packet_audit` 会因「内容变化」判 unverified。
  - 仓库跟踪的 3 份语料共 100 例、36 位身份，其中 16 位属开发集（holdout200）、剩 20 位候选池；旧口径的 111 位 / 41 / 70 对应完整 17 份 5,196 例。
- 结论：
  1. `proposals/q2-dataset-obligations.json` 的 `files` 只保留仓库可得的 3 份，`sha256`/`bytes`/`cases` 按仓库检出（LF）字节记录；`scope_note` 写明范围与原因，`external_files` 保留原 14 份路径清单。
  2. 不重造、不伪造、不把丢失的数据集哈希改成占位值；不取消 `q2_packet_audit` 的「缺失/多出/内容变化一律 unverified」判据。
  3. `tests/test_q2_labeling_worklist.py` 按仓库跟踪语料断言 36 / 16 / 20 位（原 111 / 41 / 70 的说明保留在注释）。
  4. 审计覆盖面从 17 份 / 5,196 例收窄为 3 份 / 100 例，这是一条已披露的限制；旧 17 份口径与历史数字保留在 `status.md` 历史批次与 `q2-holdout-admission-checklist.md` 中，不回改历史记录。
- 执行与禁止范围：
  - 只动 `proposals/q2-dataset-obligations.json`、`tests/test_q2_labeling_worklist.py`、本裁定文件及相应台账重登。
  - 不修改 `benchmark/datasets/` 下任何数据，不重建 enriched 文件，不改 `scripts/q2_packet_audit.py` / `scripts/q2_admission_list.py` 的审计判据。
- 未决项：
  - 14 份外部语料若日后重新入库，应重新生成义务集并恢复 17 份口径的审计；届时 `test_q2_labeling_worklist.py` 的期望值需同步改回 111 / 41 / 70。
  - 台账重登（`revise_artifact_hashes.py`、`check_doc_state_claims --write`、水位线）与门禁电池见同批 `status.md` 批次小节。
