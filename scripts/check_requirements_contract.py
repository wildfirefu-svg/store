"""需求契约门：产品代码导入的第三方模块必须出现在 requirements.txt，反之亦然。

为什么需要（e479）：干净 Windows 安装（M2）只跑 `pip install -r requirements.txt`。若某模块被产品代码导入
却未列入，装完就跑不起来；若某依赖只被测试/脚本使用却写进生产依赖，用户会被迫下载用不到的东西
（`playwright` 即此例：requirements.txt 注释称「used by chart_to_image」，实测 `chart_to_image.py` 只用
matplotlib/numpy，playwright 仅 scripts/tests 使用）。

判据：
1. 产品模块（仓库根 `*.py`，跳过 `.tmp*`/`tmp*`，加 `knowledge-base/*.py`）导入的第三方顶层模块，
   必须能由 requirements.txt 里某条依赖提供（含别名映射与名称规范化）；
2. requirements.txt 里每一条依赖，必须真被产品模块导入，或登记在 `TOOLING_ALLOWED` 里并写明理由
   （只被 scripts/tests 使用）；
3. `-r` 包含行只允许出现在 requirements-dev.txt（生产依赖不得反向包含开发依赖）。

退出码 0 = PASS，1 = FAIL。`RESULT:` 行供门禁电池识别。
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

EXCLUDED_PREFIXES = (".tmp", "tmp")

# 导入名 → 发行包名（只列本仓库实际出现或常见不一致项）
IMPORT_TO_DIST = {
    "fpdf": "fpdf2",
    "sklearn": "scikit-learn",
    "yaml": "pyyaml",
    "webview": "pywebview",
    "sentence_transformers": "sentence-transformers",
    "PIL": "pillow",
    "cv2": "opencv-python",
    "bs4": "beautifulsoup4",
    "docx": "python-docx",
    "dateutil": "python-dateutil",
    "jwt": "pyjwt",
    "dotenv": "python-dotenv",
    "chromadb": "chromadb",
}

# 只被 scripts/tests/工具使用、但仍留在生产依赖里的包：必须在理由里写清为什么
TOOLING_ALLOWED: dict[str, str] = {}  # R-40 已裁定：playwright 移入 requirements-dev.txt

_SPEC = re.compile(r"^\s*([A-Za-z0-9_.\-]+)")


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name.strip().lower())


def product_modules(root: Path) -> list[Path]:
    mods = []
    for p in sorted(root.glob("*.py")):
        if p.name.startswith(EXCLUDED_PREFIXES):
            continue
        mods.append(p)
    kb = root / "knowledge-base"
    if kb.is_dir():
        mods.extend(sorted(kb.glob("*.py")))
    return mods


def imported_distributions(root: Path) -> tuple[set[str], list[str]]:
    """返回（需要的发行包名集合, 解析失败清单）。"""
    local = {p.stem for p in root.glob("*.py")}
    kb = root / "knowledge-base"
    if kb.is_dir():
        local |= {p.stem for p in kb.glob("*.py")}
        local |= {p.name for p in kb.iterdir() if p.is_dir()}
    local |= {p.name for p in root.iterdir() if p.is_dir()}
    stdlib = set(sys.stdlib_module_names)
    needed: set[str] = set()
    broken: list[str] = []
    for path in product_modules(root):
        try:
            tree = ast.parse(path.read_bytes().decode("utf-8-sig"))
        except SyntaxError as exc:  # 解析不了就不能声称覆盖完整
            broken.append(f"{path.name}: {exc}")
            continue
        for node in ast.walk(tree):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module.split(".")[0]]
            for name in names:
                if not name or name in stdlib or name in local or name.startswith("_"):
                    continue
                needed.add(_norm(IMPORT_TO_DIST.get(name, name)))
    return needed, broken


def parse_requirements(text: str, *, source: str) -> tuple[set[str], list[str]]:
    """返回（声明的发行包名集合, 问题清单）。"""
    declared: set[str] = set()
    problems: list[str] = []
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("-"):
            if source == "requirements.txt" and line.startswith("-r"):
                problems.append(f"{source}: 生产依赖不得反向包含开发依赖（{line}）")
            continue
        match = _SPEC.match(line)
        if not match:
            problems.append(f"{source}: 无法解析依赖行 {line!r}")
            continue
        declared.add(_norm(match.group(1)))
    return declared, problems


def evaluate(root: Path) -> tuple[list[str], dict[str, object]]:
    problems: list[str] = []
    req_path = root / "requirements.txt"
    dev_path = root / "requirements-dev.txt"
    if not req_path.is_file():
        return ["缺 requirements.txt"], {}

    needed, broken = imported_distributions(root)
    problems.extend(f"产品模块解析失败：{b}" for b in broken)
    declared, parse_problems = parse_requirements(
        req_path.read_bytes().decode("utf-8"), source="requirements.txt"
    )
    problems.extend(parse_problems)

    tooling = {_norm(k) for k in TOOLING_ALLOWED}
    missing = sorted(needed - declared)
    for name in missing:
        problems.append(f"产品代码导入但 requirements.txt 未声明：{name}")

    unused: list[str] = []
    for name in sorted(declared):
        if name in needed or name in tooling:
            continue
        unused.append(name)
        problems.append(f"requirements.txt 声明但产品代码未导入，且不在工具依赖白名单：{name}")

    dev_declared: set[str] = set()
    if dev_path.is_file():
        dev_declared, dev_problems = parse_requirements(
            dev_path.read_bytes().decode("utf-8"), source="requirements-dev.txt"
        )
        problems.extend(dev_problems)

    facts = {
        "imports": len(needed),
        "deps": len(declared),
        "tooling": len(tooling & declared),
        "dev_deps": len(dev_declared - declared),
        "unused": unused,
    }
    return problems, facts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="requirements.txt ↔ 产品导入一致性")
    parser.add_argument("--root", default=str(ROOT))
    args = parser.parse_args(argv)

    problems, facts = evaluate(Path(args.root))
    print(
        f"imports={facts.get('imports', 0)} deps={facts.get('deps', 0)} "
        f"tooling={facts.get('tooling', 0)} dev_deps={facts.get('dev_deps', 0)}"
    )
    for name in facts.get("unused") or []:
        print(f"  [info] 工具依赖（白名单）：{name} —— {TOOLING_ALLOWED.get(name, '')}")
    for problem in problems:
        print(f"[FAIL] {problem}")
    verdict = "PASS" if not problems else "FAIL"
    print(f"RESULT: {verdict} ({len(problems)} problem(s))")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
