"""生成 Phase 3a 排盘验收的 L2 参考案例（异实现交叉源：lunar_python）。

生成三个案例文件到 tests/chart_acceptance/：
- cases_l2_lunar.json        公历↔农历转换（含闰月边界、春节、两个密集全年）
- cases_l2_solar_terms.json  24 节气时刻（分钟级）
- cases_l2_day_pillar.json   纪日干支抽样

纪律（Phase 3 设计书 §3）：
- 本脚本只生成"参考值"，绝不导入被测引擎代码，避免互相污染。
- 生成时对 cases_l1_anchors.json 做自检：lunar_python 与 L1 锚点不一致 →
  写入生成文件的 selfcheck.anchor_disagreements 并以非零码退出（人工裁定）。
- 输出文件头部 _provenance 记录生成器、lunar_python 版本、时间戳。

用法：python scripts/generate_chart_acceptance_refs.py
"""
from __future__ import annotations

import json
import os
import sys
from datetime import date, timedelta

from importlib.metadata import version as pkg_version

from lunar_python import Solar, Lunar

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CASE_DIR = os.path.join(ROOT, "tests", "chart_acceptance")

START_YEAR, END_YEAR = 1900, 2100
DENSE_YEARS = (2024, 2033)  # 2033 含"2033年问题"闰十一月
TERM_YEAR_STEP = 5
TERM_EXTRA_YEARS = (1901, 2099, 2024, 2025, 2026)
DAY_PILLAR_STEP = 17

SOLAR_TERM_NAMES = [
    '立春', '雨水', '惊蛰', '春分', '清明', '谷雨',
    '立夏', '小满', '芒种', '夏至', '小暑', '大暑',
    '立秋', '处暑', '白露', '秋分', '寒露', '霜降',
    '立冬', '小雪', '大雪', '冬至', '小寒', '大寒',
]
# lunar_python 的 JieQiTable 键对部分节气用拼音常量
PINYIN_TO_CN = {
    'DA_XUE': '大雪', 'XIAO_XUE': '小雪', 'DONG_ZHI': '冬至',
    'DA_HAN': '大寒', 'XIAO_HAN': '小寒', 'LI_CHUN': '立春',
}


def _norm_term_name(key: str) -> str:
    return PINYIN_TO_CN.get(key, key)


def _provenance(name: str) -> dict:
    return {
        "name": name,
        "generator": "scripts/generate_chart_acceptance_refs.py",
        "reference_impl": f"lunar_python {pkg_version('lunar_python')}",
        "reference_layer": "L2（异实现交叉）；L1 锚点见 cases_l1_anchors.json",
        "generated_by": "manual run",
    }


def gen_lunar_cases() -> dict:
    dates: set[date] = set()
    # 每年固定抽样 + 春节
    for y in range(START_YEAR, END_YEAR + 1):
        for md in ((1, 1), (2, 15), (4, 5), (6, 15), (8, 8), (10, 1), (12, 31)):
            dates.add(date(y, *md))
        cny = Lunar.fromYmd(y, 1, 1).getSolar()
        dates.add(date(cny.getYear(), cny.getMonth(), cny.getDay()))
        # 该年闰月首末日（若有）
        lunar_year = Lunar.fromYmd(y, 1, 1)
        leap_month = lunar_year.getLeapMonth() if hasattr(lunar_year, 'getLeapMonth') else 0
        if leap_month:
            for ld in (1, 29, 30):
                try:
                    s = Lunar.fromYmd(y, -leap_month, ld).getSolar()
                    if s.getLunar().getDay() == ld:  # 该日存在
                        dates.add(date(s.getYear(), s.getMonth(), s.getDay()))
                except Exception:
                    pass
    # 密集全年
    for y in DENSE_YEARS:
        d = date(y, 1, 1)
        while d.year == y:
            dates.add(d)
            d += timedelta(days=1)

    cases = []
    for d in sorted(dates):
        l = Solar.fromYmd(d.year, d.month, d.day).getLunar()
        lm, leap = l.getMonth(), False
        if lm < 0:
            lm, leap = -lm, True
        cases.append({
            "solar": [d.year, d.month, d.day],
            "lunar": [l.getYear(), lm, l.getDay(), leap],
        })
    out = _provenance("L2 公历↔农历转换案例（含闰月边界、春节、密集全年）")
    out["case_count"] = len(cases)
    out["cases"] = cases
    return out


