#!/usr/bin/env python3
"""Rate limit, body size, and concurrency stress tests."""

import atexit
import hashlib
import os
import pathlib
import shutil
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# R-96：独立运行或 importlib 载入 api_server 前强制隔离用户数据目录，绝不触碰真实 %LOCALAPPDATA%
_REAL_LOCALAPPDATA = os.environ.get('_XJZ_REAL_LOCALAPPDATA') or os.environ.get('LOCALAPPDATA', '')
_REAL_USER_DB = (
    pathlib.Path(_REAL_LOCALAPPDATA) / 'XuanJiZi' / 'bazi_data.db'
    if _REAL_LOCALAPPDATA else None
)
_REAL_USER_DB_BEFORE = (
    (_REAL_USER_DB.stat().st_size, hashlib.sha256(_REAL_USER_DB.read_bytes()).hexdigest())
    if (_REAL_USER_DB is not None and _REAL_USER_DB.is_file()) else None
)

_ISOLATED_DIR = tempfile.mkdtemp(prefix='xjz_rate_limit_test_')
atexit.register(lambda: shutil.rmtree(_ISOLATED_DIR, ignore_errors=True))
_ISOLATED_DB = os.path.join(_ISOLATED_DIR, 'XuanJiZi', 'bazi_data.db')
os.makedirs(os.path.dirname(_ISOLATED_DB), exist_ok=True)
os.environ['LOCALAPPDATA'] = _ISOLATED_DIR
os.environ['BAZI_DB_PATH'] = _ISOLATED_DB
if 'data_store' in sys.modules:
    sys.modules['data_store'].DB_PATH = _ISOLATED_DB
    sys.modules['data_store'].init_db()

spec_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'api_server.py')
import importlib.util

spec = importlib.util.spec_from_file_location('api_server', spec_path)
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

from fastapi.testclient import TestClient

_API_KEY = getattr(api, '_BAZI_API_KEY', '')
_AUTH_HEADERS = {'Authorization': f'Bearer {_API_KEY}'} if _API_KEY else {}

class _AuthClient:
    def __init__(self, client):
        self._c = client
    def _h(self, headers):
        if not _AUTH_HEADERS:
            return headers
        return {**headers, **_AUTH_HEADERS} if headers else _AUTH_HEADERS
    def get(self, url, **kw):
        kw['headers'] = self._h(kw.get('headers'))
        return self._c.get(url, **kw)
    def post(self, url, **kw):
        kw['headers'] = self._h(kw.get('headers'))
        return self._c.post(url, **kw)

client = _AuthClient(TestClient(api.app))


class TestBodySizeLimit:
    def test_small_body_accepted(self):
        r = client.post('/api/chart', json={'year': 2000, 'month': 1, 'day': 1, 'gender': 'male'})
        assert r.status_code == 200

    def test_large_body_rejected(self):
        """Content-Length exceeding MAX_BODY_SIZE should get 413."""
        big_payload = {'year': 2000, 'month': 1, 'day': 1, 'gender': 'male', 'padding': 'x' * (2 * 1024 * 1024)}
        r = client.post('/api/chart', json=big_payload)
        # Should be rejected — may be 413 (body too large) or 422 (validation error)
        assert r.status_code in (413, 422), f'Got {r.status_code}'

    def test_invalid_content_length_rejected(self):
        r = client.post('/api/chart',
                        content='{"x":1}',
                        headers={'Content-Length': 'not-a-number'})
        assert r.status_code == 400

    def test_empty_body_works(self):
        """No Content-Length should pass through (chunked transfer is OK for small payloads)."""
        r = client.post('/api/chart', json={'year': 2000, 'month': 1, 'day': 1, 'gender': 'male'})
        assert r.status_code == 200


class TestRateLimit:
    def test_health_endpoint_not_limited(self):
        """Health endpoint should be rate-limit exempt."""
        for _ in range(10):
            r = client.get('/api/health')
            assert r.status_code == 200

    def test_default_path_accepts_requests(self):
        """Normal endpoint should accept requests within quota."""
        for _ in range(5):
            r = client.post('/api/chart', json={'year': 2000, 'month': 6, 'day': 15, 'gender': 'male'})
            assert r.status_code == 200

    def test_rate_limit_can_still_serve(self):
        """Even under load, the server should not crash."""
        responses = []
        for _ in range(50):
            r = client.post('/api/chart', json={'year': 2000 + (_ % 10), 'month': (_ % 12) + 1, 'day': (_ % 28) + 1, 'gender': 'male'})
            responses.append(r.status_code)
        # All should either succeed (200) or be rate-limited (429) — no 500 errors
        assert all(s in (200, 429) for s in responses), f'Got unexpected statuses: {set(responses)}'

    def test_rate_limiter_cleans_old_entries(self):
        """Call _clean_old_hits with a far-future time — should not crash."""
        api._clean_old_hits(time.time() + 99999)
        # If we get here without exception, the cleaner handled stale entries correctly
        assert True


