"""R-27 重建前的只读准备度检查（不改产物、不触发构建）。

为什么需要：`r27-rebuild-playbook.md`（e415）是一份**尚未执行**的作业书，里面既有命令，
也有「行级锚点 + 当前文本」——锚点一旦漂移，重建者会按过期指令改文档；重建又需要
`app.spec` / `desktop_app.py` / PyInstaller / iscc 四者就位。本脚本把这两类前提都变成可跑的检查。

检查项（e419 按 e418 裁定收紧）：
  1. 构建链文件在位：`app.spec`、`desktop_app.py`、`installer/build_installer.py`、`api_server.py`；
  2. `app.spec` 的 `Analysis(...)` 调用里确实把 `desktop_app.py` 收成入口（静态解析，注释里的字样不算）；
  3. `desktop_app.py` 里确有一条真实的 `from api_server import ...` 语句（AST，注释/字符串不算）；
  4. PyInstaller 可导入并给出主版本（重建必须用它，版本要记进证据）；
  5. iscc 在 PATH（安装器构建必需）；
  6. `build_installer.py --help` **成功退出**（returncode==0），且 `--variant` 的具名 choices 含
     default/noreg/both、`--build-id` 出现在帮助里；
  7. 现行产物在盘：载荷 exe + `release-manifest.json` 声明的现行安装器（含 test_variant），记录 bytes/sha256；
  8. 作业书声明的机器必核锚点（`<!-- machine-anchors: path:LINE, … -->`）全部解析出来并通过：
     行号必须在 1..实际行数；引文按「…」切段后逐段**按引用顺序**出现在该行；没有任何 ≥6 字片段
     时判「证据不足」，不计通过；候选行（`path:LINE`）解析失败、以及无行号的人工项必须可见。

边界：只证明「这份作业书里的机器可核前提成立」，不证明重建会成功、不证明产物可发布；
不运行 PyInstaller、不运行作业书里的任何命令。`--root` 贯穿全部源码/产物/作业书/锚点解析。
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ACC_REL = Path("docs/acceptance/software-delivery/r13-2026-10-22")
PLAYBOOK_REL = ACC_REL / "r27-rebuild-playbook.md"
PAYLOAD_REL = Path("dist/XuanJiZi/XuanJiZi.exe")


def current_installers(root: Path) -> tuple[Path, ...]:
    """现行安装器路径跟随 release-manifest 的具名声明。

    e690：此前写死 r126 两件，重建后必然报「现行产物缺失」——跟随清单才不会在每次重建后失效。
    """
    path = root / ACC_REL / "release-manifest.json"
    if not path.is_file():
        return ()
    data = json.loads(path.read_text(encoding="utf-8"))
    inst = data.get("installer") or {}
    out: list[Path] = []
    for entry in (inst, inst.get("test_variant") or {}):
        raw = entry.get("path")
        if raw:
            out.append(Path(raw))
    return tuple(out)
ANCHOR_RE = re.compile(r"^\|\s*`([^`]+):(\d+)`\s*\|\s*「(.+?)」", re.M)
CANDIDATE_RE = re.compile(r"^\|\s*`([^`]+)`([^|]*)\|", re.M)
DECLARED_RE = re.compile(r"<!--\s*machine-anchors:\s*(.*?)\s*-->", re.S)
HELP_BLOCK_RE = re.compile(r"^\|.*`[^`]*`.*\|", re.M)
BUILD_FILES = ("app.spec", "desktop_app.py", "installer/build_installer.py", "api_server.py")
MIN_SEGMENT = 6


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def resolve_doc(root: Path, raw: str) -> Path | None:
    """把作业书里的文档路径限死在 root 内；绝对路径、`..` 逃逸一律拒绝。"""
    rel = raw.strip().strip("`").replace("\\", "/")
    if rel.startswith("/") or re.match(r"^[A-Za-z]:/", rel):
        return None
    parts = [p for p in rel.split("/") if p not in ("", ".")]
    if not parts or any(p == ".." for p in parts):
        return None
    target = (root / Path(*parts)).resolve()
    try:
        target.relative_to(root.resolve())
    except ValueError:
        return None
    return target


def split_segments(quote: str) -> list[str]:
    return [s.strip() for s in quote.split("…") if len(s.strip()) >= MIN_SEGMENT]


def anchor_rows(playbook: Path) -> list[dict]:
    rows = []
    for m in ANCHOR_RE.finditer(playbook.read_text(encoding="utf-8")):
        rows.append({"path": m.group(1).strip(), "line": int(m.group(2)), "quote": m.group(3)})
    return rows


def candidate_rows(playbook: Path) -> list[dict]:
    """逐张表格行分类：机器锚点（已解析）/ 解析失败 / 无行号的人工待核项。

    表格行首格是反引号路径时：`path:LINE` 且次格有「引文」= 机器锚点（anchor_rows 处理）；
    有 `path:LINE` 却没有合法引文 = 解析失败；没有行号 = 人工待核（不计入已核）。
    """
    parsed = {f"{r['path']}:{r['line']}" for r in anchor_rows(playbook)}
    rows = []
    for line in playbook.read_text(encoding="utf-8").splitlines():
        if not line.lstrip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if not cells:
            continue
        m = re.match(r"^`([^`]+)`(.*)$", cells[0])
        if not m:
            continue
        path, rest = m.group(1).strip(), m.group(2).strip()
        line_match = re.fullmatch(r"(.+?):(\d+)", path)
        if line_match:
            key = f"{line_match.group(1).strip()}:{line_match.group(2)}"
            if key in parsed:
                continue
            rows.append({"path": line_match.group(1).strip(),
                         "line": int(line_match.group(2)), "kind": "unparsed_quote"})
        else:
            rows.append({"path": path, "line": None, "kind": "manual_no_line"})
    return rows


def declared_anchors(playbook: Path) -> list[str] | None:
    """作业书自报的机器必核锚点清单；没有声明返回 None（按缺口处理）。"""
    m = DECLARED_RE.search(playbook.read_text(encoding="utf-8"))
    if not m:
        return None
    return [item.strip() for item in m.group(1).split(",") if item.strip()]


def check_anchor(row: dict, root: Path) -> str | None:
    target = resolve_doc(root, row["path"])
    if target is None:
        return f"{row['path']}: 路径越界或非法（只允许 root 内的相对路径）"
    if not target.is_file():
        return f"{row['path']}: 文件不存在"
    lines = target.read_text(encoding="utf-8", errors="replace").splitlines()
    line = row["line"]
    if line < 1 or line > len(lines):
        return f"{row['path']}:{line}: 非法行号（必须在 1..{len(lines)}）"
    text = lines[line - 1]
    segments = split_segments(row["quote"])
    if not segments:
        return (f"{row['path']}:{line}: 证据不足——引文没有任何 ≥{MIN_SEGMENT} 字片段，"
                f"无法机械核对（不计通过）")
    pos = 0
    for seg in segments:
        found = text.find(seg, pos)
        if found < 0:
            return f"{row['path']}:{line}: 该行不含「{seg[:24]}…」（或顺序不符）"
        pos = found + len(seg)
    return None


def _constant_strings(node: ast.AST) -> list[str]:
    """摊平字面量里的字符串（含列表/元组嵌套）；注释、变量名不算。"""
    return [sub.value for sub in ast.walk(node)
            if isinstance(sub, ast.Constant) and isinstance(sub.value, str)]


def spec_entry_ok(spec: Path) -> str | None:
    """静态解析 app.spec：Analysis(...) 的实参里要有 desktop_app.py 字面量。"""
    try:
        tree = ast.parse(spec.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError as exc:
        return f"app.spec 无法解析：{exc.msg}"
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "Analysis":
            strings = [s for s in _constant_strings(node)]
            if any(Path(s.replace("\\", "/")).name == "desktop_app.py" for s in strings):
                return None
    return "app.spec 的 Analysis(...) 未把 desktop_app.py 收成入口"


def entry_import_ok(entry: Path) -> str | None:
    try:
        tree = ast.parse(entry.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError as exc:
        return f"desktop_app.py 无法解析：{exc.msg}"
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == "api_server":
            if any(a.name == "app" for a in node.names):
                return None
        if isinstance(node, ast.Import):
            if any(a.name == "api_server" for a in node.names):
                return None
    return "desktop_app.py 没有真实的 `from api_server import app` 语句"


def parse_help(help_text: str) -> dict:
    """从 --help 文本里取 --variant 的具名 choices 与 --build-id 是否存在。"""
    variant = re.search(r"--variant[^\n]*?\{([^}]*)\}", help_text)
    choices = [c.strip() for c in variant.group(1).split(",")] if variant else []
    return {"variant_choices": choices, "has_build_id": bool(re.search(r"--build-id\b", help_text))}


def check(root: Path, playbook: Path | None = None) -> tuple[list[str], dict]:
    root = root.resolve()
    problems: list[str] = []
    facts: dict = {"anchors": [], "artifacts": {}, "manual_items": []}

    for name in BUILD_FILES:
        if not (root / name).is_file():
            problems.append(f"构建链文件缺失：{name}")

    spec = root / "app.spec"
    if spec.is_file():
        issue = spec_entry_ok(spec)
        if issue:
            problems.append(issue)
    entry = root / "desktop_app.py"
    if entry.is_file():
        issue = entry_import_ok(entry)
        if issue:
            problems.append(issue)

    try:
        import PyInstaller  # noqa: PLC0415

        facts["pyinstaller"] = getattr(PyInstaller, "__version__", "unknown")
    except Exception as exc:  # noqa: BLE001 - 任何导入失败都算输入问题
        problems.append(f"PyInstaller 不可导入：{exc.__class__.__name__}")

    iscc = shutil.which("iscc")
    facts["iscc"] = iscc
    if not iscc:
        problems.append("iscc 不在 PATH（无法构建安装器）")

    builder = root / "installer/build_installer.py"
    if builder.is_file():
        proc = subprocess.run([sys.executable, str(builder), "--help"], cwd=str(root),
                              capture_output=True, text=True, encoding="utf-8", errors="replace")
        help_text = (proc.stdout or "") + (proc.stderr or "")
        facts["help_returncode"] = proc.returncode
        if proc.returncode != 0:
            problems.append(f"build_installer.py --help 退出码 {proc.returncode}（帮助不可信）")
        parsed = parse_help(help_text)
        facts["variant_choices"] = parsed["variant_choices"]
        if not parsed["has_build_id"]:
            problems.append("build_installer.py 帮助里没有 --build-id")
        missing = [c for c in ("default", "noreg", "both") if c not in parsed["variant_choices"]]
        if missing:
            problems.append("build_installer.py --variant 的具名 choices 缺 " + "/".join(missing))

    installers = current_installers(root)
    if not installers:
        problems.append("release-manifest 未声明现行安装器（无法核对现行产物在盘）")
    for rel in (PAYLOAD_REL, *installers):
        path = root / rel
        if not path.is_file():
            problems.append(f"现行产物缺失：{rel.as_posix()}")
            continue
        facts["artifacts"][rel.as_posix()] = {
            "bytes": path.stat().st_size, "sha256": sha256(path)}

    playbook = playbook or root / PLAYBOOK_REL
    if not playbook.is_file():
        problems.append("作业书缺失：r27-rebuild-playbook.md")
        return problems, facts

    declared = declared_anchors(playbook)
    rows = anchor_rows(playbook)
    facts["anchor_count"] = len(rows)
    facts["declared_anchors"] = declared or []
    keys = {f"{r['path']}:{r['line']}" for r in rows}
    if declared is None:
        problems.append("作业书没有声明机器必核锚点清单（<!-- machine-anchors: … -->），无法判定全表可核")
    else:
        if not declared:
            problems.append("作业书的机器必核锚点清单为空")
        for item in declared:
            if item not in keys:
                problems.append(f"声明的必核锚点未在表格里解析出来：{item}（禁止用剩余项冒充全表）")
        undeclared = sorted(keys - set(declared))
        if undeclared:
            problems.append("表格里有未声明的锚点（声明与表格不一致）：" + "、".join(undeclared))
    if not rows:
        problems.append("作业书里没有解析到任何行级锚点（格式可能已变）")

    for row in rows:
        issue = check_anchor(row, root)
        facts["anchors"].append({**row, "ok": issue is None, "issue": issue})
        if issue:
            problems.append(f"锚点不可核：{issue}")

    for cand in candidate_rows(playbook):
        if cand["kind"] == "unparsed_quote":
            problems.append(f"候选锚点行解析失败：{cand['path']}:{cand['line']}（有行号但引文格式不合法）")
        else:
            facts["manual_items"].append(cand["path"])
    return problems, facts


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="R-27 重建准备度检查（只读）")
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--playbook", type=Path, default=None)
    ap.add_argument("--json-out", type=Path, default=None)
    args = ap.parse_args(argv)
    playbook = args.playbook or args.root / PLAYBOOK_REL
    problems, facts = check(args.root, playbook)
    print(f"pyinstaller={facts.get('pyinstaller')} iscc={'ok' if facts.get('iscc') else 'missing'} "
          f"help_rc={facts.get('help_returncode')} anchors={facts.get('anchor_count', 0)} "
          f"declared={len(facts.get('declared_anchors', []))} artifacts={len(facts['artifacts'])}")
    if facts.get("manual_items"):
        print("待核（非行级，未计为已核）：" + "、".join(facts["manual_items"]))
    for issue in problems:
        print(f"[FAIL] {issue}")
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(
            json.dumps({"ok": not problems, "problems": problems, **facts},
                       ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"RESULT: {'PASS' if not problems else 'FAIL'} ({len(problems)} issue(s))")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
