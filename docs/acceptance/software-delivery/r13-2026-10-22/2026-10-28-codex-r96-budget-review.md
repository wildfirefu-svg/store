# Round 96 费用发送路径独立复核

日期：2026-10-28（Asia/Shanghai）。范围：r85 §3、Round 86/e118 的代码、测试、原始电池 producer 和落盘结果。工程审核，不是费用授权或最终验收；未访问网络、读取密钥或操作生产资料。

## 认可范围

独立运行 `tests/test_p081_budget_gate.py`：**28 passed，exit 0**，原始输出在 [tests.stdout.log](codex-review-20261028-r96-budget/tests.stdout.log)。正常非空 call_id 在结算后重用确实拒绝，未再次到达 transport；顶层 model/endpoint/max_in_tokens/max_out_tokens 不符或缺失在预留之前拒绝。手工逐次调用 send 的重试可各自记录 attempt_no、单独预留；超时与缺 usage 保守计入、暂停以及恢复事件落盘也已有实际测试。e118 七项均是无网络 transport 的模块边界证据，不能解释成真实 provider 证据。

## 尚未闭合的 r85 条款

1. **实际 HTTP 发送与重试仍未接线。** 在 scripts、tests 和 `claude_api.py` 搜索 `BatchSendAdapter`/`_retry_forbidden`，使用者仍只有模块、测试与证据脚本，没有本批具体 HTTP sender。`scripts/p081_budget_gate.py:447` 只是添加 `_retry_forbidden=True`，第449行仍调用任意 callable，没有读取并执行该约束的实际发送实现。现有产品 `claude_api.py:510–519` 在内部循环执行 urlopen，543–555行自行重试，未接预算门。e118 producer 的 S3 是手工两次 send，并检查字典标记为 true，不能证明生产 HTTP 的隐式重试已禁用。本项是 r85 原要求，不是新增通用计费系统需求。

2. **顶层身份标签没有绑定最终请求载荷。** `_validate_request`（393–409行）只比较四个顶层字段；第446行浅拷贝后原样传递 payload。独立假 transport 探针使用全部匹配的顶层身份，但 payload 中 model=`other-model`、max_tokens=999999999，仍收到该 payload，门只预留/结算 $0.07808064。这不证明发生真实超支，证明尚不能从信封中的“上限”推出实际 HTTP 体的上限。输入 token 限额同样只是标签，未核定完整输入。由一个最小批次 sender 从冻结参数构造并核验真正请求体即可解决，无需改造全产品。

3. **恢复辅助入口可以绕开存活执行者确认与孤儿保留。** `resolve_orphans_file`（300–349行）不要求 confirmed_stopped；任何非空 release_evidence 字符串就可释放，再直接删除锁。独立本地探针在原 gate 尚存活、仍持锁并有预留时，传入不存在的 `does-not-exist.json`，辅助函数释放预留并删除锁，第二 gate 立即打开，committed=0。测试中原 gate 完全是本地 fixture，无真实请求。应让实际批次恢复路径复用已确认停止的受控恢复入口，并在没有可核验未发送证据时只保守处理；不应留下可绕过排他锁的文件级捷径。仅“备注必填”不是“未发送证据已核验”。

附：普通 ID 重用修好了，但空字符串没有入口校验，`try_reserve:222–224` 又将空 ID 排除出 used；两次 `send("")` 可产生两笔 reserve，假 transport 观察的在途预留依次为 $0.07808064、0。最小修正是拒绝空/无效 call_id，或由同一具体发送器统一生成并绑定，验收该入口确实不能复用。无需建设通用 ID 服务。

## 证据与下一步

独立 [probe.py](codex-review-20261028-r96-budget/probe.py) 及 [results.json](codex-review-20261028-r96-budget/results.json) 留存全部替身输入、正常重复 ID 的修复确认、三个反例和源码 SHA。所有账本均位于本次新建审核目录；未运行 archived producer（其默认目录与输出位置不适合在审核中重跑），未执行网络调用，未声称已发生真实费用损失。

最小续接仍是本批专用、串行、每次实际 HTTP 单独预留的具体 sender，用可替换低层传输验证真正请求体、重试次数、usage 映射和恢复路径；先离线准入，再等待用户明确预算及凭据使用授权。USD 50 与212次仍是申请上限，不因本审核获准执行。完成前不能登记 r85 §3“全条款闭环”。
