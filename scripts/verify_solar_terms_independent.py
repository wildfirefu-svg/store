#!/usr/bin/env python3
"""D09/R2 独立节气验收轨 v4.1（裁定 2026-10-27 §4 + r67 裁定 §2 修正版）。

对 knowledge-base/solar_terms.json 全部 4872 项（1899–2101×24）做 Skyfield+JPL
DE440s 独立重算，按五类分列结论：
  1) 计算完成（工程层：精确键集合、逐行有限值、锚点/日期锚点完整覆盖）
  2) 分钟表一致性：生产时基量化区间 [M−0.5s, M+59.5s) 距离 ≤2s（裁定 §2.2/2.3）。
     该门只证明与分钟表的兼容性，不声称全量纯算法误差均 ≤2s（§2.4）。
  3) 民用转换差（正式指标）：dev_civil = 真实 UTC+8 − 表 UTC+8；±2 分钟门不放宽。
     v4 修正（裁定 2026-10-27 §4 行1）：v3 把 UT1 链投影（TT−ΔT_sky）当作 UTC 链，
     同一 TT 事件的“真实 UTC 投影”与“生产模型钟面”相差可达 >100s（如 2100 春分
     ≈117.9s），两量必须分列。真实 UTC 偏移按四口径取源（v4.1 修正 r67 §2①：
     v4 曾把 UTC 体制起点错取首条闰秒日 1972-07-01，1972 上半年误走 UT1 分支，
     1972-03-20 得 TT−UTC=42.410s，正确值为 42.184s）：
        a) 1961 前：UTC 体制尚未建立，民用钟面即 GMT/UT1 → 来源标签明示；
        b) 1961-01-01–1972-01-01：UTC“弹性秒”漂移段，TAI−UTC = a+(MJD−MJD0)×b
           按 IERS UTC-TAI.history 官方分段式逐行闭合核对；
        c) 1972-01-01 起（整秒闰秒体制）：TT−UTC = 32.184 + (10 + 闰秒数)，
           逐行闭合核对（1972 上半年闰秒数=0 → 42.184s）；
        d) 上次闰秒（2017-01-01）之后：冻结口径 TT−UTC = 69.184（无新增闰秒
           假设），来源标注；另给 UT1 跟踪口径（UTC≈UT1，即历史上闰秒惯行
           做法）作诊断对照。
     UTC 链与 UT1 链用完整精度分别闭合（TT−UTC、TT−UT1），偏移来源与数据摘要
     写入报告；缺失来源标签不是合法标签（§4 行3）。
  4) 官方冲突：HKO 日期不一致项全部 PENDING_SOURCE_REVIEW（§3）；e62 的
     3:3 归因已撤回（astrometric/apparent 错配），不构成对官方日期的定性。
  5) 预测假设：逐事件 ΔT 取自实际生产链（ShouXingUtil.dtT，按事件时刻求值），
     非 dtCalc(整数年)；NASA 分段式仅作对照基线并明示实际转换所用模型。
     v4.1 修正（r67 §2②）：v4 以“事件年 ≤ 2026”声明 3072 行“测定期”，
     但其中 1776 行 UT1 在 ΔT 表外、1776 行 UT1 闭合缺失、1764 行 UTC 闭合
     缺失——年份切分不构成覆盖声明。现按**时间参考声明覆盖**分列：
        - declared_coverage：UTC 与 UT1 两链均落在声明来源内（漂移段/闰秒表/
          冻结事实 × ΔT 表内插值），闭合残差逐行可核；
        - out_of_coverage：任一链依赖外推/假设（UT1 表外外推或 2027 起
          “无新增闰秒”），偏差单列，不计入已验证精度。
     ±2 分钟门对两者都按 120s 原值报告。任何“闭合应为存在却为 None”的行
     直接判 FAIL（r67 §2③：null 曾被他行零值掩盖）。

时基契约（裁定 §2.2）：生产链为
  TT → TT − dtT(TT−J2000) → +8 小时 → Solar.fromJulianDay（先秒四舍五入再进位）
  → 取时分。因此表的分钟 M 对应民用秒区间 [M·60−0.5, M·60+59.5)。

分解恒等式（裁定 2026-10-27 §4 行2，正式门禁 |残差| ≤ 1e-3s）：
  dev_civil = 量化区间内位置 + 带符号区间距离 + (生产 dtT − 真实 TT−UTC 偏移)
  v3 的分解残差列把“区间内位置”误当残差（e70 worst_10 最大 59.507s），v4 修正。

历史 e49/e60/e62/e70/e72/e73 报告保留为调查证据；本脚本不覆写任何旧报告
（报告路径排他创建），也不写节气 JSON。退出码：0=全部门通过且无待核冲突；1=任一 FAIL。
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.metadata as importlib_metadata
import json
import math
import os
import sys

from skyfield.api import Loader
from skyfield.framelib import ecliptic_frame

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from bazi_calculator import SOLAR_TERM_NAMES  # noqa: E402
from lunar_python.util.ShouXingUtil import ShouXingUtil  # noqa: E402

TABLE_PATH = os.path.join(ROOT, "knowledge-base", "solar_terms.json")
ANCHOR_PATH = os.path.join(ROOT, "tests", "chart_acceptance", "cases_l1_solar_terms.json")
DATE_ANCHOR_PATH = os.path.join(ROOT, "tests", "chart_acceptance", "cases_l1_solar_term_dates.json")
EPHEMERIS_DIR = os.path.join(ROOT, ".cache", "jpl")
EPHEMERIS_NAME = "de440s.bsp"

TERM_LONGITUDE: dict[str, float] = {
    "春分": 0.0, "清明": 15.0, "谷雨": 30.0, "立夏": 45.0, "小满": 60.0, "芒种": 75.0,
    "夏至": 90.0, "小暑": 105.0, "大暑": 120.0, "立秋": 135.0, "处暑": 150.0, "白露": 165.0,
    "秋分": 180.0, "寒露": 195.0, "霜降": 210.0, "立冬": 225.0, "小雪": 240.0, "大雪": 255.0,
    "冬至": 270.0, "小寒": 285.0, "大寒": 300.0, "立春": 315.0, "雨水": 330.0, "惊蛰": 345.0,
}
EXPECTED_YEARS = range(1899, 2102)
EXPECTED_ITEMS = len(EXPECTED_YEARS) * 24          # 4872
MINUTE_ANCHOR_YEARS = (2024, 2025)                  # 48 条分钟锚点
DATE_ANCHOR_YEARS = tuple(range(1901, 2101))        # 4800 条日期锚点
BISECTION_STEPS = 40
BRACKET_DAYS = 4.0
CIVIL_TOLERANCE_SECONDS = 120.0
ASTRONOMY_TOLERANCE_SECONDS = 2.0
J2000_JD = 2451545.0
IDENTITY_TOLERANCE_SECONDS = 1e-3
DECOMPOSITION_TOLERANCE_SECONDS = 1e-3
CHAIN_TOLERANCE_SECONDS = 1.0
TAI_UTC_EPOCH_SECONDS = 32.184          # TT − TAI 固定偏移
VERIFIER_VERSION = "v4.2"
# r67 §2②：废除“事件年 ≤ 2026 = 测定期”的年份切分（年份不构成时间参考覆盖
# 声明）。覆盖分列改为按逐行 UTC/UT1 来源标签判定：两链均在声明源内 →
# declared_coverage；任一链外推/假设 → out_of_coverage。

# UTC−TAI 官方历史（USNO tai-utc.dat 同源数据；USNO 主机本会话不可达，
# 取 IERS 公告口径镜像 gitlab.orekit.org orekit 13.1-RC2 UTC-TAI.history）。
# 漂移段（1961–1972，“弹性秒”）：TAI−UTC = a + (MJD − MJD0) × b 秒。
UTC_DRIFT_SEGMENTS = (
    # (段起始 UTC 日 MJD, a 秒, MJD0, b 秒/日)
    (37300.0, 1.4228180, 37300.0, 0.001296),    # 1961-01-01
    (37512.0, 1.3728180, 37300.0, 0.001296),    # 1961-08-01
    (37665.0, 1.8458580, 37665.0, 0.0011232),   # 1962-01-01
    (38334.0, 1.9458580, 37665.0, 0.0011232),   # 1963-11-01
    (38395.0, 3.2401300, 38761.0, 0.001296),    # 1964-01-01
    (38486.0, 3.3401300, 38761.0, 0.001296),    # 1964-04-01
    (38639.0, 3.4401300, 38761.0, 0.001296),    # 1964-09-01
    (38761.0, 3.5401300, 38761.0, 0.001296),    # 1965-01-01
    (38820.0, 3.6401300, 38761.0, 0.001296),    # 1965-03-01
    (38942.0, 3.7401300, 38761.0, 0.001296),    # 1965-07-01
    (39004.0, 3.8401300, 38761.0, 0.001296),    # 1965-09-01
    (39126.0, 4.3131700, 39126.0, 0.002592),    # 1966-01-01
    (39887.0, 4.2131700, 39126.0, 0.002592),    # 1968-02-01
)
UTC_DRIFT_START_MJD = UTC_DRIFT_SEGMENTS[0][0]     # 1961-01-01
UTC_LEAP_REGIME_START_MJD = 41317.0                # 1972-01-01（TAI−UTC=10s 整秒体制）
UTC_LEAP_END_MJD = 57754.0                         # 2017-01-01（最后一次闰秒生效日；此后冻结/假设）

UTC_OFFSET_SOURCES = (
    "pre1961_no_utc_regime_civil_is_ut1_gmt",
    "iers_utc_drift_1961_1971_declared",
    "iers_leap_seconds",
    "frozen_tai_utc_no_leap_since_2017",
    "assumed_no_future_leaps",
)
# 需要闭合残差的 UTC 来源（pre1961 无 UTC 体制，民用即 UT1，无声明值可闭合）。
UTC_CLOSURE_REQUIRED_SOURCES = frozenset(UTC_OFFSET_SOURCES) - {
    "pre1961_no_utc_regime_civil_is_ut1_gmt"}
UT1_OFFSET_SOURCES = (
    "skyfield_builtin_delta_t_table",
    "skyfield_builtin_delta_t_extrapolation",
)
UT1_CLOSURE_REQUIRED_SOURCES = frozenset({"skyfield_builtin_delta_t_table"})
# 声明覆盖 = 两链均不依赖外推/假设（判定依据是来源标签，不是事件年份）。
DECLARED_COVERAGE_UTC_SOURCES = frozenset(UTC_OFFSET_SOURCES) - {
    "assumed_no_future_leaps"}
DECLARED_COVERAGE_UT1_SOURCES = frozenset({"skyfield_builtin_delta_t_table"})

NASA_PREDICTION_START_YEAR = 2005  # NASA 分段式的外推段起点（仅对照基线的标签）

# 事件时代 → 允许的 UTC 来源标签（r71 §2 门复核最小修正：来源须与事件
# 所处 UTC 体制一致，防止用错时代标签豁免闭合门）。边界窗 ±0.001 d
# （≈86 s）覆盖 TT−UTC 最大差（≤70 s）造成的体制边界模糊。
_ERA_BOUNDARY_WINDOW_DAYS = 0.001


def _allowed_utc_sources(tt_jd: float | None) -> frozenset[str] | None:
    """按事件 TT 时刻推导允许的 UTC 来源标签；tt_jd 缺失返回 None（无法推导）。"""
    if tt_jd is None:
        return None
    mjd = float(tt_jd) - 2400000.5
    w = _ERA_BOUNDARY_WINDOW_DAYS
    if mjd < UTC_DRIFT_START_MJD - w:
        return frozenset({"pre1961_no_utc_regime_civil_is_ut1_gmt"})
    if mjd < UTC_LEAP_REGIME_START_MJD - w:
        return frozenset({"iers_utc_drift_1961_1971_declared"})
    if mjd < UTC_LEAP_END_MJD - w:
        return frozenset({"iers_leap_seconds"})
    if mjd < UTC_LEAP_END_MJD + w:
        # 2017-01-01 边界窗：闰秒体制与冻结/假设口径都可能合法出现
        return frozenset({"iers_leap_seconds", "frozen_tai_utc_no_leap_since_2017",
                          "assumed_no_future_leaps"})
    return frozenset({"frozen_tai_utc_no_leap_since_2017", "assumed_no_future_leaps"})


def delta_t_nasa_em2004(year: float) -> float:
    """NASA/Espenak-Meeus 2004 分段 ΔT（秒），严格域 1600–2150 且须有限。

    来源：https://eclipse.gsfc.nasa.gov/SEhelp/deltatpoly2004.html
    域外/非有限输入一律 ValueError（拒绝静默外推）。
    """
    if not isinstance(year, (int, float)) or isinstance(year, bool) \
            or not math.isfinite(year) or not (1600 <= year <= 2150):
        raise ValueError(f"year {year!r} 超出 NASA 分段式定义域 [1600, 2150]")
    year = float(year)
    if 1600 <= year < 1700:
        t = year - 1600
        return 120 - 0.9808 * t - 0.01532 * t * t + t ** 3 / 7129
    if 1700 <= year < 1800:
        t = year - 1700
        return (8.83 + 0.1603 * t - 0.0059285 * t * t + 0.00013336 * t ** 3
                - t ** 4 / 1174000)
    if 1800 <= year < 1860:
        t = year - 1800
        return (13.72 - 0.332447 * t + 0.0068612 * t * t + 0.0041116 * t ** 3
                - 0.00037436 * t ** 4 + 0.0000121272 * t ** 5
                - 0.0000001699 * t ** 6 + 0.000000000875 * t ** 7)
    if 1860 <= year < 1900:
        t = year - 1860
        return (7.62 + 0.5737 * t - 0.251754 * t * t + 0.01680668 * t ** 3
                - 0.0004473624 * t ** 4 + t ** 5 / 233174)
    if 1900 <= year < 1920:
        t = year - 1900
        return (-2.79 + 1.494119 * t - 0.0598939 * t * t + 0.0061966 * t ** 3
                - 0.000197 * t ** 4)
    if 1920 <= year < 1941:
        t = year - 1920
        return 21.20 + 0.84493 * t - 0.076100 * t * t + 0.0020936 * t ** 3
    if 1941 <= year < 1961:
        t = year - 1950
        return 29.07 + 0.407 * t - t * t / 233 + t ** 3 / 2547
    if 1961 <= year < 1986:
        t = year - 1975
        return 45.45 + 1.067 * t - t * t / 260 - t ** 3 / 718
    if 1986 <= year < 2005:
        t = year - 2000
        return (63.86 + 0.3345 * t - 0.060374 * t * t + 0.0017275 * t ** 3
                + 0.000651814 * t ** 4 + 0.00002373599 * t ** 5)
    if 2005 <= year < 2050:
        t = year - 2000
        return 62.92 + 0.32217 * t + 0.005589 * t * t
    if 2050 <= year < 2150:
        u = (year - 1820) / 100
        return -20 + 32 * u * u - 0.5628 * (2150 - year)
    u = (year - 1820) / 100
    return -20 + 32 * u * u


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


_TIMESCALE = None


def _timescale():
    """进程级缓存的内置 timescale（闰秒表 + ΔT 表即时间参考来源本身）。"""
    global _TIMESCALE
    if _TIMESCALE is None:
        _TIMESCALE = Loader(EPHEMERIS_DIR, verbose=False).timescale()
    return _TIMESCALE


def _leap_era_jd() -> tuple[float, float]:
    ts = _timescale()
    return float(ts.leap_dates[0]), float(ts.leap_dates[-1])


def _declared_tt_utc_offset(utc_jd: float) -> float:
    """声明值 TT−UTC（秒）＝32.184 + TAI−UTC，按官方历史分段。

      * <1961-01-01：无 UTC 体制 → ValueError（调用方须先走 UT1 分支）；
      * 1961-01-01–1972-01-01：TAI−UTC = a + (MJD−MJD0)×b（IERS 漂移段）；
      * ≥1972-01-01：10s + 闰秒数（leap_dates 首条 1972-07-01，
        故 1972 上半年 = 42.184s；r67 §2① 修正 v4 的 42.410s）。
    """
    mjd = utc_jd - 2400000.5
    if mjd < UTC_DRIFT_START_MJD:
        raise ValueError(f"MJD {mjd} 早于 1961-01-01，无 UTC 体制声明值")
    if mjd >= UTC_LEAP_REGIME_START_MJD:
        ts = _timescale()
        n_leaps = int((ts.leap_dates <= utc_jd).sum())
        return TAI_UTC_EPOCH_SECONDS + 10.0 + n_leaps
    declared = None
    for seg_start, base, mjd0, rate in UTC_DRIFT_SEGMENTS:
        if mjd >= seg_start:
            declared = base + (mjd - mjd0) * rate
    return TAI_UTC_EPOCH_SECONDS + declared


def utc_offset_seconds(tt_jd: float, instant) -> tuple[float, str, float | None]:
    """真实 UTC 链：TT − UTC 偏移（秒）、来源标签、对声明源的闭合残差。

    口径（裁定 2026-10-27 §4 行1/行2 + r67 §2①②）：
      * 1961 前：UTC 体制未建立，民用钟面即 GMT/UT1 → UT1 偏移 + 明示标签；
      * 1961–1972-01-01：UTC“弹性秒”漂移段，声明值按 IERS 分段式闭合核对；
      * 1972-01-01–上次闰秒：TT−UTC = 32.184 + (10 + 闰秒数)，闭合核对；
      * 上次闰秒之后：TT−UTC 冻结于 69.184；2017–2026 为事实（无新增闰秒），
        2027 起为“无新增闰秒”假设 → 来源标签区分事实与假设。
    """
    _first_leap, last_leap = _leap_era_jd()
    drift_start_jd = UTC_DRIFT_START_MJD + 2400000.5
    if tt_jd < drift_start_jd:
        return ((tt_jd - float(instant.ut1)) * 86400.0,
                "pre1961_no_utc_regime_civil_is_ut1_gmt", None)
    utc_dt = instant.utc_datetime()
    utc_jd = calendar_jd(utc_dt.replace(tzinfo=None))
    offset = (tt_jd - utc_jd) * 86400.0
    closure = offset - _declared_tt_utc_offset(utc_jd)
    if utc_jd < UTC_LEAP_REGIME_START_MJD + 2400000.5:
        # 民用钟面用官方 IERS 漂移段声明值。skyfield 1972 前回溯 UTC 为闰秒
        # 外推（ΔAT 恒 10 → TT−UTC 恒 42.184），不实现弹性秒漂移段，与官方
        # UTC 差可达 ≈6.2s（已知实现限制）；该差逐行存入 closure 供审计，
        # 漂移段行 UT1 亦在 ΔT 表外 → 归 out_of_coverage。
        declared = _declared_tt_utc_offset(utc_jd)
        return declared, "iers_utc_drift_1961_1971_declared", offset - declared
    if tt_jd <= last_leap:
        return offset, "iers_leap_seconds", closure
    if utc_dt.year <= 2026:
        return offset, "frozen_tai_utc_no_leap_since_2017", closure
    return offset, "assumed_no_future_leaps", closure


def ut1_offset_seconds(tt_jd: float, instant) -> tuple[float, str, float | None]:
    """UT1 链：TT − UT1 偏移（秒）、来源标签、对 ΔT 表插值的闭合残差。"""
    import numpy as np

    offset = (tt_jd - float(instant.ut1)) * 86400.0
    table_jd, table_dt = _timescale().delta_t_table
    if float(table_jd[0]) <= tt_jd <= float(table_jd[-1]):
        closure = offset - float(np.interp(tt_jd, table_jd, table_dt))
        return offset, "skyfield_builtin_delta_t_table", closure
    return offset, "skyfield_builtin_delta_t_extrapolation", None


def resolve_tolerance_seconds(raw: str, experimental: bool) -> tuple[float, bool]:
    """容差解析：正式验收只允许有限 120 秒；NaN/inf/其它值一律拒绝。

    非正式实验须显式 experimental=True，返回 formal=False，结果不得用于验收
    （裁定 2026-10-27 §4 行3：NaN/任意浮点曾被静默当成“跳过超差”）。
    """
    try:
        tolerance_s = float(raw) * 60.0
    except (TypeError, ValueError):
        raise ValueError(f"容差取值不可解析：{raw!r}") from None
    if not math.isfinite(tolerance_s):
        raise ValueError(f"容差必须有限，拒绝 NaN/inf：{raw!r}")
    formal = abs(tolerance_s - CIVIL_TOLERANCE_SECONDS) <= 1e-9
    if not formal and not experimental:
        raise ValueError(
            f"正式验收容差固定 ±{CIVIL_TOLERANCE_SECONDS:.0f}s（2 分钟），"
            f"收到 {tolerance_s}s；非正式实验须显式 --experimental-tolerance")
    return tolerance_s, formal



# ---------- 生产时基（裁定 §2.2 契约） ----------

def calendar_jd(civil: dt.datetime) -> float:
    """民用 UTC+8 钟面（naive）→ JD（按该钟面直接当 UTC 解释）。"""
    return 2440587.5 + civil.replace(tzinfo=dt.timezone.utc).timestamp() / 86400.0


def jd_calendar(jd: float) -> dt.datetime:
    """JD → 民用 UTC+8 naive 钟面。

    纯算术实现（epoch 偏移 + timedelta）：Windows 的 datetime.fromtimestamp
    对 1970 前的负 Unix 时间戳抛 OSError[Errno 22]，不能用。
    """
    return (dt.datetime(1970, 1, 1)
            + dt.timedelta(days=jd - 2440587.5)).replace(tzinfo=None)


def _production_delta_t_days(tt_jd: float) -> float:
    """实际生产链的 ΔT：lunar_python ShouXingUtil.dtT（天），按事件时刻求值。"""
    return float(ShouXingUtil.dtT(tt_jd - J2000_JD))


def civil_to_tt_jd(civil: dt.datetime) -> float:
    """民用钟面 → 生产链 TT（定点迭代：t = ut + dtT(t−J2000)）。"""
    ut = calendar_jd(civil) - 8 / 24
    t = ut
    for _ in range(3):
        t = ut + _production_delta_t_days(t)
    return t


def production_civil_from_tt(tt_jd: float) -> dt.datetime:
    """生产链正向：TT → TT−dtT → +8h → 民用 naive 钟面（含秒）。"""
    return jd_calendar(tt_jd - _production_delta_t_days(tt_jd) + 8 / 24)


def table_tt_interval(minute: dt.datetime) -> tuple[float, float, float]:
    """表分钟 M → 生产链 TT 区间 (nominal, lower, upper)。

    fromJulianDay 先把秒四舍五入再进位、生成器只取时分，故 M 对应民用秒
    区间 [M−0.5s, M+59.5s)；端点各自按事件时刻经生产链逆变换为 TT。
    """
    if minute.second or minute.microsecond:
        raise ValueError("table_tt_interval 仅接受分钟分辨率钟面")
    nominal = civil_to_tt_jd(minute)
    lower = civil_to_tt_jd(minute - dt.timedelta(seconds=0.5))
    upper = civil_to_tt_jd(minute + dt.timedelta(seconds=59.5))
    return nominal, lower, upper


def interval_distance_seconds(tt_jd: float, lower: float, upper: float) -> float:
    """事件 TT 到量化区间的带符号距离（秒）：区间内为 0。"""
    if lower <= tt_jd <= upper:
        return 0.0
    return (tt_jd - upper) * 86400.0 if tt_jd > upper else (tt_jd - lower) * 86400.0


# ---------- 独立天文求根 ----------

class SolarLongitude:
    def __init__(self) -> None:
        loader = Loader(EPHEMERIS_DIR, verbose=False)
        self.ts = _timescale()
        self.eph = loader(EPHEMERIS_NAME)
        self.earth = self.eph["earth"]
        self.sun = self.eph["sun"]

    def degrees(self, t) -> float:
        apparent = self.earth.at(t).observe(self.sun).apparent()
        _lat, lon, _dist = apparent.frame_latlon(ecliptic_frame)
        return lon.degrees

    def event(self, year: int, name: str, m: int, d: int):
        """反解节气事件；返回 (skyfield Time)。物理事件与时基标注无关。"""
        target = TERM_LONGITUDE[name]
        base = dt.datetime(year, m, d, 12, tzinfo=dt.timezone.utc)

        def delta_minutes(offset: float) -> float:
            t = self.ts.from_datetime(base + dt.timedelta(minutes=offset))
            return (self.degrees(t) - target + 180.0) % 360.0 - 180.0

        lo, hi = -BRACKET_DAYS * 1440.0, BRACKET_DAYS * 1440.0
        if delta_minutes(lo) > 0 or delta_minutes(hi) < 0:
            lo, hi = -40 * 1440.0, 40 * 1440.0
            if delta_minutes(lo) > 0 or delta_minutes(hi) < 0:
                raise RuntimeError(f"{year}|{name}: 无法在 ±40 天内包围黄经 {target}")
        for _ in range(BISECTION_STEPS):
            mid = (lo + hi) / 2.0
            if delta_minutes(mid) < 0:
                lo = mid
            else:
                hi = mid
        return self.ts.from_datetime(base + dt.timedelta(minutes=(lo + hi) / 2.0))


# ---------- 覆盖检查（裁定 §4：缺失即失败，不静默跳过） ----------

def table_coverage_errors(table: dict) -> list[str]:
    """精确键集合：必须恰为 1899–2101 × 24 节气，多/少/重复键均报错。"""
    expected = {f"{y}|{n}" for y in EXPECTED_YEARS for n in TERM_LONGITUDE}
    keys = set(table)
    missing = sorted(expected - keys)
    extra = sorted(keys - expected)
    errors = []
    if missing:
        errors.append(f"table missing {len(missing)} keys, e.g. {missing[:5]}")
    if extra:
        errors.append(f"table extra {len(extra)} keys, e.g. {extra[:5]}")
    if len(keys) != len(table):
        errors.append("table contains duplicate keys (json dict collapsed)")
    return errors


def _minute_anchor_errors(anchors) -> list[str]:
    if anchors is None:
        return ["minute anchor file missing"]
    rows = anchors.get("anchors") or []
    if not rows:
        return ["minute anchors empty"]
    seen: set[tuple[int, str]] = set()
    errors = []
    for a in rows:
        key = (int(a["year"]), str(a["term"]))
        if key in seen:
            errors.append(f"duplicate minute anchor {key[0]}|{key[1]}")
        seen.add(key)
    for y in MINUTE_ANCHOR_YEARS:
        for term in TERM_LONGITUDE:
            if (y, term) not in seen:
                errors.append(f"missing minute anchor {y}|{term}")
    return errors


def date_anchor_errors(dates) -> list[str]:
    """日期锚点完整性：缺文件/缺年份/缺节气一律报错（不得静默跳过）。"""
    if dates is None:
        return ["date anchor file missing"]
    years = dates.get("years") or {}
    errors = []
    for y in DATE_ANCHOR_YEARS:
        terms = years.get(str(y))
        if not terms:
            errors.append(f"missing date anchor year {y}")
            continue
        for term in TERM_LONGITUDE:
            if term not in terms:
                errors.append(f"missing date anchor {y}|{term}")
    return errors


def anchor_coverage_errors(anchors, dates) -> list[str]:
    """锚点/日期锚点覆盖负例：None、空表、重复、缺年份/缺节气。"""
    return _minute_anchor_errors(anchors) + date_anchor_errors(dates)


# ---------- 锚点比较与官方冲突（真实 datetime 秒差，§4 行3） ----------

def _moment_datetime(year: int, moment) -> dt.datetime:
    m, d, h, mi = moment
    return dt.datetime(year, m, d, h, mi)


def compare_anchors(table, rows, anchors, dates, tolerance_seconds: float) -> dict:
    """分钟锚点用真实 datetime 差（秒）；官方日期不一致全部 PENDING_SOURCE_REVIEW。

    rows: key → {'independent_utc8': 'YYYY-MM-DDTHH:MM:SS+08:00'}
    anchors/dates 允许 None（缺文件）——相应检查为空但冲突检查仍执行，缺失
    由 anchor_coverage_errors 单独判 FAIL。
    """
    minute_failures: list[str] = []
    conflicts: list[str] = []
    unresolved: list[str] = []
    if anchors is not None:
        for a in anchors.get("anchors") or []:
            key = f"{a['year']}|{a['term']}"
            if key not in table or key not in rows:
                minute_failures.append(f"{key}: missing in table/rows")
                continue
            m, d, h, mi, _v = table[key]
            anchor_dt = _moment_datetime(int(a["year"]), a["moment"])
            table_dt = _moment_datetime(int(a["year"]), (m, d, h, mi))
            ind_dt = dt.datetime.fromisoformat(rows[key]["independent_utc8"])
            if ind_dt.tzinfo is not None:
                ind_dt = ind_dt.astimezone(
                    dt.timezone(dt.timedelta(hours=8))).replace(tzinfo=None)
            dev_tbl = abs((table_dt - anchor_dt).total_seconds())
            dev_ind = abs((ind_dt - anchor_dt).total_seconds())
            if dev_tbl > tolerance_seconds or dev_ind > tolerance_seconds:
                minute_failures.append(
                    f"{key}: table_dev={dev_tbl:.0f}s ind_dev={dev_ind:.0f}s")
    if dates is not None:
        for year_s, terms in (dates.get("years") or {}).items():
            for name, (am, ad) in terms.items():
                key = f"{year_s}|{name}"
                entry = table.get(key)
                if entry is None:
                    continue
                m, d, h, mi, _v = entry
                if (m, d) == (am, ad):
                    continue
                unresolved.append(key)
                conflicts.append({
                    "key": key,
                    "hko_date": f"{am:02d}-{ad:02d}",
                    "table": f"{m:02d}-{d:02d} {h:02d}:{mi:02d}",
                    "independent": rows[key]["independent_utc8"],
                    "status": "PENDING_SOURCE_REVIEW",
                })
    return {"minute_failures": minute_failures, "unresolved": unresolved,
            "conflicts": conflicts}


# ---------- 逐时刻比较 ----------

def compare_moment(key: str, table_civil: dt.datetime, instant) -> dict:
    """单事件行（v4，裁定 2026-10-27 §4 行1/行2/行4）。

    保存逐行完整精度 TT、真实 UTC+8、UT1+8（诊断）、生产模型钟面（诊断），
    以及三条链的分列度量与来源标签：
      * deviation_seconds      = 真实 UTC+8 − 表分钟（正式民用转换差）
      * model_deviation_seconds= 生产模型钟面 − 表分钟（旧指标，仅诊断）
      * tt_deviation_seconds   = 事件 TT 到量化区间的带符号距离（秒，兼容性门）
      * 分解恒等式 dev_civil = 量化位置 + 带符号区间距离 + (dtT_生产 − TT−UTC)
    table_civil: 表内 UTC+8 naive 分钟钟面；instant: skyfield Time（TT）。
    """
    nominal, lower, upper = table_tt_interval(table_civil)
    tt_jd = float(instant.tt)
    utc_offset, utc_source, utc_closure = utc_offset_seconds(tt_jd, instant)
    ut1_offset, ut1_source, ut1_closure = ut1_offset_seconds(tt_jd, instant)
    utc_closure_required = utc_source in UTC_CLOSURE_REQUIRED_SOURCES
    ut1_closure_required = ut1_source in UT1_CLOSURE_REQUIRED_SOURCES
    in_coverage = (utc_source in DECLARED_COVERAGE_UTC_SOURCES
                   and ut1_source in DECLARED_COVERAGE_UT1_SOURCES)
    civil_utc = jd_calendar(tt_jd - utc_offset / 86400.0 + 8 / 24)
    civil_ut1 = jd_calendar(tt_jd - ut1_offset / 86400.0 + 8 / 24)
    civil_model = production_civil_from_tt(tt_jd)
    deviation = (civil_utc - table_civil).total_seconds()
    model_deviation = (civil_model - table_civil).total_seconds()
    # 量化区间位置（生产链 decode 与区间端点逆变换比较；v3 曾把该列误作残差）
    position = (tt_jd - lower) * 86400.0 - 0.5
    quantized = min(max(position, -0.5), 59.5)
    signed_distance = position - quantized
    dt_them = _production_delta_t_days(tt_jd) * 86400.0
    basis_difference = dt_them - utc_offset
    round_trip = civil_to_tt_jd(civil_model)  # 全精度往返，不截断微秒
    year = int(key.split("|")[0])
    return {
        "key": key,
        "table": table_civil.strftime("%m-%d %H:%M"),
        "tt_jd": tt_jd,
        "independent": civil_utc.strftime("%m-%d %H:%M:%S"),
        "independent_utc8": civil_utc.isoformat(),
        "utc8_real": civil_utc.isoformat(),
        "utc8_ut1": civil_ut1.isoformat(),
        "utc8_model": civil_model.isoformat(),
        "deviation_seconds": deviation,
        "model_deviation_seconds": model_deviation,
        "ut1_deviation_seconds": (civil_ut1 - table_civil).total_seconds(),
        "tt_deviation_seconds": interval_distance_seconds(tt_jd, lower, upper),
        "quantized_position_seconds": quantized,
        "signed_interval_distance_seconds": signed_distance,
        "time_basis_difference_seconds": basis_difference,
        "utc_offset_seconds": utc_offset,
        "utc_offset_source": utc_source,
        "ut1_offset_seconds": ut1_offset,
        "ut1_offset_source": ut1_source,
        "utc_chain_closure_error_seconds": utc_closure,
        "ut1_chain_closure_error_seconds": ut1_closure,
        "utc_chain_closure_required": utc_closure_required,
        "ut1_chain_closure_required": ut1_closure_required,
        "in_time_reference_coverage": in_coverage,
        "conversion_identity_error_seconds": (round_trip - tt_jd) * 86400.0,
        "decomposition_residual_seconds": deviation - (
            quantized + signed_distance + basis_difference),
        "dt_them_seconds": dt_them,
        "dt_sky_seconds": ut1_offset,
        "dt_nasa_seconds": delta_t_nasa_em2004(year),
        "dt_source": _dt_source_label(year),
    }


def _dt_source_label(year: int) -> str:
    """实际转换所用 ΔT 模型标签：生产链逐事件 dtT；NASA 式仅对照基线。"""
    return "production_dtT(event)" if year < NASA_PREDICTION_START_YEAR \
        else "production_dtT(event);NASA_EM2004_extrapolated_reference"


# ---------- 结论汇总与门禁（裁定 2026-10-27 §4 行1–行3） ----------

_ROW_MEASURES = ("deviation_seconds", "model_deviation_seconds",
                 "tt_deviation_seconds", "conversion_identity_error_seconds",
                 "decomposition_residual_seconds")
_CHAIN_MEASURES = ("utc_chain_closure_error_seconds", "ut1_chain_closure_error_seconds")


def _row_year(row: dict) -> int:
    return int(str(row["key"]).split("|")[0])


def _abs_values(rows: list[dict], field: str) -> list[float]:
    vals = []
    for r in rows:
        value = r.get(field)
        if value is None:
            continue
        vals.append(abs(float(value)))
    return vals


def _max_or_nan(values: list[float]) -> float:
    return max(values) if values else float("nan")


def _finite_at_most(value, limit: float) -> bool:
    return value is not None and math.isfinite(value) and value <= limit


def build_conclusions(rows: list[dict], expected_count: int, table_errors: list[str],
                      anchor_errors: list[str], anchor_failures: list[str],
                      conflicts: list[dict], tolerance_seconds: float,
                      anchor_count: int | None = None,
                      anchor_expected: int | None = None) -> dict:
    missing = [r["key"] for r in rows if any(k not in r for k in _ROW_MEASURES)]
    nonfinite = []
    for r in rows:
        if r["key"] in missing:
            continue
        measured = [float(r[k]) for k in _ROW_MEASURES]
        measured += [float(r[k]) for k in _CHAIN_MEASURES if r.get(k) is not None]
        if any(not math.isfinite(v) for v in measured):
            nonfinite.append(r["key"])
    # r67 §2②③：覆盖按来源标签判定；“闭合应为存在却为 None”的行逐行列出，
    # 不再让 null 静默跳过统计（他行零值掩盖缺口）。
    # r71 §2 门复核最小修正：聚合端不再信任行自报的 required/coverage 布尔
    # 字段——义务、覆盖分组与来源时代全部由来源标签/事件时刻推导，自报字段
    # 仅作一致性核对；缺失/非布尔/与推导冲突/来源与时代不符的行进入
    # row_contract_violations，门禁直接 FAIL。
    contract_violations: list[dict] = []
    for r in rows:
        key = r.get("key")
        probs: list[str] = []
        us = r.get("utc_offset_source")
        u1s = r.get("ut1_offset_source")
        derived_utc_req = (us in UTC_CLOSURE_REQUIRED_SOURCES
                           if us is not None else None)
        derived_ut1_req = (u1s in UT1_CLOSURE_REQUIRED_SOURCES
                           if u1s is not None else None)
        derived_cov = ((us in DECLARED_COVERAGE_UTC_SOURCES
                        and u1s in DECLARED_COVERAGE_UT1_SOURCES)
                       if us is not None and u1s is not None else None)
        for field, derived in (("utc_chain_closure_required", derived_utc_req),
                               ("ut1_chain_closure_required", derived_ut1_req),
                               ("in_time_reference_coverage", derived_cov)):
            v = r.get(field)
            if derived is None:
                probs.append(f"{field}:来源缺失无法推导")
            elif field not in r:
                probs.append(f"{field}:缺失(来源推导应为{derived})")
            elif not isinstance(v, bool):
                probs.append(f"{field}:非布尔({v!r})")
            elif v != derived:
                probs.append(f"{field}={v} 与来源推导 {derived} 冲突")
        if derived_utc_req and r.get("utc_chain_closure_error_seconds") is None:
            probs.append("utc_chain_closure_error_seconds 缺失(来源要求闭合)")
        if derived_ut1_req and r.get("ut1_chain_closure_error_seconds") is None:
            probs.append("ut1_chain_closure_error_seconds 缺失(来源要求闭合)")
        allowed = _allowed_utc_sources(r.get("tt_jd"))
        if allowed is not None and us not in allowed:
            probs.append(f"utc_offset_source={us} 与事件时代不符"
                         f"(允许 {sorted(allowed)})")
        if probs:
            contract_violations.append({"key": key, "problems": probs})
    # 缺闭合清单按推导义务生成（不再依赖自报 required）。
    missing_utc_closure = [r["key"] for r in rows
                           if r.get("utc_offset_source") in UTC_CLOSURE_REQUIRED_SOURCES
                           and r.get("utc_chain_closure_error_seconds") is None]
    missing_ut1_closure = [r["key"] for r in rows
                           if r.get("ut1_offset_source") in UT1_CLOSURE_REQUIRED_SOURCES
                           and r.get("ut1_chain_closure_error_seconds") is None]
    # 覆盖分组同样由来源标签推导（自报 in_time_reference_coverage 仅核对）。
    coverage_rows = [r for r in rows
                     if r.get("utc_offset_source") in DECLARED_COVERAGE_UTC_SOURCES
                     and r.get("ut1_offset_source") in DECLARED_COVERAGE_UT1_SOURCES]
    out_of_coverage_rows = [r for r in rows if r not in coverage_rows]
    civil_all = _abs_values(rows, "deviation_seconds")
    civil_coverage = _abs_values(coverage_rows, "deviation_seconds")
    civil_out_of_coverage = _abs_values(out_of_coverage_rows, "deviation_seconds")
    utc_sources = sorted({r["utc_offset_source"] for r in rows
                          if r.get("utc_offset_source") is not None})
    ut1_sources = sorted({r["ut1_offset_source"] for r in rows
                          if r.get("ut1_offset_source") is not None})
    sources_valid = all(r.get("utc_offset_source") in UTC_OFFSET_SOURCES for r in rows) \
        and all(r.get("ut1_offset_source") in UT1_OFFSET_SOURCES for r in rows)
    prediction_ok = all(
        r.get("dt_source") == _dt_source_label(_row_year(r)) for r in rows)
    # UTC 链闭合门只对“实现声明支持该时制”的来源成立（闰秒/冻结/假设）；
    # 漂移段行 closure=skyfield 回溯 UTC − 官方声明值，属已知实现限制，
    # 逐行存证并单列统计（r67 §2①②：官方值必须闭合，但 skyfield 不实现
    # 漂移段——差异如实报告而非掩盖）。
    utc_gate_rows = [r for r in rows
                     if r.get("utc_offset_source") in UTC_CLOSURE_REQUIRED_SOURCES
                     and r.get("utc_offset_source")
                     != "iers_utc_drift_1961_1971_declared"]
    utc_drift_rows = [r for r in rows
                      if r.get("utc_offset_source")
                      == "iers_utc_drift_1961_1971_declared"]
    return {
        "count": len(rows),
        "expected_count": expected_count,
        "row_keys": [r["key"] for r in rows],
        "nonfinite_measures": nonfinite,
        "missing_measures": missing,
        "table_errors": list(table_errors),
        "anchor_errors": list(anchor_errors),
        "anchor_failures": list(anchor_failures),
        "conflicts": list(conflicts),
        "anchor_count": anchor_count,
        "anchor_expected": anchor_expected,
        "tolerance_seconds": tolerance_seconds,
        "astronomy_tolerance_seconds": ASTRONOMY_TOLERANCE_SECONDS,
        "civil_out_of_tolerance": sum(1 for v in civil_all
                                      if v > tolerance_seconds),
        "max_abs_dev_civil_seconds": _max_or_nan(civil_all),
        "declared_coverage_rows": len(coverage_rows),
        "out_of_coverage_rows": len(out_of_coverage_rows),
        "rows_missing_utc_chain_closure": missing_utc_closure,
        "rows_missing_ut1_chain_closure": missing_ut1_closure,
        "row_contract_violations": contract_violations,
        "declared_coverage_civil_out_of_tolerance": sum(
            1 for v in civil_coverage if v > tolerance_seconds),
        "declared_coverage_max_abs_dev_civil_seconds": _max_or_nan(civil_coverage),
        "out_of_coverage_max_abs_dev_civil_seconds": _max_or_nan(civil_out_of_coverage),
        "max_abs_dev_tt_seconds": _max_or_nan(_abs_values(rows, "tt_deviation_seconds")),
        "max_abs_identity_error_seconds": _max_or_nan(
            _abs_values(rows, "conversion_identity_error_seconds")),
        "max_abs_decomposition_residual_seconds": _max_or_nan(
            _abs_values(rows, "decomposition_residual_seconds")),
        "max_abs_utc_chain_closure_seconds": _max_or_nan(
            _abs_values(utc_gate_rows, "utc_chain_closure_error_seconds")),
        "utc_drift_regime_rows": len(utc_drift_rows),
        "max_abs_utc_drift_regime_closure_seconds": _max_or_nan(
            _abs_values(utc_drift_rows, "utc_chain_closure_error_seconds")),
        "max_abs_ut1_chain_closure_seconds": _max_or_nan(
            _abs_values(rows, "ut1_chain_closure_error_seconds")),
        "utc_offset_sources": utc_sources,
        "ut1_offset_sources": ut1_sources,
        "offset_sources_valid": sources_valid,
        "prediction_labels_valid": prediction_ok,
        "civil_metric_policy": {
            "primary": "真实 UTC+8（IERS 漂移段/闰秒表/冻结事实；1961 前民用即 UT1）",
            "diagnostic": "UT1+8 与生产模型钟面仅作对照，不参与正式民用门",
            "gate_seconds": tolerance_seconds,
            "coverage_policy": "declared_coverage = UTC 与 UT1 两链均落在声明来源内"
                               "（来源标签判定，非事件年份）；out_of_coverage 单列",
        },
        "prediction_assumptions": {
            "status": "CONDITIONAL",
            "note": "未来民用钟面真值未获证明；远期时刻为固定约定下的预测。"
                    "实际转换 ΔT=生产链逐事件 dtT；NASA 分段式仅对照基线。"
                    "真实 UTC 依赖闰秒政策：2017 后冻结口径与 UT1 跟踪口径分列。",
        },
    }


def acceptance_passes(conclusions: dict) -> bool:
    """PASS 判据 = evaluate_gates 的 ok（r67 §2④：两套语义统一为单一实现）。"""
    return bool(evaluate_gates(conclusions)["ok"])


def evaluate_gates(conclusions: dict) -> dict:
    """门禁分解（r67 §2④：ok 与各门同一套语义、单一实现，防两套判据漂移）。

    ok = 全部布尔门合取 且 官方冲突待核数 = 0；信息性键（out_of_coverage_*、
    official_conflicts_pending 计数）不参与合取。
    """
    anchor_ok = True
    if conclusions.get("anchor_expected") is not None:
        ac, ae = conclusions.get("anchor_count"), conclusions["anchor_expected"]
        anchor_ok = ac is not None and ac == ae and ac > 0
    tolerance = conclusions.get("tolerance_seconds")
    tol = tolerance if tolerance is not None else float("nan")
    coverage_pass = (conclusions.get("declared_coverage_civil_out_of_tolerance") == 0
                     and _finite_at_most(
                         conclusions.get("declared_coverage_max_abs_dev_civil_seconds"),
                         tol))
    precision_all = conclusions.get("civil_out_of_tolerance") == 0
    decomposition_ok = _finite_at_most(
        conclusions.get("max_abs_decomposition_residual_seconds"),
        DECOMPOSITION_TOLERANCE_SECONDS)
    identity_ok = _finite_at_most(
        conclusions.get("max_abs_identity_error_seconds"),
        IDENTITY_TOLERANCE_SECONDS)
    utc_chain_ok = _finite_at_most(
        conclusions.get("max_abs_utc_chain_closure_seconds"), CHAIN_TOLERANCE_SECONDS)
    ut1_chain_ok = _finite_at_most(
        conclusions.get("max_abs_ut1_chain_closure_seconds"), CHAIN_TOLERANCE_SECONDS)
    no_nonfinite = bool(conclusions.get("nonfinite_measures") is not None) \
        and not conclusions.get("nonfinite_measures")
    astronomy_ok = no_nonfinite \
        and _finite_at_most(conclusions.get("max_abs_dev_tt_seconds"),
                            conclusions["astronomy_tolerance_seconds"])
    arithmetic_ok = no_nonfinite \
        and not conclusions.get("missing_measures") \
        and conclusions["count"] == conclusions["expected_count"] \
        and len(set(conclusions["row_keys"])) == conclusions["expected_count"] \
        and math.isfinite(tol)
    gates = {
        "anchors_pass": anchor_ok and not conclusions["anchor_errors"]
        and not conclusions["anchor_failures"],
        "table_pass": not conclusions["table_errors"],
        "arithmetic_pass": arithmetic_ok,
        "astronomy_pass": astronomy_ok,
        "precision_civil_pass": precision_all,
        "declared_coverage_pass": coverage_pass,
        "declared_coverage_rows": conclusions.get("declared_coverage_rows"),
        "out_of_coverage_rows": conclusions.get("out_of_coverage_rows"),
        "out_of_coverage_conditional": bool(conclusions.get("out_of_coverage_rows")),
        "out_of_coverage_max_abs_dev_civil_seconds": conclusions.get(
            "out_of_coverage_max_abs_dev_civil_seconds"),
        "decomposition_pass": decomposition_ok,
        "identity_pass": identity_ok,
        "utc_chain_pass": utc_chain_ok,
        "ut1_chain_pass": ut1_chain_ok,
        "utc_chain_closure_present": not conclusions.get(
            "rows_missing_utc_chain_closure"),
        "ut1_chain_closure_present": not conclusions.get(
            "rows_missing_ut1_chain_closure"),
        "row_contract_pass": not conclusions.get("row_contract_violations"),
        "utc_drift_regime_rows": conclusions.get("utc_drift_regime_rows"),
        "max_abs_utc_drift_regime_closure_seconds": conclusions.get(
            "max_abs_utc_drift_regime_closure_seconds"),
        "offset_sources_pass": bool(conclusions.get("offset_sources_valid")),
        "prediction_labels_valid": bool(conclusions.get("prediction_labels_valid")),
        "official_conflicts_pending": len(conclusions["conflicts"]),
    }
    informational = {"out_of_coverage_conditional", "declared_coverage_rows",
                     "out_of_coverage_rows",
                     "out_of_coverage_max_abs_dev_civil_seconds",
                     "official_conflicts_pending",
                     "utc_drift_regime_rows",
                     "max_abs_utc_drift_regime_closure_seconds"}
    ok = all(bool(v) for k, v in gates.items() if k not in informational) \
        and gates["official_conflicts_pending"] == 0
    gates["ok"] = bool(ok)
    return gates


# ---------- 主流程 ----------

def _relative(path: str | None) -> str | None:
    if not path:
        return None
    return os.path.relpath(path, ROOT).replace(os.sep, "/")


def _file_sha256(path: str | None) -> str | None:
    return _sha256(path) if path and os.path.exists(path) else None


def _package_version(name: str) -> str | None:
    try:
        return importlib_metadata.version(name)
    except importlib_metadata.PackageNotFoundError:
        return None


def _module_digest(obj) -> dict:
    """模块或类（如 ShouXingUtil）的源文件摘要；类取定义模块的 __file__。"""
    path = getattr(obj, "__file__", None)
    if path is None:
        module = sys.modules.get(getattr(obj, "__module__", ""))
        path = getattr(module, "__file__", None)
    return {"path": _relative(path), "sha256": _file_sha256(path)}


def build_evidence_chain() -> dict:
    """固定证据链：验收器/生产库/时间参考/星历/依赖版本+摘要（裁定 §4 行4）。

    这些是“同一份证据可被重新解释”的必要条件；换版本须重跑并重新留证，
    不得用旧报告的数替代新运行。
    """
    import numpy
    import skyfield

    import bazi_calculator
    from lunar_python.util import ShouXingUtil as shouxing_module

    ts = _timescale()
    table_jd, _table_dt = ts.delta_t_table
    return {
        "verifier": {
            "version": VERIFIER_VERSION,
            "path": _relative(os.path.abspath(__file__)),
            "sha256": _file_sha256(os.path.abspath(__file__)),
        },
        "production_library": {
            "bazi_calculator": _module_digest(bazi_calculator),
            "lunar_python_shouxing": _module_digest(shouxing_module),
            "lunar_python_version": _package_version("lunar-python"),
        },
        "time_reference": {
            "source": "skyfield 内置 timescale（IERS 闰秒表 + ΔT 表）",
            "skyfield_version": skyfield.__version__,
            "leap_seconds_entries": int(len(ts.leap_dates)),
            "first_leap_date_jd": float(ts.leap_dates[0]),
            "last_leap_date_jd": float(ts.leap_dates[-1]),
            "first_leap_date_utc": ts.tt_jd(float(ts.leap_dates[0])).utc_iso(),
            "delta_t_table_entries": int(len(table_jd)),
            "delta_t_table_span_jd": [float(table_jd[0]), float(table_jd[-1])],
            "delta_t_table_span_utc": [ts.tt_jd(float(table_jd[0])).utc_iso(),
                                       ts.tt_jd(float(table_jd[-1])).utc_iso()],
            "utc_tai_history": {
                "source": "IERS UTC-TAI.history（USNO tai-utc.dat 同源官方分段；"
                          "USNO 主机本会话不可达，取 IERS 公告口径镜像）",
                "url": "https://gitlab.orekit.org/orekit/orekit/-/raw/13.1-RC2/"
                       "src/test/resources/regular-data/UTC-TAI.history",
                "drift_segments": len(UTC_DRIFT_SEGMENTS),
                "drift_start_utc": "1961-01-01",
                "leap_regime_start_utc": "1972-01-01（TAI−UTC=10s 整秒体制）",
                "note": "1961–1972 漂移段 TAI−UTC = a+(MJD−MJD0)×b 逐行闭合核对；"
                        "1972-01-01 起整秒闰秒体制（1972 上半年闰秒数=0）。",
            },
            "note": "闰秒表与 ΔT 表随 skyfield 版本固定；换版须重跑并重新留证。",
        },
        "ephemeris": {
            "file": EPHEMERIS_NAME,
            "sha256": _sha256(os.path.join(EPHEMERIS_DIR, EPHEMERIS_NAME)),
        },
        "dependencies": {
            "skyfield": skyfield.__version__,
            "jplephem": _package_version("jplephem"),
            "numpy": numpy.__version__,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", default=None, help="写出 JSON 报告路径（排他创建，不覆写）")
    parser.add_argument("--tolerance-minutes", default="2.0",
                        help="民用容差（分钟）；正式验收只接受 120 秒，见裁定 §4 行3")
    parser.add_argument("--experimental-tolerance", action="store_true",
                        help="显式声明非正式实验容差；结果不得用于验收")
    parser.add_argument("--rows-out", default=None,
                        help="附加导出全部逐行明细（分析用，不影响验收报告）")
    args = parser.parse_args()
    try:
        tol_s, tol_formal = resolve_tolerance_seconds(
            args.tolerance_minutes, args.experimental_tolerance)
    except ValueError as exc:
        print(f"CONFIG ERROR: {exc}")
        return 2
    if not tol_formal:
        print(f"WARN: 非正式实验容差 {tol_s}s（--experimental-tolerance 已声明）；"
              "本次结果不得用于正式验收")

    with open(TABLE_PATH, encoding="utf-8") as f:
        table = json.load(f)
    table_errors = table_coverage_errors(table)
    for e in table_errors:
        print(f"TABLE ERROR: {e}")
    years = sorted({int(k.split("|")[0]) for k in table})
    if set(TERM_LONGITUDE) != set(SOLAR_TERM_NAMES):
        raise SystemExit("节气名集合与 bazi_calculator.SOLAR_TERM_NAMES 不一致")

    # 锚点/日期锚点：缺失是 FAIL，不静默跳过（裁定 §4 行2）
    anchors = None
    if os.path.exists(ANCHOR_PATH):
        with open(ANCHOR_PATH, encoding="utf-8") as f:
            anchors = json.load(f)
    dates = None
    if os.path.exists(DATE_ANCHOR_PATH):
        with open(DATE_ANCHOR_PATH, encoding="utf-8") as f:
            dates = json.load(f)
    anchor_errors = anchor_coverage_errors(anchors, dates)
    for e in anchor_errors:
        print(f"ANCHOR ERROR: {e}")

    engine = SolarLongitude()
    rows: list[dict] = []
    print(f"独立计算 {len(years)} 年 × {len(SOLAR_TERM_NAMES)} 节气"
          f"（真实 UTC 四口径含 1961–1972 漂移段 / UT1 / 生产模型，v4.1）…", flush=True)
    for year in years:
        for name in sorted(SOLAR_TERM_NAMES, key=lambda n: TERM_LONGITUDE[n]):
            key = f"{year}|{name}"
            m, d, h, mi, _v = table[key]
            instant = engine.event(year, name, m, d)
            rows.append(compare_moment(key, dt.datetime(year, m, d, h, mi), instant))
        if year % 20 == 0:
            print(f"  {year} done", flush=True)

    checked = compare_anchors(table, {r["key"]: r for r in rows}, anchors, dates, tol_s)
    conclusions = build_conclusions(
        rows, expected_count=EXPECTED_ITEMS, table_errors=table_errors,
        anchor_errors=anchor_errors, anchor_failures=checked["minute_failures"],
        conflicts=checked["conflicts"], tolerance_seconds=tol_s,
        anchor_count=len(anchors["anchors"]) if anchors else 0,
        anchor_expected=24 * len(MINUTE_ANCHOR_YEARS))
    gates = evaluate_gates(conclusions)
    if not tol_formal:
        gates["formal_acceptance"] = False
        gates["ok"] = False
        gates["non_formal_tolerance"] = True

    coverage = [r for r in rows if r.get("in_time_reference_coverage")]
    out_of_coverage = [r for r in rows if not r.get("in_time_reference_coverage")]

    def _stats(group: list[dict]) -> dict:
        vals = sorted(abs(r["deviation_seconds"]) for r in group)
        return {
            "rows": len(vals),
            "out_of_tolerance": sum(1 for v in vals if v > tol_s),
            "max_abs_dev_civil_seconds": round(vals[-1], 3) if vals else None,
            "min_abs_dev_civil_seconds": round(vals[0], 3) if vals else None,
            "p95_abs_dev_civil_seconds": round(vals[int(0.95 * (len(vals) - 1))], 3)
            if vals else None,
            "max_abs_model_deviation_seconds": max(
                (abs(r["model_deviation_seconds"]) for r in group), default=None),
            "max_abs_ut1_deviation_seconds": max(
                (abs(r["ut1_deviation_seconds"]) for r in group), default=None),
        }

    abs_civil = sorted(abs(r["deviation_seconds"]) for r in rows)
    n = len(rows)
    summary = {
        "count": n,
        "expected_count": EXPECTED_ITEMS,
        "tolerance_seconds": tol_s,
        "tolerance_formal": tol_formal,
        "declared_coverage": _stats(coverage),
        "out_of_coverage": _stats(out_of_coverage),
        "rows_missing_utc_chain_closure": len(conclusions["rows_missing_utc_chain_closure"]),
        "rows_missing_ut1_chain_closure": len(conclusions["rows_missing_ut1_chain_closure"]),
        "row_contract_violations": len(conclusions["row_contract_violations"]),
        "out_of_tolerance": conclusions["civil_out_of_tolerance"],
        "max_abs_dev_civil_seconds": round(conclusions["max_abs_dev_civil_seconds"], 3),
        "p95_abs_dev_civil_seconds": round(abs_civil[int(0.95 * (n - 1))], 3),
        "within_2min_civil": sum(1 for x in abs_civil if x <= CIVIL_TOLERANCE_SECONDS),
        "within_2s_tt_interval": sum(1 for r in rows
                                     if abs(r["tt_deviation_seconds"]) <= 2.0),
        "max_abs_dev_tt_seconds": round(conclusions["max_abs_dev_tt_seconds"], 3),
        "max_abs_identity_error_seconds": round(
            conclusions["max_abs_identity_error_seconds"], 9),
        "max_abs_decomposition_residual_seconds": round(
            conclusions["max_abs_decomposition_residual_seconds"], 9),
        "max_abs_utc_chain_closure_seconds": conclusions[
            "max_abs_utc_chain_closure_seconds"],
        "max_abs_ut1_chain_closure_seconds": conclusions[
            "max_abs_ut1_chain_closure_seconds"],
        "utc_offset_sources": conclusions["utc_offset_sources"],
        "ut1_offset_sources": conclusions["ut1_offset_sources"],
    }
    over = [r for r in rows if abs(r["deviation_seconds"]) > tol_s]
    worst = sorted(rows, key=lambda r: -abs(r["deviation_seconds"]))[:10]
    worst_residual = sorted(rows, key=lambda r: -abs(
        r["decomposition_residual_seconds"]))[:10]

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"声明覆盖组（两链均在声明来源内）：{len(coverage)} 行，"
          f"超差 {summary['declared_coverage']['out_of_tolerance']}，"
          f"max {summary['declared_coverage']['max_abs_dev_civil_seconds']}s"
          " → 已验证精度只覆盖该组")
    print(f"覆盖外（UT1 外推/无新增闰秒假设）：{len(out_of_coverage)} 行，"
          f"超差 {summary['out_of_coverage']['out_of_tolerance']}，"
          f"max {summary['out_of_coverage']['max_abs_dev_civil_seconds']}s"
          "（条件性，不计入已验证精度）")
    print(f"缺链闭合清单：UTC {summary['rows_missing_utc_chain_closure']} 行 / "
          f"UT1 {summary['rows_missing_ut1_chain_closure']} 行"
          "（闭合应为存在却为 None 即 FAIL）")
    print(f"行契约违规：{summary['row_contract_violations']} 行"
          "（来源推导义务/覆盖/时代与自报字段不一致即 FAIL）")
    print(f"分钟表一致性门（量化区间距离≤{ASTRONOMY_TOLERANCE_SECONDS}s）："
          f"{summary['within_2s_tt_interval']}/{n}（max {summary['max_abs_dev_tt_seconds']}s；"
          "分钟粒度兼容性，非纯算法误差声明）")
    print(f"分解恒等式残差 max：{summary['max_abs_decomposition_residual_seconds']}s"
          f"（门 ≤{DECOMPOSITION_TOLERANCE_SECONDS}s）")
    print(f"链闭合：UTC {summary['max_abs_utc_chain_closure_seconds']}s / "
          f"UT1 {summary['max_abs_ut1_chain_closure_seconds']}s"
          f"（门 ≤{CHAIN_TOLERANCE_SECONDS}s）")
    print(f"锚点：{conclusions['anchor_count']}/{conclusions['anchor_expected']}，"
          f"FAIL {len(checked['minute_failures'])}，覆盖错误 {len(anchor_errors)}")
    print(f"官方冲突待核：{len(checked['conflicts'])} 条（PENDING_SOURCE_REVIEW，"
          "不因完成归因关闭）")
    for r in over[:10]:
        print(f"  - 超差 {r['key']}: 表 {r['table']} vs 真实UTC {r['utc8_real']} "
              f"dev={r['deviation_seconds']:.3f}s tt_interval={r['tt_deviation_seconds']:.3f}s")
    for r in worst_residual[:5]:
        print(f"  - 分解残差 {r['key']}: {r['decomposition_residual_seconds']:.6f}s "
              f"(dev {r['deviation_seconds']:.3f}, 量化位 {r['quantized_position_seconds']:.3f}, "
              f"带符号距 {r['signed_interval_distance_seconds']:.3f}, "
              f"时基差 {r['time_basis_difference_seconds']:.3f})")
    if gates["ok"]:
        print("RESULT: PASS")
        code = 0
    else:
        reasons = []
        if table_errors:
            reasons.append("table_coverage")
        if anchor_errors:
            reasons.append("anchor_coverage")
        if not gates["anchors_pass"]:
            reasons.append("anchors")
        if not gates["astronomy_pass"]:
            reasons.append("astronomy_interval")
        if not gates["declared_coverage_pass"]:
            reasons.append("declared_coverage_over_tolerance")
        if not gates.get("utc_chain_closure_present"):
            reasons.append("utc_chain_closure_missing")
        if not gates.get("ut1_chain_closure_present"):
            reasons.append("ut1_chain_closure_missing")
        if not gates["precision_civil_pass"]:
            reasons.append(f"civil_over_tolerance={summary['out_of_tolerance']}")
        if not gates["decomposition_pass"]:
            reasons.append("decomposition_residual")
        if not gates["utc_chain_pass"]:
            reasons.append("utc_chain_closure")
        if not gates["ut1_chain_pass"]:
            reasons.append("ut1_chain_closure")
        if not gates["offset_sources_pass"]:
            reasons.append("offset_source_labels")
        if not gates["row_contract_pass"]:
            reasons.append(f"row_contract_violations={len(conclusions['row_contract_violations'])}")
        if gates["official_conflicts_pending"]:
            reasons.append(f"official_conflicts_pending={gates['official_conflicts_pending']}")
        if not gates["prediction_labels_valid"]:
            reasons.append("prediction_labels")
        if not tol_formal:
            reasons.append("non_formal_tolerance")
        print("RESULT: FAIL（" + "; ".join(reasons) + "）")
        code = 1

    if args.rows_out:
        os.makedirs(os.path.dirname(os.path.abspath(args.rows_out)), exist_ok=True)
        with open(args.rows_out, "x", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False)
            f.write("\n")
        print(f"逐行明细已写入 {args.rows_out}（{len(rows)} 行）")
    if args.report:
        os.makedirs(os.path.dirname(os.path.abspath(args.report)), exist_ok=True)
        report = {
            "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
            "adjudication": "adjudication-index.md → 2026-10-27 裁定 §3/§4、"
                            "r67 裁定 §2 与 r71 裁定（真实 UTC 四口径含 "
                            "1961–1972 漂移段、1972-01-01 整秒体制起点、覆盖按"
                            "来源标签分列、缺链闭合即 FAIL、行契约由来源推导"
                            "（义务/覆盖/时代，自报字段仅核对）、门禁单一实现、"
                            "证据链固定）",
            "evidence_chain": build_evidence_chain(),
            "tools": {"skyfield": __import__("skyfield").__version__,
                      "jplephem": __import__("jplephem").__version__,
                      "ephemeris": {"file": EPHEMERIS_NAME,
                                    "sha256": _sha256(os.path.join(EPHEMERIS_DIR, EPHEMERIS_NAME))}},
            "time_basis_policy": {
                "production_chain": "TT → TT−dtT(TT−J2000) → +8h → Solar.fromJulianDay"
                                    "（先秒四舍五入再进位）→ 取时分",
                "quantization_interval": "表分钟 M ↔ 民用秒区间 [M−0.5s, M+59.5s)",
                "them_delta_t": "ShouXingUtil.dtT(逐事件时刻)，非 dtCalc(整数年)",
                "our_utc": "真实 UTC：1961 前 UTC 未建立（民用即 UT1）；1961–1972 "
                           "IERS 漂移段声明式；1972 起整秒闰秒；上次闰秒后冻结且 "
                           "2027 起为‘无新闰秒’假设（来源标签明示）",
                "our_ut1": "TT−UT1 取 skyfield 内置 ΔT 表（表内插值核对闭合，表外标注外推）",
                "nasa_delta_t": "Espenak-Meeus 2004 分段式，仅对照基线（dt_source 明示）",
                "decomposition_identity": "dev_civil = 量化位置 + 带符号区间距离 + "
                                          "(dtT_生产 − (TT−UTC))",
            },
            "table_identity": {"path": "knowledge-base/solar_terms.json",
                               "sha256": _sha256(TABLE_PATH), "items": len(table)},
            "tolerance_minutes": tol_s / 60.0,
            "tolerance_seconds": tol_s,
            "tolerance_formal": tol_formal,
            "verifier_version": VERIFIER_VERSION,
            "summary": summary,
            "gates": gates,
            "conclusions": conclusions,
            "categories": {
                "computed": n,
                "astronomy": {"gate": "量化区间距离 |dev|≤2s（分钟表兼容性，非纯算法误差）",
                              "tolerance_seconds": ASTRONOMY_TOLERANCE_SECONDS,
                              "fail_count": n - summary["within_2s_tt_interval"]},
                "civil_conversion": {"gate": "±2min 不放宽",
                                     "tolerance_seconds": tol_s,
                                     "declared_coverage_fail_count": summary[
                                         "declared_coverage"]["out_of_tolerance"],
                                     "total_fail_count": summary["out_of_tolerance"],
                                     "declared_coverage_max_abs_seconds": summary[
                                         "declared_coverage"]["max_abs_dev_civil_seconds"],
                                     "out_of_coverage_max_abs_seconds": summary[
                                         "out_of_coverage"]["max_abs_dev_civil_seconds"]},
                "official_conflicts": {"status": "PENDING_SOURCE_REVIEW",
                                       "rows": checked["conflicts"],
                                       "note": "e62 3:3 归因已撤回（astrometric/apparent 错配）；"
                                               "六条官方日期冲突不因“完成归因”关闭"},
                "prediction_assumptions": conclusions["prediction_assumptions"],
            },
            "anchor_check": {"minute_failures": checked["minute_failures"],
                             "unresolved": checked["unresolved"],
                             "anchor_errors": anchor_errors},
            "rows": rows,
            "row_contract_violations_rows": conclusions["row_contract_violations"],
            "out_of_tolerance_rows": over,
            "worst_10": worst,
            "worst_10_decomposition_residual": worst_residual,
        }
        with open(args.report, "x", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print(f"报告已写入 {args.report}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
