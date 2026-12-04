"""下界断言：文档里的契约骨架不能因为文档解析失配而静默变空。

e608 的变异审计抓到过这个真空洞——把 `documented_endpoints()` 改成返回空集，
「文档端点必须被真调用」那两条契约测试照样全绿，因为它们是「文档 ⊆ 已演练」的全称命题，
空集天然满足。这里补一条存在性下界：破坏性、鉴权、导出这几类端点必须真的写在 `docs/user`
里并且被快速启动流调用过。
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# 契约骨架：都属于「做错会丢数据、越权或让用户拿到错误文件」的类别，
# 因此不能只靠代码存在，必须写进用户文档并被快速启动流真调用。
CONTRACT_SKELETON = {
    ("POST", "/api/auth/login"),
    ("POST", "/api/auth/logout"),
    ("GET", "/api/auth/status"),
    ("POST", "/api/admin/backup"),
    ("POST", "/api/admin/restore"),
    ("GET", "/api/admin/audit"),
    ("DELETE", "/api/charts/{chart_id}"),
    ("GET", "/api/charts/{chart_id}/export"),
    ("GET", "/api/charts/{chart_id}/versions"),
    ("GET", "/api/charts/{chart_id}/versions/{version}"),
    ("DELETE", "/api/clients/{client_id}"),
    ("GET", "/api/archives/{archive_id}"),
}


def load_flow():
    spec = importlib.util.spec_from_file_location(
        "flow_contract_floor", PROJECT_ROOT / "scripts" / "verify_quickstart_flow.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_documented_endpoints_cover_contract_skeleton():
    flow = load_flow()
    documented = flow.documented_endpoints()
    assert documented, "docs/user 里一个端点都没解析出来——文档解析已失配，契约测试会真空通过"
    missing = sorted(CONTRACT_SKELETON - documented)
    assert not missing, f"契约骨架端点未写进 docs/user：{missing}"


def test_contract_skeleton_is_actually_exercised():
    flow = load_flow()
    exercised = {tuple(item) for item in flow.EXERCISED}
    missing = sorted(CONTRACT_SKELETON - exercised)
    assert not missing, f"契约骨架端点没被快速启动流调用：{missing}"
