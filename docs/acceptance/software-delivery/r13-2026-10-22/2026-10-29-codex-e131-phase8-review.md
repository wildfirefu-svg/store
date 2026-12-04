# e131 / r54 §4 候选执行器定向复核

日期：2026-10-29（Asia/Shanghai）。范围：当前 `scripts/refreeze_v2_executor.py`、对应测试、e131 永久报告、真实 `p8_kb_snapshot.py` / `p8_probe.py` / `p8_reconcile.py` 的直接生产格式。续接 [r54 §4](2026-10-29-codex-r54-adjudication.md)，不扩展正式冻结或古籍范围。

## 裁定

**PARTIALLY_REPAIRED / PRECHECK_NOT_READY / EXECUTION_NOT_AUTHORIZED。**

实施方确已提交 Round56–57 改动；不能再把这些改动说成尚未动手。身份与语义分报、合成负例、正确历史清单、统一 API 输出派生、引擎/部分依赖身份和古籍留原链均已有代码。当前现有 **8 项定向测试通过**，但测试没有覆盖下述反例，仍不足以确认 PRECHECK_READY。

复现脚本和结果：[review.py](codex-review-20261029-e131-phase8/review.py)、[review-results.json](codex-review-20261029-e131-phase8/review-results.json)、[pytest 输出](codex-review-20261029-e131-phase8/pytest.stdout.log)。全程只读生产/历史输入，合成写入专用审核目录；未调用正式执行或 `.tmp` 默认入口。

## 已认可，不重复返工

- 11 项历史清单含正确的 `phase8_freeze_manifest.json`、原 equivalence/probe，缺失即拒绝；纯静态读取旧 reconcile 的修复保留。
- `_semantic_checks` 已独立于字节身份返回行，能拒绝当前测试列出的摘要不符、双跑不同、非合法数据库等负例。合成 manifest 已将自身排除内部 SHA 集合，此局部修正认可。
- `run_dry_run(out_dir_planned=...)` 的计划头、全部输出路径已从该显式目录统一派生；9 项实际输入身份仍登记。计算引擎文件 SHA、解释器、lunar_python/skyfield/jplephem 版本已补入。
- `test_blob_sha_matches_frozen_commit` 的未来绑定已改为 original，八古籍不另冻的范围正确。不得重开为迁移古籍基线。

## 仍未满足原要求的可复现缺口

### 1. 默认 v2 对账仍要求 manifest 自身进入其内部 SHA 集合

`_V2_EXPECTED_ARTIFACTS` 仍含 `v2_manifest.json`；`_reconcile_v2(manifest, base_dir)` 使用该默认集检查每一名称在 `sha_entries` 中。正常清单排除自身时返回 `required artifacts missing ... v2_manifest.json`。而 `_semantic_checks` 又明确拒绝自身入表。合成正例覆盖了 `required_artifacts=required_pre`，因此绕过了真实计划第7步使用的默认集合。

这是 r54 §4① 已指出的同一自哈希缺口未完全修复；应区分“所有输出（含 manifest）”和“manifest 内部受核验产物（不含自身）”，外部收据记录最终 manifest SHA。下一轮用真实计划默认入口验证正常集合通过、缺必要产物失败、自身入表失败，无需新冻结授权。

### 2. 语义行验证可把实际失败和自报摘要变绿

审核合成 equivalence 行使用真实 producer 的键：`ok=False`、`ids_equal=False`、`order_equal=False`、`content_equal=False`、`fallback_used=True`，仅把摘要写成 `total=ok=1`，当前 `_semantic_checks` 返回全绿。代码只核这些字段是布尔，没有核它们的真值，也没有从行重新计算摘要。真实 `p8_reconcile.kb_equivalence_check` 明确要求 fallback_used==0；当前 checker 同样没有保留这项原门语义。

probe 反例把双跑写成相同字节，`items` 只有1项但 `summary.total=999`，当前也返回全绿。`semantic_gap` 本身是合法四态，本审核**不要求把合法四态一概拒绝**；必须拒绝的是项目数/摘要不一致、缺必需 item_id/状态或义务集合不一致。按本批真实 producer schema，从行复算摘要并核身份/覆盖，不以“是 JSON 且两份相同”代替必要语义。此为 r54 §4① 原要求，不是引入旧 reconcile 的全部七节迁移。

### 3. 合成管道没有贯通大运计算和差异生成

`run_precheck` 已真正调用真实 `run_probe` 两次，但唯一合成案例只给 gender、没有年月日。审核运行的 producer 输出为 `summary={missing_input:1,total:1}`、原因 `birth_info: 'year'`，因此从未调用到大运计算。随后 dayun 报告由执行器直接写 `items=[]`、`total=0`，没有从两份 probe 或旧/新轨逐项比较；`len(probe1.get('items', [])) and 0 or 0` 恒为0。

缺输入分支作为负例可保留；它不能替代 r54 §4② 已要求的完整合成路径。补至少一例有明确出生年月日的有效 computation，确认 `computable` 且有稳定输出；用真正的差异函数验证同值=0差异、改一个已知字段=准确报告差异，保留 item_id/字段/旧值/新值。真实19项继续 NOT_RUN，不在本审核生成正式候选链。

### 4. 实际计划仍有两处原要求的小范围未完结

- `run_dry_run` 最终 verdict 只看9项输入是否存在，依赖缺失/未知完全不参与就绪判断。审核将依赖返回值设为 lunar_python=None、引擎身份空，仍得到 PASS。未知身份应保持明确 NOT_READY/不足项，不把“列了字段”扩成整批准入。方案列出的 numpy 也尚未登记。
- CLI 接受 `--dry-run --out-dir ...`，但 dry-run 分支不传 `args.out_dir`，仍使用固定全局计划目标。API 派生修复认可；CLI 应实际使用该参数或清楚拒绝该组合，与 r54 §4② 一致。

测试接入清单的绑定方向正确，但 pytest node id 仍缺实际类名。具体类为 `TestClassicTextsFreeze`、`TestKbEquivalence`、`TestComputabilityProbe`、`TestReconcileSubtype`；随上面定向修正补齐，不要求因此运行整套旧 phase8 或更改正式测试基线。

## 执行与交接边界

只补上述既有准入要求，用默认真实 v2 检查入口和显式新审核目录的合成正/负例回报。无需重复已认可历史清单、古籍范围、Windows 流程、R-08 或全量维持电池。`run_execute` 未授权拒绝保留；永久拒绝桩不等于真实执行器已经可用，本轮不要求越过授权去启用正式产物路径。

未进行生产替换、正式再冻结、原冻结物改写、Git提交/推送、网络或密钥读取。精确列明文件的前后身份核对见 results，不能扩称整个工作区/文件系统零变化。该审核不是 P12 真人验收或用户最终接受。
