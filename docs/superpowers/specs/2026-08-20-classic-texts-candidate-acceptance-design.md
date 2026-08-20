# 设计：经典文本候选数据人工验收（修订 v4.1）

- 状态：**草案 v4.1（Draft，待终审）** — v4 的 5 个 P0 + 次要项全部修订
- 日期：2026-08-20
- 关联：`knowledge_base/classic_texts/NON_COMPLIANT_CANDIDATE.md`
- 目标：对 `NON_COMPLIANT_CANDIDATE` 候选数据做**可复算、统计口径一致、判定状态机唯一可编码、验证器 fail-closed、发布锚点可恢复**的人工抽检，输出不可变审核包，据冻结状态机决策接受/扩样/拒绝。

## 0. 路线定位（不变）

先内容抽检 → 决策 →（仅接受后）审批 Phase 8 重冻结 → 配置外部 artifact store → 干净工作区正式门禁。本设计即使全绿，`overall_pass=false` 历史事实保留。

---

## 1. 冻结身份：机器可读 manifest（修订 P0-1）

### 1.1 候选提交与基线

- 候选 tag 提交：`f64a25ddd8ef43aef9ad75e189e72a4f9d373938`、`16c72b4abffbf69bc7b39f1cd4553715192a08ab`（已打 tag）；整改提交 `4d77062…`、`51eb92b…`（未打 tag）。
- **抽检基准提交 = `51eb92b5e332fd425e241c940ec4c45c243db6ed`**。
- 禁止在脏主工作区切换；核对/抽样一律用 `git worktree add --detach` 的干净 detached worktree。

### 1.2 身份 manifest（唯一机器可执行来源）

已生成并冻结：**`docs/superpowers/specs/2026-08-20-classic-texts-candidate-identity-manifest.json`**（LF canonical SHA-256 `159743f7422ba8645385b27dfa5c5d91442373fdfd3fa7d6d39a684c76f3d57c`，提交内 LF 字节）。

包含（全部为提交内 LF 字节身份）：
- 8 个输出文件：`path` + 40 位 `blob_oid` + 64 位 `sha256_lf` + `size_bytes` + `candidate_commit`；
- 3 个 Phase 8 漂移文件；
- 快照身份 3 项（manifest/active/pointer）；
- **权威原文 383 个** `extracted/raw_NNN.txt` + **派生根目录 raw 303 个**（`derived_root_raw_303`，标注为派生副本）；
- `generator` 元数据（路径、算法版本、生成器 LF SHA、candidate commit）。

设计文档不再内嵌截断指纹；一切核对以 manifest 为准。任何 `…` 截断、文档表格与 manifest 不一致，以 manifest 为最终裁决。

**独立复算/验证命令（冻结）**：

```
python scripts/generate_acceptance_manifests.py 51eb92b5e332fd425e241c940ec4c45c243db6ed --check
```

`--check` 在内存生成、以 LF canonical 字节与提交内 manifest 比对、漂移非零退出（不改写文件）；正常生成仅写 LF 字节。重跑结果必须等于本设计 §1.2/§3.2 所引 LF SHA，否则判定生成器或提交数据被篡改。生成器 `scripts/generate_acceptance_manifests.py` 的 blob OID 与 LF SHA 见其自身 `generator` 元数据（内容派生，HEAD 无关）。

---

## 2. 验收总体与权威原文（修订 P0-2）

### 2.1 被验收输出

- 四书 `all_rules.json`（全部规则）+ `all_mcq.jsonl`（全部 MCQ）：sanmingtonghui 8043/6103、qiongtongbaojian 2312/2120、ditiansui 799/646、zipingzhenquan 156/155。
- Phase 8 三个漂移文件（含 `qiongtongbaojian/quarantine_rules.jsonl`）作完整性审核（存在性、行格式、计数一致）。
- 零产出章节（§3）作完整性审核。

### 2.2 权威原文源（唯一）

- **权威原文 = formal snapshot 的 `extracted/raw_NNN.txt`（383 个，`raw_001..raw_383`）**，身份见 identity manifest。
- **根目录 `raw_*.txt` 中的 numeric 303 个（`raw_081..raw_383.txt`）为派生副本**，不作溯源基准。
- **legacy 标题文件（`raw_001_卷一_…txt` 等）** 与 `raw_text_shas` 的 basename 键**不能**唯一验证两套路径；**不再宣称 `provenance.raw_text_shas` 验证全部 686 个路径**。
- 溯源对照只使用 §3 章节身份 manifest 中每个章的 `raw_source_path`（即 extracted 权威路径）。

