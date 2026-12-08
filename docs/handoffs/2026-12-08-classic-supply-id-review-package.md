# 2026-12-08 — S1 定值复审包（非裁定）

日期：2026-12-08（Asia/Shanghai）。事项：用户 m11383「动手吧，先做第 1 步的定值复审包」。
性质：**只读复审证据包**，不是裁定、不是批准、不是人工验收。签字与否由用户决定；本文件不改任何常量、不改代码、不提交。

复审对象：`SUPPLY_ID = 51ae73630a23c449101131819f58e4ffee81820e995b244633ff5b09322068cd`（12-03 §2 ④ 记录的「可复现候选值」）。
对照条款：[ADJ-20261130-002](2026-11-30-classic-supply-identity-contract.md) §1–§2、[ADJ-20261130-003](2026-11-30-classic-report-fault-and-pin-review.md) §2、[12-03 五项自裁](2026-12-03-classic-supply-identity-resolutions.md)、[11-28 供给 v3 决定](2026-11-28-classic-rules-v3-contract-decisions.md) §4。

## 1. 复算相等：两条独立路径逐字节一致

| 路径 | 实现 | 结果 |
|---|---|---|
| A | `scripts/build_classic_supply_manifest.py`（仓库生成器） | `OK 1275 B / 51ae7363…（7 成员）` |
| B | `.tmp/review_supply_20261208.py`（本轮新写，**不 import 生成器**，自行规范序列化，词表直接从 `api_server.py` AST 取） | `1275 B / 51ae7363…`，与模块常量 `byte_equal=True` |

`verify_manifest()` 独立进程复核 → `(True, '51ae7363…', 1275)`；`verify_algo_params()` → `(True, '87170ea5…', 309)`。

规范口径（两路径相同）：UTF-8、`sort_keys=True`、`separators=(',',':')`、`ensure_ascii=False`、无尾换行；清单结构 `{book_order, members, schema="classic-supply-manifest-v4"}`，成员键 `{bytes, items, kind, name, sha256}`，`kind="file"` 另带 `path`。

## 2. 逐成员身份（7 件，实测）

| # | name | kind | bytes | items | sha256 |
|---|---|---|---|---|---|
| 1 | `rules/qiongtongbaojian` | file | 906,027 | 2,312 | `894901a1a6e9095d7201245fbe4231b94c4e09d36aea372ff9090c26502c5007` |
| 2 | `rules/zipingzhenquan` | file | 70,724 | 156 | `be6c01562f7f47d337715801a64d4161ab24e4f9dbe6692e03222b6623230a43` |
| 3 | `chapter/qiongtongbaojian` | derived | 1,627 | 106 | `3e31b096931df8060c153ec3a7b125f26e72967418baef7cf528807242db12bb` |
| 4 | `chapter/zipingzhenquan` | derived | 613 | 21 | `8a733fa83173fe14cf1a41d0ef152e590916c428521e209323d94dceb6bb0803` |
| 5 | `excluded_rule_ids` | derived | 601 | 40 | `37e3ae553a6828ccfb13e9236248f54659469db92a5807e18dbaeed71cd88802` |
| 6 | `chapter_corrections` | derived | 461 | 7 | `4b2c509d63db5544f34baef9a24c4bf0705e3174c1b9a7bef5d442167e690be1` |
| 7 | `topic_kw_map` | constant | 296 | 8 | `a97da766c207d915e7513b325f9a69c76e0c97a01e0f8f0996977d3a45ef127d` |

来源树（逐件，文件成员给 Git blob OID 与最后改动提交；OID 与 SHA-256 分列，不混称）：

