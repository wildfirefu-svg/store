# R-30 DECLARED_GAP 声明（2026-11-17）

本文件按 `2026-11-17-codex-e423-adjudication.md` §2「选项 A：显式 DECLARED_GAP」登记**修订链断点**。
它记录缺证事实，**不修复、不补造、不冲销**任何历史；R-30 仍为 open，历史链检查仍按设计 FAIL。

## 1. 事实：两条链不连续

来源命令：`python scripts/check_revision_chains.py --json-out …`（原始输出见 e417/e425 证据）。

| 路径 | 边 | 状态 | 链头数 | 悬空 `prev` | 重复边 | 贡献条目 | 本仓库提交数 | 当前 SHA-256（前 16 位） | 字节 |
|---|---|---|---|---|---|---|---|---|---|
| `README.md` | 11 | 8 | 2（`53ee763a`, `f8ece235`） | `9ff2f466`, `ba7d1067` | 5 | e150, e375, e378, e380, e404, e78 | 1 | d999d777e543fc86… | 4672 |
| `docs/user/known-limitations.md` | 12 | 14 | 2（`53ee763a`, `f50761bd`） | `b9a1e776`, `e32198cc` | 0 | e78 | 0 | 3ae38719b0afca2b… | 18264 |

- 链头数应为 1。上述两文件各为 2 个链头，说明台账里的修订边分成了两支，无法用现有记录还原成单一链条。
- 悬空 `prev` 表示台账声称「曾由某 SHA 改为另一 SHA」，但那个前置字节**在台账、工作树、git 对象和证据目录里都不存在**。
- 重复边来自门禁周期把历史哈希刷新为当前值（同一对 prev→cur 被多次登记），它不影响连续性判断，但会放大边数。

## 2. 歧义映射（不得自动分摊）

`e78` 里 `e140` 那条记录同时包含 `sha256_previous` 双路径字典与单个 `sha256_current`，
使 `53ee763a` 同时被记成 `README.md` 与 `docs/user/known-limitations.md` 的「当前态」。
本声明**不**把它自动拆成两条「已证实」链边——那会凭空制造历史。该 SHA 在两条链里都只作为
`提到的状态` 保留，归属标注为 `AMBIGUOUS`。

## 3. 检索范围与实际命中

| 检索面 | 范围 | 结果 |
|---|---|---|
| git 提交历史 | `git log --follow -- <路径>`（两文件） | 见上表「提交数」：README 1 个提交、`known-limitations.md` 0 个提交 |
| 未引用对象 | `git fsck --unreachable`（e417 轮已跑） | 无匹配上述链头/悬空 SHA 的 blob |
| 验收与外发材料 | `docs/` 全树 + 验收目录 9,521 个文件逐字节比对 | 仅 1 处命中：`12f25fd6` = `codex-fix-20261105-state/unowned-known-limitations-observed.md`（与 `known-limitations.md` 某历史态相关，但不能替代原始字节序列） |
| 台账自身 | `evidence-index.json` 全部 `sha256_revisions` | 只能看到「声称过的 SHA」，看不到对应字节 |

**状态：`UNRECOVERED`（在上述已检索范围内未找到）**。这不等于「任何地方都不存在」，
但继续无限期等待已被裁定为不可接受，因此按声明路线向前推进。

## 4. 前向链起点（不得冒充早期快照）

以下字节是**本次采集的当前状态**，作为今后修订链的起点；它们不能证明任何更早状态，
也不能用于给历史条目背书：

| 路径 | 采集时点（Asia/Shanghai） | 字节 | SHA-256 |
|---|---|---|---|
| `README.md` | 2026-11-17T16:07:03+08:00 | 4672 | `d999d777e543fc8640343c7240d33bba7937dac85bd10eb6c1b3c68b89bab31c` |
| `docs/user/known-limitations.md` | 2026-11-17T16:07:03+08:00 | 18264 | `3ae38719b0afca2b3799b53d19fd2dbf71e98f9cc749611d5d70a3c4f6f37314` |

今后对这两个文件的每次修改都必须登记 `sha256_previous` → `sha256_current`（`scripts/check_revision_chains.py`
会检查新边是否接在上述起点的链头上）。

## 5. 未闭合项

链检查的汇总（同一次运行）：`edges=41`、`paths=10`、`discontinuous=2`、`schema_counts={"ok": 41, "incomplete": 6}`、`unparsed=1`。

- **6 条修订记录缺 `previous`/`current` 之一**：检查器目前只给计数，明细未逐条导出（不臆造 id）；
- **1 条记录没有 `path`**：`e73`（`prev=3dfd3143…`、`cur=fec5dca2…`，`path=null`），无法归属任何链；
- 上述缺口**不被本声明关闭**，也不从任何分母里剔除。

## 6. 裁定入口与边界

- 裁定：`2026-11-17-codex-e423-adjudication.md` §2（选项 A 获准）。
- 允许：制作声明登记、v2 候选快照/对照材料、从本次采集起建前向链。
- 不允许：补造历史字节、把旧 FAIL 改写为 PASS、从分母剔除缺口、为让电池转绿而改预期、
  正式迁移/默认门切换（另需具名复核）。
- R-30 状态：**open**；playbook 的候选构建不再以它为前提（与构建解耦）。
