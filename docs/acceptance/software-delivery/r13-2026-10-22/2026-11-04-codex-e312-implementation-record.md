# e312 定向修复实施记录与交接

日期：2026-11-04（Asia/Shanghai）。依据：用户本轮“继续”及 `2026-11-04-codex-e312-adjudication.md` 允许的本地修复范围。角色：Codex 实施/本地验证，**不是外部跨模型审核、真人标注或最终接受**。原裁定规则和原证据保留；本记录说明后续实施状态，不把“允许修复”直接改写成 Q2 通过。

## 实际改动

- `scripts/q2_core_judgment_score.py` 升为 `q2-core-judgment-score@2`：统计阈值、机械检查和后续人工审核分开。CSV 缺列/重列、空/重复身份、双方义务集不一致、非法 key 值/版本均留机读错误报告；不再静默覆盖冲突 key 或因未知 ID 中断丢报告。
- 至少 200 个唯一输入、A/B 与仲裁完整性及合法值进入机械门；缺标仍是 missing，无法判定仍单列，不伪装成错误或正确。每维报告可判覆盖率及 missing/invalid，另报 A/B 分歧数。35/35 的统计值保留，但机械批次不足；165 个无法判定的批次保持覆盖率待审。
- 默认 sheet/key 绑定默认 worklist；自定义输入通过 `--manifest` 显式绑定冻结身份、出生/四柱/日主、key SHA 及清单内已有的系统 core。报告记录实际输入 SHA。该绑定只核文件内容一致性，**没有补造原数据缺失的地点/时基、历史隔离或人工来源证据**。
- CLI：0 表示本模式机械检查就绪，最多 `READY_FOR_REVIEW`；1 为不完整/不足/未达标/待审，2 为输入/输出错误。`--check-only` 对空白表返回 1。报告以 UTF-8 严格预编码并独占创建，既有输出或输入文件不覆盖。
- `READY_FOR_REVIEW` **不是正式准入**：输出持续包含 `final_acceptance=false` 和资格、真人来源、预注册覆盖处置及最终接受的人工审核义务。没有 manifest 或存在 uncertain 覆盖问题时不进入该就绪状态；不以每维必须 200 个可判结果替换原 goal。
- 标注手册和 holdout 协议统一为协调者保管 key 与含 `core` 的 JSON，A/B 和仲裁结果冻结前不得揭盲；删除系统百分比阈值锚定，改成待专家确认的中性量表，补盲态、身份/时间、依据、分歧与仲裁记录要求；用神统一为五类十神分组。
- 工作表生成器仅修正 key 的可见角色说明及旺衰四档声明，**未重抽样、未重生成候选/CSV、未改变排盘或分析规则**。

## 验证证据

目录：`codex-review-20261104-e312-fix/`。六份改动前原像均保留。

1. `red-tests.log`：修复前新增反例 **15 failed / 9 passed**，复现缺口；没有把原失败标成 xfail。
2. `venv-focused.log`：仓库 `.venv` 跑评分器及两个邻居文件，**36 passed，2.89s**。评分器自身 30 个测试，覆盖正常就绪及缺失/非法/重复/缩样/覆盖率/manifest/报告保护反例。
3. `fixed-case-receipt.json`：用保留的真实 CSV 列结构和**合成填写值**重放原 11 个探针，全部符合修复后预期；正常自洽对照也仅 `READY_FOR_REVIEW`，其余错误输入不越门。不是专业标注一致率。
4. `ruff.log`、`mypy.log`：指定源码/测试 ruff 通过，评分器 mypy 通过。

第一次邻居运行误用了系统 Python，4 个排盘相关测试因缺 `iztro_py` 失败；具体原因在 `final-test-tmp/test_main_writes_manifest_with0/w.json` 的 skipped 原因中。没有安装依赖、替换后端、改测试或吞掉失败；改用已有仓库 `.venv` 后上述 36 项通过。两次日志保留，不把前一次失败删去。

本轮未重跑全量 suite、API/E2E、冻结载荷或模型批次；不把定向通过扩称完整交付通过。

## 未决与下一步

- Q2 候选资格仍 `HOLDOUT_ELIGIBILITY_PENDING`：197 个 case_db / 3 个 real 的来源性质、历史使用隔离、真实设置、许可与主题/边界覆盖尚未核清。已有元数据盘点不能替代该审核；没有把候选置为 eligible。
- 中性量表/覆盖率处置须在看正式结果前由专业人员确认；A/B、仲裁及相关来源记录尚未发生。当前没有真实 Q2 一致率，不允许 AI 代填或代签。
- 先完成资格与预注册，再盲标冻结、计分并交人工审核。机械就绪无需再为相同本地修复申请授权；采购、招募、付费、生产替换、正式冻结、Git 与最终接受仍各守原边界。
- 原裁定 §4 采样发现的 quality-gates.md 活动 SHA 漂移由对应变更者核证登记，本轮未改该文件、未改签其未知变更。原 `checker PASS` 仍不能作为本轮当前通过声明。

状态：**LOCAL_MECHANICAL_FIX_VERIFIED / HOLDOUT_ELIGIBILITY_PENDING / HUMAN_LABELS_PENDING / NOT_ACCEPTED**。本轮未外呼、未改生产运行时代码/数据/载荷、未清锁、未 stage/commit/push、未操作 goal。
