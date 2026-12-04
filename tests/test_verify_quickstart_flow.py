"""Fault-injected flow contracts; service/storage are isolated test fixtures."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import urllib.parse

import pytest


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def fixture(tmp_path, monkeypatch):
    here = Path(__file__).parent
    root = Path(__file__).resolve().parents[1]
    monkeypatch.setenv('BAZI_DB_PATH', str(tmp_path / 'bazi_data.db'))
    store_path = here / 'data_store.py' if (here / 'data_store.py').is_file() else root / 'data_store.py'
    flow_path = here / 'verify_quickstart_flow.py' if (here / 'verify_quickstart_flow.py').is_file() else root / 'scripts/verify_quickstart_flow.py'
    store = load(store_path, 'flow_store_fixture')
    flow = load(flow_path, 'flow_under_test')
    monkeypatch.setattr(flow, 'documented_endpoints', lambda: set(flow.EXERCISED))
    flow._record('GET', 'http://127.0.0.1/api/health', 200)
    return flow, store, tmp_path


def install_routes(flow, store, root, monkeypatch, fault=''):
    serial = 0
    session = {'active': False, 'cookie': 'bazi_session=fixture'}
    flow.AUTH_HEADERS.clear()
    flow.AUTH_HEADERS['Authorization'] = 'Bearer fixture-token'
    def request_json(method, url, payload=None, timeout=20):
        nonlocal serial
        path = urllib.parse.urlsplit(url).path
        parts = path.strip('/').split('/')
        status = 200
        if method == 'POST' and path == '/api/chart':
            serial += 1
            cid = f'chart-{serial}'
            pillars = {'year': {'gan': '甲'}}
            store.save_chart(cid, 'fixture', payload, {'four_pillars': pillars})
            body = {'chart_id': cid, 'four_pillars': pillars}
        elif path == '/api/chart/candidates':
            body = {'count': 13}
        elif path == '/api/auth/status':
            body = {'auth_required': True,
                    'authenticated': session['active'] and flow.AUTH_HEADERS.get('Cookie') == session['cookie']}
        elif path == '/api/auth/login':
            status = 200 if (payload or {}).get('key') not in (None, '', 'wrong-key') else 401
            session['active'] = status == 200
            body = {'ok': True, 'expires_in': 60} if status == 200 else {'detail': '凭据无效'}
        elif path == '/api/auth/logout':
            session['active'] = False if fault != 'logout_noop' else session['active']
            body = {'ok': True}
        elif path == '/api/charts':
            if 'Cookie' in flow.AUTH_HEADERS:
                valid = session['active'] and flow.AUTH_HEADERS['Cookie'] == session['cookie']
                status, body = (200, store.list_charts()) if valid else (401, {'detail': '需要有效的 API Key 或登录会话。'})
            else:
                body = store.list_charts()
            if 'Cookie' not in flow.AUTH_HEADERS and not body and fault == 'bad_list':
                body = {'database_error': 'not a chart list'}
        elif len(parts) == 4 and parts[1] == 'charts' and parts[3] == 'data':
            body = store.get_chart(parts[2])
            status = 200 if body else 404
        elif method == 'POST' and path == '/api/charts/save':
            store.save_chart(payload['chart_id'], payload['name'], payload['birth_info'], payload['chart_data'])
            body = {'status': 'ok'}
        elif len(parts) in (4, 5) and parts[1] == 'charts' and parts[3] == 'versions':
            chart = store.get_chart(parts[2])
            if not chart:
                status, body = 404, {'detail': 'Chart not found'}
            elif len(parts) == 5 and parts[4].isdigit():
                row = store.get_chart_version(parts[2], int(parts[4]))
                if row:
                    body = dict(row)
                    body['is_current'] = int(row['version']) == int(chart.get('version') or 1)
                else:
                    status, body = 404, {'detail': 'Chart version not found'}
            else:
                current = int(chart.get('version') or 1)
                body = {'chart_id': parts[2], 'current_version': current, 'versions': [
                    {'version': int(r['version']), 'name': r.get('name'),
                     'content_hash': (r.get('content_hash') or '')[:12],
                     'is_current': int(r['version']) == current}
                    for r in store.list_chart_versions(parts[2], limit=50)]}
        elif len(parts) == 3 and parts[1] == 'archives':
            body = store.get_archive(parts[2])
            status = 200 if body else 404
            if body and fault == 'archive_cross_chart':
                body = {**body, 'chart_id': 'someone-else'}
        elif len(parts) == 4 and parts[1] == 'charts' and parts[3] == 'export':
            body = ({'export_version': None, 'chart': None} if fault == 'empty_export'
                    else store.export_chart_bundle(parts[2]))
        elif method == 'DELETE' and parts[1] == 'charts':
            if fault != 'delete_noop':
                store.delete_chart(parts[2])
            body = {'ok': True}
        elif path == '/api/admin/backup':
            body = store.backup_to(payload['path'])
        elif path == '/api/admin/restore':
            if fault == 'restore_noop':
                pre = root / 'no-op-pre.db'
                store.backup_to(str(pre))
                body = {'status': 'ok', 'pre_restore_backup': str(pre)}
            else:
                body = {'status': 'ok', **store.restore_from(payload['path'])}
        elif path == '/api/admin/audit':
            body = [] if fault == 'audit_noop' else store.list_audit_log()
        elif method == 'POST' and path == '/api/clients':
            body = {'id': 'not-persisted'} if fault == 'create_noop' else store.create_client(payload)
        elif len(parts) == 5 and parts[1] == 'clients':
            if fault != 'link_noop':
                store.link_client_chart(parts[2], parts[4])
            body = {'ok': True}
        elif method == 'DELETE' and parts[1] == 'clients':
            store.delete_client(parts[2])
            body = {'ok': True}
        elif method == 'GET' and parts[1] == 'clients':
            body = store.get_client(parts[2])
            status = 200 if body else 404
        else:
            raise AssertionError((method, path))
        if not (fault == 'missing_restore_trace' and path == '/api/admin/restore'):
            flow._record(method, url, status)
        return status, body
    def request_raw(method, url, timeout=20, payload=None):
        if urllib.parse.urlsplit(url).path == '/api/auth/login':
            status = 200 if (payload or {}).get('key') not in (None, '', 'wrong-key') else 401
            session['active'] = status == 200
            headers = {'Set-Cookie': f"{session['cookie']}; HttpOnly; Path=/"} if status == 200 else {}
            flow._record(method, url, status)
            return status, headers, json.dumps({'ok': status == 200}).encode('utf-8')
        if url.endswith('/'):
            body, headers = b'<html>fixture</html>', {}
        else:
            path = root / 'download-source.db'
            backup = store.backup_to(str(path))
            body, headers = path.read_bytes(), {'X-Backup-Sha256': backup['sha256']}
            if fault == 'bad_download':
                body = b'not sqlite'
        flow._record(method, url, 200)
        return 200, headers, body
    monkeypatch.setattr(flow, 'request_json', request_json)
    monkeypatch.setattr(flow, 'request_raw', request_raw)


def test_honest_flow_proves_mutation_restore_export_and_unlink(fixture, monkeypatch):
    flow, store, root = fixture
    install_routes(flow, store, root, monkeypatch)
    steps = []
    flow.exercise_flow('http://127.0.0.1', root, steps.append)
    assert 'restore baseline / remove sentinel / inspect pre-restore copy' in steps
    assert store.list_charts() == []
    assert any(r['template'] == '/api/admin/restore' for r in flow.REQUEST_TRACE)


@pytest.mark.parametrize('fault', ['restore_noop', 'delete_noop', 'bad_list', 'empty_export',
                                  'bad_download', 'create_noop', 'missing_restore_trace', 'link_noop', 'audit_noop',
                                  'logout_noop', 'archive_cross_chart'])
def test_real_flow_rejects_previously_green_faults(fixture, monkeypatch, fault):
    flow, store, root = fixture
    install_routes(flow, store, root, monkeypatch, fault)
    with pytest.raises((AssertionError, ValueError, KeyError)):
        flow.exercise_flow('http://127.0.0.1', root, lambda _: None)



def _contract_module():
    here = Path(__file__).parent
    path = here / 'verify_quickstart_flow.py'
    if not path.is_file():
        path = Path(__file__).resolve().parents[1] / 'scripts/verify_quickstart_flow.py'
    return load(path, 'planned_flow_contract')


def test_endpoint_regex_extracts_method_and_path():
    flow = _contract_module()
    hits = flow.DOC_ENDPOINT_RE.findall('用 `POST /api/chart` 建盘，再用 `GET /api/charts/{chart_id}/data` 取数据')
    assert hits == [('POST', '/api/chart'), ('GET', '/api/charts/{chart_id}/data')]


def test_gap_detection_reports_missing_endpoint(monkeypatch):
    flow = _contract_module()
    monkeypatch.setattr(flow, 'documented_endpoints', lambda: {('GET', '/api/chart'), ('GET', '/api/nope')})
    assert flow.doc_script_gaps([('GET', '/api/chart')]) == ['GET /api/nope']


def test_documented_endpoints_are_all_exercised():
    flow = _contract_module()
    gaps = flow.doc_script_gaps(flow.EXERCISED)
    assert gaps == [], f'docs/user 提到但 EXERCISED 未覆盖：{gaps}'


def test_current_documented_endpoints_have_planned_actions():
    flow = _contract_module()
    assert flow.documented_endpoints() <= set(flow.EXERCISED)


def test_script_covers_core_documented_flows():
    flow = _contract_module()
    core = {('POST', '/api/chart'), ('GET', '/api/charts'), ('GET', '/api/charts/{chart_id}/data'),
            ('GET', '/api/charts/{chart_id}/export'), ('POST', '/api/admin/backup'),
            ('POST', '/api/admin/restore'), ('GET', '/api/admin/audit'),
            ('GET', '/api/auth/status'), ('POST', '/api/auth/login'), ('POST', '/api/auth/logout')}
    assert not core - set(flow.EXERCISED), f'核心文档流程未在 EXERCISED 中声明：{sorted(core - set(flow.EXERCISED))}'


def test_endpoint_obligation_uses_observed_successful_requests(fixture, monkeypatch):
    flow, store, root = fixture
    install_routes(flow, store, root, monkeypatch)
    flow.exercise_flow('http://127.0.0.1', root, lambda _: None)
    templates = {r['template'] for r in flow.REQUEST_TRACE}
    declared = {template for _, template in flow.EXERCISED}
    assert templates <= declared
    assert '/api/charts/{chart_id}/data' in templates
    assert not any(r['status'] >= 500 for r in flow.REQUEST_TRACE)


def test_as_list_normalizes_shapes():
    flow = _contract_module()
    payload = [{'chart_id': 'a', 'x': 1}]
    assert flow._as_list(payload) is payload


@pytest.mark.parametrize('bad', [None, {'chart_id': 'a'}, [{'id': 'a'}], [{'chart_id': ''}],
                                [{'chart_id': 'a'}, {'chart_id': 'a'}], [{'chart_id': 1}]])
def test_invalid_chart_list_is_never_empty_success(bad):
    flow = _contract_module()
    with pytest.raises(ValueError):
        flow._as_list(bad)