### 2.3 原文规范化规则（冻结）

溯源对照（判定 `source_mismatch`）使用：
1. 删除全部空白（Unicode `\s+`）后子串匹配；
2. 全角/半角标点**不归一**（须逐字一致）；
3. 繁体/简体**不自动转换**（以 raw 原文为准）；
4. `original_text` 定位失败即记 Critical `source_mismatch`。

规范化函数实现 SHA 由抽样脚本冻结并随 `sample_manifest.json` 记录。

---

## 3. 章节身份（修订 P0-3：冻结 manifest，不再文字声明）

### 3.1 口径澄清（重要更正）

**`source_chapter` 与 validator G7 非同口径。** G7 仅比较 `chapter_list` 与 `progress.done`，不读取规则 `source_chapter`，也不经 `source_rule_id` 映射 MCQ。本设计的零产出识别基于 `source_chapter` 口径，**独立于 G7**。

### 3.2 冻结 `chapter_identity_manifest.json`

已生成并冻结：**`docs/superpowers/specs/2026-08-20-classic-texts-chapter-identity-manifest.json`**（LF canonical SHA-256 `780d15e1abab03e573fb744166773fdfc6b861c55b4801fc30236ebae4a63d6e`，提交内 LF 字节）。

内容（对 sanmingtonghui 383 章）：
- `chapter_index` 1–383、`title`、`is_legacy`（**legacy 80 章 / 唯一标题 80 个**，分别记录于 `legacy_chapter_count` 与 `legacy_unique_title_count`）；
- `raw_source_path`（extracted 权威路径，383/383 有值）；
- **`source_chapter_title_to_index`**（全 383 个标题→章映射，`source_chapter_title_map_count=383`；用于解析规则 `source_chapter` 的标题形式；非 legacy-only——字段语义已修正）；
- 每章 `rule_ids` / `mcq_ids`（MCQ 经 `source_rule_id`→规则→章）；
- `zero_rule` / `zero_mcq` 状态；
- **恰好一次断言**：全部 8043 规则、6103 MCQ 各恰好映射到一章（已断言通过）；
- `generator` 元数据（路径 `scripts/generate_acceptance_manifests.py`、算法版本、生成器 LF SHA、candidate commit）——**映射可复现**。

**独立复算/验证命令（冻结）**：`python scripts/generate_acceptance_manifests.py 51eb92b5e332fd425e241c940ec4c45c243db6ed --check`——该命令在**内存中生成**（不改写文件），以 LF canonical 字节比对提交内两 manifest，漂移时非零退出。正常生成亦仅写 LF 字节（`newline="\n"`），无 CRLF 歧义。identity manifest 复算须等于 `159743f7…`（完整 `159743f7422ba8645385b27dfa5c5d91442373fdfd3fa7d6d39a684c76f3d57c`），chapter manifest 须等于 `780d15e1…`（完整 `780d15e1abab03e573fb744166773fdfc6b861c55b4801fc30236ebae4a63d6e`）；全文不再使用截断旧值。

### 3.3 零产出章（权威，来自 manifest）

- **0 规则章**：ch 25、56、72（3）
- **0 MCQ 章**：ch 25、26、56、72、112（5）

> 与 v1/v2 差异来源：本清单基于冻结章节 manifest 的 `source_chapter` 口径。复审据 ID/raw 视图的"ch77-80 无规则"与本清单不同——该差异已由 manifest 的"恰好一次映射 + legacy 标题映射 + raw_source_path"闭环消解；审核包仍要求审核人核对两视图并记录。

对零产出章：核对 `raw_source_path` 存在性（缺失 → 记 `source_missing`，见 §6 判定矩阵直接 REJECT；存在但模型未产出 → 记 `zero_output` 诊断）。

---

## 4. 确定性抽样（修订：哈希编码 + 精确 k）

### 4.1 选择算法（跨 Python 可复算，无冒号歧义）

不用 `random.shuffle`。对候选 item 计算：

```
key = length_prefixed(SEED_bytes) ++ length_prefixed(book) ++ length_prefixed(type) ++ length_prefixed(stratum_index) ++ length_prefixed(item_id)
score = sha256(key)
```

