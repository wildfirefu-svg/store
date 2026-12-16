# 交付包位置说明：哪些东西在库里，哪些在库外

> 入口：`2026-12-08-r74-clone-scope-adjudication.md`（Round 404 / e702）、`delivery-package-checklist.md`。
> 用途：独立审核方拿到 `git clone` 之后，能一眼看出**哪些身份可以在克隆里自查**、**哪些必须在交付方工作区或外部保管处核对**。这张表不是免责声明，是核对路径清单：每一行都给出可执行的复核命令。
> 口径：本表只描述**位置与锚定方式**，不对任何产物的可交付性作背书（R-90 已于 e704 由本机 r136 实机验证解除；干净 Windows 见 R-P11-1）。

## 1. 三个分区

| 分区 | 内容 | 是否入库 | 身份锚定 |
| --- | --- | --- | --- |
| A 源码与验证体系 | 产品源码、`scripts/`（门禁 197 个跟踪文件）、`tests/`（417 个跟踪文件）、文档、配置样例 | **入库**，`git clone` 即得 | `source-identity.json`（54 个产品文件逐文件 sha256，合体 `a5d6cfa2…`），`scripts/check_source_identity.py` 复算；提交历史本身即审计轨迹 |
| B 验证状态 | `evidence-index.json`（约 49 MB 台账）、`evidence/`（每轮原始证据）、`state-write-receipts/`（状态块两阶段收据） | **不入库**：`.gitignore:149` 忽略 `evidence-index*.json`、`:129` 忽略 `evidence/` | 台账条目内逐 artifact 的 sha256 + `revisions` 链；`scripts/check_ledger_consistency.py` 复算；状态块收据的 `before_sha256`/`after_sha256` 由 `check_state_write_receipts.py` 核 |
| C 构建产物 | `dist/XuanJiZi/`（载荷）、`dist/installer/`（双安装器与 manifest）、`dist/preserved/`（作废候选整套保全）、`dist/payload-inventory.json` | **不入库**（`dist/` 被忽略，单件最大 45 MB，历史里还有 300 MB 级文件，超 GitHub 限制） | `release-manifest.json` + `dist/payload-inventory.json` + `scripts/check_installer_identity.py`（现场复算三件产物字节）+ `scripts/verify_release_manifest.py`（清单/闭包/新鲜度/副产物） |

## 2. 审核方在克隆里能自查什么

```
python scripts/check_source_identity.py                  # A 区身份，克隆里必须 PASS
python scripts/check_gate_state_requirements.py          # 分类表与门集自洽
python scripts/run_gate_battery.py                       # 63 门；预期 33 pass / 30 fail（见下）
python scripts/run_gate_battery.py --include-slow        # 另加 3 个慢门（其中 2 个依赖未入库输入）
```

**克隆里 30 条红不是缺陷**：它们逐门钉在 `gate-state-requirements.json`，每条都写明缺的是 B 区还是 C 区的输入。核法：

```
python scripts/check_gate_state_requirements.py --clone-report <电池 --json-out 的产物>
```

该命令把分类表与实测逐门比对，任何「说能跑却红了」或「说不能跑却绿了」都会报出来。所以「32 门红」是可证伪的声明，不是口头解释。

## 3. 必须在交付方环境核对什么

| 项 | 位置 | 复核 |
| --- | --- | --- |
| 台账与证据完整性 | 工作区 `docs/acceptance/software-delivery/r13-2026-10-22/evidence-index.json`、`evidence/` | `check_ledger_consistency.py`（条目哈希、残留引用、缺件登记） |
| 现行候选身份 | `dist/XuanJiZi/XuanJiZi.exe`、`dist/installer/XuanJiZi-Setup-0.1.0-20261216r144*.exe`（`dist/payload-inventory.json`、`release-manifest.json`、`evidence/e721-raw/identity-manifest-v15.json` 同轮切换；外备 7 件与 SHA256SUMS.txt 已复制至 `D:\XuanJiZi-Releases\20261216r144\` 并逐件复算一致） | `check_installer_identity.py`、`verify_release_manifest.py`、`check_identity_manifest.py` |
| 保全与作废候选 | `dist/preserved/r126…/`、`r131…/`、`r132…/`、`r133…/`、`r134…/`、`r135…/`、`r136…/`、`r137…/`、`r138…/`、`r139…/`、`r140…/`、`r141…/`（含已签收 v1.0 基线 r141 整套保全）、`r142-20261215/`、`r143-20261216/` | `check_preserved_payloads.py`（整套保全，逐份 sha256） |
| 已丢失且不可恢复 | r126 双安装器、r128/r130 全部产物、r131 标准变体等 8 件 | `absent_artifacts`（`registered_by=e692`），挂 R-86 方案 C；交付方外部备份副本**不在本机**，本机不持其证据 |

## 4. 与 R-74 的关系

R-74 的原命题要求「克隆里跑通全套门禁」。本表说明为什么这条在现行决定下不可达，并把可核验的替代判据写死：**A 区全绿 + B/C 区逐门声明 + 分类表与实测一致**。R-74 由 e702 按此结案（`resolved_by = ["e701","e702"]`），未取消任何 `.gitignore` 规则。

## 5. 维护约定

- 电池门集变动（`run_gate_battery.GATES` / `SLOW_GATES`）必须同步 `gate-state-requirements.json`，否则 `check_gate_state_requirements.py` 直接红；这是本表唯一需要人工维护的耦合点。
- 若将来决定把 B 区或 C 区入库，必须同时改本表、`.gitignore` 与该裁定，不能只改一处。
