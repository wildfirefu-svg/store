# 任务 4–5 异常证据包：复现说明

## 状态

本目录原有 M0-A 保全证据保持不变。本批根据用户“推进任务 4–5：探针验证与异常证据包”执行，仅新增探针、固定输入证据、清单、语义自审和封装校验文件。未使用浮动 WIP，未写生产数据、报告、索引、缓存或 Git 对象，未提交/推送。

当前结果：探针 30 个内存控制样例通过；8045 条全量规则中 8031 匹配、14 不匹配；数字章节 6501 条、标题章节 1544 条；383 个 formal raw 与 manifest 提取文本哈希一致；全量 6105 MCQ 无未解析 source_rule_id，其中 13 道关联到异常规则。字段哈希与 freeze 的 8043 条旧记录按生产纯函数另路复算一致。

这不是生产来源归档重放、全套门禁测试、章节完成验收或数据批准。探针只用去空白子串口径，不能外推到语义支持。`disposition.md` 是执行代理自审，独立复审仍待进行。探针遇空摘录、缺文件、坏编码、解析错误、身份歧义等会在写结果前抛错，不会将失败计成通过；仅一次完整成功运行才会记录零错误计数。

## 复现（已有 Git 对象，零写入）

从 `G:/project/agent` 执行：

```powershell
python -B docs/superpowers/plans/notes/classic-distillation-m0/2026-09-17-01/probe.py --selftest
python -B docs/superpowers/plans/notes/classic-distillation-m0/2026-09-17-01/probe.py --verify
python -B docs/superpowers/plans/notes/classic-distillation-m0/2026-09-17-01/verify.py
python -B docs/superpowers/plans/notes/classic-distillation-m0/2026-09-17-01/seal.py --check
```

`--verify` 从固定 Git blob 重算并逐字节比较已保存的五个输出，不重写文件。`verify.py` 使用另一套章节映射和字符串规范化实现复算全量扫描，并仅抽取固定源码中 `_canonical`、`_sha256_bytes`、`_record_entry` 三个已审阅纯函数做记录哈希复算；不 import 仓库模块、不执行顶层代码。它是同一代理的另路实现，不是独立人员签署。

`probe.py --write`、`verify.py --record`、`seal.py --seal` 仅供初次获批生成；目标存在时拒绝覆盖。此次产物已生成，不要再次以写模式运行；如需修改输入/探针，先明确新包版本与目录，不改写已经受审的旧包。Python/工具身份写入 inputs.json；跨环境重放如果版本字段不同会字节校验失败，须报告差异，不能直接覆盖基线。

## 输入与对象身份

- 固定提交 `8902635f5b33c37606cc0dd0ced60077af1dbbd4`，不是当下最新 HEAD 的声明。
- `inputs.json` 列出 392 个实际读取对象的 commit/path/blob OID/原始字节 SHA/大小：383 raw、八个固定输入/算法源码、一个 freeze 指向的历史完整聚合。
- 历史聚合提交由 freeze 的 frozen_at_commit 字段读取，blob OID 与 freeze 记录核对；未将 `{id,sha256}` 条目重新哈希。
- 章节映射接受数字字符串及去空白标题，manifest 与章节清单的编号、标题、URL 交叉核对，数字连续性、标题唯一性分开验证。
- 哈希固定完整记录原样字段；未计算候选新 canonical_key/new_sha256，避免把未审语义候选包装成待执行修改。
- PROPOSALS 是历史提出的 13 个切片提示，仅用于在全量异常产生后验证，不参与选择异常 ID，不控制异常数量。其他发现的异常仍会输出 proposal=null。

## 文件与封装身份

本包由 `seal.py` 显式列出的任务 4–5 文件组成，包括两个探针、控制结果、输入身份、逐条清单、全量扫描、另路校验报告、本说明、语义自审以及封装工具本身。

`package-files.json` 为按相对路径排序的 path/bytes/sha256 数组，UTF-8、sort_keys=True、indent=2、末尾一个 LF。其原始字节 SHA-256 是本批证据包身份，保存于 `package.sha256`。`files.sha256` 为同一成员集的逐文件摘要便于人工核对。

三个索引/摘要文件不列入自身成员集；它们的正确性由 `seal.py --check` 从成员重建并逐字节比较。后写的 `review.md`（若有）与 M0-A 原有文件也不在本批成员集，不会造成自引用或声称未核验范围已封装。以后独立审核应在包外引用包 SHA 和清单 SHA，不改包内自审文件。

独立代理因额度限制未完成核查，故当前没有独立语义复审。M0-A 通过的事实按用户前轮复审保留；本批机械复算不能替代任务 5 最后一项独立复核，也不解除 M1/M2 或任务 6 的授权门。
