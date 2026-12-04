# A 项提交清单（四组 + 空白，只读生成）

生成：2026-11-28，e587（Round 291）。依据 `2026-11-28-codex-r289-adjudication.md` 的四组划分。
**本清单不含任何提交动作；`git add`/`commit`/`push` 仍需用户就该次动作明示授权**（AGENTS.md §14）。

## 0. 现场规模

- 已跟踪修改（`M`）：**71**
- 未跟踪（`??`）：**1562** 条 —— 其中 **1195** 条是运行产物/一次性实验文件（§7），**367** 条是真实新增文件

## 1. ① 引擎 / 历法 / 节气表（34 条）

- `bazi_calculator.py` — +412/−98
- `knowledge-base/solar_terms.json` — +1/−1
- `lunar_calendar.py` — +59/−232
- `scripts/fetch_sanming_chapters.py` — +20/−2
- `tests/bazi_snapshot_helper.py` — +17/−3
- `tests/fixtures/bazi_calculator_snapshots/e2e_female_1988.json` — +31/−9
- `tests/fixtures/bazi_calculator_snapshots/e2e_female_2000.json` — +51/−29
- `tests/fixtures/bazi_calculator_snapshots/e2e_male_1993.json` — +31/−9
- `tests/fixtures/bazi_calculator_snapshots/e2e_solar_my.json` — +72/−50
- `tests/fixtures/bazi_calculator_snapshots/e2e_zi_hour.json` — +194/−170
- `tests/fixtures/bazi_calculator_snapshots/regenerate.py` — +8/−2
- `tests/fixtures/bazi_calculator_snapshots/shensha_female_1988.json` — +1/−1
- `tests/fixtures/bazi_calculator_snapshots/shensha_male_1993.json` — +1/−1
- `tests/fixtures/bazi_calculator_snapshots/shensha_solar_my.json` — +1/−1
- `tests/fixtures/bazi_calculator_snapshots/ziwei_male_1993.json` — +1/−1
- `tests/test_bazi_calculator_e2e.py` — +3/−1
- `tests/test_bazi_calculator_location_matching.py` — +1/−1
- `tests/test_bazi_calculator_pillars.py` — +38/−26
- `tests/test_charts.json` — +115/−25
- `analysis_conditions.py` — 未跟踪
- `scripts/crosscheck_hko_online_terms.py` — 未跟踪
- `scripts/generate_solar_terms.py` — 未跟踪
- `scripts/report_solar_term_conflicts.py` — 未跟踪
- `tests/test_bazi_calculator_dayun_birthtime.py` — 未跟踪
- `tests/test_bazi_calculator_hour_candidates.py` — 未跟踪
- `tests/test_bazi_calculator_time_basis.py` — 未跟踪
- `tests/test_bazi_calculator_true_solar_crossday.py` — 未跟踪
- `tests/test_bazi_calculator_zi_hour_rule.py` — 未跟踪
- `tests/test_hko_crosscheck_parser.py` — 未跟踪
- `tests/test_lunar_calendar_backend.py` — 未跟踪
- `tests/test_solar_term_conflicts.py` — 未跟踪
- `tests/test_solar_terms_buffer.py` — 未跟踪
- `tests/test_solar_terms_contract.py` — 未跟踪
- `tests/test_solar_terms_verifier.py` — 未跟踪

`knowledge-base/solar_terms.json` 是本组最大的数据面（HEAD 多为 `[月,日,-1,0,false]`，工作树 `[月,日,时,分,true]`；带核验钟点条目 121 → 4872）。引擎「表优先」起运依赖它，两者必须同批。

## 2. ② API / 存储 / 桌面 / 知识检索（66 条）

