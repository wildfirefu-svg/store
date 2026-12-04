# F1–F11 完成矩阵（首版功能验收）

> 依据：[`2026-10-21-mvp-scope-and-acceptance.md`](../../../superpowers/specs/2026-10-21-mvp-scope-and-acceptance.md) §F1–F11 的验收判据与反例。
> 本表只记录**可从测试与证据核到**的状态；`已有` 表示验收判据在自动化层面成立，`部分` 表示主干在但判据未全数覆盖，`缺失` 表示没有对应实现或验证。
> 结构由 `scripts/check_f_completion_matrix.py` 机器核对（行数/状态词/证据可解析），**不判语义是否达标**。

## 0. 口径

- 状态词：`已有` / `部分` / `缺失`，三者合计须等于行数 11；状态词严格匹配（`已有待判定` 这类带后缀写法判非法）。
- `已有` 必须引用至少一个真实存在的测试**文件**（目录、`..` 跳转、解析后不在 `tests/` 内的路径都判非法）；`部分` / `缺失` 必须写出缺口。
- 引用的证据 id 可写 `evidence/eNNN` 或裸 `eNNN`，两者都必须在运行台账里存在。
- 本表是**执行方自查**，不构成验收；F1–F11 的最终判定权在独立审核与用户验收。

| # | 功能 | 状态 | 可核证据 | 缺口 / 说明 |
| --- | --- | --- | --- | --- |
| F1 | 排盘（公历/农历、真太阳时、候选命盘） | 部分 | `tests/test_f1_f11_f7.py`、`tests/test_bazi_calculator_time_basis.py`、`evidence/e103` | 计算版本号与历法后端已随盘持久化；**节气边界与独立参考的一致性**仍为六条官方日期 `PENDING_SOURCE_REVIEW`，既有超差门只在源码层成立、未跨机器逐字节比对 |
| F2 | 命主与命盘保存（改资料生成新版本） | 已有 | `tests/test_chart_versions.py`、`tests/test_chart_versions_api.py` | 旧版本可原样读出；独立命盘版本对比 UI 未实现（见 decisions 2026-10-23 F2 展示口径） |
| F3 | 本地预分析（旺衰/格局/用神结构化结论） | 部分 | `tests/test_rule_evidence.py`、`tests/test_q5_core_content_consistency.py` | 确定性计算与规则证据可测；「先校验再发布」的逐条判断状态流未按 F3 判据逐项验收 |
| F4 | 同条件复用（第二次直接读档案，不再请求模型） | 已有 | `tests/test_archive_reuse.py`、`tests/test_archive_single_flight.py`、`tests/test_f4_condition_factors.py`（e445） | 复用链路与单飞已验证；A–H 八组逐因子断言已补（25 个字段各变一次必须换 key、`CALC_PROFILE` 与验证策略升级必须换 key、问句空白/同义词归一保持同 key）；仍未证明：同义词表覆盖全部口语说法、跨版本因子演化的复核 |
| F5 | 追问对话（锚定已发布档案版本） | 部分 | `tests/test_f5_archive_followup.py`、`tests/test_stability_s2.py::test_s2_synonym_reverse_negation_and_topic_change_are_distinct_conditions`（相邻证据） | `/api/chat/stream` 已支持可选 `archive_id` 锚：`tests/test_f5_archive_followup.py` 经真实入口用三种问法追问，断言同一声明档案、冻结旺衰/格局不变、矛盾正文产生 `frozen_core_conflict` 而非新结论、旧档案不变且不新增正式档案；未知/跨命主/非发布/非聊天类/无冻结结构的锚均拒绝。缺口：前端只有 `static/js/api.js` 透传参数，**没有选择档案锚的交互**，真实用户路径端到端未验；真实模型下的冲突呈现未做真调用验证
| F6 | 分析档案（版本、依据、修订原因可见） | 已有 | `tests/test_revision_publish.py`、`tests/test_revision_regenerate.py`、`tests/test_archive_contract.py` | 状态机与修订链有测试；跨版本 diff 的展示粒度未单独验收 |
| F7 | PDF 导出（同版本一致、封面与排盘设置一致） | 部分 | `tests/test_f1_f11_f7.py`、`tests/test_report_to_pdf.py`、`tests/test_stability_s10_export.py::test_s10_pdf_body_bound_to_frozen_archive` | 正文文本层比对已成立（S10 从两份 PDF 提取文本断言相等，并核报告章节、档案身份与冻结格局/旺衰）；待补的是封面历法、真太阳时、地点与排盘设置一致 |
| F8 | 历史记录（正式/候选/已废止可区分） | 部分 | `tests/test_p08_archive_viewer.py`、`tests/test_chart_versions_api.py` | 版本列表与状态字段在；打开历史项时按当时版本内容展示只做了接口层断言，UI 未验 |
| F9 | 不确定性呈现（分歧持续显示） | 部分 | `tests/test_f1_f11_f7.py`、`tests/test_rule_evidence.py` | 资料降级与反证字段在；「临界盘在所有入口持续显示存在分歧」缺多入口一致性用例 |
| F10 | 故障降级（明确标注、产物不入正式档案） | 部分 | `tests/test_f1_f11_f7.py`、`tests/test_archive_contract.py`、`tests/test_stability_s5.py::test_s5_upstream_error_does_not_publish` | 模型流报错后无正式档案、警告进入流已验（S5）；端到端缺口是真正送出本地预分析的降级支路、入库状态与实际界面标注 |
| F11 | 反馈（准/不准，绑定具体判断） | 部分 | `tests/test_feedback_analysis.py`、`tests/test_f1_f11_f7.py`、`tests/test_f11_feedback_archive_scope.py`（e446） | 反馈回出档案 ID、拒绝不存在档案、保存 `dimension`/`judgment_text` 已测；`archive_id` 命盘归属已校验（e459 结案 R-31：跨盘 409 不落库、缺 `chart_id` 409、同盘接受，strict xfail 已转正例）；**回读能否定位到该版本的具体判断仍未证明**（仍记「部分」的原因） |
