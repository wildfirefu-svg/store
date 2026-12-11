#!/usr/bin/env python3
"""
择日系统 v2.1 — 建除十二神 + 黄道吉日 + 八字个人化择吉 + 吉时冲煞详解

Personalized date selection based on individual BaZi chart.
Layers: 建除十二神 → 黄道吉日 → 日柱与命主互动 → 神煞 → 喜用神

Usage:
    # Generic (no chart)
    python knowledge-base/zeri.py --year 2026 --month 6 --purpose 结婚

    # Personalized (with chart)
    python knowledge-base/zeri.py --year 2026 --month 6 --purpose 结婚 --chart chart.json

    # With explicit 喜用神
    python knowledge-base/zeri.py --year 2026 --month 6 --purpose 开业 --chart chart.json --xishen 木,火
"""

import argparse
import calendar
import json
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from bazi_calculator import (
    DIZHI,
    GAN_WUXING,
    LIUCHONG,
    LIUHAI,
    LIUHE,
    NAYIN,
    TIANGAN,
    TIANYI_GUIREN,
    WENCHANG,
    ZHI_WUXING,
    get_month_branch_idx,
    get_shishen,
    sexagenary_by_index,
    sexagenary_index,
)

# =============================================================================
# 1. 建除十二神 + 黄道 + 冲煞/吉时基础表
# =============================================================================

JIANCHU = ['建', '除', '满', '平', '定', '执', '破', '危', '成', '收', '开', '闭']
HUANGDAO = {'除', '危', '定', '执', '成', '开'}
HEIDAO = {'建', '满', '平', '破', '收', '闭'}

JIANCHU_DESCRIPTIONS = {
    '建': '建日（黑道）：万物萌生、强旺当令之象，宜祈福祭祀或既定事务推进，不宜新立开业、嫁娶、动土。',
    '除': '除日（黄道）：扫除障碍、去旧迎新之象，宜治病调理、清理整顿、祈福解纷，嫁娶与乔迁宜另择。',
    '满': '满日（黑道）：丰足盈满之象，宜祭祀、祈福、入仓盘点，忌开业启市、远行与搬家。',
    '平': '平日（黑道）：平顺守常之象，宜修缮维护与日常安排，重大喜庆及开业宜避。',
    '定': '定日（黄道）：安定稳固之象，最利订婚、签约立约、入学就职与仪式定局，忌诉讼纠纷与奔波出行。',
    '执': '执日（黄道）：执掌操守、稳步立基之象，宜开业、嫁娶、动土兴造与出行立业。',
    '破': '破日（黑道）：日破冲散之象，仅宜拆屋、清理或就医除疾，诸般喜事与开业大忌。',
    '危': '危日（黄道）：虽为黄道但带有波折起伏之象，宜祈福安床、低调行事，不宜贸然开业或大规模动土。',
    '成': '成日（黄道）：万事成就圆满之象，最利开业大吉、结婚成礼、乔迁入宅、签约与远行。',
    '收': '收日（黑道）：收拢归仓之象，宜收账、入库、整理资产与祭祀，不宜向外扩张开业或出嫁。',
    '开': '开日（黄道）：万象开通、生发启运之象，最利开业开张、乔迁入宅、嫁娶喜庆与启程远行。',
    '闭': '闭日（黑道）：闭塞收敛之象，宜静修祈福与收尾安葬，忌开业、婚嫁与远行。',
}

DAY_TIPS = {
    '建': {'yi': ['祭祀'], 'ji': ['结婚', '开业', '动土', '出行']},
    '除': {'yi': ['治病', '清洁', '除旧', '祈福'], 'ji': ['结婚', '搬家']},
    '满': {'yi': ['祭祀', '祈福', '入仓'], 'ji': ['出行', '搬家', '开业']},
    '平': {'yi': ['修饰', '装修'], 'ji': ['结婚', '开业', '动土']},
    '定': {'yi': ['订婚', '签约', '入学', '祭祀'], 'ji': ['诉讼', '出行']},
    '执': {'yi': ['结婚', '开业', '动土', '出行'], 'ji': ['安葬']},
    '破': {'yi': ['拆屋', '治病'], 'ji': ['结婚', '开业', '出行', '入宅']},
    '危': {'yi': ['祭祀', '祈福', '安床'], 'ji': ['动土', '搬家', '开业']},
    '成': {'yi': ['结婚', '开业', '搬家', '出行', '签约'], 'ji': ['诉讼']},
    '收': {'yi': ['收藏', '入仓', '祭祀'], 'ji': ['开业', '出行', '结婚']},
    '开': {'yi': ['开业', '出行', '结婚', '入宅', '搬家'], 'ji': ['安葬']},
    '闭': {'yi': ['安葬', '祭祀', '祈福'], 'ji': ['开业', '结婚', '出行']},
}

