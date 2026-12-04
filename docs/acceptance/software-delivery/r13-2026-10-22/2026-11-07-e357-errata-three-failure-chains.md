# e357 勘误：P8 四个失败不是单一根因

- 日期：2026-11-07（Asia/Shanghai）
- 依据：`2026-11-07-codex-e357-adjudication.md`（用户裁定，四败复现成立、「KB 单一根因」不通过）
- 性质：**追加式勘误**。不覆写、不移除 e357 原条目与原日志；本文件分列更正点，原条目保留原身份并指向本文件。
- 范围：只改归因与引用措辞。**不改** KB、冻结件、测试期望，不重跑 P8 或全量。

## 1. 保留（裁定认可）

- `pytest tests/test_phase8_marriage_capability.py -q` 的复现记录成立：**4 failed / 80 passed / 3.14s**，四个失败 ID（`:580` `:649` `:1193` `:1206`）与 e323 基线登记一致。
- 当前生产库**不满足** `phase8_freeze_manifest.json` 的字节身份：manifest `115bace4…`、生产库 `3bed354c…`。这一点仍然成立。
- 修改人与修改时刻未知的表述保留。

## 2. 撤回：单一根因（KB 漂移）

原 e357 标题/summary 写「单一根因：KB 在冻结后被改动，四个失败是同一漂移的四个症状」。裁定独立复算后分列为**三条依赖链**：

| 失败断言 | 独立核证 | 可成立的归因 |
| --- | --- | --- |
| L580 equivalence 重生成等于冻结件 | 59 条查询中 **6 行变化**（summary 53/59、fallback 0）；两次重生成逐字节一致 | live/snapshot 查询结果与旧等价性产物不一致 |
| L649 probe 重生成等于冻结件 | 58 项中 **19 项变化，全部 dayun**，其余 39 项相同；两次持久 JSON 字节相同 | **引擎计算输出**与旧 probe 不一致；`run_probe` 不读 KB（禁止 `sqlite3.connect` 后连接数 0，输出不变）→ **不能归因于 KB** |
| L1193 / L1206 reconciler 返回 0 | 同一 reconciler 本轮 exit 1，仅 `knowledge-base/bazi_kb.db` 的 raw_bytes 校验 FAIL | 同一 manifest 身份失败被两条测试分别调用，**不是两个新的产品缺陷** |

## 3. 撤回：原日志里 `subtype_split.json` 失败

e357 声称 reconciler 同时报 `FAIL subtype_split.json SHA 一致 (json_canonical)`。归档原日志两次都明确是 **ok subtype_split.json SHA 一致 (json_canonical)**；本轮只读 reconciler 同样是 ok，只有生产库 raw_bytes FAIL。该错误归因以本勘误撤销。

另：单测名 `test_double_run_byte_identical` 的断言实为「重生成 vs 冻结件」，**不能**据其失败宣称「两次当前执行不一致」；裁定对两条生成路径各做两次，均字节一致。

## 4. 撤回：「此前从未核证」「新增独立输入」

- e99 已记录 manifest `115bace4…` 与生产库 `3bed354c…`，并分列 equivalence / probe / raw_bytes 三条失败链。
- e109 已核证同一组六查询（0026/0002/0077/0122/0100/0099）的类别差异。
- e110 已对 19 项大运差异留独立依据。
- `2026-11-03-codex-r193-adjudication.md` §6.1 已写「四个失败是旧 KB 字节、旧 probe 字节及同一 reconcile 链的两次失败」，并否定了「live 旧、snapshot 新」的倒置解释。

## 5. 撤回：由三份哈希与 mtime 推定「冻结后改库」

三份 raw SHA 不同只证明**当前生产库不满足原 manifest 字节身份**。`kb_snapshot.db` 是由 SQLite backup 后**删去排除表、切换 journal 模式**生成的裁剪快照，与生产库角色不同，raw SHA 不同本身不是异常，也不构成「内容在冻结后被修改」「谁改的」「先后顺序」或「哪边正确」的证明。同类 KB 身份差异在 e99 已出现。

## 6. T7 引用口径（同步到决策包）

- 沿 r193 原裁定：**保留原冻结链 + 独立 v2 候选推进**，不为未定问题新造 A1/A2/B 总开关。
- 引擎侧单独更新**不能**使原链全部通过，也**不应承诺**解决全部四个失败。
- 不称「再冻结一概作废 F 矩阵与全部 P8 证据」；只有实际变更到的依赖才需要新版本重新绑定并验证。
- 不为迎合旧 snapshot 改生产分类。

## 7. 未做

- 未重跑 P8 或全量；未改 KB、冻结件、测试期望、Q2 包、发布件或水位线。
- 未做模型调用、构建/安装、清理或 Git 写入。
