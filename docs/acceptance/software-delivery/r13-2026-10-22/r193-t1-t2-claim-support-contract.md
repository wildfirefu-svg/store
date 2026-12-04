# R193 T1/T2 结构化 claim 支撑门：契约差异与实现记录

- 裁定依据：`docs/acceptance/software-delivery/r13-2026-10-22/2026-11-03-codex-r193-adjudication.md` §2（T1/T2）
- 实现日期：2026-11-03
- 范围：`analysis_validator.py`、`analysis_conditions.py`、`api_server.py`、`tests/test_s9_claim_support.py`（不涉及 knowledge-base / benchmark / case_db）

## 1. 契约差异（旧 → 新）

| 项 | 旧行为 | 新行为 |
| --- | --- | --- |
| 检索状态 | 只冻结到 `knowledge_retrieval`，validator 不感知状态；缺失即等同可用 | `validate_candidate(..., retrieval_state=)`；状态枚举 `ok/empty/failed/conflicting/unknown`，缺失/非法 → `unknown`；非 `ok` 时外部引文不得作确定性支撑 |
| 引文背书 | 全部 evidence 拼成一个 corpus 做逐字匹配，任意来源可交叉背书 | 引文逐字匹配限定在其同句最近引用标记（`【kb:…】`）所指来源内；跨来源即 `citation_source_mismatch` |
| claim 集合 | 无 | 冻结进 `structured_json['claims']`：`claim_id/subject/predicate/value/polarity/support_status/basis/scope/chart_facts/rule_id/rule_version/evidence[{id,version,span}]/offset/review_required` |
| 支撑判定 | 只按启发式码（旺衰翻转等），无法表达「引文不支撑该断言」 | 新增可机核判定：真实但无关引文 → `claim_support_missing`；同词反向 → `claim_support_counter_evidence`；无本地依据的确定断言 → `claim_support_unverified`；检索不可用 → `external_evidence_unavailable` |
| 修订发布 | `_publish_revision_archive` 不传 evidence/retrieval，跳过引用校验（residue R-24） | 从基础档案冻结的 `evidence_snapshot` 还原证据对与检索状态，走同一支撑门；旧档案无快照 → 空证据 + `unknown`（fail-closed） |
| 条件身份 | `E_prompt_model` 无验证策略 | `E_prompt_model.validation_strategy = 'claim-support-v1'`；修订路径经 `apply_validation_strategy` 升级后重算 key |
| 复用守卫 | 同条件已发布档案直接复用 | 仅当档案冻结的策略版本等于当前版本才复用；旧策略档案可读/可导出，但不被当前入口当作新策略已验证结果 |
| evidence 冻结 | local_rule / knowledge_retrieval / rule_set | 追加 `evidence_snapshot{retrieval, items[{id,text,version}]}` 与 `validation_strategy{version, retrieval_state}` |

## 2. 调用契约

```python
analysis_validator.validate_candidate(
    text, *, chart=None, conclusions=None,
    evidence=None,               # [(id, text[, version])] | [{'id','text','version'}]
    retrieval_state=None,        # 'ok'|'empty'|'failed'|'conflicting'|'unknown'；None → 'unknown'
) -> ValidationResult             # 新增 .claims；to_dict() 含 claims/checks/blocking_codes
```

- 无 `conclusions`（仅命盘）的 legacy 调用：文本 claim 记为 `review_required`，不产生 `claim_support_unverified`（保持既有单测语义）。
- `evidence is None`：跳过来源绑定（`checks['citation_binding']='skipped'`），兼容仅校验正文/结论的旧调用。
- 新增 blocking 码：`claim_support_unverified`、`claim_support_missing`、`claim_support_counter_evidence`、`citation_source_mismatch`、`external_evidence_unavailable`。既有码全部保留；已被既有码阻断的 claim 不再追加支撑类码（拒绝原因保持精确）。

## 3. 产品路径落点

- `api_server._publish_archive`：先归一证据对与检索状态 → 追加 `evidence_snapshot`/`validation_strategy` → 调 `validate_candidate(retrieval_state=…)` → `structured['claims']/['validation']` → 保存候选 → 失败迁移 `failed` 并抛 `ValidationRejected`（事件顺序与审计不变）。
- `api_server._publish_revision_archive`：`_frozen_evidence_from_archive(base)` 取快照 → 同一 `_publish_archive`。
- `api_server._revision_condition`：`apply_validation_strategy` + 冻结快照的 `D_knowledge.retrieval_state/evidence_sha256` 覆盖后重算条件 key。
- `chat_stream` 两处复用分支：要求 `_archive_validation_strategy(archive) == VALIDATION_STRATEGY_VERSION`。
- `analysis_conditions.build_condition_factors`：`E_prompt_model.validation_strategy`。

## 4. 残余边界（如实登记，未在本实现内闭合）

1. **无引用标记的引文**（`「…」` 但同句没有 `【kb:…】`）：仍做 legacy 全语料逐字检查（`citation_misquote`），但记 `citation_unbound` 警告且**不作 claim 支持**。这类引文没有来源归属，产品未强制模型必须标注引用 ID——若要彻底消除 corpus 交叉检查，需要在提示/协议层强制引用 ID（未做）。
2. **`conflicting` 检索状态由调用方冻结**：当前 chat 检索路径只产出 `ok/empty/failed`；validator 已能对 `conflicting` 阻断，但产品尚未实现「检索结果互相冲突」的判定逻辑。调用方传入 `conflicting` 时行为已覆盖（validator 级测试）。
3. **自由文本语义不可机核**：`judgment/local_rule` 及无谓词的散文 claim 记 `review_required`，不作为确定性支撑也不误判；「引文语义是否真的支持该判断」仍不可机核，仅对旺衰/用神/日主三类可机核谓词做实判。
4. **本代码通过不等于 S9/Q3/Q4 全绿**：裁定 §2 末行明确，S9/Q3/Q4 仍需其各自的补测与人工验收，本文件只登记 T1/T2 的代码与测试证据。