- `api_server.py` — +1908/−91
- `auto_analyzer.py` — +5/−0
- `case_index.py` — +112/−11
- `claude_api.py` — +19/−3
- `config.py` — +12/−3
- `data_store.py` — +1179/−32
- `desktop_app.py` — +26/−14
- `hybrid_retrieval.py` — +12/−1
- `knowledge-base/bazi_kb.py` — +193/−18
- `knowledge-base/case_retrieval.py` — +48/−4
- `mcp_server.py` — +123/−18
- `prompt_engine.py` — +5/−0
- `rag_prompt_builder.py` — +13/−5
- `report_to_pdf.py` — +18/−1
- `static/app.js` — +320/−12
- `static/css/panels.css` — +29/−0
- `static/js/api.js` — +3/−1
- `static/js/state.js` — +33/−2
- `static/js/stream.js` — +47/−7
- `static/js/ui.js` — +12/−1
- `templates/index.html` — +30/−3
- `tests/test_api.py` — +16/−9
- `tests/test_claude_api.py` — +3/−3
- `tests/test_data_store.py` — +41/−0
- `tests/test_frontend_assets.py` — +17/−0
- `tests/test_rag_prompt_builder.py` — +5/−4
- `tests/test_rate_limit.py` — +8/−7
- `tests/test_tools.py` — +32/−18
- `analysis_validator.py` — 未跟踪
- `archive_contract.py` — 未跟踪
- `deepseek_profile.py` — 未跟踪
- `rule_registry.py` — 未跟踪
- `static/js/auth.js` — 未跟踪
- `tests/chart_acceptance/` — 未跟踪
- `tests/test_analysis_validation_gate.py` — 未跟踪
- `tests/test_analysis_validator.py` — 未跟踪
- `tests/test_api_paths.py` — 未跟踪
- `tests/test_archive_contract.py` — 未跟踪
- `tests/test_archive_multiprocess.py` — 未跟踪
- `tests/test_archive_reuse.py` — 未跟踪
- `tests/test_archive_single_flight.py` — 未跟踪
- `tests/test_audit_log.py` — 未跟踪
- `tests/test_auth_session_flow.py` — 未跟踪
- `tests/test_backup_restore.py` — 未跟踪
- `tests/test_chart_input_contract.py` — 未跟踪
- `tests/test_chart_versions.py` — 未跟踪
- `tests/test_chart_versions_api.py` — 未跟踪
- `tests/test_chat_fallback.py` — 未跟踪
- `tests/test_desktop_app.py` — 未跟踪
- `tests/test_desktop_app_port_injection.py` — 未跟踪
- `tests/test_export_completeness.py` — 未跟踪
- `tests/test_f11_feedback_archive_scope.py` — 未跟踪
- `tests/test_f1_f11_f7.py` — 未跟踪
- `tests/test_f4_condition_factors.py` — 未跟踪
- `tests/test_f5_archive_followup.py` — 未跟踪
- `tests/test_location_aliases.py` — 未跟踪
- `tests/test_mcp_host.py` — 未跟踪
- `tests/test_mcp_host_binding.py` — 未跟踪
- `tests/test_pdf_inprocess.py` — 未跟踪
- `tests/test_pdf_text_helper.py` — 未跟踪
- `tests/test_r17_read_compat.py` — 未跟踪
- `tests/test_report_archive_link.py` — 未跟踪
- `tests/test_revision_chains.py` — 未跟踪
- `tests/test_revision_publish.py` — 未跟踪
- `tests/test_revision_regenerate.py` — 未跟踪
- `tests/test_user_data.py` — 未跟踪

## 3. ③ 构建定义 / 安装器 / 载荷资源（18 条）

- `app.spec` — +32/−5
- `requirements-dev.txt` — +2/−0
- `requirements.txt` — +0/−3
- `ruff.toml` — +7/−0
- `installer/` — 未跟踪
- `scripts/build_commit_candidates.py` — 未跟踪
- `scripts/build_identity_manifest.py` — 未跟踪
- `scripts/check_build_preflight.py` — 未跟踪
- `scripts/check_packaging_inputs.py` — 未跟踪
- `scripts/check_payload_modules.py` — 未跟踪
- `tests/test_build_installer_single_shot.py` — 未跟踪
- `tests/test_build_preflight.py` — 未跟踪
- `tests/test_installer_t8_prerequisites.py` — 未跟踪
- `tests/test_packaging_inputs.py` — 未跟踪
- `tests/test_payload_inventory.py` — 未跟踪
- `tests/test_payload_modules.py` — 未跟踪
- `tests/test_rebuild_readiness.py` — 未跟踪
- `tests/test_release_manifest_gate.py` — 未跟踪

`app.spec` 相对 HEAD **+30/−5**：`pathex` 增 `knowledge-base/`、`hiddenimports` 增 7 个模块与 matplotlib/numpy、`datas` 增 `tests/benchmark_charts`。r130 即用它构建，缺它无法重建等价载荷。

## 4. ④ 验收台账与用户文档（151 条，**最后提交**）

