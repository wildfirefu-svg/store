"""验证 RELEASE_MANIFEST.txt 的完整性与新鲜度（Phase 2 产品基线门禁）。

检查项：
1. 清单内每个文件/目录存在。
2. 三个入口（api_server/mcp_server/desktop_app）的本地导入闭包
   （AST 静态导入 + _import_tool / sys.executable 子进程动态加载，传递闭包）
   全部落在清单内 —— 防止新增运行时依赖漏进发布包。
3. 运行时必需知识数据（带代码证据的最小集）在清单内。
4. 目录项（templates/ static/ prompts/）在 git 中的跟踪文件全部存在
   （非 git 环境跳过并告警）。
6. 交付产物新鲜度（R-16）：dist 载荷不得早于运行时源码；release-manifest.json
   声明的载荷/安装器 SHA-256 必须与磁盘实测一致（dist 缺失时跳过并告警）。
   同一文件内的重复声明（installer.payload_exe_*、installer.test_variant_*）必须与
   bundle/嵌套字段及磁盘实测三方一致 —— 否则同一份清单会出现两个互相矛盾的交付身份
   （e250 事故：Round 124 只改了嵌套字段，顶层重复字段仍是 r60 的值，而旧门禁没检查）。
5. 清单中未被闭包触达的 .py 条目给出告警（可能已腐化），不阻断。

7. 载荷目录清单（e373）：`bundle.inventory` 声明的 `dist/payload-inventory.json` 必须与
   `dist/XuanJiZi/` 逐文件一致（数量 + 规范化摘要），多余/缺失/改动都失败。

用法：python scripts/verify_release_manifest.py
      python scripts/verify_release_manifest.py --write-inventory   # 构建后生成清单
"""
from __future__ import annotations

import ast
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANIFEST_PATH = os.path.join(ROOT, "RELEASE_MANIFEST.txt")

ENTRY_POINTS = ["api_server.py", "mcp_server.py", "desktop_app.py"]
MODULE_ROOTS = [ROOT, os.path.join(ROOT, "knowledge-base")]

# 运行时必需数据（代码证据最小集；清单可以更多，不能少于这些）
REQUIRED_DATA = [
    "knowledge-base/solar_terms.json",     # bazi_calculator.py:147-148
    "knowledge-base/gejue_core.json",      # claude_api.py:302
    "knowledge-base/gejue.json",           # bazi_kb.py:121
    "knowledge-base/shensha.json",         # bazi_kb.py:138
    "knowledge-base/nayin.json",           # bazi_kb.py:150
    "knowledge-base/shishen-combos.json",  # bazi_kb.py:164
    "knowledge-base/ziwei-patterns.json",  # bazi_kb.py:180
    "knowledge-base/bingyao.json",         # bazi_kb.py:192
    "knowledge-base/xiangyi.json",         # bazi_kb.py:204
    "knowledge-base/yangzhai.json",        # bazi_kb.py:225
    "knowledge-base/wuyun-liuqi.json",     # bazi_kb.py:235
    "knowledge-base/hehun.json",           # /api/tools/hehun
]

RE_IMPORT_TOOL = re.compile(r"_import_tool\(\s*['\"][^'\"]+['\"]\s*,\s*['\"]([^'\"]+)['\"]")
RE_SUBPROCESS_PY = re.compile(r"sys\.executable\s*,\s*['\"]([^'\"]+\.py)['\"]")
RE_SPEC_LITERAL = re.compile(r"spec_from_file_location\([^,]+,\s*['\"]([^'\"]+)['\"]")


def read_manifest() -> tuple[set[str], set[str]]:
    files, dirs = set(), set()
    with open(MANIFEST_PATH, encoding="utf-8") as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            line = line.replace("\\", "/")
            (dirs if line.endswith("/") else files).add(line.rstrip("/") + "/" if line.endswith("/") else line)
    return files, dirs


def resolve_local_module(name: str) -> str | None:
    top = name.split(".")[0]
    for base in MODULE_ROOTS:
        candidate = os.path.join(base, top + ".py")
        if os.path.isfile(candidate):
            return candidate
    return None


def static_imports(path: str) -> set[str]:
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read(), filename=path)
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                found.add(node.module)
    return found


def dynamic_loads(path: str) -> set[str]:
    with open(path, encoding="utf-8") as f:
        text = f.read()
    return set(RE_IMPORT_TOOL.findall(text)) | set(RE_SUBPROCESS_PY.findall(text))


