# Phase 8 重冻结勘误（2026-12-03）

- 范围：`docs/phase8/marriage-capability/` 的 5 条 pin + `provenance.json` 派生投影。
- 依据：2026-12-02 可信基线把 4 条 phase8 测试归因为冻结产物漂移；用户于 2026-12-02/03 批准「重生成 + 重钉」，不回退任何算法。
- 本文只记录**已执行的事实**。未改动任何生产代码、KB 目录代码或冻结算法。
- 文件名按实际执行日取 `20261203`（方案阶段曾写作 `20261202`）。

## 1. 漂移的根因（两支，互不相关）

### 1.1 `knowledge-base/bazi_kb.db`：分类归一 + 新表

- 旧 pin `115bace4efa66fd82455dc4e8c79610d7f6c751585e47769583caaf1ab7fb83e`（2026-08-13 冻结，commit `0f74de27`）；磁盘实际 `3bed354c0bf9b67c9ddf7a1d8b0a1d8037a6cb2a97f10f3a4f8b3feb24d968d6`，757,760 B，mtime 2026-10-21 18:13:40。
- `bazi_kb.db` 被 `.gitignore:9` 忽略，**从未进 Git**；8 月那份已不存在，无法重建（也没有意义重建）。
- 差异是**有意的设计变更**，不是损坏：
  - 分类别名归一：`knowledge-base/bazi_kb.py:60-63` 的 `_GEJUE_CATEGORY_ALIASES = {"婚姻断诀": "婚姻", "大运流年诀": "流年", "寿元疾厄诀": "疾病"}`；旧名仍被 `knowledge-base/search_gejue.py:161-162` 作为别名接受（向后兼容）。
  - 当前库 15 表，旧库 12 表；新增 `wuyun_liuqi`(22) / `yangzhai`(10) / `ziwei_patterns`(60)。
- 结论：旧库不可恢复、不必恢复 → 只能按当前库重钉。

### 1.2 `computability_probe.json`：节气取源修正（与 DB 无关）

- 旧公式（`_solar_term_jd()` 近似）与 `knowledge-base/solar_terms.json`（4,872 条，1899–2101，钟点齐全）偏差可达 2 天。
- 例 `mingli_ftb_0002`（1974-04-28 16:40 男 顺排）立夏：表值 05-06 05:33，近似公式 05-08 07:53 → 起运天数旧值 10.33 是错的。
- 回退等于把已验证的 2 天误差栽回去，且会让 12% 案例起运岁偏近一年 → 选择重冻结。

## 2. pin 变更（manifest `docs/phase8/marriage-capability/phase8_freeze_manifest.json`）

| 路径 | 策略 | 旧 | 新 | 大小 |
| --- | --- | --- | --- | --- |
| `knowledge-base/bazi_kb.db` | raw_bytes | `115bace4…` | `3bed354c0bf9b67c9ddf7a1d8b0a1d8037a6cb2a97f10f3a4f8b3feb24d968d6` | 757,760（不变） |
| `…/kb_snapshot.db` | raw_bytes | `071504d2…` | `8b013245b6092261d8d9163bcbc0b9d571bdd0c6bc5d2253e6e5a3e9a9de7985` | 757,760（不变） |
| `…/kb_equivalence.json` | json_canonical | `0203cc74…` | `ff7e548f1b17d88713edc00f5e4c63e1e3a1802ce8cca1fab05f7042afbbbd97` | 21,950（不变） |
| `…/computability_probe.json` | json_canonical | `dd73b7d6…` | `0f7e22ac5ea81421afe8b345964ce8cfba42e49b90d744fdb6745feab1245693` | 45,978（不变） |
| `…/provenance.json` | json_canonical | `92aa6c24…` | `cbfec94b9bd580648068ec63b6628400da6ea442098e811f2488e9520832ae78` | 6,038（不变） |

