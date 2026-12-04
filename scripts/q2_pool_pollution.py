"""Q2 候选池污染核查（只读）：剩余身份是否已用于评测运行 / 已有命盘或已发布档案。

输入：
  - `docs/acceptance/.../evidence/e282-raw/identity-inventory.json`（e282 的 111/41/70 清单）
  - `evidence/p081-runs/**`（历史评测运行目录，按 person_id 文本匹配）
  - 产品库（`user_data.default_db_path()` 与仓库根 `bazi_data.db`，只读打开）的 charts / analysis_archives

输出：每个剩余身份的判定（clean / used_in_eval / has_chart / has_published_archive）与证据（run 文件、chart_id、archive 状态）。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "docs" / "acceptance" / "software-delivery" / "r13-2026-10-22"
DATASETS = ROOT / "benchmark" / "datasets"
PERSON_ID_RE = re.compile(r"\b[a-zA-Z]+_\d{8}_[A-Za-z0-9]+\b")


def norm(t: object) -> str:
    s = unicodedata.normalize("NFKC", str(t or ""))
    return "".join(ch for ch in s if ch.isalnum())


def identity_from_birth(birth: dict, gender: object) -> tuple:
    birth = birth or {}
    return (birth.get("year"), birth.get("month"), birth.get("day"), birth.get("hour"),
            birth.get("minute"), norm(gender).lower(), norm(birth.get("place") or birth.get("location") or ""))


def person_id_map() -> dict[str, tuple]:
    out: dict[str, tuple] = {}
    for f in sorted(DATASETS.glob("*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            rec = json.loads(line)
            person = rec.get("person") or {}
            pid = person.get("person_id")
            if pid:
                out[pid] = identity_from_birth(person.get("birth") or {}, person.get("gender"))
    return out


def scan_runs(ids: set[str], run_dir: Path) -> dict[str, list[str]]:
    hits: dict[str, list[str]] = {}
    if not run_dir.exists():
        return hits
    for f in sorted(run_dir.rglob("*")):
        if not f.is_file() or f.suffix.lower() not in (".json", ".jsonl", ".log", ".txt", ".md"):
            continue
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for pid in set(PERSON_ID_RE.findall(text)) & ids:
            hits.setdefault(pid, []).append(str(f.relative_to(ROOT)))
    return hits


def scan_db(path: Path, remaining: set[tuple]) -> dict:
    if not path.exists():
        return {"path": str(path), "exists": False}
    uri = "file:" + str(path).replace(os.sep, "/") + "?mode=ro"
    con = sqlite3.connect(uri, uri=True)
    out = {"path": str(path), "exists": True, "charts": [], "published_archives": []}
    try:
        for chart_id, birth_info in con.execute("select chart_id, birth_info from charts"):
            try:
                info = json.loads(birth_info) if isinstance(birth_info, str) else (birth_info or {})
            except json.JSONDecodeError:
                continue
            gender = info.get("gender")
            key = identity_from_birth(info, gender)
            if key in remaining:
                out["charts"].append({"chart_id": chart_id, "key": list(key)})
        for aid, chart_id, status in con.execute(
                "select id, chart_id, status from analysis_archives where status='published'"):
            out["published_archives"].append({"archive_id": aid, "chart_id": chart_id, "status": status})
    except sqlite3.Error as exc:  # pragma: no cover - schema drift guard
        out["error"] = str(exc)
    finally:
        con.close()
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", required=True)
    ap.add_argument("--inventory", default=str(D / "evidence" / "e282-raw" / "identity-inventory.json"))
    ap.add_argument("--runs", default=str(D / "evidence" / "p081-runs"))
    args = ap.parse_args(argv)

    sys.path.insert(0, str(ROOT))
    from user_data import default_db_path

    inv = json.loads(Path(args.inventory).read_text(encoding="utf-8"))
    remaining_keys = {tuple(item["key"]) for item in inv["remaining_full"]}
    pids = person_id_map()
    pid_to_key = {pid: key for pid, key in pids.items()}
    id_to_pids: dict[tuple, list[str]] = {}
    for pid, key in pid_to_key.items():
        id_to_pids.setdefault(key, []).append(pid)
    remaining_pids = {pid for key in remaining_keys for pid in id_to_pids.get(key, [])}
    run_hits = scan_runs(remaining_pids, Path(args.runs))

    dbs = [scan_db(Path(default_db_path()), remaining_keys), scan_db(ROOT / "bazi_data.db", remaining_keys)]

    items = []
    for key in sorted(remaining_keys, key=str):
        pids_here = id_to_pids.get(key, [])
        used_runs = sorted({f for pid in pids_here for f in run_hits.get(pid, [])})
        charts = sorted({c["chart_id"] for db in dbs if db.get("exists")
                         for c in db["charts"] if tuple(c["key"]) == key})
        verdict = "used_in_eval" if used_runs else ("has_chart" if charts else "clean")
        items.append({"identity": {"year": key[0], "month": key[1], "day": key[2], "hour": key[3],
                                   "minute": key[4], "gender": key[5]},
                      "person_ids": pids_here, "verdict": verdict,
                      "used_in_eval_files": used_runs[:5], "chart_ids": charts[:5]})
    summary = {v: sum(1 for it in items if it["verdict"] == v) for v in ("clean", "used_in_eval", "has_chart")}
    payload = {"remaining_checked": len(items), "summary": summary,
               "db_scan": [{k: v for k, v in db.items() if k != "charts"} for db in dbs],
               "items": items,
               "definition": {"identity": "birth 年月日时分 + 性别 + 归一地点",
                              "used_in_eval": "person_id 出现在 evidence/p081-runs 的任何文本中",
                              "has_chart": "产品库 charts.birth_info 与该身份一致",
                              "note": "只读；p081-runs 文本匹配可能含报告引用，非「模型调用过」的唯一证据"},
               "not_done": ["未核查 archive 冻结档案里的 chart_version 是否也来自这些身份（本脚本按 charts 匹配，archives 只列 published）"]}
    Path(args.out).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print("remaining", len(items), "summary", summary)
    print("saved:", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
