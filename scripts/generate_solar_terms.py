#!/usr/bin/env python3
"""重建 knowledge-base/solar_terms.json（节气精确时刻表，UTC+8）。

数据来源（L2，天文计算）：lunar_python（寿星天文历实现）的 JieQi 表。
独立核验（L1）：tests/chart_acceptance/cases_l1_solar_terms.json 中香港天文台
（HKO）公布的 2024/2025 二十四节气日期与时刻，逐条比对，容差 ±2 分钟
（HKO 四舍五入到分，寿星取整到分，允许 1 分钟舍入差）。

写入格式（沿用旧表形状）：{"YYYY|节气名": [月, 日, 时, 分, true], ...}，
覆盖 1900-2100 全部 24 节气，全部 verified=True（具有分钟精度时刻）。

用法：python scripts/generate_solar_terms.py [--check]
  --check  只校验现有表与 L1 锚点/结构约束是否一致，不写文件。
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from lunar_python import Solar

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from bazi_calculator import SOLAR_TERM_NAMES  # noqa: E402
from scripts.generate_chart_acceptance_refs import _norm_term_name  # noqa: E402

TABLE_PATH = os.path.join(ROOT, "knowledge-base", "solar_terms.json")
ANCHOR_PATH = os.path.join(ROOT, "tests", "chart_acceptance", "cases_l1_solar_terms.json")
DATE_ANCHOR_PATH = os.path.join(ROOT, "tests", "chart_acceptance", "cases_l1_solar_term_dates.json")
# D09：出生年份支持域 1900-2100；表额外生成 1899/2101 作为起运跨年查询的缓冲节气
# （不因此扩展支持的出生年份，API 侧仍由 BirthInfo 的 1900-2100 约束把关）。
BUFFER_YEARS = 1
START_YEAR = 1900 - BUFFER_YEARS
END_YEAR = 2100 + BUFFER_YEARS
ANCHOR_TOLERANCE_MINUTES = 2
# L1 日期锚点 vs L2 时刻的午夜边界分歧容限：表内时刻离午夜不足该值时，
# 两个独立实现的分钟级差异即可造成日期不同，不视为表错误（需逐条登记）。
MIDNIGHT_BOUNDARY_MINUTES = 15

# 粗校验：每个节气允许出现的公历月与日窗口（防整体错位；非精度判据）
DATE_WINDOWS: dict[str, tuple[int, int, int]] = {
    "小寒": (1, 4, 7), "大寒": (1, 19, 22), "立春": (2, 2, 6), "雨水": (2, 16, 21),
    "惊蛰": (3, 4, 8), "春分": (3, 18, 23), "清明": (4, 3, 7), "谷雨": (4, 18, 22),
    "立夏": (5, 4, 8), "小满": (5, 19, 23), "芒种": (6, 3, 8), "夏至": (6, 19, 24),
    "小暑": (7, 5, 9), "大暑": (7, 21, 25), "立秋": (8, 5, 9), "处暑": (8, 21, 25),
    "白露": (9, 6, 10), "秋分": (9, 21, 25), "寒露": (10, 6, 10), "霜降": (10, 21, 25),
    "立冬": (11, 5, 9), "小雪": (11, 20, 24), "大雪": (12, 5, 9), "冬至": (12, 20, 24),
}


def generate_table() -> dict[str, list[int | bool]]:
    """1900-2100 全部 24 节气，值 = [月, 日, 时, 分, True]。"""
    table: dict[str, list[int | bool]] = {}
    for year in range(START_YEAR, END_YEAR + 1):
        moments: dict[str, tuple[int, int, int, int]] = {}
        # 合并多个锚点的节气表，保证覆盖公历年 year 的全部 24 节气
        for anchor in ((year, 2, 4), (year, 6, 15), (year, 11, 20), (year + 1, 1, 20)):
            jieqi = Solar.fromYmd(*anchor).getLunar().getJieQiTable()
            for key, moment in jieqi.items():
                name = _norm_term_name(key)
                if name in SOLAR_TERM_NAMES and moment.getYear() == year:
                    moments[name] = (moment.getMonth(), moment.getDay(),
                                     moment.getHour(), moment.getMinute())
        missing = [n for n in SOLAR_TERM_NAMES if n not in moments]
        if missing:
            raise RuntimeError(f"{year}: 节气缺失 {missing}")
        for name in SOLAR_TERM_NAMES:
            m, d, h, mi = moments[name]
            table[f"{year}|{name}"] = [m, d, h, mi, True]
    return table


def check_structure(table: dict[str, list[int | bool]]) -> list[str]:
    problems: list[str] = []
    for key, (m, d, h, mi, verified) in table.items():
        year_s, name = key.split("|")
        year = int(year_s)
        if not (START_YEAR <= year <= END_YEAR):
            problems.append(f"{key}: 年份越界")
        if not verified or not (0 <= h <= 23 and 0 <= mi <= 59):
            problems.append(f"{key}: 时刻/verified 非法 {h}:{mi} verified={verified}")
        expect_month, lo, hi = DATE_WINDOWS[name]
        if m != expect_month or not (lo <= d <= hi):
            problems.append(f"{key}: 日期 {m}/{d} 不在窗口 {expect_month}/{lo}-{hi}")
    # 每年 24 个节气按实际时刻排序后，必须等于从「小寒」起的标准顺序，且相邻间隔合理
    canonical = ["小寒", "大寒", "立春", "雨水", "惊蛰", "春分", "清明", "谷雨",
                 "立夏", "小满", "芒种", "夏至", "小暑", "大暑", "立秋", "处暑",
                 "白露", "秋分", "寒露", "霜降", "立冬", "小雪", "大雪", "冬至"]
    if sorted(canonical) != sorted(SOLAR_TERM_NAMES):
        problems.append("SOLAR_TERM_NAMES 与标准节气名集合不一致")
    for year in range(START_YEAR, END_YEAR + 1):
        moments: list[tuple[tuple[int, int, int, int], str]] = []
        for name in SOLAR_TERM_NAMES:
            key = f"{year}|{name}"
            if key not in table:
                problems.append(f"{key}: 缺失")
                continue
            m, d, h, mi, _ = table[key]
            moments.append(((m, d, h, mi), name))
        moments.sort()
        if [name for _, name in moments] != canonical:
            problems.append(f"{year}: 排序后节气顺序不符标准 {[n for _, n in moments]}")
        for prev, cur in zip(moments, moments[1:]):
            gap_days = (cur[0][0] * 31 + cur[0][1]) - (prev[0][0] * 31 + prev[0][1])
            if not 10 <= gap_days <= 20:
                problems.append(f"{year}: {prev[1]}→{cur[1]} 间隔异常 {gap_days} 天")
    return problems


def check_anchors(table: dict[str, list[int | bool]]) -> list[str]:
    with open(ANCHOR_PATH, encoding="utf-8") as f:
        payload = json.load(f)
    problems: list[str] = []
    for anchor in payload["anchors"]:
        key = f"{anchor['year']}|{anchor['term']}"
        if key not in table:
            problems.append(f"锚点缺表项 {key}")
            continue
        m, d, h, mi, _ = table[key]
        am, ad, ah, ami = anchor["moment"]
        dev = abs((m - am) * 1440 + (d - ad) * 1440 + (h - ah) * 60 + (mi - ami))
        if dev > ANCHOR_TOLERANCE_MINUTES:
            problems.append(f"锚点不一致 {key}: 表 {m}/{d} {h}:{mi} vs 锚点 {am}/{ad} {ah}:{ami}（{dev} 分钟）")
    return problems


def check_date_anchors(table: dict[str, list[int | bool]]) -> tuple[list[str], list[str]]:
    """与 HKO 年曆文字档（1901-2100 逐日节气日期）逐条比对。

    返回 (硬错误, 午夜边界分歧)。硬错误 = 日期不同且表内时刻离午夜超过
    MIDNIGHT_BOUNDARY_MINUTES；边界分歧需逐条登记为已知残余风险。
    """
    if not os.path.exists(DATE_ANCHOR_PATH):
        return [], []
    with open(DATE_ANCHOR_PATH, encoding="utf-8") as f:
        payload = json.load(f)
    problems: list[str] = []
    boundary: list[str] = []
    for year_s, terms in payload["years"].items():
        for name, (am, ad) in terms.items():
            key = f"{year_s}|{name}"
            if key not in table:
                problems.append(f"日期锚点缺表项 {key}")
                continue
            m, d, h, mi, _ = table[key]
            if (m, d) == (am, ad):
                continue
            minutes_from_midnight = min(h * 60 + mi, 1440 - (h * 60 + mi))
            if minutes_from_midnight <= MIDNIGHT_BOUNDARY_MINUTES:
                boundary.append(f"{key}: HKO {am}/{ad} vs 表 {m}/{d} {h}:{mi:02d}"
                                f"（距午夜 {minutes_from_midnight} 分钟）")
            else:
                problems.append(f"日期锚点不一致 {key}: HKO {am}/{ad} vs 表 {m}/{d} {h}:{mi:02d}"
                                f"（距午夜 {minutes_from_midnight} 分钟，超出边界容限）")
    return problems, boundary


def diff_report(table: dict[str, list[int | bool]]) -> str:
    if not os.path.exists(TABLE_PATH):
        return "旧表不存在，跳过 diff"
    with open(TABLE_PATH, encoding="utf-8") as f:
        old = json.load(f)
    same = date_changed = time_changed = 0
    old_verified_changed = 0
    for key, (m, d, h, mi, _) in table.items():
        prev = old.get(key)
        if prev is None:
            continue
        if prev[0] == m and prev[1] == d:
            same += 1
            if (prev[2], prev[3]) != (h, mi):
                time_changed += 1
                if prev[4]:
                    old_verified_changed += 1
        else:
            date_changed += 1
    return (f"旧表 {len(old)} 项 → 新表 {len(table)} 项；同键日期一致 {same}（其中时刻修正 "
            f"{time_changed}，含旧 verified 项修正 {old_verified_changed}），日期改变 {date_changed}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="只校验现有表，不写文件")
    args = parser.parse_args()

    table = generate_table()
    structural = check_structure(table)
    anchor_problems = check_anchors(table)
    date_problems, date_boundary = check_date_anchors(table)
    print(f"生成 {len(table)} 项（{START_YEAR}-{END_YEAR} × {len(SOLAR_TERM_NAMES)}），"
          f"全部 verified=True")
    print("结构校验：", "PASS" if not structural else f"FAIL ({len(structural)})")
    print("L1 锚点校验：",
          f"PASS ({len(json.load(open(ANCHOR_PATH, encoding='utf-8'))['anchors'])} 条，容差 ±{ANCHOR_TOLERANCE_MINUTES} 分钟）"
          if not anchor_problems else f"FAIL ({len(anchor_problems)})")
    if os.path.exists(DATE_ANCHOR_PATH):
        with open(DATE_ANCHOR_PATH, encoding="utf-8") as f:
            n_dates = json.load(f)["year_count"] * len(SOLAR_TERM_NAMES)
        print(f"L1 日期锚点校验（HKO 1901-2100）：",
              f"PASS（{n_dates - len(date_boundary)}/{n_dates} 一致；"
              f"{len(date_boundary)} 条午夜边界分歧）"
              if not date_problems else f"FAIL ({len(date_problems)})")
        for b in date_boundary:
            print("  · 边界分歧：", b)
        for p in date_problems[:20]:
            print("  -", p)
    for p in (structural + anchor_problems)[:20]:
        print("  -", p)
    if structural or anchor_problems or date_problems:
        return 1

    if args.check:
        with open(TABLE_PATH, encoding="utf-8") as f:
            current = json.load(f)
        cur_date_problems, cur_boundary = check_date_anchors(current)
        table_problems = check_anchors(current) + check_structure(current) + cur_date_problems
        print("现有文件校验：", "PASS" if not table_problems else f"FAIL ({len(table_problems)})")
        if cur_boundary and cur_boundary != date_boundary:
            print(f"现有文件午夜边界分歧 {len(cur_boundary)} 条（与生成结果不同，需复核）")
        for p in table_problems[:20]:
            print("  -", p)
        return 0 if not table_problems else 1

    print(diff_report(table))
    with open(TABLE_PATH, "w", encoding="utf-8") as f:
        json.dump(table, f, ensure_ascii=False)
        f.write("\n")
    print(f"已写入 {TABLE_PATH}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