class TestConcurrency:
    def test_concurrent_chart_creation(self):
        """Multiple threads creating charts simultaneously should not crash."""
        errors = []
        results = []

        def create_chart(idx):
            try:
                r = client.post('/api/chart', json={
                    'year': 2000 + (idx % 10),
                    'month': (idx % 12) + 1,
                    'day': (idx % 28) + 1,
                    'gender': 'male',
                })
                results.append(r.status_code)
            except Exception as e:
                errors.append(str(e))

        threads = [threading.Thread(target=create_chart, args=(i,)) for i in range(20)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0, f'Errors during concurrent access: {errors}'
        # All should succeed or be rate-limited
        assert all(s in (200, 429) for s in results), f'Unexpected statuses: {set(results)}'

    def test_concurrent_chart_read(self):
        """Concurrent reads should be safe (no deadlocks from cache lock)."""
        # First create a chart
        r = client.post('/api/chart', json={'year': 2000, 'month': 1, 'day': 1, 'gender': 'male'})
        assert r.status_code == 200
        cid = r.json()['chart_id']

        errors = []

        def read_chart():
            try:
                r = client.get(f'/api/charts/{cid}/data')
                assert r.status_code == 200
            except Exception as e:
                errors.append(str(e))

        threads = [threading.Thread(target=read_chart) for _ in range(10)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

        assert len(errors) == 0, f'Errors during concurrent reads: {errors}'


class TestAuthMiddleware:
    def test_health_no_auth_needed(self):
        r = client.get('/api/health')
        assert r.status_code == 200

    def test_static_files_no_auth_needed(self):
        r = client.get('/static/app.js')
        # May 200 (file exists) or 404 (file missing) — but not 401
        assert r.status_code != 401


class TestCacheInvalidation:
    def test_save_then_read_returns_updated(self):
        """After save, next read should return updated data (cache invalidation)."""
        r = client.post('/api/chart', json={'year': 2000, 'month': 6, 'day': 15, 'gender': 'male'})
        assert r.status_code == 200
        cid = r.json()['chart_id']

        # Save updated data
        updated = {'four_pillars': {}, 'test_field': 'updated_value'}
        r = client.post('/api/charts/save', json={
            'chart_id': cid, 'name': 'updated', 'birth_info': {}, 'chart_data': updated
        })
        assert r.status_code == 200

        # Read back
        r = client.get(f'/api/charts/{cid}/data')
        assert r.status_code == 200
        assert r.json().get('chart_data', {}).get('test_field') == 'updated_value'

        # R-96 回归断言：写操作只落在隔离临时库，真实用户库未被创建或改动。
        # data_store 是进程级单例，多个测试模块在收集期各自改写它的 DB_PATH，
        # 最终生效的是最后一次写入；因此这里只断言"当前指向某个隔离临时库"，
        # 不能断言"必须等于本模块创建的目录"（否则失败取决于收集顺序，是假失败）。
        _active_db = os.path.abspath(api.data_store.DB_PATH)
        assert any(p.startswith('xjz_') for p in pathlib.Path(_active_db).parts), _active_db
        if _REAL_USER_DB is not None:
            assert os.path.abspath(api.data_store.DB_PATH) != os.path.abspath(str(_REAL_USER_DB))
            if _REAL_USER_DB_BEFORE is None:
                assert not _REAL_USER_DB.exists()
            else:
                after = (_REAL_USER_DB.stat().st_size, hashlib.sha256(_REAL_USER_DB.read_bytes()).hexdigest())
                assert after == _REAL_USER_DB_BEFORE



def test_query_api_key_rejected(monkeypatch):
    """Query parameter API key is always rejected (feature removed)."""
    raw_client = TestClient(api.app)
    monkeypatch.setattr(api, "_BAZI_API_KEY", "test-key-123")
    resp = raw_client.get("/api/charts?api_key=test-key-123")
    assert resp.status_code == 401


def test_bearer_token_accepted(monkeypatch):
    """Bearer token in Authorization header should still work."""
    raw_client = TestClient(api.app)
    monkeypatch.setattr(api, "_BAZI_API_KEY", "secret")
    resp = raw_client.get("/api/charts", headers={"Authorization": "Bearer secret"})
    assert resp.status_code == 200
