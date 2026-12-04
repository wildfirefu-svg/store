"""按具名清单清理构建/调试残留（默认 dry-run，必须 --apply --confirm 才删）。

安全边界（硬编码）：
- 只允许删除 ALLOWED_ROOTS 之下、且**路径身份已解析**的自有目录；
- 拒绝绝对路径、盘符、`..` 段、根目标、重解析点（symlink/junction）与受保护前缀；
- 未带 --confirm 绝不删除；任一目标被拒则整体拒删。
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

ALLOWED_ROOTS = (".tmp", "build", "dist")

GUARDED_PREFIXES = (
    ".cache",
    ".venv",
    "docs",
    "knowledge-base",
    "knowledge_base",
    "tests",
    "benchmark",
    "installer",
    "scripts",
    "static",
    "templates",
    "node_modules",
    ".git",
)

GUARDED_PATHS = (
    ".cache/jpl/de440s.bsp",
)

# 明确必须保留的子目录（e222 要求保留归档原件）
KEEP_RELATIVE = (".tmp/archive",)


def _parts(rel: str) -> list[str]:
    return [p for p in rel.replace("\\", "/").split("/") if p and p != "."]


def _reject_reason(rel: str) -> str | None:
    raw = rel.replace("\\", "/")
    if not raw.strip():
        return "empty target"
    if raw.startswith("/") or raw.startswith("\\\\"):
        return "absolute path"
    if len(raw) > 1 and raw[1] == ":":
        return "drive-letter path"
    parts = _parts(rel)
    if not parts:
        return "empty target"
    if ".." in parts:
        return "parent traversal ('..')"
    norm = "/".join(parts)
    if any(norm == g or norm.startswith(g + "/") for g in GUARDED_PREFIXES):
        return "guarded path"
    if any(norm == g or norm.startswith(g + "/") for g in GUARDED_PATHS):
        return "guarded path"
    if not any(norm == r or norm.startswith(r + "/") for r in ALLOWED_ROOTS):
        return "outside allowed roots (.tmp/build/dist)"
    if norm in ALLOWED_ROOTS:
        return "root target not allowed (name an own subdirectory)"
    if any(norm == k or norm.startswith(k + "/") for k in KEEP_RELATIVE):
        return "kept by policy (archive must be preserved)"
    return None


def _has_reparse_point(path: Path) -> bool:
    try:
        return path.is_symlink() or bool(os.path.islink(path))
    except OSError:
        return True


def _resolved_within(path: Path) -> bool:
    try:
        resolved = path.resolve(strict=False)
        root = ROOT.resolve()
        return resolved == root or root in resolved.parents
    except OSError:
        return False


def is_guarded(rel: str) -> bool:
    parts = _parts(rel)
    if not parts:
        return True
    norm = "/".join(parts)
    return any(norm == g or norm.startswith(g + "/") for g in GUARDED_PREFIXES + GUARDED_PATHS)


def is_allowed(rel: str) -> bool:
    return _reject_reason(rel) is None


def _size(path: Path) -> tuple[int, int]:
    if not path.exists():
        return 0, 0
    if path.is_file():
        return 1, path.stat().st_size
    files = bytes_ = 0
    for p in path.rglob("*"):
        try:
            if p.is_file():
                files += 1
                bytes_ += p.stat().st_size
        except OSError:
            continue
    return files, bytes_


def plan(targets: list[str]) -> tuple[list[dict], list[dict]]:
    ok: list[dict] = []
    rejected: list[dict] = []
    for rel in targets:
        reason = _reject_reason(rel)
        norm = "/".join(_parts(rel))
        if reason:
            rejected.append({"path": str(rel), "normalized": norm, "reason": reason})
            continue
        p = ROOT / norm
        if p.exists() and _has_reparse_point(p):
            rejected.append({"path": str(rel), "normalized": norm, "reason": "reparse point (symlink/junction)"})
            continue
        if not _resolved_within(p):
            rejected.append({"path": str(rel), "normalized": norm, "reason": "resolved path escapes workspace"})
            continue
        files, bytes_ = _size(p)
        ok.append({"path": norm, "exists": p.exists(), "files": files, "bytes": bytes_})
    return ok, rejected


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="clean named build/debug residue (dry-run by default)")
    ap.add_argument("--targets", nargs="+", required=True, help="相对于仓库根的具名子目录")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--confirm", action="store_true")
    args = ap.parse_args(argv)

    ok, rejected = plan(args.targets)
    for r in rejected:
        print(f"[REJECT] {r['path']}: {r['reason']}", file=sys.stderr)
    print(f"allowed={len(ok)} rejected={len(rejected)} files={sum(e['files'] for e in ok)} bytes={sum(e['bytes'] for e in ok)}")
    if not args.apply:
        print("DRY-RUN: nothing deleted")
        return 0 if not rejected else 2
    if not args.confirm:
        print("REFUSED: --apply requires --confirm", file=sys.stderr)
        return 2
    if rejected:
        print("REFUSED: plan contains rejected targets", file=sys.stderr)
        return 2

    for e in sorted(ok, key=lambda x: -len(x["path"])):
        p = ROOT / e["path"]
        if _reject_reason(e["path"]) or _has_reparse_point(p) or not _resolved_within(p):
            print(f"REFUSED at delete time: {e['path']}", file=sys.stderr)
            return 2
        if not p.exists():
            continue
        shutil.rmtree(p) if p.is_dir() else p.unlink()
        print(f"deleted {e['path']}")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
