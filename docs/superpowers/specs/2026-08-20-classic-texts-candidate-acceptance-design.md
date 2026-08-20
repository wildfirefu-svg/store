# 设计：经典文本候选数据人工验收（Manual Acceptance）

- 状态：**草案（Draft，待审核）**
- 日期：2026-08-20
- 关联：`knowledge_base/classic_texts/NON_COMPLIANT_CANDIDATE.md`、`docs/superpowers/specs/2026-08-16-classic-distillation-parameter-expansion-design.md`
- 目标：对 `NON_COMPLIANT_CANDIDATE` 候选数据做人工抽检，输出不可变审核包，据结果决定：接受为历史候选（`ACCEPTED_LEGACY_CANDIDATE`）或拒绝并在新预算协议下重跑。

## 0. 路线定位

本设计走"验收为历史候选数据"路线。**先内容抽检，后契约与门禁**：

1. 本设计（人工验收）→ 2. 人工抽检输出审核包 → 3. 据结果决策（接受/扩样/拒绝）
   → 4.（仅内容接受后）审批 Phase 8 重冻结 → 5. 配置外部 artifact store 归档 tar
   → 6. 干净工作区重跑正式门禁（exit 0）。

`overall_pass=true` 是另一条路线（重新生成 provenance/重跑模型），成本显著更高，不在本设计范围内；本设计即使全绿，`overall_pass` 仍为 `false`（历史事实保留）。

## 1. 冻结：候选提交与四书文件 SHA

候选提交（已打 `NON_COMPLIANT_CANDIDATE-*` tag）：

| 提交 | 内容 |
|---|---|
| `f64a25ddd8ef43aef9ad75e189e72a4f9d373938` | 数据+代码+快照+报告（含 383 章蒸馏） |
| `16c72b4abffbf69bc7b39f1cd4553715192a08ab` | provenance + QUALITY_REPORT |
| `4d77062d6ec72182e0131aa303f81a659719ec19` | 初审整改（常量/测试/账本/archive/标记） |
| `51eb92b5e332fd425e241c940ec4c45c243db6ed` | 证据修正（receipt 降级等） |

被验收文件 SHA-256（以 `51eb92b` 提交为准；抽检前须 `git checkout 51eb92b` 复核一致）：

| 文件 | SHA-256 |
|---|---|
| `sanmingtonghui/all_rules.json` | `5c258e168321205020e376fa65d55d1ed4467d4bb97eaf3dc97d10673dc9f2b3` |
| `sanmingtonghui/all_mcq.jsonl` | `56d0b57fede654faf413a7b926429ef4f343502cd5ab7eb2d71f64ee78d8ec2d` |
| `qiongtongbaojian/all_rules.json` | `894901a1a6e9095d7201245fbe4231b94c4e09d36aea372ff9090c26502c5007` |
| `qiongtongbaojian/all_mcq.jsonl` | `a785dfb6bef72b34d648e03db2332f9b84a434d5b4a9deb6add78c77d8b64faf` |
| `ditiansui/all_rules.json` | `45b30b5023e8fbbb41d5eb0459b3108008fb51d75f2ea56ecb0b48074ae73ced` |
| `ditiansui/all_mcq.jsonl` | `f23938c54b2bdfc838db6d059a6f4702bd5b47654bf1e6f92ebe25e5c79e2d87` |
| `zipingzhenquan/all_rules.json` | `be6c01562f7f47d337715801a64d4161ab24e4f9dbe6692e03222b6623230a43` |
| `zipingzhenquan/all_mcq.jsonl` | `e5ba00bd28129fba0a2b5fa5dbbed9aae67354ef4fe9a0eddf3cd850d952c779` |

抽检必须同时覆盖四书（sanmingtonghui 为新增 383 章主体；其余三书为既有候选）。规则溯源对照原文用各书 `raw_*.txt`（sanmingtonghui 为 `raw_001..383`）。

## 2. 分层抽样算法与随机种子

### 2.1 总体与分层

- 规则总体：四书 `all_rules.json` 全部规则（sanmingtonghui 8043、qiongtongbaojian 2312、ditiansui 799、zipingzhenquan 156）。
- MCQ 总体：四书 `all_mcq.jsonl`（sanmingtonghui 6103、qiongtongbaojian 2120、ditiansui 646、zipingzhenquan 155）。
- 主分层（sanmingtonghui）：按**卷段**分层。以快照 manifest 标题确认的卷边界：

| 卷段 | 章节区间 | 说明 |
|---|---|---|
| 卷一–卷四 | ch 1–80 | legacy bootstrap |
| 卷五 | ch 81–89 | 新增起始 |
| 卷六 | ch 90–162 | |
| 卷七 | ch 163–184 | |
| 卷九 | ch 185–244 | 源站卷序交错（卷八在 245） |
| 卷八 | ch 245–304 | |
| 卷十 | ch 305–346 | |
| 卷十一 | ch 347–367 | |
| 卷十二 | ch 368–383 | 含 ch383 五言独步（最稠密） |

- 其余三书不分卷：按书籍整体为单层，均匀抽样。

### 2.2 抽样算法

- 使用 `random.Random(SEED)`，**随机种子固定为 `0xA5C0DE20260820`（十进制 `46655431411894304`）**，在文档与审核包中冻结。
- 每层内：对该层规则 id 列表 `ids`，`random.Random(SEED + stratum_index).shuffle(ids)`，取前 `k` 条；MCQ 同理独立抽样（不同层序号偏移，避免规则/MCQ 同种子重合）。
- 边界章节**必抽**（不占随机配额）：ch 1、80、81、90、163、185、245、305、347、368、383 —— 每边界章的全部规则纳入审核（边界章规则数一般 1–30 条）。
- 产出：`sample_manifest.json`（固定 SEED + 算法版本 + 各层抽样 id 清单 + 边界章 id 清单），抽样前由脚本一次性生成并冻结。

