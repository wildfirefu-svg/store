# e133 / Round59 候选工具定向复核

日期：2026-10-29（Asia/Shanghai）。角色：受托工程审核分项；供主裁定采纳，不构成正式再冻结授权。只复核 [e132裁定 §4](2026-10-29-codex-e132-adjudication.md) 未闭合部分，不重开已认可的manifest自身排除、大运正例/变体、CLI、依赖、古籍及历史范围。

## 结论

**实施确已发生；聚合入口、非空源集合覆盖、缺失比较文件拒绝通过本轮复核。合成正例PASS、实际输入dry-run PASS。仍保留 PRECHECK_NOT_READY，仅余查询ID唯一性和比较源的本批身份/结构绑定两组原要求；EXECUTION_NOT_AUTHORIZED不变。** 不因正式19项未运行而否定已通过的合成预检，也不将合成成功写成真实批次已通过。

独立执行当前 `tests/test_refreeze_executor.py`：**17 passed，exit 0，49.66s**，见 [pytest.log](codex-review-20261029-e133-phase8/pytest.log)。使用venv、禁插件自动加载/pytest cache/bytecode，去除外层PYTHONIOENCODING；合成输出为审核区新目录，dry-run计划目录未创建。见 [review-results.json](codex-review-20261029-e133-phase8/review-results.json)、[precheck.json](codex-review-20261029-e133-phase8/precheck.json)、[dry-run.json](codex-review-20261029-e133-phase8/dry-run.json)。

## 本次关闭

- `expected_equivalence_ids` / `expected_probe_item_ids` 不提供或为空拒绝；正常完整集合可通过。独立默认v2形状中，从合成query文件、required_knowledge的computation条目读出义务，而非从待审报告取集合；空equivalence、缺查询、多出查询以及原缺probe案例反例均被拒。当前合成producer的两个查询集都实际写出，源集合与之吻合。
- `_full_v2_checks`把身份与语义合取，已进入 `run_precheck` 的 `full_checks_ok` 与最终verdict；dry-run第7步已指向聚合入口。完整默认v2产物正常形状以内部SHA必需集合调用聚合得到True；不再称“实际仍只调用SHA”。
- dayun不存在的baseline/candidate路径已返回FAIL；JSON语法错误路径有拒绝分支。有效正例和变体保持认可，不重复设计大运测试，不改正式冻结历史。
- `p8_kb_snapshot.run_equivalence` 的真实义务是源查询加 `probe-N`；`p8_probe.run_probe` 只产生 `item_type==computation`。当前合成批后者恰好全是computation，未出现漏覆盖。正式批执行接线时按这两producer从显式真实源推导，不把合成常量或59写死作为通用义务集；本轮不要求未授权的真实执行。

## 剩余反例及最小修正

### 1. 查询重复ID仍可通过完整聚合

`check_ids`（当前源码191–207行）直接 `got=set(got_ids)`。在有效两条源义务pre-1、pre-2之外追加同一个pre-1成功行，摘要同步为total=ok=3，既未缺义务也未多出集合成员；**`_full_v2_checks(...).ok=True`**。见 `duplicate_equivalence_plus_complete_coverage`。这不是旧“重复ID替代缺案例”的反例：本次完整义务确实全覆盖，额外重复仍应按e132“覆盖与唯一性”要求失败。

最小修正：等价行在集合比较前校验非空字符串ID、唯一性和与源义务一致的数量；源输入如果重复或非法，也应明确拒绝，不能通过转set消掉。probe报告原已有唯一性检查，不需重做。

### 2. dayun比较文件有路径但不属于有效本批来源仍判绿

现分支只做 `(base_dir / name).exists()`，随后 `json.loads` 与 `_diff_probe_outputs`。后者对字典的 `items` 使用默认空列表。因此：

- 两份可解析JSON `{}` 或 `{"not":"probe"}` 作为baseline/candidate，报告空差异，可使完整聚合True。见 `parseable_but_invalid_dayun_sources`、`parseable_nonprobe_dayun_sources`。缺文件反例已关闭，但“不可解析成所需比较源”尚未完成；并非所有可解析JSON都是有效probe来源。
- 两份**有效probe**拷贝到同目录但不入manifest，dayun引用它们，聚合True；进一步只在审核独占目录的兄弟子目录放两份有效probe，经 `../sibling-comparison-sources/old.json` / `new.json`引用，聚合仍True。见 [reference-probes.json](codex-review-20261029-e133-phase8/reference-probes.json)。该反例隔离了结构问题，仅检验e132原文“引用属于本批显式目录及清单”，没有修改或读取审核目录之外的比较数据。

最小修正：比较角色引用显式绑定本批允许目录及受manifest/独立冻结身份核验的文件；检查其为有效probe结构，并覆盖该角色的源义务，之后才复算差异。若旧链作为baseline，使用明确列入计划的旧链身份绑定；不要求把整个旧目录搬入新目录。未绑定、错目录、错误结构或缺源均FAIL。已有正常差异算法及大运计算正例不返工。

## 验证范围和身份

当前审核绑定：

- `scripts/refreeze_v2_executor.py` SHA256 `476efcdfc6ce1a558184e5e358966f7e86877f40873737a9835a615c63682a9b`
- `tests/test_refreeze_executor.py` SHA256 `8851420345f0dc01946fc37ecfc2184346a7d95e98da3742d58f0ec92e9318ce`

[review.py](codex-review-20261029-e133-phase8/review.py) 和 [reference-probes.py](codex-review-20261029-e133-phase8/reference-probes.py) 可复核本次构造；它们采用独占新输出目录，原证据不覆盖。前者对源码、测试、生产KB、节气、计算引擎及11项旧链保护文件共**16项**做前后原始字节SHA，结果相同；这不扩大为全工作区/索引246项审计或运行环境验收。探针均是审核区复制的合成产物，重算manifest用于证明语义门应独立阻断；没有伪称这些坏产物为真实e133产物。

本次无网络请求、费用或凭据读取，无生产/旧冻结写入、安装、ACL、正式执行或Git提交/推送，未访问.tmp。正式再冻结仍须按既有三前提单独授权；无需为上述已授权范围内的定向本地修正再次询问。
