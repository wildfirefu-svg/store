# e134定向复核与Round55–70收尾口径裁定

日期：2026-10-30（Asia/Shanghai）。角色：受托工程审核。续接 [e133主裁定](2026-10-29-codex-e133-adjudication.md)，对象为e134、当前源码/直接producer、预算单v4及本次收尾汇报。仅替代下述明确事项，旧裁定和证据原件保留。

## 1. 总裁定

**e134的查询唯一性、比较路径/SHA绑定通过；候选整体仍为PRECHECK_NOT_READY，仅余一个具体缺口：绑定比较角色没有执行完整probe有效性检查。** 费用本地工程PASS继续保留，预算v4勘误同步认可。正式执行、真实费用与最终交付状态不变。

| 事项 | 本次有效状态 | 边界 |
|---|---|---|
| 查询行/源义务ID | REVIEW_PASSED | 完整覆盖后重复query_id、源重复/非法ID已拒绝，不返工 |
| 比较源路径/SHA、空壳拒绝 | REVIEW_PASSED | 正常已绑定旧/新链可过，未绑定/错路径/错SHA/缺源及{}拒绝 |
| 比较角色的probe有效性 | NOT_READY | 重复item_id、错误summary、非法状态仍可聚合判绿，见§3 |
| 费用输入界与预算勘误 | LOCAL_ENGINEERING_PASS / PAID_EXECUTION_NOT_AUTHORIZED | v4与e133现行勘误一致；不重跑或重开费用代码 |
| 正式再冻结/最终交付 | EXECUTION_NOT_AUTHORIZED / NOT_ACCEPTED | 预检审核不授予执行、生产替换、Git或最终人工接受 |

本次独立读取e134的 **6个显式哈希引用均匹配**；预算单v4另1个登记引用匹配；执行器/测试与e134归档、费用代码/测试与已通过e133归档四组绑定匹配，见 [哈希记录](codex-review-20261030-e134/artifact-hashes.json)。这是7个引用的限定核对，不是全索引252项审计。费用源码身份相同，延续原工程结论，无需重复50项费用测试。

## 2. 本次明确关闭

[e134分项复核](2026-10-30-codex-e134-phase8-review.md)以默认v2五内部产物和独立旧链baseline作聚合正例，正常来源通过。完整覆盖后追加重复query_id、源义务列表重复/空ID均拒绝；子进程仅给合成`_QSET`追加其完整首行，实际`run_precheck`也FAIL。因此查询组关闭，不因源码某处仍有set推导而凭推测重开已观察到的反例。

比较源现在核报告路径与受托绑定一致，核实际SHA与绑定及报告一致，拒绝未绑定文件、缺源和{}；正常旧/新角色允许显式绑定，不要求把整个旧链搬入v2目录。这部分关闭。聚合入口、有效大运、真实差异、manifest、CLI/依赖、古籍留原链与历史保护延续原已通过范围。

独立合成precheck PASS：full_checks_ok=True、computable=1、variant_diff=3、双跑一致，见 [precheck](codex-review-20261030-e134-phase8/precheck.json)。它不是正式19项或全软件验收。

## 3. 仅余一项：统一直接产物与所有比较角色的probe有效性门

当前`_load_bound`检查schema_version和engine/items/summary容器，随后角色`check_ids`核集合覆盖；没有复用直接probe分支已有的行唯一性、总数、合法四态和状态计数规则。

审核只修改专用合成目录里已明确允许的baseline，更新其真实SHA和差异报告，正常候选双跑、内部产物及全部SHA仍正确。以下均被默认完整聚合接受：

| 已绑定baseline的单项错误 | 聚合结果 |
|---|---|
| 追加重复item_id，摘要总数改成相同行数 | True |
| items仍两条，summary.total改为999 | True |
| 一条状态改为not_a_valid_status | True |

证据分别为 [重复项](codex-review-20261030-e134-phase8/negative_bound_duplicate_probe_id/full-result.json)、[错误摘要](codex-review-20261030-e134-phase8/negative_bound_wrong_probe_summary/full-result.json)、[非法状态](codex-review-20261030-e134-phase8/negative_bound_illegal_probe_status/full-result.json)。它们不是e134原产物被篡改，而是审核区负例；SHA只能证明所读字节身份，不能让内容错误的probe变成有效来源。

