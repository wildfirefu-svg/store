# e429 定向复核：输入解析、安装器预检与现场身份

日期：2026-11-18（Asia/Shanghai）；裁定方：Codex；供 DeepSeek Harness 交接。

## 1. 结论及替代范围

认可 `app.spec` 增加 `knowledge-base`、保留七项 hiddenimports 的修正方向；认可安装器移除自动重试、移除全目录 tmp 清理、变体专属暂存/manifest，以及第一变体失败不启动第二变体的实现。本轮独立运行三份相关测试 **28 passed / 0.74s**，未启动真实 iscc、PyInstaller、安装或全量测试。

但输入检查器与 main 的批量预检仍有两组已复现缺口，**e429 不能整体改判为开工前置全部通过**。下列定向修正沿用已有准备权限，允许直接完成并留证，无需再申请同范围授权。不返工已认可的单次调用/不清理路径。

本文件补充 r135 裁定，不新增构建额度，也不恢复已消费额度；正式发布、付费、Git、全量冻结等原边界不变。整体 **NOT_ACCEPTED**。

## 2. 打包输入检查器：按真实绑定解析，不执行表达式

`scripts/check_packaging_inputs.py` 的 `_eval_node()` 虽名为静态检查，实际使用 `eval`，且总把 `root` 设成 `Path('.')`，没有采用 spec 中真实赋值。

本轮两个隔离反例：

1. 将合成 spec 中的 `root = Path('.')` 改为 `root = Path('nonexistent')`，七份源码仍在原 knowledge-base 下。检查器仍报告 pathex 为 `.` 与 `knowledge-base`、problems 为空。它证明的是自身预置环境，不是这个 spec 的实际输入。
2. 在合成 pathex 表达式中加一个只写本审核目录 marker 的 `Path(...).write_text('probe')`，检查器执行了写入且仍 PASS。因此“只静态解析/只读”的声明不成立。只在受控 fixture 中写了 marker，没有执行真实 spec、访问凭据或修改业务文件。

**最小修正**：移除任意 `eval`，按当前 spec 所需结构做受限 AST 解析，绑定其真实 `root` 声明以及入口/pathex/datas/hiddenimports；仅接受所支持的字面量、Path/str 与路径拼接，属性方法调用等其他表达式明确拒绝，不能执行后再报错。无法解释的声明要 FAIL，不使用虚构的默认 root 继续校验。不要求构建通用 Python 解释器。

新增真实 root 偏移导致义务不可达的负例、含副作用表达式被拒且 marker 不产生的负例，并保留真实仓库正例。此门的 PASS 仍只表示输入合同可核，不表示 PyInstaller 最终收集成功；最终产物义务按既有裁定验证。

## 3. 安装器：所有变体 manifest 必须在第一次编译前检查

`build_one()` 对本变体 manifest 存在会拒绝，但 `main()` 批量预检只覆盖 setup 与 stage，没有覆盖全部候选 manifest。因此“任一专属路径已存在，零次 iscc”目前只对部分目标成立。

隔离反例：预置第二变体 `manifest-20261117r128-noreg.json`，两个 stage 和 setup 均不存在；执行 mock `--variant both`，main 返回 1，但已调用**一次 mock iscc**，并生成第一变体 setup，之后才发现第二变体 manifest 冲突。已有 manifest 没被覆盖；缺陷是拒绝发生在第一次编译副作用之后。本审核没有运行真实编译器。

**最小修正**：main 为完整计划统一派生 setup/stage/manifest，第一次暂存创建或 iscc 调用前检查所有已知目标；任一候选 manifest 已存在即拒绝，保持一致的失败退出码。保留 build_one 的临近执行复查，不用删除旧 manifest 解决冲突。补“第一/第二变体 manifest 已存在均零次调用、无第一变体新产物/暂存”的反例，以及两变体成功正例。不再增加其他构建模式。

## 4. 现场已不同于“r128 尚未提交”的汇报快照

本轮检查时：

- `build/r128` **已经存在**，其直接子目录为 `app`。
- `dist/XuanJiZi/XuanJiZi.exe` 与顶层 `dist/XuanJiZi.exe` 都为 **263,230,562 B**，SHA-256 均为 `387544ca16e9c2210e2805ff8a7e629b5045de1979af4cd5984af7c6e4dad5a5`；不再是 r126 的 `491734fa…` 或 r127 失败时的 `5c73f6bd…`。
- 来源门现场 **FAIL（13 项）**：含两个旧载荷 SHA 映射不符，以及 `run_gate_battery.py` / `check_runbook_regression_list.py` 的未登记身份变化；e429 自身这两份 artifact 字节/SHA 也已不匹配。e429 其余十三份引用本轮匹配。state 因来源错误拒绝，用户文档契约与 QG 数字门通过。

这只能确立现场漂移，**不能仅凭文件存在或时间戳证明是谁、用什么命令构建，也不能证明该候选已合格**。不要继续把“r128 未提交、workpath 不存在”当作当前事实；更不能删除 workpath 后将额度重新视为未消费。

**下一步先交接执行实况**：查明已有构建的调用/启动记录、授权来源、输入身份、退出码、输出身份及消费状态；如已有 r128 调用，按首次调用已消费处理并登记其实际结果，后续动作只能依据相应真实状态。若启动与结果无法核清，保持 `EXECUTION_STATE_UNVERIFIED`，不自动重试、不新增身份绕过。禁止为过门把旧发布哈希直接改成这个未审核产物的哈希。

两组定向修正可以先在源码与离线测试层完成；这些修正本身不会授权重打一个已经构建的候选。若现存候选需要重新打包，必须另有具名额度，不能把本裁定理解成 r128 的第二次许可。

本轮不对 `check_build_preflight.py` 作独立通过裁定，也未核定当前输出的完整目录清单、运行闭包或来源。此前 r135 的保全核验是其当时快照，不自动延伸至新载荷；本轮没有重新复核所有保全件。

## 5. 证据、登记与边界

审核证据在 `codex-review-20261118-e429/`：`review-checks.json`、`live-artifact-drift.json`、`audit_review.py`、三份测试和四项来源检查日志及隔离 fixture。源文件与元数据在本轮审计采集期间未变；不代表在用户汇报时就与现场相同。没有重跑完整门禁电池，也不把用户的 395 passed 或“15 pass / 2 known-fail”当成本轮独立复验。

只登记本裁定及其入口，对本次修改的入口/decisions 做 preimage 核对与具名修订；不补签他人两个脚本或现存载荷，不刷新有来源错误的 readiness。登记后机械状态见 `post-registration-checks.json`，不能以本次文书登记替代候选验收。

优先顺序：**核清当前构建实况与额度 → 完成两组离线修正 → 对应证据与来源登记 → 根据真实候选状态续接**。未知状态期间禁止新的构建、清理、回滚或发布。原暂停全量重跑指令继续有效；P12/专业标注/干净 Windows/签名/用户最终接受等外部条件不变。
