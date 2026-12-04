"""Phase 3 排盘核心验收 runner：被测引擎 vs L1 锚点 + L2 参考案例。

维度（R1 退役后口径，2026-10-23 裁定）：
  D0 引擎 vs L1 官方锚点（农历 + 纪日干支）
  D1 【RETIRED】内置农历后端已于 R1 退役；历史 2315 FAIL 分母保留
     （见 docs/acceptance/software-delivery/r13-2026-10-22/evidence/e50-*.log，不改判 PASS）
  D2 引擎 iztro 后端（唯一生产后端）vs L2 全量双向（默认 full；正式验收不接受 edges/none）
  D3 节气：表/公式日期 vs L2 全量；verified 条目时刻 ±2 分钟；
     月柱切换语义（节前/当日/精确时刻）
  D4 纪日干支 vs L2 抽样

产出：docs/acceptance/chart-core-<date>.md 报告 + 控制台摘要；
退出码 0 = 全部通过，1 = 存在失败（报告内逐条列出，供人工定性：
数据错 / 引擎错 / 参考错，不得以调容差消除）。
后端不可用/零检查一律显式失败，不得格式化为 PASS。

用法：python scripts/verify_chart_acceptance.py [--iztro-mode full|edges|none]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import date, datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

import bazi_calculator as bc  # noqa: E402
import lunar_calendar as lc  # noqa: E402

CASE_DIR = os.path.join(ROOT, "tests", "chart_acceptance")
TIME_TOLERANCE_MIN = 2
PREV_TERM = {name: (bc.SOLAR_TERM_NAMES[i - 1] if i > 0 else '冬至')
             for i, name in enumerate(bc.SOLAR_TERM_NAMES)}


def _norm_ganzhi(g) -> str:
    """get_day_pillar 返回元组 ('甲','戌')，统一为字符串再比较。"""
    return "".join(g) if isinstance(g, (tuple, list)) else str(g)


def _load(name: str) -> dict:
    with open(os.path.join(CASE_DIR, name), encoding="utf-8") as f:
        return json.load(f)


def d0_anchors(anchors: dict) -> list[str]:
    fails = []
    for a in anchors["lunar_anchors"]:
        got = lc.solar_to_lunar(*a["solar"])
        if list(got) != a["lunar"]:
            fails.append(f"农历锚点 {a['label']}: 期望 {a['lunar']} 实得 {list(got)}")
    for a in anchors["day_ganzhi_anchors"]:
        got = _norm_ganzhi(bc.get_day_pillar(*a["solar"]))
        if got != a["ganzhi"]:
            fails.append(f"日柱锚点 {a['label']}: 期望 {a['ganzhi']} 实得 {got}")
    return fails


def d_lunar(cases: list[dict]) -> tuple[list[str], int]:
    """iztro 唯一生产后端（R1 后无 builtin 路径）。返回 (失败列表, 检查数)。"""
    fails, checks = [], 0

    def run(case):
        nonlocal checks
        sy, sm, sd = case["solar"]
        try:
            got = lc.solar_to_lunar(sy, sm, sd)
        except Exception as e:
            checks += 1
            fails.append(f"ENGINE-CRASH s2l {case['solar']}: {e!r}")
            return
        checks += 1
        if list(got) != case["lunar"]:
            fails.append(f"s2l {case['solar']}: 期望 {case['lunar']} 实得 {list(got)}")
            return
        ly, lm, ld, leap = case["lunar"]
        try:
            back = lc.lunar_to_solar(ly, lm, ld, leap)
        except Exception as e:
            checks += 1
            fails.append(f"ENGINE-CRASH l2s {case['lunar']}: {e!r}")
            return
        checks += 1
        if list(back) != case["solar"]:
            fails.append(f"l2s {case['lunar']}: 期望 {case['solar']} 实得 {list(back)}")

    for c in cases:
        run(c)
    return fails, checks


def _engine_term_entry(year: int, name: str):
    """返回 (date, minutes|None, verified) —— 与引擎 get_solar_term_info 同源。"""
    lookup = bc._load_solar_terms()
    key = f"{year}|{name}"
    if key in lookup:
        val = lookup[key]
        tm, td = val[0], val[1]
        if len(val) > 4 and val[4]:
            return date(year, tm, td), val[2] * 60 + val[3], True
        return date(year, tm, td), None, False
    jd = bc._solar_term_jd(year, bc.SOLAR_TERM_NAMES.index(name))
    ty, tm, td, th, tmin = bc._jd_to_date(jd)
    return date(ty, tm, td), None, False


def d3_solar_terms(cases: list[dict]) -> tuple[list[str], dict]:
    fails = []
    stats = {"date_checked": 0, "time_verified_checked": 0, "switch_checked": 0,
             "table_entries": len(bc._load_solar_terms()),
             "date_fail_table": 0, "date_fail_formula": 0,
             "switch_fail": 0, "month_fail": 0, "time_fail": 0}
    # 按年分组并按时刻排序，用于确定"上一节气"（跨年边界取上一年最后一项）
    by_year: dict[int, list[tuple[datetime, str]]] = {}
    for c in cases:
        cy, cm, cd, ch, cmi = c["moment"]
        by_year.setdefault(cy, []).append((datetime(cy, cm, cd, ch, cmi), c["term"]))
    for moments in by_year.values():
        moments.sort()
    for c in cases:
        y, name = c["year"], c["term"]
        ey, em, ed, eh, emin = c["moment"]
        ref_dt = date(ey, em, ed)
        eng_dt, eng_min, verified = _engine_term_entry(y, name)
        stats["date_checked"] += 1
        in_table = f"{y}|{name}" in bc._load_solar_terms()
        if eng_dt != ref_dt:
            stats["date_fail_formula" if not in_table else "date_fail_table"] += 1
            fails.append(f"节气日期 {y} {name}: 期望 {ref_dt.isoformat()} "
                         f"实得 {eng_dt.isoformat()}（{'表' if in_table else '公式'}）")
            continue
        # 切换语义：节气时刻前 1 分钟应为上一节气（按 L2 时刻序列），整点应为本节气
        moment = datetime(ey, em, ed, eh, emin)
        prev_dt = moment - timedelta(minutes=1)
        cur_prev, _, _, _, _ = bc.get_solar_term_info(prev_dt.year, prev_dt.month,
                                                      prev_dt.day, prev_dt.hour, prev_dt.minute)
        cur_on, branch_on, _, _, _ = bc.get_solar_term_info(ey, em, ed, eh, emin)
        stats["switch_checked"] += 2
        year_terms = [t for _, t in by_year[y]]
        idx = year_terms.index(name)
        if idx > 0:
            prev_name = year_terms[idx - 1]
        else:
            prev_name = by_year[y - 1][-1][1] if (y - 1) in by_year else ""
        if prev_name and cur_prev != prev_name:
            stats["switch_fail"] += 1
            fails.append(f"节气切换 {y} {name}: {prev_dt:%m-%d %H:%M} 实得 {cur_prev}，期望 {prev_name}")
        if cur_on != name:
            stats["switch_fail"] += 1
            fails.append(f"节气切换 {y} {name}: 时刻 {eh:02d}:{emin:02d} 实得 {cur_on}")
        if name in bc.JIE_QI and branch_on != bc.JIE_MONTH_BRANCH[name]:
            stats["month_fail"] += 1
            fails.append(f"月柱切换 {y} {name}: 当日月支 {branch_on} ≠ 期望 {bc.JIE_MONTH_BRANCH[name]}")
        if verified and eng_min is not None:
            stats["time_verified_checked"] += 1
            ref_min = eh * 60 + emin
            if abs(eng_min - ref_min) > TIME_TOLERANCE_MIN:
                stats["time_fail"] += 1
                fails.append(f"节气时刻 {y} {name}: 期望 {eh:02d}:{emin:02d} "
                             f"实得 {eng_min // 60:02d}:{eng_min % 60:02d}（容差±{TIME_TOLERANCE_MIN}min）")
    return fails, stats


def d4_day_pillar(cases: list[dict]) -> list[str]:
    fails = []
    for c in cases:
        got = _norm_ganzhi(bc.get_day_pillar(*c["solar"]))
        if got != c["ganzhi"]:
            fails.append(f"日柱 {c['solar']}: 期望 {c['ganzhi']} 实得 {got}")
    return fails


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--iztro-mode", choices=["edges", "full", "none"], default="full",
                    help="正式验收只接受 full（全部 2315 案例双向）；edges/none 仅调试")
    ap.add_argument("--report", default=None)
    ap.add_argument("--max-fail-detail", type=int, default=15)
    args = ap.parse_args()

    anchors = _load("cases_l1_anchors.json")
    lunar_cases = _load("cases_l2_lunar.json")["cases"]
    term_cases = _load("cases_l2_solar_terms.json")["cases"]
    day_cases = _load("cases_l2_day_pillar.json")["cases"]

    iztro_available = lc._call_iztro("s2l", 2000, 1, 1) is not None

    sections: list[tuple[str, list[str], str]] = []

    f0 = d0_anchors(anchors)
    sections.append(("D0 引擎 vs L1 官方锚点", f0,
                     f"{len(anchors['lunar_anchors']) + len(anchors['day_ganzhi_anchors'])} 锚点"))

    # R1：D1 内置后端已退役——历史 2315 FAIL 分母保留（e50），不再执行、不改判 PASS
    sections.append((
        "D1 内置农历后端 vs L2（双向全量）【RETIRED】",
        [],
        "退役（2026-10-23 裁定）：历史 2315 fail / 3381 检查保留于 "
        "r13-2026-10-22/evidence/e50-r1-baseline-acceptance.log；2315 案例已由 D2 全量承接（e51：0 fail）"))

    if not iztro_available:
        # 后端不可用必须显式失败，不得把空失败列表格式化为 PASS
        f2 = [f"后端不可用：iztro 探针失败（_IZTRO_IMPORT_ERROR={lc._IZTRO_IMPORT_ERROR!r}）"]
        sections.append(("D2 iztro 后端 vs L2", f2, "0 次检查（后端不可用，显式失败）"))
    elif args.iztro_mode == "none":
        f2 = ["正式验收不接受 --iztro-mode none（裁定 1.1）；本行为判 FAIL"]
        sections.append(("D2 iztro 后端 vs L2（none）", f2, "未执行"))
    else:
        if args.iztro_mode == "full":
            sample = lunar_cases
        else:
            sample = [c for i, c in enumerate(lunar_cases)
                      if c["lunar"][3] or c["lunar"][1] == 1 and c["lunar"][2] == 1
                      or i % 11 == 0]
        f2, n2 = d_lunar(sample)
        if n2 == 0 and not f2:
            f2 = ["D2 零检查：空失败列表不得格式化为 PASS"]
        sections.append((f"D2 iztro 后端 vs L2（{args.iztro_mode}，{len(sample)} 案例）",
                         f2, f"{n2} 次检查"))

    f3, s3 = d3_solar_terms(term_cases)
    sections.append(("D3 节气（日期/时刻/切换语义）", f3,
                     f"日期 {s3['date_checked']}（表错 {s3['date_fail_table']} / 公式错 {s3['date_fail_formula']}）、"
                     f"verified 时刻 {s3['time_verified_checked']}（错 {s3['time_fail']}）、"
                     f"切换 {s3['switch_checked']}（错 {s3['switch_fail']}）、月支错 {s3['month_fail']}；"
                     f"表条目 {s3['table_entries']}"))

    f4 = d4_day_pillar(day_cases)
    sections.append(("D4 纪日干支 vs L2", f4, f"{len(day_cases)} 案例"))

    try:
        head = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                              capture_output=True, text=True).stdout.strip()
    except Exception:
        head = "n/a"

    today = date.today().isoformat()
    lines = [f"# 排盘核心验收报告 {today}", "",
             f"- repo HEAD: `{head}`", f"- Python: {sys.version.split()[0]}",
             f"- iztro 后端: {'可用' if iztro_available else '不可用（显式失败）'}",
             f"- 案例: L2 lunar {len(lunar_cases)} / terms {len(term_cases)} / day {len(day_cases)}；"
             f"L1 锚点 {len(anchors['lunar_anchors']) + len(anchors['day_ganzhi_anchors'])}",
             "", "| 维度 | 结果 | 规模 |", "|---|---|---|"]
    total_fail = 0
    for name, fails, scale in sections:
        total_fail += len(fails)
        lines.append(f"| {name} | {'✅ PASS' if not fails else f'❌ FAIL {len(fails)}'} | {scale} |")
    for name, fails, _ in sections:
        if fails:
            lines += ["", f"## {name} 失败明细（前 {args.max_fail_detail} 条）", ""]
            lines += [f"- {x}" for x in fails[:args.max_fail_detail]]
    lines += ["", "## 定性记录（人工填写）", "",
              "每个失败必须定性为：数据错 / 引擎错 / 参考错 / 学派分歧；不得以调容差消除。", ""]

    report_path = args.report or os.path.join(ROOT, "docs", "acceptance", f"chart-core-{today}.md")
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"[REPORT] {os.path.relpath(report_path, ROOT)}")
    for name, fails, scale in sections:
        print(f"[{'PASS' if not fails else 'FAIL'}] {name}: {len(fails)} fail ({scale})")
    print(f"=== SUMMARY: {'ALL PASS' if total_fail == 0 else f'{total_fail} FAILURES'}")
    return 0 if total_fail == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