- `.env.example` — +64/−10
- `AGENTS.md` — +74/−21
- `README.md` — +13/−1
- `docs/SYSTEM_ARCHITECTURE.md` — +1/−1
- `docs/acceptance/` — 未跟踪
- `docs/distillation-line-board.html` — 未跟踪
- `docs/user/` — 未跟踪
- `scripts/check_adjudication_request_facts.py` — 未跟踪
- `scripts/check_affected_tests_map.py` — 未跟踪
- `scripts/check_api_route_inventory.py` — 未跟踪
- `scripts/check_ci_lint_scope.py` — 未跟踪
- `scripts/check_ci_steps.py` — 未跟踪
- `scripts/check_citation_integrity.py` — 未跟踪
- `scripts/check_delivery_checklist.py` — 未跟踪
- `scripts/check_doc_citations.py` — 未跟踪
- `scripts/check_doc_identity.py` — 未跟踪
- `scripts/check_doc_state_claims.py` — 未跟踪
- `scripts/check_entry_point_coverage.py` — 未跟踪
- `scripts/check_env_contract.py` — 未跟踪
- `scripts/check_env_defaults.py` — 未跟踪
- `scripts/check_env_docs.py` — 未跟踪
- `scripts/check_evidence_citations.py` — 未跟踪
- `scripts/check_f_completion_matrix.py` — 未跟踪
- `scripts/check_gate_claim_consistency.py` — 未跟踪
- `scripts/check_goal11_matrix.py` — 未跟踪
- `scripts/check_goal11_requirements.py` — 未跟踪
- `scripts/check_goal11_status_consistency.py` — 未跟踪
- `scripts/check_identity_manifest.py` — 未跟踪
- ……另 123 条同类（`docs/acceptance/**`、`scripts/check_*.py`、`tests/test_check_*.py`），规则见 §8

## 5. 跨组依赖（决定提交顺序）

1. **①→②**：`lunar_calendar.py`/`bazi_calculator.py` 的表优先逻辑与 `solar_terms.json` 是一个机制的两半；只提交一半，全量套件会在中间态变红。
2. **③ 在 ①② 之后**：`app.spec` 的 `hiddenimports`/`datas` 指向 ② 改过的 `knowledge-base/` 模块与 ① 的数据；先提交 ③，构建会失败。
3. **④ 最后**：台账 500+ 条 artifact 哈希锚定源码与文档，任何代码改动都会让它们失配；④ 提交后必须再跑 `revise` + 电池。
4. **构建**：①②③ 落库后 `python -m PyInstaller app.spec` → `build_installer.py` → 实机；R-16 闸门要求载荷新于运行时源码。

## 6. 尚未归入任何一组（169 条，按目录聚合）

| 位置 | 条数 | 例子 |
|---|---|---|
| `tests/` | 69 | `tests/_pdf_text.py` |
| `docs/` | 45 | `docs/handoffs/` |
| `scripts/` | 44 | `scripts/affected_tests.py` |
| `benchmark/` | 7 | `benchmark/phase3.py` |
| `knowledge-base/` | 2 | `knowledge-base/_test_bazi_kb.db.cli-shm` |
| `experiments/` | 1 | `experiments/` |
| `proposals/` | 1 | `proposals/` |

这些在裁定四组里没有对应项：`benchmark/`（评测脚本与报告生成）、`docs/superpowers/`（specs/plans）、`docs/handoffs/`、`docs/phase8/`、`experiments/`、`proposals/`，以及 `tests/` 下 69 个早期新增测试（属于哪一组取决于它测的是哪一层）。要并入 ③/④ 还是单列，需要一句话。

## 7. 明确排除（不要 `git add -A`）

- 运行产物与一次性文件 **1195** 条：`report_*.pdf`、`tmp*`、`e1xx_*`/`probe_*`/`neg_*`/`diag*` 实验目录、`pytest-of-Administrator/`、`.tmp*/`、`build/`、`dist/`、`knowledge-base/_test_*.db*`、根目录一次性脚本与 `test_*.json` 探针输入
- 30 个被 `icacls /deny` 锁死的目录（清理与本次提交解耦，仍需授权）

## 8. 归类规则（可复核，不靠逐条手点）

1. `scripts/check_*.py` / `scripts/probe_*.py` / `scripts/verify_*.py` / `run_gate_battery` / `revise_artifact_hashes` / `refresh_rolling_hashes` → ④
2. `tests/test_check_*`、`test_probe_*`、`test_stability_*`、`test_doc_*`、`test_gate_battery` 等验收工具测试 → ④
3. `tests/test_<模块>.py` 跟随被它测的模块 → ① 或 ②
4. `knowledge-base/*.py` → ②（检索行为），`knowledge-base/solar_terms.json` → ①（历法数据）

## 9. 边界

- 归类是路径规则 + 人工核对；§6 的空白是裁定的空白，不是我的判断。
- 未运行构建、未改 `.gitignore`、未暂存任何文件。
