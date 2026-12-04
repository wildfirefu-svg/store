# e339 元数据勘误（2026-11-06）

> 依据：`2026-11-06-codex-e339-adjudication.md` §3「e339 元数据勘误」。
> 本文件只负责把**命令 / 退出码 / 范围**对应到已有正确原件；不重跑、不改写任何旧日志、不补造收据。

## 1. 被勘误的表述

执行方在 e339 摘要中写了「六文件 108 项通过」。附件链中能对应到的原件只有一次**四文件**运行，没有该六文件运行的独立日志。因此：

- 「六文件 108 项」不再作为 e339 的已验证事实引用；
- e339 可引用的 pytest 事实仅为：`pytest-q2.log` 与 `collect-summary.json` 记录的**四文件 48 passed / 2.93s、exit 0**；
- 本轮 e340 的**四文件 56 passed**另有原件（`evidence/e340-raw/pytest-q2.log`），属另一次运行，不得与 e339 的原件混引。

## 2. 命令 ↔ 原件对应（均为 e339-raw 内既有文件）

| 命令 | 退出码 | 原件 | 说明 |
|---|---|---|---|
| `python -m pytest tests/test_q2_core_judgment_worklist.py tests/test_q2_packet_audit.py tests/test_q2_core_judgment_score.py tests/test_q2_labeling_worklist.py -q ...` | 0 | `pytest-q2.log`、`collect-summary.json` | 四文件，48 passed / 2.93s |
| `python -m ruff check <5 个 Q2 文件>` | 0 | `ruff.log` | All checks passed |
| `python scripts/q2_core_judgment_score.py --check-only` | **1** | `scorer-check-only.log` | 未填是预期；`rows=200 identity_problems=0 invalid_cells=0 complete=false` |
| `python scripts/q2_packet_audit.py --out …/e339-packet-audit.json` | 0 | `audit.log` | `status=clean`、`overlap_with_datasets=0` |
| `.tmp_q2_packet_diff.py` | 0 | `packet-diff.log` | 新旧包 7 例四柱、1 例日主变化 |

## 3. 已更正的索引字段（e339）

- `verification.scorer_check_only`：原误抄成 pytest 的 `exit_code=0 / "48 passed in 2.93s" / pytest-q2.log`；改为 `exit_code=1`、结果取自 `scorer-check-only.log`、日志指向 `scorer-check-only.log`。
- `verification.packet_audit.log`：原误指向 `pytest-q2.log`；改为 `audit.log`。
- 其余字段未动；`e339-packet-audit.json` 的内容仍代表 e339 那版审计（schema `q2-packet-audit@1`），与 e340 的 `@2` 拒绝门不同，不得混引。

## 4. 未做的事

- 未重跑 e339 的 pytest / ruff / scorer / audit 来「补日志」。
- 未修改 `pytest-q2.log`、`scorer-check-only.log`、`audit.log`、`collect-summary.json` 的字节。
- 未把本次修复（e340）的结果写回 e339 条目。
