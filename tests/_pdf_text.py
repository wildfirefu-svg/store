"""PDF 正文抽取（测试侧工具）：优先 pdftotext，缺失时退回 pypdf。

背景（e480）：本机没有 poppler 的 `pdftotext`，`test_f1_f11_f7` / `test_m1_delivery_flow` /
`test_p05_theme_conflicts` / `test_p08_archive_viewer` 里「PDF 正文与档案一致」的断言被整段
`pytest.skip` 掉——报告正文从来没在这台机器上被比对过。`pypdf` 已随项目安装，能抽出中文
（实测 fpdf2 生成的报告含 ToUnicode 映射），因此改用它作为回退，把跳过变成真跑。

返回的文本已做空白折叠（`' '.join(text.split())`），与原先 pdftotext 路径的归一化口径一致；
两条路径都不比对版面空格，只比对正文内容。
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


def _normalize(text: str) -> str:
    return " ".join(text.split())


def available() -> bool:
    """是否有任何可用的抽取后端。"""
    if shutil.which("pdftotext"):
        return True
    try:
        import pypdf  # noqa: F401
    except ImportError:
        return False
    return True


def extract_text(pdf_path: str | Path) -> str | None:
    """抽取并归一化 PDF 正文；两种后端都不可用时返回 None（调用方据此 skip）。"""
    path = Path(pdf_path)
    exe = shutil.which("pdftotext")
    if exe:
        out = subprocess.run(
            [exe, "-enc", "UTF-8", str(path), "-"], capture_output=True, check=True
        ).stdout
        return _normalize(out.decode("utf-8", "replace"))

    try:
        from pypdf import PdfReader
    except ImportError:  # pragma: no cover - 环境缺 pypdf 时才会走到
        return None

    reader = PdfReader(str(path))
    pages = [(page.extract_text() or "") for page in reader.pages]
    return _normalize("\n".join(pages))
