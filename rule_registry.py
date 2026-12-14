#!/usr/bin/env python3
"""P05 规则登记表：让每条判断可定位到规则身份、来源与适用条件。

规则描述的是"判断怎么得到"，不是"结论是什么"：同一条规则在不同命盘上
可以给出不同结论，因此登记表只固定规则本身（id/书名来源/适用条件/冲突方）。
"""
from __future__ import annotations

RULES_VERSION = 'rules-v1'

RULES_BY_ID = {
    'R-PANPAN-01': {
        'name': '排盘校验',
        'source': '《子平真诠》四柱起例；本仓库 bazi_calculator 计算口径（D01/D09/D10）',
        'applicability': '四柱完整、节气月柱按 UTC+8 时刻切换、23:00 换日；节气交界处月柱存在约 1 天精度边界',
    },
    'R-WANGSHUAI-01': {
        'name': '旺衰',
        'source': '《滴天髓》旺衰篇：得令、得地、得势三参',
        'applicability': '以月令得令为主、通根与党势为辅；月令被冲合或通根被破坏时结论降级为不确定',
    },
    'R-GEJU-01': {
        'name': '格局',
        'source': '《子平真诠》论用神与格局成败',
        'applicability': '月令透干取格；无透干则按本气取格；成格/破格需同时看刑冲合害',
    },
    'R-TIAOHOU-01': {
        'name': '调候',
        'source': '《穷通宝鉴》调候用神',
        'applicability': '按月令寒暖燥湿取用；与扶抑用神冲突时并列保留，不得单方覆盖',
        'conflicts_with': 'R-YONGSHEN-01',
    },
    'R-YONGSHEN-01': {
        'name': '格局用神',
        'source': '《子平真诠》扶抑取用；通关与病药为辅助',
        'applicability': '日主强弱明确时按扶抑取用；日主中和时以通关/病药为先，结论置信度降为低',
        'conflicts_with': 'R-TIAOHOU-01',
    },
    'R-DAYUN-01': {
        'name': '大运',
        'source': '《渊海子平》起运法：三日折一年，顺逆按年干阴阳与性别',
        'applicability': '以出生到相邻节气的实际天数折算起运；节气表覆盖 1899–2101，跨年交界使用缓冲年',
    },
    'R-CAIYUN-01': {
        'name': '财运提示',
        'source': '《子平真诠》财格与身财两停；《滴天髓》身旺任财',
        'applicability': '静态判断，需结合大运流年引动；比劫夺财、财星受冲、财多身弱三类反证均须检查',
    },
}

# 判断名 → 规则 id（auto_analyzer 输出的固定判断集合）
JUDGMENT_RULES = {
    '排盘校验': 'R-PANPAN-01',
    '旺衰': 'R-WANGSHUAI-01',
    '格局': 'R-GEJU-01',
    '调候': 'R-TIAOHOU-01',
    '格局用神': 'R-YONGSHEN-01',
    '大运': 'R-DAYUN-01',
    '财运提示': 'R-CAIYUN-01',
}

# 需要并列保留、禁止单方覆盖的规则对
CONFLICTS = [('R-TIAOHOU-01', 'R-YONGSHEN-01')]


def annotate_judgments(judgments):
    """给每条判断补规则身份，不修改结论文本。"""
    for item in judgments or []:
        rid = JUDGMENT_RULES.get(item.get('name'))
        rule = RULES_BY_ID.get(rid) if rid else None
        if not rule:
            continue
        item['rule_id'] = rid
        item['rule_source'] = rule['source']
        item['applicability'] = rule['applicability']
    return judgments


def conflicting_rules():
    """返回需要并列展示的冲突规则对（供页面/报告标注分歧）。"""
    out = []
    for left, right in CONFLICTS:
        out.append({
            'left': RULES_BY_ID.get(left),
            'right': RULES_BY_ID.get(right),
            'note': '两法结论冲突时并列保留，不得单方覆盖',
        })
    return out


# R-P05-1：提示词分支（主题）→ 适用规则清单登记。
# 口径：主题分支只增加报告板块，不裁剪规则集；冲突对（调候×格局用神）
# 在所有主题下完整保留，不因主题口径掩盖争议。
THEME_RULES = {
    'sihechu': ['R-PANPAN-01', 'R-WANGSHUAI-01', 'R-GEJU-01',
                'R-TIAOHOU-01', 'R-YONGSHEN-01', 'R-DAYUN-01'],
    'career': ['R-PANPAN-01', 'R-WANGSHUAI-01', 'R-GEJU-01',
               'R-TIAOHOU-01', 'R-YONGSHEN-01', 'R-DAYUN-01'],
    'marriage': ['R-PANPAN-01', 'R-WANGSHUAI-01', 'R-GEJU-01',
                 'R-TIAOHOU-01', 'R-YONGSHEN-01', 'R-DAYUN-01'],
    # v1.1（2026-12-12）：prompt_engine 外部修复包新增 wealth/health/deep_report
    # 三个提示词分支；按上口径「只增加报告板块，不裁剪规则集」登记同一全集。
    'wealth': ['R-PANPAN-01', 'R-WANGSHUAI-01', 'R-GEJU-01', 'R-CAIYUN-01',
               'R-TIAOHOU-01', 'R-YONGSHEN-01', 'R-DAYUN-01'],
    'health': ['R-PANPAN-01', 'R-WANGSHUAI-01', 'R-GEJU-01',
               'R-TIAOHOU-01', 'R-YONGSHEN-01', 'R-DAYUN-01'],
    'deep_report': ['R-PANPAN-01', 'R-WANGSHUAI-01', 'R-GEJU-01',
                    'R-TIAOHOU-01', 'R-YONGSHEN-01', 'R-DAYUN-01'],
}


def theme_rule_ids(topic):
    """返回主题适用的规则 id 列表；未知主题回落 sihechu 全集。"""
    return list(THEME_RULES.get(topic, THEME_RULES['sihechu']))
