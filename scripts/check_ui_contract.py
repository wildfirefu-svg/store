"""前端契约门：界面调用的 API 必须真实存在，界面引用的静态资产必须存在（e471）。

为什么需要它：`static/` 是桌面端（pywebview 加载 `static/index.html`）与浏览器端的实际界面，
但**没有任何测试或门**比较「界面调用了哪些 API」与「`api_server.py` 注册了哪些路由」。
后端改一个路径、换一个方法，界面静默 404/405，全量套件与既有门全绿——因为从没有测试跑过界面。

本门做两件机械化的事：
1. 从 `static/**/*.js` 的能力调用点（`fetch(` / `request(` / `apiFetch(` 等）抽出
   `/api/...` 字面量与方法（`{ method: 'POST' }`，缺省 GET），归一化模板片段后
   与 `api_server.py` 的路由表（方法 + 路径段形状）比对；对不上即 FAIL。
   注意只认**调用点的第一个参数**，`url.indexOf('/api/auth/') === 0` 这种前缀判断不算调用。
2. 从 `static/*.html` 抽 `src=`/`href=` 引用的本地资产（跳过 http(s)、`#`、`data:`、`mailto:`），
   解析 Web 根（`/static/...`）后必须存在；缺文件即 FAIL——那会让界面白屏或缺样式。

边界：本门只核「路径与方法的形状」，不核参数、不核响应体、不核鉴权是否通过；
界面行为仍靠 `tests/test_verify_quickstart_flow.py`（REST 形状）与人工验收。
"""
from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
CALL_NAMES = ("fetch", "request", "api", "apiFetch", "apiRequest", "requestJson", "EventSource")
CALL_START_RE = re.compile(r"\b(?:" + "|".join(CALL_NAMES) + r")\(")
FIRST_ARG_RE = re.compile(r"(['\"`])(/api/[^'\"`]*)\1")
METHOD_RE = re.compile(r"method\s*:\s*['\"](\w+)['\"]")
ASSET_RE = re.compile(r"""(?:src|href)\s*=\s*["']([^"']+)["']""")
SKIP_ASSET_PREFIX = ("http://", "https://", "#", "data:", "mailto:", "javascript:")
METHOD_DECORATORS = {"get": "GET", "post": "POST", "put": "PUT", "delete": "DELETE", "patch": "PATCH"}


def _call_arguments(text: str, open_paren: int) -> str:
    """从 `(` 起截到配对的 `)`，跳过字符串/模板里的括号。

    只取**本次调用**的参数——早先用「字面量之后 240 字符窗口」找 method，
    会把下一个函数的 `method: 'POST'` 抢过来，造出假阳性（e471 首版就栽在这里）。
    """
    depth = 0
    quote: str | None = None
    i = open_paren
    while i < len(text):
        ch = text[i]
        if quote:
            if ch == "\\":
                i += 2
                continue
            if ch == quote:
                quote = None
        elif ch in "'\"`":
            quote = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return text[open_paren + 1: i]
        i += 1
    return text[open_paren + 1:]



def normalize(raw: str) -> str:
    text = raw.split("?")[0].split("#")[0]
    # `${suffix}` 紧贴在段尾（前面不是 /）时是查询串拼接，不是路径段
    text = re.sub(r"([^/])\$\{[^}]*\}", r"\1", text)
    text = re.sub(r"\$\{[^}]*\}", "{}", text)
    text = text.rstrip("/")
    return text or "/api"


def frontend_calls(root: Path) -> list[tuple[str, str, str]]:
    """返回 [(method, 归一化路径, 原始字面量)]。"""
    calls: list[tuple[str, str, str]] = []
    static = root / "static"
    if not static.is_dir():
        return calls
    for path in sorted(static.rglob("*.js")):
        text = path.read_text(encoding="utf-8", errors="replace")
        for start in CALL_START_RE.finditer(text):
            args = _call_arguments(text, start.end() - 1)
            first = FIRST_ARG_RE.search(args)
            if not first:
                continue
            raw = first.group(2)
            found = METHOD_RE.search(args)
            method = found.group(1).upper() if found else "GET"
            calls.append((method, normalize(raw), raw))
    return calls


