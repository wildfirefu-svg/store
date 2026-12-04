# F1–F11 完成矩阵（首版功能验收）

> 依据：[`2026-10-21-mvp-scope-and-acceptance.md`](../../../superpowers/specs/2026-10-21-mvp-scope-and-acceptance.md) §F1–F11 的验收判据与反例。
> 本表只记录**可从测试与证据核到**的状态；`已有` 表示验收判据在自动化层面成立，`部分` 表示主干在但判据未全数覆盖，`缺失` 表示没有对应实现或验证。
> 结构由 `scripts/check_f_completion_matrix.py` 机器核对（行数/状态词/证据可解析），**不判语义是否达标**。

## 0. 口径

- 状态词：`已有` / `部分` / `缺失`，三者合计须等于行数 11。
- `已有` 必须引用至少一个真实存在的测试文件；`部分` / `缺失` 必须写出缺口。
- 引用的 `eNNN` 必须是运行台账里存在的证据 id。
- 本表是**执行方自查**，不构成验收；F1–F11 的最终判定权在独立审核与用户验收。

| # | 功能 | 状态 | 可核证据 | 缺口 / 说明 |
| --- | --- | --- | --- | --- |
| F1 | 排盘（公历/农历、真太阳时、候选命盘） | 部分 | `tests/test_f1_f11_f7.py`、`tests/test_bazi_calculator_time_basis.py`、`evidence/e103` | 计算版本号与历法后端已随盘持久化；**节气边界与独立参考的一致性**仍为六条官方日期 `PENDING_SOURCE_REVIEW`，跨机器逐字节比对未做 |
| F2 | 命主与命盘保存（改资料生成新版本） | 已有待判定 | `tests/test_chart_versions.py`、`tests/test_chart_versions_api.py` | 旧版本可原样读出；独立命盘版本对比 UI 未实现（见 decisions 2026-10-23 F2 展示口径） |
| F3 | 本地预分析（旺衰/格局/用神结构化结论） | 部分 | `tests/test_rule_evidence.py`、`tests/test_q5_core_content_consistency.py` | 确定性计算与规则证据可测；「先校验再发布」的逐条判断状态流未按 F3 判据逐项验收 |
| F4 | 同条件复用（第二次直接读档案，不再请求模型） | 已有 | `tests/test_archive_reuse.py`、`tests/test_archive_single_flight.py` | 复用链路与单飞已验证；缓存键「含全因子」仅有分项测试，未做一次性全因子断言 |
| F5 | 追问对话（锚定已发布档案版本） | 缺失 | — | 没有断言「追问引用同一档案版本、换问法不引起旺衰/格局翻转」的测试；当前只有通用聊天流测试 |
| F6 | 分析档案（版本、依据、修订原因可见） | 已有 | `tests/test_revision_publish.py`、`tests/test_revision_regenerate.py`、`tests/test_archive_contract.py` | 状态机与修订链有测试；跨版本 diff 的展示粒度未单独验收 |
| F7 | PDF 导出（同版本一致、封面与排盘设置一致） | 部分 | `tests/test_f1_f11_f7.py`、`tests/test_report_to_pdf.py` | 封面元数据与档案绑定已验证；「同版本重复导出逐字一致」依赖 S10 导出用例，未做正文文本层比对 |
| F8 | 历史记录（正式/候选/已废止可区分） | 部分 | `tests/test_p08_archive_viewer.py`、`tests/test_chart_versions_api.py` | 版本列表与状态字段在；打开历史项时按当时版本内容展示只做了接口层断言，UI 未验 |
| F9 | 不确定性呈现（分歧持续显示） | 部分 | `tests/test_f1_f11_f7.py`、`tests/test_rule_evidence.py` | 资料降级与反证字段在；「临界盘在所有入口持续显示存在分歧」缺多入口一致性用例 |
| F10 | 故障降级（明确标注、产物不入正式档案） | 部分 | `tests/test_f1_f11_f7.py`、`tests/test_archive_contract.py` | 降级标记与状态机在；断网场景下「降级产物入库状态 ≠ 正式分析」缺端到端用例 |
| F11 | 反馈（准/不准，绑定具体判断） | 已有 | `tests/test_feedback_analysis.py`、`tests/test_f1_f11_f7.py` | 反馈绑定 `archive_id` 与档案版本；判断粒度（哪一条核心判断被反馈）未细化 |
