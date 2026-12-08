# ADJ-2026-12-08-001 经典供给身份三处缺口裁定

## 0. 事项与授权

用户 m11656「继续，做第 2 步的三处缺口」。第 2 步指 [S1 复审包](2026-12-08-classic-supply-id-review-package.md) §9 与 [12-03 裁定](2026-12-03-classic-supply-identity-resolutions.md) §3 列明的三处：raw 集未绑定、redirect 层盘上不存在、`chapter_list.txt` 无消费方。

签发者为本代理（先例：2026-12-03 同类自裁，用户当轮明示逐项解决）。**本代理无权修改 ADJ-20261130-002 契约条款**：§2、§3 涉及的两处条款修订只登记请求，不生效。

## 1. 结论

三处缺口一律走「裁定」分支，无一走「绑进清单」分支。不是图省事：三个「绑」的分支各自都会让待签的 1,275 B / `51ae7363…` 立即作废，且其中两处（raw、`chapter_list.txt`）本来就是与供给选择不同的事实面，绑进去等于造第二个真值来源。

清单字节零变化 → `SUPPLY_ID` 不变 → 与本轮正在进行的 D1–D4 签字不冲突。

| # | 缺口 | 裁定 | 清单字节 | 需契约所有者签字 |
|---|---|---|---|---|
| 1 | raw 集 | 不绑，声明替代锚 | 不变 | 是（§1 条款修订） |
| 2 | redirect 层 | 取消该层 | 不变 | 是（§1 条款修订） |
| 3 | `chapter_list.txt` | 保留；纠正「无消费方」表述 | 不变 | 否 |

## 2. R1 raw 集：不绑

### 2.1 事实

选择面的实际输入只有两个 `all_rules.json`：[build_classic_supply_manifest.py:56-61](../scripts/build_classic_supply_manifest.py) 的 `_read_rules` 只读 `knowledge_base/classic_texts/<book>/all_rules.json`；该脚本第 14 行注释即写明「`rules/<book>`：`all_rules.json` 的原字节」。选择路径不读 raw。

raw 规模：`qiongtongbaojian` 115 个 `raw_*.txt`、`zipingzhenquan` 59 个，合计 174 个，**全部 git 跟踪**（`git ls-files` 计数一致）。

raw 确有消费方，但都在蒸馏侧：[validate_classic_distillation.py:73-77](../scripts/validate_classic_distillation.py) 的 `_load_raw_corpus` 供 G5 追溯门使用（每条规则的 `original_text` 必须在某个 raw 中出现）。

### 2.2 若绑进供给清单的后果

1. 任一 raw 增删、改名、重跑覆盖都会改 `SUPPLY_ID`——供给身份变成蒸馏进度的函数，与「身份只随选择输入变化」直接矛盾。
2. 174 个文件要么逐文件列为清单成员（1,275 B 涨到数十 KB），要么聚合成一个根摘要；后者等于把「绑 raw」退化成「绑一个 raw 树的哈希」，仍须先定义遍历口径（排序、是否含子目录、空目录、换行与编码），而这套口径本身又是新的未审定约定。
3. 待签定值 `51ae7363…` 立即作废，D1/D2/D4 全部按新值重做。

### 2.3 替代锚（三条约束已存在，不需新建）

- **G5 追溯门**：每条规则的 `original_text` 必须能在某个 `raw_*.txt` 中找到（`validate_classic_distillation.py:10` 的门定义）。
- **蒸馏 provenance**：穷通目录有 `provenance.json`；子平目录没有（见 §5 遗留）。
- **Git 跟踪**：174 个 raw 全部 tracked，任何一版都能回溯到 blob。

### 2.4 裁定

供给清单不设 raw 成员。契约 §1 中「raw 集」一条按「蒸馏来源证据」另行主张，不并入供给身份。该条款的正式修订需契约所有者签；本文件只登记请求，不改变契约效力。

## 3. R2 redirect 层：取消

### 3.1 事实（沿用 12-03 §2③，本轮复核）

