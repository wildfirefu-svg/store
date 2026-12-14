# 用户最终验收签收裁定 — 玄机子 v1.0（`20261212r141`，路线 A）

- **日期**：2026-12-14（Asia/Shanghai）
- **来源 / 角色**：用户最终验收人（人工正式签收）
- **事项**：玄机子（XuanJiZi）v1.0（构建身份 `20261212r141`）按路线 A 已知限制最终验收签收，并批准提交与推送签收批次 `e713`
- **明确结论**：**`ACCEPTED_ROUTE_A`（正式接受并签收 v1.0，作为个人/受控交付版本完成 `r13` 交付周期；不构成商业公开发布许可或代码签名认证）**

---

## 1. 依据

1. **用户最终签收明示**（2026-12-14 09:58 CST）：
   > 「确认按路线 A 已知限制正式签收 v1.0（20261212r141），批准将签收裁定与 e713 台账批提交并推送到 origin/lead-w18-20261208。」
2. **多轮实机试用与问题闭环**：自 `r136` 起经历 `r137`（本机双变体安装→起窗→冒烟→PDF 原生另存为→卸载零残留，`e708`）、`r138`、`r139`、`r140` 至 `r141`（`e712`），涵盖紫微 12 宫格自适应、图表与总览往返保留正文、命主资料原位编辑、合婚双方完整四柱、报告目录/排版升级、文末「白话人生重点总结」及指正分句级校验闭环。
3. **工程门禁实证**：`e712`（Round 414）复核全 63 门电池 `61 pass / 2 known-fail`（`RESULT: PASS`，2 项为既定声明的 `check_build_preflight` 出目录保护与 `check_revision_chains` `R-30`）；`check_ledger_consistency`、`check_doc_state_claims`、`check_delivery_checklist`、`check_source_identity`、`check_identity_manifest`、`verify_release_manifest`、`check_payload_freshness` 全数 `PASS`，交付阻断残留（`blocks_delivery: true`）为 `0`。

---

## 2. 签收标的身份（锚定 `20261212r141`）

| 维度 | 绑定值 |
|---|---|
| 产品版本 / 构建号 | `v1.0` / `20261212r141` |
| 运行时源码基线 | 本地 `main` `5058812a` / `e712` 收口 `bc46c47e` / 远端 `origin/lead-w18-20261208` `0cb2bc13`（签收批次提交后同步递增） |
| 产品源码身份 | `docs/acceptance/software-delivery/r13-2026-10-22/source-identity.json`（53 个产品文件，`identity_sha256` `8a3c832c…`） |
| 全树构建快照 | `evidence/e712-raw/identity-manifest-v12.json`（7,984 文件，`tree_sha256` `82ba3f63…`） |
| 交付载荷 | `dist/XuanJiZi/XuanJiZi.exe`（`a26d5942bc3a0731bb93f558592f138a2b22e2f206cec6140dc4fdf890b788f0`，17,179,386 B；整套 706 文件 / 127,817,253 B；SQLite 运行时副产物 0） |
| 安装器变体 | `dist/installer/XuanJiZi-Setup-0.1.0-20261212r141.exe`（`a3e6b583…`，44,992,054 B）；`dist/installer/XuanJiZi-Setup-0.1.0-20261212r141-noreg.exe`（`bb1b072e…`，44,992,054 B） |
| 外部备份 | `D:\XuanJiZi-Releases\20261212r141\`（7 件产物 + `SHA256SUMS.txt` 684 B，7/7 逐字节复算一致） |

---

## 3. 允许与禁止范围

- **允许**：
  - 将玄机子 `v1.0`（`20261212r141`）正式记为按路线 A 已知限制通过用户最终验收（`ACCEPTED_ROUTE_A`）；
  - 更新 `adjudication-index.md`、`decisions.md`、`delivery-package-checklist.md`、`adjudication-request-20261119-r156.md`、`status.md`、`final-acceptance-readiness.md` 并追加台账条目 `e713`；
  - 将本签收裁定与 `e713` 批提交至本地 `main` 并推送到 `origin/lead-w18-20261208`。
- **禁止**：
  - 不得将本签收外推为代码签名认证（`signed=false`）、无 Python 干净 Windows 商业分发认证或公开发布许可；
  - 不得借本签收删除或改写任何历史工程裁定原件，也不得掩盖、删减或改判 24 条已知非阻断残留；
  - 不得动用外部付费模型预算或擅自修改被跟踪受保护数据。

---

## 4. 路线 A 明确接受的 24 条非阻断已知限制（`blocks_delivery: false`）

用户在知悉 `docs/user/known-limitations.md` 与 `residue-registry.json`（123 条 / open 24）的前提下按路线 A 接受以下未结案项作为 v1.0 已知边界：

1. **外部环境、证书与人工评审门（9 条）**：`R-P11-1` / `R-P11-4` / `R-52`（干净无 Python Windows 机实测与代码签名 `signed=false`；`r141` 以用户亲自试用与 `r137` `e708` 实机链为证）、`R-P08-1` / `R-P09-1` / `R-P06-7` / `R-P07-2` / `R-21`（真实付费模型跨入口批验收、人工盲标与 M3 外部五人试用）、`R-80`（Docker 路径已静态修正，本机无 Docker 未实跑）。
2. **已披露产品与数据边界（4 条）**：`R-P03-1`（6 条 HKO 历史节气日期冲突 `PENDING_SOURCE_REVIEW` 及 2027–2101 预测期 ΔT 外推精度边界）、`R-P10-2`（本地 SQLite 明文落盘）、`R-77`（PDF 字体商业分发许可）、`R-44`（历史受保护数据变更追踪）。
3. **v1.1 增量优化项（7 条）**：`R-15`（取名歌诀内容供给）、`R-17`（校验失败候选自动清理）、`R-18` / `R-20` / `R-26`（穷通宝鉴章名与切章细修）、`R-67`（紫微/阳宅/五运六气三表检索开放）、`R-97`（空四柱浏览器端行为用例）。
4. **历史考古与不迁移项（4 条）**：`R-30`（`README.md` 与 `docs/user/known-limitations.md` 早期修订链断头，按 `DECLARED_GAP` 保留）、`R-32` / `R-35` / `R-43`（早期历史条目归档/冻结集跳过说明）。

---

## 5. 替代条款与下一步

- **替代条款**：自 `2026-12-14` 起，本裁定替代 `delivery-package-checklist.md` §3 中「用户已接受：否」与 `final-acceptance-readiness.md` 中待用户接受口径；`delivery-package-checklist.md` 仍如实标注「是否已获准公开发布：否（仅路线 A 个人/受控交付）」与第 11 项外部商业审核缺口。所有历史工程裁定原件继续保留。
- **下一步**：玄机子 `v1.0`（`20261212r141`）验收收口完成；后续改进（如 Docker 实跑、开源字体替换、M3 试用或 `R-15` 歌诀补充等）单列为 `v1.1` 周期独立规划执行。
