from __future__ import annotations

import ast
import base64
from collections import defaultdict
from datetime import date
import json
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


def test_zeri_fixes_branch_shadowing_full_month_and_rich_fields():
    kb_dir = str(ROOT / "knowledge-base")
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    if kb_dir not in sys.path:
        sys.path.insert(0, kb_dir)

    import bazi_calculator
    import zeri

    # 1988-02-20 11:00 男 秦皇岛 (年支辰 月支寅 日支巳 时支午)
    chart = bazi_calculator.compute_chart(1988, 2, 20, 11, 0, "male", "秦皇岛")

    # 非巳日（如丑日）绝不能误报「日支害月柱寅」
    _, reasons_chou = zeri.score_day_personal("丁", "丑", chart, "开业")
    assert not any("害月柱" in r for r in reasons_chou), reasons_chou
    # 真正巳日才触发「日支巳害月柱寅」
    _, reasons_si = zeri.score_day_personal("癸", "巳", chart, "开业")
    assert any("害月柱寅" in r for r in reasons_si), reasons_si

    # 必须覆盖 12 月全月 31 天（包含 29/30/31 日）并输出完整详细字段
    all_dec = zeri.find_good_dates(2026, 12, "开业", top_n=31, chart_data=chart)
    assert len(all_dec) == 31
    assert any(d["date"].endswith("-31") for d in all_dec)

    top5 = zeri.find_good_dates(2026, 12, "开业", top_n=5, chart_data=chart)
    assert len(top5) == 5
    scores = [d["score"] for d in top5]
    assert scores == sorted(scores, reverse=True)
    assert all(-50 <= s <= 250 for s in scores)
    for d in top5:
        assert d["ri_ganzhi"] and len(d["ri_ganzhi"]) == 2
        assert d["shishen"]
        assert d["level"] in ("上吉", "中吉", "平吉", "慎用")
        assert d["jianchu_desc"]
        assert d["chong_sha"].startswith("冲")
        assert len(d["good_hours"]) >= 2
        assert d["score_breakdown"]
        assert d["advice"]

    app_js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    assert "dt.ri_ganzhi" in app_js
    assert "dt.good_hours" in app_js
    assert "dt.score_breakdown" in app_js
    assert not re.search(r"\bdt\.ganzhi\b", app_js)
    assert not re.search(r"\bdt\.jianchu\b", app_js)

    markdown_js = (ROOT / "static" / "js" / "markdown.js").read_text(encoding="utf-8")
    assert "<blockquote>" in markdown_js


def _load_chat_tab_detector():
    src = (ROOT / "api_server.py").read_text(encoding="utf-8")
    tree = ast.parse(src, filename="api_server.py")
    const_names = {"_VALID_CHAT_TOPICS", "_CHAT_DATA_SEPARATORS"}
    wanted = []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if any(n in const_names for n in names):
                wanted.append(node)
        elif isinstance(node, ast.FunctionDef) and node.name == "_detect_chat_tab":
            wanted.append(node)
    mod = ast.Module(body=wanted, type_ignores=[])
    ast.fix_missing_locations(mod)
    ns = {}
    exec(compile(mod, "api_server.py", "exec"), ns)  # noqa: S102
    return ns["_detect_chat_tab"]


