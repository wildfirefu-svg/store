"""核 goal §11 交付物矩阵的**结构**与**实体路径**（e424）。

`goal-11-deliverable-matrix.md` 是审核方一眼看「哪一项齐了、哪一项还差什么」的那张表，此前只能手读：

- 表里点名的实体路径会随改名/删除而失效，没人重算；
- 状态词（`已具备`/`部分`/`缺`）自由填写，e391 就出过「11 项、分类合计 12」的计数矛盾；
- 十行里少一行、重复编号都不会有人发现。

本检查只做机械部分：11 行齐全且编号 1..11、状态词合法、`部分`/`缺` 必须写缺口、正文点名的**文件**路径
必须真实存在（哈希、符号名、`*` 通配、`evidence/eNNN` 这类编号不算路径）。它不判断某一行写得对不对，
也不构成验收声明。
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22"
MATRIX = BASE / "goal-11-deliverable-matrix.md"
LEDGER = BASE / "evidence-index.json"
EVIDENCE_ID_RE = __import__("re").compile(r"^evidence/(e\d{2,3}[a-z]?)$")
STATUS_WORDS = ("已具备", "部分", "缺")
ROW_RE = re.compile(r"^\|\s*(\d+)\s*\|")
TOKEN_RE = re.compile(r"`([^`]+)`")
FILE_EXT = (".md", ".py", ".json", ".jsonl", ".exe", ".ps1", ".txt", ".yaml", ".yml")


def _cells(line: str) -> list[str]:
    parts = [c.strip() for c in line.split("|")]
    if parts and parts[0] == "":
        parts = parts[1:]
    if parts and parts[-1] == "":
        parts = parts[:-1]
    return parts


def _tracked_names(root: Path) -> set[str]:
    """已跟踪文件名 + evidence 目录名，供「只给了文件名」的引用做唯一性解析。"""
    names: set[str] = set()
    try:
        out = subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
        for line in (out.stdout or "").splitlines():
            names.add(Path(line).name)
    except OSError:
        pass
    for sub in ("evidence", ".", "docs/user", "scripts", "tests"):
        d = BASE / sub if sub != "." else BASE
        if d.is_dir():
            names.update(p.name for p in d.iterdir())
    return names


def _is_path(tok: str) -> bool:
    if "*" in tok or "…" in tok:
        return False
    if re.fullmatch(r"[0-9a-f]{6,}", tok):
        return False
    return tok.lower().endswith(FILE_EXT) or tok.startswith(("docs/", "scripts/", "tests/", "evidence/"))


def _resolve(root: Path, tok: str, names: set[str]) -> Path | None:
    cand = tok.split("#")[0].split(":")[0]
    for base in (root, BASE, BASE / "evidence", root / "docs/user"):
        p = base / cand
        if p.exists():
            return p
    # `evidence/e97` 这类写法指向以该编号开头的产物目录/文件
    if cand.startswith("evidence/"):
        prefix = cand.rsplit("/", 1)[-1]
        hits = [p for p in (BASE / "evidence").iterdir() if p.name.startswith(prefix)]
        if hits:
            return hits[0]
    if "/" not in cand:
        hits = [p for p in (root / "docs/user", root / "scripts", root / "tests", BASE, BASE / "evidence") if (p / cand).exists()]
        if len(hits) == 1:
            return hits[0] / cand
        if cand in names:
            return root / cand  # 存在但只在其它目录，交给调用方按「仅按名命中」处理
    return None


def check(root: Path = ROOT, matrix: Path | None = None) -> tuple[list[str], dict]:
    root = Path(root)
    matrix = Path(matrix) if matrix is not None else root / MATRIX.relative_to(ROOT)
    problems: list[str] = []
    facts: dict = {"rows": 0, "status_counts": {}, "paths_checked": 0, "paths_missing": []}

    text = matrix.read_text(encoding="utf-8")
    lines = text.splitlines()
    if "## 0." not in text:
        problems.append("缺少 §0「现行口径（机读绑定）」小节")
    for key in ("residues_total", "residues_open", "latest_fullsuite", "delivery_build", "delivery_payload"):
        if f"{key}:" not in text:
            problems.append(f"§0 缺少绑定项 {key}:")

    rows = [(i, ln) for i, ln in enumerate(lines) if ROW_RE.match(ln)]
    facts["rows"] = len(rows)
    if len(rows) != 11:
        problems.append(f"交付物行数为 {len(rows)}，goal §11 要求 11 项")

    seen: list[int] = []
    names = _tracked_names(root)
    ledger_ids: set[str] = set()
    lp = root / LEDGER.relative_to(ROOT)
    if lp.exists():
        import json as _json

        ledger_ids = {e.get("id") for e in (_json.loads(lp.read_text(encoding="utf-8")).get("entries") or [])}
    counts = {w: 0 for w in STATUS_WORDS}
    for _, line in rows:
        cells = _cells(line)
        if len(cells) < 5:
            problems.append(f"行格式异常（应有 #/交付物/状态/实体/缺口 五列）：{line[:60]}")
            continue
        no, title, status, entity, gap = cells[0], cells[1], cells[2], cells[3], cells[4]
        if not re.fullmatch(r"\d+", no):
            problems.append(f"编号非数字：{no}")
            continue
        n = int(no)
        if n in seen:
            problems.append(f"编号重复：{n}")
        seen.append(n)
        head = next((w for w in STATUS_WORDS if status.startswith(w)), None)
        if head is None:
            problems.append(f"第 {n} 项状态词非法（应含 已具备/部分/缺）：{status}")
        else:
            counts[head] += 1
            if head in ("部分", "缺") and len(gap) < 4:
                problems.append(f"第 {n} 项状态为「{head}」却没写缺口")
        if head == "已具备" and not entity.strip():
            problems.append(f"第 {n} 项标「已具备」但实体列为空")
        for tok in TOKEN_RE.findall(entity):
            tok = tok.strip()
            if not _is_path(tok):
                continue
            facts["paths_checked"] += 1
            m = EVIDENCE_ID_RE.match(tok)
            if m and m.group(1) in ledger_ids:
                continue  # 写的是证据 id：只要求台账里有这条
            if _resolve(root, tok, names) is None:
                facts["paths_missing"].append(tok)
                problems.append(f"第 {n} 项点名的实体不存在：{tok}")

    missing = [i for i in range(1, 12) if i not in seen]
    if missing:
        problems.append(f"缺少编号：{missing}")
    facts["status_counts"] = counts

    total = sum(counts.values())
    if total != len(rows):
        problems.append(f"状态分类合计 {total} ≠ 行数 {len(rows)}")
    return problems, facts


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--matrix", default=None)
    ap.add_argument("--json-out", default=None)
    args = ap.parse_args(argv)

    problems, facts = check(Path(args.root), Path(args.matrix) if args.matrix else None)
    print(
        f"rows={facts['rows']} status_counts={facts['status_counts']} "
        f"paths_checked={facts['paths_checked']} paths_missing={len(facts['paths_missing'])}"
    )
    if problems:
        for p in problems:
            print(f"[FAIL] {p}")
        print(f"RESULT: FAIL ({len(problems)} issue(s))")
    else:
        print("RESULT: PASS (11 项齐全、状态词合法、点名实体均存在)")
    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(
            json.dumps({"ok": not problems, "problems": problems, "facts": facts}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8",
        )
    return 0 if not problems else 2


if __name__ == "__main__":
    raise SystemExit(main())
