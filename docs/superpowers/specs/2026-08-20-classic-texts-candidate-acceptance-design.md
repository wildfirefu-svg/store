# 设计：经典文本候选数据人工验收（修订 v2）

- 状态：**草案 v2（Draft，待审核）** — v1 的 6 个 P0 阻断项全部修订
- 日期：2026-08-20
- 关联：`knowledge_base/classic_texts/NON_COMPLIANT_CANDIDATE.md`
- 目标：对 `NON_COMPLIANT_CANDIDATE` 候选数据做**可复算、统计口径一致**的人工抽检，输出不可变审核包，据结果决策接受/扩样/拒绝。

## 0. 路线定位（不变）

先内容抽检 → 决策 →（仅接受后）审批 Phase 8 重冻结 → 配置外部 artifact store → 干净工作区正式门禁。本设计即使全绿，`overall_pass=false` 历史事实保留。

---

## 1. 冻结：候选身份（修订：P0-1 可移植身份）

### 1.1 候选提交

- `f64a25ddd8ef43aef9ad75e189e72a4f9d373938`（**已打 tag** `NON_COMPLIANT_CANDIDATE-f64a25d`）
- `16c72b4abffbf69bc7b39f1cd4553715192a08ab`（**已打 tag** `NON_COMPLIANT_CANDIDATE-16c72b4`）
- `4d77062d6ec72182e0131aa303f81a659719ec19`、`51eb92b5e332fd425e241c940ec4c45c243db6ed`（整改提交，**未打 tag**；此前"四个已打 tag"表述为误，已更正）

抽检基准提交 = `51eb92b`。**禁止在脏主工作区 `git checkout` 切换**；一律使用 `git worktree add --detach` 的干净 detached worktree 进行核对与抽样。

### 1.2 文件身份：同时冻结 Git blob OID 与 LF canonical SHA-256

Windows 工作区为 CRLF 字节，与提交内 LF 字节 SHA-256 不一致（8 个文件中有 5 个不同）。因此**身份以提交内字节（LF）为准**，冻结两重指纹：

| 文件（LF 字节） | git blob OID | LF canonical SHA-256 |
|---|---|---|
| sanmingtonghui/all_rules.json | `97716ca0455e…` | `6217f4c685006d6663379a0102d8b1a602fd59dec47068f56a6f1a478ad765d0` |
| sanmingtonghui/all_mcq.jsonl | `05bbad8737e2…` | `63d436f609333deaa45ab2af117b9ea0458733b8c15773cc52d85664129d6215` |
| qiongtongbaojian/all_rules.json | `dc10d5749821…` | `894901a1a6e9095d7201245fbe4231b94c4e09d36aea372ff9090c26502c5007` |
| qiongtongbaojian/all_mcq.jsonl | `f6ea4a624a90…` | `a785dfb6bef72b34d648e03db2332f9b84a434d5b4a9deb6add78c77d8b64faf` |
| ditiansui/all_rules.json | `df67639d2ffb…` | `50841758bc52deb99d07a1e7f9ddf2475f749e3b1760c8a43acc47e08deb1298` |
| ditiansui/all_mcq.jsonl | `3d5b2c5cec82…` | `f23938c54b2bdfc838db6d059a6f4702bd5b47654bf1e6f92ebe25e5c79e2d87` |
| zipingzhenquan/all_rules.json | `6ccf684bc1bc…` | `2018f0653669ff843f20a6cc190d31340fa2155a54702cc4a4661ecc2c9ab3e3` |
| zipingzhenquan/all_mcq.jsonl | `0e4c1fec82c9…` | `a3d5075adfcd5a9a6acb10fcfd56810d60fd8293bd19dee07f15c0b3c5ae890c` |

（blob OID 为 `git rev-parse 51eb92b:<path>`；LF canonical = `git show 51eb92b:<path>` 字节的 SHA-256。工作区 CRLF SHA 不可作身份。）

### 1.3 拟重冻结的 Phase 8 漂移文件（P0-2：进入验收范围）

| 文件（LF 字节） | git blob OID | LF canonical SHA-256 |
|---|---|---|
| qiongtongbaojian/all_rules.json | `dc10d5749821…` | `894901a1a6e9095d7201245fbe4231b94c4e09d36aea372ff9090c26502c5007` |
| qiongtongbaojian/quarantine_rules.jsonl | `e8c7c13e1152…` | `10f5f5b8ad4d730e3659d1d3b1168000e295687ea4b44fa84a66d22b4f1a2231` |
| sanmingtonghui/all_rules.json | `97716ca0455e…` | `6217f4c685006d6663379a0102d8b1a602fd59dec47068f56a6f1a478ad765d0` |