| 成员 | 盘上路径 | Git blob | 最后改动提交 |
|---|---|---|---|
| 1 | `knowledge_base/classic_texts/qiongtongbaojian/all_rules.json` | `dc10d5749821e930a4ccb4af99ed25866094d0c5` | `f64a25dd` 2026-08-16 |
| 2 | `knowledge_base/classic_texts/zipingzhenquan/all_rules.json` | `6ccf684bc1bc393050e5b2d7c95884c324648e42` | `d5b33aa4` 2026-08-10 |
| 3 | 派生：`rules/qiongtongbaojian` 的 `source_chapter` 去重排序（107 章名；0 条规则缺该键） | — | — |
| 4 | 派生：同上（21 章名） | — | — |
| 5 | 派生：见 §3（本轮首次给出可复算判据） | — | — |
| 6 | curated 常量，非派生（见 §4 缺口） | — | — |
| 7 | `api_server.py:2965` 赋值字面量 → AST 提取；`api_server.py` 146,584 B / `8da7f8349a798e35c5b2c0c54842fb334510deb0e59079258e0f1cb7739c04e5` / blob `34d370616ae8e15c1d08dfec59e307f6c9ae1d61` | — | — |

`topic_kw_map` 的运行时绑定：`api_server.py:2965` 是**唯一**赋值点（AST 扫描 1 处），8 键 = `career|health|liunian|marriage|name|overview|sihechu|wealth`；`:3011` 以局部变量传入 `_kb_query_for`（定义在 `:1995`）。模块常量只作身份，**不被运行时 import**；运行时表一改，重算即失配——这正是绑定成立的含义。

## 3. 排除集：本轮首次给出可复算判据（新增证据）

原状（12-03 §2 ①）把 `excluded_rule_ids` 当作 curated 常量，生成器只重算它自己的字节，等于自证。本轮补上独立判据：

**判据**：取每条规则的 `original_text`，去掉全部空白字符后，统计它出现在多少个**不同的分章 raw 文件**（`raw_*.txt`，不含 `raw_full.txt`）中；≥2 个文件即排除。

| 项 | 实测 |
|---|---|
| 规则总数 | 2,468（穷通 2,312 + 子平 156） |
| 归一化后零命中 | **0** |
| 命中 ≥2 文件 | **40**（穷通 39 + 子平 1） |
| 与常量集合比较 | **相等**（`only_const=[]`, `only_derived=[]`） |
| raw 集 | 分章文件 **114**（穷通）+ **58**（子平） |
| raw 集摘要（名字+归一化文本 SHA 的有序拼接） | `f658000c38242217c706d8471ba2190cc816c8da003113d0c81fa9eee2cf1fb6` |

两条必须披露的边界：

1. **不归一化就复算必错**。按字面子串匹配，34 条规则的 `original_text` 在 raw 中 0 命中（穷通 4 + 子平 30），因为它们跨段落换行（例：`zpzq_007_001` 的原文在 raw 里被空行切断）。按字面判据会得到 76 条排除集，与常量不符。归一化是判据的一部分，必须与判据一起登记。
2. **同文件重复 2 条的读法差异**。`qtbj_007_007`、`qtbj_009_006` 在**同一文件**内各出现 2 次：按「跨文件」判据不排除（现状），按契约 §甲「独立字节区间、全域非唯一即排除」的字面读法应排除（则集合为 42，`SUPPLY_ID` 随之改变）。本文件不代裁，列为未决项 D1。

## 4. 来源获准：与「复算相等」分开判

ADJ-003 §2 六项要求逐条对照：

| 要求 | 现状 | 判定 |
|---|---|---|
| 确切字节，或可读路径 + 确定性重建配方 | 路径 + 生成器 + 本文件 §1/§3 判据 | ✅ |
| 长度与完整 SHA-256 | 1275 B / 51ae…；逐成员见 §2 | ✅ |
| 七成员来源树 | §2 表；规则文件给到 Git blob | ✅（raw 未绑，见下） |
| 逐成员批准依据 | 见下三分句 | ⚠️ 部分 |
| 算法版本与运行时词表绑定方式 | `classic-select-v1`；`ALGO_PARAMS.terms=["topic_kw_map"]`；AST 绑定 | ✅（但算法半身未审定，见 §5） |
| 复算相等与来源获准分开判 | 本文件 §1 与 §4 分列 | ✅ |