- `length_prefixed(s)` = `u32(len(s_bytes)) ++ s_bytes`（大端），杜绝冒号/分隔符歧义；item_id 含任意字符也不影响唯一编码。
- `SEED` = `0xA5C0DE20260820`（十进制 `46655431411894304`），8 字节大端。
- `type` ∈ {`rule`,`mcq`}；`stratum_index` 见 §4.2。
- 同 `(book,type,stratum)` 内按 `score` 升序取前 `k`；**并列平局**以 `item_id` 字典序为次级排序。
- 抽样脚本冻结 SEED、算法版本、stratum 表、k 表、哈希实现 SHA，输出 `sample_manifest.json`。

### 4.2 精确 k（冻结，删除"百分比+手工值并存"）

sanmingtonghui（9 层，k 为 3% 规则 / 2% MCQ，min 5，`round_half_up`）：

| stratum | 卷段 | 章节 | 规则 | k_rules | MCQ | k_mcq |
|---|---|---|---|---|---|---|
| 1 | 卷一–卷四 | 1–80 | 1542 | 46 | 777 | 16 |
| 2 | 卷五 | 81–89 | 74 | 5 | 59 | 5 |
| 3 | 卷六 | 90–162 | 708 | 21 | 593 | 12 |
| 4 | 卷七 | 163–184 | 291 | 9 | 211 | 5 |
| 5 | 卷九 | 185–244 | 1320 | 40 | 1226 | 25 |
| 6 | 卷八 | 245–304 | 1274 | 38 | 1187 | 24 |
| 7 | 卷十 | 305–346 | 1108 | 33 | 843 | 17 |
| 8 | 卷十一 | 347–367 | 505 | 15 | 367 | 8 |
| 9 | 卷十二 | 368–383 | 1221 | 37 | 840 | 17 |
| 合计 | | | 8043 | **244** | 6103 | **129** |

其余三书（精确 k，与比例一致，不再另列手工值）：

| 书 | 规则数 | k_rules(=3%) | MCQ 数 | k_mcq(=2%) |
|---|---|---|---|---|
| qiongtongbaojian | 2312 | **69** | 2120 | **42** |
| ditiansui | 799 | **24** | 646 | **13** |
| zipingzhenquan | 156 | **5** | 155 | **5** |

### 4.3 边界章（必抽，规则+MCQ 全量）与去重

- 边界章：ch 1、80、81、90、163、185、245、305、347、368、383。
- 边界实测（source_chapter 口径，以章节 manifest 为准）：**规则 267、MCQ 194**（ch1:14/14、ch80:1/1、ch81:2/2、ch90:15/14、ch163:28/4、ch185:40/38、ch245:35/32、ch305:15/14、ch347:12/9、ch368:81/49、ch383:24/17）。
- **去重**：随机样本从"非边界"项抽取；边界项移出随机框；最终分母 = 去重后唯一已审项（规则/MCQ 分母分别记录）。

### 4.4 工作量（修正实算）

- 规则：随机 244+69+24+5 = **342** + 边界 267 = **609**；
- MCQ：随机 129+42+13+5 = **189** + 边界 194 = **383**；
- 合计 **609 规则 + 383 MCQ + 零产出/完整性项**，约 **3–5 人日**。（废弃 v2 的"约660=631"手工和。）

---

## 5. 错误定义（findings[] + PASS_WITH_MINOR）

每项可含多条 `findings[]`。`verdict` 三值：`PASS` / `PASS_WITH_MINOR`（≥1 条 minor、0 条 critical）/ `FAIL`（≥1 条 critical）。

- Critical：`distortion`、`answer_wrong`、`unsupported`、`hallucination`、`source_mismatch`（定义同 v2）。
- Minor：`wording`、`condition_omission`、`option_noise`、`citation_bias`（定义同 v2）。

---

## 6. 判定状态机（修订 P0-2/P0-3：唯一、可编码、优先级冻结）

以下为**唯一判定算法**，逐条按优先级执行（满足即终止；禁止跨书/跨类型均值，禁止并行口径并存）。每条可机械编码为伪代码。

### 6.1 指标（全部按"单书 × 单类型"分离）

- `R_b = rule_critical_fail_rate_b`（书 b 规则）＝ critical 失败**规则数** / 已审规则数
- `M_b = mcq_critical_fail_rate_b` ＝ critical 失败**MCQ 数** / 已审 MCQ 数
- `rMinor_b / mMinnor_b` ＝ 该书该类型的 `PASS_WITH_MINOR` 占比（minor-only 项数 / 已审项数）
- 边界：`B_R_b / B_M_b` ＝ 该书边界集 critical 项数（边界已全量审核，不设"扩样"）

### 6.2 优先级判定（REJECT 优先）