SHISHEN_EXPLANATIONS = {
    '正财': '主稳健经营、实打实收益与合同兑现',
    '偏财': '主客源流通、商业拓展、横财与人脉变现',
    '正官': '主规则认可、名正言顺、升迁与官方合作',
    '偏官': '主魄力果断与压力并存，宜准备充分再定夺',
    '正印': '主贵人护持、声誉稳定、文书与资质顺遂',
    '偏印': '主思考策划与偏门灵感，重在细节把关',
    '食神': '主和气生财、口才服务、口碑扩散与身心舒畅',
    '伤官': '主表达创新与锋芒外露，需防言语冲突',
    '比肩': '主合伙协作与平稳过渡，助力有限、重在自主把控',
    '劫财': '主竞争分流与开支偏大，签约财事需防损耗',
}

ZODIAC_MAP = {
    '子': '鼠', '丑': '牛', '寅': '虎', '卯': '兔',
    '辰': '龙', '巳': '蛇', '午': '马', '未': '羊',
    '申': '猴', '酉': '鸡', '戌': '狗', '亥': '猪',
}

CHONG_BRANCH = {DIZHI[i]: DIZHI[(i + 6) % 12] for i in range(12)}

SHA_DIRECTION_MAP = {
    '申': '南', '子': '南', '辰': '南',
    '亥': '西', '卯': '西', '未': '西',
    '寅': '北', '午': '北', '戌': '北',
    '巳': '东', '酉': '东', '丑': '东',
}

SHICHEN_HOURS = [
    ('子时', '23:00–00:59', '子'),
    ('丑时', '01:00–02:59', '丑'),
    ('寅时', '03:00–04:59', '寅'),
    ('卯时', '05:00–06:59', '卯'),
    ('辰时', '07:00–08:59', '辰'),
    ('巳时', '09:00–10:59', '巳'),
    ('午时', '11:00–12:59', '午'),
    ('未时', '13:00–14:59', '未'),
    ('申时', '15:00–16:59', '申'),
    ('酉时', '17:00–18:59', '酉'),
    ('戌时', '19:00–20:59', '戌'),
    ('亥时', '21:00–22:59', '亥'),
]

_WUSHU_START_GAN_IDX = {
    '甲': 0, '己': 0,
    '乙': 2, '庚': 2,
    '丙': 4, '辛': 4,
    '丁': 6, '壬': 6,
    '戊': 8, '癸': 8,
}

# 四离日 (春分/秋分/夏至/冬至前一天) and 四绝日 (立春/立夏/立秋/立冬前一天)
SI_LI_SI_JUE = {
    (3, 19), (3, 20), (3, 21), (6, 20), (6, 21), (6, 22),
    (9, 21), (9, 22), (9, 23), (12, 20), (12, 21), (12, 22),
    (2, 2), (2, 3), (2, 4), (5, 4), (5, 5), (5, 6),
    (8, 6), (8, 7), (8, 8), (11, 6), (11, 7), (11, 8),
}


def _branch_pair_hit(a, b, table):
    return bool(a and b and ((a, b) in table or (b, a) in table))


def get_ri_chen(year, month, day):
    """按传统建除十二神算法计算当日值神：以节气月建为起建点顺数至日支。"""
    mb_idx = get_month_branch_idx(year, month, day)
    _, day_zhi = get_day_ganzhi(year, month, day)
    day_zhi_idx = DIZHI.index(day_zhi)
    jian_idx = (day_zhi_idx - mb_idx) % 12
    return JIANCHU[jian_idx]


def is_huangdao(rc):
    return rc in HUANGDAO


def is_sili_sijue(month, day):
    """Check if date is approximately a 四离日 or 四绝日."""
    for m, d in SI_LI_SI_JUE:
        if month == m and abs(day - d) <= 1:
            return True
    return False


# =============================================================================
# 2. 日柱干支计算 (万年历算法)
# =============================================================================

def get_day_ganzhi(year, month, day):
    """Get (gan, zhi) for any Gregorian date using Julian day method."""
    from datetime import date as dt_date
    ref_date = dt_date(1900, 1, 1)
    target = dt_date(year, month, day)
    delta_days = (target - ref_date).days
    base_idx = sexagenary_index('甲', '戌')
    idx = (base_idx + delta_days) % 60
    return sexagenary_by_index(idx)


