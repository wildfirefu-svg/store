"""检查「运行模块用到的环境变量」是否都在用户文档里写过。

为什么需要：`BAZI_SESSION_TTL` 曾长期只存在于 `api_server.py`，用户开了鉴权也无从得知
会话有效期（e404 才补上）。同类漂移靠人眼盯不住，用只读扫描固定住。

检查面（只认这几个对外模块，脚本/测试内部变量不算）：
  config.py / api_server.py / mcp_server.py / desktop_app.py / claude_api.py / case_reranker.py

输入完整性（2026-11-16 e405 裁定要求）：这六个模块是**必需输入**。缺失、不可读、非空但
无法解析（语法错误）都算输入问题，必须非零退出——不能把「没扫到」当成「没有变量」。
报告里分别给出应读模块数与实际读取模块数。

文档面：README.md、.env.example、docs/user/*.md。

判定：模块里 `os.environ.get("X"…)` / `getenv("X")` 出现的每个 X，必须在文档面里以
独立词元出现过；缺任何一个即 FAIL 并列出缺失项。

边界：只认这几种字面量读取形式；`os.environ[key]`、拼接出来的名字、第三方库自己读的
变量都不在覆盖范围内。命中只说明「名字在文档里出现过」，不证明默认值或风险说明正确。

用法：python scripts/check_env_docs.py [--root DIR]
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MODULES = (
    "config.py",
    "api_server.py",
    "mcp_server.py",
    "desktop_app.py",
    "claude_api.py",
    "case_reranker.py",
)

ENV_RE = re.compile(
    r"(?:os\.environ(?:\.get)?\(|getenv\()\s*[\"']([A-Z][A-Z0-9_]{2,})[\"']"
)


def load_modules(root: Path) -> tuple[dict[str, str], list[str]]:
    """读取六个必需模块；返回 (name -> source, 输入问题列表)。"""
    sources: dict[str, str] = {}
    problems: list[str] = []
    for name in MODULES:
        path = root / name
        if not path.is_file():
            problems.append(f"必需模块缺失：{name}")
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            problems.append(f"必需模块不可读：{name}（{exc.__class__.__name__}）")
            continue
        if not text.strip():
            problems.append(f"必需模块为空：{name}")
            continue
        try:
            ast.parse(text, filename=name)
        except SyntaxError as exc:
            problems.append(f"必需模块无法解析：{name}（{exc.msg}，第 {exc.lineno} 行）")
            continue
        sources[name] = text
    return sources, problems


def module_vars(sources: dict[str, str]) -> dict[str, set[str]]:
    found: dict[str, set[str]] = {}
    for name, text in sources.items():
        for var in ENV_RE.findall(text):
            found.setdefault(var, set()).add(name)
    return found


def doc_text(root: Path) -> str:
    parts: list[str] = []
    for name in ("README.md", ".env.example"):
        path = root / name
        if path.is_file():
            parts.append(path.read_text(encoding="utf-8", errors="replace"))
    user_docs = root / "docs" / "user"
    if user_docs.is_dir():
        for path in sorted(user_docs.glob("*.md")):
            parts.append(path.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(parts)


def check(root: Path) -> tuple[list[str], list[str], dict[str, set[str]], list[str]]:
    """返回 (未文档化变量, 已文档化变量, 变量->使用模块, 输入问题)。"""
    sources, problems = load_modules(root)
    used = module_vars(sources)
    docs = doc_text(root)
    missing: list[str] = []
    for var in sorted(used):
        if not re.search(rf"\b{re.escape(var)}\b", docs):
            missing.append(var)
    documented = [v for v in sorted(used) if v not in missing]
    return missing, documented, used, problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=str(ROOT))
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()

    missing, documented, used, problems = check(root)
    print(
        f"modules_expected={len(MODULES)} modules_read={len(MODULES) - len(problems)} "
        f"env_vars={len(used)} documented={len(documented)}"
    )
    if problems:
        for problem in problems:
            print(f"[FAIL] {problem}")
    if missing:
        for var in missing:
            owners = ", ".join(sorted(used[var]))
            print(f"[FAIL] 环境变量未写入用户文档：{var}（使用于 {owners}）")
    if problems or missing:
        print(f"RESULT: FAIL ({len(problems) + len(missing)} issue(s))")
        return 1
    print("RESULT: PASS（模块用到的环境变量均已在 README/.env.example/docs/user 中说明）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
