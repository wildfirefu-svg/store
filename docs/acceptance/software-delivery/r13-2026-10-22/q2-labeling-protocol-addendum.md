# Q2 人工标注协议增补（工作清单与盲标量表）

> 状态：**准备件（prepared_not_labeled）**。本文件只规定「怎么标、怎么收、怎么验收」，不产出任何标签。
> 依据：`q2-holdout-protocol.md`（冻结与去重口径）+ `2026-11-03-codex-r193-adjudication.md` §T4
> （缩小规模仅作开发/标注准备；≥200 独立命盘标准不变；采购/外联/付费标注不由本协议代办）。
> 生成物：`proposals/q2-labeling-worklist.json`、`proposals/q2-labeling-sheet.csv`（盲标）、
> `proposals/q2-labeling-key.csv`（对照表，仅仲裁者持有）。

## 1. 现有可用池（事实）

- 17 个 `benchmark/datasets/*.jsonl` 共 5,196 例 / **111 位身份键**（`scripts/q2_t7_prepare.py identity`）。
- 开发集 `holdout200.jsonl` 占 **41 位**；剩余候选池 **70 位**（e282）。
- 污染核查（e284）：70 位中 **69 位完全干净**、1 位有本地未分析命盘、**0 位**出现在历史评测运行；
  仓库根 `bazi_data.db` 的 4 条已发布档案属池外命盘。
- 结论：可用池仍 70 位，距 ≥200 缺 **130 位新命主**；采购/合作/自建标注需 T4 授权。

## 2. 工作清单口径（`scripts/q2_labeling_worklist.py`）

| 项 | 口径 |
| --- | --- |
| 规模 | 70 位 × 每人最多 4 条 = **218 行**（当前实测 218） |
| 选题 | 同身份内先按规范化题干去重，再尽量覆盖不同 `domain`，按 `case_id` 稳定排序 |
| 排除 | 开发集 200 个 case_id 全部排除；不含任何 holdout 题目 |
| 盲标 | 量表**不含** `dataset_answer`；答案只出现在 `q2-labeling-key.csv`（仲裁者持有） |
| 不改动 | 不改 `benchmark/datasets/**`、`tests/case_db.json`、知识库与任何被跟踪数据 |

复算命令（只读、零外呼）：

```powershell
python scripts/q2_labeling_worklist.py --out proposals/q2-labeling-worklist.json --sheet proposals/q2-labeling-sheet.csv
pytest tests/test_q2_labeling_worklist.py -q
```

## 3. 标注流程（与 `q2-holdout-protocol.md` 一致）

1. **两名独立标注者**分别拿到盲标量表（同一份、互不可见），只依据命盘与选项作判断；
2. 判据按 `holdout-protocol` 的「核心判断与参考一致」定义：旺衰、格局、用神、主题结论四类；
3. 逐例填 `labeler_*_verdict`（选项字母或 `unsupported`）与 `reason` 摘要；
4. 分歧例进入**第三人仲裁**，写 `adjudicated_verdict` 与 `adjudication_note`；
5. 原始量表按文件 SHA256 留档（命名 `q2-label-<日期>-<标注者>.csv`），不得覆盖；
6. **禁止**由 AI/本系统代填任何 `verdict`；AI 输出只能作为「待核对的系统结论」列另存。

## 4. 验收口径（预注册，不得事后调整）

| 指标 | 门槛 |
| --- | --- |
| 独立命盘数（发布 holdout） | ≥ 200（dataset 侧候选 70 位另计；本地候选池按命盘计 2,609，标注包已出 200 个互不重复的命盘，e338；e339 进一步按规范化计算条件重出并给出准入清单，仍需 T4 落实标注产能与逐例资格核验） |
| 核心判断与参考一致率 | ≥ 95% |
| 一致率 Wilson 95% 下界 | ≥ 90% |
| 逐例标签完整性 | 100%（无空 verdict、无 `unknown` 冒充） |

未达到门槛时，只能报告「开发集结果」，不得称为发布 holdout 达标。

## 5. 边界（本轮明确不做）

- 不产生标签、不联系标注方、不购买语料、不调用模型（零外呼）；
- 不把 218 行当作 holdout：它只是**标注工单样本**，且题面去重后每位仅 4 条；
- 不改判据、不改 `holdout200.jsonl`、不改任何被跟踪数据；
- 采购与专业标注预算、合规与知情同意由 T4 裁决后另行执行。
