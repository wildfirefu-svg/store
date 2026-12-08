"""记录交付源码身份（sha256 + 字节数），供 `check_source_identity.py` 逐字节核对。

存在理由（e463）：`release-manifest.json` 的 `source_identity` 只有 HEAD、分支、dirty 与
文件名单，**没有任何源码字节哈希**；而工作树是 dirty 的、且 `claude_api.py`、`bazi_calculator.py`、
`data_store.py`、`archive_contract.py`、`report_to_pdf.py`、`analysis_conditions.py` 在 453 条
台账里从未登记过字节身份。于是「证据绑定同一最终交付版本」在源码侧没有锚点：
换了源码，台账照样绿。本脚本把这个锚点落成文件，门负责在每次源码变动后逼它更新。

文件集：git 跟踪的产品面（根目录 *.py、`app.spec`、`requirements*.txt`、`ruff.toml`、
`static/**/*.js`、`templates/*.html`），不含 `scripts/`、`tests/`、`docs/`、`benchmark/`、
`knowledge-base/`——后者各自有别的身份口径（数据产物禁止随意改，另有冻结清单）。
字节数按**行尾归一后**计算（CRLF→LF），与 Git 的「未修改」判定同口径，见 `_norm_eol`。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

DEFAULT_ROOT = Path(__file__).resolve().parents[1]
ACC_REL = Path("docs/acceptance/software-delivery/r13-2026-10-22")
RECORD = "source-identity.json"

# git 路径规格：只看产品面
PATHSPECS = (
    ":(glob)*.py",
    ":(glob)app.spec",
    ":(glob)requirements*.txt",
    ":(glob)ruff.toml",
    ":(glob)static/**/*.js",
    ":(glob)templates/*.html",
)


def _imported_untracked_root_modules(root: Path, tracked: list[str]) -> list[str]:
    """被跟踪的产品模块 import 进来、却仍是未跟踪的根目录模块。

    存在理由（e627）：工作树的 `api_server.py:53-56,60` import 了
    `analysis_conditions`、`analysis_validator`、`rule_registry`、`archive_contract`、
    `user_data` 这五个根模块，它们在 HEAD 里根本不存在（`deepseek_profile` 同理被
    `claude_api.py` 使用）。若身份集只取 `git ls-files`，交付源码身份就会漏掉这 6 个
    真正跑起来的模块——门照绿，字节锚点却是假的。
    """
    untracked = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard", ":(glob)*.py"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    untracked = [line.strip() for line in untracked if line.strip() and "/" not in line.strip()]
    if not untracked:
        return []
    text = "\n".join((root / rel).read_text(encoding="utf-8", errors="replace") for rel in tracked
                     if (root / rel).is_file())
    found = []
    for rel in untracked:
        mod = rel[:-3]
        if re.search(rf"^\s*(?:from|import)\s+{re.escape(mod)}\b", text, re.MULTILINE):
            found.append(rel)
    return sorted(found)


def product_files(root: Path) -> list[str]:
    """产品文件集（相对 root，正斜杠，已排序）：git 跟踪的产品面 + 被 import 的未跟踪根模块。"""
    rel = subprocess.run(
        ["git", "ls-files", *PATHSPECS],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    files = [line.strip() for line in rel.splitlines() if line.strip()]
    files.extend(_imported_untracked_root_modules(root, sorted(files)))
    return sorted(set(files))


def _norm_eol(data: bytes) -> bytes:
    """行尾归一后再算身份。

    存在理由（e702）：`.gitattributes` 声明 `* text=auto eol=lf`，但工作树里仍会残留 CRLF
    （历史工具直写、`core.autocrlf` 不同的检出），而 Git 判定「未修改」用的是归一后的内容。
    e702 在干净克隆里实测到：同一提交，主工作树 `requirements-lock.txt` 与 `user_data.py`
    是 CRLF、克隆里是 LF，身份因此不同——身份若随检出方式变化，锚定的就是「这台机器的检出」
    而不是「这个提交」。归一后两者相等，也与 blob 内容一致。
    """
    return data.replace(b"\r\n", b"\n")


def digest(root: Path, rel: str) -> dict[str, object]:
    data = _norm_eol((root / rel).read_bytes())
    return {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}


def combined_identity(entries: dict[str, dict[str, object]]) -> str:
    h = hashlib.sha256()
    for rel in sorted(entries):
        h.update(f"{rel}\0{entries[rel]['sha256']}\n".encode())
    return h.hexdigest()


def build_record(root: Path) -> dict[str, object]:
    files = {rel: digest(root, rel) for rel in product_files(root)}
    return {
        "files": files,
        "file_count": len(files),
        "identity_sha256": combined_identity(files),
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    ap.add_argument("--record", type=Path, default=None)
    ap.add_argument("--apply", action="store_true", help="写入记录（默认只打印）")
    args = ap.parse_args()

    record_path = args.record or (args.root / ACC_REL / RECORD)
    record = build_record(args.root)
    print(f"files={record['file_count']} identity_sha256={record['identity_sha256']}")
    for rel, meta in sorted(record["files"].items()):
        print(f"  {meta['sha256'][:12]}… {meta['bytes']:>9} B  {rel}")
    if not args.apply:
        print("RESULT: DRY_RUN（加 --apply 写入）")
        return 0
    payload = {
        "schema": 1,
        "purpose": "交付源码身份：门每次逐字节核对，源码变动后必须重录，否则电池 FAIL",
        **record,
    }
    record_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"APPLIED: {record_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