def test_detect_chat_tab_and_archive_stream_and_card_fixes():
    detect = _load_chat_tab_detector()

    # ① 取名 prompt 含注入 JSON 中的「官运」，绝不能误判成 career
    name_prompt = (
        '请严格按照系统提示词中的"名字分析模板"格式，为以下候选名字逐一评测并排序。\n\n'
        '姓氏：陈　性别：male\n候选名字：\n[{"name":"陈翔旭","detail":"利官运、五行补水"}]'
    )
    assert detect(name_prompt) == "name"

    # ② 合婚 prompt 含「合婚分析模板」，必须判为 hehun 而非 sihechu
    hehun_prompt = (
        '请严格按照系统提示词中的"合婚分析模板"格式，根据以下数据生成合婚报告。\n\n'
        '合婚数据：\n{"score": 82, "note": "官运平稳"}'
    )
    assert detect(hehun_prompt) == "hehun"

    # 显式 topic 优先生效；非法 explicit_topic 回退到指令扫描
    assert detect("随便看看", explicit_topic="hehun") == "hehun"
    assert detect("随便看看", explicit_topic="name") == "name"
    assert detect(name_prompt, explicit_topic="invalid_topic") == "name"

    # ③ 档案复用流补发 report 事件；tool_name_map 含 hehun
    api_src = (ROOT / "api_server.py").read_text(encoding="utf-8")
    assert "yield _sse_event('report', {'text': archived_text, 'tab': report_tab})" in api_src
    assert "'hehun': '合婚分析'" in api_src
    assert "topic: str | None = Query(None)" in api_src

    # 前端 topic 透传且工具回调不再把 innerHTML 回写进 Markdown 缓存
    api_js = (ROOT / "static" / "js" / "api.js").read_text(encoding="utf-8")
    stream_js = (ROOT / "static" / "js" / "stream.js").read_text(encoding="utf-8")
    app_js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    assert "params.set('topic', options.topic)" in api_js
    assert "streamOptions.topic = forceTab" in stream_js
    assert not re.search(r"ReportTabs\.set\([^;]*innerHTML", app_js)

    # ⑤ 表格单元格支持 **bold**
    markdown_js = (ROOT / "static" / "js" / "markdown.js").read_text(encoding="utf-8")
    assert "_renderMdTable" in markdown_js and "<b>$1</b>" in markdown_js

    # ④⑥ 卡片页支持拼音五行键与 Canvas PNG 导出 / 原生保存
    card_html = (ROOT / "templates" / "card.html").read_text(encoding="utf-8")
    for key in ("'jin'", "'mu'", "'shui'", "'huo'", "'tu'"):
        assert key in card_html
    assert "toDataURL('image/png')" in card_html
    assert "save_file_base64" in card_html


def test_static_cache_header_and_stream_reply_persistence():
    api_src = (ROOT / "api_server.py").read_text(encoding="utf-8")
    assert "async def static_assets_cache_middleware" in api_src
    assert '"/static/js/"' in api_src
    assert '"/static/css/"' in api_src
    assert '"/static/app.js"' in api_src
    assert 'response.headers["Cache-Control"] = "no-cache"' in api_src

    stream_js = (ROOT / "static" / "js" / "stream.js").read_text(encoding="utf-8")
    assert "import { ChatHistory" in stream_js
    assert "正在调用玄机子 AI 分析…" in stream_js
    assert "ChatHistory.append(historyChartId, 'agent', finalBubbleText, currentTool)" in stream_js

    index_html = (ROOT / "templates" / "index.html").read_text(encoding="utf-8")
    assert "/static/app.js?v=20261211c" in index_html


def test_report_layout_toc_plain_summary_and_correction_validation_routing():
    panels_css = (ROOT / "static" / "css" / "panels.css").read_text(encoding="utf-8")
    for selector in (".report-toc", ".report-toc-highlight", ".report-plain-summary", ".report-content b"):
        assert selector in panels_css

    markdown_js = (ROOT / "static" / "js" / "markdown.js").read_text(encoding="utf-8")
    assert "report-plain-summary" in markdown_js
    assert "report-toc" in markdown_js
    assert "export function _renderInline" in markdown_js

    app_js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    assert ".report-toc-item[data-target]" in app_js
    assert "scrollIntoView" in app_js
    assert "targetTab" in app_js and "originalReport" in app_js
    assert "initCorrectBtn" in app_js

    api_src = (ROOT / "api_server.py").read_text(encoding="utf-8")
    assert "详见右侧报告末尾「系统校验提示」" in api_src


def test_ziwei_grid_fits_container_without_horizontal_clipping():
    panels_css = (ROOT / "static" / "css" / "panels.css").read_text(encoding="utf-8")
    assert "min-width: 560px" not in panels_css
    assert "repeat(4, minmax(0, 1fr))" in panels_css
    for selector in (".palace-top", ".palace-footer", ".hua-badge"):
        assert selector in panels_css

    ziwei_js = (ROOT / "static" / "js" / "render-ziwei.js").read_text(encoding="utf-8")
    for token in ("palace-top", "palace-footer", "hua-badge"):
        assert token in ziwei_js


def test_overview_preserved_when_switching_to_visualization_and_back():
    stream_js = (ROOT / "static" / "js" / "stream.js").read_text(encoding="utf-8")
    assert "if (tab !== 'overview')" in stream_js
    assert "tid === 'overview' || tid === 'visualization'" in stream_js

    ui_js = (ROOT / "static" / "js" / "ui.js").read_text(encoding="utf-8")
    assert "_timelineCleanup" in ui_js
    assert "if (tid === 'visualization') continue;" in ui_js


