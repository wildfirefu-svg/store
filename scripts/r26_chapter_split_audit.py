"""R-26 audit: chapter-file split integrity across classic-text chapters (read-only).

Background: the Q3 locator layer (e290) found that 12 rules declaring 「五月丙火」 have their
literal text inside ``raw_113_四月丙火.txt`` under a 「五月丙火：」 sub-heading, while
``raw_114_五月丙火.txt`` holds only the tail. That means distillation cut chapter boundaries
in the wrong place for at least one pair. This script sizes the problem system-wide.

For every chapter file we detect:

* ``foreign_headings``: sub-headings (line ends with 「：」 and looks like 「X月Y火：」 or
  「一、论XX」) whose name does not match the file's own chapter name → another chapter's
  content leaked into this file. Files whose own chapter name cannot be resolved (e.g.
  zipingzhenquan's ``raw_01.txt`` … ``raw_58.txt``) are resolved through the book's
  ``chapter_list.txt``; when even that fails the file is reported as
  ``own_chapter_unresolved`` instead of being counted as leaking.
* ``own_heading_found``: whether the file's expected heading appears at all;
* ``empty``: 0-byte / whitespace-only files (also counted in e268).

``raw_full.txt`` (whole-book dump) is excluded from the audit.

Output is a defect inventory, not a fix: chapter files are tracked data and rewriting them
needs an explicit adjudication (see T6/r181 §5).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOKS = {
    "ditiansui": "knowledge_base/classic_texts/ditiansui",
    "qiongtongbaojian": "knowledge_base/classic_texts/qiongtongbaojian",
    "sanmingtonghui": "knowledge_base/classic_texts/sanmingtonghui",
    "zipingzhenquan": "knowledge_base/classic_texts/zipingzhenquan",
}
DEFAULT_OUT = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22/proposals/r26-chapter-split-audit.json"

# 「X月Y火：」/「X月Y木：」 style sub-headings (穷通宝鉴 pattern)
_MONTH_ELEMENT_RE = re.compile(r"^([正二三四五六七八九十冬臘腊]{1,2}月[甲乙丙丁戊己庚辛壬癸][木火土金水])[:：]\s*$")
# 「一、论XX」style chapter headings (紫平真诠/三命通会 pattern)
_NUMBERED_RE = re.compile(r"^([一二三四五六七八九十百]{1,3})[、.．]\s*(论.+?)\s*$")
# 「1. 二、论阴阳生死」style entries in chapter_list.txt
_LIST_ENTRY_RE = re.compile(r"^\s*(\d+)\s*[.、]\s*(.+?)\s*$")


def _chapter_map(directory: Path) -> dict[int, str]:
    """zipingzhenquan/chapter_list.txt: 「1. 二、论阴阳生死」 → {1: '二、论阴阳生死'}"""
    listing = directory / "chapter_list.txt"
    if not listing.is_file():
        return {}
    mapping: dict[int, str] = {}
    for raw in listing.read_text(encoding="utf-8", errors="replace").splitlines():
        match = _LIST_ENTRY_RE.match(raw)
        if match:
            mapping[int(match.group(1))] = match.group(2).strip()
    return mapping


def own_chapter(path: Path, chapter_map: dict[int, str], text: str = "") -> str | None:
    """raw_113_四月丙火.txt → 四月丙火；raw_01.txt → 首行子标题（回退 chapter_list 序号）；否则 None

    zipingzhenquan 的 ``raw_NN.txt`` 编号沿用原书章序（最大 92），而 ``chapter_list.txt`` 只有 58
    条顺序条目、且跳过了若干章（如「三十、论时说以讹传讹」），因此不能按 ``raw_NN`` 直接索引
    ``chapter_list`` 的第 NN 条；优先取文件自身的首个子标题，取不到才按「文件序号顺序」回退。
    """
    parts = path.stem.split("_", 2)
    if len(parts) >= 3:
        return parts[2]
    if len(parts) == 2 and parts[0] == "raw":
        if parts[1].isdigit():
            found = headings(text)
            if found:
                return found[0]["heading"]  # 文件自带章标题（原书章序）
            return chapter_map.get(int(parts[1]))  # 回退：chapter_list 顺序条目
        return parts[1]  # ditiansui: raw_中和.txt
    index = re.fullmatch(r"raw_(\d+)", path.stem)
    if index and chapter_map:
        return chapter_map.get(int(index.group(1)))
    return None


def headings(text: str) -> list[dict]:
    found = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or len(line) > 24:
            continue
        month = _MONTH_ELEMENT_RE.match(line)
        numbered = _NUMBERED_RE.match(line)
        if month:
            found.append({"line": lineno, "heading": month.group(1), "raw": line})
        elif numbered:
            found.append({"line": lineno, "heading": f"{numbered.group(1)}、{numbered.group(2)}", "raw": line})
    return found


def _norm(name: str) -> str:
    """compare headings ignoring whitespace differences (「三十、 论…」 vs 「三十、论…」)"""
    return re.sub(r"\s+", "", name)


def audit_book(book: str, directory: Path) -> dict:
    chapter_map = _chapter_map(directory)
    files = sorted(p for p in directory.glob("raw_*.txt") if p.is_file() and p.name != "raw_full.txt")
    entries = []
    for path in files:
        text = path.read_text(encoding="utf-8", errors="replace")
        own = own_chapter(path, chapter_map, text)
        found = headings(text)
        if own is None:
            foreign: list[dict] = []
            own_heading = None
        else:
            own_norm = _norm(own)
            foreign = [h for h in found if _norm(h["heading"]) != own_norm
                       and not own_norm.startswith(_norm(h["heading"]))]
            own_heading = any(_norm(h["heading"]) == own_norm for h in found)
        kind = None
        if foreign:
            kind = "aggregated_chapters" if own_heading else "boundary_shift"
        entries.append({
            "file": path.name,
            "chapter": own,
            "chapter_source": "filename" if own and len(path.stem.split("_")) >= 3 else ("chapter_list" if own else None),
            "bytes": path.stat().st_size,
            "lines": text.count("\n") + 1,
            "empty": not text.strip(),
            "own_heading_found": own_heading,
            "headings": found,
            "foreign_headings": foreign,
            "defect_kind": kind,
        })
    leaky = [e for e in entries if e["foreign_headings"]]
    empty = [e for e in entries if e["empty"]]
    unresolved = [e for e in entries if e["chapter"] is None]
    return {
        "book": book,
        "directory": str(directory.relative_to(ROOT)).replace("\\", "/"),
        "chapter_files": len(entries),
        "chapter_source": "filename" if chapter_map and not any(
            len(e["file"].split("_")) >= 3 for e in entries
        ) else "mixed" if chapter_map else "filename",
        "empty_files": [e["file"] for e in empty],
        "files_with_foreign_headings": len(leaky),
        "foreign_heading_total": sum(len(e["foreign_headings"]) for e in leaky),
        "aggregated_chapter_files": [e["file"] for e in leaky if e["defect_kind"] == "aggregated_chapters"],
        "boundary_shift_files": [e["file"] for e in leaky if e["defect_kind"] == "boundary_shift"],
        "own_chapter_unresolved": [e["file"] for e in unresolved],
        "files_missing_own_heading": [
            e["file"] for e in entries if e["own_heading_found"] is False and not e["empty"]
        ],
        "entries": entries,
    }


def build(books: dict[str, str] | None = None) -> dict:
    books = books or BOOKS
    per_book = [audit_book(book, ROOT / rel) for book, rel in books.items()]
    return {
        "schema": "r26-chapter-split-audit@2",
        "generated_from": "knowledge_base/classic_texts/*/raw_*.txt (read-only; raw_full.txt excluded)",
        "books": per_book,
        "summary": {
            "chapter_files": sum(b["chapter_files"] for b in per_book),
            "empty_files": sum(len(b["empty_files"]) for b in per_book),
            "files_with_foreign_headings": sum(b["files_with_foreign_headings"] for b in per_book),
            "foreign_heading_total": sum(b["foreign_heading_total"] for b in per_book),
            "own_chapter_unresolved": sum(len(b["own_chapter_unresolved"]) for b in per_book),
            "files_missing_own_heading": sum(len(b["files_missing_own_heading"]) for b in per_book),
        },
        "limits": [
            "只识别「X月Y火：」与「一、论XX」两类子标题；其它体例的串章不会被发现",
            "书名→章名无法解析时记为 own_chapter_unresolved，不计入串章",
            "同章异名（如「三十九、论偏官」与「三十九、论偏官格」）会被算作外来标题",
            "本审计不改任何文件；修切章需要 T6 授权的数据补丁",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args(argv)
    report = build()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report["summary"], ensure_ascii=False))
    for book in report["books"]:
        if book["files_with_foreign_headings"]:
            print(book["book"], "leaky_files=", book["files_with_foreign_headings"],
                  "foreign_headings=", book["foreign_heading_total"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
