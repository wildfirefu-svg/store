"""Scan git history (all unique blobs) for leaked service keys.

Working-tree scan (check_secret_leaks.py) cannot see secrets that were committed and
later removed. This walks `git rev-list --objects --all`, reads each unique blob once
through `git cat-file --batch`, and applies the same patterns.

Reports never echo the matched credential: only pattern name, path, blob id and length.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT_DEFAULT = Path(__file__).resolve().parent.parent

# 名字两侧可能带引号（JSON/YAML 形态）——`"BAZI_API_KEY": "xxx"` 必须命中。
PATTERNS = {
    "api_key_assignment": re.compile(
        rb"[\"']?BAZI_API_KEY[\"']?[ \t]*[=:][ \t]*[\"']?([A-Za-z0-9_\-\.]{6,})"
    ),
    "bearer_header": re.compile(
        rb"[\"']?Authorization[\"']?[ \t]*[:=][ \t]*[\"']?Bearer[ \t]+([A-Za-z0-9_\-\.]{8,})"
    ),
    "session_cookie": re.compile(rb"bazi_session=([A-Za-z0-9_\-]{20,})"),
    "anthropic_key": re.compile(rb"(sk-ant-[A-Za-z0-9_\-]{10,})"),
    "openai_like_key": re.compile(rb"(\bsk-[A-Za-z0-9]{20,})"),
    # 供应商前缀形态（e402）：这些格式自带校验结构，误报率低，且 sk-/Bearer 类模式抓不到。
    "aws_access_key": re.compile(rb"(\bAKIA[0-9A-Z]{16}\b)"),
    "github_token": re.compile(rb"(\bgh[pousr]_[A-Za-z0-9]{20,}\b)"),
    "slack_token": re.compile(rb"(\bxox[abposr]-[A-Za-z0-9\-]{10,}\b)"),
    "google_api_key": re.compile(rb"(\bAIza[0-9A-Za-z_\-]{35}\b)"),
}

ALLOW_VALUES = {
    b"your-auth-key-here",
    b"YOUR_API_KEY",
    b"sk-ant-your-key-here",
    b"_load_auth_key",
    # e693：这些文件入库后历史里出现的 19 个唯一值全部是占位或标识符，逐 blob 复算过，
    # 无真实凭据；文档里写死的测试用假 key 与被赋值语句抓到的变量名不可能真泄漏，故显式放行。
    b"e2e-secret-key",
    b"ReviewSyntheticOnly12345678",
    b"offline-placeholder",
    b"API_KEY",
    b"_API_KEY",
    b"original_key",
    # AWS 官方示例键：e693 的归因表把它写进了 status.md，值本身不是凭据
    b"AKIAIOSFODNN7EXAMPLE",
}
ALLOW_PREFIXES = (b"your-", b"YOUR_", b"sk-ant-your", b"_load_", b"api_key", b"os.environ",
                  b"OFFLINE", b"PLACEHOLDER", b"TEST-", b"EXAMPLE", b"DUMMY", b"CHANGEME")

#: 两门密钥扫描自己的夹具：它们必须含 key 形状字面量才能证明扫描有效（正向断言会用到
#: prodkey123456 等值），因此这两个文件整体不参与历史扫描——否则门被自己的测试判红，只能
#: 靠把断言改松来通过，那是把门改坏。其余路径不受影响。
EXEMPT_PATHS = frozenset({
    "tests/test_secret_history.py",
    "tests/test_secret_leaks.py",
})

MAX_BLOB = 2 * 1024 * 1024


def _git(root: Path, *args: str) -> bytes:
    return subprocess.run(
        ["git", "--no-optional-locks", *args], cwd=root, capture_output=True, check=True
    ).stdout


def _allowed(value: bytes, paths: list[str]) -> bool:
    if any(p in EXEMPT_PATHS for p in paths):
        return True
    return value in ALLOW_VALUES or value.startswith(ALLOW_PREFIXES)


def _blobs(root: Path) -> tuple[dict[str, set[str]], int]:
    """blob sha -> set of paths it ever appeared at, plus the number of objects listed."""
    out = _git(root, "rev-list", "--objects", "--all").split(b"\n")
    mapping: dict[str, set[str]] = {}
    lines = 0
    for line in out:
        if not line:
            continue
        lines += 1
        parts = line.split(b" ", 1)
        sha = parts[0].decode()
        path = parts[1].decode("utf-8", "replace") if len(parts) > 1 else ""
        mapping.setdefault(sha, set()).add(path)
    return mapping, lines


def parse_batch(batch: bytes, wanted: list[str], mapping: dict[str, set[str]]) -> tuple[int, int, list[str]]:
    """Walk `git cat-file --batch` output. Returns (parsed, scanned_text, problems)."""
    problems: list[str] = []
    parsed = 0
    scanned = 0
    pos = 0
    index = 0
    while pos < len(batch) and index < len(wanted):
        nl = batch.find(b"\n", pos)
        if nl < 0:
            break
        header = batch[pos:nl].decode("utf-8", "replace").split()
        pos = nl + 1
        index += 1
        if len(header) >= 2 and header[1] == "missing":
            problems.append(f"批读取缺对象：请求的 blob {wanted[index - 1][:12]} 不在对象库")
            continue
        if len(header) < 3 or header[1] != "blob":
            problems.append(f"批读取异常头：{' '.join(header)[:60]}")
            continue
        size = int(header[2])
        body = batch[pos:pos + size]
        pos += size + 1
        parsed += 1
        if b"\x00" in body[:4096]:
            continue
        scanned += 1
        sha = header[0]
        paths = sorted(p for p in mapping.get(sha, set()) if p)
        label = paths[0] if paths else "<no-path>"
        for name, pattern in PATTERNS.items():
            for m in pattern.finditer(body):
                value = m.group(1)
                if _allowed(value, paths):
                    continue
                problems.append(
                    f"{label} (blob {sha[:12]}) 疑似 {name} 泄漏"
                    f"（已脱敏，值长度 {len(value)}，起始字符 {value[:1].decode('utf-8', 'replace')!r}）"
                )
    if index < len(wanted):
        problems.append(f"批读取不完整：请求 {len(wanted)} 个 blob，只解析到 {index} 个")
    return parsed, scanned, problems


def _unreachable_blobs(root: Path) -> dict[str, set[str]]:
    """blob sha -> {"<unreachable>"} for objects no ref can reach (reflog excluded).

    `git fsck --unreachable` 只读枚举（不加 --lost-found）：能覆盖被 reset/rebase 丢弃、
    但仍留在对象库里的内容；已 GC 掉的对象无从检查，这一点写进输出而不是假装覆盖。
    """
    out = subprocess.run(
        ["git", "--no-optional-locks", "fsck", "--unreachable", "--no-reflogs", "--no-progress"],
        cwd=root, capture_output=True,
    ).stdout
    found: dict[str, set[str]] = {}
    for line in out.split(b"\n"):
        parts = line.split()
        if len(parts) == 3 and parts[0] == b"unreachable" and parts[1] == b"blob":
            found.setdefault(parts[2].decode(), set()).add("<unreachable>")
    return found



def scan(root: Path, *, include_unreachable: bool = False) -> dict:
    mapping, objects = _blobs(root)
    unreachable = 0
    if include_unreachable:
        extra = _unreachable_blobs(root)
        unreachable = len(extra)
        for sha, paths in extra.items():
            mapping.setdefault(sha, set()).update(paths)
    shas = list(mapping)
    check = subprocess.run(
        ["git", "--no-optional-locks", "cat-file", "--batch-check"],
        cwd=root, input="\n".join(shas).encode(), capture_output=True, check=True,
    ).stdout.decode().splitlines()

    wanted: list[str] = []
    binary = 0
    blobs = 0
    for line in check:
        parts = line.split()
        if len(parts) == 3 and parts[1] == "blob":
            blobs += 1
            if int(parts[2]) <= MAX_BLOB:
                wanted.append(parts[0])
            else:
                binary += 1
    result = {
        "objects_listed": objects,
        "blobs_total": blobs,
        "oversize_blobs_skipped": binary,
        "candidates": len(wanted),
        "parsed": 0,
        "text_blobs_scanned": 0,
        "unreachable_blobs": unreachable,
        "problems": [],
    }
    if not wanted:
        result["problems"].append("候选 blob 为 0：无法证明历史无泄漏")
        return result

    batch = subprocess.run(
        ["git", "--no-optional-locks", "cat-file", "--batch"],
        cwd=root, input="\n".join(wanted).encode(), capture_output=True, check=True,
    ).stdout
    parsed, scanned, problems = parse_batch(batch, wanted, mapping)
    result["parsed"] = parsed
    result["text_blobs_scanned"] = scanned
    result["problems"].extend(problems)
    if parsed != len(wanted):
        result["problems"].append(f"批读取计数不符：候选 {len(wanted)}，解析 {parsed}")
    return result


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="scan git history blobs for leaked keys")
    ap.add_argument("--root", type=Path, default=ROOT_DEFAULT)
    ap.add_argument("--max-report", type=int, default=20)
    ap.add_argument("--unreachable", action="store_true",
                    help="同时扫描 fsck 未可达的 blob（reflog 排除；已 GC 的对象无法覆盖）")
    args = ap.parse_args(argv)
    root = args.root.resolve()
    if not (root / ".git").exists():
        print("RESULT: FAIL: 不是 git 仓库")
        return 1
    res = scan(root, include_unreachable=args.unreachable)
    for p in res["problems"][: args.max_report]:
        print("[LEAK]", p)
    print(
        f"对象 {res['objects_listed']} / blob {res['blobs_total']} / "
        f"超限跳过 {res['oversize_blobs_skipped']} / 候选 {res['candidates']} / "
        f"文本扫描 {res['text_blobs_scanned']}"
        + (f" / 未可达 {res['unreachable_blobs']}" if args.unreachable else "")
    )
    if res["problems"]:
        print(f"RESULT: FAIL ({len(res['problems'])} 处问题)")
        return 1
    print("RESULT: PASS (候选 blob 全部解析，0 处泄漏)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