「批准依据」三项分述：

- **成员 1、2（规则文件）——未获准，且有明确禁令。** [11-28 §4](2026-11-28-classic-rules-v3-contract-decisions.md) 原文：「不得以实现时工作树现值自签取代独立批准，**不裁定将现行 2312 自动替代冻结 2373**」；[同日合成片 §4](2026-11-28-classic-rule-supply-synthetic-slice.md)：「现行穷通 2312 与冻结 2373 **不默认为同一快照**」。冻结 2373 的规则文件**不在本工作树内**，无法就地比对。故：签下 `SUPPLY_ID` 在效果上就是把 2312 定为供给快照——这一步 11-28 明令不能「自动」发生，只能由用户显式裁定。**这是本次唯一真正的阻断项。**
- **成员 3、4（章表）——派生自 1、2**，随 1、2 的结论；派生口径（按章名去重、不按序号合并）已于 12-03 §2 ② 证伪旧值并修正，本轮复现 106 / 21。
- **成员 5（排除集）**——本轮已可独立复算（§3），判据写死；剩余读法差异见 D1。
- **成员 6（章题修正）**——7 行、记录合计 141 条，全部为穷通章题；盘上无修正前快照，**条数不可独立复算**（现行 `source_chapter` 残量 25/32/27/32/16/14/24，与 `rules` 字段不是同一分母）。其身份只能钉字节与行数，不能钉「141 条」这个数。
- **成员 7（词表）**——绑定 `api_server.py` 当前字面量，非外部批准；`api_server.py` 变则身份变。

未绑定项（12-03 §3 已声明，本轮复核仍成立）：raw 集未进清单；redirect 层盘上无对象；`chapter_list.txt` 仍是孤儿。

## 5. 与 12-03 记录的两处差异（新增披露）

1. **算法半身现在是 `(b)` 版，且无任何裁定记录。** 12-03 文件只处理清单五成员，未涉 `ALGO_PARAMS`。当前代码为 309 B / `87170ea5…`（`separator` 为单字符 U+0000），而契约 §2 要求 `ALGO_VERSION` 与 `ALGO_PARAMS_SHA` **独立审定**。仓库内查不到任何批准 `130f70b7…`→`87170ea5…` 换定的裁定文件，只有 `classic_supply_identity.py:25` 的一行注释「2026-12-02 换定为 (b)」。故 token 的 `algo=classic-select-v1:87170ea5…` 这一段目前是**未审定候选**。
2. **12-03 记的「59 passed」只在 UTF-8 下成立。** 本轮实测：`PYTHONUTF8=1` → 59 passed；默认（GBK）→ **57 passed / 2 failed**（`test_api_supply_decision_off_matches_legacy_bytes`、`test_api_supply_decision_failure_degrades_to_unverified`），根因是测试子进程 stdout 编码与父进程 `encoding="utf-8"` 解码不一致。这不是产品回归，但会让门禁在默认环境下假红。（**已修**：见 §11，修后两种编码下结果一致。）

## 6. 候选 → 批准：签字到底改什么

| 项 | 不变 | 变化 |
|---|---|---|
| `SUPPLY_MANIFEST_JSON` 字节 / `SUPPLY_ID` 值 | 1,275 B / `51ae…` 逐字节不变 | 无 |
| 代码 | — | 仅注释/状态措辞（「候选」→「批准」），一次小改，需另行授权 |
| 生效面 | — | 开态测试记录自此可引用该身份归档 |
| 若同时改排除集（D1）或绑 raw | — | `SUPPLY_ID` 变新值，全部重算重签 |

建议：先签现状（含 §4 的缺口声明），排除集与 raw 绑定另立议题。合并签会让旧证据全部作废。

## 7. 未决项（需一句话）

