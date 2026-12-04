"""载荷新鲜度检查：载荷是否晚于它应当包含的全部运行时源码。

背景（R-81，e656）：`installer/build_installer.py` 的 `check_payload_freshness()` 只比较
12 个硬编码顶层文件的 mtime，`knowledge-base/*.py` 这类被运行时导入的模块不在清单里，
于是 r131 载荷缺了 R-66 的别名归一、manifest 仍写 `freshness_ok: true`。

本脚本不改产品源码、不改构建脚本，只把「应当包含的运行时源码」按派生集合算出来，
再用同一口径比较载荷 mtime：

- 派生集合 = `git ls-files` 里的产品面文件（排除 tests/、scripts/、docs/、installer/）
  + 被产品代码 import 的未跟踪根模块（与 `scripts/record_source_identity.py` 同口径）
  + 被产品代码 import 的 `knowledge-base/*.py` 模块；
- 时间基准 = 载荷主程序（默认 `dist/XuanJiZi/XuanJiZi.exe`）的 mtime；
- 判据 = 集合内没有任何源码文件比载荷新；有新的话逐个列出。

输出末行 `RESULT: PASS/FAIL (...)`，可加 `--json-out` 落明细。

边界：只比 mtime，不证明载荷内容与源码一致（内容一致性要靠重建后逐字节核对）；
mtime 在 git checkout 后会变，所以结论只在同一工作树上有效。
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

# 产品面：仓库根与 knowledge-base/ 下的运行时模块；tests/scripts/docs/installer 不进载荷。
EXCLUDE_PREFIXES = ("tests/", "scripts/", "docs/", "installer/", "dist/", "build/")


def _git(args: list[str]) -> str:
    proc = subprocess.run(
        ["git", *args], cwd=REPO, capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    if proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return proc.stdout


def _product_files() -> list[str]:
    out = _git(["ls-files", "*.py"])
    keep = []
    for line in out.splitlines():
        rel = line.strip()
        if not rel or rel.startswith(EXCLUDE_PREFIXES):
            continue
        keep.append(rel)
    return keep


def _imported_untracked_root_modules(tracked: list[str]) -> list[str]:
    """根目录里未被跟踪、但被产品代码 import 的模块（与 record_source_identity 同口径）。"""
    out = _git(["ls-files", "--others", "--exclude-standard", ":(glob)*.py"])
    candidates = [p.strip() for p in out.splitlines() if p.strip() and "/" not in p.strip()]
    text = "\n".join(
        (REPO / rel).read_text(encoding="utf-8", errors="replace") for rel in tracked if (REPO / rel).is_file()
    )
    found = []
    for rel in candidates:
        mod = rel[: -len(".py")]
        if re.search(rf"^\s*(?:from|import)\s+{re.escape(mod)}\b", text, re.MULTILINE):
            found.append(rel)
    return sorted(found)


def _imported_kb_modules(tracked: list[str]) -> list[str]:
    """knowledge-base/*.py 里被产品代码 import 的模块。"""
    kb_dir = REPO / "knowledge-base"
    if not kb_dir.is_dir():
        return []
    text = "\n".join(
        (REPO / rel).read_text(encoding="utf-8", errors="replace") for rel in tracked if (REPO / rel).is_file()
    )
    found = []
    for path in sorted(kb_dir.glob("*.py")):
        mod = path.stem
        if re.search(rf"^\s*(?:from|import)\s+{re.escape(mod)}\b", text, re.MULTILINE):
            found.append(f"knowledge-base/{path.name}")
    return found


def runtime_sources() -> list[str]:
    tracked = _product_files()
    extra = _imported_untracked_root_modules(tracked) + _imported_kb_modules(tracked)
    return sorted(set(tracked) | set(extra))


def main() -> int:
    parser = argparse.ArgumentParser(description="载荷是否晚于全部派生运行时源码")
    parser.add_argument("--payload", default="dist/XuanJiZi/XuanJiZi.exe", help="载荷主程序路径")
    parser.add_argument("--json-out", help="把明细写到该文件")
    args = parser.parse_args()

    payload = (REPO / args.payload) if not Path(args.payload).is_absolute() else Path(args.payload)
    if not payload.is_file():
        print(f"RESULT: FAIL (载荷不存在：{payload})")
        return 1

    payload_mtime = payload.stat().st_mtime
    sources = runtime_sources()
    newer = []
    for rel in sources:
        path = REPO / rel
        if not path.is_file():
            continue
        mtime = path.stat().st_mtime
        if mtime > payload_mtime:
            newer.append({"path": rel, "mtime": datetime.fromtimestamp(mtime).isoformat(timespec="seconds")})

    detail = {
        "payload": str(payload.relative_to(REPO)) if payload.is_relative_to(REPO) else str(payload),
        "payload_mtime": datetime.fromtimestamp(payload_mtime).isoformat(timespec="seconds"),
        "runtime_sources": len(sources),
        "knowledge_base_modules": [p for p in sources if p.startswith("knowledge-base/")],
        "newer_than_payload": newer,
        "verdict": "PASS" if not newer else "FAIL",
    }
    if args.json_out:
        Path(args.json_out).write_text(json.dumps(detail, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if not newer:
        print(
            f"RESULT: PASS (载荷晚于 {len(sources)} 个派生运行时源码文件；payload_mtime={detail['payload_mtime']})"
        )
        return 0

    print(f"载荷 mtime={detail['payload_mtime']}，以下 {len(newer)} 个运行时源码比它新：")
    for item in newer:
        print(f"  - {item['path']}  {item['mtime']}")
    print(f"RESULT: FAIL ({len(newer)} runtime source file(s) newer than payload; derived_set={len(sources)})")
    return 1


if __name__ == "__main__":
    sys.exit(main())
