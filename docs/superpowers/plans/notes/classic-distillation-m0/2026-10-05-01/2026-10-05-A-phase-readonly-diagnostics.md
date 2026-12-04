# A 阶段只读诊断记录（2026-10-05）

- 范围：合规路线 A1/A2/A5 的只读盘点。未写任何字节、未改数据/WIP、未提交/推送。
- 依据：用户 2026-10-05 决策（合规路线；参数扩大批准，累计 ≤8,000 调用；经典=RAG 召回语料；方案 B；H5 暂缓）。
- 身份：文档工作区 HEAD `3226bc8bc41c0f0becff8595eb2982eccbd17c3d`（main）。

## A2：`classic_texts_freeze.json` 漂移定位

冻结清单 [classic_texts_freeze.json](file:///g:/project/agent/docs/phase8/marriage-capability/classic_texts_freeze.json) 的 `frozen_commit = a06a3373a9aca926c104534dd0a441e9af0a6fea`。逐文件比对冻结 `blob_sha` 与当前 HEAD 的 blob：

| 文件 | 冻结 blob（a06a3373） | 当前 HEAD blob | 漂移 |
| --- | --- | --- | --- |
| ditiansui/all_rules.json | `df67639d2ffbc1904f7249e1bf6212e0799ff2d8` | `df67639d…` | 否 |
| ditiansui/quarantine_rules.jsonl | `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391`（空 blob） | `e69de29b…` | 否 |
| qiongtongbaojian/all_rules.json | `7325c350fe61a9d8fbe225009c045cd3343c557d` | `dc10d5749821e930a4ccb4af99ed25866094d0c5` | **是** |
| qiongtongbaojian/quarantine_rules.jsonl | `fef8051c76d4f76c4156934abc70df354ca8f3c2` | `e8c7c13e1152206ef406fd6fdfaeebe53a34bfca` | **是** |
| sanmingtonghui/all_rules.json | `74eaaa09b5a7ba8b53d9d83055aa6e1eb454b48e` | `97716ca0455e59167944569380b5fb8c0983ba46` | **是** |
| sanmingtonghui/quarantine_rules.jsonl | `e69de29b…`（空 blob） | `e69de29b…` | 否 |
| zipingzhenquan/all_rules.json | `6ccf684bc1bc393050e5b2d7c95884c324648e42` | `6ccf684b…` | 否 |
| zipingzhenquan/quarantine_rules.jsonl | `e69de29b…`（空 blob） | `e69de29b…` | 否 |

- **结论**：恰 3 处漂移，与 [NON_COMPLIANT_CANDIDATE.md](file:///g:/project/agent/knowledge_base/classic_texts/NON_COMPLIANT_CANDIDATE.md) 的 P0-1 一致（`qiongtongbaojian/all_rules.json`、`qiongtongbaojian/quarantine_rules.jsonl`、`sanmingtonghui/all_rules.json`）。
- 8 个文件的 worktree blob 均等于 HEAD blob，即当前无未提交改动。
- 放行需二选一（均需批准）：更新冻结清单对应 blob SHA，或回退对应数据；随后重跑非 E2E 全量门要求 exit 0。

## A1：预算账本 / 参数协议现状

依据 [api_ledger_audit.json](file:///g:/project/agent/knowledge_base/classic_texts/sanmingtonghui/formal/api_ledger_archive/api_ledger_audit.json)（`audit_type=NON_COMPLIANT_RUNTIME_EVIDENCE`，生成于 2026-08-16）：

- 批准项目上限 `approved_project_cap = 700`；实际在**同一 experiment_id 下轮换了 10 个 project ledger**，cap 依次 700/1500/3000/4000/2000/3000/3000/3000/3000/1000。
- 10 个账本累计预占调用 = 19+3+220+3994+43+937+787+1261+310+183 = **7,757 次**，为批准上限的约 11 倍。
- `run_ledger_count = 399`。
- 定性：该批为绕过预算上限的**非合规运行证据**，本身不可作合规证据。

本轮新决策（登记为协议）：参数扩大批准，**累计 ≤8,000 次调用**，**单一共享累计账本**、禁止轮换账本；该护栏**只约束未来任何新蒸馏运行**，不追溯合规化本批。

## A5：WIP 与保全快照一致性

`git worktree list` 实况：`G:/project/agent-sanming-main`（分支 `task/rail-amendment-1.1`，HEAD `4d61ec218ae0c83019f2458d6f71871e4b5f5d98`）；保全目录 `G:/project/agent-m0-preservation/2026-09-17-01`、恢复目录 `G:/project/agent-m0-recovery/2026-09-17-01` 均存在。

| WIP 文件 | 当前 worktree SHA-256 | 保全快照 SHA-256 | 一致 |
| --- | --- | --- | --- |
| scripts/classic_artifacts.py | `dd8e3137d0eed81b52592029758146fc466980316d843d5559661115839e7ace` | `dd8e3137…` | 是 |
| scripts/generate_quality_report.py | `0e990885128e6b3c0fbc4dfb11f6865805736352220d95f2862c53282111e3be` | `0e990885…` | 是 |
| tests/test_revision_rail.py | `070d8f7cb62a21af58eb575b0ad9c64d071da8480341dc2ba454015442cf7fbf` | `070d8f7c…` | 是 |

- dirty 集合仍为同样 3 个未暂存文件，无新增；与 [preservation-result.json](file:///g:/project/agent/docs/superpowers/plans/notes/classic-distillation-m0/2026-09-17-01/preservation-result.json) 逐字节一致。
- **结论**：M0-A 保全快照至今有效，可作为 M1 的固定输入；不读取浮动磁盘文件。

## 边界与下一步

- 本记录只读取证；未修改冻结清单、账本、WIP、数据或代码；未提交/推送。
- 可无额外授权继续：A5 的 WIP 差异逐项审核准备、A2 的"更新冻结 vs 回退数据"方案对比。
- 需单独授权：A1 新账本落地、A2 冻结变更、A3 归档外置、A 阶段任何模型调用或数据写入。
