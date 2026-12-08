# 2026-12-08 裁定：交付身份与验证状态的分工（R-74 分支 B）

> 入口：`decisions.md`（Round 404 / e702）、`adjudication-index.md`（Round 404）。
> 本裁定替代 `2026-12-08-r74-clean-clone-findings.md` §三 的「待裁定 A/B」状态；该文件的事实与测量记录仍然有效，只有「等用户选」这句被本裁定取代。
> 授权来源：用户在 2026-12-08 明确选择分支 B（原话见 m01269：「R-74 选分支 B 结案：裁定『本交付源码与验证体系以 Git 提交 + source-identity.json 锚定，验证状态（evidence-index.json、evidence/）与构建产物（dist/）按既有 .gitignore 外置保管』」）。

## 1. 事项

R-74 的 `clear_when` 有两个分支：把验证体系入库并在干净克隆里跑通 runbook §28 与电池；或由裁定明确交付身份口径并写进交付包。e701 的复验给出了判据所需的测量事实，也暴露了原命题的混淆：它把**验证体系**（代码，可入库）与**验证状态**（台账本体与证据目录，49 MB 且逐轮变化）当成同一件东西，后者在现行 `.gitignore` 下刻意不入库（`.gitignore:129` 的 `evidence/`、`:149` 的 `evidence-index*.json`），因此「克隆里 62 门全绿」在该决定下不可达，把 dist/ 也算进去则永远不可能。

## 2. 结论（分支 B）

1. **源码与验证体系以 Git 提交 + `source-identity.json` 锚定**。判据是「库里有的东西 = 交付源码与全部门禁脚本」，由 `check_source_identity.py` 逐文件复算 54 个产品文件（含被 import 的未跟踪根模块）的字节哈希，与 `source-identity.json` 的 `a5d6cfa2…` 比对；克隆里该门必须 PASS（e702 实测 PASS）。
2. **验证状态外置保管**：`evidence-index.json` 与 `evidence/` 按既有 `.gitignore` 不入库，其身份以台账内的条目哈希、`state-write-receipts/` 的两阶段收据为准；**不作为** `git clone` 可复现的对象。
3. **构建产物外置保管**：`dist/` 不入库，身份以 `release-manifest.json` + `dist/payload-inventory.json` + `check_installer_identity.py` 现场复算为准（与 R-86 方案 C 的「外部保管」口径一致）。
4. **克隆可跑性成为可证伪断言**：克隆里哪些门必须绿、哪些门因未入库输入必然红，逐门钉在 `gate-state-requirements.json`（63 门：clone_ready 33 / needs_local_state 30），由新门 `check_gate_state_requirements.py` 核验——门集、计数、`reason_kind` 合法性，以及给 `--clone-report` 时逐门实测与分类的一致性。分类表与实测不符即红，所以这张表不能靠改文字维持。
5. R-74 置 **resolved**，`resolved_by = ["e701", "e702"]`：e701 是测量与发现，e702 是裁定落地、门与分类表。

## 3. 依据（可复核数字）

- 克隆 `G:/project/agent/.tmp/r74/clean`（`HEAD bdee36cd`，7,944 跟踪文件 / 173 MB，工作树 0 脏）跑电池：**33 pass / 0 known-fail / 30 fail / 63 门**，`check_* 覆盖 66 门已声明 / 未声明 0 个`。证据 `evidence/e702-raw/battery-clone2.{log,json}`。
- 30 条失败逐门归因全部是「输入为未入库产物」，无一条是代码缺陷；分类见 `gate-state-requirements.json` 的 `reason` 字段与 `reason_kinds` 五类。
- 分类表与实测逐门比对：`check_gate_state_requirements.py --clone-report evidence/e702-raw/battery-clone2.json` → `克隆实测报告逐门比对：63 门 / RESULT: PASS`。
- 本轮同时修掉两条「身份随检出方式变化」的真缺陷（否则第 1 条锚定是不可靠的）：`record_source_identity.digest()` 与 `check_protected_data.snapshot_problems()` 现在都按 CRLF→LF 归一后取哈希，`source-identity.json` 重录为 `a5d6cfa2…`，`tests/case_db.snapshot.json` 记归一哈希 `b54c72c7…` / 1,920,605 B。三条回归用例钉住该行为。

## 4. 执行范围与禁止范围

- **允许**：按上述口径写 `delivery-package-locations.md`；把分类表与门接入电池；把 R-74 置 resolved。
- **禁止**：为凑「克隆全绿」而取消 `.gitignore` 对 `evidence-index*.json`、`evidence/` 的忽略（分支 A 已否决：49 MB 入库且 dist/ 仍无法入库，达不到全绿，只是把问题搬到历史里）；禁止把分类表当豁免名单——`needs_local_state` 的门在主树必须仍然真跑并通过。
- **不影响**：R-90（r135/r136 实机安装与冒烟）仍是唯一未解除的交付阻断项；本裁定不对 r135 的可交付性作任何背书。

## 5. 未决项与下一步

1. R-90：r135（或 r136）实机安装 → 起窗 → `/api/health` → 浏览器冒烟 → 卸载回滚。
2. 具名授权构建 `20261208r136`（用户已在同一消息中给出），将一并消除 R-16（载荷早于运行时源码）与 R-93（r135 载荷内实存 `bazi_kb.db-wal/-shm`）。
3. `C:\r74`（首次克隆失败留下的 173 MB 半成品）需人工删除；本会话安全网禁止递归删除仓库外目录。
