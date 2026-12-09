#!/usr/bin/env python3
import atexit
import importlib.util
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# R-96：隔离临时数据目录，防止直接运行写进真实 %LOCALAPPDATA%
_ISOLATED_DIR = tempfile.mkdtemp(prefix='xjz_viz_api_test_')
atexit.register(lambda: shutil.rmtree(_ISOLATED_DIR, ignore_errors=True))
_ISOLATED_DB = os.path.join(_ISOLATED_DIR, 'XuanJiZi', 'bazi_data.db')
os.makedirs(os.path.dirname(_ISOLATED_DB), exist_ok=True)
os.environ['LOCALAPPDATA'] = _ISOLATED_DIR
os.environ['BAZI_DB_PATH'] = _ISOLATED_DB
if 'data_store' in sys.modules:
    sys.modules['data_store'].DB_PATH = _ISOLATED_DB
    sys.modules['data_store'].init_db()

spec = importlib.util.spec_from_file_location('api_server', 'api_server.py')
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

from fastapi.testclient import TestClient

_API_KEY = getattr(api, '_BAZI_API_KEY', '')
_AUTH_HEADERS = {'Authorization': f'Bearer {_API_KEY}'} if _API_KEY else {}


class _AuthClient:
    def __init__(self, client):
        self._c = client

    def get(self, url, **kw):
        if _AUTH_HEADERS:
            kw['headers'] = {**kw.get('headers', {}), **_AUTH_HEADERS}
        return self._c.get(url, **kw)

    def post(self, url, **kw):
        if _AUTH_HEADERS:
            kw['headers'] = {**kw.get('headers', {}), **_AUTH_HEADERS}
        return self._c.post(url, **kw)


client = _AuthClient(TestClient(api.app))


def test_chart_visualization_api_shape():
    r = client.post('/api/chart', json={'year': 1990, 'month': 5, 'day': 12, 'hour': 8, 'gender': 'male'})
    assert r.status_code == 200
    chart_id = r.json()['chart_id']

    r = client.get(f'/api/charts/{chart_id}/visualization')
    assert r.status_code == 200
    data = r.json()

    assert set(['wuxing', 'shishen', 'dayun', 'liunian']).issubset(data.keys())
    assert set(['金', '木', '水', '火', '土']).issubset(data['wuxing'].keys())
    assert isinstance(data['shishen'], dict)
    assert isinstance(data['dayun'], list)
    assert isinstance(data['liunian'], list)
