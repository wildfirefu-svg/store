"""R-59：地名写法必须落到同一地点，回执必须说清「匹配到什么、精度多少」。

裁定依据：2026-11-26 Codex 裁定（docs/acceptance/software-delivery/r13-2026-10-22/
2026-11-26-codex-e541-adjudication.md）——
- 统一已知别名：英文/拼音写法与中文城市名解析到同一经度；
- 回执显示经度、时区、来源与精度限制；
- `location_matched` 只在真正命中城市经度时为真；
- 保留「未提供地点」与「指定了城市」的区别。

背景（e529/e530 实测）：「Beijing」以前命不中城市经度表，退回 120°E 兜底
（四月 +2 分），而「北京」按 116.4°E 校正（四月 −12 分），差 14–16 分钟；
1951-04-05 23:00 男的日柱与时柱都会因此翻盘。
"""
from __future__ import annotations

import importlib.util

import pytest

import bazi_calculator as bc

BOUNDARY = dict(year=1951, month=4, day=5, hour=23, minute=0, gender='male')


def _info(**kw):
    args = {**BOUNDARY, **kw}
    return bc.compute_chart(**args)['true_solar_info']


def _pillars(**kw):
    args = {**BOUNDARY, **kw}
    fp = bc.compute_chart(**args)['four_pillars']
    return (fp['day']['gan'] + fp['day']['zhi'], fp['hour']['gan'] + fp['hour']['zhi'])


def _api_client():
    spec = importlib.util.spec_from_file_location('api_server_location_alias', 'api_server.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    from fastapi.testclient import TestClient
    headers = {}
    key = getattr(mod, '_BAZI_API_KEY', '')
    if key:
        headers['Authorization'] = f'Bearer {key}'
    return TestClient(mod.app), headers


# ── 引擎层：别名归一 ────────────────────────────────────────────────────

@pytest.mark.parametrize('alias', ['Beijing', 'beijing', 'BEIJING', 'Beijing, China', '北京'])
def test_known_alias_resolves_to_same_longitude(alias):
    longitude, source, tz = bc._find_location_info(alias)
    assert source == 'chinese_city'
    assert longitude == pytest.approx(116.4)
    assert tz == 8


@pytest.mark.parametrize('alias', ["Xi'an", 'xian', 'XIAN'])
def test_pinyin_alias_resolves_to_xian(alias):
    longitude, source, tz = bc._find_location_info(alias)
    assert source == 'chinese_city'
    assert longitude == pytest.approx(108.9)
    assert tz == 8


def test_alias_and_chinese_name_give_identical_chart():
    """别名统一的核心断言：写法不同，盘必须完全相同。"""
    assert _pillars(location='北京') == _pillars(location='Beijing')
    assert _info(location='北京')['adjustment_minutes'] == _info(location='Beijing')['adjustment_minutes']


def test_alias_fix_actually_changes_boundary_case():
    """钉住历史缺陷：修前 Beijing 走兜底，日柱/时柱与北京不同；修后必须相同。"""
    assert _pillars(location='北京') == ('乙亥', '丁亥')
    assert _pillars(location='Beijing') == ('乙亥', '丁亥')


def test_unknown_location_is_not_matched():
    longitude, source, tz = bc._find_location_info('Atlantis')
    assert (longitude, source, tz) == (None, None, None)
    info = _info(location='Atlantis')
    assert info['location_status'] == 'unrecognized'
    assert info['location_matched'] is False
    assert info['longitude'] is None


def test_missing_location_stays_distinct_from_beijing():
    """未提供地点 ≠ 提供北京：状态不同、经度为空、行为保持 120°E 兜底。"""
    info = _info(location=None)
    assert info['location_status'] == 'not_provided'
    assert info['location_input'] is None
    assert info['longitude'] is None
    assert info['location_matched'] is False
    # 未提供地点仍走 120°E + 均时差（数值与修前一致），只是状态不再冒充「已匹配」
    assert info['method'] == 'longitude_correction'
    assert info['adjustment_minutes'] == 2
    assert _pillars(location=None) != _pillars(location='北京')


def test_receipt_reports_longitude_timezone_source_and_precision():
    info = _info(location='Beijing')
    assert info['location_status'] == 'matched'
    assert info['location_source'] == 'chinese_city'
    assert info['location_canonical'] == '北京'
    assert info['longitude'] == pytest.approx(116.4)
    assert info['tz_offset'] == 8
    assert '误差' in info['precision_note']


def test_timezone_only_match_is_not_a_city_match():
    """只匹配到国家时区（如 Malaysia）时，location_matched 必须为假。"""
    longitude, source, _tz = bc._find_location_info('Malaysia')
    info = _info(location='Malaysia')
    if longitude is None:
        assert source == 'country_fallback'
        assert info['location_status'] == 'timezone_only'
        assert info['location_matched'] is False


# ── API 层：契约回执 ────────────────────────────────────────────────────

def test_api_omitted_location_is_reported_as_not_provided():
    client, headers = _api_client()
    r = client.post('/api/chart', json=dict(year=1990, month=5, day=17, hour=9,
                                           minute=0, gender='male'), headers=headers)
    assert r.status_code == 200
    info = r.json()['true_solar_info']
    assert info['location_status'] == 'not_provided'
    assert info['location_matched'] is False


def test_api_english_city_name_is_matched():
    client, headers = _api_client()
    r = client.post('/api/chart', json=dict(year=1990, month=5, day=17, hour=9,
                                           minute=0, gender='male', location='Beijing'),
                    headers=headers)
    assert r.status_code == 200
    info = r.json()['true_solar_info']
    assert info['location_status'] == 'matched'
    assert info['longitude'] == pytest.approx(116.4)
    assert info['location_matched'] is True


def test_api_solar_time_endpoint_still_accepts_missing_location():
    """`/api/solar-time` 不要求性别也不要求地点，本次不得顺手收紧。"""
    client, headers = _api_client()
    r = client.post('/api/solar-time', json=dict(year=1990, month=5, day=17,
                                                hour=9, minute=0), headers=headers)
    assert r.status_code == 200
    body = r.json()
    assert body['location_status'] == 'not_provided'
    assert body['longitude'] is None
    assert body['location_matched'] is False


def test_api_solar_time_receipt_reports_matched_longitude():
    client, headers = _api_client()
    r = client.post('/api/solar-time', json=dict(year=1990, month=5, day=17, hour=9,
                                                minute=0, location='Beijing'), headers=headers)
    body = r.json()
    assert body['location_status'] == 'matched'
    assert body['longitude'] == pytest.approx(116.4)
    assert body['tz_offset'] == 8
    assert body['location_matched'] is True
