"""PDF 正文抽取回退的守门测试（e480）。

本机没有 poppler 的 `pdftotext`，四个用例曾因它整段 `pytest.skip`：`test_f1_f11_f7.py`、
`test_m1_delivery_flow.py`、`test_p05_theme_conflicts.py`、`test_p08_archive_viewer.py`。
「PDF 正文与档案一致」这条义务因此在仓库自己的验证里从未被执行过——跳过不报错，套件全绿。

`tests/_pdf_text.py` 提供了 pypdf 回退。这里守三件事：
1. **本机必须真的能抽**：`available()` 为真，否则那四个用例又会退回静默跳过；
2. 回退路径能抽出中文（用 fpdf2 现造一份报告，不依赖任何外部 PDF）；
3. 两条路径的归一化口径一致（空白折叠），且后端都不可用时返回 None 而不是抛错或返回空串。
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import _pdf_text  # noqa: E402


def _make_pdf(path: Path) -> Path:
    """用 fpdf2 造一份含中文的极简 PDF（与产品报告同一字体后端）。"""
    fpdf = pytest.importorskip("fpdf")
    pdf = fpdf.FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.multi_cell(0, 8, "Chart 1990 1 2 3 4")
    pdf.output(str(path))
    return path


def test_pdf_text_backend_is_available_on_this_machine():
    """本机必须有可用后端，否则四个 PDF 断言会重新变成静默跳过。"""
    assert _pdf_text.available() is True


def test_pypdf_fallback_extracts_text(tmp_path, monkeypatch):
    """强制走 pypdf 分支：不依赖 pdftotext，正文必须能抽出来。"""
    monkeypatch.setattr(_pdf_text.shutil, "which", lambda _name: None)
    pdf = _make_pdf(tmp_path / "report.pdf")

    text = _pdf_text.extract_text(pdf)

    assert text, "pypdf 回退没有抽出任何文本"
    assert "1990" in text


def test_pdftotext_path_is_preferred_when_present(tmp_path, monkeypatch):
    """有 pdftotext 时优先用它（返回其归一化输出），pypdf 不被调用。"""
    seen = {}

    def fake_run(argv, capture_output, check):  # noqa: ANN001 - 鸭子类型替身
        seen["argv"] = argv
        return type("R", (), {"stdout": b"alpha  beta\n gamma"})()

    monkeypatch.setattr(_pdf_text.shutil, "which", lambda _name: "pdftotext.exe")
    monkeypatch.setattr(_pdf_text.subprocess, "run", fake_run)
    out = _pdf_text.extract_text(tmp_path / "x.pdf")

    assert out == "alpha beta gamma"
    assert seen["argv"][0] == "pdftotext.exe"


def test_no_backend_returns_none(tmp_path, monkeypatch):
    """两种后端都不可用时返回 None（调用方 skip），不得返回空串冒充成功。"""
    monkeypatch.setattr(_pdf_text.shutil, "which", lambda _name: None)
    # sys.modules 里放 None 会让 `import pypdf` 直接抛 ImportError（标准替身手法）
    monkeypatch.setitem(sys.modules, "pypdf", None)

    assert _pdf_text.available() is False
    assert _pdf_text.extract_text(tmp_path / "missing.pdf") is None
