"""`scripts/check_api_route_inventory.py` 的隔离夹具测试（e462）。"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

MODULE = Path(__file__).resolve().parents[1] / "scripts/check_api_route_inventory.py"

SERVER_SRC = '''\
from fastapi import FastAPI

app = FastAPI()


@app.get("/api/a")
def a():
    return {}


@app.post("/api/b")
def b():
    return {}


@app.api_route("/api/c", methods=["GET", "PUT"])
def c():
    return {}


@app.get("/docs")
def docs():
    return {}


@app.get("/api/d")
def d():
    return {}
'''

FLOW_SRC = '''\
EXERCISED = [("POST", "/api/b")]
'''

DOC_SRC = "调用 `GET /api/a` 取数据。\n"


def load():
    spec = importlib.util.spec_from_file_location("route_inventory", MODULE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build(
    tmp_path: Path,
    rows: str,
    gap_line: str = "- gap: 3",
    documented_line: str = "- documented: 1",
    exercised_line: str = "- exercised: 1",
    scale_line: str = "**规模**：5 条路由 → documented 1 / exercised 1 / gap 3。",
    detail: tuple[str, ...] = ("- `GET /api/c`", "- `PUT /api/c`", "- `GET /api/d`"),
) -> tuple[Path, Path]:
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "scripts").mkdir(exist_ok=True)
    (tmp_path / "docs/user").mkdir(parents=True)
    acc = tmp_path / "docs/acceptance/software-delivery/r13-2026-10-22"
    acc.mkdir(parents=True)
    (tmp_path / "api_server.py").write_text(SERVER_SRC, encoding="utf-8")
    (tmp_path / "scripts/verify_quickstart_flow.py").write_text(FLOW_SRC, encoding="utf-8")
    (tmp_path / "docs/user/readme.md").write_text(DOC_SRC, encoding="utf-8")
    body = [
        "| 方法 | 路径 | 状态 | 依据 |",
        "|---|---|---|---|",
        rows.rstrip("\n"),
        "",
        documented_line,
        exercised_line,
        gap_line,
        "",
        scale_line,
        "",
        "## 未覆盖端点（gap）清单",
        "",
    ]
    body.extend(detail)
    (acc / "api-route-inventory.md").write_text("\n".join(body) + "\n", encoding="utf-8")
    return tmp_path, acc


CONSISTENT_ROWS = (
    "| GET | /api/a | documented | docs/user 反引号端点 |\n"
    "| POST | /api/b | exercised | verify_quickstart_flow.EXERCISED |\n"
    "| GET | /api/c | gap | 两处都没有 |\n"
    "| PUT | /api/c | gap | 两处都没有 |\n"
    "| GET | /api/d | gap | 两处都没有 |\n"
)


def test_consistent_inventory_passes(tmp_path):
    root, acc = build(tmp_path, CONSISTENT_ROWS)
    assert load().evaluate(root, acc) == []


def test_routes_are_extracted_from_decorators_and_api_route(tmp_path):
    root, _ = build(tmp_path, CONSISTENT_ROWS)
    routes = load().server_routes(root)
    assert routes == {("GET", "/api/a"), ("POST", "/api/b"), ("GET", "/api/c"), ("PUT", "/api/c"), ("GET", "/api/d")}
    assert ("GET", "/docs") not in routes, "FastAPI 自带文档页不算产品路由"


def test_route_missing_from_inventory_is_reported(tmp_path):
    rows = CONSISTENT_ROWS.replace("| GET | /api/d |", "")  # /api/d 本来就没写
    root, acc = build(tmp_path, rows)
    issues = load().evaluate(root, acc)
    assert any("代码有路由但清单没写" in i and "/api/d" in i for i in issues), issues


def test_stale_row_is_reported(tmp_path):
    rows = CONSISTENT_ROWS + "| GET | /api/gone | gap | 两处都没有 |\n"
    root, acc = build(tmp_path, rows, "- gap: 3")
    issues = load().evaluate(root, acc)
    assert any("代码里已不存在" in i and "/api/gone" in i for i in issues), issues


def test_wrong_status_is_recomputed(tmp_path):
    rows = CONSISTENT_ROWS.replace("| GET | /api/c | gap | 两处都没有 |", "| GET | /api/c | documented | docs/user 反引号端点 |")
    root, acc = build(tmp_path, rows)
    issues = load().evaluate(root, acc)
    assert any("/api/c" in i and "当场重算" in i for i in issues), issues


def test_unknown_status_word_is_rejected(tmp_path):
    rows = CONSISTENT_ROWS.replace("| GET | /api/c | gap | 两处都没有 |", "| GET | /api/c | waived | 两处都没有 |")
    root, acc = build(tmp_path, rows)
    issues = load().evaluate(root, acc)
    assert any("不在" in i for i in issues), issues


def test_gap_total_mismatch_is_reported(tmp_path):
    root, acc = build(tmp_path, CONSISTENT_ROWS, "- gap: 9")
    issues = load().evaluate(root, acc)
    assert any("清单写 gap: 9" in i for i in issues), issues


def test_missing_gap_total_line_is_reported(tmp_path):
    root, acc = build(tmp_path, CONSISTENT_ROWS, "")
    issues = load().evaluate(root, acc)
    assert any("汇总行" in i for i in issues), issues


def test_missing_inventory_file_is_reported(tmp_path):
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / "scripts").mkdir(exist_ok=True)
    root, acc = tmp_path, tmp_path / "docs/acceptance/software-delivery/r13-2026-10-22"
    (tmp_path / "api_server.py").write_text(SERVER_SRC, encoding="utf-8")
    assert any("缺少路由清单" in i for i in load().evaluate(root, acc))


def test_main_exit_codes(tmp_path, capsys, monkeypatch):
    module = load()
    root_ok, _ = build(tmp_path / "ok", CONSISTENT_ROWS)
    monkeypatch.setattr("sys.argv", ["x", "--root", str(root_ok)])
    assert module.main() == 0
    assert "RESULT: PASS" in capsys.readouterr().out

    root_bad, _ = build(tmp_path / "bad", CONSISTENT_ROWS.replace("| GET | /api/c | gap | 两处都没有 |", ""))
    monkeypatch.setattr("sys.argv", ["x", "--root", str(root_bad)])
    assert module.main() == 1
    assert "RESULT: FAIL" in capsys.readouterr().out


def test_duplicate_row_is_reported(tmp_path):
    rows = CONSISTENT_ROWS + "| GET | /api/d | documented | x |\n"
    root, acc = build(tmp_path, rows)
    issues = load().evaluate(root, acc)
    assert any("不止一行" in i and "/api/d" in i for i in issues), issues


def test_basis_column_must_match_status(tmp_path):
    """e467 §2：状态已改成 exercised，依据却还写「两处都没有」。"""
    rows = CONSISTENT_ROWS.replace(
        "| POST | /api/b | exercised | verify_quickstart_flow.EXERCISED |",
        "| POST | /api/b | exercised | 两处都没有 |",
    )
    root, acc = build(tmp_path, rows)
    issues = load().evaluate(root, acc)
    assert any("/api/b" in i and "依据" in i and "EXERCISED" in i for i in issues), issues


def test_detail_list_stale_while_summary_correct(tmp_path):
    """e467 §2 反例：汇总数字全对，底部 gap 明细仍列已覆盖的路由。"""
    rows = CONSISTENT_ROWS.replace(
        "| POST | /api/b | exercised | verify_quickstart_flow.EXERCISED |",
        "| POST | /api/b | exercised | verify_quickstart_flow.EXERCISED |\n| GET | /api/e | gap | 两处都没有 |",
    )
    detail = ("- `GET /api/c`", "- `PUT /api/c`", "- `GET /api/d`", "- `POST /api/b`")
    root, acc = build(tmp_path, rows, gap_line="- gap: 4", detail=detail)
    issues = load().evaluate(root, acc)
    assert any("已经不是 gap" in i and "/api/b" in i for i in issues), issues


def test_missing_detail_entry_is_reported(tmp_path):
    detail = ("- `GET /api/c`", "- `PUT /api/c`")
    root, acc = build(tmp_path, CONSISTENT_ROWS, detail=detail)
    issues = load().evaluate(root, acc)
    assert any("清单漏写 gap 路由" in i and "/api/d" in i for i in issues), issues
