"""机器可核验的引文一致性检查（Q3 的离线可自动化部分）。

对 `knowledge_base/classic_texts/<book>/all_rules.json` 中每条规则的 `original_text`，检查它是否
**字面出现**在该古籍的原文语料里（去空白/标点、统一全半角后比对）：

- 章级（较强）：能按 `source_chapter` 解析到 `raw_*.txt` 单章文件时，只在那一章里查；
- 书级（兜底）：章文件命名不含章名（如 `raw_01.txt`）或章名对不上时，在该书全部原文里查。

只读、零模型调用；`--out` 之外不写任何文件。**不判断引文语义是否被正确使用**。
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORPUS = ROOT / "knowledge_base" / "classic_texts"

_PUNCT_RE = re.compile(r"[\s· -⁯　-〿＀-￯!-/:-@\[-`{-~]")
_DIGIT_PREFIX_RE = re.compile(r"^\d+_")
_NUMBERED_HEADING_RE = re.compile(r"^([一二三四五六七八九十百]{1,3})[、.．]\s*(论.+?)\s*$")


def _qiongtong_chapter_corrections() -> dict[str, str]:
    """加载 S1 已审定的穷通宝鉴章题修正映射（classic_supply_identity.chapter_correction_map）。"""
    identity_path = ROOT / "knowledge-base" / "classic_supply_identity.py"
    if not identity_path.is_file():
        return {}
    spec = importlib.util.spec_from_file_location("classic_supply_identity", identity_path)
    if spec is None or spec.loader is None:
        return {}
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return {
        rule_chapter_key(k): rule_chapter_key(v)
        for k, v in module.chapter_correction_map().items()
    }


def norm(text: str) -> str:
    """统一全半角后去掉空白与标点，只保留可见文字做字面比对。"""
    return _PUNCT_RE.sub("", unicodedata.normalize("NFKC", text or ""))


def chapter_key(stem: str) -> str:
    s = stem[len("raw_"):] if stem.startswith("raw_") else stem
    return norm(_DIGIT_PREFIX_RE.sub("", s))


def rule_chapter_key(source_chapter: str) -> str:
    """规则侧章名同样去掉 `114_` 这类文件编号前缀（r181 §7：两侧归一必须一致）。"""
    return norm(_DIGIT_PREFIX_RE.sub("", str(source_chapter or "")))


# 整书拼接文件不是「章节」，参与章级定位会把同一段文字判成「多章出现」
WHOLE_BOOK_STEMS = {"raw_full"}


def check_book(book_dir: Path) -> dict:
    rules = json.loads((book_dir / "all_rules.json").read_text(encoding="utf-8"))
    files = sorted(book_dir.glob("raw_*.txt"))
    raw_texts = {f: f.read_text(encoding="utf-8") for f in files}
    texts = {f: norm(raw_texts[f]) for f in files}
    chapter_files = [f for f in files if f.stem not in WHOLE_BOOK_STEMS]
    by_chapter: dict[str, str] = {}
    for f in chapter_files:
        key = chapter_key(f.stem)
        if key not in by_chapter or len(texts[f]) > len(by_chapter[key]):
            by_chapter[key] = texts[f]
        bare = f.stem[len("raw_"):] if f.stem.startswith("raw_") else f.stem
        if bare.isdigit():
            # R-20：三命通会 raw_081..099 补零文件名 ↔ 规则 `"81".."99"`
            unpadded = str(int(bare))
            if unpadded not in by_chapter or len(texts[f]) > len(by_chapter[unpadded]):
                by_chapter[unpadded] = texts[f]
            # R-20：子平真诠 raw_NN.txt 正文首行编号章标题索引（存根与完整正文并存时保留较长正文）
            first_line = next((ln.strip() for ln in raw_texts[f].splitlines() if ln.strip()), "")
            if _NUMBERED_HEADING_RE.match(first_line):
                hk = norm(first_line)
                if hk and (hk not in by_chapter or len(texts[f]) > len(by_chapter[hk])):
                    by_chapter[hk] = texts[f]
    whole = "".join(texts[f] for f in files)
    book_corrections = _qiongtong_chapter_corrections() if book_dir.name == "qiongtongbaojian" else {}

    stats = {"rules": len(rules), "chapter_resolved": 0, "chapter_ok": 0,
             "chapter_ok_via_alias": 0, "chapter_mismatch": 0, "book_level_ok": 0,
             "literal_missing": 0, "chapter_mismatch_but_in_book": 0, "not_in_book": 0,
             "generic_multi_chapter": 0,
             # r193 §5：检查器须区分五级定位（与 locator_report.py 同一定义）
             "level_literal": 0, "level_chapter_confirmed": 0, "level_locator": 0,
             "level_multi": 0, "level_unresolved": 0}
    failures: list[dict] = []
    for r in rules:
        rid = r.get("id", "?")
        original = norm(r.get("original_text", ""))
        chapter = rule_chapter_key(r.get("source_chapter", ""))
        src = by_chapter.get(chapter)
        chapter_failed = False
        level = "unresolved"
        corr_key = book_corrections.get(chapter)
        corr_src = by_chapter.get(corr_key) if corr_key else None
        if src is not None:
            stats["chapter_resolved"] += 1
            if original and original in src:
                stats["chapter_ok"] += 1
                level = "literal"
            else:
                # 章名粒度差异：声明「三春甲木」而原文在该书「三春甲木总论」章，或命中已审定章题修正
                alias = by_chapter.get(chapter + "总论")
                hits = [f for f in chapter_files if original and original in texts[f]]
                if alias is not None and original in alias:
                    stats["chapter_ok_via_alias"] += 1
                    level = "chapter_confirmed"
                elif corr_src is not None and original and original in corr_src:
                    stats["chapter_ok_via_alias"] += 1
                    level = "chapter_confirmed"
                elif len(hits) > 1:
                    stats["generic_multi_chapter"] += 1
                    chapter_failed = True
                    level = "multi"
                    failures.append({"id": rid, "kind": "generic_multi_chapter",
                                     "chapter": r.get("source_chapter"),
                                     "files": [f.name for f in hits], "level": "chapter"})
                else:
                    stats["chapter_mismatch"] += 1
                    chapter_failed = True
                    level = "locator" if len(hits) == 1 else "unresolved"
                    kind = "chapter_mismatch_but_in_book" if original and original in whole else "not_in_book"
                    failures.append({"id": rid, "kind": kind,
                                     "chapter": r.get("source_chapter"), "level": "chapter"})
        elif corr_src is not None and original and original in corr_src:
            stats["chapter_resolved"] += 1
            stats["chapter_ok_via_alias"] += 1
            level = "chapter_confirmed"
        if original and original in whole:
            stats["book_level_ok"] += 1
            # 只统计「章级定位失败但书级能查到」；已章级命中的不得再累计（r181 §7）
            if chapter_failed:
                stats["chapter_mismatch_but_in_book"] += 1
        else:
            stats["literal_missing"] += 1
            level = "unresolved"
            failures.append({"id": rid, "kind": "literal_missing",
                             "chapter": r.get("source_chapter"),
                             "original": (r.get("original_text") or "")[:60], "level": "book"})
        stats["level_" + level] += 1
    return {"book": book_dir.name, "raw_files": len(files), "stats": stats,
            "failures": failures[:40], "failure_count": len(failures)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", help="报告输出路径（不传则只打印）")
    args = ap.parse_args(argv)

    books = sorted(p.parent for p in CORPUS.glob("*/all_rules.json"))
    report = [check_book(b) for b in books]
    keys = ["rules", "chapter_resolved", "chapter_ok", "chapter_ok_via_alias",
            "chapter_mismatch", "book_level_ok", "literal_missing",
            "chapter_mismatch_but_in_book", "not_in_book", "generic_multi_chapter",
            "level_literal", "level_chapter_confirmed", "level_locator",
            "level_multi", "level_unresolved"]
    totals = {k: sum(r["stats"][k] for r in report) for k in keys}
    verdict = "PASS" if totals["rules"] and totals["literal_missing"] == 0 else "FAIL"
    out = {"corpus": str(CORPUS.relative_to(ROOT)), "books": report, "totals": totals,
           "verdict": verdict,
           "chapter_resolution_ratio": round(totals["chapter_resolved"] / totals["rules"], 4),
           "chapter_effective_ratio": round(
               (totals["chapter_ok"] + totals["chapter_ok_via_alias"]) / totals["rules"], 4)
           if totals["rules"] else 0.0,
           "note": "字面包含检查；章级仅在章文件可解析时可用；不判断引文语义是否被正确使用"}
    for r in report:
        s = r["stats"]
        print(f"{r['book']:<18} rules={s['rules']:<5} chapter_ok={s['chapter_ok']:<5} "
              f"chapter_mismatch={s['chapter_mismatch']:<3} book_ok={s['book_level_ok']:<5} "
              f"literal_missing={s['literal_missing']}")
    print(f"TOTAL rules={totals['rules']} chapter_ok={totals['chapter_ok']} "
          f"chapter_mismatch={totals['chapter_mismatch']} book_ok={totals['book_level_ok']} "
          f"literal_missing={totals['literal_missing']} "
          f"chapter_resolution={out['chapter_resolution_ratio']:.1%} -> {verdict}")
    print(f"LEVELS literal={totals['level_literal']} chapter_confirmed={totals['level_chapter_confirmed']} "
          f"locator={totals['level_locator']} multi={totals['level_multi']} "
          f"unresolved={totals['level_unresolved']}")
    if args.out:
        Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
        print("saved:", args.out)
    print(f"RESULT: {verdict} ({totals['literal_missing']} 条原文缺失 / {totals['rules']} 条规则)")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