> `quarantine_rules.jsonl` 不产生规则/MCQ 抽样项，但作为**拟重冻结对象**纳入完整性审核（存在性、行格式、计数与冻结声明一致），避免"内容接受→新冻结值"证据链断裂。

### 1.4 原文与快照身份冻结（P0-2）

- sanmingtonghui `raw_*.txt` 全集：以 `51eb92b` 提交 `git ls-tree` 为准（含 legacy 标题后缀文件与 numeric 文件，共 686 个 `raw_*` 路径）；文件级 SHA 由 `provenance.json` 的 `raw_text_shas` 复核（该清单已随提交冻结）。
- 快照身份（LF canonical）：`source_manifest.json` = `7024760851374217…`（blob `662fbe6013c1…`）；`active_source_snapshot.json` = `dadf5b253961500d…`（blob `4de1c1a6565e…`）；`RESPONSE_ARCHIVE_POINTER.json` = `93b2b140e54c6f9e…`（blob `b423b726afe4…`）。
- **原文规范化规则冻结**：溯源对照使用（a）删除全部空白（Unicode `\s+`）后子串匹配；（b）全角/半角标点**不归一**（须逐字一致）；（c）繁体/简体**不自动转换**（以 raw 原文为准）；（d）`original_text` 定位失败即记 Critical `source_mismatch`。规范化函数在抽样脚本中冻结并随 `sample_manifest.json` 记录实现 SHA。

---

## 2. 验收总体（修订：P0-2 全量纳入）

被验收对象：

1. 四书 `all_rules.json` 全部规则 + `all_mcq.jsonl` 全部 MCQ（sanmingtonghui 8043/6103、qiongtongbaojian 2312/2120、ditiansui 799/646、zipingzhenquan 156/155）。
2. Phase 8 三个漂移文件（见 §1.3）作完整性审核。
3. **零产出章节**作完整性审核对象（见 §2.1）。
4. 原文/快照文件（见 §1.4）作溯源基准（不抽审，但审核时须可核对且未漂移）。

### 2.1 零产出章节（完整性审核，不静默消失）

章节定义（**权威**）：规则/ MCQ 的 `source_chapter` —— 新章为数字；legacy 章为标题，经冻结的 legacy 标题→章节映射（`卷一·原造化之始`→1 … `卷五·金木间隔`→80，由 legacy raw 文件名派生，77/77 全解析）。MCQ 章节 = `source_rule_id` → 规则 → `source_chapter`。

按此定义（参考计算，最终以抽样脚本冻结为准）：

- **0 规则章节**：ch 25、56、72（共 3）
- **0 MCQ 章节**：ch 25、26、56、72、112（共 5）

> 已知数据怪癖：legacy 规则 ID 编号（`smth_0XX`，0-99，77/78/79 无 ID）与 raw 文件编号（1-80）不一致。复审曾据 ID/raw 视图提出"ch77-80 无规则"；本设计以 `source_chapter` 为权威定义（与 validator G7/溯源口径一致），上述差异本身记为一条完整性发现，由审核人在包内标注两视图的零产出清单。**零产出章的权威清单由冻结脚本输出**，本文档数字仅供参考。

对零产出章：核对 raw 原文存在性（raw 缺失 → 记 `source_missing`；raw 存在但模型未产出 → 记 `zero_output` 完整性发现，按严重度归入章节级诊断）。

---

## 3. 确定性抽样（修订：P0-3 可复算）

### 3.1 选择算法（跨 Python 版本可复算）

不使用 `random.shuffle`（依赖 PRNG 实现）。对候选 item 计算：

```
score = sha256( SEED_bytes + ":" + book + ":" + type + ":" + stratum_index + ":" + item_id )
```

- `SEED` = `0xA5C0DE20260820`（十进制 `46655431411894304`），编码为 8 字节大端。
- `book` ∈ {sanmingtonghui, qiongtongbaojian, ditiansui, zipingzhenquan}。
- `type` ∈ {rule, mcq}（规则与 MCQ 键空间隔离，无偏移常数歧义）。
- `stratum_index` 见 §3.2 冻结表。
- `item_id` = 规则 `id` / MCQ `id`。
- 同一 `(book, type, stratum)` 内按 `score` **升序**取前 `k`；纯 `hashlib.sha256`，任何 Python 版本结果一致。
- 抽样脚本冻结 `SEED`、算法版本、stratum 表、k 表，输出 `sample_manifest.json`（含全部入选 item_id + 各层计数 + 脚本实现 SHA）。

### 3.2 冻结分层表（sanmingtonghui，按 source_chapter 卷段）