def gen_solar_term_cases() -> dict:
    years = set(range(START_YEAR, END_YEAR + 1, TERM_YEAR_STEP)) | set(TERM_EXTRA_YEARS)
    years = {y for y in years if START_YEAR <= y <= END_YEAR}
    cases = []
    for y in sorted(years):
        table: dict[str, object] = {}
        # 合并多个锚点的节气表，确保覆盖公历年 y 的全部 24 节气
        for anchor in ((y, 2, 4), (y, 6, 15), (y, 11, 20), (y + 1, 1, 20)):
            try:
                t = Solar.fromYmd(*anchor).getLunar().getJieQiTable()
            except Exception:
                continue
            for k, v in t.items():
                name = _norm_term_name(k)
                if name in SOLAR_TERM_NAMES and v.getYear() == y:
                    table[name] = v
        missing = [n for n in SOLAR_TERM_NAMES if n not in table]
        if missing:
            raise RuntimeError(f"year {y}: 节气表缺失 {missing}")
        for name in SOLAR_TERM_NAMES:
            s = table[name]
            cases.append({
                "year": y, "term": name,
                "moment": [s.getYear(), s.getMonth(), s.getDay(),
                           s.getHour(), s.getMinute()],
            })
    out = _provenance("L2 节气时刻案例（分钟级）")
    out["case_count"] = len(cases)
    out["cases"] = cases
    return out


def gen_day_pillar_cases() -> dict:
    cases = []
    d = date(START_YEAR, 1, 1)
    end = date(END_YEAR, 12, 31)
    while d <= end:
        gz = Solar.fromYmd(d.year, d.month, d.day).getLunar().getDayInGanZhi()
        cases.append({"solar": [d.year, d.month, d.day], "ganzhi": gz})
        d += timedelta(days=DAY_PILLAR_STEP)
    out = _provenance("L2 纪日干支抽样案例")
    out["case_count"] = len(cases)
    out["cases"] = cases
    return out


def selfcheck_anchors() -> list[str]:
    """lunar_python vs L1 锚点；不一致列表（空 = 通过）。"""
    with open(os.path.join(CASE_DIR, "cases_l1_anchors.json"), encoding="utf-8") as f:
        anchors = json.load(f)
    bad = []
    for a in anchors["lunar_anchors"]:
        y, m, d = a["solar"]
        l = Solar.fromYmd(y, m, d).getLunar()
        lm, leap = l.getMonth(), False
        if lm < 0:
            lm, leap = -lm, True
        got = [l.getYear(), lm, l.getDay(), leap]
        if got != a["lunar"]:
            bad.append(f"lunar anchor '{a['label']}': expected {a['lunar']} got {got}")
    for a in anchors["day_ganzhi_anchors"]:
        y, m, d = a["solar"]
        gz = Solar.fromYmd(y, m, d).getLunar().getDayInGanZhi()
        if gz != a["ganzhi"]:
            bad.append(f"day-ganzhi anchor '{a['label']}': expected {a['ganzhi']} got {gz}")
    return bad


def _write(name: str, payload: dict, disagreements: list[str]) -> None:
    payload["selfcheck"] = {
        "l1_anchor_disagreements": disagreements,
        "note": "非空 = lunar_python 与 L1 官方锚点存在分歧，需人工裁定后方可信任本文件",
    }
    path = os.path.join(CASE_DIR, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    print(f"[WRITE] {name}: {payload['case_count']} cases")


def main() -> int:
    disagreements = selfcheck_anchors()
    if disagreements:
        for d in disagreements:
            print(f"[SELFCHECK-FAIL] {d}")
    else:
        print("[SELFCHECK] lunar_python 与全部 L1 锚点一致")
    _write("cases_l2_lunar.json", gen_lunar_cases(), disagreements)
    _write("cases_l2_solar_terms.json", gen_solar_term_cases(), disagreements)
    _write("cases_l2_day_pillar.json", gen_day_pillar_cases(), disagreements)
    return 1 if disagreements else 0


if __name__ == "__main__":
    sys.exit(main())
