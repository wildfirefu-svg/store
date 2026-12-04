from pathlib import Path

INDEX = Path("templates/index.html")


def test_index_does_not_depend_on_external_font_or_chart_cdn():
    html = INDEX.read_text(encoding="utf-8")

    assert "fonts.googleapis.com" not in html
    assert "fonts.gstatic.com" not in html
    assert "cdn.jsdelivr.net" not in html
    assert "/static/vendor/echarts.min.js" in html
    assert "/static/css/fonts.css" in html


def test_data_tools_modal_exists_and_is_wired():
    """R-P10-1：备份/恢复/导出弹窗必须真实接线到 app.js 与对应 API，不允许死按钮。"""
    html = INDEX.read_text(encoding="utf-8")
    dom_ids = (
        "data-tools-modal", "data-tools-link", "data-backup-btn",
        "data-restore-btn", "data-restore-file", "data-export-btn", "data-tools-close",
    )
    for dom_id in dom_ids:
        assert f'id="{dom_id}"' in html, f"index.html 缺少 #{dom_id}"

    js = Path("static/app.js").read_text(encoding="utf-8")
    for dom_id in dom_ids:
        assert dom_id in js, f"static/app.js 未接线 #{dom_id}"
    for endpoint in ("/admin/backup/download", "/admin/restore/upload", "/export"):
        assert endpoint in js, f"static/app.js 未调用 {endpoint}"


def test_local_echarts_bundle_exists_and_looks_like_echarts():
    path = Path("static/vendor/echarts.min.js")

    assert path.exists()
    text = path.read_text(encoding="utf-8", errors="ignore")
    assert "echarts" in text[:5000].lower()
    assert path.stat().st_size > 100_000