def compute_closure() -> set[str]:
    closure: set[str] = set()
    queue = [os.path.join(ROOT, ep) for ep in ENTRY_POINTS]
    while queue:
        path = queue.pop()
        path = os.path.normpath(path)
        if path in closure or not os.path.isfile(path):
            continue
        closure.add(path)
        for name in static_imports(path):
            resolved = resolve_local_module(name)
            if resolved and os.path.normpath(resolved) not in closure:
                queue.append(resolved)
        for rel in dynamic_loads(path) | set(RE_SPEC_LITERAL.findall(open(path, encoding="utf-8").read())):
            cand = os.path.join(ROOT, rel.replace("/", os.sep))
            if os.path.isfile(cand) and os.path.normpath(cand) not in closure:
                queue.append(cand)
    return closure


def relpath(path: str) -> str:
    return os.path.relpath(path, ROOT).replace(os.sep, "/")


def check_declared_identity(mf: dict, exe_sha: str, exe_bytes: int, failures: list[str]) -> None:
    """清单内部重复声明的一致性 + 与磁盘实测的比对（纯函数，便于单测）。"""
    import hashlib

    bundle = mf.get("bundle") or {}
    if bundle.get("exe_bytes") and bundle["exe_bytes"] != exe_bytes:
        failures.append(
            f"release-manifest bundle.exe_bytes 与实测载荷不符: 声明 {bundle['exe_bytes']} 实测 {exe_bytes}"
        )
    inst = mf.get("installer") or {}
    if inst.get("payload_exe_sha256") and inst["payload_exe_sha256"] != exe_sha:
        failures.append(
            "release-manifest installer.payload_exe_sha256 与实测载荷不符: "
            f"声明 {inst['payload_exe_sha256'][:12]}… 实测 {exe_sha[:12]}…"
        )
    if inst.get("payload_exe_bytes") and inst["payload_exe_bytes"] != exe_bytes:
        failures.append(
            f"release-manifest installer.payload_exe_bytes 与实测载荷不符: 声明 {inst['payload_exe_bytes']} 实测 {exe_bytes}"
        )
    variant = inst.get("test_variant") or {}
    if inst.get("test_variant_sha256") and variant.get("sha256") and inst["test_variant_sha256"] != variant["sha256"]:
        failures.append(
            "release-manifest test_variant 哈希自相矛盾: 顶层 "
            f"{inst['test_variant_sha256'][:12]}… vs 嵌套 {variant['sha256'][:12]}…"
        )
    if inst.get("test_variant_bytes") and variant.get("bytes") and inst["test_variant_bytes"] != variant["bytes"]:
        failures.append(
            f"release-manifest test_variant 字节数自相矛盾: 顶层 {inst['test_variant_bytes']} vs 嵌套 {variant['bytes']}"
        )
    variant_path = variant.get("path")
    if variant_path:
        abs_variant = os.path.join(ROOT, variant_path.replace("/", os.sep))
        if not os.path.isfile(abs_variant):
            failures.append(f"release-manifest 声明的测试变体不存在: {variant_path}")
        else:
            with open(abs_variant, "rb") as fh:
                actual = hashlib.sha256(fh.read()).hexdigest()
            if variant.get("sha256") and variant["sha256"] != actual:
                failures.append(
                    f"installer.test_variant.sha256 与实测不符: 声明 {variant['sha256'][:12]}… 实测 {actual[:12]}…"
                )
            if variant.get("bytes") and variant["bytes"] != os.path.getsize(abs_variant):
                failures.append("installer.test_variant.bytes 与实测不符")


PAYLOAD_DIR = os.path.join("dist", "XuanJiZi")
INVENTORY_PATH = os.path.join("dist", "payload-inventory.json")
INVENTORY_SCHEMA = "payload-inventory@1"
SIDECAR_SUFFIXES = (".db-wal", ".db-shm", ".db-journal")


def check_payload_sqlite_sidecars(failures: list[str], payload_dir: str | None = None) -> None:
    """R-93：载荷目录内不得出现 SQLite 运行时副产物（WAL/SHM/JOURNAL）。

    app.spec 已从 datas 里剔除这些后缀（R-83）；本条是对**已生成载荷**的独立兜底，
    防止构建时在 knowledge-base/ 下新生成的副产物被打进发布件。
    """
    root = payload_dir or os.path.join(ROOT, PAYLOAD_DIR)
    if not os.path.isdir(root):
        return
    offenders = []
    for dirpath, _dirnames, filenames in os.walk(root):
        for name in filenames:
            if name.lower().endswith(SIDECAR_SUFFIXES):
                rel = os.path.relpath(os.path.join(dirpath, name), root)
                offenders.append(rel.replace(os.sep, "/"))
    if offenders:
        failures.append(
            "载荷目录含 SQLite 运行时副产物（R-93）：" + ", ".join(sorted(offenders)[:10])
            + "——app.spec 或构建前置必须剔除 .db-wal/.db-shm/.db-journal"
        )