```
1. INTEGRITY:
   if any zero-output chapter's raw_source_path missing        -> REJECT
   if any phase8 drift file missing (per identity manifest)    -> REJECT

2. BOUNDARY:
   if B_R_b > 0 or B_M_b > 0  (boundary critical)              -> 第二审核人复核该边界项；
      复核后仍 critical                                       -> REJECT
      （边界已全量审核，无新增样本；不再称"边界扩样"）

3. STRATUM_CASCADE:
   if any stratum rule_critical_fail_rate > 8%                 -> REJECT（直接，不"全量复核后"；fail-closed）

4. REJECT_GATE:
   if R_b > 5% or M_b > 5% or rMinor_b > 15% or mMinnor_b > 15%  -> REJECT

5. EXPAND_GATE (单书 × 单类型；状态机显式输入 `expanded_pairs` 集合，已扩样的对不再触发):
   if (b, rule) not in expanded_pairs and 5% >= R_b > 2%  -> mark EXPAND(book=b, type=rule)
   if (b, mcq) not in expanded_pairs and 5% >= M_b > 2%  -> mark EXPAND(book=b, type=mcq)
   （minor 不触发扩样；minor 超标在规则 4 已 REJECT）
   若任一 (b,type) 已 ∈ expanded_pairs 且其 critical 仍 ∈ (2%, 5%]  -> REJECT（fail-closed，禁止二次扩样）

6. ACCEPT:
   only if no rule 1-5 fired, i.e. every book×type: critical <= 2% and minor <= 15%，
   且边界无 critical，无 source_missing -> ACCEPT
```

`zero_output`（raw 存在但模型未产出）为诊断项，不进接受/拒绝（规则 1 只处理 `source_missing`）。

### 6.3 扩样执行（P0-3 不相交 + P0-4 作用范围冻结）

扩样作用于**触发书 × 触发类型的全部 strata**（门禁在书×类型层判定，不针对单个 stratum；不产生"某触发层"）。

对每个触发 `(book, type)`，在其每个 stratum 上：

```
remaining_population(stratum) =
    full_population(book,type,stratum)
    - initial_random_sample_ids(book,type,stratum)
    - mandatory_boundary_ids(book,type,stratum)

expand_score = sha256(
    length_prefixed(SEED) ++ length_prefixed(EXPAND_TAG)
    ++ length_prefixed(book) ++ length_prefixed(type)
    ++ length_prefixed(stratum) ++ length_prefixed(item_id))
```

- 新样本 = 该 stratum `remaining_population` 内按 `expand_score` 升序取前 `k`（**与首轮保证不相交**，因从补集中取）。
- `EXPAND_TAG` = `bytes([0x45,0x58,0x50])`（`"EXP"`）。
- 扩样后该类型**总样本 = 2k**（新增 k，非 3k）；**分母** = 去重后唯一已审项（首轮+扩样）。
- **剩余不足**：某 stratum `remaining_population` < k → 取全部剩余；若某 stratum 为 0 → 该层无新增（不阻塞其他层）。
- **多触发并行**：所有满足 EXPAND_GATE 的 `(book,type)` 在**同一轮**并行扩样（新增样本一次性确定），随后统一重判一次。
- **禁止可选停止**：判定仅由 §6.2 驱动；扩样后 `expanded_pairs` 加入已扩对，再次处于 `(2%,5%]` 即 fail-closed REJECT。

### 6.4 状态汇总（`expanded_pairs` 为显式输入）

```
状态 = (pending_expands: set, expanded_pairs: set)
INITIAL: expanded_pairs = {}
  跑 §6.2（expanded_pairs=∅）
  -> ACCEPT | REJECT | 收集 EXPAND 集 P（非空）
EXPAND: 对 P 并行扩样（§6.3），expanded_pairs += P
  重跑 §6.2（expanded_pairs 已含 P）
  -> ACCEPT | REJECT（§6.2 规则 5 保证：已扩对仍 (2%,5%] -> REJECT；无二次扩样）
```

---

## 8. 审核包发布链（修订 P0-4：不可变 receipt 链，包内不内嵌复核/仲裁）

**唯一发布路径（冻结）**：

```
primary_review_package_v1.json         （审核人逐项填写；含逐项 verdict/findings + overall_stats + zero_output_report + reviewer_list；不含 second_review/arbitration）
        ↓ 计算 SHA-256
second_review_receipt_v1.json          （独立不可变：全部 critical 的第二审核人复核结果；绑定 primary 包 SHA）
        ↓ 按需
arbitration_receipt_v1.json            （独立不可变：第三审核人仲裁记录，绑定 primary+second 的 SHA）
        ↓
final_acceptance_package_v1.json       （组装：引用 primary/second/arbitration 各 SHA + sample_manifest SHA + final_verdict）
        ↓ 计算 SHA-256
annotated tag 绑定（指向 audit commit，见 §8.3）
```

