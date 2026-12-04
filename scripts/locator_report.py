"""Q3 引文定位层（r193 §5 授权的「定位元数据层」，report-only）。

只做定位，不改规则正文、不改章名、不改生产数据。对每条规则输出五级分类：

- `literal`           原文逐字出现在声明章文件；
- `chapter_confirmed` 声明章名经别名解析后逐字命中（已生效别名，不再算增益）；
- `locator`           原文不在声明章文件，但在**同册单个**其他章文件的某一行命中的定位证据
                      （附文件 sha256、行号、行文本，常见于章文件内含子标题的情形）；
- `multi`             原文在多个章文件命中，需人工定夺；
- `unresolved`        既不在声明章文件、也无其他章文件命中。

输出 JSON（--out）与摘要；不写其他文件、零模型调用。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORPUS = ROOT / "knowledge_base" / "classic_texts"
sys.path.insert(0, str(ROOT / "scripts"))
import check_citation_integrity as cci  # noqa: E402

LEVELS = ("literal", "chapter_confirmed", "locator", "multi", "unresolved")
MIN_LOCATOR_CHARS = 3


def _file_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _locate(text_norm: str, files: list[Path]) -> list[dict]:
    """在章文件的行里找「子标题/短句」型定位证据。"""
    hits: list[dict] = []
    for f in files:
        for no, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            line_norm = cci.norm(line)
            if len(line_norm) < MIN_LOCATOR_CHARS:
                continue
            if line_norm in text_norm:
                hits.append({"file": f.name, "line": no, "text": line.strip()[:80]})
    return hits


def classify_book(book_dir: Path) -> dict:
    rules = json.loads((book_dir / "all_rules.json").read_text(encoding="utf-8"))
    files = sorted(book_dir.glob("raw_*.txt"))
    chapter_files = [f for f in files if f.stem not in cci.WHOLE_BOOK_STEMS]
    by_chapter = {cci.chapter_key(f.stem): f for f in chapter_files}
    texts = {f: cci.norm(f.read_text(encoding="utf-8")) for f in chapter_files}
    shas = {f.name: _file_sha(f) for f in chapter_files}

    counts = {k: 0 for k in LEVELS}
    items: list[dict] = []
    for r in rules:
        rid = r.get("id", "?")
        original = cci.norm(r.get("original_text", ""))
        declared = cci.rule_chapter_key(r.get("source_chapter", ""))
        entry = {"id": rid, "source_chapter": r.get("source_chapter", "")}
        declared_file = by_chapter.get(declared)
        alias_file = by_chapter.get(declared + "总论")
        if declared_file is None:
            # 章名未解析（无同名章文件）：定位层只给候选证据，级别仍 unresolved（T6 待定映射）
            others = [f for f in chapter_files if original and original in texts[f]]
            entry.update(level="unresolved", candidates=[f.name for f in others][:5],
                         locator_lines=_locate(original, chapter_files)[:2],
                         note="声明章名无同名章文件；候选位置仅供定位参考")
        elif original and original in texts[declared_file]:
            entry.update(level="literal", file=declared_file.name, file_sha256=shas[declared_file.name])
        elif alias_file is not None and original in texts[alias_file]:
            entry.update(level="chapter_confirmed", file=alias_file.name, file_sha256=shas[alias_file.name],
                         note="声明章 + 总论 别名逐字命中（已生效别名，不计增益）")
        else:
            others = [f for f in chapter_files if original and original in texts[f]]
            loc = _locate(original, chapter_files)
            if len(others) > 1:
                entry.update(level="multi", candidates=[f.name for f in others], locator_lines=loc[:3])
            elif len(others) == 1:
                entry.update(level="locator", file=others[0].name, file_sha256=shas[others[0].name],
                             declared_file=declared_file.name, locator_lines=loc[:3])
            else:
                entry.update(level="unresolved", declared_file=declared_file.name, locator_lines=loc[:3])
        counts[entry["level"]] += 1
        items.append(entry)
    return {"book": book_dir.name, "rules": len(rules), "counts": counts,
            "file_sha256": shas, "items": items}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", help="报告输出路径")
    ap.add_argument("--limit", type=int, default=2000, help="每册最多列出的明细条数")
    args = ap.parse_args(argv)

    books = sorted(p.parent for p in CORPUS.glob("*/all_rules.json"))
    report = [classify_book(b) for b in books]
    totals = {k: sum(b["counts"][k] for b in report) for k in LEVELS}
    total = sum(totals.values())
    out = {"corpus": str(CORPUS.relative_to(ROOT)), "level_definitions": list(LEVELS),
           "totals": {**totals, "rules": total},
           "books": [{**b, "items": b["items"][:args.limit]} for b in report],
           "note": "定位层只报位置与确认级别，不判定章名归属是否正确，不改任何规则或章文件"}
    for b in report:
        c = b["counts"]
        print(f"{b['book']:<18} rules={b['rules']:<5} literal={c['literal']:<5} "
              f"chapter_confirmed={c['chapter_confirmed']:<3} locator={c['locator']:<4} "
              f"multi={c['multi']:<3} unresolved={c['unresolved']}")
    print(f"TOTAL rules={total} literal={totals['literal']} chapter_confirmed={totals['chapter_confirmed']} "
          f"locator={totals['locator']} multi={totals['multi']} unresolved={totals['unresolved']}")
    if args.out:
        Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        print("saved:", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
