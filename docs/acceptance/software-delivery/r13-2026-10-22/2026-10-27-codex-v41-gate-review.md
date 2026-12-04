# v4.1 门禁只读复核备忘

日期：2026-10-27（Asia/Shanghai）。范围：`scripts/verify_solar_terms_independent.py`、e97/e98、两份聚焦测试。此文件是工程复核材料，供主裁定引用；不代替用户付费授权、生产变更批准或最终人工验收。不改生产实现/数据、历史报告，不重求4872个天文根，不调用provider。

## 1. 当前报告应保留的事实

- 当前验收器SHA256为 `de0263137741afbca042061bfe8b506def69c0f5d9ecfc9daf6f09d5e06d4bea`，与e97证据链一致；e97 SHA256为 `3dfaafb7784f936156f6bf9204d63d62a573fffae969d4f05ec483f2d7abdc7b`，与e98登记一致。
- e97确实包含4872行；TT量化兼容性最大距离1.242秒；全表民用±120秒门仍有323项超差，`precision_civil_pass=false`；六条官方冲突待核，`ok=false`。主门没有把覆盖外行从全表精度门豁免。
- `declared_coverage=1296`实际为1973–2026各24行：双链都处于实现声明来源内。其余3576行包含历史UT1估计/漂移UTC与未来假设，不等于3576行都属于未来，也不等于全部已验证。323项超差在此组；不能将1296子集通过写成全支持范围通过。
- e98撤回无页码的历史官方附注与“仅六项临界可排除转抄错误”等推断；六条仍为PENDING_SOURCE_REVIEW。
- 75项两文件测试实际复跑通过（禁用可选插件自动加载、禁用pytest缓存；未设PYTHONIOENCODING）。首次默认临时目录因`pytest-of-Administrator`权限拒绝得到74 passed/1 setup error；改用本次新建独立临时目录后75 passed，exit 0。不能将首次环境错误称为产品失败。

## 2. 仍存在可复现的逐行契约缺口

探针取e97中两条真实2024行（春分、秋分）作为干净数值基线，只调用纯聚合函数，不生成天文数据。见 [探针源](codex-v41-gate-review-obk73bl3/probe.py)、[完整结果](codex-v41-gate-review-obk73bl3/probe.stdout.json)、[命令身份](codex-v41-gate-review-obk73bl3/probe.meta.json)。基线`ok=true`。

| 只改第一行 | 实际结果 | 影响 |
| --- | --- | --- |
| 删除UTC/UT1两条`*_closure_required`与两条closure数值 | `ok=true`，两链`closure_present=true` | 缺测义务由缺失布尔字段决定，另一行有效数值仍可掩盖缺行 |
| 两条required改False，两条closure改None | 同上 | 来源仍为需要闭合的2024来源，未验证布尔标记和来源义务一致 |
| 删除`in_time_reference_coverage` | `ok=true`，1296式子集分组由2/0变成1/1 | 覆盖声明字段缺失被当合法覆盖外，未从来源标签重推导核验 |
| 将2024的UTC来源换成合法枚举`iers_utc_drift_1961_1971_declared`，closure=999秒 | `ok=true`，`offset_sources_pass=true` | 只验枚举成员，错误时代标签进入漂移诊断豁免分支，无时刻/标签一致性核验 |
| UTC来源改任意`fake` | `ok=false` | 无效枚举能被拒绝 |
| 核心民用度量改NaN | `ok=false` | 核心度量非有限值能被拒绝 |

根因定位：验收器647–654行依据行自报required/coverage布尔字段进行缺测和分组检查；662行仅检来源枚举；670–673行凭漂移标签排除UTC闭合门。e97当前行本身三种布尔字段完整，本探针**不证明本次报告虚绿**，证明“逐行缺测/来源契约已完全封闭”的声明过强。

最小可执行复现（仓库根目录；不读星历、不改被测行原件）：

```python
import copy, importlib.util, json
from pathlib import Path
spec = importlib.util.spec_from_file_location('gate', 'scripts/verify_solar_terms_independent.py')
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
saved = json.loads(Path('docs/acceptance/software-delivery/r13-2026-10-22/evidence/e97-solar-terms-v41-official-utc.json').read_text(encoding='utf-8'))
rows = [copy.deepcopy(next(r for r in saved['rows'] if r['key'] == key))
        for key in ['2024|春分', '2024|秋分']]
for field in ['utc_chain_closure_required', 'ut1_chain_closure_required',
              'utc_chain_closure_error_seconds', 'ut1_chain_closure_error_seconds']:
    rows[0].pop(field)
c = v.build_conclusions(rows, 2, [], [], [], [], 120.0)
print(v.evaluate_gates(c)['ok'])  # 当前输出 True；缺链行应被拒绝
```

最小修正边界：聚合端从来源契约推导闭合义务和覆盖分组；必要标记缺失/非布尔或与推导结果冲突时失败；来源需与事件TT/时制范围一致，不能仅凭合法字符串获得诊断豁免。补两行纯函数负例即可核验这些缺口，无须为纯聚合修正反复全表求根。

## 3. 漂移段闭合的语义边界

1961–1971的264行以IERS声明式给出民用偏移，但`utc_chain_closure_error_seconds`保存的是Skyfield已知不支持的历史UTC投影与声明值差，e97最大8.571257510584225秒，并被列为信息性字段。将不适用Skyfield投影差单列诊断是合理方向；它不能声称该字段通过≤1秒链门，也不能免去所用IERS链本身的数值/来源一致性验证。

本备忘不要求把已知不适用投影的8.57秒强压成零；应区分诊断差与实际转换链验证，防合法时代标签误用。1972起点已改到1972-01-01、1972上半年42.184秒控制通过；主`acceptance_passes`已委托统一`evaluate_gates`。

## 4. 续接建议与禁止范围

保留当前323项与六冲突的失败状态；先补聚合契约负例和最小修正，再在新证据路径留证。此复核不批准放宽120秒、缩小支持范围、改生产节气表、关闭官方冲突或用源码/本机PASS代替Windows/provider/真人验收。主裁定须在裁定索引与decisions登记本材料入口。
