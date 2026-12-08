"""受保护数据产物是否被改动，且有没有具名声明（第 48 道门，e483）。

`AGENTS.md` §4 写明「不要修改」被跟踪的数据产物（`knowledge-base/*.json`、`tests/case_db.json`、
`data/*.json`、`benchmark/datasets/*.jsonl`），以及金标准快照 `tests/fixtures/**/*.json`、
`tests/test_charts.json`。但**没有任何门检查这件事**：改了它们，所有对表门照旧全绿——
而金标准快照被「重生成成新行为」正是让测试变成自证的最短路径。

本门的判据：
1. 受保护路径里凡与 `HEAD` 字节不同者，必须在本文件同目录的 `protected-data-declarations.md` 里具名；
2. 声明必须写清「变化类型」（`content` 内容变化 / `eol` 仅行尾变化）、依据（≥8 字符）与**指向一条仍 open 的残留**；
3. 声明了却没变化（陈旧声明）、变化类型与实际不符、残留已结案、重复行，都算问题。

它只判「有没有账」，不判这些改动是否正当——那是 C 类裁定的事。

另有一条与字节无关的绑定：`tests/case_db.json` 必须随附 `tests/case_db.snapshot.json`
（R-58）。数据集是 `calculate_four_pillars` 时代的快照，与 `compute_chart` 交付口径存在漂移；
标注把「sha256 / 生成来源 / 漂移字段 / 适用范围」钉在文件旁边，数据集一改就必须重写标注。
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ACC_DIR = Path("docs/acceptance/software-delivery/r13-2026-10-22")
DECLARATIONS = ACC_DIR / "protected-data-declarations.md"

# 受保护的数据产物（不含 .py 脚本：脚本是代码，另有 reconcile 链路管）
PROTECTED_PATTERNS = (
    "knowledge-base/*.json",
    "tests/fixtures/**/*.json",
    "tests/test_charts.json",
    "tests/case_db.json",
    "data/*.json",
    "benchmark/datasets/*.jsonl",
)

TABLE_HEADER = "| 路径 | 变化 | 依据 | 残留 |"
SNAPSHOT = Path("tests/case_db.snapshot.json")
SNAPSHOT_TARGET = Path("tests/case_db.json")
SNAPSHOT_KEYS = ("snapshot_of", "sha256", "bytes", "generated_by", "applicability", "drift")
VALID_KINDS = ("content", "eol")


def _norm(data: bytes) -> bytes:
    return data.replace(b"\r\n", b"\n")


def _matches(path: str) -> bool:
    p = Path(path)
    if path.startswith("knowledge-base/") and p.suffix == ".json" and "/" not in path[len("knowledge-base/"):]:
        return True
    if path.startswith("tests/fixtures/") and p.suffix == ".json":
        return True
    if path.startswith("benchmark/datasets/") and p.suffix == ".jsonl":
        return True
    return path in {"tests/test_charts.json", "tests/case_db.json"} or (
        path.startswith("data/") and p.suffix == ".json" and "/" not in path[len("data/"):]
    )


def git_changed(root: Path) -> list[str]:
    """工作树里与 HEAD 不同的受保护路径（不含未跟踪文件）。"""
    out = subprocess.run(
        ["git", "-C", str(root), "status", "--porcelain", "--", *PROTECTED_PATTERNS],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if out.returncode != 0:
        raise RuntimeError(f"git status 失败（rc={out.returncode}）：{out.stderr.strip()[:200]}")
    paths = []
    for line in out.stdout.splitlines():
        if not line.strip():
            continue
        status, path = line[:2], line[3:]
        if status.strip() == "??":
            continue  # 未跟踪不算「被改动」
        paths.append(path.strip().strip('"').replace("\\", "/"))
    return sorted(p for p in paths if _matches(p))


def head_bytes(root: Path, path: str) -> bytes | None:
    out = subprocess.run(
        ["git", "-C", str(root), "show", f"HEAD:{path}"],
        capture_output=True,
    )
    return out.stdout if out.returncode == 0 else None


def change_kind(root: Path, path: str, head_reader=None) -> str:
    """`content` = 内容真的变了；`eol` = 只有行尾差异；文件缺失返回 `missing`。"""
    work_path = root / path
    if not work_path.exists():
        return "missing"
    reader = head_reader or (lambda p: head_bytes(root, p))
    head = reader(path)
    if head is None:
        return "content"
    work = work_path.read_bytes()
    if head == work:
        return "identical"
    return "eol" if _norm(head) == _norm(work) else "content"


def parse_declarations(text: str) -> tuple[dict[str, dict], list[str]]:
    """解析声明表；返回 {路径: 行} 与结构问题列表。"""
    problems: list[str] = []
    if TABLE_HEADER not in text:
        return {}, [f"缺少声明表表头：{TABLE_HEADER}"]
    rows: dict[str, dict] = {}
    started = False
    for raw in text.splitlines():
        line = raw.strip()
        if line == TABLE_HEADER:
            started = True
            continue
        if not started:
            continue
        if not line.startswith("|"):
            if rows:
                break
            continue
        cells = [c.strip().strip("`") for c in line.strip("|").split("|")]
        if set("".join(cells)) <= set("-: "):  # 分隔行
            continue
        if len(cells) != 4:
            problems.append(f"声明表列数不是 4：{line[:40]}")
            continue
        path, kind, basis, residue = cells
        if path in rows:
            problems.append(f"声明表重复行：{path}")
            continue
        rows[path] = {"kind": kind, "basis": basis, "residue": residue}
        if kind not in VALID_KINDS:
            problems.append(f"{path}: 变化类型只能是 {'/'.join(VALID_KINDS)}，实得 {kind!r}")
        if len(basis) < 8:
            problems.append(f"{path}: 依据太短（至少写清为什么改、依据哪条裁定）")
        if not re.fullmatch(r"R-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", residue):
            problems.append(f"{path}: 残留列必须是残留编号，实得 {residue!r}")
    return rows, problems


def evaluate(
    root: Path,
    *,
    changed: list[str] | None = None,
    head_reader=None,
    declarations_text: str | None = None,
    open_residues: set[str] | None = None,
) -> tuple[int, list[str], dict[str, int]]:
    changed = git_changed(root) if changed is None else changed
    if declarations_text is None:
        declarations = root / DECLARATIONS
        if not declarations.exists():
            return 1, [f"缺少声明文件：{DECLARATIONS}"], {}
        declarations_text = declarations.read_text(encoding="utf-8")
    rows, problems = parse_declarations(declarations_text)
    if open_residues is None:
        open_residues = _open_residues(root)

    kinds = {p: change_kind(root, p, head_reader) for p in changed}
    for path, kind in kinds.items():
        if kind == "missing":
            problems.append(f"{path}: 受保护产物被删除")
            continue
        if kind == "identical":
            continue
        if path not in rows:
            problems.append(f"{path}: 受保护产物已改动（{kind}）但没有任何声明")
            continue
        row = rows[path]
        if row["kind"] != kind:
            problems.append(f"{path}: 声明写 {row['kind']}，实测 {kind}")
        if row["residue"] not in open_residues:
            problems.append(f"{path}: 指向的残留 {row['residue']} 不存在或已结案")

    for path in rows:
        if path not in kinds or kinds[path] in ("identical",):
            problems.append(f"{path}: 声明了但工作树与 HEAD 一致（陈旧声明）")

    problems.extend(snapshot_problems(root))

    facts = {
        "protected": len(kinds),
        "declared": len(rows),
        "content": sum(1 for k in kinds.values() if k == "content"),
        "eol": sum(1 for k in kinds.values() if k == "eol"),
    }
    return (1 if problems else 0), problems, facts


def snapshot_problems(root: Path) -> list[str]:
    """case_db 快照标注必须与磁盘字节绑定（R-58）。

    只判「标注与文件是否对得上」：缺标注、字段缺失、sha256/bytes 与当前字节不符、
    `snapshot_of` 指错文件，都算问题。不判断漂移数字是否准确——那是测量的事。

    行尾按 `_norm` 归一后比较（e702）：数据集在主工作树是 CRLF、在干净克隆里是 LF，若按
    原始字节比对，同一条标注会在克隆里报假红——那说明「标注绑定的是这台机器的检出」。
    """
    import hashlib
    import json

    manifest = root / SNAPSHOT
    target = root / SNAPSHOT_TARGET
    if not target.exists():
        return [f"{SNAPSHOT_TARGET}: 数据集缺失（快照标注无从绑定）"]
    if not manifest.exists():
        return [f"缺少快照标注：{SNAPSHOT}（数据集与引擎口径漂移必须留档）"]
    try:
        data = json.loads(manifest.read_bytes().decode("utf-8"))
    except (ValueError, UnicodeDecodeError) as exc:
        return [f"{SNAPSHOT}: 不是合法 JSON（{exc}）"]
    if not isinstance(data, dict):
        return [f"{SNAPSHOT}: 顶层必须是对象"]
    problems = [f"{SNAPSHOT}: 缺少字段 {key}" for key in SNAPSHOT_KEYS if not data.get(key)]
    blob = _norm(target.read_bytes())
    if data.get("sha256") != hashlib.sha256(blob).hexdigest():
        problems.append(f"{SNAPSHOT}: sha256 与 {SNAPSHOT_TARGET} 当前字节不符")
    if data.get("bytes") != len(blob):
        problems.append(f"{SNAPSHOT}: bytes 与 {SNAPSHOT_TARGET} 当前字节不符")
    if str(data.get("snapshot_of", "")).replace("\\", "/") != SNAPSHOT_TARGET.as_posix():
        problems.append(f"{SNAPSHOT}: snapshot_of 必须是 {SNAPSHOT_TARGET.as_posix()}")
    return problems


def _open_residues(root: Path) -> set[str]:
    import json

    reg = root / ACC_DIR / "residue-registry.json"
    if not reg.exists():
        return set()
    data = json.loads(reg.read_text(encoding="utf-8"))
    items = data.get("items", data)
    entries = items.values() if isinstance(items, dict) else items
    return {e["id"] for e in entries if isinstance(e, dict) and e.get("status") != "resolved"}


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    root = Path(argv[0]) if argv else Path.cwd()
    try:
        code, problems, facts = evaluate(root)
    except RuntimeError as exc:
        print(f"RESULT: FAIL ({exc})")
        return 1
    for p in problems:
        print(f"[FAIL] {p}")
    if facts:
        print(
            f"protected={facts['protected']} declared={facts['declared']} "
            f"content={facts['content']} eol={facts['eol']}"
        )
    print(f"RESULT: {'PASS' if code == 0 else f'FAIL ({len(problems)} issue(s))'}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