- manifest 自身：5,693 B，28 条 entry，28 条 SHA 全部与磁盘复算一致；与 `HEAD` 相比**只改这 5 条 sha**，路径集不变。
- 全部 5 个文件**字节数不变、只有内容变**，符合「同一 schema 下数值/哈希替换」。
- 文件级原始 sha（非 manifest 口径）：manifest `fc579abe…` → `21715a81782bdef5df2606dd0fa42f773bbeb31eeba17bfe27dedb2266dc5a4f`；provenance `ba15c735…` → `79185177f848666cc86660ebcefe78ac41f8f6a0d9b3c4de463cc72b01fc3a29`；kb_equivalence `c04bda6e…` → `9d65d456a53e99fd6767f1fa18c64c329993c7c4ec493912c66ae65cd2b36614`。
- `kb_query_set.json`（`e5644f90…`）与 `classic_texts_freeze.json`（`1f9fb494…`，`frozen_commit=a06a3373a9aca926c104534dd0a441e9af0a6fea`，8 个 classic_texts blob 全部存在）被脚本重写但**字节完全相同**，证明该步幂等。

## 3. 数据漂移实据（probe）

- 四态分布不变：`{"computable": 39, "no_interface": 19, "total": 58}`。
- 变更项 **19/58**，全部是 `dayun` 项（19 个 dayun 项 100% 变化）；`liunian` 19 项、`sihua` 19 项（no_interface）、`other` 1 项**零变化**；四柱变化 **0**。
- 19 个案例：0002、0007、0017、0051、0063、0076、0077、0085、0092、0097、0099、0101、0102、0106、0107、0108、0124、0125、0143。
- `days_to_junction` 示例：0002 10.33→8.23；0051 14.24→12.15；0063 28.61→29.72；0101/0102 26.6→24.51；0106/0107/0108 12.82→10.7；0143 3.81→3.54。最大位移 −2.09（0101/0102），最小 +0.01（0017）。
- 起运岁变化 5 例（0002 3→2、0007 4→3、0106/0107/0108 4→3），其余 start_age 不变，仅窗口内 `years` 边界随之平移。
- 双跑字节一致：连续两次运行 `cmp` 相同（`DOUBLE_RUN_BYTE_IDENTICAL=YES`），`current_*` 墙钟字段仍被排除。

## 4. KB 快照与等价性（重跑语义说明）

- `kb_snapshot.db`：由 `p8_kb_snapshot.py` 用 SQLite backup API 从**当前** `knowledge-base/bazi_kb.db` 复制后 DROP 三张非审计表（`ziwei_patterns`、`yangzhai`、`wuyun_liuqi`）；12 表 = 11 张 `SNAPSHOT_TABLES` + `sqlite_sequence`；`PRAGMA journal_mode=DELETE`。
- 行数与源库一致：`gejue` 976 / `shishen_combos` 1425 / `shensha` 81 / `nayin` 60 / `bingyao` 34 / `xiangyi` 22；分类已归一（婚姻 36、流年 43、疾病 42）。
- `kb_equivalence.json`：`{"total": 59, "ok": 59, "fallback_used": 0}`。该文件的定义是「快照忠实复现源库查询语义」——重跑是复制当前源库再逐查询比对，**不是自证循环**；此处只证明复制保真，不证明查询结果本身正确（正确性归 C1/评测链）。

## 5. 验证证据

- `python docs/phase8/marriage-capability/p8_reconcile.py` → **exit 0**，7 段全 ok，`manifest_disk` 28/28 条 SHA 一致，无 FAIL。
- `python -m pytest tests/test_phase8_marriage_capability.py -q --basetemp=.tmp/pb_p8` → **84 passed in 3.04s**（含原先失败的 4 条：manifest 漂移门、双跑字节一致门等）。
- 未改动：`bazi_calculator.py`、`knowledge-base/*.py`、`solar_terms.json`（`git status` 中这些 M 均为本次之前的既有改动，非本轮产生）。

## 6. 环境变更披露（必须看）

- 本轮执行时 `G:\project\agent\.venv` **已不存在**（2026-12-02 15:22 基线运行时还在，依据基线日志中的 `G:\project\agent\.venv\Lib\site-packages`）。全盘 `/g/project` 下未找到任何 venv。
- 因此本轮全部命令改由系统解释器执行：`C:\Users\Administrator\scoop\apps\python\current\python.exe`，Python **3.14.6**，pytest **9.1.1**。
- 该环境缺 `fastapi` / `pydantic` / `chromadb` / `sentence_transformers` / `lunar_python`，**无法重跑全量套件**；phase8 脚本与测试均为 stdlib，故本条验证链不受影响。
- 基线遗留 9 条失败的处置：4 条 phase8 由本次重冻结消除；5 条 cp936 已证伪为纯环境问题（`PYTHONUTF8=1` 原样重跑 5 passed），未改代码。
- 结论：数值口径以本环境重算结果为准；若将来恢复 `.venv`（3.11/3.12），需重跑 `p8_probe.py` 并核对 45,978 B / `0f7e22ac…` 是否仍成立——若不同，说明解释器参与了数值路径，届时应以一致性为准另行裁定。