| stratum_index | 卷段 | 章节区间 | 规则数 | 建议 k（3%，min 5） | MCQ 数 | 建议 MCQ k（2%） |
|---|---|---|---|---|---|---|
| 1 | 卷一–卷四 | ch1–80 | 1542 | 46 | 777 | 16 |
| 2 | 卷五 | ch81–89 | 74 | 5 | 59 | 5 |
| 3 | 卷六 | ch90–162 | 708 | 21 | 593 | 12 |
| 4 | 卷七 | ch163–184 | 291 | 9 | 211 | 5 |
| 5 | 卷九 | ch185–244 | 1320 | 40 | 1226 | 25 |
| 6 | 卷八 | ch245–304 | 1274 | 38 | 1187 | 24 |
| 7 | 卷十 | ch305–346 | 1108 | 33 | 843 | 17 |
| 8 | 卷十一 | ch347–367 | 505 | 15 | 367 | 8 |
| 9 | 卷十二 | ch368–383 | 1221 | 37 | 840 | 17 |
| | **合计** | | **8043** | **244** | **6103** | **129** |

其余三书单层：qiongtongbaojian 规则 70/MCQ 35；ditiansui 规则 30/MCQ 15；zipingzhenquan 规则 20/MCQ 10（k 值同样由脚本按 3%/2% 冻结，此处为提案）。

### 3.3 边界章与去重（修订：P0-4 实算 + 边界 MCQ）

- 边界章（**必抽**，不占随机配额）：ch 1、80、81、90、163、185、245、305、347、368、383。**规则与 MCQ 均全量审核**。
- 边界实测（source_chapter 口径）：

| ch | 规则 | MCQ | ch | 规则 | MCQ |
|---|---|---|---|---|---|
| 1 | 14 | 14 | 305 | 15 | 14 |
| 80 | 1 | 1 | 347 | 12 | 9 |
| 81 | 2 | 2 | 368 | 81 | 49 |
| 90 | 15 | 14 | 383 | 24 | 17 |
| 163 | 28 | 4 | **合计** | **267** | **194** |
| 185 | 40 | 38 | | | |
| 245 | 35 | 32 | | | |

- **去重规则**：随机样本从"非边界"项中抽取（边界项移出随机框）；若随机框误含边界项则剔除并入边界集。**最终分母 = 去重后的唯一已审项**，规则与 MCQ 分母分别记录，不重复计入。
- 更正 v1 错误估计：sanmingtonghui 规则审核量 = 随机 244 + 边界 267 = **约 511 条**（非 v1 的"约 240/360"）；MCQ = 随机 129 + 边界 194 = **约 323 道**。全四书合计约 **660 规则 + 385 MCQ + 零产出完整性项**，工作量约 **3–5 人日**（v1"2–3 日"不可信，已废弃）。

---

## 4. 错误定义（修订：findings[]）

每项可记录**多个** finding（`findings[]`），不限于单一 error_category：

### 严重（Critical）
1. `distortion` 主体/条件/结论被曲解（与原文相反或错误）。
2. `answer_wrong` MCQ 唯一正确答案错误或存在多个正确选项。
3. `unsupported` explanation 无据或与标准答案矛盾。
4. `hallucination` 内容在原文中不存在/不可溯源。
5. `source_mismatch` original_text 无法按 §1.4 规范化规则在 raw 中定位，或定位到无关内容。

### 一般（Minor）
1. `wording` 措辞不准确但不改语义。
2. `condition_omission` 条件遗漏次要限定。
3. `option_noise` MCQ 选项冗余/重复但不影响唯一正确性。
4. `citation_bias` explanation 可溯源但引用偏差（缩写/合并句）。

---

## 5. 判定指标（修订：P0-5 口径分离）

- **指标按对象分离，不合并**：
  - `rule_critical_fail_rate = 严重失败规则数 / 已审规则数`（分子为**失败项目数**，非 finding 数；一项多 finding 只算一次失败）
  - `mcq_critical_fail_rate = 严重失败 MCQ 数 / 已审 MCQ 数`
- **分层/分书指标**：每书、每卷段单独出 `rule_critical_fail_rate` 与 `mcq_critical_fail_rate`，不混算。
- **边界诊断指标**：边界规则/MCQ 单独统计（`boundary_*`），不并入随机样本门。
- **推回总体（可选）**：默认同时报告（a）样本未加权率（gate 用）与（b）按层规模加权的总体估计率（诊断用）；是否启用加权在审核前冻结于 `sample_manifest.json`。
- **零产出**：章节级诊断（`zero_output`/`source_missing`），不进规则/MCQ 分母，单独报告。
- **gate 公式冻结**：`critical_failed_items / reviewed_items`（同类型内），禁止用不定长"critical 项数"。

---

## 6. 决策状态机（修订：P0-6 有限扩样）

