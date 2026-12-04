# e357：认可四败复现，撤回“KB 单一根因”及“首次发现”归因

日期：2026-11-07（Asia/Shanghai）。事项：Round 64 / e357 的 P8 失败复现与 T7 影响复核。本文只裁定该归因，不代替 Q2、e358 或最终交付验收。用户 2026-11-05 的全量暂停继续有效。

## 1. 结论与证据范围

**复现记录核对通过；单一根因结论不通过，须追加勘误。** e357 四份引用的 SHA/大小与现场一致；其日志确为 4 failed / 80 passed / 3.14s，四个失败 ID 与 e323 的登记一致。本轮没有重新运行该 pytest 文件或全量；独立调用同一生成函数，输出仅写入 `codex-review-20261107-e357/verification-v2/`，并单独运行只读 reconciler。

不能把“四个测试都依赖旧冻结链”改写为“四个测试均由生产 KB 改动引起”。这是同一问题类别下的不同依赖链，不是已经证实的单一因果。

| 失败断言 | 本轮独立核证 | 可成立的归因 |
| --- | --- | --- |
| L580 equivalence 重生成等于冻结件 | 59 条查询中 6 行变化，summary=53/59，fallback=0；两次重生成逐字节一致 | live/snapshot 的查询结果与旧等价性产物不一致；不是当前生成器随机漂移 |
| L649 probe 重生成等于冻结件 | 58 项中 19 项变化，全部 dayun；其余 39 项相同；两次持久 JSON 字节相同 | 引擎计算输出与旧 probe 不一致，不能归因于 KB |
| L1193 / L1206 reconciler 返回 0 | 同一个 reconciler 本轮 exit 1，仅 `knowledge-base/bazi_kb.db` 的 raw_bytes 校验 FAIL | 同一 manifest 身份失败被两条测试分别调用，不是两个新的产品缺陷 |

probe 的 `run_probe` 输入是 required_knowledge、mingli_160 与计算引擎，不读取 KB。第二次复算明确禁止 `sqlite3.connect`，实际连接次数 0，输出仍与第一次逐字节相同。仅改变 KB 不能解释或修复这条 probe 失败。

## 2. 三份哈希、时间顺序与历史记录

现场三份身份核对一致：manifest 对原生产库记 `115bace4efa66fd82455dc4e8c79610d7f6c751585e47769583caaf1ab7fb83e`；冻结 snapshot 为 `071504d297610b0cd42cd2b7dc2d4ababe29da2ce3931bf2d456b708464c1266`；当前生产库为 `3bed354c0bf9b67c9ddf7a1d8b0a1d8037a6cb2a97f10f3a4f8b3feb24d968d6`。

这证明**当前生产库不满足原 manifest 的字节身份**。snapshot 与生产库是不同角色：`snapshot_db` 本来就通过 SQLite backup 后删去排除表、切换 journal 模式生成裁剪快照；两者 raw SHA 不同本身不是异常，更不是修改时间或内容变化的证明。字节不同也不单独证明语义变化、责任人、先后顺序或数据正确性。保留 e357 对修改人/时刻未知的表述，但撤回仅凭三哈希和 mtime 即确定“冻结后改库”的推断。

“此前从未核证”“新增一条独立输入”也不成立：

- [e99](evidence/e99-r67-s62-five-failures-attribution.json) 已记录 manifest 的 `115bace4…` 与生产库的同一个 `3bed354c…`，并分别列明 equivalence、probe、raw_bytes 失败链。
- [e109](evidence/e109-six-query-semantic-verification.json) 已核证本轮同一组六查询（0026/0002/0077/0122/0100/0099）的类别差异；不能复用 e99 已被更正的“冻结后演进”总括。
- [e110](evidence/e110-dayun-independent-basis.json) 已对 19 项大运差异留独立依据；本轮只复算当前差异，没有重做天文正确性验收。
- [2026-11-03 r193 §6.1](2026-11-03-codex-r193-adjudication.md) 已明确“四个失败是旧 KB 字节、旧 probe 字节及同一 reconcile 链的两次失败”，并否定了“live 旧、snapshot 新”的倒置历史解释。

`git ls-files docs/acceptance` 为空只说明验收目录未入跟踪，不能推出整个仓库没有历史。本轮只读 `git ls-files` 确认 P8 snapshot 与 freeze manifest 已受跟踪；生产 DB 未列入该跟踪结果。不得凭验收文档未提交就否定已有源码/快照历史。

## 3. e357 原日志的额外勘误

e357 summary/result 声称 reconciler 同时出现 `FAIL subtype_split.json SHA 一致`，但其归档原日志两次都明确是 **ok subtype_split.json SHA 一致 (json_canonical)**。本轮只读 reconciler 同样是 ok，仅生产库 raw_bytes FAIL。删除错误的失败归因须通过追加勘误/修订记录，不覆写或移除原始日志。

单测名 `test_double_run_byte_identical` 的断言实际是“重生成 vs 冻结件”，不能据它失败宣称“两次当前执行不一致”。本轮对两条生成路径各做两次，均字节一致。

## 4. T7 的执行口径与下一步

**沿 r193 已裁定的原链保留 + 独立 v2 候选推进，不重新制造未定的 A1/A2/B 总开关。** KB 身份和查询合同本来就在候选输入绑定中；引擎侧单独更新不能使原链全部通过，也不应承诺解决全部四败。当前 canonical 输入的绑定、类别兼容方式和受影响义务要在候选中明确；不能为迎合旧 snapshot 改生产分类。

允许 Harness 直接完成下列同范围文档勘误，无需再申请本地准备授权：

1. 对 e357 的标题、summary、`single_root_cause`、错误 subtype FAIL 及相关交接摘要追加具名更正，保全原始材料，分列上述三条失败链。
2. 同步既有 T7 决策包对已裁定历史的引用；旧证据保留其原身份，不再称“再冻结一概作废 F 矩阵与全部 P8 证据”。实际变更依赖才需要新版本重新绑定和验证。
3. 直接引用本轮已持久化的复算，不再为同一归因反复跑 P8、全量或做无新信息的维持轮询。e358 是另行提交的待审材料，不因本文被自动认可；涉及同类未经证明的历史推断也不能直接沿用。

本条**不授权**正式冻结、生产 KB 替换、历史工件覆盖、测试期望改写、xfail/容差豁免、放宽 raw_bytes 门或改绿四败。也不重开已认可的候选预检、古籍 blob 原 commit 绑定或 date-only 独立核证。T6、T10、外部人审/安装验收继续分别处理。

## 5. 本轮审计边界

详细身份及逐行对照在 [review-checks.json](codex-review-20261107-e357/verification-v2/review-checks.json)，原始 reconciler 输出在同目录 `reconcile.log`。审核辅助脚本第一轮误将 Python tuple 与反序列化 JSON list 直接比较，误计为 58 行变化；原脚本和报告完整保留在审核目录顶层，**不作为本裁定结论**。修正为持久 JSON 同口径比较后，在新建 `verification-v2` 目录得到 19 项 dayun 差异。

本轮未修改源码、测试、KB、原冻结件、现场 Q2 包、发布件或水位线；没有模型调用、全量、构建/安装、清理、Git 写入或 goal 操作。四败仍保留，e323 仍为显式历史基线。此处只完成归因复核与派生登记，**整体 NOT_ACCEPTED**。
