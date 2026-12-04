# 2026-12-03 — 经典供给身份五项待裁：代理自裁与清单重算

日期：2026-12-03（Asia/Shanghai）。状态：**工程裁定（代理按用户 m09108 授权自裁）**，不是人工最终验收，不等于 Codex 复审通过。

## 0. 事项与授权

Codex 本轮不可用，用户明示"你根据分析和逻辑，还有网络资料，逐个进行解决"，授权代理对五项待裁（① 清单字段 ② 子平章表 20/21 ③ 章题修正与 redirect ④ SUPPLY_ID 定值 ⑤ 写面与测试运行）逐项裁定并落地。本文件记录结论、依据与新增证据；历史裁定（尤其 [身份契约](2026-11-30-classic-supply-identity-contract.md)）原文保留，仅在其留白处定值。

## 1. 先落一个可复核的生成器（本轮新增能力）

原缺陷：仓库内**没有**清单生成器。全盘 `grep -rl "chapter/qiongtongbaojian"` 只命中 `tests/test_classic_supply_identity.py`，克隆侧零命中——清单只能靠写常量维护，直接违反契约 §1"仅把批准值写进模块不能证明已核验"。

新增 `scripts/build_classic_supply_manifest.py`（只读，默认核对；`--print` 输出字面量；`--write` 只改三个常量与一行注释）。派生口径：

- `rules/<book>`：`all_rules.json` 原字节 + 规则条数。
- `chapter/<book>`：`rules[].source_chapter` **按章名**去重后排序。
- `excluded_rule_ids` / `chapter_corrections`：curated 常量即权威文本，重算长度与摘要。
- `topic_kw_map`：从 `api_server.py` 的赋值字面量 AST 提取后规范序列化（钉的正是线上拼检索词的那张表）。

## 2. 逐项结论

### ① 清单字段：维持 5 字段（file 成员另加 `path`），不改

成员键为 `{name, kind, bytes, items, sha256}`，file 成员多一个 `path`。**不删 `name`**：它是 derived/constant 成员的唯一身份键，删掉后这些成员在清单里无法寻址。`path` 只对能落盘的 file 成员有意义，故不做成统一字段。结论：现行结构即"v4 五字段 + file 的 path"，无需变更。

### ② 子平章表：21，不是 20（已修）

实测：`zipingzhenquan/all_rules.json` 的 distinct `source_chapter` = **21**，规范序列化 **613 B / `8a733fa83173fe14cf1a41d0ef152e590916c428521e209323d94dceb6bb0803`**；清单原写 20 / 586 B / `c7852170…`。

复现旧值以定位根因（反例证伪而非猜测）：按**章节序号**去重、保留首次出现、再按章名排序，序列化得 **20 项 / 586 B / `c7852170a2ebbbc7a8c9771e4d1f09fd6b4d73efc699fcb7094b6aae59c8c4a9`**，与钉值逐字节吻合。故旧生成器是按序号合并的。

该口径是缺陷：`三十九、论偏官`（1 条规则）与 `三十九、论偏官格`（11 条）是两个真实章节，按序号合并后前者规则在章表里无章可查。改为按章名去重（`sorted(set(names))`）后：穷通章表**不变**（106 / 1627 B / `3e31b096…`，因为穷通章名无序号前缀），子平变为 21 / 613 B / `8a733fa8…`。一处口径改动，两书一致，blast radius 限于子平成员。

### ③ "7 条章题修正是否替换 30 条 redirect"：前提不成立，按不替换处理

盘上**不存在** redirect 表，证据：`knowledge-base/*.py`、`scripts/*.py` 内 `redirect` 仅命中无关 HTTP 语义；`docs/handoffs` 93 份文件 20 处命中全部与本章无关；`refs/codex/turn-diffs/...` 唯一检查点树内无任何 supply 文件。既无表，就不存在"替换"关系。

