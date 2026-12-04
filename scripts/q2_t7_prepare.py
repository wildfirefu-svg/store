"""Q2 身份清单与 T7 v2 候选准备（只读，零外呼，不替换任何冻结件）。

用法：
  python scripts/q2_t7_prepare.py identity --out <json>
  python scripts/q2_t7_prepare.py v2 --out <json>

identity：跨全部 `benchmark/datasets/*.jsonl` 统计命主身份键（birth 年月日时分+性别+地点归一）、
         开发集（holdout200）已用身份、剩余可用身份，并按文件给出分布；同命主题干 3-gram
         Jaccard≥0.8 重复题对另计（口径同 e263 脚本）。
v2      ：为冻结链 v2 候选绑定当前 canonical 输入与兼容边界（只产清单/说明，不冻结、不替换）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATASETS = ROOT / "benchmark" / "datasets"
D = ROOT / "docs" / "acceptance" / "software-delivery" / "r13-2026-10-22"
HOLDOUT = D / "evidence" / "e209-raw" / "holdout200.jsonl"


def norm(t: str) -> str:
    t = unicodedata.normalize("NFKC", t or "")
    return "".join(ch for ch in t if ch.isalnum())


def grams(t: str, n: int = 3) -> set[str]:
    t = norm(t)
    return {t[i:i + n] for i in range(max(0, len(t) - n + 1))}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def identity_key(case: dict) -> tuple:
    person = case.get("person") or {}
    birth = person.get("birth") or {}
    return (birth.get("year"), birth.get("month"), birth.get("day"), birth.get("hour"),
            birth.get("minute"), (person.get("gender") or "").strip().lower(),
            norm(str(birth.get("place") or "")))


def identity_label(key: tuple) -> str:
    y, mo, d, h, mi, g, _ = key
    return f"{g or '?'}_{y}-{mo:02d}-{d:02d}T{h if h is not None else '?'}:{mi if mi is not None else '?'}"


def load_cases() -> list[dict]:
    out = []
    for f in sorted(DATASETS.glob("*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            rec["_file"] = f.name
            out.append(rec)
    return out


def identity_inventory() -> dict:
    cases = load_cases()
    per_file: dict[str, dict] = {}
    identity_cases: dict[tuple, int] = {}
    identity_files: dict[tuple, set] = {}
    for c in cases:
        key = identity_key(c)
        per_file.setdefault(c["_file"], {"cases": 0, "identities": set()})
        per_file[c["_file"]]["cases"] += 1
        per_file[c["_file"]]["identities"].add(key)
        identity_cases[key] = identity_cases.get(key, 0) + 1
        identity_files.setdefault(key, set()).add(c["_file"])

    dev_keys = set()
    if HOLDOUT.exists():
        for line in HOLDOUT.read_text(encoding="utf-8").splitlines():
            if line.strip():
                dev_keys.add(identity_key(json.loads(line)))

    remaining = sorted(set(identity_cases) - dev_keys, key=identity_label)
    by_gender: dict[str, int] = {}
    for key in identity_cases:
        by_gender[key[5] or "unknown"] = by_gender.get(key[5] or "unknown", 0) + 1

    # 同命主题干重复（口径同 e263 脚本：同命主内 3-gram Jaccard>=0.8）
    by_identity: dict[tuple, list[dict]] = {}
    for c in cases:
        by_identity.setdefault(identity_key(c), []).append(c)
    same_person_pairs = 0
    pair_samples: list[dict] = []
    for key, group in by_identity.items():
        gs = [grams(c.get("question", "")) for c in group]
        for i in range(len(group)):
            for j in range(i + 1, len(group)):
                if jaccard(gs[i], gs[j]) >= 0.8:
                    same_person_pairs += 1
                    if len(pair_samples) < 5:
                        pair_samples.append({"identity": identity_label(key),
                                             "a": group[i].get("case_id"), "b": group[j].get("case_id")})

    return {
        "cases_total": len(cases),
        "identities_total": len(identity_cases),
        "identities_by_gender": by_gender,
        "per_file": {k: {"cases": v["cases"], "identities": len(v["identities"])} for k, v in per_file.items()},
        "dev_identities": len(dev_keys),
        "remaining_identities": len(remaining),
        "remaining_sample": [identity_label(k) for k in remaining[:10]],
        "remaining_full": [{"key": list(k), "cases_in_corpus": identity_cases[k], "files": sorted(identity_files[k])}
                           for k in remaining],
        "same_person_duplicate_pairs": same_person_pairs,
        "same_person_duplicate_samples": pair_samples,
        "definition": {
            "identity_key": "birth.year/month/day/hour/minute + gender + NFKC/去标点后的 place",
            "note": "题面相似不等于同一题；跨文件重复对与连通分量以 e263 的独立盘点为准，此处只做身份口径与同命主重复",
        },
    }


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(*args: str) -> str:
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                              encoding="utf-8", errors="replace").stdout.strip()
    except OSError:
        return ""


def v2_prepare() -> dict:
    cand = D / "r71-phase8-candidate" / "candidate_manifest.json"
    cand_mf = json.loads(cand.read_text(encoding="utf-8")) if cand.exists() else {}
    canonical = {
        "git_head": _git("rev-parse", "HEAD"),
        "git_dirty_files": len([ln for ln in _git("status", "--porcelain").splitlines() if ln.strip()]),
        "bazi_calculator.py": _sha(ROOT / "bazi_calculator.py"),
        "analysis_conditions.py": _sha(ROOT / "analysis_conditions.py"),
        "knowledge-base/bazi_kb.db": _sha(ROOT / "knowledge-base" / "bazi_kb.db"),
        "knowledge-base/gejue.json": _sha(ROOT / "knowledge-base" / "gejue.json"),
        "knowledge-base/gejue_core.json": _sha(ROOT / "knowledge-base" / "gejue_core.json"),
        "knowledge_base/classic_texts/qiongtongbaojian/all_rules.json":
            _sha(ROOT / "knowledge_base" / "classic_texts" / "qiongtongbaojian" / "all_rules.json"),
    }
    for rel in ("data/solar_terms.json", "knowledge-base/solar_terms.json"):
        p = ROOT / rel
        if p.exists():
            canonical[rel] = _sha(p)
    cfg = ROOT / "analysis_conditions.py"
    text = cfg.read_text(encoding="utf-8")
    cp = [ln for ln in text.splitlines() if "CALC_PROFILE" in ln][:1]
    canonical["calc_profile_line"] = cp[0].strip() if cp else ""
    try:
        import iztro_py  # noqa: F401
        version = getattr(iztro_py, "__version__", "unknown")
    except Exception:  # noqa: BLE001
        version = "unavailable"
    canonical["iztro_py_version"] = version
    return {
        "candidate_manifest": str(cand.relative_to(ROOT)) if cand.exists() else None,
        "candidate_manifest_sha256": _sha(cand) if cand.exists() else None,
        "candidate_manifest_keys": sorted(cand_mf.keys()),
        "candidate_revision": cand_mf.get("candidate_revision") or cand_mf.get("version"),
        "frozen_original_note": "原冻结链与八个古籍 blob 仍绑原 commit；本清单只绑定当前 canonical 输入，供另立 v2 版本使用",
        "canonical_inputs": canonical,
        "compatibility_boundary": {
            "live_kb_categories": "knowledge-base/bazi_kb.db 现状分类（gejue 旧类别名）",
            "snapshot_categories": "冻结快照使用细分名（大运流年诀/婚姻断诀/寿元疾厄诀）",
            "rule": "旧类别如需兼容，只在入口/查询合同中显式声明，不回写历史、不为适配旧 snapshot 而升级 canoncial 源",
            "forbidden": ["正式再冻结", "生产库替换", "覆盖历史工件", "改写规则正文"],
        },
        "not_done": ["未冻结", "未替换", "未重建载荷", "未 git 操作"],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=["identity", "v2"])
    ap.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    payload = identity_inventory() if args.mode == "identity" else v2_prepare()
    Path(args.out).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.mode == "identity":
        print("cases", payload["cases_total"], "identities", payload["identities_total"],
              "dev", payload["dev_identities"], "remaining", payload["remaining_identities"],
              "same_person_dup_pairs", payload["same_person_duplicate_pairs"])
    else:
        print("canonical inputs", len(payload["canonical_inputs"]), "candidate", payload["candidate_manifest"])
    print("saved:", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
