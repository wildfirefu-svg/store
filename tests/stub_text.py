"""确定性模型桩文本。

P07 校验层要求候选只能解释已校验的基础判断，因此桩文本必须与传入命盘一致，
不能写死某个日主（否则 app.spec/档案链路测试会因为"捏造日主"被正确拒绝）。
"""

from __future__ import annotations


def stub_analysis_text(chart) -> str:
    day = ((chart or {}).get('four_pillars') or {}).get('day') or {}
    gan = day.get('gan') or '庚'
    wuxing = day.get('gan_wuxing') or '金'
    return (
        f'核心判断：日主{gan}{wuxing}。依据：月令得令、得地得势支撑上述解释。'
        '反证据：日支官星与格局存在一定约束。以上为解释性说明，不改变基础判断。'
    )
