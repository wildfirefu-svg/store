from __future__ import annotations

import ast
import base64
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]


def _load_desktop_api_symbols():
    """Extract _FILE_FILTERS, _sanitize_filename, and DesktopApi without booting uvicorn/FastAPI."""
    src = (ROOT / "desktop_app.py").read_text(encoding="utf-8")
    tree = ast.parse(src, filename="desktop_app.py")
    wanted = []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if "_FILE_FILTERS" in names:
                wanted.append(node)
        elif isinstance(node, ast.FunctionDef) and node.name == "_sanitize_filename":
            wanted.append(node)
        elif isinstance(node, ast.ClassDef) and node.name == "DesktopApi":
            wanted.append(node)
    mod = ast.Module(body=wanted, type_ignores=[])
    ast.fix_missing_locations(mod)

    class _StubFileDialog:
        SAVE = 30

    class _StubWebview:
        FileDialog = _StubFileDialog

    import os
    ns = {
        "base64": base64,
        "os": os,
        "re": re,
        "webview": _StubWebview,
    }
    exec(compile(mod, "desktop_app.py", "exec"), ns)  # noqa: S102
    return ns


def test_desktop_app_enables_downloads_and_binds_js_api():
    src = (ROOT / "desktop_app.py").read_text(encoding="utf-8")
    assert 'webview.settings["ALLOW_DOWNLOADS"] = True' in src
    assert "js_api=desktop_api" in src
    assert "desktop_api._bind(window)" in src


def test_desktop_file_filters_conform_to_pywebview_regex():
    ns = _load_desktop_api_symbols()
    # pywebview.util.parse_file_type regex
    valid_file_filter = re.compile(
        r"^([\w ]+)\((\*(?:\.(?:\w+|\*))*(?:;\*(?:\.(?:\w+|\*))*)*)\)$"
    )
    for ext, filters in ns["_FILE_FILTERS"].items():
        assert ext.startswith(".")
        for item in filters:
            assert valid_file_filter.match(item), f"Invalid pywebview filter for {ext}: {item}"


def test_desktop_api_save_file_base64_and_open_allowlist(tmp_path, monkeypatch):
    ns = _load_desktop_api_symbols()
    DesktopApi = ns["DesktopApi"]
    target_pdf = tmp_path / "out" / "玄机子报告.pdf"

    class _FakeWindow:
        def __init__(self, ret):
            self.ret = ret
            self.last_kwargs = None

        def create_file_dialog(self, dialog_type, **kwargs):
            self.last_kwargs = {"dialog_type": dialog_type, **kwargs}
            return self.ret

    pdf_bytes = b"%PDF-1.4\n%xuanjizi test payload\n%%EOF\n"
    b64 = base64.b64encode(pdf_bytes).decode("ascii")

    api = DesktopApi()
    win = _FakeWindow((str(target_pdf),))
    api._bind(win)

    res = api.save_file_base64("玄机子命理报告:测试?.pdf", b64)
    assert res["saved"] is True
    assert Path(res["path"]) == target_pdf
    assert target_pdf.read_bytes() == pdf_bytes
    assert win.last_kwargs["save_filename"] == "玄机子命理报告_测试_.pdf"
    assert win.last_kwargs["file_types"][0] == "PDF 报告 (*.pdf)"

    # Cancel flow
    win.ret = None
    cancelled = api.save_file_base64("a.pdf", b64)
    assert cancelled == {"saved": False, "cancelled": True}

    # Security boundary: unsaved file cannot be opened via bridge
    other = tmp_path / "other.pdf"
    other.write_bytes(b"nope")
    denied = api.open_saved_file(str(other))
    assert denied["opened"] is False

    opened_paths = []
    monkeypatch.setattr(ns["os"], "startfile", lambda p: opened_paths.append(p), raising=False)
    allowed = api.open_saved_file(str(target_pdf))
    assert allowed == {"opened": True}
    assert opened_paths == [str(target_pdf.resolve())]


def test_workbench_ui_eliminates_stacked_bars_and_wires_blob_download():
    html = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")
    panels_css = (ROOT / "static" / "css" / "panels.css").read_text(encoding="utf-8")
    app_js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    bazi_js = (ROOT / "static" / "js" / "render-bazi.js").read_text(encoding="utf-8")

    # Report toolbar buttons are grouped inside .report-header / .report-toolbar with SVG icons
    assert 'class="report-header"' in html
    assert 'class="report-toolbar"' in html
    for emoji in ("📥", "🕘", "📊", "🧧"):
        assert emoji not in html
    for btn_id in ("report-pdf-btn", "report-version-btn", "visualization-btn", "share-card-btn"):
        assert f'id="{btn_id}"' in html

    # .report-pdf-btn must be compact inline-flex, never full-width block bar
    m = re.search(r"\.report-pdf-btn\s*\{([^}]+)\}", panels_css)
    assert m, ".report-pdf-btn rule missing"
    assert "inline-flex" in m.group(1)

    # PDF download fetches binary blob and uses unified _saveBlob / save_file_base64 bridge
    assert "save_file_base64" in app_js
    assert "/download')" in app_js
    assert "_saveBlob(pdfBlob" in app_js

    # R-95 empty four_pillars guard
    assert "export function hasValidFourPillars(chart)" in bazi_js
    assert "fp.day && fp.hour && fp.day.gan" in bazi_js
