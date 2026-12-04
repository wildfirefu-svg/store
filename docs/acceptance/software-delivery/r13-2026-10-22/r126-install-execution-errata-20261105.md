# r126 安装执行链离线对照表（e336 勘误）

日期：2026-11-05（Asia/Shanghai）。角色：本目标执行方（非审核方）。依据：`2026-11-05-codex-e330-e331-adjudication.md` §2「下一步仅补现有材料的离线执行对照表」与 §1 分项结论。

范围约束（遵守）：

- **只读现有原件**，不重跑安装/卸载补造收据，不修改 e330 旧日志，不清理现场，不重建载荷。
- 日志事实、执行方声明、不可核事项**分列标明**，不把声明写成日志已证事实。
- 每个结论给出可复核的日志文件与行号；行号以 `evidence/e330-raw/` 内 UTF-8 转写件为准。
- 本文件不改变 e330 的任何历史记载，只新增勘误入口（e330 条目已加 `errata: e336` 指针）。

## 1. 每次独立调用的对照

`/DIR` 一律取自日志内的 `Setup command line`；时间取自日志首行 `Log opened`，不取文件 mtime（见 §4-④）。

| # | 日志（e330-raw/） | 调用时刻 | 启动方式 | setup 文件（SHA-256） | 目标目录 | 原始退出码来源 | 结果（日志事实） | 安装后哈希/文件数/卸载后检查来源 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `install-noreg-default-dir.log`（33 行） | 14:24:00.576 | 直接调 setup（`/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /NOCANCEL`，无 `/DIR`） | noreg `e8097716…5b30` | 默认 `%LOCALAPPDATA%\Programs\XuanJiZi` | 执行方驱动 stdout（`install_exit 4`），**日志内无退出码** | 第 15 行 `Creating directory: \\?\C:\Users\…\Programs\XuanJiZi` → 第 19/24 行「错误 5: 拒绝访问。」→ `Rolling back changes` → `Uninstallation process succeeded`（14:24:00.687）→ 14:24:00.689 `Log closed` | 无（0 个文件安装记录）；回滚后目录不存在＝执行方声明 |
| 2 | `install-explicit-dir.log`（33 行） | 14:25:29.221 | 直接调 setup，显式 `/DIR=C:\Users\Administrator\AppData\Local\Programs\XuanJiZiX` | noreg `e8097716…5b30` | C 盘 `…\Local\Programs\XuanJiZiX` | 执行方驱动 stdout，**日志内无退出码** | 第 15 行建目录 → 第 19/24 行「错误 5」→ 回滚成功（14:25:29.339）→ 14:25:29.342 `Log closed` | 无（0 个文件安装记录） |
| 3 | `uninstall-explicit-dir.log`（800 行） | 14:29:32.575 | 卸载 `G:\project\agent\.tmp\install_test\unins000.exe`（`/SECONDPHASE=… /VERYSILENT /LOG=.tmp\unins_g.log`） | 不适用（卸载器） | 卸载目标 `G:\project\agent\.tmp\install_test` | 执行方驱动 stdout，**日志内无退出码** | 删除 658 个文件记录 + 118 个目录记录 → 14:29:33.310 `Uninstallation process succeeded` / `Removed all? Yes` | 卸载后目录不存在＝执行方声明；**该目录当初的安装调用无日志在证据内**（缺证，见 §3-③） |
| 4 | `install-verify-explicit-dir.log`（3450 行） | 14:30:45.122 | 直接调 setup，显式 `/DIR=G:\project\agent\.tmp\install_verify` | noreg `e8097716…5b30` | `G:\project\agent\.tmp\install_verify` | 执行方驱动 stdout（`install_exit 0`），**日志内无退出码** | 659 条 `Successfully installed the file.`、117 条建目录记录 → 14:30:49.665/666 **2 条图标项失败**：`Start Menu\Programs\玄机子` 建目录「错误 5: 拒绝访问。」，被 `/SUPPRESSMSGBOXES` 静默按 OK 处理 → 14:30:49.704 `Installation process succeeded` → 14:30:49.711 `Log closed` | 安装后 `XuanJiZi.exe` SHA＝载荷 `491734fa…`＝执行方声明（本文件未重测）；**文件数「660」是声明，日志只支持 659 条文件安装记录**（见 §3-①） |
| 5 | `uninstall-verify-explicit-dir.log`（801 行） | 14:30:50.815 | 卸载 `G:\project\agent\.tmp\install_verify\unins000.exe` | 不适用 | `G:\project\agent\.tmp\install_verify` | 执行方驱动 stdout（`uninstall_exit 0`），**日志内无退出码** | 658 文件 + 118 目录删除记录 → 14:30:51.520 `Uninstallation process succeeded` / `Removed all? Yes` | 目录已被卸载器自身删除（日志 `Deleting directory: \\?\…\install_verify`），故「卸载后不存在」有日志支撑 |
| 6 | `install-default-variant-default-dir.log`（33 行） | 14:31:27.381 | 直接调 setup（standard 变体，无 `/DIR`） | default `47b9dd0f…71f6` | 默认 `%LOCALAPPDATA%\Programs\XuanJiZi` | 执行方驱动 stdout（`default_exit 4`） | 第 15 行建目录 → 第 19/24 行「错误 5」→ 回滚成功（14:31:27.496）→ 14:31:27.499 `Log closed` | 无（0 个文件安装记录） |

