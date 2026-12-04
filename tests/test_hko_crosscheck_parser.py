#!/usr/bin/env python3
"""HKO 在线历书日期核对的解析器契约（e80 证据链的纯文本部分）。

真实 PDF 不随仓库分发（.tmp/hko_cal 是外部抓取物），这里固定 ``pdftotext -layout``
文本层的两种排版契约：

1. 1901–2040 年份：月份行带冒号，如 ``11            : 23``；
2. 2041 起年份：冒号消失，如 ``11            23``；
3. 星期网格表头 ``1 2 3 ... 31`` 不能被误认成月份行；
4. ``MONTH_TERMS`` 必须是 12 个月 × 2 个节气，共 24 个不重复节气名。
"""
import importlib.util
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_spec = importlib.util.spec_from_file_location(
    'crosscheck_hko_online_terms', 'scripts/crosscheck_hko_online_terms.py')
chot = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(chot)

COLON_TEXT = """
        1912 (--)
 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31

1                                 : 7
                                 : 21
2                                  : 5
                                   : 20
3                                 : 6
                                 : 21
4                                  : 5
                                   : 20
5                                  : 6
                                 : 21
6                                  : 6
                                   : 22
7                                  : 7
                                   : 23
8                                  : 8
                                   : 23
9                                  : 8
                                   : 23
10                                 : 9
                                 : 24
11                                 : 8
                                   : 23
12                                 : 7
                                 : 22
"""

NO_COLON_TEXT = """
  2082 ()

 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25 26 27 28 29 30 31

1                                  5
                                  20
2                                   3
                                    18
12                                  6
                                    21
"""


def test_colon_layout_parses_twelve_months():
    months = chot.parse_month_days(COLON_TEXT)
    assert sorted(months) == list(range(1, 13))
    assert all(len(days) == 2 for days in months.values())
    assert months[11] == [8, 23]
    assert months[12] == [7, 22]


def test_header_grid_line_is_not_a_month():
    months = chot.parse_month_days(' 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21\n')
    assert months == {}


def test_no_colon_layout_parses_months():
    months = chot.parse_month_days(NO_COLON_TEXT)
    assert sorted(months) == [1, 2, 12]
    assert months[1] == [5, 20]
    assert months[2] == [3, 18]
    assert months[12] == [6, 21]


def test_empty_text_yields_no_months():
    assert chot.parse_month_days('') == {}
    assert chot.parse_month_days('\f') == {}


def test_month_terms_cover_all_twenty_four_terms_once():
    assert sorted(chot.MONTH_TERMS) == list(range(1, 13))
    names = [name for pair in chot.MONTH_TERMS.values() for name in pair]
    assert len(names) == 24
    assert len(set(names)) == 24
