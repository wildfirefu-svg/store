# -*- coding: utf-8 -*-
"""P081 质量报告生成入口（可复跑，只读运行明细与账本，不发送任何请求）。

e136 裁定 §5.1/§5.3 勘误后口径：
- 空正文 / 纯空白 / 明确 finish_reason=length / 其他失败 **分列**，不再用「触顶」包含关系推断空正文。
- `completion_tokens>=cap` 只作为 **代理率（proxy）**，不代表官方终止原因核证的截断率。
- finish_reason 缺失时记 UNKNOWN，不臆造 stop/length。
- 字符数为**平均值**，并给出范围。
- prompt cache 命中率只证明 provider 提示缓存，不证明 archive_id 正式结论复用。

用法：`python scripts/p081_quality_report.py [--evidence-root DIR] [--out PATH]`
"""
from __future__ import annotations

import argparse
import difflib
import json
import statistics
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EV = ROOT / "docs" / "acceptance" / "software-delivery" / "r13-2026-10-22" / "evidence"
FIXTURES = ROOT / "tests" / "test_charts.json"

KEYWORDS = {
    "用神": ("用神", "喜神", "忌神"),
    "格局": ("格局", "格"),
    "事业": ("事业", "工作", "职业"),
    "财运": ("财运", "财"),
    "婚姻": ("婚姻", "配偶", "感情"),
    "健康": ("健康", "身体"),
    "大运": ("大运",),
    "流年": ("流年",),
}


def ledger_map(ev: Path) -> dict:
    out = {}
    path = ev / "p081-ledger.jsonl"
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        e = json.loads(line)
        if e.get("kind") == "settle" and e.get("call_id"):
            out[e["call_id"]] = {"cost_usd": e.get("cost_usd"),
                                 "estimated": e.get("estimated")}
    return out


def classify(run: dict, cap: int) -> str:
    """优先用明细自带的 content_class；旧批次无该字段时按可核对事实推导。"""
    cls = run.get("content_class")
    if cls:
        return cls
    text = run.get("content") or ""
    fr = run.get("finish_reason")
    if fr == "length":
        return "length_truncated"
    if not text:
        return "empty"
    if not text.strip():
        return "whitespace"
    if fr in (None, "stop"):
        return "ok"
    return "other_failure"


