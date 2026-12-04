"""门：复核交付装机产物（安装器 / 载荷 exe）现场字节是否仍是登记的那一份（只读，e611）。

用途：goal §11 第 1 项「安装产物及其 SHA-256」是审核方最先核对的一格，此前只能人读
`release-manifest.json` 与 `dist/installer/manifest-*.json`。文件被重命名、被后续构建覆盖、
被保全拷贝出错时，清单里写的 sha256 依然"看起来对"。本门把三件事变成现场判据：

1. 已发布集（`release-manifest.json` 的 `installer` / `installer.test_variant` / `bundle`）：
   磁盘上必须有候选文件与之逐字节相同（先看登记路径，再看 `dist/preserved/*/` 下的保全拷贝）。
2. `dist/installer/manifest-*.json` 每份自带 `setup_sha256` / `setup_bytes`：登记文件在场时必须一致；
   不在场只记 skip（构建目录会被清理，缺席不等于漂移）。
3. 最新一份 manifest 的 `app_exe_sha256` / `app_exe_bytes` 与 `dist/XuanJiZi/XuanJiZi.exe` 一致
   （最新构建的载荷 exe 就是它自己的产物）。

判据：任一条「文件在场但与登记不符」或「已发布集找不到任何匹配候选」→ FAIL。
输出：标准输出末行为 RESULT: PASS/FAIL；`--json-out` 给出逐项明细。
不改任何被复核文件。
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

PAYLOAD_EXE = Path("dist/XuanJiZi/XuanJiZi.exe")


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def candidates(root: Path, recorded: str) -> list[Path]:
    """登记路径优先，其后是同名文件在 dist/preserved 下的保全拷贝。"""
    recorded_path = root / recorded
    found = [recorded_path] if recorded_path.is_file() else []
    name = Path(recorded).name
    found.extend(sorted(p for p in (root / "dist/preserved").rglob(name) if p.is_file() and p != recorded_path))
    return found


def match_any(root: Path, recorded: str, sha256: str | None, size: int | None) -> dict:
    tried = []
    for path in candidates(root, recorded):
        actual_bytes = path.stat().st_size
        if size is not None and actual_bytes != size:
            tried.append({"path": path.relative_to(root).as_posix(), "result": "bytes", "actual_bytes": actual_bytes})
            continue
        actual_sha = sha256_of(path)
        if sha256 is not None and actual_sha != sha256:
            tried.append({"path": path.relative_to(root).as_posix(), "result": "sha256", "actual_sha256": actual_sha})
            continue
        tried.append({"path": path.relative_to(root).as_posix(), "result": "ok"})
        return {"recorded": recorded, "sha256": sha256, "bytes": size, "matched": path.relative_to(root).as_posix(), "tried": tried, "ok": True}
    return {"recorded": recorded, "sha256": sha256, "bytes": size, "matched": None, "tried": tried, "ok": False}


def check_released(root: Path, manifest: dict) -> list[dict]:
    items = []
    installer = manifest.get("installer", {})
    for key in ("", "test_variant", "noreg_variant"):
        entry = installer if key == "" else installer.get(key)
        if not isinstance(entry, dict) or not entry.get("path"):
            continue
        label = "installer" + (f".{key}" if key else "")
        items.append({"label": label, **match_any(root, entry["path"], entry.get("sha256"), entry.get("bytes"))})
    bundle = manifest.get("bundle", {})
    if bundle.get("exe_sha256"):
        # bundle.path 是构建目录里的工作副本，后续构建会覆盖它；登记路径只是首选候选。
        items.append({"label": "bundle.exe", **match_any(root, bundle.get("exe") or bundle.get("path", ""), bundle["exe_sha256"], bundle.get("exe_bytes"))})
    return items


def check_manifests(root: Path) -> list[dict]:
    reports = []
    for path in sorted((root / "dist/installer").glob("manifest-*.json")):
        meta = json.loads(path.read_text(encoding="utf-8"))
        setup = Path(meta.get("setup", ""))
        setup_path = setup if setup.is_absolute() else root / setup
        report = {
            "manifest": path.relative_to(root).as_posix(),
            "build_id": meta.get("build_id"),
            "variant": meta.get("variant"),
            "setup": setup.as_posix(),
            "setup_sha256": meta.get("setup_sha256"),
            "setup_bytes": meta.get("setup_bytes"),
            "app_exe_sha256": meta.get("app_exe_sha256"),
            "app_exe_bytes": meta.get("app_exe_bytes"),
        }
        if not setup_path.is_file():
            report.update({"present": False, "ok": True, "note": "setup not on disk (build dir cleaned)"})
            reports.append(report)
            continue
        report["present"] = True
        actual_bytes = setup_path.stat().st_size
        actual_sha = sha256_of(setup_path)
        report["actual_bytes"] = actual_bytes
        report["actual_sha256"] = actual_sha
        report["ok"] = actual_sha == meta.get("setup_sha256") and actual_bytes == meta.get("setup_bytes")
        reports.append(report)
    return reports


def check_current_payload(root: Path, manifests: list[dict]) -> dict | None:
    present = [m for m in manifests if m.get("present") and m.get("variant") == "default"]
    if not present or not (root / PAYLOAD_EXE).is_file():
        return None
    newest = present[-1]
    payload = root / PAYLOAD_EXE
    actual_bytes = payload.stat().st_size
    actual_sha = sha256_of(payload)
    return {
        "manifest": newest["manifest"],
        "build_id": newest["build_id"],
        "recorded_sha256": newest["app_exe_sha256"],
        "recorded_bytes": newest["app_exe_bytes"],
        "actual_sha256": actual_sha,
        "actual_bytes": actual_bytes,
        "ok": actual_sha == newest["app_exe_sha256"] and actual_bytes == newest["app_exe_bytes"],
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="复核装机产物字节身份是否与登记一致（只读）")
    ap.add_argument("--manifest", default="", help="release-manifest.json 路径；缺省用 r13 验收目录下那份")
    ap.add_argument("--root", default="", help="被复核仓库根；缺省为脚本上一级目录（负向自检时指向隔离副本）")
    ap.add_argument("--json-out", default="")
    args = ap.parse_args(argv)

    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[1]
    manifest_path = Path(args.manifest) if args.manifest else root / "docs/acceptance/software-delivery/r13-2026-10-22/release-manifest.json"
    if not manifest_path.is_file():
        print(f"RESULT: FAIL (release manifest not found: {manifest_path})")
        return 1

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    released = check_released(root, manifest)
    manifests = check_manifests(root)
    current = check_current_payload(root, manifests)

    for item in released:
        status = "ok" if item["ok"] else "FAIL"
        target = item["matched"] or "<no candidate matched>"
        print(f"[{status}] released {item['label']} {item['recorded']} -> {target}")
        for tried in item["tried"]:
            if tried["result"] != "ok":
                print(f"    tried {tried['path']} -> {tried['result']} { {k: v for k, v in tried.items() if k in ('actual_bytes', 'actual_sha256')} }")

    for report in manifests:
        if not report["present"]:
            print(f"[skip] {report['manifest']} build_id={report['build_id']} — {report['note']}")
        else:
            status = "ok" if report["ok"] else "FAIL"
            print(f"[{status}] {report['manifest']} build_id={report['build_id']} sha256={report['actual_sha256']} bytes={report['actual_bytes']}")

    if current is not None:
        status = "ok" if current["ok"] else "FAIL"
        print(f"[{status}] current payload exe {PAYLOAD_EXE.as_posix()} sha256={current['actual_sha256']} bytes={current['actual_bytes']} (build_id={current['build_id']})")

    report = {"release_manifest": manifest_path.as_posix(), "released": released, "installer_manifests": manifests, "current_payload": current}
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    bad = [item["label"] for item in released if not item["ok"]]
    bad += [report["manifest"] for report in manifests if report["present"] and not report["ok"]]
    if current is not None and not current["ok"]:
        bad.append("current_payload")
    if bad:
        print(f"RESULT: FAIL ({len(bad)} artifact identity mismatch(es): {', '.join(bad)})")
        return 1
    checked = len([r for r in manifests if r["present"]]) + len(released) + (1 if current else 0)
    print(f"RESULT: PASS ({checked} artifact(s) match their recorded sha256/bytes; "
          f"released={len(released)} installer_manifests={len(manifests)} current_payload={'yes' if current else 'no'})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
