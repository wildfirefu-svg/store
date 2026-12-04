"""慢门：复核 dist/preserved 下已保全载荷是否仍与保全清单一致（只读，e609）。

用途：r128 / r126 的载荷身份是本项目唯一可追溯的发布血统证据（R-48 之后的体积治理、
R-36 的载荷-清单漂移讨论都以它们为参照点）。保全目录在后续构建、清盘、迁移中可能被
误写或静默损坏，所以对每个 preservation-inventory.json 里的 payload 逐文件复算 sha256。

判据：
- missing / mismatch / extra 任一非空 → FAIL；
- 清单里记录的 payload_bytes 与实际复算总字节不一致 → FAIL；
- RELEASE_MANIFEST.txt 的 copy_sha256 与现盘不符 → FAIL（若清单有该字段）。

输出：标准输出末行为 RESULT: PASS/FAIL；--json-out 给出逐文件明细摘要。
默认（不给 --inventory）自动发现 dist/preserved/*/preservation-inventory.json。
不写任何被复核目录里的文件。
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def check_one(inventory: Path) -> dict:
    meta = json.loads(inventory.read_text(encoding="utf-8"))
    root = inventory.parent
    if "payload" not in meta:
        # 失败构建保全（kind=failed-build-preservation）记的是单个产物，不是整目录清单。
        return {
            "inventory": inventory.as_posix(),
            "root": root.as_posix(),
            "kind": meta.get("kind"),
            "build_id": meta.get("build_id"),
            "skipped": "no payload table (failed-build preservation)",
            "ok": True,
        }
    payload = meta["payload"]
    # 清单里的路径相对于载荷根；保全目录可能是 <dir>/payload/ 布局（r126、r128 都是）。
    base = root / "payload" if (root / "payload").is_dir() else root
    missing: list[str] = []
    mismatch: list[dict] = []
    total = 0
    for rel, exp in sorted(payload.items()):
        target = base / rel
        if not target.is_file():
            missing.append(rel)
            continue
        total += target.stat().st_size
        if target.stat().st_size != exp["bytes"]:
            mismatch.append({"path": rel, "kind": "bytes", "expected": exp["bytes"], "actual": target.stat().st_size})
            continue
        actual = sha256_of(target)
        if actual != exp["sha256"]:
            mismatch.append({"path": rel, "kind": "sha256", "expected": exp["sha256"], "actual": actual})

    seen = set()
    for p in base.rglob("*"):
        if p.is_file():
            seen.add(p.relative_to(base).as_posix())
    extra = sorted(seen - set(payload) - {"preservation-inventory.json", "RELEASE_MANIFEST.txt"})

    recorded_bytes = meta.get("verification", {}).get("payload_bytes")
    rm = meta.get("verification", {}).get("RELEASE_MANIFEST.txt")
    rm_check = None
    if rm and (root / "RELEASE_MANIFEST.txt").is_file():
        actual = sha256_of(root / "RELEASE_MANIFEST.txt")
        rm_check = {"expected": rm["copy_sha256"], "actual": actual, "ok": actual == rm["copy_sha256"]}

    ok = not missing and not mismatch and not extra and (recorded_bytes in (None, total)) and (rm_check is None or rm_check["ok"])
    return {
        "inventory": inventory.as_posix(),
        "root": root.as_posix(),
        "payload_base": base.as_posix(),
        "kind": meta.get("kind"),
        "build_id": meta.get("build_id"),
        "declared_files": len(payload),
        "declared_bytes": recorded_bytes,
        "recomputed_files": len(payload) - len(missing),
        "recomputed_bytes": total,
        "missing": missing,
        "mismatch": mismatch,
        "extra": extra,
        "release_manifest_txt": rm_check,
        "ok": ok,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="复核已保全载荷是否与保全清单一致（只读）")
    ap.add_argument("--inventory", action="append", default=[], help="可重复：preservation-inventory.json 路径；缺省自动发现 dist/preserved/*/")
    ap.add_argument("--json-out", default="")
    args = ap.parse_args(argv)

    inventories = [Path(p) for p in args.inventory]
    if not inventories:
        root = Path(__file__).resolve().parents[1]
        inventories = sorted((root / "dist/preserved").glob("*/preservation-inventory.json"))
        if not inventories:
            print("RESULT: FAIL (no preservation-inventory.json under dist/preserved/)")
            return 1
    reports = [check_one(p) for p in inventories]
    for r in reports:
        if r.get("skipped"):
            print(f"[skip] {r['root']} build_id={r['build_id']} — {r['skipped']}")
            continue
        status = "ok" if r["ok"] else "FAIL"
        print(f"[{status}] {r['root']} build_id={r['build_id']} files={r['declared_files']} "
              f"bytes={r['recomputed_bytes']} missing={len(r['missing'])} "
              f"mismatch={len(r['mismatch'])} extra={len(r['extra'])}")
        for m in r["mismatch"][:5]:
            print(f"    mismatch {m['path']} {m['kind']} expected={m['expected']} actual={m['actual']}")
        for p in r["missing"][:5]:
            print(f"    missing {p}")
        for p in r["extra"][:5]:
            print(f"    extra {p}")
        if r["release_manifest_txt"] is not None:
            print(f"    RELEASE_MANIFEST.txt ok={r['release_manifest_txt']['ok']}")

    if args.json_out:
        Path(args.json_out).write_text(json.dumps(reports, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    bad = [r for r in reports if not r["ok"]]
    if bad:
        print(f"RESULT: FAIL ({len(bad)} of {len(reports)} preserved payload(s) drifted)")
        return 1
    print(f"RESULT: PASS ({len(reports)} preserved payload(s) match their inventories)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
