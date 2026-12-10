from __future__ import annotations

import ast
import base64
from collections import defaultdict
from datetime import date
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Any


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
    assert 'class="report-header-title"' in html
    assert 'class="report-toolbar"' in html
    assert html.index('class="report-toolbar"') < html.index('id="report-tabs"')
    for emoji in ("📥", "🕘", "📊", "🧧"):
        assert emoji not in html
    for btn_id in ("report-pdf-btn", "report-version-btn", "visualization-btn", "share-card-btn"):
        assert f'id="{btn_id}"' in html

    # .report-pdf-btn must be compact inline-flex, never full-width block bar
    m = re.search(r"\.report-pdf-btn\s*\{([^}]+)\}", panels_css)
    assert m, ".report-pdf-btn rule missing"
    assert "inline-flex" in m.group(1)

    # .report-tabs occupies full row below header and wraps without being crushed by toolbar
    tabs_m = re.search(r"\.report-tabs\s*\{([^}]+)\}", panels_css)
    assert tabs_m, ".report-tabs rule missing"
    assert "flex-wrap: wrap" in tabs_m.group(1)

    # PDF download fetches binary blob and uses unified _saveBlob / save_file_base64 bridge
    assert "save_file_base64" in app_js
    assert "/download')" in app_js
    assert "_saveBlob(pdfBlob" in app_js

    # R-95 empty four_pillars guard
    assert "export function hasValidFourPillars(chart)" in bazi_js
    assert "fp.day && fp.hour && fp.day.gan" in bazi_js


def test_timeline_js_uses_chinese_labels_and_valid_markarea_coords():
    timeline_js = (ROOT / "static" / "js" / "timeline.js").read_text(encoding="utf-8")
    assert "DOMAIN_LABELS" in timeline_js
    for zh_label in ("事业", "财运", "感情", "健康", "家庭", "性格", "学业", "年运"):
        assert zh_label in timeline_js
    assert "xAxis: String(clampedStart)" in timeline_js
    assert "xAxis: String(clampedEnd)" in timeline_js
    assert "year: startYear" not in timeline_js
    assert "cdn.jsdelivr.net" not in timeline_js


def _load_timeline_symbols():
    """Extract timeline builder helpers from api_server.py without importing FastAPI/anyio."""
    src = (ROOT / "api_server.py").read_text(encoding="utf-8")
    tree = ast.parse(src, filename="api_server.py")
    const_names = {"_SHISHEN_GROUPS", "_ZHI_CHONG_PAIRS", "_ZHI_LIUHE_PAIRS"}
    fn_names = {
        "_expand_shishen_tokens",
        "_score_timeline_pillar",
        "_extract_timeline_scoring_ctx",
        "_build_timeline_data",
        "_generate_future_warnings",
    }
    wanted = []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if any(n in const_names for n in names):
                wanted.append(node)
        elif isinstance(node, ast.FunctionDef) and node.name in fn_names:
            wanted.append(node)
    mod = ast.Module(body=wanted, type_ignores=[])
    ast.fix_missing_locations(mod)

    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    import auto_analyzer
    import bazi_calculator

    class _StubDataStore:
        @staticmethod
        def list_life_events(chart_id=None):
            return []

        @staticmethod
        def list_model_outputs(chart_id=None, limit=100):
            return []

    ns = {
        "Any": Any,
        "date": date,
        "defaultdict": defaultdict,
        "bazi_calculator": bazi_calculator,
        "_auto_analyze": auto_analyzer.auto_analyze,
        "data_store": _StubDataStore,
    }
    exec(compile(mod, "api_server.py", "exec"), ns)  # noqa: S102
    return ns, bazi_calculator