def format_chong_sha(day_zhi):
    """Return traditional 冲煞生肖与方位描述。"""
    opp = CHONG_BRANCH.get(day_zhi, '')
    if not opp:
        return ''
    zodiac = ZODIAC_MAP.get(opp, '')
    sha_dir = SHA_DIRECTION_MAP.get(day_zhi, '')
    return f'冲{zodiac}（{opp}）煞{sha_dir}'


# =============================================================================
# 3. 喜用神推断 (简化版)
# =============================================================================

def infer_xishen_from_chart(chart_data):
    """
    Infer 喜用神 from chart data using simplified rules.
    Returns (favorable_elements, unfavorable_elements).
    """
    fp = chart_data.get('four_pillars', {})
    dm = chart_data.get('day_master', {})

    wu_counts = {'金': 0, '木': 0, '水': 0, '火': 0, '土': 0}
    for pillar_key in ['year', 'month', 'day', 'hour']:
        p = fp.get(pillar_key, {})
        g = p.get('gan', '')
        z = p.get('zhi', '')
        if g in GAN_WUXING:
            wu_counts[GAN_WUXING[g]] += 1
        if z in ZHI_WUXING:
            wu_counts[ZHI_WUXING[z]] += 1

    dm_wu = dm.get('wuxing', '')
    if not dm_wu:
        return (['木', '火'], ['金', '水'])

    month_zhi = fp.get('month', {}).get('zhi', '')
    month_wu = ZHI_WUXING.get(month_zhi, '')

    generating = {
        ('木', '火'), ('火', '土'), ('土', '金'), ('金', '水'), ('水', '木'),
    }
    month_supports = (month_wu == dm_wu) or ((month_wu, dm_wu) in generating)

    if month_supports and wu_counts[dm_wu] >= 3:
        dm_controls = {'木': '土', '火': '金', '土': '水', '金': '木', '水': '火'}
        dm_generates = {'木': '火', '火': '土', '土': '金', '金': '水', '水': '木'}
        dm_weakened_by = {'木': '金', '火': '水', '土': '木', '金': '火', '水': '土'}
        favorable = [dm_controls[dm_wu], dm_generates[dm_wu]]
        unfavorable = [dm_weakened_by[dm_wu], dm_wu]
    else:
        dm_generated_by = {'木': '水', '火': '木', '土': '火', '金': '土', '水': '金'}
        dm_controls = {'木': '土', '火': '金', '土': '水', '金': '木', '水': '火'}
        favorable = [dm_generated_by[dm_wu], dm_wu]
        unfavorable = [
            dm_controls[dm_wu],
            {'木': '金', '火': '水', '土': '木', '金': '火', '水': '土'}[dm_wu],
        ]

    return (favorable, unfavorable)


# =============================================================================
# 4. 日柱与命主八字互动评分（含明细拆解）
# =============================================================================

