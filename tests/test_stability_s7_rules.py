#!/usr/bin/env python3
"""S7-2 / S7-3：计算口径（子时规则 / 真太阳时规则 / 历法后端与节气表版本）变化。

义务（goal §8.2 S7）：改出生资料、真太阳时/子时规则、历法后端/节气版本后，必须得到
新的 chart_version 与新的条件身份；旧结果保留，不能在同一 ID 下改写旧内容。

做法：真实走 `/api/chart` → `/api/chat/stream` → `/api/archives/{id}` 链路。口径变化通过
monkeypatch 引擎常量/函数模拟一次「规则/版本升级」（不跨进程、不发真实模型请求，零费用），
断言系统把新口径当作新版本与新条件，同时旧档案、旧 chart_version、旧正文原样可读。
"""
import importlib.util
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

spec = importlib.util.spec_from_file_location('api_server', 'api_server.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

import analysis_conditions
import bazi_calculator
from fastapi.testclient import TestClient
from stub_text import stub_analysis_text

_HEADERS = {'Authorization': f'Bearer {api._BAZI_API_KEY}'} if getattr(api, '_BAZI_API_KEY', '') else {}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(api.data_store, 'DB_PATH', str(tmp_path / 's7_rules.db'))
    api.data_store.init_db()
    api.chart_cache._cache.clear()
    api._ARCHIVE_INFLIGHT.clear()
    monkeypatch.setattr(api, '_stream_claude', _stub())
    return TestClient(api.app)


def _parse_sse(text):
    events = []
    for block in text.split('\n\n'):
        if not block.strip():
            continue
        name = data = None
        for line in block.splitlines():
            if line.startswith('event:'):
                name = line[len('event:'):].strip()
            elif line.startswith('data:'):
                raw = line[len('data:'):].strip()
                try:
                    data = json.loads(raw)
                except json.JSONDecodeError:
                    data = raw
        if name:
            events.append((name, data))
    return events


def _stub():
    def fake_stream(chart, msg, system_prompt=None):
        yield {'type': 'text_delta', 'text': stub_analysis_text(chart)}
        yield {'type': 'message_delta', 'stop_reason': 'end_turn'}
        return
    return fake_stream


def _chart(client, **birth):
    payload = {'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'gender': 'male',
               'location': 'Beijing'}
    payload.update(birth)
    r = client.post('/api/chart', json=payload, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()


def _chat(client, chart_id, message='请分析我的财运'):
    r = client.get('/api/chat/stream', params={
        'chart_id': chart_id, 'message': message,
        'reasoning_mode': 'normal', 'memory_mode': 'none',
    }, headers=_HEADERS)
    assert r.status_code == 200, r.text
    return _parse_sse(r.text)


def _publish(client, chart_id, message='请分析我的财运'):
    done = [d for n, d in _chat(client, chart_id, message) if n == 'done'][0]
    assert done.get('archive_id'), done
    return done


def _detail(client, archive_id):
    r = client.get(f'/api/archives/{archive_id}', headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()


def _row(client, chart_id):
    r = client.get(f'/api/charts/{chart_id}/data', headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()


def _version_chart(client, chart_id, version):
    r = client.get(f'/api/charts/{chart_id}/versions/{version}', headers=_HEADERS)
    assert r.status_code == 200, r.text
    return r.json()


def _day_pillar(chart):
    return chart['four_pillars']['day']


def test_s7_zi_hour_rule_change_bumps_version_and_keeps_old_archive(client, monkeypatch):
    """子时换日规则变化：同出生资料 → 新 chart_version + 新条件身份，旧档案与旧版本不动。"""
    birth = {'year': 1993, 'month': 7, 'day': 15, 'hour': 23, 'minute': 30,
             'location': 'Beijing'}
    chart1 = _chart(client, **birth)
    chart_id = chart1['chart_id']
    day1 = _day_pillar(chart1)
    published1 = _publish(client, chart_id)
    archive1 = published1['archive_id']
    detail1 = _detail(client, archive1)
    assert detail1['chart_version'] == 1
    assert detail1['status'] == 'published'
    assert detail1['condition_factors']['B_calc_profile']['profile'] == analysis_conditions.CALC_PROFILE
    key1 = detail1['condition_key']
    narrative1 = detail1['narrative_text']
    assert narrative1

    # 模拟一次「子时规则由 23:00 换日改为不换日」的引擎升级
    monkeypatch.setattr(bazi_calculator, 'ZI_HOUR_SWITCH_HOUR', 24)
    new_profile = 'iztro-py-0.3.5|zi-hour-00:00|jie-qi-table-1899-2101'
    monkeypatch.setattr(analysis_conditions, 'CALC_PROFILE', new_profile)
    api.chart_cache._cache.clear()

    chart2 = _chart(client, **birth)
    assert chart2['chart_id'] == chart_id          # 同一出生身份，不是新命主
    day2 = _day_pillar(chart2)
    assert (day2.get('gan'), day2.get('zhi')) != (day1.get('gan'), day1.get('zhi')), \
        '换日规则改变后日柱必须不同，否则本用例没有证明力'

    row = _row(client, chart_id)
    assert row['version'] == 2                     # 新口径 → 新 chart_version
    v1 = _version_chart(client, chart_id, 1)
    assert v1['chart_data']['four_pillars']['day'] == day1   # 旧版本不可变
    versions = client.get(f'/api/charts/{chart_id}/versions', headers=_HEADERS).json()
    assert [item['version'] for item in versions['versions']] == [2, 1]

    published2 = _publish(client, chart_id)
    assert published2['reused'] is False
    archive2 = published2['archive_id']
    assert archive2 != archive1
    detail2 = _detail(client, archive2)
    assert detail2['chart_version'] == 2
    assert detail2['condition_key'] != key1
    assert detail2['condition_factors']['B_calc_profile']['profile'] == new_profile
    assert detail2['narrative_text'] != narrative1  # 日主因换日而变，正文随盘变

    # 旧结果保留：旧档案仍是 v1、旧条件、旧正文，且可继续回读
    old = _detail(client, archive1)
    assert old['chart_version'] == 1
    assert old['condition_key'] == key1
    assert old['narrative_text'] == narrative1
    assert old['status'] == 'published'
    assert _version_chart(client, chart_id, 1)['chart_data']['four_pillars']['day'] == day1


def test_s7_true_solar_rule_change_bumps_version_and_keeps_old_archive(client, monkeypatch):
    """真太阳时校正规则变化：同一民用出生时间 → 校正结果变、新版本、新条件身份。"""
    birth = {'year': 1993, 'month': 7, 'day': 15, 'hour': 14, 'minute': 0,
             'location': '拉萨'}
    chart1 = _chart(client, **birth)
    chart_id = chart1['chart_id']
    solar1 = chart1['true_solar_info']
    assert solar1['method'] == 'longitude_correction' and solar1['correction'] == 'applied'
    assert solar1['adjustment_minutes'] != 0
    hour1 = chart1['four_pillars']['hour']
    published1 = _publish(client, chart_id)
    archive1 = published1['archive_id']
    detail1 = _detail(client, archive1)
    key1 = detail1['condition_key']
    assert detail1['chart_version'] == 1

    # 模拟一次「真太阳时校正规则升级」：新算法对同一输入不再做经度校正
    def _no_correction(hour, minute, location_str, birth_month, input_timezone_offset=None):
        return hour, minute, 0, 'no_correction', 0

    monkeypatch.setattr(bazi_calculator, 'calculate_true_solar_time', _no_correction)
    api.chart_cache._cache.clear()

    chart2 = _chart(client, **birth)
    assert chart2['chart_id'] == chart_id
    solar2 = chart2['true_solar_info']
    assert solar2['adjustment_minutes'] == 0
    assert solar2['method'] == 'no_correction'
    assert solar2['correction'] == 'unavailable'
    assert solar2['adjusted_time'] != solar1['adjusted_time']
    hour2 = chart2['four_pillars']['hour']
    assert (hour2.get('gan'), hour2.get('zhi')) != (hour1.get('gan'), hour1.get('zhi')), \
        '拉萨 14:00 在两种校正规则下时辰应不同，否则本用例没有证明力'

    assert _row(client, chart_id)['version'] == 2
    assert _version_chart(client, chart_id, 1)['chart_data']['true_solar_info'] == solar1

    published2 = _publish(client, chart_id)
    assert published2['reused'] is False
    detail2 = _detail(client, published2['archive_id'])
    assert detail2['chart_version'] == 2
    assert detail2['condition_key'] != key1
    assert detail2['condition_factors']['C_chart_content']['chart_sha256'] != \
        detail1['condition_factors']['C_chart_content']['chart_sha256']

    old = _detail(client, archive1)
    assert old['chart_version'] == 1
    assert old['condition_key'] == key1
    assert old['narrative_text'] == detail1['narrative_text']
    assert old['status'] == 'published'


def test_s7_calendar_backend_version_change_bumps_version_and_identity(client, monkeypatch):
    """历法后端/节气表版本升级：柱不变但口径身份变 → 新 chart_version + 新条件身份。"""
    birth = {'year': 1990, 'month': 6, 'day': 1, 'hour': 10, 'minute': 0,
             'location': 'Beijing'}
    chart1 = _chart(client, **birth)
    chart_id = chart1['chart_id']
    assert chart1['calc_version'] == bazi_calculator.CALC_VERSION
    pillars1 = chart1['four_pillars']
    published1 = _publish(client, chart_id)
    archive1 = published1['archive_id']
    detail1 = _detail(client, archive1)
    key1 = detail1['condition_key']
    assert detail1['chart_version'] == 1
    profile1 = detail1['condition_factors']['B_calc_profile']['profile']

    # 模拟一次历法后端 + 节气表版本升级（柱法不变，只换版本身份）
    monkeypatch.setattr(bazi_calculator, 'CALC_VERSION', 'chart-core-2026.11-test')
    monkeypatch.setattr(bazi_calculator, 'LUNAR_BACKEND', 'iztro_py==0.3.6-test')
    new_profile = 'iztro-py-0.3.6|zi-hour-23:00|jie-qi-table-1899-2102'
    monkeypatch.setattr(analysis_conditions, 'CALC_PROFILE', new_profile)
    api.chart_cache._cache.clear()

    chart2 = _chart(client, **birth)
    assert chart2['chart_id'] == chart_id
    assert chart2['four_pillars'] == pillars1          # 柱法未变
    assert chart2['calc_version'] == 'chart-core-2026.11-test'
    assert chart2['lunar_backend'] == 'iztro_py==0.3.6-test'
    assert _row(client, chart_id)['version'] == 2      # 口径身份进 chart 内容 → 新版本
    assert _version_chart(client, chart_id, 1)['chart_data']['calc_version'] == \
        chart1['calc_version']

    published2 = _publish(client, chart_id)
    assert published2['reused'] is False
    detail2 = _detail(client, published2['archive_id'])
    assert detail2['chart_version'] == 2
    assert detail2['condition_key'] != key1
    assert detail2['condition_factors']['B_calc_profile']['profile'] == new_profile
    assert detail2['condition_factors']['C_chart_content']['chart_sha256'] != \
        detail1['condition_factors']['C_chart_content']['chart_sha256']

    old = _detail(client, archive1)
    assert old['chart_version'] == 1
    assert old['condition_key'] == key1
    assert old['condition_factors']['B_calc_profile']['profile'] == profile1
    assert old['narrative_text'] == detail1['narrative_text']
    assert old['status'] == 'published'
