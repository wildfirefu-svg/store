"""生成 goal §11 第 2 项的**身份清单**（e439）：源码/工作树、依赖、知识、模型配置、载荷。

goal §11 要求交付「源码/工作树/依赖/知识/模型配置身份清单」。此前这份东西散在四处：
`evidence/e387-raw/worktree-identity.json`（文件树）、`release-manifest.json`（载荷与模块闭包）、
venv 实际版本（无记录）、以及 `config.py` 里的模型默认值（无记录）。谁也没法一眼核「这一版到底是什么」。

本脚本把它们合成一份可复算的 JSON：

- `source`：git HEAD/分支/已跟踪文件数 + 全树 `tree_sha256`（复用 `snapshot_identity.build`）；
- `dependencies`：venv 实际安装版本（name → version）；
- `dependency_lock`：`requirements-lock.txt` 的文件哈希与逐行 `name==version`（缺失即由核对门判 FAIL）；
- `knowledge`：知识库文件与哈希（`knowledge-base/bazi_kb.db`）；
- `model_config`：`config.py` 里各 `*_MODEL` 的环境变量名与默认值表达式、`prompts/` 逐文件哈希；
- `payload`：**已发布** r126（取自 `release-manifest.json` 与保全副本）与**未发布候选** r128 的 exe 身份，
  以及两个安装器身份；
- `credentials`：只记环境变量**是否存在**，不记值；并明确写「无已批准凭据与计费记录」。

`check_identity_manifest.py` 会重算并比对（树哈希单列 warn，因为登记轮次内文件本就会变）。
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import platform
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "xuanjizi.identity/1"
ENV_NAMES = ("DEEPSEEK_API_KEY", "ANTHROPIC_API_KEY", "MOONSHOT_API_KEY", "DASHSCOPE_API_KEY")
PROMPT_DIR = "prompts"
MODEL_VAR_SUFFIX = "_MODEL"


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def _load_snapshot_module():
    import importlib.util

    spec = importlib.util.spec_from_file_location("_snap", ROOT / "scripts/snapshot_identity.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def dependencies() -> dict[str, str]:
    try:
        out = subprocess.run(
            [sys.executable, "-m", "pip", "list", "--format=json", "--disable-pip-version-check"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180,
        )
        data = json.loads(out.stdout or "[]")
        return {str(d["name"]).lower(): str(d["version"]) for d in data if d.get("name")}
    except (subprocess.SubprocessError, ValueError, KeyError):
        import importlib.metadata as md

        return {d.metadata["Name"].lower(): d.version for d in md.distributions() if d.metadata["Name"]}


LOCK_PATH = "requirements-lock.txt"


def dependency_lock(root: Path) -> dict | None:
    """`requirements-lock.txt` 的逐行 `name==version` 与文件哈希；缺失时返回 None（由核对门判 FAIL）。"""
    path = root / LOCK_PATH
    if not path.is_file():
        return None
    pinned: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "==" not in line:
            continue
        name, _, version = line.partition("==")
        pinned[name.strip().lower()] = version.strip()
    return {
        "path": LOCK_PATH,
        "sha256": sha256_file(path),
        "bytes": path.stat().st_size,
        "pinned": dict(sorted(pinned.items())),
    }


def model_config(root: Path) -> dict:
    """从 config.py 的 AST 里取 `*_MODEL = os.environ.get("ENV", <default>)`，不 import。"""
    src = (root / "config.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    models: dict[str, dict] = {}
    for node in tree.body:
        if not isinstance(node, ast.Assign) or len(node.targets) != 1:
            continue
        target = node.targets[0]
        if not isinstance(target, ast.Name) or not target.id.endswith(MODEL_VAR_SUFFIX):
            continue
        call = node.value
        if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute) and call.func.attr == "get"):
            continue
        if not call.args or not isinstance(call.args[0], ast.Constant):
            continue
        env = str(call.args[0].value)
        default = ast.unparse(call.args[1]) if len(call.args) > 1 else None
        models[target.id] = {"env": env, "default": default}
    prompts = {}
    pdir = root / PROMPT_DIR
    if pdir.is_dir():
        for p in sorted(pdir.rglob("*.md")):
            rel = p.relative_to(root).as_posix()
            prompts[rel] = {"bytes": p.stat().st_size, "sha256": sha256_file(p)}
    return {"variables": models, "prompts": prompts}


def knowledge(root: Path) -> dict:
    kb = root / "knowledge-base/bazi_kb.db"
    if not kb.is_file():
        return {}
    return {"path": "knowledge-base/bazi_kb.db", "bytes": kb.stat().st_size, "sha256": sha256_file(kb)}


def payload(root: Path) -> dict:
    out: dict = {"published": {}, "candidate": {}, "installers": {}}
    manifest = root / "docs/acceptance/software-delivery/r13-2026-10-22/release-manifest.json"
    data: dict = {}
    if manifest.is_file():
        data = json.loads(manifest.read_text(encoding="utf-8"))
        bundle = (data.get("bundle") or {})
        out["published"] = {
            "release_manifest": manifest.relative_to(root).as_posix(),
            "exe_bytes": bundle.get("exe_bytes"),
            "exe_sha256": bundle.get("exe_sha256"),
            "build": (data.get("build") or {}).get("id") if isinstance(data.get("build"), dict) else data.get("build_id"),
        }
    preserved = root / "dist/preserved/r126-20261117/payload/XuanJiZi.exe"
    if preserved.is_file():
        out["published"]["preserved_copy"] = {
            "path": preserved.relative_to(root).as_posix(),
            "bytes": preserved.stat().st_size,
            "sha256": sha256_file(preserved),
        }
    cand = root / "dist/XuanJiZi/XuanJiZi.exe"
    if cand.is_file():
        out["candidate"] = {
            "path": cand.relative_to(root).as_posix(),
            "bytes": cand.stat().st_size,
            "sha256": sha256_file(cand),
            "note": "未发布候选；不得据身份断言已发布",
        }
    # 安装器身份跟随现行 release-manifest 的具名声明（e690：此前写死 r126/r128，重建后恒为 0 项）。
    inst = (data.get("installer") or {}) if data else {}
    declared: list[tuple[str, dict]] = []
    if inst.get("path"):
        declared.append(("released", inst))
    variant = inst.get("test_variant") or {}
    if variant.get("path"):
        declared.append(("released_test_variant", variant))
    for label, entry in declared:
        p = root / entry["path"]
        if p.is_file():
            out["installers"][f"{label}/{p.name}"] = {
                "path": p.relative_to(root).as_posix(),
                "bytes": p.stat().st_size,
                "sha256": sha256_file(p),
            }
    return out


def build(root: Path) -> dict:
    snap = _load_snapshot_module()
    snap_data = snap.build(root, use_git=True)
    meta = snap_data["meta"]
    return {
        "schema": SCHEMA,
        "source": {
            "git": meta.get("git", {}),
            "file_count": meta["file_count"],
            "total_bytes": meta["total_bytes"],
            "tree_sha256": meta["tree_sha256"],
            "tree_detail_evidence": "evidence/e387-raw/worktree-identity.json",
        },
        "runtime": {
            "python": meta["python"],
            "platform": meta["platform"],
            "python_executable": meta["python_executable"],
        },
        "dependencies": dict(sorted(dependencies().items())),
        "dependency_lock": dependency_lock(root),
        "knowledge": knowledge(root),
        "model_config": model_config(root),
        "payload": payload(root),
        "credentials": {
            "env_present": {name: bool(__import__("os").environ.get(name)) for name in ENV_NAMES},
            "approved_real_calls": False,
            "billing_record": False,
            "note": "只登记变量是否存在；无已批准真实调用凭据，也没有计费记录，不得据此声称已做真实模型验收",
        },
    }


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--out", required=True, help="输出路径；已存在则拒绝覆盖（证据文件一经登记即冻结）")
    args = ap.parse_args(argv)

    out = Path(args.out)
    if out.exists():
        print(f"[ERROR] {out} 已存在：证据文件不覆盖，请改用新路径")
        return 2
    data = build(Path(args.root))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(
        f"schema={data['schema']} files={data['source']['file_count']} "
        f"deps={len(data['dependencies'])} lock={(data.get('dependency_lock') or {}).get('bytes')} "
        f"prompts={len(data['model_config']['prompts'])} "
        f"installers={len(data['payload']['installers'])}"
    )
    print(f"tree_sha256={data['source']['tree_sha256']}")
    print(f"head={(data['source'].get('git') or {}).get('head', 'n/a')}")
    print(f"RESULT: PASS (身份清单已写出：{out})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
