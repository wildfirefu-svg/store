# 设计：经典文本候选数据人工验收（修订 v3）

- 状态：**草案 v3（Draft，待终审）** — v2 的 5 个 P0 + 中优项全部修订
- 日期：2026-08-20
- 关联：`knowledge_base/classic_texts/NON_COMPLIANT_CANDIDATE.md`
- 目标：对 `NON_COMPLIANT_CANDIDATE` 候选数据做**可复算、统计口径一致、判定矩阵无歧义**的人工抽检，输出不可变审核包，据冻结状态机决策接受/扩样/拒绝。

## 0. 路线定位（不变）

先内容抽检 → 决策 →（仅接受后）审批 Phase 8 重冻结 → 配置外部 artifact store → 干净工作区正式门禁。本设计即使全绿，`overall_pass=false` 历史事实保留。

---

## 1. 冻结身份：机器可读 manifest（修订 P0-1）

### 1.1 候选提交与基线

- 候选 tag 提交：`f64a25ddd8ef43aef9ad75e189e72a4f9d373938`、`16c72b4abffbf69bc7b39f1cd4553715192a08ab`（已打 tag）；整改提交 `4d77062…`、`51eb92b…`（未打 tag）。
- **抽检基准提交 = `51eb92b5e332fd425e241c940ec4c45c243db6ed`**。
- 禁止在脏主工作区切换；核对/抽样一律用 `git worktree add --detach` 的干净 detached worktree。

### 1.2 身份 manifest（唯一机器可执行来源）

已生成并冻结：**`docs/superpowers/specs/2026-08-20-classic-texts-candidate-identity-manifest.json`**（LF canonical SHA-256 `74c9734496d63b045538717c92254e9ac1fde1550999be39a469e958b270ed03`，提交内 LF 字节）。

包含（全部为提交内 LF 字节身份）：
- 8 个输出文件：`path` + 40 位 `blob_oid` + 64 位 `sha256_lf` + `size_bytes` + `candidate_commit`；
- 3 个 Phase 8 漂移文件；
- 快照身份 3 项（manifest/active/pointer）；
- **权威原文 383 个** `extracted/raw_NNN.txt`（path→blob_oid→sha256_lf→size）。

设计文档不再内嵌截断指纹；一切核对以 manifest 为准。任何 `…` 截断、文档表格与 manifest 不一致，以 manifest 为最终裁决。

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

已生成并冻结：**`docs/superpowers/specs/2026-08-20-classic-texts-chapter-identity-manifest.json`**（LF canonical SHA-256 `a2d3066f53159551de6886b9b7c6b2c432b4850fb40908062b102538c93b06aa`，提交内 LF 字节）。

内容（对 sanmingtonghui 383 章）：
- `chapter_index` 1–383、`title`、`is_legacy`；
- `raw_source_path`（extracted 权威路径，383/383 有值）；
- `legacy_title_to_index`（`卷一·原造化之始`→1 … `卷五·金木间隔`→80，77 个 legacy 标题全解析）；
- 每章 `rule_ids` / `mcq_ids`（MCQ 经 `source_rule_id`→规则→章）；
- `zero_rule` / `zero_mcq` 状态；
- **恰好一次断言**：全部 8043 规则、6103 MCQ 各恰好映射到一章（已断言通过）；
- 映射脚本 SHA 记录于 manifest。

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

## 6. 判定矩阵（修订 P0-4：优先级冻结，禁止跨书/跨类型均值）

按以下**优先级**逐条判定（满足即终止，不再合并统计）：

1. **`source_missing`（完整性）**：任一零产出章 `raw_source_path` 缺失，或任一拟重冻结 Phase 8 文件缺失 → **REJECT**。
2. **单书 × 单类型拒绝门**：任一书 `rule_critical_fail_rate > 5%` 或 `mcq_critical_fail_rate > 5%`，或该书 `minor > 15%` → **REJECT**（小书错误不被大书稀释；不做跨书、跨类型总体均值）。
3. **边界 critical**：边界集出现任何 critical（规则或 MCQ）→ 该书 **EXPAND_ONCE**（边界全量复审）→ 复审后仍有 critical → **REJECT**。
4. **单卷段级联**：任一卷段 `rule_critical_fail_rate > 8%` → 该书 **REJECT**（全量复核卷段后仍 >8% 才成立；单一异常卷段不因全书均值达标而豁免）。
5. **单书 × 单类型扩样门**：某书某类型 `critical ∈ (2%, 5%]` → 该书该类型 **EXPAND_ONCE**（§7）。
6. **ACCEPT**：仅当**所有书 × 类型**门均 ≤2%（critical）且 ≤15%（minor）、无 `source_missing`、边界无 critical。

