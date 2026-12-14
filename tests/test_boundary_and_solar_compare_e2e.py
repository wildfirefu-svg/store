# -*- coding: utf-8 -*-
"""v1.1 项 3 / 项 6 的前端行为级 Playwright 回归测试。

1. boundary_warnings（项 3）：2028-02-04 15:28（距预测立春 3 分钟）命盘的
   #bazi-table 底部必须渲染浅琥珀提示条；2000-06-15 12:30 常规盘无提示条。
2. solar-compare（项 6）：「真/平太阳时对比」按钮弹窗并排展示两种口径四柱，
   差异柱位高亮（乌鲁木齐 08:00 时柱 辛卯→壬辰），按默认真太阳时口径更新
   命盘后弹窗关闭、命盘仍正常渲染；Esc 可关闭弹窗。
"""
from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest
from playwright.sync_api import Page, sync_playwright

pytestmark = [pytest.mark.e2e]


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _create_chart_via_api(base_url: str, name: str, birth: dict) -> str:
    payload = dict(birth)
    payload["name"] = name
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url}/api/chart",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        assert resp.status == 200
        return json.loads(resp.read().decode("utf-8"))["chart_id"]


@pytest.fixture(scope="module")
def live_server(tmp_path_factory):
    port = _free_port()
    base_url = f"http://127.0.0.1:{port}"

    tmp_dir = Path(".tmp")
    tmp_dir.mkdir(exist_ok=True)
    log_path = tmp_dir / "e2e-v11c-uvicorn.log"
    log_file = log_path.open("w", encoding="utf-8")
    db_path = tmp_path_factory.mktemp("v11c-e2e-db") / "e2e-v11c.db"

    env = os.environ.copy()
    env.setdefault("BAZI_API_RETRIES", "0")
    env.setdefault("DEEPSEEK_API_KEY", "test-e2e-no-real-call")
    env["BAZI_DB_PATH"] = str(db_path)

    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "api_server:app", "--host", "127.0.0.1", "--port", str(port)],
        stdout=log_file,
        stderr=subprocess.STDOUT,
        env=env,
    )
    try:
        deadline = time.time() + 30
        ready = False
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(f"{base_url}/api/health", timeout=1) as resp:
                    if resp.status == 200:
                        ready = True
                        break
            except Exception:
                time.sleep(0.4)
        if not ready:
            pytest.fail(f"v1.1 项 3/6 E2E server failed to start; see {log_path}")

        ur_id = _create_chart_via_api(
            base_url,
            "边界盘",
            {"year": 2028, "month": 2, "day": 4, "hour": 15, "minute": 28,
             "gender": "male", "location": "北京"},
        )
        normal_id = _create_chart_via_api(
            base_url,
            "常规盘",
            {"year": 2000, "month": 6, "day": 15, "hour": 12, "minute": 30,
             "gender": "male", "location": "北京"},
        )
        xj_id = _create_chart_via_api(
            base_url,
            "乌鲁木齐盘",
            {"year": 1988, "month": 3, "day": 12, "hour": 8, "minute": 0,
             "gender": "female", "location": "乌鲁木齐"},
        )
        yield base_url, db_path, {"boundary": ur_id, "normal": normal_id, "urumqi": xj_id}
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
        log_file.close()


@pytest.fixture(scope="module")
def browser(live_server):
    # 本机 %LOCALAPPDATA%\Temp 对 Playwright 驱动不可写（mkdtemp EPERM），
    # 与 tests/test_e2e.py 的运行约束一致：TEMP/TMP 指向仓库内 Windows 形式目录。
    tmp_root = Path(".tmp").resolve() / "e2e-v11c-temp"
    tmp_root.mkdir(parents=True, exist_ok=True)
    old_temp = os.environ.get("TEMP")
    old_tmp = os.environ.get("TMP")
    os.environ["TEMP"] = str(tmp_root)
    os.environ["TMP"] = str(tmp_root)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(headless=True)
            yield b
            b.close()
    finally:
        if old_temp is None:
            os.environ.pop("TEMP", None)
        else:
            os.environ["TEMP"] = old_temp
        if old_tmp is None:
            os.environ.pop("TMP", None)
        else:
            os.environ["TMP"] = old_tmp


