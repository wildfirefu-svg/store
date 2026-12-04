"""D03 时辰未知候选命盘：按真实时辰边界拆分、去重，不生成正式盘。

裁定依据：2026-10-22-mvp-decisions.md D03
- 时辰未知时只展示候选，用户选定后才生成正式分析；
- 候选必须按实际边界拆分并去重，不能用固定张数或区间中点充数；
- 选定后仍须记录不确定区间。

设计：一天按真太阳时划分为 13 个不重叠窗口（早子时 00:00–00:59、丑…亥各 120 分钟、
晚子时 23:00–23:59），每个窗口给一个时间代表值；候选盘用「民用钟表时间」输入
（与用户后续选定同一口径），并回传对应的民用窗口便于 UI 展示。
"""
from __future__ import annotations

import pytest

import bazi_calculator as bc

BASE = dict(year=2000, month=1, day=15, gender='male', location='Beijing')


def _cands(**kw):
    args = {**BASE, **kw}
    return bc.enumerate_hour_candidates(**args)


def test_thirteen_windows_cover_whole_day():
    cands = _cands()
    assert len(cands) == 13
    # 真太阳时窗口必须无缝覆盖 00:00–23:59，无重叠
    assert cands[0]['solar_window']['start'] == '00:00'
    assert cands[-1]['solar_window']['end'] == '23:59'
    for prev, nxt in zip(cands, cands[1:]):
        assert prev['solar_window']['end'] == nxt['solar_window']['start_minus_one']


def test_window_branches_and_zi_hour_split():
    cands = _cands()
    zhis = [c['zhi'] for c in cands]
    assert zhis[0] == '子' and zhis[-1] == '子'
    assert zhis[1:-1] == list('丑寅卯辰巳午未申酉戌亥')
    # D10：早子时用当日日柱，晚子时用次日日柱
    early, late = cands[0], cands[-1]
    assert early['four_pillars']['day'] != late['four_pillars']['day']


def test_representative_inside_window():
    for c in _cands():
        sw = c['solar_window']
        rep = c['representative']
        assert sw['start'] <= f"{rep['hour']:02d}:{rep['minute']:02d}" <= sw['end']


def test_candidate_chart_round_trips_to_civil_input():
    """候选盘必须与用户按「候选给出的民用日期+时刻」走普通接口得到的盘一致。"""
    import datetime as _dt
    for c in _cands(location='马来西亚'):
        rep = c['representative']
        d = _dt.date.fromisoformat(rep['civil_date'])
        chart = bc.compute_chart(d.year, d.month, d.day,
                                 rep['hour'], rep['minute'], BASE['gender'],
                                 '马来西亚', time_basis='civil')
        assert chart['four_pillars'] == c['four_pillars']


def test_candidates_are_deduplicated():
    cands = _cands()
    sigs = [(c['four_pillars']['year']['gan'], c['four_pillars']['year']['zhi'],
             c['four_pillars']['month']['gan'], c['four_pillars']['month']['zhi'],
             c['four_pillars']['day']['gan'], c['four_pillars']['day']['zhi'],
             c['four_pillars']['hour']['gan'], c['four_pillars']['hour']['zhi'])
            for c in cands]
    assert len(sigs) == len(set(sigs))


def test_unknown_hour_input_rejected_by_formal_chart_endpoint():
    """未选定时辰不得生成正式盘：BirthInfo 显式 hour_unknown → 422。"""
    import importlib.util
    from fastapi.testclient import TestClient
    spec = importlib.util.spec_from_file_location('api_server_hour_cand', 'api_server.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    client = TestClient(mod.app)
    headers = {}
    key = getattr(mod, '_BAZI_API_KEY', '')
    if key:
        headers['Authorization'] = f'Bearer {key}'
    r = client.post('/api/chart', json={'year': 2000, 'month': 1, 'day': 15,
                                       'gender': 'male', 'location': 'Beijing',
                                       'hour_unknown': True}, headers=headers)
    assert r.status_code == 422
    r2 = client.post('/api/chart/candidates', json={'year': 2000, 'month': 1, 'day': 15,
                                                   'gender': 'male', 'location': 'Beijing',
                                                   'hour_unknown': True}, headers=headers)
    assert r2.status_code == 200
    body = r2.json()
    assert body['count'] == 13
    assert len(body['candidates']) == 13