> `zero_output`（raw 存在但模型未产出）为诊断项，不直接触发接受/拒绝（记入包内 `zero_output_report`）；`source_missing` 例外（规则 1）。

**指标定义（冻结）**：`*_critical_fail_rate = critical_failed_items / reviewed_items`（分子为失败项目数，非 finding 数）；规则与 MCQ 分母分离；边界单独出 `boundary_*` 诊断；是否按层加权推回总体在抽样前冻结于 `sample_manifest.json`（默认同时报告未加权与加权两套，gate 用未加权）。

---

## 7. 扩样状态机（修订 P0-5：无歧义）

```
INITIAL ──> ACCEPT / REJECT / EXPAND_ONCE        （据 §6 判定矩阵）
EXPAND_ONCE ──> ACCEPT / REJECT                  （扩样后按 §6 重判；最多 1 次）
```

- **扩样语义**：对触发书 × 触发类型，新增 `k` 条（同初始 k），**总样本 = 2k**（新增 k，非 3k）。
- **不重复**：扩样键 = 原 key 前缀 + `EXPAND_TAG`（`bytes([0x45,0x58,0x50])` = `"EXP"`）长度前缀拼接；与首轮样本不相交。
- **剩余不足**：剩余总体 < k → 取全部剩余；若剩余为 0 → 扩样无新信息，直接按现有证据以 §6 重判（不足 2% 即 ACCEPT，否则 REJECT）。
- **范围**：仅触发书 × 触发类型，不扩展到其他书/类型。
- **卷段级联**（§6 规则 4）：**不消耗**唯一一次扩样；触发后对该书 REJECT（fail-closed），不再有"全量卷段审核"与 REJECT 的二义。
- **分母**：判定分母 = 去重后唯一已审项（首轮+扩样，不含被替换项）。
- **禁止可选停止**：判定仅由 §6 状态机驱动。

---

## 8. 审核包发布（无环 + 仲裁 + 强绑定）

### 8.1 顺序

1. 抽样脚本 → `sample_manifest.json`（含其 SHA）。
2. 审核人逐项填 `acceptance_review_package_v1.json`（schema 见下）。
3. 计算审核包 SHA-256（全量字节）。
4. **独立绑定**：annotated tag（如 `ACCEPTED_LEGACY_CANDIDATE-<candidate-tree-sha>`）或独立 `receipt.json` 记录：candidate **tree SHA**（非仅 HEAD）、`sample_manifest` SHA、审核包完整 SHA、最终 verdict、审核人名单。**不用 `<book>-<sha8>`**；树/包指纹用完整哈希。

### 8.2 schema

```json
{ "item": { "book": "…", "type": "rule|mcq", "id": "…", "source_chapter": 193 },
  "verdict": "PASS|PASS_WITH_MINOR|FAIL",
  "findings": [ { "severity": "critical|minor", "category": "…", "evidence_text": "…", "note": "…", "reviewer": "…", "reviewed_at": "…" } ] }
```

包内另含 `sample_manifest` 指纹、`overall_stats`（分对象/分书/分层/边界）、`zero_output_report`、`final_verdict`、`reviewer_list`、`critical_second_review`、`arbitration_log`。

### 8.3 复核与仲裁

- **全部 critical finding 第二审核人独立复核**（记录于 `critical_second_review[]`）。
- **仲裁**：第二审核人不同意某 critical → 第三审核人（审核组长）仲裁，结果写入 `arbitration_log`（含裁决理由与三方签名）；复核/仲裁不改变已冻结的包，只追加记录。

---

## 9. 抽检覆盖项（同 v2，不变）

- 383 章卷段 + 边界章（规则与 MCQ 均覆盖）。
- 规则原文与出处一致性（以 extracted 权威原文 + §1.4 规范化规则）。
- 条件/主体/结论曲解、MCQ 唯一答案、explanation 支持、重复/答案泄露/幻觉、零产出完整性。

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
