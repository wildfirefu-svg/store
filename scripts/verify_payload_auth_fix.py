"""核验「已发布的载荷是否真的包含会话鉴权修复」（C8 的机械化判据）。

背景：R-27 的修复只落在源码，r126 载荷构建于修复之前；矩阵里 C8「最终载荷包含修复后的验证」
一直靠人读结论。载荷里的服务端模块被编进 PyInstaller 归档（`XuanJiZi.exe` 内的 `PYZ.pyz`），
明文 grep 不到，所以这里按归档格式解出 `api_server` 代码对象，直接看它的常量与符号表。

检查项：
  1. `<payload>/_internal/static/js/auth.js` 存在（前端登录浮层）；
  2. `api_server` 代码常量含 `/api/auth/login`、`/api/auth/logout`、`/api/auth/status`；
  3. `api_server` 代码符号含 `_same_origin`（cookie 写请求的同源校验）；
  4. `api_server` 代码常量含 `BAZI_SESSION_TTL`（会话有效期可配）。

用法：python scripts/verify_payload_auth_fix.py [--payload dist/XuanJiZi]
退出码 0 = 全部满足；1 = 有缺失（逐项打印）。
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_ROUTES = ("/api/auth/login", "/api/auth/logout", "/api/auth/status")
REQUIRED_NAMES = ("_same_origin",)
REQUIRED_CONSTS = ("BAZI_SESSION_TTL",)
SENTINEL_CONSTS = ("/api/charts", "/api/health")


def _walk(code, consts: set[str], names: set[str]) -> None:
    consts.update(c for c in getattr(code, "co_consts", ()) if isinstance(c, str))
    names.update(getattr(code, "co_names", ()) or ())
    for item in getattr(code, "co_consts", ()) or ():
        if hasattr(item, "co_consts"):
            _walk(item, consts, names)


def scan_code(code) -> tuple[set[str], set[str]]:
    consts: set[str] = set()
    names: set[str] = set()
    _walk(code, consts, names)
    return consts, names


def load_api_server_code(payload: Path):
    from PyInstaller.archive.readers import CArchiveReader

    exe = payload / (payload.name + ".exe")
    if not exe.is_file():
        raise FileNotFoundError(exe)
    archive = CArchiveReader(str(exe))
    pyz_name = next((n for n in archive.toc if n.lower().endswith(".pyz")), None)
    if pyz_name is None:
        raise KeyError("归档里没有 .pyz 模块集合")
    pyz = archive.open_embedded_archive(pyz_name)
    if "api_server" not in pyz.toc:
        raise KeyError("PYZ 里没有 api_server 模块")
    return pyz.extract("api_server")


def check_payload(payload: Path) -> tuple[list[str], dict]:
    problems: list[str] = []
    facts: dict = {"payload": payload.name}

    exe = payload / (payload.name + ".exe")
    if exe.is_file():
        facts["exe_bytes"] = exe.stat().st_size
        facts["exe_sha256"] = hashlib.sha256(exe.read_bytes()).hexdigest()

    auth_js = payload / "_internal" / "static" / "js" / "auth.js"
    facts["auth_js"] = auth_js.is_file()
    if not facts["auth_js"]:
        problems.append("载荷缺少前端登录浮层 _internal/static/js/auth.js")

    try:
        code = load_api_server_code(payload)
    except Exception as exc:  # noqa: BLE001 - 归档格式异常要如实报出来
        problems.append(f"无法从载荷解出 api_server 模块：{type(exc).__name__}: {exc}")
        return problems, facts

    consts, names = scan_code(code)
    if not any(s in consts for s in SENTINEL_CONSTS):
        problems.append("扫描器自检失败：连既有路由常量都读不到，本次 FAIL 不可采信")
        return problems, facts
    for route in REQUIRED_ROUTES:
        if route not in consts:
            problems.append(f"api_server 里没有路由常量 {route}")
    for name in REQUIRED_NAMES:
        if name not in names:
            problems.append(f"api_server 里没有符号 {name}")
    for const in REQUIRED_CONSTS:
        if const not in consts:
            problems.append(f"api_server 里没有常量 {const}")

    facts["routes_found"] = [r for r in REQUIRED_ROUTES if r in consts]
    facts["names_found"] = [n for n in REQUIRED_NAMES if n in names]
    facts["consts_found"] = [c for c in REQUIRED_CONSTS if c in consts]
    return problems, facts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--payload", default=str(ROOT / "dist" / "XuanJiZi"))
    args = parser.parse_args(argv)
    payload = Path(args.payload).resolve()
    if not payload.is_dir():
        print(f"[FAIL] 载荷目录不存在：{payload}")
        print("RESULT: FAIL (1 issue(s))")
        return 1

    problems, facts = check_payload(payload)
    for key in ("exe_bytes", "exe_sha256", "auth_js", "routes_found", "names_found", "consts_found"):
        if key in facts:
            print(f"{key}={facts[key]}")
    if problems:
        for item in problems:
            print(f"[FAIL] {item}")
        print(f"RESULT: FAIL ({len(problems)} issue(s))")
        return 1
    print("RESULT: PASS（载荷内含前端登录浮层、三个鉴权路由、同源校验与可配会话时长）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