def test_mingzhu_edit_endpoint_and_ui_wiring(tmp_path, monkeypatch):
    api_src = (ROOT / "api_server.py").read_text(encoding="utf-8")
    assert "class UpdateChartRequest(ChartBirthInfo):" in api_src
    assert '@app.put("/api/charts/{chart_id}")' in api_src
    assert "data_store.save_chart_partial(" in api_src

    api_js = (ROOT / "static" / "js" / "api.js").read_text(encoding="utf-8")
    assert "export async function apiUpdateChart" in api_js
    assert "method: 'PUT'" in api_js

    ui_js = (ROOT / "static" / "js" / "ui.js").read_text(encoding="utf-8")
    assert "export async function showEditModal" in ui_js
    assert "mingzhu-edit" in ui_js
    assert "window._solarOriginal = null" in ui_js

    app_js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    assert "apiUpdateChart" in app_js and "editChartId" in app_js

    panels_css = (ROOT / "static" / "css" / "panels.css").read_text(encoding="utf-8")
    assert ".mingzhu-edit" in panels_css

    # 验证隔离临时数据库下：改名不升版、改出生信息自动升版且保留旧版快照（不触碰真实用户库）
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    import bazi_calculator
    import data_store

    monkeypatch.setattr(data_store, "DB_PATH", str(tmp_path / "test_edit.db"))
    data_store.init_db()

    birth1 = {"year": 1992, "month": 5, "day": 15, "hour": 8, "minute": 0, "gender": "male", "location": "北京"}
    chart1 = bazi_calculator.compute_chart(**birth1)
    v1 = data_store.save_chart_partial("edit_c1", name="初始姓名", birth_info=birth1, chart_data=chart1)
    assert v1 == 1

    v_rename = data_store.save_chart_partial("edit_c1", name="新姓名", birth_info=birth1, chart_data=chart1)
    assert v_rename == 1
    assert data_store.get_chart("edit_c1")["name"] == "新姓名"

    birth2 = {"year": 1992, "month": 5, "day": 15, "hour": 14, "minute": 30, "gender": "male", "location": "上海"}
    chart2 = bazi_calculator.compute_chart(**birth2)
    v2 = data_store.save_chart_partial("edit_c1", name="新姓名", birth_info=birth2, chart_data=chart2)
    assert v2 == 2
    assert data_store.get_chart_version("edit_c1", 1)["birth_info"]["hour"] == 8
    assert data_store.get_chart("edit_c1")["birth_info"]["hour"] == 14


def test_hehun_returns_complete_four_pillars_and_preserves_gender(tmp_path):
    kb_dir = str(ROOT / "knowledge-base")
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    if kb_dir not in sys.path:
        sys.path.insert(0, kb_dir)

    import bazi_calculator
    import hehun

    chart1 = bazi_calculator.compute_chart(1988, 2, 20, 11, 0, "female", "秦皇岛")
    chart1["birth_info"]["name"] = "甲方测试"
    chart2 = bazi_calculator.compute_chart(1990, 5, 12, 8, 30, "male", "北京")
    chart2["birth_info"]["name"] = "乙方测试"

    p1 = tmp_path / "c1.json"
    p2 = tmp_path / "c2.json"
    p1.write_text(json.dumps(chart1, ensure_ascii=False), encoding="utf-8")
    p2.write_text(json.dumps(chart2, ensure_ascii=False), encoding="utf-8")

    res = hehun.hehun_analysis(str(p1), str(p2), "female", "male")
    for idx, expected_gender in (("person1", "female"), ("person2", "male")):
        person = res[idx]
        assert person["gender"] == expected_gender
        assert person["day"] and person["hour"] != ""
        assert len(person["bazi"].split()) == 4
        assert set(("year", "month", "day", "hour")).issubset(person["four_pillars"].keys())
        assert person["wuxing_stats"]
        assert isinstance(person["dayun"], list) and len(person["dayun"]) >= 1

    api_src = (ROOT / "api_server.py").read_text(encoding="utf-8")
    assert "gender1: str | None = None" in api_src
    assert "_enrich_for_hehun" in api_src

    app_js = (ROOT / "static" / "app.js").read_text(encoding="utf-8")
    assert "body.gender1 = m1.gender" in app_js and "body.gender2 = m2.gender" in app_js