def test_timeline_data_populates_dayun_and_full_year_liunian_scores():
    ns, bazi_calculator = _load_timeline_symbols()
    chart = bazi_calculator.compute_chart(1988, 2, 20, 11, 0, "male", "秦皇岛")
    data = ns["_build_timeline_data"](chart, chart_id="test_c")

    assert data["chart_id"] == "test_c"
    assert data["birth_year"] == 1988
    assert len(data["dayun"]) >= 8
    for dy in data["dayun"]:
        assert dy["gan_zhi"]
        assert 0 < dy["score"] <= 1

    years = [item["year"] for item in data["liunian"]]
    assert years[0] == 1988
    assert years[-1] >= date.today().year + 5
    assert len(years) == years[-1] - years[0] + 1
    for item in data["liunian"]:
        assert item["gan_zhi"]
        assert 0 < item["score"] <= 1


def test_correction_mode_can_be_exited_via_cancel_button_toggle_or_escape():
    html = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")
    state_js = (ROOT / "static" / "js" / "state.js").read_text(encoding="utf-8")
    app_js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")

    assert 'id="correct-cancel-btn"' in html
    assert "correct-cancel-btn" in state_js
    assert "document.getElementById('correct-btn').style.display = 'none'" not in state_js
    assert "退出指正" in state_js
    assert "CorrectionManager.isCorrecting()" in app_js
    assert "e.key === 'Escape'" in app_js
    assert "getElementById('correct-cancel-btn')" in app_js


def test_machine_json_is_removed_from_prompt_and_stripped_from_chat():
    prompt_md = (ROOT / "prompts" / "structured_reasoning_v1.md").read_text(encoding="utf-8")
    markdown_js = (ROOT / "static" / "js" / "markdown.js").read_text(encoding="utf-8")
    stream_js = (ROOT / "static" / "js" / "stream.js").read_text(encoding="utf-8")
    ui_js = (ROOT / "static" / "js" / "ui.js").read_text(encoding="utf-8")

    assert "```json" not in prompt_md
    assert "export function stripMachineJson" in markdown_js
    assert "stripMachineJson" in stream_js
    assert "stripMachineJson" in ui_js


def test_strip_machine_json_behavior_with_node():
    import pytest

    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    probe_ver = subprocess.run([node, "--version"], capture_output=True)
    if probe_ver.returncode == 3221225794:
        pytest.skip("sandbox blocks .venv python from spawning node.exe (0xC0000142)")

    js_url = (ROOT / "static" / "js" / "markdown.js").as_uri()
    probe = f"""
import({js_url!r}).then(({{ stripMachineJson, renderMarkdown }}) => {{
  const sample = [
    '## 一、核心判断',
    '日主身强，感情缘分宜循序渐进。',
    '',
    '### 六、结构化摘要',
    '```json',
    '{{',
    '"prompt_version": "srp_v1",',
    '"reasoning_protocol": "xuanjizi_srp_v1",',
    '"domain": "relationship",',
    '"revised_section": "marriage",',
    '"severity_items": [{{"item": "财星多现", "level": 3}}],',
    '"counter_evidence": ["正财主导"],',
    '"event_mappings": [{{"period": "34-43岁 戊午运"}}]',
    '}}'
  ].join('\\n');

  const stripped = stripMachineJson(sample);
  if (!stripped.includes('日主身强，感情缘分宜循序渐进。')) throw new Error('lost user text');
  if (stripped.includes('prompt_version') || stripped.includes('xuanjizi_srp_v1')) throw new Error('leaked json');
  if (stripped.includes('结构化摘要')) throw new Error('dangling heading in chat');

  const bareSample = '正常解读。\\n{{\\n"prompt_version": "srp_v1",\\n"xuanjizi_srp_v1": true\\n}}';
  if (stripMachineJson(bareSample) !== '正常解读。') throw new Error('bare split failed');

  const html = renderMarkdown(sample);
  if (!html.includes('<details class="machine-json">')) throw new Error('missing folded details');
  if (html.includes('<h3>六、结构化摘要</h3>')) throw new Error('dangling heading in report');
}});
"""
    proc = subprocess.run([node, "--input-type=module", "-e", probe], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr or proc.stdout