盘上无 redirect 表；`knowledge-base/*.py` 内无该名，`scripts/*.py` 内 `redirect` 仅命中 HTTP 语义（[check_api_route_inventory.py:44](../scripts/check_api_route_inventory.py) 的 `/docs/oauth2-redirect`、[p081_budget_gate.py](../scripts/p081_budget_gate.py) 的跳转拒绝逻辑），与本章无关。

### 3.2 为什么不补文件

补 = 调入一个无来源的映射层。选择路径不读它、蒸馏路径不读它，没有消费方；且它会与 `chapter_corrections` 职责重叠——后者是 7 条穷通章题勘误（`{actual, claimed, rules}`，rules 合计 141，按书限定），是勘误记录，不是映射层。

### 3.3 裁定

该层取消，不再作为清单成员候选。契约 §1 中「redirect」一条同样登记修订请求。

## 4. R3 `chapter_list.txt`：保留，并纠正一处错误表述

### 4.1 纠正

12-03 §3 称其为「无消费方的孤儿输入」。本轮复核**该表述不成立**。

消费方（两处代码 + 两处测试）：

- [validate_classic_distillation.py:80-95](../scripts/validate_classic_distillation.py) 的 `_load_chapter_list` 读 `chapter_list.txt`（或 `section_list.txt`）作为 G7 期望章集；:199-217 做**集合相等**比较（`missing` 与 `extra` 双向）。
- [r26_chapter_split_audit.py:51-52](../scripts/r26_chapter_split_audit.py) 读 `zipingzhenquan/chapter_list.txt` 做分章审计。
- `tests/test_r26_chapter_split_audit.py`、`tests/test_classic_distillation_remediation.py` 引用该名。

现状实测（只读，刻意不走 `main()` 以免写 `_validation_report.json`）：G7 `expected=58`、`done=58`、`missing=0`、`extra=0`、`pass=true`。即它此刻正在**实际生效**，不是死文件。

### 4.2 删除的实际后果

删后 `_load_chapter_list` 返回 `None` → 走 :216-217 `{"pass": True, "reason": "no chapter_list"}`。门禁从「集合相等」降级为「自动通过」，且报告里无法区分「通过」与「没有检查对象」。这是把门禁改弱，不是清理。

同理也不能「接进供给清单」：58 个章名中 37 个不属于任何规则的 `source_chapter`，绑进去等于给供给面引入第二套章表真值，直接违反第 2 步的完成判据「同一个事实只有一个来源」。

### 4.3 两个章表的分界（裁定）

- **供给面章表** = `rules[].source_chapter` 去重排序，已绑为 `chapter/<book>` 成员；语义是「有规则可选的那些章」。
- **蒸馏完整性面章表** = `chapter_list.txt`；语义是「全书应有的章」，供 G7 判进度。

两者不是同一事实，不互相替代，也不许互相推导。任何消费者只能读自己那一侧的来源：供给代码不得读 `chapter_list.txt`，G7 不得改读 `source_chapter`。

## 5. 遗留（本轮不处理，登记）

- **子平目录无 `provenance.json`**（穷通有）。在 raw 不绑的前提下它是「来源树」的唯一载体，缺失应由蒸馏侧补，不属供给身份范围。
- **契约 §1 两处条款修订**（raw、redirect）需契约所有者签。在此之前，清单「7 成员」与契约字面「应包括 raw/redirect」的差异是**显式登记的差异**，不是遗漏，后续任何复核都应照此读。

## 6. 执行与禁止范围

允许：只读查看；运行只读校验（`build_classic_supply_manifest.py` 默认 check、`validate_book` 单本调用）；写本文件；在 `adjudication-index.md` 登记一行。

禁止：改清单/`classic_supply_identity.py`/生成器/校验脚本/任何数据文件；删 `chapter_list.txt`；跑 `validate_classic_distillation.py` 的 `main()`（会写 `_validation_report.json`）；提交、推送、打开 `BAZI_CLASSIC_SUPPLY`。

## 7. 下一步

三处缺口至此全部有明确归属，第 2 步可在「清单字节不变」的前提下结案。仍待用户一句话的是第 1 步 D1–D4；其中 D4（raw 是否显式不绑）在本文件 §2.4 已给出工程结论，只需确认，不涉及字节变化。
