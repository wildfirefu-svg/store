"""工作树身份快照：把「这一版到底由哪些字节组成」变成可复核的一份 JSON。

goal §11 要求提交「源码/工作树/依赖/知识/模型配置身份清单」；`release-manifest.json` 只覆盖
41 个运行时文件 + 3 个目录，`source_identity` 只有 `head` 与 `dirty` 标记（e356 已写明这一点），
逐文件字节身份缺失。本脚本补这一层：

- 以 `git ls-files`（只读，`--no-optional-locks`）枚举被跟踪文件，逐文件记录 `bytes` 与 `sha256`；
- 对全部条目按 `relpath\\tbytes\\tsha256` 排序后取总摘要 `tree_sha256`；
- 附带元信息：HEAD、分支、dirty 条数、Python 版本、关键依赖版本、知识库主文件的字节身份、
  以及**只记名字不记值**的模型/服务相关环境变量清单（避免密钥进证据）；
- `--check <baseline>` 与既有快照比对，输出新增/删除/改动（最多各 20 条），有差异即 exit 1。

用法：
    python scripts/snapshot_identity.py --out evidence/e387-raw/worktree-identity.json
    python scripts/snapshot_identity.py --check evidence/e387-raw/worktree-identity.json
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "worktree-identity@1"

DEP_PACKAGES = (
    "fastapi", "uvicorn", "pydantic", "chromadb", "sentence-transformers",
    "pypdf", "fpdf2", "pywebview", "pytest", "ruff", "mypy",
)
ENV_NAMES = (
    "BAZI_API_KEY", "BAZI_API_HOST", "BAZI_API_PORT", "BAZI_MCP_PORT", "BAZI_RATE_LIMITS",
    "BAZI_SESSION_TTL", "BAZI_CORS_ORIGINS", "DEEPSEEK_API_KEY", "ANTHROPIC_API_KEY",
)


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            block = fh.read(chunk)
            if not block:
                break
            h.update(block)
    return h.hexdigest()


def git(*args: str) -> str:
    proc = subprocess.run(
        ["git", "--no-optional-locks", *args],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} 失败：{proc.stderr.strip()}")
    return proc.stdout


def tracked_files() -> list[str]:
    out = git("ls-files", "-z")
    return sorted(p for p in out.split("\0") if p)


def walk_files(root: Path) -> list[str]:
    skip = {".git", ".venv", "dist", "build", ".tmp", "__pycache__", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
    found: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in skip]
        for name in filenames:
            rel = (Path(dirpath) / name).relative_to(root).as_posix()
            found.append(rel)
    return sorted(found)


def dep_versions() -> dict[str, str | None]:
    from importlib import metadata

    out: dict[str, str | None] = {}
    for name in DEP_PACKAGES:
        try:
            out[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            out[name] = None
    return out


SOURCE_ROOTS = ("scripts/", "tests/", "static/", "templates/", "installer/", "knowledge-base/", "benchmark/")


def is_source_like(rel: str) -> bool:
    if rel.startswith(SOURCE_ROOTS):
        return True
    return "/" not in rel and rel.endswith(".py")


def untracked_listing() -> tuple[list[str], dict[str, int]]:
    """未跟踪文件里只取「源码类」，其余按顶层目录计数（证据/运行产物不入身份）。"""
    out = git("ls-files", "--others", "--exclude-standard", "-z")
    untracked = sorted(p for p in out.split("\0") if p)
    keep = [p for p in untracked if is_source_like(p)]
    excluded: dict[str, int] = {}
    for p in untracked:
        if is_source_like(p):
            continue
        top = p.split("/", 1)[0] if "/" in p else "(root)"
        excluded[top] = excluded.get(top, 0) + 1
    return keep, dict(sorted(excluded.items(), key=lambda kv: -kv[1]))


def build(root: Path, *, use_git: bool = True) -> dict:
    if use_git:
        tracked = tracked_files()
        extra, excluded = untracked_listing()
        files = sorted(set(tracked) | set(extra))
        tracked_set = set(tracked)
    else:
        files = walk_files(root)
        tracked_set = set(files)
        excluded = {}
    entries = []
    for rel in files:
        p = root / rel
        if not p.is_file():
            continue
        entry = {"path": rel, "bytes": p.stat().st_size, "sha256": sha256_file(p)}
        if rel not in tracked_set:
            entry["tracked"] = False
        entries.append(entry)
    digest = hashlib.sha256(
        "".join(f"{e['path']}\t{e['bytes']}\t{e['sha256']}\n" for e in entries).encode("utf-8")
    ).hexdigest()
    meta: dict = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "python_executable": sys.executable,
        "file_count": len(entries),
        "total_bytes": sum(e["bytes"] for e in entries),
        "tree_sha256": digest,
        "dependencies": dep_versions(),
        "env_present": {name: bool(os.environ.get(name)) for name in ENV_NAMES},
    }
    if use_git:
        meta["untracked_excluded"] = excluded
        try:
            meta["git"] = {
                "head": git("rev-parse", "HEAD").strip(),
                "branch": git("rev-parse", "--abbrev-ref", "HEAD").strip(),
                "dirty_entries": len([ln for ln in git("status", "--porcelain").splitlines() if ln.strip()]),
            }
        except RuntimeError as exc:  # git 不可用时降级，不伪装成功
            meta["git"] = {"error": str(exc)}
    kb = root / "knowledge-base" / "bazi_kb.db"
    if kb.is_file():
        meta["knowledge"] = {"path": "knowledge-base/bazi_kb.db", "bytes": kb.stat().st_size, "sha256": sha256_file(kb)}
    return {"schema": SCHEMA, "meta": meta, "entries": entries}


def compare(baseline: dict, current: dict) -> list[str]:
    problems: list[str] = []
    old = {e["path"]: e for e in baseline.get("entries", [])}
    new = {e["path"]: e for e in current.get("entries", [])}
    added = sorted(set(new) - set(old))
    removed = sorted(set(old) - set(new))
    changed = sorted(p for p in set(old) & set(new) if old[p]["sha256"] != new[p]["sha256"])
    if added:
        problems.append(f"新增 {len(added)} 个文件：" + ", ".join(added[:20]))
    if removed:
        problems.append(f"删除 {len(removed)} 个文件：" + ", ".join(removed[:20]))
    if changed:
        problems.append(f"改动 {len(changed)} 个文件：" + ", ".join(changed[:20]))
    if baseline.get("schema") != current.get("schema"):
        problems.append(f"schema 不同：{baseline.get('schema')} != {current.get('schema')}")
    if not problems and baseline["meta"].get("tree_sha256") != current["meta"].get("tree_sha256"):
        problems.append("条目内容一致但总摘要不同（快照生成逻辑或元信息不一致）")
    return problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="工作树身份快照 / 比对")
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--out", type=Path, help="把快照写到该路径（相对 root）")
    ap.add_argument("--check", type=Path, help="与既有快照比对")
    ap.add_argument("--no-git", action="store_true", help="不调用 git，直接遍历目录（测试用）")
    args = ap.parse_args(argv)
    root = args.root
    snap = build(root, use_git=not args.no_git)
    if args.out:
        out = args.out if args.out.is_absolute() else root / args.out
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(snap, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"wrote {out} ({snap['meta']['file_count']} files, tree_sha256={snap['meta']['tree_sha256'][:16]}…)")
    if args.check:
        base_path = args.check if args.check.is_absolute() else root / args.check
        baseline = json.loads(base_path.read_text(encoding="utf-8"))
        problems = compare(baseline, snap)
        if problems:
            for p in problems:
                print(f"[FAIL] {p}")
            print(f"RESULT: FAIL ({len(problems)} issue(s))")
            return 1
        print(f"RESULT: PASS (与 {base_path.name} 逐文件一致，tree_sha256={snap['meta']['tree_sha256'][:16]}…)")
        return 0
    if not args.out:
        print(json.dumps(snap["meta"], ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
