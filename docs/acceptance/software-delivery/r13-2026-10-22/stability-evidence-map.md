# S1–S10 稳定性判据 → 用例 → 证据 对照表

> **已被取代（2026-11-02，Round 193）**：本表只到「判据 → 测试文件」一行，不落到断言行，且把若干场景登记为「已验证」，不满足
> `2026-11-02-codex-r181-adjudication.md` §3 的复核要求。现行权威表为
> [`stability-obligation-assertion-map.md`](stability-obligation-assertion-map.md)（逐子句 → 精确断言 → C/P/G 判定）。
> 本文件仅作历史原件保留，不再更新；引用 S1–S10 覆盖状态时以新表为准。

> 来源：`docs/superpowers/plans/2026-10-22-xuanjizi-software-delivery-harness-goal.md` §8.2。
> 本表是 `quality-gates.md` S 节的可执行索引：每条判据指向具体测试文件与证据 id；
> 「残留」列写的是**尚未验证的范围**，不是「已通过」。更新本表须同时更新 `quality-gates.md` 与 `evidence-index.json`（检查器会校验引用存在性）。

| 判据 | 场景 | 测试文件（用例数） | 证据 | 残留（未验证范围） |
|---|---|---|---|---|
| S1 | 无正式版时先校验再发布；失败候选留存 | tests/test_stability_s1.py (3)、tests/test_stability_s1_failed_candidates.py (1) | e184、e190、e191 | 部分：失败候选清理策略未定 → R-17 |
| S2 | 同义/反问/否定/换主题 | tests/test_stability_s2.py (2) | e177 | — |
| S3 | 跨会话多日复用 | tests/test_stability_s3.py (2) | e23、e139、e186 | 跨机器/跨时区迁移未测 |
| S4 | ≥10 并发同条件、多进程竞争 | tests/test_stability_s4.py (2) | e177 | 真实 provider 并发未测（离线桩结论） |
| S5 | 生成中断/崩溃/取消/响应未知 | tests/test_stability_s5.py (4) | e178 | — |
| S6 | 新增/纠正/撤回事实 | tests/test_stability_s6.py (2) | e179 | 事实冲突取舍策略未定 |
| S7 | 全组合交错 | tests/test_stability_s7.py (3)、tests/test_stability_s7_analyze.py (2) | e183、e187 | 修订链与对话交错无专项用例 |
| S8 | 维度影响面可解释 | tests/test_stability_s8.py (5)、tests/test_stability_s8_revision.py (2)、tests/test_stability_s8_chain.py (2)、tests/test_stability_s8_years.py (2) | e182、e188、e189、e192 | 1900 以前年份、时辰未知/真太阳时等非常规输入未覆盖 |
| S9 | 证据三元 | tests/test_stability_s9.py (4)、tests/test_stability_s9_states.py (4) | e181、e185 | 冲突裁决策略非本门判定；反证链语义未校验 |
| S10 | 缓存旁路重复生成、离线导出、导出旧版 | tests/test_stability_s10.py (2) | e180、e23 | 并发旁路未覆盖 |

## 统计

- 判据总数：10；**已验证**：9（S2–S10）；**部分**：1（S1，缺口=R-17 清理策略）
- 用例总数：42 条（`tests/test_stability_*.py`）
- 全部用例零外呼、使用桩模型或离线渲染，不消耗真实模型调用

## 不证明的边界

- 离线桩只证明「机制与不变量」，不证明真实 provider 下的行为（并发/延迟/限流）。
- 用例通过不等于人工专业评审通过（Q2 仍未达标）。
- 本表不替代 `quality-gates.md` 的判定，也不构成验收结论。
