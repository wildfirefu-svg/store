"""API 路由清单门：代码里有几条路由、各自被文档/快速启动流覆盖到什么程度。

存在理由（e462）：`api_server.py` 是唯一的产品入口，但此前没有任何门回答
「一共暴露了多少路由、哪些既没写进用户文档、也没被快速启动流真调用过」。
`check_quality_gate_citations.py` 只保证「文档写的被跑到」，
`check_evidence_citations.py` 只保证「引用的证据有哈希」，
两者都不管「代码有的没被写到」——62 条路由因此长期处于无覆盖状态而无人报警。

判据：
1. `api-route-inventory.md` 的表格必须与 `api_server.py` 的装饰器路由**双向**一致
   （代码新增路由未入表 = FAIL；表里留了代码已删除的路由 = FAIL）。
2. 每行的状态必须等于当场重算的结果：
   - `documented`：`docs/user/*.md` 里有反引号 `METHOD /api/...` 子句；
   - `exercised`：在 `scripts/verify_quickstart_flow.py` 的 `EXERCISED` 里；
   - `gap`：两者皆无（这是需要裁定的桶，不是「已接受」）。
3. 汇总行 `- gap: N` 必须等于实际 gap 行数——数字和明细不许各说各话。
4. 同一路由不许写两行（重复行会被字典吞掉，等于悄悄改状态）。

e467 §2 追加三条（此前只核主表，两处互相矛盾的文字照样通过）：
5. 「依据」列必须与状态同源：documented 行要写 `docs/user`，exercised 行要写 `EXERCISED`，
   gap 行要写「两处都没有」。状态改了、依据没改，就是主表内部自相矛盾。
6. 底部「未覆盖端点（gap）清单」必须与 gap 集合逐一相等（漏写、多写、重复都 FAIL）——
   汇总数字对、明细过期，是最容易被当成「已经更新过」的形态。
7. `**规模**：N 条路由 → documented N / exercised N / gap N` 与 `- documented: N` /
   `- exercised: N` / `- gap: N` 三条汇总行都要等于当场重算值。
"""
from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
ACC_REL = Path("docs/acceptance/software-delivery/r13-2026-10-22")
INVENTORY = "api-route-inventory.md"
SERVER = "api_server.py"
FLOW = "scripts/verify_quickstart_flow.py"
DOC_DIR = "docs/user"

HTTP_METHODS = ("get", "post", "put", "delete", "patch", "head", "options")
# FastAPI 自带文档页，不是产品路由
FRAMEWORK_PATHS = {"/docs", "/redoc", "/openapi.json", "/docs/oauth2-redirect"}
DOC_ENDPOINT_RE = re.compile(r"`(GET|POST|PUT|DELETE|PATCH)\s+(/api/[A-Za-z0-9_\-{}/]+)`")
ROW_RE = re.compile(
    r"^\|\s*(GET|POST|PUT|DELETE|PATCH|HEAD|OPTIONS)\s*\|\s*(/\S*)\s*\|\s*([a-z]+)\s*\|\s*([^|]*)\|"
)
GAP_TOTAL_RE = re.compile(r"^-\s*gap:\s*(\d+)\s*$", re.M)
SUMMARY_RES = {
    "documented": re.compile(r"^-\s*documented:\s*(\d+)\s*$", re.M),
    "exercised": re.compile(r"^-\s*exercised:\s*(\d+)\s*$", re.M),
    "gap": GAP_TOTAL_RE,
}
SCALE_RE = re.compile(
    r"\*\*规模\*\*：(\d+) 条路由 → documented (\d+) / exercised (\d+) / gap (\d+)"
)
DETAIL_RE = re.compile(r"^-\s*`(GET|POST|PUT|DELETE|PATCH|HEAD|OPTIONS)\s+(/\S*)`\s*$")
DETAIL_SECTION = "未覆盖端点"
# 「依据」列必须与状态同源，否则主表内部自相矛盾（e467 §2）。
BASIS_NEEDLES = {"documented": "docs/user", "exercised": "EXERCISED", "gap": "两处都没有"}
STATUSES = {"documented", "exercised", "gap"}


def server_routes(root: Path) -> set[tuple[str, str]]:
    """从 api_server.py 的装饰器与 add_api_route 提取 (METHOD, path)。"""
    tree = ast.parse((root / SERVER).read_text(encoding="utf-8"))
    out: set[tuple[str, str]] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            for dec in node.decorator_list:
                if not (isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute)):
                    continue
                owner = dec.func.value
                if not (isinstance(owner, ast.Name) and owner.id == "app"):
                    continue
                attr = dec.func.attr
                path = _first_str(dec)
                if path is None or path in FRAMEWORK_PATHS:
                    continue
                if attr in HTTP_METHODS:
                    out.add((attr.upper(), path))
                elif attr == "api_route":
                    for method in _methods_kw(dec):
                        out.add((method, path))
    return out


def _first_str(call: ast.Call) -> str | None:
    for arg in call.args:
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
            return arg.value
    return None


def _methods_kw(call: ast.Call) -> list[str]:
    for kw in call.keywords:
        if kw.arg == "methods" and isinstance(kw.value, ast.List | ast.Tuple):
            return [e.value.upper() for e in kw.value.elts if isinstance(e, ast.Constant)]
    return []


def documented(root: Path) -> set[tuple[str, str]]:
    out: set[tuple[str, str]] = set()
    for doc in sorted((root / DOC_DIR).glob("*.md")):
        out |= set(DOC_ENDPOINT_RE.findall(doc.read_text(encoding="utf-8")))
    return out