def _score_day_personal_detailed(day_gan, day_zhi, chart_data, purpose):
    """Score a candidate date (day_gan, day_zhi) against the person's natal BaZi chart."""
    score = 0
    reasons = []
    breakdown = []

    fp = chart_data.get('four_pillars', {})
    dm = chart_data.get('day_master', {})
    dm_gan = dm.get('gan', '') or fp.get('day', {}).get('gan', '')
    dm_wu = dm.get('wuxing', '') or GAN_WUXING.get(dm_gan, '')

    natal_year_zhi = fp.get('year', {}).get('zhi', '')
    natal_month_zhi = fp.get('month', {}).get('zhi', '')
    natal_day_zhi = fp.get('day', {}).get('zhi', '')
    natal_hour_zhi = fp.get('hour', {}).get('zhi', '')

    def add_item(delta, reason, factor, explanation):
        nonlocal score
        score += delta
        if reason:
            reasons.append(reason)
        breakdown.append({
            'factor': factor,
            'delta': delta,
            'explanation': explanation,
        })

    # --- (A) 日干与日主十神 ---
    shishen = get_shishen(dm_gan, day_gan) if (dm_gan and day_gan in GAN_WUXING) else ''
    ss_note = SHISHEN_EXPLANATIONS.get(shishen, '')

    if shishen in {'正财', '偏财'}:
        if purpose in ('财运', '开业', '投资', '签约'):
            add_item(
                25, f'日干{shishen}→利{purpose}', f'日干{shishen}',
                f'当日日干 {day_gan} 为命主{shishen}（{ss_note}），与「{purpose}」诉求高度契合。',
            )
        else:
            add_item(10, f'日干{shishen}', f'日干{shishen}', f'当日日干 {day_gan} 为命主{shishen}，{ss_note}。')
    elif shishen in {'正官', '偏官'}:
        if purpose in ('事业', '面试', '签约', '诉讼'):
            add_item(
                20, f'日干{shishen}→利{purpose}', f'日干{shishen}',
                f'当日日干 {day_gan} 为命主{shishen}（{ss_note}），利于「{purpose}」推进。',
            )
        else:
            add_item(5, f'日干{shishen}', f'日干{shishen}', f'当日日干 {day_gan} 为命主{shishen}，{ss_note}。')
    elif shishen in {'正印', '偏印'}:
        if purpose in ('学业', '考试', '入学', '签约'):
            add_item(
                20, f'日干{shishen}→利{purpose}', f'日干{shishen}',
                f'当日日干 {day_gan} 为命主{shishen}（{ss_note}），助益「{purpose}」顺利落定。',
            )
        else:
            add_item(10, f'日干{shishen}', f'日干{shishen}', f'当日日干 {day_gan} 为命主{shishen}，{ss_note}。')
    elif shishen in {'食神', '伤官'}:
        if purpose in ('创作', '表演', '出行'):
            add_item(
                15, f'日干{shishen}→利{purpose}', f'日干{shishen}',
                f'当日日干 {day_gan} 为命主{shishen}（{ss_note}），助益「{purpose}」顺利舒展。',
            )
        elif purpose in ('结婚', '事业'):
            add_item(
                -10, f'日干{shishen}→不利{purpose}', f'日干{shishen}偏冲',
                f'当日日干 {day_gan} 为命主{shishen}，{ss_note}，对「{purpose}」略减稳定度。',
            )
        else:
            add_item(5, f'日干{shishen}', f'日干{shishen}', f'当日日干 {day_gan} 为命主{shishen}，{ss_note}。')
    elif shishen == '比肩':
        add_item(5, f'日干{shishen}→中性', f'日干{shishen}', f'当日日干 {day_gan} 为命主比肩，{ss_note}。')
    elif shishen == '劫财':
        if purpose in ('财运', '投资', '结婚'):
            add_item(
                -15, f'日干{shishen}→不利{purpose}', f'日干{shishen}克财',
                f'当日日干 {day_gan} 为命主劫财，{ss_note}，于「{purpose}」宜审慎。',
            )
        else:
            add_item(-5, f'日干{shishen}', f'日干{shishen}', f'当日日干 {day_gan} 为命主劫财，{ss_note}。')

    # --- (B) 当日日支 vs 原局四柱地支冲/害/合 ---
    chong_targets = [
        (natal_day_zhi, '日柱(夫妻/本命宫)'),
        (natal_month_zhi, '月柱(事业/门户)'),
        (natal_hour_zhi, '时柱(晚辈/落脚)'),
    ]
    for nzhi, label in chong_targets:
        if _branch_pair_hit(day_zhi, nzhi, LIUCHONG):
            add_item(
                -40, f'日支{day_zhi}冲{label[:2]}{nzhi}→大忌', f'日支冲{label[:2]}',
                f'当日地支「{day_zhi}」与命主原局{label}「{nzhi}」相冲，气场波动大，不宜办重要大事。',
            )
            break

    for nzhi, label in [
        (natal_day_zhi, '日柱(夫妻/本命宫)'),
        (natal_month_zhi, '月柱(事业/门户)'),
        (natal_year_zhi, '年柱(太岁/长辈)'),
    ]:
        if _branch_pair_hit(day_zhi, nzhi, LIUHAI):
            add_item(
                -25, f'日支{day_zhi}害{label[:2]}{nzhi}→不利', f'日支相害{label[:2]}',
                f'当日地支「{day_zhi}」与命主原局{label}「{nzhi}」六害，易生细枝牵绊或沟通摩擦。',
            )
            break

    for nzhi, label in [
        (natal_day_zhi, '日柱(本命宫)'),
        (natal_month_zhi, '月柱(门户)'),
        (natal_year_zhi, '年柱'),
    ]:
        if _branch_pair_hit(day_zhi, nzhi, LIUHE):
            add_item(
                15, f'日支{day_zhi}合{label[:2]}{nzhi}→吉', f'日支六合{label[:2]}',
                f'当日地支「{day_zhi}」与命主原局{label}「{nzhi}」六合，人缘和合、借势成事。',
            )
            break

    # --- (C) 岁破 (日支冲年支) ---
    if _branch_pair_hit(day_zhi, natal_year_zhi, LIUCHONG):
        add_item(
            -30, f'岁破日(日支{day_zhi}冲年支{natal_year_zhi})→忌用', '日支冲年支(岁破)',
            f'当日地支「{day_zhi}」直冲命主出生年支「{natal_year_zhi}」，属冲犯太岁之日，重要仪式宜避。',
        )

    # --- (D) 日支五行助益日主 ---
    day_wu = ZHI_WUXING.get(day_zhi, '')
    generating = {('木', '火'), ('火', '土'), ('土', '金'), ('金', '水'), ('水', '木')}
    if day_wu and dm_wu and (day_wu, dm_wu) in generating:
        add_item(
            10, f'日支{day_zhi}({day_wu})生日主({dm_wu})→有助', '日支五行生助日主',
            f'当日地支「{day_zhi}」属{day_wu}，相生命主日干五行{dm_wu}，精力与承托感更足。',
        )

    # --- (E) 神煞 — 天乙贵人 / 文昌贵人 ---
    guiren_branches = TIANYI_GUIREN.get(dm_gan, ())
    if day_zhi in guiren_branches:
        add_item(
            25, '天乙贵人日→大吉', '天乙贵人临日',
            f'当日地支「{day_zhi}」为日主{dm_gan}的天乙贵人，逢凶化吉、易得贵人或优质客户相助。',
        )

    wenchang_zhi = WENCHANG.get(dm_gan, '')
    if day_zhi == wenchang_zhi:
        add_item(
            15, '文昌贵人日→利学业/签约', '文昌贵人临日',
            f'当日地支「{day_zhi}」为日主{dm_gan}的文昌贵人，条理清晰、利于文书签约与考学筹备。',
        )

    return score, reasons, breakdown, {'shishen': shishen}


