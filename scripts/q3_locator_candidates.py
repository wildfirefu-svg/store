"""Q3 定位候选层（r193 §5 授权：只在定位元数据层完善有来源身份的定位候选）。

report-only：不改规则正文、不改章名、不写 knowledge_base、不联网、零模型调用。
对每条**非逐字于声明章**的规则，给出可复核的定位元数据：

- 声明章（`source_chapter`）与声明章文件（若可解析）及其 sha256；
- 实际命中文件 + sha256 + 行号 + 行文本；
- 命中在**规范化文本**中的字符起止（`norm_start`/`norm_end`），规范化定义见
  `scripts/check_citation_integrity.py:norm`（全角/空白归一，非原始字节偏移）；
- 最近的上文子标题行（`subheading`/`subheading_line`/`subheading_distance`）；
- 确认级别 `confidence`：`locator_match_with_subheading` / `locator_match` /
  `ambiguous_multi_file` / `no_locator`。

输出 JSON（--out）与摘要；判据见 T6 裁定：定位层只提供带来源身份的候选，不宣称章名归属已修正。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORPUS = ROOT / "knowledge_base" / "classic_texts"
sys.path.insert(0, str(ROOT / "scripts"))
import check_citation_integrity as cci  # noqa: E402

LEVELS = ("chapter_confirmed", "locator", "multi", "unresolved")
_HEADING_RE = re.compile(r"[：:]$")
MAX_HEADING_CHARS = 24


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _norm_with_lines(path: Path) -> tuple[str, list[int]]:
    """返回规范化整文件文本与每行在规范化文本中的起始偏移。"""
    parts: list[str] = []
    starts: list[int] = []
    offset = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        starts.append(offset)
        norm_line = cci.norm(line)
        parts.append(norm_line)
        offset += len(norm_line)
    return "".join(parts), starts


def _nearest_subheading(lines: list[str], hit_line: int) -> dict:
    """自命中行向上找最近一处「短行 + 以冒号结尾」的子标题。"""
    for no in range(hit_line - 1, 0, -1):
        raw = lines[no - 1].strip()
        if not raw or not _HEADING_RE.search(raw):
            continue
        cand = cci.norm(raw)
        if not cand or len(cand) > MAX_HEADING_CHARS:
            continue
        return {"text": raw, "line": no, "distance": hit_line - no}
    return {}


def build_candidates(book_dir: Path) -> dict:
    rules = json.loads((book_dir / "all_rules.json").read_text(encoding="utf-8"))
    files = sorted(book_dir.glob("raw_*.txt"))
    chapter_files = [f for f in files if f.stem not in cci.WHOLE_BOOK_STEMS]
    by_chapter = {cci.chapter_key(f.stem): f for f in chapter_files}
    # 与检查器同口径（check_citation_integrity，a0bde6e0）：穷通宝鉴复用其 S1 已审定章题修正映射
    corrections = (cci._qiongtong_chapter_corrections() if book_dir.name == "qiongtongbaojian" else {})
    texts = {f.name: cci.norm(f.read_text(encoding="utf-8")) for f in chapter_files}
    shas = {f.name: _sha(f) for f in chapter_files}
    line_cache: dict[str, tuple[str, list[int], list[str]]] = {}

    def _hits(original: str) -> list[dict]:
        found: list[dict] = []
        for f in chapter_files:
            start = texts[f.name].find(original)
            if start < 0:
                continue
            if f.name not in line_cache:
                norm_text, starts = _norm_with_lines(f)
                raw_lines = f.read_text(encoding="utf-8").splitlines()
                line_cache[f.name] = (norm_text, starts, raw_lines)
            _norm_text, starts, raw_lines = line_cache[f.name]
            line_no = 1
            for i, s in enumerate(starts, 1):
                if s <= start:
                    line_no = i
                else:
                    break
            found.append({
                "file": f.name,
                "file_sha256": shas[f.name],
                "line": line_no,
                "line_text": raw_lines[line_no - 1].strip()[:120],
                "norm_start": start,
                "norm_end": start + len(original),
                "subheading": _nearest_subheading(raw_lines, line_no),
            })
        return found

    items: list[dict] = []
    counts = {k: 0 for k in LEVELS}
    literal = 0
    for r in rules:
        original = cci.norm(r.get("original_text", ""))
        declared = cci.rule_chapter_key(r.get("source_chapter", ""))
        declared_file = by_chapter.get(declared)
        if not original:
            continue
        if declared_file is not None and original in texts[declared_file.name]:
            literal += 1
            continue
        alias_file = by_chapter.get(declared + "总论")
        corr_file = by_chapter.get(corrections[declared]) if declared in corrections else None
        via_correction = False
        hits: list[dict] = [] if (alias_file is not None and original in texts[alias_file.name]) else _hits(original)
        if declared_file is not None and alias_file is not None and original in texts[alias_file.name]:
            level = "chapter_confirmed"
            hits = [{"file": alias_file.name, "file_sha256": shas[alias_file.name],
                     "note": "声明章 + 总论 别名逐字命中（已生效别名，不计增益）"}]
        elif corr_file is not None and original in texts[corr_file.name]:
            # 与检查器同口径（check_citation_integrity，a0bde6e0）：命中已审定章题修正映射
            via_correction = True
            level = "chapter_confirmed"
            hits = [{"file": corr_file.name, "file_sha256": shas[corr_file.name],
                     "note": "声明章 + 已审定章题修正逐字命中（classic_supply_identity.chapter_correction_map）"}]
        elif declared_file is None:
            # 与检查器同口径：声明章名无同名章文件 → unresolved；hits 仅作定位候选证据
            level = "unresolved"
        elif len(hits) == 1:
            level = "locator"
        elif len(hits) > 1:
            level = "multi"
        else:
            level = "unresolved"
        if level == "chapter_confirmed":
            confidence = "correction_confirmed" if via_correction else "alias_confirmed"
        elif level == "locator" and hits[0].get("subheading"):
            confidence = "locator_match_with_subheading"
        elif level == "locator":
            confidence = "locator_match"
        elif level == "multi":
            confidence = "ambiguous_multi_file"
        elif hits:
            confidence = "unresolved_name_with_locator_evidence"
        else:
            confidence = "no_locator"
        counts[level] += 1
        items.append({
            "id": r.get("id"),
            "level": level,
            "confidence": confidence,
            "source_chapter": r.get("source_chapter", ""),
            "chapter_name_resolvable": declared_file is not None,
            "declared_file": declared_file.name if declared_file else None,
            "declared_file_sha256": shas.get(declared_file.name) if declared_file else None,
            "original_text_sha256": hashlib.sha256(original.encode("utf-8")).hexdigest(),
            "hits": hits[:5],
        })
    return {"book": book_dir.name, "rules_total": len(rules), "literal": literal, "counts": counts,
            "file_sha256": shas, "items": items}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", help="输出 JSON 路径")
    ap.add_argument("--limit", type=int, default=500, help="每册最多列出的明细条数")
    args = ap.parse_args(argv)

    books = sorted(p.parent for p in CORPUS.glob("*/all_rules.json"))
    reports = [build_candidates(b) for b in books]
    totals = {k: sum(x["counts"][k] for x in reports) for k in LEVELS}
    out = {
        "schema": "q3-locator-candidates@1",
        "status": "report_only_not_applied",
        "corpus": str(CORPUS.relative_to(ROOT)),
        "level_definitions": list(LEVELS),
        "confidence_definitions": [
            "locator_match_with_subheading：单文件命中且能给出上文子标题，可直接人工复核",
            "locator_match：单文件命中但上文无子标题行，仅给行号",
            "ambiguous_multi_file：多个章文件命中，需人工定夺归属",
            "no_locator：全册章文件均无逐字命中",
        ],
        "norm_note": "norm_start/norm_end 是规范化文本（check_citation_integrity.norm）中的字符偏移，不是原始字节偏移；跨行规则按行拼接后的连续文本计算。",
        "totals": {**totals, "items": sum(totals.values())},
        "books": [{**x, "items": x["items"][: args.limit]} for x in reports],
        "allowed": ["作为人工复核定位候选", "供检查器输出五级分类与位置证据"],
        "not_allowed": ["据此改写 source_chapter", "据此重生成章文件", "宣称章名归属已修正", "替代 Q3 章级正确率口径"],
    }
    for x in reports:
        c = x["counts"]
        print(f"{x['book']:<18} literal={x['literal']:<5} confirmed={c['chapter_confirmed']:<3} "
              f"locator={c['locator']:<3} multi={c['multi']:<2} unresolved={c['unresolved']:<3}")
    print(f"TOTAL confirmed={totals['chapter_confirmed']} locator={totals['locator']} "
          f"multi={totals['multi']} unresolved={totals['unresolved']} items={sum(totals.values())}")
    if args.out:
        Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        print("saved:", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
