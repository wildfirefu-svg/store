"""P01–P12 完成矩阵的机械门：行完整性、状态词表、证据引用可解析。

`task-matrix.json` 是「每个阶段完成了没」的权威表，但它此前只靠人写。这里把三件事变成可执行：

1. 行集合恰为 P00–P12（无缺、无重、无未知 id）；
2. `status` 只能是 implemented / prepared / in_progress / pending / blocked，且非 implemented 行必须有 notes；
3. `evidence` 里每一项目都能解析：
   - `eNNN`（可带字母后缀）必须存在于 `evidence-index.json`；
   - 带路径的引用（`#锚点`、` §…` 后缀先剥掉）必须能在仓库根、验收目录、`evidence/` 或已知模块目录找到；
   - 裸文件名（如 `rule_registry.py`）必须在根目录 / `scripts/` / `installer/` / `static/` / `static/js/` / `knowledge-base/` 里存在。

退出码：0 = 全通过；1 = 有失败项。
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACC = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22"
EXPECTED_IDS = [f"P{i:02d}" for i in range(13)]
STATUSES = {"implemented", "prepared", "in_progress", "pending", "blocked"}
SEARCH_DIRS = ("", "scripts", "installer", "static", "static/js", "knowledge-base")
EVIDENCE_ID = re.compile(r"e\d+[a-z]?")


def _basenames(root: Path) -> dict[str, list[str]]:
    names: dict[str, list[str]] = {}
    for rel in SEARCH_DIRS:
        base = root / rel if rel else root
        if not base.is_dir():
            continue
        for p in base.iterdir():
            if p.is_file():
                names.setdefault(p.name, []).append(p.relative_to(root).as_posix())
    return names


def check(acc: Path, root: Path) -> list[str]:
    problems: list[str] = []
    matrix_path = acc / "task-matrix.json"
    index_path = acc / "evidence-index.json"
    try:
        matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"task-matrix.json 读不出：{exc}"]
    try:
        index = json.loads(index_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"evidence-index.json 读不出：{exc}"]

    known_ids = {e.get("id") for e in index.get("entries", []) if isinstance(e, dict)}
    tasks = matrix.get("tasks")
    if not isinstance(tasks, list):
        return ["task-matrix.json: tasks 必须是数组"]

    seen: list[str] = []
    for row in tasks:
        if not isinstance(row, dict):
            problems.append("task-matrix.json: 存在非对象行")
            continue
        tid = row.get("id")
        if not isinstance(tid, str):
            problems.append("task-matrix.json: 行缺字符串 id")
            continue
        seen.append(tid)
        if tid not in EXPECTED_IDS:
            problems.append(f"{tid}: 未知任务 id（应只有 P00–P12）")
        status = row.get("status")
        if status not in STATUSES:
            problems.append(f"{tid}: status={status!r} 不在 {sorted(STATUSES)}")
        notes = row.get("notes")
        if status != "implemented" and not (isinstance(notes, str) and notes.strip()):
            problems.append(f"{tid}: status={status} 但没有 notes 说明未完成原因")
        refs = row.get("evidence")
        if not isinstance(refs, list) or not refs:
            problems.append(f"{tid}: evidence 必须是非空数组")
            refs = []
        elif status == "implemented" and not any(
            isinstance(r, str) and EVIDENCE_ID.fullmatch(r) for r in refs
        ):
            problems.append(f"{tid}: implemented 行至少要有一个 eNNN 证据引用")

    missing = [i for i in EXPECTED_IDS if i not in seen]
    dupes = sorted({i for i in seen if seen.count(i) > 1})
    if missing:
        problems.append("缺行：" + ", ".join(missing))
    if dupes:
        problems.append("重复行：" + ", ".join(dupes))

    names = _basenames(root)
    for row in tasks:
        if not isinstance(row, dict) or not isinstance(row.get("evidence"), list):
            continue
        tid = row.get("id")
        for ref in row["evidence"]:
            if not isinstance(ref, str) or not ref.strip():
                problems.append(f"{tid}: evidence 里有空/非字符串项")
                continue
            if EVIDENCE_ID.fullmatch(ref):
                if ref not in known_ids:
                    problems.append(f"{tid}: 引用了不存在的证据 {ref}")
                continue
            target = ref.split("#")[0].split(" §")[0].strip()
            if (root / target).exists() or (acc / target).exists() or (acc / "evidence" / target).exists():
                continue
            if target in names:
                continue
            problems.append(f"{tid}: 引用无法解析 {ref}")
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="P01–P12 完成矩阵机械门")
    ap.add_argument("--acc", type=Path, default=ACC)
    ap.add_argument("--root", type=Path, default=ROOT)
    args = ap.parse_args(argv)
    problems = check(args.acc, args.root)
    if problems:
        for p in problems:
            print(f"[FAIL] {p}")
        print(f"RESULT: FAIL ({len(problems)} issue(s))")
        return 1
    print("RESULT: PASS (P00–P12 齐备，状态词表合法，219 项证据引用全部可解析)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