def exercised(root: Path) -> set[tuple[str, str]]:
    tree = ast.parse((root / FLOW).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "EXERCISED" for t in node.targets):
            return {
                (e.elts[0].value, e.elts[1].value)
                for e in node.value.elts
                if isinstance(e, ast.Tuple) and len(e.elts) >= 2
            }
    raise SystemExit("找不到 EXERCISED 列表")


def classify(routes, docs, ex) -> dict[tuple[str, str], str]:
    return {
        r: ("documented" if r in docs else "exercised" if r in ex else "gap")
        for r in routes
    }


def parse_inventory(path: Path) -> dict:
    rows: dict[tuple[str, str], str] = {}
    basis: dict[tuple[str, str], str] = {}
    dups: list[str] = []
    summaries: dict[str, int | None] = {}
    detail: list[tuple[str, str]] = []
    text = path.read_text(encoding="utf-8")
    for line in text.splitlines():
        m = ROW_RE.match(line)
        if m:
            key = (m.group(1), m.group(2))
            if key in rows:
                dups.append(f"{key[0]} {key[1]}")
            rows[key] = m.group(3)
            basis[key] = m.group(4).strip()
            continue
        for status, regex in SUMMARY_RES.items():
            hit = regex.match(line)
            if hit:
                summaries[status] = int(hit.group(1))
    detail = _detail_rows(text)
    scale = SCALE_RE.search(text)
    return {
        "rows": rows,
        "basis": basis,
        "dups": dups,
        "summaries": summaries,
        "detail": detail,
        "scale": tuple(int(g) for g in scale.groups()) if scale else None,
    }


def _detail_rows(text: str) -> list[tuple[str, str]]:
    """取「未覆盖端点（gap）清单」小节下的 METHOD /path 条目。"""
    out: list[tuple[str, str]] = []
    in_section = False
    for line in text.splitlines():
        if line.startswith("#"):
            in_section = DETAIL_SECTION in line
            continue
        if not in_section:
            continue
        hit = DETAIL_RE.match(line)
        if hit:
            out.append((hit.group(1), hit.group(2)))
    return out


def evaluate(root: Path = DEFAULT_ROOT, acc: Path | None = None) -> list[str]:
    acc = acc or (root / ACC_REL)
    path = acc / INVENTORY
    if not path.is_file():
        return [f"缺少路由清单：{path}"]
    routes = server_routes(root)
    expected = classify(routes, documented(root), exercised(root))
    parsed = parse_inventory(path)
    rows, basis, dups = parsed["rows"], parsed["basis"], parsed["dups"]
    summaries, detail, scale = parsed["summaries"], parsed["detail"], parsed["scale"]
    issues: list[str] = [f"清单里同一路由写了不止一行：{d}" for d in dups]

    for route in sorted(routes - set(rows)):
        issues.append(f"代码有路由但清单没写：{route[0]} {route[1]}")
    for route in sorted(set(rows) - routes):
        issues.append(f"清单里的路由代码里已不存在：{route[0]} {route[1]}")
    for route in sorted(set(rows) & routes):
        status = rows[route]
        if status not in STATUSES:
            issues.append(f"{route[0]} {route[1]}: 状态 `{status}` 不在 {sorted(STATUSES)} 内")
            continue
        elif status != expected[route]:
            issues.append(
                f"{route[0]} {route[1]}: 清单写 `{status}`，当场重算为 `{expected[route]}`"
            )
        needle = BASIS_NEEDLES[expected[route]]
        if needle not in basis.get(route, ""):
            issues.append(
                f"{route[0]} {route[1]}: 状态是 `{expected[route]}`，但「依据」列没写 `{needle}`"
                f"（现值 `{basis.get(route, '')}`）"
            )
    counts = {s: sum(1 for v in expected.values() if v == s) for s in STATUSES}
    for status in ("documented", "exercised", "gap"):
        value = summaries.get(status)
        if value is None:
            issues.append(f"清单缺少 `- {status}: N` 汇总行，读者无法一眼看到规模")
        elif value != counts[status]:
            issues.append(f"清单写 {status}: {value}，实际 {counts[status]} 条")
    if scale is None:
        issues.append("清单缺少 `**规模**：N 条路由 → documented N / exercised N / gap N` 一行")
    else:
        want = (len(routes), counts["documented"], counts["exercised"], counts["gap"])
        if scale != want:
            issues.append(f"清单「规模」写 {scale}，实际 {want}")

    gap_routes = {r for r, s in expected.items() if s == "gap"}
    seen_detail: dict[tuple[str, str], int] = {}
    for item in detail:
        seen_detail[item] = seen_detail.get(item, 0) + 1
    for item, times in sorted(seen_detail.items()):
        if times > 1:
            issues.append(f"未覆盖端点清单里 {item[0]} {item[1]} 写了 {times} 次")
    for route in sorted(gap_routes - set(detail)):
        issues.append(f"未覆盖端点清单漏写 gap 路由：{route[0]} {route[1]}")
    for route in sorted(set(detail) - gap_routes):
        issues.append(f"未覆盖端点清单里的 {route[0]} {route[1]} 已经不是 gap（明细过期）")

    return issues


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    ap.add_argument("--acc", type=Path, default=None)
    args = ap.parse_args()

    acc = args.acc or (args.root / ACC_REL)
    routes = server_routes(args.root)
    expected = classify(routes, documented(args.root), exercised(args.root))
    counts = {s: sum(1 for v in expected.values() if v == s) for s in sorted(STATUSES)}
    issues = evaluate(args.root, acc)
    for issue in issues:
        print(f"[FAIL] {issue}")
    print(
        f"routes={len(routes)} documented={counts['documented']} "
        f"exercised={counts['exercised']} gap={counts['gap']}"
    )
    verdict = "FAIL" if issues else "PASS"
    print(f"RESULT: {verdict} ({len(issues)} issue(s))")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