- **D1 排除集读法**：接受「跨文件非唯一」（现状 40，两条同文件重复不排除），还是「独立字节区间非唯一」（42）？
- **D2 语料快照**：显式裁定「以现行 2312 为供给快照，取代冻结 2373」，还是先对账 2373（需提供冻结快照）？
- **D3 算法半身**：`ALGO_VERSION` / `ALGO_PARAMS_SHA`（309 B / `87170ea5…`）是否随本次一并签？现无裁定记录。
- **D4 raw 绑定**：本次签字是否显式接受「raw 不绑」（记入缺口），还是先绑再签？

## 8. 执行与禁止范围

已执行（全部只读，加三处文档写入）：生成器 `--check`、独立第二实现、排除集判据复算、`git ls-tree`/`git log` 取证、三个测试文件两种编码各跑一次、新建本文件与 `.tmp/review_supply_20261208.py`、`adjudication-index.md` 加一行入口。

未执行：未改 `classic_supply_identity.py` 任何常量、未改 `api_server.py`、未改测试、未启用 `BAZI_CLASSIC_SUPPLY`、未跑模型、未提交、未推送、未动 W-18/011/goal-41816b10。

## 9. 复现命令

```bash
.venv/Scripts/python.exe -B scripts/build_classic_supply_manifest.py          # 期望 OK 1275 B / 51ae…（7 成员）
.venv/Scripts/python.exe -B .tmp/review_supply_20261208.py                     # 期望 byte_equal=True
PYTHONUTF8=1 .venv/Scripts/python.exe -B -m pytest \
  tests/test_classic_supply_identity.py tests/test_classic_rule_supply.py \
  tests/test_classic_supply_wiring.py -q --basetemp=.tmp/pb-review               # 期望 60 passed（外层带不带 PYTHONUTF8 一致，见 §11）
```

## 10. 下一步

你签字（或指出 D1–D4）→ 我另开一份 ADJ 文件记录定值生效日期与四个未决项的处理，再按 §6 做那一处注释/状态改动（单独授权）。在此之前，`SUPPLY_ID` 仍是候选值，开态证据不得引用它归档。

## 11. 补记：测试环境编码固定（2026-12-08 11:23）

事项：消掉 §5「发现二」——`tests/test_classic_supply_wiring.py` 在默认 GBK 环境下假红。

改动（只碰这一个文件，三处）：

- 探针片段内加 `sys.stdout.reconfigure(encoding="utf-8", errors="replace")`（子进程 stdout 侧）；
- `_run_probe()` 给子进程 env 加 `env["PYTHONUTF8"] = "1"`；
- 新增 `test_probe_output_independent_of_outer_utf8_flag`：外层去掉 / 带上 `PYTHONUTF8` 各跑一次探针，结果 JSON 必须逐字节相同；失败消息直指「固定点必须留在 `_run_probe` 内部」。

依据（本轮实测，直接看子进程 stdout 字节）：

| 配置 | 子进程 stdout 首字节 | 结果 |
|---|---|---|
| 无任何固定点（cp936 默认） | `d6d0 cec4 b2e2 cad4`（GBK） | 父按 utf-8 解成 U+FFFD → 两条中文内容断言假红 |
| 仅 `reconfigure` | `e4b8 ade6 9687 e6b5 8be8 af95`（UTF-8） | 绿 |
| 仅 `PYTHONUTF8=1` | 同上（UTF-8） | 绿 |

即两个固定点各自都够用，同时保留属冗余而非必需，将来可择一删除。

验证：

- 单文件：`24 passed`（默认环境一次、`PYTHONUTF8=1` 一次）；
- 三文件：`60 passed`（两种外层编码各一次）；
- 负控：把上述三行从 `.tmp` 副本删掉后跑默认环境 → `3 failed / 21 passed`，失败项恰为两条中文内容断言 + 新守门用例，证明该用例真能拦住回退。

范围与限制：未改产品代码、未改任何常量、未动 `BAZI_CLASSIC_SUPPLY`。`AGENTS.md` 中「不要给外层进程设 `PYTHONIOENCODING`」仍然有效——本次固定点位于子进程侧，与其不冲突。
