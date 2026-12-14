"""给已登记 artifact 追加具名修订（只改 `sha256`/`bytes` 与 `revisions`，不动别的字段）。

台账门（`scripts/check_ledger_consistency.py`）要求每条登记 artifact 的 `sha256` 等于磁盘现状字节。
脚本、JSON 与滚动文档每被改动一次，所有登记过它的旧条目就同时失效——此时合规的更新方式是给**每个**条目
追加一条具名修订记录，保留旧值：

    revisions: [{sha256_previous, sha256_current, bytes_previous, bytes_current,
                 registered_by, round, at, reason}]

`scripts/refresh_rolling_hashes.py` 只覆盖本目录 11 份滚动 Markdown（它按「同一文档只有一个 distinct 登记值」
的既有口径批量刷）；脚本与 JSON 走本工具，因为它们常出现在多轮条目里，且修订链要首尾相接
（`scripts/check_revision_chains.py` 要求同路径的 `prev → cur` 边链头唯一）。

行为：
- `--path` 可重复；没有登记过的路径 → 拒绝（说明它应该是新条目的 artifact，而不是修订）；
- 磁盘 sha256 已等于登记值 → 跳过（幂等，可重复执行）；
- 默认 dry-run，`--apply` 才写；`--receipt` 写收据（排他创建）。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ACC_REL = Path("docs/acceptance/software-delivery/r13-2026-10-22")
DEFAULT_INDEX = ROOT / ACC_REL / "evidence-index.json"
CST = timezone(timedelta(hours=8))


def _digest(path: Path) -> tuple[str, int]:
    data = path.read_bytes()
    return hashlib.sha256(data).hexdigest(), len(data)


def _norm(raw: object) -> str | None:
    if not isinstance(raw, str) or not raw.strip():
        return None
    return raw.strip().replace("\\", "/")


def plan(index_path: Path, paths: list[str], meta: dict, root: Path = ROOT) -> dict:
    """算出每个路径需要追加的修订。返回 {changes, skipped, refused}。"""
    data = json.loads(index_path.read_text(encoding="utf-8"))
    changes: list[dict] = []
    skipped: list[str] = []
    refused: list[str] = []
    for raw in paths:
        rel = _norm(raw)
        if rel is None:
            refused.append(f"非法路径 {raw!r}")
            continue
        target = root / rel
        if not target.is_file():
            refused.append(f"{rel}: 磁盘上不存在")
            continue
        current_sha, current_bytes = _digest(target)
        hits = 0
        for entry in data.get("entries", []):
            for artifact in entry.get("artifacts") or []:
                if not isinstance(artifact, dict) or _norm(artifact.get("path")) != rel:
                    continue
                hits += 1
                recorded = artifact.get("sha256")
                if recorded == current_sha:
                    skipped.append(f"{entry.get('id')}: {rel} 已是现状，无需修订")
                    continue
                if not isinstance(recorded, str) or len(recorded) != 64:
                    refused.append(f"{entry.get('id')}: {rel} 的登记 sha256 缺失或形态异常")
                    continue
                changes.append(
                    {
                        "entry": entry.get("id"),
                        "kind": "artifact",
                        "path": rel,
                        "_raw_path": artifact.get("path"),
                        "sha256_previous": recorded,
                        "sha256_current": current_sha,
                        "bytes_previous": artifact.get("bytes"),
                        "bytes_current": current_bytes,
                        "registered_by": meta["registered_by"],
                        "round": meta["round"],
                        "at": meta["at"],
                        "reason": meta["reason"],
                    }
                )
            single = entry.get("artifact")
            if isinstance(single, dict) and _norm(single.get("path")) == rel:
                hits += 1
                recorded = single.get("sha256")
                if recorded == current_sha:
                    skipped.append(f"{entry.get('id')}: {rel} 的单体 artifact 已是现状，无需修订")
                elif not isinstance(recorded, str) or len(recorded) != 64:
                    refused.append(f"{entry.get('id')}: {rel} 的单体 artifact sha256 缺失或形态异常")
                else:
                    changes.append(
                        {
                            "entry": entry.get("id"),
                            "kind": "single",
                            "path": rel,
                            "_raw_path": single.get("path"),
                            "sha256_previous": recorded,
                            "sha256_current": current_sha,
                            "bytes_previous": single.get("bytes"),
                            "bytes_current": current_bytes,
                            "registered_by": meta["registered_by"],
                            "round": meta["round"],
                            "at": meta["at"],
                            "reason": meta["reason"],
                        }
                    )
            legacy = entry.get("sha256")
            if isinstance(legacy, dict) and any(_norm(key) == rel for key in legacy):
                hits += 1
                recorded = next(v for k, v in legacy.items() if _norm(k) == rel)
                if recorded == current_sha:
                    skipped.append(f"{entry.get('id')}: {rel} 的 sha256 映射已是现状，无需修订")
                elif not isinstance(recorded, str) or len(recorded) != 64:
                    refused.append(f"{entry.get('id')}: {rel} 的 sha256 映射形态异常")
                else:
                    changes.append(
                        {
                            "entry": entry.get("id"),
                            "kind": "map",
                            "path": rel,
                            "sha256_previous": recorded,
                            "sha256_current": current_sha,
                            "registered_by": meta["registered_by"],
                            "round": meta["round"],
                            "at": meta["at"],
                            "reason": meta["reason"],
                        }
                    )
        if hits == 0:
            refused.append(f"{rel}: 台账里没有任何条目登记过它（新文件应进新条目的 artifacts）")
    return {"changes": changes, "skipped": skipped, "refused": refused}


def apply(index_path: Path, plan_result: dict) -> None:
    """就地改写台账：追加 revisions、更新 sha256/bytes。保留原行尾与 indent=2。

    注意：这里必须**重新解析**台账再按 (entry, path) 定位 artifact。第一版把 `plan()` 里解析出来的
    artifact 字典塞进 change 直接改，结果改的是另一份解析对象，落盘时什么也没变——台账仍是旧值。
    同一条目里同一路径可能被登记多次（e118 原样重复、e543/e557 正反斜杠双形态）：每个 change 先按
    原始 path 精确匹配、再退回未消费的归一化匹配，绝不因第一条命中就中断。
    """
    raw = index_path.read_bytes()
    newline = "\r\n" if raw.count(b"\r\n") else "\n"
    data = json.loads(raw.decode("utf-8"))
    by_entry = {entry.get("id"): entry for entry in data.get("entries", []) if isinstance(entry, dict)}
    consumed: set[int] = set()
    for change in plan_result["changes"]:
        entry = by_entry.get(change["entry"])
        if change.get("kind") == "map":
            legacy = entry.get("sha256") or {}
            for key in list(legacy):
                if _norm(key) == change["path"]:
                    legacy[key] = change["sha256_current"]
            entry["sha256"] = legacy
            entry.setdefault("sha256_revisions", []).append(
                {k: v for k, v in change.items() if k not in ("entry", "kind")}
            )
            continue
        artifact = None
        if change.get("kind") == "single":
            candidate = entry.get("artifact") if isinstance(entry, dict) else None
            if isinstance(candidate, dict) and _norm(candidate.get("path")) == change["path"]:
                artifact = candidate
        else:
            candidates = [c for c in ((entry or {}).get("artifacts") or []) if isinstance(c, dict)]
            raw_path = change.get("_raw_path")
            if isinstance(raw_path, str):
                for c in candidates:
                    if id(c) not in consumed and c.get("path") == raw_path:
                        artifact = c
                        break
            if artifact is None:
                for c in candidates:
                    if id(c) not in consumed and _norm(c.get("path")) == change["path"]:
                        artifact = c
                        break
        if artifact is None:
            raise SystemExit(f"台账结构变了：{change['entry']} 里找不到 {change['path']}")
        consumed.add(id(artifact))
        artifact.setdefault("revisions", []).append(
            {k: v for k, v in change.items() if not k.startswith("_") and k not in ("entry", "path", "kind")}
        )
        artifact["sha256"] = change["sha256_current"]
        artifact["bytes"] = change["bytes_current"]
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    if newline == "\r\n":
        text = text.replace("\n", "\r\n")
    handle, tmp = tempfile.mkstemp(dir=str(index_path.parent), suffix=".tmp")
    with os.fdopen(handle, "w", encoding="utf-8", newline="") as stream:
        stream.write(text)
    os.replace(tmp, index_path)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="给已登记 artifact 追加具名修订")
    ap.add_argument("--path", action="append", default=[], help="已登记 artifact 路径（可重复）")
    ap.add_argument("--registered-by", required=True, help="本次修订的登记编号，如 e449")
    ap.add_argument("--round", required=True, help="轮次号")
    ap.add_argument("--reason", required=True, help="为什么改")
    ap.add_argument("--at", default=None, help="时间戳（默认当前 +08:00，秒级）")
    ap.add_argument("--index", type=Path, default=DEFAULT_INDEX)
    ap.add_argument("--root", type=Path, default=ROOT, help="路径解析根（用例用临时目录）")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--receipt", type=Path, default=None)
    args = ap.parse_args(argv)
    if not args.path:
        print("RESULT: FAIL (至少给一个 --path)")
        return 1
    at = args.at or datetime.now(CST).strftime("%Y-%m-%dT%H:%M:%S+08:00")
    meta = {"registered_by": args.registered_by, "round": args.round, "reason": args.reason, "at": at}
    result = plan(args.index, args.path, meta, root=args.root)
    print(f"paths={len(args.path)} changes={len(result['changes'])} skipped={len(result['skipped'])} "
          f"refused={len(result['refused'])}")
    for change in result["changes"]:
        size = ("(sha256 映射)" if change.get("kind") == "map"
                else f"({change['bytes_previous']} → {change['bytes_current']} B)")
        print(f"  [CHANGE] {change['entry']} {change['path']} "
              f"{change['sha256_previous'][:8]}… → {change['sha256_current'][:8]}… {size}")
    for line in result["skipped"]:
        print(f"  [SKIP] {line}")
    for line in result["refused"]:
        print(f"  [REFUSE] {line}")
    if result["refused"]:
        print("RESULT: FAIL (有被拒绝的路径，未写入)")
        return 1
    if not args.apply:
        print("RESULT: PASS (dry-run，未写入；加 --apply 落盘)")
        return 0
    apply(args.index, result)
    if args.receipt is not None:
        receipt = {
            "generated_at": at,
            "registered_by": meta["registered_by"],
            "round": meta["round"],
            "reason": meta["reason"],
            "changes": [{k: v for k, v in c.items() if not k.startswith("_")} for c in result["changes"]],
            "skipped": result["skipped"],
        }
        args.receipt.parent.mkdir(parents=True, exist_ok=True)
        with args.receipt.open("x", encoding="utf-8", newline="\n") as stream:
            json.dump(receipt, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        print(f"receipt={args.receipt}")
    sha, size = _digest(args.index)
    print(f"index sha256={sha} bytes={size}")
    print("RESULT: PASS (已写入)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
