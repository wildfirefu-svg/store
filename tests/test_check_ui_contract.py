"""`scripts/check_ui_contract.py` 的隔离测试（e471）。"""

from __future__ import annotations

import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = ROOT / "scripts" / "check_ui_contract.py"

SERVER = '''
from fastapi import FastAPI

app = FastAPI()


@app.get("/api/clients")
def list_clients():
    return {}


@app.post("/api/clients")
def create_client():
    return {}


@app.get("/api/clients/{client_id}")
def get_client(client_id: str):
    return {}


@app.delete("/api/clients/{client_id}")
def delete_client(client_id: str):
    return {}


@app.get("/api/clients/{client_id}/analyses")
def list_analyses(client_id: str):
    return {}


@app.api_route("/api/dual", methods=["GET", "POST"])
def dual():
    return {}
'''


def _gate():
    spec = importlib.util.spec_from_file_location("check_ui_contract_under_test", SPEC)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _root(tmp_path: Path, js: str, html: str = "<html></html>", server: str = SERVER) -> Path:
    root = tmp_path / "repo"
    (root / "static" / "js").mkdir(parents=True)
    (root / "static" / "js" / "app.js").write_text(js, encoding="utf-8")
    (root / "static" / "index.html").write_text(html, encoding="utf-8")
    (root / "api_server.py").write_text(server, encoding="utf-8")
    return root


def test_matching_calls_pass(tmp_path):
    js = """
async function request(url, options = {}) { return fetch(url, options); }
export const a = () => request('/api/clients');
export const b = () => request('/api/clients', { method: 'POST' });
export const c = () => request(`/api/clients/${id}`, { method: 'DELETE' });
export const d = () => request(`/api/clients/${id}`);
"""
    issues, facts = _gate().evaluate(_root(tmp_path, js))
    assert issues == []
    assert facts["calls"] == 4


def test_wrong_method_is_flagged(tmp_path):
    js = "export const a = () => fetch('/api/clients', { method: 'PATCH' });"
    issues, _ = _gate().evaluate(_root(tmp_path, js))
    assert any("PATCH /api/clients" in issue for issue in issues)


def test_unknown_path_is_flagged(tmp_path):
    js = "export const a = () => fetch('/api/nope');"
    issues, _ = _gate().evaluate(_root(tmp_path, js))
    assert any("/api/nope" in issue for issue in issues)


def test_method_does_not_leak_from_next_call(tmp_path):
    """回归：早先用「字面量后 240 字符窗口」找 method，会把下一个函数的 POST 抢过来。"""
    js = """
export function listClientAnalyses(id) {
    return request(`/api/clients/${encodeURIComponent(id)}/analyses`);
}
export function submitFeedback(id, data) {
    return request(`/api/clients/${encodeURIComponent(id)}/analyses`, { method: 'POST' });
}
"""
    issues, _ = _gate().evaluate(_root(tmp_path, js))
    # 第一条是 GET（服务端有），第二条是 POST（服务端没有）→ 只应报一条 POST
    assert [issue for issue in issues if "/analyses" in issue] and len(
        [issue for issue in issues if "/analyses" in issue]
    ) == 1
    assert "POST" in next(issue for issue in issues if "/analyses" in issue)


def test_query_suffix_template_is_not_a_path_segment(tmp_path):
    js = """
const suffix = query.toString() ? `?${query.toString()}` : '';
export const a = () => request(`/api/clients${suffix}`);
"""
    issues, _ = _gate().evaluate(_root(tmp_path, js))
    assert issues == []


def test_api_route_multi_method_accepted(tmp_path):
    js = "export const a = () => fetch('/api/dual', { method: 'POST' });"
    issues, _ = _gate().evaluate(_root(tmp_path, js))
    assert issues == []


def test_prefix_check_is_not_a_call(tmp_path):
    """`url.indexOf('/api/auth/') === 0` 不是调用，不该被当成路由需求。"""
    js = "const isAuth = (url) => url.indexOf('/api/auth/') === 0;\n"
    issues, facts = _gate().evaluate(_root(tmp_path, js))
    assert issues == []
    assert facts["calls"] == 0


def test_missing_asset_is_flagged(tmp_path):
    html = '<link rel="stylesheet" href="/static/css/base.css"><script src="js/app.js"></script>'
    issues, facts = _gate().evaluate(_root(tmp_path, "", html))
    assert any("base.css" in issue for issue in issues)
    assert "js/app.js" not in "".join(issues)  # app.js 存在
    assert facts["missing_assets"] == 1


def test_absolute_asset_resolves_from_web_root(tmp_path):
    root = _root(tmp_path, "", '<script src="/static/js/app.js"></script>')
    issues, _ = _gate().evaluate(root)
    assert issues == []


def test_external_assets_ignored(tmp_path):
    html = (
        '<script src="https://cdn.example.com/x.js"></script>'
        '<a href="#top">x</a><img src="data:image/png;base64,AAA">'
    )
    issues, facts = _gate().evaluate(_root(tmp_path, "", html))
    assert issues == []
    assert facts["missing_assets"] == 0


def test_main_exit_codes(tmp_path, monkeypatch):
    gate = _gate()
    root = _root(tmp_path, "export const a = () => fetch('/api/clients');")
    monkeypatch.setattr("sys.argv", ["gate", "--root", str(root)])
    assert gate.main() == 0
    (root / "static" / "js" / "app.js").write_text(
        "export const a = () => fetch('/api/missing');", encoding="utf-8"
    )
    monkeypatch.setattr("sys.argv", ["gate", "--root", str(root)])
    assert gate.main() == 1