def compute_payload_inventory(payload_dir: str | None = None) -> dict:
    """按 relpath 排序的载荷文件清单：数量 + 规范化摘要 + 逐文件条目。"""
    import hashlib

    root = payload_dir or os.path.join(ROOT, PAYLOAD_DIR)
    entries = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for name in sorted(filenames):
            abs_p = os.path.join(dirpath, name)
            rel = os.path.relpath(abs_p, root).replace(os.sep, "/")
            with open(abs_p, "rb") as fh:
                sha = hashlib.sha256(fh.read()).hexdigest()
            entries.append({"path": rel, "bytes": os.path.getsize(abs_p), "sha256": sha})
    entries.sort(key=lambda e: e["path"])
    canonical = "\n".join(f"{e['path']}\t{e['bytes']}\t{e['sha256']}" for e in entries) + "\n"
    return {
        "schema": INVENTORY_SCHEMA,
        "payload_dir": PAYLOAD_DIR.replace(os.sep, "/"),
        "files": len(entries),
        "files_sha256": hashlib.sha256(canonical.encode()).hexdigest(),
        "entries": entries,
    }


def write_payload_inventory(out_path: str | None = None, payload_dir: str | None = None) -> dict:
    """构建后写清单：`python scripts/verify_release_manifest.py --write-inventory`。"""
    import json as _json

    inv = compute_payload_inventory(payload_dir)
    target = out_path or os.path.join(ROOT, INVENTORY_PATH)
    parent = os.path.dirname(target)
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(target, "w", encoding="utf-8") as fh:
        _json.dump(inv, fh, ensure_ascii=False, indent=2)
        fh.write("\n")
    return inv


def check_payload_inventory(
    manifest: dict,
    failures: list[str],
    payload_dir: str | None = None,
    inventory_path: str | None = None,
) -> None:
    """载荷目录必须与声明的清单逐文件一致：多一个、少一个、改一个都算失败。"""
    import json as _json

    root = payload_dir or os.path.join(ROOT, PAYLOAD_DIR)
    if not os.path.isdir(root):
        failures.append("载荷目录不存在，无法核对 payload 清单")
        return
    declared = (manifest.get("bundle") or {}).get("inventory") or {}
    path = declared.get("path")
    if not path:
        failures.append(
            "release-manifest bundle.inventory 缺失：无法检测载荷目录的多余/缺失文件"
            "（先跑 --write-inventory 再登记）"
        )
        return
    target = inventory_path or os.path.join(ROOT, path.replace("/", os.sep))
    if not os.path.isfile(target):
        failures.append(f"payload 清单文件不存在: {path}")
        return
    with open(target, encoding="utf-8") as fh:
        stored = _json.load(fh)
    if stored.get("schema") != INVENTORY_SCHEMA:
        failures.append(f"payload 清单 schema 不符: {stored.get('schema')!r}")
        return
    actual = compute_payload_inventory(root)
    if declared.get("files") and declared["files"] != actual["files"]:
        failures.append(f"manifest 声明 payload 文件数 {declared['files']}，实测 {actual['files']}")
    if declared.get("files_sha256") and declared["files_sha256"] != actual["files_sha256"]:
        failures.append(
            f"manifest 声明 payload 摘要 {declared['files_sha256'][:12]}…，实测 {actual['files_sha256'][:12]}…"
        )
    if stored.get("files") != actual["files"] or stored.get("files_sha256") != actual["files_sha256"]:
        failures.append("payload 清单与磁盘实测不符（文件被增删或内容变化）")
        declared_paths = {e["path"] for e in stored.get("entries") or []}
        actual_paths = {e["path"] for e in actual["entries"]}
        extra = sorted(actual_paths - declared_paths)[:5]
        missing = sorted(declared_paths - actual_paths)[:5]
        if extra:
            failures.append(f"payload 目录存在清单外文件: {extra}")
        if missing:
            failures.append(f"payload 清单声明的文件缺失: {missing}")


