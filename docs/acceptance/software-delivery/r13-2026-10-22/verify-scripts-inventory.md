# `verify_*.py` 清单与归类（e465 起由门维护）

**这是什么**：`scripts/` 下每个 `verify_*.py` 校核脚本的去处。存在理由很直接——`verify_release_manifest.py` 曾经是 P11 要求「构建后必须跑」的核对器，却从未进过门禁电池，于是载荷漂移到 263 MB / 5,677 文件、并且早于源码，都没人报警；`verify_spec_closure.py`（PyInstaller hiddenimports 闭包）同样从未被任何自动化跑过。**脚本存在 ≠ 有人在跑它。**

**三种归类**

- `battery`：每轮门禁电池都会跑（`scripts/run_gate_battery.py` 的 `GATES`）。
- `manual`：手动/按需的命令入口，必须在 `AGENTS.md` §9 或验收 runbook 里被点名——否则「手动步骤」只是传说。
- `on-demand`：需要外部输入或凭据（载荷、内核文件、基准数据、安装器），写明需要什么才会跑。

| 脚本 | 归类 | 说明 |
|---|---|---|
| scripts/verify_smoke.py | manual | `AGENTS.md` §9 与 runbook 的点名入口；`run_verified_evidence_pack.py` 会调用，电池不逐轮跑（每轮跑会让 smoke 与全量套件重复） |
| scripts/verify_ci.py | manual | `AGENTS.md` §9 点名；校验 CI 工作流结构，不是产品行为，故不进电池 |
| scripts/verify_runtime.py | manual | `AGENTS.md` §9 点名；会真起 `api_server.py` 并打 `/api/health`，属端到端冒烟，电池保持离线 |
| scripts/verify_quickstart_flow.py | manual | runbook §63 起多轮登记；真起服务跑完整用户流程，约 1 分钟，电池保持离线 |
| scripts/verify_sse_stream.py | manual | runbook §83；产物 `evidence/e461-raw/sse-stream.json` 由第 33 道门 `check_sse_evidence_binding.py` 绑定，故不必逐轮重跑 |
| scripts/verify_release_manifest.py | battery | 电池 known-fail:R-36（载荷早于源码 / 清单与实测不符），R-36 未结案前按设计 FAIL |
| scripts/verify_spec_closure.py | battery | PyInstaller `hiddenimports` 闭包（动态导入模块是否被 app.spec 声明）；离线、亚秒级，2026-11-19 起进电池 |
| scripts/verify_suite_coverage.py | on-demand | 需要一份 `pytest --junitxml` 产物与 `--require` 的测试文件清单；用于 R-33 的三次干净全量收口，逐次跑一次（示例：`scripts/verify_suite_coverage.py --junit <xml> --require tests/test_fetch_sanming_chapters.py`）。本轮首次收据见 `evidence/e554-raw/coverage-r33.txt` |
| scripts/verify_solar_terms_independent.py | on-demand | 需要 skyfield + JPL DE440s 内核（离线重算 4872 项节气），单次分钟级；D09/R2 独立验收轨，仅在该轨复核时跑 |
| scripts/verify_report_quality_gate.py | on-demand | 需要一份 JSONL（每行 `chart` + `report_text`）作为输入；报告质量批次验收时跑 |
| scripts/verify_final_anchor.py | on-demand | 需要 stage-8 收据（`classic_artifacts` 的 final-anchor receipt）与环境变量输入；收据未产生时无法跑 |
| scripts/verify_baziqa_stage1_gate.py | on-demand | 需要 BaziQA 基准输入与阶段参数（`--stage` 等）；评测批次跑，不是产品门 |
| scripts/verify_chart_acceptance.py | on-demand | Phase 3 排盘验收 runner：需 L1 锚点与 L2 参考案例全量数据，默认 full 口径，分钟级 |
| scripts/verify_candidate_runtime.py | on-demand | 需要候选 exe 载荷；重建候选后才跑（r135 §4 运行时鉴权复验） |
| scripts/verify_release_candidate.py | on-demand | 需要重建后的候选载荷；按序汇总 manifest / 鉴权 / 泄漏 / 身份四项 |
| scripts/verify_payload_auth_fix.py | on-demand | 需要已发布载荷（解 PyInstaller 归档看常量与符号），载荷重建后跑 |
| scripts/verify_upgrade_r126_r128.py | on-demand | 需要 r126 与 r128 两个安装器；升级路径验证，待 F 项授权后才有意义 |
| scripts/verify_skill_sync.py | manual | `AGENTS.md` §10 点名；校验 `.qoder/skills` 与 `.reasonix/skills` 镜像一致，与产品交付无关 |

## 边界

- 本表只回答「谁在跑、为什么不跑」，**不**回答「跑过了没有」——`battery` 行的结果看电池输出，`manual` / `on-demand` 行的结果看对应证据文件（如 `evidence/e461-raw/sse-stream.json`、runbook 里登记的批次）。
- 新增一个 `verify_*.py` 而不归类，门会 FAIL；把归类写成 `battery` 但没真进 `GATES`，门也会 FAIL。