def score_day_personal(day_gan, day_zhi, chart_data, purpose):
    """
    Score a specific day (by gan/zhi) against the person's BaZi chart.
    Returns (score, reasons).
    """
    score, reasons, _, _ = _score_day_personal_detailed(day_gan, day_zhi, chart_data, purpose)
    return score, reasons


def _score_day_with_xishen_detailed(day_gan, day_zhi, xishen_elements):
    score = 0
    reasons = []
    breakdown = []

    day_wu = ZHI_WUXING.get(day_zhi, '')
    gan_wu = GAN_WUXING.get(day_gan, '')

    if day_wu in xishen_elements:
        score += 10
        reasons.append(f'日支{day_zhi}({day_wu})为喜用神')
        breakdown.append({
            'factor': '日支合喜用神',
            'delta': 10,
            'explanation': f'日支「{day_zhi}」五行属{day_wu}，正中命盘喜用神，根基稳妥顺意。',
        })
    if gan_wu in xishen_elements:
        score += 10
        reasons.append(f'日干{day_gan}({gan_wu})为喜用神')
        breakdown.append({
            'factor': '日干合喜用神',
            'delta': 10,
            'explanation': f'日干「{day_gan}」五行属{gan_wu}，正中命盘喜用神，外象顺畅利于展现。',
        })

    return score, reasons, breakdown


def score_day_with_xishen(day_gan, day_zhi, xishen_elements):
    """Score a day based on matching 喜用神 elements."""
    score, reasons, _ = _score_day_with_xishen_detailed(day_gan, day_zhi, xishen_elements)
    return score, reasons


# =============================================================================
# 5. 吉时推算与实操建议生成
# =============================================================================