- **primary 包一经计算 SHA 即冻结**；second_review 与 arbitration 是**独立文件**（不写入 primary 包，避免字节漂移）。
- 任一阶段发现需修正 → 生成**新版本文件**（如 `_v2`），不原地改动已冻结文件；`final_acceptance_package` 记录所用版本与各自 SHA。

### 8.1 primary 包 schema

```json
{ "item": { "book": "…", "type": "rule|mcq", "id": "…", "source_chapter": 193 },
  "verdict": "PASS|PASS_WITH_MINOR|FAIL",
  "findings": [ { "severity": "critical|minor", "category": "…", "evidence_text": "…", "note": "…", "reviewer": "…", "reviewed_at": "…" } ] }
```

包级字段：`sample_manifest_sha256`、`overall_stats`（分对象/分书/分层/边界）、`zero_output_report`、`reviewer_list`。**不含** `critical_second_review` / `arbitration_log`（它们在独立 receipt）。

### 8.2 复核与仲裁

- **全部 critical finding 第二审核人独立复核** → `second_review_receipt_v1.json`（每项：原文 id、首审判定、二审判定、证据引用）。
- **仲裁**：二审不同意某 critical → 第三审核人（审核组长）仲裁 → `arbitration_receipt_v1.json`（裁决理由 + 三方签名 + 绑定链 SHA）。
- 复核/仲裁均以独立文件追加，**绝不改写 primary 包**。

### 8.3 绑定（唯一路径：audit commit + annotated tag，无 receipt 二义）

**唯一发布路径**：只使用 annotated tag，不再用独立 `receipt.json`（`receipt.json` 选项已废弃）。

1. 将全部审核文件（`primary_review_package`、`second_review_receipt`、`arbitration_receipt`、`final_acceptance_package`、`sample_manifest`）提交到**独立 audit commit**（不并入候选提交）。
2. annotated tag **指向该 audit commit**（而非候选提交 `51eb92b`——候选提交不可能包含后生成的审核文件）。
3. tag message 记录闭环锚点：candidate **tree SHA**（`git rev-parse 51eb92b^{tree}`）、各审核文件完整 SHA、`sample_manifest` SHA、最终 verdict、审核人名单。
4. tag 名：`ACCEPTED_LEGACY_CANDIDATE-<audit-commit-sha>`（完整哈希，不用 `<book>-<sha8>`）。
5. **可恢复性**：审核文件随 audit commit 永久可取得；复算由 `--check`（§1.2）与 `sample_manifest` 生成器保证。外部 artifact store 归档（§10.3）作为补充，不替代 audit commit 锚点。

---

## 9. 抽检覆盖项（同 v2，不变）

- 383 章卷段 + 边界章（规则与 MCQ 均覆盖）。
- 规则原文与出处一致性（以 extracted 权威原文 + §2.3 规范化规则）。
- 条件/主体/结论曲解、MCQ 唯一答案、explanation 支持、重复/答案泄露/幻觉、零产出完整性。

> **统计口径警示**：zipingzhenquan 每类仅抽 5 项，ditiansui 部分层接近 min——这些门的判定只能解释为**项目级验收规则**（§6.2），**不声称具有总体统计保证**（尤其小样本下的置信度不成立）。总体推断仅对 sanmingtonghui 主分层（k≥5，多数层 ≥15）在 §5 报告加权估计时给出，且仅作诊断。

---

## 10. 决策后动作（仅内容接受后触发，不变）

1. 标记 `ACCEPTED_LEGACY_CANDIDATE`（§8.1 强绑定 tag），保留历史事实。
2. 审批 Phase 8 重冻结（3 个 blob，身份见 identity manifest）。
3. 配置外部 artifact store 上传 tar 生成回执。
4. 干净工作区正式门禁（detached worktree、pre-run manifest、禁改工作区、核对 HEAD/diff/指纹、exit 0）。

---

## 11. 风险与开放项

- 抽样非穷尽；边界章必抽覆盖交接/稠密段。
- 卷段级联（>8%）采用 fail-closed REJECT，偏严；如需放宽须在终审中显式修改。
- 审核人名单未预设；k/门槛/SEED 为提案值，终审确认后由脚本冻结。
- 通过后 `overall_pass=false` 保持。