## 7. 已知副作用与未做事项

- 8 月的 `kb_snapshot.db` 内容只剩 Git 历史：还原 `git checkout HEAD -- docs/phase8/marriage-capability/kb_snapshot.db`（HEAD blob 即旧 pin `071504d2…`）。
- 三个派生审计件 `knowledge_audit.jsonl`、`classic_texts_search_results.json`、`fts_behavior_probe.json` **仍描述 8 月旧库**，本次未重跑（未获授权）。若要求阶段内一致，需单独批准重跑。
- 未提交、未推送：`git status` 中本轮的改动只有这 5 个文件（`M`）+ 本勘误（`??`）。
- 回滚：`git checkout HEAD -- docs/phase8/marriage-capability/{computability_probe.json,kb_snapshot.db,kb_equivalence.json,phase8_freeze_manifest.json,provenance.json}`；回滚后 `p8_reconcile.py` 会重新报 `manifest_disk` FAIL，属预期。`knowledge-base/bazi_kb.db` 不在 Git，无法回滚，本也不需要回滚。

## 8. 未决项

1. 三个派生审计件是否重跑以与当前库一致。
2. 是否提交本组变更（`docs(phase8)` 一类提交信息），需用户明示授权。
3. `.venv` 缺失的原因与恢复方式（重建 `python -m venv .venv` + `pip install -r requirements-dev.txt`）需用户确认后再动。

## 9. 附记：环境恢复与 pin 复核（2026-12-03 下午）

- `.venv` 已重建：解释器 `G:\project\.pythons\cpython-3.13.18\python.exe`（Python 3.13.18，python-build-standalone 20261110 `x86_64-pc-windows-msvc-install_only`）。依赖按仓库根**未跟踪**的 `requirements-lock.txt`（154 个精确 pin）安装，`uv pip install` 退出 0。该 lock 含 `numpy==2.5.1`（要求 Python>=3.12），故不可能建在 3.11 上；实测 3.13 下解析零冲突，判断它冻结的就是原 `.venv`。就位版本：`fastapi 0.136.3`、`chromadb 1.5.9`、`sentence-transformers 2.7.0`、`torch 2.13.0+cpu`、`pytest 9.1.1`、`pypdf 6.21.2`、`skyfield 1.55`、`mcp 1.28.1`（`mcp.server.fastmcp` 可导入）。
- §6 的 caveat 已消除：`p8_probe.py` 在 Python 3.11.18 与 3.13.18 上各重跑一次，产物均为 `0f7e22ac5ea81421afe8b345964ce8cfba42e49b90d744fdb6745feab1245693`（45,978 B），与落盘件逐字节相同；`tests/test_phase8_marriage_capability.py` 在 3.13 上 84 passed（2.81s）。解释器未参与数值路径。
- **更正 §6 一条错判**：基线 9 条失败里的 5 条并非全部是 cp936 编码问题。`tests/test_phase6_6b1.py::TestCLIEntry::test_dry_run_from_cli` 与 `tests/test_phase6_6b1.py::TestFullSuccessPath::test_dry_run_returns_zero` 的真实原因是工作树缺 `benchmark/datasets/baziqa_contest8_2024_holdout_enriched.jsonl`：`git status` 显示 8 个 `benchmark/datasets/**` 被删除（`baziqa/README_SOURCE.md`、2024/2025 两个 contest8 holdout、`baziqa_domain_subsets/{annual_fortune,health,relationship,unknown}.jsonl`），目录 mtime 2026-12-02 17:21，早于本次会话。这 2 条在任何解释器下都会失败，与编码无关；另 3 条才是子进程 stdout 按 cp936 解码造成的假失败。
- 未做：8 个被删数据文件未恢复（属用户工作树既有状态，不在本任务授权内）；三个派生审计件未重跑；未提交。