def _compute_good_and_avoid_hours(day_gan, day_zhi, chart_data=None, xishen_elements=None):
    """Compute recommended auspicious hours and avoided hours using 五鼠遁."""
    fp = (chart_data or {}).get('four_pillars', {})
    dm_gan = ((chart_data or {}).get('day_master', {}).get('gan', '')
              or fp.get('day', {}).get('gan', ''))
    natal_year_zhi = fp.get('year', {}).get('zhi', '')
    natal_day_zhi = fp.get('day', {}).get('zhi', '')

    guiren_branches = set(TIANYI_GUIREN.get(dm_gan, ())) if dm_gan else set()
    wenchang_zhi = WENCHANG.get(dm_gan, '') if dm_gan else ''
    xishen_set = set(xishen_elements or [])

    start_gan_idx = _WUSHU_START_GAN_IDX.get(day_gan, 0)
    day_opp = CHONG_BRANCH.get(day_zhi, '')

    candidates = []
    avoid_hours = []

    for idx, (label, time_range, hz) in enumerate(SHICHEN_HOURS):
        hgan = TIANGAN[(start_gan_idx + idx) % 10]
        h_ganzhi = f'{hgan}{hz}'

        avoid_reasons = []
        if hz == day_opp:
            avoid_reasons.append(f'日破时（冲当日日支{day_zhi}）')
        if natal_day_zhi and hz == CHONG_BRANCH.get(natal_day_zhi, ''):
            avoid_reasons.append(f'冲命主日支{natal_day_zhi}')
        if natal_year_zhi and hz == CHONG_BRANCH.get(natal_year_zhi, ''):
            avoid_reasons.append(f'冲命主年支{natal_year_zhi}')

        if avoid_reasons:
            avoid_hours.append({
                'shichen': label,
                'range': time_range,
                'ganzhi': h_ganzhi,
                'reason': '；'.join(avoid_reasons),
            })
            continue

        h_score = 0
        h_reasons = []
        if hz in guiren_branches:
            h_score += 4
            h_reasons.append('天乙贵人时')
        if _branch_pair_hit(day_zhi, hz, LIUHE):
            h_score += 3
            h_reasons.append(f'日支{day_zhi}六合')
        if natal_day_zhi and _branch_pair_hit(natal_day_zhi, hz, LIUHE):
            h_score += 2
            h_reasons.append(f'合命主日支{natal_day_zhi}')
        if wenchang_zhi and hz == wenchang_zhi:
            h_score += 2
            h_reasons.append('文昌贵人时')
        if GAN_WUXING.get(hgan, '') in xishen_set or ZHI_WUXING.get(hz, '') in xishen_set:
            h_score += 2
            h_reasons.append('契合喜用神')

        # 日间常用时段（辰至酉 07:00-18:59）同分优先，更贴合实际办事作息
        daytime_bonus = 1 if hz in {'辰', '巳', '午', '未', '申', '酉'} else 0
        if not h_reasons and daytime_bonus:
            h_reasons.append('日间气场平和可用')

        candidates.append((
            -(h_score * 10 + daytime_bonus),
            idx,
            {
                'shichen': label,
                'range': time_range,
                'ganzhi': h_ganzhi,
                'reason': '、'.join(h_reasons) if h_reasons else '气场平稳可用',
            },
        ))

    candidates.sort(key=lambda item: (item[0], item[1]))
    good_hours = [item[2] for item in candidates[:3]]
    return good_hours, avoid_hours[:3]


def _score_level(score):
    if score >= 95:
        return '上吉'
    if score >= 70:
        return '中吉'
    if score >= 45:
        return '平吉'
    return '慎用'


def _build_practical_advice(purpose, d, rc, day_ganzhi, chong_sha, good_hours, avoid_hours, breakdown, shishen):
    parts = []
    if good_hours:
        top_hr = good_hours[0]
        parts.append(f'优先安排在 **{top_hr["shichen"]}（{top_hr["range"]}，{top_hr["ganzhi"]}）** 进行核心仪式或正式落定（{top_hr["reason"]}）。')

    purpose_tips = {
        '开业': '适合在推荐吉时正式揭幕剪彩、迎客开单或签署合作意向，店面布置重在明亮整洁。',
        '结婚': '适合吉时迎亲、敬茶、宣誓或领证；提前避开冲煞生肖人员近身冲撞。',
        '搬家': '适合吉时携带贵重物品或粮油先行入宅安床、开火暖屋，再搬大件。',
        '签约': '适合吉时完成条款终审与落笔盖章，留存清晰书面与电子回执。',
        '出行': '适合在吉时正式启程出门或登机乘车，重要证件与行程前一日核对完备。',
        '入学': '适合吉时整理书桌文具、规划学期目标并完成报到注册手续。',
        '投资': '重在审慎控仓、核对现金流与退路条款，不宜情绪化追高加码。',
        '通用': '宜优先推进核心要务、签约沟通或开启重要计划。',
    }
    if purpose in purpose_tips:
        parts.append(purpose_tips[purpose])

    neg_items = [b['factor'] for b in breakdown if b['delta'] < 0]
    if neg_items:
        parts.append(f'本日虽为可用备选，但仍存在【{"、".join(neg_items)}】等减分项，务必按推荐吉时并留意细节把控。')

    if chong_sha:
        zodiac_part = chong_sha.split('（')[0]
        parts.append(f'当日{chong_sha}（属{zodiac_part.replace("冲", "")}的亲友或合伙人在核心仪式时宜暂避或少担任主事角色）。')

    if avoid_hours:
        avoid_txt = '、'.join(f'{h["shichen"]}({h["range"]})' for h in avoid_hours[:2])
        parts.append(f'需避开 {avoid_txt}。')

    return ' '.join(parts)