def check_artifact_freshness(closure: set[str], warnings: list[str], failures: list[str]) -> None:
    """交付产物新鲜度（R-16）：dist 载荷与运行时源码、清单声明三者的身份必须一致。"""
    import hashlib
    import json as _json

    exe = os.path.join(ROOT, "dist", "XuanJiZi", "XuanJiZi.exe")
    if not os.path.isfile(exe):
        warnings.append("dist 载荷不存在，跳过产物新鲜度校验（未构建或已清理）")
        return
    with open(exe, "rb") as fh:
        exe_sha = hashlib.sha256(fh.read()).hexdigest()
    exe_mtime = os.path.getmtime(exe)

    newest_src, newest_name = 0.0, ""
    for path in closure:
        m = os.path.getmtime(path)
        if m > newest_src:
            newest_src, newest_name = m, relpath(path)
    if newest_src > exe_mtime + 60:
        failures.append(
            f"载荷早于运行时源码（R-16）：dist/XuanJiZi/XuanJiZi.exe 构建于 {_fmt(exe_mtime)}，"
            f"但 {newest_name} 修改于 {_fmt(newest_src)}；请重建载荷"
        )

    manifest_path = os.path.join(ROOT, "docs", "acceptance", "software-delivery",
                                 "r13-2026-10-22", "release-manifest.json")
    if not os.path.isfile(manifest_path):
        warnings.append("release-manifest.json 不存在，跳过声明身份比对")
        return
    with open(manifest_path, encoding="utf-8") as fh:
        mf = _json.load(fh)
    declared = (mf.get("bundle") or {}).get("exe_sha256")
    if declared and declared != exe_sha:
        failures.append(f"release-manifest bundle.exe_sha256 与实测载荷不符: 声明 {declared[:12]}… 实测 {exe_sha[:12]}…")
    inst = mf.get("installer") or {}
    check_declared_identity(mf, exe_sha, os.path.getsize(exe), failures)
    inst_path = inst.get("path")
    if inst_path:
        abs_inst = os.path.join(ROOT, inst_path.replace("/", os.sep))
        if not os.path.isfile(abs_inst):
            failures.append(f"release-manifest 声明的安装器不存在: {inst_path}")
        else:
            with open(abs_inst, "rb") as fh:
                inst_sha = hashlib.sha256(fh.read()).hexdigest()
            if inst.get("sha256") and inst["sha256"] != inst_sha:
                failures.append(f"installer.sha256 与实测不符: 声明 {inst['sha256'][:12]}… 实测 {inst_sha[:12]}…")


def _fmt(ts: float) -> str:
    import datetime as _dt

    return _dt.datetime.fromtimestamp(ts).strftime("%Y-%m-%d %H:%M:%S")


def main() -> int:
    if "--write-inventory" in sys.argv:
        inv = write_payload_inventory()
        print(f"[PASS] payload 清单已写入 {INVENTORY_PATH}：{inv['files']} 文件，"
              f"digest {inv['files_sha256'][:12]}…")
        return 0

    failures: list[str] = []
    warnings: list[str] = []
    manifest_files, manifest_dirs = read_manifest()

    for entry in sorted(manifest_files):
        if not os.path.isfile(os.path.join(ROOT, entry.replace("/", os.sep))):
            failures.append(f"清单文件不存在: {entry}")
    for d in sorted(manifest_dirs):
        if not os.path.isdir(os.path.join(ROOT, d.rstrip("/").replace("/", os.sep))):
            failures.append(f"清单目录不存在: {d}")

    closure = compute_closure()
    for path in sorted(closure):
        rel = relpath(path)
        if rel not in manifest_files:
            failures.append(f"运行时可达但未列入清单: {rel}")

    for data in REQUIRED_DATA:
        if data not in manifest_files:
            failures.append(f"必需知识数据未列入清单: {data}")

    closure_py = {relpath(p) for p in closure}
    for entry in sorted(manifest_files):
        if entry.endswith(".py") and entry not in closure_py:
            warnings.append(f"清单内 .py 未被入口闭包触达（可能腐化或仅打包期使用）: {entry}")

    try:
        tracked = subprocess.run(
            ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.splitlines()
        for d in sorted(manifest_dirs):
            prefix = d
            for t in tracked:
                if t.startswith(prefix) and not os.path.isfile(os.path.join(ROOT, t.replace("/", os.sep))):
                    failures.append(f"目录项 {d} 的跟踪文件缺失: {t}")
    except (subprocess.CalledProcessError, FileNotFoundError):
        warnings.append("非 git 环境，跳过目录项跟踪文件校验")

    check_artifact_freshness(closure, warnings, failures)
    check_payload_sqlite_sidecars(failures)

    mf_path = os.path.join(ROOT, "docs", "acceptance", "software-delivery",
                          "r13-2026-10-22", "release-manifest.json")
    if os.path.isfile(mf_path):
        import json as _json

        with open(mf_path, encoding="utf-8") as fh:
            _mf = _json.load(fh)
        check_payload_inventory(_mf, failures)
    else:
        warnings.append("release-manifest.json 不存在，跳过 payload 清单核对")

    for w in warnings:
        print(f"[WARN] {w}")
    if failures:
        for f_ in failures:
            print(f"[FAIL] {f_}")
        print(f"=== SUMMARY: {len(failures)} failure(s), {len(warnings)} warning(s)")
        print(f"RESULT: FAIL ({len(failures)} failure(s), {len(warnings)} warning(s))")
        return 1
    print(f"[PASS] 清单 {len(manifest_files)} 文件 + {len(manifest_dirs)} 目录；"
          f"入口闭包 {len(closure)} 个本地模块全部在清单内")
    print(f"=== SUMMARY: ALL PASS ({len(warnings)} warning(s))")
    print(f"RESULT: PASS (0 failure(s), {len(warnings)} warning(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