def load_runs(phase_dir: Path) -> list[dict]:
    runs = []
    for path in sorted(phase_dir.glob("*/run*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        data["_path"] = path.as_posix()
        runs.append(data)
    return runs


def consistency(texts: list[str]) -> dict:
    if len(texts) < 2:
        return {"pairs": 0}
    ratios = []
    for i in range(len(texts)):
        for j in range(i + 1, len(texts)):
            ratios.append(difflib.SequenceMatcher(None, texts[i][:1500],
                                                  texts[j][:1500]).ratio())
    return {"pairs": len(ratios),
            "mean_similarity": round(statistics.mean(ratios), 4),
            "min_similarity": round(min(ratios), 4)}


def expected_values(fixtures: list[dict]) -> dict:
    out = {}
    for c in fixtures:
        exp = c.get("expected") or {}
        if isinstance(exp, dict):
            out[c["id"]] = [v for v in exp.values() if isinstance(v, str)]
        elif isinstance(exp, str):
            out[c["id"]] = exp.split()
    return out


def build_report(ev: Path) -> dict:
    fixtures = json.loads(FIXTURES.read_text(encoding="utf-8"))["test_cases"]
    expected = expected_values(fixtures)
    led = ledger_map(ev)
    report = {"generated_at": datetime.now(timezone.utc).isoformat(),
              "generator": "scripts/p081_quality_report.py",
              "metric_notes": {
                  "completion_at_cap_proxy_rate": "completion_tokens>=cap 的代理率，非官方终止原因核证的截断率",
                  "empty_vs_cap": "空正文与触顶分列并给出交集，不作包含关系推断",
                  "finish_reason_missing": "旧批次未采样 finish_reason，统一记 UNKNOWN",
                  "cache_hit": "仅证明 provider 提示缓存命中，不证明 archive_id 正式结论复用",
                  "chars_mean": "平均值；范围由 chars_min/chars_max 给出",
                  "bypass_scope": "P1/P2 为旁路生成（未进入产品档案查询/validator/发布/页面/PDF）",
              },
              "phases": {}, "groups": {}}
    for phase in ("p1", "p2"):
        pdir = ev / "p081-runs" / phase
        if not pdir.exists():
            continue
        runs = load_runs(pdir)
        caps = [c for c in (r.get("max_out_tokens") for r in runs) if isinstance(c, int)]
        cap = sorted(caps)[0] if caps else 8000
        classes = [classify(r, cap) for r in runs]
        texts = [r.get("content") or "" for r in runs]
        chars = [len(t) for t in texts]
        at_cap = [bool(((r.get("usage") or {}).get("completion_tokens") or 0) >= cap)
                  for r in runs]
        empty = [c in ("empty", "whitespace") for c in classes]
        reasons = {}
        for r in runs:
            reasons[str(r.get("finish_reason") or "UNKNOWN")] = reasons.get(
                str(r.get("finish_reason") or "UNKNOWN"), 0) + 1
        report["phases"][phase] = {
            "runs": len(runs),
            "groups": len({r.get("group") for r in runs}),
            "max_out_tokens": cap,
            "content_classes": {k: classes.count(k) for k in sorted(set(classes))},
            "finish_reason_counts": dict(sorted(reasons.items())),
            "empty_content": sum(empty),
            "completion_at_cap": sum(at_cap),
            "empty_and_at_cap_intersection": sum(1 for a, b in zip(at_cap, empty) if a and b),
            "empty_below_cap": sum(1 for a, b in zip(at_cap, empty) if b and not a),
            "completion_at_cap_proxy_rate": round(sum(at_cap) / max(1, len(runs)), 4),
            "chars_mean": round(statistics.mean(chars), 2) if chars else 0,
            "chars_min": min(chars) if chars else 0,
            "chars_max": max(chars) if chars else 0,
            "cost_usd_total": round(sum((led.get(r.get("call_id") or "", {}).get("cost_usd")
                                         or 0) for r in runs), 6),
            "estimated_rows": sum(1 for r in runs
                                 if led.get(r.get("call_id") or "", {}).get("estimated")),
            "cache_hit_token_rate": round(
                sum((r.get("usage") or {}).get("prompt_cache_hit_tokens") or 0 for r in runs)
                / max(1, sum((r.get("usage") or {}).get("prompt_tokens") or 0 for r in runs)), 4),
            "kb_retrieval": {"runs_with_gejue": sum(
                1 for r in runs if (r.get("kb_gejue_count") or 0) > 0),
                "note": "本批全部 kb_gejue_count=0（无检索证据快照）"},
            "candidate_validation_publish": {
                "candidate_validation": sorted({str(r.get("candidate_validation")
                                                   or "UNKNOWN_UNSAMPLED") for r in runs}),
                "publish_status": sorted({str(r.get("publish_status")
                                             or "UNKNOWN_UNSAMPLED") for r in runs})},
        }
        by_group: dict[str, list[str]] = {}
        for r in runs:
            by_group.setdefault(r.get("group") or "?", []).append(r.get("content") or "")
        for gid, gtexts in sorted(by_group.items()):
            kw = {name: round(sum(1 for t in gtexts if any(k in t for k in keys))
                              / len(gtexts), 3) for name, keys in KEYWORDS.items()}
            report["groups"][gid] = {
                "runs": len(gtexts),
                "pillar_hit_rate": {p: round(sum(1 for t in gtexts if p in t) / len(gtexts), 3)
                                    for p in expected.get(gid, [])},
                "keyword_rate": kw,
                "consistency": consistency(gtexts),
                "chars_mean": round(statistics.mean([len(t) for t in gtexts]), 2),
            }
    return report


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--evidence-root", default=str(DEFAULT_EV))
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    ev = Path(args.evidence_root)
    out = Path(args.out) if args.out else ev / "p081-quality-report.json"
    report = build_report(ev)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report["phases"], ensure_ascii=False, indent=2))
    print(f"WROTE {out} ({out.stat().st_size} B)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