@pytest.fixture()
def page_with_errors(browser, live_server) -> tuple[Page, list[str], str, dict]:
    base_url, _, ids = live_server
    p = browser.new_page(viewport={"width": 1400, "height": 900})
    pageerrors: list[str] = []
    p.on("pageerror", lambda err: pageerrors.append(str(err)))
    p.route(
        "**/api/chat/stream**",
        lambda route: route.fulfill(
            status=200,
            headers={"Content-Type": "text/event-stream; charset=utf-8"},
            body='event: reply\ndata: {"text":"v1.1 mock reply","tool":null}\n\nevent: done\ndata: {"corrections":0}\n\n',
        ),
    )
    p.goto(base_url, wait_until="domcontentloaded")
    p.evaluate("() => { try { localStorage.clear(); sessionStorage.clear(); } catch(e) {} }")
    p.reload(wait_until="domcontentloaded")
    p.wait_for_selector('.mingzhu-card', timeout=15000)
    yield p, pageerrors, base_url, ids
    p.close()


def test_boundary_warnings_bar_visible_only_for_boundary_chart(page_with_errors):
    page, pageerrors, _, ids = page_with_errors

    page.click(f'.mingzhu-card[data-chart-id="{ids["boundary"]}"]')
    page.wait_for_selector('#bazi-table .pillars-row', timeout=10000)
    page.wait_for_selector('#bazi-table .boundary-warnings .boundary-warning-item', timeout=10000)
    bar_text = page.locator('#bazi-table .boundary-warnings').text_content() or ""
    assert "预测节气" in bar_text
    assert "月柱可能落于相邻节气" in bar_text

    page.click(f'.mingzhu-card[data-chart-id="{ids["normal"]}"]')
    page.wait_for_selector('#bazi-table .pillars-row', timeout=10000)
    assert page.query_selector('#bazi-table .boundary-warnings') is None
    assert pageerrors == []


def test_solar_compare_dialog_highlights_diff_and_apply_updates_chart(page_with_errors):
    page, pageerrors, _, ids = page_with_errors

    page.click(f'.mingzhu-card[data-chart-id="{ids["urumqi"]}"]')
    page.wait_for_selector('#bazi-table .pillars-row', timeout=10000)
    page.click('#solar-compare-btn')
    page.wait_for_selector('#solar-compare-modal:not(.hidden)', timeout=10000)

    rows = page.locator('#solar-compare-modal .sc-table tbody tr')
    assert rows.count() == 4
    diff_rows = page.locator('#solar-compare-modal .sc-table tbody tr.sc-diff')
    assert diff_rows.count() == 1
    diff_text = diff_rows.first.text_content() or ""
    assert "辛卯" in diff_text
    assert "壬辰" in diff_text
    assert page.query_selector('#solar-compare-modal .boundary-warnings') is None

    # Esc 关闭（全局弹窗 Esc 处理）
    page.keyboard.press('Escape')
    assert page.locator('#solar-compare-modal').evaluate("el => el.classList.contains('hidden')")

    # 重新打开并按默认真太阳时口径更新命盘
    page.click('#solar-compare-btn')
    page.wait_for_selector('#solar-compare-modal:not(.hidden)', timeout=10000)
    page.click('#solar-compare-apply-btn')
    page.wait_for_selector('#solar-compare-modal.hidden', state='attached', timeout=10000)
    page.wait_for_selector('#bazi-table .pillars-row', timeout=10000)
    bazi_text = page.locator('#bazi-table').text_content() or ""
    assert "辛卯" in bazi_text  # 真太阳时口径时柱
    assert pageerrors == []