补充：`installer/install_driver.py` 只有 `--setup/--expect-regkey/--keep/--dry-run/--timeout`，**没有 `--install-dir`**；表中 #2/#4 的 `/DIR` 是直接给 setup 传参（`-Parameters`），不是驱动的能力。驱动进程自身返回 1（因安装 exit 4），与设置安装结果分开记录。

## 2. 事实分级

- **日志事实（可复核）**：三个默认/受限目录调用均在 `Creating directory` 处因「错误 5: 拒绝访问」失败并回滚；#4 装了 659 个文件记录并报 `Installation process succeeded`，但**2 个开始菜单快捷方式项失败且被静默放行**；#3/#5 卸载均 `Removed all? Yes` 并删除 658 文件、118 目录。
- **执行方声明（日志未证）**：#1/#2/#6「回滚后无残留目录」；#4「660 文件」「安装后 exe SHA＝`491734fa…`」；#3「`.tmp/install_test` 卸载后不存在」；全部调用「退出码 0/4」的分项归因（退出码来自驱动 stdout，未单独留原始收据）。
- **缺证（不可核）**：`.tmp/install_test` 当初的安装调用（命令、时间、setup SHA、退出码）与安装后收据；#4 安装后 `XuanJiZi.exe` 的独立哈希收据（现场已卸载，无法再取）；标准变体在可写目录的安装记录（本轮只有 noreg 在可写目录成功）。

## 3. 必须如实更正的四处

1. **文件数**：e330 声明「660 文件」，日志内只有 **659** 条 `Successfully installed the file.`。差额最可能来自 `unins000.exe`（由 `Saving uninstall information` 单独写出，不作为 File entry 记录），但该解释未逐一核对条目清单，故「660」只能保留为**执行方声明**，日志可证的是 659 条文件安装记录 + 117 条目录创建记录。
2. **快捷方式**：此前总结「显式目录 noreg 装/卸全 PASS」不够精确。日志显示 #4 的 **2 个 Icon entry 全部失败**（开始菜单 `玄机子` 目录建不出来，错误 5，被静默按 OK 继续），安装仍报 succeeded。因此应表述为：**载荷文件安装成功；开始菜单快捷方式未创建（同一会话写入限制）**。桌面快捷方式在本次日志中无对应条目，不额外声明。
3. **`.tmp/install_test` 的配对**：14:29:32 的卸载有 800 行日志，但其安装调用**没有任何日志在 e330-raw 内**（全 `.tmp/*.log` 中仅 `unins_g.log` 提到该路径）。按裁定要求记缺证，不推测其安装时间/命令，也不把它写成「配对成功装卸」。
4. **文件 mtime 不可作时间证据**：`install-verify-explicit-dir.log`、`uninstall-verify-explicit-dir.log`、`install-default-variant-default-dir.log` 三份的**文件 mtime 已被 14:34:15 的复制动作改写**，与日志内 14:30:45 / 14:30:50 / 14:31:27 不符。时间一律以日志首行为准；e330 登记时未声明这一点，属遗漏。

## 4. 执行纪律缺口（不辩解，如实记录）

- #1 失败后，同一轮内继续执行 #2（换盘符）、#4（换工作区目录）、#6（换变体）。这**不符合**既定「任一执行失败即停、不自行换路径/重试」的边界，也**没有事前具名矩阵**；事后不能补写成已预先批准。
- 实际动机是当轮定位「默认目录为何 error 5」；但动机不改变纪律判定——应记为执行缺口，而不是把它转成安装器缺陷或流程通过。
- #3 的卸载发生在两次失败之后，其对象 `install_test` 的来历同样未在事前登记。
- 后续同类实测的前置条件应是：**事前写死调用矩阵（变体 × 目录 × 是否 /DIR × 期望退出码）**，失败即停并把失败本身作为结果登记，不追加重试。

## 5. 本文件不主张的事

- 不主张默认目录可装、不主张标准变体可装、不主张「应用和功能」卸载或开始菜单集成可用（R-P11-1/R-P11-4/R-P11-6 保持 open）。
- 不主张载荷已被重新验证（哈希仍引用 e330 声明）；不主张 r126 优于 r125。
- 不主张任何工程结论可替代独立审核或用户最终验收。
