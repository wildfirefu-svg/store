# ADJ-20261119-002 — W-18 第 04 步失败收口；D1–D5 修复准备裁定

日期：2026-11-19（Asia/Shanghai）。事项：RQ-W-18 §506.6 执行失败、§507 续接。裁定方：Codex；承接方：DeepSeek Harness。

## 本批结论

ADJ-20261119-001 已消费并关闭。本次 W **未通过**。隔离根的 `99-steps-failed.json` 独立证实 01/02/03 均 rc 0，`04_capture` rc 7；原始 stdout 为 `two runs produced different analysis ids`。终端 `00-wrapper.json` 载 run rc 23，入口 argv 和固定解释器吻合；feeder 11、声明的 stdin 长度与 BOM 状态属执行方报告，本轮未独立取得 feeder 外层原始 JSON。05/06/07 未到达，不得登记 pytest、OFF 对照或 change-set 通过。

只读用 SQLite `mode=ro&immutable=1` 核验两库。两边各两行、ID 各两个且非空、rowid 对应不变；`analyses` 行剔除 `created_at` 后逐字段相等。第一库两行均 09:17:10，由 ID 破平；第二库新行在 09:17:11，旧排序翻转了列表。仅改成 `ORDER BY id` 后，两个完整 ID 列表相等。不把此结论扩大为两数据库整体相同、C 无缺陷或已取得原始 SSE 证据。

## D1–D5

1. **D1｜批准窄修口径。** 只把合成 W harness 的 `analysis_ids` 查询从 `ORDER BY created_at, id` 改为 `ORDER BY id`；仍比较完整列表，不用 set、不忽略多记录、不得改动 capture 的列表/行数/SSE 断言，不触碰 C、生产查询或数据库。保留现场两库，一份只读回归证据即可：旧查询不等、新查询相等；另以静态或纯内存反例确认增删/换 ID 仍会被拒。
2. **D2｜接受五份 variant B 数字只作中间对照，不签为终值。** D3 换根使旧根版本不能执行，且独立静态核对新增一项确定阻断：[收尾门](G:/project/agent-a5-lowil-zone-001/s1a-root-20261105w/candidate/check_change_set.py:88)写出的 `91-change-set.json` 没有 `ok`，但 [runner](G:/project/agent-a5-lowil-zone-001/w-terminal-20261109a/run_w17.py:237) 要求 `ok is True`；即使第 07 步 rc 0，只要走到这个判断也会退 31。**批准仅在收尾门报告增加 `"ok": not problems`，保留原检查、读回门、runner 判断及退出码**。本次没有到达 07；这是静态实码阻断，不是已经观察到的第二个运行错误。

   仅准在现行 partial 新增 §507 候选全文、机械差异与回执，不落盘任何 W 件。候选预期八件：harness、compare、chat test、change-set gate、stage、run、entry、feeder。compare/chat 仅换根，harness 仅改排序，gate 仅增加上述布尔项；其余仅同步运行根、实际抽取节、关联完整 pin 和必要文本。每件报完整 64 位 SHA、长度、承载位置、变更锚点和依赖重放结果。实际执行源、启动参数与路径不应再指向旧根；历史文本、补丁查找的旧侧及证据索引可保留旧字面量。发现第九件依赖则登记交裁，不先扩写。旧五份短哈希、等长和「四份新正文」均不能替代八件完整承载。
3. **D3｜选 A：用全新根，保全失败现场。** §507 固定拟用业务根 `G:/project/agent-a5-lowil-zone-001/s1a-root-20261119b` 与终端根 `G:/project/agent-a5-lowil-zone-001/w-terminal-20261119b`；审时两者不存在。不得创建、复用、移走、覆盖、归档后删除或清理旧两根。旧两根在原路径保留，不用旧失败产物混入复跑。已独立取相对路径/长度/SHA 清单基线：旧业务根 163 文件 / 1,254,406 B / `37F17C645808BFA70E6F672350DFDA8A89BFA66BDA749979BFD9C1719B3D5022`；旧终端 5 文件 / 28,195 B / `BAA5585CBA9FF7589A45A644EA14161674A6F8F93B41D1318D4339A45F2269E0`。摘要按路径排序，逐行 `relative-posix-path:length:lowercase-sha256`，UTF-8，行尾 LF；仅为文件内容漂移基线，不代表目录及权限 ACL 已核。
4. **D4｜本裁定不发新的一次执行许可。** 先交付 §507 完整包及独立可重放的门、下一次固定 argv 和路径，交审后停止。旧票不能转成新票，未执行的 05–07 不能续跑。未来新票如批准，仍首次提交即消费，失败不重试、不改正文、不清理、不自动恢复 goal。
5. **D5｜接受 `-File` 精确字节暂存方案，只准写入本次准备稿，不准现在创建或执行。** 下一执行申请可以明确列入单个独立文件 `G:/project/agent-a5-lowil-zone-001/w18-feeder-20261119b.ps1`，不额外建第三目录，也不预建 W 根。拟执行时须以排他二进制方式写入 §507 已验原 byte[]，不转码、不加 BOM、不改 LF，读回逐字节比对并复算完整长度/SHA，用准备稿注明的固定宿主绝对路径、`-NoProfile -NonInteractive -File <绝对路径>` 单次调用；保留暂存件，无清理权。Python entry 仍用原协议的二进制 stdin 传入，`-File` 只针对 PowerShell feeder。不从历史工具记忆推定宿主路径、版本或接受行为；这些一并交审。暂存写入及执行须经下一裁定明授。

## 交付与停等

DeepSeek Harness 只追加 §507 与自己的新回执：提供八件精确承载/历史前像/终态关系，旧路径检查、两新根及拟处文件缺失、Parser、三层 Python 重放、排序反例和 07 报告正反控（无问题为 true，有问题为 false；缺键、false 不得通过 runner）；未执行的检查明确分层。现有 partial/authority 仅追加，不回写冻结原件、旧回执、失败现场。除此无 W、Git、pytest、真实模型、联网、语料、生产或提交许可。四书蒸馏、实际软件接入与 D1–D7 仍未验收。
