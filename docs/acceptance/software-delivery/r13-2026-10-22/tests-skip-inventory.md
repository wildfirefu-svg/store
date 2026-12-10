# `tests/` 跳过点清单（e481，2026-11-21）

**为什么有这份文件**：`pytest.skip` 不报错——测试从「没通过」变成「没测」，报告里的 skips 数字没人看。
e480 那四条 PDF 断言就是这么消失的（「本机有 pdftotext 才跑」，机器一直没有）。清掉那四条后 `tests/` 还有
25 处跳过点，没有任何门看着它们。这份清单逐条交代：**跳过条件、被跳过的义务、还有没有别处覆盖**。

**维护规则**：新增/删除跳过点必须同步本文件，`scripts/check_skip_inventory.py`（第 46 道门）双向核对。
`替代覆盖` 为 `无` 的行必须在「残留」列点名一个**仍 open** 的残留；`N/A：<理由>` 表示该前提在本机恒不成立
（Windows-only、依赖已装等），必须写清理由。**想看真实风险就 `grep '| 无 |'`**。

| 位置 | 跳过条件 | 被跳过的义务 | 替代覆盖 | 残留 |
|---|---|---|---|---|
| `tests/test_a_track_safety.py::test_prepare_base_rejects_junction` | `mklink /J` 也不可用（极端环境兜底；本机 e495 实测可用，e496 记录通过） | A 轨准备阶段拒绝把 junction 当作 base 路径（路径逃逸守卫的运行时证据） | e496 | - |
| `tests/test_a_track_safety.py::test_resolve_out_rejects_junction_escape` | `mklink /J` 也不可用（极端环境兜底；本机 e495 实测可用，e496 记录通过） | `resolve_out` 拒绝穿过 junction 写到受保护目录之外 | e496 | - |
| `tests/test_bazi_calculator_shensha.py::test_sanhe_by_year_branch` | 该参数化用例里「紫微」只以日支为参考（`scope == 'day_only'`） | 紫微神煞按年支取象——口径上不适用（源码注释已声明只用日支） | tests/test_bazi_calculator_shensha.py | - |
| `tests/test_desktop_pdf_and_ui_workbench.py::test_strip_machine_json_behavior_with_node` | `shutil.which("node")` 为空（本机未装 node 时跳过） | 流式/历史文本剥离机读 srp JSON 的行为级核验（`stripMachineJson`：围栏/裸/未闭合流式围栏三类形态、普通代码围栏不受影响） | e709 | - |
| `tests/test_desktop_pdf_and_ui_workbench.py::test_strip_machine_json_behavior_with_node#2` | .venv python 派生 node.exe 被沙箱拦截（0xC0000142；本机真实可触发） | 同上（同一用例的第二个跳过点） | e709 | - |
| `tests/test_f1_f11_f7.py::test_f7_pdf_cover_has_archive_metadata` | `pdftotext` 与 `pypdf` 都不可用 | PDF 封面含档案元数据（档案后缀、「命盘 v1」） | tests/_pdf_text.py | - |
| `tests/test_f_completion_matrix.py::test_resolved_outside_tests_rejected` | 既不能建符号链接也不能建 junction（极端环境兜底；本机改走 junction，e496 实测通过） | F 矩阵里「已被测试覆盖」的声明必须能指到真实测试（含符号链接解析的拒绝路径） | e496 | - |
| `tests/test_hybrid_dense_influence.py::test_dense_backend_changes_option_evidence` | `holdout` 或语料缺失（且该用例本身是 `xfail(strict)`，理由 R-21） | 稠密分支影响最终证据排序（混合检索是否真的改变结果） | 无 | R-21 |
| `tests/test_m1_delivery_flow.py::test_m1_cross_entry_single_published_archive` | `pdftotext` 与 `pypdf` 都不可用 | M1 交付流里 PDF 正文与已发布档案一致 | tests/_pdf_text.py | - |
| `tests/test_p05_theme_conflicts.py::test_pdf_cover_renders_conflict_note` | `fpdf` 不可导入（`pytest.importorskip`） | 报告生成能力本身（缺 fpdf2 时其余 PDF 断言都无从谈起） | tests/_pdf_text.py | - |
| `tests/test_p05_theme_conflicts.py::test_pdf_cover_renders_conflict_note#2` | `pdftotext` 与 `pypdf` 都不可用 | 报告正文渲染流派冲突备注（「流派冲突」「并列保留」） | tests/_pdf_text.py | - |
| `tests/test_p08_archive_viewer.py::test_page_report_and_pdf_read_archive_conclusions` | `pdftotext` 与 `pypdf` 都不可用 | 档案查看器导出 PDF 的正文与结构化结论一致 | tests/_pdf_text.py | - |
| `tests/test_payload_modules.py::test_real_payloads_give_a_verdict` | 目标载荷不存在时跳过（当前 `dist/XuanJiZi/XuanJiZi.exe` 在盘上，本机不再跳过；载荷存在时由本用例自身执行） | 真实打包载荷能被模块自检脚本给出结论 | tests/test_payload_modules.py | - |
| `tests/test_pdf_text_helper.py::_make_pdf` | `fpdf` 不可导入（`pytest.importorskip`） | PDF 抽取守门测试需要一个真实 PDF；缺 fpdf2 时退化为跳过 | N/A：fpdf2 在 requirements.txt 且本机已安装，该分支不触发 | - |
| `tests/test_phase2_v1_hardening.py::test_pdf_temp_dir_avoids_process_cwd` | `fastapi` 不可导入（`pytest.importorskip`） | PDF 临时产物隔离（R-84）里「临时目录不落在进程 CWD」这条断言 | N/A：fastapi 在 requirements.txt 且本机已安装，该分支不触发 | - |
| `tests/test_phase2_v1_hardening.py::test_pdf_temp_dir_avoids_process_cwd#2` | `api_server` 导入不可用（环境缺依赖） | 同上：`api_server._pdf_temp_dir()` 指向用户数据目录 | N/A：api_server 的依赖齐全时该分支不触发（本机齐全） | - |
| `tests/test_phase2_v1_hardening.py::test_case_retrieval_degrades_offline_without_local_model` | `case_retrieval` 依赖不可用（缺 chroma / sentence-transformers） | 离线且无本地权重时案例检索在 60 s 内有界退化为 `simple_match`（R-76） | N/A：上述依赖在 requirements.txt 且本机已安装，该分支不触发 | - |
| `tests/test_phase6_6d_runner.py::test_prompt_diff_only_in_temporal_block` | 冻结数据集里找不到 `ROUTED_WITHOUT_TARGETS` 案例 | 时间路由开启/关闭时提示词差异只落在时间块内 | 无 | R-43 |
| `tests/test_phase6_6d_runner.py::test_detail_sha_on_routed_is_actual_context_sha` | 冻结数据集里找不到 `ROUTED_WITH_TARGETS` 案例 | `detail.jsonl` 里的 sha 等于实际上下文 sha | 无 | R-43 |
| `tests/test_phase6_6d_runner.py::test_runtime_target_years_match_frozen_manifest` | 冻结数据集里找不到 `ROUTED_WITH_TARGETS` 案例 | 运行时目标年份与冻结清单一致 | 无 | R-43 |
| `tests/test_phase6_6d_runner.py::test_prompt_uses_frozen_target_years_not_reextracted` | 冻结数据集里找不到带 `target_years` 的 `ROUTED_WITH_TARGETS` 案例 | 提示词使用冻结目标年份，不重新抽取 | 无 | R-43 |
| `tests/test_phase6_6d_runner.py::test_prompt_uses_frozen_target_years_with_conflict` | 冻结数据集里找不到带 `target_years` 且存在冲突的案例 | 存在冲突时提示词仍使用冻结目标年份 | 无 | R-43 |
| `tests/test_q1_input_domain_guards.py::test_mcp_paipan_rejects_out_of_domain_year` | `mcp` 包未安装 | MCP 侧排盘工具拒绝超出域范围的年份 | N/A：`mcp` 已随依赖安装（实测 2.8.7），该分支不触发 | - |
| `tests/test_q1_input_domain_guards.py::test_mcp_paipan_rejects_impossible_date_and_clock` | `mcp` 包未安装 | MCP 侧排盘工具拒绝不可能存在的日期/时辰 | N/A：`mcp` 已随依赖安装（实测 2.8.7），该分支不触发 | - |
| `tests/test_r26_chapter_split_audit.py::test_real_repository_report_shape` | 审计提案 `proposals/r26-chapter-split-audit.json` 尚未生成 | 已提交审计报告的字段形状与文档引用一致 | 无 | R-26 |
| `tests/test_two_stage_reasoning.py::test_four_unanimous_wrong_cases_trigger` | 数据集文件不存在（外部基准输入，不在仓库内） | 四例一致错误的触发路径 | 无 | R-P07-2 |
| `tests/test_user_data.py::_windows_only` | `os.name != 'nt'`（用户库默认路径仅 Windows 生效） | 非 Windows 上的用户库默认路径 | N/A：本机 `os.name == 'nt'`，该分支不触发 | - |
| `tests/test_verify_candidate_runtime.py::test_job_object_really_kills_descendants` | Job Object 语义只在 Windows 上存在 | Windows Job Object 真的杀掉子进程树 | N/A：本机是 Windows，该用例会真跑（跳过分支不触发） | - |
| `tests/test_r72_benchmark_resources.py::_first_chart` | 仓库内没有 `tests/benchmark_charts/` 基准盘 | 案例检索的排序与基准盘解析；缺盘时该用例跳过 | N/A：基准盘在仓库内（52 文件），该分支本机不触发 | - |

## 这份门能证明什么、不能证明什么

- **能**：每个跳过点都有人交代过它跳的是什么、还有没有别处覆盖；新增跳过点若不同步清单会立刻 FAIL。
- **不能**：不判断某个跳过是否**正当**（环境无权限、数据未生成、功能未接线都可能合理），也不判断
  `替代覆盖` 的说法是否属实——那由独立审核抽查。它只是把「静默少测」变成「显式记账」。
- 统计口径：`sites` 是 `tests/` 里 `pytest.skip`/`pytest.importorskip` 的调用点数量（同一函数多个点加 `#2`）；
  `no_alternative` 是没有别处覆盖、只能挂残留的行数；`not_applicable` 是本机恒不触发的行数。
