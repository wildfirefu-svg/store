"""复算并比对身份清单（e439）：依赖、模型配置、知识库、载荷必须未漂移。

`build_identity_manifest.py` 写出 schema=`xuanjizi.identity/1` 的 JSON。本脚本重算同样的指纹再比对，
任何一项不一致都说明「这一版到底是什么」的记录已经失效：

- **硬失败**：依赖版本集合、`requirements-lock.txt` 的哈希与 pin 版本（且 pin 必须等于 venv 实际版本）、
  `config.py` 的模型变量与默认值、`prompts/` 逐文件哈希、知识库哈希、
  已发布载荷（`release-manifest.json` 的 `bundle.exe_sha256` 与保全副本）、候选载荷、四个安装器；
- **只告警**：与 git HEAD、全树 `tree_sha256`——登记轮次内文件本来就会变，账本另有 artifact 哈希负责；
- **声明校验**：`credentials.approved_real_calls` 若为 `true` 必须带 `approval_ref`，否则 FAIL。

本门不判断「身份是否被批准发布」，只判断「记录与现状是否相符」。
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "xuanjizi.identity/1"
# e439 的 v1 清单不含锁文件，已冻结保留；e444 起核对 v2（依赖锁定）。
# 2026-11-28（e599）：r131 候选载荷产生新身份，v2 冻结留档，现行记录改为 v3。
# 2026-12-03（e690）：F 批按工作树源码重建 r132（Python 3.13.18 venv + 新双安装器），v3 冻结留档，现行记录改为 v4。
# 2026-12-04（e691）：r133 因并发 stash 窗口作废，按 71 文件字节 pin 重建 r134，v4 冻结留档，现行记录改为 v5。
# 2026-12-04（e694）：r134 因 R-16 复发（R-92）作废，按字节 pin 重建 r135，v5 冻结留档，现行记录改为 v6。
# 2026-12-08（e703）：r135 因 R-16/R-93 作废，按用户 m01269 具名授权重建 r136，v6 冻结留档，现行记录改为 v7。
# 2026-12-09（e706）：r136 被 14 项 UI 改动与桌面端下载桥修复取代，按用户「开始构建 r137」重建，
# v7 冻结留档，现行记录改为 v8。
# 2026-12-10（e709）：r137 被方案 A 机读 JSON 泄露修复与其后的 UI/timeline 修复取代，
# 按用户「按 r136→r137 同流程重建 20261210r138」重建，v8 冻结留档，现行记录改为 v9。
# 2026-12-11（e710）：r138 被整机巡测修复包（f24e8754）与其后的全修（762b6111，删除
# static/card.html 与 static/js/card.js，源码身份集 54→53 文件）取代，按用户「按 r137→r138
# 同流程重建 20261211r139」重建，v9 冻结留档，现行记录改为 v10。
# 2026-12-12（e711）：r139 被外部修复包（5f285dd8：分句级纠错语境、白话总结入全链路、
# 报告目录与行内渲染）取代，按用户「下一批次重登 + r140 重建，开始吧」重建，
# v10 冻结留档，现行记录改为 v11。
# 2026-12-12（e712）：r140 被四批外部修复（提交 7b5c6167：紫微宫格纯 flex 分区、图表与总览
# 往返保留正文；提交 5058812a：命主资料原位编辑、合婚双方完整四柱与真实性别透传）取代，
# 按用户「重建 r141 安装包，让我装上新版看效果」重建，v11 冻结留档，现行记录改为 v12。
# 2026-12-15（e716）：r141（v1.0 路线 A 签收基线）在 feat/v1.1-enhancements 分支合入 v1.1
# 九项升级、R-26/R-20/R-18、Q2 范围收窄及 api.js 取消拒绝修复，按用户确认重建 20261215r142
# （系统字体兜底，R-77 open），v12 冻结留档，现行记录改为 v13。
# 2026-12-16（e719）：r142 载荷不含 OFL 字体，按用户 m12017 具名授权重建 20261216r143 纳入
# assets/fonts/xuanjizi-{body,header}.ttf 与 LICENSE-NotoSansSC.txt（关闭 R-77），
# v13 冻结留档，现行记录改为 v14。
# 2026-12-16（e721）：r143 载荷不含应用图标，按用户 m12604 具名授权重建 20261216r144 纳入 static/icons 图标，
# v14 冻结留档，现行记录改为 v15。
MANIFEST = ROOT / "evidence/e721-raw/identity-manifest-v15.json"


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def collect(root: Path, *, with_snapshot: bool = True) -> dict:
    """重算一份与清单同构的现状（`--no-snapshot` 时跳过全树哈希，用于快速夹具测试）。"""
    builder = _load("_build_identity", "scripts/build_identity_manifest.py")
    current = {
        "runtime": {
            "python": builder.platform.python_version(),
            "platform": builder.platform.platform(),
            "python_executable": sys.executable,
        },
        "dependencies": dict(sorted(builder.dependencies().items())),
        "dependency_lock": builder.dependency_lock(root),
        "knowledge": builder.knowledge(root),
        "model_config": builder.model_config(root),
        "payload": builder.payload(root),
    }
    if with_snapshot:
        snap = _load("_snap_check", "scripts/snapshot_identity.py")
        meta = snap.build(root, use_git=True)["meta"]
        current["source"] = {
            "git": meta.get("git", {}),
            "file_count": meta["file_count"],
            "total_bytes": meta["total_bytes"],
            "tree_sha256": meta["tree_sha256"],
        }
    return current


def compare(recorded: dict, current: dict) -> tuple[list[str], list[str]]:
    problems: list[str] = []
    warnings: list[str] = []

    if recorded.get("schema") != SCHEMA:
        problems.append(f"schema 不是 {SCHEMA}：{recorded.get('schema')!r}")

    rec_deps = recorded.get("dependencies") or {}
    cur_deps = current.get("dependencies") or {}
    if not rec_deps:
        problems.append("清单没有 dependencies")
    else:
        missing = sorted(set(rec_deps) - set(cur_deps))
        added = sorted(set(cur_deps) - set(rec_deps))
        changed = sorted(k for k in set(rec_deps) & set(cur_deps) if rec_deps[k] != cur_deps[k])
        if missing:
            problems.append(f"依赖消失 {len(missing)} 个：{missing[:5]}")
        if added:
            problems.append(f"依赖新增 {len(added)} 个：{added[:5]}")
        if changed:
            problems.append(f"依赖版本变化 {len(changed)} 个：{[f'{k} {rec_deps[k]}→{cur_deps[k]}' for k in changed[:5]]}")

    rec_lock = recorded.get("dependency_lock")
    cur_lock = current.get("dependency_lock")
    if not rec_lock:
        problems.append("清单没有 dependency_lock（`requirements-lock.txt` 的哈希与 pin 版本）")
    elif not cur_lock:
        problems.append("锁文件 requirements-lock.txt 缺失或读不出")
    else:
        if rec_lock.get("sha256") != cur_lock.get("sha256"):
            problems.append(
                f"锁文件哈希变化：{str(rec_lock.get('sha256'))[:12]} → {str(cur_lock.get('sha256'))[:12]}"
            )
        rec_pin = rec_lock.get("pinned") or {}
        cur_pin = cur_lock.get("pinned") or {}
        if rec_pin != cur_pin:
            diff = sorted(set(rec_pin) ^ set(cur_pin)) or sorted(
                k for k in set(rec_pin) & set(cur_pin) if rec_pin[k] != cur_pin[k]
            )
            problems.append(f"锁文件 pin 版本变化 {len(diff)} 个：{diff[:5]}")
        mismatched = sorted(
            k for k, v in rec_pin.items() if k in rec_deps and rec_deps[k] != v
        )
        if mismatched:
            problems.append(
                f"锁文件与已安装版本不一致 {len(mismatched)} 个："
                f"{[f'{k} lock={rec_pin[k]} venv={rec_deps[k]}' for k in mismatched[:5]]}"
            )

    rec_runtime = recorded.get("runtime") or {}
    cur_runtime = current.get("runtime") or {}
    if rec_runtime.get("python") != cur_runtime.get("python"):
        problems.append(f"Python 版本变化：{rec_runtime.get('python')} → {cur_runtime.get('python')}")
    if rec_runtime.get("platform") != cur_runtime.get("platform"):
        warnings.append(f"平台串变化：{rec_runtime.get('platform')} → {cur_runtime.get('platform')}")

    rec_kb = recorded.get("knowledge") or {}
    cur_kb = current.get("knowledge") or {}
    if rec_kb != cur_kb:
        problems.append(f"知识库身份变化：{rec_kb.get('sha256')} → {cur_kb.get('sha256')}")

    rec_mc = recorded.get("model_config") or {}
    cur_mc = current.get("model_config") or {}
    if (rec_mc.get("variables") or {}) != (cur_mc.get("variables") or {}):
        problems.append("模型变量/默认值变化（config.py 的 *_MODEL 或 os.environ.get 默认值）")
    rec_p, cur_p = rec_mc.get("prompts") or {}, cur_mc.get("prompts") or {}
    if rec_p != cur_p:
        diff = sorted(set(rec_p) ^ set(cur_p)) or sorted(k for k in set(rec_p) & set(cur_p) if rec_p[k] != cur_p[k])
        problems.append(f"提示词文件身份变化 {len(diff)} 个：{diff[:5]}")

    rec_pl, cur_pl = recorded.get("payload") or {}, current.get("payload") or {}
    for key in ("published", "candidate"):
        if (rec_pl.get(key) or {}) != (cur_pl.get(key) or {}):
            problems.append(f"载荷 {key} 身份变化")
    if (rec_pl.get("installers") or {}) != (cur_pl.get("installers") or {}):
        problems.append("安装器身份变化或缺失")
    for key in ("published", "candidate"):
        block = rec_pl.get(key) or {}
        sha = block.get("exe_sha256") or block.get("sha256") or (block.get("preserved_copy") or {}).get("sha256")
        if not sha:
            problems.append(f"载荷 {key} 没有记录 SHA-256")

    creds = recorded.get("credentials") or {}
    if not isinstance(creds.get("approved_real_calls"), bool):
        problems.append("credentials.approved_real_calls 必须是布尔值")
    if creds.get("approved_real_calls") and not creds.get("approval_ref"):
        problems.append("声明已有真实调用批准却缺少 approval_ref")
    if not isinstance(creds.get("billing_record"), bool):
        problems.append("credentials.billing_record 必须是布尔值")

    rec_src = recorded.get("source") or {}
    cur_src = current.get("source") or {}
    if cur_src:
        rec_head = (rec_src.get("git") or {}).get("head")
        cur_head = (cur_src.get("git") or {}).get("head")
        if rec_head and cur_head and rec_head != cur_head:
            warnings.append(f"git HEAD 变化：{rec_head[:12]} → {cur_head[:12]}")
        if rec_src.get("tree_sha256") and cur_src.get("tree_sha256") and rec_src["tree_sha256"] != cur_src["tree_sha256"]:
            warnings.append(
                f"全树身份变化：{rec_src['file_count']} 文件/{rec_src['tree_sha256'][:12]} → "
                f"{cur_src['file_count']} 文件/{cur_src['tree_sha256'][:12]}（登记轮次内属预期，需在登记时重采）"
            )
    else:
        warnings.append("未复算全树身份（默认只核稳定块；需要时加 --with-tree）")
    return problems, warnings


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--manifest", default=None)
    ap.add_argument("--with-tree", action="store_true", help="同时复算全树 tree_sha256（约 18 s，登记时用；默认只核稳定块）")
    ap.add_argument("--json-out", default=None)
    args = ap.parse_args(argv)

    root = Path(args.root)
    path = Path(args.manifest) if args.manifest else root / MANIFEST.relative_to(ROOT)
    try:
        recorded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        print(f"[ERROR] 读不到身份清单 {path}：{exc}")
        print("RESULT: FAIL (1 issue(s))")
        return 2

    current = collect(root, with_snapshot=args.with_tree)
    problems, warnings = compare(recorded, current)

    print(
        f"schema={recorded.get('schema')} deps={len(recorded.get('dependencies') or {})} "
        f"prompts={len((recorded.get('model_config') or {}).get('prompts') or {})} "
        f"installers={len((recorded.get('payload') or {}).get('installers') or {})}"
    )
    for w in warnings:
        print(f"[WARN] {w}")
    if problems:
        for p in problems:
            print(f"[FAIL] {p}")
        print(f"RESULT: FAIL ({len(problems)} issue(s))")
    else:
        print(f"RESULT: PASS (身份清单与现状一致；{len(warnings)} 条告警)")
    if args.json_out:
        Path(args.json_out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.json_out).write_text(
            json.dumps({"ok": not problems, "problems": problems, "warnings": warnings}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8",
        )
    return 0 if not problems else 2


if __name__ == "__main__":
    raise SystemExit(main())