# =============================================================================
# 6. 综合择日引擎（单月 & 区间共用核心评估流程）
# =============================================================================

def _evaluate_single_date(d, purpose, chart_data=None, xishen_elements=None):
    rc = get_ri_chen(d.year, d.month, d.day)
    tips = DAY_TIPS.get(rc, {'yi': [], 'ji': []})
    day_gan, day_zhi = get_day_ganzhi(d.year, d.month, d.day)
    day_ganzhi = day_gan + day_zhi

    score = 0
    detail = []
    breakdown = []

    if is_huangdao(rc):
        score += 60
        detail.append(f'{rc}日(黄道)')
        breakdown.append({
            'factor': f'建除{rc}日（黄道）',
            'delta': 60,
            'explanation': JIANCHU_DESCRIPTIONS.get(rc, f'{rc}日属黄道吉神值日。'),
        })
    else:
        score += 10
        detail.append(f'{rc}日(黑道)')
        breakdown.append({
            'factor': f'建除{rc}日（黑道）',
            'delta': 10,
            'explanation': JIANCHU_DESCRIPTIONS.get(rc, f'{rc}日属黑道值日，重大事由宜慎用。'),
        })

    if is_sili_sijue(d.month, d.day):
        score -= 50
        detail.append('四离/四绝日→忌用')
        breakdown.append({
            'factor': '四离/四绝交节前一日',
            'delta': -50,
            'explanation': '节气交替前气场动荡不稳，传统择日大忌办重大喜事或开业。',
        })

    if purpose in tips.get('yi', []):
        score += 30
        detail.append(f'宜{purpose}')
        breakdown.append({
            'factor': f'{rc}日直宜「{purpose}」',
            'delta': 30,
            'explanation': f'建除值神「{rc}」在传统黄历中明确主宜「{purpose}」，事半功倍。',
        })
    if purpose in tips.get('ji', []):
        score -= 50
        detail.append(f'忌{purpose}')
        breakdown.append({
            'factor': f'{rc}日忌「{purpose}」',
            'delta': -50,
            'explanation': f'建除值神「{rc}」传统忌办「{purpose}」，易有阻滞波折。',
        })

    shishen = ''
    if chart_data:
        p_score, p_reasons, p_breakdown, p_extra = _score_day_personal_detailed(
            day_gan, day_zhi, chart_data, purpose,
        )
        score += p_score
        detail.extend(p_reasons)
        breakdown.extend(p_breakdown)
        shishen = p_extra.get('shishen', '')

        if xishen_elements:
            x_score, x_reasons, x_breakdown = _score_day_with_xishen_detailed(
                day_gan, day_zhi, xishen_elements,
            )
            score += x_score
            detail.extend(x_reasons)
            breakdown.extend(x_breakdown)

    chong_sha = format_chong_sha(day_zhi)
    good_hours, avoid_hours = _compute_good_and_avoid_hours(
        day_gan, day_zhi, chart_data=chart_data, xishen_elements=xishen_elements,
    )
    day_wuxing = f'{day_gan}{GAN_WUXING.get(day_gan, "")} / {day_zhi}{ZHI_WUXING.get(day_zhi, "")}'
    nayin = NAYIN.get(day_ganzhi, '')
    advice = _build_practical_advice(
        purpose, d, rc, day_ganzhi, chong_sha, good_hours, avoid_hours, breakdown, shishen,
    )

    weekday_names = ['一', '二', '三', '四', '五', '六', '日']
    return {
        'date': str(d),
        'weekday': weekday_names[d.weekday()],
        'ri_chen': rc,
        'ri_ganzhi': day_ganzhi,
        'huangdao': is_huangdao(rc),
        'score': score,
        'level': _score_level(score),
        'shishen': shishen,
        'day_wuxing': day_wuxing,
        'nayin': nayin,
        'jianchu_desc': JIANCHU_DESCRIPTIONS.get(rc, ''),
        'chong_sha': chong_sha,
        'yi': tips.get('yi', []),
        'ji': tips.get('ji', []),
        'good_hours': good_hours,
        'avoid_hours': avoid_hours,
        'score_breakdown': breakdown,
        'advice': advice,
        'xishen_used': list(xishen_elements or []),
        'detail': detail,
    }


def _resolve_xishen(chart_data=None, xishen=None):
    if xishen:
        return list(xishen)
    if chart_data:
        fav, _ = infer_xishen_from_chart(chart_data)
        return list(fav)
    return []


