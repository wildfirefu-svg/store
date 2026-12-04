"""证据双层模型 v2：不可变快照 + 当前文件清单（2026-11-16 e405 裁定批准的目标合同）。

为什么需要旧模型会坏：现在每个 artifact 都与**当前工作树**比较，同一份滚动文档（README、
runbook、decisions）每改一次，引用它的历史条目就要逐个补具名 SHA 修订，随条目数线性增长。

两层职责（裁定第 2 节）：

* 历史快照 `evidence/snapshots/<sha[:2]>/<sha>`：绑定当次实际保存的字节。校验只读快照
  文件本身——存在、大小/SHA 与记录一致；逻辑源文件后来变没变都不影响旧快照。
* 当前清单 `current-artifacts.json`：每个逻辑路径只保留**一份**当前基线。缺项、未知变化、
  清单损坏一律拒绝，绝不因为「观察到漂移」就自动刷新成绿。
* 适用性：旧 PASS 只是历史。清单/收据记录检查器版本（`checker_sha256`），检查器变了以后，
  旧 PASS 不能自动支持当前声明。

本模块只提供合同与只读校验，**不执行现场迁移、不切换默认门禁**（裁定第 5 节）；迁移候选由
`--dry-run-migration` 产出，逐条给出「可恢复 / 取自迁移时采集 / 不可恢复」的判定。

边界：没有外部签名或锚点，只能提供可追溯与意外漂移检测，**不声称防篡改认证**。

用法：
  python scripts/evidence_snapshot.py --repo-root . --acc-root <acceptance> --capture PATH...
  python scripts/evidence_snapshot.py ... --verify-snapshots
  python scripts/evidence_snapshot.py ... --verify-current
  python scripts/evidence_snapshot.py ... --dry-run-migration --out evidence/eNNN-raw/xxx.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

KINDS = {"document", "checker", "test", "payload", "data", "receipt"}
SCHEMA_VERSION = 2


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def checker_identity() -> str:
    """本检查器自身的字节身份：检查器一变，旧 PASS 就不再自动适用。"""
    return sha256_bytes(Path(__file__).read_bytes())


def _read_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def snapshot_path(acc_root: Path, sha: str) -> Path:
    return acc_root / "evidence" / "snapshots" / sha[:2] / sha


def _inside_acc(acc_root: Path, rel: str) -> bool:
    candidate = (acc_root / rel).resolve()
    try:
        candidate.relative_to(acc_root.resolve())
    except ValueError:
        return False
    return True


def capture(acc_root: Path, repo_root: Path, logical_path: str, kind: str, *,
            producer: str, captured_at: str | None = None, dry_run: bool = False) -> dict:
    """把一份字节存进内容寻址快照库，并返回记录（dry_run 只计算不落盘）。"""
    if kind not in KINDS:
        raise ValueError(f"未知 kind：{kind}")
    src = repo_root / logical_path
    if not src.is_file():
        raise FileNotFoundError(f"逻辑路径不存在：{logical_path}")
    data = src.read_bytes()
    sha = sha256_bytes(data)
    dest = snapshot_path(acc_root, sha)
    record = {
        "logical_path": logical_path,
        "kind": kind,
        "snapshot": dest.relative_to(acc_root).as_posix(),
        "sha256": sha,
        "bytes": len(data),
        "captured_at": captured_at or now_iso(),
        "producer": producer,
        "checker_sha256": checker_identity(),
    }
    if dry_run:
        return record
    if dest.exists():
        # 内容寻址：同名对象必须字节一致，绝不覆盖原件。
        existing = dest.read_bytes()
        if sha256_bytes(existing) != sha:
            raise RuntimeError(f"快照对象字节冲突（拒绝覆盖）：{dest}")
    else:
        dest.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=dest.parent, delete=False) as handle:
            handle.write(data)
            tmp = Path(handle.name)
        os.replace(tmp, dest)
    return record


def append_snapshot_record(acc_root: Path, record: dict) -> Path:
    index = acc_root / "evidence-snapshots.json"
    payload = _read_json(index) if index.is_file() else {"schema": SCHEMA_VERSION, "snapshots": []}
    assert isinstance(payload, dict) and isinstance(payload.get("snapshots"), list)
    snapshots = payload["snapshots"]
    key = (record["logical_path"], record["sha256"])
    for existing in snapshots:
        if (existing.get("logical_path"), existing.get("sha256")) == key:
            return index
    snapshots.append(record)
    _atomic_write(index, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    return index


def _atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as handle:
        handle.write(text)
        tmp = Path(handle.name)
    os.replace(tmp, path)


def verify_snapshots(acc_root: Path) -> tuple[list[str], dict]:
    """只校验快照本身；与当前工作树无关。"""
    index = acc_root / "evidence-snapshots.json"
    if not index.is_file():
        return [f"快照索引缺失：{index.name}"], {}
    try:
        payload = _read_json(index)
    except json.JSONDecodeError as exc:
        return [f"快照索引损坏：{exc.msg}"], {}
    if not isinstance(payload, dict) or not isinstance(payload.get("snapshots"), list):
        return ["快照索引结构非法：缺 snapshots 数组"], {}
    problems: list[str] = []
    seen: set[tuple[str, str]] = set()
    for i, rec in enumerate(payload["snapshots"]):
        where = f"snapshots[{i}]"
        if not isinstance(rec, dict):
            problems.append(f"{where}: 不是对象")
            continue
        kind = rec.get("kind")
        if kind not in KINDS:
            problems.append(f"{where}: 未知 kind {kind!r}")
        rel = rec.get("snapshot")
        sha = rec.get("sha256")
        size = rec.get("bytes")
        if not isinstance(rel, str) or not _inside_acc(acc_root, rel):
            problems.append(f"{where}: 快照路径越出归档范围：{rel!r}")
            continue
        if not isinstance(sha, str) or len(sha) != 64:
            problems.append(f"{where}: sha256 非法")
            continue
        key = (str(rec.get("logical_path")), sha)
        if key in seen:
            problems.append(f"{where}: 重复记录 {key}")
        seen.add(key)
        path = acc_root / rel
        if not path.is_file():
            problems.append(f"{where}: 快照文件缺失 {rel}（{rec.get('logical_path')}）")
            continue
        data = path.read_bytes()
        if sha256_bytes(data) != sha:
            problems.append(f"{where}: 快照字节与记录不符 {rel}")
        if isinstance(size, int) and len(data) != size:
            problems.append(f"{where}: 快照大小 {len(data)} ≠ 记录 {size} {rel}")
    stats = {"records": len(payload["snapshots"]), "problems": len(problems)}
    return problems, stats


def verify_current(repo_root: Path, acc_root: Path, manifest_path: Path) -> tuple[list[str], dict]:
    if not manifest_path.is_file():
        return [f"当前清单缺失：{manifest_path.name}"], {}
    try:
        manifest = _read_json(manifest_path)
    except json.JSONDecodeError as exc:
        return [f"当前清单损坏：{exc.msg}"], {}
    if not isinstance(manifest, dict) or not isinstance(manifest.get("entries"), list):
        return ["当前清单结构非法：缺 entries 数组"], {}
    entries = manifest["entries"]
    problems: list[str] = []
    seen: set[str] = set()
    for i, entry in enumerate(entries):
        where = f"entries[{i}]"
        if not isinstance(entry, dict):
            problems.append(f"{where}: 不是对象")
            continue
        logical = entry.get("logical_path")
        kind = entry.get("kind")
        sha = entry.get("sha256")
        size = entry.get("bytes")
        if kind not in KINDS:
            problems.append(f"{where}: 未知 kind {kind!r}")
            continue
        if not isinstance(logical, str):
            problems.append(f"{where}: logical_path 非法")
            continue
        if logical in seen:
            problems.append(f"{where}: 同一逻辑路径出现两次：{logical}")
        seen.add(logical)
        path = repo_root / logical
        if not path.is_file():
            problems.append(f"{where}: 必需文件缺失 {logical}")
            continue
        data = path.read_bytes()
        actual = sha256_bytes(data)
        if isinstance(sha, str) and actual != sha:
            problems.append(f"{where}: 未授权变化 {logical}（清单 {sha[:12]}… ≠ 当前 {actual[:12]}…）")
        if isinstance(size, int) and len(data) != size:
            problems.append(f"{where}: 大小不符 {logical}（{len(data)} ≠ {size}）")
    stats = {"entries": len(entries), "problems": len(problems),
             "checker_sha256": checker_identity()[:12]}
    return problems, stats


def publish_manifest(manifest_path: Path, entries: list[dict], *, reason: str, authorized_by: str,
                     expected_old_sha: str | None = None,
                     receipt_dir: Path | None = None) -> dict:
    """以输入身份核对后的原子方式发布新清单；不因观察到漂移而自动接纳。"""
    if manifest_path.is_file() and expected_old_sha is not None:
        current = sha256_bytes(manifest_path.read_bytes())
        if current != expected_old_sha:
            raise RuntimeError("清单在准备期间被改动（并发/未授权），拒绝发布")
    elif not manifest_path.is_file() and expected_old_sha is not None:
        raise RuntimeError("清单不存在，却被要求核对旧 SHA")
    body = {"schema": SCHEMA_VERSION, "entries": entries}
    _atomic_write(manifest_path, json.dumps(body, ensure_ascii=False, indent=2) + "\n")
    receipt = {
        "manifest_sha256": sha256_bytes(manifest_path.read_bytes()),
        "checker_sha256": checker_identity(),
        "reason": reason,
        "authorized_by": authorized_by,
        "at": now_iso(),
        "entries": len(entries),
    }
    if receipt_dir is not None:
        receipt_dir.mkdir(parents=True, exist_ok=True)
        line = json.dumps(receipt, ensure_ascii=False)
        with (receipt_dir / "current-artifacts-receipts.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(line + "\n")
    return receipt


def receipt_applies(receipt: dict, *, checker_sha256: str | None = None) -> tuple[bool, str]:
    """旧 PASS 是否还能支持当前声明：检查器一变就不自动延续。"""
    declared = receipt.get("checker_sha256")
    current = checker_sha256 or checker_identity()
    if declared != current:
        return False, f"检查器身份已变（{str(declared)[:12]}… ≠ {current[:12]}…），旧 PASS 需重跑"
    return True, "检查器身份一致"


def dry_run_migration(repo_root: Path, acc_root: Path) -> dict:
    """绑定现有台账的只读迁移候选：逐条判「可恢复 / 迁移时采集 / 不可恢复」。"""
    index = acc_root / "evidence-index.json"
    entries = _read_json(index)["entries"]
    rows: list[dict] = []
    for entry in entries:
        for artifact in entry.get("artifacts", []) or []:
            rel = artifact.get("path")
            recorded = artifact.get("sha256")
            if not isinstance(rel, str) or not isinstance(recorded, str):
                continue
            path = repo_root / rel
            if not path.is_file():
                status, current = "UNRECOVERED", None
            else:
                current = sha256_bytes(path.read_bytes())
                status = "CURRENT_BYTES" if current == recorded else "DRIFTED"
            rows.append({
                "evidence_id": entry.get("id"),
                "logical_path": rel,
                "kind": "document" if rel.endswith(".md") else "checker",
                "old_sha256": recorded,
                "current_sha256": current,
                "status": status,
            })
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
    return {
        "generated_at": now_iso(),
        "checker_sha256": checker_identity(),
        "entries": len(entries),
        "artifacts": len(rows),
        "status_counts": counts,
        "rows": rows,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--acc-root", required=True)
    parser.add_argument("--capture", nargs="*", default=None)
    parser.add_argument("--kind", default="document")
    parser.add_argument("--producer", default="manual")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--verify-snapshots", action="store_true")
    parser.add_argument("--verify-current", action="store_true")
    parser.add_argument("--manifest", default=None)
    parser.add_argument("--dry-run-migration", action="store_true")
    parser.add_argument("--out", default=None)
    args = parser.parse_args(argv)

    repo_root = Path(args.repo_root).resolve()
    acc_root = Path(args.acc_root).resolve()
    failed = False

    if args.capture:
        for rel in args.capture:
            record = capture(acc_root, repo_root, rel, args.kind,
                             producer=args.producer, dry_run=args.dry_run)
            print(json.dumps(record, ensure_ascii=False))
            if not args.dry_run:
                append_snapshot_record(acc_root, record)

    if args.verify_snapshots:
        problems, stats = verify_snapshots(acc_root)
        print(f"snapshots={stats.get('records', 0)} problems={len(problems)}")
        for problem in problems:
            print(f"[FAIL] {problem}")
        print("RESULT: " + ("FAIL" if problems else "PASS"))
        failed = failed or bool(problems)

    if args.verify_current:
        manifest = Path(args.manifest).resolve() if args.manifest else acc_root / "current-artifacts.json"
        problems, stats = verify_current(repo_root, acc_root, manifest)
        print(f"current_entries={stats.get('entries', 0)} problems={len(problems)} "
              f"checker={stats.get('checker_sha256', '-')}")
        for problem in problems:
            print(f"[FAIL] {problem}")
        print("RESULT: " + ("FAIL" if problems else "PASS"))
        failed = failed or bool(problems)

    if args.dry_run_migration:
        report = dry_run_migration(repo_root, acc_root)
        text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
        if args.out:
            _atomic_write(Path(args.out), text)
            print(f"migration dry-run written: {args.out}")
        else:
            print(text)
        print(f"status_counts={report['status_counts']}")

    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
