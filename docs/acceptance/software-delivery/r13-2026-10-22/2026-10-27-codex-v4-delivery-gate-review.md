# v4 节气验收器只读复核备忘

- 日期：2026-10-27（Asia/Shanghai）。
- 性质：独立子任务工程复核，供主审核裁定使用；不是六条官方冲突终裁或最终人工验收。
- 范围：`scripts/verify_solar_terms_independent.py`、两份 contract/verifier 测试、e74/e75/e77。
- 实施边界：未改实现、生产表、历史运行件、索引；未全量重算、未访问星历缓存、未安装或调用 provider。
- 当前验收器 SHA256：`d875e130c9ad05392f10bdd741da94f98e6b903b5e84a44c7eb9b041b9b44946`，与 e74 绑定一致。

## 1. 已落实并可保留的结论

1. `compare_moment` 473–516 行分别输出 UTC、UT1、生产模型钟面、TT 区间距离及分解项；2100 年测试恢复 UTC 与生产模型超过 100 秒差的意图。
2. `evaluate_gates` 693、705 行将全行 `civil_out_of_tolerance == 0` 加入 `ok`。e74 保存 `precision_civil_pass=false`、`ok=false`，323 项超差未获豁免。
3. e74-run.log 第 80 行实际打印 `RESULT: FAIL（civil_over_tolerance=323; official_conflicts_pending=6）`。e75 §7 只写六冲突是文字摘要错误，不能据此认定代码放绿，也不能据其宣称只剩六冲突。
4. 正式 CLI 容差只接受有限 120 秒；e77 的 nan、inf、-1、1 负例均 exit 2。非正式容差另标 experimental 且主入口强制 ok=false。
5. 六条官方冲突仍为 `PENDING_SOURCE_REVIEW`，未自动关闭。TT 量化区间兼容性不再声称全量纯算法误差小于两秒。

## 2. 尚未落实：历史模型被称作测定期与真实 UTC

验收器 83–85、570–571、873–874 行只按 `year <= 2026` 分类，因而把 1899–2026 全部 3072 行称为测定期。e74 自身固定的 ΔT 表覆盖起点是 1973-01-02。直接统计其 3072 行：

| 状态 | 数量 |
| --- | ---: |
| UT1 来源为内置 ΔT 表 | 1296 |
| UT1 来源为表外 extrapolation | 1776 |
| UT1 链闭合残差为 null | 1776 |
| UTC 链闭合残差为 null | 1764 |

因此 `0/3072` 可以保留为当前混合约定下的数值比较统计，不能命名为 3072 项已验证的真实 UTC 测定精度。表外历史估计不自动等于错误，但必须与观测资料段分列；没有 UTC 的历史年代亦不能称为真实 UTC。历史 GMT/UT1 的恰当比较仍可保留，需明确来源、约定与不确定性。

## 3. 尚未落实：1972 年 UTC 分支边界错误

`_leap_era_jd` 177–179 行返回第一条闰秒生效日；`utc_offset_seconds` 198–201 行把它当作 UTC 新体制起点。此安装的第一条是 JD 2441499.5（1972-07-01），不是 1972-01-01。

不求天文根、只以 bundled timescale 建立 1972-03-20 12:00 UTC 的控制：

- v4 返回 TT−所谓 UTC = 42.410391569 秒，来源 `pre1972_utc_tracks_ut1_within_0.1s`，闭合残差 null。
- 同一时刻的 TT−UTC 为 42.183999717 秒。
- 差 0.226391852 秒。没有突破 120 秒，不影响这个样本的粗粒度门；但说明分支与标签实际错误，也不能支持声称 UTC 与 UT1 差统一小于 0.1 秒。

不要把 Skyfield 在 1972 前给出的追溯 UTC 值当作当时真实 UTC；上述控制特意选择 1972 年已实施新 UTC 体制的月份。

## 4. 尚未落实：缺少逐行链闭合可被其他行的零值掩盖

`_ROW_MEASURES` 528–531 行未要求两条链闭合字段；538–544 行对 null 直接跳过；612–615 行汇总剩余值；668–672 行只看总体 max。构造两条来源均声明为表内的 2024/2025 行，第一行双链闭合为 0，第二行双链闭合为 null，仍得到：

```text
utc_chain_pass=true
ut1_chain_pass=true
offset_sources_pass=true
ok=true
```

现有源允许历史/外推行 null，但表内行不应默默缺失。应按每行来源定义必需闭合或明确 unavailable 状态，再分组汇总；不能用一条已验证行代替其他行。这个探针针对纯函数的失败封闭契约，不主张当前 e74 的 2024/2025 行实际丢了闭合值。

另：`acceptance_passes` 636–678 行只看测定期，可能返回 true 而 `evaluate_gates(...)["ok"]` 为 false；当前 main 使用后者，没有放过 323 项。纯函数名称与两套语义仍易被调用方误用，应统一权威入口或明确命名边界。

## 5. 复现方法

以下探针只读源码与 bundled 时间资料，不加载星历或缓存文件；关闭字节码，避免生成 pyc：

```python
# 在仓库根用 .venv/Scripts/python.exe -B 执行。
import datetime as dt
import importlib.util
import json
from skyfield.api import load

spec = importlib.util.spec_from_file_location("v", "scripts/verify_solar_terms_independent.py")
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
ts = load.timescale(builtin=True)
v._TIMESCALE = ts
t = ts.utc(1972, 3, 20, 12)
print(v.utc_offset_seconds(float(t.tt), t))
print((float(t.tt) - v.calendar_jd(t.utc_datetime().replace(tzinfo=None))) * 86400)

row = dict(key="2024|x", deviation_seconds=0., model_deviation_seconds=0.,
           tt_deviation_seconds=0., conversion_identity_error_seconds=0.,
           decomposition_residual_seconds=0., utc_chain_closure_error_seconds=0.,
           ut1_chain_closure_error_seconds=0.,
           utc_offset_source="frozen_tai_utc_no_leap_since_2017",
           ut1_offset_source="skyfield_builtin_delta_t_table", dt_source=v._dt_source_label(2024))
other = dict(row, key="2025|x", utc_chain_closure_error_seconds=None,
             ut1_chain_closure_error_seconds=None)
c = v.build_conclusions([row, other], 2, [], [], [], [], 120, 48, 48)
print(v.evaluate_gates(c))

with open("docs/acceptance/software-delivery/r13-2026-10-22/evidence/e74-solar-terms-v4-real-utc.json", encoding="utf-8") as f:
    report = json.load(f)
measured = [r for r in report["rows"] if int(r["key"].split("|")[0]) <= 2026]
print(len(measured), sum(r["ut1_offset_source"].endswith("extrapolation") for r in measured))
print(sum(r["utc_chain_closure_error_seconds"] is None for r in measured))
```

## 6. 建议交接

保留 e74 的 TT 兼容性与全表 323 项条件超差结果；追加修正 e75 的 RESULT 摘要。先修历史/观测/预测分组、1972 分支及来源对应的逐行闭合门，再讨论精度范围裁定。六条官方冲突、真实 provider、干净 Windows 与真人验收仍各自保持未决；本备忘没有批准重生成生产表、降低正式精度、缩小支持域或最终交付。