**最小修正定为一份一致的probe有效性检查，直接产物、baseline、candidate/variant均先调用，再核角色义务和复算差异。** 沿用已有契约：schema_version/容器成立；item_id为非空字符串且唯一；summary.total等于实际行数；状态属于既定四态，状态计数按producer规则与行一致；角色义务覆盖保持既有绑定。合法missing_input/semantic_gap仍可如实出现，不要求全变computable，不新增命理结论或整套七节校验。

不要再只为三个反例各加一个分支；旧链baseline和variant也要走同一门，不靠文件名包含probe_run才验证。回报限于正常已绑定旧/新链正例、上述三种坏内容在各比较角色均拒绝，以及已有小集合回归。查询唯一性、路径/SHA绑定、费用、大运算法、Windows、天文全表和正式19项不返工。此项通过后再确认PRECHECK_READY，不需要新的本地准备授权。

## 4. 测试与运行环境如实分列

系统Python本次为 **18 passed / 1 failed**，唯一失败是dry-run测试预期PASS，但该解释器查询不到jplephem、lunar_python、numpy、skyfield四项依赖身份，工具按既定规则返回NOT_READY。完整 [pytest输出](codex-review-20261030-e134-phase8/pytest.stdout.log)、[命令记录](codex-review-20261030-e134-phase8/pytest-meta.json)和 [该环境dry-run](codex-review-20261030-e134-phase8/dry-run.json)保留。它是本次解释器准备不足，不另判产品新回归；也不能把这次写成19项独立全绿。

既有.venv另尝试后长时间没有完成回执，已中断审核自身会话，未安装包或修环境；不计通过，见 [尝试记录](codex-review-20261030-e134-phase8/configured-environment-attempt.json)。实施方“69 passed”保留为其运行证据，不冒充本轮独立结果。上述聚合正/负例和合成全管道已完成，反例不依赖未完成的.venv测试。

15个列明源码/测试/生产输入/旧冻结文件前后SHA一致，见 [身份记录](codex-review-20261030-e134-phase8/protected-identities.json)；不外推整个工作区、索引或运行环境。

## 5. 收尾汇报两处口径纠正

**不能把历史五失败重新合并为“冻结链未随产品演进重生成”这一根因。** [r71 §3](2026-10-27-codex-r71-adjudication.md)与 [r81 §2](2026-10-28-codex-r81-adjudication.md)已区分：古籍blob测试应绑定原冻结commit，已据此修正；类别迁移早于冻结，旧快照在冻结时点已与源分类不一致；19项起运变化按既定date-only/规则范围独立核证。e109不支持“所有差异都是冻结后演进”的概括，也不推出必须替换生产KB或覆盖历史期望值。本轮不重算上述历史，只恢复已有效的归因边界；收尾摘要按此勘误。

**预检、正式执行器可用性和授权分开。** 当前run_execute仍是无条件拒绝桩，不能称正式冻结路径已可运行；本轮不把它或正式19项NOT_RUN加作e134之外的新阻断。这里只审核预检与计划前置契约；未来收到正式授权后，仍须按该次具名范围核对可执行入口、输入身份及目标路径，不能调用拒绝桩后宣称完成。费用工程PASS也不等于已获USD50或凭据授权。

预算单 [v4](r-p08-1-budget-proposal-20261027.md)已引用e133 §3，旧37.51最坏上界撤回，预计成本/逐次最坏预留分列，认可其同步。不得重开已关闭费用门，真实费率/完整URL/HTTPS执行环境仍在真实运行前核验。

## 6. 交接与权限

e134“待裁定”现已得到本文件结论，后续只修§3这一项，不应继续把等待e134审核列为无人可推进的阻断。候选仍PRECHECK_NOT_READY，费用保持LOCAL_ENGINEERING_PASS / PAID_EXECUTION_NOT_AUTHORIZED，正式再冻结仍EXECUTION_NOT_AUTHORIZED，整体NOT_ACCEPTED。

六官方冲突PENDING_SOURCE_REVIEW、323超差、干净Windows/应用列表、P12真人与独立审核、用户最终接受及Git授权继续按原边界。本轮不裁决官方天文冲突、不使用真实凭据或付费，不安装/改ACL，不改产品/生产库/旧冻结物，不访问.tmp，不提交/推送或操作goal；只新增审核证据并更新交接注册。不做维持轮询或R-08/全量收口。
