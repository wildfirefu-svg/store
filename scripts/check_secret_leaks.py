"""Secret-leak scan over tracked files and local evidence/logs (goal §11 / R-27 C6).

Bounded on purpose: `git ls-files` plus a few explicit globs. A repo-wide rglob walks
`.venv` and `.tmp` payloads and takes minutes.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT_DEFAULT = Path(__file__).resolve().parent.parent

PATTERNS = {
    # 名字两侧可能带引号（JSON/YAML 形态）——`"BAZI_API_KEY": "xxx"` 必须命中（e401）。
    "api_key_assignment": re.compile(
        r"[\"']?BAZI_API_KEY[\"']?[ \t]*[=:][ \t]*[\"']?([A-Za-z0-9_\-\.]{6,})"
    ),
    "bearer_header": re.compile(
        r"Authorization['\"]?[ \t]*[:=][ \t]*['\"]?Bearer[ \t]+([A-Za-z0-9_\-\.]{8,})"
    ),
    "session_cookie": re.compile(r"bazi_session=([A-Za-z0-9_\-]{20,})"),
    "anthropic_key": re.compile(r"(sk-ant-[A-Za-z0-9_\-]{10,})"),
    "openai_like_key": re.compile(r"(\bsk-[A-Za-z0-9]{20,})"),
    # 供应商前缀形态（e402）：这些格式自带校验结构，误报率低，且 sk-/Bearer 类模式抓不到。
    "aws_access_key": re.compile(r"(\bAKIA[0-9A-Z]{16}\b)"),
    "github_token": re.compile(r"(\bgh[pousr]_[A-Za-z0-9]{20,}\b)"),
    "slack_token": re.compile(r"(\bxox[abposr]-[A-Za-z0-9\-]{10,}\b)"),
    "google_api_key": re.compile(r"(\bAIza[0-9A-Za-z_\-]{35}\b)"),
}

# Placeholders, code identifiers and documented examples — not secrets.
ALLOW_VALUES = {
    "your-auth-key-here",
    "YOUR_API_KEY",
    "sk-ant-your-key-here",
    "_load_auth_key",
    "e2e-secret-key",
    "ReviewSyntheticOnly12345678",
    "offline-placeholder",
    "API_KEY",
    "_API_KEY",
    "original_key",
    # AWS 官方示例键，出现在 e693 的密钥命中归因表（status.md §326）
    "AKIAIOSFODNN7EXAMPLE",
}
ALLOW_PREFIXES = ("your-", "YOUR_", "sk-ant-your", "_load_", "api_key", "os.environ",
                  "OFFLINE", "PLACEHOLDER", "TEST-", "EXAMPLE", "DUMMY", "CHANGEME")
ALLOW_PATHS = {
    ".env.example",
    # e693：两门密钥扫描自己的夹具，必须含 key 形状字面量（正向断言用到 prodkey123456 等），
    # 否则门会被自己的测试判红。其余路径不受影响。
    "tests/test_secret_history.py",
    "tests/test_secret_leaks.py",
}

EXTRA_GLOBS = (
    ".tmp/*.log",
    "docs/acceptance/software-delivery/r13-2026-10-22/evidence/**/*.log",
    "docs/acceptance/software-delivery/r13-2026-10-22/evidence/**/*.json",
)
SUFFIXES = {".log", ".txt", ".json", ".js", ".html", ".md", ".env", ".py", ".yml", ".yaml", ".ini", ".cfg"}


def candidate_files(root: Path) -> list[Path]:
    out = subprocess.run(
        ["git", "--no-optional-locks", "ls-files"],
        cwd=root, capture_output=True, text=True, encoding="utf-8",
    ).stdout
    files = [root / line for line in out.splitlines() if line]
    for pattern in EXTRA_GLOBS:
        files.extend(root.glob(pattern))
    return files


def _allowed(value: str, rel: str) -> bool:
    return value in ALLOW_VALUES or value.startswith(ALLOW_PREFIXES) or rel in ALLOW_PATHS


def scan(root: Path) -> tuple[int, list[str], dict[str, int]]:
    files = [
        p for p in candidate_files(root)
        if p.is_file() and (p.suffix in SUFFIXES or ".env" in p.name)
    ]
    problems: list[str] = []
    excluded: dict[str, int] = {name: 0 for name in PATTERNS}
    for path in files:
        rel = path.relative_to(root).as_posix()
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for name, pattern in PATTERNS.items():
            for m in pattern.finditer(text):
                value = m.group(1)
                if _allowed(value, rel):
                    excluded[name] += 1
                    continue
                lineno = text.count("\n", 0, m.start()) + 1
                head = value[:1]
                problems.append(
                    f"{rel}:{lineno}: 疑似 {name} 泄漏"
                    f"（已脱敏，值长度 {len(value)}，起始字符 {head!r}）"
                )
    return len(files), problems, excluded


PAYLOAD_DEFAULT = ROOT_DEFAULT / "dist" / "XuanJiZi"


def scan_payload(payload: Path) -> tuple[int, int, list[str]]:
    """按字节扫打包载荷：PyInstaller 产物里不该出现任何凭据。

    二进制按 latin-1 解码（1:1 字节映射，不丢内容、不报错）；命中同样脱敏。
    """
    files = 0
    total = 0
    problems: list[str] = []
    if not payload.is_dir():
        return 0, 0, [f"{payload}: 载荷目录不存在"]
    for path in sorted(payload.rglob("*")):
        if not path.is_file():
            continue
        files += 1
        try:
            raw = path.read_bytes()
        except OSError as exc:
            problems.append(f"{path.name}: 读取失败 {exc.__class__.__name__}")
            continue
        total += len(raw)
        text = raw.decode("latin-1")
        rel = path.relative_to(payload).as_posix()
        for name, pattern in PATTERNS.items():
            for m in pattern.finditer(text):
                value = m.group(1)
                if _allowed(value, rel):
                    continue
                problems.append(
                    f"{rel} (payload): 疑似 {name} 泄漏"
                    f"（已脱敏，值长度 {len(value)}，起始字符 {value[:1]!r}）"
                )
    return files, total, problems


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="scan for leaked service keys/secrets")
    ap.add_argument("--root", type=Path, default=ROOT_DEFAULT)
    ap.add_argument("--payload", type=Path, default=None,
                    help="同时按字节扫描打包载荷目录（默认 dist/XuanJiZi）")
    ap.add_argument("--payload-only", action="store_true",
                    help="只扫载荷，不扫工作树/历史面")
    args = ap.parse_args(argv)
    root = args.root.resolve()
    if not (root / ".git").exists():
        print("RESULT: FAIL: 不是 git 仓库，无法枚举受跟踪文件")
        return 1
    if args.payload_only:
        count, problems, excluded = 0, [], {name: 0 for name in PATTERNS}
    else:
        count, problems, excluded = scan(root)
    payload_files = payload_bytes = 0
    if args.payload is not None or args.payload_only:
        payload_files, payload_bytes, payload_problems = scan_payload(
            (args.payload or PAYLOAD_DEFAULT).resolve()
        )
        problems = problems + payload_problems
    for p in problems:
        print("[LEAK]", p)
    total_excluded = sum(excluded.values())
    if problems:
        print(f"RESULT: FAIL ({len(problems)} 处疑似泄漏；扫描 {count} 文件)")
        return 1
    extra = ""
    if payload_files or args.payload_only:
        extra = f"；载荷 {payload_files} 文件 / {payload_bytes:,} B"
    print(f"RESULT: PASS (扫描 {count} 个文件，0 处泄漏；{total_excluded} 处占位/标识符已按白名单排除{extra})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