```
INITIAL ──> ACCEPT          (rule & mcq critical ≤ 2% 且 minor ≤ 15% 且无卷段级联)
    │  └─> REJECT           (rule 或 mcq critical > 5%，或任一卷段规则 critical > 8%)
    │  └─> EXPAND_ONCE      (rule 或 mcq critical ∈ (2%, 5%]，或 minor > 15%)
    │         │
    │         ├─> ACCEPT    (扩样后两项 critical ≤ 2% 且 minor ≤ 15%)
    │         └─> REJECT    (扩样后仍有任一项 critical > 2% 或 minor > 15%)
    └──────（无无限扩样；最多 1 次）
```

- **扩样规则**：原样本**保留并累计**（总分母含首轮+扩样项，不替换）；新样本由同一 `SEED+EXPAND_TAG` 派生、与首轮**不重复**；扩样 k 为首轮同层 k 的 2 倍。
- **卷段级联**：任一卷段规则 critical > 8% → 该卷段全量审核，单独判定（即使全书均值达标）。
- **分母冻结**：最终判定分母 = 唯一已审项（随机+边界+扩样，去重后）。
- **禁止可选停止**：判定仅由冻结状态机驱动；审核人不得中途增减样本。

---

## 7. 审核包发布（修订：无环发布 + findings 复核）

### 7.1 发布顺序（无环）

1. 抽样脚本输出 `sample_manifest.json`（冻结 SEED/算法/k/零产出清单）。
2. 审核人逐项填写审核包 `acceptance_review_package_v1.json`（schema 见下）。
3. 计算审核包 SHA-256。
4. **独立绑定**：用 annotated tag（如 `ACCEPTANCE-<book>-<sha8>`）或独立 `receipt.json` 记录"审核包路径 + SHA-256 + 审核人名单 + verdict"，**不经审核包自引用**（先写包、算 SHA、再绑定）。

### 7.2 单项 schema（findings[]）

```json
{
  "item": { "book": "sanmingtonghui", "type": "rule|mcq", "id": "…", "source_chapter": 193 },
  "verdict": "PASS|FAIL",
  "findings": [
    { "severity": "critical|minor", "category": "distortion|answer_wrong|unsupported|hallucination|source_mismatch|wording|condition_omission|option_noise|citation_bias",
      "evidence_text": "原文关键句", "note": "…", "reviewer": "姓名", "reviewed_at": "…" }
  ]
}
```

- 一项可含多条 `findings`；`verdict=FAIL` 当且仅当含 ≥1 条 critical。
- 包内另含：`sample_manifest` 指纹、`overall_stats`（分对象/分书/分层/边界）、`zero_output_report`、`final_verdict`（`ACCEPTED_LEGACY_CANDIDATE|EXPAND_SAMPLE|REJECT`）、`reviewer_list`、`critical_second_review`（见 7.3）。

### 7.3 复核要求

- **全部 critical finding 须经第二审核人独立复核**（不只争议项仲裁）；复核结果记录于 `critical_second_review[]`。
- 审核人独立于生成过程，名单随包冻结。

---

## 8. 抽检覆盖项（对应审核条目）

- 383 章不同卷段 + 边界章（§3 分层+边界必抽，规则与 MCQ 均覆盖）。
- 规则原文与出处一致性（§1.4 规范化规则）。
- 条件/主体/结论是否被曲解。
- MCQ 唯一正确答案。
- explanation 是否得到原文支持。
- 重复、答案泄露、明显幻觉。
- 零产出章节完整性（§2.1）。

---

## 9. 决策后动作（仅内容接受后触发）

1. 标记 `ACCEPTED_LEGACY_CANDIDATE`（annotated tag + `NON_COMPLIANT_CANDIDATE.md` 状态更新），保留预算超限与 provenance partial 历史事实。
2. 审批 Phase 8 重冻结：更新 3 个 blob SHA（§1.3）。
3. 配置外部 artifact store：上传 tar，生成绑定（外部 URI、SHA-256、文件大小、上传时间、存储后端身份、回读验证结果）回执。
4. 干净工作区正式门禁：隔离/收尾 Phase 9A 未提交修改 → detached worktree → 测试前写 pre-run manifest → 运行期间禁改工作区 → 测试后核对 HEAD/diff/输入指纹 → exit 0 → 发布权威 JUnit + receipt。

---

## 10. 风险与开放项

- 随机+分层抽样无法穷尽；边界章必抽覆盖交接/稠密段。
- legacy 编号怪癖（ID vs source_chapter）已在 §2.1 记录，审核时作完整性发现核对两视图。
- 抽样数量/分层 k/门槛均为提案值，审核确认后由脚本冻结。
- 本设计通过后 `overall_pass=false` 保持（不洗白）。
