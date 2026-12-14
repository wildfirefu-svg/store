"""一次具名构建的「开工前」前置检查（e428）。

为什么需要：2026-11-17 的候选构建 `20261117r127` 提交 64 秒后被 PyInstaller 拒绝——
`dist/XuanJiZi` 非空，COLLECT 阶段直接以退出码 1 结束。按作业书的**一次消费**规则，这次
额度已经用掉。PyInstaller 的严格不是缺陷；缺陷是作业书里没有「开工前先看输出目录」这一步，
额度被一条注定失败的命令消费了。

本脚本把三件可预见的事变成事先能跑出来的检查：
  1. 输出目录 `dist/XuanJiZi` 非空时，必须有**具名授权**（`--authorization-ref` 指向 root 内
     一份写明该 build-id 的裁定/授权文件），否则拒绝开工；
  2. 即将被覆盖的载荷必须已有一份**可复原的完整保全**：`dist/preserved/*` 的清单自洽
     （ok/无 missing/extra/mismatch/copied==declared），目录实际文件数与字节数等于清单，
     副本 `payload/XuanJiZi.exe` 与当前载荷同哈希，`RELEASE_MANIFEST.txt` 同哈希；
  3. 目标安装器身份不得已存在（`XuanJiZi-Setup-<version>-<build-id>{,-noreg}.exe`），
     且 build-id 不得等于现行交付身份（禁止同身份覆盖）。

边界：只证明「现在提交这条构建不会因为可预见的原因白烧额度」；不运行 PyInstaller、不改任何
产物、不判断构建能否成功，也不构成对构建的授权。`--root` 贯穿全部路径解析。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_REL = Path("dist/XuanJiZi")
PAYLOAD_REL = OUTPUT_REL / "XuanJiZi.exe"
PRESERVED_REL = Path("dist/preserved")
INSTALLER_DIR_REL = Path("dist/installer")
RELEASE_MANIFEST_REL = Path("docs/acceptance/software-delivery/r13-2026-10-22/release-manifest.json")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_stats(path: Path) -> tuple[int, int]:
    files = [p for p in path.rglob("*") if p.is_file()]
    return len(files), sum(p.stat().st_size for p in files)


def resolve_in_root(root: Path, raw: str) -> Path | None:
    """授权文件只能取自 root 内；绝对路径越界、`..` 逃逸一律拒绝。"""
    rel = raw.strip().replace("\\", "/")
    try:
        absolute = rel.startswith("/") or bool(re.match(r"^[A-Za-z]:/", rel))
        candidate = Path(raw).resolve() if absolute else (root / rel).resolve()
        root_res = root.resolve()
    except OSError:
        return None
    try:
        candidate.relative_to(root_res)
    except ValueError:
        return None
    return candidate


def check_output_dir(root: Path, build_id: str, auth_ref: Path | None,
                     facts: dict, problems: list[str]) -> None:
    out = root / OUTPUT_REL
    if not out.exists():
        facts["output_dir"] = "absent"
        return
    files, size = tree_stats(out)
    if files == 0:
        facts["output_dir"] = "empty"
        return
    payload = root / PAYLOAD_REL
    facts["output_dir"] = {
        "state": "nonempty", "files": files, "bytes": size,
        "payload": ({"bytes": payload.stat().st_size, "sha256": sha256(payload)}
                    if payload.is_file() else None),
    }
    if auth_ref is None:
        problems.append(
            f"输出目录非空（{files} 文件 / {size:,} B）：PyInstaller 会在 COLLECT 阶段直接拒绝，"
            f"交付保护的一次构建额度会被白烧——需 --authorization-ref 指定写明 {build_id} 的授权文件")
        return
    resolved = resolve_in_root(root, str(auth_ref))
    if resolved is None:
        problems.append(f"授权文件路径越出 root 或其解析失败：{auth_ref}（授权不能引用外部文件）")
        return
    if not resolved.is_file():
        problems.append(f"授权文件不存在：{resolved}")
        return
    if build_id not in resolved.read_text(encoding="utf-8", errors="replace"):
        problems.append(f"授权文件没有写明本次 build-id（{build_id}）：{resolved}——不能当成本次构建的授权")
        return
    facts["authorization"] = {"ref": resolved.relative_to(root.resolve()).as_posix(),
                              "bytes": resolved.stat().st_size,
                              "sha256": sha256(resolved)}


def check_preservation(root: Path, facts: dict, problems: list[str]) -> None:
    payload = root / PAYLOAD_REL
    if not payload.is_file():
        problems.append(f"现行载荷缺失：{PAYLOAD_REL.as_posix()}——无法判断被覆盖的字节是否可复原")
        return
    cur = {"bytes": payload.stat().st_size, "sha256": sha256(payload)}
    facts["payload"] = cur
    inventories = sorted((root / PRESERVED_REL).glob("*/preservation-inventory.json"))
    if not inventories:
        problems.append("没有任何保全副本（dist/preserved/*/preservation-inventory.json）："
                        "构建会覆盖不可复原的字节")
        return
    matching: list[str] = []
    broken: list[str] = []
    for inv_path in inventories:
        base = inv_path.parent
        rel = base.relative_to(root).as_posix()
        try:
            inv = json.loads(inv_path.read_text(encoding="utf-8"))
            verify = inv.get("verification") or {}
            listed = (inv.get("payload") or {}).get("XuanJiZi.exe") or {}
        except (OSError, json.JSONDecodeError, AttributeError) as exc:
            broken.append(f"{rel}（清单读不出来：{exc}）")
            continue
        reasons: list[str] = []
        if verify.get("ok") is not True:
            reasons.append("verification.ok 不为 true")
        for key in ("missing", "extra", "mismatch"):
            if verify.get(key):
                reasons.append(f"{key} 非空")
        if verify.get("copied_files") != verify.get("payload_files"):
            reasons.append("copied_files != payload_files")
        if verify.get("copied_bytes") != verify.get("payload_bytes"):
            reasons.append("copied_bytes != payload_bytes")
        copy_dir = base / "payload"
        if not copy_dir.is_dir():
            reasons.append("保全目录里没有 payload/")
        else:
            files, size = tree_stats(copy_dir)
            if (files, size) != (verify.get("payload_files"), verify.get("payload_bytes")):
                reasons.append(f"实际 {files} 文件 / {size:,} B 与清单不一致")
        copy_exe = copy_dir / "XuanJiZi.exe"
        if not copy_exe.is_file():
            reasons.append("副本里没有 payload/XuanJiZi.exe")
        elif listed.get("sha256") and sha256(copy_exe) != listed.get("sha256"):
            reasons.append("副本 XuanJiZi.exe 与清单哈希不符")
        manifest = base / "RELEASE_MANIFEST.txt"
        want = (verify.get("RELEASE_MANIFEST.txt") or {}).get("copy_sha256")
        if not manifest.is_file():
            reasons.append("副本里没有 RELEASE_MANIFEST.txt")
        elif want and sha256(manifest) != want:
            reasons.append("副本 RELEASE_MANIFEST.txt 与清单哈希不符")
        if reasons:
            broken.append(f"{rel}（" + "；".join(reasons) + "）")
            continue
        copy_sha = sha256(copy_exe)
        if copy_sha == cur["sha256"] and copy_exe.stat().st_size == cur["bytes"]:
            matching.append(rel)
        else:
            broken.append(f"{rel}（保全的是另一版载荷 {copy_sha[:8]}…，不是当前 {cur['sha256'][:8]}…）")
    facts["preserved_matching"] = matching
    if broken:
        facts["preserved_unusable"] = broken
    if not matching:
        problems.append("当前载荷没有任何一份自查通过的完整保全副本：构建会覆盖不可复原的字节"
                        + (f"（不合格副本 {len(broken)} 份，见输出）" if broken else ""))


def _reparse(path: Path) -> bool:
    """目录联接 / 符号链接 / reparse point——裁定 §4 要求清理前必须排除。"""
    try:
        attrs = getattr(path.stat(), "st_file_attributes", 0)
    except OSError:
        return False
    return path.is_symlink() or bool(attrs & 0x400)


def _locked(path: Path) -> str | None:
    """以读写方式试开一次：被进程占用（图像正在运行）时返回原因。"""
    if not path.is_file():
        return None
    try:
        with path.open("r+b"):
            return None
    except OSError as exc:
        return f"{path.name} 无法以读写方式打开（{exc.strerror or exc}）"


def check_side_effect_targets(root: Path, build_id: str, workpath: Path | None,
                              facts: dict, problems: list[str]) -> None:
    """裁定 §4：副作用前核验绝对路径、目录身份、reparse、占用、新目标不存在。"""
    out = (root / OUTPUT_REL).resolve()
    expected = (root.resolve() / OUTPUT_REL).resolve()
    facts["output_abs"] = str(out)
    if out != expected:
        problems.append(f"输出目录解析后不是 root 下的固定路径：{out} != {expected}")
    payload = (root / PAYLOAD_REL).resolve()
    facts["payload_abs"] = str(payload)
    top_exe = (root / "dist/XuanJiZi.exe")
    for label, path in (("输出目录", out), ("顶层单文件 dist/XuanJiZi.exe", top_exe)):
        if path.exists() and _reparse(path):
            problems.append(f"{label} 是符号链接/目录联接/reparse point（{path}）：禁止对其递归替换")
    for path in (payload, top_exe):
        reason = _locked(path)
        if reason:
            problems.append(f"载荷文件被占用：{reason}——先关闭运行中的实例再谈构建")
    if workpath is not None:
        resolved = resolve_in_root(root, str(workpath))
        if resolved is None:
            problems.append(f"workpath 越出 root 或不可解析：{workpath}")
        else:
            facts["workpath"] = {"path": resolved.relative_to(root.resolve()).as_posix(),
                                "exists": resolved.exists()}
            if resolved.exists():
                problems.append(f"workpath 已存在：{facts['workpath']['path']}——"
                                f"须事前不存在，避免覆盖上一轮的构建工作现场")


def current_delivery_build_id(root: Path) -> str | None:
    """现行交付身份动态取自 release-manifest.json（R-P11：硬编码 build-id 常量会随构建过期）。

    manifest 缺失或形状异常时返回 None：调用方按「无法判定」跳过同号覆盖检查——宁可少拦一次，
    也不要拿过期常量去拦错对象。
    """
    try:
        manifest = json.loads((root / RELEASE_MANIFEST_REL).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    build_id = (manifest.get("installer") or {}).get("build_id")
    return build_id.strip() if isinstance(build_id, str) and build_id.strip() else None


def check_installer_targets(root: Path, version: str, build_id: str,
                            facts: dict, problems: list[str]) -> None:
    current = current_delivery_build_id(root)
    facts["current_delivery_build_id"] = current
    if current is None:
        facts["same_id_check"] = "skipped: release-manifest 不可读，跳过同号覆盖检查（须人工核对 build-id 未复用）"
    elif build_id == current:
        problems.append(f"build-id 等于现行交付身份 {current}：禁止同身份覆盖")
    targets = {}
    for suffix in ("", "-noreg"):
        rel = INSTALLER_DIR_REL / f"XuanJiZi-Setup-{version}-{build_id}{suffix}.exe"
        exists = (root / rel).exists()
        targets[rel.as_posix()] = "exists" if exists else "absent"
        if exists:
            problems.append(f"目标安装器身份已存在：{rel.as_posix()}（禁止同身份覆盖，须另取 build-id）")
    facts["installer_targets"] = targets


def git_fingerprint(root: Path) -> dict:
    """受构建影响的源码指纹（R-91）：HEAD + 已跟踪脏文件全集。"""
    if not (root / ".git").exists():
        return {"state": "not_a_git_repo"}
    try:
        head_proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(root), capture_output=True, text=True, timeout=15,
        )
        status_proc = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            cwd=str(root), capture_output=True, text=True, timeout=15,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return {"state": "error", "error": str(exc)}
    if head_proc.returncode != 0 or status_proc.returncode != 0:
        return {"state": "error",
                "error": f"git rc={head_proc.returncode}/{status_proc.returncode}"}
    dirty = sorted(line for line in status_proc.stdout.splitlines() if line.strip())
    return {"state": "ok", "head": head_proc.stdout.strip(), "dirty_tracked": dirty}


def compare_fingerprints(before: dict, after: dict) -> list[str]:
    """R-91：构建结束后重算指纹并与开工前比对，不一致即拒绝生成安装器。"""
    if before.get("state") != "ok" or after.get("state") != "ok":
        return [f"无法比对构建指纹（开工前={before.get('state')} 构建后={after.get('state')}）："
                "指纹不可用时不放行"]
    problems: list[str] = []
    if before.get("head") != after.get("head"):
        problems.append(f"构建期间 HEAD 发生变化：{before.get('head')} -> {after.get('head')}")
    added = sorted(set(after.get("dirty_tracked") or []) - set(before.get("dirty_tracked") or []))
    removed = sorted(set(before.get("dirty_tracked") or []) - set(after.get("dirty_tracked") or []))
    if added or removed:
        problems.append(
            "构建期间已跟踪文件改动集合发生变化："
            f"新增 {added[:5]} 消失 {removed[:5]}——载荷身份与开工前检查的树不一致"
        )
    return problems


def check_git_cleanliness(root: Path, facts: dict, problems: list[str],
                          allow_dirty: bool = False) -> None:
    """C4 树静默门（R-91 / R-92）：构建前确认已跟踪文件无未提交改动并记录 HEAD 指纹。"""
    fp = git_fingerprint(root)
    if fp["state"] == "not_a_git_repo":
        facts["git_tree"] = {"state": "not_a_git_repo"}
        return
    if fp["state"] == "error":
        facts["git_tree"] = {"state": "error", "error": fp.get("error")}
        if not allow_dirty:
            problems.append(f"无法检查 git 工作树静默状态：{fp.get('error')}")
        return

    dirty_lines = fp["dirty_tracked"]
    facts["git_tree"] = {
        "head": fp["head"],
        "dirty_tracked_count": len(dirty_lines),
        "dirty_tracked_sample": dirty_lines[:20],
        "dirty_tracked": dirty_lines,
        "allow_dirty": allow_dirty,
    }
    if dirty_lines and not allow_dirty:
        problems.append(
            f"工作树存在 {len(dirty_lines)} 处已跟踪文件未提交改动（C4 树静默门）："
            "构建前须先清理/提交或显式传 --allow-dirty，避免并发或脏树污染载荷身份"
        )


def check(root: Path, build_id: str, version: str,
          auth_ref: Path | None = None,
          workpath: Path | None = None,
          allow_dirty: bool = False) -> tuple[list[str], dict]:
    problems: list[str] = []
    facts: dict = {"build_id": build_id, "version": version}
    check_git_cleanliness(root, facts, problems, allow_dirty=allow_dirty)
    check_output_dir(root, build_id, auth_ref, facts, problems)
    check_preservation(root, facts, problems)
    check_side_effect_targets(root, build_id, workpath, facts, problems)
    check_installer_targets(root, version, build_id, facts, problems)
    return problems, facts


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="一次具名构建的前置检查（只读）")
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--build-id", default="20261117r128")
    ap.add_argument("--version", default="0.1.0")
    ap.add_argument("--authorization-ref", type=Path, default=None)
    ap.add_argument("--workpath", type=Path, default=Path("build/r128"))
    ap.add_argument("--allow-dirty", action="store_true",
                    help="仅排障用：跳过 C4 树静默门对已跟踪修改的阻断")
    ap.add_argument("--json-out", type=Path, default=None)
    ap.add_argument("--verify-after", type=Path, default=None,
                    help="R-91 构建后复核：读取开工前 --json-out 记录，重算指纹并比对；"
                         "不一致返回非零，调用方据此拒绝生成安装器")
    args = ap.parse_args(argv)

    if args.verify_after:
        recorded = json.loads(args.verify_after.read_text(encoding="utf-8"))
        tree = recorded.get("git_tree") or {}
        before = {
            "state": tree.get("state") or ("ok" if tree.get("head") else "error"),
            "head": tree.get("head"),
            "dirty_tracked": tree.get("dirty_tracked") or tree.get("dirty_tracked_sample") or [],
        }
        after = git_fingerprint(args.root)
        problems = compare_fingerprints(before, after)
        print(f"before_head={before['head']} after_head={after.get('head')}")
        for issue in problems:
            print(f"[FAIL] {issue}")
        print(f"RESULT: {'PASS' if not problems else 'FAIL'} ({len(problems)} issue(s))")
        return 0 if not problems else 1
    problems, facts = check(args.root, args.build_id, args.version,
                            args.authorization_ref, args.workpath,
                            allow_dirty=args.allow_dirty)

    payload = facts.get("payload") or {}
    print(f"payload={PAYLOAD_REL.as_posix()} {payload.get('bytes', '-')} {str(payload.get('sha256', '-'))[:8]}…")
    out = facts.get("output_dir")
    if isinstance(out, dict):
        print(f"output_dir=nonempty files={out['files']} bytes={out['bytes']}")
    else:
        print(f"output_dir={out}")
    if facts.get("authorization"):
        print(f"authorization={facts['authorization']['ref']} ({facts['authorization']['sha256'][:8]}…)")
    print(f"preserved_matching={len(facts.get('preserved_matching', []))} "
          f"unusable={len(facts.get('preserved_unusable', []))}")
    for item in facts.get("preserved_unusable", []):
        print(f"待核（保全副本自查未通过，不计为可复原）：{item}")
    targets = facts.get("installer_targets", {})
    print("installer_targets=" + ", ".join(f"{k.rsplit('/', 1)[-1]}={v}" for k, v in targets.items()))
    wp = facts.get("workpath")
    if isinstance(wp, dict):
        print(f"workpath={wp['path']} exists={wp['exists']}")
    for issue in problems:
        print(f"[FAIL] {issue}")
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(
            json.dumps({"ok": not problems, "problems": problems, **facts},
                       ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"RESULT: {'PASS' if not problems else 'FAIL'} ({len(problems)} issue(s))")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
