"""R-97：空/缺字段 four_pillars 的前端行为级 Playwright 回归测试。

验证目标（区别于只读源代码字符串的资产级检查）：
1. 数据库中存在 four_pillars 为空或缺少 day.gan 的历史命盘时，在前端点击切换命主卡片，
   #bazi-table 必须渲染 .chart-empty-state（「命盘四柱数据待生成」），不得报错或抛 pageerror；
2. 再切回正常命盘时可恢复四柱排盘渲染；
3. 直接调用 static/js/render-bazi.js 的 hasValidFourPillars / renderBaziTable 对各类畸形入参均安全返回空态。
"""
from __future__ import annotations

import json
import os
import socket
import sqlite3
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


def _seed_malformed_charts(db_path: Path) -> None:
    """向隔离 e2e 库写入两条畸形 four_pillars 记录，复现 R-95 实机场景。"""
    birth = json.dumps(
        {"year": 1990, "month": 5, "day": 6, "hour": 9, "minute": 30, "gender": "male", "place": "北京"},
        ensure_ascii=False,
    )
    cases = [
        ("r97_empty_fp", "空四柱档案", json.dumps({"four_pillars": {}}, ensure_ascii=False)),
        (
            "r97_partial_fp",
            "缺日干档案",
            json.dumps(
                {
                    "four_pillars": {
                        "year": {"gan": "甲"},
                        "month": {"gan": "乙"},
                        "day": {},
                        "hour": {"gan": "丁"},
                    }
                },
                ensure_ascii=False,
            ),
        ),
    ]
    conn = sqlite3.connect(db_path)
    try:
        for cid, name, cdata in cases:
            conn.execute(
                """INSERT OR REPLACE INTO charts (chart_id, name, birth_info, chart_data, current_version)
                   VALUES (?, ?, ?, ?, 1)""",
                (cid, name, birth, cdata),
            )
            conn.execute(
                """INSERT OR REPLACE INTO chart_versions (chart_id, version, name, birth_info, chart_data, content_hash)
                   VALUES (?, 1, ?, ?, ?, '')""",
                (cid, name, birth, cdata),
            )
        conn.commit()
    finally:
        conn.close()


def _create_valid_chart_via_api(base_url: str, name: str) -> str:
    payload = json.dumps(
        {
            "year": 1990,
            "month": 5,
            "day": 6,
            "hour": 9,
            "minute": 30,
            "gender": "male",
            "name": name,
            "place": "北京",
        },
        ensure_ascii=False,
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url}/api/chart",
        data=payload,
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
    log_path = tmp_dir / "e2e-r97-uvicorn.log"
    log_file = log_path.open("w", encoding="utf-8")
    db_path = tmp_path_factory.mktemp("r97-e2e-db") / "e2e-r97.db"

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
            pytest.fail(f"R-97 E2E server failed to start; see {log_path}")

        _seed_malformed_charts(db_path)
        valid_chart_id = _create_valid_chart_via_api(base_url, "正常切换档案")
        yield base_url, db_path, valid_chart_id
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
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        yield b
        b.close()


@pytest.fixture()
def page_with_errors(browser, live_server) -> tuple[Page, list[str], str, str]:
    base_url, _, valid_chart_id = live_server
    p = browser.new_page(viewport={"width": 1400, "height": 900})
    pageerrors: list[str] = []
    p.on("pageerror", lambda err: pageerrors.append(str(err)))
    p.route(
        "**/api/chat/stream**",
        lambda route: route.fulfill(
            status=200,
            headers={"Content-Type": "text/event-stream; charset=utf-8"},
            body='event: reply\ndata: {"text":"R97 mock reply","tool":null}\n\nevent: done\ndata: {"corrections":0}\n\n',
        ),
    )
    p.goto(base_url, wait_until="domcontentloaded")
    p.evaluate("() => { try { localStorage.clear(); sessionStorage.clear(); } catch(e) {} }")
    p.reload(wait_until="domcontentloaded")
    p.wait_for_selector('.mingzhu-card[data-chart-id="r97_empty_fp"]', timeout=15000)
    yield p, pageerrors, base_url, valid_chart_id
    p.close()


def test_malformed_four_pillars_cards_render_empty_state_without_pageerror(page_with_errors):
    page, pageerrors, _, valid_chart_id = page_with_errors

    for cid in ("r97_empty_fp", "r97_partial_fp"):
        page.click(f'.mingzhu-card[data-chart-id="{cid}"]')
        page.wait_for_selector("#bazi-table .chart-empty-state", timeout=10000)
        bazi_text = page.locator("#bazi-table").text_content() or ""
        summary_text = (page.locator("#bazi-summary").text_content() or "").strip()
        assert "命盘四柱数据待生成" in bazi_text
        assert "八字渲染错误" not in bazi_text
        assert summary_text == ""
        assert pageerrors == [], f"切换畸形档案 {cid} 时触发 pageerror: {pageerrors}"

    page.click(f'.mingzhu-card[data-chart-id="{valid_chart_id}"]')
    page.wait_for_selector("#bazi-table .pillars-row", timeout=10000)
    normal_text = page.locator("#bazi-table").text_content() or ""
    assert "日主" in normal_text
    assert pageerrors == []


def test_render_bazi_module_handles_missing_and_partial_four_pillars(page_with_errors):
    page, pageerrors, _, _ = page_with_errors

    results = page.evaluate(
        """async () => {
            const mod = await import('/static/js/render-bazi.js');
            const cases = [
                null,
                {},
                { four_pillars: {} },
                { four_pillars: { year: {}, month: {}, day: {}, hour: {} } },
            ];
            return cases.map((c) => {
                const valid = mod.hasValidFourPillars(c);
                mod.renderBaziTable(c);
                const emptyTitle = document.querySelector('#bazi-table .chart-empty-state .empty-title')?.textContent || '';
                const summary = (document.getElementById('bazi-summary')?.textContent || '').trim();
                return { valid, emptyTitle, summary };
            });
        }"""
    )

    assert len(results) == 4
    for item in results:
        assert item["valid"] is False
        assert item["emptyTitle"] == "命盘四柱数据待生成"
        assert item["summary"] == ""
    assert pageerrors == []
