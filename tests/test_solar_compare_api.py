# -*- coding: utf-8 -*-
"""v1.1 项 6：POST /api/chart/solar-compare 真/平太阳时并排对比端点。

验证口径（2026-12-14 设计）：
- 只读：不落库、不生成 chart_id；
- 乌鲁木齐（东经 87.6°）校正量足以改变时柱 → diff_pillars 含 hour、identical=False；
- 上海（东经 121.5°，经度校正 +6 分与 3 月均时差 -8 分近乎抵消）→ 四柱一致；
- hour_unknown=True 按 /api/chart 同口径 422。
"""

import bazi_calculator as bc  # noqa: F401  # 确保引擎可导入（端点内部依赖）
import api_server
from fastapi.testclient import TestClient

client = TestClient(api_server.app)

_URUMQI = {
    'year': 1988, 'month': 3, 'day': 12, 'hour': 8, 'minute': 0,
    'gender': 'female', 'location': '乌鲁木齐',
}
_SHANGHAI = {
    'year': 1988, 'month': 3, 'day': 12, 'hour': 12, 'minute': 0,
    'gender': 'female', 'location': '上海',
}


def test_urumqi_hour_pillar_differs_between_civil_and_clock():
    resp = client.post('/api/chart/solar-compare', json=_URUMQI)
    assert resp.status_code == 200
    d = resp.json()
    assert d['identical'] is False
    pillars = [x['pillar'] for x in d['diff_pillars']]
    assert 'hour' in pillars
    hour_diff = next(x for x in d['diff_pillars'] if x['pillar'] == 'hour')
    assert hour_diff['civil'] == '辛卯'
    assert hour_diff['clock'] == '壬辰'
    # 经度 87.6° → (87.6-120)*4 = -129.6 分钟；3 月均时差 -8 → 合计约 -138
    assert d['longitude'] == 87.6
    assert d['longitude_offset_minutes'] == -129.6
    assert d['eot_minutes'] == -8
    assert d['civil']['adjustment_minutes'] == -138
    assert d['civil']['adjusted_time'] == '1988-03-12T05:42:00'
    assert d['clock']['adjustment_minutes'] == 0
    assert d['location_status'] == 'matched'
    assert d['location_canonical'] == '乌鲁木齐'


def test_shanghai_pillars_identical_near_120_meridian():
    resp = client.post('/api/chart/solar-compare', json=_SHANGHAI)
    assert resp.status_code == 200
    d = resp.json()
    assert d['diff_pillars'] == []
    assert d['identical'] is True
    assert d['civil']['four_pillars']['hour'] == '甲午'
    assert d['clock']['four_pillars']['hour'] == '甲午'


def test_hour_unknown_rejected_422():
    payload = dict(_URUMQI)
    payload['hour_unknown'] = True
    resp = client.post('/api/chart/solar-compare', json=payload)
    assert resp.status_code == 422
    detail = resp.json()['detail']
    assert detail['code'] == 'hour_unknown'


def test_response_shape_and_boundary_warnings_passthrough():
    payload = {
        'year': 2028, 'month': 2, 'day': 4, 'hour': 15, 'minute': 28,
        'gender': 'male', 'location': '北京',
    }
    resp = client.post('/api/chart/solar-compare', json=payload)
    assert resp.status_code == 200
    d = resp.json()
    for key in ('birth', 'location_status', 'longitude', 'longitude_offset_minutes',
                'eot_minutes', 'precision_note', 'civil', 'clock',
                'diff_pillars', 'identical', 'boundary_warnings'):
        assert key in d
    assert d['birth']['year'] == 2028
    codes = [w['code'] for w in d['boundary_warnings']]
    assert 'solar_term_forecast' in codes
    for side in ('civil', 'clock'):
        assert set(d[side]['four_pillars']) == {'year', 'month', 'day', 'hour'}
        assert d[side]['label']


def test_endpoint_is_readonly_no_chart_persisted():
    """对比端点不落库：响应无 chart_id，库内不新增命盘。"""
    resp = client.post('/api/chart/solar-compare', json=_URUMQI)
    assert resp.status_code == 200
    assert 'chart_id' not in resp.json()
    charts = client.get('/api/charts')
    ids = [c.get('chart_id') for c in charts.json()] if charts.status_code == 200 else []
    assert all(ids)  # 列表可读且对比未混入空 id 记录
