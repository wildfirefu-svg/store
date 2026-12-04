# Q2 holdout 样本准入清单（200 独立命盘）

> 依据：goal 文件 Q2「拟发布 holdout 至少 200 个独立命盘、核心判断与专业参考一致率 ≥95%、Wilson 下界 ≥90%」；
> 工程裁定 `2026-11-06-codex-e337-e338-adjudication.md` §2（候选组数≠合格 holdout）、§3A（地点键/记录 ID/计算条件须一致）、
> §3B（`charts_unique` 不得把计算失败算成功）、§3C（审计缺来源须显式未验）。
> 状态：**PREPARED_NOT_LABELED / HOLDOUT_ELIGIBILITY_PENDING / NOT_READY_FOR_FORMAL_DISTRIBUTION**
> 本清单只覆盖「可机械核查」的部分；带 ⚠ 的项目需要人工或外部输入，未完成前不得把批次称为正式 holdout。

## 1. 批次身份（分发前必须登记）

| 项 | 当前值 | 核查方式 |
|---|---|---|
| 批次 | `q2-holdout-e339`（seed 20261104，requested 200） | manifest `seed/requested` |
| sheet sha256 | `4af04913d01a9b65d8f80bcec9f7262223c214672a715e7362c74120c57bf246` | `scripts/q2_packet_audit.py` sources |
| key sha256 | `6e0b12e4d56f4ceddfbe080c80d767a909b37ffcd93432fd277c05ad239bd9f7` | 同上 |
| manifest sha256 | `bb10503afe9cc5aeaad846bdb0aeedea6c0d05b1b2543d68187ef8da9da15615` | 同上 |
| 对照义务集 | `proposals/q2-dataset-obligations.json`（17 份、5,196 例，`86e423cb…`） | `scripts/q2_packet_audit.py` obligations |
| 旧版保全 | `proposals/preserved/q2-packet-e338/`（sheet `39bfc6ef…`、key `cea83c63…`、manifest `af5a1e8d…`） | `preserved-e338.json` |

## 2. 硬性机械条件（全部必须为真）

1. `requested = sampled = computed_ok = 200`，`computed_failed = 0`，`underfilled = false`；
2. `charts_unique_computed = 200`（按**规范化计算条件**去重：出生时刻 + 归一出生地 + 引擎条件指纹，性别不入键）；
3. sheet/base 行数 200，`identity_id` 唯一且含规范地点（`出生时刻|性别|规范地点`），与 key 身份集合完全一致；
4. **本批观察事实（不是 goal 门槛）**：e339 批次恰有 200 个互不相同的出生分钟、200 个互不相同的四柱；这是该批的实测值，用来说明本批无同盘簇。**准入规则**仍是既有的「规范化计算条件唯一（出生时刻 + 归一出生地 + 引擎条件指纹，性别不入键）+ 与开发语料零重叠」；同四柱不同来源只报告、不硬删。不得由此新增「一律四柱互异」的 goal 门槛，也不得把观察值当准入条件；
5. 出生地必须解析到**可用的经度与时区**（真太阳时校正所必需；当前引擎只用经度，`chinese_city`/带经度的国际城市）；`country_fallback`（只有时区、无经度校正）或 `no_correction` 一律显式拒绝，不进入批次。**纬度未取得、当前引擎也不使用**，不得表述为「已取得完整经纬度」；
6. 与对照义务集 `proposals/q2-dataset-obligations.json`（17 份具名文件、5,196 例、111 位命主）**零重叠**：性别盲口径按归一化出生分钟比较；性别感知口径按（归一化出生分钟 + 归一化性别）在显式声明性别的语料行上求交（当前 5,196 例全部声明性别）。文件缺失 / 多出义务集外文件 / 内容 SHA 变化 / 行结构非法一律 `unverified` 且 `overlap = null`，不转 0；
7. sheet 无 `system_*` / `rule_version` 列；全部标注单元为空（审前）；
8. `scripts/q2_core_judgment_score.py --check-only` 退出码 1（未填），`identity_problems = 0`、`invalid_cells = 0`。

当前批次实测：条件 1–8 全部满足（e339 批次身份 + e340 审计拒绝门）。审计按**具名义务集**逐文件核对 path/bytes/sha256/cases，并把输入与冻结绑定（sheet/key SHA、地点/chart_key、计算条件指纹）纳入同一拒绝门：空/错类型 manifest、缺必需结构或记录、坏出生/日期/列、key 重复或非法值、冻结 SHA 不符 → `unverified`/`problems` 非零退出，`overlap` 保持 `null`；七项反例复验见 `evidence/e340-raw/e340-probes.json`。

## 3. ⚠ 待人工/外部核验（未完成不得分发）

1. **来源与原始记录**：每条候选的来源仓（case_db / real / celebrity / 合成）与原始记录 id 须逐例核对；`case_db` 4,128 例的采集与授权情况未逐例核。
2. **使用历史**：是否曾用于回归、开发集、提示词示例、参数调优、既有评测或已发布档案。仅证明「与 17 个 datasets 文件不重叠」，不证明其它使用面隔离。
3. **真实出生设置**：「北京默认值」是系统默认，不是出生事实。须区分「真实用户资料」与「固定设置合成盘」；后者可作候选，但须标注为合成并说明设置来源。
4. **许可与同意**：真实命主资料的存储/评测许可（`docs/user/data-and-privacy.md` 的本地优先与用户许可边界）须逐批确认。
5. **主题覆盖**：200 例的 grade（身强/身弱/身旺）、格局、用神分布需人工确认覆盖足够，不只看总数。
6. **组间隔离**：批次内同四柱不同来源的簇（当前 0 簇）须人工确认是否保留为独立案例。

## 4. 标注与判定（人工）

- 标注人：2 名专业人员独立盲标（sheet 无系统列、无历史答案），1 名仲裁人处理分歧；分歧与仲裁理由须留痕。
- 判定：`scripts/q2_core_judgment_score.py`；门槛 200 行需 **≥190 命中**（Wilson 下界 ≥0.90）。该分母仅在 200 行全部完整可判时成立，不得缩小分母套用。
- 结果登记：填完的 sheet、双方原始表、仲裁记录、scorer `--out` 输出一并入 evidence-index。

## 5. 变更与作废规则

- 任何改动（池、seed、去重键、地点解析、引擎版本、口径）都必须重出**新批次**并保留旧版；不得就地覆盖。
- 引擎版本/历法/换日/真太阳时/地点解析规则变化 → 旧批次结果不得与新股混用。
- 已有批次发现缺陷 → 追加勘误条目（不改旧日志），新批次登记差异（本次：旧包 7/200 四柱与新股不同，1 例日主变化，见 e339）。
