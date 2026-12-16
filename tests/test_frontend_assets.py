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


def test_app_icon_assets_are_valid_and_multi_size():
    from PIL import Image

    ico_path = Path("static/icons/xuanjizi.ico")
    png_path = Path("static/icons/icon-192.png")
    assert ico_path.is_file()
    assert png_path.is_file()

    with Image.open(ico_path) as im:
        sizes = im.ico.sizes()
        assert {(16, 16), (32, 32), (256, 256)} <= sizes

    with Image.open(png_path) as im:
        assert im.size == (192, 192)
        assert im.mode == "RGBA"


def test_app_icon_is_wired_into_html_spec_iss_and_desktop():
    for page in ("templates/index.html", "templates/card.html", "static/clients.html"):
        html = Path(page).read_text(encoding="utf-8")
        assert "/static/icons/xuanjizi.ico" in html, f"{page} 缺少 .ico favicon"
        assert "/static/icons/icon-192.png" in html, f"{page} 缺少 192px PNG favicon"

    assert "icon='static/icons/xuanjizi.ico'" in Path("app.spec").read_text(encoding="utf-8")
    assert r"SetupIconFile=..\static\icons\xuanjizi.ico" in Path("installer/xuanjizi.iss").read_text(encoding="utf-8")
    assert "xuanjizi.ico" in Path("desktop_app.py").read_text(encoding="utf-8")