def find_good_dates(year, month, purpose='通用', top_n=5, chart_data=None, xishen=None):
    """Find auspicious dates in a month, optionally personalized to a BaZi chart."""
    effective_xishen = _resolve_xishen(chart_data, xishen)
    days_in_month = calendar.monthrange(year, month)[1]
    results = [
        _evaluate_single_date(
            date(year, month, day),
            purpose,
            chart_data=chart_data,
            xishen_elements=effective_xishen,
        )
        for day in range(1, days_in_month + 1)
    ]
    results.sort(key=lambda x: (-x['score'], x['date']))
    return results[:top_n]


def find_good_dates_range(start_date, end_date, purpose='通用', top_n=10,
                          chart_data=None, xishen=None):
    """Find auspicious dates over a date range."""
    effective_xishen = _resolve_xishen(chart_data, xishen)
    results = []
    d = start_date
    while d <= end_date:
        results.append(
            _evaluate_single_date(
                d,
                purpose,
                chart_data=chart_data,
                xishen_elements=effective_xishen,
            )
        )
        d += timedelta(days=1)

    results.sort(key=lambda x: (-x['score'], x['date']))
    return results[:top_n]


# =============================================================================
# 7. CLI
# =============================================================================

def main():
    ap = argparse.ArgumentParser(description='择日系统 v2.1 — 八字个人化择吉')
    ap.add_argument('--year', type=int, default=2026, help='Target year')
    ap.add_argument('--month', type=int, default=6, help='Target month (1-12)')
    ap.add_argument('--purpose', default='通用',
                    help='Purpose: 结婚/开业/搬家/出行/订婚/签约/入学/诉讼/投资')
    ap.add_argument('--range', type=int, default=1, help='Months to search')
    ap.add_argument('--chart', '-c', help='Path to BaZi chart JSON (from bazi_calculator.py)')
    ap.add_argument('--xishen', help='喜用神五行, comma-separated (e.g. "木,火")')
    ap.add_argument('--output', '-o', help='Output JSON file')
    ap.add_argument('--top', type=int, default=5, help='Top N results (default 5)')
    args = ap.parse_args()

    chart_data = None
    xishen = None
    if args.chart:
        with open(args.chart, 'r', encoding='utf-8') as f:
            chart_data = json.load(f)
        if not args.xishen:
            fav, unfav = infer_xishen_from_chart(chart_data)
            xishen = fav
            print(f'[自动推断喜用神: {",".join(fav)} / 忌神: {",".join(unfav)}]')
        else:
            xishen = [x.strip() for x in args.xishen.split(',')]
    elif args.xishen:
        xishen = [x.strip() for x in args.xishen.split(',')]

    if args.range == 1:
        dates = find_good_dates(args.year, args.month, args.purpose,
                                top_n=args.top, chart_data=chart_data, xishen=xishen)
    else:
        start = date(args.year, args.month, 1)
        end_month = args.month + args.range - 1
        end_year = args.year + (end_month - 1) // 12
        end_month = ((end_month - 1) % 12) + 1
        end = date(end_year, end_month, calendar.monthrange(end_year, end_month)[1])
        dates = find_good_dates_range(start, end, args.purpose,
                                      top_n=args.top, chart_data=chart_data, xishen=xishen)

    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            json.dump({'purpose': args.purpose, 'dates': dates}, f,
                      ensure_ascii=False, indent=2)
        print(f'Saved: {args.output}')
    else:
        personalized = '(个人化)' if chart_data else '(通用)'
        print(f'=== {args.purpose}吉日推荐 {personalized} {args.year}年{args.month}月 ===')
        if xishen:
            print(f'喜用神: {",".join(xishen)}')
        if chart_data:
            dm = chart_data.get('day_master', {})
            print(f'日主: {dm.get("gan", "?")}({dm.get("wuxing", "?")})')
        print()
        for i, d in enumerate(dates):
            icon = d.get('level') or ('吉' if d['huangdao'] else '平')
            yi_str = ' '.join(d['yi'][:4]) or '无'
            ji_str = ' '.join(d['ji'][:4]) or '无'
            print(f'{i + 1}. {d["date"]} 周{d["weekday"]} [{icon}] '
                  f'{d["ri_chen"]}日 {d["ri_ganzhi"]} ({d["score"]}分 · {d["chong_sha"]})')
            print(f'   宜: {yi_str}  忌: {ji_str}')
            if d['good_hours']:
                gh = ' / '.join(f'{h["shichen"]}({h["range"]})' for h in d['good_hours'][:2])
                print(f'   吉时: {gh}')
            if d['advice']:
                print(f'   建议: {d["advice"]}')


if __name__ == '__main__':
    main()
