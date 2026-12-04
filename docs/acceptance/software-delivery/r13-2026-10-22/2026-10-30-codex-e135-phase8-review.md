# e135 统一 probe 内容门定向复核

日期：2026-10-30（Asia/Shanghai）。受托工程分项审核，仅续 [e134 主裁定 §3](2026-10-30-codex-e134-adjudication.md) 最后一个预检缺口；不复审已关闭的查询唯一性、来源路径/SHA、费用、Windows或正式19项。

## 1. 裁定

**REVIEW_PASSED；候选工具的本地预检可确认 PRECHECK_READY。** e134 §3 要求的一份 probe 有效性门已经在直接产物及 baseline / candidate（含 variant）统一生效；无需新一轮本地准备授权。此结论仅限候选预检，不表示 `run_execute` 已可用，不授权正式再冻结、生产替换、费用、提交推送或最终人工验收。

源码身份：

| 文件 | SHA256 |
|---|---|
| `scripts/refreeze_v2_executor.py` | `3bb271978b868832492d0d53f43147af59c5afd81bc79de4a0205c0ef33d9776` |
| `tests/test_refreeze_executor.py` | `7b418617bbe3d614ed4496bcec109383050d502f53e853626579979d73fedb60` |

## 2. 代码与实际默认聚合入口证据

`_probe_content_errors`（源码166–197）检查实际行数与 summary.total、非空且唯一 item_id、既定四态，以及 producer 现有口径的状态计数。一份实现由直接 `probe_run` 分支（344–374）与 `_load_bound`（404–439）调用。绑定角色先通过已有身份及结构门，再通过内容门；错误内容在角色义务与差异复算前拒绝。直接产物也在义务核对及双跑判定前拒绝。

独立审核通过显式 `out_dir` 新建合成预检目录，得到 `PASS / full_checks_ok=True`。另以默认 `_V2_SHA_ARTIFACTS` 五内部产物调用实际 `_full_v2_checks`：

| 角色/正例 | 独立结果 |
|---|---|
| 正常已绑定 baseline / variant + 直接双跑；四态 computable、missing_input、no_interface、semantic_gap 均出现 | 聚合 True |
| baseline 重复 item_id、错误 total=999、非法状态、状态计数不符 | 4/4 拒绝 |
| candidate 角色绑定 variant 的同四类错误 | 4/4 拒绝 |
| 直接双跑产物的同四类错误 | 4/4 拒绝 |

每个负例均重新写入实际文件、同步角色 SHA / 差异报告 / manifest SHA，故 **12 个负例的身份检查全部通过，而内容门均拒绝**；没有借错 SHA 或旧摘要代替本项内容校验。重复 ID 案例连总数与状态计数一并同步，仍拒绝。四态正例保留合法 missing_input / semantic_gap，没有要求其都变 computable。

证据入口：[实际聚合结果](codex-review-20261030-e135-gate/review-results.json)、[合成预检](codex-review-20261030-e135-gate/precheck.json)、[复核脚本](codex-review-20261030-e135-gate/review_checks.py)。每个案例目录保留完整产物及 `full-result.json`，不改 e135 原证据。

## 3. 测试与环境边界

现有 `tests/test_refreeze_executor.py` 使用禁插件自动加载、禁 cacheprovider、禁字节码，移除外层 PYTHONIOENCODING，独占审核目录作为 basetemp。完整命令、返回码及超时保存在 [pytest-meta.json](codex-review-20261030-e135-gate/pytest-meta.json)。

- 仓库 `.venv/Scripts/python.exe`：25 秒有界尝试超时，输出只有14个进度点；不声称通过或完整失败，不修改环境。
- 系统 Python：**23 passed / 1 failed**。唯一失败为 `test_dry_run_real_inputs_no_writes` 的预期 PASS 与实际 NOT_READY 不同；该解释器查询不到 jplephem、lunar_python、numpy、skyfield 四项安装元数据身份，按现行契约返回 NOT_READY。完整 [stdout](codex-review-20261030-e135-gate/pytest-system.stdout.log)、[stderr](codex-review-20261030-e135-gate/pytest-system.stderr.log) 和 [依赖身份](codex-review-20261030-e135-gate/system-dependency-identities.json) 留存。

因此独立测试范围不是74项全通过；本次不重跑已通过费用50项，不将解释器缺少依赖元数据当作 e134 §3 内容门未闭合。配置环境 dry-run 是否 ready 仍须绑定其实际依赖身份；独立矩阵及合成预检已证实本项功能。

审核运行中的矩阵/合成预检进程设置 socket 网络拒绝；没有调用 provider 或读取密钥。测试子进程只执行既有指定文件，不宣称为整个系统建立网络沙箱。

## 4. 保护范围、未决项及交接

[保护记录](codex-review-20261030-e135-gate/protected-identities.json) 的15个显式文件前后 SHA 完全一致：执行器/测试、生产 KB、节气表与11个旧历史保护文件。该记录不证明整个工作区或对象库完全不变。

未决事项仍为外部授权或验收：六官方日期冲突、真实预算与凭据、干净 Windows / Add-Remove 回执、正式再冻结及生产替换授权、P12 真人与独立审核、明确 Git 授权。当前 `run_execute` 拒绝桩与正式执行器可用性继续分列。仅关闭本报告 §1 的唯一内容门缺口；已关闭项不返工，不要求维持轮询或全量收口来替代外部输入。

审核脚本首次尝试另一个简短依赖查询命令时发生 Python 字符串解析错误，随后改用独立 `dependency_checks.py` 成功得到元数据记录；该失败未改变产品或依赖环境，也不计为验证成功。
