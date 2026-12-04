"""文档里的产物身份是否与实际文件字节一致(只读门禁)。

三条硬规则(2026-11-17 e414 裁定第 3 节):

1. **候选行与解析行分开**。任何「产物路径 + 大小 + 哈希」形态的表格行都是候选行;大小或完整哈希格式
   不合法要报错,不能因为正则没匹配到就当它不存在。
2. **当前义务来自现行 release manifest**。带「现行/当前/发布」小节的文档,该小节必须覆盖 manifest 里
   具名的全部产物,且写完整字节与 SHA-256;缺失、被删或变成节选一律 FAIL,历史行再多也不能替代。
3. **路径按声明严格解析**。文档写相对路径就只核那个路径,缺失即 FAIL;只有裸文件名才在受限目录里查找,
   零匹配或多匹配都拒绝。历史节选(`…`)单独统计为 skipped,不当作当前覆盖。

用法::

    python scripts/check_doc_identity.py [--manifest PATH] [--docs PATH ...] [--root PATH]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ACC = ROOT / "docs/acceptance/software-delivery/r13-2026-10-22"
DEFAULT_MANIFEST = ACC / "release-manifest.json"
DEFAULT_DOCS = [
    ROOT / "README.md",
    ROOT / "docs/user/p11-packaging-checklist.md",
    ACC / "final-acceptance-readiness.md",
    ACC / "delivery-package-checklist.md",
    ACC / "r27-rebuild-playbook.md",
]
ARTIFACT_RE = re.compile(r"`([^`]+\.(?:exe|zip|msi|dmg))`")
CURRENT_HINTS = ("现行", "当前", "发布")
HISTORICAL_HINTS = ("历史", "存档", "archive", "已被取代", "INVALID")
BARE_DIRS = ("dist", "dist/installer")


def sha256_of(path: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
            size += len(chunk)
    return size, digest.hexdigest()


def load_required(manifest: Path) -> list[dict]:
    """现行 manifest 里具名的交付产物 = 当前文档表格的义务来源。"""
    data = json.loads(manifest.read_text(encoding="utf-8"))
    required: list[dict] = []
    bundle = data.get("bundle") or {}
    if bundle.get("exe") and bundle.get("exe_sha256"):
        required.append({"path": bundle["exe"], "sha256": bundle["exe_sha256"],
                         "bytes": bundle.get("exe_bytes")})
    inst = data.get("installer") or {}
    if inst.get("path") and inst.get("sha256"):
        required.append({"path": inst["path"], "sha256": inst["sha256"], "bytes": inst.get("bytes")})
    variant = inst.get("test_variant") or {}
    if variant.get("path") and variant.get("sha256"):
        required.append({"path": variant["path"], "sha256": variant["sha256"],
                         "bytes": variant.get("bytes")})
    return required


def resolve(name: str, root: Path) -> tuple[Path | None, str]:
    """严格解析:声明了相对路径就只认它;裸文件名才在受限目录里唯一查找。"""
    normalized = name.replace("\\", "/")
    if "/" in normalized:
        candidate = root / normalized
        if candidate.is_file():
            return candidate, "declared"
        return None, "declared_missing"
    found = {p.resolve(): p for d in BARE_DIRS if (root / d).is_dir()
             for p in (root / d).glob(f"**/{normalized}") if p.is_file()}
    matches = sorted(found.values())
    if len(matches) == 1:
        return matches[0], "bare_unique"
    if not matches:
        return None, "bare_missing"
    return None, "bare_ambiguous"


def _hash_token(cell: str) -> str:
    token = re.search(r"`([^`]*)`", cell)
    return (token.group(1) if token else cell).strip()


def check(docs: list[Path], root: Path, required: list[dict]) -> dict:
    problems: list[str] = []
    verified: list[str] = []
    skipped: list[str] = []
    sections_with_current_rows: dict[str, set[str]] = {}

    for doc in docs:
        if not doc.is_file():
            problems.append(f"{doc}: 文档不存在")
            continue
        section = ""
        for lineno, line in enumerate(doc.read_text(encoding="utf-8").splitlines(), 1):
            stripped = line.strip()
            if not stripped.startswith("|"):
                if stripped:
                    # 小节标签既可能是标题,也可能是一行普通说明(如「历史产物(仅存档):」)
                    section = stripped
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 3:
                continue
            product, size_cell, hash_cell = cells[0], cells[1], cells[2]
            hit = ARTIFACT_RE.search(product)
            if not hit:
                continue
            name = hit.group(1)
            where = f"{doc.name}:{lineno}"
            historical = any(h in section for h in HISTORICAL_HINTS)
            current = any(h in section for h in CURRENT_HINTS) and not historical

            size_text = size_cell.replace(",", "").replace("_", "").strip()
            if not size_text.isdigit():
                problems.append(f"{where}: 候选行大小格式无效 {size_cell!r}(`{name}`)")
                continue

            token = _hash_token(hash_cell)
            is_excerpt = "…" in token or "..." in token
            if is_excerpt:
                if current:
                    problems.append(f"{where}: 现行产物 `{name}` 只能用完整 SHA-256,不得写节选")
                else:
                    skipped.append(f"{where} `{name}` 节选(未验证)")
                continue
            if not re.fullmatch(r"[0-9a-fA-F]{64}", token):
                problems.append(f"{where}: 哈希格式无效(需 64 位十六进制,实为 {len(token)} 位)")
                continue

            path, how = resolve(name, root)
            if path is None:
                reason = {"declared_missing": "声明路径不存在",
                          "bare_missing": "裸文件名找不到",
                          "bare_ambiguous": "裸文件名多义,拒绝择一"}[how]
                problems.append(f"{where}: {reason} `{name}`")
                continue
            real_size, real_sha = sha256_of(path)
            if real_size != int(size_text) or real_sha != token.lower():
                problems.append(
                    f"{where}: `{path.relative_to(root).as_posix()}` 身份不符,文档写 "
                    f"{int(size_text)} B/{token[:16]}…,实际 {real_size} B/{real_sha[:16]}…"
                )
                continue
            verified.append(f"{where} `{path.relative_to(root).as_posix()}`")
            if current:
                sections_with_current_rows.setdefault(f"{doc.name} :: {section}", set()).add(
                    path.relative_to(root).as_posix()
                )

    for label, covered in sections_with_current_rows.items():
        missing = [r["path"] for r in required if r["path"] not in covered]
        if missing:
            problems.append(f"{label}: 现行产物表缺 {len(missing)} 项: {', '.join(missing)}")

    return {"problems": problems, "verified": verified, "skipped": skipped,
            "current_sections": len(sections_with_current_rows)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="文档产物身份与实际字节一致性检查")
    parser.add_argument("--manifest", type=Path, default=None)
    parser.add_argument("--docs", nargs="*", type=Path, default=None)
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)

    root = args.root
    manifest = args.manifest or (root / DEFAULT_MANIFEST.relative_to(ROOT))
    if not manifest.is_file():
        print(f"[FAIL] 现行 manifest 不存在,无法确定当前产物义务: {manifest}")
        print("RESULT: FAIL (1 issue(s))")
        return 1
    required = load_required(manifest)
    if not required:
        print(f"[FAIL] manifest 未具名任何产物: {manifest}")
        print("RESULT: FAIL (1 issue(s))")
        return 1

    docs = args.docs or [root / p.relative_to(ROOT) if p.is_absolute() else p for p in DEFAULT_DOCS]
    report = check(docs, root, required)
    for problem in report["problems"]:
        print(f"[FAIL] {problem}")
    if report["problems"]:
        print(f"RESULT: FAIL ({len(report['problems'])} issue(s))")
        return 1
    if not report["verified"]:
        print("[FAIL] 没有核验到任何产物行,疑似正则失效或文档格式变化")
        print("RESULT: FAIL (1 issue(s))")
        return 1
    print(f"RESULT: PASS ({len(report['verified'])} 行产物身份与磁盘字节一致;"
          f"{report['current_sections']} 个现行小节覆盖 {len(required)} 项必备产物;"
          f"历史节选 skipped={len(report['skipped'])})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