def server_routes(root: Path) -> set[tuple[str, str]]:
    path = root / "api_server.py"
    if not path.is_file():
        return set()
    tree = ast.parse(path.read_text(encoding="utf-8"))
    routes: set[tuple[str, str]] = set()
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for deco in node.decorator_list:
            if not isinstance(deco, ast.Call) or not isinstance(deco.func, ast.Attribute):
                continue
            if not deco.args:
                continue
            arg = deco.args[0]
            if not (isinstance(arg, ast.Constant) and isinstance(arg.value, str)):
                continue
            route = normalize(arg.value)
            attr = deco.func.attr
            if attr in METHOD_DECORATORS:
                routes.add((METHOD_DECORATORS[attr], route))
            elif attr == "api_route":
                for kw in deco.keywords:
                    if kw.arg == "methods" and isinstance(kw.value, (ast.List, ast.Tuple)):
                        for elt in kw.value.elts:
                            if isinstance(elt, ast.Constant):
                                routes.add((str(elt.value).upper(), route))
    return routes


def _segments(path: str) -> list[str]:
    return [part for part in path.split("/") if part]


def _same_shape(front: list[str], server: list[str]) -> bool:
    if len(front) != len(server):
        return False
    for a, b in zip(front, server):
        if a == "{}" or (b.startswith("{") and b.endswith("}")):
            continue
        if a != b:
            return False
    return True


def match_route(method: str, route: str, routes: set[tuple[str, str]]) -> str | None:
    segments = _segments(route)
    for cand_method, cand in sorted(routes):
        if cand_method != method:
            continue
        if _same_shape(segments, _segments(cand)):
            return cand
    return None


def html_assets(root: Path) -> list[tuple[str, str]]:
    """返回 [(html 相对路径, 缺失引用)]。"""
    missing: list[tuple[str, str]] = []
    static = root / "static"
    if not static.is_dir():
        return missing
    for page in sorted(static.glob("*.html")):
        text = page.read_text(encoding="utf-8", errors="replace")
        for hit in ASSET_RE.finditer(text):
            ref = hit.group(1).strip()
            if ref.startswith(SKIP_ASSET_PREFIX) or not ref:
                continue
            clean = ref.split("?")[0].split("#")[0]
            if not clean:
                continue
            target = (root / clean.lstrip("/")) if clean.startswith("/") else (page.parent / clean)
            if not target.exists():
                missing.append((page.relative_to(root).as_posix(), ref))
    return missing


def evaluate(root: Path = DEFAULT_ROOT) -> tuple[list[str], dict[str, int]]:
    issues: list[str] = []
    calls = frontend_calls(root)
    routes = server_routes(root)
    for method, route, raw in calls:
        if match_route(method, route, routes) is None:
            issues.append(f"界面调用 {method} {raw}（归一 {route}）在 api_server.py 里没有对应路由")
    missing = html_assets(root)
    for page, ref in missing:
        issues.append(f"{page} 引用的资产不存在：{ref}")
    facts = {
        "calls": len(calls),
        "routes": len(routes),
        "pages": len(list((root / "static").glob("*.html"))) if (root / "static").is_dir() else 0,
        "missing_assets": len(missing),
    }
    return issues, facts


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    args = ap.parse_args()
    issues, facts = evaluate(args.root)
    for issue in issues:
        print(f"[FAIL] {issue}")
    print(
        f"ui_calls={facts['calls']} server_routes={facts['routes']} "
        f"html_pages={facts['pages']} missing_assets={facts['missing_assets']}"
    )
    verdict = "FAIL" if issues else "PASS"
    print(f"RESULT: {verdict} ({len(issues)} issue(s))")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