`chapter_corrections` 的实况：7 行，`{actual, claimed, rules}`，`rules` 合计 141，**全部是穷通章题**（三春/三夏/三秋甲乙木、五月丙火、三春戊土等）；子平 0 条。它是"勘误记录"，不是映射层，且按书限定，不会改写子平章表。结论：修正保持 7 条、只作用于穷通；不引入 redirect 层，不伪造空成员（空成员是无消费方的死字段）。

### ④ SUPPLY_ID：重算为新值，长度不变

子平章表 586→613（`"items":20`→`21`，`"bytes":586`→`613`），两处数字位数相同，清单总长**仍为 1275 B**：

- 旧 `SUPPLY_ID`：`5aba9626569ac8b196fb43c2b23668bb5b53c77e0534cb22eaa8d095eab38575`（**从未被任何裁定批准**，契约 §1 明写"本次未批准任何具体供给摘要"）
- 新 `SUPPLY_ID`：`51ae73630a23c449101131819f58e4ffee81820e995b244633ff5b09322068cd`

生成器 `--check` 通过：`OK 1275 B / 51ae7363…（7 成员）`。其余 6 个成员逐字节不变（穷通 rules `894901a1…`、子平 rules `be6c0156…`、穷通章表 `3e31b096…`、排除集 `37e3ae55…`、修正 `4b2c509d…`、题目词表 `a97da766…`）。

### ⑤ 写面与运行：实际动 4 个文件，测试全绿

写入面（比原议"五文件"更窄，因为不需要改产品代码）：

1. `knowledge-base/classic_supply_identity.py`：`SUPPLY_MANIFEST_JSON` / `SUPPLY_MANIFEST_BYTES`（仍 1275）/ `SUPPLY_ID` 三个常量。
2. `scripts/build_classic_supply_manifest.py`：新增。
3. `tests/test_classic_supply_identity.py`：3 处旧 ID 改新、新增"清单可从语料重算 + 同号两章并存"回归用例、docstring 补第 6 项。
4. `tests/test_classic_supply_wiring.py`：1 处 token 前缀 ID 改为新值。

未改：`knowledge-base/classic_rule_supply.py`、`api_server.py`、`.env.example`（无行为变更需求）。

验证证据（本机实测）：

- `python scripts/build_classic_supply_manifest.py` → `OK 1275 B / 51ae7363…（7 成员）`
- `pytest tests/test_classic_supply_identity.py tests/test_classic_rule_supply.py tests/test_classic_supply_wiring.py -q` → **59 passed**
- `ruff check` 上述四文件 → `All checks passed!`

## 3. 剩余缺口（明确声明，不掩盖）

- **raw 集未绑定**：供给选择只读 `all_rules.json`，raw 是蒸馏输入而非选择输入；把 raw 绑进供给清单属于蒸馏来源改造，超出本次身份定值范围。契约 §1 的"raw 集"因此仍未绑定。
- **redirect 未绑定**：盘上无该层，无可绑对象。
- `chapter_list.txt`（58 行，其中 37 个章名不属于任何规则的 `source_chapter`）是**无消费方的孤儿输入**；未绑定，也未删除。
- 新的 `SUPPLY_ID` 属"可复现候选值"：现在任何人可一条命令重算并核对，但按契约 §1 仍应经 Codex/人工复审后才是批准值。

## 4. 执行与禁止范围

- 已执行：仅上述 4 个文件的写入 + 三个测试文件的只读运行 + ruff 只读检查。
- 未执行：未提交、未推送、未启用 `BAZI_CLASSIC_SUPPLY`、未改 `api_server.py` 行为、未动 `dist/`、未恢复 goal-41816b10。
- 禁止推定：本文件是工程裁定，不构成人工最终验收，也不改变 W-18/011/A-W-G-C 任何既有授权状态。

## 5. 下一步

1. 用户或 Codex 复核本文件 §2 四项定值与 §3 三处缺口。
2. 若接受，再议是否把 `scripts/build_classic_supply_manifest.py --check` 接入 pre-commit 或 CI（当前仅手动入口）。
3. raw 集与 `chapter_list.txt` 的去留另立议题，不在本裁定内处理。