### 2.3 抽样数量（提案值，审核时确认）

| 书 | 规则抽样 | MCQ 抽样 | 说明 |
|---|---|---|---|
| sanmingtonghui | 约 240（8043 的 ~3%，按层 9 层每层 ~26 + 边界章另计） | 约 120 | 主体验收对象 |
| qiongtongbaojian | 70 | 35 | 既有候选 |
| ditiansui | 30 | 15 | 既有候选 |
| zipingzhenquan | 20 | 10 | 既有候选 |
| **合计** | **约 360 条规则 + 180 道 MCQ** | | 单人 2–3 日工作量 |

边界章规则另计（约 80–120 条）。最终抽样数在审核后冻结于 `sample_manifest.json`。

## 3. 错误定义

### 3.1 严重错误（Critical）

1. **主体/条件/结论被曲解**：规则 `subject`/`condition`/`rule` 与原文明显相反或错误（如原文"忌火"被写成"喜火"）。
2. **MCQ 标准答案错误**：唯一正确选项错误，或存在多个正确选项（题干/选项矛盾）。
3. **explanation 无据或相反**：解析内容得不到原文支持，或与标准答案矛盾。
4. **明显幻觉**：规则/解析内容在原文中不存在或不可溯源。
5. **出处不一致**：`original_text` 无法在对应 `raw_*.txt` 中定位，或定位到无关内容。

### 3.2 一般错误（Minor）

1. 措辞不准确但不改变语义。
2. 条件表述遗漏次要限定。
3. MCQ 选项冗余/表述重复，但不影响唯一正确性。
4. explanation 可溯源但引用偏差（如缩写、合并句）。

## 4. 接受/扩样/拒绝门槛（提案值）

以**严重错误率**（critical 项数 / 审核总项数）为主指标，一般错误率为辅：

| 严重错误率 | 一般错误率 | 决策 |
|---|---|---|
| ≤ 2% | ≤ 15% | **接受** → 标记 `ACCEPTED_LEGACY_CANDIDATE`（保留预算超限与 provenance partial 历史事实） |
| > 2% 且 ≤ 5% | 任意 | **边界 → 扩样**：在超标层/全书将样本加倍（规则+MCQ），重审后回落到本表决策 |
| > 5% | 任意 | **拒绝** → 不重冻结，另立新预算协议重跑 |
| 任意 | > 15% | **扩样评估**：一般错误率过高反映可用性风险，扩样后视严重错误率最终决策 |

单类规则（如某卷段）严重错误率 > 8% 视为该卷段级联不合格，即使全书均值达标，该卷段应单独标记并在扩样时整段复核。

## 5. 审核人与审核结果格式

### 5.1 审核人要求

- 审核人须为**独立于生成过程**的命名字面审核人（名单在审核包中记录），具备命理古籍阅读能力。
- 每项审核记录审核人签名与审核时间。

### 5.2 审核结果格式（不可变审核包）

输出 `acceptance_review_package_v1.json`（+ 其 SHA-256 指纹），逐项记录：

```json
{
  "item": { "book": "sanmingtonghui", "type": "rule|mcq", "id": "smth_193_008", "source_chapter": 193 },
  "verdict": "PASS|FAIL",
  "error_type": "critical|minor|null",
  "error_category": "distortion|answer_wrong|unsupported|hallucination|source_mismatch|wording|…",
  "evidence_text": "原文中与该项相关的关键句子",
  "note": "审核人说明",
  "reviewer": "姓名",
  "reviewed_at": "2026-08-20T…"
}
```

包内另含：`sample_manifest.json` 指纹、`overall_stats`（分书/分卷 PASS/FAIL 计数、严重/一般错误率）、`boundary_chapters` 结果、`final_verdict`（`ACCEPTED_LEGACY_CANDIDATE | EXPAND_SAMPLE | REJECT`）、`reviewer_list`。审核包提交入库后其 SHA-256 冻结，后续修改视为篡改。

## 6. 抽检覆盖项（对应审核条目）

- 383 章不同卷段及边界章节（第 2 节分层 + 边界必抽）。
- 规则原文与出处一致性（`original_text` vs `raw_*.txt` 定位）。
- 条件/主体/结论是否被模型曲解（对照原文语义）。
- MCQ 唯一正确答案（题干-选项-答案一致性）。
- explanation 是否得到原文支持。
- 重复、答案泄露（选项/解析泄露标准答案）和明显幻觉。

## 7. 决策后动作（仅内容接受后触发）

1. 标记 `ACCEPTED_LEGACY_CANDIDATE`（git tag + `NON_COMPLIANT_CANDIDATE.md` 状态更新），保留历史事实。
2. 审批 Phase 8 重冻结：更新 3 个 blob SHA（`qiongtongbaojian/all_rules.json`、`qiongtongbaojian/quarantine_rules.jsonl`、`sanmingtonghui/all_rules.json`）。
3. 配置外部 artifact store：上传 tar，生成绑定（外部 URI、SHA-256、文件大小、上传时间、存储后端身份、回读验证结果）的回执。
4. 干净工作区重跑正式门禁（先隔离/收尾 Phase 9A 未提交修改）：测试前写 pre-run manifest、运行期间禁止改工作区、测试后核对 HEAD/diff/输入指纹、要求 exit 0、发布权威 JUnit 与 receipt。

## 8. 风险与开放项

- 抽样为随机+分层，无法穷尽所有错误；边界章必抽以覆盖交接/稠密段。
- 审核人主观性：错误判定以"原文证据"为准，争议项由第二审核人仲裁。
- 本设计即使通过，`overall_pass=false` 保持（历史非合规事实不洗白）。
